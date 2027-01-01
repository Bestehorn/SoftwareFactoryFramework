# Adversarial verification: #179, iteration 03 (delta, proof cycle 3 of 3)

Change under test: `git diff 9f54de8..cf65a6f`. 53ca304 holds records only and cf65a6f is rework 2. Each mutant was
written into both byte-identical templates with the Edit tool. Then the paired rows P ran through the worktree's
`scripts/run_tests.py`: the seven functions `test_msys2_quoted_*`, `test_msvc_quoted_*`, `test_msvc_command_line_*`,
the chain seam row, the `#!/bin/sh` and `#!/bin/bash` real rows and `test_both_templates_are_byte_identical`, 34
items. The original bytes went back with `git checkout --` (the index equals HEAD), and each block confirms that with
`git diff --quiet`. The oracle is git-for-windows `compat/mingw.c` (main), quoted verbatim: `quote_arg_msvc`,
`quote_arg_msys2` and the `quote_arg` choice in `mingw_spawnve_fd`. Capture (m): `evidence/verify/rework-2-mutants.txt`,
complete output.

## Step 1: whole-suite verdict

CI run 53028034269, read through `scripts/github_wrapper.py` (`wait-run` exit 0, `get-run`, `get-jobs`). Its
`head_sha` is cf65a6f1e9ca7558467ca69766e586d6731debda, the worktree HEAD, and it is `completed` / `success`. All ten
jobs are `success`: e2e, installer-e2e (ubuntu-latest), forge-gitlab, verify (lint), installer-e2e (windows-latest),
verify (tests), verify (types), forge, verify (security), report. Capture (m), section "Step 1".

## Steps 2 to 5

P at HEAD: 34 passed before the mutants and 34 passed after them (m).

| Claim | Mutant → what P reported | Result |
|---|---|---|
| V2, msys2 whitespace | R3-Q3 = R2-Q3 (`MSYS2_QUOTED` with a space only) → 3 failed: msys2 `[a-tab]`, `[a-line-feed]`, `[a-carriage-return]` | FAILED-TO-REFUTE |
| B1 forcing `{` | R3-F1 → 4 failed: `[a-brace]`, the command-line row, the seam row, and the bash real row, where the hook logged `../remote~y.git`, `../remote~z.git` twice (MSYS2 brace expansion) | FAILED-TO-REFUTE |
| forcing `'` | R3-F2 → `[a-single-quote]`, command line, seam | FAILED-TO-REFUTE |
| forcing `*`, `?` | R3-F3 → `[an-asterisk]` and command line; R3-F4 → `[a-question-mark]` and command line | FAILED-TO-REFUTE |
| forcing whitespace | R3-F5 drops all four → 7 failed: `[a-space]`, `[a-tab]`, `[a-line-feed]`, `[a-carriage-return]`, command line, seam, and the bash row (`/c/Program: Files\Git\usr\bin\bash.exe: No such file or directory`). Each of the four rows holds one whitespace character and no other forcing one, so each row also kills the mutant that drops only its own character | FAILED-TO-REFUTE |
| run before `"` doubled | R3-B1 → `[a-backslash-before-a-double-quote]`, command line | FAILED-TO-REFUTE |
| trailing run doubled | R3-B2 (still quoted) → `[a-space-and-a-trailing-backslash]`, `[a-trailing-backslash]`, command line | FAILED-TO-REFUTE |
| lone trailing `\` forces | R3-B3 → `[a-trailing-backslash]`, command line | FAILED-TO-REFUTE |
| `~` not quoted | R3-T1 adds `~` → `[a-tilde-unchanged]`, command line | FAILED-TO-REFUTE |
| empty, `"` rules (extra) | R3-E1 empty not forced → `[empty]`; R3-E2 no `\` before `"` → `[a-double-quote]`, `[a-backslash-before-a-double-quote]`; R3-E3 `"` does not force → `[a-double-quote]`; R3-E4 every run doubled → `[a-backslash-unchanged]`, seam. Each also failed the command-line row | FAILED-TO-REFUTE |
| chain: msys2 only for MSYS2 sh | R3-C1 msys2 line for every interpreter → seam row (the bash row passes, because bash.exe reads MSYS2 quoting too) | FAILED-TO-REFUTE |
| chain: msvc line, not a list | R3-C2 list for non-MSYS2 → the seam row and the bash row (`/usr/bin/bash: .../OBrien-{a,b}/pre-push ../remote~{y,z}.git ...: No such file or directory`) | FAILED-TO-REFUTE |
| chain: interpreter as executable (extra) | R3-C3 `executable=None` → seam row | FAILED-TO-REFUTE |
| Wave revert | R3-W both templates written from 9f54de8 (`git diff --quiet 9f54de8` exit 0) → 19 failed, 15 passed | FAILED-TO-REFUTE |
| Step 3: vacuity | Grep over `test/test_git_hooks.py` finds no skip, xfail, importorskip, `pytest.skip` or deselect. Each msvc row first asserts the module's own rule against a literal, then asserts the program. I checked each literal by hand against the quoted `quote_arg_msvc`. Every msvc row but `[plain]` killed a targeted mutant, and `[plain]` fails under R3-W. The bash row has a control (git itself logs `../remote~{y,z}.git` twice) and killed R3-F1, R3-F5 and R3-C2. The identity row passed under every mutant, so no kill came from it | FAILED-TO-REFUTE |
| Step 4: red for the right reason | `evidence/red/rework-2.txt`: 19 failed, every `E` line an AssertionError. 17 fail on `defined` (the name is absent), the seam row on behaviour (a list given) and the bash row on behaviour (`No such file or directory`). R3-W regenerates the same 19. No ImportError, AttributeError or TypeError | FAILED-TO-REFUTE |
| Step 5: coverage | Rows reach `GIT_WHITESPACE`, the `MSVC_*` constants, `backslash_run_end`, every branch of `msvc_quoted` (killed above), `msvc_command_line` and both arms of `chain`'s Windows branch. `chain`'s now-unconditional `retry_argv` line runs only off Windows: the AC-2.7 row `test_a_chained_hook_without_a_shebang_runs_through_sh` covers it in `verify (tests)` (ubuntu-latest, success). The `None if ON_WINDOWS` arm it dropped was unreachable after the Windows `return`. `test/git_hook_stubs.py` changes named parameters only | FAILED-TO-REFUTE |

