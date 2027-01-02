# Security review — implemented diff, iteration 01 (VERIFY) — issue #186

Scope: `git diff origin/main...HEAD` at 61d7362. Production files were read at HEAD (`git show HEAD:<path>`) because
the verifier is mutating `src/payload/scripts/github_wrapper.py` in the worktree. This pass found no A or B finding.

## Probes of the implementation

- **Where the token goes.** On GitHub, `_compare_with_target` and `_run_command` build `Transport(token=token)`,
  whose `API_ROOT` is `https://api.github.com`. `_companion_named` only compares the host of the companion's `origin`
  with `GITHUB_HOST` and never connects to it. On GitLab, `_run` builds one `Transport.from_config`, which sends to
  `https://{gitlab.hostname}/api/v4`, and `_route` reuses it. `_companion_path` and `_origin_host` use the companion's
  host and the working directory's `origin` host only as an acceptance test. No request sends the token to a host the
  settings do not name.
- **Which repository a write reaches.** A tracker verb other than `call` is given `owner`/`repo` (GitLab `project`)
  from `Route` and nowhere else. `git grep` at HEAD finds no handler in `github_api/commands` or
  `gitlab_api/commands` that reads `.git/config`, `FIELD_PROJECT_ID` or its own repository option.
- **A tracker-write `call`.** On both forges `_call_kind` answers only `REFUSED` or None, so every tracker-write
  `call` reaches `_refuse_another_destination` (GitLab `_refuse_foreign_write`). That check works out the destination
  with the same `call.path_values` the handler sends: GitHub `cmd_call`, and GitLab `call_values`, where path values
  override `-f` attributes. A numeric GitLab `id` is refused, and so is a list-valued positional `id`.
- **Other writes.** A write record outside the two tracker roots, and a GraphQL mutation, count as pull-request verbs.
  They keep `_refuse_no_commit`'s refusal.
- **The companion is the one the operator bound.** `bound_companion` returns the root record's checkout only in
  `no-commit`. In the shipped scripts, `framework_settings.write_root_record` has one caller, `install_mode`'s
  companion bind. Step 6 checks the companion against the target three ways before any write:
  - it refuses the target by name before any request;
  - it refuses the target by `id` after the two reads;
  - it requires the companion's answered `full_name` (GitLab `path_with_namespace`) to equal the name in its `origin`
    (`_companion_name_problem`, GitLab `_compare_with_target`).

  So a redirect, or a path that resolves to another repository, is refused before any write.
- **Input.** `remote_location` refuses:
  - parts that are empty, `.` or `..`;
  - local paths and drive-letter paths;
  - an empty host;
  - fewer than two parts.

  Both registries percent-encode every path value and refuse dot segments (`github_api.registry._encode_path_value`;
  `quote(safe="")` in `gitlab_api.registry`). So an odd part such as `%2e%2e` or `?` reaches the forge as one literal
  segment, and the name check then refuses it. `run_git` runs git with a fixed argv, no shell,
  `isolated_git_env()` and a timeout. The checkout is a resolved absolute path, so it cannot be read as an option.
- **Secrets in output.** No refusal formats the `origin` URL:
  - `CompanionOriginError` carries one of the fixed `ORIGIN_PROBLEMS`;
  - the host refusals name `GITHUB_HOST` or `gitlab.hostname`;
  - `{companion}` is the path the grammar read, with the authority's user information dropped (in the scheme form
    the query and fragment are dropped too).

  `test_remote_location_reads_the_url_grammar` checks that no message holds the URL, the user information or the
  password. `_origin_host` logs nothing. No new log line holds the token or a response body.
- **Fail direction.** A failing `install_mode` import, or a mode record that cannot be read, refuses a tracker write
  on both forges:
  - GitHub: `_companion_checkout` raises again.
  - GitLab: the call falls to `_target_route`, whose `_refuse_no_commit` refuses.

  A root record that names no usable root refuses every tracker verb. Every refusal is raised inside the guard in
  `main` (GitLab `_run`), before `_run_command` or the handler sends anything.
- **Gates.** `gate_filing._files_on_the_companion` exempts only creates by a wrapper script, and only in companion
  mode. The wrapper then sends them to the companion or refuses them. A `gh` or `glab` create, or a command the lexer
  cannot split, is still blocked as in no-commit. In companion mode `gate_claim` runs the framework root's wrapper for
  a read, as team mode already did. `hooklib.companion_mode` starts no process and never raises.
- **Fixtures.** The new literals that look like credentials are fakes marked `pragma: allowlist secret`. The forge
  helpers write the token only into the checkout's credential file, and they log only the checkout and the repository
  name.

A+B: 0

Verdict: READY
