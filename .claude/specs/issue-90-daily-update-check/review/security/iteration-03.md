# Security review — design iteration 03 (delta) — issue #90

## Iteration 2 findings

- **SE2-1 RESOLVED.** It differs from my edit but has the same effect (DL-012). AC-7.2 has the agent run only
  `record-source --framework <framework>`, and that form captures `remote get-url origin` ("never printed or logged"),
  removes the user information, stores it with `set_value` and prints one fixed line holding no URL. AC-7.3 carries it
  to update step 7. The D8 rows for Part 5.3, Part 6.2 and update step 7 state "`remote get-url origin` is never run on
  its own". Part 11 and PART 13 now read "`get update.source_url` prints a URL holding no user information". Correctness
  Properties AC-7.2/7.3 asserts that `token` appears on neither stream. The text tests pin `never run on its own`.
  Rejecting `sed` holds: the Kiro setup may run under PowerShell.
- **SE2-2 RESOLVED.** AC-1.5, D2 `strip_user_information`, D5 "The URL" and AC-7.2 all match the scheme without regard
  to case. Correctness Properties AC-1.5 refuses `HTTPS://user:token@…`, and AC-7.2 strips it. <!-- pragma: allowlist secret -->
- **SE2-3 RESOLVED.** Security Considerations "No credential" holds the proposed sentence word for word.

## Delta areas checked with no finding

- **Output of the success path.** `framework_settings.set_value` writes nothing to stdout and no log. For a string
  key, `_parse_string` returns the text unchanged. `_value_problems` quotes a value only for a key with `allowed`, and
  `update.source_url` has none. `_write_atomically`'s errors name the file, never the data. `main` logs only the
  details of `SettingsError` and `UpdateCheckError`. A `TimeoutExpired` message holds the argv and the bound, never
  the output.
- **Argument injection through `--framework`.** The argv is a list and no shell runs. `-C` takes the next element as
  a directory whatever its first character. Measured on git 2.53.0.windows.1: `git -C -c remote get-url origin` prints
  `fatal: cannot change to '-c'`, and `git -C --upload-pack=calc remote get-url origin` prints
  `fatal: cannot change to '--upload-pack=calc'`, both exit 128. With `--framework -x`, argparse finds no value and
  exits 2. `isolated_git_env` drops `GIT_DIR`, `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_COUNT`, so `-C` decides which
  repository git reads.
- **What is committed.** Only `config/framework.json`, holding `update.mode` and the stripped `update.source_url`.
  The stamp, the result file and the lock stay in the git directory (D3).

### SE3-1 — The failed `get-url` test does not pin git's standard error, the one stream git writes the URL to
Severity: C
Location: design.md § D2 `record_source`; § Correctness Properties AC-7.2, AC-7.3
Defect: Measured on git 2.53.0.windows.1:
`git -c remote.zz.url=https://u:tok@example.invalid/r.git -c transfer.credentialsInUrl=die remote get-url zz` prints <!-- pragma: allowlist secret -->
`fatal: URL 'https://u:<redacted>@example.invalid/r.git' uses plaintext credentials` and exits 128. Git hides the
password but keeps the user part, and GitHub's documented `https://<token>:x-oauth-basic@github.com/…` form puts the <!-- pragma: allowlist secret -->
token in the user part. D5, in the same script, folds git's standard error into its `UpdateCheckError`. D2 says only
"no message holds the URL", and the AC-7.2 test puts the token in the recorder's standard output alone. A
`record_source` built on D5's pattern passes that test and still prints the token whenever the operator's git config
sets `transfer.credentialsInUrl=die`.
Proposed-edit: in D2 `record_source`, replace "raises `UpdateCheckError` naming that step" with "raises
`UpdateCheckError` naming that step and git's exit status, never git's output". In Correctness Properties AC-7.2,
AC-7.3, replace "its standard output holding `https://user:token@example.invalid/r.git`" with "its standard output <!-- pragma: allowlist secret -->
and its standard error each holding `https://user:token@example.invalid/r.git`". <!-- pragma: allowlist secret -->

### SE3-2 — `ftp://` and `ftps://` URLs keep their user information, which git sends as the credential
Severity: C
Location: requirements.md AC-1.5, AC-7.2; design.md § D2 `strip_user_information`, § D5 "The URL"
Defect: The strip and the refusal cover `http` and `https` only. The git installation here has
`git-remote-ftps.exe` byte-identical to `git-remote-https.exe` (`cmp` exit 0). That helper treats the user information
as a credential: `ls-remote "ftps://u:tok@127.0.0.1:9/x.git"` prints <!-- pragma: allowlist secret -->
`fatal: unable to access 'ftps://127.0.0.1:9/x.git/'`, with the user information removed from the message. So an
`ftps://user:token@` origin would be stored and committed unchanged, printed by Part 11's `get`, and sent at the <!-- pragma: allowlist secret -->
listing. git-scm.com `git-fetch` GIT URLS says ftp and ftps "can be used for fetching, but this is inefficient and
deprecated; do not use them", so such an origin is unlikely.
Proposed-edit: in each listed site, replace "`http://` or `https://`" with "`http://`, `https://`, `ftp://` or
`ftps://`". Add `ftps://user:token@example.invalid/r.git` to the AC-1.5 refused URLs and to the AC-7.2 stripped <!-- pragma: allowlist secret -->
URLs. If the conductor holds the AC wording frozen, record instead one Residuals line: "An `ftp(s)://` origin keeps
its user information (a deprecated transport)."

CLEAN

Verdict: READY
