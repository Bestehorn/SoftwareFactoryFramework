# Design review — spec-review-agent — iteration 02 (delta; correctness against the code)

Iteration-1 findings: B1 resolved (D6 gives each forge's map bullet that forge's class, GitLab without comments, runs
or secrets and with `plan#move-an-issue`; AC-5.2 restated). C1 resolved (AC-2.1 trigger). C2 resolved (D6 bullet and
§ Files name the six family modules). D1, D2 and D3 resolved (`commands/issue.py` `FIELD_STATE_EVENT` in the close and
reopen handlers). The delta's other claims about the code hold: the registry pattern names, `_common.FIELD_LABELS`,
`TOPIC_REF_PATH` and `OP_DELETE_REF` read only by `empty-body`, both `delete_leftover` argv and `LEFTOVER_AGE`,
`tenant-scale#delete-a-project` `full_path` as `Location.QUERY`, `transport.py` `RESENT_METHODS`, every Residuals ID,
`test_the_map_names_the_request_forms`, and no `src/payload/docs/`. Nothing passed in iteration 1 is contradicted.

### C1 — D3 has `gitlab_wrapper.py` import `PROJECT_PATH_SEPARATOR`, which nothing in it reads after the move
Severity: C
Location: design.md § D3 "One definition", the `gitlab_api/commands/_common.py` bullet
Defect: The bullet says `gitlab_wrapper.py` "imports them", `PROJECT_PATH_SEPARATOR` among them. Its only reader in
`gitlab_wrapper.py` is the body of `_is_ephemeral_project`, which moves into the package. `test/forge_gitlab/ephemeral.py`
and `test/test_forge_gitlab_support.py` each define their own copy and read no wrapper attribute of that name. So the
import would be unused, and ruff's F401 refuses it at commit: the lint profile selects `F` (`src/hooks/ruff.toml`,
extended by the root `ruff.toml`).
Proposed-edit: "`gitlab_wrapper.py` imports `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`, `marker_set` and
`is_ephemeral_project`, and no longer defines or imports `PROJECT_PATH_SEPARATOR`; its `_test_marker_set` and
`_is_ephemeral_project` are the package's `marker_set` and `is_ephemeral_project`."

### C2 — The requirements Overview now says the GitHub class deletes secrets
Severity: C
Location: requirements.md § Overview
Defect: "delete its branches, tags, releases or webhooks (on GitHub also its issue comments, workflow runs and
secrets; …)" puts secrets under "delete". The GitHub class writes secrets: AC-1.1 `actions/create-or-update-repo-secret`
and D1's four D4 rows. `actions/delete-repo-secret` (`DELETE …/actions/secrets/{secret_name}`) is outside AC-4.1's
pattern and outside the class. The parenthesis also puts a verb phrase ("move an issue to another project") among the
objects of "delete".
Proposed-edit: "… delete its branches, tags, releases or webhooks (on GitHub also its issue comments and workflow
runs), write its secrets (GitHub), move an issue to another project (GitLab), or replace an issue's whole label set."

### C3 — The E2E paragraph says the sweep fails the job on any non-zero exit
Severity: C
Location: requirements.md § Unchanged behaviour, the `E2E:` paragraph
Defect: "either fails the job when the delete exits other than 0" is true of the teardown: `delete_ephemeral` raises
`ForgeCommandError` on any non-zero exit. It is not true of the sweep. GitHub `delete_leftover` counts exit 1 with
`HTTP 404` as deleted. GitLab `delete_leftover` counts `_already_handled` as handled: a `404`, or a `400` holding "has
already been marked for deletion". A refusal (exit 2) fails both, and that is what the evidence relies on.
Proposed-edit: "… either fails the job when the wrapper refuses the delete (exit 2) or the delete otherwise fails; the
sweep counts a leftover that is already deleted as handled."

### D1 — The GitHub map sentence leaves out archiving
Severity: D
Location: design.md § D6, the `docs/forLLMConsumption.md` bullet
Defect: "deletes, moves or changes the visibility of the repository" does not cover `repos/update` with `archived`.
D1 refuses that call ("it changes who can see or change the repository").
Proposed-edit: "deletes, moves, archives or changes the visibility of the repository".

### D2 — The family-docstring criterion also takes in `repos.py`
Severity: D
Location: design.md § D6, the GitHub family docstring bullet
Defect: "or lists the records `call` refuses" also describes `families/repos.py`. Its docstring names the
branch-writing records that `GATED_OPERATIONS` refuses, and that text stays true after this change, yet `repos.py` is
in neither the bullet's list nor § Files. The six listed modules are exactly those whose docstring says that every
record, or every record but the ones it names, is sent.
Proposed-edit: "Each GitHub family docstring that says `call` sends every record of the family, or every record but
those it names (`actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`, `git.py`, `issues.py`), names its records
of `DESTRUCTIVE_OPERATIONS` as refused."

CLEAN
