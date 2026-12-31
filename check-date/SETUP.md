# Setup and settings

`/check-date setup` creates `~/.config/check-date/config.json` for a new user. Create the directory if needed, never overwrite an existing file without asking, and show the user the result.

## Where each setting lives

- `working_days`, `focus_hours` and time off (days off, ranges, public holidays): the shared file `~/.config/working-days/config.json` (shape in the README). Setup reuses it when it exists and **never overwrites it**. When it is missing, setup asks the user for the values and creates it.
- Everything else lives in `~/.config/check-date/config.json`, which holds only check-date's own settings.

## Defaults

| Setting | Default |
|---|---|
| `deploy_max_per_half_day` | `1` |
| `deploy_latest_start` | `16:00` |
| `deploy_blocked_weekday_afternoons` | `[]` |
| `deploy_block_before_off` | `true` |
| `deploy_need_next_day` | `true` |
| `meeting_hours` | `09:00–12:00`, `14:00–17:00` |
| `meeting_min_notice` | 1 working day |
| `hold_expiry` | 5 working days |
| `tight_at` | `80%` |
| `waiting_statuses` | `["client validation"]` |

```json
{
  "deploy_max_per_half_day": 1,
  "deploy_latest_start": "16:00",
  "deploy_blocked_weekday_afternoons": [],
  "deploy_block_before_off": true,
  "deploy_need_next_day": true,
  "meeting_hours": [["09:00", "12:00"], ["14:00", "17:00"]],
  "meeting_min_notice": 1,
  "hold_expiry": 5,
  "tight_at": 0.8,
  "waiting_statuses": ["client validation"]
}
```

`meeting_min_notice` and `hold_expiry` are in working days. `waiting_statuses` are the ClickUp statuses in which a task waits on the client and adds no load; a config without the key uses the default. `deploy_blocked_weekday_afternoons` holds ISO weekday numbers (`[5]` for someone who works Fridays and does not want Friday afternoon deploys).

Ask the user whether to change any default, and write the file.
