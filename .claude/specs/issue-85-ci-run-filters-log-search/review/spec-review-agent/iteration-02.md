# Spec review — issue #85 — design iteration 02 (spec lens, delta of 916368a)

## Iteration-1 findings at their fix sites

- B1 — resolved. D9 names `ci runs --sha` only in `prompts/setup-kiro.txt`'s Rung 0 copy. AC-7.1 names that copy and the AC-7.1 rows match it. design.md § Residuals holds `docs/ci-capacity-ladder.md` back beside `.claude/commands/git-push.md`, and neither file is in `config/toolchain.json`. The restated suffix wording matches what both the installed and the product `ci.py` `_runner_suffix` / `_job_line` print.
- B2 — resolved at D6 step 5, D8, the forge case, AC-4.2 and AC-4.6. The fix leaves two gaps, B1 and C1 below.
- C1 resolved (glossary "Bound"). C2 resolved (D4 `--max-jobs`, D6 step 5). C3 resolved (AC-1.2). C4 resolved (D5, Residuals). C5 resolved (`prompts.md`). C6 resolved: the AC-3.4 property's ordering constraint now makes its reference agree with D7's cursor. C7 resolved (AC-5.1 in both artefacts). D1 resolved (D2). D2 resolved: the three module names match the `config/toolchain.json` `not_installed` patterns `src/payload/test/test_github_api_*.py` and `test_gitlab_api_*.py`.

## Findings

### B1 — AC-4.2's "send no further request" contradicts the `--max-runs` path and AC-4.2's own two-bound case
Severity: B
Location: requirements.md § AC-4.2; design.md § D6 steps 1 and 5; design.md § Correctness Properties AC-4.2
Defect: AC-4.2 forbids any further request once a bound is reached, but there are three problems. (1) D6 step 1 reaches `--max-runs` at the run selection (the listing's extra row, or more run ids than the bound) and then still requests the selected runs' jobs and logs. (2) The iteration-1 B2 fix added the AC-4.2 case `["--max-runs", "--max-hits"]`, which can only be reached through requests sent after `--max-runs` was met. (3) That fix's oracle, "the recorded requests end where D6 step 5 stops", has no stop for `--max-runs`, because step 5 never checks it.
Material-because: AC-4.2. The criterion is contradicted by its design and by its own test case. Read as written, the default `ci grep PATTERN` on a repository with two or more runs reaches `--max-runs` 1 at selection, sends no jobs request, prints no hit and exits 10 (wrong-behaviour).
Proposed-edit: in requirements.md AC-4.2, replace "WHEN a bound is reached, THE log-search verb SHALL send no further request, print the hits found so far, and state the cut." with "WHEN the runs bound is reached, THE log-search verb SHALL send no request for a run beyond it; WHEN another bound is reached, it SHALL send no further request; either way it SHALL print the hits found so far and state the cut." In design.md § Correctness Properties AC-4.2, replace "the recorded requests end where D6 step 5 stops" with "the recorded requests end where D6 step 5 stops, and for `--max-runs` no jobs request is sent for a run past the bound (D6 step 1)".

### C1 — Which bounds a stop inside a log names is not fixed
Severity: C
Location: design.md § D6 step 5
Defect: The design names `--max-hits` for a stop inside a log, but the same paragraph says "`cut` names every bound met". It does not say whether a `--max-jobs` or `--max-bytes` bound already met at that moment is also named. At a check before a request, the same state names every met bound in checked order. Two conforming implementations therefore print different `cut` lists for one input.
Proposed-edit: replace "`cut` names every bound met, in the order met and, at one check, in the order checked." with "`cut` names every bound that stopped the search: `"--max-runs"` from step 1, then the bounds met at the stopping check in the order checked, or `"--max-hits"` alone when the stop is inside a log."

NOT-CLEAN (0 A, 1 B)
