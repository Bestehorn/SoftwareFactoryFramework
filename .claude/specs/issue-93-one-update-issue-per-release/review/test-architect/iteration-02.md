# Test architect — design review, iteration 02, delta (issue #93)

Iteration 01 resolved: A1 (session repository, steps ordered filers, hold, claimers, skip, facts: step 2's `take`
reaches D6 step 5 with no live claim and no branch, step 3 starts unclaimed and branchless, step 4 meets D4 step 6
with every update issue closed, step 5 pushes onto step 3's branch; DL-018), B1 (`_invoke_together` takes a working
directory per process, both `ephemeral.py` and support tests in Files; DL-019), B2 (recording `WrapperRunner` per D2
row, `subprocess.run` recorder for the prefix, mapped to AC-3.3, AC-5.2, AC-5.3, AC-6.x; DL-020), B3, B4, B5, and
C1 to C9 as proposed.

### B1 — AC-3.4's non-ancestor case passes when `take` errors
Severity: B
Location: design.md § Correctness Properties AC-3.4
Defect: "with X carrying its own commit, absent from the taker's clone before step 4, the remote stays X" also holds
when the D6 step 4 fetch is missing: `git merge-base --is-ancestor X T` on an unknown X exits non-zero and not 1
(git-scm.com/docs/git-merge-base), so `take` raises `GitStepError`, pushes nothing and the remote stays X; the case
added to prove the fetch cannot fail without it.
Material-because: AC-3.4 ("take the branch over ... of the read tip otherwise") is not tested for an implementation
that never pushes.
Proposed-edit: Replace "the remote stays X" with "`take` exits 0, records `in-progress` with N and `<tag>`, and the
remote stays X".

### B2 — `labels` taking no lock has no test
Severity: B
Location: design.md § Correctness Properties AC-8.1, AC-8.2
Defect: this pass restated AC-8.2 so that `hold-check` and `labels` take no lock; AC-4.1/AC-4.2 test `hold-check`
while another step holds the lock, but no case runs `labels` under a held lock, so a `labels` that tries the lock and
exits 12 passes every planned test.
Material-because: AC-8.2 ("`hold-check` and `labels` SHALL take no lock").
Proposed-edit: Replace "a held lock makes `file` and `take` exit 12 with no call and no write." with "a held lock
makes `file` and `take` exit 12 with no call and no write, and `labels` exit 0 with its `label create` calls sent."

### C (same pass, no new scope)
- C1 E2E setup: `python -X sff_test_marker src/payload/scripts/framework_update_issue.py` runs with the clone as
  working directory, where that relative path does not exist; state "this checkout's
  `src/payload/scripts/framework_update_issue.py`, an absolute path, as `PRODUCT_WRAPPER` is built from `CHECKOUT`".
- C2 E2E step 3: "only the winner's result file changed" add "during this step" (step 2 wrote `held` `hold` into one
  clone's file).

### Coverage (`i::` `test_framework_update_issue.py`, `t::` `test_framework_update_issue_texts.py`)

| Criterion | Test | Falsifiable, status |
|---|---|---|
| AC-1.1 | t::every_caller_runs_file | yes, COVERED |
| AC-1.2 | i::without_available_record | yes, COVERED |
| AC-1.3 | i::exits_landed (tree vs trunk markers) | yes, COVERED |
| AC-1.4 | i::lowest_open_issue (property) | yes, COVERED |
| AC-1.5 | i::creates_issue_with_notes (exact lines, fences) | yes, COVERED |
| AC-1.6 | gate::framework_release_body (`assert_verified_allow`); t::filing_texts | yes, COVERED |
| AC-1.7 | i::creates_absent_labels | yes, COVERED |
| AC-2.1 | i::reconcile (property); e2e two_filers | yes, COVERED |
| AC-2.2 | i::reconcile (property) | yes, COVERED |
| AC-3.1 | i::empty_lease | yes, COVERED |
| AC-3.2 | i::live_or_refused_claim | yes, COVERED |
| AC-3.3 | i::releases_claim (`!`, `=`, failing remote); i::forge_classes_argv | yes, COVERED |
| AC-3.4 | i::take_over_by_lease | no (B1), GAP |
| AC-3.5 | i::records_in_progress | yes, COVERED |
| AC-3.6 | i::claims_nothing (incl. lower duplicate, unlabelled title) | yes, COVERED |
| AC-4.1 | i::hold_before_claim (call order); e2e hold | yes, COVERED |
| AC-4.2 | i::hold_check_status (lock held too); t::hold_check_first (0 or 13) | yes, COVERED |
| AC-5.1 | t::select_takes_update_issue_first | yes, COVERED |
| AC-5.2 | i::retargets (property); i::forge_classes_argv | yes, COVERED |
| AC-5.3 | i::retargets (property); i::forge_classes_argv | yes, COVERED |
| AC-5.4 | i::skipped (property); e2e skip | yes, COVERED |
| AC-6.1 | i::mode_decides (label before retitle); i::forge_classes_argv | yes, COVERED |
| AC-6.2 | i::mode_decides | yes, COVERED |
| AC-6.3 | i::mode_decides (three steps, 13, bytes unchanged) | yes, COVERED |
| AC-7.1 | issue_list::every_page (default `open`) | yes, COVERED |
| AC-7.2 | list_prs; mr_list (defaults) | yes, COVERED |
| AC-7.3 | label (both forges, read-back found and absent) | yes, COVERED |
| AC-8.1 | i::records_are_check_records (second `try_lock` fails) | yes, COVERED |
| AC-8.2 | i::busy_lock | no (B2), GAP |
| AC-8.3 | i::outcome_line; i::docstring | yes, COVERED |
| AC-9.1 | t::setup_copies_script (copy, checklist, lists, verbs) | yes, COVERED |
| AC-9.2 | t::docs_name_the_script (both Writers, map) | yes, COVERED |
| AC-10.1 | e2e two_filers, hold, racing_claimers | yes, COVERED |
| AC-10.2 | e2e forge_facts | yes, COVERED |
| UB-1 | existing gate tests | yes, COVERED |
| UB-2 | gate::other_origins_and_rationales_unchanged | yes, COVERED |
| UB-3 | existing check and texts tests | yes, COVERED |
| UB-4 | claim tests, forge_claim_race, test_selection_dependencies | yes, COVERED |
| UB-5 | fork parity, issues tests, gitlab compat label forms | yes, COVERED |
| UB-6 | t::intake_never_drafts (every occurrence) | yes, COVERED |

The fix pass added no criterion id; its restated clauses (AC-3.6 lower duplicate, AC-4.2 merge on 0 or 13, AC-8.2)
have cases except AC-8.2's `labels` (B2). COVERED 38, GAP 2.

Verdict: NOT-READY (0 A, 2 B)
