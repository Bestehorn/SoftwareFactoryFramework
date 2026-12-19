# Design — issue #85: CI run filters and job-log search on both forge wrappers

Tier: M. Kind: FEATURE. Requirements: `requirements.md` (AC-1.1 to AC-7.2, UB-1 to UB-7). Decisions are D1 to D9.

## User Prompts

1. Operator, quoted in issue #85 `## Ask`: "For various operations, agents need to have 'search' capabilities for
   issues, comments and various other pieces of data on the backlog (e.g., also CI runs, CI logs etc.). [...] We need
   to have extensive search functionality offered by the wrappers so that we can properly search for issues, CI runs
   etc. Check if such functionality is available for our new wrapper scripts. If not, file issues using the issue
   intake agent."

## Overview

Both product wrappers gain a `ci` group with two verbs: `ci runs`, which lists runs by server-side filters and prints
each run's head SHA and branch, and `ci grep`, which fetches the selected jobs' logs whole and matches them locally,
bounded, the cut stated. One argument set, one vocabulary and one pair of JSON documents serve both forges; the
forge-neutral half is one text shipped in each package. The callers that pick a run by SHA or read logs to find a
failure name the verbs. No existing verb, record or module changes behaviour.

## Design

### D1 — Verb names

`ci runs` (the run-listing verb) is the name `docs/reports/forge-convenience-layer-2026-11-29.md` §3.9 proposes.
`ci grep` (the log-search verb) names what it does: a local, line-wise regular-expression match with context lines.
`ci logs` stays free for §3.9's reader of failed jobs' whole logs, and `ci search` would read as a forge-side search,
which neither forge offers for logs (`prompt.md` Goal). Both verbs are new; `list-runs`, `get-logs`, `pipeline status`
and `pipeline log` keep their contracts (DL-002).

### D2 — Components

| Path | Status | Holds |
|---|---|---|
| `src/payload/scripts/github_api/commands/_ci_contract.py` | new | the forge-neutral half, below |
| `src/payload/scripts/gitlab_api/commands/_ci_contract.py` | new, byte for byte the same text | the same |
| `src/payload/scripts/github_api/commands/ci_group.py` | new | `register` (the `ci` group), `GitHubCiForge`, `github_log_lines`, the handlers `cmd_ci_runs`, `cmd_ci_grep` |
| `src/payload/scripts/gitlab_api/commands/ci.py` | new | `GROUP = "ci"`, `register`, `GitLabCiForge`, `gitlab_log_lines`, the handlers `ci_runs`, `ci_grep` |
| `src/payload/scripts/github_wrapper.py`, `src/payload/scripts/gitlab_wrapper.py` | docstring | the usage lines of D9 |
| the callers of D9 | text | D9 |

`_ci_contract.py` imports only the standard library and nothing of its own package, so the two copies are one text. It
holds: the option strings, defaults and help texts, and `add_run_filter_arguments`, `add_runs_arguments` and
`add_grep_arguments`; the argparse type functions of D4; the vocabulary tables of D3 and the `Forge` enum that picks a
column; the exit codes `EXIT_OK` 0, `EXIT_HOST_FAILURE` 1, `EXIT_USAGE` 2, `EXIT_UNSUPPORTED` 5, `EXIT_NO_HIT` 10;
the abstract `CiForge` (the Strategy each forge implements); the dataclasses `Job` (id, name, the raw item),
`LogRead` (the body's bytes, or the HTTP status and message of a failed read) and `LogLine` (number, normalised text,
step name or `None`); the shared normalisation of D7 (`split_log`, `strip_ansi`); the matcher `search_lines`; the
drivers `runs_document` and `search_document`, each returning the document of D8 and the exit code. The JSON keys are
`FIELD_*` / `KEY_*` constants (`coding-standards.md` 1).

`CiForge` declares: `forge` (the `Forge` member, which names the vocabulary column and the forge in a message);
`runs(filters, per_page)`, a lazy iterator of run rows already in D8's keys, newest first, a page fetched only when the
previous one is used up; `jobs(run_id, failed_only)`, every job of the run's latest attempt, every page; `read_log(job)`,
which catches its package's API error, and on GitHub also `http.client.HTTPException` and `OSError` raised while the
log is fetched, and returns a `LogRead` (`http_status` null for the latter); and `log_lines(text, job)`, D7.

Why two copies: a project installs only its host's package (`prompts/setup-kiro.txt` Part 6.2 copies `github_api/`
under "GitHub" and `gitlab_api/` under "GitLab"; `prompts/setup-claude.txt` Part 5.3 copies each for its host), so
neither package can import the other, and a third shared file would be a new install step in both setup prompts,
which the ask does not cover. `test_github_api_ci_contract.py` asserts the two files are identical (AC-2.1).

Reuse instead of copies inside each package: `ci_group.py` imports from `github_api/commands/ci.py` the record ids
`OP_LIST_RUNS_FOR_REPO`, `OP_LIST_WORKFLOW_RUNS`, `OP_LIST_REPO_WORKFLOWS`, `OP_LIST_RUN_JOBS`, the constants
`JOBS_PER_PAGE`, `JOBS_FILTER_LATEST`, `FAILED_JOB_CONCLUSIONS`, `RUN_STATUS_COMPLETED`, and the helpers
`_download_job_log`, `_log_text` and `_parse_timestamp`; GitLab `ci.py` imports from `gitlab_api/commands/pipeline.py`
`OP_LIST_PIPELINES`, `OP_LIST_JOBS`, `OP_JOB_TRACE`, `PATH_PIPELINE_ID`, `PATH_JOB_ID`, `ORDER_BY_ID`,
`SORT_DESCENDING`, `SCOPE_FAILED` and `_integer_id`. Every other path, query and field constant and JSON-shape helper
the adapters read (such as `ci.py` `_json_object` and `_listed`, `pipeline.py` `_json_object` and `_json_list`) is
imported from `ci.py`, `pipeline.py` or the package's `_common.py` where it is defined, never redefined. Neither
`ci.py` nor `pipeline.py` changes (UB-1).

