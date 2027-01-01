# Requirements — issue #194: the install question and a no-commit path in the Kiro setup prompt

Type: FEATURE. Tier: M (DL-001). Binding decisions: DL-001 to DL-008 (`decisions/decision-log.md`). Scope:
`prompts/setup-kiro.txt` (new Rules 7 and 8 after Rule 6, and every diverging step), the shipped code the path calls,
their text tests and the end-to-end check. Stage 1 of #166 (hidden in the tree); Kiro only. The ask is the body of
issue #194 (`research/issue-194.json`).

## Introduction

`prompts/setup-kiro.txt` installs only by committing. Rule 6 asks one start-of-setup question (`update.mode`) and does
not check for an installed framework. Rule 1's merge edits files the target tracks. Several Parts commit or write
`.gitignore`, `.gitattributes`, `pyproject.toml`, `README.md` and the tracked `config/framework.json`, and PART 13
writes `.kiro/FRAMEWORK_COMMIT` as a file to be committed.

This change adds the install-mode question of #177, asked before any write where the framework is not installed, and
a no-commit path. The same files go in the tree, `.kiro/` among them. No tracked file changes, every created path goes
in the clone's exclude file (never the global excludes file, DL-002), and the marker stays untracked. The mode record
is the one `install_mode.py` keeps, disclosure answer included (DL-006). Kiro's grep and glob skip what the exclude
file hides, while a read by path is allowed (`research/kiro-behaviour.md` §1: kiro.dev/docs/reference/built-in-tools/,
kiro.dev/docs/kiroignore/, kirodotdev/Kiro issue 8472). So the install tells a Kiro session to read such a file by its
path or search it with the shell (DL-002). A step whose no-commit form belongs to another issue is skipped and named
with that issue (DL-004).

## Glossary

- **Target** — the repository the Kiro setup is applied to.
- **Kiro marker** — `.kiro/FRAMEWORK_COMMIT`, holding PART 13's line
  `<pinned framework sha> <YYYY-MM-DD> <release tag>`.
- **Staging export** — the directory Rule 6 exports the pinned release into; `<staging>` below.
- **Mode script** — `<staging>/src/payload/scripts/install_mode.py`, run from the target root; once Part 6.2 has
  copied it, `scripts/install_mode.py`.
- **Mode record** — `framework-install-mode.json` in the git common directory (`install_mode.Clone.record_path`):
  `mode`, and, for a no-commit answer, `disclosure`.
- **Clone's exclude file** — `info/exclude` in the git common directory. It applies to untracked files in every
  worktree of the clone (git-scm.com/docs/gitignore).
- **Anchored entry** — a whole line of the exclude file that starts with `/` and holds none of `*`, `?`, `[` and the
  backslash. These lines are the leak guard's framework paths (`templates/githooks/pre-push` `framework_paths`).
- **Installed** — the mode script's `get` prints `committed` or `no-commit`, or the target has the Kiro marker.
  **Not installed** — neither.
- **Diverging step** — a Rule, Part, hook text or checklist item of `prompts/setup-kiro.txt` that, in the committed
  install, writes or deletes a path the target tracks, writes `.gitignore`, creates a commit, checks that a file is
  tracked or committed, or writes to the target's forge.

## Requirements

### Requirement 1 — Ask the install mode first (issue AC-1)

**User story:** As an operator applying the Kiro setup to a repository without the framework, I want to choose the
install mode before anything is written, so that a repository that accepts none of the framework's files is never
edited.

- **AC-1.1** WHEN the Kiro setup is applied to a target where the framework is not installed, it SHALL ask the
  install-mode question before it writes any file in the target's working tree or git directory. The question SHALL
  offer `committed (Recommended)` and `no-commit` in the five-line shape of `continuous-work.md` (Part 8.33). The
  staging export SHALL lie outside the target's working tree and git directory.
- **AC-1.2** WHEN the operator answers, setup SHALL run the mode script's `set --mode <answer>` before any other write.
- **AC-1.3** Setup SHALL read the install state with the mode script's `get`, after Rule 6's pin and export. IF
  the target is no git repository, THEN `get` SHALL NOT run, and setup SHALL take the committed install, unasked,
  writing no record. IF `get` exits non-zero for any other reason, THEN setup SHALL stop before any write and quote its
  standard error in the report.
- **AC-1.4** WHEN the install-mode question and Rule 6's `update.mode` question are both asked, setup SHALL ask them in
  one message, together with the disclosure question of AC-6.1.
- **AC-1.5** The Migration Report's Summary SHALL name the install mode and how it was reached: asked, recorded, or
  not a git repository.

### Requirement 2 — The no-commit install leaves the tree clean (issue AC-2)

**User story:** As an operator of a repository that accepts none of the framework's files, I want the install to leave
the tracked files and the status as they were, so that no framework file reaches a commit by accident.

