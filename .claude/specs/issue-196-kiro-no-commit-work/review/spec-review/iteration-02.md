# Spec review — design iteration 02 (delta, spec lane)

## Iteration-01 A/B findings

| Finding | Status | Evidence |
|---|---|---|
| spec B1 | resolved | AC-2.8 now ends with AC-2.5's exception. C2 Close-out, C4 Non-negotiable 5 and C7 § 8.29 worktree bullet carry "but for PREPARE's failure path". KT7 pins it in the section, NN5 and § 8.29 (DL-017). |
| spec B2 | resolved | AC-5.8's last sentence and UB-1 are restated, and so are C5's `/goal` row and C7's PART 8A.5 row. KT11 is inverted, and DL-016 supersedes DL-002 (d). Both `/goal` sentences exist: `clients/kiro/prompts/continue-work.md` intro and setup-kiro 8A.5's `@continue-work` paragraph. |
| test A1 | resolved | "Loading" and "The world" now register each module under a key of its own. The precedents hold: `test/test_kiro_no_commit_texts.py` `_load_helpers` sets `sys.modules[HELPERS_MODULE]` before `exec_module`, and `e2e_kiro_no_commit.py` `_load_by_path` does the same. |
| test B1 | resolved | KT1: "a ledger row of the findings ledger". KT2: one sentence in pin order (`LOCAL_LOCK_ONLY` = "local lock only", `OWNER_STATE` = "whatever its owner's state", `test/test_no_commit_work_texts.py`). KT5: one sentence. KT7 exit 2 follows `KEPT_ITEMS` order and has `PUSHES_NOTHING`. KT9: "leaving out". KT10: `END_STATE` is in the PR step 6 row. |
| test B2 | resolved | KT8 and KT10 gain the phrases, and each is present in the C2 row it pins. |
| security B1 | resolved | FIX and PROOF_GATE rows restated. KT8 pins "pushes nothing" and "the branch's first" (DL-018). The pre-push refusal exists (`templates/githooks/pre-push`, #179 AC-4.2 docstring). The fix opens B1 below. |

The spec lane's C1 to C4 were applied: AC-5.2 with the PR step 3 row, AC-5.7 with C6 Step 6, the QUEUE row with the
Resume protocol, and the KT5 and KT10 phrases.

### B1 — No no-commit text says what IMPLEMENT's batch boundary waits on before VERIFY, and FIX's chain puts the pull request first
Severity: B
Location: design.md § C2, table row FIX (its last sentence, DL-018)
Defect: The row equates FIX's "ONE push" with PR step 3's push. It leaves the rest of the chain that phrase sits in
unreplaced. `## FIX` step 2 reads "ONE push once the report, the issue note and the ledger rows are written; the PR's
CI verdict awaited in the FOREGROUND, bounded) → VERIFY". `spec-phase-implement.md` § "Batch boundary" steps 2 and 3
wait for "the run" and go "Green → VERIFY". In a no-commit install no run exists before PR step 3. Read with the row,
"the PR's CI verdict awaited → VERIFY" is PR step 6's wait. The texts therefore allow PR steps 3, 4 and 6 before VERIFY,
PROOF_GATE and DOCUMENT. That breaks the outer loop's `FIX → PROOF_GATE → DOCUMENT → PR`, and the PROOF_GATE row's
"at PR step 3's push" comes after PROOF_GATE.
Material-because: AC-5.6 (PROOF_GATE's whole-suite verdict is the pre-push hook's run), not the target's CI run that
this reading feeds VERIFY and PROOF_GATE. Also wrong-behaviour: the pull request reaches the maintainers before the
verifier's verdict, and DOCUMENT's commit then needs a second push.
Proposed-edit: replace the FIX row's last sentence with "IMPLEMENT's batch boundary pushes nothing and awaits no run:
the fragment's "Push the branch ONCE" and FIX's "ONE push" are PR step 3's push, the branch's first, and their CI wait
(the fragment's steps 2 and 3, FIX's "the PR's CI verdict awaited") is PR step 6's. VERIFY follows the last wave's
commit with no CI run id, `adversarial-verifier` taking the case its step 1 names, no CI run for the SHA." KT8's section
phrases add "awaits no run". This restates a pin and adds no criterion, and KT8's "pushes nothing" and "the branch's
first" stay matched.

### D1 — The keep rows' exception does not say the lock stays
Severity: D
Location: design.md § C2 Close-out row, § C4 Non-negotiable 5, § C7 § 8.29 worktree bullet
Defect: "but for PREPARE's failure path, which removes a worktree the step could not install" qualifies the whole keep
sentence, lock included. AC-2.8's exception "removes the worktree and its branch and keeps the local lock". PREPARE
step 2's "the local lock is kept (DL-014)" settles it at the site.
Proposed-edit: in the three rows, "which removes a worktree the step could not install and its branch, and keeps the
local lock".

## Author's open point (what VERIFY waits on)

It is material: B1 above. The precedent is the Claude twin, in two places. `clients/claude/commands/work-issue.md`
Step 6 runs `adversarial-verifier` right after the waves, before any push, in both modes ("The regression verdict for
the whole batch is the CI run after Step 7's single push"). `clients/claude/agents/issue-work-orchestrator.md`
`# The no-commit install` says "PROOF_GATE's whole-suite verdict is the pre-push hook's local run (#179)". So VERIFY waits
on nothing. `clients/kiro/agents/adversarial-verifier.md` step 1 already covers a missing run: "Run the suite locally
only when no CI run exists for the SHA".

A restatement of the existing FIX row resolves it. That row holds DL-018's batch-boundary sentence and sits where the
chain is. The PROOF_GATE row is correct as written and needs no change, and no VERIFY row is needed. The edit adds no
acceptance-criterion id, requirement or mechanism: it states how AC-5.2 and AC-5.6 bear on the fragment's wait, as
the Claude `/work-issue` Step 6 does.

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