Registration follows each package's discovery, so no list names the modules: GitHub `_build_parser` calls
`ci_group.register(subparsers=...)`, which adds `ci` with `subparsers.add_parser` and its verbs with
`add_subparsers(dest=..., required=True)`, as `commands/claim.py` `register` adds `issue`; GitLab
`gitlab_wrapper.command_modules` finds `ci.py`, whose `register` uses `_common.add_group` and `add_command`. The GitHub
group lives in a module of its own because `ci.py` holds the fork-pinned flat verbs (its docstring; the parity test).
Handlers keep each package's signature: GitHub `handler(transport=, owner=, repo=, args=)`, GitLab
`handler(transport=, project=, in_progress_label=, args=)`; each builds its `CiForge`, writes the driver's document
with its package's `_common.print_json`, and returns the driver's code.

### D3 — The one vocabulary

The `--status` and `--event` options take vocabulary names (`choices=`, so any other value is argparse's exit 2), and
the documents print vocabulary names. A name is sent as its forge's value; a name with no value on this forge (`—`) is
refused before any request: one error line names the value and the forge, exit 5 (AC-2.3).

| Status name | GitHub `status` | GitLab `status` |
|---|---|---|
| `queued` | `queued` | `pending` |
| `in_progress` | `in_progress` | `running` |
| `success` | `success` | `success` |
| `failure` | `failure` | `failed` |
| `cancelled` | `cancelled` | `canceled` |
| `skipped` | `skipped` | `skipped` |
| `completed`, `timed_out`, `action_required`, `neutral`, `stale`, `requested`, `waiting`, `pending` | the same | — |
| `startup_failure` | — (printed only) | — |
| `created`, `waiting_for_resource`, `preparing`, `waiting_for_callback`, `canceling`, `manual`, `scheduled` | — | the same |

Sources: GitHub's `status` parameter values (`docs/api-reference/github/rest/actions.md` "List workflow runs for a
repository"; docs.github.com: "a conclusion can be `success` or a status can be `in_progress`"); GitLab's
(`docs/api-reference/gitlab/rest/verify.md` "List project pipelines"); `startup_failure` is a run conclusion GitHub
prints and its `status` parameter does not list (`ci.py` `RUN_CONCLUSION_STARTUP_FAILURE`). GitLab's `pending` waits
for a runner, which is GitHub's `queued`; GitHub's own `pending` has no GitLab counterpart.

A printed status: GitHub — the run's `conclusion` when its `status` is `completed` and a conclusion is set, else its
`status`; GitLab — its `status`; each as its vocabulary name. No `conclusion` key is printed (AC-1.4 lists none).

| Event name | GitHub `event` | GitLab `source` |
|---|---|---|
| `push` | `push` | `push` |
| `pull_request` | `pull_request` | `merge_request_event` |
| `schedule` | `schedule` | `schedule` |
| GitHub's other trigger events: `branch_protection_rule`, `check_run`, `check_suite`, `create`, `delete`, `deployment`, `deployment_status`, `discussion`, `discussion_comment`, `fork`, `gollum`, `image_version`, `issue_comment`, `issues`, `label`, `merge_group`, `milestone`, `page_build`, `public`, `pull_request_review`, `pull_request_review_comment`, `pull_request_target`, `registry_package`, `release`, `repository_dispatch`, `status`, `watch`, `workflow_call`, `workflow_dispatch`, `workflow_run` | the same | — |
| GitLab's other sources: `unknown`, `web`, `trigger`, `api`, `external`, `pipeline`, `chat`, `webide`, `external_pull_request_event`, `parent_pipeline`, `ondemand_dast_scan`, `ondemand_dast_validation`, `security_orchestration_policy`, `container_registry_push`, `duo_workflow`, `pipeline_execution_policy_schedule`, `dependency_management_security_update` | — | the same |

Sources: docs.github.com "Events that trigger workflows" (one section per event); GitLab's `source` values
(`verify.md` "List project pipelines"). No name of one list is a name of the other. Only pairs whose meaning is the
same are shared: `workflow_dispatch` starts a run from the UI or the API alike, which GitLab tells apart as `web` and
`api`, so neither is folded into it.

The created range (`--created-from`, `--created-to`, D4) is sent as one UTC instant per end, to the second:

- GitHub, one `created` value in the search syntax (docs.github.com "Understanding the search syntax", "Query for
  dates": the `..` range, `>=`, `<=`, and the time `THH:MM:SS+00:00` after the date): both ends `<from>..<to>`, only
  the start `>=<from>`, only the end `<=<to>`, each instant written `YYYY-MM-DDTHH:MM:SS+00:00`.
- GitLab, `created_after=<from>` and `created_before=<to>`, each written `YYYY-MM-DDTHH:MM:SSZ` (`verify.md`: datetime).

GitHub's range includes its ends ("on or after"); how GitLab treats the exact instant of an end is GitLab's. The actor
is a filter and never printed: GitLab's pipeline list carries no user, and AC-1.4 lists none.

### D4 — Arguments and their checks

The same parser on both wrappers, from `_ci_contract.py` (AC-2.1):

```
ci runs [RUN FILTERS] [--limit N]
ci grep PATTERN [RUN_ID ...] [RUN FILTERS] [--job REGEX] [--step REGEX] [--failed-only] [--context N]
        [--max-runs N] [--max-jobs N] [--max-hits N] [--max-bytes N]
RUN FILTERS: --workflow W --branch B --sha SHA --event NAME --status NAME --actor LOGIN
             --created-from TIME --created-to TIME
```

| Option | Meaning | Default |
|---|---|---|
| `--workflow` | GitHub: a workflow's id or file name, as `workflow_id` takes it; GitLab: a pipeline name | none |
| `--branch`, `--sha`, `--actor` | GitHub `branch`, `head_sha`, `actor` (a login); GitLab `ref`, `sha`, `username` | none |
| `--event`, `--status` | D3 vocabulary names | none |
| `--created-from`, `--created-to` | the ends of the created range, D3 | none |
| `--limit` | the most runs `ci runs` prints | 10, as `list-runs`' `--limit` |
| `--job`, `--step` | a regular expression searched in a job's name, a step's name | none |
| `--failed-only` | only the failed jobs (`requirements.md` glossary) | off |
| `--context` | lines printed before and after each hit | 0 |
| `--max-runs` | the most runs searched | 1 |
| `--max-jobs` | the most job logs requested, unretrievable ones included, over all runs | 50 |
| `--max-hits` | the most hits printed | 100 |
| `--max-bytes` | the most log bytes read before another log is requested, over all runs and jobs | 50000000 |

Checks while parsing, so a refusal exits 2 before any credential is read or request sent: `--limit` and the four bounds
take integers from one (`positive_count`), `--context` from zero (`context_count`); the created ends take what Python
3.9's `datetime.fromisoformat` reads, a trailing `Z` read as `+00:00` as `ci.py` `_parse_timestamp` does, a value
without an offset read as UTC and a date as its midnight (`instant`); `PATTERN`, `--job` and `--step` are compiled
with `re` and an `re.error` is a usage error (`regex`); a run id is an integer. Checks in the handler, before any
request: run ids together with any run filter are logged and exit 2; a vocabulary name with no value on this forge is
logged and exits 5 (D3). No option name contains "token" (`test_the_credential_comes_only_from_the_file`).

### D5 — The run listing

`runs_document` asks `CiForge.runs` with `per_page` = the limit plus one, at most 100 (both forges' largest page,
`docs/api-reference/github/conventions.md` "Pagination", `gitlab_api/transport.py` `MAX_PER_PAGE`), and takes rows
until it holds one more than the limit or the iterator ends. It prints the first `limit` rows; `cut` is `"--limit"`
when it holds the extra row, else `null`. The extra row is never printed: it is what proves AC-1.3's cut, so the verb
reads at most up to the page that holds it. Exit 0.

GitHub (`GitHubCiForge.runs`): the query holds `per_page` and, for each given filter, `branch`, `head_sha`, `event`,
`status`, `actor` and `created` (D3); `registry.pages` sends `actions/list-workflow-runs-for-repo`, or with
`--workflow` `actions/list-workflow-runs` with `workflow_id` the value as given. Before the latter, every page of
`actions/list-repo-workflows` (`per_page=100`) is read and the value is compared with each workflow's `id` as text and the file name of
its `path`; when none equals it no run is requested and the document is `{"runs": [], "cut": null}` (AC-1.5). The
read exists because GitHub documents only `200` for `actions/list-workflow-runs` (`actions.md`), so the verb does not
infer "no such workflow" from an error answer. Rows keep GitHub's list order, an order GitHub's record does not
document. A row: `id` ← `id`, `workflow` ← `name`, `branch` ← `head_branch`, `head_sha` ←
`head_sha`, `event` ← `event`, `status` ← D3, `created_at` ← `created_at`, `url` ← `html_url` (docs.github.com "List
workflow runs for a repository", response fields).

GitLab (`GitLabCiForge.runs`): `registry.pages` sends `verify#list-project-pipelines` with `id` the project,
`order_by=id`, `sort=desc` (newest first, as `pipeline.py` `_newest_pipelines`), `per_page`, and for each given filter
`name`, `ref`, `sha`, `source`, `status`, `username`, `created_after`, `created_before`. A row: `id` ← `id`,
`workflow` ← `name`, `branch` ← `ref`, `head_sha` ← `sha`, `event` ← `source`, `status` ← D3, `created_at` ←
`created_at`, `url` ← `web_url`. A pipeline name no pipeline carries lists nothing (AC-1.5).

On both forges an item that is not a JSON object raises the package's API error. A failed request propagates as that
error: nothing on standard output, exit 1 (GitHub `_run_command`, GitLab `main`). Only declared names are sent, so the
registries' `ValueError` for an undeclared name, which only `call` catches, cannot arise.

### D6 — The log search

`search_document` runs these steps in order.

1. Runs. Run ids given: the first `--max-runs` of them, in the order given; more given, `--max-runs` is met. Else
   D5's listing with the run filters given and `--max-runs` as the limit, its extra row meeting `--max-runs`; no
   filter given, that is the newest run (the default `--max-runs` 1). Either way no request is sent for a run past the
   bound, and the selected runs are searched under the other bounds.
2. Per run, in that order: `CiForge.jobs` reads every page of the run's jobs. GitHub: `actions/list-jobs-for-workflow-run`
   with `filter=latest` and `per_page=100`, `--failed-only` keeping a job whose conclusion is in `FAILED_JOB_CONCLUSIONS`.
   GitLab: `verify#list-all-jobs-by-pipeline` without `include_retried`, `--failed-only` sending `scope[]=failed`.
   `--job` then keeps the jobs whose name it searches, in listed order.
3. Per job: `CiForge.read_log`. GitHub: `_download_job_log`, the record's path through `Transport.download`, which
   follows the `302` to the storage host without the credential. GitLab: `registry.send` of
   `verify#retrieve-a-log-file-for-a-job`, its `Response.body`. The body's bytes are added to the bytes read. A log is
   read and searched whole (AC-3.3), so the read that takes the count past `--max-bytes` is searched in full and the
   bound stops the next read. A failed read becomes an `unretrievable` entry and one error line on standard error, and
   the search goes on.
4. Lines: `log_lines` (D7), each searched with the pattern; with `--step`, only lines whose step name it searches (a
   line of no step never). Each match is a hit; its context lines come from the whole log, whatever the step scope.
5. Bounds. Before each request after the run selection (a run's jobs listing or a job's log), the search stops with a
   cut when one of these three bounds is met, checked in this order: hits held equal `--max-hits` (`"--max-hits"`), log
   requests sent, unretrievable ones included, equal `--max-jobs` (`"--max-jobs"`), bytes read at least `--max-bytes`
   (`"--max-bytes"`). Inside a log, when the hits held equal `--max-hits` and a further line of that log matches, the
   search stops with `"--max-hits"`. So a cut is stated exactly when a bound stopped work that remained, the request
   is never sent, and the hits so far are printed (AC-4.2). `cut` names every bound that stopped the search, in this
   order: `"--max-runs"` when step 1 met it; then the bounds met at the stopping check, in the order checked, or
   `"--max-hits"` when the stop is inside a log.
6. Exit: 1 when `unretrievable` is not empty, else 0 when a hit was printed, else 10; the cut never changes it
   (AC-4.3 to AC-4.6). A failure of any other request (runs, workflows, jobs) propagates as in D5: exit 1, no document.

### D7 — Log lines: normalisation and step attribution

Shared (`_ci_contract.py`): the body is decoded as UTF-8 with undecodable bytes replaced (`ci.py` `_log_text`; GitLab
`Response.text` decodes alike) and split at each LF. A line's number is its position from one; a final LF ends the
last line and opens none. Per line: one trailing CR is removed, then a byte-order mark at the start of the first line,
then the forge's own markup (below), then every ANSI control sequence of the form `ESC [ parameters intermediates
final` (`strip_ansi`). A CR inside a line stays. The pattern, `--job` and `--step` are searched in this normalised text, and
hits and context lines print it; the raw text is not printed. The forge's markup and colour codes would otherwise sit
inside what the reader sees and searches for (a `^` anchor, a word split by a colour code).

GitHub (`github_log_lines`): every line of a job log starts with a UTC timestamp and one space — the real log in
`.claude/specs/issue-11-gitlab-forge-tests/evidence/regress/ci-45362306563-4273cbb.txt` (first line
`2026-11-24T09:08:15.1697433Z Current runner version: ...`, after a byte-order mark) and the fixtures' `TESTS_JOB_LOG`.
The prefix `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z ` is removed and its first 19 characters
(`YYYY-MM-DDTHH:MM:SS`) kept as the line's second, read as UTC: Python 3.9's `datetime.fromisoformat` reads a three-
or six-digit fraction only (docs.python.org/3.9 `datetime.fromisoformat`), and GitHub writes seven.
`##[group]`, `##[endgroup]` and `##[error]` stay in the text: that log opens several groups inside the one
`Run actions/checkout@v4` step, so groups do not delimit steps. Attribution reads the job's `steps` (`number`, `name`,
`started_at`, `completed_at`, the times nullable: docs.github.com "List jobs for a workflow run"):

- the steps with a `started_at` that `_parse_timestamp` reads, in `number` order, their times truncated to the second;
- a cursor on the first; for a timestamped line of second `t`, the cursor moves on while its step's `completed_at` is
  earlier than `t` and a later step exists; the line belongs to the cursor's step when that step's `started_at` is at
  most `t` and its `completed_at` is null or at least `t`, else to none;
- a line without a timestamp belongs to the previous line's step (none for the first line); a job without such a step
  attributes every line to none.

In the second in which one step completes and the next starts, a line belongs to the earlier step, so a failing step's
last lines stay with it.

GitLab (`gitlab_log_lines`): first the line header GitLab Runner writes when timestamps are on (docs.gitlab.com "Job
logs": "job logs now include timestamps in ISO 8601 format for each line", flag `FF_TIMESTAMPS`; gitlab-org/gitlab
merge request !154561: `<timestamp> <stream number><stream type><full line type>`, the timestamp RFC 3339 UTC with a
fixed fraction, e.g. `2024-05-14T11:19:20.000000Z 00O+Hey there!`),
`\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z [0-9a-f]{2}[OE][+ ]`, is removed where a line starts with it and wherever
it directly follows a CR inside the line, as GitLab's `Ansi2json` converter consumes it (gitlab-org/gitlab
`lib/gitlab/ci/ansi2json/converter.rb` `get_timestamp`). A continuation line (`+`) stays a line of its own. Then the
section markers as GitLab's `build_trace_section_regex` reads them (gitlab-org/gitlab `lib/gitlab/regex.rb`;
docs.gitlab.com "Job logs", custom collapsible sections) — `section_start` or `section_end`, `:` digits, `:` a name of
letters, digits, `_`, `.` or `-`, optionally `\[\w+=\w+(, ?\w+=\w+)*\]` (`logs_section_options_regex`, the space
optional; `\w` as Ruby reads it, the ASCII `[A-Za-z0-9_]`), then `\r\e[0K` — are removed, each with an `\e[0K`
directly before it when one is there, and applied in order to a stack of open sections: a start pushes its name; an
end pops back to and including the open section it names, and an end naming none is ignored. A line belongs to the
outermost section open after its markers are applied; a line whose markers close every open section belongs to the
outermost one it closed; else to none. The outermost section is the runner's own (the job's whole `script` is
`step_script`), which is GitHub's step; a section nested in it is what GitHub's groups are.

