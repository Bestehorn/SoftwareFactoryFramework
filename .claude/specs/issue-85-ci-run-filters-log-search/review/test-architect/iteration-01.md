# Test architect — design review, iteration 01

### A1 — The GitHub step-attribution property's reference contradicts D7's cursor
Severity: A
Location: design.md § Correctness Properties, AC-3.4
Defect: The reference ignores line order while D7's cursor never moves back: steps 1 (10:00:00-10:00:20) and 2 (10:00:21-10:00:30), lines at 10:00:25 then 10:00:15 give D7 step 2 then none, the reference step 2 then step 1.
Material-because: AC-3.4 (a hit's step): D7 and its oracle cannot both hold, so it cannot be implemented as written.
Proposed-edit: replace "Property: GitHub attribution against a reference that gives each second the first step in `number` order whose `completed_at` is null or at least it, when its `started_at` is at most it" with "Property: over log lines whose timestamps do not decrease (a job log's order), GitHub attribution against a reference that gives a timestamped line of second t the first step, in `number` order among the steps with a readable `started_at`, whose `completed_at` is null or at least t, when its `started_at` is at most t, and a line without a timestamp the previous line's step".

### B1 — No test prints the vocabulary names the forges spell differently
Severity: B
Location: design.md § Correctness Properties, AC-2.2
Defect: AC-2.3's case checks only the value sent; printed `status`/`event` are checked only on AC-5.2's one run, so a GitLab row printing `canceled`, `pending`, `running` or `merge_request_event`, or a GitHub run not `completed`, passes every listed test.
Material-because: AC-2.2 ("status and event values in the vocabulary") is untested where the two forges differ.
Proposed-edit: append to AC-2.2's entry: "Example, both, parametrised over every row of D3's two tables with a value on the forge: a run item carrying the forge's value (GitHub: a conclusion name, `startup_failure` included, as `status` `completed` with that `conclusion`; any other name as `status` with `conclusion` null) prints the vocabulary name in `status` or `event`."

### B2 — The cross-forge key comparison never reaches an `unretrievable` entry
Severity: B
Location: design.md § Correctness Properties, AC-5.2
Defect: The equivalent fakes read every log, so `unretrievable` is `[]` on both forges and "keys equal at every level" compares none of its entries.
Material-because: AC-2.2 (the same keys on both forges) is untested for the `unretrievable` entries' keys.
Proposed-edit: in AC-5.2 replace "(one run, its two jobs, the failing one's log holding a step `run_tests` with one failing line)" with "(one run, its three jobs: the failing one's log holding a step `run_tests` with one failing line, and one whose log answers 404)" and append "; `hits` and `unretrievable` hold one entry each on both forges, and the exit codes are equal".

### B3 — The usage-text oracle passes on the base docstrings for the codes and shared options
Severity: B
Location: design.md § Correctness Properties, AC-7.2
Defect: Both base module docstrings already name the codes 0, 1, 2 and 10, and `github_wrapper.py`'s also `--limit` and `--failed-only`, so a docstring-wide search for them cannot fail once `ci runs` and `ci grep` appear.
Material-because: AC-7.2 ("list the two verbs with their options and exit codes") is not falsifiable for those options and codes.
Proposed-edit: replace AC-7.2's entry with "AC-7.2 — example, both: the docstring holds a `ci runs` and a `ci grep` usage entry (from the line naming the verb to the next usage line); each names every option string its parser holds (walked from the parser), and the two name the exit codes 0, 1, 2, 5 and 10; neither entry is in the base docstring, so the test fails on the base usage."

### B4 — UB-6's before-any-fix clause has no row
Severity: B
Location: design.md § Correctness Properties, UB-6
Defect: The rows pin only the complete-log phrases; "before changing anything" (Step F) and "BEFORE changing anything" (the `git-push.md` bullet, both orchestrators' PR step 6) sit in the sentences D9 rewrites and no row pins them.
Material-because: UB-6 ("every failure enumerated before any fix") is not protected.
Proposed-edit: append to UB-6's entry: "and rows for each site's before-any-fix clause: Step F `before changing anything`; the `git-push.md` bullet and both orchestrators' PR section `BEFORE changing anything`."

### C1 — AC-7.1's rows disagree with D9 at three sites
Severity: C
Location: design.md § Correctness Properties, AC-7.1
Defect: D9 adds no `ci grep` to the Rung 0 copies or MERGE_CLEANUP step 4, and `ci runs` without `--sha` to the Subcommands paragraphs.
Proposed-edit: replace "at each D9 site" with "as D9 names them: both verbs at Step F, the `git-push.md` bullet and both PR sections; `ci runs --sha` at both MERGE_CLEANUP sections and Rung 0 copies; `ci runs` and `ci grep` in both Subcommands paragraphs".

### C2 — Order and scope fixtures must differ from a sort and a full match
Severity: C
Location: design.md § Correctness Properties, AC-3.2, AC-3.5
Defect: Ascending run ids, jobs listed in id or name order, or a scope equal to a whole name let a sorting or full-match implementation pass.
Proposed-edit: append to AC-3.5's example "run ids given out of numeric order, jobs listed in neither id nor name order", and to AC-3.2's "`--job` and `--step` values matching only part of a name".

### C3 — `search_lines` is tested but not declared
Severity: C
Location: design.md § D2
Defect: Testing Strategy and AC-3.1 call `search_lines`; D2's list of `_ci_contract.py` contents does not name it.
Proposed-edit: replace "the shared normalisation of D7 (`split_log`, `strip_ansi`)" with "the shared normalisation of D7 (`split_log`, `strip_ansi`) and the line matcher `search_lines`".

### C4 — AC-2.1's mapping row names no `main` case
Severity: C
Location: design.md § Acceptance Criteria Mapping, AC-2.1
Defect: AC-5.1 asks a `main` case on both fakes per criterion; the row names only parser and identity tests.
Proposed-edit: AC-2.1 row, Test: "`test_ci_contract.py` parser, identity and cross-forge tests; both modules' refusal cases".

## Coverage

GH `test_github_ci_group.py`, GL `test_gitlab_ci.py`, CC `test_ci_contract.py`, VI `test/test_wrapper_verb_instructions.py`.

| Criterion | Test | Status |
|---|---|---|
| AC-1.1 | GH, GL filter cases | COVERED |
| AC-1.2 | GH, GL two-page case | COVERED |
| AC-1.3 | GH, GL cut cases | COVERED |
| AC-1.4 | GH, GL row cases | COVERED |
| AC-1.5 | GH, GL empty cases | COVERED |
| AC-2.1 | CC parser and identity | COVERED |
| AC-2.2 | CC cross-forge | GAP (B1, B2) |
| AC-2.3 | GH, GL vocabulary cases | COVERED |
| AC-2.4 | GH, GL refusal and host-failure cases | COVERED |
| AC-3.1 | CC property; GH, GL selection cases | COVERED |
| AC-3.2 | GH, GL scope cases | COVERED |
| AC-3.3 | GH, GL fetch cases | COVERED |
| AC-3.4 | CC, GH, GL properties; GH, GL hit cases | GAP (A1) |
| AC-3.5 | CC property; GH, GL order cases | COVERED |
| AC-4.1 | CC parser; GH, GL bound cases | COVERED |
| AC-4.2 | GH, GL one case per bound | COVERED |
| AC-4.3 | GH, GL exit cases | COVERED |
| AC-4.4 | GH, GL exit cases | COVERED |
| AC-4.5 | GH, GL 404-between-two cases | COVERED |
| AC-4.6 | GH, GL exit cases with a bound met | COVERED |
| AC-5.1 | the GH, GL cases above | COVERED |
| AC-5.2 | CC parser and cross-forge | GAP (B2) |
| AC-6.1 | both `forge_ci_search.py`; jobs `forge`, `forge-gitlab` | COVERED |
| AC-7.1 | VI rows | COVERED |
| AC-7.2 | GH, GL usage tests | GAP (B3) |
| UB-1 | fork parity, both compat suites, unedited | COVERED |
| UB-2 | `wait-run` golden cases, `test_pipeline_wait_exit_codes` | COVERED |
| UB-3 | both wrappers' `call` suites | COVERED |
| UB-4 | both marker tests' `REFUSED_ARGV` rows | COVERED |
| UB-5 | `test_no_workflow_has_run`, `test_no_pipeline_has_run`, both `fetch_seed` | COVERED |
| UB-6 | VI rows | GAP (B4) |
| UB-7 | both standard-library scans | COVERED |

NOT-TEST-READY

NOT-CLEAN (1 A, 4 B)
