# Adversarial verification, issue 209: iteration 01

Change: `git diff 678a13c fee74db` (PR 218), HEAD `fee74db5f154a8ff315d9a73e94da9c66c54ce22`. The captures went to
`tmp/verify-209/`, deleted after grading (the dispatch allows no other file). Results quote their pytest summaries.

## 1. Whole-suite verdict

`github_wrapper.py get-run 52954935867`: head_sha `fee74db5f154…c54ce22`, `completed`, `success`. `get-jobs`: all 10
jobs `success`. `ci grep "e2e_git_hooks|=+ .*(passed|failed|skipped|xfail|error).* in |SKIPPED|XFAIL" 52954935867 --job
"installer-e2e|verify \(tests\)"`: `10809 passed in 301.46s` (verify (tests)); `e2e_git_hooks.py ....` with `28 passed`
on ubuntu-latest and on windows-latest. No skipped or xfail entry in any summary. FAILED-TO-REFUTE.

## 2. Mutants (one at a time; the paired tests run through `scripts/run_tests.py`; each one restored before the next)

| id | mutation | tests run | result |
|---|---|---|---|
| W1-a | `effective` returns `values[0]` | src/payload/test/test_setup_hooks.py | 20 failed, 47 passed: KILLED |
| W1-b | `resolves` returns True | same | 10 failed, 57 passed: KILLED |
| W1-c | `enable` calls `write_local` without the read-back | same | 1 failed (`test_a_worktree_value_fails…`): KILLED |
| W1-d | `session_start` drops the top-level check | same | 1 failed (`…_does_not_judge_a_subdirectory…`): KILLED |
| W1-e | `no_commit` never matches | same | 4 failed: KILLED |
| W1-f | `hook_interpreter` iterates `HOOK_INTERPRETERS`, not `names` | src/hooks/tests/test_hook_interpreter.py | 2 failed, 7 passed: KILLED |
| W2-a | both templates: pre-push skips reading stdin | test/test_git_hooks.py | 1 failed (`…larger_than_a_pipe_buffer`): KILLED |
| W2-b | both templates: outage marker ignored | same | 3 failed (`outage-marker-*` rows): KILLED |
| W2-c | both templates: `framework-root.json` ignored | test/test_framework_root_agreement.py | 19 failed, 54 passed: KILLED |
| W2-d | gate: interpreter line never added | src/hooks/tests/test_gate_git_hooks.py | 5 failed: KILLED |
| W2-e | gate: exit 3 not mapped to allow | same | 1 failed (no-commit row): KILLED |
| W2-f | `write_all` without `enable_tracked_hooks` | test_framework_installer_commands.py -k (4 issue-209 rows) | 3 failed: KILLED |
| W2-g | `apply_changes` without `enable_tracked_hooks` | same | 1 failed (`test_apply_enables…`): KILLED |
| W2-h | `enable_tracked_hooks` swallows `SetupHooksError` | same | 2 failed (both config.lock halves): KILLED |
| W3-a | layout.json row → `templates/githooks/pre-commit` → `scripts/setup-hooks.sh` | test/test_git_hooks_texts.py, test/test_framework_install_layout.py | 5 failed: KILLED |
| W3-a′ | same mutant | test/e2e_installer `-o addopts= -k e2e_git_hooks` | 2 failed (clone B, foreign marker): KILLED |
| W3-b | setup-claude.txt Part 2.3: "The operator runs `bash scripts/setup-hooks.sh`" | test_git_hooks_texts.py, test_install_mode_texts.py | 2 failed: KILLED |
| W3-c | update.txt step 3 names `bash scripts/setup-hooks.sh` | test_git_hooks_texts.py | 2 failed: KILLED |
| W3-d | W2-f's mutant under the end-to-end module | e2e `-k e2e_git_hooks` | 3 failed (clone A, clone B, marker): KILLED |

UB-7's execute bits were not mutated: `os.name == "nt"` here, and the asserting branch of
`test_enable_sets_the_execute_bits_only_on_posix` runs on Linux in CI (inside the 10809 passed).

Restoration: `git diff --exit-code` exit 0; `git hash-object` equals `git rev-parse HEAD:<path>` for all 9 mutated
files; `git ls-files --eol` is unchanged; the 5 LF files `cmp` byte-identical with `git show HEAD:<path>`. Green on the
restored tree: `168 passed` (setup_hooks, hook_interpreter, gate, bypass_spellings), `211 passed` (git_hooks,
root_agreement, git_hooks_texts, install_layout, install_mode_texts, layout), `9 passed` (installer rows, own, DL-019
rows), `4 passed` (e2e_git_hooks).

