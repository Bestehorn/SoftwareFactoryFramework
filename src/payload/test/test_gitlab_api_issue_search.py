"""Tests for ``issue search`` on the GitLab wrapper, each through the product's ``main`` against the fake GitLab host
(issue #84, design.md D1, D3 and D5 to D9; AC-1.1 to AC-1.4, AC-2.2 to AC-2.7, AC-3.1 to AC-3.3, AC-4.1, AC-4.2,
AC-5.1, AC-7.3 and AC-7.4).

Every case runs ``main(argv=["issue", "search", ...])`` in a scratch project whose ``config/gitlab.json``
(``gitlab_wrapper_fixtures.write_config``) names the project ``4242`` on the fake host. ``FakeGitLab.script`` serves
each answer for its exact method and URL only, and an unscripted request fails the test. What is pinned:

- the requests, exactly and in order (D5, D6). A search page is ``GET /projects/4242/search`` with the query
  ``scope=<scope>&search=<QUERY>&search_type=basic`` in D5's order, then the transport's ``per_page=100`` and, for a
  later page, ``page=<x-next-page>``; no ``state``, ``ref``, ``order_by``, ``sort`` or filter is sent. The scopes are
  D5's table in merge order: none ``issues``, ``merge_requests``, ``notes``; ``issue`` ``issues``, ``notes``; ``pr``
  ``merge_requests``, ``notes``; ``commit`` ``commits``. A notes chunk (the answered notes, 100 at a time) reads its
  kept notes' parents with one ``plan#list-all-project-issues`` and then one ``ai-coding#list-project-merge-requests``,
  each ``?iids[]=<iid>...&per_page=100`` (the iids in answer order, which the cases keep ascending) with no ``state`` or
  ``scope``, and none for a kind with no kept note; a printed commit hit reads ``create#retrieve-a-commit``, after the
  search pages, and an unprinted one reads nothing;
- the document on standard output exactly as ``print_json`` writes it (D8): ``{"query": ..., "hits": [...], "cut":
  [...]}``, ``query`` first, the search text the wrapper built (issue #187 design D6), each
  hit holding D8's keys in D8's order with D8's null rules, the hits in D6's round merge (one hit of every search that
  still holds one per round, in scope order), the cut ``["--limit"]`` when more hits than the limit are held and
  ``[]`` otherwise (GitLab has no forge cut);
- the exit code (D5, D6, AC-2.3 to AC-2.6): 0 with a hit, 10 with none, 2 for a malformed argument or a filter with
  ``--kind commit`` with no request sent, 1 for a failed request or an unusable answer (D5: an answered item, note,
  parent or commit that is not an object or lacks a field a hit reads, or a ``created_at`` that is not a time while a
  created end is given) with nothing printed and no later request;
- D7's states (``opened`` and a merge request's ``locked`` print ``open``; ``closed``; ``merged``), D5's drops (a
  system, commit or snippet note, a note on a kind not searched, a note whose parent no list answers, with a warning)
  and D5's local filters (the label exactly, the author casefolded, ``created_at`` within both inclusive ends, a note
  judged by its parent's record);
- D9's usage entry in the entry script's docstring: the verb's parser holds ``issue search`` and one usage line names
  it, and the entry (that line and the lines under it, up to the next usage line) names every option string of the
  verb's parser but ``-h`` and ``--help``, the exit-code text and the four statements of each forge's own rules; the
  ``Exit codes`` paragraph names 10 for ``issue search``.

Issue #187 (``.claude/specs/issue-187-quote-safe-text-channels/``, design.md D6 and D7): every expected document holds
``query`` first, on exit 0 and exit 10 (AC-4.1, AC-4.3; UB-3 for every case above, a ``QUERY``-only request
unchanged); ``--phrase`` sends the phrase enclosed in ``"`` (``%22`` in the URL) as one term of ``search``, after the
free query and in the order given, from an argv holding no ``"`` (AC-1.1 to AC-1.3, AC-1.5); ``--query-file`` sends the
text of a file in the project (AC-2.1); a phrase holding ``"`` or not searchable exits 2 with no request and nothing
printed, standard error holding argparse's ``argument --phrase:`` (AC-1.4); ``REFUSED_ARGVS`` holds no source and
``QUERY`` with a ``--query-file`` naming a file of a searchable query, which the refusal test writes (AC-2.4, AC-2.5);
and the usage entry names both new options. Before issue #187's change argparse refuses ``--query-file`` and
``--phrase`` and the document holds no ``query``, so those cases fail on an assertion and the ``REFUSED_ARGVS``
additions pass.

The forge values, documents, option strings and statements are this module's own literals; only the docstring test
reads the verb's option strings from its parser. The base wrapper has no ``issue search``: argparse exits 2 there, so
every ``main`` case but the AC-2.5 refusals (exit 2 with no request by design) fails on its exit-code assertion, the
usage-entry test on the parser holding no ``search``, and the Exit codes test on the paragraph naming no ``issue
search``. The fake GitLab host and the socket guard (``gitlab_wrapper_fixtures.py``, loaded by path) are installed for
every test.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_issue_search.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_issue_search_under_test"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process (it is neither a test module nor a package member)."""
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

# --- The project, the verb and the requests --------------------------------------------------------------------------

# The keys of config/gitlab.json as gitlab_wrapper_fixtures.write_config takes them (gitlab.* and the token).
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-gitlab-api-issue-search-test"  # pragma: allowlist secret
PROJECT_ID = 4242
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

VERB = ("issue", "search")
GROUP_NAME = "issue"
VERB_NAME = "search"
METHOD_GET = "GET"
STATUS_OK = 200
STATUS_SERVER_ERROR = 500
HEADER_NEXT_PAGE = "x-next-page"
LAST_PAGE = ""  # an empty `x-next-page`: no next page
# conventions.md "Offset-based": the transport asks for the largest page, 100; a notes chunk is that many (D5).
MAX_PER_PAGE = 100
SEARCH_TYPE_BASIC = "basic"
PROJECT_URL = f"{fixtures.REST_BASE}/projects/{PROJECT_ID}"
# The paths of the parent lists (rest/plan.md "List all project issues", rest/ai-coding.md "List project merge
# requests") under the project.
ISSUES_PATH = "issues"
MERGE_REQUESTS_PATH = "merge_requests"

# D5's scopes of `analytics#search-a-project`.
SCOPE_ISSUES = "issues"
SCOPE_MERGE_REQUESTS = "merge_requests"
SCOPE_NOTES = "notes"
SCOPE_COMMITS = "commits"

# The query the cases search for, and as the transport sends it; and a query with outer and inner white space.
QUERY = "needle"
QUERY_SENT = "needle"
SPACED_QUERY = "  duplicate defect  "
SPACED_QUERY_STRIPPED = "duplicate defect"
SPACED_QUERY_SENT = "duplicate%20defect"

# Issue #187 (design D6, D7): two phrases as given, the search text of each search, and each as the transport sends it
# (`"` as %22, a space as %20); a query file in the project, its text and the line end the reader drops (design D1).
PHRASE = "forge intact"
OTHER_PHRASE = "quote safe"
PHRASE_TERM = '"forge intact"'
PHRASE_SENT = "%22forge%20intact%22"
QUERY_AND_PHRASES = 'needle "forge intact" "quote safe"'
QUERY_AND_PHRASES_SENT = "needle%20%22forge%20intact%22%20%22quote%20safe%22"
QUERY_FILE = "query.txt"
QUERY_FILE_TEXT = '"forge intact" needle'
QUERY_FILE_SENT = "%22forge%20intact%22%20needle"
QUERY_FILE_BYTES = f"{QUERY_FILE_TEXT}\n".encode(encoding="utf-8")
#: The character a phrase may not hold (design D6).
PHRASE_QUOTE = '"'
OTHER_PHRASE_TERM = '"quote safe"'
OTHER_PHRASE_SENT = "%22quote%20safe%22"
QUERY_FILE_AND_PHRASE = '"forge intact" needle "quote safe"'
QUERY_FILE_AND_PHRASE_SENT = "%22forge%20intact%22%20needle%20%22quote%20safe%22"

# D3's option strings and `--kind` values.
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
# Issue #187's options (design D6): the free query read from a file, and a phrase, repeatable.
OPTION_QUERY_FILE = "--query-file"
OPTION_PHRASE = "--phrase"
ISSUE_187_OPTIONS = (OPTION_QUERY_FILE, OPTION_PHRASE)
HELP_OPTIONS = ("-h", "--help")
#: argparse's words naming the option a refusal is about (issue #187 AC-1.4).
PHRASE_REFUSAL = f"argument {OPTION_PHRASE}:"
#: An ANSI control sequence, removed from standard error before it is searched (Python 3.14 may colour argparse's).
ANSI_SEQUENCE = re.compile(pattern=r"\x1b\[[0-?]*[ -/]*[@-~]")

EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_NO_HIT = 10

# --- The document (D7, D8) -------------------------------------------------------------------------------------------

#: Issue #187's document key, first (design D6), then D8's.
FIELD_QUERY = "query"
FIELD_HITS = "hits"
FIELD_CUT = "cut"
DOCUMENT_KEYS = [FIELD_QUERY, FIELD_HITS, FIELD_CUT]
KEY_KIND = "kind"
KEY_NUMBER = "number"
KEY_STATE = "state"
KEY_SHA = "sha"
KEY_TITLE = "title"
KEY_URL = "url"
KEY_MATCHED = "matched"
KEY_COMMENT_ID = "comment_id"
KEY_COMMENT_URL = "comment_url"
#: D8's keys of every hit, in D8's order.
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
KIND_ISSUE = "issue"
KIND_PR = "pr"
KIND_COMMIT = "commit"
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_MERGED = "merged"
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"
CUT_LIMIT = "--limit"
NOTE_ANCHOR = "#note_"
# The `print_json` form (commands/_common.py): JSON indented by 2, then a line end.
JSON_INDENT = 2
LINE_END = "\n"

# --- The forge's records (docs.gitlab.com/api/search; rest/plan.md, rest/ai-coding.md, rest/create.md) ---------------

FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"
FIELD_STATE = "state"
FIELD_CREATED_AT = "created_at"
FIELD_LABELS = "labels"
FIELD_AUTHOR = "author"
FIELD_USERNAME = "username"
FIELD_WEB_URL = "web_url"
FIELD_BODY = "body"
FIELD_SYSTEM = "system"
FIELD_NOTEABLE_ID = "noteable_id"
FIELD_NOTEABLE_TYPE = "noteable_type"
FIELD_NOTEABLE_IID = "noteable_iid"
FIELD_SHORT_ID = "short_id"
FIELD_MESSAGE = "message"
FIELD_PARENT_IDS = "parent_ids"
FIELD_AUTHOR_NAME = "author_name"

GITLAB_OPENED = "opened"
GITLAB_CLOSED = "closed"
GITLAB_MERGED = "merged"
GITLAB_LOCKED = "locked"
NOTEABLE_ISSUE = "Issue"
NOTEABLE_MERGE_REQUEST = "MergeRequest"
NOTEABLE_COMMIT = "Commit"
NOTEABLE_SNIPPET = "Snippet"

WEB_BASE = f"https://{fixtures.HOST}/bestehorn/search-project"
ISSUE_WEB_PATH = "-/issues"
MERGE_REQUEST_WEB_PATH = "-/merge_requests"
COMMIT_WEB_PATH = "-/commit"
ISSUE_ID_OFFSET = 10000
MERGE_REQUEST_ID_OFFSET = 20000
NOTEABLE_ID_OFFSET = 30000
AUTHOR_ID = 7
DEFAULT_AUTHOR = "root"
DEFAULT_CREATED_AT = "2026-12-01T09:00:00.000Z"
NOTE_AUTHOR = "zed"
NOTE_CREATED_AT = "2026-12-02T09:00:00.000Z"
ERROR_BODY: Dict[str, Any] = {FIELD_MESSAGE: "500 Internal Server Error"}

SHA_1 = "a1" * 20
SHA_2 = "b2" * 20
SHA_3 = "c3" * 20


# --- Fixtures and helpers ----------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory, holding the ``config/gitlab.json`` the entry script reads."""
    monkeypatch.chdir(tmp_path)
    fixtures.write_config(root=tmp_path, config=CONFIG)
    return tmp_path


def search_url(*, scope: str, page: Optional[int] = None, search: str = QUERY_SENT) -> str:
    """One page of ``analytics#search-a-project`` for ``scope``: D5's three values in order, then the transport's
    ``per_page`` and, for a later page, ``page``."""
    url = f"{PROJECT_URL}/search?scope={scope}&search={search}&search_type={SEARCH_TYPE_BASIC}&per_page={MAX_PER_PAGE}"
    return url if page is None else f"{url}&page={page}"


def parents_url(*, path: str, iids: Sequence[int]) -> str:
    """The parent list ``path`` (``issues`` or ``merge_requests``) of ``iids``, every other value its default."""
    listed = "&".join(f"iids[]={iid}" for iid in iids)
    return f"{PROJECT_URL}/{path}?{listed}&per_page={MAX_PER_PAGE}"


def commit_url(*, sha: str) -> str:
    """``create#retrieve-a-commit`` of ``sha``."""
    return f"{PROJECT_URL}/repository/commits/{sha}"


def _item(
    *, iid: int, title: str, state: str, labels: Sequence[str], author: str, created_at: str, web_path: str, offset: int
) -> Dict[str, Any]:
    return {
        FIELD_ID: offset + iid,
        FIELD_IID: iid,
        FIELD_PROJECT_ID: PROJECT_ID,
        FIELD_TITLE: title,
        FIELD_DESCRIPTION: f"The description of {iid}.",
        FIELD_STATE: state,
        FIELD_CREATED_AT: created_at,
        FIELD_LABELS: list(labels),
        FIELD_AUTHOR: {FIELD_ID: AUTHOR_ID, FIELD_USERNAME: author},
        FIELD_WEB_URL: f"{WEB_BASE}/{web_path}/{iid}",
    }


def issue(
    *,
    iid: int,
    title: str,
    state: str = GITLAB_OPENED,
    labels: Sequence[str] = (),
    author: str = DEFAULT_AUTHOR,
    created_at: str = DEFAULT_CREATED_AT,
) -> Dict[str, Any]:
    """An issue as the ``issues`` scope and the issue list answer it."""
    return _item(
        iid=iid,
        title=title,
        state=state,
        labels=labels,
        author=author,
        created_at=created_at,
        web_path=ISSUE_WEB_PATH,
        offset=ISSUE_ID_OFFSET,
    )


def merge_request(*, iid: int, title: str, state: str = GITLAB_OPENED) -> Dict[str, Any]:
    """A merge request as the ``merge_requests`` scope and the merge-request list answer it."""
    return _item(
        iid=iid,
        title=title,
        state=state,
        labels=(),
        author=DEFAULT_AUTHOR,
        created_at=DEFAULT_CREATED_AT,
        web_path=MERGE_REQUEST_WEB_PATH,
        offset=MERGE_REQUEST_ID_OFFSET,
    )


def note(
    *,
    note_id: int,
    noteable_type: str,
    noteable_iid: Optional[int],
    system: bool = False,
    author: str = NOTE_AUTHOR,
    created_at: str = NOTE_CREATED_AT,
) -> Dict[str, Any]:
    """A note as the ``notes`` scope answers it (docs.gitlab.com/api/search, scope ``notes``)."""
    return {
        FIELD_ID: note_id,
        FIELD_BODY: f"Note {note_id} names the needle.",
        FIELD_AUTHOR: {FIELD_ID: AUTHOR_ID + 1, FIELD_USERNAME: author},
        FIELD_CREATED_AT: created_at,
        FIELD_SYSTEM: system,
        FIELD_NOTEABLE_ID: NOTEABLE_ID_OFFSET + note_id,
        FIELD_NOTEABLE_TYPE: noteable_type,
        FIELD_PROJECT_ID: PROJECT_ID,
        FIELD_NOTEABLE_IID: noteable_iid,
    }


def system_notes(*, first_id: int, count: int, noteable_iid: int) -> List[Dict[str, Any]]:
    """``count`` system notes on the issue ``noteable_iid``, ids from ``first_id``."""
    return [
        note(note_id=first_id + offset, noteable_type=NOTEABLE_ISSUE, noteable_iid=noteable_iid, system=True)
        for offset in range(count)
    ]


def commit(*, sha: str, title: str, message: str) -> Dict[str, Any]:
    """A commit as the ``commits`` scope answers it: no ``web_url`` (docs.gitlab.com/api/search, scope ``commits``)."""
    return {
        FIELD_ID: sha,
        FIELD_SHORT_ID: sha[:8],
        FIELD_TITLE: title,
        FIELD_CREATED_AT: DEFAULT_CREATED_AT,
        FIELD_PARENT_IDS: [],
        FIELD_MESSAGE: message,
        FIELD_AUTHOR_NAME: DEFAULT_AUTHOR,
        FIELD_PROJECT_ID: PROJECT_ID,
    }


def commit_web_url(*, sha: str) -> str:
    return f"{WEB_BASE}/{COMMIT_WEB_PATH}/{sha}"


def retrieved_commit(*, record: Mapping[str, Any]) -> Dict[str, Any]:
    """The commit as ``create#retrieve-a-commit`` answers it, ``web_url`` included."""
    return {**record, FIELD_WEB_URL: commit_web_url(sha=str(record[FIELD_ID]))}


def item_hit(*, kind: str, record: Mapping[str, Any], state: str) -> Dict[str, Any]:
    """D8's item hit of ``record``, its state ``state`` (D7)."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: record[FIELD_IID],
        KEY_STATE: state,
        KEY_SHA: None,
        KEY_TITLE: record[FIELD_TITLE],
        KEY_URL: record[FIELD_WEB_URL],
        KEY_MATCHED: MATCHED_TITLE_OR_BODY,
        KEY_COMMENT_ID: None,
        KEY_COMMENT_URL: None,
    }


def comment_hit(*, kind: str, parent: Mapping[str, Any], state: str, comment: Mapping[str, Any]) -> Dict[str, Any]:
    """D8's comment hit of the note ``comment`` on ``parent``: the parent's number, state, title and URL, the note's
    id, and ``<parent web_url>#note_<id>`` (D5)."""
    return {
        KEY_KIND: kind,
        KEY_NUMBER: parent[FIELD_IID],
        KEY_STATE: state,
        KEY_SHA: None,
        KEY_TITLE: parent[FIELD_TITLE],
        KEY_URL: parent[FIELD_WEB_URL],
        KEY_MATCHED: MATCHED_COMMENT,
        KEY_COMMENT_ID: comment[FIELD_ID],
        KEY_COMMENT_URL: f"{parent[FIELD_WEB_URL]}{NOTE_ANCHOR}{comment[FIELD_ID]}",
    }


def commit_hit(*, sha: str, title: str) -> Dict[str, Any]:
    """D8's commit hit: the SHA, the message's first line ``title``, the URL ``create#retrieve-a-commit`` gives."""
    return {
        KEY_KIND: KIND_COMMIT,
        KEY_NUMBER: None,
        KEY_STATE: None,
        KEY_SHA: sha,
        KEY_TITLE: title,
        KEY_URL: commit_web_url(sha=sha),
        KEY_MATCHED: MATCHED_MESSAGE,
        KEY_COMMENT_ID: None,
        KEY_COMMENT_URL: None,
    }


@dataclass(frozen=True)
class Answer:
    """One answer the fake host serves for ``GET url``: a JSON body, its status and, for a page, its next page."""

    url: str
    body: Any
    status: int = STATUS_OK
    next_page: Optional[int] = None


def script(*, fake: Any, answers: Sequence[Answer]) -> None:
    """Script each answer; a success carries ``x-next-page``, empty on the last page."""
    for answer in answers:
        headers: Tuple[Tuple[str, str], ...] = ()
        if answer.status == STATUS_OK:
            headers = ((HEADER_NEXT_PAGE, LAST_PAGE if answer.next_page is None else str(answer.next_page)),)
        fake.script(method=METHOD_GET, url=answer.url, status=answer.status, headers=headers, body=answer.body)


@dataclass(frozen=True)
class Run:
    """One run of the entry script: its exit code, its output and the ``(method, URL)`` of every request sent."""

    code: Any
    out: str
    err: str
    sent: Tuple[Tuple[str, str], ...]

    def described(self) -> str:
        requests = [f"{method} {url}" for method, url in self.sent]
        return f"exit {self.code}; stdout {self.out!r}; stderr {self.err!r}; requests {requests}"


