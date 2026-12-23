# Test-architect — issue #96 design, iteration 03 (delta)

## Iteration-02 findings
- B2 RESOLVED — `test_a_host_without_an_interpreter_is_reported` drives `_selftest_checks` on both failure branches
  and `main` with `interpreter` (exit 2; `<name> <path>`, exit 0). Today's predicate is `"WindowsApps" in python`
  (`_probe_interpreter`), platform-free, so the Store-alias case runs on every CI platform.
- B6 RESOLVED — `test_without_the_library_the_per_host_commands_refuse`. `lib` and `LIB_ERROR` are module globals of
  `hooks.py`; with `lib` `None`, `tool_matcher` falls back to `REGISTRATION_MATCHERS`, so the block printed in that
  state is the one `registration_check` compares, and exit 0 is reachable.
- B7 RESOLVED — the `main --check` cases give exit 1, then 0, and exit 1 on a shared host; `installed_project_dir`
  reads `CLAUDE_PROJECT_DIR`, so an in-process call reaches the scratch project.
- B8 RESOLVED — the scan leaves out `hooks._is_project_gate` files, as `_install` does.
- B9 RESOLVED — `timeout` and matcher pinned to `REGISTRATION_TIMEOUTS[event]` and `tool_matcher(event, HERE)`, the
  expressions `registration_block` emits.
- B10 RESOLVED — the row asserts `python3 .claude/hooks/hooks.py registration --local` in Part 6.2 and in update.txt
  step 9, which holds the main checkout's `selftest`.
- C1 RESOLVED — both negatives named; the `kiro_hooks.py` docstring holds "`python` resolves on PATH" today.
- C2 RESOLVED — the python3-only selftest asserts "PreToolUse blocks `git commit --no-verify`" PASS (the label exists
  in `_selftest_checks`).
- C3 RESOLVED in D7; the test row does not follow it (C1 below).
- C4 APPLIED — the applied oracle cannot pass (B1 below).

Feasibility: the three existing `--check` tests are the two in-process `registration_check` tests and
`test_registration_check_runs_from_the_command_line`. `_git_common_dir_noexec` returns `<gitdir>/<commondir>`
unresolved (`…/worktrees/<n>/../..`), so the `.git`-name case relies on D1's "resolved directory", which D1 states.
`hooklib.write_json_atomic` returns `False` on `OSError`, the answer the write-failure case fakes. Probe on this host
(3.14): an `_install`-style copy of `src/hooks/*.py` into a scratch project, then one launcher spawn
(`INTERPRETER_FLAGS`, `LAUNCHER`, `version`): exit 0, and the project gained exactly
`.claude/hooks/__pycache__/hooklib.cpython-314.pyc`.

### B1 — AC-2.3's file-list oracle fails on a correct step-aside
Severity: B
Location: design.md § Test plan, row `test_a_per_host_entry_steps_aside_on_a_both_path`
Defect: `hooks.py` imports `hooklib` at module level, which D4 needs, and `-I -X utf8` does not imply `-B`, so the
first spawn writes `.claude/hooks/__pycache__/hooklib.cpython-<ver>.pyc` into the scratch project (probe above) and
"the file list is the same before and after" fails on a correct implementation.
Material-because: the test of AC-2.3's "writing no file" cannot pass as written.
Proposed-edit: "…exits 0 with empty stdout and stderr, and the scratch project's file list, leaving out
`__pycache__`, is the same before and after."

### Non-gating
- C1 — AC-4.1: D7 puts the command in setup-claude.txt Part 12.2 too (where the block replaces the `hooks` object);
  the row reads Part 6.2 only. Row → "in `setup-claude.txt` Part 6.2 and Part 12.2 and `update.txt` step 9, …".
- C2 — AC-1.5 now says "exit 2 naming the file" for the type errors too; the row asserts the name only for the failed
  write. Row → "a file holding a list, a `hooks` array, an event object each exit 2 naming the file, untouched".
- C3 — AC-3.1: name the scanned set as the top-level `*.py` of the hooks directory (`HOOKS_DIR.glob("*.py")`, as
  `_install` copies). A recursive scan reads `tests/`, where the new subprocess rows call
  `shutil.which(command, path=restricted)` and `test_stop_gates.py` calls `shutil.which("git")`, so it cannot pass.
- C4 — AC-4.2: setup-kiro.txt already names `Linux/macOS` before 8A.1 (its MCP server forms), so a whole-file or
  before-the-`mkdir` search for `macOS` and `Linux` cannot fail; scope it to the paragraph holding
  `hooks.py interpreter`.
- C5 — AC-3.2: `"python" in stderr` follows from `"python3" in stderr`; with the resolver faked to raise, assert that
  stderr holds the raised error's message.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | local_registration; per_host_block | COVERED |
| AC-1.2 | python3_only_path | COVERED |
| AC-1.3 | selftest_judges | COVERED |
| AC-1.4 | per_host_drift (`per_host_check` and `main --check`) | COVERED |
| AC-1.5 | local_registration | COVERED (C2) |
| AC-2.1 | exec_form; per_host_block | COVERED |
| AC-2.2 | local_registration | COVERED |
| AC-2.3 | steps_aside_on_a_both_path | GAP (B1) |
| AC-2.4 | selftest_judges | COVERED |
| AC-3.1 | resolver; AST scan | COVERED (C3) |
| AC-3.2 | resolver; local_registration; host_without_an_interpreter | COVERED (C5) |
| AC-3.3 | exec_form; per_host_block | COVERED |
| AC-3.4 | test/test_kiro_hook_commands.py | COVERED |
| AC-3.5 | without_the_library | COVERED |
| AC-4.1 | phrase test | COVERED (C1) |
| AC-4.2 | phrase test | COVERED (C4) |
| AC-4.3 | phrase test | COVERED |
| AC-5.1 | python3_only_path | COVERED |
| AC-5.2 | python_only_path; steps_aside (exit 0, no output) | COVERED |
| AC-5.3 | CI `verify` (`--group tests`); local suite | COVERED |
| UB-1 | per_host_block (timeouts, matchers, shared block) | COVERED |
| UB-2 | per_host_drift; the three existing `--check` tests | COVERED |
| UB-3 | resolver (Store-alias case); host_without_an_interpreter | COVERED |
| UB-4 | python_interpreter_is_unchanged | COVERED |
| UB-5 | fail-open + per-host spawn | COVERED |

COVERED 24, GAP 1.

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
