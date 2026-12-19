# Test architect — design review, iteration 03 (delta, 916368a..72e0667)

## Iteration-2 findings at their fix sites

- B1 — resolved. AC-4.2 now separates the run bound ("no request for a run beyond it") from the other bounds ("no
  further request"); D6 step 1 states that the selected runs are still searched under the other bounds; the AC-4.2
  entry adds "for `--max-runs` no jobs request is sent for a run past the bound (D6 step 1)". The oracle can fail:
  three runs (or three ids given) with `--max-runs 2` fail on any jobs request naming the third, and an
  implementation that stops after the selection fails "the hits so far are printed" and the two-bound case. D6 sends
  no per-run request but the jobs listing (step 2), and a log request needs a listed job, so "no jobs request" covers
  every request AC-4.2 forbids for that run.
- C1 — resolved (AC-7.2 walks the parser's option strings "but `-h` and `--help`").
- C2 — resolved (AC-7.1 rows: `ci runs --sha` and `ci grep` at Step F, the `git-push.md` bullet and both PR
  sections, matching D9).
- D1 — resolved (D6 step 5 "one of these three bounds").
- D2 — resolved (AC-3.4 reference "(none for the first line)", matching D7).
- The D9 suffixes match `ci.py` `_runner_suffix` (`NO_RUNNER = "(none)"`, `NO_LABELS = "-"`). The D7 options grammar
  matches gitlab-org/gitlab `lib/gitlab/regex.rb` `logs_section_options_regex`
  (`/(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?/`).

## Findings

### C1 — D6 step 5's "or `"--max-hits"` alone" reads as dropping `"--max-runs"` from the cut
Severity: C
Location: design.md § D6 step 5
Defect: "`"--max-runs"` from step 1, then the bounds met at the stopping check in the order checked, or `"--max-hits"`
alone when the stop is inside a log" also parses as a cut of `["--max-hits"]` alone after an inside-log stop, which
contradicts the AC-4.2 two-bound case `["--max-runs", "--max-hits"]` when that case's hit bound is met inside a log.
Proposed-edit: replace "`cut` names every bound that stopped the search: `"--max-runs"` from step 1, then the bounds
met at the stopping check in the order checked, or `"--max-hits"` alone when the stop is inside a log." with "`cut`
names every bound that stopped the search, in this order: `"--max-runs"` when step 1 met it; then the bounds met at
the stopping check, in the order checked, or `"--max-hits"` when the stop is inside a log."

### C2 — No AC-3.4 case draws the section options the D7 change restates
Severity: C
Location: design.md § Correctness Properties, AC-3.4 (contradicted by the changed D7 line "optionally
`[\w+=\w+(, ?\w+=\w+)*]` ... the space optional")
Defect: "for generated nested markers" does not say the generated markers carry options, so a parser that requires
the space after the comma, or reads no options, passes the property while leaving `section_start:...[a=b,c=d]` text
unremoved and its section unpushed.
Proposed-edit: replace "for generated nested markers, GitLab attribution equals a reference stack" with "for
generated nested markers, some carrying options with and some without a space after a comma, GitLab attribution
equals a reference stack".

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
| AC-4.2 | GH, GL one case per bound (`--max-runs`: no jobs request past the bound), two-bound case | COVERED |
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

TEST-READY

CLEAN
