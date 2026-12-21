"""The forge-neutral half of the ``ci`` group (issue #85, design.md D2 to D8): one text, shipped byte for byte as
``github_api/commands/_ci_contract.py`` and ``gitlab_api/commands/_ci_contract.py``.

A project installs only its host's package, so neither package can import the other: this module imports the standard
library only, nothing of either package and nothing relative, and ``test_github_api_ci_contract.py`` asserts that the
two files are one text. Each package's ``ci`` adapter (GitHub ``ci_group.py``, GitLab ``ci.py``) imports it from its
own ``commands`` package. It holds:

- the exit table of the ``ci`` verbs, ``EXIT_OK`` 0, ``EXIT_HOST_FAILURE`` 1, ``EXIT_USAGE`` 2, ``EXIT_UNSUPPORTED`` 5
  and ``EXIT_NO_HIT`` 10, and the refusals that carry theirs, ``CiUsageError`` and ``CiUnsupportedError``;
- D3's one vocabulary: ``Forge``, which picks a table's column and names the forge in a message, and the tables
  ``STATUS_VOCABULARY`` and ``EVENT_VOCABULARY``. A name is sent as its forge's value (``Vocabulary.forge_value``,
  which refuses a name the forge has no value to send for) and a forge's value is printed as its name
  (``Vocabulary.name_of``; a value outside the table as the forge spells it);
- D4's arguments: the option strings, defaults and help texts, ``add_run_filter_arguments``, ``add_runs_arguments``
  and ``add_grep_arguments``, and the type functions ``positive_count``, ``context_count``, ``regex``, ``instant`` and
  ``full_sha``, so that a malformed argument is argparse's exit 2 before any credential is read or request sent;
- the Strategy each forge implements, the abstract ``CiForge``, and what crosses it: ``RunFilters``, ``Job``,
  ``LogRead`` and ``LogLine``;
- D7's shared normalisation, ``decode_log``, ``split_log`` and ``strip_ansi``, and the matcher ``search_lines``, whose
  hits hold D8's ``step``, ``line``, ``text``, ``before`` and ``after``, in that order;
- the ``KEY_*`` names of D8's two documents;
- the drivers both adapters' handlers call, D5's ``runs_document`` and D6's ``search_document``, each returning D8's
  document and the verb's exit code.

Not a command module: both entry scripts skip every ``_``-prefixed module of their ``commands`` package.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import abc
import argparse
import enum
import logging
import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from typing import Any, ClassVar, Dict, FrozenSet, Iterator, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(name=__name__)

# The exit table of the `ci` verbs (requirements.md glossary): ok, host failure, usage, unsupported on this forge, and
# not success (`ci grep` found no hit).
EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_UNSUPPORTED = 5
EXIT_NO_HIT = 10

# D8's keys: the `ci runs` document and its rows.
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
# D8's keys: the `ci grep` document, its hits and its unretrievable entries.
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


# --- Refusals -----------------------------------------------------------------------------------------------------


class CiError(Exception):
    """A refusal of a ``ci`` verb decided before any request is sent: ``exit_code`` is its row of the exit table and
    ``details`` what the refusal knows beyond its message."""

    exit_code: ClassVar[int]

    def __init__(self, message: str, details: Any = None) -> None:
        super().__init__(message)
        self.details = details


class CiUsageError(CiError):
    """An argument is malformed in a way argparse alone cannot judge (D4's handler checks): exit 2."""

    exit_code = EXIT_USAGE


class CiUnsupportedError(CiError):
    """A vocabulary name this forge has no value to send for (D3's ``—``): exit 5."""

    exit_code = EXIT_UNSUPPORTED


# --- D3: the one vocabulary ---------------------------------------------------------------------------------------


class Forge(enum.Enum):
    """The forge a ``CiForge`` serves: it picks the column of D3's tables, and its value names the forge in a
    message."""

    GITHUB = "GitHub"
    GITLAB = "GitLab"


@dataclass(frozen=True)
class Term:
    """One row of a D3 table: the name both wrappers take and print, each forge's value of it (a forge without one is
    absent from ``values``), and the forges whose value is printed as the name but never sent (``printed_only``)."""

    name: str
    values: Mapping[Forge, str]
    printed_only: FrozenSet[Forge] = frozenset()


def _same_on(*, forges: Sequence[Forge], names: Sequence[str]) -> Tuple[Term, ...]:
    """The rows of ``names`` whose value on each of ``forges`` is the name itself, and which no other forge has."""
    return tuple(Term(name=name, values={forge: name for forge in forges}) for name in names)


@dataclass(frozen=True)
class Vocabulary:
    """One of D3's tables: the option that takes its names, and its rows in the table's order."""

    option: str
    terms: Tuple[Term, ...]

    @property
    def names(self) -> Tuple[str, ...]:
        """Every name of the table, in its order: the ``choices`` of its option."""
        return tuple(term.name for term in self.terms)

    def forge_value(self, *, name: str, forge: Forge) -> str:
        """The value ``name`` is sent as on ``forge``. A name outside the table is ``CiUsageError``; a name ``forge``
        has no value to send for is ``CiUnsupportedError``, its message naming the option, the name and the forge."""
        term = next((term for term in self.terms if term.name == name), None)
        if term is None:
            raise CiUsageError(message=f"{self.option} {name!r} is not a name of the vocabulary")
        value = term.values.get(forge)
        if value is None or forge in term.printed_only:
            raise CiUnsupportedError(message=f"{self.option} {name} has no value on {forge.value}; nothing was sent")
        return value

    def name_of(self, *, value: str, forge: Forge) -> str:
        """The name ``forge``'s ``value`` is printed as; a value the table does not hold is printed as ``forge`` spells
        it (design.md Residuals)."""
        return next((term.name for term in self.terms if term.values.get(forge) == value), value)


OPTION_STATUS = "--status"
OPTION_EVENT = "--event"

#: D3's status table: GitHub's `status` parameter values and run conclusions, GitLab's pipeline `status` values.
STATUS_VOCABULARY = Vocabulary(
    option=OPTION_STATUS,
    terms=(
        Term(name="queued", values={Forge.GITHUB: "queued", Forge.GITLAB: "pending"}),
        Term(name="in_progress", values={Forge.GITHUB: "in_progress", Forge.GITLAB: "running"}),
        Term(name="success", values={Forge.GITHUB: "success", Forge.GITLAB: "success"}),
        Term(name="failure", values={Forge.GITHUB: "failure", Forge.GITLAB: "failed"}),
        Term(name="cancelled", values={Forge.GITHUB: "cancelled", Forge.GITLAB: "canceled"}),
        Term(name="skipped", values={Forge.GITHUB: "skipped", Forge.GITLAB: "skipped"}),
        *_same_on(
            forges=(Forge.GITHUB,),
            names=("completed", "timed_out", "action_required", "neutral", "stale", "requested", "waiting", "pending"),
        ),
        # A run conclusion GitHub prints and its `status` parameter does not list (`ci.py`
        # `RUN_CONCLUSION_STARTUP_FAILURE`).
        Term(name="startup_failure", values={Forge.GITHUB: "startup_failure"}, printed_only=frozenset({Forge.GITHUB})),
        *_same_on(
            forges=(Forge.GITLAB,),
            names=(
                "created",
                "waiting_for_resource",
                "preparing",
                "waiting_for_callback",
                "canceling",
                "manual",
                "scheduled",
            ),
        ),
    ),
)

#: D3's event table: GitHub's trigger events (`event`), GitLab's pipeline sources (`source`).
EVENT_VOCABULARY = Vocabulary(
    option=OPTION_EVENT,
    terms=(
        Term(name="push", values={Forge.GITHUB: "push", Forge.GITLAB: "push"}),
        Term(name="pull_request", values={Forge.GITHUB: "pull_request", Forge.GITLAB: "merge_request_event"}),
        Term(name="schedule", values={Forge.GITHUB: "schedule", Forge.GITLAB: "schedule"}),
        *_same_on(
            forges=(Forge.GITHUB,),
            names=(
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
            ),
        ),
        *_same_on(
            forges=(Forge.GITLAB,),
            names=(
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
            ),
        ),
    ),
)

STATUS_NAMES = STATUS_VOCABULARY.names
EVENT_NAMES = EVENT_VOCABULARY.names
NAME_SEPARATOR = ", "


# --- D4: the arguments --------------------------------------------------------------------------------------------

# The run filters of both verbs.
OPTION_WORKFLOW = "--workflow"
OPTION_BRANCH = "--branch"
OPTION_SHA = "--sha"
OPTION_ACTOR = "--actor"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
# `ci runs`' limit; `ci grep`'s scopes and context, and its four bounds. Each bound's option string is also the name
# a cut states (D8).
OPTION_LIMIT = "--limit"
OPTION_JOB = "--job"
OPTION_STEP = "--step"
OPTION_FAILED_ONLY = "--failed-only"
OPTION_CONTEXT = "--context"
OPTION_MAX_RUNS = "--max-runs"
OPTION_MAX_JOBS = "--max-jobs"
OPTION_MAX_HITS = "--max-hits"
OPTION_MAX_BYTES = "--max-bytes"
#: `ci grep`'s positionals: the `argparse.Namespace` attributes they are stored under, and how usage names them.
ARG_PATTERN = "pattern"
ARG_RUN_IDS = "run_ids"
METAVAR_PATTERN = "PATTERN"
METAVAR_RUN_ID = "RUN_ID"
NARGS_ANY = "*"
ACTION_STORE_TRUE = "store_true"
# How D4's usage names each option's value.
METAVAR_WORKFLOW = "W"
METAVAR_BRANCH = "B"
METAVAR_SHA = "SHA"
METAVAR_NAME = "NAME"
METAVAR_LOGIN = "LOGIN"
METAVAR_TIME = "TIME"
METAVAR_COUNT = "N"
METAVAR_REGEX = "REGEX"

# D4's defaults: `--limit` as `list-runs`' `--limit`; no context; the newest run; the bounds of `ci grep`.
LIMIT_DEFAULT = 10
CONTEXT_DEFAULT = 0
MAX_RUNS_DEFAULT = 1
MAX_JOBS_DEFAULT = 50
MAX_HITS_DEFAULT = 100
MAX_BYTES_DEFAULT = 50000000
# The floors of the counts: a limit or bound counts from one, a context from zero.
POSITIVE_COUNT_FLOOR = 1
CONTEXT_COUNT_FLOOR = 0

#: A created time's UTC designator, read as the offset ``datetime.fromisoformat`` reads before Python 3.11 (as
#: ``ci.py`` ``_parse_timestamp`` reads it).
UTC_DESIGNATOR = "Z"
UTC_OFFSET = "+00:00"
#: A full commit SHA, a SHA-1's 40 or a SHA-256's 64 hexadecimal digits. GitHub's ``head_sha`` filter matched no run
#: for a short SHA, so ``ci runs`` printed none and exited 0; the contract refuses one on both forges instead.
FULL_SHA = re.compile(pattern=r"[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?")

HELP_WORKFLOW = "GitHub: a workflow's id or file name (as workflow_id takes it); GitLab: a pipeline name"
HELP_BRANCH = "the run's branch (GitHub branch, GitLab ref)"
HELP_SHA = (
    "the run's head commit SHA in full, 40 or 64 hexadecimal digits as git rev-parse prints it (GitHub head_sha, "
    "GitLab sha); a short SHA exits 2"
)
HELP_EVENT = (
    "what triggered the run, a vocabulary name (GitHub event, GitLab source); a name this forge has no value for "
    f"exits 5: {NAME_SEPARATOR.join(EVENT_NAMES)}"
)
HELP_STATUS = (
    "the run's status, a vocabulary name; a name this forge has no value for exits 5: "
    f"{NAME_SEPARATOR.join(STATUS_NAMES)}"
)
HELP_ACTOR = "the login that triggered the run (GitHub actor, GitLab username)"
HELP_CREATED_FROM = (
    "the earliest creation time, ISO 8601: a trailing Z is UTC, a time without an offset is UTC, a date is its midnight"
)
HELP_CREATED_TO = "the latest creation time, read as --created-from reads it"
HELP_LIMIT = f"the most runs printed (default {LIMIT_DEFAULT}); one more run is read to state the cut"
HELP_PATTERN = "a Python regular expression searched in each normalised log line"
HELP_RUN_ID = (
    "a run to search, in the order given, not with a run filter (default: the runs the run filters select; none "
    "given, the newest run)"
)
HELP_JOB = "only the jobs whose name this regular expression searches"
HELP_STEP = "only the lines of a step (GitLab: a section) whose name this regular expression searches"
HELP_FAILED_ONLY = "only the failed jobs"
HELP_CONTEXT = f"the lines printed before and after each hit (default {CONTEXT_DEFAULT})"
HELP_MAX_RUNS = f"the most runs searched (default {MAX_RUNS_DEFAULT})"
HELP_MAX_JOBS = f"the most job logs requested, unretrievable ones included, over all runs (default {MAX_JOBS_DEFAULT})"
HELP_MAX_HITS = f"the most hits printed (default {MAX_HITS_DEFAULT})"
HELP_MAX_BYTES = (
    f"the most log bytes read before another log is requested, over all runs and jobs (default {MAX_BYTES_DEFAULT})"
)


def _count(*, text: str, floor: int) -> int:
    """``text`` as an integer of at least ``floor``; another text is a usage error (exit 2)."""
    try:
        count = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not an integer") from None
    if count < floor:
        raise argparse.ArgumentTypeError(f"{count} is below {floor}")
    return count


def positive_count(text: str) -> int:
    """``--limit`` and the four bounds: an integer from one; another value is a usage error (exit 2). argparse passes
    the text positionally."""
    return _count(text=text, floor=POSITIVE_COUNT_FLOOR)


def context_count(text: str) -> int:
    """``--context``: an integer from zero; another value is a usage error (exit 2). argparse passes the text
    positionally."""
    return _count(text=text, floor=CONTEXT_COUNT_FLOOR)


def regex(text: str) -> re.Pattern[str]:
    """``PATTERN``, ``--job`` and ``--step``: ``text`` compiled with ``re``; an ``re.error`` is a usage error (exit 2).
    argparse passes the text positionally."""
    try:
        return re.compile(pattern=text)
    except re.error as error:
        raise argparse.ArgumentTypeError(f"{text!r} is not a regular expression: {error}") from None


def instant(text: str) -> datetime:
    """``--created-from`` and ``--created-to``: what ``datetime.fromisoformat`` reads, a trailing ``Z`` read as
    ``+00:00``, as an aware UTC instant; a time without an offset is read as UTC and a date as its midnight. Another
    text is a usage error (exit 2). argparse passes the text positionally."""
    iso_text = f"{text[: -len(UTC_DESIGNATOR)]}{UTC_OFFSET}" if text.endswith(UTC_DESIGNATOR) else text
    try:
        parsed = datetime.fromisoformat(iso_text)  # positional: fromisoformat takes its string positional-only
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not an ISO 8601 time") from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(tz=timezone.utc)


def full_sha(text: str) -> str:
    """``--sha``: a full commit SHA, 40 or 64 hexadecimal digits and nothing else, read in lower case; a short SHA or
    another text is a usage error (exit 2). argparse passes the text positionally."""
    if FULL_SHA.fullmatch(string=text) is None:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a full commit SHA (40 or 64 hexadecimal digits, as git rev-parse prints it)"
        )
    return text.lower()


