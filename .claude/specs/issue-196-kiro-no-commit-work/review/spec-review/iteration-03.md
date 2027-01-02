# Spec review — design iteration 03 (delta, spec lane)

## Iteration-02 findings

| Finding | Status | Evidence |
|---|---|---|
| spec B1 | resolved | C2's FIX row now ends with the proposed sentence: the batch boundary "pushes nothing and awaits no run", the fragment's and FIX's CI wait "is PR step 6's", and "VERIFY follows the last wave's commit with no CI run id". KT8 adds "awaits no run" (DL-020). The sources bear it out. `spec-phase-implement.md` § "Batch boundary" steps 2 and 3 hold the wait and "Green → VERIFY". The orchestrator's `## FIX` step 2 holds "the PR's CI verdict awaited … → VERIFY". `clients/kiro/agents/adversarial-verifier.md` step 1 says "Run the suite locally only when no CI run exists for the SHA". `work-issue.md` Step 6 runs the verifier before Step 7's single push. So the loop reads FIX (IMPLEMENT, VERIFY, EVIDENCE_REPORT) → PROOF_GATE (no push) → DOCUMENT → PR step 3 (the first push, with the pre-push hook's suite) → PR step 6 (the CI wait). |
| spec D1 | applied | C2 Close-out, C4 Non-negotiable 5 and C7 § 8.29's worktree bullet each read "which removes a worktree the step could not install and its branch, and keeps the local lock". |

## The other lanes' iteration-02 fixes, checked for spec consistency

- test B3: consistent. KT6 now reads "not run", "no-commit mode", "carried install", "excluded". That is the word order
  of C2 MERGE_CLEANUP step 2, of C6 Step 6's parenthesis and of AC-2.7.
- test B4: consistent. KT8's group ("PROOF_GATE", "runs no push") is matched by the PROOF_GATE row's "It runs no push".
  Its group ("IMPLEMENT's batch boundary", `PUSHES_NOTHING`, "the branch's first") is matched in order by the one
  sentence the FIX row now holds. That sentence has no sentence end before "is PR step 6's." (the twin's
  `SENTENCE_END_RE` is `(?<=[.!?])\s+`), and `PUSHES_NOTHING` is "pushes nothing" (`test/test_no_commit_work_texts.py`).
  The Claude twin's section opens its bullets with the part's name ("PROOF_GATE's whole-suite verdict is …"), so a Kiro
  bullet written the same way ("PROOF_GATE runs no push.") holds the group.
- test B5: consistent. KT5's failure path reads "the local lock is kept", which C2 PREPARE step 2's last sub-bullet
  holds. KT5's Criteria and the Traceability AC-2.8 row ("KT5, KT7") now name AC-2.8, and AC-2.8's exception clause
  is "keeps the local lock".
- test C5, C6, C7 and security C2: applied. C4's lead-in now says each statement opens with "In a no-commit install,".
  C2's CAN CLOSE bullet ends "in a no-commit install". KT10 has the two in-order groups, and KT11 first asserts exactly
  one committed `/goal` sentence. `continue-work.md` and `setup-kiro.txt` 8A.5 each hold one today. KT8 has the
  "any other exit" group, which the PR step 3 row's fourth bullet matches in order. No acceptance-criterion id and no
  requirement was added.

## New findings

### D1 — The FIX row's statement cites a path and a decision id the shipped Kiro text cannot resolve
Severity: D
Location: design.md § C2, table row FIX (its last sentence)
Defect: The statement ends "(precedent: `clients/claude/commands/work-issue.md` Step 6; DL-020)". C2 says each row's
statement becomes a bullet of the shipped section. An installed Kiro target holds no `clients/` tree and no copy of
this spec's decision log. `clients/kiro/agents/issue-work-orchestrator.md` names no `clients/` path and no `DL-` id
today (Grep: no matches).
Proposed-edit: end the statement at "no CI run for the SHA.", and keep the precedent in DL-020's Evidence, where it is
already recorded.

CLEAN
Verdict: READY
