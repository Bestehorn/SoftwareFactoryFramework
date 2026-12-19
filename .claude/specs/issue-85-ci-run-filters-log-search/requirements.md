# Requirements — issue #85: CI run filters and job-log search on both forge wrappers

Tier: M. Kind: FEATURE. Scope: `prompt.md`, DL-001 and DL-002 — the issue's AC-1 to AC-5, UB-1 and UB-2, its work
items, and the CLASSIFY decisions (a `ci` noun group on both wrappers, the report's exit table for the new verbs only,
its own spec); not the convenience layer, backlog search (#84) or the installed toolchain copies.

## User Prompts

1. Operator, quoted in issue #85 `## Ask`: "For various operations, agents need to have 'search' capabilities for
   issues, comments and various other pieces of data on the backlog (e.g., also CI runs, CI logs etc.). [...] We need
   to have extensive search functionality offered by the wrappers so that we can properly search for issues, CI runs
   etc. Check if such functionality is available for our new wrapper scripts. If not, file issues using the issue
   intake agent." Issue #85 is the CI half; the backlog run derived this spec from its body with no interview
   (`qa_log.md`), and the CLASSIFY decisions are posted on the issue.

## Overview

GitHub `list-runs` (`src/payload/scripts/github_api/commands/ci.py` `cmd_list_runs`) filters by workflow and status
only, reads one page, and its `_run_line` prints no head SHA. GitLab `pipeline status`
(`src/payload/scripts/gitlab_api/commands/pipeline.py` `status_pipelines`) lists the newest pipelines unfiltered, and
`log_pipeline` reads only the newest pipeline's failed jobs. Neither forge searches job logs server-side. This change
adds two verbs to a `ci` group on both wrappers: one lists runs by server-side filters, one searches the selected jobs'
logs locally, both bounded, with one contract on both forges.

## Glossary

- **Run** — a GitHub workflow run; a GitLab pipeline.
- **Job** — a job of a run's latest attempt: GitHub `actions/list-jobs-for-workflow-run` with `filter=latest`; GitLab
  `verify#list-all-jobs-by-pipeline` without `include_retried`.
- **Failed job** — GitHub: a job whose conclusion is in `ci.py` `FAILED_JOB_CONCLUSIONS`; GitLab: a job the `failed`
  scope lists (`pipeline.py` `SCOPE_FAILED`).
- **Step** — a GitHub job's step; a GitLab job log's section. A line is **attributed** to a step when the forge's log
  places it inside that step or section, as design.md reads the attribution.
- **Run-listing verb**, **log-search verb** — the two new verbs of the `ci` group of
  `src/payload/scripts/github_wrapper.py` and `src/payload/scripts/gitlab_wrapper.py` (the issue proposes `ci runs`
  and `ci logs`; design.md fixes the names).
- **Run filters** — the run-listing verb's options of AC-1.1.
- **Vocabulary** — the one set of status and event values both wrappers accept; design.md's table gives each value's
  value on each forge.
- **Exit table** — `docs/reports/forge-convenience-layer-2026-11-29.md` §5 principle 4, as the new verbs use it: 0 ok,
  1 host failure, 2 usage, 5 unsupported on this forge, 10 not success.
- **Bound** — the most runs, jobs, hits or log bytes the log-search verb handles; each has an option and a default
  design.md sets; the byte bound is checked before each log request, and a log is read whole (AC-3.3). The
  run-listing verb's **limit** is the most runs it prints.
- **Cut** — the output's statement of the limit or the bounds reached, naming each.

## Requirements

### Requirement 1 — Runs found by server-side filters (issue AC-1)

As an agent that must find the CI run of a commit, branch, trigger or person, I want one verb that filters runs on the
forge and shows each run's head SHA and branch, so that I pick the right run without reading pages by hand.

- AC-1.1 WHEN the run-listing verb is given any of the options workflow, branch, head SHA, event, status, actor,
  created-from and created-to, THE wrapper SHALL send each given option in the request that lists the runs:
  - GitHub: the workflow as `actions/list-workflow-runs`' `workflow_id` (without it,
    `actions/list-workflow-runs-for-repo`), then `branch`, `head_sha`, `event`, `status`, `actor`, and the created
    range as one `created` value;
  - GitLab: `verify#list-project-pipelines` with `name`, `ref`, `sha`, `source`, `status`, `username`,
    `created_after` and `created_before`.
- AC-1.2 THE run-listing verb SHALL read page after page until it holds one run more than its limit or the forge has
  no further page, and SHALL print at most the limit's number of runs, newest first.
- AC-1.3 WHEN the forge holds a matching run beyond the printed ones, THE output SHALL state the cut; WHEN it holds
  none, THE output SHALL state no cut.
- AC-1.4 THE run-listing verb SHALL print for every run its id, workflow name (GitLab: pipeline name), branch (GitLab:
  ref), head SHA, event (GitLab: source), status, creation time and web URL.
