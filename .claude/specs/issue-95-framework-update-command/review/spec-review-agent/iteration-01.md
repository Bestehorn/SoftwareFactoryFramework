# Spec review — issue #95 — iteration 01 (completeness and consistency)

Both artefacts are under their tier-M caps and carry no line number or measurement. Every draft AC, UB and work item
of `prompt.md` maps to an EARS criterion, or to Out of scope with DL-004 / DL-005.

### B1 — B — requirements § AC-4.2 (against AC-4.4, AC-4.5)
Defect: AC-4.2 binds the update run to `prompts/update.txt` with the step-1 pin as its only deviation, so step 8's
"merge only when it exits 0 or 13" governs it, while AC-4.4/AC-4.5 forbid a merge on 13. Design D11 items 4 and 6
replace step 8; the requirement does not.
Material-because: AC-4.5 is contradicted by AC-4.2 for `hold-check` exit 13.
Proposed-edit: AC-4.2, after "instead of the newest release": ", its step 8's push, PR, merge and enqueue replaced by
AC-4.3 to AC-4.6".

### B2 — B — design § D11, the `clients/claude/commands/work-issue.md` bullet (AC-4.9, AC-4.7)
Defect: UPDATE replaces Steps 3 to 7 only, so work-issue Step 8 still runs for an update issue: its steward branch
re-claims a returned PR with `start-issue <X>` / `issue start <X>` and lands the PR beside UPDATE item 7; UPDATE items
6 and 8 end at "refresh → LOAD_ISSUES", which a `/work-issue` run ("Do NOT select another issue") lacks.
Material-because: AC-4.9 ("never with the claim verb") and AC-4.7 are not met on the `/work-issue` path.
Proposed-edit: the bullet ends "...the agent definition's UPDATE section replaces Steps 3 to 7 and Step 8's landing (a
returned PR is re-claimed with `take <X> --run-id <run id>`); Step 8's close-out and SESSION verdict follow, also
where UPDATE says refresh → LOAD_ISSUES."

### B3 — B — design § Acceptance Criteria Mapping, UB-3 row; Testing Strategy "Unchanged and passing"
Defect: the design keeps #93's tests in `src/payload/test/test_framework_update_issue.py` unchanged, but D6 adds a
fourth `LabelSpec` to `LABELS`, which `ensure_labels` sends from `Filing._create`, and #93's AC-1.7 label test asserts
the created names equal `ALL_LABELS`, a set of the three.
Material-because: regression — that test fails as written, and `tests-must-not-fail.md` lets an expectation change
only where the spec documents it.
Proposed-edit: UB-3 row: "#93's tests unchanged, except `ALL_LABELS` in `test_framework_update_issue.py`, which gains
`framework-update-needs-operator` (AC-5.5)".

### C1 — C — requirements § Glossary "Hold issue"; design § D7 `release`, Correctness Properties AC-3.5
Defect: the glossary requires the title AND the hold label alone; D7 and the AC-3.5 property close every open issue
with the exact title, whatever else it carries.
Proposed-edit: Glossary: "Hold issue: an open issue titled exactly `Framework updates held`; `hold` creates it
labelled `framework-update-hold` alone."

### C2 — C — design § D7 `hold` (AC-3.4)
Defect: `hold` runs `ensure_labels` (a `label create` per label) before its list, while AC-3.4 and its oracle say an
existing hold writes nothing; a test author cannot tell whether the creates count.
Proposed-edit: "`hold`: list the open issues labelled `framework-update-hold`: any → print the lowest, write
nothing. Else `ensure_labels`, then the lowest-numbered open update issue → ..."

### C3 — C — design § D12 `mode auto` (AC-6.1, AC-2.3)
Defect: `approve` without N acts on either label, so `mode auto` also lifts `framework-update-needs-operator` and
re-admits a failed update, which D12 and the question describe only as approving the waiting release; whether
`approve` runs after a failed `mode` is unstated.
Proposed-edit: "`mode auto` runs `mode auto` and, when it exits 0, `approve` without N, which also re-admits an update
that needs the operator (AC-2.3); its no-update-issue status is no failure."

### C4 — C — design § D11 item 6 (AC-4.4)
Defect: item 6 names exits 0, 11 and 13; a `hold-check` exit 1 or 14 at the pre-merge read leaves no merge (AC-4.4)
and no next step.
Proposed-edit: item 6 gains "- any other status → no merge: item 8's case."

### C5 — C — design § Testing Strategy, `test_framework_update_command_texts.py` (AC-6.2)
Defect: the list names "the command's frontmatter and its seven mappings" and no phrase of AC-6.2 (bounded foreground
wait, one-pass fix, merge or enqueue per `delivery.merge`), so the mapped `test_command_maps_every_subcommand` leaves
AC-6.2 untested; AC-6.1 names six subcommands.
Proposed-edit: "the command's frontmatter, its six mappings and the empty `status`, and AC-6.2's settings-PR drive
(the bounded wait, the one-pass fix, `delivery.merge`)".

### C6 — C — requirements § UB-2
Defect: "the update run touches only its own worktree, branch and PR" is false against D11: the run comments on,
marks and closes its issue, and update.txt step 9 (D11 item 4) fast-forwards this machine's main checkout and runs
`registration --local` there.
Proposed-edit: "...the update run writes only its own worktree, branch, PR and issue, and this machine's main checkout
only through `prompts/update.txt` step 9's guarded fast-forward."

### C7 — C — design § End-to-end check, setup and step 6 (AC-7.1)
Defect: `mode` commits with machine A's git configuration, but the forge suite gives commits an identity per command
(`test/forge/ephemeral.py` `COMMIT_IDENTITY`, "a runner has no global one") and #93's `_machine` writes only the
credential helper entries, so `mode auto` exits 1 on the CI runner.
Proposed-edit: setup: "machines A and B made as there, each with `COMMIT_IDENTITY`'s entries in its local git
configuration".

### C8 — C — requirements § AC-1.3 (issue AC-1, "WHILE the mode is `auto` ... ordinary backlog at once")
Defect: AC-1.3 covers a created issue only; an issue labelled waiting before the switch keeps the label in `auto`
(D3), or regains it when an `ask`-mode `file` retargets it before the settings PR merges; the reading is unstated.
Proposed-edit: append "An issue labelled waiting before the mode became `auto` keeps the label until `approve`
removes it (AC-6.1's `mode auto` runs it)."

### D1 — D — design § D9 step 5
Defect: `HOOKED_GIT_TIMEOUT_SECONDS` reads as existing; it is new, and `GitRunner._started` bounds every command by
`framework_settings.GIT_TIMEOUT_SECONDS`.
Proposed-edit: "bounded by the new `HOOKED_GIT_TIMEOUT_SECONDS`, through a `timeout` parameter `GitRunner.run` gains".

Verdict: NOT-READY
Counts: A 0, B 3, C 8, D 1
