# Design — issue #194: the install question and a no-commit path in the Kiro setup prompt

Type: FEATURE. Tier: M. Scope: `requirements.md` (AC-1.1 to AC-6.2, UB-1 to UB-5), frozen. Binding decisions: DL-001 to
DL-017.

E2E: `test/e2e_installer/e2e_kiro_no_commit.py`, collected by `test/e2e_installer/pytest.ini` (`e2e_*.py`) and run by
the `installer-e2e` job of `.github/workflows/ci.yml` (Ubuntu and Windows) through
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. File-system level, no Kiro session, no human
step (DL-003).

## Overview

The Kiro setup gains the install-mode question and the no-commit mode as two global rules after Rule 6 (DL-007), and
the mode script learns the Kiro marker. Order of one setup run:

1. Rule 6 pins and exports the release into `<staging>`, outside the target (D3).
2. Rule 7 reads the install state with `<staging>/src/payload/scripts/install_mode.py get`, asks the install-mode
   question where it prints `not-installed`, and records the answer before any other write (D4). With no record, `get`
   reads `.kiro/FRAMEWORK_COMMIT` as `committed` (D1).
3. In the no-commit mode Rule 8 governs every Part: each path is excluded before it is written, tracked paths are not
   written, the hooks go to the git common directory, and the forge and CI steps are skipped naming #195 and #196 (D5).
4. Part 6.2 copies `install_mode.py` in both modes (D6). PART 13 writes the marker with `marker --client kiro`
   (D2) and checks that the status prints nothing (D7).

The steering sentence of AC-4.2 and Step A's remedy of AC-2.7 are texts of Rule 8, written into 8.37's and 9.4's
inline files in the no-commit mode only, so the committed install writes the same bytes as today (UB-1, DL-011).

## Files

| Path | Change |
|---|---|
| `src/payload/scripts/install_mode.py` | D1 `read_mode`'s fallback; D2 `marker --client`; docstring USAGE |
| `src/payload/test/test_install_mode.py` | UNIT-1 to UNIT-6 |
| `prompts/setup-kiro.txt` | D3 Rule 6; D4 Rule 7; D5 Rule 8; D6 Part 6.2 and "Shipped Python"; D7 PART 13 |
| `test/test_kiro_no_commit_texts.py` (new) | TXT-1 to TXT-19 |
| `test/e2e_installer/e2e_kiro_no_commit.py` (new) | E2E-1 to E2E-6 |
| `docs/forLLMConsumption.md` | D8: the `install_mode.py` bullet of `## Layout` |
| `templates/README.md` | D8: the `scripts/install_mode.py` row |

Not changed: `prompts/setup-claude.txt` (UB-4); `templates/githooks/pre-push`, `src/payload/scripts/setup_hooks.py`,
`run_checks.py`, `run_tests.py` (UB-5); `framework_update_check.py` (read only); `test/e2e_installer/pytest.ini` and
`.github/workflows/ci.yml` (the job already runs the directory and the ini collects `e2e_*.py`).

## Design

### D1 — The install state of a Kiro install (UB-2, AC-1.3, UB-4)

`read_mode(*, clone)` keeps its order: the record's mode where a record exists; else `committed` where any path of
`framework_update_check.MARKER_PATHS` (`.claude/FRAMEWORK_COMMIT`, `.kiro/FRAMEWORK_COMMIT`) exists under
`clone.root`; else `not-installed`. A malformed record still raises `ModeRecordError` before any marker is looked at.

- The constant `MARKER_RELATIVE` stays the Claude marker for `marker` and `companion bind`; the fallback reads
  `MARKER_PATHS` directly, the update check's one list of markers (reuse, DL-010).
- The docstring's USAGE line of `get` reads "with no record, committed where .claude/FRAMEWORK_COMMIT or
  .kiro/FRAMEWORK_COMMIT exists, else not-installed", and `read_mode`'s docstring says the same.
- For a clone with neither record nor Kiro marker the answer is today's (UB-4). Every other caller
  (`github_wrapper.py`, `gitlab_wrapper.py`, `run_checks.py`, `run_tests.py`) compares the answer with
  `MODE_NO_COMMIT` only, so a Kiro marker changes none of them (UB-5). setup-claude's Rule 6, whose text is unchanged,
  reads `committed` for a target whose Kiro install is committed.

### D2 — The Kiro marker (AC-3.1)

- Constants: `OPTION_CLIENT = "--client"`, `CLIENT_CLAUDE = "claude"`, `CLIENT_KIRO = "kiro"`,
  `CLIENTS = (CLIENT_CLAUDE, CLIENT_KIRO)`, `KIRO_DIR_NAME = ".kiro"`,
  `KIRO_MARKER_RELATIVE = f"{KIRO_DIR_NAME}/{framework_update_check.MARKER_FILENAME}"`, and `MARKER_OF`, a mapping
  from each client to its marker (`MARKER_RELATIVE`, `KIRO_MARKER_RELATIVE`).
- `write_marker(*, clone, line, relative=MARKER_RELATIVE)`: refuses a malformed line (`_refuse_marker_line`) and a
  tracked `relative` (`_refuse_tracked`) before any write, then `add_excludes` with `/<relative>`, then writes `line`
  and a line feed to `relative`. Called with no `relative`, it is today's function. `MARKER_ENTRY` is removed: its
  one reader now forms the entry from `ENTRY_ANCHOR` and `relative`.
- `marker` takes `--client {claude,kiro}`, default `claude`, parsed with `choices=CLIENTS`: `_command_marker` passes
  `relative=MARKER_OF[arguments.client]` and prints `wrote <relative>`. Another value is argparse's usage exit, 2,
  before any write. `marker` without `--client` writes, excludes and prints as today (UB-4).
