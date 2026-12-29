# Test architect: design review, iteration 03 (issue #187, delta d20f6dc..db75907)

## Iteration-02 findings

All three are resolved.

- B7: the adapter row now runs a no-source argv and `QUERY` with `--query-file` through `USAGE_REFUSALS` (GitHub) and
  `REFUSED_ARGVS` (GitLab). Each expects exit 2, no request and an empty standard output, and the row lists AC-2.4 and
  AC-2.5. Both tables already go through the entry script (`_refusal_cases`,
  `test_a_malformed_argument_sends_nothing_and_exits_2`). So if `from_args` is called outside D7's `try`, the no-source
  row fails with a traceback.
- B8: the absent rows read a Kiro descriptor's `prompt` from its JSON, as `KiroAgentPromptSection` does ("parsed from
  the JSON rather than its raw text"). The escaped `--description \"<body>\"` in
  `clients/kiro/agents/issue-intake-agent.json` is now seen.
- B9: the steward row runs `parse_args` on `dequeue 77` with neither option and expects `--reason`'s default (`"taken
  out of the queue by its author"`, `merge_steward.py` `parse_args`). A `None` default leaking from `--reason-file`
  fails it. The row lists UB-1.

## AC-1.1 on GitHub after DL-015

Three checks still test it, and each can fail:

1. The `test_github_api_issue_search.py` `--phrase` example. The fake host's recorded `q` must hold `"TEXT"`, so a
   phrase sent unquoted, or not sent at all, fails it.
2. The Hypothesis property over `_item_query` `q` (Correctness Properties AC-1.1, AC-1.2). Every accepted list of
   phrases must appear as quoted terms, in the order given.
3. Forge step 4's positive search, which runs on GitHub too. GitHub must accept the term and return the issue, and
   `query` must be the pair in `"`. A wrapper that does not quote prints the bare pair and fails.

The GitHub negative search that was removed was not a valid oracle. A3 measured GitHub returning #187 for a quoted pair
whose words are not adjacent, so that search would have failed against a correct wrapper. The GitLab negative search
remains the forge-level check that tells a quoted term from a word search: a word search prints the issue and exits 0
instead of 10. On GitHub, the exit-10 half of AC-4.3 is still tested by step 5's no-hit document with `query`.

## New findings

### C1 — The both-sources refusal row does not say its file exists
Severity: C
Location: design.md § Testing Strategy, row `test_github_api_issue_search.py`, `test_gitlab_api_issue_search.py`; AC-2.4
Defect: `USAGE_REFUSALS` and `REFUSED_ARGVS` are module-level argv tuples. If the both-sources argv names a file that is
never created, argparse refuses it as a missing file with exit 2 before `from_args` runs. The row would then check the
file reader, not the both-sources refusal. Nothing goes untested, because the contract's `from_args` example and the
no-source row still cover that refusal and the `try`.
Material-because: n/a (C).
Proposed-edit: replace "`QUERY` with `--query-file <file>`" with "`QUERY` with `--query-file` naming an existing file
that holds a searchable query".

### C2 — The text row pins `\x2F` but not the `//` phrase spelling
Severity: C
Location: design.md § Testing Strategy, row `test/test_wrapper_verb_instructions.py`, present rows; § D8 item 4; AC-1.5
Defect: D8 item 4 now gives two Git Bash spellings: a phrase starting with `/` starts with `//`, and a `/` in a
`ci grep` pattern is spelled `\x2F`. Only `\x2F` is a present token, so the shared text could drop the phrase spelling
and every row would stay green.
Material-because: n/a (C).
Proposed-edit: in the present rows, replace "`single quotes`, `\x2F`" with "`single quotes`, `\x2F`, the backtick-quoted
`//`" (backticks included, so a URL's `//` does not satisfy it).

The other changed text has no test obligation: the Operability restatement, D6's account of how each forge reads the
term, and Requirement 1's user story.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | adapter `--phrase` examples (`q`, `search`); phrase property; forge step 4 positive (both), non-adjacent pair (GitLab) | COVERED |
| AC-1.2 | phrase properties; `search_text` | COVERED |
| AC-1.3 | `search_text`, `from_args`; adapters | COVERED |
| AC-1.4 | refusal property; exit-2 examples | COVERED |
| AC-1.5 | adapter `--phrase` examples; forge step 4; text row | COVERED |
| AC-2.1 | golden; GitLab compat/mr; label; `call`; steward; delivery; forge | COVERED |
| AC-2.2 | `test_github_api_text_file.py`; read-back property; forge | COVERED |
| AC-2.3 | `call` suites | COVERED |
| AC-2.4 | `add_text_pair`; golden; compat; label; steward; contract; adapter refusal tables | COVERED |
| AC-2.5 | `add_text_pair`; label; compat/mr; fork parity; delivery; contract; adapter refusal tables | COVERED |
| AC-2.6 | `test_github_api_text_file.py` | COVERED |
| AC-3.1 | `add_text_pair` parser stderr; golden; compat; steward stderr | COVERED |
| AC-3.2 | `add_text_pair` parser stderr; compat stderr | COVERED |
| AC-3.3 | `call` suites | COVERED |
| AC-3.4 | `test_github_api_text_file.py`; `call` suites | COVERED |
| AC-4.1 | contract; adapters; driver property; forge | COVERED |
| AC-4.2 | equivalent-fakes test | COVERED |
| AC-4.3 | adapters (exit 0, exit 10); forge no-hit (both), non-adjacent pair (GitLab) | COVERED |
| AC-5.1 | present rows | COVERED |
| AC-5.2 | verb-instruction rows (Kiro `prompt` read from JSON); remote-sync | COVERED |
| AC-5.3 | install rows; `test_layout_matches_setup_prompts` | COVERED |
| UB-1 | golden; compat; `call`; fork parity; steward default reason | COVERED |
| UB-2 | golden `body-file` rows | COVERED |
| UB-3 | search and forge suites; driver property | COVERED |

End-to-end check: unchanged. The `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` run
`test_quote_bearing_text_and_a_phrase_cross_no_argv` in both modules against ephemeral `sff-test-*` targets, with no
human step. Only its negative phrase search is limited to GitLab.

CLEAN
