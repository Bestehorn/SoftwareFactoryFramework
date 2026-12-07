# Design — issue #79: `call` refuses destructive and whole-set label records on both forges

Tier: M. Implements `requirements.md`. Builds on #28 (`.claude/specs/issue-28-generic-operation-command/`, the GitHub
`call`, its D8 "exceptions row"), #41 (`.claude/specs/issue-41-gitlab-generic-operation-command/`, the GitLab `call`),
#30 D5 (GraphQL gating) and #10 D2 (the test marker). #28's "Security Considerations" › "Destructive operations" left
these records to the caller; this change takes them back.

## User Prompts

1. Operator, 2026-11-30, on decision 10 of `docs/reports/forge-convenience-layer-2026-11-29.md` ("Should `call`
   refuse destructive operations?"): "File the three". Issue #79 was filed from that answer; the backlog run that
   claimed it derived this spec from the issue's body, with no interview (`qa_log.md`).
2. Operator, 2026-12-07, answering Q1 (issue comment 7478618234): "Refuse outright (Recommended)"

## Overview

Each forge's `call` gains one table, `DESTRUCTIVE_OPERATIONS`, and one refusal step, `refuse_destructive`, placed after
the call's path values are known and before the parameter check. A record of the table is refused outright or, when its
entry names members, only when the call gives one of them. Under the test marker, a call whose target is an
`sff-test-*` repository or project is let through. The marker and the target predicates move from the entry scripts
into each package's `commands/_common.py`, which the entry scripts import, so `call` and the entry guard read one
definition. One new test module per forge holds the issue's records as literals, the destructive pattern of AC-4.1 and
its allow set.

Patterns followed: `GATED_OPERATIONS` (an ID mapped to the subcommand that sends it, `None` when none does; #28 D8,
#41 D8); a refusal is a `ValueError` that `cmd_call` and `call_operation` log at ERROR and turn into `EXIT_REFUSED`;
the gate tests write the gated IDs as literals, never read from the map they test
(`src/payload/test/test_github_api_git.py` `BRANCH_WRITING_IDS`); an in-process test sets the marker in
`sys._xoptions` (`src/payload/test/test_github_wrapper_marker.py` `set_marker`). Deviations: none.

## Design

### D1 — `DESTRUCTIVE_OPERATIONS` (AC-1.1 to AC-1.3, AC-2.1)

In each `call.py`:

```python
@dataclass(frozen=True)
class Destructive:
    """A record of the class: what it does (issue #79 AC-2.1's reason), the subcommand that sends it (None: none
    does), and the members that put a call of it into the class (empty: every call)."""

    reason: str
    subcommand: Optional[str] = None
    members: FrozenSet[str] = frozenset()


DESTRUCTIVE_OPERATIONS: Mapping[str, Destructive] = MappingProxyType({...})
```

The table is disjoint from `GATED_OPERATIONS`, which keeps its meaning: refused before the look-up, marker or not. The
IDs follow each forge's precedent: GitHub writes them as literals, as its `GATED_OPERATIONS` does; GitLab reads the
subcommand module's constant where a subcommand sends the record (`branch.OP_DELETE_BRANCH`, `issue.OP_UPDATE_ISSUE`,
as `GATED_OPERATIONS` reads `mr.OP_MERGE_MR`), and otherwise an `OP_` constant of the record's family module that the
record's `operation_id` reads too (as `create.OP_CREATE_REPOSITORY_BRANCH`), named `OP_` and the ID's part after `#` in
upper snake case (`create.OP_DELETE_A_TAG`, `gitlab_dedicated.OP_DELETE_PROJECT_WEBHOOK`). Each reason is a `REASON_*`
constant and each member a `MEMBER_*` constant; GitHub's `labels` is `_common.FIELD_LABELS`, GitLab's
`issue.FIELD_LABELS`.

GitHub, `src/payload/scripts/github_api/commands/call.py` (D4 marks the entries the pattern adds):

| ID | reason | subcommand | members |
|---|---|---|---|
| `repos/delete` | it deletes the repository | — | — |
| `repos/transfer` | it moves the repository to another owner | — | — |
| `repos/update` | it changes who can see or change the repository | — | `visibility`, `private`, `archived` |
| `repos/delete-webhook` | it deletes a webhook | — | — |
| `repos/delete-release` | it deletes a release | — | — |
| `git/delete-ref` | it deletes a branch or a tag | `delete-remote-branch` | — |
| `issues/delete-comment` | it deletes a comment | — | — |
| `issues/update` | it replaces the issue's whole label set | `update-issue` | `labels` |
| `issues/set-labels` | it replaces the issue's whole label set | — | — |
| `issues/remove-all-labels` | it removes every label of the issue | — | — |
| `actions/create-or-update-repo-secret` | it writes a secret | — | — |
| `actions/create-or-update-environment-secret` (D4) | it writes a secret | — | — |
| `agents/create-or-update-repo-secret` (D4) | it writes a secret | — | — |
| `codespaces/create-or-update-repo-secret` (D4) | it writes a secret | — | — |
| `dependabot/create-or-update-repo-secret` (D4) | it writes a secret | — | — |
| `actions/delete-workflow-run` | it deletes a workflow run and its logs | — | — |

GitLab, `src/payload/scripts/gitlab_api/commands/call.py`:

| ID | reason | subcommand | members |
|---|---|---|---|
| `create#delete-repository-branch` | it deletes a branch | `delete-branch` | — |
| `create#delete-all-merged-branches` | it deletes every merged branch | — | — |
| `create#delete-a-tag` (D4) | it deletes a tag | — | — |
| `verify#delete-a-release` (D4) | it deletes a release | — | — |
| `gitlab-dedicated#delete-project-webhook` (D4) | it deletes a webhook | — | — |
| `plan#move-an-issue` | it moves the issue to another project | — | — |
| `plan#update-an-issue` | it replaces the issue's whole label set | — | `labels` |
| `tenant-scale#delete-a-project` | it deletes the project | — | — |
| `tenant-scale#transfer-a-project-to-a-new-namespace` | it moves the project to another namespace | — | — |
| `tenant-scale#transfer-a-project-to-a-group` | it moves the project to another group | — | — |
| `tenant-scale#update-a-project` | it changes who can see the project | — | `visibility` |
| `tenant-scale#upload-a-project-avatar` (D4) | it changes who can see the project | — | `visibility` |

`plan#update-an-issue` with `labels` names no subcommand: `commands/issue.py` sends `FIELD_LABELS` only in
`issue list` and `issue create`; its update verbs send `add_labels`, `remove_labels`, `assignee_ids` and
`state_event`, never `labels`.

### D2 — Where the refusal sits, and its message (AC-1, AC-2)

GitHub `cmd_call`, a REST record: `refuse_both_bodies`, `refuse_gated`, `registry.lookup`, `refuse_raw_body`,
`path_values`, then `refuse_destructive(operation_id=, path_params=, body_names=)`, then `check_call`. The GraphQL
branch (`_call_graphql`) is unchanged: no GraphQL record is in the class (D4).

GitLab `prepare_call`: `refuse_both_bodies`, `refuse_gated`, `registry.lookup`, `refuse_raw_body`, `registry.route`,
`call_values`, then `refuse_destructive(operation=, values=, args=)`, then `check_parameters` and the shape check. The
entry is keyed by ID, so every endpoint `--endpoint` can name for it is refused alike.

The step comes after the path values because the marker exception (D3) judges the resolved target: the origin's `repo`
or the configured project's `id` when the call gives none. It comes before the parameter check, so a class call is
refused as the class whatever else it gets wrong. Every earlier step keeps its place and message (UB-4). A raw body
cannot hide a member: no record with members has a `content_type`, so `refuse_raw_body` refuses `--input` for them
first.

`refuse_destructive` returns when the ID is not in the table; when the entry names members and the call gives none of
them (GitHub: the names `-f` and `-F` give; GitLab: the names `--query`, `-f`, `-F` and `--file` give, each read by
`registry.attribute_name`); or when `marker_exception` holds (D3). Otherwise it raises `ValueError`:

```text
call refuses the GitHub operation "repos/delete": it deletes the repository; no subcommand sends it
call refuses the GitHub operation "issues/update" with the body member ["labels"]: it replaces the issue's whole
  label set; use the update-issue subcommand, which sends it
call refuses the GitLab operation "tenant-scale#delete-a-project": it deletes the project; no subcommand sends it
call refuses the GitLab operation "plan#update-an-issue" with the attribute ["labels"]: it replaces the issue's whole
  label set; no subcommand sends it
```

The ID and the sorted list of gated members given are rendered with `json.dumps`; no other text of the call appears,
so the message does not depend on any value (AC-2.2) — a secret write's `encrypted_value` included. The existing
`except ValueError` of `cmd_call` and `call_operation` logs the message at ERROR and returns `EXIT_REFUSED`. The
`GATED_OPERATIONS` refusal and its message (`refuse_gated`, `SENDS_IT`, `NO_SUBCOMMAND_SENDS_IT`) are unchanged.

### D3 — The test marker's exception (AC-1.4)

**One definition.** The marker and the target predicates move into each package, and each entry script imports them,
binding its existing module names to them, so its guard and every reader of those names are unchanged
(`test/forge/ephemeral.py` reads `product_wrapper().TEST_MARKER_OPTION` and `EPHEMERAL_REPOSITORY_PREFIX`;
`test/test_forge_gitlab_support.py` reads `_is_ephemeral_project`; `src/payload/test/test_gitlab_wrapper_marker.py`
compares both entry scripts' constants):

- `github_api/commands/_common.py` gains `TEST_MARKER_OPTION = "sff_test_marker"`,
  `EPHEMERAL_REPOSITORY_PREFIX = "sff-test-"` and `marker_set()`, the body of today's
  `github_wrapper._test_marker_set`. `github_wrapper.py` imports the three; its `_test_marker_set` is the package's
  `marker_set`.
- `gitlab_api/commands/_common.py` gains `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`, `PROJECT_PATH_SEPARATOR`,
  `marker_set()` and `is_ephemeral_project(*, project_id)`, the body of today's `gitlab_wrapper._is_ephemeral_project`.
  `gitlab_wrapper.py` imports `TEST_MARKER_OPTION`, `EPHEMERAL_PROJECT_PREFIX`, `marker_set` and
  `is_ephemeral_project`, and no longer defines or imports `PROJECT_PATH_SEPARATOR`; its `_test_marker_set` and
  `_is_ephemeral_project` are the package's `marker_set` and `is_ephemeral_project`.

The packages import nothing from their entry scripts: a handler is called with `owner` and `repo` (GitHub) or
`project` (GitLab), never with the entry module. `marker_set` reads `sys._xoptions` when `call` runs.

**The target.** `marker_exception` holds when `marker_set()` and:

- GitHub: `path_params` holds `repo`, and its value starts with `EPHEMERAL_REPOSITORY_PREFIX`. `path_values` filled
  `repo` from the origin when the call gave none, and under the marker the entry guard has already refused an origin
  that is not `sff-test-*`. `owner` is not judged (Q1: "GitHub `--path repo`").
- GitLab: `takes_project(path=operation.path)` and `is_ephemeral_project(project_id=values[PATH_PROJECT])`, `values`
  being `call_values`' result, so `id` is the configured project when the call gave none. A record not under the root
  (`tenant-scale#transfer-a-project-to-a-group`, `/groups/:id/projects/:project_id`) has no target, and a numeric `id`
  is no `<namespace>/sff-test-*` path: both are refused.

The calls of UB-3 run through `SubprocessWrapperRunner` with `-X sff_test_marker` in a clone whose origin or
`config/gitlab.json` is the run's own. The teardown's is `call repos/delete --path owner=bestehorn-sff-test --path
repo=sff-test-<run id>` or `call tenant-scale#delete-a-project --path id=bestehorn-sff-test/sff-test-<run id>`; the
sweep's names another run's target, `--path repo=sff-test-<older run id>` or
`--path id=bestehorn-sff-test/sff-test-<older run id>`. The exception judges only the target, so it holds for each.

### D4 — The destructive pattern and its decisions (AC-4)

Each new test module (`src/payload/test/test_github_api_call_destructive.py`,
`src/payload/test/test_gitlab_api_call_destructive.py`) defines `destructive_matches(*, record)`, the set of keys
`(operation_id, None)` for arms (a), (b) and (d) and `(operation_id, member)` for arm (c), over every `RestOperation`
of every module `registry.discover_families()` yields. A path segment is a path parameter when it matches the
registry's pattern (GitHub `registry.PATH_PARAMETER_PATTERN`; GitLab `registry.PLACEHOLDER`, the path read without its
`registry.OPTIONAL_GROUP` groups and its `registry.OPTIONAL_SUFFIX` suffix); any other segment is static. Body members
are GitHub's `body_params` and GitLab's `Location.BODY` `Param` names. A key is covered when its ID is in
`GATED_OPERATIONS`, or in `DESTRUCTIVE_OPERATIONS` with no members, or, for a member key, with that member among its
members. `ALLOWED: Mapping[Tuple[str, Optional[str]], str]` maps each allowed key to its reason.

The matches on the base and the decision for each; "gate" puts the record in D1's table. A record is gated when it
destroys or moves the repository or project, its history, its access, its secrets or an issue's label set, and
allowed otherwise.

GitHub:

| Match | Arm | Decision |
|---|---|---|
| `repos/delete`, `repos/delete-release`, `git/delete-ref`, `repos/delete-webhook` | (a) | AC-1.1 |
| `repos/transfer` | (b) | AC-1.1 |
| `repos/update` × `visibility`, `private`, `archived` | (c) | AC-1.2 |
| `issues/update-label` × `archived` | (c) | allow: it archives one label of the repository, not the repository |
| `actions/create-or-update-repo-secret` | (d) | AC-1.1 |
| `actions/create-or-update-environment-secret`, `agents/create-or-update-repo-secret`, `codespaces/create-or-update-repo-secret`, `dependabot/create-or-update-repo-secret` | (d) | gate: each writes a secret of the repository, as the Where record does |

GitLab:

| Match | Arm | Decision |
|---|---|---|
| `tenant-scale#delete-a-project`, `create#delete-repository-branch`, `create#delete-all-merged-branches` | (a) | AC-1.1 |
| `create#delete-a-tag` | (a) | gate: a tag is a ref, and its deletion removes a named point of the history (GitHub deletes a tag through the gated `git/delete-ref`) |
| `verify#delete-a-release`, `gitlab-dedicated#delete-project-webhook` | (a) | gate: GitHub's `repos/delete-release` and `repos/delete-webhook` are Where records |
| `package#delete-a-registry-repository-tag`, `package#delete-registry-repository-tags-in-bulk` | (a) | allow: they delete container-image tags of the registry, not git refs |
| `tenant-scale#transfer-a-project-to-a-new-namespace` | (b) | AC-1.1 |
| `tenant-scale#update-a-project` × `visibility` | (c) | AC-1.2 |
| `tenant-scale#upload-a-project-avatar` × `visibility` | (c) | gate: it is the same `PUT /projects/:id` as `update-a-project` |
| `package#change-the-visibility-of-the-container-registry` × `visibility` | (c) | covered: in `GATED_OPERATIONS` (#15 AC-3) |
| `tenant-scale#create-a-fork-of-a-project` × `visibility` | (c) | allow: it sets the new fork's visibility, which GitLab never makes less restrictive than the source project's (docs.gitlab.com/api/project_forks/) |
| `create#create-a-snippet`, `create#update-a-snippet` × `visibility` | (c) | allow: it sets one snippet's visibility, not the project's |

GitLab has no arm (d) match: no path under the root has the segment `secrets` (`/projects/:id/secrets_manager/…` is
another segment). `tenant-scale#transfer-a-project-to-a-group` is not under the root, so no arm matches it; it is
gated as a Where record (AC-1.1).

Not matched, so not decided — arm (a) judges the resource a path ends at, not a setting of it: branch-protection and
ruleset deletes (`repos/delete-branch-protection`, `repos/delete-repo-ruleset`), deploy keys and collaborators
(`repos/delete-deploy-key`, `repos/remove-collaborator`), GitLab protected branches and tags
(`create#unprotect-repository-branches-1`, `create#unprotect-repository-tags`), a release's assets and links, a
webhook's custom headers and URL variables.

GraphQL: no record of either `graphql_only.py` is in the class. GitHub's declares none of `deleteRef`,
`updateRepository`, `deleteIssueComment`, `clearLabelsFromLabelable` or `updateIssue`, and `call` refuses an ID no
record declares (`registry.graphql_lookup`); `graphql/transferIssue` is in `GATED_OPERATIONS` (#30 D5);
`graphql/deleteProjectV2` deletes a Projects board, not a repository. GitLab's `graphql#workItemUpdate` changes labels
only additively (`labelsWidget`: `addLabelIds`, `removeLabelIds`; `docs/api-reference/gitlab/graphql/input-objects.md`
"WorkItemWidgetLabelsUpdateInput"); `graphql#workItemDelete` and `graphql#branchRuleDelete` delete a work item and a
branch rule, outside the class.

### D5 — Existing tests that send a class call (UB-4)

Each is changed on purpose; its replacement keeps the request shape the test is about.

| Test | Today | After |
|---|---|---|
| `src/payload/test/test_github_api_call.py` `_json_or_empty_cases`, `empty-body` | `call git/delete-ref --path ref=heads/topic`, answered `204` | `call repos/delete-branch-protection --path branch=feature/topic`: a `DELETE` answered `204` on a multi-segment path parameter, outside the class; `TOPIC_REF_PATH` becomes `TOPIC_PROTECTION_PATH`, `{REPOSITORY_PATH}/branches/feature/topic/protection`, and `OP_DELETE_REF` gives way to the new ID's constant |
| same module, `string-and-json-body-members` (AC-1.2 of #28) | `call issues/update -f title=… -F labels=["bug"]` | `-F assignees=["octocat"]`, a JSON array member outside the gated members; `update_body` follows |
| `src/payload/test/test_gitlab_api_call.py` `send_cases` `delete-one-encoded-segment`, and the `PrintCase`s `empty-204` and `empty-204-json-content-type` | `create#delete-repository-branch --path branch=feature/x` | `create#unprotect-repository-branches-1 --path name=feature/x`: `DELETE /projects/:id/protected_branches/:name`, its `:name` one segment written `feature%2Fx`; `BRANCH_URL` follows |
| `test/test_github_wrapper_contract.py` and `test/test_gitlab_wrapper_contract.py` `test_every_record_is_sent_as_its_section_documents` | skip the IDs of `GATED_OPERATIONS` | also skip a `DESTRUCTIVE_OPERATIONS` entry without members; call an entry with members without them, judged against its section less them |
| `src/payload/test/test_github_api_git.py`, the comment above `BRANCH_WRITING_IDS` | "`git/delete-ref` stays callable (UB-4)" | it says `call` refuses `git/delete-ref` (#79); no assertion changes |

No forge test but the teardown and sweep sends a class call: `test/forge/forge_*.py` and `test/forge_gitlab/forge_*.py`
call only `GET` records, `issues/create-label`, `reactions/create-for-issue`, `plan#add-an-emoji-reaction-to-a-resource`
and subcommands; the creations `repos/create-in-org` (`-F private=true`) and `tenant-scale#create-a-project`
(`-f visibility=private`) are not under the root.

### D6 — Docs (AC-5)

- Both `call.py` module docstrings, in the refusal-order paragraph after the path values: a record of
  `DESTRUCTIVE_OPERATIONS`, or one called with a member its entry names, refused with a message naming the ID, the
  members given, why, and the subcommand that sends it or that none does, unless the test marker is set and the call's
  target is an `sff-test-*` repository (GitHub `repo`) or project (GitLab `id`, a `<namespace>/sff-test-*` path).
- `github_wrapper.py` usage, the `call issues/get` block's refused list, and its `Layout` paragraph's marker sentence;
  `gitlab_wrapper.py` usage, the `call plan#retrieve-a-project-issue` block's refused list: the class and the marker
  exception. Both `_common.py` docstrings name the marker and the predicates they now hold.
- `cmd_call`'s and `prepare_call`'s docstrings name `refuse_destructive` at its place; each family module's new `OP_`
  constants sit under a comment naming `DESTRUCTIVE_OPERATIONS`.
- Each GitHub family docstring that says `call` sends every record of the family, or every record but those it names
  (`actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`, `git.py`, `issues.py`), names its records of
  `DESTRUCTIVE_OPERATIONS` as refused.
- `docs/forLLMConsumption.md`: the GitHub bullet says `call` refuses, exit 2 and nothing sent, a record that deletes,
  moves, archives or changes the visibility of the repository, deletes a branch, tag, release, webhook, issue comment or
  workflow run, writes a repository secret, or replaces an issue's label set; the GitLab bullet, a record that deletes,
  moves or changes the visibility of the project, deletes a branch, tag, release or project webhook, moves an issue, or
  replaces its label set (each `commands/call.py` `DESTRUCTIVE_OPERATIONS`). Each then says that under the forge suites'
  test marker an `sff-test-*` target is sent. The GitHub bullet's "Not yet installed here: sessions run the fork, which
  has no `call`" is restated: the installed `scripts/github_wrapper.py` is the product wrapper (`CLAUDE.md` "This
  project": since v2026.11.26).

### Files

- `src/payload/scripts/github_api/commands/call.py`, `src/payload/scripts/gitlab_api/commands/call.py` — `Destructive`,
  `REASON_*`, `MEMBER_*`, `DESTRUCTIVE_OPERATIONS`, `refuse_destructive`, `marker_exception`, the step in `cmd_call`
  and `prepare_call`, the module, `cmd_call` and `prepare_call` docstrings (D1 to D3, D6).
- `src/payload/scripts/github_api/commands/_common.py`, `src/payload/scripts/gitlab_api/commands/_common.py` — the
  marker and the target predicates (D3).
- `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` — the imports of D3 (GitLab's
  `PROJECT_PATH_SEPARATOR` removed), the usage text (D6).
- `src/payload/scripts/gitlab_api/families/create.py`, `plan.py`, `tenant_scale.py`, `verify.py`,
  `gitlab_dedicated.py` — the `OP_` constants D1 reads, each record's `operation_id` reading its constant.
- `src/payload/scripts/github_api/families/actions.py`, `agents.py`, `codespaces.py`, `dependabot.py`, `git.py`,
  `issues.py` — their docstrings (D6).
- New: `src/payload/test/test_github_api_call_destructive.py`, `src/payload/test/test_gitlab_api_call_destructive.py`.
- Changed tests (D5); `test/test_github_api_call_properties.py`, `test/test_gitlab_api_call_properties.py` (AC-2.2);
  the map tests of AC-5.2 in `test/test_github_wrapper_contract.py` and `test/test_gitlab_wrapper_contract.py`.
- `docs/forLLMConsumption.md` (D6).
- Unchanged: `test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py` (UB-3); every subcommand module (UB-1).

### Sources

- docs.gitlab.com/api/project_forks/ "Create a fork of a project", `visibility`: "The resulting visibility is never
  less restrictive than the upstream project's visibility or the target namespace's visibility."
- `docs/api-reference/gitlab/graphql/input-objects.md` "WorkItemWidgetLabelsUpdateInput": `addLabelIds`,
  `removeLabelIds` only.
- `docs/api-reference/gitlab/rest/tenant-scale.md` "Create a fork of a project"; `docs/api-reference/github/rest/issues.md`
  "Update a label" (`archived`).

## Testing Strategy

- **In-process, through `main`, against the fake host** (`src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/gitlab_wrapper_fixtures.py`): the two new modules carry AC-1, AC-2.1, AC-3, AC-4 and AC-5.1; the
  marker is set with `monkeypatch.setitem` on `sys._xoptions`, the GitHub origin and the GitLab `project_id` being
  `bestehorn-sff-test/sff-test-x` for the exception's cases.
- **Map** (`test/`, beside `test/test_gitlab_wrapper_contract.py` `test_the_map_names_the_request_forms`): AC-5.2. The
  payload suite roots at `src/payload/`, which has no `docs/`, and installs into projects, so the map check is not in
  it.
- **Property** (Hypothesis, the existing call-property modules): AC-2.2.
- **Existing suites**: the compatibility golden cases (UB-1), `test_github_api_call.py` and `test_gitlab_api_call.py`
  (UB-2, D5), the marker suites (UB-4), both wrapper contracts (UB-2), the forge-support tests (UB-3),
  `test/test_gitlab_api_properties.py` `test_standard_library_only` and `test/test_github_wrapper_coverage.py`
  `test_the_wrapper_imports_only_the_standard_library` (UB-5), and `test/test_instruction_corpus_budget.py` (AC-5.2).
- **End to end**: the CI jobs `forge` and `forge-gitlab` (`.github/workflows/ci.yml`), whose teardown sends the class
  delete whenever the run created one, and whose sweep sends it for each leftover older than `test/forge/ephemeral.py`
  `LEFTOVER_AGE` (on GitLab, one not yet scheduled for deletion), through the marker exception to real `sff-test-*`
  repositories and projects (UB-3).
- Local runs: `python scripts/run_tests.py <the paths above>`; the full suite and the forge jobs are CI's.

## Correctness Properties

- AC-1.1 — example, parametrized over the issue's Where IDs written as literals: `call <id>` with a value for every path
  parameter exits 2, the fake host received nothing, one ERROR record names the ID.
- AC-1.2 — example, parametrized over each gated member alone and all of a record's together, and over the options
  that give a member — GitHub `-f` and `-F`, GitLab `--query`, `-f`, `-F` and `--file`: refused as AC-1.1, the ERROR
  record being AC-2.1's (`json.dumps(id)`, the members given, D1's reason as a literal), because on the base GitLab
  already refuses some of these calls before any request: `check_parameters` refuses a body member given with
  `--query`, and `registry.encode` refuses a `--file` path or a non-scalar `-F` value for a SCALAR member; the same
  record without them is UB-2's case.
- AC-1.3 — example, parametrized over D4's "gate" rows: refused as AC-1.1 or AC-1.2; and the table's IDs, each with
  its members and subcommand, equal the union of AC-1.1's list, AC-1.2's list and D4's gate rows, the subcommands from
  AC-2.1's list, written as literals, so an entry or member outside the class fails the test (UB-2).
- AC-1.4 — example: under the marker, `call repos/delete` (origin `bestehorn-sff-test/sff-test-x`) and `call
  tenant-scale#delete-a-project` (configured `bestehorn-sff-test/sff-test-x`) send their one `DELETE` and exit 0; so do
  the teardown's and the sweep's argv, `call repos/delete --path owner=bestehorn-sff-test --path repo=sff-test-x` and
  `… --path repo=sff-test-y` (origin `bestehorn-sff-test/sff-test-x`), and `call tenant-scale#delete-a-project --path
  id=bestehorn-sff-test/sff-test-x` and `… --path id=bestehorn-sff-test/sff-test-y` (configured
  `bestehorn-sff-test/sff-test-x`); with `--path repo=SoftwareFactoryFramework`, `--path id=bestehorn-sff-test/other`,
  `--path id=12345` and `tenant-scale#transfer-a-project-to-a-group`, refused with nothing sent; without the marker,
  the ephemeral calls are refused.
- AC-2.1 — example: for each entry of D1, the ERROR record holds `json.dumps(id)`, the record's reason, the gated
  members given for a member entry, and `use the <subcommand> subcommand, which sends it` or `no subcommand sends it`;
  the oracle reads the subcommand from the issue's literal list and the reason from D1's reason column written as
  literals, never from the table.
- AC-2.2 — property: for any texts given as the values (`@given(st.text())`) — the path and body values of
  `actions/create-or-update-repo-secret` (GitHub) and of `plan#update-an-issue` with `labels` (GitLab), and the query
  value of `tenant-scale#delete-a-project --query full_path=<text>` (GitLab) — both calls are refused (exit 2, a
  record holding `json.dumps(id)`) and the logged message equals the message of the same call with fixed values.
- AC-3.1 — AC-1.1 to AC-1.3's tests are AC-3.1's.
- AC-3.2 — AC-1.4's tests are AC-3.2's.
- AC-4.1 — example: `destructive_matches` of synthetic records. Each arm gets one match and two misses (a `DELETE` of a
  sub-resource, a `GET`). Arm (a) gets one match per branch (no static segment after the root; a listed last segment
  followed by one path parameter) and a miss with two path parameters after a listed segment. Over the base's
  registry, the matches include every key of D4's Match column, written as literals.
- AC-4.2 — exhaustive over the base's records: every match is covered or in `ALLOWED`, and every `ALLOWED` key is a
  match; the failure message names each uncovered match and each stale entry. The judgement, run once on a synthetic
  table holding an uncovered whole-record key, a member key whose ID is in the table with other members, and a stale
  `ALLOWED` key, reports all three.
- AC-5.1 — example: each `call.py` docstring names `DESTRUCTIVE_OPERATIONS` and `sff-test-`; each entry script's usage
  text names `repos/delete` (GitHub) or `tenant-scale#delete-a-project` (GitLab) in its refused list.
- AC-5.2 — example, one per forge in `test/test_github_wrapper_contract.py` and `test/test_gitlab_wrapper_contract.py`,
  reading the map as `test_the_map_names_the_request_forms` does: that forge's `call` bullet of
  `docs/forLLMConsumption.md` names `DESTRUCTIVE_OPERATIONS` and D6's wording of its own class: the GitHub bullet
  `workflow run` and `secret`; the GitLab bullet `moves an issue`, and neither `workflow run` nor `secret`;
  `test_llm_map_within_cap` passes.
- UB-1 — example, existing: the golden cases `update-issue/exit-0/title-body-file-labels` and
  `delete-remote-branch/exit-0/branch` and `…/branch-with-slashes` (`src/payload/test/github_wrapper_fixtures.py`, run
  by `test_github_wrapper_compat.py`) and the `delete-branch` case of `test_gitlab_wrapper_compat.py`, unchanged.
- UB-2 — example, existing: `repos/update` with `description`, `issues/update` with `title` (`test_github_api_call.py`),
  `plan#update-an-issue` with `title` and `assignee_ids` (`test_gitlab_api_call.py`) and both contracts' send tests.
- UB-3 — example: `test/test_forge_support.py` and `test/test_forge_gitlab_support.py` (the teardown's and the
  sweep's argv, existing), AC-1.4's teardown and sweep argv run through `main` (the wrapper sends them), and the forge
  CI jobs (the teardown's real delete whenever the run created one; the sweep's for each leftover older than
  `test/forge/ephemeral.py` `LEFTOVER_AGE`, on GitLab one not yet scheduled for deletion).
- UB-4 — example, existing: `test_github_wrapper_marker.py`, `test_gitlab_wrapper_marker.py` and the gate tests of
  each family module pass unedited.
- UB-5 — example, existing: the two standard-library tests named under Testing Strategy.

## Security Considerations

- **Boundary.** `call` runs with the operator's token on the command line of any agent. The class refusal is a guard
  inside `call` against a destructive or misdirected call; the token's scopes stay the authorization boundary.
- **The marker is no credential.** Any process can pass `-X sff_test_marker`. Under it the entry guard requires the
  origin (GitHub) or the configured project (GitLab) to be `sff-test-*`, and a class call passes only when its `repo`
  (GitHub) or `id` (GitLab) names an `sff-test-*` repository or project. The owner and the namespace are not judged,
  so an `sff-test-*` repository or project of any owner or namespace the token reaches can be deleted. A move or
  transfer record is judged by its source alone, so `plan#move-an-issue` can write an issue into any project and a
  transfer can move the throwaway to any owner or namespace. This is the residual of Q1's exception; the token's
  scopes bound it. On GitHub the name judged can be a former one: a renamed or transferred repository's old name
  answers `DELETE` and `PATCH` with a `307` that the transport sends again (`transport.py` `RESENT_METHODS`), so a
  repository that was once named `sff-test-*` can be reached under the marker.
- **Subcommands are outside the gate** (UB-1): `delete-remote-branch` and GitLab `delete-branch` still delete any
  branch named, as on the base.
- **No value is logged** (AC-2.2): the refusal holds the ID, the member names and fixed text only, so a secret write's
  `encrypted_value` never reaches a log record.
- No new dependency (UB-5).

## Operability

Not applicable — nothing is deployed. The change reaches this repository's installed toolchain at the next release and
promotion (`prompts/update.txt`); reverting the change restores the base. A refusal logs one ERROR record, as every
`call` refusal does.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2, AC-1.3 | `call.py` `DESTRUCTIVE_OPERATIONS`, `refuse_destructive` (D1, D2) | `test_{github,gitlab}_api_call_destructive.py` |
| AC-1.4 | `call.py` `marker_exception`, `_common.py` (D3) | same modules |
| AC-2.1 | `refuse_destructive` (D2) | same modules |
| AC-2.2 | `refuse_destructive` (D2) | `test/test_{github,gitlab}_api_call_properties.py` |
| AC-3.1, AC-3.2 | — | the tests of AC-1.1 to AC-1.4 |
| AC-4.1, AC-4.2 | `destructive_matches`, `ALLOWED` (D4) | `test_{github,gitlab}_api_call_destructive.py` |
| AC-5.1 | docstrings, usage text (D6) | same modules |
| AC-5.2 | `docs/forLLMConsumption.md` (D6) | a map test per forge in `test/test_{github,gitlab}_wrapper_contract.py`, read as `test_the_map_names_the_request_forms` reads the map; `test/test_instruction_corpus_budget.py` |
| UB-1 | subcommand modules, unchanged | `test_github_wrapper_compat.py`, `test_gitlab_wrapper_compat.py` |
| UB-2 | `call.py` | `test_{github,gitlab}_api_call.py`; `test/test_{github,gitlab}_wrapper_contract.py` (D5); the table equality of AC-1.3 |
| UB-3 | `test/forge*/ephemeral.py`, unchanged | `test/test_forge{,_gitlab}_support.py`; CI `forge`, `forge-gitlab` |
| UB-4 | `GATED_OPERATIONS`, entry guard | the marker suites and family gate tests; D5's edits |
| UB-5 | both packages | the standard-library tests |

## Residuals

As `requirements.md` `## Residuals`; the design adds none.
