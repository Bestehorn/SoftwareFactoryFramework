"""The fake GitHub host the wrapper suites share: every request is scripted, recorded and answered without a socket.

Loaded by path (``importlib.util.spec_from_file_location``, as ``test_wrapper_delivery.load`` loads a wrapper) and
never collected, since its name matches no ``test_*.py`` pattern. Installed from
``src/payload/test/github_wrapper_fixtures.py`` to ``test/github_wrapper_fixtures.py``, beside the suites that load it.

``FakeGitHub.install`` patches ``urllib.request.HTTPSHandler.https_open`` and ``HTTPHandler.http_open``. Every opener
in the process (the product wrapper's and the replaced fork's) then reaches the fake instead of a socket, while
urllib's ``HTTPErrorProcessor`` and redirect handling, and any handler a wrapper adds, run unchanged on its answers.
An answer is a ``urllib.response.addinfourl`` with ``msg`` set, which ``HTTPErrorProcessor.http_response`` reads, as
``AbstractHTTPHandler.do_open`` sets it on a real response. Each request is recorded with its method, URL, body and
the headers ``do_open`` sends (``unredirected_hdrs`` merged with ``headers``), their names lower-cased so a lookup is
case-insensitive.

* A static route answers one method, endpoint and decoded query with its replies in order, the last one repeating.
* A list route answers ``GET`` with the ``page``/``per_page`` slice of a canned list, and a ``link`` ``rel="next"``
  while items remain.
* A list failure route answers ``GET`` on a list endpoint with one scripted reply whatever page is asked for, so a
  caller's own paging parameters meet it as they meet a list route.
* An uncredentialed route answers as a static route does, but only a request that carries no ``authorization``
  header: a storage host's, which a download's redirect reaches without the GitHub credential. A request that carries
  one is unrouted.
* A request no route answers fails the test with ``pytest.fail``, which no ``except Exception`` swallows, and stays in
  ``unrouted`` for the teardown check.

A route named by a path is on ``https://api.github.com``; a route anywhere else is named by its absolute URL. An
endpoint is the scheme, the userinfo, the host, the port (the scheme's default when the URL names none) and the path,
so a request carrying userinfo never matches a route without it.

The golden table ``CASES`` (design "Testing Strategy", UB-1.1) holds, for each case, the argv, the host state (the
temporary project's files and the fake host's routes), the exact standard output, the exit code and the requests other
than ``GET`` (method, path, decoded query, JSON body). Every value is the own output of the fork the product replaced,
the copy of ``scripts/github_wrapper.py`` at the tag ``v2026.11.10.1``, as
``git show v2026.11.10.1:scripts/github_wrapper.py`` prints it: ``test/test_github_wrapper_fork_parity.py`` runs every
case that is neither ``c_only`` nor a delivery verb's against that copy, and ``test_github_wrapper_compat.py`` runs
every case against the product's entry script. Both build the project with ``enter_project`` and judge with
``assert_outcome`` and ``assert_log``, so the two compare alike.
"""

from __future__ import annotations

import http.client
import importlib
import importlib.util
import io
import json
import logging
import re
import socket
import sys
import urllib.request
import urllib.response
import zipfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from http import HTTPStatus
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Type, Union
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
PACKAGE = "github_api"
API_ORIGIN = "https://api.github.com"
DEFAULT_PORTS = {"http": 80, "https": 443}
DEFAULT_PER_PAGE = 30  # GitHub's page size when a list request names none (conventions.md "Pagination")
FIRST_PAGE = 1
QUERY_PAGE = "page"
QUERY_PER_PAGE = "per_page"
PAGING_PARAMETERS = (QUERY_PAGE, QUERY_PER_PAGE)
HEADER_AUTHORIZATION = "authorization"
HEADER_CONTENT_TYPE = "content-type"
HEADER_LINK = "link"
HEADER_LOCATION = "location"
MEDIA_TYPE_JSON = "application/json; charset=utf-8"
#: The ``Content-Type`` the product's and the fork's ``CONTENT_TYPE_JSON`` send with a JSON request body.
CONTENT_TYPE_JSON = "application/json"
FIELD_TOTAL_COUNT = "total_count"
METHOD_GET = "GET"

Query = Dict[str, List[str]]
QueryValue = Union[str, int, Sequence[Union[str, int]]]


def import_api_module(*, name: str) -> ModuleType:
    """Import ``github_api.<name>`` from the ``scripts`` directory beside this suite.

    While the module file is not written, the calling test fails on this assertion rather than on a collection error;
    a ``github_api`` imported from any other directory fails it too, so a suite never tests another copy.
    """
    path = SCRIPTS_DIR / PACKAGE / f"{name}.py"
    assert path.is_file(), f"{PACKAGE}/{name}.py is not written: {path} does not exist"
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    module = importlib.import_module(name=f"{PACKAGE}.{name}")
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == path.resolve(), f"{PACKAGE}.{name} was imported from {loaded_from}, not from {path}"
    return module


def decode_query(*, query: str) -> Query:
    """A URL query as ``parse_qs`` decodes it, blank values kept: the form routes and recorded requests compare in."""
    return parse_qs(qs=query, keep_blank_values=True)


def query_of(*, values: Optional[Mapping[str, QueryValue]]) -> Query:
    """A query given as a mapping, in ``decode_query``'s form: every value a list of strings."""
    decoded: Query = {}
    for name, value in (values or {}).items():
        items = list(value) if isinstance(value, (list, tuple)) else [value]
        decoded[name] = [str(item) for item in items]
    return decoded


@dataclass(frozen=True)
class Endpoint:
    """Where a request goes: scheme, userinfo, host, port (the scheme's default when the URL names none) and path."""

    scheme: str
    userinfo: str
    host: str
    port: int
    path: str

    @classmethod
    def of(cls, *, url: str) -> Endpoint:
        """The endpoint of an absolute URL; ``ValueError`` when its port is not a number."""
        parts = urlsplit(url)
        scheme = parts.scheme.lower()
        userinfo, _, _ = parts.netloc.rpartition("@")
        return cls(
            scheme=scheme,
            userinfo=userinfo,
            host=(parts.hostname or "").lower(),
            port=parts.port or DEFAULT_PORTS.get(scheme, 0),
            path=parts.path or "/",
        )


def _target_of(*, url: str) -> Tuple[Endpoint, Query]:
    """The endpoint and decoded query a route names: a path is on the API host, anything else is an absolute URL."""
    absolute = f"{API_ORIGIN}{url}" if url.startswith("/") else url
    return Endpoint.of(url=absolute), decode_query(query=urlsplit(absolute).query)


def _bytes_of(*, data: Any) -> Optional[bytes]:
    """A request body as bytes: what ``http.client`` sends for bytes, a file object or an iterable of bytes."""
    if data is None:
        return None
    if isinstance(data, (bytes, bytearray, memoryview)):
        return bytes(data)
    if hasattr(data, "read"):
        return bytes(data.read())
    return b"".join(bytes(chunk) for chunk in data)


def _reason_of(*, status: int) -> str:
    """The reason phrase a server sends with ``status``; empty for a status ``http.HTTPStatus`` does not name."""
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return ""


def _last_int(*, query: Query, name: str, default: int) -> int:
    """The last value of the query parameter ``name`` as an integer, ``default`` when it is absent."""
    values = query.get(name)
    return int(values[-1]) if values else default


@dataclass
class RecordedRequest:
    """One request as the fake host received it."""

    method: str
    url: str
    body: Optional[bytes]
    headers: Dict[str, str]

    @classmethod
    def of(cls, *, request: urllib.request.Request) -> RecordedRequest:
        """Record ``request`` with the headers ``AbstractHTTPHandler.do_open`` sends, their names lower-cased."""
        sent = dict(request.unredirected_hdrs)
        sent.update({name: value for name, value in request.headers.items() if name not in sent})
        return cls(
            method=request.get_method(),
            url=request.full_url,
            body=_bytes_of(data=request.data),
            headers={name.lower(): value for name, value in sent.items()},
        )

    @property
    def path(self) -> str:
        """The URL's path, as sent."""
        return urlsplit(self.url).path

    @property
    def query(self) -> Query:
        """The URL's query, decoded."""
        return decode_query(query=urlsplit(self.url).query)

    def header(self, *, name: str) -> Optional[str]:
        """The value sent under ``name``, compared case-insensitively; ``None`` when it was not sent."""
        return self.headers.get(name.lower())

    def json(self) -> Any:
        """The body parsed as JSON; ``None`` when there is none."""
        return json.loads(self.body.decode("utf-8")) if self.body else None


class FakeResponse(urllib.response.addinfourl):
    """A scripted answer: an ``addinfourl`` whose ``msg`` is the reason phrase, as ``do_open`` sets it, and which also
    answers ``reason``, ``getheader`` and ``getheaders`` as ``http.client.HTTPResponse`` does."""

    def __init__(self, *, body: bytes, headers: http.client.HTTPMessage, url: str, status: int) -> None:
        super().__init__(fp=io.BytesIO(body), headers=headers, url=url, code=status)
        self.reason = _reason_of(status=status)
        self.msg = self.reason

    def getheader(self, name: str, default: Optional[str] = None) -> Optional[str]:
        """Every value sent under ``name``, joined as ``HTTPResponse.getheader`` joins them; ``default`` if none."""
        values = self.headers.get_all(name)
        return ", ".join(values) if values else default

    def getheaders(self) -> List[Tuple[str, str]]:
        """Every header as a ``(name, value)`` pair, in the order sent."""
        return list(self.headers.items())


@dataclass
class Reply:
    """One scripted response: its status, its headers and its body. A ``bytes`` body is sent as given; any other value
    but ``None`` is sent as JSON with a JSON ``content-type`` unless ``headers`` names one; ``None`` sends no body."""

    status: int = 200
    body: Any = None
    headers: Mapping[str, str] = field(default_factory=dict)

    def _is_json(self) -> bool:
        return self.body is not None and not isinstance(self.body, (bytes, bytearray))

    def encoded(self) -> bytes:
        """The body's bytes on the wire."""
        if self.body is None:
            return b""
        if isinstance(self.body, (bytes, bytearray)):
            return bytes(self.body)
        return json.dumps(self.body).encode("utf-8")

    def response(self, *, url: str) -> FakeResponse:
        """This reply as the answer to a request for ``url``."""
        message = http.client.HTTPMessage()
        named = {name.lower() for name in self.headers}
        if self._is_json() and HEADER_CONTENT_TYPE not in named:
            message[HEADER_CONTENT_TYPE] = MEDIA_TYPE_JSON
        for name, value in self.headers.items():
            message[name] = value
        return FakeResponse(body=self.encoded(), headers=message, url=url, status=self.status)


def redirect(*, status: int, location: str) -> Reply:
    """A redirect to ``location``, in the ``location`` header urllib's ``HTTPRedirectHandler`` reads."""
    return Reply(status=status, headers={HEADER_LOCATION: location})


@dataclass
class Route:
    """A static route: one method, endpoint and decoded query, answered with ``replies`` in order, the last repeated."""

    method: str
    endpoint: Endpoint
    query: Query
    replies: List[Reply]
    served: int = 0

    def matches(self, *, request: RecordedRequest, endpoint: Endpoint) -> bool:
        """Whether this route answers ``request``, sent to ``endpoint``."""
        return request.method == self.method and endpoint == self.endpoint and request.query == self.query

    def reply_to(self, *, request: RecordedRequest) -> Reply:
        """The next reply in order; the last one again once all have been served."""
        del request  # a static route answers every request it matches alike, in turn
        reply = self.replies[min(self.served, len(self.replies) - 1)]
        self.served += 1
        return reply


@dataclass
class UncredentialedRoute(Route):
    """A static route that answers only a request carrying no ``authorization`` header: a storage host's, which a
    download's redirect reaches without the GitHub credential. A request that carries one stays unrouted."""

    def matches(self, *, request: RecordedRequest, endpoint: Endpoint) -> bool:
        """Whether this route answers ``request``, sent to ``endpoint`` without a credential."""
        uncredentialed = request.header(name=HEADER_AUTHORIZATION) is None
        return uncredentialed and super().matches(request=request, endpoint=endpoint)


@dataclass
class ListRoute:
    """A list route: ``GET`` on one endpoint and decoded query (``page`` and ``per_page`` aside), answered with that
    page's slice of ``items`` (inside ``{"total_count": ..., <item_key>: [...]}`` when ``item_key`` is given) and a
    ``link`` ``rel="next"`` to the following page while items remain."""

    endpoint: Endpoint
    query: Query
    items: List[Any]
    item_key: Optional[str] = None
    headers: Mapping[str, str] = field(default_factory=dict)

    def matches(self, *, request: RecordedRequest, endpoint: Endpoint) -> bool:
        """Whether this route answers ``request``, sent to ``endpoint``: its query apart from the paging parameters."""
        fixed = {name: values for name, values in request.query.items() if name not in PAGING_PARAMETERS}
        return request.method == METHOD_GET and endpoint == self.endpoint and fixed == self.query

    def reply_to(self, *, request: RecordedRequest) -> Reply:
        """The page ``request`` asks for, with a ``link`` to the next page while items remain."""
        page = max(_last_int(query=request.query, name=QUERY_PAGE, default=FIRST_PAGE), FIRST_PAGE)
        per_page = _last_int(query=request.query, name=QUERY_PER_PAGE, default=DEFAULT_PER_PAGE)
        start = (page - 1) * per_page
        chunk = self.items[start : start + per_page]
        headers = dict(self.headers)
        if start + per_page < len(self.items):
            next_url = self._page_url(request=request, page=page + 1, per_page=per_page)
            headers[HEADER_LINK] = f'<{next_url}>; rel="next"'
        body: Any = chunk if self.item_key is None else {FIELD_TOTAL_COUNT: len(self.items), self.item_key: chunk}
        return Reply(body=body, headers=headers)

    def _page_url(self, *, request: RecordedRequest, page: int, per_page: int) -> str:
        parts = urlsplit(request.url)
        pairs = [(name, value) for name, values in self.query.items() for value in values]
        pairs.extend([(QUERY_PER_PAGE, str(per_page)), (QUERY_PAGE, str(page))])
        return f"{parts.scheme}://{parts.netloc}{parts.path}?{urlencode(query=pairs)}"


@dataclass
class ListFailureRoute(ListRoute):
    """A list route whose every page fails: ``GET`` on one endpoint and decoded query (``page`` and ``per_page``
    aside), answered with ``failure`` whichever page is asked for."""

    failure: Reply = field(default_factory=Reply)

    def reply_to(self, *, request: RecordedRequest) -> Reply:
        """``failure``, for every page."""
        del request  # every page of a failing list fails alike
        return self.failure


class FakeGitHub:
    """The fake host: scripted routes, each request recorded in ``requests``, an unanswered one also in ``unrouted``."""

    def __init__(self) -> None:
        self.requests: List[RecordedRequest] = []
        self.unrouted: List[RecordedRequest] = []
        self._routes: List[Union[Route, ListRoute]] = []

    def route(
        self,
        *,
        method: str,
        url: str,
        replies: Sequence[Reply],
        query: Optional[Mapping[str, QueryValue]] = None,
    ) -> None:
        """Answer ``method`` on ``url`` (a path on the API host, or an absolute URL) with ``replies`` in order, the last
        repeating. The decoded query a request must carry is the URL's own, updated with ``query``."""
        self._routes.append(self._static_route(kind=Route, method=method, url=url, replies=replies, query=query))

    def uncredentialed_route(
        self,
        *,
        method: str,
        url: str,
        replies: Sequence[Reply],
        query: Optional[Mapping[str, QueryValue]] = None,
    ) -> None:
        """As ``route``, but only for a request that carries no ``authorization`` header; one that carries it is left
        unrouted, so the test fails."""
        self._routes.append(
            self._static_route(kind=UncredentialedRoute, method=method, url=url, replies=replies, query=query)
        )

    @staticmethod
    def _static_route(
        *,
        kind: Type[Route],
        method: str,
        url: str,
        replies: Sequence[Reply],
        query: Optional[Mapping[str, QueryValue]],
    ) -> Route:
        assert replies, f"the route {method} {url} needs at least one reply"
        endpoint, decoded = _target_of(url=url)
        decoded.update(query_of(values=query))
        return kind(method=method.upper(), endpoint=endpoint, query=decoded, replies=list(replies))

    def list_route(
        self,
        *,
        url: str,
        items: Sequence[Any],
        query: Optional[Mapping[str, QueryValue]] = None,
        item_key: Optional[str] = None,
        headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        """Serve ``items`` as a paged list on ``url`` (a path on the API host, or an absolute URL) for every request
        whose query, apart from ``page`` and ``per_page``, is the URL's own updated with ``query``."""
        endpoint, decoded = _target_of(url=url)
        decoded.update(query_of(values=query))
        self._routes.append(
            ListRoute(
                endpoint=endpoint, query=decoded, items=list(items), item_key=item_key, headers=dict(headers or {})
            )
        )

    def list_failure(self, *, url: str, failure: Reply, query: Optional[Mapping[str, QueryValue]] = None) -> None:
        """Answer every ``GET`` on ``url`` (a path on the API host, or an absolute URL) whose query, apart from ``page``
        and ``per_page``, is the URL's own updated with ``query``, with ``failure``: a list that fails on any page."""
        endpoint, decoded = _target_of(url=url)
        decoded.update(query_of(values=query))
        self._routes.append(ListFailureRoute(endpoint=endpoint, query=decoded, items=[], failure=failure))

    def install(self, *, monkeypatch: pytest.MonkeyPatch) -> None:
        """Answer every ``http`` and ``https`` request any urllib opener in this process sends, until the test ends."""

        def open_on_the_fake(handler: urllib.request.BaseHandler, req: urllib.request.Request) -> FakeResponse:
            del handler  # every opener's HTTP and HTTPS handler reaches the one fake host
            return self.answer(request=req)

        monkeypatch.setattr(target=urllib.request.HTTPSHandler, name="https_open", value=open_on_the_fake)
        monkeypatch.setattr(target=urllib.request.HTTPHandler, name="http_open", value=open_on_the_fake)

    def answer(self, *, request: urllib.request.Request) -> FakeResponse:
        """Record ``request`` and answer it from the first route that matches; fail the test when none does."""
        recorded = RecordedRequest.of(request=request)
        self.requests.append(recorded)
        route = self._route_for(request=recorded)
        if route is None:
            self.unrouted.append(recorded)
            pytest.fail(reason=f"the fake GitHub host has no route for {recorded.method} {recorded.url}", pytrace=False)
        assert route is not None  # pytest.fail raises; this narrows the type where pytest's stubs are not installed
        return route.reply_to(request=recorded).response(url=recorded.url)

    def urls(self) -> List[str]:
        """The URL of every request received, in order."""
        return [request.url for request in self.requests]

    def assert_every_request_routed(self) -> None:
        """Fail when any request reached the host without a route, whatever the code under test did with the failure."""
        unrouted = [f"{request.method} {request.url}" for request in self.unrouted]
        assert not unrouted, f"the fake GitHub host received requests no route answers: {unrouted}"

    def _route_for(self, *, request: RecordedRequest) -> Optional[Union[Route, ListRoute]]:
        try:
            endpoint = Endpoint.of(url=request.url)
        except ValueError:
            return None
        for route in self._routes:
            if route.matches(request=request, endpoint=endpoint):
                return route
        return None


# ---------------------------------------------------------------------------------------------------------------------
# The golden case table (design "Testing Strategy"; UB-1.1)
# ---------------------------------------------------------------------------------------------------------------------

EXIT_OK = 0
EXIT_API_ERROR = 1
EXIT_REFUSED = 2  # a usage error, a credential refusal or a repository refusal
EXIT_OF_A_MESSAGE = 1  # what the interpreter exits with when ``sys.exit`` is handed a message

METHOD_POST = "POST"
METHOD_PATCH = "PATCH"
QUERY_STATE = "state"
QUERY_LABELS = "labels"
QUERY_ASSIGNEE = "assignee"

FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_NAME = "name"
FIELD_ID = "id"
FIELD_USER = "user"
FIELD_LOGIN = "login"
FIELD_ASSIGNEES = "assignees"
FIELD_URL = "url"
FIELD_HTML_URL = "html_url"
FIELD_PULL_REQUEST = "pull_request"
FIELD_MESSAGE = "message"
FIELD_DOCUMENTATION_URL = "documentation_url"
FIELD_STATUS = "status"
FIELD_ERRORS = "errors"
FIELD_RESOURCE = "resource"
FIELD_CODE = "code"
FIELD_FIELD = "field"

STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"
LABEL_IN_PROGRESS = "in-progress"
ANY_ASSIGNEE = "*"
USER_LOGIN = "octocat"

OWNER = "o"
REPOSITORY = "r"
WEB_ORIGIN = "https://github.com"
ISSUES_PATH = f"/repos/{OWNER}/{REPOSITORY}/issues"
DOCUMENTATION_URL = "https://docs.github.com/rest"

CREDENTIALS_FILE = Path("credentials") / "github-pat.txt"
GIT_CONFIG_FILE = Path(".git") / "config"
FIXTURE_TOKEN = "ghp_TFixtureCredential"  # pragma: allowlist secret
PLACEHOLDER_TOKEN = "PASTE_YOUR_GITHUB_PAT_HERE"
TWO_TOKENS = "ghp_TFirstToken\nghp_TSecondToken\n"  # pragma: allowlist secret
#: The fixture token between smart quotes in a file saved as Windows-1252, as a paste from a word processor leaves it:
#: ``0x93`` and ``0x94`` start no UTF-8 sequence, so the file is not UTF-8 and the fork's ``_one_token`` refuses it.
CP1252_QUOTED_TOKEN = f"“{FIXTURE_TOKEN}”\n".encode(encoding="cp1252")

ORIGIN_HTTPS = f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}.git"
ORIGIN_SSH = f"git@github.com:{OWNER}/{REPOSITORY}.git"
ORIGIN_FOREIGN = f"https://gitlab.com/{OWNER}/{REPOSITORY}.git"
#: A GitHub ``origin`` the fork's ``_detect_repo`` pattern does not parse, since its repository name holds a ``.``; the
#: userinfo cases put a token, and a user and password, in front of it (design UB-1.1).
ORIGIN_UNPARSEABLE = "https://github.com/o/socket.io.git"
ORIGIN_UNPARSEABLE_WITHOUT_SCHEME = "github.com/o/socket.io.git"
USERINFO_TOKEN = "ghp_T"  # pragma: allowlist secret
USERINFO_PASSWORD = "secret"  # pragma: allowlist secret
ORIGIN_USERINFO_TOKEN = "https://ghp_T@github.com/o/socket.io.git"  # pragma: allowlist secret
ORIGIN_USERINFO_PASSWORD = "https://user:secret@github.com/o/socket.io.git"  # pragma: allowlist secret
#: The ``.git/config`` file named in a refusal, in either separator: ``.git/config`` or this platform's spelling.
GIT_CONFIG_NAMED = r"\.git[/\\]config"

