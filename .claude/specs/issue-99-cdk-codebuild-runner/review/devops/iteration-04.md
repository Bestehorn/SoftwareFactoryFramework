# DevOps / IaC review — issue #99 design, iteration 04 (delta)

## Iteration-03 findings

- **B1 RESOLVED.** D6 now reads "else the main working tree's (the parent of `git rev-parse --path-format=absolute
  --git-common-dir` run in `checkout`), whether or not it is a file, so AC-5.1's "missing" refusal names the file the
  operator saves (in the main working tree the two paths are one)". Correctness Properties AC-5.1 reads "with neither
  the main tree's path is returned from the linked worktree". DL-012 supersedes only DL-011's last clause. From a linked
  worktree with no token in either tree, the refusal now names the main tree's `credentials/codebuild-github-token.txt`.
  That is the file Operability "Deploy." tells the operator to save ("of their checkout ... a run in a linked worktree
  reads that file"), so the saved token survives the removal of the run's worktree.
- **C1 RESOLVED.** D6 reads "when git cannot run or exits non-zero, the checkout's own path"; AC-5.1 reads "a
  directory that is not a repository gives its own path" (but see B2 on that example).

Fix sites with no defect:
- The main working tree itself: `git -C "D:/Code Workspace/CodingProjectSetupPrompt" rev-parse --path-format=absolute
  --git-common-dir` printed `D:/Code Workspace/CodingProjectSetupPrompt/.git`, exit 0 (git 2.53.0.windows.1). Its parent
  is the checkout, so there `find_token_file` returns its own path whether or not the file exists, and "in the main
  working tree the two paths are one" holds.
- A git failure ends in no traceback. Outside any repository, `git -C "C:/Windows" rev-parse ...` printed "fatal: not a
  git repository (or any of the parent directories): .git", exit 128. Under D6 that gives the own path, so
  `find_token_file` returns a path for every git outcome. D7's `main` calls it for every verb and always reaches `run`.
  `verify`, `synth` and `diff` never read the token. Under `deploy`, a missing file raises `read_token`'s
  `TokenFileError`, which is a `RunnerAppError`, and D7 ends the entry at `token-store` with one logged line.
- AC-6.6's `main(argv=["verify"])` example now replaces `cdk.deploy.find_token_file` with one returning a path under
  `tmp_path`. That keeps `main` from running git in the real root and from checking the live token path while
  `subprocess.run` is the fake. It matches Testing Strategy "Fakes." ("to `main` through a replaced
  `cdk.deploy.find_token_file`") and the existing `cdk.deploy.load_accounts` replacement. D7's bare
  `find_token_file(checkout=<root>)` call makes the name a `cdk.deploy` global, so the replacement takes effect.

### B2 — The new non-repository example fails wherever `tmp_path` is inside a working tree, and the project's scoped temp puts it there
Severity: B
Location: design.md § Correctness Properties AC-5.1 ("a directory that is not a repository gives its own path"); § D6
`find_token_file`
Defect: A plain directory under `tmp_path` is not outside a repository when the temp root is inside a working tree.
`.claude/hooks/gate_scoped_temp.py` writes `project / "tmp" / "os-temp"` as TMPDIR/TEMP/TMP into the session's
`.claude/settings.local.json`. The main checkout's file holds
`"TMPDIR": "D:\\Code Workspace\\CodingProjectSetupPrompt\\tmp\\os-temp"`. Pytest's base is
`Path(from_env or tempfile.gettempdir()).resolve()` (`_pytest/tmpdir.py`), and neither `scripts/run_tests.py` nor
`pyproject.toml` `addopts` passes `--basetemp`. `git -C "D:/Code Workspace/CodingProjectSetupPrompt/tmp/os-temp"
rev-parse --path-format=absolute --git-common-dir` printed `D:/Code Workspace/CodingProjectSetupPrompt/.git`, exit 0.
So in a session started in the main checkout, `find_token_file` on the example's directory returns the live
`D:/Code Workspace/CodingProjectSetupPrompt/credentials/codebuild-github-token.txt`, not the directory's own path, and
the test fails. On `ubuntu-latest`, `/tmp` is in no repository, so CI passes. My iteration-03 C1 edit introduced this
example.
Material-because: wrong-behaviour — the AC-5.1 example asserts a result that real git does not give under the project's
own scoped temp directory, so `python scripts/run_tests.py test/cdk` fails in such a session while CI passes
(`tests-must-not-fail.md`).
Proposed-edit: in Correctness Properties AC-5.1, replace "and a directory that is not a repository gives its own path"
with "and, with `subprocess.run` (D6's git call) replaced so that it once returns exit code 128 and once raises
`FileNotFoundError`, the checkout's own path is returned".

## Residuals

None new.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY — A+B: 1
