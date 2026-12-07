# Requirements — issue #79: `call` refuses destructive and whole-set label records on both forges

Tier: M. Kind: FEATURE. Scope: `prompt.md` and DL-001 — the issue's AC-1 to AC-5 and UB-1 to UB-3, the operator's Q1
answer (refuse outright; the forge suites' test marker lets an `sff-test-*` target through) and the Q2 and Q3
decisions; not the convenience-layer redesign, the GitLab token revoke and rotate records, or any subcommand's
behaviour.

## User Prompts

1. Operator, 2026-11-30, on decision 10 of `docs/reports/forge-convenience-layer-2026-11-29.md` ("Should `call`
   refuse destructive operations?"): "File the three". Issue #79 was filed from that answer; the backlog run that
   claimed it derived this spec from the issue's body, with no interview (`qa_log.md`).
2. Operator, 2026-12-07, answering Q1 (issue comment 7478618234): "Refuse outright (Recommended)"

## Overview

Both forges' `call` (`src/payload/scripts/github_api/commands/call.py`, `src/payload/scripts/gitlab_api/commands/call.py`)
refuse only the IDs of their `GATED_OPERATIONS`; every other declared record is sent. Neither map holds the records
that delete or move the repository or project, change who can see it (on GitHub also archive it), delete its branches,
tags, releases or webhooks (on GitHub also its issue comments and workflow runs), write its secrets (GitHub), move an
issue to another project (GitLab), or replace an issue's whole label set. A bare `call repos/delete` names this
repository, because `path_values` defaults `owner` and `repo` to the origin. This change makes `call` refuse that class
before any request, with one exception for the forge suites' throwaway repositories and projects.

## Glossary

- **`call`** — `python scripts/github_wrapper.py call <operation-id>` (#28) and
  `python scripts/gitlab_wrapper.py call <operation-id>` (#41).
- **Root** — `/repos/{owner}/{repo}` (GitHub) or `/projects/:id` (GitLab). A record is **under the root** when its path
  is the root or starts with the root and `/`.
- **Gated member** — a body member whose presence puts a call of an otherwise callable record into the class (AC-1.2).
- **Class** — the records of AC-1.1, the gated members of AC-1.2 and the records AC-1.3 adds.
- **Test marker** — the interpreter option `-X sff_test_marker` (#10 design D2), which the forge suites' wrapper runner
  passes.
- **Ephemeral target** — on GitHub, the call's `repo` path value (the origin's when the call gives none) when it starts
  with `sff-test-`; on GitLab, the `id` path value of a record under the root (the configured project when the call
  gives none) when it is a `<namespace>/sff-test-*` path, as `gitlab_wrapper.py` `_is_ephemeral_project` judges one.
- **Refused** — no request is sent, the wrapper exits 2 (`EXIT_REFUSED`), and one ERROR log record says why
  (Requirement 2).

## Requirements

### Requirement 1 — `call` refuses the class (issue AC-1, AC-2)

As the operator, I want `call` to refuse every record that can destroy, move or expose the repository it names, so
that no agent deletes or opens a repository or project by naming a record.

- AC-1.1 WHEN `call` is given one of these records of its forge, THE wrapper SHALL refuse the call (except AC-1.4):
  - GitHub: `repos/delete`, `repos/transfer`, `repos/delete-webhook`, `repos/delete-release`, `git/delete-ref`,
    `issues/delete-comment`, `issues/set-labels`, `issues/remove-all-labels`, `actions/create-or-update-repo-secret`,
    `actions/delete-workflow-run`;
  - GitLab: `create#delete-repository-branch`, `create#delete-all-merged-branches`, `plan#move-an-issue`,
    `tenant-scale#delete-a-project`, `tenant-scale#transfer-a-project-to-a-new-namespace`,
    `tenant-scale#transfer-a-project-to-a-group`.
- AC-1.2 WHEN `call` is given one of these records with one or more of its gated members, THE wrapper SHALL refuse the
  call (except AC-1.4):
  - GitHub, a member given with `-f` or `-F`: `repos/update` with `visibility`, `private` or `archived`;
    `issues/update` with `labels`;
  - GitLab, a member given with `--query`, `-f`, `-F` or `--file`: `plan#update-an-issue` with `labels`;
    `tenant-scale#update-a-project` with `visibility`.
- AC-1.3 WHEN `call` is given a record that design.md gates for AC-4.2 beyond AC-1.1 and AC-1.2, THE wrapper SHALL
  refuse the call as AC-1.1 does, or, for a gated member, as AC-1.2 does.
- AC-1.4 WHILE the test marker is set, WHEN a call of the class has an ephemeral target, THE wrapper SHALL send it as
  it sends a call outside the class. A GitLab class record that is not under the root, and a GitLab `id` that is a
  number, have no ephemeral target: their calls SHALL be refused.

### Requirement 2 — The refusal names the ID, why, and what sends it (issue AC-3)

As an agent whose call is refused, I want the message to say what the record does and where to go instead, so that I
use the subcommand meant for it or stop.

- AC-2.1 WHEN `call` refuses a call because it is of the class (the step design.md D2 adds), THE ERROR log record
  SHALL name the operation ID rendered with `json.dumps`; for a gated member, the gated members the call gave; the
  record's reason, stating what the record does to the repository, project or issue (design.md D1 lists each); and
  either the subcommand that sends the record, saying that it sends it — `delete-remote-branch` for `git/delete-ref`,
  `update-issue` for `issues/update` with `labels`, GitLab `delete-branch` for `create#delete-repository-branch` — or
  that no subcommand sends it.
- AC-2.2 THE refusal message SHALL NOT depend on the values the call gives: two calls of one record that give the same
  names with different path, query or body values SHALL log the same message.

### Requirement 3 — Tests show every class record refused (issue AC-4)

As the maintainer, I want each record of the class proven refused with nothing sent, so that the gate rests on test
evidence.

- AC-3.1 For every record of AC-1.1 and AC-1.3 and every gated member of AC-1.2 and AC-1.3, a test SHALL run `call`
  through the entry script's `main` against its forge's fake host (`src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/gitlab_wrapper_fixtures.py`) with a value for every path parameter, and SHALL assert exit 2, no
  request received and AC-2.1's log record.
- AC-3.2 A test on each forge SHALL show AC-1.4: under the marker, a class call with an ephemeral target is sent; a
  class call whose target is not ephemeral is refused, on GitLab a numeric `id` and a record not under the root
  included; and without the marker, a class call with an ephemeral target is refused.

### Requirement 4 — A pattern test keeps the class complete (issue AC-5)

As the maintainer, I want a test that fails when a record that matches a destructive pattern is neither refused nor
deliberately allowed, so that a regenerated registry cannot reopen the gap unseen.

- AC-4.1 The destructive pattern SHALL match, among the REST records of each forge's `registry.discover_families()`:
  - (a) a `DELETE` under the root whose path has no static segment after the root, or whose last static segment after
    the root is `releases`, `refs`, `branches`, `merged_branches`, `tags` or `hooks` and is followed by at most one
    path parameter;
  - (b) a record under the root, other than `GET`, whose operation ID holds `transfer`;
  - (c) a record under the root, other than `GET`, with the body member `visibility` (GitHub also `private` and
    `archived`): one match per such member;
  - (d) a `PUT`, `POST` or `PATCH` under the root whose path holds the static segment `secrets`.
- AC-4.2 A test SHALL fail WHEN a match is neither refused by `call` (its ID in `GATED_OPERATIONS`, or in the class as
  a whole record or with that member) nor an entry of the test's allow set, each entry naming the match and a one-line
  reason; and WHEN an entry of the allow set is no match.

### Requirement 5 — Docs (issue work item)

As an agent calling the wrapper, I want the usage docs to name the refusal, so that I learn it before I am refused.

- AC-5.1 The module docstrings of both `call.py` SHALL state the class refusal at its place in the refusal order, with
  the marker exception; the usage text of `src/payload/scripts/github_wrapper.py` and
  `src/payload/scripts/gitlab_wrapper.py`, where it lists what `call` refuses, SHALL name the class.
- AC-5.2 `docs/forLLMConsumption.md`'s two `call` bullets SHALL each name the class of its own forge's `call`, and
  `test/test_instruction_corpus_budget.py` `test_llm_map_within_cap` SHALL CONTINUE TO pass.

## Unchanged behaviour

- UB-1 Every subcommand that sends a class record SHALL CONTINUE TO send it as on the base: `delete-remote-branch`
  (`git/delete-ref`), `update-issue` (`issues/update`, `--labels` included) and GitLab `delete-branch`
  (`create#delete-repository-branch`); they send through `registry.call`, not through `call` (issue UB-1).
- UB-2 A `GET` record, a record outside the class, and a record of AC-1.2 called without its gated members —
  `call repos/update -f description=…`, `call issues/update -f title=…`, the framework assets' checklist route
  `call plan#update-an-issue -f description=…` — SHALL CONTINUE TO be sent as on the base (issue UB-2).
- UB-3 The forge suites' teardown and sweep (`delete_ephemeral` and `delete_leftover` of `test/forge/ephemeral.py` and
  of `test/forge_gitlab/ephemeral.py`) SHALL CONTINUE TO delete the `sff-test-*` repository or project they target,
  through `call` under the test marker, with both files unchanged (issue UB-3).
- UB-4 `GATED_OPERATIONS`, `call`'s other refusals, their order and their messages, and the entry scripts' guard
  (`_refuse_unless_ephemeral`) SHALL CONTINUE TO be as the base has them. The existing tests SHALL CONTINUE TO pass,
  with no assertion edited but those design.md D5 names, each of which sends a call of the class.
- UB-5 Both entry scripts and their packages SHALL CONTINUE TO import only the Python 3.9 standard library.

E2E: the wrapper is a command-line program and nothing is deployed. The CI jobs `forge` and `forge-gitlab`
(`.github/workflows/ci.yml`: `python scripts/run_tests.py --workers 1 test/forge` and `… test/forge_gitlab`) run on
every pull request against real `sff-test-*` repositories and projects. Their teardown sends the class delete through
the marker exception whenever the run created its repository or project, and fails the job on any non-zero exit. Their
sweep sends it for each leftover older than `test/forge/ephemeral.py` `LEFTOVER_AGE` (on GitLab, one not yet scheduled
for deletion), counts one already deleted or marked for deletion as handled (exit 1 with each `ephemeral.py`'s
`NOT_FOUND_ANSWER`, or on GitLab with `BAD_REQUEST_ANSWER` and `ALREADY_MARKED`), and fails the job on any other
failure. A refusal (exit 2) fails the job on either path. Their success on the change's pull request is the end-to-end
evidence.

## Residuals

Left callable, outside the Where list and AC-4.1's pattern (for the findings ledger, `issue-filing-discipline.md`):
- GitLab archive: `tenant-scale#archive-a-project`, `tenant-scale#unarchive-a-project` (GitHub gates `archived`).
- GitLab exposure: `pages_access_level=public` on both `PUT /projects/:id` records opens the Pages site to everyone;
  `verify#create-a-variable`, `verify#update-a-variable` write a masked CI/CD variable (no `secrets` segment).
- Access grants: GitHub `repos/add-collaborator`, `repos/create-deploy-key`; GitLab `runtime#add-a-member-to-a-project`,
  `tenant-scale#add-a-member-to-a-group-or-project`, `tenant-scale#share-a-project-with-a-group`,
  `verify#add-a-deploy-key-for-a-project`, `software-supply-chain-security#create-a-project-access-token`.
- Deletes: GitHub `issues/delete-label`, `pulls/delete-review-comment`, `repos/delete-commit-comment`; GitLab
  `plan#delete-an-issue-note`, `create#delete-an-issue-thread-note`, `plan#delete-an-issue`, `verify#delete-a-pipeline`.
- Marker: GitHub's transport follows a `307` from a renamed or transferred repository's old name (`RESENT_METHODS`).
