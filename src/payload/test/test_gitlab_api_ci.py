"""Tests for the ``ci`` group of the GitLab wrapper, ``gitlab_api/commands/ci.py``, through the entry script's ``main``
(issue #85, design.md D3 to D9; AC-1.1 to AC-1.5, AC-2.2 to AC-2.4, AC-3.1 to AC-3.5, AC-4.2 to AC-4.6, AC-5.1,
AC-7.2): the GitLab half of every "both" entry of design.md § Correctness Properties.

Every case runs ``main(argv=["ci", ...])`` of ``src/payload/scripts/gitlab_wrapper.py``, loaded by path afresh
(``gitlab_wrapper_fixtures.load_wrapper``), with ``config/gitlab.json`` written by ``write_config`` into ``tmp_path``,
the working directory, against ``FakeGitLab``: it serves each scripted answer at its exact method and URL, the query
included, and fails the test on any request not scripted. Each case pins, in this order, the exit code (one of the exit
table's 0, 1, 2, 5 and 10), the exact ``(method, URL, body)`` list of the requests sent, and standard output: D8's JSON
document compared by value and by key order at every level, or nothing at all. What is pinned:

- ``ci runs`` (D5): one ``GET /projects/:id/pipelines`` per page with ``order_by=id``, ``sort=desc``, ``per_page`` the
  limit plus one (at most 100), then each given filter as ``name``, ``ref``, ``sha``, ``source``, ``status``,
  ``username``, ``created_after`` and ``created_before``, the created ends as UTC instants to the second written
  ``YYYY-MM-DDTHH:MM:SSZ`` (D3); the next page by ``x-next-page``; the requests end at the page holding the run after
  the limit, the rows keep the forge's order, at most ``--limit`` are printed and ``cut`` is ``"--limit"`` exactly when
  the extra run was held; each row holds D8's eight keys by D5's map; no matching run is ``{"runs": [], "cut": null}``,
  exit 0 (AC-1.1 to AC-1.5);
- the vocabulary (D3, the GitLab column): each GitLab ``status`` and ``source`` that has a vocabulary name prints it
  (AC-2.2); each name with a GitLab value is sent as that value; each name GitLab lacks sends nothing, prints nothing,
  exits 5 and logs an error naming the value and GitLab; a value outside the vocabulary, GitLab's own spellings
  included, exits 2 with nothing sent (AC-2.3);
- the refusals (D4, AC-2.4): an unknown option, a created time ``datetime.fromisoformat`` rejects, a limit or bound of
  0, a ``--context`` below 0, an uncompilable ``PATTERN``, ``--job`` or ``--step``, a run id that is not an integer and
  run ids beside each run filter exit 2 with nothing sent and nothing printed; a pipelines or jobs listing answering an
  error status, or a pipeline item that is not a JSON object, exits 1 with nothing printed;
- ``ci grep`` (D6, D7): the runs given by id in the order given, else the listing's selection with ``--max-runs`` as its
  limit (none given: the newest, ``per_page=2``); every page of each run's jobs (``GET .../pipelines/:id/jobs`` with the
  transport's ``per_page=100``, ``scope[]=failed`` first for ``--failed-only``), ``--job`` keeping the names it
  searches; each job's log read whole from ``GET /projects/:id/jobs/:job_id/trace``; its lines numbered from one after
  D7's normalisation (undecodable bytes replaced, the ``FF_TIMESTAMPS`` header removed at a line's start and after a CR,
  the section markers, options included, and every ANSI sequence removed) and attributed to the outermost open section;
  ``--step`` keeping the lines of the sections it searches, the context lines read from the whole log; the hits by run
  as selected, job as listed, line (AC-3.1 to AC-3.5);
- the bounds and the verdicts (D6 steps 5 and 6): one case per bound, the requests ending where the bound stops the
  search, the later routes scripted and never requested, the hits so far printed, ``cut`` naming the bounds in D6's
  order, ``--max-runs`` with ``--max-hits``, three bounds met at one check and ``--max-bytes`` met by a log of exactly
  as many bytes included, and no cut when the bound left nothing undone; exit 0 with a hit, 10 without, 1 with a log
  answering 404, whose ``unretrievable`` entry names the run, the job's id and name, ``http_status`` 404 and the
  transport error's message, and 1 with a log request that gets no response (urllib raising an ``OSError`` or an
  ``http.client.HTTPException`` from ``HTTPSHandler.https_open``, which no scripted exchange can do), whose entry has
  ``http_status`` null, the next job's log still read; a cut changes none of them (AC-4.2 to AC-4.6);
- the usage (D9, AC-7.2): the entry script's docstring holds a ``ci runs`` and a ``ci grep`` usage entry (from the usage
  line naming the verb to the next usage line), each naming every option string its verb's parser holds but
  ``-h``/``--help``, walked from ``build_parser``, and the two entries name the exit codes 0, 1, 2, 5 and 10.

Every vocabulary name, forge value, option string, URL and expected document is this module's own literal, never read
from the module under test. The verb module does not exist on the base, so the base parser has no ``ci``: argparse
exits 2, which fails every case expecting another exit code or a request; the cases whose oracle is exit 2 with nothing
sent pass on the base by design. Like every suite under ``src/payload/test/`` this module is pytest-only (cross-wrapper
decision X1); GitLab's section-attribution property is ``test/test_gitlab_api_ci_properties.py``'s.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_ci.py`` (no network).
"""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import json
import logging
import re
import socket
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_ci_under_test"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process as ``test_gitlab_wrapper_compat.load_fixtures`` loads it
    (it is neither a test module nor a package member)."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_FILE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fixtures = load_fixtures()

# --- config/gitlab.json and the requests -----------------------------------------------------------------------------

# The keys of config/gitlab.json as gitlab_wrapper_fixtures.write_config takes them (gitlab.* and the token).
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-gitlab-api-ci-test"  # pragma: allowlist secret
PROJECT_ID = 1
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

REST_BASE = fixtures.REST_BASE
METHOD_GET = "GET"
STATUS_OK = 200
FORBIDDEN = 403
NOT_FOUND = 404
SERVER_ERROR = 500
HEADER_NEXT_PAGE = "x-next-page"
HEADER_CONTENT_TYPE = "Content-Type"
CONTENT_TYPE_JSON = "application/json"
CONTENT_TYPE_TEXT = "text/plain; charset=utf-8"
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
# GitLab's error bodies (conventions.md "Body shapes"): `message` as a string.
NOT_FOUND_MESSAGE = "404 Not Found"
FORBIDDEN_MESSAGE = "403 Forbidden"
SERVER_ERROR_MESSAGE = "500 Internal Server Error"

# D5: the newest pipelines first, as `pipeline.py` `_newest_pipelines` asks for them. D6: a run's jobs, read to their
# end by offset paging, carry the page size the transport adds to a list without one (`transport.py` `Transport.pages`),
# after `scope[]=failed` for `--failed-only` (`verify#list-all-jobs-by-pipeline` declares `scope` an array).
NEWEST_FIRST = ("order_by=id", "sort=desc")
TRANSPORT_PAGE_SIZE = "per_page=100"
FAILED_SCOPE = "scope[]=failed"
# D5: `per_page` is the limit plus one, at most 100; `--limit` defaults to 10 and `--max-runs` to 1 (D4).
DEFAULT_RUNS_PAGE = 11
DEFAULT_GREP_PAGE = 2
LARGEST_PAGE = 100

# The exit table (requirements.md glossary; design.md D2).
EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_UNSUPPORTED = 5
EXIT_NO_HIT = 10
EXIT_TABLE = (EXIT_OK, EXIT_HOST_FAILURE, EXIT_USAGE, EXIT_UNSUPPORTED, EXIT_NO_HIT)

# --- The command line (design.md D4) ---------------------------------------------------------------------------------

CI = "ci"
RUNS = "runs"
GREP = "grep"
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
HELP_OPTIONS = ("-h", "--help")

# --- The documents (design.md D8) and GitLab's items (rest/verify.md "Pipelines API", "Jobs API") ------------------

FIELD_RUNS = "runs"
FIELD_CUT = "cut"
FIELD_HITS = "hits"
FIELD_UNRETRIEVABLE = "unretrievable"
FIELD_ID = "id"
FIELD_WORKFLOW = "workflow"
FIELD_BRANCH = "branch"
FIELD_HEAD_SHA = "head_sha"
FIELD_EVENT = "event"
FIELD_STATUS = "status"
FIELD_CREATED_AT = "created_at"
FIELD_URL = "url"
FIELD_RUN_ID = "run_id"
FIELD_JOB_ID = "job_id"
FIELD_JOB = "job"
FIELD_STEP = "step"
FIELD_LINE = "line"
FIELD_TEXT = "text"
FIELD_BEFORE = "before"
FIELD_AFTER = "after"
FIELD_HTTP_STATUS = "http_status"
FIELD_MESSAGE = "message"
FIELD_IID = "iid"
FIELD_PROJECT = "project_id"
FIELD_SHA = "sha"
FIELD_REF = "ref"
FIELD_SOURCE = "source"
FIELD_UPDATED_AT = "updated_at"
FIELD_WEB_URL = "web_url"
FIELD_NAME = "name"
FIELD_STAGE = "stage"

# --- The vocabulary (design.md D3, the GitLab column) ----------------------------------------------------------------

