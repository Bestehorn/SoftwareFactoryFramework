# Design — issue #102: run several stacked merge-steward batches in flight

Tier: M. Implements `requirements.md` (AC-1.1 to AC-5.4, UB-1 to UB-12). The choices are the spec's decision log,
DL-002 to DL-011; this design states them as code changes by symbol.

## User Prompts

The operator's message that started the run (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #102):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The operator's answer to Decision 9 of `docs/reports/fleet-keeper-design-2026-12-04.md` (verbatim, 2026-12-19):

> Do both

The issue's Ask (verbatim, from #102):

> `Steward.tick` plans a new batch only when `Steward.finish` reports none in flight, so one batch runs at a time. Let
> several batches run in flight, each built on the previous batch's last train (speculative stacking), so every landed
> state is still a state CI tested, and rebuild a batch whose predecessor lands only in part. The number in flight is a
> setting, default two (Decision 9), bounded by the project's CI concurrency. F5 waits for ST2 because both edit
> delivery.md.

The issue's draft acceptance criteria (verbatim, from #102):

> - AC-1 While fewer batches than the in-flight setting are running, the steward shall plan the next batch on top of
>   the newest batch's last train.
> - AC-2 When all trains of a batch are green and its predecessor landed in full, the steward shall land it, and it
>   shall land only commits CI tested exactly.
> - AC-3 If a predecessor batch lands only in part, then the steward shall rebuild every batch stacked on it before
>   landing any of them.
> - AC-4 When the in-flight setting is one, the steward shall behave as it does today.
> - AC-5 The steward suite shall cover two stacked batches landing in full and a partial landing that forces a
>   rebuild, and a forge test shall land two stacked batches.

## Overview

Changes to `src/payload/scripts/merge_steward.py`, one row in `src/payload/scripts/framework_settings.py`, texts, and
a second forge scenario:

1. `Steward.tick` fills every free slot of the stack, each new batch on the newest ordinary batch's last train (D3–D5).
2. `Steward.finish` walks the stack from the bottom up against the trunk as each landing leaves it, and lands a batch
   only while its base is exactly the trunk; every batch above one that lands only in part is abandoned and planned
   again by the same tick (D6, D7).
3. The solo train is judged once the ordinary batch on its own base is judged (D8).
4. At most one deploy dispatch per tick (D9); `wait-landed` and `status --json` read the stack (D10, D11).

## Design

### D0 — what the steward does today, and the invariants it keeps

- **The tick.** `tick`: `fetch`, `reverify`, then `if self.finish(trunk): return EXIT_OK`, else `fetch` again and
  `plan(trunk)`. `finish` returns True while any train of any batch is pending, a landing's records are incomplete, or
  a solo train is in flight, so one ordinary batch (and one solo train beside it) is in flight at a time.
- **Judging.** `finish` takes the ordinary batches in `sorted(batches.items())` order against the trunk read at the
  tick's start: a batch whose base is not the trunk and none of whose trains the trunk contains (`_landed_upto`) is
  abandoned, its PRs queued; else `_train_states`, then `land`. `_finish_solo` judges the solo trains after them, only
  once no ordinary batch is in flight, against a trunk it fetches again.
- **Planning.** `plan` → `_choose` (the queue in `(enqueued_at, number)` order, `eligibility`, overlap within the batch
  so far, at most one solo) → `build(trunk, chosen)` and `build(trunk, [solo], solo=True)`. `_choose` excludes no PR in
  flight: nothing is in flight when it runs.
- **Landing.** `land`: the green prefix, cut by `_still_landable`; `git.is_ancestor(trunk, target.sha)` else abandon;
  a plain push; `after_landing` per PR; `after_batch_landed`, which starts the deploy under watcher verification; the
  culprit's `after_red_train`; `delete_trains`. False when a landing's records are incomplete: the trains stay.

The invariants (read from `src/payload/scripts/merge_steward.py` at 949034c):

- **I1** The trunk moves only by a non-force push to a train commit whose own run succeeded on that exact SHA.
- **I2** A batch lands only while the trunk equals its `Steward-Base`. Under stacking, `land`'s `is_ancestor` passes
  for a batch stacked on train n of a batch that landed only up to train L, and would land the PRs of trains L+1..n,
  which the batch below did not land (DL-004).
- **I3** The landed prefix stops at a PR whose head moved, or that was dequeued, put on hold or closed.
- **I4** Only a train judged on a valid base blames anyone.
- **I5** Every write is repeatable; an incomplete landing is completed by the next tick before anything else.
- **I6** A solo train is tested alone on the trunk, never at a batch's head.
- **I7** No force push; only `train_prefix` branches and fast-forwards of the trunk are pushed.
- **I8** A batch id is never reused.

### D1 — the setting (AC-1.1, AC-1.2; DL-007; keeps UB-6)

- **Row.** `("batches_in_flight", 2, <meaning>)`, the new last row of `framework_settings._STEWARD_ROWS`, so the schema
  order of the other keys is unchanged. Its kind is integer (`_kind_of_default`), its scope project, so
  `STEWARD_DEFAULTS`, `schema`, `get`, `set` and `check` carry it with no other change. Meaning: "The most ordinary
  batches the steward keeps in flight at once, each built on the last train of the one before; at least 1 (1: one
  batch at a time, a solo retry train in flight holding the slot). Above 1 the solo retry train is not counted. Up to
  batches_in_flight × batch_size train runs (batches_in_flight with parallel_trains false) and one solo train run are
  in flight at once; the runs of a batch abandoned while they still go are not cancelled (the steward deletes its
  branches only) and hold their runners beside the runs of its rebuild. Keep it within what the project's CI runs at
  once."
- **Names.** `STEWARD_BATCHES_IN_FLIGHT = "batches_in_flight"`, `KEY_STEWARD_BATCHES_IN_FLIGHT` (the prefix plus it) and
  `MINIMUM_BATCHES_IN_FLIGHT = 1`, beside `KEY_STEWARD_OVERLAP_EXEMPT_PATHS`.
