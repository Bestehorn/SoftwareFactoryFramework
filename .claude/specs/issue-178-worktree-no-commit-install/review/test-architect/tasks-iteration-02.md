# Test architect — tasks review, iteration 02 (delta 9fe3ee1..33d5d17, issue #178)

Delta review: only the changed text of tasks.md and design.md (D8, P-7.2) and the fix sites of C1 to C3 and D1,
against DL-027 and DL-028. Text passed in iteration 01 stays passed.

Checks on the delta:
- Rule 8 at 33d5d17 (`prompts/setup-claude.txt`, the "lacks capabilities" paragraph) and `test/test_companion_texts.py`
  `RULE_8_TEXT` each hold "the per-issue worktree's install (#178), " as one contiguous run. When 2.1 and 2.4 both
  remove it, the file and the pin fold to the same text. That text names #183 and #172 and not #178, which is what
  P-7.2 and T4 assert. The sentence no longer holds #176 (it went out with PR #223), and neither T4 nor 2.4 asks for
  it. 2.1's red cause ("differs at Rule 8's 'lacks capabilities' sentence") is the pin edit made before 2.4.
- Task 1.1 drops the `hypothesis`/`PropertyClone` and `make_directory_link` clauses. Both still hold through "design
  § Testing Strategy 'Unit', with its fixtures": design § Unit carries both. U1 and U4 stay property-based. No row
  lost its oracle.
- The trunk merge b1584eb adds no test module. It edits `src/payload/test/test_setup_hooks.py` (wave 1),
  `test/test_git_hooks.py` (waves 1 and 2), `test/test_companion_texts.py` (wave 2, through `test/test_*_texts.py`)
  and `test/e2e_installer/e2e_no_commit_git_hooks.py` (wave 1, the directory run). No `src/` or `test/e2e_installer`
  module that the merge touched reads an edited text. `e2e_companion.py` `MAP` is a fixture path in the target. The
  wave commands still select the modules that the two waves' files reach.
- `test/test_layout.py` `tracked()` lists untracked, non-ignored files. So wave 1's red run checks the two new test
  files before the commit. `FRAMEWORK_PATH` covers only `prompts|clients|src/hooks|src/payload|templates|docs/...`.
  Every such path that wave 1's files can name already exists, so the module is a green pin in both wave 1 runs.
- F.1 as reordered:
  - Step 2 captures both waves' commands green on the head, first line `# tasks: F.1`. `hooklib.capture_for_task`
    reads that header form. The capture comes before step 5's push.
  - Step 5 reads the PR run through `ci runs --sha`, `wait-run` (re-issued on 11), `get-jobs` (every job
    `success`) and `get-logs`, covering both `installer-e2e` legs with every row passed and none skipped.
  - Step 6 gives the verifier that run's id as its whole-suite verdict. This replaces iteration 01's verifier
    before the push, which cited a run that did not yet exist.
  - Step 7's evidence push is awaited the same way.
  - The Coverage rows AC-5.2 (F.1 step 5), UB-2 and UB-5 (F.1 step 3) name the right steps.

## Iteration-01 findings

- C1 — CLOSED. Task 1.1 U6 now says "at a planned file after the first, then to write other bytes at that file".
  Design U6 keeps "a chosen planned file" under the freeze (DL-028), and P-4.1's "at any planned file" covers the
  narrowing.
- C2 — CLOSED. T5 reads "the step's command as each creation passage states it". 2.1's Red line adds "T5 finds no
  step command in either passage", so T5 goes red on its passage assertion before 2.2 and 2.3.
- C3 — CLOSED. Wave 1's second command ends in `test/test_layout.py`.
- D1 — CLOSED. 2.5 says "Validates: none (D10; `post-activity.md` item 3)", and Coverage row AC-5.1's IMPL cell is
  "1.2 is the check".

## New findings

### C4 — after a verifier fix, step 7 names a head that is not the last one CI judged
Severity: C
Location: tasks.md § Final, F.1 steps 6 and 7
Defect: When step 6 causes a fix, the fix goes out in one more push. Step 7 still names "the verified head's run id
and SHA", which is the pre-fix head, and "the final capture" (step 2's `evidence/green/final.txt`), which is also a
capture of the pre-fix head. So `evidence/ci-verdict.txt` records a run that is not the run of the final code head.
Proposed-edit: in step 6, replace "goes out in one more push, whose run is awaited as step 5's" with "is captured
again as step 2 on the fixed head and goes out in one more push, whose run is awaited as step 5's". In step 7, replace
"the verified head's run id and SHA" with "the run id and SHA of the last head that step 5 or step 6 awaited".

## Coverage

| Criterion | Property | TEST task (rows) | State |
|---|---|---|---|
| AC-1.1 | P-1.1 | 2.1 (T1) | COVERED |
| AC-1.2 | P-1.1, P-1.2 | 1.1 (U3), 2.1 (T1) | COVERED |
| AC-1.3 | P-1.1 | 1.2 (E3), 2.1 (T1) | COVERED |
| AC-2.1 | P-2.1 | 1.2 (E5) | COVERED |
| AC-2.2 | P-2.2 | 1.1 (U2), 1.2 (E3) | COVERED |
| AC-2.3 | P-2.3 | 1.1 (U1, property) | COVERED |
| AC-2.4 | P-2.4 | 1.2 (E2, E6) | COVERED |
| AC-2.5 | P-2.5 | 1.1 (U4, property; both constants), 1.2 (E4, Windows leg) | COVERED |
| AC-3.1 | P-3.1 | 1.2 (E7) | COVERED |
| AC-3.2 | P-3.1 | 1.2 (E7, plain remove) | COVERED |
| AC-3.3 | P-3.2 | 1.1 (U7), 1.2 (E1, E7, both legs) | COVERED |
| AC-4.1 | P-4.1 | 1.1 (U5 every R and condition; U6 at a file after the first) | COVERED |
| AC-4.2 | P-4.2 | 2.1 (T2) | COVERED |
| AC-5.1 | P-5.1 | 1.2 (the check), 2.1 (T7, pin) | COVERED |
| AC-5.2 | P-5.1 | 2.1 (T7, pin; `E2E_COMMAND`), F.1 step 5 | COVERED |
| AC-6.1 | P-6.1 | 1.1 (U8), 1.2 (E3) | COVERED |
| AC-6.2 | P-6.2 | 1.1 (U5 R7, R8), 1.2 (E3) | COVERED |
| AC-6.3 | P-2.3 | 1.1 (U1; U5 R5) | COVERED |
| AC-6.4 | P-2.3 | 1.1 (U1) | COVERED |
| AC-7.1 | P-1.1, P-4.2, P-7.1 | 2.1 (T1, T2, T3) | COVERED |
| AC-7.2 | P-7.2 | 2.1 (T4; `RULE_8_TEXT` without the #178 clause) | COVERED |
| UB-1 | P-1.1, P-7.1, P-8.1 | 1.1 (U5 R2), 2.1 (T1, T3) | COVERED |
| UB-2 | P-2.4 | 1.2 (E2), F.1 step 3 | COVERED |
| UB-3 | P-3.2 | 1.1 (U7), 1.2 (E1, E7) | COVERED |
| UB-4 | P-8.2 | 2.1 (T5, the step's command from each creation passage) | COVERED |
| UB-5 | P-8.3 | 2.1 (T6, pin), F.1 step 3 | COVERED |

Every TEST task still comes before its paired IMPL task in its wave. Each wave's tasks own disjoint files.

Verdict: TEST-READY (0 A, 0 B; 26 COVERED, 0 GAP)