# Each GitLab pipeline `status` with its vocabulary name.
GITLAB_STATUS_NAMES: Mapping[str, str] = {
    "pending": "queued",
    "running": "in_progress",
    "success": "success",
    "failed": "failure",
    "canceled": "cancelled",
    "skipped": "skipped",
    "created": "created",
    "waiting_for_resource": "waiting_for_resource",
    "preparing": "preparing",
    "waiting_for_callback": "waiting_for_callback",
    "canceling": "canceling",
    "manual": "manual",
    "scheduled": "scheduled",
}
# The status names with no GitLab value (`—`); GitLab's own `pending` is the name `queued`.
STATUS_NAMES_WITHOUT_GITLAB = (
    "completed",
    "timed_out",
    "action_required",
    "neutral",
    "stale",
    "requested",
    "waiting",
    "pending",
    "startup_failure",
)
# Each GitLab pipeline `source` with its vocabulary name.
GITLAB_SOURCE_NAMES: Mapping[str, str] = {
    "push": "push",
    "merge_request_event": "pull_request",
    "schedule": "schedule",
    "unknown": "unknown",
    "web": "web",
    "trigger": "trigger",
    "api": "api",
    "external": "external",
    "pipeline": "pipeline",
    "chat": "chat",
    "webide": "webide",
    "external_pull_request_event": "external_pull_request_event",
    "parent_pipeline": "parent_pipeline",
    "ondemand_dast_scan": "ondemand_dast_scan",
    "ondemand_dast_validation": "ondemand_dast_validation",
    "security_orchestration_policy": "security_orchestration_policy",
    "container_registry_push": "container_registry_push",
    "duo_workflow": "duo_workflow",
    "pipeline_execution_policy_schedule": "pipeline_execution_policy_schedule",
    "dependency_management_security_update": "dependency_management_security_update",
}
# The event names with no GitLab source (`—`): GitHub's other trigger events.
EVENT_NAMES_WITHOUT_GITLAB = (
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
# Values no vocabulary name is, GitLab's own spellings among them: argparse's choices refuse each (exit 2).
OUTSIDE_THE_VOCABULARY = (
    (OPTION_STATUS, "failed"),
    (OPTION_STATUS, "canceled"),
    (OPTION_STATUS, "running"),
    (OPTION_STATUS, "bogus"),
    (OPTION_EVENT, "merge_request_event"),
    (OPTION_EVENT, "bogus"),
)
# The name of this forge in an error line (AC-2.3), compared ignoring case.
FORGE_NAME = "gitlab"

# --- The pipelines and jobs the fake serves -------------------------------------------------------------------------

GITLAB_SUCCESS = "success"
GITLAB_FAILED = "failed"
GITLAB_PUSH = "push"
GITLAB_MERGE_REQUEST_EVENT = "merge_request_event"
PIPELINE_NAME = "CI"
DEFAULT_BRANCH = "main"
FEATURE_BRANCH = "feature/issue-85-ci-search"
HEAD_SHA = "4273cbb5d1e2a0f9c8b7a6e5d4c3b2a1f0e9d8c7"  # pragma: allowlist secret
IID_OFFSET = 1000
NEWEST_PIPELINE = 1201
OLDER_PIPELINE = 1200
OLDEST_PIPELINE = 1199
JOB_STAGE = "test"


def project_url(*, path: str) -> str:
    """``path`` under the configured project's ``/projects/:id``."""
    return f"{REST_BASE}/projects/{PROJECT_ID}{path}"


def web_url(*, kind: str, item_id: int) -> str:
    """The web page of one of the project's pipelines or jobs."""
    return f"https://{fixtures.HOST}/group/project/-/{kind}/{item_id}"


def pipeline_item(
    *,
    pipeline_id: int,
    status: str = GITLAB_SUCCESS,
    source: str = GITLAB_PUSH,
    name: Optional[str] = PIPELINE_NAME,
    ref: str = DEFAULT_BRANCH,
) -> Dict[str, Any]:
    """A pipeline as ``GET /projects/:id/pipelines`` lists it (rest/verify.md "List project pipelines")."""
    return {
        FIELD_ID: pipeline_id,
        FIELD_IID: pipeline_id - IID_OFFSET,
        FIELD_PROJECT: PROJECT_ID,
        FIELD_SHA: f"{pipeline_id:040x}",
        FIELD_REF: ref,
        FIELD_STATUS: status,
        FIELD_SOURCE: source,
        FIELD_CREATED_AT: f"2026-12-19T09:{(pipeline_id // 60) % 60:02d}:{pipeline_id % 60:02d}.000Z",
        FIELD_UPDATED_AT: f"2026-12-19T10:{(pipeline_id // 60) % 60:02d}:{pipeline_id % 60:02d}.000Z",
        FIELD_WEB_URL: web_url(kind="pipelines", item_id=pipeline_id),
        FIELD_NAME: name,
    }


def pipeline_items(*, newest: int, count: int) -> List[Dict[str, Any]]:
    """``count`` pipelines, newest first, the first ``newest``."""
    return [pipeline_item(pipeline_id=newest - offset) for offset in range(count)]


def run_row(*, item: Mapping[str, Any]) -> Dict[str, Any]:
    """``ci runs``' row of a pipeline item: D8's eight keys in D8's order, by D5's map and D3's names."""
    return {
        FIELD_ID: item[FIELD_ID],
        FIELD_WORKFLOW: item[FIELD_NAME],
        FIELD_BRANCH: item[FIELD_REF],
        FIELD_HEAD_SHA: item[FIELD_SHA],
        FIELD_EVENT: GITLAB_SOURCE_NAMES[item[FIELD_SOURCE]],
        FIELD_STATUS: GITLAB_STATUS_NAMES[item[FIELD_STATUS]],
        FIELD_CREATED_AT: item[FIELD_CREATED_AT],
        FIELD_URL: item[FIELD_WEB_URL],
    }


def runs_document(*, items: Sequence[Mapping[str, Any]], cut: Optional[str] = None) -> Dict[str, Any]:
    """``ci runs``' document (D8): the rows of ``items``, then the cut."""
    return {FIELD_RUNS: [run_row(item=item) for item in items], FIELD_CUT: cut}


def job_item(*, job_id: int, name: str, status: str = GITLAB_FAILED) -> Dict[str, Any]:
    """A job as ``GET /projects/:id/pipelines/:pipeline_id/jobs`` lists it (rest/verify.md "List all jobs by
    pipeline")."""
    return {
        FIELD_ID: job_id,
        FIELD_NAME: name,
        FIELD_STAGE: JOB_STAGE,
        FIELD_STATUS: status,
        FIELD_WEB_URL: web_url(kind="jobs", item_id=job_id),
    }


LINT = job_item(job_id=3001, name="lint", status=GITLAB_SUCCESS)
UNIT = job_item(job_id=3002, name="unit-tests")
INTEGRATION = job_item(job_id=3003, name="integration-tests")
E2E = job_item(job_id=3004, name="e2e")
OLDER_UNIT = job_item(job_id=3012, name="unit-tests")
OLDEST_UNIT = job_item(job_id=3022, name="unit-tests")

# --- The job logs (design.md D7) ------------------------------------------------------------------------------------

ESC = "\x1b"
ERASE_LINE = f"{ESC}[0K"
BOLD_CYAN = f"{ESC}[36;1m"
BOLD_GREEN = f"{ESC}[32;1m"
BOLD_RED = f"{ESC}[31;1m"
RESET = f"{ESC}[0;m"
SECTION_TIME = 1734600000
SECTION_PREPARE = "prepare_executor"
SECTION_SCRIPT = "step_script"
SECTION_CLEANUP = "cleanup_file_variables"
RUNNER_BANNER = "Running with gitlab-runner 17.5.0 (2c6b6a0d)"
PREPARING_EXECUTOR = 'Preparing the "docker" executor'
EXECUTING_SCRIPT = 'Executing "step_script" stage of the job script'
RUN_TESTS = "$ python scripts/run_tests.py"
FAILED_EMPTY = "FAILED test/test_parser.py::test_empty_file - AssertionError"
FAILED_UNICODE = "FAILED test/test_parser.py::test_unicode_file - AssertionError"
JOB_FAILED = "ERROR: Job failed: exit code 1"


def section_start(*, name: str, options: str = "") -> str:
    """A section's start marker as GitLab Runner writes it: ``\\e[0K``, ``section_start:<time>:<name>[options]``,
    ``\\r\\e[0K`` (docs.gitlab.com "Job logs", custom collapsible sections)."""
    return f"{ERASE_LINE}section_start:{SECTION_TIME}:{name}{options}\r{ERASE_LINE}"


def section_end(*, name: str) -> str:
    """A section's end marker as GitLab Runner writes it."""
    return f"{ERASE_LINE}section_end:{SECTION_TIME}:{name}\r{ERASE_LINE}"


def stamped(*, second: int, header: str, text: str) -> str:
    """``text`` behind the line header GitLab Runner writes with ``FF_TIMESTAMPS``: an RFC 3339 UTC timestamp with six
    fraction digits, a space, the stream number, the stream type and the full-line type (`` `` or ``+``)."""
    return f"2026-12-19T09:00:{second:02d}.123456Z {header}{text}"


class LogLine(NamedTuple):
    """One line of a job log: as GitLab serves it, its text after D7's normalisation, the section it belongs to."""

    raw: str
    text: str
    step: Optional[str]


@dataclass(frozen=True)
class JobLog:
    """A job log: the body GitLab serves, and each line's normalised text and step, in log order."""

    body: bytes
    lines: Tuple[Tuple[str, Optional[str]], ...]


def job_log(*, lines: Sequence[LogLine], final_line_feed: bool = True) -> JobLog:
    """The log of ``lines``, each ended by a LF but the last when ``final_line_feed`` is false, as UTF-8 bytes."""
    raw = LINE_FEED.join(line.raw for line in lines) + (LINE_FEED if final_line_feed else "")
    return JobLog(body=raw.encode(encoding=TEXT_ENCODING), lines=tuple((line.text, line.step) for line in lines))


# A failing test job: three runner sections, the second opened with an option, the third with two.
TESTS_LINES = (
    LogLine(raw=f"{ERASE_LINE}{RUNNER_BANNER}{RESET}", text=RUNNER_BANNER, step=None),
    LogLine(
        raw=f"{section_start(name=SECTION_PREPARE)}{ERASE_LINE}{BOLD_CYAN}{PREPARING_EXECUTOR}{RESET}{RESET}",
        text=PREPARING_EXECUTOR,
        step=SECTION_PREPARE,
    ),
    LogLine(
        raw="Using Docker executor with image python:3.12 ...",
        text="Using Docker executor with image python:3.12 ...",
        step=SECTION_PREPARE,
    ),
    LogLine(
        raw=(
            f"{section_end(name=SECTION_PREPARE)}{section_start(name=SECTION_SCRIPT, options='[collapsed=true]')}"
            f"{ERASE_LINE}{BOLD_CYAN}{EXECUTING_SCRIPT}{RESET}{RESET}"
        ),
        text=EXECUTING_SCRIPT,
        step=SECTION_SCRIPT,
    ),
    LogLine(raw=f"{BOLD_GREEN}{RUN_TESTS}{RESET}", text=RUN_TESTS, step=SECTION_SCRIPT),
    LogLine(raw=FAILED_EMPTY, text=FAILED_EMPTY, step=SECTION_SCRIPT),
    LogLine(raw=FAILED_UNICODE, text=FAILED_UNICODE, step=SECTION_SCRIPT),
    LogLine(
        raw=(
            f"{section_end(name=SECTION_SCRIPT)}"
            f"{section_start(name=SECTION_CLEANUP, options='[hide_duration=true, collapsed=true]')}"
            f"{ERASE_LINE}{BOLD_CYAN}Cleaning up project directory and file based variables{RESET}{RESET}"
        ),
        text="Cleaning up project directory and file based variables",
        step=SECTION_CLEANUP,
    ),
    # Its markers close every open section: it belongs to the outermost one they closed.
    LogLine(raw=section_end(name=SECTION_CLEANUP), text="", step=SECTION_CLEANUP),
    LogLine(raw=f"{BOLD_RED}{JOB_FAILED}{RESET}", text=JOB_FAILED, step=None),
)
TESTS_LOG = job_log(lines=TESTS_LINES)
TESTS_LOG_WITHOUT_FINAL_LINE_FEED = job_log(lines=TESTS_LINES, final_line_feed=False)
TESTS_FAILED_LINES = (6, 7)
TESTS_JOB_FAILED_LINE = 10

# A passing lint job.
LINT_LOG = job_log(
    lines=(
        LogLine(raw=f"{ERASE_LINE}{RUNNER_BANNER}{RESET}", text=RUNNER_BANNER, step=None),
        LogLine(
            raw=f"{section_start(name=SECTION_SCRIPT)}{BOLD_GREEN}$ ruff check .{RESET}",
            text="$ ruff check .",
            step=SECTION_SCRIPT,
        ),
        LogLine(raw="All checks passed!", text="All checks passed!", step=SECTION_SCRIPT),
        LogLine(raw=section_end(name=SECTION_SCRIPT), text="", step=SECTION_SCRIPT),
        LogLine(raw="Job succeeded", text="Job succeeded", step=None),
    )
)

# A failing test job logged with FF_TIMESTAMPS: a header at each line's start, and after a CR inside a line (the
# marker's own CR, a progress line's); a `+` continuation stays a line of its own.
TIMESTAMPED_LOG = job_log(
    lines=(
        LogLine(
            raw=stamped(second=0, header="00O ", text=f"{ERASE_LINE}{RUNNER_BANNER}{RESET}"),
            text=RUNNER_BANNER,
            step=None,
        ),
        LogLine(
            raw=stamped(
                second=1,
                header="00O ",
                text=(
                    f"{ERASE_LINE}section_start:{SECTION_TIME}:{SECTION_SCRIPT}\r"
                    + stamped(
                        second=1, header="00O+", text=f"{ERASE_LINE}{ERASE_LINE}{BOLD_CYAN}{EXECUTING_SCRIPT}{RESET}"
                    )
                ),
            ),
            text=EXECUTING_SCRIPT,
            step=SECTION_SCRIPT,
        ),
        LogLine(
            raw=stamped(second=2, header="00O ", text=f"{BOLD_GREEN}{RUN_TESTS}{RESET}"),
            text=RUN_TESTS,
            step=SECTION_SCRIPT,
        ),
        LogLine(raw=stamped(second=3, header="01E ", text=FAILED_EMPTY), text=FAILED_EMPTY, step=SECTION_SCRIPT),
        LogLine(
            raw=stamped(second=3, header="01E+", text="in test/test_parser.py line 7"),
            text="in test/test_parser.py line 7",
            step=SECTION_SCRIPT,
        ),
        LogLine(
            raw=stamped(
                second=4,
                header="00O ",
                text="Downloading 10%\r" + stamped(second=5, header="00O+", text="Downloading 100%"),
            ),
            text="Downloading 10%\rDownloading 100%",
            step=SECTION_SCRIPT,
        ),
        LogLine(
            raw=stamped(second=6, header="00O ", text=section_end(name=SECTION_SCRIPT)),
            text="",
            step=SECTION_SCRIPT,
        ),
        LogLine(
            raw=stamped(second=7, header="00O ", text=f"{BOLD_RED}Job failed: exit code 1{RESET}"),
            text="Job failed: exit code 1",
            step=None,
        ),
    )
)

# A log holding a byte that is not UTF-8: it is decoded with the byte replaced by U+FFFD.
UNDECODABLE_LOG = JobLog(
    body=RUNNER_BANNER.encode(encoding=TEXT_ENCODING) + b"\ncaf\xe9 au lait\n",
    lines=((RUNNER_BANNER, None), ("caf\ufffd au lait", None)),
)


def hit(*, run_id: int, job: Mapping[str, Any], log: JobLog, line: int, context: int = 0) -> Dict[str, Any]:
    """A hit of ``ci grep`` (D8): the run, the job, the line's step, number and normalised text, and up to
    ``context`` normalised lines before and after it, as the log's ends allow."""
    texts = [text for text, _ in log.lines]
    index = line - 1
    return {
        FIELD_RUN_ID: run_id,
        FIELD_JOB_ID: job[FIELD_ID],
        FIELD_JOB: job[FIELD_NAME],
        FIELD_STEP: log.lines[index][1],
        FIELD_LINE: line,
        FIELD_TEXT: texts[index],
        FIELD_BEFORE: texts[max(0, index - context) : index],
        FIELD_AFTER: texts[index + 1 : index + 1 + context],
    }


def failed_hits(*, run_id: int, job: Mapping[str, Any], lines: Sequence[int] = TESTS_FAILED_LINES) -> List[Any]:
    """The hits of ``FAILED`` in ``TESTS_LOG`` served as ``job``'s log."""
    return [hit(run_id=run_id, job=job, log=TESTS_LOG, line=line) for line in lines]


def unretrievable(*, run_id: int, job: Mapping[str, Any]) -> Dict[str, Any]:
    """The ``unretrievable`` entry of a job whose log answered 404 (D8): ``message`` is the transport's error for an
    error status, ``<method> <url> answered <status>: <the body's message>``."""
    url = trace_url(job_id=job[FIELD_ID])
    return {
        FIELD_RUN_ID: run_id,
        FIELD_JOB_ID: job[FIELD_ID],
        FIELD_JOB: job[FIELD_NAME],
        FIELD_HTTP_STATUS: NOT_FOUND,
        FIELD_MESSAGE: f"{METHOD_GET} {url} answered {NOT_FOUND}: {NOT_FOUND_MESSAGE}",
    }


def unanswered(*, run_id: int, job: Mapping[str, Any], failure_text: str) -> Dict[str, Any]:
    """The ``unretrievable`` entry of a job whose log request got no response (D8): ``http_status`` null, and
    ``message`` the transport's error for a failure without a response, ``<method> <url> got no response: <the
    failure's text>``."""
    url = trace_url(job_id=job[FIELD_ID])
    return {
        FIELD_RUN_ID: run_id,
        FIELD_JOB_ID: job[FIELD_ID],
        FIELD_JOB: job[FIELD_NAME],
        FIELD_HTTP_STATUS: None,
        FIELD_MESSAGE: f"{METHOD_GET} {url} got no response: {failure_text}",
    }


def grep_document(*, hits: Sequence[Any] = (), missing: Sequence[Any] = (), cut: Sequence[str] = ()) -> Dict[str, Any]:
    """``ci grep``'s document (D8)."""
    return {FIELD_HITS: list(hits), FIELD_UNRETRIEVABLE: list(missing), FIELD_CUT: list(cut)}


# --- The exchanges ---------------------------------------------------------------------------------------------------


class Exchange(NamedTuple):
    """One request the fake host answers: its URL, the answer's body (JSON unless bytes), status and headers."""

    url: str
    answer: Any = None
    status: int = STATUS_OK
    headers: Tuple[Tuple[str, str], ...] = ()
    method: str = METHOD_GET


@dataclass(frozen=True)
class CiCase:
    """One argv through ``main``: the requests it sends with their answers, in order; the routes scripted that it never
    requests; the document on standard output (``None``: nothing is printed); the exit code."""

    label: str
    argv: Tuple[str, ...]
    exchanges: Tuple[Exchange, ...]
    printed: Any
    exit_code: int = EXIT_OK
    unrequested: Tuple[Exchange, ...] = ()


def with_query(*, url: str, pairs: Sequence[str]) -> str:
    """``url`` with the already-encoded ``pairs`` as its query, in the order given."""
    return f"{url}?{'&'.join(pairs)}" if pairs else url


def pipelines_url(*, per_page: int, filters: Sequence[str] = (), page_number: Optional[int] = None) -> str:
    """The pipelines listing of D5: newest first, ``per_page``, the filters in D5's order, then the page asked for by
    ``x-next-page``."""
    pairs = [*NEWEST_FIRST, f"per_page={per_page}", *filters]
    if page_number is not None:
        pairs.append(f"page={page_number}")
    return with_query(url=project_url(path="/pipelines"), pairs=pairs)


def jobs_url(*, pipeline_id: int, failed_only: bool = False, page_number: Optional[int] = None) -> str:
    """A run's jobs listing of D6 step 2."""
    pairs = [FAILED_SCOPE] if failed_only else []
    pairs.append(TRANSPORT_PAGE_SIZE)
    if page_number is not None:
        pairs.append(f"page={page_number}")
    return with_query(url=project_url(path=f"/pipelines/{pipeline_id}/jobs"), pairs=pairs)


def trace_url(*, job_id: int) -> str:
    """A job's log, ``verify#retrieve-a-log-file-for-a-job``."""
    return project_url(path=f"/jobs/{job_id}/trace")


def page(*, url: str, items: Sequence[Any], next_page: Optional[str] = None) -> Exchange:
    """A list page answered with ``items``; ``next_page`` is its ``x-next-page`` (``""``: the last page), none sent for
    ``None``."""
    headers: Tuple[Tuple[str, str], ...] = () if next_page is None else ((HEADER_NEXT_PAGE, next_page),)
    return Exchange(url=url, answer=list(items), headers=headers)


def jobs_page(
    *,
    pipeline_id: int,
    jobs: Sequence[Mapping[str, Any]],
    failed_only: bool = False,
    page_number: Optional[int] = None,
    next_page: Optional[str] = None,
) -> Exchange:
    """A page of a run's jobs."""
    url = jobs_url(pipeline_id=pipeline_id, failed_only=failed_only, page_number=page_number)
    return page(url=url, items=jobs, next_page=next_page)


def log_answer(*, job: Mapping[str, Any], log: JobLog) -> Exchange:
    """A job's log, served as text."""
    return Exchange(
        url=trace_url(job_id=job[FIELD_ID]), answer=log.body, headers=((HEADER_CONTENT_TYPE, CONTENT_TYPE_TEXT),)
    )


def log_not_found(*, job: Mapping[str, Any]) -> Exchange:
    """A job's log answering 404 with GitLab's error body."""
    return Exchange(url=trace_url(job_id=job[FIELD_ID]), status=NOT_FOUND, answer={FIELD_MESSAGE: NOT_FOUND_MESSAGE})


def params(*, cases: Sequence[CiCase]) -> List[Any]:
    """One ``pytest.param`` per case, named by its label."""
    return [pytest.param(case, id=case.label) for case in cases]


# --- Running a case --------------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def sent_body(*, request: Any) -> Any:
    """A recorded request's body: decoded JSON under ``Content-Type: application/json``, else its text."""
    if request.body is None:
        return None
    content_type = str(request.header(name=HEADER_CONTENT_TYPE) or "").split(";")[0].strip()
    text = request.body.decode(TEXT_ENCODING, errors="replace")
    return json.loads(s=text) if content_type == CONTENT_TYPE_JSON else text


def recorded(*, fake: Any) -> List[Tuple[str, str, Any]]:
    """``(method, URL, body)`` of every request the fake host recorded, in order."""
    return [(request.method, request.url, sent_body(request=request)) for request in fake.requests]


def printed_value(*, out: str) -> Any:
    """Standard output as the JSON value it holds; ``None`` when nothing was printed, the text when it is not JSON."""
    if not out.strip():
        return None
    try:
        return json.loads(s=out)
    except ValueError:
        return out


def key_order(*, value: Any) -> Any:
    """The keys of every object in ``value``, in order, at every level; ``None`` for a scalar."""
    if isinstance(value, dict):
        return [(key, key_order(value=item)) for key, item in value.items()]
    if isinstance(value, list):
        return [key_order(value=item) for item in value]
    return None


def run_case(*, case: CiCase, project: Path, fake: Any, capsys: pytest.CaptureFixture[str]) -> None:
    """Run ``case`` through ``main``; assert its exit code, its exact requests and its standard output, in that order:
    the JSON document by value and by key order, or nothing at all."""
    fixtures.write_config(root=project, config=CONFIG)
    for exchange in (*case.exchanges, *case.unrequested):
        fake.script(
            method=exchange.method,
            url=exchange.url,
            status=exchange.status,
            headers=exchange.headers,
            body=exchange.answer,
        )
    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=case.argv)
    captured = capsys.readouterr()
    assert code == case.exit_code, (
        f"main({list(case.argv)}) exits {case.exit_code}, got {code}; stderr:\n{captured.err}"
    )
    assert code in EXIT_TABLE, f"exit {code} is outside the exit table {EXIT_TABLE} (AC-2.4)"
    expected = [(exchange.method, exchange.url, None) for exchange in case.exchanges]
    assert recorded(fake=fake) == expected, "the recorded requests: method, URL with its query, body (design.md D5, D6)"
    if case.printed is None:
        assert captured.out == "", f"nothing on standard output:\n{captured.out}"
        return
    document = printed_value(out=captured.out)
    assert document == case.printed, f"standard output:\n{captured.out}"
    assert key_order(value=document) == key_order(value=case.printed), "D8's keys, in D8's order, at every level"


