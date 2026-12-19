"""The ``ci`` group of the GitLab wrapper (issue #85, design.md D2, D3 and D5 to D7)::

    ci runs [RUN FILTERS] [--limit N]       the runs the run filters select, newest first, as one JSON document
    ci grep PATTERN [RUN_ID ...] [RUN FILTERS] [--job REGEX] [--step REGEX] [--failed-only] [--context N]
            [--max-runs N] [--max-jobs N] [--max-hits N] [--max-bytes N]
                                            the selected pipelines' job logs searched line by line, bounded

``register`` adds the group with ``_common.add_group`` and its two verbs with ``add_command``, each verb's arguments the
forge-neutral contract's (``_ci_contract.add_runs_arguments`` and ``add_grep_arguments``, one parser on both wrappers).
The entry script calls a verb's handler as ``handler(transport=..., project=..., in_progress_label=..., args=...)``:
``ci_runs`` and ``ci_grep`` first make D4's handler checks, before any request (run ids together with a run filter:
exit 2; a vocabulary name GitLab has no value to send for: exit 5, one error record naming the name and the forge),
then build ``GitLabCiForge``, write the contract driver's document (``runs_document``, ``search_document``) with
``_common.print_json`` and return the driver's exit code. A failed pipelines or jobs request propagates as
``GitLabAPIError``: nothing on standard output, exit 1 (the entry script's ``main``).

``GitLabCiForge`` is GitLab's ``CiForge`` (the Strategy of the contract), composing the ``verify`` family's records by
id through ``gitlab_api.registry``:

- ``runs``: the pages of ``verify#list-project-pipelines`` (``registry.pages``, a page fetched only when the previous
  one is used up), its query ``order_by=id``, ``sort=desc`` (newest first, as ``pipeline.py`` ``_newest_pipelines``),
  ``per_page`` and, for each given filter, ``name``, ``ref``, ``sha``, ``source`` and ``status`` (D3's GitLab values),
  ``username``, ``created_after`` and ``created_before`` (each end ``YYYY-MM-DDTHH:MM:SSZ``); the transport adds
  ``page``. Each pipeline is a row of D8's keys by D5's map, its ``source`` and ``status`` printed as their vocabulary
  names. A pipeline name no pipeline carries lists nothing.
- ``jobs``: every page of ``verify#list-all-jobs-by-pipeline``, without ``include_retried`` (the latest attempt of each
  job) and with ``scope[]=failed`` for ``failed_only``; the transport adds ``per_page=100``.
- ``read_log``: ``registry.send`` of ``verify#retrieve-a-log-file-for-a-job``, its body's bytes. A ``GitLabAPIError``
  is a ``LogRead`` with its status, GitLab's ``0`` (no response came) as ``None``, and its message.
- ``log_lines``: ``gitlab_log_lines`` (D7).

``gitlab_log_lines`` gives the lines of a decoded job log: the contract's ``split_log``; then the line header GitLab
Runner writes with ``FF_TIMESTAMPS`` removed at the line's start and directly after a CR inside it; then the section
markers as GitLab's ``build_trace_section_regex`` reads them, each with an ``\\e[0K`` directly before it, removed and
applied in order to a stack of open sections (a start pushes its name; an end pops back to and including the open
section it names; an end naming none is ignored); then ``strip_ansi``. A line belongs to the outermost section open
after its markers are applied; a line whose markers close every open section to the outermost one it closed; else to
none.

Every record id, path and field constant and JSON-shape helper this module reads beside its own is imported from
``pipeline.py``, ``_common.py`` or ``issue.py``, where it is defined; ``pipeline.py`` is not changed (UB-1). Standard
library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import logging
import re
from datetime import datetime
from typing import TYPE_CHECKING, Any, Callable, Dict, Iterator, List, Mapping, Optional, Tuple

from gitlab_api import registry
from gitlab_api.commands._ci_contract import (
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
    Vocabulary,
    add_grep_arguments,
    add_runs_arguments,
    runs_document,
    search_document,
    split_log,
    strip_ansi,
)
from gitlab_api.commands._common import PATH_PROJECT, add_command, add_group, print_json
from gitlab_api.commands.issue import FIELD_USERNAME
from gitlab_api.commands.pipeline import (
    FIELD_NAME,
    FIELD_ORDER_BY,
    FIELD_PER_PAGE,
    FIELD_SCOPE,
    FIELD_SORT,
    FIELD_STATUS,
    FIELD_WEB_URL,
    OP_JOB_TRACE,
    OP_LIST_JOBS,
    OP_LIST_PIPELINES,
    ORDER_BY_ID,
    PATH_JOB_ID,
    PATH_PIPELINE_ID,
    SCOPE_FAILED,
    SORT_DESCENDING,
    _integer_id,
    _json_object,
)
from gitlab_api.errors import GitLabAPIError

if TYPE_CHECKING:
    from gitlab_api.commands._common import SubParsers
    from gitlab_api.transport import Transport

logger = logging.getLogger(name=__name__)

#: A contract driver, ``runs_document`` or ``search_document``: called with ``forge`` and ``args``; returns D8's
#: document and the exit code.
Driver = Callable[..., Tuple[Dict[str, Any], int]]

GROUP = "ci"
VERB_RUNS = "runs"
VERB_GREP = "grep"
HELP_GROUP = "GitLab CI/CD runs and job-log search: list pipelines by filters, search their jobs' logs"
HELP_RUNS = (
    "list pipelines by server-side filters as one JSON document (id, workflow, branch, head_sha, event, status, "
    "created_at, url) and the cut: exit 0, 1 API error, 2 usage, 5 a name GitLab has no value for"
)
HELP_GREP = (
    "search the selected pipelines' job logs line by line, bounded, as one JSON document of hits, unretrievable logs "
    "and the cut: exit 0 a hit, 10 no hit, 1 an unreadable log or API error, 2 usage, 5 a name GitLab has no value for"
)

# The pipeline listing's filters and fields (rest/verify.md "List project pipelines"; D5) beside `pipeline.py`'s and
# `issue.py`'s.
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_SOURCE = "source"
FIELD_CREATED_AT = "created_at"
FIELD_CREATED_AFTER = "created_after"
FIELD_CREATED_BEFORE = "created_before"
#: D3's created end on GitLab: one UTC instant to the second (rest/verify.md: datetime).
CREATED_INSTANT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
#: ``GitLabAPIError.status_code`` when no response came (``errors.py``); printed as ``null`` (D8).
NO_RESPONSE_STATUS = 0

#: The line header GitLab Runner writes when timestamps are on (D7; gitlab-org/gitlab merge request !154561): an RFC
#: 3339 UTC timestamp with six fraction digits, a space, the stream number, the stream type and the full-line type,
#: at the line's start or directly after a CR inside it, as GitLab's ``Ansi2json`` converter consumes it.
RUNNER_LINE_HEADER = re.compile(
    pattern=r"(?:^|(?<=\r))\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z [0-9a-f]{2}[OE][+ ]", flags=re.ASCII
)
#: A section marker as GitLab's ``build_trace_section_regex`` reads it (D7; gitlab-org/gitlab ``lib/gitlab/regex.rb``),
#: with the ``\e[0K`` directly before it when one is there: ``section_start`` or ``section_end``, ``:`` digits, ``:`` a
#: name of letters, digits, ``_``, ``.`` or ``-``, an optional option list (``logs_section_options_regex``, the space
#: after a comma optional), then ``\r\e[0K``. ``re.ASCII`` reads ``\d`` and ``\w`` as Ruby does.
SECTION_MARKER = re.compile(
    pattern=(
        r"(?:\x1b\[0K)?section_(?P<kind>start|end):\d+:(?P<name>[A-Za-z0-9_.\-]+)"
        r"(?:\[\w+=\w+(?:, ?\w+=\w+)*\])?\r\x1b\[0K"
    ),
    flags=re.ASCII,
)
GROUP_KIND = "kind"
GROUP_NAME = "name"
KIND_START = "start"


# --- D7: GitLab's log lines ----------------------------------------------------------------------------------------


def _apply_marker(*, open_sections: List[str], starts: bool, name: str) -> Optional[str]:
    """Apply one section marker to ``open_sections``, outermost first: a start pushes ``name``; an end pops back to and
    including the innermost open section of that name, and an end naming none is ignored. Returns the section an end
    closed while it was the outermost one, else ``None``."""
    if starts:
        open_sections.append(name)
        return None
    if name not in open_sections:
        return None
    depth = len(open_sections) - 1 - open_sections[::-1].index(name)  # positional: list.index takes no keywords
    outermost = open_sections[0]
    del open_sections[depth:]
    return outermost if depth == 0 else None


def _without_section_markers(*, text: str, open_sections: List[str]) -> Tuple[str, Optional[str]]:
    """``text`` with its section markers removed, each applied in order to ``open_sections``; and the section the line
    belongs to: the outermost one open after its markers, else the outermost one its markers closed, else ``None``."""
    pieces: List[str] = []
    position = 0
    closed_outermost: Optional[str] = None
    for marker in SECTION_MARKER.finditer(string=text):
        pieces.append(text[position : marker.start()])
        position = marker.end()
        closed = _apply_marker(
            open_sections=open_sections,
            starts=marker.group(GROUP_KIND) == KIND_START,
            name=marker.group(GROUP_NAME),
        )
        if closed_outermost is None:
            closed_outermost = closed
    pieces.append(text[position:])
    return "".join(pieces), (open_sections[0] if open_sections else closed_outermost)


def gitlab_log_lines(*, text: str, job: Job) -> List[LogLine]:
    """The lines of ``job``'s decoded log ``text`` (D7): numbered from one over ``split_log``, each without the runner's
    line headers, then without its section markers, which are applied in order to one stack of open sections over the
    whole log, then without its ANSI control sequences, and attributed to the section ``_without_section_markers``
    gives it. GitLab's attribution reads no field of ``job``."""
    open_sections: List[str] = []
    lines: List[LogLine] = []
    for number, raw in enumerate(iterable=split_log(text=text), start=1):
        unstamped = RUNNER_LINE_HEADER.sub(repl="", string=raw)
        body, step = _without_section_markers(text=unstamped, open_sections=open_sections)
        lines.append(LogLine(number=number, text=strip_ansi(text=body), step=step))
    return lines


