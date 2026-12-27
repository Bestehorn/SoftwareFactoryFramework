# Design review — consolidated — iteration 01 (issue #105)

Lanes: spec-review B3 C6 D3; standards B3 C4; test-architect A1 B6 C5; best-practice B1 C3; security B1 C1;
devops B1 C6 D1. Distinct material findings after merging duplicates: 1 A (already resolved), 16 B → 11 root causes.
Verdict: NOT-READY.

## Disposition of the A and B findings

1. **Sibling names are unsafe and carry `origin/`** — security B1, best-practice B1, devops DO-3. Apply DL-013:
   the name filter, single quotes, the lookup name without `origin/`, `--body-file` for the note.
2. **The hold under the steward is useless** — devops DO-1 (B), DO-2 (C). Apply DL-012: hold only under
   `merge: direct`; under the steward the queue orders; name the direct-mode race.
3. **GitLab sibling lookup includes closed issues** — standards B1: `issue list --state opened --labels <label>`.
4. **`clients/claude/commands/issues-work.md` lifecycle still rebases** — standards B2 = spec-review B2: edit it,
   list it in § Files and the scope paragraph, add its D6 row and old phrase `PR (rebase,`.
5. **Step 5 still appends a decision-log entry at approval** — standards B3: remove the clause (rule 4, a phase
   transition owes no entry).
6. **setup-claude Part 6.1 "Commit often; push once." is a Where location** — spec-review B1: bring it into AC-4.1,
   D5.4 and D6 (P-EXC), out of Out of scope, UB-4 and D5.7.
7. **Phrases that cannot fail** — test-architect B2, B3, B4, B5, spec-review B3: add the pins each proposes
   (`clean|conflict <files>|error`, `one note on issue X`, `never merge a sibling branch`, `owes no DL-NNN entry`,
   `one entry is owed`; `Hold the batch push`, `get-pr`, `mr get`, `Remote Sync again`, `does not wait for that
   sibling again`; `diff origin/<main>...<ref>`, `does not yet name`; `exits 1`, `any other exit`). Adapt the hold
   phrases to DL-012 (direct only) and the names to DL-013's quoting.
8. **work-issue Step 7 UB-2 rows have no section** — test-architect B1: add the two rows it proposes.
9. **The unconditional rebase wording is not pinned absent** — test-architect B6: add its old phrases.
10. **test-architect A1** — RESOLVED before consolidation: the current design.md § D6 kept phrase is
    `Then monitor that run to a terminal state` alone (the lane read the version saved before 23:15:41Z).

## C and D findings — apply as restatements unless noted

