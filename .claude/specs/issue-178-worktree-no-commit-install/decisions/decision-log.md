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

## DL-015 — 2026-12-31T23:20:50Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The shared readers' errors are collected into the one `WorktreeRefusalError` under `worktree-install` (standards C1), not left as companion classes with a changed message (spec-review C3).
**Driver:** `coding-standards.md` items 6 and 9 (errors grouped under a visible base class); design § Error handling names `WorktreeInstallError` as the verb's base.
**Alternatives considered:** spec-review C3, readers keep `CompanionBindRefusalError`/`CompanionGitError` (a companion class would leave the verb).
**Evidence:** review/standards/iteration-01.md#C1; review/spec-review/iteration-01.md#C3; review/review-latest.md
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-016 — 2026-12-31T23:20:50Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Security C1 and C2 (each resolved path equals its plain path; each destination ignored per `git check-ignore`) are applied as restatements of refusals R5 and R8, not recorded as residuals.
**Driver:** AC-6.3 (no `credentials/` carried) and AC-2.2 (carried files ignored) are frozen criteria the unrestated R5/R8 do not guarantee.
**Alternatives considered:** residual rows (would leave AC-6.3 and AC-2.2 unmet for a `..` exclude line or a tracked negation).
**Evidence:** review/security/iteration-01.md#C1, #C2; git-scm.com/docs/gitignore (order of precedence)
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-017 — 2026-12-31T23:50:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** Design Deviations flagged 3 and 4 keep their numbers after 1 and 2 are deleted (B3).
**Driver:** review iteration 01 cites "Deviations flagged 4" (test-architect B1 Location); renumbering would break that reference.
**Alternatives considered:** renumber to 1 and 2.
**Evidence:** review/test-architect/iteration-01.md#B1
**Supersedes:** none
**Artifacts touched:** design.md

## DL-018 — 2026-12-31T23:50:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** R8's added `git check-ignore` call is accepted inside the step although E3 now compares every file outside the worktree directly after it, because `check-ignore` reads the index and never writes it.
**Driver:** security C2 (R8 gains the call) with spec-review B3 (the AC-6.2 comparison before any other git call).
**Alternatives considered:** none
**Evidence:** git/git `builtin/check-ignore.c` (calls `repo_read_index`, no index write)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2026-12-31T23:50:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** P-1.1 lists AC-1.2 among its criteria, since the restated ordering names the companion case.
**Driver:** spec-review C1 = test-architect C1 (the restated P-1.1 wording cites AC-1.2).
**Alternatives considered:** none
**Evidence:** design.md § Correctness Properties P-1.1
**Supersedes:** none
**Artifacts touched:** design.md

## DL-020 — 2027-01-01T00:20:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** R8's ignore check goes through `_unignored`, factored out of `ignore_problems`, whose failure line keeps today's text with the verb substituted.
**Driver:** standards C3 merged with spec-review C1 (review-latest iteration 02); `design-principles.md` item 2 (reuse before adding).
**Alternatives considered:** R8 calls `run_git` with `CHECK_IGNORE` directly (spec-review C1; duplicates the request-and-parse code).
**Evidence:** `src/payload/scripts/install_mode.py` `ignore_problems`, `IGNORE_PROBES`, `_collected`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-021 — 2027-01-01T00:20:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** U5's tracked-negation example uses a hidden `scripts/` file entry, and U5 also covers R8's "already exists" and "parent is a file" conditions.
**Driver:** test-architect B3 (one example per condition of R5 and R8); a negation under an excluded parent directory re-includes nothing.
**Alternatives considered:** a `.claude/` file negation (never reaches R8).
**Evidence:** gitignore(5) "It is not possible to re-include a file if a parent directory of that file is excluded"; review/test-architect/iteration-02.md#B3
**Supersedes:** none
**Artifacts touched:** design.md

## DL-022 — 2027-01-01T00:20:00Z — spec-author — phase:DESIGN_REVIEW

**Decision:** Behaviour step 2 judges sources (R4 to R6), reads the kept sources with R9 judging the settings file when read, then judges destinations (R7, R8).
**Driver:** security iteration-02 D1 (step 2 and R5 disagreed on reading a refused source); R9 judges a source, not a destination.
**Alternatives considered:** security D1's edit as proposed (placed R9 among the destination checks).
**Evidence:** design.md § Error handling R9
**Supersedes:** none
**Artifacts touched:** design.md

