"""The Hypothesis properties of the forge-neutral half of ``issue search``, ``commands/_search_contract.py``, on both of
its copies, ``github_api/commands/_search_contract.py`` and ``gitlab_api/commands/_search_contract.py`` (issue #84,
design.md D2, D3, D5, D6 and § Correctness Properties; AC-1.4, AC-2.5, AC-3.1).

Each property holds on each copy:

- the driver ``search_document(forge=..., request=...)`` (AC-3.1, D6), which returns D8's document and the exit code.
  Its forge is ``RecordingSearchForge``, a subclass of the contract's ``SearchForge``: ``searches(request=...)`` gives
  the drawn searches, each a lazy iterator over its drawn pages of ``Hit`` values that records each page as it is
  asked for; ``complete(hits=...)`` records the hits it is given and gives them back with a completed ``url``; and
  ``forge_cuts()`` is empty. The request is a ``SearchRequest`` (D2's ``query``, ``kind``, ``filters`` and ``limit``)
  with no kind, no filter and the drawn limit. For any searches, each a list of pages of hits, and any limit: the
  document, as JSON, is ``{"query": ..., "hits": ..., "cut": ...}`` in that key order, its ``query`` the request's
  (issue #187 design D6, AC-4.1, UB-3), its hits the first ``limit`` of the reference round merge
  (``_round_merge``: round after round, the next hit of every search that still holds one, in the searches' order)
  as ``complete`` gave them back, its cut ``["--limit"]`` exactly when the searches hold more than ``limit`` hits;
  ``complete`` was given exactly those hits; the exit code is 0 with a hit printed, else 10; every search's first page
  was asked for; and each search was asked for exactly the pages the reference driver asks for (``ReferenceDriver``).
  The reference asks, in round one, for every search's first page; it asks for a page beyond a search's first only
  when it takes that search's next hit, the pages in hand are used up and it holds fewer than ``limit + 1`` hits; and
  a later round stops the moment it holds ``limit + 1`` hits.
- ``searchable_query(text=...)`` (AC-2.5, D3): for any text, it returns ``text.strip()`` when that is two characters or
  more, and otherwise raises what argparse reports as a usage error, exit 2 (``argparse.ArgumentTypeError``,
  ``TypeError`` or ``ValueError``).
- ``start_instant(text=...)`` and ``end_instant(text=...)`` (AC-2.5, D3): for any date-time written by ``isoformat``,
  with ``T`` or a space as the separator, to any ``timespec``, and without an offset, with an offset of whole seconds
  or with ``Z`` for ``+00:00``, each gives the instant the text names as an aware ``datetime`` in UTC without its
  fraction of a second, a text without an offset read as UTC; for any date, ``start_instant`` gives its first second
  and ``end_instant`` its last, in UTC. (An offset with a fraction of a second is not drawn: the instant it names has
  a fraction whose drop D3 does not order against the conversion to UTC.)
- ``Filters(label=..., author=..., created_from=..., created_to=...)``, its fields named as the options' argparse
  dests and its created ends aware UTC instants as ``start_instant`` and ``end_instant`` give them, and its
  ``admits(labels=..., author=..., created_at=..., fold_labels=...)`` (AC-1.4, D5), for both ``fold_labels`` values:
  for any item's label names, author (``None`` for none) and ``created_at``, written as the forges write it, and any
  filters, it admits exactly what ``_reference_admits`` admits. A label is one of the label names, both casefolded
  with ``fold_labels`` true (GitHub) and exactly with it false (GitLab); an author equals the item's, both casefolded,
  and no author is no match; ``created_at``, its fraction of a second dropped, lies within the given ends, both
  inclusive. The ends are drawn within two seconds of the item's creation second, so each inclusive end and the
  dropped fraction decide some examples.

One property holds on the GitHub adapter alone, ``github_api/commands/_issue_search.py``'s pure
``github_item_hits(item=...)`` (AC-1.3, D4, D7, D8). For any search item, an issue or a pull request in any of D7's
GitHub states, with any list of text matches, its hits equal the reference ``_reference_hits``. A match names a
comment as D4 step 2 reads one: its ``object_type`` is ``IssueComment`` and its ``object_url`` ends in
``/issues/comments/<digits>``, the digits the comment's id, drawn from a small range so ids repeat. The other matches
name none: a match on the item's title or body, an ``IssueComment`` whose ``object_url`` ends in no digits, and an
``Issue`` at a comment's URL. The list may be empty. The reference gives the item hit first unless the matches are
non-empty and every one names a comment, then one comment hit per distinct id in the order the matches first name
them, so every item gives at least one hit. Each hit is compared on D8's fields: the item's kind, number, D7 state,
title and web URL in both kinds of hit, a null ``sha``, ``matched``, ``comment_id``, and the item hit's null
``comment_url``. A comment hit's ``comment_url`` is not compared: D4 has ``complete`` read it with
``issues/get-comment`` for printed hits only, and ``github_item_hits`` reads nothing.

Issue #187 (``.claude/specs/issue-187-quote-safe-text-channels/``, design.md D6, D7 and § Correctness Properties)
adds, on each contract copy, ``searchable_phrase(text=...)`` (AC-1.4, AC-1.5): every text holding ``"`` is refused as a
usage error, and every other text is accepted exactly when it is a searchable query, as its stripped text. On each
package, the contract and its adapter imported as the entry script imports them (``_package_module``), AC-1.1 and
AC-1.2: for any list of phrases ``searchable_phrase`` accepts and any optional free query (a searchable one, which may
hold its own ``"``), the request whose ``query`` is ``search_text(free=..., phrases=...)`` makes GitHub's
``_item_query`` ``q`` and GitLab's ``search`` value, the one ``registry.pages`` is given (``_RecordingRegistry``), whose
matches of ``QUOTED_TERM``, the Python spelling of design D6's ``REGEX_QUOTED_TERM``, are the free query's own matches
and then one ``"P"`` per phrase, in the order given. A match cannot span the free query and a phrase: a phrase starts
with no white space, so the quote opening it closes no earlier term. While ``searchable_phrase`` or ``search_text`` is
not written, these properties fail on the assertion naming it.

Every name and expected value is this module's own literal or oracle, never read from the module under test. The
examples of the same functions are ``src/payload/test/test_github_api_search_contract.py``'s.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. Each test takes the ``scripts_on_path``
fixture, which puts ``src/payload/scripts/`` first on ``sys.path`` as ``test_github_api_call_properties.py`` does,
through ``usefixtures``, not as an argument, because Hypothesis's ``function_scoped_fixture`` health check refuses a
function-scoped fixture in the signature of a ``@given`` test. Each test loads its contract copy by path inside its
body (``_load_by_path``), registered in ``sys.modules`` under its own key before it runs, as
``test/test_forge_gitlab_layout.py`` loads its layout module, so while a copy is not written every test fails on the
assertion that names it, never the collection. The ``github_item_hits`` test imports
``github_api.commands._issue_search`` inside its body with ``importlib.import_module``, after an assertion that its
file exists (``_issue_search``), so while that file is not written the test fails on the assertion that names it.

Run: ``python scripts/run_tests.py test/test_github_api_issue_search_properties.py`` (no network).
"""

from __future__ import annotations

import argparse
import dataclasses
import importlib
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
COMMANDS = "commands"
CONTRACT_FILE = "_search_contract.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
CONTRACT_DESCRIPTION = "the contract copy"


@dataclass(frozen=True)
class ContractCopy:
    """One copy of the contract: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


GITHUB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / CONTRACT_FILE, module="github_search_contract_properties"
)
GITLAB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / COMMANDS / CONTRACT_FILE, module="gitlab_search_contract_properties"
)
CONTRACT_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="contract_copy", argvalues=CONTRACT_COPIES, ids=PACKAGES)

# The names D2 gives the contract's members.
SEARCH_DOCUMENT = "search_document"
SEARCH_FORGE = "SearchForge"
SEARCH_REQUEST = "SearchRequest"
FILTERS = "Filters"
HIT = "Hit"
SEARCHABLE_QUERY = "searchable_query"
START_INSTANT = "start_instant"
END_INSTANT = "end_instant"
INSTANT_READERS = (START_INSTANT, END_INSTANT)


@pytest.fixture
def scripts_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The product scripts directory first on ``sys.path``, so the wrapper packages import as the entry scripts import
    them."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _contract(*, contract_copy: ContractCopy) -> ModuleType:
    """The contract copy ``contract_copy``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=contract_copy.path, name=contract_copy.module, description=CONTRACT_DESCRIPTION)


