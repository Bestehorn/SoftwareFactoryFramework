# Test architect: design review, iteration 02 (issue #187, delta 65c1f93..d20f6dc)

## Iteration-01 findings

All eleven are resolved. B1: the properties row now changes the driver property's document, and the contract row
takes `no-query` out of `REFUSALS`. B2: D4 keeps today's text and appends a sentence. B3: the `add_text_pair` parser
check, plus stderr checks on the GitLab compat and steward rows. B4: rows where neither option of a required pair is
given were added for label and GitLab. B5: three role words and a non-adjacent pair that exits 10. B6: AC-2.4 now
excludes `call`. C1 to C4 and D1 were applied as proposed.

## New findings

### B7 — No row runs `issue search` with no source, or with both free sources, through an entry script
Severity: B
Location: design.md § Testing Strategy, rows `test_github_api_search_contract.py` and `test_github_api_issue_search.py`, `test_gitlab_api_issue_search.py`; AC-2.4, AC-2.5
Defect: The revision removes the `no-query` row from `REFUSALS`. That row was the only test that ran `issue search` with no source and expected exit 2. Its replacement only checks that `from_args` raises `ValueError`. Neither adapter's refusal table (`USAGE_REFUSALS`, `REFUSED_ARGVS`) has a no-source argv or an argv giving `QUERY` with `--query-file`. So if `cmd_issue_search` calls `from_args` outside D7's `try`, the verb fails with a traceback instead of exit 2, and every listed row stays green.
Material-because: on the `issue search` row, AC-2.4's "exit 2 ... before any request" and the search half of AC-2.5 are not tested.
Proposed-edit: append to the adapter row: "`USAGE_REFUSALS` and `REFUSED_ARGVS` gain a no-source argv and `QUERY` with `--query-file <file>`: each exits 2, sends no request, prints nothing on standard output". Add AC-2.4 and AC-2.5 to that row's criteria.

### B8 — The widened absent row cannot see the Kiro intake descriptor's inline body
Severity: B
Location: design.md § Testing Strategy, row `test/test_wrapper_verb_instructions.py`, absent rows; AC-5.2
Defect: `clients/kiro/agents/issue-intake-agent.json` stores its F.2 GLAB_CLI example JSON-escaped, as `--description \"<body>\"`. A raw scan of "every file under `clients/`" for `--description "<body>"` therefore passes on that file even with the inline body still in place. The iteration-01 per-section wording read that section from the parsed `prompt` (`KiroAgentPromptSection`), so it did catch it. This gap comes from my own C3 edit.
Material-because: AC-5.2 ("none SHALL show an inline body") is untested at a D8 site.
Proposed-edit: "absent rows: `-f description=`, `--description "<body>"`, `--body '<note>'` in every file under `clients/` (a Kiro agent descriptor's `prompt` read from its JSON, as `KiroAgentPromptSection` reads it) and in both setup prompts".

### B9 — Nothing pins the default reason that D5's `argparse.SUPPRESS` keeps
Severity: B
Location: design.md § D5 `merge_steward.py` `parse_args`; § Testing Strategy, row `test_merge_steward.py`; UB-1
Defect: The revision gives `default=argparse.SUPPRESS` as the reason `--reason`'s default "stays the namespace's", but no test runs `parse_args` on `dequeue` without a reason. Every `test_merge_steward.py` dequeue test calls `Steward.dequeue` with a reason. The only `ms.parse_args` calls are `deploy-guard` and `status`. In argparse, the default of the first action registered for a dest wins (`ArgumentParser.parse_known_args`, "add any action defaults that aren't present"). So if `--reason-file` is registered before `--reason` with default `None`, steward `dequeue <pr>` and GitLab `dequeue-pr <pr>` would post "dequeued — None", and every row stays green.
Material-because: regression. When neither option is given, the comment that GitLab `dequeue-pr <pr>` and steward `dequeue <pr>` post today could change without any test noticing.
Proposed-edit: append to the steward row: "`parse_args` of `dequeue 77`, with neither option, sets `reason` to `--reason`'s default", and add UB-1 to its criteria.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | adapter examples; phrase properties; forge step 4 (pair and non-adjacent pair) | COVERED |
| AC-1.2 | phrase properties; `search_text` | COVERED |
| AC-1.3 | `search_text`, `from_args`; adapters | COVERED |
| AC-1.4 | refusal property; exit-2 examples | COVERED |
| AC-1.5 | adapter `--phrase` examples; forge step 4; text row | COVERED |
| AC-2.1 | golden; GitLab compat/mr; label; `call`; steward; delivery; forge | COVERED |
| AC-2.2 | `test_github_api_text_file.py`; read-back property; forge | COVERED |
| AC-2.3 | `call` suites | COVERED |
| AC-2.4 | `add_text_pair`; golden; compat; label; steward; contract | GAP (B7) |
| AC-2.5 | `add_text_pair`; label; compat/mr; fork parity; delivery; contract | GAP (B7) |
| AC-2.6 | `test_github_api_text_file.py` | COVERED |
| AC-3.1 | `add_text_pair` parser stderr; golden; compat; steward stderr | COVERED |
| AC-3.2 | `add_text_pair` parser stderr; compat stderr | COVERED |
| AC-3.3 | `call` suites | COVERED |
| AC-3.4 | `test_github_api_text_file.py`; `call` suites | COVERED |
| AC-4.1 | contract; adapters; driver property; forge | COVERED |
| AC-4.2 | equivalent-fakes test | COVERED |
| AC-4.3 | adapters; forge no-hit and non-adjacent pair | COVERED |
| AC-5.1 | present rows, `file-writing tool` included | COVERED |
| AC-5.2 | verb-instruction rows; remote-sync | GAP (B8) |
| AC-5.3 | install rows; `test_layout_matches_setup_prompts` | COVERED |
| UB-1 | golden; compat; `call`; fork parity (new or changed groups) | GAP (B9) |
| UB-2 | golden `body-file` rows | COVERED |
| UB-3 | search and forge suites; driver property | COVERED |

End-to-end check: the `forge` and `forge-gitlab` jobs of `.github/workflows/ci.yml` run
`test_quote_bearing_text_and_a_phrase_cross_no_argv` against ephemeral `sff-test-*` targets. No human step.

NOT-CLEAN (0 A, 3 B)
