# Verifier report 03: issue 177, rework 2 (delta)

Verdict: REFUTED

Subject: HEAD `25d9f534e6a239b82a8dbdb2eadd2bdda9b0f079` (PR 203). `git diff 76bb62e..25d9f53` changes two test files
(+132, -5), the decision log and the evidence. No product file changed. Capture: `evidence/verify/mutant-rework-2.txt`,
regenerated here.

## 1. Findings

**X1: REFUTES AC-1.2 (the five-line shape, the verbatim question).** Symbol `test_rules_6_and_7_keep_their_reviewed_text`
compares `_plain(section.found())` with `RULE_6_TEXT` and `RULE_7_TEXT`. `_plain` drops every backtick, fence lines
included, so the pin cannot see where a fenced block starts or ends. Two mutants move one fence line, leave every word
in place, and pass all 996 tests that read the prompt:
- N-01: Rule 6's closing fence moves below "Record this as "Situation" ...". The question block D6 gives verbatim is
  added by this change. It gains a fourth line addressed to the agent, and Rule 6's prose loses that instruction. The
  block is now one context line, two options and a stray line. `continuous-work.md` defines the shape as "one line of
  context, two to four options". `test_rule_6_asks_the_install_mode_question` checks only the line count (at most 5)
  and the option labels, so it passes.
- N-02: Rule 7's opening fence moves above "Ask the operator once, at the start, in the five-line shape ...". The
  `update.mode` question now opens with that instruction as quoted text. The prose no longer tells the agent to ask at
  the start in that shape. No test checks the shape of Rule 7's question block.

The test's docstring claims "the whole section with its fenced blocks". That claim fails for the block boundaries.
`_folded` keeps backticks, so a pin built on it would see both mutants.

