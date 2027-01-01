# Adversarial verification, iteration 02 (issue #178, head 3eef1da, PR #225)

Captures are in `evidence/verify/`: `full-suite-02.txt`, `baseline-02-unit.txt` (39 passed, before any mutation),
`mutant-02-NN[-suite].txt` and `post-restore-02-*.txt`. The §3 mutants ran the ten rows 3eef1da added (`-k
"failed_reader or read_back_that_fails or failed_first_write or bind_ignore_judgement"`). FR[x] is
`test_a_failed_reader_names_its_path_and_its_error[x]`, RB the read-back row, FW the first-write row, and BI the
bind ignore-judgement row.

## 1. Whole suite and CI verdict

| Claim | Command | Result | Capture |
|---|---|---|---|
| The suite is green on the pushed SHA | `wait-run 53091400161`, `get-jobs`, `ci runs --sha` | FAILED-TO-REFUTE. ci #361, head_sha 3eef1da equals HEAD. It ended success with all 10 jobs success. `verify (tests)` shows 11343 passed and no skip, xfail or deselect count. | full-suite-02.txt |
| AC-5.2: both installer-e2e legs ran the check | `get-logs`, searched | FAILED-TO-REFUTE. `e2e_worktree_install.py .....` appears on ubuntu-latest and windows-latest, each with 53 collected and 53 passed. | full-suite-02.txt |

## 2. Coverage of the change

| Claim | Command | Result | Capture |
|---|---|---|---|
| Every line iteration 01 listed now runs | CI `verify (tests)` coverage row | FAILED-TO-REFUTE. `install_mode.py` now misses 65 of 1429 (it missed 87). None of 1458, 1522-1523, 1540, 1614-1615, 1635, 1835-1836, 2160-2162, 2290, 2312, 2358, 2418-2419, 2434-2435, 2438 or 2441-2442 is missing (87 - 65 = 22, exactly those lines). Every line still missing lies outside the change's hunks. In the test module, the new rows leave only 1648 and 1949-1951 unrun: helper branches the rows never take, and FW asserts 1949-1951 is never taken. | full-suite-02.txt |

## 3. Mutants of the failure branches (AC-4.1)

| Id | Mutation | Result | Killed by (failed check) |
|---|---|---|---|
| 02-01/02/03 | `_worktree_clone` drops `{working}` / drops git's error / re-raises the raw error | killed | FR[r1]: names the path; path and error; names the path |
| 02-04 | `_settings_source`'s `return None` removed | exception | FR[r6 settings]: AttributeError |
| 02-05 | R6 not judged for the settings file | killed | FR[r6 settings]: path and error |
| 02-06/07 | `_carried_sources` early return removed / exclude reasons dropped | exception / killed | FR[exclude]: TypeError; exit 0 == 1 |
| 02-08/09 | `_destination_problems` return removed / `_tracked` reason dropped | exception / killed | FR[r7]: TypeError; exit 0 == 1 |
| 02-10/11 | `_placed` read-back failure ignored / escapes without undo | killed | RB: exit 0 == 1; each path left named once |
| 02-12/13/14 | `_read_bytes` drops path / drops error / names `companion bind` | killed | RB: first line names path and read error x2; every line a worktree-install: line |
| 02-15/16/17 | `_undo` file line skipped / no path / no error | killed | RB: each path left named once |
| 02-18/19/20 | `_undo` directory line skipped / no path / no error | killed | RB: the same (02-19 also the OS-error check) |
| 02-21 | `_undo` stops passing over a gone directory | killed | FW: no line names a path as not deleted |
| 02-22/23/24 | `_working_trees` names `companion bind` / drops failure / check skipped | killed | FR[r3]: no companion bind; names the path; path and error |
| 02-25/27/28 | `_unignored` names `companion bind` / drops failure / check skipped | killed | FR[r8]: no companion bind; path and error (BI too for 27, 28) |
| 02-26 | `_unignored` drops `of {checkout}` | SURVIVED, equivalent | 10 passed; also 173 passed in the wave's three install-mode unit files (`-wave1`) |
| 02-29/30 | `ignore_problems` early return `[]` / verb `worktree-install` | killed | BI: `len(reasons) == 1`; a companion bind: line |
| 02-31/32/33/34 | `CheckoutWalk._names` drops directory / error / names `companion bind` / lists empty | killed | FR[listing]: names the path; path and error; no companion bind; exit 0 == 1 |
| 02-35/36/37 | `_tracked` names `companion bind` / drops failure / check skipped | killed | FR[r7]: no companion bind; names the path; path and error |

