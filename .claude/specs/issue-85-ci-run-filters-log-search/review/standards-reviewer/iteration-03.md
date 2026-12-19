# Standards review — design iteration 03 (issue #85), delta of 72e0667 over 916368a

## Iteration-2 findings at their fix sites

- C1 — resolved. My proposed edit was not used. The conductor took spec B1's edit instead, and it settles the same
  point. requirements.md AC-4.2 now gives the runs bound its own clause ("send no request for a run beyond it") apart
  from the other bounds. design.md § D6 step 1 adds "no request is sent for a run past the bound, and the selected runs
  are searched under the other bounds". The two texts agree, and AC-3.1's default (the newest run is searched) holds.

## Changed regions

No A or B. Checks made against the project's rules and the code on the changed lines:

- AC-4.2 puts two WHEN clauses in one criterion. AC-1.3 and AC-2.3 of the same requirements.md already do this. In
  `.claude/` only `proportionality.md` and `docs/issue-draft-template.md` mention EARS, and neither limits a criterion
  to one trigger. The restatement adds no requirement (scope freeze, `proportionality.md`).
- D9 Rung 0 suffixes: `ci.py` defines `NO_RUNNER = "(none)"` and `NO_LABELS = "-"`, and `_runner_suffix` renders
  them as `runner=(none)` and `labels=-`. `_job_line` appends `[steps=<n>]` under `--show-steps`, before the runner
  suffix. The cited symbols exist and match the text.
- D8 now refers to D6 step 5 and no longer restates the cut rule, so the rule is written in one place.
- The AC-3.4 entry's "(none for the first line)" matches D7's GitHub bullet "(none for the first line)". The AC-7.1
  entry matches D9's bullets: Step F, the `git-push.md` bullet and PR step 6 get `ci runs --sha` and `ci grep`, and
  MERGE_CLEANUP step 4 gets `ci runs --sha`. The AC-7.2 entry leaves out `-h` and `--help`. That agrees with D9's
  "every option of D4", because D4 names neither.
- Residuals: `config/toolchain.json` has no entry for `.claude/commands/git-push.md` or `docs/ci-capacity-ladder.md`,
  as the line says. The row is one findings-ledger row that points at two deferred edits, which is what
  `issue-filing-discipline.md` § The findings ledger allows.
- The changed lines carry no line numbers or measurements (`proportionality.md` § Specs state behaviour). The D7
  options grammar cites its source by symbol (`logs_section_options_regex`).

### C1 — D6 step 5's "or `"--max-hits"` alone" can be read as dropping `"--max-runs"` from the cut
Severity: C
Location: design.md § D6 step 5 (the `cut` sentence); § Testing Strategy AC-4.2 (the two-bound case)
Defect: The sentence says `cut` names `"--max-runs"` from step 1, "then the bounds met at the stopping check ..., or
`"--max-hits"` alone when the stop is inside a log". "Alone" can be read as the whole cut. On that reading, a stop
inside a log after `--max-runs` was met gives `["--max-hits"]`, which contradicts "names every bound that stopped the
search". It would also contradict the two-bound case `["--max-runs", "--max-hits"]` whenever that case's hits stop
falls inside a log.
Proposed-edit: replace "then the bounds met at the stopping check in the order checked, or `"--max-hits"` alone when
the stop is inside a log" with "then `"--max-hits"` when the stop is inside a log, else the bounds met at the stopping
check in the order checked".

CLEAN
