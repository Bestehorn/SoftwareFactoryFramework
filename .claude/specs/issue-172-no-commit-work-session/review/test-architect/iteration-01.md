# Test architect — design review, iteration 01 (issue #172)

## Findings

### B1 — AC-1.1's oracle "exit 2, nothing sent" also holds with no refusal
Severity: B
Location: design.md § Correctness Properties, AC-1.1 and UB-5
Defect: Exit 2 with no request is also what argparse's usage error and `call`'s own refusal of a `GATED_OPERATIONS` or `DESTRUCTIVE_OPERATIONS` record give (`github_wrapper.py` `EXIT_REFUSED`; `call.py` docstring; `test_github_wrapper_marker.py` `CALL_GATED`), and no entry asserts the line naming the verb, the mode and the record.
Material-because: AC-1.1 — a row with a malformed argv or a gated record such as `issues/create` passes with no no-commit refusal.
Proposed-edit: AC-1.1: "`test_every_refused_verb_exits_2_and_sends_nothing` (both wrappers, the Glossary list, each argv one the wrapper sends with no record, a control run in the test) asserts exit 2, no request, no steward start and one log record naming the verb, `no-commit` and the record path; the write record of the `call` row is in neither `GATED_OPERATIONS` nor `DESTRUCTIVE_OPERATIONS`; E2E step 6 asserts the no-commit line as step 4 does." UB-5: "asserts the marker's line and no no-commit line."

### B2 — Three criterion clauses have no oracle
Severity: B
Location: design.md § Correctness Properties, AC-1.3, AC-2.1, AC-6.3
Defect: No named test asserts AC-1.3's message (the mode, fix now, a ledger row), AC-2.1's logged allow (`ctx.log`, `hooklib.decision_log`), or AC-6.3's exit 1 on an unreadable record.
Material-because: AC-1.3, AC-2.1, AC-6.3 — each clause can be left out with every named test green.
Proposed-edit: AC-1.3: "each asserts the block names `no-commit`, fixing the defect now and `memory_compile.py ledger add`"; AC-2.1: "and the decision log holds one `claim-before-worktree` `ALLOW` line naming the no-commit install"; AC-6.3: "`test_a_bad_disclosure_member_exits_1_naming_the_record`, over a member of another value and a record that is not JSON".

### B3 — The `required` refusal contradicts AC-6.4
Severity: B
Location: design.md § C3 step 4; § Correctness Properties, AC-6.4
Defect: AC-6.4 requires a line naming the answer and the `set` command that records it; the `required` message names neither the token `required` ("requires a disclosure") nor a `set` command, so `test_required_and_unasked_refuse_naming_the_answer` fails on the designed text or leaves the clause untested.
Material-because: AC-6.4.
Proposed-edit: C3 step 4: "`required` refuses with `<verb>: this clone records the disclosure answer required (<record>): the operator discloses and opens this pull request by hand, or records another answer with python scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent`"; AC-6.4: "each refusal asserted to name its answer and `install_mode.py set --mode no-commit --disclosure`".

### B4 — The phrase tests are bound to no site
Severity: B
Location: design.md § Correctness Properties, AC-1.4 to AC-6.5 and AC-4.2
Defect: "one per criterion and text … reads the no-commit block of each text": `auto-work.md` and `continue-work.md` get separate edits, not a block (C5); AC-5.8's sites and AC-5.5's `keep-git-clean.md` bullet lie outside every block; C5 puts `get --disclosure` and `ci runs --sha` in `work-issue.md` alone, so "each text" fails against the design while "the block" passes with the AC-5.8 sites unchanged; AC-4.2's remedy sits in the block after "Scope".
Material-because: AC-1.4, AC-3.1 to AC-3.3, AC-4.2, AC-5.1 to AC-5.5, AC-5.8, AC-6.5 — no oracle a test-first author can write.
Proposed-edit: replace the entry with: AC-1.4 → work-issue block, orchestrator section, auto-work non-negotiable 3 and "Keep issue N itself updated live", continue-work Step 2, close-session Step 3 bullet; AC-3.1 to AC-3.3, AC-5.1 to AC-5.4, AC-6.5 → work-issue block and orchestrator section; AC-5.5 → work-issue block, close-session Step 6 bullet, keep-git-clean worktree bullet; AC-5.8 → delivery.md §1 and §7, run-identity.md §5, "The SESSION verdict", close-session Issues grammar, auto-work `/goal` condition, continue-work Done; AC-4.2 → keep-git-clean "What to commit" sentence, close-session block's Step 4 bullet. Each test asserts its criterion's quoted tokens and fails when its section is not found.

