# Adversarial verification — issue #92, PR 152

Tree under test: `issue-92-follow-landed-update` at `a048f2fdd31dc5c1d1590be972a24aa64da69387`, which is both the
worktree HEAD and the CI run's `head_sha`. Every mutation ran in a private clone of that SHA (`tmp/issue92-verify-tree`
of the main checkout, byte-identical to the worktree over all 2458 tracked files, deleted afterwards), because the
review lanes read the worktree in parallel. The worktree was only written in this `evidence/verify/` directory.

## Results

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| V1 | The whole suite is green on the pushed SHA | `github_wrapper.py wait-run`, `get-jobs`, `ci grep` on run 51439914862 | FAILED-TO-REFUTE: `success`, 7 of 7 jobs `success`, `6587 passed`, nothing failed or skipped | full-suite.txt |
| V2 | The T1 rows fail without the hooklib behaviour | `run_tests.py src/hooks/tests/test_framework_follow.py -k <the 16 T1 rows>`, once per mutant | FAILED-TO-REFUTE: 11 of 11 behaviour mutants killed; restored, `62 passed` | mutant-wave-1.txt |
| V3 | The T3 and T4 rows and the restated stop-gates row fail without the gate behaviour | `run_tests.py <follow, stop_gates, e2e modules> -k <T3 rows, freshness row, e2e module>` | FAILED-TO-REFUTE: 7 of 7 killed; restored, `28 passed` | mutant-wave-2.txt |
| V4 | The T7 rows fail without their text phrase | `run_tests.py test/test_framework_follow_texts.py` | FAILED-TO-REFUTE: 5 of 5 killed; restored, `21 passed` | mutant-wave-3.txt |
| V5 | No vacuous or dodged test | Grep of the four changed test modules; review of the assertions | FAILED-TO-REFUTE | none |
| V6 | Each red capture fails for the right reason | Grep of `evidence/red/wave-{1,2,3}.txt` | FAILED-TO-REFUTE | evidence/red/ |
| V7 | Every AC and UB clause has a falsifiable row | Design mapping, checked against the mutant kills | FAILED-TO-REFUTE | mutant-wave-*.txt |
| V8 | Some test exercises every new or changed line | CI `term-missing` coverage, plus line-hit probes over `run_tests.py src/hooks/tests` | **REFUTED**: R1 to R5 | full-suite.txt, coverage-probes-hook-suite.txt |
| V9 | No toolchain path is touched | `git diff origin/main --name-only -- <the toolchain paths>` | FAILED-TO-REFUTE: no output; origin/main `222cbef` is the merge base | none |

## Mutants (V2 to V4): what was changed, and how many rows failed

- Wave 1, `src/hooks/hooklib.py`: W1-1 `trunk_key > local_key` became `>=` (3 rows); W1-2 N read by its first digit
  (18); W1-3 the contract-change test `!=` became `>` (1); W1-4 a non-ancestor HEAD answered FOLLOW (3); W1-5
  `--untracked-files=no` (4); W1-6 the live window took `max` as `min` (3); W1-7 the parked test took `all` as `any`
  (9); W1-8 no marker in the cache key (1); W1-9 the session's own spec state not excluded (1); W1-11 the UB-2
  contract rule dropped (3); W1-12 the batch parsed by newline, not by size (21).
- W1-10 `BLOCKED_PATH_LIMIT = 1` SURVIVED (`62 passed`). This refutes nothing: AC-4.2 caps the paths at
  "`BLOCKED_PATH_LIMIT`", and that still holds. But `blocked_beyond_the_path_limit` builds its oracle from
  `lib.BLOCKED_PATH_LIMIT`, so no test pins design D3's value of 10.
- Wave 2: W2-1 HOLD no longer only logged (2 rows, e2e HOLD among them); W2-2 the acknowledgement keyed on the
  contract (10); W2-3 no AWAITING_USER instruction (3, e2e BLOCKED among them); W2-4 the loop gate's main-checkout
  guard removed (1); W2-5 no auto-acknowledgement at the cap (3); W2-6 the session start's main-checkout guard removed
  (1); W2-7 the CONTRACT_VERSION lag never printed (2, e2e HOLD among them).
- Wave 3, one phrase each: `keep-git-clean.md` P2, the update.txt step 9 lag clause, the MIGRATION.md D2 sentence,
  the Kiro loop-gate sentence, and the Claude orchestrator's fast-forward stripped out of D5's form. Each failed exactly
  its own row.
- Every kill is an `AssertionError`. None is a collection or import error.

## V5, V6 and V7