# --- ci runs (design.md D5; AC-1.1 to AC-1.5) ------------------------------------------------------------------------

# One run filter at a time (AC-1.1): its option, its value and the query pair D5 sends for it, the created ends as one
# UTC instant to the second, `YYYY-MM-DDTHH:MM:SSZ` (D3), `:` and `/` percent-encoded and a space as %20 by the
# transport's query encoding.
RUN_FILTERS = (
    ("workflow", OPTION_WORKFLOW, "Nightly build", "name=Nightly%20build"),
    ("branch", OPTION_BRANCH, FEATURE_BRANCH, "ref=feature%2Fissue-85-ci-search"),
    ("sha", OPTION_SHA, HEAD_SHA, f"sha={HEAD_SHA}"),
    ("event", OPTION_EVENT, "pull_request", "source=merge_request_event"),
    ("status", OPTION_STATUS, "failure", "status=failed"),
    ("actor", OPTION_ACTOR, "alice", "username=alice"),
    ("created-from-z", OPTION_CREATED_FROM, "2026-12-01T08:30:00Z", "created_after=2026-12-01T08%3A30%3A00Z"),
    ("created-from-offset", OPTION_CREATED_FROM, "2026-12-19T12:20:30+02:00", "created_after=2026-12-19T10%3A20%3A30Z"),
    ("created-to-date", OPTION_CREATED_TO, "2026-12-19", "created_before=2026-12-19T00%3A00%3A00Z"),
    ("created-to-no-offset", OPTION_CREATED_TO, "2026-12-19T10:20:30", "created_before=2026-12-19T10%3A20%3A30Z"),
)


