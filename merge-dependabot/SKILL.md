---
name: merge-dependabot
description: Merge the open Dependabot PRs, either one by one after checking each (direct path) or applied together on one branch and PR (batch path). Handles npm, GitHub Actions, Composer, pip and other ecosystems; merges minor and patch bumps, asks about each major. Use when the user says "merge dependabot PRs", "apply dependabot updates" or "batch dependabot".
---

# merge-dependabot

Land the open Dependabot PRs. Each update is classified by semver bump; majors need the user's yes. Then it takes one of two paths:

- **Direct path**: merge Dependabot's own PRs, one at a time, each after its check passes. No new branch, no new PR.
- **Batch path**: apply all updates on one branch, open one PR that closes the Dependabot PRs.

## Arguments

```
/merge-dependabot [direct|batch] [branch-name]
```

- `direct` or `batch` — the path when two or more PRs apply; when left out, Phase 4 picks it. A single PR always takes the direct path.
- `branch-name` — batch path only, the target branch (default: `chore/dependabot-updates`)

## Phase 1 — Preflight

1. Confirm you are inside a git repository.
2. Read the base branch from GitHub, which does not depend on git's language setting:
   ```bash
   gh repo view --json defaultBranchRef -q .defaultBranchRef.name
   ```
   An empty result stops the run: report it rather than guess.
3. Fetch it, so every later step works from the remote tip, not a local copy that may lag:
   ```bash
   git fetch origin <base>
   ```

## Phase 2 — Enumerate, classify and check

Fetch all open Dependabot PRs:

```bash
gh pr list --author "app/dependabot" --state open \
  --json number,title,url,headRefName,baseRefName,mergeStateStatus,labels
```

For each PR, extract the version bump from the title (standard format: `bump <pkg> from <old> to <new>` — some PRs list multiple packages; extract all pairs).

**Semver classification rule:**

Given `old` → `new`:
1. Parse both as `MAJOR.MINOR.PATCH` (strip leading `v` if present).
2. If `MAJOR` changes → **major**.
3. If `MAJOR` is the same and `MINOR` changes → **minor**.
4. If both are the same and only `PATCH` changes → **patch**.

For packages at `0.x.y`: treat a `MINOR` bump as **major** (breaking changes are common in pre-1.0 packages).

**Ecosystem detection** from `headRefName`:
- `dependabot/npm_and_yarn/…` → npm
- `dependabot/github_actions/…` → GitHub Actions
- `dependabot/composer/…` → Composer
- `dependabot/pip/…` or `dependabot/poetry/…` → pip
- Anything else → generic

**Check each PR**, so both paths start from the same facts:

```bash
gh pr diff <n> --name-only   # files the PR touches
gh pr checks <n>             # CI state
```

- **Files**: a Dependabot PR touches only the files its ecosystem manages: manifests and lock files, workflow and composite-action files under `.github/` for Actions, `Dockerfile`s and compose files for Docker, `.tf` files for Terraform, a submodule pointer for git submodules. Any other file marks the PR **odd**: report it and leave it out.
- **CI**: passing, pending, failing (name the failing check), or none. With no CI, `gh pr checks` prints "no checks reported" and exits 1: that is none, not failing.
- **State**: `mergeStateStatus` — `CLEAN`, or `BEHIND` / `DIRTY` (needs a rebase).

**Output a classification table** before doing anything, each PR number a link to its `url`:

