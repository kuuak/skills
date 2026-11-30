#!/usr/bin/env python3
"""Measure the time a person spent in Claude Code sessions, from the transcripts.

Method: for each prompt the person sent, count the time since the session's
previous record (they were reading and typing), capped at 15 minutes, plus
1 minute to read the reply. Time spent waiting on the agent does not count.
Parallel sessions count once: overlapping time is split evenly between them.

  session_time.py --project my-site --since 2026-11-23
  session_time.py --session 0f3a9c21 --since 2026-11-23 --until 2026-11-26
  session_time.py --project my-site --since 2026-11-23 \
      --assign 0f3a9c21=86a1b2c3d --assign 7d4e=86a1b2c3e

Without --assign it lists the sessions, the ClickUp task ids each one
mentions, and the measured minutes per day. With --assign it groups the
assigned sessions' time into one entry per day and task, in 15-minute blocks.
"""
import argparse
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

CAP = timedelta(minutes=15)
READ = timedelta(minutes=1)
BLOCK = 15
AUTOMATED = re.compile(
    r'^\s*(<(side-sessions-event|cross-session-message|task-notification|ci-monitor-event|'
    r'scheduled-task|local-command-stdout|local-command-caveat)\b|This session is being continued|'
    r'Another Claude session sent)')
REMINDER = re.compile(r'<system-reminder>.*?</system-reminder>', re.S)
# /t/<task id>, or /t/<workspace id>/<task id or custom id like DEV-1234>
TASK_URL = re.compile(r'app\.clickup\.com/t/([^\s/?#)\]>"\'`]+)(?:/([^\s/?#)\]>"\'`]+))?')


def parse_ts(s, tz):
    return datetime.fromisoformat(s.replace('Z', '+00:00')).astimezone(tz)


def task_ids(text):
    return [(b or a).rstrip('.,;:') for a, b in TASK_URL.findall(text)]


def prompt_text(rec):
    """The text a human typed, or None when the record is not a human prompt."""
    if rec.get('isMeta') or rec.get('isSidechain') or rec.get('isCompactSummary'):
        return None
    content = rec.get('message', {}).get('content')
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get('type') == 'tool_result' for p in content):
            return None
        content = ' '.join(p.get('text', '') for p in content if isinstance(p, dict) and p.get('type') == 'text')
    if not isinstance(content, str):
        return None
    origin = rec.get('origin')
    if isinstance(origin, dict) and origin.get('kind') != 'human':
        return None
    text = REMINDER.sub('', content).strip()
    if not text or AUTOMATED.match(text):
        return None
    return text


def read_session(path, tz):
    title = agent_name = None
    stamps, prompts, enqueued = [], [], []
    tasks = Counter()
    for line in open(path, errors='ignore'):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        kind = rec.get('type')
        if kind == 'custom-title':
            title = rec.get('customTitle') or title
        elif kind == 'agent-name':
            agent_name = rec.get('agentName') or agent_name
        elif kind == 'queue-operation' and rec.get('operation') == 'enqueue' and rec.get('timestamp'):
            enqueued.append((parse_ts(rec['timestamp'], tz), str(rec.get('content', '')).strip()[:200]))
        if kind not in ('user', 'assistant', 'system') or not rec.get('timestamp') or rec.get('isSidechain'):
            continue
        ts = parse_ts(rec['timestamp'], tz)
        stamps.append(ts)
        if kind == 'user':
            text = prompt_text(rec)
            if text is not None:
                prompts.append((ts, text))
                tasks.update(task_ids(text))
        elif kind == 'assistant':
            for part in rec.get('message', {}).get('content') or []:
                if part.get('type') == 'tool_use' and 'clickup' in part.get('name', ''):
                    tid = (part.get('input') or {}).get('task_id')
                    if tid:
                        tasks[tid] += 1
                elif part.get('type') == 'text':
                    tasks.update(task_ids(part.get('text', '')))
    # A prompt typed while the agent was busy is queued first: it was written by then.
    # Each enqueue backs one prompt only, or a later "yes" would land on an earlier one.
    used = set()
    for i, (ts, text) in enumerate(prompts):
        key = text[:200]
        earlier = [j for j, (q, c) in enumerate(enqueued)
                   if j not in used and c == key and ts - timedelta(hours=6) <= q < ts]
        if earlier:
            j = max(earlier, key=lambda j: enqueued[j][0])
            used.add(j)
            prompts[i] = (enqueued[j][0], text)
    stamps.sort()
    sid = os.path.basename(path)[:-len('.jsonl')]
    first_prompt = prompts[0][1].replace('\n', ' ')[:60] if prompts else ''
    return dict(id=sid, project=os.path.basename(os.path.dirname(path)), path=path,
                title=title or agent_name or first_prompt, stamps=stamps,
                prompts=sorted(prompts), tasks=tasks)


