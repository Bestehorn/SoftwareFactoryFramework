# Test architect — VERIFY iteration 01

Read from the committed code: part 1 `d602260`, part 2 `44a59b8`. No test was run here. A verifier was mutating the working
tree, so the run evidence is the committed captures under `evidence/`.

## Findings

No A or B finding. Every row that Correctness Properties and T-2.1 plan exists, with its iteration-02/03 cases. Each
mutant named in design iterations 01 to 03 fails at least one row (table below). No skip, xfail or importorskip was
added. The one assert line removed is the errored row's last phrase, replaced as design § Testing Strategy says.

### TA-V-C1 — no row fills the batch before the scan reaches a PR on its retry
Severity: C
Location: src/payload/test/test_merge_steward.py § test_one_solo_retry_per_round (AC-2.2, design D5)
Defect: In every solo row the batch holds at most two PRs, against `batch_size` 4. The PR on its retry also comes first in the queue in all but one row, where a single ordinary PR is ahead of it. So `Steward._choose` passes every row with today's `break` in place of D5's `continue`.
Material-because: none (clarification): AC-2.2's main case is tested and the code holds `continue`; only D5's full-batch branch has no row.
Proposed-edit: add a case: `make_world(steward_settings={"parallel_trains": False})`, with PR 1 plain and PR 2 carrying `queue` and `queue-retried`. After one tick, `listed_prs(batch_trains())` is `["#1"]` and the solo train is PR 2's.

### TA-V-C2 — the bare-string case of the no-list row passes without the list check
Severity: C
Location: src/payload/test/test_merge_steward.py § test_an_exempt_set_that_is_no_list_of_strings_is_a_configuration_error (design D1)
Defect: `ACCEPTED_ENTRY` holds a `/`. Without its `isinstance` check, `_refuse_exempt_paths` iterates the string's characters, and the `/` character raises the empty-part `ConfigError`, which names the key. The row arrived in wave 2's commit `157738a`, after its IMPL in wave 1, so it is in no red capture.
Material-because: none: D1's no-list refusal is not an acceptance criterion, and the list-with-a-number case does fail without the check (`int` has no `split`).
Proposed-edit: change `("a-bare-string", ACCEPTED_ENTRY)` to `("a-bare-string", "CHANGELOG.md")`.

## Captures

- `red/wave-1.txt`: 37 failed, 248 passed. Every failure is an `AssertionError` (the `hasattr`/`STEWARD_DEFAULTS` guards, the default literals, `['#1'] == ['#1', '#1 #2']`, `assert_every_key_in_schema`). No failure is in collection or a fixture.
- `red/wave-2.txt`: 25 failed, 177 passed, all on assertions (no `Steward-Solo` train, the retry phrase, `ERRORED_SOLO_REASON`). Of the AC-2.4 cases only `depends-on-a-batch-pr` fails, as TA-TC3 predicted.
- `red/wave-3.txt` (part 2): only `test_the_setup_note_names_the_credential` fails, naming Actions (write) and Workflows (write). The UB-11 row and the collection row pass.
- `green/wave-1.txt` 1580 passed; `green/wave-2.txt` 1612 passed; `green/wave-3.txt` 32 passed. None reports a skip. No capture ran `test/forge`.

## Forge test (D12)

`forge_merge_steward.py` does what D12 lays down. Its fixture calls `refuse_distributed_run`, then `provision` in its own
`mkdtemp` workspace. It pushes the `workflow_dispatch`-only `TRAIN_WORKFLOW` with Actions checkout v5 and
`persist-credentials: false`, then waits, bounded, until `actions/list-repo-workflows` lists it. It creates the six
labels, the three issues labelled `in-progress`, and the three PRs in rising order. The steward is loaded by path under
`STEWARD_MODULE` with `sys.path` restored, and its `framework.json` sits outside the clone. The test runs tick, wait,
tick, wait, tick; each wait is bounded and names any train still `pending` or `missing`.