def run_search(*, fake: Any, capsys: pytest.CaptureFixture[str], argv: Sequence[str]) -> Run:
    """``main(argv=["issue", "search", *argv])`` of a freshly loaded entry script, in the ``project`` fixture."""
    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=[*VERB, *argv])
    captured = capsys.readouterr()
    sent = tuple((request.method, request.url) for request in fake.requests)
    return Run(code=code, out=captured.out, err=captured.err, sent=sent)


def gets(*, urls: Sequence[str]) -> Tuple[Tuple[str, str], ...]:
    return tuple((METHOD_GET, url) for url in urls)


def document(*, hits: Sequence[Mapping[str, Any]], cut: Sequence[str], query: str = QUERY) -> str:
    """D8's document as ``print_json`` writes it: issue #187's ``query`` first (design D6), then the hits and the
    cut."""
    value = {FIELD_QUERY: query, FIELD_HITS: [dict(hit) for hit in hits], FIELD_CUT: list(cut)}
    return json.dumps(obj=value, indent=JSON_INDENT) + LINE_END


def assert_search(
    *,
    run: Run,
    code: int,
    urls: Sequence[str],
    hits: Sequence[Mapping[str, Any]],
    cut: Sequence[str],
    query: str = QUERY,
) -> None:
    """``run`` exited ``code``, sent exactly ``urls`` in order and printed D8's document of ``query`` (issue #187),
    ``hits`` and ``cut``."""
    assert run.code == code, f"`issue search` exits {code}: {run.described()}"
    assert run.sent == gets(urls=urls), f"the requests, exactly and in order (D5, D6): {run.described()}"
    assert run.out == document(hits=hits, cut=cut, query=query), (
        f"D8's document, as print_json writes it: {run.described()}"
    )


def assert_hit_shapes(*, out: str) -> None:
    """Every printed hit holds D8's keys in D8's order, with D8's null rules for its type (AC-2.2); the document is
    ``query``, ``hits``, ``cut`` (issue #187)."""
    printed = json.loads(s=out)
    assert list(printed) == DOCUMENT_KEYS, f"the document's keys: {list(printed)}"
    for hit in printed[FIELD_HITS]:
        assert tuple(hit) == HIT_KEYS, f"a hit's keys, in D8's order: {list(hit)}"
        nulls: Tuple[str, ...]
        if hit[KEY_KIND] == KIND_COMMIT:
            nulls = (KEY_NUMBER, KEY_STATE, KEY_COMMENT_ID, KEY_COMMENT_URL)
        elif hit[KEY_MATCHED] == MATCHED_COMMENT:
            nulls = (KEY_SHA,)
            assert isinstance(hit[KEY_COMMENT_ID], int), f"a comment hit's comment_id is an integer: {hit}"
        else:
            nulls = (KEY_SHA, KEY_COMMENT_ID, KEY_COMMENT_URL)
        assert all(hit[key] is None for key in nulls), f"D8's nulls {list(nulls)} of this hit type: {hit}"


def logged(*, caplog: pytest.LogCaptureFixture, level: int) -> List[str]:
    """The messages of the log records at ``level`` exactly."""
    return [record.getMessage() for record in caplog.records if record.levelno == level]


# --- AC-1.1, AC-1.3, AC-2.2, AC-2.3: the three scopes, the notes' parents, one document ------------------------------

FULL_ISSUE = issue(iid=1, title="Parser crash on the needle input")
FULL_MERGE_REQUEST = merge_request(iid=2, title="Fix the needle parser", state=GITLAB_MERGED)
FULL_ISSUE_NOTE = note(note_id=301, noteable_type=NOTEABLE_ISSUE, noteable_iid=9)
FULL_MERGE_REQUEST_NOTE = note(note_id=302, noteable_type=NOTEABLE_MERGE_REQUEST, noteable_iid=8)
FULL_ISSUE_PARENT = issue(iid=9, title="A title without the term", state=GITLAB_CLOSED)
FULL_MERGE_REQUEST_PARENT = merge_request(iid=8, title="Another title without the term", state=GITLAB_LOCKED)


def test_no_kind_searches_issues_merge_requests_and_notes(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.1, AC-1.3, AC-2.2, AC-2.3 (D5, D6, D8): with no ``--kind`` the three scopes are searched in D5's order with
    ``search_type=basic`` and nothing else; the notes chunk reads its issue parent, then its merge-request parent, by
    ``iids``; a note on an item whose title and body lack the term prints its comment hit alone, with its parent's
    number, state, title and URL and ``<web_url>#note_<id>``; the round merge prints the item hits, then the first
    comment hit, then the second; every request answered and a hit printed exit 0 with no cut."""
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=[FULL_ISSUE]),
        Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS), body=[FULL_MERGE_REQUEST]),
        Answer(url=search_url(scope=SCOPE_NOTES), body=[FULL_ISSUE_NOTE, FULL_MERGE_REQUEST_NOTE]),
        Answer(url=parents_url(path=ISSUES_PATH, iids=(9,)), body=[FULL_ISSUE_PARENT]),
        Answer(url=parents_url(path=MERGE_REQUESTS_PATH, iids=(8,)), body=[FULL_MERGE_REQUEST_PARENT]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY,))

    hits = (
        item_hit(kind=KIND_ISSUE, record=FULL_ISSUE, state=STATE_OPEN),
        item_hit(kind=KIND_PR, record=FULL_MERGE_REQUEST, state=STATE_MERGED),
        comment_hit(kind=KIND_ISSUE, parent=FULL_ISSUE_PARENT, state=STATE_CLOSED, comment=FULL_ISSUE_NOTE),
        comment_hit(kind=KIND_PR, parent=FULL_MERGE_REQUEST_PARENT, state=STATE_OPEN, comment=FULL_MERGE_REQUEST_NOTE),
    )
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=())
    assert_hit_shapes(out=run.out)
    assert fake_gitlab.remaining() == [], "every scripted answer was asked for"


def test_every_scope_is_sent_even_when_the_first_holds_more_than_the_limit(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.1, AC-3.3 (D3, D6): with ``--limit 1`` and two hits in the ``issues`` scope, round one still sends the
    ``merge_requests`` and ``notes`` searches; the query is sent with its outer white space removed, as one value; one
    hit is printed with the limit's cut, and the cut leaves the exit 0."""
    first, second = issue(iid=1, title="duplicate defect one"), issue(iid=2, title="duplicate defect two")
    merged = merge_request(iid=3, title="duplicate defect fixed")
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES, search=SPACED_QUERY_SENT), body=[first, second]),
        Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS, search=SPACED_QUERY_SENT), body=[merged]),
        Answer(url=search_url(scope=SCOPE_NOTES, search=SPACED_QUERY_SENT), body=[]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(SPACED_QUERY, OPTION_LIMIT, "1"))

    assert_search(
        run=run,
        code=EXIT_OK,
        urls=[answer.url for answer in answers],
        hits=(item_hit(kind=KIND_ISSUE, record=first, state=STATE_OPEN),),
        cut=(CUT_LIMIT,),
        query=SPACED_QUERY_STRIPPED,
    )


# --- AC-1.2: one kind -------------------------------------------------------------------------------------------------

KIND_ISSUE_MATCH = issue(iid=1, title="Needle in the issue title")
KIND_MERGE_REQUEST_MATCH = merge_request(iid=3, title="Needle in the merge request title")
KIND_ISSUE_NOTE = note(note_id=401, noteable_type=NOTEABLE_ISSUE, noteable_iid=4)
KIND_MERGE_REQUEST_NOTE = note(note_id=402, noteable_type=NOTEABLE_MERGE_REQUEST, noteable_iid=6)
KIND_ISSUE_PARENT = issue(iid=4, title="The issue the note is on")
KIND_MERGE_REQUEST_PARENT = merge_request(iid=6, title="The merge request the note is on")


@dataclass(frozen=True)
class KindCase:
    """One ``--kind``, the answers it is sent and the hits it prints."""

    kind: str
    answers: Tuple[Answer, ...]
    hits: Tuple[Dict[str, Any], ...]


KIND_CASES = (
    pytest.param(
        KindCase(
            kind=KIND_ISSUE,
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES), body=[KIND_ISSUE_MATCH]),
                Answer(url=search_url(scope=SCOPE_NOTES), body=[KIND_ISSUE_NOTE, KIND_MERGE_REQUEST_NOTE]),
                Answer(url=parents_url(path=ISSUES_PATH, iids=(4,)), body=[KIND_ISSUE_PARENT]),
            ),
            hits=(
                item_hit(kind=KIND_ISSUE, record=KIND_ISSUE_MATCH, state=STATE_OPEN),
                comment_hit(kind=KIND_ISSUE, parent=KIND_ISSUE_PARENT, state=STATE_OPEN, comment=KIND_ISSUE_NOTE),
            ),
        ),
        id="issue",
    ),
    pytest.param(
        KindCase(
            kind=KIND_PR,
            answers=(
                Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS), body=[KIND_MERGE_REQUEST_MATCH]),
                Answer(url=search_url(scope=SCOPE_NOTES), body=[KIND_ISSUE_NOTE, KIND_MERGE_REQUEST_NOTE]),
                Answer(url=parents_url(path=MERGE_REQUESTS_PATH, iids=(6,)), body=[KIND_MERGE_REQUEST_PARENT]),
            ),
            hits=(
                item_hit(kind=KIND_PR, record=KIND_MERGE_REQUEST_MATCH, state=STATE_OPEN),
                comment_hit(
                    kind=KIND_PR, parent=KIND_MERGE_REQUEST_PARENT, state=STATE_OPEN, comment=KIND_MERGE_REQUEST_NOTE
                ),
            ),
        ),
        id="pr",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=KIND_CASES)