def _named(*, contract: ModuleType, name: str) -> Any:
    """The member ``name`` of ``contract``; one it does not define fails the calling test on this assertion."""
    member = getattr(contract, name, None)
    assert member is not None, f"{Path(str(contract.__file__)).relative_to(ROOT).as_posix()} defines no {name}"
    return member


# --- AC-3.1: the driver's round merge and its page reads (D6) --------------------------------------------------------

# D8's document and hit keys, issue #187's `query` first, the values every drawn hit carries, D6's limit cut and the
# exit table's codes.
KEY_QUERY = "query"
KEY_HITS = "hits"
KEY_CUT = "cut"
DOCUMENT_KEYS = [KEY_QUERY, KEY_HITS, KEY_CUT]
KEY_KIND = "kind"
KEY_NUMBER = "number"
KEY_STATE = "state"
KEY_SHA = "sha"
KEY_TITLE = "title"
KEY_URL = "url"
KEY_MATCHED = "matched"
KEY_COMMENT_ID = "comment_id"
KEY_COMMENT_URL = "comment_url"
KIND_ISSUE = "issue"
STATE_OPEN = "open"
MATCHED_TITLE_OR_BODY = "title_or_body"
CUT_LIMIT = "--limit"
EXIT_OK = 0
EXIT_NO_HIT = 10
QUERY = "duplicate defect"
ITEM_URL_ROOT = "https://forge.example/items"
#: What ``RecordingSearchForge.complete`` appends to each hit's ``url``, so a printed hit shows it was completed.
COMPLETED_SUFFIX = "#completed"

#: A drawn search: its pages, each drawn as the number of hits on it, an empty page included (GitLab's page whose
#: every answer drops, D2).
PAGE_SIZES = st.lists(elements=st.integers(min_value=0, max_value=3), min_size=1, max_size=4)
SEARCHES = st.lists(elements=PAGE_SIZES, min_size=1, max_size=4)
LIMITS = st.integers(min_value=1, max_value=12)

#: One drawn search's pages of hits, each hit D8's fields.
DrawnPages = List[List[Dict[str, Any]]]


def _drawn_hits(*, page_sizes: Sequence[Sequence[int]]) -> List[DrawnPages]:
    """The hits of searches drawn as ``page_sizes``, each D8's fields of an item hit: its own number, counted from one
    over all searches, a title naming its search, page and place, and a URL naming its number."""
    searches: List[DrawnPages] = []
    number = 0
    for search, sizes in enumerate(page_sizes):
        pages: DrawnPages = []
        for page, size in enumerate(sizes):
            hits = []
            for place in range(size):
                number += 1
                hits.append(
                    {
                        KEY_KIND: KIND_ISSUE,
                        KEY_NUMBER: number,
                        KEY_STATE: STATE_OPEN,
                        KEY_SHA: None,
                        KEY_TITLE: f"search {search} page {page} hit {place}",
                        KEY_URL: f"{ITEM_URL_ROOT}/{number}",
                        KEY_MATCHED: MATCHED_TITLE_OR_BODY,
                        KEY_COMMENT_ID: None,
                        KEY_COMMENT_URL: None,
                    }
                )
            pages.append(hits)
        searches.append(pages)
    return searches


def _round_merge(*, searches: Sequence[DrawnPages]) -> List[Dict[str, Any]]:
    """D6's merge of ``searches``, as this module states it: round after round, the next hit of every search that still
    holds one, in the searches' order; a search's hits come in page order, whatever its page boundaries."""
    streams = [[hit for page in pages for hit in page] for pages in searches]
    rounds = max(len(stream) for stream in streams)
    return [stream[level] for level in range(rounds) for stream in streams if level < len(stream)]


def _completed(*, hit: Dict[str, Any]) -> Dict[str, Any]:
    """``hit`` as ``RecordingSearchForge.complete`` gives it back: its ``url`` completed."""
    return {**hit, KEY_URL: f"{hit[KEY_URL]}{COMPLETED_SUFFIX}"}


class ReferenceDriver:
    """D6's page reads over searches given as their page sizes, for one limit, as this module states them.

    Round one asks for every search's first page and takes that search's next hit. A later round takes the next hit of
    every search, in the searches' order, and stops the moment ``limit + 1`` hits are held. Taking a search's next hit
    asks for its next page only while the pages in hand are used up, the search has a further page and fewer than
    ``limit + 1`` hits are held, so a search whose pages in hand hold no hit gives none once ``limit + 1`` are held.
    """

    def __init__(self, *, page_sizes: Sequence[Sequence[int]], limit: int) -> None:
        self.page_sizes = page_sizes
        self.wanted = limit + 1
        self.asked = [0 for _ in page_sizes]
        self.in_hand = [0 for _ in page_sizes]
        self.held = 0

    def _ask(self, *, search: int) -> None:
        """Ask for the next page of ``search``: its hits are in hand."""
        self.in_hand[search] = self.page_sizes[search][self.asked[search]]
        self.asked[search] += 1

    def _used_up(self, *, search: int) -> bool:
        """Whether ``search`` holds no further hit: none in hand and every page asked for."""
        return self.in_hand[search] == 0 and self.asked[search] == len(self.page_sizes[search])

    def _take(self, *, search: int) -> None:
        """Take the next hit of ``search``, asking for its next pages while none is in hand and fewer than ``limit + 1``
        hits are held."""
        while self.in_hand[search] == 0 and not self._used_up(search=search) and self.held < self.wanted:
            self._ask(search=search)
        if self.in_hand[search] > 0:
            self.in_hand[search] -= 1
            self.held += 1

    def pages_asked(self) -> List[int]:
        """How many pages of each search the driver asks for, in the searches' order."""
        searches = range(len(self.page_sizes))
        for search in searches:
            self._ask(search=search)
            self._take(search=search)
        while self.held < self.wanted and not all(self._used_up(search=search) for search in searches):
            for search in searches:
                if self.held >= self.wanted:
                    break
                self._take(search=search)
        return list(self.asked)


def _recording_forge(*, contract: ModuleType, pages: Sequence[Sequence[Sequence[Any]]]) -> Any:
    """A ``RecordingSearchForge`` over ``pages``, each search's pages of the contract's ``Hit`` values; its class is a
    subclass of the contract's ``SearchForge``."""
    search_forge: Any = _named(contract=contract, name=SEARCH_FORGE)

    class RecordingSearchForge(search_forge):
        """The drawn searches as a ``SearchForge``: each search a lazy iterator over its pages, recording ``(search,
        page)`` as each page is asked for; ``complete`` records the hits it is given and gives each back with its
        ``url`` completed; no forge cut."""

        def __init__(self) -> None:
            self.asked: List[Tuple[int, int]] = []
            self.completed: List[Any] = []

        def searches(self, *, request: Any) -> List[Iterator[List[Any]]]:
            """Every drawn search, in the drawn order, none of its pages asked for yet."""
            return [self._pages(search=search) for search in range(len(pages))]

        def _pages(self, *, search: int) -> Iterator[List[Any]]:
            """The pages of ``search``, each recorded when it is asked for."""
            for page, hits in enumerate(pages[search]):
                self.asked.append((search, page))
                yield list(hits)

        def complete(self, *, hits: Sequence[Any]) -> List[Any]:
            """``hits``, recorded, each with ``COMPLETED_SUFFIX`` appended to its ``url``."""
            given = list(hits)
            self.completed.extend(given)
            return [
                dataclasses.replace(hit, url=f"{hit.url}{COMPLETED_SUFFIX}")  # positional: replace takes its instance
                for hit in given
            ]

        def forge_cuts(self) -> List[str]:
            """No forge cut: the property's cut is D6's limit cut alone."""
            return []

    return RecordingSearchForge()


def _request(*, contract: ModuleType, limit: int) -> Any:
    """D2's ``SearchRequest`` with no kind, no filter and ``limit``."""
    filters = _named(contract=contract, name=FILTERS)(label=None, author=None, created_from=None, created_to=None)
    return _named(contract=contract, name=SEARCH_REQUEST)(query=QUERY, kind=None, filters=filters, limit=limit)


