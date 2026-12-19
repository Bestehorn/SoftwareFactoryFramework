# Evidence report — issue #84

Tier M (DL-001), three waves plus one proof rework (DL-009), all before the single push. Design review: 4 iterations (1 A + 7 B, 5 B, 1 B, 0; DL-005 to DL-007);
tasks review: 1 iteration (DL-008). The Hypothesis properties live in `test/` per decision X1.

Shorthand: CC `src/payload/test/test_github_api_search_contract.py`, GH `src/payload/test/test_github_api_issue_search.py`,
GL `src/payload/test/test_gitlab_api_issue_search.py`, TR `src/payload/test/test_github_api_transport.py`, PR
`test/test_github_api_issue_search_properties.py`, VI `test/test_wrapper_verb_instructions.py`, MK both
`src/payload/test/test_*_wrapper_marker.py`.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 the searches sent (GitHub `is:issue` then `is:pull-request`; GitLab issues, merge requests, notes) | GH, GL (exact URLs in order) | red/wave-2, green/wave-2 | pass |
| AC-1.2 one kind searched | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-1.3 item hits and comment hits | GH, GL; PR `github_item_hits` property; GH null `user`, no `text_matches` (rework) | red/wave-2, green, green/rework-1 | pass |
| AC-1.4 filters, re-checked locally | GH, GL; PR `Filters.admits` on both label rules; GH null `user` under `--author` (rework) | red/wave-1, red/wave-2, green, green/rework-1 | pass |
| AC-2.1 one parser on both wrappers | CC (both entry scripts' parsers compared) | red/wave-1, red/wave-2, green | pass |
| AC-2.2 one document, the state vocabulary | GH, GL, CC (equivalent fakes, one document) | red/wave-2, green/wave-2 | pass |
| AC-2.3, AC-2.4 exit 0 with a hit, exit 10 with none | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-2.5 usage refusals, exit 2, no request | CC, GH, GL; PR query and created-end properties | red, green | pass |
| AC-2.6 a failed request or an unusable answer: exit 1, nothing printed, no later request | GH, GL; GH and GL unusable-answer rows (rework) | red/wave-2, green, green/rework-1 | pass |
| AC-2.7 the exit table, kinds and filters on both forges | CC, GH, GL | red, green | pass |
| AC-3.1 page after page to the extra hit, the round merge | PR driver property; GH, GL (no page past it) | red, green | pass |
| AC-3.2 the cut: `--limit`, `result_cap` per search, `incomplete_results` | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-3.3 a cut keeps the exit code | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-4.1, AC-4.2 commit search | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-5.1, AC-5.2 every criterion through `main` on both forges, equivalent fakes | GH, GL, CC | green/wave-2 | pass |
| AC-6.1, AC-6.2 forge cases | `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py` | green/wave-3 (layout); CI `forge`, `forge-gitlab` | CI on the PR |
| AC-7.1, AC-7.2, AC-7.4 callers name the verb | VI | red/wave-1, green/wave-1 | pass |
| AC-7.3 usage docstrings | GH, GL usage tests | red/wave-2, green/wave-2 | pass |
| UB-1 existing issue verbs unchanged | fork parity, both compat suites, the `call` suites, TR's existing cases; `issues.py` carries no diff | green/wave-1, green/wave-2 | pass |
| UB-2 the search family still sends `ACCEPT_JSON` | `test_github_api_search.py`; `families/search.py` carries no diff | green/wave-2 | pass |
| UB-3 test marker | MK `REFUSED_ARGV` row `issue search xx` | red/wave-2, green/wave-2 | pass |
| UB-4 callers still check open and closed issues | VI rows | green/wave-1 | pass |
| UB-5 standard library only | `test/test_github_wrapper_coverage.py`, `test/test_gitlab_api_properties.py` | green/wave-1, green/wave-2 | pass |

Red for the right reason: red/wave-1.txt (182 failed, 150 passed) and red/wave-2.txt (103 failed, 253 passed) fail on
assertions only, no collection or import error. Wave 3 has no red capture by the tasks rule (the verb lands in wave
2). Green: wave-1 1273 passed (the three wave-2 cases written early into CC and PR deselected by name, then red in
red/wave-2), wave-2 1630, wave-3 82.

Verifier (review/adversarial-verifier/verify-01.md): 12 mutants over the three waves. Ten were killed; M2e survived,
so the verdict was `REFUTED V1 V2 V3`: no test sent an unusable forge answer (AC-2.6), a GitHub item with a null
`user` (AC-1.3, AC-1.4) or one without `text_matches` (AC-1.3). These were test gaps, with no wrong output observed.
The rework added test cases only (DL-009): 22 GitHub rows and 17 GitLab rows. evidence/verify/rework-1-mutants.txt
re-applies M2e's four parts and ten sibling guard mutants (both forges' `_text`, `_integer`, object and list guards,
and the created-time branches, contract included); all fourteen are killed, with 1 to 8 failures each. Green:
rework-1 395 passed. Outstanding until F.1: W3b (M3a, `push_branch` without its `finally` checkout) is caught only by
the forge suites' `restored == seed_sha` assertions.

Local checks: lint, format, types and security clean (`run_checks.py --group lint --group types --group security`,
5 passed). CI: the run on the pushed SHA and the trunk run after the merge are named in the issue's closing comment.
Two findings-ledger rows record the capacity ladder's Rung 2 edit, owed at promotion, and the duplicated count and
instant readers once #85's contract lands beside this one.