def test_a_kind_searches_its_scope_and_the_notes_on_it(
    case: KindCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.2, AC-2.7 (D5): ``--kind issue`` sends ``issues`` and ``notes``, ``--kind pr`` ``merge_requests`` and
    ``notes``; a note on the other kind in the notes answer prints no hit and no parent list is sent for it; exit 0."""
    script(fake=fake_gitlab, answers=case.answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, case.kind))

    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in case.answers], hits=case.hits, cut=())


# --- AC-1.3: the notes that are no comment, and a parent no list answers ----------------------------------------------

DROPPED_SYSTEM_NOTE = note(note_id=501, noteable_type=NOTEABLE_ISSUE, noteable_iid=4, system=True)
DROPPED_COMMIT_NOTE = note(note_id=502, noteable_type=NOTEABLE_COMMIT, noteable_iid=None)
DROPPED_SNIPPET_NOTE = note(note_id=503, noteable_type=NOTEABLE_SNIPPET, noteable_iid=None)
KEPT_NOTE = note(note_id=504, noteable_type=NOTEABLE_ISSUE, noteable_iid=4)
ORPHANED_NOTE = note(note_id=505, noteable_type=NOTEABLE_ISSUE, noteable_iid=5)
KEPT_PARENT = issue(iid=4, title="The issue the kept note is on")


def test_a_note_that_is_no_comment_or_has_no_parent_prints_nothing(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    """AC-1.3 (D5): a system note, a commit note and a snippet note print nothing and name no parent; the issue list
    asks for the kept notes' parents only, and no merge-request list is sent; a note whose parent the list does not
    answer prints nothing and logs a warning; the note on the answered parent prints its comment hit, exit 0."""
    caplog.set_level(level=logging.WARNING)
    notes = [DROPPED_SYSTEM_NOTE, DROPPED_COMMIT_NOTE, DROPPED_SNIPPET_NOTE, KEPT_NOTE, ORPHANED_NOTE]
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=[]),
        Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS), body=[]),
        Answer(url=search_url(scope=SCOPE_NOTES), body=notes),
        Answer(url=parents_url(path=ISSUES_PATH, iids=(4, 5)), body=[KEPT_PARENT]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY,))

    hits = (comment_hit(kind=KIND_ISSUE, parent=KEPT_PARENT, state=STATE_OPEN, comment=KEPT_NOTE),)
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=())
    assert logged(caplog=caplog, level=logging.WARNING), (
        f"a note whose parent no list answers is dropped with a warning on standard error (D5): {run.described()}"
    )


# --- AC-1.4: the filters, run locally ---------------------------------------------------------------------------------

FILTER_ISSUE_11 = issue(
    iid=11, title="needle 11", labels=("bug",), author="alice", created_at="2026-12-10T00:00:00.000Z"
)
FILTER_ISSUE_12 = issue(
    iid=12, title="needle 12", labels=("Bug",), author="Alice", created_at="2026-12-10T23:59:59.900Z"
)
FILTER_ISSUE_13 = issue(
    iid=13, title="needle 13", labels=("feature",), author="bob", created_at="2026-12-09T23:59:59.000Z"
)
FILTER_ISSUE_14 = issue(
    iid=14, title="needle 14", labels=("feature", "bug"), author="carol", created_at="2026-12-11T00:00:00.000Z"
)
# The notes' own author and creation lie outside the filters their parents pass, and inside those they fail.
FILTER_NOTE_21 = note(
    note_id=621, noteable_type=NOTEABLE_ISSUE, noteable_iid=21, author="zed", created_at="2026-12-20T00:00:00.000Z"
)
FILTER_NOTE_22 = note(
    note_id=622, noteable_type=NOTEABLE_ISSUE, noteable_iid=22, author="alice", created_at="2026-12-10T06:00:00.000Z"
)
FILTER_PARENT_21 = issue(
    iid=21, title="parent 21", labels=("bug",), author="ALICE", created_at="2026-12-10T12:00:00.000Z"
)
FILTER_PARENT_22 = issue(
    iid=22, title="parent 22", labels=("BUG",), author="bob", created_at="2026-12-12T00:00:00.000Z"
)
FILTER_ANSWERS = (
    Answer(
        url=search_url(scope=SCOPE_ISSUES),
        body=[FILTER_ISSUE_11, FILTER_ISSUE_12, FILTER_ISSUE_13, FILTER_ISSUE_14],
    ),
    Answer(url=search_url(scope=SCOPE_NOTES), body=[FILTER_NOTE_21, FILTER_NOTE_22]),
    Answer(url=parents_url(path=ISSUES_PATH, iids=(21, 22)), body=[FILTER_PARENT_21, FILTER_PARENT_22]),
)
FILTER_DAY = "2026-12-10"
HIT_11 = item_hit(kind=KIND_ISSUE, record=FILTER_ISSUE_11, state=STATE_OPEN)
HIT_12 = item_hit(kind=KIND_ISSUE, record=FILTER_ISSUE_12, state=STATE_OPEN)
HIT_13 = item_hit(kind=KIND_ISSUE, record=FILTER_ISSUE_13, state=STATE_OPEN)
HIT_14 = item_hit(kind=KIND_ISSUE, record=FILTER_ISSUE_14, state=STATE_OPEN)
HIT_21 = comment_hit(kind=KIND_ISSUE, parent=FILTER_PARENT_21, state=STATE_OPEN, comment=FILTER_NOTE_21)
HIT_22 = comment_hit(kind=KIND_ISSUE, parent=FILTER_PARENT_22, state=STATE_OPEN, comment=FILTER_NOTE_22)


@dataclass(frozen=True)
class FilterCase:
    """The filter options given, and the hits the round merge prints of ``FILTER_ANSWERS``."""

    options: Tuple[str, ...]
    hits: Tuple[Dict[str, Any], ...]


FILTER_CASES = (
    # The label exactly: "Bug" and "BUG" are other labels on GitLab (app/models/label.rb `with_title`).
    pytest.param(FilterCase(options=(OPTION_LABEL, "bug"), hits=(HIT_11, HIT_21, HIT_14)), id="label-exactly"),
    # The author casefolded: "Alice" and "ALICE" are alice; the note's own author is not judged.
    pytest.param(FilterCase(options=(OPTION_AUTHOR, "alice"), hits=(HIT_11, HIT_21, HIT_12)), id="author-casefolded"),
    # The start inclusive, at the day's first second.
    pytest.param(
        FilterCase(options=(OPTION_CREATED_FROM, FILTER_DAY), hits=(HIT_11, HIT_21, HIT_12, HIT_22, HIT_14)),
        id="created-from-inclusive",
    ),
    # The end inclusive, at the day's last second; the fraction of 23:59:59.900 is dropped.
    pytest.param(
        FilterCase(options=(OPTION_CREATED_TO, FILTER_DAY), hits=(HIT_11, HIT_21, HIT_12, HIT_13)),
        id="created-to-inclusive",
    ),
    pytest.param(
        FilterCase(
            options=(
                *(OPTION_LABEL, "bug", OPTION_AUTHOR, "alice"),
                *(OPTION_CREATED_FROM, FILTER_DAY, OPTION_CREATED_TO, FILTER_DAY),
            ),
            hits=(HIT_11, HIT_21),
        ),
        id="all-four",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=FILTER_CASES)
def test_each_filter_admits_only_the_items_and_note_parents_it_matches(
    case: FilterCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-1.4, AC-2.7 (D5): no filter is sent to GitLab (the search and the parent list carry D5's values only); the
    items and the notes' parents outside a filter print no hit, a note judged by its parent's record and not its own;
    a label in another case prints no hit, an author in another case is admitted; each filter alone and all four
    together exit 0."""
    script(fake=fake_gitlab, answers=FILTER_ANSWERS)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, KIND_ISSUE, *case.options))

    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in FILTER_ANSWERS], hits=case.hits, cut=())


# --- AC-2.2: D7's states ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class StateCase:
    """An item of ``kind`` answered by ``scope`` in the GitLab state ``forge_state``, and its vocabulary state."""

    kind: str
    scope: str
    forge_state: str
    state: str


STATE_CASES = (
    pytest.param(
        StateCase(kind=KIND_ISSUE, scope=SCOPE_ISSUES, forge_state=GITLAB_OPENED, state=STATE_OPEN), id="issue-opened"
    ),
    pytest.param(
        StateCase(kind=KIND_ISSUE, scope=SCOPE_ISSUES, forge_state=GITLAB_CLOSED, state=STATE_CLOSED),
        id="issue-closed",
    ),
    pytest.param(
        StateCase(kind=KIND_PR, scope=SCOPE_MERGE_REQUESTS, forge_state=GITLAB_OPENED, state=STATE_OPEN),
        id="merge-request-opened",
    ),
    pytest.param(
        StateCase(kind=KIND_PR, scope=SCOPE_MERGE_REQUESTS, forge_state=GITLAB_CLOSED, state=STATE_CLOSED),
        id="merge-request-closed",
    ),
    pytest.param(
        StateCase(kind=KIND_PR, scope=SCOPE_MERGE_REQUESTS, forge_state=GITLAB_MERGED, state=STATE_MERGED),
        id="merge-request-merged",
    ),
    pytest.param(
        StateCase(kind=KIND_PR, scope=SCOPE_MERGE_REQUESTS, forge_state=GITLAB_LOCKED, state=STATE_OPEN),
        id="merge-request-locked",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=STATE_CASES)
def test_each_gitlab_state_prints_its_vocabulary_state(
    case: StateCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2 (D7): ``opened`` and a merge request's ``locked`` print ``open``, ``closed`` ``closed`` and ``merged``
    ``merged``."""
    if case.kind == KIND_ISSUE:
        record = issue(iid=1, title="needle", state=case.forge_state)
    else:
        record = merge_request(iid=1, title="needle", state=case.forge_state)
    answers = (
        Answer(url=search_url(scope=case.scope), body=[record]),
        Answer(url=search_url(scope=SCOPE_NOTES), body=[]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, case.kind))

    hits = (item_hit(kind=case.kind, record=record, state=case.state),)
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=())


# --- AC-2.4: no hit ---------------------------------------------------------------------------------------------------


def test_no_hit_exits_10_with_an_empty_document(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (D6, D8): every scope answered with nothing prints ``{"query": "needle", "hits": [], "cut": []}``
    (issue #187 AC-4.3) and exits 10."""
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=[]),
        Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS), body=[]),
        Answer(url=search_url(scope=SCOPE_NOTES), body=[]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY,))

    assert_search(run=run, code=EXIT_NO_HIT, urls=[answer.url for answer in answers], hits=(), cut=())


# --- AC-2.5: the refusals ---------------------------------------------------------------------------------------------

