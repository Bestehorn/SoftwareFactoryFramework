# Best-practice review — iteration 04 (design, delta mode)

Sources fetched 2026-12-29: git-scm.com/docs git-config, git-status, git-update-index; git/git `master`
`builtin/commit.c` (raw.githubusercontent.com); docs.python.org/3/library/subprocess.html. No MCP documentation
server covers git or Python. Scope: `tmp/spec-iter03/iteration-04-delta.diff` and its fix sites.

The delta raises nothing in this lane; the changed regions agree with the documentation and the code they name:

- Test `core.hooksPath` (§ Testing Strategy, `test_framework_installer_commands.py`): git-config FILES, "The files are
  read in the order given above, with last value found taking precedence over values read earlier" (system file
  first, `$GIT_DIR/config` after it), so the project's own `core.hooksPath` overrides the host's system value TA-B7
  quoted. The engine's project calls set no `core.hooksPath` (`git.ISOLATION_PREFIX` carries none; only the cache
  calls add `HOOKS_PATH_SETTING`), and `framework_settings.isolated_git_env` drops `GIT_CONFIG_PARAMETERS`,
  `GIT_CONFIG_COUNT` and `GIT_CONFIG_KEY_*`, so no command-line value reaches the child. `fx.GitFixture.identity`
  names an absolute path (`self.hooks.as_posix()`); git-config `core.hooksPath`: "The path can be either absolute or
  relative."
- The `subprocess.run` stand-in (AC-3.3): `IsolatedGit._spawned` calls `subprocess.run` through the module attribute,
  inside `IsolatedGit.run`'s `try`, whose `except subprocess.TimeoutExpired` builds the `GitCallError` message from
  its own `timeout` argument, not from the exception's fields, so a stand-in-raised `TimeoutExpired` reaches the same
  path as a real one (docs.python.org: "If the timeout expires, the child process will be killed and waited for. The
  TimeoutExpired exception will be re-raised after the child process has terminated"). Running the real `commit`
  first models the real end state: `builtin/commit.c` `cmd_commit` runs `update_head_with_reflog(...)`, then
  `commit_index_files()`, then `run_commit_hook(..., "post-commit", NULL)`, so a commit killed in its post-commit
  hook has moved `HEAD` and released the index lock, as the stand-in leaves them. `fx.git_call_of` returns a
  `GitCall` whose `command` field is the subcommand the stand-in matches; `fx.REAL_RUN` is `subprocess.run` captured
  at import.
- `resolve_commit`'s `COMMIT_ID_RE` check (D4 step 4): the pattern `[0-9a-f]{40}(?:[0-9a-f]{24})?` accepts both a
  SHA-1 and a SHA-256 object name, so applying it to the project's `HEAD`, `M` and `M^2` refuses no valid project
  object format; `release_commit` strips the decoded output before `fullmatch`, and "as `release_commit` does today"
  carries that. git-rev-parse `--verify` "emit it to the standard output" (verified iteration 02).
- The requirements Residual line: git-status `--ignored`, "Show ignored files as well" (not shown without it;
  `--untracked-files=normal`, "Show untracked files and directories"); git-update-index, with the bit on Git may
  "assume that the working tree file matches what is recorded in the index". So `status` shows neither case, as the
  line says.

## New findings

None.

Verdict: CLEAN (0 A, 0 B)