#: The delivery verbs (UB-1.2): their golden behaviour is the steward's, so the fork parity test runs no case of theirs.
DELIVERY_SUBCOMMANDS = frozenset(
    {"enqueue-pr", "dequeue-pr", "queue-status", "wait-landed", "check-handoff", "check-landed"}
)


def git_config(*, origin: Optional[str]) -> str:
    """A ``.git/config`` as ``git init`` and ``git remote add origin <origin>`` write it; without ``origin``, none."""
    lines = ["[core]", "\trepositoryformatversion = 0", "\tbare = false"]
    if origin is not None:
        lines.extend(['[remote "origin"]', f"\turl = {origin}", "\tfetch = +refs/heads/*:refs/remotes/origin/*"])
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class Project:
    """The temporary project a case runs in: the text of ``credentials/github-pat.txt`` and of ``.git/config``
    (``None``: the file is absent) and further files, each a path relative to the project root and its text. A
    ``bytes`` credential is the file's bytes as given, so a case can hold a file that is not UTF-8."""

    credential: Optional[Union[str, bytes]] = f"{FIXTURE_TOKEN}\n"
    config: Optional[str] = git_config(origin=ORIGIN_HTTPS)
    files: Tuple[Tuple[str, str], ...] = ()

    def build(self, *, root: Path) -> None:
        """Write the project's files under ``root``: text as UTF-8 bytes, so no newline is translated, and ``bytes``
        as given."""
        written: List[Tuple[Path, Union[str, bytes]]] = [(Path(name), text) for name, text in self.files]
        if self.credential is not None:
            written.append((CREDENTIALS_FILE, self.credential))
        if self.config is not None:
            written.append((GIT_CONFIG_FILE, self.config))
        for name, content in written:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data=content if isinstance(content, bytes) else content.encode(encoding="utf-8"))


class RouteSpec(ABC):
    """One route of a case's host state; ``install`` adds it to the fresh fake host of each run."""

    @abstractmethod
    def install(self, *, host: FakeGitHub) -> None:
        """Add this route to ``host``."""


@dataclass(frozen=True)
class StaticRouteSpec(RouteSpec):
    """``FakeGitHub.route``'s arguments: one method on one URL, answered with ``replies`` in turn, the last repeated."""

    method: str
    url: str
    replies: Tuple[Reply, ...]
    query: Mapping[str, QueryValue] = field(default_factory=dict)

    def install(self, *, host: FakeGitHub) -> None:
        """Add the static route to ``host``."""
        host.route(method=self.method, url=self.url, replies=self.replies, query=self.query)


@dataclass(frozen=True)
class UncredentialedRouteSpec(StaticRouteSpec):
    """``FakeGitHub.uncredentialed_route``'s arguments: a static route that a request carrying a credential misses."""

    def install(self, *, host: FakeGitHub) -> None:
        """Add the uncredentialed route to ``host``."""
        host.uncredentialed_route(method=self.method, url=self.url, replies=self.replies, query=self.query)


@dataclass(frozen=True)
class ListRouteSpec(RouteSpec):
    """``FakeGitHub.list_route``'s arguments: ``items`` served as ``page``/``per_page`` slices with a ``link``, inside
    ``{"total_count": ..., <item_key>: [...]}`` when ``item_key`` is given."""

    url: str
    items: Tuple[Any, ...]
    query: Mapping[str, QueryValue] = field(default_factory=dict)
    item_key: Optional[str] = None

    def install(self, *, host: FakeGitHub) -> None:
        """Add the list route to ``host``."""
        host.list_route(url=self.url, items=self.items, query=self.query, item_key=self.item_key)


@dataclass(frozen=True)
class ListFailureRouteSpec(RouteSpec):
    """``FakeGitHub.list_failure``'s arguments: every page of a list answered with ``failure``."""

    url: str
    failure: Reply
    query: Mapping[str, QueryValue] = field(default_factory=dict)

    def install(self, *, host: FakeGitHub) -> None:
        """Add the list failure route to ``host``."""
        host.list_failure(url=self.url, failure=self.failure, query=self.query)


@dataclass(frozen=True)
class NonGetRequest:
    """A request other than ``GET`` as the golden comparison sees it: method, path as sent, decoded query, and body:
    parsed as JSON, or the bytes as sent for a body that is not JSON (issue #46 design D5)."""

    method: str
    path: str
    body: Any = None
    query: Query = field(default_factory=dict)

    @classmethod
    def of(cls, *, request: RecordedRequest) -> NonGetRequest:
        """``request`` in the comparison's form: its body parsed as JSON when its ``content-type`` is absent or
        ``application/json``, its bytes as sent under any other ``content-type``, so a body that is not UTF-8 is
        compared rather than decoded."""
        content_type = request.header(name=HEADER_CONTENT_TYPE)
        body = request.json() if content_type is None or content_type == CONTENT_TYPE_JSON else request.body
        return cls(method=request.method, path=request.path, body=body, query=request.query)


@dataclass(frozen=True)
class LogExpectation:
    """What a case's log records hold: one record matching every pattern of ``refusal``, and none of ``withheld`` in
    any record, nor on standard error."""

    refusal: Tuple[str, ...]
    withheld: Tuple[str, ...]


@dataclass(frozen=True)
class GoldenCase:
    """One row of ``CASES``: run ``argv`` in ``project`` against a fake host holding ``routes``; standard output is
    ``stdout`` exactly, the exit code ``exit_code`` and the requests other than ``GET`` ``writes``, in order. A
    ``c_only`` case is a deviation from the fork that UB-1.1 makes on purpose, so only the product runs it; ``log``,
    when set, is what its log records must and must not hold."""

    name: str
    argv: Tuple[str, ...]
    stdout: str
    exit_code: int
    project: Project = field(default_factory=Project)
    routes: Tuple[RouteSpec, ...] = ()
    writes: Tuple[NonGetRequest, ...] = ()
    c_only: bool = False
    log: Optional[LogExpectation] = None


def case_name(case: GoldenCase) -> str:
    """The test id of ``case``."""
    return case.name


def issue_entry(
    *,
    number: int,
    title: str,
    state: str = STATE_OPEN,
    body: Optional[str] = None,
    labels: Sequence[str] = (),
    pull_request: bool = False,
    assignees: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """An issue as the issues endpoints return it, cut to the fields the commands read; with ``pull_request``, an entry
    of the issue list that is a pull request; with ``assignees``, the assignees' logins, which the claim commands
    read."""
    entry: Dict[str, Any] = {
        FIELD_NUMBER: number,
        FIELD_TITLE: title,
        FIELD_STATE: state,
        FIELD_BODY: body,
        FIELD_LABELS: [{FIELD_NAME: name} for name in labels],
        FIELD_HTML_URL: f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/issues/{number}",
    }
    if assignees is not None:
        entry[FIELD_ASSIGNEES] = [{FIELD_LOGIN: login} for login in assignees]
    if pull_request:
        entry[FIELD_PULL_REQUEST] = {FIELD_URL: f"{API_ORIGIN}/repos/{OWNER}/{REPOSITORY}/pulls/{number}"}
    return entry


def comment_entry(*, comment_id: int, issue_number: int, body: str) -> Dict[str, Any]:
    """An issue comment as the comments endpoints return it, cut to a few fields."""
    return {
        FIELD_ID: comment_id,
        FIELD_BODY: body,
        FIELD_USER: {FIELD_LOGIN: USER_LOGIN},
        FIELD_HTML_URL: f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/issues/{issue_number}#issuecomment-{comment_id}",
    }


def printed_json(*, value: Any) -> str:
    """What ``print(json.dumps(value, indent=2))`` writes: how the fork echoes a response."""
    return json.dumps(value, indent=2) + "\n"


def listed_issues(*, entries: Sequence[Mapping[str, Any]], limit: int) -> str:
    """The fork's ``list-issues`` lines for ``entries``: pull requests left out, at most ``limit`` lines."""
    issues = [entry for entry in entries if FIELD_PULL_REQUEST not in entry][:limit]
    return "".join(f"#{entry[FIELD_NUMBER]:<6} {entry[FIELD_STATE]:<8} {entry[FIELD_TITLE]}\n" for entry in issues)


NOT_FOUND = Reply(
    status=404, body={FIELD_MESSAGE: "Not Found", FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL, FIELD_STATUS: "404"}
)
VALIDATION_FAILED = Reply(
    status=422,
    body={
        FIELD_MESSAGE: "Validation Failed",
        FIELD_ERRORS: [{FIELD_RESOURCE: "Issue", FIELD_CODE: "invalid", FIELD_FIELD: FIELD_TITLE}],
        FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL,
        FIELD_STATUS: "422",
    },
)
CREATED = 201

PROJECT = Project()
NO_CREDENTIAL = Project(credential=None)
PLACEHOLDER_CREDENTIAL = Project(credential=f"{PLACEHOLDER_TOKEN}\n")
TWO_TOKEN_CREDENTIAL = Project(credential=TWO_TOKENS)
EMPTY_CREDENTIAL = Project(credential="")
NOT_UTF_8_CREDENTIAL = Project(credential=CP1252_QUOTED_TOKEN)
NO_GIT_CONFIG = Project(config=None)
NO_ORIGIN = Project(config=git_config(origin=None))
FOREIGN_ORIGIN = Project(config=git_config(origin=ORIGIN_FOREIGN))
UNPARSEABLE_ORIGIN = Project(config=git_config(origin=ORIGIN_UNPARSEABLE))
USERINFO_REFUSAL = LogExpectation(
    refusal=(GIT_CONFIG_NAMED, re.escape(ORIGIN_UNPARSEABLE_WITHOUT_SCHEME)),
    withheld=(USERINFO_TOKEN, USERINFO_PASSWORD),
)


def _refusal_cases(
    *, command: str, argv: Tuple[str, ...], usage: Tuple[str, ...], credential: Project, repository: Project
) -> Tuple[GoldenCase, ...]:
    """Exit 2, nothing on standard output and no request: the usage error ``usage``, then ``argv`` refused for its
    credential and for its repository."""
    return (
        GoldenCase(name=f"{command}/exit-2/usage-error", argv=usage, stdout="", exit_code=EXIT_REFUSED),
        GoldenCase(
            name=f"{command}/exit-2/credential-refused",
            argv=argv,
            stdout="",
            exit_code=EXIT_REFUSED,
            project=credential,
        ),
        GoldenCase(
            name=f"{command}/exit-2/repository-refused",
            argv=argv,
            stdout="",
            exit_code=EXIT_REFUSED,
            project=repository,
        ),
    )


LISTED_ENTRIES = (
    issue_entry(number=7, title="Fix the parser"),
    issue_entry(number=8, title="Bump the toolchain", pull_request=True),
    issue_entry(number=12, title="Render the □ glyph", labels=("ui",)),
    issue_entry(number=31, title="Document the wrapper"),
)
CLAIMED_ENTRIES = (
    issue_entry(number=41, title="Claimed work", labels=(LABEL_IN_PROGRESS,)),
    issue_entry(number=42, title="Claimed pull request", labels=(LABEL_IN_PROGRESS,), pull_request=True),
    issue_entry(number=1043, title="Another claim", labels=(LABEL_IN_PROGRESS,)),
)
BACKLOG_SIZE = 160  # more than one page of the fork's 100, so the list crosses a page boundary
BACKLOG_PULL_REQUEST_EVERY = 10
BACKLOG_CLOSED_EVERY = 3
BACKLOG_LIMIT = 100  # reached on the second page, part-way through it
BACKLOG_ENTRIES = tuple(
    issue_entry(
        number=number,
        title=f"Backlog item {number}",
        state=STATE_CLOSED if number % BACKLOG_CLOSED_EVERY == 0 else STATE_OPEN,
        pull_request=number % BACKLOG_PULL_REQUEST_EVERY == 0,
    )
    for number in range(1, BACKLOG_SIZE + 1)
)


def _list_issues_cases() -> Tuple[GoldenCase, ...]:
    """The ``--limit`` of 0 and below print nothing although the host holds issues: the fork reads no page."""
    command = "list-issues"
    open_issues = ListRouteSpec(url=ISSUES_PATH, items=LISTED_ENTRIES, query={QUERY_STATE: STATE_OPEN})
    return (
        GoldenCase(
            name=f"{command}/exit-0/open-issues-without-pull-requests",
            argv=(command,),
            stdout=(
                "#7      open     Fix the parser\n#12     open     Render the □ glyph\n"
                "#31     open     Document the wrapper\n"
            ),
            exit_code=EXIT_OK,
            routes=(open_issues,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/limit-reached-on-the-second-page",
            argv=(command, "--state", STATE_ALL, "--limit", str(BACKLOG_LIMIT)),
            stdout=listed_issues(entries=BACKLOG_ENTRIES, limit=BACKLOG_LIMIT),
            exit_code=EXIT_OK,
            routes=(ListRouteSpec(url=ISSUES_PATH, items=BACKLOG_ENTRIES, query={QUERY_STATE: STATE_ALL}),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/limit-of-zero-prints-nothing",
            argv=(command, "--limit", "0"),
            stdout="",
            exit_code=EXIT_OK,
            routes=(open_issues,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/negative-limit-prints-nothing",
            argv=(command, "--limit", "-1"),
            stdout="",
            exit_code=EXIT_OK,
            routes=(open_issues,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/label-abbreviation-and-any-assignee",
            argv=(command, "--state", STATE_OPEN, "--assignee", ANY_ASSIGNEE, "--label", LABEL_IN_PROGRESS),
            stdout="#41     open     Claimed work\n#1043   open     Another claim\n",
            exit_code=EXIT_OK,
            routes=(
                ListRouteSpec(
                    url=ISSUES_PATH,
                    items=CLAIMED_ENTRIES,
                    query={QUERY_STATE: STATE_OPEN, QUERY_LABELS: LABEL_IN_PROGRESS, QUERY_ASSIGNEE: ANY_ASSIGNEE},
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command,),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(ListFailureRouteSpec(url=ISSUES_PATH, failure=NOT_FOUND, query={QUERY_STATE: STATE_OPEN}),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command,),
            usage=(command, "--state", "bogus"),
            credential=NO_CREDENTIAL,
            repository=NO_GIT_CONFIG,
        ),
        GoldenCase(
            name=f"{command}/exit-2/token-stdin-not-carried",
            argv=(command, "--token-stdin"),
            stdout="",
            exit_code=EXIT_REFUSED,
            c_only=True,
        ),
    )


ISSUE_5 = issue_entry(number=5, title="Wrapper rewrite", body="- [ ] transport\n- [x] design", labels=("enhancement",))


def _get_issue_cases() -> Tuple[GoldenCase, ...]:
    command = "get-issue"
    found = StaticRouteSpec(method=METHOD_GET, url=f"{ISSUES_PATH}/5", replies=(Reply(body=ISSUE_5),))
    return (
        GoldenCase(
            name=f"{command}/exit-0/https-origin",
            argv=(command, "5"),
            stdout=printed_json(value=ISSUE_5),
            exit_code=EXIT_OK,
            routes=(found,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/ssh-origin",
            argv=(command, "5"),
            stdout=printed_json(value=ISSUE_5),
            exit_code=EXIT_OK,
            project=Project(config=git_config(origin=ORIGIN_SSH)),
            routes=(found,),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "6"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=f"{ISSUES_PATH}/6", replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5"),
            usage=(command, "five"),
            credential=PLACEHOLDER_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
        GoldenCase(
            name=f"{command}/exit-2/credential-not-utf-8",
            argv=(command, "5"),
            stdout="",
            exit_code=EXIT_REFUSED,
            project=NOT_UTF_8_CREDENTIAL,
            routes=(found,),  # a wrapper that took the token would print the issue and exit 0
        ),
        GoldenCase(
            name=f"{command}/exit-2/origin-userinfo-token-not-logged",
            argv=(command, "1"),
            stdout="",
            exit_code=EXIT_REFUSED,
            project=Project(config=git_config(origin=ORIGIN_USERINFO_TOKEN)),
            c_only=True,
            log=USERINFO_REFUSAL,
        ),
        GoldenCase(
            name=f"{command}/exit-2/origin-userinfo-password-not-logged",
            argv=(command, "1"),
            stdout="",
            exit_code=EXIT_REFUSED,
            project=Project(config=git_config(origin=ORIGIN_USERINFO_PASSWORD)),
            c_only=True,
            log=USERINFO_REFUSAL,
        ),
    )


COMMENT_ID_BASE = 9000
COMMENTS_ON_5 = tuple(
    comment_entry(comment_id=COMMENT_ID_BASE + number, issue_number=5, body=f"Progress note {number}")
    for number in range(1, 102)  # one past the fork's full page of 100
)


def _get_issue_comments_cases() -> Tuple[GoldenCase, ...]:
    command = "get-issue-comments"
    return (
        GoldenCase(
            name=f"{command}/exit-0/every-page",
            argv=(command, "5"),
            stdout=printed_json(value=list(COMMENTS_ON_5)),
            exit_code=EXIT_OK,
            routes=(ListRouteSpec(url=f"{ISSUES_PATH}/5/comments", items=COMMENTS_ON_5),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/no-comments",
            argv=(command, "6"),
            stdout="[]\n",
            exit_code=EXIT_OK,
            routes=(ListRouteSpec(url=f"{ISSUES_PATH}/6/comments", items=()),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "7"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(ListFailureRouteSpec(url=f"{ISSUES_PATH}/7/comments", failure=NOT_FOUND),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5"),
            usage=(command,),
            credential=TWO_TOKEN_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


COMMENT_TEXT = "Implemented: `wait-run` exits 11 on a timeout."
NOTES_FILE = "notes.md"
NOTES_TEXT = "## Evidence\n\n```\n$ python scripts/run_tests.py\n47 passed\n```\n\nSee `wait-run` – exit 11.\n"
COMMENT_POSTED = comment_entry(comment_id=9201, issue_number=5, body=COMMENT_TEXT)
NOTES_POSTED = comment_entry(comment_id=9202, issue_number=5, body=NOTES_TEXT)
WITH_NOTES = Project(files=((NOTES_FILE, NOTES_TEXT),))
#: A body file saved with Windows line ends (issue #78 AC-4). ``Project.build`` writes the text's UTF-8 bytes with
#: ``write_bytes``, so the file holds ``b"line one\r\nline two\r\n"`` exactly; the body sent keeps every ``\r\n``.
CRLF_NOTES_FILE = "notes-crlf.md"
CRLF_NOTES_TEXT = "line one\r\nline two\r\n"
CRLF_NOTES_POSTED = comment_entry(comment_id=9203, issue_number=5, body=CRLF_NOTES_TEXT)
WITH_CRLF_NOTES = Project(files=((CRLF_NOTES_FILE, CRLF_NOTES_TEXT),))
#: The comment marker (issue #97 D1), written out here and never read from the product: ``comment-issue`` sends the
#: literal marked text of each body, the body, two line feeds and the marker (issue #97 AC-2.1). The fork sent the body
#: as given, so each case that sends one is ``c_only``.
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"
COMMENT_TEXT_MARKED = COMMENT_TEXT + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
NOTES_TEXT_MARKED = NOTES_TEXT + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
CRLF_NOTES_TEXT_MARKED = CRLF_NOTES_TEXT + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER


def _comment_issue_cases() -> Tuple[GoldenCase, ...]:
    command = "comment-issue"
    comments_of_5 = f"{ISSUES_PATH}/5/comments"
    comments_of_6 = f"{ISSUES_PATH}/6/comments"
    return (
        GoldenCase(
            name=f"{command}/exit-0/body",
            argv=(command, "5", "--body", COMMENT_TEXT),
            stdout=printed_json(value=COMMENT_POSTED),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=comments_of_5, replies=(Reply(status=CREATED, body=COMMENT_POSTED),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=comments_of_5, body={FIELD_BODY: COMMENT_TEXT_MARKED}),),
            c_only=True,  # the fork sends the body unmarked (issue #97 AC-2.1)
        ),
        GoldenCase(
            name=f"{command}/exit-0/body-file",
            argv=(command, "5", "--body-file", NOTES_FILE),
            stdout=printed_json(value=NOTES_POSTED),
            exit_code=EXIT_OK,
            project=WITH_NOTES,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=comments_of_5, replies=(Reply(status=CREATED, body=NOTES_POSTED),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=comments_of_5, body={FIELD_BODY: NOTES_TEXT_MARKED}),),
            c_only=True,  # the fork sends the body unmarked (issue #97 AC-2.1)
        ),
        GoldenCase(
            name=f"{command}/exit-0/body-file-crlf",
            argv=(command, "5", "--body-file", CRLF_NOTES_FILE),
            stdout=printed_json(value=CRLF_NOTES_POSTED),
            exit_code=EXIT_OK,
            project=WITH_CRLF_NOTES,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=comments_of_5, replies=(Reply(status=CREATED, body=CRLF_NOTES_POSTED),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=comments_of_5, body={FIELD_BODY: CRLF_NOTES_TEXT_MARKED}),),
            # the fork reads the file in text mode, which turns every "\r\n" into "\n", and sends the body unmarked
            # (issue #97 AC-2.1)
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "6", "--body", COMMENT_TEXT),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=comments_of_6, replies=(NOT_FOUND,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=comments_of_6, body={FIELD_BODY: COMMENT_TEXT_MARKED}),),
            c_only=True,  # the fork sends the body unmarked (issue #97 AC-2.1)
        ),
        GoldenCase(
            name=f"{command}/exit-1/no-body",
            argv=(command, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
        ),
        GoldenCase(
            name=f"{command}/exit-1/body-and-body-file",
            argv=(command, "5", "--body", COMMENT_TEXT, "--body-file", NOTES_FILE),
            stdout="",
            exit_code=EXIT_API_ERROR,
            project=WITH_NOTES,
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5", "--body", COMMENT_TEXT),
            usage=(command,),
            credential=EMPTY_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


BODY_FILE = "body.md"
BODY_TEXT = "## Problem\n\n`update-issue --labels` replaces the whole set.\n"
CREATED_WITH_LABELS = issue_entry(number=44, title="Wrapper drops labels", body="Seen on #12.", labels=("bug", "ui"))
CREATED_FROM_FILE = issue_entry(number=45, title="Labels are replaced", body=BODY_TEXT)
CREATED_TITLE_ONLY = issue_entry(number=46, title="Title only")


def _create_issue_cases() -> Tuple[GoldenCase, ...]:
    command = "create-issue"
    refused = (command, "--title", "Refused")
    return (
        GoldenCase(
            name=f"{command}/exit-0/title-body-labels",
            argv=(command, "--title", "Wrapper drops labels", "--body", "Seen on #12.", "--labels", "bug, ui,"),
            stdout=printed_json(value=CREATED_WITH_LABELS),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=ISSUES_PATH, replies=(Reply(status=CREATED, body=CREATED_WITH_LABELS),)
                ),
            ),
            writes=(
                NonGetRequest(
                    method=METHOD_POST,
                    path=ISSUES_PATH,
                    body={FIELD_TITLE: "Wrapper drops labels", FIELD_BODY: "Seen on #12.", FIELD_LABELS: ["bug", "ui"]},
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/body-file",
            argv=(command, "--title", "Labels are replaced", "--body-file", BODY_FILE),
            stdout=printed_json(value=CREATED_FROM_FILE),
            exit_code=EXIT_OK,
            project=Project(files=((BODY_FILE, BODY_TEXT),)),
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=ISSUES_PATH, replies=(Reply(status=CREATED, body=CREATED_FROM_FILE),)
                ),
            ),
            writes=(
                NonGetRequest(
                    method=METHOD_POST,
                    path=ISSUES_PATH,
                    body={FIELD_TITLE: "Labels are replaced", FIELD_BODY: BODY_TEXT},
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/empty-body-left-out",
            argv=(command, "--title", "Title only", "--body", ""),
            stdout=printed_json(value=CREATED_TITLE_ONLY),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST, url=ISSUES_PATH, replies=(Reply(status=CREATED, body=CREATED_TITLE_ONLY),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=ISSUES_PATH, body={FIELD_TITLE: "Title only"}),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/validation-failed",
            argv=(command, "--title", "Rejected"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=ISSUES_PATH, replies=(VALIDATION_FAILED,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=ISSUES_PATH, body={FIELD_TITLE: "Rejected"}),),
        ),
        *_refusal_cases(
            command=command,
            argv=refused,
            usage=(command, "--body", "A body without a title"),
            credential=NO_CREDENTIAL,
            repository=NO_GIT_CONFIG,
        ),
        GoldenCase(
            name=f"{command}/exit-2/token-stdin-not-carried",
            argv=(*refused, "--token-stdin"),
            stdout="",
            exit_code=EXIT_REFUSED,
            c_only=True,
        ),
    )


OPEN_5 = issue_entry(number=5, title="Wrapper rewrite")
CLOSED_5 = issue_entry(number=5, title="Wrapper rewrite", state=STATE_CLOSED)
NEW_BODY_FILE = "new-body.md"
NEW_BODY_TEXT = "Rewritten body.\n\n- [x] transport\n"
UPDATED_5 = issue_entry(number=5, title="Wrapper rewrite, part 1", body=NEW_BODY_TEXT, labels=("a", "b"))


def _update_issue_cases() -> Tuple[GoldenCase, ...]:
    command = "update-issue"
    issue_5 = f"{ISSUES_PATH}/5"
    issue_6 = f"{ISSUES_PATH}/6"
    return (
        GoldenCase(
            name=f"{command}/exit-0/close",
            argv=(command, "5", "--state", STATE_CLOSED),
            stdout=printed_json(value=CLOSED_5),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(Reply(body=CLOSED_5),)),),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_5, body={FIELD_STATE: STATE_CLOSED}),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/title-body-file-labels",
            argv=(command, "5", "--title", "Wrapper rewrite, part 1", "--body-file", NEW_BODY_FILE, "--labels", "a, b"),
            stdout=printed_json(value=UPDATED_5),
            exit_code=EXIT_OK,
            project=Project(files=((NEW_BODY_FILE, NEW_BODY_TEXT),)),
            routes=(StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(Reply(body=UPDATED_5),)),),
            writes=(
                NonGetRequest(
                    method=METHOD_PATCH,
                    path=issue_5,
                    body={FIELD_TITLE: "Wrapper rewrite, part 1", FIELD_BODY: NEW_BODY_TEXT, FIELD_LABELS: ["a", "b"]},
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/nothing-to-update",
            argv=(command, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "6", "--state", STATE_CLOSED),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_PATCH, url=issue_6, replies=(NOT_FOUND,)),),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_6, body={FIELD_STATE: STATE_CLOSED}),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5", "--state", STATE_CLOSED),
            usage=(command, "5", "--state", "reopened"),
            credential=PLACEHOLDER_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
    )


def _reopen_issue_cases() -> Tuple[GoldenCase, ...]:
    command = "reopen-issue"
    issue_5 = f"{ISSUES_PATH}/5"
    reopen = NonGetRequest(method=METHOD_PATCH, path=issue_5, body={FIELD_STATE: STATE_OPEN})
    return (
        GoldenCase(
            name=f"{command}/exit-0/already-open-not-written",
            argv=(command, "5"),
            stdout='{"issue": 5, "state": "open", "changed": false}\n',
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(Reply(body=OPEN_5),)),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/reopened-and-verified",
            argv=(command, "5"),
            stdout='{"issue": 5, "state": "open", "changed": true}\n',
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(Reply(body=CLOSED_5), Reply(body=OPEN_5))),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(Reply(body=OPEN_5),)),
            ),
            writes=(reopen,),
        ),
        GoldenCase(
            name=f"{command}/exit-1/still-closed-on-re-read",
            argv=(command, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(Reply(body=CLOSED_5),)),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(Reply(body=CLOSED_5),)),
            ),
            writes=(reopen,),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "6"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=f"{ISSUES_PATH}/6", replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5"),
            usage=(command, "x"),
            credential=TWO_TOKEN_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


CHECKLIST_BEFORE = "Intro\n- [ ] wire the parser\n- [x] write tests\n* [ ] docs\n"
CHECKLIST_TICKED = "Intro\n- [x] wire the parser\n- [x] write tests\n* [ ] docs\n"
CHECKLIST_CRLF_BEFORE = "- [x] write tests\r\n- [ ] docs\r\n"
CHECKLIST_CRLF_UNTICKED = "- [ ] write tests\r\n- [ ] docs\r\n"


def _checklist_body(*, number: int, body: Optional[str]) -> Reply:
    """The issue ``number`` with ``body``, as the issue read answers it."""
    return Reply(body=issue_entry(number=number, title="Wrapper rewrite", body=body))


def _checklist_cases() -> Tuple[GoldenCase, ...]:
    command = "checklist"
    issue_5 = f"{ISSUES_PATH}/5"
    issue_9 = f"{ISSUES_PATH}/9"
    tick = NonGetRequest(method=METHOD_PATCH, path=issue_5, body={FIELD_BODY: CHECKLIST_TICKED})
    before = _checklist_body(number=5, body=CHECKLIST_BEFORE)
    ticked = _checklist_body(number=5, body=CHECKLIST_TICKED)
    return (
        GoldenCase(
            name=f"{command}/exit-0/count",
            argv=(command, "5"),
            stdout='{"issue": 5, "ticked": 1, "total": 3, "unticked": ["wire the parser", "docs"]}\n',
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(before,)),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/count-of-no-body",
            argv=(command, "6"),
            stdout='{"issue": 6, "ticked": 0, "total": 0, "unticked": []}\n',
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_GET, url=f"{ISSUES_PATH}/6", replies=(_checklist_body(number=6, body=None),)
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/tick-verified",
            argv=(command, "5", "--tick", "wire"),
            stdout='{"issue": 5, "item": "wire", "ticked": 2, "total": 3, "unticked": ["docs"]}\n',
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(before, ticked)),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(ticked,)),
            ),
            writes=(tick,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/untick-keeps-crlf",
            argv=(command, "9", "--untick", "tests"),
            stdout='{"issue": 9, "item": "tests", "ticked": 0, "total": 2, "unticked": ["write tests", "docs"]}\n',
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_GET,
                    url=issue_9,
                    replies=(
                        _checklist_body(number=9, body=CHECKLIST_CRLF_BEFORE),
                        _checklist_body(number=9, body=CHECKLIST_CRLF_UNTICKED),
                    ),
                ),
                StaticRouteSpec(
                    method=METHOD_PATCH, url=issue_9, replies=(_checklist_body(number=9, body=CHECKLIST_CRLF_UNTICKED),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_9, body={FIELD_BODY: CHECKLIST_CRLF_UNTICKED}),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/tick-matches-no-unticked-item",
            argv=(command, "5", "--tick", "tests"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(before,)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/write-not-on-re-read",
            argv=(command, "5", "--tick", "wire"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(before,)),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(before,)),
            ),
            writes=(tick,),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "5"),
            usage=(command, "5", "--tick", "wire", "--untick", "docs"),
            credential=EMPTY_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


