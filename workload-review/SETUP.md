# Setup

Creates `~/.config/workload-review/config.json`, on the first run or when the user asks. Create the directory if needed, never overwrite an existing file without asking.

If `~/.config/check-date/config.json` or `~/.config/working-days/config.json` is missing, run `/check-date setup` first: every load setting lives there.

| Setting | Default |
|---|---|
| `weeks` | `6` |
| `stale_after_days` | `30` |
| `exclude_lists` | lists of leave, expenses and training, as `{"id", "name"}` |
| `skip_undated_prefixes` | `[]`: names of standing items with no due date, such as `Volet` or `Pilotage` |

Find the lists by name, then show them to the user and let them correct the choice:

```sql
SELECT l.id, l.name, s.name AS space_name FROM cu.core.list l JOIN cu.core.space s ON s.id = l.space_id
WHERE NOT l.is_archived AND regexp_like(lower(l.name), 'off work|leave|vacation|vacances|cong|expense|frais')
```

`exclude_list_ids` in the queries means the `id` of each entry. The name is there for the reader.