REFUSED_ARGVS = (
    pytest.param((QUERY, "--state", "opened"), id="unknown-option"),
    pytest.param((QUERY, OPTION_KIND, "mr"), id="unknown-kind"),
    pytest.param(("",), id="empty-query"),
    pytest.param((" a ",), id="one-character-in-white-space"),
    pytest.param((QUERY, OPTION_CREATED_FROM, "yesterday"), id="created-from-no-date"),
    pytest.param((QUERY, OPTION_CREATED_TO, "2026-13-01"), id="created-to-month-13"),
    pytest.param((QUERY, OPTION_CREATED_FROM, "2026-W51-6"), id="created-from-week-date"),
    pytest.param((QUERY, OPTION_LIMIT, "0"), id="limit-zero"),
    pytest.param((QUERY, OPTION_LIMIT, "-1"), id="limit-negative"),
    pytest.param((QUERY, OPTION_KIND, KIND_COMMIT, OPTION_LABEL, "bug"), id="commit-with-label"),
    pytest.param((QUERY, OPTION_KIND, KIND_COMMIT, OPTION_AUTHOR, "alice"), id="commit-with-author"),
    pytest.param((QUERY, OPTION_KIND, KIND_COMMIT, OPTION_CREATED_FROM, FILTER_DAY), id="commit-with-created-from"),
    pytest.param((QUERY, OPTION_KIND, KIND_COMMIT, OPTION_CREATED_TO, FILTER_DAY), id="commit-with-created-to"),
    # Issue #187 AC-2.4, AC-2.5 (design D6, D7): no source at all, and two free sources, the query file a searchable
    # query the refusal test writes into the project.
    pytest.param((), id="no-query-query-file-or-phrase"),
    pytest.param((QUERY, OPTION_QUERY_FILE, QUERY_FILE), id="query-and-query-file"),
)


@pytest.mark.parametrize(argnames="argv", argvalues=REFUSED_ARGVS)
def test_a_malformed_argument_sends_nothing_and_exits_2(
    argv: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5 (D3): an unknown option or kind, a query that is not searchable, a created end outside D3's grammar, a
    limit below one, each filter with ``--kind commit``, and (issue #187 AC-2.4, AC-2.5) no query, query file or
    phrase, or both a query and a query file, send no request, print nothing and exit 2. The query file ``QUERY_FILE``
    is in the project and holds a searchable query, so only the two free sources refuse it. The fake host answers any
    request, so a wrapper that sends one is judged by this oracle."""
    (project / QUERY_FILE).write_bytes(data=QUERY_FILE_BYTES)
    fake_gitlab.script_next(body=[])

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=argv)

    assert run.code == EXIT_USAGE, f"a malformed `issue search` exits {EXIT_USAGE}: {run.described()}"
    assert run.sent == (), f"a refusal sends no request (AC-2.5): {run.described()}"
    assert run.out == "", f"a refusal prints nothing on standard output: {run.described()}"


# --- AC-2.6, AC-3.3: a failed request ---------------------------------------------------------------------------------

FAILURE_ISSUE = issue(iid=1, title="needle")
FAILURE_NOTE = note(note_id=701, noteable_type=NOTEABLE_ISSUE, noteable_iid=4)
COMMIT_1_MESSAGE = "Fix the needle parser\n\nThe parser read past the end of its input."
COMMIT_1_TITLE = "Fix the needle parser"
COMMIT_2_MESSAGE = "Name the needle in the log"
COMMIT_2_TITLE = "Name the needle in the log"
COMMIT_3_MESSAGE = "Keep the needle out of the cache\n\nA second paragraph."
COMMIT_3_TITLE = "Keep the needle out of the cache"
COMMIT_1 = commit(sha=SHA_1, title=COMMIT_1_TITLE, message=COMMIT_1_MESSAGE)
COMMIT_2 = commit(sha=SHA_2, title=COMMIT_2_TITLE, message=COMMIT_2_MESSAGE)
COMMIT_3 = commit(sha=SHA_3, title=COMMIT_3_TITLE, message=COMMIT_3_MESSAGE)


@dataclass(frozen=True)
class FailureCase:
    """An argv whose answers end with an error status; every answer is asked for, the error last."""

    argv: Tuple[str, ...]
    answers: Tuple[Answer, ...]


FAILURE_CASES = (
    pytest.param(
        FailureCase(
            argv=(QUERY,),
            answers=(Answer(url=search_url(scope=SCOPE_ISSUES), body=ERROR_BODY, status=STATUS_SERVER_ERROR),),
        ),
        id="first-search-page",
    ),
    pytest.param(
        FailureCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES), body=[FAILURE_ISSUE], next_page=2),
                Answer(url=search_url(scope=SCOPE_NOTES), body=[]),
                Answer(url=search_url(scope=SCOPE_ISSUES, page=2), body=ERROR_BODY, status=STATUS_SERVER_ERROR),
            ),
        ),
        id="later-search-page",
    ),
    pytest.param(
        FailureCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES), body=[]),
                Answer(url=search_url(scope=SCOPE_NOTES), body=[FAILURE_NOTE]),
                Answer(url=parents_url(path=ISSUES_PATH, iids=(4,)), body=ERROR_BODY, status=STATUS_SERVER_ERROR),
            ),
        ),
        id="parent-list",
    ),
    # The search page holds more hits than the limit, so the limit's cut is set before `complete` fails (AC-3.3).
    pytest.param(
        FailureCase(
            argv=(QUERY, OPTION_KIND, KIND_COMMIT, OPTION_LIMIT, "1"),
            answers=(
                Answer(url=search_url(scope=SCOPE_COMMITS), body=[COMMIT_1, COMMIT_2]),
                Answer(url=commit_url(sha=SHA_1), body=ERROR_BODY, status=STATUS_SERVER_ERROR),
            ),
        ),
        id="retrieve-a-commit-after-the-limits-cut",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=FAILURE_CASES)
def test_a_failed_request_exits_1_with_nothing_printed(
    case: FailureCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.6, AC-3.3 (D2, D6): an error answer to a first or a later search page, to a parent list or to
    ``create#retrieve-a-commit`` stops the search: no later request, nothing on standard output, the error logged,
    exit 1, a cut set before it included."""
    script(fake=fake_gitlab, answers=case.answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=case.argv)

    assert run.code == EXIT_HOST_FAILURE, f"a failed request exits {EXIT_HOST_FAILURE}: {run.described()}"
    assert run.sent == gets(urls=[answer.url for answer in case.answers]), (
        f"the requests up to the failed one, and none after it: {run.described()}"
    )
    assert run.out == "", f"a failed search prints nothing on standard output: {run.described()}"
    assert logged(caplog=caplog, level=logging.ERROR), f"the entry script logs the error: {run.described()}"


# --- AC-2.6: an unusable answer (D5) ----------------------------------------------------------------------------------

#: An answered item that is a JSON string, not an object.
NOT_AN_OBJECT = "an answered item that is a string"
#: A ``created_at`` outside D3's grammar.
NOT_A_TIME = "yesterday"
UNUSABLE_ISSUE = issue(iid=1, title="needle in an issue")
UNUSABLE_MERGE_REQUEST = merge_request(iid=2, title="needle in a merge request")
UNUSABLE_ISSUE_NOTE = note(note_id=801, noteable_type=NOTEABLE_ISSUE, noteable_iid=4)
UNUSABLE_MERGE_REQUEST_NOTE = note(note_id=802, noteable_type=NOTEABLE_MERGE_REQUEST, noteable_iid=8)
UNUSABLE_ISSUE_PARENT = issue(iid=4, title="The issue the note is on")
UNUSABLE_MERGE_REQUEST_PARENT = merge_request(iid=8, title="The merge request the note is on")
ISSUE_PARENTS_URL = parents_url(path=ISSUES_PATH, iids=(4,))
MERGE_REQUEST_PARENTS_URL = parents_url(path=MERGE_REQUESTS_PATH, iids=(8,))


def search_page(*, scope: str, items: Sequence[Any]) -> Answer:
    """The one page of the ``scope`` search, answering ``items``."""
    return Answer(url=search_url(scope=scope), body=list(items))


def without(*, record: Mapping[str, Any], name: str) -> Dict[str, Any]:
    """``record`` without its key ``name``."""
    return {key: value for key, value in record.items() if key != name}


def replaced(*, record: Mapping[str, Any], name: str, value: Any) -> Dict[str, Any]:
    """``record`` with ``value`` under its key ``name``."""
    return {**record, name: value}


EMPTY_ISSUES_PAGE = search_page(scope=SCOPE_ISSUES, items=())
EMPTY_MERGE_REQUESTS_PAGE = search_page(scope=SCOPE_MERGE_REQUESTS, items=())
EMPTY_NOTES_PAGE = search_page(scope=SCOPE_NOTES, items=())
#: The scopes a no-``--kind`` run sends after ``issues``: an unusable ``issues`` answer leaves both unsent.
LATER_THAN_ISSUES = (EMPTY_MERGE_REQUESTS_PAGE, EMPTY_NOTES_PAGE)
#: A no-``--kind`` run whose notes are on an issue and on a merge request, so both parent lists are owed, the issues'
#: first.
NOTES_ON_BOTH_KINDS = (
    EMPTY_ISSUES_PAGE,
    EMPTY_MERGE_REQUESTS_PAGE,
    search_page(scope=SCOPE_NOTES, items=[UNUSABLE_ISSUE_NOTE, UNUSABLE_MERGE_REQUEST_NOTE]),
)
#: The parent lists' usable answers, scripted where a search that went on past the unusable answer would read them.
ISSUE_PARENTS = Answer(url=ISSUE_PARENTS_URL, body=[UNUSABLE_ISSUE_PARENT])
MERGE_REQUEST_PARENTS = Answer(url=MERGE_REQUEST_PARENTS_URL, body=[UNUSABLE_MERGE_REQUEST_PARENT])


@dataclass(frozen=True)
class UnusableCase:
    """An argv whose answers end with one that no hit can be read from: every answer is asked for, that one last, and
    none of ``unread``, the usable answers a search that went on past it would ask for."""

    argv: Tuple[str, ...]
    answers: Tuple[Answer, ...]
    unread: Tuple[Answer, ...] = ()


UNUSABLE_CASES = (
    # The item scopes. The first five are the first scope of a no-`--kind` run: neither `merge_requests` nor `notes` is
    # sent. Here `--label` is given: the item is unusable before a filter reads it, not an item the filter drops.
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_LABEL, "bug"),
            answers=(search_page(scope=SCOPE_ISSUES, items=[NOT_AN_OBJECT]),),
            unread=LATER_THAN_ISSUES,
        ),
        id="issues-item-not-an-object",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(search_page(scope=SCOPE_ISSUES, items=[without(record=UNUSABLE_ISSUE, name=FIELD_TITLE)]),),
            unread=LATER_THAN_ISSUES,
        ),
        id="issues-item-without-a-title",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(
                search_page(scope=SCOPE_ISSUES, items=[replaced(record=UNUSABLE_ISSUE, name=FIELD_IID, value="1")]),
            ),
            unread=LATER_THAN_ISSUES,
        ),
        id="issues-item-with-a-text-iid",
    ),
    # JSON `true` is a Python `bool`, which is an `int`: it is still no iid.
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(
                search_page(scope=SCOPE_ISSUES, items=[replaced(record=UNUSABLE_ISSUE, name=FIELD_IID, value=True)]),
            ),
            unread=LATER_THAN_ISSUES,
        ),
        id="issues-item-with-a-boolean-iid",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_CREATED_FROM, FILTER_DAY),
            answers=(
                search_page(
                    scope=SCOPE_ISSUES,
                    items=[replaced(record=UNUSABLE_ISSUE, name=FIELD_CREATED_AT, value=NOT_A_TIME)],
                ),
            ),
            unread=LATER_THAN_ISSUES,
        ),
        id="issues-item-created-at-not-a-time-with-created-from",
    ),
    # The second scope of a no-`--kind` run: `notes` is not sent.
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(
                EMPTY_ISSUES_PAGE,
                search_page(
                    scope=SCOPE_MERGE_REQUESTS,
                    items=[replaced(record=UNUSABLE_MERGE_REQUEST, name=FIELD_STATE, value=None)],
                ),
            ),
            unread=(EMPTY_NOTES_PAGE,),
        ),
        id="merge-requests-item-with-a-null-state",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_PR, OPTION_CREATED_TO, FILTER_DAY),
            answers=(
                search_page(
                    scope=SCOPE_MERGE_REQUESTS,
                    items=[replaced(record=UNUSABLE_MERGE_REQUEST, name=FIELD_CREATED_AT, value=None)],
                ),
            ),
            unread=(EMPTY_NOTES_PAGE,),
        ),
        id="merge-requests-item-created-at-null-with-created-to",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(
                search_page(scope=SCOPE_ISSUES, items=[replaced(record=UNUSABLE_ISSUE, name=FIELD_WEB_URL, value=1)]),
            ),
            unread=(EMPTY_NOTES_PAGE,),
        ),
        id="issues-item-with-a-numeric-web-url",
    ),
    # The notes: a note D5's drops would keep, or one after it, that no hit can be read from; no parent list is sent.
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(EMPTY_ISSUES_PAGE, search_page(scope=SCOPE_NOTES, items=[UNUSABLE_ISSUE_NOTE, NOT_AN_OBJECT])),
            unread=(ISSUE_PARENTS,),
        ),
        id="note-not-an-object",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(
                EMPTY_ISSUES_PAGE,
                search_page(
                    scope=SCOPE_NOTES, items=[replaced(record=UNUSABLE_ISSUE_NOTE, name=FIELD_ID, value="801")]
                ),
            ),
            unread=(ISSUE_PARENTS,),
        ),
        id="note-with-a-text-id",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE),
            answers=(
                EMPTY_ISSUES_PAGE,
                search_page(
                    scope=SCOPE_NOTES,
                    items=[replaced(record=UNUSABLE_ISSUE_NOTE, name=FIELD_NOTEABLE_IID, value="4")],
                ),
            ),
            unread=(ISSUE_PARENTS,),
        ),
        id="note-with-a-text-noteable-iid",
    ),
    # The parent lists. An unusable issue list leaves the merge-request list unsent.
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(*NOTES_ON_BOTH_KINDS, Answer(url=ISSUE_PARENTS_URL, body=[NOT_AN_OBJECT])),
            unread=(MERGE_REQUEST_PARENTS,),
        ),
        id="parent-not-an-object",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY,),
            answers=(
                *NOTES_ON_BOTH_KINDS,
                Answer(url=ISSUE_PARENTS_URL, body=[replaced(record=UNUSABLE_ISSUE_PARENT, name=FIELD_IID, value="4")]),
            ),
            unread=(MERGE_REQUEST_PARENTS,),
        ),
        id="parent-with-a-text-iid",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_PR),
            answers=(
                EMPTY_MERGE_REQUESTS_PAGE,
                search_page(scope=SCOPE_NOTES, items=[UNUSABLE_MERGE_REQUEST_NOTE]),
                Answer(
                    url=MERGE_REQUEST_PARENTS_URL,
                    body=[without(record=UNUSABLE_MERGE_REQUEST_PARENT, name=FIELD_TITLE)],
                ),
            ),
        ),
        id="parent-without-a-title",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_ISSUE, OPTION_CREATED_TO, FILTER_DAY),
            answers=(
                EMPTY_ISSUES_PAGE,
                search_page(scope=SCOPE_NOTES, items=[UNUSABLE_ISSUE_NOTE]),
                Answer(
                    url=ISSUE_PARENTS_URL,
                    body=[replaced(record=UNUSABLE_ISSUE_PARENT, name=FIELD_CREATED_AT, value=NOT_A_TIME)],
                ),
            ),
        ),
        id="parent-created-at-not-a-time-with-created-to",
    ),
    # The commits: a commit without its message is not read for its URL; an unusable read of the first printed
    # commit leaves the second's unsent.
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_COMMIT),
            answers=(search_page(scope=SCOPE_COMMITS, items=[without(record=COMMIT_1, name=FIELD_MESSAGE)]),),
            unread=(Answer(url=commit_url(sha=SHA_1), body=retrieved_commit(record=COMMIT_1)),),
        ),
        id="commit-without-a-message",
    ),
    pytest.param(
        UnusableCase(
            argv=(QUERY, OPTION_KIND, KIND_COMMIT),
            answers=(
                search_page(scope=SCOPE_COMMITS, items=[COMMIT_1, COMMIT_2]),
                Answer(url=commit_url(sha=SHA_1), body=COMMIT_1),
            ),
            unread=(Answer(url=commit_url(sha=SHA_2), body=retrieved_commit(record=COMMIT_2)),),
        ),
        id="retrieved-commit-without-a-web-url",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=UNUSABLE_CASES)
