"""Tests of the GitHub wrapper's ``issue search`` through the product entry script's ``main`` (issue #84;
``github_api/commands/_issue_search.py`` on ``_search_contract.py``, design.md D1 to D4 and D6 to D9): the GitHub half
of every "both" entry, and every "GitHub" entry, of design § Correctness Properties from AC-1.1 to AC-4.2, and D9's
docstring test (AC-7.3, AC-7.4).

Installed from ``src/payload/test/test_github_api_issue_search.py`` to ``test/test_github_api_issue_search.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Every row of ``SEARCH_CASES`` runs its ``issue search …``
argv through the entry script's ``main(argv=...)``, freshly loaded by path (``github_wrapper_fixtures.load_script``), in
the fixture project (``enter_project``: the fixture token, an ``origin`` naming ``o/r``) against the fake GitHub host,
and is judged on:

- its exit code, one of the exit table's 0, 1, 2 and 10 (no 5: AC-2.7);
- its standard output exactly: nothing, or D8's document ``{"query": ..., "hits": [...], "cut": [...]}`` as
  ``_common.print_json`` writes it (two-space indent), ``query`` first (issue #187 design D6), each hit's keys in D8's
  order with D8's nulls;
- every request the host received, in order: its method, its scheme, host, port and path, its query as ``parse_qs``
  decodes it (the order of two distinct query names aside, which no record fixes), and the ``Accept`` and
  ``X-GitHub-Api-Version`` it carried (``RecordedRequest.header``); and every request routed
  (``assert_every_request_routed``), so a request no route answers fails the row.

The forge's answers are static routes (``FakeGitHub.route``), one per page of a search. A search's first page is asked
for with D4's ``q`` and ``per_page=100``, each later page at the ``link`` ``rel="next"`` target the page before names,
and every page but an AC-2.6 row's unusable one is an object holding ``total_count``, ``incomplete_results`` and
``items``, the response schema's required keys (D4). The item search (``search/issues-and-pull-requests``) is sent
with ``Accept: application/vnd.github.text-match+json``, the commit search (``search/commits``), ``issues/get-comment``
and ``issues/list-comments`` with their records' ``application/vnd.github+json``, each with ``X-GitHub-Api-Version:
2022-11-28``. ``list_failure`` answers a search whose first page fails, a static route a later page or an
``issues/get-comment`` or ``issues/list-comments`` read that fails, and a page past the last one a row expects has no
route.

Rows by criterion: AC-1.1 the two item searches ``is:issue`` then ``is:pull-request`` with no ``--kind``, both sent with
``--limit 1`` while the first holds more hits; AC-1.2 one search per ``--kind``; AC-1.3 D4's hits of an item and its
text matches (a comment-only match alone, one comment hit per distinct comment id in first-appearance order, an item
with no text match or no ``text_matches`` key, an item with a null ``user``, ``issues/get-comment`` read for each
printed comment hit only); AC-1.4 each filter alone and all four together, in ``q`` and checked again on every answered
item (``Filters.admits`` with casefolding, inclusive created ends), an ``--author`` holding a space and a ``--label``
holding ``"`` printing no hit, a null ``user`` matching no ``--author``; AC-2.2 every row of D7's GitHub column; AC-2.3
and AC-2.4 exit 0 and exit 10; AC-2.5 the refusals, exit 2 with no request; AC-2.6 an error answer from a first page, a
later page, ``issues/get-comment`` and the commit search, and an answer of HTTP 200 D4 cannot read (a search page or an
item of another shape, a ``created_at`` that is no time under a created end), exit 1 with nothing on standard output
and no later request; AC-2.7 every kind and filter exiting 0; AC-3.1 the round merge, every search's first page and no
page past the one holding the extra hit; AC-3.2 the cut ``--limit``, ``result_cap`` per search and at the cap page, and
``incomplete_results``; AC-3.3 a cut leaving the exit code; AC-4.1 and AC-4.2 the commit search.

Issue #159's rows (``.claude/specs/issue-159-quoted-search-comment-hit/change.md``), each named by its first #159
criterion and run by the test of the #84 criterion it also names (AC-1.3, AC-1.4 or AC-2.6), hold an item whose text
match names no object, as GitHub answers a quoted phrase only a comment holds (``unattributed_match``: ``object_type``
null, ``object_url`` the API root, ``matches`` empty, the ``fragment`` the phrase, ``\\x1f\\x1e`` and text no comment
holds); ``Comments`` answers ``issues/list-comments`` of its ``number``, ``per_page=100`` and later pages by ``link``.
AC-1 and AC-2: a comment hit for each comment holding the phrase, letters and digits casefolded (one re-wrapped, in
another case, with Markdown and an apostrophe; holders on two pages in answer order; a comment named by a comment
match and as a holder printed once, in first-naming order), its ``comment_url`` the answered ``html_url`` and no
``issues/get-comment`` read; UB-2: an ``issues/list-comments`` read that fails, or answers a comment without an integer
``id``, exits 1 with nothing printed and no later request; UB-3: a phrase no comment holds (one ``body`` null), or of
no letter or digit (one ``fragment`` null), keeps the item hit; UB-4: an item the filters drop reads no comments.
Before issue #159's change the item hit printed and no ``issues/list-comments`` was sent, so the AC-1, AC-2, UB-2 and
UB-3 rows fail on an assertion and the UB-4 row passes.

Issue #187's rows (``.claude/specs/issue-187-quote-safe-text-channels/``, design.md D6 and D7), each named by its first
#187 criterion, run by tests of their own: every expected document holds ``query`` first, the search text the wrapper
built (AC-4.1, AC-4.3; UB-3 for every row above, a ``QUERY``-only request unchanged); ``--phrase`` sends the phrase
enclosed in ``"`` as one term of ``q``, after the free query and in the order given, from an argv holding no ``"``
(AC-1.1 to AC-1.3, AC-1.5); ``--query-file`` sends the text of a file the row writes in the project (AC-2.1); a phrase
holding ``"`` or not searchable exits 2 with no request and nothing printed, standard error holding argparse's
``argument --phrase:`` (AC-1.4); and ``USAGE_REFUSALS`` holds no source and ``QUERY`` with a ``--query-file`` naming a
file of a searchable query, which every refusal row writes (AC-2.4, AC-2.5). Before issue #187's change argparse
refuses ``--query-file`` and ``--phrase`` and the document holds no ``query``, so every row with a document and the
phrase refusals fail on an assertion and the ``USAGE_REFUSALS`` additions pass. The usage-entry test names both new
options.

Every vocabulary name, option string, query, header value and expected document is this module's own literal, never
read from the module under test; D9's docstring test alone reads the verb's option strings from the entry script's
parser (tasks.md rules). None of these rows is in ``github_wrapper_fixtures.CASES``, so the fork parity test never runs
them. No test opens a connection. While the verb is not written, argparse refuses ``issue search`` with exit 2, so a row
fails on its exit code, the AC-2.5 rows (exit 2, no request) pass by design, and the docstring test fails on its
assertion that the ``issue`` group holds ``search``.

Run: ``python scripts/run_tests.py test/test_github_api_issue_search.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple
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

# The criteria; every row's name starts with its first criterion, then ``/``.
AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_1_3 = "AC-1.3"
AC_1_4 = "AC-1.4"
AC_2_2 = "AC-2.2"
AC_2_3 = "AC-2.3"
AC_2_4 = "AC-2.4"
AC_2_5 = "AC-2.5"
AC_2_6 = "AC-2.6"
AC_2_7 = "AC-2.7"
AC_3_1 = "AC-3.1"
AC_3_2 = "AC-3.2"
AC_3_3 = "AC-3.3"
AC_4_1 = "AC-4.1"
AC_4_2 = "AC-4.2"
NAME_SEPARATOR = "/"
#: AC-5.1: every criterion of Requirements 1 to 4 but AC-2.1 (the contract test's parser comparison) has a row here
#: through ``main`` on the fake GitHub host.
MAIN_CASE_CRITERIA = (
    AC_1_1,
    AC_1_2,
    AC_1_3,
    AC_1_4,
    AC_2_2,
    AC_2_3,
    AC_2_4,
    AC_2_5,
    AC_2_6,
    AC_2_7,
    AC_3_1,
    AC_3_2,
    AC_3_3,
    AC_4_1,
    AC_4_2,
)
#: Issue #159's criteria (``.claude/specs/issue-159-quoted-search-comment-hit/change.md``): each of its rows names one
#: first, and also the criterion above whose test runs it (AC-1.3, AC-1.4 or AC-2.6).
ISSUE_159_AC_1 = "#159 AC-1"
ISSUE_159_AC_2 = "#159 AC-2"
ISSUE_159_UB_1 = "#159 UB-1"
ISSUE_159_UB_2 = "#159 UB-2"
ISSUE_159_UB_3 = "#159 UB-3"
ISSUE_159_UB_4 = "#159 UB-4"
#: Issue #187's criteria (``.claude/specs/issue-187-quote-safe-text-channels/requirements.md``): each of its rows names
#: one first.
ISSUE_187_AC_1_1 = "#187 AC-1.1"
ISSUE_187_AC_1_2 = "#187 AC-1.2"
ISSUE_187_AC_1_3 = "#187 AC-1.3"
ISSUE_187_AC_1_4 = "#187 AC-1.4"
ISSUE_187_AC_1_5 = "#187 AC-1.5"
ISSUE_187_AC_2_1 = "#187 AC-2.1"
ISSUE_187_AC_4_1 = "#187 AC-4.1"
ISSUE_187_AC_4_3 = "#187 AC-4.3"

# The verb (D1) and its arguments (D3).
ISSUE = "issue"
VERB_SEARCH = "search"
SEARCH = (ISSUE, VERB_SEARCH)
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
#: Issue #187's options (design D6): the free query read from a file, and a phrase, repeatable.
OPTION_QUERY_FILE = "--query-file"
OPTION_PHRASE = "--phrase"
ISSUE_187_OPTIONS = (OPTION_QUERY_FILE, OPTION_PHRASE)
KIND_ISSUE = "issue"
KIND_PR = "pr"
KIND_COMMIT = "commit"
#: argparse's own help option, which D9's usage entry need not name.
HELP_OPTIONS = frozenset({"-h", "--help"})
#: argparse's words naming the option a refusal is about (issue #187 AC-1.4).
PHRASE_REFUSAL = f"argument {OPTION_PHRASE}:"
#: An ANSI control sequence, removed from standard error before it is searched (Python 3.14 may colour argparse's).
ANSI_SEQUENCE = re.compile(pattern=r"\x1b\[[0-?]*[ -/]*[@-~]")

# The exit table as the search verb uses it (requirements.md glossary; D2): no 5.
EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_NO_HIT = 10
EXIT_TABLE = (EXIT_OK, EXIT_HOST_FAILURE, EXIT_USAGE, EXIT_NO_HIT)

# D8's document and hit keys, in D8's order, issue #187's ``query`` first (design D6), and its values.
KEY_QUERY = "query"
KEY_HITS = "hits"
KEY_CUT = "cut"
KEY_KIND = "kind"
KEY_NUMBER = "number"
KEY_STATE = "state"
KEY_SHA = "sha"
KEY_TITLE = "title"
KEY_URL = "url"
KEY_MATCHED = "matched"
KEY_COMMENT_ID = "comment_id"
KEY_COMMENT_URL = "comment_url"
DOCUMENT_KEYS = (KEY_QUERY, KEY_HITS, KEY_CUT)
HIT_KEYS = (
    KEY_KIND,
    KEY_NUMBER,
    KEY_STATE,
    KEY_SHA,
    KEY_TITLE,
    KEY_URL,
    KEY_MATCHED,
    KEY_COMMENT_ID,
    KEY_COMMENT_URL,
)
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"
# D7's state vocabulary.
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_MERGED = "merged"
# D6 step 4's cut names, in the order the driver lists them.
CUT_LIMIT = "--limit"
CUT_RESULT_CAP = "result_cap"
CUT_INCOMPLETE = "incomplete_results"

# The two GitHub searches and the comment read (D4): paths, media types and the API version their records name.
ITEM_SEARCH_PATH = "/search/issues"
COMMIT_SEARCH_PATH = "/search/commits"
ACCEPT_TEXT_MATCH = "application/vnd.github.text-match+json"
ACCEPT_JSON = "application/vnd.github+json"
API_VERSION = "2022-11-28"
HEADER_ACCEPT = "Accept"
HEADER_API_VERSION = "X-GitHub-Api-Version"
QUERY_Q = "q"
FIRST_PAGE = 1
#: ``conventions.md`` "Pagination": the largest ``per_page``, which D4 sends.
LARGEST_PAGE = 100
#: ``conventions.md`` "Result caps": a search answers at most 1,000 results.
RESULT_CAP = 1000

# The search item's fields beside the fixture module's (docs.github.com/en/rest/search/search, "Search issues and pull
# requests" and "Search commits", response schemas; "Text match metadata").
FIELD_ITEMS = "items"
FIELD_TOTAL_COUNT = fx.FIELD_TOTAL_COUNT
FIELD_INCOMPLETE_RESULTS = "incomplete_results"
FIELD_TEXT_MATCHES = "text_matches"
FIELD_OBJECT_URL = "object_url"
FIELD_OBJECT_TYPE = "object_type"
FIELD_PROPERTY = "property"
FIELD_FRAGMENT = "fragment"
FIELD_MATCHES = "matches"
FIELD_TEXT = "text"
FIELD_INDICES = "indices"
FIELD_CREATED_AT = "created_at"
FIELD_MERGED_AT = "merged_at"
FIELD_COMMIT = "commit"
OBJECT_ISSUE = "Issue"
OBJECT_ISSUE_COMMENT = "IssueComment"
PROPERTY_TITLE = "title"
PROPERTY_BODY = "body"

WEB_REPOSITORY = f"{fx.WEB_ORIGIN}/{fx.OWNER}/{fx.REPOSITORY}"
API_REPOSITORY = f"{fx.API_ORIGIN}{fx.REPOSITORY_PATH}"
#: Where a text match's ``object_url`` points: the repository by its id, as the docs' example ``object_url`` names it.
MATCH_ROOT = f"{fx.API_ORIGIN}/repositories/1300192"
MATCHED_WORD = "needle"
MATCH_FRAGMENT = "... the needle is here ..."
MATCH_INDICES = [8, 14]
#: Issue #159 probe comment: a text match on a quoted phrase only a comment holds names the API root as its
#: ``object_url``, and its ``fragment`` starts with the phrase followed by these two characters.
UNATTRIBUTED_OBJECT_URL = fx.API_ORIGIN
PHRASE_END = "\x1f\x1e"
#: What an unattributed match's ``fragment`` holds after ``PHRASE_END``: text no comment of a row holds, so a comment
#: holds the fragment's phrase only.
FRAGMENT_TAIL = " and the rest of an excerpt the search cut"
CREATED_AT = "2026-12-10T08:00:00Z"
ITEM_BODY = "A body the search may or may not have matched."
COMMENT_BODY = "The needle is in this comment."
MERGED_AT = "2026-12-05T09:00:00Z"

# The query and D4's ``q`` of each search, written out.
NEEDLE = "needle"
Q_ISSUES = "needle repo:o/r is:issue"
Q_PULLS = "needle repo:o/r is:pull-request"
Q_COMMITS = "needle repo:o/r"

# Issue #187 (design D6, D7): two phrases as given, each as ``q`` quotes it, and D4's ``q`` of each search, written out.
PHRASE = "forge intact"
OTHER_PHRASE = "quote safe"
PHRASE_TERM = '"forge intact"'
Q_PHRASE_ISSUES = '"forge intact" repo:o/r is:issue'
Q_PHRASE_PULLS = '"forge intact" repo:o/r is:pull-request'
NEEDLE_AND_PHRASES = 'needle "forge intact" "quote safe"'
Q_NEEDLE_AND_PHRASES_ISSUES = 'needle "forge intact" "quote safe" repo:o/r is:issue'
#: A query file in the project: a quoted term and a word, then the line end the reader drops (design D1).
QUERY_FILE = "query.txt"
QUERY_FILE_TEXT = '"forge intact" needle'
QUERY_FILE_ENCODING = "utf-8"
QUERY_FILE_LINE_END = "\n"
QUERY_FILES: Tuple[Tuple[str, bytes], ...] = (
    (QUERY_FILE, f"{QUERY_FILE_TEXT}{QUERY_FILE_LINE_END}".encode(encoding=QUERY_FILE_ENCODING)),
)
Q_QUERY_FILE_ISSUES = '"forge intact" needle repo:o/r is:issue'
#: The character a phrase may not hold (design D6).
PHRASE_QUOTE = '"'

#: An error answer of a search page: GitHub's 422.
SEARCH_FAILED = fx.error_reply(status=422, message="Validation Failed")
#: The longest excerpt of a standard output a failure message quotes.
EXCERPT = 600

Query = Dict[str, List[str]]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------------------------------------------------
# The forge's answers: search items, text matches, commits, comments
# ---------------------------------------------------------------------------------------------------------------------


def _text_match(*, object_url: str, object_type: str, matched_property: str) -> Dict[str, Any]:
    """One entry of an item's ``text_matches`` (docs.github.com "Text match metadata")."""
    return {
        FIELD_OBJECT_URL: object_url,
        FIELD_OBJECT_TYPE: object_type,
        FIELD_PROPERTY: matched_property,
        FIELD_FRAGMENT: MATCH_FRAGMENT,
        FIELD_MATCHES: [{FIELD_TEXT: MATCHED_WORD, FIELD_INDICES: list(MATCH_INDICES)}],
    }


