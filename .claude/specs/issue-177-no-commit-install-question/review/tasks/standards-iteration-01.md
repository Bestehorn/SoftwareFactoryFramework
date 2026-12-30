# Standards review — issue #177, tasks iteration 01

### C1 — T9 leaves out two of `post-activity.md`'s close duties
Severity: C
Location: tasks.md § Close (the conductor), T9
Defect: T9 lists `run_checks.py`, the ledger rows, the push and the CI verdict. It does not list `post-activity.md`
item 4 (flag deviations between the docs and the implementation) or item 5 (clean `tmp/`). Both still bind through the
always-loaded rule. But this change's tests write into the scoped temp (`tmp_path`, `tmp_path_factory`), so following
T9 to the letter can leave `tmp/` non-empty, against CLAUDE.md's "post-work: … tmp/ empty".
Proposed-edit: in T9, after "every failure fixed in one pass;", insert "any deviation between the docs and the
implementation flagged, and `tmp/` emptied of what the task created (`post-activity.md` items 4 and 5);".

### C2 — the two green lists leave out two readers of files this change writes
Severity: C
Location: tasks.md § Wave 1 ("Green adds …") and § Wave 2 ("Readers of `prompts/setup-claude.txt` …")
Defect: Wave 2 says "Green adds the modules that read a file this wave changes", but its list leaves out
`test/test_setup_prompts_gitignore.py`. That module reads `## PART 3 — .gitignore` of `prompts/setup-claude.txt`
(`GitignoreSection.load`), which is the Part that Rule 8 and D4 draw their kept and left-out lines from, and which
UB-1 keeps unchanged. Wave 1's green leaves out `test/cdk/test_boundaries.py`. Its
`test_the_shipped_code_imports_no_cdk_or_aws_package` parses every `.py` file under `src/payload` (`SHIPPED_TREES`),
so it reads the new `install_mode.py`. CI runs both in T9. Locally, the conductor skips them if it follows the list as
written (`post-activity.md` item 1: the affected tests).
Proposed-edit: in Wave 1, replace "Green adds `test/test_mypy_baseline.py` and `test/test_layout.py`." with "Green
adds `test/test_mypy_baseline.py`, `test/test_layout.py` and `test/cdk/test_boundaries.py`.". In Wave 2, replace
"`test/test_setup_prompts_{github_wrapper,gitlab_wrapper,hook_interpreter}.py`" with
"`test/test_setup_prompts_{github_wrapper,gitlab_wrapper,hook_interpreter,gitignore}.py`".

### C3 — no task routes the `#172` residual of the requirements
Severity: C
Location: tasks.md § Close, T9; requirements.md § Residuals (the second bullet)
Defect: T9 routes both design § Residuals bullets and the `AGENTS.md` bullet of the requirements to the ledger.
Requirements § Residuals' disclosure bullet ("not in this ask; for #172") has no routing step in any task. That leaves
the "extend an existing issue" branch of `issue-filing-discipline.md` unperformed. Issues 91 and 92 had verify tasks
(T11, T10) that post their residuals as an issue note.
Proposed-edit: in T9, after "which names its row,", insert "the disclosure bullet of requirements § Residuals posted
as one note on #172 through `scripts/github_wrapper.py` where #172 does not already hold it,".

CLEAN