def runs_filter_cases() -> List[CiCase]:
    """AC-1.1: each run filter alone, then all of them with a limit, given in an order unlike D5's."""
    item = pipeline_item(pipeline_id=NEWEST_PIPELINE)
    cases = [
        CiCase(
            label=f"runs-filter-{label}",
            argv=(CI, RUNS, option, value),
            exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE, filters=(pair,)), items=(item,)),),
            printed=runs_document(items=(item,)),
        )
        for label, option, value, pair in RUN_FILTERS
    ]
    matching = pipeline_item(pipeline_id=NEWEST_PIPELINE, status=GITLAB_FAILED, source=GITLAB_MERGE_REQUEST_EVENT)
    every_filter = (
        "name=CI",
        "ref=main",
        f"sha={HEAD_SHA}",
        "source=merge_request_event",
        "status=failed",
        "username=alice",
        "created_after=2026-12-01T08%3A30%3A00Z",
        "created_before=2026-12-19T00%3A00%3A00Z",
    )
    cases.append(
        CiCase(
            label="runs-every-filter",
            argv=(
                *(CI, RUNS, OPTION_CREATED_TO, "2026-12-19", OPTION_ACTOR, "alice", OPTION_STATUS, "failure"),
                *(OPTION_EVENT, "pull_request", OPTION_SHA, HEAD_SHA, OPTION_BRANCH, DEFAULT_BRANCH),
                *(OPTION_WORKFLOW, PIPELINE_NAME, OPTION_CREATED_FROM, "2026-12-01T08:30:00Z", OPTION_LIMIT, "3"),
            ),
            exchanges=(page(url=pipelines_url(per_page=4, filters=every_filter), items=(matching,)),),
            printed=runs_document(items=(matching,)),
        )
    )
    return cases


