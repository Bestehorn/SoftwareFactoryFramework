# Design — issue #177: the install-mode question and a no-commit path in the Claude setup prompt

Tier: M (DL-001). Requirements: `requirements.md` (AC-1.1 to AC-5.3, UB-1, UB-2). Decisions: DL-005 to DL-021.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-27 — the operator (the ask of parent #166)
>
> File the companion repository, hidden-in-tree first; When applied to a repo where this is not installed, the user
> gets a question. Use the issue intake agent.

> ## 2026-12-27 — the operator (the split that filed #177)
>
> Split 166 into child issues using the issue intake agent

> ## 2026-12-27 — the Ask of issue #177, as intake wrote it
>
> `prompts/setup-claude.txt` installs only by committing. It gains the install-mode question, asked when the
> framework is not installed in the target, and a no-commit path (stage 1 of #166): the same files in the tree, no
> tracked file edited, every installed path in `.git/info/exclude`, `CLAUDE.local.md` as the root instructions, the
> target's `AGENTS.md` still loaded, the marker local, and a record of the chosen mode. That record is the interface
> the siblings read; where it lives is for the spec, as is the question's wording. Claude Code only: Kiro is
> undecided on #166.

> ## 2026-12-27 — the operator (starting this run)
>
> /auto-work

> ## 2026-12-28 — the operator's answers on #166, quoted on #177
>
> "All of these repo types are in scope" · "No, the operator discloses by hand" · "Team from stage 1"

## Overview

Three product pieces and their tests:

1. `src/payload/scripts/install_mode.py` — the mode script: reads and writes the mode record in the git common
   directory, and performs the no-commit path's local writes (exclude entries, the marker, `CLAUDE.local.md`).
2. `prompts/setup-claude.txt` — Rule 6 takes the install state from the script and asks the install-mode question;
   Rule 7 places its export outside the target and shares one message with that question; a new Rule 8 states the
   branch every diverging step takes in the no-commit mode; Part 5.3 copies the script; Part 11 gains the status
   check and the report lines.
3. The installer layout row for the script; docs: the map line, the shipped-Python lists.

The committed install keeps every write, edit and commit it makes today (UB-1): its only additions are the question,
`set --mode committed` and `scripts/install_mode.py`. Nothing else in the prompt's Parts is reworded.

## Design

### D1 — The mode script, where it runs from (DL-005, DL-016)

`src/payload/scripts/install_mode.py`, standard library only, Python 3.9+, laid out like its neighbours: a module
docstring with USAGE, FILES and EXIT CODES (`src/payload/scripts/framework_settings.py`, `framework_update_check.py`),
its own directory put on `sys.path` before it imports `framework_settings` and `framework_update_check` (the
`framework_update_check.py` idiom), and the working directory taken as the project root (`framework_settings.main`
passes `Path.cwd()`).

Reuse, by import from `framework_settings`: `write_atomically` (every file the script writes), `isolated_git_env` and
`GIT_TIMEOUT_SECONDS` (every git call). By import from `framework_update_check`, which lies beside the script with
`suite_semaphore.py` in the export and in `scripts/` (Parts 2.2, 5.3), as `framework_update_issue.py` imports it:
`common_git_dir(root=...)` (its `UpdateCheckError` raised as `NotAGitRepositoryError`), `RELEASE_TAG_RE` and
`CALENDAR_DATE_RE`.

How the prompt reaches it:

- **At question time** (Rule 6), nothing of the framework exists in the target. Rule 7 has already exported the
  pinned release into `<staging>`, which this change places outside the target's working tree and git directory, so the
  prompt runs `python <staging>/src/payload/scripts/install_mode.py` with the target root as working directory. The
  export holds the modules it imports beside it, so the imports resolve there. Every call setup makes, in either mode,
  uses the export's copy, so no Part's order matters.
- **In every install** (DL-013), Part 5.3 copies it to `scripts/install_mode.py` in the sentence that copies
  `framework_settings.py`, beside which it runs. In the no-commit mode that copy, like `framework_settings.py`'s, is an
  untracked one under Rule 8's Part 5.3 row; neither needs a step of its own. Siblings call
  `python scripts/install_mode.py get` in both modes.
- **The installer engine** gets the same file: `src/payload/scripts/framework_installer/layout.json` gains the
  `shared` row `src/payload/scripts/install_mode.py` → `scripts/install_mode.py` with no `group` and not executable,
  as the `framework_settings.py` row, so `framework_install.py install` and `apply` place it.
  `test/test_framework_install_layout.py` `D6_SHARED`, the only test that pins the shipped rows, gains the same
  tuple. The row does not replace Part 5.3's copy: `prompts/setup-claude.txt` copies its files itself and names no
  `framework_install.py` (only `prompts/update.txt` runs the engine). A `shared` row is read for every project the
  engine installs, a Kiro-only one included (`framework_installer/release.py` `row_is_read`); nothing there calls the
  script (D9).

### D2 — The mode record (DL-006)

`<git common directory>/framework-install-mode.json`, beside `framework-update.json` and `ci-outage-mode`: never
committed, one file per clone, the same file from the main checkout and every linked worktree
(git-scm.com/docs/gitrepository-layout). Content: one JSON object, indent 2, LF, written atomically:

```json
{
  "mode": "no-commit"
}
```

`mode` is `committed` or `no-commit` (constants `FIELD_MODE`, `MODE_COMMITTED`, `MODE_NO_COMMIT`). A reader takes
`mode` and ignores every other member (DL-003). A record that is not readable UTF-8 JSON, not an object, or whose
`mode` is missing or another value is an error that names the file; `get` never falls back past a broken record.

### D3 — The command line (DL-005, DL-012, DL-018)

| Command | Does | Standard output |
|---|---|---|
| `get` | the record's `mode`; with no record, `committed` where `.claude/FRAMEWORK_COMMIT` exists under the root, else `not-installed` | one line: `committed`, `no-commit` or `not-installed` |
| `set --mode {committed,no-commit}` | writes the record (D2), replacing one that exists | `recorded <mode>` |
| `exclude ENTRY...` | appends, once each and in the order given, every ENTRY the clone's exclude file does not hold as a whole line (a line's bytes, a last line with no line feed included, one carriage return at its end dropped, as git reads the file: `dir.c` `add_patterns`, `add_patterns_from_buffer`); keeps every byte the file held, adding a line feed first where its last line has none; creates `info/` and the file where absent; writes nothing when every entry is present | `excluded <entry>`, one per appended entry |
| `marker --line LINE` | `exclude /.claude/FRAMEWORK_COMMIT`, then writes LINE and a line feed to `.claude/FRAMEWORK_COMMIT` | `wrote .claude/FRAMEWORK_COMMIT` |
| `instructions --from FILE` | `exclude /CLAUDE.local.md`, then writes `CLAUDE.local.md` at the root (replacing an untracked one, whose text Rule 8's Part 8.1 row has already merged into FILE): the line `@AGENTS.md` and an empty line first where the root holds a file `AGENTS.md` and no line of FILE is exactly `@AGENTS.md`, then FILE's text with a final line feed; never touches `CLAUDE.md` | `wrote CLAUDE.local.md` |

The clone's exclude file is `<git common directory>/info/exclude`; git reads it for every worktree of the clone
(gitrepository-layout: "`$GIT_COMMON_DIR/info` will be used instead") and treats its patterns as written at the root
of the working tree, where a leading `/` anchors one (git-scm.com/docs/gitignore). Refusals, each before any write:

- `exclude`: an empty entry, one with leading or trailing whitespace, a line break or a backslash, one starting with
  `#` (a comment) or `!` (a negation would un-exclude a path). All entries are judged first; one bad entry writes none.
- `marker`: LINE that is not exactly three fields separated by single spaces, each matched whole (`re.fullmatch`) — a
  full lowercase hexadecimal commit sha, a date `framework_update_check.CALENDAR_DATE_RE` fully matches and a release
  tag `framework_update_check.RELEASE_TAG_RE` fully matches.
- `marker`, `instructions`: a target path that `git ls-files -z -- <path>` lists (a tracked file is never written,
  AC-2.1); `instructions`: FILE missing, unreadable or empty.

Exit codes as `framework_settings.py`: 0 done, 1 an `InstallModeError` (each `details` line logged on standard error,
no traceback), 2 usage (argparse's own exit; `--mode` has `choices`). The answer of `get` and the confirmations go to
standard output through the module's own `_emit`, written as `framework_settings._emit` is; errors through `logging`,
configured only under `__main__`.

Errors (coding standards 5 and 6), each constructed `(message, details=None)` like `framework_settings.SettingsError`:

```
InstallModeError                 base: message, details (one line per problem)
├── NotAGitRepositoryError       rev-parse or ls-files failed, timed out or could not run
├── ModeRecordError              the record is unreadable or malformed (D2)
├── ExcludeEntryError            an entry `exclude` refuses
├── MarkerLineError              a LINE `marker` refuses
├── TrackedPathError             the target tracks CLAUDE.local.md or the marker
└── LocalWriteError              a write failed (wraps framework_settings.SettingsError)
```

Structure: a frozen dataclass `Clone` (`root`, `common`) built by `Clone.at(root=...)`, with `record_path` and
`exclude_path`; module functions `read_mode`, `record_mode`, `add_excludes`, `write_marker`,
`write_local_instructions` (named parameters throughout) that the tests call and `main(argv=None)` dispatches to.

### D4 — Which entries the no-commit path writes (DL-008, DL-015)

Every path is excluded before the Part that creates it writes it, by `exclude` with entries anchored by a leading `/`:

- a directory setup creates whole, where it is `.claude/` or a directory below it, `venv/`, `tmp/` or `credentials/`,
  takes one entry (`/.claude`, `/.claude/hooks`, `/venv`);
- every other file setup creates takes its own entry (`/scripts/run_tests.py`, `/config/framework.json`,
  `/.mcp.json`), so a directory the target may use itself (`scripts/`, `test/`, `docs/`, `config/`, `src/`) is never
  hidden whole;
- Part 1 creates no empty directory: a directory appears when a later Part writes a file into it;
- of Part 3's entries and the Kiro standard's it adds to, only the lines that match what setup or a tool it installs
  writes go to the exclude file as written (such as `__pycache__/`, `*.py[cod]`, `venv/`, the tool caches,
  `/reports/`, the `.claude/` lines, `credentials/*`), with Part 13.1's `.claude/worktrees/`; the `!` lines and the
  build-output and root-directory lines (`build/`, `dist/`, `/lib/`, `/var/`, the `cdk/` lines and their kind) are
  left out. The kept lines also cover what the tools generate, such as the `scripts/__pycache__/` the script's own
  import writes.

Part 11's status check (D8) catches a path setup created without an entry, such as what an editable install writes:
the agent excludes it with `exclude` and runs the check again. A created file its present entry cannot hide is
deleted (D8).

### D5 — Settings and hooks in the local settings file (DL-007)

In the no-commit mode `.claude/settings.json` is never written. Parts 0.2 and 5.1 merge their permissions into
`.claude/settings.local.json`, which already carries Part 5.4's `env` block; Claude Code applies that file over the
shared one, merges lists such as `permissions.allow` across files, and applies an untracked local file's allow rules
without the workspace-trust step (code.claude.com/docs/en/settings, "Keep personal settings out of a repository",
"Lists merge instead of overriding"). Parts 6.2 and 12.2 run the shipped command
`python .claude/hooks/hooks.py registration --local --no-commit` (#181; `src/hooks/hooks.py` `NO_COMMIT_MARKER`), then
`selftest`; `registration --check` and the self-test judge the local file wherever `settings.json` holds no framework
entry (`src/hooks/hooks.py` module docstring), and `_doubled_half` reports a `settings.json` that registers the
framework beside the local registration.

### D6 — Rules 6 and 7: the state, the question, one message (DL-005, DL-011, DL-017, DL-019, DL-021)

Rule 7 gains two sentences: the staging directory is a new directory created for this setup that only the operator
can write, outside the target's working tree and git directory (`tempfile.mkdtemp`, given a `dir` outside the target
where `tempfile.gettempdir()` lies inside it, as under an installed target's scoped temp,
docs.python.org/3/library/tempfile.html); when Rule 6 asks the install-mode question, both questions go in one
message. Its `update.mode` question, the condition that skips it and the default it falls back to are unchanged.

Rule 6: the discovery says Rule 7's pin and export come first, and its list changes in two lines:

```
- Does .claude/ already exist? (Rule 1 merge)
- Install state? (python <staging>/src/payload/scripts/install_mode.py get, run from the target root:
  committed, no-commit or not-installed)
```

and the paragraph after the list states the branch:

- `committed` or `no-commit`: ask nothing and apply that mode (AC-5.2, UB-2).
- `not-installed`: ask the question below, in the five-line shape of `continuous-work.md`, in one message with Rule
  7's question when that is asked too (AC-1.2); write nothing in the target's working tree or git directory until it
  is answered (AC-1.1); then run `install_mode.py set --mode <answer>` before any other write (AC-5.1). Rule 7's
  question stays open as today.
- Where the first discovery line finds no git repository, `get` is not run: the committed install is taken, unasked,
  and no record is written (DL-011). Any other non-zero exit of `get` stops setup before any write, its standard
  error quoted in the report.

The question, verbatim:

```
How should the framework be installed in this repository?
- committed (Recommended): its files are committed here and shared with everyone who clones the repository.
- no-commit: its files stay in this clone only, hidden by the clone's exclude file; nothing is committed.
```

The Situation recorded at the top of the report names the install mode.

### D7 — Rule 8: the no-commit mode (DL-009)

A new `### Rule 8: The no-commit mode`, after Rule 7, whose first sentence limits it to the no-commit mode, governs
every Part there the way Rule 1 does; no Part's own text changes for it. It opens with the three branches of AC-2.3 by
name — **untracked only** (the file is written only where the target does not track its path, its entry written with
`install_mode.py exclude` before the file, D4), **shipped command**, **skipped: #N** (the step does not run and the
report names it with the issue) — and D4's entry rule, its left-out lines named, then the table:

| Diverging step | No-commit branch |
|---|---|
| Rule 1: a merge into a file the target tracks | untracked only: a tracked path is not written, and a file the target's `.gitignore` re-includes is deleted at Part 11 item 16 (D8); "Files preserved / merged" lists both |
| Part 0.1: `.mcp.json` | untracked only |
| Parts 0.2, 5.1: permissions in `.claude/settings.json` | untracked only: merged into `.claude/settings.local.json` (D5) |
| Part 2.2 items 1, 2, 4, 5: `.pre-commit-config.yaml`, `.githooks/` with its index mode, line-ending rule and commit, `.secrets.baseline`, `scripts/setup-hooks.sh` | skipped: #179 |
| Part 2.2 item 3: the check scripts | untracked only |
| Part 2.3: `core.hooksPath` | skipped: #179 |
| Parts 3, 12.4, 13.1: `.gitignore` lines | untracked only: the lines D4 keeps, written to the exclude file with `exclude` |
| Part 4: `pyproject.toml` | skipped: #180 |
| Part 5.3: the copies (`scripts/install_mode.py` and `scripts/framework_settings.py` among them), the credential stubs, `set update.mode`, `record-source` into `config/framework.json` | untracked only |
| Part 5.3: `framework_update_issue.py labels` | skipped: #183 |
| Part 5.4: the reaper and its test | untracked only |
| Parts 6.2, 12.2: the `hooks` block of `.claude/settings.json` | shipped command: `python .claude/hooks/hooks.py registration --local --no-commit` (#181), then `selftest` |
| Part 7: the CI jobs | skipped: #172 |
| Part 7.1: the steward, its workflows, the labels, the bootstrap pull requests | skipped: #172 |
| Part 8.1: `CLAUDE.md` | untracked only: the root instructions composed into a file under `<staging>` (Rule 1 merging an existing `CLAUDE.local.md`), written with `install_mode.py instructions --from <file>` |
| Parts 8.2, 8.3, 12.1, 13.1: the `.claude/` files and the `.gitattributes` line | untracked only |
| Part 9: the docs, the `.gitattributes` union lines, the compile's `--apply` steps | untracked only |
| Part 10: `.vscode/settings.json` | untracked only |
| Part 11: the marker | untracked only: `install_mode.py marker --line "<pinned framework sha> <YYYY-MM-DD> <release tag>"` |
| Part 11 checklist items 6, 7 | untracked only: `CLAUDE.local.md` and `.claude/settings.local.json` are checked in place of `CLAUDE.md` and `.claude/settings.json` |
| Part 11 checklist items 3, 4, 5, 5b, 14 and item 5a's pre-push sentence | skipped: #179 (3, 5a), #180 (4, 5), #172 (5b, 14) |

Rule 8 closes with the capabilities the mode lacks that are no step of this prompt, which the report also names as
not yet available: the per-issue worktree's install (#178), the leak guard (#176), the update of this install
(#183), and the work session's tracker writes and merge (#172).

### D8 — Part 11: the marker, the check, the report (AC-2.4, DL-014, DL-020)

- The marker paragraph adds: in the no-commit mode the marker is written with `install_mode.py marker` (Rule 8).
- A checklist item "16. No-commit mode (Rule 8)": `git status --porcelain --untracked-files=all` prints nothing (one
  line per untracked file, whatever the clone's `status.showUntrackedFiles`, git-scm.com/docs/git-status); a path it
  lists that setup created and that has no entry is excluded with `install_mode.py exclude` and the check run again;
  a file setup created that it still lists once its entry is present is re-included by a `!` line of the target's
  `.gitignore`, which git reads before the exclude file (git-scm.com/docs/gitignore), so setup deletes that file and
  "Files preserved / merged" lists its path, as Rule 8's Rule 1 row lists a tracked path.
- The report's `## Situation` gains `- Install mode: [committed / no-commit] ([asked / recorded / not a git
  repository])` (the last for DL-011's unasked committed install) and
  `- Skipped in the no-commit mode: [each skipped step of Rule 8 and each capability it names, with its issue / none]`.

The committed install's checklist and report read as today apart from these two Situation lines.

### D9 — Docs

- `docs/forLLMConsumption.md`, `## Layout`: one bullet for `src/payload/scripts/install_mode.py` — the record
  `framework-install-mode.json` in the git common directory, its commands, Rule 8, and the end-to-end module.
- `prompts/setup-claude.txt` `### Shipped Python`: `scripts/install_mode.py` (the install-mode record's reader and
  the no-commit path's local writes, Rules 6 and 8).
- `templates/README.md` "Shipped Python" table: the same file, "Always".
- `prompts/setup-kiro.txt` and the Kiro lists: unchanged (Claude Code only).

## Testing Strategy

Three layers, each in the suite beside what it tests (`.claude/rules/testing.md`).

**Unit — `src/payload/test/test_install_mode.py`** (the payload suite has no conftest; the module follows
`test_framework_update_check.py`): the script is loaded by path inside each test after asserting the file exists,
each name read after an `assert hasattr`; every repository is real git under `tmp_path` (`git init -b main`, the
identity options of `test_framework_settings_e2e.py`); commands run as `main(argv=[...])` in-process, standard
output captured. One Hypothesis property (a dev dependency) for AC-2.2; examples everywhere else. Run:
`python scripts/run_tests.py src/payload/test/test_install_mode.py`.

**Text — `test/test_install_mode_texts.py`**, in the phrase style of `test/test_release_install_instructions.py`:
sections found by heading (`### Rule 6:`, `### Rule 7:`, `### Rule 8:`, `## PART 11 —` up to and from
`### Verification checklist`, `### Report`, `### Shipped Python`, the map's `## Layout`), whitespace folded, phrases
matched as tokens; Rule 8's table parsed row by row. Run: `python scripts/run_tests.py test/test_install_mode_texts.py`.

**End to end — `test/e2e_installer/e2e_install_mode.py` (DL-010).** `test/e2e_installer/pytest.ini` sets
`python_files = e2e_*.py`, and the `installer-e2e` job of `.github/workflows/ci.yml` runs
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=` on `ubuntu-latest` and `windows-latest`, so
the new module runs in CI on both with no workflow change (`.github/workflows/` is toolchain, `project-specific.md`);
the default collection never takes it. Self-contained, no network, no token, no session, no human step. Every child
— the script under test as a `sys.executable` child, and git — runs through `run_bounded` of
`src/payload/test/test_framework_update_check_e2e.py` (bounded, no inherited `GIT_` variable), and every git call takes
`UpdateProject.identity`'s options and an empty `core.excludesFile`, as `test/e2e_installer/e2e_installer.py`
`FixtureGit` (`EXCLUDES_SETTING`) does. The world is built under `tmp_path_factory` inside the test bodies, each test
first asserting that `src/payload/scripts/install_mode.py` exists (`e2e_installer.py` `LazyScenario`,
`assert_engine_present`):

- repository A: tracked `.gitignore` (`__pycache__/`), `pyproject.toml` and `AGENTS.md`, one commit; `info/exclude`
  seeded with one extra line; a linked worktree from `git worktree add` outside A;
- repository B: the same plus a tracked `.claude/FRAMEWORK_COMMIT`, and a linked worktree.

The sequence on A: `get` from the checkout's `src/payload/scripts/install_mode.py` in A and in its worktree; `set
--mode no-commit`; `install_mode.py`, `framework_settings.py`, `framework_update_check.py` and `suite_semaphore.py`
placed in `A/scripts/` as Parts 2.2 and 5.3 copy them in every install, and a file under a new `A/.claude/`, after
`exclude /.claude /scripts/install_mode.py /scripts/framework_settings.py /scripts/framework_update_check.py
/scripts/suite_semaphore.py`; `marker --line` with a fixed line; `instructions --from` a fixture file outside A; then
`get` from `A/scripts/install_mode.py` in A and, with the same file, in A's worktree. On B: `get` in B and in its
worktree.

## Correctness Properties

- **AC-1.1** — text: Rule 6 asks where `get` prints `not-installed`; its question block holds exactly two option
  lines, `committed (Recommended)` then `no-commit`; one sentence holds "until it is answered" and "write nothing";
  one sentence of Rule 7 holds `staging directory` and `outside` and names the target's working tree and its git
  directory, `tempfile.mkdtemp` and `gettempdir`; Rule 6's discovery states that Rule 7's pin and export come first.
- **AC-1.2** — text: one sentence of Rule 6 and one of Rule 7 each hold "one message" and name the other rule; the
  question block is at most five lines with the recommended option first.
- **AC-2.1** — E2E: after the sequence on A, `git status --porcelain --untracked-files=all` prints nothing, every
  tracked file's bytes and `git rev-parse HEAD` equal those before it. Unit: `marker` and `instructions` on a tracked
  path exit 1 and leave it unchanged.
- **AC-2.2** — property (Hypothesis): for any prior exclude content (lines of printable text, each ended by a line
  feed or by a carriage return and a line feed, the last with or without its ending) and any valid entries, repeats
  included, the file afterwards equals the prior bytes, then — only where some entry is not already a whole line of
  them (D3) — one line feed where they are non-empty and end without one, then each such entry once, in first-given
  order, each ending in a line feed; a second identical call leaves the file byte-identical. Unit: each refused entry,
  alone and after valid entries in one call, exits 1 and leaves the exclude file byte-identical. With `add_excludes`
  patched to raise `LocalWriteError`, `write_marker` and `write_local_instructions` raise it and leave
  `.claude/FRAMEWORK_COMMIT` and `CLAUDE.local.md` absent. E2E: the seeded line survives, and
  `git check-ignore -v -z --stdin`, given one NUL-terminated path per call (git refuses `-z` without `--stdin`), for
  each path the sequence wrote (the `.claude/` file, the four scripts, the marker, `CLAUDE.local.md`), prints a first
  NUL-separated field that, joined to the repository root, is the same file as the clone's exclude file
  (`Path.samefile`; git-scm.com/docs/git-check-ignore, `<source>`).
- **AC-2.3** — text: every row of Rule 8's table has a branch cell that starts with exactly one of "untracked only",
  "shipped command:" or "skipped: #"; each skipped row names an issue of #172, #176, #178, #179, #180, #183; the table
  holds a row for each diverging step D7 lists; Rule 8's sentence defining **untracked only** holds `does not track`,
  `install_mode.py exclude` and `before`; Rule 8 names `build/` and `/lib/` in a sentence that holds `left out`.
- **AC-2.4** — text: the Situation holds "Install mode" and "Skipped in the no-commit mode"; checklist item 16 holds
  `git status --porcelain --untracked-files=all`, "prints nothing" and `install_mode.py exclude`; item 16 holds
  `.gitignore`, `re-included`, `deletes` and "Files preserved / merged".
- **AC-3.1** — E2E: `CLAUDE.local.md` ends with the fixture file's text and `CLAUDE.md` is absent before and after.
  Unit: an existing tracked `CLAUDE.md` is byte-identical afterwards. Text: Rule 8's Part 8.1 row names
  `CLAUDE.local.md`, `instructions --from` and `merging an existing`.
- **AC-3.2** — E2E: one line of `CLAUDE.local.md` is exactly `@AGENTS.md`. Unit: no import line without a root
  `AGENTS.md`; a FILE that already holds the line does not get a second.
- **AC-4.1** — E2E: `.claude/FRAMEWORK_COMMIT` holds the fixed line, `git ls-files` does not list it and AC-2.2's
  `git check-ignore -v -z` source check holds for it. Unit: each malformed line — the sha, the date and the tag each
  with one trailing character, two spaces between fields, a fourth field — exits 1 and leaves the marker absent and
  the exclude file byte-identical. Text: Rule 8's Part 11 row names `install_mode.py marker`.
- **AC-5.1** — unit: `set` writes the D2 object and `get` returns it. Text: Rule 6 names `set --mode` before any other
  write. E2E: `get` prints `no-commit` after `set`.
- **AC-5.2** — text: Rule 6's install-state line names `install_mode.py get`, its branch asks nothing where a mode is
  printed, and the phrase "partial prior setup" is gone.
- **AC-5.3** — E2E: A prints `not-installed` in the checkout and the worktree before `set` and `no-commit` in both
  after it; B prints `committed` in both. Unit: a record wins over the marker; a record with an extra member reads its
  `mode`; a malformed record and a directory outside git exit 1.
- **UB-1** — regression: `test/test_release_install_instructions.py` and `test/test_framework_update_check_texts.py`
  pass unchanged; `test/test_framework_install_layout.py` passes with `D6_SHARED` holding the `install_mode.py` row
  and no other new row. Text: Part 5.3 names `src/payload/scripts/install_mode.py` and `scripts/install_mode.py` in
  the sentence that copies `framework_settings.py`; Part 8.1 still holds "Create or merge a root `CLAUDE.md`" and
  Part 12.2 "Replace the `hooks` block of `.claude/settings.json`"; Rule 8's first sentence holds `no-commit mode`.
- **UB-2** — text: Rule 7's skip sentence (`config/framework.json`, "already sets `update.mode`") stays, pinned by
  `test_the_setup_prompts_ask_the_mode_once`; unit: `get` prints `committed` with a marker and no record.

## Security Considerations

No credential, token, network call or IAM grant. Git runs with a fixed argv, no shell, the environment of
`framework_settings.isolated_git_env` and a timeout (bandit `nosec B603` with the reason, as `framework_update_check`).
`exclude` refuses `!` entries, so the script never makes an ignored path visible; a `!` line of the target's
`.gitignore` outranks an exclude entry for the same file (not one for a parent directory, git-scm.com/docs/gitignore),
and Part 11 item 16 deletes a created file such a line re-includes (D8). The credential stubs of a no-commit install
lie under the `/credentials` entry, or Part 3's `credentials/*` where the target already has the directory. A framework
file can still reach a commit by `git add -f`; the guard is #176 and the report names it. `instructions` reads only
the file it is given and writes only `CLAUDE.local.md`.

## Operability

Not applicable — no deployment: a prompt text and a project script, released with the framework and reverted by a
commit. The script logs only errors, on standard error.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | Rule 6 question, D6 | `test_install_mode_texts.py` |
| AC-1.2 | Rules 6, 7, D6 | `test_install_mode_texts.py` |
| AC-2.1 | Rule 8, `marker`, `instructions` | `e2e_install_mode.py`; `test_install_mode.py` |
| AC-2.2 | `exclude`, D4 | `test_install_mode.py` (property); `e2e_install_mode.py` |
| AC-2.3 | Rule 8 table, D7 | `test_install_mode_texts.py` |
| AC-2.4 | Part 11, D8 | `test_install_mode_texts.py` |
| AC-3.1 | `instructions`, Rule 8 Part 8.1 row | `e2e_install_mode.py`; `test_install_mode.py`; texts |
| AC-3.2 | `instructions` | `e2e_install_mode.py`; `test_install_mode.py` |
| AC-4.1 | `marker`, Part 11 | `e2e_install_mode.py`; `test_install_mode.py`; texts |
| AC-5.1 | `set`, Rule 6 | `test_install_mode.py`; texts; `e2e_install_mode.py` |
| AC-5.2 | `get`, Rule 6 | `test_install_mode_texts.py` |
| AC-5.3 | `get`, D2 | `e2e_install_mode.py`; `test_install_mode.py` |
| UB-1 | Parts unchanged but Part 5.3's copy; the layout row | existing text tests; `test_framework_install_layout.py`; texts |
| UB-2 | `get`, Rule 7 | `test_framework_update_check_texts.py`; `test_install_mode.py` |

## Residuals

- A framework path the target already tracks (its own `.mcp.json`, `.vscode/settings.json`, a doc) gets no framework
  content in the no-commit mode (Rule 8's Rule 1 row); no sibling issue merges into a tracked file. Findings-ledger row.
- Devops C3: at the first promotion, `scripts/toolchain_manifest.py` maps `src/payload/test/test_install_mode.py` into
  `test/` and no `config/toolchain.json` entry names it; the manifest is toolchain, so the entry belongs to that
  promotion's `framework-update-*` branch.
