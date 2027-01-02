"""The server-error recovery of the GitHub wrapper's ``create-pr`` (issue #236 AC-1, AC-2, AC-3, AC-4, UB-2;
``github_api/commands/pulls.py`` ``cmd_create_pr``).

Installed from ``src/payload/test/test_github_api_create_pr_recovery.py`` to
``test/test_github_api_create_pr_recovery.py``, beside ``scripts/github_wrapper.py`` and ``scripts/github_api/``. Each
row runs ``create-pr --head issue-17-wrapper --title <title> --body <body>`` (one row: ``--head
someone:issue-17-wrapper``) through the product entry script's ``main(argv=...)`` with
``github_wrapper_fixtures.run_product_case`` (loaded by path), in the fixture project (``origin`` ``o/r``) against the
fake GitHub host. The host answers ``pulls/create`` (``POST /repos/o/r/pulls``) and the read-back, ``pulls/list``
(``GET /repos/o/r/pulls``) with exactly ``head`` ``o:issue-17-wrapper`` (``someone:issue-17-wrapper`` for that row),
``base`` ``main``, ``state`` ``open`` and ``per_page`` ``100``, each from a static route whose replies come in turn, the
last repeating, so a read-back can list none and then one; three rows add the read-back's second page, the same
query with ``page`` ``2``, which its first page's ``link`` ``rel="next"`` names. ``_NotedPauses`` stands in for the
``time`` of ``pulls.py``: its
``sleep`` notes each pause after the requests the host had received when it began, and returns at once. A row is
judged on its exit code, its standard output exactly and its POSTs with their bodies (``run_product_case``), and on
its timeline: every request in order with its method, path and decoded query, and each pause, of
``CREATE_RECOVERY_PAUSE_SECONDS``, where it fell. Each 5xx row runs over 500, 502, 503, 504 and 599.

- AC-1, AC-2: a POST answered 5xx, then one pause and the read-back before any other request. The read-back listing
  one pull request: that record printed as a created one is, exit 0, nothing more sent. Listing two: exit 1, standard
  error naming 2, nothing more sent. The read-back failing: exit 1, nothing more sent. "Every page": the read-back's
  first page naming a next page, both pages are read and their pull requests are taken together; the one on the
  second page only, or on the first page only, is printed, exit 0, nothing more sent; one on each page is two: exit 1,
  nothing more sent, the raised error naming 2. A head that already holds ``:``: the read-back's ``head`` is it as
  given.
- AC-3: the read-back listing none, the same POST resent, and the created record printed, exit 0. The resend answered
  422: one more pause and read-back; listing one, it is printed, exit 0; listing none, exit 1 and nothing more sent;
  listing two, exit 1, nothing more sent, the raised error naming 2.
- AC-4: every POST answered 5xx (the earlier ones ``EARLIER_SERVER_ERROR_STATUS``, the last the row's status) and every
  read-back listing none: ``CREATE_ATTEMPTS`` POSTs, each followed by a pause and a read-back, then exit 1 with nothing
  more sent, the raised error's line of standard error (``ERROR: ...``, never a warning's) holding the transport's
  failure text of the last answer (``GitHub API POST "<url>" failed: HTTP <status>``, ``transport._failed``) and,
  beside it, the count.
- UB-2: a first answer of 422 raises at once: one POST, no pause, no read-back, exit 1.

``CREATE_ATTEMPTS`` and ``CREATE_RECOVERY_PAUSE_SECONDS`` are read from the loaded ``pulls.py`` in each test body.
While it defines neither, a row expects what a ``create-pr`` without the recovery has, one POST and no pause length
(``ATTEMPTS_WITHOUT_RECOVERY``, ``PAUSE_WITHOUT_RECOVERY``), so it fails on what the command sent, never on the missing
name. Standard error is what the entry script's ``__main__`` writes there (``logging.basicConfig`` with level ``INFO``
and its ``LOG_FORMAT``): each log record of level ``INFO`` or above as ``<LEVEL>: <message>``, read here from
``caplog``; a raised ``GitHubAPIError`` is ``_run_command``'s ``ERROR: <message>`` line, then, when it carries details,
an ``ERROR: Details: <JSON>`` record. Every expected value is this module's own literal or the fixture module's. No
test opens a connection.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_create_pr_recovery.py`` (no network).
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union
from urllib.parse import urlencode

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

REGISTRY = "registry"
PULLS_MODULE = f"{fx.PACKAGE}.commands.pulls"
PULLS_FILE = fx.SCRIPTS_DIR / fx.PACKAGE / "commands" / "pulls.py"
#: The attribute of ``pulls.py`` the recovery pauses through (issue #236: "through the module's ``time``").
TIME_ATTRIBUTE = "time"
#: The recovery's constants (issue #236 § Acceptance criteria), read from the loaded ``pulls.py``.
NAME_CREATE_ATTEMPTS = "CREATE_ATTEMPTS"
NAME_PAUSE_SECONDS = "CREATE_RECOVERY_PAUSE_SECONDS"
#: What a ``create-pr`` without the recovery has in their place: one POST, and no pause whose length could match.
ATTEMPTS_WITHOUT_RECOVERY = 1
PAUSE_WITHOUT_RECOVERY: Optional[float] = None

# The command and the arguments every row gives it.
CREATE_PR = "create-pr"
OPTION_HEAD = "--head"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
ROW_PREFIX = f"{CREATE_PR}/server-error-recovery"


def _argv(*, head: str) -> Tuple[str, ...]:
    """``create-pr --head <head> --title <title> --body <body>``, as a row runs it."""
    return (CREATE_PR, OPTION_HEAD, head, OPTION_TITLE, fx.PULL_TITLE, OPTION_BODY, fx.PULL_BODY)


def _post_sent(*, head: str) -> Any:
    """The POST a row with ``head`` sends, the first and each resend alike (``--base`` not given: ``main``)."""
    body: Dict[str, Any] = {
        fx.FIELD_TITLE: fx.PULL_TITLE,
        fx.FIELD_HEAD: head,
        fx.FIELD_BASE: fx.BRANCH_MAIN,
        fx.FIELD_BODY: fx.PULL_BODY,
    }
    return fx.NonGetRequest(method=fx.METHOD_POST, path=fx.PULLS_PATH, body=body)


# The read-back's query (issue #236 § Acceptance criteria): ``head`` in GitHub's ``user:ref-name`` form with the
# origin's owner, the command's base, open pull requests only, and GitHub's largest page.
QUERY_HEAD = "head"
QUERY_BASE = "base"
GITHUB_MAX_PER_PAGE = 100
HEAD_SEPARATOR = ":"
HEAD_FILTER = f"{fx.OWNER}{HEAD_SEPARATOR}{fx.FEATURE_BRANCH}"
#: A head that already holds ``HEAD_SEPARATOR``, a fork's branch: the read-back's ``head`` is it as given (issue #236
#: § Acceptance criteria), never ``<origin owner>:`` before it.
FORK_OWNER = "someone"
FORK_HEAD = f"{FORK_OWNER}{HEAD_SEPARATOR}{fx.FEATURE_BRANCH}"


def _read_back_values(*, head: str) -> Dict[str, Any]:
    """The read-back's query with ``head`` as its ``head``."""
    return {
        QUERY_HEAD: head,
        QUERY_BASE: fx.BRANCH_MAIN,
        fx.QUERY_STATE: fx.STATE_OPEN,
        fx.QUERY_PER_PAGE: GITHUB_MAX_PER_PAGE,
    }