### D8 — The documents

One JSON document on standard output, written by the handler's package's `_common.print_json` (two-space indent),
keys in this order:

```
ci runs: {"runs": [{"id", "workflow", "branch", "head_sha", "event", "status", "created_at", "url"}],
          "cut": null | "--limit"}
ci grep: {"hits": [{"run_id", "job_id", "job", "step", "line", "text", "before", "after"}],
          "unretrievable": [{"run_id", "job_id", "job", "http_status", "message"}],
          "cut": ["--max-runs" | "--max-jobs" | "--max-hits" | "--max-bytes", ...]}
```

`id`, `run_id`, `job_id` and `line` are integers; `workflow` and `branch` a string or null; `event` and `status`
vocabulary names; `created_at` as the forge writes it; `step` a name or null; `text` the normalised line; `before` and
`after` the normalised neighbours, in log order, as many as `--context` and the log's ends allow; `http_status` the
failed response's status, null when no response came (GitHub `status_code` `None`, GitLab `0`); `message` the error's
message. `ci runs`' cut names `--limit` when it is reached; `ci grep`'s lists the bounds D6 step 5 names, `[]` when
none. Diagnostics go to standard error through `logging`.

### D9 — Callers and usage text

- `prompts/setup-kiro.txt` "## Step F: Monitor CI": the run of the pushed commit is
  `ci runs --sha <git rev-parse HEAD>` (both wrappers); on a red run step 1 keeps reading the logs of EVERY
  non-successful job and adds `ci grep <pattern> <run_id> --failed-only` to find each failing line with its job and
  step.
