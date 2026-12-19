# Decision Log

## DL-001 — 2026-12-19T14:24:21Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as filed: one new search verb on two wrappers with one contract, and design choices on its name,
JSON shape and comment hits.
**Driver:** `proportionality.md` (a feature across components with a design choice); issue #84 `## Ask`.
**Alternatives considered:** S (rejected: a new interface on two wrappers).
**Evidence:** issue #84 body; `src/payload/scripts/github_api/commands/issues.py` `cmd_list_issues`.
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-19T14:24:21Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Decide the issue's first open question per the convenience-layer report's recommendations, narrowed to the
new verb: `<noun> <verb>` names on both wrappers (decision 5), the report's exit-code table for the new verb only
(decision 4), this issue as its own spec (decision 11); the other two open questions are research for REQUIREMENTS.
**Driver:** issue #84 `## Open questions`; `continuous-work.md` (reversible decisions are decided, not asked); issue #85
DL-002 decided the same three for the CI verbs.
**Alternatives considered:** asking the operator (the /auto-work run is unattended); a `--search` option on
`list-issues` (rejected: `test/test_github_wrapper_fork_parity.py` pins the flat names' parsers to the fork).
**Evidence:** `docs/reports/forge-convenience-layer-2026-11-29.md` §3.2, §5 principles 2 and 4, §6 decisions 4, 5, 11.
**Artifacts touched:** prompt.md

## DL-003 — 2026-12-19T15:05:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** Accept requirements.md: one hit per matching item and per matching comment; "where it matched" is title
or body, comment, or commit message; the filters apply to a hit's item (GitHub qualifiers, GitLab the item's record);
only kinds and filters both forges express, so no exit 5; a query under two characters is exit 2; exit 10 is no hit.
**Driver:** issue #84 AC-1 to AC-5 ("where both forges support them"); the research on both forges' search APIs.
**Alternatives considered:** one hit per item listing its comments (rejected: a comment-only hit would hide inside an
item hit); GitLab filters as server-side parameters (rejected: Premium and Ultimate only, no date parameter).
**Evidence:** requirements.md AC-1.3, AC-1.4, AC-2.2, AC-2.5, AC-2.7; `docs/api-reference/gitlab/rest/analytics.md`
"Search a project"; docs.github.com/en/rest/search/search.
**Artifacts touched:** requirements.md

## DL-004 — 2026-12-19T15:21:22Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Take design.md to review as drafted: one verb `issue search` with `--kind issue|pr|commit` on both
wrappers, two identical `_search_contract.py` copies plus one `_issue_search.py` adapter per forge, and GitHub's
whole search page read through a new `Transport.page_responses` so the pinned search records keep `ACCEPT_JSON`.
**Driver:** report §5 principle 2 (`<noun> <verb>`); UB-2 (the records and `call` unchanged); AC-2.7 (the cut needs
`total_count` and `incomplete_results`, which `Transport.pages` drops).
**Alternatives considered:** a `search` noun group or separate `commit search` verb (D1); per-record accept override
(rejected: `registry.lookup` refuses a duplicate id and every search record is pinned).
**Evidence:** design.md D1, D2, D4; `src/payload/scripts/github_api/commands/claim.py` `register`;
`src/payload/scripts/github_api/families/search.py`.
**Artifacts touched:** design.md

## DL-005 — 2026-12-19T15:38:12Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept all of iteration 1's A1 and B1–B6 as proposed (none rejected): GitHub sends `is:issue` and `is:pr`
as two searches; AC-7.1 drops the `docs/ci-capacity-ladder.md` site; AC-1.3 and AC-1.4's GitLab reason are restated.
**Driver:** review/review-latest.md iteration 1 (devops A1, spec B1, best-practice B1, security B1); scope freeze
allows restating or removing a criterion's text, which these three edits do.
**Alternatives considered:** keeping one GitHub search with no `is:` (rejected: 422 for the forge suite's fine-grained
token); keeping the ladder doc edit (rejected: read here on the installed wrapper before promotion).
**Evidence:** review/devops-iac-reviewer/iteration-01.md#A1; review/spec-review-agent/iteration-01.md#B1;
docs.github.com/en/rest/search/search "Search issues and pull requests" Note.
**Artifacts touched:** requirements.md, design.md, review/review-latest.md

