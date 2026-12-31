# Adversarial verification, iteration 03 — issue 174 (HEAD 1bf09d6, delta)

Scope: iteration 02's R1b, R2b, R3b against bb937ac (test rows only) and the merge 1bf09d6 of origin/main 32b910c.
`install_mode.py` is blob `f889875` at 9f937b6, bb937ac and 1bf09d6 (`git rev-parse`). Each mutant was applied by
`git apply`, run with `--workers 1`, and restored with `git -c core.autocrlf=false checkout --`. Captures:
`evidence/verify/reverify-03-*.txt` (mutant diff, command, complete output, restore, `git diff --stat -- src test`).

## Step 1: whole suite

No CI run exists: the branch is not pushed (`git ls-remote --heads origin issue-174-companion-work-products` prints
no ref, exit 0). The dispatch said not to run the suite locally, so it was not run. CI verdict: pending.

## Step 2: mutants

`unit` = `python scripts/run_tests.py --workers 1 src/payload/test/test_install_mode_companion.py`; `row` = the same
with the node id `::test_commit_in_a_companion_on_no_branch_keeps_its_commit_and_pushes_nothing`.

| Id | Claim | Mutant | Command | Result | Capture |
|---|---|---|---|---|---|
| R1b-m1 | AC-5.1, D6 step 5 | `_batches`: the cut condition `if False:` | unit | 1 failed, 63 passed: FAILED-TO-REFUTE | reverify-03-r1b-m1 |
| R1b-m2 | AC-5.1 | `_batches`: `yield batch` at the cut removed | unit | 1 failed, 63 passed: FAILED-TO-REFUTE | reverify-03-r1b-m2 |
| R2b | AC-1.4, D6 step 4 | `write_into_companion`: the post-seed `ignore_problems` and its raise removed | unit | 1 failed, 63 passed: FAILED-TO-REFUTE | reverify-03-r2b |
| R3b-m1 | AC-3.1, D7 step 6 | `_companion_branch`: `if ref is None:` → `if False:` | unit | 1 failed, 63 passed: FAILED-TO-REFUTE | reverify-03-r3b-m1 |
| R3b-m2 | AC-3.1 | the refusal removed; no branch → `main` | row | 1 failed: FAILED-TO-REFUTE | reverify-03-r3b-m2 |
| R3b-m3 | AC-3.1 | the refusal removed; no branch → empty branch name | row | 1 failed: FAILED-TO-REFUTE | reverify-03-r3b-m3 |
| green | restored | none | unit `--coverage --cov-branch` | 64 passed; exit 1 is only the src-wide `fail-under=80` of a one-file run (64.43%) | reverify-03-green |
| texts | merge | none | `run_tests.py --workers 1 test/test_companion_texts.py` | 23 passed, exit 0 | reverify-03-texts |

What failed:

- R1b-m1: the batch row's "more than one git status" and "each git status within 8000 characters of paths" checks
  (one `git status` of 11686 path characters). The mutant bind still commits every path, because 11686 characters fit
  a Windows command line. The kill comes from the row's checks of D6 step 5's batch bound, the design's contract for
  `listed_paths`.
- R1b-m2: four checks fail, including "the commit holds every path" and "each file of the spec committed with its
  bytes". This kill comes from behaviour.
- R2b: the seeded-ignore row fails 9 checks. The mutant exits 0, prints `committed`/`pushed main`/`bound`, writes the
  root record and changes the target's git directory.
- R3b-m1: a `TypeError: 'NoneType' object is not subscriptable` from `_companion_branch` propagates out of `main` at
  the row's call phase.
- R3b-m2: 5 checks fail: exit 3, `committed` alone on standard output, the origin's `main` as it was, and standard
  error naming the companion on no branch and the kept commit. The mutant exits 0 and prints `pushed main`.
- R3b-m3: one check fails, "standard error names the companion on no branch". The mutant exits 3 and keeps the
  commit; standard error says `invalid refspec 'HEAD:refs/heads/'`.