def windows(session, start, end, now):
    """Active windows: before each prompt (capped) plus the time to read the reply."""
    out = []
    stamps = session['stamps']
    for ts, _ in session['prompts']:
        if not (start <= ts < end):
            continue
        before = [s for s in stamps if s < ts - timedelta(seconds=2)]
        a = max(before[-1], ts - CAP) if before else ts - CAP
        b = min(ts + READ, now)
        if b > a:
            out.append((a, b))
    return out


def split_by_day(a, b):
    while a.date() != b.date():
        midnight = datetime.combine(a.date() + timedelta(days=1), time(), a.tzinfo)
        yield a, midnight
        a = midnight
    yield a, b


def sweep(wins_by_session):
    """Minutes per (day, session), overlaps split evenly, plus the first active time."""
    edges = []
    for sid, wins in wins_by_session.items():
        for a, b in wins:
            edges += [(a, 1, sid), (b, -1, sid)]
    edges.sort(key=lambda e: (e[0], e[1]))
    minutes = defaultdict(float)
    first = {}
    active = Counter()
    prev = None
    for t, delta, sid in edges:
        live = [s for s, n in active.items() if n > 0]
        if prev is not None and live and t > prev:
            for a, b in split_by_day(prev, t):
                share = (b - a).total_seconds() / 60 / len(live)
                for s in live:
                    minutes[(a.date(), s)] += share
                    first.setdefault((a.date(), s), a)
        active[sid] += delta
        prev = t
    return minutes, first


def blocks(mins):
    """Round up to the next 15-minute block: any started block counts."""
    if mins <= 0:
        return 0
    return math.ceil(round(mins, 2) / BLOCK) * BLOCK