def error_reply(*, status: int, message: str) -> Reply:
    """GitHub's ``basic-error`` answer with ``status``: ``message``, the documentation URL and the status as text."""
    return Reply(
        status=status,
        body={FIELD_MESSAGE: message, FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL, FIELD_STATUS: str(status)},
    )


def printed_line(*, value: Any) -> str:
    """What ``print(json.dumps(value))`` writes: how the fork prints a one-line verdict."""
    return json.dumps(value) + "\n"


# ---------------------------------------------------------------------------------------------------------------------
# The claim subcommands, each in its flat and its nested ``issue …`` spelling, which share one handler in the fork
# ---------------------------------------------------------------------------------------------------------------------

EXIT_OPEN_AND_UNCLAIMED = 3  # ``claim-check``: the issue is open and nobody has claimed it

METHOD_DELETE = "DELETE"
KEY_CLAIMED = "claimed"
KEY_EXIT_CODE = "exit_code"
KEY_VERIFIED = "verified"
KEY_UNASSIGNED = "unassigned"

ISSUE_GROUP = "issue"  # the nested spelling's first word: ``issue start 5`` is ``start-issue 5``
OTHER_LOGIN = "hubot"
LABEL_ENHANCEMENT = "enhancement"
CLAIM_NUMBER = 5
CLAIM_TITLE = "Wrapper rewrite"
ISSUE_5_PATH = f"{ISSUES_PATH}/5"
ISSUE_6_PATH = f"{ISSUES_PATH}/6"
USER_READ = StaticRouteSpec(
    method=METHOD_GET, url="/user", replies=(Reply(body={FIELD_LOGIN: USER_LOGIN, FIELD_ID: 583231}),)
)
LABEL_MISSING = error_reply(status=404, message="Label does not exist")

# The claim label (issue #101 design D1, D2): the repository label ``sff-claim-5`` a claim of issue 5 creates and never
# applies to it, its description naming the claimer, and the claim record comment the claim posts. Every value is the
# test's own literal, never the product's format, so a product text that drifts fails every case that carries it.
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
OPTION_FORCE = "--force"
OPTION_STRICT = "--strict"
CLAIM_HOST = "worker-a.example"
CLAIM_RUN = "a1b2c3d4"
OTHER_HOST = "worker-b"
#: The claimer of every case that reaches it (design D8): ``--host`` and ``--run-id`` given, so no case depends on the
#: test machine's host name.
CLAIMER_OPTIONS = (OPTION_HOST, CLAIM_HOST, OPTION_RUN_ID, CLAIM_RUN)
LABELS_PATH = f"/repos/{OWNER}/{REPOSITORY}/labels"
CLAIM_LABEL_NAME = "sff-claim-5"
CLAIM_LABEL_PATH = f"{LABELS_PATH}/{CLAIM_LABEL_NAME}"
CLAIM_LABEL_6_PATH = f"{LABELS_PATH}/sff-claim-6"
CLAIM_LABEL_ID = 7301
#: The claim label's colour in the form ``issues/create-label`` takes it: hexadecimal, without a leading ``#``.
CLAIM_LABEL_COLOR = "ededed"
FIELD_COLOR = "color"
#: The description of the claim label this claimer creates; of one another claimer created; of one another run of this
#: host created; and two that name no claimer: free text, and a host without a run.
CLAIM_DESCRIPTION = "host=worker-a.example run=a1b2c3d4"
OTHER_CLAIMER_DESCRIPTION = "host=worker-b run=e5f6a7b8"
ANOTHER_RUN_DESCRIPTION = "host=worker-a.example run=e5f6a7b8"
NO_CLAIMER_DESCRIPTION = "Claimed by hand for the release"
HOST_WITHOUT_A_RUN_DESCRIPTION = "host=worker-b"
#: The run of the other claimer and of the other run of this host the descriptions above name.
OTHER_RUN = "e5f6a7b8"
#: A start refused over another claimer's label names that holder, its host and its run (AC-2.1); over another run of
#: this host, that run.
HOLDER_NAMED = LogExpectation(refusal=(rf"\b{re.escape(OTHER_HOST)}\b", rf"\b{OTHER_RUN}\b"), withheld=())
ANOTHER_RUN_NAMED = LogExpectation(refusal=(rf"\b{OTHER_RUN}\b",), withheld=())
#: A start whose create answers that the name is taken while the re-read cannot show the label yet (another claimer's
#: create landed a moment before) is a claim refusal naming the claim label, not the create's own error.
LABEL_TAKEN_NAMED = LogExpectation(
    refusal=(rf"\b{re.escape(CLAIM_LABEL_NAME)}\b", r"\balready exists\b", r"\bstart-issue 5\b"), withheld=()
)
#: The claim record comment this claimer posts, as ``issues/create-comment`` sends it: marked once (issue #97).
CLAIM_RECORD_TEXT = "Claimed for host worker-a.example, run a1b2c3d4; claim label sff-claim-5."
CLAIM_RECORD_MARKED = CLAIM_RECORD_TEXT + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
CLAIM_RECORD_ID = 9301
COMMENTS_OF_5_PATH = f"{ISSUE_5_PATH}/comments"
CLAIM_RECORD_POSTED = NonGetRequest(method=METHOD_POST, path=COMMENTS_OF_5_PATH, body={FIELD_BODY: CLAIM_RECORD_MARKED})
CLAIM_RECORD_ROUTE = StaticRouteSpec(
    method=METHOD_POST,
    url=COMMENTS_OF_5_PATH,
    replies=(
        Reply(
            status=CREATED,
            body=comment_entry(comment_id=CLAIM_RECORD_ID, issue_number=CLAIM_NUMBER, body=CLAIM_RECORD_MARKED),
        ),
    ),
)
CLAIM_LABEL_RETIRED = NonGetRequest(method=METHOD_DELETE, path=CLAIM_LABEL_PATH)
#: The create's answers but success: the name taken (``422``, ``errors[].code`` ``already_exists``, design D1), an
#: answer lost after the create landed (a gateway's ``502``), and the create itself refused (``403``).
LABEL_ALREADY_EXISTS = Reply(
    status=422,
    body={
        FIELD_MESSAGE: "Validation Failed",
        FIELD_ERRORS: [{FIELD_RESOURCE: "Label", FIELD_CODE: "already_exists", FIELD_FIELD: FIELD_NAME}],
        FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL,
        FIELD_STATUS: "422",
    },
)
CREATE_ANSWER_LOST = error_reply(status=502, message="Bad Gateway")
CREATE_REFUSED = error_reply(status=403, message="Resource not accessible by personal access token")
#: A claim label read failing other than with ``404`` (design D5, UB-1).
LABEL_READ_FAILS = error_reply(status=500, message="Server Error")
#: A claim label read answering a payload that is not a JSON object is refused naming the label (UB-6).
LABEL_PAYLOAD_REFUSED = LogExpectation(
    refusal=(rf"\b{re.escape(CLAIM_LABEL_NAME)}\b", r"\blabel payload\b", r"\bnot a JSON object\b"), withheld=()
)
#: A retire of the claim label refused other than with ``404``: a token that may not delete labels (AC-3.1, UB-6).
RETIRE_REFUSED = error_reply(status=403, message="Resource not accessible by personal access token")


def claim_entry(
    *, state: str = STATE_OPEN, labels: Sequence[str] = (), assignees: Sequence[str] = ()
) -> Dict[str, Any]:
    """Issue 5 as the claim commands read it, with its labels and its assignees' logins."""
    return issue_entry(number=CLAIM_NUMBER, title=CLAIM_TITLE, state=state, labels=labels, assignees=assignees)


def label_list(*, names: Sequence[str]) -> List[Dict[str, Any]]:
    """An issue's labels as the labels endpoints answer them, cut to their names."""
    return [{FIELD_NAME: name} for name in names]


def issue_reads(*, entries: Sequence[Mapping[str, Any]]) -> StaticRouteSpec:
    """``GET`` of issue 5, answered with ``entries`` in turn and the last repeated: the read, then the re-read."""
    return StaticRouteSpec(method=METHOD_GET, url=ISSUE_5_PATH, replies=tuple(Reply(body=entry) for entry in entries))


def claim_label_entry(*, description: Optional[str]) -> Dict[str, Any]:
    """Issue 5's claim label as ``issues/get-label`` and ``issues/create-label`` answer it, cut to a few fields, its
    description ``description`` (``None``: a label created with none)."""
    return {
        FIELD_ID: CLAIM_LABEL_ID,
        FIELD_NAME: CLAIM_LABEL_NAME,
        FIELD_COLOR: CLAIM_LABEL_COLOR,
        FIELD_DESCRIPTION: description,
    }


def label_held(*, description: Optional[str]) -> Reply:
    """The answer to a read of issue 5's claim label while a label of ``description`` exists."""
    return Reply(body=claim_label_entry(description=description))


def claim_label_reads(*, replies: Sequence[Reply], url: str = CLAIM_LABEL_PATH) -> StaticRouteSpec:
    """``GET`` of a claim label (``issues/get-label``; issue 5's unless ``url`` names another), answered with
    ``replies`` in turn and the last repeated: the read that decides, a read after a create error, the re-read that
    verifies."""
    return StaticRouteSpec(method=METHOD_GET, url=url, replies=tuple(replies))


def claim_label_create(*, reply: Reply) -> StaticRouteSpec:
    """``POST`` of a repository label (``issues/create-label``), answered with ``reply``."""
    return StaticRouteSpec(method=METHOD_POST, url=LABELS_PATH, replies=(reply,))


