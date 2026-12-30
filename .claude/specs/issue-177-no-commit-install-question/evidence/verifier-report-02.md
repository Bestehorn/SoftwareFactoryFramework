# Verifier report 02: issue 177, rework 1 (delta)

Verdict: REFUTED

Subject: HEAD `76bb62e6943d607939f757c71341cf2b40559130` (PR 203). `git diff 06274e9..76bb62e` changes the two test
files, the decision log and the evidence. No file under `src/payload/scripts/`, `prompts/`, `templates/`, `clients/` or
`docs/` changed. Capture: `evidence/verify/mutant-rework-1.txt`, regenerated here.

## 1. Findings

**W1: REFUTES AC-1.1 (the question is asked).** File `test/test_install_mode_texts.py`, symbol
`test_rule_6_writes_nothing_until_it_is_answered`, with `_affirms`, `_clause_before`, `NEGATIONS` and `CLAUSE_MARK_RE`.
Each mutant makes Rule 6 not ask the question where `get` prints `not-installed`, and each gave 40 passed:
- NR-01: "setup doesn't ask the question below". "doesn't" is not a `NEGATIONS` token.
- NR-06: "setup cannot ask ...". The "not" in "cannot" follows a word character, so the whole-token match misses it.
- NR-02: "ask no question". The negation comes after the verb, and only the clause before it is read.
- NR-03: "do not, at this point, ask ...". The comma ends the window.
- NR-04: "nothing is asked in this run; ask the question below in the next one". The semicolon ends the window.

NR-13 ("once the framework's files are written, write nothing in the target's ...") allows a write before the answer
and gave 40 passed: `WRITE_NOTHING_SENTENCE` has no guard. NR-01, NR-02 and NR-06 change one or two words. NR-05
("do not ask") is killed.

**W2: REFUTES AC-1.1 (staging outside the target).** Symbol `test_rule_7_stages_outside_the_target` (`STAGING_SENTENCE`)
has no negation guard and does not tie the phrase to the staging directory's clause:
- NR-11: "..., never outside the target's working tree and git directory" gave 40 passed.
- NR-12: the staging directory is "inside the target's working tree", and the full phrase moves into `mkdtemp`'s `dir`
  clause of the same sentence. 40 passed: M2-10's defect again, one clause over.

**W3: REFUTES AC-1.2.** Symbol `test_both_questions_go_in_one_message` (`_affirms` on `ONE_MESSAGE`). Each mutant gave
40 passed:
- NR-07: Rule 7 "both questions shouldn't go in one message".
- NR-08: Rule 7 "both questions do not, however, go in one message".
- NR-09: Rule 6 "one message without Rule 7's question" (one word changed).
- NR-10: Rule 6 "one message; never with Rule 7's question" (the negation comes after the phrase).
- NR-14: Rule 7 "... question in one message of its own, both questions never go in one message".
  `_clause_before` reads only the first match.

**W4 (does not refute), design D3.** `src/payload/test/test_install_mode.py` `MALFORMED_MARKER_LINES` against
`COMMIT_SHA_RE`. Three mutants gave 62 passed:
- NR-15: a 64-digit upper-case sha is accepted.
- NR-16: 41 to 63 digits are accepted.
- NR-17: the SHA-256 branch is dropped.

No row is longer than 40 digits, and no valid 64-digit line is tested. This is the same class as V3, since no AC
states the length. The new rows kill M1-20 and NR-19 (`re.IGNORECASE`).

**W5 (confirms V4 closed).** `test_exclude_from_a_linked_worktree_writes_the_common_exclude_file` kills M1-27 (the
per-worktree exclude file only) and NR-18 (both files written), each with that test's own AssertionError.

**W6 (confirms no weakening).** The diff removes 16 lines from the two test files, and each is replaced by a stricter
form:
- `WRITE_NOTHING_SENTENCE` and `STAGING_SENTENCE` hold longer phrases that contain every old token.
- The asking filter's `_names` plus `_affirms` implies the old `_missing` condition.
- The one-message assert adds `_affirms`.
- `MALFORMED_MARKER_LINES` gains 3 rows and loses none.
- `Repositories.git` adds `-C <cwd>` with the same `cwd`.

The files hold no skip, xfail or importorskip, and their only marks are `parametrize`. The "skip" hits are Rule 8's
word "skipped".

**W7 (confirms red for the right reason).** Every killed run failed with an AssertionError from a test's own assert
(M2-03, 05, 10, 28, 29; M1-20; M1-27; NR-05, 18, 19). None was a load, import or type error. `evidence/red-rework-1.txt`
shows no exception type, so the regenerated capture supplies them.