- `prompts/setup-claude.txt`, the "One CI run per fix batch" bullet of the `git-push.md` instructions: the same two
  verbs in its monitoring sentence.
- `clients/claude/agents/issue-work-orchestrator.md` and `clients/kiro/agents/issue-work-orchestrator.md`: "Subcommands
  you rely on" adds `ci runs` and `ci grep` (one spelling on both hosts); "## PR" step 6 names the run of the head
  (`ci runs --sha <head sha>`) and `ci grep ... --failed-only` beside the complete-log read; "## MERGE_CLEANUP" step 4
  names the trunk run (`ci runs --sha <merge-sha> --branch <main>`); and both setup prompts' minimum wrapper
  subcommand lists (`prompts/setup-claude.txt` Part 5.3, `prompts/setup-kiro.txt` Part 6.2) gain `ci runs` and
  `ci grep` on both hosts.
- `prompts/setup-kiro.txt`'s copy of Rung 0 (the twin of `docs/ci-capacity-ladder.md` the Rung 1 rows of
  `test/test_wrapper_verb_instructions.py` already pin): the run of the head SHA is `ci runs --sha <sha>`. In both Rung
  0 copies, "Quote the `runner_name=… labels=… steps=N` lines" is restated as the suffixes `get-jobs` prints,
  `[runner=<name> labels=<labels>]` (`runner=(none)` for an empty name, `labels=-` for none) and `[steps=<n>]`
  (`ci.py` `_runner_suffix`, `_job_line`): an observed wording defect fixed in passing (`issue-filing-discipline.md`
  branch 2).