def add_run_filter_arguments(*, parser: argparse.ArgumentParser) -> None:
    """Add D4's eight run filters to ``parser``, none given by default: ``--event`` and ``--status`` take D3's names
    (``choices``, so another value is argparse's exit 2), ``--sha`` a ``full_sha``, the created ends ``instant``s."""
    parser.add_argument(OPTION_WORKFLOW, metavar=METAVAR_WORKFLOW, help=HELP_WORKFLOW)
    parser.add_argument(OPTION_BRANCH, metavar=METAVAR_BRANCH, help=HELP_BRANCH)
    parser.add_argument(OPTION_SHA, type=full_sha, metavar=METAVAR_SHA, help=HELP_SHA)
    parser.add_argument(OPTION_EVENT, choices=EVENT_NAMES, metavar=METAVAR_NAME, help=HELP_EVENT)
    parser.add_argument(OPTION_STATUS, choices=STATUS_NAMES, metavar=METAVAR_NAME, help=HELP_STATUS)
    parser.add_argument(OPTION_ACTOR, metavar=METAVAR_LOGIN, help=HELP_ACTOR)
    parser.add_argument(OPTION_CREATED_FROM, type=instant, metavar=METAVAR_TIME, help=HELP_CREATED_FROM)
    parser.add_argument(OPTION_CREATED_TO, type=instant, metavar=METAVAR_TIME, help=HELP_CREATED_TO)


