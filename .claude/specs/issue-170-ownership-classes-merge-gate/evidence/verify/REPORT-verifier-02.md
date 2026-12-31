# Adversarial verification, iteration 02 (delta): issue 170, head cfe9bf5

Scope: is each of iteration 01's F-1..F-6 closed? Each of its 29 surviving mutants (the exact diff in
`coverage-unexercised-mutants.txt`) was applied ALONE to HEAD cfe9bf5. Only the test file meant to kill it ran
(`run_tests.py --workers 1 <file>`, `-k project_copy` for K1). The file was restored with `git checkout -- <file>`, and
`git status --porcelain -- src` was proven empty before the next mutant (the driver stops otherwise). It exited 0.
Each capture holds the mutation's `git diff`, the complete pytest output, the exit code and the restore check. No
earlier capture was trusted. The orchestrator's all-at-once run is not used as evidence.

## Step 1: whole suite

| Claim | Command | Result | Capture |
|---|---|---|---|
| CI green on cfe9bf5 (UB-10) | `github_wrapper.py ci runs --sha cfe9bf55...`, `--branch ...`; `git ls-remote --heads` | NOT ESTABLISHED: `{"runs": [], "cut": null}` both; the branch is not on the remote (push blocked). The launcher bars a local full suite; CI owes the verdict | verify-02-full-suite.txt |

## Step 2: each mutant alone, its own test file

| Id | Finding | Mutation | Killed by | Result | Capture |
|---|---|---|---|---|---|
| G1 | F-1 | `run`: a call naming no target is refused | `test_allows_a_call_that_names_no_target` (30 of 30 params) | KILLED 30 failed | verify-02-G1.txt |
| G2 | F-1 | `branch_of`: no git dir is read as detached | `test_allows_a_worktree_whose_git_file_names_no_git_dir` (2) | KILLED 2 | verify-02-G2.txt |
| G3 | F-1 | `_reftable_branch`: non-UTF-8 name is read as detached | `test_reftable_head_named_not_in_utf_8_is_unreadable` | KILLED 1 | verify-02-G3.txt |
| K1 | F-2 | `project_copy`: missing copy gives `b""` | `test_project_copy_of_a_missing_structured_file_is_none` | KILLED 1 | verify-02-K1.txt |
| S1 | F-3 | `read`: decode with `errors="replace"` | three not-UTF-8 cases, as copy and as target source | KILLED 6 | verify-02-S1.txt |
| S2 | F-3 | `parse`: container member not an object passes | `permissions`/`hooks` not an object, copy and target | KILLED 4 | verify-02-S2.txt |
| S3 | F-3 | `parse`: event's groups not a list passes | that case, copy and target | KILLED 2 | verify-02-S3.txt |
| S4 | F-3 | `append`: non-list member not checked | `a target list held as a rule` | KILLED 1 | verify-02-S4.txt |
| S5 | F-6 | `_target_document`: unparseable target gives empty | `test_unparsable_target_source_is_a_release_error` (8 of 8) | KILLED 8 | verify-02-S5.txt |
| S6 | F-3 | `_hook_launches`: group shape not checked | `test_shapeless_hook_group_is_a_project_entry` (3 of 3) | KILLED 3 | verify-02-S6.txt |
| L1 | F-5 | `_texts_by_path`: no problem | `test_read_lock_refuses_each_rule[L1-*]` (2) | KILLED 2 | verify-02-L1.txt |
| L2..L8 | F-5 | each check dropped | `test_read_lock_refuses_each_rule[L<n>-*]`, only its own case | KILLED 1 each | verify-02-L2..L8.txt |
| O1..O4, O6, O7 | F-4 | each shape check dropped | `test_overlay_shape_is_refused[O<n>-*]`, only its own case | KILLED 1 each | verify-02-O1..O7.txt |
| O5 | F-4 | empty `text`/`line` accepted | `[O5-an-empty-text]`, `[O5-an-empty-line]` | KILLED 2 | verify-02-O5.txt |
| Y1 | F-6 | `_structured_item`: no object check | `test_structured_item_not_an_object_is_refused` | KILLED 1 | verify-02-Y1.txt |
| Y2 | F-6 | `_maps_target`: prefix row maps nothing | `test_prefix_row_onto_a_structured_target_is_refused` | KILLED 1 | verify-02-Y2.txt |
| R1 | F-6 | `check_structured_source`: absent source accepted | `..._source_that_is_no_file`, index 0 (`structured-source-absent`) | KILLED 1 | verify-02-R1.txt |
| R2 | F-6 | `check_structured_source`: refused kind accepted | same test, index 1 (`structured-source-a-symlink` gave `accepted`) | KILLED 1 | verify-02-R2.txt |

