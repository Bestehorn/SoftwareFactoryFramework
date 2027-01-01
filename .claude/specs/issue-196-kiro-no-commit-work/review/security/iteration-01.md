# Security review — design iteration 01 — issue #196

### B1 — A no-commit Kiro session can push the issue branch before the disclosure check
Severity: B
Location: design.md § C2, "The no-commit install" table, rows FIX and PROOF_GATE; requirements.md AC-5.2
Defect: The section replaces only FIX's SPEC PUSH. Two earlier pushes stay in force. First, the implement fragment's
batch push: `## FIX` says "Read the phase fragments under `.kiro/specs/_workflow/phases/` and follow them", and
`clients/common/phases/spec-phase-implement.md` § "Batch boundary — push ONCE" says "After the last wave is committed:
1. Push the branch ONCE ... Green → VERIFY". FIX's own M/L bracket repeats it ("ONE push once the report, the issue
note and the ledger rows are written ... → VERIFY"). Second, the section's PROOF_GATE row makes the whole-suite verdict
"the pre-push hook's local run (#179)". Only a `git push` produces that run, and PROOF_GATE comes before DOCUMENT and
PR. So the texts as designed push before PR step 3's `get --disclosure`, which contradicts AC-5.2's "first pushed at
PR step 3".
Material-because: security — with the disclosure answer `required` or `unasked`, the branch reaches the maintainers'
remote. That irreversible outward act is what DL-006 adds the check to prevent ("the branch is already on the target
when it refuses"), and nothing mechanical stops it (`docs/findings-ledger.md` row "disclosure stops are text-only: the
pre-push hook reads no disclosure").
Proposed-edit:
- FIX row, append: "IMPLEMENT's batch boundary pushes nothing: the fragment's 'Push the branch ONCE' and FIX's 'ONE
  push' are PR step 3's push, the branch's first."
- PROOF_GATE row, replace its statement with: "It runs no push. The whole-suite verdict is the pre-push hook's local
  run (#179) at PR step 3's push, which refuses the push on a red suite." (`templates/githooks/pre-push`: "In a
  no-commit install, the full checks did not pass (#179 AC-4.2): the push is refused as a red suite refuses".)
- KT8's section phrases add "pushes nothing" and "the branch's first" (a restated pin, no new criterion).

### C1 — PR step 3's row leaves out the twin's stop on any other exit
Severity: C
Location: design.md § C2 table, row "PR step 3"
Defect: The row names only the outputs `not-required`, `required` and `unasked`. The Claude twin
(`clients/claude/commands/work-issue.md`, No-commit install block, Step 7) adds "Any other exit stops the step, its
standard error quoted". That clause covers a record whose `disclosure` member holds another value:
`install_mode.read_disclosure` refuses it, while PREPARE's plain `get` (`read_mode`, mode only) accepts it.
Proposed-edit: append to the row: "Any other exit: no push and no pull request; the step stops, its standard error
quoted in the `AWAITING_USER` line."

NOT-CLEAN (0 A, 1 B)
Verdict: NOT-READY
