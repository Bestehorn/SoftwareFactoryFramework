# Tasks review — spec-review-agent — iteration 02 (delta; tasks panel lane, test-coverage lens applied)

Held: T-B1 is resolved. D1 now states the rule (`OP_` and the ID's part after `#` in upper snake case), and T15 and T16
spell all ten names T14 reads: `create.OP_DELETE_ALL_MERGED_BRANCHES`, `create.OP_DELETE_A_TAG`,
`plan.OP_MOVE_AN_ISSUE`, `verify.OP_DELETE_A_RELEASE`, `tenant_scale.OP_DELETE_A_PROJECT`,
`…_TRANSFER_A_PROJECT_TO_A_NEW_NAMESPACE`, `…_TRANSFER_A_PROJECT_TO_A_GROUP`, `…_UPDATE_A_PROJECT`,
`…_UPLOAD_A_PROJECT_AVATAR` and `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`. Each one follows the rule and the existing
`create.py` convention (`OP_CREATE_REPOSITORY_BRANCH` and the eleven names beside it), and none collides with an
existing `OP_` constant of its module. Each ID is a literal `operation_id` in the module T15 or T16 edits
(`create.py`, `plan.py`, `verify.py`, `tenant_scale.py`, `gitlab_dedicated.py`), and no module under
`src/payload/scripts/` holds any of the ten as a constant or a literal outside its family, so D1's "subcommand
constant first" branch picks none of them. The two subcommand constants exist with the IDs of D1's table:
`commands/branch.py` `OP_DELETE_BRANCH = "create#delete-repository-branch"` and `commands/issue.py`
`OP_UPDATE_ISSUE = "plan#update-an-issue"`, with `FIELD_LABELS = "labels"`. Importing `branch` into `call.py` creates no
cycle, because `branch.py` imports only `registry` and `_common`. `gitlab_api/commands/call.py` already imports
`create`, `gitlab_dedicated`, `plan` and `verify` but not `tenant_scale`, so T14's parenthesis is accurate. No IMPL task
lists another IMPL task under `Depends:`. Every IMPL task depends only on TEST tasks (T1 to T8), and the names T11 to
T14 read are spelled by D3 (`TEST_MARKER_OPTION`, `EPHEMERAL_REPOSITORY_PREFIX`, `EPHEMERAL_PROJECT_PREFIX`,
`marker_set`, `is_ephemeral_project`) or by T15 and T16. The C/D items are applied: T2's red statement covers `--file`
and a non-scalar `-F`; T1's covers the base scan; T17 and T18 read "Validates: none by test", F.2 checks their
docstrings, and the coverage table no longer lists them for AC-5.1; T4 retires `OP_DELETE_BRANCH`; T14 is re-wrapped;
no line exceeds 120 columns. Coverage is unchanged: every AC and UB has a TEST or VERIFY task that can fail, and none of
the red statements' changes alters an assertion.

### D1 — T14 names `tenant_scale`'s import but not `branch`'s
Severity: D
Location: tasks.md § Wave 1, T14
Defect: T14 reads `branch.OP_DELETE_BRANCH`. `gitlab_api/commands/call.py` imports only `issue` and `mr` from
`gitlab_api.commands`, yet the parenthesis names only the `tenant_scale` import.
Proposed-edit: "(`branch` imported beside `issue` and `mr`, `tenant_scale` beside the other families)".

### D2 — T16 breaks its name list mid-sentence
Severity: D
Location: tasks.md § Wave 1, T16
Defect: The line holding only "`tenant_scale.OP_UPDATE_A_PROJECT`," is a short break inside the list. It is the same
wrap defect that iteration 1's D2 fixed in T14.
Proposed-edit: re-wrap T16 at 120 columns.

CLEAN
