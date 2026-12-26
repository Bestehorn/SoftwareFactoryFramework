# Test architect — tasks iteration 01

## Findings

No A or B finding. Every criterion and UB clause is in a TEST task's `Validates:`. Each TEST task comes before its
paired IMPL task, and the tasks of each wave own disjoint files. The wave-3 forge test has no IMPL and is judged only
by CI's `forge` job. The coverage table in tasks.md matches the design's mapping.

### TA-TC1 — T-2.1 restates some Correctness Properties oracles and not the ones iterations 02 and 03 added
Severity: C
Location: tasks.md § Wave 2, T-2.1
Defect: T-2.1 restates the parametrizations of the waits row and the deterministic row. It does not restate four oracles. The AC-3.1 row is missing `retry_culprit_once` true, its `failure`/`cancelled` cases, the `push_main` move and the hand-removed `queue-retried`. The waits row is missing the `ms.utcnow` patch and the second `("ci", <solo branch>)` call. The wait-landed row is missing the zero landing grace. The preamble carries them all by id. But a reader of the task alone would write the AC-3.1 row at `World`'s default `retry_culprit_once` false. There its `failure` case passes on a steward that lacks D7's `not solo`, since `allowed` is false either way.
Material-because: none (a clarification: the preamble, "with the cases Correctness Properties gives the same ids", binds them).
Proposed-edit: replace "`test_a_failed_solo_retry_drops_the_pr_whatever_its_labels` (AC-3.1)" with "`test_a_failed_solo_retry_drops_the_pr_whatever_its_labels`, `retry_culprit_once` true, over `failure` and `cancelled`, the trunk moved by `push_main` and `queue-retried` removed by hand (AC-3.1)". After "over `success`, `failure` and `missing`" insert " (`ms.utcnow` patched past `dispatch_grace_minutes`; for `missing`, a second `("ci", <solo branch>)` call)". After "`test_wait_landed_does_not_nudge_for_a_waiting_solo_train`" insert " (`landing_grace_minutes` 0, `eval_seconds=0`)".