def title_match(*, number: int) -> Dict[str, Any]:
    """A text match on the title of the item ``number``: it names no comment."""
    return _text_match(
        object_url=f"{MATCH_ROOT}/issues/{number}", object_type=OBJECT_ISSUE, matched_property=PROPERTY_TITLE
    )


def comment_match(*, comment_id: int) -> Dict[str, Any]:
    """A text match on the body of the issue comment ``comment_id``: it names that comment (D4 step 2)."""
    return _text_match(
        object_url=f"{MATCH_ROOT}/issues/comments/{comment_id}",
        object_type=OBJECT_ISSUE_COMMENT,
        matched_property=PROPERTY_BODY,
    )


def unattributed_match(*, phrase: str) -> Dict[str, Any]:
    """A text match that names no object, as GitHub answers a quoted phrase only a comment holds (issue #159 probe
    comment): ``object_type`` null, ``object_url`` the API root, ``property`` ``body``, ``matches`` empty, and a
    ``fragment`` of ``phrase``, ``PHRASE_END`` and ``FRAGMENT_TAIL``."""
    return {
        FIELD_OBJECT_URL: UNATTRIBUTED_OBJECT_URL,
        FIELD_OBJECT_TYPE: None,
        FIELD_PROPERTY: PROPERTY_BODY,
        FIELD_FRAGMENT: f"{phrase}{PHRASE_END}{FRAGMENT_TAIL}",
        FIELD_MATCHES: [],
    }


def _item(
    *,
    number: int,
    title: Optional[str],
    state: str,
    labels: Sequence[str],
    login: str,
    created_at: str,
    matches: Optional[Sequence[Mapping[str, Any]]],
    web_url: str,
) -> Dict[str, Any]:
    """A search item, cut to the fields D4 and D5 read and a few they never print; ``matches`` ``None`` gives one
    title match, ``()`` none."""
    chosen = (title_match(number=number),) if matches is None else matches
    return {
        fx.FIELD_URL: f"{API_REPOSITORY}/issues/{number}",
        fx.FIELD_HTML_URL: web_url,
        fx.FIELD_NUMBER: number,
        fx.FIELD_TITLE: f"Needle in item {number}" if title is None else title,
        fx.FIELD_STATE: state,
        fx.FIELD_USER: {fx.FIELD_LOGIN: login},
        fx.FIELD_LABELS: [{fx.FIELD_NAME: name} for name in labels],
        FIELD_CREATED_AT: created_at,
        fx.FIELD_BODY: ITEM_BODY,
        FIELD_TEXT_MATCHES: [dict(match) for match in chosen],
    }


