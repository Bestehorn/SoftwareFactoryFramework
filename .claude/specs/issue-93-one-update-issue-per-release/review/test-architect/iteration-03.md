# Test architect — design review, iteration 03, delta (issue #93)

Iteration 02 resolved: B1 (the AC-3.4 non-ancestor case now asserts `take` exits 0 and records `in-progress` with N
and `<tag>`. An implementation without D6 step 4's fetch raises `GitStepError` from `merge-base` and exits 1. One
that pushes T over X moves the remote. Either fails the case). B2 (the AC-8.1/AC-8.2 oracle runs `labels` under a
held lock and expects exit 0 with its `label create` calls sent, so a `labels` that tries the lock fails). C1 (the
script is started by its absolute path built from `CHECKOUT`. Both `test/forge/ephemeral.py` and
`test/forge_gitlab/ephemeral.py` define `CHECKOUT` and `PRODUCT_WRAPPER`. The script's root is the working
directory, as the check's `main` passes `Path.cwd()`). C2 ("during this step").

Other fix sites checked, with no coverage effect: the `--no-auto-gc` notes fetch (the AC-1.5 cases still fetch from a
local bare source), the setup commit made in clone A, the Overview order, the Operability bullet against the
Residuals, D10's exit-1 lock rule (DL-017, no criterion), the kept `_invoke_together(..., directory=...)` form (its
three existing cases in `test/test_forge_support.py` pass `directory=tmp_path`), and the D5 fence sentence (the AC-1.5
fence case is unchanged).

### B1 — The restated AC-5.1 clause "lowest-numbered ... of a tag" has no oracle
Severity: B
Location: design.md § Correctness Properties AC-5.1
Defect: this pass narrowed AC-5.1 to "the lowest-numbered open update issue of a tag", but the AC-5.1 text oracle
still checks only `framework-update`, `framework-update-awaiting-approval`, `claim-check` exit 3, the `take`
command and the steps-1-to-4 exclusion. A `SELECT` text that picks any unclaimed update issue therefore passes. That
text picks the leftover duplicate when its survivor is claimed, and `take` refuses it with 16 on every SELECT, which is
the case spec-review C2 restated AC-5.1 to exclude.
Material-because: AC-5.1 ("the lowest-numbered open update issue of a tag ... SHALL select it before every other
issue") is not tested.
Proposed-edit: Replace "the update step precedes `**Returned work first.**` and names `framework-update`," with "the
update step precedes `**Returned work first.**` and names the lowest-numbered open issue labelled `framework-update`
of its tag,".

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
| AC-3.4 | i::take_over_by_lease (exit 0, record, remote X) | yes, COVERED |
| AC-3.5 | i::records_in_progress | yes, COVERED |
| AC-3.6 | i::claims_nothing (incl. lower duplicate, unlabelled title) | yes, COVERED |
| AC-4.1 | i::hold_before_claim (call order); e2e hold | yes, COVERED |
| AC-4.2 | i::hold_check_status (lock held too); t::hold_check_first (0 or 13) | yes, COVERED |
| AC-5.1 | t::select_takes_update_issue_first | no (B1), GAP |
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
| AC-8.2 | i::busy_lock (`file`, `take` 12; `labels` 0 with calls) | yes, COVERED |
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

The fix pass added no criterion id. Its one restated criterion, AC-5.1, has a clause that no oracle covers (B1).
COVERED 39, GAP 1.

Verdict: NOT-READY (0 A, 1 B)
