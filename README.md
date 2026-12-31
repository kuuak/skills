# skills

Claude Code skills for working through tickets (GitHub issues) with subagents: each ticket gets its own worktree and PR, and a fresh-eyes reviewer fixes what is wrong before a human sees it.

- `implement-tickets` — implement tickets, whether bugs, features or chores (GitHub issue ids, or a query like "ready-for-agent in milestone X"), in parallel subagents, one worktree and PR per ticket, then review, fix, and comment on each PR; add `and merge` to also fix the nits and merge
- `implement-epic` — implement an epic's sub-issues in dependency order on an epic branch (implement, review, fix nits, merge), then review the epic PR and mark it ready
- `review-pr` — review existing PRs in subagents that fix what is wrong and comment their findings
- `merge-dependabot` — land the open Dependabot PRs, merging each one directly or batching them into one branch and draft PR, taking minor and patch bumps and asking about each major
- `git-cleanup` — find a repo's stale worktrees, sibling checkout folders, branches and stashes, prove each one's work has landed or is obsolete, and remove the ones you approve
- `security-audit` — audit a site's repo and servers (read-only over SSH) for known vulnerabilities in its stack and signs of exploitation, then render the client PDF report and draft the email that carries it
- `security-audit-light` — a passive check-up of a site we built but no longer maintain: findings sorted into OK, to watch and to fix, and a client PDF with numbered actions and estimated hours the client ticks to order
- `check-date` — check a due date, a client meeting slot or a production deploy window against your calendar, ClickUp tasks and deploy rules before it is set or promised: ok, tight, over or blocked, with the reason and the next 3 free options; `report {first day} {last day}` prints load and broken deploy rules per working day (read only); `book` creates the deploy event with its buffer, and `HOLD ·` events for proposed meeting slots
- `workload-review` — go through all your open ClickUp tasks and your calendar, sort them (close, remove me, reassign, waiting, reschedule, keep) with proof, show the load per day for the next 6 weeks, and apply only the numbered decisions you approve
- `track-time` — measure the time you spent in Claude Code sessions (one session, a project, a date range), check it against what ClickUp already has, and log it on the tasks in 15-minute blocks, billable or not, once you approve the table

`implement-tickets`, `implement-epic`, `review-pr`, `git-cleanup` and `workload-review` are user-invoked: run them as `/implement-tickets 580 612`, `/implement-epic 42`, `/review-pr 701`, `/git-cleanup` (or `/git-cleanup branches stashes` to skip the worktrees), `/workload-review` (or `/workload-review 3` for 3 weeks). `merge-dependabot` also triggers on its own when you ask to merge or batch Dependabot updates, or run it as `/merge-dependabot [direct|batch] [branch]`. `security-audit` triggers when you ask for a security audit or whether a site is affected by a CVE, or run it as `/security-audit CVE-2026-109618 prod-host staging-host`; reports come out in the Superhuit house style (Instrument Sans, shipped in `security-audit/fonts/` under the SIL Open Font License and inlined by `render.sh`); add `--v2-layout` or `--v1-layout` to build a new report in the earlier monochrome or blue layout, to match one already delivered. `security-audit-light` triggers when you ask for a light audit or security check-up, or run it as `/security-audit-light https://example.ch`; fill in the hourly rate and maintenance plan in its `ESTIMATES.md` first. `track-time` triggers when you ask how long you spent on something or to log time on a ClickUp task ("track 30min billable", "log the time I spent this week"); it needs the ClickUp MCP connector, and its script reads the transcripts in `~/.claude/projects`.

`check-date` triggers whenever a date, meeting slot or deploy window is about to be proposed or set, or run it as `/check-date setup` (once, to create the config), `/check-date check 2026-12-18 deploy 1h Acme` (read only), `/check-date report 2026-12-14 2026-12-20` or `/check-date book ...`. It needs the Google Calendar and ClickUp MCP connectors.

### check-date settings

`working_days`, `focus_hours` and time off come from the shared file `~/.config/working-days/config.json` (below); `/check-date setup` reuses it when it exists, never overwrites it, and creates it when it is missing. Everything else is in `~/.config/check-date/config.json`, created by `/check-date setup`. A deploy or client meeting on a non-working day is blocked; a due date on one is checked on the previous working day.