- Usage: each entry script's docstring gains a `ci runs` and a `ci grep` line naming every option of D4 and the exit
  codes 0, 1, 2, 5 and 10; every existing line stays (`USAGE_CI_LINES`).

### Patterns followed and deviations

Followed: discovered command modules (`github_wrapper._discover_command_modules`, `gitlab_wrapper.command_modules`);
nested groups (`claim.py` `register`, `_common.add_group`); records by id through `registry.pages`, `registry.send`
and `Transport.download`, no hand-built URL (report §5 principle 1); a Strategy with the hierarchy in its names
(`CiForge`, `GitHubCiForge`, `GitLabCiForge`); field constants; fake-host tests through `main`. Deviations, flagged:
the two identical `_ci_contract.py` copies (D2); imports of `_`-prefixed helpers of `ci.py` and `pipeline.py` (D2);
GitHub's workflow resolution read (D5); the extra run D5 holds.

## Testing Strategy

| Layer | Where | What |
|---|---|---|
| contract | `src/payload/test/test_github_api_ci_contract.py` | the two copies are one text; examples of the normalisation; the parsers of AC-2.1; AC-5.2 on both fakes |
| GitHub through `main` | `src/payload/test/test_github_api_ci_group.py` | `FakeGitHub` from `github_wrapper_fixtures.py` (`enter_project`, `load_script`, `list_route`, `list_failure`, `job_log_routes`, `uncredentialed_route`, `redirect`), the recorded `GET` URLs asserted exactly, `assert_every_request_routed` |
| GitLab through `main` | `src/payload/test/test_gitlab_api_ci.py` | `FakeGitLab.script` (exact URLs, an unscripted request fails), `write_config`, `run_main`, exact request list, stdout JSON, exit code |
| properties | `test/test_github_api_ci_properties.py`, `test/test_gitlab_api_ci_properties.py` | the first: Hypothesis properties of the matcher and normalisation on both contract copies, and of GitHub's step attribution; the second: GitLab's section attribution |
| marker | `src/payload/test/test_github_wrapper_marker.py`, `src/payload/test/test_gitlab_wrapper_marker.py` | `ci runs` and `ci grep x` rows in `REFUSED_ARGV`, with their answers where the files script them |
| instructions | `test/test_wrapper_verb_instructions.py` | `PRESENT_ROWS` and `ABSENT_ROWS` for the D9 sites, with `Section`s for Step F, the bullet and Rung 0 |
| forge | `test/forge/forge_ci_search.py`, `test/forge_gitlab/forge_ci_search.py` | AC-6.1 on the session's `ephemeral_repository` / `ephemeral_project`, wrapper runs only |
| regressions | the existing suites, unedited | UB-1 to UB-3, UB-5, UB-7 |