def issue_item(
    *,
    number: int,
    title: Optional[str] = None,
    state: str = STATE_OPEN,
    labels: Sequence[str] = (),
    login: str = fx.USER_LOGIN,
    created_at: str = CREATED_AT,
    matches: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """An issue as the item search answers it: no ``pull_request``."""
    return _item(
        number=number,
        title=title,
        state=state,
        labels=labels,
        login=login,
        created_at=created_at,
        matches=matches,
        web_url=f"{WEB_REPOSITORY}/issues/{number}",
    )


def pull_item(
    *,
    number: int,
    title: Optional[str] = None,
    state: str = STATE_OPEN,
    merged_at: Optional[str] = None,
    labels: Sequence[str] = (),
    login: str = fx.USER_LOGIN,
    created_at: str = CREATED_AT,
    matches: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """A pull request as the item search answers it: its ``pull_request`` holds ``merged_at``."""
    web_url = f"{WEB_REPOSITORY}/pull/{number}"
    item = _item(
        number=number,
        title=title,
        state=state,
        labels=labels,
        login=login,
        created_at=created_at,
        matches=matches,
        web_url=web_url,
    )
    item[fx.FIELD_PULL_REQUEST] = {
        fx.FIELD_URL: f"{API_REPOSITORY}/pulls/{number}",
        fx.FIELD_HTML_URL: web_url,
        FIELD_MERGED_AT: merged_at,
    }
    return item


def commit_item(*, sha: str, message: str) -> Dict[str, Any]:
    """A commit as the commit search answers it, cut to the fields D4 reads and a few it never prints."""
    return {
        fx.FIELD_SHA: sha,
        fx.FIELD_URL: f"{API_REPOSITORY}/commits/{sha}",
        fx.FIELD_HTML_URL: f"{WEB_REPOSITORY}/commit/{sha}",
        FIELD_COMMIT: {fx.FIELD_MESSAGE: message},
    }


def comment_entry(*, comment_id: int, item: Mapping[str, Any]) -> Dict[str, Any]:
    """The issue comment ``comment_id`` on ``item`` as ``issues/get-comment`` answers it, its ``html_url`` the web URL
    D4's ``complete`` takes."""
    return {
        fx.FIELD_ID: comment_id,
        fx.FIELD_BODY: COMMENT_BODY,
        fx.FIELD_USER: {fx.FIELD_LOGIN: fx.USER_LOGIN},
        fx.FIELD_HTML_URL: f"{item[fx.FIELD_HTML_URL]}#issuecomment-{comment_id}",
    }


# ---------------------------------------------------------------------------------------------------------------------
# The expected document (D7, D8)
# ---------------------------------------------------------------------------------------------------------------------


def item_hit(*, item: Mapping[str, Any], kind: str, state: str = STATE_OPEN) -> Dict[str, Any]:
    """D8's item hit of ``item``: its number, ``state``, title and web URL, ``matched`` ``title_or_body``."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: item[fx.FIELD_NUMBER],
        KEY_STATE: state,
        KEY_SHA: None,
        KEY_TITLE: item[fx.FIELD_TITLE],
        KEY_URL: item[fx.FIELD_HTML_URL],
        KEY_MATCHED: MATCHED_TITLE_OR_BODY,
        KEY_COMMENT_ID: None,
        KEY_COMMENT_URL: None,
    }


def comment_hit(
    *, item: Mapping[str, Any], comment: Mapping[str, Any], kind: str, state: str = STATE_OPEN
) -> Dict[str, Any]:
    """D8's comment hit of ``comment`` on ``item``: its item's number, ``state``, title and web URL, ``matched``
    ``comment``, the comment's id and the ``html_url`` ``issues/get-comment`` or ``issues/list-comments`` answered."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: item[fx.FIELD_NUMBER],
        KEY_STATE: state,
        KEY_SHA: None,
        KEY_TITLE: item[fx.FIELD_TITLE],
        KEY_URL: item[fx.FIELD_HTML_URL],
        KEY_MATCHED: MATCHED_COMMENT,
        KEY_COMMENT_ID: comment[fx.FIELD_ID],
        KEY_COMMENT_URL: comment[fx.FIELD_HTML_URL],
    }


def commit_hit(*, commit: Mapping[str, Any], title: str) -> Dict[str, Any]:
    """D8's commit hit of ``commit``: its SHA, ``title`` (the first line of its message), its ``html_url``, ``matched``
    ``message``, and null for every item key."""
    return {
        KEY_KIND: KIND_COMMIT,
        KEY_NUMBER: None,
        KEY_STATE: None,
        KEY_SHA: commit[fx.FIELD_SHA],
        KEY_TITLE: title,
        KEY_URL: commit[fx.FIELD_HTML_URL],
        KEY_MATCHED: MATCHED_MESSAGE,
        KEY_COMMENT_ID: None,
        KEY_COMMENT_URL: None,
    }


def document_of(
    *, query: str = NEEDLE, hits: Sequence[Mapping[str, Any]] = (), cut: Sequence[str] = ()
) -> Dict[str, Any]:
    """D8's document: issue #187's ``query`` first, the search text the wrapper built (design D6), then the printed
    hits, then the cut."""
    return {KEY_QUERY: query, KEY_HITS: [dict(hit) for hit in hits], KEY_CUT: list(cut)}


# ---------------------------------------------------------------------------------------------------------------------
# The requests, as the oracle compares them, and the searches' routes
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Sent:
    """A request as the oracle compares it: its method, where it went (``github_wrapper_fixtures.Endpoint``: scheme,
    userinfo, host, port, path), its decoded query, and the ``Accept`` and ``X-GitHub-Api-Version`` it carried."""

    method: str
    endpoint: Any
    query: Query
    accept: Optional[str]
    api_version: Optional[str]


def sent_get(*, path: str, query: Mapping[str, Any], accept: str) -> Sent:
    """The ``GET`` of ``path`` on the API host with ``query``, ``accept`` and D4's API version."""
    return Sent(
        method=fx.METHOD_GET,
        endpoint=fx.Endpoint.of(url=f"{fx.API_ORIGIN}{path}"),
        query=fx.query_of(values=query),
        accept=accept,
        api_version=API_VERSION,
    )


def recorded(*, requests: Sequence[Any]) -> List[Sent]:
    """Each request the fake host received, in order, as a ``Sent``."""
    return [
        Sent(
            method=request.method,
            endpoint=fx.Endpoint.of(url=request.url),
            query=request.query,
            accept=request.header(name=HEADER_ACCEPT),
            api_version=request.header(name=HEADER_API_VERSION),
        )
        for request in requests
    ]


def described(*, requests: Sequence[Any]) -> List[str]:
    """Each request received, in order, as its method, URL, ``Accept`` and API version: a failure message's account."""
    return [
        f"{request.method} {request.url} Accept={request.header(name=HEADER_ACCEPT)} "
        f"{HEADER_API_VERSION}={request.header(name=HEADER_API_VERSION)}"
        for request in requests
    ]


@dataclass(frozen=True)
class Page:
    """One page a search answers: its items, and whether it answers ``incomplete_results`` true."""

    items: Tuple[Mapping[str, Any], ...] = ()
    incomplete: bool = False


def page_of(*, items: Sequence[Mapping[str, Any]] = (), incomplete: bool = False) -> Page:
    """A page holding ``items``."""
    return Page(items=tuple(items), incomplete=incomplete)


@dataclass(frozen=True)
class Search:
    """One forge search of a row: its record's path, its ``q``, the ``Accept`` it is sent with, and its pages in order.

    Every page answers the same ``total_count``, the number of items over all pages unless ``total_count`` is given.
    Each page but the last links the next with a ``link`` ``rel="next"``; with ``links_past_the_last``, the last page
    links one more, which no route of this search answers.
    """

    path: str
    q: str
    accept: str
    pages: Tuple[Page, ...]
    total_count: Optional[int] = None
    links_past_the_last: bool = False

    def query(self, *, page: int) -> Dict[str, Any]:
        """The query of page ``page``: D4's ``q`` and ``per_page`` on the first, then the ``page`` the link names."""
        query: Dict[str, Any] = {QUERY_Q: self.q, fx.QUERY_PER_PAGE: LARGEST_PAGE}
        if page > FIRST_PAGE:
            query[fx.QUERY_PAGE] = page
        return query

    def page_url(self, *, page: int) -> str:
        """The absolute URL of page ``page``: what a ``link`` names, followed as given."""
        return f"{fx.API_ORIGIN}{self.path}?{urlencode(query=self.query(page=page))}"

    def body(self, *, page: Page) -> Dict[str, Any]:
        """``page`` as the search answers it: ``total_count``, ``incomplete_results`` and ``items``."""
        total = sum(len(each.items) for each in self.pages) if self.total_count is None else self.total_count
        return {
            FIELD_TOTAL_COUNT: total,
            FIELD_INCOMPLETE_RESULTS: page.incomplete,
            FIELD_ITEMS: [dict(item) for item in page.items],
        }

    def routes(self) -> Tuple[Any, ...]:
        """One static route per page, each answering its page with a ``link`` to the next where one follows."""
        routes = []
        for index in range(len(self.pages)):
            number = index + FIRST_PAGE
            headers: Dict[str, str] = {}
            if number < len(self.pages) or self.links_past_the_last:
                headers[fx.HEADER_LINK] = f'<{self.page_url(page=number + 1)}>; rel="next"'
            routes.append(
                fx.StaticRouteSpec(
                    method=fx.METHOD_GET,
                    url=self.path,
                    query=self.query(page=number),
                    replies=(fx.Reply(body=self.body(page=self.pages[index]), headers=headers),),
                )
            )
        return tuple(routes)

    def failing_page(self, *, page: int, reply: Any) -> Any:
        """A static route answering page ``page`` with ``reply``."""
        return fx.StaticRouteSpec(method=fx.METHOD_GET, url=self.path, query=self.query(page=page), replies=(reply,))

    def failing_first_page(self, *, reply: Any) -> Any:
        """``list_failure``: every page of this search's ``q`` answered with ``reply``."""
        return fx.ListFailureRouteSpec(url=self.path, failure=reply, query={QUERY_Q: self.q})

    def sent_page(self, *, page: int) -> Sent:
        """The request for page ``page``."""
        return sent_get(path=self.path, query=self.query(page=page), accept=self.accept)

    def sent(self, *, pages: int) -> Tuple[Sent, ...]:
        """The requests for the first ``pages`` pages, in order."""
        return tuple(self.sent_page(page=index + FIRST_PAGE) for index in range(pages))


def item_search(
    *,
    q: str,
    pages: Sequence[Page] = (),
    total_count: Optional[int] = None,
    links_past_the_last: bool = False,
) -> Search:
    """An item search (``search/issues-and-pull-requests``), sent with the text-match ``Accept``."""
    return Search(
        path=ITEM_SEARCH_PATH,
        q=q,
        accept=ACCEPT_TEXT_MATCH,
        pages=tuple(pages),
        total_count=total_count,
        links_past_the_last=links_past_the_last,
    )


def commit_search(*, pages: Sequence[Page] = (), total_count: Optional[int] = None) -> Search:
    """The commit search (``search/commits``), sent with its record's ``Accept``."""
    return Search(path=COMMIT_SEARCH_PATH, q=Q_COMMITS, accept=ACCEPT_JSON, pages=tuple(pages), total_count=total_count)


def comment_path(*, comment: Mapping[str, Any]) -> str:
    """The path of ``issues/get-comment`` for ``comment``."""
    return f"{fx.REPOSITORY_PATH}/issues/comments/{comment[fx.FIELD_ID]}"


def comment_route(*, comment: Mapping[str, Any], reply: Optional[Any] = None) -> Any:
    """``issues/get-comment`` of ``comment``, answered with it, or with ``reply``."""
    answer = fx.Reply(body=dict(comment)) if reply is None else reply
    return fx.StaticRouteSpec(method=fx.METHOD_GET, url=comment_path(comment=comment), replies=(answer,))


def comment_sent(*, comment: Mapping[str, Any]) -> Sent:
    """The ``issues/get-comment`` read of ``comment``, with its record's ``Accept``."""
    return sent_get(path=comment_path(comment=comment), query={}, accept=ACCEPT_JSON)


@dataclass(frozen=True)
class Comments:
    """``issues/list-comments`` of the item ``number`` as a row answers it (docs.github.com/en/rest/issues/comments
    "List issue comments": a list of issue comments by ascending id, a pull request's too): its pages in order, each a
    list of comments. The first page is asked for with ``per_page=100``, each later one at the ``link`` ``rel="next"``
    target the page before names; every page but the last links the next."""

    number: int
    pages: Tuple[Tuple[Mapping[str, Any], ...], ...]

    @property
    def path(self) -> str:
        """The path of ``issues/list-comments`` of the item."""
        return f"{fx.REPOSITORY_PATH}/issues/{self.number}/comments"

    def query(self, *, page: int) -> Dict[str, Any]:
        """The query of page ``page``: ``per_page`` on the first, then the ``page`` the link names."""
        query: Dict[str, Any] = {fx.QUERY_PER_PAGE: LARGEST_PAGE}
        if page > FIRST_PAGE:
            query[fx.QUERY_PAGE] = page
        return query

    def page_url(self, *, page: int) -> str:
        """The absolute URL of page ``page``: what a ``link`` names, followed as given."""
        return f"{fx.API_ORIGIN}{self.path}?{urlencode(query=self.query(page=page))}"

    def routes(self) -> Tuple[Any, ...]:
        """One static route per page, each answering its comments with a ``link`` to the next where one follows."""
        routes: List[Any] = []
        for index, comments in enumerate(self.pages):
            number = index + FIRST_PAGE
            headers: Dict[str, str] = {}
            if number < len(self.pages):
                headers[fx.HEADER_LINK] = f'<{self.page_url(page=number + 1)}>; rel="next"'
            routes.append(
                fx.StaticRouteSpec(
                    method=fx.METHOD_GET,
                    url=self.path,
                    query=self.query(page=number),
                    replies=(fx.Reply(body=[dict(comment) for comment in comments], headers=headers),),
                )
            )
        return tuple(routes)

    def failing_page(self, *, page: int, reply: Any) -> Any:
        """A static route answering page ``page`` with ``reply``."""
        return fx.StaticRouteSpec(method=fx.METHOD_GET, url=self.path, query=self.query(page=page), replies=(reply,))

    def sent_page(self, *, page: int) -> Sent:
        """The request for page ``page``, with its record's ``Accept``."""
        return sent_get(path=self.path, query=self.query(page=page), accept=ACCEPT_JSON)

    def sent(self) -> Tuple[Sent, ...]:
        """The requests for every page, in order."""
        return tuple(self.sent_page(page=index + FIRST_PAGE) for index in range(len(self.pages)))


def comments_of(*, item: Mapping[str, Any], pages: Sequence[Sequence[Mapping[str, Any]]]) -> Comments:
    """``issues/list-comments`` of ``item``, answering ``pages`` in order."""
    return Comments(number=item[fx.FIELD_NUMBER], pages=tuple(tuple(page) for page in pages))


# ---------------------------------------------------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SearchCase:
    """One row: ``argv`` run through ``main`` against a fake host holding ``routes``, in a project holding ``files``
    (each a name and its bytes); it exits ``exit_code``, writes ``document`` (``None``: nothing) to standard output,
    writes each of ``stderr_holds`` to standard error, and sends exactly ``sent``, in order. ``criteria`` are the
    criteria the row proves, the first one naming it."""

    name: str
    criteria: Tuple[str, ...]
    argv: Tuple[str, ...]
    exit_code: int
    document: Optional[Mapping[str, Any]]
    routes: Tuple[Any, ...]
    sent: Tuple[Sent, ...]
    files: Tuple[Tuple[str, bytes], ...] = ()
    stderr_holds: Tuple[str, ...] = ()

    @property
    def stdout(self) -> str:
        """The standard output expected: D8's document as ``print_json`` writes it, or nothing."""
        return "" if self.document is None else str(fx.printed_json(value=self.document))


def case_name(case: SearchCase) -> str:
    """The test id of a row."""
    return case.name


def search_case(
    *,
    criteria: Sequence[str],
    slug: str,
    arguments: Sequence[str],
    exit_code: int,
    document: Optional[Mapping[str, Any]] = None,
    routes: Sequence[Any] = (),
    sent: Sequence[Sent] = (),
    files: Sequence[Tuple[str, bytes]] = (),
    stderr_holds: Sequence[str] = (),
) -> SearchCase:
    """A row of ``issue search <arguments>`` named ``<first criterion>/exit-<code>/<slug>``."""
    return SearchCase(
        name=f"{criteria[0]}{NAME_SEPARATOR}exit-{exit_code}{NAME_SEPARATOR}{slug}",
        criteria=tuple(criteria),
        argv=(*SEARCH, *arguments),
        exit_code=exit_code,
        document=document,
        routes=tuple(routes),
        sent=tuple(sent),
        files=tuple(files),
        stderr_holds=tuple(stderr_holds),
    )


OPEN_ISSUE = issue_item(number=5, title="The parser drops the needle")
OPEN_PULL = pull_item(number=7, title="Thread the needle through the parser")
ISSUES = tuple(issue_item(number=number) for number in (21, 22, 23, 24))
PULLS = tuple(pull_item(number=number) for number in (31, 32))


def _one_hit_each() -> Tuple[Search, Search]:
    """The two item searches, each answering one item on one page."""
    return (
        item_search(q=Q_ISSUES, pages=(page_of(items=(OPEN_ISSUE,)),)),
        item_search(q=Q_PULLS, pages=(page_of(items=(OPEN_PULL,)),)),
    )


def _search_cases() -> Tuple[SearchCase, ...]:
    """AC-1.1, AC-1.2, AC-2.3, AC-2.4: the item searches sent, by kind, and the exit codes 0 and 10."""
    issues, pulls = _one_hit_each()
    two_issues = item_search(q=Q_ISSUES, pages=(page_of(items=ISSUES[:2]),))
    empty_issues = item_search(q=Q_ISSUES, pages=(page_of(),))
    empty_pulls = item_search(q=Q_PULLS, pages=(page_of(),))
    both = (*issues.routes(), *pulls.routes())
    return (
        search_case(
            criteria=(AC_1_1, AC_2_3),
            slug="both-item-searches-one-hit-each",
            arguments=(NEEDLE,),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(item_hit(item=OPEN_ISSUE, kind=KIND_ISSUE), item_hit(item=OPEN_PULL, kind=KIND_PR))
            ),
            routes=both,
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1)),
        ),
        search_case(
            criteria=(AC_1_1, AC_3_2),
            slug="both-sent-with-limit-one-while-the-first-holds-more",
            arguments=(NEEDLE, OPTION_LIMIT, "1"),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=ISSUES[0], kind=KIND_ISSUE),), cut=(CUT_LIMIT,)),
            routes=(*two_issues.routes(), *pulls.routes()),
            sent=(*two_issues.sent(pages=1), *pulls.sent(pages=1)),
        ),
        search_case(
            criteria=(AC_1_2, AC_2_7),
            slug="kind-issue-sends-the-issue-search-only",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=OPEN_ISSUE, kind=KIND_ISSUE),)),
            routes=both,
            sent=issues.sent(pages=1),
        ),
        search_case(
            criteria=(AC_1_2, AC_2_7),
            slug="kind-pr-sends-the-pull-request-search-only",
            arguments=(NEEDLE, OPTION_KIND, KIND_PR),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=OPEN_PULL, kind=KIND_PR),)),
            routes=both,
            sent=pulls.sent(pages=1),
        ),
        search_case(
            criteria=(AC_2_4,),
            slug="no-hit-in-either-search",
            arguments=(NEEDLE,),
            exit_code=EXIT_NO_HIT,
            document=document_of(),
            routes=(*empty_issues.routes(), *empty_pulls.routes()),
            sent=(*empty_issues.sent(pages=1), *empty_pulls.sent(pages=1)),
        ),
    )


# AC-1.3: items and their text matches.
COMMENTED_ISSUE = issue_item(
    number=8, title="An unrelated title", matches=(comment_match(comment_id=901), comment_match(comment_id=901))
)
COMMENT_901 = comment_entry(comment_id=901, item=COMMENTED_ISSUE)
MIXED_ISSUE = issue_item(
    number=9,
    matches=(
        title_match(number=9),
        comment_match(comment_id=903),
        comment_match(comment_id=902),
        comment_match(comment_id=903),
    ),
)
COMMENT_902 = comment_entry(comment_id=902, item=MIXED_ISSUE)
COMMENT_903 = comment_entry(comment_id=903, item=MIXED_ISSUE)
UNMATCHED_ISSUE = issue_item(number=10, matches=())
COMMENTED_PULL = pull_item(number=12, matches=(title_match(number=12), comment_match(comment_id=904)))
COMMENT_904 = comment_entry(comment_id=904, item=COMMENTED_PULL)
TWO_COMMENTS_ISSUE = issue_item(
    number=13, title="Two comments hold it", matches=(comment_match(comment_id=905), comment_match(comment_id=906))
)
COMMENT_905 = comment_entry(comment_id=905, item=TWO_COMMENTS_ISSUE)
COMMENT_906 = comment_entry(comment_id=906, item=TWO_COMMENTS_ISSUE)


def _issues_answering(*, items: Sequence[Mapping[str, Any]]) -> Search:
    """The issue search answering ``items`` on one page."""
    return item_search(q=Q_ISSUES, pages=(page_of(items=items),))


def _hit_cases() -> Tuple[SearchCase, ...]:
    """AC-1.3 (D4): one item hit when some text match names no comment or there is none, then one comment hit per
    distinct comment id in first-appearance order, each completed by ``issues/get-comment``, for printed hits only."""
    commented = _issues_answering(items=(COMMENTED_ISSUE,))
    mixed = _issues_answering(items=(MIXED_ISSUE,))
    unmatched = _issues_answering(items=(UNMATCHED_ISSUE,))
    two_comments = _issues_answering(items=(TWO_COMMENTS_ISSUE,))
    pulls = item_search(q=Q_PULLS, pages=(page_of(items=(COMMENTED_PULL,)),))
    return (
        search_case(
            criteria=(AC_1_3,),
            slug="a-comment-only-match-prints-its-comment-hit-alone",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(hits=(comment_hit(item=COMMENTED_ISSUE, comment=COMMENT_901, kind=KIND_ISSUE),)),
            routes=(*commented.routes(), comment_route(comment=COMMENT_901)),
            sent=(*commented.sent(pages=1), comment_sent(comment=COMMENT_901)),
        ),
        search_case(
            criteria=(AC_1_3, AC_2_2),
            slug="the-item-hit-then-one-comment-hit-per-distinct-id",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(
                    item_hit(item=MIXED_ISSUE, kind=KIND_ISSUE),
                    comment_hit(item=MIXED_ISSUE, comment=COMMENT_903, kind=KIND_ISSUE),
                    comment_hit(item=MIXED_ISSUE, comment=COMMENT_902, kind=KIND_ISSUE),
                )
            ),
            routes=(*mixed.routes(), comment_route(comment=COMMENT_902), comment_route(comment=COMMENT_903)),
            sent=(*mixed.sent(pages=1), comment_sent(comment=COMMENT_903), comment_sent(comment=COMMENT_902)),
        ),
        search_case(
            criteria=(AC_1_3,),
            slug="an-item-with-no-text-match-prints-its-item-hit",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=UNMATCHED_ISSUE, kind=KIND_ISSUE),)),
            routes=unmatched.routes(),
            sent=unmatched.sent(pages=1),
        ),
        search_case(
            criteria=(AC_1_3,),
            slug="comment-hits-of-both-kinds-in-round-order",
            arguments=(NEEDLE,),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(
                    comment_hit(item=COMMENTED_ISSUE, comment=COMMENT_901, kind=KIND_ISSUE),
                    item_hit(item=COMMENTED_PULL, kind=KIND_PR),
                    comment_hit(item=COMMENTED_PULL, comment=COMMENT_904, kind=KIND_PR),
                )
            ),
            routes=(
                *commented.routes(),
                *pulls.routes(),
                comment_route(comment=COMMENT_901),
                comment_route(comment=COMMENT_904),
            ),
            sent=(
                *commented.sent(pages=1),
                *pulls.sent(pages=1),
                comment_sent(comment=COMMENT_901),
                comment_sent(comment=COMMENT_904),
            ),
        ),
        search_case(
            criteria=(AC_1_3, AC_3_1),
            slug="a-comment-hit-past-the-limit-is-not-read",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, "1"),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(comment_hit(item=TWO_COMMENTS_ISSUE, comment=COMMENT_905, kind=KIND_ISSUE),), cut=(CUT_LIMIT,)
            ),
            routes=(*two_comments.routes(), comment_route(comment=COMMENT_905), comment_route(comment=COMMENT_906)),
            sent=(*two_comments.sent(pages=1), comment_sent(comment=COMMENT_905)),
        ),
    )


