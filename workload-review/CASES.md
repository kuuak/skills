# Cases

`focus_hours` is 6, `tight_at` 80%, working days Monday to Thursday. The load cases are in [check-date's CASES.md](../check-date/CASES.md).

## Sorting

| Case | Verdict |
|---|---|
| Overdue by 3 weeks, no comment, no PR | not **Close**: a question, or **Reschedule** |
| A comment says "should be fine now", nothing else | not **Close**: no proof |
| The client wrote "validé, merci" on 12.01, checklist complete | **Close**, quoting the email and its date |
| Client approved, one checklist item still open | **Keep** or **Reschedule** the open item |
| "Nice to have" from last spring, nobody asked since | **Remove me** |
| The same, but it rotates a leaked key | security: needs a date and an assignee, never **Remove me** alone |
| Description says "after the go-live of 12.01"; the only free day is 11.01 | a day after 12.01, even if fuller |

## Moves

| Case | Result |
|---|---|
| Tuesday 8 / 6, Wednesday 5 / 6, a 2h task to move | not Wednesday (7 / 6): the next day that ends at 6 or below |
| Two 2h tasks, both moved to a day at 3 / 6 | refused: together they end at 7 / 6 |
| A task from Monday to Wednesday moved to end on Thursday | the start moves to Tuesday, and `--move` gets Tuesday: the load lands there |
| An 8h task | split it: no day holds it |
| The user approves "1, 3", and 2 was to free the day that 3 fills | recompute, say the day is over, ask before writing 3 |
| At write time the task has a new due date set by a colleague | left as it is, reported |
| A `Deploy · ` event with no `Created by check-date` line, task closed | never deleted |
| A `Deploy · ` event that links two closed tasks and an open one | kept: its work is not finished |