| PR | Package(s) | Old → New | Type | Ecosystem | CI | State |
|----|-----------|-----------|------|-----------|----|-------|
| [#n](url) | name | x.y.z → a.b.c | patch/minor/major | npm | pass | CLEAN |

## Phase 3 — Confirm majors

For each **major** bump, ask the user one at a time with the following context:

- The exact version change
- A one-sentence summary of what changed (check the PR body for release notes / breaking change callouts)
- Your recommendation (skip or include)

Wait for a yes/no answer before moving on to the next major. An approved major goes down the same path as the minor and patch updates.

## Phase 4 — Choose the path

The **applicable PRs** are the minor and patch ones plus the approved majors, minus odd ones.

- **None** → report the table and stop.
- **One** → direct path. A batch PR for a single update is a copy of the PR Dependabot already opened.
- **Two or more, path given as an argument** → that path.
- **Two or more** → ask the user, with your recommendation:
  - Recommend **direct** when the PRs touch different lock files, or there are three or fewer. Each keeps its release notes and closes as merged.
  - Recommend **batch** when many PRs touch the same lock file. Each direct merge makes the rest conflict, so Dependabot rebases every one and CI runs again each time; the batch path runs CI once.

## Direct path

### D1 — Get the go-ahead

Show the applicable PRs in merge order (patch, then minor, then major; one ecosystem at a time), with the repo's merge method:

```bash
gh api repos/{owner}/{repo} --jq '{squash: .allow_squash_merge, merge: .allow_merge_commit, rebase: .allow_rebase_merge}'
git log --oneline -10 origin/<base>   # "(#n)" subjects with no merge commits = squash
```

One yes from the user covers the whole list.

### D2 — Merge each PR in turn

For each PR, in order:

1. **Rebase if needed.** Re-read its state with `gh pr view <n> --json state,mergeStateStatus,headRefOid`; the merge before it may have changed it. Right after a merge GitHub reports `UNKNOWN` while it recomputes: re-read every few seconds until it settles. When it is `BEHIND` or `DIRTY`, ask Dependabot to rebase:
   ```bash
   gh pr comment <n> --body "@dependabot rebase"
   ```
   Dependabot pushes a new commit within a few minutes; wait until `headRefOid` changes, then continue. It may instead close the PR (an earlier merge already brought the dependency up to date) or reply that it cannot rebase (someone else pushed to the branch): watch `state` and its reply comment too. Closed, declined, or no new commit after 15 minutes: record it as left for later and move on.
2. **Wait for CI.** `gh pr checks <n> --watch` (run it in the background; it can take minutes). Right after a rebase the new commit may have no checks yet: give them a minute to appear. A failing check skips the PR: record the check name and move on. When the repo has no CI, run its checks yourself instead: check the PR out in a temporary worktree (`git fetch origin <headRefName>`, `git worktree add <tmp> origin/<headRefName>`), install from the lock file and run the repo's own checks as in B3, then remove the worktree. Never merge a PR nothing has checked.
3. **Merge** with the repo's method (`--squash`, `--merge` or `--rebase`), deleting Dependabot's branch:
   ```bash
   gh pr merge <n> --squash --delete-branch
   ```
   A refused merge (`BLOCKED` on a required review, say) skips the PR: record GitHub's reason and move on.

### D3 — Report and update

1. If the current checkout is on `<base>` with a clean tree, fast-forward it: `git pull --ff-only`.
2. Report a table of every PR from Phase 2: merged (with the merge commit), skipped (major declined, odd, failing check name), or left for later.

## Batch path

### B1 — Create the branch

Check the branch does not exist yet:

```bash
git branch --list <branch-name>
git ls-remote --heads origin <branch-name>
```

**If it exists → abort.** Tell the user which branch exists and ask them to either delete it or supply a different name via `/merge-dependabot batch <new-branch>`.

Fetch each applicable PR's branch, which B2 diffs as `origin/<dep-branch>`, then cut the batch branch from the fetched remote tip:

```bash
git fetch origin <dep-branch> <dep-branch> ...
git checkout -b <branch-name> origin/<base>
```

### B2 — Apply updates

Apply every applicable PR. Strategy varies by ecosystem.

#### npm / yarn

The key insight: dependabot branches are often **stale** — they were cut from an older base commit and carry a large diff of unrelated work. **Never merge or cherry-pick the full branch.** Extract only the dependency changes.

**Step 1 — Identify direct dep changes** (changes to `package.json` / `yarn.lock` that touch the `dependencies`/`devDependencies`/`overrides` fields):

```bash
git diff $(git merge-base origin/<base> origin/<dep-branch>) origin/<dep-branch> -- package.json
```

If the diff touches `package.json`, apply that change to the working tree manually (edit the version string).

**Step 2 — Identify transitive-only changes** (only `package-lock.json` / `yarn.lock` changed, `package.json` unchanged):

Collect the package names from the PR title. Then:

```bash
npm update <pkg1> <pkg2> ... --package-lock-only
```

Or for yarn:

```bash
yarn upgrade <pkg1> <pkg2> ...
```

**Sub-projects** (e.g., `/wordpress`, `/backend`): apply the same logic per sub-project directory, running the update command in that directory.

If a dependabot PR removes a package (e.g., `serialize-javascript` removed when it was no longer needed by an updated dependency), verify after `npm update` that the package is gone from the lock file:

```bash
node -e "const l=require('./package-lock.json'); console.log(l.packages['node_modules/<pkg>']?.version ?? 'removed');"
```

#### GitHub Actions

Actions bumps only touch `.github/workflows/*.yml`. Extract the diff cleanly:

```bash
git diff $(git merge-base origin/<base> origin/<dep-branch>) origin/<dep-branch> -- .github/workflows/
```

Apply the diff with `git apply` or by editing the file directly. Only the `uses:` line version strings should change.

#### Composer

```bash
git diff $(git merge-base origin/<base> origin/<dep-branch>) origin/<dep-branch> -- composer.json
```

Apply the version change in `composer.json`, then regenerate the lock file:

```bash
composer update <vendor>/<package> --no-install
```

#### pip / Poetry / other

Extract the exact diff and apply it directly:

```bash
git diff $(git merge-base origin/<base> origin/<dep-branch>) origin/<dep-branch> -- requirements.txt pyproject.toml
```

Apply with `git apply` or edit the file. For Poetry, run `poetry lock --no-update` afterwards to refresh `poetry.lock`.

#### Generic fallback

For any ecosystem not listed above: extract the diff of only the manifest/lock files from the dependabot branch and apply it with `patch`. If the diff does not apply cleanly, flag the conflict to the user.

### B3 — Verify

1. Confirm the target versions landed. For npm:
   ```bash
   node -e "
     const l = require('./package-lock.json');
     ['pkg1','pkg2'].forEach(p => console.log(p, l.packages['node_modules/'+p]?.version));
   "
   ```
   For other ecosystems: re-read the changed manifest and confirm the version strings match expectations.
2. Install from the lock file (`npm ci`, `composer install`, …) and run the repo's own checks: the typecheck, lint and test commands its CI workflow runs (or its `package.json` scripts). A failure stops the run before the commit; report it.

### B4 — Commit

Stage only the dependency manifests and lock files:

```bash
git add package.json package-lock.json wordpress/package-lock.json  # adjust as needed
```

Commit message format:

```
chore(deps): apply dependabot minor/patch updates

<Ecosystem>:
- <package> <old> → <new> (patch|minor)
- <package> removed (no longer needed by <other-package>)

<Ecosystem>:
- <package> <old> → <new> (minor)

Closes #<n>, closes #<n>, closes #<n>
Skipped: #<n> (<package> <old>→<new>, major — requires separate migration)
```

### B5 — Push and open draft PR

```bash
git push -u origin <branch-name>
gh pr create \
  --title "chore(deps): apply dependabot minor/patch updates" \
  --body "$(cat <<'EOF'
## Summary

Batch of Dependabot minor/patch updates applied to a single branch.

| Package | Change | Type | Ecosystem |
|---------|--------|------|-----------|
| name | old → new | patch | npm |

Closes #n, closes #n

## Skipped

| PR | Package | Reason |
|----|---------|--------|
| #n | name | major bump — requires dedicated migration |

## Test plan
- [ ] CI passes
- [ ] App builds locally
EOF
)" \
  --draft \
  --base <base>
```

Return the PR URL to the user.

### B6 — Merge and clean up (when the user asks)

1. Confirm every check passes: `gh pr checks <pr>`.
2. Mark it ready and merge it with the repo's method (see D1):
   ```bash
   gh pr ready <pr>
   gh pr merge <pr> --squash --delete-branch
   ```
3. Confirm each Dependabot PR it closes reads `CLOSED`: `gh pr view <n> --json state`.
4. Delete what is left: the local batch branch (`git branch -D <branch-name>` after switching to `<base>` and `git pull --ff-only`), and each closed Dependabot PR's branch still on the remote (`git ls-remote --heads origin 'dependabot/*'`, then `git push origin --delete <branch>`).

When `gh pr ready` or a remote branch delete is refused, give the user the exact command to run.
