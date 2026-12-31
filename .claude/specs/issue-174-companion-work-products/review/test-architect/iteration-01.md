# Test review — issue #174 design, iteration 01

### A1 — The AC-3.3 assertion of the end-to-end check cannot fail
Severity: A
Location: design.md § End-to-end check, step 6
Defect: Step 6 stages only a code file with `git add -A` in a worktree whose clone's exclude file hides every
work-product path, after the bind deleted them, so no implementation that passes step 3 makes the assertion fail.
Material-because: AC-3.3, which AC-6.1 requires asserted, has no test that can fail.
Proposed-edit: step 6 reads "In the `issue-2-b` worktree a code file and a file at each of
`.claude/specs/issue-2-b/stray.md` and `docs/findings-ledger.md`; `git add -A`, a commit and a push to
`target-origin.git`: no commit of any `target-origin.git` branch names a work-product path (`git log --name-only`)."

### B1 — No test fails when the bind deletes before it writes the record
Severity: B
Location: design.md § Testing strategy, "the move" row; AC-1.2
Defect: Every row passes when D6 step 7 deletes the moved files before `write_root_record`.
Material-because: AC-1.2 ("before any of them is deleted from the target") is not tested.
Proposed-edit: add to the move row "a record write that raises (`write_root_record` replaced, as
`test_install_mode.py` replaces `add_excludes`, by a function raising `FrameworkRootError`) → exit 1, every moved
file still in the target with its bytes, the companion's commit kept".

### B2 — Three refusal reasons of AC-1.4 have no row
Severity: B
Location: design.md § Testing strategy, "bind refusals" row; AC-1.4
Defect: A refusal that accepts a subdirectory of another clone's checkout, or checks only `credentials/`, passes.
Material-because: AC-1.4's "not the top of a checkout" and its machine-settings and agent-state reasons are untested.
Proposed-edit: replace "a non-checkout" with "a non-checkout; a subdirectory of another clone's checkout", and "a
`.gitignore` that does not ignore `credentials/x`" with "a `.gitignore` that does not ignore `credentials/x`, one
that does not ignore `config/framework.local.json`, one that does not ignore `.claude/agent-state/x`".

### B3 — Rule 9's privacy conditions are not asserted
Severity: B
Location: design.md § Testing strategy, `test/test_companion_texts.py` row; AC-1.1
Defect: The row checks the privacy field, not D10's stop on a non-private creation answer, its refusal of a
non-private existing companion, or the clone before the bind.
Material-because: AC-1.1 ("an existing repository the forge reports private") is not tested (security).
Proposed-edit: add to the row "the sentence stopping Rule 9 when the creation answer's `private` is not `true` or its
`visibility` not `private`; the sentence binding no existing companion that is not private; `git clone` before
`companion bind`".

### B4 — The bind's success path does not check the exclude file
Severity: B
Location: design.md § Testing strategy, "the move" row; UB-4
Defect: Only the refusal rows assert the exclude file, and the existing suites never run `companion bind`.
Material-because: UB-4 ("no line of the clone's exclude file SHALL be removed") is unprotected on the new path.
Proposed-edit: add to the move row "after a completed bind the clone's exclude file holds every line it held before".

### B5 — Rule 8's text and the Kiro gate path are not pinned
Severity: B
Location: design.md § Testing strategy, texts and gate rows; UB-5
Defect: `test_install_mode_texts.py` pins Rules 6 and 7 verbatim but samples Rule 8, so a reworded sentence or a new
well-formed table row passes; no gate row runs Kiro with a record present, so a resolver on
`hooklib.framework_root(project_dir)`, whose `host` defaults to `CLAUDE`, passes.
Material-because: UB-5 (Rule 8 reads as today; every Kiro path as today) is unprotected.
Proposed-edit: add to the texts row "Rule 8's folded section equal to a `RULE_8_TEXT` taken from this change's base,
as `test_rules_6_and_7_keep_their_reviewed_text` pins Rules 6 and 7"; add to the gate row "the same record under the
Kiro host → the project directory's spec is judged".