- The docstring's USAGE line reads `marker [--client {claude,kiro}] --line "..."`: excludes `/<marker>`, then writes
  LINE and a line feed to `<marker>`, `.claude/FRAMEWORK_COMMIT`, or `.kiro/FRAMEWORK_COMMIT` with `--client kiro`.
  The parser's help text names both markers.

`/.kiro/FRAMEWORK_COMMIT` is written beside Rule 8's `/.kiro`, as `/.claude/FRAMEWORK_COMMIT` is beside `/.claude`
today: the command excludes its own path whatever the caller excluded first.

### D3 — Rule 6: the staging directory and the one message (AC-1.1, AC-1.4, UB-3)

Rule 6 keeps its heading `### Rule 6: Install from the newest release`, its `update.mode` question and its skip
condition (UB-3). Two sentences are added:

- After "(in an update, the release step 1 pinned).": "The staging directory, `<staging>` below, is a new directory
  created for this setup that only the operator can write, outside the target's working tree and git directory:
  `tempfile.mkdtemp`, given a `dir` outside the target that only the operator can write, where
  `tempfile.gettempdir()` lies inside it (docs.python.org/3/library/tempfile.html)." (DL-024)
- At the end of its last paragraph: "When Rule 7 asks the install-mode question, both questions go in one message."

### D4 — Rule 7: the install mode (AC-1.1 to AC-1.5, UB-2)

A new section after Rule 6, before the `---` that ends the global rules:

~~~text
### Rule 7: The install mode

Right after Rule 6's pin and export, and before anything is written in the target's working tree or
git directory, read the install state from the target root. Where `git rev-parse --is-inside-work-tree`
does not print `true`, the target is no git repository: `get` is not run, the committed install is
taken, unasked, and no record is written. Otherwise run
`python <staging>/src/payload/scripts/install_mode.py get` from the target root. It prints `committed`,
`no-commit` or `not-installed`; a target that holds `.kiro/FRAMEWORK_COMMIT` and no record reads as
`committed`.

- `committed` or `no-commit`: ask nothing and apply that mode.
- `not-installed`: ask the question below, in the five-line shape of `continuous-work.md` (Part 8.33),
  in one message with Rule 6's question when that is asked too and with Rule 8's disclosure question;
  write nothing in the target's working tree or git directory until it is answered; then run
  `python <staging>/src/payload/scripts/install_mode.py set --mode <answer>` from the target root
  before any other write.
- Any other non-zero exit of `get` stops setup before any write, its standard error quoted in the
  report.

```
How should the framework be installed in this repository?
- committed (Recommended): its files are committed here and shared with everyone who clones the repository.
- no-commit: its files stay in this clone only, hidden by the clone's exclude file; nothing is committed.
```

The Migration Report's Summary names the install mode and how it was reached: asked, recorded, or not
a git repository.
~~~

The question block is setup-claude Rule 6's block, byte for byte (TXT-2).

### D5 — Rule 8: the no-commit mode (AC-2.1 to AC-2.9, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-6.1, AC-6.2)

A new section after Rule 7. It opens:

~~~text
### Rule 8: The no-commit mode

In the no-commit mode only, this rule governs every Part the way Rule 1 does; no Part's own text
changes for it. Every `install_mode.py` command setup runs under this rule and in PART 13 runs as
`python <staging>/src/payload/scripts/install_mode.py <command>` from the target root, as in Rule 7.
Each diverging step in the table takes exactly one of these branches:

- **untracked only**: the file is written only where the target does not track its path, its entry
  written with `install_mode.py exclude` before the file.
- **shipped command**: a command the framework ships performs the step without a commit.
- **skipped: #N**: the step does not run, and the report names it with issue N.

Every path is excluded before the Part that creates it writes it, by `install_mode.py exclude` with
entries anchored by a leading `/`:

- `/.kiro` covers everything setup writes under `.kiro/`;
- `venv/`, `tmp/` and `credentials/` take one entry each: `/venv`, `/tmp`, `/credentials`;
- every other file setup creates takes its own entry (`/scripts/run_tests.py`, `/config/framework.json`,
  `/.vscode/settings.json`), so a directory the target may use itself (`scripts/`, `test/`, `docs/`,
  `config/`, `src/`, `.vscode/`) is never hidden whole;
- Part 1 creates no empty directory: a directory appears when a later Part writes a file into it;
- of PART 3's lines, only those that match what setup or a tool it installs writes go to the exclude
  file as written (such as `__pycache__/`, `*.py[cod]`, `venv/`, the tool caches, `/reports/`, `tmp/`,
  `credentials/*`); the `!` lines and the build-output and root-directory lines (`build/`, `dist/`,
  `/lib/`, `/var/`, the `cdk/` lines and their kind) are left out.

On Windows, every `install_mode.py exclude` runs from PowerShell or Command Prompt, never from Git
Bash. Git Bash's MSYS2 runtime rewrites an argument that starts with `/` into a Windows path before
Python reads it (msys2.org/docs/filesystem-paths/): `exclude /venv` writes
`C:/Program Files/Git/venv`. Every `excluded` line the command prints names an entry as given; one
that does not stops setup before that Part writes.

No entry is written to the global excludes file (`core.excludesFile`), whose paths Kiro's read tool
refuses (kiro.dev/docs/kiroignore/). The kept lines also cover what the tools generate, such as the
`scripts/__pycache__/` a script's own import writes; PART 13 item 14 catches a path setup created
without an entry.
~~~