- **V5.** The four changed test modules hold no `skip`, `xfail`, `importorskip`, deselection or commented-out test,
  and no pytest config changed. Every row asserts. The one restated `test_stop_gates.py` expectation is stricter than
  the old one.
- **V6, the red captures.**
  - wave-1: `58 failed, 1123 passed`. Every failure is an `AssertionError` on `assert hasattr(lib, ...)`, which is the
    tasks.md convention, and none fails to collect. V2's kills show that these rows also test behaviour.
  - wave-2: `23 failed, 1185 passed`. Every failure is an `AssertionError` on the gates' or the e2e output, which
    still printed the old `merge --ff-only origin/main` texts.
  - wave-3: `21 failed, 1505 passed`. Every failure is an `AssertionError` that names the missing or the old phrase.
- **V7.** Each requirement has a row that a mutant made fail: AC-1.1 to AC-1.5 (W1-1, W1-2, W1-12); AC-2.1 and
  AC-4.1 to AC-4.3 (W1-4, W1-5); AC-2.2, AC-2.3 (W2-2, W2-3); AC-2.4, AC-2.5 (W3-1, W3-5); AC-3.1 (W1-3); AC-3.2 to
  AC-3.5 (W1-6, W1-7, W1-9); AC-3.6 (W2-1); AC-3.7 (W3-3); AC-4.4 (W2-3 and its own row); AC-5.1 (the Kiro e2e and
  AST rows); AC-5.2 (W2-7); AC-5.3 (W3-2); AC-6.1 (V1); UB-2 (W1-11); UB-3 (W1-8); UB-4 (W2-5); Glossary "Checkout"
  (W2-4, W2-6). UB-1 and UB-5 are pinned rows that passed red, as tasks.md specifies.

## Refutations (V8): the failing evidence

The CI coverage of run 51439914862, job `verify (tests)`, lists these lines as missed:

- `src/hooks/hooklib.py 1210 85 93% … 730-731, … 796, … 822, … 877-878, … 1042, 1044, 1046, 1078-1079, 1195-1196,
  1202, 1205-1206, 1373 …`
- `src/hooks/gate_reinject.py 87 6 93% 225-233`

Child processes run outside coverage, so I put a line-hit probe on each of these changed lines and ran the hook suite:
`1208 passed`. The control probes recorded hits both in-process and in child processes. L796 recorded 6 hits in e2e
children, so the e2e exercises it. These probes recorded no hit at all:
`L731, L822, L878, L1042, L1044, L1046, L1079, L1196, L1202, L1206, L1373, R236`.

- **R1 (AC-4.3).** In hooklib, lines 730-731 of `_git_bytes` turn git failing to start, or timing out, into
  GitCallError. Design D3 says that "git failing to start gives UNCHECKED". No test covers this; the only tested path
  is the exit status of 128 that the recorder forces.
- **R2 (AC-1.4).** No test covers 822, where `_batch_answers` stops on short output, or 877-878, where
  `framework_stale` treats a cat-file call that cannot run as no answers.
- **R3 (UB-3).** No test covers three of the `_cached_answer` misses: 1042, a result without exactly the six fields;
  1044, a field that is not a string; 1046, a `contract_change` that is not a boolean. Design D8 says that "anything
  else is a miss". 1078-1079, a cache file that is not JSON, is not covered either. The only miss under test is the
  old-form entry, whose key does not match.
- **R4 (AC-3.3).** No test covers 1202, a `last_heartbeat` that is absent or not a string; 1205-1206, one that cannot
  be parsed (design D4: "an unparseable value counts as absent"); or 1195-1196, a state file whose mtime cannot be read.
- **R5 (AC-5.2, design D6).** No test covers `gate_reinject` line 236, the `UNREGISTERED_SINGLETON` log line that now
  carries `{framework.log}` (its statement starts at 233). No test covers hooklib 1373, where
  `framework_follow_lines` raises for an unknown verdict.

## The end-to-end check in CI

`verify (tests)` runs `run_checks.py --group tests`: `6587 passed`, `CHECK SUMMARY - 2 passed, 0 failed, 0 skipped`,
no skipped row. `test_framework_follow_e2e.py` has 354 statements, 0 missed: every e2e row ran and passed.

## The tree

Never mutated: `git diff --quiet` exits 0 at HEAD `a048f2f`. `git status --porcelain` lists only this directory and
four `review/*/verify-01.md` files that the review lanes wrote during this run. The clone, driver, probe file and logs
in the main checkout's `tmp/` are deleted.

REFUTED R1 R2 R3 R4 R5
