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

## DL-007 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The two hooks are one byte-identical Python program that takes its stage from its own file name.
**Driver:** AC-3.1 and UB-5 (one copy of the framework-root grammar the agreement test compares).
**Alternatives considered:** two programs, each with its own copy of the grammar.
**Evidence:** design.md, the hook program section.
**Artifacts touched:** design.md

## DL-008 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The setup step is one standard-library-only file, `src/payload/scripts/setup_hooks.py`, with its own install-mode reader (a test holds it equal to `install_mode`'s) and a pluggable git runner.
**Driver:** AC-3.2, DL-003; prompt-driven and Kiro installs copy neither `install_mode.py` nor `framework_installer/`.
**Alternatives considered:** importing `install_mode` and the installer package.
**Evidence:** design.md, the setup step section; `prompts/setup-kiro.txt` Part 2.2.
**Artifacts touched:** design.md

## DL-009 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `install` and `apply` call the setup step in process, after their last write and inside `naming_written`, and print nothing more on success.
**Driver:** AC-1.1, AC-1.2; the installer's git-isolation tests and its written-files error naming stay valid.
**Alternatives considered:** a child process, or printing the step's lines (a machine's system value would enter the E2E's expected output).
**Evidence:** `framework_installer/commands.py` `InstallCommand`, `ApplyCommand`.
**Artifacts touched:** design.md

## DL-010 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The session-start gate `src/hooks/gate_git_hooks.py` runs `<framework root>/scripts/setup_hooks.py --session-start` as a child with `-I -X utf8`; exit 0 or 1 when it judged, 3 when it did not.
**Driver:** AC-2.1 to AC-2.3: one implementation of the judgement and the repair.
**Alternatives considered:** judging inside the hook runtime, or loading the script into the dispatcher.
**Evidence:** design.md, the gate section; `src/hooks/gate_scoped_temp.py` precedent.
**Artifacts touched:** design.md

## DL-011 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The setup step is copied by Part 2.2 item 3 (untracked in no-commit), and item 5 is deleted; the Rule 8 row becomes items 1, 2, 4.
**Driver:** UB-10: in no-commit the gate must find the script to stay silent.
**Alternatives considered:** keeping it in item 5 (skipped in no-commit).
**Evidence:** `prompts/setup-claude.txt` Rule 8; `test/test_install_mode_texts.py`.
**Artifacts touched:** design.md

## DL-012 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The `scripts/toolchain_manifest.py` LAYOUT row for `templates/setup-hooks.sh.template` stays until the promotion run.
**Driver:** `test/test_toolchain_manifest.py` `test_regenerating_the_committed_manifest_reproduces_it` rebuilds from the committed release tag, which still holds the template.
**Alternatives considered:** removing the row now (the regeneration test fails).
**Evidence:** `scripts/toolchain_manifest.py` `LAYOUT`.
**Artifacts touched:** design.md

## DL-013 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The effective value is read with `git config --type=path -z --show-scope --get-all core.hooksPath`, and a test pins that output layout against real git.
**Driver:** the git-config precedence rules; the `-z --show-scope` layout is not documented in prose.
**Alternatives considered:** one read per scope (misses included files).
**Evidence:** git-scm git-config, FILES and `--show-scope`.
**Artifacts touched:** design.md

## DL-014 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** In the E2E the foreign value comes from a `GIT_CONFIG_GLOBAL` file passed only to the test's child processes, and the venv tools are recording launchers installed offline (`pip --no-index`).
**Driver:** AC-5.1 to AC-5.3; the Python hooks start tools without a shell, so stub scripts are not executable on Windows.
**Alternatives considered:** writing the runner's system config.
**Evidence:** git-scm git, ENVIRONMENT; docs.python.org ensurepip.
**Artifacts touched:** design.md

## DL-015 — 2026-12-30T14:56:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The interpreter name is the constant `GIT_HOOK_INTERPRETER` in `gate_git_hooks.py`; a test pins both templates' first line to it.
**Driver:** AC-3.4 (defined once; the gate judges the same name).
**Alternatives considered:** putting it in `hooklib`.
**Evidence:** design.md, the interpreter section; issue 209 comment 8223423651 (Q001).
**Artifacts touched:** design.md

## DL-016 — 2026-12-30T15:16:49Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Fix R-A1 by letting `test/test_layout.py` `resolves` accept a token that is a source value of `config/toolchain.json` `files`, not by a `git cat-file` lookup in the pinned release.
**Driver:** review/spec-review/iteration-01.md#A1 and review/test-architect/iteration-01.md#A1 proposed the two forms
**Alternatives considered:** test-architect A1, three named files resolved against `.claude/FRAMEWORK_COMMIT` with `git cat-file -e`: a git call per token and a hard-coded file list
**Evidence:** config/toolchain.json `files` maps `scripts/setup-hooks.sh` to `templates/setup-hooks.sh.template`; test/test_layout.py `toolchain_files`, `resolves`
**Artifacts touched:** review/review-latest.md