- **Refusal.** `_refuse_steward_shapes` refuses a value that is a `bool`, is no `int`, or is below
  `MINIMUM_BATCHES_IN_FLIGHT`, with a `ConfigError` naming `KEY_STEWARD_BATCHES_IN_FLIGHT` and the value; `main` turns
  it into exit 2. A legacy `config/delivery.json` value reaches the check as held, as `_refuse_exempt_paths` takes one.
- **Reading.** `Settings.batches_in_flight`, a property beside `Settings.batch_size`, answers the value as an `int`; no
  clamp, since `load_settings` refused anything below the minimum.
- **No template.** `templates/config/framework.json.template` lists only values a project changes and stays as it is;
  the issue's `templates/config/delivery.json.template` was retired by #91 (`test_the_old_templates_are_gone`).

### D2 — the stack, read from git (AC-1.4; DL-002; keeps I8)

- **Its record.** A stacked batch's trains carry `Steward-Base: <the SHA of its predecessor's last train>`: `build`
  writes its base there already (D4). No new trailer, label, comment mark or file.
- **`Steward._stack(*, ordinary: Dict[str, List[Train]]) -> List[List[Train]]`** — the ordinary batches in flight,
  bottom-up. A batch whose base is no other ordinary batch's last train starts a chain; the batch whose base is a
  chain's last train follows it; chains are taken in the id order of their first batch, as `finish` takes batches
  today, and batches with one base in id order. Each batch is placed once. A batch that no chain start reaches (its
  bases loop back to itself, which only a branch the steward did not build can do) is placed as a chain of its own, so
  D6 takes it as any chain start (with none of its trains on the trunk, it abandons it). Batch ids never order a
  chain: two batches built in one second get ids that differ in the base's hex prefix (`_fresh_batch`), not in their
  build order.
- **`Flight`**, a dataclass beside `Train`: `stack: List[List[Train]]` (bottom-up), `solo: List[Train]` (the solo
  train in flight, empty when none) and `settled: bool` (False while a landing's records are incomplete). `finish`
  returns it; the fill (D3) and `plan` (D4) read it and add what they build to it, so a dry run, which pushes nothing,
  plans on the flight it read (after a landing it reads the trunk unmoved, Operability).

### D3 — the tick fills every free slot (AC-1.3, AC-4.1, AC-4.2; DL-007, DL-005, DL-010)

```
tick():
    trunk = fetch(); report; reverify(trunk=trunk)
    merge != "steward" -> EXIT_OK                                   # as today
    flight = finish(trunk=trunk)                                    # D6
    if not flight.settled: return EXIT_OK                           # I5: the next tick completes it first (AC-2.5)
    trunk = fetch()
    first = True; slots = settings.batches_in_flight
    while len(flight.stack) + (1 if flight.solo and slots == 1 else 0) < slots:     # DL-010: at 1 a solo holds it
        base = flight.stack[-1][-1].sha if flight.stack else trunk
        built = plan(trunk=trunk, base=base, flight=flight, solo_allowed=first and not flight.solo)
        first = False
        flight.solo += [train for train in built if train.solo]
        ordinary = [train for train in built if not train.solo]
        if not ordinary: break
        flight.stack.append(ordinary)
    return EXIT_OK
```

- A plan that builds no ordinary batch (the queue empty, nothing eligible, every chosen PR dropped by `build`) ends
  the fill; `plan` reports why, as today.
- With `batches_in_flight` 1 the loop plans only when the stack is empty and no solo train is in flight, once, on the
  trunk, with the solo train beside it when one is due: today's round (AC-4.1, AC-4.2).

### D4 — `plan` and `build` on a base (AC-1.3, AC-1.4, AC-4.2; DL-002, DL-005; keeps I6, I7)

- **`plan(*, trunk: str, base: str, flight: Flight, solo_allowed: bool) -> List[Train]`** — `_choose` (D5), then
  `build(base=base, chosen=chosen)` and, for the solo, `build(base=trunk, chosen=[solo], solo=True)`: the solo train is
  always built on the trunk, whatever base the batch beside it has, and no batch is ever built on it.
- **`build(self, base: str, chosen: List[PullRequest], *, solo: bool = False)`** — the parameter `trunk` becomes
  `base`, the commit the first train is built on: `git worktree add --detach <scratch> <base>` (the commit is in the
  clone, built by this process or fetched by `fetch`'s `train_prefix` refspec), `_fresh_batch(trunk=base)`,
  `Steward-Base: {base}`, and the closing-keyword scan over `{base}..{head}`, the commits the train adds (a stacked
  base's own commits were scanned when its batch was built). Every call site names its arguments
  (`coding-standards.md` rule 4).
- **Pushes.** `build` still pushes only `<train_prefix><batch>-<k>` branches (I7); a merge conflict against a stacked
  base is refused with `conflict_label` and today's text, which names "the trunk or … the PRs queued ahead of it".

### D5 — choosing a stacked batch (AC-1.5 to AC-1.7, AC-4.2; DL-006, DL-005)

`_choose(*, queued: Sequence[PullRequest], flight: Flight, solo_allowed: bool)` keeps today's loop with four changes:

- **In flight.** Every PR a train of `flight.stack` or `flight.solo` lists (`Train.prs`) is passed over, silently.
- **Ahead.** For an ordinary PR, `ahead` is the PRs of `flight.stack` plus those chosen so far; for a PR on its retry
  it stays `[]`. A `Depends-on: #n` with #n in the stack is therefore eligible, and the dependent's train contains #n
  through its base; with #n only in the solo train it waits, since the solo train is never a base. `build`'s `dropped`
  test stays within the batch: a dependency in a lower batch is in the base.
- **Overlap.** The footprint starts as the changed files (`pr_files`, without the files `overlap_exempt` matches) of
  every PR of `flight.stack`, and the deferral test becomes `files & footprint`. While the stack is empty this is
  today's `chosen and files & footprint`: the footprint is then empty until a PR is chosen. A deferred PR stays queued
  and is reported as today. The solo train's files do not count: it is built on the trunk.