- **AC-2.1** WHEN the no-commit mode is chosen for a target whose `git status --porcelain --untracked-files=all`
  prints nothing, the install SHALL write no tracked path, delete no tracked path and create no commit. `HEAD` SHALL
  be unchanged, and `git status --porcelain --untracked-files=all` SHALL print nothing afterwards.
- **AC-2.2** WHEN the no-commit install creates a path in the working tree, it SHALL first write an anchored entry
  covering that path with the mode script's `exclude`, keeping every line the exclude file held:
  - `/.kiro` covers everything under `.kiro/`;
  - `venv/`, `tmp/` and `credentials/` take one entry each;
  - every other file takes its own entry, so a directory the target may use itself (`scripts/`, `test/`, `docs/`,
    `config/`, `src/`, `.vscode/`) is never hidden whole.

  Part 1 SHALL create no empty directory, and no entry SHALL be written to the global excludes file
  (`core.excludesFile`).
- **AC-2.3** Of PART 3's lines, only those that match what setup or a tool it installs writes SHALL go to the exclude
  file. Its `!` lines and its build-output and root-directory lines (`build/`, `dist/`, `/lib/`, `/var/`, the `cdk/`
  lines) SHALL NOT.
- **AC-2.4** WHILE in the no-commit mode, Rule 8 SHALL govern every Part the way Rule 1 does. It SHALL hold one row
  per diverging step, and each row SHALL take exactly one branch:
  - **untracked only**: the file is written only where the target does not track its path, its entry written first;
  - **shipped command**: a command the framework ships performs the step without a commit;
  - **skipped: #N**: the step does not run, and the report names it with issue N.

  The rows SHALL include the diverging steps the issue does not list: Part 1's Cline and Amazon Q migration, Part 4.1,
  PART 5, PART 6.1, Part 7.5 and PART 9's `.clinerules/workflows/` migration.
- **AC-2.5** WHILE in the no-commit mode, Rule 1's merge SHALL NOT write a file the target tracks. IF the target's
  `.gitignore` re-includes a file setup created, THEN setup SHALL delete that file at the status check of AC-2.9. The
  report SHALL list both kinds of path under "Files preserved (existing)".
