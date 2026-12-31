# Test architect: issue #179, design iteration 03 (1217470, delta from 23b0a64)

Verdict: NOT-TEST-READY (0 A, 1 B). COVERED 44, GAP 2.

## Iteration-02 items

- **B1 resolved.** AC-2.5 runs the name-found rows again with the `PureWindowsPath` `C:\t\.git\hooks\pre-commit` and
  `first_line` patched, expecting `C:/t/.git/hooks/pre-commit`; C2 step 4 makes `first_line` a call-time seam. On
  Linux a `PureWindowsPath`'s `str` keeps the `\`, so a `[found, str(hook), ...]` list now fails.
- **B2 resolved.** The `python <script file name>` status key and the three AC-4.2 rows: a hook that judges one status
  passes the both-red row and fails one single-red row; a fail-fast hook fails "`calls.log` holds both calls" in the
  `run_checks.py`-red row. Today `set_statuses` refuses that key (`refuse_unknown_programs`), so the rows are red.
- **C1 resolved.** AC-1.4 asserts `is still` and `outranks the local <dir>`. AC-5.3 asserting `is still`, the value
  and `worktree` is enough: `session_start` prints `error.message` (`_session_failure(reason=error.message, ...)`),
  which is `MESSAGE_STILL` with no `MESSAGE_OUTRANKS`, and the `WorktreeValueError` line holds no `is still`. A seam
  that also answered the first read gives the up-front refusal and fails the row.
- **C2 resolved for AC-1.9**: `test_a_failed_mirror_copy_writes_no_chain_record` depends on the order. C4 step 4 copies
  with `shutil.copyfile` over `mirror_names` without `hooks`, so the directory at `framework-hooks/commit-msg` fails the
  copy before step 5 writes the record. **AC-5.6 stays C** (see C1 below). The text has not changed since iteration 02,
  so it does not gate.

## New findings

### B1 — No row tells an empty recorded value from a null one
Severity: B
Location: design.md § Correctness Properties, AC-2.4 and AC-1.2; requirements.md § Glossary, "Chained directory"
(DL-017)
Defect: AC-2.4's empty-value row puts stubs only at the work tree's top, and no setup row replaces an empty value. So a
`chained_directory` that tests `if not value` (giving `<common>/hooks` for `""`) or a `write_chain` that folds `""` to
null passes every row, the agreement row included, since both copies would agree.
Material-because: The glossary says "an empty value names no chained directory, so nothing is chained", and AC-1.2
says "the record SHALL hold that value's scope and value". This is wrong-behaviour: the framework would run
`.git/hooks/<name>`, which git, looking for `/<name>` (security C1 of iteration 02), would not run. An empty value
reaches `before` as `""`: `git -c core.hooksPath= config --type=path --show-scope --get-all core.hooksPath` (git
2.53.0.windows.1) lists `command` with an empty value, and `setup_hooks.py` `listing` keeps it.
Proposed-edit: AC-2.4: replace "and an empty recorded value, with stubs at the work tree's top." with "and an empty
recorded value, with stubs at the work tree's top and in `<common>/hooks`." AC-1.2: after "With no value set, it holds
null for both." add "With an empty global value, and a `commit-msg` at the work tree's top and in `<common>/hooks`,
the command line exits 0, the record holds `global` and the empty string, and the framework hook directory holds no
`commit-msg`."

C1: AC-5.6's "before it writes the chain record" still has no row whose outcome depends on the order. AC-1.9's pattern
does not carry over. C5 step 3 copies with `shutil.copy`, and "If dst specifies a directory, the file will be copied
into dst using the base filename from src" (docs.python.org, `shutil.copy`), so a directory at the mirror name makes no
copy fail. Where `os.name != "nt"`, this row would make the order observable: after setup, a local `.husky/_` holding
`commit-msg`, and `framework-hooks/commit-msg` a symlink into a missing directory. The repair would exit 1 naming the
path, with the record's bytes and the config bytes unchanged. Otherwise, cut the clause.

New rows red on today's code: the parser refuses `--hook-source` (the AC-1.2 example, AC-1.8, AC-1.9's failed copy),
and `chained_argv`, `chained_directory` and the status key do not exist (AC-2.5, the agreement row, AC-4.2). The hook
program never reads the install-mode record, so AC-2.4's empty-value push records no full-checks call. The new
agreement oracles are defined: AC-4.4's words equal `ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist` of
Rule 8's Part 4 row (`prompts/setup-claude.txt`), and AC-1.8 and AC-5.5 compare the exact DL-016 line.

## Coverage (rows that changed; every other row as in iteration 02)

| ID | Test | Status |
|---|---|---|
| AC-1.2 | records_whatever_value_it_replaces (property); a_failed_record_write_leaves_the_value | GAP (B1) |
| AC-1.4 | reports_a_value_read_back_that_does_not_resolve: `is still`, `outranks the local <dir>` | COVERED |
| AC-1.8 | refuses_a_worktree_value_before_any_write: the exact DL-016 line | COVERED |
| AC-1.9 | mirrors_the_chained_hook_names; a_failed_mirror_copy_writes_no_chain_record; e2e setup row | COVERED |
| AC-2.1 | the_chained_directory_follows_the_chain_record; both_chained_directory_rules_agree; e2e | COVERED |
| AC-2.4 | a_missing_or_ignored_chained_hook_chains_nothing, the empty-value row | GAP (B1) |
| AC-2.5 | first_line_...; the `PureWindowsPath` rows; path_lookup_...; interpreter_not_on_path_... | COVERED |
| AC-4.2 | red_full_checks_refuse_the_push_as_a_local_run: three rows by script status key | COVERED |
| AC-4.4 | a_missing_venv_python_or_check_script_fails_the_push: the Part 4 words | COVERED |
| AC-5.3 | missing_framework_hooks; write_git_refuses; read_back (`is still`); failed_record_write | COVERED |
| AC-5.5 | session_start_refuses_a_worktree_value_before_any_write: `SESSION_FAILED`, AC-1.8's line | COVERED |
| AC-5.6 | session_start_adds_missing_mirror_copies | COVERED (C1) |

COVERED 44, GAP 2.

NOT-TEST-READY (0 A, 1 B)
