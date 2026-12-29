# Test architect: tasks review, iteration 02 (delta 9ddd429..d7ed5cd, issue #187)

## Fix sites

- B1 is resolved. T11 now reads "No red capture and no test-only push (DL-016)". It names the wave-2 rows that are red
  on its options today: T5's `create-issue --title-file`, T7's `issue create --title-file --description-file`, and
  T10's `--phrase` and `query`. No task now needs a CI run that push-once does not produce. The green capture
  declares T11 by its `# tasks:` line, which `hooklib.capture_for_task` accepts. That follows issue #84's precedent:
  `issue-84-backlog-search-verb/evidence/green/wave-3.txt` has `# tasks: 3.1, 3.2, 3.3, 3.4` on the same two layout
  modules, with no red capture and `82 passed`.
- The layout claim holds. `test_forge_suite_layout.py` `test_the_forge_path_collects_every_forge_test` and
  `test_forge_gitlab_layout.py` `test_the_gitlab_forge_path_collects_every_gitlab_forge_test` run
  `pytest --collect-only` (`collect_only`) under each suite's own `pytest.ini`. Collection runs no fixture. Each
  `conftest.py` only loads its `ephemeral.py` by path at import, and `ephemeral.py` reads a credential only inside
  functions (`find_test_credential`, `read_test_token`) that the session fixture calls. So T11's new module-level
  `test_` function is imported and must appear in the collected set (`collected == expected`). An import error or a
  missing name fails the row. `test_nothing_keeps_a_forge_test_from_running` and the two `..._reach_only_the_ephemeral_*`
  rows apply `ast` bounds to the same modules. Each fails if T11 skips, imports `subprocess` or targets another
  repository. The capture therefore checks T11's code, and does not just declare it.
- B2 is resolved. "Red for the right reason" now places the `inspect.signature(...).parameters` assertion in
  `_search_parser`. Every row it builds is a changed row of T10, and the pass-list says "not built through
  `_search_parser`". `_search_parser` is the only test caller of `add_search_arguments`. The other parser row,
  `test_both_entry_scripts_build_one_issue_search_parser`, builds through the production modules. It expects
  `SEARCH_OPTIONS`, which T10 changes, so it is a changed row, red in the red run and admitted by the wave-2 rule.
- C1 is applied. GitHub's `dequeue-pr` given neither option is now in the pass-list. Its red counterparts match the
  design's fork-parity row (`exclusive_group`, and `required` `False` for `dequeue-pr --reason`).
- C2 is applied. T10 now says `every-option` expects `--query-file` and `--phrase` at `DEFAULT_READING`'s values.

## Changed text outside the fix sites

- T1, T5, T7, T9 and T18 were cut to "its § Testing Strategy row". Each cut detail is still in that design row:
  - T1: the `read_text_file` examples and `read_reason_file` on the same examples. T4's "T1's `read_reason_file` rows"
    still resolves.
  - T5: the `c_only` exit-0, both-given and missing-file rows, and "Every existing row unchanged".
  - T7: "as `test_a_bad_claimer_value_is_a_usage_error` checks" and "the inline rows unchanged".
  - T9: the `WRAPPERS` parametrization.
  - T18: "the same spelling on" rows unchanged.

  T1 keeps the one example the design row lacks, AC-2.6's relative path. No oracle was lost.
- Wave 3 after the split, T18 TEST then T19 to T23 DOC:
  - Each DOC task depends on "T18 (red captured)".
  - The file sets are disjoint: T19 owns the prompts, the ladder and the map. T20 owns the Claude agents, T21 the
    Claude commands, T22 the Kiro agents and T23 the Kiro prompts.
  - T19 to T23 moved from "Serves:" to "Validates:". Every criterion they name is also in T18's `Validates:`.
