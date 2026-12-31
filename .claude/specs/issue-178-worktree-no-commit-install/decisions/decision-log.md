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

## DL-007 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** The step is a new verb, `install_mode.py worktree-install --path WORKTREE`, run from the main checkout's top; the readers it shares with `companion bind` take a `command` keyword.
**Driver:** AC-1.3; `hidden_paths`, `found_set` and `_runtime_roots` already live in `install_mode.py`.
**Alternatives considered:** a new `scripts/worktree_install.py` (a new copy and exclude entry, repeats the reader); a `hooks.py` subcommand (`hooks.HERE` is the copy that runs); a shell copy in the texts (not cross-platform, refuses no tracked path); `.worktreeinclude` (not honoured for a plain `git worktree add`).
**Evidence:** `src/payload/scripts/install_mode.py` `hidden_paths`, `_runtime_roots`, `found_set`, `_refuse_not_main_top`; requirements "Open questions resolved" 2
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** The carried install is a copy; no symlink, junction or hard link is created.
**Driver:** AC-6.1, AC-3.3, AC-2.1; research/worktree-install.md § 5.
**Alternatives considered:** POSIX symlink (Claude Code refuses a `.claude` symlink; a rules link is an external import); Windows symlink (needs privilege); junction (no Python API; older Git for Windows deletes the target on remove); hard link (edits are shared).
**Evidence:** code.claude.com/docs/en/worktrees "Worktree creation fails on a symlinked path"; docs.python.org `os.symlink`; github.com/git-for-windows/git/pull/6151; `src/hooks/hooks.py` `HERE`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** Carry only the hidden untracked files under `.claude/hooks/`, `.claude/rules/` and the hidden `scripts/` entries (plus the Windows settings file); carry no `credentials/`, `CLAUDE.local.md`, `.claude/docs/`, `.mcp.json`, `config/framework.json` or marker.
**Driver:** DL-004's minimum; AC-6.3, AC-6.4.
**Alternatives considered:** also carry `CLAUDE.local.md` and the docs (rejected: selftest reads neither, and a second `CLAUDE.local.md` would load beside the main one).
**Evidence:** `src/payload/scripts/github_wrapper.py` `GIT_CONFIG_FILE`, `_detect_repo`; `src/hooks/hooks.py` `_selftest_checks`, `_hooks_start_line`; `src/payload/scripts/run_checks.py` (`framework_settings.framework_roots` only)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** On Windows, write the worktree's `settings.local.json` from the main checkout's, each present `TMPDIR`/`TEMP`/`TMP` value pointed at `<worktree>/tmp/os-temp`; on other OSes write none.
**Driver:** AC-2.5.
**Alternatives considered:** run `registration --local --no-commit` in the worktree (drops `permissions`, needs a hook interpreter); write the file on every OS (nobody reads it on macOS or Linux).
**Evidence:** `src/hooks/hooklib.py` `_local_settings_root`; code.claude.com/docs/en/settings "Where Claude Code keeps the local file in a git repository"; `src/hooks/gate_scoped_temp.py` `run`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** Judge every refusal before any write, refuse any existing destination, and undo the run's own writes when a write fails.
**Driver:** AC-4.1, AC-6.2; DL-005.
**Alternatives considered:** accept a destination with equal bytes, as `companion bind` `_planned` does (rejected: the flows never re-run the step).
**Evidence:** `src/payload/scripts/framework_settings.py` `write_atomically`; `install_mode._planned`, `_nearest_existing`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** No teardown verb; a plain `git worktree remove` takes the carried install, and the teardown texts only gain a clause.
**Driver:** AC-3.1, AC-3.2, UB-1.
**Alternatives considered:** a `worktree-uninstall` verb (adds a command to four teardowns and protects nothing).
**Evidence:** git builtin/worktree.c `check_clean_worktree` (`--untracked-files=normal`, no `--ignored`), `delete_git_work_tree`; git-scm.com/docs/gitrepository-layout `info`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** The step and its `get` condition go right after the add, inside `/work-issue` Step 3 and at the end of `## PREPARE` step 2 (no renumbering); the two rework sentences that cut off `origin/<main>` point back to those steps.
**Driver:** AC-1.1, AC-1.3, AC-4.2, AC-7.1, UB-4.
**Alternatives considered:** a new PREPARE step 3 (rejected: renumbering breaks the "PREPARE step 2" references).
**Evidence:** `clients/claude/commands/work-issue.md` Step 3, Step 8; `clients/claude/agents/issue-work-orchestrator.md` `## PREPARE`, `## MERGE_CLEANUP`; `src/hooks/gate_claim.py` `WORKTREE_ADD_RE`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2026-12-31T23:04:12Z — spec-author — phase:DESIGN

**Decision:** Update `test/test_companion_texts.py` `RULE_8_TEXT` to the new Rule 8 text.
**Driver:** AC-7.2 changes text that `test_rule_8_keeps_its_text` pins whole.
**Alternatives considered:** none
**Evidence:** `test/test_companion_texts.py` `RULE_8_TEXT`, `test_rule_8_keeps_its_text`
**Supersedes:** none
**Artifacts touched:** design.md