- **The solo.** A PR on its retry becomes the solo only when `solo_allowed`; otherwise it waits, reported once per
  tick by its first plan. So at most one solo train is in flight, built by a tick's first plan (D3).

### D6 — `finish` walks the stack (AC-2.1 to AC-2.5, AC-3.1 to AC-3.3; DL-003, DL-004; keeps I1 to I5)

```
finish(trunk) -> Flight:
    batches = trains_in_flight(); self._batches.update(batches)                     # as today (I8)
    ordinary, solo = the batches without and with a solo train
    flight = Flight(stack=[], solo=[], settled=True); self._landed_tip = None; self._landed_trains = []
    try:
        for trains in _stack(ordinary=ordinary):
            below = the batch of flight.stack whose last train's SHA is trains[0].base, or None
            landed_upto = _landed_upto(trains=trains, trunk=trunk)
            if not landed_upto and below is not None:                               # AC-2.3: waits, unjudged
                states = _train_states(trains=trains)                               # dispatches a missing run again
                report "batch X waits for batch Y below it", the states
                flight.stack.append(trains); continue
            if not landed_upto and trains[0].base != trunk:                         # AC-3.1, AC-3.2
                report "batch X (PRs #a #b …): its base … is neither the trunk nor a train in flight — abandoned;
                        its PRs stay queued"
                delete_trains(trains=trains); continue
            if landed_upto: report "completing the landing"                         # as today (I5)
            states = _train_states(trains=trains)
            if any state is pending: report the states; flight.stack.append(trains); continue
            if not land(batch=…, states=states, trunk=trunk, landed_upto=landed_upto):
                flight.stack.append(trains); flight.settled = False; break          # AC-2.5
            trunk = fetch()                                                         # AC-2.2
        flight.solo, settled = _finish_solo(batches=solo, stack=flight.stack, settled=flight.settled)    # D8
        flight.settled = flight.settled and settled
    finally:
        _deploy_landed()                                                            # D9
    return flight
```

- **The exact-base guard (DL-004, I2).** The walk calls `land` on a batch that none of its trains has landed only when
  `trains[0].base == trunk`, the trunk as the walk last read it; `land`'s `is_ancestor(trunk, target.sha)` stays as a
  second guard. A batch stacked on a batch that landed in part fails the equality and is abandoned, so the untested
  trains of the batch below never reach the trunk through it. The solo train is held to the same equality by
  `_judge_solo` today.
- **The trunk after each landing (DL-003).** `fetch` after every `land` the walk calls, so the next batch up is judged
  against the trunk that landing left: equal to its base when its predecessor landed in full, else not. A refused push
  (the trunk moved outside the queue) is read the same way and abandons the batches above (AC-3.2).
