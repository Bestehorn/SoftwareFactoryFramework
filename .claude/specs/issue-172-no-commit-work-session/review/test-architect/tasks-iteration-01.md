# Test Architect: tasks review, iteration 01

Subject: `tasks.md` of #172 at a928929, against `design.md` Correctness Properties and Testing Strategy.

Checked, no finding: each TEST task precedes its IMPL task, and T2.11, T4.1, T4.2 are named green before; new names are
asserted by `hasattr` and command rows on the seam's exit status, which `src/hooks/red_for_right_reason.py` counts as a
right-reason red. The harnesses exist: `test_install_mode.py` `run_main`; `test_framework_root_agreement.py`
`load_by_path`; `test_git_hooks.py` `load_program`; both `*_marker.py` `StewardRecorder` and `run_wrapper` (they replace
`steward_delegate`, not `subprocess.run`, so a `git init` record is read); `test_delivery_gates.py` `arena`,
`install_wrapper`, `recorded_calls`, `stop`; `test_reinject.py` `init_repository`; `test/forge/ephemeral.py`
`prepare_clone`, `fetch_seed`, `_invoke_together`, `create_issue`, `create_pull_request`, `ForgeCommandError`;
`forge_gitlab` `_REUSED`. E2E: both `pytest.ini` collect `forge_*.py`, and `ci.yml` jobs `forge` and `forge-gitlab`
run those suites, with no human step. Pins that hold: `test_every_caller_runs_file_after_the_check` (T3.5),
`test_selftest_is_the_last_definition` (T1.4), `RULE_8_TEXT` (T3.2), the Remote Sync, SELECT and DONE cuts, and
`test_run_identity_parked.py` (T3.8's sentence joins an existing section 5 bullet, so the consequence count holds).

## Findings

### B1 — C3 breaks the delivery-verb tests that fake `subprocess.run`, and no task owns them
Severity: B
Location: tasks.md § Wave 2 (T2.1, T2.3, the command)
Defect: For `enqueue-pr` and `dequeue-pr`, `_refuse_no_commit` calls `install_mode.Clone.at`, whose
`framework_update_check.common_git_dir` runs `subprocess.run`; these tests replace `subprocess.run` process-wide with a
steward fake that answers `CompletedProcess(args, returncode=<steward exit>)` with no `stderr`, so git's call reaches
the fake, `_folded(data=None)` raises `AttributeError`, and the exit-code and `len(steward.calls) == 1` assertions
fail: `test_github_wrapper_compat.py` `test_a_delivery_verb_delegates_to_the_steward` (`StewardRun`, rows enqueue-pr
and dequeue-pr), `test_gitlab_wrapper_compat.py` `test_delivery_verb_through_main` (`capture_steward`, same rows), and
`test_wrapper_delivery.py` (`capture`) `test_dequeue_pr_hands_the_steward_its_reason_file`,
`test_dequeue_pr_given_neither_reason_option` (GitLab row), `test_a_configured_target_runs_the_framework_roots_steward`,
`test_a_configured_target_reads_the_framework_roots_delivery_settings`, `test_main_resolves_the_framework_root_once`.
No TEST task lists these files, and `test_wrapper_delivery.py` is in no wave command.
Material-because: regression: Wave 2's green run (its glob takes both `*_compat.py`) cannot pass without editing tests
no task owns, and `test_wrapper_delivery.py` turns red only in CI.
Proposed-edit: T2.1 Files: add `src/payload/test/test_github_wrapper_compat.py`,
`src/payload/test/test_wrapper_delivery.py`. T2.3 Files: add `src/payload/test/test_gitlab_wrapper_compat.py`. Both Do:
append "the `subprocess.run` fakes of those files record and answer only the steward's command (`command[1]` ends
with `scripts/merge_steward.py`) and hand every other command to the saved `subprocess.run`; every assertion
unchanged". Wave 2 first command: add `src/payload/test/test_wrapper_delivery.py`. § Green before: add "the steward
fakes T2.1 and T2.3 narrow".

### C1 — two rows green before implementation are not named so
Severity: C
Location: tasks.md § Green before implementation
Defect: `test_a_malformed_record_runs_claim_check_as_before` (today the claim gate runs `claim-check` whatever the
record holds) and `test_set_without_disclosure_writes_the_mode_only` (today `record_mode` writes `{"mode": ...}` alone,
its starting record written as bytes) pass before T2.6 and T1.2.
Proposed-edit: after "`test_the_companion_creations_are_sent`" add ", `test_a_malformed_record_runs_claim_check_as_before`,
`test_set_without_disclosure_writes_the_mode_only` (its record seeded as bytes)".

