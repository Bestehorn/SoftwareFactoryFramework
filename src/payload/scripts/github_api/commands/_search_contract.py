"""The forge-neutral half of ``issue search`` (issue #84, design.md D2, D3 and D6 to D8): one text, shipped byte for
byte as ``github_api/commands/_search_contract.py`` and ``gitlab_api/commands/_search_contract.py``.

A project installs only its host's package, so neither package can import the other: this module imports the standard
library only, nothing of either package and nothing relative, and ``test_github_api_search_contract.py`` asserts that
the two files are one text. Each package's adapter (``_issue_search.py``) imports it from its own ``commands`` package.
It holds:

- D3's arguments: the option strings, defaults and help texts, ``add_search_arguments``, and the type functions
  ``searchable_query``, ``start_instant``, ``end_instant`` and ``positive_count``, so that a malformed argument is
  argparse's exit 2 before any credential is read or request sent. The created ends are read by D3's grammar, matched
  here (``CREATED_END_GRAMMAR``), never by the interpreter's ``fromisoformat``, so every supported Python refuses the
  same texts;
- issue #187's sources of the search text (``.claude/specs/issue-187-quote-safe-text-channels/`` design.md D6):
  ``QUERY`` optional beside ``--query-file PATH``, read by the reader the adapter injects (``TextReader``, so this
  module still imports neither package), and the repeatable ``--phrase TEXT`` (``searchable_phrase``, which refuses a
  ``"``); ``search_text``, the free query then each phrase enclosed in ``"``, one space apart;
- ``Kind``, D7's states, D8's ``matched`` values, D6's cut names and D8's ``KEY_*`` names, issue #187's ``query``
  first;
- the exit codes of the verb, ``EXIT_OK`` 0, ``EXIT_HOST_FAILURE`` 1, ``EXIT_USAGE`` 2 and ``EXIT_NO_HIT`` 10; no kind
  or filter is one only one forge expresses, so there is no exit 5 (AC-2.7);
- ``SearchRequest``, its ``query`` the search text, ``Filters`` with D5's ``admits``, and ``Hit``, D8's hit, its keys
  in D8's order;
- the handler's checks before any request, each a ``ValueError`` ending ``nothing was sent``:
  ``SearchRequest.from_args`` refuses no source and both free sources (issue #187), and ``refuse_usage`` a filter
  with ``--kind commit`` (D3);
- the Strategy each forge implements, the abstract ``SearchForge``;
- the driver both adapters' handlers call, D6's ``search_document``, returning D8's document, ``query`` first, and the
  exit code.

Not a command module: both entry scripts skip every ``_``-prefixed module of their ``commands`` package.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import abc
import argparse
import enum
import json
import re
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from typing import Any, Callable, Deque, Dict, Iterable, Iterator, List, Optional, Protocol, Sequence, Tuple

# The exit table of `issue search` (requirements.md glossary, AC-2.3 to AC-2.7): ok, host failure, usage, no hit.
EXIT_OK = 0
EXIT_HOST_FAILURE = 1
EXIT_USAGE = 2
EXIT_NO_HIT = 10

# D8's keys: the document, issue #187's `query` first (design D6), then each hit's, in D8's order.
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


# --- The vocabulary (D7, D8, D6) --------------------------------------------------------------------------------------


class Kind(enum.Enum):
    """What ``--kind`` names, and a hit's ``kind`` (D8): an issue, a PR (GitHub pull request, GitLab merge request) or
    a commit."""

    ISSUE = "issue"
    PR = "pr"
    COMMIT = "commit"


#: ``--kind``'s choices, in D3's order: ``{issue,pr,commit}``.
KIND_CHOICES = tuple(kind.value for kind in Kind)
#: The kinds searched when no ``--kind`` is given: issues and PRs/MRs (D3).
ITEM_KINDS = (Kind.ISSUE, Kind.PR)

# D7's state vocabulary; a commit's state is null, and a forge state outside the table is printed as the forge spells
# it (design.md Residuals).
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_MERGED = "merged"

# D8's `matched` values: the item's title or body, a comment, the commit's message.
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"


# --- D3: the arguments ------------------------------------------------------------------------------------------------

#: The positional: the ``argparse.Namespace`` attribute it is stored under, and how usage names it.
ARG_QUERY = "query"
METAVAR_QUERY = "QUERY"
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
# How D3's usage names each option's value.
METAVAR_NAME = "NAME"
METAVAR_LOGIN = "LOGIN"
METAVAR_TIME = "TIME"
METAVAR_COUNT = "N"
#: ``QUERY`` may be left out (issue #187 design D6): argparse's ``nargs`` of an optional positional.
NARGS_OPTIONAL = "?"
#: Issue #187's sources of the search text (design D6): the free query read from a file, and a phrase, repeatable,
#: each with the ``argparse.Namespace`` attribute it is stored under and how usage names its value.
OPTION_QUERY_FILE = "--query-file"
ARG_QUERY_FILE = "query_file"
OPTION_PHRASE = "--phrase"
ARG_PHRASES = "phrases"
ACTION_APPEND = "append"
METAVAR_PATH = "PATH"
METAVAR_PHRASE = "TEXT"
#: What the search text encloses each phrase in, so a phrase may not hold it; and what separates its terms.
PHRASE_QUOTE = '"'
TERM_SEPARATOR = " "

#: D3's default limit: `list-issues`' (`issues.py` `LIST_LIMIT_DEFAULT`).
LIMIT_DEFAULT = 30
#: The floor of ``--limit``: a limit counts from one.
POSITIVE_COUNT_FLOOR = 1
#: Glossary "Searchable query": two characters or more once stripped; GitLab ignores a shorter query.
SEARCHABLE_QUERY_LENGTH = 2

# D6's cut names: the limit (named by its option string), then the forge's, in that order (D4).
CUT_LIMIT = OPTION_LIMIT
CUT_RESULT_CAP = "result_cap"
CUT_INCOMPLETE_RESULTS = "incomplete_results"

NAME_SEPARATOR = ", "
#: How every refusal of the handler's checks ends: no request was sent.
NOTHING_SENT = "nothing was sent"
#: The line ends a commit message's first line is cut at and stripped of (``first_line``).
LF = "\n"
CR = "\r"

#: D3's created-end grammar, as ``CREATED_END_GRAMMAR`` matches it after a trailing ``UTC_DESIGNATOR`` is read as
#: ``UTC_OFFSET``: Python 3.9's documented ``datetime.fromisoformat`` form
#: ``YYYY-MM-DD[*HH[:MM[:SS[.fff[fff]]]][+HH:MM[:SS[.ffffff]]]]``, with ``T`` or a space as ``*``.
CREATED_END_FORM = "YYYY-MM-DD[(T or space)HH[:MM[:SS[.fff[fff]]]][(+ or -)HH:MM[:SS[.ffffff]] or Z]]"
CREATED_END_GRAMMAR = re.compile(
    pattern=(
        r"(?P<year>[0-9]{4})-(?P<month>[0-9]{2})-(?P<day>[0-9]{2})"
        r"(?:[T ](?P<hour>[0-9]{2})"
        r"(?::(?P<minute>[0-9]{2})(?::(?P<second>[0-9]{2})(?:\.(?P<fraction>[0-9]{3}(?:[0-9]{3})?))?)?)?"
        r"(?:(?P<sign>[+-])(?P<offset_hour>[0-9]{2}):(?P<offset_minute>[0-9]{2})"
        r"(?::(?P<offset_second>[0-9]{2})(?:\.(?P<offset_fraction>[0-9]{6}))?)?)?)?"
    )
)
#: A created end's UTC designator, read as the offset Python 3.9's ``fromisoformat`` reads.
UTC_DESIGNATOR = "Z"
UTC_OFFSET = "+00:00"
NEGATIVE_OFFSET_SIGN = "-"
#: How many digits a fraction of a second carries at most: microseconds.
MICROSECOND_DIGITS = 6
#: The second a date is read as: its first by ``start_instant``, its last by ``end_instant`` (D3).
FIRST_SECOND_OF_A_DAY = time(hour=0, minute=0, second=0)
LAST_SECOND_OF_A_DAY = time(hour=23, minute=59, second=59)

HELP_QUERY = (
    "the text searched for in the titles, bodies and comments of issues and PRs/MRs, open and closed (with --kind "
    "commit: the default branch's commit messages); outer white space is removed, and two characters or more must "
    "remain; each forge matches it by its own rules; give QUERY, --query-file or --phrase, and QUERY not with "
    "--query-file"
)
HELP_QUERY_FILE = (
    "QUERY read from this UTF-8 file, its byte-order mark and final line end dropped, so a query holding quotes "
    "crosses no shell; not with QUERY"
)
HELP_PHRASE = (
    "a phrase searched for as one term, sent enclosed in double quotes after the query; repeatable, in the order "
    "given; outer white space is removed, two characters or more must remain, and it may not hold a double quote"
)
HELP_KIND = "issue, pr (a GitHub pull request, a GitLab merge request) or commit (default: issues and PRs/MRs)"
HELP_LABEL = "only the items carrying this label (GitHub: in any case; GitLab: exactly); not with --kind commit"
HELP_AUTHOR = (
    "only the items opened by this user, in any case (a GitHub login as user.login spells it, a GitLab username); "
    "not with --kind commit"
)
HELP_CREATED_FROM = (
    f"only the items created at or after this time, {CREATED_END_FORM}: a time without an offset is UTC, a date is "
    "its first second, fractions of a second are dropped; not with --kind commit"
)
HELP_CREATED_TO = (
    "only the items created at or before this time, read as --created-from reads it but a date is its last second; "
    "not with --kind commit"
)
HELP_LIMIT = f"the most hits printed (default {LIMIT_DEFAULT}); one more hit is read to state the cut"


def searchable_query(text: str) -> str:
    """``QUERY``: ``text`` with its outer white space removed (``str.strip``); a text shorter than a searchable query
    once stripped is a usage error (exit 2). argparse passes the text positionally."""
    query = text.strip()
    if len(query) < SEARCHABLE_QUERY_LENGTH:
        raise argparse.ArgumentTypeError(
            f"{text!r} is not a searchable query: {SEARCHABLE_QUERY_LENGTH} characters or more must remain once its "
            "outer white space is removed"
        )
    return query


def searchable_phrase(text: str) -> str:
    """``--phrase`` (issue #187 design D6): ``text`` read as ``searchable_query`` reads a query; a phrase holding
    ``PHRASE_QUOTE`` is a usage error (exit 2) too, for the search text encloses each phrase in ``PHRASE_QUOTE`` and
    neither forge documents an escape for one inside a quoted term. argparse passes the text positionally."""
    phrase = searchable_query(text=text)
    if PHRASE_QUOTE in phrase:
        raise argparse.ArgumentTypeError(
            f"{text!r} holds {PHRASE_QUOTE}, which a phrase may not hold: it is sent enclosed in {PHRASE_QUOTE}, and "
            f"neither forge documents an escape for a {PHRASE_QUOTE} inside a quoted term"
        )
    return phrase


def positive_count(text: str) -> int:
    """``--limit``: an integer from one; another value is a usage error (exit 2). argparse passes the text
    positionally."""
    try:
        count = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not an integer") from None
    if count < POSITIVE_COUNT_FLOOR:
        raise argparse.ArgumentTypeError(f"{count} is below {POSITIVE_COUNT_FLOOR}")
    return count


def _microseconds(*, digits: Optional[str]) -> int:
    """The microseconds a fraction of a second's ``digits`` name, ``0`` for no fraction."""
    if digits is None:
        return 0
    return int(digits) * 10 ** (MICROSECOND_DIGITS - len(digits))


def _zone(
    *, sign: Optional[str], hour: Optional[str], minute: Optional[str], second: Optional[str], fraction: Optional[str]
) -> timezone:
    """The zone an offset's parts name, UTC for no offset (D3: a time without an offset is UTC). Each part must lie in
    its range as a time of day's does; another is ``ValueError``."""
    if sign is None or hour is None or minute is None:
        return timezone.utc
    clock = time(
        hour=int(hour), minute=int(minute), second=int(second or 0), microsecond=_microseconds(digits=fraction)
    )
    offset = timedelta(hours=clock.hour, minutes=clock.minute, seconds=clock.second, microseconds=clock.microsecond)
    return timezone(offset=-offset if sign == NEGATIVE_OFFSET_SIGN else offset)


def _named_instant(*, match: re.Match[str], last_second_of_a_date: bool) -> datetime:
    """The aware instant a text ``CREATED_END_GRAMMAR`` matched names: a date as its first second, or its last with
    ``last_second_of_a_date``, in UTC; a date-time at its offset, UTC without one. A part out of its range (a month
    13, an hour 24) is ``ValueError``."""
    (
        year,
        month,
        day,
        hour,
        minute,
        second,
        fraction,
        sign,
        offset_hour,
        offset_minute,
        offset_second,
        offset_fraction,
    ) = match.groups()
    if hour is None:
        clock = LAST_SECOND_OF_A_DAY if last_second_of_a_date else FIRST_SECOND_OF_A_DAY
        zone = timezone.utc
    else:
        clock = time(
            hour=int(hour), minute=int(minute or 0), second=int(second or 0), microsecond=_microseconds(digits=fraction)
        )
        zone = _zone(sign=sign, hour=offset_hour, minute=offset_minute, second=offset_second, fraction=offset_fraction)
    return datetime(
        year=int(year),
        month=int(month),
        day=int(day),
        hour=clock.hour,
        minute=clock.minute,
        second=clock.second,
        microsecond=clock.microsecond,
        tzinfo=zone,
    )


def _instant(*, text: str, last_second_of_a_date: bool) -> datetime:
    """``text`` read by D3's rules as an aware instant in UTC without its fraction of a second: a trailing ``Z`` read
    as ``+00:00``, then ``CREATED_END_GRAMMAR`` matched whole; a text outside it, or naming no instant, is a usage
    error (exit 2)."""
    iso_text = f"{text[: -len(UTC_DESIGNATOR)]}{UTC_OFFSET}" if text.endswith(UTC_DESIGNATOR) else text
    match = CREATED_END_GRAMMAR.fullmatch(string=iso_text)
    if match is None:
        raise argparse.ArgumentTypeError(f"{text!r} is not an ISO 8601 date or date-time: {CREATED_END_FORM}")
    try:
        named = _named_instant(match=match, last_second_of_a_date=last_second_of_a_date)
        return named.astimezone(tz=timezone.utc).replace(microsecond=0)
    except (ValueError, OverflowError) as error:
        raise argparse.ArgumentTypeError(f"{text!r} names no instant: {error}") from None


def start_instant(text: str) -> datetime:
    """``--created-from``, and an item's ``created_at``: ``text`` in D3's grammar as an aware UTC instant, fractions of
    a second dropped, a time without an offset read as UTC, a date as its first second. Another text is a usage error
    (exit 2). argparse passes the text positionally."""
    return _instant(text=text, last_second_of_a_date=False)


def end_instant(text: str) -> datetime:
    """``--created-to``: read as ``start_instant`` reads it, but a date as its last second. argparse passes the text
    positionally."""
    return _instant(text=text, last_second_of_a_date=True)


class TextReader(Protocol):
    """The reader of ``--query-file`` that ``add_search_arguments`` is given (issue #187 design D6): each adapter
    injects its own package's ``text_file.read_text_file``, so this module imports neither package. Called with
    ``text=`` the path, it returns the text of the file, or raises ``argparse.ArgumentTypeError`` naming the path."""

    def __call__(self, text: str) -> str:
        """The text of the file the path ``text`` names."""


def _query_file_type(*, read_text: TextReader) -> Callable[[str], str]:
    """The ``type`` of ``--query-file`` (issue #187 design D6), built from ``read_text``: the path it is given read by
    ``read_text``, a path the reader refuses refused in the reader's words, and the text read as ``searchable_query``
    reads ``QUERY``. A text that is no searchable query is a usage error naming the path, rendered with
    ``json.dumps``, and nothing of the text."""

    def query_file(text: str) -> str:
        """``--query-file``: the searchable query the file the path ``text`` names holds. argparse passes the path
        positionally."""
        content = read_text(text=text)
        try:
            return searchable_query(text=content)
        except argparse.ArgumentTypeError:
            raise argparse.ArgumentTypeError(
                f"{json.dumps(obj=text)} holds no searchable query: {SEARCHABLE_QUERY_LENGTH} characters or more must "
                "remain once its outer white space is removed"
            ) from None

    return query_file


def add_search_arguments(*, parser: argparse.ArgumentParser, read_text: TextReader) -> None:
    """Add D3's arguments to ``parser``: ``QUERY`` (``searchable_query``), none by default; ``--kind`` with
    ``KIND_CHOICES``, none by default; ``--label`` and ``--author``; the created ends (``start_instant``,
    ``end_instant``); and ``--limit`` (``positive_count``, default ``LIMIT_DEFAULT``). Issue #187 (design D6):
    ``--query-file``, ``QUERY`` read from a file by ``read_text``, and the repeatable ``--phrase``
    (``searchable_phrase``), each none by default; which of ``QUERY``, ``--query-file`` and ``--phrase`` may come
    together is ``SearchRequest.from_args``' check. A malformed argument is argparse's exit 2."""
    parser.add_argument(
        ARG_QUERY, nargs=NARGS_OPTIONAL, type=searchable_query, default=None, metavar=METAVAR_QUERY, help=HELP_QUERY
    )
    parser.add_argument(
        OPTION_QUERY_FILE,
        dest=ARG_QUERY_FILE,
        type=_query_file_type(read_text=read_text),
        default=None,
        metavar=METAVAR_PATH,
        help=HELP_QUERY_FILE,
    )
    parser.add_argument(
        OPTION_PHRASE,
        dest=ARG_PHRASES,
        action=ACTION_APPEND,
        type=searchable_phrase,
        default=None,
        metavar=METAVAR_PHRASE,
        help=HELP_PHRASE,
    )
    parser.add_argument(OPTION_KIND, choices=KIND_CHOICES, help=HELP_KIND)
    parser.add_argument(OPTION_LABEL, metavar=METAVAR_NAME, help=HELP_LABEL)
    parser.add_argument(OPTION_AUTHOR, metavar=METAVAR_LOGIN, help=HELP_AUTHOR)
    parser.add_argument(OPTION_CREATED_FROM, type=start_instant, metavar=METAVAR_TIME, help=HELP_CREATED_FROM)
    parser.add_argument(OPTION_CREATED_TO, type=end_instant, metavar=METAVAR_TIME, help=HELP_CREATED_TO)
    parser.add_argument(
        OPTION_LIMIT, type=positive_count, default=LIMIT_DEFAULT, metavar=METAVAR_COUNT, help=HELP_LIMIT
    )


# --- The request, the filters and the hit ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Filters:
    """D3's four filters as given, ``None`` for each one not given; the created ends are aware UTC instants, as
    ``start_instant`` and ``end_instant`` give them."""

    label: Optional[str] = None
    author: Optional[str] = None
    created_from: Optional[datetime] = None
    created_to: Optional[datetime] = None

    @classmethod
    def from_args(cls, *, args: argparse.Namespace) -> Filters:
        """The filters ``args`` holds, as ``add_search_arguments`` stores them."""
        return cls(label=args.label, author=args.author, created_from=args.created_from, created_to=args.created_to)

    def given_options(self) -> List[str]:
        """The option string of each filter given, in D3's order."""
        options = (
            (OPTION_LABEL, self.label),
            (OPTION_AUTHOR, self.author),
            (OPTION_CREATED_FROM, self.created_from),
            (OPTION_CREATED_TO, self.created_to),
        )
        return [option for option, value in options if value is not None]

    def _admits_label(self, *, labels: Sequence[str], fold_labels: bool) -> bool:
        """No label filter, or the label is one of ``labels``: both casefolded with ``fold_labels`` (GitHub), exactly
        without it (GitLab)."""
        if self.label is None:
            return True
        if fold_labels:
            return self.label.casefold() in [name.casefold() for name in labels]
        return self.label in labels

    def _admits_author(self, *, author: Optional[str]) -> bool:
        """No author filter, or the item has an author equal to it, both casefolded; no author is no match."""
        if self.author is None:
            return True
        return author is not None and author.casefold() == self.author.casefold()

    def _admits_created(self, *, created_at: str) -> bool:
        """No created end, or ``created_at``, read by ``start_instant``'s rules, lies within the given ends, both
        inclusive. A ``created_at`` outside D3's grammar is ``ValueError``."""
        if self.created_from is None and self.created_to is None:
            return True
        try:
            created = start_instant(text=created_at)
        except argparse.ArgumentTypeError as error:
            raise ValueError(f"the item's created_at is not a time: {error}") from None
        return (self.created_from is None or self.created_from <= created) and (
            self.created_to is None or created <= self.created_to
        )

    def admits(self, *, labels: Sequence[str], author: Optional[str], created_at: str, fold_labels: bool) -> bool:
        """D5: whether an item of ``labels``, ``author`` (``None`` for none) and ``created_at`` (the forge's text)
        matches every given filter. The GitHub adapter calls it with ``fold_labels`` true, the GitLab adapter with it
        false."""
        return (
            self._admits_label(labels=labels, fold_labels=fold_labels)
            and self._admits_author(author=author)
            and self._admits_created(created_at=created_at)
        )


def search_text(*, free: Optional[str], phrases: Sequence[str]) -> str:
    """Issue #187 design D6: the text searched for, the free query ``free`` when given, then each of ``phrases``
    enclosed in ``PHRASE_QUOTE``, in the order given, joined by ``TERM_SEPARATOR``."""
    terms = [] if free is None else [free]
    terms.extend(f"{PHRASE_QUOTE}{phrase}{PHRASE_QUOTE}" for phrase in phrases)
    return TERM_SEPARATOR.join(terms)


@dataclass(frozen=True)
class SearchRequest:
    """One ``issue search`` as parsed: the search text (``search_text``: the stripped free query, then the quoted
    phrases), the kind (``None`` for issues and PRs/MRs), the filters and the limit."""

    query: str
    kind: Optional[Kind]
    filters: Filters
    limit: int

    @classmethod
    def from_args(cls, *, args: argparse.Namespace) -> SearchRequest:
        """The request ``args`` holds, as ``add_search_arguments`` stores it: ``query`` the ``search_text`` of the free
        query, ``QUERY`` or ``--query-file``, and the phrases; ``--kind`` looked up as a ``Kind``. A request given
        ``QUERY`` alone holds ``QUERY``. Both ``QUERY`` and ``--query-file``, and none of them and no ``--phrase``,
        raise ``ValueError`` naming them and ending ``nothing was sent`` (issue #187 design D6)."""
        query: Optional[str] = args.query
        query_file: Optional[str] = args.query_file
        phrases: List[str] = [] if args.phrases is None else list(args.phrases)
        if query is not None and query_file is not None:
            raise ValueError(
                f"{METAVAR_QUERY} and {OPTION_QUERY_FILE} are both given; the free query is given once; {NOTHING_SENT}"
            )
        free = query if query is not None else query_file
        if free is None and not phrases:
            raise ValueError(
                f"nothing to search for: give {METAVAR_QUERY}, {OPTION_QUERY_FILE} or {OPTION_PHRASE}; {NOTHING_SENT}"
            )
        return cls(
            query=search_text(free=free, phrases=phrases),
            kind=None if args.kind is None else Kind(value=args.kind),
            filters=Filters.from_args(args=args),
            limit=args.limit,
        )

    def kinds(self) -> Tuple[Kind, ...]:
        """The kinds searched: the one ``--kind`` names, else ``ITEM_KINDS`` (D3)."""
        return ITEM_KINDS if self.kind is None else (self.kind,)


def refuse_usage(*, request: SearchRequest) -> None:
    """The handler's check before any request (D3): a filter given with ``--kind commit`` raises ``ValueError``
    naming, by its option string, each filter given; every other request passes."""
    given = request.filters.given_options()
    if request.kind is Kind.COMMIT and given:
        raise ValueError(
            f"{OPTION_KIND} {Kind.COMMIT.value} takes no filter; given: {NAME_SEPARATOR.join(given)}; {NOTHING_SENT}"
        )


def first_line(*, text: str) -> str:
    """The first line of a commit message ``text``, without a trailing CR: a commit hit's ``title`` (D4, D5)."""
    line = text.split(sep=LF, maxsplit=1)[0]
    return line[: -len(CR)] if line.endswith(CR) else line


@dataclass(frozen=True)
class Hit:
    """One hit of D8, its fields D8's keys in D8's order. ``url`` and ``comment_url`` may be ``None`` until
    ``SearchForge.complete`` fills them for a printed hit (D4, D5)."""

    kind: str
    number: Optional[int]
    state: Optional[str]
    sha: Optional[str]
    title: str
    url: Optional[str]
    matched: str
    comment_id: Optional[int]
    comment_url: Optional[str]

    @classmethod
    def for_item(cls, *, kind: Kind, number: int, state: str, title: str, url: Optional[str]) -> Hit:
        """An item hit: ``matched`` ``title_or_body``, no SHA, no comment."""
        return cls(
            kind=kind.value,
            number=number,
            state=state,
            sha=None,
            title=title,
            url=url,
            matched=MATCHED_TITLE_OR_BODY,
            comment_id=None,
            comment_url=None,
        )

    @classmethod
    def for_comment(cls, *, item: Hit, comment_id: int, comment_url: Optional[str]) -> Hit:
        """A comment hit: its item hit's kind, number, state, title and URL, ``matched`` ``comment``, and the
        comment's id and web URL."""
        return cls(
            kind=item.kind,
            number=item.number,
            state=item.state,
            sha=None,
            title=item.title,
            url=item.url,
            matched=MATCHED_COMMENT,
            comment_id=comment_id,
            comment_url=comment_url,
        )

    @classmethod
    def for_commit(cls, *, sha: str, message: str, url: Optional[str]) -> Hit:
        """A commit hit: ``kind`` ``commit``, no number or state, the message's first line as its title, ``matched``
        ``message``, no comment."""
        return cls(
            kind=Kind.COMMIT.value,
            number=None,
            state=None,
            sha=sha,
            title=first_line(text=message),
            url=url,
            matched=MATCHED_MESSAGE,
            comment_id=None,
            comment_url=None,
        )

    def to_document(self) -> Dict[str, Any]:
        """The hit as D8 prints it: a mapping of D8's keys, in D8's order."""
        return {
            KEY_KIND: self.kind,
            KEY_NUMBER: self.number,
            KEY_STATE: self.state,
            KEY_SHA: self.sha,
            KEY_TITLE: self.title,
            KEY_URL: self.url,
            KEY_MATCHED: self.matched,
            KEY_COMMENT_ID: self.comment_id,
            KEY_COMMENT_URL: self.comment_url,
        }


# --- The Strategy (D2) ------------------------------------------------------------------------------------------------


class SearchForge(abc.ABC):
    """The Strategy each forge implements (D2): GitHub ``_issue_search.GitHubSearchForge``, GitLab
    ``_issue_search.GitLabSearchForge``."""

    @abc.abstractmethod
    def searches(self, *, request: SearchRequest) -> Iterable[Iterator[List[Hit]]]:
        """The forge's searches for ``request``, in merge order, each a lazy iterator over its pages, one list of hits
        per page (empty when every answer on the page drops). A search fetches a page only when the previous one is
        used up. A failed request raises the package's API error."""

    @abc.abstractmethod
    def complete(self, *, hits: Sequence[Hit]) -> List[Hit]:
        """The printed ``hits``, in order, with the URLs that only a further read gives (D4, D5). A failed request
        raises the package's API error."""

    @abc.abstractmethod
    def forge_cuts(self) -> List[str]:
        """The forge-side cut names seen during the read, in D6's order (D4); empty when none holds."""


# --- D6: the driver ---------------------------------------------------------------------------------------------------


@dataclass
class _Search:
    """One forge search as the driver reads it: its pages, the hits in hand from the pages read and not yet taken, and
    whether its pages have ended."""

    pages: Iterator[List[Hit]]
    in_hand: Deque[Hit] = field(default_factory=deque)
    ended: bool = False

    @property
    def used_up(self) -> bool:
        """Whether the search holds no further hit: none in hand and its pages ended."""
        return self.ended and not self.in_hand

    def read_page(self) -> None:
        """Ask for the search's next page: its hits are in hand, or the search's pages have ended."""
        page = next(self.pages, None)
        if page is None:
            self.ended = True
        else:
            self.in_hand.extend(page)


@dataclass
class _RoundMerge:
    """D6 steps 1 and 2 over a forge's searches: the hits taken, round after round, until ``wanted`` (the limit plus
    one) are held or every search is used up."""

    searches: List[_Search]
    wanted: int
    held: List[Hit] = field(default_factory=list)

    def _take(self, *, search: _Search) -> None:
        """Take the next hit of ``search``, asking for its next pages only while none is in hand and fewer than
        ``wanted`` hits are held."""
        while not search.in_hand and not search.ended and len(self.held) < self.wanted:
            search.read_page()
        if search.in_hand:
            self.held.append(search.in_hand.popleft())

    def run(self) -> List[Hit]:
        """The hits taken: round one asks for every search's first page and takes its next hit; every later round
        takes the next hit of each search in order and stops the moment ``wanted`` hits are held."""
        for search in self.searches:
            search.read_page()
            self._take(search=search)
        while len(self.held) < self.wanted and not all(search.used_up for search in self.searches):
            for search in self.searches:
                if len(self.held) >= self.wanted:
                    break
                self._take(search=search)
        return self.held


def search_document(*, forge: SearchForge, request: SearchRequest) -> Tuple[Dict[str, Any], int]:
    """``issue search`` (D6): the forge's searches merged in rounds until the limit plus one hits are held or every
    search is used up; the first ``limit`` of them completed by ``forge.complete``; D8's document of the request's
    search text as ``query`` (issue #187 design D6, written here so both forges print one value), those hits and the
    cut (``"--limit"`` when more than ``limit`` hits are held, then ``forge.forge_cuts()``); and ``EXIT_OK`` when a hit
    is printed, else ``EXIT_NO_HIT``, whatever the cut. A failed request propagates as ``forge`` raises it."""
    searches = [_Search(pages=iter(pages)) for pages in forge.searches(request=request)]
    held = _RoundMerge(searches=searches, wanted=request.limit + 1).run()
    printed = forge.complete(hits=held[: request.limit])
    cut = [CUT_LIMIT] if len(held) > request.limit else []
    cut.extend(forge.forge_cuts())
    document: Dict[str, Any] = {
        KEY_QUERY: request.query,
        KEY_HITS: [hit.to_document() for hit in printed],
        KEY_CUT: cut,
    }
    return document, EXIT_OK if printed else EXIT_NO_HIT
