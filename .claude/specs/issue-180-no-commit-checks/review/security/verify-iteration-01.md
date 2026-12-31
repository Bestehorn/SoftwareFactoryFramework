# Security review — implementation verify, iteration 01 — issue #180

Scope: `git diff origin/main...4b2e174 -- src prompts test`, read at the commit. Touched: `install_mode.hidden_paths`,
`run_checks.py` (`install_state`, `target_configuration`, `NoCommitCommands`, `copy_baseline`, `run_commands`) and
`run_tests.py` (`install_state`, `build_command`).

## Checked, no demonstrable risk

- **Path traversal out of the root.** I ran a probe of the commit's `install_mode.hidden_paths` on a temporary clone
  under the main checkout's `tmp/`, removed afterwards. Its exclude file held `/..`, `/../outside`, `/a/../..`,
  `/scripts/../..`, `//etc`, `/C:/Windows` and `/C:Windows`. It also held the absolute path of a directory outside the
  root, `/jlink` (a junction to that directory) and `/jlink/secret.py`. Each was dropped. `_is_under` rejects any
  `Path.anchor` and any resolved path not strictly below the resolved root. The kept tuple was `('-x',
  'scripts/-r.py', 'scripts/../src', './scripts', 'scripts/fw', 'scripts/a.py')`.
- **Option and argument injection.** Every command is still an argv list passed to
  `subprocess.call(args=list(argv))`, with no shell.
  - The kept entry `-x` reaches only pytest, as the single token `--ignore=-x`. `hidden_under` keeps only paths whose
    first part is a name of `LINT_PATHS` or `BANDIT_PATHS`.
  - `scripts/-r.py` reaches the framework halves as `scripts/-r.py`. `python_files` returns paths prefixed by their
    hidden path, so no framework file starts with `-`.
  - Each value is a whole `--extend-exclude=`, `--exclude=^…/?$` (built with `re.escape`) or `--ignore=` token, or an
    element of bandit's one `-x` argument.
  - Notes are `print(<repr>)` of templates filled from constants only.
  - A `.bandit` `exclude` that starts with `-` makes bandit's argparse fail. That fails the check rather than
    passing it.
- **The baseline copy.** I put a junction to an outside directory where `reports/secrets.baseline` goes, then called
  the commit's `copy_baseline`. The junction was replaced by a regular file, and the outside directory was unchanged
  (`['keep.txt', 'secret.py']`, `keep.txt` still `outside-original`).
  - `unlink` runs before `copyfile`, so the copy is never written through a link.
  - A failed copy is `--- ERROR` plus exit 127, so the check fails; nothing passes silently.
  - The copy holds only the tracked baseline's hashes, under the framework root's `reports/`. The commit's
    `test_every_no_commit_report_lies_under_reports` asserts that every report path is under `reports/`.
- **Exit 3 mapped to 0.** `run_commands` maps 3 to 0 only when a baseline is set. Probe:
  `run_commands(..., baseline=copy)` on an `exit(3)` command gave `0`; with `baseline=None` it gave `3` (UB-2).
  - In the venv's detect-secrets, `pre_commit_hook.main` returns 3 in one place only. That return comes after
    `if new_secrets: … return 1` and the `should_update_baseline` rewrite of `args.baseline_filename`, which is the copy.
  - Argparse and baseline-parse failures exit 2 or 1, so they still fail the check.
- **Secret-scan list.** `scanned_files` drops every tracked file whose basename is `.secrets.baseline`. This matches
  the committed install: `detect_secrets/filters/common.py` `is_baseline_file` compares `os.path.basename(filename)`
  with the `--baseline` value, and `settings.py` `configure_settings_from_baseline` sets it to `.secrets.baseline`.
  - With the copy's absolute path as that value, the filter drops nothing, so no extra file is skipped.
  - The framework-file carve-out is the recorded residual from security iteration 04.
  - The hook's `raise_exception_if_baseline_file_is_unstaged` compares the copy's path with `git diff --name-only`.
    The copy is untracked, so the scan is never refused for it. The guard it bypasses is a staging guard, not a
    secret gate.
- **Committed install unchanged (UB-1).** With `install=None`, `inventory` returns the rows it returns today, and
  `runnable(no_commit=False)` keeps today's reason text. `emit_summary` keeps `SKIPPED_SENTENCE`, and
  `run_commands(baseline=None)` keeps `code = code or command_code`. An `install_mode` import that fails refuses the
  run (exit 2 in run_checks, exit 1 in run_tests), so it fails closed. The test run below includes
  `test_committed_states_list_todays_commands`, `test_committed_command_is_todays` and
  `test_committed_states_print_todays_command`.
- **bandit `nosec`.** The diff adds no `# nosec`. The four matches in `src` and `test` are unchanged context lines.
  The E2E fixture's planted credential is a fixture-only value, and its hash is computed with
  `hashlib.sha1(usedforsecurity=False)`.
- **Framework profile isolation.** The ruff framework halves pass `--isolated`. bandit-framework passes neither
  `-c`, `--ini` nor `-r`, and its targets are files, so bandit walks no directory looking for a `.bandit` file. No
  target configuration reaches a framework half.
- **Dependencies.** Rule 8's Part 4 row installs the same tool names the committed install's `[dev]` extras name,
  unpinned in both. No new module is imported into shipped code (`configparser` and `re` are standard library).
- **Tests.** I ran `python scripts/run_tests.py --workers 1` on `src/payload/test/test_run_checks.py`,
  `src/payload/test/test_run_tests.py`, `src/payload/test/test_install_mode.py` and
  `test/test_check_profile_agreement.py` in the worktree, with HEAD at `4b2e174` and `src/` unmodified:
  `221 passed in 68.07s`.

## Findings

### D1 — The "Hidden paths" residual overstates what D2 keeps
Severity: D
Location: requirements.md § Residuals "Hidden paths"
Defect: "D2 keeps `..`, symbolic links" no longer matches the implementation.
- `hidden_paths` drops an entry that climbs out of the root or resolves outside it: `/..`, `/a/../..`, and a
  top-level link to an outside directory (probe above).
- What it still keeps is a `..` that stays inside the root (`scripts/../src`), and a link below a kept directory.
  `framework_files` follows that link: the probe's junction `scripts/fw/jin` gave the framework file
  `scripts/fw/jin/secret.py`, read by ruff and bandit, and only by them.
Proposed-edit: replace "D2 keeps `..`, symbolic links," with "D2 keeps a `..` that stays inside the root and a link
below a hidden directory, which F(P) follows (read only, by ruff and bandit);".

CLEAN

Verdict: READY (A+B = 0)
