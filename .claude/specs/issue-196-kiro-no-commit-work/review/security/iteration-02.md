# Security review — design iteration 02 (delta) — issue #196

## Prior findings

### B1 — RESOLVED
design.md § C2: the FIX row ends "IMPLEMENT's batch boundary pushes nothing: the fragment's "Push the branch ONCE" and
FIX's "ONE push" are PR step 3's push, the branch's first". The PROOF_GATE row reads "It runs no push. The whole-suite
verdict is the pre-push hook's local run (#179) at PR step 3's push, which refuses the push on a red suite". KT8 adds
"pushes nothing" and "the branch's first" (DL-018). AC-5.2's "first pushed at PR step 3" now holds across the flow.

None of the other push sites pushes the branch before PR step 3's `get --disclosure` in a no-commit install:
- The SPEC PUSH paragraph (`clients/kiro/agents/issue-work-orchestrator.md` `## FIX`) and the "Commit the reviewed spec
  artifacts" bullet of `auto-work.md` are replaced by the FIX row ("no spec commit and no spec push") and by C4's row.
- The push and red-run re-push in `clients/common/phases/spec-phase-implement.md` § "Batch boundary", and the push
  sentences in FIX's M/L and S brackets, are covered by the FIX row.
- VERIFY: `adversarial-verifier.md` step 1 reads the CI run of the pushed SHA and says "Run the suite locally only
  when no CI run exists for the SHA". It pushes nothing. `code-merge-reviewer.md` says "NEVER push".
- Remote Sync step 2: a branch that is not pushed is rebased, and nothing is pushed. Step 3b test-merges with
  `git merge-tree` and says "never merge a sibling branch into this one". PR step 1's sibling hold is lifted by the
  "PR steps 1, 2, 4" row.
- `# Resume protocol`: "mid-FIX" continues the pipeline under the FIX row. The needs-rework re-push follows QUEUE,
  which the no-commit flow does not run. A resumed PR phase comes back to PR step 3, and its check runs before the
  push.
- `continue-work.md` holds no push verb. Its Step 4 no-commit clause (C5) waits only on an open pull request.
- `close-session.md`:
  - Step 3's "push once" fixes the CI run of the session's own PR or MR, which exists only after the check passed.
  - Step 6's unpushed-work assertion is replaced by C6's Step 6, which "pushes nothing".
  - Step 1's "FINISH IT NOW" resumes the recorded phase, so PR step 3's check runs again.
- The always-loaded Kiro steering (`ci-owns-the-test-suite.md` "The spec push is the one exception",
  `remote-ci-must-pass.md`) describes the spec push with no no-commit clause. The Claude twin's shipped
  `clients/claude/rules/ci-owns-the-test-suite.md` has the same gap. Neither text runs the push: the FIX paragraph
  does, and the FIX row removes it. This is no finding.
- The 9.7 `git-push.kiro.hook` in `prompts/setup-kiro.txt` is `userTriggered`, so only the operator runs it.
- The pre-push hook's no-commit branch (`templates/githooks/pre-push`, the leak guard of #176 and then the full checks
  of #179) stays the mechanical backstop for AC-4.1 at PR step 3's push.

### C1 — RESOLVED
The design.md § C2 "PR step 3" row now reads "Any other exit: no push and no pull request; the step stops, its
standard error quoted in the `AWAITING_USER` line". requirements.md AC-5.2 carries the same sentence.

## New findings

### C2 — KT8 pins no phrase of AC-5.2's other-exit sentence
Severity: C
Location: design.md § Testing strategy, Text pins, row KT8; § Traceability, row AC-5.2
Defect: The `required` and `unasked` bullets satisfy every phrase KT8 reads, and KT8 is the only test Traceability
maps AC-5.2 to. So deleting the "Any other exit" bullet that C1 added leaves KT8 green.
Proposed-edit: append to KT8's "Sites and phrases" cell: `; together: "any other exit", "no push and no pull
request", "standard error"`.

CLEAN
Verdict: READY
