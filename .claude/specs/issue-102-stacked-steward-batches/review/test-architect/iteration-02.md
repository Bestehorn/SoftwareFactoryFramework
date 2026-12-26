# Test architect — design iteration 02, issue #102

Iteration 01: B1 (the conditional `World` pin and the existence assertion), B2, B3, B4 (the solo case and its mapping
row), C1, C2, C3 and D1 are resolved as proposed. C4 is applied, but its fix site rests on a record that `FakeHost`
does not keep today (C1 below).

### B1 — At setting 1, no row checks AC-2.7's free slot when a lone solo train holds it
Severity: B
Location: design.md § D10 (third bullet); § Correctness Properties, AC-2.7/AC-4.4/UB-8 row
Defect: DL-010 makes the free slot exclude a solo train in flight at setting 1 (requirements.md Glossary). D10's
queued-PR test says only "the stack has a free slot", and no row puts a queued PR beside a lone solo train at 1. So an
`_landing_due` that counts `len(stack) < batches_in_flight` passes every listed row: neither
`test_no_nudge_for_a_pr_the_queue_would_not_take` nor the AC-2.7 cases has a solo train in flight.
Material-because: AC-2.7's free-slot clause at setting 1, and UB-8 and AC-4.1. At setting 1, `wait-landed` for a
queued PR would nudge a tick while a lone solo train runs, and D3 lets that tick plan nothing. Today `not batches`
nudges no tick there (regression).
Proposed-edit: D10's third bullet becomes "for a queued PR in no train: the stack has a free slot as D3's loop counts
it (at 1, a solo train in flight holds it) and `check` admits the PR (today: no batch in flight)." The
AC-2.7/AC-4.4/UB-8 row appends "At setting 1, PR 1 on its retry alone as a pending solo train and PR 2 queued and
eligible: `wait_landed` for PR 2 dispatches no tick."

### C1 — P2's queue-times oracle relies on a call record that `FakeHost` does not keep
Severity: C
Location: design.md § Correctness Properties P2; § Testing Strategy, test-side helpers
Defect: `FakeHost.pr_remove_label` changes the PR's labels but appends nothing to `FakeHost.calls`
(test_merge_steward.py `FakeHost`). Asserted as written, "`FakeHost.calls`, which records each `pr_remove_label`"
passes whatever the steward removes, so AC-3.3's "queue times" clause stays unobserved. Only
`test_dry_run_changes_nothing` compares `calls` whole, and it removes no label.
Proposed-edit: the test-side helpers gain "`FakeHost.pr_remove_label` appends `("remove-label", (number, label))` to
`calls`". In P2, "which records each `pr_remove_label`" becomes "which records each `pr_remove_label` through that
helper".

## Coverage

Red today as specified: A, red on an assertion; G, green today and guarding today's behaviour; F, forge job only.

| Criterion | Test | Red | Status |
|---|---|---|---|
| AC-1.1 | `test_the_steward_defaults_are_the_schemas`; settings schema rows | A | COVERED |
| AC-1.2 | `test_a_batches_in_flight_below_one_is_refused` | A | COVERED |
| AC-1.3 | `test_a_tick_fills_every_free_slot_with_a_stacked_batch` | A | COVERED |
| AC-1.4 | same (the trailer half) | A | COVERED |
| AC-1.5 | `test_a_pr_in_flight_is_not_planned_again` (retried label removed from the solo PR) | A | COVERED |
| AC-1.6 | `test_a_pr_overlapping_the_stack_waits` | A | COVERED |
| AC-1.7 | `test_a_dependency_in_the_stack_counts_as_ahead` | A | COVERED |
| AC-2.1 | `test_two_stacked_batches_land_in_one_tick` | A | COVERED |
| AC-2.2 | same | A | COVERED |
| AC-2.3 | `test_a_stacked_batch_waits_for_the_batch_below` | A | COVERED |
| AC-2.4 | P1; `test_the_landed_commit_is_exactly_the_tested_train` | A, G | COVERED |
| AC-2.5 | `test_an_incomplete_landing_holds_the_stack` (with PR 4's solo) | A | COVERED |
| AC-2.6 | AC-2.1 row (one deploy, the upper SHA); AC-2.5 row (none, then one) | A | COVERED |
| AC-2.7 | `test_wait_landed_waits_for_the_batch_below` | A | GAP (B1) |
| AC-2.8 | `test_status_names_each_batch_base` | A | COVERED |
| AC-3.1 | partial-landing row; setting-3 row | A | COVERED |
| AC-3.2 | setting-3 row, both cases | A | COVERED |
| AC-3.3 | P2 | A | COVERED (C1) |
| AC-3.4 | `test_a_partial_landing_rebuilds_the_stacked_batch`; setting-3 row | A | COVERED |
| AC-4.1 | existing rows at the `World` pin | G | COVERED |
| AC-4.2 | `test_a_solo_holds_the_slot_only_at_one` (settings 1 and 2); AC-1.5 row | A | COVERED |
| AC-4.3 | `test_a_solo_train_waits_only_for_the_batch_on_its_base` | A | COVERED |
| AC-4.4 | `test_wait_landed_waits_for_the_batch_below` solo case; `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` | A, G | COVERED |
| AC-5.1 | AC-2.1 row | A | COVERED |
| AC-5.2 | partial-landing row | A | COVERED |
| AC-5.3 | `test_two_stacked_batches_land` (`stacked_queue`) | F | COVERED |
| AC-5.4 | `test_the_forge_job_runs_beside_verify`, `test_the_forge_path_collects_every_forge_test` | G | COVERED |
| UB-1 | P1; landed-commit row | A, G | COVERED |
| UB-2 | the four red-train and cut rows | G | COVERED |
| UB-3 | #100 solo rows at the pin | G | COVERED |
| UB-4 | interrupted landing and culprit rows; AC-2.5 row | G, A | COVERED |
| UB-5 | same-second rows; AC-1.3 ids | G, A | COVERED |
| UB-6 | settings rows (key last); texts suite | A, G | COVERED |
| UB-7 | `test_serial_mode_tests_one_pr_at_a_time`; AC-1.3 serial case | G, A | COVERED |
| UB-8 | wait-landed rows; AC-2.7 row | G, A | COVERED |
| UB-9 | `test_status_lists_a_batch_and_a_solo_train_in_flight`; AC-2.8 row | G, A | COVERED |
| UB-10 | command rows | G | COVERED |
| UB-11 | `MarkingHost` rows | G, A | COVERED |
| UB-12 | `test_a_batch_lands_past_a_failing_pr` at 1; `test_no_workflow_has_run`; `own_repository_problems` | F, G | COVERED |

COVERED 38, GAP 1. The B1 case runs at the `World` pin: it is green today and fails an `_landing_due` that leaves the
solo train out of the slot count.

Verdict: NOT-READY
A=0 B=1 C=1 D=0
