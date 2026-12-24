# Decision Log

## DL-001 — 2026-12-24T16:07:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: the planning and retry semantics of one component (the merge steward), one new setting, and the component's first forge test, with a design choice in the exempt set.
**Driver:** Issue #100 Tier line; proportionality.md tier table.
**Alternatives considered:** S (rejected: a new retry state and a design choice, not a bounded local fix); L (rejected: one component).
**Evidence:** Issue #100 body, Tier line and Ask.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, prompt.md, qa_log.md, prompts.md

## DL-002 — 2026-12-24T16:07:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Ask the operator about the test token at once (Q-001) and build everything else meanwhile. The forge test of AC-5 lands only once the token carries Workflows write and Actions write. Until then it is deferred on the issue, and nothing is pushed in order to see a 403.
**Driver:** Issue #100 AC-5 ("which the operator adds"); `docs/forge-suite.md` token table (Actions read, Workflows not needed); continuous-work.md Exception 2 (credentials are the operator's).
**Alternatives considered:** Push the forge test and read CI's answer (a deliberate red run, forbidden by ci-owns-the-test-suite.md); wait for the answer before any work (idles the run).
**Evidence:** Issue #100 claim comment of 2026-12-24 (the question); `docs/forge-suite.md` "Repository permissions".
**Supersedes:** none
**Artifacts touched:** qa_log.md

## DL-003 — 2026-12-24T16:45:00Z — spec-author — phase:DESIGN

