# Test architect — design review, iteration 01 (issue #93)

### A1 — The end-to-end steps cannot pass in the repository the suites provide
Severity: A
Location: design.md § End-to-end check (setup, steps 2 to 4)
Defect: "the suites' fixture" is session-scoped (`test/forge/conftest.py`: one repository per run), so step 3 runs after step 2's winner holds N's claim and branch: `take` exits 16 at D6 step 3, not 11, and "no branch" is false; with a repository per test, steps 2 to 4 have no update issue.
Material-because: AC-10.1: the check as written is red for every correct implementation.
Proposed-edit: Replace "Setup per test: an ephemeral `sff-test-*` repository (the suites' fixture, deleted at teardown)" with "Setup once per module, in the suites' session repository (`ephemeral_repository`, `ephemeral_project`)"; add after step 5: "The steps run as one ordered scenario: 1, then 3 with `take` of step 1's unclaimed issue, then 2, 4 and 5."

### B1 — `run_together` cannot start the script in two clones
Severity: B
Location: design.md § End-to-end check, steps 1 and 2
Defect: `run_together` starts `PRODUCT_WRAPPER` with the arguments in the runner's one `directory`, and `_invoke_together` takes one `directory` for every argv (both `ephemeral.py`), so neither starts `framework_update_issue.py` in clone A and clone B at once.
Material-because: AC-10.1 ("run two machines' `file` together and then their `take` together").
Proposed-edit: Replace "(`run_together`)" with "(both started by `subprocess.Popen`, each with its clone as `cwd`, before either is waited for, bounded as `_invoke_together` bounds its processes)"; step 2's "together" names the same start.

### B2 — No test pins either forge class's argv
Severity: B
Location: design.md § Testing Strategy (`test_framework_update_issue.py` bullet)
Defect: every step test runs against a fake `UpdateForge`, and the E2E never retitles, lists update PRs, releases or adds the waiting label, so a wrong D2 table row in `GitHubUpdateForge` or `GitLabUpdateForge` passes every planned test.
Material-because: AC-3.3, AC-5.2, AC-5.3, AC-6.1 on each forge (Overview: "the same on GitHub and GitLab").
Proposed-edit: Add: "`GitHubUpdateForge` and `GitLabUpdateForge` against a `subprocess.run` recorder (as `recording_processes`): each D2 table operation sends exactly its row's argv after `[sys.executable, (-X sff_test_marker), <wrapper>]`; `claim-check` exit 3 reads as no live claim; another unexpected exit raises `ForgeCallError`."

### B3 — No case sets the working tree apart from the trunk
Severity: B
Location: design.md § Correctness Properties AC-1.2/AC-1.3, AC-1.5, AC-3.6, AC-6.1 to AC-6.3
Defect: no case gives the working tree a marker or `update.mode` different from the trunk's, so reading `installed_tag(root=...)` or the working tree's settings passes.
Material-because: AC-1.3, AC-1.5 ("newer than the trunk's installed tag"), AC-3.6, AC-6.1, AC-6.3 ("at the trunk").
Proposed-edit: AC-1.2/AC-1.3 cases add "working-tree markers older than the trunk's (landed) and newer (not landed)"; AC-1.5 add "a working-tree marker unlike the trunk's"; AC-3.6, AC-6.1 to AC-6.3 add "the working tree's `update.mode` differs from the trunk's in every case".

### B4 — AC-1.5's oracle accepts any provenance values
Severity: B
Location: design.md § Correctness Properties AC-1.5, AC-1.6
Defect: "`gate_filing` allows the create command with that body" holds for every accepted `Origin` and `Subject` value; nothing else reads the three lines.
Material-because: AC-1.5 (`Origin: framework-release`, `Subject: process`, `Filing-rationale: HUMAN-REQUEST — <the update mode>`).
Proposed-edit: Append "and the body opens with exactly `Origin: framework-release`, `Subject: process`, `Filing-rationale: HUMAN-REQUEST — update.mode <mode> files one issue per framework release`, `<mode>` the trunk's".

### B5 — Text-test oracles omit what the criteria require
Severity: B
Location: design.md § Correctness Properties AC-5.1, AC-9.1, AC-9.2
Defect: AC-5.1's oracle is "text tests" and the strategy checks only "the step and the `take` command", passing a step after returned work or without its exclusions; the AC-9 phrases omit the checklists, the shipped-Python lists and "Writers".
Material-because: AC-5.1 ("before every other issue", no live claim, no waiting label), AC-9.1, AC-9.2.
Proposed-edit: "AC-5.1: oracle — in each `## SELECT` the update step precedes `**Returned work first.**` and names `framework-update`, `framework-update-awaiting-approval`, `claim-check` exit 3 and `framework_update_issue.py take <N> --run-id`. AC-9.1, AC-9.2: oracle — each setup prompt's copy step, update-check checklist item and shipped-Python list name the script, it runs `labels`, its subcommand list names the four verbs; "Writers" and the map name the script."