- **Waiting (AC-2.3, I4).** A batch whose predecessor is in flight, whether that one is pending, waiting itself or
  holds an incomplete landing, is neither judged nor abandoned, whatever its CI says: a red train of it blames no one
  while its base may still change. Its states are read only so that `_train_states` dispatches a missing run again
  after `dispatch_grace_minutes`; reading judges nothing (as #100 D6 reads a waiting solo train's).
- **Completion first (AC-2.5, I5).** A batch the trunk already contains (`_landed_upto`) is completed by today's path.
  A landing left incomplete stops the walk; the batches above it, the solo train and the plan wait for the next tick,
  which completes it before anything else, as `tick` does today when `finish` returns True.
- **Abandoning (DL-003).** Today's rule, extended: a batch none of whose trains is on the trunk, whose predecessor is
  not in flight and whose base is not the trunk. `delete_trains` only: no `after_red_train`, no label, no comment.

### D7 — the rebuild (AC-3.1, AC-3.3, AC-3.4; DL-003)

- A batch above one that lands only in part, or nothing, is abandoned by D6 in the tick that judges the batch below,
  and never earlier: while that batch is in flight it waits, even when one of its trains is already red, so its green
  prefix is not given up for a rebuild that may not be needed.
- The cascade is D6's order: once a batch is abandoned it is no longer in flight, so the batch on its last train fails
  both tests too, up the stack.
- The rebuild is the existing abandon-and-replan path: the same tick's fill (D3) finds the freed slots and `plan`
  chooses afresh from the queue in enqueue order, on the trunk as the landings left it. The abandoned PRs kept their
  `queue_label` and queue times, so they come first; the culprit of the batch below has left the queue or is on its
  retry (then the solo train), and a PR deferred before may now fit. No state names the abandoned set.

### D8 — the solo train's judging point (AC-4.2, AC-4.3; DL-005, DL-010; keeps I6, UB-3)

- **`_finish_solo(*, batches, stack: List[List[Train]], settled: bool) -> Tuple[List[Train], bool]`** reads each solo
  train's states first (a missing run is dispatched again, as today). It waits, reporting "the solo retry of PR #n
  waits for the batch beside it", while `settled` is False or a batch of `stack` (the ordinary batches still in flight
  after the walk) has the solo train's base. Otherwise it fetches the trunk and `_judge_solo` judges the train as
  today: on its base, or already on the trunk, `land`; on a moved trunk, green → `_end_retry`, red or not run →
  `after_red_train(solo=True)` (#100 D6, D7). It answers the solo trains still in flight and False when a solo
  landing's records are incomplete (I5), so the tick plans nothing (D3).
- **Whom it waits for.** The ordinary batch on its own base: the batch planned beside it, or, above setting 1, one
  planned later on the same trunk commit when that batch landed nothing (at 1 the solo train holds the slot, D3). It
  does not wait for a batch stacked above, nor for one built on a later trunk: #100 D6's "only once no ordinary batch
  is in flight" would hold it for as long as the fill keeps the stack full. A same-base batch judged in a tick has left
  `stack` before `_finish_solo` runs, so the solo train is judged in that tick, before the fill plans again.
- **Order.** The walk before the solo train, as #100 AC-2.6 orders them. A solo train lands only on an unmoved trunk,
  so it lands only in a tick in which no ordinary batch moved the trunk.

### D9 — at most one deploy dispatch per tick (AC-2.6; DL-008; keeps I5)

- `after_batch_landed(sha)` dispatches nothing: it notes `sha` as `Steward._landed_tip` unless the noted one already
  contains it (`git.is_ancestor(ancestor=sha, descendant=_landed_tip)`), so the tick deploys its newest landing by
  ancestry, not by walk order.
- `land` sets `_landed_tip` to None right after a push it made, and whenever it returns False, so a tick that leaves a
  landing's records incomplete dispatches no deploy, not even of a landing it noted before: the deploy of an older
  commit would be refused by `deploy_guard` on GitHub once the trunk's tip is newer. The tick that completes the
  landing notes it by the same ancestry rule and deploys it.
- `land` hands the trains of a batch it landed to `finish` (`Steward._landed_trains`) instead of deleting them; its
  other outcomes (nothing green, a train that does not descend from the trunk, a refused push) delete them as today.
- `_deploy_landed`, in `finish`'s `finally`: under watcher verification, when `_landed_tip` is set, one
  `trigger_deploy(sha=_landed_tip)` through `_do`, which D9 extends to forward keyword arguments (`*args, **kwargs`,
  `action(*args, **kwargs)`; today it forwards positional ones only) ("start the deploy of …", as today); then
  `delete_trains` of the handed trains. A dispatch that raises leaves them, and the next tick completes those landings
  through `_landed_upto` and dispatches again, as a failed dispatch inside `land` does today. An exception later in
  the walk still deploys the landings recorded before it. Under session or no verification nothing is dispatched and
  the trains are deleted.
- On GitLab `trigger_deploy` dispatches nothing: each trunk push of the walk starts its own trunk pipeline, so a tick
  that lands k batches starts k of them, whose deploys the template's DEPLOY SUPERSESSION (`resource_group:
  deploy-<env>`, "Prevent outdated deployment jobs", docs.gitlab.com/ci/environments/deployment_safety/) serializes;
  verification is by ancestry, so none of them loses a verdict.

### D10 — `wait-landed`'s due test (AC-2.7, AC-4.4; DL-008; keeps UB-8)

`_landing_due(number)` reads `trains_in_flight` and `_stack` and answers:

- for a PR of an ordinary batch: no train of its batch or of a batch below it in the stack is pending or missing;
- for the PR of a solo train: no train of it or of an ordinary batch with its base is pending or missing (#100 D9 with
  D8's judging point);
- for a queued PR in no train: the stack has a free slot as D3's loop counts it (at 1, a solo train in flight holds
  it) and `check` admits the PR (today: no batch in flight).

So `wait-landed` nudges only a tick that has a decision to take for the PR; a stacked PR's tick is due once the whole
chain below it has finished CI, which is when D6 reaches its batch.

### D11 — `status --json` (AC-2.8; DL-008; keeps UB-9)

Each train entry of `batches` gains `"base"`, its `Steward-Base` (the same for every train of a batch), under a
module constant. The per-batch list of train entries, its keys, the other fields and the text output are unchanged;
the wrappers' `queue-status` prints the steward's output as it is.

### D12 — reporting

New lines go through `Report.say`, the module's one reporting path (#100 DL-008): a batch planned on another batch's
last train, a batch waiting for the one below it, a batch abandoned because its base is gone, a solo train waiting for
the batch on its base, and the one deploy dispatch of a tick.

### D13 — texts (DL-007, DL-008)

- **The module docstring's ONE TICK.** Step 1 finishes the stack from the bottom up: a batch on the trunk is judged, a
  batch on a train of a batch in flight waits, any other is abandoned with its PRs queued. Step 2 lands, reading the
  trunk again after each landing, and dispatches at most one deploy per tick. Step 3 plans into every free slot of
  `batches_in_flight`, each batch on the newest batch's last train, the solo train on the trunk. `finish`, `plan`,
  `_choose`, `build`, `land`, `_finish_solo` and `_landing_due` name this design's sections in their docstrings as
  `issue #102 design D<n>`, as `_refuse_steward_shapes` names `issue #100 design D1`.
- **`clients/common/docs/delivery.md` §3**, after the batching paragraph: up to `delivery.steward.batches_in_flight`
  (default 2) batches are in flight, each built on the last train of the one before and landed only once that one
  landed in full, so every landed commit is a commit CI tested; a batch whose predecessor lands only in part is built
  again on the new trunk, at the cost of its CI runs; a PR whose files overlap a PR in flight waits for a later batch;
  up to `batches_in_flight × batch_size` train runs (`batches_in_flight` with `parallel_trains` false) and one solo
  retry run are in flight at once, which the project's CI either runs at once or queues, and a queued run's wait counts
  toward `train_timeout_minutes`; the runs of a batch abandoned while they still go are not cancelled (the steward
  deletes its branches only) and hold their runners beside the runs of its rebuild; `1` keeps one batch at a time.
  Then the sentence #100 wrote for its key: a framework release older than this key refuses it as unknown (exit 2), so
  a downgrade removes it from `config/framework.json` in the same change.
- **`delivery.md` §4.** The "PR lands", "PR's train red …", "could not run CI" and "head moved …" rows keep their
  text; a new row: "The batch a stacked batch was built on lands only in part, or nothing | steward | the stacked
  batches land nothing and are built again on the new trunk in the same tick; their PRs stay queued, unblamed".
- **`templates/ci/github-merge-steward.yml.template`**, one paragraph of the header comment: several batches in flight
  start their train runs together, up to the load of `delivery.md` §3; the runners bound how many run at once (for
  GitHub-hosted runners, the plan's concurrent-job limit — a train run takes one per job of the CI workflow it runs at
  once — "Total concurrent jobs" in docs.github.com "Actions limits", docs.github.com/en/actions/reference/limits; for
  self-hosted ones, their number), the rest wait as pending toward `train_timeout_minutes`, so set `batches_in_flight`
  to what they run at once. A `concurrency:` group in the project's CI workflow that is not keyed by the ref lets one
  train run at a time: by default it cancels the pending ones — "By default, any existing `pending` job or workflow in
  the same concurrency group will be canceled" (docs.github.com "Control the concurrency of workflows and jobs") —
  which the steward reads as a train that could not run; with `queue: max` they wait instead, toward
  `train_timeout_minutes`. The header's "finish the batch in flight (…), then build and start the next batch" becomes
  "finish the batches in flight from the bottom up (…), then build into every free slot of `batches_in_flight`", and
  its "exactly when a landing becomes possible" becomes "when a landing may have become possible". The triggers, the
  tick's own `concurrency` group (one tick at a time) and the permissions are unchanged; the billing sentence's "one
  per train" stays true.
- **`templates/ci/gitlab-delivery.gitlab-ci.yml.template`**, THE TRAINS comment: the same load, bounded by the runners'
  `concurrent` ("Limits how many jobs can run concurrently, across all registered runners") and `[[runners]]` `limit`
  (docs.gitlab.com/runner/configuration/advanced-configuration/); a pending job's wait counts toward
  `train_timeout_minutes`; each trunk push of a tick starts its own trunk pipeline, so a tick that lands k batches
  starts k of them, whose deploys DEPLOY SUPERSESSION serializes, verification by ancestry losing no verdict (D9). THE
  TICK's "exactly when a landing becomes possible" becomes "when a landing may have become possible". The
  `merge-steward` job's `resource_group` and `interruptible: false` are unchanged.
- **`docs/forge-suite.md`**: the steward's forge test creates a repository of its own for each of its two scenarios;
  the two sentences that say it creates "a second" (the opening paragraph, "Running the suite locally") say so.

### D14 — the forge scenario (AC-5.3, AC-5.4; keeps UB-12)

- **Its own repository.** `test/forge/forge_merge_steward.py` gains a second module fixture, `stacked_queue`, made as
  `steward_queue` is: `refuse_distributed_run`, then its own `provision` block under its own `tempfile.mkdtemp`
  workspace, so the layout rule (`test/test_forge_suite_layout.py` `own_repository_problems`: the module calls
  `provision`, no function takes `ephemeral_repository`, only `ephemeral.py` starts a process) holds. The setup
  helpers (`_push_workflow`, `_await_workflow_listed`, `_create_labels`, `_create_issue`, `_create_change`,
  `_write_settings`) are shared, the branch names and the settings their parameters.
- **Its queue.** `TRAIN_WORKFLOW` pushed and awaited; the labels; two issues; the branches `steward-stack-first` and
  `steward-stack-second`, each adding its own `forge/<branch>.txt` (no overlap), each with a PR. Settings as
  `steward_queue`'s, with `batch_size` 1 and `batches_in_flight` 2, so the two PRs make two stacked batches of one
  train each.
- **The rounds, `test_two_stacked_batches_land`.** Enqueue both (exit 0), await the open `queue` list, tick 1. Assert
  two ordinary batches of one train each: the lower's `Steward-PRs` names the first PR and its `Steward-Base` is the
  trunk; the upper's names the second and its `Steward-Base` is the lower train's SHA. Await both trains through CI
  (`_await_trains_finished`), tick 2. Assert the trunk is the upper train's SHA read after tick 1; the first PR carries
  `merge-steward: landed <lower train SHA> (PR #<n>,` and the second `… landed <upper train SHA> (PR #<m>,`, both
  closed or merged; no `steward/train-*` branch remains. `RemoteTrain` gains `base`, read from `Steward-Base`.
- **The scenario of #100.** `steward_queue`'s settings gain `batches_in_flight: 1`, so
  `test_a_batch_lands_past_a_failing_pr` keeps proving one batch at a time end to end with its rounds and asserts.
  The module docstring describes both fixtures, both scenarios and their `batches_in_flight` values.
- **The job.** The `forge` job of `.github/workflows/ci.yml` runs `python scripts/run_tests.py --workers 1 test/forge`
  and `test/forge/pytest.ini` collects every `forge_*.py`: no CI change (AC-5.4).

### D15 — no breaking change (UB-6, UB-9, UB-10)

- No command, exit code, label, comment line, trailer or JSON field changes meaning; `status --json` gains one field.
- `batches_in_flight: 1` is today's queue.
- Mixed versions: the previous release's `finish` compares every base with the trunk read at its tick's start, so it
  abandons a stacked batch without blame and judges a batch on the trunk as today; a downgrade mid-flight costs CI
  runs, never a tested landing. It refuses `delivery.steward.batches_in_flight` as unknown (exit 2), so a downgrade
  removes the key from `config/framework.json` in the same change (Operability).

### Files

| Path | Change |
|---|---|
| `src/payload/scripts/merge_steward.py` | D1 to D12; the D13 docstrings |
| `src/payload/scripts/framework_settings.py` | `_STEWARD_ROWS`: the D1 row, last |
| `src/payload/test/test_merge_steward.py` | the Testing Strategy rows, helpers, the `TODAYS_STEWARD_DEFAULTS` key |
| `src/payload/test/test_framework_settings.py` | the key, last, in `TODAYS_STEWARD_DEFAULTS` |
| `clients/common/docs/delivery.md` | D13 §3 and §4 |
| `templates/ci/github-merge-steward.yml.template` | D13, a comment paragraph and two header phrases |
| `templates/ci/gitlab-delivery.gitlab-ci.yml.template` | D13, the THE TRAINS and THE TICK comments |
| `test/forge/forge_merge_steward.py` | D14 |
| `docs/forge-suite.md` | D13 |

### Decisions

| Id | Decision | Driver |
|---|---|---|
| D1 | `batches_in_flight`, integer, default 2, last row, refused below 1 | DL-007 |
| D2 | The stack is the chain of `Steward-Base` trailers, never the batch ids | DL-002 |
| D3 | One tick fills every free slot, each batch on the newest; above 1 a solo train takes no slot | DL-007, DL-005 |
| D3, D8, D10, D15 | At setting 1 a solo train in flight holds the one slot, so setting 1 is today's queue | DL-010 |
| D4 | `build` takes a base; the solo train is always on the trunk | DL-002, DL-005 |
| D5 | In-flight PRs left out; overlap spans the stack; a stack PR counts as ahead | DL-006 |
| D6 | Bottom-up walk, trunk re-read after each landing, exact-base guard, waiting batches unjudged | DL-003, DL-004 |
| D7 | The rebuild is abandon-and-replan, after the batch below is judged | DL-003 |
| D8 | The solo train waits only for the ordinary batch on its own base | DL-005 |
| D9 | At most one deploy dispatch per tick, for the newest landing by ancestry | DL-008 |
| D10, D11 | `_landing_due` reads the chain; `status --json` gains `base` | DL-008 |
| D14 | The stacked forge scenario has a repository of its own | DL-011 |

## Testing Strategy

- **Unit, example-based** — `src/payload/test/test_merge_steward.py`, on its `World` (a real bare origin, developer
  and CI clones, `FakeHost`; `MarkingHost` too where a row reads comments back, `ON_BOTH_HOSTS`, `MADE_ON_BOTH_HOSTS`).
  `World` writes `batches_in_flight: 1` beside `retry_culprit_once: False`, unless a row sets it, only while
  `ms.STEWARD_DEFAULTS` holds the key, so every existing row runs green today and at 1 once the key exists, proving
  AC-4.1; the stacked rows set it to 2 or 3. A row that writes the key, or reads a name or field this change adds,
  first asserts it exists, as `require_exempt_setting` does.
- **Property-based** — none: no criterion quantifies over a domain a strategy can draw cheaply; each draw would be a
  `World` of real git repositories. The landing invariant P1 is instead asserted as an oracle after every tick of
  every stacked row.
- **Settings** — `test_merge_steward.py` `test_the_steward_defaults_are_the_schemas` and `test_framework_settings.py`
  (`test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`), whose literal `TODAYS_STEWARD_DEFAULTS`
  oracles gain `batches_in_flight: 2`, last.
- **Layout** — `test/test_forge_suite_layout.py`, default collection, no network: `own_repository_problems` holds for
  the module with two `provision` fixtures (UB-12).
- **Forge, the end-to-end check** — `test/forge/forge_merge_steward.py` `test_two_stacked_batches_land`, run by the
  `forge` job of `.github/workflows/ci.yml`; never run locally against a forge; its verdict is that job's.

Test-side helpers in `test_merge_steward.py`:

- `World.stack()` — the ordinary batches in flight, bottom-up by their `Steward-Base` chain from the trunk, each a
  `Dict[int, str]` of index to branch (the oracle's own reading of the trailers, not `Steward._stack`).
- `World.set_batch(trains, *states)` — the CI states of one batch's trains, by index; `World.snapshot()` — the trunk,
  and each train branch's SHA, `Steward-Base` and set state, before a tick.
- `assert_tested_landing(world, before)` — P1 against a snapshot.
- `batch_trains()` reads `stack()` and keeps asserting at most one ordinary batch; `trains()`, `set_trains()` and
  `trains_prs()` keep their meaning while one batch is in flight.
- `FakeHost.pr_remove_label` also appends `("remove-label", (number, label))` to `calls`, as the CI dispatch appends
  `("ci", branch)`; today it records no removal (P2).

No existing row changes its expectation; the literal default oracles gain the key (AC-1.1).

Local runs: `python scripts/run_tests.py src/payload/test/test_merge_steward.py
src/payload/test/test_framework_settings.py test/test_forge_suite_layout.py`.

## Correctness Properties

The properties every stacked row asserts:

- **P1 (I1, I2; AC-2.4, UB-1)** — after a tick, the trunk is the trunk before it, or the commit of a train in flight
  before it whose CI state was `success`, as was every lower train of its batch, and whose `Steward-Base` was the
  trunk before the tick or the last train of a batch that landed in full in that tick. Oracle:
  `assert_tested_landing` on `World.snapshot()`.
- **P2 (I4; AC-2.3, AC-3.3)** — no PR of a batch that waited or was abandoned in a tick gains a label, a comment or a
  culprit mark, nor does its issue, and `FakeHost.calls`, into which this change makes `FakeHost.pr_remove_label`
  record each removal, holds no removal of `queue` from such a PR.
- **P3 (I5; AC-2.5)** — a tick that leaves a landing's records incomplete builds no train and dispatches no deploy
  (`trigger_deploy`).

Per criterion (example tests unless stated):

- **AC-1.1** — `STEWARD_DEFAULTS`, `defaults_under` and the literal `TODAYS_STEWARD_DEFAULTS` hold
  `batches_in_flight: 2`, last.
- **AC-1.2** — parametrized: `0` and `-1` in both settings forms, `true` and `"2"` in the legacy form: each raises
  `ConfigError` naming `delivery.steward.batches_in_flight`.
- **AC-1.3, AC-1.4, UB-5, UB-7** — setting 2, PRs 1, 2 and 3 on their own files, parametrized over `batch_size` 1 and
  `parallel_trains` false: one tick builds two batches, the lower listing `#1` with `Steward-Base` the trunk, the upper
  `#2` with `Steward-Base` the lower train's SHA, their ids distinct; PR 3 is in no train and keeps `queue` (the
  trailer half; 'no other record' is D2's constraint, held by review).
- **AC-1.5, AC-4.2** — setting 2: PRs 1 and 2 make one batch `#1`, `#1 #2` and no second batch; PR 3 enqueued, the
  next tick, the batch pending, stacks a batch of `#3` alone. Second case, `batch_size` 1: PRs 1 and 2 on their retry,
  PR 3 plain: a solo train of PR 1 and a batch of PR 3; the retried label then removed from PR 1, the next tick, all
  pending, builds no second solo train, lists PR 1 in no train but its solo train, and PR 2 keeps `queue` and
  `queue-retried` in no train.
- **AC-1.6** — setting 2, `batch_size` 1: PRs 1 and 2 change `shared.txt`, PR 3 `b.txt`: the lower batch is `#1`, the
  upper `#3`; PR 2 keeps `queue`, gains no label and is in no train.
- **AC-1.7** — setting 2, `batch_size` 1: PR 2 with `Depends-on: #1` is stacked on PR 1's batch; with PR 1 in the solo
  train instead (seeded on its retry), PR 2 waits in no train.
- **AC-2.1, AC-2.2, AC-2.6, AC-5.1** — on both hosts: the lower batch `#1` and the upper `#2` both green, one tick: the
  trunk is the upper train; PR 1's landing line names the lower train's SHA and PR 2's the upper's; both issues carry
  it and `awaiting-verification`; the host's deploy calls are exactly one, for the upper SHA; no train is left.
- **AC-2.3 (D7: a red lower train abandons nothing early)** — parametrized over the upper batch's state `success`,
  `failure` and `missing`, the lower batch's train 1 `failure` and train 2 `pending` (`ms.utcnow` patched past one
  dispatch grace and short of two, as `test_a_solo_train_waits_for_the_batch_beside_it` patches it): the trunk and
  both batches' branches stay, P2 holds; for `missing`, the host's calls hold `("ci", <upper branch>)` a second time.
- **AC-2.4, UB-1** — P1 in every stacked row; `test_the_landed_commit_is_exactly_the_tested_train`.
- **AC-2.5, UB-4** — both batches green, PR 3 queued, PR 4 seeded on its retry with its solo train green beside the
  lower batch, `issue_comment` failing once: the trunk is the lower train, the upper branch stays and is not the trunk,
  PR 4's solo branch and `queue-retried` stay, PR 3 is in no train, no deploy call (P3); the next tick writes each
  landing line once, the trunk is the upper train, one deploy call, for it, and PR 3 is planned.
- **AC-2.7, AC-4.4, UB-8** — `landing_grace_minutes` 0, `eval_seconds=0`: the upper batch green and the lower pending,
  `wait_landed` for PR 2 dispatches no tick; the lower green too, one tick. With setting 2, one batch pending and PR 3
  queued and eligible, `wait_landed` for PR 3 dispatches one tick. Two batches pending, PR 5 queued and eligible:
  `wait_landed` for PR 5 dispatches no tick. The solo case: `test_wait_landed_does_not_nudge_for_a_waiting_solo_train`,
  and setting 2, `batch_size` 1, PR 1 seeded on its retry, PRs 2 and 3: the solo and the lower `#2` green, the upper
  `#3` pending, `wait_landed` for PR 1 dispatches one tick. At setting 1, PR 1 on its retry alone as a pending solo
  train and PR 2 queued and eligible: `wait_landed` for PR 2 dispatches no tick.
- **AC-2.8, UB-9** — two stacked batches: `status --json` gives each train entry `base`, the trunk for the lower batch
  and the lower train's SHA for the upper, beside `train`, `branch`, `prs` and `ci`;
  `test_status_lists_a_batch_and_a_solo_train_in_flight` unchanged.
- **AC-3.1, AC-3.3, AC-3.4, AC-5.2** — on both hosts, `batch_size` 2: the lower batch `#1`, `#1 #2`, the upper `#3`,
  `#3 #4` green, parametrized over the lower's train 2 `failure` and PR 2 dequeued while its train ran: one tick puts
  the trunk at the lower's train 1; PR 2 has `queue-failed` (red) or is untouched (dequeued); PRs 3 and 4 satisfy P2
  and keep `queue`; no upper train is on the trunk; the same tick built `#3`, `#3 #4` with `Steward-Base` the new
  trunk.
- **AC-3.1, AC-3.2, AC-3.3** — setting 3, `batch_size` 1, three stacked batches of PRs 1, 2, 3, the upper two red,
  parametrized over the lowest red and the trunk moved by `push_main`: lowest red — PRs 2 and 3 satisfy P2 and the
  same tick builds `#2` on the trunk and stacks `#3` on it; trunk moved — PRs 1, 2 and 3 satisfy P2 and the same tick
  builds `#1` on the moved trunk, `#2` on it and `#3` on that.
- **AC-4.1** — every existing row, `World` at 1, among them `test_a_batch_in_flight_blocks_the_next_plan` and
  `test_a_moved_trunk_lands_nothing_and_rebuilds`.
- **AC-4.2** — setting 1: PR 1 on its retry alone makes a lone solo train; PR 2 enqueued, the next tick, with the solo
  pending, builds no batch; setting 2: the same builds a batch of `#2` on the trunk and no second solo train.
- **AC-4.3** — setting 2, `batch_size` 1, `retry_culprit_once` true: PR 1 seeded on its retry, PRs 2 and 3: a solo of
  PR 1, the lower `#2`, the upper `#3`; the lower and the solo green, the upper pending: one tick lands the lower, ends
  PR 1's retry (one solo-passed comment, `queue` kept, `queue-retried` gone, no solo branch) and keeps the upper.
- **AC-5.3, AC-5.4** — forge: D14's rounds. Layout: `test_the_forge_job_runs_beside_verify`,
  `test_the_forge_path_collects_every_forge_test`.
- **UB-2** — `test_a_red_train_drops_only_its_culprit`, `test_a_red_first_train_lands_nothing`,
  `test_a_pr_whose_head_moved_after_its_train_is_not_landed`, `test_a_pr_dequeued_while_its_train_ran_is_not_landed`.
- **UB-3** — the solo rows of #100, at setting 1.
- **UB-4** — `test_an_interrupted_landing_is_completed_by_the_next_tick`,
  `test_an_interrupted_culprit_judgement_writes_one_culprit_comment`, the AC-2.5 row.
- **UB-5** — `test_a_retry_rebuilt_in_the_same_second_is_a_new_batch`,
  `test_two_batches_in_one_second_get_distinct_ids`.
- **UB-6** — the settings rows; `test/test_framework_settings_texts.py`, unchanged.
- **UB-7** — `test_serial_mode_tests_one_pr_at_a_time`, the AC-1.3 row's `parallel_trains` case.
- **UB-10, UB-11** — the existing rows of those commands; the `MarkingHost` rows.
- **UB-12** — `test_a_batch_lands_past_a_failing_pr` at setting 1; `forge_ci_security.py` `test_no_workflow_has_run`;
  `own_repository_problems`.

## Security Considerations

- **No new boundary.** No credential, grant, trigger or input source is added. The tick still runs the default
  branch's copy of the steward and its settings (`templates/ci/github-merge-steward.yml.template` checks out the
  default branch; the GitLab `merge-steward` job runs only there), so no PR can raise `batches_in_flight` for itself.