**Decision:** The exempt set is the string list `delivery.steward.overlap_exempt_paths`, the last row of `_STEWARD_ROWS`. Each `/`-separated part is matched alone with `fnmatch.fnmatchcase`, and `_refuse_steward_shapes` refuses an empty part, a `\` or `**` (exit 2).
**Driver:** Issue #100 Ask ("the exempt set is a setting"); `docs/archive/*.md` must not match deeper paths.
**Alternatives considered:** `PurePath.match` (a relative pattern matches from the right, so `*.md` would match any depth); whole-path `fnmatch` (`*` crosses `/`).
**Evidence:** design.md D1; Python 3.9 `fnmatch` and `pathlib` documentation; `_refuse_steward_shapes` precedent (`train_prefix`, `reference_keywords`).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-004 — 2026-12-24T16:45:00Z — spec-author — phase:DESIGN

**Decision:** The default is the three `merge=union` paths and leaves out `docs/forLLMConsumption.md`.
**Driver:** Issue #100 Ask (decide the docs map, record it here). `.gitattributes` gives the map no union driver, so two batched PRs that edit the same lines of the map conflict in `Steward.build`. `reject` then sends the later PR back for rework, where today it waits one round.
**Alternatives considered:** Include the map (more batching, but a same-line edit becomes a needs-rework return).
**Evidence:** `.gitattributes`; design.md D2; `Steward.build` merge-conflict path and `Steward.reject`.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-005 — 2026-12-24T16:45:00Z — spec-author — phase:DESIGN

**Decision:** A PR's retry state stays `retried_label`. A solo train is marked by a `Steward-Solo: #<n>` trailer and `Train.solo`, a passed solo retry by the comment mark `SOLO_PASSED_MARK`. `retry_culprit_once` and `retried_label` keep their key, type and default (no breaking change).
**Driver:** The steward is stateless between ticks (labels, trailers and comment marks carry state); design-principles.md rule 3.
**Alternatives considered:** A new label (a label-set change, UB-6); a state file (the steward keeps none).
**Evidence:** design.md D4, D8; `merge_steward.py` `TRAILER_RE`, `CULPRIT_MARK`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-24T16:45:00Z — spec-author — phase:DESIGN

**Decision:** Each round builds one solo train, for the earliest-queued eligible retried PR, beside the batch. The solo train is judged only after the batch, against the trunk fetched again. A green solo train lands only if the trunk has not moved; otherwise its PR goes back to the queue as ordinary (`_end_retry`).
**Driver:** Issue #100 AC-2 ("beside the next batch, never at its head"); landing the solo train first would make the batch abandon its base (`Steward.finish`); #102 owns stacking.
**Alternatives considered:** Judging the solo train first (it costs the batch its round); several solo trains a round (that is #102's stacking).
**Evidence:** design.md D5, D6; `Steward.finish`, `Steward.plan`, `Steward.tick`.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-007 — 2026-12-24T16:45:00Z — spec-author — phase:DESIGN

**Decision:** The forge test runs `Steward.tick` in-process against its own second ephemeral repository, using a `workflow_dispatch`-only workflow with `contents: read` and `require_pr_ci` false. It is part 2, which lands only with Q-001's answer (DL-002).
**Driver:** `test_no_workflow_has_run` needs the session repository free of workflows; `test/test_forge_suite_layout.py` `module_problems` forbids subprocess in forge modules; fine-grained tokens have no Checks API.
**Alternatives considered:** The shared session repository (breaks UB-11); a subprocess run of `merge_steward.py` (`ROOT` would aim at the framework checkout).
**Evidence:** design.md D12, D13; `docs/forge-suite.md`. An unverified assumption: the test organization runs GitHub-hosted jobs for private repositories (part 2 only).
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-24T17:15:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The steward's new report lines go through the module's existing `Report.say`, not `logging`. Converting the module is outside the ask, and its module-wide `print` reporting is a findings-ledger row.
**Driver:** review/standards/iteration-01.md STD-B2. `coding-standards.md` rule 3 ("Logging, not print") applies, but `Report.say` is the module's only reporting path: it carries the dry-run prefix and `Report.lines`, which the suite asserts.
**Alternatives considered:** `logging` for the new lines only (two reporting paths in one module, and the suite's `Report.lines` assertions miss them); converting the whole module (out of scope, `proportionality.md`).
**Evidence:** `merge_steward.py` `Report.say` (no `import logging` in the module); `test_merge_steward.py` assertions on `Report.lines`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md, docs/findings-ledger.md (row "merge_steward reporting")

## DL-009 — 2026-12-24T17:15:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Parts 1 and 2 merge together. Part 1 merges alone only if the operator answers Q-001 with "leave the token as it is"; AC-5 then stays open on the issue. Part 1's PR may be opened for its CI verdict, but it is not merged before that answer. Part 2 waits on a pushed branch with no PR, so no run probes the token.
**Driver:** review/standards/iteration-01.md STD-B1 (`always-test-e2e.md`: a runtime change ships with its end-to-end check); `.github/workflows/ci.yml` runs on `pull_request` and pushes to main only.
**Alternatives considered:** Merge part 1 at once (it ships steward behaviour that no end-to-end run has checked); open part 2's PR now (a run that predictably fails on the token, which `ci-owns-the-test-suite.md` forbids).
**Evidence:** `.github/workflows/ci.yml` `on:`; qa_log.md Q-001.
**Supersedes:** DL-002 (only its delivery sentence)
**Artifacts touched:** design.md D13, decisions/decision-log.md

## DL-010 — 2026-12-24T17:13:51Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Approve requirements.md and design.md after design iteration 03: every lane READY, 0 A and 0 B open.
**Driver:** review/test-architect/iteration-03.md (READY, TA-B9..B11 resolved); iteration 02 READY for spec-review, standards, devops; iteration 01 READY for best-practice, security.
**Alternatives considered:** a fourth iteration for TA-C6 alone (a restatement, applied without review).
**Evidence:** review/review-latest.md#design-iteration-03; review/test-architect/iteration-03.md#TA-C6
**Artifacts touched:** design.md, review/review-latest.md, decisions/decision-log.md

## DL-011 — 2026-12-24T17:40:17Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve tasks.md after tasks iteration 02; the three settings rows that read every key assert schema membership first, so wave 1 is red on an assertion (SR-T-B1 over TA-TC2).
**Driver:** review/spec-review/tasks-iteration-02.md (READY); review/test-architect/tasks-iteration-01.md (READY); the TEST-task rule that red is an assertion, not an exception.
**Alternatives considered:** TA-TC2, accept the accessor's unknown-key SettingsError as the red reason.
**Evidence:** review/spec-review/tasks-iteration-01.md#SR-T-B1; review/test-architect/tasks-iteration-01.md#TA-TC2
**Artifacts touched:** tasks.md, review/review-latest.md, decisions/decision-log.md

## DL-012 — 2026-12-24T20:32:16Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Leave the queue-list lag (a listed PR whose fresh read is closed or has lost the queue label is still planned) out of this change, recorded as a findings-ledger row.
**Driver:** T-3.1 implementer report; review/devops/verify-01.md#OPS-V1-C1; scope freeze (proportionality.md); not observed, so not filable (issue-filing-discipline.md branch 4).
**Alternatives considered:** a guard in queued_prs or _choose now (a new mechanism after the scope freeze); fix it here if the forge job ever shows a rebuilt train naming a landed or dropped PR (fix-first branch 1).
**Evidence:** src/payload/scripts/merge_steward.py GitHubAPI.queued_prs, Steward.eligibility; #93 DL-024 (label-list lag after an add, CI run 51536975747)
**Artifacts touched:** docs/findings-ledger.md, decisions/decision-log.md