# AC-1.4: the filters, in ``q`` and on every answered item.
LABEL_SPACED = "help wanted"
AUTHOR_LOGIN = "octocat"
OTHER_LOGIN = "hubot"
Q_LABEL = 'needle repo:o/r is:issue label:"help wanted"'
Q_AUTHOR = "needle repo:o/r is:issue author:octocat"
CREATED_FROM_OFFSET = "2026-12-01T02:00:00+02:00"
Q_CREATED_FROM = "needle repo:o/r is:issue created:>=2026-12-01T00:00:00+00:00"
CREATED_TO_DATE = "2026-12-19"
Q_CREATED_TO = "needle repo:o/r is:issue created:<=2026-12-19T23:59:59+00:00"
CREATED_FROM_DATE = "2026-12-01"
CREATED_TO_Z = "2026-12-19T23:59:59Z"
Q_EVERY_FILTER_ISSUES = (
    'needle repo:o/r is:issue label:"help wanted" author:octocat '
    "created:2026-12-01T00:00:00+00:00..2026-12-19T23:59:59+00:00"
)
Q_EVERY_FILTER_PULLS = (
    'needle repo:o/r is:pull-request label:"help wanted" author:octocat '
    "created:2026-12-01T00:00:00+00:00..2026-12-19T23:59:59+00:00"
)
#: An ``--author`` holding a space: GitHub reads its second word as a further term.
AUTHOR_SPACED = "octo cat"
Q_AUTHOR_SPACED = "needle repo:o/r is:issue author:octo cat"
#: A ``--label`` holding ``"``: GitHub reads what follows the second quote as a further qualifier.
LABEL_QUOTED = 'bug" label:"wontfix'
Q_LABEL_QUOTED = 'needle repo:o/r is:issue label:"bug" label:"wontfix"'


def _filter_case(
    *, slug: str, arguments: Sequence[str], q: str, admitted: Mapping[str, Any], dropped: Mapping[str, Any]
) -> SearchCase:
    """``issue search needle --kind issue`` with one filter: ``q`` carries its qualifier, and of the two items the
    search answers, ``admitted`` prints and ``dropped``, outside the filter, does not."""
    issues = item_search(q=q, pages=(page_of(items=(admitted, dropped)),))
    return search_case(
        criteria=(AC_1_4, AC_2_7),
        slug=slug,
        arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, *arguments),
        exit_code=EXIT_OK,
        document=document_of(hits=(item_hit(item=admitted, kind=KIND_ISSUE),)),
        routes=issues.routes(),
        sent=issues.sent(pages=1),
    )


def _forced_drop_case(*, slug: str, arguments: Sequence[str], q: str, item: Mapping[str, Any]) -> SearchCase:
    """A filter value GitHub reads as further terms: ``q`` carries it as written, the search answers ``item``, which
    the filter does not admit, and no hit prints (exit 10), as on GitLab."""
    issues = item_search(q=q, pages=(page_of(items=(item,)),))
    return search_case(
        criteria=(AC_1_4,),
        slug=slug,
        arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, *arguments),
        exit_code=EXIT_NO_HIT,
        document=document_of(),
        routes=issues.routes(),
        sent=issues.sent(pages=1),
    )


def _every_filter_case() -> SearchCase:
    """All four filters with no ``--kind``: both item searches carry every qualifier, the created range as
    ``<from>..<to>``; the issue the author filter refuses does not print."""
    admitted_issue = issue_item(number=49, labels=(LABEL_SPACED,), login=AUTHOR_LOGIN)
    other_author = issue_item(number=50, labels=(LABEL_SPACED,), login=OTHER_LOGIN)
    admitted_pull = pull_item(number=51, labels=(LABEL_SPACED,), login=AUTHOR_LOGIN)
    issues = item_search(q=Q_EVERY_FILTER_ISSUES, pages=(page_of(items=(admitted_issue, other_author)),))
    pulls = item_search(q=Q_EVERY_FILTER_PULLS, pages=(page_of(items=(admitted_pull,)),))
    return search_case(
        criteria=(AC_1_4, AC_2_7),
        slug="every-filter-on-both-item-searches",
        arguments=(
            *(NEEDLE, OPTION_LABEL, LABEL_SPACED, OPTION_AUTHOR, AUTHOR_LOGIN),
            *(OPTION_CREATED_FROM, CREATED_FROM_DATE, OPTION_CREATED_TO, CREATED_TO_Z),
        ),
        exit_code=EXIT_OK,
        document=document_of(
            hits=(item_hit(item=admitted_issue, kind=KIND_ISSUE), item_hit(item=admitted_pull, kind=KIND_PR))
        ),
        routes=(*issues.routes(), *pulls.routes()),
        sent=(*issues.sent(pages=1), *pulls.sent(pages=1)),
    )


def _filter_cases() -> Tuple[SearchCase, ...]:
    """AC-1.4 (D4, D5): each filter alone, then all four; a label and an author in another case admitted (GitHub's
    qualifiers are not case sensitive), both created ends inclusive; a value GitHub reads as further terms prints no
    item outside the filter."""
    return (
        _filter_case(
            slug="label-in-another-case-admitted",
            arguments=(OPTION_LABEL, LABEL_SPACED),
            q=Q_LABEL,
            admitted=issue_item(number=41, labels=("Help Wanted",)),
            dropped=issue_item(number=42, labels=("wontfix",)),
        ),
        _filter_case(
            slug="author-in-another-case-admitted",
            arguments=(OPTION_AUTHOR, AUTHOR_LOGIN),
            q=Q_AUTHOR,
            admitted=issue_item(number=43, login="OctoCat"),
            dropped=issue_item(number=44, login=OTHER_LOGIN),
        ),
        _filter_case(
            slug="created-from-an-offset-its-instant-included",
            arguments=(OPTION_CREATED_FROM, CREATED_FROM_OFFSET),
            q=Q_CREATED_FROM,
            admitted=issue_item(number=45, created_at="2026-12-01T00:00:00Z"),
            dropped=issue_item(number=46, created_at="2026-11-30T23:59:59Z"),
        ),
        _filter_case(
            slug="created-to-a-date-its-last-second-included",
            arguments=(OPTION_CREATED_TO, CREATED_TO_DATE),
            q=Q_CREATED_TO,
            admitted=issue_item(number=47, created_at="2026-12-19T23:59:59Z"),
            dropped=issue_item(number=48, created_at="2026-12-20T00:00:00Z"),
        ),
        _every_filter_case(),
        _forced_drop_case(
            slug="an-author-holding-a-space-prints-no-other-author",
            arguments=(OPTION_AUTHOR, AUTHOR_SPACED),
            q=Q_AUTHOR_SPACED,
            item=issue_item(number=52, login="octo"),
        ),
        _forced_drop_case(
            slug="a-label-holding-a-quote-prints-no-other-label",
            arguments=(OPTION_LABEL, LABEL_QUOTED),
            q=Q_LABEL_QUOTED,
            item=issue_item(number=53, labels=("bug", "wontfix")),
        ),
    )


def with_field(*, mapping: Mapping[str, Any], name: str, value: Any) -> Dict[str, Any]:
    """A copy of ``mapping`` (a search item or page) answering ``value`` under ``name``."""
    changed = dict(mapping)
    changed[name] = value
    return changed


def without_field(*, mapping: Mapping[str, Any], name: str) -> Dict[str, Any]:
    """A copy of ``mapping`` (a search item or page) answered without ``name``."""
    return {key: value for key, value in mapping.items() if key != name}


# AC-1.3, AC-1.4 (D4): a null ``user`` and an absent ``text_matches`` are fields the item may answer, not errors.
NULL_USER_ISSUE = with_field(
    mapping=issue_item(number=81, matches=(title_match(number=81), comment_match(comment_id=907))),
    name=fx.FIELD_USER,
    value=None,
)
COMMENT_907 = comment_entry(comment_id=907, item=NULL_USER_ISSUE)
NO_TEXT_MATCHES_ISSUE = without_field(mapping=issue_item(number=82), name=FIELD_TEXT_MATCHES)


def _absent_field_cases() -> Tuple[SearchCase, ...]:
    """AC-1.3, AC-1.4 (D4): a null ``user`` names no author, so without ``--author`` the item's hits print as any
    item's do, and with ``--author`` no hit prints from it; an item answered with no ``text_matches`` key prints its
    item hit."""
    null_user = _issues_answering(items=(NULL_USER_ISSUE,))
    null_user_by_author = item_search(q=Q_AUTHOR, pages=(page_of(items=(NULL_USER_ISSUE,)),))
    no_text_matches = _issues_answering(items=(NO_TEXT_MATCHES_ISSUE,))
    kind_issue = (NEEDLE, OPTION_KIND, KIND_ISSUE)
    return (
        search_case(
            criteria=(AC_1_3,),
            slug="an-item-with-a-null-user-prints-its-hits",
            arguments=kind_issue,
            exit_code=EXIT_OK,
            document=document_of(
                hits=(
                    item_hit(item=NULL_USER_ISSUE, kind=KIND_ISSUE),
                    comment_hit(item=NULL_USER_ISSUE, comment=COMMENT_907, kind=KIND_ISSUE),
                )
            ),
            routes=(*null_user.routes(), comment_route(comment=COMMENT_907)),
            sent=(*null_user.sent(pages=1), comment_sent(comment=COMMENT_907)),
        ),
        search_case(
            criteria=(AC_1_4,),
            slug="an-item-with-a-null-user-matches-no-author",
            arguments=(*kind_issue, OPTION_AUTHOR, AUTHOR_LOGIN),
            exit_code=EXIT_NO_HIT,
            document=document_of(),
            routes=null_user_by_author.routes(),
            sent=null_user_by_author.sent(pages=1),
        ),
        search_case(
            criteria=(AC_1_3,),
            slug="an-item-answered-without-text-matches-prints-its-item-hit",
            arguments=kind_issue,
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=NO_TEXT_MATCHES_ISSUE, kind=KIND_ISSUE),)),
            routes=no_text_matches.routes(),
            sent=no_text_matches.sent(pages=1),
        ),
    )


def _state_case(*, slug: str, kind: str, item: Mapping[str, Any], state: str) -> SearchCase:
    """AC-2.2 (D7): ``item``, answered alone by the search of ``kind``, prints the vocabulary ``state``."""
    q = Q_ISSUES if kind == KIND_ISSUE else Q_PULLS
    search = item_search(q=q, pages=(page_of(items=(item,)),))
    return search_case(
        criteria=(AC_2_2,),
        slug=slug,
        arguments=(NEEDLE, OPTION_KIND, kind),
        exit_code=EXIT_OK,
        document=document_of(hits=(item_hit(item=item, kind=kind, state=state),)),
        routes=search.routes(),
        sent=search.sent(pages=1),
    )


def _state_cases() -> Tuple[SearchCase, ...]:
    """AC-2.2: every row of D7's GitHub column."""
    return (
        _state_case(slug="an-open-issue-is-open", kind=KIND_ISSUE, item=issue_item(number=61), state=STATE_OPEN),
        _state_case(
            slug="a-closed-issue-is-closed",
            kind=KIND_ISSUE,
            item=issue_item(number=62, state=STATE_CLOSED),
            state=STATE_CLOSED,
        ),
        _state_case(slug="an-open-pull-request-is-open", kind=KIND_PR, item=pull_item(number=63), state=STATE_OPEN),
        _state_case(
            slug="a-closed-unmerged-pull-request-is-closed",
            kind=KIND_PR,
            item=pull_item(number=64, state=STATE_CLOSED),
            state=STATE_CLOSED,
        ),
        _state_case(
            slug="a-merged-pull-request-is-merged",
            kind=KIND_PR,
            item=pull_item(number=65, state=STATE_CLOSED, merged_at=MERGED_AT),
            state=STATE_MERGED,
        ),
    )


#: AC-2.5: argvs after ``issue search`` refused before any request, each with its slug.
USAGE_REFUSALS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("an-unknown-option", (NEEDLE, "--state", STATE_OPEN)),
    ("an-unknown-kind", (NEEDLE, OPTION_KIND, "mr")),
    ("an-empty-query", ("",)),
    ("a-one-character-query-in-white-space", (" a ",)),
    ("a-created-end-that-is-no-date", (NEEDLE, OPTION_CREATED_FROM, "yesterday")),
    ("a-created-end-of-month-13", (NEEDLE, OPTION_CREATED_TO, "2026-13-01")),
    ("a-created-end-that-is-a-week-date", (NEEDLE, OPTION_CREATED_FROM, "2026-W51-6")),
    ("a-limit-of-zero", (NEEDLE, OPTION_LIMIT, "0")),
    ("a-negative-limit", (NEEDLE, OPTION_LIMIT, "-1")),
    ("a-label-with-the-commit-kind", (NEEDLE, OPTION_KIND, KIND_COMMIT, OPTION_LABEL, "bug")),
    ("an-author-with-the-commit-kind", (NEEDLE, OPTION_KIND, KIND_COMMIT, OPTION_AUTHOR, AUTHOR_LOGIN)),
    ("a-created-from-with-the-commit-kind", (NEEDLE, OPTION_KIND, KIND_COMMIT, OPTION_CREATED_FROM, CREATED_FROM_DATE)),
    ("a-created-to-with-the-commit-kind", (NEEDLE, OPTION_KIND, KIND_COMMIT, OPTION_CREATED_TO, CREATED_TO_DATE)),
    # Issue #187 AC-2.4, AC-2.5 (design D6): no `QUERY`, `--query-file` or `--phrase`; and `QUERY` with a
    # `--query-file` naming a file of a searchable query, which every refusal row writes, so the pair is refused and
    # not the file.
    ("no-query-query-file-or-phrase", ()),
    ("a-query-and-a-query-file", (NEEDLE, OPTION_QUERY_FILE, QUERY_FILE)),
)


def _refusal_cases() -> Tuple[SearchCase, ...]:
    """AC-2.5 (D3): a malformed argument sends nothing, prints nothing and exits 2; each row runs in a project holding
    ``QUERY_FILES``."""
    return tuple(
        search_case(criteria=(AC_2_5,), slug=slug, arguments=arguments, exit_code=EXIT_USAGE, files=QUERY_FILES)
        for slug, arguments in USAGE_REFUSALS
    )


