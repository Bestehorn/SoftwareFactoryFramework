# Change: refuse a push that carries a framework path in the no-commit mode

Tier: S. Kind: FEATURE. E2E: the Tests section's scenario in `test/e2e_installer/e2e_no_commit_git_hooks.py`, run
by CI's `installer-e2e` job on Ubuntu and Windows.

## User Prompts

> Split 166 into child issues using the issue intake agent

Operator, 2026-12-27: it filed #176 as child N5 of #166.

> /auto-work

Operator, this run.

## Ask

The exclude file hides the framework's files in the no-commit mode, but `git add -f` still sends one upstream. The
no-commit `pre-push` hook refuses a push whose new commits add or change a framework path, and the no-commit setup
sets `push.default nothing` (#166 AC-4). Decisions: DL-001 to DL-008.

## Terms

- *Framework path*: the rest of a whole line of `<git common dir>/info/exclude` by `install_mode._named_path`'s
  grammar: UTF-8, starting with `/`, none of `*`, `?`, `[`, `\`; the leading `/` and one trailing `/` dropped; not
  empty. It need not exist in the work tree (DL-002).
- *Pushed line*: a line git writes to the hook. Its last three space-separated fields are the local oid, the remote
  ref and the remote oid; the local ref is the text before them. An oid is 40 or 64 lowercase hex digits; *zero* is
  all `0`s.
- *Held*: a path a remote-tracking ref of the clone has in its tree, or the remote oid does where the clone has it as
  a commit.
- *New commit* of a pushed line: one its local oid reaches and neither the remote-tracking refs nor the remote oid
  (where the clone has it as a commit) reach (DL-003).
- *Changed paths* of a commit: those it adds or changes, not deletes, renames not followed; a root commit against the
  empty tree; a merge, the paths that differ from every parent (DL-004).
- A changed path *carries* a framework path when it equals it or lies below it, compared without case where
  `core.ignorecase` is true (unset is false), and is not held (DL-004, DL-008).

## Acceptance criteria

- AC-1: WHILE the no-commit mode is installed, IF a new commit of a pushed line has a changed path that carries a
  framework path, THEN the `pre-push` hook SHALL exit 1 before the chained hook or the full checks start, naming on
  standard error every such path with its commit and local ref, and how to take the path out of the commits.
- AC-2: WHILE the no-commit mode is installed, WHEN no new commit carries a framework path, a held path included, the
  hook SHALL go on to the chained `pre-push` hook and the full checks as #179 runs them, the chained hook getting the
  bytes git wrote.
- AC-3: WHEN `setup_hooks.py --hook-source DIR` completes in a no-commit install, the local configuration SHALL hold
  `push.default` = `nothing`, read back, and the command SHALL print a line saying so after its `core.hooksPath` line.
  A `git push` with no refspec, where no `remote.<name>.push` or worktree-scope `push.default` applies, SHALL then
  fail. IF the write fails or reads back another value, THEN the command SHALL exit 1 naming it.
- AC-4: WHEN a pushed line's local oid is zero (a deleted ref), the guard SHALL judge nothing of it; WHEN its remote
  oid is zero (a new ref), its new commits SHALL be judged as AC-1 and AC-2 say; neither SHALL be an error.
- AC-5: IF the exclude file is missing, unreadable or names no framework path, IF a pushed line does not match its
  grammar, or IF a git query of the guard fails (an absent object or path is an answer, not a failure), THEN the hook
  SHALL exit 1 before the chained hook starts, naming the file, the line or the query and why.

## Unchanged behaviour

- UB-1: In the committed install the `pre-push` hook SHALL CONTINUE TO run no path check and read no exclude file;
  `setup_hooks.py`, and `--session-start` in either mode, SHALL CONTINUE TO leave `push.default` as it is.
- UB-2: `gate_tdd.py` SHALL CONTINUE TO refuse `git push --no-verify` and the `core.hooksPath` overrides.
- UB-3: The no-commit `pre-commit` hook and the mirror copies SHALL CONTINUE TO run the chained hook only (#179).
- UB-4: The installed toolchain copy SHALL CONTINUE TO change only by release and promotion.

## Files

- `templates/githooks/pre-commit` and `pre-push`, one program: the guard in `PrePushHook.no_commit`, and a copy of
  `install_mode`'s exclude grammar, held to the answers of `whole_lines` and `_named_path` by a test.
- `src/payload/scripts/setup_hooks.py`: the `push.default` write, read-back and line (`_enable_no_commit`,
  `command_lines`, the docstring).
- `prompts/setup-claude.txt` Rule 8: the Part 2.3 row names the setting and the guard, the Part 11 item 3 row checks
  `push.default`, the missing-capabilities sentence drops #176; `RULE_8_TEXT` in `test/test_companion_texts.py`
  follows it. `docs/forLLMConsumption.md`: the hooks entry. The test files: the Tasks.

## Tests

Scratch repositories, a local bare remote. Hook rows run the real program through git; AC-5's malformed line and
missing oid start it directly (`World.run_fed`). Mixed-case commits use `git update-index --cacheinfo`.

- AC-1: a force-added excluded file; a file below an excluded directory; a mixed-case path, `core.ignorecase` true; a
  framework path added before the tip and deleted at it; a push after the remote oid moved; two refs, both named. Each
  asserts exit 1, the path, commit, ref and remedy line, the remote ref unmoved, no chained hook or full checks.
- AC-2: no framework path; a clean merge of an upstream branch; a held path under `/.claude`; a mixed-case path,
  `core.ignorecase` false; an excluded line with a glob, a `!` or no anchor. Each asserts the chained hook got the
  bytes and the full checks ran.
- AC-3: `git config --local --get push.default` prints `nothing`; the printed line; `git push` with no refspec fails;
  a failing write and a wrong read-back exit 1. The four #179 rows asserting one printed line (review iteration-01
  B1 names them) expect the set line, then the `push.default` line.
- AC-4: a delete-only push passes; a new branch with and without a framework path; both oid lengths.
- AC-5: a missing, an unreadable and an entry-less exclude file; a malformed line; a local oid the clone lacks. Each
  asserts exit 1, the reason and no chained hook. The pre-push cases of the two #179 rows of iteration-01 A1 feed
  pushed lines of commits the checkout holds; their pre-commit cases are unedited.
- UB-1: the committed pre-push rows; committed setup and `--session-start` rows leave `push.default` unset.
- UB-2: `src/hooks/tests/test_bypass_spellings.py`. UB-3: the other #179 rows, unedited; #179 V-A1 for a push (the
  stand-ins at the work tree's top, a guarded push runs none). UB-4: `test/test_toolchain_integrity.py`.
- E2E: after the no-commit setup in a scratch clone, a force-added excluded file is committed and the push to a local
  bare remote is refused, the remote ref unmoved; `git push` with no refspec fails.

## Tasks

One wave, TEST red before IMPL; each task owns its files.

- [ ] T-1 TEST: the guard rows in `test/test_git_hooks.py` and `test/git_hook_stubs.py`. Validates AC-1, AC-2,
  AC-4, AC-5, UB-1, UB-3.
- [ ] T-2 TEST: the setup rows in `src/payload/test/test_setup_hooks.py`. Validates AC-3, UB-1.
- [ ] T-3 TEST: the scenario in `test/e2e_installer/e2e_no_commit_git_hooks.py`. Validates AC-1, AC-3.
- [ ] T-4 IMPL: the guard in `templates/githooks/pre-commit` and `pre-push`. Validates AC-1, AC-2, AC-4, AC-5.
- [ ] T-5 IMPL: `push.default` in `src/payload/scripts/setup_hooks.py`. Validates AC-3, UB-1.
- [ ] T-6 DOC: the Rule 8 rows, `RULE_8_TEXT` in `test/test_companion_texts.py`, `docs/forLLMConsumption.md`.

## Residuals

- Not covered, said in Rule 8: a person's `git push --no-verify`; a push from another clone; a moved `core.hooksPath`.
- Ledger rows: `gate_tdd.py` refusing `push.default` overrides (DL-007); a new file the target means to track under a
  directory hidden whole is refused until the upstream holds it (DL-008); a file hidden only by an unanchored or glob
  line (`scripts/__pycache__/`) is not judged.
