# Test architect: tasks review, iteration 01 (issue #187, tasks.md at 9ddd429)

Each of the 15 rows of design § Testing Strategy is in exactly one TEST task. Each wave's TEST tasks come before its
IMPL tasks, the files of a wave are disjoint, and each wave's capture names every module of its TEST tasks (T11 aside,
DL-016). The Coverage table matches every `Validates:` line. These claims in "Red for the right reason" hold:
- The golden exit-2 rows pass on today's code. `github_wrapper_fixtures.assert_outcome` judges exit, standard output
  and writes, and `assert_log` reads only log records, and only when a case sets `log`.
- Their fork-parity rows are red. `_set_additions_aside` and `_set_deviations_aside` assert first, and every GitHub
  fork verb that gains an option is in `PARSER_SPELLINGS`.
- The `USAGE_REFUSALS` and `REFUSED_ARGVS` additions pass. Their tests judge only exit, requests and standard output.

### B1 — T11 needs a CI run that push-once never produces and DL-016 rejected
Severity: B
Location: tasks.md § Wave 2, T11
Defect: T11 says its red "is proven in CI's `forge` and `forge-gitlab` jobs, on a commit that holds T11 and not T12 to
T17". That commit never gets a CI run. Wave 2 is one commit (`parallel-by-default.md`), and CI runs once, on T22's
pushed head, which holds T12 to T17. Only the extra test-only push that DL-016 rejected could produce that run.
Material-because: unmaintainable-by-rule `ci-owns-the-test-suite.md` ("Never push 'to see if CI passes'"). As written,
T11 can only be met by the push that rule forbids, and it contradicts DL-016.
Proposed-edit: replace "Its red is not captured locally: the forge credentials are CI's only, so the red is proven in
CI's `forge` and `forge-gitlab` jobs, on a commit that holds T11 and not T12 to T17." with "It has no red capture of its
own (DL-016): the forge credentials are CI's only and CI sees the batch once, at T22; its red rests on the wave-2 rows
that refuse its options today: T5's `create-issue --title-file` rows, T7's `issue create --title-file
--description-file` rows, and T10's `--phrase` and `query` rows."

### B2 — The contract suite's unchanged parser rows fail in the red run, against the wave-2 rule
Severity: B
Location: tasks.md § Red for the right reason; § Wave 2 capture rule; T10
Defect: `test_github_api_search_contract.py` builds every parser through one helper, `_search_parser`, which calls
`add_search_arguments(parser=parser)`. T17 makes `read_text` a required keyword, so T10 must change `_search_parser` to
pass `read_text` after the `inspect.signature(...).parameters` assertion the paragraph prescribes. On today's code that
assertion fails every row built through the helper, in both copies. Those include the unchanged
`test_kind_takes_exactly_issue_pr_and_commit` and every remaining `REFUSALS` row of `test_a_malformed_argument_exits_2`.
The paragraph says the unchanged rows pass in the red run, and the wave-2 rule admits only "a new or changed row of T5
to T10" as a failing row.
Material-because: regression. The wave-2 rule is how the red run tells a row this change broke from a row it meant to
change. As written, the rule either rejects the correct red run or must be waived, and once it is waived a broken
unchanged row passes the gate too.
Proposed-edit: after "`add_search_arguments`' `read_text` after an assertion on `inspect.signature(...).parameters`"
insert "(in `test_github_api_search_contract.py` `_search_parser`, so every row built through it, including
`test_kind_takes_exactly_issue_pr_and_commit` and the `REFUSALS` rows, is a changed row of T10 and fails in the red run
on that assertion)". In the list, replace "the unchanged and UB rows;" with "the unchanged and UB rows not built through
`_search_parser`;".

### C1 — The list leaves out T9's GitHub neither-given row, which passes in the red run
Severity: C
Location: tasks.md § Red for the right reason; T9
Defect: `test_wrapper_delivery.py` reads no standard error. Today `dequeue-pr 77` already exits 2, with argparse's "the
following arguments are required: --reason", so the row passes in the red run, as the golden exit-2 rows do. Its red
counterparts are T5's `dequeue-pr --reason` `required` and `exclusive_group` deviations, and the list does not name it.
Proposed-edit: replace "GitLab's `dequeue-pr` hand-off;" with "GitLab's `dequeue-pr` hand-off; GitHub's `dequeue-pr`
given neither option (its fork-parity `required` and `exclusive_group` rows are red);".

### C2 — The `READINGS` row `every-option` does not get its two new keys
Severity: C
Location: tasks.md T10 (design § Testing Strategy, row `test_github_api_search_contract.py`)
Defect: `READINGS` `every-option` spells out its whole expected mapping and does not use `DEFAULT_READING`. `_parsed`
returns one key per parser argument. Once the parser holds `--query-file` and `--phrase`, the green run therefore fails
this row unless T10 adds the two keys, and "`DEFAULT_READING` gain[s]" does not reach it.
Proposed-edit: in T10, after "the driver property's document gains `query`, first" insert "; the `READINGS` row
`every-option` expects `--query-file` and `--phrase` at `DEFAULT_READING`'s values".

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
| AC-2.6 | T1 | COVERED |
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
and `test/forge_gitlab/forge_issue_search.py`. T22 requires it to pass, with none skipped, in the `forge` job (`python
scripts/run_tests.py --workers 1 test/forge`) and the `forge-gitlab` job (`... test/forge_gitlab`) of
`.github/workflows/ci.yml`. No step is done by hand.

NOT-CLEAN (0 A, 2 B)
