# Spec review, implemented diff, iteration 01 (VERIFY) — issue #186

Reviewed: `git diff origin/main...HEAD` at 61d73629584a6923b68b5c43a44c55b4a08f2da9 (base e6cbfa4), read from the
commits, not the working tree (the working tree held a verifier mutant of `github_wrapper._route`). Spec:
`requirements.md` (frozen), `design.md`, `tasks.md`, `decisions/decision-log.md` DL-001 to DL-029, `qa_log.md` Q001
(unanswered; the recommended option ships, DL-028).

## A — Execution blockers

None.

## B — Intent deviations

None.

## C — Clarifications / risks

### C1 — The filing gate's companion-mode refusal of a `gh`/`glab` create names no wrapper route
Severity: C
Location: `src/hooks/gate_filing.py` § `_no_commit_refusal` (AC-4.2)
Defect: In companion mode a `gh` or `glab` create is refused, as AC-4.2 says, with `_no_commit_refusal`'s text. That
text says "two routes are left": fix the defect now, or write a findings-ledger row. It does not name the third route
that companion mode opens and `_files_on_the_companion` allows, a wrapper `create-issue` / `issue create` on the
companion.
Material-because: no criterion is broken. AC-4.2 says the refusal is `_no_commit_refusal`, and the intake text
(AC-7.3) rules out `gh`/`glab` in companion mode. The risk is that an agent that breaks that rule gets sent to the
ledger instead of to the companion.
Proposed-edit: none in this change (changing the gate's message is beyond C6). Residuals line: "the filing gate's
companion-mode refusal of a `gh`/`glab` create does not name the wrapper create on the companion → ledger".

## D — Minor nits

### D1 — The GitHub wrapper docstring gives a wrong count of git processes
Severity: D
Location: `src/payload/scripts/github_wrapper.py` module docstring, the team-mode sentence "The claim check and the
list verb read the record too (one git rev-parse process)" and the companion-mode sentence "A tracker verb reads the
mode record (one git rev-parse process) in every install"; design § Deviations flagged, first bullet
Defect: Outside companion mode, `_route` runs `_companion_checkout` and then `_target_route`. Each calls
`install_mode.Clone.at(root=Path.cwd())`, and each call is one `git rev-parse --git-common-dir`
(`framework_update_check.common_git_dir`). So every tracker verb that `_refuse_no_commit` also judges reads the
record twice, in every install: the claim verbs, the list verb and the refused tracker writes.
Proposed-edit: in both docstring sentences, replace "(one git rev-parse process)" with "(one git rev-parse process per
read; a verb `_refuse_no_commit` also judges reads it twice)". In design § Deviations flagged, delete "(one
`git rev-parse`)".

### D2 — design § Error handling gives exit 2 where GitLab exits 1
Severity: D
Location: `design.md` § Error handling, row "A root record naming no usable root"
Defect: The row says exit 2. GitLab's `_bind_framework_root` raises `GitLabAPIError` (exit 1), and
`gitlab_wrapper._companion_checkout` raises the same class for an `InstallModeError`. So GitLab's "today's line" exits
1, and the code is right.
Proposed-edit: change the Exit cell to "2 (GitLab 1, as today)".

### D3 — The `_no_commit_refusal` docstring's "but of" clause is garbled
Severity: D
Location: `src/hooks/gate_filing.py` § `_no_commit_refusal` docstring
Defect: "The block of every create call …, but of a command whose create calls file on the companion" does not parse.
The function itself is never told the mode; `run` is what skips it, through `_files_on_the_companion`.
Proposed-edit: "The block of every create call in a no-commit install, whatever its provenance lines (issue #172
AC-1.3); `run` does not return it for a command whose create calls all file on the companion
(`_files_on_the_companion`, issue #186 AC-4.2)."

## Residuals

- C1: the filing gate's companion-mode refusal of a `gh`/`glab` create does not name the wrapper create on the
  companion → ledger.

A+B: 0
Verdict: READY
