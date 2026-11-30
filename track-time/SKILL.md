---
name: track-time
description: Estimate the time the user spent in Claude Code sessions and log it on ClickUp tasks, billable or not, in 15-minute blocks. Use when the user asks how long they worked on something, or to track or log time on a ClickUp task.
argument-hint: [duration] [billable|unbillable] [task URL] [this session|project|since date]
---

# track-time

Every duration you propose or log is a whole number of **15-minute blocks** (15m, 30m, 1h15…), and every entry starts on a quarter hour (:00, :15, :30, :45). Any started block counts: always round **up** to the next block, so 22 minutes is 30m and 1h05 is 1h15. A duration the user gives that is not a block multiple is rounded up the same way, and you say so.

Two branches:

- **Fixed**: the user gives the duration ("track 30min billable on the task"). Go to step 5 with that one entry.
- **Estimate**: the user asks how long they spent, or to log "the time I spent". Run every step.

Call `clickup_get_user` first and use its `current_time` (Europe/Zurich) for today and for every relative date.

## 1. Scope

Pick which sessions count:

- **This session**: its id is the UUID in your scratchpad path. `--session <id>`.
- **A project**: the repo folder name. `--project <folder>` matches its worktrees too. Add one `--project` per repo the work spanned.
- **Dates**: `--since`/`--until`, from the user's words ("this week" starts on Monday). Default: the day the session started, through today.

## 2. Measure

```bash
python3 -I ~/.claude/skills/track-time/scripts/session_time.py --project <folder> --since <YYYY-MM-DD>
```

The script owns the method: for each prompt, the time since the previous output (capped at 15 minutes) plus 1 minute to read the reply, with parallel sessions counted once. Quote that sentence in your table. Use its numbers as they come; a figure you adjust by hand goes in the **outside Claude** column (step 4), never into **measured**.

**Done when** every session in scope is listed with its measured time and the ClickUp task ids it mentions.

## 3. Map sessions to tasks

Assign each session to one ClickUp task, from: the task the user named, the task ids the script lists for that session, and the session's title. Leave out sessions about other work, and this time-tracking session itself. When a session fits no task or several, put it in the table as a question.

Run the script again with one `--assign <session-prefix>=<task-id>` per session. It prints one entry per day and task, with its quarter-hour start and its duration in blocks.

**Done when** every session with measured time is either assigned or listed as left out with the reason.

## 4. Check against ClickUp

One `clickup_get_time_entries` call over the date range (no `task_id`: it returns all of the user's own entries):

- An entry already on the same task and day: propose only the difference, rounded up to blocks. Zero or less means nothing to log that day.
- The user's entries on other tasks that day: show the day's total next to it, so a day that adds up to more than a working day stands out.

Then add **outside Claude** blocks for work the transcripts show happening outside the session: an email the user sent, a change they made in a hosting panel, a test on their phone, a call. One row each, with what it was. These are proposals for the user to accept or strike.

## 5. Billable

Every entry is logged with `billable` set explicitly. Take it from, in order:

1. The user's words: billable, unbillable, facturable, non-billable.
2. A memory note on that client or list (for example, a list of prepaid hours is always billable).
3. Otherwise, ask: in the step 6 table for an estimate, or in one question for a fixed entry.

`billable` can only be set when the entry is created: the ClickUp MCP has no way to change it afterwards, and the workspace default is non-billable.

## 6. Review

Show one table, then wait for the user's OK. The fixed branch skips this step once the duration, task and billable are known.

| Day | Task | Measured | Already logged | Outside Claude | To log | Billable | Description |
|---|---|---|---|---|---|---|---|

- Link each task by name.
- **To log** = measured + outside Claude − already logged, rounded up to blocks.
- Today's row, while the day is still going, says so: the user may prefer to log it in the evening.
- Below the table: the method sentence, the left-out sessions, and anything you need decided.

**Done when** the user approves the table or gives figures of their own; their figures replace yours.

## 7. Log

One `clickup_add_time_entry` per approved row: `start` from the script (or, for a fixed entry, today's current quarter hour minus the duration; another named day starts at 09:00, and you say so), `duration` in blocks, `billable` explicit, and a one-line `description` of that day's work.

Then read the entries back with `clickup_get_time_entries` and check each one's duration and `billable`.

**Done when** every approved row is in ClickUp and matches. Report a short table of what was logged, with task links, and any row you could not log.
