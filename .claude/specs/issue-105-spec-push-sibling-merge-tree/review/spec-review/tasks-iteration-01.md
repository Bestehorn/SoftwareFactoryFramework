# Spec review — issue #105 — tasks iteration 01 — lane spec-review

## Checks

Read against `design.md` § Files, § D5, § D6 and `requirements.md` in this worktree (HEAD 48c7035), per
`clients/common/phases/spec-phase-tasks.md`:

- Cap: `wc -c` gives tasks.md 11,979 B (cap 15,000). No line number or byte count in the text.
- Ownership: the thirteen § Files paths map one to one onto T-1.1 to T-1.9; no path sits in two tasks or outside
  § Files; the wave's files are disjoint; the Conventions bar the UB-3 and UB-9 files.
- D5 locations: D5.1 → T-1.2; D5.2 → T-1.3, T-1.4 (every bullet, PR steps 3 and 6 kept); D5.3 → T-1.5; D5.4 → T-1.7
  (ci-owns, delivery §2), T-1.8 (Part 6.1, 8.2), T-1.9 (8.25, 8.34); D5.5 → T-1.8 (13.1b, 13.1c, both 13.3
  paragraphs), T-1.9 (8A.5, 9.4a, 8A.2 kept); D5.6 → T-1.6; D5.7 kept in T-1.8 and T-1.9.
- Traceability: AC-1.1 to AC-5.4 and UB-1 to UB-10 all sit in T-1.1's Validates; the Coverage table agrees with every
  IMPL task's Validates.
- Red on an assertion: each cut start of a kept or UB-1 row occurs once today (work-issue `**Step 4:` to
  `**Step 7:`, `- **Push ONCE.**`, `- Wait for the PR's CI WITHOUT ending the turn`; both orchestrators' Merging,
  discipline B, `Remote Sync(target =`, PR steps 3 and 6; ci-owns and 8.34 `## One CI run per fix batch`; setup-kiro
  9.4 Steps B and E, 9.7; setup-claude `### Part 6.1 `) and holds its kept phrase; work-issue Steps 4 and 5 hold no
  `create-pr` or `mr create`. Every old phrase occurs today in plain text; every order row and new section start is
  absent. `Cut.apply` and `Section.found` fail by `assert` (`test/test_framework_follow_texts.py`), which
  `src/hooks/red_for_right_reason.py` `RIGHT_REASON_RE` accepts; no `src/hooks/*.py` holds `SIBLING_MERGE`.
- Neighbours: Grep of `test/` for the edited paths yields the eighteen modules listed; none pins a removed phrase; no
  test under `src/` reads an edited file. `hooklib.CHECKED_TASK_RE` parses `- [x] T-1.1 …` as `T-1.1`.

### C1 — Three done-when lines hold with the edits that have no D6 row left undone
Severity: C
Location: tasks.md § Wave 1, T-1.6, T-1.7, T-1.9 "Done when"
Defect: the design doc's lifecycle `PR` line and "**Remote Sync.**" bullet (D5.6 "no D6 row") and the "Before the
batch push, confirm" Self-check in ci-owns (T-1.7) and in 8.34 (T-1.9) are cut by no D6 row, so "the README row
passes and the neighbours stay green", "the ci-owns and delivery §2 rows pass" and "every D6 row cut from this file
passes" are met with those edits not made.
Proposed-edit: T-1.6 done-when appends "; the verifier's `git diff` shows the design doc's lifecycle `PR` line and
"**Remote Sync.**" bullet as D5.6 words them"; T-1.7 appends "; the diff shows "## Self-check" reading "Before the
batch push, confirm""; T-1.9 appends "; the diff shows the 8.34 Self-check reading "Before the batch push, confirm"".

### C2 — T-1.4 reads as built from T-1.3's output, which no Depends line wires in
Severity: C
Location: tasks.md § Wave 1, T-1.4
Defect: "T-1.3's edits in the Kiro twin" with "Depends: T-1.1", while the wave dispatches its IMPL tasks in one
message (`parallel-by-default.md` "Implementation waves"), so T-1.3's text does not exist when T-1.4 starts; and the
Kiro Subcommands paragraph writes "GitHub verb / `GitLab spelling`" (`test/test_wrapper_verb_instructions.py` pins
`issue search / \`issue search\`` in `SUBCOMMANDS_KIRO`), not T-1.3's parenthesised form.
Proposed-edit: "T-1.4 IMPL (design D1 to D4, D5.2): the D5.2 locations T-1.3 lists, written from D5.2 in the Kiro
twin — the Subcommands addition in the twin's slash form, list-prs `--head <branch>` / `mr list --source-branch
<branch>`; `.kiro/` paths where its text already reads them; its `write` tool where D2 step 5 and D3 step 3b.e name the
file tool, never a shell command."

### D1 — T-1.2's Step 7 bullet drops the test-merge D5.1 names
Severity: D
Location: tasks.md § Wave 1, T-1.2
Defect: "Step 7's `- Remote Sync the worktree once more` bullet with the same integration and D4's reaction"; D5.1
reads "the same integration and test-merge, then D4's reaction before the push", and P-REACT holds P-MT.
Proposed-edit: "… once more` bullet with the same integration and test-merge, then D4's reaction before the push."

### D2 — "Prose, not structure" contradicts the bullet and paragraphs the tasks add
Severity: D
Location: tasks.md § Conventions, "Prose, not structure"
Defect: "A new passage is prose inside its existing bullet, numbered item or paragraph", while T-1.2 adds the bullet
`- **Sibling specs before the first review.**` and T-1.3/T-1.4 add the "SIBLING SPECS" and "SPEC PUSH" paragraphs.
Proposed-edit: "A new passage — other than the Step 4 bullet and the two FIX paragraphs D5 adds — is prose inside its
existing bullet, numbered item or paragraph, never a nested bullet or a line starting `**` (D5), …"

### D3 — Two done-when lines name a partial or the wrong neighbour
Severity: D
Location: tasks.md § Wave 1, T-1.3 and T-1.7 "Done when"
Defect: T-1.7 names `test/test_wrapper_verb_instructions.py`, but the neighbour that cuts delivery §2 is
`test/test_framework_settings_texts.py` (`DELIVERY_2` row `KEY_REFERENCE_KEYWORDS`); T-1.3 omits
`test/test_wrapper_verb_instructions.py`, which cuts the Subcommands paragraph T-1.3 edits (`SUBCOMMANDS_CLAUDE`).
The wave's green command runs all of them, so nothing goes unchecked.
Proposed-edit: T-1.7 "… and `test/test_framework_settings_texts.py` and `test/test_wrapper_verb_instructions.py` stay
green"; T-1.3 "… stay green (UB-5), and `test/test_wrapper_verb_instructions.py` stays green".

CLEAN

Verdict: READY

A=0 B=0 C=2 D=3
