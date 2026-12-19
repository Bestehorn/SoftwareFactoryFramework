# Spec review — issue #85 — design iteration 03 (spec lens, delta 916368a..HEAD)

## Iteration-2 findings at their fix sites

- B1 — resolved. requirements.md AC-4.2 now carries the proposed text: no request for a run past the runs bound, and no further request for any other bound. D6 step 1 states the same thing ("no request is sent for a run past the bound, and the selected runs are searched under the other bounds"). The AC-4.2 correctness entry now gives `--max-runs` its own oracle (no jobs request for a run past the bound, D6 step 1). The two-bound case `["--max-runs", "--max-hits"]` can now be reached under the criterion as written.
- C1 — resolved. D6 step 5 says which bounds `cut` names at each kind of stop, and D8 refers to it ("the bounds D6 step 5 names").

Other changed lines checked, no defect:
- D9's suffix wording matches the product `ci.py` `_runner_suffix` (`NO_RUNNER = "(none)"`, `NO_LABELS = "-"`) and `_job_line` (`[steps=<n>]`).
- The AC-3.4 entry's "none for the first line" matches D7's GitHub attribution bullet.
- The AC-7.1 entry's rows match D9 site by site.
- The AC-7.2 entry's exclusion of `-h`/`--help` is consistent with D4. No parser in `src/payload/scripts` uses `parents=`, so a verb's parser holds only D4's options and help.
- The Residuals ledger line matches the iteration-2 devops C1 disposition.

## Findings

### C1 — D7's section-options fragment reads as a character class
Severity: C
Location: design.md § D7, GitLab section markers
Defect: The changed text writes the options as `[\w+=\w+(, ?\w+=\w+)*]`. Its `\w+` tokens make it read as a regular expression, and in a regular expression the unescaped brackets are a character class that matches one character. The source, `logs_section_options_regex` in gitlab-org/gitlab `lib/gitlab/regex.rb`, is `/(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?/`, with literal brackets. Copied as written, the pattern leaves `section_start:<n>:<name>[collapsed=true]` unmatched, so that section's lines are attributed wrongly (AC-3.4).
Proposed-edit: replace "optionally `[\w+=\w+(, ?\w+=\w+)*]`" with "optionally `\[\w+=\w+(, ?\w+=\w+)*\]`".

### D1 — "alone" in D6 step 5 can be read as dropping `--max-runs`
Severity: D
Location: design.md § D6 step 5
Defect: In "`"--max-runs"` from step 1, then the bounds met at the stopping check in the order checked, or `"--max-hits"` alone when the stop is inside a log", the word "alone" can be read as making the whole cut `["--max-hits"]`. The sentence's head ("every bound that stopped the search") and the glossary "Cut" rule that reading out.
Proposed-edit: replace "`"--max-runs"` from step 1, then the bounds met at the stopping check in the order checked, or `"--max-hits"` alone when the stop is inside a log." with "`"--max-runs"` when step 1 met it, followed by the bounds met at the stopping check in the order checked or, for a stop inside a log, by `"--max-hits"` and no other."

CLEAN
