# Test-architect — issue #96 design, iteration 01

### A1 — The step-aside row cannot start the per-host entry on a python-only PATH
Severity: A
Location: design.md § Test plan, row AC-2.3; requirements.md § AC-5.2
Defect: the per-host entry's `command` is `python3`, which does not resolve on a python-only PATH, so no harness starts
it there; the row passes only by spawning the marker args through `python`, a start no host performs.
Material-because: AC-2.3 (a host with both names running both entries) and AC-5.2 have no feasible test.
Proposed-edit: row → "AC-2.3, AC-5.2 (e2e) — `test_a_per_host_entry_steps_aside_when_python_resolves`: on a PATH
holding `python` and `python3`, resolve the per-host entry's `python3` and spawn it with the `git commit --no-verify`
payload on stdin: exit 0, empty stdout and stderr, no `.hook-decisions` file; the shared entry on that PATH blocks."
AC-5.2 second clause → "on a PATH holding `python` and `python3`, spawn a per-host entry and observe exit 0 with no
output (AC-2.3)". Restricted-PATH paragraph: "`python3` (or `python`, or both)". The blocking payload is what makes a
missing step-aside visible (exit 2).

### B1 — The e2e spawn is not pinned to the restricted PATH
Severity: B
Location: design.md § Test plan, restricted-PATH paragraph ("The child gets that PATH")
Defect: only the child's environment is fixed; a bare-name spawn on Windows ignores `env` PATH. Probe on this host
(3.14.2, PATH = a scratch `Scripts` holding only `python3.exe`): bare `python` started
`C:\Program Files\Python314\python.exe` although `shutil.which("python", path=scratch)` was `None`; bare `python3`
reached the Store alias (rc 9009); resolved absolute paths started the scratch redirector.
Material-because: AC-5.2/AC-5.3 — on Windows the python-only rows pass with an interpreter outside the PATH under test.
Proposed-edit: append: "Every e2e row takes `command` and `args` from the parsed `registration_block(...)` entry,
resolves `command` with `shutil.which(command, path=<restricted PATH>)`, asserts the answer lies in the scratch
directory, and spawns that absolute path with the payload on stdin — never a bare name, which Windows `CreateProcess`
resolves against the parent's directory and PATH."

### B2 — The self-test criteria have no test
Severity: B
Location: design.md § Test plan, row AC-1.3 (tests `--check`); AC-2.4 and AC-3.2's self-test clause absent
Defect: no row runs `selftest`, and no suite test runs it today (src/hooks/tests names it only in the last-definition
checks).
Material-because: AC-1.3, AC-2.4, AC-3.2 not tested.
Proposed-edit: add row "AC-1.3, AC-2.4, AC-3.2 (e2e) — `test_selftest_reports_the_interpreter_and_per_host_record`:
`hooks.py selftest` of an `_install`ed project as a subprocess (its own spawns resolve in the child, so a fake
resolver cannot serve): on the python3-only PATH the interpreter line names `python3` and the registered-hooks
line is FAIL naming `registration --local`, then PASS after `registration --local` under the same PATH; on the
python-only PATH the labels are today's (D5 names) plus the registered-hooks line, PASS; started by absolute path on
a PATH holding neither name, the interpreter line is FAIL with the Store-alias remedy."

