"""Tests of the GitHub wrapper's ``ci`` group, ``ci runs`` and ``ci grep`` (``github_api/commands/ci_group.py`` and
``github_api/commands/_ci_contract.py``; issue #85 design.md D3 to D8; AC-1.1 to AC-1.5, AC-2.2 to AC-2.4, AC-3.1 to
AC-3.5, AC-4.2 to AC-4.6, AC-5.1, AC-7.2): the GitHub half of every "both" entry of design § Correctness Properties.

Installed from ``src/payload/test/test_github_api_ci_group.py`` to ``test/test_github_api_ci_group.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Every row of ``CI_CASES`` runs its ``ci …`` argv through the
product entry script's ``main(argv=...)``, freshly loaded by path (``github_wrapper_fixtures.load_script``), in the
fixture project (``enter_project``: the fixture token, an ``origin`` naming ``o/r``) against the fake GitHub host, and
is judged on:

- its exit code, one of the exit table's 0, 1, 2, 5 and 10;
- its standard output exactly: nothing, or D8's document as ``_common.print_json`` writes it (two-space indent), its
  keys in D8's order;
- every request the host received, in order: each a ``GET``, its scheme, host, port and path, and its query as
  ``parse_qs`` decodes it (the order of two distinct query names aside, which no record fixes); and every request
  routed (``assert_every_request_routed``), so a request no route answers fails the row.

The forge's answers are the fake's routes: ``list_route`` pages (a ``link`` ``rel="next"`` while items remain, so a
page past the one that holds the extra run is never asked for when the verb stops), ``list_failure`` for a listing
that answers 404, ``job_log_routes`` for a job's log (the logs record's ``302`` to a storage host that answers only a
request without the credential, ``uncredentialed_route``, which follows ``redirect``), a static 404 for a log that
cannot be read, and for a log whose storage answer never comes a storage route answered by ``NoResponse``, which raises
the transport's error (a connection reset, a short body) before any HTTP status is read. Every vocabulary name, option
string, query value and expected document is this module's own literal, never read from the module under test
(tasks.md rules).

Rows by criterion: AC-1.1 one per run filter and one with all; AC-1.2 and AC-1.3 the pages up to the extra run and
the cut; AC-1.4 D5's row map; AC-1.5 no match (GitHub: a workflow none of ``actions/list-repo-workflows`` names sends
no runs request); AC-2.2 every row of D3's two tables with a GitHub value, printed as its name; AC-2.3 every vocabulary
name, sent as its GitHub value or refused with exit 5 and a log record naming it and the forge, and values outside
the vocabulary refused with exit 2; AC-2.4 the usage refusals (exit 2, no request) and the listings answering an error
(exit 1, nothing on standard output); AC-3.1 to AC-3.5 the run selection, the job and step scopes, the whole log from
storage, a hit's fields and the hits' order; AC-4.2 one row per bound and ``--max-runs`` with ``--max-hits``; AC-4.3 to
AC-4.6 the verdicts, a cut included. The AC-3.4 step-attribution property is ``test/test_github_api_ci_properties.py``'s
(task 2.1b); the rows here are its examples (a hit's run id, job id and name, step and null step). AC-7.2 walks the
entry script's parser for each ``ci`` verb's option strings and finds each in the verb's usage entry of the docstring.

None of these rows is in ``github_wrapper_fixtures.CASES``, so the fork parity test never runs them. No test opens a
connection. While the ``ci`` group is not written, argparse refuses ``ci`` with exit 2, so a row fails on its exit
code, and the rows whose oracle is exit 2 with no request pass by design (tasks.md rules).

Run: ``python scripts/run_tests.py test/test_github_api_ci_group.py`` (no network).
"""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import logging
import re
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode, urlsplit

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "github_wrapper_fixtures.py"
FIXTURES_MODULE = "github_wrapper_fixtures"


def _load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process; ``sys.modules`` holds it for its dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# The criteria; every row's name starts with its criterion, then ``/``.
AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_1_3 = "AC-1.3"
AC_1_4 = "AC-1.4"
AC_1_5 = "AC-1.5"
AC_2_2 = "AC-2.2"
AC_2_3 = "AC-2.3"
AC_2_4 = "AC-2.4"
AC_3_1 = "AC-3.1"
AC_3_2 = "AC-3.2"
AC_3_3 = "AC-3.3"
AC_3_4 = "AC-3.4"
AC_3_5 = "AC-3.5"
AC_4_2 = "AC-4.2"
AC_4_3 = "AC-4.3"
AC_4_4 = "AC-4.4"
AC_4_5 = "AC-4.5"
AC_4_6 = "AC-4.6"
NAME_SEPARATOR = "/"
#: AC-5.1: every criterion of Requirements 1 to 4 but AC-2.1 and AC-4.1 (the contract test's parser comparison) has a
#: row through ``main`` here.
MAIN_CASE_CRITERIA = (
    AC_1_1,
    AC_1_2,
    AC_1_3,
    AC_1_4,
    AC_1_5,
    AC_2_2,
    AC_2_3,
    AC_2_4,
    AC_3_1,
    AC_3_2,
    AC_3_3,
    AC_3_4,
    AC_3_5,
    AC_4_2,
    AC_4_3,
    AC_4_4,
    AC_4_5,
    AC_4_6,
)

# The group and its verbs (D1).
CI = "ci"
VERB_RUNS = "runs"
VERB_GREP = "grep"
CI_VERBS = (VERB_RUNS, VERB_GREP)
#: The words every argv of a verb starts with.
RUNS = (CI, VERB_RUNS)
GREP = (CI, VERB_GREP)

# D4's option strings.
OPTION_WORKFLOW = "--workflow"
OPTION_BRANCH = "--branch"
OPTION_SHA = "--sha"
OPTION_EVENT = "--event"
OPTION_STATUS = "--status"
OPTION_ACTOR = "--actor"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
OPTION_JOB = "--job"
OPTION_STEP = "--step"
OPTION_FAILED_ONLY = "--failed-only"
OPTION_CONTEXT = "--context"
OPTION_MAX_RUNS = "--max-runs"
OPTION_MAX_JOBS = "--max-jobs"
OPTION_MAX_HITS = "--max-hits"
OPTION_MAX_BYTES = "--max-bytes"
#: argparse's own help option, which AC-7.2's usage entries need not name.
HELP_OPTIONS = frozenset({"-h", "--help"})

# The cut values of D8: the option that stopped the listing or the search.
CUT_LIMIT = "--limit"
CUT_MAX_RUNS = "--max-runs"
CUT_MAX_JOBS = "--max-jobs"
CUT_MAX_HITS = "--max-hits"
CUT_MAX_BYTES = "--max-bytes"

# The exit table (requirements.md glossary).
EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_UNSUPPORTED = 5
EXIT_NO_HIT = 10
EXIT_TABLE = (EXIT_OK, EXIT_HOST_FAILURE, EXIT_USAGE, EXIT_UNSUPPORTED, EXIT_NO_HIT)

# D8's keys, in D8's order.
KEY_RUNS = "runs"
KEY_CUT = "cut"
KEY_ID = "id"
KEY_WORKFLOW = "workflow"
KEY_BRANCH = "branch"
KEY_HEAD_SHA = "head_sha"
KEY_EVENT = "event"
KEY_STATUS = "status"
KEY_CREATED_AT = "created_at"
KEY_URL = "url"
KEY_HITS = "hits"
KEY_UNRETRIEVABLE = "unretrievable"
KEY_RUN_ID = "run_id"
KEY_JOB_ID = "job_id"
KEY_JOB = "job"
KEY_STEP = "step"
KEY_LINE = "line"
KEY_TEXT = "text"
KEY_BEFORE = "before"
KEY_AFTER = "after"
KEY_HTTP_STATUS = "http_status"
KEY_MESSAGE = "message"

# GitHub's fields of a run (docs.github.com "List workflow runs for a repository", response fields) beside the
# fixture module's; the row map of D5 reads ``id``, ``name``, ``head_branch``, ``head_sha``, ``event``, ``status`` (with
# ``conclusion``), ``created_at`` and ``html_url``, and the others are never printed.
FIELD_HEAD_BRANCH = "head_branch"
FIELD_CREATED_AT = "created_at"
FIELD_UPDATED_AT = "updated_at"
FIELD_NODE_ID = "node_id"
FIELD_RUN_NUMBER = "run_number"
FIELD_DISPLAY_TITLE = "display_title"
FIELD_WORKFLOW_ID = "workflow_id"

# The listing queries (D5, D6).
QUERY_BRANCH = "branch"
QUERY_HEAD_SHA = "head_sha"
QUERY_EVENT = "event"
QUERY_STATUS = "status"
QUERY_ACTOR = "actor"
QUERY_CREATED = "created"
QUERY_FILTER = "filter"
JOBS_FILTER_LATEST = "latest"
#: D5: ``per_page`` is the limit plus one, at most 100: ``ci runs``' default ``--limit`` 10 gives 11, ``ci grep``'s
#: default ``--max-runs`` 1 gives 2; the workflows (D5) and the jobs (D6 step 2) are read 100 a page.
RUNS_PER_PAGE = 11
SEARCHED_RUNS_PER_PAGE = 2
LARGEST_PAGE = 100
SECOND_PAGE = 2

# The runs.
RUN_NEWEST = 4250
RUN_OLDER = 4242
RUN_OLDEST = 4230
RUN_NUMBER_OFFSET = 4000
WORKFLOW_CI = "CI"
WORKFLOW_CI_FILE = "ci.yml"
WORKFLOW_CI_ID = 161335
WORKFLOW_UNKNOWN_FILE = "deploy.yml"
RUN_TITLE = "Add the ci group"
RUN_CREATED_AT = "2026-12-19T09:00:00Z"
RUN_UPDATED_AT = "2026-12-19T09:12:00Z"
ACTOR_LOGIN = "octocat"
BRANCH_GONE = "removed-branch"
STATUS_SUCCESS = "success"
STATUS_FAILURE = "failure"
STATUS_IN_PROGRESS = "in_progress"
EVENT_PUSH = "push"
EVENT_PULL_REQUEST = "pull_request"
FIRST_ATTEMPT = 1

# The created range (D3, D4): each end an instant, sent to the second in UTC, ``>=``, ``<=`` or ``..``.
CREATED_FROM_Z = "2026-12-01T08:30:00Z"
CREATED_FROM_SENT = ">=2026-12-01T08:30:00+00:00"
CREATED_TO_DATE = "2026-12-19"
CREATED_TO_DATE_SENT = "<=2026-12-19T00:00:00+00:00"
CREATED_FROM_OFFSET = "2026-12-19T12:20:30+02:00"
CREATED_TO_NO_OFFSET = "2026-12-19T23:59:59"
CREATED_RANGE_SENT = "2026-12-19T10:20:30+00:00..2026-12-19T23:59:59+00:00"
CREATED_EVERY_FILTER_SENT = "2026-12-01T08:30:00+00:00..2026-12-19T00:00:00+00:00"

