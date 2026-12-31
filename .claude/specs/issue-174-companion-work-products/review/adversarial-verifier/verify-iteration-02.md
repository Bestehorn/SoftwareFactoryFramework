# Adversarial verification, iteration 02 — issue 174 (HEAD 9f937b6, delta)

Scope: iteration 01's R1 to R3 and its end-to-end observation, against 9f937b6 (test rows only:
`git diff --stat 5c0d49b..9f937b6 -- src/payload/scripts src/hooks` prints nothing). Each mutant was re-applied by
hand to the exact blob iteration 01 recorded (`c355583`, `8a098aa`, `8643f36`), run with `--workers 1`, and restored
with `git checkout --`. Captures: `evidence/verify/reverify-02-*.txt` (mutant diff, command, complete output).

## Step 1: whole suite

No CI run exists. `git ls-remote --heads origin issue-174-companion-work-products` prints no ref (exit 0), see
`reverify-02-full-suite.txt`. The dispatch said not to run the suite locally, so it was not run. CI verdict: pending.

## Step 2: mutants

| Id | Claim | Mutant | Command | Result | Capture |
|---|---|---|---|---|---|
| R1 | AC-5.1 same bytes | `copy_planned`: `if False:` for the read-back compare | `run_tests.py --workers 1 src/payload/test/test_install_mode_companion.py` | 1 failed, 60 passed: FAILED-TO-REFUTE | reverify-02-r1 |
| R2 | AC-1.4 root record | `_companion_problems`: `_refuse_root` line removed | same | 1 failed, 60 passed: FAILED-TO-REFUTE | reverify-02-r2 |
| R3 | AC-3.1 push fails | `_push`: `if False:` | same | 2 failed, 59 passed: FAILED-TO-REFUTE | reverify-02-r3 |
| E2E | AC-2.4 step 8 | `step_clean_trees` iterates `checkouts()[:-1]` | `run_tests.py --workers 1 test/e2e_installer/e2e_companion.py -o addopts=` | 1 failed, 6 passed: FAILED-TO-REFUTE | reverify-02-r4 |
| tree | restored | none | `--workers 1 --coverage` on the companion file | 61 passed; exit 1 is only the src-wide `fail-under=80` of a one-file run (68%) | reverify-02-green |
| tree | restored | none | the e2e command above | 7 passed, exit 0 | reverify-02-green-e2e |

## Step 2b: the new rows are not vacuous

- Read-back row (R1): the mutant also exits 1, and "the failure names the map" also holds on it (its
  `docs/forLLMConsumption.md was left` line names the map). The kill comes from seven state checks: the mutant
  printed `committed`/`pushed main`/`bound`, left a commit in the companion and its origin, staged paths, wrote the
  root record and changed both checkouts. The check "the map's copy written once, through the test's write" held on
  the mutant, which proves that the injected `write_atomically` reaches `_write`.
- Non-ASCII row (R2): the mutant also exits 1. The kill comes from `outcome.out == ""` (the mutant printed
  `copied`, `committed c009bdd`, `pushed main`) and from `assert_bind_refused`'s unchanged-state checks.
- Rejected-push rows (R3): the mutant exits 0, not 3, prints `pushed main` and says nothing on standard error. Four
  checks of each row fail (7 in the commit row, 8 in the bind row).
- E2E row: the failure names `target-b-companion` as unrecorded. Observation, not refuted: the expected set comes
  from `places.checkouts()`, the same tuple step 8 iterates. A checkout dropped from that six-entry fixture tuple
  would go undetected; no product path is involved.

## Step 3: vacuity and weakening: FAILED-TO-REFUTE

`git diff 5c0d49b..9f937b6 -- src/payload/test test` touches two files.

- Added lines matching `skip|xfail|pytest.mark|deselect|importorskip`: only the `tree_state(..., skipped=GIT_SKIPPED)`
  arguments (the `.git` exclusion of the snapshot that existing rows already use).
- Removed lines: three docstring lines in the unit file, and the body of the e2e row. The new body adds the
  recorded-set comparison and keeps the failure on a non-empty status. An empty `final_statuses` still fails,
  through the set mismatch.
- No assertion was removed or relaxed. The file went from 57 to 61 items, and all four new rows are collected and
  run on win32.

## Step 5: coverage of the change

Compared with iteration 01's `coverage-of-the-change.txt` (the product file is identical), three lines now run:
`install_mode.py` 1291 (`_push` raise), 1426-1427 (`_refuse_root` except) and 1886 (`copy_planned` raise).

Three items stay unexecuted. Iteration 01 named each under R1 to R3 as "Also unexecuted", and the rework (DL-033)
did not address them. Each was written by this branch (`git blame`):

**R1b: AC-5.1 ("present in the companion ... and committed").** The cut of `_batches` at `ARGUMENT_BUDGET`, lines
1918-1919 (6019277), is unexecuted. It is the batch boundary of `listed_paths`, D6 step 5's filter of the paths the
bind commits. It is reached once the moved paths exceed 8000 characters (a stage-1 install with many spec files).
Grep finds no test under `src/` or `test/` that names `_batches`, `listed_paths` or `ARGUMENT_BUDGET`. Any mutation
of the cut, such as dropping `yield batch`, survives.

**R2b: AC-1.4 ("holds a `.gitignore` under which ... are not ignored ... change nothing").** The re-judgement in
`write_into_companion` after the seed, lines 1899-1900 (6019277), is unexecuted. It is reachable with a companion
that has no `.gitignore` but tracks a probe path such as `config/framework.local.json`: step 2 judges only a
`.gitignore` that already exists, and git never reports a tracked path as ignored. No test names the "keeps the
seeded" refusal.

**R3b: AC-3.1 ("IF ... the push fails, THEN it SHALL keep the commit and exit with a status of its own").** The
raise in `_companion_branch`, line 1235 (5492a38), is unexecuted. It is reachable through `companion commit` in a
companion with a detached `HEAD`: `commit_and_push` commits, then `_integrate_and_push` calls `_companion_branch`,
which raises. The bind refuses this case at step 2 (`_refuse_no_branch`); the commit path has no earlier branch
check (`_branch_ref` is called only at `_target_ref`, `_companion_branch`, `_refuse_no_branch` and the bind's spec
judgement). No test names "on no branch, so nothing".

The other unexecuted `install_mode.py` lines are the ones iteration 01 listed as serving no acceptance criterion,
and none of them changed. None of the 11 unexecuted lines of the test file comes from 9f937b6 (`git blame`:
5492a38, 6019277).

## Tree

Every mutation was restored with `git checkout --`. After each restore, `git diff --stat -- src test` printed
nothing; each capture records this on its `restored=done` line. Final state:

- `git diff --stat -- src test` prints nothing.
- `git status --porcelain --untracked-files=all` lists only the seven new `evidence/verify/reverify-02-*.txt`
  captures and this report.
- `.coverage` removed; HEAD 9f937b6; nothing committed; `.kiro/` and `tmp/` not touched.

Verdict: REFUTED R1b R2b R3b