- AC-1.5 WHEN no run matches, a workflow filter that names no workflow of the repository included, THE run-listing
  verb SHALL print an empty list with no cut and exit 0.

### Requirement 2 — One contract on both forges (issue AC-5)

As an agent that works on either forge, I want both verbs to take the same flags and print the same keys, so that one
instruction serves GitHub and GitLab.

- AC-2.1 THE run-listing verb and THE log-search verb SHALL each take the same option strings, positionals and
  defaults on both wrappers.
- AC-2.2 THE run-listing verb and THE log-search verb SHALL each print one JSON document whose keys are the same on
  both forges, status and event values in the vocabulary.
- AC-2.3 THE status and event options SHALL take vocabulary values on both wrappers, each sent as its forge's value
  of design.md's table. IF a value is in the vocabulary and the forge cannot express it, THEN THE wrapper SHALL send
  no request, name the value and the forge on standard error, and exit 5. IF a value is outside the vocabulary, THEN
  THE wrapper SHALL send no request and exit 2.
- AC-2.4 IF an argument is malformed (an unknown option, a created time that is not ISO 8601, a limit or bound below
  one, a pattern that does not compile, run ids given together with a run filter), THEN THE verb SHALL send no request
  and exit 2. IF a request other than a job log's fails, THEN THE verb SHALL stop and exit 1; a job log's is AC-4.5's.
  THE verbs SHALL exit with no code outside the exit table.

### Requirement 3 — Log search over the selected jobs (issue AC-2)

As an agent diagnosing a red run, I want to search the logs of the runs and jobs I select for a pattern and get each
matching line with where it came from, so that I find every failure without reading every log by hand.

- AC-3.1 THE log-search verb SHALL take a pattern, a Python `re` regular expression searched in each log line, and
  SHALL search the runs given by one or more run ids, or else the runs the run-listing verb selects with the run
  filters given (none given: the newest).
- AC-3.2 THE log-search verb SHALL search every job of each searched run, every page of the run's jobs, narrowed WHEN
  given by: a job scope, to the jobs whose name it matches; `--failed-only`, to the failed jobs; a step scope, to the
  lines attributed to a step whose name it matches. A scope SHALL be a regular expression searched in the name.
- AC-3.3 THE log-search verb SHALL fetch each searched job's log from the forge, in full, with GitHub
  `actions/download-job-logs-for-workflow-run` or GitLab `verify#retrieve-a-log-file-for-a-job`, and SHALL match it
  locally.
- AC-3.4 THE log-search verb SHALL print one hit per matching line, carrying the run id, the job id and name, the name
  of the step the line is attributed to (null when it is attributed to none), the line's number in the job's log
  counting from one, the line's text, and the lines of the same log before and after it up to the context-line count
  (default none).
- AC-3.5 THE log-search verb SHALL print the hits by run as the runs were selected, by job as the forge lists the jobs,
  and by line in log order.

### Requirement 4 — Bounds and verdicts of the search (issue AC-3, AC-4)

As an agent running the search in a bounded foreground call, I want it to stop at its bounds and to tell match, no
match and an unread log apart by exit code, so that I act on the verdict without parsing text.

- AC-4.1 THE log-search verb SHALL bound the runs it searches, the jobs it searches, the hits it prints and the log
  bytes it reads.
- AC-4.2 WHEN the runs bound is reached, THE log-search verb SHALL send no request for a run beyond it; WHEN another
  bound is reached, it SHALL send no further request; either way it SHALL print the hits found so far and state the
  cut.
- AC-4.3 WHEN at least one hit was printed and every searched job's log was read, THE log-search verb SHALL exit 0.
- AC-4.4 WHEN no hit was printed and every searched job's log was read, THE log-search verb SHALL exit 10.
- AC-4.5 IF a searched job's log cannot be retrieved, THEN THE log-search verb SHALL go on with the other jobs, print
  their hits, name every such job in its output (run id, job id, job name and the forge's answer), and exit 1, whether
  or not any hit was printed.
- AC-4.6 A cut SHALL NOT change the exit code AC-4.3 to AC-4.5 give.

### Requirement 5 — Tests on fakes of both forges (issue work item)

As the maintainer, I want every criterion proven against fakes of both forges, so that the contract rests on test
evidence without the network.

- AC-5.1 For every criterion of Requirements 1 to 4 but AC-2.1 and AC-4.1, which AC-5.2's parser test proves, a test
  SHALL run the verb through the entry script's `main`
  against its forge's fake host (`src/payload/test/github_wrapper_fixtures.py`,
  `src/payload/test/gitlab_wrapper_fixtures.py`) and assert the requests sent, the output and the exit code, on both
  forges.
- AC-5.2 A test SHALL build both entry scripts' parsers and assert AC-2.1; a test SHALL run each verb with the same
  arguments on both fakes, over runs and jobs that design.md makes equivalent, and assert AC-2.2's keys.

### Requirement 6 — Cases on the forges (issue work item)

As the maintainer, I want the verbs exercised against github.com and gitlab.com, so that every run filter and the run
selection are accepted by the real APIs.

