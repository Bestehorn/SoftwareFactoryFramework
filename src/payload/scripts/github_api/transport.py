"""The GitHub wrapper's one request path: REST and GraphQL over a credential-stripping urllib opener.

``Transport`` sends every request through ``_send``, which refuses a URL off the origin the credential belongs to,
sets the headers ``conventions.md`` "Headers, media types and API versions" requires, waits out a rate limit a bounded
number of times, resends a ``GET``, ``HEAD`` or ``PUT`` (idempotent, RFC 9110 section 9.2.2) answered ``502``, ``503``
or ``504`` (a gateway's or a temporary failure, RFC 9110 sections 15.6.3 to 15.6.5) at most ``TRANSIENT_MAX_RETRIES``
times after the waits of ``TRANSIENT_BACKOFF_SECONDS``, counted apart from the rate-limit retries, and turns every
failure into a ``GitHubAPIError``. A ``POST``, ``PATCH`` or ``DELETE`` (GraphQL included) and every other status raise
on their first answer. ``request`` sends a JSON body to ``API_ROOT``;
``request_raw`` sends a body that is not JSON, its bytes unchanged under the given ``Content-Type``, to a root of
``REST_ROOTS`` (``API_ROOT`` or ``UPLOAD_ORIGIN``), and refuses any other root with ``ValueError`` before anything is
sent. ``CredentialStrippingRedirectHandler`` follows a redirect and drops ``Authorization`` when the target is on
another origin (``origin``: scheme, host and port, parsed as urllib connects with them), so a storage host never
receives the token. A ``307`` answering a ``PATCH`` or ``DELETE`` (``RESENT_METHODS``), which urllib refuses, is re-sent
once with the same method, body, ``Content-Type`` and credential when its ``Location`` is on the request's own origin;
a ``307`` to another origin, or one answering the re-sent request (a ``ResentRequest``), ends as an HTTP error. Waiting
is the injected ``sleep`` and time the injected ``clock``, so a test waits for nothing.

Every value a response supplied that a message or a log line names (a URL, a bucket, a GraphQL error message) is
rendered with ``json.dumps``, and every URL a message names has its userinfo replaced first, so no credential and no
control character reaches stderr. The token itself is never logged.
"""

from __future__ import annotations

import http.client
import json
import logging
import re
import time
import urllib.request
from dataclasses import dataclass
from typing import IO, Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

from github_api.errors import GitHubAPIError, GitHubGraphQLResponseError, GitHubRateLimitError

API_ROOT = "https://api.github.com"
GRAPHQL_URL = f"{API_ROOT}/graphql"
UPLOAD_ORIGIN = "https://uploads.github.com"  # conventions.md "Hosts and base URLs": the one other origin
#: The roots a REST record's path is sent under; ``request_raw`` refuses any other.
REST_ROOTS = (API_ROOT, UPLOAD_ORIGIN)
ACCEPT_JSON = "application/vnd.github+json"
CONTENT_TYPE_JSON = "application/json"
#: The media types of the two bodies that are not JSON (``conventions.md`` "Request encoding").
CONTENT_TYPE_OCTET_STREAM = "application/octet-stream"
CONTENT_TYPE_TEXT = "text/plain"
USER_AGENT = "software-factory-github-wrapper/1.0"
API_VERSION_DEFAULT = "2022-11-28"
API_VERSION_NEXT = "2026-03-10"
API_VERSIONS = (API_VERSION_DEFAULT, API_VERSION_NEXT)

HEADER_ACCEPT = "Accept"
HEADER_AUTHORIZATION = "Authorization"
HEADER_USER_AGENT = "User-Agent"
HEADER_API_VERSION = "X-GitHub-Api-Version"
HEADER_CONTENT_TYPE = "Content-Type"
#: The only credential header the transport sets; a cross-origin redirect removes each of them.
CREDENTIAL_HEADERS = (HEADER_AUTHORIZATION,)

# Response headers, read case-insensitively (``Response.headers`` lower-cases their names).
HEADER_LINK = "link"
HEADER_RETRY_AFTER = "retry-after"
HEADER_RATE_REMAINING = "x-ratelimit-remaining"
HEADER_RATE_RESET = "x-ratelimit-reset"
HEADER_RATE_RESOURCE = "x-ratelimit-resource"