The three new `src/payload/test/` module names match `config/toolchain.json` `not_installed` patterns
(`test_github_api_*.py`, `test_gitlab_api_*.py`), so a promotion's manifest regeneration keeps them in the product
suite. The new GitHub cases live outside `github_wrapper_fixtures.CASES`, so `test/test_github_wrapper_fork_parity.py`
runs none of them against the fork, and its `CI_SUBCOMMANDS` comparison never reaches the `ci` group.
`test_github_api_ci_contract.py` runs each forge inside its own `monkeypatch.context()`, since both fakes patch
urllib. The Hypothesis properties are in `test/` and the `src/payload/test/` suites are pytest-only (cross-wrapper
decision X1, as `test/test_github_api_call_properties.py`): they call the pure functions (`search_lines`,
`split_log`, `strip_ansi`, `github_log_lines`, `gitlab_log_lines`), each test taking a `scripts_on_path` fixture
through `usefixtures`, which puts `src/payload/scripts/` on `sys.path`, and loading or importing its module inside its
body.

The forge cases: `ci runs` once per run filter — `--workflow ci.yml` (GitHub) or `CI` (GitLab), `--branch` the
default branch, `--sha` the seed SHA, `--event push`, `--status success`, `--actor` the token's own login (`call
users/get-authenticated`; GitLab `call software-supply-chain-security#as-a-regular-user-1`), `--created-from` the
session's `swept_at`, `--created-to` the current time — each exit 0 and `{"runs": [], "cut": null}`; and `ci grep
error` with no run id, exit 10 and `{"hits": [], "unretrievable": [], "cut": []}`. Nothing is pushed, so
`test_no_workflow_has_run` and `test_no_pipeline_has_run` still hold.

E2E: nothing is deployed; the CI jobs `forge` and `forge-gitlab` (`.github/workflows/ci.yml`, `python
scripts/run_tests.py --workers 1 test/forge` and `... test/forge_gitlab`) run the forge cases against github.com and
gitlab.com on the change's pull request; their success is the end-to-end evidence; the log download is proven on the
fakes only until the deferred red-run case (Residuals).

## Correctness Properties

Each entry: the test kind, then its oracle. "Both" means one case per forge through `main` on its fake.

- AC-1.1 — example, both: one case per filter and one with all; the recorded listing request's path and query are
  D5's, vocabulary names translated by D3's table, the created range in D3's forms.
- AC-1.2 — example, both: runs over two pages, the limit met on the second; the requests end at the page holding
  the extra run, a later page is never requested, the rows are the forge's order, at most `--limit` printed.
- AC-1.3 — example, both: the forge holding one run more than the limit gives `"--limit"`; exactly the limit and no
  further page gives `null`.
- AC-1.4 — example, both: every row holds D8's eight keys with the item's fields by D5's map.
- AC-1.5 — example, both: no matching run is `{"runs": [], "cut": null}`, exit 0; GitHub, a workflow none of
  `actions/list-repo-workflows` names sends no runs request.
- AC-2.1 — example: both parsers built; for `ci runs` and `ci grep` the option strings, positionals, dests, defaults,
  `nargs`, choices and required flags are equal; the two `_ci_contract.py` files are byte-identical.
- AC-2.2 — example: as AC-5.2. Example, both, parametrised over every row of D3's two tables with a value on the
  forge: a run item carrying the forge's value (GitHub: a conclusion name, `startup_failure` included, as `status`
  `completed` with that `conclusion`; any other name as `status` with `conclusion` null) prints the vocabulary name in
  `status` or `event`.
- AC-2.3 — example, both, parametrised over every vocabulary name: a name with a forge value is sent as it; a `—` name
  sends nothing, logs the name and the forge, exits 5; a value outside the vocabulary sends nothing and exits 2.
- AC-2.4 — example, both, parametrised over an unknown option, a created time `fromisoformat` rejects, a limit and
  each bound of 0, an uncompilable pattern, `--job` and `--step`, and run ids with a filter: no request, exit 2; a
  runs, workflows or jobs listing answering an error: exit 1 and nothing on standard output. Every case's exit code is
  in the exit table.
- AC-3.1 — property (`test/test_github_api_ci_properties.py`, both contract copies): for any lines and any literal
  pattern (`re.escape`), the hits of `search_lines` are exactly the lines whose normalised text contains it. Example,
  both: run ids searched as given; with filters, the listing's selection; with neither, the newest run (`per_page=2`).
- AC-3.2 — example, both: jobs over two pages all searched; `--job` keeps the matching names; `--failed-only` keeps
  `FAILED_JOB_CONCLUSIONS` (GitHub) and sends `scope[]=failed` (GitLab); `--step` keeps only lines of a matching step;
  `--job` and `--step` values matching only part of a name.
- AC-3.3 — example, both: GitHub reads the logs record and the storage host without the credential
  (`uncredentialed_route`); GitLab `/jobs/<id>/trace`; a match on the log's last line is found.
- AC-3.4 — property (`test/test_github_api_ci_properties.py`, both contract copies): line numbers count from one over
  the LF-split log, `before`/`after` are the neighbours up to `--context`. Property
  (`test/test_github_api_ci_properties.py`): over line seconds that do not decrease (a job log's order) and steps with
  a readable `started_at` whose times do not decrease in `number` order, GitHub attribution equals a reference that
  gives a timestamped line of second t the first of those steps, in `number` order, whose `completed_at` is null or at
  least t when its `started_at` is at most t, else none, and a line without a timestamp the previous line's step (none
  for the first line). Property (`test/test_gitlab_api_ci_properties.py`): for generated nested markers, some carrying
  options with and some without a space after a comma, GitLab attribution equals a reference stack. Example, both: run
  id, job id and name, step and null step.
- AC-3.5 — property (`test/test_github_api_ci_properties.py`, both contract copies): hits within one log come in line
  order. Example, both: two runs of two jobs give hits by run as
  selected, job as listed, line; run ids given out of numeric order, jobs listed in neither id nor name order.
- AC-4.1 — example: AC-2.1's parser comparison holds the four bounds and their defaults.
- AC-4.2 — example, both, one case per bound: the recorded requests end where D6 step 5 stops, and for `--max-runs` no
  jobs request is sent for a run past the bound (D6 step 1), later routes go unrequested, the hits so far are
  printed, the cut lists the bound; and a case where `--max-runs` and `--max-hits` are both met, the cut
  `["--max-runs", "--max-hits"]`.
- AC-4.3 — example, both: one hit, every log read, exit 0.
- AC-4.4 — example, both: no hit, exit 10, `"hits": []`.
- AC-4.5 — example, both: one job's log answering 404 between two readable ones; the others' hits printed, the entry
  names run, job id, job name, `http_status` 404 and the message, exit 1; the same with no hit, exit 1.
- AC-4.6 — example, both: AC-4.3 to AC-4.5 with a bound met keep their exits, the cut not empty.
- AC-5.1 — the mapping table below: every criterion of Requirements 1 to 4 but AC-2.1 and AC-4.1, which AC-5.2's
  parser test proves, has a `main` case on both fakes.
- AC-5.2 — example: the equivalent fakes (one run, its three jobs: a passing one, a failing one whose log holds a step
  `run_tests` with one failing line, and one whose log answers 404) and the same argv on both; the documents' keys are
  equal at every level, and so are the status and event values; `hits` and `unretrievable` hold one entry each on
  both forges, and the exit codes are equal.
- AC-6.1 — integration, both forges: the forge cases above.
- AC-7.1 — example: `PRESENT_ROWS` rows as D9 names them: `ci runs --sha` and `ci grep` at Step F, the `git-push.md`
  bullet and both PR sections; `ci runs --sha` at both MERGE_CLEANUP sections and the `prompts/setup-kiro.txt` Rung 0
  copy; `ci runs` and `ci grep` in both Subcommands paragraphs; an `ABSENT_ROWS` row for
  `runner_name=… labels=… steps=N` at both Rung 0 copies.
- AC-7.2 — example, both: the docstring holds a `ci runs` and a `ci grep` usage entry (from the line naming the verb
  to the next usage line); each names every option string its parser holds but `-h` and `--help` (walked from the
  parser), and the two name the exit codes 0, 1, 2, 5 and 10; neither entry is in the base docstring, so the test fails
  on the base usage.
- UB-1 — regression: `test/test_github_wrapper_fork_parity.py`, `test_github_wrapper_compat.py` and
  `test_gitlab_wrapper_compat.py` pass unedited; `ci.py` and `pipeline.py` carry no diff.
- UB-2 — regression: the existing `wait-run` cases and `test_pipeline_wait_exit_codes` pass unedited.
- UB-3 — regression: the existing `call` tests of both wrappers pass unedited.
- UB-4 — example: the `REFUSED_ARGV` rows `ci runs` and `ci grep x` exit 2 with nothing sent, both wrappers.
- UB-5 — regression: `test_no_workflow_has_run`, `test_no_pipeline_has_run` and the `fetch_seed` refusals pass; the
  new forge cases push nothing.
- UB-6 — example: `PRESENT_ROWS` rows for each D9 site's complete-log sentence ("logs of EVERY non-successful job",
  "COMPLETE logs of EVERY non-successful job", "enumerate EVERY non-successful job"), and rows for each site's
  before-any-fix clause: Step F `before changing anything`; the `git-push.md` bullet and both orchestrators' PR
  section `BEFORE changing anything`.
- UB-7 — regression: `test_the_wrapper_imports_only_the_standard_library` and `test_standard_library_only` walk the
  package directories, the new modules included.

## Security Considerations

- Credential: no new credential path. GitHub log downloads go through `Transport.download` and its
  `CredentialStrippingRedirectHandler`, so the token never reaches the storage host (AC-3.3's test asserts it);
  GitLab's trace is a request to the configured origin. No option takes a token (D4).
- Ephemeral guard: both entry scripts' `_refuse_unless_ephemeral` runs before any handler, the new ones included
  (UB-4).
- External input: logs are text from CI, possibly written by a pull request's code. They are printed only inside a
  JSON document (control characters escaped) after D7 removed the ANSI sequences, and read as data. The
  `unretrievable` message is the error's text, as `get-logs --failed-only` already writes it to standard error; on
  GitHub it names at most the API URL it was sent to, never the signed storage link (`transport.py` `_send`,
  `_http_failure`). The caller's pattern runs locally; the bounds limit how much text it reads, not how long a pattern
  backtracks (Residuals).
- Requests: read-only records only; nothing is written to either forge.

## Operability

Not applicable — command-line verbs shipped with the wrappers, nothing deployed; diagnostics are the entry scripts'
existing `logging` lines on standard error, and the verbs reach a project only through a release.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `GitHubCiForge.runs`, `GitLabCiForge.runs` | `test_github_api_ci_group.py`, `test_gitlab_api_ci.py` filter cases |
| AC-1.2, AC-1.3 | `runs_document` | both modules' paging and cut cases |
| AC-1.4 | the forges' row maps | both modules' row cases |
| AC-1.5 | `runs_document`, GitHub workflow resolution | both modules' empty cases |
| AC-2.1 | `_ci_contract.py` `add_*_arguments` | `test_github_api_ci_contract.py` parser, identity and cross-forge tests; both modules' refusal cases |
| AC-2.2 | D8 documents | `test_github_api_ci_contract.py` cross-forge test; both modules' vocabulary print cases |
| AC-2.3 | D3 tables, handlers | both modules' vocabulary cases |
| AC-2.4 | D4 types, handlers | both modules' refusal and host-failure cases |
| AC-3.1 | `search_document`, `search_lines` | `test/test_github_api_ci_properties.py` property; both modules' run-selection cases |
| AC-3.2 | `CiForge.jobs`, `search_document` | both modules' scope cases |
| AC-3.3 | `read_log` | both modules' fetch cases |
| AC-3.4 | `search_lines`, `github_log_lines`, `gitlab_log_lines` | `test/test_github_api_ci_properties.py` and `test/test_gitlab_api_ci_properties.py` properties; `test_github_api_ci_contract.py` normalisation examples; both modules' hit cases |
| AC-3.5 | `search_document` | `test/test_github_api_ci_properties.py` property; both modules' order cases |
| AC-4.1, AC-4.2 | D6 step 5 | `test_github_api_ci_contract.py` parser test; both modules' bound cases |
| AC-4.3 to AC-4.6 | D6 step 6 | both modules' exit cases |
| AC-5.1 | the cases above | both modules |
| AC-5.2 | both forges' adapters | `test_github_api_ci_contract.py` cross-forge test |
| AC-6.1 | the verbs on the forges | `test/forge/forge_ci_search.py`, `test/forge_gitlab/forge_ci_search.py`; CI jobs `forge`, `forge-gitlab` |
| AC-7.1 | D9 caller texts | `test/test_wrapper_verb_instructions.py` rows |
| AC-7.2 | entry docstrings | both modules' usage tests |
| UB-1 to UB-3 | unchanged modules | the existing suites, unedited |
| UB-4 | entry guards | both marker tests' `REFUSED_ARGV` rows |
| UB-5 | forge fixtures | the existing forge tests |
| UB-6 | D9 caller texts | `test/test_wrapper_verb_instructions.py` rows |
| UB-7 | the new modules | the two standard-library scans |

## Residuals

- The red-run forge case (DL-003), existing verbs onto the exit table, `merge_steward.py` `ci_state`, backlog search, the installed toolchain copies: `requirements.md` `## Residuals`.
- Until the release holding the verbs is promoted, `.claude/commands/git-push.md` (outside `config/toolchain.json`) keeps `list-runs --limit 5` and `docs/ci-capacity-ladder.md` Rung 0, read here on the installed wrapper, keeps today's verbs; one findings-ledger row records git-push.md's interim route `call actions/list-workflow-runs-for-repo --query head_sha=<sha>` and, after the promotion, `ci runs --sha` in both files.
- GitHub's run list documents no order (AC-1.2's newest-first rests on it) and ends a filtered list at its result cap (`conventions.md` "Result caps"): past it no cut is stated where runs remain.
- A status or event a forge adds after D3's tables is printed as the forge spells it, outside the vocabulary.
- Whether a forge answers a never-started job's log request with an error (then unretrievable, exit 1) is not established.
- A pattern's backtracking time is not bounded; the bounds bound the text it reads.
- A GitLab line the runner split into a `+` continuation is searched as two lines; a match across the split is not found.
- GitHub step attribution reads second-resolution step times: a step that starts and ends in the second its predecessor ends gets no lines; `actions/download-step-logs-for-workflow-run-job` would attribute exactly, one request per step.