### C2 — the work-issue block's bold lead is not a unique cut start
Severity: C
Location: tasks.md § T3.1, T3.3
Defect: C5's Step 0 bullet names "the **No-commit install** block", so `work-issue.md` holds `**No-commit install**`
twice and a `Cut` starting there fails `text.count(start) == 1` before any phrase is read.
Proposed-edit: T3.1 Do: append "the work-issue block is cut from its lead at a line start (`\n**No-commit install**`)".

### C3 — T2.10 edits `hooklib.py` without the selftest pin in its wave
Severity: C
Location: tasks.md § T2.10, § Wave 2 command
Defect: T2.10 adds the two `NO_COMMIT_` constants to `hooklib.py`, but neither names
`test_selftest_is_the_last_definition` nor does the Wave 2 command run `src/hooks/tests/test_hook_state_lib.py`.
Proposed-edit: T2.10 Do: append "`selftest` stays the last definition". Wave 2 second command: add
`src/hooks/tests/test_hook_state_lib.py`.

### C4 — the wave commands leave out readers of the files their IMPL tasks change
Severity: C
Location: tasks.md § Wave 2 and § Wave 3 commands
Defect: `test/test_github_wrapper_contract.py` and `test/test_gitlab_wrapper_contract.py` drive `call` records through
`main`, the path C3 changes, and run only in Final; `test/test_run_identity_parked.py` reads `run-identity.md`
section 5 (T3.8), and `test/test_setup_prompts_*.py`, `test/test_release_install_instructions.py`,
`test/test_post_activity_prompts.py` and `test/test_framework_entries.py` read `prompts/setup-claude.txt` (T3.9); none
runs in the wave that changes what it reads.
Proposed-edit: Wave 2 first command: add `test/test_github_wrapper_contract.py test/test_gitlab_wrapper_contract.py`.
Wave 3 command: add `test/test_run_identity_parked.py test/test_setup_prompts_*.py
test/test_release_install_instructions.py test/test_post_activity_prompts.py test/test_framework_entries.py`.

## Coverage

| Criterion | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T2.1, T2.3; E2E T4.1, T4.2 | COVERED |
| AC-1.2 | T2.1, T2.3 | COVERED |
| AC-1.3 | T2.7 | COVERED |
| AC-1.4 | T3.1 | COVERED |
| AC-2.1 | T2.5 | COVERED |
| AC-2.2 | T1.3 | COVERED |
| AC-3.1 | T3.1 | COVERED |
| AC-3.2 | T3.1 | COVERED |
| AC-3.3 | T3.1 | COVERED |
| AC-4.1 | T2.11 (green before) | COVERED |
| AC-4.2 | T3.1 | COVERED |
| AC-5.1 | T3.1 | COVERED |
| AC-5.2 | T3.1 (loop clause at the orchestrator site) | COVERED |
| AC-5.3 | T3.1 | COVERED |
| AC-5.4 | T3.1 | COVERED |
| AC-5.5 | T3.1 | COVERED |
| AC-5.6 | T2.9 | COVERED |
| AC-5.7 | T2.5 | COVERED |
| AC-5.8 | T3.1 | COVERED |
| AC-6.1 | T1.1 | COVERED |
| AC-6.2 | T1.1 | COVERED |
| AC-6.3 | T1.1 | COVERED |
| AC-6.4 | T2.1, T2.3; E2E T4.1, T4.2 | COVERED |
| AC-6.5 | T3.1 | COVERED |
| AC-6.6 | T3.2 | COVERED |
| AC-6.7 | T3.2 | COVERED |
| UB-1 | T2.1, T2.3, T2.5, T2.7, T2.9 | COVERED |
| UB-2 | T2.11 (green before) | COVERED |
| UB-3 | T2.1, T2.3; E2E T4.1, T4.2 | COVERED |
| UB-4 | T1.3 (green before) | COVERED |
| UB-5 | T2.1, T2.3 | COVERED |
| UB-6 | T2.9, T3.2; existing reviewed-text, template and selftest tests | COVERED |
| UB-7 | existing leak-guard tests of `test/test_git_hooks.py` | COVERED |
| E2E | T4.1 (job `forge`), T4.2 (job `forge-gitlab`) | COVERED |

33 of 33 criteria COVERED, 0 GAP; the E2E check runs in both jobs.

Verdict: NOT-READY (0 A, 1 B)