Then the table `| Diverging step | No-commit branch |`, one row per diverging step, in this order. Each item below is
one row: its step cell, ` | `, its branch cell; each row is one line of the prompt.

- R1. Rule 1: a merge into a file the target tracks | untracked only: a tracked path is not written, and a file the
  target's `.gitignore` re-includes is deleted at PART 13 item 14; "Files preserved (existing)" lists both
- R2. Part 0.1: `.kiro/settings/mcp.json` | untracked only
- R3. Part 1: the directory tree | untracked only: no empty directory is created
- R4. Part 1: the migration from Cline / Amazon Q | untracked only: the destinations under `.kiro/` are written;
  `.clinerules/` and `.amazonq/` are not deleted, and "Files preserved (existing)" lists them
- R5. Parts 2.1, 4.2: `pip install -e ".[dev,cdk]"` and `pyproject.toml` | untracked only: `pyproject.toml` is not
  written; the check tools go into `venv/` by name, `python -m pip install ruff mypy "bandit[toml]" detect-secrets
  pytest pytest-xdist`, with `pytest-cov` where the target's pytest `addopts` carries `--cov`, and
  `scripts/run_checks.py` and `scripts/run_tests.py` take the target's own configuration (#180)
- R6. Part 2.2 items 1, 2, 4: `.pre-commit-config.yaml`, `.githooks/` with its moved hooks, index mode,
  `.gitattributes` rule and commit, `.secrets.baseline` | shipped command: Part 2.3's
  `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks` places the hooks in
  `<git common dir>/framework-hooks/`; no `.pre-commit-config.yaml`, `.githooks/`, `.gitattributes` line or
  `.secrets.baseline` is written, and nothing is moved out of `.git/hooks`
