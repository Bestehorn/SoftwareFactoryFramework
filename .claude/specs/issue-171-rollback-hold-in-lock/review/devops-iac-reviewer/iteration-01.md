# DevOps / IaC review — design, iteration 01 (issue #171, tier M)

### C1 — The backwards-tag check has no automated runner, and D7 explains `HEAD^1` by contexts it never runs in
Severity: C
Location: design.md § D7 "The previous trunk commit"; design.md § Residuals (third bullet); requirements.md § Requirement 4 (user story), § Residuals (third bullet)
Defect: Nothing automated runs `verify` without `--offline`. Project CI's `framework-verify` runs `verify --offline` (`src/payload/scripts/run_checks.py` `FRAMEWORK_VERIFY_ARGS`). The `installer-e2e` job runs only `verify --offline` (`test/e2e_installer/e2e_installer.py` module docstring). `prompts/update.txt` and the orchestrator's UPDATE section run only `plan` and `apply`. Yet D7 justifies `HEAD^1` by "the trunk after a merge" and "the merge commit a pull request's CI checks out", two contexts where the check never runs, and where PART 7's checkout (`actions/checkout@v4` with no `fetch-depth`, `prompts/setup-kiro.txt` Part 7) has no `HEAD^1`, so AC-4.2 would name nothing. In an operator's checkout, the one place the check does run, it names a backwards move only while `HEAD` is the commit that made it. The user story's "is caught" claims more than that.
Proposed-edit: D7 bullet → "**"The previous trunk commit"** is read as `HEAD^1`. The check runs where an operator runs `verify`. There, `HEAD^1` of the revert commit is the commit the revert was made on, and `HEAD^1` of a merge onto the trunk is the trunk's tip before it. Once another commit is made on top, the move is no longer named." The third Residuals bullet in both files → "The backwards-tag check runs only when an operator runs `verify` without `--offline`: no pipeline and no update step runs it. Project CI runs `verify --offline`, which starts no process (UB-6), and the GitHub pipeline PART 7 writes checks out one commit (actions/checkout `fetch-depth`, "Default: 1"). Running it there needs a history read in a CI check and a deeper checkout." Requirement 4 user story → "… so that a hand revert that skipped the rollback verb is caught when a maintainer runs `verify` on it."

### C2 — The operator text leaves out that a rollback to a release without the hold reader is held by no lock
Severity: C
Location: design.md § D8 "The commands"; design.md § Operability "Rolling it back"
Defect: D8's **Rolling back an applied release.** paragraph says that the verb writes the hold. It does not carry Residual 1: after a rollback to a release older than this change, that release's check and `file` read no hold. A release applied by hand with `prompts/update.txt` also has no closed update issue, so the restored `file` opens the update issue to the rolled-back tag again (`Filing._create`, prompt.md "Kind"). That is the issue's own case, and rolling back this change itself is the first time it happens.
Proposed-edit: append to D8 "The commands", after "… as does a PR that deletes the tag from `held_releases`.": "It also says that a release older than the one that ships the hold reads no hold: after rolling back to one, the operator runs `skip` on the update issue `file` opens for the rolled-back tag, as today (`framework_update_issue.py` THE STEPS, skip)."

### C3 — The rollback verb is exercised on Ubuntu only (residual)
Severity: C
Location: design.md § Testing Strategy (integration tests, `test_framework_installer_commands.py`); design.md § Residuals
Defect: The engine's first path that makes commits (`git revert --no-commit -m 1`, the lock write, and a hooked `git commit` bounded by `COMMIT_TIMEOUT_SECONDS`) is covered only by `test_framework_installer_commands.py`. CI runs that file in the `verify` job on `ubuntu-latest`. The `installer-e2e` job, which drives the engine through its entry script on `ubuntu-latest` and `windows-latest` (`.github/workflows/ci.yml`), gets no `rollback` step.
Proposed-edit: add to design.md § Residuals: "CI runs the `rollback` verb on Ubuntu only (the `verify` job's `tests` leg). A `rollback` step in `test/e2e_installer/`, which runs on Ubuntu and Windows, is outside the end-to-end check the ask names."

### C4 — No outcome is named for a `git revert --abort` that fails
Severity: C
Location: design.md § D4 "Steps" (the paragraph after step 10); requirements.md AC-3.3
Defect: D4 runs `git revert --abort` on any failure in steps 7 to 9 and passes the first error on. It names no outcome for an abort that fails too. In that case the working tree holds an unfinished revert, so AC-3.3's "as they were" does not hold, and the reported reason does not tell the operator.
Proposed-edit: after "… so `HEAD`, the index and the working tree are as they were (AC-3.3)." add "When `git revert --abort` fails too, the verb exits with the error status, and its reason names both failures and says that the working tree holds an unfinished revert."

CLEAN
