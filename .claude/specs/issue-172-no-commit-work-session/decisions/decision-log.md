# Decision Log

## DL-001 — 2026-12-31T23:58:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as the issue states: one mode switch across the work commands, three gates and the delivery contract.
**Driver:** issue #172 "Size" section; `proportionality.md` tier M (a feature across several components with a design choice).
**Alternatives considered:** Split now into tracker writes plus end state, and work products plus clean-tree checks; kept for the case the spec exceeds the M caps, as the issue says.
**Evidence:** issue #172 body, sections "Where" and "Size"
**Supersedes:** none
**Artifacts touched:** none

## DL-002 — 2026-12-31T23:58:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A session reads the mode from the install-mode record of #177 (`install_mode.read_mode`, `setup_hooks.recorded_mode`); the open question "where does a session read the mode from" is settled by the code, not asked.
**Driver:** issue #172 open question 1; #177 closed with the record in the git common directory.
**Alternatives considered:** A new setting in `config/framework.json`; rejected, the target carries no committed framework file in this mode.
**Evidence:** `src/payload/scripts/install_mode.py` `read_mode`, `MODE_NO_COMMIT`; `src/payload/scripts/setup_hooks.py` `recorded_mode`
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2026-12-31T23:58:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The pull request branch goes to the remote the clone pushes that branch to (a fork or the target, as the operator set the clone up), and the pull request is opened on the target; not asked.
**Driver:** issue #172 open question 2; #166 decision 1 puts repositories that accept no tool files in scope, whose outside contributors push to a fork; #166 decision 4 rules out a fork branch only as the CI stand-in.
**Alternatives considered:** Target only (excludes contributors without write access, against decision 1); fork only (excludes client repositories with write access).
**Evidence:** `docs/reports/no-commit-install-research-2026-12-19.md` section 8 items 1 and 4; issue #166 comments of 2026-12-28
**Supersedes:** none
**Artifacts touched:** none

## DL-004 — 2026-12-31T23:58:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Before #186 exists, the notes and questions `issue-tracking.md` puts on the issue are written to the spec directory (`qa_log.md`) and the run's state, which stay in the hidden tree; not asked.
**Driver:** issue #172 open question 3 and AC-1 (no write to the target's tracker); #186 (N12) moves them to the companion's tracker in stage 2.
**Alternatives considered:** A local file outside the spec; rejected, the spec directory is already the place `continuous-work.md` names for a question ("the issue, or the spec's qa_log.md").
**Evidence:** `clients/claude/rules/continuous-work.md` "How to ask"; issue #186 body
**Supersedes:** none
**Artifacts touched:** none

## DL-005 — 2027-01-01T00:08:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** #172 pushes the pull request branch to the clone's `origin`, the target, and opens the pull request there; a head in a fork is a residual routed to its own issue, not part of this change.
**Driver:** research/forge-and-e2e.md "Facts the design hinges on": `create-pr` never sends `head_repo`, `list-prs` cannot see a fork head, GitLab `mr create` has no `target_project_id` and a fork MR's pipeline runs in the fork; the ask names no fork (`proportionality.md`: the ask decides).
**Alternatives considered:** Fork and target heads on both forges here (new wrapper addressing on two forges, beyond the ask); a GitHub-only fork head (asymmetric forges).
**Evidence:** research/forge-and-e2e.md sections 1 to 3; issue #172 "Ask"
**Supersedes:** DL-003
**Artifacts touched:** none

