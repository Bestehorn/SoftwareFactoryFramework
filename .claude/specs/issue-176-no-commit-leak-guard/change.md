# Change: refuse a push that carries a framework path in the no-commit mode

Tier: S. Kind: FEATURE. E2E: the Tests section's scenario in `test/e2e_installer/e2e_no_commit_git_hooks.py`, run
by CI's `installer-e2e` job on Ubuntu and Windows.

## User Prompts

> Split 166 into child issues using the issue intake agent

Operator, 2026-12-27: the request that filed #176 as child N5 of #166.

> /auto-work

Operator, starting this run.

## Ask

In the no-commit mode the clone's exclude file hides the framework's files. `git add -f`, or an agent that commits a
path directly, can still send one upstream. Add a leak guard: the no-commit `pre-push` hook refuses a push whose new
commits add or change a framework path, and the no-commit setup sets `push.default nothing`, so a push needs an
explicit refspec (#166 AC-4). DL-001 to DL-008 record the decisions.

## Terms

- *Framework path*: the rest of a whole line of the clone's exclude file (`<git common dir>/info/exclude`) read by
  `install_mode._named_path`'s grammar. The line is UTF-8, starts with `/` and holds none of `*`, `?`, `[`, `\`. Its
  leading `/` and one trailing `/` are dropped, and the rest is not empty. Whether the path exists in the work tree
  does not matter (DL-002).
- *Pushed line*: one line git writes to the hook, `<local ref> SP <local oid> SP <remote ref> SP <remote oid>`.
  *Zero*: an oid of 40 or 64 `0`s.
- *Held*: a path is held when a remote-tracking ref of the clone has it in its tree, or the remote oid does, where
  the clone has that oid as a commit.
- *New commit* of a pushed line: one its local oid reaches and that neither the clone's remote-tracking refs nor the
  remote oid reach (the remote oid only where the clone has it as a commit) (DL-003).
- *Changed paths* of a commit: those it adds or changes, a deletion not. Renames are not followed, so a rename's new
  path counts. A root commit is compared with the empty tree. A merge contributes the paths that differ from every
  parent (DL-004).
- A changed path *carries* a framework path when it equals that path or lies below it, compared without case where
  the clone's `core.ignorecase` is true (DL-004), and it is not held (DL-008).

## Acceptance criteria

- AC-1: WHILE the no-commit mode is installed, IF a new commit of a pushed line has a changed path that carries a
  framework path, THEN the `pre-push` hook SHALL exit 1 before the chained hook or the full checks start. Standard
  error SHALL name every such path with its commit and its local ref, and SHALL say how to take the path out of the
  commits.
- AC-2: WHILE the no-commit mode is installed, WHEN no new commit of any pushed line carries a framework path, a held
  path included, the hook SHALL go on to the chained `pre-push` hook and the full checks as #179 runs them. The chained
  hook SHALL get the bytes git wrote.
- AC-3: WHEN `setup_hooks.py --hook-source DIR` completes in a no-commit install, the clone's local configuration SHALL
  hold `push.default` = `nothing`, read back after the write. The command SHALL print one line saying so. A `git push`
  with no refspec SHALL then fail. IF the write fails, or the value read back is another one, THEN the command SHALL
  exit 1 naming it.
- AC-4: WHEN a pushed line's local oid is zero (a deleted ref), the guard SHALL judge nothing of that line. WHEN its
  remote oid is zero (a new ref), its new commits SHALL be judged as AC-1 and AC-2 say. Neither SHALL be an error.
- AC-5: IF the exclude file is missing or cannot be read, or names no framework path, IF a pushed line does not match
  its grammar, or IF a git query of the guard fails, THEN the hook SHALL exit 1 before the chained hook starts. It
  SHALL name the file, the line or the query and why.

## Unchanged behaviour

- UB-1: In the committed install the `pre-push` hook SHALL CONTINUE TO run no path check and read no exclude file.
  `setup_hooks.py` SHALL CONTINUE TO leave `push.default` as the clone has it, and so SHALL `--session-start` in either
  mode.
- UB-2: `gate_tdd.py` SHALL CONTINUE TO refuse `git push --no-verify` and the `core.hooksPath` overrides
  (`src/hooks/tests/test_bypass_spellings.py`, unedited).
- UB-3: The no-commit `pre-commit` hook and the mirror copies SHALL CONTINUE TO run the chained hook and nothing else
  (#179).
- UB-4: The installed toolchain copy SHALL CONTINUE TO change only by release and promotion.

## Files

- `templates/githooks/pre-commit` and `templates/githooks/pre-push`, the one program: the guard in
  `PrePushHook.no_commit`, plus copies of `install_mode`'s exclude-grammar constants, held equal by a test.
- `src/payload/scripts/setup_hooks.py`: the `push.default` write, its read-back and its line in `_enable_no_commit`
  and `command_lines`, and the module docstring.
- Tests: `test/test_git_hooks.py`, `test/git_hook_stubs.py`, `src/payload/test/test_setup_hooks.py`, the e2e module.
- `prompts/setup-claude.txt` Rule 8: the Part 2.3 row names the setting and the guard, the Part 11 item 3 row checks
  `push.default`, and the missing-capabilities sentence drops #176. `docs/forLLMConsumption.md`: the hooks entry.

## Tests

On scratch repositories with a local bare remote. Each hook row runs the real hook program through git. A mixed-case
commit is built with plumbing (`git update-index --cacheinfo`), so the file system's case rules do not decide the row.

- AC-1: a force-added excluded file; a file below an excluded directory; a mixed-case path, `core.ignorecase` true; a
  framework path added before the tip and deleted at it; a push after the remote oid moved; two refs, both named. Each
  asserts exit 1, the path, commit and ref, the remote ref unmoved, and no chained hook or full checks started.
- AC-2: no framework path; a clean merge of an upstream branch; a held path under `/.claude`; a mixed-case path,
  `core.ignorecase` false; an excluded line with a glob, a `!` or no anchor. Each asserts the chained hook got the
  bytes and the full checks ran.
- AC-3: `git config --local --get push.default` prints `nothing`; the printed line; `git push` with no refspec fails;
  a failing write and a wrong read-back exit 1.
- AC-4: a delete-only push passes; a new branch with and without a framework path; both oid lengths.
- AC-5: a missing, an unreadable and an entry-less exclude file; a malformed pushed line; a local oid the clone lacks.
  Each asserts exit 1, the reason and no chained hook.
- UB-1: the committed pre-push rows, unedited; a committed setup row and a `--session-start` row leave
  `push.default` unset.
- UB-2: `test_bypass_spellings.py`, unedited. UB-3: the #179 rows, unedited. UB-4: `test/test_toolchain_integrity.py`.
- E2E: after the no-commit setup in a scratch clone, a force-added excluded file is committed and the push to a local
  bare remote is refused, the remote ref unmoved; `git push` with no refspec fails.

## Tasks

One wave: the TEST tasks red on assertions before the IMPL tasks start; every task owns its own files.

- [ ] T-1 TEST: the guard rows in `test/test_git_hooks.py`. Validates AC-1, AC-2, AC-4, AC-5, UB-1, UB-3.
- [ ] T-2 TEST: the setup rows in `src/payload/test/test_setup_hooks.py`. Validates AC-3, UB-1.
- [ ] T-3 TEST: the end-to-end scenario in `test/e2e_installer/e2e_no_commit_git_hooks.py`. Validates AC-1, AC-3.
- [ ] T-4 IMPL: the guard in `templates/githooks/pre-commit` and `pre-push`. Validates AC-1, AC-2, AC-4, AC-5.
- [ ] T-5 IMPL: `push.default` in `src/payload/scripts/setup_hooks.py`. Validates AC-3, UB-1.
- [ ] T-6 DOC: `prompts/setup-claude.txt` Rule 8 rows and `docs/forLLMConsumption.md`.

## Residuals

- Not covered, said in Rule 8: a person's `git push --no-verify`; a push from another clone; a moved `core.hooksPath`.
- `gate_tdd.py` refusing `git -c push.default=` and `git config push.default` (open question 3, DL-007): a ledger row.
- A new file the target means to track under a directory the install hides whole is refused until the upstream holds
  it (DL-008): a ledger row.