# D3's vocabulary, by what GitHub does with each name.
#: The status names GitHub's ``status`` parameter takes: each is sent as itself.
GITHUB_STATUS_NAMES = (
    "queued",
    "in_progress",
    "success",
    "failure",
    "cancelled",
    "skipped",
    "completed",
    "timed_out",
    "action_required",
    "neutral",
    "stale",
    "requested",
    "waiting",
    "pending",
)
#: A run conclusion GitHub prints and its ``status`` parameter does not list: printed, never sent (D3).
PRINTED_ONLY_STATUS_NAMES = ("startup_failure",)
#: The status names only GitLab can express.
GITLAB_ONLY_STATUS_NAMES = (
    "created",
    "waiting_for_resource",
    "preparing",
    "waiting_for_callback",
    "canceling",
    "manual",
    "scheduled",
)
#: The status names a GitHub run prints from its ``conclusion`` (status ``completed``); the other names it prints from
#: its ``status`` (D3: "the run's conclusion when its status is completed and a conclusion is set, else its status").
CONCLUSION_STATUS_NAMES = frozenset(
    {
        "success",
        "failure",
        "cancelled",
        "skipped",
        "timed_out",
        "action_required",
        "neutral",
        "stale",
        "startup_failure",
    }
)
#: The event names GitHub's ``event`` parameter takes: the shared three, then GitHub's other trigger events.
GITHUB_EVENT_NAMES = (
    "push",
    "pull_request",
    "schedule",
    "branch_protection_rule",
    "check_run",
    "check_suite",
    "create",
    "delete",
    "deployment",
    "deployment_status",
    "discussion",
    "discussion_comment",
    "fork",
    "gollum",
    "image_version",
    "issue_comment",
    "issues",
    "label",
    "merge_group",
    "milestone",
    "page_build",
    "public",
    "pull_request_review",
    "pull_request_review_comment",
    "pull_request_target",
    "registry_package",
    "release",
    "repository_dispatch",
    "status",
    "watch",
    "workflow_call",
    "workflow_dispatch",
    "workflow_run",
)
#: The event names only GitLab can express (its pipeline ``source`` values).
GITLAB_ONLY_EVENT_NAMES = (
    "unknown",
    "web",
    "trigger",
    "api",
    "external",
    "pipeline",
    "chat",
    "webide",
    "external_pull_request_event",
    "parent_pipeline",
    "ondemand_dast_scan",
    "ondemand_dast_validation",
    "security_orchestration_policy",
    "container_registry_push",
    "duo_workflow",
    "pipeline_execution_policy_schedule",
    "dependency_management_security_update",
)
#: Values outside the vocabulary: a word, and GitLab's own spellings of ``failure`` and ``pull_request``.
STATUS_OUTSIDE_THE_VOCABULARY = ("bogus", "failed")
EVENT_OUTSIDE_THE_VOCABULARY = ("bogus", "merge_request_event")
#: How an exit-5 log record names the forge.
FORGE_NAMED = r"(?i)\bgithub\b"

# The jobs and their logs.
JOB_COMPLETED_AT = "2026-11-10T10:04:02Z"
LOG_ENCODING = "utf-8"
#: ``job_log_routes`` answers with the logs record's redirect, then the storage host's route.
STORAGE_ROUTE = 1
LOG_LINE_PREFIX = "2026-11-10T10:00:{second:02d}.0000000Z "
LF = "\n"
CRLF = "\r\n"
PATTERN_NEEDLE = "needle"
PATTERN_ABSENT = "absent"
PATTERN_ERROR = "error"
PATTERN_LAST_LINE = "exit code 1"
PATTERN_ALL_CHECKS = "All checks passed"
JOB_SCOPE_PART = "tests"
STEP_SCOPE_PART = "run_tests"
UNUSABLE_PATTERN = "("
UNUSABLE_SET = "["
UNUSABLE_REPEAT = "*"
#: A log of more bytes than this is read whole, and stops the next read (D6 step 3).
FEW_BYTES = "10"

#: The message of a 404 for a job's log, as the transport's ``_http_failure`` writes it, the URL as ``json.dumps``
#: renders it (D8: ``message`` the error's message).
NOT_FOUND_MESSAGE = 'GitHub API GET "{url}" failed: HTTP 404'
HTTP_NOT_FOUND = 404
#: AC-4.5: what the storage host's download raises when no response comes, each with its text as D8's ``message``: a
#: connection reset (an ``OSError``) and a body cut short (an ``http.client.HTTPException`` that is no ``OSError``).
CONNECTION_RESET_ERRNO = 104
CONNECTION_RESET_REASON = "Connection reset by peer"
CONNECTION_RESET_MESSAGE = "[Errno 104] Connection reset by peer"
SHORT_BODY_EXPECTED_BYTES = 4096
SHORT_BODY_MESSAGE = "IncompleteRead(0 bytes read, 4096 more expected)"

# AC-7.2: the usage entries of the entry script's docstring.
USAGE_LINE = re.compile(pattern=r"^\s*python scripts/github_wrapper\.py\s+(?P<words>.*)$")
EXIT_WORD = re.compile(pattern=r"(?i)\bexit")
CODE_NUMBER = re.compile(pattern=r"(?<![\w.-])\d+(?![\w.])")

Query = Dict[str, List[str]]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------------------------------------------------
# The rows: argv, routes, expected document, expected requests
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Get:
    """A ``GET`` as the oracle compares it: where it went (``github_wrapper_fixtures.Endpoint``: scheme, userinfo,
    host, port, path) and its decoded query."""

    endpoint: Any
    query: Query


def get_of(*, url: str, query: Optional[Mapping[str, Any]] = None) -> Get:
    """The ``GET`` of ``url`` (a path on the API host, or an absolute URL), its query the URL's own updated with
    ``query``."""
    absolute = f"{fx.API_ORIGIN}{url}" if url.startswith("/") else url
    decoded: Query = fx.decode_query(query=urlsplit(url=absolute).query)
    decoded.update(fx.query_of(values=query))
    return Get(endpoint=fx.Endpoint.of(url=absolute), query=decoded)


def sent_of(*, requests: Sequence[Any]) -> List[Tuple[str, Get]]:
    """Each recorded request as its method and its ``Get``, in order."""
    return [
        (request.method, Get(endpoint=fx.Endpoint.of(url=request.url), query=request.query)) for request in requests
    ]


@dataclass(frozen=True)
class CiCase:
    """One row: ``argv`` run through ``main`` against a fake host holding ``routes``; it exits ``exit_code``, writes
    ``document`` (``None``: nothing) to standard output, and sends exactly ``gets``, in order; ``logged``, when given,
    holds the patterns one log record must match."""

    name: str
    argv: Tuple[str, ...]
    exit_code: int
    document: Optional[Mapping[str, Any]]
    routes: Tuple[Any, ...]
    gets: Tuple[Get, ...]
    logged: Tuple[str, ...] = ()

    @property
    def criterion(self) -> str:
        """The criterion the row's name starts with."""
        return self.name.split(sep=NAME_SEPARATOR, maxsplit=1)[0]

    @property
    def stdout(self) -> str:
        """The standard output expected: D8's document as ``print_json`` writes it, or nothing."""
        return "" if self.document is None else str(fx.printed_json(value=self.document))


def case_name(case: CiCase) -> str:
    """The test id of a row."""
    return case.name


def ci_case(
    *,
    criterion: str,
    slug: str,
    argv: Sequence[str],
    exit_code: int,
    document: Optional[Mapping[str, Any]] = None,
    routes: Sequence[Any] = (),
    gets: Sequence[Get] = (),
    logged: Sequence[str] = (),
) -> CiCase:
    """A row named ``<criterion>/exit-<code>/<slug>``."""
    return CiCase(
        name=f"{criterion}{NAME_SEPARATOR}exit-{exit_code}{NAME_SEPARATOR}{slug}",
        argv=tuple(argv),
        exit_code=exit_code,
        document=document,
        routes=tuple(routes),
        gets=tuple(gets),
        logged=tuple(logged),
    )


# ---- the runs -------------------------------------------------------------------------------------------------------


def run_url(*, run_id: int) -> str:
    """A run's web URL, its ``html_url``."""
    return f"{fx.WEB_ORIGIN}/{fx.OWNER}/{fx.REPOSITORY}/actions/runs/{run_id}"


def run_item(
    *,
    run_id: int,
    status: str = fx.RUN_COMPLETED,
    conclusion: Optional[str] = STATUS_SUCCESS,
    event: str = EVENT_PUSH,
    name: Optional[str] = WORKFLOW_CI,
    branch: Optional[str] = fx.BRANCH_MAIN,
) -> Dict[str, Any]:
    """A run as GitHub's runs listing answers it: the fields D5's row map reads and some it never prints."""
    return {
        fx.FIELD_ID: run_id,
        fx.FIELD_NAME: name,
        FIELD_NODE_ID: f"WFR_kwLOA{run_id}",
        FIELD_HEAD_BRANCH: branch,
        fx.FIELD_HEAD_SHA: fx.HEAD_SHA,
        FIELD_DISPLAY_TITLE: RUN_TITLE,
        FIELD_RUN_NUMBER: run_id - RUN_NUMBER_OFFSET,
        fx.FIELD_EVENT: event,
        fx.FIELD_STATUS: status,
        fx.FIELD_CONCLUSION: conclusion,
        FIELD_WORKFLOW_ID: WORKFLOW_CI_ID,
        fx.FIELD_HTML_URL: run_url(run_id=run_id),
        FIELD_CREATED_AT: RUN_CREATED_AT,
        FIELD_UPDATED_AT: RUN_UPDATED_AT,
        fx.FIELD_RUN_ATTEMPT: FIRST_ATTEMPT,
    }


def run_row(*, item: Mapping[str, Any], status: str) -> Dict[str, Any]:
    """D8's row of ``item`` by D5's map, ``status`` the vocabulary name it prints."""
    return {
        KEY_ID: item[fx.FIELD_ID],
        KEY_WORKFLOW: item[fx.FIELD_NAME],
        KEY_BRANCH: item[FIELD_HEAD_BRANCH],
        KEY_HEAD_SHA: item[fx.FIELD_HEAD_SHA],
        KEY_EVENT: item[fx.FIELD_EVENT],
        KEY_STATUS: status,
        KEY_CREATED_AT: item[FIELD_CREATED_AT],
        KEY_URL: item[fx.FIELD_HTML_URL],
    }


def runs_document(*, rows: Sequence[Mapping[str, Any]] = (), cut: Optional[str] = None) -> Dict[str, Any]:
    """``ci runs``' document (D8)."""
    return {KEY_RUNS: list(rows), KEY_CUT: cut}


def runs_listing(
    *, items: Sequence[Mapping[str, Any]], query: Optional[Mapping[str, Any]] = None, path: str = fx.RUNS_PATH
) -> Any:
    """``items`` as a paged runs listing on ``path`` for a request whose query, paging aside, is ``query``."""
    return fx.ListRouteSpec(url=path, items=tuple(items), query=dict(query or {}), item_key=fx.FIELD_WORKFLOW_RUNS)


def workflow_runs_path(*, workflow: str) -> str:
    """The path of ``actions/list-workflow-runs`` for the ``workflow_id`` ``workflow``, as given."""
    return f"{fx.WORKFLOWS_PATH}/{workflow}/runs"


def runs_get(*, query: Mapping[str, Any], path: str = fx.RUNS_PATH) -> Get:
    """The ``GET`` of a runs listing on ``path`` with ``query``."""
    return get_of(url=path, query=query)


#: ``actions/list-repo-workflows``: the repository's two workflows on one page (``CI`` at ``ci.yml``, ``Release``).
WORKFLOWS_LISTING = fx.ListRouteSpec(url=fx.WORKFLOWS_PATH, items=fx.WORKFLOWS, item_key=fx.FIELD_WORKFLOWS)
WORKFLOWS_GET = get_of(url=fx.WORKFLOWS_PATH, query={fx.QUERY_PER_PAGE: LARGEST_PAGE})
WORKFLOWS_SECOND_PAGE_GET = get_of(
    url=fx.WORKFLOWS_PATH, query={fx.QUERY_PER_PAGE: LARGEST_PAGE, fx.QUERY_PAGE: SECOND_PAGE}
)
CI_WORKFLOW, RELEASE_WORKFLOW = fx.WORKFLOWS


def _workflows_over_two_pages() -> Tuple[Any, ...]:
    """``Release`` on the first page of the workflows, with a ``link`` to the second, which holds ``CI``."""
    second_page = urlencode(query={fx.QUERY_PER_PAGE: LARGEST_PAGE, fx.QUERY_PAGE: SECOND_PAGE})
    next_url = f"{fx.API_ORIGIN}{fx.WORKFLOWS_PATH}?{second_page}"
    return (
        fx.StaticRouteSpec(
            method=fx.METHOD_GET,
            url=fx.WORKFLOWS_PATH,
            query={fx.QUERY_PER_PAGE: LARGEST_PAGE},
            replies=(
                fx.Reply(
                    body={fx.FIELD_TOTAL_COUNT: 2, fx.FIELD_WORKFLOWS: [RELEASE_WORKFLOW]},
                    headers={fx.HEADER_LINK: f'<{next_url}>; rel="next"'},
                ),
            ),
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_GET,
            url=fx.WORKFLOWS_PATH,
            query={fx.QUERY_PER_PAGE: LARGEST_PAGE, fx.QUERY_PAGE: SECOND_PAGE},
            replies=(fx.Reply(body={fx.FIELD_TOTAL_COUNT: 2, fx.FIELD_WORKFLOWS: [CI_WORKFLOW]}),),
        ),
    )


