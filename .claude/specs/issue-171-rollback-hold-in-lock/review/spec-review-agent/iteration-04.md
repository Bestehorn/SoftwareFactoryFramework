# spec-review-agent — design review iteration 04 (delta), issue #171

## Iteration-03 findings

- C1 is resolved. AC-3.3 provokes the post-commit case with the same `subprocess.run` stand-in. It runs the real `commit`, then raises `subprocess.TimeoutExpired`. `IsolatedGit._spawned` calls `subprocess.run`, so the stand-in sees the engine's call. `IsolatedGit.run` catches `subprocess.TimeoutExpired` and raises `GitCallError` ("did not finish within"). `HEAD` has moved by then, so the test exercises the reset to `H` that D4's paragraph after step 10 describes.
- C2 is resolved. requirements.md § Residuals now has the line. It names the same two cases as D4 and design § Residuals, and it adds no criterion.
- D1 is resolved. D2 lists `lock_holds`, `read_lock`, `_lock_problems`, D4 step 5 and `previous_release` (D7). D1's `Lock` bullet now ties `_lock_problems` to that same reading. `render_lock` and `read_lock` both call `_lock_problems` (`lock.py`), so the write side and the read side refuse the same holds.
- D2 is resolved. AC-5.1 binds `S`, and `H` stays the commit id of D4 and Data flow.

## Delta claims checked against the code

- `COMMIT_ID_RE` and `MESSAGE_NOT_COMMIT` are defined in `commands.py`, and only `release_commit` uses them. No other use exists under `src/` or `test/`. `git.py` already imports `re` and defines `step_name` and `REV_PARSE_VERIFY`, which `MESSAGE_NOT_COMMIT`'s `{step}` needs. So moving both constants to `git.py` needs nothing from `commands.py`.
- `fx.GitFixture.identity` sets these values:
  - `core.hooksPath` to `self.hooks`, which for `make_project` is `no_hooks(tmp_path)`, an empty directory;
  - `user.name` and `user.email`;
  - `commit.gpgsign=false`;
  - `core.autocrlf=false`.

  `ProjectGit` adds no global option, and `ISOLATION_PREFIX` sets only `credential.helper`, `credential.interactive` and `core.askPass`. When the same key is set in several files, git uses the last one it reads, and it reads the repository's own config last (git-scm git-config, FILES). So the engine's commit runs only the test's hooks directory, as the Testing Strategy states for TA-B7.
- `fx.git_call_of` gives a `GitCall` whose `command` comes after the `-c` pairs of `ISOLATION_PREFIX`, so `add`, `commit` and `reset` match by that field. `fx.REAL_RUN` is the fixture module's saved `subprocess.run`. `fx.GitFixture.git` reaches `REAL_RUN` through `run_bounded`, and so does `repository_state`, which uses `project.git`. So the stand-in never sees the oracle's own git calls.
- `MISSING_SOURCE_NAME = "no-framework.git"` exists in `test_framework_installer_commands.py`. It is the value `test_verify_no_lock` writes as a literal.
- D7's `previous_release()` returns `None` for a missing name or for a tag the guarded reading refuses. That matches requirements AC-4.2 and the three AC-4.2 test cases.

## New findings

### D1 — Components does not list `previous_release`, which D2 and D7 now name
Severity: D
Location: design.md § Components, the `framework_installer/commands.py` row
Defect: D2's caller list and D7's "Nothing to compare" bullet now name `previous_release()` as the reader that returns the previous tag or `None`, but no Components row lists it. Every other caller in D2's list appears in a row: `lock_holds` and `read_lock`/`_lock_problems` in the check and lock rows, and D4 step 5 as `RollbackCommand`.
Proposed-edit: in the `framework_installer/commands.py` row, change "`VerifyCommand.run`" to "`VerifyCommand.run`, `previous_release`".

Verdict: CLEAN (0 A, 0 B)