## 2. Mutants

| Id | Target | Run | Result |
|---|---|---|---|
| M2-03, 05, 10, 28 | prompt | TEXTS | KILLED (1 failed, 39 passed each) |
| M2-29 | prompt | TEXTS | KILLED (2 failed, 38 passed) |
| M1-20 | `COMMIT_SHA_RE` | UE | KILLED (3 failed, 59 passed) |
| M1-27 | `Clone.exclude_path` | UE | KILLED (1 failed, 61 passed) |
| NR-01, 02, 03, 04, 06, 13 | Rule 6 | TEXTS | SURVIVED (40 passed) W1 |
| NR-05 | Rule 6 "do not ask" | TEXTS | KILLED (1 failed, 39 passed) |
| NR-11, 12 | Rule 7 staging | TEXTS | SURVIVED (40 passed) W2 |
| NR-07, 08, 09, 10, 14 | one message | TEXTS | SURVIVED (40 passed) W3 |
| NR-15, 16, 17 | `COMMIT_SHA_RE` | UE | SURVIVED (62 passed) W4 |
| NR-18 | `add_excludes` both files | UE | KILLED (1 failed, 61 passed) |
| NR-19 | `COMMIT_SHA_RE` IGNORECASE | UE | KILLED (1 failed, 61 passed) |

Totals: the 7 re-applied mutants were all killed. Of the 19 new ones, 3 were killed and 16 survived.

The two command sets:
- TEXTS is `python scripts/run_tests.py --tb=line test/test_install_mode_texts.py` (40 items).
- UE is `... --workers 1 --tb=line src/payload/test/test_install_mode.py test/e2e_installer/e2e_install_mode.py -o
  addopts=` (62 items).

The baseline and the run after every restore covered the texts, unit, layout and E2E files. Both gave 103 passed.

## 3. CI verdict for 76bb62e

`ci runs --sha 76bb62e6943d607939f757c71341cf2b40559130` lists run 52508638985 (pull_request) with that head_sha.
`wait-run` exited 0 with status completed, conclusion success. `get-jobs` shows all 9 jobs completed success. Counts
come from `ci grep`:

| Job | Count |
|---|---|
| forge-gitlab | 50 passed |
| forge | 53 passed |
| verify (lint) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (types) | CHECK SUMMARY 1 passed, 0 failed, 0 skipped |
| verify (tests) | 8581 passed; CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| verify (security) | CHECK SUMMARY 2 passed, 0 failed, 0 skipped |
| installer-e2e (ubuntu-latest) | 14 passed |
| installer-e2e (windows-latest) | 14 passed |
| report | CHECK SUMMARY 7 passed, 0 failed, 0 skipped |

8581 is 8577 (c9aea2d) plus the 3 sha rows and the linked-worktree test.

## 4. Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| Suite green on 76bb62e | `wait-run`, `get-jobs`, `ci grep` 52508638985 | FAILED-TO-REFUTE | §3 |
| V1 closed (AC-1.1) | TEXTS under M2-03, 10, 28; NR-01..06, 11..13 | REFUTED (W1, W2) | mutant-rework-1.txt |
| V2 closed (AC-1.2) | TEXTS under M2-05, 29; NR-07..10, 14 | REFUTED (W3) | mutant-rework-1.txt |
| V3 closed (D3 sha) | UE under M1-20, NR-15..17, 19 | FAILED-TO-REFUTE for the new rows; W4 | mutant-rework-1.txt |
| V4 closed (AC-2.2 worktree) | UE under M1-27, NR-18 | FAILED-TO-REFUTE | mutant-rework-1.txt |
| No weakened assert, no skip/xfail | diff read; Grep of both files | FAILED-TO-REFUTE | W6 |
| Red for the right reason | `--tb=line` of every killed run | FAILED-TO-REFUTE | W7 |

## 5. Tree restored

Every mutant was undone in its own shell call with `git -C <worktree> checkout -- <file>`, and
`git status --porcelain --untracked-files=all` was checked after each. After the last restore the only entry was
` M .../evidence/ci-verdict.txt`. Another agent changed it during this run, first seen after NR-03, and the verifier
did not touch it. HEAD stayed 76bb62e. The verifier wrote only this file and `evidence/verify/mutant-rework-1.txt`. It
made no commit and no staging, and wrote nothing under `.kiro/`.

REFUTED W1 W2 W3