def test_an_unusable_answer_exits_1_with_nothing_printed(
    case: UnusableCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.6 (D5, D6): an answered search item, note, parent or commit, or a commit's read, that is not a JSON
    object, whose ``iid``, ``id`` or ``noteable_iid`` is not an integer (a JSON ``true`` included), or whose
    ``title``, ``state``, ``web_url`` or ``message`` is absent or not a string; and a ``created_at`` that is not a
    time while ``--created-from`` or ``--created-to`` is given: each stops the search as a failed request does. The
    requests are those up to the answer that holds it and none after it (no later scope, no parent list after it, no
    later commit's read), nothing is on standard output, the error is logged, exit 1. The usable answers a search
    going on past it would ask for are scripted, so such a search is judged by the request list and the exit code
    here, not stopped by an unscripted request."""
    script(fake=fake_gitlab, answers=(*case.answers, *case.unread))

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=case.argv)

    assert run.code == EXIT_HOST_FAILURE, f"an unusable answer exits {EXIT_HOST_FAILURE} (D5): {run.described()}"
    assert run.sent == gets(urls=[answer.url for answer in case.answers]), (
        f"the requests up to the unusable answer, and none after it: {run.described()}"
    )
    assert run.out == "", f"an unusable answer prints nothing on standard output: {run.described()}"
    assert logged(caplog=caplog, level=logging.ERROR), f"the entry script logs the error: {run.described()}"


# --- AC-3.1: every page up to the extra hit, and no further -----------------------------------------------------------

# The system notes' issue, which no parent list names.
SYSTEM_PARENT_IID = 60
PAGED_ISSUES = tuple(issue(iid=iid, title=f"needle page {iid}") for iid in (1, 2, 3))
PAGED_NOTE_50 = note(note_id=5100, noteable_type=NOTEABLE_ISSUE, noteable_iid=50)
PAGED_NOTE_51 = note(note_id=5200, noteable_type=NOTEABLE_ISSUE, noteable_iid=51)
PAGED_NOTE_52 = note(note_id=5300, noteable_type=NOTEABLE_ISSUE, noteable_iid=52)
PAGED_PARENT_50 = issue(iid=50, title="parent 50")
PAGED_PARENT_51 = issue(iid=51, title="parent 51")


def full_notes_page(*, first_id: int, kept: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """A full notes page, ``MAX_PER_PAGE`` notes: system notes, then ``kept`` last."""
    return [*system_notes(first_id=first_id, count=MAX_PER_PAGE - 1, noteable_iid=SYSTEM_PARENT_IID), dict(kept)]


def test_every_page_is_read_up_to_the_extra_hit_and_no_further(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1, AC-3.2 (D5, D6): with ``--kind issue --limit 3`` the hits are spread over pages, one issue per
    ``issues`` page and one kept note at the end of each full ``notes`` page (``MAX_PER_PAGE`` notes, the chunk). Round
    one reads both first pages and the first chunk's parent; round two reads both second pages and the second chunk's
    parent and so holds the extra hit: no third page of either scope is asked for, no parent list names the system
    notes' issue, three hits print with the limit's cut, exit 0."""
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=[PAGED_ISSUES[0]], next_page=2),
        Answer(url=search_url(scope=SCOPE_NOTES), body=full_notes_page(first_id=5001, kept=PAGED_NOTE_50), next_page=2),
        Answer(url=parents_url(path=ISSUES_PATH, iids=(50,)), body=[PAGED_PARENT_50]),
        Answer(url=search_url(scope=SCOPE_ISSUES, page=2), body=[PAGED_ISSUES[1]], next_page=3),
        Answer(
            url=search_url(scope=SCOPE_NOTES, page=2),
            body=full_notes_page(first_id=5101, kept=PAGED_NOTE_51),
            next_page=3,
        ),
        Answer(url=parents_url(path=ISSUES_PATH, iids=(51,)), body=[PAGED_PARENT_51]),
    )
    unread = (
        Answer(url=search_url(scope=SCOPE_ISSUES, page=3), body=[PAGED_ISSUES[2]]),
        Answer(url=search_url(scope=SCOPE_NOTES, page=3), body=[PAGED_NOTE_52]),
    )
    script(fake=fake_gitlab, answers=(*answers, *unread))

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, "3"))

    hits = (
        item_hit(kind=KIND_ISSUE, record=PAGED_ISSUES[0], state=STATE_OPEN),
        comment_hit(kind=KIND_ISSUE, parent=PAGED_PARENT_50, state=STATE_OPEN, comment=PAGED_NOTE_50),
        item_hit(kind=KIND_ISSUE, record=PAGED_ISSUES[1], state=STATE_OPEN),
    )
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=(CUT_LIMIT,))
    assert sorted(fake_gitlab.remaining()) == sorted(gets(urls=[answer.url for answer in unread])), (
        "only the third pages are left unread"
    )