def claim_label_retire(*, reply: Reply) -> StaticRouteSpec:
    """``DELETE`` of issue 5's claim label (``issues/delete-label``), answered with ``reply``."""
    return StaticRouteSpec(method=METHOD_DELETE, url=CLAIM_LABEL_PATH, replies=(reply,))


def claim_label_created() -> NonGetRequest:
    """The create of issue 5's claim label for this claimer, as ``issues/create-label`` sends it."""
    return NonGetRequest(
        method=METHOD_POST,
        path=LABELS_PATH,
        body={FIELD_NAME: CLAIM_LABEL_NAME, FIELD_COLOR: CLAIM_LABEL_COLOR, FIELD_DESCRIPTION: CLAIM_DESCRIPTION},
    )


def claim_check_verdict(
    *, state: str, labels: Sequence[str], assignees: Sequence[str], claimed: bool, exit_code: int
) -> str:
    """The fork's ``claim-check`` verdict on issue 5."""
    return printed_json(
        value={
            FIELD_NUMBER: CLAIM_NUMBER,
            FIELD_STATE: state,
            FIELD_LABELS: list(labels),
            FIELD_ASSIGNEES: list(assignees),
            KEY_CLAIMED: claimed,
            KEY_EXIT_CODE: exit_code,
        }
    )


def start_verdict(*, labels: Sequence[str], assignees: Sequence[str]) -> str:
    """The fork's ``start-issue`` verdict on issue 5: claimed, and verified by the re-read showing ``labels`` and
    ``assignees``."""
    return printed_json(
        value={
            FIELD_NUMBER: CLAIM_NUMBER,
            FIELD_STATE: STATE_OPEN,
            FIELD_LABELS: list(labels),
            FIELD_ASSIGNEES: list(assignees),
            KEY_CLAIMED: True,
            KEY_VERIFIED: True,
        }
    )


def release_verdict(*, labels: Sequence[str], unassigned: Sequence[str], claimed: bool = False) -> str:
    """The fork's ``release-issue`` verdict on issue 5: its labels after the release and the logins it unassigned;
    ``claimed`` true only when a claim label remains after it (design D4)."""
    return printed_json(
        value={
            FIELD_NUMBER: CLAIM_NUMBER,
            FIELD_LABELS: list(labels),
            KEY_CLAIMED: claimed,
            KEY_UNASSIGNED: list(unassigned),
        }
    )


def assign_verdict(*, assignees: Sequence[str], unassigned: Optional[Sequence[str]] = None) -> str:
    """The fork's ``assign`` verdict on issue 5; with ``unassigned``, the ``--unassign`` form."""
    value: Dict[str, Any] = {FIELD_NUMBER: CLAIM_NUMBER, FIELD_ASSIGNEES: list(assignees)}
    if unassigned is not None:
        value[KEY_UNASSIGNED] = list(unassigned)
    return printed_json(value=value)


def _name_of(*, words: Tuple[str, ...]) -> str:
    """The name a spelling's cases carry: ``claim-check``, or ``issue/claim-check`` for the nested one."""
    return "/".join(words)


def _claim_check_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    """``claim-check`` reads the issue and its claim label, a ``404`` meaning none (design D5): ``claimed`` is the claim
    label, the ``in-progress`` label or any assignee, and exit 3 means open with none of the three (AC-4.1, P5). A case
    with no claim label prints the fork's own verdict and stays a parity case; one with a claim label, or whose label
    read fails (exit 1, UB-1) or answers a payload that is not a JSON object (exit 1, UB-6), prints what the fork does
    not, so it is ``c_only``."""
    command = _name_of(words=words)
    no_claim_label = claim_label_reads(replies=(NOT_FOUND,))
    a_claim_label = claim_label_reads(replies=(label_held(description=OTHER_CLAIMER_DESCRIPTION),))
    return (
        GoldenCase(
            name=f"{command}/exit-3/open-and-unclaimed",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_OPEN,
                labels=(LABEL_ENHANCEMENT,),
                assignees=(),
                claimed=False,
                exit_code=EXIT_OPEN_AND_UNCLAIMED,
            ),
            exit_code=EXIT_OPEN_AND_UNCLAIMED,
            routes=(issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT,)),)), no_claim_label),
        ),
        GoldenCase(
            name=f"{command}/exit-0/claimed-by-the-in-progress-label",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_OPEN,
                labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS),
                assignees=(),
                claimed=True,
                exit_code=EXIT_OK,
            ),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS)),)),
                no_claim_label,
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/claimed-by-an-assignee",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_OPEN, labels=(), assignees=(OTHER_LOGIN,), claimed=True, exit_code=EXIT_OK
            ),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(assignees=(OTHER_LOGIN,)),)), no_claim_label),
        ),
        GoldenCase(
            name=f"{command}/exit-0/claimed-by-the-claim-label",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_OPEN, labels=(LABEL_ENHANCEMENT,), assignees=(), claimed=True, exit_code=EXIT_OK
            ),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT,)),)), a_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/closed-and-unclaimed",
            argv=(*words, "5"),
            stdout=claim_check_verdict(state=STATE_CLOSED, labels=(), assignees=(), claimed=False, exit_code=EXIT_OK),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(state=STATE_CLOSED),)), no_claim_label),
        ),
        GoldenCase(
            name=f"{command}/exit-0/closed-and-claimed-by-the-in-progress-label",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_CLOSED, labels=(LABEL_IN_PROGRESS,), assignees=(), claimed=True, exit_code=EXIT_OK
            ),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(claim_entry(state=STATE_CLOSED, labels=(LABEL_IN_PROGRESS,)),)),
                no_claim_label,
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/closed-and-claimed-by-an-assignee",
            argv=(*words, "5"),
            stdout=claim_check_verdict(
                state=STATE_CLOSED, labels=(), assignees=(OTHER_LOGIN,), claimed=True, exit_code=EXIT_OK
            ),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(state=STATE_CLOSED, assignees=(OTHER_LOGIN,)),)), no_claim_label),
        ),
        GoldenCase(
            name=f"{command}/exit-0/closed-and-claimed-by-the-claim-label",
            argv=(*words, "5"),
            stdout=claim_check_verdict(state=STATE_CLOSED, labels=(), assignees=(), claimed=True, exit_code=EXIT_OK),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(state=STATE_CLOSED),)), a_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(*words, "6"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=ISSUE_6_PATH, replies=(NOT_FOUND,)),
                claim_label_reads(replies=(NOT_FOUND,), url=CLAIM_LABEL_6_PATH),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/claim-label-read-fails",
            argv=(*words, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT,)),)),
                claim_label_reads(replies=(LABEL_READ_FAILS,)),
            ),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/claim-label-payload-not-an-object",
            argv=(*words, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT,)),)),
                # A JSON array holding a label, not a label object: a wrapper that reads it as no claim label prints
                # the issue open and unclaimed and exits 3, which the exit code and the standard output each refuse.
                claim_label_reads(replies=(Reply(body=[claim_label_entry(description=OTHER_CLAIMER_DESCRIPTION)]),)),
            ),
            c_only=True,
            log=LABEL_PAYLOAD_REFUSED,
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5"),
            usage=(*words, "five"),
            credential=credential,
            repository=repository,
        ),
    )


def _start_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    """A start reads the issue, the login and the claim label, then writes (design D3). Every case past the open check
    gives ``--host`` and ``--run-id``, which the fork does not take, so it is ``c_only`` (design D8). A claim label
    naming this claimer is re-claimed with no create and no comment (AC-1.4), ``--strict`` refusing it; one naming
    another claimer, or none, is refused with or without ``--force``, writing nothing whatever the issue carries: no
    claim, this login's or another login's (AC-2.1). With no claim label, a legacy claim (the
    ``in-progress`` label or any assignee) is refused unless ``--force`` (AC-2.2); otherwise the label is created, the
    marked claim record comment posted, and the issue's two additive writes sent (AC-1.2, AC-1.3). A create error
    re-reads the label: this claimer's is a lost answer (acquired), another's a lost race, none the create's own error.
    A refusal writes nothing, a refused create aside (P2); an unverified claim exits 1 (UB-3)."""
    command = _name_of(words=words)
    claim = (*words, "5", *CLAIMER_OPTIONS)
    forced = (*words, "5", OPTION_FORCE, *CLAIMER_OPTIONS)
    strict = (*words, "5", OPTION_STRICT, *CLAIMER_OPTIONS)
    labels_path = f"{ISSUE_5_PATH}/labels"
    assignees_path = f"{ISSUE_5_PATH}/assignees"
    unclaimed = claim_entry(labels=(LABEL_ENHANCEMENT,))
    claimed = claim_entry(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(USER_LOGIN,))
    yours = claim_entry(labels=(LABEL_IN_PROGRESS,), assignees=(USER_LOGIN,))
    theirs = claim_entry(labels=(LABEL_IN_PROGRESS,), assignees=(OTHER_LOGIN,))
    taken_over = claim_entry(labels=(LABEL_IN_PROGRESS,), assignees=(OTHER_LOGIN, USER_LOGIN))
    ours = label_held(description=CLAIM_DESCRIPTION)
    held_by_another = claim_label_reads(replies=(label_held(description=OTHER_CLAIMER_DESCRIPTION),))
    held_by_no_claimer = claim_label_reads(replies=(label_held(description=NO_CLAIMER_DESCRIPTION),))
    held_by_you = claim_label_reads(replies=(ours,))
    no_claim_label = claim_label_reads(replies=(NOT_FOUND,))
    acquired = claim_label_reads(replies=(NOT_FOUND, ours))  # absent when read, this claimer's once created
    created = claim_label_create(reply=Reply(status=CREATED, body=claim_label_entry(description=CLAIM_DESCRIPTION)))
    add_label = StaticRouteSpec(
        method=METHOD_POST,
        url=labels_path,
        replies=(Reply(body=label_list(names=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS))),),
    )
    add_assignee = StaticRouteSpec(
        method=METHOD_POST, url=assignees_path, replies=(Reply(status=CREATED, body=claimed),)
    )
    label_created = claim_label_created()
    label_added = NonGetRequest(method=METHOD_POST, path=labels_path, body={FIELD_LABELS: [LABEL_IN_PROGRESS]})
    you_assigned = NonGetRequest(method=METHOD_POST, path=assignees_path, body={FIELD_ASSIGNEES: [USER_LOGIN]})
    acquiring = (label_created, CLAIM_RECORD_POSTED, label_added, you_assigned)
    return (
        GoldenCase(
            name=f"{command}/exit-0/open-and-unclaimed",
            argv=claim,
            stdout=start_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(unclaimed, claimed)),
                USER_READ,
                acquired,
                created,
                CLAIM_RECORD_ROUTE,
                add_label,
                add_assignee,
            ),
            writes=acquiring,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/your-claim-re-claimed-writes-nothing",
            argv=claim,
            stdout=start_verdict(labels=(LABEL_IN_PROGRESS,), assignees=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(yours,)), USER_READ, held_by_you),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/your-claim-completed-posts-nothing",
            argv=claim,
            stdout=start_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(unclaimed, claimed)), USER_READ, held_by_you, add_label, add_assignee),
            writes=(label_added, you_assigned),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/lost-answer-acquired",
            argv=claim,
            stdout=start_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(unclaimed, claimed)),
                USER_READ,
                acquired,
                claim_label_create(reply=CREATE_ANSWER_LOST),
                CLAIM_RECORD_ROUTE,
                add_label,
                add_assignee,
            ),
            writes=acquiring,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/force-takes-over",
            argv=forced,
            stdout=start_verdict(labels=(LABEL_IN_PROGRESS,), assignees=(OTHER_LOGIN, USER_LOGIN)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(theirs, taken_over)),
                USER_READ,
                acquired,
                created,
                CLAIM_RECORD_ROUTE,
                StaticRouteSpec(
                    method=METHOD_POST, url=assignees_path, replies=(Reply(status=CREATED, body=taken_over),)
                ),
            ),
            writes=(label_created, CLAIM_RECORD_POSTED, you_assigned),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/legacy-claim-refused",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(yours,)), USER_READ, no_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/your-assignment-without-the-in-progress-label-refused",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(claim_entry(assignees=(USER_LOGIN,)),)), USER_READ, no_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/assigned-to-another",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(claim_entry(assignees=(OTHER_LOGIN,)),)), USER_READ, no_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/label-without-an-assignee",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(claim_entry(labels=(LABEL_IN_PROGRESS,)),)), USER_READ, no_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/strict-refuses-your-own-claim",
            argv=strict,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(yours,)), USER_READ, held_by_you),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/another-claimers-label-refused",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(yours,)), USER_READ, held_by_another),
            c_only=True,
            log=HOLDER_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/another-run-of-this-host-refused",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(yours,)),
                USER_READ,
                claim_label_reads(replies=(label_held(description=ANOTHER_RUN_DESCRIPTION),)),
            ),
            c_only=True,
            log=ANOTHER_RUN_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/force-leaves-another-claimers-label",
            argv=forced,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(yours,)), USER_READ, held_by_another),
            c_only=True,
            log=HOLDER_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/force-leaves-another-claimers-label-on-an-unclaimed-issue",
            argv=forced,
            stdout="",
            exit_code=EXIT_API_ERROR,
            # The issue's two additive writes routed, so that a start passing over the label under ``--force`` sends
            # them and ``writes`` refuses it, whatever its re-read then decides.
            routes=(issue_reads(entries=(unclaimed,)), USER_READ, held_by_another, add_label, add_assignee),
            c_only=True,
            log=HOLDER_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/force-leaves-another-claimers-label-on-another-logins-issue",
            argv=forced,
            stdout="",
            exit_code=EXIT_API_ERROR,
            # ``--force`` passes the other login's assignment (UB-3) but never the label (AC-2.1): the assignment
            # routed, so that a start taking the issue over sends it and ``writes`` refuses it.
            routes=(issue_reads(entries=(theirs,)), USER_READ, held_by_another, add_assignee),
            c_only=True,
            log=HOLDER_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/label-naming-no-claimer-refused",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(unclaimed,)), USER_READ, held_by_no_claimer),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/force-leaves-a-label-naming-no-claimer",
            argv=forced,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(unclaimed,)), USER_READ, held_by_no_claimer),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/lost-race-writes-only-the-create",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed,)),
                USER_READ,
                claim_label_reads(replies=(NOT_FOUND, label_held(description=OTHER_CLAIMER_DESCRIPTION))),
                claim_label_create(reply=LABEL_ALREADY_EXISTS),
            ),
            writes=(label_created,),
            c_only=True,
            log=HOLDER_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/name-taken-label-not-yet-readable-is-a-refusal",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed,)),
                USER_READ,
                no_claim_label,
                claim_label_create(reply=LABEL_ALREADY_EXISTS),
            ),
            writes=(label_created,),
            c_only=True,
            log=LABEL_TAKEN_NAMED,
        ),
        GoldenCase(
            name=f"{command}/exit-1/create-error-label-absent",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed,)),
                USER_READ,
                no_claim_label,
                claim_label_create(reply=CREATE_REFUSED),
            ),
            writes=(label_created,),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-open",
            argv=(*words, "5"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(claim_entry(state=STATE_CLOSED),)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/claim-not-on-re-read",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed,)),
                USER_READ,
                acquired,
                created,
                CLAIM_RECORD_ROUTE,
                add_label,
                add_assignee,
            ),
            writes=acquiring,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/another-claimers-label-on-re-read",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed, claimed)),
                USER_READ,
                claim_label_reads(replies=(NOT_FOUND, label_held(description=OTHER_CLAIMER_DESCRIPTION))),
                created,
                CLAIM_RECORD_ROUTE,
                add_label,
                add_assignee,
            ),
            writes=acquiring,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/claim-label-not-on-re-read",
            argv=claim,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(unclaimed, claimed)),
                USER_READ,
                no_claim_label,
                created,
                CLAIM_RECORD_ROUTE,
                add_label,
                add_assignee,
            ),
            writes=acquiring,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(*words, "6"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=ISSUE_6_PATH, replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5"),
            usage=words,
            credential=credential,
            repository=repository,
        ),
    )


def _release_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    """A release that drops ``in-progress`` sends one ``DELETE`` of that label (``issues/remove-label``) and no
    whole-set ``PATCH`` of the issue, and its verdict lists the labels the ``DELETE`` answers (issue #78 AC-3): every
    such case is ``c_only``, as the fork replaces the label set with a ``PATCH``. No route answers a ``PATCH``, so a
    wrapper that sends one fails the case on an unrouted request. A ``DELETE`` answered with anything but a list of
    labels is refused before the assignment is touched: exit 1, the payload named in the log.

    A release reads the claim label first (design D4). With none, the plain form runs today's issue step, so those
    cases keep today's argv and stay parity cases where they are one. A plain release whose claim label exists gives
    ``--host`` and ``--run-id`` (design D8): one naming this claimer is retired, then the issue step runs, the retire
    written first (P3); one naming another claimer, another run of this host, or none, exits 1 writing nothing
    (AC-3.2, P2); a retire answering ``404`` writes nothing more and exits 0 (AC-3.1), one answering any other error
    writes nothing more and exits 1 (AC-3.1, UB-6). ``--claim-host H`` retires a
    label naming host H whatever its run, then runs the issue step (AC-3.4); with no claim label, one of another host
    or one naming none, it writes nothing and exits 0 (AC-3.5). The issue step drops only the login's own assignment
    (UB-4). The verdict's ``claimed`` is true only when a claim label remains."""
    command = _name_of(words=words)
    release = (*words, "5")
    as_this_claimer = (*release, *CLAIMER_OPTIONS)
    assignees_path = f"{ISSUE_5_PATH}/assignees"
    in_progress_path = f"{ISSUE_5_PATH}/labels/{LABEL_IN_PROGRESS}"
    held = claim_entry(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(USER_LOGIN,))
    unassign_route = StaticRouteSpec(
        method=METHOD_DELETE, url=assignees_path, replies=(Reply(body=claim_entry(labels=(LABEL_ENHANCEMENT,))),)
    )
    drop_in_progress = StaticRouteSpec(
        method=METHOD_DELETE, url=in_progress_path, replies=(Reply(body=label_list(names=(LABEL_ENHANCEMENT,))),)
    )
    you_unassigned = NonGetRequest(method=METHOD_DELETE, path=assignees_path, body={FIELD_ASSIGNEES: [USER_LOGIN]})
    in_progress_dropped = NonGetRequest(method=METHOD_DELETE, path=in_progress_path)
    no_claim_label = claim_label_reads(replies=(NOT_FOUND,))
    held_by_you = claim_label_reads(replies=(label_held(description=CLAIM_DESCRIPTION),))
    held_by_another = claim_label_reads(replies=(label_held(description=OTHER_CLAIMER_DESCRIPTION),))
    retired = claim_label_retire(reply=Reply(status=NO_CONTENT))
    retire_then_clear = (CLAIM_LABEL_RETIRED, in_progress_dropped, you_unassigned)
    return (
        GoldenCase(
            name=f"{command}/exit-0/label-and-your-assignment-dropped",
            argv=release,
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT,), unassigned=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(held,)), USER_READ, no_claim_label, drop_in_progress, unassign_route),
            writes=(in_progress_dropped, you_unassigned),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/not-claimed-writes-nothing",
            argv=release,
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT,), unassigned=()),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(labels=(LABEL_ENHANCEMENT,)),)), no_claim_label),
        ),
        GoldenCase(
            name=f"{command}/exit-0/another-assignee-kept",
            argv=release,
            # The DELETE answers the labels the issue holds now, one of them added since the read: the verdict lists
            # those, not the read's labels less ``in-progress``.
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT,), unassigned=()),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(claim_entry(labels=(LABEL_IN_PROGRESS,), assignees=(OTHER_LOGIN,)),)),
                USER_READ,
                no_claim_label,
                drop_in_progress,
            ),
            writes=(in_progress_dropped,),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/your-assignment-without-the-label",
            argv=release,
            stdout=release_verdict(labels=(), unassigned=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(claim_entry(assignees=(USER_LOGIN,)),)),
                USER_READ,
                no_claim_label,
                unassign_route,
            ),
            writes=(you_unassigned,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/your-claim-retired-then-the-issue-cleared",
            argv=as_this_claimer,
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT,), unassigned=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(
                    entries=(
                        claim_entry(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), assignees=(OTHER_LOGIN, USER_LOGIN)),
                    )
                ),
                USER_READ,
                held_by_you,
                retired,
                drop_in_progress,
                unassign_route,
            ),
            writes=retire_then_clear,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/another-claimers-label-writes-nothing",
            argv=as_this_claimer,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(issue_reads(entries=(held,)), USER_READ, held_by_another),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/another-run-of-this-host-writes-nothing",
            argv=as_this_claimer,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                claim_label_reads(replies=(label_held(description=ANOTHER_RUN_DESCRIPTION),)),
            ),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/label-naming-no-claimer-writes-nothing",
            argv=as_this_claimer,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                # A label created with no description: GitHub answers its description as null.
                claim_label_reads(replies=(label_held(description=None),)),
            ),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/retire-answers-404-writes-nothing-more",
            argv=as_this_claimer,
            # Another release retired the label and clears the issue itself: this one prints the issue as read.
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), unassigned=()),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                held_by_you,
                claim_label_retire(reply=NOT_FOUND),
                # Routed so that a wrapper that goes on to the issue step is refused by ``writes``.
                drop_in_progress,
                unassign_route,
            ),
            writes=(CLAIM_LABEL_RETIRED,),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/retire-refused-leaves-the-issue",
            argv=as_this_claimer,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                held_by_you,
                claim_label_retire(reply=RETIRE_REFUSED),
                # Routed so that a wrapper that takes the refused retire for one that landed, or for one another
                # release made, and goes on, is refused by the exit code, the standard output or ``writes``.
                drop_in_progress,
                unassign_route,
            ),
            writes=(CLAIM_LABEL_RETIRED,),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/claim-host-retires-that-hosts-claim",
            argv=(*release, OPTION_CLAIM_HOST, OTHER_HOST),
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT,), unassigned=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                held_by_another,
                retired,
                drop_in_progress,
                unassign_route,
            ),
            writes=retire_then_clear,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/claim-host-of-another-host-writes-nothing",
            argv=(*release, OPTION_CLAIM_HOST, CLAIM_HOST),
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), unassigned=(), claimed=True),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(held,)), USER_READ, held_by_another),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/claim-host-without-a-claim-label-writes-nothing",
            argv=(*release, OPTION_CLAIM_HOST, OTHER_HOST),
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), unassigned=()),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(held,)), USER_READ, no_claim_label),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/claim-host-label-naming-no-claimer-writes-nothing",
            argv=(*release, OPTION_CLAIM_HOST, OTHER_HOST),
            stdout=release_verdict(labels=(LABEL_ENHANCEMENT, LABEL_IN_PROGRESS), unassigned=(), claimed=True),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                claim_label_reads(replies=(label_held(description=HOST_WITHOUT_A_RUN_DESCRIPTION),)),
            ),
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(*words, "6"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=ISSUE_6_PATH, replies=(NOT_FOUND,)),
                claim_label_reads(replies=(NOT_FOUND,), url=CLAIM_LABEL_6_PATH),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/label-delete-not-a-list",
            argv=release,
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                issue_reads(entries=(held,)),
                USER_READ,
                no_claim_label,
                # An empty JSON object, not a list of labels: a wrapper that does not refuse it reads it as no labels.
                StaticRouteSpec(method=METHOD_DELETE, url=in_progress_path, replies=(Reply(body={}),)),
                # Routed so that such a wrapper goes on to unassign you and exit 0 with a verdict, which the exit code,
                # the standard output and ``writes`` each refuse.
                unassign_route,
            ),
            writes=(in_progress_dropped,),
            c_only=True,
            log=LogExpectation(
                refusal=(rf"#{CLAIM_NUMBER}\b", r"\blabel payload\b", r"\bnot a JSON array\b"),
                withheld=(),
            ),
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5"),
            usage=(*words, "x"),
            credential=credential,
            repository=repository,
        ),
    )


