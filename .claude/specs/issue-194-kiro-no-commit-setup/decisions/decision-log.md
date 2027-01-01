# Decision Log

## DL-001 — 2027-01-01T06:22:55Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one prompt (`prompts/setup-kiro.txt`) gains the install question and a no-commit branch across several Parts, with one design choice open (what the install does if Kiro does not load or search an excluded `.kiro/`).
**Driver:** the issue body's "Tier: M" line and its Open questions; `proportionality.md` (a feature across several parts of one component with a design choice).
**Alternatives considered:** S — rejected, the ask has an open design choice and a new end-to-end check.
**Evidence:** research/issue-194.json `body` ("Tier: M", "Open questions")
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompts.md

## DL-002 — 2027-01-01T06:34:24Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The no-commit Kiro install keeps `.kiro/` in the tree, listed in `.git/info/exclude` (never the global excludes file); it loads and is read by path, and because Kiro's grep and glob skip excluded paths, the setup tells a Kiro session to read an excluded framework file by path or search it with the shell; draft AC-4's "search tools SHALL find a file under it" is restated accordingly.
**Driver:** the issue's Open questions (which design if excluded files are not searchable); research/kiro-behaviour.md sections 1 and 2; the operator's answer on #166 (Kiro in scope).
**Alternatives considered:** the global `~/.kiro/` — shared by every project on the machine and no global location for specs; no hidden mode for Kiro — contradicts the operator's answer.
**Evidence:** research/kiro-behaviour.md (kirodotdev/Kiro issue 8472; the IDE `grep_search` ripgrep call; the kiroignore page's read sources)
**Supersedes:** none
**Artifacts touched:** research/kiro-behaviour.md, decisions/decision-log.md

## DL-003 — 2027-01-01T06:34:24Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The probe work item cannot be automated: a headless Kiro session needs the `KIRO_API_KEY` environment variable or the operator's stored login; the end-to-end check stops at the file system (AC-2, AC-3, AC-5 and the loadable layout), as the issue's E2E item allows, and the probe's routing is a findings-ledger row at close.
**Driver:** research/kiro-behaviour.md section 3; `no-environment-vars.md`; `always-test-e2e.md` (no human step).
**Alternatives considered:** a one-off local probe on the operator's stored login — not a reproducible test, and it sends a prompt on the operator's account.
**Evidence:** research/kiro-behaviour.md section 3 (`kiro-cli chat --help`; the authentication page)
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro no-commit mode skips Parts 7.0 to 7.5 (the CI jobs and the merge steward) naming #196, and Part 6.2's `framework_update_issue.py labels` naming #195 (AC-2.8).
**Driver:** the Claude rows these mirror (`skipped: #172`, `skipped: #183`) name the Claude Code children of #166; the plan gives Kiro its own, #196 (working an issue) and #195 (update).
**Alternatives considered:** naming #172 and #183 as Claude's Rule 8 does — they are the Claude Code column of the plan, not the Kiro one.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md §8.1 (the stage table's Kiro column); prompts/setup-claude.txt Rule 8 table; test/test_install_mode_texts.py `SKIP_ISSUES`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-005 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** A target with `.kiro/FRAMEWORK_COMMIT` and no mode record reads as the committed install (UB-2), and the no-commit Kiro marker is written untracked (AC-3.1); both are stated as behaviour, and whether `install_mode.py` learns `.kiro` or the prompt checks the marker itself is the design's choice.
**Driver:** issue UB-2 and AC-3; `read_mode` falls back only to `.claude/FRAMEWORK_COMMIT`, so a committed Kiro install with no record reads `not-installed` today, and `write_marker` writes only that path.
**Alternatives considered:** fixing the mechanism in the requirements — a choice between two mechanisms, not a behaviour.
**Evidence:** src/payload/scripts/install_mode.py `read_mode`, `write_marker`, `MARKER_RELATIVE`; src/payload/scripts/framework_update_check.py `MARKER_PATHS`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-006 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The Kiro setup asks the disclosure question with a `no-commit` answer, and where the record holds `no-commit` with the answer `unasked`, and records it with `set --mode no-commit --disclosure <answer>` (AC-6.1, AC-6.2).
**Driver:** #166 decision 5 ("the install only records that the target requires a disclosure"); the wrappers refuse `create-pr` and `mr create` in every no-commit clone whose answer is `unasked`, whichever client runs them (#172 AC-6.4).
**Alternatives considered:** leaving it to #196, as #177 left it to #172 — that was before the record had a `disclosure` member; here every Kiro no-commit install would be refused at `create-pr` until the operator ran `set` by hand.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md §8 decision 5; src/payload/scripts/github_wrapper.py `_refuse_no_commit`, `DISCLOSURE_UNASKED_REFUSAL`; .claude/specs/issue-177-no-commit-install-question/requirements.md § Residuals
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-007 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** The install rules are added after Rule 6 as Rules 7 and 8, Rule 8 the no-commit mode; Rule 6 keeps its number and heading (UB-3).
**Driver:** test/test_framework_update_check_texts.py cuts Rule 6's section from `RULE_6_KIRO = "### Rule 6:"` to the next heading or `---` line.
**Alternatives considered:** Claude's layout (the install state in a situation rule before the pin rule) — it renumbers Rule 6 and every text and test that names it.
**Evidence:** test/test_framework_update_check_texts.py `RULE_6_KIRO`, `SUBSECTION_END_RE`; research/codebase.md §4
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-008 — 2027-01-01T06:42:39Z — spec-author — phase:REQUIREMENTS

**Decision:** Part 6.2 copies `install_mode.py` to `scripts/` in both modes (AC-2.7, UB-1).
**Driver:** `run_checks.py` and `run_tests.py` read the no-commit mode only through an `install_mode.py` beside them and take its absence as the committed install; PART 9's Step A remedy runs `scripts/install_mode.py exclude`.
**Alternatives considered:** copying it in the no-commit mode only — the committed Claude install copies it too (#177 UB-1), and one copy list serves both modes.
**Evidence:** src/payload/scripts/run_checks.py `main` docstring; research/codebase.md §3; prompts/setup-claude.txt Rule 8 (the Part 5.3 row)
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-009 — 2027-01-01T06:46:22Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** The Kiro report's "not yet available" line names #196 and #195 only, not #178.
**Driver:** the requirements author's open question; #178's worktree install is called only from the Claude flow texts, and the Kiro session that would create worktrees is #196.
**Alternatives considered:** name #178 as well — nothing in the evidence has #178 cover a Kiro session.
**Evidence:** docs/reports/no-commit-install-research-2026-12-19.md section 8.1 (the Claude and Kiro columns)
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-010 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** `install_mode.py` learns Kiro: with no record `read_mode` gives `committed` where any of `framework_update_check.MARKER_PATHS` exists, and `marker --client {claude,kiro}` (default `claude`) writes the client's fixed marker untracked (UB-2, AC-3.1).
**Driver:** DL-005 left the mechanism to the design; UB-2 and AC-3.1 need a unit-testable behaviour.
**Alternatives considered:** the prompt checks `.kiro/FRAMEWORK_COMMIT` and writes the marker itself — no unit test, and `get` stays wrong for every caller; `marker --path` — writes any path the caller names.
**Evidence:** src/payload/scripts/install_mode.py `read_mode`, `write_marker`; src/payload/scripts/framework_update_check.py `MARKER_PATHS`; github_wrapper.py, gitlab_wrapper.py, run_checks.py, run_tests.py compare `read_mode` only with `MODE_NO_COMMIT`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** The no-commit steering texts (the 8.37 search bullet, the 9.4 Step A remedy) are held in Rule 8 and written only in the no-commit mode; the committed install writes 8.37 and 9.4 unchanged (UB-1, AC-4.2).
**Driver:** UB-1; the steering files are inline blocks of `prompts/setup-kiro.txt` PART 8 and PART 9, not files under `clients/kiro/`.
**Alternatives considered:** editing 8.37 and 9.4 in place with a conditional clause for both modes — changes the committed install's bytes.
**Evidence:** prompts/setup-kiro.txt PART 8 (8.37) and PART 9 (9.4); clients/kiro/ holds only `agents/`, `prompts/`, `README.md`; prompts/setup-claude.txt Rule 8 ("no Part's own text changes")
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** The shell search for an excluded path is `git grep --untracked --no-exclude-standard -n -e <pattern> -- <path>` (AC-4.2).
**Driver:** Kiro's grep and glob skip paths `info/exclude` hides (DL-002); the form must search them and pass the pattern safely.
**Alternatives considered:** `git grep --no-index` — git documents it for searching files not managed by git, not ignored files of a clone; `rg --no-ignore` — a tool the setup neither installs nor checks, and 8.37 names `rg` as forbidden.
**Evidence:** git-scm.com/docs/git-grep (`--no-exclude-standard`: "Also search in ignored files by not honoring the .gitignore mechanism. Only useful with --untracked."); git-scm.com/docs/gitignore (`$GIT_COMMON_DIR/info/exclude` is one of those sources)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** PART 13 item 3 in the no-commit mode checks the configuration only and makes no commit or push; items 5b and 12 and item 11's post-deploy clause are `skipped: #196` (AC-2.1, AC-2.8).
**Driver:** AC-2.1 (no commit in the target); AC-2.8 (the work-session and CI steps name #196).
**Alternatives considered:** setup-claude Rule 8's Part 11 item-3 row verbatim — it proves the split with a commit and a push.
**Evidence:** prompts/setup-claude.txt Rule 8 (the Part 11 item 3 row); prompts/setup-kiro.txt PART 13 items 3, 5b, 11, 12
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** In the no-commit mode PART 12's `.gitattributes` union lines are not written (AC-2.6).
**Driver:** AC-2.6 ("No ... `.gitattributes` line ... SHALL be written") read as binding every Part, PART 12 included.
**Alternatives considered:** untracked only, as setup-claude Rule 8's Part 9 row does — contradicts AC-2.6's wording.
**Evidence:** requirements.md AC-2.6; prompts/setup-claude.txt Rule 8 (the Part 9 row); prompts/setup-kiro.txt PART 12
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2027-01-01T07:06:21Z — spec-author — phase:DESIGN

**Decision:** Rule 8 carries setup-claude Rule 8's disclosure block byte for byte; its prose names the wrappers' refusal to open a pull request, not the Claude work session's stop (AC-6.1).
**Driver:** AC-6.1; the refusal is #172's `_refuse_no_commit`, shared by every client, while the Kiro work session is #196.
**Alternatives considered:** a Kiro-specific disclosure wording — two texts for one recorded answer.
**Evidence:** prompts/setup-claude.txt Rule 8 (the disclosure block); src/payload/scripts/github_wrapper.py `_refuse_no_commit`, `DISCLOSURE_REQUIRED_REFUSAL`, `DISCLOSURE_UNASKED_REFUSAL`; .claude/specs/issue-172-no-commit-work-session/design.md C3 step 4
**Supersedes:** none
**Artifacts touched:** design.md

## DL-016 — 2027-01-01T07:08:22Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The author's open question is settled without the operator: the 8.37 search bullet reaches the no-commit install only, through Rule 8, as design.md already says.
**Driver:** UB-1 (the committed install's files unchanged); a conditional clause in 8.37 changes the committed install's bytes.
**Alternatives considered:** one conditional 8.37 text for both modes — breaks UB-1.
**Evidence:** requirements.md UB-1; design.md D5 (the 8.37 search bullet) and DL-011
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-017 — 2027-01-01T07:34:26Z — spec-author — phase:DESIGN

**Decision:** TXT-18 pins the whole folded text of Rule 7, Rule 8 (prose, rows R1 to R27, fenced blocks) and PART 13 item 14 against reviewed constants, so the "no ... written" and "SHALL NOT check" clauses of AC-2.6 and AC-2.9 fail on the opposite text.
**Driver:** review/test-architect/iteration-01.md#B1 (AC-2.6 and AC-2.9 had no test that fails on the opposite text).
**Alternatives considered:** a negation check per clause in TXT-8 and TXT-15 — it reads the polarity only of the phrases it names; an end-to-end run of Parts 2, 4, 12 and 13 — no machine path runs the prompt's Parts (DL-003).
**Evidence:** test/test_install_mode_texts.py `test_rules_6_and_7_keep_their_reviewed_text`, `RULE_6_TEXT`, `RULE_7_TEXT`; design.md § Testing Strategy (TXT-18)
**Supersedes:** none
**Artifacts touched:** design.md

## DL-018 — 2027-01-01T07:42:56Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The design is approved after iteration 02 (all six lanes 0 A, 0 B), with its three C/D findings applied once by the orchestrator, and goes to TASKS.
**Driver:** review/<lane>/iteration-02.md, every lane CLEAN; iteration 01's two B (security B1, test-architect B1) closed.
**Evidence:** review/review-latest.md; review/security/iteration-02.md; review/test-architect/iteration-02.md
**Supersedes:** none
**Artifacts touched:** design.md, review/review-latest.md

## DL-019 — 2027-01-01T07:54:24Z — spec-author — phase:TASKS

**Decision:** tasks.md runs two waves: the setup-kiro text and TXT-1 to TXT-18 first; then D1 and D2 with their unit rows, the end-to-end module, TXT-19 and the map (D8), so the end-to-end module, which loads the text module's cuts at import, is red on the marker step.
**Driver:** design.md § Testing Strategy (end-to-end step 5 takes its steering files with the cuts of `test/test_kiro_no_commit_texts.py`); `parallel-by-default.md` (a wave's tasks own disjoint files and depend only on earlier waves); every TEST task red on an assertion.
**Alternatives considered:** one wave — the end-to-end task would depend on a file another task of its wave writes; the mode script first and the end-to-end module last — green when written, red on nothing.
**Evidence:** design.md § Testing Strategy "The end-to-end check" step 5; test/e2e_installer/e2e_install_mode.py `NoCommitSequence.mode_script` (a failed step is recorded and the sequence goes on); src/payload/scripts/install_mode.py `_command_marker` (no `--client` today)
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-020 — 2027-01-01T08:13:00Z — issue-work-orchestrator — phase:TASKS_REVIEW

**Decision:** tasks.md is approved after tasks iteration 01 (both lanes 0 A, 0 B), its seven C/D findings applied once; F.1 captures the PR run to `evidence/regress/ci-<run id>-<sha>.txt` and runs the one delta review of the implemented diff the phase file's VERIFY names.
**Driver:** review/spec-review/tasks-iteration-01.md C3, C4; review/test-architect/tasks-iteration-01.md; .claude/specs/_workflow/phases/spec-phase-implement.md § Batch boundary, § VERIFY
**Evidence:** review/spec-review/tasks-iteration-01.md; review/test-architect/tasks-iteration-01.md
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-021 — 2027-01-01T09:41:42Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The trunk 7ca1346 (#178's `worktree-install`) is merged into the branch (7943484) after wave 2's red commit and before its IMPL tasks, and wave 2's green capture adds `src/payload/test/test_install_mode_worktree.py`, the merged reader of `install_mode.py`.
**Driver:** #178 landed in the two files tasks 2.4 and 2.5 edit (`src/payload/scripts/install_mode.py`, the map's install_mode bullet); `git merge-tree` reported no conflict.
**Alternatives considered:** merge at F.1 step 1 only — the IMPL tasks would write against a base the trunk has left, and the conflict would come later in the same lines.
**Evidence:** `git merge-tree --write-tree --name-only origin/main HEAD` exit 0; merge commit 7943484
**Supersedes:** none
**Artifacts touched:** the merge commit; evidence/green/wave-2.txt (its command list)

## DL-022 — 2027-01-01T11:14:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The trunk ba8cf2a (#191's team claims) is merged into the branch by code-merge-reviewer (de52fc3), TXT-10 compares Kiro's disclosure block with the one Rule 8 block that asks about disclosure, and the final capture is run again on the merged head with the team-claims tests of both wrappers added.
**Driver:** #191 added the team question to setup-claude Rule 8, so `_same_block_gaps` met two question blocks (`test_rule_8_asks_the_disclosure_question` failed once, 384 passed); AC-6.1 names only the disclosure question.
**Alternatives considered:** carry the team question into Kiro's Rule 8 — rejected, #191 leaves the Kiro texts to #196.
**Evidence:** worktree `.claude/agent-state/code-merge-reviewer/decision-log.md` DL-001 to DL-005; its run `385 passed`; `CHECK SUMMARY - 3 passed`.
**Supersedes:** none
**Artifacts touched:** the merge commit; test/test_kiro_no_commit_texts.py; design.md (the disclosure sentence); docs/forLLMConsumption.md (the Designs list)

## DL-023 — 2027-01-01T12:45:54Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The verifier's REFUTED verdict (proof gate cycle 1 of 3) is met by pinning Rule 6's staging paragraph and Part 6.2's mode-script bullet in TXT-18's full-text pin (`RULE_6_STAGING_TEXT`, `MODE_SCRIPT_BULLET_TEXT`), not by adding negation checks to TXT-1 and TXT-13.
**Driver:** evidence/verify/verifier-report.md AC-1.1 (W1-M6 "never outside" survived TXT-1) and AC-2.7 (W1-M7 "never copy from" survived TXT-13).
**Alternatives considered:** an `_affirms` clause check per phrase — covers only the negation words it lists, where DL-017's full-text pin covers every rewording.
**Evidence:** tmp mutant run on the new pin: W1-M6 and W1-M7 each `1 failed, 52 passed`, survivors=[]; unmutated `53 passed`.
**Supersedes:** none
**Artifacts touched:** test/test_kiro_no_commit_texts.py; design.md § Testing Strategy (TXT-18 row and oracle)

## DL-024 — 2027-01-01T13:01:02Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Diff review 01 (five lanes READY, best-practice 1 B): B1 accepted as its proposed text edit (Rule 8 and Step A's remedy run `install_mode.py exclude` from PowerShell or Command Prompt on Windows, and stop on an `excluded` line that differs from the entry given); security/best-practice C1 (the `dir` only the operator can write), test-architect C1/C2 (plain-form pins of the PART 13 marker and Rule 6 one-message sentences) and standards B1 (`split(sep=...)`) applied; the setup-claude twin of B1 goes to issue-intake; the rest to the ledger.
**Driver:** review/best-practice/diff-iteration-01.md#B1 (a Git Bash probe: `exclude /venv` wrote `C:/Program Files/Git/venv`; AC-2.1, AC-2.2); review/standards/diff-iteration-01.md#B1.
**Alternatives considered:** a guard in `install_mode.py exclude` refusing a rewritten entry — new behaviour beyond the frozen ask, and it would change setup-claude's path too; left to the intake issue.
**Evidence:** review/*/diff-iteration-01.md; msys2.org/docs/filesystem-paths/; kiro.dev/docs/ide/chat/terminal/.
**Supersedes:** none
**Artifacts touched:** prompts/setup-kiro.txt (Rule 6, Rule 8, Step A's remedy); design.md (D3, D5, TXT-18); test/test_kiro_no_commit_texts.py