READ_BACK_VALUES = _read_back_values(head=HEAD_FILTER)
#: The read-back's second page: its query, as the first page's ``link`` ``rel="next"`` target names it.
SECOND_PAGE = 2
SECOND_PAGE_VALUES: Dict[str, Any] = {**READ_BACK_VALUES, fx.QUERY_PAGE: SECOND_PAGE}

# The pull requests the host answers with: the one a read-back lists, a second one beside it, and the one a resend
# creates; distinct numbers, so the standard output shows which was printed.
LISTED_PULL = fx.pull_entry(number=77, title=fx.PULL_TITLE, body=fx.PULL_BODY)
SECOND_LISTED_PULL = fx.pull_entry(number=78, title=fx.PULL_TITLE, body=fx.PULL_BODY)
CREATED_PULL = fx.pull_entry(number=79, title=fx.PULL_TITLE, body=fx.PULL_BODY)
#: How many pull requests the read-back of a two-listed row lists, which its error names.
TWO_LISTED = 2

#: AC-1's 5xx range at its edges and the statuses between (``test/test_forge_support.py`` ``SERVER_ERROR_STATUSES``):
#: 502, 503 and 504 are the transport's ``TRANSIENT_STATUSES``, resent only for a GET, HEAD or PUT, so a POST answered
#: one reaches the command as it came; 599 is the class's last status.
SERVER_ERROR_STATUSES = (500, 502, 503, 504, 599)
ON_EACH_SERVER_ERROR = pytest.mark.parametrize(
    argnames="status", argvalues=[pytest.param(status, id=f"HTTP-{status}") for status in SERVER_ERROR_STATUSES]
)
#: The 5xx that answers every POST of AC-4's row but the last: outside ``SERVER_ERROR_STATUSES``, so only the last
#: answer's failure text holds the row's status.
EARLIER_SERVER_ERROR_STATUS = 501
SERVER_ERROR_MESSAGE = "Server Error"

