# Test architect — design review, iteration 02 (delta, 916368a)

## Iteration-1 findings at their fix sites

- A1 — resolved. On the restricted domain the reference and D7 agree: with line seconds not decreasing, the cursor
  rests on the first step whose `completed_at` is null or at least t (every step it passed completed before an
  earlier line), and with step times not decreasing in `number` order that step is also the first step holding t.
- B1 — resolved (AC-2.2 entry, parametrised over D3's rows, `startup_failure` included).
- B2 — resolved (AC-5.2: three jobs, one answering 404; one hit, one unretrievable entry, equal exits).
- B3 — resolved (AC-7.2 scoped to the new usage entries, fails on the base docstring); see C1 below.
- B4 — resolved. The pinned clauses exist at every site: `prompts/setup-kiro.txt` Step F "before changing
  anything", `prompts/setup-claude.txt` "One CI run per fix batch" bullet and both orchestrators' PR step 6 "BEFORE
  changing anything", so each row passes on the base and fails if D9's rewrite drops the clause.
- C1 to C4 — resolved (AC-7.1 rows as D9 names them; AC-3.2/AC-3.5 fixture constraints; `search_lines` in D2;
  AC-2.1 mapping row).
- The B7 names match `config/toolchain.json` `not_installed` (`src/payload/test/test_github_api_*.py`,
  `src/payload/test/test_gitlab_api_*.py`), and no file of those names exists yet.

## Findings

### B1 — AC-4.2's "no further request" is contradicted by the run bound, and its oracle names no stop for it
Severity: B
Location: requirements.md § AC-4.2; design.md § Correctness Properties, AC-4.2
Defect: D6 step 1 meets `--max-runs` when it selects the runs, and steps 2 and 3 then send the selected runs' job and
log requests, which the revision's two-bound case records (`["--max-runs", "--max-hits"]`, the cut "in the order
met"); AC-4.2 forbids any request once a bound is reached, and the oracle "the recorded requests end where D6 step 5
stops" has no stop for `--max-runs`, which step 5 does not check.
Material-because: AC-4.2 — the `--max-runs` case and the two-bound case assert requests after a reached bound, so
they cannot pass against AC-4.2 as worded, and the `--max-runs` case's oracle is not derivable from the step it
cites.
Proposed-edit: requirements.md AC-4.2 → "WHEN a bound is reached, THE log-search verb SHALL send no request for a
run past the run bound and, once any other bound is reached, no further request; it SHALL print the hits found so far
and state the cut." design.md AC-4.2 entry: replace "the recorded requests end where D6 step 5 stops" with "the
recorded requests end where D6 step 5 stops, and for `--max-runs` no request names a run past the first `--max-runs`
selected (D6 step 1)".

### C1 — AC-7.2's walked option strings include argparse's help option
Severity: C
Location: design.md § Correctness Properties, AC-7.2
Defect: A walk of a subparser's `_actions` (as `test_github_wrapper_compat.py` `_option_strings` does) yields `-h`
and `--help`, which D9's usage lines ("every option of D4") do not name, so the literal oracle fails on a correct
docstring.
Proposed-edit: replace "each names every option string its parser holds (walked from the parser)" with "each names
every option string its parser holds but `-h` and `--help` (walked from the parser)".

### C2 — AC-7.1's "both verbs" does not pin the `--sha` filter where D9 names it
Severity: C
Location: design.md § Correctness Properties, AC-7.1
Defect: D9 names `ci runs --sha` at Step F, the `git-push.md` bullet and PR step 6, and AC-7.1 requires the verb
"with that filter"; a `ci runs` row passes a site that drops `--sha`.
Proposed-edit: replace "both verbs at Step F, the `git-push.md` bullet and both PR sections" with "`ci runs --sha`
and `ci grep` at Step F, the `git-push.md` bullet and both PR sections".

### D1 — D6 step 5's "a bound is met" reads as including the run bound met at step 1
Severity: D
Location: design.md § D6 step 5
Proposed-edit: replace "the search stops with a cut when a bound is met, checked in this order:" with "the search
stops with a cut when one of these three bounds is met, checked in this order:".

### D2 — The AC-3.4 reference omits D7's first-line case
Severity: D
Location: design.md § Correctness Properties, AC-3.4
Proposed-edit: replace "and a line without a timestamp the previous line's step;" with "and a line without a
timestamp the previous line's step (none for the first line);".

## Coverage

GH `test_github_api_ci_group.py`, GL `test_gitlab_api_ci.py`, CC `test_github_api_ci_contract.py`, VI
`test/test_wrapper_verb_instructions.py`.

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH, GL filter cases | COVERED |
| AC-1.2 | GH, GL two-page case | COVERED |
| AC-1.3 | GH, GL cut cases | COVERED |
| AC-1.4 | GH, GL row cases | COVERED |
| AC-1.5 | GH, GL empty cases | COVERED |
| AC-2.1 | CC parser, identity, cross-forge; GH, GL refusal cases | COVERED |
| AC-2.2 | CC cross-forge; GH, GL vocabulary print cases | COVERED |
| AC-2.3 | GH, GL vocabulary cases | COVERED |
| AC-2.4 | GH, GL refusal and host-failure cases | COVERED |
| AC-3.1 | CC property; GH, GL selection cases | COVERED |
| AC-3.2 | GH, GL scope cases | COVERED |
| AC-3.3 | GH, GL fetch cases | COVERED |
| AC-3.4 | CC, GH, GL properties; GH, GL hit cases | COVERED |
| AC-3.5 | CC property; GH, GL order cases | COVERED |
| AC-4.1 | CC parser; GH, GL bound cases | COVERED |
| AC-4.2 | GH, GL one case per bound, two-bound case | GAP (B1) |
| AC-4.3 | GH, GL exit cases | COVERED |
| AC-4.4 | GH, GL exit cases | COVERED |
| AC-4.5 | GH, GL 404-between-two cases | COVERED |
| AC-4.6 | GH, GL exit cases with a bound met | COVERED |
| AC-5.1 | the GH, GL cases above | COVERED |
| AC-5.2 | CC parser and cross-forge (three jobs) | COVERED |
| AC-6.1 | both `forge_ci_search.py`; jobs `forge`, `forge-gitlab` | COVERED |
| AC-7.1 | VI rows | COVERED |
| AC-7.2 | GH, GL usage tests | COVERED |
| UB-1 | fork parity, both compat suites, unedited | COVERED |
| UB-2 | `wait-run` golden cases, `test_pipeline_wait_exit_codes` | COVERED |
| UB-3 | both wrappers' `call` suites | COVERED |
| UB-4 | both marker tests' `REFUSED_ARGV` rows | COVERED |
| UB-5 | `test_no_workflow_has_run`, `test_no_pipeline_has_run`, both `fetch_seed` | COVERED |
| UB-6 | VI complete-log and before-any-fix rows | COVERED |
| UB-7 | both standard-library scans | COVERED |

NOT-TEST-READY

NOT-CLEAN (0 A, 1 B)
