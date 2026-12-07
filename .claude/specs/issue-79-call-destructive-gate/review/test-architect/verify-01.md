# Test architect — VERIFY, iteration 01 (implemented diff `3186d59..9d184dd`)

Reviewed: the tests as written in the diff, the product `call.py` and `_common.py` of both forges, and
`evidence/red/wave-1.txt`, `evidence/green/wave-1.txt`, `evidence/green/wave-1-neighbours.txt`.

## Findings

### B1 — The GitLab "record not under the root" case is refused by the numeric-id rule, so it cannot fail when its own rule is broken
Severity: B
Location: `src/payload/test/test_gitlab_api_call_destructive.py` § `NOT_EPHEMERAL_CALLS`, `record-not-under-the-root`
(requirements.md AC-1.4, AC-3.2)
Defect: The case sends `tenant-scale#transfer-a-project-to-a-group --path id=7 --path
project_id=bestehorn-sff-test/sff-test-x`. `gitlab_api/commands/call.py` `marker_exception` judges only
`values[PATH_PROJECT]` (`id`), never `project_id`, and `is_ephemeral_project(project_id="7")` is already false. So if
`takes_project(path=operation.path)` is deleted from `marker_exception`, every test stays green, and under the marker
`--path id=<namespace>/sff-test-x --path project_id=<any project>` is sent. `path_values` gives no default `id` to a
`/groups/:id/...` path, so that call moves a project that is not a throwaway into that group.
Material-because: AC-1.4 ("A GitLab class record that is not under the root ... their calls SHALL be refused") and
AC-3.2 ("on GitLab a numeric `id` and a record not under the root included") have no test that fails when that clause
is broken; the only case written for it is satisfied by the numeric-id rule alone.
Proposed-edit: in `NOT_EPHEMERAL_CALLS`, replace
`(OP_TRANSFER_TO_A_GROUP, OPTION_PATH, f"id={TEST_GROUP_ID}", OPTION_PATH, f"project_id={EPHEMERAL_PROJECT}")` with
`(OP_TRANSFER_TO_A_GROUP, OPTION_PATH, f"id={EPHEMERAL_PROJECT}", OPTION_PATH, f"project_id={PROJECT_ID}")`. The call's
`id` is then a `<namespace>/sff-test-*` path, and only the not-under-the-root rule refuses it. Delete `TEST_GROUP_ID`
(nothing else reads it). In the comment above `NOT_EPHEMERAL_CALLS`, replace "a record not under the root, whose
`project_id` names the ephemeral project" with "a record not under the root, whose `id` is an `sff-test-*` path".

### C1 — The green captures do not run every module that tasks.md's green-run line names
Severity: C
Location: `evidence/green/wave-1.txt`, `evidence/green/wave-1-neighbours.txt` against tasks.md § Wave 1 "Green run"
Defect: The green-run line globs `src/payload/test/test_github_*.py`, `src/payload/test/test_gitlab_*.py`,
`test/test_github_*.py` and `test/test_gitlab_*.py`. Neither capture runs `test_github_api_pulls.py`,
`test_gitlab_api_package.py` or `test_gitlab_api_agent_foundations.py`, which hold `GATED_OPERATIONS` gate tests
(UB-4). They also leave out `test/test_github_graphql_contract.py` and `test/test_gitlab_graphql_contract.py`, and the
other family modules. Until F.2's CI `tests` leg runs, nothing captured shows those modules green on `9d184dd`.
Proposed-edit: capture tasks.md's green-run line as written, or cite F.2's CI run id as the UB-4 evidence for the
family gate tests that no local capture holds.

## Held against the code (no finding)

- Oracles are literals: the GitHub `CLASS`, `SENDING_SUBCOMMANDS`, `D4_MATCHES` and `ALLOWED`; the GitLab
  `WHERE_RECORDS`, `WHERE_MEMBERS`, `GATE_*`, `REASONS`, `SUBCOMMANDS`, `D4_MATCHES` and `ALLOWED`. The product table is
  read only where design D4 and D5 require it: the AC-4.2 coverage judgement, the table equality, and the contracts'
  skip and withhold.
