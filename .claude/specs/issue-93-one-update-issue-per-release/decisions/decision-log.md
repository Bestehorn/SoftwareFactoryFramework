# Decision Log

## DL-001 — 2026-12-24T03:50:51Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one feature across the filing gate and rule, both wrappers, a new script and the orchestrator ranking, with its design already decided.
**Driver:** Issue #93 Tier line; proportionality.md tier table.
**Alternatives considered:** L (rejected: one subsystem, decided design; re-tier up only if the caps cannot hold the ask).
**Evidence:** Issue #93 body, Tier line; docs/reports/framework-self-update-coordination-2026-12-20.md section 5.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompt.md

## DL-002 — 2026-12-24T03:50:51Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A machine recognises the issue it created by the number its create call returned; no body marker.
**Driver:** Issue #93 open question 1; reconcile keys on the label, the exact title and the lowest number (AC-2), so only the closing machine needs its own number.
**Alternatives considered:** A marker in the body (rejected: adds a parsed field and a second identity for the same fact).
**Evidence:** Report section 5 step 3; the wrappers print the created issue number (github_api commands issues, gitlab_api commands issue).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompt.md

## DL-003 — 2026-12-24T03:50:51Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The labels are created idempotently by a label-create verb (new on the GitHub wrapper; the GitLab label group already exists), called by setup and by the create step when a label is absent; an existing label is success.
**Driver:** Issue #93 work item on the labels and open question 2.
**Alternatives considered:** First use only (rejected: setup verifies labels today for delivery); setup only (rejected: a project installed earlier lacks them).
**Evidence:** Report section 2.3 row Creating a label; src/payload/scripts/gitlab_api/commands/label.py.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompt.md

## DL-004 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** The update steps are one standard-library script, `src/payload/scripts/framework_update_issue.py` (`file`, `take`, `hold-check`, `labels`), reaching the forge only through the wrapper beside it, run as a subprocess, and git; each step holds the result-file lock for its whole run after one non-blocking attempt.
**Driver:** Issue #93 ask ("every step is a deterministic script step"); AC-8.1, AC-8.2; docs/framework-update-check.md "Writers".
**Alternatives considered:** Importing github_api/gitlab_api in process (rejected: two forge code paths, no per-call marker guard); locking only the record write (rejected: two workers of one clone would both create).
**Evidence:** framework_update_check `_answer_under_lock`; hooklib `project_wrapper`; github_wrapper `_refuse_unless_ephemeral`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-005 — 2026-12-24T04:33:58Z — spec-author — phase:REQUIREMENTS

