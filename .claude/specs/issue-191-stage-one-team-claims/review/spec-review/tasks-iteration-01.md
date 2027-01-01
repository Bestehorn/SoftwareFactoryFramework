# Tasks review — iteration 01 (spec-review lane)

Reviewed: `tasks.md` against the approved `requirements.md` and `design.md`. Checked: C1 to C9 each have an owning
task (C8 by the T4 TEST tasks, C9 by T2.2, T2.4 and F.1); the Files lists in each wave do not overlap (`claim_label.py`
is owned by T1.6 only); dependencies point only to earlier waves or the wave's own TEST task; every test file a command
names exists or is created by its TEST task (`test_*_team_claims.py`, matched by the wave-2 globs); the Final section
covers the map cap, the ledger rows of both § Residuals and the lint, types and security checks; wave 4's verdict is
the CI run of the forge jobs.

### A1 — T2.1 keeps a test unchanged that fails once T2.2 ships the design
Severity: A
Location: tasks.md § Wave 2, T2.1 (no-commit module); design.md § Deviations flagged
Defect: T2.1 keeps `test_reads_and_pushes_are_unchanged_in_no_commit` unchanged. Its `claim-check` and
`issue claim-check` rows run with `NO_COMMIT_RECORD` and assert `run.commands == ()`. After C3, `claim-check` is
`CLAIMS_READ`, so `_refuse_no_commit` calls `install_mode.Clone.at`, and that runs
`framework_update_check.common_git_dir` (`subprocess.run` of `git rev-parse --git-common-dir`). The test's
`ProcessRecorder` patches `subprocess.run` and records that call, so wave 2's green capture fails on those two rows. The
design flags this process in § Deviations flagged ("one `git rev-parse` process, in every install").
Material-because: regression. UB-2's protecting test goes red when T2.2 is implemented as written, and
`tests-must-not-fail.md` does not allow a silent assertion change.
Proposed-edit: in T2.1, replace "`test_every_refused_verb_exits_2_and_sends_nothing` and
`test_reads_and_pushes_are_unchanged_in_no_commit` unchanged" with "`test_every_refused_verb_exits_2_and_sends_nothing`
unchanged; `test_reads_and_pushes_are_unchanged_in_no_commit` unchanged but for its `claim-check` and
`issue claim-check` rows, which compare with the control as before and allow no process but `git rev-parse
--git-common-dir` (design § Deviations flagged)". Those rows still pass on trunk, so they stay in the Green-before
list as UB-2 rows.

### B1 — The Green-before list leaves out rows that pass on trunk today
Severity: B
Location: tasks.md § Green before implementation; design.md § Testing Strategy rows AC-2.5, AC-6.2
Defect: the list names only the claim-check row of
`test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone`. That test's start and release rows
also pass on trunk, and so does the edited `test_rule_8_asks_the_disclosure_question`:
- The start and release rows' oracle is "exit 2 naming the record, nothing sent". Trunk meets it for both records.
  With an unreadable record, `_refuse_no_commit` refuses the REFUSED verbs `cmd_start_issue` and `cmd_release_issue`
  with `UNREADABLE_RECORD_REFUSAL`, whose `ModeRecordError` message starts with the record path. With a no-commit
  record holding a bad `claims` member, `read_mode` answers `no-commit` and the verb is refused with
  `NO_COMMIT_REFUSAL`, which names `({record})`. GitLab's `UNREADABLE_LINE` and `NO_COMMIT_LINE` also exit 2 and
  name the record.
- `test_rule_8_asks_the_disclosure_question`, changed to find the disclosure block among the blocks, passes against
  today's Rule 8, which holds exactly that one block (`_disclosure_question_gaps`).
Material-because: AC-2.5 and AC-6.2. Wave 2's and wave 3's red captures are checked against this list. These rows
would show green while the list expects them red, so the red proof of both criteria is rejected.
Proposed-edit: replace "AC-2.5's claim-check row of
`test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone`" with "AC-2.5's start, release and
claim-check rows of `test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone` (trunk already
refuses a write with exit 2 naming the record)". After "AC-6.1's
`test_every_start_and_release_in_a_work_text_names_the_run`", add "; `test_rule_8_asks_the_disclosure_question` after
T3.2's change".

### C1 — T2.1's import-test read rows need their own parametrisation
Severity: C
Location: tasks.md § Wave 2, T2.1 (`test_a_failing_install_mode_import_refuses_naming_it`)
Defect: that test's rows come from `MODE_READING_INVOCATIONS`, which
`test_an_install_without_install_mode_sends_as_before` shares. That test calls `assert_the_control_writes`, which a
claim check and the list verb never satisfy. If the read rows are added to the shared tuple, the second test fails.
Proposed-edit: "(the claim-check and list-verb rows, in a parametrisation of their own, `assert_sent_as_the_control`)".

### C2 — State the oracle of `test_set_without_claims_writes_no_claims_member`
Severity: C
Location: tasks.md § Green before implementation; T1.1
Defect: trunk's `record_mode` already replaces the record with the mode (and disclosure) alone. If this test judges
the bytes written, it passes before T1.2 and is missing from the Green-before list. If it reads back through
`get --claims`, it is red.
Proposed-edit: in T1.1, after the test's name, add "(read back with `get --claims`, which prints `none`)". The other
option is to add it to the Green-before list.

### D1 — F.2's Files leaves out the archive
Severity: D
Location: tasks.md § Final, F.2
Defect: `memory_compile.py ledger add` moves the oldest rows into `docs/archive/findings-ledger-<YYYY-MM>.md` when the
window is full (`issue-filing-discipline.md`). F.2's Files does not name that file.
Proposed-edit: "Files: `docs/findings-ledger.md` and the archive file the tool rolls rows into (written by the tool
only)".

NOT-CLEAN (1 A, 1 B)

Verdict: NOT-READY
A: 1 B: 1 C: 2 D: 1