- AC-6.1 `test/forge/` and `test/forge_gitlab/` SHALL each run, on the run's `sff-test-*` repository or project, the
  run-listing verb with each run filter of AC-1.1 in turn, asserting exit 0, an empty list and no cut; and the
  log-search verb with no run id, asserting exit 10, no hit and no cut.

### Requirement 7 — Callers and usage text (issue work item)

As an agent following the framework's instructions, I want them to name the verbs where they pick a run or look for a
failure, so that no instruction picks a run from an unfiltered page.

- AC-7.1 WHERE one of these callers picks a run by head SHA or branch, it SHALL name the run-listing verb with that
  filter, and WHERE it reads a run's logs to find a failure, it SHALL name the log-search verb, on both hosts: the
  git-push workflow's CI monitoring as `prompts/setup-kiro.txt` "Step F: Monitor CI" and `prompts/setup-claude.txt`'s
  `git-push.md` instructions specify it; `clients/claude/agents/issue-work-orchestrator.md`;
  `clients/kiro/agents/issue-work-orchestrator.md`; the Rung 0 copy in `prompts/setup-kiro.txt`.
- AC-7.2 THE usage docstrings of both entry scripts SHALL list the two verbs with their options and exit codes.

## Unchanged behaviour

- UB-1 GitHub `list-runs`, `get-run`, `get-jobs`, `get-logs`, `wait-run`, `rerun` and `cancel` (`ci.py`) and GitLab
  `pipeline status`, `pipeline log` and `pipeline wait` (`pipeline.py`) SHALL CONTINUE TO take the same arguments, send
  the same requests, print the same output and exit with the same codes as on the base;
  `test/test_github_wrapper_fork_parity.py`, `src/payload/test/test_github_wrapper_compat.py` and
  `src/payload/test/test_gitlab_wrapper_compat.py` SHALL CONTINUE TO pass with no assertion edited (issue UB-1).
- UB-2 `wait-run` and `pipeline wait` SHALL CONTINUE TO exit 0, 10 and 11 (issue UB-2).
- UB-3 `call` on both wrappers, its refusals and its destructive gate, and every existing subcommand's exit codes
  SHALL CONTINUE TO be as on the base.
- UB-4 While the test marker is set, both entry scripts' `_refuse_unless_ephemeral` SHALL CONTINUE TO refuse a
  non-ephemeral repository or project before any subcommand runs, the new verbs included.
- UB-5 `test/forge/forge_ci_security.py` `test_no_workflow_has_run` and `test/forge_gitlab/forge_subcommands.py`
  `test_no_pipeline_has_run` SHALL CONTINUE TO pass, and both `ephemeral.py` `fetch_seed` SHALL CONTINUE TO refuse a
  seed holding `.github/workflows/` or `.gitlab-ci.yml`.
- UB-6 The callers of AC-7.1 SHALL CONTINUE TO require the complete logs of every non-successful job to be read and
  every failure enumerated before any fix (`ci-owns-the-test-suite.md`, `remote-ci-must-pass.md`).
- UB-7 Both entry scripts and their packages SHALL CONTINUE TO import only the Python 3.9 standard library.

E2E: the wrappers are command-line programs and nothing is deployed. The CI jobs `forge` and `forge-gitlab`
(`.github/workflows/ci.yml`: `python scripts/run_tests.py --workers 1 test/forge` and `… test/forge_gitlab`) run
Requirement 6's cases against github.com and gitlab.com on every pull request; their success on the change's pull
request is the end-to-end evidence; the log download is proven on the fakes only until the deferred red-run case
(Residuals).

## Residuals

- The red-run forge case is deferred (DL-003): each suite would produce a red run in an `sff-test-*` repository or
  project other than the one `test_no_workflow_has_run` and `test_no_pipeline_has_run` read, find it with the
  run-listing verb by its head SHA, and find its failing line with the log-search verb and `--failed-only`, asserting
  the hit's run, job and text and exit 0.
- On GitHub it needs the test token (`credentials/github-sff-testing-pat.txt`, secret `SFF_TEST_TOKEN`) granted the
  repository permission Workflows, read and write, to push a workflow file (docs.github.com "Permissions required for
  fine-grained personal access tokens"; `docs/forge-suite.md` lists it "Not needed"), and Actions allowed to run in the
  private repositories of `bestehorn-sff-test`. Only the operator can grant both.
- On GitLab it needs gitlab.com to run a pipeline of the group's service account on instance runners: within the
  namespace's compute quota (docs.gitlab.com "Compute minutes"), and with any identity verification gitlab.com asks of
  that account, which is not established. Only the operator can provide either.
- Moving existing verbs to the shared exit table or to noun-verb names: the convenience layer (report §6 decisions 4
  and 5).
- `merge_steward.py` `ci_state` (both hosts) picks a run by branch and SHA through its own client; moving it onto the
  transport is the convenience layer's (report §5 principle 1).
- Backlog search: issue #84. The installed toolchain copies: release and promotion.
