# Spec review, iteration 01 (lane spec-review) — issue #102

### B1 — `batches_in_flight: 1` does not behave as today
Severity: B
Location: requirements.md § AC-4.1, AC-4.2; design.md § D3, D15
Spec text: AC-4.1 "as it does today, but for AC-4.2 and AC-4.3"; D3 "a solo train in flight takes no slot, so a batch is planned while a solo train runs alone".
Defect: at setting 1, a pending solo train whose same-base batch landed nothing no longer holds the plan. A batch is built on the solo's base, the solo waits for it (D8), and when that batch lands the green solo ends its retry without landing. Today `finish` returns True and the solo lands on the unmoved trunk.
Evidence: merge_steward.py `Steward.tick` (`if self.finish(trunk): return EXIT_OK`), `finish` (`return self._finish_solo(...)`), `_finish_solo`; issue #102 AC-4 "When the in-flight setting is one, the steward shall behave as it does today"; DL-005 Driver "(setting one = today …)".
Material-because: contradicts the ask's AC-4. It is also a regression of #100 AC-2.7 at setting 1.
Proposed-edit: AC-4.2 starts "WHILE `batches_in_flight` is above 1, THE steward SHALL NOT count a solo train toward the in-flight setting; WHILE it is 1, a solo train in flight holds the one slot, as today;" and the rest is unchanged. AC-4.1: delete ", but for AC-4.2 and AC-4.3". D3: the loop condition becomes `len(flight.stack) + (1 if flight.solo and settings.batches_in_flight == 1 else 0) < settings.batches_in_flight`, and delete "The one difference is DL-005's … (AC-4.2).". D15: delete ", but for D3's plan beside a lone solo train and D8's judging point". AC-4.2 test row: "setting 1: … the next tick, with the solo pending, builds no batch; setting 2: the same builds a batch of `#2` on the trunk and no second solo train". When plans are held at 1, every ordinary batch beside a solo has the solo's base, so D8 already judges as today.

### B2 — the AC-3.2 row expects the wrong rebuild when the trunk moved
Severity: B
Location: design.md § Correctness Properties, row "AC-3.1, AC-3.2, AC-3.3 — setting 3"
Spec text: "parametrized over the lowest red and the trunk moved by `push_main`: PRs 2 and 3 satisfy P2; the same tick builds a batch of `#2` on the trunk and stacks `#3` on it."
Defect: in the moved-trunk case the lowest batch is abandoned without blame (D6, AC-3.3). PR 1 therefore stays queued, first in enqueue order, and the same tick's fill builds `#1` on the moved trunk, then `#2` on it, then `#3`. The row's expectation holds only for the lowest-red case, and the row leaves PR 1 out of P2.
Evidence: design.md D6 (`trains[0].base != trunk` → `delete_trains`), D7 ("`plan` chooses afresh from the queue in enqueue order"); merge_steward.py `plan` (sorted by `(enqueued_at, number)`).
Material-because: AC-3.2 and AC-3.4 are tested against a wrong expectation. A correct implementation fails the row as written.
Proposed-edit: "…: PRs 2 and 3 satisfy P2, and PR 1 too when the trunk moved. When PR 1's batch was red, the same tick builds a batch of `#2` on the trunk and stacks `#3` on it; when the trunk moved, it stacks `#1`, `#2` and `#3` in that order on the moved trunk."

### C1 — `_landed_tip` survives a completion that is left incomplete
Severity: C
Location: design.md § D9 (second bullet); § Correctness Properties P3
Spec text: "`land` sets `_landed_tip` to None right after a push it made, so a landing whose records are then left incomplete deploys nothing".
Defect: a completion (`landed_upto` > 0, no push) whose records fail returns False while `_landed_tip` still names an earlier batch completed in the same tick. `_deploy_landed` then dispatches a commit older than the trunk's tip, which breaks P3. This state follows from D9's own "a dispatch that raises leaves them": the next tick completes both batches it handed on through `_landed_upto`.
Evidence: design.md D9 (bullets 2 and 4); merge_steward.py `land` (the `landed_upto` path pushes nothing), `deploy_guard` (refuses a SHA that is not the tip).
Proposed-edit: "`land` sets `_landed_tip` to None right after a push it made, and whenever it returns False, so …".

### C2 — "one deploy per tick" holds on GitHub only
Severity: C
Location: requirements.md § AC-2.6; design.md § D9, D13 (GitLab THE TRAINS bullet)
Spec text: AC-2.6 "SHALL start one deploy, of the last commit it landed"; D9 "would be refused by `deploy_guard`".
Defect: `GitLabAPI.trigger_deploy` starts nothing, because every trunk push starts a trunk pipeline that deploys. A GitLab tick that lands k stacked batches therefore starts k trunk pipelines, and `deploy-guard` exists only as a step of the GitHub deploy job.
Evidence: merge_steward.py `GitLabAPI.trigger_deploy` ("the fast-forward push of the trunk starts the trunk pipeline, which deploys"); templates/ci/gitlab-delivery.gitlab-ci.yml.template DEPLOY SUPERSESSION, `delivery-verdict` rules (`$CI_PIPELINE_SOURCE == "push"`); clients/common/docs/delivery.md §4 row "GitHub deploy … `deploy-guard` step".
Proposed-edit: AC-2.6: "SHALL dispatch at most one deploy (`trigger_deploy`), of the last commit it landed, …". D9: "refused by `deploy_guard` on GitHub". D13 GitLab bullet, add: "each landing's trunk push starts a trunk pipeline, so a tick that lands k batches starts k of them, and 'Prevent outdated deployment jobs' drops the older pending deploys".

### D1 — the row labelled "AC-2.3, AC-3.4" tests no rebuild
Severity: D
Location: design.md § Correctness Properties, row "AC-2.3, AC-3.4"
Defect: that row abandons nothing (the lower batch is pending), so it does not exercise AC-3.4. The AC-3.1 rows cover AC-3.4.
Proposed-edit: relabel the row "AC-2.3 (D7: a red lower train abandons nothing early)".

### D2 — the scope line and the forge module docstring miss files the change touches
Severity: D
Location: requirements.md (opening Scope line); design.md § D14
Defect: the Scope line leaves out `src/payload/test/test_framework_settings.py` and `docs/forge-suite.md`, which design § Files changes. D14 also does not name the docstring of `test/forge/forge_merge_steward.py`, which describes one fixture and one scenario and says "every other key keeps its default". Both become untrue once the second scenario and `batches_in_flight: 1` are added.
Proposed-edit: Scope: "…, its suite and the settings suite, its forge test and `docs/forge-suite.md`, …". D14, add: "The module docstring describes both fixtures, both scenarios and their `batches_in_flight` values."

Verdict: NOT-READY
A=0 B=2 C=2 D=2
