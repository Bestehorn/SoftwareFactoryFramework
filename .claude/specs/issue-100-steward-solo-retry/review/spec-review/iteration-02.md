# Spec review — issue #100, design iteration 02 (delta), lane spec-review

I checked the fix sites against `merge_steward.py`: `finish`, `land`, `_still_landable`, `after_red_train`, `plan`,
`build`, `reject`, `_landing_due`, `enqueue` and `Train`. None of the edits contradicts the code or a criterion.

## Iteration-01 findings

| Finding | Status | Evidence (the new text) |
|---|---|---|
| SR-B1 | RESOLVED | D6: `for each solo batch: states = _train_states(trains)` now comes before "an ordinary batch still in flight". The bullet adds "The solo loop reads its trains' states before it waits for the batch, so a missing solo run is dispatched again after `dispatch_grace_minutes`; reading judges nothing (AC-2.5)". This matches `finish`'s `missing` handling (`_start_ci` past the grace, `error` past twice the grace). |
| SR-B2 | RESOLVED | AC-2.1: "WHEN a PR fails a train other than its solo train and does not carry `retried_label`". With D7's `retry = not solo and …` and the AC-3.1 row ("solo red after `queue-retried` was removed by hand: the PR is dropped all the same"), the two criteria no longer overlap. |
| SR-C1 | RESOLVED | D9: "due only when its train and every train of the ordinary batch beside it have finished CI …, so `wait-landed` never nudges a tick that would leave the solo train unjudged" (wording: SR2-D1). |
| SR-C2 | RESOLVED | D1 Validation: "`_refuse_steward_shapes` also refuses a value that is no list of strings, as it does `reference_keywords`: a legacy `config/delivery.json` value reaches it as held." |
| SR-C3 | RESOLVED | UB-5: "… and one interrupted during a culprit judgement SHALL CONTINUE TO write its culprit comment once". `test_an_interrupted_culprit_judgement_writes_one_culprit_comment` guards it. |
| SR-C4 | RESOLVED | `_end_retry` text: "it is no longer on its retry and, while it carries the queue label, keeps its place for the next batch." |
| SR-C5 | RESOLVED | AC-2.3: "one solo train, for the earliest-queued one that `Steward.eligibility` admits, and leave the others queued for a later round". D5 fills the solo slot only after `wait` and `reject`, and the AC-2.3 row ("with PR 1 also on hold, the solo train is PR 2's") pins it. |
| SR-D1 | RESOLVED | AC-2.2: "build a solo train for one such PR (AC-2.3) … and SHALL take no PR on its retry into an ordinary batch, at no position." |

## New findings

### SR2-C1 — no test row covers the moved-trunk drop that the OPS-B2 fix added
Severity: C
Location: design.md § Correctness Properties, AC-3.1
Defect: D6's moved-trunk branch now drops a solo train in `failure`, `error` or `cancelled`. The planned rows miss its not-run case. The only not-run row, "AC-3.2 (not run)" (`test_an_errored_train_lands_the_green_prefix_and_is_retried_once`), judges its solo train on a trunk that has not moved, through `land`: in its tick 2 the green prefix lands before the solo train is built. The AC-3.1 row and the deterministic-culprit row are both `failure`. So a mutant that leaves `cancelled` out of the moved-trunk branch (the OPS-B2 defect itself) passes every planned row.
Proposed-edit: replace the AC-3.1 row with "**AC-3.1** — example, parametrized over the solo train `failure` and `cancelled`, with the trunk moved by `push_main` while the solo train ran and `queue-retried` removed by hand: the PR is dropped all the same, its comment carrying the red or the errored solo reason."

### SR2-D1 — D9's parenthetical counts only `pending` as unfinished
Severity: D
Location: design.md § D9
Defect: `_landing_due` treats a train as finished when its `ci_state` is neither `pending` nor `missing`. The parenthetical names `pending` only.
Proposed-edit: "(no train of an ordinary batch is still `pending` or `missing`)".

CLEAN

A: 0, B: 0, C: 1, D: 1
Verdict: READY