- **Trailers.** The stack is read from the `Steward-Base` trailers of `train_prefix` branches, which `finish` reads
  today, and the steward does not check who pushed such a branch. As today, the steward lands a green train whose
  `Steward-Base` is the trunk, whoever made it. A branch the steward did not build can also take a slot, stall a tick
  or redirect its deploy (D2, D9). Stacking adds no way for such a branch to land: `land` is reached only after the
  exact-base guard (D6), and every base the fill builds on is a train's object name, so a batch built on such a branch
  lands only once that branch is the trunk.

## Operability

- **Rollout.** A product change: it reaches a project with a release and its update (`prompts/update.txt`). Its
  default, 2, takes effect there unless the project sets the key.
- **Logs.** D12's `Report.say` lines in the merge-steward run's log.
- **Turning it off.** `delivery.steward.batches_in_flight: 1`. A downgrade removes the key in the same change (D15).
- **CI cost.** Up to `batches_in_flight × batch_size` train runs (`batches_in_flight` with `parallel_trains` false)
  and one solo train run in flight at once; every batch rebuilt after a partial landing below it spends its runs again,
  and the runs of a batch abandoned while they still go are not cancelled (the steward deletes its branches only) and
  hold their runners beside the runs of its rebuild.
  A pool smaller than that queues runs, and their wait counts toward `train_timeout_minutes` (D13).
