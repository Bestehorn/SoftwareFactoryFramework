# Change: hide the Claude no-commit install's files under Git Bash on Windows (issue #231)

Tier S. The remedy is DL-001.

## User Prompts

- "/auto-work"

## Ask

Git Bash, Claude Code's shell on Windows, rewrites an argument that starts with `/` before a native program reads it
(msys2.org/docs/filesystem-paths/):
`install_mode.py exclude /venv` appends `C:/Program Files/Git/venv`, which hides nothing. `exclude` gains a file
channel for its entries and refuses a rewritten entry; both setup prompts' Rule 8 send every `exclude` through it.

## Acceptance criteria

- AC-1: WHEN a Claude Code no-commit install runs from Git Bash on Windows, every line `install_mode.py exclude`
  appends SHALL be the entry Rule 8 gives (through AC-1.1 to AC-1.3).
- AC-1.1: WHEN `exclude` is given `--entries-file FILE` (as given: relative to the working directory, or absolute), it SHALL take FILE's
  whole lines, in order, as `whole_lines` reads the exclude file, a leading UTF-8 byte-order mark dropped as the
  wrappers' file options drop it (`clients/common/docs/wrapper-text.md` § 1), each decoded as UTF-8 with
  `surrogateescape`, judge each exactly as a positional `ENTRY`, and append and print exactly what the positional form
  does for the same entries.
- AC-1.2: IF `exclude` is given both positional entries and `--entries-file`, or neither, THEN it SHALL exit 2 (usage
  error); IF FILE cannot be read or holds no line, THEN it SHALL exit 1 naming FILE. Nothing is written either way.