## DL-017 — 2026-12-30T15:16:49Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The session-start gate allows silently when the project directory is not the top level of its work tree (R-C9), and best-practice C1 is raised to B and merged into R-B2. DL-004's citation of UB-2 for the relative `.githooks` value should read UB-6.
**Driver:** review/spec-review/iteration-01.md#C1, review/devops/iteration-01.md#C3 and #B2, review/spec-review/iteration-01.md#D1
**Alternatives considered:** devops C3 restating only UB-11's parenthetical, which leaves the gate printing a failure line for `hooks.py selftest` under the scoped temp
**Evidence:** src/hooks/gate_scoped_temp.py points the temp directory inside the tree; requirements.md UB-6 and UB-11
**Artifacts touched:** review/review-latest.md

## DL-018 — 2026-12-30T15:24:04Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The Python hooks live in `templates/githooks/` under `file-organization.md` rule 2 (git hooks shipped verbatim) although rule 3 keeps Python out of `templates/`; the rule-3 wording is a findings-ledger row.
**Driver:** review/standards/iteration-01.md#S-C1; AC-3.1
**Alternatives considered:** moving the hook sources under `src/payload/` with a `.py` suffix, which changes the installed `.githooks/` names git looks for
**Evidence:** test/test_layout.py `test_python_lives_only_in_src_test_and_scripts`; docs/findings-ledger.md row "file-organization.md"
**Artifacts touched:** design.md § Deviations flagged, docs/findings-ledger.md

## DL-019 — 2026-12-31T10:14:56Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The installer update case `EACH_CATEGORY` deletes `.claude/hooks/lib/util.py` instead of `.githooks/pre-commit`; the code keeps refusing a tree without `.githooks/`.
**Driver:** Task 2.9: `test_apply_follows_plan` and `test_apply_lock_records_target_and_left_to_merge` exited 1 because deleting the fixture's only hook leaves no `.githooks/`, which UB-8 makes an error.
**Alternatives considered:** skip the setup step without `.githooks/` (breaks UB-8); ship a second fixture hook (rewrites the INSTALLED and plan literals of many rows).
**Evidence:** src/payload/test/test_framework_installer_commands.py `EACH_CATEGORY`; evidence/green/wave-2.txt
**Artifacts touched:** src/payload/test/test_framework_installer_commands.py

## DL-020 — 2026-12-31T10:31:44Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The setup prompts' lists of session-start gates name `git-hooks-path`; `docs/forLLMConsumption.md` stays unchanged as design C6 says.
**Driver:** Task 3.8's report: Part 8A's `agentSpawn` list named every session-start gate but the new one; setup-claude.txt enumerates each `gate_*.py` the same way.
**Alternatives considered:** leave the lists stale (a list that omits a shipped gate misstates the runtime); a ledger row (the fix is a restatement in files this change already edits).
**Evidence:** prompts/setup-claude.txt `gate_git_hooks.py` bullet; prompts/setup-kiro.txt `agentSpawn` bullet; design.md § C6; evidence/green/wave-3.txt
**Artifacts touched:** prompts/setup-claude.txt, prompts/setup-kiro.txt

## DL-021 — 2026-12-31T10:36:59Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Integrate origin/main (678a13c) into the unpushed branch by one merge commit, resolved by code-merge-reviewer, not by a rebase of the eight branch commits.
**Driver:** `git merge-tree` reports four conflicting files (framework_install.py, framework_installer/commands.py, test_framework_installer_commands.py, test_install_mode_texts.py) against issues 170, 180 and 106 landed since cc6d09e.
**Alternatives considered:** rebase (replays the conflicts once per branch commit that touches those files).
**Evidence:** `git merge-tree --write-tree --name-only HEAD refs/remotes/origin/main` exit 1 with those four paths
**Artifacts touched:** none yet (the merge commit)

## DL-022 — 2026-12-31T11:06:22Z — code-merge-reviewer — phase:IMPLEMENT

**Decision:** Resolve the four conflicts keeping both sides: the trunk's texts and rows of issues 170, 171 and 180, then this issue's setup step, task 2.6 rows and Rule 8 hook files row; our duplicate `HOOKS_PATH_KEY` and `CONFIG_COMMAND` give way to the trunk's identical ones.
**Driver:** DL-021; `git merge --no-ff refs/remotes/origin/main` reported exactly the four conflicted paths; each hunk had both sides extend the same paragraph or append a section at one anchor.
**Alternatives considered:** this issue's test section before the trunk's (rejected: the module docstring lists the rows in issue order 170, 171, 209).
**Evidence:** merge commit 74f165c; src/payload/test/test_framework_installer_commands.py rollback rows' `HOOKS_PATH_KEY`; framework_installer/commands.py `ApplyCommand.run` (writes, then `conflict` lines)
**Artifacts touched:** src/payload/scripts/framework_install.py, src/payload/scripts/framework_installer/commands.py, src/payload/test/test_framework_installer_commands.py, test/test_install_mode_texts.py

