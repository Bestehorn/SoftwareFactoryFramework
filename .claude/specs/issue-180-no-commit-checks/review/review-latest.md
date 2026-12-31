# Review — issue #180 tasks, iteration 02 (delta review)

Verdict: READY. Lanes: spec-review READY (iteration-01 B1 resolved, CLEAN; D1 applied), test-architect READY (19 of
19 covered; C1, C2 applied). The design was approved at iteration 04 (DL-014); the tasks are approved as reviewed at
the tier's last tasks iteration, under the frozen scope.

## Material item resolved

- 1.2 never ran red: Wave 0 gave both profile constants their design values. 0.2 now leaves D4's two constants empty,
  1.2 fails red on its equality assertion, and the new Wave 1 IMPL 1.6 sets the values (spec-review B1,
  test-architect C2).

## Non-material items applied

- D3's `TargetConfiguration` read and its unreadable-configuration row move from 2.3 to 3.3, and the
  `pyproject.toml`-directory row from 2.1 to 3.1, so D3's rules are tested in the wave that builds them.
- `run_tests.suite_slot` is replaced in `test_run_tests.py`; the green-capture Grep matches product paths; 1.2 loads
  `run_checks.py` as `_load` does; `test_chg_list_shows_the_bandit_command_whole` gets the `Clone.at` stand-in;
  3.1's failing-check row names the framework halves and its configuration rows write each command out; 0.2's
  `TargetConfiguration` fields default to the tool not configured; 1.6 joins the AC-3.1 and E2E coverage rows.

## Decision log

DL-015 records the approval.
