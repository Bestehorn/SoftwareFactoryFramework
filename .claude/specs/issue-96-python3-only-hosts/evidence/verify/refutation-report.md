# Refutation report — issue #96 (tier M), head dce489d

Graded tree: a detached worktree at dce489d (the CI SHA). Mutants ran on the paired tests only, through
`python scripts/run_tests.py`, each restored with `git checkout --` and checked with `git diff --quiet`.

## 1. Whole-suite verdict

Run 51255355982, `head_sha` = the issue worktree's HEAD (`full-suite.txt`, lines 3 and 5). `wait-run` →
`"status": "completed", "conclusion": "success"`. All 7 jobs `completed success`. verify (tests): `platform
linux -- Python 3.10.22`, `testpaths: src/hooks/tests, src/payload/test, test`, `4 workers [6200 items]`,
`6200 passed`. The job has no `skipped`, `SKIPPED`, `xfail` or `deselected` line. In CI, test_dispatcher.py
misses only the Windows-builder lines (169, 194, 203-226) and helper lines, so every subprocess test body ran.
The Windows baseline is 21 passed. AC-5.3: FAILED-TO-REFUTE.

## 2. Mutants

Baselines before and after each wave: 6, 21 and 14 passed. Every kill is an assertion failure in a named test;
none came from a collection or import error.

- Wave 1, test_hook_interpreter.py: 12 of 13 killed (M1.1-M1.7, M1.9-M1.13). They cover the interpreter order,
  `.exe` (the `.bat` case), the alias predicate, alias acceptance, `details`, the message, the Windows rule,
  `_git_dir_noexec`, `sort_keys`, the temp file and UB-4.
- Wave 2, test_dispatcher.py: 31 of 39 killed: M2.1-M2.7, M2.9, M2.10, M2.13-M2.22, M2.25, M2.27-M2.31,
  M2.33-M2.35, M2.37-M2.39. They cover the step-aside (dropped, unconditional, `which`), the shared-block
  equality, marker placement and value, removal of non-per-host hooks, emptied entries and event arrays, the
  four rejected files, the write spy, failed-write and shared-host appends, stale, present and missing entries,
  `--check` codes, `--local` and `interpreter` codes and output, the self-test lookup, the hooks-start line,
  the alias remedy, the matcher, the per-host command and the remedy name.
- Wave 3, the two test/ files: 19 of 20 killed (M3.1-M3.17, M3.19, M3.20). They cover the Kiro launcher, flags,
  default interpreter and quoting, both docstrings, Part 6.2 (command, order, venv), 12.1, 12.2, step 9
  (command, `every machine`, venv, order), and the setup-kiro check, remedy and scope.

| Id | Mutation | Result | Criterion |
|---|---|---|---|
| M2.8 | `_is_per_host_hook` ignores the launcher: a project hook whose args end with `--per-host` is removed | SURVIVED | AC-1.5 REFUTED |
| M2.12 | an entry that is not an object, or whose `hooks` is not an array, is dropped | SURVIVED | AC-1.5 REFUTED |
| M2.23 | `per_host_check` accepts duplicate per-host hooks | SURVIVED | AC-1.4, AC-1.3 REFUTED |
| M2.24 | `per_host_check` passes an unreadable or mistyped local file | SURVIVED | AC-1.4, AC-1.3 REFUTED |
| M3.18 | setup-kiro `stop the install` → `continue the install` | SURVIVED | AC-4.2 REFUTED |
| M2.11 | an emptied `hooks` object is kept | SURVIVED | D3 only |
| M2.26 | `--check` passes when the resolver raises | SURVIVED | D5 only |
| M2.32 | the self-test spawns without the marker | SURVIVED | D5 only; AC-1.3 met (spawns python3) |
| M2.36 | `_launch_event` reads the last argument | SURVIVED | D2 wording only |
| M1.8 | local settings file always the main checkout | NOT RUN | POSIX-only, equivalent on Windows; no POSIX host (`wsl.exe --list`: no distributions); CI Linux ran hooklib 753-762 under the passing test |

AC-1.3 falls with AC-1.4: the self-test's hooks-start line reports through `per_host_check`.

## 3. Vacuity scan

- The four test files hold no skip, skipif, xfail, importorskip, deselect or commented-out test, and
  `testpaths` collects them.
- The platform branches only build the restricted PATHs, plus the Windows-only `.bat` case (run on Windows:
  M1.2 killed).
- The subprocess spawns cannot fall back to the real PATH. `RestrictedPath.executable` asserts the resolved path
  is in the scratch directory, and the child's PATH is that directory alone. M2.1, M2.2 and M2.38 were killed
  by the subprocess cases.
- The write spy's zero-call assertion is live (M2.17 killed).
- Vacuous: the setup-kiro stop check (M3.18). `STOP_RE` is satisfied by "the check would stop that host" in
  the Windows sentence of the same paragraph.