## DL-006 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** AC-1 is enforced at the wrappers' entry point: a no-commit clone refuses every handler classified as a tracker write, approve, merge, enqueue or dequeue, and `call` of any record that is not a read (REST `GET`, GraphQL query) but GitLab `ai-coding#update-a-merge-request`; a test classifies every subcommand.
**Driver:** AC-1 and AC-5 ("without approving, merging or enqueueing"); `framework_update_issue.py file` runs the wrapper as a child process, which no Bash gate sees.
**Alternatives considered:** A PreToolUse gate only; a per-forge table of verb names; refusing `call` entirely.
**Evidence:** design.md C3; research/code-map.md section 3; `github_wrapper.py` `_refuse_unless_ephemeral`
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-007 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The hooks read the mode with a new `hooklib` reader over `ctx.project_dir` that starts no process, held to `install_mode._recorded_mode` by an agreement property; the filing gate blocks every create call and the claim gate allows the worktree in the mode.
**Driver:** AC-1.3, AC-2; hooks start no process; with a companion bound the framework root's clone holds no mode record.
**Alternatives considered:** Run `install_mode.py get` as a child process; import `install_mode` into the hooks.
**Evidence:** design.md C1, C4; `test/test_framework_root_agreement.py` (the precedent)
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-008 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The end state is the Now value `pull request open — target CI green`, released by `Phase: DONE` with the queue check skipped in the mode; it counts toward CAN CLOSE only in a no-commit install; `SESSION_TEMPLATE` stays.
**Driver:** AC-5; `run-identity.md` section 5 vocabulary; UB-1 and UB-6.
**Alternatives considered:** A new terminal Phase value; accepting the value in every install.
**Evidence:** design.md C4, C5; `hooklib._can_close_problems`, `gate_issue_loop.run`
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-009 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The close-out of a no-commit issue whose pull request is open keeps its worktree, local and remote branch and lock; flagged as a deviation from the ephemeral-worktree rule, which names the exception.
**Driver:** The hidden spec lives in the worktree; the lock stops re-selection; deleting the head branch closes the pull request.
**Alternatives considered:** Move the spec to the main checkout and remove the worktree; remove everything.
**Evidence:** design.md C5 and Deviations flagged; work-issue.md Steps 2 and 8
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-010 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The disclosure answer is a `disclosure` member of the mode record (`required`, `not-required`, absent = `unasked`), asked in Rule 8; `create-pr`/`mr create` are refused unless it is `not-required`, and the texts stop before the push.
**Driver:** #166 decision 5 and the #177 residual; a disclosure may sit in commit trailers, so the stop precedes the push; Rule 6 is pinned by `RULE_6_TEXT`.
**Alternatives considered:** A separate record file; stopping in the texts only; asking in Rule 6.
**Evidence:** design.md C2, C3, C6; `install_mode.record_mode`
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-011 — 2027-01-01T00:45:00Z — issue-work-orchestrator — phase:FIX

**Decision:** Each work text gets one no-commit block that replaces named steps, as #174's "Bound to a companion" does, and a GitLab forge end-to-end check mirrors the GitHub one.
**Driver:** #174 precedent; `always-test-e2e.md` (the GitLab refusal is runtime behaviour).
**Alternatives considered:** Edits in every step; a GitHub-only end-to-end check.
**Evidence:** design.md C5, Testing Strategy
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-012 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The `call` refusal exempts Rule 9's three companion-creation records by ID, besides the GitLab merge-request update.
**Driver:** review spec-review A1: a repository creation is neither a tracker write nor a landing, and Rule 9 runs after Rule 6 records the mode.
**Alternatives considered:** Refuse only records of tracker families (issues, labels, pull merge and review) — a wider classifier than the ask needs.
**Evidence:** review/spec-review/iteration-01.md#A1; `prompts/setup-claude.txt` Rule 9
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-013 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The head's CI is listed after the close-out writes and again after the waits, "no run" only from a second empty listing; GitLab lists with `mr checks <iid>` and awaits the newest pipeline per ref.
**Driver:** review best-practice B1, B2 and devops B2: a `pull_request` run and a merged results pipeline are not listed by one early `ci runs --sha`.
**Alternatives considered:** A residual for merged results pipelines (devops C4); a grace period as the steward's `dispatch_grace_minutes`.
**Evidence:** review/best-practice/iteration-01.md#B1, #B2; `gitlab_api/commands/mr.py` `checks_mr`; docs.gitlab.com merged_results_pipelines
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-014 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The session never runs `install_mode.py set`; the `unasked` refusal names the command as the operator's, the `required` refusal names the answer only, and AC-6.4 matches AC-6.5.
**Driver:** review security B1, spec-review B2, test-architect B3.
**Alternatives considered:** A gate refusing `install_mode.py set` in a session — a new mechanism, against the scope freeze; left as a residual.
**Evidence:** review/security/iteration-01.md#B1; review/spec-review/iteration-01.md#B2
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-015 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** GitLab `ai-coding#update-a-merge-request` is exempt only when `description` is the only attribute its field options give; any other attribute or a whole-body file refuses it.
**Driver:** review security B2 and best-practice C1: the record also closes, relabels, reassigns and retargets.
**Alternatives considered:** Exempt the whole record and rely on the texts.
**Evidence:** `gitlab_api/families/ai_coding.py` `ai-coding#update-a-merge-request` params; review/security/iteration-01.md#B2
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-016 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** In a no-commit install an issue whose lock exists is skipped by SELECT and by work-issue Step 2; a loop continues after the end state; the close-out keeps everything and pushes nothing, disclosure stop included.
**Driver:** review spec-review B1, B3 and devops B1: a kept lock is neither live nor reclaimable, RESOLVE is what continues a loop, and Step 8's close-out pushes.
**Alternatives considered:** Skip a lock whose owner recorded `Phase: DONE` (devops B1) — a loop run is not DONE after its first issue.
**Evidence:** review/spec-review/iteration-01.md#B1, #B3; review/devops/iteration-01.md#B1; `run-identity.md` §1
**Supersedes:** DL-009 (its driver "the lock stops re-selection")
**Artifacts touched:** `requirements.md`, `design.md`