RATE_LIMIT_STATUSES = frozenset({403, 429})
#: The least seconds a wait until ``x-ratelimit-reset`` lasts before the first, second and third retry
#: (``conventions.md`` "When limited": back off exponentially if it keeps happening). The reset is a second on the
#: host's clock: a limit answered at or after it by this machine's clock still held there, and asked for no wait.
RATE_LIMIT_RESET_FLOOR_SECONDS = (2, 4, 8)
RATE_LIMIT_MAX_RETRIES = len(RATE_LIMIT_RESET_FLOOR_SECONDS)
LIMIT_RETRY_AFTER = "the retry-after limit"
LIMIT_PRIMARY = "the primary rate limit"

FIELD_QUERY = "query"
FIELD_VARIABLES = "variables"
FIELD_DATA = "data"
FIELD_ERRORS = "errors"
FIELD_MESSAGE = "message"
FIELD_NODES = "nodes"
FIELD_PAGE_INFO = "pageInfo"
FIELD_HAS_NEXT_PAGE = "hasNextPage"
FIELD_END_CURSOR = "endCursor"
FIELD_AFTER = "after"

QUERY_NAME = "name"
QUERY_LABEL = "label"

METHOD_GET = "GET"
METHOD_HEAD = "HEAD"
METHOD_PUT = "PUT"
METHOD_POST = "POST"
METHOD_PATCH = "PATCH"
METHOD_DELETE = "DELETE"
#: RFC 9110 sections 15.6.3 to 15.6.5: a bad gateway, an unavailable service, a gateway timeout; a ``500`` is not one.
TRANSIENT_STATUSES = frozenset({502, 503, 504})
#: RFC 9110 section 9.2.2: the idempotent methods resent after a transient status; a ``DELETE`` is not (a label deleted
#: by name could be one created after the lost answer).
TRANSIENT_RETRIED_METHODS = frozenset({METHOD_GET, METHOD_HEAD, METHOD_PUT})
#: The seconds waited before the first, second and third resend; ``Retry-After`` is not read for a transient status.
TRANSIENT_BACKOFF_SECONDS = (2, 4, 8)
TRANSIENT_MAX_RETRIES = len(TRANSIENT_BACKOFF_SECONDS)
#: ``conventions.md`` "Downloads and redirects": the ``307`` that ``PATCH``/``DELETE /repos/{owner}/{repo}`` declare.
STATUS_TEMPORARY_REDIRECT = 307
#: The methods whose same-origin ``307`` is re-sent once; urllib follows a ``307`` of ``GET`` and ``HEAD`` only.
RESENT_METHODS = frozenset({METHOD_PATCH, METHOD_DELETE})
PATH_ROOT = "/"
PATH_PROTOCOL_RELATIVE = "//"
URI_TEMPLATE_START = "{"
ENCODING = "utf-8"
#: A ``link`` entry; ``rel`` may list several space-separated values, and a comma inside ``<...>`` splits nothing.
LINK_PATTERN = re.compile(r'<([^>]*)>\s*;\s*rel="([^"]*)"')
LINK_REL_NEXT = "next"
#: The authority of a URL as urllib's ``_splithost`` cuts it: after ``//``, up to the first ``/``, ``?`` or ``#``.
AUTHORITY_PATTERN = re.compile(r"//([^/?#]*)")
USERINFO_SEPARATOR = "@"
USERINFO_REDACTED = "***"
PORT_SEPARATOR = ":"
IPV6_CLOSE = "]"
IPV6_OPEN = "["
#: The port ``http.client`` connects to when a URL names none (``HTTPConnection.default_port``).
DEFAULT_PORTS = {"http": http.client.HTTP_PORT, "https": http.client.HTTPS_PORT}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Origin:
    """Where a request connects: the lower-cased scheme and host, and the port (the scheme's default when none)."""

    scheme: str
    host: str
    port: Optional[int]


@dataclass(frozen=True)
class Response:
    """One successful response: its status, its headers with lower-cased names, its body, and the URL it was sent to
    (never the redirect target, whose query may carry a storage signature)."""

    status: int
    headers: Dict[str, str]
    body: bytes
    url: str

    def json(self) -> Any:
        """The body parsed as JSON; ``None`` for an empty body, as the fork; ``GitHubAPIError`` when it is not JSON."""
        if not self.body:
            return None
        try:
            return json.loads(self.body.decode(ENCODING))
        except ValueError as error:
            raise GitHubAPIError(
                message=f"GitHub API {render_url(url=self.url)} returned a body that is not JSON",
                status_code=self.status,
            ) from error


@dataclass(frozen=True)
class _RateLimit:
    """A rate-limited answer the transport can wait out: the seconds to wait, the limit's name for a message, and
    whether the wait runs until ``x-ratelimit-reset``, which ``RATE_LIMIT_RESET_FLOOR_SECONDS`` bounds from below."""

    seconds: float
    name: str
    until_reset: bool = False


