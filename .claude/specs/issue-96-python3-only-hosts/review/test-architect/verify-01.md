# Test-architect — issue #96 VERIFY, iteration 01

Subject: the diff `f975a98..dce489d` excluding `.claude/specs`, checked against `requirements.md` AC-1.1..AC-5.3 and
UB-1..UB-5 and against design § Test plan. At dce489d the four modules ran on Windows with `41 passed in 17.52s` and
none skipped. None of them carries `skip`, `xfail` or a platform marker. Each wave capture matches the tasks it
declares. Red wave-1 (T1) has 4 failures: the missing names and the leftover temp file. Red wave-2 (T3) fails the 9 new
dispatcher rows, the python3-only row on "wrote no settings.local.json". Red wave-3 (T4, T7) fails all 14. Every green
capture passes.

The subprocess rows cannot fall back to the real PATH, for three reasons:
- `RestrictedPath.env` builds a fresh environment whose PATH is the scratch directory alone.
- `RestrictedPath.executable` asserts that the resolved `command` lies inside that directory.
- The python3-only row and the both row spawn the same per-host entry with the same payload, under opposite oracles:
  exit 2 with `forbidden`, against exit 0 with no output. A child that looked at a PATH holding `python` fails the
  first row, and one that looked at a PATH without it fails the second.

## Findings

### B1 — the test still passes when the python-host self-test fails every spawn check
Severity: B
Location: `src/hooks/tests/test_dispatcher.py` § `test_the_selftest_judges_the_per_host_record` (AC-2.4)
Defect: Under the python-only PATH the test asserts only the two interpreter lines and the new "the registered hooks
  start on this host" line. It asserts none of today's checks there. No other `hooks.py selftest` run in the suite or
  in CI asserts them either.
Material-because: AC-2.4 ("report today's checks"). The test was replayed against a scratch copy of the hooks whose
  `_selftest_checks` has the condition inverted, so it appends `PER_HOST_MARKER` when the hook interpreter IS `python`.
  Every assertion of the test still held. The python-only self-test of that copy reported `8 passed, 9 failed` and
  exit 1, because every spawn steps aside: "PreToolUse blocks `git commit --no-verify`" FAIL with exit 0, and the
  SessionStart and Stop checks FAIL too. The current code reports `17 passed, 0 failed, 1 warning(s)` on that PATH,
  and the same on the python3-only PATH after `registration --local`.
Proposed-edit: after the python-only `_selftest`, add `assert _mark(lines=lines, label=LABEL_BLOCKS) == "PASS",
  report`. After that call and after the second python3-only `_selftest`, add
  `assert [label for label, (mark, _) in lines.items() if mark == "FAIL"] == [], report`.

### C1 — no oracle for the "from code constants" clause of AC-3.4
Severity: C
Location: `test/test_kiro_hook_commands.py` (AC-3.4)
Defect: A `kiro_command` that hard-codes `-I -X utf8` and the launcher text passes all three tests. The builder in the
  diff does read `hooks.INTERPRETER_FLAGS` and `KIRO_LAUNCHER`.
Proposed-edit: add a case that monkeypatches `kiro_hooks.hooks.INTERPRETER_FLAGS` and `kiro_hooks.KIRO_LAUNCHER` to
  sentinel values and asserts that `kiro_command(event="stop")` carries both.

### C2 — the UB-1 oracle is measured against the module's own constants
Severity: C
Location: `src/hooks/tests/test_dispatcher.py` § `_assert_shared_entry` (UB-1)
Defect: The timeout and the launcher are compared with `hooks.REGISTRATION_TIMEOUTS` and `hooks.LAUNCHER`, so a
  constant whose value changed would still pass. The diff leaves `LAUNCHER`, `INTERPRETER_FLAGS` and
  `REGISTRATION_TIMEOUTS` as unchanged context. The flags are pinned literally by `test/test_kiro_hook_commands.py`
  and by the descriptors.