**X2 (outside the ask's scope, does not refute).** Two contradictions of AC-1.1 and AC-1.2 sit outside Rules 6 and 7,
and each passed 996:
- E-01: a new `### Rule 6a` between Rules 6 and 7 that writes `.claude/` before the question.
- E-02: a sentence in Rule 8 that writes the exclude entries before the answer.

D6 places the obligations of AC-1.1, AC-1.2, AC-5.1 and AC-5.2 in Rules 6 and 7, and the pin's stated reach is those
two sections. No criterion says that no other section contradicts them. Only a session that applies the prompt tests
that, and DL-004 rejected one. This is a residual.

**X3 (does not refute).** N-03 widens Rule 6's code span over "from the target root before any other write" and passed
996. The words of AC-5.1 and their order are unchanged. The inline code-span boundary has no role in D6 or in any test,
and no evidence here shows an agent running the span verbatim.

**X4 (confirms W1 to W3 closed for rewordings).** Every rewording below fails the pin with an `AssertionError` at
`test_install_mode_texts.py:637` that names the first differing sentence:
- the 13 text survivors of verify-02 (NR-01..04, 06..14);
- 4 contradictions placed inside the rules (P-01..04). P-03 sits inside Rule 6's fenced discovery list and P-04
  changes AC-5.2's branch.

The comparison is exact `==`, so case is not folded.

**X5 (confirms W4 closed).** Each of these is an `AssertionError` from the test's own assert:
- NR-15 fails row `sha-256-upper-case` (`test_install_mode.py:904`).
- NR-16 fails rows `sha-41-digits` and `sha-63-digits` (`:904`).
- NR-17 fails `test_marker_writes_a_sha_256_line_after_its_entry` (`:880`).

**X6 (the pin is not vacuous).** `RULE_6_TEXT` and `RULE_7_TEXT` are module-level string literals. `found` is read from
`prompts/setup-claude.txt` at test time through `Section.found` and `_read`. Seventeen text mutants fail it.

**X7 (no weakening, no dodge).** The 5 removed lines are 3 comment lines and 2 docstring lines. Each is replaced by a
longer text that names the new rows. No assert, row or test was removed, and `MALFORMED_MARKER_LINES` gains 4 rows. The
only marks are `parametrize`, and the "skip" hits are Rule 8's "skipped" vocabulary. `pyproject.toml`, the conftests and
`test/e2e_installer/pytest.ini` have no diff.

**X8 (red for the right reason).** Every kill is an `AssertionError` from a test's own assert, none a load, import,
collection or type error. `red-rework-2.txt` omits the `E` lines; the regenerated capture supplies them.

## 2. Mutants

| Id | Target | Run | Result |
|---|---|---|---|
| NR-01..04, 06, 09, 10, 13 | Rule 6 | TEXTS | KILLED, pin [Rule 6] (1 failed, 41 passed each) |
| NR-07, 08, 11, 12, 14 | Rule 7 | TEXTS | KILLED, pin [Rule 7] (1 failed, 41 passed each) |
| NR-15 | `COMMIT_SHA_RE` | UE | KILLED (1 failed, 66 passed) |
| NR-16 | `COMMIT_SHA_RE` | UE | KILLED (2 failed, 65 passed) |
| NR-17 | `COMMIT_SHA_RE` | UE | KILLED (1 failed, 66 passed) |
| P-01, P-03, P-04 | Rule 6 contradiction | TEXTS | KILLED, pin [Rule 6] |
| P-02 | Rule 7 contradiction | TEXTS | KILLED, pin [Rule 7] |
| E-01, E-02 | outside Rules 6/7 | PROMPTS | SURVIVED (996 passed), X2 |
| N-01, N-02 | fence moved | PROMPTS | SURVIVED (996 passed), X1 |
| N-03 | code span widened | PROMPTS | SURVIVED (996 passed), X3 |

TEXTS is `test/test_install_mode_texts.py` (42 items), UE the unit file and `e2e_install_mode.py` (67), PROMPTS the 21
`test/` files that read the prompt (996). Texts, unit, layout and E2E gave 110 passed at baseline and after the last
restore. PROMPTS gave 996 passed at baseline.

## 3. CI verdict for 25d9f53

`ci runs --sha 25d9f534e6a239b82a8dbdb2eadd2bdda9b0f079` lists run 52516028523 (pull_request) with that head_sha.
`wait-run 52516028523 --timeout-seconds 540` exited 0 with status completed, conclusion success. `get-jobs` shows 9 of 9
jobs completed success. The counts come from `ci grep`:

| Job | Count |
|---|---|
| forge-gitlab | 50 passed |
| forge | 53 passed |
| verify (lint) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (types) | CHECK SUMMARY 1 passed, 0 failed, 0 skipped |
| verify (tests) | 8588 passed; CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (security) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| installer-e2e (ubuntu-latest) | 14 passed |
| installer-e2e (windows-latest) | 14 passed |
| report | CHECK SUMMARY 7 passed, 0 failed, 0 skipped |

8588 is 8581 (76bb62e) plus the 2 pin rows, the 4 sha rows and the SHA-256 marker test.

## 4. Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on 25d9f53 | `ci runs`, `wait-run`, `get-jobs`, `ci grep` 52516028523 | FAILED-TO-REFUTE | §3 |
| W1, W2 closed (AC-1.1 rewordings) | TEXTS under NR-01..04, 06, 11..13, P-01, P-03 | FAILED-TO-REFUTE | mutant-rework-2.txt |
| W3 closed (AC-1.2 rewordings) | TEXTS under NR-07..10, 14, P-02 | FAILED-TO-REFUTE | mutant-rework-2.txt |
| AC-1.2 question shape held by the pin | PROMPTS under N-01, N-02 | REFUTED (X1) | mutant-rework-2.txt |
| AC-5.1, AC-5.2 held by the pin | TEXTS under P-04; PROMPTS under N-03 | FAILED-TO-REFUTE (X3) | mutant-rework-2.txt |
| Contradiction outside Rules 6/7 | PROMPTS under E-01, E-02 | out of scope (X2) | mutant-rework-2.txt |
| W4 closed (D3 sha) | UE under NR-15..17 | FAILED-TO-REFUTE | mutant-rework-2.txt |
| Pin not vacuous | file read; 17 kills | FAILED-TO-REFUTE | X6 |
| No weakened assert, no skip/xfail | diff read; Grep of both files | FAILED-TO-REFUTE | X7 |
| Red for the right reason | `--tb=short` of every kill | FAILED-TO-REFUTE | X8 |

## 5. Tree restored

Every mutant was undone in its own shell call with
`git -C <worktree> checkout -- prompts/setup-claude.txt src/payload/scripts/install_mode.py`, then
`git status --porcelain --untracked-files=all`. HEAD stayed 25d9f53; `git diff --stat` of product and test paths is
empty. From NR-16 on, the status listed ` M .../evidence/ci-verdict.txt`. Another agent
changed that file during this run, and the verifier did not touch it. The verifier wrote only this file and
`evidence/verify/mutant-rework-2.txt`, made no commit or staging, and wrote nothing under `.kiro/`. Its mutation script,
in the main checkout's `tmp/`, is deleted.

REFUTED X1