@dataclass
class _Retries:
    """The resends one request has used, counted apart: after a rate limit, and after a ``TRANSIENT_STATUSES``
    answer; neither kind uses or resets the other's count."""

    rate_limit: int = 0
    transient: int = 0

    @property
    def sent(self) -> int:
        """The requests the call has sent: the first one, then every resend of either kind."""
        return 1 + self.rate_limit + self.transient


@dataclass(frozen=True)
class _ConnectionPage:
    """One page of a GraphQL connection: its nodes, whether another page follows, and the cursor that asks for it."""

    nodes: List[Any]
    has_next: bool
    end_cursor: Optional[str]


def render_url(*, url: str) -> str:
    """``url`` as a message names it: any userinfo replaced by ``***``, then quoted with ``json.dumps``."""
    match = AUTHORITY_PATTERN.search(url)
    if match is not None and USERINFO_SEPARATOR in match.group(1):
        host = match.group(1).rpartition(USERINFO_SEPARATOR)[2]
        url = f"{url[: match.start(1)]}{USERINFO_REDACTED}{USERINFO_SEPARATOR}{host}{url[match.end(1) :]}"
    return json.dumps(url)


def _split_port(*, authority: str, url: str) -> Tuple[str, Optional[int]]:
    """The host and port of ``authority``, split as ``http.client.HTTPConnection._get_hostport`` splits them: at the
    last ``:`` outside ``[...]``, an empty port counting as none, IPv6 brackets removed; a port that is not an integer
    raises ``GitHubAPIError`` naming ``url``."""
    colon = authority.rfind(PORT_SEPARATOR)
    if colon <= authority.rfind(IPV6_CLOSE):
        host, port_text = authority, ""
    else:
        host, port_text = authority[:colon], authority[colon + 1 :]
    if host.startswith(IPV6_OPEN) and host.endswith(IPV6_CLOSE):
        host = host[1:-1]
    if not port_text:
        return host, None
    try:
        return host, int(port_text)
    except ValueError:
        raise GitHubAPIError(message=f"Refusing {render_url(url=url)}: its port is not a number") from None


def origin(url: str) -> Origin:
    """The origin of ``url`` from the scheme and authority urllib's ``AbstractHTTPHandler.do_open`` connects with.

    A URL carrying userinfo has it in the host, so it never matches the API's origin; one whose port is not an integer
    (which the ``:`` of a ``user:password@`` part also yields) raises ``GitHubAPIError``.
    """
    try:
        request = urllib.request.Request(url=url)
    except ValueError:
        raise GitHubAPIError(message=f"Refusing {render_url(url=url)}: it is not an absolute URL") from None
    scheme = request.type.lower()
    host, port = _split_port(authority=request.host, url=url)
    return Origin(scheme=scheme, host=host.lower(), port=DEFAULT_PORTS.get(scheme) if port is None else port)


class ResentRequest(urllib.request.Request):
    """A request the redirect handler re-sent after a same-origin ``307``; a redirect answering it is not re-sent."""


class CredentialStrippingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Follow a redirect as urllib does, removing every ``CREDENTIAL_HEADERS`` name when the target is on another
    origin than the request that received the redirect. A redirected request copies the headers of the hop it follows,
    so a credential removed once stays removed on every later hop, back on the API host too. A ``307`` answering a
    ``RESENT_METHODS`` request is re-sent once, as a ``ResentRequest``, when its target is on the request's origin."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> Optional[urllib.request.Request]:
        if (
            code == STATUS_TEMPORARY_REDIRECT
            and req.get_method() in RESENT_METHODS
            and not isinstance(req, ResentRequest)
            and origin(url=newurl) == origin(url=req.full_url)
        ):
            # The same method, body and headers (``Content-Type`` and the credential among them, each added with
            # ``add_header``); urllib computes ``Content-Length`` for the body again.
            return ResentRequest(
                url=newurl,
                data=req.data,
                headers=dict(req.headers),
                method=req.get_method(),
                origin_req_host=req.origin_req_host,
                unverifiable=True,
            )
        redirected = super().redirect_request(req=req, fp=fp, code=code, msg=msg, headers=headers, newurl=newurl)
        # The origin of the request's own URL, never ``req.host``, which ``ProxyHandler`` rewrites to the proxy's.
        if redirected is not None and origin(url=redirected.full_url) != origin(url=req.full_url):
            for name in CREDENTIAL_HEADERS:
                # ``Request.add_header`` stores a name capitalized; ``remove_header`` drops it from both header maps.
                redirected.remove_header(header_name=name.capitalize())
        return redirected


