# Decision Log

## DL-001 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** Open question 1: a tool with no configuration file at the target root judges none of the target's source and passes with a note; it never runs on defaults or a user-level profile.
**Driver:** Issue #180 Ask (the target's own profile governs the target's source); research report §8 item 4 (checks run locally at push time).
**Alternatives considered:** run on the tool's defaults — a profile the target never chose; fail the check — blocks every push with no finding.
**Evidence:** docs.astral.sh/ruff/configuration/ (default and user-level fallback); mypy.readthedocs.io/en/stable/config_file.html; `run_checks.py` `e2e_argv` (pass-with-note precedent)
**Artifacts touched:** requirements.md, design.md

## DL-002 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** Open question 2: the mode is #177's record via `install_mode.read_mode`; the framework profile is passed by flag from `run_checks.py` constants (ruff `--isolated --config`, bandit `-s`), the hook suite keeps its hidden `pytest.ini`, mypy needs none.
**Driver:** Issue #180 AC-3 ("passed by flag or read from a file outside the tracked tree").
**Alternatives considered:** a profile file in the hidden install — none is installed; ruff `--config <file>` — refused beside `--isolated`; a second record in the git common directory — the install would have to write it.
**Evidence:** ruff `crates/ruff/src/args.rs` `ConfigArguments::from_cli_arguments`; bandit.readthedocs.io/en/latest/config.html; `framework_installer/layout.json` (`src/hooks/` row excludes `ruff.toml`)
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** Framework paths are the anchored, wildcard-free, existing entries of the clone's exclude file (new `install_mode.hidden_paths`); target halves exclude them additively, framework halves judge the `.py` files among them.
**Driver:** Issue #180 work item 2; #177 AC-2.2 (every created path has an entry).
**Alternatives considered:** the installer layout — not installed by setup; ruff `respect-gitignore` alone — mypy and bandit read no ignore file; explicit tracked-file lists — bypass mypy's and bandit's exclusions.
**Evidence:** `prompts/setup-claude.txt` Rule 8; `.claude/specs/issue-177-no-commit-install-question/prompts.md`; bandit.readthedocs.io/en/latest/man/bandit.html `-x`
**Artifacts touched:** requirements.md, design.md

## DL-004 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** Reports stay under the framework root's `reports/`, hidden by Rule 8's `/reports/` entry; the scripts write no exclude entry.
**Driver:** Issue #180 AC-5.
**Alternatives considered:** the git common directory — shared by every worktree, and CI reads `reports/`; the scripts adding the entry — a second writer of the exclude file.
**Evidence:** `prompts/setup-claude.txt` Rule 8 (kept `/reports/` line); `run_checks.py` `REPORTS_DIR`; `.github/workflows/ci.yml` (`path: reports/`)
**Artifacts touched:** requirements.md, design.md

## DL-005 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** The no-commit secret scan runs against a copy of the target's `.secrets.baseline` under `reports/`.
**Driver:** Issue #180 AC-1 (no tracked file changes); the hook rewrites the baseline it is given.
**Alternatives considered:** the tracked baseline — rewritten; no scan — drops a configured check.
**Evidence:** Yelp/detect-secrets `detect_secrets/pre_commit_hook.py` (`baseline.save_to_file`)
**Artifacts touched:** requirements.md, design.md

## DL-006 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** No-commit `run_tests.py` adds no coverage option and passes `--ignore=` per hidden path.
**Driver:** Issue #180 AC-4 (a coverage gate only where the target declares one; the target's tests).
**Alternatives considered:** a gate from the target's `fail_under` — no TOML parser on Python 3.9 and pytest-cov documents no such read; no `--ignore` — hidden framework tests would run.
**Evidence:** pytest-cov.readthedocs.io/en/latest/config.html; pytest `src/_pytest/main.py` `pytest_ignore_collect`
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** Rule 8's rows naming #180 (Part 4; Part 11 items 4 and 5) are restated as the no-commit steps this change provides.
**Driver:** Issue #180 work item 3; #177 AC-2.3.
**Alternatives considered:** leave the rows — they name a closed issue for a step it provides.
**Evidence:** `prompts/setup-claude.txt` Rule 8 table; `test/test_install_mode_texts.py` `DIVERGING_STEPS`, `SKIP_ISSUES`
**Artifacts touched:** requirements.md, design.md