NEWEST_RUN = run_item(run_id=RUN_NEWEST)
OLDER_RUN = run_item(run_id=RUN_OLDER)
OLDEST_RUN = run_item(run_id=RUN_OLDEST)
NEWEST_ROW = run_row(item=NEWEST_RUN, status=STATUS_SUCCESS)
OLDER_ROW = run_row(item=OLDER_RUN, status=STATUS_SUCCESS)

# AC-1.2: more runs than two pages of 100 hold, their ids in neither ascending nor descending order.
MANY_RUNS_SIZE = 250
MANY_RUNS_FIRST_ID = 5000
MANY_RUNS_STEP = 37  # coprime with 250: the ids are 5000 to 5249, each once, in the order 5000, 5037, 5074, ...
MANY_RUNS = tuple(
    run_item(run_id=MANY_RUNS_FIRST_ID + (index * MANY_RUNS_STEP) % MANY_RUNS_SIZE) for index in range(MANY_RUNS_SIZE)
)
LIMIT_ON_THE_SECOND_PAGE = 150
SMALL_LIMIT = 2


# ---- the jobs and their logs ----------------------------------------------------------------------------------------


def jobs_path(*, run_id: int) -> str:
    """The path of ``actions/list-jobs-for-workflow-run`` for ``run_id``."""
    return f"{fx.RUNS_PATH}/{run_id}/jobs"


def jobs_get(*, run_id: int) -> Get:
    """D6 step 2's first page of the run's jobs: ``filter=latest``, ``per_page=100``."""
    return get_of(
        url=jobs_path(run_id=run_id), query={QUERY_FILTER: JOBS_FILTER_LATEST, fx.QUERY_PER_PAGE: LARGEST_PAGE}
    )


def completed_job(
    *, job_id: int, name: str, conclusion: str, steps: Sequence[Mapping[str, Any]] = ()
) -> Dict[str, Any]:
    """A completed job of a run's latest attempt, as the jobs listing answers it."""
    return dict(
        fx.job_entry(
            job_id=job_id,
            name=name,
            outcome=(fx.RUN_COMPLETED, conclusion),
            completed_at=JOB_COMPLETED_AT,
            steps=steps,
        )
    )


def timed_step(*, number: int, name: str, conclusion: str, started_at: str, completed_at: str) -> Dict[str, Any]:
    """A step of a job as the jobs listing answers it (docs.github.com "List jobs for a workflow run")."""
    return {
        fx.FIELD_NAME: name,
        fx.FIELD_STATUS: fx.RUN_COMPLETED,
        fx.FIELD_CONCLUSION: conclusion,
        fx.FIELD_NUMBER: number,
        fx.FIELD_STARTED_AT: started_at,
        fx.FIELD_COMPLETED_AT: completed_at,
    }


def timed_log(*, texts: Sequence[str]) -> str:
    """A GitHub job log of ``texts``, one line each after a timestamp and one space, each line LF-ended; each line's
    normalised text (D7) is its text."""
    return "".join(f"{LOG_LINE_PREFIX.format(second=index + 1)}{text}{LF}" for index, text in enumerate(texts))


@dataclass(frozen=True)
class JobLog(ABC):
    """A job of a run and how its log answers: the routes it adds to the fake host and the requests a read sends."""

    job: Mapping[str, Any]

    @property
    def job_id(self) -> int:
        """The job's id."""
        return int(self.job[fx.FIELD_ID])

    def logs_get(self) -> Get:
        """The ``GET`` of the job's logs record (``actions/download-job-logs-for-workflow-run``)."""
        return get_of(url=f"{fx.JOBS_PATH}/{self.job_id}/logs")

    @abstractmethod
    def routes(self) -> Tuple[Any, ...]:
        """The routes that answer the job's log."""

    @abstractmethod
    def gets(self) -> Tuple[Get, ...]:
        """The requests one read of the job's log sends, in order."""


@dataclass(frozen=True)
class ReadableJobLog(JobLog):
    """A job whose logs record answers ``302`` to a storage host that serves ``log`` to a request without the
    credential (``job_log_routes``)."""

    log: str

    def routes(self) -> Tuple[Any, ...]:
        """The logs record's redirect and the storage host's answer."""
        return tuple(fx.job_log_routes(job_id=self.job_id, log=self.log.encode(encoding=LOG_ENCODING)))

    def gets(self) -> Tuple[Get, ...]:
        """The logs record, then the storage URL its ``302`` names (the storage route's own URL)."""
        storage = self.routes()[STORAGE_ROUTE]
        return self.logs_get(), get_of(url=storage.url)


@dataclass(frozen=True)
class UnreadableJobLog(JobLog):
    """A job whose logs record answers 404."""

    def routes(self) -> Tuple[Any, ...]:
        """The logs record's 404."""
        return (
            fx.StaticRouteSpec(method=fx.METHOD_GET, url=f"{fx.JOBS_PATH}/{self.job_id}/logs", replies=(fx.NOT_FOUND,)),
        )

    def gets(self) -> Tuple[Get, ...]:
        """The logs record alone."""
        return (self.logs_get(),)

    def entry(self, *, run_id: int) -> Dict[str, Any]:
        """The job's ``unretrievable`` entry (D8)."""
        url = f"{fx.API_ORIGIN}{fx.JOBS_PATH}/{self.job_id}/logs"
        return {
            KEY_RUN_ID: run_id,
            KEY_JOB_ID: self.job_id,
            KEY_JOB: self.job[fx.FIELD_NAME],
            KEY_HTTP_STATUS: HTTP_NOT_FOUND,
            KEY_MESSAGE: NOT_FOUND_MESSAGE.format(url=url),
        }


@dataclass(frozen=True)
class NoResponse:
    """A storage host's answer that never comes: a route's reply (``Route.reply_to`` hands it back and the fake calls
    its ``response``) that raises ``error`` instead, as ``http.client`` raises a connection reset or a short body
    while urllib reads the answer, before any HTTP status is read."""

    error: Exception

    def response(self, *, url: str) -> Any:
        """Raise ``error``: the request for ``url`` was recorded and routed, and no response exists."""
        del url  # no response is built for it
        raise self.error


@dataclass(frozen=True)
class DroppedJobLog(JobLog):
    """A job whose logs record answers ``302`` to the storage host, where the download raises ``error``
    (``NoResponse``), so the read has no HTTP status; ``message`` is the error's text, the test's own literal."""

    error: Exception
    message: str

    def routes(self) -> Tuple[Any, ...]:
        """The logs record's redirect (``job_log_routes``), then the storage URL it names, answered by raising."""
        record, storage = fx.job_log_routes(job_id=self.job_id, log=b"")
        dropped = fx.UncredentialedRouteSpec(
            method=fx.METHOD_GET, url=storage.url, replies=(NoResponse(error=self.error),)
        )
        return record, dropped

    def gets(self) -> Tuple[Get, ...]:
        """The logs record, then the storage URL its ``302`` names, whose request fails."""
        storage = self.routes()[STORAGE_ROUTE]
        return self.logs_get(), get_of(url=storage.url)

    def entry(self, *, run_id: int) -> Dict[str, Any]:
        """The job's ``unretrievable`` entry (D8): ``http_status`` null, since no response came."""
        return {
            KEY_RUN_ID: run_id,
            KEY_JOB_ID: self.job_id,
            KEY_JOB: self.job[fx.FIELD_NAME],
            KEY_HTTP_STATUS: None,
            KEY_MESSAGE: self.message,
        }


def jobs_routes(*, run_id: int, logs: Sequence[JobLog]) -> Tuple[Any, ...]:
    """The run's jobs on one page, in ``logs``' order, and each job's log routes."""
    listing = fx.ListRouteSpec(
        url=jobs_path(run_id=run_id),
        items=tuple(log.job for log in logs),
        query={QUERY_FILTER: JOBS_FILTER_LATEST},
        item_key=fx.FIELD_JOBS,
    )
    return (listing, *(route for log in logs for route in log.routes()))


def hit(
    *,
    run_id: int,
    log: JobLog,
    line: int,
    text: str,
    step: Optional[str] = None,
    before: Sequence[str] = (),
    after: Sequence[str] = (),
) -> Dict[str, Any]:
    """One hit (D8)."""
    return {
        KEY_RUN_ID: run_id,
        KEY_JOB_ID: log.job_id,
        KEY_JOB: log.job[fx.FIELD_NAME],
        KEY_STEP: step,
        KEY_LINE: line,
        KEY_TEXT: text,
        KEY_BEFORE: list(before),
        KEY_AFTER: list(after),
    }


def grep_document(
    *,
    hits: Sequence[Mapping[str, Any]] = (),
    unretrievable: Sequence[Mapping[str, Any]] = (),
    cut: Sequence[str] = (),
) -> Dict[str, Any]:
    """``ci grep``'s document (D8)."""
    return {KEY_HITS: list(hits), KEY_UNRETRIEVABLE: list(unretrievable), KEY_CUT: list(cut)}


LINT_TEXTS = ("ruff check src", "needle in the lint log", "All checks passed!")
TESTS_TEXTS = (
    "python scripts/run_tests.py",
    "FAILED test_wrapper.py::test_ci - needle not found",
    "1 failed, 46 passed",
)
BUILD_TEXTS = ("python -m build", "Successfully built the wheel")
TWICE_TEXTS = ("needle one", "between the two", "needle two")
NEWEST_TESTS_TEXTS = ("needle first in run 4250", "between", "needle second in run 4250")
NEWEST_BUILD_TEXTS = ("needle in the build of run 4250",)
CANCELLED_TEXTS = ("needle in the cancelled job",)
TIMED_OUT_TEXTS = ("needle in the timed-out job",)
SKIPPED_TEXTS = ("needle in the skipped job",)

LINT = ReadableJobLog(
    job=completed_job(job_id=92568369801, name="verify (lint)", conclusion=STATUS_SUCCESS),
    log=timed_log(texts=LINT_TEXTS),
)
TESTS = ReadableJobLog(
    job=completed_job(job_id=92568369802, name="verify (tests)", conclusion=STATUS_FAILURE),
    log=timed_log(texts=TESTS_TEXTS),
)
BUILD = ReadableJobLog(
    job=completed_job(job_id=92568369803, name="build", conclusion=STATUS_SUCCESS), log=timed_log(texts=BUILD_TEXTS)
)
TWICE = ReadableJobLog(
    job=completed_job(job_id=92568369804, name="integration", conclusion=STATUS_FAILURE),
    log=timed_log(texts=TWICE_TEXTS),
)
GONE = UnreadableJobLog(job=completed_job(job_id=92568369807, name="build (windows-latest)", conclusion=STATUS_FAILURE))
#: AC-4.5: a job whose storage download raises an ``OSError``, and one whose download raises an ``HTTPException``.
RESET = DroppedJobLog(
    job=completed_job(job_id=92568369814, name="build (macos-latest)", conclusion=STATUS_FAILURE),
    error=ConnectionResetError(CONNECTION_RESET_ERRNO, CONNECTION_RESET_REASON),  # positional: OSError has no keywords
    message=CONNECTION_RESET_MESSAGE,
)
SHORT_BODY = DroppedJobLog(
    job=completed_job(job_id=92568369815, name="build (ubuntu-latest)", conclusion=STATUS_FAILURE),
    error=http.client.IncompleteRead(partial=b"", expected=SHORT_BODY_EXPECTED_BYTES),
    message=SHORT_BODY_MESSAGE,
)
CANCELLED = ReadableJobLog(
    job=completed_job(job_id=92568369808, name="e2e", conclusion="cancelled"), log=timed_log(texts=CANCELLED_TEXTS)
)
TIMED_OUT = ReadableJobLog(
    job=completed_job(job_id=92568369809, name="deploy", conclusion="timed_out"), log=timed_log(texts=TIMED_OUT_TEXTS)
)
SKIPPED = ReadableJobLog(
    job=completed_job(job_id=92568369810, name="docs", conclusion="skipped"), log=timed_log(texts=SKIPPED_TEXTS)
)
NEWEST_BUILD = ReadableJobLog(
    job=completed_job(job_id=92568369811, name="build", conclusion=STATUS_SUCCESS),
    log=timed_log(texts=NEWEST_BUILD_TEXTS),
)
NEWEST_TESTS = ReadableJobLog(
    job=completed_job(job_id=92568369812, name="verify (tests)", conclusion=STATUS_SUCCESS),
    log=timed_log(texts=NEWEST_TESTS_TEXTS),
)

