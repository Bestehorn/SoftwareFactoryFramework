# Test architect — VERIFY iteration 01, issue #102

What holds against the implemented tests and captures:

- No skip, xfail or importorskip in the three test files (Grep: no match). No existing row changed an expectation. The
  diff rewrites only `World.__init__`'s steward line and `World.batch_trains`, which now reads `World.stack()` and
  keeps its at-most-one assert. `test_a_batch_lands_past_a_failing_pr` changed only its fixture type: its rounds and
  asserts are unchanged (UB-12).
- Red reasons. Wave 1: 17 failed, each on a literal default oracle, a schema or every-key assert, or (the six AC-1.2
  cases) `require_batches_in_flight_setting`. Wave 2: 19 failed, exactly the cases T-2.1 expects red. 18 failed on the
  first `World.stack()` assert, and `test_a_solo_holds_the_slot_only_at_one[setting-2]` on `[] == [['#2']]`. The cases
  today's steward meets passed. Wave 3: 4 failed. Three `wait_landed` cases failed on the tick count (`1 == 0`,
  `0 == 1`, `0 == 1`) and `test_status_names_each_batch_base` on the missing `base`. The full-stack and setting-1 cases
  passed as guards. The captured branch ids date each red run between its TEST and IMPL commits.
- Wave 2's red reached only the stack precondition, so the later oracles were first evaluated green. Each fails a
  steward that judges, abandons, lands or blames other than its criterion says. For example, AC-2.3's
  `world.stack() == stack` and P2 fail a steward that judges the upper batch.
- Forge: `_assert_two_stacked_batches` asserts `len(trains) == 2` and `upper.base == lower.sha` after tick 1;
  `_assert_stack_landed` asserts `trunk == upper.sha` after tick 2. A one-batch-per-tick steward fails both.
- My `-k` run of the WL, ST and `test_a_batch_in_flight_blocks_the_next_plan` rows: `7 passed in 117.76s`.
- Pending, not gaps: the wave-3 green and checks captures are still running, T-3.3 is unticked, and AC-5.3, AC-5.4
  and UB-12 take their verdict from the `forge` job.

## Findings

### TA-V-1 — P1's oracle admits a train above a batch that `_still_landable` cut
Severity: C
Location: `src/payload/test/test_merge_steward.py` § `admitted_landings` (P1, AC-2.4)
Defect: `admitted_landings` makes a batch's last train a landable base when every train of the batch was `success`
(`if len(green) == len(trains): grown.add(trains[-1].commit.sha)`), not when the batch landed in full. So in
`test_a_partial_landing_rebuilds_the_stacked_batch[pr-2-dequeued-*]`, P1 admits the upper batch's trains even though
the lower batch landed only its train 1.
Material-because: none. That row's own asserts (`world.main() == first`, and no upper SHA `on_the_trunk`) fail a
steward that lands the upper batch there, so AC-2.4 stays tested.
Proposed-edit: give `admitted_landings` a `world` parameter, and grow `bases` only when
`len(green) == len(trains) and on_the_trunk(world=world, sha=trains[-1].commit.sha)`; `assert_tested_landing` passes
`world=world`.

### TA-V-2 — the AC-1.3 row's distinct-id assert cannot fail through `_fresh_batch`
Severity: C
Location: `src/payload/test/test_merge_steward.py` § `test_a_tick_fills_every_free_slot_with_a_stacked_batch` (UB-5)
Defect: `Steward._fresh_batch` builds the id as `utcnow().strftime("%Y%m%d%H%M%S") + trunk[:7]`, where `trunk` is the
batch's base, and the upper batch's base is the lower train's SHA. The two ids therefore differ by their base prefix,
whatever `_fresh_batch`'s taken-set check does, so `len(ids) == 2` does not test UB-5.
Material-because: none. UB-5 stays tested by `test_a_retry_rebuilt_in_the_same_second_is_a_new_batch` and
`test_two_batches_in_one_second_get_distinct_ids`, which pin the clock.
Proposed-edit: delete "UB-5, " from the row's docstring "(AC-1.3, AC-1.4, UB-5, UB-7)", and delete ", UB-5" from the
heading "AC-1.3, AC-1.4, UB-5, UB-7" of design § Correctness Properties.

## Coverage

R1 to R3 are the red captures: A failed on an assertion for the criterion's reason, G passed as a guard. CI is the
`forge` job. P1 is `assert_tested_landing` (run by `checked_tick`), P2 `assert_unjudged`, P3 `assert_held`.
Short names: FILL `test_a_tick_fills_every_free_slot_with_a_stacked_batch`, INFL
`test_a_pr_in_flight_is_not_planned_again`, OVL `test_a_pr_overlapping_the_stack_waits`, DEP
`test_a_dependency_in_the_stack_counts_as_ahead`, LAND2 `test_two_stacked_batches_land_in_one_tick`, WAIT
`test_a_stacked_batch_waits_for_the_batch_below`, HOLD `test_an_incomplete_landing_holds_the_stack`, PART
`test_a_partial_landing_rebuilds_the_stacked_batch`, NONE `test_a_batch_below_that_lands_nothing_abandons_the_stack`,
SLOT `test_a_solo_holds_the_slot_only_at_one`, SOLOB `test_a_solo_train_waits_only_for_the_batch_on_its_base`, WL
`test_wait_landed_waits_for_the_batch_below`, ST `test_status_names_each_batch_base`, FORGE
`forge_merge_steward.py` `test_two_stacked_batches_land`.

