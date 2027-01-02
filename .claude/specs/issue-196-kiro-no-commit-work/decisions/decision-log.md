# Decision Log

## DL-001 — 2027-01-01T13:57:55Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as the issue proposes: one mode switch across the Kiro work texts plus a worktree carry step; the carry is by copy through `install_mode.py worktree-install` (#178, N6) unless research shows it cannot carry a Kiro install; the end state follows N7 (#172) for Claude.
**Driver:** issue #196 § Ask, § Work items ("by copy or by link (N6's step where it fits)"), § Depends on (K1 #194, N6 #178, N7 #172, N14 #191, all closed); `proportionality.md` (several components, one design choice).
**Alternatives considered:** tier S — the ask spans an orchestrator, three prompts, the setup steering and a CI check; a link — N6 chose a copy, and a second carry mechanism would split one step.
**Evidence:** `src/payload/scripts/install_mode.py` `CMD_WORKTREE_INSTALL`; `.claude/specs/issue-194-kiro-no-commit-setup/research/kiro-behaviour.md`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2027-01-01T14:10:00Z — issue-work-orchestrator — phase:RESEARCH

**Decision:** From precedent, four of R2's open facts: (a) the Kiro no-commit claim is the local lock only, with no team-claim branch, since Kiro setup records no claims place; (b) TXT-9's "not yet available" sentence and `SKIP_ISSUES` drop #196, while Rule 8's `skipped: #196` rows stay, as #172 left its own; (c) the GitLab CI listing follows N7's (`mr checks` and the newest pipeline of each ref); (d) the end state lives in the SESSION verdict and the run state, not in a `/goal`, which Kiro's iteration-bounded `/goal` cannot hold.
**Driver:** research/r2-kiro-texts-and-twin.md § Facts no source settles 2 to 5; issue #196 AC-3, AC-5.
**Alternatives considered:** (a) a team-claim branch — dead text until Kiro setup asks the claims question (its Rule 8 holds only the disclosure question); (b) un-skip the CI and steward rows — the Claude twin kept `skipped: #172` and recorded a ledger row; (c) `ci runs --sha` — two listings for one end state across clients.
**Evidence:** `prompts/setup-kiro.txt` § Rule 8 (no `--claims`); `test/test_kiro_no_commit_texts.py` TXT-9, `SKIP_ISSUES`; `clients/claude/commands/work-issue.md` No-commit install block (PR step 6); `.claude/specs/issue-172-no-commit-work-session/requirements.md` AC-5.1, AC-5.2.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2027-01-01T14:10:02Z — issue-work-orchestrator — phase:RESEARCH

**Decision:** The carry is #178's `install_mode.py worktree-install`, given a Kiro form that carries the Kiro twins of its roots — `.kiro/hooks-bin/` for `.claude/hooks`, the hidden `scripts/*` as they are, `.kiro/steering/` for `.claude/rules` — plus `.kiro/FRAMEWORK_COMMIT`, refusing where the main checkout holds no `.kiro/hooks-bin/kiro_hooks.py`, with no local-settings step; the pin `test_no_kiro_file_names_the_step` (#178 UB-5) is lifted deliberately.
**Driver:** research/r1-kiro-worktree-carry.md (`worktree-install` refuses a Kiro target; under KIRO `framework_root` reads no root record, so the worktree's own marker and hook runtime are read; the shared git hooks run `scripts/` from the worktree top); issue #196 AC-1, AC-2 and work item 1 ("by copy or by link (N6's step where it fits)").
**Alternatives considered:** a link — N6 chose a copy, and Windows symlinks need a privilege; carry nothing and run everything from the main checkout — the shared git hooks run `scripts/run_checks.py` from the worktree top, so a commit there finds no script; a new command — a second carry step beside N6's.
**Evidence:** `src/payload/scripts/install_mode.py` `carried_roots`, `_carried_sources`, `DISPATCHER_RELATIVE`, `LOCAL_SETTINGS_PER_WORKTREE`; `src/hooks/hooklib.py` `framework_root`, `local_marker`; `src/hooks/kiro_hooks.py` `KIRO_LAUNCHER`.
**Supersedes:** DL-001 (its "unless research shows it cannot carry a Kiro install": it cannot today, so it gains the form)
**Artifacts touched:** decisions/decision-log.md, research/r1-kiro-worktree-carry.md, research/r2-kiro-texts-and-twin.md