- AC-1.3: `prompts/setup-claude.txt` § "Rule 8: The no-commit mode" SHALL state, in the sentence that introduces its
  entry list, one rule: every `install_mode.py exclude` setup runs (that list, the "Parts 3, 12.4, 13.1: `.gitignore`
  lines" row, Part 11 item 16) takes its entries from a file under `<staging>`, one entry per line, with
  `--entries-file`, never as arguments, because Git Bash rewrites an argument that starts with `/` into a Windows path
  (msys2.org/docs/filesystem-paths/), the rule `clients/common/docs/wrapper-text.md` § 4 gives the wrappers' file
  options; `exclude` refuses such an entry and writes nothing, and setup stops before that Part writes. Part 11 item
  16's remedy SHALL name the same form.
- AC-2: WHEN that install finishes, `git status --porcelain --untracked-files=all` SHALL list no file setup created,
  and Part 11 item 16 SHALL delete no file setup installed.
- AC-3: IF an entry reaches `exclude` converted to a Windows path (a drive path: it starts with an ASCII letter, `:` and `/`), THEN
  `exclude` SHALL write no line and exit 1, naming the entry and saying a drive path is what Git Bash makes of an
  argument that starts with `/` and that the entries go in `--entries-file`. `_entry_problem` judges it and `_refuse_entries` judges every entry
  before any write, on either channel; Rule 8 states that setup stops.
- AC-4 (work item "align the Kiro prompt's Rule 8 text from #194"): `prompts/setup-kiro.txt` § Rule 8 SHALL state
  the same rule (its list, the "PART 3: `.gitignore` lines" row, PART 13 item 14; Kiro's default terminal can be Git
  Bash, `clients/common/docs/wrapper-text.md` § 4) in place of the paragraph "On Windows, every `install_mode.py
  exclude` runs from PowerShell or Command Prompt, never from Git Bash."; "Step A's remedy" SHALL name `python
  scripts/install_mode.py exclude --entries-file <file>`, the file under `tmp/` (excluded as `/tmp`), in place of
  `exclude /<path>` "on Windows from PowerShell or Command Prompt".
- UB-1: WHILE the shell converts no argument (Linux, macOS, PowerShell, Command Prompt), positional `exclude
  ENTRY...` SHALL CONTINUE TO write the lines it writes today, for every entry but a drive path (AC-3).
- UB-2: `exclude` SHALL CONTINUE TO accept the unanchored lines Rule 8 keeps (`__pycache__/`, `*.py[cod]`, `venv/`),
  on both channels.

## Unchanged behaviour

- `marker`, `instructions` and every other in-process caller of `add_excludes` (no shell between); `hidden_paths`;
  the exclude file's format; every other `exclude` refusal.
- `prompts/setup-kiro.txt` Rule 8's "Every path is excluded" sentence and list, and PART 13 item 14 (`ITEM_14_TEXT`).
- `clients/claude/commands/close-session.md`, `clients/claude/rules/keep-git-clean.md` keep `exclude <entry>`.

## Files

- `src/payload/scripts/install_mode.py`: `_parser` (`exclude`: `ENTRY` optional, `--entries-file FILE`),
  `_command_exclude`, the reader of FILE, `_entry_problem`; the docstring's USAGE and REFUSALS for `exclude`; its help.
- `src/payload/test/test_install_mode.py`.
- `prompts/setup-claude.txt` (§ Rule 8, Part 11 item 16); `prompts/setup-kiro.txt` (§ Rule 8, "Step A's remedy").
- `test/test_companion_texts.py` `RULE_8_TEXT`; `test/test_install_mode_texts.py` `ITEM_16_PHRASES`;
  `test/test_kiro_no_commit_texts.py` `RULE_8_TEXT`, `STEP_A_REMEDY_SENTENCES`.
- `test/e2e_installer/e2e_install_mode.py`; `test/e2e_installer/e2e_kiro_no_commit.py` `REMEDY_COMMAND`.

## Tests (one wave: TEST, then IMPL)

Unit, `src/payload/test/test_install_mode.py`:
- AC-1.1, property over `exclude_cases()` (hypothesis): `--entries-file` of the case's entries, one
  per line, gives the positional call's `Outcome` and exclude bytes. `is_drawable_entry` rejects a drive path.
- AC-1.1, examples: a FILE of CRLF lines, one whose last line has no line feed, one that starts with a byte-order
  mark (its first entry appended without it), and one holding the bytes `/caf\xe9`: exit 1, nothing written, the log
  naming it not valid Unicode text.
- AC-3: `C:/Program Files/Git/venv` joins `REFUSED_ENTRIES` (`test_a_refused_entry_writes_no_entry`, alone and after
  valid entries), and the same through `--entries-file`: exit 1, nothing printed, the exclude file byte-identical,
  the log naming the entry and `--entries-file`.
- AC-1.2: a missing FILE and an empty FILE exit 1 naming FILE; both channels, and neither, exit 2, the error line naming `ENTRY` and
  `--entries-file` (today's names one); nothing written.
- UB-2: `__pycache__/`, `*.py[cod]`, `venv/` appended through each channel.

Text pins, full text in the `ReviewedText` style of #194, so a negation cannot pass:
- AC-1.3: `RULE_8_TEXT` of `test/test_companion_texts.py` (`test_rule_8_keeps_its_text`) is the new Rule 8;
  `ITEM_16_PHRASES` gains `--entries-file`, affirmed.
- AC-4: `RULE_8_TEXT` of `test/test_kiro_no_commit_texts.py` (`test_rules_7_8_and_item_14_keep_their_reviewed_text`)
  holds the new rule and Step A's remedy; `STEP_A_REMEDY_SENTENCES` names `--entries-file` in place of `exclude /<path>`.

E2E: required. `test/e2e_installer/e2e_install_mode.py`, run by CI's `installer-e2e` job on `windows-latest` and
`ubuntu-latest` (`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`):
- AC-1, AC-2: step 3's `exclude` runs as Rule 8 says, `--entries-file` of `EXCLUDE_ENTRIES`, through bash, as `bash -c
  'exec "$0" "$@"' <python> <script> exclude --entries-file <file>`: on Windows Git for Windows' `bin/bash.exe`,
  three directories above `git --exec-path`, never `shutil.which("bash")` (it can name WSL's launcher); elsewhere `bash`. The rows
  `test_every_written_path_is_excluded_by_the_clone_exclude_file` and
  `test_the_no_commit_steps_leave_the_tracked_files_and_the_status_as_they_were` then prove AC-1 and AC-2.
- AC-3, UB-1: a new row runs positional `exclude /venv` through the same bash in B, its environment without `MSYS2_ARG_CONV_EXCL` and
  `MSYS_NO_PATHCONV`: on Windows exit 1, standard error
  naming a drive path, B's exclude file byte-identical; elsewhere `excluded /venv` and `/venv` appended. The oracle is
  fixed per platform; no skip, no xfail.
- AC-4: `e2e_kiro_no_commit.py` `REMEDY_COMMAND` names the file form.

## Residuals

- The two texts § Unchanged behaviour names keep `exclude <entry>`;
  under Git Bash an anchored entry there now gets AC-3's refusal naming `--entries-file`, not a wrong line. Moving
  them to the file form is out of scope (`issue-filing-discipline.md`).
