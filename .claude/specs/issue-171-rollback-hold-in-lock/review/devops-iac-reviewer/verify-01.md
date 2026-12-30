# DevOps / IaC review — VERIFY pass 01 (issue #171, tier M, head a84c885)

The pass covers `git diff origin/main...HEAD -- src clients docs test`. The diff touches no IaC, no CI workflow, no
deploy file and no `.github/` file.

## Verified (no finding)

- The end-to-end case runs in CI with no human step. On a84c885,
  `run_tests.py --workers 1 src/payload/test/test_framework_update_check_e2e.py -k "reverted_merge or record_of_the_update_steps"`
  printed `2 passed, 7 deselected in 37.47s`. Every step of scenario 9 is a bounded child process. The forge is a stub
  wrapper that records each call, and no step needs an operator. `pyproject.toml` `testpaths` collects
  `src/payload/test`. The `ci.yml` `verify` job runs the matrix leg `tests`, which calls
  `run_checks.py --group tests` and then `run_tests.py --workers auto`. The `report` job `needs` that job. The verdict
  of CI on the pushed SHA is still pending, because the branch is unpushed (verifier report, iteration 2). That
  verdict belongs to the conductor.
- Exit statuses and refusal texts:
  - `RollbackCommand.refusals = (RefusedError, NoLockError)`. A project with no lock therefore gets 22, as AC-3.3
    requires.
  - The reasons name the merge, `HEAD`, the tags or the paths.
  - When the restore fails, the reasons name both failures and `git reset --hard --quiet <HEAD> --` with `HEAD` in full.
  - The statuses 0/22/1 match across three places: the `/framework-update` paragraph (Claude and Kiro texts are
    identical), the `framework_install.py` USAGE ("22 refused (... rollback ...)") and the `cli` docstring.
- Daily update check: none of the consumers parses the text of the `held` line.
  - Orchestrator step 1c, `/close-session` and `/continue-work` treat check exit 11 as "a held release" and continue.
    `file` runs only on exit 10.
  - At session start, `gate_reinject.update_line` prints nothing for `held`.
  - The call contract's line format `held <tag>: <reason>` covers `rolled-back`.
  - `framework_update_issue.file_step` reads `trunk_holds` before `make_forge`. A held tag therefore resolves no
    wrapper and makes no forge call, which the e2e asserts with `assert_no_forge_call`.
- Rollback safety of the change itself:
  - On origin/main, `lock.read_lock` and `read_lock_listing` read only the members they name and refuse no unknown
    member. A lock that carries `held_releases` therefore stays readable by an engine released before #171, and a
    project's `framework-verify` (`verify --offline`) stays green after a rollback to such a release.
  - The pre-#171 `_held_is_valid` accepts only the reasons `skipped` and `hold`. A `rolled-back` record is therefore
    "no record" for an older check, which lists again. The pre-#171 session-start hook prints nothing for it.
  - A release that never reads a hold is covered by the paragraph's `skip` sentence.
- No new CI drift:
  - The `installer-e2e` job runs only `verify --offline` (`e2e_installer.py` `VERIFY_OFFLINE`).
  - No prompt, client text or template runs `framework_install.py verify` without `--offline`, so the new history half
    and its exit status 20 reach no pipeline or update step.
  - In a shallow checkout, `previous_release` reads `HEAD^1:<lock>` as missing, so `verify` names nothing (AC-4.2).
- The verb's commit runs the project's hooks. Its environment is `listing_env()`, which keeps `PATH` and drops only the
  `GIT_*` locals and askpass. Standard input is `DEVNULL` and both messages go through `-m`, so no editor or prompt can
  stall it. The engine imports nothing lazily after the revert replaces its own files: the only function-level imports
  in `framework_installer/` are `planning.py`'s type-checking imports.

## Findings

### C1 — The rollback paragraph names no Bash bound, but the verb's hooked commit may run for 600 s
Severity: C
Location: `clients/claude/commands/framework-update.md` § Rolling back an applied release;
`src/payload/scripts/framework_installer/git.py` `COMMIT_TIMEOUT_SECONDS`
Defect: The paragraph gives no bound for the verb's Bash call, and the Bash tool's default bound is 120000 ms. The
verb's commit runs the reverted `.githooks` and the pre-commit configuration, and the engine allows that commit 600 s.
If the call is killed at 120 s, the process dies before `RollbackCommand.restore` runs, because the restore is an
in-process `except InstallerError`. The worktree then keeps the staged revert and `REVERT_HEAD`. That is the state
the paragraph says statuses 22 and 1 never leave. The damage stays inside the fresh worktree the paragraph
prescribes.
Proposed-edit: "and there run `python scripts/framework_install.py rollback --merge <merge commit>`, with the Bash
timeout 600000 because its commit runs the project's hooks, with the merge commit of the update that installed the
lock's release." The Kiro text, which names no tool bound anywhere, stays as it is.

### C2 — The squash route skips the merge of `changed since install` paths
Severity: C (spec text, design D8)
Location: both `framework-update` texts § Rolling back an applied release, the sentence "An update merged by
squash ..."
Defect: `apply --release <previous> --rollback` leaves each path the plan names `changed since install` as it is and
lists that path in `left_to_merge` (`UpdatePlan.new_lock`). `verify --offline` then passes with `left to merge`
lines, while those files keep the content merged from the rolled-back release. The sentence goes from `apply`
straight to the markers of `prompts/update.txt` step 7 and leaves out step 5's merge of those paths.
Proposed-edit: "then `framework_install.py apply --release <previous> --rollback`, merge each path `plan` names
`changed since install` as `prompts/update.txt` step 5 merges one, write the markers as step 7 writes them, commit,
and drive the PR the same way."

### C3 — A landed rollback is not offered to main checkouts (residual, outside the diff)
Severity: C
Location: `src/hooks/hooklib.py` `_trunk_is_newer` (unchanged); both texts § Rolling back an applied release
Defect: `_trunk_is_newer` counts a trunk as newer only when its release tag is greater (`trunk_key > local_key`) or
its `CONTRACT_VERSION` is greater. After the rollback lands, the trunk's tag is older, so session start reports no
STALE and offers no FOLLOW. Every machine's main checkout keeps running the rolled-back release's hooks, rules and
scripts until its operator moves it. The hold itself is unaffected: that checkout's check answers `current`.
Requirements § Out of scope ("rules loaded in running sessions") excludes this, and no damage has been measured.
Proposed-edit: Record one ledger row through `memory_compile.py ledger add` (subject `session-start follow`, finding
"an older trunk release after a rollback is not offered as FOLLOW"), and add one sentence to both paragraphs:
"Session start offers no fast-forward to an older trunk release, so each machine's main checkout runs the rolled-back
release until its operator moves it."

### D1 — "merged by squash" leaves out rebase merges
Severity: D
Location: both texts, same sentence
Defect: GitHub's rebase merge also leaves no merge commit. In that case the verb refuses with `MESSAGE_NOT_MERGE`, and
the `plan`/`apply --rollback` route applies.
Proposed-edit: "An update merged by squash or by rebase has no merge commit to revert".

Verdict: READY
A+B = 0