**Decision:** The waiting label is `framework-update-awaiting-approval`; in `ask` mode `file` applies it at a create and a retarget and records `waiting_for_approval: true`, `take` refuses an issue carrying it, and removing it (the approval) is #95's.
**Driver:** The conductor's instruction to decide ask mode for the create step; report section 6, row `ask` ("labelled as waiting for approval").
**Alternatives considered:** `awaiting-approval` (rejected: a project's own label of that name would hold its issues out of SELECT); labelling in #95 only (rejected: an unapproved update could be taken in between).
**Evidence:** Report section 6; clients/claude/agents/issue-work-orchestrator.md SELECT step 0 (skips `awaiting-verification`).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-006 — 2026-12-24T04:33:58Z — spec-author — phase:REQUIREMENTS

**Decision:** After a successful `take` the worker keeps the claim and the branch, posts nothing beyond the claim verb's record and selects its next issue; its close-out releases the claim, a later `take` takes the branch over, and applying the release is #95's.
**Driver:** The conductor's instruction to decide what a worker does after Take before #95; the ask's end state, one worker holding the branch.
**Alternatives considered:** Releasing at once (rejected: every SELECT would take it over again); running prompts/update.txt (rejected: the update run is #95's).
**Evidence:** clients/claude/commands/close-session.md Step 6; report section 5 step 6 (stale holder).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-24T04:33:58Z — spec-author — phase:REQUIREMENTS

**Decision:** The update issue's body carries `Origin: framework-release`, `Subject: process` and `Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue per framework release`; the gate gains the Origin value only.
**Driver:** AC-1.5, AC-1.6, UB-2; the issue's work item names only the Origin value.
**Alternatives considered:** A new `FRAMEWORK-RELEASE` rationale (rejected: a second vocabulary change the ask does not name); no rationale line for this origin (rejected: per-origin gate logic).
**Evidence:** src/hooks/gate_filing.py `RATIONALE_RE`, `run`; clients/claude/rules/issue-filing-discipline.md (HUMAN-REQUEST as its own rationale; the Subject definition).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-008 — 2026-12-24T04:33:58Z — spec-author — phase:REQUIREMENTS

**Decision:** A tag is skipped when no open update issue exists and a closed one is titled for it, judged after the trunk check (`file` exits landed when the trunk carries the tag), alike on both forges.
**Driver:** AC-1.3, AC-5.4; the #90 residual "#93 tells that from a new release"; a GitLab issue has no close reason.
**Alternatives considered:** GitHub `state_reason: not_planned` (rejected: no GitLab counterpart); a skip label (rejected: a new label and an operator act #95 owns).
**Evidence:** docs/api-reference: `state_reason` only in github/rest/issues.md; report section 5 "Skipping a release"; .claude/specs/issue-90-daily-update-check/design.md Residuals.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-009 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** A record's `tag` is the tag of the issue it names: a found issue's own, the target after a create or a retarget, the older tag while its update PR is open.
**Driver:** AC-1.4, AC-5.3; the check keeps an update-steps record only while the newest tag is the record's tag.
**Alternatives considered:** Always the target tag (rejected: with an older update PR open the record would be kept for ever and the newer issue never filed).
**Evidence:** src/payload/scripts/framework_update_check.py `_is_kept` and docstring "Writers".
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** The notes of the releases crossed are their tag messages, fetched credential-free at depth one into a temporary bare repository, the tags named by the check's listing command.
**Driver:** AC-1.5; `git ls-remote` carries no tag message.
**Alternatives considered:** Tag names only (rejected: not the notes); a forge release API (rejected: the source is any git URL, and the project's wrapper serves the project's forge).
**Evidence:** `git for-each-ref refs/tags` in this repository (every release tag is annotated with its release text); git-scm.com/docs/git-fetch; git-scm.com/docs/git-for-each-ref.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** The hold before a merge is `hold-check`, run by `prompts/update.txt` step 8 before its merge or enqueue.
**Driver:** AC-4.2 (issue AC-4: the script checks before claim and before merge); step 8 is today's one update merge.
**Alternatives considered:** Leaving the merge-side check to #95 (rejected: AC-4 is this issue's).
**Evidence:** prompts/update.txt step 8.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-012 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** framework_update_check gives six existing helpers public names with unchanged behaviour: `open_lock`, `record_bytes`, `listing_env`, `url_refusals`, `release_tags`, `marker_text_tag`.
**Driver:** The conductor's instruction to reuse the check's constants and record shape rather than duplicate them; UB-3.
**Alternatives considered:** Copies in the new script (rejected: two copies of the lock, record and URL rules).
**Evidence:** src/payload/scripts/framework_update_check.py `_open_lock`, `_record_bytes`, `_listing_env`, `_refusals`, `newest_tag`, `_marker_tag`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-24T04:33:58Z — spec-author — phase:REQUIREMENTS

**Decision:** SELECT takes an open, unclaimed update issue without the waiting label before every other issue, returned work included, with `take` in place of the claim verb.
**Driver:** AC-5.1; report section 9 answer 6, "First for the next free worker".
**Alternatives considered:** After returned work (rejected: decision 6 says first, and neither order interrupts work in flight).
**Evidence:** Report section 9 answer 6; clients/claude/agents/issue-work-orchestrator.md SELECT step 0.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-014 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** New verbs: GitHub `issue list` (nested, JSON), `list-prs --head` and `label create`; GitLab `mr list --source-branch`; `label create` on both forges succeeds when a read-back after an error answer finds the label; the GitLab retitle sends `call plan#update-an-issue`.
**Driver:** AC-7.1 to AC-7.3; the issue's work items; DL-003.
**Alternatives considered:** `--json` on `list-issues` (rejected: changes a fork-parity verb); trusting GitLab's status for a taken name (rejected: undocumented); a GitLab `issue update` verb (rejected: `call` sends the record `issue close` already uses).
**Evidence:** github_api/commands/claim.py docstring (the `issue search` precedent, the claim label's read-back); gitlab_api/commands/issue.py `OP_UPDATE_ISSUE`; docs.gitlab.com/api/labels; docs.github.com/en/rest/pulls/pulls#list-pull-requests.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2026-12-24T04:33:58Z — spec-author — phase:DESIGN

**Decision:** `take` reads the claim check and the branch before it claims; a branch present with no live claim is taken over by a push leased on the read tip, of the trunk tip when the read tip is its ancestor and of the read tip otherwise; a refused push releases the claim.
**Driver:** AC-3.2 to AC-3.4; report section 5 step 6 (a fast-forward push on top, only with no live claim).
**Alternatives considered:** Judging the live claim after this worker's own claim (rejected: the exclusive claim makes it always hold); a forced push (rejected by the report).
**Evidence:** github_api/commands/claim.py docstring ("A claim is live exactly while its claim label exists"; `claim-check` exit 3); git-scm.com/docs/git-push; git-scm.com/docs/git-ls-remote.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-016 — 2026-12-24T04:50:12Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Every A and B of design iteration 01 is accepted (2 A, 18 B → 16 root causes, review/review-latest.md); the fixes restate or remove text; `take` not checking whether the trunk carries the tag, and GitHub `state_reason` on the duplicate's close, are residuals.
**Driver:** review/security/iteration-01.md#A1, review/test-architect/iteration-01.md#A1, the 18 B of the six lane files; proportionality.md scope freeze.
**Alternatives considered:** Rejecting devops B1 as new scope (rejected: refusing a leftover duplicate restates the ask's "ONE worker holding the branch").
**Evidence:** review/review-latest.md "Root causes"; review/best-practice/iteration-01.md#B1 (probe: a same-commit empty-lease push exits 0 with `=`).
**Supersedes:** none
**Artifacts touched:** review/review-latest.md

## DL-017 — 2026-12-24T05:03:13Z — spec-author — phase:DESIGN

**Decision:** After the update step's `take`, exits 0 and 1 keep `.locks/issue-<N>.lock` and every other exit releases it as SELECT step 4 does.
**Driver:** review/standards/iteration-01.md#B1 (release on every non-zero exit) against review/spec-review-agent/iteration-01.md#C3 (exits 0 and 1 keep it).
**Alternatives considered:** Releasing on exit 1 too (rejected: exit 1 can follow a failed release with the claim held, and close-out finds the claims to release through the lock records).
**Evidence:** clients/claude/commands/close-session.md Step 6 (the claim set from `.locks/issue-<N>.lock` owner records); design.md D6 step 8 (a failed release is `EXIT_ERROR`).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-018 — 2026-12-24T05:03:13Z — spec-author — phase:DESIGN

**Decision:** The end-to-end steps run in the session repository in the order filers, hold, racing claimers, skip, forge facts, renumbered so, with no claim release added.
**Driver:** review/test-architect/iteration-01.md#A1 (reorder) against review/devops/iteration-01.md#B3 (the winner releases its claim before the hold step).
**Alternatives considered:** The winner's release before the hold (rejected: an extra forge step, and the hold's "no claim and no branch" oracle no longer holds).
**Evidence:** test/forge/conftest.py `ephemeral_repository` and test/forge_gitlab/conftest.py `ephemeral_project` (`scope="session"`); design.md D6 steps 3 and 5.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2026-12-24T05:03:13Z — spec-author — phase:DESIGN

**Decision:** The two machines' concurrent starts go through `_invoke_together` of test/forge/ephemeral.py, given a working directory per process, each suite decoding as its `run_together` does.
**Driver:** review/test-architect/iteration-01.md#B1 (an inline `subprocess.Popen` start in the check) against review/devops/iteration-01.md#C3 (a variant in both `ephemeral.py` files); review-latest root cause 3.
**Alternatives considered:** Inline `Popen` in each end-to-end module (rejected: a second copy of the bounded start and the stop-on-failure that `_invoke_together` and its support tests already prove).
**Evidence:** test/forge/ephemeral.py `_invoke_together` (one `directory` for every argv); test/forge_gitlab/ephemeral.py `run_together` (calls `_REUSED._invoke_together`); test/test_forge_support.py `_invoke_together` cases.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-020 — 2026-12-24T05:03:13Z — spec-author — phase:DESIGN

**Decision:** The forge classes' argv is pinned against a recording `WrapperRunner`, row by row of the D2 table, and the interpreter prefix against a `subprocess.run` recorder of `WrapperRunner` alone.
**Driver:** review/test-architect/iteration-01.md#B2 (a `subprocess.run` recorder for every row) against review-latest root cause 14 (a recording `WrapperRunner`).
**Alternatives considered:** Every row through a `subprocess.run` recorder (rejected: repeats the prefix in every row's oracle).
**Evidence:** src/payload/test/test_framework_update_check.py `recording_processes`; design.md D2 `WrapperRunner`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-021 — 2026-12-24T05:03:13Z — spec-author — phase:DESIGN

**Decision:** The fenced code block around each tag message stands on CommonMark's fence rules and GitLab's quick-action extractor source; the finding's claim about the forges' own pages was corrected.
**Driver:** review/security/iteration-01.md#B2, whose proposed sentence states that GitLab runs no quick action from a code block.
**Alternatives considered:** The sentence as proposed (rejected: docs.gitlab.com/user/project/quick_actions states nothing about code blocks, and GitHub's autolink page nothing about code).
**Evidence:** spec.commonmark.org/0.31.2 section 4.5; gitlab.com/gitlab-org/gitlab lib/gitlab/quick_actions/extractor.rb `perform_regex` comment; docs.github.com autolinked-references page (no code-block statement).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-022 — 2026-12-24T05:24:11Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design is approved as reviewed after iteration 03; the one open B (the AC-5.1 text oracle) is fixed by the restatement both iteration-03 lanes proposed, applied verbatim without a fourth iteration.
**Driver:** review/test-architect/iteration-03.md#B1 and review/spec-review-agent/iteration-03.md#C1 (same edit); every other lane READY at iteration 02 or 03.
**Alternatives considered:** A fourth iteration for the one phrase (rejected: the edit is the lane's own proposed text, and the cap is four).
**Evidence:** review/review-latest.md "Iteration 03 (delta)"; design.md Correctness Properties AC-5.1.
**Supersedes:** none
**Artifacts touched:** design.md, review/review-latest.md

## DL-023 — 2026-12-24T07:09:30Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** The implementation keeps three orderings that differ from the design text: `file` renders the body before ensuring the labels, `take` runs the ancestry test right after reading the branch (before the hold list and the claim), and the trunk markers are found with `git ls-tree` before `git show`; each leaves fewer forge writes on failure and every acceptance criterion unchanged.
**Driver:** T-2.2 implementer report; design D4 step 7, D5 (a failed notes fetch creates nothing), D6 step 7.
**Alternatives considered:** Reordering the script to the design text (rejected: a merge-base error after the claim needs a release, and a failed body after the labels leaves label writes for nothing).
**Evidence:** src/payload/scripts/framework_update_issue.py; evidence/green/wave-2.txt (src/payload/test/test_framework_update_issue.py, 134 rows).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/framework_update_issue.py

## DL-024 — 2026-12-24T08:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** `file`'s reconcile lists the open update issues again, `RECONCILE_PAUSE_SECONDS` apart, until the list shows this run's own issue or `RECONCILE_DEADLINE_SECONDS` pass, then keeps the lowest; past the deadline it reads its own issue and raises naming its state and labels. The forge suite's list reads wait the same way, bounded, and AC-10.2 and D4 say "within the deadline" instead of "at once".
**Driver:** CI run 51536975747, job forge: machines A and B both answered `created` (#8, #9), and five label lists over four tests answered `[]`; forge-gitlab passed, so the at-once list holds on GitLab and not on GitHub.
**Alternatives considered:** A fixed pause after the create (rejected: no documented bound, and the own issue's visibility is the observable condition); reading the neighbouring issue numbers (rejected: unbounded reads, a new design); keeping AC-10.2 at once (falsified by the run).
**Evidence:** CI run 51536975747 job 159276476491, `test/forge/forge_framework_update.py` `_the_open_update_issue`; the GitHub read-after-write precedent `github_api/commands/claim.py` `_refuse_unreadable_taken_label`.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/framework_update_issue.py, src/payload/test/test_framework_update_issue.py, test/forge/forge_framework_update.py, requirements.md AC-10.2, design.md D4

## DL-025 — 2026-12-24T08:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The wave-1 subject over 72 characters is reworded by rebuilding the series on the new branch `issue-93-single-update-issue-per-release` with a new PR; PR 154 is closed as superseded. Nothing is force-pushed.
**Driver:** review/standards/verify-01.md#ST-V1-B2.
**Alternatives considered:** A lease-guarded force-push onto PR 154's branch (rejected: `continuous-work.md` Exception 1 with a reversible path open); leaving the subject (rejected: a B).
**Evidence:** issue 96's DL-009 took the same path; `git log --format=%s 37995cd..073e2c3`.
**Supersedes:** none
**Artifacts touched:** the git history of the issue branch

## DL-026 — 2026-12-24T08:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The single list reads of `take` (the hold, a lower-numbered issue) and of `file`'s skip check stay single reads; on GitHub a hold or a close within the list's lag before them is not seen. That residual and the take push's pre-push hook (best-practice verify C1) go to the findings ledger. The GitLab suite keeps its at-once reads, since they passed; it gets only the named-parameter fix.
**Driver:** DL-024's lag; review/best-practice/verify-01.md C1; `issue-filing-discipline.md` branch 4 (no observed damage).
**Alternatives considered:** A bounded wait before every list read (rejected: a design change past the scope freeze, with no observed failure).
**Evidence:** `Taking._refusal`, `Taking._take`, `Filing._skipped` in src/payload/scripts/framework_update_issue.py; CI run 51536975747 forge-gitlab 39 passed.
**Supersedes:** none
**Artifacts touched:** docs/findings-ledger.md

## DL-027 — 2026-12-24T08:40:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY rework 1 takes the verifier's F-2 and F-3 with F-1: the AC-9.1 sentence check pins the instruction "once a real token is pasted, run … labels" instead of its two parts, and a new row drives `take` with a push that does not finish or cannot start; each is shown killing its mutant on the committed tree.
**Driver:** evidence/verify/verifier-report.md F-2 (mutant 3f survived), F-3 (`Taking._pushed` `except GitStepError` unrun).
**Alternatives considered:** A negation word list for F-2 (rejected: open-ended; the exact instruction both setup prompts hold is the oracle).
**Evidence:** test/test_framework_update_issue_texts.py `RUN_LABELS_ONCE_PASTED`; src/payload/test/test_framework_update_issue.py `test_take_releases_claim_after_push_that_cannot_run`; evidence/verify/mutant-rework-1-*.txt.
**Supersedes:** none
**Artifacts touched:** test/test_framework_update_issue_texts.py, src/payload/test/test_framework_update_issue.py
