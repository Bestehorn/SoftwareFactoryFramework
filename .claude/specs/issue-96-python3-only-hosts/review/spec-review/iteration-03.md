# Spec review — issue-96-python3-only-hosts — design iteration 03 (lane spec-review, delta)

Delta: `git diff f483680 d4a27ff` of requirements.md and design.md, and DL-005, checked against `src/hooks/hooks.py`,
`src/hooks/hooklib.py`, `src/hooks/tests/test_dispatcher.py`, `prompts/setup-claude.txt`, `prompts/update.txt`,
`prompts/setup-kiro.txt` and docs.python.org/3/using/cmdline.html (read 2026-12-23).

## Iteration-02 findings

- B1 — RESOLVED. D5's labels carry `<name>`, and `_report` prints a PASS line's label, so the AC-1.3/AC-2.4 row's
  `python3` / `python` assertions can pass.
- B2 — RESOLVED. The AC-1.4 row drives `main` `registration --check` with the resolver fixed to `python3` (1, then 0
  after `local_registration`) and to `python` with per-host entries present (1). The AC-3.5 row runs the three
  commands with `hooks.lib` set to `None`.
- B3 — RESOLVED. `test_a_host_without_an_interpreter_is_reported` covers both self-test texts and both outcomes of
  `hooks.py interpreter`.
- C1 — RESOLVED (Residuals, the shared per-host record). C2 — RESOLVED (D3 step 4, a `False` return exits 2).
  C3 — RESOLVED (D4 points at the new Residuals line; see D1 below). C4 — RESOLVED (DL-005 restates the reason and
  supersedes DL-004's).
- D1 — RESOLVED (no line of either artefact exceeds 120 columns). D2 — RESOLVED ("three existing `--check` tests").
  D3 — RESOLVED. D4 — RESOLVED (D6 names "`python` resolves on PATH").

## B — new defects in the changed text

### B1 — update.txt item 8 still demands a clean `selftest` and a `--check` exit 0 in the worktree
Severity: B
Location: design.md § D7 (`prompts/update.txt` bullet, its item-8 sentence)
Defect: item 8 ("Prove it.") requires that `selftest` passes and `registration --check` exits 0, and it runs in the
update worktree (update.txt step 8, "every check run by you, in this worktree"). On a python3-only host, D5 makes the
per-host line FAIL and AC-1.4 makes `--check` exit 1 there whenever the main checkout's record is missing (the first
update that installs this change) or differs from the new release. The only remedy either report names is
`registration --local`, which D7 forbids in the worktree. The added sentence explains the per-host line, but it leaves
both pass conditions in place and does not mention `--check`.
Material-because: wrong-behaviour. An agent that follows item 8 either cannot finish step 8 or runs the named remedy
in the worktree. That rewrites the live record under the previous dispatcher, which is what D7's step-9 placement
exists to prevent.
Proposed-edit: replace the D7 sentence "Item 8 ("Prove it.") adds that … and step 9 brings it current." with
"Item 8 ("Prove it.") adds that on a host without `python`, the self-test's per-host line and the per-host half of
`registration --check` judge the main checkout's record against the new release. A FAIL of that line, and a
`--check` exit 1 whose report names only that record, are expected in the worktree; their `registration --local`
remedy is not run there, and step 9 brings the record current."

### B2 — The AC-2.3 row's file-list oracle fails on the child's bytecode cache
Severity: B
Location: design.md § Test plan (row AC-2.3, AC-5.2, `test_a_per_host_entry_steps_aside_on_a_both_path`)
Defect: the row asserts that the scratch project's file list is the same before and after the spawn. `hooks.py`
imports `hooklib` at module level, and the launch flags `-I -X utf8` do not stop bytecode writing: `-I` implies `-E`,
`-P` and `-s` but not `-B`, and `-E` ignores `PYTHONDONTWRITEBYTECODE` (docs.python.org/3/using/cmdline.html). The
first spawn in a project fresh from `_install`, which copies only `*.py`, therefore creates
`.claude/hooks/__pycache__/hooklib.cpython-*.pyc`.
Material-because: AC-2.3. The row fails against a step-aside that runs no gate and writes no file of its own, which
invites weakening the test or changing how the dispatcher imports.
Proposed-edit: in the row, change "the scratch project's file list is the same before and after" to "the scratch
project's file list, leaving out `__pycache__` directories, is the same before and after".

## C — clarifications / risks

- C1 — design.md § D7 (setup-claude bullet), § Test plan (row AC-4.1..AC-4.3): Part 12.1 is the only part that copies
  the hooks, and it runs `selftest` ("Both must report zero failures") before Part 12.2 pastes the block. D7 puts
  `registration --local` in Part 6.2, before the hooks exist, and in Part 12.2, after that `selftest`. On a
  python3-only host, 12.1's per-host line therefore FAILs on a first install, though running its remedy there does no
  harm. Add Part 12.1, before its `selftest` command, to D7's sites and to the row. The row checks Part 6.2 only, so
  the Part 12.2 text is not tested either.
- C2 — requirements.md § AC-1.5 gained "or the file cannot be written" and "naming the file" during a review pass,
  but the criteria are frozen once the design review opens (`proportionality.md`, "Scope freeze"). D3 step 4 already
  states the outcome. Delete the clause from AC-1.5, or have the conductor record why it stays.

## D — nits

- D1 — design.md § Residuals: change "runs each gate twice" to "runs the degraded path twice". Without the library no
  gate runs, and both entries take `degraded`.
- D2 — design.md § D3 step 2: "every entry left with no hook, an event array left empty and a `hooks` object left
  empty" can be read to include ones that were already empty before the run. "that the removal empties" keeps
  AC-1.5's "every key … as it was".
- D3 — design.md § D1, the `local_settings_file` paragraph: rewrap the broken lines "That helper already / reads,
  without starting a / process".

## Residuals

None new.

Verdict: NOT-READY (A+B = 2)

NOT-CLEAN (0 A, 2 B)