## DL-006 — 2026-12-19T16:01:06Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Send `is:pull-request` (not `is:pr`) for the PR search, and compare labels casefolded on GitHub but
exactly on GitLab; accept iteration 2's five B as proposed.
**Driver:** AC-1.1/AC-1.2 (the 422 for fine-grained tokens); AC-1.4 on GitLab (case-distinct label titles).
**Alternatives considered:** `is:pr` (devops cited Homebrew/brew#14584; rejected: the documented Note and GitHub's
error text name `is:pull-request`); one casefolded label rule on both forges (rejected: GitLab keeps "Bug" and "bug").
**Evidence:** review/best-practice-reviewer/iteration-02.md#B1; review/spec-review-agent/iteration-02.md#B1;
`src/payload/scripts/gitlab_api/commands/issue.py` label check.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md, review/review-latest.md

## DL-007 — 2026-12-19T16:19:36Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Approve the design at iteration 4 (all six lanes CLEAN, TEST-READY 29/0), its two remaining C applied in
one author pass with no further round; proceed to tasks.md.
**Driver:** the readiness gate (A+B == 0, test-architect TEST-READY) met at the tier-M cap of four iterations.
**Alternatives considered:** a fifth round for the two C (rejected: C never gates, and M allows four iterations).
**Evidence:** review/review-latest.md "Iteration 4"; review/test-architect/iteration-04.md coverage table.
**Artifacts touched:** design.md, review/review-latest.md

## DL-008 — 2026-12-19T16:49:46Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve tasks.md at tasks iteration 1 (both lanes CLEAN, TEST-READY 29/0); the conductor applies the
lanes' wording-only C/D itself instead of a second round, and implementation starts with wave 1.
**Driver:** the tasks readiness gate (A+B == 0, TEST-READY) met at iteration 1 of 2.
**Alternatives considered:** sending the C/D back to spec-author (rejected: wording only, no task or file changes).
**Evidence:** review/test-architect/tasks-01.md; review/spec-review-agent/tasks-01.md.
**Artifacts touched:** tasks.md, review/review-latest.md

## DL-009 — 2026-12-19T18:26:32Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Answer the verifier's REFUTED V1 V2 V3 with test cases only (GH, GL), proven by re-applying M2e and the
sibling guard mutants; keep W3b (`push_branch`'s `finally`) outstanding until F.1's forge jobs run.
**Driver:** review/adversarial-verifier/verify-01.md V1 (AC-2.6), V2 (AC-1.3, AC-1.4), V3 (AC-1.3), W3b.
**Alternatives considered:** changing the adapters (rejected: the verifier observed correct behaviour with no test,
no wrong output); a local forge run for W3b (not possible: no local forge credentials in this session).
**Evidence:** evidence/verify/mutant-wave-2.txt (M2e, 356 passed); evidence/verify/green-confirm.txt (coverage).
**Artifacts touched:** src/payload/test/test_github_api_issue_search.py, src/payload/test/test_gitlab_api_issue_search.py

## DL-010 — 2026-12-19T19:05:00Z — issue-work-orchestrator — phase:PR

**Decision:** Integrate #85's merge (ee4517a) by merging origin/main into the pushed branch (1e8a78b), keeping both
sides of all six conflicts, #85's additions first; no rebase, so the PR branch needs no force-push.
**Driver:** `git merge-tree` showed six content conflicts after PR #86 merged; both sides only add verbs and rows.
**Alternatives considered:** rebase and force-push (rejected: rewrites a pushed, reviewed branch when a merge suffices).
**Evidence:** code-merge-reviewer report: 1953 passed over the 24 affected test files, mypy and ruff clean.
**Artifacts touched:** prompts/setup-claude.txt, prompts/setup-kiro.txt, src/payload/scripts/gitlab_wrapper.py, both
marker modules, test/test_wrapper_verb_instructions.py
