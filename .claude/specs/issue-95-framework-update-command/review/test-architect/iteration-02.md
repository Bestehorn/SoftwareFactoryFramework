# Test architect - design iteration 02 (delta), issue #95

U = `src/payload/test/test_framework_update_issue.py`, X = `test/test_framework_update_command_texts.py`, E = `forge_framework_update_ask.py` (both forges).

## Resolution of iteration 01

| Finding | Verdict | Evidence (the text that now stands) |
|---|---|---|
| B1 | RESOLVED | Testing Strategy: "Its `ALL_LABELS` gains `framework-update-needs-operator`, so #93's rows that compare the `label create` names to it expect four"; UB-3 row: "unchanged, except `ALL_LABELS`". U's three uses (`LABEL_CASES` "every-label-present", `test_file_creates_absent_labels_before_issue`, the busy-lock row) stay consistent and go red until the fourth `LabelSpec` lands; `forge_framework_update.py` asserts no three-label set (its update-issue label check is `[LABEL_UPDATE]`). |
| B2 | RESOLVED | U: "the project clone's config holding `user.name`, `user.email` and `commit.gpgSign false`"; E setup: "each with `COMMIT_IDENTITY`'s entries in its local git configuration". `test/forge/ephemeral.py` `COMMIT_IDENTITY` is those three `key=value` pairs; `test/forge_gitlab/ephemeral.py` reuses it; a `git worktree add` worktree reads the clone's `.git/config`. |
| B3 | RESOLVED | AC-2.3/AC-2.4 property: "over any set of open issues with any labels (update issues, decoy titles, the hold issue, a waiting-labelled issue without `framework-update`) ... and neither touches any other issue". |
| B4 | RESOLVED | AC-1.1 oracle: "stands between the provenance lines and `## Releases crossed`" (consistent with `render_body`: provenance, `## Ask`, `## Releases crossed`); AC-1.3: "of an unlabelled issue: `## Ask`, no `## Question`". |
| B5 | RESOLVED | X list now names: exit 0 "names UPDATE and `CURRENT_ISSUE`, not `applies no release`" (no existing test pins that phrase; `test_select_takes_update_issue_first` keeps its exit-1 phrases per D11); `update.source_url --trunk`, the pin, `Refs #<N>`, the one-pass fix, `delivery.verification`, "a return re-taken with `take`", "step 2's returned work", "the push before `fail <N> --run-id`", "`A red CI run is not this case`"; AC-6.2 "the bounded wait, the one-pass fix, `delivery.merge`". Each phrase stands in D11 items 3, 5, 7, 8 and D12. |
| C1 | RESOLVED | End-to-end paragraph names the re-list before step 3's `approve`, step 7's `hold-check`s and `release`, step 10's `hold`, `hold-check` and `release`. `take` reads N with `read_issue` (`Taking.run`), so steps 2, 4 and 8 need none. |
| C2 | RESOLVED | "The module runs after `forge_framework_update.py` in file order": both conftests call `refuse_distributed_run`, and `.` sorts before `_`; GitLab `update_world` refuses any `framework-update` issue in state `all`. |
| C3, C4, C5, C6, C7 | RESOLVED | Own directory names and the GitLab keys; step 4 asserts B's record; G called a characterization row; the two text tests listed; Glossary and D7 close by exact title among issues carrying the label. |
| C8 | RESOLVED in part | The observation is stated (fixed stamp, pre-pushed branch, exit 1, branch unchanged, no worktree, no PR call); its seam is unnamed (C1 below). |

## Coverage (changed rows only)

| Criterion | Test | Red first | Status |
|---|---|---|---|
| AC-1.1, AC-1.3 | U `test_waiting_issue_body_holds_the_question`, `test_body_has_question_exactly_when_waiting` | Y | COVERED |
| AC-2.3, AC-2.4 | U `test_approve_without_number_takes_lowest_waiting`, `test_skip_without_number_takes_lowest` (property, decoys) | Y | COVERED |
| AC-3.1, AC-3.3 | U `mode` rows with the clone identity | Y | COVERED |
| AC-4.1, 4.2, 4.3, 4.7 | X `test_select_skips_needs_operator`, `test_update_section_applies_the_release`, `test_update_merges_only_after_hold_check_and_issue_read` | Y | COVERED |
| AC-4.9 | X `test_work_issue_takes_update_issue` | Y | GAP N1 |
| AC-5.1, AC-5.2 | X `test_update_section_applies_the_release` | Y | COVERED |
| AC-6.2 | X `test_command_maps_every_subcommand` | Y | COVERED |
| AC-7.1 | E steps 1-10, CI `forge`, `forge-gitlab` | Y | COVERED |
| UB-3 | #93's rows, `ALL_LABELS` of four | Y (the two label rows) | COVERED |

## New findings

### N1 — B — design.md § Testing Strategy (X list, `work-issue.md`)
Severity: B
Location: design.md § Testing Strategy, `test/test_framework_update_command_texts.py` bullet; AC-4.9
Defect: The fix of spec-review B2 added to the D11 `work-issue.md` bullet "the agent definition's UPDATE section replaces Steps 3 to 7 and Step 8's landing (a returned PR is re-claimed with `take <X> --run-id <run id>`); Step 8's close-out, on the branch `framework-update-<tag>`", but the oracle stays "`work-issue.md` Step 1 names `take`", which the pre-fix bullet (Step 2 claims with `take`, UPDATE replaces Steps 3 to 7) already satisfied, so the test cannot fail on the defect spec-review B2 found.
Material-because: AC-4.9 ("apply it as the orchestrator's UPDATE section says, never with the claim verb") is untested on the returned-PR path; Step 8's `start-issue` re-claim could return and stay green.
Proposed-edit: Replace "`work-issue.md` Step 1 names `take`" with "`work-issue.md` Step 1 names `take <X> --run-id`, the UPDATE section in place of Steps 3 to 7 and Step 8's landing, a returned PR re-claimed with `take <X> --run-id`, and Step 8's close-out on `framework-update-<tag>`".

### C1 — C — design.md § D9 step 2, § Correctness Properties AC-3.1 to AC-3.3
The oracle replaces the stamp, but D9 names no seam for it (the script has no clock today); name one (a module function returning the `%Y%m%dT%H%M%SZ` stamp) so the TEST task written before IMPL patches what IMPL provides.

Verdict: NOT-READY - NOT-CLEAN (0 A, 1 B); 1 C, 0 D; iteration-01: 5 B RESOLVED, 0 NOT-RESOLVED; 43 COVERED, 1 GAP of 44 criteria.