29 of 29 mutants killed, each one by only the gap tests written for it. In every run the failing tests are exactly the
cases named after that mutant, and every other test in the file passed. Re-confirmed green on the restored tree:
203 passed in the six files, 1 passed for `-k project_copy`, `git status --porcelain -- src` empty, HEAD cfe9bf5
(verify-02-green-after-restore.txt). Survivors: none.

## Step 3: vacuity of the new tests

FAILED-TO-REFUTE. In the seven changed test files, none of the new tests is skipped, xfailed, skipif'd, deselected,
commented out or `assert True` (Grep of the files). Every new test fails under its own mutant (step 2), so none of its
assertions is one that cannot fail. Each holds a precondition that rules out a pass for the wrong reason:
- G2 asserts `lib._git_dir_noexec(...) is None`.
- G3 asserts the answer really is not UTF-8 and that git was asked exactly `SYMBOLIC_REF_ARGS` once.
- The lock test asserts `case.document != case.valid_document`, that the valid lock is ACCEPTED, and exactly one
  problem line that names the case's words.
- Y2 asserts that the two control layouts are accepted.
- K1 tells a missing copy apart from an empty copy.

`pytest.raises(expected_exception=..., match=...)` honours `match`: `_pytest/raises.py` binds `expected_exception` by
name and passes the rest to `RaisesExc(expected_exception, **kwargs)` (`kwargs` ⊆ `match`, `check`,
`expected_exception`).

Four kills are an unexpected exception, not a failed assertion:
- S2 (AttributeError);
- S4 (AttributeError);
- S6 (TypeError/KeyError);
- Y1 (`refusal_failures` reports `raised AttributeError`).

In each, the mutant turns the asserted `EntriesError`/`ReleaseError` into a crash. That is an observable change in
behaviour, so each counts as a kill, not a vacuous pass. The cfe9bf5 helper refactors (`decide` -> `decide_input`,
`lock_refusal` -> `lock_outcome`) build the same payload and return the same kind and message. Both are exercised by
the green run.

## Step 4: red for the right reason (the gap tests' red is the mutant runs)

FAILED-TO-REFUTE. Every failure across the 29 runs is an `AssertionError`, a `Failed: DID NOT RAISE`, or the
mutant's own exception (step 3). Each run collected the whole file (or 49 items, 48 deselected). No summary line
reports an `error`, and nothing failed to load or collect.

## Step 5: closure of iteration 01's findings

| Id | Criterion | Mutants | Result |
|---|---|---|---|
| F-1 | AC-8.5 | G1, G2, G3 killed | FAILED-TO-REFUTE (closed) |
| F-2 | AC-4.2 missing copy | K1 killed | FAILED-TO-REFUTE (closed) |
| F-3 | AC-4.2 unparseable | S1, S2, S3, S4, S6 killed | FAILED-TO-REFUTE (closed) |
| F-4 | AC-7.1 | O1..O7 killed | FAILED-TO-REFUTE (closed) |
| F-5 | D1 "Rules" | L1..L8 killed | FAILED-TO-REFUTE (closed) |
| F-6 | D3 "Reading", DL-029 | Y1, Y2, R1, R2, S5 killed | FAILED-TO-REFUTE (closed) |

Not in this delta: the debf17d move of `structured_in_trees` into `release.py` (its claim is no change in behaviour)
and the e2e directory (the launcher excluded it). Neither was mutated or run here.

## Tree

Restored. `git status --porcelain -- src` was empty after each of the 29 restores and is empty now. HEAD is cfe9bf5.
No stash entry exists. The driver and its log were deleted from `tmp/`. The orchestrator's files in `tmp/` were left
untouched. The untracked files are the `verify-02-*.txt` captures, this report, and `evidence/REPORT.md`, which this
verifier did not write. No production file, test or other spec file was edited.

The whole-suite verdict (UB-10) is NOT ESTABLISHED: no CI run exists for cfe9bf5, and CI owes it on the pushed SHA.

VERIFIED
