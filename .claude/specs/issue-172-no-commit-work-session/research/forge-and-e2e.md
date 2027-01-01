# Research: forge addressing, the target's CI, and an end-to-end check (issue #172)

Source: a spec-researcher burst on the worktree at 859c318 (product files, `docs/api-reference/`, docs.github.com and
docs.gitlab.com pages it fetched). UNVERIFIED marks what it could not confirm.

## 1. Opening the PR

- **GitHub `create-pr`** (`src/payload/scripts/github_api/commands/pulls.py` `_register_lifecycle`, `cmd_create_pr`):
  - **Arguments:** `--head` (required), `--base` (default `BASE_DEFAULT = "main"`), `--title`/`--title-file`,
    `--body`/`--body-file`.
  - **What it sends:** `title` (`args.title or args.head`), `head`, `base` and, when not empty, `body`, to
    `pulls/create` on the origin's `owner`/`repo`.
  - **`--head`** goes out as given, so `owner:branch` reaches GitHub unchanged (the default title is then
    `owner:branch` too).
  - **`head_repo` is never sent**, though `github_api/families/pulls.py` `body_params` accepts it.
- **`docs/api-reference/github/rest/pulls.md` "Create a pull request"**: `head` (required), `head_repo` (repo.nwo),
  `base` (required). docs.github.com describes them as follows:
  - `head`: "For cross-repository pull requests in the same network, namespace `head` with a user like this:
    `username:branch`."
  - `head_repo`: "required for cross-repository pull requests if both repositories are owned by the same
    organization."
- **`list-prs`** (`commands/list_prs.py` `head_filter`) always sends `head=<origin owner>:<branch>`, so it cannot list
  a PR whose head is in another owner's fork.
- **GitLab `mr create`** (`src/payload/scripts/gitlab_api/commands/mr.py` `create_mr`):
  - **Arguments:** `--source`, `--target`, `--title`/`--title-file`.
  - **What it sends:** `source_branch`, `target_branch`, `title`, `remove_source_branch: True`. No description option
    and no `target_project_id`.
  - The API reference (`docs/api-reference/gitlab/rest/ai-coding.md` "Create a merge request") lists
    `target_project_id` and no `source_project_id` among the body parameters.
  - UNVERIFIED: that `id` names the fork (the source project) for a fork merge request.

## 2. How the repository is resolved

- **GitHub:** `github_wrapper.py` `_detect_repo` parses `[remote "origin"] url` from `.git/config` in the working
  directory (`GITHUB_REPOSITORY_PATTERN`). No subcommand has `--repo`.
  - `call` (`commands/call.py` `path_values`) defaults owner and repo to the origin unless `--path owner=... --path
    repo=...` is given.
  - `pulls/create` is in neither `GATED_OPERATIONS` nor `DESTRUCTIVE_OPERATIONS` (UNVERIFIED live).
  - Nothing reads an `upstream` remote.
- **GitLab:** the project is the setting `gitlab.project_id` (`scripts/framework_settings.py`); no remote URL is
  parsed.
- **Open point:** in a linked worktree `.git` is a file, so `_detect_repo` raises "Not a git repository (no
  .git/config found)." there; sessions run the wrapper from the main checkout (UNVERIFIED as the reason).

## 3. Reading "the target's own CI is green on the PR head"

- **Wrapper verbs (GitHub):**
  - `ci runs --sha <full sha> [--event pull_request]` (`commands/ci_group.py` `cmd_ci_runs`) reads
    `actions/list-workflow-runs-for-repo` on the origin's repository, filtering on `head_sha`.
  - `wait-run <id>` (`commands/ci.py` `cmd_wait_run`): exit 0 success, 10 another conclusion, 11 timeout.
  - `get-pr-checks <n>` (`pulls.py` `cmd_get_pr_checks`) reads `checks/list-for-ref` and the combined status.
  - `docs/forge-suite.md` ("The token"): fine-grained tokens get no access to the Checks API, so the Actions path is
    the one the forge token covers.
- **Fork heads, from docs.github.com:**
  - Events go to the target (events-that-trigger-workflows#pull_request): "For pull requests from a forked repository
    to the base repository, GitHub sends the `pull_request`... events to the base repository."
  - Secrets are not passed to such runs, and `GITHUB_TOKEN` is read-only.
  - On a public repository, first-time contributors' workflows may need a maintainer's approval.
  - On a private repository, fork workflows depend on the setting "Run workflows from fork pull requests".
  - `actions/approve-workflow-run` exists.
  - UNVERIFIED: the status of a run awaiting approval (`action_required` is in the status enum and in
    `_ci_contract.py` `STATUS_VOCABULARY`).
  - UNVERIFIED: whether a `pull_request` run's `head_sha` is the PR head (`GITHUB_SHA` is the merge commit).
- **Shipped CI:** the toolchain `ci.yml` triggers on `push` to main, `pull_request` and `workflow_dispatch`.
- **GitLab:** `mr checks <iid>` lists the merge request's pipelines on the configured project. docs.gitlab.com (Use
  with forked projects): a fork MR's pipeline "Is created and runs in the fork (source) project", and parent-project
  members can trigger one in the parent.

