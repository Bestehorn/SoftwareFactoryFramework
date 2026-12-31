# Adversarial verification: #179, iteration 02 (delta, proof cycle 2 of 3)

Change under test: `git diff 2bcea0b..9f54de8` on `issue-179-external-git-hooks` (PR 221). Commit 9f54de8 is the
rework; dd62a50 holds records only. A disposable harness applied each mutant to both byte-identical templates (or to
`setup_hooks.py`), ran ONLY its paired rows through the worktree's `scripts/run_tests.py`, and restored in `finally`:
the original bytes, then `git checkout -- <files>`, then `git diff --quiet`. Every paired row ran at HEAD first and
again last. Capture (m): `evidence/verify/rework-1-mutants.txt`, complete output.

## Step 1: whole-suite verdict

CI run 53021998196, read through `scripts/github_wrapper.py` (`get-run`, `wait-run`, `get-jobs`): `head_sha`
9f54de8cfc30d098cb28af8dac7e0d3544b96dad, the worktree HEAD; `completed` / `success`. Jobs, all `success`: forge,
installer-e2e (windows-latest), installer-e2e (ubuntu-latest), forge-gitlab, e2e, verify (tests), verify (lint),
verify (security), verify (types), report. The dispatch limits this lane to two files, so the verdict stands here and
`evidence/verify/full-suite.txt` (iteration 01, run 53005669874) is unchanged.

## Steps 2 to 5

HEAD: 25 passed before the mutants and 25 passed after them (m).

| Claim | Mutant → paired rows | Result |
|---|---|---|
| V1, AC-1.5 over a deleted `framework-hooks` | R2-M25 = W1-M25 → `test_no_commit_setup_over_deleted_framework_hooks_keeps_the_chain_record`: 1 failed, the record became `{"scope": "local", ".../.git/framework-hooks"}` | FAILED-TO-REFUTE |
| V-A1, git by its absolute path | R2-G1 `if not windows:` → `if True:` in `git_argv` → 3 of 5 failed: the `git_argv` row, the raises row (`DID NOT RAISE GitQueryError`), the real row (the stand-in wrote `started`) | FAILED-TO-REFUTE |
| V-A1, `git_path` starts `git_argv`'s list | R2-G2 bare `[GIT_PROGRAM, *arguments]` in `git_path` → 2 of 3 failed: the `git_path` row (the bare git ran: `GitQueryError ... exited 128`), the real row (marker) | FAILED-TO-REFUTE |
| devops B1, C3 step 5, `GIT_DIR` | R2-E1 keeps `GIT_DIR` → `checks_environment() keeps ['GIT_DIR']`; the linked-worktree row names `GIT_DIR` for both checks; the copies row passes | FAILED-TO-REFUTE |
| devops B1, the config pairs | R2-E2 drops the prefix clause → `keeps ['GIT_CONFIG_KEY_0', 'GIT_CONFIG_VALUE_0']` | FAILED-TO-REFUTE |
| devops B1, `env=` on each call | R2-F1 (the `run_checks.py` call), R2-F2 (the `run_tests.py` call) → the linked-worktree row each time, naming the one call that got `GIT_CONFIG_PARAMETERS`, `GIT_DIR`, `GIT_PREFIX` | FAILED-TO-REFUTE |
| best-practice B1, AC-2.1, `{` and `'` | R2-Q1, R2-Q2 → `[a-brace]`, `[a-single-quote]` and the chain seam row | FAILED-TO-REFUTE |
| best-practice B1, AC-2.1, git's whitespace | R2-Q3 `MSYS2_QUOTED` without `\t\n\r` (space kept) → 12 rows, 12 passed | **REFUTED V2** |
| `is_msys2_shell` | R2-S1 any `sh.exe` → `[bin-sh-not-usr-bin]` and the seam row (`gits-bin-sh`); R2-S2 no `lower()` → `[upper-case]` | FAILED-TO-REFUTE |
| `chain` gives MSYS2 sh one command line | R2-L1 passes the list → the seam row and the real row (`/usr/bin/sh: .../OBrien-{a,b}/pre-push ...: No such file or directory`) | FAILED-TO-REFUTE |
| Step 3: vacuity | No skip, xfail, importorskip, deselect or `assert True` in the four changed test modules (Grep; the hits are behaviour names). Each new row asserts behaviour. The real V-A1 row has a control that runs the stand-in directly; the linked row asserts the two recorded calls before their variables. `test_both_templates_are_byte_identical` passed under all seven template mutants it ran with, so no kill came from the identity row | FAILED-TO-REFUTE |
| Step 4: red for the right reason | `evidence/red/rework-1.txt`: 23 failed, every `E` line an AssertionError. 18 fail on `defined`'s assertion (name absent), 1 on the missing copied constants and 4 on behaviour (marker, leaked variables, seam list, empty argument log). The V1 row is red only under W1-M25, regenerated above. No ImportError, AttributeError or TypeError | FAILED-TO-REFUTE |
| Step 5: coverage | Rows reach every new template function except `child_name` (residual). `HOOK_NAMES` from constants is value-equal; `test_bypass_spellings.py` changes named parameters only | FAILED-TO-REFUTE |

