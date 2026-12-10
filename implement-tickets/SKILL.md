---
name: implement-tickets
description: Implement tickets (GitHub issues: bugs, features, chores; ids, or a query like "ready-for-agent in milestone X") in parallel subagents, one worktree and PR per ticket, then have fresh-eyes subagents review, fix, and comment on each PR, and optionally fix the nits and merge.
disable-model-invocation: true
argument-hint: <ticket ids | query> [from <branch>] [and merge]
---

# implement-tickets

You are the **orchestrator**. You decide which tickets to implement, then run a **pipeline** of subagents: one implementer per ticket, one reviewer per PR the moment its implementer returns, and, in a **merging run**, one merger per reviewed PR. All code is written by the subagents.

The request: `$ARGUMENTS`

Bound every read: find files with the Grep tool (file names first, then content with a limit) and open them with Read `offset`/`limit`, not `cat`, `sed -n` over a whole file, or `grep -r`; cap command output (`| head`, `--json` with `jq`, `git log --oneline -n <k>`); never re-read a file already in context. Read issues only with field lists (`gh issue view <n> --json number,title,state,labels`, `gh issue list --json number,title,labels`): bodies and comments are read by the subagent that works the issue.

## 1. Resolve the ticket set

Tickets are GitHub issues.

- Ticket ids (`580`, `#580 #612`) are the set as given.
- A query becomes `gh issue list --state open --json number,title,labels` filters: `--label`, `--milestone`, `--assignee`, `--search`.
- The base branch is the one the request names (`from xyz`), else the repo's default branch. Every worktree starts from `origin/<base>` and every PR targets it.
- The run is a **merging run** when the request asks for it (`and merge`, "merge them"). Otherwise it ends at reviewed PRs for a human to merge.

The subagents move each ticket through the labels `ready-for-agent` → `in-progress` → `ready-for-review` (PR ready for human review) → closed once merged, in a merging run. A subagent that hands back a question instead of a PR or a merge uses `ready-for-human` (requires a human). Create whichever of these four the repo lacks (`gh label list`, then `gh label create <name>`).

**Done when:** you hold a list of open ticket numbers, a base branch that exists on origin, and all four labels exist.

## 2. Triage

Spawn one **triage** subagent (`general-purpose`, `model: sonnet`, in the foreground) with the ticket numbers, the base branch, and this step's rules up to the table. It reads each ticket with its comments (`gh issue view <n> --json title,body,labels,comments`) and returns only the table below and the question for each ambiguous ticket: the bodies stay in its context, not yours. For each ticket it writes the **acceptance criteria**: what must be true for it to close. When a ticket only describes a symptom, the criterion is "the symptom no longer reproduces". Flag each ticket that is:

- **ambiguous**: a criterion you cannot make checkable. It needs a question for the user.
- **blocked**: another ticket that is still open must land first, even one in this set. It sits out this run. Blockers come from two sources: dependencies written in the body or comments ("blocked by #612", "depends on #580"), and GitHub's own "blocked by" relationships, which `gh issue view` omits:

  ```bash
  gh api repos/{owner}/{repo}/issues/<n>/dependencies/blocked_by --jq '.[] | select(.state == "open") | .number'
  ```
- **in-flight**: an open PR already addresses it. It sits out this run.
- **overlapping**: likely to touch the same code as another ticket in the set. It still runs; the report plans the merge order.

Show the user the triage subagent's table (ticket, title, criteria, flags) plus the base branch and whether the run merges, and ask the questions for the ambiguous tickets. Wait for their go-ahead when the set came from a query, anything is flagged, or the run merges: a merging run lands on the base without asking again. A non-merging list of explicit ids with nothing flagged goes straight to step 3.

**Done when:** every ticket has been checked against both sources of blockers, every ticket left in the set has checkable criteria, and the user has approved the plan wherever approval was required.

## 3. Run the pipeline

Run at most **4 subagents at once**, all roles combined, unless the user sets another limit: parallel test suites compete for CPU, ports, and databases. When a slot frees, fill it in this priority: merger, reviewer, implementer. Each subagent is `general-purpose`, runs in the background, and gets the `model` its role names below. Each one reads its own brief, `IMPLEMENTER.md`, `REVIEWER.md`, or `MERGER.md`: your prompt hands it the path, and your context stays free for the pipeline.

**Implementer** (`model: sonnet`) prompt, one per ticket:

- the ticket number, the base branch, and the acceptance criteria from triage
- `Read <this skill's base directory>/IMPLEMENTER.md and follow it.`

When an implementer returns a PR, spawn its **reviewer** (`model: opus`: the reviewer is the quality gate, so it keeps the strongest model) right away, before you start queued implementers. Reviewer prompt:

- the PR number, the ticket number, and the worktree's absolute path (`git worktree list | grep 'ticket/<n>-'`)
- `Read <this skill's base directory>/REVIEWER.md and follow it.`

The reviewer's prompt contains exactly those lines and nothing from the implementer's report: it judges the PR against the ticket, never against the implementer's intent, and that independence is its whole value.

In a merging run, spawn a **merger** (`model: sonnet`) when a reviewer returns verdict `ready to merge` with `held-back: none`. Mergers run one at a time, the **merge lane**: each one updates its branch against a base no other merger is moving. Overlapping PRs take the lane in the order triage planned; the rest in the order their reviews finish. Merger prompt:

- `PR <pr>, ticket <n>, worktree <absolute path>`
- `Read <this skill's base directory>/MERGER.md and follow it.`

A merger returning `blocked by branch protection` or `merge not permitted` closes the merge lane: every later merge would hit the same rule, so the remaining reviewed PRs wait for the user.

Every subagent returns one line, `PR <n> | <verdict or outcome> | held-back: none|<finding id>`, followed only by its needs-decision questions, one per line. Record the line and its questions for the report: an implementer's question, a reviewer's question, a merger's hand-back. The details stay in the PR comment; you never read it to build your status.

**Done when:** every ticket has ended in a reviewed PR (merged, in a merging run with the lane open) or a recorded question.

## 4. Report

Confirm each review comment is on its PR (`gh pr view <pr> --json comments --jq '.comments[] | select(.body | startswith("## Automated review")) | .url'`), every merged ticket is closed, every other ticket with a PR carries `ready-for-review`, and every handed-back ticket carries `ready-for-human`; swap any still on `in-progress` yourself, and `gh pr ready` any reviewed PR still in draft. Then give the user the report, decisions first:

1. **Decisions**: every implementer question, review finding needing a decision, security finding held back, and merger hand-back, numbered so the user can answer by number. Write each as the decision, its options, and your recommendation. For each held-back id, ask its subagent for that one finding (SendMessage: `Send held-back finding <id>.`): it goes in the user's report alone, never on the PR or the ticket. Leave the section out when there are none.
2. One table:

   | Ticket | PR | Review comment | Fixed | Open | Status |
   |-------|----|----------------|-------|------|--------|

3. The tickets that sat out and why, a merge order for the overlapping PRs still open, and the worktree paths still on disk.

**The run ends here.** Follow-up work (ops, ssh, Notion, ClickUp, a new batch of issues) goes in a fresh session; when an epic grows, start a new `/implement-epic` run instead of resuming this session.
