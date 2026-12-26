# Security review — issue #102 design, iteration 01

Lane: security. Reviewed: `requirements.md`, `design.md` (D2 to D9, D13, D15, Security Considerations),
`decisions/decision-log.md`, against `merge_steward.py` and the two steward CI templates.

### SEC-C1 — `_stack` has no rule for a batch whose bases loop back to itself
Severity: C
Location: design.md § D2 (`Steward._stack`)
Defect: D2 places "the batch whose base is a chain's last train" after that chain, and it does not say that a batch is
placed only once. Branches the steward did not build can form a loop. One case is a batch P whose train 1 has
`Steward-Base` set to the SHA of P's own train 2 (train 2 is made first). P then starts a chain, because its base is no
OTHER batch's last train, and D2's rule makes P follow itself. The other case is two batches, each based on the
other's last train. Neither of them starts a chain, so `_stack` never returns them and D6, which walks only what
`_stack` returns, never abandons them.
Evidence: `trains_in_flight` takes `base` from `Git.trailers` of every ref that `TRAIN_REF_RE` matches under
`train_prefix`, and it does not check who pushed the ref. D6 `for trains in _stack(ordinary=ordinary)`. A tick that
never stops runs until the job's timeout (`timeout-minutes: 20`, `templates/ci/github-merge-steward.yml.template`).
This is C, not B: only someone who can push such a branch can build the loop, and that person can already have a
commit landed (SEC-C3).
Proposed-edit: in D2, after "and batches with one base in id order", add: "Each batch is placed once. A batch that no
chain start reaches (its bases loop back to itself, which only a branch the steward did not build can do) is placed as
a chain of its own, so D6 abandons it."

### SEC-C2 — "the tick's newest recorded landing" goes by walk order, and a later completion takes over the deploy
Severity: C
Location: design.md § D9 (`after_batch_landed`, `_landed_tip`); requirements.md AC-2.6
Defect: D9 stores each landed SHA in `_landed_tip` in the order of the walk, and D2 orders chains by the batch id in
their branch names. Take a `train_prefix` branch that points at an older trunk commit and whose id sorts last, such as
`99999999999999`. The walk "completes" it after the real landing: `_landed_upto` is above 0, so there is no push, and
`land` then calls `after_batch_landed(target.sha)`. The tick's one deploy therefore goes to an old SHA, which
`deploy_guard` refuses. `_deploy_landed` still deletes the real landing's trains, so no later tick starts the deploy
for that landing.
Evidence: `_landed_upto` counts any train that is the trunk or an ancestor of it. With `landed_upto` set, `land` skips
`_still_landable` and the push. `deploy_guard` returns `EXIT_REFUSED` for a SHA that is not the tip. Today
`after_batch_landed` dispatches one deploy per landing, so the real deploy still starts. This is GitHub only, because
`GitLabAPI.trigger_deploy` returns None. The actor is the same push-capable person as in SEC-C1.
Proposed-edit: in D9's first bullet, replace "it notes `sha` as the tick's newest recorded landing
(`Steward._landed_tip`)" with "it notes `sha` as `Steward._landed_tip` unless the noted one already contains it
(`git.is_ancestor(sha, _landed_tip)`), so the tick deploys its newest landing by ancestry, not by walk order".

### SEC-C3 — Security Considerations understates what a `train_prefix` branch can do today
Severity: C
Location: design.md § Security Considerations ("Trailers"); § Residuals
Defect: The bullet says that whoever can push a train branch "can present a train". It leaves out that the steward
lands such a train today when its CI is green and its `Steward-Base` is the trunk. It also leaves out that such a
branch can now take a slot, make the steward spend CI runs on batches built on top of it, and stall a tick or redirect
its deploy (SEC-C1, SEC-C2). The bullet's conclusion holds: stacking adds no way for such a branch to land.
Evidence: `_still_landable` passes over a train that lists no PR (`if not train.prs: continue`). `land` then pushes
that train once `is_ancestor(trunk, target.sha)` holds. `_train_states` dispatches its CI after
`dispatch_grace_minutes`. The conclusion holds for three reasons, all checked:
- In D6, a batch reaches `land` with nothing yet landed only after the check `trains[0].base == trunk`.
- The base the fill builds on is `flight.stack[-1][-1].sha`, an object name from `for-each-ref`, never trailer text.
  So a batch built on such a branch can land only after that branch has become the trunk.
- A green state is bound to the exact SHA: `GitHubAPI.ci_state` filters runs on `head_sha == sha`, and
  `GitLabAPI.ci_state` queries `&sha=`.

No findings-ledger row records this exposure (a search of `docs/findings-ledger.md` for `train_prefix` finds none).
Proposed-edit: restate the bullet as: "**Trailers.** The stack is read from the `Steward-Base` trailers of
`train_prefix` branches, which `finish` reads today, and the steward does not check who pushed such a branch. As today,
the steward lands a green train whose `Steward-Base` is the trunk, whoever made it. A branch the steward did not build
can also take a slot, stall a tick or redirect its deploy (D2, D9). Stacking adds no way for such a branch to land:
`land` is reached only after the exact-base guard (D6), and every base the fill builds on is a train's object name, so
a batch built on such a branch lands only once that branch is the trunk." Add to § Residuals: "Anyone who can push a
`train_prefix` branch can have the steward land it (`_still_landable` passes a train that lists no PR). Restricting
who may push those branches, or checking who made a train, is not in this ask."

CLEAN
A=0 B=0 C=3 D=0
Verdict: READY