## 4. Red-for-right-reason

`red_for_right_reason.py` prints `OK — failure is a genuine assertion/property falsification.` for red wave 1,
2 and 3.

| Wave | Red run | Note |
|---|---|---|
| 1 | 4 failed, 2 passed | the passing tests pin unchanged behaviour (UB-4, default sort) |
| 2 | 9 failed, 12 passed | |
| 3 | 14 failed | |

Every failure is an `AssertionError`; none fails on collection. The red line numbers (test_dispatcher.py 276,
685, 940) match the committed tests. The green captures hold the paired files. FAILED-TO-REFUTE.

## 5. Coverage of the change

Changed lines no test exercises:

| Lines | Criterion | Mutant |
|---|---|---|
| hooks.py 642-643 | AC-1.5 | M2.12 |
| hooks.py 718 (malformed entry in `_per_host_entries`) | AC-1.4 | none |
| hooks.py 732 | AC-1.4 | M2.23 |
| hooks.py 754-755 | AC-1.4 | M2.24 |
| hooks.py 666 | D3 | M2.11 |
| hooks.py 779-780 | D5 | M2.26 |
| hooks.py 266-267, the unknown-event message | D5 | no test names an unknown event |
| hooklib 763-764, 1440-1441 (the `OSError` handlers) | D1, D3 | none |

hooks.py 693 and 750 are library-absent guards that every caller returns before, so no test can reach them;
AC-3.5's reachable path killed M2.27, M2.28 and M2.30. Child-process code (hooks.py 803-890, 986-1208) is
untraced by coverage, but M2.1, M2.2, M2.28, M2.31, M2.33 and M2.34 were killed there.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on dce489d; AC-5.3 | `wait-run`, `get-jobs`, `ci grep` on 51255355982 | FAILED-TO-REFUTE | full-suite.txt |
| D1, AC-3.1, AC-3.2, UB-3, UB-4 | run_tests.py, 13 mutants | FAILED-TO-REFUTE (M1.8 not run) | mutant-wave-1.txt |
| AC-1.1, AC-1.2, AC-2.1-AC-2.4, AC-3.3, AC-3.5, AC-5.1, AC-5.2, UB-1, UB-2, UB-5 | run_tests.py, 39 mutants | FAILED-TO-REFUTE | mutant-wave-2.txt |
| AC-1.5 | as above | REFUTED (M2.8, M2.12) | mutant-wave-2.txt |
| AC-1.3, AC-1.4 | as above | REFUTED (M2.23, M2.24) | mutant-wave-2.txt |
| AC-3.4, AC-4.1, AC-4.3 | run_tests.py, 20 mutants | FAILED-TO-REFUTE | mutant-wave-3.txt |
| AC-4.2 | as above | REFUTED (M3.18) | mutant-wave-3.txt |
| Red captures | red_for_right_reason.py on the three red captures | FAILED-TO-REFUTE | evidence/red/ |

## Restoration

- Every mutant was restored and checked with `git diff --quiet`.
- The verify worktree was clean, then removed: `git worktree list` shows only the main checkout and `issue-96`.
- The tmp files are deleted. In the issue worktree I wrote only `evidence/verify/`.
- Its `git status` also shows uncommitted edits by another writer to prompts/setup-claude.txt,
  prompts/setup-kiro.txt, src/hooks/hooks.py and src/hooks/tests/test_dispatcher.py. They are not in dce489d
  and were not graded.

Verdict: REFUTED AC-1.3 AC-1.4 AC-1.5 AC-4.2

## Rework 1 (79c2515)

Graded tree: a worktree detached at 79c2515 (d7bc50f's code), paired files only. Baselines before and after:
21 and 14 passed. Capture: `rework-1-mutants.txt`.

| Mutants | Result | Killed by |
|---|---|---|
| M2.8, M2.11, M2.12 | KILLED | test_local_registration_writes_removes_and_preserves |
| M2.23, M2.24, M2.26 | KILLED | test_registration_check_reports_per_host_drift |
| M3.18 | KILLED | test_setup_kiro_checks_the_interpreter_before_the_descriptors |
| the other 30 of wave 2; new R1, R2, R4, R5 (the FIELD_* lines) | KILLED | as in round 1; the registration_check tests |
| M2.32, M2.36 | SURVIVED | none: D5 and D2 only, no AC |
| new R3 (`_is_framework_entry` text taken from `type`) | SURVIVED | none: the older shell-string form, unchanged since f975a98; `FIELD_COMMAND` is `"command"`; outside the change |

No CI run exists yet for 79c2515 (`ci runs --sha` → `"runs": []`). The verify worktree is removed and tmp is
clean.

Verdict: VERIFIED
