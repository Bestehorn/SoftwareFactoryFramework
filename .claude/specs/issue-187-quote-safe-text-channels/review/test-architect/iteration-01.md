# Test architect: design review, iteration 01 (issue #187)

### B1 — Two existing search tests that D6 turns red are not listed as changed rows
Severity: B
Location: design.md § Testing Strategy, rows `test/test_github_api_issue_search_properties.py`, `test_github_api_search_contract.py`
Defect: `test_the_driver_prints_the_round_merge_and_reads_no_page_past_the_extra_hit` asserts the document is exactly `{hits, cut}`, and the `REFUSALS` row `no-query` expects argv `()` to exit 2 while parsing. D6 adds `query` to the document and makes `QUERY` `nargs="?"`, so both go red. The rows do not list either test as changed.
Material-because: regression — UB-3's driver guard and the no-source refusal must be changed on purpose, not found red and loosened.
Proposed-edit: properties row: "the phrase properties; the driver property's expected document gains `query`, the request's query, first (AC-4.1, UB-3)". Contract row: append "the `no-query` row leaves `REFUSALS`: `from_args` refuses no source with `ValueError`".

### B2 — D4 rewrites a refusal text that two existing tests pin
Severity: B
Location: design.md § D4 `refuse_both_bodies`; § Testing Strategy, `call` row
Defect: `test_github_api_graphql_only.py` and `test_gitlab_api_call.py` pin `"--input together with -f/--raw-field or -F/--field"` (`BOTH_BODIES_REFUSED`). D4 names the file options "beside" those two, which breaks that substring. No row lists either test as changed.
Material-because: regression — two passing tests go red, and no row decides their oracle.
Proposed-edit: D4: "`refuse_both_bodies`' message keeps today's text, which both tests pin, and appends a sentence naming `--raw-field-file` and `--field-file`".

### B3 — No row checks that a file refusal names the option
Severity: B
Location: design.md § Testing Strategy rows `test_text_file.py`, golden `CASES`, GitLab compat, `test_merge_steward.py`; AC-3.1, AC-3.2
Defect: `test_text_file.py` checks the `type` function's message, which names only the path; argparse adds the option. `GoldenCase` cannot read standard error: it compares stdout, the exit code and the writes. The GitLab compat and steward rows check only exit 2 and that nothing was sent.
Material-because: the option half of AC-3.1 and AC-3.2 ("naming the option and the path") is never tested.
Proposed-edit: add to the `test_text_file.py` row: "through a parser that `add_text_pair` builds, a missing file and a non-UTF-8 file exit 2, standard error holding `argument <file option>:` and the path". GitLab compat and steward rows: the same stderr check (as `test_a_bad_claimer_value_is_a_usage_error` does). Golden row: change "naming a missing file" to "giving a missing file".

### B4 — Four required pairs have no "neither given" test
Severity: B
Location: design.md § Testing Strategy, label rows, GitLab compat/mr rows; AC-2.5, UB-1
Defect: these options are `required=True` today and become required groups: `label create --name` (both wrappers), and GitLab `issue create --title`, `issue comment --body` and `mr create --title`. A required group is checked only by `add_text_pair`'s unit test, by fork parity (`create-issue`) and by the delivery test (`dequeue-pr`). No existing test runs these four verbs without the option.
Material-because: AC-2.5 and UB-1's exit 2 — a group built without `required=True` passes every listed row.
Proposed-edit: label and GitLab compat/mr rows: append "neither of the required pair exits 2 naming both, no request".

### B5 — The forge phrase step passes when the forge matches words
Severity: B
Location: design.md § End-to-end check, steps 1 and 4
Defect: both role words sit in the title, so a forge that matched the quoted term as two separate words prints the same awaited hit. On GitLab no forge case checks phrase matching; on GitHub only issue #159's decoy case does.
Material-because: AC-1.1, which the forge row claims, and issue AC-1 ("match it as one phrase"): a forge that ignores the quotes passes.
Proposed-edit: step 1: "three fixed letter-only role words, in that order, one space apart". Step 4: "`--phrase '<first> <second>'` as written; then, with no wait, `--phrase '<first> <third>'` (adjacent nowhere in the run) exits 10 printing `{"query": <it in quotes>, "hits": [], "cut": []}`, where a word search would print the issue".