## 4. `test/forge/` and a reusable end-to-end check

- **Fixture:** `test/forge/conftest.py` `ephemeral_repository` (session scope, refuses xdist) wraps
  `test/forge/ephemeral.py` `provision`.
- **`provision` steps:**
  - reads the token (`find_test_credential`, `read_test_token`, `credentials/github-sff-testing-pat.txt`);
  - `prepare_clone` writes the clone's PAT and excludes `credentials/` in the clone's `.git/info/exclude`;
  - `sweep_leftovers`;
  - `create_ephemeral` (`call repos/create-in-org --path org=bestehorn-sff-test -f name=sff-test-<run id> -F
    private=true -F auto_init=true`);
  - `fetch_seed`;
  - in `finally`: `delete_ephemeral` and `remove_tree`.
- **Runners and helpers:**
  - `SubprocessWrapperRunner` starts `src/payload/scripts/github_wrapper.py` with `-X sff_test_marker`, and
    `_refuse_unless_ephemeral` then refuses any origin that is not `sff-test-*`.
  - Helpers: `push_branch`, `create_pull_request` (`create-pr` with read-back through `list-prs --head`),
    `create_issue`.
  - `test/forge/pytest.ini` collects `forge_*.py`.
- **CI:** the `forge` job writes the credential from `secrets.SFF_TEST_TOKEN` and runs `python scripts/run_tests.py
  --workers 1 test/forge`; `forge-gitlab` is the GitLab counterpart, and `e2e` runs `run_checks.py --group e2e`.
- **Closest assertions:**
  - `forge_claim_race.py` `test_the_holder_reclaims_and_others_are_refused` takes a `_claim_state` snapshot (claim
    label, labels and assignees from `_marks`) and the comment ids from `_comments`, before and after.
  - `forge_framework_update_ask.py` `_the_open_update_pull`: `list-prs --head <branch>` returns exactly one PR with
    `state` open.
  - `forge_subcommands.py` `test_a_pull_request_round_trip`.
- **E2E harness:**
  - `test/e2e/conftest.py` `installed_clone` (`test/fleet_support/installed_clone.py`) and `fake_client`.
  - `test/e2e/fake_claude.py` `_tool` fires only the PreToolUse hooks ("The input is never executed"): it proves a
    gate refusal, not a push.
- **Reusable for "issue unchanged, one PR open":**
  - `provision`/`installed_clone`, `create_issue`, `push_branch`;
  - the `_marks`/`_comments`/`_claim_state` snapshot plus `state`;
  - `list-prs --head` returning exactly one open PR.
  - No existing test uses a fork; `repos/create-fork` exists (UNVERIFIED that the test organization allows a
    same-organization fork, which would need `head_repo`).

## 5. Guards and tracker-write locations

- **No no-commit awareness** in `src/payload/scripts/github_api/` or `gitlab_api/commands/`. `install_mode` is used
  only by `install_mode.py`, `run_checks.py`, `run_tests.py`, `setup_hooks.py`, `framework_installer/`.
- **Mode record:** `framework-install-mode.json` in the git common directory (`install_mode.py` `read_mode`).
- **Wrapper-level refusal point:** `github_wrapper.py` `main` calls `_refuse_unless_ephemeral` before any handler
  (GitLab: `gitlab_wrapper.py` `_refuse_unless_ephemeral`).
- **Hook-level parser:** `src/hooks/gate_filing.py` `CREATE_RE` matches `create-issue` and `issue create` only.
- **GitHub issue-write verbs:**
  - `commands/claim.py`: `start-issue`, `release-issue`, `label-add`, `label-remove`, `assign`;
  - `commands/issues.py`: `comment-issue`, `create-issue`, `update-issue`, `reopen-issue`, `checklist`;
  - `commands/label.py`: `label create`;
  - `call` with a write record (`issues/create` is gated).
- **GitLab issue-write verbs:** `gitlab_api/commands/issue.py` `create`, `comment`, `start`, `release`,
  `label-add`, `label-remove`, `assign`, `close`, `reopen`; `label.py` `create`; `call`.
- **Delivery verbs:** `enqueue-pr` and the other delivery verbs run `scripts/merge_steward.py` via
  `steward_delegate`.

## Facts the design hinges on

1. `create-pr` opens the PR on `origin` and never sends `head_repo`; `list-prs` cannot see a fork head. Only `call
   pulls/create --path owner=... --path repo=...` addresses another repository today.
2. GitLab `mr create` addresses only `gitlab.project_id` and has no `target_project_id`.
3. A fork head gets the target's CI only per the target's fork-approval setting (GitHub) or a parent-project member
   (GitLab); no wrapper verb or test covers that today.
