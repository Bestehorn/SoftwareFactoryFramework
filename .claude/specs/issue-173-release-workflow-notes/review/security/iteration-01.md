# Security review — issue #173 — design iteration 01

### X1 — The token-file path and its tests act on the checkout's real `credentials/github-pat.txt`
Severity: B
Location: design.md § D8; § D4 "Command line"; § Testing Strategy, `test/test_framework_release.py` "The token"
Defect: D8 creates the token file under the command line's `root`, which D4 fixes as `Path(__file__).resolve().parents[1]`, and the test plan exercises `--token-stdin` with no other root. The unit tests therefore create the file, hit the existing-file refusal and remove the file inside the checkout's `credentials/`. In the main checkout that file is the operator's PAT: it exists there, and it is absent in the worktree and in CI (`.gitignore` `credentials/*`), so CI stays green. D8 also does not limit the `finally` to a file this run created. Its text and its test line ("removes it after a publish and after a refusal") allow a `finally` around the exclusive create, which would delete the operator's token on the existing-file refusal.
Material-because: security — a local run of the paired tests, or a local `publish --token-stdin` next to an existing token file, works on and can delete the operator's real credential.
Proposed-edit: in D8 replace "creates `credentials/github-pat.txt` under `root` exclusively and owner-only (...), refuses when the file exists (it never overwrites an operator's token), runs D6, and removes the file in a `finally`" with "calls `token_file(*, root: Path, token: str)`, a context manager listed among D4's functions. It creates `root/credentials/github-pat.txt` exclusively and owner-only (`os.open` with `O_CREAT | O_EXCL | O_WRONLY`, mode `0o600`), yields, and in its `finally` removes only the file it created. An existing file raises `ReleaseStepError` before any write and is left as it was. `main` passes its `root`; the tests pass `tmp_path`." In Testing Strategy "The token" replace "refuses an existing file" with "refuses an existing file and leaves its bytes unchanged, every case under `tmp_path`".

### X2 — "The tag only supplies data" is false for a tag push
Severity: C
Location: design.md § D9 "Checkout"; § Security Considerations "Untrusted input"
Defect: "Each workflow run will use the version of the workflow that is present in the associated commit SHA or Git ref of the event" (docs.github.com "Workflows" / "Triggering a workflow"). A pushed `v` tag therefore runs the `release.yml` of its own commit, with that file's `permissions:` and steps. This includes a commit pushed with the tag that sits on no branch. The D6 checks apply only when that file is this design's file.
Proposed-edit: in D9 "Checkout" replace "the tag only supplies data, read by D6 itself" with "the steps check out the default branch, but the workflow file is the tagged commit's (docs.github.com "Workflows"); for a tag on a `main` commit it is a reviewed `release.yml`". In "Untrusted input" replace "a push or a dispatch needs write access already" with "a push or a dispatch needs write access already. Such a party can push a tag whose commit carries its own `release.yml` and skip every check, just as it can create a release with its own credential. The checks guard against the operator's mistakes, not against such a party".

### X3 — The residual covers a deleted tag but not a moved one
Severity: C
Location: requirements.md § Residuals (last item); design.md § Residuals; § Security Considerations "The window between check and publish"
Defect: tag protection is off (the precondition), so a tag can be moved, not only deleted, between D6 step 9 and the create call. `target_commitish` is "Unused if the Git tag already exists" (the design's quote), so the release is then published for the moved tag, whose object and commit no check read, and it carries the old notes. The residual names only deletion.
Proposed-edit: replace the residual with "A tag moved or deleted on the remote between the re-read of AC-2.3 and the create call: a moved tag receives the release, with the notes the checks read; a deleted one is created by GitHub at the default branch (docs.github.com "Create a release", `target_commitish`). No conditional create exists; tag protection closes both." Make the same change in design.md § Residuals.

### X4 — D12 does not state the test token's permissions it relies on
Severity: D
Location: design.md § D12 "Setup"
Defect: D12 uses the test token for three things: pushing `.github/workflows/ci.yml` (Workflows write), reading runs (Actions) and creating releases (Contents write). It needs no new grant, but D12 does not say so, and the Workflows row of `docs/forge-suite.md`'s permission table names only "the merge steward test's workflow file".
Proposed-edit: add to D12 "Setup": "the test token's existing Contents, Actions and Workflows write (`docs/forge-suite.md`), no new permission". In that table's Workflows and Contents rows, also name the release test.

Checked without finding:
- The tag reaches the shell only through `env:` and `--tag=`. It reaches git only after `release_tag_key` accepts it (an ASCII `fullmatch`), and the previous tag passes the same check.
- `${{ github.token }}` is the only expression in `run:`. No attacker sets it, and GitHub masks it in the log, as in `templates/ci/github-merge-steward.yml.template`.
- The wrapper and git children run with `stdin=DEVNULL` (`WrapperRunner.run`, `GitRunner._started`), so they never see the token on stdin. The wrapper reads `credentials/github-pat.txt` relative to its working directory, which is `root` (`github_wrapper.CREDENTIALS_FILE`, `_load_token`). Its refusals name the file, never its contents.
- `credential_helper_arguments` carries a file path, never the token. The wrapper's test marker limits the E2E's create call to `sff-test-*` origins.
- The contract paragraph is a `code_span` of computed text. The messages keep `_fence_of`'s adaptive fence.
- Only users with write access can dispatch the workflow. There is no `pull_request` trigger, and no artifact is uploaded.

A=0 B=1 C=2 D=1
Verdict: NOT-READY
NOT-CLEAN (0 A, 1 B)
