# Tasks — issue #187: free text holding quotes reaches both forge wrappers intact from any shell

Tier: M. Inputs: `requirements.md`, `design.md` (approved, `review/review-latest.md`). A TEST task writes the rows
design § Testing Strategy gives its files, with the oracles § Correctness Properties gives their criteria; option
strings, messages and expected documents are each test's own literals. E2E:
`test_quote_bearing_text_and_a_phrase_cross_no_argv` in both forge modules, written in T11, run by CI's `forge` and
`forge-gitlab` jobs (T24).

Red for the right reason: a red row fails inside its test body on an assertion, never on collection or import. Both
`text_file.py` copies are loaded by path inside each test body after an `assert path.is_file()`, as
`test_github_api_comment_marker.py` `_load_by_path` loads a copy; a name this change adds to an existing module
(`read_reason_file`, `searchable_phrase`, `search_text`) is read after an `assert hasattr(...)` naming it, and
`add_search_arguments`' `read_text` after an assertion on `inspect.signature(...).parameters` in
`test_github_api_search_contract.py` `_search_parser`, so every row it builds,
`test_kind_takes_exactly_issue_pr_and_commit` and the `REFUSALS` rows included, is a changed row of T10, red on that
assertion; a text row asserts its file exists before reading it. A refusal row whose harness reads standard error
asserts argparse's own words (`not allowed with`, `one of the arguments`, `argument <file option>:` and the path), so
today's `unrecognized arguments` or `the following arguments are required`, also exit 2, leaves it red. Rows that hold
on today's code pass in the red run, which is valid with them passing: the unchanged and UB rows not built through
`_search_parser`; the golden `CASES` exit-2 rows, whose harness compares standard output, the exit code and the writes
only (their option's fork-parity row is red); the `USAGE_REFUSALS` and `REFUSED_ARGVS` additions (the contract's
`from_args` rows are red); GitLab's `dequeue-pr` hand-off; GitHub's `dequeue-pr` given neither option (its fork-parity
`required` and `exclusive_group` rows are red); `parse_args` of `dequeue 77`.

## Wave 1 — the readers (§ D1, the steward half of § D5)

Capture, red then green; the red run is valid when every failing row is a new row of T1 or T2:

```
python scripts/run_tests.py src/payload/test/test_github_api_text_file.py \
  test/test_github_api_text_file_properties.py src/payload/test/test_merge_steward.py
```

- [x] T1 TEST: `test_github_api_text_file.py` (new), its § Testing Strategy row, a path relative to the working
  directory among `read_text_file`'s examples (AC-2.6); `test_github_api_text_file_properties.py` (new): § Correctness
  Properties AC-2.2 over the three readers. — Files: `src/payload/test/test_github_api_text_file.py`,
  `test/test_github_api_text_file_properties.py` — Depends: none — Validates: AC-2.2, AC-2.4, AC-2.5, AC-2.6, AC-3.1,
  AC-3.2, AC-3.4
- [x] T2 TEST: `test_merge_steward.py`, its § Testing Strategy row. — Files: `src/payload/test/test_merge_steward.py`
  — Depends: none — Validates: AC-2.1, AC-2.4, AC-3.1, UB-1
- [x] T3 IMPL: § D1 — `TEXT_FILE_ENCODING`, `FILE_OPTION_SUFFIX`, `METAVAR_PATH`, `LINE_ENDS`, `read_text_file`,
  `without_final_line_end`, `add_text_pair`; the two files one text, standard library only. — Files:
  `src/payload/scripts/{github_api,gitlab_api}/text_file.py` — Depends: T1 (red captured) — Validates: as T1
- [x] T4 IMPL: § D5's steward half — `read_reason_file`; `parse_args`' `dequeue` group of `--reason` (default
  unchanged) and `--reason-file` (dest `reason`, `default=argparse.SUPPRESS`); § D9's module-docstring entry. — Files:
  `src/payload/scripts/merge_steward.py` — Depends: T1, T2 (red captured) — Validates: as T2; T1's `read_reason_file`
  rows

