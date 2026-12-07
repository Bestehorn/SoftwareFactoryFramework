# Standards review — issue #79 design, iteration 01

### B1 — The User Prompts sections quote no initiating prompt
Severity: B
Location: requirements.md § User Prompts item 1; design.md § User Prompts item 1
Defect: Item 1 says the backlog run's prompt "is recorded in `prompts.md`", but `prompts.md` holds no prompt of that run
(its items are "File the three", the Q1 history and the Q1 answer). So neither document quotes the prompt that started
the spec. `document-user-prompts.md` §1 requires that quote, and the precedent specs carry it (#46 and #63
`requirements.md` quote the `/auto-work` prompt; #78 `change.md` quotes "File the three").
Material-because: unmaintainable-by-rule `.claude/rules/document-user-prompts.md` ("captures the verbatim prompts …
including the first prompt that initiated the spec").
Proposed-edit: in both documents replace item 1 with: `1. Operator, 2026-11-30, on decision 10 of
\`docs/reports/forge-convenience-layer-2026-11-29.md\` ("Should \`call\` refuse destructive operations?"): "File the
three". Issue #79 was filed from that answer; the backlog run that claimed it derived this spec from the issue's body,
with no interview (\`qa_log.md\`).`

### C1 — `test_marker_set` gives shipped code a pytest-collectable name
Severity: C
Location: design.md § D3 "One definition"
Defect: D3 makes `test_marker_set()` a public function of both `_common.py`. No function under `src/payload/scripts/` is
named `test_*` today (Grep `^def test_`: no match), and the entry scripts use the private `_test_marker_set`. With
`testpaths` covering `src/payload/test` and `test` and pytest's default `test` prefix, a test module that imports the
function by name has pytest collect it and run it as a test.
Proposed-edit: rename it `marker_set()` in D3, D6 and § Files; the entry scripts keep binding `_test_marker_set` to it.

### C2 — `PROJECT_PATH_SEPARATOR` is missing from D3's GitLab move list
Severity: C
Location: design.md § D3, the `gitlab_api/commands/_common.py` bullet
Defect: The body of `gitlab_wrapper._is_ephemeral_project` reads `PROJECT_PATH_SEPARATOR`, and nothing else reads it
(Grep: one definition, one use). Moving the body without it leaves the constant dead in the entry script.
Proposed-edit: in that bullet, make the list read "`TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`,
`PROJECT_PATH_SEPARATOR`, `test_marker_set()` and `is_ephemeral_project(*, project_id)`", and delete
`PROJECT_PATH_SEPARATOR` from `gitlab_wrapper.py`.

### C3 — D1 does not say how gated member names are written
Severity: C
Location: design.md § D1, the sentence "Each reason is a `REASON_*` constant."
Defect: `coding-standards.md` §1 says JSON field names are constants. Both `call.py` already follow it for parameter
names (`PATH_OWNER`, `PATH_REPO`, `PATH_PROJECT`), and GitHub `_common.py` already has `FIELD_LABELS`. D1 says the
reasons are constants but says nothing about the members `visibility`, `private`, `archived` and `labels`.
Proposed-edit: make the sentence read "Each reason is a `REASON_*` constant and each member a `MEMBER_*` constant;
GitHub's `labels` is `_common.FIELD_LABELS`."

### C4 — D6 leaves out the step-listing docstrings and the family comments
Severity: C
Location: design.md § D6
Defect: Three kinds of text go stale once the new step exists. The docstrings of GitHub `cmd_call` and GitLab
`prepare_call` list every refusal step in order. Each family module also has a comment above its `OP_` block naming the
table that reads it (`create.py`: "`commands/call.py`'s `GATED_OPERATIONS` maps each to `None`"). D6 names only the
module docstrings.
Proposed-edit: add to D6: "`cmd_call`'s and `prepare_call`'s docstrings name `refuse_destructive` at its place; each
family module's new `OP_` constants sit under a comment naming `DESTRUCTIVE_OPERATIONS`."

### C5 — D4 restates the path grammar instead of naming the registry's patterns
Severity: C
Location: design.md § D4, "A path segment is a path parameter when …"
Defect: The registries already define this grammar: GitHub `registry.PATH_PARAMETER_PATTERN`; GitLab `registry.PLACEHOLDER`,
`registry.OPTIONAL_GROUP` and `registry.OPTIONAL_SUFFIX`. D4 describes the grammar again in prose, which invites a second
parser in each test module (`design-principles.md` §2, reuse before adding).
Proposed-edit: make the sentence read "A path segment is a path parameter when it matches the registry's pattern
(GitHub `registry.PATH_PARAMETER_PATTERN`; GitLab `registry.PLACEHOLDER`, read without `registry.OPTIONAL_GROUP`
groups and the `registry.OPTIONAL_SUFFIX` suffix); any other segment is static."

### D1 — `destructive_matches(record)` takes a positional parameter
Severity: D
Location: design.md § D4
Defect: Every other signature in the design takes keyword-only parameters, e.g. `is_ephemeral_project(*, project_id)`.
Proposed-edit: `destructive_matches(*, record)`.

### D2 — The snippet's bare "AC-2.1" in GitHub `call.py`
Severity: D
Location: design.md § D1, the `Destructive` docstring
Defect: In that module a bare design reference means #28's; references to later issues are written "issue #N …".
Proposed-edit: "(issue #79 AC-2.1)".

### D3 — `TOPIC_REF_PATH` would no longer name a ref
Severity: D
Location: design.md § D5, the `empty-body` row
Defect: The constant would hold a branch-protection path, and `OP_DELETE_REF` would no longer be the ID that is sent.
Proposed-edit: "`TOPIC_REF_PATH` becomes `TOPIC_PROTECTION_PATH`, `{REPOSITORY_PATH}/branches/feature/topic/protection`,
and `OP_DELETE_REF` gives way to the new ID's constant".

NOT-CLEAN (0 A, 1 B)