def add_runs_arguments(*, parser: argparse.ArgumentParser) -> None:
    """Add ``ci runs``' arguments to ``parser``: the run filters and ``--limit``."""
    add_run_filter_arguments(parser=parser)
    parser.add_argument(
        OPTION_LIMIT, type=positive_count, default=LIMIT_DEFAULT, metavar=METAVAR_COUNT, help=HELP_LIMIT
    )


def _add_bound(*, parser: argparse.ArgumentParser, option: str, default: int, help_text: str) -> None:
    """Add one of ``ci grep``'s four bounds to ``parser``: an integer from one."""
    parser.add_argument(option, type=positive_count, default=default, metavar=METAVAR_COUNT, help=help_text)


def add_grep_arguments(*, parser: argparse.ArgumentParser) -> None:
    """Add ``ci grep``'s arguments to ``parser``: ``PATTERN`` and ``RUN_ID ...``, the run filters, the scopes
    ``--job``, ``--step`` and ``--failed-only``, ``--context``, and the four bounds."""
    parser.add_argument(ARG_PATTERN, type=regex, metavar=METAVAR_PATTERN, help=HELP_PATTERN)
    parser.add_argument(ARG_RUN_IDS, type=int, nargs=NARGS_ANY, metavar=METAVAR_RUN_ID, help=HELP_RUN_ID)
    add_run_filter_arguments(parser=parser)
    parser.add_argument(OPTION_JOB, type=regex, metavar=METAVAR_REGEX, help=HELP_JOB)
    parser.add_argument(OPTION_STEP, type=regex, metavar=METAVAR_REGEX, help=HELP_STEP)
    parser.add_argument(OPTION_FAILED_ONLY, action=ACTION_STORE_TRUE, help=HELP_FAILED_ONLY)
    parser.add_argument(
        OPTION_CONTEXT, type=context_count, default=CONTEXT_DEFAULT, metavar=METAVAR_COUNT, help=HELP_CONTEXT
    )
    _add_bound(parser=parser, option=OPTION_MAX_RUNS, default=MAX_RUNS_DEFAULT, help_text=HELP_MAX_RUNS)
    _add_bound(parser=parser, option=OPTION_MAX_JOBS, default=MAX_JOBS_DEFAULT, help_text=HELP_MAX_JOBS)
    _add_bound(parser=parser, option=OPTION_MAX_HITS, default=MAX_HITS_DEFAULT, help_text=HELP_MAX_HITS)
    _add_bound(parser=parser, option=OPTION_MAX_BYTES, default=MAX_BYTES_DEFAULT, help_text=HELP_MAX_BYTES)


