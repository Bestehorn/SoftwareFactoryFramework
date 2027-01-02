# Decision Log

## DL-001 — 2027-01-01T10:59:36Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: requirements, design and tasks under the M caps, the full review panel, wave-parallel implementation.
**Driver:** #186's ask spans both wrappers, the claim gate and the tracking texts, with one design choice (how the tracker repository is named).
**Alternatives considered:** S — rejected, several components and a design choice.
**Evidence:** #186 body, "Tier: M" and "Work items"; #166 answer "Team from stage 1" (comment on #186).
**Artifacts touched:** prompts.md, decisions/decision-log.md

## DL-002 — 2027-01-01T11:20:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** When a companion issue closes is asked once on #186 (Q001); AC-6.1 states the recommended option (closed at the end state with the pull request's URL) and is marked provisional; the rest of the spec proceeds.
**Driver:** no merged text settles it (texts map: `close-session.md` Step 7 "closes nothing", end state `pull request open — target CI green`); two defensible deliverables, the second needing a later-run closer.
**Alternatives considered:** design both and let a setting choose — rejected, doubles the texts and the forge check.
**Evidence:** qa_log.md Q001; #186 comment posted 2027-01-01T11:07:58Z.
**Artifacts touched:** qa_log.md, requirements.md (AC-6.1)