- **AC-2.6** WHILE in the no-commit mode, Part 2.2 items 1, 2 and 4 and Part 2.3 SHALL take the shipped command
  `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks` (#179). No `.pre-commit-config.yaml`,
  `.githooks/`, `.gitattributes` line or `.secrets.baseline` SHALL be written. Parts 2.1 and 4 SHALL write no
  `pyproject.toml` and SHALL install the check tools into `venv/` by name, as the Part 4 row of
  `prompts/setup-claude.txt` Rule 8 does (#180).
- **AC-2.7** Part 6.2 SHALL copy `src/payload/scripts/install_mode.py` to `scripts/install_mode.py` in both modes
  (DL-008). WHILE in the no-commit mode, PART 9's "Step A: .gitignore compliance" SHALL name an anchored entry written
  with `python scripts/install_mode.py exclude <entry>` as the remedy, in place of a `.gitignore` entry.
- **AC-2.8** WHILE in the no-commit mode (DL-004):
  - Parts 7.0 to 7.5 (the CI jobs, the merge steward, its workflows and its labels) SHALL be `skipped: #196`;
  - Part 6.2's `framework_update_issue.py labels` SHALL be `skipped: #195`;
  - a PART 13 checklist item that verifies a skipped step SHALL be skipped with that step's issue.
- **AC-2.9** WHILE in the no-commit mode, PART 13's checklist SHALL verify that
  `git status --porcelain --untracked-files=all` prints nothing. It SHALL exclude a path that check lists, that setup
  created and that has no entry, and then run the check again. It SHALL NOT check that a file is tracked or committed.
  The Migration Report's Summary SHALL name each skipped step with its issue. It SHALL also name, as not yet
  available, the capabilities the mode lacks that are no step of the prompt: the Kiro work session (#196) and the
  update of this install (#195).

### Requirement 3 — The marker stays local (issue AC-3)

**User story:** As an operator, I want the installed release recorded without a tracked file, so that a later session
and an update know the release.

- **AC-3.1** WHILE in the no-commit mode, setup SHALL write the Kiro marker with PART 13's line. The marker SHALL be
  untracked and matched by the clone's exclude file (DL-005).

### Requirement 4 — The excluded `.kiro/` loads and is read by path (issue AC-4, restated: DL-002)

**User story:** As an operator, I want the framework's steering, agents and hooks to work from the hidden `.kiro/`,
and a session to find a framework file there, so that the no-commit install behaves as the committed one.

- **AC-4.1** WHILE in the no-commit mode, setup SHALL install the steering files, agents, agent prompts, hooks, hook
  scripts, settings, docs and spec workflow under `.kiro/`, each at the path the committed install uses.
- **AC-4.2** WHILE in the no-commit mode, an always-loaded steering file SHALL state that Kiro's grep and glob tools
  skip every path the clone's exclude file hides, `.kiro/` included. It SHALL also state that a session reads such a
  path by its path with the read tool, and searches it with the shell. `native-tools-over-shell.md` (Part 8.37) SHALL
  allow that shell search.

### Requirement 5 — The leak guard's path list names `.kiro/` (issue AC-5)

**User story:** As an operator, I want the pre-push leak guard to protect the hidden `.kiro/`, so that no push carries
a Kiro framework file to the target.

- **AC-5.1** WHEN the no-commit install completes, the clone's exclude file SHALL hold the whole line `/.kiro`. The
  `framework_paths` of `templates/githooks/pre-push` SHALL then name `.kiro` and every other path the install created
  with its own anchored entry.

### Requirement 6 — The disclosure answer is recorded (#166 decision 5, DL-006)

**User story:** As the operator of a target whose policy requires a disclosure, I want the install to record that, so
that a later work session stops before its branch reaches the target.

- **AC-6.1** Rule 8 SHALL hold the disclosure question of `prompts/setup-claude.txt` Rule 8 in the five-line shape of
  `continuous-work.md`, `required` first and marked `(Recommended)`. It SHALL be asked only with a `no-commit` answer,
  in the one message of AC-1.4. WHEN `get` prints `no-commit` and `get --disclosure` prints `unasked`, it SHALL be
  asked without the install-mode question.
- **AC-6.2** Setup SHALL record the answer with the mode script's `set --mode no-commit --disclosure <answer>`, right
  after the `set` of AC-1.2, and the Migration Report's Summary SHALL name it.

## Unchanged behaviour

- **UB-1** WHEN the committed install is chosen, the Kiro setup SHALL CONTINUE TO write, edit and commit what it does
  today. It SHALL differ only by the question of AC-1.1, the record of AC-1.2 and `scripts/install_mode.py` (AC-2.7).
- **UB-2** WHILE the target is installed, setup SHALL CONTINUE TO run without the install-mode question and SHALL apply
  the install's mode. A target with the Kiro marker and no mode record SHALL read as the committed install (DL-005).
  Rule 6's `update.mode` question SHALL CONTINUE TO be asked only where `config/framework.json` does not set
  `update.mode`.
- **UB-3** Rule 6 SHALL CONTINUE TO be headed `### Rule 6:` and to hold the `update.mode` question
  (`test/test_framework_update_check_texts.py` `RULE_6_KIRO`); the new rules SHALL be Rules 7 and 8 (DL-007).
- **UB-4** `prompts/setup-claude.txt` SHALL CONTINUE unchanged. For a clone with no mode record and no Kiro marker,
  `install_mode.py get` SHALL CONTINUE TO print what it prints today.
- **UB-5** The pre-push leak guard (#176), `setup_hooks.py` (#179), and `run_checks.py` and `run_tests.py` (#180)
  SHALL CONTINUE TO behave as today. The Kiro no-commit install calls them and does not change them.

## End-to-end check

E2E: a file-system-level check under `test/e2e_installer/` runs in the `installer-e2e` job of
`.github/workflows/ci.yml` and is collected by `test/e2e_installer/pytest.ini`. It builds a temporary git repository
with a tracked `.gitignore`, `pyproject.toml` and `README.md`, then applies the Kiro no-commit install's commands to it
as child processes: the mode record, the exclude entries, the copies under `.kiro/` and `scripts/`, and the Kiro
marker. It asserts AC-2.1, AC-2.2, AC-3.1, AC-5.1 and the layout of AC-4.1, and that the `git check-ignore -v` source
of each written path is the clone's exclude file. There is no Kiro session and no human step: a headless Kiro run needs
an environment variable or the operator's stored login (DL-003), so the check stops at the file system.

## Out of scope

- The Kiro no-commit work session (#196): tracker writes, the work texts, and the steering that tells a session where
  its work products stay (8.29's `.gitignore` remedy among them), plus the CI jobs and the steward AC-2.8 skips.
- The update of a Kiro no-commit install (#195), and the companion repository for Kiro (#193, stage 2).
- Changes to the shared Python of the N children (#176, #179, #180), which the install calls (UB-5).

## Residuals

- There is no machine path for the probe that an excluded `.kiro/` loads in the Kiro IDE and CLI and that their grep
  and glob skip it (DL-003): ledger.
- For a target that already tracks files under `.kiro/`, `/.kiro` makes the leak guard refuse a new file there: ledger.
- Part 8.27 says `.kiro/agent-state/` is gitignored, but PART 3 writes no `.kiro/` line. `/.kiro` covers it in the
  no-commit mode; in the committed install it stays unignored: ledger.
- `templates/githooks/pre-push` `MESSAGE_NO_COMMIT_VENV_REMEDY` names only `prompts/setup-claude.txt`, and a Kiro
  no-commit install shows it too: ledger.

## User Prompts

The operator's prompts that drove this spec, verbatim from `prompts.md`:

2026-12-28, on #166 ("When does Kiro get the no-commit install?"):

> In scope, as its own child issues (Recommended)

2027-01-01, the backlog run that picked #194:

> /auto-work