#: The pulls URL as the transport's failure text names it (``transport.render_url``: quoted, no userinfo here).
PULLS_URL = f"{fx.API_ORIGIN}{fx.PULLS_PATH}"
#: The read-back's second page as the first page's ``link`` names it: a ``rel="next"`` target, which the transport's
#: ``pages`` follows as given.
SECOND_PAGE_URL = f"{PULLS_URL}?{urlencode(query=SECOND_PAGE_VALUES)}"
NEXT_PAGE_LINK = f'<{SECOND_PAGE_URL}>; rel="next"'
#: How the entry script's ``__main__`` writes a log record to standard error (its ``LOG_FORMAT``, level ``INFO``).
STDERR_FORMAT = "%(levelname)s: %(message)s"
STDERR_LEVEL = logging.INFO
#: How a line of standard error that ``_run_command`` logs for a raised ``GitHubAPIError`` begins: the error as
#: ``ERROR: <message>``, then, when it carries details, ``ERROR: Details: <indented JSON>``; a warning's line begins
#: ``WARNING: ``.
ERROR_LINE_PREFIX = f"{logging.getLevelName(level=logging.ERROR)}: "
LINE_END = "\n"
NOTHING_PRINTED = ""

Query = Dict[str, List[str]]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------------------------------------------------
# The timeline: the requests the host received and the pauses between them
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Sent:
    """A request of the timeline: its method, its path as sent and its decoded query."""

    method: str
    path: str
    query: Query

    @classmethod
    def of(cls, *, request: Any) -> Sent:
        """``request``, a ``github_wrapper_fixtures.RecordedRequest``, as the timeline holds it."""
        return cls(method=request.method, path=request.path, query=request.query)


@dataclass(frozen=True)
class Paused:
    """A pause of the timeline: the seconds ``pulls.py`` asked its ``time`` to sleep."""

    seconds: Optional[float]


Event = Union[Sent, Paused]

