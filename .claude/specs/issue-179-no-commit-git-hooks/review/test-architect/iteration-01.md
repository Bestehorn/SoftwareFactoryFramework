# Test architect: issue #179, design iteration 01 (3e8301c)

### A1: AC-3.1's oracle cannot fail
Severity: A
Location: design.md § Correctness Properties, AC-3.1, AC-4.5
Defect: With only `python` in the venv no stage call can be recorded and AC-2.1's rows assert no exit status; AC-4.5's "no `run_tests.py` call" holds whenever no `scripts/run_tests.py` exists.
Material-because: AC-3.1, AC-4.5: a check at the commit, or an outage run at the push, stays green.
Proposed-edit: AC-3.1: "In AC-2.1's rows the venv holds both tools; each commit exits 0 and `calls.log` holds no call." AC-4.5: "With the marker, a stand-in `scripts/run_tests.py` and both tools, the push exits 0 and `calls.log` holds only the full-checks call."

### B1: No push runs with nothing chained
Severity: B
Location: design.md § Correctness Properties, AC-2.4, AC-4.1
Defect: AC-2.4's rows are commits and AC-4.1's starts from "a stub exits 0"; a pre-push that returns when nothing is chained passes every row.
Material-because: AC-4.1 "or nothing is chained" and AC-2.4's "go on" for the push are untested.
Proposed-edit: AC-2.4: "Its rows run a commit and a push; each exits 0, no stub log is written where nothing is chained, and each push records the one full-checks call."

### B2: AC-5.3's read-back failure has no row
Severity: B
Location: design.md § Correctness Properties, AC-5.3
Defect: The rows cover a missing copy and `config.lock`, not a value read back that does not resolve.
Material-because: AC-5.3 "or the value read back does not resolve" is untested.
Proposed-edit: add "`test_session_start_reports_an_outranking_value`: with `extensions.worktreeConfig` and a `--worktree` value, exit 1 and one line naming the value and `worktree`."

### B3: The record-before-value order is untested
Severity: B
Location: design.md § Correctness Properties, AC-1.2, AC-5.2
Defect: Rows read the record after a successful run, so value-first order passes; a failed record write then leaves the hooks on with no record, chaining `.git/hooks`.
Material-because: AC-1.2 "before it writes the local value", AC-5.2 "then"; wrong-behaviour.
Proposed-edit: add "`test_a_failed_record_write_leaves_the_value`: with a directory at `<common>/framework-hooks-chain.json`, the command line and `--session-start` each exit non-zero and `<common>/config`'s bytes are unchanged."

### B4: The seams record no environment and no working directory
Severity: B
Location: design.md § Testing Strategy "Seams"; AC-2.1, AC-4.1, AC-6.1
Defect: The chained stub logs no environment, and the recorder writes the venv's parent, not `os.getcwd()`: full checks run from the main checkout on a linked-worktree push pass.
Material-because: AC-2.1 "in the environment ... it inherited" and the full checks' working directory of AC-4.1, AC-6.1 are untested.
Proposed-edit: "The chained stub also logs `GIT_INDEX_FILE` and a sentinel from git's child mapping; the recorder also writes a `CWD|` line (`RecordedCall.cwd`)." AC-2.1 asserts both; AC-4.1, AC-6.1 assert the full-checks `cwd` is the (linked) top.

### B5: AC-2.2's pre-commit sentence has no oracle
Severity: B
Location: design.md § Correctness Properties, AC-2.2
Defect: "the stub reads the input the hook inherited" names no input and no expected bytes, so a hook that consumes or closes its input passes.
Material-because: AC-2.2's pre-commit sentence is untested.
Proposed-edit: "In a pre-commit row the hook is started directly (`World.run_fed`) with a non-empty input, and the stub's logged bytes equal it."

### B6: AC-2.5's backslash branch has no row
Severity: B
Location: design.md § Correctness Properties, AC-2.5
Defect: Every listed separator is `/`; a parse ignoring `\` passes, and C2 then hands such a hook to CreateProcess, failing every commit.
Material-because: AC-2.5 "(else its last `\`)" is untested; wrong-behaviour.
Proposed-edit: add `#!C:\Python\python.exe` (name `python.exe`) to AC-2.5's first lines.

### B7: Rule 8's phrase rows miss clauses of AC-7.2 and AC-7.3
Severity: B
Location: design.md § Testing Strategy "Existing tests that change", `test_install_mode_texts.py`
Defect: The phrases (`--hook-source`, `Cowardly refusing`, `husky`, `session start`; `core.hooksPath`, `run_checks.py`) miss the absolute directory, the chain, the own pre-commit hook and the local run.
Material-because: AC-7.2 and AC-7.3 are partly untested.
Proposed-edit: "The Part 2.3 row also names `absolute`, `framework-hooks`, `.git/hooks`; the items 3, 5a row also names `framework-hooks`, `own pre-commit hook`, `local run`."