def _pages_asked_of(*, asked: Sequence[Tuple[int, int]], searches: int) -> List[int]:
    """How many pages of each of ``searches`` searches the recording ``asked`` holds, in the searches' order."""
    return [sum(1 for search, _ in asked if search == index) for index in range(searches)]


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# The first example loads the contract copy; a deadline would time that one-time cost against the later examples and
# report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(page_sizes=SEARCHES, limit=LIMITS)
# design § Correctness Properties AC-3.1's GitLab case: `issues` and `merge_requests` answer one hit each, the `notes`
# first page holds no hit and names a further page, `--limit 1`: exactly the three first pages are asked for.
@example(page_sizes=[[1], [1], [0, 1]], limit=1)
# A search's first page holds no hit: round one takes its next hit from its second page before the next search's.
@example(page_sizes=[[0, 1], [1], [1]], limit=1)
# The extra hit is on the first search's second page: neither search's later pages are asked for.
@example(page_sizes=[[1, 1, 1], [1, 1]], limit=2)
# Fewer hits than the limit: every page of every search is asked for, empty pages included.
@example(page_sizes=[[2, 0], [0, 0, 1]], limit=5)
def test_the_driver_prints_the_round_merge_and_reads_no_page_past_the_extra_hit(
    contract_copy: ContractCopy, page_sizes: List[List[int]], limit: int
) -> None:
    """AC-3.1 property (D6): for any searches, each a list of pages of hits, and any limit, ``search_document`` prints
    the request's query first (issue #187 AC-4.1, UB-3), then the first ``limit`` hits of the reference round merge as
    ``complete`` gave them, with the limit cut exactly when the searches hold more hits, and exits 0 with a hit
    printed, else 10; it sends every search, and asks for each search's pages exactly as the reference driver does, so
    no page beyond a search's first once it holds ``limit + 1`` hits."""
    contract = _contract(contract_copy=contract_copy)
    hit_type = _named(contract=contract, name=HIT)
    search_document = _named(contract=contract, name=SEARCH_DOCUMENT)
    drawn = _drawn_hits(page_sizes=page_sizes)
    forge = _recording_forge(
        contract=contract, pages=[[[hit_type(**hit) for hit in page] for page in pages] for pages in drawn]
    )

    document, exit_code = search_document(forge=forge, request=_request(contract=contract, limit=limit))

    merged = _round_merge(searches=drawn)
    printed = merged[:limit]
    outcome = f"searches of page sizes {page_sizes}, limit {limit}: pages asked for {forge.asked}"
    assert json.loads(s=json.dumps(obj=document)) == {
        KEY_QUERY: QUERY,
        KEY_HITS: [_completed(hit=hit) for hit in printed],
        KEY_CUT: [CUT_LIMIT] if len(merged) > limit else [],
    }, outcome
    assert list(document) == DOCUMENT_KEYS, f"the document's keys, `query` first (issue #187): {list(document)}"
    assert [hit.title for hit in forge.completed] == [hit[KEY_TITLE] for hit in printed], outcome
    assert exit_code == (EXIT_OK if printed else EXIT_NO_HIT), outcome
    asked = _pages_asked_of(asked=forge.asked, searches=len(page_sizes))
    assert all(count > 0 for count in asked), f"a search was never sent; {outcome}"
    assert asked == ReferenceDriver(page_sizes=page_sizes, limit=limit).pages_asked(), outcome


# --- AC-2.5: the query and the created ends (D3) ---------------------------------------------------------------------

#: Glossary "Searchable query": two characters or more.
SEARCHABLE_LENGTH = 2
#: What an argparse ``type`` raises for argparse to report a usage error, exit 2: ``argparse.ArgumentParser``'s
#: ``_get_value`` catches ``ArgumentTypeError``, ``TypeError`` and ``ValueError``.
ARGPARSE_REFUSALS = (argparse.ArgumentTypeError, TypeError, ValueError)
#: Query characters: some ``str.strip`` removes (white space by ``str.isspace``, ASCII and not), some it keeps (a
#: zero-width space among them), and ones a query carries.
QUERY_CHARACTERS = (
    "a",
    "é",
    "1",
    "#",
    "-",
    '"',
    " ",
    "\t",
    "\n",
    "\r",
    "\x0b",
    "\x0c",
    "\x1c",
    "\x85",
    "\xa0",
    "\u2003",
    "\u3000",
    "\u200b",
)
QUERY_TEXTS = st.text(alphabet=QUERY_CHARACTERS, max_size=6) | st.text(max_size=6)

#: ``datetime.isoformat``'s ``timespec`` values: each writes a form D3's grammar takes, from ``HH`` to ``.ffffff``.
TIMESPECS = ("auto", "hours", "minutes", "seconds", "milliseconds", "microseconds")
#: What each ``timespec`` leaves out of the written time, which the text then names as zero.
TIMESPEC_CUTS: Dict[str, Dict[str, int]] = {
    "hours": {"minute": 0, "second": 0, "microsecond": 0},
    "minutes": {"second": 0, "microsecond": 0},
}
SEPARATORS = ("T", " ")
UTC_OFFSET_TEXT = "+00:00"
UTC_DESIGNATOR = "Z"
ZONE_NONE = "no offset"
ZONE_OFFSET = "an offset"
ZONE_Z = "Z"
ZONES = (ZONE_NONE, ZONE_OFFSET, ZONE_Z)
SECONDS_PER_MINUTE = 60
MINUTES_BELOW_A_DAY = 24 * 60 - 1
SECONDS_BELOW_A_DAY = 24 * 60 * 60 - 1
#: Offsets of whole minutes and of whole seconds, each below a day either way (``datetime.timezone``'s range).
OFFSET_SECONDS = st.integers(min_value=-MINUTES_BELOW_A_DAY, max_value=MINUTES_BELOW_A_DAY).map(
    pack=lambda minutes: minutes * SECONDS_PER_MINUTE
) | st.integers(min_value=-SECONDS_BELOW_A_DAY, max_value=SECONDS_BELOW_A_DAY)
#: Times a day away from ``datetime``'s ends, so no offset moves the instant they name out of its range.
MOMENTS = st.datetimes(
    min_value=datetime(year=2, month=1, day=1),
    max_value=datetime(year=9998, month=12, day=31, hour=23, minute=59, second=59, microsecond=999999),
)
LAST_HOUR = 23
LAST_MINUTE = 59
LAST_SECOND = 59


@dataclass(frozen=True)
class WrittenTime:
    """A drawn time as written: its text, and the instant the text names, in UTC, without its fraction of a second."""

    text: str
    instant: datetime


