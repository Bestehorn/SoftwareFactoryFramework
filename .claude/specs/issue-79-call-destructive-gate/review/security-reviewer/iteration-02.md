# Security review — issue #79 design, iteration 02 (delta)

Iteration 01: B1 resolved (design.md § D6 states one class per forge, and it matches each D1 table); C1, C2 resolved
(design.md § Security Considerations, "The marker is no credential"); C3 resolved (requirements.md § Residuals,
"Access grants" and "Deletes"); D1 applied, with the slip recorded as D1 below.

Changed regions, checked for a bypass or a leak, none found:
- D3's move of `marker_set` and `is_ephemeral_project` into each `commands/_common.py`: `call` is reached only through
  the two entry scripts (`cmd_call`/`prepare_call` have no other caller under `src/`), so the entry guard
  `_refuse_unless_ephemeral` still runs before every class call. The marker suites set the marker through
  `sys._xoptions` and patch no predicate, so the alias binding leaves both readers on one definition.
- The sweep's `sff-test-<older run id>` target: on GitHub `registry._encode_path_value` writes `repo` as one segment
  (`/` becomes `%2F`) and refuses a `.` or `..` segment, and on GitLab `id` is written with `quote(safe="")`, so
  the name the exception judges is the name sent.
- AC-1.2's `--query`/`--file` member options: `registry.attribute_name` strips one trailing `[]`, so
  `labels[]` is judged as `labels`.
- AC-2.2's added `--query full_path=<text>` case: the property asserts the message is the same whatever the value,
  so no value reaches the log.

### D1 — The Overview says the GitHub class deletes secrets
Severity: D
Location: requirements.md § Overview
Defect: The parenthesis hangs off "delete its branches, tags, releases or webhooks", so it reads "delete its …
  secrets". D1's table holds only secret writes (`*/create-or-update-*-secret`), and the original text said "write its
  secrets". My iteration-01 D1 edit dropped the verb.
Proposed-edit: replace "(on GitHub also its issue comments, workflow runs and secrets; on GitLab also move an issue to
  another project)" with "(on GitHub also its issue comments and workflow runs), write its secrets (GitHub), move an
  issue to another project (GitLab)".

### D2 — Neither summary says that archiving the GitHub repository is refused
Severity: D
Location: design.md § D6, the GitHub bullet; requirements.md § Overview
Defect: `repos/update` is gated on `archived` as well as `visibility` and `private` (D1 reason "changes who can see or
  change the repository"). The bullet says "changes the visibility of the repository" and the Overview says "change
  who can see it", so neither says archiving is refused. The gap only leaves out a refusal `call` does make, so
  nothing gets sent that the docs say is refused.
Proposed-edit: in D6's GitHub bullet replace "moves or changes the visibility of the repository" with "moves,
  archives or changes the visibility of the repository"; in the Overview replace "change who can see it" with "change
  who can see it (on GitHub also archive it)".

CLEAN
