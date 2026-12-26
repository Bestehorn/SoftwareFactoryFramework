# Test architect — design iteration 01, issue #102

### B1 — `World`'s pin and every row writing the key fail today on `ConfigError`, not an assertion
Severity: B
Location: design.md § Testing Strategy (Unit, example-based); § Correctness Properties AC-1.2
Defect: today's `load_settings` refuses `delivery.steward.batches_in_flight` as an unknown key (`framework_settings._member_problems`), so an unconditional pin errors every `World` row, and AC-1.2's framework-form `0`/`-1` cases pass today because that refusal names the key.
Material-because: AC-4.1 — its existing rows cannot pass in the red run, and no new row's red shows its own oracle (#100 tasks.md "Red on an assertion").
Proposed-edit: replace "`World` writes `batches_in_flight: 1` beside `retry_culprit_once: False` unless a row sets it, so every existing row keeps its meaning and proves AC-4.1" with "`World` writes `batches_in_flight: 1` beside `retry_culprit_once: False`, unless a row sets it, only while `ms.STEWARD_DEFAULTS` holds the key, so every existing row runs green today and at 1 once the key exists, proving AC-4.1. A row that writes the key, or reads a name or field this change adds, first asserts it exists, as `require_exempt_setting` does".

### B2 — AC-1.5's solo-train clause has no row that fails without it
Severity: B
Location: design.md § Correctness Properties, AC-1.5/AC-4.2 row, second case
Defect: the solo train's PR still carries `queue-retried`, so `_choose` passes it over as a waiting retry whether or not it leaves out the PRs a solo train lists.
Material-because: AC-1.5 — a PR whose retried label is removed while its solo train runs (as `test_a_failed_solo_retry_drops_the_pr_whatever_its_labels` does) is built into a stacked batch too: one PR in two trains, its solo verdict able to drop it after it landed (wrong-behaviour).
Proposed-edit: replace "the next tick, all pending, builds no second solo train and PR 2 keeps" with "the retried label then removed from PR 1, the next tick, all pending, builds no second solo train, lists PR 1 in no train but its solo train, and PR 2 keeps".

### B3 — The setting-3 row's rebuild oracle is wrong for its moved-trunk case
Severity: B
Location: design.md § Correctness Properties, AC-3.1/AC-3.2/AC-3.3 row
Defect: with the trunk moved by `push_main` the lowest batch is abandoned unjudged, so PR 1 stays queued and a correct tick builds `#1` on the moved trunk with `#2` and `#3` above it, not "a batch of `#2` on the trunk".
Material-because: AC-3.2, AC-3.4 — a correct implementation fails the row; only one that blames or drops PR 1 on a moved trunk passes it (wrong-behaviour).
Proposed-edit: replace ": PRs 2 and 3 satisfy P2; the same tick builds a batch of `#2` on the trunk and stacks `#3` on it." with ": lowest red — PRs 2 and 3 satisfy P2 and the same tick builds `#2` on the trunk and stacks `#3` on it; trunk moved — PRs 1, 2 and 3 satisfy P2 and the same tick builds `#1` on the moved trunk, `#2` on it and `#3` on that."

### B4 — AC-4.4's row cannot fail against today's due test
Severity: B
Location: design.md § Correctness Properties, AC-2.7/AC-4.4/UB-8 row; § Acceptance Criteria Mapping AC-4.4
Defect: today's `_landing_due` holds a solo PR until every ordinary batch in flight finishes; `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` has only the batch on the solo's base in flight, so it passes under both rules.
Material-because: AC-4.4 — under the old rule a pending batch stacked above keeps the solo PR undue, `wait-landed` never nudges its tick, and no row fails (wrong-behaviour).
Proposed-edit: replace "The solo case is `test_wait_landed_does_not_nudge_for_a_waiting_solo_train`." with "The solo case: that row, and setting 2, `batch_size` 1, PR 1 seeded on its retry, PRs 2 and 3: the solo and the lower `#2` green, the upper `#3` pending, `wait_landed` for PR 1 dispatches one tick."; the mapping's AC-4.4 row adds `test_wait_landed_waits_for_the_batch_below`.

### C1 — AC-1.4's "no other record" has no oracle
Severity: C. `World` keeps one CI clone and `ms.Git` across ticks. Proposed-edit: the AC-1.4 row appends "(the trailer half; 'no other record' is D2's constraint, held by review)".

### C2 — AC-2.5's "no solo train" clause has no row
Severity: C. Proposed-edit: the AC-2.5 row seeds PR 4 on its retry (solo green beside the lower batch) and asserts its solo branch and `queue-retried` stay after the interrupted tick.