def _failure_cases() -> Tuple[SearchCase, ...]:
    """AC-2.6 (D2, D6 step 5): an error answer stops the verb: exit 1, nothing on standard output, no later request."""
    issues = item_search(q=Q_ISSUES)
    pulls = item_search(q=Q_PULLS, pages=(page_of(items=(PULLS[0],)), page_of(items=(PULLS[1],))))
    issues_then_failing = item_search(
        q=Q_ISSUES, pages=(page_of(items=(ISSUES[0],)),), total_count=2, links_past_the_last=True
    )
    two_comments = _issues_answering(items=(TWO_COMMENTS_ISSUE,))
    commits = commit_search()
    return (
        search_case(
            criteria=(AC_2_6,),
            slug="the-first-page-of-the-first-search-fails",
            arguments=(NEEDLE,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(issues.failing_first_page(reply=SEARCH_FAILED), *pulls.routes()),
            sent=(issues.sent_page(page=1),),
        ),
        search_case(
            criteria=(AC_2_6,),
            slug="a-later-page-fails",
            arguments=(NEEDLE,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(
                *issues_then_failing.routes(),
                issues_then_failing.failing_page(page=2, reply=SEARCH_FAILED),
                *pulls.routes(),
            ),
            sent=(*issues_then_failing.sent(pages=1), *pulls.sent(pages=1), issues_then_failing.sent_page(page=2)),
        ),
        search_case(
            criteria=(AC_2_6,),
            slug="an-issues-get-comment-read-fails",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_HOST_FAILURE,
            routes=(
                *two_comments.routes(),
                comment_route(comment=COMMENT_905, reply=fx.NOT_FOUND),
                comment_route(comment=COMMENT_906),
            ),
            sent=(*two_comments.sent(pages=1), comment_sent(comment=COMMENT_905)),
        ),
        search_case(
            criteria=(AC_2_6,),
            slug="the-first-page-of-the-commit-search-fails",
            arguments=(NEEDLE, OPTION_KIND, KIND_COMMIT),
            exit_code=EXIT_HOST_FAILURE,
            routes=(commits.failing_first_page(reply=SEARCH_FAILED),),
            sent=(commits.sent_page(page=1),),
        ),
    )


# AC-2.6 (D4: "Any other shape is a `GitHubAPIError`"): an answer of HTTP 200 the verb cannot read.


def page_body(*, items: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """The one page of a search answering ``items``, as ``Search.body`` writes it."""
    search = item_search(q=Q_ISSUES, pages=(page_of(items=items),))
    return search.body(page=search.pages[0])


def answered(*, body: Any) -> Any:
    """An HTTP 200 answer of ``body``, sent as JSON."""
    return fx.Reply(body=body)


ISSUE_PAGE = page_body(items=(OPEN_ISSUE,))
PULL_PAGE = page_body(items=(OPEN_PULL,))
#: ``_SearchPage.of``: a page that is not an object holding ``items`` (a list of objects), ``total_count`` (an integer,
#: never a boolean) and ``incomplete_results`` (a boolean), each with its slug.
UNUSABLE_PAGES: Tuple[Tuple[str, Any], ...] = (
    ("a-search-page-without-items", without_field(mapping=ISSUE_PAGE, name=FIELD_ITEMS)),
    ("a-search-page-whose-items-are-an-object", with_field(mapping=ISSUE_PAGE, name=FIELD_ITEMS, value={})),
    ("a-search-page-whose-items-hold-a-text", with_field(mapping=ISSUE_PAGE, name=FIELD_ITEMS, value=[MATCHED_WORD])),
    ("a-search-page-without-total-count", without_field(mapping=ISSUE_PAGE, name=FIELD_TOTAL_COUNT)),
    (
        "a-search-page-whose-total-count-is-a-boolean",
        with_field(mapping=ISSUE_PAGE, name=FIELD_TOTAL_COUNT, value=True),
    ),
    ("a-search-page-without-incomplete-results", without_field(mapping=ISSUE_PAGE, name=FIELD_INCOMPLETE_RESULTS)),
)
#: A search item holding a field a hit or ``Filters.admits`` reads in another shape, each with its slug: a string
#: missing or null (``_text``), a number that is no integer (``_integer``), labels that are no list (``_label_names``),
#: a label or a user that is no object (``_as_object``), text matches that are no list (``_text_matches``) or holding
#: one that is no object (``_as_object``).
UNUSABLE_ITEMS: Tuple[Tuple[str, Mapping[str, Any]], ...] = (
    ("an-item-without-a-title", without_field(mapping=issue_item(number=71), name=fx.FIELD_TITLE)),
    ("an-item-whose-web-url-is-null", with_field(mapping=issue_item(number=72), name=fx.FIELD_HTML_URL, value=None)),
    ("an-item-whose-number-is-a-text", with_field(mapping=issue_item(number=73), name=fx.FIELD_NUMBER, value="73")),
    ("an-item-whose-number-is-a-boolean", with_field(mapping=issue_item(number=74), name=fx.FIELD_NUMBER, value=True)),
    ("an-item-whose-labels-are-an-object", with_field(mapping=issue_item(number=75), name=fx.FIELD_LABELS, value={})),
    ("an-item-whose-label-is-a-text", with_field(mapping=issue_item(number=76), name=fx.FIELD_LABELS, value=["bug"])),
    (
        "an-item-whose-user-is-a-text",
        with_field(mapping=issue_item(number=77), name=fx.FIELD_USER, value=AUTHOR_LOGIN),
    ),
    (
        "an-item-whose-text-matches-are-an-object",
        with_field(mapping=issue_item(number=78), name=FIELD_TEXT_MATCHES, value={}),
    ),
    (
        "an-item-whose-text-match-is-a-text",
        with_field(mapping=issue_item(number=79), name=FIELD_TEXT_MATCHES, value=[MATCH_FRAGMENT]),
    ),
)
#: A ``created_at`` outside D3's grammar, which ``Filters.admits`` cannot compare with a created end.
CREATED_AT_NO_TIME = "yesterday"
NO_TIME_ISSUE = with_field(mapping=issue_item(number=80), name=FIELD_CREATED_AT, value=CREATED_AT_NO_TIME)
#: Each created end alone, with its slug and the ``q`` it gives.
CREATED_ENDS: Tuple[Tuple[str, Tuple[str, ...], str], ...] = (
    ("a-created-at-that-is-no-time-under-created-from", (OPTION_CREATED_FROM, CREATED_FROM_DATE), Q_CREATED_FROM),
    ("a-created-at-that-is-no-time-under-created-to", (OPTION_CREATED_TO, CREATED_TO_DATE), Q_CREATED_TO),
)


def _unusable_item_case(*, slug: str, arguments: Sequence[str], q: str, item: Mapping[str, Any]) -> SearchCase:
    """``issue search needle --kind issue <arguments>`` whose one page answers ``COMMENTED_ISSUE``, then ``item``: the
    verb stops at ``item``, exit 1 with nothing printed, and the comment hit before it gets no ``issues/get-comment``
    read."""
    issues = item_search(q=q, pages=(page_of(items=(COMMENTED_ISSUE, item)),))
    return search_case(
        criteria=(AC_2_6,),
        slug=slug,
        arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, *arguments),
        exit_code=EXIT_HOST_FAILURE,
        routes=(*issues.routes(), comment_route(comment=COMMENT_901)),
        sent=issues.sent(pages=1),
    )


def _unusable_answer_cases() -> Tuple[SearchCase, ...]:
    """AC-2.6 (D4): a search page that is not an object holding ``items`` (a list of objects), ``total_count`` and
    ``incomplete_results``, a search item missing a field a hit or ``Filters.admits`` reads or holding it in another
    type, and a ``created_at`` that is no time while a created end is given are each a ``GitHubAPIError``: exit 1,
    nothing on standard output, no later request: on the first search of two, the second is not sent; on the second,
    the first search's next page is not asked for."""
    issues = item_search(q=Q_ISSUES)
    pulls = item_search(q=Q_PULLS, pages=(page_of(items=(OPEN_PULL,)),))
    issues_two_pages = item_search(q=Q_ISSUES, pages=(page_of(items=ISSUES[:1]), page_of(items=ISSUES[1:2])))
    pulls_unread = item_search(q=Q_PULLS)
    no_total_count = without_field(mapping=PULL_PAGE, name=FIELD_TOTAL_COUNT)
    return (
        search_case(
            criteria=(AC_2_6,),
            slug="the-first-search-answers-a-page-that-is-not-an-object",
            arguments=(NEEDLE,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(issues.failing_page(page=1, reply=answered(body=[dict(OPEN_ISSUE)])), *pulls.routes()),
            sent=(issues.sent_page(page=1),),
        ),
        search_case(
            criteria=(AC_2_6,),
            slug="the-second-search-answers-a-page-without-total-count",
            arguments=(NEEDLE,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(*issues_two_pages.routes(), pulls_unread.failing_page(page=1, reply=answered(body=no_total_count))),
            sent=(issues_two_pages.sent_page(page=1), pulls_unread.sent_page(page=1)),
        ),
        *(
            search_case(
                criteria=(AC_2_6,),
                slug=slug,
                arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE),
                exit_code=EXIT_HOST_FAILURE,
                routes=(issues.failing_page(page=1, reply=answered(body=body)),),
                sent=(issues.sent_page(page=1),),
            )
            for slug, body in UNUSABLE_PAGES
        ),
        *(_unusable_item_case(slug=slug, arguments=(), q=Q_ISSUES, item=item) for slug, item in UNUSABLE_ITEMS),
        *(
            _unusable_item_case(slug=slug, arguments=arguments, q=q, item=NO_TIME_ISSUE)
            for slug, arguments, q in CREATED_ENDS
        ),
    )


def _paging_cases() -> Tuple[SearchCase, ...]:
    """AC-3.1 (D6): the round merge takes one hit of each search in turn; every search's first page is sent, and no
    page is asked for past the one holding the extra hit; at most ``--limit`` hits print."""
    issues = item_search(
        q=Q_ISSUES, pages=(page_of(items=ISSUES[:1]), page_of(items=ISSUES[1:3]), page_of(items=ISSUES[3:]))
    )
    pulls = item_search(q=Q_PULLS, pages=(page_of(items=PULLS[:1]), page_of(items=PULLS[1:])))
    routes = (*issues.routes(), *pulls.routes())
    return (
        search_case(
            criteria=(AC_3_1, AC_3_2),
            slug="the-extra-hit-on-the-second-page-of-the-first-search",
            arguments=(NEEDLE, OPTION_LIMIT, "2"),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(item_hit(item=ISSUES[0], kind=KIND_ISSUE), item_hit(item=PULLS[0], kind=KIND_PR)),
                cut=(CUT_LIMIT,),
            ),
            routes=routes,
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1), issues.sent_page(page=2)),
        ),
        search_case(
            criteria=(AC_3_1,),
            slug="the-extra-hit-on-the-second-page-of-the-second-search",
            arguments=(NEEDLE, OPTION_LIMIT, "3"),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(
                    item_hit(item=ISSUES[0], kind=KIND_ISSUE),
                    item_hit(item=PULLS[0], kind=KIND_PR),
                    item_hit(item=ISSUES[1], kind=KIND_ISSUE),
                ),
                cut=(CUT_LIMIT,),
            ),
            routes=routes,
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1), issues.sent_page(page=2), pulls.sent_page(page=2)),
        ),
        search_case(
            criteria=(AC_3_1,),
            slug="the-limit-met-part-way-through-a-later-page",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, "2"),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(item_hit(item=ISSUES[0], kind=KIND_ISSUE), item_hit(item=ISSUES[1], kind=KIND_ISSUE)),
                cut=(CUT_LIMIT,),
            ),
            routes=issues.routes(),
            sent=issues.sent(pages=2),
        ),
    )


#: AC-3.2: a search answering 1,000 items, the cap, on ten full pages, the tenth linking an eleventh no route answers,
#: every page's ``total_count`` naming more.
CAP_TOTAL_COUNT = 1500
CAP_LIMIT = "2000"
CAP_ITEMS = tuple(
    issue_item(number=1000 + index, title=f"Needle backlog item {index}", matches=())
    for index in range(FIRST_PAGE, RESULT_CAP + FIRST_PAGE)
)
CAP_SEARCH = item_search(
    q=Q_ISSUES,
    pages=tuple(page_of(items=CAP_ITEMS[start : start + LARGEST_PAGE]) for start in range(0, RESULT_CAP, LARGEST_PAGE)),
    total_count=CAP_TOTAL_COUNT,
    links_past_the_last=True,
)
CAP_PAGES = RESULT_CAP // LARGEST_PAGE


def _limit_cut_cases() -> Tuple[SearchCase, ...]:
    """AC-3.2, AC-3.3: ``--limit`` in the cut exactly when a hit beyond the printed ones is held, the exit unchanged."""
    two_issues = _issues_answering(items=ISSUES[:2])
    issues, pulls = _one_hit_each()
    return (
        search_case(
            criteria=(AC_3_2, AC_3_3),
            slug="more-hits-than-the-limit",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, "1"),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=ISSUES[0], kind=KIND_ISSUE),), cut=(CUT_LIMIT,)),
            routes=two_issues.routes(),
            sent=two_issues.sent(pages=1),
        ),
        search_case(
            criteria=(AC_3_2,),
            slug="exactly-the-limit-and-no-further-page",
            arguments=(NEEDLE, OPTION_LIMIT, "2"),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(item_hit(item=OPEN_ISSUE, kind=KIND_ISSUE), item_hit(item=OPEN_PULL, kind=KIND_PR))
            ),
            routes=(*issues.routes(), *pulls.routes()),
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1)),
        ),
    )


def _result_cap_cases() -> Tuple[SearchCase, ...]:
    """AC-3.2 (D4 ``forge_cuts``): ``result_cap`` when a search's read ran to its end and that search's
    ``total_count`` names more items than it answered, counted per search, and at the cap page with no further page
    asked for."""
    issues = _issues_answering(items=ISSUES[:2])
    pulls = item_search(q=Q_PULLS, pages=(page_of(items=PULLS[:1]),), total_count=2)
    return (
        search_case(
            criteria=(AC_3_2,),
            slug="result-cap-of-the-second-search-alone",
            arguments=(NEEDLE,),
            exit_code=EXIT_OK,
            document=document_of(
                hits=(
                    item_hit(item=ISSUES[0], kind=KIND_ISSUE),
                    item_hit(item=PULLS[0], kind=KIND_PR),
                    item_hit(item=ISSUES[1], kind=KIND_ISSUE),
                ),
                cut=(CUT_RESULT_CAP,),
            ),
            routes=(*issues.routes(), *pulls.routes()),
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1)),
        ),
        search_case(
            criteria=(AC_3_2,),
            slug="result-cap-at-the-cap-page-no-further-page-asked",
            arguments=(NEEDLE, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, CAP_LIMIT),
            exit_code=EXIT_OK,
            document=document_of(
                hits=tuple(item_hit(item=item, kind=KIND_ISSUE) for item in CAP_ITEMS), cut=(CUT_RESULT_CAP,)
            ),
            routes=CAP_SEARCH.routes(),
            sent=CAP_SEARCH.sent(pages=CAP_PAGES),
        ),
    )


