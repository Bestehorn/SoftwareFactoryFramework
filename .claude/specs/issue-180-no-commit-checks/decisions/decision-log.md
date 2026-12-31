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

## DL-013 — 2026-12-30T22:14:13Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Downgrade best-practice iteration-02 B1 (mypy follows a target's import into a hidden framework module) to a residual: AC-2.3 is restated as "no check is run on a framework file", and D4 states that mypy may still report on a framework module the target's own code imports.
**Driver:** best-practice iteration-02 B1 vs spec-review iteration-02 C1; `--follow-imports=silent` would override a target's own `follow_imports` setting and silence its followed modules, which AC-2.1 rules out; the scope is frozen (`proportionality.md`).
**Alternatives considered:** add `--follow-imports=silent` when a hidden path sits under `src` — changes the target's configuration (AC-2.1).
**Evidence:** review/best-practice/iteration-02.md#B1 (7 errors in an imported excluded `aws_config.py`); review/spec-review/iteration-02.md#C1
**Artifacts touched:** requirements.md, design.md

## DL-014 — 2026-12-30T22:40:54Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Approve the design as reviewed at iteration 04 (every lane READY, A+B = 0) and move to TASKS; the secret scan leaves out only tracked framework files (security iteration-03 B1 edit).
**Driver:** `review/security/iteration-04.md` and `review/test-architect/iteration-04.md` verdicts READY.
**Evidence:** both lane files (Verdict lines); `review/review-latest.md`.
**Artifacts touched:** design.md, review/review-latest.md

## DL-015 — 2026-12-30T23:24:22Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve tasks.md at tasks iteration 02 (both lanes READY, A+B = 0) and begin IMPLEMENT; 1.2 is made red-capable by stubbing D4's two constants empty in 0.2, with a new IMPL 1.6 setting them, and D3's read moves to Wave 3 so its rules are tested in the wave that builds them.
**Driver:** `review/spec-review/tasks-iteration-01.md#B1` (1.2 never red); its C1 (D3 read tested a wave late).
**Alternatives considered:** keep 1.2 as a guard that passes red — rejected, no capture would show the equality assertion can fail.
**Evidence:** `review/spec-review/tasks-iteration-02.md` and `review/test-architect/tasks-iteration-02.md` (Verdict lines).
**Artifacts touched:** tasks.md, review/review-latest.md

## DL-016 — 2026-12-31T01:34:15Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Leave `summarize_from` printing the committed skipped sentence even in a no-commit clone, as a findings-ledger row. Leave `listed` cutting the ruff framework halves at `LIST_MAX_ARGS`: they are file-list checks, which its docstring says show a head and a count.
**Driver:** the 3.3 implementer's notes: `--summary-from` in a no-commit clone prints `SKIPPED_SENTENCE`, and `--list` cuts the framework ruff commands.
**Alternatives considered:** pass `no_commit` into `summarize_from`: rejected, D5 keeps `summarize_from` unchanged (frozen scope), and the CI report job never runs in a no-commit target.
**Evidence:** `run_checks.py` `summarize_from` (calls `emit_summary(results)`) and `listed` (docstring); `evidence/wave-3-green.txt` (707 passed).
**Artifacts touched:** docs/findings-ledger.md

## DL-017 — 2026-12-31T02:31:21Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Keep `hidden_paths`' containment rule (an entry is hidden only where it resolves strictly below the resolved root; an unresolvable one raises), restate design D2 and the "Hidden paths" residual to it, pin it and the other 13 surviving mutants with test rows, and decline the four D findings.
**Driver:** `review/standards/verify-iteration-01.md#B1` and its C1; `review/adversarial-verifier/verify-iteration-01.md` §2 (14 survivors).
**Alternatives considered:** delete `_resolved` and the `.parents` test so D2 holds as written — rejected, an exclude line could then name a path outside the clone for bandit's `-x` and the `--ignore` list.
**Evidence:** `src/payload/scripts/install_mode.py` `_is_under`, `_resolved` and the module docstring; standards D1–D4 are severity D (no material defect).
**Supersedes:** none
**Artifacts touched:** design.md, requirements.md, src/payload/test/test_install_mode.py, src/payload/test/test_run_checks.py (the ledger row's pointer is valid again once the residual is restated, standards B1)

## DL-018 — 2026-12-31T03:20:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept issue #180 at VERIFY and merge: adversarial iteration 02 VERIFIED, standards iteration 02 READY, security and test-architect READY at iteration 01, and the fix batch added test rows only.
**Driver:** `review/adversarial-verifier/verify-iteration-02.md` (VERIFIED); CI run 52889716921 success on a5355e8.
**Alternatives considered:** re-run the security and test-architect lanes — rejected, the delta touches no source file.
**Evidence:** `review/standards/verify-iteration-02.md` (Verdict: READY); `evidence/REPORT.md`.
**Artifacts touched:** evidence/REPORT.md, tasks.md (F.1)