# --- The Strategy and what crosses it -----------------------------------------------------------------------------


@dataclass(frozen=True)
class RunFilters:
    """D4's run filters as given, ``None`` for each one not given: ``event`` and ``status`` are vocabulary names, the
    created ends aware UTC instants (``instant``). ``CiForge.runs`` sends each in its forge's form (D3, D5)."""

    workflow: Optional[str] = None
    branch: Optional[str] = None
    sha: Optional[str] = None
    event: Optional[str] = None
    status: Optional[str] = None
    actor: Optional[str] = None
    created_from: Optional[datetime] = None
    created_to: Optional[datetime] = None

    @classmethod
    def from_args(cls, *, args: argparse.Namespace) -> RunFilters:
        """The run filters ``args`` holds, as ``add_run_filter_arguments`` stores them."""
        return cls(
            workflow=args.workflow,
            branch=args.branch,
            sha=args.sha,
            event=args.event,
            status=args.status,
            actor=args.actor,
            created_from=args.created_from,
            created_to=args.created_to,
        )

    def any_given(self) -> bool:
        """Whether any run filter is given: run ids given together with one are a usage error (D4)."""
        return any(getattr(self, filter_field.name) is not None for filter_field in fields(class_or_instance=self))


@dataclass(frozen=True)
class Job:
    """A job of a run's latest attempt as ``CiForge.jobs`` lists it: its id, its name, and the forge's raw item, which
    the forge's own ``read_log`` and ``log_lines`` read (GitHub: its steps)."""

    id: int
    name: str
    item: Mapping[str, Any]


