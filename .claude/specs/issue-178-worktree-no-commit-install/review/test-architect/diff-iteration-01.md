# Test architect — diff review, iteration 01 (VERIFY, 397ac99...3347aab, issue #178)

This is a delta-mode pass over the implemented diff, with the spec directory excluded. It covers the three new test
modules and the `RULE_8_TEXT` edit of `test/test_companion_texts.py`, checked against `install_mode.py` and the texts.

Checks on the diff:
- **No dodges.** None of the four modules holds a `skip`, `xfail`, `importorskip`, `collect_ignore`, a deselect, or any
  mark other than `parametrize`. The diff touches no `conftest.py`, `pytest.ini`, `pyproject.toml` or `.github/` path.
  E4 branches on `os.name` and asserts the other branch off Windows (no settings file), so neither leg is vacuous.
- **The one edited existing test.** `RULE_8_TEXT` loses exactly "the per-issue worktree's install (#178), " and stays a
  whole-text pin. `STILL_NOT_AVAILABLE` narrows to `("#183",)` as DL-032 records (#172 shipped). T4's "not #178"
  assertion is unchanged.
- **Non-vacuity guards.**
  - U1 and U2 compare the worktree's exact untracked set and bytes to the module's own `carried_paths` oracle, so an
    extra credential, agent-state, spec, worktrees or `__pycache__` file fails.
  - U3 asserts that the unbound run placed files and that its placed lines are not empty.
  - E3 asserts that the worktree tracks a file before the step.
  - E7 asserts that E1 recorded the dispatcher, the local settings file and the mode record.
  - U7 asserts that every UB-3 record exists before the step.
- **Red captures.**
  - `red/wave-1.txt`: 29 unit rows fail on argparse's status (`2 == 0`, "invalid choice: 'worktree-install'"). U4
    fails on `require` ("defines no local_settings_bytes"). The five e2e rows fail on `assert_the_step_exited_0`
    (exit 2). The layout and hooks command is a green pin (232 passed).
  - `red/wave-2.txt`: 21 rows fail, each on its planned assertion: the T1 to T4 phrase or position gaps, T5 "names no
    step command", and `test_rule_8_keeps_its_text` at Rule 8.
  - No red is an import or collection error. Each capture's header names its tasks and runs its wave's commands as
    `tasks.md` lists them.
  - The ten AC-4.1 rows of 3eef1da pin paths that were already implemented. Their red is the verifier's §3: every row
    kills at least one mutant (`verify-iteration-02.md`).
- **CI.**
  - Run 53108784789 on e9720d7: all ten jobs `success`.
  - `installer-e2e` shows `e2e_worktree_install.py .....` on windows-latest and ubuntu-latest, 53 passed each, with 0
    skipped (`evidence/ci-verdict.txt`).
  - `testpaths` holds `src/payload/test` and `test`, and the CI coverage row lists `test_install_mode_worktree.py` as
    run (`evidence/verify/full-suite-02.txt`).
  - `green/final-merged.txt`: 474, 232, 53 and 1566 passed.
- **The standard-error half of AC-4.1, checked by hand.** `install_mode.py worktree-install --path
  .claude/worktrees/issue-none`, run as a child from this linked worktree:
  - it exited 1 and printed nothing on standard output;
  - its standard error held three `worktree-install:` lines (R1, R2, R3), each naming its path;
  - `git status --porcelain` was the same before and after.

## Findings

### C1 — no committed row reads a refusal from the script's real standard error
Severity: C
Location: src/payload/test/test_install_mode_worktree.py § `run_main`, `ReasonCollector` (U5, U6, the failed-reader,
read-back and first-write rows); requirements § AC-4.1
Defect: The AC-4.1 rows read each reason from a handler on the `install_mode` logger, in-process. The route from that
logger to standard error is the unchanged `__main__` `logging.basicConfig` (a `StreamHandler`, default stream
`sys.stderr`), and no row of this change runs a refused step as a child process.
Proposed-edit: none in this change (scope freeze). Recorded under Residuals for routing; the manual child run above
shows the route holds today.

## Residuals

- C1: a refused `worktree-install` run as a child with its standard error asserted. This is a findings-ledger
  candidate, not this change's scope.

## Coverage

`tests` is the `verify (tests)` job; `e2e` is `installer-e2e` on both legs. Each row below ran green in run 53108784789.

| Criterion | Committed test (rows) | CI | State |
|---|---|---|---|
| AC-1.1 | T1 `..._right_after_the_worktree_add`, `..._no_commit_branch_only`, `..._rework_worktree_is_cut_...` | tests | COVERED |
| AC-1.2 | U3 `test_a_bound_companion_changes_nothing_the_step_places`; T1 "whether or not a companion is bound" | tests | COVERED |
| AC-1.3 | E3 runs the shipped `scripts/install_mode.py worktree-install --path ...`; T1 `STEP_COMMAND` in both passages | tests, e2e | COVERED |
| AC-2.1 | E5 `test_selftest_passes_in_the_worktree` | e2e | COVERED |
| AC-2.2 | U2 (both constants); E3 status | tests, e2e | COVERED |
| AC-2.3 | U1, property over layouts plus 3 examples: exact set and bytes | tests | COVERED |
| AC-2.4 | E6 exit 2 naming `forbidden`, after E2 exit 0 | e2e | COVERED |
| AC-2.5 | U4, property over `local_settings_bytes` plus both constants; E4 on windows-latest, no file on ubuntu-latest | tests, e2e | COVERED |
| AC-3.1 | E7: the directory is gone and `git worktree list` no longer names it | e2e | COVERED |
| AC-3.2 | E7: a plain `git worktree remove` exits 0 | e2e | COVERED |
| AC-3.3 | U7 after the step; E1/E7 after the step and after the removal | tests, e2e | COVERED |
| AC-4.1 | U5 (18 refusals, R1 to R9), U6 (raise, other bytes), 7 failed readers, read-back, first write | tests | COVERED (C1) |
| AC-4.2 | T2 `test_a_failed_step_removes_the_worktree_and_escalates` (both passages) | tests | COVERED |
| AC-5.1 | the check's 5 rows; T7 `test_the_end_to_end_check_is_collected_with_its_rows` | tests, e2e | COVERED |
| AC-5.2 | T7 with `test_framework_install_ci_job.py` `E2E_COMMAND` and `E2E_MATRIX`; both legs in the run | tests, e2e | COVERED |
| AC-6.1 | U8 (both constants, `lstat`, no hard link); E3 `lstat` | tests, e2e | COVERED |
| AC-6.2 | U5 r7 and r8 (link out of the worktree); E3 before and after snapshots | tests, e2e | COVERED |
| AC-6.3 | U1 (`credentials/` never carried); U5 r5 (dot-dot line, rules link to `credentials/`) | tests | COVERED |
| AC-6.4 | U1 (`.claude/worktrees/`, `agent-state/`, `specs/` never carried) | tests | COVERED |
| AC-7.1 | T1, T2, T3 `test_a_teardown_takes_the_carried_install_with_it` (5 passages) | tests | COVERED |
| AC-7.2 | T4 `test_rule_8_no_longer_lists_...`, `test_a_setup_worktree_paragraph_names_the_step` (2); `test_rule_8_keeps_its_text` | tests | COVERED |
| UB-1 | U5 r2 (committed, not-installed); T1 no-step sentence; T3 `test_a_teardown_keeps_todays_commands` | tests | COVERED |
| UB-2 | E2 exit 0 before the step; no `src/hooks/` path in the diff | e2e | COVERED |
| UB-3 | U7 (every record present, both constants); E1/E7 | tests, e2e | COVERED |
| UB-4 | T5 `test_the_claim_gate_sees_the_worktree_add_and_not_the_step` (both passages) | tests | COVERED |
| UB-5 | T6 `test_no_kiro_file_names_the_step`; no `clients/kiro/` or `setup-kiro.txt` path in the diff | tests | COVERED |

Verdict: TEST-READY (CLEAN: 0 A, 0 B; 26 COVERED, 0 GAP)