def _label_add_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    command = _name_of(words=words)
    labels_of_5 = f"{ISSUE_5_PATH}/labels"
    labels_of_6 = f"{ISSUE_6_PATH}/labels"
    added = label_list(names=(LABEL_ENHANCEMENT, "bug", "ui"))
    return (
        GoldenCase(
            name=f"{command}/exit-0/added-beside-the-others",
            argv=(*words, "5", "--labels", "bug, ui,"),
            stdout=printed_json(value=added),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=labels_of_5, replies=(Reply(body=added),)),),
            writes=(NonGetRequest(method=METHOD_POST, path=labels_of_5, body={FIELD_LABELS: ["bug", "ui"]}),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/no-label-name",
            argv=(*words, "5", "--labels", " , "),
            stdout="",
            exit_code=EXIT_API_ERROR,
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(*words, "6", "--labels", "bug"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=labels_of_6, replies=(NOT_FOUND,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=labels_of_6, body={FIELD_LABELS: ["bug"]}),),
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5", "--labels", "bug"),
            usage=(*words, "5"),
            credential=credential,
            repository=repository,
        ),
    )


def _label_remove_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    command = _name_of(words=words)
    remaining = label_list(names=(LABEL_ENHANCEMENT,))
    slashed = f"{ISSUE_5_PATH}/labels/area%2Fui"
    spaced = f"{ISSUE_5_PATH}/labels/help%20wanted"
    absent = f"{ISSUE_5_PATH}/labels/wontfix"
    return (
        GoldenCase(
            name=f"{command}/exit-0/name-with-a-slash",
            argv=(*words, "5", "--label", "area/ui"),
            stdout=printed_json(value=remaining),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_DELETE, url=slashed, replies=(Reply(body=remaining),)),),
            writes=(NonGetRequest(method=METHOD_DELETE, path=slashed),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/name-with-a-space",
            argv=(*words, "5", "--label", "help wanted"),
            stdout=printed_json(value=remaining),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_DELETE, url=spaced, replies=(Reply(body=remaining),)),),
            writes=(NonGetRequest(method=METHOD_DELETE, path=spaced),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/label-not-on-the-issue",
            argv=(*words, "5", "--label", "wontfix"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_DELETE, url=absent, replies=(LABEL_MISSING,)),),
            writes=(NonGetRequest(method=METHOD_DELETE, path=absent),),
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5", "--label", "wontfix"),
            usage=(*words, "5"),
            credential=credential,
            repository=repository,
        ),
    )


