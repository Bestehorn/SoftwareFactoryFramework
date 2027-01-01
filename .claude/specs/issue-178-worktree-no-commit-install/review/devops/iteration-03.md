# Design review — devops lane — iteration 03 (delta d045b4b..7aa746d, issue #178)

This is a delta review. It covers only the changed text of `design.md`. `git diff --name-only d045b4b 7aa746d` lists
files under the spec directory and nothing else. No CDK or AWS resource is touched, so there is nothing to synth or
diff. Iteration 02 had no open finding.

## Lens items the delta must leave intact

- CI wiring is unchanged. The delta edits no `.github/workflows/`, `templates/ci/`,
  `test/test_framework_install_ci_job.py` or `test/e2e_installer/pytest.ini` file. The delta does not touch
  § Files, so the design still writes nothing under `.github/workflows/` or `templates/` and no toolchain path.
  Iteration 02 checked three things that still hold: the `installer-e2e` matrix `os: [ubuntu-latest, windows-latest]`,
  its pinned `E2E_COMMAND`, and the `report` job's gate.
- The end-to-end rows are unchanged. The § End to end pattern paragraph was only re-wrapped:
  `git diff --word-diff=porcelain` shows no word added or removed. The fixture, E1 to E7 and the runner sentence are
  outside the delta. Every row is still a `sys.executable` child that needs no network, forge, credential or person.
- Rollback is unchanged. D5's `_undo` text gains only "on POSIX" (see below). The `git worktree remove` paragraph was
  only re-wrapped. The DL-005 removal path and the AC-3.1 and AC-3.2 argument are untouched.
- Toolchain promotion is unchanged. `_unignored` lives in `src/payload/scripts/install_mode.py`, a product file that
  § Files already lists. As before, it reaches `scripts/` only through promotion.

## Changed text checked

None of these produces a finding.

- `_unignored` (D1, R8; DL-020). It takes over the parse in `install_mode.py` `ignore_problems`:
  `checked.code not in (GIT_SUCCESS, GIT_ANSWER_NO)`. So a destination that is not ignored still gives the R8 reason,
  not a git-failure reason. The helper raises `InstallModeError`. `ignore_problems` can still return its list through
  `_collected`, which appends `error.details` to `problems`. The bind's exit code and lines therefore stay as they are
  today. `test_install_mode_companion.py`
  `test_a_bind_whose_seeded_gitignore_leaves_a_tracked_machine_file_unignored_copies_nothing` pins the bind's
  not-ignored reason, and the `verify` job's `tests` leg runs that test. R8 no longer sends the bind's
  `IGNORE_PROBES`. The worktree's `check-ignore` now asks only about paths the step places.
- Behaviour step 2 order (DL-022). R4 to R6 judge the sources before their bytes are read, and R9 judges the settings
  file when it is read. All reasons are still collected into one `WorktreeRefusalError`, and step 3 writes only after
  the plan. Exit codes and the D7 issue quote are unchanged.
- D5 "owner-only on POSIX" restates the text accurately. Iteration 02 established that the `mkstemp` mode leaves a
  file writable on Windows. It also established that E7's plain removal does not depend on a file's mode.
- The read/write table was split into more rows. The root record, `framework-hooks/`, the chain record and
  `core.hooksPath` keep "never | never (UB-3)". The clone's hook wiring is still untouched.
- U5's new examples (DL-021) live in the unit file, whose fixtures are real repositories under `tmp_path`
  (§ Unit). The `credentials/` they link to is a fixture directory, not the repository's. `pyproject.toml`
  `testpaths` puts them in CI's `verify` `tests` leg, which runs on `ubuntu-latest`. There `make_directory_link` takes
  its `symlink_to` branch. On a Windows host it takes the `_winapi.CreateJunction` branch, which needs no privilege.
  That is the same split as the `.claude/hooks/` link example that iteration 02 passed.
- The negation example is deterministic on any runner. gitignore(5) ranks "Patterns read from a `.gitignore` file"
  above `$GIT_COMMON_DIR/info/exclude` and `core.excludesFile`, so a runner's global excludes cannot hide the
  re-included file. The example re-includes a file entry, not a path under an excluded directory, so gitignore(5)'s
  "It is not possible to re-include a file if a parent directory of that file is excluded" does not apply
  (git-scm.com/docs/gitignore).
- The Inputs line now cites DL-001 to DL-019, and a Residuals line now reads "ledger". Both are wording changes with
  no operational effect.

## New findings

None.

Verdict: CLEAN (0 A, 0 B)