### TA-TC2 — three settings rows go red on the accessor's unknown-key error, not on an assertion
Severity: C
Location: tasks.md § Wave 1, T-1.2; Conventions "Red on an assertion"
Defect: Once `TODAYS_STEWARD_DEFAULTS` holds the new key, three rows of `test_framework_settings.py` read `settings.value(key=...)` for every key of `TODAYS_DEFAULTS`: `test_nested_files_and_comments_are_read`, `test_migrate_keeps_every_resolved_value_and_the_token` and `test_migrate_without_a_gitlab_token_moves_the_delivery_file`. Today's `framework_settings._schema_key` then raises `SettingsError` ("unknown key") before those rows reach an assertion. The convention says every red fails on an assertion.
Material-because: none (the reason is right, because today's schema does not know the key, and the wave capture still holds assertion failures, so `red_for_right_reason.py` accepts it).
Proposed-edit: append to T-1.2: "The rows that read every key through `Settings.value` (`test_nested_files_and_comments_are_read` and the two `test_migrate_*` rows that compare every resolved value) fail in red on the accessor's unknown-key `SettingsError`, which is the right reason."

### TA-TC3 — wave 2's red line overstates which AC-2.4 cases fail today
Severity: C
Location: tasks.md § Wave 2, Red; T-2.1, `test_a_retried_pr_must_be_eligible_for_its_solo_train`
Defect: Today's `plan` sends a retried PR down the batch path. There `eligibility` refuses red PR CI (`reject` removes `queue` and `queue-retried`) and waits on the hold label, and `build` refuses a conflict with `queue-conflict`. So those three cases pass in red. Only the `Depends-on: #1` case fails: today `ahead` holds PR 1, so PR 2 joins PR 1's batch.
Material-because: none (the three cases still fail on a solo path that skips these checks; only the red expectation is imprecise).
Proposed-edit: after "the errored row on its last phrase" insert "; the AC-2.4 row's red-CI, hold and conflict cases pass, because today's batch path judges them the same way, and its `Depends-on` case fails".

### TA-TD1 — "AC-1.5's six entries"
Severity: D
Location: tasks.md § Wave 1, T-1.1
Defect: AC-1.5 names three refusals; the six entries come from the Correctness Properties row for AC-1.5.
Proposed-edit: "over the six entries Correctness Properties gives AC-1.5".

## Coverage

| Criterion | TEST task (row) | Red today | Status |
|---|---|---|---|
| AC-1.1 | T-1.1 part-by-part examples (`ntpath.normcase` too), Hypothesis property | `hasattr` | COVERED |
| AC-1.2 | T-1.1, T-1.2 default literals | literal differs (TA-TC2) | COVERED |
| AC-1.3 | T-1.1 append-only row | one train, not two | COVERED |
| AC-1.4 | T-1.1 only-exempt row | PR 2 deferred | COVERED |
| AC-1.5 | T-1.1 refused-entry rows | `STEWARD_DEFAULTS` guard | COVERED |
| AC-1.6 | T-1.1 configured-set row | `STEWARD_DEFAULTS` guard | COVERED |
| AC-2.1 | T-2.1 retried-alone row; T-3.1 | comment phrase | COVERED |
| AC-2.2 | T-2.1 retried-alone row; T-3.1 | no solo train | COVERED |
| AC-2.3 | T-2.1 one-solo row (with the hold case) | no solo train | COVERED |
| AC-2.4 | T-2.1 eligibility row | `Depends-on` case (TA-TC3) | COVERED |
| AC-2.5 | T-2.1 waits row (`success`/`failure`/`missing`), wait-landed row | no solo train | COVERED |
| AC-2.6 | T-2.1 deterministic, flaky-beside rows; T-3.1 | no solo train | COVERED |
| AC-2.7 | T-2.1 flaky-lands row | no solo train | COVERED |
| AC-2.8 | T-2.1 flaky-beside, interrupted-pass rows | no solo train | COVERED |
| AC-3.1 | T-2.1 whatever-labels row, deterministic row; T-3.1 | no solo train | COVERED |
| AC-3.2 | T-2.1 deterministic row (both hosts), errored row; T-3.1 | no solo train; last phrase | COVERED |
| AC-4.1 | T-2.1 deterministic row | no solo train | COVERED |
| AC-4.2 | T-2.1 the two flaky rows | no solo train | COVERED |
| AC-4.3 | T-1.1 append-only row | one train, not two | COVERED |
| AC-5.1 | T-3.1, CI `forge` job only | not run locally | COVERED |
| AC-5.2 | T-3.1; T-3.2 forge-job and collection rows | pass (pins) | COVERED |
| AC-5.3 | T-3.2 `TOKEN_PERMISSIONS` | today's token table | COVERED |
| UB-1 | T-2.1 existing red-train rows | pass | COVERED |
| UB-2 | T-2.1 existing tested-train, moved-trunk rows | pass | COVERED |
| UB-3 | T-1.1 overlapping row | pass | COVERED |
| UB-4 | T-2.1 existing rows, the dequeue row's hold parameter | pass | COVERED |
| UB-5 | T-2.1 existing interrupted rows, the solo row | solo row: no solo train | COVERED |
| UB-6 | T-1.1, T-1.2 settings literals | literal differs | COVERED |
| UB-7 | T-2.1 serial row | pass | COVERED |
| UB-8 | T-2.1 wait-landed rows | new row: no solo train | COVERED |
| UB-9 | T-2.1 `MarkingHost` rows | pass | COVERED |
| UB-10 | T-2.1 existing rows, `status --json`, `dequeue` | status row: no solo train | COVERED |
| UB-11 | T-3.2 `ast` row; `test_no_workflow_has_run` (CI) | pass | COVERED |

A: 0, B: 0, C: 3, D: 1
Verdict: READY
