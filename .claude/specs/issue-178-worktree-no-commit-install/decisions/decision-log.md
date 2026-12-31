# Decision Log

## DL-001 — 2026-12-31T22:23:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: requirements, design and tasks under the M caps, the full panel, waves.
**Driver:** the issue's ask is a step in two worktree flows (`/work-issue`, the orchestrator's PREPARE) plus its teardown and a copy-or-link design choice; several components, one new interface at most.
**Alternatives considered:** tier S (rejected: the copy-or-link choice and two flows plus teardown are a design across components).
**Evidence:** issue #178 body, line "Tier: M"; `.claude/rules/proportionality.md` tier table
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-31T22:44:45Z — spec-author — phase:REQUIREMENTS

**Decision:** The end-to-end check is run by the `installer-e2e` job of `.github/workflows/ci.yml`, unchanged; no `templates/ci/` job is named.
**Driver:** a Grep of `templates/ci/` for `installer-e2e` matched nothing.
**Alternatives considered:** a `templates/ci/` job (none exists; `config/toolchain.json` notes ".github/workflows/ci.yml is the project's own").
**Evidence:** `.github/workflows/ci.yml` `jobs.installer-e2e`; `test/e2e_installer/pytest.ini` `python_files`; `test/test_framework_install_ci_job.py` `E2E_COMMAND`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-003 — 2026-12-31T22:44:45Z — spec-author — phase:REQUIREMENTS

**Decision:** The update worktrees (UPDATE item 2, framework-update.md item 3, update.txt step 3, `ModeStep._settings_pull_request`) go to #183; the steward's train worktree goes to #172.
**Driver:** the issue's open question 3, decided from the sites.
**Alternatives considered:** carry the install into the update worktrees here (rejected: they exist only to update the install, which Rule 8 assigns to #183).
**Evidence:** `prompts/setup-claude.txt` Rule 8 rows "Part 5.3: framework_update_issue.py labels" (skipped: #183) and "Part 7.1" (skipped: #172)
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-004 — 2026-12-31T22:44:45Z — spec-author — phase:REQUIREMENTS

**Decision:** Requirements fix the minimum carried set (`.claude/hooks/`, `.claude/rules/`, the hidden `scripts/` paths, the Windows local settings file); everything else carried is the design's choice.
**Driver:** the ask names these; the issue's open question 1.
**Alternatives considered:** the whole set left to design (AC-2 testable only through selftest); carrying agents, commands and skills (rejected: documented read-through from the main checkout).
**Evidence:** code.claude.com/docs/en/worktrees "What worktrees share with the main checkout"; code.claude.com/docs/en/settings "Where Claude Code keeps the local file in a git repository"; `hooklib.local_settings_file`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-005 — 2026-12-31T22:44:45Z — spec-author — phase:REQUIREMENTS

**Decision:** A failed step or an unreadable mode removes the per-issue worktree and escalates once as a hard blocker, the error quoted on the issue.
**Driver:** the issue's AC-4 ("SHALL not work in that worktree"); `keep-git-clean.md` (no stale worktree).
**Alternatives considered:** keep the half-populated worktree for inspection (rejected: a stale worktree; the quoted error keeps the diagnosis).
**Evidence:** `clients/claude/commands/work-issue.md` "Escalation and the ambiguous-issue path"; `clients/claude/agents/issue-work-orchestrator.md` `# Escalation`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-006 — 2026-12-31T22:44:45Z — spec-author — phase:REQUIREMENTS

**Decision:** The step runs in the no-commit mode whether or not a companion is bound.
**Driver:** the ask ("In that mode a worktree the framework creates must carry a working install").
**Alternatives considered:** stage 1 only (rejected: with a companion bound the launcher reaches the companion's hooks, but the rules and the Windows local settings file still load from the worktree).
**Evidence:** `src/hooks/hooks.py` comment above `LAUNCHER`; `src/payload/scripts/install_mode.py` USAGE `companion bind`; `prompts/setup-claude.txt` Rule 9 "The bind"
**Supersedes:** none
**Artifacts touched:** requirements.md
