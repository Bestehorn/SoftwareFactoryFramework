# Tasks review — iteration 02 (spec-review-agent, report-only, delta)

Reviewed: the `tasks.md` diff against the revision of iteration 01, and the fix sites of iteration 01's findings.

## Disposition of iteration 01

- **B1 — resolved.** F.1 routes each line of requirements § Residuals per `issue-filing-discipline.md` before "one
  push": a line naming an open issue goes to that issue as a comment; every other line gets a duplicate search, then
  one `ledger add` row committed in the change. `scripts/memory_compile.py` documents `ledger add --subject S --finding
  F --evidence E --why W` in its usage docstring and defines `search(*, terms)`. `docs/findings-ledger.md` is in F.1's
  Files and is not in `config/toolchain.json`, so F.1's toolchain-path check still holds.
- **C1 — resolved.** `test/test_framework_settings_readers.py` is in wave 1's second command. The three
  `install_mode` readers are in the first command of waves 2 and 3, and `test/test_layout.py` is in wave 2's.
  `pyproject.toml` `testpaths` spans all three suites, so a command that mixes them runs.
- **C2 — resolved.** Every verb F.1 names exists in the installed wrapper: `ci runs --sha` (`ci_group.py`
  `CMD_CI_GROUP`, `CMD_CI_RUNS`; `_ci_contract.py` `OPTION_SHA`), `wait-run`, `get-jobs`, and `get-logs` taking a run
  id (`ci.py` `CMD_GET_LOGS`, `ARG_RUN_ID`), plus `comment-issue --body-file` (`issues.py` `CMD_COMMENT_ISSUE`;
  `_common.py` `OPTION_BODY_FILE`).
- **C3 — resolved** in test-architect's B1 form. Each anchor is in the base text:
  - `work-issue.md` has `**Step 3:` through `**Step 7:`.
  - In `issue-work-orchestrator.md`, `## PREPARE` runs up to `## CLASSIFY`. `SPEC PUSH at spec approval` comes before
    `1. **Synthesize the prompt.**`, and that line occurs once.
  - `spec-conductor.md` has `Spec:` inside `# Conventions`.
  - `auto-work.md` has the `- Commit the reviewed spec artifacts` bullet.
  - None of the four files contains `companion` or "nothing is added or committed in the worktree" today, and no
    `code-merge-reviewer` falls between `**Step 5:` and `**Step 6:` or inside the SPEC PUSH passage. Every scoped row
    is therefore red before 1.7 and 1.8, and D9's table supplies each phrase it asserts.
- **C4 — resolved.** `install_mode.py` has `import framework_settings`, so `module.framework_settings` is the
  attribute 3.1 replaces and 3.3 calls through.
- **C5 — resolved.** 3.2 now states the empty `core.excludesFile` (`e2e_install_mode.py` `FixtureGit`).
- **D1** — this was the decision log's fix, not `tasks.md`'s; nothing to check in this delta.
- **D2 — resolved** by the restated `(pins)` bullet. It fits 1.3's new `RULE_8_TEXT` row and the existing pinned rows
  of 1.1, 1.2, 1.3 and 2.1.

**Coverage line verified.** `requirements.md` defines AC-1.1–1.4, AC-2.1–2.4, AC-3.1–3.3, AC-4.1–4.2, AC-5.1–5.2,
AC-6.1 and UB-1–UB-5. Each id appears in the `Validates:` of at least one TEST task (1.1, 1.2, 1.3, 2.1, 3.1, 3.2):
AC-1.4, AC-5.2 and UB-1 in 3.1; AC-2.1, AC-2.4, AC-3.3 and AC-6.1 in 3.2; AC-1.1 and AC-3.2 in 1.3; UB-3 in 1.2. The
installed `spec-phase-tasks.md` § Traceability requires exactly this and asks for no table in `tasks.md`.

**New text checked.** In "Red on an assertion", D5 fixes 3 (`EXIT_NOT_PUSHED`) and 10 (`EXIT_NOT_BOUND`). `run_main`
(`test_install_mode.py`) and `make_directory_link` (`test_framework_installer_project.py`) exist, and
`--import-mode=importlib` is set in `pyproject.toml` `addopts`. The `core.hooksPath` clause matches design § Testing
strategy: the failed-commit case is in the move row, which is 3.1. No scope was added, no line number or measurement
appears, and the file is under its 15,000-byte cap.

## Findings

### D1 — The wave 1 note puts a first-command module in the second command
Severity: D
Location: tasks.md § Wave 1, the sentence after the commands
Defect: the revision widened "an edited text" to "an edited file". `test/test_framework_root_agreement.py` loads
`framework_settings.py` (its `ACCESSOR_PATH`), which 1.4 edits, but it sits in the first command, so the sentence is
now wrong about one module.
Proposed-edit: replace "The second command holds 1.3's module and every `test/` module whose oracle reads an edited
file." with "The first two commands hold 1.3's module and every `test/` module whose oracle reads an edited file."

Counts — 0 A, 0 B, 0 C, 1 D: CLEAN.

Verdict: READY