The asserts match D12. After tick 2: the trunk is the workflow commit, the culprit carries `queue` and `queue-retried`,
one batch names only first and second, and one `Steward-Solo` train names the culprit. After tick 3: the trunk is that
batch's last train, first and second carry `merge-steward: landed <sha> (PR #<n>,` (the text `Steward.after_landing`
writes) and are closed or merged, the culprit carries `queue-failed` with neither queue label, its issue carries
`needs-rework` and not `in-progress` with the red-solo comment, and no train branch remains. All reads go through the
wrapper and git. It runs only in CI's `forge` job, and that verdict is still to come: it waits for Q-001 (D13).

## Coverage

| Criterion | Rows | Named mutant it kills | Status |
|---|---|---|---|
| AC-1.1 | part-by-part examples (`ntpath.normcase` case), Hypothesis shape property | whole-path or right-anchored match; `*`-only; `fnmatch.fnmatch` | COVERED |
| AC-1.2 | default literals in both suites; `names == list(TODAYS_DEFAULTS)` | map added; a path missing; key not last | COVERED |
| AC-1.3 | `test_an_append_only_file_is_not_overlap` | ledger counted as overlap | COVERED |
| AC-1.4 | `test_a_pr_changing_only_exempt_files_joins_the_batch` | exempt-only PR deferred | COVERED |
| AC-1.5 | refused-entry row, 6 entries x 2 forms | any refusal missing | COVERED |
| AC-1.6 | `test_the_exempt_set_is_the_configured_one` | default or `.gitattributes` used (PR 4 would join at size 4); `[]` as default | COVERED |
| AC-2.1 | retried-alone row; whatever-labels row | no label; old text; no `not solo` | COVERED |
| AC-2.2 | retried-alone row (trailers, `Train.solo`) | retried PR in the batch; no trailer (C1) | COVERED |
| AC-2.3 | `test_one_solo_retry_per_round`, 2 cases | held PR takes the slot; latest retried PR | COVERED |
| AC-2.4 | eligibility row, 4 cases | `ahead` = chosen; no conflict refusal | COVERED |
| AC-2.5 | waits row (green/red/missing at 1.5 graces); wait-landed row | solo judged beside a running batch; solo states read after the wait | COVERED |
| AC-2.6 | flaky-beside row; deterministic row | solo judged first | COVERED |
| AC-2.7 | flaky-lands row, both hosts | green solo not landed | COVERED |
| AC-2.8 | flaky-beside row; interrupted-pass row | label kept; no mark check | COVERED |
| AC-3.1 | whatever-labels row (red/cancelled, moved trunk); deterministic row | no `not solo`; cancelled solo unjudged | COVERED |
| AC-3.2 | deterministic row (both hosts, red/cancelled); errored row | no link on the issue; `errored=state == "error"`; `land` without `solo=` | COVERED |
| AC-4.1 / 4.2 / 4.3 | deterministic; two flaky; append-only rows | row absent; union file loses a row | COVERED |
| AC-5.1 | `test_a_batch_lands_past_a_failing_pr` (CI `forge`, pending Q-001) | culprit in the batch; trunk not the batch | COVERED |
| AC-5.2 | forge-job and collection layout rows | module not collected | COVERED |
| AC-5.3 | `test_the_setup_note_names_the_credential` | table without the write rows | COVERED |
| UB-1 / UB-2 | red-train rows; tested-train and moved-trunk rows | culprit retried at false; untested commit lands | COVERED |
| UB-3 | `test_overlapping_footprints_go_to_separate_batches` | matcher always true | COVERED |
| UB-4 | existing rows; dequeued row `put-on-hold` | hold cut lost | COVERED |
| UB-5 | interrupted rows; interrupted solo landing row | solo `_landed_upto` dropped | COVERED |
| UB-6 | settings rows (order, kind, scope, default) | key, type, default or order changed | COVERED |
| UB-7 / UB-8 / UB-9 | serial row; wait-landed rows; `MarkingHost` rows | two PRs a batch; nudge for a waiting solo; unmarked comment | COVERED |
| UB-10 | `status --json` row, `dequeue` row | `status` broken by a solo train | COVERED |
| UB-11 | `test_the_steward_test_owns_its_repository`; `test_no_workflow_has_run` (CI) | takes `ephemeral_repository`; no `provision` | COVERED |

COVERED: 33 of 33 (AC-1.1 to AC-5.3, UB-1 to UB-11). GAP: 0.

A: 0, B: 0, C: 2, D: 0
Verdict: READY