# AC-3.2, AC-3.4: a job with three timed steps and a log of CRLF lines, its first line after a byte-order mark. D7's
# attribution of each line: the step whose window holds the line's second (a step's last second included, so the
# failing step keeps its last line), the previous line's step for a line without a timestamp, and none for a line in
# the gap between two steps.
STEP_SET_UP = "Set up job"
STEP_RUN_TESTS = "Run python scripts/run_tests.py"
STEP_COMPLETE = "Complete job"
TIMED_STEPS = (
    timed_step(
        number=1,
        name=STEP_SET_UP,
        conclusion=STATUS_SUCCESS,
        started_at="2026-11-10T10:00:00Z",
        completed_at="2026-11-10T10:00:02Z",
    ),
    timed_step(
        number=2,
        name=STEP_RUN_TESTS,
        conclusion=STATUS_FAILURE,
        started_at="2026-11-10T10:00:05Z",
        completed_at="2026-11-10T10:04:00Z",
    ),
    timed_step(
        number=3,
        name=STEP_COMPLETE,
        conclusion=STATUS_SUCCESS,
        started_at="2026-11-10T10:04:01Z",
        completed_at="2026-11-10T10:04:02Z",
    ),
)
STEPPED_RAW_LINES = (
    "\ufeff2026-11-10T10:00:01.0000000Z Current runner version: '2.330.0'",
    "2026-11-10T10:00:01.9000000Z Runner error log: empty",
    "2026-11-10T10:00:03.5000000Z error: no step ran in this second",
    "2026-11-10T10:00:05.1000000Z ##[group]Run python scripts/run_tests.py",
    "2026-11-10T10:03:59.9000000Z \x1b[31mFAILED\x1b[0m test/test_x.py::test_y - error: boom",
    "E   AssertionError: an error line without a timestamp",
    "2026-11-10T10:04:00.1000000Z ##[error]Process completed with exit code 1.",
    "2026-11-10T10:04:01.2000000Z Cleaning up orphan processes",
)
#: Each line of ``STEPPED_RAW_LINES`` normalised (D7): the CR, the byte-order mark, the timestamp and the colour gone.
STEPPED_TEXTS = (
    "Current runner version: '2.330.0'",
    "Runner error log: empty",
    "error: no step ran in this second",
    "##[group]Run python scripts/run_tests.py",
    "FAILED test/test_x.py::test_y - error: boom",
    "E   AssertionError: an error line without a timestamp",
    "##[error]Process completed with exit code 1.",
    "Cleaning up orphan processes",
)
STEPPED = ReadableJobLog(
    job=completed_job(job_id=92568369805, name="verify (tests)", conclusion=STATUS_FAILURE, steps=TIMED_STEPS),
    log="".join(f"{line}{CRLF}" for line in STEPPED_RAW_LINES),
)

# AC-3.4: a job whose ``steps`` hold entries that are not objects (a ``null`` before and a string after) beside one
# timed step: D7 reads the timed step alone, so each line inside its window is that step's.
MIXED_STEPS_TEXTS = ("python scripts/run_tests.py", "FAILED test/test_x.py::test_y - error: boom")
MIXED_STEPS = ReadableJobLog(
    job={
        **completed_job(job_id=92568369813, name="verify (tests, py3.9)", conclusion=STATUS_FAILURE),
        fx.FIELD_STEPS: [
            None,
            timed_step(
                number=1,
                name=STEP_RUN_TESTS,
                conclusion=STATUS_FAILURE,
                started_at="2026-11-10T10:00:00Z",
                completed_at="2026-11-10T10:04:00Z",
            ),
            STEP_SET_UP,
        ],
    },
    log=timed_log(texts=MIXED_STEPS_TEXTS),
)

# AC-3.3: a log whose match is on its last line, which no LF ends.
LAST_LINE_RAW_LINES = (
    "2026-11-10T10:00:05.0000000Z ##[group]Run python scripts/run_tests.py",
    "2026-11-10T10:04:00.0000000Z 1 failed, 46 passed",
    "2026-11-10T10:04:00.1000000Z ##[error]Process completed with exit code 1.",
)
LAST_LINE = ReadableJobLog(
    job=completed_job(job_id=92568369806, name="verify (tests)", conclusion=STATUS_FAILURE),
    log=LF.join(LAST_LINE_RAW_LINES),
)


# ---------------------------------------------------------------------------------------------------------------------
# AC-1.1 to AC-1.5: ``ci runs``
# ---------------------------------------------------------------------------------------------------------------------


def _filter_case(*, slug: str, arguments: Sequence[str], query: Mapping[str, Any]) -> CiCase:
    """``ci runs`` with one run filter: one listing request, ``query`` beside ``per_page``, printing its one run."""
    return ci_case(
        criterion=AC_1_1,
        slug=slug,
        argv=(*RUNS, *arguments),
        exit_code=EXIT_OK,
        document=runs_document(rows=(NEWEST_ROW,)),
        routes=(runs_listing(items=(NEWEST_RUN,), query=query),),
        gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE, **query}),),
    )


def _workflow_case(*, slug: str, workflow: str, routes: Sequence[Any], workflow_gets: Sequence[Get]) -> CiCase:
    """``ci runs --workflow <workflow>``: every page of the workflows, then ``actions/list-workflow-runs`` with the
    value as given."""
    path = workflow_runs_path(workflow=workflow)
    return ci_case(
        criterion=AC_1_1,
        slug=slug,
        argv=(*RUNS, OPTION_WORKFLOW, workflow),
        exit_code=EXIT_OK,
        document=runs_document(rows=(NEWEST_ROW,)),
        routes=(*routes, runs_listing(items=(NEWEST_RUN,), path=path)),
        gets=(*workflow_gets, runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE}, path=path)),
    )


def _run_filter_cases() -> Tuple[CiCase, ...]:
    """AC-1.1: each run filter sent in the listing request, D3's forms of the created range, and every filter at
    once."""
    every_filter = {
        QUERY_BRANCH: fx.BRANCH_MAIN,
        QUERY_HEAD_SHA: fx.HEAD_SHA,
        QUERY_EVENT: EVENT_PUSH,
        QUERY_STATUS: STATUS_SUCCESS,
        QUERY_ACTOR: ACTOR_LOGIN,
        QUERY_CREATED: CREATED_EVERY_FILTER_SENT,
    }
    every_filter_path = workflow_runs_path(workflow=WORKFLOW_CI_FILE)
    return (
        _filter_case(slug="branch", arguments=(OPTION_BRANCH, fx.BRANCH_MAIN), query={QUERY_BRANCH: fx.BRANCH_MAIN}),
        _filter_case(slug="sha", arguments=(OPTION_SHA, fx.HEAD_SHA), query={QUERY_HEAD_SHA: fx.HEAD_SHA}),
        _filter_case(
            slug="event", arguments=(OPTION_EVENT, EVENT_PULL_REQUEST), query={QUERY_EVENT: EVENT_PULL_REQUEST}
        ),
        _filter_case(slug="status", arguments=(OPTION_STATUS, STATUS_FAILURE), query={QUERY_STATUS: STATUS_FAILURE}),
        _filter_case(slug="actor", arguments=(OPTION_ACTOR, ACTOR_LOGIN), query={QUERY_ACTOR: ACTOR_LOGIN}),
        _filter_case(
            slug="created-from-z",
            arguments=(OPTION_CREATED_FROM, CREATED_FROM_Z),
            query={QUERY_CREATED: CREATED_FROM_SENT},
        ),
        _filter_case(
            slug="created-to-a-date",
            arguments=(OPTION_CREATED_TO, CREATED_TO_DATE),
            query={QUERY_CREATED: CREATED_TO_DATE_SENT},
        ),
        _filter_case(
            slug="created-range-offset-and-no-offset",
            arguments=(OPTION_CREATED_FROM, CREATED_FROM_OFFSET, OPTION_CREATED_TO, CREATED_TO_NO_OFFSET),
            query={QUERY_CREATED: CREATED_RANGE_SENT},
        ),
        _workflow_case(
            slug="workflow-file-name",
            workflow=WORKFLOW_CI_FILE,
            routes=(WORKFLOWS_LISTING,),
            workflow_gets=(WORKFLOWS_GET,),
        ),
        _workflow_case(
            slug="workflow-id",
            workflow=str(WORKFLOW_CI_ID),
            routes=(WORKFLOWS_LISTING,),
            workflow_gets=(WORKFLOWS_GET,),
        ),
        _workflow_case(
            slug="workflow-on-the-second-page-of-workflows",
            workflow=WORKFLOW_CI_FILE,
            routes=_workflows_over_two_pages(),
            workflow_gets=(WORKFLOWS_GET, WORKFLOWS_SECOND_PAGE_GET),
        ),
        ci_case(
            criterion=AC_1_1,
            slug="every-filter",
            argv=(
                *RUNS,
                *(OPTION_WORKFLOW, WORKFLOW_CI_FILE, OPTION_BRANCH, fx.BRANCH_MAIN, OPTION_SHA, fx.HEAD_SHA),
                *(OPTION_EVENT, EVENT_PUSH, OPTION_STATUS, STATUS_SUCCESS, OPTION_ACTOR, ACTOR_LOGIN),
                *(OPTION_CREATED_FROM, CREATED_FROM_Z, OPTION_CREATED_TO, CREATED_TO_DATE, OPTION_LIMIT, "3"),
            ),
            exit_code=EXIT_OK,
            document=runs_document(rows=(NEWEST_ROW,)),
            routes=(WORKFLOWS_LISTING, runs_listing(items=(NEWEST_RUN,), query=every_filter, path=every_filter_path)),
            gets=(WORKFLOWS_GET, runs_get(query={fx.QUERY_PER_PAGE: 4, **every_filter}, path=every_filter_path)),
        ),
    )


def _paging_cases() -> Tuple[CiCase, ...]:
    """AC-1.2, AC-1.3: the listing is read page after page until it holds one run more than the limit, a later page
    never asked for; at most the limit printed, in the forge's order; the cut ``--limit`` exactly when the extra run
    is held."""
    first_page = runs_get(query={fx.QUERY_PER_PAGE: LARGEST_PAGE})
    second_page = runs_get(query={fx.QUERY_PER_PAGE: LARGEST_PAGE, fx.QUERY_PAGE: SECOND_PAGE})
    within_two_pages = MANY_RUNS[:LIMIT_ON_THE_SECOND_PAGE]
    three_runs = (NEWEST_RUN, OLDER_RUN, OLDEST_RUN)
    small_page = runs_get(query={fx.QUERY_PER_PAGE: SMALL_LIMIT + 1})
    return (
        ci_case(
            criterion=AC_1_2,
            slug="limit-met-on-the-second-page-a-third-never-read",
            argv=(*RUNS, OPTION_LIMIT, str(LIMIT_ON_THE_SECOND_PAGE)),
            exit_code=EXIT_OK,
            document=runs_document(
                rows=tuple(run_row(item=item, status=STATUS_SUCCESS) for item in within_two_pages), cut=CUT_LIMIT
            ),
            routes=(runs_listing(items=MANY_RUNS),),
            gets=(first_page, second_page),
        ),
        ci_case(
            criterion=AC_1_3,
            slug="one-run-more-than-the-limit",
            argv=(*RUNS, OPTION_LIMIT, str(SMALL_LIMIT)),
            exit_code=EXIT_OK,
            document=runs_document(rows=(NEWEST_ROW, OLDER_ROW), cut=CUT_LIMIT),
            routes=(runs_listing(items=three_runs),),
            gets=(small_page,),
        ),
        ci_case(
            criterion=AC_1_3,
            slug="exactly-the-limit",
            argv=(*RUNS, OPTION_LIMIT, str(SMALL_LIMIT)),
            exit_code=EXIT_OK,
            document=runs_document(rows=(NEWEST_ROW, OLDER_ROW)),
            routes=(runs_listing(items=three_runs[:SMALL_LIMIT]),),
            gets=(small_page,),
        ),
        ci_case(
            criterion=AC_1_3,
            slug="exactly-the-limit-over-two-pages",
            argv=(*RUNS, OPTION_LIMIT, str(LIMIT_ON_THE_SECOND_PAGE)),
            exit_code=EXIT_OK,
            document=runs_document(rows=tuple(run_row(item=item, status=STATUS_SUCCESS) for item in within_two_pages)),
            routes=(runs_listing(items=within_two_pages),),
            gets=(first_page, second_page),
        ),
    )


