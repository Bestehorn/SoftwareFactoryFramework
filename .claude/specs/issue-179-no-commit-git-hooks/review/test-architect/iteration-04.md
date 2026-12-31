# Test architect: issue #179, design iteration 04 (d834db9, delta from 167b511)

Verdict: TEST-READY (0 A, 0 B). COVERED 46, GAP 0.

## Iteration-03 items

- **B1 resolved.** Both parts of the proposed edit are in the text.
  - AC-2.4's empty-value row now puts stubs at the work tree's top and in `<common>/hooks`, and asserts that no stub
    log is written. A `chained_directory` that tests `if not value` gives `<common>/hooks` and runs that stub. A rule
    that joins `""` to the top runs the stub at the top. Either one fails the row.
  - AC-1.2's new example has an empty global value, with a `commit-msg` at the top and in `<common>/hooks`. It
    expects exit 0, a record holding `global` and the empty string ("not null"), and no `commit-msg` in the framework
    hook directory. A `write_chain` that folds `""` to null fails "the empty string". A `setup_hooks.chained_directory`
    that sends `""` to `<common>/hooks` or to the top makes `mirror_names` find a `commit-msg`, which fails "holds no
    `commit-msg`".
  - With these two rows, `test_both_chained_directory_rules_agree` no longer passes on two copies that agree on a
    wrong answer: the AC-2.4 row pins the template's copy and the AC-1.2 example pins `setup_hooks`'.
  - Both rows are red on today's code. The parser refuses `--hook-source`, so the AC-1.2 example does not exit 0.
    The hook program does not read the install-mode record, so the AC-2.4 push records no full-checks call.
- **C1 (AC-5.6 order) resolved by removal (DL-018).** AC-5.6 now asks for three things: the copy under each name the
  framework hook directory lacks, its mode kept, and the one line naming the added names.
  `test_session_start_adds_missing_mirror_copies` checks all three:
  - the copy holds the framework `pre-commit`'s bytes;
  - its mode where `os.name != "nt"`: a `shutil.copyfile` gives a new file's default mode, not the execute bits AC-1.1
    put on the source, and fails the row;
  - the line names `commit-msg`.

  "That the framework hook directory does not hold" is checked twice: the row's second run prints nothing, and so does
  AC-5.1's row after setup over a chained `commit-msg`. Today's `--session-start` adds no mirror copy, so the row is
  red. The order that C5 keeps now gates nothing, and no row asserts it.
- **`git_hook_stubs.py` admits the status key as now written.** `TOOL_PROGRAMS` is
  `(PROGRAM_PRE_COMMIT, PROGRAM_PYTHON)` (`test/git_hook_stubs.py`). A `python <script file name>` key passes when its
  first word is checked, so AC-4.2's three rows can be set.

## New findings

C1: The glossary's "Chained directory" now joins a relative value to `$GIT_DIR` for the hooks of a received push. That
base is pinned only by C2 step 1's `top=Path.cwd()`. Every row that runs a hook starts it with the work tree's top as
its working directory: AC-2.1's main-checkout and linked-worktree rows, and AC-2.2's `World.run_fed`. So a hook that
joined the value to a top it found some other way would pass every row. The behaviour predates this delta; only the
requirement's words are new. That makes this a C, not a B. One cheap row would pin it: in
`test_the_chained_directory_follows_the_chain_record`, start the `commit-msg` mirror copy directly with `<common>` as
its working directory, as git starts a received push's hooks, under a record holding the relative value `.husky/_`.
Expect the stub at `<common>/.husky/_/commit-msg` to log, and the one at `<top>/.husky/_/commit-msg` not to log.

Nothing else in the delta changes an oracle. C2 step 1 is only rewrapped, apart from the D1 sentence. The
`mirror_names` note, the Residuals line and the rollback's forward-slash comparison add no criterion. The Residuals
line is the received-push mirror names judged from the top. The Deviation 7 list and the `test_bypass_spellings.py`
wrap are doc-only.

## Coverage (rows that changed since iteration 03; every other row as in iterations 02 and 03)

| ID | Test | Status |
|---|---|---|
| AC-1.2 | records_whatever_value_it_replaces (property, plus the empty-global example: `global`, `""`, no `commit-msg`); a_failed_record_write_leaves_the_value | COVERED |
| AC-2.4 | a_missing_or_ignored_chained_hook_chains_nothing; empty-value row with stubs at the top and in `<common>/hooks` | COVERED |
| AC-5.6 | session_start_adds_missing_mirror_copies: bytes, mode where `os.name != "nt"`, line names `commit-msg`, second run silent | COVERED |

COVERED 46, GAP 0 (46 criteria: AC-1.1 to AC-7.5 and UB-1 to UB-8).

TEST-READY (0 A, 0 B)