def _assign_cases(*, words: Tuple[str, ...], credential: Project, repository: Project) -> Tuple[GoldenCase, ...]:
    command = _name_of(words=words)
    assignees_of_5 = f"{ISSUE_5_PATH}/assignees"
    assignees_of_6 = f"{ISSUE_6_PATH}/assignees"
    both = (USER_LOGIN, OTHER_LOGIN)
    return (
        GoldenCase(
            name=f"{command}/exit-0/me",
            argv=(*words, "5", "--me"),
            stdout=assign_verdict(assignees=(USER_LOGIN,)),
            exit_code=EXIT_OK,
            routes=(
                USER_READ,
                StaticRouteSpec(
                    method=METHOD_POST,
                    url=assignees_of_5,
                    replies=(Reply(status=CREATED, body=claim_entry(assignees=(USER_LOGIN,))),),
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=assignees_of_5, body={FIELD_ASSIGNEES: [USER_LOGIN]}),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/user-beside-the-others",
            argv=(*words, "5", "--user", OTHER_LOGIN),
            stdout=assign_verdict(assignees=both),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_POST,
                    url=assignees_of_5,
                    replies=(Reply(status=CREATED, body=claim_entry(assignees=both)),),
                ),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=assignees_of_5, body={FIELD_ASSIGNEES: [OTHER_LOGIN]}),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/unassign",
            argv=(*words, "5", "--unassign"),
            stdout=assign_verdict(assignees=(), unassigned=both),
            exit_code=EXIT_OK,
            routes=(
                issue_reads(entries=(claim_entry(assignees=both),)),
                StaticRouteSpec(method=METHOD_DELETE, url=assignees_of_5, replies=(Reply(body=claim_entry()),)),
            ),
            writes=(NonGetRequest(method=METHOD_DELETE, path=assignees_of_5, body={FIELD_ASSIGNEES: list(both)}),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/unassign-nobody-writes-nothing",
            argv=(*words, "5", "--unassign"),
            stdout=assign_verdict(assignees=(), unassigned=()),
            exit_code=EXIT_OK,
            routes=(issue_reads(entries=(claim_entry(),)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(*words, "6", "--user", OTHER_LOGIN),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=assignees_of_6, replies=(NOT_FOUND,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=assignees_of_6, body={FIELD_ASSIGNEES: [OTHER_LOGIN]}),),
        ),
        *_refusal_cases(
            command=command,
            argv=(*words, "5", "--user", OTHER_LOGIN),
            usage=(*words, "5", "--me", "--unassign"),
            credential=credential,
            repository=repository,
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# The pull-request subcommands
# ---------------------------------------------------------------------------------------------------------------------

METHOD_PUT = "PUT"
NO_CONTENT = 204
METHOD_NOT_ALLOWED = 405

FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_HEAD_SHA = "head_sha"
FIELD_MERGEABLE = "mergeable"
FIELD_MERGEABLE_STATE = "mergeable_state"
FIELD_MERGED = "merged"
FIELD_EVENT = "event"
FIELD_MERGE_METHOD = "merge_method"
FIELD_COMMIT_MESSAGE = "commit_message"
FIELD_CHECK_RUNS = "check_runs"
FIELD_CONCLUSION = "conclusion"
FIELD_STATUSES = "statuses"
FIELD_CONTEXT = "context"
FIELD_DESCRIPTION = "description"
FIELD_COMBINED_STATUS = "combined_status"

REPOSITORY_PATH = f"/repos/{OWNER}/{REPOSITORY}"
PULLS_PATH = f"{REPOSITORY_PATH}/pulls"
PULL_77_PATH = f"{PULLS_PATH}/77"
PULL_78_PATH = f"{PULLS_PATH}/78"
BRANCH_MAIN = "main"
FEATURE_BRANCH = "issue-17-wrapper"
HEAD_SHA = "deadbeef" * 5  # a full commit sha: 40 hex characters
PULL_TITLE = "Rewrite the wrapper"
PULL_BODY = "Closes #17."
PR_BODY_FILE = "pr.md"
PR_BODY_TEXT = "## Summary\n\nRewrites the wrapper on `github_api/`.\n\n- [x] transport\n\nCloses #17.\n"
STATE_PENDING = "pending"
MERGEABLE_UNKNOWN = "unknown"


def pull_entry(
    *,
    number: int,
    title: str,
    body: Optional[str] = None,
    base: str = BRANCH_MAIN,
    mergeable: Optional[bool] = None,
    mergeable_state: str = MERGEABLE_UNKNOWN,
) -> Dict[str, Any]:
    """A pull request as the pulls endpoints return it, cut to the fields the commands read: its head is
    ``FEATURE_BRANCH`` at ``HEAD_SHA``."""
    return {
        FIELD_NUMBER: number,
        FIELD_TITLE: title,
        FIELD_STATE: STATE_OPEN,
        FIELD_BODY: body,
        FIELD_HEAD: {FIELD_REF: FEATURE_BRANCH, FIELD_SHA: HEAD_SHA},
        FIELD_BASE: {FIELD_REF: base},
        FIELD_MERGEABLE: mergeable,
        FIELD_MERGEABLE_STATE: mergeable_state,
        FIELD_HTML_URL: f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/pull/{number}",
    }


PULL_77 = pull_entry(number=77, title=PULL_TITLE, body=PULL_BODY, mergeable=True, mergeable_state="clean")
PULL_EXISTS = Reply(
    status=422,
    body={
        FIELD_MESSAGE: "Validation Failed",
        FIELD_ERRORS: [
            {
                FIELD_RESOURCE: "PullRequest",
                FIELD_CODE: "custom",
                FIELD_MESSAGE: f"A pull request already exists for {OWNER}:{FEATURE_BRANCH}.",
            }
        ],
        FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL,
        FIELD_STATUS: "422",
    },
)


def _create_pr_cases() -> Tuple[GoldenCase, ...]:
    command = "create-pr"
    titled = pull_entry(number=77, title=PULL_TITLE, body=PULL_BODY)
    from_file = pull_entry(number=78, title=FEATURE_BRANCH, body=PR_BODY_TEXT, base="develop")
    bare = pull_entry(number=79, title=FEATURE_BRANCH)
    bare_body = {FIELD_TITLE: FEATURE_BRANCH, FIELD_HEAD: FEATURE_BRANCH, FIELD_BASE: BRANCH_MAIN}
    with_file = Project(files=((PR_BODY_FILE, PR_BODY_TEXT),))
    return (
        GoldenCase(
            name=f"{command}/exit-0/head-title-body",
            argv=(command, "--head", FEATURE_BRANCH, "--title", PULL_TITLE, "--body", PULL_BODY),
            stdout=printed_json(value=titled),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(method=METHOD_POST, url=PULLS_PATH, replies=(Reply(status=CREATED, body=titled),)),
            ),
            writes=(
                NonGetRequest(
                    method=METHOD_POST,
                    path=PULLS_PATH,
                    body={
                        FIELD_TITLE: PULL_TITLE,
                        FIELD_HEAD: FEATURE_BRANCH,
                        FIELD_BASE: BRANCH_MAIN,
                        FIELD_BODY: PULL_BODY,
                    },
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/title-of-the-head-base-body-file",
            argv=(command, "--head", FEATURE_BRANCH, "--base", "develop", "--body-file", PR_BODY_FILE),
            stdout=printed_json(value=from_file),
            exit_code=EXIT_OK,
            project=with_file,
            routes=(
                StaticRouteSpec(method=METHOD_POST, url=PULLS_PATH, replies=(Reply(status=CREATED, body=from_file),)),
            ),
            writes=(
                NonGetRequest(
                    method=METHOD_POST,
                    path=PULLS_PATH,
                    body={
                        FIELD_TITLE: FEATURE_BRANCH,
                        FIELD_HEAD: FEATURE_BRANCH,
                        FIELD_BASE: "develop",
                        FIELD_BODY: PR_BODY_TEXT,
                    },
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/empty-body-left-out",
            argv=(command, "--head", FEATURE_BRANCH, "--body", ""),
            stdout=printed_json(value=bare),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=PULLS_PATH, replies=(Reply(status=CREATED, body=bare),)),),
            writes=(NonGetRequest(method=METHOD_POST, path=PULLS_PATH, body=bare_body),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/validation-failed",
            argv=(command, "--head", FEATURE_BRANCH),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=PULLS_PATH, replies=(PULL_EXISTS,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=PULLS_PATH, body=bare_body),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/body-and-body-file",
            argv=(command, "--head", FEATURE_BRANCH, "--body", PULL_BODY, "--body-file", PR_BODY_FILE),
            stdout="",
            exit_code=EXIT_API_ERROR,
            project=with_file,
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "--head", FEATURE_BRANCH),
            usage=(command, "--title", "No head"),
            credential=EMPTY_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


def _get_pr_cases() -> Tuple[GoldenCase, ...]:
    command = "get-pr"
    return (
        GoldenCase(
            name=f"{command}/exit-0/pull-request",
            argv=(command, "77"),
            stdout=printed_json(value=PULL_77),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_GET, url=PULL_77_PATH, replies=(Reply(body=PULL_77),)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "78"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=PULL_78_PATH, replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "77"),
            usage=(command, "seventy-seven"),
            credential=NO_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


def check_run_entry(*, check_id: int, name: str, status: str, conclusion: Optional[str]) -> Dict[str, Any]:
    """A check run of ``HEAD_SHA`` as the check-runs endpoint lists it, cut to a few fields."""
    return {
        FIELD_ID: check_id,
        FIELD_NAME: name,
        FIELD_HEAD_SHA: HEAD_SHA,
        FIELD_STATUS: status,
        FIELD_CONCLUSION: conclusion,
    }


def combined_status(*, state: str, statuses: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """The combined commit status of ``HEAD_SHA``: its ``state`` and its legacy ``statuses``."""
    return {FIELD_STATE: state, FIELD_SHA: HEAD_SHA, FIELD_TOTAL_COUNT: len(statuses), FIELD_STATUSES: list(statuses)}


def _get_pr_checks_cases() -> Tuple[GoldenCase, ...]:
    command = "get-pr-checks"
    check_runs_path = f"{REPOSITORY_PATH}/commits/{HEAD_SHA}/check-runs"
    status_path = f"{REPOSITORY_PATH}/commits/{HEAD_SHA}/status"
    blocked = pull_entry(number=77, title=PULL_TITLE, mergeable=True, mergeable_state="blocked")
    fresh = pull_entry(number=77, title=PULL_TITLE)
    check_runs = (
        check_run_entry(check_id=501, name="verify (lint)", status="completed", conclusion="success"),
        check_run_entry(check_id=502, name="verify (tests)", status="in_progress", conclusion=None),
    )
    legacy = {FIELD_CONTEXT: "ci/legacy", FIELD_STATE: STATE_PENDING, FIELD_DESCRIPTION: "Waiting for status"}
    return (
        GoldenCase(
            name=f"{command}/exit-0/check-runs-and-statuses",
            argv=(command, "77"),
            stdout=printed_json(
                value={
                    FIELD_HEAD: HEAD_SHA,
                    FIELD_MERGEABLE: True,
                    FIELD_MERGEABLE_STATE: "blocked",
                    FIELD_COMBINED_STATUS: STATE_PENDING,
                    FIELD_CHECK_RUNS: [
                        {FIELD_NAME: "verify (lint)", FIELD_STATUS: "completed", FIELD_CONCLUSION: "success"},
                        {FIELD_NAME: "verify (tests)", FIELD_STATUS: "in_progress", FIELD_CONCLUSION: None},
                    ],
                    FIELD_STATUSES: [legacy],
                }
            ),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=PULL_77_PATH, replies=(Reply(body=blocked),)),
                ListRouteSpec(url=check_runs_path, items=check_runs, item_key=FIELD_CHECK_RUNS),
                StaticRouteSpec(
                    method=METHOD_GET,
                    url=status_path,
                    replies=(Reply(body=combined_status(state=STATE_PENDING, statuses=(legacy,))),),
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-0/no-checks-yet",
            argv=(command, "77"),
            stdout=printed_json(
                value={
                    FIELD_HEAD: HEAD_SHA,
                    FIELD_MERGEABLE: None,
                    FIELD_MERGEABLE_STATE: MERGEABLE_UNKNOWN,
                    FIELD_COMBINED_STATUS: STATE_PENDING,
                    FIELD_CHECK_RUNS: [],
                    FIELD_STATUSES: [],
                }
            ),
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=PULL_77_PATH, replies=(Reply(body=fresh),)),
                ListRouteSpec(url=check_runs_path, items=(), item_key=FIELD_CHECK_RUNS),
                StaticRouteSpec(
                    method=METHOD_GET,
                    url=status_path,
                    replies=(Reply(body=combined_status(state=STATE_PENDING, statuses=())),),
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/pull-request-not-found",
            argv=(command, "78"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=PULL_78_PATH, replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "77"),
            usage=(command,),
            credential=PLACEHOLDER_CREDENTIAL,
            repository=NO_GIT_CONFIG,
        ),
    )


def review_entry(*, body: str) -> Dict[str, Any]:
    """The approving review of pull request 77 as the reviews endpoint answers it, cut to a few fields."""
    return {
        FIELD_ID: 80,
        FIELD_USER: {FIELD_LOGIN: OTHER_LOGIN},
        FIELD_BODY: body,
        FIELD_STATE: "APPROVED",
        FIELD_HTML_URL: f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/pull/77#pullrequestreview-80",
    }


OWN_PULL_REQUEST = Reply(
    status=422,
    body={
        FIELD_MESSAGE: "Unprocessable Entity",
        FIELD_ERRORS: ["Review Can not approve your own pull request"],
        FIELD_DOCUMENTATION_URL: DOCUMENTATION_URL,
        FIELD_STATUS: "422",
    },
)


def _approve_pr_cases() -> Tuple[GoldenCase, ...]:
    command = "approve-pr"
    reviews_path = f"{PULL_77_PATH}/reviews"
    approved = review_entry(body="")
    commented = review_entry(body="Looks right.")
    approve = NonGetRequest(method=METHOD_POST, path=reviews_path, body={FIELD_EVENT: "APPROVE"})
    return (
        GoldenCase(
            name=f"{command}/exit-0/approve",
            argv=(command, "77"),
            stdout=printed_json(value=approved),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=reviews_path, replies=(Reply(body=approved),)),),
            writes=(approve,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/approve-with-a-comment",
            argv=(command, "77", "--body", "Looks right."),
            stdout=printed_json(value=commented),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=reviews_path, replies=(Reply(body=commented),)),),
            writes=(
                NonGetRequest(
                    method=METHOD_POST, path=reviews_path, body={FIELD_EVENT: "APPROVE", FIELD_BODY: "Looks right."}
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/own-pull-request",
            argv=(command, "77"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=reviews_path, replies=(OWN_PULL_REQUEST,)),),
            writes=(approve,),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "77"),
            usage=(command,),
            credential=TWO_TOKEN_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
    )


def _merge_pr_cases() -> Tuple[GoldenCase, ...]:
    command = "merge-pr"
    merge_path = f"{PULL_77_PATH}/merge"
    merged = {FIELD_SHA: HEAD_SHA, FIELD_MERGED: True, FIELD_MESSAGE: "Pull Request successfully merged"}
    squash_message = "Rewrite the wrapper (#77)"
    merge = NonGetRequest(method=METHOD_PUT, path=merge_path, body={FIELD_MERGE_METHOD: "merge"})
    return (
        GoldenCase(
            name=f"{command}/exit-0/merge-by-default",
            argv=(command, "77"),
            stdout=printed_json(value=merged),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_PUT, url=merge_path, replies=(Reply(body=merged),)),),
            writes=(merge,),
        ),
        GoldenCase(
            name=f"{command}/exit-0/squash-with-a-message",
            argv=(command, "77", "--method", "squash", "--commit-message", squash_message),
            stdout=printed_json(value=merged),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_PUT, url=merge_path, replies=(Reply(body=merged),)),),
            writes=(
                NonGetRequest(
                    method=METHOD_PUT,
                    path=merge_path,
                    body={FIELD_MERGE_METHOD: "squash", FIELD_COMMIT_MESSAGE: squash_message},
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-mergeable",
            argv=(command, "77"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(
                    method=METHOD_PUT,
                    url=merge_path,
                    replies=(error_reply(status=METHOD_NOT_ALLOWED, message="Pull Request is not mergeable"),),
                ),
            ),
            writes=(merge,),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, "77"),
            usage=(command, "77", "--method", "fast-forward"),
            credential=EMPTY_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


def _delete_remote_branch_cases() -> Tuple[GoldenCase, ...]:
    command = "delete-remote-branch"
    heads_path = f"{REPOSITORY_PATH}/git/refs/heads"
    nested_branch = "feature/issue-17/part-1"
    return (
        GoldenCase(
            name=f"{command}/exit-0/branch",
            argv=(command, FEATURE_BRANCH),
            stdout=f"Deleted remote branch: {FEATURE_BRANCH}\n",
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_DELETE, url=f"{heads_path}/{FEATURE_BRANCH}", replies=(Reply(status=NO_CONTENT),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_DELETE, path=f"{heads_path}/{FEATURE_BRANCH}"),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/branch-with-slashes",
            argv=(command, nested_branch),
            stdout=f"Deleted remote branch: {nested_branch}\n",
            exit_code=EXIT_OK,
            routes=(
                StaticRouteSpec(
                    method=METHOD_DELETE, url=f"{heads_path}/{nested_branch}", replies=(Reply(status=NO_CONTENT),)
                ),
            ),
            writes=(NonGetRequest(method=METHOD_DELETE, path=f"{heads_path}/{nested_branch}"),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/no-such-reference",
            argv=(command, "gone"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(
                    method=METHOD_DELETE,
                    url=f"{heads_path}/gone",
                    replies=(error_reply(status=422, message="Reference does not exist"),),
                ),
            ),
            writes=(NonGetRequest(method=METHOD_DELETE, path=f"{heads_path}/gone"),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, FEATURE_BRANCH),
            usage=(command,),
            credential=NO_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# The CI subcommands
# ---------------------------------------------------------------------------------------------------------------------

EXIT_WAIT_NOT_SUCCESS = 10  # ``wait-run``: the run completed with a conclusion other than ``success``
EXIT_WAIT_TIMEOUT = 11  # ``wait-run``: the timeout passed before the run completed
FOUND = 302

FIELD_PATH = "path"
FIELD_WORKFLOWS = "workflows"
FIELD_WORKFLOW_RUNS = "workflow_runs"
KEY_RUN_ID = "run_id"
KEY_TIMEOUT_SECONDS = "timeout_seconds"
RUN_IN_PROGRESS = "in_progress"
RUN_COMPLETED = "completed"
CONCLUSION_SUCCESS = "success"
CONCLUSION_FAILURE = "failure"
MEDIA_TYPE_ZIP = "application/zip"

ACTIONS_PATH = f"{REPOSITORY_PATH}/actions"
WORKFLOWS_PATH = f"{ACTIONS_PATH}/workflows"
RUNS_PATH = f"{ACTIONS_PATH}/runs"
RUN_ID = 4242
RUN_PATH = f"{RUNS_PATH}/{RUN_ID}"
MISSING_RUN_PATH = f"{RUNS_PATH}/4243"
RUN_URL = f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/actions/runs/{RUN_ID}"
#: Where the logs endpoint's ``302`` sends the download: a pre-signed storage URL, on another host than the API.
STORAGE_URL = "https://productionresultssa1.blob.core.windows.net/actions-results/4242/logs.zip?sv=2025-01-05&sp=r"
LOG_ARCHIVE_TIME = (2026, 11, 10, 10, 0, 0)

RunOutcome = Tuple[str, Optional[str]]  # a run's status and conclusion


def workflow_entry(*, workflow_id: int, name: str, state: str, file_name: str) -> Dict[str, Any]:
    """A workflow as the workflows endpoint lists it, cut to a few fields."""
    return {FIELD_ID: workflow_id, FIELD_NAME: name, FIELD_PATH: f".github/workflows/{file_name}", FIELD_STATE: state}


def run_entry(*, run_id: int, outcome: RunOutcome) -> Dict[str, Any]:
    """A run of the ``CI`` workflow as the runs endpoints return it, cut to a few fields."""
    status, conclusion = outcome
    return {
        FIELD_ID: run_id,
        FIELD_NAME: "CI",
        FIELD_HEAD_SHA: HEAD_SHA,
        FIELD_STATUS: status,
        FIELD_CONCLUSION: conclusion,
        FIELD_HTML_URL: f"{WEB_ORIGIN}/{OWNER}/{REPOSITORY}/actions/runs/{run_id}",
    }


def listed_runs(*, entries: Sequence[Mapping[str, Any]], limit: int) -> str:
    """The fork's ``list-runs`` lines for the first ``limit`` of ``entries``."""
    return "".join(
        f"{entry[FIELD_ID]:<12} {entry[FIELD_STATUS]:<12} {str(entry[FIELD_CONCLUSION]):<12} {entry[FIELD_NAME]}\n"
        for entry in entries[:limit]
    )


def log_archive(*, entries: Sequence[Tuple[str, str]]) -> bytes:
    """A run's log archive as the storage host serves it: a zip of each entry's text in UTF-8, in order, every entry
    with one fixed timestamp so the bytes never vary."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(file=buffer, mode="w") as archive:
        for name, text in entries:
            entry = zipfile.ZipInfo(filename=name, date_time=LOG_ARCHIVE_TIME)
            archive.writestr(zinfo_or_arcname=entry, data=text.encode(encoding="utf-8"))
    return buffer.getvalue()


def printed_logs(*, entries: Sequence[Tuple[str, str]]) -> str:
    """The fork's ``get-logs`` output for ``entries``: each name in a ``====`` line, then its text and a newline."""
    return "".join(f"==== {name} ====\n{text}\n" for name, text in entries)


WORKFLOWS = (
    workflow_entry(workflow_id=161335, name="CI", state="active", file_name="ci.yml"),
    workflow_entry(workflow_id=161336, name="Release", state="disabled_manually", file_name="release.yml"),
)
RUN_OUTCOMES: Tuple[RunOutcome, ...] = (
    (RUN_IN_PROGRESS, None),
    (RUN_COMPLETED, CONCLUSION_SUCCESS),
    (RUN_COMPLETED, CONCLUSION_FAILURE),
    (RUN_COMPLETED, "cancelled"),
)
RUN_HISTORY_SIZE = 12  # more than ``list-runs``' default ``--limit`` of 10, which the fork sends as ``per_page``
RUN_HISTORY = tuple(
    run_entry(run_id=RUN_ID - offset, outcome=RUN_OUTCOMES[offset % len(RUN_OUTCOMES)])
    for offset in range(RUN_HISTORY_SIZE)
)
COMPLETED_RUNS = tuple(entry for entry in RUN_HISTORY if entry[FIELD_STATUS] == RUN_COMPLETED)
LINT_LOG = (
    "0_verify (lint).txt",
    "\ufeff2026-11-10T10:00:01.0000000Z ruff check\n2026-11-10T10:00:02.0000000Z ✓ All checks passed!",
)
SETUP_LOG = ("verify (tests)/1_Set up job.txt", "2026-11-10T10:00:03.0000000Z Current runner version: '2.330.0'")
FAILED_STEP_LOG = ("verify (tests)/4_Run failed tests.txt", "2026-11-10T10:01:00.0000000Z 1 failed, 46 passed")
LOG_ENTRIES = (LINT_LOG, SETUP_LOG, FAILED_STEP_LOG)
#: The logs endpoint's answer, then the storage host's, which a request carrying the GitHub credential never reaches.
LOGS_ON_STORAGE = (
    StaticRouteSpec(method=METHOD_GET, url=f"{RUN_PATH}/logs", replies=(redirect(status=FOUND, location=STORAGE_URL),)),
    UncredentialedRouteSpec(
        method=METHOD_GET,
        url=STORAGE_URL,
        replies=(Reply(body=log_archive(entries=LOG_ENTRIES), headers={HEADER_CONTENT_TYPE: MEDIA_TYPE_ZIP}),),
    ),
)


def _list_workflows_cases() -> Tuple[GoldenCase, ...]:
    command = "list-workflows"
    return (
        GoldenCase(
            name=f"{command}/exit-0/every-workflow",
            argv=(command,),
            stdout="161335       active     CI\n161336       disabled_manually Release\n",
            exit_code=EXIT_OK,
            routes=(ListRouteSpec(url=WORKFLOWS_PATH, items=WORKFLOWS, item_key=FIELD_WORKFLOWS),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command,),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(ListFailureRouteSpec(url=WORKFLOWS_PATH, failure=NOT_FOUND),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command,),
            usage=(command, "--all"),
            credential=PLACEHOLDER_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
    )


def _list_runs_cases() -> Tuple[GoldenCase, ...]:
    command = "list-runs"
    return (
        GoldenCase(
            name=f"{command}/exit-0/default-limit-of-ten",
            argv=(command,),
            stdout=listed_runs(entries=RUN_HISTORY, limit=10),
            exit_code=EXIT_OK,
            routes=(ListRouteSpec(url=RUNS_PATH, items=RUN_HISTORY, item_key=FIELD_WORKFLOW_RUNS),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/workflow-status-limit",
            argv=(command, "--workflow", "ci.yml", "--status", RUN_COMPLETED, "--limit", "2"),
            stdout=listed_runs(entries=COMPLETED_RUNS, limit=2),
            exit_code=EXIT_OK,
            routes=(
                ListRouteSpec(
                    url=f"{WORKFLOWS_PATH}/ci.yml/runs",
                    items=COMPLETED_RUNS,
                    query={FIELD_STATUS: RUN_COMPLETED},
                    item_key=FIELD_WORKFLOW_RUNS,
                ),
            ),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "--workflow", "missing.yml"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(ListFailureRouteSpec(url=f"{WORKFLOWS_PATH}/missing.yml/runs", failure=NOT_FOUND),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command,),
            usage=(command, "--limit", "ten"),
            credential=TWO_TOKEN_CREDENTIAL,
            repository=NO_GIT_CONFIG,
        ),
    )


def _get_run_cases() -> Tuple[GoldenCase, ...]:
    command = "get-run"
    succeeded = run_entry(run_id=RUN_ID, outcome=(RUN_COMPLETED, CONCLUSION_SUCCESS))
    return (
        GoldenCase(
            name=f"{command}/exit-0/run",
            argv=(command, str(RUN_ID)),
            stdout=printed_json(value=succeeded),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_GET, url=RUN_PATH, replies=(Reply(body=succeeded),)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "4243"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=MISSING_RUN_PATH, replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command, "latest"),
            credential=EMPTY_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
    )


def _wait_run_cases() -> Tuple[GoldenCase, ...]:
    """The fork reads the run, returns once it is completed, checks its deadline and only then sleeps
    ``--interval-seconds``: ``--timeout-seconds 0`` times out after one read with no sleep, and ``--interval-seconds
    0`` makes the one poll's sleep take no time, so no case waits."""
    command = "wait-run"
    in_progress = Reply(body=run_entry(run_id=RUN_ID, outcome=(RUN_IN_PROGRESS, None)))
    succeeded = Reply(body=run_entry(run_id=RUN_ID, outcome=(RUN_COMPLETED, CONCLUSION_SUCCESS)))
    failed = Reply(body=run_entry(run_id=RUN_ID, outcome=(RUN_COMPLETED, CONCLUSION_FAILURE)))
    return (
        GoldenCase(
            name=f"{command}/exit-0/completed-success",
            argv=(command, str(RUN_ID)),
            stdout=printed_line(
                value={
                    KEY_RUN_ID: RUN_ID,
                    FIELD_STATUS: RUN_COMPLETED,
                    FIELD_CONCLUSION: CONCLUSION_SUCCESS,
                    FIELD_HTML_URL: RUN_URL,
                }
            ),
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_GET, url=RUN_PATH, replies=(succeeded,)),),
        ),
        GoldenCase(
            name=f"{command}/exit-10/failure-after-one-poll",
            argv=(command, str(RUN_ID), "--interval-seconds", "0"),
            stdout=printed_line(
                value={
                    KEY_RUN_ID: RUN_ID,
                    FIELD_STATUS: RUN_COMPLETED,
                    FIELD_CONCLUSION: CONCLUSION_FAILURE,
                    FIELD_HTML_URL: RUN_URL,
                }
            ),
            exit_code=EXIT_WAIT_NOT_SUCCESS,
            routes=(StaticRouteSpec(method=METHOD_GET, url=RUN_PATH, replies=(in_progress, failed)),),
        ),
        GoldenCase(
            name=f"{command}/exit-11/timeout-of-zero-seconds",
            argv=(command, str(RUN_ID), "--timeout-seconds", "0"),
            stdout=printed_line(value={KEY_RUN_ID: RUN_ID, FIELD_STATUS: RUN_IN_PROGRESS, KEY_TIMEOUT_SECONDS: 0}),
            exit_code=EXIT_WAIT_TIMEOUT,
            routes=(StaticRouteSpec(method=METHOD_GET, url=RUN_PATH, replies=(in_progress,)),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "4243"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=MISSING_RUN_PATH, replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command, str(RUN_ID), "--timeout-seconds", "soon"),
            credential=NO_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


def _get_logs_cases() -> Tuple[GoldenCase, ...]:
    command = "get-logs"
    return (
        GoldenCase(
            name=f"{command}/exit-0/archive-from-the-storage-host",
            argv=(command, str(RUN_ID)),
            stdout=printed_logs(entries=LOG_ENTRIES),
            exit_code=EXIT_OK,
            routes=LOGS_ON_STORAGE,
        ),
        *_get_logs_failed_only_cases(command=command),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "4243"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_GET, url=f"{MISSING_RUN_PATH}/logs", replies=(NOT_FOUND,)),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command,),
            credential=PLACEHOLDER_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# ``get-jobs``, ``rerun`` and ``cancel`` (issue #72): the copy's ``cmd_get_jobs``, ``cmd_rerun`` and ``cmd_cancel``
# ---------------------------------------------------------------------------------------------------------------------

ACCEPTED = 202
CONFLICT = 409

FIELD_JOBS = "jobs"
FIELD_RUN_ATTEMPT = "run_attempt"
FIELD_STARTED_AT = "started_at"
FIELD_COMPLETED_AT = "completed_at"
FIELD_STEPS = "steps"
FIELD_RUNNER_NAME = "runner_name"
QUERY_FILTER = "filter"
JOBS_FILTER_LATEST = "latest"
JOBS_FILTER_ALL = "all"
JOBS_PER_PAGE = 100  # the copy's one page of ``get-jobs``: it reads no other
#: The copy's ``get-jobs`` column widths: the job's id, its status and its conclusion, before its name.
JOB_ID_WIDTH = 14
JOB_STATUS_WIDTH = 12
JOB_CONCLUSION_WIDTH = 12
RUN_QUEUED = "queued"
CONCLUSION_CANCELLED = "cancelled"
CONCLUSION_TIMED_OUT = "timed_out"
CONCLUSION_SKIPPED = "skipped"
JOB_STARTED = "2026-11-10T10:00:00Z"
FIRST_ATTEMPT = 1
SECOND_ATTEMPT = 2
STEP_DONE: RunOutcome = (RUN_COMPLETED, CONCLUSION_SUCCESS)
LABEL_HOSTED = "ubuntu-latest"
RUN_ALREADY_COMPLETED = error_reply(status=CONFLICT, message="Cannot cancel a workflow run that is completed.")


def step_entry(*, number: int, name: str, outcome: RunOutcome) -> Dict[str, Any]:
    """A step of a job as the jobs endpoint lists it, cut to the fields ``get-jobs --step-status`` reads."""
    status, conclusion = outcome
    return {FIELD_NAME: name, FIELD_STATUS: status, FIELD_CONCLUSION: conclusion, FIELD_NUMBER: number}


def job_entry(
    *,
    job_id: int,
    name: str,
    outcome: RunOutcome,
    run_attempt: int = FIRST_ATTEMPT,
    started_at: Optional[str] = JOB_STARTED,
    completed_at: Optional[str] = None,
    steps: Sequence[Mapping[str, Any]] = (),
    runner_name: Optional[str] = None,
    labels: Sequence[str] = (),
) -> Dict[str, Any]:
    """A job of run ``RUN_ID`` as the jobs endpoint lists it, cut to the fields ``get-jobs`` reads; a job still running
    or queued has a ``null`` ``completed_at``, as GitHub sends it."""
    status, conclusion = outcome
    return {
        FIELD_ID: job_id,
        FIELD_RUN_ATTEMPT: run_attempt,
        FIELD_NAME: name,
        FIELD_STATUS: status,
        FIELD_CONCLUSION: conclusion,
        FIELD_STARTED_AT: started_at,
        FIELD_COMPLETED_AT: completed_at,
        FIELD_STEPS: [dict(step) for step in steps],
        FIELD_RUNNER_NAME: runner_name,
        FIELD_LABELS: list(labels),
    }


def jobs_query(*, jobs_filter: str) -> Dict[str, QueryValue]:
    """The query of the copy's one ``get-jobs`` request: its ``per_page`` and ``filter``."""
    return {QUERY_PER_PAGE: JOBS_PER_PAGE, QUERY_FILTER: jobs_filter}


def jobs_page(*, run_path: str, jobs_filter: str, jobs: Sequence[Mapping[str, Any]]) -> StaticRouteSpec:
    """``GET`` of the run's jobs with the copy's query, answered with ``jobs`` and a ``link`` to a page 2 that no route
    answers: the copy reads one page, so a wrapper that follows the link fails the test on an unrouted request."""
    query = jobs_query(jobs_filter=jobs_filter)
    next_page = f"{API_ORIGIN}{run_path}/jobs?{urlencode(query={**query, QUERY_PAGE: FIRST_PAGE + 1})}"
    return StaticRouteSpec(
        method=METHOD_GET,
        url=f"{run_path}/jobs",
        query=query,
        replies=(
            Reply(
                body={FIELD_TOTAL_COUNT: len(jobs), FIELD_JOBS: list(jobs)},
                headers={HEADER_LINK: f'<{next_page}>; rel="next"'},
            ),
        ),
    )


def job_line(*, job: Mapping[str, Any]) -> str:
    """The copy's ``get-jobs`` columns of one job, before any suffix: ``<id> <status> <conclusion> <name>``, a job
    without a conclusion showing ``None``."""
    return (
        f"{job[FIELD_ID]:<{JOB_ID_WIDTH}} {job[FIELD_STATUS]:<{JOB_STATUS_WIDTH}} "
        f"{str(job[FIELD_CONCLUSION]):<{JOB_CONCLUSION_WIDTH}} {job[FIELD_NAME]}"
    )


def billed_total_line(*, minutes: int) -> str:
    """The copy's last ``get-jobs --timing`` line: the three columns blank, then the billed minutes of the printed
    jobs."""
    blank = f"{'':<{JOB_ID_WIDTH}} {'':<{JOB_STATUS_WIDTH}} {'':<{JOB_CONCLUSION_WIDTH}}"
    return f"{blank} TOTAL billed minutes (sum of per-job rounded-up): {minutes}\n"


def _get_jobs_attempt_cases(*, command: str) -> Tuple[GoldenCase, ...]:
    """The latest attempt by default, every attempt with ``--all-attempts``; ``[attempt=<n>]`` once the page holds
    jobs of two attempts."""
    lint = job_entry(job_id=92568369585, name="verify (lint)", outcome=STEP_DONE, completed_at="2026-11-10T10:01:30Z")
    running = job_entry(job_id=92568369586, name="verify (tests)", outcome=(RUN_IN_PROGRESS, None))
    failed = job_entry(
        job_id=92568369586,
        name="verify (tests)",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        completed_at="2026-11-10T10:04:00Z",
    )
    passed_on_rerun = job_entry(
        job_id=92572952687,
        name="verify (tests)",
        outcome=STEP_DONE,
        run_attempt=SECOND_ATTEMPT,
        started_at="2026-11-10T10:20:00Z",
        completed_at="2026-11-10T10:24:00Z",
    )
    return (
        GoldenCase(
            name=f"{command}/exit-0/latest-attempt",
            argv=(command, str(RUN_ID)),
            stdout=(
                "92568369585    completed    success      verify (lint)\n"
                "92568369586    in_progress  None         verify (tests)\n"
            ),
            exit_code=EXIT_OK,
            routes=(jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(lint, running)),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/all-attempts",
            argv=(command, str(RUN_ID), "--all-attempts"),
            stdout=(
                f"{job_line(job=lint)}  [attempt=1]\n"
                f"{job_line(job=failed)}  [attempt=1]\n"
                f"{job_line(job=passed_on_rerun)}  [attempt=2]\n"
            ),
            exit_code=EXIT_OK,
            routes=(jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_ALL, jobs=(lint, failed, passed_on_rerun)),),
        ),
    )


def _get_jobs_failed_only_case(*, command: str) -> GoldenCase:
    """``--failed-only --timing``: only the ``failure``, ``cancelled`` and ``timed_out`` jobs are printed, and only
    their billed minutes are in the TOTAL. The one job of the second attempt is the ``success`` job left out, so every
    printed line still carries the attempt suffix: the attempts are counted over the whole page."""
    passed = job_entry(
        job_id=92572952690,
        name="verify (lint)",
        outcome=STEP_DONE,
        run_attempt=SECOND_ATTEMPT,
        started_at="2026-11-10T10:20:00Z",
        completed_at="2026-11-10T10:21:01Z",  # 61 s: billed 2 minutes, but not printed
    )
    failed = job_entry(
        job_id=92568369590,
        name="build",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        completed_at="2026-11-10T10:02:05Z",  # 125 s: billed 3 minutes
    )
    cancelled = job_entry(
        job_id=92568369591,
        name="verify (tests)",
        outcome=(RUN_COMPLETED, CONCLUSION_CANCELLED),
        completed_at="2026-11-10T10:00:30Z",  # 30 s: billed 1 minute
    )
    timed_out = job_entry(
        job_id=92568369592,
        name="e2e",
        outcome=(RUN_COMPLETED, CONCLUSION_TIMED_OUT),
        completed_at="2026-11-10T10:10:00Z",  # 600 s: billed 10 minutes
    )
    skipped = job_entry(
        job_id=92568369593,
        name="deploy",
        outcome=(RUN_COMPLETED, CONCLUSION_SKIPPED),
        started_at="2026-11-10T10:10:00Z",
        completed_at="2026-11-10T10:10:00Z",
    )
    return GoldenCase(
        name=f"{command}/exit-0/failed-only",
        argv=(command, str(RUN_ID), "--failed-only", "--timing"),
        stdout=(
            f"{job_line(job=failed)}  [attempt=1]  [wall=125s billed=3min]\n"
            f"{job_line(job=cancelled)}  [attempt=1]  [wall=30s billed=1min]\n"
            f"{job_line(job=timed_out)}  [attempt=1]  [wall=600s billed=10min]\n"
            f"{billed_total_line(minutes=14)}"
        ),
        exit_code=EXIT_OK,
        routes=(
            jobs_page(
                run_path=RUN_PATH,
                jobs_filter=JOBS_FILTER_LATEST,
                jobs=(passed, failed, cancelled, timed_out, skipped),
            ),
        ),
    )


def _get_jobs_every_column_case(*, command: str) -> GoldenCase:
    """Every option on jobs of one attempt, so no attempt suffix although ``--all-attempts`` is given: the steps, the
    timing (a running and a queued job unbilled, one under a minute billed a whole one), the runner and its labels (or
    their absence), then each step's line under its job, and the TOTAL."""
    set_up = step_entry(number=1, name="Set up job", outcome=STEP_DONE)
    linted = job_entry(
        job_id=92568369600,
        name="verify (lint)",
        outcome=STEP_DONE,
        completed_at="2026-11-10T10:01:30Z",  # 90 s: billed 2 minutes
        steps=(set_up, step_entry(number=2, name="Run ruff", outcome=STEP_DONE)),
        runner_name="GitHub Actions 2",
        labels=(LABEL_HOSTED,),
    )
    running = job_entry(
        job_id=92568369601,
        name="verify (tests)",
        outcome=(RUN_IN_PROGRESS, None),
        steps=(set_up, step_entry(number=2, name="Run tests", outcome=(RUN_IN_PROGRESS, None))),
        runner_name="ci-runner-01",
        labels=("self-hosted", "linux", "x64"),
    )
    never_started = job_entry(
        job_id=92568369602,
        name="build",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        completed_at="2026-11-10T10:00:03Z",  # 3 s, no step run: billed 1 minute
        runner_name="",
    )
    queued = job_entry(job_id=92568369603, name="deploy", outcome=(RUN_QUEUED, None), labels=(LABEL_HOSTED,))
    return GoldenCase(
        name=f"{command}/exit-0/every-column",
        argv=(command, str(RUN_ID), "--all-attempts", "--show-steps", "--timing", "--show-runner", "--step-status"),
        stdout=(
            f"{job_line(job=linted)}  [steps=2]  [wall=90s billed=2min]"
            "  [runner=GitHub Actions 2 labels=ubuntu-latest]\n"
            "    step 1 completed    success      Set up job\n"
            "    step 2 completed    success      Run ruff\n"
            f"{job_line(job=running)}  [steps=2]  [wall=? billed=?]"
            "  [runner=ci-runner-01 labels=self-hosted,linux,x64]\n"
            "    step 1 completed    success      Set up job\n"
            "    step 2 in_progress  None         Run tests\n"
            f"{job_line(job=never_started)}  [steps=0]  [wall=3s billed=1min]  [runner=(none) labels=-]\n"
            f"{job_line(job=queued)}  [steps=0]  [wall=? billed=?]  [runner=(none) labels=ubuntu-latest]\n"
            f"{billed_total_line(minutes=3)}"
        ),
        exit_code=EXIT_OK,
        routes=(
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_ALL, jobs=(linted, running, never_started, queued)),
        ),
    )


def _get_jobs_timing_edges_case(*, command: str) -> GoldenCase:
    """``--timing`` on the times the copy's ``_parse_iso8601_utc`` and ``_job_billed_minutes`` set apart: a blank
    ``started_at`` leaves its job unbilled; a start with no time zone is read as UTC, so against a ``Z`` completion it
    bills what the same start with ``Z`` would; a completion before the start leaves its job unbilled. Only the second
    job's minutes are in the TOTAL."""
    blank_start = job_entry(
        job_id=92568369610,
        name="verify (lint)",
        outcome=STEP_DONE,
        started_at="",
        completed_at="2026-11-10T10:01:30Z",
    )
    start_without_zone = job_entry(
        job_id=92568369611,
        name="verify (tests)",
        outcome=STEP_DONE,
        started_at="2026-11-10T10:00:00",  # no time zone: UTC, so 105 s, billed 2 minutes
        completed_at="2026-11-10T10:01:45Z",
    )
    completed_before_start = job_entry(
        job_id=92568369612,
        name="build",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        started_at="2026-11-10T10:05:00Z",
        completed_at="2026-11-10T10:00:00Z",  # 300 s before the start: a negative duration, unbilled
    )
    return GoldenCase(
        name=f"{command}/exit-0/timing-edges",
        argv=(command, str(RUN_ID), "--timing"),
        stdout=(
            f"{job_line(job=blank_start)}  [wall=? billed=?]\n"
            f"{job_line(job=start_without_zone)}  [wall=105s billed=2min]\n"
            f"{job_line(job=completed_before_start)}  [wall=? billed=?]\n"
            f"{billed_total_line(minutes=2)}"
        ),
        exit_code=EXIT_OK,
        routes=(
            jobs_page(
                run_path=RUN_PATH,
                jobs_filter=JOBS_FILTER_LATEST,
                jobs=(blank_start, start_without_zone, completed_before_start),
            ),
        ),
    )


def _get_jobs_cases() -> Tuple[GoldenCase, ...]:
    """Every page the copy is answered with names a next page, which it never reads (``jobs_page``)."""
    command = "get-jobs"
    return (
        *_get_jobs_attempt_cases(command=command),
        _get_jobs_failed_only_case(command=command),
        _get_jobs_every_column_case(command=command),
        _get_jobs_timing_edges_case(command=command),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "4243"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(
                StaticRouteSpec(
                    method=METHOD_GET,
                    url=f"{MISSING_RUN_PATH}/jobs",
                    query=jobs_query(jobs_filter=JOBS_FILTER_LATEST),
                    replies=(NOT_FOUND,),
                ),
            ),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command, str(RUN_ID), "--steps"),  # the option the copy never had, which the ladder text named
            credential=EMPTY_CREDENTIAL,
            repository=FOREIGN_ORIGIN,
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# ``get-logs --failed-only`` (issue #78 AC-2): the failed jobs of the one page ``get-jobs`` reads, each job's own log
# ---------------------------------------------------------------------------------------------------------------------

CONCLUSION_STARTUP_FAILURE = "startup_failure"
JOBS_PATH = f"{ACTIONS_PATH}/jobs"
#: Where a job logs endpoint's ``302`` sends the download: a pre-signed storage URL of that job's log, on another host
#: than the API, as ``STORAGE_URL`` is for the run's archive.
JOB_LOG_STORAGE = "https://productionresultssa1.blob.core.windows.net/actions-results/4242/jobs"
JOB_LOG_SIGNATURE = "sv=2025-01-05&sp=r"
JOB_LOG_ENCODING = "utf-8"
#: A byte that starts no UTF-8 sequence, and what ``_entry_text``'s decode (UTF-8, undecodable bytes replaced) prints.
NOT_UTF_8_BYTE = b"\xff"
REPLACEMENT_CHARACTER = "\ufffd"
#: The ``failure`` job's log, a byte order mark first, which the decode keeps.
TESTS_JOB_LOG = (
    "\ufeff2026-11-10T10:00:05.0000000Z ##[group]Run python scripts/run_tests.py\n"
    "2026-11-10T10:04:00.0000000Z 1 failed, 46 passed\n"
    "2026-11-10T10:04:00.1000000Z ##[error]Process completed with exit code 1."
)
#: The ``cancelled`` job's log holds ``NOT_UTF_8_BYTE`` between these two texts: its bytes, and its text as printed.
E2E_JOB_LOG_HEAD = "2026-11-10T10:00:10.0000000Z captured output: "
E2E_JOB_LOG_TAIL = "\n2026-11-10T10:04:01.0000000Z ##[error]The operation was canceled."
E2E_JOB_LOG_BYTES = b"".join(
    (
        E2E_JOB_LOG_HEAD.encode(encoding=JOB_LOG_ENCODING),
        NOT_UTF_8_BYTE,
        E2E_JOB_LOG_TAIL.encode(encoding=JOB_LOG_ENCODING),
    )
)
E2E_JOB_LOG_PRINTED = f"{E2E_JOB_LOG_HEAD}{REPLACEMENT_CHARACTER}{E2E_JOB_LOG_TAIL}"
TIMED_OUT_JOB_LOG = "2026-11-10T10:10:00.0000000Z ##[error]The job has exceeded the maximum execution time of 10m0s"


def job_log_routes(*, job_id: int, log: bytes) -> Tuple[RouteSpec, ...]:
    """The job's logs endpoint answering ``302`` to a storage URL of its own, and the storage host serving ``log`` there
    to a request without the GitHub credential, as ``LOGS_ON_STORAGE`` serves the run's archive."""
    storage_url = f"{JOB_LOG_STORAGE}/{job_id}/job-logs.txt?{JOB_LOG_SIGNATURE}"
    return (
        StaticRouteSpec(
            method=METHOD_GET, url=f"{JOBS_PATH}/{job_id}/logs", replies=(redirect(status=FOUND, location=storage_url),)
        ),
        UncredentialedRouteSpec(method=METHOD_GET, url=storage_url, replies=(Reply(body=log),)),
    )


def printed_job_logs(*, blocks: Sequence[Tuple[Mapping[str, Any], str]]) -> str:
    """``get-logs --failed-only``'s output: for each job and its log's text, a ``==== <name> (job <id>) ====`` line,
    then the text and a newline."""
    return "".join(f"==== {job[FIELD_NAME]} (job {job[FIELD_ID]}) ====\n{text}\n" for job, text in blocks)


def no_jobs_page(*, run_path: str) -> StaticRouteSpec:
    """``GET`` of the run's jobs with the ``get-jobs`` query, answered with no job and no next page: a run that ended
    before any job started."""
    return StaticRouteSpec(
        method=METHOD_GET,
        url=f"{run_path}/jobs",
        query=jobs_query(jobs_filter=JOBS_FILTER_LATEST),
        replies=(Reply(body={FIELD_TOTAL_COUNT: 0, FIELD_JOBS: []}),),
    )


def run_read(*, conclusion: str) -> StaticRouteSpec:
    """``GET`` of run ``RUN_ID``, answered with the run completed with ``conclusion``."""
    return StaticRouteSpec(
        method=METHOD_GET,
        url=RUN_PATH,
        replies=(Reply(body=run_entry(run_id=RUN_ID, outcome=(RUN_COMPLETED, conclusion))),),
    )


def _get_logs_failed_jobs_case(*, command: str) -> GoldenCase:
    """Each failed job of the page, in page order, with its own log; the ``success`` job left out. The page is not in
    name order, so a wrapper that sorts the jobs misprints."""
    lint = job_entry(job_id=92568369700, name="verify (lint)", outcome=STEP_DONE, completed_at="2026-11-10T10:01:30Z")
    tests = job_entry(
        job_id=92568369701,
        name="verify (tests)",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        completed_at="2026-11-10T10:04:00Z",
    )
    e2e = job_entry(
        job_id=92568369702,
        name="e2e",
        outcome=(RUN_COMPLETED, CONCLUSION_CANCELLED),
        completed_at="2026-11-10T10:04:01Z",
    )
    return GoldenCase(
        name=f"{command}/exit-0/failed-only",
        argv=(command, str(RUN_ID), "--failed-only"),
        stdout=printed_job_logs(blocks=((tests, TESTS_JOB_LOG), (e2e, E2E_JOB_LOG_PRINTED))),
        exit_code=EXIT_OK,
        routes=(
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(lint, tests, e2e)),
            *job_log_routes(job_id=tests[FIELD_ID], log=TESTS_JOB_LOG.encode(encoding=JOB_LOG_ENCODING)),
            *job_log_routes(job_id=e2e[FIELD_ID], log=E2E_JOB_LOG_BYTES),
        ),
        c_only=True,
    )


def _get_logs_green_run_case(*, command: str) -> GoldenCase:
    """No failed job on the page: the run is read, and a ``success`` run prints nothing and exits 0."""
    lint = job_entry(job_id=92568369720, name="verify (lint)", outcome=STEP_DONE, completed_at="2026-11-10T10:01:30Z")
    tests = job_entry(job_id=92568369721, name="verify (tests)", outcome=STEP_DONE, completed_at="2026-11-10T10:04:00Z")
    return GoldenCase(
        name=f"{command}/exit-0/green-run-without-a-failed-job",
        argv=(command, str(RUN_ID), "--failed-only"),
        stdout="",
        exit_code=EXIT_OK,
        routes=(
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(lint, tests)),
            run_read(conclusion=CONCLUSION_SUCCESS),
        ),
        c_only=True,
    )


def _get_logs_unreadable_job_case(*, command: str) -> GoldenCase:
    """Two failed jobs, the first one's log not found: the second one's log is printed, then exit 1, a log record
    naming the first job by its name and its id."""
    unreadable = job_entry(
        job_id=92568369710,
        name="build (windows-latest)",
        outcome=(RUN_COMPLETED, CONCLUSION_FAILURE),
        completed_at="2026-11-10T10:02:05Z",
    )
    readable = job_entry(
        job_id=92568369711,
        name="e2e",
        outcome=(RUN_COMPLETED, CONCLUSION_TIMED_OUT),
        completed_at="2026-11-10T10:10:00Z",
    )
    return GoldenCase(
        name=f"{command}/exit-1/failed-job-log-unreadable",
        argv=(command, str(RUN_ID), "--failed-only"),
        stdout=printed_job_logs(blocks=((readable, TIMED_OUT_JOB_LOG),)),
        exit_code=EXIT_API_ERROR,
        routes=(
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(unreadable, readable)),
            StaticRouteSpec(method=METHOD_GET, url=f"{JOBS_PATH}/{unreadable[FIELD_ID]}/logs", replies=(NOT_FOUND,)),
            *job_log_routes(job_id=readable[FIELD_ID], log=TIMED_OUT_JOB_LOG.encode(encoding=JOB_LOG_ENCODING)),
        ),
        c_only=True,
        log=LogExpectation(
            refusal=(re.escape(unreadable[FIELD_NAME]), re.escape(str(unreadable[FIELD_ID]))),
            withheld=(),
        ),
    )


def _get_logs_red_run_case(*, command: str) -> GoldenCase:
    """No job on the page of a run that ended in ``startup_failure``: the run is read, nothing is printed, and exit 1,
    a log record naming the run, its conclusion and the ``get-jobs`` command that shows its steps."""
    return GoldenCase(
        name=f"{command}/exit-1/red-run-without-a-failed-job",
        argv=(command, str(RUN_ID), "--failed-only"),
        stdout="",
        exit_code=EXIT_API_ERROR,
        routes=(no_jobs_page(run_path=RUN_PATH), run_read(conclusion=CONCLUSION_STARTUP_FAILURE)),
        c_only=True,
        log=LogExpectation(
            refusal=(
                rf"\b{RUN_ID}\b",
                re.escape(CONCLUSION_STARTUP_FAILURE),
                re.escape(f"get-jobs {RUN_ID} --show-steps"),
            ),
            withheld=(),
        ),
    )


def _get_logs_red_conclusion_cases(*, command: str) -> Tuple[GoldenCase, ...]:
    """No failed job on the page of a run that concluded ``failure``, ``cancelled`` or ``timed_out``, the red
    conclusions beside ``_get_logs_red_run_case``'s ``startup_failure``: each run is read, nothing is printed, and exit
    1, a log record naming the run, its conclusion and the ``get-jobs`` command that shows its steps. The ``failure``
    run's failed job is past the one page read (a ``success`` job, then a link to a next page), the ``cancelled`` run
    ended before any job started, and the ``timed_out`` run's page holds a ``skipped`` job."""
    lint = job_entry(job_id=92568369730, name="verify (lint)", outcome=STEP_DONE, completed_at="2026-11-10T10:01:30Z")
    deploy = job_entry(
        job_id=92568369731,
        name="deploy",
        outcome=(RUN_COMPLETED, CONCLUSION_SKIPPED),
        completed_at="2026-11-10T10:10:01Z",
    )
    runs = (
        (
            "failure-run-without-a-failed-job",
            CONCLUSION_FAILURE,
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(lint,)),
        ),
        ("cancelled-run-without-a-failed-job", CONCLUSION_CANCELLED, no_jobs_page(run_path=RUN_PATH)),
        (
            "timed-out-run-without-a-failed-job",
            CONCLUSION_TIMED_OUT,
            jobs_page(run_path=RUN_PATH, jobs_filter=JOBS_FILTER_LATEST, jobs=(deploy,)),
        ),
    )
    return tuple(
        GoldenCase(
            name=f"{command}/exit-1/{slug}",
            argv=(command, str(RUN_ID), "--failed-only"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(page, run_read(conclusion=conclusion)),
            c_only=True,
            log=LogExpectation(
                refusal=(
                    rf"\b{RUN_ID}\b",
                    rf"\b{re.escape(conclusion)}\b",
                    re.escape(f"get-jobs {RUN_ID} --show-steps"),
                ),
                withheld=(),
            ),
        )
        for slug, conclusion, page in runs
    )


def _get_logs_failed_only_cases(*, command: str) -> Tuple[GoldenCase, ...]:
    """``get-logs --failed-only``, which ``_get_logs_cases`` calls (it sits here, after the ``get-jobs`` helpers it
    builds on): the one page of jobs ``get-jobs`` reads (``jobs_page``, whose next page no route answers), then each
    failed job's own log, and no route for the run's archive. Every case is ``c_only``: the fork downloads the archive
    and keeps the entries whose name holds ``failed``, while GitHub names the entries after the jobs and steps."""
    return (
        _get_logs_failed_jobs_case(command=command),
        _get_logs_green_run_case(command=command),
        _get_logs_unreadable_job_case(command=command),
        _get_logs_red_run_case(command=command),
        *_get_logs_red_conclusion_cases(command=command),
    )


def _rerun_cases() -> Tuple[GoldenCase, ...]:
    """A ``POST`` with no body, answered ``201`` with an empty object, then the copy's one line naming the run and the
    path's last segment."""
    command = "rerun"
    whole_run = f"{RUN_PATH}/rerun"
    failed_jobs = f"{RUN_PATH}/rerun-failed-jobs"
    missing = f"{MISSING_RUN_PATH}/rerun"
    return (
        GoldenCase(
            name=f"{command}/exit-0/whole-run",
            argv=(command, str(RUN_ID)),
            stdout=f"Rerun requested for run {RUN_ID}/rerun\n",
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=whole_run, replies=(Reply(status=CREATED, body={}),)),),
            writes=(NonGetRequest(method=METHOD_POST, path=whole_run),),
        ),
        GoldenCase(
            name=f"{command}/exit-0/failed-only",
            argv=(command, str(RUN_ID), "--failed-only"),
            stdout=f"Rerun requested for run {RUN_ID}/rerun-failed-jobs\n",
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=failed_jobs, replies=(Reply(status=CREATED, body={}),)),),
            writes=(NonGetRequest(method=METHOD_POST, path=failed_jobs),),
        ),
        GoldenCase(
            name=f"{command}/exit-1/not-found",
            argv=(command, "4243"),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=missing, replies=(NOT_FOUND,)),),
            writes=(NonGetRequest(method=METHOD_POST, path=missing),),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command, "last"),
            credential=TWO_TOKEN_CREDENTIAL,
            repository=UNPARSEABLE_ORIGIN,
        ),
    )


