# Tasks review, iteration 02 (delta mode, c871bff): issue 209 (spec-review lens)

My iteration-01 findings, checked at their fix sites:

- **B1 (T-B1) is resolved.**
  - Task 2.3 takes `setup_hooks.py` from the first file that exists of `HOOKS_DIR.parent / "payload" / "scripts"` and
    `HOOKS_DIR.parents[1] / "scripts"`. Both a Claude and a Kiro install resolve the second: `.claude/hooks` and
    `.kiro/hooks-bin` sit two levels below the project root. This repository resolves the first.
  - A no-commit install also holds the file, because Part 2.2 item 3 copies it untracked (design C4 step 2).
  - Task 2.3 no longer reads `templates/`; it checks only that the gate looks up `GIT_HOOK_INTERPRETER`.
  - The first-line check, with AC-3.4, is now in task 3.1 (`test/`, not shipped). The Notes say "3.1 holds them equal",
    and the design's mapping row "AC-3.4 to AC-3.6" names `test_git_hooks_texts.py`.
- **C1 (in T-C2) is resolved.**
  - Task 2.6 states "the listing then holding no `local` entry".
  - Task 2.3's subdirectory row is "a subdirectory of a work tree whose value is unset".
- **C2 (T-C3) is resolved.** Task 2.6 builds the source name from parts. The literal in `tasks.md` itself is harmless:
  `test_layout.py` `HISTORICAL` leaves out `.claude/specs/`.

The rest of the revision, checked against the text that passed:

- **Loading by path.** `src/payload/test/test_install_mode.py` `load_by_path` exists. Task 2.3 follows its approach in
  the hooks suite rather than importing it, which keeps the shipped suite free of `src/payload/`.
- **Ceiling and foreign path.** The ceiling at `tmp_path.parent` (1.2, 2.3) and the absolute foreign-hooks path in
  forward slashes (3.5) match the design's Testing Strategy.
- **Tasks 1.1 and 3.4.** The note "no assertion of its own" on their `Validates:` is accurate. Every ID each lists is
  also on a TEST task that asserts it: 2.1, 2.2 and 3.1. 3.4 keeps `test_layout.py` green once 3.6 deletes the
  template.
- **Shorter tasks.** Tasks 2.7, 3.7, 3.8 and 3.10 now point to design C1, C5 and C6. Those sections name every edit, so
  no edit is lost.

The structural checks still pass: the shape, test-first order inside each wave, disjoint `Files:` within each wave,
dependencies only on earlier waves, one to three files per task, and `Files:` and `Validates:` on every task. Every AC
and UB is still in a TEST task's `Validates:`. No task names a toolchain file. `tasks.md` is under the M cap of 15,000
bytes.

Nothing in the revision contradicts text that passed.

Residuals: none.

A 0, B 0, C 0, D 0
CLEAN