def runs_listing_cases() -> List[CiCase]:
    """AC-1.2 to AC-1.5 (D5): the rows, the paging, the cut and the empty listing."""
    newest = pipeline_item(pipeline_id=NEWEST_PIPELINE, status=GITLAB_FAILED)
    # A pipeline without a name: its `workflow` is null (D8).
    unnamed = pipeline_item(
        pipeline_id=OLDER_PIPELINE, source=GITLAB_MERGE_REQUEST_EVENT, name=None, ref=FEATURE_BRANCH
    )
    three = pipeline_items(newest=1203, count=3)
    first_page = pipeline_items(newest=1400, count=LARGEST_PAGE)
    second_page = pipeline_items(newest=1300, count=LARGEST_PAGE)
    short_second_page = pipeline_items(newest=1300, count=20)
    # Ids in no sorted order: the rows keep the order the forge listed them in.
    unsorted = [pipeline_item(pipeline_id=pipeline_id) for pipeline_id in (1205, 1207, 1206)]
    limit = 150
    return [
        CiCase(
            label="runs-rows",
            argv=(CI, RUNS),
            exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE), items=(newest, unnamed)),),
            printed=runs_document(items=(newest, unnamed)),
        ),
        CiCase(
            label="runs-one-more-than-the-limit-is-a-cut",
            argv=(CI, RUNS, OPTION_LIMIT, "2"),
            exchanges=(page(url=pipelines_url(per_page=3), items=three, next_page="2"),),
            printed=runs_document(items=three[:2], cut=OPTION_LIMIT),
            unrequested=(
                page(url=pipelines_url(per_page=3, page_number=2), items=pipeline_items(newest=1200, count=3)),
            ),
        ),
        CiCase(
            label="runs-exactly-the-limit-is-no-cut",
            argv=(CI, RUNS, OPTION_LIMIT, "2"),
            exchanges=(page(url=pipelines_url(per_page=3), items=three[:2]),),
            printed=runs_document(items=three[:2]),
        ),
        CiCase(
            label="runs-limit-met-on-the-second-page",
            argv=(CI, RUNS, OPTION_LIMIT, str(limit)),
            exchanges=(
                page(url=pipelines_url(per_page=LARGEST_PAGE), items=first_page, next_page="2"),
                page(url=pipelines_url(per_page=LARGEST_PAGE, page_number=2), items=second_page, next_page="3"),
            ),
            printed=runs_document(items=[*first_page, *second_page][:limit], cut=OPTION_LIMIT),
            unrequested=(
                page(
                    url=pipelines_url(per_page=LARGEST_PAGE, page_number=3), items=pipeline_items(newest=1200, count=5)
                ),
            ),
        ),
        CiCase(
            label="runs-list-ends-on-the-second-page",
            argv=(CI, RUNS, OPTION_LIMIT, str(limit)),
            exchanges=(
                page(url=pipelines_url(per_page=LARGEST_PAGE), items=first_page, next_page="2"),
                page(url=pipelines_url(per_page=LARGEST_PAGE, page_number=2), items=short_second_page, next_page=""),
            ),
            printed=runs_document(items=[*first_page, *short_second_page]),
        ),
        CiCase(
            label="runs-keep-the-forge-order",
            argv=(CI, RUNS, OPTION_LIMIT, "3"),
            exchanges=(page(url=pipelines_url(per_page=4), items=unsorted),),
            printed=runs_document(items=unsorted),
        ),
        CiCase(
            label="runs-no-match",
            argv=(CI, RUNS, OPTION_WORKFLOW, "Nightly"),
            exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE, filters=("name=Nightly",)), items=()),),
            printed=runs_document(items=()),
        ),
    ]


@pytest.mark.parametrize("case", params(cases=[*runs_filter_cases(), *runs_listing_cases()]))
def test_ci_runs(case: CiCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]) -> None:
    """AC-1.1 to AC-1.5 (D3, D5, D8): the listing's requests, its rows and its cut."""
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


# --- The vocabulary (design.md D3; AC-2.2, AC-2.3) -------------------------------------------------------------------


def printed_vocabulary_params() -> List[Any]:
    """Every row of D3's two tables with a GitLab value: the item field carrying it, the value, its name."""
    rows = [
        pytest.param(FIELD_STATUS, value, name, id=f"status-{value}") for value, name in GITLAB_STATUS_NAMES.items()
    ]
    rows += [
        pytest.param(FIELD_SOURCE, value, name, id=f"source-{value}") for value, name in GITLAB_SOURCE_NAMES.items()
    ]
    return rows


@pytest.mark.parametrize(("field", "value", "name"), printed_vocabulary_params())
def test_a_gitlab_value_prints_its_vocabulary_name(
    field: str, value: str, name: str, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2 (D3): a pipeline carrying the GitLab ``status`` or ``source`` value prints its vocabulary name."""
    if field == FIELD_STATUS:
        item = pipeline_item(pipeline_id=NEWEST_PIPELINE, status=value)
        row = {**run_row(item=item), FIELD_STATUS: name}
    else:
        item = pipeline_item(pipeline_id=NEWEST_PIPELINE, source=value)
        row = {**run_row(item=item), FIELD_EVENT: name}
    case = CiCase(
        label=f"{field}-{value}",
        argv=(CI, RUNS),
        exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE), items=(item,)),),
        printed={FIELD_RUNS: [row], FIELD_CUT: None},
    )
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


def sent_vocabulary_params() -> List[Any]:
    """Every vocabulary name with a GitLab value: its option, the name, the query pair that sends the value."""
    rows = [
        pytest.param(OPTION_STATUS, name, f"status={value}", id=f"status-{name}")
        for value, name in GITLAB_STATUS_NAMES.items()
    ]
    rows += [
        pytest.param(OPTION_EVENT, name, f"source={value}", id=f"event-{name}")
        for value, name in GITLAB_SOURCE_NAMES.items()
    ]
    return rows


@pytest.mark.parametrize(("option", "name", "pair"), sent_vocabulary_params())
def test_a_vocabulary_name_is_sent_as_its_gitlab_value(
    option: str, name: str, pair: str, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3 (D3): ``--status`` and ``--event`` take a vocabulary name and send GitLab's value of it."""
    case = CiCase(
        label=f"{option}-{name}",
        argv=(CI, RUNS, option, name),
        exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE, filters=(pair,)), items=()),),
        printed=runs_document(items=()),
    )
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


def unsupported_params() -> List[Any]:
    """Every vocabulary name GitLab cannot express, on ``ci runs``; two of them on ``ci grep``."""
    rows = [
        pytest.param((CI, RUNS, OPTION_STATUS, name), name, id=f"runs-status-{name}")
        for name in STATUS_NAMES_WITHOUT_GITLAB
    ]
    rows += [
        pytest.param((CI, RUNS, OPTION_EVENT, name), name, id=f"runs-event-{name}")
        for name in EVENT_NAMES_WITHOUT_GITLAB
    ]
    rows += [
        pytest.param((CI, GREP, "FAILED", OPTION_STATUS, "completed"), "completed", id="grep-status-completed"),
        pytest.param(
            (CI, GREP, "FAILED", OPTION_EVENT, "workflow_dispatch"),
            "workflow_dispatch",
            id="grep-event-workflow_dispatch",
        ),
    ]
    return rows


def word_pattern(*, word: str) -> re.Pattern[str]:
    """``word`` standing alone: not inside a longer name or an option string."""
    return re.compile(pattern=rf"(?<![\w-]){re.escape(pattern=word)}(?![\w-])")


