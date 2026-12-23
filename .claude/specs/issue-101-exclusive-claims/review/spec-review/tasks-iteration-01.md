# Tasks review — spec-review lane, iteration 01 (`tasks.md` at b5cef28)

### B1 — The bad-option-value cases cannot be red and cannot assert the option's name
Severity: B
Location: tasks.md § Wave 2, T9 ("a bad `--host`, `--run-id` or `--claim-host` exits 2 naming it") and T12 ("bad option values exit 2")
Defect: a `GoldenCase` pins only `stdout`, `exit_code` and `writes` (its `log` matches log records; standard error is checked only for withheld values), and today's `parse_args` answers an unknown `--host` with exit 2, empty stdout and no request ("unrecognized arguments: --host …", which also names `--host`), so these cases are green on the red run and the option's name is never asserted.
Evidence: `src/payload/test/github_wrapper_fixtures.py` `GoldenCase`, `LogExpectation`, `assert_log`, the `exit-2/usage-error` case; `src/payload/scripts/github_wrapper.py` and `gitlab_wrapper.py` `main` (`parse_args`); `test_gitlab_wrapper_compat.py` `check_form`.
Material-because: AC-1.5 ("name the option", a given value as a usage error) has no test that fails against today's code; `clients/claude/agents/spec-implementer.md` § TEST task step 3 requires red for the right reason.
Proposed-edit: in T9 delete "a bad `--host`, `--run-id` or `--claim-host` exits 2 naming it"; in T10 append "a value outside the pattern or past its cap given to `--host`, `--run-id` or `--claim-host`, flat and nested, exits 2 with `argument <option>:` on standard error and no request (today's parser answers `unrecognized arguments`)" and add UB-6 to T10's Validates and to the Coverage row UB-6; in T12 replace "bad option values exit 2" with "a bad `--host`, `--run-id` or `--claim-host` value exits 2 with `argument <option>:` on standard error and no request".

### B2 — T23's ledger row records a fix as a promotion
Severity: B
Location: tasks.md § Final, T23 (`ledger add … --why "fixed by #101's release issue step" --status "promoted #101"`)
Defect: `promoted #N` marks a row routed to an open issue (the `gitlab_api package` rows "routed to #63 F1 | promoted #63"); a row a change fixes is closed with `enforced <test path>` and a why naming the row it closes (the issue-14, issue-15 and issue-63 rows, "closes the … row"); #101 fixes only the release half of the 2026-12-04 row "issue start/assign replace the assignee set; issue release unassigns all".
Evidence: `docs/findings-ledger.md` rows of 2026-11-11 and 2026-12-20, the 2026-12-04 `gitlab_api issue claim` row (`open`); `scripts/memory_compile.py` `ledger_add` (no update verb, rows are appended).
Material-because: unmaintainable-by-rule `issue-filing-discipline.md` § The findings ledger (Status `promoted #N` or `enforced <path>`, "a test, hook or rule line"): the row would point at a closed issue instead of the test that keeps the fix.
Proposed-edit: replace `--why "fixed by #101's release issue step" --status "promoted #101"` with `--why "closes the 2026-12-04 row in part" --status "enforced src/payload/test/test_gitlab_wrapper_compat.py"` (the row stays within `LEDGER_ROW_MAX_BYTES`, measured).

### C1 — T3's recorder cannot give the answers T3 names
Severity: C
Location: tasks.md § Wave 1, T3
Defect: `recording_adapter` answers every request with `{number: 7, iid: 7}`, so the label `DELETE` is not answered `{}`, the GitHub issue `GET` carries no assignees, and "the assignees' `DELETE` when there are any" is never reached.
Evidence: `src/payload/test/test_merge_steward.py` `recording_adapter` (`record`); `src/payload/scripts/merge_steward.py` `GitHubAPI.issue_release_claim` (`data.get("assignees", [])`).
Proposed-edit: replace "`recording_adapter` over both adapters" with "an adapter built as `recording_adapter` builds it, its recorder answering the label `DELETE` with `{}` and the GitHub issue `GET` with assignees, and in a second case with none".

### C2 — The standard-library gates over the new modules are in no capture
Severity: C
Location: tasks.md § Wave 1 and § Wave 2, the capture lines
Defect: T6's two `claim_label.py` and T13's and T14's `socket` imports are scanned by `test/test_github_wrapper_coverage.py` `test_the_wrapper_imports_only_the_standard_library` (`PACKAGE_DIR.rglob`) and `test/test_gitlab_api_properties.py` `test_standard_library_only` (`scanned_sources`), which no wave runs; T1's `ast` check covers only package and relative imports, so a `tech-stack.md` breach surfaces only in CI.
Proposed-edit: append to the Wave 1 and the Wave 2 green runs `test/test_github_wrapper_coverage.py test/test_gitlab_api_properties.py`.

### C3 — GitHub's `run_together` has no test of what it starts
Severity: C
Location: tasks.md § Wave 1, T4
Defect: T4 covers `_invoke_together` only, and T5 covers how GitLab's `run_together` starts each argument list, but nothing asserts that GitHub's `SubprocessWrapperRunner.run_together` starts the argv `test_every_wrapper_invocation_carries_the_marker` pins for `run` (the test marker, `PRODUCT_WRAPPER`, the clone directory).
Evidence: `test/test_forge_support.py` `test_every_wrapper_invocation_carries_the_marker` (`SubprocessWrapperRunner.run` only); `test/forge/ephemeral.py` `SubprocessWrapperRunner.run`, `_invoke`.
Proposed-edit: append to T4 "; `SubprocessWrapperRunner.run_together` starts each argument list as `run` starts it, in its directory, and decodes as `run` does".

### D1 — Wave 3's list of unchanged suites misses one
Severity: D
Location: tasks.md § Wave 3, the capture line
Defect: `test/test_setup_prompts_gitignore.py` reads `prompts/setup-kiro.txt` (`SETUP_PROMPTS`) and is not among "the unchanged suites naming a D10 file".
Proposed-edit: add `test/test_setup_prompts_gitignore.py` to the green run.

### D2 — T23's capture misses two readers of the map
Severity: D
Location: tasks.md § Final, T23, the capture
Defect: `test/test_github_graphql_contract.py` and `test/test_gitlab_graphql_contract.py` `test_the_map_names_the_graphql_call` read `docs/forLLMConsumption.md`, as the two captured wrapper contract tests do.
Proposed-edit: add both files to T23's `run_tests.py` capture.

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY
A: 0 B: 2 C: 3 D: 2