def _written(*, moment: datetime, zone: str, offset_seconds: int, separator: str, timespec: str) -> WrittenTime:
    """``moment`` written by ``isoformat`` with ``separator`` and ``timespec``: with no offset, at the offset of
    ``offset_seconds``, or in UTC with ``Z`` for ``+00:00``; and the instant that text names, a text without an offset
    read as UTC, converted to UTC, its fraction of a second dropped."""
    offsets = {ZONE_NONE: None, ZONE_OFFSET: timezone(offset=timedelta(seconds=offset_seconds)), ZONE_Z: timezone.utc}
    zoned = moment.replace(tzinfo=offsets[zone])
    text = zoned.isoformat(sep=separator, timespec=timespec)
    if zone == ZONE_Z:
        text = f"{text[: -len(UTC_OFFSET_TEXT)]}{UTC_DESIGNATOR}"
    named = zoned.replace(**TIMESPEC_CUTS.get(timespec, {}))
    in_utc = named.replace(tzinfo=timezone.utc) if named.tzinfo is None else named.astimezone(tz=timezone.utc)
    return WrittenTime(text=text, instant=in_utc.replace(microsecond=0))


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(text=QUERY_TEXTS)
@example(text="")
@example(text="a")
@example(text=" \t a \n")
@example(text="ab")
@example(text="\u3000ab\u3000")
@example(text="\u200ba")
def test_searchable_query_accepts_exactly_the_searchable_texts(contract_copy: ContractCopy, text: str) -> None:
    """AC-2.5 property (D3): ``searchable_query`` accepts exactly the texts whose stripped length makes a searchable
    query, two characters or more, and returns the stripped text; every other text it refuses as a usage error."""
    searchable_query = _named(contract=_contract(contract_copy=contract_copy), name=SEARCHABLE_QUERY)
    stripped = text.strip()
    if len(stripped) >= SEARCHABLE_LENGTH:
        assert searchable_query(text=text) == stripped, f"searchable_query({text!r})"
    else:
        with pytest.raises(expected_exception=ARGPARSE_REFUSALS):
            searchable_query(text=text)


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
@pytest.mark.parametrize(argnames="reader", argvalues=INSTANT_READERS)
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(
    moment=MOMENTS,
    zone=st.sampled_from(elements=ZONES),
    offset_seconds=OFFSET_SECONDS,
    separator=st.sampled_from(elements=SEPARATORS),
    timespec=st.sampled_from(elements=TIMESPECS),
)
@example(
    moment=datetime(year=2026, month=12, day=19, hour=9, minute=8, second=15, microsecond=999999),
    zone=ZONE_Z,
    offset_seconds=0,
    separator="T",
    timespec="auto",
)
@example(
    moment=datetime(year=2026, month=12, day=31, hour=20, minute=30, second=5, microsecond=500000),
    zone=ZONE_OFFSET,
    offset_seconds=-8 * 60 * SECONDS_PER_MINUTE,
    separator=" ",
    timespec="milliseconds",
)
@example(
    moment=datetime(year=2026, month=1, day=1, hour=0, minute=15),
    zone=ZONE_OFFSET,
    offset_seconds=(5 * 60 + 30) * SECONDS_PER_MINUTE,
    separator="T",
    timespec="minutes",
)
@example(
    moment=datetime(year=2026, month=6, day=1, hour=12, minute=34, second=56, microsecond=1),
    zone=ZONE_NONE,
    offset_seconds=0,
    separator="T",
    timespec="hours",
)
def test_a_date_time_reads_as_the_instant_it_names_in_utc(
    contract_copy: ContractCopy,
    reader: str,
    moment: datetime,
    zone: str,
    offset_seconds: int,
    separator: str,
    timespec: str,
) -> None:
    """AC-2.5 property (D3): for any date-time written by ``isoformat``, without an offset, with one or with ``Z``,
    ``start_instant`` and ``end_instant`` each give the instant it names, an aware ``datetime`` in UTC without its
    fraction of a second; a text without an offset is read as UTC."""
    read = _named(contract=_contract(contract_copy=contract_copy), name=reader)
    written = _written(moment=moment, zone=zone, offset_seconds=offset_seconds, separator=separator, timespec=timespec)
    instant = read(text=written.text)
    outcome = f"{reader}({written.text!r}) is {instant!r}, not {written.instant!r}"
    assert isinstance(instant, datetime), outcome
    assert instant.utcoffset() == timedelta(0), outcome
    assert instant == written.instant, outcome


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(day=st.dates())
@example(day=date(year=2026, month=2, day=28))
@example(day=date(year=2024, month=2, day=29))
def test_a_date_reads_as_its_first_and_its_last_second(contract_copy: ContractCopy, day: date) -> None:
    """AC-2.5 property (D3): for any date, ``start_instant`` gives its first second and ``end_instant`` its last, each
    an aware ``datetime`` in UTC."""
    contract = _contract(contract_copy=contract_copy)
    text = day.isoformat()
    first = datetime(year=day.year, month=day.month, day=day.day, tzinfo=timezone.utc)
    last = first.replace(hour=LAST_HOUR, minute=LAST_MINUTE, second=LAST_SECOND)
    for reader, expected in ((START_INSTANT, first), (END_INSTANT, last)):
        instant = _named(contract=contract, name=reader)(text=text)
        outcome = f"{reader}({text!r}) is {instant!r}, not {expected!r}"
        assert isinstance(instant, datetime), outcome
        assert instant.utcoffset() == timedelta(0), outcome
        assert instant == expected, outcome


# --- AC-1.4: ``Filters.admits`` on both label rules (D5) ------------------------------------------------------------

#: Label names and logins are drawn from letters whose case matters: ``ß`` casefolds to ``ss`` but lowers to itself,
#: so only casefolding finds ``SS`` and ``ß`` equal; a space and a ``"``, which D4's ``q`` would carry, are kept.
NAME_CHARACTERS = ("a", "A", "s", "S", "ß", " ", '"')
NAMES = st.text(alphabet=NAME_CHARACTERS, min_size=1, max_size=3)
#: How a drawn filter respells one of the item's own values: as given, or by one of these ``str`` methods.
AS_GIVEN = "as given"
RESPELLINGS = (AS_GIVEN, "upper", "lower", "swapcase", "casefold")
#: A created end as its distance in seconds from the item's creation second, or ``None`` when it is not given.
END_SHIFTS = st.none() | st.integers(min_value=-2, max_value=2)
#: Creation instants in UTC with a fraction of a second, which ``created_at`` is read without.
CREATED_MOMENTS = st.datetimes(
    min_value=datetime(year=2000, month=1, day=1),
    max_value=datetime(year=2099, month=12, day=31, hour=23, minute=59, second=59, microsecond=999999),
    timezones=st.just(timezone.utc),
)
SECONDS_SPEC = "seconds"
MILLISECONDS_SPEC = "milliseconds"
MICROSECONDS_SPEC = "microseconds"
#: An offset east of UTC that ``created_at`` may carry, converted to UTC when it is read.
EAST_OFFSET = timezone(offset=timedelta(hours=5, minutes=30))


def _github_created_at(*, instant: datetime) -> str:
    """``instant`` as GitHub writes a search item's ``created_at``: UTC, to the second, then ``Z``."""
    return f"{instant.replace(tzinfo=None).isoformat(timespec=SECONDS_SPEC)}{UTC_DESIGNATOR}"


def _gitlab_created_at(*, instant: datetime) -> str:
    """``instant`` as GitLab writes an item's ``created_at``: UTC, to the millisecond, then ``Z``."""
    return f"{instant.replace(tzinfo=None).isoformat(timespec=MILLISECONDS_SPEC)}{UTC_DESIGNATOR}"


def _utc_offset_created_at(*, instant: datetime) -> str:
    """``instant`` in UTC to the microsecond, with the offset ``+00:00``."""
    return instant.isoformat(timespec=MICROSECONDS_SPEC)


def _east_offset_created_at(*, instant: datetime) -> str:
    """``instant`` at the offset ``+05:30``, to the millisecond."""
    return instant.astimezone(tz=EAST_OFFSET).isoformat(timespec=MILLISECONDS_SPEC)


#: The forms ``created_at`` is drawn in. ``isoformat`` cuts what its ``timespec`` leaves out, never rounds it, so each
#: form names the drawn instant's second.
CREATED_AT_FORMS: Tuple[Callable[..., str], ...] = (
    _github_created_at,
    _gitlab_created_at,
    _utc_offset_created_at,
    _east_offset_created_at,
)


@dataclass(frozen=True)
class AdmitsCase:
    """One drawn item and filters: the item's label names, its author (``None`` for none), its creation instant in UTC
    with its fraction of a second, and the form its ``created_at`` is written in (``CREATED_AT_FORMS``); the label and
    author filters, ``None`` when not given; and each created end as its distance in seconds from the item's creation
    second, ``None`` when not given."""

    labels: Tuple[str, ...]
    author: Optional[str]
    created: datetime
    form: int
    label: Optional[str]
    author_filter: Optional[str]
    from_shift: Optional[int]
    to_shift: Optional[int]


def _respelled(*, name: str, respelling: str) -> str:
    """``name`` as ``respelling`` spells it: as given, or by that ``str`` method."""
    return name if respelling == AS_GIVEN else getattr(name, respelling)()


def _filter_values(*, names: Sequence[str]) -> st.SearchStrategy[Optional[str]]:
    """A filter value: none, any name, or one of ``names`` respelled, so a drawn filter often names the item's own value
    in another case."""
    respelled: st.SearchStrategy[str] = st.nothing()
    if names:
        respelled = st.builds(
            _respelled,  # positional: st.builds takes its target positional-only
            name=st.sampled_from(elements=names),
            respelling=st.sampled_from(elements=RESPELLINGS),
        )
    return st.none() | NAMES | respelled