| Id | Test | Red | Status |
|---|---|---|---|
| AC-1.1 | `test_the_steward_defaults_are_the_schemas`, legacy row; settings default and schema rows | R1 A | COVERED |
| AC-1.2 | `test_a_batches_in_flight_below_one_is_refused`, 6 cases | R1 A (guard) | COVERED |
| AC-1.3 | FILL, both cases; FORGE tick 1 | R2 A; CI | COVERED |
| AC-1.4 | FILL `assert_stacked`; FORGE `upper.base == lower.sha` | R2 A; CI | COVERED |
| AC-1.5 | INFL in-the-batch, in-the-solo-train | R2 A, G | COVERED |
| AC-1.6 | OVL | R2 A | COVERED |
| AC-1.7 | DEP in-the-stack, in-the-solo-train | R2 A, G | COVERED |
| AC-2.1 | LAND2 on both hosts; FORGE tick 2 | R2 A; CI | COVERED |
| AC-2.2 | LAND2, both batches land in one tick | R2 A | COVERED |
| AC-2.3 | WAIT green, red, missing; P2; the upper `("ci", …)` count | R2 A | COVERED |
| AC-2.4 | P1; `test_the_landed_commit_is_exactly_the_tested_train`; PART trunk asserts; FORGE | R2 A; G; CI | COVERED |
| AC-2.5 | HOLD, P3 | R2 A | COVERED |
| AC-2.6 | LAND2 and HOLD: one deploy, of the upper SHA | R2 A | COVERED |
| AC-2.7 | WL upper-over-pending-lower, free-slot, full-stack, setting-1 | R3 A, A, G, G | COVERED |
| AC-2.8 | ST | R3 A | COVERED |
| AC-3.1 | PART, 4 cases; NONE lowest-red | R2 A | COVERED |
| AC-3.2 | NONE trunk-moved | R2 A | COVERED |
| AC-3.3 | PART, NONE: P2, including no `queue` removal | R2 A | COVERED |
| AC-3.4 | PART and NONE, rebuilt on the new trunk in the same tick | R2 A | COVERED |
| AC-4.1 | the existing rows at `World`'s 1 (`test_a_batch_in_flight_blocks_the_next_plan`) | G | COVERED |
| AC-4.2 | SLOT setting-1, setting-2; INFL in-the-solo-train | R2 G, A | COVERED |
| AC-4.3 | SOLOB; `test_a_solo_train_waits_for_the_batch_beside_it` | R2 A; G | COVERED |
| AC-4.4 | WL solo case; `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` | R3 A; G | COVERED |
| AC-5.1 | LAND2 | R2 A | COVERED |
| AC-5.2 | PART | R2 A | COVERED |
| AC-5.3 | FORGE | CI (pending) | COVERED |
| AC-5.4 | `test_the_forge_job_runs_beside_verify`, `test_the_forge_path_collects_every_forge_test` | R3 G | COVERED |
| UB-1 | P1 fast-forward check; tested-train row | G | COVERED |
| UB-2 | red-train, red-first-train, head-moved, dequeued rows | G | COVERED |
| UB-3 | #100 solo rows at 1; SOLOB | G; R2 A | COVERED |
| UB-4 | interrupted landing and culprit rows; HOLD's second tick | G; R2 A | COVERED |
| UB-5 | the two same-second rows (TA-V-2) | G | COVERED |
| UB-6 | settings rows; `test/test_framework_settings_texts.py` | R1 A; G | COVERED |
| UB-7 | `test_serial_mode_tests_one_pr_at_a_time`; FILL parallel-trains-false | G; R2 A | COVERED |
| UB-8 | WL `waited_ticks` 1 or 0 | R3 A, G | COVERED |
| UB-9 | ST fields; `test_status_lists_a_batch_and_a_solo_train_in_flight` | R3 A; G | COVERED |
| UB-10 | the existing command rows | G | COVERED |
| UB-11 | LAND2 and PART on `MarkingHost`; the existing marker rows | R2 A; G | COVERED |
| UB-12 | #100 forge row at 1, unchanged; `test_the_steward_test_owns_its_repository`; `test_no_workflow_has_run` | R3 G; CI | COVERED |

COVERED 39, GAP 0.

Verdict: READY
A=0 B=0 C=2 D=0