@dataclass(frozen=True)
class LogRead:
    """What ``CiForge.read_log`` gives of one job's log: ``body``, the bytes of the log when it was read; else ``body``
    is ``None``, ``http_status`` the failed response's status (``None`` when no response came) and ``message`` the
    error's message, which D8's ``unretrievable`` entry prints."""

    body: Optional[bytes] = None
    http_status: Optional[int] = None
    message: str = ""


@dataclass(frozen=True)
class LogLine:
    """One line of a job's log as D7 gives it: its number, its position from one in the LF-split log; its normalised
    text; and the name of the step it is attributed to, ``None`` for none."""

    number: int
    text: str
    step: Optional[str]


class CiForge(abc.ABC):
    """The Strategy each forge implements (D2): GitHub ``ci_group.GitHubCiForge``, GitLab ``ci.GitLabCiForge``."""

    @property
    @abc.abstractmethod
    def forge(self) -> Forge:
        """The forge served: the column of D3's tables, and the forge a message names."""

    @abc.abstractmethod
    def runs(self, *, filters: RunFilters, per_page: int) -> Iterator[Dict[str, Any]]:
        """The runs ``filters`` select, newest first, each a row already in D8's keys, lazily: a page of ``per_page``
        runs is fetched only when the previous one is used up (D5). A failed request raises the package's API error."""

    @abc.abstractmethod
    def jobs(self, *, run_id: int, failed_only: bool) -> List[Job]:
        """Every job of the run's latest attempt, every page, in listed order; with ``failed_only`` only the failed
        jobs (D6 step 2). A failed request raises the package's API error."""

    @abc.abstractmethod
    def read_log(self, *, job: Job) -> LogRead:
        """The job's whole log (D6 step 3): the package's API error, and on GitHub also ``http.client.HTTPException``
        and ``OSError`` raised while the log is fetched, is caught and returned as a ``LogRead`` without a body."""

    @abc.abstractmethod
    def log_lines(self, *, text: str, job: Job) -> List[LogLine]:
        """The lines of the job's decoded log ``text`` (D7): ``split_log``, then the forge's own markup removed, then
        ``strip_ansi``, each line attributed to its step."""


