"""The ``ci`` group of the GitHub wrapper (issue #85, design.md D2, D3 and D5 to D7): ``ci runs``, which lists runs by
server-side filters, and ``ci grep``, which searches the selected jobs' whole logs locally, bounded.

``register`` adds the nested ``ci`` group with its two verbs, as ``commands/claim.py`` ``register`` adds ``issue``:
``subparsers.add_parser`` for the group, ``add_subparsers(dest=..., required=True)`` for its verbs, whose arguments are
the forge-neutral contract's (``_ci_contract.add_runs_arguments`` and ``add_grep_arguments``, one parser on both
wrappers). The group lives in a module of its own because ``ci.py`` holds the fork-pinned flat verbs. Each verb carries
its handler as ``handler``, which the entry script calls as ``handler(transport=..., owner=..., repo=..., args=...)``:
``cmd_ci_runs`` and ``cmd_ci_grep`` first make D4's handler checks, before any request (run ids together with a run
filter: exit 2; a vocabulary name GitHub has no value to send for: exit 5, one error record naming the name and the
forge), then build ``GitHubCiForge``, write the contract driver's document (``runs_document``, ``search_document``)
with ``_common.print_json`` and return the driver's exit code. A failed runs, workflows or jobs request propagates as
``GitHubAPIError``: nothing on standard output, exit 1 (the entry script's ``_run_command``).

``GitHubCiForge`` is GitHub's ``CiForge`` (the Strategy of the contract):

- ``runs``: the pages of ``actions/list-workflow-runs-for-repo`` (``registry.pages``, a page asked for only when the
  previous one is used up), its query ``per_page`` and, for each given filter, ``branch``, ``head_sha``, ``event`` and
  ``status`` (D3's GitHub values), ``actor`` and one ``created`` value (D3: ``<from>..<to>``, ``>=<from>`` or
  ``<=<to>``, each end ``YYYY-MM-DDTHH:MM:SS+00:00``). With ``--workflow``, the pages of ``actions/list-repo-workflows``
  (``per_page=100``) are read first until a workflow's ``id`` as text or the file name of its ``path`` equals the
  value; none does, and no run is requested; else ``actions/list-workflow-runs`` with ``workflow_id`` the value as
  given. Each run is a row of D8's keys by D5's map, its status the run's ``conclusion`` when its ``status`` is
  ``completed`` and a conclusion is set, else its ``status``, and its event, each printed as its vocabulary name.
- ``jobs``: every page of ``actions/list-jobs-for-workflow-run``, ``filter=latest`` and ``per_page=100``; with
  ``failed_only`` the jobs whose conclusion is in ``ci.py`` ``FAILED_JOB_CONCLUSIONS``.
- ``read_log``: ``ci.py`` ``_download_job_log``, the logs record through ``Transport.download``, which follows the
  ``302`` to the storage host without the credential. A ``GitHubAPIError`` is a ``LogRead`` with its status code and
  message; an ``http.client.HTTPException`` or ``OSError`` raised while the log is fetched one with no status.
- ``log_lines``: ``github_log_lines`` (D7).

``github_log_lines`` gives the lines of a decoded job log: the contract's ``split_log``, GitHub's line prefix (a UTC
timestamp and one space) removed, then ``strip_ansi``; ``##[group]``, ``##[endgroup]`` and ``##[error]`` stay. A
line's step is read from the job's ``steps`` with a forward cursor over the steps with a readable ``started_at``, in
``number`` order, their times cut to the second: for a line of second ``t`` the cursor moves on while its step
completed before ``t`` and a later step exists, and the line belongs to the cursor's step when that step started at
most at ``t`` and is running or completed at ``t`` or later, else to none. A line without a timestamp belongs to the
previous line's step (none for the first line).

Every record id, path, query and field constant and JSON-shape helper this module reads is imported from ``ci.py`` or
``_common.py``, where it is defined; ``ci.py`` is not changed (UB-1). Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import http.client
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

from github_api import registry
from github_api.commands._ci_contract import (
    ARG_RUN_IDS,
    EVENT_VOCABULARY,
    KEY_BRANCH,
    KEY_CREATED_AT,
    KEY_EVENT,
    KEY_HEAD_SHA,
    KEY_ID,
    KEY_STATUS,
    KEY_URL,
    KEY_WORKFLOW,
    METAVAR_RUN_ID,
    STATUS_VOCABULARY,
    CiError,
    CiForge,
    CiUsageError,
    Forge,
    Job,
    LogLine,
    LogRead,
    RunFilters,
    add_grep_arguments,
    add_runs_arguments,
    runs_document,
    search_document,
    split_log,
    strip_ansi,
)
from github_api.commands._common import FIELD_CONCLUSION, FIELD_NAME, FIELD_NUMBER, FIELD_STATUS, print_json
from github_api.commands.ci import (
    FAILED_JOB_CONCLUSIONS,
    FIELD_COMPLETED_AT,
    FIELD_HTML_URL,
    FIELD_ID,
    FIELD_STARTED_AT,
    FIELD_STEPS,
    JOBS_FILTER_LATEST,
    JOBS_PER_PAGE,
    OP_LIST_REPO_WORKFLOWS,
    OP_LIST_RUN_JOBS,
    OP_LIST_RUNS_FOR_REPO,
    OP_LIST_WORKFLOW_RUNS,
    PATH_WORKFLOW_ID,
    QUERY_FILTER,
    QUERY_PER_PAGE,
    QUERY_STATUS,
    RUN_STATUS_COMPLETED,
    _download_job_log,
    _json_object,
    _parse_timestamp,
    _repository_params,
    _run_params,
)
from github_api.errors import GitHubAPIError
from github_api.transport import Transport

logger = logging.getLogger(__name__)

#: What a subparser's ``handler`` is: called with ``transport``, ``owner``, ``repo`` and ``args``; returns an exit code.
Handler = Callable[..., Optional[int]]
#: A contract driver, ``runs_document`` or ``search_document``: called with ``forge`` and ``args``; returns D8's
#: document and the exit code.
Driver = Callable[..., Tuple[Dict[str, Any], int]]

CMD_CI_GROUP = "ci"
CMD_CI_RUNS = "runs"
CMD_CI_GREP = "grep"
#: The ``argparse`` ``dest`` of the verb chosen inside the ``ci`` group.
DEST_CI_SUBCOMMAND = "ci_subcommand"
CI_GROUP_HELP = "CI runs and job-log search: 'ci runs [RUN FILTERS] [--limit N]', 'ci grep PATTERN [RUN_ID ...] ...'"
CI_RUNS_HELP = (
    "List runs by server-side filters as one JSON document (id, workflow, branch, head_sha, event, status, created_at, "
    "url) and the cut: exit 0, 1 API error, 2 usage, 5 a name GitHub has no value for"
)
CI_GREP_HELP = (
    "Search the selected runs' job logs line by line, bounded, as one JSON document of hits, unretrievable logs and "
    "the cut: exit 0 a hit, 10 no hit, 1 an unreadable log or API error, 2 usage, 5 a name GitHub has no value for"
)

# GitHub's fields of a run (docs.github.com "List workflow runs for a repository") and of a workflow ("List repository
# workflows") that D5 reads beside ``ci.py``'s and ``_common.py``'s.
FIELD_HEAD_BRANCH = "head_branch"
FIELD_HEAD_SHA = "head_sha"
FIELD_EVENT = "event"
FIELD_CREATED_AT = "created_at"
FIELD_PATH = "path"
# The run listings' filter names (rest/actions.md "List workflow runs for a repository"; D5) beside ``ci.py``'s
# ``per_page`` and ``status``.
QUERY_BRANCH = "branch"
QUERY_HEAD_SHA = "head_sha"
QUERY_EVENT = "event"
QUERY_ACTOR = "actor"
QUERY_CREATED = "created"
#: The workflows are read 100 a page (D5), the largest page GitHub serves.
WORKFLOWS_PER_PAGE = 100
# D3's ``created`` value: the search syntax's range and its open ends, each instant UTC to the second.
CREATED_RANGE_SEPARATOR = ".."
CREATED_FROM_PREFIX = ">="
CREATED_TO_PREFIX = "<="
INSTANT_TIMESPEC = "seconds"
# What a message names as read when an item is not a JSON object.
WHAT_RUN = "workflow run"
WHAT_WORKFLOW = "workflow"
WHAT_JOB = "job"

#: GitHub's prefix of a job log line (D7): its UTC time, a fraction of any length or none, ``Z`` and one space.
GITHUB_LINE_PREFIX = re.compile(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z ")
#: The prefix's time to the second, ``YYYY-MM-DDTHH:MM:SS``: Python 3.9's ``datetime.fromisoformat`` reads a three- or
#: six-digit fraction only, and GitHub writes seven.
LINE_SECOND_LENGTH = 19
NO_MICROSECONDS = 0


def _instant_text(*, instant: datetime) -> str:
    """``instant``, an aware UTC instant (``_ci_contract.instant``), written ``YYYY-MM-DDTHH:MM:SS+00:00``."""
    return instant.isoformat(timespec=INSTANT_TIMESPEC)


def _created_value(*, start: Optional[datetime], end: Optional[datetime]) -> Optional[str]:
    """D3's ``created`` value of the created range: both ends ``<from>..<to>``, only the start ``>=<from>``, only the
    end ``<=<to>``, each instant UTC to the second; ``None`` when neither end is given."""
    if start is not None and end is not None:
        return f"{_instant_text(instant=start)}{CREATED_RANGE_SEPARATOR}{_instant_text(instant=end)}"
    if start is not None:
        return f"{CREATED_FROM_PREFIX}{_instant_text(instant=start)}"
    if end is not None:
        return f"{CREATED_TO_PREFIX}{_instant_text(instant=end)}"
    return None


def _vocabulary_name(*, value: Any, names: Callable[..., str]) -> Optional[str]:
    """``value`` as the vocabulary name ``names`` gives it (``Vocabulary.name_of`` on GitHub); ``None`` stays null."""
    return None if value is None else names(value=str(value), forge=Forge.GITHUB)


def _printed_status(*, run: Mapping[str, Any]) -> Optional[str]:
    """D3's printed status of ``run``: its ``conclusion`` when its ``status`` is ``completed`` and a conclusion is set,
    else its ``status``, as its vocabulary name."""
    status = run.get(FIELD_STATUS)
    conclusion = run.get(FIELD_CONCLUSION)
    value = conclusion if status == RUN_STATUS_COMPLETED and conclusion else status
    return _vocabulary_name(value=value, names=STATUS_VOCABULARY.name_of)


def _run_row(*, run: Mapping[str, Any]) -> Dict[str, Any]:
    """D8's row of ``run`` by D5's map, in D8's key order."""
    return {
        KEY_ID: run.get(FIELD_ID),
        KEY_WORKFLOW: run.get(FIELD_NAME),
        KEY_BRANCH: run.get(FIELD_HEAD_BRANCH),
        KEY_HEAD_SHA: run.get(FIELD_HEAD_SHA),
        KEY_EVENT: _vocabulary_name(value=run.get(FIELD_EVENT), names=EVENT_VOCABULARY.name_of),
        KEY_STATUS: _printed_status(run=run),
        KEY_CREATED_AT: run.get(FIELD_CREATED_AT),
        KEY_URL: run.get(FIELD_HTML_URL),
    }