@st.composite
def admits_cases(draw: st.DrawFn) -> AdmitsCase:
    """An item, its label names and author drawn first, and filters whose label and author often name the item's own
    values respelled (``_filter_values``)."""
    labels = tuple(draw(strategy=st.lists(elements=NAMES, max_size=3)))
    author = draw(strategy=st.none() | NAMES)
    return AdmitsCase(
        labels=labels,
        author=author,
        created=draw(strategy=CREATED_MOMENTS),
        form=draw(strategy=st.integers(min_value=0, max_value=len(CREATED_AT_FORMS) - 1)),
        label=draw(strategy=_filter_values(names=labels)),
        author_filter=draw(strategy=_filter_values(names=() if author is None else (author,))),
        from_shift=draw(strategy=END_SHIFTS),
        to_shift=draw(strategy=END_SHIFTS),
    )


def _end(*, second: datetime, shift: Optional[int]) -> Optional[datetime]:
    """The created end ``shift`` seconds from ``second``, ``None`` when it is not given."""
    return None if shift is None else second + timedelta(seconds=shift)


def _label_admitted(*, labels: Sequence[str], label: Optional[str], fold_labels: bool) -> bool:
    """D5's label rule: no label filter, or the label is one of ``labels``, both casefolded with ``fold_labels``."""
    if label is None:
        return True
    if fold_labels:
        return label.casefold() in [name.casefold() for name in labels]
    return label in labels


def _author_admitted(*, author: Optional[str], author_filter: Optional[str]) -> bool:
    """D5's author rule: no author filter, or the item has an author equal to it, both casefolded."""
    if author_filter is None:
        return True
    return author is not None and author.casefold() == author_filter.casefold()


def _created_admitted(*, second: datetime, created_from: Optional[datetime], created_to: Optional[datetime]) -> bool:
    """D5's created rule: the creation ``second`` at or after ``created_from`` and at or before ``created_to``, each
    when given."""
    return (created_from is None or created_from <= second) and (created_to is None or second <= created_to)


def _reference_admits(*, case: AdmitsCase, fold_labels: bool) -> bool:
    """Whether ``case``'s item matches every given filter, by D5's three rules."""
    second = case.created.replace(microsecond=0)
    return (
        _label_admitted(labels=case.labels, label=case.label, fold_labels=fold_labels)
        and _author_admitted(author=case.author, author_filter=case.author_filter)
        and _created_admitted(
            second=second,
            created_from=_end(second=second, shift=case.from_shift),
            created_to=_end(second=second, shift=case.to_shift),
        )
    )


#: The creation instant of the examples below: second 15 and a half, which ``created_at`` is read as second 15.
EXAMPLE_CREATED = datetime(
    year=2026, month=11, day=24, hour=9, minute=8, second=15, microsecond=500000, tzinfo=timezone.utc
)


def _example_case(
    *,
    labels: Tuple[str, ...] = ("bug", "In progress"),
    author: Optional[str] = "Octocat",
    form: int = 1,
    label: Optional[str] = "in progress",
    author_filter: Optional[str] = "octocat",
    from_shift: Optional[int] = 0,
    to_shift: Optional[int] = 0,
) -> AdmitsCase:
    """An item created at ``EXAMPLE_CREATED`` and its filters, by default GitHub's own case (D5): ``label:"in
    progress"`` finds the label "In progress", the author in another case, both created ends on the creation second."""
    return AdmitsCase(
        labels=labels,
        author=author,
        created=EXAMPLE_CREATED,
        form=form,
        label=label,
        author_filter=author_filter,
        from_shift=from_shift,
        to_shift=to_shift,
    )


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
@pytest.mark.parametrize(argnames="fold_labels", argvalues=(True, False), ids=("labels-casefolded", "labels-exact"))
# As for the property above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(case=admits_cases())
# Admitted with the labels casefolded only; both inclusive ends on the creation second, its fraction dropped.
@example(case=_example_case())
# `SS` and `ß` are one label casefolded and two labels exactly.
@example(case=_example_case(labels=("ß",), label="SS"))
# An item with no author never matches an author filter.
@example(case=_example_case(author=None))
# A start a second after the creation second, and an end a second before it, each refuse the item.
@example(case=_example_case(form=2, from_shift=1))
@example(case=_example_case(form=3, to_shift=-1))
# No filter admits any item, one with no label and no author included.
@example(
    case=_example_case(labels=(), author=None, form=0, label=None, author_filter=None, from_shift=None, to_shift=None)
)
def test_filters_admit_exactly_what_the_reference_admits(
    contract_copy: ContractCopy, fold_labels: bool, case: AdmitsCase
) -> None:
    """AC-1.4 property (D5), for both ``fold_labels`` values: for any label names, author and ``created_at`` of an
    item, and any filters, ``Filters.admits`` admits exactly the items the reference admits (``_reference_admits``)."""
    contract = _contract(contract_copy=contract_copy)
    second = case.created.replace(microsecond=0)
    filters = _named(contract=contract, name=FILTERS)(
        label=case.label,
        author=case.author_filter,
        created_from=_end(second=second, shift=case.from_shift),
        created_to=_end(second=second, shift=case.to_shift),
    )
    created_at = CREATED_AT_FORMS[case.form](instant=case.created)

    admitted = filters.admits(
        labels=list(case.labels), author=case.author, created_at=created_at, fold_labels=fold_labels
    )

    expected = _reference_admits(case=case, fold_labels=fold_labels)
    assert admitted is expected, f"{case!r} with created_at {created_at!r} and fold_labels {fold_labels}: {admitted!r}"


# --- AC-1.3: a GitHub search item's hits (D4, D7, D8) ----------------------------------------------------------------

ISSUE_SEARCH = "_issue_search"
ISSUE_SEARCH_MODULE = f"{GITHUB_PACKAGE}.{COMMANDS}.{ISSUE_SEARCH}"
ISSUE_SEARCH_FILE = SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / f"{ISSUE_SEARCH}.py"
#: The name D2 gives the GitHub adapter's pure item-to-hits function.
GITHUB_ITEM_HITS = "github_item_hits"

# A search item's fields as GitHub answers them (docs.github.com/en/rest/search/search, "Search issues and pull
# requests" response schema) and its text matches' fields ("Text match metadata").
FIELD_URL = "url"
FIELD_HTML_URL = "html_url"
FIELD_NUMBER = "number"
FIELD_STATE = "state"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_USER = "user"
FIELD_LOGIN = "login"
FIELD_LABELS = "labels"
FIELD_NAME = "name"
FIELD_CREATED_AT = "created_at"
FIELD_PULL_REQUEST = "pull_request"
FIELD_DIFF_URL = "diff_url"
FIELD_PATCH_URL = "patch_url"
FIELD_MERGED_AT = "merged_at"
FIELD_TEXT_MATCHES = "text_matches"
FIELD_OBJECT_URL = "object_url"
FIELD_OBJECT_TYPE = "object_type"
FIELD_PROPERTY = "property"
FIELD_FRAGMENT = "fragment"
FIELD_MATCHES = "matches"
FIELD_TEXT = "text"
FIELD_INDICES = "indices"
OBJECT_ISSUE = "Issue"
OBJECT_ISSUE_COMMENT = "IssueComment"
PROPERTY_TITLE = "title"
PROPERTY_BODY = "body"
#: GitHub's item states (D7's GitHub column), and D7's vocabulary values and D8's other hit values beyond those above.
GITHUB_OPEN = "open"
GITHUB_CLOSED = "closed"
GITHUB_STATES = (GITHUB_OPEN, GITHUB_CLOSED)
STATE_CLOSED = "closed"
STATE_MERGED = "merged"
KIND_PR = "pr"
MATCHED_COMMENT = "comment"

