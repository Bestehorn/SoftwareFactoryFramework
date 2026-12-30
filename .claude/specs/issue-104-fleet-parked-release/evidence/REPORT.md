# Evidence report — issue #104 (PR #212)

The fix: `Phase: PARKED` with a valid `PARKED_ON:` releases a turn only for a `MODE: SINGLE_ISSUE_FLEET` run whose
session a live keeper's ownership record names; the fleet's host paths and one run-id function live in hooklib; all
four Stop gates, the stop-failure recorder and the supervisor ask the one release answer.

## Test-first, per wave

| Wave | Red (right reason) | Green |
|---|---|---|
| 1 — run-id routing, host paths | wave-1-red.txt: 30 failed | wave-1-green.txt: 1501 passed |
| 2 — ownership, release_kind, §5 contract | wave-2-red-hooklib.txt: 112 failed; wave-2-red-contract.txt: 12 failed | wave-2-green.txt: 1662 passed |
| 3 — the gates, stop-failure, supervisor, dispatch | wave-3-red-gates.txt: 6 failed; wave-3-red-verdict.txt: 37 failed | wave-3-green.txt: 1779 passed |

Every red capture fails on assertions or `DID NOT RAISE` only (`red_for_right_reason.py` OK; verifier V14).

## Whole suite

CI run 52822722932 on head 50d4fcb: completed, success, 9 of 9 jobs (verifier V1, `verify/full-suite.txt`). The
dispatcher-level rows of `test_session_verdict.py` (task F.1, the end-to-end check) ran in its `verify (tests)` job.

## Adversarial verification (`verify/REPORT-verifier.md`)

13 of 14 claims FAILED-TO-REFUTE, each wave's mutants killed (V2 to V11). F1 REFUTED: no test ran
`supervisor.scan`. Fixed in the VERIFY batch (DL-009), with the review lanes' findings:

- F1: `test_the_supervisor_scan_finishes_and_archives_a_parked_leg_its_live_keeper_owns` and its control; the
  reverted-call mutant now fails (1 failed, 133 passed), restored green 134 passed.
- test-architect B1 and C1: rows for a non-fleet MODE and a placeholder PARKED_ON with a valid record, in
  no-idle-wait, issue-loop and spec-stop; an `owned_parked_leg` mutant ignoring both fails exactly those 16 rows.
- standards STD-V-B1: named arguments at the listed product and test sites (400 passed before and after).
- security C1: `default_host_root` refuses a non-absolute home; `test_a_relative_home_leaves_no_host_root` red
  (3 failed, DID NOT RAISE), then green; the verifier's mutant MH kills it (V6).
- After the batch: `verify/fix-01-green.txt` over the seven affected files; lint and types 3 passed, 0 failed.

## Review lanes at VERIFY

security READY; standards NOT-READY (STD-V-B1, fixed); test-architect NOT-READY (B1, fixed). The one remaining note,
standards C1 (a commit subject over 72 characters), needs a force-push to change and is left as is.

## Residuals

K4 #113's harness scenario; K1 #107 and K2 #110 write the record and heartbeat; G1 #106; the resume-request path
(findings-ledger row of 2026-12-30).
