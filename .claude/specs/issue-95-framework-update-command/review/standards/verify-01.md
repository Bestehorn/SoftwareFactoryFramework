# Standards review — verify 01 (implemented diff, head daaba35)

### STD-C1 — C — `src/payload/scripts/framework_update_issue.py` module docstring § OUTPUT (`status`, `every step`)
Severity: C
Location: script docstring § OUTPUT; design D1 § the lines (`status`); AC-6.5, AC-3.7
Defect: The docstring does not state two lines the verbs print. (1) `StatusStep._issue_text` joins the labels an
issue carries with `STATUS_LABEL_JOINER` (" and "), so an issue carrying both labels prints `waiting for approval and
needs the operator`. Neither the docstring's `<waiting for approval | needs the operator | ready>` nor design D1's
status grammar names that form. It matches AC-3.7 ("each of the waiting and needs-operator labels it carries"), but no
decision-log entry records the departure from D1, and no `STATUS_CASES` row of `test_status_line` exercises it. (2)
The unchanged `every step  busy: … | off: … | not configured: …` row now covers the seven new verbs too, yet
`hold`, `release`, `status`, `mode` and `fail` never print `busy`, and none of the new verbs prints `off` (EXIT STATUS
scopes 12 and 13 correctly).
Proposed-edit: Make the docstring's `status` slot `<waiting for approval | needs the operator | waiting for approval
and needs the operator | ready>`. Replace the `every step` row with `file, take, approve, skip  busy: …`,
`file, take, hold-check  off: …` and `every step  not configured: …`. Add one `STATUS_CASES` row for an issue
carrying both labels, and record the joined form in the decision log as D1's grammar made to match AC-3.7.

### STD-C2 — C — `framework_update_issue.py` `WorktreeError`
Severity: C
Location: script § Errors `WorktreeError`, `ModeStep.run`; design D1 ("`WorktreeError(GitStepError)` for D9's worktree
steps")
Defect: The script raises `WorktreeError` only for the `OSError` of `tempfile.TemporaryDirectory`. A failing
`git worktree add` raises plain `GitStepError` through `GitRunner.check`, so the class covers less than D1 says. Its
base's docstring ("A git command that could not run, timed out or exited with a status…") also does not describe a
temporary-directory failure, and `coding-standards.md` §9 wants the hierarchy to be visible from the class names. Both
paths exit `EXIT_ERROR`, so behaviour does not change.
Proposed-edit: In `ModeStep._settings_pull_request`, raise a failure of the `git worktree add` check as
`WorktreeError(message=error.message)` from None, and word the docstring "#95 design D9 steps 3 and 7: the settings
worktree's temporary directory or its `git worktree add` failed". Alternatively, keep the code and append a
decision-log entry that narrows D1's sentence to the directory.

### STD-C3 — C — `test/forge/forge_framework_update_ask.py`, `test/forge_gitlab/forge_framework_update_ask.py`
Severity: C
Location: both modules' private helpers; design § End-to-end check ("reuse its machinery … through each suite's
support module as that module does")
Defect: The GitHub module copies about thirty helpers of `test/forge/forge_framework_update.py` almost verbatim
(`_listed_once`, `_await_issue_listed`, `_run_steps`, `_answer`, `_record`, `_records`, `_labelled_issues`,
`_every_issue`, `_line`, `_script`, `_take_arguments`, among others). Its docstring says it reuses that machinery
"written here", and the GitLab twin does the same against its own suite. Taken alone this is duplication
(`coding-standards.md` §9 and §10, `design-principles.md` §2). Two things keep it out of B: it follows the forge
suites' established per-module convention (`forge_claim_race.py`, `forge_subcommands.py`, `forge_records.py` each
define their own `_answer` / `_records` / `_command`), and UB-3 keeps `forge_framework_update.py` unchanged, so
extracting the helpers is outside this change.
Proposed-edit: None in this change. Record one findings-ledger row ("forge suites duplicate step and re-list helpers
per module; a shared support helper needs a design") through `memory_compile.py ledger add`.

### STD-D1 — D — `prompts/setup-claude.txt` Part 5.3, `prompts/setup-kiro.txt` Part 6.2, `prompts/update.txt` step 3
Severity: D
Defect: The reworded label sentence runs past the paragraph's wrap width (it was edited in place, not rewrapped).
The step 3 insertion in update.txt leaves a short line ("workers share this clone and this machine; nothing you do
may").
Proposed-edit: Rewrap the three paragraphs to their neighbours' width.

Verdict: READY
Counts: 0 A, 0 B, 3 C, 1 D — CLEAN