# --- D7: the shared normalisation, and the matcher ----------------------------------------------------------------

LF = "\n"
CR = "\r"
BYTE_ORDER_MARK = "\ufeff"
#: How a log's bytes are decoded, as ``ci.py`` ``_log_text`` decodes them and GitLab's ``Response.text`` alike.
LOG_TEXT_ENCODING = "utf-8"
LOG_TEXT_ERRORS = "replace"
#: An ANSI control sequence, ECMA-48's ``ESC [``, parameter bytes 0x30-0x3F, intermediate bytes 0x20-0x2F and one
#: final byte 0x40-0x7E.
ANSI_CONTROL_SEQUENCE = re.compile(pattern=r"\x1b\[[0-?]*[ -/]*[@-~]")


def decode_log(*, data: bytes) -> str:
    """A log's ``data`` decoded as UTF-8, undecodable bytes replaced (D7)."""
    return data.decode(encoding=LOG_TEXT_ENCODING, errors=LOG_TEXT_ERRORS)


def _without_one_trailing_cr(*, line: str) -> str:
    """``line`` with one trailing CR removed, when it ends in one."""
    return line[: -len(CR)] if line.endswith(CR) else line


def split_log(*, text: str) -> List[str]:
    """The lines of a log's ``text``, line ``n`` at position ``n - 1`` (D7): split at each LF, a final LF ending the
    last line and opening none (an empty text has no line); one trailing CR removed from each line, then a byte-order
    mark from the start of the first. A CR inside a line stays."""
    lines = text.split(sep=LF)
    if not lines[-1]:
        del lines[-1]
    lines = [_without_one_trailing_cr(line=line) for line in lines]
    if lines and lines[0].startswith(BYTE_ORDER_MARK):
        lines[0] = lines[0][len(BYTE_ORDER_MARK) :]
    return lines


def strip_ansi(*, text: str) -> str:
    """``text`` with every ``ESC [ parameters intermediates final`` control sequence removed (D7)."""
    return ANSI_CONTROL_SEQUENCE.sub(repl="", string=text)