### B6 — AC-2.4 contradicts AC-2.3 and D4 on the `call` row
Severity: B
Location: requirements.md AC-2.4; design.md § D4
Defect: AC-2.4 refuses an inline option given together with its file option on every row of the table, `call` included. AC-2.3 and D4 instead append both kinds of member to one list in command-line order. No `call` test of AC-2.4 can pass.
Material-because: AC-2.4 is contradicted on `call`, and nothing tests it there.
Proposed-edit: AC-2.4: "IF an inline option and its file option of a row other than `call` are both given, THEN ...".

### C1 — AC-1.5's examples go uncited
Severity: C
Location: design.md § Correctness Properties AC-1.5
Defect: the adapter `--phrase` examples and forge step 4 run argv with no `"`, but AC-1.5 is mapped to "by construction". Proposed-edit: add AC-1.5 to those two rows and delete "By construction:".

### C2 — The fork-parity row misses `checklist`
Severity: C
Defect: `--tick` and `--untick` already belong to a group whose members change. Proposed-edit: change "each inline option now in a group" to "each inline option whose group is new or changed".

### C3 — AC-5.2's absent rows are limited to D8's sections
Severity: C
Defect: "none SHALL show" covers every client text. Today the three spellings occur only in files D8 lists. Proposed-edit: "absent rows: the three spellings in every file under `clients/` and in both setup prompts".

### C4 — AC-5.1's "file-writing tool" clause has no present row
Severity: C
Proposed-edit: add the present row `file-writing tool` for `wrapper-text.md`.

### D1 — The AC-2.2 snippet uses a deprecated alias
Severity: D
Proposed-edit: replace `blacklist_categories` with `exclude_categories`, as `test/test_gitlab_api_properties.py` does.

## Coverage

| Criterion | Test(s) | Fails today | Status |
|---|---|---|---|
| AC-1.1 | adapter examples; phrase properties; forge | yes | GAP (B5) |
| AC-1.2 | phrase properties; `search_text` | yes | COVERED |
| AC-1.3 | `search_text`, `from_args`; adapters | yes | COVERED |
| AC-1.4 | refusal property; exit-2 examples | yes | COVERED |
| AC-1.5 | adapter examples; forge step 4; text row | yes | COVERED (C1) |
| AC-2.1 | golden; compat; label; `call`; steward; delivery; forge | yes | COVERED |
| AC-2.2 | `test_text_file.py`; read-back property; forge | yes | COVERED |
| AC-2.3 | `call` suites | yes | COVERED |
| AC-2.4 | `add_text_pair`; golden; compat; contract | yes | GAP (B6) |
| AC-2.5 | `add_text_pair`; fork parity; delivery | yes | GAP (B4) |
| AC-2.6 | `test_text_file.py` | yes | COVERED |
| AC-3.1 | `test_text_file.py`; golden; compat; steward | yes | GAP (B3) |
| AC-3.2 | `test_text_file.py`; compat | yes | GAP (B3) |
| AC-3.3 | `call` suites | yes | COVERED |
| AC-3.4 | `test_text_file.py`; `call` suites | yes | COVERED |
| AC-4.1 | contract; adapters; forge | yes | COVERED |
| AC-4.2 | equivalent-fakes test | yes | COVERED |
| AC-4.3 | adapters; forge no-hit | yes | COVERED |
| AC-5.1 | present rows | yes | COVERED (C4) |
| AC-5.2 | verb-instruction rows; remote-sync | yes | COVERED (C3) |
| AC-5.3 | install rows | yes | COVERED |
| UB-1 | golden; compat; `call`; fork parity | no (guard) | GAP (B2, B4) |
| UB-2 | golden `body-file` rows | no (guard) | COVERED |
| UB-3 | search and forge suites; driver property | no (guard) | GAP (B1) |

End-to-end check: the `forge` and `forge-gitlab` jobs in `.github/workflows/ci.yml` run on push and pull request and gate the verdict job. No human step.

NOT-CLEAN (0 A, 6 B)
