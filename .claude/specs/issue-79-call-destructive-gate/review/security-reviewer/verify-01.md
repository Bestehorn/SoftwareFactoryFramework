# Security review — issue #79, VERIFY, iteration 01 (implemented diff 3186d59..9d184dd)

## Answers to the dispatch

- Route past the gate without the exception's conditions: none found.
  - GitHub: `body_of` keys the body by the exact `-f`/`-F` name that `refuse_destructive` intersects. `check_call`
    refuses a gated member given with `--query` or `--path`, and `--path repo=` on a record with no `{repo}`. Neither
    `repos/update` nor `issues/update` takes `*` or sets `content_type`, so `refuse_raw_body` refuses `--input` before
    the gate. `repo` is never `multi_segment` on any entry, and `_encode_path_value` quotes it with nothing safe and
    refuses `.`/`..`, so a `sff-test-x/../victim` value cannot reach another repository. No `graphql_only.py` record is
    in the class (`deleteRef`, `updateRepository` and similar are not declared).
  - GitLab: `given_members` and `attribute_values` both read names through `registry.attribute_name`, so `labels[]`
    and `visibility[]` are caught. In `call_values` the path values win over the attributes, so `values[id]` is the id
    that `expand` writes, and `registry.send` expands that same `values`. `_segment` quotes `:id` with `safe=""`, so a
    traversal hidden in a `<ns>/sff-test-*` id stays one segment. `marker_exception` reads the path of the record that
    `--endpoint`/`route` selected, and anything not under `/projects/:id` fails closed. No GitLab GraphQL record is in
    the class (`workItemUpdate`, `workItemDelete`, `branchRule*`).
- Predicates moved correctly: `marker_set` and `is_ephemeral_project` are the old bodies, word for word. Both entry
  scripts bind `_test_marker_set` (and GitLab `_is_ephemeral_project`) to them. `_refuse_unless_ephemeral` still runs
  in `github_wrapper.main` before any handler, and in `gitlab_wrapper._run` on both the delivery path and the handler
  path. Separately, `marker_exception` checks the target it resolved, so the exception does not depend on the guard.
  `test_github_wrapper_marker.py` and `test_gitlab_wrapper_marker.py` ran in `evidence/green/wave-1-neighbours.txt`
  (1443 passed).
- No value in the refusal log: the message is built from the table key, the reason, the subcommand, and the
  intersection of the given names with the entry's fixed members. Nothing the caller supplied reaches it. The AC-2.2
  properties in `test/test_github_api_call_properties.py` and `test/test_gitlab_api_call_properties.py` compare it
  against a call with fixed values.
- No new dependency: the new imports are `typing.FrozenSet` and modules from the package itself
  (`gitlab_api.commands.branch`, `gitlab_api.families.tenant_scale`, `_common`).

## Residuals

### C1 — An ungated rename can move a real repository or project into the exception's prefix
Severity: C
Location: design.md § Security Considerations, "The marker is no credential"
Defect: `repos/update -f name=sff-test-…` (GitHub) and `tenant-scale#update-a-project -f path=sff-test-…` (GitLab)
  are outside the class. Without the marker, either can rename a real repository or project into the prefix. Under the
  marker, the class delete then reaches it. This takes two deliberate steps, and the token's scopes still bound it.
  The recorded residual covers only the other direction (a former `sff-test-*` name answering `307`).
Proposed-edit: none in this change (adding `name`/`path` members would add scope). Add one findings-ledger row:
  `call marker exception | a rename into sff-test-* (repos/update name, tenant-scale#update-a-project path) is ungated,
  then deletable under the marker | issue-79 security verify-01 C1 | two deliberate steps, token-bounded | open`.

CLEAN