POST = Sent(method=fx.METHOD_POST, path=fx.PULLS_PATH, query={})
READ_BACK = Sent(method=fx.METHOD_GET, path=fx.PULLS_PATH, query=fx.query_of(values=READ_BACK_VALUES))
READ_BACK_SECOND_PAGE = Sent(method=fx.METHOD_GET, path=fx.PULLS_PATH, query=fx.query_of(values=SECOND_PAGE_VALUES))
#: The read-back of a row whose head is ``FORK_HEAD``: its ``head`` is ``FORK_HEAD`` exactly.
FORK_READ_BACK = Sent(
    method=fx.METHOD_GET, path=fx.PULLS_PATH, query=fx.query_of(values=_read_back_values(head=FORK_HEAD))
)


class _NotedPauses:
    """Stands in for the ``time`` of ``pulls.py``, as ``test/test_forge_support.py`` ``_NotedPauses`` does for
    ``ephemeral.py``: its ``sleep`` notes each pause with the count of requests the fake host had received when it
    began, and returns at once."""

    def __init__(self) -> None:
        self.host: Any = None
        self.noted: List[Tuple[int, float]] = []

    def sleep(self, seconds: float) -> None:
        """Note a pause of ``seconds`` after the requests received so far; wait for nothing."""
        received = 0 if self.host is None else len(self.host.requests)
        self.noted.append((received, seconds))

    def timeline(self, *, requests: Sequence[Any]) -> List[Event]:
        """``requests`` in order, each noted pause placed before the first request sent after it began."""
        events: List[Event] = []
        for index, request in enumerate(requests):
            events.extend(Paused(seconds=seconds) for received, seconds in self.noted if received == index)
            events.append(Sent.of(request=request))
        events.extend(Paused(seconds=seconds) for received, seconds in self.noted if received >= len(requests))
        return events


#: The fixture module's ``RouteSpec``, a route of a case's host state, named here because ``fx`` is loaded by path.
ROUTE_SPEC: Any = fx.RouteSpec


@dataclass(frozen=True)
class _HostHandingRouteSpec(ROUTE_SPEC):
    """A route spec that adds no route: installed on a run's fresh fake host, it hands that host to ``pauses``, so
    each pause is noted after the requests the host had received."""

    pauses: _NotedPauses

    def install(self, *, host: Any) -> None:
        """Hand ``host`` to ``pauses``."""
        self.pauses.host = host


# ---------------------------------------------------------------------------------------------------------------------
# The loaded ``pulls.py`` and its constants
# ---------------------------------------------------------------------------------------------------------------------


