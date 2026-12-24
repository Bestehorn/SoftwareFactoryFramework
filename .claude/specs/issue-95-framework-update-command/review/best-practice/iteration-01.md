# Best-practice review — issue #95 design, iteration 01

No MCP documentation server covers git, GitHub, GitLab, CommonMark or CPython: sources are the worktree's
`docs/api-reference/` and the official web documentation, read 2026-12-24.

### BP-C1 — C — design.md § D9 step 7 (AC-3.3)

Severity: C
Location: design.md § D9 step 7
Defect: Step 7 runs `git worktree remove --force` unconditionally and relies on it alone to drop the worktree's
registration. When step 3 never added the worktree, the remove fails inside the `finally` and its error replaces the
step's own. When the remove fails on Windows because a file is still open, the Python 3.9 `TemporaryDirectory` exit
raises `PermissionError`. One way a file stays open: a hook process keeps running after `HOOKED_GIT_TIMEOUT_SECONDS`
expires, because `subprocess.run` kills only git. When the directory is deleted instead, the clone keeps a stale
`.git/worktrees/` entry, and `gc.auto 0` (`keep-git-clean.md`) means nothing prunes it automatically.
Evidence: git-scm.com/docs/git-worktree: "If a working tree is deleted without using `git worktree remove`, then its
associated administrative files ... will eventually be removed automatically (see `gc.worktreePruneExpire` ...), or you
can run `git worktree prune` in the main or any linked worktree to clean up any stale administrative files."
docs.python.org/3/library/subprocess.html, `run`: "If the timeout expires, the child process will be killed and waited
for." docs.python.org/3/library/tempfile.html: *ignore_cleanup_errors* covers "a `PermissionError` removing open files
on Windows", "Added in version 3.10"; the project's floor is Python 3.9 (`tech-stack.md`).
Material-because: a risk worth one sentence. The cases in the Testing Strategy (a refused push, a failed `set_value`)
do not reach it, so the change cannot depend on it.
Proposed-edit: replace step 7 with "7. In a `finally`: when step 3 added the worktree, `git worktree remove --force
<dir>/worktree` from the project root, a failure of it logged and never raised over the step's own error; then the
temporary directory goes, then `git worktree prune`, so no registration outlives the step."

### BP-C2 — C — design.md § D5 step 4 (DL-002)

Severity: C
Location: design.md § D5 step 4; § D2 operation table
Defect: `skip` closes N with #93's `close_issue`, which on GitHub is `update-issue N --state closed` and sends no
`state_reason`. GitHub's record of the close therefore carries no won't-do reason, although DL-002 calls this close
won't-do and GitHub's API has a reason for exactly that (`not_planned`).
Evidence: docs/api-reference/github/rest/issues.md, "Update an issue": `state_reason`, "one of: `completed`,
`not_planned`, `duplicate`, `reopened`". docs.github.com/en/rest/issues/issues#update-an-issue: "The reason for the
state change. Ignored unless `state` is changed." `src/payload/scripts/github_api/families/issues.py` lists
`state_reason` among the record's body members. `github_api/commands/call.py` `DESTRUCTIVE_OPERATIONS` gates
`issues/update` only when the `labels` member is given. `merge_steward.py` already sends a `state_reason` when it
closes. GitLab has no close reason.
Material-because: a better-supported alternative. `Filing._skipped` reads any closed update issue as skipped, so no
behaviour depends on the reason.
Proposed-edit: in D5 step 4 and in D2's table, "close N: GitHub `call issues/update --path issue_number=N -f
state=closed -f state_reason=not_planned`, GitLab `issue close N`". If the conductor counts the extra argv as scope,
record it under Residuals.

### BP-D1 — D — design.md § D11 step 2

Severity: D
Location: design.md § D11 step 2
Defect: `git worktree add .claude/worktrees/issue-<N> -b framework-update-<tag> origin/framework-update-<tag>` puts
`-b` after the path. git-worktree's SYNOPSIS is `git worktree add ... [(-b | -B) <new-branch>] <path> [<commit-ish>]`,
and the phrase tests will pin whatever the text says.
Proposed-edit: `git worktree add -b framework-update-<tag> .claude/worktrees/issue-<N> origin/framework-update-<tag>`.

Verdict: READY — CLEAN (0 A, 0 B; 2 C, 1 D)