- The renumbering to T24 is complete. The header, T11, T24's `Depends: T1 to T23` and the Coverage table's rows for
  AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3 and UB-3 name T24, and AC-5.2 names T18 to T23. Every `Validates:`
  line matches the table. T24's ledger rows touch no test oracle.

### C3 — Wave 3's green capture runs none of the tests that read the map T19 now edits
Severity: C
Location: tasks.md § Wave 3 ("Green adds"), T19
Defect: T19 now edits `docs/forLLMConsumption.md`: the `issue search` line, the `text_file.py` line and the cut
that keeps the map under its cap. The `issue search` line sits in the `src/payload/scripts/github_api/` bullet.
`test/test_github_wrapper_contract.py` `test_the_map_names_the_class_call_refuses` reads that bullet, and
`test/test_github_graphql_contract.py` `test_the_map_names_the_graphql_call` and the two layout modules'
`test_the_map_names_*` rows read the whole map. Wave 3's green capture runs only `test_llm_map_within_cap`, through
`test/test_instruction_corpus_budget.py`. A cut that drops `DESTRUCTIVE_OPERATIONS`, `workflow run`, `secret` or
`call graphql/` would show first in T24's CI run, the one push.
Proposed-edit: in § Wave 3, after "`test/test_framework_install_layout.py`" insert ", and the map's readers T19's map
edit reaches: `test/test_github_wrapper_contract.py`, `test/test_github_graphql_contract.py`,
`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`".

No A or B. B1, B2, C1 and C2 are closed, and the delta adds no criterion and no task without a test.

## Coverage

| Criterion | Test task(s) | Status |
|---|---|---|
| AC-1.1 | T10 (adapter `--phrase`, phrase property), T11 | COVERED |
| AC-1.2 | T10 (phrase property, `search_text`) | COVERED |
| AC-1.3 | T10 (`search_text`, `from_args`, adapters) | COVERED |
| AC-1.4 | T10 (refusal property, exit-2 examples) | COVERED |
| AC-1.5 | T10 (adapter argv), T11 (step 4), T18 (text row) | COVERED |
| AC-2.1 | T2, T5, T6, T7, T8, T9, T10, T11 | COVERED |
| AC-2.2 | T1 (examples, read-back property), T11 | COVERED |
| AC-2.3 | T8 | COVERED |
| AC-2.4 | T1, T2, T5, T6, T7, T10 | COVERED |
| AC-2.5 | T1, T5 (fork parity), T6, T7, T9, T10 | COVERED |
| AC-2.6 | T1 (relative path among the examples) | COVERED |
| AC-3.1 | T1, T2, T5, T7 | COVERED |
| AC-3.2 | T1, T7 | COVERED |
| AC-3.3 | T8 | COVERED |
| AC-3.4 | T1, T8 | COVERED |
| AC-4.1 | T10 (contract, adapters, driver property), T11 | COVERED |
| AC-4.2 | T10 (equivalent-fakes test) | COVERED |
| AC-4.3 | T10 (exit 0, exit 10), T11 (no-hit, GitLab pair) | COVERED |
| AC-5.1 | T18 (present rows) | COVERED |
| AC-5.2 | T18 (absent rows, Kiro `prompt` from JSON; `GITLAB_COMMENT`) | COVERED |
| AC-5.3 | T18 (install rows); `test_layout_matches_setup_prompts` at wave-3 green | COVERED |
| UB-1 | T2 (default reason), T5, T7, T8 | COVERED |
| UB-2 | T5 (golden `body-file` rows unchanged) | COVERED |
| UB-3 | T10, T11 | COVERED |

End-to-end check: T11 writes `test_quote_bearing_text_and_a_phrase_cross_no_argv` in `test/forge/forge_issue_search.py`
and `test/forge_gitlab/forge_issue_search.py`. The wave-2 green capture collects it with no credential, and T24
requires it passed and none skipped in the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml`. No step is
done by hand.

24 COVERED, 0 GAP (TEST-READY).

CLEAN