def _names_the_workflow(*, workflow: Mapping[str, Any], value: str) -> bool:
    """Whether ``value`` is ``workflow``'s ``id`` as text or the file name of its ``path``, as ``workflow_id`` takes
    either (D5)."""
    workflow_id = workflow.get(FIELD_ID)
    if workflow_id is not None and str(workflow_id) == value:
        return True
    file_name = PurePosixPath(str(workflow.get(FIELD_PATH) or "")).name  # positional: PurePosixPath takes its segments
    return bool(file_name) and file_name == value


@dataclass(frozen=True)
class TimedStep:
    """A step of a job with a readable ``started_at``, as D7's attribution reads it: its number and name, and its start
    and completion cut to the second, the completion ``None`` while it runs."""

    number: int
    name: Optional[str]
    started: datetime
    completed: Optional[datetime]

    def completed_before(self, *, second: datetime) -> bool:
        """Whether the step completed before ``second``: the cursor moves on past it."""
        return self.completed is not None and self.completed < second

    def holds(self, *, second: datetime) -> bool:
        """Whether a line of ``second`` belongs to the step: it started at most at ``second`` and is running or
        completed at ``second`` or later."""
        return self.started <= second and (self.completed is None or self.completed >= second)


def _to_the_second(*, value: Any) -> Optional[datetime]:
    """A step's time as ``ci.py`` ``_parse_timestamp`` reads it, cut to the second; ``None`` when it is not a text that
    reads as a time (null, blank, or unparseable)."""
    if not isinstance(value, str):
        return None
    parsed = _parse_timestamp(value=value)
    return None if parsed is None else parsed.replace(microsecond=NO_MICROSECONDS)


