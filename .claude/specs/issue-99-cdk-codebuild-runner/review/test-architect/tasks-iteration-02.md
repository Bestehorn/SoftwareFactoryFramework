# Test architect: tasks review 02 (delta)

Delta: `git diff 066f5de d78db9b` of tasks.md and design.md; DL-012, DL-013.

## Iteration-01 findings

- B1 RESOLVED — T2.5: "Done-when: in the wave's green run (T2.6 writes `cdk.json`), passes:".
- B2 RESOLVED — T3.1: "`main` doing nothing; it imports `load_accounts` and `find_token_file`." Both sources are
  earlier tasks ("Depends: T1.3, T2.7, T2.8"), so `monkeypatch.setattr` finds `cdk.deploy.load_accounts` and
  `cdk.deploy.find_token_file`. The same stub serves the delta's AC-6.6 `main(argv=["verify"])` example, which now
  replaces `cdk.deploy.find_token_file`.
- B3 RESOLVED — T2.3: "`find_token_file` returning `Path()`". D6 as DL-012 revised it gives five examples in
  Correctness Properties AC-5.1: the own file, the main tree's file, neither (the main tree's path), exit code 128 and
  `FileNotFoundError` (the checkout's own path). Each expects a path other than `Path()`, so each is red on its
  assertion.
- B4 RESOLVED — T4.2: "Done-when: after `git add docs/aws-runner.md`, passes:".
- C1 RESOLVED — preamble: "A TEST task's stub holds only the names its tests import; a test first asserts that what it
  reads exists." T2.1 and T3.2 no longer have their own clause.
- C2 RESOLVED — T1.1: "AC-1.3 as a property (files via `tmp_path_factory`)"; T2.3: "the property with files via
  `tmp_path_factory`".
- C3 RESOLVED — T2.7 now ends "it never lists the directory or opens another file in it." T4.5 now reads "D10's row, by
  a small Python script touching that one tracked file". Both can still run as written.
- C4 RESOLVED as a residual — review-latest: "Residual (test-architect C4): AC-8.1's version markers are checked by
  inspection only."
- D1 RESOLVED — T4.1: "Depends: T4.2, T4.3, T4.4, T4.5." with the "after" clause gone. T4.5: "the status lists nothing
  under `credentials/` but `credentials/README.md`:".

These checks found nothing:
- Wave 2's "and the venv's aws-cdk-lib" is true for this worktree. `venv/Lib/site-packages/` holds `aws_cdk/`,
  `constructs/`, `boto3/` and `hypothesis/`, so the red run collects.
- `.gitignore` has `!credentials/*.template`, so T2.7's template is tracked. T4.5's status check and T2.3's AC-8.6
  test in CI both depend on that.
- T4.1 no longer depends on T1.4, T2.6 and T2.7. They are in earlier waves, which are committed before wave 4 starts.
- F.1 dropped "against every entry's account". No obligation is lost: AC-7.4 still requires it, D9 parametrizes over
  `load_accounts()`, and T3.2 tests the layout.
- DL-013's devops iteration-04 B2 concerned only the non-repository example. That example now replaces D6's git call
  instead of using a directory under `tmp_path`.
- tasks.md at d78db9b is under its 15,000 B cap and has no uncommitted change.

## New in iteration 02

### D2 — T2.3's summary of AC-5.1 leaves out the two replaced-git examples
Severity: D
Location: tasks.md § Wave 2, T2.3
Defect: DL-013 added two `find_token_file` examples that replace `subprocess.run` (exit code 128,
`FileNotFoundError`) and need no `git init` repository. T2.3's parenthetical still lists only "`find_token_file` over
a `git init` repository and a `git worktree add` worktree under `tmp_path`".
Material-because: not material. "Correctness Properties AC-5.1" points to the design list, which includes both.
Proposed-edit: "and `find_token_file` over a `git init` repository and a `git worktree add` worktree under `tmp_path`"
→ "and every `find_token_file` example" (a cut).

## Coverage

No row has changed status since iteration 01: COVERED 44, GAP 0. The rows that carried a finding note there (AC-1.3,
AC-5.1, AC-5.2, AC-6.6, AC-8.2, AC-8.4) are still COVERED, with the note cleared. AC-8.1 stays COVERED, with its
marker residual (C4). AC-5.1's two new design examples are in T2.3 → T2.7. AC-6.6's replaced
`cdk.deploy.find_token_file` is in T3.1 → T3.3.

CLEAN

Verdict: READY (A+B: 0)