## DL-017 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** `issue-tracking.md` and `issue-filing-discipline.md` each gain one clause stating the no-commit behaviour AC-1.3, AC-1.4 and AC-3.2 already require; no new behaviour.
**Driver:** review standards B2, B3: always-loaded rules would contradict the work texts in every no-commit session.
**Alternatives considered:** Flag the deviations in design.md only.
**Evidence:** review/standards/iteration-01.md#B2, #B3; the AC-5.5 precedent for `keep-git-clean.md`
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

## DL-018 — 2027-01-01T01:05:00Z — issue-work-orchestrator — phase:FIX

**Decision:** Residuals route to #196 (Kiro, with `setup-kiro.txt` §8.29), #191 (shared claims), #186 (companion tracker), and one findings-ledger row each for the rest; DL-005's fork-head issue becomes a ledger row.
**Driver:** review standards C4; `issue-filing-discipline.md` (only an observed defect is filed; a missing capability is not one).
**Alternatives considered:** One spawned-residual issue per line.
**Evidence:** review/standards/iteration-01.md#C4
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-019 — 2027-01-01T01:18:00Z — issue-work-orchestrator — phase:FIX

**Decision:** In a no-commit install a sibling branch's open pull request does not hold the push (work-issue Step 7's sibling reaction), since the session lands nothing.
**Driver:** review spec-review C3: Step 7's sibling reaction branches on `delivery.merge`, which a no-commit session does not read (AC-5.4).
**Alternatives considered:** Hold the push until the sibling's pull request is merged by the maintainers — an unbounded wait on a third party.
**Evidence:** review/spec-review/iteration-01.md#C3; `clients/claude/commands/work-issue.md` Step 7
**Supersedes:** none
**Artifacts touched:** `design.md`

## DL-020 — 2027-01-01T01:40:00Z — issue-work-orchestrator — phase:FIX

**Decision:** On GitLab a listing taken after a fix push leaves out every pipeline a listing before that push held; no filter on the head's SHA.
**Driver:** review best-practice iteration-02 B3: `mr checks` lists the old head's red pipeline until the new one is created.
**Alternatives considered:** Keep only pipelines whose `sha` is the head — drops every merged results pipeline (devops iteration-02).
**Evidence:** review/best-practice/iteration-02.md#B3; review/devops/iteration-02.md "Cross-lane"; `gitlab_api/commands/mr.py` `checks_mr`
**Supersedes:** none
**Artifacts touched:** `requirements.md`, `design.md`

Correction, appended: DL-020 was recorded at 2027-01-01T01:32Z (`date -u` at its commit), not at the time its header
gives.

## DL-021 — 2027-01-01T02:20:00Z — issue-work-orchestrator — phase:FIX

**Decision:** The tasks are approved after one review iteration: its only B, raised identically by both lanes, is fixed with their proposed edit as written.
**Driver:** review/spec-review/tasks-iteration-01.md#B1 = review/test-architect/tasks-iteration-01.md#B1; every test file the edited commands name exists in the worktree.
**Alternatives considered:** A second tasks iteration (the cap allows two) to re-read a mechanical edit.
**Evidence:** review/review-latest.md (tasks iteration 01); `tasks.md` T2.1, T2.3, Wave 2 command
**Supersedes:** none
**Artifacts touched:** `tasks.md`

Correction, appended: DL-021 was recorded at 2027-01-01T02:26Z (`date -u`), not at the time its header gives.

## DL-022 — 2027-01-01T03:13:58Z — issue-work-orchestrator — phase:FIX