#: AC-1.4: a run of every field D5 maps, and a run still in progress of no workflow name and no branch.
PARTIAL_RUN = run_item(
    run_id=RUN_OLDER, status=STATUS_IN_PROGRESS, conclusion=None, event=EVENT_PULL_REQUEST, name=None, branch=None
)
FULL_ROW = {
    KEY_ID: 4250,
    KEY_WORKFLOW: "CI",
    KEY_BRANCH: "main",
    KEY_HEAD_SHA: "deadbeef" * 5,
    KEY_EVENT: "push",
    KEY_STATUS: "success",
    KEY_CREATED_AT: "2026-12-19T09:00:00Z",
    KEY_URL: "https://github.com/o/r/actions/runs/4250",
}
PARTIAL_ROW = {
    KEY_ID: 4242,
    KEY_WORKFLOW: None,
    KEY_BRANCH: None,
    KEY_HEAD_SHA: "deadbeef" * 5,
    KEY_EVENT: "pull_request",
    KEY_STATUS: "in_progress",
    KEY_CREATED_AT: "2026-12-19T09:00:00Z",
    KEY_URL: "https://github.com/o/r/actions/runs/4242",
}


def _row_cases() -> Tuple[CiCase, ...]:
    """AC-1.4: each row holds D8's eight keys, in order, by D5's map, and nothing else of the run."""
    return (
        ci_case(
            criterion=AC_1_4,
            slug="the-eight-keys-by-the-row-map",
            argv=(*RUNS,),
            exit_code=EXIT_OK,
            document=runs_document(rows=(FULL_ROW, PARTIAL_ROW)),
            routes=(runs_listing(items=(NEWEST_RUN, PARTIAL_RUN)),),
            gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE}),),
        ),
    )


def _no_match_cases() -> Tuple[CiCase, ...]:
    """AC-1.5: no run matches, the workflow filter naming no workflow included: an empty list, no cut, exit 0; a
    workflow none of ``actions/list-repo-workflows`` names (by id or file name) sends no runs request."""
    return (
        ci_case(
            criterion=AC_1_5,
            slug="no-run-on-the-branch",
            argv=(*RUNS, OPTION_BRANCH, BRANCH_GONE),
            exit_code=EXIT_OK,
            document=runs_document(),
            routes=(runs_listing(items=(), query={QUERY_BRANCH: BRANCH_GONE}),),
            gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE, QUERY_BRANCH: BRANCH_GONE}),),
        ),
        ci_case(
            criterion=AC_1_5,
            slug="workflow-file-of-no-workflow",
            argv=(*RUNS, OPTION_WORKFLOW, WORKFLOW_UNKNOWN_FILE),
            exit_code=EXIT_OK,
            document=runs_document(),
            routes=(
                WORKFLOWS_LISTING,
                runs_listing(items=(NEWEST_RUN,), path=workflow_runs_path(workflow=WORKFLOW_UNKNOWN_FILE)),
            ),
            gets=(WORKFLOWS_GET,),
        ),
        ci_case(
            criterion=AC_1_5,
            slug="workflow-name-is-neither-an-id-nor-a-file",
            argv=(*RUNS, OPTION_WORKFLOW, WORKFLOW_CI),
            exit_code=EXIT_OK,
            document=runs_document(),
            routes=(
                WORKFLOWS_LISTING,
                runs_listing(items=(NEWEST_RUN,), path=workflow_runs_path(workflow=WORKFLOW_CI)),
            ),
            gets=(WORKFLOWS_GET,),
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# AC-2.2 to AC-2.4: the vocabulary and the refusals
# ---------------------------------------------------------------------------------------------------------------------


def _printed_status_case(*, name: str) -> CiCase:
    """AC-2.2: a run carrying GitHub's value of the status ``name`` (a conclusion as ``completed`` with it, any other
    as ``status`` with no conclusion) prints ``name``."""
    if name in CONCLUSION_STATUS_NAMES:
        item = run_item(run_id=RUN_NEWEST, status=fx.RUN_COMPLETED, conclusion=name)
    else:
        item = run_item(run_id=RUN_NEWEST, status=name, conclusion=None)
    return ci_case(
        criterion=AC_2_2,
        slug=f"status-{name}",
        argv=(*RUNS,),
        exit_code=EXIT_OK,
        document=runs_document(rows=(run_row(item=item, status=name),)),
        routes=(runs_listing(items=(item,)),),
        gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE}),),
    )


def _printed_event_case(*, name: str) -> CiCase:
    """AC-2.2: a run carrying GitHub's value of the event ``name`` prints ``name``."""
    item = run_item(run_id=RUN_NEWEST, event=name)
    return ci_case(
        criterion=AC_2_2,
        slug=f"event-{name}",
        argv=(*RUNS,),
        exit_code=EXIT_OK,
        document=runs_document(rows=(run_row(item=item, status=STATUS_SUCCESS),)),
        routes=(runs_listing(items=(item,)),),
        gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE}),),
    )


def _printed_cases() -> Tuple[CiCase, ...]:
    """AC-2.2: every row of D3's two tables with a value on GitHub."""
    return (
        *(_printed_status_case(name=name) for name in (*GITHUB_STATUS_NAMES, *PRINTED_ONLY_STATUS_NAMES)),
        *(_printed_event_case(name=name) for name in GITHUB_EVENT_NAMES),
    )


def _sent_name_case(*, kind: str, option: str, query_name: str, name: str) -> CiCase:
    """AC-2.3: ``ci runs <option> <name>`` sends ``name``, GitHub's value of it, as ``query_name``."""
    return ci_case(
        criterion=AC_2_3,
        slug=f"{kind}-{name}-sent",
        argv=(*RUNS, option, name),
        exit_code=EXIT_OK,
        document=runs_document(),
        routes=(runs_listing(items=(), query={query_name: name}),),
        gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE, query_name: name}),),
    )


def _unsupported_name_case(*, kind: str, argv: Sequence[str], name: str) -> CiCase:
    """AC-2.3: a vocabulary name GitHub cannot express sends nothing and exits 5, one log record naming the name and
    the forge."""
    return ci_case(
        criterion=AC_2_3,
        slug=f"{argv[1]}-{kind}-{name}-unsupported",
        argv=argv,
        exit_code=EXIT_UNSUPPORTED,
        logged=(rf"(?<![\w-]){re.escape(pattern=name)}(?![\w-])", FORGE_NAMED),
    )


def _outside_case(*, kind: str, argv: Sequence[str], value: str) -> CiCase:
    """AC-2.3: a value outside the vocabulary sends nothing and exits 2."""
    return ci_case(criterion=AC_2_3, slug=f"{argv[1]}-{kind}-{value}-outside", argv=argv, exit_code=EXIT_USAGE)


def _vocabulary_cases() -> Tuple[CiCase, ...]:
    """AC-2.3, over every vocabulary name: sent as GitHub's value, or refused with exit 5 (on ``ci runs``, and once
    per option on ``ci grep``); and values outside the vocabulary refused with exit 2 on both verbs."""
    unsupported_statuses = (*PRINTED_ONLY_STATUS_NAMES, *GITLAB_ONLY_STATUS_NAMES)
    return (
        *(
            _sent_name_case(kind=QUERY_STATUS, option=OPTION_STATUS, query_name=QUERY_STATUS, name=name)
            for name in GITHUB_STATUS_NAMES
        ),
        *(
            _unsupported_name_case(kind=QUERY_STATUS, argv=(*RUNS, OPTION_STATUS, name), name=name)
            for name in unsupported_statuses
        ),
        *(
            _sent_name_case(kind=QUERY_EVENT, option=OPTION_EVENT, query_name=QUERY_EVENT, name=name)
            for name in GITHUB_EVENT_NAMES
        ),
        *(
            _unsupported_name_case(kind=QUERY_EVENT, argv=(*RUNS, OPTION_EVENT, name), name=name)
            for name in GITLAB_ONLY_EVENT_NAMES
        ),
        _unsupported_name_case(
            kind=QUERY_STATUS,
            argv=(*GREP, PATTERN_NEEDLE, OPTION_STATUS, PRINTED_ONLY_STATUS_NAMES[0]),
            name=PRINTED_ONLY_STATUS_NAMES[0],
        ),
        _unsupported_name_case(
            kind=QUERY_EVENT,
            argv=(*GREP, PATTERN_NEEDLE, OPTION_EVENT, GITLAB_ONLY_EVENT_NAMES[0]),
            name=GITLAB_ONLY_EVENT_NAMES[0],
        ),
        *(
            _outside_case(kind=QUERY_STATUS, argv=(*RUNS, OPTION_STATUS, value), value=value)
            for value in STATUS_OUTSIDE_THE_VOCABULARY
        ),
        *(
            _outside_case(kind=QUERY_EVENT, argv=(*RUNS, OPTION_EVENT, value), value=value)
            for value in EVENT_OUTSIDE_THE_VOCABULARY
        ),
        _outside_case(
            kind=QUERY_STATUS,
            argv=(*GREP, PATTERN_NEEDLE, OPTION_STATUS, STATUS_OUTSIDE_THE_VOCABULARY[0]),
            value=STATUS_OUTSIDE_THE_VOCABULARY[0],
        ),
        _outside_case(
            kind=QUERY_EVENT,
            argv=(*GREP, PATTERN_NEEDLE, OPTION_EVENT, EVENT_OUTSIDE_THE_VOCABULARY[1]),
            value=EVENT_OUTSIDE_THE_VOCABULARY[1],
        ),
    )


#: AC-2.4: argvs refused before any request, each with its slug.
USAGE_REFUSALS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("runs-unknown-option", (*RUNS, "--bogus")),
    ("grep-unknown-option", (*GREP, PATTERN_NEEDLE, "--bogus")),
    ("runs-created-from-a-word", (*RUNS, OPTION_CREATED_FROM, "yesterday")),
    ("runs-created-to-month-13", (*RUNS, OPTION_CREATED_TO, "2026-13-01")),
    ("grep-created-from-hour-25", (*GREP, PATTERN_NEEDLE, OPTION_CREATED_FROM, "2026-12-19T25:00:00")),
    ("runs-limit-zero", (*RUNS, OPTION_LIMIT, "0")),
    ("grep-max-runs-zero", (*GREP, PATTERN_NEEDLE, OPTION_MAX_RUNS, "0")),
    ("grep-max-jobs-zero", (*GREP, PATTERN_NEEDLE, OPTION_MAX_JOBS, "0")),
    ("grep-max-hits-zero", (*GREP, PATTERN_NEEDLE, OPTION_MAX_HITS, "0")),
    ("grep-max-bytes-zero", (*GREP, PATTERN_NEEDLE, OPTION_MAX_BYTES, "0")),
    ("grep-context-below-zero", (*GREP, PATTERN_NEEDLE, OPTION_CONTEXT, "-1")),
    ("grep-pattern-uncompilable", (*GREP, UNUSABLE_PATTERN)),
    ("grep-job-uncompilable", (*GREP, PATTERN_NEEDLE, OPTION_JOB, UNUSABLE_SET)),
    ("grep-step-uncompilable", (*GREP, PATTERN_NEEDLE, OPTION_STEP, UNUSABLE_REPEAT)),
    ("grep-run-id-with-a-branch", (*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_BRANCH, fx.BRANCH_MAIN)),
    ("grep-run-id-with-a-status", (*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_STATUS, STATUS_SUCCESS)),
)


