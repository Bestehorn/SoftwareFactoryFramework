# Decision Log

## DL-001 — 2026-12-19T10:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as filed: two new verbs on two wrappers with one contract and a naming and exit-code choice.
**Driver:** `proportionality.md` (a feature across components with a design choice); issue #85 `## Ask`.
**Alternatives considered:** S (rejected: new interfaces on two wrappers).
**Evidence:** issue #85 body; `src/payload/scripts/github_api/commands/ci.py` `cmd_list_runs`.
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-19T10:05:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Decide the issue's three open questions per the convenience-layer report's recommendations, narrowed to
the new verbs: a `ci` noun group on both wrappers (decision 5), the report's exit-code table for the new verbs only
(decision 4), this issue as its own spec (decision 11). Existing verbs are untouched.
**Driver:** issue #85 `## Open questions`; `continuous-work.md` (reversible decisions are decided, not asked); an
unreleased verb's name and codes change freely until a release.
**Alternatives considered:** asking the operator (the /auto-work run is unattended); new options on `list-runs`
(rejected: `test/test_github_wrapper_fork_parity.py` pins the flat names' parsers to the fork).
**Evidence:** `docs/reports/forge-convenience-layer-2026-11-29.md` §3.2 (flat names pinned), §3.9, §5 principle 4,
§6 decisions 4, 5, 11.
**Artifacts touched:** prompt.md

## DL-003 — 2026-12-19T10:40:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Defer the red-run forge cases: ship the run-free forge cases now, record the red-run part on the issue
as a deferral routed to a ledger row, naming the operator-only grants it needs.
**Driver:** both suites forbid CI in their repositories by design; the GitHub test token lacks Workflows write;
gitlab.com shared runners need card verification. A grant is the operator's, and adding the case later is reversible.
**Alternatives considered:** asking the operator now (the run is unattended; nothing else waits on it); changing the
shared fixtures' no-CI invariant (breaks `test_no_workflow_has_run` / `test_no_pipeline_has_run`).
**Evidence:** `docs/forge-suite.md` token table ("Not needed: Workflows"); `test/forge/ephemeral.py` `fetch_seed`;
`test/forge_gitlab/ephemeral.py` `fetch_seed`; about.gitlab.com/pricing (card required for shared runners).
**Artifacts touched:** issue #85 comment; requirements.md `## Residuals`

## DL-004 — 2026-12-19T11:50:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the design's choices D1–D9 for review: verbs `ci runs` and `ci grep`; the forge-neutral half as
two byte-identical `_ci_contract.py` copies pinned by a test; one vocabulary with exit 5 for a value a forge lacks;
lines matched after normalisation; GitHub steps attributed by the steps' time windows, GitLab by section markers.
**Driver:** requirements.md AC-1.1–AC-7.2; a project installs only its host's package (setup prompts Part 5.3, 6.2),
so a shared module would be a new install step the ask does not cover.
**Alternatives considered:** `ci logs` / `ci search` for the search (reserved meaning / suggests a forge-side search);
one shared module outside both packages (new install step); GitHub `##[group]` markers as steps (a real log opens
several groups inside one step).
**Evidence:** design.md D1, D2, D3, D7; `.claude/specs/issue-11-gitlab-forge-tests/evidence/regress/ci-45362306563-4273cbb.txt`.
**Artifacts touched:** design.md

## DL-005 — 2026-12-19T13:30:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW_LOOP

**Decision:** Approve the design after iteration 3 (of the tier's 4): A+B == 0 on 72e0667 in all six lanes and
test-architect TEST-READY; the remaining C/D are applied in one author pass with no further round.
**Driver:** `spec-phase-review.md` readiness gate; iterations 1 → 3 went 1 A + 8 B → 1 B → 0.
**Evidence:** review/review-latest.md § Iteration 3; review/*/iteration-03.md.
**Artifacts touched:** design.md, review/review-latest.md

## DL-006 — 2026-12-19T14:10:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Move every Hypothesis property of this change out of `src/payload/test/` into two framework-only modules,
`test/test_github_api_ci_properties.py` (the contract's `split_log`, `strip_ansi`, `search_lines` properties and the
GitHub step attribution) and `test/test_gitlab_api_ci_properties.py` (the GitLab section attribution); the
`src/payload/test/` suites stay pytest-only. A restatement of where tests live: no criterion changes.
**Driver:** cross-wrapper decision X1 (#17: "Shipped suites under `src/payload/test/` stay pytest-only"), applied as a B
in #28's review (X3) — the design review missed it; task 1.1's implementer raised it.
**Alternatives considered:** keep the properties in `src/payload/test/` (contradicts X1 and #28's precedent).
**Evidence:** `.claude/specs/issue-17-github-wrapper-foundation/review/review-latest.md` X1;
`.claude/specs/issue-28-generic-operation-command/review/review-latest.md` X3; `test/test_github_api_call_properties.py`.
**Artifacts touched:** design.md § Testing Strategy, § Correctness Properties, § Acceptance Criteria Mapping; tasks.md

## DL-007 — 2026-12-19T14:03:15Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Proof rejected (cycle 1 of 3): close the verifier's five surviving mutants with test cases only, before the
push — GitHub and GitLab no-response log reads, a non-object GitHub step, a log of exactly `--max-bytes` bytes on both
forges, and the UB-6 phrase that the search never replaces the read; plus a contract case for a name outside the
vocabulary and the removal of the uncalled `LogRead.retrieved`.
**Driver:** evidence/verify/refutation-report.md `REFUTED UB-6 AC-3.4 AC-4.2 AC-4.5` (M15, G17, D5b, G10, L4; C1).
**Alternatives considered:** push first and rework after CI (two CI runs where one does).
**Evidence:** evidence/verify/refutation-report.md § Mutants, wave 1 and wave 2.
**Artifacts touched:** src/payload/test/test_github_api_ci_group.py, test_gitlab_api_ci.py, test_github_api_ci_contract.py,
test/test_wrapper_verb_instructions.py, both `_ci_contract.py` copies, src/payload/scripts/gitlab_wrapper.py

## DL-008 — 2026-12-19T14:03:15Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Keep `ci_group.py` `_workflow_is_listed` reading workflow pages only until one matches, where D5 says every
page is read; restore the GitLab entry script's "Exit codes:" lines as they were and add the `ci` codes on a line of
their own, as D9's "every existing line stays" says.
**Driver:** the verifier's deviations list: the first is output-equivalent with fewer requests and breaks no criterion;
the second changed existing lines.
**Alternatives considered:** read every workflow page (more requests for the same answer).
**Evidence:** evidence/verify/refutation-report.md § Wave 3 and deviations; `ci_group.py` `GitHubCiForge._workflow_is_listed`.
**Artifacts touched:** src/payload/scripts/gitlab_wrapper.py