## 3. Vacuity scan: FAILED-TO-REFUTE

No skip, xfail, `importorskip`, deselection or commented-out test in the new or changed tests. The `os.name` branches
change expectations, never whether a test asserts. DL-019 `EACH_CATEGORY`: `.githooks/pre-commit` becomes
`.claude/hooks/lib/util.py`. Both are `managed`, from a directory row, kept unchanged by the newer release. The plan,
`CHANGED_SINCE_INSTALL` and `left_to_merge` change consistently, and no assertion is relaxed. Not weakened. test_layout.py `resolves` now accepts a `config/toolchain.json` source
(task 3.4), which the pinned release holds: deliberate test logic, not a dodge.

## 4. Red for the right reason: FAILED-TO-REFUTE

red/wave-1 `70 failed, 6 passed`, red/wave-2 `53 failed, 199 passed`, red/wave-3 `13 failed, 103 passed` and e2e
`2 failed, 2 passed`. Every `E` line is an `AssertionError`: a missing-file assertion made before the by-path load, the
bash template failing `ast.parse(feature_version=(3, 9))`, a `BrokenPipeError` the stdin row records, a missing
discovery, a refusal that names `/tmp/…`, a listing or text mismatch. No ImportError and no collection error. The
SyntaxError lines are the bash hook run by `python` inside a falsifying row.

## 5. Coverage of the change

Every AC and UB has a test that ran green: AC-1.1 to AC-1.6, AC-2.1 to AC-2.3, AC-3.1 to AC-3.6, AC-4.1 to AC-4.3,
AC-5.1 to AC-5.3, UB-1 to UB-12 (the rows of tasks 1.2 to 3.5). The mutants above killed the rows of every changed
production unit. `python scripts/run_tests.py --coverage src/hooks/tests/test_gate_git_hooks.py
src/payload/test/test_setup_hooks.py` (`91 passed`; exit 1 only on the repository-wide 80 % gate) reports:
`src\hooks\gate_git_hooks.py 94 19 80% 75, 87-94, 98-99, 117-119, 124, 128-130, 135-136, 156`. The gate runs in
process in its tests, so this list is exact, and no other suite runs the gate on a failing setup step (Grep).

## Refutations

**R1: UB-11 (never block or fail a session start) and AC-2.2's failure line, as design C4 steps 2 and 6 implement
them. Untested.** `gate_git_hooks.run`'s own failure paths execute in no test:
- the missing `<framework root>/scripts/setup_hooks.py` (line 75);
- the setup child's `TimeoutExpired` and its `OSError`/`SubprocessError` (87-94);
- a child status outside 0, 1 and 3 (98-99);
- the `python <path>` command form (117-119);
- `_failure` (124);
- `_as_text` and `_said` (128-136).

UB-11's bounded child rests only on `test_the_setup_child_is_bounded_below_the_session_start_registration_timeout`, which
compares two constants and never runs the handler. tasks.md 2.8 claims UB-11 and AC-2.2 for this code, and 2.3 lists no
row for steps 2 or 6.

Minimal fix: in src/hooks/tests/test_gate_git_hooks.py, add rows for:
1. a project without the setup copy: allowed, one line `GIT HOOKS NOT ENABLED: <path> is not a file. Run: …`;
2. a setup copy that writes to stderr and exits 2: allowed, one failure line holding `exited 2` and the folded stderr;
3. the setup child's run raising `subprocess.TimeoutExpired` (stderr as bytes) and `OSError`: allowed, one failure line
   each (`did not finish within 15 seconds`, `could not start (OSError: …)`);
4. one of these rows where the framework root is not the project, for the `python <path>` form.

## Observations (no criterion names them; not refutations)

- The hook program's branches for a git that will not start, fails or prints nothing, a tool that will not start, an
  unreadable outage marker and a signal-ended child are executed by no test. So are setup_hooks.py's `LocalGit`
  timeout and `OSError`, a malformed `-z` read, a read-back listing nothing after the write, and the `chmod` and
  baseline `OSError`s. No AC, UB or design step specifies them.
- Six parallel review lanes wrote `review/*/verify-01.md` in this worktree while the mutants ran. Each mutant existed
  for one test run, so a lane that ran tests in that window may have seen it.

The tree is restored to fee74db: no tracked file modified, `tmp/verify-209/` removed, and I committed nothing.

REFUTED R1
