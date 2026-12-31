# Tasks review — iteration 01 (spec-review-agent, report-only)

Reviewed: `tasks.md`, DL-029, DL-030 against the approved `requirements.md` and `design.md` (DL-028).

### B1 — The residuals are posted as an issue note instead of being routed
Severity: B
Location: tasks.md § Final, F.1
Defect: F.1 posts requirements § Residuals "as a note on #174" after the CI run; no line is checked for a duplicate,
written as a findings-ledger row, or put on the open issue it names (#176, #185), so once #174 closes the residuals
live only in a closed issue's comment, which `memory_compile.py search` never reads.
Material-because: unmaintainable-by-rule `proportionality.md` § Scope freeze (residuals "routed per
`issue-filing-discipline.md`") and `issue-filing-discipline.md` § The findings ledger (rows written with
`memory_compile.py ledger add`, committed in the change before its push); #182's tasks § Close T25 routes its
residuals that way.
Proposed-edit: in F.1 replace "requirements § Residuals, and the next promotion's `not_installed` entry for
`…companion.py`, posted as a note on #174" with "the next promotion's `not_installed` entry for `…companion.py` posted
as a note on #174", and insert before "one push": "each line of requirements § Residuals routed per
`issue-filing-discipline.md`: a line naming an open issue (#176, #185) a comment on that issue, every other line, where
`python scripts/memory_compile.py search <terms>` finds no row, one row written with
`python scripts/memory_compile.py ledger add --subject S --finding F --evidence E --why W` and committed;". Add
`docs/findings-ledger.md` (by the tool) to F.1's Files.

### C1 — Green lists omit suites that read a file their wave edits
Severity: C
Location: tasks.md § Wave 1, § Wave 2, § Wave 3 (the commands)
Defect: `test/test_framework_settings_readers.py` reads `src/payload/scripts/framework_settings.py` as text
(`test_the_accessor_imports_only_the_standard_library`), which 1.4 edits, and is not in wave 1's list;
`src/payload/test/test_run_checks.py`, `test_run_tests.py` and `test_run_checks_no_commit_e2e.py` import or run
`install_mode.py` (`read_mode`, `hidden_paths`), which 2.2 and 3.3 edit, and are in no list; wave 2 adds two live
files (`…companion.py`, `install_mode.py`'s docstring) and does not run `test/test_layout.py`.
Material-because: risk — a defect those readers catch surfaces only in CI, a second run (`ci-owns-the-test-suite.md`).
Proposed-edit: add `test/test_framework_settings_readers.py` to wave 1's second command; add
`src/payload/test/test_run_checks.py src/payload/test/test_run_tests.py src/payload/test/test_run_checks_no_commit_e2e.py`
to the first command of waves 2 and 3, and `test/test_layout.py` to wave 2's first command.

### C2 — F.1 names one of the wrapper verbs it uses
Severity: C
Location: tasks.md § Final, F.1
Defect: F.1 names `wait-run` (`github_api/commands/ci.py` `CMD_WAIT_RUN`) but not the verbs that find the run on the
head SHA, read its jobs and the `installer-e2e` logs, and post the note; they exist as `ci runs --sha`
(`ci_group.py` `CMD_CI_RUNS`, `_ci_contract.py` `OPTION_SHA`), `get-jobs`, `get-logs` (`ci.py` `CMD_GET_JOBS`,
`CMD_GET_LOGS`) and `comment-issue` (`issues.py` `CMD_COMMENT_ISSUE`), as `work-issue.md` Step 7 names them.
Proposed-edit: "…the run id from `python scripts/github_wrapper.py ci runs --sha <head SHA>`, awaited with
`wait-run <id> --timeout-seconds 540` (re-issued while it exits 11), every job read with `get-jobs <id>` and both
`installer-e2e` legs with `get-logs <id>`, …; each note posted with `comment-issue <n> --body-file <file under tmp/>`".

### C3 — 1.3 does not state which phrases each file holds
Severity: C
Location: tasks.md § Wave 1, 1.3
Defect: 1.3 takes design § Testing strategy's row "in full", whose list (`companion show`, `companion commit --spec`,
"nothing is added or committed in the worktree", `code-merge-reviewer`) follows "in each file"; D9's text for
`auto-work.md` ("(in the companion when one is bound: `work-issue.md` Step 5)") and for `spec-conductor.md` "Spec:"
holds at most two of the four, so a per-file reading keeps wave 1 red unless 1.7 and 1.8 write text D9 does not give.
Proposed-edit: replace "D9's bound branches in each of its four files" with "D9's bound branches: in `work-issue.md`
and `issue-work-orchestrator.md` the row's four phrases; in `spec-conductor.md` `companion show` and
`companion commit --spec`; in `auto-work.md` `companion show` and `work-issue.md` Step 5".

### C4 — 3.1's replaced record write names no seam
Severity: C
Location: tasks.md § Wave 3, 3.1 and 3.3
Defect: `add_excludes` is an attribute of `install_mode` itself, `write_root_record` one of `framework_settings` (D3);
3.1 is written before 3.3 fixes how `install_mode` reaches it, and a replaced module attribute misses a name bound by
`from framework_settings import write_root_record`.
Proposed-edit: 3.1 "the record write replaced — `write_root_record` of the `framework_settings` module `install_mode`
imported — as `test_install_mode.py` replaces `add_excludes`"; 3.3 "then `framework_settings.write_root_record`,
called through the module, and the deletes".

### C5 — 3.2 drops the check's empty `core.excludesFile`
Severity: C
Location: tasks.md § Wave 3, 3.2
Defect: design § End-to-end check runs every git call "with an empty `core.excludesFile` (`FixtureGit`'s rule)"; 3.2
restates the loading and the children but not that rule, without which a runner's global ignore list lets step 8's
`git status --porcelain --untracked-files=all` print nothing for a path no exclude entry hides.
Proposed-edit: after "as `e2e_install_mode.py` does" insert ", every git call with an empty `core.excludesFile`
(`FixtureGit`'s rule)".

### D1 — DL-029 cites a spec that does not exist
Severity: D
Location: decisions/decision-log.md § DL-029, Alternatives considered
Defect: no `.claude/specs/issue-169*` directory exists; `issue-177-no-commit-install-question/tasks.md` places "the
setup prompt and the docs" in its last wave.
Proposed-edit: append DL-031 superseding DL-029's alternative only: "the texts in a last wave, as issue-177's tasks
place theirs".

### D2 — "(pins)" defines a pinning row as one that exists
Severity: D
Location: tasks.md § Every wave, the `(pins)` bullet; 1.3
Defect: 1.3 marks its new `RULE_8_TEXT` row `(pins)`, which the bullet defines as a row that "exists and runs
unchanged".
Proposed-edit: "A row marked `(pins)` is green in both runs: an existing one runs unchanged, a new one pins today's
text."

Checked and clean: every § Components path and D1–D12 has a task, none beyond the design; TEST before IMPL in each
wave; disjoint files per wave; wave 2 binds by 1.4's writer (DL-030), so no wave imports later code; no
`FRAMEWORK_PATH` of `test/test_layout.py` named before its wave; every red row ends on an assertion (`run_main`
catches argparse's `SystemExit`); wave 1's text list holds every `test/` reader of the six texts, wave 3's every map
reader; `installer-e2e` runs `test/e2e_installer` on `ubuntu-latest` and `windows-latest`; every cited symbol exists;
no toolchain path is edited; 13,559 bytes, no line numbers.

Counts — 0 A, 1 B, 5 C, 2 D: NOT-CLEAN (0 A, 1 B).

Verdict: NOT-READY
