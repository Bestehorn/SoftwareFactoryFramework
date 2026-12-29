"""Tests for the GitHub wrapper's transport, ``github_api/transport.py``, and its errors, ``github_api/errors.py``.

Installed from ``src/payload/test/test_github_api_transport.py`` to ``test/test_github_api_transport.py``, beside
``scripts/github_api/``. Every request reaches the fake GitHub host of ``github_wrapper_fixtures.py`` (loaded by
path), which answers inside urllib's HTTP and HTTPS handlers: the transport's own opener, with its redirect handler and
urllib's error processing, runs unchanged, and no socket is opened. Waiting is a recording ``sleep`` and time a fixed
``clock``. Each test imports the package itself, so while a module is not written the test fails on the assertion that
names it.

Run: ``python scripts/run_tests.py test/test_github_api_transport.py`` (no network).
"""

from __future__ import annotations

import importlib.util
import json
import logging
import re
import socket
import sys
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple
from urllib.error import URLError
from urllib.parse import urlsplit

import pytest

FIXTURES_PATH = Path(__file__).resolve().parent / "github_wrapper_fixtures.py"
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
    spec.loader.exec_module(module)
    return module


fx = _load_fixtures()

TOKEN = "transport-test-token"  # pragma: allowlist secret
BEARER = f"Bearer {TOKEN}"
CLOCK = 1_800_000_000.0
API = "https://api.github.com"
UPLOADS = "https://uploads.github.com"
VERSION_DEFAULT = "2022-11-28"
VERSION_NEXT = "2026-03-10"
VERSION_UNSUPPORTED = "2099-01-01"

METHOD_GET = "GET"
METHOD_POST = "POST"
HEADER_ACCEPT = "accept"
HEADER_API_VERSION = "x-github-api-version"
HEADER_AUTHORIZATION = "authorization"
HEADER_CONTENT_TYPE = "content-type"
HEADER_LINK = "link"
HEADER_RETRY_AFTER = "retry-after"
HEADER_REMAINING = "x-ratelimit-remaining"
HEADER_RESET = "x-ratelimit-reset"
HEADER_RESOURCE = "x-ratelimit-resource"

FIELD_NUMBER = "number"
FIELD_FULL_NAME = "full_name"
FIELD_ID = "id"
FIELD_MESSAGE = "message"
FIELD_DOCUMENTATION_URL = "documentation_url"
FIELD_STATUS = "status"
FIELD_ERRORS = "errors"
FIELD_TOTAL_COUNT = "total_count"
FIELD_WORKFLOW_RUNS = "workflow_runs"
FIELD_QUERY = "query"
FIELD_VARIABLES = "variables"
FIELD_DATA = "data"
FIELD_REPOSITORY = "repository"
FIELD_ISSUES = "issues"
FIELD_NODES = "nodes"
FIELD_PAGE_INFO = "pageInfo"
FIELD_HAS_NEXT_PAGE = "hasNextPage"
FIELD_END_CURSOR = "endCursor"
FIELD_AFTER = "after"
FIELD_OWNER = "owner"
FIELD_NAME = "name"

REPO_PATH = "/repos/o/r"
ISSUES_PATH = "/repos/o/r/issues"
LOGS_PATH = "/repos/o/r/actions/runs/7/logs"
UPLOAD_URL = f"{UPLOADS}/repos/o/r/releases/3/assets"
UPLOAD_TEMPLATE = f"{UPLOAD_URL}{{?name,label}}"
ASSET_NAME = "build artifacts.zip"
ASSET_BYTES = b"PK\x03\x04 release asset bytes"
ASSET_MEDIA_TYPE = "application/zip"
LOG_ARCHIVE = b"PK\x05\x06 log archive bytes"


@dataclass(frozen=True)
class Api:
    """The two modules under test."""

    transport: ModuleType
    errors: ModuleType


def load_api() -> Api:
    """The transport and errors modules; while either is not written, the calling test fails on its assertion."""
    return Api(transport=fx.import_api_module(name="transport"), errors=fx.import_api_module(name="errors"))


class RecordingSleep:
    """Stands in for ``time.sleep``: records each wait in seconds and never waits."""

    def __init__(self) -> None:
        self.calls: List[float] = []

    def __call__(self, seconds: float) -> None:
        self.calls.append(seconds)


def make_transport(*, api: Api, sleep: RecordingSleep) -> Any:
    """A ``Transport`` on its default opener (``transport.build_opener()``), a recording sleep and a fixed clock."""
    return api.transport.Transport(token=TOKEN, sleep=sleep, clock=lambda: CLOCK)


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    host = fx.FakeGitHub()
    host.install(monkeypatch=monkeypatch)
    yield host
    host.assert_every_request_routed()


@pytest.fixture
def sleep() -> RecordingSleep:
    return RecordingSleep()


def numbered(*numbers: int) -> Tuple[Dict[str, int], ...]:
    """List items that say which they are."""
    return tuple({FIELD_NUMBER: number} for number in numbers)


