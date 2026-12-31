# Adversarial verification, iteration 01 — issue 174 (HEAD 5c0d49b)

Captures: `evidence/verify/` (each holds the mutant's diff, the exact command and its complete output). Every
mutant ran through `scripts/run_tests.py` against the named files and was restored with `git checkout --`.

## Step 1 — whole-suite verdict

No CI run exists: `git ls-remote --heads origin issue-174-companion-work-products` printed no ref (exit 0,
`full-suite.txt`). Per the dispatch the suite was not run locally; the whole-suite verdict is the PR's CI run.
Restored-tree runs: the paired unit files 397 passed (`coverage-of-the-change.txt`; exit 1 is only the src-wide
`fail-under=80` gate of a four-file run), the companion end-to-end check 7 passed (`restored-e2e-companion.txt`).

## Steps 2 and 5 — mutants and coverage

| Id | Claim (mutant) | Tests run | Result | Capture |
|---|---|---|---|---|
| W1-M1 | AC-2.2: `gate_tdd` judges the rooted spec (root candidate dropped) | test_tdd_gate -k rooted | 3 failed — FAILED-TO-REFUTE | mutant-wave-1-m1 |
| W1-M2 | AC-2.2: `gate_spec_stop` same | test_stop_gates -k rooted | 3 failed — FAILED-TO-REFUTE | mutant-wave-1-m2 |
| W1-M3 | AC-1.2: `write_root_record` skips `refuse_root` | test_framework_settings writer rows | 17 failed — FAILED-TO-REFUTE | mutant-wave-1-m3 |
| W1-M4 | AC-3.2: work-issue Step 5 "nothing is added or committed" removed | test_companion_texts | 1 failed — FAILED-TO-REFUTE | mutant-wave-1-m4 |
| W2-M1 | AC-1.3/UB-2: `show` exits 0 unbound | -k test_show_ | 1 failed — FAILED-TO-REFUTE | mutant-wave-2-m1 |
| W2-M2 | AC-3.1: `_push` prints `pushed` without pushing | commit tests | 2 failed — FAILED-TO-REFUTE | mutant-wave-2-m2 |
| W2-M3 | AC-4.1: commit writes no `target.json` | commit tests | 4 failed — FAILED-TO-REFUTE | mutant-wave-2-m3 |
| W2-M4 | AC-4.1: target URL keeps user information | -k test_commit_records | 2 failed — FAILED-TO-REFUTE | mutant-wave-2-m4 |
| W2-M5 | D7 step 3: no merge-in-progress refusal | one test | 1 failed — FAILED-TO-REFUTE | mutant-wave-2-m5 |
| W2-M6 | AC-3.1: stopped merge not aborted | one test | 1 failed — FAILED-TO-REFUTE | mutant-wave-2-m6 |
| W2-M7 | AC-2.3: `commit -F -` without `-- <paths>` | two tests | 2 failed — FAILED-TO-REFUTE | mutant-wave-2-m7 |
| W2-M8 | AC-4.2: same-record check of the target dropped | -k test_commit_refuses_a_target_checkout | 1 failed — FAILED-TO-REFUTE | mutant-wave-2-m8 |
| W2-M9 | D5: lock never taken | one test | 1 failed — FAILED-TO-REFUTE | mutant-wave-2-m9 |
| W2-M10 | AC-3.1 "IF ... the push fails": a failed push taken as pushed | whole companion file; e2e | 57 passed; 7 passed — **REFUTED (R3)** | mutant-wave-2-m10, -m10-e2e |
| W3-M1 | UB-1: bind skips the mode refusal | one row | 1 failed — FAILED-TO-REFUTE | mutant-wave-3-m1 |
| W3-M2 | AC-5.1: `copy_planned` read-back compare disabled | -k bind | 34 passed — **REFUTED (R1)** | mutant-wave-3-m2 |
| W3-M3 | AC-1.2: deletes before the record | one test | 1 failed — FAILED-TO-REFUTE | mutant-wave-3-m3 |
| W3-M4 | AC-4.1: bind writes no `target.json` | two tests | 2 failed — FAILED-TO-REFUTE | mutant-wave-3-m4 |
| W3-M5 | AC-5.2: other bytes treated as a copy | one test | 1 failed — FAILED-TO-REFUTE | mutant-wave-3-m5 |
| W3-M7 | AC-1.4: containment judgement iterates no checkout | -k inside | 2 failed — FAILED-TO-REFUTE | mutant-wave-3-m7 |
| W3-M8 | AC-5.1: emptied directories not removed | -k test_bind_moves | 1 failed — FAILED-TO-REFUTE | mutant-wave-3-m8 |
| W3-M9 | AC-1.4: existing `.gitignore` not judged | ignore rows | 5 failed — FAILED-TO-REFUTE | mutant-wave-3-m9 |
| W3-M10 | AC-6.1/AC-5.1: bind deletes nothing (e2e) | e2e_companion.py | 2 failed — FAILED-TO-REFUTE | mutant-wave-3-m10-e2e |
| W3-M11 | AC-1.4 "cannot be held as usable by the root record": bind skips `_refuse_root` | -k bind | 34 passed — **REFUTED (R2)** | mutant-wave-3-m11 |

## Findings

**R1 — AC-5.1 ("present in the companion with the same bytes").** Mutant in `install_mode.copy_planned`:
`-    if _read_bytes(path=destination) != data:` / `+    if False:`. `python scripts/run_tests.py --workers 2
src/payload/test/test_install_mode_companion.py -k bind` → `34 passed in 246.71s (0:04:06)`, `exit=0`. Coverage:
the `CompanionCopyError` raise of `copy_planned` is unexecuted. Design D6 step 4 and the § Error handling row "A copy
whose read-back differs → exit 1 ... the target unchanged, no record" have no test. Also unexecuted for AC-5.1:
`_batches`' cut at `ARGUMENT_BUDGET` (a move whose paths exceed one batch).

**R2 — AC-1.4, bind side of "cannot be held as usable by the root record".** Mutant: the
`_collected(... _refuse_root(companion=companion))` line removed from `_companion_problems`. `-k bind` → `34 passed
in 190.92s (0:03:10)`, `exit=0`; coverage: `_refuse_root`'s `except FrameworkRootError` branch is unexecuted. The
branch is reachable: `_given_problem` refuses only a relative path and a part ending in a space or a period, while
`refuse_root` also refuses a non-ASCII root (`test_framework_settings.EXAMPLE_NON_ASCII` is one of the writer
property's refused examples). `_command_companion_bind` runs `write_into_companion` and `commit_and_push` before
`write_record`, so without the step-2 refusal such a bind commits and pushes into the companion before it fails,
where AC-1.4 requires it to change nothing; no bind test uses such a path. Also unexecuted for AC-1.4:
`write_into_companion`'s second ignore judgement after the seed.

**R3 — AC-3.1 "IF the merge or the push fails, THEN ... keep the commit and exit with a status of its own".**
Mutant in `_push`: `-    if not pushed.succeeded:` / `+    if False:`. Whole companion file → `57 passed in 434.97s
(0:07:14)`; `e2e_companion.py` → `7 passed in 96.81s`; both `exit=0`. Coverage: `_push`'s raise is unexecuted; the
exit-3 tests cover a stopped merge, a merge refused at its pre-merge check and an unreachable origin (fetch), never a
rejected push. Also unexecuted for AC-3.1: `_companion_branch`'s refusal (a commit in a companion on no branch).

Uncovered new lines serving no acceptance criterion (not refuted): `run_git`'s timeout and OS error,
`_open_lock`'s OS error, `read_message`'s unreadable, non-UTF-8 and empty file, the no-commit branch of
`_target_commit` and `_spec_move` (D8), `_unstaged`'s `MERGE_HEAD` branch, `_status_paths`' rename source,
`bind_plan`'s and `_judged`'s non-byte conflicts (D6 step 3), the bind's OS-error reads,
`framework_settings._record_target`'s OS error. No uncovered gate line is from this branch (`git blame`).

## Step 3 — vacuity scan: FAILED-TO-REFUTE

No skip, xfail, commented-out, deselected or assert-nothing test in the five new or extended test files. The e2e
`Sequence.run_all` records an `AssertionError` as a problem and every test reports it through `missing`/`stopped`;
W3-M10 shows the e2e fails loudly. Observation: `test_every_checkout_is_clean_after_the_work` reads
`final_statuses.get(place, "")`, so a checkout whose status the sequence did not record passes that test.

## Step 4 — red for the right reason: FAILED-TO-REFUTE

`evidence/red/wave-1.txt`: `hasattr` assertions (no `refuse_root`/`write_root_record`), gate exit-code assertions,
Rule 9 text assertions. `wave-2.txt`: 23 companion failures, each an `Outcome` assertion on exit 2 from argparse's
"invalid choice: 'companion'" or a `hasattr(LOCK_WAIT_SECONDS)` assertion. `wave-3.txt`: 34 failures on bind exit 2
("invalid choice: 'bind'"), the e2e 6 failed on the bind step. No import or collection error in any capture.

## Tree

Every mutation restored with `git checkout --`; after each run `git diff --stat` printed nothing and
`git status --porcelain` printed only the untracked `evidence/verify/`; HEAD 5c0d49b; `tmp/` not touched;
`.coverage` removed.

REFUTED R1 R2 R3
