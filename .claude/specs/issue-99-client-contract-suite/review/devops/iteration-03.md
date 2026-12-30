# DevOps / IaC review — iteration 03 (delta 60401ab..6b61a24, design.md, requirements.md)

## Iteration-02 findings

- B1 — RESOLVED (design.md § Operability, "Expected red causes", first bullet). The bullet no longer sends the reader
  through `call repos/list-webhooks`. It takes the hook id from the hook's page under Settings, Webhooks, as
  `docs/aws-runner.md` "Verify" does, and names the webhook list only as something never to read.
  `repos/list-webhook-deliveries` is a declared operation (`src/payload/scripts/github_api/families/repos.py`,
  `GET /repos/{owner}/{repo}/hooks/{hook_id}/deliveries`). `call --path hook_id=<id>` is its documented form, and
  `owner` and `repo` default to the origin (`commands/call.py` `path_values`). The call prints nothing secret. Its
  200 body is an array of `hook-delivery-item` (`docs/api-reference/github/rest/repos.md` "List deliveries for a
  repository webhook"). Each item holds only `id`, `guid`, `delivered_at`, `redelivery`, `duration`, `status`,
  `status_code`, `event`, `action`, `installation_id`, `repository_id` and `throttled_at`, with no URL, config, secret,
  headers or payload (docs.github.com/en/rest/repos/webhooks#list-deliveries-for-a-repository-webhook). The request
  URL that `transport.py` `render_url` may print carries only the hook id.

## Delta checked, no finding

The requirements residual now says the job is cancelled. That matches docs.github.com/en/actions/reference/limits: "A
job can be in the queue for 24 hours before it is automatically cancelled". The new Deviations bullet is accurate:
`pyproject.toml` `[project.optional-dependencies] dev` lists `pytest` and `pytest-xdist`, both unpinned, so a by-name
install resolves what `-e ".[dev]"` would for those two. "`cdk.accounts`, `cdk.settings` and `cdk.errors` import only
the standard library and each other" is exact. `accounts.py` imports `cdk.errors` and `cdk.settings`. `settings.py`
imports `cdk.accounts` only under `TYPE_CHECKING`. `errors.py` imports only `collections.abc` and `typing`. The
`session_problem(*, run)` restatement keeps the probe's exit-1 path for a stream with no `result` event. The probe
still precedes the only install. The AC-8.1 to AC-8.5, AC-8.7 and AC-8.8 rows now name the workflow checks that the
layout module already ran. None of the job's steps, its `timeout-minutes`, its concurrency group or its
`runs-on` label changed.

### C1 — A cancelled weekly run notifies the owner only under the default notification setting
Severity: C
Location: requirements.md § Residuals, first bullet
Defect: the bullet names "the owner's notification" as a signal. GitHub notifies on canceled runs, but the user can
choose "to receive a notification only when a workflow run has failed"
(docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs). Under that setting a
cancelled weekly run sends nothing, and the cancelled run is the only signal.
Proposed-edit: replace "the cancelled run and the owner's notification the only signals" with "the cancelled run and,
unless the owner receives only failed-run notifications, the owner's notification the only signals".

Verdict: CLEAN