## Wave 2 — the file options, `call`, `dequeue-pr` and the search (§ D2 to § D7, § D9)

Capture, red then green, every module but T11's; the red run is valid when every failing row is a new or changed row
of T5 to T10:

```
python scripts/run_tests.py src/payload/test/test_github_wrapper_compat.py test/test_github_wrapper_fork_parity.py \
  src/payload/test/test_github_api_label.py src/payload/test/test_gitlab_api_label.py \
  src/payload/test/test_gitlab_wrapper_compat.py src/payload/test/test_gitlab_api_mr.py \
  src/payload/test/test_github_api_call.py src/payload/test/test_gitlab_api_call.py \
  src/payload/test/test_github_api_call_destructive.py src/payload/test/test_gitlab_api_call_destructive.py \
  src/payload/test/test_wrapper_delivery.py src/payload/test/test_github_api_search_contract.py \
  src/payload/test/test_github_api_issue_search.py src/payload/test/test_gitlab_api_issue_search.py \
  test/test_github_api_issue_search_properties.py
```

Green adds `src/payload/test/test_github_api_graphql_only.py` (it pins `refuse_both_bodies`' text, § D4),
`src/payload/test/test_{github,gitlab}_api_comment_marker.py` (they send `create-pr`, `approve-pr`, `issue create`,
`issue comment` and `call` bodies), and `test/test_forge_suite_layout.py` and `test/test_forge_gitlab_layout.py`, whose
`test_the_forge_path_collects_every_forge_test` and `test_the_gitlab_forge_path_collects_every_gitlab_forge_test`
collect T11's cases with no credential, so the green capture's `# tasks:` line declares T5 to T17, T11 included, as
issue #84's wave 3 declared its forge cases.

- [x] T5 TEST: the § Testing Strategy rows of `github_wrapper_fixtures.py` `CASES` and
  `test/test_github_wrapper_fork_parity.py`. — Files: `src/payload/test/github_wrapper_fixtures.py`,
  `test/test_github_wrapper_fork_parity.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.4, AC-2.5, AC-3.1, UB-1, UB-2
- [x] T6 TEST: the § Testing Strategy row of both label suites. — Files:
  `src/payload/test/test_{github,gitlab}_api_label.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.4, AC-2.5
- [x] T7 TEST: the § Testing Strategy row of `test_gitlab_wrapper_compat.py` and `test_gitlab_api_mr.py`. — Files:
  `src/payload/test/{test_gitlab_wrapper_compat,test_gitlab_api_mr}.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.4,
  AC-2.5, AC-3.1, AC-3.2, UB-1
- [x] T8 TEST: the § Testing Strategy row of the four `call` suites; the pinned `refuse_both_bodies` text kept. —
  Files: `src/payload/test/test_{github,gitlab}_api_call.py`,
  `src/payload/test/test_{github,gitlab}_api_call_destructive.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.3,
  AC-3.3, AC-3.4, UB-1
- [x] T9 TEST: the § Testing Strategy row of `test_wrapper_delivery.py`. — Files:
  `src/payload/test/test_wrapper_delivery.py` — Depends: wave 1 — Validates: AC-2.1, AC-2.5
- [x] T10 TEST: the § Testing Strategy rows of `test_github_api_search_contract.py` (its `READINGS` row `every-option`
  expects `--query-file` and `--phrase` at `DEFAULT_READING`'s values), both adapter suites and
  `test/test_github_api_issue_search_properties.py` (§ Correctness Properties AC-1.1, AC-1.2, AC-1.4; the driver
  property's document gains `query`, first). — Files:
  `src/payload/test/{test_github_api_search_contract,test_github_api_issue_search,test_gitlab_api_issue_search}.py`,
  `test/test_github_api_issue_search_properties.py` — Depends: wave 1 — Validates: AC-1.1 to AC-1.5, AC-2.1, AC-2.4,
  AC-2.5, AC-4.1 to AC-4.3, UB-3
- [x] T11 TEST (E2E): `test_quote_bearing_text_and_a_phrase_cross_no_argv` in each module, design § End-to-end check
  steps 1 to 4, and step 5's `DOCUMENT_KEYS` and no-hit documents. No red capture and no test-only push (DL-016): the
  forge credentials are CI's only and CI sees the batch once, at T24; its red is the wave-2 rows red on its options
  today: T5's `create-issue --title-file`, T7's `issue create --title-file --description-file`, T10's `--phrase` and
  `query` rows. — Files: `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py` — Depends:
  wave 1 — Validates: AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3, UB-3
- [x] T12 IMPL: § D2's `issues.py` and `pulls.py` — each pair through `add_text_pair` in its group, required as the
  inline option is today; `checklist`'s `action` group takes both pairs; `add_body_arguments` unchanged (UB-2). —
  Files: `src/payload/scripts/github_api/commands/{issues,pulls}.py` — Depends: T3; T5 (red captured) — Validates: as T5
- [x] T13 IMPL: § D2's and § D3's `label create` groups. — Files:
  `src/payload/scripts/{github_api,gitlab_api}/commands/label.py` — Depends: T3; T6 (red captured) — Validates: as T6
- [x] T14 IMPL: § D3's `issue create`, `issue comment` and `mr create` groups; handlers unchanged. — Files:
  `src/payload/scripts/gitlab_api/commands/{issue,mr}.py` — Depends: T3; T7 (red captured) — Validates: as T7
- [x] T15 IMPL: § D4 in both copies — `OPTION_RAW_FIELD_FILE`, `OPTION_FIELD_FILE`, GitHub's `METAVAR_PATH`,
  `raw_file_member`, `json_file_member`, appending into `ARG_MEMBERS` / `ARG_FIELDS`; `refuse_both_bodies` keeps its
  text and appends the sentence naming both. — Files: `src/payload/scripts/{github_api,gitlab_api}/commands/call.py` —
  Depends: T3; T8 (red captured) — Validates: as T8
- [x] T16 IMPL: § D5's wrapper half — `dequeue-pr`'s required group, `STEWARD_REASON_FILE`, `_steward_arguments`;
  § D9's usage entries in both entry scripts' docstrings. — Files: `src/payload/scripts/github_wrapper.py`,
  `src/payload/scripts/gitlab_wrapper.py` — Depends: T4; T5, T6, T9, T10 (red captured) — Validates: as T9; T5's
  `dequeue-pr` deviation; the usage rows of T6 and T10
- [x] T17 IMPL: § D6 in both `_search_contract.py` copies, one text (the constants, `searchable_phrase`, `TextReader`,
  `add_search_arguments(*, parser, read_text)`, `search_text`, `SearchRequest.from_args`, `search_document`); § D7 in
  both `_issue_search.py`. — Files: `src/payload/scripts/{github_api,gitlab_api}/commands/_search_contract.py`,
  `src/payload/scripts/{github_api,gitlab_api}/commands/_issue_search.py` — Depends: T3; T10 (red captured) —
  Validates: as T10

## Wave 3 — the shared quoting text and the text sites (§ D8)

Capture, red then green; the red run is valid when every failing row is a new or changed row of T18:

```
python scripts/run_tests.py test/test_wrapper_verb_instructions.py test/test_remote_sync_texts.py
```

Green adds the existing guards of § Testing Strategy: `test/test_instruction_corpus_budget.py`,
`src/payload/test/test_instruction_corpus_budget.py`, `test/test_framework_install_layout.py`; and the tests that read
the map: `test/test_github_wrapper_contract.py`, `test/test_github_graphql_contract.py`,
`test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`.

- [x] T18 TEST: the § Testing Strategy rows of `test/test_wrapper_verb_instructions.py` and
  `test/test_remote_sync_texts.py`. — Files: `test/test_wrapper_verb_instructions.py`, `test/test_remote_sync_texts.py`
  — Depends: wave 2 — Validates: AC-1.5, AC-5.1, AC-5.2, AC-5.3
- [x] T19 DOC: `clients/common/docs/wrapper-text.md` (new), § D8 items 1 to 4; § D8's install lines in
  `prompts/setup-claude.txt` Part 12.1 and `prompts/setup-kiro.txt`'s loop; the D8 table's rows for Part 5.3, Part 6.2,
  Part 8 and Rung 2; the map's `issue search` line (`--query-file`, `--phrase`, the document's `query`), a
  `text_file.py` line beside the comment marker's, and `wrapper-text.md` beside `delivery.md` and `review-contract.md`,
  the map kept under its cap (`post-activity.md`). — Files: `clients/common/docs/wrapper-text.md`,
  `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `docs/ci-capacity-ladder.md`, `docs/forLLMConsumption.md` —
  Depends: T18 (red captured) — Validates: AC-1.5, AC-5.1, AC-5.2, AC-5.3
- [x] T20 DOC: the D8 table's Claude-twin agent rows, each citing `.claude/docs/wrapper-text.md`. — Files:
  `clients/claude/agents/{issue-intake-agent,product-management-agent,issue-work-orchestrator}.md` — Depends: T18
  (red captured) — Validates: AC-5.2
- [x] T21 DOC: the D8 table's Claude-twin command rows, each citing `.claude/docs/wrapper-text.md`. — Files:
  `clients/claude/commands/{work-issue,close-session,framework-update}.md` — Depends: T18 (red captured) — Validates:
  AC-5.2
- [x] T22 DOC: the D8 table's Kiro-twin agent rows, each citing `.kiro/docs/wrapper-text.md`; a descriptor's change
  lands in its JSON `prompt`. — Files: `clients/kiro/agents/{issue-intake-agent,product-management-agent}.json`,
  `clients/kiro/agents/issue-work-orchestrator.md` — Depends: T18 (red captured) — Validates: AC-5.2
- [x] T23 DOC: the D8 table's Kiro-twin prompt rows, each citing `.kiro/docs/wrapper-text.md`. — Files:
  `clients/kiro/prompts/{close-session,framework-update}.md` — Depends: T18 (red captured) — Validates: AC-5.2

## Close (the conductor)

- [ ] T24 VERIFY: `python scripts/run_checks.py --group lint --group types --group security`, every failure fixed in
  one pass; one findings-ledger row per bullet of design § Residuals (argv-only values, F10, F8, no PowerShell 5.1
  job, the filing hook, Kiro), each written with `python scripts/memory_compile.py ledger add --subject S --finding F
  --evidence E --why W` and committed before the push; push once; the CI run on the pushed head green in every job,
  `forge` and `forge-gitlab` included, each reporting `test_quote_bearing_text_and_a_phrase_cross_no_argv` passed and
  none skipped (design § End-to-end check). — Files: `docs/findings-ledger.md` (by the tool) — Depends: T1 to T23 —
  Validates: AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3, UB-3 (the E2E row, in CI)

## Coverage

| Criterion | Tasks |
|---|---|
| AC-1.1 | T10, T11, T17, T24 |
| AC-1.2, AC-1.3, AC-1.4 | T10, T17 |
| AC-1.5 | T10, T11, T17, T18, T19, T24 |
| AC-2.1 | T2, T4, T5 to T17, T24 |
| AC-2.2 | T1, T3, T4, T11, T24 |
| AC-2.3 | T8, T15 |
| AC-2.4 | T1 to T7, T10, T12, T13, T14, T17 |
| AC-2.5 | T1, T3, T5, T6, T7, T9, T10, T12, T13, T14, T16, T17 |
| AC-2.6 | T1, T3 |
| AC-3.1 | T1 to T5, T7, T12, T14 |
| AC-3.2 | T1, T3, T7, T14 |
| AC-3.3 | T8, T15 |
| AC-3.4 | T1, T3, T8, T15 |
| AC-4.1, AC-4.3 | T10, T11, T17, T24 |
| AC-4.2 | T10, T17 |
| AC-5.1, AC-5.3 | T18, T19 |
| AC-5.2 | T18 to T23 |
| UB-1 | T2, T4, T5, T7, T8, T12, T14, T15 |
| UB-2 | T5, T12 |
| UB-3 | T10, T11, T17, T24 |
