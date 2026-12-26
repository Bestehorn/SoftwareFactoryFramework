# Test architect — design iteration 02 (delta)

## Iteration-01 findings

| Id | Status | Row now | Mutant it kills |
|---|---|---|---|
| TA-B1 | RESOLVED | AC-1.1: "`docs/?.md` matches `docs/a.md`, not `docs/ab.md`; `docs/[ab].md` matches `docs/b.md`, not `docs/c.md`; the case example runs also with `os.path.normcase` patched to `ntpath.normcase`" | a `*`-only matcher; `fnmatch.fnmatch` (venv: it calls `os.path.normcase` per call; patched, it matches `Findings-Ledger.md`, `fnmatchcase` does not) |
| TA-B2 | RESOLVED | AC-2.3: "with PR 1 also on hold, the solo train is PR 2's and PR 1 keeps `queue` and `queue-retried`" | a held retried PR takes the round's one slot |
| TA-B3 | RESOLVED | AC-2.4: "retried PR 2 with `Depends-on: #1`, PR 1 ordinary and queued earlier: … PR 2 waits, no solo train; a retried PR whose file the trunk changed (`push_main`) is refused with `queue-conflict`" | `ahead` = the chosen numbers (`eligibility` admits a dependency `in ahead`); no conflict refusal for a solo build |
| TA-B4 | RESOLVED | AC-2.5: "parametrized over the solo train `success` and `failure`, the batch pending: … no `queue-failed`" | a red solo train judged while the batch runs |
| TA-B5 | RESOLVED | AC-3.2: "the solo train's run link `https://ci/<solo branch>`"; issue 101's comment "naming the solo retry and that link" | an issue text without the link (`FakeHost.ci_state` answers `https://ci/{branch}`) |
| TA-B6 | RESOLVED | "UB-5 (solo) — … `issue_comment` failing once: … the next tick leaves one landing line on issue 101 and on the PR, `awaiting-verification`, no solo-passed comment" | the solo loop without `_landed_upto` (it would call `_end_retry`) |
| TA-B7 | RESOLVED | UB-11: "a `test/test_forge_suite_layout.py` row … (`parameter_names`) … no function of it takes the session fixture `ephemeral_repository`"; the Files table names it | the steward test on the session repository |
| TA-B8 | RESOLVED | UB-4: "`test_a_pr_dequeued_while_its_train_ran_is_not_landed` parametrized with `do-not-merge` added"; UB-10: "a `status --json` row listing a batch and a solo train in flight, and a `dequeue` row" | the hold cut lost from `_still_landable`; `status` broken by a solo train |
| TA-C1 to C4 | applied | as proposed | — |

OPS-B1 is Operability text only: no row is owed.

## Findings

### TA-B9 — a cancelled solo train on a moved trunk has no row (OPS-B2's fix)
Severity: B
Location: design.md § Correctness Properties, row "AC-3.2, AC-2.6, AC-4.1"; § D6
Defect: The one cancelled-solo row (`test_an_errored_train_lands_the_green_prefix_and_is_retried_once`) has nothing in flight beside its solo train, so the trunk is unmoved and `land` judges it; no row reaches D6's moved-trunk "any other state" branch with a state other than `failure`.
Material-because: AC-3.1 ("could not run its CI to a result") and AC-3.2's not-run reason are untested on a moved trunk; mutants: iteration 01's branch (a cancelled solo train deleted unjudged, the PR keeps `queue-retried`); `errored=state == "error"`.
Proposed-edit: in that row, after "then batch green and solo red" add ", parametrized over the solo train `failure` and `cancelled`", and after "a comment naming its solo retry" add "(the red solo reason, or for `cancelled` the errored one)".

### TA-B10 — no row re-dispatches a missing solo run while the batch runs (SR-B1's fix)
Severity: B
Location: design.md § Correctness Properties, row "AC-2.5, UB-8"; § D6 `_train_states` bullet
Defect: The row is parametrized over `success` and `failure` only, so iteration 01's order (solo states read after the "batch still in flight" return) passes it; no other row has a missing solo run.
Material-because: wrong-behaviour (SR-B1): a solo PR is dropped as not run without the one re-dispatch every train gets; mutant: `_train_states` for the solo batch moved below the wait.
Proposed-edit: in that row, "parametrized over the solo train `success` and `failure`" → "parametrized over the solo train `success`, `failure` and `missing` (`ms.utcnow` patched past `dispatch_grace_minutes` and short of twice it, as `test_a_retry_rebuilt_in_the_same_second_is_a_new_batch` patches it)"; append "; for `missing`, the host's calls hold `("ci", <solo branch>)` a second time".

