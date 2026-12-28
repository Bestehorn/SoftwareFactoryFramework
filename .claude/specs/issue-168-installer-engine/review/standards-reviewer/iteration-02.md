# Standards review — iteration 02 (delta fecdaf5..a2c6c0d)

- B1 — fixed. § Git calls "Process" now sends standard output and standard error each to a `tempfile.TemporaryFile`,
  read after `seek(0)` and never a pipe, citing `framework_update_check._run_listing`, `framework_update_issue.GitRunner`
  and issue-90 D5. D9's `GitRunner` bullet carries "`IsolatedGit` keeps its file-backed output streams."

### C1 — The logging pattern quotes the cited call without its level
Severity: C
Location: design.md § Existing patterns followed (results and reasons bullet); § Decisions D10
Defect: The bullet now cites the `__main__` block of `framework_update_check.py`, which calls
`logging.basicConfig(level=logging.INFO, format="%(message)s")`. The bullet quotes that call without
`level=logging.INFO`, which D10's "as ... does" includes. Copied as quoted, the call leaves the root logger at its
default WARNING level, so a reason logged at INFO is not printed.
Proposed-edit: in § Existing patterns followed, replace `logging.basicConfig(format="%(message)s")` with
`logging.basicConfig(level=logging.INFO, format="%(message)s")`.

### C2 — The git error format is attributed to a class that formats nothing
Severity: C
Location: design.md § Git calls (Process), the `GitCallError` sentence
Defect: `framework_update_issue.GitStepError` is a bare subclass of `UpdateIssueError` with only a docstring. The
message that names the step, git's exit status and git's folded standard error is built by
`framework_update_issue.GitRunner.check` (`f"{step} exited {result.returncode}: {result.errors}"`).
Proposed-edit: replace "as `framework_update_issue.GitStepError` and `framework_update_check._listing` do" with "as
`framework_update_issue.GitRunner.check` and `framework_update_check._listing` do".

CLEAN