#: The roots a text match's ``object_url`` is drawn under: the docs' example ``repositories/<id>`` root and the
#: ``repos/<owner>/<repo>`` root of the item's own ``url``, so D4's rule is read from the URL's end only.
API_ROOTS = ("https://api.github.com/repositories/215335", "https://api.github.com/repos/o/r")
ITEM_API_ROOT = "https://api.github.com/repos/o/r"
WEB_ROOT = "https://github.com/o/r"
ISSUES_SEGMENT = "/issues/"
PULLS_SEGMENT = "/pulls/"
PULL_SEGMENT = "/pull/"
COMMENTS_SEGMENT = "/issues/comments/"
#: ``object_url`` endings after ``/issues/comments/`` that are no digits: none at all, letters, a letter after digits,
#: a slash after digits.
NON_ID_ENDINGS = ("", "abc", "12a", "12/")
#: Comment ids: a small range, so the matches of one item often name one comment twice, and any id.
COMMENT_IDS = st.integers(min_value=1, max_value=4) | st.integers(min_value=1, max_value=2**53)
ITEM_NUMBERS = st.integers(min_value=1, max_value=10**6)
ITEM_TITLES = st.text(max_size=12)
ITEM_BODY = "The loop files the same defect twice."
ITEM_LOGIN = "octocat"
ITEM_LABEL = "bug"
ITEM_CREATED_AT = "2026-11-24T09:08:15Z"
ITEM_MERGED_AT = "2026-11-25T10:00:00Z"
DIFF_SUFFIX = ".diff"
PATCH_SUFFIX = ".patch"
FRAGMENT_PREFIX = "the "
FRAGMENT = f"{FRAGMENT_PREFIX}{QUERY} again"
#: What ``_hit_fields`` reads for a field the hit lacks, so a missing field fails the comparison.
NO_FIELD = "<no such field>"


@dataclass(frozen=True)
class TextMatch:
    """One drawn text match: its ``object_type``, ``object_url`` and ``property``, and the id of the comment it names by
    D4 step 2, ``None`` when it names none."""

    object_type: str
    object_url: str
    property_name: str
    comment_id: Optional[int]


@dataclass(frozen=True)
class ItemCase:
    """One drawn search item: its number, whether it is a pull request, its GitHub ``state``, whether its
    ``pull_request.merged_at`` is set (a closed pull request only), its title, and its text matches in answer order."""

    number: int
    pull_request: bool
    state: str
    merged: bool
    title: str
    matches: Tuple[TextMatch, ...]


def _comment_match(*, api_root: str, comment_id: int) -> TextMatch:
    """A match on a comment's body that names the comment ``comment_id``: ``IssueComment`` at
    ``<api_root>/issues/comments/<comment_id>``."""
    return TextMatch(
        object_type=OBJECT_ISSUE_COMMENT,
        object_url=f"{api_root}{COMMENTS_SEGMENT}{comment_id}",
        property_name=PROPERTY_BODY,
        comment_id=comment_id,
    )


def _item_match(*, api_root: str, number: int, property_name: str) -> TextMatch:
    """A match on the item's title or body (``property_name``), which names no comment: ``Issue`` at
    ``<api_root>/issues/<number>``."""
    return TextMatch(
        object_type=OBJECT_ISSUE,
        object_url=f"{api_root}{ISSUES_SEGMENT}{number}",
        property_name=property_name,
        comment_id=None,
    )


def _non_id_comment_match(*, api_root: str, ending: str) -> TextMatch:
    """An ``IssueComment`` match whose ``object_url`` ends in no digits after ``/issues/comments/``: by D4 step 2 it
    names no comment."""
    return TextMatch(
        object_type=OBJECT_ISSUE_COMMENT,
        object_url=f"{api_root}{COMMENTS_SEGMENT}{ending}",
        property_name=PROPERTY_BODY,
        comment_id=None,
    )


def _issue_at_comment_url_match(*, api_root: str, comment_id: int) -> TextMatch:
    """An ``Issue`` match whose ``object_url`` ends in ``/issues/comments/<digits>``: by D4 step 2, which asks for the
    ``IssueComment`` type as well, it names no comment."""
    return TextMatch(
        object_type=OBJECT_ISSUE,
        object_url=f"{api_root}{COMMENTS_SEGMENT}{comment_id}",
        property_name=PROPERTY_BODY,
        comment_id=None,
    )


@st.composite
def item_cases(draw: st.DrawFn) -> ItemCase:
    """A search item, an issue or a pull request in any GitHub state, a closed pull request merged or not, with any
    list of text matches: all of them naming comments (at least one), or any mix of comment matches and matches that
    name none, the empty list included."""
    number = draw(strategy=ITEM_NUMBERS)
    pull_request = draw(strategy=st.booleans())
    state = draw(strategy=st.sampled_from(elements=GITHUB_STATES))
    merged = pull_request and state == GITHUB_CLOSED and draw(strategy=st.booleans())
    api_root = draw(strategy=st.sampled_from(elements=API_ROOTS))
    comments = COMMENT_IDS.map(pack=lambda comment_id: _comment_match(api_root=api_root, comment_id=comment_id))
    others = (
        st.sampled_from(elements=(PROPERTY_TITLE, PROPERTY_BODY)).map(
            pack=lambda name: _item_match(api_root=api_root, number=number, property_name=name)
        )
        | st.sampled_from(elements=NON_ID_ENDINGS).map(
            pack=lambda ending: _non_id_comment_match(api_root=api_root, ending=ending)
        )
        | COMMENT_IDS.map(pack=lambda comment_id: _issue_at_comment_url_match(api_root=api_root, comment_id=comment_id))
    )
    matches = draw(
        strategy=st.lists(elements=comments, min_size=1, max_size=5) | st.lists(elements=comments | others, max_size=6)
    )
    return ItemCase(
        number=number,
        pull_request=pull_request,
        state=state,
        merged=merged,
        title=draw(strategy=ITEM_TITLES),
        matches=tuple(matches),
    )


def _web_url(*, case: ItemCase) -> str:
    """The item's web URL, its ``html_url``: ``/pull/<number>`` for a pull request, else ``/issues/<number>``."""
    return f"{WEB_ROOT}{PULL_SEGMENT if case.pull_request else ISSUES_SEGMENT}{case.number}"


def _text_match(*, match: TextMatch) -> Dict[str, Any]:
    """``match`` as GitHub answers a text match: its object's URL and type, the property, the fragment and the query's
    place in it."""
    start = len(FRAGMENT_PREFIX)
    return {
        FIELD_OBJECT_URL: match.object_url,
        FIELD_OBJECT_TYPE: match.object_type,
        FIELD_PROPERTY: match.property_name,
        FIELD_FRAGMENT: FRAGMENT,
        FIELD_MATCHES: [{FIELD_TEXT: QUERY, FIELD_INDICES: [start, start + len(QUERY)]}],
    }


def _search_item(*, case: ItemCase) -> Dict[str, Any]:
    """``case`` as GitHub answers a search item with the text-match media type (D4): the fields the response schema
    requires that D4 and D5 read, a pull request's ``pull_request`` object, and ``text_matches`` in the drawn order."""
    web_url = _web_url(case=case)
    item: Dict[str, Any] = {
        FIELD_URL: f"{ITEM_API_ROOT}{ISSUES_SEGMENT}{case.number}",
        FIELD_HTML_URL: web_url,
        FIELD_NUMBER: case.number,
        FIELD_STATE: case.state,
        FIELD_TITLE: case.title,
        FIELD_BODY: ITEM_BODY,
        FIELD_USER: {FIELD_LOGIN: ITEM_LOGIN},
        FIELD_LABELS: [{FIELD_NAME: ITEM_LABEL}],
        FIELD_CREATED_AT: ITEM_CREATED_AT,
        FIELD_TEXT_MATCHES: [_text_match(match=match) for match in case.matches],
    }
    if case.pull_request:
        item[FIELD_PULL_REQUEST] = {
            FIELD_URL: f"{ITEM_API_ROOT}{PULLS_SEGMENT}{case.number}",
            FIELD_HTML_URL: web_url,
            FIELD_DIFF_URL: f"{web_url}{DIFF_SUFFIX}",
            FIELD_PATCH_URL: f"{web_url}{PATCH_SUFFIX}",
            FIELD_MERGED_AT: ITEM_MERGED_AT if case.merged else None,
        }
    return item


def _reference_state(*, case: ItemCase) -> str:
    """D7's GitHub column: ``open`` is open; ``closed`` is merged for a pull request whose ``merged_at`` is set, else
    closed."""
    if case.state == GITHUB_OPEN:
        return STATE_OPEN
    return STATE_MERGED if case.pull_request and case.merged else STATE_CLOSED