def _cancel_cases() -> Tuple[GoldenCase, ...]:
    """A ``POST`` with no body, answered ``202`` with an empty object; ``409`` for a run already completed."""
    command = "cancel"
    cancel_path = f"{RUN_PATH}/cancel"
    cancel = NonGetRequest(method=METHOD_POST, path=cancel_path)
    return (
        GoldenCase(
            name=f"{command}/exit-0/requested",
            argv=(command, str(RUN_ID)),
            stdout=f"Cancel requested for run {RUN_ID}\n",
            exit_code=EXIT_OK,
            routes=(StaticRouteSpec(method=METHOD_POST, url=cancel_path, replies=(Reply(status=ACCEPTED, body={}),)),),
            writes=(cancel,),
        ),
        GoldenCase(
            name=f"{command}/exit-1/already-completed",
            argv=(command, str(RUN_ID)),
            stdout="",
            exit_code=EXIT_API_ERROR,
            routes=(StaticRouteSpec(method=METHOD_POST, url=cancel_path, replies=(RUN_ALREADY_COMPLETED,)),),
            writes=(cancel,),
        ),
        *_refusal_cases(
            command=command,
            argv=(command, str(RUN_ID)),
            usage=(command, str(RUN_ID), "--failed-only"),  # an option of rerun's that cancel does not take
            credential=PLACEHOLDER_CREDENTIAL,
            repository=NO_ORIGIN,
        ),
    )