### B6 — The conflict row does not check the companion's origin
Severity: B
Location: design.md § Testing strategy, "commit" row; AC-3.1
Defect: A `--force` push after the aborted merge, overwriting the teammate's commit, passes the row.
Material-because: AC-3.1 ("never by force") is not tested.
Proposed-edit: "a conflicting map edit → exit 3, commit kept, no `MERGE_HEAD`, the origin's branch still the
teammate's commit".

### C1 — "a relative path" is unreachable at the bind
Severity: C
Location: design.md § Testing strategy, "bind refusals" row; D6 step 2
Defect: D6 step 2 resolves `--path` before judging it; the writer row already refuses a relative path.
Proposed-edit: delete "a relative path;" from the bind refusals row.

### C2 — "no identity" does not fail a commit on every host
Severity: C
Location: design.md § Testing strategy, "the move" row
Defect: With no `user.name`/`user.email` git takes `EMAIL` or the user and host mail name
(git-scm.com/docs/git-commit, COMMIT INFORMATION).
Proposed-edit: "a failed commit (a `pre-commit` hook of the companion that exits 1)".

### C3 — Name each work product the rows seed
Severity: C
Location: design.md § Testing strategy, move and commit rows; AC-2.3, AC-5.1
Defect: Neither row names its set, and E2E steps 2 and 4 seed no `docs/archive/` file and no `config/delivery.json`.
Proposed-edit: the move row seeds, and the commit row changes, each of the map, the lessons, the ledger, a
`docs/archive/` file, `config/framework.json`, `config/delivery.json`, and (move) the marker.

### C4 — Read `target.json` from the commit
Severity: C
Location: design.md § Testing strategy, commit row; § End-to-end check, steps 3 and 4; AC-4.1
Defect: "`target.json` holds" is also met by a record written after the commit.
Proposed-edit: "`git show <commit>:.claude/specs/<slug>/target.json` holds …" in the row and both steps.

### C5 — Name UB-2's existing guard
Severity: C
Location: design.md § Acceptance criteria mapping, UB-2
Defect: Today's spec steps are pinned by `test/test_remote_sync_texts.py`
`test_a_spec_approval_text_states_the_spec_push`, which the mapping omits.
Proposed-edit: UB-2's tests read "show row, `test_companion_texts.py`, `test/test_remote_sync_texts.py` unchanged".

## Coverage

| Criterion | Tests | Mutation caught | Status |
|---|---|---|---|
| AC-1.1 | companion texts | creation record without privacy field | GAP (B3) |
| AC-1.2 | move, settings property, E2E 3 | record before commit; writer not judging | GAP (B1) |
| AC-1.3 | show, E2E 3 | record read from the worktree's git dir | COVERED |
| AC-1.4 | bind refusals | a listed reason dropped | GAP (B2) |
| AC-2.1 | E2E 4 | writes landing in the target | COVERED |
| AC-2.2 | texts, tdd and stop gates | project dir tried before the root | COVERED |
| AC-2.3 | commit, E2E 4 | commit without pathspec | COVERED |
| AC-2.4 | E2E 8 | a file or lock written in a target tree | COVERED |
| AC-3.1 | commit, move, E2E 3, 4, 7 | no merge; failure exiting 0 | GAP (B6) |
| AC-3.2 | companion texts | bound branch missing | COVERED |
| AC-3.3 | E2E 6 | none | GAP (A1) |
| AC-4.1 | commit, move, E2E 3, 4 | URL not stripped; wrong ref | COVERED |
| AC-4.2 | commit refusals, move | a refusal dropped | COVERED |
| AC-5.1 | move, E2E 3 | worktree spec not moved | COVERED |
| AC-5.2 | move | partial move on conflict | COVERED |
| AC-6.1 | `e2e_companion.py`, `installer-e2e` Ubuntu and Windows | red at step 3 (exit 2) | COVERED |
| UB-1 | bind refusals | committed install bound | COVERED |
| UB-2 | show, remote-sync texts | exit 0 unbound | COVERED |
| UB-3 | tdd and stop gates | order changed without a record | COVERED |
| UB-4 | install_mode suites | none on the bind path | GAP (B4) |
| UB-5 | install_mode texts | Rules 6, 7 reworded | GAP (B5) |

Counts: 1 A, 6 B, 5 C, 0 D. COVERED 14, GAP 7.

Verdict: NOT-READY
