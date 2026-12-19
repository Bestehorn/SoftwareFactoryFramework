"""The GitHub half of ``issue search`` (issue #84, design.md D1, D2, D4 and D6 to D8): the forge adapter of the
forge-neutral contract ``_search_contract.py``.

``claim.py`` ``register`` adds the verb to its nested ``issue`` group with ``add_search_verb(subparsers=...)``, after
the claim spellings (D1); the verb's arguments are the contract's (``add_search_arguments``, one parser on both
wrappers), and its parser carries ``cmd_issue_search`` as ``handler``, which the entry script calls as
``handler(transport=..., owner=..., repo=..., args=...)``. The handler builds the ``SearchRequest``, refuses a filter
given with ``--kind commit`` before any request (``refuse_usage``: logged, exit 2), builds ``GitHubSearchForge``, writes
the contract driver's document (``search_document``) with ``_common.print_json`` and returns the driver's exit code. A
failed request propagates as ``GitHubAPIError``: nothing on standard output, exit 1 (the entry script's
``_run_command``).

``GitHubSearchForge`` is GitHub's ``SearchForge`` (the Strategy of the contract):

- ``searches``: one search per kind searched, in D4's order, each a lazy iterator over its pages. The item search is
  ``search/issues-and-pull-requests`` once per page, ``is:issue`` then ``is:pull-request`` with no ``--kind``, and the
  one search of that kind with ``--kind issue|pr``, asked for with ``ACCEPT_TEXT_MATCH``, so each item carries its
  ``text_matches``; the commit search is ``search/commits`` with its record's ``Accept``. Each record comes from
  ``registry.lookup``, its path from ``registry.expand``, and its pages from ``Transport.page_responses`` with the
  record's API version, a page sent only when the previous one is used up. Each search sends ``per_page`` at the
  largest page and ``q``: ``<QUERY> repo:<owner>/<repo>``, then for an item search ``is:<kind>`` and whichever of
  ``label:"<NAME>"``, ``author:<LOGIN>`` and one ``created:`` value (``<from>..<to>``, ``>=<from>`` or ``<=<to>``, each
  instant ``YYYY-MM-DDTHH:MM:SS+00:00``) are given. Every page must be an object holding ``items`` (a list of
  objects), ``total_count`` and ``incomplete_results``; any other shape is a ``GitHubAPIError``. A search's read never
  asks for a page after the one holding its ``SEARCH_RESULT_CAP``-th item. Every answered item is checked again by
  ``Filters.admits`` with ``fold_labels`` true, against its ``labels[].name``, its ``user.login`` (a null ``user``
  names no author) and its ``created_at``, and an admitted item gives ``github_item_hits``; a commit gives one hit, its
  ``sha``, the first line of ``commit.message`` and its ``html_url``.
- ``complete``: ``issues/get-comment`` read once for each printed comment hit, in printed order, its ``html_url`` the
  hit's ``comment_url`` (a text match carries only the comment's API URL); every other hit is printed as it is.
- ``forge_cuts``: ``result_cap`` when a search's read ran to its end (its pages ended, or its cap page was read) and
  that search's last ``total_count`` is greater than the number of items it answered, then ``incomplete_results`` when
  any page answered it true.

``github_item_hits`` is pure: an item's hits (D4 steps 1 to 4) are its item hit, kind ``pr`` when it holds
``pull_request`` and else ``issue``, its state by D7, when some text match names no comment or none names one, then one
comment hit per distinct comment id in the order the text matches first name them. A text match names a comment when
its ``object_type`` is ``IssueComment`` and its ``object_url`` ends in ``/issues/comments/<digits>``, the digits the
comment's id.

Every record id, path parameter, query name and search field this module reads beside ``_common.py``'s is its own
constant; it imports no other command module (D2). Not a command module: the entry script skips every ``_``-prefixed
module of ``github_api.commands``. Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import logging
import re
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Iterator, List, Mapping, Optional, Sequence

from github_api import registry
from github_api.commands._common import FIELD_LABELS, FIELD_NAME, FIELD_NUMBER, FIELD_STATE, FIELD_TITLE, print_json
from github_api.commands._search_contract import (
    CUT_INCOMPLETE_RESULTS,
    CUT_RESULT_CAP,
    EXIT_USAGE,
    MATCHED_COMMENT,
    STATE_CLOSED,
    STATE_MERGED,
    STATE_OPEN,
    Filters,
    Hit,
    Kind,
    SearchForge,
    SearchRequest,
    add_search_arguments,
    refuse_usage,
    search_document,
)
from github_api.errors import GitHubAPIError
from github_api.transport import Response, Transport, render_url

logger = logging.getLogger(__name__)

# The records the verb sends (docs/api-reference/github/rest/search.md "Search issues and pull requests", "Search
# commits"; rest/issues.md "Get an issue comment").
OP_SEARCH_ITEMS = "search/issues-and-pull-requests"
OP_SEARCH_COMMITS = "search/commits"
OP_GET_COMMENT = "issues/get-comment"

#: The item search's media type (``conventions.md`` "Headers, media types and API versions": "Adds text_matches to
#: search results"), sent in place of its record's ``Accept``, which ``call`` still sends (UB-2).
ACCEPT_TEXT_MATCH = "application/vnd.github.text-match+json"
#: The most items a search answers (``conventions.md`` "Result caps": "Search endpoints return at most 1,000 results
#: per query"): no page after the one holding this item is asked for.
SEARCH_RESULT_CAP = 1000
#: The largest page a search serves (``conventions.md`` "Pagination"), the fewest requests under the search rate limit.
SEARCH_PER_PAGE = 100

QUERY_Q = "q"
QUERY_PER_PAGE = "per_page"
PATH_OWNER = "owner"
PATH_REPO = "repo"
PATH_COMMENT_ID = "comment_id"

# A search page's and a search item's fields beside ``_common.py``'s (docs.github.com/en/rest/search/search, "Search
# issues and pull requests" and "Search commits" response schemas; "Text match metadata").
FIELD_ITEMS = "items"
FIELD_TOTAL_COUNT = "total_count"
FIELD_INCOMPLETE_RESULTS = "incomplete_results"
FIELD_HTML_URL = "html_url"
FIELD_USER = "user"
FIELD_LOGIN = "login"
FIELD_CREATED_AT = "created_at"
FIELD_PULL_REQUEST = "pull_request"
FIELD_MERGED_AT = "merged_at"
FIELD_TEXT_MATCHES = "text_matches"
FIELD_OBJECT_TYPE = "object_type"
FIELD_OBJECT_URL = "object_url"
FIELD_SHA = "sha"
FIELD_COMMIT = "commit"
FIELD_MESSAGE = "message"
#: The ``object_type`` of a text match on an issue comment's body.
OBJECT_ISSUE_COMMENT = "IssueComment"
#: The end of a text match's ``object_url`` that names a comment (D4 step 2): its digits are the comment's id.
COMMENT_OBJECT_URL = re.compile(pattern=r"/issues/comments/(?P<comment_id>[0-9]+)\Z")
GROUP_COMMENT_ID = "comment_id"

# GitHub's item states (D7's GitHub column).
GITHUB_STATE_OPEN = "open"
GITHUB_STATE_CLOSED = "closed"

# D4's ``q``: the words, joined by one space, and the qualifiers.
QUERY_WORD_SEPARATOR = " "
QUALIFIER_REPOSITORY = "repo:"
REPOSITORY_SEPARATOR = "/"
#: D4's ``is:`` qualifier of each item kind: the two spellings GitHub's Note names.
KIND_QUALIFIERS = {Kind.ISSUE: "is:issue", Kind.PR: "is:pull-request"}
QUALIFIER_LABEL = "label:"
QUALIFIER_AUTHOR = "author:"
QUALIFIER_CREATED = "created:"
LABEL_QUOTE = '"'
CREATED_RANGE_SEPARATOR = ".."
CREATED_FROM_PREFIX = ">="
CREATED_TO_PREFIX = "<="
INSTANT_TIMESPEC = "seconds"

# What a message names when an answer lacks a field a hit reads.
WHAT_ITEM = "search item"
WHAT_TEXT_MATCH = "text match"
WHAT_LABEL = "label"
WHAT_USER = "user"
WHAT_COMMIT = "commit"
WHAT_COMMENT = "issue comment"

CMD_SEARCH = "search"
SEARCH_HELP = (
    "Search the titles, bodies and comments of issues and PRs, open and closed (--kind commit: the default branch's "
    "commit messages), as one JSON document of hits and the cut: exit 0 hits printed, 1 host failure, 2 usage, 10 no "
    "hit"
)


# --- Reading the answers ----------------------------------------------------------------------------------------------


def _shape_error(*, what: str, name: str) -> GitHubAPIError:
    """The error of an answered ``what`` whose field ``name`` is missing or of another type."""
    return GitHubAPIError(message=f"GitHub's search answered a {what} without a usable {name!r} field")


def _as_object(*, value: Any, what: str) -> Mapping[str, Any]:
    """``value``, which must be a JSON object; another value raises ``GitHubAPIError``."""
    if not isinstance(value, dict):
        raise GitHubAPIError(message=f"GitHub's search answered a {what} that is not a JSON object")
    return value


def _text(*, mapping: Mapping[str, Any], name: str, what: str) -> str:
    """The string ``mapping`` holds under ``name``; another value raises ``GitHubAPIError``."""
    value = mapping.get(name)
    if not isinstance(value, str):
        raise _shape_error(what=what, name=name)
    return value


def _integer(*, mapping: Mapping[str, Any], name: str, what: str) -> int:
    """The integer ``mapping`` holds under ``name`` (never a boolean); another value raises ``GitHubAPIError``."""
    value = mapping.get(name)
    if not isinstance(value, int) or isinstance(value, bool):
        raise _shape_error(what=what, name=name)
    return value


@dataclass(frozen=True)
class _SearchPage:
    """One page of a search as D4 reads it: its items, its ``total_count`` and its ``incomplete_results``."""

    items: List[Mapping[str, Any]]
    total_count: int
    incomplete: bool

    @classmethod
    def of(cls, *, response: Response) -> _SearchPage:
        """The page ``response`` answers; a page that is not an object holding ``items`` (a list of objects),
        ``total_count`` (an integer) and ``incomplete_results`` (a boolean) raises ``GitHubAPIError``."""
        page = response.json()
        items = page.get(FIELD_ITEMS) if isinstance(page, dict) else None
        total_count = page.get(FIELD_TOTAL_COUNT) if isinstance(page, dict) else None
        incomplete = page.get(FIELD_INCOMPLETE_RESULTS) if isinstance(page, dict) else None
        if (
            not isinstance(items, list)
            or not all(isinstance(item, dict) for item in items)
            or not isinstance(total_count, int)
            or isinstance(total_count, bool)
            or not isinstance(incomplete, bool)
        ):
            raise GitHubAPIError(
                message=(
                    f"GitHub API GET {render_url(url=response.url)} returned no search page: an object holding "
                    f"{FIELD_ITEMS!r} (a list of objects), {FIELD_TOTAL_COUNT!r} and {FIELD_INCOMPLETE_RESULTS!r}"
                ),
                status_code=response.status,
            )
        return cls(items=items, total_count=total_count, incomplete=incomplete)


def _label_names(*, item: Mapping[str, Any]) -> List[str]:
    """The ``labels[].name`` of a search item."""
    labels = item.get(FIELD_LABELS)
    if not isinstance(labels, list):
        raise _shape_error(what=WHAT_ITEM, name=FIELD_LABELS)
    return [
        _text(mapping=_as_object(value=label, what=WHAT_LABEL), name=FIELD_NAME, what=WHAT_LABEL) for label in labels
    ]


def _author_login(*, item: Mapping[str, Any]) -> Optional[str]:
    """The ``user.login`` of a search item; ``None`` for a null ``user``, which names no author."""
    user = item.get(FIELD_USER)
    if user is None:
        return None
    return _text(mapping=_as_object(value=user, what=WHAT_USER), name=FIELD_LOGIN, what=WHAT_USER)


def _admitted(*, item: Mapping[str, Any], filters: Filters) -> bool:
    """D5: whether the answered ``item`` matches every given filter, its label compared casefolded; a ``created_at``
    that is no time raises ``GitHubAPIError``."""
    try:
        return filters.admits(
            labels=_label_names(item=item),
            author=_author_login(item=item),
            created_at=_text(mapping=item, name=FIELD_CREATED_AT, what=WHAT_ITEM),
            fold_labels=True,
        )
    except ValueError as error:
        raise GitHubAPIError(
            message=f"GitHub's search answered an item whose {FIELD_CREATED_AT!r} is unusable: {error}"
        ) from None


def _state(*, state: str, pull_request: Any) -> str:
    """D7: ``open`` is open; ``closed`` is merged for a pull request whose ``merged_at`` is set, else closed; another
    state is printed as GitHub spells it."""
    if state == GITHUB_STATE_OPEN:
        return STATE_OPEN
    if state == GITHUB_STATE_CLOSED:
        merged = isinstance(pull_request, dict) and pull_request.get(FIELD_MERGED_AT) is not None
        return STATE_MERGED if merged else STATE_CLOSED
    return state


def _text_matches(*, item: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    """The ``text_matches`` of a search item, in answer order; none when the item carries none."""
    matches = item.get(FIELD_TEXT_MATCHES)
    if matches is None:
        return []
    if not isinstance(matches, list):
        raise _shape_error(what=WHAT_ITEM, name=FIELD_TEXT_MATCHES)
    return [_as_object(value=match, what=WHAT_TEXT_MATCH) for match in matches]


def _comment_id(*, match: Mapping[str, Any]) -> Optional[int]:
    """D4 step 2: the id of the comment ``match`` names, when its ``object_type`` is ``IssueComment`` and its
    ``object_url`` ends in ``/issues/comments/<digits>``; ``None`` when it names none."""
    object_url = match.get(FIELD_OBJECT_URL)
    if match.get(FIELD_OBJECT_TYPE) != OBJECT_ISSUE_COMMENT or not isinstance(object_url, str):
        return None
    found = COMMENT_OBJECT_URL.search(string=object_url)
    return None if found is None else int(found.group(GROUP_COMMENT_ID))


def github_item_hits(*, item: Mapping[str, Any]) -> List[Hit]:
    """D4 steps 1 to 4: the hits of one answered search item. The item hit (``matched`` ``title_or_body``: kind ``pr``
    when the item holds ``pull_request``, else ``issue``; its number, D7 state, title and ``html_url``) comes first
    when some text match names no comment or none names one; then one comment hit per distinct comment id, in the
    order the text matches first name them, its ``comment_url`` left for ``complete``. Every item gives at least one
    hit. A field a hit reads that is missing raises ``GitHubAPIError``; nothing is read from the forge."""
    pull_request = item.get(FIELD_PULL_REQUEST)
    item_hit = Hit.for_item(
        kind=Kind.ISSUE if pull_request is None else Kind.PR,
        number=_integer(mapping=item, name=FIELD_NUMBER, what=WHAT_ITEM),
        state=_state(state=_text(mapping=item, name=FIELD_STATE, what=WHAT_ITEM), pull_request=pull_request),
        title=_text(mapping=item, name=FIELD_TITLE, what=WHAT_ITEM),
        url=_text(mapping=item, name=FIELD_HTML_URL, what=WHAT_ITEM),
    )
    matches = _text_matches(item=item)
    named = [comment_id for comment_id in (_comment_id(match=match) for match in matches) if comment_id is not None]
    hits = [item_hit] if not named or len(named) < len(matches) else []
    seen: List[int] = []
    for comment_id in named:
        if comment_id not in seen:
            seen.append(comment_id)
            hits.append(Hit.for_comment(item=item_hit, comment_id=comment_id, comment_url=None))
    return hits


def _commit_hit(*, item: Mapping[str, Any]) -> Hit:
    """D4: the hit of one answered commit: its ``sha``, the first line of ``commit.message`` and its ``html_url``."""
    commit = _as_object(value=item.get(FIELD_COMMIT), what=WHAT_COMMIT)
    return Hit.for_commit(
        sha=_text(mapping=item, name=FIELD_SHA, what=WHAT_COMMIT),
        message=_text(mapping=commit, name=FIELD_MESSAGE, what=WHAT_COMMIT),
        url=_text(mapping=item, name=FIELD_HTML_URL, what=WHAT_COMMIT),
    )


# --- The query (D4) ---------------------------------------------------------------------------------------------------


def _instant_text(*, instant: datetime) -> str:
    """``instant``, an aware UTC instant (``start_instant``, ``end_instant``), written ``YYYY-MM-DDTHH:MM:SS+00:00``."""
    return instant.isoformat(timespec=INSTANT_TIMESPEC)


def _created_value(*, filters: Filters) -> Optional[str]:
    """D4's ``created:`` value: both ends ``<from>..<to>``, only the start ``>=<from>``, only the end ``<=<to>``;
    ``None`` when neither end is given."""
    start, end = filters.created_from, filters.created_to
    if start is not None and end is not None:
        return f"{_instant_text(instant=start)}{CREATED_RANGE_SEPARATOR}{_instant_text(instant=end)}"
    if start is not None:
        return f"{CREATED_FROM_PREFIX}{_instant_text(instant=start)}"
    if end is not None:
        return f"{CREATED_TO_PREFIX}{_instant_text(instant=end)}"
    return None


def _repository_query(*, query: str, owner: str, repo: str) -> List[str]:
    """The words every search's ``q`` starts with: the query text, then ``repo:<owner>/<repo>``."""
    return [query, f"{QUALIFIER_REPOSITORY}{owner}{REPOSITORY_SEPARATOR}{repo}"]