## DL-008 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** A missing `install_mode.py` or a non-clone directory runs as committed (the second with a stderr line); a malformed record, an unreadable file or another import failure refuses before any command.
**Driver:** Issue #180 UB-1; `prompts/setup-claude.txt` Rule 6 (a non-git target installs committed).
**Alternatives considered:** refuse on every unread state — breaks installs older than #177; fall back on every error — a malformed record would run committed lines in a no-commit clone.
**Evidence:** `install_mode.py` `read_mode`, `NotAGitRepositoryError`, `ModeRecordError`; `run_checks.py` `EXIT_ROOT_REFUSED`
**Artifacts touched:** requirements.md, design.md

## DL-009 — 2026-12-30T21:02:31Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check is `src/payload/test/test_run_checks_no_commit_e2e.py`, run by the `verify` job's `tests` leg, its children given a home directory of their own.
**Driver:** Issue #180 work item 5 (CI's `tests` group); the nested suite must not wait on the slot its parent holds.
**Alternatives considered:** `test/e2e_installer/` and `installer-e2e` — the issue names the `tests` group.
**Evidence:** `pyproject.toml` `testpaths`; `.github/workflows/ci.yml` job `verify`; `suite_semaphore.py` `default_lock_dir`
**Artifacts touched:** requirements.md, design.md

## DL-010 — 2026-12-30T21:41:58Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The no-commit secret scan runs against a copy under `reports/`, its file list leaves out every file named `.secrets.baseline`, and the hook's exit 3 on the copy is a pass.
**Driver:** spec-review A1, A2; best-practice A1, B1; security B1 (the copy's path disables `is_baseline_file`; a rewritten copy exits 3 on every run).
**Alternatives considered:** scan the tracked baseline — the hook rewrites it; keep exit 3 a failure — it recurs on every run with no finding, since the copy is refreshed.
**Evidence:** detect-secrets `filters/common.py` `is_baseline_file`, `settings.py` `configure_settings_from_baseline`, `pre_commit_hook.py` `main`, `should_update_baseline`
**Supersedes:** DL-005
**Artifacts touched:** requirements.md, design.md

## DL-011 — 2026-12-30T21:41:58Z — issue-work-orchestrator — phase:DESIGN

**Decision:** No-commit `run_tests.py` adds no coverage option and passes `--ignore=` per hidden path; the Part 4 install names `pytest-cov` where the target's `addopts` carries `--cov`.
**Driver:** Issue #180 AC-4; best-practice C1 (DL-006's pytest-cov claim is wrong), C2 (a target's `--cov` without the plugin exits 4).
**Alternatives considered:** a gate from the target's `fail_under` — pytest-cov applies it whenever the target's own options start coverage; no `--ignore` — hidden framework tests would run.
**Evidence:** pytest-cov `pytest_cov/plugin.py` (`cov_config.fail_under`); pytest `src/_pytest/main.py` `pytest_ignore_collect`
**Supersedes:** DL-006
**Artifacts touched:** design.md

## DL-012 — 2026-12-30T21:41:58Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Design iteration 01's nine root causes are closed by restatement: baseline file list, exit 3 a pass, mypy `--exclude=` of H(`src`), `.bandit` `exclude` first in `-x`, `--no-fix --no-fix-only`, `lint.ignore` before `lint.select`, plain-text profile test, reused `child_environment()`, exact test oracles.
**Driver:** spec-review A1, A2, B1; best-practice A1, A2, A3, B1; security B1; devops B1; standards B1, B2; test-architect B1, B2, B3.
**Evidence:** review/<lane>/iteration-01.md for the six lanes; ruff `check --help` (`--fix-only` implies `--fix`); mypy `modulefinder.py` `matches_exclude`; bandit `cli/main.py` `_log_option_source`; `test/test_mypy_baseline.py` `split_tables`
**Artifacts touched:** requirements.md, design.md
