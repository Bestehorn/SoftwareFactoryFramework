# Test architect — design iteration 01

### TA-B1 — AC-1.1's `?`, `[...]` and case clauses fail no test in CI
Severity: B
Location: design.md § Correctness Properties, AC-1.1
Defect: Property and examples use only literal parts and `*`; the case example passes on the `ubuntu-latest` CI for `fnmatch.fnmatch`, whose `os.path.normcase` changes no case on POSIX (D1's own quote).
Material-because: AC-1.1 not tested; mutants: a `*`-only matcher; `fnmatch.fnmatch` for `fnmatchcase`.
Proposed-edit: append to the AC-1.1 examples: "`docs/?.md` matches `docs/a.md`, not `docs/ab.md`; `docs/[ab].md` matches `docs/b.md`, not `docs/c.md`; the case example runs also with `os.path.normcase` patched to `ntpath.normcase`."

### TA-B2 — AC-2.3's "earliest-queued one that may be built" is not falsified
Severity: B
Location: design.md § Correctness Properties, AC-2.3
Defect: Both seeded retried PRs are eligible and AC-2.4's held PR is alone, so spending the solo slot on the first retried PR before its eligibility (D5 judges eligibility first) passes every row.
Material-because: AC-2.3 not tested; mutant: a waiting retried PR consumes the slot, no solo train.
Proposed-edit: append to the AC-2.3 example: "; with PR 1 also on hold, the solo train is PR 2's and PR 1 keeps `queue` and `queue-retried`."

### TA-B3 — AC-2.4's "no PR counted ahead" and "checks of build" have no case
Severity: B
Location: design.md § Correctness Properties, AC-2.4
Defect: Both planned cases (red PR CI, hold) reach `eligibility` only.
Material-because: AC-2.4 not tested; mutants: `ahead` = the chosen numbers for a retried PR (D5: `ahead=[] if retried`); `build(..., solo=True)` skipping the conflict check.
Proposed-edit: append: "; retried PR 2 with `Depends-on: #1`, PR 1 ordinary and queued earlier: PR 1's batch is built, PR 2 waits, no solo train; a retried PR whose file the trunk changed (`push_main`) is refused with `queue-conflict`, no solo train."

### TA-B4 — AC-2.5 is planned for a green solo train only
Severity: B
Location: design.md § Correctness Properties, AC-2.5
Defect: "whatever its CI state" has one state planned; dropping a red solo while the batch is pending (a drop moves no trunk) passes.
Material-because: AC-2.5 not tested for a red solo train.
Proposed-edit: "AC-2.5, UB-8 — example, parametrized over the solo train `success` and `failure`, the batch pending: the trunk, the solo branch, `queue` and `queue-retried` stay, no `queue-failed`; and `wait_landed` dispatches no tick for the solo PR meanwhile."

### TA-B5 — AC-3.2's run link is asserted on the PR only
Severity: B
Location: design.md § Correctness Properties, row "AC-3.2, AC-2.6, AC-4.1"
Defect: The issue comment's oracle names no link; the PR's "the run link" names no run (`FakeHost.ci_state` answers `https://ci/<branch>`).
Material-because: AC-3.2 ("each comment naming ... the link of the solo train's CI run") not tested on the issue; mutant: an issue text without the link.
Proposed-edit: "the run link" → "the solo train's run link `https://ci/<solo branch>`"; after the issue's "naming the solo retry" add "and that link".

### TA-B6 — an interrupted solo landing has no row
Severity: B
Location: design.md § Correctness Properties, UB-5
Defect: No row interrupts a solo landing, so D6's solo `_landed_upto` branch is unexercised (`land` returns False on a record failure and keeps the trains).
Material-because: UB-5 not protected; mutant: without that branch the next tick reads the landed train as a moved trunk, calls `_end_retry`, and the issue never gets its landing line.
Proposed-edit: add "**UB-5 (solo)** — one PR red, then solo green with `issue_comment` failing once: the trunk is the solo train; the next tick leaves one landing line on issue 101 and on the PR, `awaiting-verification`, no solo-passed comment, no solo branch."

### TA-B7 — UB-11's guard runs before the steward test
Severity: B
Location: design.md § Correctness Properties, UB-11
Defect: pytest sorts a directory's files by name (`_pytest/pathlib.py` `scandir`; no `pytest-randomly` in `dev`), so `test_no_workflow_has_run` runs before `forge_merge_steward.py` and stays green whatever it pushes.
Material-because: UB-11 not protected; mutant: the steward test takes `ephemeral_repository`.
Proposed-edit: "UB-11 — `test_no_workflow_has_run`, unchanged, and a `test/test_forge_suite_layout.py` row: no function of `forge_merge_steward.py` takes `ephemeral_repository` (`ast`, `parameter_names`)"; the Files table's layout line names it.

### TA-B8 — UB-4 and UB-10 name cases no row guards
Severity: B
Location: design.md § Correctness Properties, UB-4, UB-10
Defect: No row adds the hold label while a train runs (`_still_landable`), and `test_merge_steward.py` calls neither `Steward.status` nor `Steward.dequeue`; `status` reads `trains_in_flight`, which this change extends.
Material-because: UB-4 and UB-10 not protected; mutants: the hold cut lost in the `finish`/`land` rework; `status` broken by a solo train.
Proposed-edit: UB-4: "…, and `test_a_pr_dequeued_while_its_train_ran_is_not_landed` parametrized with `do-not-merge` added instead of `queue` removed"; UB-10: "…, a `status --json` row listing a batch and a solo train in flight, and a `dequeue` row (`queue` gone, the comment)".

### C findings
- TA-C1 (AC-1.4): PR 1 changing only `a.txt` lets PR 2 join with no exemption. Edit: "PR 1 changes `a.txt` and appends a row; PR 2 changes only the ledger: it joins PR 1's batch."
- TA-C2 (AC-2.8/UB-5 row): with a batch landing in the same tick, `after_landing` takes the injected `pr_remove_label` failure and `land` catches it. Edit: "(the trunk moved by `push_main`, only the solo train in flight)".
- TA-C3 (AC-2.7): add "issue 101 holds the landing line and `awaiting-verification`".
- TA-C4 (AC-5.2): map to `test_the_forge_job_runs_beside_verify` and `test_the_forge_path_collects_every_forge_test`.

## Coverage

| Criterion | Planned test | Falsified by | Status |
|---|---|---|---|
| AC-1.1 | property + examples | right-anchored or whole-path match; not B1's | GAP |
| AC-1.2 | default literals | map added, path missing | COVERED |
| AC-1.3 | append-only row | no exemption | COVERED |
| AC-1.4 | only-exempt row | no exemption (C1) | COVERED |
| AC-1.5 | refused-entry rows | a refusal missing | COVERED |
| AC-1.6 | configured-set row | setting ignored; `[]` as default | COVERED |
| AC-2.1 | retried-alone row | no label; old text | COVERED |
| AC-2.2 | retried-alone row | retried PR in batch; solo on a train | COVERED |
| AC-2.3 | one-solo row | not B2's | GAP |
| AC-2.4 | eligibility row | not B3's | GAP |
| AC-2.5 | waits + wait-landed rows | not a red solo | GAP |
| AC-2.6 | deterministic, flaky-beside | solo judged first | COVERED |
| AC-2.7 | flaky-lands row | green solo never lands | COVERED |
| AC-2.8 | flaky-beside, interrupted pass | label kept; second comment | COVERED |
| AC-3.1 | whatever-labels row | retry lacks `not solo` | COVERED |
| AC-3.2 | deterministic, errored rows | not the issue link | GAP |
| AC-4.1–4.3 | named rows | row absent | COVERED |
| AC-5.1 | forge ticks | culprit in a batch; trunk not the batch | COVERED |
| AC-5.2 | forge job | job or collection drops it | COVERED |
| AC-5.3 | `TOKEN_PERMISSIONS` | no write line | COVERED |
| UB-1 | red-train rows | culprit retried | COVERED |
| UB-2 | tested-train, moved-trunk | untested commit lands | COVERED |
| UB-3 | overlapping row | matcher always true | COVERED |
| UB-4 | existing rows | not hold-while-ran | GAP |
| UB-5 | interrupted rows | not a solo landing | GAP |
| UB-6 | settings literals | key/type/default changed | COVERED |
| UB-7 | serial row | two PRs a batch | COVERED |
| UB-8 | wait-landed rows | nudge for a waiting solo | COVERED |
| UB-9 | marker rows | unmarked comment | COVERED |
| UB-10 | existing rows | not `status`, `dequeue` | GAP |
| UB-11 | `test_no_workflow_has_run` | runs first | GAP |

A: 0, B: 8, C: 4, D: 0
Verdict: NOT-READY