def _incomplete_cases() -> Tuple[SearchCase, ...]:
    """AC-3.2, AC-3.3 (D4 ``forge_cuts``): ``incomplete_results`` when a page answers it true, after ``--limit``; the
    exit code is 0 with a hit, 10 without, and 1 when a later page fails after the page that set the cut."""
    one_incomplete = item_search(q=Q_ISSUES, pages=(page_of(items=(OPEN_ISSUE,), incomplete=True),))
    two_incomplete = item_search(q=Q_ISSUES, pages=(page_of(items=ISSUES[:2], incomplete=True),))
    none_incomplete = item_search(q=Q_ISSUES, pages=(page_of(incomplete=True),))
    then_failing = item_search(
        q=Q_ISSUES, pages=(page_of(items=ISSUES[:1], incomplete=True),), total_count=2, links_past_the_last=True
    )
    kind_issue = (NEEDLE, OPTION_KIND, KIND_ISSUE)
    return (
        search_case(
            criteria=(AC_3_2,),
            slug="a-page-answering-incomplete-results",
            arguments=kind_issue,
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=OPEN_ISSUE, kind=KIND_ISSUE),), cut=(CUT_INCOMPLETE,)),
            routes=one_incomplete.routes(),
            sent=one_incomplete.sent(pages=1),
        ),
        search_case(
            criteria=(AC_3_2,),
            slug="the-limit-and-incomplete-results",
            arguments=(*kind_issue, OPTION_LIMIT, "1"),
            exit_code=EXIT_OK,
            document=document_of(hits=(item_hit(item=ISSUES[0], kind=KIND_ISSUE),), cut=(CUT_LIMIT, CUT_INCOMPLETE)),
            routes=two_incomplete.routes(),
            sent=two_incomplete.sent(pages=1),
        ),
        search_case(
            criteria=(AC_3_3,),
            slug="no-hit-with-incomplete-results",
            arguments=kind_issue,
            exit_code=EXIT_NO_HIT,
            document=document_of(cut=(CUT_INCOMPLETE,)),
            routes=none_incomplete.routes(),
            sent=none_incomplete.sent(pages=1),
        ),
        search_case(
            criteria=(AC_3_3,),
            slug="an-error-after-the-page-that-set-a-cut",
            arguments=kind_issue,
            exit_code=EXIT_HOST_FAILURE,
            routes=(*then_failing.routes(), then_failing.failing_page(page=2, reply=SEARCH_FAILED)),
            sent=(*then_failing.sent(pages=1), then_failing.sent_page(page=2)),
        ),
    )


# AC-4.1, AC-4.2: the commit search.
COMMIT_ONE = commit_item(
    sha="3f786850e387550fdab836ed7e6dc881de23001b",  # pragma: allowlist secret
    message="Fix the needle parser\n\nThe parser dropped the field.",
)
COMMIT_ONE_TITLE = "Fix the needle parser"
COMMIT_TWO = commit_item(
    sha="89e6c98d92887913cadf06b2adb97f26cde4849b",  # pragma: allowlist secret
    message="Thread the needle through the wrapper",
)
COMMIT_TWO_TITLE = "Thread the needle through the wrapper"
COMMIT_THREE = commit_item(
    sha="2b66fd261ee5c6cfc8de7fa466bab600bcfe4f69",  # pragma: allowlist secret
    message="Document the needle search\n\n- usage\n- exit codes\n",
)
COMMIT_THREE_TITLE = "Document the needle search"


def _commit_cases() -> Tuple[SearchCase, ...]:
    """AC-4.1, AC-4.2 (D4): ``--kind commit`` sends ``search/commits`` with ``q`` ``<QUERY> repo:o/r`` and its
    record's ``Accept``; one hit per answered commit, its ``sha``, the first line of its message, its ``html_url`` and
    ``matched`` ``message``; the limit and the cut as for the item search."""
    one = commit_search(pages=(page_of(items=(COMMIT_ONE,)),))
    two_pages = commit_search(pages=(page_of(items=(COMMIT_ONE,)), page_of(items=(COMMIT_TWO,))))
    three = commit_search(pages=(page_of(items=(COMMIT_ONE, COMMIT_TWO)), page_of(items=(COMMIT_THREE,))))
    incomplete = commit_search(pages=(page_of(items=(COMMIT_THREE,), incomplete=True),))
    kind_commit = (NEEDLE, OPTION_KIND, KIND_COMMIT)
    first_two = (
        commit_hit(commit=COMMIT_ONE, title=COMMIT_ONE_TITLE),
        commit_hit(commit=COMMIT_TWO, title=COMMIT_TWO_TITLE),
    )
    return (
        search_case(
            criteria=(AC_4_1, AC_2_7, AC_2_2),
            slug="kind-commit-sends-the-commit-search",
            arguments=kind_commit,
            exit_code=EXIT_OK,
            document=document_of(hits=(commit_hit(commit=COMMIT_ONE, title=COMMIT_ONE_TITLE),)),
            routes=one.routes(),
            sent=one.sent(pages=1),
        ),
        search_case(
            criteria=(AC_4_2,),
            slug="commits-over-two-pages-one-hit-each",
            arguments=kind_commit,
            exit_code=EXIT_OK,
            document=document_of(hits=first_two),
            routes=two_pages.routes(),
            sent=two_pages.sent(pages=2),
        ),
        search_case(
            criteria=(AC_4_2,),
            slug="the-limit-met-on-the-second-commit-page",
            arguments=(*kind_commit, OPTION_LIMIT, "2"),
            exit_code=EXIT_OK,
            document=document_of(hits=first_two, cut=(CUT_LIMIT,)),
            routes=three.routes(),
            sent=three.sent(pages=2),
        ),
        search_case(
            criteria=(AC_4_2,),
            slug="a-commit-page-answering-incomplete-results",
            arguments=kind_commit,
            exit_code=EXIT_OK,
            document=document_of(
                hits=(commit_hit(commit=COMMIT_THREE, title=COMMIT_THREE_TITLE),), cut=(CUT_INCOMPLETE,)
            ),
            routes=incomplete.routes(),
            sent=incomplete.sent(pages=1),
        ),
    )


# Issue #159: a quoted phrase only a comment holds. The phrase as typed, and D4's ``q`` of each search, written out.
QUOTED_QUERY = '"The operator\'s deferral recorded at design time"'
Q_QUOTED_ISSUES = '"The operator\'s deferral recorded at design time" repo:o/r is:issue'
Q_QUOTED_PULLS = '"The operator\'s deferral recorded at design time" repo:o/r is:pull-request'
Q_QUOTED_LABEL = '"The operator\'s deferral recorded at design time" repo:o/r is:issue label:"help wanted"'
#: The phrase as the ``fragment`` of GitHub's text match writes it: on one line, its apostrophe removed (issue #159
#: probe comment: "Markdown, quotes and apostrophes are removed, and the text is re-wrapped").
QUOTED_PHRASE = "The operators deferral recorded at design time"
#: A comment holding the phrase re-wrapped, in another case, with Markdown and an apostrophe.
HOLDER_BODY = "Closing note: **the OPERATOR'S deferral** recorded at\ndesign time stands."
#: Another comment holding the phrase, re-wrapped elsewhere and in emphasis.
HOLDER_AGAIN_BODY = "_The operators deferral recorded_\nat design time, said again."
#: A comment holding words of the phrase, never all of them in its order.
NEAR_MISS_BODY = "The deferral is recorded once the operator has seen the design."
#: A comment holding no word of the phrase.
OTHER_BODY = "Unrelated: the CI run is green."
#: A ``fragment``'s phrase of no letter or digit, and a comment holding it as written.
PUNCTUATION_PHRASE = "--- *** ---"
PUNCTUATION_BODY = "Notes\n\n--- *** ---\n"


def listed_comment(*, comment_id: int, item: Mapping[str, Any], body: Optional[str]) -> Dict[str, Any]:
    """The comment ``comment_id`` on ``item`` as ``issues/list-comments`` answers it: ``comment_entry``'s ``id``,
    ``user`` and ``html_url``, and ``body`` (``None``: null)."""
    return with_field(mapping=comment_entry(comment_id=comment_id, item=item), name=fx.FIELD_BODY, value=body)


def quoted_item(*, number: int, title: str, labels: Sequence[str] = ()) -> Dict[str, Any]:
    """An issue whose one text match names no object: ``unattributed_match`` of ``QUOTED_PHRASE``."""
    return issue_item(number=number, title=title, labels=labels, matches=(unattributed_match(phrase=QUOTED_PHRASE),))


QUOTED_ISSUE = quoted_item(number=85, title="Search the backlog for a phrase")
COMMENT_911 = listed_comment(comment_id=911, item=QUOTED_ISSUE, body=NEAR_MISS_BODY)
COMMENT_912 = listed_comment(comment_id=912, item=QUOTED_ISSUE, body=HOLDER_BODY)
PAGED_ISSUE = quoted_item(number=86, title="Holders on two comment pages")
COMMENT_921 = listed_comment(comment_id=921, item=PAGED_ISSUE, body=HOLDER_BODY)
COMMENT_922 = listed_comment(comment_id=922, item=PAGED_ISSUE, body=OTHER_BODY)
COMMENT_923 = listed_comment(comment_id=923, item=PAGED_ISSUE, body=HOLDER_AGAIN_BODY)
BOTH_WAYS_ISSUE = issue_item(
    number=87,
    matches=(title_match(number=87), comment_match(comment_id=932), unattributed_match(phrase=QUOTED_PHRASE)),
)
COMMENT_931 = listed_comment(comment_id=931, item=BOTH_WAYS_ISSUE, body=HOLDER_BODY)
COMMENT_932 = listed_comment(comment_id=932, item=BOTH_WAYS_ISSUE, body=HOLDER_AGAIN_BODY)
FAILING_COMMENTS_ISSUE = quoted_item(number=88, title="Its comments cannot be read")
UNUSABLE_COMMENTS_ISSUE = quoted_item(number=89, title="A comment of it has no integer id")
#: A comment whose ``id`` is a text: no ``issue-comment`` (its schema requires an integer ``id``).
COMMENT_951 = with_field(
    mapping=listed_comment(comment_id=951, item=UNUSABLE_COMMENTS_ISSUE, body=OTHER_BODY), name=fx.FIELD_ID, value="951"
)
COMMENT_952 = listed_comment(comment_id=952, item=UNUSABLE_COMMENTS_ISSUE, body=HOLDER_BODY)
NO_URL_COMMENTS_ISSUE = quoted_item(number=93, title="A holder of it has no html_url")
#: A holder as ``issues/get-comment`` would answer it, and as ``issues/list-comments`` answers it: ``html_url`` null.
COMMENT_991_AS_READ = listed_comment(comment_id=991, item=NO_URL_COMMENTS_ISSUE, body=HOLDER_BODY)
COMMENT_991 = with_field(mapping=COMMENT_991_AS_READ, name=fx.FIELD_HTML_URL, value=None)
UNHELD_ISSUE = quoted_item(number=90, title="No comment holds the phrase")
COMMENT_961 = listed_comment(comment_id=961, item=UNHELD_ISSUE, body=None)
COMMENT_962 = listed_comment(comment_id=962, item=UNHELD_ISSUE, body=NEAR_MISS_BODY)
#: Two text matches naming no object: a phrase of no letter or digit, and a ``fragment`` that is null.
PUNCTUATION_ISSUE = issue_item(
    number=91,
    title="A phrase of punctuation alone",
    matches=(
        unattributed_match(phrase=PUNCTUATION_PHRASE),
        with_field(mapping=unattributed_match(phrase=PUNCTUATION_PHRASE), name=FIELD_FRAGMENT, value=None),
    ),
)
COMMENT_971 = listed_comment(comment_id=971, item=PUNCTUATION_ISSUE, body=PUNCTUATION_BODY)
DROPPED_ISSUE = quoted_item(number=92, title="Outside the label filter", labels=("wontfix",))
COMMENT_981 = listed_comment(comment_id=981, item=DROPPED_ISSUE, body=HOLDER_BODY)


def _quoted_search_answering(*, q: str = Q_QUOTED_ISSUES, items: Sequence[Mapping[str, Any]]) -> Search:
    """The item search of the quoted phrase whose ``q`` is ``q``, answering ``items`` on one page."""
    return item_search(q=q, pages=(page_of(items=items),))


def _quoted_case(
    *,
    criteria: Sequence[str],
    slug: str,
    item: Mapping[str, Any],
    comments: Comments,
    hits: Sequence[Mapping[str, Any]],
    unread: Sequence[Any] = (),
) -> SearchCase:
    """``issue search <QUOTED_QUERY> --kind issue`` whose one page answers ``item``, ``comments`` answering its
    ``issues/list-comments``: it prints ``hits`` and exits 0, having sent the search page, then every comment page;
    ``unread`` are routes the row sends no request to, so a request to one fails on the requests sent."""
    issues = _quoted_search_answering(items=(item,))
    return search_case(
        criteria=criteria,
        slug=slug,
        arguments=(QUOTED_QUERY, OPTION_KIND, KIND_ISSUE),
        exit_code=EXIT_OK,
        document=document_of(query=QUOTED_QUERY, hits=hits),
        routes=(*issues.routes(), *comments.routes(), *unread),
        sent=(*issues.sent(pages=1), *comments.sent()),
    )


def _attributed_cases() -> Tuple[SearchCase, ...]:
    """Issue #159 AC-1, AC-2, UB-1: an item whose text match names no object prints a comment hit for each comment of
    its ``issues/list-comments`` holding the match's phrase, letters and digits casefolded, and no item hit when every
    text match is a comment match or held; one hit per distinct comment id, in the order the text matches first name
    them, the holders of one match in answer order; each ``comment_url`` the answered ``html_url``, so no
    ``issues/get-comment`` is read."""
    return (
        _quoted_case(
            criteria=(ISSUE_159_AC_1, ISSUE_159_AC_2, AC_1_3),
            slug="an-unattributed-match-prints-the-comment-holding-its-phrase",
            item=QUOTED_ISSUE,
            comments=comments_of(item=QUOTED_ISSUE, pages=((COMMENT_911, COMMENT_912),)),
            hits=(comment_hit(item=QUOTED_ISSUE, comment=COMMENT_912, kind=KIND_ISSUE),),
            unread=(comment_route(comment=COMMENT_912),),
        ),
        _quoted_case(
            criteria=(ISSUE_159_AC_2, AC_1_3),
            slug="every-holder-on-every-page-in-answer-order",
            item=PAGED_ISSUE,
            comments=comments_of(item=PAGED_ISSUE, pages=((COMMENT_921, COMMENT_922), (COMMENT_923,))),
            hits=(
                comment_hit(item=PAGED_ISSUE, comment=COMMENT_921, kind=KIND_ISSUE),
                comment_hit(item=PAGED_ISSUE, comment=COMMENT_923, kind=KIND_ISSUE),
            ),
        ),
        _quoted_case(
            criteria=(ISSUE_159_AC_2, ISSUE_159_UB_1, AC_1_3),
            slug="a-comment-named-both-ways-prints-once",
            item=BOTH_WAYS_ISSUE,
            comments=comments_of(item=BOTH_WAYS_ISSUE, pages=((COMMENT_931, COMMENT_932),)),
            hits=(
                item_hit(item=BOTH_WAYS_ISSUE, kind=KIND_ISSUE),
                comment_hit(item=BOTH_WAYS_ISSUE, comment=COMMENT_932, kind=KIND_ISSUE),
                comment_hit(item=BOTH_WAYS_ISSUE, comment=COMMENT_931, kind=KIND_ISSUE),
            ),
            unread=(comment_route(comment=COMMENT_931), comment_route(comment=COMMENT_932)),
        ),
    )


