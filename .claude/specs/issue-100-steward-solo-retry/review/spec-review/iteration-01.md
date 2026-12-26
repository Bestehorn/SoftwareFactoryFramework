# Spec review — issue #100, design iteration 01, lane spec-review

Every clause of the ask maps to an AC. D0 matches `merge_steward.py` (`tick`, `finish`, `land`, `after_red_train`,
`queued_prs` on both hosts, `plan`'s sort, `build`'s worktree merge, `TRAILER_RE`). UB-1 to UB-4 and UB-6 to UB-11
hold today and are preserved.

### SR-B1 — the solo loop reads its train's CI state only after the batch, so a lost solo dispatch is never re-sent
Severity: B
Location: design.md § D6 (pseudo-code, `_train_states` bullet); requirements.md AC-2.5
Defect: The pseudo-code returns on "an ordinary batch still in flight" before `states = _train_states(trains)`. While the
batch runs, a solo train whose run never started is never dispatched again. Once judged, if the batch ran longer than
twice `dispatch_grace_minutes`, its age makes it `error`, and D7 drops the PR. This contradicts D6's own bullet that
both loops re-dispatch a `missing` run after the grace.
Evidence: `Steward.finish` (`missing` -> `_start_ci` after `dispatch_grace_minutes`, `error` after twice that; age is
`train_age_minutes` of the train commit); `Steward._start_ci` comment "goes missing and then error: retried once, then
blamed"; D7 `retry = not solo and …`.
Material-because: wrong-behaviour. A PR is dropped as "could not run CI to a result" on its solo retry without the one
re-dispatch every other train gets.
Proposed-edit: In D6, move `states = _train_states(trains)` for each solo batch above the "an ordinary batch still in
flight" line. Append to the `_train_states` bullet: "The solo loop reads its trains' states before it waits for the
batch, so a missing solo run is dispatched again after `dispatch_grace_minutes`; reading judges nothing (AC-2.5)."

### SR-B2 — AC-2.1 and AC-3.1 give opposite outcomes for a solo-train culprit without `retried_label`
Severity: B
Location: requirements.md § AC-2.1, AC-3.1; design.md § D7
Defect: By the Glossary a solo train is a train, and its culprit "fails a train". So a PR whose solo train is red after
`queue-retried` was removed by hand meets AC-2.1 (keep it queued, add the label) and also AC-3.1 (drop it "whatever
labels the PR carries"). D7 and the AC-3.1 example implement AC-3.1, so AC-2.1 as worded is contradicted.
Evidence: Glossary "Solo train", "Culprit"; AC-3.1; D7 `retry = not solo and (errored or retry_culprit_once) and …`;
Correctness Properties AC-3.1 example.
Material-because: AC-2.1 is contradicted by the design and its tests.
Proposed-edit: AC-2.1: "WHEN a PR fails a train other than its solo train and does not carry `retried_label`, …"
(rest unchanged).

### SR-C1 — D9's "no ordinary batch is in flight" reads as "no ordinary train branch exists"
Severity: C
Location: design.md § D9
Defect: In `_landing_due`, "in flight" means `trains_in_flight()` lists the branch. Take a batch whose trains have all
finished but that no tick has judged (the lost-tick case that `test_wait_landed_times_out_and_nudges_a_due_tick_once`
covers): the solo PR's `wait-landed` is never due, although a tick would judge the batch and then the solo train.
Proposed-edit: D9: "… as due only when its train and every train of the ordinary batch beside it have finished CI, so
`wait-landed` never nudges a tick that would leave the solo train unjudged."

### SR-C2 — D1 says the accessor refuses a value that is not a list; a legacy `delivery.json` reaches the steward as held
Severity: C
Location: design.md § D1 "Validation"
Defect: `framework_settings._legacy_values` passes old-file values unchecked. `test_a_legacy_delivery_json_is_read_as_today`
says "unchecked by the schema", and that is why `_refuse_steward_shapes` checks `isinstance(words, list)` for
`reference_keywords`. A string value would be read one character per entry; a number is not iterable.
Proposed-edit: Replace "A value that is no list of strings is already refused by the accessor (`_is_string_list`)" with
"`_refuse_steward_shapes` also refuses a value that is no list of strings, as it does `reference_keywords`: a legacy
`config/delivery.json` value reaches it as held."

### SR-C3 — UB-5's "each record written once" is not true today for a culprit judgement
Severity: C
Location: requirements.md § UB-5 and Residuals (third bullet)
Defect: `after_red_train` returns on the culprit mark before `_return_issue`. If the issue comment failed, it is never
written, as the spec's own Residual and the ledger row 'merge_steward after_red_train' say.
Proposed-edit: UB-5: "A tick interrupted during a landing SHALL CONTINUE TO be completed by the next tick, each record
written once, and one interrupted during a culprit judgement SHALL CONTINUE TO write its culprit comment once."

### SR-C4 — `_end_retry`'s comment says "stays queued" even for a PR that was dequeued or closed during its solo train
Severity: C
Location: design.md § D6 `_end_retry`
Defect: The moved-trunk green path runs none of `_still_landable`'s checks. A PR dequeued while its solo train ran (it
lost `queue_label`, `Steward.dequeue`) is still told it "stays queued at its place".
Proposed-edit: Comment text: "… so it is no longer on its retry and, while it carries the queue label, keeps its place
for the next batch. {SOLO_PASSED_MARK}".

### SR-C5 — AC-2.3's "that may be built" differs from D5's "eligible"
Severity: C
Location: requirements.md § AC-2.3; design.md § D5, Decisions D5
Defect: D5 picks the earliest retried PR that `eligibility` admits. If `build` then holds or refuses it (head moved,
closing keyword, conflict), no solo train is built that round. AC-2.3's "may be built" suggests the next retried PR is
tried instead.
Proposed-edit: AC-2.3: "… one solo train, for the earliest-queued one that `Steward.eligibility` admits, and leave the
others queued for a later round."

### SR-D1 — "batch" means two things
Severity: D
Location: requirements.md § AC-2.2
Defect: AC-2.2 says "take that PR into no batch". D6 calls the solo train's group a "solo batch" (with its own
`_fresh_batch` id). AC-2.2's "build that PR's solo train" also reads as one train per retried PR, which AC-2.3 limits.
Proposed-edit: "… SHALL build a solo train for one such PR (AC-2.3) on the trunk beside the batch …, and SHALL take
no PR on its retry into an ordinary batch, at no position."

A: 0, B: 2, C: 5, D: 1
Verdict: NOT-READY
