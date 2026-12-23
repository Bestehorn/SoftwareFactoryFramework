# Spec review — issue-96-python3-only-hosts — design iteration 02 (lane spec-review, delta)

Delta: `git diff 2ccc8e7 f483680` of requirements.md and design.md, and DL-004, checked against `src/hooks/hooks.py`,
`src/hooks/hooklib.py`, `src/hooks/tests/test_dispatcher.py`, `prompts/update.txt`, `prompts/setup-kiro.txt` and
code.claude.com/docs/en/settings (read 2026-12-23).

## Iteration-01 findings

- B1 — RESOLVED. The replacement (best-practice B2, DL-004) removes the defect I found. `--local` (D3 step 1) and
  `per_host_check` (D5) both act on `local_settings_file(project_dir)`, which in a macOS/Linux linked worktree is the
  main checkout's file. That is the file the docs say a worktree session uses ("In a worktree, it uses the file at
  the main checkout's root"; on Windows it stays "with `.claude/settings.json`"). `installed_project_dir()` still
  yields the worktree, so the in-worktree `selftest` of update.txt step 8 judges the same file that step's `--local`
  wrote, and the false FAIL is gone. The coverage claim the old Residual withdrew is removed; the version and
  ownership cases are Residuals.
- B2 — RESOLVED. UB-2 now covers `registration_check` only, AC-1.4 carries the exit 1, D5 combines the two in
  `main()`, and the command-line test's child gets the python-only PATH. The in-process tests call
  `registration_check` directly, and it stays unchanged. No suite test spawns `selftest` (only the last-definition
  checks in `test_hook_state_lib.py` name it), so the new FAIL line breaks no existing test.
- B3 — RESOLVED for the AC-2.4/D5 contradiction (AC-2.4 restated) and for AC-1.3 (row
  `test_the_selftest_judges_the_per_host_record`). The row's python-only assertion opens B1 below.

## B — new defects in the changed text

### B1 — The AC-2.4 row expects interpreter lines that name `python`; D5's lines never print the name
Severity: B
Location: design.md § D5 (`_selftest_checks` bullet), § Test plan (row AC-1.3, AC-2.4); requirements.md § AC-2.4
Defect: D5 labels the lines "the hook interpreter resolves on PATH" and "the hook interpreter is a working
interpreter" and puts the name only in the detail. `hooks._report` prints a detail only for a FAIL or WARN line, so
on the python-only PATH, where both lines PASS, the output holds no `python` for the row to find.
Material-because: AC-2.4 (its test cannot pass against the design as written).
Proposed-edit: D5 — the labels become "the hook interpreter `<name>` resolves on PATH" and "the hook interpreter
`<name>` is a working interpreter". Row — "under the python3-only PATH the interpreter lines name `python3` and the
new line is FAIL naming `registration --local`, then PASS after it runs; under the python-only PATH they name
`python` and the new line is PASS".

### B2 — AC-1.4's exit code and AC-3.5 have no test that can fail
Severity: B
Location: design.md § Test plan (row AC-1.4, UB-2; no AC-3.5 row); requirements.md § AC-1.4, AC-3.5
Defect: the AC-1.4 row calls `per_host_check` directly, and the only `--check` spawn is the clean python-only case
(exit 0). A `main()` that never folds `per_host_check` in therefore passes every row, and no row names AC-3.5.
Material-because: AC-1.4 ("exit 1 where it would otherwise exit 0", including the entry present on a shared host) and
AC-3.5 are not tested.
Proposed-edit: AC-1.4 row, append "; the command-line `--check` test also runs under the python3-only PATH over the
pasted shared block (exit 1 naming `registration --local`, then 0 after `registration --local` under that PATH),
and under the python-only PATH with a per-host entry in the local file (exit 1)". Add the row "AC-3.5 (subprocess) —
in an install whose `hooklib.py` is truncated before `def selftest` (as `test_round3._install(truncate_library=True)`),
`registration --local` and `interpreter` exit 2 naming the library error and `--local` writes nothing; `registration
--check` over the block that install prints exits 0 and says the per-host half was not checked."

### B3 — AC-3.2's self-test texts and `hooks.py interpreter` have no test
Severity: B
Location: design.md § Test plan; requirements.md § AC-3.2
Defect: the resolver row proves the raise, and the local-registration row proves `--local`'s exit 2. No row runs the
self-test when the resolver raises (the Store-alias remedy versus "no python on PATH"), and no row runs `hooks.py
interpreter` at all (`<name> <path>` and exit 0; the message on stderr and exit 2).
Material-because: AC-3.2 (two of its three consequences are not tested).
Proposed-edit: add the row "AC-3.2 — `test_the_selftest_and_interpreter_report_a_missing_interpreter`: with
`hooks.lib.hook_interpreter` patched to raise `InterpreterNotFoundError` whose `details` hold a `WindowsApps` path,
then only `None`, `_selftest_checks` FAILs its first line with the Store-alias remedy, then with 'no python on PATH';
`main(['hooks.py', 'interpreter'])` returns 2 with the message on stderr; with a fixed answer it prints
`<name> <path>` and returns 0."

## C — clarifications / risks

- C1 — design.md § D1 `local_settings_file`, § Residuals: on macOS/Linux every checkout of a clone shares one per-host
  record, but `registration_block` derives the events and matchers from that checkout's own gates
  (`tool_matcher(event, HERE)`). A worktree whose gates or release differ fails `per_host_check` while the other
  checkout passes, and its sessions run the matcher the last `--local` wrote. Examples are a branch that adds a
  `Write` gate, or an update worktree before step 9's fast-forward. Add one Residuals line, with no mechanism.
- C2 — design.md § D3 step 4: `hooklib.write_json_atomic` returns `False` on `OSError` and raises nothing. State that
  `False` exits 2 naming the file; the text says only "Exit 0".
- C3 — design.md § D4 calls "a broken library and a host that gained `python`" a residual, but § Residuals has no such
  line. Add the line or drop the clause.
- C4 — DL-004's alternatives line says a record in a worktree's own local file "starts nothing". The page it cites
  also says "It still reads a file an earlier version left there alongside the root file". The choice stands on the
  primary location; a superseding entry can restate the reason.

## D — nits

- D1 — design.md § D5: the second line of the `_selftest_checks` bullet exceeds 120 columns.
- D2 — design.md § Test plan, AC-1.4 row: there are two in-process `--check` tests
  (`test_registration_check_compares_the_pasted_block`, `test_registration_check_tolerates_the_projects_own_hooks`),
  so three `--check` tests in all.
- D3 — design.md § D1: "a path `is_store_alias` rejects not" → "a path `is_store_alias` does not accept".
- D4 — design.md § D6: the `kiro_hooks.py` docstring says "`python` resolves on PATH", not "on every machine". Name
  that phrase as the one to drop.

## Residuals

- C — C1 (one shared per-host record across the checkouts of a clone) is a consequence of DL-004, outside the ask.

Verdict: NOT-READY (A+B = 3)

NOT-CLEAN (0 A, 3 B)
