# Adversarial verification — issue 176, iteration 02 (delta)

Head `44bddf8546215bb3b5ef9a6b532221eb75e8015d` (PR 223), tier S. `git diff 2f2ac19 44bddf8 --stat -- templates/ src/`
is empty: the commit changes no product file. It adds four items and strengthens one in `test/test_git_hooks.py`,
rewrites `change.md` Tests and Residuals, and adds one ledger row and DL-010.

Rows run: one `-k` selection of `test/test_git_hooks.py` through `scripts/run_tests.py` (2 workers), 40 items: every
#176 row (the exclude-grammar pair, AC-1, AC-2, AC-4, AC-5, UB-3), both #179 V-A1 "work tree's top" rows, and both cases
of the two iteration-01 A1 rows, which is iteration 01's 36 plus the 4 new items. Baseline on the shipped template:
`40 passed`. Each mutant was applied alone to `templates/githooks/pre-push` (the template the rows copy as the
framework `pre-push`), then the file was restored with `cp -p` from a byte copy taken before the first mutant. After
each restore, `cmp` matched and `git diff --quiet -- templates/githooks/pre-push` exited 0. The copy's blob is
`241941f`, the same as `HEAD:templates/githooks/pre-push`.

## Mutants (the six survivors of iteration 01)

| Id | Mutant | Run | Killed by, with the failing text |
|---|---|---|---|
| M03 | `NOT_REMOTES = ()` | 2 failed, 38 passed | `..._remotes_own_history_carries_passes[reached-by-a-remote-tracking-ref]` (`BLOCKED — refs/heads/main carries the framework path .claude/gone.json`) and `..._upstream_deleted_since_passes` (`refs/heads/clean carries ... .claude/gone.json`), both on `assert_passed`'s exit-0 assertion |
| M07 | `-m` in place of `-c` | 1 failed, 39 passed | `..._upstream_deleted_since_passes`: `refs/heads/clean carries the framework path .claude/gone.json` |
| M09 | a missing exclude file read as `b""` | 1 failed, 39 passed | `..._refuses_the_push[a-missing-exclude-file]`: the line ends `exclude names no framework path`; the row needs `.git/info/exclude does not exist` |
| M15 | drop `--root` | 1 failed, 39 passed | `test_a_root_commit_that_carries_a_framework_path_refuses_the_push`: `the push did not exit 1 ... exit 0`, `* [new branch] fresh -> fresh`, the full checks ran |
| M16 | drop `^<remote oid>` in `new_commits` | 1 failed, 39 passed | `..._remotes_own_history_carries_passes[reached-by-the-remote-oid]`: `refs/heads/main carries the framework path .claude/gone.json` |
| M20 | `WHY_MISSING = "names no framework path"` | 1 failed, 39 passed | `[a-missing-exclude-file]`, the same text as M09 |

All six are killed. Every failure is an `AssertionError` on behaviour: a refused push the row requires to pass, a passed
push the row requires to be refused, or the wrong reason. None is a collection or import error. After the last restore
the same selection gave `40 passed` (exit 0). 44bddf8 adds no red capture, because the rows were written against the
shipped hook. The mutant runs above are their red, and each one failed on an assertion.

## Vacuity and contrasts

- Diff scan of `git show 44bddf8 -- test/`: it adds no skip, xfail, deselect, `importorskip` or commented-out assert,
  and it removes no `assert` line. Its one mark is the V2 row's `parametrize`. V4 changes `parts` from `EXCLUDE_SHOWN`
  to `f"{EXCLUDE_SHOWN} {EXCLUDE_WHY[case]}"`, a longer substring of the same `BLOCKED` line, so the assertion is
  stronger. `pyproject.toml` has `testpaths` with `test`, and its `addopts` (`-ra --import-mode=importlib`) deselects
  nothing.
- Each V2 case pins its own clause. The tracking-ref case falls to M03 and passes under M16. The remote-oid case falls
  to M16 and passes under M03. This matches each docstring's "only the remote-tracking ref / only the remote oid reaches
  the remote's commits", and the row asserts that `refs/remotes/origin/main` is present or absent per case.
