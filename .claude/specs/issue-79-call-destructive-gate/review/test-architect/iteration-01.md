# Test architect — design review, iteration 01

## Findings

### B1 — AC-4.1's pattern is never checked against the real registry; arm (a)'s first branch has no test
Severity: B
Location: design.md § Correctness Properties, AC-4.1
Defect: The only AC-4.1 test runs `destructive_matches` on synthetic records with one match per arm. That leaves arm (a)'s "no static segment after the root" branch unexercised, and nothing ties the scan over `registry.discover_families()` to D4's Match rows. If an implementation drops that branch or skips a family, `repos/delete` and `tenant-scale#delete-a-project` fall out of the matches and AC-4.2's test still passes, because only GitHub (c) and GitLab (a) and (c) have an `ALLOWED` key that would go stale.
Material-because: AC-4.1 ("SHALL match, among the REST records of each forge's `registry.discover_families()`") has no failing test for GitHub arms (a), (b) and (d) or GitLab arm (b).
Proposed-edit: Replace the AC-4.1 bullet with: "AC-4.1 — example: `destructive_matches` of synthetic records. Each arm gets one match and two misses (a `DELETE` of a sub-resource, a `GET`). Arm (a) gets one match per branch (no static segment after the root; a listed last segment followed by one path parameter) and a miss with two path parameters after a listed segment. Over the base's registry, the matches include every key of D4's Match column, written as literals."

### B2 — AC-1.2's GitLab `--query` and `--file` routes are untested
Severity: B
Location: design.md § Correctness Properties, AC-1.2
Defect: The test is parametrized over the gated members only. A `refuse_destructive` that reads only `-f`/`-F` passes it. `call plan#update-an-issue --query labels=x` or `--file labels=x` is then refused by `check_parameters` or by `registry._declared_values` with a message of its own, not the class refusal. `labels` and `visibility` are `Location.BODY` scalars in `families/plan.py` and `families/tenant_scale.py`.
Material-because: AC-1.2 names "a member given with `--query`, `-f`, `-F` or `--file`" and requires AC-2.1's record for each, but no test covers `--query` or `--file`.
Proposed-edit: In the AC-1.2 bullet, after "all of a record's together", insert: ", and over the options that give a member — GitHub `-f` and `-F`, GitLab `--query`, `-f`, `-F` and `--file`".

### B3 — AC-2.1's reason is read from the table it checks
Severity: B
Location: design.md § Correctness Properties, AC-2.1
Defect: The oracle takes "the entry's reason" from `DESTRUCTIVE_OPERATIONS`; only the subcommand is a literal. A wrong, swapped or empty `REASON_*` therefore passes.
Material-because: AC-2.1's clause "the record's reason, stating what the record does … (design.md D1 lists each)" has no test that can fail.
Proposed-edit: Replace "the oracle reads the subcommand from the issue's literal list, not from the table" with "the oracle reads the subcommand from the issue's literal list and the reason from D1's reason column written as literals, never from the table".

