# Tasks review — iteration 01, lane spec-review

Subject: `tasks.md` at a928929 against the approved `requirements.md`, `design.md` (C1 to C6) and the product tree.

### B1 — The wrappers' new git call breaks the steward stand-ins of three existing suites that no task owns
Severity: B
Location: tasks.md § Wave 2 (T2.1, T2.3, the wave command); design.md § C3 step 2
Defect: C3 step 2 makes `enqueue-pr` and `dequeue-pr` run `install_mode.Clone.at(root=Path.cwd())` before the
steward. `Clone.at` runs git through `framework_update_check.common_git_dir`, `subprocess.run(args=...)`. Three
existing suites replace `subprocess.run` with a steward stand-in that takes a positional `command` and then drive
`main` with those verbs. The stand-ins are `test_github_wrapper_compat.py` `StewardRun`
(`test_a_delivery_verb_delegates_to_the_steward`, which also asserts exactly one call),
`test_gitlab_wrapper_compat.py` `capture_steward` (`test_delivery_verb_through_main`) and `test_wrapper_delivery.py`
`capture` (`test_dequeue_pr_hands_the_steward_its_reason_file`, `test_dequeue_pr_given_neither_reason_option` on
GitLab, `test_a_configured_target_runs_the_framework_roots_steward`, `test_main_resolves_the_framework_root_once`).
The git call reaches the stand-in with no positional argument, so it raises `TypeError`. None of the three files is in
any task's Files, and `test_wrapper_delivery.py` also matches neither glob of the Wave 2 command.
Material-because: regression. UB-1's committed delivery rows go red. The two compat rows fail inside Wave 2's own
green command; the `test_wrapper_delivery.py` rows fail only in CI.
Proposed-edit: T2.1 Files: add `src/payload/test/test_github_wrapper_compat.py` and
`src/payload/test/test_wrapper_delivery.py`. T2.3 Files: add `src/payload/test/test_gitlab_wrapper_compat.py`. Each
Do adds: "each steward stand-in that replaces `subprocess.run` hands any command that is not the steward's to the
`subprocess.run` saved before the patch, so `Clone.at`'s git call runs and only the steward is recorded; no assertion
changes." The Wave 2 command adds `src/payload/test/test_wrapper_delivery.py`.

### C1 — "Green before implementation" leaves out two rows that pass today
Severity: C
Location: tasks.md § Green before implementation
Defect: `test_a_malformed_record_runs_claim_check_as_before` (T2.5; design § Correctness Properties AC-2.1) passes
before the change, because today's `gate_claim.run` reads no record and runs `claim-check`. The same holds for
`test_set_without_disclosure_writes_the_mode_only` (T1.1) when it starts from a record written as bytes, because
today's `install_mode.record_mode` writes `{"mode": mode}` alone. Neither row is named.
Proposed-edit: add both names to the list, the second with "(its starting record written as bytes)".

### C2 — Wave commands omit tests that read files the wave changes
Severity: C
Location: tasks.md § Wave 1 command, § Wave 3 command
Defect: Wave 1 changes `install_mode.py`. `test/test_git_hooks.py` loads that file by path (`load_install_mode`) and
reads its constants with `ast` (`module_constants(path=INSTALL_MODE_PATH)`). It also holds the UB-7 rows that the
green-before list says the red capture shows. No command runs it. Wave 3 changes `run-identity.md` §5, the five work
texts and Rule 8. Three suites outside `test_*_texts.py` read those files: `test/test_run_identity_parked.py` reads
§5's table and its `<Number> consequences` count, `test/test_session_title.py` reads the work texts, and
`test/test_git_hooks.py` reads Rule 8's Part 4 row.
Proposed-edit: add `test/test_git_hooks.py` to the Wave 1 command. Add `test/test_run_identity_parked.py
test/test_session_title.py test/test_git_hooks.py` to the Wave 3 command.

### D1 — T3.5's "Step 2's names"
Severity: D
Location: tasks.md § T3.5 Do
Defect: "Step 2's names `framework_update_issue.py file`" does not say which file. The step is continue-work's;
`auto-work.md` names no such command.
Proposed-edit: "continue-work's Step 2 names `framework_update_issue.py file` without `python scripts/`, so ...".

Verdict: NOT-READY (0 A, 1 B)