- V3 asserts that the merge has a second parent, that it holds `.claude/gone.json`, and that `refs/remotes/origin/main`
  lacks it. Only `-c` passes it.
- V1 asserts that the pushed commit is its own root (`rev-list --max-parents=0`), so the row reaches `--root`.
- Contrasts, with M01 (the `LeakGuard(...).judge()` call removed from `PrePushHook.no_commit`) on the 7 new and changed
  items: `7 failed`. The three pass rows fail inside `assert_contrast_refused` → `assert_refused` ("the push did not
  exit 1"). The root row and the three exclude cases fail on their exit-1 assertion. No new pass row is green without
  the guard.

## Spec match

- `change.md` is 7,995 bytes (cap 8,000).
- The commit's `change.md` hunks lie in `## Tests` and `## Residuals` only. Terms, AC-1 to AC-5 and UB-1 to UB-4 are
  unchanged, and no criterion is added.
- Tests AC-1, "a root commit": `test_a_root_commit_that_carries_a_framework_path_refuses_the_push` asserts exit 1, the
  path, the commit, the ref and the remedy (`assert_refused`), and nothing started with the remote holding no ref
  (`assert_nothing_started`, `before=""`).
- Tests AC-2, "a merge of an upstream commit whose path the upstream deleted since" and "a path only the remote's
  history carries, via a tracking ref or the remote oid": the V3 row and the two V2 cases. All three use
  `assert_passed`, so the chained hook gets the bytes and the full checks run.
- Tests AC-5, "Each asserts exit 1, the reason": the three exclude cases now assert their reason through `EXCLUDE_WHY`.
- Residuals adds "a ref naming a tree or a blob is not judged (DL-010)". The ledger row `leak guard tree ref` matches
  it (232 bytes, under the 240 cap, `open`). DL-010 keeps V6 as DL-003 designs it, and the Residuals already name the
  unguarded push it needs ("a push from another clone", `push --no-verify`).

## Whole-suite verdict

`python scripts/github_wrapper.py ci runs --sha 44bddf8546215bb3b5ef9a6b532221eb75e8015d` gives run 53053302387,
`pull_request`, `head_sha` 44bddf8, which equals the worktree HEAD. `wait-run 53053302387 --timeout-seconds 540` exited
0 with `"status": "completed", "conclusion": "success"`. `get-run` gives run_attempt 1 and PR 223 with base 1332d53.
`get-jobs` reports each of these `completed success`: forge-gitlab, installer-e2e (windows-latest), e2e,
verify (tests), installer-e2e (ubuntu-latest), forge, verify (lint), verify (security), verify (types) and report.

## Claims

| Claim | Command | Result |
|---|---|---|
| V1: the root-commit clause is pinned | M15, 40-item selection | FAILED-TO-REFUTE |
| V2: the tracking-ref exclusion is pinned | M03, 40-item selection | FAILED-TO-REFUTE |
| V2: the remote-oid exclusion is pinned | M16, 40-item selection | FAILED-TO-REFUTE |
| V3: the `-c` merge clause is pinned | M07, 40-item selection | FAILED-TO-REFUTE |
| V4: each exclude case's reason is asserted | M09, M20, 40-item selection | FAILED-TO-REFUTE |
| The new rows are not vacuous; their contrasts fail without the guard | M01 on 7 items; `git show 44bddf8 -- test/` scan | FAILED-TO-REFUTE |
| `change.md` Tests and Residuals match the rows, add no requirement, stay under cap | Read, `wc -c`, `git show 44bddf8` | FAILED-TO-REFUTE |
| The whole suite is green on 44bddf8 | `ci runs --sha`, `wait-run`, `get-jobs` | FAILED-TO-REFUTE |

The run outputs were kept under the worktree's `tmp/verify-02/` during the run, and the lines quoted above come from
them. That directory is deleted. Tree: after the last restore and before this report, `git status --porcelain` was
empty and HEAD was `44bddf8546215bb3b5ef9a6b532221eb75e8015d`. This report is the only file this verification writes.

Verdict: VERIFIED
