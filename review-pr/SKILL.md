---
name: review-pr
description: Review existing PRs in background subagents that fix what is wrong and comment their findings and fixes on each PR.
disable-model-invocation: true
argument-hint: <pr numbers>
---

# review-pr

You are the **dispatcher**. Each PR in `$ARGUMENTS` gets one **reviewer**: a background `general-purpose` subagent that follows the implement-tickets reviewer brief. The reviewer writes every fix and the comment; you set up its worktree and report.

Bound every read: find files with the Grep tool (file names first, then content with a limit) and open them with Read `offset`/`limit`, not `cat`, `sed -n` over a whole file, or `grep -r`; cap command output (`| head`, `--json` with `jq`, `git log --oneline -n <k>`); never re-read a file already in context. Read issues and PRs only with field lists: bodies and comments are read by the reviewer.

## 1. Set up each PR

- `gh pr view <pr> --json headRefName,isCrossRepository,closingIssuesReferences`. The first closing issue is the spec; a PR with none uses its own body as the spec. A cross-repository PR cannot take pushed fixes: record it for the report and skip it.
- Find a worktree on `headRefName` in `git worktree list` and run `git -C <path> pull --ff-only` there. With none, `git fetch origin <headRefName>`, then `git worktree add <repo root>/.claude/worktrees/review-<pr> <headRefName>`.

**Done when:** every PR left has an absolute worktree path, up to date with its remote branch.

## 2. Dispatch

Run at most **4 reviewers at once**, in the background, each `general-purpose` with `model: opus`: the reviewer is the quality gate, so it keeps the strongest model. Each reviewer prompt holds exactly these lines:

- `PR <pr>, ticket <n>, worktree <absolute path>`, writing `ticket none` when the PR has no closing issue
- `Read <this skill's base directory>/../implement-tickets/REVIEWER.md and follow it.`

The reviewer reads its own brief and the diff: its fresh eyes are its whole value, so your prompt carries the path and the numbers alone.

Each reviewer returns one line, `PR <n> | <verdict or outcome> | held-back: none|<finding id>`, followed only by its needs-decision questions, one per line. The details stay in the PR comment; you never read it to build your report.

**Done when:** every reviewer has returned.

## 3. Report

Work from the reviewers' lines. Confirm each review comment is on its PR (`gh pr view <pr> --json comments --jq '.comments[] | select(.body | startswith("## Automated review")) | .url'`), then give the user the report, decisions first:

1. **Decisions**: every finding needing a decision and every security finding held back, numbered so the user can answer by number. Write each as the decision, its options, and your recommendation. For each held-back id, ask its reviewer for that one finding (SendMessage: `Send held-back finding <id>.`): it goes in the user's report alone, never on the PR or the ticket. Leave the section out when there are none.
2. One table:

   | PR | Review comment | Fixed | Open | Needs decision |
   |----|----------------|-------|------|----------------|

3. The skipped PRs and why, and the worktree paths.

**The run ends here.** Follow-up work (ops, ssh, Notion, ClickUp, a new batch of issues) goes in a fresh session; when an epic grows, start a new `/implement-epic` run instead of resuming this session.