## DL-004 — 2027-01-01T14:24:49Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro form of `worktree-install` is selected with `--client kiro`, `claude` the default, as `marker --client` selects the Kiro marker.
**Driver:** DL-003 (a Kiro form of the one step); requirements AC-1.1, AC-1.5, UB-3.
**Alternatives considered:** detect the client from the dispatcher the main checkout holds — a clone holding both installs has no single answer; a new command — DL-003 rejects a second carry step.
**Evidence:** `src/payload/scripts/install_mode.py` `OPTION_CLIENT`, `CLIENT_KIRO`, module docstring USAGE (`marker [--client {claude,kiro}]`).
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-005 — 2027-01-01T14:24:50Z — spec-author — phase:REQUIREMENTS

**Decision:** Only the descriptor a no-commit install writes to `.kiro/agents/` drops the `\\.gitignore` entry of `toolsSettings.write.allowedPaths`; the shipped `clients/kiro/agents/issue-work-orchestrator.json` keeps it.
**Driver:** issue AC-4 and UB-1 ("with no added step"); research/r2-kiro-texts-and-twin.md § Sites that need a change, item 2.
**Alternatives considered:** drop it from the shipped descriptor — a committed install's `.gitignore` write then asks for permission (kiro.dev/docs/reference/built-in-tools/: "shell, write, and aws prompt for permission by default"); keep it in both modes — it pre-approves the `.gitignore` edit AC-4 replaces.
**Evidence:** `clients/kiro/agents/issue-work-orchestrator.json` `toolsSettings.write.allowedPaths`; kiro.dev/docs/reference/built-in-tools/.
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-006 — 2027-01-01T14:24:51Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro no-commit session runs the disclosure check before its first push (AC-5.2), as the Claude twin does.
**Driver:** `prompts/setup-kiro.txt` Rule 8 disclosure question, answer `required (Recommended)`: "each work session stops before its push"; issue AC-5.
**Alternatives considered:** rely on the wrappers' `create-pr` / `mr create` refusal (#172 AC-6.4) — the branch is already on the target when it refuses.
**Evidence:** `prompts/setup-kiro.txt` § Rule 8 ("The disclosure question"); `clients/claude/commands/work-issue.md` No-commit install block, Step 7 bullet.
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-007 — 2027-01-01T14:24:52Z — spec-author — phase:REQUIREMENTS

