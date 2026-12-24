# DevOps / IaC review — issue #100 implementation, verify iteration 01

Part 1 `issue-100-steward-solo-retry-exempt-files` (d602260, PR #157, CI run 51658060887); part 2
`issue-100-steward-forge-test` (44a59b8).

## Findings

### OPS-V1-C1 — The forge test's last train check depends on a queue list written seconds earlier
Severity: C
Location: test/forge/forge_merge_steward.py § `_assert_batch_landed` ("no train branch remains"); merge_steward.py
§ `Steward._choose`
Defect: Tick 3 removes `queue` from the culprit in `_finish_solo` and then plans from
`/issues?state=open&labels=queue` in the same tick. Neither `_choose` nor `eligibility` skips a listed PR whose fresh
`GET /pulls/<n>` read lacks `queue_label` (the ledger row 'merge_steward queue list' this change adds;
`require_approval` defaults to false). If the list still shows the culprit, tick 3 builds and pushes a new train of it,
and the assertion fails. On github.com that list lagged label writes in CI run 51536975747 (#93 DL-024), which is why
this module waits for it before tick 1. Nobody has measured the lag after a label is removed.
Proposed-edit: none now. If the `forge` job fails there with a train that names the culprit or a landed PR, treat it
as that ledger row observed: make `_choose` skip a PR whose fresh labels lack `queue_label`. Never narrow the
assertion (`tests-must-not-fail.md`).

### OPS-V1-C2 — `status` does not mark a solo train
Severity: C
Location: merge_steward.py § `Steward.status`; design.md § Residuals
Defect: `status --json` lists a solo train as a one-train batch (`train`, `branch`, `prs`, `ci`), the same as a one-PR
ordinary batch. The only things that tell them apart are the tick log's "the solo retry of PR #n waits for the batch
beside it", the PR's `queue-retried` label and its retry comment.
Proposed-edit: none in this change, because UB-10 keeps the shape. Add one Residuals line: "`status` does not name a
solo train; the tick log and `queue-retried` do."

### OPS-V1-C3 — The downgrade condition is not in the shipped doc
Severity: C
Location: clients/common/docs/delivery.md § 3, the `overlap_exempt_paths` paragraph
Defect: The paragraph tells a project without union lines to set the key to `[]`, which writes it into
`config/framework.json`. Only design.md § Operability, which does not ship, says that a release without the key
refuses it. On origin/main, `framework_settings._member_problems` reports "unknown key" and
`merge_steward._read_delivery` turns that into exit 2.
Proposed-edit: append to that paragraph: "A framework release older than this key refuses it as unknown (exit 2), so a
downgrade removes it from `config/framework.json` in the same change."

## Checked, clean

- **Signals.** Each new state has a `Report.say` line:
  - `_choose`: "retried alone beside the batch, in a solo train" and "waits — one solo retry per round (PR #m has it)".
  - `_finish_solo`: "the solo retry of PR #n waits for the batch beside it". It prints every tick, beside the batch's
    "train k pending", after `_train_states` has read and re-dispatched the solo run.
  - `_judge_solo`: "pending", "green, but the trunk moved … — the retry ends" and "<state> — the PR leaves the queue".

  On the tracker, the PR comments carry `RETRY_MARK`, `SOLO_PASSED_MARK` and the culprit mark. The issue gets a
  left-the-queue comment with the run link. The labels are `queue-retried`, `queue-failed` and `needs-rework`.
- **Waiting versus stuck.** No solo state is unbounded. `_train_states` turns a run pending past
  `train_timeout_minutes`, or missing past twice `dispatch_grace_minutes`, into `error`. The PR then leaves the queue
  with the "could not run CI to a result" text. A batch whose landing records are incomplete holds the solo train back,
  as it holds the queue back today, and says "records are incomplete" each tick.
- **Rollback.**
  - With the key set, origin/main refuses it and the message names the key. No template writes it: neither diff has a
    `templates/` path. So a project that never set the key downgrades cleanly.
  - With a solo train in flight, origin/main's `finish` ignores `Steward-Solo`. The solo batch id comes later, because
    `_fresh_batch` waits for the next second, so the batch beside it is judged first. A green solo train's push onto the
    moved trunk is then refused as a non-fast-forward ("nothing landed"). A red one is dropped, because the PR carries
    `queue-retried`.
  - On an upgrade, a PR that the old steward labelled `queue-retried` gets a solo train.
- **CI wiring.** Neither diff touches `.github/`. The `forge` job runs
  `python scripts/run_tests.py --workers 1 test/forge`, and `test/forge/pytest.ini` has `python_files = forge_*.py`.
  Wave-3 green is 32 passed, including `test_the_steward_test_owns_its_repository`.
- **Bounded waits.** Every re-read goes through `_await` with a `time.monotonic` deadline: workflow 180 s, list 180 s,
  comment 120 s, and each of the two train waits 1500 s. Each wait names what it awaited when it fails. The worst case
  is about an hour, and the `forge` job sets no `timeout-minutes`, whose "Default: 360" (docs.github.com "Workflow
  syntax", `jobs.<job_id>.timeout-minutes`).
- **Cleanup.**
  - `provision`'s `finally` deletes the repository and then the workspace, "whether a step or the body returned or
    raised".
  - The fixture closes the steward's `Git` first, and `build` removes its scratch worktree in a `finally`.
  - If the job is killed, its repository goes to a later run's sweep after `LEFTOVER_AGE`. It holds only a
    `workflow_dispatch` workflow, so nothing runs there afterwards.
- **D13.**
  - PR #157 is open (`merged: false`), and its body says "Do not merge yet".
  - Run 51658060887 on d602260 is `completed`/`success`, with 7 of 7 jobs green, including forge and forge-gitlab.
  - `call pulls/list --query state=all --query head=Bestehorn:issue-100-steward-forge-test` returns `[]`.
  - The part 2 branch on origin is 44a59b8, one commit on top of d602260. ci.yml's `on:` (push to main,
    `pull_request`, `workflow_dispatch`) starts no run for it.
  - Q-001 reads "Answer: pending".

CLEAN

A: 0, B: 0, C: 3, D: 0
Verdict: READY
