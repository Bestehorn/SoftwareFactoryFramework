# DevOps / IaC verify — issue #102, iteration 01 (the implemented diff)

## Checked items with no finding

- **CI templates (D13).** Every changed line of `templates/ci/github-merge-steward.yml.template` and
  `templates/ci/gitlab-delivery.gitlab-ci.yml.template` is a `#` comment. These are unchanged: the tick's
  `concurrency: group: merge-steward` / `cancel-in-progress: false`, its `permissions` and `timeout-minutes: 20`, and
  the `merge-steward` job's `resource_group: merge-steward` and `interruptible: false`. Each quoted fact matches its
  source:
  - "By default, any existing `pending` job or workflow in the same concurrency group will be canceled", and `queue:
    max` ("Up to 100 jobs or workflow runs can be `pending`"): docs.github.com, "Control the concurrency of workflows
    and jobs".
  - "Total concurrent jobs": docs.github.com/en/actions/reference/limits.
  - `concurrent` ("Limits how many jobs can run concurrently, across all registered runners") and `[[runners]]`
    `limit`: docs.gitlab.com/runner/configuration/advanced-configuration/.

  `templates/ci/github-steward-wake.yml.template` declares no `concurrency:`. So with more train runs in flight, no wake
  job can cancel another and leave a train `cancelled`.
- **One deploy per tick (D9).** `after_batch_landed` only notes `_landed_tip`, by
  `is_ancestor(ancestor=sha, descendant=tip)`. `land` clears it after its push and before `return False`.
  `_deploy_landed`, in `finish`'s `finally`, makes one `trigger_deploy(sha=tip)` through `_do` and then runs
  `delete_trains` on `_landed_trains`. This matches `deploy_guard`, which admits only `sha == trunk` and otherwise
  reports "REFUSED: … superseded by its tip". If a dispatch raises, the trains stay, and the next tick completes them
  through `_landed_upto` and dispatches again. `GitLabAPI.trigger_deploy` still returns None, so each trunk push starts
  its own pipeline, as the GitLab comment states.
- **Report lines (D12).** All go through `Report.say` (printed with `flush=True`) and name batch ids and PR numbers:
  - `plan` "plan a batch on train … of batch … (…), the newest in flight";
  - `finish` "batch …: waits for batch … below it — train k <state>";
  - `finish` "batch … (PRs #a #b): its base … is neither the trunk nor a train in flight — abandoned; its PRs stay
    queued";
  - `_finish_solo` "the solo retry of PR … waits for the batch beside it";
  - `_deploy_landed` "start the deploy of …", once per tick.
- **`status --json` (D11).** Each train entry gains `STATUS_FIELD_BASE` (`t.base`) and keeps its other members.
  `github_wrapper.py` and `gitlab_wrapper.py` map `queue-status` to `status` and print its output. A grep of `src/`
  finds no reader of a train entry's keys outside the steward suite. The text form is unchanged.
- **Forge scenario (D14, AC-5.3, AC-5.4).** `stacked_queue` calls its own `support.provision` in a
  `STACKED_WORKSPACE_PREFIX` workspace, with `STACKED_STEWARD_SETTINGS` (`batch_size` 1, `batches_in_flight` 2). The
  CI wait is bounded by `TRAIN_DEADLINE_SECONDS` (`_await_trains_finished`). The `forge` job of
  `.github/workflows/ci.yml` (`python scripts/run_tests.py --workers 1 test/forge`) collects the scenario with no CI
  change. `test_a_batch_lands_past_a_failing_pr` keeps its rounds and asserts; its fixture writes
  `FAILING_PR_STEWARD_SETTINGS` (`batches_in_flight` 1).
- **Rollback (AC-4.1, UB-12, D15).**
  - At setting 1, `_free_slot` (`len(flight.stack) + (1 if flight.solo and slots == 1 else 0) < slots`) plans only
    when the stack is empty and no solo train is in flight. A change from 2 to 1 with two batches in flight lands
    them first and plans nothing new until the stack is empty.
  - At setting 1, `_choose` behaves as before: its footprint stays empty until a PR is chosen.
  - On a downgrade, the removed `finish` compares every base with the trunk read at the start of the tick, so it
    abandons a stacked batch without blaming anyone.
- **Operator texts.** The load of the abandoned runs (D1, D13) is stated in three places: the `delivery.md` §3
  paragraph, the new §4 row, and the meaning in `_STEWARD_ROWS`.

## Findings

### OPS-V-1 — A failed deploy dispatch in `finish`'s `finally` hides the walk's own exception in the tick log
Severity: C
Location: `src/payload/scripts/merge_steward.py` § `Steward.finish` (`finally: self._deploy_landed()`),
`Steward._deploy_landed`, `main` (`except (GitError, HostError, OSError) as exc: print(f"merge_steward: {exc}", …)`)
Defect: Suppose the walk raises after a recorded landing (for example in the `trunk = self.fetch()` that follows it),
and the `trigger_deploy` in `_deploy_landed` then raises too. The exception from the `finally` replaces the walk's,
and `main` prints only `str(exc)` of it. The log then names the failed dispatch, not the cause. State stays safe: the
trains stay, and the next tick completes the landing and dispatches (D9).
Proposed-edit: in `finish`, change `finally: self._deploy_landed()` to
`except BaseException: <the same deploy, reporting a raised dispatch with Report.say>; raise`, plus
`else: self._deploy_landed()`. The walk's exception then reaches `main`, and the dispatch failure stays in the log.

## Residuals

- C: like the #100 scenario, `test_two_stacked_batches_land` leaves `deploy_workflow` empty. So D9's one dispatch per
  tick is proven by the suite on `FakeHost` (the AC-2.1/AC-2.6 row), not against github.com. AC-5.3 does not ask for
  more.

CLEAN

Verdict: READY
A=0 B=0 C=2 D=0