### TA-B11 — AC-3.1's row passes without `not solo` at `World`'s default (SR-B2's restatement)
Severity: B
Location: design.md § Correctness Properties, AC-3.1
Defect: `World.__init__` writes `retry_culprit_once: False` unless a row sets it, and the row does not; put on its retry by a seeded `queue-retried` (as in AC-2.3's row) or an errored first train, the PR's red solo train drops under `retry = (errored or retry_culprit_once) and retried_label not in pr.labels` too.
Material-because: AC-2.1's restated "other than its solo train" and AC-3.1's "whatever labels the PR carries" are untested; mutant: D7's `retry` without `not solo`.
Proposed-edit: "**AC-3.1** — example, `retry_culprit_once` true: solo red after `queue-retried` was removed by hand: the PR is dropped all the same (`queue-failed`, neither queue label)."

### C findings
- TA-C5 (D9, UB-8): no row has the solo train and its batch both finished before a tick, so a `_landing_due` false for every solo PR passes, delaying the landing to a scheduled tick. Edit: append to the AC-2.5/UB-8 row "; with both finished and no tick since, `wait_landed` dispatches one tick".

## Coverage

| Criterion | Planned test | Falsified by | Status |
|---|---|---|---|
| AC-1.1 | property + examples | whole-path or `*`-only match; `fnmatch` | COVERED |
| AC-1.2 | default literals | map added; a path missing | COVERED |
| AC-1.3 | append-only row | ledger counted as overlap | COVERED |
| AC-1.4 | only-exempt row | exempt-only PR deferred | COVERED |
| AC-1.5 | refused-entry rows | a refusal missing | COVERED |
| AC-1.6 | configured-set row | setting ignored; `[]` exempts | COVERED |
| AC-2.1 | retried-alone row; AC-3.1 row | no label; old text; solo culprit retried (B11) | GAP |
| AC-2.2 | retried-alone row | retried PR in the batch | COVERED |
| AC-2.3 | one-solo row | held PR takes the slot | COVERED |
| AC-2.4 | eligibility row | `ahead` = chosen; no conflict refusal | COVERED |
| AC-2.5 | waits row, wait-landed row | red solo judged; missing solo not re-sent (B10) | GAP |
| AC-2.6 | deterministic, flaky-beside rows | solo judged first | COVERED |
| AC-2.7 | flaky-lands row | green solo not landed | COVERED |
| AC-2.8 | flaky-beside, interrupted-pass rows | label kept; second comment | COVERED |
| AC-3.1 | whatever-labels, deterministic rows | no `not solo` (B11); cancelled solo on a moved trunk unjudged (B9) | GAP |
| AC-3.2 | deterministic, errored rows | no link on the issue; not-run reason on a moved trunk (B9) | GAP |
| AC-4.1 | deterministic row | row absent | COVERED |
| AC-4.2 | two flaky rows | row absent | COVERED |
| AC-4.3 | append-only row | union file loses a row | COVERED |
| AC-5.1 | forge, three ticks | culprit in the batch; trunk not the batch | COVERED |
| AC-5.2 | forge-job layout rows | job or collection drops it | COVERED |
| AC-5.3 | `TOKEN_PERMISSIONS` | no write rows | COVERED |
| UB-1 | red-train rows | culprit retried at false | COVERED |
| UB-2 | tested-train, moved-trunk rows | untested commit lands | COVERED |
| UB-3 | overlapping row | matcher always true | COVERED |
| UB-4 | existing rows, hold parameter | hold cut lost | COVERED |
| UB-5 | interrupted rows, UB-5 (solo) | solo landing left unfinished | COVERED |
| UB-6 | settings literals | key, type, default changed | COVERED |
| UB-7 | serial row | two PRs in a batch | COVERED |
| UB-8 | wait-landed rows | nudge for a waiting solo | COVERED |
| UB-9 | `MarkingHost` rows | unmarked comment | COVERED |
| UB-10 | existing, `status --json`, `dequeue` rows | `status` broken by a solo train | COVERED |
| UB-11 | `test_no_workflow_has_run`, layout row | steward test on the session repo | COVERED |

A: 0, B: 3, C: 1, D: 0
Verdict: NOT-READY
