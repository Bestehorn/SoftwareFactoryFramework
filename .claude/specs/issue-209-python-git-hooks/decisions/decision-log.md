# Decision Log

## DL-001 — 2026-12-30T14:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M; one PR that adds the Python hooks, setup step and session-start check, proves them with the E2E on Windows and Linux, and removes the bash hooks, `setup-hooks.sh.template` and the bash instructions in the same change.
**Driver:** issue 209 AC-3/AC-4: the removal is conditioned on AC-5 passing on both OSes, which the PR's own `installer-e2e` run on the same head shows.
**Alternatives considered:** a second PR for the removal (one more review and CI cycle for a deletion the same run already proves).
**Evidence:** issue 209 body, Acceptance criteria; `.github/workflows/ci.yml` job `installer-e2e` matrix ubuntu-latest and windows-latest.
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-30T14:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The session-start check repairs a wrong effective `core.hooksPath` itself with `git config --local core.hooksPath .githooks` and prints the setup command only when that write fails; it prints nothing when the setting is right.
**Driver:** AC-2 allows either; the ask is to remove the manual step. Git serializes config writes behind `config.lock`, and a second concurrent writer fails rather than truncating; the empty-config reports found followed crashes, not concurrent git writes.
**Alternatives considered:** print only (chess's gate): leaves the manual step the ask removes, and `gate_tdd` refuses the printed `git config` command.
**Evidence:** git `config.c` `repo_config_set_multivar_in_file_gently` ("locks the config file by creating .git/config.lock"); `src/hooks/gate_scoped_temp.py` (a SessionStart gate that writes its setting and prints CONFIGURED); research of 2026-12-30 (git-scm docs, issue reports).
**Artifacts touched:** none

## DL-003 — 2026-12-30T14:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The setup step and the session-start check leave a no-commit install alone: they read the install mode and do nothing when it is no-commit.
**Driver:** `prompts/setup-claude.txt` Rule 8 rows "Part 2.3: `core.hooksPath` | skipped: #179"; in that mode the effective `core.hooksPath` is deliberately not `.githooks`.
**Alternatives considered:** none.
**Evidence:** `src/payload/scripts/install_mode.py` (the mode record `<common>/framework-install-mode.json`); `test/test_install_mode_texts.py` `test_rule_8_has_a_row_for_each_diverging_step`.
**Artifacts touched:** none

## DL-004 — 2026-12-30T14:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** No chaining to a system or global hooks tool; the local `core.hooksPath` overrides it as the bash setup does today; recorded as a residual.
**Driver:** UB-2 keeps the relative `.githooks`; chaining is not in the ask's criteria; #179 owns chaining for the no-commit mode.
**Alternatives considered:** chain to the foreign hooks path (new behaviour outside the ask).
**Evidence:** `templates/setup-hooks.sh.template` (sets `--local core.hooksPath .githooks`, notes a `--system` value it overrides); git-config FILES precedence ("last value found taking precedence").
**Artifacts touched:** none

## DL-005 — 2026-12-30T14:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Provisionally the hooks start with `#!/usr/bin/env python`; the operator is asked to choose between `python`, `python3` and a shell starter.
**Driver:** Git for Windows runs a hook through its `env.exe`, which looks the named interpreter up on PATH; on this machine `python` is Python 3.14.2 and `python3` is the Store alias; Linux and macOS ship `python3` and often no `python`; config hooks with an absolute path need Git 2.54 (this machine: 2.53).
**Alternatives considered:** `python3`; a two-line `sh` starter (against AC-3); Git config hooks (Git 2.54+).
**Evidence:** git-for-windows `compat/mingw.c` `parse_interpreter`, `mingw_spawnvpe`; `which python python3` and `python3 --version` on this machine; `git --version` 2.53.0.windows.1; issue 209 comment 8223423651.
**Artifacts touched:** qa_log.md

## DL-006 — 2026-12-30T14:14:16Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Accept the requirements' three readings of the ask: the gate prints one line after a successful repair (AC-2.1); a write that takes no effect (a worktree-scope value outranks it) counts as a failed write (AC-1.4, AC-2.2); the E2E covers both the install path and the gate's repair path (AC-5.1, AC-5.2).
**Driver:** AC-2 and AC-5 of issue 209 ("repair it or print", "sets up or repairs"); `always-test-e2e.md` (the gate's repair is new runtime behaviour); git-config precedence (worktree outranks local).
**Alternatives considered:** a silent repair (the operator could not see what changed); one E2E path only (leaves the gate's repair unproven).
**Evidence:** requirements.md AC-1.4, AC-2.1, AC-2.2, AC-5.2; `src/hooks/gate_scoped_temp.py` (prints CONFIGURED after its write).
**Artifacts touched:** requirements.md