## DL-003 — 2027-01-01T11:20:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Requirements accepted as written: `call` of a tracker record is a tracker verb (AC-1.3), a tracker write to any repository but the companion is refused (AC-3.1), AC-3.2 sends no WRITE request when the companion cannot be named or is the target, and the claims go to the companion whatever claims place is recorded (AC-1.2, AC-5.1).
**Driver:** the GitLab texts tick and note through `call plan#update-an-issue`, so `call` must follow the tracker; identifying the target under another name needs reads (#191 AC-2.5, DL-015).
**Alternatives considered:** keep the claims on a recorded claims place beside the companion — rejected, two trackers for one issue.
**Evidence:** wrapper map (`github_wrapper._no_commit_kind`, `gitlab_wrapper._handler_kinds`, `_call_kind`); #191 requirements Residuals ("claims carried over into the companion's tracker: #186").
**Artifacts touched:** requirements.md

## DL-004 — 2027-01-01T11:58:00Z — spec-author — phase:DESIGN

**Decision:** The companion is named on every run from the companion checkout's `origin` (`install_mode.companion_location`), and nothing new is recorded; the wrapper swaps the owner/repo (GitLab project) through a `Route` value so no handler changes.
**Driver:** AC-1.1, AC-3.2; the root record's grammar admits no second member and `install_mode.py set` rewrites the mode record whole.
**Alternatives considered:** record the companion at bind time — a second record with its own staleness; pass the companion into each handler — every handler changes.
**Evidence:** design.md C1, C3; `install_mode` root-record grammar; `github_wrapper._run_command`.
**Artifacts touched:** design.md

## DL-005 — 2027-01-01T11:58:00Z — spec-author — phase:DESIGN

**Decision:** In companion mode the claim verbs run the committed claim bodies (claim label, in-progress label, assignee) on the companion and never read the recorded claims place; `issue search` is a tracker verb for every `--kind`.
**Driver:** AC-1.2 names the in-progress label and the assignee, which #191's team bodies never write; the Glossary lists `issue search` as a tracker verb.
**Alternatives considered:** the team bodies on the companion — AC-1.2 unmet; `issue search --kind pr` on the target — a verb whose place depends on an argument.
**Evidence:** design.md § Deviations flagged; requirements.md AC-1.2, Glossary.
**Artifacts touched:** design.md

## DL-006 — 2027-01-01T11:58:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design is accepted for review as written (43 KB of 60 KB); the six-lane panel runs iteration 01.
**Driver:** tier M (DL-001); AC-6.1 stays provisional on Q001 (DL-002).
**Alternatives considered:** none.
**Evidence:** design.md; `wc -c` 43,227 B.
**Artifacts touched:** none

## DL-007 — 2027-01-01T11:58:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The `Refs #X` commit reference on the target branch in companion mode is a residual routed to the findings ledger, not a new requirement.
**Driver:** scope: AC-7.2 covers the pull request body only (`proportionality.md`, scope freeze); reversible, so not asked.
**Alternatives considered:** add a commit-message requirement — enlarges the ask; ask the operator — a reversible detail.
**Evidence:** design.md § Residuals; requirements.md AC-7.2.
**Artifacts touched:** design.md § Residuals

## DL-008 — 2027-01-01T12:25:00Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 01: 12 A/B → 10 root causes, all accepted as restatements; AC-1.1, AC-2.1 and AC-4.2 are restated to what the design does (identity reads first; `call` naming another repository; only wrapper creates judged by provenance).
**Driver:** review/review-latest.md R1–R10; spec-review B1 and security B1 (a `gh`/`glab` create would file on the target, which the ask forbids).
**Alternatives considered:** lift the no-commit refusal for every create (the design as written) — a write path to the target's tracker.
**Evidence:** review/review-latest.md; `src/hooks/gate_filing.py` `_create_arguments`, `FORGE_CLIS`.
**Artifacts touched:** review/review-latest.md

## DL-009 — 2027-01-01T12:25:00Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Writes keep going to the companion named by its `origin`; a renamed or moved companion is a flagged deviation (its writes fail until `origin` is updated), not routed by the identity read's answer.
**Driver:** best-practice C3; scope freeze (the smaller change); the failure is loud (exit 1), never a wrong write.
**Alternatives considered:** route writes by the identity answer's owner/name or GitLab id — a second naming path beside AC-3.1's text judgement.
**Evidence:** review/best-practice/iteration-01.md#BP-C3; `docs/api-reference/gitlab/conventions.md` "Redirects for moved or renamed projects".
**Artifacts touched:** design.md § Deviations flagged

## DL-010 — 2027-01-01T12:18:29Z — spec-author — phase:DESIGN-REVIEW

**Decision:** C7's orchestrator, `auto-work.md` and `continue-work.md` rows name the claim verb (`start-issue`/`issue start`) and the orchestrator's row the release verb, so the AC-7.1 phrase table of R5 has text to hold at each site.
**Driver:** R5 (test-architect B3) requires claim spans at four sites and release spans at three; C7 named the verbs only at work-issue and the `auto-work.md` release.
**Alternatives considered:** narrow the phrase table to what C7 named — drops an accepted edit and leaves AC-7.1's claim clause untested at three sites.
**Evidence:** review/test-architect/iteration-01.md#B3; `clients/claude/agents/issue-work-orchestrator.md` "# The no-commit install"; `clients/claude/commands/continue-work.md` Step 5.
**Artifacts touched:** design.md § C7

## DL-011 — 2027-01-01T12:20:12Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Iteration 02 is a delta review by the five lanes that were NOT-READY; devops (READY at 01, its C findings applied) is not re-run. DL-008 and DL-009 carry timestamps ahead of the clock; this entry's is from `date -u`.
**Driver:** review/devops/iteration-01.md `Verdict: READY`; the revision touched devops' areas only through its own accepted C2/C3 edits.
**Alternatives considered:** all six lanes — re-reviews a READY lane's own accepted wording.
**Evidence:** review/<lane>/iteration-01.md verdict lines.
**Artifacts touched:** none

## DL-012 — 2027-01-01T12:28:13Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 02: 5 B → S1–S5, all accepted; a renamed companion is refused by comparing the name it answers (`full_name`, GitLab `path_with_namespace`) with its `origin`'s, in place of DL-009's write-fails deviation; iteration 03 is a delta by the four lanes with findings.
**Driver:** security B2 (after a rename, whatever later holds the old name would receive every tracker write); review/review-latest.md S1–S5.
**Alternatives considered:** keep DL-009's deviation — a wrong write, not a loud failure, once the old name is reused.
**Evidence:** review/security/iteration-02.md#B2 (GitHub "Renaming a repository", GitLab "Repository path changes").
**Supersedes:** DL-009
**Artifacts touched:** review/review-latest.md

## DL-013 — 2027-01-01T12:34:28Z — spec-author — phase:DESIGN-REVIEW

**Decision:** C7's intro gives a site a Companion bound sentence or bullet at each place its row names, not "one", so S2's search finds every phrase of a row that names several places.
**Driver:** review/review-latest.md S2 (only the Companion bound text is searched, "each sentence or bullet"); the `auto-work.md`, `continue-work.md` and `close-session.md` rows name two or three places.
**Alternatives considered:** keep "one" — those sites cannot hold their row's phrases at the places the row names.
**Evidence:** design.md § C7, those three rows; review/test-architect/iteration-02.md#B1.
**Artifacts touched:** design.md § C7

## DL-014 — 2027-01-01T12:45:15Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 03: 4 B → T1–T4, all accepted as restatements (AC-4.2 classes read from each sample's template, a mixed sample refused as `gh`; AC-7.1 searched at every place a row names; a companion answering in another case runs the verb); iteration 04, the last of tier M, is a delta by spec-review and test-architect.
**Driver:** review/spec-review/iteration-03.md#B1 #B2; review/test-architect/iteration-03.md#B1 #B2; standards and security READY.
**Alternatives considered:** approve with the four as residuals — each makes a test fail against a correct build, or pass against a wrong one.
**Evidence:** src/hooks/tests/test_gate_filing.py `BLOCK_TEMPLATES`; src/hooks/gate_filing.py `_nested_commands`; docs/api-reference/github/conventions.md ("not case sensitive").
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-015 — 2027-01-01T12:50:43Z — spec-author — phase:DESIGN-REVIEW

**Decision:** T3's case-insensitive name comparison is restated in design.md's AC-1.1 property and mapping only; requirements.md AC-1.1 is left as written.
**Driver:** review/review-latest.md T3; test-architect B2's Location is design.md § Correctness Properties AC-1.1 and § Acceptance Criteria Mapping; the acceptance criteria are frozen (`proportionality.md` scope freeze).
**Alternatives considered:** add "ignoring case" to requirements.md AC-1.1 — puts a design comparison, which AC-1.1 does not name, into a frozen criterion.
**Evidence:** requirements.md AC-1.1 ("as a committed install runs it"); design.md § C3 step 6 and § C4 step 6 ("case folded"); review/test-architect/iteration-03.md#B2.
**Supersedes:** none
**Artifacts touched:** design.md § Correctness Properties AC-1.1, § Acceptance Criteria Mapping

## DL-016 — 2027-01-01T13:05:02Z — issue-work-orchestrator — phase:DESIGN-REVIEW

**Decision:** Design review 04, the last of tier M: spec-review READY, test-architect 1 B (the case example names no direction, so a one-sided fold passes); the B and every C/D of both lanes are applied by the orchestrator as their proposed restatements, and the design is approved as reviewed. (DL-014's "T1–T4" names three root causes, T1–T3.)
**Driver:** review/test-architect/iteration-04.md#B1 (fixtures `OWNER = "o"`, `REPOSITORY = "r"` fold nothing either way); review/spec-review/iteration-04.md C1, C2, D1; test-architect C1–C3.
**Alternatives considered:** iteration 05 — over the tier-M cap of four design iterations (`proportionality.md`); each edit is a restatement its lane wrote word for word.
**Evidence:** design.md § C3 step 6, § C4 step 6 ("each case folded, differ"), § Correctness Properties AC-1.1, AC-3.2, AC-4.2, § Acceptance Criteria Mapping UB-2.
**Supersedes:** none
**Artifacts touched:** design.md; review/review-latest.md

## DL-017 — 2027-01-01T13:27:06Z — spec-author — phase:TASKS

**Decision:** Three waves — C1, C2 and the AC-6.1 sentence; C3 to C6; the other C7 texts, C8 and the map — with two test files design § Files omits as tasks 2.2 (`test_github_wrapper_team_claims.py`) and 2.7 (`e2e_companion.py`).
**Driver:** disjoint files per wave; AC-7.1's places include two whose text is AC-6.1's sentence alone; Q001 pending (DL-002); C5 turns `e2e_companion.py`'s no-commit `ALLOW` row red; design § Acceptance Criteria Mapping UB-2 names a row in `test_github_wrapper_team_claims.py`.
**Alternatives considered:** AC-6.1 last — AC-7.1's test omits two places until then; the forge modules in a wave of their own — a red capture with no failure.
**Evidence:** `test/e2e_installer/e2e_companion.py` `test_a_gate_started_from_the_target_logs_under_the_companion`; `src/hooks/gate_claim.py` `run`; `.claude/hooks/red_for_right_reason.py` `judge`; design.md § C7, § Files.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-018 — 2027-01-01T13:32:50Z — issue-work-orchestrator — phase:TASKS

**Decision:** design § Files names the two test files DL-017 found missing — `src/payload/test/test_github_wrapper_team_claims.py` (UB-2's former-name row) and `test/e2e_installer/e2e_companion.py` (the gate row C5 turns) — so tasks 2.2 and 2.7 trace to the design.
**Driver:** DL-017; design.md § Acceptance Criteria Mapping UB-2; `test/e2e_installer/e2e_companion.py` `test_a_gate_started_from_the_target_logs_under_the_companion`.
**Alternatives considered:** leave § Files as approved — the tasks review would flag two files no design section names.
**Evidence:** design.md § Files.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2027-01-01T13:57:55Z — issue-work-orchestrator — phase:TASKS-REVIEW

**Decision:** Tasks review 01 (spec READY, test NOT-READY: 1 A) — every finding of both lanes applied as its proposed restatement; the GitLab twin of A1 needs none; tasks.md cut back under its cap by removing repetition; iteration 02 is a delta pass of the test lane alone.
**Driver:** review/test-architect/tasks-iteration-01.md#A1, C1, D1; review/spec-review/tasks-iteration-01.md C1, C2, D1, D2; `proportionality.md` (tasks cap, two tasks iterations for M).
**Alternatives considered:** the author applies them — each edit is a word-for-word restatement its lane wrote; a full two-lane iteration 02 — the spec lane found no A or B.
**Evidence:** `src/payload/test/test_gitlab_wrapper_no_commit.py` `test_reads_and_pushes_are_unchanged_in_no_commit` (compares against a no-record control, which makes the same `Clone.at` call); tasks.md § Wave 2 task 2.2.
**Supersedes:** none
**Artifacts touched:** tasks.md

## DL-020 — 2027-01-01T14:03:29Z — issue-work-orchestrator — phase:TASKS-REVIEW

**Decision:** The tasks are approved: the test lane's delta iteration 02 is READY with no finding and every criterion covered; implementation starts with wave 1.
**Driver:** review/test-architect/tasks-iteration-02.md (Verdict READY); review/spec-review/tasks-iteration-01.md (Verdict READY).
**Alternatives considered:** none
**Evidence:** review/review-latest.md.
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-021 — 2027-01-01T16:26:34Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Design § Acceptance Criteria Mapping's AC-5.1 row now also names task 2.7's end-to-end row. This is a trace restatement only: the row, its file and its job were already in § Files (DL-018) and in tasks.md.
**Driver:** TEST 2.7's report: the mapping named only the unit rows, while F.1 relies on the row in both `installer-e2e` legs.
**Alternatives considered:** leave the mapping as it is. Then the verifier's trace from AC-5.1 would miss the end-to-end row.
**Evidence:** `test/e2e_installer/e2e_companion.py` `test_a_gate_started_from_the_target_logs_under_the_companion`; design.md § Acceptance Criteria Mapping.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-022 — 2027-01-01T19:06:50Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The GitLab wrapper's `Route` and `CompanionCheckout` are `typing.NamedTuple`, and design C4 now says so; the wrapper words both the grammar refusal and the wrong-host refusal `its origin names no project on <hostname>` (C4 step 3, § Error handling).
**Driver:** IMPL 2.9's report: `gitlab_wrapper_fixtures.load_wrapper` loads the script outside `sys.modules`, so `@dataclass` with postponed annotations raises `AttributeError` (reproduced on Python 3.14.2).
**Alternatives considered:** register the module in `sys.modules` in the fixture (a test-helper change outside task 2.9's Files).
**Evidence:** `src/payload/scripts/gitlab_wrapper.py` `Route`, `NO_PROJECT_ON_HOST`; design.md C4; the wave's paired tests, 462 passed.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-023 — 2027-01-01T19:11:28Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The GitHub wrapper's `Route` and `Comparison` are `typing.NamedTuple` as well, and design C3 now says so.
**Driver:** IMPL 2.8's report: `test_wrapper_delivery.py` `load()` runs the entry script outside `sys.modules`, and a dataclass there failed 24 of its rows with `AttributeError` on Python 3.14.
**Alternatives considered:** none (the same cause as DL-022).
**Evidence:** `src/payload/scripts/github_wrapper.py` `Route`, `Comparison`; `src/payload/test/test_wrapper_delivery.py`, 48 passed after the change.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-024 — 2027-01-01T19:37:03Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** C8's `prepare_companion_checkout` takes the companion's `default_branch` and writes the commit identity beside the credential helper into the companion checkout's local config, on both forges.
**Driver:** TEST 3.2's report: `fetch_seed(*, git, default_branch)` needs the branch, and `companion bind` commits the seeded files through `run_git` with no `-c` on a runner with no global identity.
**Alternatives considered:** pass the identity as `-c` to `companion bind` (the product's `run_git` takes none).
**Evidence:** `test/forge/ephemeral.py` `fetch_seed`, `COMMIT_IDENTITY`; `src/payload/scripts/install_mode.py` `run_git`; `test/e2e_installer/e2e_companion.py`.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-025 — 2027-01-01T19:39:22Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** C8 restated to the forges as TEST 3.3 found them: the GitLab companion checkout is left on the companion's default branch by `fetch_seed`, step 6's credential reason is GitHub's only, and step 8's refusal line carries `ERROR:` on GitHub and no prefix on GitLab.
**Driver:** TEST 3.3's report: the bind refuses a checkout on no branch; GitLab's token is in `config/gitlab.json`, which the bind does not move; `gitlab_wrapper.py` logs with `format="%(message)s"`.
**Alternatives considered:** none.
**Evidence:** `src/payload/scripts/gitlab_wrapper.py` `__main__` logging format; `src/payload/scripts/install_mode.py` `MACHINE_ROOTS`; `test/forge_gitlab/forge_companion_session.py`.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-026 — 2027-01-01T19:42:12Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** AC-7.2's "holds no `Refs #X`" is read with C7's and AC-7.2's own "in place of `Refs #X`": the row allows `Refs #` only right after "in place of"; C7's intake sentence says "never", the word AC-7.3 names.
**Driver:** TEST 3.1's report (spec defects 1 and 2).
**Alternatives considered:** drop "in place of `Refs #X`" from the texts (requirements.md AC-7.2 itself says it, so the property would contradict its own criterion).
**Evidence:** requirements.md AC-7.2, AC-7.3; design.md C7 `work-issue.md` and `issue-intake-agent.md` rows; `test/test_companion_texts.py` `test_the_pull_request_body_names_the_target_item`.
**Supersedes:** none
**Artifacts touched:** design.md, decisions/decision-log.md

## DL-027 — 2027-01-02T00:59:16Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The merge of origin/main e6cbfa4 (#194, #231) keeps both sides of its three hunks: the map's `install_mode.py` bullet takes trunk's text whole with C9's companion clause re-inserted, the Designs list names #191, #194 and #186 in landing order, and `test/test_companion_texts.py` keeps both `UB_6` and `AC_1_3_OF_231`.
**Driver:** F.1 step 1; code-merge-reviewer report (its own DL-013 to DL-015).
**Alternatives considered:** none (each side's additions are independent).
**Evidence:** word-level diffs against each parent; 758 passed (13 named and 7 map-reading modules), e2e 20 passed, `mypy src` clean.
**Supersedes:** none
**Artifacts touched:** docs/forLLMConsumption.md, test/test_companion_texts.py, decisions/decision-log.md

## DL-028 — 2027-01-02T01:29:23Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Q001 is still unanswered at F.1, so the change ships on its recommended option (DL-002) and Q001's requirements residual becomes a findings-ledger row under that option; a later answer for "close at merge" is new work, routed then.
**Driver:** F.1 step 5 ("Q001's line as its answer routes it"); `qa_log.md` Q001 "Answer: pending"; no reply on #186 since the question.
**Alternatives considered:** hold the pull request for the answer (the choice is reversible, and `continuous-work.md` does not wait on a reversible decision).
**Evidence:** `qa_log.md` Q001; `docs/findings-ledger.md` row "companion issue reopen".
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md, decisions/decision-log.md

## DL-029 — 2027-01-02T03:46:32Z — issue-work-orchestrator — phase:PR-CI

**Decision:** PR 235's first run (53242525812) failed one test outside the change, so its failed jobs are re-run with no code change; a second run is the cost chosen.
**Driver:** 1 failure across 2 jobs (forge, and report, which reads it) → 1 cause: `forge_framework_update_ask.py::test_mode_opens_a_settings_pr`, where GitHub answered HTTP 500 to `POST .../pulls` on the correct ephemeral target; the other 59 forge tests passed, including both companion sessions and three other pull-request creations.
**Alternatives considered:** resending a failed `POST /pulls` in the transport (by design it resends only an idempotent method answered 502, 503 or 504, and a 500 is not one; a change outside this ask).
**Evidence:** `src/payload/scripts/github_api/transport.py` `TRANSIENT_STATUSES`; the diff `origin/main...HEAD` touches neither the transport nor `framework_update`; run 53242525812 jobs 164880902549 (forge) and 164884616196 (report).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-030 — 2027-01-02T05:59:51Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof-gate cycle 1 is REFUTED on F1 and F2 (cycle 1 of 3); both are reworked in tests only: F1 by a word-for-word pin of each tracker site's Companion bound texts, F2 by tests of the three untested `_companion_checkout` except branches, each red on a named mutant.
**Driver:** `evidence/verify/verifier-report.md` F1 (mutant W3-B left 80 passing), F2 (github_wrapper NotAGitRepositoryError and CompanionRecordError branches, gitlab_wrapper InstallModeError branch).
**Alternatives considered:** an owner-word check per site (a looser pin; a reworded owner phrase other than "target's" would still pass).
**Evidence:** `evidence/verify/verifier-report.md`; captures `evidence/verify/cycle1-mutant-w3-b.txt`.
**Supersedes:** none
**Artifacts touched:** test/test_companion_texts.py, src/payload/test/test_github_wrapper_companion.py, src/payload/test/test_gitlab_wrapper_companion.py, decisions/decision-log.md

## DL-031 — 2027-01-02T05:59:51Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Diff review iteration 01 is READY on all six lanes (0 A, 0 B); its D items are applied as restatements (design exit code, Operability and Rollback sentences, two docstrings, one rewrap) and its C items and residuals go to the findings ledger; no second review iteration.
**Driver:** review/<lane>/diff-iteration-01.md for spec-review, devops, best-practice, security, standards and test-architect; `proportionality.md` scope freeze.
**Alternatives considered:** none
**Evidence:** `review/review-latest.md` (diff iteration 01); ledger rows "companion filing refusal", "companion claim-check forge", "companion ssh origin", "companion issue numbers", "forge product POST 5xx".
**Supersedes:** none
**Artifacts touched:** design.md, docs/findings-ledger.md, src/payload/scripts/github_wrapper.py, src/hooks/gate_filing.py, src/hooks/hooklib.py, review/review-latest.md

## DL-032 — 2027-01-02T07:16:49Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Proof-gate cycle 2 is VERIFIED (cycle 2 of 3): F1 and F2 are closed, no new finding; the fix is accepted and the issue goes to its report and merge.
**Driver:** `evidence/verify/verifier-report-02.md` (mutants T1 to T3, G1 to G4, L1 to L3 each killed); CI run 53262480283 on 9d8cb18, all ten jobs success.
**Alternatives considered:** none
**Evidence:** `evidence/verify/verifier-report-02.md`; `evidence/regress/ci-53262480283-9d8cb18.txt`.
**Supersedes:** none
**Artifacts touched:** evidence/REPORT.md, tasks.md
