# DevOps / IaC review — design iteration 03 (issue #85), delta of 916368a..HEAD

## Iteration-2 findings at their fix sites

- C1 — resolved. design.md § Residuals, second line, now reads exactly as proposed: one findings-ledger row records
  git-push.md's interim route and, after the promotion, `ci runs --sha` in both files.
- C2 — resolved. design.md § D9, fourth bullet, adds "(`runner=(none)` for an empty name, `labels=-` for none)". It
  matches `NO_RUNNER = "(none)"`, `NO_LABELS = "-"` and `_runner_suffix` (`runner_name or NO_RUNNER`, labels joined
  by `,` else `NO_LABELS`) in both the product `src/payload/scripts/github_api/commands/ci.py` and the installed
  `scripts/github_api/commands/ci.py`. So the restated Rung 0 text names output the installed wrapper prints today.
- C3 — resolved through spec B1's edit. requirements.md § AC-4.2 now confines the runs bound to "no request for a run
  beyond it" and the other bounds to "no further request". D6 step 1 ("no request is sent for a run past the bound")
  and the AC-4.2 correctness entry ("no jobs request is sent for a run past the bound") follow it.

## Delta checks with no defect

- None of the changed lines touches CI configuration, the `forge`/`forge-gitlab` jobs, `config/toolchain.json`, a
  deploy path or a runtime surface outside the verb. `E2E` and `Operability` were passed earlier, and nothing in the
  delta changes them.
- The ledger row the Residuals line names is written with `memory_compile.py ledger add` in this change
  (`issue-filing-discipline.md`). That adds no CI step and no hand edit to a toolchain file.
- The AC-7.1 entry's rows (`ci runs --sha` and `ci grep` at Step F, the bullet and both PR sections) match D9's
  first three bullets as written.

## Findings

### D1 — "alone" in D6 step 5's cut sentence can be read to drop `--max-runs`
Severity: D
Location: design.md § D6 step 5, last sentence
Defect: "`"--max-runs"` from step 1, then the bounds met at the stopping check …, or `"--max-hits"` alone when the stop
is inside a log" can be read with "alone" excluding `--max-runs`. The AC-4.2 entry's `["--max-runs", "--max-hits"]`
case settles it, so this is wording only.
Proposed-edit: replace "then the bounds met at the stopping check in the order checked, or `"--max-hits"` alone when
the stop is inside a log" with "followed by either the bounds met at the stopping check, in the order checked, or,
when the stop is inside a log, `"--max-hits"` only".

CLEAN