# ---------------------------------------------------------------------------------------------------------------------
# Issue #187: the file option beside each free-text inline option of a fork verb (design D2, Requirement 2's table)
# ---------------------------------------------------------------------------------------------------------------------

#: A text holding what a shell changes inside an argument (issue #187 AC-2.2): ``"``, ``'``, a backtick, ``$`` and a
#: backslash. This module's own literal, never read from the product.
QUOTED_TEXT = 'Keep "both quotes", it\'s `wait-run` at $HOME\\bin'
#: What a Windows editor writes around a saved text: a byte-order mark first and a CR LF line end last; a file option
#: sends the text between them (issue #187 design D1, AC-2.2).
BYTE_ORDER_MARK = "\ufeff"
LINE_END_CRLF = "\r\n"
TEXT_FILE = "text.md"
TEXT_FILE_CONTENT = BYTE_ORDER_MARK + QUOTED_TEXT + LINE_END_CRLF
WITH_TEXT_FILE = Project(files=((TEXT_FILE, TEXT_FILE_CONTENT),))
#: A path no case's project holds (issue #187 AC-3.1).
MISSING_TEXT_FILE = "missing.md"
OPTION_PREFIX = "--"
KEY_ISSUE = "issue"
KEY_ITEM = "item"
KEY_TICKED = "ticked"
KEY_TOTAL = "total"
KEY_UNTICKED = "unticked"
CHECKLIST_QUOTED_UNTICKED = f"Intro\n- [ ] {QUOTED_TEXT}\n- [x] write tests\n"
CHECKLIST_QUOTED_TICKED = f"Intro\n- [x] {QUOTED_TEXT}\n- [x] write tests\n"


def _text_pair_cases(
    *,
    command: str,
    arguments: Tuple[str, ...],
    inline_option: str,
    file_option: str,
    routes: Tuple[RouteSpec, ...],
    writes: Tuple[NonGetRequest, ...],
    stdout: str,
) -> Tuple[GoldenCase, ...]:
    """The rows of one inline option and its file option (issue #187), ``command`` given ``arguments`` first:

    - the inline twin: ``inline_option`` given ``QUOTED_TEXT`` sends ``writes`` and prints ``stdout`` (UB-1);
    - ``file_option`` naming ``TEXT_FILE``, which holds ``QUOTED_TEXT`` after a byte-order mark and before a CR LF,
      sends the twin's ``writes`` and prints the twin's ``stdout`` (AC-2.1, AC-2.2);
    - both options given, the file present: exit 2 and no request (AC-2.4);
    - ``file_option`` naming ``MISSING_TEXT_FILE``: exit 2 and no request (AC-3.1).

    Every row is ``c_only``: the fork has no file option, and the twin runs on the product beside its file row, so the
    two are judged on one run of the same entry script."""
    inline = inline_option.removeprefix(OPTION_PREFIX)
    from_file = file_option.removeprefix(OPTION_PREFIX)
    return (
        GoldenCase(
            name=f"{command}/exit-0/{inline}-quoted",
            argv=(command, *arguments, inline_option, QUOTED_TEXT),
            stdout=stdout,
            exit_code=EXIT_OK,
            routes=routes,
            writes=writes,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-0/{from_file}",
            argv=(command, *arguments, file_option, TEXT_FILE),
            stdout=stdout,
            exit_code=EXIT_OK,
            project=WITH_TEXT_FILE,
            routes=routes,
            writes=writes,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-2/{inline}-and-{from_file}",
            argv=(command, *arguments, inline_option, QUOTED_TEXT, file_option, TEXT_FILE),
            stdout="",
            exit_code=EXIT_REFUSED,
            project=WITH_TEXT_FILE,
            c_only=True,
        ),
        GoldenCase(
            name=f"{command}/exit-2/{from_file}-missing",
            argv=(command, *arguments, file_option, MISSING_TEXT_FILE),
            stdout="",
            exit_code=EXIT_REFUSED,
            c_only=True,
        ),
    )


def _issue_text_file_cases() -> Tuple[GoldenCase, ...]:
    """Issue #187's rows of ``create-issue`` and ``update-issue`` (``--title-file``) and of ``checklist``
    (``--tick-file``, ``--untick-file``)."""
    issue_5 = f"{ISSUES_PATH}/5"
    issue_9 = f"{ISSUES_PATH}/9"
    created = issue_entry(number=47, title=QUOTED_TEXT)
    updated = issue_entry(number=5, title=QUOTED_TEXT)
    unticked_5 = _checklist_body(number=5, body=CHECKLIST_QUOTED_UNTICKED)
    ticked_5 = _checklist_body(number=5, body=CHECKLIST_QUOTED_TICKED)
    ticked_9 = _checklist_body(number=9, body=CHECKLIST_QUOTED_TICKED)
    unticked_9 = _checklist_body(number=9, body=CHECKLIST_QUOTED_UNTICKED)
    return (
        *_text_pair_cases(
            command="create-issue",
            arguments=(),
            inline_option="--title",
            file_option="--title-file",
            routes=(
                StaticRouteSpec(method=METHOD_POST, url=ISSUES_PATH, replies=(Reply(status=CREATED, body=created),)),
            ),
            writes=(NonGetRequest(method=METHOD_POST, path=ISSUES_PATH, body={FIELD_TITLE: QUOTED_TEXT}),),
            stdout=printed_json(value=created),
        ),
        *_text_pair_cases(
            command="update-issue",
            arguments=("5",),
            inline_option="--title",
            file_option="--title-file",
            routes=(StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(Reply(body=updated),)),),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_5, body={FIELD_TITLE: QUOTED_TEXT}),),
            stdout=printed_json(value=updated),
        ),
        *_text_pair_cases(
            command="checklist",
            arguments=("5",),
            inline_option="--tick",
            file_option="--tick-file",
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_5, replies=(unticked_5, ticked_5)),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_5, replies=(ticked_5,)),
            ),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_5, body={FIELD_BODY: CHECKLIST_QUOTED_TICKED}),),
            stdout=printed_line(
                value={KEY_ISSUE: 5, KEY_ITEM: QUOTED_TEXT, KEY_TICKED: 2, KEY_TOTAL: 2, KEY_UNTICKED: []}
            ),
        ),
        *_text_pair_cases(
            command="checklist",
            arguments=("9",),
            inline_option="--untick",
            file_option="--untick-file",
            routes=(
                StaticRouteSpec(method=METHOD_GET, url=issue_9, replies=(ticked_9, unticked_9)),
                StaticRouteSpec(method=METHOD_PATCH, url=issue_9, replies=(unticked_9,)),
            ),
            writes=(NonGetRequest(method=METHOD_PATCH, path=issue_9, body={FIELD_BODY: CHECKLIST_QUOTED_UNTICKED}),),
            stdout=printed_line(
                value={KEY_ISSUE: 9, KEY_ITEM: QUOTED_TEXT, KEY_TICKED: 1, KEY_TOTAL: 2, KEY_UNTICKED: [QUOTED_TEXT]}
            ),
        ),
    )


def _pull_text_file_cases() -> Tuple[GoldenCase, ...]:
    """Issue #187's rows of ``create-pr`` (``--title-file``), ``approve-pr`` (``--body-file``) and ``merge-pr``
    (``--commit-message-file``)."""
    reviews_path = f"{PULL_77_PATH}/reviews"
    merge_path = f"{PULL_77_PATH}/merge"
    opened = pull_entry(number=80, title=QUOTED_TEXT)
    reviewed = review_entry(body=QUOTED_TEXT)
    merged = {FIELD_SHA: HEAD_SHA, FIELD_MERGED: True, FIELD_MESSAGE: "Pull Request successfully merged"}
    return (
        *_text_pair_cases(
            command="create-pr",
            arguments=("--head", FEATURE_BRANCH),
            inline_option="--title",
            file_option="--title-file",
            routes=(
                StaticRouteSpec(method=METHOD_POST, url=PULLS_PATH, replies=(Reply(status=CREATED, body=opened),)),
            ),
            writes=(
                NonGetRequest(
                    method=METHOD_POST,
                    path=PULLS_PATH,
                    body={FIELD_TITLE: QUOTED_TEXT, FIELD_HEAD: FEATURE_BRANCH, FIELD_BASE: BRANCH_MAIN},
                ),
            ),
            stdout=printed_json(value=opened),
        ),
        *_text_pair_cases(
            command="approve-pr",
            arguments=("77",),
            inline_option="--body",
            file_option="--body-file",
            routes=(StaticRouteSpec(method=METHOD_POST, url=reviews_path, replies=(Reply(body=reviewed),)),),
            writes=(
                NonGetRequest(
                    method=METHOD_POST, path=reviews_path, body={FIELD_EVENT: "APPROVE", FIELD_BODY: QUOTED_TEXT}
                ),
            ),
            stdout=printed_json(value=reviewed),
        ),
        *_text_pair_cases(
            command="merge-pr",
            arguments=("77",),
            inline_option="--commit-message",
            file_option="--commit-message-file",
            routes=(StaticRouteSpec(method=METHOD_PUT, url=merge_path, replies=(Reply(body=merged),)),),
            writes=(
                NonGetRequest(
                    method=METHOD_PUT,
                    path=merge_path,
                    body={FIELD_MERGE_METHOD: "merge", FIELD_COMMIT_MESSAGE: QUOTED_TEXT},
                ),
            ),
            stdout=printed_json(value=merged),
        ),
    )


#: The golden cases of the issues, claim, pull-request and CI subcommands of UB-1.1 (the CI ones with issue #72's
#: ``get-jobs``, ``rerun`` and ``cancel``), and of each nested ``issue …`` spelling, every value the own output of the
#: copy at the tag ``v2026.11.10.1``; then issue #187's ``c_only`` rows of each file option beside an inline one.
CASES: Tuple[GoldenCase, ...] = (
    *_list_issues_cases(),
    *_get_issue_cases(),
    *_get_issue_comments_cases(),
    *_comment_issue_cases(),
    *_create_issue_cases(),
    *_update_issue_cases(),
    *_reopen_issue_cases(),
    *_checklist_cases(),
    *_claim_check_cases(words=("claim-check",), credential=NO_CREDENTIAL, repository=NO_GIT_CONFIG),
    *_claim_check_cases(
        words=(ISSUE_GROUP, "claim-check"), credential=PLACEHOLDER_CREDENTIAL, repository=FOREIGN_ORIGIN
    ),
    *_start_cases(words=("start-issue",), credential=TWO_TOKEN_CREDENTIAL, repository=NO_ORIGIN),
    *_start_cases(words=(ISSUE_GROUP, "start"), credential=EMPTY_CREDENTIAL, repository=UNPARSEABLE_ORIGIN),
    *_release_cases(words=("release-issue",), credential=PLACEHOLDER_CREDENTIAL, repository=NO_GIT_CONFIG),
    *_release_cases(words=(ISSUE_GROUP, "release"), credential=NO_CREDENTIAL, repository=FOREIGN_ORIGIN),
    *_label_add_cases(words=("label-add",), credential=EMPTY_CREDENTIAL, repository=NO_ORIGIN),
    *_label_add_cases(words=(ISSUE_GROUP, "label-add"), credential=TWO_TOKEN_CREDENTIAL, repository=UNPARSEABLE_ORIGIN),
    *_label_remove_cases(words=("label-remove",), credential=NO_CREDENTIAL, repository=UNPARSEABLE_ORIGIN),
    *_label_remove_cases(words=(ISSUE_GROUP, "label-remove"), credential=PLACEHOLDER_CREDENTIAL, repository=NO_ORIGIN),
    *_assign_cases(words=("assign",), credential=TWO_TOKEN_CREDENTIAL, repository=FOREIGN_ORIGIN),
    *_assign_cases(words=(ISSUE_GROUP, "assign"), credential=EMPTY_CREDENTIAL, repository=NO_GIT_CONFIG),
    *_create_pr_cases(),
    *_get_pr_cases(),
    *_get_pr_checks_cases(),
    *_approve_pr_cases(),
    *_merge_pr_cases(),
    *_delete_remote_branch_cases(),
    *_list_workflows_cases(),
    *_list_runs_cases(),
    *_get_run_cases(),
    *_wait_run_cases(),
    *_get_logs_cases(),
    *_get_jobs_cases(),
    *_rerun_cases(),
    *_cancel_cases(),
    *_issue_text_file_cases(),
    *_pull_text_file_cases(),
)


# ---------------------------------------------------------------------------------------------------------------------
# Running a case: the steps the compatibility and the fork parity test share
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Outcome:
    """What one run of a wrapper produced: its standard output, its exit code and every request the host received."""

    stdout: str
    exit_code: int
    requests: Tuple[RecordedRequest, ...]


def load_script(*, path: Path, name: str, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The script at ``path`` loaded as the module ``name``, as ``test_wrapper_delivery.load`` loads a wrapper: a fresh
    module for each call. It is in ``sys.modules`` until the test ends: ``dataclasses._is_type`` (Python 3.14) reads
    the module of a class it processes from there with no guard for an absent entry, and the fork declares
    dataclasses."""
    assert path.is_file(), f"{path} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module=module)
    return module


def enter_project(
    *, project: Project, root: Path, monkeypatch: pytest.MonkeyPatch, routes: Sequence[RouteSpec] = ()
) -> FakeGitHub:
    """Build ``project`` in ``root``, make ``root`` the working directory, and answer every request from a fresh fake
    host holding ``routes``, until the test ends."""
    root.mkdir(parents=True, exist_ok=True)
    project.build(root=root)
    monkeypatch.chdir(root)
    host = FakeGitHub()
    for route in routes:
        route.install(host=host)
    host.install(monkeypatch=monkeypatch)
    return host


def exit_code_of(*, exc: SystemExit) -> int:
    """The process exit status ``exc`` stands for: ``0`` for no code, the code when it is an integer, else ``1``."""
    if exc.code is None:
        return EXIT_OK
    if isinstance(exc.code, int):
        return exc.code
    return EXIT_OF_A_MESSAGE


def assert_outcome(*, case: GoldenCase, outcome: Outcome) -> None:
    """Fail unless ``outcome`` has ``case``'s exit code, standard output and requests other than ``GET``, and unless a
    refusal (exit 2) sent no request at all."""
    assert outcome.exit_code == case.exit_code, (
        f"{case.name}: exit code {outcome.exit_code}, the golden is {case.exit_code}; stdout {outcome.stdout!r}"
    )
    assert outcome.stdout == case.stdout, f"{case.name}: the standard output differs from the golden"
    writes = [NonGetRequest.of(request=request) for request in outcome.requests if request.method != METHOD_GET]
    assert writes == list(case.writes), f"{case.name}: the requests other than GET differ from the golden"
    if case.exit_code == EXIT_REFUSED:
        sent = [f"{request.method} {request.url}" for request in outcome.requests]
        assert not sent, f"{case.name}: a refusal sent requests: {sent}"


def assert_log(*, case: GoldenCase, records: Sequence[logging.LogRecord], stderr: str) -> None:
    """Fail unless the log records of a case with a ``log`` expectation hold its refusal in one record, and neither
    any record nor ``stderr`` holds a withheld value."""
    if case.log is None:
        return
    messages = [record.getMessage() for record in records]
    patterns = [re.compile(pattern) for pattern in case.log.refusal]
    assert any(all(pattern.search(message) for pattern in patterns) for message in messages), (
        f"{case.name}: no log record matches every one of {list(case.log.refusal)}: {messages}"
    )
    formatter = logging.Formatter()
    rendered = [formatter.format(record=record) for record in records]
    for withheld in case.log.withheld:
        leaking = [text for text in rendered if withheld in text]
        assert not leaking, f"{case.name}: a log record holds the withheld {withheld!r}: {leaking}"
        assert withheld not in stderr, f"{case.name}: standard error holds the withheld {withheld!r}: {stderr!r}"


def _refuse_connection(self: socket.socket, address: object) -> None:
    del self  # every socket alike: no wrapper test may connect anywhere
    pytest.fail(reason=f"a wrapper test opened a connection to {address!r}; every request goes to the fake host")


def refuse_connections(*, monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail the test on any socket connection, until it ends: requests reach the fake host inside urllib."""
    monkeypatch.setattr(target=socket.socket, name="connect", value=_refuse_connection)
    monkeypatch.setattr(target=socket.socket, name="connect_ex", value=_refuse_connection)


# ---------------------------------------------------------------------------------------------------------------------
# Running a case the fork has no counterpart for: the ``call`` rows of ``test_github_api_call.py`` and of each slice's
# ``test_github_api_<family>.py`` (design D8). These rows are not in ``CASES``, so the fork parity test never runs them.
# ---------------------------------------------------------------------------------------------------------------------

#: The product's entry script, beside its ``github_api`` package (``src/payload/scripts/github_wrapper.py`` here,
#: ``scripts/github_wrapper.py`` where this module is installed).
PRODUCT_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
PRODUCT_MODULE = "github_wrapper_product"
#: How ``run_product_case`` reads the bytes ``capsysbinary`` captured: every byte outside a UTF-8 sequence becomes a
#: lone surrogate, so the text encodes back to the same bytes and two outputs compare equal exactly when their bytes do.
BINARY_STDOUT_ENCODING = "utf-8"
BINARY_STDOUT_ERRORS = "surrogateescape"


def binary_stdout(*, data: bytes) -> str:
    """The ``stdout`` of a case run with ``capsysbinary`` whose standard output is ``data``: the bytes as
    ``run_product_case`` reads them, so the golden comparison is of the bytes themselves."""
    return data.decode(encoding=BINARY_STDOUT_ENCODING, errors=BINARY_STDOUT_ERRORS)


def _exit_code_of_main(*, wrapper: ModuleType, argv: Sequence[str]) -> int:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    main = getattr(wrapper, "main", None)
    assert callable(main), f"{PRODUCT_SCRIPT} defines no main"
    try:
        result = main(argv=list(argv))
    except SystemExit as exc:
        return exit_code_of(exc=exc)
    assert isinstance(result, int), f"main(argv={list(argv)}) returned {result!r}, not an exit code"
    return result


def run_product_case(
    *,
    case: GoldenCase,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: Union[pytest.CaptureFixture[str], pytest.CaptureFixture[bytes]],
) -> Tuple[RecordedRequest, ...]:
    """Run ``case`` through the product entry script's ``main(argv=...)`` and return every request the host received,
    in order.

    The project is ``case.project`` built under ``root`` (``enter_project``), the host a fresh fake one holding
    ``case.routes``, and the entry script ``PRODUCT_SCRIPT`` freshly loaded by path (``load_script``); a ``SystemExit``
    gives its code (``exit_code_of``). The run is judged by ``assert_outcome`` (its exit code, its standard output
    exactly, its requests other than ``GET``, and no request at all for a refusal) and by
    ``assert_every_request_routed``. ``capsys`` is pytest's ``capsys``, or ``capsysbinary`` for a case whose output is
    bytes: those are read with ``binary_stdout``'s decoding, so such a case's ``stdout`` is ``binary_stdout(data=...)``
    of the bytes expected. ``assert_log`` is left to the caller, which holds ``caplog``.
    """
    host = enter_project(project=case.project, root=root, monkeypatch=monkeypatch, routes=case.routes)
    wrapper = load_script(path=PRODUCT_SCRIPT, name=PRODUCT_MODULE, monkeypatch=monkeypatch)
    exit_code = _exit_code_of_main(wrapper=wrapper, argv=case.argv)
    captured = capsys.readouterr()
    written = captured.out
    stdout = written if isinstance(written, str) else binary_stdout(data=written)
    assert_outcome(case=case, outcome=Outcome(stdout=stdout, exit_code=exit_code, requests=tuple(host.requests)))
    host.assert_every_request_routed()
    return tuple(host.requests)
