# Test architect — tasks iteration 01, issue #102

## Findings

No A or B finding. Every AC-n and UB-n is in a TEST task's `Validates:`. Each IMPL depends on its wave's TEST task
(T-1.3 and T-1.4 on T-1.1 and T-1.2, T-2.2 on T-2.1, T-3.3 on T-3.1), and the tasks of each wave own disjoint files.
The red reasons hold against the worktree's code:

- Wave 1: `World`'s pin stays inert while `ms.STEWARD_DEFAULTS` lacks the key, so the existing rows pass. The
  below-one row fails on `require_batches_in_flight_setting`, and both `TODAYS_STEWARD_DEFAULTS` rows fail on their
  `typed` comparisons. In `test_framework_settings.py`, every row that resolves every key sits behind
  `assert_every_key_in_schema` or `test_a_later_layer_wins_for_every_key`'s in-SCHEMA assert. The unnamed list rows
  (`test_only_the_token_type_is_machine_scoped`, `test_schema_json_prints_one_object_per_key`,
  `test_list_json_maps_every_key_to_value_and_origin`) fail on assertions, which the wave's "the schema or every key"
  clause covers.
- Wave 2: today's `tick` plans only when `finish` returns False, so every stacked row's first `World.stack()`
  assertion fails. The key loads once wave 1 lands, and no T-2.1 row reads `Settings.batches_in_flight`. The cases
  today's steward meets pass, as the red line allows. Those are the setting-1 case of
  `test_a_solo_holds_the_slot_only_at_one` (`_judge_solo` answers True while the solo train is pending), AC-1.5's
  retry case and AC-1.7's solo case (in `_choose`, `ahead` holds only `chosen`).
- Wave 3: wave 2 makes the stacks buildable. Today's `_landing_due` judges a PR in a train by its own batch only, and
  a queued PR by `not batches and …`. Three cases fail on assertions: upper green with lower pending nudges, and the
  one-batch PR 3 case and the solo case with the upper pending do not nudge. `status --json` entries lack `base`, so
  the `base` row fails on its existence assert. The setting-1 lone-solo case passes.
- Forge: T-3.2 has no IMPL, and its verdict is the `forge` job. The local check works as follows.
  `test_the_forge_path_collects_every_forge_test` compares the collection with `forge_test_functions()`.
  `own_repository_problems` holds for two `provision` calls (`calls_named`). No layout row pins "a second" in
  `docs/forge-suite.md`.

### TA-TC1 — T-2.1 omits two setups that the preamble carries and the oracles rely on
Severity: C
Location: tasks.md § Wave 2, T-2.1 (the AC-2.3 and AC-2.5 rows)
Defect: For the AC-2.3 row, T-2.1 restates the upper batch's states but not the lower batch's train 1 `failure` and
train 2 `pending`. With no red train below, the row passes a steward that abandons the upper batch as soon as a train
below it goes red. For the AC-2.5 row, T-2.1 restates `issue_comment` failing once but not PR 3 queued or PR 4's green
solo train beside the lower batch. Without them, P3's "builds no train" and the "no solo train judged" check are
vacuous.
Material-because: none (a clarification: the preamble, "with the cases Correctness Properties gives the same ids",
binds them).
Proposed-edit: after "over `success`, `failure` and `missing`" insert ", the lower batch's train 1 `failure` and
train 2 `pending`"; replace "`issue_comment` failing once, P3" with "both batches green, PR 3 queued, PR 4's solo
train green beside the lower batch, `issue_comment` failing once, P3".

### TA-TC2 — wave 3's red line says every stacked case fails
Severity: C
Location: tasks.md § Wave 3, Red
Defect: The case "two batches pending, PR 5 queued and eligible: no tick" passes against today's `_landing_due`,
because `return not batches and self.check(number)[0]` is False while any batch is in flight. That case is green in
red and guards D10's free-slot count.
Material-because: none (every failing case fails for the right reason; only the expectation is imprecise).
Proposed-edit: replace "its setting-1 cases pass" with "its full-stack case (two batches pending, PR 5) and its
setting-1 cases pass".