- R7. Part 2.2 item 3: the check scripts | untracked only
- R8. Part 2.2 item 5, Part 6.4: the `README.md` notes | untracked only: `README.md` is not written
- R9. Part 2.3: `core.hooksPath` | shipped command: `python scripts/setup_hooks.py --hook-source
  <staging>/templates/githooks`, run from the target root, sets the local `core.hooksPath` to the absolute
  `<git common dir>/framework-hooks` and records the value it replaced, and sets the local `push.default` to
  `nothing`; the framework hooks run that value's hooks (else `.git/hooks`) first, and the pre-push hook refuses a
  push whose new commits add or change a path an anchored entry of the exclude file hides (#176)
- R10. PART 3: `.gitignore` lines | untracked only: the lines the entry rule above keeps, written to the exclude file
  with `install_mode.py exclude`
- R11. Part 4.1: the migration of legacy dependency files | untracked only: nothing is migrated: `pyproject.toml` is
  not written, and no legacy file, document, CI file, Makefile or Dockerfile is edited or deleted
- R12. PART 5: `config/aws_accounts.json.template`, `config/aws_accounts.json`, `src/aws_config.py` | untracked only:
  a tracked `src/aws_config.py` is not edited
- R13. Part 6.2: the copies (`scripts/install_mode.py` among them), the credential stubs, `set update.mode`, the
  GitLab keys and `record-source` into `config/framework.json` | untracked only
- R14. Part 6.2: `framework_update_issue.py labels` | skipped: #195
- R15. PART 6.1 (scoped temp): the reaper, its test, `tmp/os-temp`, a wrapper script | untracked only
- R16. Parts 7.0 to 7.4: the CI jobs | skipped: #196
- R17. Part 7.5: the steward, its workflows, the delivery keys of `config/framework.json`, the labels, the bootstrap
  pull requests | skipped: #196
- R18. PART 8: the steering files and 8.25's `docs/ci-capacity-ladder.md` | untracked only:
  `native-tools-over-shell.md` (8.37) holds the search bullet below
- R19. PART 8A: `.kiro/agents/`, `.kiro/specs/_workflow/phases/`, `.kiro/docs/`, `.kiro/hooks-bin/`,
  `.kiro/prompts/` | untracked only: a tracked `.kiro/hooks-bin/*.sh` is not deleted
- R20. PART 9: `.kiro/hooks/` and `git-workflow-shared.md` (9.4) | untracked only: 9.4's Step A holds the remedy
  below
- R21. PART 9: the migration from `.clinerules/workflows/` | untracked only: the hooks are written under
  `.kiro/hooks/`; `.clinerules/workflows/` is not deleted, and "Files preserved (existing)" lists it
- R22. PARTS 10, 11: `.kiro/specs/templates/`, `.vscode/settings.json`, `.kiro/settings.json` | untracked only
- R23. PART 12: the docs, `test/test_instruction_corpus_budget.py`, `scripts/memory_compile.py`, the `.gitattributes`
  union lines, the `framework_install.py adopt` lock, the `@compile-memory` run | untracked only: no `.gitattributes`
  line is written, and `@compile-memory` edits no tracked file
- R24. PART 13: the marker | untracked only:
  `install_mode.py marker --client kiro --line "<pinned framework sha> <YYYY-MM-DD> <release tag>"`
- R25. PART 13 checklist items 3 and 5a's pre-push sentence | shipped command: item 3 checks that Part 2.3's
  `setup_hooks.py` exited 0, that `git config --get core.hooksPath` prints the absolute
  `<git common dir>/framework-hooks` and that `git config --get push.default` prints `nothing`; it checks no tracked
  file, no commit and no pre-commit stage, and makes no commit; item 5a's pre-push sentence is left out, because the
  push reads no marker
- R26. PART 13 checklist items 4, 5 | untracked only: run as written on the target's own configuration (#180); item 4
  seeds its two failures in two framework files under `scripts/`, a lint error and a bandit finding, and reverts
  both; item 5's `addopts` bullet is left out
- R27. PART 13 checklist items 5b, 12 and item 11's post-deploy clause | skipped: #196

After the table:

~~~text
The pre-push hook's guard does not cover a person's `git push --no-verify`, a push from another
clone, a `core.hooksPath` that no longer names the framework hook directory, or a file hidden only
by an unanchored or glob line, such as `scripts/__pycache__/`.

The no-commit mode also lacks capabilities that are no step of this prompt, and the report names each
as not yet available: the Kiro work session (#196) and the update of this install (#195).

**The disclosure question**, in the five-line shape of `continuous-work.md` (Part 8.33), goes in the
one message of Rule 7 when Rule 7 asks the install-mode question, and applies only to a `no-commit`
answer. Where Rule 7's `install_mode.py get` prints `no-commit` and `install_mode.py get --disclosure`,
run the same way, prints `unasked`, it is asked without Rule 7's question, in one message with Rule 6's
question where that is asked too. The answer is recorded with
`install_mode.py set --mode no-commit --disclosure <answer>` right after Rule 7's `set`, or, where
Rule 7 runs none, before any other write, and the report's Summary names it. The wrappers read it:
`create-pr` and `mr create` open no pull request while it is `required` or `unasked`; the framework
writes no disclosure.

```
Does this repository require contributors to disclose AI-assisted work in their pull requests?
- required (Recommended): each work session stops before its push; you disclose and open the pull request by hand.
- not-required: each work session pushes its branch and opens the pull request itself.
```

**The search bullet.** `native-tools-over-shell.md` (8.37) holds this bullet right after its
"Search with the search tools" bullet:

```markdown
- This clone is a no-commit install: Kiro's grep and glob tools skip every path the clone's exclude
  file (`info/exclude` in the git common directory) hides, `.kiro/` included. Read such a path by its
  path with the read tool. Search a framework path the install wrote (`.kiro`, a file under
  `scripts/`) with the shell, the one search this rule leaves to the shell, naming that path, never
  `.` and never `credentials/`:
  `git grep --untracked --no-exclude-standard -n -e <pattern> -- <framework path>`.
```

**Step A's remedy.** In `git-workflow-shared.md` (9.4), Step A's paragraph "For each file that doesn't
belong, add an entry to .gitignore (preserve existing). Verify `git status` no longer lists ignored
files." reads:

```markdown
For each file that doesn't belong, add an anchored entry for it to the clone's exclude file with
`python scripts/install_mode.py exclude /<path>`, on Windows from PowerShell or Command Prompt,
never to `.gitignore`, which the target tracks. Verify `git status` no longer lists it.
```
~~~

- The disclosure block is setup-claude Rule 8's disclosure question block, byte for byte (AC-6.1, DL-015). The wrappers' refusal it
  names is #172's `_refuse_no_commit` (its design C3 step 4), shared by every client.
- The search command is git's: `--no-exclude-standard` with `--untracked` also searches ignored files
  (git-scm.com/docs/git-grep), the exclude file among their sources (git-scm.com/docs/gitignore, DL-012).
- `/.kiro` in the exclude file makes every `.kiro/` path a framework path of the leak guard: `framework_paths` reads
  every anchored, wildcard-free line (`templates/githooks/pre-push`), unchanged (AC-5.1, UB-5).

### D6 — Part 6.2 and the "Shipped Python" list (AC-2.7, UB-1, DL-008)

- Part 6.2 gains, right after its `scripts/framework_settings.py` bullet: "- `scripts/install_mode.py`: copy from
  `src/payload/scripts/install_mode.py` in every install, with `scripts/framework_settings.py`: the mode script Rules 7
  and 8 run from the staging export, through which `scripts/run_checks.py` and `scripts/run_tests.py` read the
  install mode; it imports `framework_settings.py`, `framework_update_check.py` and `suite_semaphore.py` from its own
  directory."
- The appendix "Shipped Python referenced by this prompt" gains "- `scripts/install_mode.py` (always: the install
  mode Rules 7 and 8 read and record, and the no-commit install's local writes, PART 6.2)".

### D7 — PART 13 (AC-1.5, AC-2.5, AC-2.9, AC-3.1, AC-6.2)

- The opening paragraph gains, after the marker sentence: "In the no-commit mode the marker is written with
  `install_mode.py marker --client kiro` (Rule 8)." It names no `.claude/` path
  (`test/test_release_install_instructions.py` `FINAL_PART_KIRO`).
- The Verification checklist gains, after item 13:

  ~~~text
  14. **No-commit mode** (Rule 8) — `git status --porcelain --untracked-files=all` prints nothing (it
      lists one line per untracked file, whatever the clone's `status.showUntrackedFiles`). A path it
      lists that setup created and that has no entry is excluded with `install_mode.py exclude` and the
      check run again; a file setup created that it still lists once its entry is present is re-included
      by a `!` line of the target's `.gitignore`, whose lines take precedence over the exclude file's
      (git-scm.com/docs/gitignore), so setup deletes that file and "Files preserved (existing)" lists its
      path, as Rule 8's Rule 1 row lists a tracked path. In this mode no item checks that a file is
      tracked or committed (Rule 8).
  ~~~

- The report's `## Summary` gains three lines after `- Migration date:`:

  ~~~text
  - Install mode: [committed / no-commit] ([asked / recorded / not a git repository])
  - Disclosure answer: [required / not-required / unasked / none: committed install]
  - Skipped in the no-commit mode: [each skipped step of Rule 8 and each capability it names as not yet
    available, with its issue / none]
  ~~~

### D8 — The map and the templates README

- `docs/forLLMConsumption.md`, the `src/payload/scripts/install_mode.py` bullet of `## Layout`: `marker`
  (`.claude/FRAMEWORK_COMMIT`, or `.kiro/FRAMEWORK_COMMIT` with `--client kiro`); with no record `get` reads either
  marker as `committed`; `prompts/setup-kiro.txt` Rule 7 asks the mode and its Rule 8 is the Kiro no-commit path
  (#194); the `installer-e2e` list gains `test/e2e_installer/e2e_kiro_no_commit.py`. The bullet keeps the phrases
  `test/test_install_mode_texts.py` `test_the_map_names_the_script` reads.
- `templates/README.md`, the `scripts/install_mode.py` row: its "When to use" cell still starts with "Always" and
  names "setup-claude's Rules 6, 8 and 9 and setup-kiro's Rules 7 and 8" in place of "the setup prompt's Rules 6, 8
  and 9".

## Correctness Properties

- **P-1.1 (AC-1.1)**: Rule 6 places `<staging>` outside the target (TXT-1); Rule 7 holds one question block of at
  most five lines, options `committed (Recommended)` then `no-commit` (TXT-2); and writes nothing until it is answered
  (TXT-3); its reviewed text holds (TXT-18).
- **P-1.2 (AC-1.2)**: one sentence of Rule 7 names `install_mode.py set --mode` and "before any other write" (TXT-3);
  the record in the git common directory holds `no-commit` after `set` (E2E-6).
- **P-1.3 (AC-1.3)**: Rule 7 runs `<staging>/src/payload/scripts/install_mode.py get` after Rule 6's pin and export,
  takes the committed install unasked with no record where no git repository is found, and stops on any other
  non-zero exit quoting standard error (TXT-4).
- **P-1.4 (AC-1.4)**: Rule 6's one-message sentence names Rule 7; Rule 7's names Rule 6 and Rule 8's disclosure
  question; Rule 8's names Rule 7 and Rule 6 (TXT-5).
- **P-1.5 (AC-1.5)**: the Summary's `- Install mode:` line names both modes and the three ways (TXT-16).
- **P-2.1 (AC-2.1)**: after the sequence the status prints nothing, `HEAD` and every tracked file's bytes and the
  tracked list are as before (E2E-1).
- **P-2.2 (AC-2.2)**: the entry rule names `/.kiro`, the three one-entry directories, the never-hidden-whole
  directories, Part 1's no empty directory and `core.excludesFile` (TXT-6); the seeded line is kept, each entry
  appended once, and the exclude file is the `check-ignore` source of every written path (E2E-2).
- **P-2.3 (AC-2.3)**: the left-out sentence names `!`, `build/`, `dist/`, `/lib/`, `/var/` and `cdk/` (TXT-6).
- **P-2.4 (AC-2.4)**: each row takes exactly one branch (TXT-7); each of R1 to R27 is found once, AC-2.4's extra
  steps among them (R4, R11, R12, R15, R17, R21) (TXT-8).
- **P-2.5 (AC-2.5)**: R1 names the re-included delete and "Files preserved (existing)" (TXT-8); item 14 names the
  delete (TXT-15).
- **P-2.6 (AC-2.6)**: R5, R6 and R9 name `setup_hooks.py --hook-source <staging>/templates/githooks`, the files not
  written and the tools by name with #180 (TXT-8); the reviewed text holds (TXT-18).
- **P-2.7 (AC-2.7)**: Part 6.2 copies the script in every install and "Shipped Python" lists it (TXT-13); Step A's
  remedy names `python scripts/install_mode.py exclude` (TXT-12); `get` from the copied `scripts/install_mode.py`
  answers `no-commit` (E2E-6).
- **P-2.8 (AC-2.8)**: R14 is `skipped: #195`; R16, R17 and R27 are `skipped: #196`; a skipped row names only #195 or
  #196 (TXT-7, TXT-8).
- **P-2.9 (AC-2.9)**: item 14 (TXT-15), the capabilities sentence (TXT-9) and the Summary's skipped line (TXT-16);
  the reviewed text holds (TXT-18).
- **P-3.1 (AC-3.1)**: `marker --client kiro` excludes and writes `.kiro/FRAMEWORK_COMMIT` (UNIT-3) and refuses a
  tracked one (UNIT-4); R24 and PART 13's sentence name the command (TXT-8, TXT-14); in the sequence the marker is
  untracked, holds the line and is hidden by the exclude file (E2E-3).
- **P-4.1 (AC-4.1)**: R2 and R18 to R22 are untracked only (TXT-8); the layout is in place (E2E-5).
- **P-4.2 (AC-4.2)**: Rule 8's search bullet and R18 (TXT-11); the installed 8.37 file holds it (E2E-5).
- **P-5.1 (AC-5.1)**: the exclude file holds the whole line `/.kiro`, and `framework_paths` names `.kiro` and every
  anchored entry the sequence wrote (E2E-4).
- **P-6.1, P-6.2 (AC-6.1, AC-6.2)**: Rule 8's disclosure block equals setup-claude Rule 8's, and its sentences name
  the one message, `get --disclosure`, `unasked` and `set --mode no-commit --disclosure <answer>` (TXT-10); the
  Summary's disclosure line (TXT-16); `get --disclosure` prints `required` after the sequence (E2E-6).
- **UB-1**: TXT-17; the existing pins of the Parts Rule 8 leaves as written (`test/test_git_hooks_texts.py`,
  `test/test_setup_prompts_gitignore.py`, `test/test_framework_install_layout.py`) pass unchanged.
- **UB-2**: UNIT-1, UNIT-2; TXT-4's `.kiro/FRAMEWORK_COMMIT` sentence.
- **UB-3**: the existing `test/test_framework_update_check_texts.py` `test_the_setup_prompts_ask_the_mode_once`
  (`RULE_6_KIRO`), whose cut now ends at `### Rule 7:`; TXT-1 finds `### Rule 6:` once.
- **UB-4**: the existing `test_get_prints_not_installed_without_a_record_or_a_marker`,
  `test_get_prints_committed_for_a_marker_and_no_record` and `test_marker_writes_its_line_after_its_entry`, and
  `test/test_install_mode_texts.py`, pass unchanged; `prompts/setup-claude.txt` is not in the diff.
- **UB-5**: `test/test_git_hooks.py`, `src/payload/test/test_setup_hooks.py`, `test_run_checks.py` and
  `test_run_tests.py` pass unchanged; none of their sources is in the diff.

## Testing Strategy

No criterion quantifies over an input domain beyond what the existing properties of `test_install_mode.py` draw, so
every new test is an example test.

| Id | Test | Criteria | Job |
|---|---|---|---|
| UNIT-1 | `test_get_prints_committed_for_a_kiro_marker_and_no_record` | UB-2 | `verify` (`tests`) |
| UNIT-2 | `test_a_record_wins_over_the_kiro_marker` | UB-2 | `verify` (`tests`) |
| UNIT-3 | `test_marker_for_kiro_writes_its_line_after_its_entry` | AC-3.1 | `verify` (`tests`) |
| UNIT-4 | `test_a_tracked_kiro_marker_is_refused_before_any_write` | AC-3.1 | `verify` (`tests`) |
| UNIT-5 | `test_marker_takes_no_other_client` | D2 | `verify` (`tests`) |
| UNIT-6 | `test_the_markers_are_the_update_checks_markers` | D1, D2 | `verify` (`tests`) |
| TXT-1 | `test_rule_6_stages_outside_the_target` | AC-1.1, UB-3 | `verify` (`tests`) |
| TXT-2 | `test_rule_7_asks_the_install_mode_question` | AC-1.1 | `verify` (`tests`) |
| TXT-3 | `test_rule_7_writes_nothing_until_it_is_answered` | AC-1.1, AC-1.2 | `verify` (`tests`) |
| TXT-4 | `test_rule_7_reads_the_state_with_get` | AC-1.3, UB-2 | `verify` (`tests`) |
| TXT-5 | `test_the_questions_go_in_one_message` | AC-1.4 | `verify` (`tests`) |
| TXT-6 | `test_rule_8_defines_the_branches_and_the_entries` | AC-2.2, AC-2.3 | `verify` (`tests`) |
| TXT-7 | `test_every_row_of_rule_8_takes_one_branch` | AC-2.4, AC-2.8 | `verify` (`tests`) |
| TXT-8 | `test_rule_8_has_a_row_for_each_diverging_step` | AC-2.4 to AC-2.8, AC-3.1, AC-4.1 | `verify` (`tests`) |
| TXT-9 | `test_rule_8_names_the_capabilities_not_yet_available` | AC-2.9 | `verify` (`tests`) |
| TXT-10 | `test_rule_8_asks_the_disclosure_question` | AC-6.1, AC-6.2 | `verify` (`tests`) |
| TXT-11 | `test_rule_8_holds_the_search_bullet` | AC-4.2 | `verify` (`tests`) |
| TXT-12 | `test_rule_8_holds_the_step_a_remedy` | AC-2.7 | `verify` (`tests`) |
| TXT-13 | `test_part_6_2_copies_the_mode_script` | AC-2.7, UB-1 | `verify` (`tests`) |
| TXT-14 | `test_part_13_writes_the_kiro_marker_in_the_no_commit_mode` | AC-3.1 | `verify` (`tests`) |
| TXT-15 | `test_part_13_item_14_checks_the_status` | AC-2.5, AC-2.9 | `verify` (`tests`) |
| TXT-16 | `test_the_summary_names_mode_disclosure_and_skips` | AC-1.5, AC-2.9, AC-6.2 | `verify` (`tests`) |
| TXT-17 | `test_the_committed_install_keeps_its_wording` | UB-1 | `verify` (`tests`) |
| TXT-18 | `test_rules_7_8_and_item_14_keep_their_reviewed_text` | AC-1.1 to AC-1.4, AC-2.6, AC-2.7, AC-2.9, AC-3.1, UB-1, UB-3 | `verify` (`tests`) |
| TXT-19 | `test_the_map_names_the_kiro_no_commit_install` | D8 | `verify` (`tests`) |
| E2E-1 | `test_the_kiro_no_commit_install_leaves_the_tree_as_it_was` | AC-2.1 | `installer-e2e` |
| E2E-2 | `test_every_written_path_is_excluded_by_the_clone_exclude_file` | AC-2.2 | `installer-e2e` |
| E2E-3 | `test_the_kiro_marker_is_written_untracked_and_excluded` | AC-3.1 | `installer-e2e` |
| E2E-4 | `test_the_leak_guard_names_kiro_and_every_anchored_path` | AC-5.1 | `installer-e2e` |
| E2E-5 | `test_the_kiro_layout_is_in_place` | AC-4.1, AC-4.2 | `installer-e2e` |
| E2E-6 | `test_the_record_holds_no_commit_and_the_disclosure` | AC-1.2, AC-2.7, AC-6.2 | `installer-e2e` |

`verify` (`tests`) is the `tests` leg of the `verify` job, `python scripts/run_checks.py --group tests`; locally
`python scripts/run_tests.py src/payload/test/test_install_mode.py test/test_kiro_no_commit_texts.py`.

**Unit rows** (`src/payload/test/test_install_mode.py`, its loading, seams and real-git fixtures): UNIT-1 tracks
`.kiro/FRAMEWORK_COMMIT` with no record, and `get` prints `committed`; UNIT-2 adds a `no-commit` record, and `get`
prints `no-commit`; UNIT-3 runs `marker --client kiro --line L` and asserts `wrote .kiro/FRAMEWORK_COMMIT`, the exclude
file gaining `/.kiro/FRAMEWORK_COMMIT` once after its prior bytes, the file holding L and a line feed, and no
`.claude/FRAMEWORK_COMMIT`; UNIT-4 tracks `.kiro/FRAMEWORK_COMMIT` and asserts exit 1 with the exclude file and the
marker's bytes unchanged; UNIT-5 passes `--client codex` and asserts exit 2 and nothing written; UNIT-6 asserts that
the values of `MARKER_OF` are the `as_posix()` forms of `framework_update_check.MARKER_PATHS`. UNIT-2, UNIT-5 and
TXT-17 are guards that pass before the change; tasks.md places each in a TEST task together with a test that is red
today (UNIT-1, UNIT-3, TXT-1).

**Text pins** (`test/test_kiro_no_commit_texts.py`) follow `test/test_install_mode_texts.py`: a section is cut from a
start that occurs once to the first end outside a fenced block; a missing section fails naming its heading; phrases
match on folded plain text (whitespace folded, backticks dropped, case ignored, whole tokens, a path phrase not inside
a longer path); phrases stated together lie in one sentence; negation words are read in the clause before a phrase.
Sections: setup-kiro's Rules 6, 7 and 8 (`SUBSECTION_END_RE`), Part 6.2, PART 13 before its checklist, item `14.` of
its checklist, the report's `## Summary`, 8.37's and 9.4's fenced blocks, "Shipped Python", setup-claude's Rule 6
and Rule 8 question blocks, and the map's `## Layout`. Oracles:

- TXT-7 parses Rule 8's table row by row: two cells; each branch cell starts with exactly one of `untracked only`,
  `shipped command:`, `skipped: #`; a skipped cell names only issues of `SKIP_ISSUES = {195, 196}`.
- TXT-8's `DIVERGING_STEPS` holds, for each of R1 to R27, its step cell and the branch and code spans D5 gives its
  branch cell; exactly one row's folded step cell equals each step cell.
- TXT-2 and TXT-10 compare the question blocks with setup-claude Rule 6's and Rule 8's blocks.
- TXT-11 finds one fenced block in Rule 8 that names `grep`, `glob`, `exclude file`, `.kiro/`, `read tool` and
  `git grep --untracked --no-exclude-standard`, and R18's branch names `native-tools-over-shell.md`.
- TXT-17: 8.37's own block names no `git grep` and still holds "Search with the search tools"; 9.4's Step A still
  holds "add an entry to .gitignore"; Part 2.3 still names `git config --local core.hooksPath .githooks`.
- TXT-18 holds the folded text of Rule 7, Rule 8 and PART 13 item 14 equal to `RULE_7_TEXT` (D4), `RULE_8_TEXT` (D5:
  its prose, rows R1 to R27 and its fenced blocks) and `ITEM_14_TEXT` (D7), and Rule 6's staging paragraph and
  Part 6.2's mode-script bullet equal to `RULE_6_STAGING_TEXT` (D3) and `MODE_SCRIPT_BULLET_TEXT` (D6), whose phrase
  checks TXT-1 and TXT-13 a negation passes (DL-023), and, in plain form, Rule 6's one-message sentence and PART 13's
  no-commit marker sentence equal to `RULE_6_ONE_MESSAGE_TEXT` and `NO_COMMIT_MARKER_TEXT` (DL-024). It names the
  first sentence that differs, as
  `test/test_install_mode_texts.py` `test_rules_6_and_7_keep_their_reviewed_text` does.

**The end-to-end check** (`test/e2e_installer/e2e_kiro_no_commit.py`) follows `e2e_install_mode.py`: the update
check's end-to-end module loaded by path for `UpdateProject.identity` and `run_bounded`; every git call with `-C`, an
empty `core.excludesFile`, and `FixtureGit.assert_own_repository` before any write; every command a `sys.executable`
child whose working directory is the target, the checkout's `src/payload/scripts/install_mode.py` standing in for
`<staging>`'s copy. The world, built once per module: a repository T with a tracked `.gitignore` (`__pycache__/`),
`pyproject.toml` and `README.md`, one commit, and its exclude file seeded with `/operator-notes.txt`. The sequence:

1. `get` prints `not-installed`.
2. `set --mode no-commit`, then `set --mode no-commit --disclosure required`.
3. `exclude /.kiro /venv /tmp /credentials __pycache__/ *.py[cod] .pytest_cache/ /reports/`, then
   `exclude /scripts/<name>` for each script of step 4.
4. The copies into `T/scripts/` from `src/payload/scripts/`: `install_mode.py`, `framework_settings.py`,
   `framework_update_check.py`, `suite_semaphore.py` (Part 6.2) and `run_tests.py`, `run_checks.py`,
   `ci_outage_mode.py`, `setup_hooks.py` (Part 2.2 item 3).
5. The copies into `T/.kiro/` as PART 8A places them: `clients/kiro/agents/` and `clients/kiro/prompts/`; the
   `src/hooks/` files of 8A.2's copy list into `.kiro/hooks-bin/` and `tests/`; `clients/common/phases/` into
   `.kiro/specs/_workflow/phases/` and `review-contract`, `delivery`, `wrapper-text` of `clients/common/docs/` into
   `.kiro/docs/`, both with the `kiro` rewrites of `framework_installer/layout.json`. Then, under `.kiro/steering/`,
   the files taken from `prompts/setup-kiro.txt` with the section cuts of `test/test_kiro_no_commit_texts.py`
   (TXT-11, TXT-12, TXT-17), that module loaded by path as the update check's end-to-end module is:
   `native-tools-over-shell.md` (8.37's fenced block, Rule 8's search bullet after its search bullet) and
   `git-workflow-shared.md` (9.4's fenced block, Step A's paragraph replaced by Rule 8's remedy); and the files the
   fixture writes itself: `git-commit.kiro.hook` under `.kiro/hooks/` (9.5's fields as JSON),
   `.kiro/settings/mcp.json` (Part 0.1, an empty `mcpServers`), `.kiro/settings.json` (PART 11). The module reads
   the prompt with `Path.read_text(encoding="utf-8")`, whose universal newlines
   (docs.python.org/3/library/functions.html#open) give the Windows leg's CRLF checkout the same cuts and the same
   replacement.
6. `marker --client kiro --line <MARKER_LINE>`, its sha one repeated digit so the secret scan passes it.
7. `get` and `get --disclosure` from `T/scripts/install_mode.py`.

Before step 1 and after step 7 the module reads the status (`--untracked-files=all`), `HEAD`, `git ls-files -z`, every
tracked file's bytes and the exclude file's bytes; after step 7, one `git check-ignore -v -z --non-matching --stdin`
call over every written path, whose source field, resolved against T's root, is `<common>/info/exclude`, and
`git ls-files -- .kiro/FRAMEWORK_COMMIT`. E2E-4 loads `templates/githooks/pre-push`
with `importlib.machinery.SourceFileLoader`, as `test/test_git_hooks.py` does, and calls
`framework_paths(exclude=<common>/info/exclude)`. E2E-5 asserts: each `clients/kiro/agents/*.json` under
`.kiro/agents/` parses, its `name` is its stem and each `prompt: "file://<x>.md"` has `<x>.md` beside it; each
`clients/kiro/prompts/*.md` under `.kiro/prompts/`; `.kiro/hooks-bin/kiro_hooks.py`, `hooklib.py` and every
`gate_*.py` of `src/hooks/`; each phase file and doc; both steering files open with front matter, 8.37's
`inclusion: always` and holding `git grep --untracked --no-exclude-standard`. The oracles are the module's literals
and D4 and D5, never script code.

## Deviations flagged

- 8.37 sends every search to the search tools; in the no-commit mode its bullet leaves one shell search, for a
  framework path the exclude file hides (AC-4.2, DL-012).
- setup-claude Rule 8's row for Part 11 item 3 proves the commit and push split with a commit and a push; R25 checks
  the configuration only and makes no commit (AC-2.1, DL-013).
- setup-claude Rule 8 writes Part 9's `.gitattributes` union lines untracked only; R23 writes none (AC-2.6, DL-014).
- `read_mode` reads a committed Kiro install with no record as `committed` for every caller, setup-claude's Rule 6
  included (D1, UB-4, DL-010).

## Security Considerations

- **Paths.** `marker` writes one of two fixed markers, never a path the caller names; the marker line and the tracked
  refusals run before any write (UNIT-4, UNIT-5). `read_mode` tests two fixed paths under the root and starts no
  process beyond `Clone.at`'s.
- **Excludes.** Every entry goes through `add_excludes`' refusals; none reaches `core.excludesFile`, whose paths Kiro's
  read tool refuses, while `info/exclude` does not block a read (research/kiro-behaviour.md §1,
  kiro.dev/docs/kiroignore/).
- **Leak guard.** `/.kiro` puts every `.kiro/` path under #176's guard; a push that carries one is refused.
- **Search.** The shell search is a fixed `git grep` form naming a framework path, never `.` or `credentials/`, its
  pattern passed with `-e`; no shell variable is set.
- **Disclosure.** Recorded only; the wrappers refuse to open a pull request while it is `required` or `unasked`.
- No new credential, permission or network path.

## Operability

`install_mode.py get` prints the state and `get --disclosure` the answer; `marker --client kiro` prints
`wrote .kiro/FRAMEWORK_COMMIT`; an error is one line per problem on standard error, exit 1; a usage error is
argparse's, exit 2. The report's Summary names the mode,
the way it was reached, the disclosure answer and each skipped step with its issue; item 14 names the paths it
excluded or deleted.

## Residuals

- Work-session texts of a no-commit install → #196: 9.1's SKIPPED remedy edits `pyproject.toml`; 9.4's Steps C to F
  commit and push, Step E under `required` too, and a push that carries GitLab's `-o merge_request.create` opens a
  merge request with no wrapper call.
- The update of a Kiro no-commit install writes its marker with `install_mode.py marker --client kiro` → #195.
- A target that tracks `.kiro` as a symlink gets every `.kiro/` write outside its tree → ledger.
- A `.gitignore` that re-includes `/.kiro` itself makes item 14's delete rule remove the install → ledger.
- A refused `set`, `exclude` or `marker` has no stated outcome in either setup prompt → ledger.
- No command switches a no-commit install back to committed; its exclude entries stay → ledger.
- `requirements.md` § Residuals stand; its probe also covers the agents' `file://.kiro/steering/**/*.md` resources.

## User Prompts

The operator's prompts that drove this design, verbatim from `prompts.md`:

2026-12-28, on #166 ("When does Kiro get the no-commit install?"):

> In scope, as its own child issues (Recommended)

2027-01-01, the backlog run that picked #194:

> /auto-work