def test_a_full_page_of_system_notes_ends_the_read_at_three_requests(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1 (D5, D6): with no ``--kind`` and ``--limit 1``, ``issues`` and ``merge_requests`` answer one hit each,
    and the ``notes`` first page is full, names a next page and holds only system notes. Round one sends the three
    searches and then holds the extra hit, so the recorded requests are exactly those three pages: no parent list and
    no second notes page. One hit prints with the limit's cut, exit 0."""
    first = issue(iid=1, title="needle issue")
    merged = merge_request(iid=2, title="needle merge request")
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=[first]),
        Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS), body=[merged]),
        Answer(
            url=search_url(scope=SCOPE_NOTES),
            body=system_notes(first_id=8001, count=MAX_PER_PAGE, noteable_iid=SYSTEM_PARENT_IID),
            next_page=2,
        ),
    )
    unread = Answer(url=search_url(scope=SCOPE_NOTES, page=2), body=[PAGED_NOTE_52])
    script(fake=fake_gitlab, answers=(*answers, unread))

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_LIMIT, "1"))

    hits = (item_hit(kind=KIND_ISSUE, record=first, state=STATE_OPEN),)
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=(CUT_LIMIT,))


# --- AC-3.2: the limit's cut ------------------------------------------------------------------------------------------

CUT_ISSUES = tuple(issue(iid=iid, title=f"needle {iid}") for iid in (1, 2, 3))


@pytest.mark.parametrize(
    argnames=("answered", "cut"),
    argvalues=[
        pytest.param(3, (CUT_LIMIT,), id="more-hits-than-the-limit"),
        pytest.param(2, (), id="exactly-the-limit-and-no-further-page"),
    ],
)
def test_the_cut_names_the_limit_only_when_more_hits_are_held(
    answered: int, cut: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2 (D6): with ``--limit 2``, three answered issues print two with ``["--limit"]``; exactly two, with no
    further page, print both with ``[]``; exit 0 either way."""
    answers = (
        Answer(url=search_url(scope=SCOPE_ISSUES), body=list(CUT_ISSUES[:answered])),
        Answer(url=search_url(scope=SCOPE_NOTES), body=[]),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, KIND_ISSUE, OPTION_LIMIT, "2"))

    hits = tuple(item_hit(kind=KIND_ISSUE, record=record, state=STATE_OPEN) for record in CUT_ISSUES[:2])
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=cut)


# --- AC-4.1, AC-4.2: the commit search --------------------------------------------------------------------------------


def test_a_commit_search_sends_the_commits_scope_only(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.1, AC-4.2, AC-2.2, AC-2.7 (D5, D8): ``--kind commit`` sends one search, ``scope=commits`` with
    ``search_type=basic`` and no ``ref``, then ``create#retrieve-a-commit`` for the printed hit, whose ``url`` it gives;
    the hit's ``sha`` is the commit's ``id``, its ``title`` the message's first line, ``matched`` ``message``, and its
    number, state and comment keys null; exit 0."""
    answers = (
        Answer(url=search_url(scope=SCOPE_COMMITS), body=[COMMIT_1]),
        Answer(url=commit_url(sha=SHA_1), body=retrieved_commit(record=COMMIT_1)),
    )
    script(fake=fake_gitlab, answers=answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, KIND_COMMIT))

    hits = (commit_hit(sha=SHA_1, title=COMMIT_1_TITLE),)
    assert_search(run=run, code=EXIT_OK, urls=[answer.url for answer in answers], hits=hits, cut=())
    assert_hit_shapes(out=run.out)


@pytest.mark.parametrize(
    argnames=("limit", "printed", "cut"),
    argvalues=[
        pytest.param((OPTION_LIMIT, "2"), 2, (CUT_LIMIT,), id="limit-two"),
        pytest.param((), 3, (), id="default-limit"),
    ],
)
def test_commits_over_two_pages_give_one_hit_each(
    limit: Tuple[str, ...],
    printed: int,
    cut: Tuple[str, ...],
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-4.2, AC-3.1, AC-3.2 (D5, D6): commits over two pages give one hit each, the title the message's first line;
    ``create#retrieve-a-commit`` is read once per printed hit, after the search pages, and never for an unprinted one;
    with ``--limit 2`` two print with ``["--limit"]``, with the default all three with ``[]``."""
    pages = (
        Answer(url=search_url(scope=SCOPE_COMMITS), body=[COMMIT_1], next_page=2),
        Answer(url=search_url(scope=SCOPE_COMMITS, page=2), body=[COMMIT_2, COMMIT_3]),
    )
    commits = ((SHA_1, COMMIT_1, COMMIT_1_TITLE), (SHA_2, COMMIT_2, COMMIT_2_TITLE), (SHA_3, COMMIT_3, COMMIT_3_TITLE))
    reads = tuple(Answer(url=commit_url(sha=sha), body=retrieved_commit(record=record)) for sha, record, _ in commits)
    script(fake=fake_gitlab, answers=(*pages, *reads))

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=(QUERY, OPTION_KIND, KIND_COMMIT, *limit))

    hits = tuple(commit_hit(sha=sha, title=title) for sha, _, title in commits[:printed])
    urls = [answer.url for answer in (*pages, *reads[:printed])]
    assert_search(run=run, code=EXIT_OK, urls=urls, hits=hits, cut=cut)


# --- Issue #187 AC-1.1 to AC-1.5, AC-2.1, AC-4.1, AC-4.3: a phrase, a query file and the query in the document --------

PHRASE_ISSUE = issue(iid=101, title="The forge intact after the rename")
PHRASE_MERGE_REQUEST = merge_request(iid=102, title="Keep the forge intact, quote safe")
QUERY_FILE_ISSUE = issue(iid=103, title="A needle with the forge intact")


@dataclass(frozen=True)
class SourceCase:
    """An argv giving the search text through issue #187's options, the answers it is sent, the hits it prints, its
    exit code and the search text the document names."""

    argv: Tuple[str, ...]
    answers: Tuple[Answer, ...]
    hits: Tuple[Dict[str, Any], ...]
    code: int
    query: str


PHRASE_CASES = (
    pytest.param(
        SourceCase(
            argv=(OPTION_PHRASE, PHRASE, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES, search=PHRASE_SENT), body=[PHRASE_ISSUE]),
                Answer(url=search_url(scope=SCOPE_NOTES, search=PHRASE_SENT), body=[]),
            ),
            hits=(item_hit(kind=KIND_ISSUE, record=PHRASE_ISSUE, state=STATE_OPEN),),
            code=EXIT_OK,
            query=PHRASE_TERM,
        ),
        id="a-phrase-alone-one-kind",
    ),
    pytest.param(
        SourceCase(
            argv=(OPTION_PHRASE, PHRASE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES, search=PHRASE_SENT), body=[PHRASE_ISSUE]),
                Answer(url=search_url(scope=SCOPE_MERGE_REQUESTS, search=PHRASE_SENT), body=[]),
                Answer(url=search_url(scope=SCOPE_NOTES, search=PHRASE_SENT), body=[]),
            ),
            hits=(item_hit(kind=KIND_ISSUE, record=PHRASE_ISSUE, state=STATE_OPEN),),
            code=EXIT_OK,
            query=PHRASE_TERM,
        ),
        id="a-phrase-alone-every-scope",
    ),
    pytest.param(
        SourceCase(
            argv=(QUERY, OPTION_PHRASE, PHRASE, OPTION_PHRASE, OTHER_PHRASE, OPTION_KIND, KIND_PR),
            answers=(
                Answer(
                    url=search_url(scope=SCOPE_MERGE_REQUESTS, search=QUERY_AND_PHRASES_SENT),
                    body=[PHRASE_MERGE_REQUEST],
                ),
                Answer(url=search_url(scope=SCOPE_NOTES, search=QUERY_AND_PHRASES_SENT), body=[]),
            ),
            hits=(item_hit(kind=KIND_PR, record=PHRASE_MERGE_REQUEST, state=STATE_OPEN),),
            code=EXIT_OK,
            query=QUERY_AND_PHRASES,
        ),
        id="the-query-then-the-phrases-in-the-order-given",
    ),
    pytest.param(
        SourceCase(
            argv=(OPTION_PHRASE, OTHER_PHRASE, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES, search=OTHER_PHRASE_SENT), body=[]),
                Answer(url=search_url(scope=SCOPE_NOTES, search=OTHER_PHRASE_SENT), body=[]),
            ),
            hits=(),
            code=EXIT_NO_HIT,
            query=OTHER_PHRASE_TERM,
        ),
        id="a-phrase-with-no-hit-exits-10",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=PHRASE_CASES)
def test_a_phrase_is_sent_as_one_quoted_term_of_search(
    case: SourceCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-1.1, AC-1.2, AC-1.3, AC-1.5, AC-4.1, AC-4.3 (design D6, D7): from an argv holding no ``"``, each
    ``--phrase`` is sent enclosed in ``"`` (``%22``) as one term of every scope's ``search``, after the free query and
    in the order given; the document names that search text first, on exit 0 and on exit 10."""
    quoted = [argument for argument in case.argv if PHRASE_QUOTE in argument]
    assert quoted == [], f"the argv of a phrase case holds no {PHRASE_QUOTE} (AC-1.5): {quoted}"
    script(fake=fake_gitlab, answers=case.answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=case.argv)

    assert_search(
        run=run,
        code=case.code,
        urls=[answer.url for answer in case.answers],
        hits=case.hits,
        cut=(),
        query=case.query,
    )


QUERY_FILE_CASES = (
    pytest.param(
        SourceCase(
            argv=(OPTION_QUERY_FILE, QUERY_FILE, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES, search=QUERY_FILE_SENT), body=[QUERY_FILE_ISSUE]),
                Answer(url=search_url(scope=SCOPE_NOTES, search=QUERY_FILE_SENT), body=[]),
            ),
            hits=(item_hit(kind=KIND_ISSUE, record=QUERY_FILE_ISSUE, state=STATE_OPEN),),
            code=EXIT_OK,
            query=QUERY_FILE_TEXT,
        ),
        id="the-query-file-alone",
    ),
    pytest.param(
        SourceCase(
            argv=(OPTION_QUERY_FILE, QUERY_FILE, OPTION_PHRASE, OTHER_PHRASE, OPTION_KIND, KIND_ISSUE),
            answers=(
                Answer(url=search_url(scope=SCOPE_ISSUES, search=QUERY_FILE_AND_PHRASE_SENT), body=[QUERY_FILE_ISSUE]),
                Answer(url=search_url(scope=SCOPE_NOTES, search=QUERY_FILE_AND_PHRASE_SENT), body=[]),
            ),
            hits=(item_hit(kind=KIND_ISSUE, record=QUERY_FILE_ISSUE, state=STATE_OPEN),),
            code=EXIT_OK,
            query=QUERY_FILE_AND_PHRASE,
        ),
        id="the-query-file-then-a-phrase",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=QUERY_FILE_CASES)