def search_lines(
    *, lines: Sequence[LogLine], pattern: re.Pattern[str], step: Optional[re.Pattern[str]], context: int
) -> Iterator[Dict[str, Any]]:
    """The hits of one log's ``lines``, lazily and in line order (AC-3.5): one per line whose text ``pattern``
    searches and, with a ``step`` scope, whose step name ``step`` searches (a line of no step never). A hit holds D8's
    ``step``, ``line``, ``text``, ``before`` and ``after``, in that order; ``before`` and ``after`` are the texts of up
    to ``context`` neighbours on each side in the whole of ``lines``, whatever the scope (AC-3.4)."""
    for index, line in enumerate(lines):
        if step is not None and (line.step is None or step.search(string=line.step) is None):
            continue
        if pattern.search(string=line.text) is None:
            continue
        yield {
            KEY_STEP: line.step,
            KEY_LINE: line.number,
            KEY_TEXT: line.text,
            KEY_BEFORE: [neighbour.text for neighbour in lines[max(0, index - context) : index]],
            KEY_AFTER: [neighbour.text for neighbour in lines[index + 1 : index + 1 + context]],
        }


# --- D5 and D6: the drivers ---------------------------------------------------------------------------------------

#: Both forges' largest page (``docs/api-reference/github/conventions.md`` "Pagination", ``gitlab_api/transport.py``
#: ``MAX_PER_PAGE``): D5 asks for pages of the limit plus one runs, at most this many.
MAX_PER_PAGE = 100


def _listed_runs(*, forge: CiForge, filters: RunFilters, limit: int) -> Tuple[List[Dict[str, Any]], bool]:
    """D5's listing: the first ``limit`` runs ``filters`` select, in the forge's order, and whether the forge holds one
    more. ``forge.runs`` is asked for pages of ``limit`` plus one runs, at most ``MAX_PER_PAGE``, and read only until it
    gives that extra run or ends, so no page past the one that holds the extra run is requested."""
    rows: List[Dict[str, Any]] = []
    for row in forge.runs(filters=filters, per_page=min(limit + 1, MAX_PER_PAGE)):
        rows.append(row)
        if len(rows) > limit:
            break
    return rows[:limit], len(rows) > limit