# --- D5 and D6: GitLab's CiForge -----------------------------------------------------------------------------------


def _created_text(*, moment: Optional[datetime]) -> Optional[str]:
    """A created end, an aware UTC instant (``_ci_contract.instant``), written ``YYYY-MM-DDTHH:MM:SSZ``; ``None`` when
    the end is not given."""
    if moment is None:
        return None
    return moment.strftime(CREATED_INSTANT_FORMAT)  # positional: strftime's format is declared positional-only


def _forge_value(*, vocabulary: Vocabulary, name: Optional[str]) -> Optional[str]:
    """The GitLab value the vocabulary name ``name`` is sent as; ``None`` when it is not given."""
    return None if name is None else vocabulary.forge_value(name=name, forge=Forge.GITLAB)


def _vocabulary_name(*, vocabulary: Vocabulary, value: Any) -> Any:
    """GitLab's ``value`` as its vocabulary name (``Vocabulary.name_of``); a value that is not a text stays as it is."""
    return vocabulary.name_of(value=value, forge=Forge.GITLAB) if isinstance(value, str) else value


def _run_row(*, pipeline: Mapping[str, Any]) -> Dict[str, Any]:
    """D8's row of ``pipeline`` by D5's map, in D8's key order; a pipeline without an integer ``id`` raises
    ``GitLabAPIError``."""
    return {
        KEY_ID: _integer_id(item=pipeline, operation_id=OP_LIST_PIPELINES),
        KEY_WORKFLOW: pipeline.get(FIELD_NAME),
        KEY_BRANCH: pipeline.get(FIELD_REF),
        KEY_HEAD_SHA: pipeline.get(FIELD_SHA),
        KEY_EVENT: _vocabulary_name(vocabulary=EVENT_VOCABULARY, value=pipeline.get(FIELD_SOURCE)),
        KEY_STATUS: _vocabulary_name(vocabulary=STATUS_VOCABULARY, value=pipeline.get(FIELD_STATUS)),
        KEY_CREATED_AT: pipeline.get(FIELD_CREATED_AT),
        KEY_URL: pipeline.get(FIELD_WEB_URL),
    }


