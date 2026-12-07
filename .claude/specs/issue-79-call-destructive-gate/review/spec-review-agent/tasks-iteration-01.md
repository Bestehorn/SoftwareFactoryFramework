# Tasks review — spec-review-agent — iteration 01 (whole; correctness against the base code)

Held: every `Files:` path exists except T1's and T2's modules, which are new as stated; the wave's files are disjoint;
no task edits a `config/toolchain.json` installed path (every file is a product path or a `test/` project file); each
IMPL task matches design D1 to D3 and D6 (T12 as D3's iteration-3 bullet); T5's and T6's map red holds on the base
bullets; T3's and T4's new rows send on the base (`repos/delete-branch-protection` declares `branch` multi-segment;
`create#unprotect-repository-branches-1` is `DELETE /projects/:id/protected_branches/:name`); T7's and T8's red holds
(the base sends, or exits 1 on a `.` or `..` segment, GitLab also on an empty path value; never exit 2); no existing test outside
D5 sends a class ID; no test enumerates a family module's `OP_` constants.

### B1 — T14 reads ten family constants whose names nothing spells, inside a wave dispatched whole
Severity: B
Location: tasks.md § Wave 1, T14, T15, T16, and the preamble's "reads them as D1 and D3 spell them"
Defect: T14 builds D1's GitLab table from "T15's and T16's family constants" and lists T15 and T16 under Depends in
the same wave, which the wave header dispatches whole (TEST tasks, then every IMPL task together). D1 states only the
mechanism ("an `OP_` constant of the record's family module that the record's `operation_id` reads too (as
`create.OP_CREATE_REPOSITORY_BRANCH`)"), and T15 and T16 name no constant, so concurrent implementers each choose the
names; the code has no single rule to choose by (`gitlab_dedicated.OP_IMPORT_FROM_S3` for
`gitlab-dedicated#import-a-project-from-an-aws-s3-bucket`, `branch.OP_DELETE_BRANCH` for
`create#delete-repository-branch`). A mismatch is an `AttributeError` when `gitlab_api/commands/call.py` is imported,
which fails every GitLab `call` test of the green run. The decision log's "One wave keeps design-named interfaces
between its IMPL tasks" covers T9 to T11/T13 and T10 to T12/T14 (D3 names those) but not this interface.
Material-because: unmaintainable-by-rule `parallel-by-default.md` (tasks in a wave depend only on earlier waves; the
recorded exception covers named interfaces only).
Proposed-edit: T15: "the constants `create.OP_DELETE_ALL_MERGED_BRANCHES`, `create.OP_DELETE_A_TAG`,
`plan.OP_MOVE_AN_ISSUE` and `verify.OP_DELETE_A_RELEASE` (each the anchor in upper snake case, as
`create.OP_CREATE_REPOSITORY_BRANCH`), each record's `operation_id` reading its constant, …"; T16: "the same for
`tenant_scale.OP_DELETE_A_PROJECT`, `tenant_scale.OP_TRANSFER_A_PROJECT_TO_A_NEW_NAMESPACE`,
`tenant_scale.OP_TRANSFER_A_PROJECT_TO_A_GROUP`, `tenant_scale.OP_UPDATE_A_PROJECT`,
`tenant_scale.OP_UPLOAD_A_PROJECT_AVATAR` and `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`"; T14: "… read from
`branch.OP_DELETE_BRANCH`, `issue.OP_UPDATE_ISSUE` and the names T15 and T16 spell, …"; preamble: "an IMPL task that
reads another's names reads them as D1, D3, T15 and T16 spell them".

### C1 — T2's red statement: the `--file` member cases are refused on the base too
Severity: C
Location: tasks.md § Wave 1, T2 "Red:"
Defect: "Red: as T1, but the `--query` member cases" leaves out `--file`: on the base,
`plan#update-an-issue --file labels=<path>`, `tenant-scale#update-a-project --file visibility=<path>` and
`tenant-scale#upload-a-project-avatar --file visibility=<path>` exit 2 with nothing sent, because `registry.encode`
(`KIND_ACCEPTS[Kind.SCALAR]`, `_is_scalar`) refuses a `Path` for a scalar BODY `Param`; a `-F` array or object value
is refused the same way. Those cases are red on the AC-2.1 record only, which T2 asserts, so the test stays red; the
statement is what is wrong.
Proposed-edit: "Red: as T1, but the `--query` and `--file` member cases (and a `-F` value that is not a scalar): on the
base `check_parameters` refuses a body member given with `--query`, and `registry.encode` a non-scalar value for a
scalar member (exit 2, nothing sent), so they are red on the AC-2.1 record, whose reason and members the base's
message lacks."

### C2 — T1's red statement omits AC-4.1's base scan, which passes on the base
Severity: C
Location: tasks.md § Wave 1, T1 "Red:" (T2 "as T1")
Defect: "AC-1.4's sent cases and AC-4.1's synthetic cases pass on the base by design" leaves out "the base scan holds
every GitHub D4 Match key": `destructive_matches` is the test module's own and D4's Match column lists "The matches on
the base", so that case passes before the change as well.
Proposed-edit: "AC-1.4's sent cases, AC-4.1's synthetic cases and its base scan pass on the base by design."

### D1 — T4 leaves `OP_DELETE_BRANCH` unaddressed
Severity: D
Location: tasks.md § Wave 1, T4
Defect: The three replaced rows are the only readers of `test_gitlab_api_call.py` `OP_DELETE_BRANCH`
(`"create#delete-repository-branch"`); T3 says `OP_DELETE_REF` gives way to the new ID's constant, T4 says nothing,
so the module keeps a class ID constant no case reads.
Proposed-edit: "… `BRANCH_URL` the `/protected_branches/feature%2Fx` URL, and `OP_DELETE_BRANCH` gives way to the new
ID's constant."

### D2 — T14 breaks a line mid-sentence
Severity: D
Location: tasks.md § Wave 1, T14
Defect: "the step after `call_values` and before" ends a short line and `check_parameters` opens the next.
Proposed-edit: re-wrap T14 at 120 columns.

NOT-CLEAN (0 A, 1 B)