def build_opener() -> urllib.request.OpenerDirector:
    """The transport's opener: urllib's defaults, with ``CredentialStrippingRedirectHandler`` for redirects."""
    return urllib.request.build_opener(CredentialStrippingRedirectHandler())


def _check_api_version(*, api_version: str) -> None:
    """Refuse an ``X-GitHub-Api-Version`` outside ``API_VERSIONS`` with ``ValueError``, before anything is sent."""
    if api_version not in API_VERSIONS:
        raise ValueError(f"Unsupported GitHub API version {json.dumps(api_version)}: use one of {list(API_VERSIONS)}")


def _api_url(*, path: str, query: Optional[Mapping[str, Any]], root: str = API_ROOT) -> str:
    """``root`` + ``path``, plus ``query`` urlencoded; a path not root-relative raises ``GitHubAPIError``."""
    if not path.startswith(PATH_ROOT) or path.startswith(PATH_PROTOCOL_RELATIVE):
        raise GitHubAPIError(message=f"Refusing a GitHub API path that is not root-relative: {render_url(url=path)}")
    encoded = urlencode(query=query, doseq=True) if query else ""
    return f"{root}{path}?{encoded}" if encoded else f"{root}{path}"


def _headers_of(*, message: Any) -> Dict[str, str]:
    """A response's headers with lower-cased names; a name sent twice has its values joined as ``getheader`` joins."""
    headers: Dict[str, str] = {}
    for name, value in message.items():
        key = str(name).lower()
        headers[key] = f"{headers[key]}, {value}" if key in headers else str(value)
    return headers


def _http_error_details(*, error: HTTPError) -> Any:
    """GitHub's error body of ``error`` parsed as JSON (``basic-error``, ``validation-error``); ``None`` when it cannot
    be read or parsed, so that no failure to read the body replaces the error it belongs to (the fork's)."""
    try:
        return json.loads(error.read().decode(ENCODING))
    except (ValueError, OSError, http.client.HTTPException):
        return None


def _integer_header(*, value: Optional[str]) -> Optional[int]:
    """A header's integer value; ``None`` when the header is absent; ``ValueError`` when it is not an integer."""
    return None if value is None else int(value)


def _limit_name(*, resource: Optional[str], kind: str) -> str:
    """How a message names a limit: the ``x-ratelimit-resource`` bucket when sent, else the kind of limit."""
    return kind if resource is None else f"the {json.dumps(resource)} rate limit"


def _rate_limit_of(*, error: HTTPError, now: float) -> Optional[_RateLimit]:
    """The wait a rate-limited ``error`` asks for (``conventions.md`` "When limited"): ``retry-after`` seconds, else
    until ``x-ratelimit-reset`` when ``x-ratelimit-remaining`` is ``0``. ``None`` for any other error, including a
    ``403``/``429`` without those headers or with a rate header that is not an integer."""
    if error.code not in RATE_LIMIT_STATUSES:
        return None
    headers = error.headers
    try:
        retry_after = _integer_header(value=headers.get(HEADER_RETRY_AFTER))
        remaining = _integer_header(value=headers.get(HEADER_RATE_REMAINING))
        reset = _integer_header(value=headers.get(HEADER_RATE_RESET))
    except ValueError:
        return None
    resource = headers.get(HEADER_RATE_RESOURCE)
    if retry_after is not None:
        return _RateLimit(
            seconds=float(max(0, retry_after)), name=_limit_name(resource=resource, kind=LIMIT_RETRY_AFTER)
        )
    if remaining == 0 and reset is not None:
        return _RateLimit(
            seconds=max(0.0, reset - now), name=_limit_name(resource=resource, kind=LIMIT_PRIMARY), until_reset=True
        )
    return None


def _failed(*, method: str, url: str, error: HTTPError) -> str:
    """How a message names a request ``error`` answered: its method, its own ``url`` rendered, and the status."""
    return f"GitHub API {method} {render_url(url=url)} failed: HTTP {error.code}"


def _http_failure(*, method: str, url: str, error: HTTPError, limit: Optional[_RateLimit]) -> GitHubAPIError:
    """The error an unretried ``HTTPError`` raises: ``GitHubRateLimitError`` once a limit's retries are spent, else
    ``GitHubAPIError``; each with the status and the parsed error body."""
    failed = _failed(method=method, url=url, error=error)
    details = _http_error_details(error=error)
    if limit is None:
        return GitHubAPIError(message=failed, status_code=error.code, details=details)
    return GitHubRateLimitError(
        message=f"{failed}; {limit.name} still applied after {RATE_LIMIT_MAX_RETRIES} retries",
        status_code=error.code,
        details=details,
    )