### B8: Negative-property rows pass with the no-commit branch absent
Severity: B
Location: design.md § Correctness Properties, AC-1.6, AC-3.2, AC-3.3
Defect: Today's setup step passes AC-1.6's row by rejecting `--hook-source` (argparse exit 2); today's program passes AC-3.2's and AC-3.3's with the recording tools (it never reads `.secrets.baseline`).
Material-because: the red capture cannot show these rows test AC-1.6, AC-3.2, AC-3.3 rather than the committed path.
Proposed-edit: "AC-1.6 also asserts exit 0 and both copies in `<common>/framework-hooks`; AC-3.2, AC-3.3 also assert the stub logged the commit and the push and `calls.log` holds only the full-checks call."

C1: AC-1.2's property oracle is `effective`'s own read; use the scope and value the fixture wrote last. C2: UB-2's `--hook-source` row: name a missing path.

| ID | Test (e2e = `e2e_no_commit_git_hooks.py`) | Status |
|---|---|---|
| AC-1.1 | places_both_hooks | COVERED |
| AC-1.2 | records_whatever_value_it_replaces; order none | GAP (B3) |
| AC-1.3 | writes_the_absolute_value; e2e | COVERED |
| AC-1.4 | reports_a_worktree_value_... | COVERED |
| AC-1.5 | run_again_keeps_the_chain_record | COVERED |
| AC-1.6 | writes_nothing_in_the_work_tree; e2e | COVERED (B8) |
| AC-1.7 | ..._names_the_option, a_missing_source_hook_... | COVERED |
| AC-2.1 | chained_directory_follows_...; e2e; env none | GAP (B4) |
| AC-2.2 | byte_for_byte; pre-commit none | GAP (B5) |
| AC-2.3 | a_failing_chained_hook_...; e2e | COVERED |
| AC-2.4 | missing_or_ignored_chained_hook_... (commit) | GAP (B1) |
| AC-2.5 | first_line_names_..., interpreter_not_on_path_...; e2e Windows | GAP (B6) |
| AC-2.6 | a_malformed_record_..., copied_record_constants_... | COVERED |
| AC-3.1 | e2e commit row; unit oracle vacuous | COVERED (A1) |
| AC-3.2 | hooks_write_nothing_...; e2e | COVERED (B8) |
| AC-3.3 | need_no_secrets_baseline | COVERED (B8) |
| AC-4.1 | runs_the_full_checks_as_a_local_run; e2e | GAP (B1, B4) |
| AC-4.2 | red_full_checks_refuse_... | COVERED |
| AC-4.3 | runs_the_full_checks_as_a_local_run; e2e | COVERED |
| AC-4.4 | missing_venv_python_or_run_checks_... | COVERED |
| AC-4.5 | reads_no_outage_marker | COVERED (A1) |
| AC-5.1 | session_start_is_silent_... | COVERED |
| AC-5.2 | replaces_and_records_...; e2e; order none | GAP (B3) |
| AC-5.3 | missing_framework_hooks, write_git_refuses; read-back none | GAP (B2) |
| AC-5.4 | gate_passes_on_..., gate_names_the_interpreter_... | COVERED |
| AC-6.1 | linked_worktree_runs_the_same_...; e2e; checks' cwd none | GAP (B4) |
| AC-6.2 | from_a_linked_worktree_uses_the_same_directory | COVERED |
| AC-7.1 | rule_8_has_a_row_for_each_diverging_step | COVERED |
| AC-7.2 | same, Part 2.3 row | GAP (B7) |
| AC-7.3 | same, items 3, 5a row | GAP (B7) |
| AC-7.4 | takes_one_branch, no_text_says_the_gate_skips_... | COVERED |
| AC-7.5 | refusal_names_no_hooks_directory | COVERED |
| UB-1 | test_git_hooks.py, no and committed record | COVERED |
| UB-2 | test_setup_hooks.py, committed --hook-source row | COVERED |
| UB-3 | installer_call_skips_... | COVERED |
| UB-4 | test_framework_root_agreement.py, two pre-push rows | COVERED |
| UB-5 | unreadable_record_fails_both_forms_... | COVERED |
| UB-6 | test_run_checks.py, test_git_hooks_texts.py, DIVERGING_STEPS | COVERED |
| UB-7 | test_bypass_spellings.py | COVERED |
| UB-8 | does_not_judge, selftest | COVERED |

COVERED 29, GAP 11.

NOT-TEST-READY (1 A, 8 B)
