# Evidence report — issue #79

Tier M, one wave (T1-T19) plus one rework of T1/T2 after the verifier (DL-009), all before the single push. Design
review: 3 iterations (8 B, 3 B, 0); tasks review: 2 iterations (1 B, 0). VERIFY panel on the implemented diff: five lanes
CLEAN, test-architect 1 B (the same gap as the verifier's AC-3.2), fixed in the rework.

| Criterion | Tests | Capture | Verdict |
|---|---|---|---|
| AC-1.1 class records refused | `test_{github,gitlab}_api_call_destructive.py` `test_a_class_record_is_refused` (literal Where IDs) | red/wave-1.txt, green/wave-1.txt | pass |
| AC-1.2 gated members, every option | `test_a_gated_member_is_refused[_by_every_option]` (AC-2.1's record asserted, because the base already refuses some options with another message) | red, green | pass |
| AC-1.3 D4's gate rows; table = class | `test_a_class_record_is_refused` (gate rows), `test_the_table_is_the_class` | red, green | pass |
| AC-1.4 marker exception | `test_the_marker_sends_…` (teardown and sweep argv), `test_the_marker_refuses_…` (incl. GitLab not under the root, rework), `test_without_the_marker_…` | red, green, green/rework-1.txt | pass |
| AC-2.1 refusal message | the AC-1 tests' record assertions; `test_a_class_call_with_a_second_fault_is_refused_as_the_class` (GitHub, rework) | red, green, green/rework-1.txt | pass |
| AC-2.2 no value logged | `test/test_{github,gitlab}_api_call_properties.py` (Hypothesis) | red, green | pass |
| AC-3.1, AC-3.2 | the AC-1.x tests | as above | pass |
| AC-4.1, AC-4.2 pattern and allow set | `test_the_destructive_pattern_matches_each_arm`, `test_the_base_registry_holds_every_decided_match`, `test_every_match_is_refused_or_allowed`, `test_the_judgement_reports_each_fault` | red, green | pass |
| AC-5.1 docstrings, usage | `test_the_call_docstring_names_…`, `test_the_usage_names_…` | red, green | pass |
| AC-5.2 project map | `test/test_github_wrapper_contract.py` `test_the_map_names_the_class_call_refuses`, `test/test_gitlab_wrapper_contract.py` `test_the_map_names_the_destructive_class`; `test/test_instruction_corpus_budget.py` | red, green, green/wave-1-neighbours.txt | pass |
| UB-1 subcommands still send | `test_{github,gitlab}_wrapper_compat.py` golden cases | green/wave-1-neighbours.txt (1443 passed) | pass |
| UB-2 out-of-class records callable | `test_{github,gitlab}_api_call.py` (D5 rows), both contracts' send tests | green | pass |
| UB-3 teardown and sweep delete | the AC-1.4 sent cases; `test/test_forge{,_gitlab}_support.py`; CI `forge`, `forge-gitlab` on the PR | green/wave-1-neighbours.txt; CI run in the closing comment | pass locally; CI pending |
| UB-4 GATED_OPERATIONS, entry guard | marker suites, family suites | green/wave-1-neighbours.txt | pass |
| UB-5 standard library | `test/test_gitlab_api_properties.py`, `test/test_github_wrapper_coverage.py` | green/wave-1-neighbours.txt | pass |

Red for the right reason: `.claude/hooks/red_for_right_reason.py` on red/wave-1.txt (74 failed, 254 passed) said OK. The
rework's cases were written after the code; their falsification is verify/rework-1-mutants.txt (GitLab `takes_project`
removed: 1 failed; GitHub `refuse_destructive` after `check_call`: 5 failed; both restored).

Verifier (verify/refutation-report.md): no bypass found (19 probes through the real entry scripts: a second `--path`,
`..`, `%2F`, `--endpoint`, `--route-prefix`, GraphQL, `labels[]`, `--input`); every other mutant killed (table entries,
members, marker always true/false, `owner` judged, numeric GitLab `id`, GitLab placement, values in the message,
`marker_set` broken, map sentences removed). REFUTED AC-3.2, AC-2.1 (test gaps), closed by the rework.

Local checks: lint and security clean after renaming two constants the secret scanners read as credentials
(`REASON_WRITES_AN_ENCRYPTED_VALUE`, `ARM_D_STATIC_SEGMENT`); types clean. CI: the run on the pushed SHA, and the trunk
run after the merge, are named in the issue's closing comment. Residuals: six findings-ledger rows dated 2026-12-07.
