# Requirements — issue #100: stop a failing PR and append-only files from stalling the merge steward

Tier: M. Kind: FEATURE. Scope: the merge steward's planning and retry (`src/payload/scripts/merge_steward.py`), its
one new setting (`src/payload/scripts/framework_settings.py`), its suite, its delivery contract text, and its first
forge test.

## User Prompts

The operator's message that started the run (verbatim, `prompts.md`):

> /auto-work

The issue's prompt (verbatim, from #100):

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

The issue's Ask (verbatim, from #100):

> Today a failed PR is re-queued with its original queue time (`Steward.after_red_train`, setting `retry_culprit_once`),
> so `Steward.plan` puts it at the head of the next batch and a deterministic failure costs a whole round in which
> nothing lands. Retry a failed PR alone in its own train beside the next batch, never at its head, drop it from the
> queue on a second failure, and stop counting changes to append-only shared files as overlap in `plan`. The exempt set
> is a setting whose default is the paths the project merges with git's union driver (`.gitattributes`:
> docs/findings-ledger.md, docs/lessons-learned.md, docs/archive/*.md); the Decision 9 clarification also names the docs
> map, which is edited in place rather than appended, so the spec decides whether the default includes
> docs/forLLMConsumption.md and records it in its decision log. The steward gets its first forge test (findings-ledger
> row 'forge S4 scope', promoted here). Follows F2 (#97), which edits merge_steward.py's comment posting that the
> needs-rework return uses.

The issue's acceptance criteria (verbatim, from #100):

> - AC-1 When plan builds a batch, changes to the configured append-only shared files shall not count as overlap.
> - AC-2 When a PR fails a train, the steward shall retry it alone in its own train beside the next batch, never at its
>   head, while the other queued PRs keep landing.
> - AC-3 If a PR fails its solo retry, then the steward shall remove it from the queue and return it to its issue as
>   needs-rework with the reason.
> - AC-4 The steward suite shall cover a deterministic culprit, a flaky culprit and a batch whose only overlap is an
>   append-only file.
> - AC-5 A forge test on an ephemeral sff-test-* repository shall land a batch past a failing PR. It needs Workflows and
>   Actions write on SFF_TEST_TOKEN, which the operator adds; the docs/forge-suite.md token table is updated to match.

## Overview

Today `Steward.tick` plans a batch only when `Steward.finish` reports none in flight, and a PR that fails a train is
re-queued once under `retried_label`, keeping the queue time `queued_prs` reads from its queue label, so `Steward.plan`
puts it first in the next batch: a deterministic failure then fails every train of that batch and nothing lands. This
change tests such a PR alone, in a train of its own built beside the next batch, takes it out of the queue when that
solo train fails, and lets PRs whose only common files are append-only shared files share a batch.

## Glossary

- **Batch** — the cumulative trains `Steward.build` makes from the PRs `Steward.plan` chose, all on one trunk commit.
- **Culprit** — the PR a judged batch blames: the newest PR of its first train that is red, or could not run its CI to a
  result (no run, cancelled, timed out) (`Steward.land`). A PR **fails a train** when it is that culprit.
- **On its retry** — a queued PR that carries `retried_label` (`delivery.steward.retried_label`, default
  `queue-retried`).
- **Solo train** — a train of the trunk plus one PR on its retry and nothing else, built beside the batch.
- **Exempt set** — the paths of the setting `delivery.steward.overlap_exempt_paths`.
- **Overlap** — `Steward.plan`'s test that defers a PR whose changed files (`HostAPI.pr_files`) meet the files of the
  PRs already chosen for the batch.

## Requirements

### Requirement 1 — append-only shared files are not overlap (issue AC-1)

As a worker whose PR appends a ledger row, I want it batched with other PRs that append rows, so that the shared memory
files do not serialise the queue.

- **AC-1.1** THE steward SHALL read the exempt set from `delivery.steward.overlap_exempt_paths`: a list of paths from
  the repository root in which each `/`-separated part may hold the wildcards `*`, `?` and `[...]`, matched
  case-sensitively within that part only, so an entry matches exactly the paths of as many parts.
- **AC-1.2** THE default of `delivery.steward.overlap_exempt_paths` SHALL be `docs/findings-ledger.md`,
  `docs/lessons-learned.md` and `docs/archive/*.md`, the paths `.gitattributes` merges with `merge=union`; it SHALL NOT
  include `docs/forLLMConsumption.md`.
- **AC-1.3** WHEN `Steward.plan` builds a batch, a changed file of a PR that the exempt set matches SHALL neither defer
  that PR nor defer any later PR.
- **AC-1.4** WHEN the exempt set matches every file a PR changes, `Steward.plan` SHALL take the PR into a batch that has
  room, whatever files the PRs already chosen change.
- **AC-1.5** IF an entry of `delivery.steward.overlap_exempt_paths` holds an empty part, a `\` or `**`, THEN
  `load_settings` SHALL refuse the settings with a configuration error naming the key and the entry (the command line's
  exit 2).
- **AC-1.6** WHILE `delivery.steward.overlap_exempt_paths` is an empty list, `Steward.plan` SHALL count every changed
  file as overlap, as it does today.

### Requirement 2 — a failed PR is retried alone beside the next batch (issue AC-2)

As the operator, I want a failed PR retried on its own beside the next batch, so that its failure never costs a round
in which the other queued PRs land nothing.

- **AC-2.1** WHEN a PR fails a train other than its solo train and does not carry `retried_label`, WHILE
  `retry_culprit_once` is true (its default) or the train could not run its CI to a result, THE steward SHALL keep the
  PR queued, add `retried_label`, and comment on the PR that it is retried once, alone in its own train beside the next
  batch.
- **AC-2.2** WHEN `Steward.plan` runs while a queued PR is on its retry, THE steward SHALL build a solo train for one
  such PR (AC-2.3) on the trunk beside the batch it plans from the other queued PRs, and SHALL take no PR on its retry
  into an ordinary batch, at no position.
- **AC-2.3** WHEN several queued PRs are on their retry, `Steward.plan` SHALL build one solo train, for the
  earliest-queued one that `Steward.eligibility` admits, and leave the others queued for a later round.
- **AC-2.4** BEFORE it builds a solo train, THE steward SHALL apply `Steward.eligibility` and the checks of
  `Steward.build` to the PR with no PR counted ahead of it, and refuse it, leave it waiting or drop it exactly as it
  would a batch PR.
- **AC-2.5** WHILE an ordinary batch is in flight, THE steward SHALL NOT judge a solo train, whatever its CI state.
- **AC-2.6** WHEN the steward judges an ordinary batch and a solo train in one tick, THE steward SHALL judge the batch
  first, landing its green prefix and blaming its culprit whatever the solo train's state.
- **AC-2.7** WHEN a solo train is green and the trunk is still the commit it was built on, THE steward SHALL land it by
  fast-forward, with the records of any landing.
- **AC-2.8** WHEN a solo train is green and the trunk has moved past the commit it was built on, THE steward SHALL
  remove `retried_label`, comment once on the PR that its solo retry passed, and keep the PR queued at its place; a
  later failure of that PR is a first failure again (AC-2.1).

### Requirement 3 — a failed solo retry leaves the queue (issue AC-3)

As a worker waiting on `wait-landed`, I want a PR that fails alone returned to me with the reason, so that it stops
taking CI runs and I know what to fix.

- **AC-3.1** IF a PR's solo train is red or could not run its CI to a result, THEN THE steward SHALL remove
  `queue_label` and `retried_label` from the PR and add `failed_label`, whatever labels the PR carries.
- **AC-3.2** IF a PR's solo train fails, THEN THE steward SHALL comment on the PR, and on every issue the PR references
  add `rework_label`, release the claim and comment, each comment naming the failed solo retry and the link of the solo
  train's CI run.

### Requirement 4 — the steward suite covers the new paths (issue AC-4)

As a maintainer, I want the steward suite to prove the three cases the ask names, so that a regression fails CI.

- **AC-4.1** THE steward suite (`src/payload/test/test_merge_steward.py`) SHALL cover a deterministic culprit: its
  first train and its solo train red, the batch beside the solo train landed, the culprit out of the queue and its issue
  returned.
- **AC-4.2** THE steward suite SHALL cover a flaky culprit: its first train red and its solo train green; landed from
  its solo train while the trunk stayed, and back in the queue and landed in a later batch when the batch beside it
  landed.
- **AC-4.3** THE steward suite SHALL cover a batch whose only overlap is an append-only file: both PRs in one batch,
  both landed, and the union-merged file on the trunk holding both changes.

### Requirement 5 — a forge test lands a batch past a failing PR (issue AC-5)

As the operator, I want the steward proven against github.com, so that the queue's real host calls are tested.

- **AC-5.1** THE forge test `test/forge/forge_merge_steward.py` SHALL drive the steward's tick against an ephemeral
  `sff-test-*` repository of the test organization and show a batch of passing PRs landing by fast-forward while the PR
  whose CI fails is retried alone and then leaves the queue with its issue returned as needs-rework.
- **AC-5.2** THE `forge` CI job SHALL run that test.
- **AC-5.3** `docs/forge-suite.md` SHALL list Actions write and Workflows write among the test token's permissions,
  which the operator adds to the token behind `SFF_TEST_TOKEN`.

E2E: `test/forge/forge_merge_steward.py`, run by the `forge` job of `.github/workflows/ci.yml` (AC-5.1).

## Unchanged behaviour

- **UB-1** WHILE `retry_culprit_once` is false, a PR whose train is red SHALL CONTINUE TO leave the queue at its first
  failure, its issues returned.
- **UB-2** THE steward SHALL CONTINUE TO land only a commit a green train tested, by fast-forward, and to land nothing
  from an ordinary batch whose base the trunk moved past (its PRs stay queued and are planned again).
- **UB-3** PRs that change a common file outside the exempt set SHALL CONTINUE TO go to separate batches.
- **UB-4** A merge conflict, a head moved after CI, a dequeue or hold while a train ran, a closing keyword, a draft, red
  PR CI, a dependency not landed and a dependency closed unlanded SHALL CONTINUE TO be handled as `Steward.eligibility`,
  `Steward.build` and `Steward._still_landable` handle them today.
- **UB-5** A tick interrupted during a landing SHALL CONTINUE TO be completed by the next tick, each record written
  once, and one interrupted during a culprit judgement SHALL CONTINUE TO write its culprit comment once.
- **UB-6** Every steward setting SHALL CONTINUE TO have its key, type and default, `retry_culprit_once` and
  `retried_label` included; the label set is unchanged.
- **UB-7** WHILE `parallel_trains` is false, a batch SHALL CONTINUE TO hold one PR.
- **UB-8** `wait-landed` SHALL CONTINUE TO nudge at most one tick per call, and only when a landing decision is due.
- **UB-9** Every comment the steward posts SHALL CONTINUE TO carry the comment marker (`marked_text`).
- **UB-10** `enqueue`, `dequeue`, `check-pr`, `status`, `verdict`, `deploy-guard`, `check-handoff`, `check-landed` and
  `record-landing` SHALL CONTINUE TO behave as today.
- **UB-11** THE forge suite's session repository SHALL CONTINUE TO hold no workflow file and run no workflow
  (`test/forge/forge_ci_security.py` `test_no_workflow_has_run`).

## Residuals

- A GitLab forge test of the steward, and forge tests of the delivery CI templates, which the promoted ledger row
  'forge S4 scope' also names: not in this ask.
- Several batches in flight, each stacked on the one before: #102, which this issue blocks.
- The open ledger row 'merge_steward after_red_train' (an interrupted culprit judgement may skip `_return_issue`'s issue
  comment) holds for the solo drop too, which reuses that code unchanged.