### B3 — AC-3.1's single-lookup clause and AC-3.2's `registration --local` exit have no oracle
Severity: B
Location: design.md § Test plan, rows AC-3.1/AC-3.2 and AC-1.1/AC-2.2/UB-3
Defect: the fake-`which` row tests the function alone and passes while `hooks._selftest_checks` keeps today's
`shutil.which("python") or shutil.which("python3")`; no case runs `registration --local` under a raising resolver.
Material-because: AC-3.1 ("no other code under src/hooks/ SHALL look an interpreter name up") and AC-3.2 ("exit 2 and
write nothing") not tested.
Proposed-edit: resolver row add "; an `ast` scan of `src/hooks/*.py` finds no `shutil.which` call outside
`hooklib.hook_interpreter` (red today)"; local row add "; a resolver that raises: exit 2, the file byte-identical,
an absent file still absent".

### B4 — The existing `--check` tests turn host-dependent
Severity: B
Location: design.md § D5 `registration --check`; § Test plan, rows AC-1.3/UB-2 and UB-1/UB-5 ("unchanged")
Defect: D5 turns 0 into 1 when the resolver answers `python3` or raises and the local file lacks per-host entries;
`test_registration_check_compares_the_pasted_block` (`== 0` after pasting the shared block only) and
`test_registration_check_runs_from_the_command_line` read the real PATH, so they fail on any host where the test
process's PATH has no `python`.
Material-because: regression — AC-5.3 runs the suite on every platform with no skip; projects install it on such hosts.
Proposed-edit: UB-2 row add "the in-process `--check` tests fix the resolver's answer (monkeypatch
`hooks.lib.hook_interpreter`: `python` for today's codes, `python3` for drift); the command-line test runs under the
python-only restricted PATH."

### B5 — UB-4 and the per-host half of UB-5 are not protected
Severity: B
Location: design.md § Test plan, row UB-1, UB-5; UB-4 absent
Defect: no test calls `hooklib.python_interpreter` (only its two gate callers name it);
`test_launcher_fails_open_without_a_dispatcher_and_decides_with_one` spawns the shared args only.
Material-because: Unchanged behaviour UB-4 and UB-5 (per-host entry) not protected.
Proposed-edit: add row "UB-4 — `test_python_interpreter_is_unchanged`: `venv/Scripts/python.exe`, `venv/bin/python`,
neither (`sys.executable`)"; UB-1/UB-5 row add "; the per-host args (marker appended) against the empty directory
exit 0".

### Non-gating (apply in the same pass)
- C1 — AC-4.1/AC-4.2 anchors: setup-claude.txt names `selftest` before its registration step and setup-kiro.txt names
  "PART 8A"/"Part 8A.5" in its layout and tables before `## PART 8A`. Assert `python3 .claude/hooks/hooks.py
  registration --local` between the first `hooks.py registration` and the next `hooks.py selftest` (setup-claude.txt,
  update.txt), and `hooks.py interpreter` after `## PART 8A`, before the 8A.1 descriptor copy.
- C2 — AC-4.3 negatives: name the strings that exist: setup-kiro.txt "resolves on PATH on every machine", kiro_hooks.py
  docstring "`python` resolves on PATH". setup-claude.txt has neither, so D8's "drops" has no target and a negative
  test there cannot fail.
- C3 — AC-2.4 "the lines it reports today" conflicts with D5's two renamed lines; restate "the checks it reports
  today, the two interpreter lines under their D5 labels".
- C4 — write `sys.executable -m venv --without-pip`; the construction is feasible (B1 probe).
- D1 — row "AC-2.2, AC-5.2 (e2e) — test_a_python_only_path_starts_the_shared_entry" proves AC-5.2, not AC-2.2.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | local_registration…; per_host_block… | COVERED |
| AC-1.2 | python3_only_path… | COVERED |
| AC-1.3 | none (row tests `--check`) | GAP (B2) |
| AC-2.1 | exec_form (existing) | COVERED |
| AC-2.2 | local_registration… | COVERED |
| AC-2.3 | steps_aside… (infeasible PATH) | GAP (A1) |
| AC-2.4 | none | GAP (B2) |
| AC-3.1 | resolver row (function only) | GAP (B3) |
| AC-3.2 | resolver row (raise only) | GAP (B2, B3) |
| AC-3.3 | exec_form; per_host_block… | COVERED |
| AC-3.4 | test/test_kiro_hook_commands.py | COVERED |
| AC-4.1 | phrase test | COVERED (C1) |
| AC-4.2 | phrase test | COVERED (C1) |
| AC-4.3 | phrase test | COVERED (C2) |
| AC-5.1 | python3_only_path… | COVERED |
| AC-5.2 | python_only_path…; steps_aside… | GAP (A1, B1) |
| AC-5.3 | CI `verify`/`tests` (testpaths hold src/hooks/tests, test) | COVERED |
| UB-1 | existing registration tests | COVERED |
| UB-2 | per_host_drift; existing | GAP (B4) |
| UB-3 | local_registration… | COVERED |
| UB-4 | none | GAP (B5) |
| UB-5 | launcher_fails_open… (shared only) | GAP (B5) |

COVERED 13, GAP 9.

Verdict: NOT-READY — NOT-CLEAN (1 A, 5 B)
