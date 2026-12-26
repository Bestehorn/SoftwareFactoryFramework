# Adversarial verify, iteration 01, issue #102

Tree: worktree `issue-102`, HEAD d600429. No CI run exists for it; the whole-suite verdict is the PR's run. Local:
`evidence/green/rework-1.txt` "238 passed in 783.85s", `evidence/green/wave-3.txt` "1748 passed". Each mutant was one
Edit, then `python scripts/run_tests.py src/payload/test/test_merge_steward.py -k "<expr>"`, then
`git checkout -- <file>` in the same shell step. `git diff --stat HEAD` was empty after the last one.

## Mutants

| Id | Mutation (`merge_steward.py` symbol unless named) | `-k` | Result |
|---|---|---|---|
| W1-a | `_refuse_batches_in_flight`: drop `or value < MINIMUM_BATCHES_IN_FLIGHT` | `batches_in_flight_below_one` | killed, "4 failed, 2 passed in 48.65s" |
| W1-b | `framework_settings._STEWARD_ROWS`: default 2 to 1 (also `test_framework_settings.py`) | `steward_defaults_are_the_schemas or legacy_delivery_json_is_read_as_today or every_default_is_todays` | killed, "3 failed in 5.37s" |
| M2-a | `Steward.finish`: `trains[0].base != trunk` to `not is_ancestor(trunk, trains[0].base)` | `partial_landing_rebuilds or below_that_lands_nothing` | killed, "5 failed, 1 passed in 91.66s" |
| M2-b | `Steward.finish`: the wait test `below is not None` to `False` | `stacked_batch_waits_for_the_batch_below` | killed, "3 failed in 41.92s" |
| M2-d | `Steward.after_batch_landed`: deploy at each landing (before #102) | `two_stacked_batches_land_in_one_tick or incomplete_landing_holds_the_stack` | killed, "3 failed in 45.58s" |
| M2-e | `Steward._free_slot`: `< slots` to `<= slots` | `tick_fills_every_free_slot or solo_holds_the_slot_only_at_one` | killed, "3 failed, 1 passed in 32.35s" |
| M2-f | `Steward._finish_solo`: to `if settled:` | `solo_train_waits_for_the_batch_beside_it or solo_train_waits_only_for_the_batch_on_its_base` | killed, "2 failed, 2 passed in 37.07s" |
| M2-g | `Steward._finish_solo`: to `if settled and not stack:` (#100's rule) | `solo_train_waits_only_for_the_batch_on_its_base` | killed, "1 failed in 21.67s" |
| M3-a | `Steward._landing_due`: `stack[: position + 1]` to `stack[position : position + 1]` | `wait_landed_waits_for_the_batch_below` | killed, "1 failed, 4 passed in 36.57s" |
| M3-b | `Steward._landing_due`: free slot to `not batches and check` | as M3-a | killed, "1 failed, 4 passed in 37.81s" |
| M3-c | `Steward._landing_due`: the solo train's `beside` takes every stacked batch | as M3-a `or wait_landed_does_not_nudge_for_a_waiting_solo_train` | killed, "1 failed, 5 passed in 46.87s" |
| M3-d | `Steward.status`: drop `STATUS_FIELD_BASE` | `status_names_each_batch_base or status_lists_a_batch_and_a_solo_train_in_flight` | killed, "1 failed, 1 passed in 21.31s" |
| M2-c | `Steward.after_batch_landed`: to `if tip is None:` (deploys the tick's first landing) | none (whole file) | SURVIVED, "238 passed in 764.73s" |
| S-1 | `Steward._finish_solo`: drop `settled and` | none (whole file) | SURVIVED, "238 passed in 737.87s" |
| S-2 | `Steward.land`: both `self._landed_tip = None` to `pass` | none (whole file) | SURVIVED, "238 passed in 757.05s" |
| O-1 | M2-a, and test `admitted_landings` without TA-V-1's `and on_the_trunk(...)` | `partial_landing_rebuilds` | "4 failed in 47.33s", same failing asserts as M2-a |

## Findings

### V1-1: D9's ancestry rule is untested (AC-2.6). REFUTED
Location: `src/payload/scripts/merge_steward.py` `Steward.after_batch_landed`. `src/payload/test/test_merge_steward.py`
`FakeHost.trigger_deploy`.
Evidence: M2-c passes the whole file. `Steward.land` sets `_landed_tip` to None after every push, so the newest landing
is always noted last, whatever `after_batch_landed` compares. The ancestry test decides only when one tick completes two
landings without a push. D9 names that path: "A dispatch that raises leaves them, and the next tick completes those
landings through `_landed_upto` and dispatches again". `FakeHost.trigger_deploy` only appends `("deploy", sha)` and has
no `_maybe_fail`, so no row reaches it. On that path M2-c deploys the lower batch's commit, which is not "the last commit
it landed". Missing row: both batches land, `trigger_deploy` fails once, and the next tick's one deploy is the upper SHA.

### V1-2: an incomplete landing of a stacked batch does not hold the solo train (AC-2.5). REFUTED
Location: `Steward._finish_solo` (`settled`). `test_an_incomplete_landing_holds_the_stack`.
Evidence: S-1 passes the whole file. The row fails the lower batch's landing records, and its solo train has the lower
batch's base, so `bases` alone holds it. `settled` decides only when the incomplete landing is a stacked batch's: the
lower lands, the upper's records fail, and `bases` then holds only the lower's last train. The solo train's base (the
old trunk) is not in it, so S-1 judges the solo train (`_end_retry` or `after_red_train`) in a tick where AC-2.5 says
"judge no batch above it and no solo train".

### V1-3: a landing noted before an incomplete one is deployed (AC-2.6, P3). REFUTED
Location: `Steward.land` (`_landed_tip = None` after the push and before `return False`).
Evidence: S-2 passes the whole file. In the AC-2.5 row the incomplete landing is the tick's first, so no tip is noted
before it and the reset never matters. With the lower landed in full and the upper's records failing, S-2 leaves the
lower's tip noted, and `_deploy_landed` dispatches it. That is a deploy in a tick that left a landing incomplete, against
P3 "dispatches no deploy" and AC-2.6 "once that landing's records are written".
Root cause of V1-1 to V1-3: the AC-2.5 and AC-2.6 rows put the failure on the tick's first landing, so no row reaches
the paths where an earlier landing of the same tick precedes it. One row per path closes them.

### V1-4: TA-V-1's tightened P1 oracle admits what it admitted before. REFUTED (the rework claim, not AC-2.4)
Location: test `admitted_landings`, `assert_tested_landing`, `checked_tick`.
Evidence: under M2-a, the `pr-2-dequeued` cases passed P1 inside `checked_tick` and failed at the row's own
`world.main() == first` ("AssertionError: the trunk is not the lower batch's train 1"), with the trunk at the upper
batch's train 2. With the `on_the_trunk` term removed (O-1), the four cases fail at the same asserts. The term asks
whether the lower batch's last train is on the trunk after the tick. Any upper train that became the trunk descends from
that train, so the term holds whenever it is needed, for every steward whose `Steward-Base` names the commit it built
on. P1 still admits a batch stacked on one that `_still_landable` cut. AC-2.4 itself holds: in that case the row's own
asserts kill M2-a, and in `train-2-red` P1 does ("P1 admits only [...]").

## Other steps

- Vacuity: Grep for `pytest.skip|mark.skip|xfail|importorskip|assert True|deselect` in `test_merge_steward.py`,
  `test_framework_settings.py` and `forge_merge_steward.py` found no match. No new row mocks past the steward: the rows
  run `Steward.tick` on real git, and `monkeypatch` patches only `ms.utcnow`.
- Red for the right reason: `red_for_right_reason.py` printed "OK" for `evidence/red/wave-1.txt`, `wave-2.txt` and
  `wave-3.txt` ("failure is a genuine assertion/property falsification"). The counts were 17, 19 and 4 failed, every
  one an AssertionError of a row.
- Forge, read and not run: `_assert_two_stacked_batches` requires `len(trains) == len(queue.changes)` (two) ordinary
  batches of one train, exactly one on the trunk, and `upper.base == lower.sha`. A steward that builds one batch per
  tick leaves one train after tick 1 (`batch_size` 1) and fails the first assert. `_assert_stack_landed` requires
  `trunk == upper.sha`.
- Restored: every mutation reverted. The temporary `tmp/verify-102/` captures were deleted. `git status --porcelain`
  holds this file and the lead's untracked `evidence/REPORT.md` and `evidence/green/rework-1.txt`.

Verdict: REFUTED
