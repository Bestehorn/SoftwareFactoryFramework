# Spec review, lane spec-review, tasks iteration 01 (issue #180, tier M)

Reviewed: `tasks.md` (uncommitted on b7815c8; 14,717 bytes, cap 15,000) against `requirements.md` and `design.md` as
approved at design iteration 04. No line number, no measurement.

## Checks

- **Traceability.** Every task builds a named design section; nothing is added. Every file of design § Files has an
  owner, and every test of § Test plan is assigned once: 3 in 1.1, 2 in 1.2, `DIVERGING_STEPS` in 1.3, 3 in 2.1 and 14
  in 3.1 (the 17 of `test_run_checks.py`), 10 in 2.2, the E2E in 3.2. Every AC and UB is in a TEST task's `Validates:`.
- **Waves.** Files are disjoint inside each wave; 2.3 and 2.4 need only 1.4, 3.3 only 2.3.
- **Wave 0.** Every name a test calls exists from Wave 0 with the keyword it is called with; `Clone.at`, `read_mode`,
  `exclude_path`, `whole_lines`, `_exclude_bytes`, `has_xdist`, `isolate`, `CallRecorder`, `long_file_list` exist
  today. The stated reds hold: `run_tests.main` calls `reject_failfast` first (the fail-fast test passes in red);
  today's `e2e_argv` ends in `-o addopts=` (the e2e-row test fails); `isolate` refuses `subprocess.run`, which
  `Clone.at` reaches through `framework_update_check.common_git_dir`, so 2.1's stand-in must precede 2.3. Except B1.
- **Final.** Lint, types, security and 0.4's diff check precede the one push. F.1 is the design's E2E: `ci.yml` has the
  `verify` leg `tests` and `report`; `list-runs`, `wait-run`, `get-run`, `get-jobs` are wrapper commands.

## The brief's questions

- **Hidden-path reader in Wave 1: right.** Both `install_state`s call it (D1 step 3; 2.3, 2.4) and 3.3 builds `H` and
  `F` from it; 1.4 is Wave 1's only task on `install_mode.py`.