**Decision:** The work-issue block's Step 3 bullet writes the unbound spec path `<worktree>/.claude/specs/<slug>` that AC-3.1 names, restating C5's "the spec directory as Step 3 decides it" in the criterion's own words.
**Driver:** T3.1 report: the AC-3.1 row on the work-issue block asserts the path, because design § Correctness Properties says that block holds every token of each criterion; C5's bullet does not spell it.
**Alternatives considered:** Edit design C5 after approval (scope frozen; the criterion already names the path); drop the row (it is the AC-3.1 oracle).
**Evidence:** `requirements.md` AC-3.1; `design.md` § Correctness Properties (AC-3.1 to AC-3.3 row); `test/test_no_commit_work_texts.py` AC-3.1 rows
**Supersedes:** none
**Artifacts touched:** `clients/claude/commands/work-issue.md` (T3.3)

## DL-023 — 2027-01-01T03:30:13Z — issue-work-orchestrator — phase:FIX

**Decision:** Both wrappers import `install_mode` with a plain import statement at the point of use, and both wrappers' import scans allow it by name beside the settings accessor.
**Driver:** T2.4 report: `test/test_gitlab_api_properties.py::test_standard_library_only` failed on `gitlab_wrapper.py: install_mode`; T2.2's `importlib.import_module` passed the GitHub scan only because the scan cannot see a dynamic import.
**Alternatives considered:** Load the script by file path (evades the scan); keep the dynamic import on GitHub (the two scans would judge the same import differently).
**Evidence:** design C3 step 2; `src/payload/scripts/install_mode.py` imports (standard library, `framework_settings`, `framework_update_check`, `suite_semaphore`); `test/test_github_wrapper_coverage.py` `INSTALL_MODE_SCRIPT`
**Supersedes:** none
**Artifacts touched:** `src/payload/scripts/github_wrapper.py`, `test/test_github_wrapper_coverage.py`, `test/test_gitlab_api_properties.py`

## DL-024 — 2027-01-01T03:49:11Z — issue-work-orchestrator — phase:FIX

**Decision:** The orchestrator's D3 reads the delivery settings outside a no-commit install only, and its no-commit section says neither delivery setting is read, restating AC-5.4 in that work text.
**Driver:** T3.4 report: AC-5.4 binds every work text, but D3 read `delivery.merge` and `delivery.verification` unconditionally; C5's orchestrator bullets name only "PR step 5 is not run".
**Alternatives considered:** Leave D3 as is (the orchestrator would contradict AC-5.4 in a no-commit install).
**Evidence:** `requirements.md` AC-5.4; `clients/claude/agents/issue-work-orchestrator.md` D3 and "# The no-commit install"
**Supersedes:** none
**Artifacts touched:** `clients/claude/agents/issue-work-orchestrator.md`

## DL-025 — 2027-01-01T03:52:27Z — issue-work-orchestrator — phase:FIX

**Decision:** `test/e2e_installer/e2e_companion.py` step 5 asserts the claim gate's no-commit `ALLOW` line under the companion (none under the target) instead of a wrapper run's `NO_VERDICT`, because its target is no-commit.
**Driver:** F.1 report: `test_a_gate_started_from_the_target_logs_under_the_companion` failed after C4's claim-gate branch; AC-2.1 of #172 removes the wrapper run it observed, and the module is not in design § Testing Strategy.
**Alternatives considered:** Record the step-5 target as committed (would change #174's stage 1 for every step); keep the assertion (it encodes behaviour this spec removes).
**Evidence:** `requirements.md` AC-2.1; `src/hooks/gate_claim.py` `run`; `test/e2e_installer/e2e_companion.py` `is_claim_no_commit_allow`; evidence/green/installer-e2e.txt
**Supersedes:** none
**Artifacts touched:** `test/e2e_installer/e2e_companion.py`

## DL-026 — 2027-01-01T04:32:23Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Verification 01's V-1, V-2 and V-3 are accepted and closed with tests only (the implementation is unchanged): the wrappers' missing and failing `install_mode` import, `call` with an undeclared ID, and `record_mode` with a disclosure that is no answer; then a delta verification.
**Driver:** review/adversarial-verifier/verify-01.md V-1, V-2, V-3 (surviving mutants on lines this change added).
**Alternatives considered:** Remove the uncovered branches (V-1's fail-closed import is design C3 step 2; V-3's raise guards the library call the CLI cannot reach).
**Evidence:** review/adversarial-verifier/verify-01.md § Step 5; CI run 53086219443 success on 4f65bba
**Supersedes:** none
**Artifacts touched:** `src/payload/test/test_github_wrapper_no_commit.py`, `src/payload/test/test_gitlab_wrapper_no_commit.py`, `src/payload/test/test_install_mode.py`