## DL-023 — 2026-12-31T23:47:06Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The design is approved after iteration 03 (all six lanes 0 A, 0 B), with its C/D findings applied once by the orchestrator, and goes to TASKS.
**Driver:** spec-conductor "Apply C/D once, without a round"; tier M cap of four design iterations not reached.
**Alternatives considered:** none
**Evidence:** review/*/iteration-03.md verdict lines; review/review-latest.md
**Supersedes:** none
**Artifacts touched:** design.md, review/review-latest.md

## DL-024 — 2026-12-31T23:55:55Z — spec-author — phase:TASKS

**Decision:** Two waves, with one IMPL task for `install_mode.py` (D1 to D5) in wave 1 and the texts in wave 2.
**Driver:** a wave that only refactors the shared readers has pin tests and nothing red first; the verb's judge and place halves do not work apart.
**Alternatives considered:** splitting `install_mode.py` across waves.
**Evidence:** tasks.md waves 1 and 2; design.md D1 to D5
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-025 — 2026-12-31T23:55:55Z — spec-author — phase:TASKS

**Decision:** T6 and T7 are pins, green in both the red and green runs; every end-to-end row first asserts that the step exited 0.
**Driver:** T7 reads the end-to-end file task 1.2 writes in wave 1 and T6 a Kiro text no task changes; without the exit-0 assertion the E1/E7 row passes before 1.3 (a plain remove of an empty worktree succeeds), against AC-3.1's populated worktree.
**Alternatives considered:** none
**Evidence:** tasks.md tasks 1.2 and 2.1; requirements.md AC-3.1
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-026 — 2026-12-31T23:55:55Z — spec-author — phase:TASKS

**Decision:** F.1 step 4 routes the requirements' stage-1 residual to #172 as a comment when it is open, else a ledger row; every other residual line becomes a ledger row.
**Driver:** `issue-filing-discipline.md` (extend an existing neighbour before filing); requirements.md § Residuals.
**Alternatives considered:** a ledger row for all (loses the neighbour).
**Evidence:** tasks.md F.1 step 4
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-027 — 2027-01-01T00:13:21Z — spec-author — phase:TASKS

**Decision:** The approved design's D8 first bullet and P-7.2 drop #176 and name Rule 8's "lacks capabilities" sentence by its text, matching the merged trunk.
**Driver:** review/spec-review/tasks-iteration-01.md#A1; trunk 859c318 (PR #223, issue #176) removed "the leak guard (#176)" from that sentence.
**Alternatives considered:** none (keeping #176 makes T4 red against the trunk's text).
**Evidence:** `prompts/setup-claude.txt` Rule 8; `test/test_companion_texts.py` `RULE_8_TEXT` at b1584eb
**Supersedes:** none
**Artifacts touched:** design.md, tasks.md

## DL-028 — 2027-01-01T00:13:21Z — spec-author — phase:TASKS

**Decision:** Task 1.1 narrows U6's failing write to a planned file after the first, while design U6 keeps "a chosen planned file" under the design freeze.
**Driver:** review/test-architect/tasks-iteration-01.md#C1 (a failure at the first file tests no undo of earlier writes).
**Alternatives considered:** edit design U6 as well (the design is approved; P-4.1's "at any planned file" already covers it).
**Evidence:** design.md P-4.1
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-029 — 2027-01-01T02:50:06Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The two readings the waves made of the task text are accepted: the e2e uses its own bounded `run_child` with an `env` mapping, not `run_bounded`, and Part 13.1b item 3 says "right after the worktree's `git worktree add`", since the item names no earlier add.
**Driver:** task 1.2 demands both `run_bounded` and an `env`-only child environment, and `run_bounded` takes no `env`; D8's "that `git worktree add`" has no antecedent in item 3.
**Alternatives considered:** add an `env` parameter to `test_framework_update_check_e2e.py` `run_bounded` (outside 1.2's Files).
**Evidence:** test/e2e_installer/e2e_worktree_install.py `run_child`; prompts/setup-claude.txt Part 13.1b item 3; evidence/green/wave-1.txt, evidence/green/wave-2.txt
**Supersedes:** none
**Artifacts touched:** tasks.md (ticks 1.1 to 2.5)

## DL-030 — 2027-01-01T04:28:45Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verification iteration 01 is REFUTED on AC-4.1 (cycle 1 of 3): the rework adds unit rows that run every failure-path line the CI coverage shows unexecuted, each asserting the message names its path and error; survivor 01-04 is equivalent (R8 still refuses a tracked path) and needs no row.
**Driver:** review/adversarial-verifier/verify-iteration-01.md (coverage of `install_mode.py` failure branches; mutants 01-04 and 01-32).
**Alternatives considered:** pin R7 message text — rejected, the text is design wording, not a criterion.
**Evidence:** evidence/verify/full-suite.txt; evidence/verify/mutant-01-04.txt, mutant-01-32.txt
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_install_mode_worktree.py

## DL-031 — 2027-01-01T05:49:26Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The proof is accepted: verification iteration 02 is VERIFIED with no refuted id; its two survivors (02-26, 02-46) are equivalent mutants and are not counted.
**Driver:** review/adversarial-verifier/verify-iteration-02.md verdict; CI run 53091400161 success on 3eef1da, all 10 jobs success.
**Evidence:** evidence/verify/full-suite-02.txt; evidence/verify/mutant-02-26.txt; evidence/verify/mutant-02-46.txt
**Supersedes:** DL-030
**Artifacts touched:** review/adversarial-verifier/verify-iteration-02.md, evidence/verify/

## DL-032 — 2027-01-01T06:48:48Z — issue-work-orchestrator — phase:PR

**Decision:** The merge of origin/main 397ac99 (#172) is accepted as cedd96b: Rule 8's "not yet available" sentence names only #183, since #172 shipped and its design C6 removes its clause, and `STILL_NOT_AVAILABLE` in test/test_worktree_install_texts.py narrows to ("#183",); design D8 and P-7.2's "#183 and #172" stand superseded by that merge.
**Driver:** the code-merge-reviewer's report (conflicts in prompts/setup-claude.txt, test/test_companion_texts.py, docs/forLLMConsumption.md); #172's test `test_rule_8_asks_the_disclosure_question` fails while the #172 clause stands.
**Alternatives considered:** keep the #172 clause — fails #172's shipped test and names a capability that now exists.
**Evidence:** .claude/specs/issue-172-no-commit-work-session/design.md C6; evidence/green/final-merged.txt
**Supersedes:** none
**Artifacts touched:** prompts/setup-claude.txt, test/test_companion_texts.py, test/test_worktree_install_texts.py, docs/forLLMConsumption.md (merge commit cedd96b)

## DL-033 — 2027-01-01T08:10:58Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The merge of PR 225 waits for the one delta-mode review-panel pass over the implemented diff that VERIFY owes after the verifier; all six lanes run on 397ac99...3347aab, and an A/B on the code reopens its task before the merge.
**Driver:** .claude/specs/_workflow/phases/spec-phase-implement.md § VERIFY and the orchestrator's tier-M pipeline ("one verifier pass + one delta review of the diff"); tasks.md F.1 named only the verifier, so the pass was not run before the report.
**Alternatives considered:** merge on the verifier's VERIFIED alone — skips a step the phase file makes part of VERIFY.
**Evidence:** review/adversarial-verifier/verify-iteration-02.md; evidence/REPORT.md; CI run 53108784789
**Supersedes:** none
**Artifacts touched:** review/<lane>/diff-iteration-01.md (by the lanes)

## DL-034 — 2027-01-01T08:20:38Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The diff review's 4 B (spec B1, B2; standards B1, B2) and its C1s and D1 are fixed in one pass, and #172's merged no-commit session supersedes AC-4.2's "on the issue" and AC-7.1's removal at the close-out: the failure path quotes its standard error in the `AWAITING_USER` line, and each teardown says the no-commit mode keeps the worktree there, the carried install leaving with a no-commit removal where one runs. Standards D2 is declined.
**Driver:** review/spec-review/diff-iteration-01.md B1, B2, C1; review/standards/diff-iteration-01.md B1, B2, C1, D1; `github_wrapper.py` `REFUSED_HANDLERS` (`cmd_comment_issue`); work-issue.md "No-commit install" (the close-out keeps the worktree)
**Alternatives considered:** D2 (`List[str]` for three annotations) — declined: test/test_worktree_install_texts.py writes every annotation in builtin generics under `from __future__ import annotations`, so three `typing` forms would make the module inconsistent.
**Evidence:** evidence/green/diff-review-fixes.txt; review/review-latest.md
**Supersedes:** none
**Artifacts touched:** clients/claude/commands/work-issue.md, clients/claude/commands/close-session.md, clients/claude/agents/issue-work-orchestrator.md, src/payload/test/test_install_mode_worktree.py, test/e2e_installer/e2e_worktree_install.py