def _item_query(*, request: SearchRequest, kind: Kind, owner: str, repo: str) -> str:
    """D4's ``q`` of the item search of ``kind``: ``<QUERY> repo:<owner>/<repo> is:<kind>``, then ``label:"<NAME>"``,
    ``author:<LOGIN>`` and ``created:<value>``, each when given, every value as written."""
    filters = request.filters
    words = [*_repository_query(query=request.query, owner=owner, repo=repo), KIND_QUALIFIERS[kind]]
    if filters.label is not None:
        words.append(f"{QUALIFIER_LABEL}{LABEL_QUOTE}{filters.label}{LABEL_QUOTE}")
    if filters.author is not None:
        words.append(f"{QUALIFIER_AUTHOR}{filters.author}")
    created = _created_value(filters=filters)
    if created is not None:
        words.append(f"{QUALIFIER_CREATED}{created}")
    return QUERY_WORD_SEPARATOR.join(words)


# --- The Strategy (D2, D4) --------------------------------------------------------------------------------------------


@dataclass
class _SearchRead:
    """One forge search and what its read has seen: the kind it answers, its record, its ``q`` and the ``Accept`` it
    is sent with (``None``: its record's); the items its pages answered, its last ``total_count``, and whether its read
    ran to its end."""

    kind: Kind
    operation_id: str
    q: str
    accept: Optional[str]
    answered: int = 0
    total_count: int = 0
    ended: bool = False

    @property
    def capped(self) -> bool:
        """D4's ``result_cap``: the read ran to its end and its last ``total_count`` names more items than it
        answered."""
        return self.ended and self.total_count > self.answered