def runs_document(*, forge: CiForge, args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    """``ci runs`` (D5): D8's document of the runs the run filters of ``args`` select, at most ``--limit`` of them,
    its ``cut`` ``"--limit"`` when the forge holds one run more (never printed), else ``None``; and ``EXIT_OK``. A
    failed request propagates as ``forge.runs`` raises it."""
    rows, more = _listed_runs(forge=forge, filters=RunFilters.from_args(args=args), limit=args.limit)
    return {KEY_RUNS: rows, KEY_CUT: OPTION_LIMIT if more else None}, EXIT_OK


def _selected_runs(*, forge: CiForge, args: argparse.Namespace) -> Tuple[List[int], bool]:
    """D6 step 1: the ids of the runs ``ci grep`` searches, in order, and whether ``--max-runs`` was met. Run ids
    given: the first ``--max-runs`` of them, in the order given, met when more are given. Else the runs D5's listing
    selects with the run filters of ``args`` and ``--max-runs`` as its limit, met by its extra run; with no run filter
    given, that is the newest run. No request is sent for a run past the bound."""
    run_ids = list(args.run_ids or ())
    if run_ids:
        return run_ids[: args.max_runs], len(run_ids) > args.max_runs
    rows, more = _listed_runs(forge=forge, filters=RunFilters.from_args(args=args), limit=args.max_runs)
    return [int(row[KEY_ID]) for row in rows], more


@dataclass
class _LogSearch:
    """One ``ci grep`` search past its run selection (D6 steps 2 to 5): the hits and the ``unretrievable`` entries held,
    the log requests sent (an unretrievable one included) and the log bytes read, over all runs and jobs, and ``cut``,
    every bound that stopped the search, in D8's order (``"--max-runs"``, when step 1 met it, given first)."""

    forge: CiForge
    args: argparse.Namespace
    cut: List[str]
    hits: List[Dict[str, Any]] = field(default_factory=list)
    unretrievable: List[Dict[str, Any]] = field(default_factory=list)
    log_requests: int = 0
    bytes_read: int = 0

    def _bounds_met(self) -> List[str]:
        """The bounds D6 step 5 finds met, in the order it checks them: the hits held equal ``--max-hits``, the log
        requests sent equal ``--max-jobs``, the bytes read at least ``--max-bytes``."""
        checks = (
            (OPTION_MAX_HITS, len(self.hits) >= self.args.max_hits),
            (OPTION_MAX_JOBS, self.log_requests >= self.args.max_jobs),
            (OPTION_MAX_BYTES, self.bytes_read >= self.args.max_bytes),
        )
        return [option for option, met in checks if met]

    def _stops_before_a_request(self) -> bool:
        """D6 step 5's check before a request (a run's jobs listing or a job's log): whether a bound is met, each one
        that is added to ``cut``. Only a request that remains is checked for, so a bound met with no work left adds
        nothing."""
        met = self._bounds_met()
        self.cut.extend(met)
        return bool(met)

    def _scoped_jobs(self, *, run_id: int) -> List[Job]:
        """D6 step 2: every job of the run, every page (``forge.jobs``, ``--failed-only`` passed on), then those whose
        name ``--job`` searches, in listed order."""
        jobs = self.forge.jobs(run_id=run_id, failed_only=self.args.failed_only)
        scope: Optional[re.Pattern[str]] = self.args.job
        return [job for job in jobs if scope is None or scope.search(string=job.name) is not None]

    def _hold_unretrievable(self, *, run_id: int, job: Job, read: LogRead) -> None:
        """D6 step 3's failed read: D8's ``unretrievable`` entry for the job, and one error line on standard error."""
        self.unretrievable.append(
            {
                KEY_RUN_ID: run_id,
                KEY_JOB_ID: job.id,
                KEY_JOB: job.name,
                KEY_HTTP_STATUS: read.http_status,
                KEY_MESSAGE: read.message,
            }
        )
        logger.error("The log of job %s (%s) of run %s could not be read: %s", job.name, job.id, run_id, read.message)

    def _stops_inside_the_log(self, *, run_id: int, job: Job) -> bool:
        """D6 steps 3 and 4 for one job: its log read whole (``forge.read_log``) and counted, its bytes added to the
        bytes read, and its lines (``forge.log_lines`` of ``decode_log``) searched (``search_lines``) for the pattern
        within ``--step``, with ``--context``. Whether the search stopped inside the log: when the hits held equal
        ``--max-hits`` and a further line matches, ``"--max-hits"`` is added to ``cut``. A failed read is held as
        unretrievable and the search goes on."""
        read = self.forge.read_log(job=job)
        self.log_requests += 1
        if read.body is None:
            self._hold_unretrievable(run_id=run_id, job=job, read=read)
            return False
        self.bytes_read += len(read.body)
        lines = self.forge.log_lines(text=decode_log(data=read.body), job=job)
        found = search_lines(lines=lines, pattern=self.args.pattern, step=self.args.step, context=self.args.context)
        for hit in found:
            if len(self.hits) >= self.args.max_hits:
                self.cut.append(OPTION_MAX_HITS)
                return True
            self.hits.append({KEY_RUN_ID: run_id, KEY_JOB_ID: job.id, KEY_JOB: job.name, **hit})
        return False

    def search(self, *, run_ids: Sequence[int]) -> None:
        """D6 steps 2 to 5 over ``run_ids``, in order: per run its jobs, then per job its log, each request preceded by
        step 5's check; the search ends when a check or a log stops it, or when no request remains."""
        for run_id in run_ids:
            if self._stops_before_a_request():
                return
            for job in self._scoped_jobs(run_id=run_id):
                if self._stops_before_a_request() or self._stops_inside_the_log(run_id=run_id, job=job):
                    return

    @property
    def exit_code(self) -> int:
        """D6 step 6, whatever ``cut`` holds: ``EXIT_HOST_FAILURE`` when a log was unretrievable, else ``EXIT_OK`` when
        a hit is held, else ``EXIT_NO_HIT``."""
        if self.unretrievable:
            return EXIT_HOST_FAILURE
        return EXIT_OK if self.hits else EXIT_NO_HIT


def search_document(*, forge: CiForge, args: argparse.Namespace) -> Tuple[Dict[str, Any], int]:
    """``ci grep`` (D6): the runs selected (step 1), then their jobs and logs searched under the bounds (steps 2 to
    5); D8's document of the hits, the ``unretrievable`` entries and the cut, and the exit code of step 6. A failed
    runs, workflows or jobs request propagates as ``forge`` raises it."""
    run_ids, max_runs_met = _selected_runs(forge=forge, args=args)
    search = _LogSearch(forge=forge, args=args, cut=[OPTION_MAX_RUNS] if max_runs_met else [])
    search.search(run_ids=run_ids)
    document: Dict[str, Any] = {KEY_HITS: search.hits, KEY_UNRETRIEVABLE: search.unretrievable, KEY_CUT: search.cut}
    return document, search.exit_code