### B5 — UB-1 is not protected for the wrappers
Severity: B
Location: design.md § Correctness Properties, UB-1
Defect: No test runs a wrapper with a `committed` record; the existing suites hold none (`github_wrapper_fixtures.Project.build` writes `.git/config` only, `test_gitlab_wrapper_marker.run_wrapper` no `.git`), so a refusal keyed on any readable record passes every named test.
Material-because: UB-1.
Proposed-edit: under UB-1: "`test_a_committed_record_sends_as_before` (both wrappers, a `git init` directory holding `{"mode": "committed"}`): `comment-issue` / `issue comment`, `enqueue-pr` and `create-pr` / `mr create` send their requests or start the steward as with no record."

### B6 — The E2E steps use what the forge layout suites forbid in a test module
Severity: B
Location: design.md § Testing Strategy, "The end-to-end check", steps 2, 4, 5, 7
Defect: Step 2 runs `install_mode.py set` and steps 4, 5, 7 send `create-issue` and `create-pr`, but no `forge_*.py` may import `subprocess` or read `main` (`module_problems`, both layout suites), no `test/forge/forge_*.py` may spell `create-pr` or `create-issue` (`test_no_forge_module_spells_a_creation_command`), and `SubprocessWrapperRunner` runs `PRODUCT_WRAPPER` only.
Material-because: `always-test-e2e.md` — the E2E module as described turns both layout suites red.
Proposed-edit: step 2: "records the mode with a function added to `test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py` that runs `src/payload/scripts/install_mode.py set …` in the clone"; steps 4, 5, 7: "on GitHub, `create-issue` and `create-pr` go through `ephemeral.create_issue` and `create_pull_request`; a refused one is asserted through the `ForgeCommandError` it raises, which holds the exit and the standard error (`_failure`)".

### C findings
- C1 (AC-6.1): start the mode-only `set` test from a record holding a disclosure.
- C2 (AC-5.6): add a no-commit archive-after-CAN-CLOSE row (`_archived_after_can_close`).
- C3: the AC-4.1, UB-2, UB-4, UB-7 tests are green before implementation; tasks.md says so.
- C4 (AC-6.7): assert Rule 8 no longer holds "the work session's tracker writes and merge (#172)", not only the rewritten `RULE_8_TEXT`.
- C5 (UB-6): Rule 6's verbatim pin is `test_rules_6_and_7_keep_their_reviewed_text`, not `test_rule_6_asks_the_install_mode_question`.

## Coverage

| Criterion | Test(s) | Falsifiable |
|---|---|---|
| AC-1.1 | refused-verb rows, classifier walk, call rows, no steward, E2E 4, 6 | no (B1) |
| AC-1.2 | unreadable record refuses a write | yes |
| AC-1.3 | every create, unsplittable create | partly (B2) |
| AC-1.4, AC-3.1 to AC-3.3 | `test_no_commit_work_texts.py` | no (B4) |
| AC-2.1 | no wrapper run; malformed record | partly (B2) |
| AC-2.2 | Hypothesis agreement, copies, no process | yes |
| AC-4.1 | excluded tree, real `git init` | yes (C3) |
| AC-4.2, AC-5.1 to AC-5.5, AC-5.8, AC-6.5 | phrase tests | no (B4) |
| AC-5.6 | end-state row, committed row, message | yes (C2) |
| AC-5.7 | DONE under the steward, stub records no call | yes |
| AC-6.1, AC-6.2 | set rows | yes (C1) |
| AC-6.3 | each answer; bad member | partly (B2) |
| AC-6.4 | open-pull rows, E2E 7 | no (B3) |
| AC-6.6, AC-6.7 | `RULE_8_TEXT`, disclosure question | yes (C4) |
| UB-1 | filing, verdict committed rows | no for wrappers (B5) |
| UB-2, UB-3, UB-4, UB-7 | named rows; leak-guard rows of `test_git_hooks.py` | yes |
| UB-5 | marker first | yes with B1 |
| UB-6 | Rule 6 pin, template, selftest | yes (C5) |
| E2E | both `forge_no_commit_session.py`, `forge`/`forge-gitlab` on `pull_request` | after B6 |

Verdict: NOT-READY (0 A, 6 B)