class GitLabCiForge(CiForge):
    """GitLab's ``CiForge`` (D2): the pipelines, jobs and job logs of the configured ``project`` through
    ``transport``."""

    def __init__(self, *, transport: Transport, project: str) -> None:
        self._transport = transport
        self._project = project

    @property
    def forge(self) -> Forge:
        """GitLab: the column of D3's tables, and the forge a message names."""
        return Forge.GITLAB

    def _pipelines_query(self, *, filters: RunFilters, per_page: int) -> Dict[str, Any]:
        """The pipeline listing's values (D5): the project, newest first, ``per_page``, then each filter in GitLab's
        form, in this order; a filter not given is ``None``, which the registry does not send."""
        return {
            PATH_PROJECT: self._project,
            FIELD_ORDER_BY: ORDER_BY_ID,
            FIELD_SORT: SORT_DESCENDING,
            FIELD_PER_PAGE: per_page,
            FIELD_NAME: filters.workflow,
            FIELD_REF: filters.branch,
            FIELD_SHA: filters.sha,
            FIELD_SOURCE: _forge_value(vocabulary=EVENT_VOCABULARY, name=filters.event),
            FIELD_STATUS: _forge_value(vocabulary=STATUS_VOCABULARY, name=filters.status),
            FIELD_USERNAME: filters.actor,
            FIELD_CREATED_AFTER: _created_text(moment=filters.created_from),
            FIELD_CREATED_BEFORE: _created_text(moment=filters.created_to),
        }

    def runs(self, *, filters: RunFilters, per_page: int) -> Iterator[Dict[str, Any]]:
        """The pipelines ``filters`` select as D8's rows, newest first, a page fetched only when the previous one is
        used up (D5); an item that is not a JSON object raises ``GitLabAPIError``."""
        pipelines = registry.pages(
            transport=self._transport,
            operation_id=OP_LIST_PIPELINES,
            values=self._pipelines_query(filters=filters, per_page=per_page),
        )
        for pipeline in pipelines:
            yield _run_row(pipeline=_json_object(value=pipeline, operation_id=OP_LIST_PIPELINES))

    def jobs(self, *, run_id: int, failed_only: bool) -> List[Job]:
        """Every job of the pipeline's latest attempt, every page of ``verify#list-all-jobs-by-pipeline`` read (no
        ``include_retried``), in listed order; with ``failed_only`` the failed ones, ``scope[]=failed`` (D6 step 2)."""
        values: Dict[str, Any] = {
            PATH_PROJECT: self._project,
            PATH_PIPELINE_ID: run_id,
            FIELD_SCOPE: [SCOPE_FAILED] if failed_only else None,
        }
        items = registry.pages(transport=self._transport, operation_id=OP_LIST_JOBS, values=values)
        listed = [_json_object(value=item, operation_id=OP_LIST_JOBS) for item in items]
        return [
            Job(id=_integer_id(item=item, operation_id=OP_LIST_JOBS), name=str(item.get(FIELD_NAME) or ""), item=item)
            for item in listed
        ]

    def read_log(self, *, job: Job) -> LogRead:
        """The job's whole log (D6 step 3), ``GET /projects/:id/jobs/:job_id/trace``: its body's bytes. A
        ``GitLabAPIError`` is returned with its status, ``None`` when no response came, and its message."""
        values = {PATH_PROJECT: self._project, PATH_JOB_ID: job.id}
        try:
            response = registry.send(transport=self._transport, operation_id=OP_JOB_TRACE, values=values)
        except GitLabAPIError as error:
            status = None if error.status_code == NO_RESPONSE_STATUS else error.status_code
            return LogRead(http_status=status, message=str(error))
        return LogRead(body=response.body)

    def log_lines(self, *, text: str, job: Job) -> List[LogLine]:
        """The lines of the job's decoded log ``text``: ``gitlab_log_lines`` (D7)."""
        return gitlab_log_lines(text=text, job=job)


