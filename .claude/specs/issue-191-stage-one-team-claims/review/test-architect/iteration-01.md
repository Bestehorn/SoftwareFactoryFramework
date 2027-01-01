# Test architect — design review, iteration 01 (issue #191)

### B1 — GitLab's lost race with no label on the re-read names no claim label
Severity: B
Location: design.md § C4 "The team branch", start bullet; § Testing Strategy row AC-2.2
Defect: C4 calls `issue.py` `_acquire` unchanged. Where the create fails and the re-read shows no label, `_acquire` re-raises the create's `GitLabAPIError` (`transport._checked`: `{method} {url} answered {status}: {error_text}`). The create's URL is `POST /projects/:id/labels` with the name in the body (`docs/api-reference/gitlab/rest/plan.md` "Create a project label"), so the refusal names neither the holder nor `sff-claim-<N>` (the author's open point: it does not). No AC-2.2 row covers GitLab here.
Material-because: AC-2.2; AC-7.1's GitLab judge `_refusal_problem` rejects it too.
Proposed-edit: C4 start bullet, after "None → `_acquire` on the place": "; where its create answers `409` (`conventions.md`: resource already exists) and the re-read shows no label, the team start raises `GitLabClaimError` naming `sff-claim-<N>` and its unknown holder, as GitHub's `_refuse_unreadable_taken_label` does; any other create error is raised as it is". Row AC-2.2: "`test_team_start_loses_a_concurrent_create` (both wrappers; GitLab's create answers `409`; in the none branch: exit 1 and a standard-error line naming `sff-claim-<N>` that holds no `answered <status>`)".

### B2 — AC-2.1's "decide only from" has no case that can fail
Severity: B
Location: design.md § Testing Strategy row AC-2.1
Defect: the oracle, "every request naming the target is a `GET`" on a clean target issue, passes a team start that still sends `GET /user` or refuses on the target's assignee or legacy claim (`_refuse_another_assignee`, `_refuse_foreign_assignee`, `_refuse_legacy_claim`).
Material-because: AC-2.1 ("SHALL decide only from the target issue's state and the claims place's claim label").
Proposed-edit: row AC-2.1: "(both wrappers; the target issue assigned to another user and carrying the in-progress label: exit 0, and the requests are exactly the target issue's read and the place's label read, create and re-read)".

### B3 — the AC-1.2 property cannot pass for a value that begins with `-`
Severity: B
Location: design.md § Correctness Properties `test_set_accepts_exactly_the_claims_places`; row AC-1.2
Defect: argparse takes a value after `--claims` that begins with `-` (not a negative number) as an option and exits 2 (venv: `['--claims', '-a/b']` → `SystemExit 2`; `['--claims=-a/b']` → `claims='-a/b'`). For a drawn `-a/b`, a place by AC-1.2, the property expects 0 and gets 2.
Material-because: AC-1.2: the test fails for the wrong reason, or its domain gets narrowed.
Proposed-edit: in both places: "`set --mode no-commit --claims=<text>` (the `=` form, so argparse never reads the value as an option)".

### B4 — with a failing `install_mode` import, a committed install's claim check now exits 2
Severity: B
Location: design.md § C3 `_refuse_no_commit` step 1 ("A failing import refuses as today"); § C4 ("Steps 1 to 3 are C3's"); row UB-1
Defect: today `claim-check` is kind None and returns before the import (`github_wrapper._refuse_no_commit`: `if kind is None: return` precedes `_install_mode_module`). As `CLAIMS_READ`, a failing import refuses it (exit 2), so the claim gate allows with its note where today exit 3 blocks. No row tests it.
Material-because: UB-1 (a regression: the claim gate of a committed install fails open).
Proposed-edit: step 1: "A failing import refuses `REFUSED`, `OPENS_PULL` and `CLAIMS_WRITE` as today and returns None for `CLAIMS_READ`." Row UB-1 adds: "`test_a_failing_install_mode_import_refuses_naming_it` (both wrappers) gains claim-check and the list verb as rows that read the target".

### C1 — a bad claims member under which mode
AC-2.5 says start and release exit 2 on a bad claims member. UB-1 keeps a committed record as today. C3 step 2 returns None for `committed` before `read_claims`. Row AC-2.5: "a no-commit record with a bad claims member". Row UB-1 adds: "a committed record holding `claims: null`: the start claims on the target".

### C2 — AC-5.1 over every verb
Row AC-5.1: parametrise over the four verbs, as AC-2.5's row is, with an `sff-test-*` target.

### C3 — AC-3.1 "every claim label"
Row AC-3.1: serve the place's labels over two pages, so a read of one page fails.

### C4 — phrase oracles short of the criteria
AC-6.1 tokens add `merged or closed` at the work-issue site. AC-6.2 tokens add the one message of the disclosure question, `private` and `every contributor can write`. `RULE_8_TEXT` pins whatever text is written, not the criterion.

### C5 — kept tests not cited
Row UB-2 cites `test_a_no_commit_text_claims_locally_and_keeps_the_notes`. Row UB-4 cites #101's committed `--force`/`--strict` tests.

### C6 — red on an assertion
Testing Strategy: "the new modules read each new name (`CLAIMS_WRITE`, `CLAIMS_READ`, `DEST_CLAIMS_PLACE`, `DEST_CLAIMS_PROJECT`, `ClaimsRepository`, `read_claims`, `recorded_claims_place`, `issue_of_label`) after an assertion that it exists, as the agreement test's `require` does, so a red run fails on an assertion, never at collection".

### D1
Correctness Properties: "the real `git init` layout" → "the hand-built layout (`agreement_layout`)"; that test runs no git.

## Coverage

Wave: "—", no `tasks.md` yet; the design requires each test to run red before its implementation.

| Criterion | Test(s) | Kind | Wave | Status |
|---|---|---|---|---|
| AC-1.1 | `test_set_records_the_claims_place`, `..._without_claims_...` | example | — | COVERED |
| AC-1.2 | `test_set_accepts_exactly_the_claims_places`, `test_committed_with_claims_...` | property, example | — | GAP (B3) |
| AC-1.3 | `test_get_claims_prints_the_place_or_none`, `test_a_bad_claims_member_...` | example | — | COVERED |
| AC-2.1 | `test_team_start_claims_on_the_place_...`, `..._not_open` | example | — | GAP (B2) |
| AC-2.2 | the four `test_team_start_*` | example | — | GAP (B1) |
| AC-2.3 | the five `test_team_release_*` | example | — | COVERED |
| AC-2.4 | `test_team_claim_check_exits_3_only_when_...` | example | — | COVERED |
| AC-2.5 | unreadable record, bad place, mixed form | example | — | COVERED |
| AC-3.1 | `test_the_list_verb_prints_every_claim_label_...`, `..._outside_team_mode` | example | — | COVERED |
| AC-4.1 | `test_team_mode_runs_one_claim_check` | example (hook) | — | COVERED |
| AC-4.2 | `test_the_claims_reader_agrees_with_install_mode`, copies, no process | property, example | — | COVERED |
| AC-5.1 | `test_the_marker_refuses_a_claims_place_...` | example | — | COVERED |
| AC-6.1 | `test_the_team_claim_at_each_site`, `test_every_start_and_release_...` | text | — | COVERED |
| AC-6.2 | `test_rule_8_asks_the_team_question`, `..._disclosure_question` | text | — | COVERED |
| AC-6.3 | `test_rule_8_asks_the_team_question` | text | — | COVERED |
| AC-7.1 | `test_team_claimers_race_on_the_claims_place` (`forge`, `forge-gitlab`) | end to end | — | COVERED |
| UB-1 | `test_outside_team_mode_...`, existing claim and compat tests | example | — | GAP (B4) |
| UB-2 | `test_every_refused_verb_exits_2_...`, `test_reads_and_pushes_...`, `test_no_commit_allows_the_worktree_...` | example | — | COVERED |
| UB-3 | `test_every_subcommand_is_classified`, `test_a_write_call_naming_the_claims_place_...` | example | — | COVERED |
| UB-4 | one-text test, `test_issue_of_label_reads_only_claim_label_names` | example | — | COVERED |
| UB-5 | `test_a_claims_member_changes_no_mode` | example | — | COVERED |
| UB-6 | `test_the_marker_refusal_comes_first` (extended) | example | — | COVERED |

The end-to-end check is automated and has no human step. `.github/workflows/ci.yml` runs it in `forge` (`run_tests.py --workers 1 test/forge`) and in `forge-gitlab` (`... test/forge_gitlab`).

COVERED: 18. GAP: 4.

Verdict: NOT-READY
A: 0 B: 4 C: 6 D: 1
