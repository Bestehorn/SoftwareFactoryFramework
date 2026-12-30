# Security review — design iteration 04, delta (issue #171)

## Iteration-03 findings

None were raised (iteration 03 was CLEAN, 0 C, 0 D), so this lane has nothing to resolve.

## Delta review (fix sites only)

- **`resolve_commit` checks the shape (D4 step 4, § Components `git.py`).** `resolve_commit` returns the answer only
  when `COMMIT_ID_RE` (`[0-9a-f]{40}(?:[0-9a-f]{24})?`, today in `commands.py`) fully matches it. Otherwise it raises
  `GitCallError` with `MESSAGE_NOT_COMMIT`, which is what `commands.release_commit` does today. That makes the
  existing control explicit for every caller. `M` and `H` both come back from `resolve_commit`. `M` then reaches
  `revert -m 1 M` and the `M:` / `M^1:` names on `cat-file --batch` standard input. `H` reaches `reset --hard H --`
  and the recovery command in the double-failure reason. Because both are checked to be hexadecimal of a fixed length,
  neither can carry an option, a newline into the batch input or a path. The error text quotes only git's own
  `rev-parse` output of a local revision, through `repr`, so it carries no secret. The regex is linear with no nested
  quantifier. Moving the two constants into `git.py` changes no behaviour.
- **The test hooks path (§ Testing Strategy `test_framework_installer_commands.py`, AC-3.3).** The rollback tests use
  `git config` to write `core.hooksPath` into the test project's own local config. It names a directory the test owns:
  `fx.GitFixture.identity`'s empty one (`fx.no_hooks`, under `tmp_path`), or one that holds the refusing hook. Local
  config takes precedence over the host's system value, so no host hook runs in these tests. The engine's
  `ProjectGit` calls do not override `core.hooksPath`: only `CacheGit.global_options` sets it. So the test's hook
  decides the hook case, and no host setting is written.
- **The outlasting post-commit stand-in (AC-3.3 property).** This change is test-only. The stand-in runs the real
  `commit` and then raises `subprocess.TimeoutExpired`, and `IsolatedGit.run` maps that exception to `GitCallError`
  (its `except subprocess.TimeoutExpired` branch). It adds no credential, no remote and no grant.
- **The requirements Residual (assume-unchanged edit, ignored file at a path the revert re-creates).** It repeats in
  requirements.md the design D4 exception this lane accepted in iteration 03 (C4 of iteration 02). It adds no
  behaviour.

None of the changed text adds an input, a credential, a grant or a trust boundary.

Counts: 0 A, 0 B, 0 C, 0 D

Verdict: CLEAN (0 A, 0 B)