- **`run_checks.py` over Waves 2 and 3: sound.** 2.3/3.3 and 2.1/3.1 share a file only across consecutive waves, and
  Wave 2 leaves the inventory as today (0.2's `inventory` ignores `install`). Its one cost is C1.
- **E2E in Wave 3: right.** It needs 1.4, 2.3, 2.4 and 3.3. Its red is today's inventory in a no-commit clone, which
  fails step 4's `=== FAILED CHECKS` assertion.
- **Rule 8 in Wave 1: right.** 1.3 and 1.5 depend on no code, and the prompt reaches a target only through a release.
- **`sys.path` line in 0.3: needed.** 2.2 imports `install_mode` for the `Clone.at` stand-in, and nothing else puts
  `src/payload/scripts` on `sys.path` (`pyproject.toml` sets only `testpaths`). `test_run_tests_imports_suite_slot`
  stays green: its probe already puts that directory first, and the insertion is conditional as in `run_checks.py`.
  It also makes `suite_slot` the real one in every by-path load: C2.
- **Five ledger rows: right.** Residuals has five bullets and routes two items elsewhere: the baseline item to #179,
  whose open questions already ask whether "the secret scan stay[s], with a baseline held outside the tree", and
  `-n auto` to the open row "run_checks tests workers" of `docs/findings-ledger.md`.
- **No issue-comment task: right.** #179 holds the one residual that names an issue; #177's T9 posted on #172 only
  "where #172 does not already hold it". Phase notes (`issue-tracking.md`) are the orchestrator's, not a task's.

## Findings

### B1 — 1.2 is never red: Wave 0 already gives its constants their final values
Severity: B
Location: tasks.md § Wave 0 task 0.2; § Wave 1 task 1.2; § Every wave, "Red for the right reason"; § Coverage, AC-3.2
Defect: 0.2 gives `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` their design values, so both AC-3.2 tests
pass in Wave 1's red run (1.2: "Both pass in the red run") and the Coverage row pairs TEST 1.2 with IMPL 0.2, a wave
earlier; no capture shows either test can fail, and VERIFY's per-wave mutant (`spec-phase-implement.md`) never reverts
the values under 1.2.
Material-because: unmaintainable-by-rule `.claude/specs/_workflow/phases/spec-phase-tasks.md` ("Every TEST task
precedes the IMPL task it pairs with"), for AC-3.2.
Proposed-edit: 0.2: "`FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS` (D4), each empty;" with the other constants
keeping their design values. 1.2: replace "Both pass in the red run, Wave 0 giving the design values." by "Both fail
in the red run on their assertion." Add "- [ ] 1.6 IMPL: D4's `FRAMEWORK_RUFF_SETTINGS` and `FRAMEWORK_BANDIT_SKIPS`
with their design values. — Files: `src/payload/scripts/run_checks.py` — Validates: AC-3.2" (no other Wave 1 task owns
that file). "Red for the right reason": delete ", or read a constant Wave 0 gives its design value,". Coverage AC-3.2:
IMPL "1.6".

### C1 — D3's read lands in Wave 2, but its rules are first tested in Wave 3
Severity: C
Location: tasks.md § Wave 2 tasks 2.1, 2.3; § Wave 3 tasks 3.1, 3.3; § Coverage, AC-2.1, AC-2.2
Defect: 2.3 builds D3's header rule, the `setup.cfg` `[mypy]` rule and the `.bandit` `exclude` read. Wave 2 tests them
only through 2.1's refusal row for a directory named `pyproject.toml`. The rules are first asserted by 3.1's
`test_target_halves_take_the_target_configuration`, a wave after the code exists.
Proposed-edit: move "and D3's `TargetConfiguration` read" and the unreadable-configuration row of § Error handling
from 2.3 to 3.3. Move the `pyproject.toml`-directory row of `test_an_unreadable_state_refuses_before_any_check` from
2.1 to 3.1, and add AC-6.2 to the `Validates:` of 3.1 and 3.3. Until 3.3 lands, 2.3's `NoCommitInstall` carries 0.2's
`TargetConfiguration` with no tool configured (its defaults).

### C2 — 2.2 leaves `suite_slot` real
Severity: C
Location: tasks.md § Wave 2 task 2.2
Defect: `run_tests.main` enters `suite_slot`, which "blocks until a slot is free", whenever `needs_slot(extra)` holds,
that is, with no test-file argument. 2.2 replaces only `subprocess.call`. So a 2.2 test that runs `main` past
`--print-command` with no file argument takes a slot of the per-user lock directory. `test_suite_semaphore.py` forbids
that for every test (`PER_USER_LOCK_DIR_REACHED`). In CI's `tests` leg, where the default cap is `max(1, cores // 4)`,
such a test waits on the slot that the enclosing `run_tests.py` run holds.
Proposed-edit: in 2.2, after "with the `Clone.at` stand-in", add ", `suite_slot` replaced through `monkeypatch` by a
stand-in so no test takes a slot of the per-user lock directory".

### C3 — The green capture's Grep, if it matches file names, pulls in suites CI runs elsewhere
Severity: C
Location: tasks.md § Every wave, "Captures"
Defect: matched by file name, "every `test/` module that names a file the wave's IMPL tasks edit" takes in the `Run:`
lines of `test/e2e/e2e_runner_deployed.py` (`scripts/run_checks.py`, AWS) and of `test/forge/forge_ci_search.py` and
`test/cdk/test_app.py` (`scripts/run_tests.py`, credentials or CDK). pytest collects a file passed by path whatever its
name.
Proposed-edit: "every `test/` module that names the product path (`src/payload/scripts/<name>`,
`prompts/setup-claude.txt`, `docs/forLLMConsumption.md`) of a file the wave's IMPL tasks edit, found with Grep".

### D1 — 3.5's hidden-path row drops one clause of its bullet
Severity: D
Location: tasks.md § Wave 3 task 3.5
Defect: the Residuals bullet also says "no secret scan reads a tracked framework file", and the row's list omits it.
Proposed-edit: "the hidden-path limits of D2, bandit's `-x`, the target halves and the secret scan".

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B)
