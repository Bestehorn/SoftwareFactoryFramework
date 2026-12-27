# Test architect — design review, iteration 01

### A1 — Kept phrase `Push once. Then monitor that run to a terminal state` cannot match its text
Severity: A
Location: design.md § D6 "Kept phrases (present)", ci-owns fix batch and 8.34 fix batch
Defect: both sections read `4. **Push once.** Then monitor that run to a terminal state.` and `_plain` drops backticks but keeps `**`, so the plain text holds `Push once.** Then monitor`, never the pinned phrase; both rows are red today and on the unchanged text after the change.
Material-because: regression — `test_the_unchanged_passages_still_read_as_today` cannot pass while UB-2 holds, so the module cannot go green as designed.
Proposed-edit: replace that kept phrase with the two phrases `Push once.` and `Then monitor that run to a terminal state`.

### B1 — work-issue Step 7's UB-2 rows have no section, and the whole step cannot fail them
Severity: B
Location: design.md § D6 "Kept phrases (present)" work-issue Step 7; § D6 Sections table
Defect: only "work-issue Step 7 sync" is defined (no `Push ONCE.` in it); cut as the whole step, `wait-run <id> --timeout-seconds 540` is also met by the sync bullet, which P-REACT makes hold it, so deleting the PR CI wait leaves the row green.
Material-because: UB-2 (the batch push's CI run awaited in the foreground) is not protected in `/work-issue`.
Proposed-edit: add rows "work-issue Step 7 push": `**Step 7:` → STEP_END_RE; `- **Push ONCE.**` → BULLET_END_RE (kept `Push ONCE.`), and "work-issue Step 7 CI wait": `**Step 7:` → STEP_END_RE; `- Wait for the PR's CI WITHOUT ending the turn` → BULLET_END_RE (kept `wait-run <id> --timeout-seconds 540`).

### B2 — The Remote Sync blocks pin nothing of AC-3.3's format, AC-3.4, AC-3.7 or AC-3.8's entry rule
Severity: B
Location: design.md § D6 P-MT-D; § Correctness Properties AC-3.1 to AC-3.4, AC-3.7, AC-3.8
Defect: no P-MT-D phrase comes from D3 step 3b.d's line format, 3b.e (the issue note), 3b.f (never merge a sibling) or step 5's entry rule; deleting any of them from both blocks leaves every row green.
Material-because: AC-3.3, AC-3.4, AC-3.7, AC-3.8 have no assertion that fails when their text is removed (AC-5.3).
Proposed-edit: P-MT-D gains `clean|conflict <files>|error`, `one note on issue X`, `never merge a sibling branch`, `owes no DL-NNN entry`, `one entry is owed` (D3's own words).

### B3 — P-REACT cannot fail when AC-3.5's merged read or AC-3.6's outcomes are removed
Severity: B
Location: design.md § D6 P-REACT; § Correctness Properties AC-3.5, AC-3.6
Defect: `code-merge-reviewer` is in both P-REACT sections today, and `goes first` is met by D4 item 3's "One open → it goes first" alone; deleting the merged branch, the not-merged branch or the `get-pr` read leaves the rows green.
Material-because: AC-3.5 ("then read whether that PR has merged") and AC-3.6 are untested.
Proposed-edit: P-REACT gains `Hold the batch push`, `get-pr`, `mr get`, `Remote Sync again`, `does not wait for that sibling again` (D4 item 3's words).

### B4 — P-SIB-D pins neither AC-2.3's spec read nor AC-2.5's re-check
Severity: B
Location: design.md § D6 P-SIB-D; § Correctness Properties AC-2.1 to AC-2.5
Defect: AC-2.3 has only the negative `git show` / `<ref>:` pins and D2's "its decision log does not yet name" has no phrase, so dropping the spec read (D2 step 2) or the later-sync repeat keeps every row green.
Material-because: AC-2.3 and AC-2.5 have no failing assertion.
Proposed-edit: P-SIB-D gains `diff origin/<main>...<ref>` (not a substring of the `--name-only` form) and `does not yet name`.

### B5 — P-PUSH-D pins the probe but not its exit condition
Severity: B
Location: design.md § D6 P-PUSH-D; § D1 item 2
Defect: a text reading "when `status --quiet` exits 0, push" holds every P-PUSH-D phrase and passes the order check.
Material-because: wrong-behaviour — AC-1.2 (push on exit 1) and AC-1.4 (nothing on any other exit) are untested.
Proposed-edit: P-PUSH-D gains `exits 1` and `any other exit`; D1 item 2 reads "It exits 1 (not declared) → push" and "It exits 0 (declared) or any other exit → push nothing".

### B6 — The unconditional rebase wording is not pinned absent
Severity: B
Location: design.md § D6 "Old phrases (absent)"; § D3 "What leaves the block"; § D5.1 Step 6
Defect: D3 removes "Rebase it onto the freshly-fetched origin/<main>" from both blocks and D5.1 replaces Step 6's "fetch … then `git -C <worktree> rebase origin/<main>`", but neither is listed, so a block or Step 6 keeping the unconditional rebase beside the new merge clause passes.
Material-because: AC-1.6 (a pushed branch is never rebased) is contradicted undetected.
Proposed-edit: add old phrases — both Remote Sync blocks `Rebase it onto the freshly-fetched origin/<main>`; work-issue Step 6 sync `--no-auto-gc then git -C <worktree> rebase origin/<main>`.

### C1 — Three cuts run past their passage
Severity: C
Location: design.md § D6 Sections: Claude auto-work push once; Part 13.1b item 4; 9.7 hook prompt
Defect: the first runs through `# Surviving a full context window`; 13.1b has no item 5, so item 4 runs to `### Part 13.1c`; 9.7 runs through PART 10 to `#### Acceptance Criteria`.
Proposed-edit: prefix the first with `# Research, and the spec process` → H1_END_RE; end 13.1b item 4 at PARAGRAPH_END_RE; end 9.7 at `^#{2,4} `.

### C2 — The matching form of old, kept and order phrases is unstated
Severity: C
Location: design.md § D6 "Phrase groups", "Old phrases", "Kept phrases", "Orders"
Defect: the precedent (`test/test_framework_follow_texts.py` `OLD_PHRASES`) matches with backticks kept, where `rebase on the latest origin/<main>` never matches Step 7's "rebase on the latest `origin/<main>`", so that row could not fail.
Proposed-edit: add "Old, kept and order phrases are matched in the plain text, as the groups are."

### C3 — D1 item 3 spells the verbs UB-1's row forbids
Severity: C
Location: design.md § D1 item 3; § D6 `test_no_spec_approval_text_opens_a_pr`
Defect: "no `create-pr`, no `mr create`" copied into a P-PUSH-D text fails the UB-1 row though it opens nothing.
Proposed-edit: D1 item 3 reads "No PR or MR and no CI wait (AC-1.3): the texts say `no PR or MR` and name no PR or wait verb."

### C4 — work-issue Step 4's chain has no order row
Severity: C
Location: design.md § D5.1 Step 4; § D6 "Orders"
Defect: D5.1 puts the sibling specs into the Tier M/L chain before `spec-phase-review.md`, but only the FIX steps get order rows.
Proposed-edit: add the order row work-issue Step 4 — `REQUIREMENTS → DESIGN`, `sibling specs`, `spec-phase-review.md`.

### C5 — Row phrases outside a group have no named test
Severity: C
Location: design.md § D6 Sections (Part 13.3 disciplines `spec approved and pushed`, work-issue Step 6 sync `SIBLING_MERGE:`, PR step 1 `discipline B point 5`); Tests table
Defect: the Tests table assigns rows by group, so these phrases belong to no test.
Proposed-edit: add "Every phrase a row lists is asserted by the test of the row's first group."

UB-10 checked: no planned edit breaks a pin of the six existing text tests.

## Coverage

| Criterion | Test (D6) | Status |
|---|---|---|
| AC-1.1, AC-1.3, AC-1.5 | spec push, order, opens-a-PR | COVERED |
| AC-1.2, AC-1.4 | spec push | GAP (B5) |
| AC-1.6 | test-merge, replaced | GAP (B6) |
| AC-2.1, AC-2.2, AC-2.4 | sibling specs, order | COVERED |
| AC-2.3, AC-2.5 | sibling specs | GAP (B4) |
| AC-3.1, AC-3.2 | test-merge, order | COVERED |
| AC-3.3, AC-3.4, AC-3.7, AC-3.8 | test-merge, replaced | GAP (B2) |
| AC-3.5, AC-3.6 | reacts | GAP (B3) |
| AC-4.1 to AC-4.3 | push-once, delivery | COVERED |
| AC-5.1, AC-5.2, AC-5.4 | module, CI tests leg | COVERED |
| AC-5.3, UB-2 | module, unchanged | GAP (A1, B1) |
| UB-1, UB-4 to UB-7, UB-9 | opens-a-PR, unchanged, no-gate | COVERED |
| UB-3, UB-8, UB-10 | verifier diff, `test_tdd_gate.py`, CI | COVERED |

Verdict: NOT-READY
A=1 B=6 C=5 D=0
