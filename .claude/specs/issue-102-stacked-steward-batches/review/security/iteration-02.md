# Security review — issue #102 design, iteration 02 (delta)

Lane: security. Reviewed the fix sites: design.md § D2 (`_stack`), § D3 (the setting-1 solo slot), § D9 (all four
bullets), § Security Considerations, § Residuals, checked against `merge_steward.py` (`finish`, `land`,
`_landed_upto`, `_finish_solo`, `_judge_solo`, `after_batch_landed`, `deploy_guard`) and the GitLab template's DEPLOY
SUPERSESSION comment.

## Iteration 01 findings

- SEC-C1: resolved. "Each batch is placed once", and a batch that no chain start reaches is placed as a chain of its
  own, so `_stack` returns a finite list holding every ordinary batch. In D6, `below` finds only batches already
  appended to `flight.stack`. A loop batch's base is its own train or the train of another loop batch, and that batch
  is abandoned, never appended, so `below` is None for every loop batch. The walk ends.
- SEC-C2: resolved. A completion noted after a push in the same tick is an ancestor of the trunk fetched after that
  push, and that trunk is the pushed SHA unless the trunk moved outside the queue. `is_ancestor(sha, _landed_tip)`
  therefore keeps the real landing.
- SEC-C3: resolved. The Trailers bullet and the Residuals entry say what iteration 01 proposed.
- Merged D9 rule: consistent. The only writer of `_landed_tip` is `after_batch_landed(target.sha)`, and
  `target.sha` is either a train `land` pushed after the green prefix, `_still_landable`, the exact-base guard and
  `is_ancestor(trunk, target.sha)`, or a train the trunk already holds. So no untested commit reaches
  `trigger_deploy`.
  - The reset right after a push covers both a later `False` and an exception between the push and
    `after_batch_landed`. In both cases `_deploy_landed` dispatches nothing older than the push. The next tick
    completes the push through `_landed_upto` and deploys it, and that commit contains the earlier landings of the
    tick, whose handed trains were deleted with their records complete.
  - Once `land` returns False, the walk breaks and `_finish_solo` waits (`settled` False), so no steward-built train
    notes a SHA after the reset.
  - With steward-built branches only, a completion is always first in the walk. D6 breaks on an incomplete landing,
    which leaves it at the chain start for the next tick. So no landing earlier in the same tick is dropped.
  - A non-tip SHA can be noted only through a branch the steward did not build. Two cases: a second solo-marked
    branch completed after the reset, or an on-trunk commit that is not comparable with the noted one, which can
    happen only once the trunk has moved outside the queue. `deploy_guard` refuses that SHA (`sha == trunk`, else
    `EXIT_REFUSED`). This is the "redirect its deploy" exposure that the Trailers bullet already names, so it is not
    a new finding.

## Other changed text

- D3 setting-1 solo slot: `len(flight.stack) + (1 if flight.solo and slots == 1 else 0) < slots`. At setting 1 this
  holds a solo train exactly as today's `finish` returning True does. Above 1, `solo_allowed=first and not
  flight.solo` still builds at most one solo train, and a base is only ever an entry of `flight.stack`, which holds no
  solo batch, so I6 holds. A foreign solo-marked branch can hold the slot or delay a real retry until D8 judges and
  deletes it. Today any foreign train in flight already stops every plan (`finish` returns True). No new risk.
- D9 and D13 GitLab sentence: it agrees with the template's DEPLOY SUPERSESSION comment (`resource_group:
  deploy-{{ENVIRONMENT}}`, "Prevent outdated deployment jobs", verification by ANCESTRY). GitLab documents that the
  setting stops "older deployment jobs from running when a newer deployment job is started"
  (docs.gitlab.com/ci/environments/deployment_safety/), so k trunk pipelines from one tick cannot roll the
  environment back. Consecutive ticks already start consecutive trunk pipelines today. No new risk.

### SEC-D1 — D2 says D6 abandons a loop batch, but D6 completes one whose train is on the trunk
Severity: D
Location: design.md § D2 (`Steward._stack`)
Defect: "is placed as a chain of its own, so D6 abandons it" does not hold when the trunk already holds one of the loop
batch's trains. D6 abandons only `if not landed_upto`. `_landed_upto` counts any train that is the trunk or an
ancestor of it, and a foreign branch can point its last train at a trunk commit. D6 then takes the completion path.
The walk still ends, so the security point of SEC-C1 stands.
Proposed-edit: replace "is placed as a chain of its own, so D6 abandons it" with "is placed as a chain of its own, so
D6 takes it as any chain start (with none of its trains on the trunk, it abandons it)".

CLEAN
A=0 B=0 C=0 D=1
Verdict: READY