def _reference_hits(*, case: ItemCase) -> List[Dict[str, Any]]:
    """design § Correctness Properties AC-1.3's reference, each hit as D8's fields: the item hit first unless the
    matches are non-empty and every one names a comment, then one comment hit per distinct comment id, in the order
    the matches first name them. Both kinds of hit carry the item's kind, number, D7 state, title and web URL and a
    null ``sha``. A comment hit holds no ``comment_url`` field here, so its ``comment_url`` is not compared: D4 has
    ``complete`` read it for printed hits only."""
    item_fields = {
        KEY_KIND: KIND_PR if case.pull_request else KIND_ISSUE,
        KEY_NUMBER: case.number,
        KEY_STATE: _reference_state(case=case),
        KEY_SHA: None,
        KEY_TITLE: case.title,
        KEY_URL: _web_url(case=case),
    }
    named = [match.comment_id for match in case.matches if match.comment_id is not None]
    hits: List[Dict[str, Any]] = []
    if not case.matches or len(named) < len(case.matches):
        hits.append({**item_fields, KEY_MATCHED: MATCHED_TITLE_OR_BODY, KEY_COMMENT_ID: None, KEY_COMMENT_URL: None})
    seen: List[int] = []
    for comment_id in named:
        if comment_id not in seen:
            seen.append(comment_id)
            hits.append({**item_fields, KEY_MATCHED: MATCHED_COMMENT, KEY_COMMENT_ID: comment_id})
    return hits


def _hit_fields(*, hit: Any, keys: Sequence[str]) -> Dict[str, Any]:
    """The fields ``keys`` of ``hit``, each read as an attribute, as the contract's ``Hit`` holds D8's keys; a field
    the hit lacks reads as ``NO_FIELD``."""
    return {key: getattr(hit, key, NO_FIELD) for key in keys}


