# Security review — issue #85 design, iteration 1

Lane: security-reviewer. Subject: `requirements.md`, `design.md` (D2 to D8, `## Security Considerations`).

Checked against the code and found to hold, so not raised as findings:
- The token does not reach the storage host. `github_api/transport.py` `Transport.download` sends through `_send`, which
  refuses any URL off `API_ROOT`. `CredentialStrippingRedirectHandler.redirect_request` removes `Authorization` when
  the target's origin differs, and later hops copy the stripped headers. The fixture's `job_log_routes` and
  `uncredentialed_route` answer the storage URL only to a request with no credential (AC-3.3's test).
- GitLab's trace goes to the configured origin. `gitlab_api/transport.py` `_send` refuses any other origin, and its
  own `CredentialStrippingRedirectHandler` strips the credential headers on a cross-origin hop.
- No token reaches argv. D4 has no token option, and `test_github_wrapper_compat.py`
  `test_the_credential_comes_only_from_the_file` walks the whole parser, so the `ci` group is covered.
- Ephemeral guard. GitHub `main` calls `_refuse_unless_ephemeral` before `_run_command`, and GitLab `_run` calls it
  before `Transport.from_config` and the handler. The new verbs reach their handlers only through these paths (UB-4).
- Untrusted log text. Python's `json.dumps` defaults escape U+0000 to U+001F and every non-ASCII character, and D8
  fixes `print_json`'s form. So raw ESC, C1 or CR never reaches stdout.
- Path values. `registry.expand` percent-encodes each path value with nothing safe and refuses `.`/`..`. D5 sends
  `--workflow` only after it equals a listed workflow's id or file name. Filters travel as encoded query values. The
  created ends are parsed with `fromisoformat` and written again in canonical form.
- Read-only. Every record D5 and D6 name is a `GET`: the run lists, `actions/list-repo-workflows`, the jobs lists,
  `actions/download-job-logs-for-workflow-run`, `verify#retrieve-a-log-file-for-a-job`. The forge cases' login
  lookup is `GET /user` (`users/get-authenticated`, `software-supply-chain-security#as-a-regular-user-1`).
- The caller's pattern runs locally, with no time limit on backtracking. `## Residuals` already records this.

### C1 — On GitHub, some failed log reads end the verb instead of becoming `unretrievable` (correctness lane)
Severity: C
Location: design.md § D2 (`CiForge.read_log`), § D6 step 3; requirements.md AC-4.5
Defect: The design says `read_log` "catches only its package's API error". But `github_api/transport.py`
`Transport._send` catches only `HTTPError`, `URLError`, `ValueError` and `http.client.InvalidURL`. CPython
`urllib/request.py` `AbstractHTTPHandler.do_open` wraps only `h.request`'s `OSError` in `URLError`. Errors from
`h.getresponse()` and from `answer.read()` in `_open` escape unwrapped: `http.client.RemoteDisconnected`,
`http.client.IncompleteRead`, `ConnectionResetError`. A storage host that drops the connection mid-body therefore ends
`ci grep` with a traceback and no document, where AC-4.5 asks it to go on. GitLab's `_attempt` turns `OSError` and
`HTTPException` into `GitLabAPIError` with status 0, so only GitHub is affected. The traceback carries no credential,
so this is not a security defect. It is recorded here for the correctness and test lanes.
Proposed-edit: in D2, replace "which catches only its package's API error and returns a `LogRead`" with "which catches
its package's API error, and on GitHub also `http.client.HTTPException` and `OSError` raised while the log is
fetched, and returns a `LogRead` (`http_status` null for the latter)".

### D1 — Security Considerations says the error may name a storage link, which it never does
Severity: D
Location: design.md § Security Considerations, "External input"
Defect: The text says "a GitHub storage link it may name expires after a minute". `Transport._send` writes only the
URL it was given into a message: the API URL, in `_http_failure` and the `URLError` branch. `Response.url` is
documented as "never the redirect target". So the signed storage URL never appears in the message.
Proposed-edit: replace "a GitHub storage link it may name expires after a minute (docs.github.com "Download job logs
for a workflow run")" with "on GitHub it names the API URL it was sent to, never the signed storage link
(`transport.py` `_send`, `_http_failure`)".

CLEAN
