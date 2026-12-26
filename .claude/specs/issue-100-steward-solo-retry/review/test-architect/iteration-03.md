# Test architect — design iteration 03 (delta)

## Iteration-02 findings

| Id | Status | Row now | Mutant it kills |
|---|---|---|---|
| TA-B9 | RESOLVED | "AC-3.2, AC-2.6, AC-4.1": "parametrized over the solo train `failure` and `cancelled` … (the red solo reason, or for `cancelled` the errored one)". The batch of 2 and 3 lands first, so the solo train of 1 reaches D6's moved-trunk "any other state" branch with `cancelled` | a cancelled solo train deleted unjudged (PR 1 keeps `queue-retried`: "neither queue label" fails); `errored=state == "error"` (the red text for `cancelled`) |
| TA-B10 | RESOLVED | "AC-2.5, UB-8": parametrized over `success`, `failure` and `missing`, `ms.utcnow` patched past `dispatch_grace_minutes` and short of twice it; "for `missing`, the host's calls hold `("ci", <solo branch>)` a second time" | the solo `_train_states` read after the "batch still in flight" return: `build` dispatches the first `("ci", <solo branch>)` (`_start_ci` from `build`), and only the re-dispatch in the state reading adds the second. With the defaults (`dispatch_grace_minutes` 10, `train_timeout_minutes` 240 in `_STEWARD_ROWS`), the batch's pending trains stay `pending` under the patched clock, so "the batch pending" still holds |
| TA-B11 | RESOLVED | AC-3.1: "`retry_culprit_once` true, parametrized over the solo train `failure` and `cancelled`, with the trunk moved by `push_main` … and `queue-retried` removed by hand: … `queue-failed`, neither queue label" | D7's `retry` without `not solo`: with the setting true and the label gone, `(errored or retry_culprit_once) and retried_label not in pr.labels` is true, so the PR would keep `queue` and gain `queue-retried`, and the row fails |
| TA-C5 | applied | "with both finished and no tick since, `wait_landed` dispatches one tick" | `_landing_due` false for every solo PR |

D9's parenthetical ("no train of either is `pending` or `missing`") matches `_landing_due`'s existing `state not in ("pending", "missing")`. D13's Merging sentence is delivery text. Neither needs a row.

## Findings

No new A or B finding. The edits only add parameters and asserts to existing rows. They add no criterion, and every new assert can be checked against `FakeHost` as it is now: `trigger_ci` appends `("ci", branch)`, `ci_state` answers `https://ci/{branch}` and takes `cancelled` and `missing` from `train_ci`, and `trigger_tick` appends `("tick", None)`.

### TA-C6 — the AC-2.5/UB-8 row leaves the `wait_landed` grace implicit
Severity: C
Location: design.md § Correctness Properties, row "AC-2.5, UB-8"
Defect: Both `wait_landed` clauses can fail only with `landing_grace_minutes` 0 and `eval_seconds=0`, which the existing rows set (`test_wait_landed_does_not_nudge_while_the_train_runs`). The new "dispatches one tick" clause already forces the 0 grace in this row's world, but the row does not say so.
Material-because: none (clarification; the row's "dispatches one tick" clause fails on correct code at the default grace, so the implementer is forced to the 0 grace).
Proposed-edit: after "and `wait_landed` dispatches no tick for the solo PR meanwhile" insert " (`landing_grace_minutes` 0, `eval_seconds=0`, as the `wait_landed` rows set them)".

## Coverage

| Criterion | Planned test | Falsified by | Status |
|---|---|---|---|
| AC-1.1 | property + examples | whole-path or `*`-only match; `fnmatch` | COVERED |
| AC-1.2 | default literals | map added; a path missing | COVERED |
| AC-1.3 | append-only row | ledger counted as overlap | COVERED |
| AC-1.4 | only-exempt row | exempt-only PR deferred | COVERED |
| AC-1.5 | refused-entry rows | a refusal missing | COVERED |
| AC-1.6 | configured-set row | setting ignored; `[]` exempts | COVERED |
| AC-2.1 | retried-alone row; AC-3.1 row | no label; old text; solo culprit retried | COVERED |
| AC-2.2 | retried-alone row | retried PR in the batch | COVERED |
| AC-2.3 | one-solo row | held PR takes the slot | COVERED |
| AC-2.4 | eligibility row | `ahead` = chosen; no conflict refusal | COVERED |
| AC-2.5 | waits row (`success`/`failure`/`missing`), wait-landed clauses | red solo judged; missing solo not dispatched again | COVERED |
| AC-2.6 | deterministic, flaky-beside rows | solo judged first | COVERED |
| AC-2.7 | flaky-lands row | green solo not landed | COVERED |
| AC-2.8 | flaky-beside, interrupted-pass rows | label kept; second comment | COVERED |
| AC-3.1 | whatever-labels row (`failure`/`cancelled`), deterministic row | no `not solo`; cancelled solo on a moved trunk unjudged | COVERED |
| AC-3.2 | deterministic row (`failure`/`cancelled`), errored row | no link on the issue; red text for a not-run solo | COVERED |
| AC-4.1 | deterministic row | row absent | COVERED |
| AC-4.2 | two flaky rows | row absent | COVERED |
| AC-4.3 | append-only row | union file loses a row | COVERED |
| AC-5.1 | forge, three ticks | culprit in the batch; trunk not the batch | COVERED |
| AC-5.2 | forge-job layout rows | job or collection drops it | COVERED |
| AC-5.3 | `TOKEN_PERMISSIONS` | no write rows | COVERED |
| UB-1 | red-train rows | culprit retried at false | COVERED |
| UB-2 | tested-train, moved-trunk rows | untested commit lands | COVERED |
| UB-3 | overlapping row | matcher always true | COVERED |
| UB-4 | existing rows, hold parameter | hold cut lost | COVERED |
| UB-5 | interrupted rows, UB-5 (solo) | solo landing left unfinished | COVERED |
| UB-6 | settings literals | key, type, default changed | COVERED |
| UB-7 | serial row | two PRs in a batch | COVERED |
| UB-8 | wait-landed rows, AC-2.5/UB-8 row | nudge for a waiting solo; no nudge once both finished | COVERED |
| UB-9 | `MarkingHost` rows | unmarked comment | COVERED |
| UB-10 | existing, `status --json`, `dequeue` rows | `status` broken by a solo train | COVERED |
| UB-11 | `test_no_workflow_has_run`, layout row | steward test on the session repo | COVERED |

A: 0, B: 0, C: 1, D: 0
Verdict: READY