def _transient_failure(*, method: str, url: str, error: HTTPError, sent: int) -> GitHubAPIError:
    """The error a ``TRANSIENT_STATUSES`` answer raises once ``TRANSIENT_MAX_RETRIES`` resends are spent: the plain
    ``GitHubAPIError`` with the last status, the parsed error body, and ``sent``, every request the call sent, those
    resent after a rate limit included."""
    return GitHubAPIError(
        message=(
            f"{_failed(method=method, url=url, error=error)}; still a transient server error after {sent} requests"
        ),
        status_code=error.code,
        details=_http_error_details(error=error),
    )


def _is_transient(*, method: str, error: HTTPError) -> bool:
    """Whether ``error`` answered a ``TRANSIENT_RETRIED_METHODS`` request with one of ``TRANSIENT_STATUSES``."""
    return method in TRANSIENT_RETRIED_METHODS and error.code in TRANSIENT_STATUSES


def _rate_limit_wait(*, method: str, url: str, error: HTTPError, limit: _RateLimit, retries: _Retries) -> float:
    """The seconds ``limit`` asks for before the next resend, at least this retry's ``RATE_LIMIT_RESET_FLOOR_SECONDS``
    when it waits until the reset; the resend is counted in ``retries`` and logged. Once ``RATE_LIMIT_MAX_RETRIES`` are
    spent, raises ``GitHubRateLimitError``."""
    if retries.rate_limit >= RATE_LIMIT_MAX_RETRIES:
        raise _http_failure(method=method, url=url, error=error, limit=limit) from error
    seconds = limit.seconds
    if limit.until_reset:
        seconds = max(seconds, float(RATE_LIMIT_RESET_FLOOR_SECONDS[retries.rate_limit]))
    retries.rate_limit += 1
    logger.warning(
        "GitHub API %s %s hit %s: waiting %s seconds before retry %d of %d",
        method,
        render_url(url=url),
        limit.name,
        seconds,
        retries.rate_limit,
        RATE_LIMIT_MAX_RETRIES,
    )
    return seconds


def _transient_wait(*, method: str, url: str, error: HTTPError, retries: _Retries) -> float:
    """The ``TRANSIENT_BACKOFF_SECONDS`` wait before the next resend after a ``TRANSIENT_STATUSES`` answer, whatever
    its ``Retry-After``; the resend is counted in ``retries`` and logged with the request's own ``url``, never the
    ``HTTPError``'s, which may be a redirect target's. Once ``TRANSIENT_MAX_RETRIES`` are spent, raises naming the
    requests ``retries`` counts as sent."""
    if retries.transient >= TRANSIENT_MAX_RETRIES:
        raise _transient_failure(method=method, url=url, error=error, sent=retries.sent) from error
    seconds = TRANSIENT_BACKOFF_SECONDS[retries.transient]
    retries.transient += 1
    logger.warning(
        "GitHub API %s %s answered HTTP %d: waiting %d seconds before retry %d of %d",
        method,
        render_url(url=url),
        error.code,
        seconds,
        retries.transient,
        TRANSIENT_MAX_RETRIES,
    )
    return seconds


def _resend_wait(*, method: str, url: str, error: HTTPError, now: float, retries: _Retries) -> float:
    """The seconds to wait before resending a request ``error`` answered, or the error it ends in, raised: a rate
    limit ``_rate_limit_of`` recognises at ``now`` is waited out; a ``TRANSIENT_STATUSES`` answer to a
    ``TRANSIENT_RETRIED_METHODS`` request is waited ``TRANSIENT_BACKOFF_SECONDS``; every other answer raises."""
    limit = _rate_limit_of(error=error, now=now)
    if limit is not None:
        return _rate_limit_wait(method=method, url=url, error=error, limit=limit, retries=retries)
    if _is_transient(method=method, error=error):
        return _transient_wait(method=method, url=url, error=error, retries=retries)
    raise _http_failure(method=method, url=url, error=error, limit=None) from error


def _next_url(*, link: Optional[str]) -> Optional[str]:
    """The ``rel="next"`` target of a ``link`` header, exactly as given; ``None`` when there is no header or no next."""
    for match in LINK_PATTERN.finditer(link or ""):
        if LINK_REL_NEXT in match.group(2).split():
            return match.group(1)
    return None


