# spec-review-agent — design review iteration 01 (whole-artefact), issue #171

### B1 — UB-1 contradicts AC-1.1 and AC-2.1 for a tag that a closed update issue and the lock both hold
Severity: B
Location: requirements.md § Unchanged behaviour UB-1; design.md § D3 (`decide` order, `file` placement)
Defect: An update applied through its update issue leaves that issue closed (`clients/claude/agents/issue-work-orchestrator.md` UPDATE section, "N closed"), and `Filing._skipped` reads any closed update issue of the tag as skipped; after `rollback` the lock holds the same tag, and D3 then answers `held <tag>: rolled-back` in both readers — `decide` step 2 runs before `_is_kept`, so a listing replaces the kept `held skipped` record, and the trunk-hold branch returns before `Filing.run` reaches `_skipped` — while UB-1 states the closed issue SHALL CONTINUE TO read as `skipped` in the check and in `file`.
Material-because: The ask's UB-1 is contradicted on a reachable path; a UB-1 test with a lock that holds the tag fails against AC-1.1 and AC-2.1.
Proposed-edit: UB-1 → "A closed update issue of a tag the trunk's lock does not hold SHALL CONTINUE TO make `file` record `held <tag>: skipped` (`Filing._skipped`), and the check SHALL CONTINUE TO keep that record while it names the newest tag and the working tree's lock does not hold that tag (`framework_update_check._is_kept`); a tag the lock holds answers as AC-1.1 and AC-2.1 state."

### B2 — UB-4 keeps `verify`, `plan` and `apply` unchanged for a lock with no hold; AC-4.1 and AC-3.2 change them
Severity: B
Location: requirements.md § Unchanged behaviour UB-4; AC-4.1; AC-3.2
Defect: AC-4.1 fires on a lock that "holds no hold for that newer tag" — a lock with no hold at all qualifies — and makes `verify` print `unheld rollback` and exit with the drift status, and `plan`/`apply --rollback` accept an older tag on such a lock, while UB-4's first sentence states that a lock with no hold behaves as today in `plan`, `apply` and `verify`.
Material-because: UB-4 and AC-4.1 cannot both hold, so the unchanged-behaviour clause is contradicted by the change's own criteria.
Proposed-edit: In UB-4 replace "and in `plan`, `apply`, `verify` and `status`." with "and in `plan` and `apply` without `--rollback`, in `verify --offline`, in `status`, and in `verify` but for the `unheld rollback` line of AC-4.1."

### C1 — AC-4.1 states the drift status where D7 exits with the error status
Severity: C
Location: requirements.md AC-4.1; design.md D7 "The lines"
Defect: D7 prints the history line before `check_release` and says it "shows even when the release half then fails with the error status", so `verify` exits 1, not 20, when the source or cache step fails; AC-4.1 states the drift status unconditionally.
Proposed-edit: AC-4.1 end → "…and exit with the drift status, or with the error status when the release half fails."

### C2 — UB-3's "creates" is false for `plan`/`apply --rollback` on a clone without a filled cache
Severity: C
Location: requirements.md UB-3; design.md § Correctness Properties UB-3
Defect: `UpdateCommand.update_plan` → `release_cache` → `CacheGit.ensure` (`init --bare` when missing) and `ensure_release`, whose fetch of `git.FETCH_REFSPECS` (`refs/tags/v*:refs/tags/v*`) creates tags in the bare cache; the ask's UB-3 is "never deleted or moved", which the unforced refspec keeps.
Proposed-edit: UB-3 → "no verb of this change deletes or moves a tag in the project or in the bare cache"; Correctness UB-3 → "every ref `refs/tags` lists before … is listed after, naming the same object".

### C3 — `RollbackCommand(Command)` calls a `ReleaseCommand` method
Severity: C
Location: design.md D4 "The verb", "Steps" step 3
Defect: `checked_project_git` is defined on `commands.ReleaseCommand`, not on `Command`; D4 bases the verb on `Command` and moves only the tree check to a shared helper.
Proposed-edit: Step 3 → "the top-level check of `ReleaseCommand.checked_project_git`, moved to `Command` so both kinds call it."