def _timed_steps(*, job: Job) -> List[TimedStep]:
    """The steps of ``job``'s item with a ``started_at`` that reads as a time and an integer ``number``, in ``number``
    order (D7)."""
    timed: List[TimedStep] = []
    for step in job.item.get(FIELD_STEPS) or []:
        if not isinstance(step, dict):
            continue
        number = step.get(FIELD_NUMBER)
        started = _to_the_second(value=step.get(FIELD_STARTED_AT))
        if not isinstance(number, int) or started is None:
            continue
        completed = _to_the_second(value=step.get(FIELD_COMPLETED_AT))
        timed.append(TimedStep(number=number, name=step.get(FIELD_NAME), started=started, completed=completed))
    return sorted(timed, key=lambda step: step.number)


class StepCursor:
    """D7's forward cursor over a job's timed steps, in ``number`` order, for lines whose seconds do not decrease (a
    job log's order)."""

    def __init__(self, *, steps: Sequence[TimedStep]) -> None:
        self._steps = list(steps)
        self._index = 0

    def step_at(self, *, second: datetime) -> Optional[str]:
        """The name of the step a line of ``second`` belongs to, ``None`` for none: the cursor moves on while its step
        completed before ``second`` and a later step exists; the line belongs to the cursor's step when that step
        holds ``second``."""
        if not self._steps:
            return None
        while self._index < len(self._steps) - 1 and self._steps[self._index].completed_before(second=second):
            self._index += 1
        step = self._steps[self._index]
        return step.name if step.holds(second=second) else None