## Survivor R3-G1 (residual, not a refutation)

R3-G1 adds `\v\f` to `GIT_WHITESPACE`. It survived: P 34 passed, and the whole `test/test_git_hooks.py` 139 passed
(m). No row holds a vertical tab or a form feed, so the comment's claim that git's `isspace` excludes them
(`sane_ctype` bytes 11 and 12 are `X`) is enforced by nothing. This is not a refutation of AC-2.1, which
requires "the arguments git gave it". The MS C runtime delimits arguments on "either spaces or tabs" (Microsoft Learn,
"Parsing C command-line arguments"). The MSYS2 runtime's `issep` is `" \t\n\r"` (msys2-runtime
`winsup/cygwin/local_includes/winsup.h`, tag msys2-3.6.5). Under either runtime, an argument holding a vertical tab or a form feed
reaches the hook as the same single argument, quoted or not. Only the command-line string differs from git's. V2 was
different: an unquoted tab splits the argument in MSYS2 (`issep` holds `\t`), so the hook received other arguments. A
row such as `("a\vb", "a\vb")` for both quoting functions would pin it.

## Residuals

- R3-G1, above.
- `child_name`'s command-line branch is now reached on Windows by the AC-2.7 row, because every Windows start is a
  str. No row asserts its message, and no criterion names that message.
- The sh and bash real rows hold by construction on POSIX. `verify (tests)` runs on ubuntu-latest, so only a Windows
  run (this host) tells them apart, and on this host they killed R3-F1, R3-F5 and R3-C2.

## Tree restored

Every block ends with `restored-diff-exit=0` and an empty `git status --porcelain -- templates/githooks`. After R3-E4,
`git diff --quiet HEAD -- templates test` exits 0, HEAD is cf65a6f and `git stash list` is empty. R3-W and R3-G1
restored and confirmed the same way. Nothing was committed or stashed. This lane wrote only
`evidence/verify/rework-2-mutants.txt` and this report. The other untracked paths belong to other lanes:
`evidence/REPORT.md`, `evidence/regress/ci-53028034269-cf65a6f.txt`, `review/best-practice/verify-03.md` and
`review/standards/verify-03.md`. The main checkout's `git status --porcelain` is empty.

VERIFIED