## DL-023 — 2026-12-31T11:06:22Z — code-merge-reviewer — phase:IMPLEMENT

**Decision:** `OwnCommand.run` writes the lock JSON through one `FileWriter`, not `write_all`, so `own` runs no setup step.
**Driver:** after the merge `test_own_records_project_and_reason` (own started `git rev-parse` and `git config`), `test_lock_with_class_records_and_holds_round_trips` (own exit 1 outside a repository) and the e2e `own` step failed; issue 170 D9 says `own` starts no process and C3 names `install` and `apply` alone.
**Alternatives considered:** a flag on `write_all` for its one other caller; no setup step without `.githooks/` (breaks UB-8, DL-019).
**Evidence:** src/payload/scripts/framework_installer/commands.py `OwnCommand.run`; src/payload/test/test_framework_installer_commands.py `test_own_records_project_and_reason`
**Artifacts touched:** src/payload/scripts/framework_installer/commands.py

## DL-024 — 2026-12-31T11:06:22Z — code-merge-reviewer — phase:IMPLEMENT

**Decision:** The issue 170 end-to-end fixture layout gains `e2e_installer`'s git hooks row, as every shipped release carries one; the engine keeps refusing a tree without `.githooks/`.
**Driver:** after the merge e2e_ownership_classes.py `test_lock_records_every_class_before_the_update` and `test_apply_and_verify_by_class` failed: `install` and `apply` exit 1 with `<root>\.githooks is not a directory` (UB-8).
**Alternatives considered:** no setup step without `.githooks/` (breaks UB-8, rejected in DL-019).
**Evidence:** test/e2e_installer/e2e_ownership_classes.py `ENGINE_SOURCES`; test/e2e_installer/e2e_installer.py `FIXTURE_ROWS`; src/payload/scripts/framework_installer/layout.json row `templates/githooks/`
**Artifacts touched:** test/e2e_installer/e2e_ownership_classes.py

## DL-025 — 2026-12-31T12:00:31Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Fix verifier refutation R1 with rows in `src/hooks/tests/test_gate_git_hooks.py` for the gate's own failure paths (no setup script, an unexpected exit, a timeout, an OSError, the `python <path>` command form); no production change.
**Driver:** review/adversarial-verifier/verify-iteration-01.md R1: a coverage run left `gate_git_hooks.py`'s failure branches unexecuted, which UB-11 and AC-2.2 claim.
**Alternatives considered:** a ledger row (rejected: the criteria name these paths).
**Evidence:** review/adversarial-verifier/verify-iteration-01.md#R1
**Artifacts touched:** src/hooks/tests/test_gate_git_hooks.py

## DL-026 — 2026-12-31T12:00:31Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Downgrade standards V-B1 (three commit subjects of 76, 76 and 85 characters) to a residual; the branch history is not rewritten.
**Driver:** review/standards/verify-01.md#V-B1: the only fix is a message rewrite of the pushed PR branch and a force-push, an irreversible remote action under continuous-work.md Exception 1, for a cosmetic defect no gate checks.
**Alternatives considered:** filter-branch plus a lease-guarded force-push (needs the operator); a squash merge (loses the commit series).
**Evidence:** review/standards/verify-01.md#V-B1; docs/findings-ledger.md row "commit subject cap"
**Artifacts touched:** docs/findings-ledger.md

## DL-027 — 2026-12-31T12:40:56Z — issue-work-orchestrator — phase:PR

**Decision:** Fix the red `forge-gitlab` job of run 52964366107 in the test: `forge_graphql.py` re-reads the work-item listing, bounded, until the new issue is listed, as `ephemeral.wait_until_served` does for a new project.
**Driver:** Run 52964366107: 1 failure across 2 jobs (`forge-gitlab`, and `report` on it) → 1 cause; the listing read about a second after `issue create` held every earlier work item of the run and not the new one; production code is byte-identical to fee74db, whose run 52954935867 passed that job.
**Alternatives considered:** re-run the job (hides the read-after-write lag); a mock (the slice exists to exercise gitlab.com).
**Evidence:** run 52964366107 job 163984709483 log, `test_the_work_items_of_the_project` AssertionError; local `run_tests.py --workers 1 test/forge_gitlab/forge_graphql.py` 1 passed
**Artifacts touched:** test/forge_gitlab/forge_graphql.py
