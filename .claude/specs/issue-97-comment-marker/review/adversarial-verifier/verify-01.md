# Adversarial verification 01 — issue #97, hidden comment marker (tier M)

Target: worktree `.claude/worktrees/issue-97`, branch `issue-97-comment-marker`, HEAD
`6f9d55d28fc81c7d3cfe1e2811fd006c96eb42ae`, base `a90e595`, PR #146. Captures: `evidence/verify/full-suite.txt`,
`mutant-wave-1.txt`, `mutant-wave-2.txt` (every run's complete output, exit and verdict).

## CI verdict (step 1)

Run 51176154050: `wait-run` → `"status": "completed", "conclusion": "success"` (exit 0); `get-run` `head_sha`
`6f9d55d28fc81c7d3cfe1e2811fd006c96eb42ae` = worktree HEAD, event `pull_request`, attempt 1. `get-jobs`: forge-gitlab,
forge, verify (tests), verify (lint), verify (types), verify (security), report — all `completed success`.
verify (tests): `5703 passed in 146.62s`, no SKIPPED/XFAIL/XPASS/ERROR/FAILED line. forge: `collected 30 items`,
`30 passed in 62.85s`, `test_an_issue_round_trip PASSED`, 4 × `test_each_filter_keeps_the_comment_hit[...] PASSED`.
forge-gitlab: `30 passed in 54.35s`, `test_an_issue_and_label_round_trip PASSED`, `test_the_issue_and_note_records
PASSED`, 4 × `test_each_filter_alone_keeps_the_comment_hit[...] PASSED`. No job failed, so no failing test to quote.

## Claims

| Claim | Command (worktree, `python scripts/run_tests.py …`) | Result | Capture |
|---|---|---|---|
| Suite green on the SHA | wrapper `wait-run`, `get-jobs`, `ci grep` | FAILED-TO-REFUTE | full-suite.txt |
| AC-1.1/1.2/1.3 marker, reader, one text | W1-M5, W1-M6 on marker + properties files | FAILED-TO-REFUTE (killed 10, 25) | mutant-wave-1.txt |
| AC-2.1/2.3 marked once, marked/white space as given | W1-M1, W1-M2 | FAILED-TO-REFUTE (16, 9) | mutant-wave-1.txt |
| UB-2 `marked_members` copies, marks only a `str` body | W1-M3, W1-M4, W2-M4 | FAILED-TO-REFUTE (6, 12, 1) | mutant-wave-1/2 |
| AC-3.1 steward adapters mark | W1-M7/M8/M9 `-k steward_comment` | FAILED-TO-REFUTE (4, 2, 2) | mutant-wave-1.txt |
| AC-3.2 steward exactly once | W1-M10, W1-M11 | FAILED-TO-REFUTE (9, 19) | mutant-wave-1.txt |
| AC-3.3 readers on marked texts | W1-M12, W1-M13; W1-M12b `-k MarkingHost` | FAILED-TO-REFUTE (5, 6; 6 MarkingHost scenarios) | mutant-wave-1.txt |
| UB-5 marks found in marked comments | W1-M14/M15/M16 `-k "interrupted_culprit or red_environment or verdict"` | FAILED-TO-REFUTE (each killed by its `[MarkingHost]` case alone; `[FakeHost]` passed) | mutant-wave-1.txt |
| AC-2.2 the sets and their completeness | W2-M1, W2-M6, W2-M10 | FAILED-TO-REFUTE (4, 4, 2) | mutant-wave-2.txt |
| AC-2.1/2.2 marked before transport/encode | W2-M7 | FAILED-TO-REFUTE (10) | mutant-wave-2.txt |
| UB-1 non-comment writes as given | W2-M3, W2-M5, W2-M8, W2-M9 | FAILED-TO-REFUTE (3, 2, 1, 2) | mutant-wave-2.txt |
| UB-4 refusals before any request | W2-M2 + `test_github_api_call.py` | FAILED-TO-REFUTE (equivalent mutant, O-1) | mutant-wave-2.txt |
| AC-4.1–4.4, UB-6 live forges | CI `forge`, `forge-gitlab` | FAILED-TO-REFUTE | full-suite.txt |
| No vacuous test | grep, read (step 3) | FAILED-TO-REFUTE | this file |
| Red for the right reason | grep of `evidence/red/` (step 4) | FAILED-TO-REFUTE | red/wave-1.txt, red/wave-2.txt |
| Every added line exercised | CI coverage rows (step 5) | FAILED-TO-REFUTE | full-suite.txt |

Mutants, one change each: W1-M1 github `marked_text` without the `carries_marker` test; M2 gitlab `marked_text`
without the white-space test; M3 `marked_members` marks `str(body)` of any body; M4 it edits the given mapping; M5
`carries_marker` matches the bare name; M6 gitlab `MARKER` gains a space; M7/M8/M9 `GitHubAPI.pr_comment`,
`GitLabAPI.pr_comment`, `GitLabAPI.issue_comment` send `text`; M10 `ms.marked_text` appends always; M11
`COMMENT_SEPARATOR = "\n"`; M12/M13 `last_landing`/`claim_started` skip a comment holding `COMMENT_MARKER`; M14/M15/M16
culprit, streak and verdict marks tested with `endswith`. W2-M1/M6/M10 drop an id from a set; M2 marks before
`_check_names`; M3/M8 mark every record; M4 drops `body is not None`; M5/M9 add `issues/update`,
`plan#create-a-snippet-note`; M7 marks after `encode`. Re-confirm on the restored tree: wave 1 `123 passed`, `17
passed`, `27 passed`; wave 2 `175 passed`. Wave 3 has no IMPL; its capture is the two forge jobs.

## Findings (none refutes)

- O-1: W2-M2 survived as an equivalent mutant. `marked_members` returns `dict(members)` with only an existing `str`
  `body` value replaced, and `_check_names` reads only the names of `given` (`for name in (given or {})`), so its
  verdict and message are the same in either order (`149 passed`, `test_github_api_call.py` included). D2's "after
  `_check_names`" has no observable effect to pin.
- O-2: `MarkingHost.stored_comment` builds its stored comments with `ms.marked_text`, the code under test. That input
  is pinned to the literal oracle by `test_the_last_landing_line_wins_on_marked_comments` and
  `test_claim_started_reads_a_marked_hand_off_note` (`marked == [literal_marked(...)]`) and by the properties'
  `_marked_sequence`; W1-M14..M16 show the MarkingHost re-runs catch a mark lost behind the comment marker.
- O-3: `get-pr-checks 146` prints `"combined_status": "pending"` with `"statuses": []`: no commit status exists; the
  seven check runs are `completed`/`success`.
- O-4: under W2-M8 `test_issue_create_sends_its_description_as_given` passes (it sends `description`, not `body`); the
  snippet-note test kills the mutant.

## Step 3 — vacuity

Grep of the eleven new or changed test files for `pytest.skip|xfail|importorskip|mark.skip|skipif|deselect` and for
commented-out tests or asserts: no match. Every new test asserts; expected texts are the tests' own literals
(`CLAIM_MARKED`, `literal_marked`, `_marked_literal`, `MARKED_COMMENT_BODY`, `marked`), never output of the code under
test (O-2 is the one input built by it). `c_only=True` on `_comment_issue_cases` is the declared fork deviation
(`requirements.md` "Tests whose expectation changes"); `test_github_wrapper_compat.py` still pins the marked bodies
(red wave 2: four `comment-issue/...` golden failures).

## Step 4 — red captures

`red/wave-1.txt`: `142 failed, 88 passed`; 142 `E   AssertionError` lines and no other exception or collection error
("the comment marker copy … does not exist", "defines no COMMENT_MARKER", "merge_steward.marked_text is missing",
payload inequalities). `red/wave-2.txt`: `41 failed, 984 passed`; 41 `AssertionError` lines, none other ("defines no
COMMENT_WRITE_OPERATIONS", "sent {'body': 'Claimed by the fleet.'}, not the literal marked text", golden differences).

## Step 5 — coverage

CI rows: both `comment_marker.py` `17 0 100%`; `github_api/registry.py` missing 146, 200; `gitlab_api/registry.py`
missing 464, 964; `merge_steward.py`'s missing list holds none of the added lines (the three constants,
`marked_text`, the three adapter bodies). The edits to `issues.py`, both `call.py` and `issue.py` are docstrings. Each
AC/UB id has a killing mutant or a named forge test above; UB-3 is asserted on every wrapper case (`_body_sent`,
`sent_json_body`: standard output equals the fake forge's reply).

## Restoration

After every mutant the driver restored the file's bytes and checked its SHA-256; at the end the five mutated files hash
to the pre-run values, HEAD is `6f9d55d`, and `git status --porcelain` lists only untracked `evidence/verify/`, this
file and five sibling lanes' `review/*/verify-01.md` (not written here). The runs wrote the ignored caches
`.hypothesis/` and `__pycache__/`. The scratch driver in the main checkout's `tmp/` is deleted.

VERIFIED