def _line_second(*, prefix: str) -> Optional[datetime]:
    """The second of a line's ``prefix``: its first 19 characters read as UTC (``_parse_timestamp`` reads a time
    without an offset as UTC); ``None`` when they do not read as a time."""
    return _parse_timestamp(value=prefix[:LINE_SECOND_LENGTH])


def github_log_lines(*, text: str, job: Job) -> List[LogLine]:
    """The lines of ``job``'s decoded log ``text`` (D7): numbered from one over ``split_log``, each without GitHub's
    line prefix and then without its ANSI control sequences, and attributed to the step ``StepCursor`` gives its
    second; a line without a prefix, or whose prefix does not read as a time, belongs to the previous line's step
    (none for the first line)."""
    cursor = StepCursor(steps=_timed_steps(job=job))
    lines: List[LogLine] = []
    step: Optional[str] = None
    for number, raw in enumerate(split_log(text=text), start=1):
        body = raw
        prefix = GITHUB_LINE_PREFIX.match(string=raw)
        if prefix is not None:
            body = raw[prefix.end() :]
            second = _line_second(prefix=prefix.group(0))
            if second is not None:
                step = cursor.step_at(second=second)
        lines.append(LogLine(number=number, text=strip_ansi(text=body), step=step))
    return lines


class GitHubCiForge(CiForge):
    """GitHub's ``CiForge`` (D2): the runs, jobs and job logs of the repository ``owner``/``repo`` through
    ``transport``."""

    def __init__(self, *, transport: Transport, owner: str, repo: str) -> None:
        self._transport = transport
        self._owner = owner
        self._repo = repo

    @property
    def forge(self) -> Forge:
        """GitHub: the column of D3's tables, and the forge a message names."""
        return Forge.GITHUB

    def _runs_query(self, *, filters: RunFilters, per_page: int) -> Dict[str, Any]:
        """The runs listing's query: ``per_page`` and each given filter in GitHub's form (D3, D5)."""
        query: Dict[str, Any] = {QUERY_PER_PAGE: per_page}
        for name, given in (
            (QUERY_BRANCH, filters.branch),
            (QUERY_HEAD_SHA, filters.sha),
            (QUERY_ACTOR, filters.actor),
        ):
            if given is not None:
                query[name] = given
        if filters.event is not None:
            query[QUERY_EVENT] = EVENT_VOCABULARY.forge_value(name=filters.event, forge=self.forge)
        if filters.status is not None:
            query[QUERY_STATUS] = STATUS_VOCABULARY.forge_value(name=filters.status, forge=self.forge)
        created = _created_value(start=filters.created_from, end=filters.created_to)
        if created is not None:
            query[QUERY_CREATED] = created
        return query

    def _workflow_is_listed(self, *, value: str) -> bool:
        """Whether a workflow of ``actions/list-repo-workflows``, its pages read 100 at a time until one matches, has
        ``value`` as its id or file name (D5)."""
        workflows = registry.pages(
            transport=self._transport,
            operation_id=OP_LIST_REPO_WORKFLOWS,
            path_params=_repository_params(owner=self._owner, repo=self._repo),
            query={QUERY_PER_PAGE: WORKFLOWS_PER_PAGE},
        )
        return any(
            _names_the_workflow(workflow=_json_object(data=workflow, what=WHAT_WORKFLOW), value=value)
            for workflow in workflows
        )

    def runs(self, *, filters: RunFilters, per_page: int) -> Iterator[Dict[str, Any]]:
        """The runs ``filters`` select as D8's rows, in GitHub's list order, a page fetched only when the previous one
        is used up (D5); with ``--workflow``, nothing when no workflow has it as its id or file name."""
        query = self._runs_query(filters=filters, per_page=per_page)
        path_params = _repository_params(owner=self._owner, repo=self._repo)
        operation_id = OP_LIST_RUNS_FOR_REPO
        if filters.workflow is not None:
            if not self._workflow_is_listed(value=filters.workflow):
                return
            path_params[PATH_WORKFLOW_ID] = filters.workflow
            operation_id = OP_LIST_WORKFLOW_RUNS
        for run in registry.pages(
            transport=self._transport, operation_id=operation_id, path_params=path_params, query=query
        ):
            yield _run_row(run=_json_object(data=run, what=WHAT_RUN))

    def jobs(self, *, run_id: int, failed_only: bool) -> List[Job]:
        """Every job of the run's latest attempt, every page of ``actions/list-jobs-for-workflow-run``
        (``filter=latest``, ``per_page=100``) read, in listed order; with ``failed_only`` only those whose conclusion is
        in ``FAILED_JOB_CONCLUSIONS`` (D6 step 2)."""
        items = registry.pages(
            transport=self._transport,
            operation_id=OP_LIST_RUN_JOBS,
            path_params=_run_params(owner=self._owner, repo=self._repo, run_id=run_id),
            query={QUERY_FILTER: JOBS_FILTER_LATEST, QUERY_PER_PAGE: JOBS_PER_PAGE},
        )
        listed = [_json_object(data=item, what=WHAT_JOB) for item in items]
        return [
            Job(id=item[FIELD_ID], name=item[FIELD_NAME], item=item)
            for item in listed
            if not failed_only or item.get(FIELD_CONCLUSION) in FAILED_JOB_CONCLUSIONS
        ]

    def read_log(self, *, job: Job) -> LogRead:
        """The job's whole log (D6 step 3) through ``_download_job_log``; a ``GitHubAPIError`` is returned with its
        status code and message, an ``http.client.HTTPException`` or ``OSError`` raised while the log is fetched with
        no status."""
        try:
            body = _download_job_log(transport=self._transport, owner=self._owner, repo=self._repo, job_id=job.id)
        except GitHubAPIError as error:
            return LogRead(http_status=error.status_code, message=str(error))
        except (http.client.HTTPException, OSError) as error:
            return LogRead(http_status=None, message=str(error))
        return LogRead(body=body)

    def log_lines(self, *, text: str, job: Job) -> List[LogLine]:
        """The lines of the job's decoded log ``text``: ``github_log_lines`` (D7)."""
        return github_log_lines(text=text, job=job)


