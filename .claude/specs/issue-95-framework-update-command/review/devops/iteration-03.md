# DevOps / IaC review — issue #95 design, iteration 03 (delta)

Scope: my iteration-02 finding OPS-B4, and the text fix round 2 changed (D7's `dequeue-pr`, D9 step 2's
`utc_stamp()`, D11 item 7, the last Residuals line), read for CI, delivery and operability. There is still no IaC.

## Resolution

| Finding | Judgement | Evidence (the text that now stands) |
|---|---|---|
| OPS-B4 | RESOLVED | D11 item 7: "On the `reverify` route no PR opens: the run deletes `framework-update-<tag>` (`delete-remote-branch` / `delete-branch`), which `take` pushed at the trunk's tip for this claim, removes the worktree and the local branch as item 6 does, keeps the tracker claim for the verdict (`.claude/docs/delivery.md` §3 step 5, §5), releases the local lock and goes on at refresh → LOAD_ISSUES." Every artefact my finding named now has its ending. |

The mode-neutral ending ("the verdict", not "the verdict watcher"), mode by mode:

- `steward` + `watcher`. The watcher returns N with `verification-failed` and `needs-rework`, and releases the claim
  (delivery.md §4). SELECT's `take` claims N again. On the `reverify` route, the steward's tick removes the label and
  redeploys the trunk (`merge_steward.py` `Steward.reverify`). The deploy's `verdict` then judges every open issue
  labelled `verification-failed` whose landing line is an ancestor (the `merge_steward.py` header). The result is a
  close, `needs-closeout` with the claim released, or a second return with the claim released. So a verdict disposes
  of the kept claim, as §3 step 5 says. `/close-session` agrees. Step 6 says "A handed-off issue keeps its tracker
  claim until the watcher verifies it". Step 7 defines handed-off as "landed, only `(post-deploy)` items open", and an
  update issue's body has no checklist. The ending holds.
- `direct` + `watcher`. `record-landing` puts the same labels on N, and the same `verdict` job judges it. The ending
  holds.
- `steward` + `none`. The landing closes N (§3 step 5), and nothing returns a landed issue, so returned work never
  reaches this route. The ending holds, because the route is never taken.
- `direct` + `session`. No steward or watcher writes `needs-rework`, and `Steward.reverify` returns at once
  (`if self.s.verification != "watcher": return`). The route can be reached only when an earlier run's RESOLVE left N
  open with its claim released, or through the `take` residual that is already accepted. On that path the kept claim
  waits for a verdict that nothing gives. This is a clarification, not a gate: OPS-C6 below.

Git state, in every mode, is consistent with `keep-git-clean.md`:
- The remote branch is deleted, and it carries no commit of its own. `Taking._take` pushes the trunk's `tip` when the
  branch is absent, and also when the branch it read is an ancestor (`_takeover_commit`). update.txt step 2 stops
  before any edit.
- The worktree and the local branch go as item 6 says.
- The local lock is released.
- The kept claim also stops this run from selecting N again within its own loop. SELECT selects an update issue only
  "with no live claim (`claim-check` exits 3)" (`clients/claude/agents/issue-work-orchestrator.md` SELECT), and
  `Taking._refusal` refuses a live claim.

## The changed text, checked for new A or B defects

- D7 `dequeue-pr <P> --reason '<why>'` matches both wrappers' usage, `dequeue-pr <pr_number> --reason "..."`
  (`github_wrapper.py` and `gitlab_wrapper.py` module docstrings, `STEWARD_REASON`). Correct.
- D9 step 2 `utc_stamp()` is a test seam. The stamp `%Y%m%dT%H%M%SZ` uses only letters and digits, which are valid in a
  ref name. Two runs in the same second meet the empty lease's refusal, and Operability's re-run covers that. It has no
  operational effect.
- D11 item 7: covered above.
- The last Residuals line records a residual and points to its ledger rows. It changes no deploy, CI or runtime step
  of this design.

No new A or B defect.

### OPS-C6 — C — the `reverify` route's kept claim under `verification: session`
Severity: C
Location: design.md § D11 item 7, "keeps the tracker claim for the verdict (`.claude/docs/delivery.md` §3 step 5, §5)"
Defect: Under `verification: session` nothing gives that verdict. No watcher runs (delivery.md §1, `direct` +
`session`: "the worker" verifies), and `Steward.reverify` returns unless `verification == "watcher"`. So a run that
takes this route leaves a landed N open, holding a claim and a `reverify` label that nothing acts on. AC-4.7's first
clause closes a landed N "as any issue of the run closes under `delivery.verification`", which under `session` is
RESOLVE.
Evidence: `src/payload/scripts/merge_steward.py` `Steward.reverify`; `.claude/docs/delivery.md` §1 table and §4;
requirements.md AC-4.7; D11 item 7's first sentence ("RESOLVE under `session`").
Proposed-edit: in D11 item 7, after "releases the local lock and goes on at refresh → LOAD_ISSUES.", add: "Only
`verification: watcher` returns a landed issue and consumes `reverify` (`merge_steward.py` `Steward.reverify`). Under
`session` this stop is RESOLVE's instead: the run verifies the trunk's run and closes N, as AC-4.7's first clause
says."

Verdict: READY — 0 A, 0 B, 1 C (new: OPS-C6), 0 D. Iteration-02 B findings: 1 of 1 resolved (OPS-B4).
CLEAN
