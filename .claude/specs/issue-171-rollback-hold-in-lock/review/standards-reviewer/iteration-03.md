# Standards review — design, iteration 03, delta mode (issue #171)

## Iteration-02 findings

- C1 resolved. D4 step 4 now says that `resolve_commit` returns None when `rev-parse --verify --quiet` exits 1 and
  raises `GitCallError` on any other non-zero status, the way `CacheGit.on_main` maps `merge-base` (`git.py` `on_main`:
  `ANCESTOR_YES`, `ANCESTOR_NO`, else `failure_message`). The verb refuses on None, and `release_commit` keeps raising
  `GitCallError`. This follows the `ProjectGit.branch` precedent (`SYMBOLIC_REF_DETACHED`).
- C2 resolved. D2 `lock_holds` now defines one guarded reading in the check, beside `_is_release_tag`. D1 "Reading",
  D4 step 5 and D7 "Nothing to compare" refer to it in place of the four copies of the `ValueError` clause, and the
  `framework_update_check.py` row lists it, written the way the `commands.py` row writes "the shared tree check".

## New findings (changed regions and fix sites only)

### C1 — The design does not say where the commit-id shape check goes once `resolve_commit` is shared
Severity: C
Location: design.md § D4 "Steps" step 4; § Components, `framework_installer/git.py` row
Defect: `release_commit` checks its answer against `COMMIT_ID_RE` and raises `GitCallError` with `MESSAGE_NOT_COMMIT`
(`commands.py` `release_commit`). Both constants are defined in `commands.py` and used nowhere else under `src/`.
Step 4 makes `IsolatedGit.resolve_commit` the shared body and says it "gives the full id" `M` and `H`, but not that it
checks the shape. `git.py` cannot import `commands.py`, because `commands.py` imports `framework_installer.git`. So
either the check moves to `git.py`, or the verb and `release_commit` each keep their own copy. Two parts of the design
depend on that check: D4 "The message" ("a full commit id") and the restore (`H` written in full).
Proposed-edit: append to step 4: "`resolve_commit` returns the answer only when `COMMIT_ID_RE` fully matches it, and
otherwise raises `GitCallError` with `MESSAGE_NOT_COMMIT`, as `release_commit` does today; both constants move from
`commands.py` to `git.py`." Add `COMMIT_ID_RE` and `MESSAGE_NOT_COMMIT` to the `git.py` row.

### C2 — `_lock_problems` is missing from the list of callers of the guarded reading
Severity: C
Location: design.md § D2 "`lock_holds(data)`" (the sentence that names the callers); § D1 "`Lock`"
Defect: In D1, `_lock_problems` refuses a hold that is not a release tag, "so the engine never writes a lock it would
refuse to read". `read_lock` runs `_lock_problems` after it reads the members (`lock.py` `read_lock`). The new D2
sentence names `read_lock`, D4 step 5 and `check_history` as the callers of the guarded reading, and leaves out
`_lock_problems`. The write side could then judge a hold by a different predicate from the read side.
Proposed-edit: in D2, replace "`read_lock`, D4 step 5 and `check_history` call it" with "`read_lock`,
`_lock_problems`, D4 step 5 and `check_history` call it".

### C3 — The two new test mechanisms do not reuse what `framework_installer_fixtures` already has
Severity: C
Location: design.md § Testing Strategy, "Integration tests", `test_framework_installer_commands.py` bullet; § Correctness
Properties AC-3.3
Defect: The design takes the rollback tests' `git config` values from `test_framework_update_issue.py`
`World.configure_identity`, which sets no `core.autocrlf`. The fixture module those tests already use,
`framework_installer_fixtures.GitFixture.identity`, already names `user.name=test`, `user.email=test@example.invalid`,
`commit.gpgsign=false` and `core.autocrlf=false`. The AC-3.3 `subprocess.run` stand-in picks the call "whose
subcommand is `add`". `fx.git_call_of` already finds a call's subcommand (`GitCall.command`), and `fx.REAL_RUN` is the
real `subprocess.run` to pass the other calls to. Neither passage says to reuse these (design-principles.md 2, reuse
before adding).
Proposed-edit: in the bullet, replace "through `git config`, as `World.configure_identity` gives the mode rows' clone
(#95 design D9)" with "through `git config`, with the values `fx.GitFixture.identity` names (not its
`core.hooksPath`), as `World.configure_identity` writes its values into the mode rows' clone (#95 design D9)". In
AC-3.3, replace "for the git call whose subcommand is `add`" with "for the git call whose `fx.git_call_of` command is
`add`".

### D1 — The AC-4.1 addition spells out a name the test module already has as a constant
Severity: D
Location: design.md § Correctness Properties AC-4.1
Defect: `(tmp_path / "no-framework.git").as_uri()` repeats the literal for which `test_framework_installer_commands.py`
already defines `MISSING_SOURCE_NAME`. The `plan` refusal test already uses that constant.
Proposed-edit: replace `(tmp_path / "no-framework.git").as_uri()` with `(tmp_path / MISSING_SOURCE_NAME).as_uri()`.

Verdict: CLEAN (0 A, 0 B)