**Decision:** DL-002 (b) is stated as: TXT-9 pins Rule 8's capabilities sentence to #195 alone, while the issue set TXT-7 checks each `skipped:` cell against keeps #196, since the `skipped: #196` rows stay.
**Driver:** `test/test_kiro_no_commit_texts.py` `_row_gaps` (TXT-7) and `test_rule_8_names_the_capabilities_not_yet_available` (TXT-9) both read `SKIP_ISSUES`; requirements AC-6.5, UB-5.
**Alternatives considered:** drop #196 from `SKIP_ISSUES` as DL-002 (b) words it — TXT-7 then fails on every `skipped: #196` row of Rule 8.
**Evidence:** `test/test_kiro_no_commit_texts.py` `SKIP_ISSUES`, `_row_gaps`; `prompts/setup-kiro.txt` § Rule 8 table; `test/test_install_mode_texts.py` `SKIP_ISSUES` (keeps 172 while setup-claude Rule 8 names only #183 as not yet available).
**Supersedes:** DL-002 (its (b) clause on `SKIP_ISSUES` only)
**Artifacts touched:** requirements.md

## DL-008 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** The Kiro form rides the one request, plan and write path: a `client` field on `WorktreeRequest`, `carried_roots(*, clone, client)`, a client-keyed `DISPATCHER_OF` like `MARKER_OF`, and local settings only for `claude`. The scripts filter is extracted as `_hidden_scripts`, and `_runtime_roots` stays Claude's.
**Driver:** requirements AC-1.1, AC-1.2, AC-1.5, UB-3; DL-003 (one step, a Kiro form).
**Alternatives considered:** a separate Kiro plan function, which duplicates R4 to R9's judging; a form class hierarchy, which is more structure than two forms need; a Kiro branch inside `_runtime_roots`, which changes companion bind's `survey`.
**Evidence:** `src/payload/scripts/install_mode.py` `MARKER_OF`, `_command_marker`, `_runtime_roots` (read by `survey`), `_carried_sources`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** AC-2.3's launch is the installed descriptor's `execute_bash` `preToolUse` command, split with `shlex.split` and run with `sys.executable`, fed `{hook_event_name, cwd, session_id, tool_name: execute_bash, tool_input: {command}}` on stdin.
**Driver:** requirements AC-2.3, UB-2, AC-7.2 ("the check stops at the launcher").
**Alternatives considered:** build the argv with `kiro_hooks.kiro_command`, which takes the oracle from the code under test when `test_kiro_hook_commands.py` already pins the two equal; run `kiro_hooks.py` directly, which skips the `KIRO_LAUNCHER` that AC-2.3 names.
**Evidence:** kiro.dev/docs/cli/2x-reference/ (STDIN JSON, exit 2 blocks `preToolUse`); kiro.dev/docs/hooks/types/ (payload fields); kiro.dev/docs/reference/built-in-tools/ (`shell` aliases); `hooklib.Payload.command`; `gate_tdd.SHELL_TOOLS`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** In a no-commit install, FIX step 1's ambiguous-issue path is the section's escalation. The question goes to `qa_log.md` and `AWAITING_USER`; the worktree, branch and lock are kept; X is `blocked`; the loop goes on.
**Driver:** requirements AC-2.8, AC-3.1, AC-3.3, AC-3.4.
**Alternatives considered:** today's path with the tracker writes dropped, whose worktree removal deletes `qa_log.md` and breaks AC-2.8; ending the run, which contradicts "# Escalation" (continue with other workable issues).
**Evidence:** `clients/kiro/agents/issue-work-orchestrator.md` `## FIX` step 1 and `# Escalation`; research/r1-kiro-worktree-carry.md § Visibility and removal.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** AC-6.4 is a clause in Rule 8's PART 8A row: the installed `issue-work-orchestrator.json` is written without the `\\.gitignore` write path. PART 8A.1 is not edited.
**Driver:** requirements AC-6.4, UB-1; DL-005.
**Alternatives considered:** a sentence in PART 8A.1, which changes a Part's own text for the mode and Rule 8 forbids that; a second shipped descriptor, which is a second file for one entry.
**Evidence:** `prompts/setup-kiro.txt` Rule 8 opening ("no Part's own text changes for it") and its PART 8A row.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** The Kiro orchestrator carries the mapping in one `# The no-commit install` section, anchored in place only at D3, PREPARE step 2, MERGE_CLEANUP step 2 and the SESSION verdict. The section names every other replaced part.
**Driver:** requirements AC-3.2 ("one section ... name each part of a phase it replaces"), AC-2.2, AC-2.7, AC-5.7.
**Alternatives considered:** edit every site in place, which spreads the mode over many passages other pins read; a Kiro `work-issue` prompt, which is a new prompt the ask does not name.
**Evidence:** `clients/claude/agents/issue-work-orchestrator.md` `# The no-commit install`; research/r2-kiro-texts-and-twin.md § Sites; `test/test_remote_sync_texts.py`, `test/test_selection_dependencies.py` (Kiro pins).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** The tests are three new modules: `src/payload/test/test_install_mode_worktree_kiro.py`, `test/test_kiro_no_commit_work_texts.py` (loading the Claude twin's pin helpers by path) and `test/e2e_installer/e2e_kiro_worktree_install.py` (loading #194's `build_world` by path).
**Driver:** requirements AC-1.1 to AC-1.5, AC-7.1, UB-3; `parallel-by-default.md` (disjoint file ownership per wave).
**Alternatives considered:** extend `test_install_mode_worktree.py`, whose `StepWorld` is Claude's, with file ownership colliding; extend `e2e_kiro_no_commit.py`, whose one module world its rows read, so a worktree and its removal would change their state; extend `test_no_commit_work_texts.py`, the Claude twin's pins, which UB-3 keeps.
**Evidence:** `test/e2e_installer/e2e_kiro_no_commit.py` `build_world`, `LazyWorld`; `src/payload/test/test_install_mode_worktree.py` `StepWorld`; `test/test_kiro_no_commit_texts.py` (loads helpers by path).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** PREPARE step 2's failure path removes the worktree and its branch and keeps the local lock.
**Driver:** requirements AC-2.5 (it names the worktree and the branch only), AC-2.8 (an escalation keeps the local lock), AC-3.3.
**Alternatives considered:** release the lock, so the loop selects the issue again and the same refusal recurs.
**Evidence:** `docs/findings-ledger.md` row "a worktree-install refusal the main checkout or trunk causes recurs for every issue selected next"; `clients/kiro/agents/issue-work-orchestrator.md` `## SELECT` step 3.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2027-01-01T14:55:17Z — spec-author — phase:DESIGN

**Decision:** `test_no_kiro_file_names_the_step` is removed with its T6 docstring bullet, not inverted; KT5 pins where the Kiro texts name the step.
**Driver:** requirements § Superseded (#178 UB-5 no longer holds); DL-003.
**Alternatives considered:** invert it into "Kiro names the step only with `--client kiro`", a second pin of what KT5 and KT14 already read.
**Evidence:** `test/test_worktree_install_texts.py` `test_no_kiro_file_names_the_step`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-016 — 2027-01-01T15:18:16Z — spec-author — phase:DESIGN

**Decision:** In a no-commit install the `/goal` sentence of `continue-work.md` and of PART 8A.5 names the end state `pull request open — target CI green` in place of `implemented and closed`; the committed wording stays (AC-5.8, UB-1 restated, KT11 inverted).
**Driver:** review/spec-review/iteration-01.md#B2; AC-3.1, AC-5.1.
**Alternatives considered:** keep the `/goal` sentence unchanged, whose derived criterion is the close the session may not make.
**Evidence:** kiro.dev/docs/cli/chat/goal/ ("The agent derives acceptance criteria from your goal statement", "Marks the goal complete once all criteria pass"); `clients/claude/commands/auto-work.md` "Belt and braces".
**Supersedes:** DL-002 (its (d) clause: Kiro's `/goal` derives its completion criteria from the statement)
**Artifacts touched:** requirements.md, design.md

## DL-017 — 2027-01-01T15:18:16Z — spec-author — phase:DESIGN

**Decision:** AC-2.8 states AC-2.5's failure path as its one exception (the worktree and its branch removed, the local lock kept), and every keep statement the pins read carries it.
**Driver:** review/spec-review/iteration-01.md#B1; AC-2.5, DL-014.
**Alternatives considered:** keep a worktree the step could not install, which AC-2.5 removes and which holds no gate; drop "an escalation included" from AC-2.8, which loses the keep Resolution 2's `qa_log.md` needs.
**Evidence:** `clients/claude/commands/work-issue.md` No-commit install block ("a disclosure stop included"); design.md § Resolution 2.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-018 — 2027-01-01T15:18:16Z — spec-author — phase:DESIGN

**Decision:** In a no-commit install the branch's first push is PR step 3's: IMPLEMENT's batch push and FIX's "ONE push" are that push, and PROOF_GATE runs no push, its whole-suite verdict being the pre-push hook's run at it.
**Driver:** review/security/iteration-01.md#B1; AC-5.2 ("first pushed at PR step 3"), DL-006.
**Alternatives considered:** run `get --disclosure` before IMPLEMENT's push, which moves AC-5.2's check off PR step 3; leave both pushes, which puts the branch on the target before the disclosure check.
**Evidence:** `clients/common/phases/spec-phase-implement.md` § "Batch boundary — push ONCE"; `templates/githooks/pre-push` (#179 AC-4.2 refusal of a red no-commit push).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2027-01-01T15:18:16Z — spec-author — phase:DESIGN

**Decision:** Rule 8's table holds only what setup writes differently in the no-commit mode (AC-6.4's descriptor clause); the runtime clauses of C7 sit in their Parts, keyed by "no-commit install" and written the same in both installs.
**Driver:** review/standards/iteration-01.md#C1; AC-6.1, AC-6.2, AC-6.4, DL-011.
**Alternatives considered:** move the C7 clauses into Rule 8, which leaves the always-loaded steering silent on the mode at runtime.
**Evidence:** `prompts/setup-kiro.txt` Rule 8 ("no Part's own text changes for it"); `clients/claude/rules/keep-git-clean.md` ("in a no-commit install" clauses of #172).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-020 — 2027-01-01T15:31:41Z — spec-author — phase:DESIGN

**Decision:** In a no-commit install IMPLEMENT's batch boundary awaits no run: its CI wait is PR step 6's, and VERIFY follows the last wave's commit with no CI run id, the verifier taking its no-run case.
**Driver:** review/spec-review/iteration-02.md#B1; AC-5.2, AC-5.6, DL-018.
**Alternatives considered:** push for a CI run before VERIFY, which breaks AC-5.2's first push at PR step 3; VERIFY after PR step 6, which puts the pull request before the verdict and DOCUMENT's commit on a second push.
**Evidence:** `clients/claude/commands/work-issue.md` Step 6 (the verifier runs after the waves, before Step 7's single push); `clients/kiro/agents/adversarial-verifier.md` step 1 ("Run the suite locally only when no CI run exists for the SHA").
**Supersedes:** none
**Artifacts touched:** design.md

## DL-021 — 2027-01-01T15:43:59Z — spec-author — phase:DESIGN

**Decision:** The design is approved at iteration 03.
**Driver:** spec-review and test-architect iteration 03 READY with 0 A/B; security, standards, best-practice and devops READY at their last pass.
**Evidence:** review/review-latest.md (design iteration 03, "Verdict: APPROVED").
**Supersedes:** none
**Artifacts touched:** design.md

## DL-022 — 2027-01-01T15:43:59Z — spec-author — phase:TASKS

**Decision:** Two waves: wave 1 is C1 with its unit and end-to-end checks; wave 2 is the Kiro work texts (C2 to C7) with their pins; C8's map edit is in F.1.
**Driver:** the texts name `worktree-install --client kiro`, which wave 1 builds; KT13 reads wave 1's end-to-end file; design § Files.
**Alternatives considered:** one wave, where the texts name an option no script has at the red run and KT13 reads a file its own batch writes; a wave per text file, where the one pin module 2.1 writes would span waves.
**Evidence:** design.md § Testing strategy (KT13, KT5); `.claude/specs/issue-178-worktree-no-commit-install/tasks.md` (wave 1 the step, wave 2 the texts).
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-023 — 2027-01-01T16:02:26Z — spec-author — phase:TASKS

**Decision:** The tasks are approved at iteration 01; its C and D findings are applied by restatement, KT14 read as red in 2.1 (the test lane's C1) over the spec lane's guard wording.
**Driver:** review/spec-review/tasks-iteration-01.md and review/test-architect/tasks-iteration-01.md, both READY with 0 A and 0 B.
**Alternatives considered:** KT14 as a guard that subtracts the section and close-session's block only where found, which contradicts the wave rule that a passage is asserted found first.
**Evidence:** review/test-architect/tasks-iteration-01.md#C1; tasks.md § Every wave.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-024 — 2027-01-01T19:34:24Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The wave 2 texts keep three wording choices of their implementers, and design C4 and C5 are restated to match: auto-work's exit 2 keeps every escalated issue (AC-2.8 "an escalation included"), continue-work's Step 4 is one sentence so a committed install cannot read its second half, and no Kiro text cites "Resolution 2" (a design pointer a reader cannot follow).
**Driver:** IMPL 2.4, 2.5 and 2.6 reports; every KT row on those files passes.
**Alternatives considered:** the design's wording verbatim (C4's "An ambiguous issue keeps" narrower than AC-2.8; C5's second sentence unkeyed, against KT14's intent).
**Evidence:** `clients/kiro/prompts/auto-work.md` exit 2; `clients/kiro/prompts/continue-work.md` Step 4; requirements.md AC-2.8.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-025 — 2027-01-01T22:03:34Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The merge of origin/main (#231) keeps both constants of the one `test/test_kiro_no_commit_texts.py` hunk (`ISSUE_196_AC_6_5`, `AC_4_OF_231`), and the Kiro work-time `install_mode.py exclude <entry>` wording stays: the #231 ledger row "install_mode exclude" already records that argument form for both clients, so no second row is written.
**Driver:** code-merge-reviewer report (DL-011, DL-012 of its own log); `memory_compile.py search keep-git-clean` hit.
**Alternatives considered:** move the Kiro texts to `--entries-file` (a spec change outside the frozen scope; the Claude twins keep the argument form by #231's choice).
**Evidence:** merge commit 29ac6bf; `docs/findings-ledger.md` row "install_mode exclude"; `test/test_kiro_no_commit_work_texts.py` pins.
**Supersedes:** none
**Artifacts touched:** test/test_kiro_no_commit_texts.py, decisions/decision-log.md

## DL-026 — 2027-01-02T01:46:58Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof gate cycle 1 rejected: the verifier's F1 (AC-5.2) and F2 (AC-5.5) mutants survive because KT8 and KT9 check phrase presence only; the two tests are strengthened to bind each disclosure answer and each CI condition to its own outcome, the texts unchanged.
**Driver:** `evidence/verify/verifier-report.md` REFUTED F1 F2 (mutants W2-M9, W2-M10, 753 passed each).
**Alternatives considered:** reword the texts (they already state the right pairing; the gap is the test's).
**Evidence:** `evidence/verify/mutant-W2-M9.txt`, `mutant-W2-M10.txt`; the rework captures `evidence/verify/rework-F1-red.txt`, `rework-F2-red.txt`, `rework-green.txt`.
**Supersedes:** none
**Artifacts touched:** the KT8/KT9 test module, decisions/decision-log.md

## DL-027 — 2027-01-02T02:23:17Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof gate cycle 2 rejected: KT8 and KT9 bind each condition's outcome over its whole sub-bullet (cut where another condition of the step opens), not its first sentence, and KT9 pins GitHub's "each run awaited"; the texts unchanged.
**Driver:** `evidence/verify/verifier-report.md` § Cycle 2 REFUTED F3 (mutant C2-V1) and F4 (mutant C2-V4), 766 passed each.
**Alternatives considered:** one sentence per sub-bullet enforced on the texts (a text rule the ask does not make).
**Evidence:** `evidence/verify/cycle2-C2-V1.txt`, `cycle2-C2-V4.txt`; the rework captures `evidence/verify/rework2-*.txt`.
**Supersedes:** DL-026 (its sentence-scoped binding)
**Artifacts touched:** the KT8/KT9 test module, design.md § Testing strategy KT8/KT9, decisions/decision-log.md