### C3 — AC-2.7's free-slot clause has no full-stack case
Severity: C. Proposed-edit: the AC-2.7 row appends "Two batches pending, PR 5 queued and eligible: `wait_landed` for PR 5 dispatches no tick."

### C4 — AC-3.3's "queue times" is unobservable
Severity: C. `FakeHost` records no label removal, so removing and re-adding `queue` passes P2. Proposed-edit: P2 also asserts no `pr_remove_label` of `queue` for those PRs, recorded in `FakeHost.calls`.

### D1 — wrong id
Severity: D. Proposed-edit: delete ", AC-3.4" from the "**AC-2.3, AC-3.4**" row.

## Coverage

Red today as specified: A assertion; E `ConfigError` (B1); G green, pins today; F forge job only.

| Criterion | Test | Red | Status |
|---|---|---|---|
| AC-1.1 | `test_the_steward_defaults_are_the_schemas`; settings schema rows | A | COVERED |
| AC-1.2 | `test_a_batches_in_flight_below_one_is_refused` | G framework, A legacy | COVERED |
| AC-1.3 | `test_a_tick_fills_every_free_slot_with_a_stacked_batch` | E | COVERED |
| AC-1.4 | same | E | COVERED (C1) |
| AC-1.5 | `test_a_pr_in_flight_is_not_planned_again` | E | GAP (B2) |
| AC-1.6 | `test_a_pr_overlapping_the_stack_waits` | E | COVERED |
| AC-1.7 | `test_a_dependency_in_the_stack_counts_as_ahead` | E | COVERED |
| AC-2.1 | `test_two_stacked_batches_land_in_one_tick` | E | COVERED |
| AC-2.2 | same | E | COVERED |
| AC-2.3 | `test_a_stacked_batch_waits_for_the_batch_below` | E | COVERED |
| AC-2.4 | P1; `test_the_landed_commit_is_exactly_the_tested_train` | E | COVERED |
| AC-2.5 | `test_an_incomplete_landing_holds_the_stack` | E | COVERED (C2) |
| AC-2.6 | AC-2.1 and AC-2.5 rows | E | COVERED |
| AC-2.7 | `test_wait_landed_waits_for_the_batch_below` | E | COVERED (C3) |
| AC-2.8 | `test_status_names_each_batch_base` | E | COVERED |
| AC-3.1 | partial-landing row; setting-3 row | E | COVERED |
| AC-3.2 | setting-3 row, moved trunk | E | GAP (B3) |
| AC-3.3 | P2 | E | COVERED (C4) |
| AC-3.4 | `test_a_partial_landing_rebuilds_the_stacked_batch` | E | COVERED |
| AC-4.1 | existing rows at 1 | E | COVERED |
| AC-4.2 | `test_a_solo_train_takes_no_slot`; AC-1.5 row | E | COVERED |
| AC-4.3 | `test_a_solo_train_waits_only_for_the_batch_on_its_base` | E | COVERED |
| AC-4.4 | `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` | G, both rules | GAP (B4) |
| AC-5.1 | AC-2.1 row | E | COVERED |
| AC-5.2 | partial-landing row | E | COVERED |
| AC-5.3 | `test_two_stacked_batches_land` (batch_size 1, setting 2: two one-train batches) | F | COVERED |
| AC-5.4 | `test_the_forge_job_runs_beside_verify`, `test_the_forge_path_collects_every_forge_test` | G | COVERED |
| UB-1 | P1; landed-commit row | E | COVERED |
| UB-2 | the four red-train and cut rows | E | COVERED |
| UB-3 | #100 solo rows at 1 | E | COVERED |
| UB-4 | interrupted landing and culprit rows; AC-2.5 row | E | COVERED |
| UB-5 | same-second rows; AC-1.3 ids | E, G | COVERED |
| UB-6 | settings rows (schema order checked); texts suite | A | COVERED |
| UB-7 | `test_serial_mode_tests_one_pr_at_a_time`; AC-1.3 serial case | E | COVERED |
| UB-8 | AC-2.7 row; wait-landed rows | E | COVERED |
| UB-9 | `test_status_lists_a_batch_and_a_solo_train_in_flight`; AC-2.8 row | E | COVERED |
| UB-10 | command rows | E | COVERED |
| UB-11 | `MarkingHost` rows | E | COVERED |
| UB-12 | `test_a_batch_lands_past_a_failing_pr` at 1; `test_no_workflow_has_run`; `own_repository_problems` | F, G | COVERED |

COVERED 36, GAP 3. After B1, every E is A (new rows) or G (existing rows).

Verdict: NOT-READY
A=0 B=4 C=4 D=1