def _refusal_cases() -> Tuple[CiCase, ...]:
    """AC-2.4: a malformed argument sends nothing and exits 2; a runs, workflows or jobs listing answering an error
    stops the verb: exit 1, nothing on standard output."""
    usage = tuple(
        ci_case(criterion=AC_2_4, slug=slug, argv=argv, exit_code=EXIT_USAGE) for slug, argv in USAGE_REFUSALS
    )
    return (
        *usage,
        ci_case(
            criterion=AC_2_4,
            slug="runs-listing-answers-404",
            argv=(*RUNS,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(fx.ListFailureRouteSpec(url=fx.RUNS_PATH, failure=fx.NOT_FOUND),),
            gets=(runs_get(query={fx.QUERY_PER_PAGE: RUNS_PER_PAGE}),),
        ),
        ci_case(
            criterion=AC_2_4,
            slug="workflows-listing-answers-404",
            argv=(*RUNS, OPTION_WORKFLOW, WORKFLOW_CI_FILE),
            exit_code=EXIT_HOST_FAILURE,
            routes=(
                fx.ListFailureRouteSpec(url=fx.WORKFLOWS_PATH, failure=fx.NOT_FOUND),
                runs_listing(items=(NEWEST_RUN,), path=workflow_runs_path(workflow=WORKFLOW_CI_FILE)),
            ),
            gets=(WORKFLOWS_GET,),
        ),
        ci_case(
            criterion=AC_2_4,
            slug="grep-runs-listing-answers-404",
            argv=(*GREP, PATTERN_NEEDLE),
            exit_code=EXIT_HOST_FAILURE,
            routes=(fx.ListFailureRouteSpec(url=fx.RUNS_PATH, failure=fx.NOT_FOUND),),
            gets=(runs_get(query={fx.QUERY_PER_PAGE: SEARCHED_RUNS_PER_PAGE}),),
        ),
        ci_case(
            criterion=AC_2_4,
            slug="grep-jobs-listing-answers-404",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
            exit_code=EXIT_HOST_FAILURE,
            routes=(
                fx.ListFailureRouteSpec(
                    url=jobs_path(run_id=RUN_OLDER), failure=fx.NOT_FOUND, query={QUERY_FILTER: JOBS_FILTER_LATEST}
                ),
                *LINT.routes(),
            ),
            gets=(jobs_get(run_id=RUN_OLDER),),
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# AC-3.1 to AC-3.5: ``ci grep``'s selection, scopes, fetch, hits and order
# ---------------------------------------------------------------------------------------------------------------------


def _selection_cases() -> Tuple[CiCase, ...]:
    """AC-3.1: the runs given by id are searched as given; with filters, the listing's selection; with neither, the
    newest run, from a listing of ``per_page=2`` whose second run meets ``--max-runs``."""
    return (
        ci_case(
            criterion=AC_3_1,
            slug="run-id-given",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
            exit_code=EXIT_OK,
            document=grep_document(hits=(hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(TESTS,)),
            gets=(jobs_get(run_id=RUN_OLDER), *TESTS.gets()),
        ),
        ci_case(
            criterion=AC_3_1,
            slug="the-listing-selection-of-the-filters",
            argv=(*GREP, PATTERN_NEEDLE, OPTION_BRANCH, fx.BRANCH_MAIN),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_NEWEST, log=NEWEST_BUILD, line=1, text=NEWEST_BUILD_TEXTS[0]),)
            ),
            routes=(
                runs_listing(items=(NEWEST_RUN,), query={QUERY_BRANCH: fx.BRANCH_MAIN}),
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_BUILD,)),
            ),
            gets=(
                runs_get(query={fx.QUERY_PER_PAGE: SEARCHED_RUNS_PER_PAGE, QUERY_BRANCH: fx.BRANCH_MAIN}),
                jobs_get(run_id=RUN_NEWEST),
                *NEWEST_BUILD.gets(),
            ),
        ),
        ci_case(
            criterion=AC_3_1,
            slug="the-newest-run-without-ids-or-filters",
            argv=(*GREP, PATTERN_NEEDLE),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_NEWEST, log=NEWEST_BUILD, line=1, text=NEWEST_BUILD_TEXTS[0]),),
                cut=(CUT_MAX_RUNS,),
            ),
            routes=(
                runs_listing(items=(NEWEST_RUN, OLDER_RUN)),
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_BUILD,)),
                *jobs_routes(run_id=RUN_OLDER, logs=(LINT,)),
            ),
            gets=(
                runs_get(query={fx.QUERY_PER_PAGE: SEARCHED_RUNS_PER_PAGE}),
                jobs_get(run_id=RUN_NEWEST),
                *NEWEST_BUILD.gets(),
            ),
        ),
    )


def _jobs_over_two_pages() -> Tuple[Any, ...]:
    """Run ``RUN_OLDER``'s jobs: ``LINT`` on the first page, with a ``link`` to the second, which holds ``TESTS``."""
    first_query = {QUERY_FILTER: JOBS_FILTER_LATEST, fx.QUERY_PER_PAGE: LARGEST_PAGE}
    second_query = {**first_query, fx.QUERY_PAGE: SECOND_PAGE}
    path = jobs_path(run_id=RUN_OLDER)
    next_url = f"{fx.API_ORIGIN}{path}?{urlencode(query=second_query)}"
    return (
        fx.StaticRouteSpec(
            method=fx.METHOD_GET,
            url=path,
            query=first_query,
            replies=(
                fx.Reply(
                    body={fx.FIELD_TOTAL_COUNT: 2, fx.FIELD_JOBS: [dict(LINT.job)]},
                    headers={fx.HEADER_LINK: f'<{next_url}>; rel="next"'},
                ),
            ),
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_GET,
            url=path,
            query=second_query,
            replies=(fx.Reply(body={fx.FIELD_TOTAL_COUNT: 2, fx.FIELD_JOBS: [dict(TESTS.job)]}),),
        ),
        *LINT.routes(),
        *TESTS.routes(),
    )


def _scope_cases() -> Tuple[CiCase, ...]:
    """AC-3.2: every job of every page searched; ``--job`` keeps the jobs whose name it matches, part of the name
    sufficing; ``--failed-only`` keeps the ``failure``, ``cancelled`` and ``timed_out`` jobs; ``--step`` keeps only the
    lines of a step whose name it matches, part of the name sufficing, never a line of no step."""
    second_jobs_page = get_of(
        url=jobs_path(run_id=RUN_OLDER),
        query={QUERY_FILTER: JOBS_FILTER_LATEST, fx.QUERY_PER_PAGE: LARGEST_PAGE, fx.QUERY_PAGE: SECOND_PAGE},
    )
    failed_only_jobs = (LINT, TESTS, CANCELLED, TIMED_OUT, SKIPPED)
    return (
        ci_case(
            criterion=AC_3_2,
            slug="jobs-over-two-pages-all-searched",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(
                    hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),
                    hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),
                )
            ),
            routes=_jobs_over_two_pages(),
            gets=(jobs_get(run_id=RUN_OLDER), second_jobs_page, *LINT.gets(), *TESTS.gets()),
        ),
        ci_case(
            criterion=AC_3_2,
            slug="job-scope-part-of-a-name",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_JOB, JOB_SCOPE_PART),
            exit_code=EXIT_OK,
            document=grep_document(hits=(hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT, TESTS, BUILD)),
            gets=(jobs_get(run_id=RUN_OLDER), *TESTS.gets()),
        ),
        ci_case(
            criterion=AC_3_2,
            slug="failed-only-keeps-failure-cancelled-timed-out",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_FAILED_ONLY),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(
                    hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),
                    hit(run_id=RUN_OLDER, log=CANCELLED, line=1, text=CANCELLED_TEXTS[0]),
                    hit(run_id=RUN_OLDER, log=TIMED_OUT, line=1, text=TIMED_OUT_TEXTS[0]),
                )
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=failed_only_jobs),
            gets=(jobs_get(run_id=RUN_OLDER), *TESTS.gets(), *CANCELLED.gets(), *TIMED_OUT.gets()),
        ),
        ci_case(
            criterion=AC_3_2,
            slug="step-scope-part-of-a-name",
            argv=(*GREP, PATTERN_ERROR, str(RUN_OLDER), OPTION_STEP, STEP_SCOPE_PART),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(
                    hit(run_id=RUN_OLDER, log=STEPPED, step=STEP_RUN_TESTS, line=5, text=STEPPED_TEXTS[4]),
                    hit(run_id=RUN_OLDER, log=STEPPED, step=STEP_RUN_TESTS, line=6, text=STEPPED_TEXTS[5]),
                    hit(run_id=RUN_OLDER, log=STEPPED, step=STEP_RUN_TESTS, line=7, text=STEPPED_TEXTS[6]),
                )
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(STEPPED,)),
            gets=(jobs_get(run_id=RUN_OLDER), *STEPPED.gets()),
        ),
    )


#: AC-3.3: the whole log from storage, its last line, which no LF ends, found with two lines of context before it.
LAST_LINE_FROM_STORAGE = ci_case(
    criterion=AC_3_3,
    slug="the-logs-record-then-storage-without-the-credential",
    argv=(*GREP, PATTERN_LAST_LINE, str(RUN_OLDER), OPTION_CONTEXT, "2"),
    exit_code=EXIT_OK,
    document=grep_document(
        hits=(
            hit(
                run_id=RUN_OLDER,
                log=LAST_LINE,
                line=3,
                text="##[error]Process completed with exit code 1.",
                before=("##[group]Run python scripts/run_tests.py", "1 failed, 46 passed"),
            ),
        )
    ),
    routes=jobs_routes(run_id=RUN_OLDER, logs=(LAST_LINE,)),
    gets=(jobs_get(run_id=RUN_OLDER), *LAST_LINE.gets()),
)

#: AC-3.4: each hit's run id, job id and name, step (``null`` for the line between two steps), line number from one,
#: normalised text, and one line of context either side.
HIT_FIELDS = ci_case(
    criterion=AC_3_4,
    slug="run-job-step-null-step-line-text-context",
    argv=(*GREP, PATTERN_ERROR, str(RUN_OLDER), OPTION_CONTEXT, "1"),
    exit_code=EXIT_OK,
    document=grep_document(
        hits=(
            hit(
                run_id=RUN_OLDER,
                log=STEPPED,
                step=STEP_SET_UP,
                line=2,
                text=STEPPED_TEXTS[1],
                before=(STEPPED_TEXTS[0],),
                after=(STEPPED_TEXTS[2],),
            ),
            hit(
                run_id=RUN_OLDER,
                log=STEPPED,
                step=None,
                line=3,
                text=STEPPED_TEXTS[2],
                before=(STEPPED_TEXTS[1],),
                after=(STEPPED_TEXTS[3],),
            ),
            hit(
                run_id=RUN_OLDER,
                log=STEPPED,
                step=STEP_RUN_TESTS,
                line=5,
                text=STEPPED_TEXTS[4],
                before=(STEPPED_TEXTS[3],),
                after=(STEPPED_TEXTS[5],),
            ),
            hit(
                run_id=RUN_OLDER,
                log=STEPPED,
                step=STEP_RUN_TESTS,
                line=6,
                text=STEPPED_TEXTS[5],
                before=(STEPPED_TEXTS[4],),
                after=(STEPPED_TEXTS[6],),
            ),
            hit(
                run_id=RUN_OLDER,
                log=STEPPED,
                step=STEP_RUN_TESTS,
                line=7,
                text=STEPPED_TEXTS[6],
                before=(STEPPED_TEXTS[5],),
                after=(STEPPED_TEXTS[7],),
            ),
        )
    ),
    routes=jobs_routes(run_id=RUN_OLDER, logs=(STEPPED,)),
    gets=(jobs_get(run_id=RUN_OLDER), *STEPPED.gets()),
)