02-04, 02-06 and 02-08 each delete a `None` guard. The step then raises an uncaught error (`main` catches only
`InstallModeError`), and the row fails on it. A variant that does not crash still refuses with the guarded reason,
so it is equivalent. That reason is pinned on an assertion by 02-05, 02-07 and 02-09.

02-26 is equivalent for AC-4.1. The line keeps `GitRun.failure()`, which is `git -C <worktree> check-ignore --stdin
-z exited <n>: <stderr>`, and keeps `{judged}`, the destination paths. So it still names the worktree, the paths and
the error. Only the repeated wording "of <checkout>" is unpinned.

## 4. Fresh mutants on criteria iteration 01 did not mutate

| Id | Criterion | Mutation | Result | Killed by |
|---|---|---|---|---|
| 02-40/41 | AC-6.4 | `carried_roots` also carries `.claude/agent-state` / `.claude/specs` | killed | unit: carries-nothing-else, status-empty x2, settings-rewrite |
| 02-42 | AC-3.3 | the step moves the main checkout's files | killed | 6 unit rows (4 on assertions); e2e clean-install, windows-settings, plain-remove |
| 02-43 | AC-3.1, AC-3.2 | the step leaves an unignored file | killed | unit: carries-nothing-else, status-empty x2; e2e: clean-install, plain-remove |
| 02-44 | AC-1.3 | PREPARE step 2 names another `--path` form | killed | texts: T1 `..._right_after_the_worktree_add`, `..._no_commit_branch_only` (orchestrator) |
| 02-45 | AC-1.3 | the shipped verb renamed, texts unchanged | killed | all 5 e2e rows |
| 02-46 | AC-6.2 | R7 off (the same bytes as 01-04) | SURVIVED, equivalent | unit 39 passed |
| 02-47 | AC-6.2 | R7 and R8 "already exists" off (the same bytes as 01-32) | r7 row still refused | only U5 `r8-a-destination-already-present` fails |

The 01-04 reasoning still holds. Under 02-47 the r7 row is still refused, by R8's `_unignored`. `CHECK_IGNORE` is
`("check-ignore", "--stdin", "-z")`, with no `--no-index`, and git-scm.com/docs/git-check-ignore says: "By default,
tracked files are not shown at all since they are not subject to exclude rules". Not mutated: AC-5.1 is the check
itself (its rows killed 02-42, 02-43 and 02-45), and AC-5.2 is an unchanged toolchain job (§1). For UB-2 and UB-5,
`git diff --name-only origin/main...HEAD -- src/hooks clients/kiro prompts/setup-kiro.txt templates
.github/workflows` is empty.

## 5. Vacuity scan of the ten new rows

| Claim | Command | Result | Capture |
|---|---|---|---|
| No dodged, empty or self-passing row | Grep for skip, xfail, importorskip, deselect, collect_ignore, `pytest.mark` and commented-out tests; a read of the rows and seams | FAILED-TO-REFUTE. The only marker is `parametrize`, and the `skip` hits are `tree_state(skipped=...)`. Every row ends in `assert problems == []`. Each seam fakes only an OS or git failure, for the step's run only: `run_git` reports one named call failed, `Path.iterdir` raises for one directory, `write_atomically` makes a directory, or `GIT_CEILING_DIRECTORIES` is set. No seam replaces the code under test, and all ten rows kill at least one §3 mutant. | this report |

The red captures are unchanged since iteration 01: `git diff --name-only d4d6f49 3eef1da` names none. The ten rows'
red is §3.

## Tree restoration

Every mutant was written from the saved pristine bytes and restored from them in a `finally`. Each restore's SHA-256
matched the pushed bytes (the last line of each capture), and no `git checkout` was used. After the last mutant,
`install_mode.py` is at 90809ef8... and `issue-work-orchestrator.md` at 99ca8444.... `git -C <worktree> diff --stat`
is empty. Post-restore the suites are green: unit 39 passed, e2e 5 passed, texts 50 passed. No `.coverage` was
created, the worktree `tmp/` is empty, and the scratch `tmp/verify-178-02/` is deleted. Nothing was committed.

Counted survivors: 02-26 (AC-4.1) and 02-46 (AC-6.2), both equivalent.

VERIFIED
