#!/usr/bin/env python3
"""Compute the load of each working day, from ClickUp tasks and calendar events.

The rules are in ../LOAD.md, with the shape of the two input files. Settings come
from ~/.config/working-days/config.json and ~/.config/check-date/config.json.

  load.py --today 2026-12-10 --from 2026-12-14 --to 2026-12-20 \
      --tasks tasks.json --events events.json
  load.py ... --move 86a1b2c3d=2026-12-16 --drop 86a1b2c3e
  load.py ... --extra 2026-12-16=1.5

--move puts a task on another day, --drop takes it out (closed or unassigned),
--hours replaces a task's estimate for this run (the hours really left),
--extra adds the hours of an item being checked. With --move or --extra, exit
code 1 means a target day is not a working day, is today, is outside the range,
or ends above focus_hours. --json prints the same result as JSON.
"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

CONFIG = Path.home() / ".config"
MARKER = "Created by check-date"
NO_ESTIMATE = 1.0
SKIPPED_EVENT_TYPES = {"WORKING_LOCATION", "BIRTHDAY"}


def read_json(path):
    return json.loads(Path(path).read_text())


def expand(entries):
    """Dates and inclusive `start..end` ranges, as a set of dates."""
    days = set()
    for entry in entries:
        first, _, last = entry.partition("..")
        day, end = date.fromisoformat(first), date.fromisoformat(last or first)
        while day <= end:
            days.add(day)
            day += timedelta(days=1)
    return days


class Calendar:
    def __init__(self, shared):
        self.weekdays = set(shared["working_days"])
        self.off = expand(shared.get("time_off", [])) | expand(shared.get("public_holidays", []))

    def works(self, day):
        return day.isoweekday() in self.weekdays and day not in self.off

    def previous(self, day):
        for _ in range(366):
            if self.works(day):
                return day
            day -= timedelta(days=1)
        sys.exit("no working day in the year before a due date: check working-days/config.json")


def load_tasks(path):
    raw = read_json(path)
    if isinstance(raw, dict):  # a CQL response, as returned
        names = [c["name"] for c in raw["columns"]]
        raw = [dict(zip(names, row)) for row in raw["data"]]
    tasks = []
    for r in raw:
        est = r.get("est_min")
        tasks.append({
            "id": r["id"], "name": r.get("name") or r["id"], "status": (r.get("status") or "").lower(),
            "start": date.fromisoformat(r["start_day"]) if r.get("start_day") else None,
            "due": date.fromisoformat(r["due_day"]) if r.get("due_day") else None,
            "hours": float(est) / 60 if est is not None else None,
            "open_subtasks": int(r.get("open_subtasks") or 0),
        })
    if len({t["id"] for t in tasks}) != len(tasks):
        sys.exit("the same task id appears twice in the tasks file")
    return tasks


def when(value):
    """An event's start or end: a string, or Google's {dateTime} / {date}. None if all-day."""
    if isinstance(value, dict):
        value = value.get("dateTime")
    if not value or "T" not in value:
        return None
    return datetime.fromisoformat(value).replace(tzinfo=None)


def load_events(path):
    raw = read_json(path)
    raw = raw["events"] if isinstance(raw, dict) else raw
    events = []
    for e in raw:
        start, end = when(e.get("start")), when(e.get("end"))
        declined = e.get("declined") or any(
            a.get("self") and a.get("responseStatus") == "declined" for a in e.get("attendees") or [])
        if (start is None or end is None or declined or e.get("status") == "cancelled"
                or str(e.get("transparency", "")).lower() == "transparent"
                or e.get("eventType") in SKIPPED_EVENT_TYPES):
            continue
        description = e.get("description") or ""
        title = e.get("summary") or ""
        deploy = title.startswith(("Deploy · ", "Deploy buffer · ")) and MARKER in description
        links = re.findall(r"app\.clickup\.com/t/(?:\d+/)?([0-9A-Za-z-]+)", description) if deploy else []
        events.append({"title": title, "start": start, "end": end, "tasks": list(dict.fromkeys(links))})
    return events


def pieces(event):
    """The event cut at midnight: (day, start, end)."""
    start = event["start"]
    while start < event["end"]:
        midnight = datetime.combine(start.date() + timedelta(days=1), datetime.min.time())
        end = min(event["end"], midnight)
        yield start.date(), start, end
        start = end


def union_hours(spans):
    total, reach = 0.0, None
    for start, end in sorted(spans):
        if reach is None or start > reach:
            total, reach = total + (end - start).total_seconds(), end
        elif end > reach:
            total, reach = total + (end - reach).total_seconds(), end
    return total / 3600


def compute(args, tasks, events, cal, waiting):
    moves = dict(args.move)
    notes = defaultdict(list)
    placed = defaultdict(list)
    hours_left = dict(args.hours)
    for t in tasks:
        if t["id"] in args.drop:
            continue
        if t["id"] in hours_left:
            t = {**t, "hours": hours_left[t["id"]]}
        moved = moves.get(t["id"])
        if moved is None and t["status"] in waiting:
            notes["waiting"].append(t)
            continue
        if moved is None and t["hours"] is None and t["open_subtasks"]:
            notes["grouping"].append(t)
            continue
        if moved is not None:
            day = moved
        elif t["start"] and t["start"] >= args.today:
            day = t["start"]
            if not cal.works(day):
                notes["start_off"].append(t)
                continue
        elif t["due"]:
            day = cal.previous(t["due"])
            if day < args.today:
                notes["overdue"].append(t)
                continue
            if t["start"]:
                notes["old_start"].append(t)
            if day != t["due"]:
                notes["due_off"].append(t)
        else:
            notes["undated"].append(t)
            continue
        placed[day].append(t)
        if t["hours"] is None and args.first <= day <= args.last:
            notes["no_estimate"].append(t)

    days = []
    day = args.first
    while day <= args.last:
        if cal.works(day):
            spans, deploy_hours = [], []
            for e in events:
                for d, start, end in pieces(e):
                    if d == day:
                        spans.append((start, end))
                        if e["tasks"]:
                            deploy_hours.append([(end - start).total_seconds() / 3600, e["tasks"]])
            rows = []
            for t in placed[day]:
                hours = left = NO_ESTIMATE if t["hours"] is None else t["hours"]
                # A deploy and its task are the same work: count the longer of the two.
                for deploy in deploy_hours:
                    if t["id"] in deploy[1]:
                        used = min(left, deploy[0])
                        left, deploy[0] = left - used, deploy[0] - used
                rows.append({"id": t["id"], "name": t["name"], "hours": hours, "counted": left})
            calendar = union_hours(spans)
            extra = sum(h for d, h in args.extra if d == day)
            days.append({"day": day, "calendar": calendar, "tasks": rows, "extra": extra,
                         "load": calendar + extra + sum(r["counted"] for r in rows)})
        day += timedelta(days=1)
    return days, notes


def num(hours):
    return f"{hours:.2f}".rstrip("0").rstrip(".")


def pair(convert):
    def parse(text):
        left, sep, right = text.partition("=")
        if not sep:
            raise argparse.ArgumentTypeError(f"expected A=B, got {text}")
        return convert(left, right)
    return parse


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    iso = date.fromisoformat
    p.add_argument("--today", type=iso, required=True, help="from clickup_get_user, not this machine's clock")
    p.add_argument("--from", dest="first", type=iso, required=True)
    p.add_argument("--to", dest="last", type=iso, required=True)
    p.add_argument("--tasks", required=True)
    p.add_argument("--events", required=True)
    p.add_argument("--move", action="append", default=[], type=pair(lambda a, b: (a, iso(b))), metavar="ID=DATE")
    p.add_argument("--drop", action="append", default=[], metavar="ID")
    p.add_argument("--hours", action="append", default=[], type=pair(lambda a, b: (a, float(b))), metavar="ID=HOURS")
    p.add_argument("--extra", action="append", default=[], type=pair(lambda a, b: (iso(a), float(b))),
                   metavar="DATE=HOURS")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    shared = read_json(CONFIG / "working-days/config.json")
    own = read_json(CONFIG / "check-date/config.json")
    focus, tight_at = shared["focus_hours"], own.get("tight_at", 0.8)
    waiting = {s.lower() for s in own.get("waiting_statuses", ["client validation"])}
    cal = Calendar(shared)
    tasks, events = load_tasks(args.tasks), load_events(args.events)
    unknown = ({i for i, _ in args.move + args.hours} | set(args.drop)) - {t["id"] for t in tasks}
    if unknown:
        sys.exit("not in the tasks file: " + ", ".join(sorted(unknown)))

    days, notes = compute(args, tasks, events, cal, waiting)
    for d in days:
        share = round(d["load"] / focus, 6)
        d["status"] = "over" if share > 1 else "tight" if share > tight_at else "ok"
    by_day = {d["day"]: d for d in days}

    refused = []
    for label, target in [*args.move, *(("extra", d) for d, _ in args.extra)]:
        if target not in by_day:
            refused.append(f"{label}: {target} is not a working day in the range")
        elif label != "extra" and target <= args.today:
            refused.append(f"{label}: {target} is today or earlier")
        elif by_day[target]["status"] == "over":
            refused.append(f"{label}: {target} ends at {num(by_day[target]['load'])} / {num(focus)}")

    totals = f"{len(tasks)} tasks, {num(sum(t['hours'] or 0 for t in tasks))}h estimated, {len(events)} events counted"
    if args.json:
        print(json.dumps({"focus_hours": focus, "days": days, "notes": notes, "refused": refused, "totals": totals},
                         default=str, ensure_ascii=False, indent=1))
    else:
        print("input:", totals)
        for d in days:
            print(f"{d['day']} {d['day']:%a}: {num(d['load'])} / {num(focus)} ({d['status']})"
                  f"; calendar {num(d['calendar'])}" + (f"; extra {num(d['extra'])}" if d["extra"] else ""))
            for r in d["tasks"]:
                part = "" if r["counted"] == r["hours"] else f" ({num(r['hours'])} minus its deploy event)"
                print(f"    {num(r['counted'])}{part}  {r['id']}  {r['name']}")
        titles = {
            "overdue": "Overdue, on no day", "undated": "No date, on no day",
            "start_off": "Starts on a day off, on no day", "waiting": "Awaiting validation, not counted",
            "grouping": "Only groups subtasks, not counted", "old_start": "Old start date, counted on the due date",
            "due_off": "Due on a day off, counted the working day before", "no_estimate": "No estimate, counted 1h",
        }
        for key, title in titles.items():
            if notes[key]:
                hours = sum(NO_ESTIMATE if t["hours"] is None else t["hours"] for t in notes[key])
                print(f"{title}: {len(notes[key])} tasks, {num(hours)}h")
                for t in notes[key]:
                    print(f"    {t['id']}  start {t['start'] or '-'}  due {t['due'] or '-'}  {t['name']}")
        for line in refused:
            print("REFUSED", line)
    sys.exit(1 if refused else 0)


if __name__ == "__main__":
    main()
