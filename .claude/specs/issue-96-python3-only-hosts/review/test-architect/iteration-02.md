# Test-architect — issue #96 design, iteration 02 (delta)

## Iteration-01 findings
- A1 RESOLVED — `test_a_per_host_entry_steps_aside_on_a_both_path` (blocking payload, exit 0, empty output).
- B1 RESOLVED — the Test plan spawns the absolute `shutil.which(command, path=restricted)`, asserted inside scratch.
  Probe on this host (3.14, scratch venv redirector): the both PATH resolves `python.EXE` and `python3.EXE` in
  scratch; the python3-only PATH gives `None` for `python`; an `-I -X utf8` spawn reads stdin, exits 2, and the
  child's `shutil.which` sees only scratch.
- B2 PARTLY OPEN — `test_the_selftest_judges_the_per_host_record` covers AC-1.3 and AC-2.4; AC-3.2's self-test clause
  was dropped (B2 below).
- B3 RESOLVED — the AST-scan row, and the local row's "a resolver error exits 2 and writes nothing".
- B4 RESOLVED — the in-process `--check` test calls `registration_check`, which D5 leaves without the per-host half;
  the command-line test's child gets the python-only PATH.
- B5 RESOLVED — `test_python_interpreter_is_unchanged`; the UB-5 row adds the per-host spawn.

Feasibility: `gate_tdd.run` decides the `--no-verify` block before it reads any state, and `hooklib._git` returns
`None` when git is not on PATH, so the subprocess and selftest rows need no git on the restricted PATH. The anchors
exist: setup-claude.txt Part 6.2, update.txt step 6 "The hooks are Python.", and setup-kiro.txt `### 8A.1` with its
one `mkdir -p .kiro/agents`.

### B2 — The self-test and `hooks.py interpreter` clauses of AC-3.2 have no test
Severity: B
Location: design.md § Test plan, rows AC-3.1/AC-3.2/UB-3 and AC-1.1/AC-1.5/AC-2.2/AC-3.2
Defect: no row runs the self-test or `hooks.py interpreter` against a resolver that raises.
Material-because: AC-3.2 (self-test FAIL with the Store-alias remedy or "no python on PATH"; `interpreter` exit 2)
is not tested.
Proposed-edit: add the row "AC-3.2 — `test_a_host_without_an_interpreter_is_reported`: `hooks.lib.hook_interpreter`
raises `InterpreterNotFoundError`. With a `WindowsApps` path in `details`, `_selftest_checks` ends on the first
interpreter line, FAIL with today's Store-alias remedy; with every value `None`, FAIL with 'no python on PATH'.
`main` with `interpreter` exits 2, stderr naming `python` and `python3`; given a fixed answer it prints
`<name> <path>` and exits 0."

### B6 — AC-3.5 has no test
Severity: B
Location: design.md § Test plan (no row names AC-3.5)
Defect: no row runs `registration --local`, `interpreter` or `--check` without the library.
Material-because: AC-3.5 is not tested.
Proposed-edit: add the row "AC-3.5 — `test_without_the_library_the_per_host_commands_refuse`: with `hooks.lib` set
to `None` and `LIB_ERROR` set, `main` with `registration --local` and with `interpreter` exits 2 naming `LIB_ERROR`,
and no local settings file appears; `--check`, after pasting the block printed in that state, exits 0 and reports
the per-host half as not checked."

### B7 — AC-1.4's exit 1 has no oracle
Severity: B
Location: design.md § Test plan, row AC-1.4, UB-2
Defect: the row calls `per_host_check` alone, and no `--check` test holds per-host entries, so a `--check` branch
that ignores the result passes. The "present on a shared host" case is not named.
Material-because: AC-1.4 ("exit 1 where it would otherwise exit 0") is not tested.
Proposed-edit: add to the row "; `main` with `registration --check` and the printed block pasted: resolver fixed to
`python3`, exit 1 naming `registration --local`, then 0 after `local_registration`; resolver fixed to `python` with
per-host entries present, exit 1."