### TA-TD1 — "T-3.2 has no local run"
Severity: D
Location: tasks.md § Wave 3, preamble
Defect: T-3.2 names a local layout run.
Proposed-edit: "T-3.2 has no local forge run".

## Coverage

Red: A — red on an assertion; G — green in red, guarding; CI — the `forge` job only.

| Criterion | TEST task (row) | Red | Status |
|---|---|---|---|
| AC-1.1 | T-1.1, T-1.2 default literals | A | COVERED |
| AC-1.2 | T-1.1 below-one row | A | COVERED |
| AC-1.3 | T-2.1 fills-every-slot row | A | COVERED |
| AC-1.4 | T-2.1 fills-every-slot trailers; T-3.2 | A; CI | COVERED |
| AC-1.5 | T-2.1 in-flight row, both cases | A, G | COVERED |
| AC-1.6 | T-2.1 overlap row | A | COVERED |
| AC-1.7 | T-2.1 dependency row, both cases | A, G | COVERED |
| AC-2.1 | T-2.1 two-land row, both hosts; T-3.2 | A; CI | COVERED |
| AC-2.2 | T-2.1 two-land row | A | COVERED |
| AC-2.3 | T-2.1 waits row (TA-TC1) | A | COVERED |
| AC-2.4 | T-2.1 P1, tested-train row; T-3.2 | A, G; CI | COVERED |
| AC-2.5 | T-2.1 incomplete-landing row (TA-TC1) | A | COVERED |
| AC-2.6 | T-2.1 two-land row, one deploy | A | COVERED |
| AC-2.7 | T-3.1 wait-landed row | A, G | COVERED |
| AC-2.8 | T-3.1 status-base row | A | COVERED |
| AC-3.1 | T-2.1 partial and lands-nothing rows | A | COVERED |
| AC-3.2 | T-2.1 lands-nothing row, `push_main` case | A | COVERED |
| AC-3.3 | T-2.1 both rows, P2 | A | COVERED |
| AC-3.4 | T-2.1 partial row | A | COVERED |
| AC-4.1 | T-2.1 existing rows at `World`'s 1 | G | COVERED |
| AC-4.2 | T-2.1 slot-at-one row; in-flight row | A, G | COVERED |
| AC-4.3 | T-2.1 on-its-base row | A | COVERED |
| AC-4.4 | T-3.1 solo cases | A, G | COVERED |
| AC-5.1 | T-2.1 two-land row | A | COVERED |
| AC-5.2 | T-2.1 partial row | A | COVERED |
| AC-5.3 | T-3.2 `test_two_stacked_batches_land` | CI | COVERED |
| AC-5.4 | T-3.2; forge-job and collection layout rows | G; CI | COVERED |
| UB-1 | T-2.1 P1, tested-train row | G | COVERED |
| UB-2 | T-2.1 existing red-train, moved-head, dequeued rows | G | COVERED |
| UB-3 | T-2.1 #100 solo rows at 1 | G | COVERED |
| UB-4 | T-2.1 interrupted rows; AC-2.5 row | G, A | COVERED |
| UB-5 | T-2.1 batch-id rows; AC-1.3 row | G, A | COVERED |
| UB-6 | T-1.1, T-1.2; settings text rows | A, G | COVERED |
| UB-7 | T-2.1 serial row; AC-1.3 `parallel_trains` case | G, A | COVERED |
| UB-8 | T-3.1 wait-landed rows | A, G | COVERED |
| UB-9 | T-3.1 status rows | A, G | COVERED |
| UB-10 | T-2.1 existing command rows | G | COVERED |
| UB-11 | T-2.1 `MarkingHost` rows | G | COVERED |
| UB-12 | T-3.2 #100 scenario at 1; own-repository row; `test_no_workflow_has_run` | G; CI | COVERED |

COVERED 39, GAP 0.

Verdict: READY
A=0 B=0 C=2 D=1
