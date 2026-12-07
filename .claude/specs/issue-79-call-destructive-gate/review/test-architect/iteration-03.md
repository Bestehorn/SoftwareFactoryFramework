# Test architect — design review, iteration 03 (delta)

Delta reviewed: `review/delta-it2-it3-requirements.diff`, `review/delta-it2-it3-design.diff`, the fix sites of B-Q,
B-MAP and B-DUR, and the C/D batch.

## Findings

### C1 — AC-1.2 gives `--query` as the only base refusal, but `--file` is refused on the base too
Severity: C
Location: design.md § Correctness Properties, AC-1.2
Defect: My iteration 02 note "`--file` is closed: … so the base sends it" was wrong. `registry.encode`
(`_declared_values`, `KIND_ACCEPTS`) refuses a `pathlib.Path` given for a `Kind.SCALAR` attribute. `labels` of
`plan#update-an-issue` (`families/plan.py`) and `visibility` of `tenant-scale#update-a-project`
(`families/tenant_scale.py`) are both SCALAR (the `Param` default). So on the base, `--file labels=…` exits 2 with
nothing sent, and so does a non-scalar `-F` value such as `-F labels=["bug"]`. The refusal is the one the `ShapeCase`
`--file title=…`, kind `SCALAR`, of `src/payload/test/test_gitlab_api_call.py` asserts. This is no gap. The bullet now
asserts AC-2.1's record for every case, and the base's message (`plan#update-an-issue: 'labels' is declared scalar,
not a …Path`) lacks the quoted ID, the member list and D1's reason. Only the reason the bullet gives is incomplete.
Proposed-edit: replace "because on the base GitLab's `check_parameters` already refuses a body member given with
`--query`;" with "because on the base GitLab already refuses some of these calls before any request: `check_parameters`
refuses a body member given with `--query`, and `registry.encode` refuses a `--file` path or a non-scalar `-F` value
for a SCALAR member;".

## Closed from iteration 02

- B-Q (AC-1.2, AC-3.1): every AC-1.2 case now asserts AC-2.1's record (`json.dumps(id)`, the members given, D1's
  reason as a literal). On the base, `check_parameters` refuses `--query labels=…` with `plan#update-an-issue:
  "labels" given with --query is not documented; its path parameters: …`. That message has the ID unquoted, no
  `["labels"]` and no reason, so the case is red on the record. A `refuse_destructive` that ignores `--query` leaves
  that message in place and fails the case. The refusal can be reached: D2 places the step after `call_values`, whose
  `attribute_values` judges no name, and before `check_parameters`. AC-3.1 rests on these cases and on AC-2.1's
  per-entry record, so it is closed too.
- B-MAP (AC-5.2): the GitHub bullet must hold `workflow run` and `secret`, and the GitLab bullet `moves an issue` and
  neither of the others. On the base, neither bullet of `docs/forLLMConsumption.md` holds any of the three
  (`src/payload/scripts/github_api/` and `src/payload/scripts/gitlab_api/` bullets), so the test is red. Iteration 1's
  shared sentence fails the GitLab "neither" clause, and swapped classes fail both bullets. D6's wording holds each
  ("issue comment or workflow run", "writes a repository secret"; "moves an issue"), and `map_bullet` joins wrapped
  lines with one space.
- D1 (AC-1.3): the table equality reads the subcommands from AC-2.1's literal list.

## No new gap from the other changes

- E2E paragraph: it matches `test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py`. `delete_ephemeral` raises
  on any non-zero exit. `delete_leftover` counts as handled GitHub's exit 1 with `HTTP 404` (`NOT_FOUND_ANSWER`) and
  GitLab's `_already_handled` (`answered 404`, or `answered 400` with `ALREADY_MARKED`). An exit 2 reaches `_failure` on
  both paths, so a wrongful refusal fails the job.
- D1 `issue.FIELD_LABELS` (`commands/issue.py`): the tests write `labels` as a literal, never read from the table.
- D3: no test reads `gitlab_wrapper.PROJECT_PATH_SEPARATOR`. `test/forge_gitlab/ephemeral.py`,
  `test/forge_gitlab/forge_fixture.py` and `test/test_forge_gitlab_support.py` define their own.
- D4 `repos/remove-collaborator` (`/repos/{owner}/{repo}/collaborators/{username}`): no arm matches it, which agrees
  with AC-4.2's exhaustive check (no `ALLOWED` entry is needed).
- D6 adds "archives" to the GitHub bullet. It is outside AC-5.2's oracle words and is not needed to tell the classes
  apart.
- B-DUR (`LEFTOVER_AGE`): the change is to wording only. No oracle reads a duration.

## Coverage

| Criterion | Planned test | Status |
|---|---|---|
| AC-1.1 | new modules: Where IDs as literals, every path value, exit 2, nothing received, ERROR names ID | COVERED |
| AC-1.2 | each member alone and together over GitHub `-f`/`-F` and GitLab `--query`/`-f`/`-F`/`--file`, AC-2.1's record each | COVERED |
| AC-1.3 | D4 gate rows refused; table equals the literal union, subcommands from AC-2.1's list | COVERED |
| AC-1.4 | marker sent and refused cases, teardown and sweep argv on both forges, numeric id, non-root, unmarked | COVERED |
| AC-2.1 | per D1 entry: `json.dumps(id)`, members, reason and ending as literals | COVERED |
| AC-2.2 | Hypothesis property over path, body and query values; both calls refused; messages equal | COVERED |
| AC-3.1 | = AC-1.1 to AC-1.3 cases with AC-2.1's record for every gated member | COVERED |
| AC-3.2 | = AC-1.4 cases | COVERED |
| AC-4.1 | synthetic records per arm and branch; D4 Match keys over the base registry | COVERED |
| AC-4.2 | exhaustive covered-or-allowed and stale check; synthetic three-defect table | COVERED |
| AC-5.1 | docstring and usage substrings (red on the base) | COVERED |
| AC-5.2 | map test per forge: `DESTRUCTIVE_OPERATIONS` and each class's own words; `test_llm_map_within_cap` | COVERED |
| UB-1 | golden `update-issue`, `delete-remote-branch` cases; GitLab compatibility `delete-branch` | COVERED |
| UB-2 | `test_*_api_call.py` rows, both contracts (D5), AC-1.3's table equality | COVERED |
| UB-3 | `test/test_forge{,_gitlab}_support.py` argv; AC-1.4's argv through `main`; CI `forge`, `forge-gitlab` | COVERED |
| UB-4 | marker suites, family gate tests, D5's named edits only | COVERED |
| UB-5 | `test_standard_library_only`, `test_the_wrapper_imports_only_the_standard_library` | COVERED |

Verdict: TEST-READY — CLEAN (0 A, 0 B); 17 COVERED, 0 GAP.