### B4 — UB-2 is unprotected against a table entry outside the class
Severity: B
Location: design.md § D5, contract-test row; § Correctness Properties, AC-1.3
Defect: D5 makes both contract tests skip every `DESTRUCTIVE_OPERATIONS` entry, read from the table under test. The AC-1 tests only check that the listed records are refused. So an extra entry, or an extra member such as `description` on `plan#update-an-issue` (UB-2's checklist route), refuses a record outside the class and no test fails.
Material-because: UB-2 ("a record outside the class … SHALL CONTINUE TO be sent") is not protected.
Proposed-edit: Append to the AC-1.3 bullet: "; and the table's IDs, each with its members, equal the union of AC-1.1's list, AC-1.2's list and D4's gate rows, written as literals."

### B5 — AC-5.2's map assertion is placed in the shipped suite
Severity: B
Location: design.md § Acceptance Criteria Mapping, AC-5.2 row; § Correctness Properties, AC-5.2
Defect: The mapping puts the `docs/forLLMConsumption.md` check in `src/payload/test/test_*_api_call_destructive.py`. Those modules root at `src/payload/` (`Path(__file__).resolve().parents[1]`), which has no `docs/`. They are also the suite installed into projects (`test/test_github_api_call_properties.py` docstring, decision X1). The check therefore fails here or in every project that installs it. Testing Strategy already leaves AC-5.2 out of the new modules.
Material-because: regression. A shipped test that reads this repository's map fails wherever the payload suite is installed, so AC-5.2's bullet check has no place to run.
Proposed-edit: AC-5.2 mapping row, Test column: "a map test in `test/` per forge, read as `test/test_gitlab_wrapper_contract.py` `test_the_map_names_the_request_forms` reads the map; `test/test_instruction_corpus_budget.py`".

### C1 — AC-2.2's property can pass on two silent calls
Severity: C
Location: design.md § Correctness Properties, AC-2.2
Defect: Message equality alone holds when neither call is refused. Assert that each example is refused (exit 2, the record holds `json.dumps(id)`) so the property fails on the base. AC-2.2 also names query values: vary one too (GitLab `tenant-scale#delete-a-project --query full_path=<text>`).

### C2 — AC-4.2's covered/stale judgement is never shown to fail
Severity: C
Location: design.md § Correctness Properties, AC-4.2
Defect: The base registry has no member key whose ID is in the table with other members. Run the judgement once on a synthetic table holding an uncovered whole-record key, such a member key and a stale `ALLOWED` key.

### C3 — The teardown's exact argv is proven only by the forge jobs
Severity: C
Location: design.md § Correctness Properties, AC-1.4
Defect: The in-process sent cases use the defaulted target only. Add the teardown's given-path forms under the marker (`--path owner=bestehorn-sff-test --path repo=sff-test-x`; `--path id=bestehorn-sff-test/sff-test-x`) so UB-3's form is also proven locally.

## Coverage

| Criterion | Planned test | Status |
|---|---|---|
| AC-1.1 | new modules: Where IDs as literals, every path value, exit 2, nothing received, ERROR names ID | ok |
| AC-1.2 | each gated member alone and together | GAP (B2) |
| AC-1.3 | D4 gate rows | ok |
| AC-1.4 | marker sent/refused cases, numeric id, non-root record, unmarked refusal, both forges | ok |
| AC-2.1 | per D1 entry: ID, members, reason, subcommand ending | GAP (B3) |
| AC-2.2 | Hypothesis property, `test/test_*_api_call_properties.py` | ok (C1) |
| AC-3.1 | = AC-1.1 to AC-1.3 tests | ok, after B2/B3 |
| AC-3.2 | = AC-1.4 tests | ok |
| AC-4.1 | synthetic records per arm | GAP (B1) |
| AC-4.2 | exhaustive covered-or-allowed and stale check over the base registry | ok (C2) |
| AC-5.1 | docstring and usage substrings; base usage text holds neither `repos/delete` nor `tenant-scale#delete-a-project` (red before) | ok |
| AC-5.2 | bullet check + `test_llm_map_within_cap` | GAP (B5) |
| UB-1 | golden `update-issue/exit-0/title-body-file-labels` (sends `labels`), `delete-remote-branch/exit-0/branch`, `…/branch-with-slashes`, GitLab compat `delete-branch` | ok |
| UB-2 | `test_*_api_call.py` rows (`repos/update -f description`, `issues/update` title, `put-json-body`) + both contracts | GAP (B4) |
| UB-3 | `test/test_forge{,_gitlab}_support.py` argv (scripted runners, unaffected) + CI `forge`, `forge-gitlab` (run on `pull_request`; `delete_ephemeral` raises on a non-zero exit) | ok (C3) |
| UB-4 | marker suites, family gate tests; D5 names every test that sends a class ID (grep); both replacements valid | ok |
| UB-5 | `test_standard_library_only`, `test_the_wrapper_imports_only_the_standard_library` | ok |

Verdict: NOT-READY — NOT-CLEAN (0 A, 5 B); 12 covered, 5 GAP.