#: AC-3.4: a ``steps`` list holding a ``null`` and a string beside one timed step: the entries that are not objects are
#: passed over, the line is attributed to the timed step and the hit prints its name.
HIT_OF_MIXED_STEPS = ci_case(
    criterion=AC_3_4,
    slug="non-object-steps-beside-a-timed-step",
    argv=(*GREP, PATTERN_ERROR, str(RUN_OLDER)),
    exit_code=EXIT_OK,
    document=grep_document(
        hits=(hit(run_id=RUN_OLDER, log=MIXED_STEPS, step=STEP_RUN_TESTS, line=2, text=MIXED_STEPS_TEXTS[1]),)
    ),
    routes=jobs_routes(run_id=RUN_OLDER, logs=(MIXED_STEPS,)),
    gets=(jobs_get(run_id=RUN_OLDER), *MIXED_STEPS.gets()),
)

#: AC-3.5: two runs given out of numeric order, each of two jobs listed in neither id nor name order (both
#: descending): the hits by run as given, by job as listed, by line.
HITS_IN_ORDER = ci_case(
    criterion=AC_3_5,
    slug="by-run-as-given-job-as-listed-line",
    argv=(*GREP, PATTERN_NEEDLE, str(RUN_NEWEST), str(RUN_OLDER), OPTION_MAX_RUNS, "2"),
    exit_code=EXIT_OK,
    document=grep_document(
        hits=(
            hit(run_id=RUN_NEWEST, log=NEWEST_TESTS, line=1, text=NEWEST_TESTS_TEXTS[0]),
            hit(run_id=RUN_NEWEST, log=NEWEST_TESTS, line=3, text=NEWEST_TESTS_TEXTS[2]),
            hit(run_id=RUN_NEWEST, log=NEWEST_BUILD, line=1, text=NEWEST_BUILD_TEXTS[0]),
            hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),
            hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),
        )
    ),
    routes=(
        *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_TESTS, NEWEST_BUILD)),
        *jobs_routes(run_id=RUN_OLDER, logs=(TESTS, LINT)),
    ),
    gets=(
        jobs_get(run_id=RUN_NEWEST),
        *NEWEST_TESTS.gets(),
        *NEWEST_BUILD.gets(),
        jobs_get(run_id=RUN_OLDER),
        *TESTS.gets(),
        *LINT.gets(),
    ),
)


# ---------------------------------------------------------------------------------------------------------------------
# AC-4.2 to AC-4.6: the bounds and the verdicts
# ---------------------------------------------------------------------------------------------------------------------


def _bound_cases() -> Tuple[CiCase, ...]:
    """AC-4.2: each bound stops the search where D6 step 5 says, later routes unrequested, the hits so far printed,
    the cut naming the bound; ``--max-runs`` sends no jobs request for a run past it; a bound met with no work left
    states no cut; bytes read equal to ``--max-bytes`` meet it; ``--max-runs`` and ``--max-hits`` both met give both,
    in that order."""
    lint_log_size = str(len(LINT.log.encode(encoding=LOG_ENCODING)))
    return (
        ci_case(
            criterion=AC_4_2,
            slug="max-runs-of-the-run-ids",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_NEWEST), str(RUN_OLDER)),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(
                    hit(run_id=RUN_NEWEST, log=NEWEST_TESTS, line=1, text=NEWEST_TESTS_TEXTS[0]),
                    hit(run_id=RUN_NEWEST, log=NEWEST_TESTS, line=3, text=NEWEST_TESTS_TEXTS[2]),
                    hit(run_id=RUN_NEWEST, log=NEWEST_BUILD, line=1, text=NEWEST_BUILD_TEXTS[0]),
                ),
                cut=(CUT_MAX_RUNS,),
            ),
            routes=(
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_TESTS, NEWEST_BUILD)),
                *jobs_routes(run_id=RUN_OLDER, logs=(TESTS, LINT)),
            ),
            gets=(jobs_get(run_id=RUN_NEWEST), *NEWEST_TESTS.gets(), *NEWEST_BUILD.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-runs-of-the-listing-a-second-page-never-read",
            argv=(*GREP, PATTERN_NEEDLE, OPTION_EVENT, EVENT_PUSH),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_NEWEST, log=NEWEST_BUILD, line=1, text=NEWEST_BUILD_TEXTS[0]),),
                cut=(CUT_MAX_RUNS,),
            ),
            routes=(
                runs_listing(items=(NEWEST_RUN, OLDER_RUN, OLDEST_RUN), query={QUERY_EVENT: EVENT_PUSH}),
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_BUILD,)),
                *jobs_routes(run_id=RUN_OLDER, logs=(LINT,)),
            ),
            gets=(
                runs_get(query={fx.QUERY_PER_PAGE: SEARCHED_RUNS_PER_PAGE, QUERY_EVENT: EVENT_PUSH}),
                jobs_get(run_id=RUN_NEWEST),
                *NEWEST_BUILD.gets(),
            ),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-jobs",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_JOBS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),), cut=(CUT_MAX_JOBS,)
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT, TESTS)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-jobs-met-with-no-job-left",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_JOBS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT,)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-hits-before-the-next-log",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_HITS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),), cut=(CUT_MAX_HITS,)
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT, TESTS)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-hits-inside-a-log",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_HITS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=TWICE, line=1, text=TWICE_TEXTS[0]),), cut=(CUT_MAX_HITS,)
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(TWICE,)),
            gets=(jobs_get(run_id=RUN_OLDER), *TWICE.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-hits-met-with-no-line-or-log-left",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_HITS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT,)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-bytes-after-a-log-read-whole",
            argv=(*GREP, PATTERN_ALL_CHECKS, str(RUN_OLDER), OPTION_MAX_BYTES, FEW_BYTES),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=3, text=LINT_TEXTS[2]),), cut=(CUT_MAX_BYTES,)
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT, TESTS)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-bytes-met-by-a-log-of-exactly-that-many-bytes",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_BYTES, lint_log_size),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),), cut=(CUT_MAX_BYTES,)
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(LINT, TESTS)),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_2,
            slug="max-runs-and-max-hits",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_NEWEST), str(RUN_OLDER), OPTION_MAX_HITS, "1"),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_NEWEST, log=NEWEST_TESTS, line=1, text=NEWEST_TESTS_TEXTS[0]),),
                cut=(CUT_MAX_RUNS, CUT_MAX_HITS),
            ),
            routes=(
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_TESTS, NEWEST_BUILD)),
                *jobs_routes(run_id=RUN_OLDER, logs=(TESTS, LINT)),
            ),
            gets=(jobs_get(run_id=RUN_NEWEST), *NEWEST_TESTS.gets()),
        ),
    )


def _verdict_cases() -> Tuple[CiCase, ...]:
    """AC-4.3 to AC-4.6: exit 0 for a hit with every log read, 10 for no hit, 1 when a log cannot be read (the other
    jobs searched, the job named in ``unretrievable``: its 404, or ``http_status`` null and the error's text when the
    download raised an ``OSError`` or an ``http.client.HTTPException`` with no response) whether or not a hit was
    printed; a cut keeps each of them."""
    with_a_gone_log = (LINT, GONE, TESTS)
    lint_and_build = (LINT, BUILD)
    return (
        ci_case(
            criterion=AC_4_3,
            slug="one-hit-every-log-read",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
            exit_code=EXIT_OK,
            document=grep_document(hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=lint_and_build),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets(), *BUILD.gets()),
        ),
        ci_case(
            criterion=AC_4_4,
            slug="no-hit-every-log-read",
            argv=(*GREP, PATTERN_ABSENT, str(RUN_OLDER)),
            exit_code=EXIT_NO_HIT,
            document=grep_document(),
            routes=jobs_routes(run_id=RUN_OLDER, logs=lint_and_build),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets(), *BUILD.gets()),
        ),
        ci_case(
            criterion=AC_4_5,
            slug="a-404-log-between-two-read-ones",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
            exit_code=EXIT_HOST_FAILURE,
            document=grep_document(
                hits=(
                    hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),
                    hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),
                ),
                unretrievable=(GONE.entry(run_id=RUN_OLDER),),
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=with_a_gone_log),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets(), *GONE.gets(), *TESTS.gets()),
        ),
        ci_case(
            criterion=AC_4_5,
            slug="a-404-log-and-no-hit",
            argv=(*GREP, PATTERN_ABSENT, str(RUN_OLDER)),
            exit_code=EXIT_HOST_FAILURE,
            document=grep_document(unretrievable=(GONE.entry(run_id=RUN_OLDER),)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=with_a_gone_log),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets(), *GONE.gets(), *TESTS.gets()),
        ),
        *(
            ci_case(
                criterion=AC_4_5,
                slug=f"the-first-log-raises-{slug}-with-no-response",
                argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER)),
                exit_code=EXIT_HOST_FAILURE,
                document=grep_document(
                    hits=(hit(run_id=RUN_OLDER, log=TESTS, line=2, text=TESTS_TEXTS[1]),),
                    unretrievable=(dropped.entry(run_id=RUN_OLDER),),
                ),
                routes=jobs_routes(run_id=RUN_OLDER, logs=(dropped, TESTS)),
                gets=(jobs_get(run_id=RUN_OLDER), *dropped.gets(), *TESTS.gets()),
            )
            for slug, dropped in (("an-os-error", RESET), ("an-http-exception", SHORT_BODY))
        ),
        ci_case(
            criterion=AC_4_6,
            slug="a-hit-and-max-runs",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), str(RUN_NEWEST)),
            exit_code=EXIT_OK,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),), cut=(CUT_MAX_RUNS,)
            ),
            routes=(
                *jobs_routes(run_id=RUN_OLDER, logs=(LINT,)),
                *jobs_routes(run_id=RUN_NEWEST, logs=(NEWEST_BUILD,)),
            ),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_6,
            slug="no-hit-and-max-jobs",
            argv=(*GREP, PATTERN_ABSENT, str(RUN_OLDER), OPTION_MAX_JOBS, "1"),
            exit_code=EXIT_NO_HIT,
            document=grep_document(cut=(CUT_MAX_JOBS,)),
            routes=jobs_routes(run_id=RUN_OLDER, logs=lint_and_build),
            gets=(jobs_get(run_id=RUN_OLDER), *LINT.gets()),
        ),
        ci_case(
            criterion=AC_4_6,
            slug="a-404-log-and-max-jobs",
            argv=(*GREP, PATTERN_NEEDLE, str(RUN_OLDER), OPTION_MAX_JOBS, "2"),
            exit_code=EXIT_HOST_FAILURE,
            document=grep_document(
                hits=(hit(run_id=RUN_OLDER, log=LINT, line=2, text=LINT_TEXTS[1]),),
                unretrievable=(GONE.entry(run_id=RUN_OLDER),),
                cut=(CUT_MAX_JOBS,),
            ),
            routes=jobs_routes(run_id=RUN_OLDER, logs=(GONE, LINT, TESTS)),
            gets=(jobs_get(run_id=RUN_OLDER), *GONE.gets(), *LINT.gets()),
        ),
    )


#: Every row of this suite, each run through ``main`` on the fake host.
CI_CASES: Tuple[CiCase, ...] = (
    *_run_filter_cases(),
    *_paging_cases(),
    *_row_cases(),
    *_no_match_cases(),
    *_printed_cases(),
    *_vocabulary_cases(),
    *_refusal_cases(),
    *_selection_cases(),
    *_scope_cases(),
    LAST_LINE_FROM_STORAGE,
    HIT_FIELDS,
    HIT_OF_MIXED_STEPS,
    HITS_IN_ORDER,
    *_bound_cases(),
    *_verdict_cases(),
)


def rows_of(*, criteria: Sequence[str]) -> Tuple[CiCase, ...]:
    """The rows of ``CI_CASES`` of ``criteria``; none is an error at collection, never an empty parameter set that
    pytest would skip."""
    rows = tuple(case for case in CI_CASES if case.criterion in criteria)
    assert rows, f"CI_CASES holds no row of {list(criteria)}"
    return rows


