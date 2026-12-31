# Cases

Settings are the defaults, `focus_hours` is 6, working days Monday to Friday. These must give the verdict shown.

| Case | Verdict | Why |
|---|---|---|
| A production deploy Tuesday 10:00; a deploy already booked Tuesday 09:00 to 10:00 | blocked | two deploys in one half-day (`deploy_max_per_half_day` 1) |
| A production deploy Wednesday 16:30 | blocked | starts after `deploy_latest_start` 16:00 |
| A production deploy Thursday 10:00; Friday is time off | blocked | `deploy_need_next_day`; Thursday is also the last working day before time off (`deploy_block_before_off`) |
| A deploy at 17:00 that the client explicitly asked for, otherwise free day | ok | the client's start time lifts the time-of-day rule |
| A due date on a day with 5h meetings and tasks, plus a task with no estimate (1h) and 6h focus | over | 6h is exactly 100% before the new item; with it 7h of 6h, above 100% |
| A due date on a day with nothing planned | ok | 1h of 6h, 17% |
| A due date on a day with 4h planned, adding a 1h task | tight | 5h of 6h, 83%, above `tight_at` |
| A production deploy on a Saturday | blocked | non-working day; the next 3 free working-day options are returned |
| A client meeting requested on a public holiday | blocked | non-working day |
| A due date on Saturday | checked on Friday | previous working day |
| A staging deploy | ok | not a deploy |

## Load

Today is Monday. Each case is alone on its day.

| Case | Counts |
|---|---|
| A 4h task due Thursday, started last month | 4h on Thursday |
| A 2h task due Thursday, starting Wednesday | 2h on Wednesday |
| A 6h task in `client validation`, due Thursday | nothing |
| A parent with 3 open subtasks and no estimate, due Thursday | nothing; its subtasks count on their own days |
| A 1h task due Thursday; its deploy event Thursday 10:00 to 11:00, plus the 30min buffer | 1.5h: the event is longer |
| A 3h task due Thursday; the same deploy event | 3h: the estimate is longer |
| A task due last Friday | nothing; listed as overdue |

## Report

`report` from Monday to Sunday, same settings. Each case must print the line shown for its day.

| Case | Line |
|---|---|
| Tuesday: deploys booked 09:00 to 10:00 and 10:30 to 11:30, each with its 30min buffer, nothing else | `{Tuesday}: 3 / 6 (ok); deploy rules: 2 deploys in the morning` |
| Wednesday: 5h of meetings and tasks, no deploy | `{Wednesday}: 5 / 6 (tight); deploy rules: none` |
| Thursday: a deploy booked 16:30 to 17:30 with its buffer; Friday is time off | `{Thursday}: 1.5 / 6 (ok); deploy rules: deploy starts after 16:00, deploy before time off, next working day is time off` |
| Monday: a deploy booked 17:00 to 18:00 with its buffer, description has `Client time: client asked for 17:00` | `{Monday}: 1.5 / 6 (ok); deploy rules: none` |
| Friday is time off; Saturday and Sunday | no line |