def test_a_query_file_sends_its_text(
    case: SourceCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-2.1, AC-1.2, AC-4.1 (design D6, D7): ``--query-file`` names a file in the project holding a query
    with its own ``"``-quoted term and a line end; its text, the line end and outer white space removed, is the free
    query sent as ``search``, any phrase after it, and the document names that search text first."""
    (project / QUERY_FILE).write_bytes(data=QUERY_FILE_BYTES)
    script(fake=fake_gitlab, answers=case.answers)

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=case.argv)

    assert_search(
        run=run,
        code=case.code,
        urls=[answer.url for answer in case.answers],
        hits=case.hits,
        cut=(),
        query=case.query,
    )


REFUSED_PHRASES = (
    pytest.param((QUERY, OPTION_PHRASE, 'forge "intact'), id="a-phrase-holding-a-quote"),
    pytest.param((QUERY, OPTION_PHRASE, PHRASE_TERM), id="a-phrase-quoted-whole"),
    pytest.param((QUERY, OPTION_PHRASE, " a "), id="a-phrase-of-one-character"),
)


@pytest.mark.parametrize(argnames="argv", argvalues=REFUSED_PHRASES)
def test_a_phrase_refused_sends_nothing_and_names_the_option(
    argv: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #187 AC-1.4 (design D6): a phrase holding ``"``, or not searchable, sends no request, prints nothing on
    standard output, exits 2, and standard error names ``--phrase`` in argparse's words."""
    fake_gitlab.script_next(body=[])

    run = run_search(fake=fake_gitlab, capsys=capsys, argv=argv)

    assert run.code == EXIT_USAGE, f"a refused phrase exits {EXIT_USAGE}: {run.described()}"
    assert run.sent == (), f"a refused phrase sends no request: {run.described()}"
    assert run.out == "", f"a refused phrase prints nothing on standard output: {run.described()}"
    err = ANSI_SEQUENCE.sub(repl="", string=run.err)
    assert PHRASE_REFUSAL in err, f"standard error holds {PHRASE_REFUSAL!r} (AC-1.4): {run.described()}"


# --- AC-7.3, AC-7.4: the usage entry (D9) -----------------------------------------------------------------------------

#: A usage line of the entry script's docstring starts with this, after its indentation; the search verb's with the
#: second.
USAGE_LINE_PREFIX = "python scripts/gitlab_wrapper.py "
SEARCH_USAGE_PREFIX = f"{USAGE_LINE_PREFIX}issue search"
#: Each comment line under a usage line starts with it, after its indentation.
COMMENT_MARKER = "#"
#: What joins the lines of the entry, each stripped of its indentation and its ``#``, and replaces every run of white
#: space: a phrase wrapped onto the next line reads as one.
ENTRY_JOIN = " "
WHITE_SPACE = re.compile(pattern=r"\s+")
#: An option string named whole: no letter, digit, ``_`` or ``-`` on either side.
OPTION_EDGE_BEFORE = r"(?<![\w-])"
OPTION_EDGE_AFTER = r"(?![\w-])"
#: D9's exit-code text of the entry.
EXIT_CODE_TEXT = "0 hits printed, 1 host failure, 2 usage, 10 no hit"
#: D9's four statements that each forge matches by its own rules, carried by both entry scripts' docstrings.
FORGE_RULE_STATEMENTS = (
    "GitHub's query syntax applies, so a qualifier in the query text applies",
    "GitLab looks up the iid that a query ending in `#<digits>` names",
    "GitLab ignores a query of only a stop word",
    "GitLab's commit search also answers the commit that a SHA in the query names",
)
#: The docstring's Exit codes paragraph starts with this; in it, 10 names ``issue search`` within one ``;`` clause.
EXIT_CODES_HEADING = "Exit codes:"
TEN_NAMES_SEARCH = re.compile(pattern=r"(?<![0-9])10(?![0-9])[^;]*issue search")


def subcommand_parser(*, parser: argparse.ArgumentParser, name: str) -> Optional[argparse.ArgumentParser]:
    """The parser of ``parser``'s subcommand ``name``; ``None`` when it has no such subcommand."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            chosen = action.choices.get(name)
            return chosen if isinstance(chosen, argparse.ArgumentParser) else None
    return None


def search_usage_entry(*, doc: str) -> str:
    """The ``issue search`` entry of the usage ``doc`` (D9): its one usage line and every line under it up to the next
    usage line or the blank line ending the list, each stripped of its indentation and its ``#``, joined with one
    space and every run of white space made one space."""
    lines = doc.splitlines()
    starts = [number for number, line in enumerate(lines) if line.strip().startswith(SEARCH_USAGE_PREFIX)]
    assert len(starts) == 1, (
        f"the docstring of {fixtures.WRAPPER_FILE.name} holds {len(starts)} usage lines starting "
        f"{SEARCH_USAGE_PREFIX!r}, expected one (AC-7.3, design.md D9)"
    )
    entry = [lines[starts[0]].strip()]
    for line in lines[starts[0] + 1 :]:
        text = line.strip()
        if not text or text.startswith(USAGE_LINE_PREFIX):
            break
        entry.append(text[len(COMMENT_MARKER) :].strip() if text.startswith(COMMENT_MARKER) else text)
    return WHITE_SPACE.sub(repl=ENTRY_JOIN, string=ENTRY_JOIN.join(entry))


def names_option(*, text: str, option: str) -> bool:
    """Whether ``text`` names the option string ``option`` whole."""
    pattern = f"{OPTION_EDGE_BEFORE}{re.escape(pattern=option)}{OPTION_EDGE_AFTER}"
    return re.search(pattern=pattern, string=text) is not None


def exit_codes_paragraph(*, doc: str) -> str:
    """The docstring's Exit codes paragraph, from its heading to the next blank line, its lines joined by one space."""
    lines = doc.splitlines()
    starts = [number for number, line in enumerate(lines) if line.startswith(EXIT_CODES_HEADING)]
    assert len(starts) == 1, f"the docstring of {fixtures.WRAPPER_FILE.name} holds {len(starts)} Exit codes paragraphs"
    paragraph: List[str] = []
    for line in lines[starts[0] :]:
        if not line.strip():
            break
        paragraph.append(line.strip())
    return WHITE_SPACE.sub(repl=ENTRY_JOIN, string=ENTRY_JOIN.join(paragraph))


def test_the_usage_entry_names_the_options_the_exit_codes_and_each_forges_rules() -> None:
    """AC-7.3, AC-7.4 (D9): the entry script's parser holds ``issue search`` and one usage line of its docstring names
    it; that entry names every option string of the verb's parser but ``-h`` and ``--help``, the exit-code text
    ``EXIT_CODE_TEXT`` and each of ``FORGE_RULE_STATEMENTS``."""
    wrapper = fixtures.load_wrapper(module_name=WRAPPER_MODULE)
    group = subcommand_parser(parser=wrapper.build_parser(), name=GROUP_NAME)
    assert group is not None, f"{fixtures.WRAPPER_FILE.name} has no `{GROUP_NAME}` group"
    verb = subcommand_parser(parser=group, name=VERB_NAME)
    assert verb is not None, f"the `{GROUP_NAME}` group of {fixtures.WRAPPER_FILE.name} has no `{VERB_NAME}` (D1)"
    doc = wrapper.__doc__
    assert doc, f"{fixtures.WRAPPER_FILE} has no module docstring"

    entry = search_usage_entry(doc=doc)

    options = [option for action in verb._actions for option in action.option_strings if option not in HELP_OPTIONS]
    assert options, f"the `{GROUP_NAME} {VERB_NAME}` parser has no option string but -h and --help"
    absent = [option for option in ISSUE_187_OPTIONS if option not in options]
    assert absent == [], f"the `{GROUP_NAME} {VERB_NAME}` parser offers no {absent} (issue #187 design D6)"
    problems = [
        f"the option {option} is not named" for option in options if not names_option(text=entry, option=option)
    ]
    if EXIT_CODE_TEXT not in entry:
        problems.append(f"the exit-code text {EXIT_CODE_TEXT!r} is not in the entry")
    missing = [statement for statement in FORGE_RULE_STATEMENTS if statement not in entry]
    problems.extend(f"the statement {statement!r} is not in the entry" for statement in missing)
    assert not problems, (
        f"the `issue search` usage entry of {fixtures.WRAPPER_FILE.name} (AC-7.3, design.md D9):\n"
        + "\n".join(problems)
        + f"\nThe entry reads: {entry}"
    )


def test_the_exit_codes_paragraph_names_10_for_issue_search() -> None:
    """AC-7.3 (D9): in the entry script's Exit codes paragraph, 10 also names ``issue search`` with no hit."""
    doc = fixtures.load_wrapper(module_name=WRAPPER_MODULE).__doc__
    assert doc, f"{fixtures.WRAPPER_FILE} has no module docstring"

    paragraph = exit_codes_paragraph(doc=doc)

    assert TEN_NAMES_SEARCH.search(string=paragraph) is not None, (
        f"no clause of the Exit codes paragraph of {fixtures.WRAPPER_FILE.name} names 10 for `issue search` "
        f"(design.md D9): {paragraph}"
    )