### C4 — `git revert --abort` does not restore a tree that a refusing hook edited
Severity: C
Location: requirements.md AC-3.3 last sentence; design.md D4 paragraph after step 10
Defect: A single revert's `--abort` runs `git reset --merge HEAD` (git `sequencer.c` `rollback_single_pick` → `reset_merge`), and git-reset documents for `--merge`: "If a file that is different between <commit> and the index has unstaged changes, reset is aborted" — the state a formatting pre-commit hook leaves when it rewrites a staged file and exits non-zero.
Proposed-edit: AC-3.3 last sentence → "Any failure after the revert began SHALL run `git revert --abort` and exit with the error status."; D4: "so `HEAD`, the index and the working tree are as they were unless a hook left an unstaged edit of a staged file, on which `--abort` fails (git-reset `--merge`)."

### C5 — The AC-4.3 oracle does not check what AC-4.3 states
Severity: C
Location: design.md § Correctness Properties AC-4.3
Defect: `fx.isolation_failures` (`call_isolation_failures`) checks the prefix, the environment, the directory, the shell and standard input only, not that a call names no cache or source.
Proposed-edit: "integration: the history read is one `cat-file --batch` that passes `fx.isolation_failures`, carries no `--git-dir=` option and is fed the one name `HEAD^1:config/framework-lock.json`."

### C6 — AC-2.1 omits the trunk's `update.mode` `off`
Severity: C
Location: requirements.md AC-2.1; design.md D3 "`file`"
Defect: `file_step` returns `OFF_OUTCOME` (exit 13) before the landed check where D3 inserts the hold, so with mode `off` at the trunk and the tag held, `file` exits 13 where AC-2.1 states 11.
Proposed-edit: AC-2.1 → "WHEN the result file records `available <tag>`, `update.mode` at the trunk is not `off`, the trunk's installed tag is older …".

### C7 — Residual: the rollback paragraph of both `framework-update` texts is pinned by no test
Severity: C
Location: design.md D8 "The commands"; Testing Strategy "Text test"
Defect: The ask's work item "`/framework-update` (both clients) … describe the route" has no criterion; the Testing Strategy pins only `rolled-back` in `CONTRACT_PHRASES`.
Proposed-edit: Add to `## Residuals`: "The rollback paragraph D8 adds to both `framework-update` texts is pinned by no text test."

### D1 — UB-7 "assertions unchanged" against `CONTRACT_PHRASES` gaining `rolled-back`
Severity: D
Location: requirements.md UB-7; design.md Testing Strategy "Text test"
Defect: The design extends an existing assertion of `test/test_framework_update_check_texts.py`.
Proposed-edit: UB-7 "…with their assertions unchanged" → "…with no assertion removed or weakened".

### D2 — Unnamed test
Severity: D
Location: design.md § Correctness Properties UB-5
Defect: "the same-bytes test" names no test.
Proposed-edit: "the same-bytes test" → "`test_render_is_byte_stable`".

### D3 — The shared tree check's refusals name `apply`
Severity: D
Location: design.md D4 step 6
Defect: `MESSAGE_WRONG_BRANCH`, `MESSAGE_DETACHED` and `MESSAGE_NOT_CLEAN` read "apply --release …" and "so apply writes nothing", which a `rollback` refusal would print.
Proposed-edit: Step 6 end → "These are moved to a helper that both verbs call, its messages naming the verb that runs it."

### D4 — HEAD's lock or the working tree's lock
Severity: D
Location: requirements.md AC-3.3 third bullet; design.md D4 step 5
Defect: AC-3.3 compares the merge's release with "`HEAD`'s lock", D4 step 5 with "the working tree's lock's `release_tag`", and step 5 runs before step 6's clean-tree check.
Proposed-edit: D4 step 5 → "…or when `M`'s tag is not the `release_tag` of the lock step 2 read."

NOT-CLEAN (0 A, 2 B)
