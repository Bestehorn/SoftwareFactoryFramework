# Requirements — issue #102: run several stacked merge-steward batches in flight

Tier: M. Kind: FEATURE. Scope: the merge steward's tick, planning and judging (`src/payload/scripts/merge_steward.py`),
its one new setting (`src/payload/scripts/framework_settings.py` `_STEWARD_ROWS`), its suite and the settings suite,
its forge test and `docs/forge-suite.md`, its delivery contract text and the comments of its two CI templates.

## User Prompts

The operator's message that started the run (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #102):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The operator's answer to Decision 9 of `docs/reports/fleet-keeper-design-2026-12-04.md` (verbatim, 2026-12-19), whose
option 3 is this issue:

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

## Introduction

Today `Steward.tick` calls `Steward.plan` only when `Steward.finish` reports nothing in flight, so one ordinary batch,
and beside it at most one solo retry train (issue #100), runs at a time, and the next batch waits for the CI of the
whole batch before it. This change keeps up to `delivery.steward.batches_in_flight` ordinary batches in flight, each
built on the last train of the one below it, judges them from the bottom up, lands one only while its base is exactly
the trunk, and abandons and plans again every batch above one that lands only in part. The steward stays stateless:
the `Steward-Base` trailers of the trains in git order the stack.

The issue names `templates/config/delivery.json.template` for the shipped setting. #91 retired that file
(`test/test_framework_settings_texts.py` `test_the_old_templates_are_gone`): the setting is a row of
`framework_settings._STEWARD_ROWS`, its one definition, and `templates/config/framework.json.template`, which lists only
the values a project changes, stays unchanged (DL-007). `clients/common/docs/delivery.md` and the comments of
`templates/ci/github-merge-steward.yml.template` and `templates/ci/gitlab-delivery.gitlab-ci.yml.template` describe the
setting and the CI runs it puts in flight (design.md D13).

## Glossary

- **Train** — a commit `Steward.build` makes by merging one more queued PR into the commit before it, pushed as the
  branch `<train_prefix><batch>-<k>` with its CI started; its trailers (`Steward-PRs`, `Steward-Base`, …) are the
  steward's state. A train is **in flight** while its branch exists on the remote.
- **Batch** — the trains one `Steward.build` call makes; an **ordinary batch** is one that is not a solo train. Its
  **last train** is its train in flight with the highest index.
- **Base** — the commit a batch's first train is built on, recorded in every train's `Steward-Base` trailer.
- **Stack** — the ordinary batches in flight, from the bottom up: the bottom batch's base is the last train of no other
  ordinary batch in flight, and each batch above has the last train of the one below as its base.
- **Predecessor** — of a batch of the stack, the ordinary batch whose last train is its base.
- **Solo train** — the train of one PR on its retry, built alone on the trunk (issue #100), its commit marked
  `Steward-Solo`.
- **In-flight setting** — `delivery.steward.batches_in_flight`, the most ordinary batches the stack holds; the stack has
  a **free slot** while it holds fewer and, at setting 1, no solo train is in flight (AC-4.2).
- **Judged** — a batch is judged when a tick lands its green prefix and blames its culprit (`Steward.land`).
  **Abandoned** — its trains are deleted unjudged: nothing of it lands and no one is blamed.

## Requirements

### Requirement 1 — the next batch is planned on the newest batch's last train (issue AC-1)

As the operator, I want the next batch built while the one before it is still in CI, so that the queue lands more than
one batch per CI round.

- **AC-1.1** THE steward SHALL read the in-flight setting from `delivery.steward.batches_in_flight`, an integer whose
  default is 2.
- **AC-1.2** IF `delivery.steward.batches_in_flight` is no integer (a boolean included) or is below 1, THEN
  `load_settings` SHALL refuse the settings with a configuration error naming the key (the command line's exit 2).
- **AC-1.3** WHEN a tick has finished the batches in flight and left no landing's records incomplete, THE steward SHALL
  plan ordinary batches one after another, each on the last train of the newest ordinary batch in flight, or on the
  trunk while the stack is empty, until the stack has no free slot or a plan builds no ordinary batch.
- **AC-1.4** THE `Steward-Base` trailer of every train of a batch built on another batch SHALL be the SHA of that
  batch's last train, and the steward SHALL keep no other record of the stack.
- **AC-1.5** WHEN `Steward.plan` chooses a batch, THE steward SHALL leave out every PR that a train in flight lists, of
  an ordinary batch or of the solo train.
- **AC-1.6** WHEN `Steward.plan` chooses a batch, THE steward SHALL defer, and leave queued, a PR whose changed files
  outside `delivery.steward.overlap_exempt_paths` meet those of a PR of the stack or of the batch so far.
- **AC-1.7** WHEN `Steward.plan` chooses a batch, a `Depends-on` that names a PR a train of the stack lists SHALL count
  as a PR ahead of the dependent PR.

### Requirement 2 — a batch lands only on the trunk it was built on (issue AC-2)

As the operator, I want a stacked batch to land once the batch below it has landed in full, so that every commit the
trunk takes is a commit CI tested exactly.

- **AC-2.1** WHEN a tick finishes the batches in flight, THE steward SHALL take the stack from the bottom up and judge
  each batch whose base is the trunk as it judges a batch today: the green prefix, cut by `Steward._still_landable`,
  lands by fast-forward and the culprit is blamed.
- **AC-2.2** WHEN a batch lands, THE steward SHALL read the trunk again before it takes the next batch of the stack, so
  that a batch whose predecessor landed in full is judged in the same tick.
- **AC-2.3** WHILE a batch's predecessor is in flight, THE steward SHALL neither judge nor abandon that batch, whatever
  its trains' CI states, and SHALL still read those states, so that a run still missing past `dispatch_grace_minutes`
  is dispatched again.
- **AC-2.4** THE steward SHALL move the trunk only to the commit of a train whose own CI run succeeded, of a batch whose
  base was the trunk at that push, and only by a fast-forward.
- **AC-2.5** IF a tick cannot write every record of a landing, THEN THE steward SHALL judge no batch above it and no
  solo train, and plan nothing, in that tick, and the next tick SHALL complete those records before it judges anything
  else.
- **AC-2.6** WHEN a tick lands one batch or several under `verification: watcher`, THE steward SHALL dispatch at most
  one deploy (`trigger_deploy`), of the last commit it landed, once that landing's records are written.
- **AC-2.7** WHEN `wait-landed` judges whether a landing decision is due, THE steward SHALL count it due for a PR of an
  ordinary batch only when no train of its batch or of a batch below it in the stack is pending or missing, and for a
  queued PR in no train only when the stack has a free slot and the queue would take the PR now.
- **AC-2.8** WHEN `status --json` lists the batches in flight, THE steward SHALL give each train entry its batch's base
  as `base`, beside the fields it lists today.

### Requirement 3 — a partial landing rebuilds every batch stacked on it (issue AC-3)

As a worker whose PR is in a stacked batch, I want that batch built again on the new trunk when the batch below it
lands only in part, so that my PR is tested on what the trunk holds and is never blamed for a fault of its base.

- **AC-3.1** IF a batch is judged and lands only part of its trains or none of them (a red or not-run train, or a PR cut
  by `Steward._still_landable`), THEN THE steward SHALL abandon in that tick every batch stacked on it, directly or
  through others, before any of their trains lands.
- **AC-3.2** IF the base of a batch is neither the trunk nor the last train of a predecessor in flight (the trunk was
  moved outside the queue, or its predecessor was judged or abandoned), THEN THE steward SHALL abandon that batch.
- **AC-3.3** WHEN the steward abandons a batch, THE steward SHALL delete its trains, land none of them, and leave its
  PRs queued with their labels and queue times, adding no label, comment or culprit mark to them or to their issues.
- **AC-3.4** WHEN a tick has abandoned a batch and the stack has a free slot, THE steward SHALL plan that batch's PRs
  again in the same tick, as any queued PRs, on the trunk as the tick's landings left it (AC-1.3).

### Requirement 4 — one in flight behaves as today (issue AC-4)

As the operator of a project whose CI runs one batch at a time, I want `batches_in_flight: 1` to keep today's queue, so
that turning stacking off is one setting.

- **AC-4.1** WHILE `delivery.steward.batches_in_flight` is 1, THE steward SHALL keep at most one ordinary batch in
  flight, build it on the trunk, and land, blame, retry and return each PR as it does today.
- **AC-4.2** WHILE `delivery.steward.batches_in_flight` is above 1, THE steward SHALL NOT count a solo train toward the
  in-flight setting; WHILE it is 1, a solo train in flight SHALL hold the one slot, as today; and THE steward SHALL keep
  at most one solo train in flight, build it only on the trunk and only in the first plan of a tick, and build no batch
  on it.
- **AC-4.3** WHILE an ordinary batch whose base is the solo train's base is in flight, THE steward SHALL NOT judge the
  solo train; once none is, it SHALL judge the solo train as issue #100 AC-2.7, AC-2.8 and AC-3.1 do, whatever ordinary
  batches on other bases are in flight.
- **AC-4.4** WHEN `wait-landed` judges whether a landing decision is due for the PR of a solo train, THE steward SHALL
  count it due only when no train of the solo train or of an ordinary batch with its base is pending or missing.

### Requirement 5 — the suite and a forge test prove stacking (issue AC-5)

As a maintainer, I want stacking proven in the steward suite and against github.com, so that a regression fails CI.

- **AC-5.1** THE steward suite (`src/payload/test/test_merge_steward.py`) SHALL cover two stacked batches that both
  land in full in one tick: the trunk is the upper batch's last train and each PR carries the landing line of its own
  batch's train.
- **AC-5.2** THE steward suite SHALL cover a partial landing that forces a rebuild: the batch below lands its green
  prefix, the stacked batch lands nothing, its PRs carry no blame, and the same tick builds them again on the new trunk.
- **AC-5.3** THE forge test `test/forge/forge_merge_steward.py` SHALL drive the steward's tick against an ephemeral
  `sff-test-*` repository of its own and land two stacked batches by fast-forward, the upper one built on the lower
  one's last train.
- **AC-5.4** THE `forge` CI job SHALL run that test.

E2E: `test/forge/forge_merge_steward.py` lands two stacked batches on its own provisioned `sff-test-*` repository, run
by the `forge` job of `.github/workflows/ci.yml` (AC-5.3, AC-5.4).

## Unchanged behaviour

- **UB-1** THE steward SHALL CONTINUE TO move the trunk only by a plain push of a train commit, never a force push, and
  to push no branch outside `train_prefix` but the trunk.
- **UB-2** An ordinary batch whose base is the trunk SHALL CONTINUE TO be judged as today: the longest green prefix,
  cut at a PR whose head moved or that was dequeued, put on hold or closed, lands; the newest PR of the next train is
  the culprit, retried once or returned as `Steward.after_red_train` decides.
- **UB-3** The solo retry of issue #100 SHALL CONTINUE TO behave as #100 specifies (the earliest eligible PR on its
  retry, its eligibility and build checks, a green solo train landing on an unmoved trunk and ending the retry on a
  moved one, a red or not-run one dropping the PR), but for the judging point of AC-4.3.
- **UB-4** A tick interrupted during a landing or a culprit judgement SHALL CONTINUE TO be completed by the next tick,
  each record and each culprit comment written once.
- **UB-5** A batch id SHALL CONTINUE TO be used once (`Steward._fresh_batch`).
- **UB-6** Every existing steward setting SHALL CONTINUE TO have its key, type, default and schema order, the new key
  last; the label set and `templates/config/framework.json.template` SHALL be unchanged.
- **UB-7** WHILE `parallel_trains` is false, every batch, stacked or not, SHALL CONTINUE TO hold one PR.
- **UB-8** `wait-landed` SHALL CONTINUE TO nudge at most one tick per call, and only when a landing decision is due.
- **UB-9** `status --json` SHALL CONTINUE TO hold `trunk`, `queue`, `batches` (per batch id, a list of train entries,
  each with `train`, `branch`, `prs` and `ci`) and `awaiting_verification`.
- **UB-10** `enqueue`, `dequeue`, `check-pr`, `verdict`, `deploy-guard`, `check-handoff`, `check-landed`,
  `record-landing` and `reverify` SHALL CONTINUE TO behave as today.
- **UB-11** Every comment the steward posts SHALL CONTINUE TO carry the comment marker (`marked_text`).
- **UB-12** The forge test of #100, `test_a_batch_lands_past_a_failing_pr`, SHALL CONTINUE TO pass with its rounds and
  asserts unchanged, and the forge suite's session repository SHALL CONTINUE TO hold no workflow file.

## Out of scope

- A cap on train runs, or a bound the steward derives from the CI's capacity: the setting is the bound, and the load it
  puts on the CI is documented (DL-007).
- Stacking the solo train or building a batch on it (DL-005).
- Rebuilding an abandoned batch as the same set of PRs, or before its predecessor is judged (DL-003).
- A GitLab forge test of the steward.

## Residuals

- The open ledger rows 'merge_steward after_red_train' and 'merge_steward queue list' hold for a stacked batch, whose
  culprit judgement and planning reuse that code.
- The open ledger row 'merge_steward status' (a solo train reads as a one-train batch in `status --json`) stays open:
  `base` does not tell a solo train apart.
