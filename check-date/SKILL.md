---
name: check-date
description: Check a due date, a client meeting slot or a production deploy window against the user's calendar, ClickUp tasks and deploy rules before it is set or promised, and return ok, tight, over or blocked with the next 3 free options. Use before proposing or setting any date, meeting slot or deploy window, or when the user runs /check-date.
argument-hint: [setup | check | book] [date [time]] [deploy|meeting|due|email-due] [duration] [client] [force], or report {first day} {last day}
---

# check-date

Run this before you set, move or promise a date. It returns one verdict, the reason, and the next 3 free options. It needs the Google Calendar and ClickUp MCP connectors.

Call `clickup_get_user` first and use its `current_time` for today and for every relative date.

Three modes:

- `check` (default): read only. Writes nothing, deletes nothing, except the expired-holds cleanup in step 1.
- `book`: after `ok`, after a `tight` or `over` the user accepts, or after the user says **force** on a `blocked`, create the event (see [BOOKING.md](BOOKING.md)).
- `report {first day} {last day}`: read only, for a range of days (see [Report mode](#report-mode)). Creates no holds, never uses force. Writes nothing, deletes nothing, except the expired-holds cleanup in step 1.

`/check-date setup` creates the config: see [SETUP.md](SETUP.md). If `~/.config/check-date/config.json` or the shared `~/.config/working-days/config.json` is missing, run setup before anything else.

## What it checks

Every commitment the user makes:

- a **deploy** window
- a **meeting slot proposed to a client**
- a **ClickUp task due date** set or moved
- a **due date promised in an email reply**

Internal meetings are not checked: they are already on the calendar and count in the day's load.

Input: the date (and the time for deploys and meetings), the kind, the duration, and the client. A deploy with no duration takes **1h**. Ask for anything else that is missing.

A **deploy** is any production change that can break a live site: code deploy, server or DNS change, data migration, auth or SSO switch, major CMS or plugin update on production. **Staging and preview deploys are not deploys**: answer `ok` without checking and say why.

## Steps

### 1. Load settings and clean up holds

Read the settings and the shared working-days file with its time off (see [SETUP.md](SETUP.md)). Then delete every `HOLD · ` event on the primary calendar older than `hold_expiry` working days, but only events this skill created (see [BOOKING.md](BOOKING.md): they carry the marker in the description). Never delete any other event.

### 2. Normalise the date

A due date on a non-working day (not in `working_days`, time off or a public holiday) is checked against the **previous working day**. Say so in the reason.

A **deploy or a client meeting requested on a non-working day** (not in `working_days`, a day off or a public holiday) is **blocked**: nothing is written unless the user says force, and the next 3 free options are returned.

### 3. Compute the day load

For the day being checked, in hours:

```
load = meetings + deploys (with their buffers) + task estimates
free = focus_hours − load
```

- **Calendar**: read the user's own primary calendar for that day (`list_events`). Busy events count, including this skill's `Deploy · ` events, their buffers and `HOLD · ` events. Ignore events the user declined and all-day free/informational events. **Overlapping events merge into one block**: count the union of the time ranges, not the sum.
- **Tasks**: ClickUp tasks assigned to the user (`clickup_filter_tasks`). A task belongs to the day of its **start date**, else its **effective due date** (a due date on a non-working day is the previous working day). It counts its time estimate; **no estimate counts as 1h**. Done and closed tasks do not count.
- Only the user's own calendar and tasks count. Colleagues' deploys and tasks are out of scope.
- Add the item being checked (its duration, a deploy's 30min buffer included) to the load before judging. A due date counts as its task's estimate (1h without one), unless that task already counts on the day or has a start date (it then belongs to its start day and adds nothing here).

Verdict from the day load as a share of `focus_hours`:

- `ok`: at or below `tight_at` (default 80%)
- `tight`: above `tight_at`, up to 100%
- `over`: above 100%

### 4. Apply the deploy rules (deploys only)

Each rule is a setting. Any failure gives **blocked**, listing every rule that failed:

1. At most `deploy_max_per_half_day` deploys in the same half-day (morning is before 12:00, afternoon from 12:00), and never two overlapping deploys.
2. No start after `deploy_latest_start`.
3. No deploy on the afternoon of a weekday in `deploy_blocked_weekday_afternoons` (ISO numbers, 1 = Monday, 5 = Friday).
4. With `deploy_block_before_off`: no deploy on the last working day before time off or a public holiday.
5. With `deploy_need_next_day`: the next day in `working_days` (counted before removing time off and public holidays) must not be time off or a public holiday.

A start time the **client explicitly asked for** (for example after their office hours) lifts rules 2 and 3 (the time-of-day rules) and nothing else. Record that in the reason.

Count existing deploys by the `Deploy · ` events on the primary calendar.

### 5. Meeting proposals

Offer **2 to 3 slots**, each on a working day (step 2: not time off or a public holiday), at least `meeting_min_notice` working days from now and only inside `meeting_hours`, free on the user's calendar (holds included, so a slot is never offered twice), with the day itself not `over`. Prefer days that are `ok`. Offer only these slots to the client. Each proposed slot is booked as a hold: see [BOOKING.md](BOOKING.md).

### 6. Pick the verdict and the options

- `blocked` if a deploy or client meeting falls on a non-working day (step 2) or a deploy rule failed (step 4). It wins over `tight` and `over`.
- else `over`, `tight` or `ok` from step 3.

Always give the **next 3 free options**: the next 3 working days (or working day and time for deploys and meetings) after the requested one that would come out `ok` and pass every rule, with their load. For a plain `ok` you may still list them.

### 7. Answer

```
verdict: ok | tight | over | blocked
reason: <one or two lines: the load as hours and %, or each rule that failed>
options:
  1. <date [time]> (<load %>)
  2. ...
  3. ...
```

On `tight` or `over` the verdict is a warning only: show it with the options and let the user pick. On `blocked` write nothing unless the user says **force**: then book it and write `Forced: {clash}` in the event or task description ([BOOKING.md](BOOKING.md)).

Worked cases that must come out right are in [CASES.md](CASES.md).

## Report mode

`check-date report {first day} {last day}`: dates are `YYYY-MM-DD`, both inclusive. daily-routine calls it for its **Next 7 days** line. It takes no kind, duration, client or force, and writes nothing except the expired-holds cleanup of step 1.

1. Validate. Stop with a clear message, and no other output, if a date is not `YYYY-MM-DD` or if `first day` is after `last day`. Say which case it is.
2. Run step 1 (settings, expired-holds cleanup).
3. Keep each day of the range that is in `working_days` and is not time off or a public holiday. Print nothing for the other days. If no day is kept, stop with a clear message that the range holds no working day, and no other output.
4. For each kept day, compute load, `focus_hours` and the status exactly as step 3 does: merged calendar events, ClickUp estimates, `tight_at`. Add nothing for an item being checked. The status is `ok`, `tight` or `over`; `report` never prints `blocked`.
5. For each kept day that has at least one `Deploy · ` event, list every deploy rule of step 4 that the existing `Deploy · ` events break (rules 1 to 5). Rule 2 uses each deploy's start time. A deploy whose description has a line starting `Client time:` (written by `book`, see [BOOKING.md](BOOKING.md)) skips rules 2 and 3; every other rule still applies to it. Rules 4 and 5 apply only if the day has a deploy. A day with no deploy, or no broken rule, gets `none`.
6. Print one line per kept day, in date order:

```
{YYYY-MM-DD}: {load} / {focus_hours} ({ok|tight|over}); deploy rules: {each broken rule, e.g. 2 deploys in the morning} | none
```

Load and `focus_hours` are in hours. Separate several broken rules with `, `. Name each broken rule with these words, so the line reads the same on every run:

1. `{n} deploys in the morning`, `{n} deploys in the afternoon`, `overlapping deploys`
2. `deploy starts after {deploy_latest_start}`
3. `deploy on a {weekday} afternoon`
4. `deploy before time off`
5. `next working day is time off`
