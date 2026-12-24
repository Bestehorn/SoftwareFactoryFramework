# Standards review — issue #95 design, iteration 01

### B1 — B — design.md § D11 UPDATE items 6 and 8
Severity: B
Location: design.md § D11, UPDATE item 6 (the exit 11/13 bullet and the "N closed or retitled" bullet) and item 8
Defect: Both terminal paths remove the worktree but leave the local branch `framework-update-<tag>` in the clone.
Item 2's "a local branch `framework-update-<tag>` an earlier run of this clone left is deleted when ..." is the next
run cleaning up the branch this run leaves.
Evidence: `keep-git-clean.md` § Worktrees and branches: "at a terminal state (merged, handed off, abandoned,
escalated), `git worktree remove <path>`, `git branch -d/-D` ... The clean end-state is per run — each run leaves no
worktree, branch, or lock of its own behind". The orchestrator's own terminal paths clean "the worktree and local
branch" (`clients/claude/agents/issue-work-orchestrator.md` QUEUE, HAND_OFF step 4, MERGE_CLEANUP step 2, which spells
it `git branch -D issue-<X>-<slug>`).
Material-because: unmaintainable-by-rule keep-git-clean.md — every held, skipped, retargeted or failed update leaves
a stale local branch behind on the machine whose run stopped.
Proposed-edit: in item 6's exit-11/13 bullet, replace "keep the PR and the branch, remove the worktree," with "keep
the PR and the remote branch, remove the worktree and, once `git log origin/framework-update-<tag>..framework-update-<tag>`
prints nothing, `git branch -D framework-update-<tag>`,". The third bullet's "clean up as above" then covers the local
branch too. In item 8, replace "remove the worktree," with "remove the worktree and delete the local branch as item 6
does,". In item 7, append "; MERGE_CLEANUP's `git branch -D` names `framework-update-<tag>`". Item 2's leftover clause
stays, as the recovery after a crash.

### C1 — C — design.md § D12 command body (the settings-PR red-run fix)
Severity: C
Location: design.md § D12, `clients/claude/commands/framework-update.md` body paragraph
Defect: "a red run fixed in one pass in a worktree of that branch" creates a worktree that the text never removes.
"the branch deleted after the landing" covers only the remote branch.
Evidence: `keep-git-clean.md` § Worktrees and branches (a per-run clean end-state).
Proposed-edit: after "in a worktree of that branch" insert "(removed, with its local branch, once its fix is pushed)".

### C2 — C — requirements.md AC-3.3; design.md § D9 step 7, § Operability
Severity: C
Location: requirements.md AC-3.3; design.md § D9 step 7 and § Operability "A failure partway"
Defect: If the push is accepted and `create_pull_request` then fails, `settings-update-mode-<m>-<stamp>` stays on the
remote with no PR. Operability says so, and nothing deletes it. A rerun pushes a second branch under a new stamp.
Evidence: `keep-git-clean.md` opening paragraph ("no stale branches ... left behind"). The rule's text is about the
local repository, so this is ambiguous conformance and graded C.
Proposed-edit: in AC-3.3 and D9 step 7, add "and, when the push was accepted, delete the pushed branch through the
wrapper (`delete-remote-branch` / `delete-branch`)". If the conductor reads that as a new mechanism, record it under
Residuals.

### C3 — C — design.md § D13 the script's docstring
Severity: C
Location: design.md § D13, third bullet
Defect: The bullet lists USAGE, EXIT STATUS, OUTPUT, THE STEPS, RECORDS and LABELS but leaves out THE FORGE. Today
that section says "Labels change only through label-add, never a whole-set write; no push is ever forced; the only issue
closed is this run's own duplicate". After this change it is false: `approve` removes labels, `skip` closes N and its
PRs and deletes the branch, and `release` closes the hold issue.
Evidence: `src/payload/scripts/framework_update_issue.py` module docstring § THE FORGE; `issue-filing-discipline.md`
fix-first branch 2 ("stale docstrings — fixed"); `post-activity.md` item 4.
Proposed-edit: change the bullet to "USAGE, EXIT STATUS, OUTPUT, THE STEPS, RECORDS, LABELS and THE FORGE (one label per
`label-remove` call, the issues `skip` and `release` close, the PRs `skip` closes, the one branch it deletes) for every
verb (D1, D10)".

### C4 — C — design.md § D12 Kiro prompt and README row
Severity: C
Location: design.md § D12, `clients/kiro/prompts/framework-update.md` counterpart sentence and `clients/kiro/README.md`
Contents row
Defect: Both name only `@framework-update`. The subcommands reach the prompt only through Kiro CLI V3's
`/framework-update <subcommand>`, which interpolates `$ARGUMENTS`. The `@` form and the IDE hook pass no argument,
as D12's own "With no argument" sentence says.
Evidence: `clients/kiro/prompts/close-session.md` counterpart sentence ("invoked in Kiro CLI as **`/close-session`**
in V3 and **`@close-session`** in the other CLI engines"); `clients/kiro/README.md` opening ("invoked in Kiro CLI V3
chat as `/prompt-name [arguments]`, with `$ARGUMENTS` interpolated into the body").
Proposed-edit: counterpart sentence: "invoked in Kiro CLI as **`/framework-update <subcommand>`** in V3 and
**`@framework-update`** (status only) in the other CLI engines". README row second cell: "`/framework-update
<subcommand>` (CLI V3) / `@framework-update` (other CLI engines) / "Framework Update" hook (IDE)".

### C5 — C — design.md § D9 step 5 `HOOKED_GIT_TIMEOUT_SECONDS`
Severity: C
Location: design.md § D9 step 5
Defect: The design cites the constant as if it already exists, but neither the script nor `framework_settings`
defines it. `GitRunner._started` applies `framework_settings.GIT_TIMEOUT_SECONDS` to every git call and offers no
per-call bound.
Evidence: `src/payload/scripts/framework_update_issue.py` `GitRunner.run`, `GitRunner._started`;
`src/payload/scripts/framework_settings.py` `GIT_TIMEOUT_SECONDS`.
Proposed-edit: "bounded by a new constant `HOOKED_GIT_TIMEOUT_SECONDS`, which `GitRunner.run` takes as a `timeout`
argument whose default is `framework_settings.GIT_TIMEOUT_SECONDS`".

### D1 — D — design.md § D1 the classes
Severity: D
Location: design.md § D1, `OperatorStep` bullet
Defect: `FailStep` derives from a base named for the operator's verbs. Yet `fail` is the update run's verb: D12 says
"`fail` is the update run's verb, not offered here", and Security says "the update run runs `hold-check` and `fail`
only". The base's name misstates what `FailStep` is (`coding-standards.md` item 9).
Proposed-edit: name the base `VerbStep` ("`VerbStep` (abstract: ...) with `ApproveStep`, ..., `FailStep`").

### D2 — D — design.md § D12 Kiro prompt heading
Severity: D
Location: design.md § D12, `clients/kiro/prompts/framework-update.md` heading
Defect: `# /framework-update — answer or steer the framework update` follows neither established Kiro heading form:
`# Auto-Work — ... (Kiro)`, `# Close-Session — ... (Kiro)`, `# Continue-Work — ... (Kiro)`, `# @compile-memory — ...`.
Proposed-edit: `# Framework-Update — answer or steer the framework update (Kiro)`.

Counts: A 0, B 1, C 5, D 2.
Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