| Setting | Default | Meaning |
|---|---|---|
| `deploy_max_per_half_day` | `1` | production deploys per half-day (morning / afternoon); overlapping deploys are never allowed |
| `deploy_latest_start` | `16:00` | no deploy starts later |
| `deploy_blocked_weekday_afternoons` | `[]` | ISO weekdays with no afternoon deploys, e.g. `[5]` |
| `deploy_block_before_off` | `true` | no deploy on the last working day before time off or a public holiday |
| `deploy_need_next_day` | `true` | the next working day must not be time off |
| `meeting_hours` | `09:00–12:00`, `14:00–17:00` | the only hours slots are proposed in |
| `meeting_min_notice` | 1 working day | how far ahead a slot must be |
| `hold_expiry` | 5 working days | older `HOLD ·` events the skill created are deleted on the next run |
| `tight_at` | `80%` | share of `focus_hours` above which a day is tight (above 100% it is over) |
| `waiting_statuses` | `["client validation"]` | ClickUp statuses in which a task waits on the client and adds no load |

A start time the client explicitly asked for lifts only the time-of-day deploy rules. Staging and preview deploys are not deploys. Add this line to your global `~/.claude/CLAUDE.md` so every session uses it:

> Before proposing or setting any date, meeting slot or deploy window, run `check-date`; client-facing slot proposals use only the options it returns.

### Shared working-days file

`~/.config/working-days/config.json` is not tied to any one skill: any skill may read it, and none should overwrite it without asking.

```json
{
  "working_days": [1, 2, 3, 4, 5],
  "focus_hours": 6,
  "time_off": ["2026-12-24", "2026-12-28..2027-01-01"],
  "public_holidays": ["2026-12-25"]
}
```

`working_days` are ISO weekday numbers (1 = Monday), `focus_hours` the hours of focused work per working day, `time_off` days off as `YYYY-MM-DD` or inclusive ranges `start..end`, `public_holidays` dates in the same form.

## Install

Link each skill folder into `~/.claude/skills/`. `implement-epic` and `review-pr` read the implementer, reviewer, and merger briefs from `implement-tickets`, so keep the three side by side; `security-audit-light` reuses `security-audit`'s render script and check sources the same way, and `workload-review` reuses `check-date`'s load rules, script and config:

```bash
git clone https://github.com/kuuak/skills.git
mkdir -p ~/.claude/skills
for skill in skills/*/; do ln -sfn "$PWD/$skill" ~/.claude/skills/"$(basename "$skill")"; done
```

`implement-tickets` was called `fix-issues` until November 2026. If you linked it under the old name, remove that link with `rm ~/.claude/skills/fix-issues`, then run the loop above again to link `implement-tickets`: `implement-epic` and `review-pr` read their briefs from `~/.claude/skills/implement-tickets/`.

The skills drive GitHub through the `gh` CLI, so it needs to be installed and signed in.

## Labels

The subagents track each ticket with four labels, created on first run when the repo lacks them: `ready-for-agent` → `in-progress` → `ready-for-review`, and `ready-for-human` when a ticket needs a decision only a person can make.

## Subagents

`implement-tickets`, `implement-epic` and `review-pr` pass a `model` on every subagent they start:

| Role | Model |
|---|---|
| implementer | `sonnet` |
| merger | `sonnet` |
| reviewer (per PR and the epic reviewer) | `opus`: it is the quality gate, so it keeps the strongest model |
| triage (reads the issue bodies, returns only the order table) | `sonnet` |
| orchestrator / dispatcher | the session's own model |

Each implementer, reviewer and merger ends with one line, followed only by its needs-decision questions verbatim, one per line:

```
PR <n> | <verdict or outcome> | held-back: none|<finding id>
```

Every other detail goes in the PR comment. A held-back security finding stays out of the PR and the issue: the line carries its id, and the orchestrator asks that subagent for the finding when it writes your report.

## License

[MIT](LICENSE)
