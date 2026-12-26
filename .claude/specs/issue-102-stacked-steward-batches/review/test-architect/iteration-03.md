# Test architect — design iteration 03 (delta), issue #102

Iteration 02's findings:

- B1 is resolved. D10's third bullet now counts the free slot "as D3's loop counts it (at 1, a solo train in flight
  holds it)", and the AC-2.7/AC-4.4/UB-8 row gains the setting-1 case: a lone pending solo train for PR 1, PR 2
  queued and eligible, and `wait_landed` for PR 2 dispatches no tick. The oracle can fail. Today's
  `Steward._landing_due` ends in `return not batches and self.check(number)[0]`, and `trains_in_flight` includes the
  solo batch, so the case passes at the `World` pin. An `_landing_due` that tests `len(stack) < batches_in_flight`
  finds a free slot at 1, dispatches a tick, and fails it. PR 2 on its own file passes `eligibility` (no hold, no
  dependency), so `check` does not mask the slot test.
- C1 is resolved. The test-side helper bullet makes `FakeHost.pr_remove_label` append `("remove-label", (number,
  label))` to `calls`, and P2 reads its removal clause from that record. Three facts support this. `MarkingHost`
  overrides only `stored_comment`, so the record exists on both hosts of the `ON_BOTH_HOSTS` rows. `calls` is typed
  `List[Tuple[str, object]]`. `FakeHost.trigger_ci` appends `("ci", branch)`, as the bullet says. The record breaks
  no existing row. `test_dry_run_changes_nothing` is the only test that compares `calls` whole
  (`world.host.calls == []`), and under `--dry-run` `Steward._do` reports without calling the action, so no removal
  reaches `FakeHost`. Every other use of `calls` is a membership test or a `count` of `ci`, `tick` or `deploy`
  entries. "No existing row changes its expectation" therefore still holds.

This round's other restatements:

- D9's `git.is_ancestor(ancestor=sha, descendant=_landed_tip)` matches `Git.is_ancestor(self, ancestor,
  descendant)`. "Unless the noted one already contains it" is the same rule. The AC-2.1 row's single deploy call, for
  the upper SHA, still observes it.
- D9's `_do` extension: today's `Steward._do(self, what, action, *args)` calls `action(*args)`, as D9 says. Every
  stacked row that lands under watcher verification (AC-2.1 and AC-2.5) exercises the keyword forwarding, because
  `trigger_deploy(sha=...)` through an unextended `_do` raises `TypeError`. No steward test calls `land`, `finish` or
  `after_batch_landed` directly; the only matches for those names under `src/payload/test` are other modules. So the
  existing `("deploy", …) in world.host.calls` asserts all reach the moved dispatch through `world.tick()`.
- "Dispatches no deploy" in D9 and P3 matches the AC-2.5 row's "no deploy call (P3)", which counts `trigger_deploy`
  entries. The wording only got tighter; no oracle changed.
- D2's loop-batch sentence covers a case that only a branch the steward did not build can create. No criterion
  covers that case, and no row depends on it. `World.stack()` reads chains from the trunk only.
- D2's loop-batch sentence and D9's restatements add no criterion, no requirement and no test obligation.

No findings.

## Coverage (changed rows; the other 34 rows stand as in iteration 02)

Red today as specified: A, red on an assertion; G, green today and guarding today's behaviour.

| Criterion | Test | Red | Status |
|---|---|---|---|
| AC-2.7 | `test_wait_landed_waits_for_the_batch_below`, the setting-1 lone solo case included | A, G | COVERED |
| AC-3.3 | P2 on `FakeHost.calls` through the `pr_remove_label` record | A | COVERED |
| AC-4.4 | `test_wait_landed_waits_for_the_batch_below` solo case; `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` | A, G | COVERED |
| UB-8 | wait-landed rows; AC-2.7 row with its setting-1 case | G, A | COVERED |
| AC-2.6 | AC-2.1 row (one deploy, the upper SHA, keyword `_do`); AC-2.5 row (none, then one) | A | COVERED |

COVERED 39, GAP 0.

Verdict: READY
A=0 B=0 C=0 D=0