### B8 — The AST scan fails an installed project that has its own gate
Severity: B
Location: design.md § Test plan, row `test_only_the_resolver_looks_an_interpreter_up`
Defect: installed, the hooks directory is `.claude/hooks/`, where a project's `gate_<name>.py` lives. The row
forbids every `shutil.which` call there, so a project gate that looks up any program fails the framework suite.
`_install`'s docstring records that this file once failed on a project's first gate.
Material-because: regression — the installed `.claude/hooks/tests` run (setup-claude.txt Part 12.1, update.txt step
8) turns red in a project that only added a gate.
Proposed-edit: row → "an AST scan of the hooks directory's modules, leaving out project gates
(`hooks._is_project_gate`, as `_install` does), finds no `shutil.which` call outside `hook_interpreter`."

### B9 — UB-1 lost its row, and no test pins the timeouts
Severity: B
Location: design.md § Test plan, row AC-2.1, AC-3.3 (the iteration-01 "UB-1, UB-5" row was deleted)
Defect: no row names UB-1. The exec-form test checks the command, the flags, the launcher, the event and a Bash
matcher, but no test reads a shared entry's `timeout`, and D2 rewrites the function that emits it.
Material-because: Unchanged behaviour UB-1 (the timeouts) is not protected.
Proposed-edit: row → "AC-2.1, AC-3.3, UB-1 — … plus the per-host-block test, which also asserts
`registration_block(interpreter='python') == registration_block()`, each shared entry's `timeout` equal to
`REGISTRATION_TIMEOUTS[event]`, and its matcher equal to `tool_matcher(event, HOOKS_DIR)`."

### B10 — AC-4.1's python3 command has no oracle
Severity: B
Location: design.md § Test plan, row AC-4.1..AC-4.3
Defect: the row asserts only that `registration --local` precedes `selftest`, so a text that gives only the `python`
form passes it.
Material-because: AC-4.1 ("give the command started with python3 for a python3-only host") is not tested.
Proposed-edit: "`python3 .claude/hooks/hooks.py registration --local` precedes that step's `selftest` (setup-claude.txt
Part 6.2; update.txt step 6 'The hooks are Python.')".

### Non-gating
- C1 — AC-4.3 negatives: name the strings that exist today. One is "resolves on PATH on every machine" (hooklib.py
  docstring, setup-kiro.txt); the other is "`python` resolves on PATH" (kiro_hooks.py). Without the second string the
  kiro_hooks.py clause cannot fail.
- C2 — AC-1.3: also assert that the selftest line "PreToolUse blocks `git commit --no-verify`" PASSes under the
  python3-only PATH.
- C3 — setup-claude.txt installs the block in Part 12.2. D7's "its registration step" should name Part 12.2 or be
  dropped.
- C4 — AC-2.3 "writing no file": compare the scratch project's file list before and after.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | local_registration; per_host_block | COVERED |
| AC-1.2 | python3_only_path | COVERED |
| AC-1.3 | selftest_judges | COVERED (C2) |
| AC-1.4 | per_host_drift (function only) | GAP (B7) |
| AC-1.5 | local_registration | COVERED |
| AC-2.1 | exec_form | COVERED |
| AC-2.2 | local_registration | COVERED |
| AC-2.3 | steps_aside_on_a_both_path | COVERED |
| AC-2.4 | selftest_judges | COVERED |
| AC-3.1 | resolver; AST scan | COVERED (B8) |
| AC-3.2 | resolver; local | GAP (B2) |
| AC-3.3 | exec_form; per_host_block | COVERED |
| AC-3.4 | test/test_kiro_hook_commands.py | COVERED |
| AC-3.5 | none | GAP (B6) |
| AC-4.1 | phrase test | GAP (B10) |
| AC-4.2 | phrase test | COVERED |
| AC-4.3 | phrase test | COVERED (C1) |
| AC-5.1 | python3_only_path | COVERED |
| AC-5.2 | python_only_path; steps_aside | COVERED |
| AC-5.3 | CI `verify` (`--group tests`); local suite | COVERED |
| UB-1 | none | GAP (B9) |
| UB-2 | per_host_drift; existing `--check` tests | COVERED |
| UB-3 | resolver (Store-alias case) | COVERED |
| UB-4 | python_interpreter_is_unchanged | COVERED |
| UB-5 | fail-open + per-host spawn | COVERED |

COVERED 20, GAP 5.

Verdict: NOT-READY — NOT-CLEAN (0 A, 6 B)