# ---------------------------------------------------------------------------------------------------------------------
# AC-2.1 — X-GitHub-Api-Version on every REST request
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("selected", "expected"),
    [(None, VERSION_DEFAULT), (VERSION_NEXT, VERSION_NEXT)],
    ids=["default", "selected-2026-03-10"],
)
def test_every_rest_request_sends_the_api_version(
    selected: Optional[str], expected: str, fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    with pytest.raises(ValueError):
        transport.request(method=METHOD_GET, path=REPO_PATH, api_version=VERSION_UNSUPPORTED)
    with pytest.raises(ValueError):
        list(transport.pages(path=ISSUES_PATH, query={"per_page": 1}, api_version=VERSION_UNSUPPORTED))
    assert fake.requests == [], "an API version outside API_VERSIONS is refused before anything is sent"

    version: Dict[str, str] = {} if selected is None else {"api_version": selected}
    next_page = f"{API}/repositories/42/issues?per_page=1&page=2"
    fake.route(method=METHOD_GET, url=REPO_PATH, replies=[fx.Reply(body={FIELD_FULL_NAME: "o/r"})])
    fake.route(
        method=METHOD_GET,
        url=f"{ISSUES_PATH}?per_page=1",
        replies=[fx.Reply(body=list(numbered(1)), headers={HEADER_LINK: f'<{next_page}>; rel="next"'})],
    )
    fake.route(method=METHOD_GET, url=next_page, replies=[fx.Reply(body=list(numbered(2)))])
    transport.request(method=METHOD_GET, path=REPO_PATH, **version)
    assert list(transport.pages(path=ISSUES_PATH, query={"per_page": 1}, **version)) == list(numbered(1, 2))
    if selected is None:
        fake.route(
            method=METHOD_POST,
            url=UPLOAD_URL,
            query={FIELD_NAME: ASSET_NAME},
            replies=[fx.Reply(status=201, body={FIELD_ID: 1})],
        )
        transport.upload(upload_url=UPLOAD_TEMPLATE, name=ASSET_NAME, data=ASSET_BYTES, media_type=ASSET_MEDIA_TYPE)
        fake.route(method=METHOD_GET, url=LOGS_PATH, replies=[fx.Reply(body=LOG_ARCHIVE)])
        assert transport.download(path=LOGS_PATH) == LOG_ARCHIVE

    sent = [(request.url, request.header(name=HEADER_API_VERSION)) for request in fake.requests]
    assert sent == [(request.url, expected) for request in fake.requests]
    assert len(sent) == (5 if selected is None else 3), "a call, two Link pages, and by default an upload, a download"


# ---------------------------------------------------------------------------------------------------------------------
# AC-2.2, AC-2.3 — Link pages followed exactly as given, items in page order
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Page:
    """One page of a list: the URL it is served at, its items, and the ``link`` header it sends (``None``: none)."""

    url: str
    items: Tuple[Any, ...]
    link: Optional[str] = None

    def headers(self) -> Dict[str, str]:
        return {} if self.link is None else {HEADER_LINK: self.link}


@dataclass(frozen=True)
class LinkCase:
    """A list the transport is asked for (``path`` and ``query``) and the pages the host serves, in order. When
    ``refused``, the last page's ``rel="next"`` is on another origin: the transport raises and never requests it."""

    name: str
    path: str
    query: Tuple[Tuple[str, Any], ...]
    pages: Tuple[Page, ...]
    refused: bool = False

    def items(self) -> List[Any]:
        return [item for page in self.pages for item in page.items]


RENAMED_ISSUES = f"{API}/repositories/42/issues"
RENAMED_PULLS = f"{API}/repositories/42/pulls"
ALERTS = f"{API}/repos/o/r/dependabot/alerts"
OPAQUE_CURSOR = "Y3Vyc29yOnYyOpHOAAAAAQ%3D%3D"


def _pulls_page(*, page: int) -> str:
    return f"{RENAMED_PULLS}?state=all&per_page=1&page={page}"


LINK_CASES = (
    LinkCase(
        name="one-page-without-link",
        path=ISSUES_PATH,
        query=(("per_page", 2),),
        pages=(Page(url=f"{API}{ISSUES_PATH}?per_page=2", items=numbered(1, 2)),),
    ),
    LinkCase(
        name="page-numbers",
        path=ISSUES_PATH,
        query=(("per_page", 2),),
        pages=(
            Page(
                url=f"{API}{ISSUES_PATH}?per_page=2",
                items=numbered(1, 2),
                link=f'<{RENAMED_ISSUES}?per_page=2&page=2>; rel="next"',
            ),
            Page(
                url=f"{RENAMED_ISSUES}?per_page=2&page=2",
                items=numbered(3, 4),
                link=f'<{RENAMED_ISSUES}?per_page=2&page=3>; rel="next"',
            ),
            Page(url=f"{RENAMED_ISSUES}?per_page=2&page=3", items=numbered(5)),
        ),
    ),
    LinkCase(
        name="opaque-after-cursor",
        path="/repos/o/r/dependabot/alerts",
        query=(("per_page", 2),),
        pages=(
            Page(
                url=f"{ALERTS}?per_page=2",
                items=numbered(1, 2),
                link=f'<{ALERTS}?per_page=2&after={OPAQUE_CURSOR}>; rel="next"',
            ),
            Page(url=f"{ALERTS}?per_page=2&after={OPAQUE_CURSOR}", items=numbered(3)),
        ),
    ),
    LinkCase(
        name="next-among-prev-first-last",
        path="/repos/o/r/pulls",
        query=(("state", "all"), ("per_page", 1)),
        pages=(
            Page(
                url=f"{API}/repos/o/r/pulls?state=all&per_page=1",
                items=numbered(1),
                link=f'<{_pulls_page(page=3)}>; rel="last", <{_pulls_page(page=2)}>; rel="next"',
            ),
            Page(
                url=_pulls_page(page=2),
                items=numbered(2),
                link=(
                    f'<{_pulls_page(page=1)}>; rel="first", <{_pulls_page(page=3)}>; rel="last", '
                    f'<{_pulls_page(page=1)}>; rel="prev", <{_pulls_page(page=3)}>; rel="next"'
                ),
            ),
            Page(
                url=_pulls_page(page=3),
                items=numbered(3),
                link=f'<{_pulls_page(page=1)}>; rel="first", <{_pulls_page(page=2)}>; rel="prev"',
            ),
        ),
    ),
    LinkCase(
        name="comma-in-the-next-query",
        path=ISSUES_PATH,
        query=(("labels", "bug,ui"), ("per_page", 2)),
        pages=(
            Page(
                url=f"{API}{ISSUES_PATH}?labels=bug%2Cui&per_page=2",
                items=numbered(1, 2),
                link=(
                    f'<{RENAMED_ISSUES}?labels=bug,ui&per_page=2&page=2>; rel="next", '
                    f'<{RENAMED_ISSUES}?labels=bug,ui&per_page=2&page=2>; rel="last"'
                ),
            ),
            Page(url=f"{RENAMED_ISSUES}?labels=bug,ui&per_page=2&page=2", items=numbered(3)),
        ),
    ),
)

FOREIGN_NEXT = (
    ("next-on-another-host", "https://api.github.com.example.net/repositories/42/issues?per_page=2&page=2"),
    ("next-over-http", "http://api.github.com/repositories/42/issues?per_page=2&page=2"),
    ("next-on-another-port", "https://api.github.com:8443/repositories/42/issues?per_page=2&page=2"),
)

REFUSED_CASES = tuple(
    LinkCase(
        name=name,
        path=ISSUES_PATH,
        query=(("per_page", 2),),
        pages=(Page(url=f"{API}{ISSUES_PATH}?per_page=2", items=numbered(1, 2), link=f'<{target}>; rel="next"'),),
        refused=True,
    )
    for name, target in FOREIGN_NEXT
)


@pytest.mark.parametrize("case", LINK_CASES + REFUSED_CASES, ids=lambda case: case.name)
def test_link_pages_are_followed_as_given(case: LinkCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    for page in case.pages:
        fake.route(method=METHOD_GET, url=page.url, replies=[fx.Reply(body=list(page.items), headers=page.headers())])

    if case.refused:
        with pytest.raises(api.errors.GitHubAPIError):
            list(transport.pages(path=case.path, query=dict(case.query)))
    else:
        assert list(transport.pages(path=case.path, query=dict(case.query))) == case.items()
    assert fake.urls() == [page.url for page in case.pages], "the first URL, then each rel=next target byte for byte"


@pytest.mark.parametrize("case", LINK_CASES, ids=lambda case: case.name)
def test_wrapped_pages_return_the_item_key_items(case: LinkCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    total = len(case.items())
    for page in case.pages:
        wrapped = {FIELD_TOTAL_COUNT: total, FIELD_WORKFLOW_RUNS: list(page.items)}
        fake.route(method=METHOD_GET, url=page.url, replies=[fx.Reply(body=wrapped, headers=page.headers())])

    listed = list(transport.pages(path=case.path, query=dict(case.query), item_key=FIELD_WORKFLOW_RUNS))
    assert listed == case.items(), "the item-key lists of every page, in page order"
    assert fake.urls() == [page.url for page in case.pages]


# ---------------------------------------------------------------------------------------------------------------------
# #28 AC-1.2 — every Link page sends the Accept it is given
# ---------------------------------------------------------------------------------------------------------------------

ACCEPT_FULL = "application/vnd.github.full+json"
COMMENTS_PATH = "/repos/o/r/issues/5/comments"


def test_link_pages_send_the_given_accept(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    assert ACCEPT_FULL != api.transport.ACCEPT_JSON, "a media type other than the transport's default"
    fake.list_route(url=COMMENTS_PATH, items=list(numbered(1, 2)))

    listed = list(transport.pages(path=COMMENTS_PATH, query={"per_page": 1}, accept=ACCEPT_FULL))
    assert listed == list(numbered(1, 2)), "the items of both pages, in page order"
    assert fake.urls() == [
        f"{API}{COMMENTS_PATH}?per_page=1",
        f"{API}{COMMENTS_PATH}?per_page=1&page=2",
    ], "the first page, then its rel=next target"
    sent = [(request.url, request.header(name=HEADER_ACCEPT)) for request in fake.requests]
    assert sent == [(request.url, ACCEPT_FULL) for request in fake.requests], "the given Accept on every page"


# ---------------------------------------------------------------------------------------------------------------------
# #84 AC-3.1 — page_responses: each page's whole response, each rel=next target as given, one page at a time
# ---------------------------------------------------------------------------------------------------------------------

ACCEPT_TEXT_MATCH = "application/vnd.github.text-match+json"
FIELD_INCOMPLETE_RESULTS = "incomplete_results"
FIELD_ITEMS = "items"
#: A response header the host sends in mixed case; ``Response.headers`` names it lower-cased, as ``HEADER_RESOURCE``.
HEADER_RESOURCE_SENT = "X-RateLimit-Resource"
RESOURCE_SEARCH = "search"
SEARCH_PATH = "/search/issues"
SEARCH_URL = f"{API}{SEARCH_PATH}"
SEARCH_TERMS = "flaky repo:o/r is:issue"
#: ``q`` (``SEARCH_TERMS``) and ``per_page`` as ``urlencode`` writes them in the first page's URL.
SEARCH_QUERY_TEXT = "q=flaky+repo%3Ao%2Fr+is%3Aissue&per_page=2"


def _search_page_url(*, page: int) -> str:
    return f"{SEARCH_URL}?{SEARCH_QUERY_TEXT}&page={page}"


SEARCH_CASE = LinkCase(
    name="search-pages",
    path=SEARCH_PATH,
    query=(("q", SEARCH_TERMS), ("per_page", 2)),
    pages=(
        Page(
            url=f"{SEARCH_URL}?{SEARCH_QUERY_TEXT}",
            items=numbered(1, 2),
            link=f'<{_search_page_url(page=2)}>; rel="next"',
        ),
        Page(
            url=_search_page_url(page=2),
            items=numbered(3, 4),
            link=f'<{_search_page_url(page=1)}>; rel="prev", <{_search_page_url(page=3)}>; rel="next"',
        ),
        Page(url=_search_page_url(page=3), items=numbered(5), link=f'<{_search_page_url(page=2)}>; rel="prev"'),
    ),
)


def page_reader(*, transport: Any) -> Any:
    """``transport.page_responses``; while the method is not written, the calling test fails on this assertion."""
    assert callable(getattr(transport, "page_responses", None)), "Transport.page_responses is not written"
    return transport.page_responses


def _route_search_pages(*, fake: Any, case: LinkCase) -> List[Any]:
    """Route each page of ``case`` as a search page and return the replies in page order: the page's items under
    ``items`` beside the ``total_count`` and ``incomplete_results`` that ``Transport.pages`` drops (the last page's
    ``incomplete_results`` true), and a header sent in mixed case beside the page's ``link``."""
    last = len(case.pages) - 1
    replies = [
        fx.Reply(
            body={
                FIELD_TOTAL_COUNT: len(case.items()),
                FIELD_INCOMPLETE_RESULTS: index == last,
                FIELD_ITEMS: list(page.items),
            },
            headers={**page.headers(), HEADER_RESOURCE_SENT: RESOURCE_SEARCH},
        )
        for index, page in enumerate(case.pages)
    ]
    for page, reply in zip(case.pages, replies):
        fake.route(method=METHOD_GET, url=page.url, replies=[reply])
    return replies


@pytest.mark.parametrize("case", LINK_CASES + (SEARCH_CASE,) + REFUSED_CASES, ids=lambda case: case.name)
def test_page_responses_yield_each_whole_page_following_next_as_given(
    case: LinkCase, fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    read = page_reader(transport=transport)
    replies = _route_search_pages(fake=fake, case=case)

    responses = read(path=case.path, query=dict(case.query), api_version=VERSION_NEXT, accept=ACCEPT_TEXT_MATCH)
    received: List[Any] = []
    if case.refused:
        with pytest.raises(api.errors.GitHubAPIError):
            for response in responses:
                received.append(response)
    else:
        received.extend(responses)
    assert all(isinstance(response, api.transport.Response) for response in received), "a Response per page"
    seen = [
        (
            response.status,
            response.url,
            response.body,
            response.json(),
            response.headers.get(HEADER_LINK),
            response.headers.get(HEADER_RESOURCE),
        )
        for response in received
    ]
    assert seen == [
        (200, page.url, reply.encoded(), reply.body, page.link, RESOURCE_SEARCH)
        for page, reply in zip(case.pages, replies)
    ], "every page whole: its status, the URL sent, its bytes and every body field, its headers by lower-cased name"
    assert fake.urls() == [page.url for page in case.pages], "the first URL, then each rel=next target byte for byte"
    sent = [
        (
            request.header(name=HEADER_ACCEPT),
            request.header(name=HEADER_API_VERSION),
            request.header(name=HEADER_AUTHORIZATION),
        )
        for request in fake.requests
    ]
    assert sent == [(ACCEPT_TEXT_MATCH, VERSION_NEXT, BEARER)] * len(case.pages), "the given Accept and API version"


def test_page_responses_send_a_page_only_when_the_previous_one_is_used_up(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    read = page_reader(transport=transport)
    replies = _route_search_pages(fake=fake, case=SEARCH_CASE)
    urls = [page.url for page in SEARCH_CASE.pages]

    responses = iter(
        read(path=SEARCH_PATH, query=dict(SEARCH_CASE.query), api_version=VERSION_DEFAULT, accept=ACCEPT_TEXT_MATCH)
    )
    assert fake.requests == [], "nothing is sent before the first page is asked for"
    for asked, reply in enumerate(replies, start=1):
        response = next(responses)
        assert fake.urls() == urls[:asked], "each page asked for sends one request, its own, and no page beyond it"
        assert response.json() == reply.body, "the page that request answered"
    with pytest.raises(StopIteration):
        next(responses)
    assert fake.urls() == urls, "the last page links no next page, so nothing more is sent"
    assert [request.header(name=HEADER_API_VERSION) for request in fake.requests] == [VERSION_DEFAULT] * len(urls)


def test_page_responses_refuse_an_unsupported_api_version_before_sending(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    read = page_reader(transport=transport)
    _route_search_pages(fake=fake, case=SEARCH_CASE)

    with pytest.raises(ValueError):
        list(
            read(
                path=SEARCH_PATH,
                query=dict(SEARCH_CASE.query),
                api_version=VERSION_UNSUPPORTED,
                accept=ACCEPT_TEXT_MATCH,
            )
        )
    assert fake.requests == [], "an API version outside API_VERSIONS is refused before anything is sent"


# ---------------------------------------------------------------------------------------------------------------------
# AC-2.4 — release assets go to the upload URL
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "expected_query"),
    [
        (None, {FIELD_NAME: [ASSET_NAME]}),
        ("Linux build", {FIELD_NAME: [ASSET_NAME], "label": ["Linux build"]}),
    ],
    ids=["name", "name-and-label"],
)
def test_an_asset_is_uploaded_to_the_upload_url(
    label: Optional[str], expected_query: Dict[str, List[str]], fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    for foreign in (f"{API}/repos/o/r/releases/3/assets{{?name,label}}", "https://uploads.example.com/a{?name,label}"):
        with pytest.raises(api.errors.GitHubAPIError):
            transport.upload(upload_url=foreign, name=ASSET_NAME, data=ASSET_BYTES, media_type=ASSET_MEDIA_TYPE)
    assert fake.requests == [], "an upload_url off UPLOAD_ORIGIN is refused before anything is sent"

    fake.route(method=METHOD_POST, url=UPLOAD_URL, query=expected_query, replies=[fx.Reply(status=201, body={})])
    labelled: Dict[str, str] = {} if label is None else {"label": label}
    transport.upload(
        upload_url=UPLOAD_TEMPLATE, name=ASSET_NAME, data=ASSET_BYTES, media_type=ASSET_MEDIA_TYPE, **labelled
    )
    (request,) = fake.requests
    assert request.method == METHOD_POST
    assert request.url.split("?")[0] == UPLOAD_URL, "the upload_url without its {?name,label} template"
    assert request.query == expected_query
    assert request.body == ASSET_BYTES
    assert request.header(name=HEADER_CONTENT_TYPE) == ASSET_MEDIA_TYPE


# ---------------------------------------------------------------------------------------------------------------------
# #46 AC-1.2, AC-2.2 — a raw body is sent unchanged to its root, and only a root in REST_ROOTS receives one
# ---------------------------------------------------------------------------------------------------------------------

MEDIA_TYPE_OCTET_STREAM = "application/octet-stream"
MEDIA_TYPE_TEXT = "text/plain"
MEDIA_TYPE_HTML = "text/html; charset=utf-8"
MARKDOWN_RAW_PATH = "/markdown/raw"
MARKDOWN_BYTES = b"# Title\r\n\r\nA byte that is not UTF-8: \xff\n"
RENDERED_HTML = b"<h1>Title</h1>\n<p>A byte that is not UTF-8: \xef\xbf\xbd</p>\n"
ASSETS_PATH = "/repos/o/r/releases/3/assets"
RAW_ASSET_BYTES = b"PK\x03\x04\xff\xfe\x00\x80 release asset bytes"
#: Roots outside REST_ROOTS: another host, the API host over http and on another port, and another upload host.
FOREIGN_ROOTS = (
    "https://api.github.com.example.net",
    "http://api.github.com",
    "https://api.github.com:8443",
    "https://uploads.example.com",
)


@dataclass(frozen=True)
class RawCase:
    """A body ``request_raw`` sends as given: its root, path, query, bytes and media type, and the host's answer."""

    name: str
    root: str
    path: str
    query: Tuple[Tuple[str, str], ...]
    data: bytes
    media_type: str
    answer: Any  # a ``fx.Reply``


RAW_CASES = (
    RawCase(
        name="markdown-on-the-api-root",
        root=API,
        path=MARKDOWN_RAW_PATH,
        query=(),
        data=MARKDOWN_BYTES,
        media_type=MEDIA_TYPE_TEXT,
        answer=fx.Reply(body=RENDERED_HTML, headers={HEADER_CONTENT_TYPE: MEDIA_TYPE_HTML}),
    ),
    RawCase(
        name="asset-on-the-upload-origin",
        root=UPLOADS,
        path=ASSETS_PATH,
        query=((FIELD_NAME, ASSET_NAME),),
        data=RAW_ASSET_BYTES,
        media_type=MEDIA_TYPE_OCTET_STREAM,
        answer=fx.Reply(status=201, body={FIELD_ID: 1, FIELD_NAME: ASSET_NAME}),
    ),
)


@pytest.mark.parametrize("case", RAW_CASES, ids=lambda case: case.name)
def test_a_raw_body_is_sent_unchanged_to_its_root(case: RawCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    assert set(api.transport.REST_ROOTS) == {API, UPLOADS}, "the API root and the upload origin, and no other"
    for foreign in FOREIGN_ROOTS:
        with pytest.raises(ValueError):
            transport.request_raw(
                method=METHOD_POST, root=foreign, path=case.path, data=case.data, content_type=case.media_type
            )
    assert fake.requests == [], "a root outside REST_ROOTS is refused before anything is sent"

    fake.route(method=METHOD_POST, url=f"{case.root}{case.path}", query=dict(case.query), replies=[case.answer])
    query = dict(case.query) or None
    response = transport.request_raw(
        method=METHOD_POST, root=case.root, path=case.path, query=query, data=case.data, content_type=case.media_type
    )
    transport.request_raw(
        method=METHOD_POST, root=case.root, path=case.path, query=query, data=None, content_type=case.media_type
    )

    for request in fake.requests:
        assert request.method == METHOD_POST
        assert request.url.split("?")[0] == f"{case.root}{case.path}", "the path under the root as given"
        assert request.query == {name: [value] for name, value in case.query}
        assert request.header(name=HEADER_AUTHORIZATION) == BEARER, "the credential, on that root's origin"
    with_data, without_data = fake.requests
    assert with_data.body == case.data, "the bytes as given"
    assert with_data.header(name=HEADER_CONTENT_TYPE) == case.media_type, "the media type as given"
    assert without_data.body is None, "data=None sends no body"
    assert without_data.header(name=HEADER_CONTENT_TYPE) is None, "data=None sends no Content-Type"
    assert (response.status, response.body) == (case.answer.status, case.answer.encoded()), "the host's answer"


# ---------------------------------------------------------------------------------------------------------------------
# AC-3.1 — a redirect to another origin drops the credential
# ---------------------------------------------------------------------------------------------------------------------

ENTRY_REQUEST = "request"
ENTRY_DOWNLOAD = "download"
STORAGE = "https://productionresultssa1.blob.core.windows.net/actions-results/7/logs.zip?sv=2025-01-05&sig=c2ln"
USERINFO_TARGET = "https://user:pw@api.github.com/repositories/42/actions/runs/7/logs"  # pragma: allowlist secret


@dataclass(frozen=True)
class RedirectCase:
    """A redirect chain from ``GET <API><LOGS_PATH>``: each hop's status and ``location``, and for each redirected
    request whether it carries ``Authorization``. When ``refused``, the transport raises before the last target."""

    name: str
    entry: str
    hops: Tuple[Tuple[int, str], ...]
    keeps: Tuple[bool, ...]
    refused: bool = False


REDIRECT_CASES = (
    RedirectCase(name="another-host-from-request", entry=ENTRY_REQUEST, hops=((302, STORAGE),), keeps=(False,)),
    RedirectCase(name="another-host-from-download", entry=ENTRY_DOWNLOAD, hops=((302, STORAGE),), keeps=(False,)),
    RedirectCase(
        name="back-to-the-api-host",
        entry=ENTRY_DOWNLOAD,
        hops=((302, STORAGE), (302, f"{API}/repositories/42/actions/runs/7/logs")),
        keeps=(False, False),
    ),
    RedirectCase(
        name="same-origin-301",
        entry=ENTRY_REQUEST,
        hops=((301, f"{API}/repositories/42/actions/runs/7/logs"),),
        keeps=(True,),
    ),
    RedirectCase(
        name="same-host-over-http",
        entry=ENTRY_REQUEST,
        hops=((302, "http://api.github.com/repositories/42/actions/runs/7/logs"),),
        keeps=(False,),
    ),
    RedirectCase(
        name="api-host-on-another-port",
        entry=ENTRY_REQUEST,
        hops=((302, "https://api.github.com:8443/repositories/42/actions/runs/7/logs"),),
        keeps=(False,),
    ),
    RedirectCase(
        name="api-host-with-its-default-port",
        entry=ENTRY_REQUEST,
        hops=((302, "https://api.github.com:443/repositories/42/actions/runs/7/logs"),),
        keeps=(True,),
    ),
    RedirectCase(
        name="api-host-with-an-empty-port",
        entry=ENTRY_REQUEST,
        hops=((302, "https://api.github.com:/repositories/42/actions/runs/7/logs"),),
        keeps=(True,),
    ),
    RedirectCase(
        name="userinfo-is-refused",
        entry=ENTRY_REQUEST,
        hops=((302, USERINFO_TARGET),),
        keeps=(),
        refused=True,
    ),
)


def _route_redirect_chain(*, fake: Any, case: RedirectCase) -> None:
    """Route each hop's redirect, then a ``200`` at the last target unless the transport must refuse it."""
    urls = [f"{API}{LOGS_PATH}", *(location for _, location in case.hops)]
    for index, (status, location) in enumerate(case.hops):
        fake.route(method=METHOD_GET, url=urls[index], replies=[fx.redirect(status=status, location=location)])
    if not case.refused:
        fake.route(method=METHOD_GET, url=urls[-1], replies=[fx.Reply(body=LOG_ARCHIVE)])


def _fetch(*, transport: Any, entry: str) -> Any:
    if entry == ENTRY_DOWNLOAD:
        return transport.download(path=LOGS_PATH)
    return transport.request(method=METHOD_GET, path=LOGS_PATH)


@pytest.mark.parametrize("case", REDIRECT_CASES, ids=lambda case: case.name)
def test_a_cross_origin_redirect_drops_the_credential(case: RedirectCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    _route_redirect_chain(fake=fake, case=case)

    if case.refused:
        with pytest.raises(api.errors.GitHubAPIError):
            _fetch(transport=transport, entry=case.entry)
    else:
        _fetch(transport=transport, entry=case.entry)
    reached = case.hops[:-1] if case.refused else case.hops
    assert fake.urls() == [f"{API}{LOGS_PATH}", *(location for _, location in reached)]
    carried = [request.header(name=HEADER_AUTHORIZATION) for request in fake.requests]
    assert carried == [BEARER, *(BEARER if keep else None for keep in case.keeps)]


# ---------------------------------------------------------------------------------------------------------------------
# #46 AC-3.1, AC-3.2, UB-2.2 — a same-origin 307 of a PATCH or DELETE is re-sent once; another origin's is not followed
# ---------------------------------------------------------------------------------------------------------------------

METHOD_PATCH = "PATCH"
METHOD_DELETE = "DELETE"
TEMPORARY_REDIRECT = 307
NO_CONTENT = 204
FIELD_DESCRIPTION = "description"
REPOSITORY_URL = f"{API}{REPO_PATH}"
MOVED_PATH = "/repositories/42"
MOVED_URL = f"{API}{MOVED_PATH}"
MOVED_ON_THE_DEFAULT_PORT = f"{API}:443{MOVED_PATH}"
MOVED_AGAIN_URL = f"{API}/repositories/43"
UPDATE_BODY = {FIELD_DESCRIPTION: "d"}
UPDATED = {FIELD_ID: 42, FIELD_FULL_NAME: "o/r", FIELD_DESCRIPTION: "d"}


@dataclass(frozen=True)
class ResendCase:
    """``method`` on ``REPO_PATH`` (with ``body`` as JSON) answered ``307`` with ``location``; ``target`` is that
    location resolved against the request's URL, where the re-sent request is answered ``status`` with ``answer``."""

    name: str
    method: str
    body: Optional[Dict[str, str]]
    location: str
    target: str
    status: int
    answer: Any


RESEND_CASES = (
    ResendCase(
        name="patch-absolute-location",
        method=METHOD_PATCH,
        body=UPDATE_BODY,
        location=MOVED_URL,
        target=MOVED_URL,
        status=200,
        answer=UPDATED,
    ),
    ResendCase(
        name="patch-relative-location",
        method=METHOD_PATCH,
        body=UPDATE_BODY,
        location=MOVED_PATH,
        target=MOVED_URL,
        status=200,
        answer=UPDATED,
    ),
    ResendCase(
        name="patch-location-with-the-default-port",
        method=METHOD_PATCH,
        body=UPDATE_BODY,
        location=MOVED_ON_THE_DEFAULT_PORT,
        target=MOVED_ON_THE_DEFAULT_PORT,
        status=200,
        answer=UPDATED,
    ),
    ResendCase(
        name="delete-without-a-body",
        method=METHOD_DELETE,
        body=None,
        location=MOVED_URL,
        target=MOVED_URL,
        status=NO_CONTENT,
        answer=None,
    ),
)


def _as_sent(*, request: Any) -> Tuple[str, Optional[bytes], Optional[str], Optional[str]]:
    """What a re-sent request repeats: its method, its body bytes, its ``content-type`` and its ``authorization``."""
    return (
        request.method,
        request.body,
        request.header(name=HEADER_CONTENT_TYPE),
        request.header(name=HEADER_AUTHORIZATION),
    )


@pytest.mark.parametrize("case", RESEND_CASES, ids=lambda case: case.name)
def test_a_same_origin_307_is_re_sent_once(case: ResendCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    redirected = fx.redirect(status=TEMPORARY_REDIRECT, location=case.location)
    fake.route(method=case.method, url=REPO_PATH, replies=[redirected])
    fake.route(method=case.method, url=case.target, replies=[fx.Reply(status=case.status, body=case.answer)])

    response = transport.request(method=case.method, path=REPO_PATH, body=case.body)
    assert fake.urls() == [REPOSITORY_URL, case.target], "the request, then one re-send to the resolved Location"
    first, resent = fake.requests
    assert first.json() == case.body, "the request's own JSON body, or none"
    assert first.header(name=HEADER_AUTHORIZATION) == BEARER
    assert _as_sent(request=resent) == _as_sent(request=first), "the same method, body, content-type and credential"
    assert (response.status, response.json()) == (case.status, case.answer), "the re-sent request's answer"


@pytest.mark.parametrize(
    ("method", "body"), [(METHOD_PATCH, UPDATE_BODY), (METHOD_DELETE, None)], ids=["patch", "delete"]
)
def test_a_second_307_ends_as_an_http_error(
    method: str, body: Optional[Dict[str, str]], fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(method=method, url=REPO_PATH, replies=[fx.redirect(status=TEMPORARY_REDIRECT, location=MOVED_URL)])
    fake.route(method=method, url=MOVED_URL, replies=[fx.redirect(status=TEMPORARY_REDIRECT, location=MOVED_AGAIN_URL)])
    # Reached only by a transport that re-sends a second time.
    fake.route(method=method, url=MOVED_AGAIN_URL, replies=[fx.Reply(body=UPDATED)])

    with pytest.raises(api.errors.GitHubAPIError) as raised:
        transport.request(method=method, path=REPO_PATH, body=body)
    assert raised.value.status_code == TEMPORARY_REDIRECT, "the second 307, as an HTTP error"
    assert fake.urls() == [REPOSITORY_URL, MOVED_URL], "the request and its one re-send; the second 307 is not followed"


FOREIGN_307_LOCATIONS = [
    pytest.param("https://api.github.com.example.net/repositories/42", id="another-host"),
    pytest.param("http://api.github.com/repositories/42", id="the-api-host-over-http"),
    pytest.param("https://api.github.com:8443/repositories/42", id="the-api-host-on-another-port"),
    pytest.param(f"{UPLOADS}/repositories/42", id="the-upload-origin"),
]


# UB-2.2: green before the re-send exists, since urllib refuses every 307 of a PATCH. A re-send that skips the origin
# comparison sends the body and the credential to the routed foreign target, whose 200 then raises nothing.
@pytest.mark.parametrize("location", FOREIGN_307_LOCATIONS)
def test_a_cross_origin_307_is_not_followed(location: str, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(method=METHOD_PATCH, url=REPO_PATH, replies=[fx.redirect(status=TEMPORARY_REDIRECT, location=location)])
    # Reached only by a transport that follows a 307 to another origin.
    fake.route(method=METHOD_PATCH, url=location, replies=[fx.Reply(body=UPDATED)])

    with pytest.raises(api.errors.GitHubAPIError) as raised:
        transport.request(method=METHOD_PATCH, path=REPO_PATH, body=UPDATE_BODY)
    assert raised.value.status_code == TEMPORARY_REDIRECT, "the 307, as an HTTP error"
    assert fake.urls() == [REPOSITORY_URL], "only the original request: nothing is sent to another origin"


# ---------------------------------------------------------------------------------------------------------------------
# AC-3.2, AC-3.3 — rate limits are waited out, then raise naming the limit
# ---------------------------------------------------------------------------------------------------------------------

LIMITED_PATH = "/repos/o/r/issues/1"
RATE_LIMITED = {
    FIELD_MESSAGE: "API rate limit exceeded for user ID 1.",
    FIELD_DOCUMENTATION_URL: "https://docs.github.com/rest/overview/rate-limits-for-the-rest-api",
}


@dataclass
class Limit:
    """A rate-limited answer and the wait, in seconds, it asks for at ``CLOCK``."""

    status: int
    headers: Dict[str, str]
    waited: float

    def reply(self) -> Any:
        return fx.Reply(status=self.status, body=RATE_LIMITED, headers=self.headers)


def _reset_in(*, seconds: int) -> str:
    return str(int(CLOCK) + seconds)


LIMIT_CASES = [
    pytest.param(Limit(status=429, headers={HEADER_RETRY_AFTER: "7"}, waited=7), id="429-retry-after"),
    pytest.param(
        Limit(
            status=403,
            headers={HEADER_REMAINING: "0", HEADER_RESET: _reset_in(seconds=60), HEADER_RESOURCE: "core"},
            waited=60,
        ),
        id="403-remaining-0-until-reset",
    ),
    pytest.param(
        Limit(
            status=403,
            headers={HEADER_RETRY_AFTER: "5", HEADER_REMAINING: "0", HEADER_RESET: _reset_in(seconds=3600)},
            waited=5,
        ),
        id="403-retry-after-before-reset",
    ),
]


@pytest.mark.parametrize("limit", LIMIT_CASES)
def test_a_rate_limit_is_waited_out_and_retried(limit: Limit, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(method=METHOD_GET, url=LIMITED_PATH, replies=[limit.reply(), fx.Reply(body={FIELD_NUMBER: 1})])

    response = transport.request(method=METHOD_GET, path=LIMITED_PATH)
    assert response.json() == {FIELD_NUMBER: 1}, "the retried request's 200 body"
    assert sleep.calls == [limit.waited]
    assert fake.urls() == [f"{API}{LIMITED_PATH}"] * 2


@dataclass
class SpentCase:
    """An always-limited host: the first answer, then the one that repeats, and what the error's message names."""

    name: str
    first: Limit
    then: Limit
    named: str


PRIMARY_LIMIT = Limit(status=403, headers={HEADER_REMAINING: "0", HEADER_RESET: _reset_in(seconds=45)}, waited=45)
RETRY_AFTER_LIMIT = Limit(status=429, headers={HEADER_RETRY_AFTER: "3"}, waited=3)
SPENT_CASES = (
    SpentCase(
        name="the-bucket",
        first=Limit(status=429, headers={HEADER_RETRY_AFTER: "2", HEADER_RESOURCE: "search"}, waited=2),
        then=Limit(
            status=403,
            headers={HEADER_REMAINING: "0", HEADER_RESET: _reset_in(seconds=30), HEADER_RESOURCE: "search"},
            waited=30,
        ),
        named=json.dumps("search"),
    ),
    SpentCase(name="the-retry-after-limit", first=RETRY_AFTER_LIMIT, then=RETRY_AFTER_LIMIT, named="retry-after"),
    SpentCase(name="the-primary-limit", first=PRIMARY_LIMIT, then=PRIMARY_LIMIT, named="primary"),
)


@pytest.mark.parametrize("case", SPENT_CASES, ids=lambda case: case.name)
def test_spent_retries_raise_naming_the_limit(case: SpentCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    retries = api.transport.RATE_LIMIT_MAX_RETRIES
    assert isinstance(retries, int) and retries >= 1, "a bounded, positive number of retries"
    fake.route(method=METHOD_GET, url=LIMITED_PATH, replies=[case.first.reply(), case.then.reply()])

    with pytest.raises(api.errors.GitHubRateLimitError) as raised:
        transport.request(method=METHOD_GET, path=LIMITED_PATH)
    assert isinstance(raised.value, api.errors.GitHubAPIError)
    assert raised.value.status_code == case.then.status, "the last response's status"
    assert case.named in str(raised.value).lower(), f"the message names {case.named}"
    assert len(fake.requests) == retries + 1, "the request, then RATE_LIMIT_MAX_RETRIES retries"
    assert sleep.calls == [case.first.waited] + [case.then.waited] * (retries - 1)


# Trunk run 52575990501: a search 403 whose x-ratelimit-reset the runner's clock had already reached asked for a wait of
# 0 seconds, so the three retries were spent within the same second the limit still held. A wait until the reset lasts
# at least 2, 4 and 8 seconds before the first, second and third retry; a reset later than that is still waited to.
RESET_FLOOR_WAITS = (2, 4, 8)


@dataclass
class ReachedCase:
    """A ``403`` with ``x-ratelimit-remaining: 0`` whose reset is ``reset`` seconds from ``CLOCK``, answered before
    every retry, and the waits the transport sleeps before them."""

    name: str
    reset: int
    waits: Tuple[float, ...]

    def reply(self) -> Any:
        headers = {HEADER_REMAINING: "0", HEADER_RESET: _reset_in(seconds=self.reset), HEADER_RESOURCE: RESOURCE_SEARCH}
        return fx.Reply(status=403, body=RATE_LIMITED, headers=headers)


REACHED_CASES = (
    ReachedCase(name="reset-at-the-clock", reset=0, waits=RESET_FLOOR_WAITS),
    ReachedCase(name="reset-before-the-clock", reset=-5, waits=RESET_FLOOR_WAITS),
    ReachedCase(name="reset-between-the-floors", reset=3, waits=(3, 4, 8)),
)


@pytest.mark.parametrize("case", REACHED_CASES, ids=lambda case: case.name)
def test_a_reached_reset_is_waited_a_growing_floor_before_each_retry(
    case: ReachedCase, fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    retries = api.transport.RATE_LIMIT_MAX_RETRIES
    success = fx.Reply(body={FIELD_NUMBER: 1})
    fake.route(method=METHOD_GET, url=LIMITED_PATH, replies=[case.reply()] * retries + [success])

    response = transport.request(method=METHOD_GET, path=LIMITED_PATH)
    assert response.json() == {FIELD_NUMBER: 1}, "the success after every rate-limited answer"
    assert sleep.calls == list(case.waits), "never 0 seconds: at least 2, 4 and 8, or the reset when later"
    assert fake.urls() == [f"{API}{LIMITED_PATH}"] * (retries + 1)


def test_a_reached_reset_that_still_holds_raises_after_the_floors(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    retries = api.transport.RATE_LIMIT_MAX_RETRIES
    fake.route(method=METHOD_GET, url=LIMITED_PATH, replies=[REACHED_CASES[0].reply()])

    with pytest.raises(api.errors.GitHubRateLimitError) as raised:
        transport.request(method=METHOD_GET, path=LIMITED_PATH)
    assert json.dumps(RESOURCE_SEARCH) in str(raised.value), "the message names the bucket"
    assert len(fake.requests) == retries + 1, "the request, then RATE_LIMIT_MAX_RETRIES retries"
    assert sleep.calls == list(RESET_FLOOR_WAITS), "2, 4 and 8 seconds before the three retries, none after the last"


# ---------------------------------------------------------------------------------------------------------------------
# AC-3.4 — any other error status raises with the documented body
# ---------------------------------------------------------------------------------------------------------------------

ERROR_PATH = "/repos/o/r/issues"
NOT_FOUND = {
    FIELD_MESSAGE: "Not Found",
    FIELD_DOCUMENTATION_URL: "https://docs.github.com/rest/issues/issues#list-repository-issues",
    FIELD_STATUS: "404",
}
VALIDATION_FAILED = {
    FIELD_MESSAGE: "Validation Failed",
    FIELD_ERRORS: [{"resource": "Issue", "code": "missing_field", "field": "title"}],
    FIELD_DOCUMENTATION_URL: "https://docs.github.com/rest/issues/issues#create-an-issue",
    FIELD_STATUS: "422",
}
FORBIDDEN = {
    FIELD_MESSAGE: "Resource not accessible by personal access token",
    FIELD_DOCUMENTATION_URL: "https://docs.github.com/rest/issues/issues#create-an-issue",
    FIELD_STATUS: "403",
}
SERVER_ERROR_PAGE = b"<html><body><h1>Server Error</h1></body></html>"


@dataclass
class ErrorCase:
    """A request, the error status and body the host answers with, and the ``details`` the error must carry."""

    method: str
    status: int
    reply_body: Any
    details: Any
    request_body: Any = field(default=None)


ERROR_CASES = [
    pytest.param(ErrorCase(method=METHOD_GET, status=404, reply_body=NOT_FOUND, details=NOT_FOUND), id="404-basic"),
    pytest.param(
        ErrorCase(
            method=METHOD_POST,
            status=422,
            reply_body=VALIDATION_FAILED,
            details=VALIDATION_FAILED,
            request_body={"body": "no title"},
        ),
        id="422-validation",
    ),
    pytest.param(
        ErrorCase(method=METHOD_GET, status=500, reply_body=SERVER_ERROR_PAGE, details=None), id="500-not-json"
    ),
    pytest.param(
        ErrorCase(method=METHOD_POST, status=403, reply_body=FORBIDDEN, details=FORBIDDEN, request_body={"title": "t"}),
        id="403-without-rate-headers",
    ),
]


@pytest.mark.parametrize("case", ERROR_CASES)
def test_an_error_status_raises_with_the_documented_body(case: ErrorCase, fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(method=case.method, url=ERROR_PATH, replies=[fx.Reply(status=case.status, body=case.reply_body)])

    with pytest.raises(api.errors.GitHubAPIError) as raised:
        transport.request(method=case.method, path=ERROR_PATH, body=case.request_body)
    assert raised.value.status_code == case.status
    assert raised.value.details == case.details, "the parsed error body, None when it is not JSON"
    assert not isinstance(raised.value, api.errors.GitHubRateLimitError)
    assert sleep.calls == [], "no wait"
    assert len(fake.requests) == 1, "no retry"


# A 403/429 whose rate header is not an integer is no limit AC-3.2 waits out: D3 "Failures" routes it to AC-3.4's plain
# GitHubAPIError. Each case would be a limit if its non-integer value were read as 0.
NON_INTEGER_RATE_HEADERS = [
    pytest.param({HEADER_RETRY_AFTER: "Wed, 21 Oct 2026 07:28:00 GMT"}, id="retry-after-http-date"),
    pytest.param({HEADER_REMAINING: "none", HEADER_RESET: _reset_in(seconds=60)}, id="remaining-not-a-number"),
    pytest.param({HEADER_REMAINING: "0", HEADER_RESET: "1800000060.5"}, id="reset-not-an-integer"),
]


@pytest.mark.parametrize("headers", NON_INTEGER_RATE_HEADERS)
@pytest.mark.parametrize("status", [403, 429], ids=["403", "429"])
def test_a_non_integer_rate_limit_header_raises_without_retry(
    status: int, headers: Dict[str, str], fake: Any, sleep: RecordingSleep
) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    reply = fx.Reply(status=status, body=RATE_LIMITED, headers=headers)
    fake.route(method=METHOD_GET, url=LIMITED_PATH, replies=[reply])

    with pytest.raises(api.errors.GitHubAPIError) as raised:
        transport.request(method=METHOD_GET, path=LIMITED_PATH)
    assert type(raised.value) is api.errors.GitHubAPIError, "the plain GitHubAPIError, not GitHubRateLimitError"
    assert raised.value.status_code == status
    assert raised.value.details == RATE_LIMITED, "the parsed error body"
    message = str(raised.value)
    assert message.startswith(f"GitHub API {METHOD_GET} "), "D3: GitHub API <method> <url> failed: HTTP <code>"
    assert message.endswith(f" failed: HTTP {status}"), "D3: GitHub API <method> <url> failed: HTTP <code>"
    assert len(fake.requests) == 1, "no retry"
    assert sleep.calls == [], "no wait"


# ---------------------------------------------------------------------------------------------------------------------
# AC-4.1, AC-4.2, AC-4.3 — GraphQL
# ---------------------------------------------------------------------------------------------------------------------

GRAPHQL_URL = f"{API}/graphql"
REPOSITORY_QUERY = "query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) { id } }"
ISSUES_QUERY = (
    "query($owner: String!, $name: String!, $after: String) { repository(owner: $owner, name: $name) "
    "{ issues(first: 2, after: $after) { nodes { number } pageInfo { hasNextPage endCursor } } } }"
)
REPOSITORY_VARIABLES = {FIELD_OWNER: "o", FIELD_NAME: "r"}


def test_graphql_posts_query_and_variables(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    data = {FIELD_REPOSITORY: {FIELD_ID: "R_kgDOAbc"}}
    fake.route(method=METHOD_POST, url="/graphql", replies=[fx.Reply(body={FIELD_DATA: data})])

    assert transport.graphql(document=REPOSITORY_QUERY, variables=REPOSITORY_VARIABLES) == data
    (request,) = fake.requests
    assert request.method == METHOD_POST
    assert request.url == GRAPHQL_URL
    assert request.json() == {FIELD_QUERY: REPOSITORY_QUERY, FIELD_VARIABLES: REPOSITORY_VARIABLES}


def _connection_page(*, numbers: Tuple[int, ...], has_next: bool, end_cursor: str) -> Dict[str, Any]:
    connection = {
        FIELD_NODES: list(numbered(*numbers)),
        FIELD_PAGE_INFO: {FIELD_HAS_NEXT_PAGE: has_next, FIELD_END_CURSOR: end_cursor},
    }
    return {FIELD_DATA: {FIELD_REPOSITORY: {FIELD_ISSUES: connection}}}


def test_graphql_follows_page_info_cursors(fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    pages = [
        _connection_page(numbers=(1, 2), has_next=True, end_cursor="Y3Vyc29yOjI="),
        _connection_page(numbers=(3,), has_next=True, end_cursor="Y3Vyc29yOjM="),
        _connection_page(numbers=(4, 5), has_next=False, end_cursor="Y3Vyc29yOjU="),
    ]
    fake.route(method=METHOD_POST, url="/graphql", replies=[fx.Reply(body=page) for page in pages])

    nodes = transport.graphql_nodes(
        document=ISSUES_QUERY, variables=REPOSITORY_VARIABLES, connection=(FIELD_REPOSITORY, FIELD_ISSUES)
    )
    assert list(nodes) == list(numbered(1, 2, 3, 4, 5)), "the nodes of every page, in page order"
    sent = [request.json()[FIELD_VARIABLES] for request in fake.requests]
    assert sent == [
        {**REPOSITORY_VARIABLES, FIELD_AFTER: None},
        {**REPOSITORY_VARIABLES, FIELD_AFTER: "Y3Vyc29yOjI="},
        {**REPOSITORY_VARIABLES, FIELD_AFTER: "Y3Vyc29yOjM="},
    ], "after is the previous endCursor, and nothing is sent after hasNextPage: false"
    assert [request.json()[FIELD_QUERY] for request in fake.requests] == [ISSUES_QUERY] * 3


GRAPHQL_ERRORS = [
    {
        "type": "NOT_FOUND",
        "path": [FIELD_REPOSITORY],
        "locations": [{"line": 1, "column": 41}],
        FIELD_MESSAGE: "Could not resolve to a Repository with the name 'o/missing'.",
    }
]


@pytest.mark.parametrize(
    "data",
    [{"viewer": {"login": "octocat"}, FIELD_REPOSITORY: None}, None],
    ids=["errors-with-data", "errors-with-data-null"],
)
def test_graphql_errors_raise_even_with_200(data: Optional[Dict[str, Any]], fake: Any, sleep: RecordingSleep) -> None:
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(
        method=METHOD_POST, url="/graphql", replies=[fx.Reply(body={FIELD_DATA: data, FIELD_ERRORS: GRAPHQL_ERRORS})]
    )

    with pytest.raises(api.errors.GitHubGraphQLResponseError) as raised:
        transport.graphql(document=REPOSITORY_QUERY, variables=REPOSITORY_VARIABLES)
    assert isinstance(raised.value, api.errors.GitHubAPIError)
    assert raised.value.status_code == 200
    assert raised.value.details == GRAPHQL_ERRORS


# ---------------------------------------------------------------------------------------------------------------------
# #161 — a GET, HEAD or PUT answered 502, 503 or 504 is resent at most three times; no other request or answer is
# ---------------------------------------------------------------------------------------------------------------------

METHOD_HEAD = "HEAD"
METHOD_PUT = "PUT"
STATUS_OK = 200
STATUS_FOUND = 302
INTERNAL_SERVER_ERROR = 500
BAD_GATEWAY = 502
SERVICE_UNAVAILABLE = 503
GATEWAY_TIMEOUT = 504
LAST_SERVER_ERROR = 599
#: AC-1: the answers a GET, HEAD or PUT is resent after.
TRANSIENT_STATUSES = (BAD_GATEWAY, SERVICE_UNAVAILABLE, GATEWAY_TIMEOUT)
#: AC-4: every other server error status, each raised on its first answer.
OTHER_SERVER_ERRORS = tuple(
    status for status in range(INTERNAL_SERVER_ERROR, LAST_SERVER_ERROR + 1) if status not in TRANSIENT_STATUSES
)
#: AC-1: the waits before the first, second and third resend; AC-2: a fourth transient answer raises.
TRANSIENT_WAITS = (2, 4, 8)
TRANSIENT_MAX_RETRIES = len(TRANSIENT_WAITS)
REQUESTS_WHEN_SPENT = TRANSIENT_MAX_RETRIES + 1
FIRST_RETRY = 1
SERVER_ERROR_MESSAGE = "Server Error"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_MERGE_METHOD = "merge_method"
READ_PATH = "/repos/o/r/issues/5"
MERGE_PATH = "/repos/o/r/pulls/7/merge"
CLAIM_LABEL_PATH = "/repos/o/r/labels/sff-claim-5"
GRAPHQL_PATH = "/graphql"
REPOSITORY_NODE_ID = "R_kgDOAbc"
REST_ANSWER = {FIELD_NUMBER: 5}
GRAPHQL_DATA = {FIELD_REPOSITORY: {FIELD_ID: REPOSITORY_NODE_ID}}
LOGS_URL = f"{API}{LOGS_PATH}"
STORAGE_HOST = urlsplit(STORAGE).netloc
#: AC-1: a ``Retry-After`` the transport does not read for a 5xx: seconds, zero and an HTTP-date.
RETRY_AFTER_VALUES = (("seconds", "30"), ("zero", "0"), ("http-date", "Wed, 21 Oct 2026 07:28:00 GMT"))


@dataclass(frozen=True)
class Call:
    """One request through the transport: ``method`` on ``path`` with ``body`` sent as JSON, or, when ``graphql``, a
    GraphQL query (a ``POST`` to ``/graphql``)."""

    name: str
    method: str
    path: str
    body: Optional[Dict[str, str]] = None
    graphql: bool = False

    @property
    def url(self) -> str:
        """The request's own URL, never a redirect target's."""
        return f"{API}{self.path}"

    def send(self, *, transport: Any) -> Any:
        """Send the request: ``Transport.graphql`` for a query, else ``Transport.request``."""
        if self.graphql:
            return transport.graphql(document=REPOSITORY_QUERY, variables=REPOSITORY_VARIABLES)
        return transport.request(method=self.method, path=self.path, body=self.body)

    def success(self) -> Any:
        """Its success answer (a ``fx.Reply``): a GraphQL ``data`` object for a query, else a JSON body."""
        return fx.Reply(body={FIELD_DATA: GRAPHQL_DATA} if self.graphql else REST_ANSWER)


GET_CALL = Call(name="get", method=METHOD_GET, path=READ_PATH)
HEAD_CALL = Call(name="head", method=METHOD_HEAD, path=READ_PATH)
PUT_CALL = Call(name="put-with-a-body", method=METHOD_PUT, path=MERGE_PATH, body={FIELD_MERGE_METHOD: "squash"})
POST_CALL = Call(name="rest-post", method=METHOD_POST, path=ISSUES_PATH, body={FIELD_TITLE: "t"})
PATCH_CALL = Call(name="patch", method=METHOD_PATCH, path=READ_PATH, body={FIELD_STATE: "closed"})
DELETE_CALL = Call(name="delete", method=METHOD_DELETE, path=CLAIM_LABEL_PATH)
GRAPHQL_CALL = Call(name="graphql-query", method=METHOD_POST, path=GRAPHQL_PATH, graphql=True)
#: AC-1: the requests a transient answer is resent for; AC-3: the ones it never is.
RESENT_CALLS = (GET_CALL, HEAD_CALL, PUT_CALL)
NEVER_RESENT_CALLS = (POST_CALL, PATCH_CALL, DELETE_CALL, GRAPHQL_CALL)


@dataclass(frozen=True)
class Outcome:
    """How one call through the transport ended: what it returned, or the ``GitHubAPIError`` it raised."""

    returned: Any = None
    raised: Any = None


def _attempt(*, api: Api, call: Callable[[], Any]) -> Outcome:
    """Run ``call``, catching a ``GitHubAPIError`` where the transport raises it, so that a row judges a request that
    was not resent by its assertions, never by an escaping error."""
    try:
        return Outcome(returned=call())
    except api.errors.GitHubAPIError as error:
        return Outcome(raised=error)


def _server_error(*, status: int, headers: Tuple[Tuple[str, str], ...] = ()) -> Any:
    """A server error answer (a ``fx.Reply``): GitHub's ``basic-error`` body for ``status``, with ``headers``."""
    return fx.Reply(status=status, body=_error_body(status=status), headers=dict(headers))


def _error_body(*, status: int) -> Any:
    """GitHub's ``basic-error`` body for ``status``."""
    return fx.error_reply(status=status, message=SERVER_ERROR_MESSAGE).body


def _names_number(*, text: str, number: int) -> bool:
    """Whether ``text`` names ``number`` as a number of its own, not as the digits of a longer one."""
    return re.search(pattern=rf"(?<!\d){number}(?!\d)", string=text) is not None


def _assert_names(*, api: Api, message: str, method: str, url: str, numbers: Tuple[int, ...]) -> None:
    """``message`` names ``method``, ``url`` as the transport's messages render it, and each of ``numbers`` outside that
    URL; it is judged on those facts alone, never on its wording."""
    rendered = api.transport.render_url(url=url)
    assert rendered in message, f"the message names {rendered}: {message}"
    rest = message.replace(rendered, "")
    assert re.search(pattern=rf"\b{method}\b", string=rest), f"the message names {method}: {message}"
    for number in numbers:
        assert _names_number(text=rest, number=number), f"the message names {number}: {message}"


def _warnings(*, caplog: pytest.LogCaptureFixture) -> List[str]:
    """The message of every WARNING record captured."""
    return [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]


def _assert_no_token(*, outcome: Outcome, caplog: pytest.LogCaptureFixture) -> None:
    """UB-3: the token, and so the ``Authorization`` value carrying it, is in no raised message and no log record."""
    raised = "" if outcome.raised is None else str(outcome.raised)
    assert TOKEN not in raised, "the raised message carries no token"
    carrying = [record.getMessage() for record in caplog.records if TOKEN in record.getMessage()]
    assert carrying == [], "no log record carries the token"
    assert TOKEN not in caplog.text, "no captured log line carries the token"


def _as_repeated(*, request: Any) -> Tuple[str, str, Optional[bytes], Dict[str, str]]:
    """What a resend repeats: the method, the URL, the body's bytes and every header, the credential among them."""
    return (request.method, request.url, request.body, request.headers)


def _assert_raised_on_the_first_answer(
    *, api: Api, outcome: Outcome, fake: Any, sleep: RecordingSleep, call: Call, answer: Any
) -> None:
    """``call`` was sent once, nothing was waited for, and ``answer`` (a ``fx.Reply``) raised as today."""
    assert fake.urls() == [call.url], "sent once: a request answered so is never resent"
    assert sleep.calls == [], "no wait"
    assert type(outcome.raised) is api.errors.GitHubAPIError, "the plain GitHubAPIError, on the first answer"
    assert outcome.raised.status_code == answer.status, "the answer's status"
    assert outcome.raised.details == answer.body, "the parsed error body"


# AC-1, AC-5, UB-3 -----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class TransientCase:
    """``call`` answered each of ``statuses`` in turn, every one of those answers carrying ``headers``, then its
    success."""

    name: str
    call: Call
    statuses: Tuple[int, ...]
    headers: Tuple[Tuple[str, str], ...] = ()


TRANSIENT_SEQUENCES = (
    ("three-502s", (BAD_GATEWAY,) * TRANSIENT_MAX_RETRIES),
    ("three-503s", (SERVICE_UNAVAILABLE,) * TRANSIENT_MAX_RETRIES),
    ("three-504s", (GATEWAY_TIMEOUT,) * TRANSIENT_MAX_RETRIES),
    ("502-503-504", TRANSIENT_STATUSES),
)
TRANSIENT_CASES = tuple(
    TransientCase(name=f"{call.name}-{label}", call=call, statuses=statuses)
    for call in RESENT_CALLS
    for label, statuses in TRANSIENT_SEQUENCES
) + tuple(
    TransientCase(
        name=f"get-503-with-retry-after-{label}",
        call=GET_CALL,
        statuses=(SERVICE_UNAVAILABLE,),
        headers=((HEADER_RETRY_AFTER, value),),
    )
    for label, value in RETRY_AFTER_VALUES
)


@pytest.mark.parametrize("case", TRANSIENT_CASES, ids=lambda case: case.name)
def test_a_get_head_or_put_answered_502_503_or_504_is_resent(
    case: TransientCase, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    success = case.call.success()
    answers = [_server_error(status=status, headers=case.headers) for status in case.statuses]
    fake.route(method=case.call.method, url=case.call.path, replies=[*answers, success])

    outcome = _attempt(api=api, call=lambda: case.call.send(transport=transport))
    resends = len(case.statuses)
    assert outcome.raised is None, f"the success after {resends} resends, not: {outcome.raised}"
    assert (outcome.returned.status, outcome.returned.body) == (STATUS_OK, success.encoded()), "the success"
    assert sleep.calls == list(TRANSIENT_WAITS[:resends]), "2, 4 and 8 seconds, whatever Retry-After the answer says"
    first = fake.requests[0]
    assert (first.url, first.json(), first.header(name=HEADER_AUTHORIZATION)) == (case.call.url, case.call.body, BEARER)
    repeated = [_as_repeated(request=request) for request in fake.requests]
    assert repeated == [_as_repeated(request=first)] * (resends + 1), "each resend: method, URL, body, every header"
    warnings = _warnings(caplog=caplog)
    assert len(warnings) == resends, f"one WARNING per resend: {warnings}"
    for retry, (message, status) in enumerate(zip(warnings, case.statuses), start=FIRST_RETRY):
        _assert_names(api=api, message=message, method=case.call.method, url=case.call.url, numbers=(status, retry))
    _assert_no_token(outcome=outcome, caplog=caplog)


# AC-2, UB-3, UB-4 -----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SpentTransientCase:
    """``call`` answered the four ``statuses`` in turn, the last one with ``last_body``, then a success only a
    transport resending a fourth time reaches; ``details`` is what the raised error carries."""

    name: str
    call: Call
    statuses: Tuple[int, ...]
    last_body: Any
    details: Any


SPENT_TRANSIENT_CASES = (
    SpentTransientCase(
        name="get-ends-on-a-json-error-body",
        call=GET_CALL,
        statuses=(SERVICE_UNAVAILABLE, BAD_GATEWAY, GATEWAY_TIMEOUT, BAD_GATEWAY),
        last_body=_error_body(status=BAD_GATEWAY),
        details=_error_body(status=BAD_GATEWAY),
    ),
    SpentTransientCase(
        name="put-ends-on-an-error-page",
        call=PUT_CALL,
        statuses=(BAD_GATEWAY, GATEWAY_TIMEOUT, SERVICE_UNAVAILABLE, GATEWAY_TIMEOUT),
        last_body=SERVER_ERROR_PAGE,
        details=None,
    ),
    SpentTransientCase(
        name="head-four-503s",
        call=HEAD_CALL,
        statuses=(SERVICE_UNAVAILABLE,) * REQUESTS_WHEN_SPENT,
        last_body=_error_body(status=SERVICE_UNAVAILABLE),
        details=_error_body(status=SERVICE_UNAVAILABLE),
    ),
)


@pytest.mark.parametrize("case", SPENT_TRANSIENT_CASES, ids=lambda case: case.name)
def test_a_fourth_502_503_or_504_raises_naming_the_requests_sent(
    case: SpentTransientCase, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    assert len(case.statuses) == REQUESTS_WHEN_SPENT, "the request and three resends, each answered transiently"
    *earlier, last = case.statuses
    answers = [_server_error(status=status) for status in earlier]
    answers.append(fx.Reply(status=last, body=case.last_body))
    # Reached only by a transport that resends a fourth time.
    answers.append(case.call.success())
    fake.route(method=case.call.method, url=case.call.path, replies=answers)

    outcome = _attempt(api=api, call=lambda: case.call.send(transport=transport))
    assert fake.urls() == [case.call.url] * REQUESTS_WHEN_SPENT, "the request, then three resends, and no fourth"
    assert sleep.calls == list(TRANSIENT_WAITS), "2, 4 and 8 seconds before the three resends, none after the fourth"
    assert type(outcome.raised) is api.errors.GitHubAPIError, "the plain GitHubAPIError, not GitHubRateLimitError"
    assert outcome.raised.status_code == last, "the last answer's status"
    assert outcome.raised.details == case.details, "UB-4: the parsed error body, None when it is not JSON"
    _assert_names(
        api=api,
        message=str(outcome.raised),
        method=case.call.method,
        url=case.call.url,
        numbers=(last, REQUESTS_WHEN_SPENT),
    )
    _assert_no_token(outcome=outcome, caplog=caplog)


#: AC-2, AC-6: a rate-limited answer before the four transient ones is one request more, and spends no 5xx resend.
REQUESTS_WHEN_SPENT_AFTER_A_LIMIT = REQUESTS_WHEN_SPENT + 1


@pytest.mark.parametrize("limit", LIMIT_CASES)
def test_a_fourth_502_after_a_rate_limit_raises_naming_every_request_sent(
    limit: Limit, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    transients = [_server_error(status=BAD_GATEWAY) for _ in range(REQUESTS_WHEN_SPENT)]
    # Reached only by a transport that resends after the fourth 502.
    fake.route(method=METHOD_GET, url=GET_CALL.path, replies=[limit.reply(), *transients, GET_CALL.success()])

    outcome = _attempt(api=api, call=lambda: GET_CALL.send(transport=transport))
    sent = REQUESTS_WHEN_SPENT_AFTER_A_LIMIT
    assert fake.urls() == [GET_CALL.url] * sent, "the rate-limited request, then four 502s, and no resend after them"
    assert sleep.calls == [limit.waited, *TRANSIENT_WAITS], "the limit's wait, then 2, 4 and 8 seconds before the 502s"
    assert type(outcome.raised) is api.errors.GitHubAPIError, "the plain GitHubAPIError, not GitHubRateLimitError"
    assert outcome.raised.status_code == BAD_GATEWAY, "the last answer's status"
    assert outcome.raised.details == _error_body(status=BAD_GATEWAY), "UB-4: the parsed error body"
    _assert_names(
        api=api, message=str(outcome.raised), method=METHOD_GET, url=GET_CALL.url, numbers=(BAD_GATEWAY, sent)
    )
    _assert_no_token(outcome=outcome, caplog=caplog)


# AC-3, UB-3 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("status", TRANSIENT_STATUSES, ids=[str(status) for status in TRANSIENT_STATUSES])
@pytest.mark.parametrize("call", NEVER_RESENT_CALLS, ids=lambda call: call.name)
def test_a_post_patch_delete_or_graphql_answered_502_503_or_504_is_not_resent(
    call: Call, status: int, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    answer = _server_error(status=status)
    # The success is reached only by a transport that resends the request.
    fake.route(method=call.method, url=call.path, replies=[answer, call.success()])

    outcome = _attempt(api=api, call=lambda: call.send(transport=transport))
    _assert_raised_on_the_first_answer(api=api, outcome=outcome, fake=fake, sleep=sleep, call=call, answer=answer)
    _assert_no_token(outcome=outcome, caplog=caplog)


# AC-4, UB-3 -----------------------------------------------------------------------------------------------------------

OTHER_SERVER_ERROR_CASES = [
    pytest.param(GET_CALL, status, id=f"{GET_CALL.name}-{status}") for status in OTHER_SERVER_ERRORS
] + [
    pytest.param(call, INTERNAL_SERVER_ERROR, id=f"{call.name}-{INTERNAL_SERVER_ERROR}")
    for call in (HEAD_CALL, PUT_CALL, DELETE_CALL, POST_CALL, PATCH_CALL)
]


@pytest.mark.parametrize(("call", "status"), OTHER_SERVER_ERROR_CASES)
def test_a_server_error_other_than_502_503_504_is_not_resent(
    call: Call, status: int, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    answer = _server_error(status=status)
    # The success is reached only by a transport that resends the request.
    fake.route(method=call.method, url=call.path, replies=[answer, call.success()])

    outcome = _attempt(api=api, call=lambda: call.send(transport=transport))
    _assert_raised_on_the_first_answer(api=api, outcome=outcome, fake=fake, sleep=sleep, call=call, answer=answer)
    _assert_no_token(outcome=outcome, caplog=caplog)


# AC-6, UB-1, UB-3 -----------------------------------------------------------------------------------------------------

KIND_LIMIT = "rate-limit"
KIND_TRANSIENT = "502"
MIX_LIMIT = Limit(status=429, headers={HEADER_RETRY_AFTER: "7"}, waited=7)


@dataclass(frozen=True)
class MixCase:
    """A GET answered ``RATE_LIMIT_MAX_RETRIES`` rate limits and three 502s before its success: ``first`` is the kind
    answered first, and the two kinds alternate when ``alternate``, else each comes as one run."""

    name: str
    first: str
    alternate: bool

    def kinds(self, *, limits: int) -> List[str]:
        """The kind of each answer before the success, in order."""
        second = KIND_TRANSIENT if self.first == KIND_LIMIT else KIND_LIMIT
        remaining = {KIND_LIMIT: limits, KIND_TRANSIENT: TRANSIENT_MAX_RETRIES}
        if not self.alternate:
            return [self.first] * remaining[self.first] + [second] * remaining[second]
        kinds: List[str] = []
        while any(remaining.values()):
            for kind in (self.first, second):
                if remaining[kind]:
                    kinds.append(kind)
                    remaining[kind] -= 1
        return kinds


MIX_CASES = (
    MixCase(name="alternating-rate-limit-first", first=KIND_LIMIT, alternate=True),
    MixCase(name="alternating-502-first", first=KIND_TRANSIENT, alternate=True),
    MixCase(name="rate-limits-then-502s", first=KIND_LIMIT, alternate=False),
    MixCase(name="502s-then-rate-limits", first=KIND_TRANSIENT, alternate=False),
)


@pytest.mark.parametrize("case", MIX_CASES, ids=lambda case: case.name)
def test_rate_limits_and_502s_are_counted_apart(
    case: MixCase, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    kinds = case.kinds(limits=api.transport.RATE_LIMIT_MAX_RETRIES)
    answers = [MIX_LIMIT.reply() if kind == KIND_LIMIT else _server_error(status=BAD_GATEWAY) for kind in kinds]
    success = GET_CALL.success()
    fake.route(method=METHOD_GET, url=GET_CALL.path, replies=[*answers, success])

    outcome = _attempt(api=api, call=lambda: GET_CALL.send(transport=transport))
    assert outcome.raised is None, f"the success after every rate limit and every 502, not: {outcome.raised}"
    assert outcome.returned.json() == success.body, "the success"
    transient_waits = iter(TRANSIENT_WAITS)
    waits = [MIX_LIMIT.waited if kind == KIND_LIMIT else next(transient_waits) for kind in kinds]
    assert sleep.calls == waits, "each rate limit waited as today, each 502 by its own count: 2, 4, 8"
    assert fake.urls() == [GET_CALL.url] * (len(kinds) + 1), "every answer but the success resent once"
    _assert_no_token(outcome=outcome, caplog=caplog)


def _limits_spent_between_502s(*, limits: int) -> List[str]:
    """The kinds of ``limits`` rate limits with a 502 between each of the last ones, as many as the three 5xx resends
    allow (one more would spend them), so that the last limit comes right after a 502."""
    between = min(limits - 1, TRANSIENT_MAX_RETRIES)
    return [KIND_LIMIT] * (limits - between) + [KIND_TRANSIENT, KIND_LIMIT] * between


@pytest.mark.parametrize("limit", LIMIT_CASES)
def test_a_rate_limit_past_its_retries_raises_whatever_502s_came_between(
    limit: Limit, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    kinds = _limits_spent_between_502s(limits=api.transport.RATE_LIMIT_MAX_RETRIES + 1)
    assert KIND_TRANSIENT in kinds, f"a 502 between the rate limits: {kinds}"
    answers = [limit.reply() if kind == KIND_LIMIT else _server_error(status=BAD_GATEWAY) for kind in kinds]
    # Reached only by a transport that resends after the last rate limit, as one whose 502 reset the limit count does.
    fake.route(method=METHOD_GET, url=GET_CALL.path, replies=[*answers, GET_CALL.success()])

    outcome = _attempt(api=api, call=lambda: GET_CALL.send(transport=transport))
    assert fake.urls() == [GET_CALL.url] * len(kinds), "no resend after the last limit: no 502 resets the limit count"
    transient_waits = iter(TRANSIENT_WAITS)
    waits = [limit.waited if kind == KIND_LIMIT else next(transient_waits) for kind in kinds[:-1]]
    assert sleep.calls == waits, "each limit but the last waited as today, each 502 by its own count: 2, 4, 8"
    assert type(outcome.raised) is api.errors.GitHubRateLimitError, f"UB-1: the limit's error, not: {outcome.raised!r}"
    assert outcome.raised.status_code == limit.status, "the last answer's status"
    assert outcome.raised.details == RATE_LIMITED, "the parsed error body"
    _assert_no_token(outcome=outcome, caplog=caplog)


# AC-5, UB-3, UB-5 -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("entry", [ENTRY_REQUEST, ENTRY_DOWNLOAD], ids=["from-request", "from-download"])
def test_a_get_whose_storage_redirect_answers_503_is_resent_without_the_credential_there(
    entry: str, fake: Any, sleep: RecordingSleep, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    fake.route(method=METHOD_GET, url=LOGS_PATH, replies=[fx.redirect(status=STATUS_FOUND, location=STORAGE)])
    # Answers only a request that carries no credential; one that carries it is unrouted and fails the test.
    fake.uncredentialed_route(
        method=METHOD_GET, url=STORAGE, replies=[_server_error(status=SERVICE_UNAVAILABLE), fx.Reply(body=LOG_ARCHIVE)]
    )

    outcome = _attempt(api=api, call=lambda: _fetch(transport=transport, entry=entry))
    assert outcome.raised is None, f"the archive after one resend, not: {outcome.raised}"
    received = outcome.returned if entry == ENTRY_DOWNLOAD else outcome.returned.body
    assert received == LOG_ARCHIVE, "the storage host's answer to the resend"
    assert fake.urls() == [LOGS_URL, STORAGE] * 2, "the request and its redirect, then both once more"
    carried = [request.header(name=HEADER_AUTHORIZATION) for request in fake.requests]
    assert carried == [BEARER, None] * 2, "the credential on the API host only, on the resend too"
    assert sleep.calls == [TRANSIENT_WAITS[0]], "one wait before the one resend"
    warnings = _warnings(caplog=caplog)
    assert len(warnings) == 1, f"one WARNING for the one resend: {warnings}"
    _assert_names(
        api=api, message=warnings[0], method=METHOD_GET, url=LOGS_URL, numbers=(SERVICE_UNAVAILABLE, FIRST_RETRY)
    )
    naming_storage = [message for message in caplog.messages if STORAGE_HOST in message]
    assert naming_storage == [], "no log record names the redirect target, whose query carries a storage signature"
    _assert_no_token(outcome=outcome, caplog=caplog)


# UB-6, UB-3 -----------------------------------------------------------------------------------------------------------


class FirstConnectionFails:
    """Stands in for ``FakeGitHub.answer``: the first request is recorded and fails as urllib's ``do_open`` fails a
    request that gets no HTTP answer (a ``URLError`` around the ``OSError``); every later one is answered from the
    host's routes, so a transport that resends gets the success and the row fails on its assertions."""

    def __init__(self, *, host: Any, failure: OSError) -> None:
        self._host = host
        self._answer = host.answer
        self._failure = failure
        self._failed = False

    def __call__(self, *, request: urllib.request.Request) -> Any:
        if self._failed:
            return self._answer(request=request)
        self._failed = True
        self._host.requests.append(fx.RecordedRequest.of(request=request))
        raise URLError(reason=self._failure)


# The OSError classes take their message positionally only.
CONNECTION_FAILURES = [
    pytest.param(ConnectionRefusedError("Connection refused"), id="refused"),
    pytest.param(TimeoutError("timed out"), id="timed-out"),
    pytest.param(socket.gaierror("getaddrinfo failed"), id="host-not-resolved"),
]


@pytest.mark.parametrize("failure", CONNECTION_FAILURES)
def test_a_get_that_gets_no_answer_raises_without_a_resend(
    failure: OSError,
    fake: Any,
    sleep: RecordingSleep,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(level=logging.DEBUG)
    api = load_api()
    transport = make_transport(api=api, sleep=sleep)
    # Reached only by a transport that resends after a request that got no answer.
    fake.route(method=METHOD_GET, url=GET_CALL.path, replies=[GET_CALL.success()])
    monkeypatch.setattr(target=fake, name="answer", value=FirstConnectionFails(host=fake, failure=failure))

    outcome = _attempt(api=api, call=lambda: GET_CALL.send(transport=transport))
    assert fake.urls() == [GET_CALL.url], "sent once: a request that got no answer is not resent"
    assert sleep.calls == [], "no wait"
    assert type(outcome.raised) is api.errors.GitHubAPIError, "the plain GitHubAPIError, at the first failure"
    assert outcome.raised.status_code is None, "no answer, so no status"
    _assert_no_token(outcome=outcome, caplog=caplog)