def _issue_search() -> ModuleType:
    """``github_api.commands._issue_search`` from the product scripts directory; while its file is not written, the
    calling test fails on this assertion, and one imported from any other directory fails it too."""
    assert ISSUE_SEARCH_FILE.is_file(), f"{ISSUE_SEARCH_FILE.relative_to(ROOT).as_posix()} does not exist"
    module = importlib.import_module(name=ISSUE_SEARCH_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == ISSUE_SEARCH_FILE.resolve(), f"{module.__name__} was imported from {loaded_from}"
    return module


#: The item number and match root of the examples below: the docs' example item.
EXAMPLE_NUMBER = 132
EXAMPLE_ROOT = API_ROOTS[0]
EXAMPLE_TITLE = "The loop files a duplicate defect"


def _example_item(
    *,
    pull_request: bool = False,
    state: str = GITHUB_OPEN,
    merged: bool = False,
    matches: Tuple[TextMatch, ...] = (),
) -> ItemCase:
    """The docs' example item, by default an open issue answered with no text match."""
    return ItemCase(
        number=EXAMPLE_NUMBER,
        pull_request=pull_request,
        state=state,
        merged=merged,
        title=EXAMPLE_TITLE,
        matches=matches,
    )


def _example_comment(*, comment_id: int) -> TextMatch:
    """A match naming the comment ``comment_id`` under the examples' root."""
    return _comment_match(api_root=EXAMPLE_ROOT, comment_id=comment_id)


@pytest.mark.usefixtures("scripts_on_path")
# As for the properties above: the first example's import would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(case=item_cases())
# No text match: the item hit alone.
@example(case=_example_item())
# design D4: a comment whose item's title and body do not match gives its comment hit alone.
@example(case=_example_item(matches=(_example_comment(comment_id=25688),)))
# A title match and comments 9, 4 and 9 again: the item hit, then comment 9's hit and comment 4's.
@example(
    case=_example_item(
        matches=(
            _item_match(api_root=EXAMPLE_ROOT, number=EXAMPLE_NUMBER, property_name=PROPERTY_TITLE),
            _example_comment(comment_id=9),
            _example_comment(comment_id=4),
            _example_comment(comment_id=9),
        )
    )
)
# A closed issue whose two matches both name comment 7: one comment hit and no item hit.
@example(
    case=_example_item(state=GITHUB_CLOSED, matches=(_example_comment(comment_id=7), _example_comment(comment_id=7)))
)
# An `IssueComment` match ending in no digits names no comment: the item hit, then comment 3's.
@example(
    case=_example_item(
        matches=(_non_id_comment_match(api_root=EXAMPLE_ROOT, ending="12a"), _example_comment(comment_id=3))
    )
)
# An `Issue` match at a comment's URL names no comment: the item hit alone.
@example(case=_example_item(matches=(_issue_at_comment_url_match(api_root=EXAMPLE_ROOT, comment_id=5),)))
# A merged pull request matched only by a comment: the comment hit alone, kind `pr`, state `merged`.
@example(
    case=_example_item(
        pull_request=True, state=GITHUB_CLOSED, merged=True, matches=(_example_comment(comment_id=25688),)
    )
)
# A closed unmerged pull request matched on its body: the item hit alone, state `closed`.
@example(
    case=_example_item(
        pull_request=True,
        state=GITHUB_CLOSED,
        matches=(_item_match(api_root=EXAMPLE_ROOT, number=EXAMPLE_NUMBER, property_name=PROPERTY_BODY),),
    )
)
def test_an_item_gives_its_item_hit_unless_only_comments_matched_and_one_hit_per_matched_comment(
    case: ItemCase,
) -> None:
    """AC-1.3 property (D4): for any search item with any list of text matches, ``github_item_hits`` gives exactly the
    reference's hits (``_reference_hits``), in its order: the item hit unless the matches are non-empty and every one
    names a comment, then one comment hit per distinct comment id in first-appearance order; every item at least one
    hit."""
    github_item_hits = _named(contract=_issue_search(), name=GITHUB_ITEM_HITS)
    assert callable(github_item_hits), f"{GITHUB_ITEM_HITS} is not callable"
    item = _search_item(case=case)

    hits = list(github_item_hits(item=item))

    expected = _reference_hits(case=case)
    outcome = f"the item {item!r} gives the hits {hits!r}"
    assert hits, f"no hit; {outcome}"
    assert len(hits) == len(expected), f"{len(expected)} hits expected; {outcome}"
    assert [_hit_fields(hit=hit, keys=list(want)) for hit, want in zip(hits, expected)] == expected, outcome


# --- Issue #187 AC-1.4, AC-1.5: a phrase holding a quote is refused (design D6) ---------------------------------------

#: The names design D6 gives the contract's new members, and the character a phrase may not hold.
SEARCHABLE_PHRASE = "searchable_phrase"
SEARCH_TEXT = "search_text"
PHRASE_QUOTE = '"'
#: Any character but a surrogate, which no text from an argv holds; and any but a surrogate and ``"``.
ANY_CHARACTER = st.characters(exclude_categories=("Cs",))
ANY_BUT_A_QUOTE = st.characters(exclude_categories=("Cs",), exclude_characters=PHRASE_QUOTE)
#: The texts drawn around a ``"``: of the query characters (white space ``str.strip`` removes and keeps, and ``"``
#: again) or of any character.
AROUND_A_QUOTE = st.text(alphabet=QUERY_CHARACTERS, max_size=6) | st.text(alphabet=ANY_CHARACTER, max_size=6)


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(before=AROUND_A_QUOTE, after=AROUND_A_QUOTE)
@example(before="", after="")
@example(before="forge ", after="intact")
@example(before="", after='forge intact"')
@example(before="  forge", after="intact  ")
def test_searchable_phrase_refuses_every_text_holding_a_quote(
    contract_copy: ContractCopy, before: str, after: str
) -> None:
    """Issue #187 AC-1.4 property (design D6): every text holding ``"``, wherever it stands and whatever is around it,
    ``searchable_phrase`` refuses as a usage error, so no phrase it accepts holds one (AC-1.5)."""
    searchable_phrase = _named(contract=_contract(contract_copy=contract_copy), name=SEARCHABLE_PHRASE)
    text = f"{before}{PHRASE_QUOTE}{after}"
    with pytest.raises(expected_exception=ARGPARSE_REFUSALS):
        searchable_phrase(text=text)


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_COPY
# As for the properties above: the first example's load would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(text=QUERY_TEXTS)
@example(text="ab")
@example(text=" forge intact ")
@example(text="it's")
@example(text="a")
@example(text='a"')
@example(text="\u3000ab\u3000")
def test_searchable_phrase_accepts_exactly_the_searchable_texts_holding_no_quote(
    contract_copy: ContractCopy, text: str
) -> None:
    """Issue #187 AC-1.4 property (design D6): ``searchable_phrase`` accepts exactly the texts that hold no ``"`` and
    whose stripped length makes a searchable query, two characters or more, and returns the stripped text; every other
    text it refuses as a usage error."""
    searchable_phrase = _named(contract=_contract(contract_copy=contract_copy), name=SEARCHABLE_PHRASE)
    stripped = text.strip()
    if PHRASE_QUOTE not in text and len(stripped) >= SEARCHABLE_LENGTH:
        assert searchable_phrase(text=text) == stripped, f"searchable_phrase({text!r})"
    else:
        with pytest.raises(expected_exception=ARGPARSE_REFUSALS):
            searchable_phrase(text=text)


# --- Issue #187 AC-1.1, AC-1.2: each phrase one quoted term of what each forge is sent (design D6, D7) ---------------

#: The Python spelling of design D6's ``REGEX_QUOTED_TERM``: a ``"``-enclosed term after the start or one space, and
#: before one space or the end. It has no capturing group, so ``findall`` gives the whole matches.
QUOTED_TERM = re.compile(pattern=r'(?:\A|(?<= ))"[^"]+"(?= |\Z)')
CONTRACT_MODULE = "_search_contract"
ON_EACH_PACKAGE = pytest.mark.parametrize(argnames="package", argvalues=PACKAGES, ids=PACKAGES)
#: The contract's kind and the member every request below searches, so each forge sends one item search first.
KIND = "Kind"
KIND_ISSUE_MEMBER = "ISSUE"
#: The GitHub adapter's ``q`` of an item search (D4), and the repository it names.
GITHUB_ITEM_QUERY = "_item_query"
OWNER = "o"
REPO = "r"
#: The GitLab adapter's Strategy, its name for ``gitlab_api.registry``, the project, and the value of
#: ``analytics#search-a-project`` the search text is sent as (D5).
GITLAB_SEARCH_FORGE = "GitLabSearchForge"
GITLAB_REGISTRY = "registry"
GITLAB_PROJECT = "4242"
FIELD_SEARCH = "search"
REQUEST_LIMIT = 1
#: Phrase characters: the query characters but ``"``, so white space ``str.strip`` removes and keeps, inside a phrase
#: too.
PHRASE_CHARACTERS = tuple(character for character in QUERY_CHARACTERS if character != PHRASE_QUOTE)
PHRASE_TEXTS = st.text(alphabet=PHRASE_CHARACTERS, min_size=2, max_size=8) | st.text(
    alphabet=ANY_BUT_A_QUOTE, min_size=2, max_size=8
)
#: The phrases ``searchable_phrase`` accepts, as given: no ``"``, two characters or more once stripped.
ACCEPTED_PHRASES = PHRASE_TEXTS.filter(condition=lambda text: len(text.strip()) >= SEARCHABLE_LENGTH)
PHRASE_LISTS = st.lists(elements=ACCEPTED_PHRASES, min_size=1, max_size=4)
#: An optional free query, as given: none, or a searchable query, which may hold ``"`` of its own.
FREE_QUERIES = st.none() | QUERY_TEXTS.filter(condition=lambda text: len(text.strip()) >= SEARCHABLE_LENGTH)


def _package_module(*, package: str, module: str) -> ModuleType:
    """``<package>.commands.<module>`` from the product scripts directory, imported as the entry script imports it, so
    the adapter and the request share one contract; while its file is not written the calling test fails on this
    assertion, and one imported from any other directory fails it too."""
    path = SCRIPTS_DIR / package / COMMANDS / f"{module}.py"
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    imported = importlib.import_module(name=f"{package}.{COMMANDS}.{module}")
    loaded_from = Path(str(imported.__file__)).resolve()
    assert loaded_from == path.resolve(), f"{imported.__name__} was imported from {loaded_from}"
    return imported


class _RecordingRegistry:
    """``gitlab_api.registry`` as the GitLab adapter calls it for a search: each ``pages`` call's values recorded, and
    no item answered, so nothing is sent."""

    def __init__(self) -> None:
        self.values: List[Dict[str, Any]] = []

    def pages(self, *, transport: Any, operation_id: str, values: Mapping[str, Any]) -> Iterator[Any]:
        """Record ``values``; answer no item."""
        self.values.append(dict(values))
        return iter(())  # positional: iter takes its iterable positional-only


def _github_q(*, adapter: ModuleType, request: Any, kind: Any) -> str:
    """GitHub's ``q`` of the item search of ``kind`` for ``request`` (D4)."""
    item_query = _named(contract=adapter, name=GITHUB_ITEM_QUERY)
    return str(item_query(request=request, kind=kind, owner=OWNER, repo=REPO))


def _gitlab_search(*, adapter: ModuleType, request: Any) -> str:
    """GitLab's ``search`` value of the first scope's first page for ``request`` (D5), as ``registry.pages`` is given
    it."""
    recording = _RecordingRegistry()
    forge = _named(contract=adapter, name=GITLAB_SEARCH_FORGE)(transport=None, project=GITLAB_PROJECT)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(target=adapter, name=GITLAB_REGISTRY, value=recording)
        first = forge.searches(request=request)[0]
        next(first, None)  # positional: next takes its iterator and its default positional-only
    assert len(recording.values) == 1, f"the first scope's first page is one search: {recording.values}"
    return str(recording.values[0][FIELD_SEARCH])


@pytest.mark.usefixtures("scripts_on_path")
@ON_EACH_PACKAGE
# As for the properties above: the first example's import would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(free=FREE_QUERIES, phrases=PHRASE_LISTS)
# One phrase alone.
@example(free=None, phrases=["forge intact"])
# A free query, then two phrases in the order given.
@example(free="needle", phrases=["forge intact", "quote safe"])
# A free query holding its own quoted term, and a phrase with outer white space.
@example(free='"duplicate defect" needle', phrases=["  forge intact  "])
# A free query holding an unpaired quote, which pairs with no phrase's.
@example(free='a "b', phrases=["it's here", "zz"])
def test_each_phrase_is_one_quoted_term_of_what_each_forge_is_sent_in_the_order_given(
    package: str, free: Optional[str], phrases: List[str]
) -> None:
    """Issue #187 AC-1.1, AC-1.2 property (design D6, D7): for any phrases ``searchable_phrase`` accepts and any
    optional free query, the request whose ``query`` is ``search_text(free=..., phrases=...)`` makes GitHub's ``q`` and
    GitLab's ``search`` value hold, as ``QUOTED_TERM``'s matches, the free query's own matches, then one ``"P"`` per
    phrase ``P``, stripped, in the order given."""
    contract = _package_module(package=package, module=CONTRACT_MODULE)
    adapter = _package_module(package=package, module=ISSUE_SEARCH)
    searchable_query = _named(contract=contract, name=SEARCHABLE_QUERY)
    searchable_phrase = _named(contract=contract, name=SEARCHABLE_PHRASE)
    search_text = _named(contract=contract, name=SEARCH_TEXT)
    kind = getattr(_named(contract=contract, name=KIND), KIND_ISSUE_MEMBER)
    free_query = None if free is None else searchable_query(text=free)
    accepted = [searchable_phrase(text=phrase) for phrase in phrases]
    filters = _named(contract=contract, name=FILTERS)(label=None, author=None, created_from=None, created_to=None)
    request = _named(contract=contract, name=SEARCH_REQUEST)(
        query=search_text(free=free_query, phrases=accepted), kind=kind, filters=filters, limit=REQUEST_LIMIT
    )

    if package == GITHUB_PACKAGE:
        sent = _github_q(adapter=adapter, request=request, kind=kind)
    else:
        sent = _gitlab_search(adapter=adapter, request=request)

    own_terms = [] if free is None else QUOTED_TERM.findall(string=free.strip())
    expected = [*own_terms, *(f"{PHRASE_QUOTE}{phrase.strip()}{PHRASE_QUOTE}" for phrase in phrases)]
    terms = QUOTED_TERM.findall(string=sent)
    assert terms == expected, f"{package} is sent {sent!r}, whose quoted terms are {terms!r}, not {expected!r}"