R3b judgement: the TypeError is an acceptable kill. Design § CLI "Exit statuses" allows no traceback (1: "each
problem on standard error with no traceback"; 3: "standard error names the failed step"), and AC-3.1 requires "a
status of its own". R3b-m1 ends `companion commit` in an uncaught exception, so it breaks the contract the row
asserts. The kill does not depend on the crash: the two non-crashing variants are killed by the row's checks.
Observation: R3b-m3 meets AC-3.1's literal text (commit kept, exit 3). Its kill comes from the row pinning D7
step 6's no-branch message, which is stricter than the AC.

## Step 3: vacuity and weakening: FAILED-TO-REFUTE

`git diff 9f937b6..bb937ac -- src/payload/test test` touches one file.

- Removed lines: four module-docstring lines, each re-added reflowed with the new seams.
- Added lines matching `skip|xfail|pytest\.mark|deselect|importorskip|assert True|# *assert`: none (grep exit 1).
- Three test functions were added. The file went from 61 to 64 items, all run on win32.
- No assertion was removed or relaxed.
- Each new row fails on its mutant above. The batch row asserts its precondition (`argument_size(expected) > budget`),
  and the ignore row asserts that its companion holds no `.gitignore`.

The merge: `git diff --stat bb937ac..1bf09d6 -- src/payload/test/test_install_mode_companion.py` prints nothing. In
`test/test_companion_texts.py`, one comment was extended, and `RULE_8_TEXT`'s Part 2.2 row changed from "items 1, 2,
4, 5: ... `.secrets.baseline`, `scripts/setup-hooks.sh`" to "items 1, 2, 4: ... `.secrets.baseline`".

- The trunk changed exactly that line of Rule 8: `git diff -U0 678a13c..32b910c -- prompts/setup-claude.txt` has one
  hunk in Rule 8, `@@ -344 +344 @@`.
- `git show 32b910c:prompts/setup-claude.txt` line 344 is the new row.
- The branch's change to that file against 32b910c starts at old line 366 with three context lines, and Rule 9 is
  added at 369. Lines 1-368, which hold Rule 8 from line 308, are therefore the trunk's.

So the merge's test change follows the trunk's Rule 8 wording and nothing else.

## Step 5: coverage of the R-id lines (branch coverage)

From `reverify-03-green`: `install_mode.py` has 1196 statements, 184 missed, 290 branches, 35 partial. Compared with
iteration 02's 189 missed lines, exactly 1235, 1899, 1900, 1918 and 1919 now run, and the rest of the list is
unchanged.

Every line iteration 01 or 02 named under an R-id now runs: 1886 (R1), 1426-1427 (R2), 1291 (R3), 1918-1919 (R1b),
1899-1900 (R2b) and 1235 (R3b). None is in the Missing column, and no partial arc starts at 1234, 1290, 1885, 1896,
1898 or 1917.

Partial arcs in the R-id functions:

- `1922->exit`, `_batches` given no paths: this cannot be reached from the product. `listed_paths` has one call
  (line 2093), with `plan.commit_candidates()`, which always holds `.gitignore` and `.gitattributes`. It carries no
  criterion.
- `1905->1904`, `write_into_companion` for a runtime file the companion already holds with its bytes (`copy=False`):
  this is not an R-id item. Not judged, because the dispatch excludes a fresh pass.

The other partial arcs (643->645, 1525->exit, 1623->1621, 1657->1666, 2016->2015, 2019->2018) and the other unexecuted
lines lie outside the R-id items: not judged.

## Tree

After each restore (exit 0), `git diff --stat -- src test` printed nothing; each capture records this on its
`restored=done` line. Final state:

- `git diff --stat -- src test` prints nothing (exit 0).
- `git status --porcelain --untracked-files=all` lists only the eight `evidence/verify/reverify-03-*.txt` captures and
  this report.
- HEAD is 1bf09d6 and nothing was committed. `.coverage` is absent, `tmp/` is empty (driver and patches removed), and
  `.kiro/` was not touched.
- The working copy of `install_mode.py` is now LF (`git ls-files --eol`: `i/lf w/lf`). It was `w/crlf` before the
  first restore, and the prescribed `core.autocrlf=false` checkout writes the index's LF. git reports no change.

Verdict: VERIFIED
