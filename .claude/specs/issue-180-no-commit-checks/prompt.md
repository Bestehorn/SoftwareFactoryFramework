# Prompt — issue #180: run the checks without editing the target's pyproject.toml

Source: GitHub issue #180 (child N3 of #166, plan key N3), filed by issue intake on 2026-12-27 when the operator split
#166: "Split 166 into child issues using the issue intake agent". Worked under `/auto-work`, claimed on 2026-12-30.

Type: FEATURE.
Tier: M, as the issue states: two scripts gain a configuration source outside the tree, with a design choice.

## Goal

Setup merges ruff, mypy, pytest and bandit sections and dev extras into the target's `pyproject.toml`
(`prompts/setup-claude.txt` Part 4). In the no-commit mode (#177) that file is not edited, and `run_checks.py` and
`run_tests.py` must still work: what the framework needs arrives by flag or from a file outside the tracked tree, and
the target's own lint and test profile, not the framework's, governs the target's source. Scoped to Claude Code.

## Scope (the ask)

1. Give both scripts the mode and, per check, its configuration source and paths.
2. Separate framework paths from target paths in the lint and security checks.
3. Name where the tools are installed from without the dev extras.
4. Unit tests: `src/payload/test/test_run_checks.py`, and tests for `run_tests.py`.
5. An end-to-end test in CI's `tests` group: a temporary git repository whose `pyproject.toml` carries its own lint
   profile, the scripts placed as a hidden install and run as child processes; the target's profile decides the
   target's findings, `pyproject.toml` is byte-identical, `git status --porcelain` prints nothing.

Open questions the spec settles: where a target does not use a tool, does the check run on defaults or leave the
target's source alone; which file outside the tracked tree carries the mode and the framework's profile.

## Out of scope

The git hooks outside the tree (N4, #179). Kiro (#194 to #196). The companion repository and its CI (stage 2).

## Integration points

- `src/payload/scripts/run_checks.py`: `ruff_check_argv`, `ruff_format_argv`, the `mypy` entry of `CHECKS`,
  `LINT_PATHS`, `BANDIT_PATHS`, `bandit_argv`, `DETECT_SECRETS_ARGS`, `BANDIT_REPORT`, `E2E_DIR`, `HOOK_TESTS_DIR`,
  the `tests` entry.
- `src/payload/scripts/run_tests.py`: `build_command`, `COVERAGE_SOURCE`, `COVERAGE_THRESHOLD`, `require_pytest`.
- `src/payload/scripts/install_mode.py` (#177): the mode record and the clone's exclude file.
- `prompts/setup-claude.txt` Rule 8: the rows that name #180.

## Sources

`docs/reports/no-commit-install-research-2026-12-19.md` §3.1, §3.2, §7 item 2 and §8 (hidden in the tree first; until
the companion exists, the full checks run locally at push time, disclosed as local runs; both kinds of target in scope).
The report names ruff, mypy and pytest only; the code adds bandit, the secret-scan baseline and the coverage gate.