# --- The handlers (design.md D2, D4) ---------------------------------------------------------------------------------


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


def _run_verb(*, transport: Transport, project: str, args: argparse.Namespace, driver: Driver) -> int:
    """Make D4's handler checks (a refusal is logged and exits its code, nothing sent), then run ``driver`` on
    ``GitLabCiForge``, print its document with ``print_json`` and return its exit code."""
    forge = GitLabCiForge(transport=transport, project=project)
    try:
        _refuse_before_any_request(args=args, forge=forge.forge)
    except CiError as refusal:
        logger.error("%s", refusal)
        return refusal.exit_code
    document, exit_code = driver(forge=forge, args=args)
    print_json(value=document)
    return exit_code


def ci_runs(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> int:
    """``ci runs``: print the pipelines the run filters select, at most ``--limit``, and the cut (D5, D8)."""
    return _run_verb(transport=transport, project=project, args=args, driver=runs_document)


def ci_grep(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> int:
    """``ci grep``: print the hits of ``PATTERN`` in the selected pipelines' job logs, the unretrievable logs and the
    cut; exit 1 when a log could not be read, else 0 for a hit and 10 for none (D6, D8)."""
    return _run_verb(transport=transport, project=project, args=args, driver=search_document)


# --- The argv group ------------------------------------------------------------------------------------------------


def register(subparsers: SubParsers) -> None:
    """Add the ``ci`` group, with ``ci runs`` and ``ci grep``, to the entry script's top-level ``subparsers``."""
    group = add_group(subparsers=subparsers, name=GROUP, help_text=HELP_GROUP)
    runs = add_command(subparsers=group, name=VERB_RUNS, handler=ci_runs, help_text=HELP_RUNS)
    add_runs_arguments(parser=runs)
    grep = add_command(subparsers=group, name=VERB_GREP, handler=ci_grep, help_text=HELP_GREP)
    add_grep_arguments(parser=grep)