- spec-review C1 (`docs/design/agents/issue-work-orchestrator.md` into § Files), C2 = test-architect C3 (D1 item 3
  names no PR verb), C3 = devops DO-4 (D0 `_judge_push`), C4 + standards C1 + spec-review D3 (cite DL-009..DL-013,
  prompts.md records them, drop the host git version from D0), C5 = standards C4 (Self-check reads "Before the batch
  push" in both copies), C6 (UB-10 "every test under `test/` that reads an edited file"), D1 (9.4 and 9.5 to 9.7),
  D2 (outage clause in D5.3's Claude bullet).
- standards C2 (`list-issues` default page limit: name the limit flag the wrapper has), C3 ("ask ONCE" half of the
  lapsed-credential handling in D1 item 3).
- test-architect C1 (three cut ends), C2 (old/kept/order phrases matched in the plain text), C4 (Step 4 order row),
  C5 (every row phrase asserted by the test of the row's first group).
- best-practice C2 = devops DO-5 (GitLab branch pipelines run by default; delivery §2 sentence and Operability),
  C3 (Remote Sync integrates on a clean worktree: commit first).
- devops DO-6 (revert note in Operability), DO-7 (git 2.38 residual), DO-8 (refused-push wording of the note).
- best-practice C1 (GitLab merged-results lookup by `mr checks`) — NOT APPLIED: the worker's own PR wait uses the same
  run lookup today; changing only the sibling's would make the two waits differ.

## Scope

No finding adds a requirement; each is a restatement, a removal, or a location the issue's Where already names.

# Iteration 02 (delta) — consolidated

Lanes: spec-review READY (D1); standards READY (C5 C6 C7); devops READY (0); best-practice READY (C4 D1);
security NOT-READY (B2 C2); test-architect NOT-READY (B7 C6 C7). Every iteration-01 finding RESOLVED in all lanes.
Open material findings: 2 B, 2 root causes. Verdict: NOT-READY.

1. **security B2** — the sibling's spec path reaches the `spec-author` brief unfiltered: apply its proposed edit (the
   brief carries the spec text from D2 step 2 with `<branch>@<sha12>`, never a path to read or run a command on; one
   sentence in Security Considerations).
2. **test-architect B7** — the GitLab note transport is unpinned: add the pin `issue comment <iid> --body`.

Apply as restatements: security C2 + test-architect C7 (pin both alphabets: `holds only letters, digits` and
`_, - and /` or the equivalent plain-text form), test-architect C6 (order rows `exits 1` → push → `any other exit`;
`merge: direct` → `Hold the batch push`), standards C5 (the body file goes under the worktree's `tmp/`), C6 (the
`--limit` wording), C7 (`keep-git-clean.md` into D5.7 as read and left), best-practice C4 (D0 `%(refname:short)`
wording) and D1 (delivery §2 sentence narrowed as proposed), spec-review D1 (AC-1.5 mapping row).
Next: security and test-architect re-review the fix (iteration 03); the four READY lanes are not re-dispatched
unless the fix touches their findings.

# Iteration 03 and tasks iteration 01

Design iteration 03: security READY (C3 C4 D1), test-architect READY (C8 D1); all applied; design approved (DL-015).
Tasks iteration 01: spec-review READY (C1 C2 D1-D3), test-architect NOT-READY (B1 C1 C2); every item applied as
proposed by the conductor (DL-016). Tasks approved.

# VERIFY 01 (implemented diff 48c7035..1815bf6) — consolidated

Lanes: security READY (C1 C2); devops READY (DO-V1 DO-V2 DO-V3, all C); standards NOT-READY (B1; C1 C2 C3; D1-D3);
test-architect NOT-READY (B1 B2; C1); adversarial-verifier REFUTED (R1-R3; mutants M1-M7 killed). Distinct material
findings: 3 (verifier R1 and R2 = test-architect B1, R3 = B2), 2 root causes: (1) two clauses (AC-2.4, AC-1.5) whose
pinned phrases also occur elsewhere in the section, (2) a design doc this change made stale. Fixed in aa11203 (DL-017):

1. **Unpinned clauses** — test-architect B1, B2, C1 and verifier R1-R3: the lanes' pins `Evidence: <branch>@<sha12>
   and the sibling's spec path`, `spec-approved note` and `None open`, with design.md D6 updated to match.
2. **The stale "PR rebase step"** — standards B1 = devops DO-V1: `docs/design/agents/code-merge-reviewer.md` now reads
   "the PR step's integration"; D5.6 and § Files name it.

Applied as restatements: security C1 = standards C1 (the quoted GitLab `--body` in both Claude texts), standards C3
(the FIX chains of the orchestrator design doc), D1, D2, D3. Declined: standards C2, because the wave stays two
commits. Routed: security C2 and DO-V2 become findings-ledger rows; DO-V3 is left out (the line format is frozen).
Green after the fixes: evidence/green/verify-fixes-01.txt, 1055 passed. Next: VERIFY 02, a delta pass by the
verifier, the test-architect and the standards lane.

# VERIFY 02 (delta, at aa11203) — consolidated

Verifier VERIFIED (R1, R2 on both clients, R3 and the three none-open mutants all killed). Test-architect READY (A=0
B=0; all 35 coverage rows COVERED). Standards NOT-READY on one new B2: the fix commit's subject was 75 characters, over
the 72-character cap. The branch was unpushed, so B2 is fixed by rewording that subject (190878b). The tree is
unchanged (`aa11203^{tree}` = `190878b^{tree}` = 2d1a633), so both delta verdicts hold for 190878b. Standards D4 (the
DL-017 Decision line is four sentences) is not applied, because the log is append-only. Open A/B: none. VERIFY closed.