def _refuse_before_any_request(*, args: argparse.Namespace, forge: Forge) -> None:
    """D4's handler checks, before any request: run ids given together with a run filter raise ``CiUsageError``
    (exit 2); a ``--status`` or ``--event`` name ``forge`` has no value to send for raises ``CiUnsupportedError``
    (exit 5), its message naming the name and the forge."""
    filters = RunFilters.from_args(args=args)
    if getattr(args, ARG_RUN_IDS, None) and filters.any_given():
        raise CiUsageError(
            message=f"{METAVAR_RUN_ID} and a run filter were given together: give run ids or run filters, not both; "
            "nothing was sent"
        )
    if filters.status is not None:
        STATUS_VOCABULARY.forge_value(name=filters.status, forge=forge)
    if filters.event is not None:
        EVENT_VOCABULARY.forge_value(name=filters.event, forge=forge)


def _run_verb(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace, driver: Driver) -> int:
    """Make D4's handler checks (a refusal is logged and exits its code, nothing sent), then run ``driver`` on
    ``GitHubCiForge``, print its document with ``print_json`` and return its exit code."""
    forge = GitHubCiForge(transport=transport, owner=owner, repo=repo)
    try:
        _refuse_before_any_request(args=args, forge=forge.forge)
    except CiError as refusal:
        logger.error("%s", refusal)
        return refusal.exit_code
    document, exit_code = driver(forge=forge, args=args)
    print_json(value=document)
    return exit_code


