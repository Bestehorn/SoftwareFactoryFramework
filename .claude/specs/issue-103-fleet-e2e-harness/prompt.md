# Prompt — issue #103: build the fleet end-to-end harness: a fake claude, ephemeral repositories and a CI job

Source: GitHub issue #103 (child F6 of #89, milestone "Fleet M0 Proof and primitives"), derived without an
interview (`qa_log.md`). Operator's filing prompt, verbatim: "File ALL issues using the issue intake agent. They will
be picked up separately by a worker."

Type: FEATURE.
Tier: M, as filed. This is new test infrastructure (a fake client, scenarios and a CI job), and how the fake runs
the real hooks is a design choice.

## Goal

Every keeper issue adds its end-to-end scenario to one harness (`always-test-e2e.md`). The harness has three parts:

- A standard-library fake `claude`. It accepts a fleet leg's flags, writes stream-json, runs the project's real
  registered hooks, and follows a per-test script.
- Its scenarios. Each runs in a clone that X1's shared fixture installs the framework into, on an `sff-test-*`
  repository created and deleted per scenario.
- A CI job that runs them.

## Scope (the ask)

1. `test/e2e/fake_claude.py`.
   - Flags: `-p`, `--session-id`, `--resume`, `--output-format stream-json`, `--verbose`, `--settings` and
     `--max-turns`.
   - It writes stream-json events.
   - It runs the project's registered SessionStart, PreToolUse and Stop hooks with the documented payload shapes
     (AC-1).
2. The fake's per-test script: finish, park on an event, ask a question, hang, exit with a given API-error category,
   or run with its Stop gate disabled (AC-2).
3. `test/e2e/pytest.ini` and `conftest.py`. Each scenario creates its own `sff-test-*` repository with X1's
   installed-clone fixture and deletes it whether it passes or fails (AC-3).
4. The default test run does not collect the scenarios; `run_checks.py --group e2e` runs them (AC-4).
5. The first scenario starts the fake client in an installed clone and asserts that the real SessionStart and Stop
   hooks ran.
6. `.github/workflows/ci.yml` gains an e2e job on ubuntu-latest.
   - It writes both forge test credentials into credential files: the GitHub one the `forge` job uses and the
     GitLab one the `forge-gitlab` job uses.
   - It runs `run_checks.py --group e2e`.
   - The report job fails unless the e2e job succeeded (AC-5).

## Out of scope

- The keeper itself and its scenarios (K1 #107 onwards add their own).
- X1's fixture itself (#99, closed, reused as is).
- GitLab scenarios: the GitLab credential is only written, so a later scenario needs no workflow edit.

## Integration points

- `test/e2e/` (it exists: `pytest.ini`, `conftest.py`, `e2e_runner_deployed.py`): the new `fake_claude.py` and the
  first scenario.
- `test/fleet_support/installed_clone.py` (X1 #99): the shared installed-clone fixture.
- `src/payload/scripts/run_checks.py`: `e2e_argv`, `E2E_DIR`, `ON_REQUEST_GROUPS`, the existing e2e group, unchanged.
- `.github/workflows/ci.yml`: this repository's own file (`config/toolchain.json` lists it as not installed). It
  holds the jobs `forge` and `forge-gitlab` (with their credential steps) and `report`; the new e2e job goes beside
  them.

## Tests

The harness is the end-to-end check. Its first scenario runs in the new e2e CI job and asserts on the real hooks.
The fake's flag parsing, stream-json output and script following get default-suite unit tests.

## Sources

- `docs/reports/fleet-keeper-design-2026-12-04.md` §5.8.
- `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 F6.
- Related, closed: #10 (the ephemeral `sff-test-*` forge integration suite), #99 (X1).
