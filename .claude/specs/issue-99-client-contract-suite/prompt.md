# Prompt — issue #99, the client-contract suite (plan key X1)

Tier: M — the issue's own tier: a new committed suite, the shared installed-clone fixture and a CI job covering several
assumptions, with design choices (how a scenario becomes a registered run under `claude -p`, which user runs the
client, how a refuted assumption is recorded).

Kind: FEATURE.

Derived from issue #99 (body, work items, comments to 2026-12-29); the interview was skipped (`qa_log.md`).

## Goal

Before the Claude runtime of the fleet is built, prove or refute the headless Claude Code behaviour it rests on, with
committed tests that drive a real `claude -p` (never `--bare`) in a clone of an ephemeral `sff-test-*` repository into
which one shared fixture installs the framework. The suite's CI job runs on the CodeBuild runner of plan §11 that
issue #99's first half deployed (PR 189 as 4d451ed, PR 202 as d27dd6c): project `sff-github-actions-runner-dev`, role
`sff-codebuild-runner-role-dev`, region eu-central-1, label
`codebuild-sff-github-actions-runner-dev-${{ github.run_id }}-${{ github.run_attempt }}`.

## Scope (the ask: issue #99 work items 1 to 4, less the runner already deployed)

- `test/client_contract/` (new): its own `pytest.ini` collecting `contract_*.py`, `conftest.py`, the scenarios for the
  issue's AC-1 to AC-4, and schema fixtures of the stream and hook-payload shapes (never raw transcripts).
- `test/fleet_support/installed_clone.py` (new, F6 #103 reuses it): clones an ephemeral `sff-test-*` repository made
  through `test/forge/ephemeral.py`, copies `src/hooks/` into the clone's `.claude/hooks/`, writes `hooks.py
  registration` into its settings, and deletes the repository whether the scenario passes or fails.
- `.github/workflows/client-contract.yml` (new): the job of plan §11 "The job (X1's work)": named `client-contract`, no
  `run-name:`, on pull requests touching `test/client_contract/` or the keeper package and weekly; the runner label
  above; `permissions: contents: read`; no AWS step and no cache; the probe step; the suite run as the build's own
  user (DL-002, DL-003: no bypass mode, so no second user); the `--settings` file with the Bedrock env block and the
  eu. model pins of plan §11 "The account" step 2;
  the current Claude Code release installed unpinned with its version recorded and updates off; `SFF_TEST_TOKEN`
  written as the forge job of `.github/workflows/ci.yml` writes it, readable by the suite user.
- `.claude/rules/project-specific.md`: reconcile its toolchain row for `.github/workflows/` with
  `config/toolchain.json`'s `not_installed` note (neither file is in the manifest).
- `docs/reports/fleet-keeper-design-2026-12-04.md` §6: dated results; every verdict on #89; before any of them starts,
  revise the filed issues a verdict changes (H1 #104, G2 #108, K2 #110, CAP #127, and the placement of V1 #121 and
  V2 #130, with the edge changes the issue's item 4 names if §6.1 is refuted).

## Out of scope

- The runner infrastructure (CDK app, token, webhook): delivered by PR 189 and PR 202.
- The runner token's "Commit statuses" right: an operator question posted on #99 on 2026-12-29; the job does not
  depend on it (probe run 52507659211 succeeded without it).
- Everything else in the plan: the keeper, the fleet settings, other clients (KR1, CX1 add their own scenarios later).

## Integration points (by path and symbol; the spec author confirms each)

- `test/forge/ephemeral.py`, `test/forge/write_credential.py`, `test/forge/pytest.ini`, `test/forge/conftest.py`.
- `src/hooks/hooks.py` `registration`; the session-register gate and the issue-loop Stop gate under `src/hooks/`.
- `cdk/` names and limits (`cdk/runner_stack.py`, `config/aws_accounts.json`), `docs/aws-runner.md`.
- Plan §11 "The job (X1's work)", "Not verified" and "The account"; design note §2 Hook check, §6.1, §6.2, §6.5,
  §6.7, §8.

## Tests and end-to-end check

Each acceptance criterion and unchanged-behaviour clause has a test. The offline parts (the fixture's install logic,
the schema fixtures' validator, the workflow's shape: name, no `run-name:`, triggers, label, permissions, no cache)
run in the default suite. The suite is itself the end-to-end check: real `claude -p` sessions against ephemeral
`sff-test-*` repositories in the new client-contract CI job, which never runs in the default collection.