### C (same pass, no new scope)
- C1 AC-2.1 property: add "after commenting `Duplicate of #<min>` on M".
- C2 AC-3.6 cases: add "an update title without the `framework-update` label" (D6 step 2).
- C3 AC-7.1, AC-7.2: D2 passes no `--state`; add a case without it sending `open` / `opened`.
- C4 AC-8.1: add "written through `write_atomically` while a second `try_lock` fails".
- C5 AC-6.3: "`file`, `take`, `hold-check` each exit 13, result-file bytes unchanged".
- C6 UB-4 mapping: add `test/test_selection_dependencies.py` (its SELECT rows).
- C7 UB-6: name the "never drafted" phrase; every intake occurrence carries it.
- C8 E2E setup: state `update.mode` `auto` (in `ask`, `take` exits 17).
- C9 AC-1.6: assert through the module's allow helper (it rejects the fail-open "not readable" note).

### Coverage (`i::`, `t::`: the script's and the texts' test modules)

| Criterion | Test | Falsifiable, status |
|---|---|---|
| AC-1.1 | t::every_caller_runs_file | yes, COVERED |
| AC-1.2 | i::without_available_record | yes, COVERED |
| AC-1.3 | i::exits_landed | no (B3), GAP |
| AC-1.4 | i::lowest_open_issue (property) | yes, COVERED |
| AC-1.5 | i::creates_issue_with_notes | no (B3, B4), GAP |
| AC-1.6 | gate::framework_release_body; t::filing_texts | yes (C9), COVERED |
| AC-1.7 | i::creates_absent_labels | yes, COVERED |
| AC-2.1 | i::reconcile (property); e2e filers | yes (C1), COVERED |
| AC-2.2 | i::reconcile (property) | yes, COVERED |
| AC-3.1 | i::empty_lease | yes, COVERED |
| AC-3.2 | i::live_or_refused_claim | yes, COVERED |
| AC-3.3 | i::releases_claim | no (B2), GAP |
| AC-3.4 | i::take_over_by_lease | yes, COVERED |
| AC-3.5 | i::records_in_progress | yes, COVERED |
| AC-3.6 | i::claims_nothing | no (B3, C2), GAP |
| AC-4.1 | i::hold_before_claim; e2e hold (A1) | yes, COVERED |
| AC-4.2 | i::hold_check_status; t::hold_check_first | yes, COVERED |
| AC-5.1 | t::select_takes_update_issue_first | no (B5), GAP |
| AC-5.2 | i::retargets (property) | no (B2), GAP |
| AC-5.3 | i::retargets (property) | no (B2), GAP |
| AC-5.4 | i::skipped (property); e2e skip | yes, COVERED |
| AC-6.1 | i::mode_decides | no (B2, B3), GAP |
| AC-6.2 | i::mode_decides | yes, COVERED |
| AC-6.3 | i::mode_decides | no (B3, C5), GAP |
| AC-7.1 | issue_list::every_page | yes (C3), COVERED |
| AC-7.2 | list_prs; mr_list | yes (C3), COVERED |
| AC-7.3 | label (both forges) | yes, COVERED |
| AC-8.1 | i::records_are_check_records | yes (C4), COVERED |
| AC-8.2 | i::busy_lock | yes, COVERED |
| AC-8.3 | i::outcome_line; i::docstring | yes, COVERED |
| AC-9.1 | t::setup_copies_script | no (B5), GAP |
| AC-9.2 | t::docs_name_the_script | no (B5), GAP |
| AC-10.1 | e2e filers, claimers | no (A1, B1), GAP |
| AC-10.2 | e2e forge_facts | yes, COVERED |
| UB-1 | existing gate tests | yes, COVERED |
| UB-2 | gate::other_origins_unchanged | yes, COVERED |
| UB-3 | existing check and texts tests | yes, COVERED |
| UB-4 | claim tests, forge_claim_race | yes (C6), COVERED |
| UB-5 | fork parity, command tests | yes, COVERED |
| UB-6 | t::intake_never_drafts | yes (C7), COVERED |

COVERED 28, GAP 12.

Verdict: NOT-READY (1 A, 5 B)
