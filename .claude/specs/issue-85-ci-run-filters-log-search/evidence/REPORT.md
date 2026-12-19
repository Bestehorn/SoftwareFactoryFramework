# Evidence report — issue #85

Tier M, three waves plus one proof rework (DL-007), all before the single push. Design review: 3 iterations (1 A + 8 B,
1 B, 0; DL-005); tasks review: 2 iterations. The Hypothesis properties live in `test/` per decision X1 (DL-006).

Shorthand: CC `src/payload/test/test_github_api_ci_contract.py`, GH `src/payload/test/test_github_api_ci_group.py`, GL
`src/payload/test/test_gitlab_api_ci.py`, GHP/GLP `test/test_{github,gitlab}_api_ci_properties.py`, VI
`test/test_wrapper_verb_instructions.py`, MK both `src/payload/test/test_*_wrapper_marker.py`.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 to AC-1.5 run listing: filters sent, pages to the limit, the cut, the row keys, no match | GH, GL (exact URLs) | red/wave-2, green/wave-2 | pass |
| AC-2.1, AC-4.1 one parser on both wrappers, the four bounds | CC (both entry scripts' parsers compared) | red/wave-1, red/wave-2, green | pass |
| AC-2.2 one document | GH, GL, CC (equivalent fakes, one oracle) | red/wave-2, green/wave-2 | pass |
| AC-2.3 vocabulary names, exit 5 | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-2.4 usage refusals, exit 2 | CC, GH, GL; CC `test_a_name_outside_the_vocabulary_is_a_usage_error` (rework) | red, green, green/rework-1 | pass |
| AC-3.1, AC-3.5 pattern, hit order | GHP (`search_lines`), GH, GL | red, green | pass |
| AC-3.2 job and step scopes, `--failed-only` | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-3.3 whole log, GitHub storage request without the token | GH | red/wave-2, green/wave-2 | pass |
| AC-3.4 hit keys, line numbers, steps | CC, GHP, GLP, GH, GL; GH `non-object-steps-beside-a-timed-step` (rework) | red, green, green/rework-1 | pass |
| AC-4.2 bounds stop and state the cut | GH, GL; GH and GL `max-bytes` met exactly (rework) | red/wave-2, green, green/rework-1 | pass |
| AC-4.3, AC-4.4, AC-4.6 exit 0, exit 10, a cut keeps the code | GH, GL | red/wave-2, green/wave-2 | pass |
| AC-4.5 an unretrievable log: listed, the search goes on, exit 1 | GH, GL; GH OSError and HTTPException with no response, GL three no-response failures (rework) | red/wave-2, green, green/rework-1 | pass |
| AC-5.1, AC-5.2 both forges tested, one oracle | GH, GL, CC | green/wave-2 | pass |
| AC-6.1 forge cases | `test/forge/forge_ci_search.py`, `test/forge_gitlab/forge_ci_search.py` | green/wave-3 (layout); CI `forge`, `forge-gitlab` | CI on the PR |
| AC-7.1, UB-6 callers name the verbs, still read every log | VI; the UB-6 rows "beside that read, never instead of it", "the search never replaces the read", "Beside those complete logs" (rework) | red/wave-1, green/wave-1, green/rework-1 | pass |
| AC-7.2 usage docstrings | GH, GL usage tests | red/wave-2, green/wave-2 | pass |
| UB-1 to UB-3 existing verbs, exit codes, `call` | fork parity, both compat suites, the `call` suites; `ci.py` and `pipeline.py` carry no diff | green/wave-2, green/rework-1 | pass |
| UB-4 test marker | MK `REFUSED_ARGV` rows | red/wave-2, green/wave-2 | pass |
| UB-5 no workflow or pipeline runs in the forge repositories | the forge suites' `test_no_workflow_has_run`, `test_no_pipeline_has_run` | CI `forge`, `forge-gitlab` | CI on the PR |
| UB-7 standard library only | `test/test_github_wrapper_coverage.py`, `test/test_gitlab_api_properties.py` | green/wave-1 | pass |

Red for the right reason: red/wave-1.txt (166 failed, 89 passed) and red/wave-2.txt (363 failed, 276 passed) fail on
assertions only, no collection or import error (verify/refutation-report.md R1, R2). Green: wave-1 549 passed, wave-2
1701, wave-3 31, rework-1 1428.

Verifier (verify/refutation-report.md): 46 mutants. 41 were killed and one, the `Z` rewrite, is equivalent on Python
3.14 and is exercised on CI's 3.10. Five survived: M15 (UB-6), G17 (AC-3.4), D5b (AC-4.2), G10 and L4 (AC-4.5), so
the verdict was `REFUTED UB-6 AC-3.4 AC-4.2 AC-4.5`. The rework added test cases only, removed the uncalled
`LogRead.retrieved`, and restored the GitLab "Exit codes:" lines as they were, the `ci` codes on a line of their own
(DL-008). verify/rework-1-mutants.txt re-applies the five survivors, the three twins of M15 at the other caller sites,
and C147 (a name outside the vocabulary returned). All nine are killed, with 1 to 3 failures each. Accepted deviation:
`_workflow_is_listed` stops at the first matching workflow page (DL-008, output-equivalent).

Local checks: lint, format, types and security clean (`run_checks.py --group lint --group types --group security`,
5 passed). CI: the run on the pushed SHA and the trunk run after the merge are named in the issue's closing comment.
Deferred, recorded on the issue at decision time (DL-003): the red-run forge case, which needs operator grants. Two
findings-ledger rows record the interim git-push route and that deferral.
