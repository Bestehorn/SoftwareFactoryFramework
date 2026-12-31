# Prompts — issue #180

## 2026-12-27 — the operator (the split that filed #180)

Split 166 into child issues using the issue intake agent

## 2026-12-27 — the body of issue #180, as intake wrote it (the driving prompt)

````markdown
Origin: human-request
Subject: product
Filing-rationale: HUMAN-REQUEST — child N3 of #166, split at the operator's request on 2026-12-27
Tier: M — two scripts gain a configuration source outside the tree, with a design choice
Parent: #166
Plan-key: N3

## Ask

Setup merges ruff, mypy, pytest and bandit sections and dev extras into the target's `pyproject.toml` (`prompts/setup-claude.txt` Part 4). In the no-commit mode that file is not edited, and `run_checks.py` and `run_tests.py` must still work: what the framework needs arrives by flag or from a file outside the tracked tree, and the target's own lint and test profile, not the framework's, governs the target's source. Scoped to Claude Code.

> Split 166 into child issues using the issue intake agent

## Where

- `src/payload/scripts/run_checks.py` — `ruff_check_argv`, `ruff_format_argv`, the `mypy` entry of `CHECKS`: no configuration flag; `LINT_PATHS` and `BANDIT_PATHS` name `scripts` and `test`, where a hidden install puts framework files beside the target's.
- same file — `bandit_argv`, `DETECT_SECRETS_ARGS`: `-c pyproject.toml` whenever that file exists; the baseline is `.secrets.baseline` in the current directory.
- same file — `BANDIT_REPORT`, `E2E_DIR`, `HOOK_TESTS_DIR`, the `tests` entry: `reports/`, `test/e2e`, `.claude/hooks/tests` and `scripts/run_tests.py` resolve against the current directory.
- `src/payload/scripts/run_tests.py` — `build_command`, `COVERAGE_SOURCE`, `COVERAGE_THRESHOLD`, `require_pytest`: `--coverage` sets `--cov=src` and the framework's threshold; the missing-tool message names the target's `.[dev]` extra.

## Acceptance criteria (draft)

- AC-1 WHILE the no-commit mode is installed, WHEN either script runs, it SHALL need no framework-written section of the target's `pyproject.toml` and SHALL change no tracked file.
- AC-2 WHILE in the no-commit mode, the lint, type and security checks SHALL judge the target's source by the target's own configuration.
- AC-3 WHILE in the no-commit mode, framework files in the tree SHALL be judged by the framework's profile, passed by flag or read from a file outside the tracked tree.
- AC-4 WHILE in the no-commit mode, `run_tests.py` SHALL run the target's tests under the target's own pytest configuration and SHALL apply a coverage gate only where the target declares one.
- AC-5 WHILE in the no-commit mode, every report the scripts write SHALL land on a path `git status --porcelain` does not show.

## Unchanged behaviour (draft)

- UB-1 In the committed install both scripts SHALL CONTINUE TO build the command lines they build today.
- UB-2 Both scripts SHALL CONTINUE TO report every failure of a run: no fail-fast, bounded local workers.

## Work items

- [ ] Give both scripts the mode and, per check, its configuration source and paths
- [ ] Separate framework paths from target paths in the lint and security checks
- [ ] Name where the tools are installed from without the dev extras
- [ ] Unit tests: `src/payload/test/test_run_checks.py`, and tests for `run_tests.py`
- [ ] End-to-end test in CI's `tests` group: a temporary git repository whose `pyproject.toml` carries its own lint profile, the scripts placed as a hidden install and run as child processes; the target's profile decides the target's findings, `pyproject.toml` is byte-identical, `git status --porcelain` prints nothing

## Depends on

- N1, Install question and the no-commit install path in the Claude setup prompt.
- Not here: the hooks of N4, Git hooks outside the tree that chain to the target's own.

## Open questions

- Where a target does not use a tool (no mypy, flake8 instead of ruff), does the check run on defaults or leave target source alone?
- Which file outside the tracked tree carries the mode and the framework's profile?

## Source

- `docs/reports/no-commit-install-research-2026-12-19.md` §3.1, §3.2, §7 item 2; it names ruff, mypy and pytest only, the code adds bandit, the secret-scan baseline and the coverage gate.
````

## 2026-12-30 — the operator (starting this run)

/auto-work

## 2026-12-30 — the orchestrator

Claimed issue #180 at 2026-12-30T20:38Z (run 2fb3d344) on branch `issue-180-no-commit-checks`, cut off origin/main
283b33a, in the worktree `.claude/worktrees/issue-180`; its dependency N1 (#177) and #181 are closed. Tier M, as the
issue states. The open questions are settled in the spec from #177's `install_mode.py` and the decisions in
`docs/reports/no-commit-install-research-2026-12-19.md` §8, each choice in the spec's decision log.

## 2026-12-30 — the spec author (requirements and design)

Wrote `prompt.md`, `requirements.md` and `design.md`. Both scripts read #177's mode once through
`install_mode.read_mode`; in the no-commit mode each lint and security check becomes a target half, run on the target's
own configuration and only where the target configures the tool (DL-001), and a framework half, run on the framework
files by the framework's profile passed by flag (DL-002). The framework files are the hidden paths of the clone's
exclude file, read by a new `install_mode.hidden_paths` (DL-003). Reports stay under `reports/`, hidden by Rule 8's
entry (DL-004); the secret scan runs against a copy of the target's baseline (DL-005); `run_tests.py` adds no coverage
option and keeps the hidden paths out of collection (DL-006); Rule 8's two rows naming #180 are restated (DL-007); a
mode that cannot be read falls back or refuses by cause (DL-008); the end-to-end module runs in CI's `tests` group
(DL-009).
