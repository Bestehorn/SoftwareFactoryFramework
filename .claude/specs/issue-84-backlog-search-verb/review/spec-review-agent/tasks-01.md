# Spec review — issue #84 — tasks iteration 01 (spec lens, eb66ed0)

Author-flagged items:
- **The ledger rows in wave 3: sound.** 3.4 is the only task that writes `docs/findings-ledger.md`. It reads nothing a wave-3 task writes, and it is committed before the push, as `issue-filing-discipline.md` § The findings ledger requires. Both rows are owed: design § Residuals, and `review/review-latest.md` iteration 1 (standards C7 → ledger row). Its `Validates:` line is C1.
- **No wave-3 red run: sound, but for a reason other than the one tasks.md gives.**
  - 3.2 needs nothing a wave-3 IMPL writes: GitLab's `push_branch` already exists and the verb lands in 2.7. Its red therefore cannot be taken.
  - 3.1 stops in its fixture on the absent `push_branch`.
  - The push gate accepts a green capture whose `# tasks:` line names each id (`gate_tdd.py` `_judge_push`).
  - `.claude/specs/issue-10-forge-integration-tests/tasks.md` "Runs" declared its forge modules on the layout-test captures in the same way.
  - The stated reason is C2.
- **No coverage table in tasks.md: sound.** `spec-phase-tasks.md` gives `tasks.md` no table; the table belongs to the test-architect lane. Every AC from AC-1.1 to AC-7.4 and every UB from UB-1 to UB-5 is in a TEST task's `Validates:`. UB-2 and UB-5 are in F.2 only, which is a TEST task.

### C1 — 3.4's `Validates:` line meets the phase rule's "validates nothing" deletion
Severity: C
Location: tasks.md § Wave 3, task 3.4 `Validates:`
Defect: `spec-phase-tasks.md` "Traceability" deletes a task that validates nothing. 3.4 names no criterion, and the source it cites, design § Residuals, owes only the first of its two rows. F.3, by contrast, cites the rule that owes it (`post-activity.md`).
Proposed-edit: replace "Validates: none by criterion (design § Residuals)" with "Validates: none by criterion (`issue-filing-discipline.md` § The findings ledger: rows committed in the change they came from; design § Residuals; standards C7)".

### C2 — Wave 3's stated reason for having no red capture is inaccurate
Severity: C
Location: tasks.md § Wave 3, the run note
Defect: "The cases run only in F.1's jobs" does not hold, for two reasons:
- Both test credentials exist in the main working tree (`credentials/github-sff-testing-pat.txt`, `credentials/gitlab-sff-testing-pat.txt`). `test/forge/ephemeral.py` `find_test_credential` reads them from there for a linked worktree.
- `docs/forge-suite.md` § "Running the suite locally" documents the local run.

The parenthetical "(on the base each fails at once on the verb's argparse exit 2, an assertion)" does not hold for 3.1 either: on the base, 3.1's module fixture stops on the absent `push_branch` before any search.
Proposed-edit: replace "No red capture: the cases run only in F.1's jobs, which are their verdict (on the base each fails at once on the verb's argparse exit 2, an assertion); one green capture declares 3.1 to 3.4." with "No red capture: the verb lands in wave 2, so 3.2's cases cannot fail before wave 3's IMPL, and 3.1's stop in its fixture on the absent `push_branch`; F.1's jobs are the cases' verdict; one green capture declares 3.1 to 3.4."

### C3 — The literal-oracle rule contradicts the docstring test of 2.1 and 2.2
Severity: C
Location: tasks.md § Rules for every task, first bullet; tasks 2.1 and 2.2 (D9's docstring test)
Defect: The rule says option strings are the test's own literals, never read from the module under test. 2.1 follows D9 instead: the entry names "every option string of the verb's parser", and the test reads those strings from the parser under test. 2.2 says "D9's docstring test" too. An implementer has two readings to choose between.
Proposed-edit: append to the first rule: "D9's docstring test is the one exception: it compares the entry with the option strings of the verb's parser, as D9 states."

### C4 — Wave 2's green run omits a suite that reads `gitlab_wrapper.py`
Severity: C
Location: tasks.md § Wave 2, the run note
Defect: 2.8 edits `src/payload/scripts/gitlab_wrapper.py`. `test/test_wrapper_verb_instructions.py` reads that file whole: `GITLAB_WRAPPER_FILE`, with the ABSENT row "#15 builds them". The green list names the docstring readers but not VI.
Proposed-edit: in Wave 2's green list, replace "`test/test_gitlab_wrapper_coverage.py` and `test/test_mypy_baseline.py`" with "`test/test_gitlab_wrapper_coverage.py`, VI and `test/test_mypy_baseline.py`".

CLEAN