def _unheld_cases() -> Tuple[SearchCase, ...]:
    """Issue #159 UB-3: an unattributed match no comment holds keeps the item hit, its ``issues/list-comments`` read:
    a phrase no comment's ``body`` holds (one ``body`` null), and a phrase of no letter or digit or a null
    ``fragment``, whose empty key no comment holds, read once for the item."""
    return (
        _quoted_case(
            criteria=(ISSUE_159_UB_3, AC_1_3),
            slug="a-phrase-no-comment-holds-keeps-the-item-hit",
            item=UNHELD_ISSUE,
            comments=comments_of(item=UNHELD_ISSUE, pages=((COMMENT_961, COMMENT_962),)),
            hits=(item_hit(item=UNHELD_ISSUE, kind=KIND_ISSUE),),
        ),
        _quoted_case(
            criteria=(ISSUE_159_UB_3, AC_1_3),
            slug="a-phrase-of-no-letter-or-digit-keeps-the-item-hit",
            item=PUNCTUATION_ISSUE,
            comments=comments_of(item=PUNCTUATION_ISSUE, pages=((COMMENT_971,),)),
            hits=(item_hit(item=PUNCTUATION_ISSUE, kind=KIND_ISSUE),),
        ),
    )


def _comment_read_failure_cases() -> Tuple[SearchCase, ...]:
    """Issue #159 UB-2 (AC-2.6): an ``issues/list-comments`` read that fails, or answers a comment that is not an
    object holding an integer ``id`` and a string ``html_url``, stops the verb: exit 1, nothing on standard output, no
    later request (with no ``--kind``, the pull-request search is not sent)."""
    issues = _quoted_search_answering(items=(FAILING_COMMENTS_ISSUE,))
    pulls = _quoted_search_answering(q=Q_QUOTED_PULLS, items=(OPEN_PULL,))
    failing = comments_of(item=FAILING_COMMENTS_ISSUE, pages=((),))
    unusable_issues = _quoted_search_answering(items=(UNUSABLE_COMMENTS_ISSUE,))
    unusable = comments_of(item=UNUSABLE_COMMENTS_ISSUE, pages=((COMMENT_951, COMMENT_952),))
    no_url_issues = _quoted_search_answering(items=(NO_URL_COMMENTS_ISSUE,))
    no_url = comments_of(item=NO_URL_COMMENTS_ISSUE, pages=((COMMENT_991,),))
    return (
        search_case(
            criteria=(ISSUE_159_UB_2, AC_2_6),
            slug="an-issues-list-comments-read-fails",
            arguments=(QUOTED_QUERY,),
            exit_code=EXIT_HOST_FAILURE,
            routes=(*issues.routes(), failing.failing_page(page=1, reply=fx.NOT_FOUND), *pulls.routes()),
            sent=(*issues.sent(pages=1), failing.sent_page(page=1)),
        ),
        search_case(
            criteria=(ISSUE_159_UB_2, AC_2_6),
            slug="an-issues-list-comments-answer-is-unusable",
            arguments=(QUOTED_QUERY, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_HOST_FAILURE,
            routes=(*unusable_issues.routes(), *unusable.routes(), comment_route(comment=COMMENT_952)),
            sent=(*unusable_issues.sent(pages=1), *unusable.sent()),
        ),
        search_case(
            criteria=(ISSUE_159_UB_2, AC_2_6),
            slug="a-listed-holder-without-an-html-url-is-unusable",
            arguments=(QUOTED_QUERY, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_HOST_FAILURE,
            routes=(*no_url_issues.routes(), *no_url.routes(), comment_route(comment=COMMENT_991_AS_READ)),
            sent=(*no_url_issues.sent(pages=1), *no_url.sent()),
        ),
    )


def _dropped_comment_cases() -> Tuple[SearchCase, ...]:
    """Issue #159 UB-4 (AC-1.4): an item with an unattributed match that ``--label`` does not admit prints no hit and
    sends no ``issues/list-comments`` (exit 10), though a comment of it would hold the phrase."""
    issues = _quoted_search_answering(q=Q_QUOTED_LABEL, items=(DROPPED_ISSUE,))
    comments = comments_of(item=DROPPED_ISSUE, pages=((COMMENT_981,),))
    return (
        search_case(
            criteria=(ISSUE_159_UB_4, AC_1_3, AC_1_4),
            slug="a-dropped-item-reads-no-comments",
            arguments=(QUOTED_QUERY, OPTION_KIND, KIND_ISSUE, OPTION_LABEL, LABEL_SPACED),
            exit_code=EXIT_NO_HIT,
            document=document_of(query=QUOTED_QUERY),
            routes=(*issues.routes(), *comments.routes()),
            sent=issues.sent(pages=1),
        ),
    )


def _quoted_cases() -> Tuple[SearchCase, ...]:
    """Issue #159's rows: a quoted phrase only a comment holds."""
    return (
        *_attributed_cases(),
        *_unheld_cases(),
        *_comment_read_failure_cases(),
        *_dropped_comment_cases(),
    )


# Issue #187: the items its rows answer.
PHRASE_ISSUE = issue_item(number=101, title="The forge keeps the text intact")
PHRASE_PULL = pull_item(number=102, title="Keep the forge text intact")
QUERY_FILE_ISSUE = issue_item(number=103, title="A query read from a file")


def _phrase_cases() -> Tuple[SearchCase, ...]:
    """Issue #187 AC-1.1 to AC-1.3, AC-1.5, AC-4.1, AC-4.3 (design D6, D7): ``--phrase`` sends the phrase enclosed in
    ``"`` as one term of ``q``, alone or after the free query, each phrase in the order given, from an argv holding no
    ``"``; the document's ``query`` is the search text, on exit 0 and exit 10."""
    issues = item_search(q=Q_PHRASE_ISSUES, pages=(page_of(items=(PHRASE_ISSUE,)),))
    pulls = item_search(q=Q_PHRASE_PULLS, pages=(page_of(items=(PHRASE_PULL,)),))
    both_phrases = item_search(q=Q_NEEDLE_AND_PHRASES_ISSUES, pages=(page_of(items=(PHRASE_ISSUE,)),))
    no_hit = item_search(q=Q_PHRASE_ISSUES, pages=(page_of(),))
    return (
        search_case(
            criteria=(ISSUE_187_AC_1_1, ISSUE_187_AC_1_5, ISSUE_187_AC_4_1),
            slug="a-phrase-is-sent-as-one-quoted-term",
            arguments=(OPTION_PHRASE, PHRASE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(query=PHRASE_TERM, hits=(item_hit(item=PHRASE_ISSUE, kind=KIND_ISSUE),)),
            routes=issues.routes(),
            sent=issues.sent(pages=1),
        ),
        search_case(
            criteria=(ISSUE_187_AC_1_3, ISSUE_187_AC_1_1, ISSUE_187_AC_1_5, ISSUE_187_AC_4_1),
            slug="a-phrase-alone-searches-issues-and-pull-requests",
            arguments=(OPTION_PHRASE, PHRASE),
            exit_code=EXIT_OK,
            document=document_of(
                query=PHRASE_TERM,
                hits=(item_hit(item=PHRASE_ISSUE, kind=KIND_ISSUE), item_hit(item=PHRASE_PULL, kind=KIND_PR)),
            ),
            routes=(*issues.routes(), *pulls.routes()),
            sent=(*issues.sent(pages=1), *pulls.sent(pages=1)),
        ),
        search_case(
            criteria=(ISSUE_187_AC_1_2, ISSUE_187_AC_1_3, ISSUE_187_AC_1_5, ISSUE_187_AC_4_1),
            slug="a-query-then-each-phrase-in-the-order-given",
            arguments=(NEEDLE, OPTION_PHRASE, PHRASE, OPTION_PHRASE, OTHER_PHRASE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(query=NEEDLE_AND_PHRASES, hits=(item_hit(item=PHRASE_ISSUE, kind=KIND_ISSUE),)),
            routes=both_phrases.routes(),
            sent=both_phrases.sent(pages=1),
        ),
        search_case(
            criteria=(ISSUE_187_AC_4_3, ISSUE_187_AC_1_1, ISSUE_187_AC_1_5),
            slug="a-phrase-with-no-hit-prints-its-query",
            arguments=(OPTION_PHRASE, PHRASE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_NO_HIT,
            document=document_of(query=PHRASE_TERM),
            routes=no_hit.routes(),
            sent=no_hit.sent(pages=1),
        ),
    )


def _query_file_cases() -> Tuple[SearchCase, ...]:
    """Issue #187 AC-2.1, AC-4.1 (design D1, D6): ``--query-file`` sends the text of the file, quotes included and its
    final line end dropped, wherever ``QUERY`` would be sent, and the document's ``query`` is that text."""
    issues = item_search(q=Q_QUERY_FILE_ISSUES, pages=(page_of(items=(QUERY_FILE_ISSUE,)),))
    return (
        search_case(
            criteria=(ISSUE_187_AC_2_1, ISSUE_187_AC_4_1),
            slug="a-query-file-sends-its-text",
            arguments=(OPTION_QUERY_FILE, QUERY_FILE, OPTION_KIND, KIND_ISSUE),
            exit_code=EXIT_OK,
            document=document_of(query=QUERY_FILE_TEXT, hits=(item_hit(item=QUERY_FILE_ISSUE, kind=KIND_ISSUE),)),
            routes=issues.routes(),
            sent=issues.sent(pages=1),
            files=QUERY_FILES,
        ),
    )


def _phrase_refusal_cases() -> Tuple[SearchCase, ...]:
    """Issue #187 AC-1.4 (design D6): a phrase holding ``"``, or not searchable, sends nothing, prints nothing and
    exits 2, standard error naming ``--phrase`` in argparse's own words."""
    refused = (
        ("a-phrase-holding-a-quote", (OPTION_PHRASE, 'forge "intact"')),
        ("a-phrase-quoted-whole", (NEEDLE, OPTION_PHRASE, PHRASE_TERM)),
        ("a-phrase-of-one-character", (OPTION_PHRASE, " a ")),
    )
    return tuple(
        search_case(
            criteria=(ISSUE_187_AC_1_4,),
            slug=slug,
            arguments=arguments,
            exit_code=EXIT_USAGE,
            stderr_holds=(PHRASE_REFUSAL,),
        )
        for slug, arguments in refused
    )


def _issue_187_cases() -> Tuple[SearchCase, ...]:
    """Issue #187's rows: a phrase, a query file, and a phrase refused."""
    return (*_phrase_cases(), *_query_file_cases(), *_phrase_refusal_cases())


#: Every row of this suite, each run through ``main`` on the fake host.
SEARCH_CASES: Tuple[SearchCase, ...] = (
    *_search_cases(),
    *_hit_cases(),
    *_filter_cases(),
    *_absent_field_cases(),
    *_state_cases(),
    *_refusal_cases(),
    *_failure_cases(),
    *_unusable_answer_cases(),
    *_paging_cases(),
    *_limit_cut_cases(),
    *_result_cap_cases(),
    *_incomplete_cases(),
    *_commit_cases(),
    *_quoted_cases(),
    *_issue_187_cases(),
)


def rows_of(*, criteria: Sequence[str]) -> Tuple[SearchCase, ...]:
    """The rows of ``SEARCH_CASES`` proving any of ``criteria``; none is an error at collection, never an empty
    parameter set that pytest would skip."""
    rows = tuple(case for case in SEARCH_CASES if any(criterion in case.criteria for criterion in criteria))
    assert rows, f"SEARCH_CASES holds no row of {list(criteria)}"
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


def run_case(
    *, case: SearchCase, root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Ran:
    """Run ``case.argv`` through the product entry script's ``main(argv=...)`` in the fixture project under ``root``,
    the working directory, holding ``case.files``, against a fresh fake host holding ``case.routes``; a
    ``SystemExit`` gives its code."""
    host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=monkeypatch, routes=case.routes)
    for name, data in case.files:
        (root / name).write_bytes(data=data)
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    try:
        exit_code = wrapper.main(argv=list(case.argv))
    except SystemExit as exc:
        exit_code = fx.exit_code_of(exc=exc)
    captured = capsys.readouterr()
    return Ran(exit_code=int(exit_code), stdout=str(captured.out), stderr=str(captured.err), host=host)


def _first_difference(*, expected: Sequence[Any], printed: Sequence[Any]) -> str:
    """Where the printed hits first differ from the expected ones."""
    for index, (want, got) in enumerate(zip(expected, printed)):
        if want != got:
            return f"hit {index} is {got!r}, not {want!r}"
    return f"{len(printed)} hits were printed, not {len(expected)}"


def _output_difference(*, case: SearchCase, stdout: str) -> str:
    """A short account of how ``stdout`` differs from the row's expected output, never a diff of the whole text."""
    if case.document is None or not stdout:
        return f"{case.name}: the standard output is {stdout[:EXCERPT]!r}, not {case.stdout[:EXCERPT]!r}"
    try:
        printed = json.loads(s=stdout)
    except ValueError:
        return f"{case.name}: the standard output is no JSON document: {stdout[:EXCERPT]!r}"
    if not isinstance(printed, dict) or tuple(printed) != DOCUMENT_KEYS:
        return f"{case.name}: the document is {stdout[:EXCERPT]!r}, not an object of the keys {list(DOCUMENT_KEYS)}"
    if printed[KEY_QUERY] != case.document[KEY_QUERY]:
        return f"{case.name}: the query is {printed[KEY_QUERY]!r}, not {case.document[KEY_QUERY]!r}"
    if printed[KEY_CUT] != case.document[KEY_CUT]:
        return f"{case.name}: the cut is {printed[KEY_CUT]!r}, not {case.document[KEY_CUT]!r}"
    if printed[KEY_HITS] != case.document[KEY_HITS]:
        return f"{case.name}: {_first_difference(expected=case.document[KEY_HITS], printed=printed[KEY_HITS])}"
    return f"{case.name}: the document is not written as print_json writes it, or its keys are not in D8's order"


def judge(*, case: SearchCase, root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> Ran:
    """Run ``case`` (``run_case``) and fail unless it exits ``case.exit_code``, a code of the exit table, writes each
    of ``case.stderr_holds`` to standard error, writes ``case.stdout`` exactly, sends exactly ``case.sent`` in order,
    and every request was routed."""
    ran = run_case(case=case, root=root, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == case.exit_code, (
        f"{case.name}: exit {ran.exit_code}, not {case.exit_code}; stdout {ran.stdout[:EXCERPT]!r}; "
        f"stderr {ran.stderr[:EXCERPT]!r}"
    )
    assert ran.exit_code in EXIT_TABLE, f"{case.name}: exit {ran.exit_code} is outside the exit table {EXIT_TABLE}"
    stderr = ANSI_SEQUENCE.sub(repl="", string=ran.stderr)
    unwritten = [text for text in case.stderr_holds if text not in stderr]
    assert unwritten == [], f"{case.name}: standard error does not hold {unwritten}: {stderr[:EXCERPT]!r}"
    written_as_expected = ran.stdout == case.stdout  # compared outside the assert: a 1,000-hit diff is never built
    assert written_as_expected, _output_difference(case=case, stdout=ran.stdout)
    sent = recorded(requests=ran.requests)
    assert sent == list(case.sent), f"{case.name}: the requests sent were {described(requests=ran.requests)}"
    ran.host.assert_every_request_routed()
    return ran


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_1, AC_1_2)), ids=case_name)
def test_the_item_searches_sent_for_each_kind(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.1, AC-1.2 (D4, D6 step 1): with no ``--kind``, two item searches, ``q`` ``needle repo:o/r is:issue`` then
    ``needle repo:o/r is:pull-request``, both sent even with ``--limit 1`` while the first holds more hits; with
    ``--kind issue`` or ``--kind pr``, that kind's search alone. Each sends ``per_page=100``, ``Accept:
    application/vnd.github.text-match+json`` (UB-2: from the adapter, not the record) and the record's API version."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_3,)), ids=case_name)
def test_the_hits_of_an_item_and_its_comments(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.3 (D4 ``github_item_hits`` and ``complete``): an item hit when some text match names no comment or the item
    has none; then one comment hit per distinct ``IssueComment`` id in first-appearance order, a comment-only match
    giving its comment hit alone with its item's number, state, title and URL; ``issues/get-comment`` read for each
    printed comment hit, in printed order, its ``html_url`` the ``comment_url``, and for no unprinted one. An item with
    a null ``user``, or answered with no ``text_matches`` key, prints its hits as any other item does. Issue #159: an
    item with a text match naming no object reads every page of ``issues/list-comments`` once, and each comment whose
    ``body`` holds the match's phrase (letters and digits, casefolded) is a comment hit, its ``comment_url`` the
    answered ``html_url``, with no ``issues/get-comment`` read; a phrase no comment holds keeps the item hit."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_1_4,)), ids=case_name)
def test_the_filters_narrow_the_query_and_every_answered_item(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.4 (D4, D5 ``Filters.admits``): ``q`` holds ``label:"<NAME>"``, ``author:<LOGIN>`` and one ``created:`` of
    ``>=<from>``, ``<=<to>`` or ``<from>..<to>``, each instant ``YYYY-MM-DDTHH:MM:SS+00:00``; every answered item is
    checked again, a label and an author compared casefolded, both created ends inclusive, so an item outside a filter
    prints no hit even when GitHub read the filter's value as further terms; an item with a null ``user`` names no
    author, so ``--author`` admits no hit from it; an item outside a filter sends no ``issues/list-comments`` (issue
    #159 UB-4)."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_2,)), ids=case_name)
def test_every_hit_holds_d8s_keys_and_d7s_state(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2 (D7, D8): the document is ``query`` (issue #187 design D6), ``hits``, then ``cut``; every hit holds D8's
    nine keys in D8's order, with
    D8's nulls for its type; an item's state is D7's: an open issue or PR ``open``, a closed issue or unmerged PR
    ``closed``, a closed PR with ``pull_request.merged_at`` set ``merged``."""
    ran = judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    printed = json.loads(s=ran.stdout)
    assert tuple(printed) == DOCUMENT_KEYS, f"{case.name}: the document's keys are {list(printed)}"
    misordered = [list(hit) for hit in printed[KEY_HITS] if tuple(hit) != HIT_KEYS]
    assert misordered == [], f"{case.name}: hits whose keys are not D8's {list(HIT_KEYS)}: {misordered}"


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_3, AC_2_4)), ids=case_name)
def test_a_hit_exits_0_and_no_hit_exits_10(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3, AC-2.4 (D6 step 5, D8): every request answered, at least one hit printed exits 0; none exits 10 with
    exactly ``{"query": "needle", "hits": [], "cut": []}`` (issue #187 AC-4.3)."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_5,)), ids=case_name)
def test_a_malformed_argument_sends_nothing_and_exits_2(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5 (D3): an unknown option or kind, a query shorter than two characters once stripped, a created end
    outside D3's grammar, a limit below one, and each filter with ``--kind commit`` send no request, print nothing and
    exit 2."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_6,)), ids=case_name)
def test_a_failed_request_stops_the_verb_with_exit_1(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.6 (D2, D4, D6 step 5): an error answer from a search's first page, from a later page, from an
    ``issues/get-comment`` read or from the commit search exits 1, writes nothing to standard output and sends no later
    request; so does an answer of HTTP 200 of a shape D4 cannot read: a search page that is not an object holding
    ``items`` (a list of objects), ``total_count`` and ``incomplete_results``, an item missing a field a hit or a filter
    reads or holding it in another type, and a ``created_at`` that is no time while a created end is given. Issue #159
    UB-2: so does an error answer of ``issues/list-comments``, or a comment of it without an integer ``id`` or a string
    ``html_url``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_2_7,)), ids=case_name)
def test_every_kind_and_filter_exits_0(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.7: each kind (``issue``, ``pr``, ``commit``) and each filter (``--label``, ``--author``,
    ``--created-from``, ``--created-to``) is expressed on GitHub: the row exits 0, never 5."""
    ran = judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == EXIT_OK, f"{case.name}: a kind or filter of the contract exits {ran.exit_code} on GitHub"


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_1,)), ids=case_name)
def test_the_searches_are_read_up_to_the_extra_hit(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1 (D6 steps 1 to 3): the hits are taken in rounds, one of each search in turn; every search's first page is
    sent; a later page only while fewer than ``--limit`` plus one hits are held, so no page past the one holding the
    extra hit is asked for; the first ``--limit`` hits print."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_2,)), ids=case_name)
def test_the_cut_names_why_the_forge_holds_more(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2 (D4 ``forge_cuts``, D6 step 4): ``--limit`` when more hits than the limit are held; ``result_cap`` when a
    search's read ran to its end (no next page, or the cap page read, after which no page is asked for) and its
    ``total_count`` names more items than that search answered; ``incomplete_results`` when a page answers it true;
    ``--limit`` first; none of them gives ``[]``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_3_3,)), ids=case_name)
def test_a_cut_leaves_the_exit_code(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.3 (D6 step 5): a hit with ``--limit``'s cut exits 0, no hit with ``incomplete_results`` exits 10, and an
    error after the page that set a cut exits 1 with nothing printed."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(AC_4_1, AC_4_2)), ids=case_name)
def test_the_commit_search(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.1, AC-4.2 (D4): ``--kind commit`` sends ``search/commits`` with ``q`` ``needle repo:o/r``, ``per_page=100``
    and ``Accept: application/vnd.github+json``; every page is read up to the extra hit; each answered commit gives one
    hit, its ``sha``, the first line of its message as ``title``, its ``html_url`` and ``matched`` ``message``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(
    argnames="case",
    argvalues=rows_of(criteria=(ISSUE_187_AC_1_1, ISSUE_187_AC_1_2, ISSUE_187_AC_1_3, ISSUE_187_AC_1_5)),
    ids=case_name,
)
def test_a_phrase_is_sent_as_one_quoted_term_of_q(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-1.1 to AC-1.3, AC-1.5 (design D6, D7): ``--phrase TEXT`` sends ``"TEXT"`` as one term of ``q``,
    after the free query when one is given and each phrase in the order given, from an argv no element of which holds
    ``"``: the wrapper writes the quotes."""
    quoted = [argument for argument in case.argv if PHRASE_QUOTE in argument]
    assert quoted == [], f"{case.name}: the argv holds {PHRASE_QUOTE} in {quoted}"
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(ISSUE_187_AC_2_1,)), ids=case_name)
def test_a_query_file_sends_its_text(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-2.1 (design D1, D6): ``--query-file PATH``, relative to the working directory, sends the text of
    the file, its quotes kept and its final line end dropped, where ``QUERY`` would be sent."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


@pytest.mark.parametrize(
    argnames="case", argvalues=rows_of(criteria=(ISSUE_187_AC_4_1, ISSUE_187_AC_4_3)), ids=case_name
)
def test_the_document_shows_the_query_searched(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-4.1, AC-4.3 (design D6): the document's first key is ``query``, the search text the wrapper built
    from its arguments, on exit 0 and on exit 10."""
    ran = judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    printed = json.loads(s=ran.stdout)
    assert case.document is not None, f"{case.name}: a row of AC-4.1 or AC-4.3 expects a document"
    assert list(printed)[:1] == [KEY_QUERY], f"{case.name}: the document's keys are {list(printed)}"
    assert printed[KEY_QUERY] == case.document[KEY_QUERY], f"{case.name}: the query is {printed[KEY_QUERY]!r}"


@pytest.mark.parametrize(argnames="case", argvalues=rows_of(criteria=(ISSUE_187_AC_1_4,)), ids=case_name)
def test_a_phrase_refused_sends_nothing_and_names_phrase(
    case: SearchCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-1.4 (design D6): a phrase holding ``"``, or one shorter than two characters once stripped, sends
    no request, prints nothing and exits 2, standard error holding ``argument --phrase:``."""
    judge(case=case, root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)


def test_every_criterion_has_a_row_through_main() -> None:
    """AC-5.1: every criterion of Requirements 1 to 4 but AC-2.1 has a row here through ``main`` on the fake GitHub
    host."""
    covered = {criterion for case in SEARCH_CASES for criterion in case.criteria}
    missing = [criterion for criterion in MAIN_CASE_CRITERIA if criterion not in covered]
    assert missing == [], f"no row through main for {missing}"


# ---------------------------------------------------------------------------------------------------------------------
# AC-7.3, AC-7.4: the usage entry (D9)
# ---------------------------------------------------------------------------------------------------------------------

USAGE_LINE = re.compile(pattern=r"^\s*python scripts/github_wrapper\.py\s+(?P<words>.*)$")
#: A comment line's marker, removed before an entry is read as prose; a ``#`` inside a line is kept.
COMMENT_MARKER = re.compile(pattern=r"^\s*#\s?")
BACKTICK = "`"
LF = "\n"
#: D9's exit-code text.
EXIT_CODE_TEXT = "0 hits printed, 1 host failure, 2 usage, 10 no hit"
#: D9's four statements that each forge matches by its own rules (AC-7.3), backticks aside.
FORGE_RULE_STATEMENTS = (
    "GitHub's query syntax applies, so a qualifier in the query text applies",
    "GitLab looks up the iid that a query ending in #<digits> names",
    "GitLab ignores a query of only a stop word",
    "GitLab's commit search also answers the commit that a SHA in the query names",
)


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


def _usage_entries(*, usage: str) -> List[str]:
    """Each usage entry of ``issue search`` in ``usage``: from a usage line naming ``issue search`` to the next usage
    line, or to the end of the indented usage block."""
    entries: List[str] = []
    current: Optional[List[str]] = None
    for line in usage.splitlines():
        match = USAGE_LINE.match(string=line)
        ends_block = bool(line.strip()) and not line[:1].isspace()
        if match is not None or ends_block:
            if current is not None:
                entries.append(LF.join(current))
            current = None
        if match is not None and match.group("words").split()[:2] == list(SEARCH):
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append(LF.join(current))
    return entries


def _prose_of(*, entry: str) -> str:
    """``entry`` as one line of prose: each line's leading comment marker removed, backticks removed, white space
    collapsed, so a statement wrapped over two comment lines reads whole."""
    lines = [COMMENT_MARKER.sub(repl="", string=line) for line in entry.splitlines()]
    return " ".join(" ".join(lines).replace(BACKTICK, "").split())


def _names_option(*, text: str, option: str) -> bool:
    """Whether ``text`` names ``option`` as a whole option string."""
    return re.search(pattern=rf"(?<![\w-]){re.escape(pattern=option)}(?![\w-])", string=text) is not None


def test_the_usage_entry_names_the_options_the_exit_codes_and_the_forge_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.3, AC-7.4 (D9): the entry script's parser holds ``issue search`` and its docstring a usage line naming
    ``issue search``; that entry (from its usage line to the next) names every option string of the verb's parser but
    ``-h`` and ``--help``, the exit codes ``0 hits printed, 1 host failure, 2 usage, 10 no hit``, and the four
    statements that each forge matches by its own rules. Issue #187 (design D9): the verb's parser offers
    ``--query-file`` and ``--phrase``, so the entry names them."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    group = _subcommands(parser=wrapper._build_parser()).get(ISSUE)
    assert group is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{ISSUE}` group"
    verb = _subcommands(parser=group).get(VERB_SEARCH)
    assert verb is not None, f"the `{ISSUE}` group of {fx.PRODUCT_SCRIPT} has no `{VERB_SEARCH}` verb"
    entries = _usage_entries(usage=usage)
    assert entries, f"no usage line of {fx.PRODUCT_SCRIPT} names `{ISSUE} {VERB_SEARCH}`"
    options = _option_strings(parser=verb)
    absent = [option for option in ISSUE_187_OPTIONS if option not in options]
    assert absent == [], f"the `{ISSUE} {VERB_SEARCH}` parser of {fx.PRODUCT_SCRIPT} offers no {absent} (issue #187)"
    for entry in entries:
        prose = _prose_of(entry=entry)
        missing = [option for option in options if not _names_option(text=prose, option=option)]
        assert missing == [], f"the `{ISSUE} {VERB_SEARCH}` usage entry does not name {missing}:\n{entry}"
        assert EXIT_CODE_TEXT in prose, f"the `{ISSUE} {VERB_SEARCH}` usage entry does not name {EXIT_CODE_TEXT!r}"
        unstated = [statement for statement in FORGE_RULE_STATEMENTS if statement not in prose]
        assert unstated == [], f"the `{ISSUE} {VERB_SEARCH}` usage entry does not state {unstated}:\n{entry}"