Proposed-edit: in `test_the_per_host_block_differs_only_by_command_and_marker`, assert that
  `hooks.REGISTRATION_TIMEOUTS == {"session-start": 30, "pre-tool-use": 60, "post-tool-use": 30, "stop": 60,
  "stop-failure": 30}`.

### C3 — two clauses of AC-4.1 have no phrase oracle
Severity: C
Location: `test/test_setup_prompts_hook_interpreter.py` (AC-4.1)
Defect: Two clauses are asserted nowhere: the reason (the shared file names `python`, and a host without it records
  `python3` entries locally), and "every machine" in setup-claude.txt. Part 6.2, Part 12.1 and Part 12.2 all carry
  "names `python` and is shared by every machine" today.
Proposed-edit: assert `_holds(text=_folded(text=part.text), phrase="shared by every machine")` for Part 6.2, Part
  12.1 and Part 12.2.

## Coverage

| Criterion | Test(s) | Verdict |
|---|---|---|
| AC-1.1 | `local_registration_writes_removes_and_preserves`; `per_host_block_differs_only…`; `python3_only_path` | COVERED |
| AC-1.2 | `python3_only_path_starts_the_per_host_entry`; `python_only_path_starts_the_shared_entry` | COVERED |
| AC-1.3 | `selftest_judges_the_per_host_record` (python3-only); `per_host_check`, stale case | COVERED |
| AC-1.4 | `registration_check_reports_per_host_drift` (`per_host_check`, `main --check`) | COVERED |
| AC-1.5 | `local_registration…` (keys and order kept; 4 rejected files byte-identical) | COVERED |
| AC-2.1 | `registration_block_is_the_launcher_in_exec_form`; `per_host_block…`; command-line `--check` | COVERED |
| AC-2.2 | `local_registration…` (per-host hooks removed, project hook kept, absent file stays absent) | COVERED |
| AC-2.3 | `per_host_entry_steps_aside_on_a_both_path` (exit 0, empty output, same file list) | COVERED |
| AC-2.4 | `selftest_judges_the_per_host_record` (python-only: interpreter lines and new line only) | GAP (B1) |
| AC-3.1 | `only_the_resolver_looks_an_interpreter_up` (AST); `main` cases with the resolver patched | COVERED |
| AC-3.2 | `resolver_prefers_python_then_python3`; resolver-error `--local`; `host_without_an_interpreter` | COVERED |
| AC-3.3 | `exec_form`; `per_host_block…` | COVERED |
| AC-3.4 | `test/test_kiro_hook_commands.py` | COVERED (C1) |
| AC-3.5 | `without_the_library_the_per_host_commands_refuse` | COVERED |
| AC-4.1 | `test/test_setup_prompts_hook_interpreter.py`, the 6 AC-4.1 cases | COVERED (C3) |
| AC-4.2 | `setup_kiro_checks_the_interpreter_before_the_descriptors` | COVERED |
| AC-4.3 | `no_text_says_python_resolves_everywhere` × 3 | COVERED |
| AC-5.1 | `python3_only_path_starts_the_per_host_entry` | COVERED |
| AC-5.2 | `python_only_path…`; `steps_aside_on_a_both_path` | COVERED |
| AC-5.3 | no marker; collected by `run_checks.py --group tests` (pyproject `testpaths`), ubuntu-latest; the Linux leg is T11's capture | COVERED |
| UB-1 | `per_host_block…` (`_assert_shared_entry`) | COVERED (C2) |
| UB-2 | `per_host_drift` (`registration_check` 0 beside per-host entries); the three existing `--check` tests | COVERED |
| UB-3 | `is_store_alias` cases; `host_without_an_interpreter` | COVERED |
| UB-4 | `python_interpreter_is_unchanged` | COVERED |
| UB-5 | fail-open test plus the per-host spawn | COVERED |

COVERED 24, GAP 1. NOT-READY.

Verdict: NOT-CLEAN (0 A, 1 B)