- **Dry run.** `tick --dry-run` pushes nothing, so the trunk it reads again after a landing is unmoved and it reports
  the batches above a landing as abandoned.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `_STEWARD_ROWS` | `test_the_steward_defaults_are_the_schemas`; `test_framework_settings.py` default rows |
| AC-1.2 | `_refuse_steward_shapes` | `test_a_batches_in_flight_below_one_is_refused` |
| AC-1.3, AC-1.4 | `Steward.tick`, `plan`, `build` | `test_a_tick_fills_every_free_slot_with_a_stacked_batch` |
| AC-1.5 | `_choose` | `test_a_pr_in_flight_is_not_planned_again` |
| AC-1.6 | `_choose` | `test_a_pr_overlapping_the_stack_waits` |
| AC-1.7 | `_choose` | `test_a_dependency_in_the_stack_counts_as_ahead` |
| AC-2.1, AC-2.2, AC-2.6 | `finish`, `_deploy_landed` | `test_two_stacked_batches_land_in_one_tick` |
| AC-2.3 | `finish` | `test_a_stacked_batch_waits_for_the_batch_below` |
| AC-2.4 | `finish`, `land` | P1 in every stacked row; `test_the_landed_commit_is_exactly_the_tested_train` |
| AC-2.5 | `finish`, `tick` | `test_an_incomplete_landing_holds_the_stack` |
| AC-2.7, AC-4.4 | `_landing_due` | `test_wait_landed_waits_for_the_batch_below` |
| AC-2.8 | `status` | `test_status_names_each_batch_base` |
| AC-3.1, AC-3.3, AC-3.4 | `finish`, `tick` | `test_a_partial_landing_rebuilds_the_stacked_batch` |
| AC-3.1, AC-3.2 | `finish` | `test_a_batch_below_that_lands_nothing_abandons_the_stack` |
| AC-4.1 | `tick` | the existing rows at setting 1 |
| AC-4.2 | `tick`, `_choose` | `test_a_solo_holds_the_slot_only_at_one`; `test_a_pr_in_flight_is_not_planned_again` |
| AC-4.3 | `_finish_solo` | `test_a_solo_train_waits_only_for_the_batch_on_its_base` |
| AC-4.4 | `_landing_due` | `test_wait_landed_does_not_nudge_for_a_waiting_solo_train` |
| AC-5.1, AC-5.2 | suite | the AC-2.1 and AC-3.1 rows |
| AC-5.3 | `forge_merge_steward.py` | `test_two_stacked_batches_land` |
| AC-5.4 | `forge` job | `test_the_forge_job_runs_beside_verify`, `test_the_forge_path_collects_every_forge_test` |
| UB-1 to UB-12 | as listed | Correctness Properties |

## Residuals

- Not in this ask: a GitLab forge test of the steward; a train-run cap or a bound read from the CI's capacity
  (DL-007); stacking the solo train (DL-005); cancelling the runs of an abandoned batch (D13); an update-time note of
  the new default (`prompts/update.txt` names no steward setting); restricting who may push a `train_prefix` branch,
  or checking who made a train, though anyone who can push one can have the steward land it (`_still_landable` passes
  a train that lists no PR).
- Ledger rows: 'merge_steward after_red_train' and 'merge_steward queue list' hold for a stacked batch, whose culprit
  judgement and planning reuse that code; 'merge_steward status' stays open (`base` does not tell a solo train apart);
  'merge_steward reporting' holds the `print`-based `Report.say` against `coding-standards.md` rule 3.
- Above setting 1, a solo train whose batch landed nothing waits for the next batch planned on the same trunk commit
  (D8), one round more than #100's rule would hold it.