def _items_of(*, page: Any, item_key: Optional[str], url: str) -> List[Any]:
    """A page's items: the page itself, or the list under ``item_key``; a page without its list raises."""
    if item_key is None:
        items = page
    elif isinstance(page, dict):
        items = page.get(item_key)
    else:
        items = None
    if not isinstance(items, list):
        where = "" if item_key is None else f" under {json.dumps(item_key)}"
        raise GitHubAPIError(message=f"GitHub API {METHOD_GET} {render_url(url=url)} returned no item list{where}")
    return items


def _graphql_data(*, response: Response) -> Any:
    """The ``data`` of a GraphQL response; a top-level ``errors`` key raises ``GitHubGraphQLResponseError``."""
    parsed = response.json()
    if not isinstance(parsed, dict):
        raise GitHubAPIError(
            message=f"GitHub GraphQL {render_url(url=response.url)} returned no JSON object",
            status_code=response.status,
        )
    if FIELD_ERRORS in parsed:
        errors = parsed[FIELD_ERRORS]
        first = errors[0] if isinstance(errors, list) and errors else None
        message = first.get(FIELD_MESSAGE) if isinstance(first, dict) else None
        raise GitHubGraphQLResponseError(
            message=f"GitHub GraphQL {render_url(url=response.url)} returned errors: {json.dumps(message)}",
            status_code=response.status,
            details=errors,
        )
    return parsed.get(FIELD_DATA)


def _no_connection(*, connection: Sequence[str]) -> GitHubAPIError:
    """The error for a GraphQL page whose connection, its ``nodes``, its ``pageInfo`` or its next cursor is missing."""
    return GitHubAPIError(message=f"GitHub GraphQL response has no connection at {json.dumps(list(connection))}")


def _connection_page(*, data: Any, connection: Sequence[str]) -> _ConnectionPage:
    """The connection at the key path ``connection`` under ``data``; a missing level or page field raises."""
    node = data
    for key in connection:
        if not isinstance(node, dict) or not isinstance(node.get(key), dict):
            raise _no_connection(connection=connection)
        node = node[key]
    nodes = node.get(FIELD_NODES)
    page_info = node.get(FIELD_PAGE_INFO)
    if not isinstance(nodes, list) or not isinstance(page_info, dict):
        raise _no_connection(connection=connection)
    has_next = page_info.get(FIELD_HAS_NEXT_PAGE) is True
    end_cursor = page_info.get(FIELD_END_CURSOR)
    if has_next and not isinstance(end_cursor, str):
        raise _no_connection(connection=connection)
    return _ConnectionPage(nodes=nodes, has_next=has_next, end_cursor=end_cursor)