@pytest.mark.parametrize(("argv", "name"), unsupported_params())
def test_a_name_gitlab_cannot_express_exits_5(
    argv: Tuple[str, ...],
    name: str,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3 (D3, D4): a vocabulary name with no GitLab value sends no request, prints nothing, exits 5 and logs one
    error line naming the value and the forge."""
    case = CiCase(label=name, argv=argv, exchanges=(), printed=None, exit_code=EXIT_UNSUPPORTED)
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)
    named = word_pattern(word=name)
    errors = [record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR]
    assert any(named.search(string=message) and FORGE_NAME in message.lower() for message in errors), (
        f"no error line names {name!r} and the forge: {errors}"
    )


# --- The refusals (design.md D4; AC-2.3, AC-2.4) ---------------------------------------------------------------------


def refused_params() -> List[Any]:
    """The argvs refused with exit 2 and nothing sent: malformed arguments, run ids beside each run filter, and
    values outside the vocabulary."""
    rows = [
        pytest.param((CI, RUNS, "--bogus"), id="runs-unknown-option"),
        pytest.param((CI, GREP, "FAILED", "--bogus"), id="grep-unknown-option"),
        pytest.param((CI, RUNS, OPTION_CREATED_FROM, "yesterday"), id="runs-created-from-a-word"),
        pytest.param((CI, RUNS, OPTION_CREATED_TO, "2026-13-01"), id="runs-created-to-month-13"),
        pytest.param((CI, GREP, "FAILED", OPTION_CREATED_FROM, "2026-12-19T25:00:00"), id="grep-created-from-hour-25"),
        pytest.param((CI, RUNS, OPTION_LIMIT, "0"), id="runs-limit-zero"),
        pytest.param((CI, GREP, "FAILED", OPTION_MAX_RUNS, "0"), id="grep-max-runs-zero"),
        pytest.param((CI, GREP, "FAILED", OPTION_MAX_JOBS, "0"), id="grep-max-jobs-zero"),
        pytest.param((CI, GREP, "FAILED", OPTION_MAX_HITS, "0"), id="grep-max-hits-zero"),
        pytest.param((CI, GREP, "FAILED", OPTION_MAX_BYTES, "0"), id="grep-max-bytes-zero"),
        pytest.param((CI, GREP, "FAILED", OPTION_CONTEXT, "-1"), id="grep-context-below-zero"),
        pytest.param((CI, GREP, "("), id="grep-pattern-uncompilable"),
        pytest.param((CI, GREP, "FAILED", OPTION_JOB, "["), id="grep-job-uncompilable"),
        pytest.param((CI, GREP, "FAILED", OPTION_STEP, "*"), id="grep-step-uncompilable"),
        pytest.param((CI, GREP, "FAILED", "abc"), id="grep-run-id-not-an-integer"),
    ]
    rows += [
        pytest.param((CI, GREP, "FAILED", str(NEWEST_PIPELINE), option, value), id=f"grep-run-ids-with-{label}")
        for label, option, value, _ in RUN_FILTERS
    ]
    rows += [
        pytest.param((CI, RUNS, option, value), id=f"runs-{option.lstrip('-')}-{value}")
        for option, value in OUTSIDE_THE_VOCABULARY
    ]
    return rows


@pytest.mark.parametrize("argv", refused_params())
def test_a_refused_argument_exits_2(
    argv: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3, AC-2.4 (D4): a malformed argument, run ids together with a run filter, or a value outside the vocabulary
    is refused before any request: exit 2, nothing printed."""
    case = CiCase(label=" ".join(argv), argv=argv, exchanges=(), printed=None, exit_code=EXIT_USAGE)
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


def host_failure_cases() -> List[CiCase]:
    """AC-2.4 (D5, D6 step 6): a listing other than a job log's that fails is exit 1 with no document."""
    return [
        CiCase(
            label="runs-listing-answers-500",
            argv=(CI, RUNS),
            exchanges=(
                Exchange(
                    url=pipelines_url(per_page=DEFAULT_RUNS_PAGE),
                    status=SERVER_ERROR,
                    answer={FIELD_MESSAGE: SERVER_ERROR_MESSAGE},
                ),
            ),
            printed=None,
            exit_code=EXIT_HOST_FAILURE,
        ),
        CiCase(
            label="runs-item-not-a-json-object",
            argv=(CI, RUNS),
            exchanges=(page(url=pipelines_url(per_page=DEFAULT_RUNS_PAGE), items=(str(NEWEST_PIPELINE),)),),
            printed=None,
            exit_code=EXIT_HOST_FAILURE,
        ),
        CiCase(
            label="grep-listing-answers-403",
            argv=(CI, GREP, "FAILED"),
            exchanges=(
                Exchange(
                    url=pipelines_url(per_page=DEFAULT_GREP_PAGE),
                    status=FORBIDDEN,
                    answer={FIELD_MESSAGE: FORBIDDEN_MESSAGE},
                ),
            ),
            printed=None,
            exit_code=EXIT_HOST_FAILURE,
        ),
        CiCase(
            label="grep-jobs-listing-answers-404",
            argv=(CI, GREP, "FAILED", str(NEWEST_PIPELINE)),
            exchanges=(
                Exchange(
                    url=jobs_url(pipeline_id=NEWEST_PIPELINE),
                    status=NOT_FOUND,
                    answer={FIELD_MESSAGE: NOT_FOUND_MESSAGE},
                ),
            ),
            printed=None,
            exit_code=EXIT_HOST_FAILURE,
        ),
    ]


@pytest.mark.parametrize("case", params(cases=host_failure_cases()))
def test_a_failed_listing_exits_1(
    case: CiCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (D5, D6): a pipelines or jobs listing answering an error, or a pipeline item that is not a JSON object,
    stops the verb: exit 1, nothing on standard output."""
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


# --- ci grep: the selection, the scopes and the hits (design.md D6, D7; AC-3.1 to AC-3.5) ----------------------------


def grep_selection_cases() -> List[CiCase]:
    """AC-3.1, AC-3.3, AC-3.4: the runs searched, each job's log fetched whole, the hits and their fields."""
    newest = str(NEWEST_PIPELINE)
    return [
        CiCase(
            label="grep-run-id-given",
            argv=(CI, GREP, "FAILED", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT, UNIT)),
                log_answer(job=LINT, log=LINT_LOG),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
        ),
        CiCase(
            label="grep-the-listing-selection",
            argv=(CI, GREP, "FAILED", OPTION_BRANCH, DEFAULT_BRANCH, OPTION_STATUS, "failure"),
            exchanges=(
                page(
                    url=pipelines_url(per_page=DEFAULT_GREP_PAGE, filters=("ref=main", "status=failed")),
                    items=(pipeline_item(pipeline_id=NEWEST_PIPELINE, status=GITLAB_FAILED),),
                ),
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
        ),
        CiCase(
            label="grep-the-newest-run",
            argv=(CI, GREP, "FAILED"),
            exchanges=(
                page(
                    url=pipelines_url(per_page=DEFAULT_GREP_PAGE), items=(pipeline_item(pipeline_id=NEWEST_PIPELINE),)
                ),
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
        ),
        CiCase(
            label="grep-no-run",
            argv=(CI, GREP, "error"),
            exchanges=(page(url=pipelines_url(per_page=DEFAULT_GREP_PAGE), items=()),),
            printed=grep_document(),
            exit_code=EXIT_NO_HIT,
        ),
        CiCase(
            label="grep-a-match-on-the-last-line",
            argv=(CI, GREP, "Job failed", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TESTS_LOG_WITHOUT_FINAL_LINE_FEED),
            ),
            printed=grep_document(
                hits=[
                    hit(
                        run_id=NEWEST_PIPELINE,
                        job=UNIT,
                        log=TESTS_LOG_WITHOUT_FINAL_LINE_FEED,
                        line=TESTS_JOB_FAILED_LINE,
                    )
                ]
            ),
        ),
        CiCase(
            label="grep-context-at-the-log-ends",
            argv=(CI, GREP, "Running with|succeeded", newest, OPTION_CONTEXT, "2"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT,)), log_answer(job=LINT, log=LINT_LOG)),
            printed=grep_document(
                hits=[
                    hit(run_id=NEWEST_PIPELINE, job=LINT, log=LINT_LOG, line=1, context=2),
                    hit(run_id=NEWEST_PIPELINE, job=LINT, log=LINT_LOG, line=5, context=2),
                ]
            ),
        ),
        CiCase(
            label="grep-a-timestamped-log",
            argv=(CI, GREP, "^FAILED|100%$", newest, OPTION_CONTEXT, "1"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TIMESTAMPED_LOG),
            ),
            printed=grep_document(
                hits=[
                    hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TIMESTAMPED_LOG, line=4, context=1),
                    hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TIMESTAMPED_LOG, line=6, context=1),
                ]
            ),
        ),
        CiCase(
            label="grep-an-undecodable-byte",
            argv=(CI, GREP, "au lait", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT,)),
                log_answer(job=LINT, log=UNDECODABLE_LOG),
            ),
            printed=grep_document(hits=[hit(run_id=NEWEST_PIPELINE, job=LINT, log=UNDECODABLE_LOG, line=2)]),
        ),
    ]


def grep_scope_cases() -> List[CiCase]:
    """AC-3.2: every page of the jobs, ``--job``, ``--failed-only`` and ``--step``, the scopes matching part of a
    name."""
    newest = str(NEWEST_PIPELINE)
    return [
        CiCase(
            label="grep-jobs-over-two-pages",
            argv=(CI, GREP, "FAILED", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,), next_page="2"),
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(INTEGRATION,), page_number=2, next_page=""),
                log_answer(job=UNIT, log=TESTS_LOG),
                log_answer(job=INTEGRATION, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=[
                    *failed_hits(run_id=NEWEST_PIPELINE, job=UNIT),
                    *failed_hits(run_id=NEWEST_PIPELINE, job=INTEGRATION),
                ]
            ),
        ),
        CiCase(
            label="grep-job-scope",
            argv=(CI, GREP, "FAILED", newest, OPTION_JOB, "test"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT, UNIT)), log_answer(job=UNIT, log=TESTS_LOG)),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
            unrequested=(log_answer(job=LINT, log=TESTS_LOG),),
        ),
        CiCase(
            label="grep-failed-only",
            argv=(CI, GREP, "FAILED", newest, OPTION_FAILED_ONLY),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,), failed_only=True),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
        ),
        # Line 3 holds `python` in the `prepare_executor` section, which `script` does not search; line 4's context
        # line before it is that line all the same.
        CiCase(
            label="grep-step-scope",
            argv=(CI, GREP, "Executing|python", newest, OPTION_STEP, "script", OPTION_CONTEXT, "1"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)), log_answer(job=UNIT, log=TESTS_LOG)),
            printed=grep_document(
                hits=[
                    hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TESTS_LOG, line=4, context=1),
                    hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TESTS_LOG, line=5, context=1),
                ]
            ),
        ),
    ]


