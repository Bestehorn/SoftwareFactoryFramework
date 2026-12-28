# DevOps / IaC review — issue #99 design, iteration 03 (delta)

## Iteration-02 findings

- **B1 RESOLVED.** D6 reads "`find_token_file(*, checkout) -> Path` returns `checkout / TOKEN_FILE_NAME` when it is a
  file; else the main working tree's (the parent of `git rev-parse --path-format=absolute --git-common-dir` run in
  `checkout`) when that is a file". D7's `main` passes "`token_path=find_token_file(checkout=<root>)`". Operability
  "Deploy." reads "saved the token once in `credentials/codebuild-github-token.txt` of their checkout (the one manual
  act; a run in a linked worktree reads that file, DL-011)", and D10 says the same for `docs/aws-runner.md`. A token
  saved in the main checkout is now found from the run's linked worktree. DL-011's rejection of my wording is accepted.
- **C1 RESOLVED.** Operability "Deploy." reads "the run executes
  `python scripts/suite_semaphore.py run -- python -m cdk.deploy deploy`".
- **C2 RESOLVED.** D7 reads "Any `RunnerAppError`, or a `botocore.exceptions.BotoCoreError` or `ClientError` raised
  while building the entry's session or by a step's AWS call, ends the entry at that step".
- **D1 RESOLVED.** D7 reads "raises `AppContextError` naming the key, which fails the entry at its step".

Fix sites with no defect:
- `find_token_file`'s git step on this host: git 2.53.0.windows.1 run in this linked worktree printed
  `D:/Code Workspace/CodingProjectSetupPrompt/.git` for `rev-parse --path-format=absolute --git-common-dir`, and its
  `Path(...).parent` is the first `git worktree list --porcelain` entry, the main working tree. Run from the main
  checkout, the command prints the same path, so there the own path and the main tree's are one. `test/forge/ephemeral.py`
  `main_working_tree` uses the same arguments.
- The new AC-5.1 test: `test/test_forge_support.py` `_init_checkout` seeds an empty commit under a `-c` identity before
  `git worktree add --detach`, so the test runs on `ubuntu-latest` with no global git identity.
- The semaphore wrapping: `scripts/suite_semaphore.py` `cmd_run` drops the `--` and resolves `command[0]` with
  `shutil.which`, which returns D1's absolute venv interpreter unchanged. It runs the command with `subprocess.call`, so
  the CLI's output streams to the console, and it returns the child's exit code. Nothing nests: `--group e2e`'s
  `run_tests.py test/e2e` takes its own slot only after the deploy has released its slot.
- D0.3's gloss: "When you specify a service role, CloudFormation always uses that role for all operations that are
  performed on that stack" (CloudFormation `using-iam-servicerole.html`). So, under the default bootstrap, the execution
  role is the principal that needs `GetSecretValue`.
- D7's botocore clause, checked in the venv (botocore 1.45.8): `ProfileNotFound`, `NoCredentialsError`,
  `TokenRetrievalError`, `NoRegionError`, `SSOTokenLoadError` and `EndpointConnectionError` are `BotoCoreError`s;
  `ClientError` is not one, and the clause names it separately.

### B1 — With no token in either tree, the "missing" refusal names the run's worktree, the path DL-011 rejected
Severity: B
Location: design.md § D6 `find_token_file`; § Correctness Properties AC-5.1; § Operability "Deploy."
Defect: From a linked worktree with no token in either tree, `find_token_file` returns "the checkout's own path". The
refusal then reads `<linked worktree>/credentials/codebuild-github-token.txt: missing`. "Deploy." says the run "learns
of a missing or placeholder token only from the command's refusal, which names the path". So the first deploy after
the merge, the one most likely to find no token, sends the operator's one manual act into the run's worktree instead
of "their checkout". That worktree is removed at the run's end (`keep-git-clean.md`; DL-011: "the worktree is removed
after the deploy"). `git worktree remove` refuses only on "untracked files and ... modification in tracked files"
(git-worktree docs), and it deletes ignored content: `per-worktree-venv.md` rule 5 shows this for the ignored `venv/`
(`.gitignore` `venv/`, `credentials/*`). So the saved token goes with the worktree. The next `deploy` (a rotation, or a
new account's `--env <name>`) refuses "missing" again.
Material-because: wrong-behaviour — DL-011 introduced it: the refusal routes the token to the location DL-011 rejects,
so the one manual act of AC-8.4 must be repeated at every later deploy.
Proposed-edit: in D6, replace "else the main working tree's (the parent of `git rev-parse --path-format=absolute
--git-common-dir` run in `checkout`) when that is a file; else the checkout's own path, so AC-5.1's "missing" refusal
names it" with "else the main working tree's (the parent of `git rev-parse --path-format=absolute --git-common-dir`
run in `checkout`), whether or not it is a file, so AC-5.1's "missing" refusal names the file the operator saves
(Operability "Deploy."; in the main working tree the two paths are one)". In Correctness Properties AC-5.1, "and with
neither the own path is returned" becomes "and with neither the main tree's path is returned from the linked worktree".

### C1 — The design does not say what happens when git cannot answer
Severity: C
Location: design.md § D6 `find_token_file`
Defect: D6 does not say what happens when `git` cannot run or exits non-zero (a checkout that is not a repository).
The precedent `main_working_tree` raises `ForgeSetupError` there. D7's `main` calls `find_token_file` for every verb.
So a raise that D6 leaves unspecified would end `verify`, `synth` and `diff`, which read no token, with a traceback
rather than a refusal, and no test pins the case.
Proposed-edit: append to B1's D6 sentence "; when git cannot run or exits non-zero, the checkout's own path". In
Correctness Properties AC-5.1, add "a directory that is not a repository gives its own path".

## Residuals

None new.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY — A+B: 1
