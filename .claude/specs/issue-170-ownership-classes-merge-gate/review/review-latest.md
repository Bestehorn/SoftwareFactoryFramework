# Review — design iteration 03 (delta aggregate)

Six lanes, delta review, dispatched in parallel on `requirements.md` (21,335 B) and `design.md` (68,475 B), committed as
`f2d2bbb`. Every iteration-02 A and B finding is closed in every lane. Verdict: READY.

| Lane | A | B | Verdict |
|---|---|---|---|
| spec-review-agent | 0 | 0 | READY |
| test-architect | 0 | 0 | READY, TEST-READY (45 criteria, 0 GAP) |
| standards-reviewer | 0 | 0 | READY |
| best-practice-reviewer | 0 | 0 | READY |
| security-reviewer | 0 | 0 | READY |
| devops-iac-reviewer | 0 | 0 | READY |

Combined A+B = 0 against the current artefacts, and the coverage has no GAP row: the readiness gate holds. The C/D
findings below are applied in ONE `spec-author` pass (restate, clarify, tighten, delete — never add), checked by the
conductor, and the design is approved without another panel round.

## C/D findings applied in the closing pass

- `test_reftable_head_is_asked_of_git`: assert the fixed argument list and that the call runs in the target's own
  worktree; the status-0 case's oracle is the branch `main`, and a stub returning `refs/heads/framework-update-v1` is
  allowed (security N3-C2, test-architect C1, spec-review C2).
- `test_apply_keeps_project_class_and_reason` covers an owned `CLAUDE.md` that the target's `structured` member does not
  name (test-architect C2).
- D9's "Project" bullet is restated to keep an owned structured file's record, as AC-1.2 and D10 do (spec-review C1).
- The existing #171 Residual line names the controls such a rollback removes: the `Read(./credentials/**)` deny rule,
  the `credentials/*` lines of `.gitignore`, and the dispatcher hook groups (security N3-C1).
- Operability "Logs" states that the gate writes no log line of its own and that an overlay that no longer applies, or
  an unparsable settings copy, shows as `changed since install` with no reason (devops C4).
- Security Considerations states that `apply` adds no `deny` rule to a customised settings file (security N-C2).
- The allow/ask citation points at the permissions page (best-practice N-D1).
- Two paragraphs the iteration-02 edits left badly wrapped are rewrapped (spec-review D1).

## Not applied

- Security N-C1 (read the branch only for a judged path): a change to the gate's order of work, not a restatement; the
  gate's fail-open result is the same either way. Left as is.
</content>
