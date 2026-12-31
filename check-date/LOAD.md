# Day load

The load rules, the data they need and the script that applies them. `check-date` and `workload-review` both use this file: change a rule here and in [scripts/load.py](scripts/load.py), nowhere else.

```
load = meetings + deploys (with their buffers) + task estimates
free = focus_hours − load
```

## Rules

**Calendar**: the user's own primary calendar. Busy events count, including `Deploy · ` events, their buffers and `HOLD · ` events. Declined, free and all-day events do not. **Overlapping events merge into one block**: count the union of the time ranges, not the sum.

**Tasks**: open tasks assigned to the user, outside archived lists. Colleagues' tasks and deploys are out of scope.

- A task belongs to the day of its **start date**. With no start date, or one before today, it belongs to its **effective due date**: the due date, or the previous working day when that falls on a day off.
- It counts its time estimate; **no estimate counts as 1h**.
- A task in one of the `waiting_statuses` (default `client validation`) does not count: the client has it.
- A parent with open subtasks and no estimate of its own does not count: its subtasks do.
- A task and its own `Deploy · ` event on the same day are the same work: the longer of the two counts, not the sum. The event's description links the task.
- A task that starts on a day off, today or later, is on no day: the script lists it.
- An overdue task is on no day until it gets a new date.

**Status**, from the load as a share of `focus_hours`: `ok` up to `tight_at` (default 80%), `tight` above it and up to 100%, `over` above 100%.

## Data

Write two files in the scratchpad, for the first to the last day wanted.

**`tasks.json`**: the response of this `cql.query` (`clickup_execute_operator`), as returned, or its rows as a list of objects with the same keys. Take the user id and time zone from `clickup_get_user`.

```sql
SELECT t.id, t.name, t.status,
  date_format(from_unixtime(t.start_date / 1000, '<time zone>'), '%Y-%m-%d') AS start_day,
  date_format(from_unixtime(t.due_date / 1000, '<time zone>'), '%Y-%m-%d') AS due_day,
  t.time_estimate_ms / 60000 AS est_min, t.parent_task_id, t.root_task_id
FROM cu.core.task t JOIN cu.core.list l ON l.id = t.home_list_id
WHERE contains(t.assignee_ids, <user id>) AND t.status_type NOT IN ('closed', 'done')
  AND NOT t.is_archived AND NOT l.is_archived
  AND (t.start_date BETWEEN <from> AND <to> OR t.due_date BETWEEN <from> AND <to>)
ORDER BY t.due_date LIMIT 1000
```

`<from>` and `<to>` are epoch milliseconds. `<to>` is the end of the day before the first working day after the range: a due date on a day off counts on the working day before it.

Then add `open_subtasks` to each row with no estimate that has some. `<ids>` are those rows' `root_task_id`, or their `id` when it is null:

```sql
SELECT parent_task_id, COUNT(*) AS open_subtasks FROM cu.core.task
WHERE root_task_id IN (<ids>) AND status_type NOT IN ('closed', 'done') AND NOT is_archived
GROUP BY parent_task_id
```

**`events.json`**: the `list_events` response, every page, or a list of `{"summary", "start", "end", "transparency", "eventType", "declined", "description"}` with local ISO times. Keep the description of `Deploy` events; the others do not need one.

## Script

```bash
python3 -I ~/.claude/skills/check-date/scripts/load.py --today <YYYY-MM-DD> --from <first day> --to <last day> \
  --tasks <tasks.json> --events <events.json>
```

It reads the settings itself and prints one line per working day, the tasks behind it, then the tasks it counted differently or left out. Check its `input:` line against the number of rows and events you fetched. Use its numbers as they come.

- `--extra <day>=<hours>` adds an item being checked.
- `--move <task id>=<day>` and `--drop <task id>` recompute with a change. A `REFUSED` line means the target day is over, a day off, today, or outside the range. `<day>` is the day the work lands on by the rules above: the task's new start date when that is today or later, else its new due date.
- `--move` and `--drop` change tasks only: a `Deploy · ` event and its buffer stay on their day. To recompute with those moved or deleted, change them in a copy of `events.json` and pass the copy.
- `--hours <task id>=<hours>` counts the task for the hours really left instead of its estimate, in this run only.
- `--json` prints the same result as JSON.
