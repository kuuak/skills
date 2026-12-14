# Setup and settings

`/check-date setup` creates `~/.config/check-date/config.json` for a new user. Create the directory if needed, never overwrite an existing file without asking, and show the user the result.

## Where each setting lives

- `working_days` and `focus_hours`: read from `~/.config/daily-routine/config.json` when it exists, so they live in one place. If that file does not exist, ask the user for both and store them in check-date's own file.
- **Time off** (and public holidays): the same source the daily-routine skill uses, its `Off work` list. Read it the way daily-routine does; if it cannot be reached, ask the user for the days off in the next 4 weeks and say the check may miss some.
- Everything else lives in `~/.config/check-date/config.json`.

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
  "tight_at": 0.8
}
```

`meeting_min_notice` and `hold_expiry` are in working days. `deploy_blocked_weekday_afternoons` holds ISO weekday numbers (`[5]` for someone who works Fridays and does not want Friday afternoon deploys).

When `~/.config/daily-routine/config.json` does not exist, the file also holds `working_days` (ISO numbers, e.g. `[1,2,3,4,5]`) and `focus_hours` (hours of focused work per day), asked for during setup. Ask the user whether to change any default, and write the file.