def cmd_ci_runs(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> int:
    """``ci runs``: print the runs the run filters select, at most ``--limit``, and the cut (D5, D8)."""
    return _run_verb(transport=transport, owner=owner, repo=repo, args=args, driver=runs_document)


def cmd_ci_grep(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> int:
    """``ci grep``: print the hits of ``PATTERN`` in the selected runs' job logs, the unretrievable logs and the cut;
    exit 1 when a log could not be read, else 0 for a hit and 10 for none (D6, D8)."""
    return _run_verb(transport=transport, owner=owner, repo=repo, args=args, driver=search_document)


def _add_verb(
    *,
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
    name: str,
    help_text: str,
    add_arguments: Callable[..., None],
    handler: Handler,
) -> None:
    """The verb ``name`` with the contract's arguments (``add_arguments(parser=...)``), carrying ``handler`` as
    ``handler``."""
    parser = subparsers.add_parser(name=name, help=help_text)
    add_arguments(parser=parser)
    parser.set_defaults(handler=handler)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the nested ``ci`` group, with ``ci runs`` and ``ci grep``, to the entry script's ``subparsers``."""
    group = subparsers.add_parser(name=CMD_CI_GROUP, help=CI_GROUP_HELP)
    nested = group.add_subparsers(dest=DEST_CI_SUBCOMMAND, required=True)
    _add_verb(
        subparsers=nested,
        name=CMD_CI_RUNS,
        help_text=CI_RUNS_HELP,
        add_arguments=add_runs_arguments,
        handler=cmd_ci_runs,
    )
    _add_verb(
        subparsers=nested,
        name=CMD_CI_GREP,
        help_text=CI_GREP_HELP,
        add_arguments=add_grep_arguments,
        handler=cmd_ci_grep,
    )
