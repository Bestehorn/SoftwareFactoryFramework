# Spec review iteration 01: issue-167-keeper-update-check (tier S, combined pass)

### B1: the content of the AC-5 `update` line is untested, so the time can be dropped while every test stays green
Severity: B
Location: change.md § Tests, AC-5 row
Defect: The row asserts only that one `update` line follows the project's line. No unit row or E2E step asserts that the line names the directory, the step, the exit status or the time. The E2E checks only `in-progress <tag>`, so a renderer that writes `update: <line>` passes every named test.
Material-because: issue #167 AC-5 requires "the output line and its time" in `fleet.py status`, and change.md AC-5 restates it. Neither is tested.
Evidence: change.md § Acceptance criteria AC-5; § Tests AC-5 and E2E (2); `commands/status.py` `StatusReport.lines`, `project_shown`.
Proposed-edit: in the AC-5 row replace "plain `status` writes one `update` line after that project's line," with "plain `status` writes one `update` line after that project's line naming its directory, line, step, exit status and time,".

### C1: no outcome is stated for a project the time limit leaves without a step
Severity: C
Location: change.md § AC-3; § Tests AC-3 ("the clock past the limit during the first of two projects ... each outcome as stated")
Defect: AC-3 says that no step starts once the limit is spent or `tick.expired` is set. Neither AC-3 nor AC-5 says whether that project then has an outcome, so the test row's "as stated" has nothing to assert for the second project.
Evidence: change.md AC-1 ("any other entry gets no process and no outcome"); AC-5 ("null for an entry not served that tick").
Proposed-edit: append to the AC-3 sentence that ends "or `tick.expired` is set": "; a project left without a step has no outcome".

### C2: the members of `update_check` have no names, yet two test tasks written in parallel both read them
Severity: C
Location: change.md § AC-5
Defect: AC-5 lists what the outcome holds but names no snapshot member. Both the unit row and E2E (1) ("`update_check` is the off line with 13") read members. The test tasks of a wave are dispatched together, so the two authors can each pick different names, and then no single implementation satisfies both.
Evidence: `stage.py` `FIELD_DIRECTORY` to `FIELD_REASON` (every existing member has a named constant); `.claude/rules/parallel-by-default.md` "Implementation waves".
Proposed-edit: AC-5 reads "as `ProjectEntry.update_check`, the members `step` (`check` or `file`), `exit_status` (null without one), `line` (...) and `at` (the tick's `started_at`)".

### C3: the spec does not say how the streams are decoded, and the precedent it cites raises on output it cannot decode
Severity: C
Location: change.md § Acceptance criteria, preamble ("both streams captured")
Defect: DL-002 cites `GitHubForgeClient.list_output` as the precedent. That method captures text as strict UTF-8 and re-raises a `UnicodeDecodeError` as `ForgeAnswerError`. On Windows, a child Python writes piped streams in the ANSI code page. A step whose standard error names a non-ASCII path, decoded that way, raises out of the stage. The tick then fails, although AC-3 keeps it healthy.
Evidence: `forges/github.py` `list_output` (`encoding=STREAM_ENCODING`, `except UnicodeDecodeError`) and `stream_text`; `framework_update_check.py` docstring "The framework root" (the message names the record's path) and `main` (details logged to standard error); docs.python.org/3/library/sys.html `sys.stdout`: "Non-character devices such as disk files and pipes use the system locale encoding (i.e. the ANSI codepage)."
Proposed-edit: replace "both streams captured" with "both streams captured as bytes and decoded as UTF-8 with replacement (`forges/github.py` `stream_text`)".

### C4 (security): the snapshot's `line` is not barred from holding standard error
Severity: C
Location: change.md § AC-5 ("else the stage's text naming the cause")
Defect: The keeper's existing code already writes child standard error into the snapshot: `ForgeCallError` messages carry it, and `project_state.run` records `exception_reason` as `reason`. `file`'s standard error carries the wrapper's and git's failure text. AC-3 sends standard error only to the WARNING, but AC-5 does not exclude it from the cause text.
Evidence: `forges/github.py` `EXITED`, `TIMED_OUT`; `stages/project_state.py` `run`; `discovery.py` `exception_reason`; `framework_update_issue.py` docstring "EXIT STATUS" 1 ("the details on standard error").
Proposed-edit: replace "else the stage's text naming the cause" with "else the stage's own text naming the exit status or the cause, never standard error".

### C5: no test pins the stage's `ORDER` above project-state's
Severity: C
Location: change.md § Tests, AC-1 row
Defect: The preamble requires `ORDER` above `project_state.ORDER`. That ordering is what lets a failing project-state stage hold this stage. But the hold row uses a fake failing stage whose order the test chooses, and `check_stage_module` checks only that `ORDER` is an `int`.
Evidence: `stage.py` `check_stage_module`; `loop.py` `stage_order`, `Keeper._run_stages`.
Proposed-edit: in the AC-1 row replace "`check_stage_module` accepts the module;" with "`check_stage_module` accepts the module and its `ORDER` exceeds `project_state.ORDER`;".

### C6 (residual): a listing that fails is retried on every tick
Severity: C
Location: change.md § Residuals
Defect: The issue's AC-1 premise is that "the check's stamp alone bounds the listing". That holds only for listings that succeed. An error writes no stamp, so while `update.source_url` cannot be listed, every tick runs one listing per project and logs one WARNING per project. Bounding this is the check's job, which is out of scope here.
Evidence: `docs/framework-update-check.md` "Exit status" (1: "An error writes no stamp") and "Cadence"; `schedule.py` `TICK_INTERVAL_SECONDS`.
Proposed-edit: add to Residuals "- A failed listing writes no stamp, so a source that cannot be listed is listed on every tick; bounding that is the check's (#90)."

### D1: UB-5 freezes text that the module-list edit makes stale
Severity: D
Location: change.md § Tests UB-5
Defect: The comment on `SUBPROCESS_MODULES` and the docstring of `test_keeper_imports_and_calls_only_what_it_may` name the three modules allowed to import `subprocess`. "Unedited but its two module lists" forbids correcting either.
Evidence: `src/payload/test/test_fleet_keeper.py` `SUBPROCESS_MODULES`, `test_keeper_imports_and_calls_only_what_it_may`.
Proposed-edit: "UB-5: `test_fleet_keeper.py` unedited but its two module lists and the comment and docstring that name them."

Cap: change.md is at 7,904 of its 8,000 bytes, so the edits above must be offset by cuts. Cut the Tests preamble to "Rows use the `fx` fixtures, `loop.Keeper` with a `NullAdapter` and a recording `subprocess.run` double." and cut AC-3's "(error, usage, busy and not configured included)", which "any status" already covers.

Verdict: NOT-READY (NOT-CLEAN (0 A, 1 B), A+B = 1)
