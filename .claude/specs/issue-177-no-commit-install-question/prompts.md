# Prompts — issue #177

## 2026-12-27 — the operator (the ask of parent #166)

File the companion repository, hidden-in-tree first; When applied to a repo where this is not installed, the user gets
a question. Use the issue intake agent.

## 2026-12-27 — the operator (the split that filed #177)

Split 166 into child issues using the issue intake agent

## 2026-12-27 — the Ask of issue #177, as intake wrote it

`prompts/setup-claude.txt` installs only by committing. It gains the install-mode question, asked when the framework
is not installed in the target, and a no-commit path (stage 1 of #166): the same files in the tree, no tracked file
edited, every installed path in `.git/info/exclude`, `CLAUDE.local.md` as the root instructions, the target's
`AGENTS.md` still loaded, the marker local, and a record of the chosen mode. That record is the interface the siblings
read; where it lives is for the spec, as is the question's wording. Claude Code only: Kiro is undecided on #166.

## 2026-12-27 — the operator (starting this run)

/auto-work

## 2026-12-28 — the operator's answers on #166, quoted in the comment on #177

"All of these repo types are in scope"

"No, the operator discloses by hand"

"Team from stage 1"

## 2026-12-29 — the orchestrator

Claimed issue #177 (child N1 of #166) on branch `issue-177-no-commit-install-question`, kept tier M as filed (DL-001),
and had the requirements derived from the issue body: the draft AC-3 restated as a `CLAUDE.local.md` that imports
`AGENTS.md` (DL-002), the mode record placed in the git common directory and read by a mode script (DL-003), and the
end-to-end check run through that script with no session (DL-004).

## 2026-12-29 — the spec author (design)

Wrote `design.md`: the mode script `src/payload/scripts/install_mode.py` (`get`, `set --mode`, `exclude`, `marker`,
`instructions`), run from Rule 7's export and copied only in the no-commit mode (DL-005); the record
`framework-install-mode.json` in the git common directory (DL-006); settings and hooks in the local settings file
(DL-007); the exclude-entry rule (DL-008); one Rule 8 table for every diverging step (DL-009); the end-to-end module
in `test/e2e_installer/`, run by the `installer-e2e` job (DL-010); a non-git target installs committed, unasked
(DL-011); `CLAUDE.local.md` written from composed root instructions (DL-012).

## 2026-12-29 — the coordinator (decision on UB-1 versus the siblings)

Ship `install_mode.py` in every install, like `framework_settings.py`: restate UB-1 to name it, add its row to
`framework_installer/layout.json` and `D6_SHARED`, drop the residual. The spec author applied it (DL-013): Part 5.3
copies the script in every install, because the setup prompt copies its files itself and never runs the installer
engine; the layout row serves `framework_install.py` installs and updates.

## 2026-12-29 — the orchestrator (design review, iteration 01)

Five lanes reviewed the design: 1 A and 7 B findings across four lanes, six root causes, plus C and D wording
findings; devops was clean. The consolidation `review/review-latest.md` had the author apply every item in one pass,
scope frozen, devops C3 moved to Residuals; iteration 02 is a delta review by four lanes.

## 2026-12-29 — the spec author (design revision 01)

Revised `design.md`: a created file that the target's `.gitignore` re-includes is deleted by Part 11 item 16 and
listed as a tracked path is (DL-014); only the `.gitignore` lines matching what setup and its tools write go to the
exclude file (DL-015); `common_git_dir` and `RELEASE_TAG_RE` imported from `framework_update_check` (DL-016); the
staging directory a new private `tempfile.mkdtemp` directory (DL-017); `marker` and `instructions` exclude before they
write (DL-018); a failed `get` stops setup before any write (DL-019). The test oracles were corrected (the AC-2.2
property, `check-ignore -v` one path per call with an empty `core.excludesFile`, Rule 7's placement sentence, Rule 8's
exclude-before-write sentence and item 16), the C and D findings applied as wording, devops C3 moved to Residuals.

## 2026-12-29 — the orchestrator (design review, iteration 02)

Four lanes reviewed the delta: every iteration-01 finding resolved; one B finding (test-architect B1, no text test
reads item 16's delete branch) plus C and D wording and test findings; standards, best-practice and security clean.
The consolidation had the author apply all of them in one pass; iteration 03 re-runs the test-architect lane only.

## 2026-12-29 — the spec author (design revision 02)

Revised `design.md`: item 16 and AC-2.4 (in `requirements.md` too) check `git status --porcelain
--untracked-files=all` (DL-020); Rule 7's `mkdtemp` takes a `dir` outside the target where the session's temp
directory lies inside it (DL-021); the marker's date matched by the imported `CALENDAR_DATE_RE`; D3's whole line read
as git reads it, a last line without a line feed included; Rule 8's Rule 1 row restated to match item 16; Security
Considerations limited to a `!` line outranking an entry for the same file. The oracles gained item 16's delete-branch
tokens, CRLF lines in the AC-2.2 property, the failed-exclude unit test, the left-out Part 3 lines, the
trailing-character marker lines with the exclude file unchanged, the Part 8.1 merge wording, and `check-ignore -v -z`
compared with `Path.samefile`.

## 2026-12-29 — the orchestrator (design review, iteration 03; design approved)

The test-architect lane reviewed the delta and found it test-ready: every iteration-02 finding resolved, 14 of 14
criteria covered, two C findings. The orchestrator applied both as worded: AC-2.1's precondition and oracle use
`git status --porcelain --untracked-files=all`, and AC-1.1's Rule 7 text clause names `tempfile.mkdtemp` and
`gettempdir`. Every lane is clean; the design is approved and tasks.md comes next.

## 2026-12-29 — the orchestrator (tasks)

Write `tasks.md` for issue #177 (tier M, hard cap 15,000 bytes) from the approved design: waves of tasks owning
disjoint files, each `T<n> TEST|IMPL|DOC|VERIFY` with `Files:`, `Depends:` and `Validates:`, a red-for-the-right-reason
paragraph, a coverage table for AC-1.1 to AC-5.3, UB-1 and UB-2, and a closing VERIFY task for the conductor; no
toolchain file in any task.

## 2026-12-29 — the spec author (tasks)

Wrote `tasks.md`: two waves and a close, nine tasks. Wave 1 is the mode script: the unit module, the end-to-end
module and the `D6_SHARED` row as tests, then `install_mode.py` and its `layout.json` row; the end-to-end module is
red first here, because it needs only the script, and its green capture runs the `installer-e2e` job's own command.
Wave 2 is the setup prompt's Rules 6, 7 and 8, Part 5.3, Part 11 and the shipped-Python entry behind
`test_install_mode_texts.py`, with the map and `templates/README.md` as a doc task. T9 is the conductor's checks,
ledger rows, single push and CI verdict.