class Transport:
    """Sends the wrapper's GitHub requests with one token: REST calls, ``link`` pages, uploads, downloads, GraphQL."""

    def __init__(
        self,
        token: str,
        *,
        opener: Optional[urllib.request.OpenerDirector] = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._token = token
        self._opener = build_opener() if opener is None else opener
        self._sleep = sleep
        self._clock = clock

    def request(
        self,
        *,
        method: str,
        path: str,
        query: Optional[Mapping[str, Any]] = None,
        body: Any = None,
        api_version: str = API_VERSION_DEFAULT,
        accept: str = ACCEPT_JSON,
    ) -> Response:
        """One REST call to ``API_ROOT`` + ``path``; any ``body`` but ``None`` is sent as JSON, on ``DELETE`` too."""
        _check_api_version(api_version=api_version)
        url = _api_url(path=path, query=query)
        data = None if body is None else json.dumps(body).encode(ENCODING)
        headers = {HEADER_ACCEPT: accept}
        if data is not None:
            headers[HEADER_CONTENT_TYPE] = CONTENT_TYPE_JSON
        return self._send(
            method=method, url=url, data=data, headers=headers, api_version=api_version, allowed_origin=API_ROOT
        )

    def request_raw(
        self,
        *,
        method: str,
        root: str,
        path: str,
        query: Optional[Mapping[str, Any]] = None,
        data: Optional[bytes] = None,
        content_type: str,
        api_version: str = API_VERSION_DEFAULT,
        accept: str = ACCEPT_JSON,
    ) -> Response:
        """One REST call to ``root`` + ``path`` with ``data`` as its body, unchanged, and ``content_type`` as its
        ``Content-Type``; ``data`` ``None`` sends no body and no ``Content-Type``. A ``root`` outside ``REST_ROOTS``
        raises ``ValueError`` before anything is sent, and only ``root``'s origin receives the token."""
        if root not in REST_ROOTS:
            raise ValueError(f"Refusing the GitHub REST root {render_url(url=root)}: use one of {list(REST_ROOTS)}")
        _check_api_version(api_version=api_version)
        url = _api_url(root=root, path=path, query=query)
        headers = {HEADER_ACCEPT: accept}
        if data is not None:
            headers[HEADER_CONTENT_TYPE] = content_type
        return self._send(
            method=method, url=url, data=data, headers=headers, api_version=api_version, allowed_origin=root
        )

    def pages(
        self,
        *,
        path: str,
        query: Optional[Mapping[str, Any]] = None,
        item_key: Optional[str] = None,
        api_version: str = API_VERSION_DEFAULT,
        accept: str = ACCEPT_JSON,
    ) -> Iterator[Any]:
        """The items of every page of a list, in page order, following each ``rel="next"`` target as given; every
        page is asked for with ``accept``. The API version and the path are checked here, so a refusal comes before
        anything is sent."""
        _check_api_version(api_version=api_version)
        return self._page_items(
            url=_api_url(path=path, query=query), item_key=item_key, api_version=api_version, accept=accept
        )

    def page_responses(
        self,
        *,
        path: str,
        query: Optional[Mapping[str, Any]] = None,
        api_version: str = API_VERSION_DEFAULT,
        accept: str = ACCEPT_JSON,
    ) -> Iterator[Response]:
        """Every page of a list as its whole ``Response``, in page order, each sent only when the previous one is used
        up, following each ``rel="next"`` target as given; every page is asked for with ``accept``, and only
        ``API_ROOT``'s origin receives it. The API version and the path are checked here, so a refusal comes before
        anything is sent."""
        _check_api_version(api_version=api_version)
        return self._page_responses(url=_api_url(path=path, query=query), api_version=api_version, accept=accept)

    def upload(
        self, *, upload_url: str, name: str, data: bytes, media_type: str, label: Optional[str] = None
    ) -> Response:
        """``POST`` a release asset to ``upload_url`` cut at its ``{?name,label}`` template, ``name`` (and ``label``)
        as the query, the bytes as the body and ``media_type`` as ``Content-Type``; only ``UPLOAD_ORIGIN`` receives
        it."""
        query = {QUERY_NAME: name} if label is None else {QUERY_NAME: name, QUERY_LABEL: label}
        url = f"{upload_url.split(URI_TEMPLATE_START, 1)[0]}?{urlencode(query=query)}"
        headers = {HEADER_ACCEPT: ACCEPT_JSON, HEADER_CONTENT_TYPE: media_type}
        return self._send(
            method=METHOD_POST,
            url=url,
            data=data,
            headers=headers,
            api_version=API_VERSION_DEFAULT,
            allowed_origin=UPLOAD_ORIGIN,
        )

    def download(self, *, path: str) -> bytes:
        """A REST ``GET`` returning the body's bytes; a redirect to a storage host is followed without the token."""
        response = self._send(
            method=METHOD_GET,
            url=_api_url(path=path, query=None),
            data=None,
            headers={HEADER_ACCEPT: ACCEPT_JSON},
            api_version=API_VERSION_DEFAULT,
            allowed_origin=API_ROOT,
        )
        return response.body

    def graphql(self, *, document: str, variables: Mapping[str, Any]) -> Any:
        """``POST`` ``{"query": document, "variables": variables}`` to ``GRAPHQL_URL`` and return its ``data``; no
        ``X-GitHub-Api-Version`` (``graphql/conventions.md`` documents it for REST only)."""
        payload = {FIELD_QUERY: document, FIELD_VARIABLES: dict(variables)}
        response = self._send(
            method=METHOD_POST,
            url=GRAPHQL_URL,
            data=json.dumps(payload).encode(ENCODING),
            headers={HEADER_ACCEPT: ACCEPT_JSON, HEADER_CONTENT_TYPE: CONTENT_TYPE_JSON},
            api_version=None,
            allowed_origin=API_ROOT,
        )
        return _graphql_data(response=response)

    def graphql_nodes(self, *, document: str, variables: Mapping[str, Any], connection: Sequence[str]) -> Iterator[Any]:
        """The nodes of every page of the connection at the key path ``connection`` under ``data``, in page order:
        the first call sends ``after: null``, each next one the previous ``endCursor``, while ``hasNextPage``."""
        after: Optional[str] = None
        while True:
            data = self.graphql(document=document, variables={**variables, FIELD_AFTER: after})
            page = _connection_page(data=data, connection=connection)
            yield from page.nodes
            if not page.has_next:
                return
            after = page.end_cursor

    def _page_items(
        self, *, url: str, item_key: Optional[str], api_version: str, accept: str = ACCEPT_JSON
    ) -> Iterator[Any]:
        """The items of each page ``_page_responses`` reads from ``url``, all of a page's before its next is sent."""
        for response in self._page_responses(url=url, api_version=api_version, accept=accept):
            yield from _items_of(page=response.json(), item_key=item_key, url=response.url)

    def _page_responses(self, *, url: str, api_version: str, accept: str) -> Iterator[Response]:
        """Each page from ``url`` on, one ``GET`` through ``_send`` held to ``API_ROOT``'s origin; the next is sent only
        when the caller asks for it, at the previous page's ``rel="next"`` target, until a page names none."""
        next_url: Optional[str] = url
        while next_url is not None:
            response = self._send(
                method=METHOD_GET,
                url=next_url,
                data=None,
                headers={HEADER_ACCEPT: accept},
                api_version=api_version,
                allowed_origin=API_ROOT,
            )
            yield response
            next_url = _next_url(link=response.headers.get(HEADER_LINK))

    def _build_request(
        self, *, method: str, url: str, data: Optional[bytes], headers: Mapping[str, str], api_version: Optional[str]
    ) -> urllib.request.Request:
        """A fresh request per attempt, so no redirect state of an earlier attempt carries over. ``Authorization`` is
        added with ``add_header``, so the redirect handler decides whether a redirected request keeps it."""
        request = urllib.request.Request(url=url, data=data, method=method)
        for name, value in headers.items():
            request.add_header(key=name, val=value)
        request.add_header(key=HEADER_AUTHORIZATION, val=f"Bearer {self._token}")
        request.add_header(key=HEADER_USER_AGENT, val=USER_AGENT)
        if api_version is not None:
            request.add_header(key=HEADER_API_VERSION, val=api_version)
        return request

    def _open(self, *, request: urllib.request.Request, url: str) -> Response:
        with self._opener.open(request) as answer:
            return Response(
                status=answer.getcode(), headers=_headers_of(message=answer.headers), body=answer.read(), url=url
            )

    def _send(
        self,
        *,
        method: str,
        url: str,
        data: Optional[bytes],
        headers: Mapping[str, str],
        api_version: Optional[str],
        allowed_origin: str,
    ) -> Response:
        """The one send. ``api_version`` is the ``X-GitHub-Api-Version`` of a REST request, ``None`` for GraphQL;
        ``allowed_origin`` is the root whose origin alone may receive the token (``API_ROOT`` or ``UPLOAD_ORIGIN``).

        A rate limit is waited out at most ``RATE_LIMIT_MAX_RETRIES`` times, a wait until its reset at least
        ``RATE_LIMIT_RESET_FLOOR_SECONDS``. A ``GET``, ``HEAD`` or ``PUT``
        (idempotent, RFC 9110 section 9.2.2) answered ``502``, ``503`` or ``504`` (RFC 9110 sections 15.6.3 to 15.6.5)
        is resent unchanged at most ``TRANSIENT_MAX_RETRIES`` times, after ``TRANSIENT_BACKOFF_SECONDS``, and a fourth
        such answer raises ``GitHubAPIError`` naming every request sent, the rate-limited ones included; the two kinds
        are counted apart. Any other method or status raises on its first answer; a request that gets no answer raises
        without a resend."""
        if origin(url=url) != origin(url=allowed_origin):
            raise GitHubAPIError(
                message=f"Refusing to send the GitHub credential to {render_url(url=url)}: not on {allowed_origin}"
            )
        retries = _Retries()
        while True:
            request = self._build_request(method=method, url=url, data=data, headers=headers, api_version=api_version)
            try:
                return self._open(request=request, url=url)
            except HTTPError as error:
                seconds = _resend_wait(method=method, url=url, error=error, now=self._clock(), retries=retries)
                self._sleep(seconds)  # positional: time.sleep takes its seconds positional-only
            except URLError as error:
                raise GitHubAPIError(
                    message=f"GitHub API {method} {render_url(url=url)} failed: {json.dumps(str(error.reason))}"
                ) from error
            except (ValueError, http.client.InvalidURL):
                # Raised while urllib resolves or opens a redirect's Location; its text may hold that URL's userinfo.
                raise GitHubAPIError(
                    message=f"GitHub API {method} {render_url(url=url)} failed: a redirect named an unusable URL"
                ) from None
