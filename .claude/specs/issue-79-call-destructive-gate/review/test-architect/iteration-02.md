# Test architect — design review, iteration 02 (delta)

Delta reviewed: `review/delta-it1-it2-requirements.diff`, `review/delta-it1-it2-design.diff`, and the fix sites of
B-T1 to B-T5, B-SWEEP, B-DOC and C1 to C3.

## Findings

### B1 — AC-1.2's `--query` cases pass on the base
Severity: B
Location: design.md § Correctness Properties, AC-1.2
Defect: B-T2's new GitLab `--query` cases use the oracle "refused as AC-1.1" (exit 2, nothing received, an ERROR
record naming the ID), and the base already meets it. `plan#update-an-issue` declares `labels` as `Location.BODY`
(`families/plan.py`), and `documented_names` gives `--query` only the `Location.QUERY` names. `check_parameters`
therefore raises `ValueError(f"{operation.operation_id}: \"labels\" given with --query is not documented …")`, which
logs at ERROR, exits 2 and sends nothing. The cases pass before the change and under a `refuse_destructive` that
ignores `--query`. (`--file` is closed: `documented_names` gives it the QUERY and BODY names, so the base sends it.)
Material-because: AC-1.2's `--query` route, and AC-3.1's "AC-2.1's log record" for every gated member, have no test
that can fail.
Proposed-edit: In the AC-1.2 bullet, replace "refused as AC-1.1; the same record without them is UB-2's case." with
"refused as AC-1.1, the ERROR record being AC-2.1's (`json.dumps(id)`, the members given, D1's reason as a literal),
because on the base GitLab's `check_parameters` already refuses a body member given with `--query`; the same record
without them is UB-2's case."

### B2 — AC-5.2's oracle cannot tell one forge's class from the other's
Severity: B
Location: design.md § Correctness Properties, AC-5.2
Defect: B-DOC restated AC-5.2 so that each `call` bullet must name "the class of its own forge's `call`". The test
still checks only that the bullet names `DESTRUCTIVE_OPERATIONS`. Both bullets therefore pass with iteration 1's
shared sentence ("comments or runs", "secrets", false for GitLab), which is the defect B-DOC fixed, and they also pass
with the two classes swapped. Today neither bullet of `docs/forLLMConsumption.md` holds `secret` or `workflow run`,
so the oracle below fails on the base and on the shared sentence, and passes on D6's wording.
Material-because: AC-5.2's clause "the class of its own forge's `call`" has no test that can fail.
Proposed-edit: In the AC-5.2 bullet, replace "that forge's `call` bullet of `docs/forLLMConsumption.md` names
`DESTRUCTIVE_OPERATIONS`;" with "that forge's `call` bullet of `docs/forLLMConsumption.md` names
`DESTRUCTIVE_OPERATIONS` and D6's wording of its own class: the GitHub bullet `workflow run` and `secret`; the GitLab
bullet `moves an issue`, and neither `workflow run` nor `secret`;".

### D1 — AC-1.3's equality does not say where the subcommands come from
Severity: D
Location: design.md § Correctness Properties, AC-1.3
Defect: "each with its members and subcommand, equal the union of AC-1.1's list, AC-1.2's list and D4's gate rows",
but none of those three lists carries a subcommand; AC-2.1's literal list does. Proposed-edit: after "D4's gate
rows", insert ", the subcommands from AC-2.1's list,".

## Closed from iteration 01

- B-T1 (AC-4.1): branch-level synthetic cases, the at-most-one boundary miss, and D4's Match keys over the base
  registry written as literals. A dropped branch or family now fails. AC-4.2 is red on the base: it finds uncovered
  matches and there is no table.
- B-T2 (AC-1.2): GitHub `-f`/`-F` and GitLab `-f`/`-F`/`--file` are sent on the base, so those cases are red. The
  `--query` cases remain open as B1.
- B-T3 (AC-2.1): the reasons are written as literals. A wrong or swapped `REASON_*` fails, and the base, which has no
  refusal, is red.
- B-T4 (UB-2): the table must equal the literal union. An extra entry or member fails, and the base, which has no
  table, is red.
- B-T5 (AC-5.2): the check moves to `test/`, beside `test_the_map_names_the_request_forms` (`map_bullet`). Its oracle
  is B2.
- C1 (AC-2.2): both calls must now be refused. `full_path` is a declared `Location.QUERY` of
  `tenant-scale#delete-a-project` (`families/tenant_scale.py`), so the query case reaches the class step.
- C2 (AC-4.2): the synthetic three-defect table is in the bullet.
- C3/B-SWEEP (AC-1.4, UB-3): the teardown and sweep argv are sent in-process. The forms match
  `test/forge/ephemeral.py` `_deletion_arguments` (`--path owner=… --path repo=…`), and the sweep's scripted argv is
  already asserted in `test/test_forge_support.py` and `test/test_forge_gitlab_support.py` (`delete_leftover`).

## No new gap from the other changes

- D5: `OP_DELETE_REF` and `TOPIC_REF_PATH` are used only in the `empty-body` case of
  `src/payload/test/test_github_api_call.py`.
- D3: no test reads `_test_marker_set`, and `test/test_forge_gitlab_support.py` defines its own
  `PROJECT_PATH_SEPARATOR`.
- D6: no test reads a GitHub family module's docstring. `test_gitlab_api_call.py`
  `test_the_call_docstring_names_the_request_forms` checks substrings, so the added docstring text does not break it.

## Coverage

| Criterion | Test task(s) / planned test | Status |
|---|---|---|
| AC-1.1 | new modules: Where IDs as literals, every path value, exit 2, nothing received, ERROR names ID | COVERED |
| AC-1.2 | each member alone and together, over GitHub `-f`/`-F`, GitLab `--query`/`-f`/`-F`/`--file` | GAP (B1) |
| AC-1.3 | D4 gate rows refused; table equals the literal union | COVERED |
| AC-1.4 | marker sent and refused cases, teardown and sweep argv on both forges, numeric id, non-root, unmarked | COVERED |
| AC-2.1 | per D1 entry: `json.dumps(id)`, members, reason and subcommand as literals | COVERED |
| AC-2.2 | Hypothesis property over path, body and query values; both calls refused; messages equal | COVERED |
| AC-3.1 | = AC-1.1 to AC-1.3 tests, AC-2.1's record for every gated member | GAP (B1) |
| AC-3.2 | = AC-1.4 tests | COVERED |
| AC-4.1 | synthetic records per arm and branch; D4 Match keys over the base registry | COVERED |
| AC-4.2 | exhaustive covered-or-allowed and stale check; synthetic three-defect table | COVERED |
| AC-5.1 | docstring and usage substrings (red before) | COVERED |
| AC-5.2 | map test per forge in `test/test_{github,gitlab}_wrapper_contract.py`; `test_llm_map_within_cap` | GAP (B2) |
| UB-1 | golden `update-issue`, `delete-remote-branch` cases; GitLab compatibility `delete-branch` | COVERED |
| UB-2 | `test_*_api_call.py` rows, both contracts (D5), AC-1.3's table equality | COVERED |
| UB-3 | `test/test_forge{,_gitlab}_support.py` argv; AC-1.4's argv through `main`; CI `forge`, `forge-gitlab` | COVERED |
| UB-4 | marker suites, family gate tests, D5's named edits only | COVERED |
| UB-5 | `test_standard_library_only`, `test_the_wrapper_imports_only_the_standard_library` | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 2 B); 14 COVERED, 3 GAP.