def grep_order_cases() -> List[CiCase]:
    """AC-3.5: the hits by run as selected (the run ids out of numeric order), by job as listed (in neither id nor name
    order, ascending or descending, over the two runs), by line."""
    first_run_jobs = (job_item(job_id=3006, name="unit-tests"), job_item(job_id=3005, name="integration-tests"))
    second_run_jobs = (job_item(job_id=3021, name="integration-tests"), job_item(job_id=3022, name="unit-tests"))
    exchanges: List[Exchange] = []
    hits: List[Any] = []
    for run_id, jobs in ((NEWEST_PIPELINE, first_run_jobs), (OLDEST_PIPELINE, second_run_jobs)):
        exchanges.append(jobs_page(pipeline_id=run_id, jobs=jobs))
        for job in jobs:
            exchanges.append(log_answer(job=job, log=TESTS_LOG))
            hits.extend(failed_hits(run_id=run_id, job=job))
    return [
        CiCase(
            label="grep-hits-by-run-job-and-line",
            argv=(CI, GREP, "FAILED", str(NEWEST_PIPELINE), str(OLDEST_PIPELINE), OPTION_MAX_RUNS, "2"),
            exchanges=tuple(exchanges),
            printed=grep_document(hits=hits),
        )
    ]


@pytest.mark.parametrize("case", params(cases=[*grep_selection_cases(), *grep_scope_cases(), *grep_order_cases()]))
def test_ci_grep_finds_the_lines(
    case: CiCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1 to AC-3.5 (D6, D7): the runs, jobs and logs read, and the hits printed."""
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


# --- ci grep: the bounds and the verdicts (design.md D6 steps 5 and 6; AC-4.2 to AC-4.6) ----------------------------


def grep_run_bound_cases() -> List[CiCase]:
    """AC-4.2: ``--max-runs`` met by the run ids given and by the listing's extra run; no request for a run past it."""
    return [
        CiCase(
            label="grep-max-runs-of-the-run-ids",
            argv=(
                *(CI, GREP, "FAILED", str(NEWEST_PIPELINE), str(OLDER_PIPELINE), str(OLDEST_PIPELINE)),
                *(OPTION_MAX_RUNS, "2"),
            ),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TESTS_LOG),
                jobs_page(pipeline_id=OLDER_PIPELINE, jobs=(OLDER_UNIT,)),
                log_answer(job=OLDER_UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=[
                    *failed_hits(run_id=NEWEST_PIPELINE, job=UNIT),
                    *failed_hits(run_id=OLDER_PIPELINE, job=OLDER_UNIT),
                ],
                cut=(OPTION_MAX_RUNS,),
            ),
            unrequested=(jobs_page(pipeline_id=OLDEST_PIPELINE, jobs=(OLDEST_UNIT,)),),
        ),
        CiCase(
            label="grep-max-runs-of-the-listing",
            argv=(CI, GREP, "FAILED"),
            exchanges=(
                page(
                    url=pipelines_url(per_page=DEFAULT_GREP_PAGE),
                    items=(pipeline_item(pipeline_id=NEWEST_PIPELINE), pipeline_item(pipeline_id=OLDER_PIPELINE)),
                ),
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT), cut=(OPTION_MAX_RUNS,)),
            unrequested=(jobs_page(pipeline_id=OLDER_PIPELINE, jobs=(OLDER_UNIT,)),),
        ),
        CiCase(
            label="grep-max-runs-and-max-hits",
            argv=(CI, GREP, "FAILED", str(NEWEST_PIPELINE), str(OLDER_PIPELINE), OPTION_MAX_HITS, "1"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT, lines=TESTS_FAILED_LINES[:1]),
                cut=(OPTION_MAX_RUNS, OPTION_MAX_HITS),
            ),
            unrequested=(
                log_answer(job=INTEGRATION, log=TESTS_LOG),
                jobs_page(pipeline_id=OLDER_PIPELINE, jobs=(OLDER_UNIT,)),
            ),
        ),
    ]


def grep_job_bound_cases() -> List[CiCase]:
    """AC-4.2: ``--max-jobs`` before a job's log and before a run's jobs listing; no cut when nothing remained."""
    newest = str(NEWEST_PIPELINE)
    return [
        CiCase(
            label="grep-max-jobs",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_JOBS, "1"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT), cut=(OPTION_MAX_JOBS,)),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
        CiCase(
            label="grep-max-jobs-before-a-jobs-listing",
            argv=(CI, GREP, "FAILED", newest, str(OLDER_PIPELINE), OPTION_MAX_RUNS, "2", OPTION_MAX_JOBS, "1"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)), log_answer(job=UNIT, log=TESTS_LOG)),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT), cut=(OPTION_MAX_JOBS,)),
            unrequested=(jobs_page(pipeline_id=OLDER_PIPELINE, jobs=(OLDER_UNIT,)),),
        ),
        CiCase(
            label="grep-max-jobs-with-nothing-left",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_JOBS, "1"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)), log_answer(job=UNIT, log=TESTS_LOG)),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT)),
        ),
    ]


def grep_hit_and_byte_bound_cases() -> List[CiCase]:
    """AC-4.2: ``--max-hits`` inside a log and before a request, ``--max-bytes`` after a log read whole, by more bytes
    than the bound and by exactly as many, three bounds met at one check; no cut when nothing remained."""
    newest = str(NEWEST_PIPELINE)
    job_failed = [hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TESTS_LOG, line=TESTS_JOB_FAILED_LINE)]
    return [
        CiCase(
            label="grep-max-hits-inside-a-log",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_HITS, "1"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT, lines=TESTS_FAILED_LINES[:1]),
                cut=(OPTION_MAX_HITS,),
            ),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
        CiCase(
            label="grep-max-hits-before-a-request",
            argv=(CI, GREP, "Job failed", newest, OPTION_MAX_HITS, "1"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=job_failed, cut=(OPTION_MAX_HITS,)),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
        CiCase(
            label="grep-max-hits-with-nothing-left",
            argv=(CI, GREP, "Job failed", newest, OPTION_MAX_HITS, "1"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT,)), log_answer(job=UNIT, log=TESTS_LOG)),
            printed=grep_document(hits=job_failed),
        ),
        # The first log holds more than ten bytes: it is searched in full, its second hit included, and the bound
        # stops the next read.
        CiCase(
            label="grep-max-bytes",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_BYTES, "10"),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT), cut=(OPTION_MAX_BYTES,)),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
        # The first log holds exactly `--max-bytes` bytes: the bytes read are at least the bound (D6 step 5), so it
        # stops the next read all the same.
        CiCase(
            label="grep-max-bytes-met-exactly",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_BYTES, str(len(TESTS_LOG.body))),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT), cut=(OPTION_MAX_BYTES,)),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
        CiCase(
            label="grep-three-bounds-at-one-check",
            argv=(
                *(CI, GREP, "Job failed", newest, OPTION_MAX_HITS, "1", OPTION_MAX_JOBS, "1"),
                *(OPTION_MAX_BYTES, "10"),
            ),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(UNIT, INTEGRATION)),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(hits=job_failed, cut=(OPTION_MAX_HITS, OPTION_MAX_JOBS, OPTION_MAX_BYTES)),
            unrequested=(log_answer(job=INTEGRATION, log=TESTS_LOG),),
        ),
    ]


def grep_verdict_cases() -> List[CiCase]:
    """AC-4.3 to AC-4.6: exit 0 with a hit, 10 without, 1 with an unretrievable log, a cut changing none of them."""
    newest = str(NEWEST_PIPELINE)
    missing = [unretrievable(run_id=NEWEST_PIPELINE, job=E2E)]
    three_jobs = jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(INTEGRATION, E2E, UNIT))
    return [
        CiCase(
            label="grep-one-hit-exits-0",
            argv=(CI, GREP, "Job failed", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT, UNIT)),
                log_answer(job=LINT, log=LINT_LOG),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=[hit(run_id=NEWEST_PIPELINE, job=UNIT, log=TESTS_LOG, line=TESTS_JOB_FAILED_LINE)]
            ),
        ),
        CiCase(
            label="grep-no-hit-exits-10",
            argv=(CI, GREP, "Traceback", newest),
            exchanges=(
                jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT, UNIT)),
                log_answer(job=LINT, log=LINT_LOG),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(),
            exit_code=EXIT_NO_HIT,
        ),
        CiCase(
            label="grep-a-log-answering-404-exits-1",
            argv=(CI, GREP, "FAILED", newest),
            exchanges=(
                three_jobs,
                log_answer(job=INTEGRATION, log=TESTS_LOG),
                log_not_found(job=E2E),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(
                hits=[
                    *failed_hits(run_id=NEWEST_PIPELINE, job=INTEGRATION),
                    *failed_hits(run_id=NEWEST_PIPELINE, job=UNIT),
                ],
                missing=missing,
            ),
            exit_code=EXIT_HOST_FAILURE,
        ),
        CiCase(
            label="grep-a-log-answering-404-and-no-hit-exits-1",
            argv=(CI, GREP, "Traceback", newest),
            exchanges=(
                three_jobs,
                log_answer(job=INTEGRATION, log=TESTS_LOG),
                log_not_found(job=E2E),
                log_answer(job=UNIT, log=TESTS_LOG),
            ),
            printed=grep_document(missing=missing),
            exit_code=EXIT_HOST_FAILURE,
        ),
        CiCase(
            label="grep-a-cut-keeps-exit-10",
            argv=(CI, GREP, "Traceback", newest, OPTION_MAX_JOBS, "1"),
            exchanges=(jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(LINT, UNIT)), log_answer(job=LINT, log=LINT_LOG)),
            printed=grep_document(cut=(OPTION_MAX_JOBS,)),
            exit_code=EXIT_NO_HIT,
            unrequested=(log_answer(job=UNIT, log=TESTS_LOG),),
        ),
        # The log answering 404 counts as a log request: the bound of two is met before the third job's log.
        CiCase(
            label="grep-a-cut-keeps-exit-1",
            argv=(CI, GREP, "FAILED", newest, OPTION_MAX_JOBS, "2"),
            exchanges=(three_jobs, log_answer(job=INTEGRATION, log=TESTS_LOG), log_not_found(job=E2E)),
            printed=grep_document(
                hits=failed_hits(run_id=NEWEST_PIPELINE, job=INTEGRATION), missing=missing, cut=(OPTION_MAX_JOBS,)
            ),
            exit_code=EXIT_HOST_FAILURE,
            unrequested=(log_answer(job=UNIT, log=TESTS_LOG),),
        ),
    ]