## V2: git's tab, line feed and carriage return quoting has no row

`msys2_quoted` puts an argument in double quotes when it holds one of `MSYS2_QUOTED`: space, tab, LF, CR and the
rest. Upstream agrees: `quote_arg_msys2` (git-for-windows `compat/mingw.c`, main) tests `int ws = isspace(*p);`. Git's
`ctype.c` table classes bytes 9, 10 and 13 as `Z` (`GIT_CNTRL | GIT_SPACE`) and byte 32 as `S`. HEAD is right.

R2-Q3 removes `\t\n\r` and every paired row stays green. `MSYS2_QUOTED_ROWS` has a space row and no tab, LF or CR
row. Yet `test_msys2_quoted_quotes_an_argument_as_git_for_windows_does` says "whitespace" in its docstring, and the
module's own oracle `MSYS2_WHITESPACE` holds all four. The mutant is not equivalent: under it, `msys2_command_line`
writes an argument that holds a tab without quotes, which `quote_arg_msys2` never does. The command line the chained
hook gets is then not git's (AC-2.1). The refutation is that no test fails when that behaviour is removed.

## Residuals (not refutations)

- `child_name` names a child whose start raised `OSError`, and its command-line branch is new. No row reaches it, and
  no criterion names that message.
- The real V-A1 and MSYS2 rows hold by construction on POSIX. CI `verify (tests)` runs on `ubuntu-latest`
  (`.github/workflows/ci.yml`, job `verify`), so only a Windows host tells them apart; on this host they killed R2-G1,
  R2-G2 and R2-L1.
- Upstream `is_msys2_sh` also has a branch for a command that ends in `sh.exe`, which compares it with
  `path_lookup("sh", 0)` rather than checking `usr`/`bin`. `is_msys2_shell` implements the `usr`/`bin`/`sh.exe` rule
  only. This lane did not trace which branch git takes for a hook's `#!/bin/sh`; that is for the best-practice lane
  to judge under B1.

## Tree restored

Every mutant block ends with `bytes-equal-original-after-checkout=True`, `git diff --quiet` exit 0 and an empty
`git status --porcelain` for its files. The last check, `git diff --quiet` over both templates and `setup_hooks.py`,
exits 0. HEAD is 9f54de8, with no stash and no commit. This lane wrote `evidence/verify/rework-1-mutants.txt` and
this report. The harness in the main checkout's `tmp/` is deleted, and the main checkout's `git status --porcelain` is empty.
This lane did not write the other untracked paths: the other lanes' `review/*/verify-02.md` and
`evidence/regress/ci-53021998196-9f54de8.txt`.

REFUTED V2