# ---------------------------------------------------------------------------------------------------------------------
# Running a row
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Ran:
    """What one run of a row produced: its exit code, its standard output and error, and the fake host."""

    exit_code: int
    stdout: str
    stderr: str
    host: Any

    @property
    def requests(self) -> Tuple[Any, ...]:
        """Every request the host received, in order."""
        return tuple(self.host.requests)


def run_case(*, case: CiCase, root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Ran:
    """Run ``case.argv`` through the product entry script's ``main(argv=...)`` in the fixture project under ``root``,
    against a fresh fake host holding ``case.routes``; a ``SystemExit`` gives its code."""
    host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=monkeypatch, routes=case.routes)
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    try:
        exit_code = wrapper.main(argv=list(case.argv))
    except SystemExit as exc:
        exit_code = fx.exit_code_of(exc=exc)
    captured = capsys.readouterr()
    return Ran(exit_code=int(exit_code), stdout=str(captured.out), stderr=str(captured.err), host=host)


def judge(*, case: CiCase, root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Ran:
    """Run ``case`` (``run_case``) and fail unless it exits ``case.exit_code``, a code of the exit table, writes
    ``case.stdout`` exactly, sends exactly ``case.gets`` in order, and every request was routed."""
    ran = run_case(case=case, root=root, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == case.exit_code, (
        f"{case.name}: exit {ran.exit_code}, not {case.exit_code}; stdout {ran.stdout!r}; stderr {ran.stderr!r}"
    )
    assert ran.exit_code in EXIT_TABLE, f"{case.name}: exit {ran.exit_code} is outside the exit table {EXIT_TABLE}"
    assert ran.stdout == case.stdout, f"{case.name}: the standard output is not the expected document"
    sent = sent_of(requests=ran.requests)
    expected = [(fx.METHOD_GET, get) for get in case.gets]
    assert sent == expected, f"{case.name}: the requests sent were {[request.url for request in ran.requests]}"
    ran.host.assert_every_request_routed()
    return ran


def assert_logged(*, case: CiCase, records: Sequence[logging.LogRecord]) -> None:
    """Fail unless one log record matches every pattern of ``case.logged``."""
    messages = [record.getMessage() for record in records]
    patterns = [re.compile(pattern=pattern) for pattern in case.logged]
    assert any(all(pattern.search(string=message) for pattern in patterns) for message in messages), (
        f"{case.name}: no log record matches every one of {list(case.logged)}: {messages}"
    )


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_1,)), ids=case_name)
def test_runs_sends_each_run_filter(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.1 (D3, D5): ``ci runs`` sends each run filter given in the listing request: ``branch``, ``head_sha``,
    ``event``, ``status``, ``actor`` and one ``created`` value (``>=``, ``<=`` or ``..``, each end a UTC instant to the
    second), with ``per_page`` the limit plus one; with ``--workflow``, every page of ``actions/list-repo-workflows``
    first, the value matched by id or file name, then ``actions/list-workflow-runs`` with the value as given."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_2, AC_1_3)), ids=case_name)
def test_runs_reads_pages_up_to_the_extra_run(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.2, AC-1.3 (D5): the listing is read page after page until it holds one run more than ``--limit`` or the
    forge has no further page; the later page is never requested; at most ``--limit`` rows, in the forge's order;
    ``"cut": "--limit"`` when the extra run is held, ``null`` when the forge holds no more."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_4,)), ids=case_name)
def test_runs_prints_each_run_by_the_row_map(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.4 (D5, D8): each row holds ``id``, ``workflow``, ``branch``, ``head_sha``, ``event``, ``status``,
    ``created_at`` and ``url``, in that order, from the run's ``id``, ``name``, ``head_branch``, ``head_sha``,
    ``event``, status (D3), ``created_at`` and ``html_url``; a missing name or branch is ``null``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_5,)), ids=case_name)
def test_runs_without_a_match_prints_an_empty_list(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.5 (D5): no matching run prints ``{"runs": [], "cut": null}`` and exits 0; a ``--workflow`` that names no
    workflow of ``actions/list-repo-workflows`` by id or file name sends no runs request."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_2,)), ids=case_name)
def test_a_github_value_prints_its_vocabulary_name(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2 (D3): every row of D3's two tables with a GitHub value: a run carrying it (a conclusion as ``completed``
    with that conclusion, ``startup_failure`` included; any other status as ``status`` with no conclusion; an event as
    ``event``) prints the vocabulary name in ``status`` or ``event``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_3,)), ids=case_name)
def test_a_vocabulary_name_is_sent_or_refused(
    case: CiCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3 (D3, D4): a vocabulary name with a GitHub value is sent as it; a name GitHub cannot express sends
    nothing, exits 5, and one log record names it and the forge; a value outside the vocabulary sends nothing and
    exits 2."""
    caplog.set_level(level=logging.DEBUG)
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    if case.logged:
        assert_logged(case=case, records=caplog.records)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_4,)), ids=case_name)
def test_a_refusal_or_a_failed_listing_exits_by_the_table(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (D4, D5, D6 step 6): an unknown option, a created time ``fromisoformat`` rejects, a limit or bound of 0, a
    ``--context`` below 0, an uncompilable pattern, ``--job`` or ``--step``, and run ids with a run filter send nothing
    and exit 2; a runs, workflows or jobs listing answering 404 exits 1 with nothing on standard output; every exit
    code is in the exit table."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_1,)), ids=case_name)
def test_grep_searches_the_selected_runs(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1 (D6 step 1): the run ids given are searched, no run read; with run filters, the runs D5's listing
    selects (``per_page`` ``--max-runs`` plus one); with neither, the newest run."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_2,)), ids=case_name)
def test_grep_scopes_the_jobs_and_steps(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2 (D6 steps 2 and 4, D7): every page of the run's jobs (``filter=latest``, ``per_page=100``) is read before
    any log, every job searched in listed order; ``--job`` and ``--step`` keep what their pattern finds in part of a
    name; ``--failed-only`` keeps ``failure``, ``cancelled`` and ``timed_out``; a line of no step is never in a step
    scope."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_3,)), ids=case_name)
def test_grep_reads_each_log_whole_from_storage(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.3 (D6 step 3): each job's log is read with its logs record, which carries the credential, and from the
    storage host its ``302`` names, which does not; the whole log is searched, the match on its last line found."""
    ran = judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    api_host = fx.Endpoint.of(url=fx.API_ORIGIN).host
    on_the_api = [request for request in ran.requests if fx.Endpoint.of(url=request.url).host == api_host]
    elsewhere = [request for request in ran.requests if fx.Endpoint.of(url=request.url).host != api_host]
    assert elsewhere, f"{case.name}: no request reached the storage host"
    credential = f"Bearer {fx.FIXTURE_TOKEN}"
    uncredentialed = [
        request.url for request in on_the_api if request.header(name=fx.HEADER_AUTHORIZATION) != credential
    ]
    assert uncredentialed == [], f"{case.name}: API requests without the credential: {uncredentialed}"
    leaked = [request.url for request in elsewhere if request.header(name=fx.HEADER_AUTHORIZATION) is not None]
    assert leaked == [], f"{case.name}: the credential reached the storage host: {leaked}"


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_4,)), ids=case_name)
def test_a_hit_names_where_it_came_from(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.4 (D7, D8): each hit carries the run id, the job id and name, the step of the line (``null`` for a line
    between two steps' windows; a line without a timestamp in the previous line's step; a ``steps`` entry that is not
    an object passed over), the line number from one over the LF-split log, the normalised text, and up to
    ``--context`` normalised lines before and after."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_5,)), ids=case_name)
def test_the_hits_come_by_run_job_and_line(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.5 (D6): the hits by run as selected (the run ids in the order given, not numeric), by job as the forge
    lists them (neither id nor name order), by line in log order."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_4_2,)), ids=case_name)
def test_a_bound_stops_the_search_and_states_the_cut(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.2 (D6 steps 1 and 5): the requests end where the bound stops the search; ``--max-runs`` sends no jobs
    request for a run past it; the hits so far are printed; the cut names each bound that stopped work that remained,
    ``--max-runs`` first, and none when the bound is met with nothing left."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_4_3, AC_4_4, AC_4_5, AC_4_6)), ids=case_name)
def test_the_verdict_is_the_exit_code(
    case: CiCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.3 to AC-4.6 (D2, D6 step 6, D8): exit 0 when a hit was printed and every log read, 10 when no hit was, 1
    when a log answered 404 or its download raised with no response (the other jobs searched, the job named by run,
    job id, job name, ``http_status``, null when no response came, and the error's message) whether or not a hit was
    printed; a cut does not change the code."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


def test_every_criterion_has_a_row_through_main() -> None:
    """AC-5.1: every criterion of Requirements 1 to 4 but AC-2.1 and AC-4.1 has a row here through ``main`` on the fake
    GitHub host."""
    covered = {case.criterion for case in CI_CASES}
    missing = [criterion for criterion in MAIN_CASE_CRITERIA if criterion not in covered]
    assert missing == [], f"no row through main for {missing}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-7.2: the usage entries
# ---------------------------------------------------------------------------------------------------------------------


def _subcommands(*, parser: argparse.ArgumentParser) -> Dict[str, argparse.ArgumentParser]:
    """The subparsers of ``parser``, by name."""
    found: Dict[str, argparse.ArgumentParser] = {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            found.update(action.choices)
    return found


def _option_strings(*, parser: argparse.ArgumentParser) -> List[str]:
    """Every option string of ``parser`` but ``-h`` and ``--help``, in the order added."""
    return [option for action in parser._actions for option in action.option_strings if option not in HELP_OPTIONS]


def _usage_entries(*, usage: str, verb: str) -> List[str]:
    """Each usage entry of ``ci <verb>`` in ``usage``: from a usage line naming ``ci <verb>`` to the next usage line,
    or to the end of the indented usage block."""
    entries: List[str] = []
    current: Optional[List[str]] = None
    for line in usage.splitlines():
        match = USAGE_LINE.match(string=line)
        ends_block = bool(line.strip()) and not line[:1].isspace()
        if match is not None or ends_block:
            if current is not None:
                entries.append(LF.join(current))
            current = None
        if match is not None and match.group("words").split()[:2] == [CI, verb]:
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append(LF.join(current))
    return entries


def _names_option(*, entry: str, option: str) -> bool:
    """Whether ``entry`` names ``option`` as a whole option string."""
    return re.search(pattern=rf"(?<![\w-]){re.escape(pattern=option)}(?![\w-])", string=entry) is not None


def _exit_codes_named(*, entry: str) -> List[int]:
    """The numbers ``entry`` names after its first ``exit``: the exit codes it names."""
    found = EXIT_WORD.search(string=entry)
    if found is None:
        return []
    return [int(number) for number in CODE_NUMBER.findall(string=entry[found.start() :])]


def test_the_usage_names_every_ci_option_and_exit_code(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.2 (D9): the entry script's docstring holds a ``ci runs`` and a ``ci grep`` usage entry (from the line
    naming the verb to the next usage line); each names every option string the verb's parser holds but ``-h`` and
    ``--help``, walked from the entry script's parser, and the two name the exit codes 0, 1, 2, 5 and 10."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    group = _subcommands(parser=wrapper._build_parser()).get(CI)
    assert group is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{CI}` group"
    verbs = _subcommands(parser=group)
    named_codes: List[int] = []
    for verb in CI_VERBS:
        parser = verbs.get(verb)
        assert parser is not None, f"the `{CI}` group of {fx.PRODUCT_SCRIPT} has no `{verb}` verb"
        options = _option_strings(parser=parser)
        assert options, f"`{CI} {verb}` holds no option"
        entries = _usage_entries(usage=usage, verb=verb)
        assert entries, f"the usage of {fx.PRODUCT_SCRIPT} holds no `{CI} {verb}` entry"
        for entry in entries:
            missing = [option for option in options if not _names_option(entry=entry, option=option)]
            assert missing == [], f"the `{CI} {verb}` usage entry does not name {missing}:\n{entry}"
            named_codes.extend(_exit_codes_named(entry=entry))
    unnamed = [code for code in EXIT_TABLE if code not in named_codes]
    assert unnamed == [], f"the `{CI}` usage entries name no exit code {unnamed}"