def hm(mins):
    mins = int(round(mins))
    return f'{mins // 60}h{mins % 60:02d}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--project', action='append', default=[],
                    help='substring of a ~/.claude/projects folder name, e.g. the repo folder; worktrees match too')
    ap.add_argument('--session', action='append', default=[], help='session id or its prefix')
    ap.add_argument('--since', help='first day, YYYY-MM-DD (default: today)')
    ap.add_argument('--until', help='last day, YYYY-MM-DD, inclusive (default: today)')
    ap.add_argument('--assign', action='append', default=[], metavar='SESSION=TASK',
                    help='attribute a session (id prefix) to a ClickUp task id')
    ap.add_argument('--tz', default='Europe/Zurich')
    ap.add_argument('--projects-dir', default=os.path.expanduser('~/.claude/projects'))
    args = ap.parse_args()
    if not args.project and not args.session:
        ap.error('give at least one --project or --session')

    tz = ZoneInfo(args.tz)
    now = datetime.now(tz)
    since = date.fromisoformat(args.since) if args.since else now.date()
    until = date.fromisoformat(args.until) if args.until else now.date()
    start = datetime.combine(since, time(), tz)
    end = datetime.combine(until + timedelta(days=1), time(), tz)

    paths = set()
    for d in glob.glob(os.path.join(args.projects_dir, '*')):
        name = os.path.basename(d)
        for f in glob.glob(os.path.join(d, '*.jsonl')):
            stem = os.path.basename(f)
            if any(p in name for p in args.project) or any(stem.startswith(s) for s in args.session):
                paths.add(f)

    sessions, wins = {}, {}
    for f in paths:
        if os.path.getmtime(f) < start.timestamp():
            continue
        s = read_session(f, tz)
        w = windows(s, start, end, now)
        if w:
            sessions[s['id']] = s
            wins[s['id']] = w
    if not sessions:
        sys.exit(f'No prompts found between {since} and {until}.')

    minutes, first = sweep(wins)
    days = sorted({d for d, _ in minutes})
    per_session = defaultdict(float)
    for (d, sid), m in minutes.items():
        per_session[sid] += m

    print(f'Sessions with prompts from {since} to {until} ({args.tz}), measured time:\n')
    for sid in sorted(sessions, key=lambda s: sessions[s]['prompts'][0][0]):
        s = sessions[sid]
        in_range = [t for t, _ in s['prompts'] if start <= t < end]
        tasks = ', '.join(f'{t}×{n}' for t, n in s['tasks'].most_common(4)) or '-'
        last = in_range[-1]
        last = f'{last:%H:%M}' if last.date() == in_range[0].date() else f'{last:%a %d.%m %H:%M}'
        print(f"{sid[:8]}  {in_range[0]:%a %d.%m %H:%M}–{last}  {len(in_range):3d} prompts  "
              f"{hm(per_session[sid]):>6}  {s['title'][:50]}")
        print(f"          {s['project'][-60:]}  tasks: {tasks}")

    print('\nPer day (parallel sessions counted once):')
    for d in days:
        print(f'  {d:%a %d.%m}  {hm(sum(m for (dd, _), m in minutes.items() if dd == d))}')
    print(f'  total      {hm(sum(minutes.values()))}')

    if not args.assign:
        return
    owner = {}
    for pair in args.assign:
        prefix, _, task = pair.partition('=')
        if not prefix or not task:
            sys.exit(f'--assign {pair}: write it as SESSION=TASK, e.g. 0f3a9c21=86a1b2c3d.')
        match = [sid for sid in sessions if sid.startswith(prefix)]
        if not match:
            sys.exit(f'--assign {pair}: no session listed above starts with {prefix}.')
        if len(match) > 1:
            sys.exit(f'--assign {pair}: {prefix} matches {len(match)} sessions; give a longer prefix.')
        if match[0] in owner and owner[match[0]] != task:
            sys.exit(f'--assign {pair}: session {prefix} is already assigned to {owner[match[0]]}.')
        owner[match[0]] = task

    entries = defaultdict(lambda: dict(mins=0.0, start=None, sessions=set()))
    unassigned = defaultdict(float)
    for (d, sid), m in minutes.items():
        if sid not in owner:
            unassigned[sid] += m
            continue
        e = entries[(d, owner[sid])]
        e['mins'] += m
        e['sessions'].add(sid[:8])
        t = first[(d, sid)]
        e['start'] = t if e['start'] is None else min(e['start'], t)

    print('\nEntries, one per day and task, in 15-minute blocks:')
    print('  day        task            start  measured  blocks  sessions')
    for (d, task), e in sorted(entries.items()):
        s = e['start']
        snapped = s.replace(minute=s.minute // BLOCK * BLOCK, second=0, microsecond=0)
        print(f"  {d:%a %d.%m}  {task:<14}  {snapped:%H:%M}  {hm(e['mins']):>8}  {hm(blocks(e['mins'])):>6}  "
              f"{' '.join(sorted(e['sessions']))}")
    if unassigned:
        print('\nNot assigned to a task:')
        for sid, m in sorted(unassigned.items()):
            print(f"  {sid[:8]}  {hm(m)}  {sessions[sid]['title'][:50]}")


if __name__ == '__main__':
    main()