class GitHubSearchForge(SearchForge):
    """GitHub's ``SearchForge`` (D4) for the repository ``owner``/``repo``, its requests sent through ``transport``."""

    def __init__(self, *, transport: Transport, owner: str, repo: str) -> None:
        self._transport = transport
        self._owner = owner
        self._repo = repo
        self._reads: List[_SearchRead] = []
        self._incomplete = False

    def _search_reads(self, *, request: SearchRequest) -> List[_SearchRead]:
        """D4's searches for ``request``, in merge order: the commit search for ``--kind commit``, else one item
        search per kind searched."""
        if request.kind is Kind.COMMIT:
            q = QUERY_WORD_SEPARATOR.join(_repository_query(query=request.query, owner=self._owner, repo=self._repo))
            return [_SearchRead(kind=Kind.COMMIT, operation_id=OP_SEARCH_COMMITS, q=q, accept=None)]
        return [
            _SearchRead(
                kind=kind,
                operation_id=OP_SEARCH_ITEMS,
                q=_item_query(request=request, kind=kind, owner=self._owner, repo=self._repo),
                accept=ACCEPT_TEXT_MATCH,
            )
            for kind in request.kinds()
        ]

    def searches(self, *, request: SearchRequest) -> List[Iterator[List[Hit]]]:
        """D4's searches for ``request``, in merge order, each a lazy iterator over its pages: nothing is sent until
        the driver asks for a search's first page."""
        reads = self._search_reads(request=request)
        self._reads.extend(reads)
        return [self._pages(read=read, filters=request.filters) for read in reads]

    def _page_hits(self, *, read: _SearchRead, page: _SearchPage, filters: Filters) -> List[Hit]:
        """The hits of one page of ``read``'s search: one per answered commit, or each admitted item's hits."""
        if read.kind is Kind.COMMIT:
            return [_commit_hit(item=item) for item in page.items]
        return [
            hit for item in page.items if _admitted(item=item, filters=filters) for hit in github_item_hits(item=item)
        ]

    def _pages(self, *, read: _SearchRead, filters: Filters) -> Iterator[List[Hit]]:
        """The hits of each page of ``read``'s search, a page sent only when the previous one is used up and none
        after the page holding its ``SEARCH_RESULT_CAP``-th item; ``read`` records what each page answered, and that
        the read ran to its end once no page follows."""
        operation = registry.lookup(operation_id=read.operation_id)
        responses = self._transport.page_responses(
            path=registry.expand(operation=operation, path_params={}),
            query={QUERY_Q: read.q, QUERY_PER_PAGE: SEARCH_PER_PAGE},
            api_version=operation.api_version,
            accept=operation.accept if read.accept is None else read.accept,
        )
        for response in responses:
            page = _SearchPage.of(response=response)
            read.answered += len(page.items)
            read.total_count = page.total_count
            self._incomplete = self._incomplete or page.incomplete
            yield self._page_hits(read=read, page=page, filters=filters)
            if read.answered >= SEARCH_RESULT_CAP:
                break
        read.ended = True

    def _comment_url(self, *, comment_id: int) -> str:
        """The web URL of the issue comment ``comment_id``: the ``html_url`` ``issues/get-comment`` answers."""
        comment = registry.call(
            transport=self._transport,
            operation_id=OP_GET_COMMENT,
            path_params={PATH_OWNER: self._owner, PATH_REPO: self._repo, PATH_COMMENT_ID: comment_id},
        )
        return _text(mapping=_as_object(value=comment, what=WHAT_COMMENT), name=FIELD_HTML_URL, what=WHAT_COMMENT)

    def _completed(self, *, hit: Hit) -> Hit:
        """``hit`` as printed: a comment hit with the ``comment_url`` one ``issues/get-comment`` read gives, every
        other hit as it is."""
        if hit.matched != MATCHED_COMMENT or hit.comment_id is None:
            return hit
        # positional: replace takes its object positional-only
        return replace(hit, comment_url=self._comment_url(comment_id=hit.comment_id))

    def complete(self, *, hits: Sequence[Hit]) -> List[Hit]:
        """The printed ``hits``, in order, each comment hit completed by one ``issues/get-comment`` read, the reads in
        printed order; a failed read raises, so no later one is sent."""
        return [self._completed(hit=hit) for hit in hits]

    def forge_cuts(self) -> List[str]:
        """D4's cuts seen during the read, in D6's order: ``result_cap`` when a search ran to its end short of its
        ``total_count``, then ``incomplete_results`` when a page answered it true."""
        cuts: List[str] = []
        if any(read.capped for read in self._reads):
            cuts.append(CUT_RESULT_CAP)
        if self._incomplete:
            cuts.append(CUT_INCOMPLETE_RESULTS)
        return cuts


# --- The handler and the verb (D1, D2) --------------------------------------------------------------------------------


def cmd_issue_search(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> int:
    """``issue search``: refuse a filter given with ``--kind commit`` before any request (logged, exit 2), else print
    D8's document of the driver's read of ``GitHubSearchForge`` and return its exit code (0 a hit, 10 none)."""
    request = SearchRequest.from_args(args=args)
    try:
        refuse_usage(request=request)
    except ValueError as error:
        logger.error("%s", error)
        return EXIT_USAGE
    document, exit_code = search_document(
        forge=GitHubSearchForge(transport=transport, owner=owner, repo=repo), request=request
    )
    print_json(value=document)
    return exit_code


def add_search_verb(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add ``search`` to the ``issue`` group's ``subparsers`` (D1): the contract's arguments, ``cmd_issue_search`` as
    its ``handler``."""
    parser = subparsers.add_parser(name=CMD_SEARCH, help=SEARCH_HELP)
    add_search_arguments(parser=parser)
    parser.set_defaults(handler=cmd_issue_search)