- The red capture fails 74 tests and passes 254. Every new behaviour test is in the 74, and the 254 include the D5 rows
  and AC-1.4's sent cases, green on the base as tasks.md states. The green capture passes 328, and the neighbours
  capture passes 1443.
- Assertions are edited only within D5: `empty-body` becomes `repos/delete-branch-protection`; `string-and-json-body-members`
  becomes `assignees`; the three GitLab rows become `create#unprotect-repository-branches-1`; the comment above
  `BRANCH_WRITING_IDS` changes; both contracts' send test skips a whole entry and withholds a member entry's members
  from the argv and the section. The GitHub `_plan_call` builds the argv from `section.body_names`. No fixture file, no
  `test/forge*/ephemeral.py` and no subcommand module is in the diff.
- Mutants these tests kill: dropping a `MEMBER_DESTINATIONS` option (GitLab `--query` and `--file` cases need the
  class message); moving GitLab `refuse_destructive` after `check_parameters`; `in` for `startswith` on GitHub `repo`
  (`x-sff-test-y`); a marker check that ignores `repo` (`SoftwareFactoryFramework`); a namespace-substring
  `is_ephemeral_project` (`bestehorn-sff-test/other`); a message carrying any value (properties, fixed against drawn);
  an extra entry, member or subcommand (table equality).

## Coverage

| Criterion | Test(s) as written | Status |
|---|---|---|
| AC-1.1 | both `*_call_destructive.py` `test_a_class_record_is_refused` | COVERED |
| AC-1.2 | GitHub `test_a_gated_member_is_refused` (`-f`, `-F`, alone and together, beside `description`); GitLab `test_a_gated_member_is_refused_by_every_option` (`--query`, `-f`, `-F` scalar and array, `--file`) | COVERED |
| AC-1.3 | gate rows in both whole-record and member tests; both `test_the_table_is_the_class` | COVERED |
| AC-1.4 | GitHub marker tests (4 sent, 2 refused, 4 without the marker); GitLab marker tests, except the not-under-the-root clause (B1) | GAP |
| AC-2.1 | ID, reason, members and ending matched against literals in every refusal case (GitLab `endswith`) | COVERED |
| AC-2.2 | `test_the_class_refusal_logs_no_value`; `test_a_label_set_refusal_names_no_value`, `test_a_project_deletion_refusal_names_no_value` | COVERED |
| AC-3.1 | the AC-1.1 to AC-1.3 tests through `main` against the fake hosts | COVERED |
| AC-3.2 | as AC-1.4; GitLab's not-under-the-root case is not isolated (B1) | GAP |
| AC-4.1 | both `destructive_matches` synthetic tests and base scans against `D4_MATCHES` | COVERED |
| AC-4.2 | both `test_every_match_is_refused_or_allowed` and synthetic three-fault judgements | COVERED |
| AC-5.1 | both docstring and usage-block tests | COVERED |
| AC-5.2 | `test_the_map_names_the_class_call_refuses`, `test_the_map_names_the_destructive_class`; `test_llm_map_within_cap` (neighbours) | COVERED |
| UB-1 | golden `update-issue/exit-0/title-body-file-labels`, `delete-remote-branch/exit-0/branch`, `…/branch-with-slashes`, GitLab `delete-branch`, unedited, green (neighbours) | COVERED |
| UB-2 | table equality; `repos/update --raw-field description=d`, `issues/update` with `title`, `plan#update-an-issue -f title -F assignee_ids`; both contract send tests | COVERED |
| UB-3 | AC-1.4 teardown and sweep argv through `main`; `test_forge_support.py`, `test_forge_gitlab_support.py` (neighbours); F.1 on CI, pending | COVERED |
| UB-4 | marker suites and touched family suites (neighbours); edits within D5; F.2 pending for the rest (C1) | COVERED |
| UB-5 | `test_standard_library_only`, `test_the_wrapper_imports_only_the_standard_library` (neighbours) | COVERED |

Verdict: NOT-READY — NOT-CLEAN (0 A, 1 B); 15 COVERED, 2 GAP (AC-1.4, AC-3.2).
