# DevOps / IaC review — design, iteration 03 (issue #171, tier M, delta mode)

## Iteration-02 findings

- C1 (the both-failures reason names no recovery) — RESOLVED. D4's restore paragraph now ends the reason with
  "which `git reset --hard --quiet H --`, `H` written in full, discards once the named cause is removed", which also
  follows BP-B2's move from `HEAD` to `H`. The delta's git claim checks out: git/git `builtin/reset.c` `parse_args`
  takes `H` as the revision when `argv[1]` is `--` (`rev = argv[0]; argv += 2;`), so the pathspec is empty and
  `cmd_reset` runs `remove_branch_state` under `if (!pathspec.nr)`. `git.ISOLATION_PREFIX` sets only the credential
  and askpass settings, so the project's local `git config` values that the Testing Strategy adds are the ones the
  engine's revert, reset and commit read.

The delta changes no IaC, deploy or pipeline file. The Residuals rewording keeps the actions/checkout `fetch-depth`
citation and the Ubuntu-only bullet.

## New findings

### C1 — The outlasting post-commit case does not say it lowers the bound, which is the 600-second hooked bound
Severity: C
Location: design.md § Testing Strategy, AC-3.3 (the post-revert cases); § D4 "Steps" (the paragraph after step 10)
Defect: D4 step 9 bounds the commit by `COMMIT_TIMEOUT_SECONDS`, the value `framework_update_issue.HOOKED_GIT_TIMEOUT_SECONDS`
gives (`600`), and the new case needs a post-commit hook that runs past it. `.github/workflows/ci.yml` sets no
`timeout-minutes`, so a hook written to the real bound holds a worker of the tests job for that whole bound in every run.
Proposed-edit: in AC-3.3, "a post-commit hook that outlasts the commit's bound (exit 1)" → "a post-commit hook that
outlasts the commit's bound, with `git.COMMIT_TIMEOUT_SECONDS` lowered by `monkeypatch` below the hook's run time
(exit 1)".

### C2 — The rollback tests' own git config omits `core.hooksPath`, which the hook cases depend on
Severity: C
Location: design.md § Testing Strategy, `test_framework_installer_commands.py` bullet (the sentence added this iteration)
Defect: The sentence claims the engine's revert, reset and commit "need no setting of the host", but it does not list
`core.hooksPath`, which decides which hooks the engine's hooked commit runs. The fixtures pass it only on their own calls
(`framework_installer_fixtures.GitFixture.identity`, `-c core.hooksPath=…`), and the precedent `World` writes it
into the clone's config (`test_framework_update_issue.py`, `git config core.hooksPath` after the clone).
Proposed-edit: "`core.autocrlf false`, `user.name`, `user.email` and `commit.gpgSign false`" → "`core.autocrlf false`,
`user.name`, `user.email`, `commit.gpgSign false` and `core.hooksPath` (the test's own hooks directory)".

Verdict: CLEAN (0 A, 0 B)