def _pulls_module() -> ModuleType:
    """``github_api.commands.pulls`` from the product scripts directory beside this suite, the module whose
    ``cmd_create_pr`` the entry script's parser carries; one imported from any other directory fails the calling
    test."""
    fx.import_api_module(name=REGISTRY)  # puts the product scripts directory on ``sys.path``
    module = importlib.import_module(name=PULLS_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == PULLS_FILE.resolve(), f"{PULLS_MODULE} was imported from {loaded_from}, not {PULLS_FILE}"
    return module


@dataclass(frozen=True)
class Recovery:
    """The loaded ``pulls.py`` and the constants the rows read from it, or the values of a ``create-pr`` without the
    recovery while it defines neither."""

    pulls: ModuleType
    attempts: int
    pause_seconds: Optional[float]

    @property
    def read_back(self) -> Tuple[Event, ...]:
        """One read-back as the timeline holds it: a pause of ``CREATE_RECOVERY_PAUSE_SECONDS``, then the request."""
        return (Paused(seconds=self.pause_seconds), READ_BACK)


def _recovery() -> Recovery:
    """The loaded ``pulls.py`` with ``CREATE_ATTEMPTS`` and ``CREATE_RECOVERY_PAUSE_SECONDS`` read from it."""
    pulls = _pulls_module()
    return Recovery(
        pulls=pulls,
        attempts=int(getattr(pulls, NAME_CREATE_ATTEMPTS, ATTEMPTS_WITHOUT_RECOVERY)),
        pause_seconds=getattr(pulls, NAME_PAUSE_SECONDS, PAUSE_WITHOUT_RECOVERY),
    )


# ---------------------------------------------------------------------------------------------------------------------
# The host's answers and a row
# ---------------------------------------------------------------------------------------------------------------------


def _server_error(*, status: int) -> Any:
    """GitHub's ``basic-error`` answer with the 5xx ``status``."""
    return fx.error_reply(status=status, message=SERVER_ERROR_MESSAGE)


def _listing(*, pulls: Sequence[Mapping[str, Any]]) -> Any:
    """A read-back's answer listing ``pulls``, one page."""
    return fx.Reply(body=list(pulls))


def _first_page_naming_the_next(*, pulls: Sequence[Mapping[str, Any]]) -> Any:
    """A read-back's first page listing ``pulls`` whose ``link`` names a next page, ``SECOND_PAGE_URL``."""
    return fx.Reply(body=list(pulls), headers={fx.HEADER_LINK: NEXT_PAGE_LINK})


def _second_page(*, pulls: Sequence[Mapping[str, Any]]) -> Any:
    """The route of the read-back's second page, ``SECOND_PAGE_VALUES``, listing ``pulls`` and naming no next page."""
    return fx.StaticRouteSpec(
        method=fx.METHOD_GET, url=fx.PULLS_PATH, replies=(_listing(pulls=pulls),), query=SECOND_PAGE_VALUES
    )


NOTHING_LISTED = _listing(pulls=())
ONE_LISTED = _listing(pulls=(LISTED_PULL,))
TWO_LISTED_ANSWER = _listing(pulls=(LISTED_PULL, SECOND_LISTED_PULL))
FIRST_PAGE_NAMING_THE_NEXT = _first_page_naming_the_next(pulls=())
CREATED = fx.Reply(status=fx.CREATED, body=CREATED_PULL)


def _transport_failure(*, status: int) -> str:
    """The transport's failure text of a POST to the pulls URL answered ``status`` (``transport._failed``), written
    out here: the method, the URL quoted, ``HTTP <status>``."""
    return f'GitHub API {fx.METHOD_POST} "{PULLS_URL}" failed: HTTP {status}'


@dataclass(frozen=True)
class RecoveryRow:
    """One row: ``create-pr --head <head>``, the POSTs answered ``creations`` in turn, the read-backs (their ``head``
    ``read_back_head``) ``read_backs`` in turn (the last of each repeating), and any ``further_routes``, such as a
    read-back's next page; the exit code, the standard output exactly and the timeline the run is to have."""

    name: str
    creations: Tuple[Any, ...]
    read_backs: Tuple[Any, ...]
    exit_code: int
    stdout: str
    timeline: Tuple[Event, ...]
    head: str = fx.FEATURE_BRANCH
    read_back_head: str = HEAD_FILTER
    further_routes: Tuple[Any, ...] = ()

    def case(self, *, pauses: _NotedPauses) -> Any:
        """The row as ``run_product_case`` runs it: its POSTs, each ``_post_sent`` of ``head``, are the case's
        ``writes``."""
        posts = sum(1 for event in self.timeline if event == POST)
        return fx.GoldenCase(
            name=self.name,
            argv=_argv(head=self.head),
            stdout=self.stdout,
            exit_code=self.exit_code,
            routes=(
                fx.StaticRouteSpec(method=fx.METHOD_POST, url=fx.PULLS_PATH, replies=self.creations),
                fx.StaticRouteSpec(
                    method=fx.METHOD_GET,
                    url=fx.PULLS_PATH,
                    replies=self.read_backs,
                    query=_read_back_values(head=self.read_back_head),
                ),
                *self.further_routes,
                _HostHandingRouteSpec(pauses=pauses),
            ),
            writes=(_post_sent(head=self.head),) * posts,
        )


def _stderr(*, records: Sequence[logging.LogRecord]) -> str:
    """What the entry script writes to standard error for ``records``: each of level ``INFO`` or above, one line."""
    formatter = logging.Formatter(fmt=STDERR_FORMAT)
    return "".join(
        f"{formatter.format(record=record)}{LINE_END}" for record in records if record.levelno >= STDERR_LEVEL
    )


def _run(
    *,
    recovery: Recovery,
    row: RecoveryRow,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> str:
    """Run ``row`` with ``_NotedPauses`` as the ``time`` of ``pulls.py``: ``run_product_case`` judges its exit code,
    standard output and POSTs, this its timeline; return its standard error."""
    pauses = _NotedPauses()
    # raising=False: ``pulls.py`` without the recovery has no ``time``; monkeypatch removes the attribute it added
    monkeypatch.setattr(target=recovery.pulls, name=TIME_ATTRIBUTE, value=pauses, raising=False)
    caplog.set_level(level=STDERR_LEVEL)
    requests = fx.run_product_case(case=row.case(pauses=pauses), root=root, monkeypatch=monkeypatch, capsys=capsys)
    timeline = pauses.timeline(requests=requests)
    assert timeline == list(row.timeline), (
        f"{row.name}: the requests and pauses were {timeline}, not {list(row.timeline)}"
    )
    return _stderr(records=caplog.records)


def _lines_naming(*, stderr: str, number: int) -> List[str]:
    """The lines of ``stderr`` that name ``number`` as a whole number."""
    return [line for line in stderr.splitlines() if re.search(pattern=rf"\b{number}\b", string=line)]


def _error_lines(*, stderr: str) -> List[str]:
    """The lines of ``stderr`` that the entry script logs for the raised ``GitHubAPIError``, each beginning
    ``ERROR_LINE_PREFIX``: the error's own line and its details' first line, never a warning's."""
    return [line for line in stderr.splitlines() if line.startswith(ERROR_LINE_PREFIX)]


# ---------------------------------------------------------------------------------------------------------------------
# AC-1, AC-2: the read-back before any other request
# ---------------------------------------------------------------------------------------------------------------------


@ON_EACH_SERVER_ERROR
def test_a_server_error_is_read_back_and_the_one_listed_printed(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1, AC-2: a POST answered 5xx is followed by one pause and the read-back, before any other request; the
    read-back listing one pull request, ``create-pr`` prints that record as it prints a created one, exits 0 and sends
    nothing more."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/one-listed/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(ONE_LISTED,),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=LISTED_PULL),
        timeline=(POST, *recovery.read_back),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_a_read_back_listing_two_raises_naming_the_count(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2: a read-back listing two pull requests raises ``GitHubAPIError`` naming the count: exit 1, nothing on
    standard output, no request after the read-back, and a line of standard error naming 2."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/two-listed/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(_listing(pulls=(LISTED_PULL, SECOND_LISTED_PULL)),),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST, *recovery.read_back),
    )
    stderr = _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    assert _lines_naming(stderr=stderr, number=TWO_LISTED), (
        f"{row.name}: no line of standard error names the {TWO_LISTED} pull requests listed: {stderr!r}"
    )


@ON_EACH_SERVER_ERROR
def test_a_failed_read_back_exits_1(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1, AC-2: a read-back that fails (a 404, which the transport neither resends nor waits out) exits 1 with
    nothing on standard output and no request after it."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/read-back-fails/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(fx.NOT_FOUND,),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST, *recovery.read_back),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


# ---------------------------------------------------------------------------------------------------------------------
# The read-back's pages and its head (issue #236 § Acceptance criteria: "every page"; "a head that already holds
# ``:`` is sent as given")
# ---------------------------------------------------------------------------------------------------------------------


@ON_EACH_SERVER_ERROR
def test_the_read_back_reads_every_page(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1, AC-2 and "every page": a read-back whose first page lists none and names a next page (a ``link``
    ``rel="next"`` to ``SECOND_PAGE_URL``), and whose second page lists the one pull request, reads both pages in turn
    and prints that record, exit 0, nothing more sent."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/one-listed-on-the-second-page/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(FIRST_PAGE_NAMING_THE_NEXT,),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=LISTED_PULL),
        timeline=(POST, *recovery.read_back, READ_BACK_SECOND_PAGE),
        further_routes=(_second_page(pulls=(LISTED_PULL,)),),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_the_read_back_keeps_the_first_page_after_reading_the_next(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1, AC-2 and "every page": a read-back whose first page lists the one pull request and names a next page,
    and whose second page lists none, reads both pages in turn and prints the first page's record, exit 0, no second
    POST: the second page adds to the first page's pull requests, never replaces them."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/one-listed-on-the-first-page-of-two/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(_first_page_naming_the_next(pulls=(LISTED_PULL,)),),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=LISTED_PULL),
        timeline=(POST, *recovery.read_back, READ_BACK_SECOND_PAGE),
        further_routes=(_second_page(pulls=()),),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_a_read_back_listing_one_on_each_page_raises_naming_the_count(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2 and "every page": a read-back whose first page lists one pull request and names a next page, and whose
    second page lists another, lists two: it raises ``GitHubAPIError`` naming the count, rather than printing either:
    exit 1, nothing on standard output, both pages read, no request after the second, and the raised error's line of
    standard error naming 2."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/one-listed-on-each-of-two-pages/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(_first_page_naming_the_next(pulls=(LISTED_PULL,)),),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST, *recovery.read_back, READ_BACK_SECOND_PAGE),
        further_routes=(_second_page(pulls=(SECOND_LISTED_PULL,)),),
    )
    stderr = _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    reported = _error_lines(stderr=stderr)
    assert _lines_naming(stderr=LINE_END.join(reported), number=TWO_LISTED), (
        f"{row.name}: no line of the raised error names the {TWO_LISTED} pull requests listed: {reported!r}"
    )


@ON_EACH_SERVER_ERROR
def test_a_head_holding_the_separator_is_read_back_as_given(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1, AC-2: ``create-pr --head someone:issue-17-wrapper``, a head that already holds ``:``, has its read-back's
    ``head`` sent as given, ``FORK_HEAD`` exactly, not with the origin's owner before it; the one listed is printed,
    exit 0, nothing more sent."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-2/head-holding-the-separator/HTTP-{status}",
        creations=(_server_error(status=status),),
        read_backs=(ONE_LISTED,),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=LISTED_PULL),
        timeline=(POST, Paused(seconds=recovery.pause_seconds), FORK_READ_BACK),
        head=FORK_HEAD,
        read_back_head=FORK_HEAD,
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


# ---------------------------------------------------------------------------------------------------------------------
# AC-3: the resend after a read-back listing none
# ---------------------------------------------------------------------------------------------------------------------


@ON_EACH_SERVER_ERROR
def test_an_empty_read_back_resends_the_same_post(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3: the read-back listing none, ``create-pr`` resends the same POST (two equal POST bodies) and prints what
    the successful resend answers, exit 0."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-3/resend-created/HTTP-{status}",
        creations=(_server_error(status=status), CREATED),
        read_backs=(NOTHING_LISTED,),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=CREATED_PULL),
        timeline=(POST, *recovery.read_back, POST),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_a_resend_answered_422_is_read_back_once_more(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3: a resend answered 422 gets one more pause and read-back; that read-back listing one pull request, it is
    printed, exit 0."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-3/resend-422-then-one-listed/HTTP-{status}",
        creations=(_server_error(status=status), fx.PULL_EXISTS),
        read_backs=(NOTHING_LISTED, ONE_LISTED),
        exit_code=fx.EXIT_OK,
        stdout=fx.printed_json(value=LISTED_PULL),
        timeline=(POST, *recovery.read_back, POST, *recovery.read_back),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_a_resend_answered_422_and_read_back_empty_raises(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3: a resend answered 422 whose read-back lists none raises ``GitHubAPIError``: exit 1, nothing on standard
    output, two POSTs, two read-backs and no request after the second."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-3/resend-422-then-none-listed/HTTP-{status}",
        creations=(_server_error(status=status), fx.PULL_EXISTS),
        read_backs=(NOTHING_LISTED, NOTHING_LISTED),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST, *recovery.read_back, POST, *recovery.read_back),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


@ON_EACH_SERVER_ERROR
def test_a_resend_answered_422_and_read_back_two_raises_naming_the_count(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3: a resend answered 422 whose read-back lists two pull requests raises ``GitHubAPIError`` naming the
    count, rather than printing one of them: exit 1, nothing on standard output, two POSTs, two read-backs, no request
    after the second, and the raised error's line of standard error naming 2."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-3/resend-422-then-two-listed/HTTP-{status}",
        creations=(_server_error(status=status), fx.PULL_EXISTS),
        read_backs=(NOTHING_LISTED, TWO_LISTED_ANSWER),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST, *recovery.read_back, POST, *recovery.read_back),
    )
    stderr = _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    reported = _error_lines(stderr=stderr)
    assert _lines_naming(stderr=LINE_END.join(reported), number=TWO_LISTED), (
        f"{row.name}: no line of the raised error names the {TWO_LISTED} pull requests listed: {reported!r}"
    )


# ---------------------------------------------------------------------------------------------------------------------
# AC-4: the bound
# ---------------------------------------------------------------------------------------------------------------------


@ON_EACH_SERVER_ERROR
def test_every_post_a_server_error_raises_at_the_bound(
    status: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4: every POST answered 5xx and every read-back listing none, ``create-pr`` sends ``CREATE_ATTEMPTS`` POSTs,
    each followed by a pause and a read-back, then nothing more, and exits 1; the raised error's line of standard error
    (``ERROR: ...``; each POST's warning line holds the failure text and a count too, so no warning is read) holds the
    transport's failure text of the last answer (``POST``, the pulls URL, ``HTTP <status>``) and names the count."""
    recovery = _recovery()
    earlier = tuple(_server_error(status=EARLIER_SERVER_ERROR_STATUS) for _ in range(recovery.attempts - 1))
    attempt = (POST, *recovery.read_back)
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/AC-4/bound-reached/HTTP-{status}",
        creations=(*earlier, _server_error(status=status)),
        read_backs=(NOTHING_LISTED,),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=attempt * recovery.attempts,
    )
    stderr = _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    failure = _transport_failure(status=status)
    reported = _error_lines(stderr=stderr)
    holding = [line for line in reported if failure in line]
    assert holding, f"{row.name}: no line of the raised error holds the last answer's {failure!r}: {reported!r}"
    counted = [
        line
        for line in holding
        if re.search(
            pattern=rf"\b{recovery.attempts}\b", string=re.sub(pattern=re.escape(pattern=failure), repl="", string=line)
        )
    ]
    assert counted, f"{row.name}: no line holding {failure!r} names the count {recovery.attempts}: {holding}"


# ---------------------------------------------------------------------------------------------------------------------
# UB-2: a 4xx first answer raises at once
# ---------------------------------------------------------------------------------------------------------------------


def test_a_first_answer_422_raises_with_no_read_back(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-2: a first answer of 422 raises at once: one POST, no pause and no read-back (the host would list a pull
    request, which a read-back would print), exit 1 with nothing on standard output."""
    recovery = _recovery()
    row = RecoveryRow(
        name=f"{ROW_PREFIX}/UB-2/first-answer-422",
        creations=(fx.PULL_EXISTS,),
        read_backs=(ONE_LISTED,),
        exit_code=fx.EXIT_API_ERROR,
        stdout=NOTHING_PRINTED,
        timeline=(POST,),
    )
    _run(recovery=recovery, row=row, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
