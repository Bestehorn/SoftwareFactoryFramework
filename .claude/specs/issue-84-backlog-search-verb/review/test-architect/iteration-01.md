# Test architect — design review, iteration 01

### B1 — The read that stops at the cap page has no check on its cut
Severity: B
Location: design.md § Correctness Properties, AC-3.2
Defect: D4 gives `result_cap` for a read that ends on the cap page while that page still links a next one. The AC-3.2 case for that read checks only that no further page is requested. The one `result_cap` case has no next page. So a `forge_cuts` that only treats "no next page" as the end prints `[]` for a read GitHub's cap cut short, and still passes every listed test.
Material-because: AC-3.2 ("WHEN GitHub ends the read at its per-search result cap while its `total_count` names more results, THE cut SHALL name the result cap") has no test on the branch it names.
Proposed-edit: replace "- a read up to the cap page requests no further page;" with "- a read up to the cap page, which links a next page and whose `total_count` names more items than were answered, requests no further page and gives `["result_cap"]`;".

### C1 — The usage entry's exit codes need an exact text to match
Severity: C
Location: design.md § D9, the docstring test (AC-7.3)
Defect: "checks that the entry names the exit codes 0, 1, 2 and 10" does not say how the codes are matched. A substring check finds `0` and `1` inside `10`, so an entry that names only `2` and `10` passes.
Proposed-edit: replace "- the exit codes 0, 1, 2 and 10;" with "- the exit-code text `0 hits printed, 1 host failure, 2 usage, 10 no hit`, a constant of the test;".

### C2 — AC-2.7's first oracle sentence checks the tests, not the verb
Severity: C
Location: design.md § Correctness Properties, AC-2.7
Defect: "every exit code these cases assert is 0, 1, 2 or 10" is a statement about the test cases, so no implementation can make it fail. What proves the criterion is that every kind and every filter exits 0 on both fakes, and that the contract defines only the exit table's codes.
Proposed-edit: replace "AC-2.7 — example: every exit code these cases assert is 0, 1, 2 or 10. The contract defines no exit 5." with "AC-2.7 — example: each kind (the AC-1.2 and AC-4.1 cases) and each filter (the AC-1.4 cases) exits 0 on both fakes, and the contract's `EXIT_*` values are exactly 0, 1, 2 and 10."

### C3 — AC-2.5's rejected created ends must fail to parse on every supported Python
Severity: C
Location: design.md § Correctness Properties, AC-2.5
Defect: From Python 3.11, `datetime.fromisoformat` reads more than "formats that could be emitted by `date.isoformat()` or `datetime.isoformat()`" (docs.python.org `datetime.fromisoformat`, "Changed in version 3.11"). The local Python 3.14.2 reads `20261219` and `2026-W51-1`. So a value that CI's Python 3.10 rejects would make that case pass in CI and fail on a newer interpreter.
Proposed-edit: replace "created ends `fromisoformat` rejects" with "created ends that `fromisoformat` rejects on every Python from 3.9 on (a text that is no date; a month 13)".

## Coverage

GH `test_github_api_issue_search.py`, GL `test_gitlab_api_issue_search.py`, CC `test_github_api_search_contract.py`, PR `test/test_issue_search_properties.py`, VI `test/test_wrapper_verb_instructions.py`, FG both `forge_issue_search.py` (CI jobs `forge`, `forge-gitlab`).

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH, GL request cases (exact `q`/scopes, `--limit 1` still sends all three scopes) | COVERED |
| AC-1.2 | GH `is:` cases, GL scope table and other-kind note | COVERED |
| AC-1.3 | PR `github_item_hits`; GH, GL comment-only and dropped-note cases | COVERED |
| AC-1.4 | GH `q` qualifiers; GL local filters, each alone and all four; PR `Filters.admits` | COVERED |
| AC-2.1 | CC parser comparison and byte identity | COVERED |
| AC-2.2 | CC cross-forge; GH, GL key order and parametrised D7 rows | COVERED |
| AC-2.3 | GH, GL exit 0 | COVERED |
| AC-2.4 | GH, GL exit 10, exact empty document | COVERED |
| AC-2.5 | GH, GL refusal cases (no request, exit 2); PR `searchable_query`, instants | COVERED (C3) |
| AC-2.6 | GH, GL error at first page, later page, parent list, `complete` | COVERED |
| AC-2.7 | per-kind and per-filter cases on both fakes; CC parser | COVERED (C2) |
| AC-3.1 | PR driver on both copies; GH, GL multi-page case | COVERED |
| AC-3.2 | GH, GL `--limit` and `[]`; GH `incomplete_results`, `result_cap` without next page | GAP (B1) |
| AC-3.3 | GH, GL cut with exit 0, 10 and 1 | COVERED |
| AC-4.1 | GH `search/commits` with `ACCEPT_JSON`; GL `commits`, no `ref` | COVERED |
| AC-4.2 | GH, GL two-page commit case, one URL read per printed hit | COVERED |
| AC-5.1 | GH, GL cases above through `main` | COVERED |
| AC-5.2 | CC parsers; CC same argv on both fakes, no `--kind` and `--kind commit` | COVERED |
| AC-6.1 | FG comment-word case, bounded wait | COVERED |
| AC-6.2 | FG closed, `--kind pr`, four filters, seed commit, absent word | COVERED |
| AC-7.1 | VI G.4 and Rung 2 rows, present and absent | COVERED |
| AC-7.2 | VI Subcommands, Part 5.3, Part 6.2 rows | COVERED |
| AC-7.3 | GH, GL docstring tests (parser-walked options, four statements) | COVERED (C1) |
| AC-7.4 | VI rows; docstring tests | COVERED |
| UB-1 | fork parity, both compat suites, transport `pages` URL lists, unedited | COVERED |
| UB-2 | `test_github_api_search.py` `accept` check, unedited | COVERED |
| UB-3 | both marker tests' `issue search xx` row in `REFUSED_ARGV` | COVERED |
| UB-4 | VI branch-phrase rows | COVERED |
| UB-5 | `test_the_wrapper_imports_only_the_standard_library`, `test_standard_library_only` (`rglob` over the packages) | COVERED |

Property tests appear only where a criterion ranges over input values (the merge, the query and time parsers, the filter predicate, the text-match split), and only under `test/` (X1). Every new case fails on the base for the right reason: the verb is missing (argparse exit 2, or the marker's one log record is absent), the module file is missing, or a row phrase is missing.

NOT-TEST-READY

NOT-CLEAN (0 A, 1 B)
