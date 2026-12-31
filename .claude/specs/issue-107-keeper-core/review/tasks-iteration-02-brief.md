# Tasks iteration 02 — revision brief (spec-author)

Renumbering: wave 1 is 1.1 TEST, 1.2 to 1.5 IMPL (old 1.3 to 1.6). The trigger pair is now 3.2 TEST and 3.4 IMPL
(old 1.2, 1.7). 3.3 is the merged wave-3 IMPL (old 3.2, 3.3, 3.4).

- spec-review A1 — applied in wave 3, as proposed: 3.2 and 3.4 have their Files and Validates unchanged. Wave 1's
  Red line drops the row. Wave 3's Red line adds 3.2's row and `test_layout.py` on `src/payload/scripts/fleet.py`.
  The Layered bullet bars waves 1 and 2 from naming that path. Coverage AC-5.8 and UB-6 cite 3.2 and 3.4. Checked
  against `test/test_layout.py` `tracked`, `HISTORICAL`, `resolves`. DL-033.
- spec-review B1 — applied, with the number corrected to 3.3 (TEST tasks come before IMPL tasks): 3.3 owns
  `stage.py`'s `TickContext` and the entry of its `projects`, and `state.py` is folded in. 4.2 and 4.3 each name
  3.3's entries and neither names the other. DL-034.
- spec-review C1 — applied: 3.3 also owns `cli.py`, `commands/__init__.py`, `commands/status.py` and `fleet.py`.
  `registry.py` moves from 2.2 to 2.6 with AC-1.3 and AC-4.4; Coverage AC-1.3 and AC-4.4 are updated. DL-034,
  DL-035.
- spec-review C2 — applied in F.1 as proposed: `get-logs <id>` for the `e2e` outcome, and `list-runs --workflow
  client-contract.yml` with `get-run` for the client-contract run.
- test-architect B1 — applied as a separate 4.1 row, `test_a_rebuild_caches_the_runs_and_the_answer`, with the
  lane's oracle, instead of an extension of `test_each_cause_rebuilds_once` (conductor brief). 4.1's Validates is
  AC-4.1 to AC-4.4. Coverage AC-4.3 is `3.1, 4.1 | 3.3, 4.3`. DL-036.
- test-architect B2 — applied as written. Checked: `hooklib.project_wrapper` answers `scripts/github_wrapper.py`
  when no `scripts/framework_settings.py` exists (`delivery_settings`, `_settings_module`), so the stub's project
  is served.
- test-architect C1 — corrected: 5.3's Validates gains AC-5.1, and the ownership sentence sits in 5.3, not 5.1.
  Coverage AC-5.1 is `5.1 | 5.3`, the scan covering every keeper module of 1.2 to 5.3. DL-037.
- test-architect C2 — applied to the "No skip, no xfail" bullet as proposed. The same clause is removed from 5.1's
  `test_keep_holds_the_lock_and_stops_cleanly`.
- test-architect C3 — applied together with spec-review C2 in F.1's text. The oracle is cited as 3.2's row, after
  the renumbering.
- test-architect D1 — applied as proposed.

Residuals: none. Scope: no requirement, property or mechanism was added; design.md is unchanged.
