# Review — issue #107, tasks iteration 01 (commit 52d5de6) — NOT-READY

The design was approved at design iteration 04 (DL-030; every lane READY, test-architect 36 COVERED).

| Lane | Verdict | A | B | C | D |
|---|---|---|---|---|---|
| spec-review | NOT-READY | 1 | 1 | 2 | 0 |
| test-architect | NOT-READY | 0 | 2 | 3 | 1 |

There are four gating findings with four separate causes:

1. **spec-review A1 — a path is named before it exists.** Tasks 1.2 and 1.7 name `src/payload/scripts/fleet.py` in `SUITE_PATHS` and in the paths of `client-contract.yml`, but task 3.4 is the one that creates the file. Until then `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists` fails, so the green runs of waves 1 and 2 cannot pass.
2. **spec-review B1 — an interface no task owns.** Tasks 4.2 and 4.3 run in parallel in one wave and both depend on the per-project entry of `TickContext.projects`, which no task defines.
3. **test-architect B1 — no wave-4 row for the project state file.** No row reads the `issues.json` that `stages/project_state.py` writes. A stage that writes `runs: []` passes, which leaves AC-4.3 and the run-file half of AC-4.1 untested.
4. **test-architect B2 — the P-UB-5 row cannot fail.** It ticks a `main_checkout` with no wrapper. That project is unsupported, so nothing is written into it and the project half of UB-5 is never exercised.

The C and D findings go in with the fix, as each lane proposes:
- C1: cross-task references inside one wave.
- F.1 names `get-logs` and `list-runs --workflow client-contract.yml`.
- P-5.1's `Validates:`.
- The SIGINT and SIGTERM handlers are restored after the start-up rows.
- The client-contract trigger sentence.
- The Hypothesis preamble.

Tasks iteration 02 is a delta pass of both lanes over the revision.
