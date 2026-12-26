# Issue #100: Stop a failing PR and append-only files from stalling the merge steward

- Source: https://github.com/Bestehorn/SoftwareFactoryFramework/issues/100 (Origin: human-request; Subject: product;
  Tier M; parent #89; blocked by #97, which is closed).
- Design sources: `docs/reports/fleet-keeper-design-2026-12-04.md` §5 item 10 and Decision 9;
  `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 ST1; the findings-ledger row "forge S4 scope".
- The interview was skipped: this spec is derived from issue #100.

## Ask (verbatim from the issue)

Today a failed PR is re-queued with its original queue time (`Steward.after_red_train`, setting `retry_culprit_once`),
so `Steward.plan` puts it at the head of the next batch and a deterministic failure costs a whole round in which
nothing lands. Retry a failed PR alone in its own train beside the next batch, never at its head, drop it from the
queue on a second failure, and stop counting changes to append-only shared files as overlap in `plan`. The exempt set
is a setting whose default is the paths the project merges with git's union driver (`.gitattributes`:
docs/findings-ledger.md, docs/lessons-learned.md, docs/archive/*.md); the Decision 9 clarification also names the docs
map, which is edited in place rather than appended, so the spec decides whether the default includes
docs/forLLMConsumption.md and records it in its decision log. The steward gets its first forge test (findings-ledger
row 'forge S4 scope', promoted here). Follows F2 (#97), which edits merge_steward.py's comment posting that the
needs-rework return uses.

> File ALL issues using the issue intake agent. They will be picked up separately by a worker.

## Draft acceptance criteria (from the issue)

- AC-1 When plan builds a batch, changes to the configured append-only shared files shall not count as overlap.
- AC-2 When a PR fails a train, the steward shall retry it alone in its own train beside the next batch, never at its
  head, while the other queued PRs keep landing.
- AC-3 If a PR fails its solo retry, then the steward shall remove it from the queue and return it to its issue as
  needs-rework with the reason.
- AC-4 The steward suite shall cover a deterministic culprit, a flaky culprit and a batch whose only overlap is an
  append-only file.
- AC-5 A forge test on an ephemeral sff-test-* repository shall land a batch past a failing PR. It needs Workflows and
  Actions write on SFF_TEST_TOKEN, which the operator adds; the docs/forge-suite.md token table is updated to match.

E2E (from the issue): the new test/forge/forge_merge_steward.py lands a batch past a failing PR on an ephemeral
sff-test-* repository in the forge CI job.

## Open questions

1. Does the test token carry Workflows write and Actions write? Put to the operator at CLASSIFY (`qa_log.md` Q-001).
2. Does the exempt-set default include docs/forLLMConsumption.md? Settled in the spec (decision log), as the issue asks.