@pytest.mark.parametrize(
    "case",
    params(
        cases=[
            *grep_run_bound_cases(),
            *grep_job_bound_cases(),
            *grep_hit_and_byte_bound_cases(),
            *grep_verdict_cases(),
        ]
    ),
)
def test_ci_grep_bounds_and_verdicts(
    case: CiCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.2 to AC-4.6 (D6 steps 5 and 6): the requests end where a bound stops the search, the cut names the bounds,
    and the exit code is the verdict whatever the cut."""
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


def no_response_params() -> List[Any]:
    """What urllib raises when a request gets no response, with its text: sending it timed out (``do_open`` wraps the
    socket's ``OSError`` in a ``URLError``), the host closed the connection before the status line
    (``HTTPConnection.getresponse``, an ``OSError`` and an ``http.client.HTTPException``), and a status line that is not
    HTTP's (an ``http.client.HTTPException`` alone)."""
    return [
        pytest.param(
            urllib.error.URLError(reason=socket.timeout("timed out")), "<urlopen error timed out>", id="send-timed-out"
        ),
        pytest.param(
            http.client.RemoteDisconnected("Remote end closed connection without response"),
            "Remote end closed connection without response",
            id="remote-disconnected",
        ),
        pytest.param(
            http.client.BadStatusLine(line="SSH-2.0-OpenSSH_9.6"), "SSH-2.0-OpenSSH_9.6", id="bad-status-line"
        ),
    ]


def drop_the_answer(*, monkeypatch: pytest.MonkeyPatch, fake: Any, url: str, failure: Exception) -> None:
    """Let the request for ``url`` reach the fake host, which records it and takes its scripted answer from the queue,
    and then get no response: ``failure`` is raised in place of that answer, which is closed unread.

    ``FakeGitLab.script`` takes a status, headers and a body only, and ``FakeGitLab.serve`` either answers or raises
    ``AssertionError`` (an unscripted request), so no scripted exchange can end without a response. The failure is
    therefore raised from ``urllib.request.HTTPSHandler.https_open``: the one call that ``Transport._attempt``'s
    ``opener.open`` makes for an ``https`` URL, where urllib's own handler sends the request and reads the status line
    (``AbstractHTTPHandler.do_open``) and where the fake already answers. Every other request goes to the fake as
    before."""

    def open_or_drop(handler: urllib.request.BaseHandler, req: urllib.request.Request) -> Any:
        answer = fake.serve(request=req)
        if req.full_url != url:
            return answer
        answer.close()
        raise failure

    monkeypatch.setattr(target=urllib.request.HTTPSHandler, name="https_open", value=open_or_drop)


@pytest.mark.parametrize(("failure", "failure_text"), no_response_params())
def test_a_log_getting_no_response_is_unretrievable_with_a_null_status(
    failure: Exception,
    failure_text: str,
    project: Path,
    fake_gitlab: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.5 (D6 step 3, D8): the first job's log request gets no response, which the transport raises as a
    ``GitLabAPIError`` of status 0: the job is named in ``unretrievable`` with ``http_status`` null and the transport's
    message, the second job's log is still requested and its hits are printed, and the verb exits 1."""
    drop_the_answer(monkeypatch=monkeypatch, fake=fake_gitlab, url=trace_url(job_id=E2E[FIELD_ID]), failure=failure)
    case = CiCase(
        label="grep-a-log-getting-no-response-exits-1",
        argv=(CI, GREP, "FAILED", str(NEWEST_PIPELINE)),
        exchanges=(
            jobs_page(pipeline_id=NEWEST_PIPELINE, jobs=(E2E, UNIT)),
            log_answer(job=E2E, log=TESTS_LOG),
            log_answer(job=UNIT, log=TESTS_LOG),
        ),
        printed=grep_document(
            hits=failed_hits(run_id=NEWEST_PIPELINE, job=UNIT),
            missing=[unanswered(run_id=NEWEST_PIPELINE, job=E2E, failure_text=failure_text)],
        ),
        exit_code=EXIT_HOST_FAILURE,
    )
    run_case(case=case, project=project, fake=fake_gitlab, capsys=capsys)


# --- The usage (design.md D9; AC-7.2) --------------------------------------------------------------------------------

# A usage line of the entry script's docstring; an entry runs from it to the next usage line or the usage's end.
USAGE_LINE_PREFIX = "python scripts/gitlab_wrapper.py "
CI_VERBS = (RUNS, GREP)
USAGE_EXIT_CODES = (EXIT_OK, EXIT_HOST_FAILURE, EXIT_USAGE, EXIT_UNSUPPORTED, EXIT_NO_HIT)
# Where an entry starts naming exit codes, and a number standing alone after it.
EXIT_WORD = re.compile(pattern=r"\bexit", flags=re.IGNORECASE)
STANDALONE_NUMBER = re.compile(pattern=r"(?<![\w.-])\d+(?![\w.])")


def subcommand_parser(*, parser: argparse.ArgumentParser, name: str) -> Optional[argparse.ArgumentParser]:
    """The parser of the subcommand ``name`` of ``parser``; ``None`` when it has none of that name."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            chosen = action.choices.get(name)
            if chosen is not None:
                return chosen
    return None


def usage_entry(*, usage: str, verb: str) -> Optional[str]:
    """The usage entry of ``verb`` (``ci runs``): the usage line naming it and the lines after it, up to the next usage
    line or the end of the usage block (a blank line); ``None`` when no usage line names it."""
    lines = [line.strip() for line in usage.splitlines()]
    named = re.compile(pattern=rf"{re.escape(pattern=USAGE_LINE_PREFIX)}{re.escape(pattern=verb)}(?!\S)")
    for index, line in enumerate(lines):
        if not named.match(string=line):
            continue
        entry = [line]
        for following in lines[index + 1 :]:
            if not following or following.startswith(USAGE_LINE_PREFIX):
                break
            entry.append(following)
        return LINE_FEED.join(entry)
    return None


def named_exit_codes(*, entry: str) -> FrozenSet[int]:
    """The numbers ``entry`` names once it speaks of exit codes."""
    found = EXIT_WORD.search(string=entry)
    if found is None:
        return frozenset()
    return frozenset(int(number) for number in STANDALONE_NUMBER.findall(string=entry[found.start() :]))


def test_the_usage_names_every_ci_option_and_exit_code() -> None:
    """AC-7.2 (D9): the docstring holds a ``ci runs`` and a ``ci grep`` usage entry, each naming every option string
    its verb's parser holds but ``-h``/``--help``; together they name the exit codes 0, 1, 2, 5 and 10."""
    wrapper = fixtures.load_wrapper(module_name=WRAPPER_MODULE)
    usage = wrapper.__doc__
    assert isinstance(usage, str), "the GitLab entry script has no module docstring"
    ci_parser = subcommand_parser(parser=wrapper.build_parser(), name=CI)
    assert ci_parser is not None, "the GitLab entry script's parser has no `ci` group"
    codes: FrozenSet[int] = frozenset()
    for verb in CI_VERBS:
        verb_parser = subcommand_parser(parser=ci_parser, name=verb)
        assert verb_parser is not None, f"the `ci` group has no `{verb}` verb"
        entry = usage_entry(usage=usage, verb=f"{CI} {verb}")
        assert entry is not None, f"no usage line of the GitLab entry script names `{CI} {verb}`"
        options = [
            option for action in verb_parser._actions for option in action.option_strings if option not in HELP_OPTIONS
        ]
        assert options, f"`{CI} {verb}` holds no option string"
        missing = [option for option in options if not word_pattern(word=option).search(string=entry)]
        assert missing == [], f"the `{CI} {verb}` usage entry does not name {missing}:\n{entry}"
        codes |= named_exit_codes(entry=entry)
    missing_codes = [code for code in USAGE_EXIT_CODES if code not in codes]
    assert missing_codes == [], f"the `{CI}` usage entries do not name the exit codes {missing_codes}"
