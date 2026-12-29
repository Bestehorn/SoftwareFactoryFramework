"""The forge-neutral half of ``issue search``, ``commands/_search_contract.py``, shipped as one text in both wrapper
packages (issue #84, design.md D2 and D3; AC-2.1, AC-2.5, AC-2.7), and the verb itself the same through both entry
scripts (D1 and D3 to D8; AC-2.1, AC-2.2, AC-2.7, AC-5.2).

What is pinned, on each copy:

- the two copies, ``github_api/commands/_search_contract.py`` and ``gitlab_api/commands/_search_contract.py``, are
  byte-identical (D2; AC-2.1's identity half);
- the exit codes are exactly D2's four, ``EXIT_OK`` 0, ``EXIT_HOST_FAILURE`` 1, ``EXIT_USAGE`` 2 and ``EXIT_NO_HIT``
  10, and the contract defines no other ``EXIT_*`` name, so none names 5, unsupported on this forge (AC-2.7);
- on a fresh parser (D3; AC-2.1, AC-2.5): ``add_search_arguments(parser=...)`` adds the positional ``QUERY`` and the
  options ``--kind``, ``--label``, ``--author``, ``--created-from``, ``--created-to`` and ``--limit`` (and issue #187's
  two, below), and no other option but ``-h``; each reads as D3's default when not given (none, and 30 for ``--limit``)
  and as given when given,
  the created ends as instants by ``start_instant`` and ``end_instant``; ``--kind`` takes exactly ``issue``, ``pr``
  and ``commit``, in that order, as D3's usage line names them; a malformed argument is refused while parsing, exit 2
  with argparse's message naming it;
- D3's type functions, each the ``type`` of an option of a parser of this module's own, by examples and refusals
  (AC-2.5): ``searchable_query`` gives the text with its outer white space removed and refuses one shorter than two
  characters once stripped; ``start_instant`` and ``end_instant`` read D3's grammar as an instant in UTC (a time
  without an offset as UTC, one with an offset converted, ``Z`` as ``+00:00``, ``T`` or a space as the separator,
  fractions of a second dropped, a date as its first second for ``start_instant`` and its last for ``end_instant``)
  and refuse a text that is no date, a month 13 and a week date, which the ``fromisoformat`` of Python 3.11 and later
  reads; ``positive_count`` reads integers from one and refuses 0 and below;
- ``refuse_usage(request=...)`` raises ``ValueError`` naming, by its option string, each filter given with the commit
  kind, and returns for a commit search with no filter and for every other kind with all four filters (D3; AC-2.5).

What is pinned through both entry scripts:

- the parsers (D1, D3; AC-2.1, AC-2.7, AC-5.2): the parser each entry script builds, ``github_wrapper._build_parser()``
  and ``gitlab_wrapper.build_parser()``, holds the verb ``issue search`` (each asserted before anything is compared);
  its arguments are D3's positional and six options, and every argument's option strings, name, dest, default,
  ``nargs``, choices and required flag are the same on both wrappers, so both offer the same kinds and filters;
- equivalent fakes (D4 to D8; AC-2.2, AC-2.7, AC-5.2): ``FakeGitHub`` and ``FakeGitLab`` each hold an open issue whose
  title matches, a closed issue matched only by a comment, an open PR/MR whose title matches and one commit, answering
  the requests D4 and D5 give each forge; the same argv, with no ``--kind`` and with ``--kind commit``, run through
  each entry script's ``main``, each forge inside its own ``monkeypatch.context()`` because both fakes patch urllib,
  exits 0 on both and prints documents whose keys are equal at every level and whose hits' ``kind``, ``state`` and
  ``matched`` are equal on both and are the expected ones, in D6's merge order.

Issue #187 (``.claude/specs/issue-187-quote-safe-text-channels/``, design.md D6; AC-1.2 to AC-1.4, AC-2.4, AC-2.5,
AC-4.1, AC-4.2) adds, on each copy, every new member read after an assertion naming it:

- ``add_search_arguments(parser=..., read_text=...)``: ``_search_parser`` asserts the keyword-only ``read_text`` on
  ``inspect.signature`` before it builds a parser, injecting this module's ``read_listed_file``, so every row built
  through it fails on that assertion until the keyword exists; ``read_text`` is annotated with the contract's
  ``TextReader``, a ``typing.Protocol``. ``QUERY`` is optional: nothing given parses, and the ``no-query`` row is a
  reading. ``--query-file PATH`` reads as ``searchable_query`` of the injected reader's text, ``--phrase TEXT`` is
  repeatable and read by ``searchable_phrase``, and a phrase holding ``"`` or not searchable is exit 2 naming
  ``--phrase``;
- ``searchable_phrase`` reads a phrase as ``searchable_query`` does and refuses one holding ``"``;
- ``search_text(free=..., phrases=...)``: the free query, then each phrase enclosed in ``"``, in the order given, one
  space apart; ``SearchRequest.from_args`` holds it as ``query`` (``QUERY`` alone as today, UB-3) and refuses no
  source, and ``QUERY`` with ``--query-file``, with a ``ValueError`` naming them and ending ``nothing was sent``;
- the equivalent fakes print one ``query`` on both forges, the query searched.

``refuse_usage``'s requests are built from D2's names as this module spells them: ``SearchRequest(query=, kind=,
filters=, limit=)``, ``Filters(label=, author=, created_from=, created_to=)`` (each filter option's dest), and
``kind`` a ``Kind`` member looked up by its value (``issue``, ``pr``, ``commit``), or ``None`` when no ``--kind`` is
given.

A copy is loaded by path from inside each test body (``_load_by_path``), registered in ``sys.modules`` under its own
key before it runs, as ``test/test_forge_gitlab_layout.py`` loads its layout module, so while a copy is not written
every test fails on the assertion naming it, never the collection. Every name, option string, default and expected
value is this module's own literal, never read from the module under test. Like every suite under
``src/payload/test/``, this module is pytest-only (cross-wrapper decision X1): the Hypothesis properties of
``searchable_query``, ``start_instant``, ``end_instant``, ``Filters.admits`` and the driver ``search_document`` on both
copies (AC-1.4, AC-2.5, AC-3.1) are ``test/test_github_api_issue_search_properties.py``'s, a module of this
repository's own suite that no project installs.

The fake hosts' modules, ``github_wrapper_fixtures.py`` and ``gitlab_wrapper_fixtures.py``, are loaded by path the same
way, under the names their own suites register them under, and each entry script as those suites load it
(``load_script``, ``load_wrapper``). While the verb is not registered, argparse refuses ``issue search`` with exit 2
and every test of the entry scripts fails on the assertion naming the missing verb or the exit code, never the
collection. The fakes' values are this module's own literals too.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_search_contract.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import re
import sys
import typing
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import zip_longest
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

PAYLOAD_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_DIR / "scripts"
COMMANDS = "commands"
CONTRACT_FILE = "_search_contract.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)


@dataclass(frozen=True)
class ContractCopy:
    """One copy of the contract: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


GITHUB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / COMMANDS / CONTRACT_FILE, module="github_search_contract_under_test"
)
GITLAB_COPY = ContractCopy(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / COMMANDS / CONTRACT_FILE, module="gitlab_search_contract_under_test"
)
CONTRACT_COPIES = (GITHUB_COPY, GITLAB_COPY)
ON_EACH_COPY = pytest.mark.parametrize(argnames="contract_copy", argvalues=CONTRACT_COPIES, ids=PACKAGES)

# The names D2 gives the contract's members.
ADD_SEARCH_ARGUMENTS = "add_search_arguments"
SEARCHABLE_QUERY = "searchable_query"
START_INSTANT = "start_instant"
END_INSTANT = "end_instant"
POSITIVE_COUNT = "positive_count"
REFUSE_USAGE = "refuse_usage"
SEARCH_REQUEST = "SearchRequest"
FILTERS = "Filters"
KIND = "Kind"
# The names issue #187's design D6 adds to the contract, and the keyword it adds to `add_search_arguments`.
SEARCHABLE_PHRASE = "searchable_phrase"
SEARCH_TEXT = "search_text"
TEXT_READER = "TextReader"
READ_TEXT = "read_text"
#: The prefix of every exit-code name of the contract (D2).
EXIT_PREFIX = "EXIT_"
#: The exit table as the search verb uses it (requirements.md glossary; D2's names): 0 ok, 1 host failure, 2 usage,
#: 10 no hit, and no 5, since every kind and filter is expressed on both forges (AC-2.7).
EXIT_TABLE: Mapping[str, int] = {
    "EXIT_OK": 0,
    "EXIT_HOST_FAILURE": 1,
    "EXIT_USAGE": 2,
    "EXIT_NO_HIT": 10,
}
EXIT_USAGE = 2

# D3's positional and option strings.
POSITIONAL_QUERY = "QUERY"
OPTION_KIND = "--kind"
OPTION_LABEL = "--label"
OPTION_AUTHOR = "--author"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
OPTION_LIMIT = "--limit"
#: Issue #187's options (design D6): the free query read from a file, and a phrase, repeatable.
OPTION_QUERY_FILE = "--query-file"
OPTION_PHRASE = "--phrase"
#: argparse's own help option, on every parser, which D3 does not list.
HELP_OPTIONS = ["-h", "--help"]
#: How an argument with more than one option string is named here, so such an argument matches no D3 option.
OPTION_JOINER = ", "
SEARCH_OPTIONS = (
    *(OPTION_KIND, OPTION_LABEL, OPTION_AUTHOR, OPTION_CREATED_FROM, OPTION_CREATED_TO, OPTION_LIMIT),
    *(OPTION_QUERY_FILE, OPTION_PHRASE),
)
#: The four filters (requirements.md glossary), in D3's order.
FILTER_OPTIONS = (OPTION_LABEL, OPTION_AUTHOR, OPTION_CREATED_FROM, OPTION_CREATED_TO)
#: ``--kind``'s choices, in D3's order: ``[--kind {issue,pr,commit}]``.
KIND_ISSUE = "issue"
KIND_PR = "pr"
KIND_COMMIT = "commit"
KIND_CHOICES = (KIND_ISSUE, KIND_PR, KIND_COMMIT)
#: How argparse's usage line names ``--kind``'s choices, as D3's usage line writes them.
KIND_USAGE = "[--kind {issue,pr,commit}]"

# D3's defaults: none for every option but `--limit`, whose default is `list-issues`' 30.
LIMIT_DEFAULT = 30
QUERY_TEXT = "needle"
DEFAULT_READING: Mapping[str, Any] = {
    POSITIONAL_QUERY: QUERY_TEXT,
    OPTION_KIND: None,
    OPTION_LABEL: None,
    OPTION_AUTHOR: None,
    OPTION_CREATED_FROM: None,
    OPTION_CREATED_TO: None,
    OPTION_LIMIT: LIMIT_DEFAULT,
    OPTION_QUERY_FILE: None,
    OPTION_PHRASE: None,
}

# Issue #187 (design D6): the contract reads `--query-file` through the injected `read_text`, then `searchable_query`.
# The files the reader `_search_parser` injects serves, by path: a searchable text in outer white space, and a text of
# one character, the snowman, in white space.
QUERY_FILE = "query.txt"
QUERY_FILE_TEXT = "  duplicate defect  "
QUERY_FILE_QUERY = "duplicate defect"
UNSEARCHABLE_FILE = "one-character.txt"
UNSEARCHABLE_FILE_TEXT = " \u2603 "
#: A path the injected reader serves no text for.
ABSENT_FILE = "absent.txt"
LISTED_FILES: Mapping[str, str] = {QUERY_FILE: QUERY_FILE_TEXT, UNSEARCHABLE_FILE: UNSEARCHABLE_FILE_TEXT}
#: Two phrases as given, and each as the search text quotes it.
PHRASE_TEXT = "forge intact"
OTHER_PHRASE_TEXT = "quote safe"
PHRASE_TERM = '"forge intact"'
OTHER_PHRASE_TERM = '"quote safe"'

# Instants as D3 reads them: UTC, fractions dropped; a date as its first second (start) or its last second (end).
UTC = timezone.utc
NO_OFFSET = timedelta(seconds=0)
INSTANT_AT = datetime(year=2026, month=12, day=19, hour=10, minute=20, second=30, tzinfo=UTC)
DAY_START = datetime(year=2026, month=12, day=19, tzinfo=UTC)
DAY_END = datetime(year=2026, month=12, day=19, hour=23, minute=59, second=59, tzinfo=UTC)

#: An ANSI control sequence, removed from argparse's text before it is searched (Python 3.14 may colour it).
ANSI_SEQUENCE = re.compile(pattern=r"\x1b\[[0-?]*[ -/]*[@-~]")

# A type function under test is the `type` of this option of a parser of this module's own; `--value=<text>` hands it
# any text, one starting with `-` or holding only white space included.
TYPE_PROG = "type-under-test"
TYPE_OPTION = "--value"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"the contract copy {path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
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
    return _load_by_path(path=contract_copy.path, name=contract_copy.module)


def _named(*, contract: ModuleType, name: str) -> Any:
    """The member ``name`` of ``contract``; one it does not define fails the calling test on this assertion."""
    where = Path(str(contract.__file__)).relative_to(PAYLOAD_DIR).as_posix()
    assert hasattr(contract, name), f"{where} defines no {name}"
    return getattr(contract, name)


def read_listed_file(text: str) -> str:
    """The reader ``_search_parser`` injects as ``read_text`` (issue #187 design D6, ``TextReader``): the text
    ``LISTED_FILES`` holds for the path ``text``; another path is refused as ``read_text_file`` refuses a path it
    cannot read. The contract calls it with ``text=``."""
    if text not in LISTED_FILES:
        raise argparse.ArgumentTypeError(f"{json.dumps(obj=text)} cannot be read as a file")
    return LISTED_FILES[text]


def _read_text_parameter(*, add_search_arguments: Any) -> inspect.Parameter:
    """``add_search_arguments``' keyword-only ``read_text`` (issue #187 design D6); a function without it fails the
    calling test on this assertion, never on the ``TypeError`` a call would raise."""
    parameter = inspect.signature(obj=add_search_arguments).parameters.get(READ_TEXT)
    assert parameter is not None and parameter.kind is inspect.Parameter.KEYWORD_ONLY, (
        f"{ADD_SEARCH_ARGUMENTS} takes no keyword-only {READ_TEXT}, the file reader each adapter injects (design D6)"
    )
    return parameter


def _search_parser(*, contract: ModuleType) -> argparse.ArgumentParser:
    """A fresh parser holding what ``add_search_arguments`` adds to it, ``read_listed_file`` injected as its
    ``read_text`` once ``_read_text_parameter`` has found the keyword."""
    add_search_arguments = _named(contract=contract, name=ADD_SEARCH_ARGUMENTS)
    _read_text_parameter(add_search_arguments=add_search_arguments)
    parser = argparse.ArgumentParser(prog="issue search")
    add_search_arguments(parser=parser, read_text=read_listed_file)
    return parser


def _arguments(*, parser: argparse.ArgumentParser) -> List[argparse.Action]:
    """The arguments of ``parser`` but argparse's own ``-h``/``--help``."""
    return [action for action in parser._actions if action.option_strings != HELP_OPTIONS]


def _argument_name(*, action: argparse.Action) -> str:
    """How D3 writes an argument: an option by its option strings, a positional by its metavar (its dest when it has
    none), as argparse's usage line names it."""
    if action.option_strings:
        return OPTION_JOINER.join(action.option_strings)
    return str(action.metavar if action.metavar is not None else action.dest)


def _parsed(*, parser: argparse.ArgumentParser, argv: Sequence[str]) -> Dict[str, Any]:
    """What parsing ``argv`` reads each argument of ``parser`` as, by the argument's name (``_argument_name``)."""
    try:
        namespace = parser.parse_args(args=list(argv))
    except SystemExit as exc:
        raise AssertionError(f"`{parser.prog} {' '.join(argv)}` is refused with exit {exc.code}") from exc
    return {_argument_name(action=action): getattr(namespace, action.dest) for action in _arguments(parser=parser)}


def _refusal_code(*, parser: argparse.ArgumentParser, argv: Sequence[str]) -> Optional[object]:
    """The code of the ``SystemExit`` parsing ``argv`` raises; ``None`` when ``argv`` parses."""
    try:
        parser.parse_args(args=list(argv))
    except SystemExit as exc:
        return exc.code
    return None


def _typed_parser(*, convert: Callable[[str], Any]) -> argparse.ArgumentParser:
    """A parser of this module's own whose one option ``--value`` has ``convert`` as its ``type``."""
    parser = argparse.ArgumentParser(prog=TYPE_PROG)
    parser.add_argument(TYPE_OPTION, type=convert)
    return parser


# --- the contract copies and the exit codes (D2; AC-2.1, AC-2.7) -----------------------------------------------------


def test_the_two_contract_copies_are_one_text() -> None:
    """AC-2.1's identity half (D2): both packages ship the contract, byte for byte the same file."""
    for contract_copy in CONTRACT_COPIES:
        assert contract_copy.path.is_file(), (
            f"the contract copy {contract_copy.path.relative_to(PAYLOAD_DIR).as_posix()} does not exist"
        )
    assert GITHUB_COPY.path.read_bytes() == GITLAB_COPY.path.read_bytes(), (
        f"{GITHUB_COPY.path.relative_to(PAYLOAD_DIR).as_posix()} and "
        f"{GITLAB_COPY.path.relative_to(PAYLOAD_DIR).as_posix()} differ; they are one text"
    )


@ON_EACH_COPY
def test_the_exit_codes_are_exactly_the_four_of_the_exit_table(contract_copy: ContractCopy) -> None:
    """AC-2.7 (D2): the contract's ``EXIT_*`` names are exactly ``EXIT_OK`` 0, ``EXIT_HOST_FAILURE`` 1, ``EXIT_USAGE``
    2 and ``EXIT_NO_HIT`` 10; no other name, so no exit-5 name, is defined."""
    contract = _contract(contract_copy=contract_copy)
    codes = {name: value for name, value in vars(contract).items() if name.startswith(EXIT_PREFIX)}
    assert codes == dict(EXIT_TABLE), (
        f"the contract's exit codes are {codes}, not the exit table's {dict(EXIT_TABLE)}; "
        f"beyond it: {sorted(set(codes) - set(EXIT_TABLE))}, missing: {sorted(set(EXIT_TABLE) - set(codes))}"
    )


# --- the parser add_search_arguments builds (D3; AC-2.1, AC-2.5) -----------------------------------------------------


@ON_EACH_COPY
def test_the_search_parser_holds_d3s_arguments_and_defaults(contract_copy: ContractCopy) -> None:
    """AC-2.1 (D3): a fresh parser holds the one positional ``QUERY`` and D3's six options with issue #187's
    ``--query-file`` and ``--phrase`` (design D6), and nothing else but ``-h``; each option not given reads as D3's
    default, none and 30 for ``--limit``."""
    parser = _search_parser(contract=_contract(contract_copy=contract_copy))
    positionals = [_argument_name(action=action) for action in _arguments(parser=parser) if not action.option_strings]
    options = [_argument_name(action=action) for action in _arguments(parser=parser) if action.option_strings]
    assert positionals == [POSITIONAL_QUERY], f"`issue search` takes the positionals {positionals}"
    assert sorted(options) == sorted(SEARCH_OPTIONS), (
        f"`issue search` offers {sorted(set(options) - set(SEARCH_OPTIONS))} beyond D3's options and misses "
        f"{sorted(set(SEARCH_OPTIONS) - set(options))}"
    )
    assert _parsed(parser=parser, argv=(QUERY_TEXT,)) == dict(DEFAULT_READING)


@ON_EACH_COPY
def test_kind_takes_exactly_issue_pr_and_commit(contract_copy: ContractCopy) -> None:
    """AC-2.1, AC-2.7 (D3): ``--kind`` takes exactly ``issue``, ``pr`` and ``commit``, in that order, as D3's usage
    line names them, so no kind is one only one forge expresses."""
    parser = _search_parser(contract=_contract(contract_copy=contract_copy))
    choices = {_argument_name(action=action): action.choices for action in _arguments(parser=parser)}
    offered = choices.get(OPTION_KIND)
    assert offered is not None, f"`issue search` {OPTION_KIND} takes any value, not D3's kinds"
    assert tuple(offered) == KIND_CHOICES, f"`issue search` {OPTION_KIND} offers {tuple(offered)}, not {KIND_CHOICES}"
    usage = ANSI_SEQUENCE.sub(repl="", string=parser.format_usage())
    assert KIND_USAGE in usage, f"the usage line does not name {KIND_USAGE}:\n{usage}"


@dataclass(frozen=True)
class Reading:
    """An argv of ``issue search`` that parses, and what it reads each argument as."""

    label: str
    argv: Tuple[str, ...]
    expected: Mapping[str, Any]


READINGS = (
    Reading(
        label="every-option",
        argv=(
            *("  duplicate defect  ", OPTION_KIND, KIND_PR, OPTION_LABEL, "in progress", OPTION_AUTHOR, "octocat"),
            *(OPTION_CREATED_FROM, "2026-12-19", OPTION_CREATED_TO, "2026-12-19", OPTION_LIMIT, "5"),
        ),
        expected={
            POSITIONAL_QUERY: "duplicate defect",
            OPTION_KIND: KIND_PR,
            OPTION_LABEL: "in progress",
            OPTION_AUTHOR: "octocat",
            OPTION_CREATED_FROM: DAY_START,
            OPTION_CREATED_TO: DAY_END,
            OPTION_LIMIT: 5,
            OPTION_QUERY_FILE: DEFAULT_READING[OPTION_QUERY_FILE],
            OPTION_PHRASE: DEFAULT_READING[OPTION_PHRASE],
        },
    ),
    # Issue #187 (design D6): `QUERY` is optional; a phrase is read stripped, every phrase in the order given; the
    # query file as `searchable_query` of the injected reader's text.
    Reading(
        label="nothing-given-parses",
        argv=(),
        expected={**DEFAULT_READING, POSITIONAL_QUERY: None},
    ),
    Reading(
        label="a-phrase-and-no-query",
        argv=(OPTION_PHRASE, f"  {PHRASE_TEXT}  "),
        expected={**DEFAULT_READING, POSITIONAL_QUERY: None, OPTION_PHRASE: [PHRASE_TEXT]},
    ),
    Reading(
        label="a-query-and-phrases-in-the-order-given",
        argv=(QUERY_TEXT, OPTION_PHRASE, OTHER_PHRASE_TEXT, OPTION_PHRASE, PHRASE_TEXT),
        expected={**DEFAULT_READING, OPTION_PHRASE: [OTHER_PHRASE_TEXT, PHRASE_TEXT]},
    ),
    Reading(
        label="a-query-file-read-by-the-injected-reader",
        argv=(OPTION_QUERY_FILE, QUERY_FILE),
        expected={**DEFAULT_READING, POSITIONAL_QUERY: None, OPTION_QUERY_FILE: QUERY_FILE_QUERY},
    ),
    Reading(
        label="created-ends-as-instants",
        argv=(QUERY_TEXT, OPTION_CREATED_FROM, "2026-12-19T12:20:30+02:00", OPTION_CREATED_TO, "2026-12-19T10:20:30Z"),
        expected={**DEFAULT_READING, OPTION_CREATED_FROM: INSTANT_AT, OPTION_CREATED_TO: INSTANT_AT},
    ),
    Reading(
        label="kind-issue",
        argv=(QUERY_TEXT, OPTION_KIND, KIND_ISSUE),
        expected={**DEFAULT_READING, OPTION_KIND: KIND_ISSUE},
    ),
    Reading(
        label="kind-commit",
        argv=(QUERY_TEXT, OPTION_KIND, KIND_COMMIT),
        expected={**DEFAULT_READING, OPTION_KIND: KIND_COMMIT},
    ),
    Reading(
        label="limit-one",
        argv=(QUERY_TEXT, OPTION_LIMIT, "1"),
        expected={**DEFAULT_READING, OPTION_LIMIT: 1},
    ),
)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="reading", argvalues=READINGS, ids=[reading.label for reading in READINGS])
def test_every_argument_is_read_as_given(contract_copy: ContractCopy, reading: Reading) -> None:
    """AC-2.1 (D3): every argument given is read as given: ``QUERY`` with its outer white space removed, the kind, the
    label and the author as written, ``--created-from`` by ``start_instant`` and ``--created-to`` by ``end_instant``,
    the limit as an integer. Issue #187 (design D6): ``QUERY`` is optional, every ``--phrase`` is read stripped in the
    order given, and ``--query-file`` as ``searchable_query`` of the injected reader's text."""
    parser = _search_parser(contract=_contract(contract_copy=contract_copy))
    assert _parsed(parser=parser, argv=reading.argv) == dict(reading.expected)


@dataclass(frozen=True)
class Refusal:
    """An argv of ``issue search`` that parsing refuses with exit 2, and the argument argparse's message names."""

    label: str
    argv: Tuple[str, ...]
    named: str


REFUSALS = (
    Refusal(label="unknown-option", argv=(QUERY_TEXT, "--state", "open"), named="--state"),
    Refusal(label="unknown-kind", argv=(QUERY_TEXT, OPTION_KIND, "mr"), named=OPTION_KIND),
    Refusal(label="empty-query", argv=("",), named=POSITIONAL_QUERY),
    Refusal(label="one-character-in-white-space", argv=(" a ",), named=POSITIONAL_QUERY),
    Refusal(
        label="created-from-no-date", argv=(QUERY_TEXT, OPTION_CREATED_FROM, "yesterday"), named=OPTION_CREATED_FROM
    ),
    Refusal(label="created-to-month-13", argv=(QUERY_TEXT, OPTION_CREATED_TO, "2026-13-01"), named=OPTION_CREATED_TO),
    Refusal(
        label="created-from-week-date", argv=(QUERY_TEXT, OPTION_CREATED_FROM, "2026-W51-6"), named=OPTION_CREATED_FROM
    ),
    Refusal(label="limit-zero", argv=(QUERY_TEXT, OPTION_LIMIT, "0"), named=OPTION_LIMIT),
    Refusal(label="limit-negative", argv=(QUERY_TEXT, OPTION_LIMIT, "-1"), named=OPTION_LIMIT),
    # Issue #187 AC-1.4 (design D6): a phrase holding `"` or not searchable; a query file whose text is not searchable
    # or that the injected reader cannot read.
    Refusal(label="phrase-holding-a-quote", argv=(OPTION_PHRASE, 'forge "intact"'), named=OPTION_PHRASE),
    Refusal(label="phrase-quoted-whole", argv=(QUERY_TEXT, OPTION_PHRASE, PHRASE_TERM), named=OPTION_PHRASE),
    Refusal(label="phrase-of-one-character", argv=(OPTION_PHRASE, " a "), named=OPTION_PHRASE),
    Refusal(label="query-file-not-searchable", argv=(OPTION_QUERY_FILE, UNSEARCHABLE_FILE), named=OPTION_QUERY_FILE),
    Refusal(label="query-file-unreadable", argv=(OPTION_QUERY_FILE, ABSENT_FILE), named=OPTION_QUERY_FILE),
)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="refusal", argvalues=REFUSALS, ids=[refusal.label for refusal in REFUSALS])
def test_a_malformed_argument_exits_2(
    contract_copy: ContractCopy, refusal: Refusal, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5 (D3): a malformed argument is refused while parsing, before any credential is read or request sent:
    exit 2, argparse's message naming the argument."""
    parser = _search_parser(contract=_contract(contract_copy=contract_copy))
    code = _refusal_code(parser=parser, argv=refusal.argv)
    stderr = ANSI_SEQUENCE.sub(repl="", string=capsys.readouterr().err)
    assert code == EXIT_USAGE, f"`issue search {' '.join(refusal.argv)}` exits {code}, not {EXIT_USAGE}"
    assert refusal.named in stderr, f"the refusal does not name {refusal.named}:\n{stderr}"


# --- D3's type functions, by examples and refusals (AC-2.5) ----------------------------------------------------------


@dataclass(frozen=True)
class TypedValue:
    """A text a D3 type function reads, and the value it reads it as."""

    label: str
    function: str
    text: str
    expected: Any


#: The date-time spellings D3 reads, each naming `INSTANT_AT` and read so by both `start_instant` and `end_instant`.
DATE_TIME_SPELLINGS: Tuple[Tuple[str, str], ...] = (
    ("no-offset-is-utc", "2026-12-19T10:20:30"),
    ("utc-offset", "2026-12-19T10:20:30+00:00"),
    ("positive-offset-converted", "2026-12-19T12:20:30+02:00"),
    ("negative-offset-converted", "2026-12-19T05:20:30-05:00"),
    ("offset-across-midnight-converted", "2026-12-20T00:20:30+14:00"),
    ("z-designator", "2026-12-19T10:20:30Z"),
    ("space-separator", "2026-12-19 10:20:30"),
    ("space-separator-and-z", "2026-12-19 10:20:30Z"),
    ("milliseconds-dropped", "2026-12-19T10:20:30.123"),
    ("microseconds-dropped-not-rounded", "2026-12-19T10:20:30.999999Z"),
    ("fraction-dropped-with-offset", "2026-12-19T12:20:30.500+02:00"),
)

TYPED_VALUES = (
    TypedValue(label="query-two-characters", function=SEARCHABLE_QUERY, text="ab", expected="ab"),
    TypedValue(label="query-outer-spaces-removed", function=SEARCHABLE_QUERY, text="  needle  ", expected="needle"),
    TypedValue(
        label="query-outer-white-space-removed-inner-kept",
        function=SEARCHABLE_QUERY,
        text="\tduplicate  defect\n",
        expected="duplicate  defect",
    ),
    TypedValue(label="query-two-characters-in-white-space", function=SEARCHABLE_QUERY, text=" ab ", expected="ab"),
    TypedValue(label="start-date-is-its-first-second", function=START_INSTANT, text="2026-12-19", expected=DAY_START),
    TypedValue(label="end-date-is-its-last-second", function=END_INSTANT, text="2026-12-19", expected=DAY_END),
    *(
        TypedValue(label=f"{prefix}-{label}", function=function, text=text, expected=INSTANT_AT)
        for prefix, function in (("start", START_INSTANT), ("end", END_INSTANT))
        for label, text in DATE_TIME_SPELLINGS
    ),
    TypedValue(label="count-one", function=POSITIVE_COUNT, text="1", expected=1),
    TypedValue(label="count-thirty", function=POSITIVE_COUNT, text="30", expected=30),
    # Issue #187 AC-1.4 (design D6): a phrase is read as `searchable_query` reads a query; `'` is no `"`.
    TypedValue(label="phrase-two-characters", function=SEARCHABLE_PHRASE, text="ab", expected="ab"),
    TypedValue(
        label="phrase-outer-white-space-removed-inner-kept",
        function=SEARCHABLE_PHRASE,
        text="\tforge  intact\n",
        expected="forge  intact",
    ),
    TypedValue(
        label="phrase-apostrophe-kept",
        function=SEARCHABLE_PHRASE,
        text="the operator's deferral",
        expected="the operator's deferral",
    ),
)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="typed", argvalues=TYPED_VALUES, ids=[typed.label for typed in TYPED_VALUES])
def test_a_type_function_reads_its_value(contract_copy: ContractCopy, typed: TypedValue) -> None:
    """AC-2.5 (D3): ``searchable_query`` gives the text with its outer white space removed; ``start_instant`` and
    ``end_instant`` give the instant in UTC with no fraction of a second, a date its first or its last second;
    ``positive_count`` gives the integer. Issue #187 AC-1.4 (design D6): ``searchable_phrase`` gives a phrase holding
    no ``"`` as ``searchable_query`` gives it."""
    convert = _named(contract=_contract(contract_copy=contract_copy), name=typed.function)
    value = _parsed(parser=_typed_parser(convert=convert), argv=(f"{TYPE_OPTION}={typed.text}",))[TYPE_OPTION]
    assert value == typed.expected, f"{typed.function} reads {typed.text!r} as {value!r}, not {typed.expected!r}"
    if isinstance(typed.expected, datetime):
        assert isinstance(value, datetime) and value.utcoffset() == NO_OFFSET, (
            f"{typed.function} reads {typed.text!r} as {value!r}, not as an instant in UTC"
        )


@dataclass(frozen=True)
class TypedRefusal:
    """A text a D3 type function refuses, so a parser using it exits 2."""

    label: str
    function: str
    text: str


#: The texts outside D3's created-end grammar, refused by both `start_instant` and `end_instant` on every supported
#: Python; Python 3.11 and later's `fromisoformat` reads the week date.
OUTSIDE_THE_GRAMMAR: Tuple[Tuple[str, str], ...] = (
    ("no-date", "yesterday"),
    ("month-13", "2026-13-01"),
    ("week-date", "2026-W51-6"),
)

TYPED_REFUSALS = (
    TypedRefusal(label="query-empty", function=SEARCHABLE_QUERY, text=""),
    TypedRefusal(label="query-one-character", function=SEARCHABLE_QUERY, text="a"),
    TypedRefusal(label="query-one-character-in-white-space", function=SEARCHABLE_QUERY, text=" a "),
    TypedRefusal(label="query-white-space-only", function=SEARCHABLE_QUERY, text=" \t "),
    *(
        TypedRefusal(label=f"{prefix}-{label}", function=function, text=text)
        for prefix, function in (("start", START_INSTANT), ("end", END_INSTANT))
        for label, text in OUTSIDE_THE_GRAMMAR
    ),
    TypedRefusal(label="count-zero", function=POSITIVE_COUNT, text="0"),
    TypedRefusal(label="count-negative", function=POSITIVE_COUNT, text="-1"),
    # Issue #187 AC-1.4 (design D6): a phrase holding `"` anywhere, or not searchable.
    TypedRefusal(label="phrase-holding-a-quote", function=SEARCHABLE_PHRASE, text='forge "intact"'),
    TypedRefusal(label="phrase-quoted-whole", function=SEARCHABLE_PHRASE, text=PHRASE_TERM),
    TypedRefusal(label="phrase-ending-in-a-quote", function=SEARCHABLE_PHRASE, text='forge intact"'),
    TypedRefusal(label="phrase-one-character", function=SEARCHABLE_PHRASE, text="a"),
    TypedRefusal(label="phrase-white-space-only", function=SEARCHABLE_PHRASE, text=" \t "),
)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="typed", argvalues=TYPED_REFUSALS, ids=[typed.label for typed in TYPED_REFUSALS])
def test_a_type_function_refuses_a_malformed_value(
    contract_copy: ContractCopy, typed: TypedRefusal, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5 (D3): a query shorter than two characters once stripped, a created end outside D3's grammar and a count
    of 0 or below are usage errors: the parser using the function exits 2. Issue #187 AC-1.4 (design D6): so is a
    phrase holding ``"`` or not searchable."""
    convert = _named(contract=_contract(contract_copy=contract_copy), name=typed.function)
    code = _refusal_code(parser=_typed_parser(convert=convert), argv=(f"{TYPE_OPTION}={typed.text}",))
    capsys.readouterr()
    assert code == EXIT_USAGE, f"a parser with {typed.function} reads {typed.text!r} (exit {code}), not exit 2"


# --- issue #187: the injected reader, the search text and the request's sources (design D6) --------------------------


@ON_EACH_COPY
def test_the_reader_is_injected_as_a_text_reader(contract_copy: ContractCopy) -> None:
    """Issue #187 (design D6): ``add_search_arguments`` takes the keyword-only ``read_text``, annotated with the
    contract's ``TextReader``, a ``typing.Protocol`` declaring ``__call__``, so each adapter injects its package's
    reader and the contract imports neither package."""
    contract = _contract(contract_copy=contract_copy)
    text_reader = _named(contract=contract, name=TEXT_READER)
    assert typing.Protocol in getattr(text_reader, "__mro__", ()), (
        f"{TEXT_READER} is no typing.Protocol: {text_reader!r}"
    )
    assert "__call__" in text_reader.__dict__, f"{TEXT_READER} declares no __call__"
    add_search_arguments = _named(contract=contract, name=ADD_SEARCH_ARGUMENTS)
    _read_text_parameter(add_search_arguments=add_search_arguments)
    annotation = typing.get_type_hints(obj=add_search_arguments).get(READ_TEXT)
    assert annotation is text_reader, (
        f"{ADD_SEARCH_ARGUMENTS}'s {READ_TEXT} is annotated {annotation!r}, not {TEXT_READER}"
    )


@dataclass(frozen=True)
class Composed:
    """A free query (``None`` for none) and phrases, and the search text ``search_text`` composes of them."""

    label: str
    free: Optional[str]
    phrases: Tuple[str, ...]
    expected: str


COMPOSED = (
    Composed(label="free-query-only", free=QUERY_TEXT, phrases=(), expected=QUERY_TEXT),
    Composed(label="one-phrase-only", free=None, phrases=(PHRASE_TEXT,), expected=PHRASE_TERM),
    Composed(
        label="phrases-only-in-the-order-given",
        free=None,
        phrases=(OTHER_PHRASE_TEXT, PHRASE_TEXT),
        expected='"quote safe" "forge intact"',
    ),
    Composed(
        label="free-query-then-phrases-in-the-order-given",
        free=QUERY_TEXT,
        phrases=(PHRASE_TEXT, OTHER_PHRASE_TEXT),
        expected='needle "forge intact" "quote safe"',
    ),
)


@ON_EACH_COPY
@pytest.mark.parametrize(argnames="composed", argvalues=COMPOSED, ids=[composed.label for composed in COMPOSED])
def test_search_text_is_the_free_query_then_each_phrase_in_quotes(
    contract_copy: ContractCopy, composed: Composed
) -> None:
    """Issue #187 AC-1.2, AC-1.3 (design D6): ``search_text`` gives the free query when given, then each phrase
    enclosed in ``"``, in the order given, joined by one space: phrases alone, or a free query followed by them."""
    search_text = _named(contract=_contract(contract_copy=contract_copy), name=SEARCH_TEXT)
    text = search_text(free=composed.free, phrases=composed.phrases)
    assert text == composed.expected, (
        f"search_text(free={composed.free!r}, phrases={composed.phrases!r}) is {text!r}, not {composed.expected!r}"
    )


def _namespace(*, parser: argparse.ArgumentParser, argv: Sequence[str]) -> argparse.Namespace:
    """What parsing ``argv`` stores; a refusal fails the calling test here, so a request is judged on a parse."""
    try:
        return parser.parse_args(args=list(argv))
    except SystemExit as exc:
        raise AssertionError(f"`{parser.prog} {' '.join(argv)}` is refused with exit {exc.code}") from exc


@dataclass(frozen=True)
class SearchTextReading:
    """An argv of ``issue search`` that parses, and the ``query`` its ``SearchRequest`` holds: the search text."""

    label: str
    argv: Tuple[str, ...]
    query: str


SEARCH_TEXT_READINGS = (
    SearchTextReading(label="query-alone-as-today", argv=(QUERY_TEXT,), query=QUERY_TEXT),
    SearchTextReading(label="a-phrase-alone", argv=(OPTION_PHRASE, f"  {PHRASE_TEXT}  "), query=PHRASE_TERM),
    SearchTextReading(
        label="a-query-then-phrases-in-the-order-given",
        argv=(QUERY_TEXT, OPTION_PHRASE, PHRASE_TEXT, OPTION_PHRASE, OTHER_PHRASE_TEXT),
        query='needle "forge intact" "quote safe"',
    ),
    SearchTextReading(
        label="a-query-file-then-a-phrase",
        argv=(OPTION_QUERY_FILE, QUERY_FILE, OPTION_PHRASE, PHRASE_TEXT),
        query='duplicate defect "forge intact"',
    ),
)


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames="reading", argvalues=SEARCH_TEXT_READINGS, ids=[reading.label for reading in SEARCH_TEXT_READINGS]
)
def test_the_request_holds_the_search_text_as_its_query(
    contract_copy: ContractCopy, reading: SearchTextReading
) -> None:
    """Issue #187 AC-1.3, UB-3 (design D6): ``SearchRequest.from_args`` takes the free query from ``QUERY`` or
    ``--query-file`` and holds the search text as ``query``: ``QUERY`` alone as today, phrases alone, or the free
    query followed by the phrases in the order given."""
    contract = _contract(contract_copy=contract_copy)
    namespace = _namespace(parser=_search_parser(contract=contract), argv=reading.argv)
    request = _named(contract=contract, name=SEARCH_REQUEST).from_args(args=namespace)
    assert request.query == reading.query, (
        f"`issue search {' '.join(reading.argv)}` requests the query {request.query!r}, not {reading.query!r}"
    )


#: How every refusal of the handler's checks ends, as ``refuse_usage``'s does.
NOTHING_SENT = "nothing was sent"


@dataclass(frozen=True)
class SourceRefusal:
    """An argv of ``issue search`` that parses but whose free query and phrases ``from_args`` refuses, and what the
    ``ValueError``'s message names."""

    label: str
    argv: Tuple[str, ...]
    named: Tuple[str, ...]


EVERY_SOURCE = (POSITIONAL_QUERY, OPTION_QUERY_FILE, OPTION_PHRASE)
BOTH_FREE_SOURCES = (POSITIONAL_QUERY, OPTION_QUERY_FILE)
SOURCE_REFUSALS = (
    SourceRefusal(label="no-source", argv=(), named=EVERY_SOURCE),
    SourceRefusal(
        label="filters-and-no-source", argv=(OPTION_KIND, KIND_ISSUE, OPTION_LABEL, "bug"), named=EVERY_SOURCE
    ),
    SourceRefusal(
        label="query-and-query-file", argv=(QUERY_TEXT, OPTION_QUERY_FILE, QUERY_FILE), named=BOTH_FREE_SOURCES
    ),
    SourceRefusal(
        label="query-and-query-file-with-a-phrase",
        argv=(QUERY_TEXT, OPTION_QUERY_FILE, QUERY_FILE, OPTION_PHRASE, PHRASE_TEXT),
        named=BOTH_FREE_SOURCES,
    ),
)


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames="refusal", argvalues=SOURCE_REFUSALS, ids=[refusal.label for refusal in SOURCE_REFUSALS]
)
def test_the_request_refuses_no_source_and_both_free_sources(
    contract_copy: ContractCopy, refusal: SourceRefusal
) -> None:
    """Issue #187 AC-2.4, AC-2.5 (design D6): ``SearchRequest.from_args`` raises ``ValueError`` when none of ``QUERY``,
    ``--query-file`` and ``--phrase`` is given, and when ``QUERY`` and ``--query-file`` are both given, its message
    naming them and ending, as ``refuse_usage``'s does, ``nothing was sent``."""
    contract = _contract(contract_copy=contract_copy)
    namespace = _namespace(parser=_search_parser(contract=contract), argv=refusal.argv)
    with pytest.raises(expected_exception=ValueError) as raised:
        _named(contract=contract, name=SEARCH_REQUEST).from_args(args=namespace)
    message = str(raised.value)
    unnamed = [name for name in refusal.named if name not in message]
    assert not unnamed, f"from_args' refusal does not name {unnamed}: {message!r}"
    assert message.endswith(NOTHING_SENT), f"from_args' refusal does not end {NOTHING_SENT!r}: {message!r}"


# --- refuse_usage: no filter with the commit kind (D3; AC-2.5) -------------------------------------------------------

#: The value each filter is given in the requests below.
FILTER_VALUES: Mapping[str, Any] = {
    OPTION_LABEL: "bug",
    OPTION_AUTHOR: "octocat",
    OPTION_CREATED_FROM: DAY_START,
    OPTION_CREATED_TO: DAY_END,
}
#: The field of D2's `Filters` each filter fills: the option's dest.
FILTER_FIELDS: Mapping[str, str] = {
    OPTION_LABEL: "label",
    OPTION_AUTHOR: "author",
    OPTION_CREATED_FROM: "created_from",
    OPTION_CREATED_TO: "created_to",
}


def _request(*, contract: ModuleType, kind: Optional[str], given: Sequence[str]) -> Any:
    """D2's ``SearchRequest`` of ``QUERY_TEXT`` with D3's default limit, of ``kind`` (a ``Kind`` member looked up by
    its value; ``None`` when no ``--kind`` is given), with the filters ``given`` set to ``FILTER_VALUES`` and the
    others ``None``."""
    filters = _named(contract=contract, name=FILTERS)(
        **{FILTER_FIELDS[option]: FILTER_VALUES[option] if option in given else None for option in FILTER_OPTIONS}
    )
    member = None if kind is None else _named(contract=contract, name=KIND)(value=kind)
    return _named(contract=contract, name=SEARCH_REQUEST)(
        query=QUERY_TEXT, kind=member, filters=filters, limit=LIMIT_DEFAULT
    )


#: The filters given together with the commit kind, by label: each alone, then all four.
COMMIT_FILTER_SETS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("label", (OPTION_LABEL,)),
    ("author", (OPTION_AUTHOR,)),
    ("created-from", (OPTION_CREATED_FROM,)),
    ("created-to", (OPTION_CREATED_TO,)),
    ("every-filter", FILTER_OPTIONS),
)


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames="given",
    argvalues=[given for _, given in COMMIT_FILTER_SETS],
    ids=[label for label, _ in COMMIT_FILTER_SETS],
)
def test_a_filter_with_the_commit_kind_is_refused(contract_copy: ContractCopy, given: Tuple[str, ...]) -> None:
    """AC-2.5 (D3): ``refuse_usage`` raises ``ValueError`` for a commit search given a filter, its message naming each
    filter given by its option string."""
    contract = _contract(contract_copy=contract_copy)
    refuse = _named(contract=contract, name=REFUSE_USAGE)
    request = _request(contract=contract, kind=KIND_COMMIT, given=given)
    with pytest.raises(ValueError) as raised:
        refuse(request=request)
    message = str(raised.value)
    unnamed = [option for option in given if option not in message]
    assert not unnamed, f"refuse_usage's message does not name {unnamed}: {message!r}"


#: The requests `refuse_usage` lets through: a commit search with no filter, and every other kind with all four.
ADMITTED_REQUESTS: Tuple[Tuple[str, Optional[str], Tuple[str, ...]], ...] = (
    ("commit-no-filter", KIND_COMMIT, ()),
    ("no-kind-every-filter", None, FILTER_OPTIONS),
    ("issue-every-filter", KIND_ISSUE, FILTER_OPTIONS),
    ("pr-every-filter", KIND_PR, FILTER_OPTIONS),
)


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames=("kind", "given"),
    argvalues=[(kind, given) for _, kind, given in ADMITTED_REQUESTS],
    ids=[label for label, _, _ in ADMITTED_REQUESTS],
)
def test_refuse_usage_admits_every_other_request(
    contract_copy: ContractCopy, kind: Optional[str], given: Tuple[str, ...]
) -> None:
    """AC-2.5 (D3): ``refuse_usage`` refuses only a filter given with the commit kind: a commit search with no filter,
    and an issue, PR/MR or unkinded search with every filter, pass it."""
    contract = _contract(contract_copy=contract_copy)
    refuse = _named(contract=contract, name=REFUSE_USAGE)
    request = _request(contract=contract, kind=kind, given=given)
    try:
        refuse(request=request)
    except ValueError as exc:
        raise AssertionError(f"refuse_usage refuses the kind {kind!r} with the filters {list(given)}: {exc}") from exc


# --- the verb through both entry scripts (D1, D3 to D8; AC-2.1, AC-2.2, AC-2.7, AC-5.2) ------------------------------

TEST_DIR = PAYLOAD_DIR / "test"
#: The fake hosts' modules, loaded by path under the names their own suites register them under.
GITHUB_FIXTURES_PATH = TEST_DIR / "github_wrapper_fixtures.py"
GITHUB_FIXTURES_MODULE = "github_wrapper_fixtures"
GITLAB_FIXTURES_PATH = TEST_DIR / "gitlab_wrapper_fixtures.py"
GITLAB_FIXTURES_MODULE = "gitlab_wrapper_fixtures"
#: The entry scripts: GitHub's loaded by its fixtures' ``load_script``, GitLab's by its fixtures' ``load_wrapper``.
GITHUB_ENTRY_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
GITHUB_ENTRY = "github_wrapper.py"
GITLAB_ENTRY = "gitlab_wrapper.py"
GITHUB_ENTRY_MODULE = "github_wrapper_search_contract"
GITLAB_ENTRY_MODULE = "gitlab_wrapper_search_contract"
#: How each entry script builds its parser, and its entry point ``main(argv=...)``.
GITHUB_BUILD_PARSER = "_build_parser"
GITLAB_BUILD_PARSER = "build_parser"
ENTRY_MAIN = "main"
#: The verb's words (D1): the existing ``issue`` group of both wrappers, then ``search``.
ISSUE_GROUP = "issue"
SEARCH_VERB = "search"
SEARCH_WORDS = (ISSUE_GROUP, SEARCH_VERB)
#: The exit table's 0: at least one hit printed (AC-2.3).
EXIT_OK = 0
METHOD_GET = "GET"


def _github_fixtures() -> ModuleType:
    """``github_wrapper_fixtures.py`` (``FakeGitHub``, ``enter_project``, ``load_script``), loaded by path."""
    return _load_by_path(path=GITHUB_FIXTURES_PATH, name=GITHUB_FIXTURES_MODULE)


def _gitlab_fixtures() -> ModuleType:
    """``gitlab_wrapper_fixtures.py`` (``FakeGitLab``, ``write_config``, ``load_wrapper``, ``run_main``), by path."""
    return _load_by_path(path=GITLAB_FIXTURES_PATH, name=GITLAB_FIXTURES_MODULE)


def _entry_parser(*, wrapper: ModuleType, entry: str, builder: str) -> argparse.ArgumentParser:
    """The whole parser the entry script ``wrapper`` builds with its function ``builder``."""
    build = getattr(wrapper, builder, None)
    assert callable(build), f"{entry} defines no {builder}"
    parser = build()
    assert isinstance(parser, argparse.ArgumentParser), f"{entry} {builder}() built {parser!r}, not a parser"
    return parser


def _subparser(*, parser: argparse.ArgumentParser, name: str) -> Optional[argparse.ArgumentParser]:
    """The parser of the subcommand ``name`` of ``parser``'s subcommands action; ``None`` when it has none."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices.get(name)
    return None


def _search_verb(*, parser: argparse.ArgumentParser, entry: str) -> argparse.ArgumentParser:
    """The parser of ``issue search`` in the entry script's ``parser``; a parser without the verb fails here (D1)."""
    group = _subparser(parser=parser, name=ISSUE_GROUP)
    assert group is not None, f"{entry}'s parser has no `{ISSUE_GROUP}` group"
    verb = _subparser(parser=group, name=SEARCH_VERB)
    assert verb is not None, f"{entry}'s `{ISSUE_GROUP}` group holds no `{SEARCH_VERB}` verb (D1)"
    return verb


@dataclass(frozen=True)
class ArgumentShape:
    """What AC-2.1 compares of one argument of the verb: its name as the usage line writes it, its option strings, its
    dest, its default, its ``nargs``, its choices and whether it is required."""

    name: str
    option_strings: Tuple[str, ...]
    dest: str
    default: Any
    nargs: Any
    choices: Optional[Tuple[Any, ...]]
    required: bool


def _shapes(*, parser: argparse.ArgumentParser) -> List[ArgumentShape]:
    """The shape of every argument of ``parser`` but ``-h``/``--help``, in the parser's order."""
    return [
        ArgumentShape(
            name=_argument_name(action=action),
            option_strings=tuple(action.option_strings),
            dest=action.dest,
            default=action.default,
            nargs=action.nargs,
            choices=None if action.choices is None else tuple(action.choices),
            required=action.required,
        )
        for action in _arguments(parser=parser)
    ]


def test_both_entry_scripts_build_one_issue_search_parser(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.1, AC-2.7, AC-5.2 (D1, D3): the parser each entry script builds holds ``issue search``; its arguments are
    D3's positional ``QUERY`` and six options with issue #187's ``--query-file`` and ``--phrase`` (design D6), and
    every argument's option strings, name, dest, default, ``nargs``, choices and required flag are the same on both
    wrappers, so both offer the same kinds, filters and sources."""
    github_wrapper = _github_fixtures().load_script(
        path=GITHUB_ENTRY_SCRIPT, name=GITHUB_ENTRY_MODULE, monkeypatch=monkeypatch
    )
    gitlab_wrapper = _gitlab_fixtures().load_wrapper(module_name=GITLAB_ENTRY_MODULE)
    github_verb = _search_verb(
        parser=_entry_parser(wrapper=github_wrapper, entry=GITHUB_ENTRY, builder=GITHUB_BUILD_PARSER),
        entry=GITHUB_ENTRY,
    )
    gitlab_verb = _search_verb(
        parser=_entry_parser(wrapper=gitlab_wrapper, entry=GITLAB_ENTRY, builder=GITLAB_BUILD_PARSER),
        entry=GITLAB_ENTRY,
    )
    github_shapes = _shapes(parser=github_verb)
    gitlab_shapes = _shapes(parser=gitlab_verb)
    named = sorted(shape.name for shape in github_shapes)
    expected = sorted((POSITIONAL_QUERY, *SEARCH_OPTIONS))
    assert named == expected, f"{GITHUB_ENTRY} `issue search` takes {named}, not D3's {expected}"
    differing = [
        (github_shape, gitlab_shape)
        for github_shape, gitlab_shape in zip_longest(github_shapes, gitlab_shapes)
        if github_shape != gitlab_shape
    ]
    assert not differing, "`issue search` differs between the wrappers, as (GitHub, GitLab): " + "; ".join(
        f"({github_shape}, {gitlab_shape})" for github_shape, gitlab_shape in differing
    )


# The equivalent backlog both fakes hold (design § Correctness Properties AC-5.2), each role one value on both forges:
# an open issue whose title holds the query, a closed issue only a comment of which holds it, an open PR/MR whose title
# holds it, and one commit whose message holds it.
OPEN_ISSUE = 7
OPEN_ISSUE_TITLE = "A needle in the parser"
CLOSED_ISSUE = 8
CLOSED_ISSUE_TITLE = "Sort the haystack"
COMMENT_ID = 901
COMMENT_BODY = "Found the needle under the sofa."
PULL = 9
PULL_TITLE = "Thread the needle"
COMMIT_SHA = "4e1f0c2b9a8d7e6f5a4b3c2d1e0f9a8b7c6d5e4f"  # pragma: allowlist secret
COMMIT_SUBJECT = "Pass the needle through the wrapper"
COMMIT_MESSAGE = f"{COMMIT_SUBJECT}\n\nThe body says nothing more."
AUTHOR_LOGIN = "octocat"

# D8's document keys this module reads, and the vocabulary values each hit is expected to carry (D7, D8); issue #187's
# `query`, the search text (design D6).
KEY_QUERY = "query"
KEY_HITS = "hits"
KEY_KIND = "kind"
KEY_STATE = "state"
KEY_MATCHED = "matched"
VOCABULARY_KEYS = (KEY_KIND, KEY_STATE, KEY_MATCHED)
STATE_OPEN = "open"
STATE_CLOSED = "closed"
MATCHED_TITLE_OR_BODY = "title_or_body"
MATCHED_COMMENT = "comment"
MATCHED_MESSAGE = "message"

# The forges' JSON fields the fakes answer with (D4, D5).
FIELD_ID = "id"
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_CREATED_AT = "created_at"
FIELD_HTML_URL = "html_url"
FIELD_URL = "url"
FIELD_USER = "user"
FIELD_LOGIN = "login"
FIELD_PULL_REQUEST = "pull_request"
FIELD_MERGED_AT = "merged_at"
FIELD_TEXT_MATCHES = "text_matches"
FIELD_OBJECT_URL = "object_url"
FIELD_OBJECT_TYPE = "object_type"
FIELD_PROPERTY = "property"
FIELD_FRAGMENT = "fragment"
FIELD_MATCHES = "matches"
FIELD_TEXT = "text"
FIELD_INDICES = "indices"
FIELD_TOTAL_COUNT = "total_count"
FIELD_INCOMPLETE_RESULTS = "incomplete_results"
FIELD_ITEMS = "items"
FIELD_SHA = "sha"
FIELD_COMMIT = "commit"
FIELD_MESSAGE = "message"
FIELD_IID = "iid"
FIELD_PROJECT_ID = "project_id"
FIELD_DESCRIPTION = "description"
FIELD_AUTHOR = "author"
FIELD_USERNAME = "username"
FIELD_WEB_URL = "web_url"
FIELD_SYSTEM = "system"
FIELD_NOTEABLE_ID = "noteable_id"
FIELD_NOTEABLE_TYPE = "noteable_type"
FIELD_NOTEABLE_IID = "noteable_iid"
FIELD_SHORT_ID = "short_id"

# GitHub (D4): the project's origin, the searches' records and query, and what a text match names.
GITHUB_ORIGIN = "https://github.com/o/r.git"
GITHUB_REPOSITORY = "o/r"
GITHUB_WEB = f"https://github.com/{GITHUB_REPOSITORY}"
#: The form a text match's ``object_url`` takes: the repository by its id (docs.github.com "Text match metadata").
GITHUB_API_REPOSITORY = "https://api.github.com/repositories/1"
GITHUB_SEARCH_ISSUES = "/search/issues"
GITHUB_SEARCH_COMMITS = "/search/commits"
GITHUB_COMMENT_PATH = f"/repos/{GITHUB_REPOSITORY}/issues/comments/{COMMENT_ID}"
#: The page size every GitHub search asks for, the largest (conventions.md "Pagination"; D4).
GITHUB_PER_PAGE = 100
QUERY_Q = "q"
QUERY_PER_PAGE = "per_page"
GITHUB_CREATED_AT = "2026-12-01T10:00:00Z"
OBJECT_ISSUE = "Issue"
OBJECT_ISSUE_COMMENT = "IssueComment"
PROPERTY_TITLE = "title"
PROPERTY_BODY = "body"


def _github_query(*, qualifiers: str) -> Dict[str, Any]:
    """A GitHub search's query (D4): ``q`` the query text, ``repo:o/r`` and ``qualifiers``, and the largest page."""
    words = " ".join(word for word in (QUERY_TEXT, f"repo:{GITHUB_REPOSITORY}", qualifiers) if word)
    return {QUERY_Q: words, QUERY_PER_PAGE: GITHUB_PER_PAGE}


def _github_text_match(*, object_type: str, object_url: str, prop: str, fragment: str) -> Dict[str, Any]:
    """One text match, as the text-match media type adds it to a search item: the matched object and the query text's
    place in the fragment."""
    start = fragment.lower().index(QUERY_TEXT)
    return {
        FIELD_OBJECT_URL: object_url,
        FIELD_OBJECT_TYPE: object_type,
        FIELD_PROPERTY: prop,
        FIELD_FRAGMENT: fragment,
        FIELD_MATCHES: [{FIELD_TEXT: QUERY_TEXT, FIELD_INDICES: [start, start + len(QUERY_TEXT)]}],
    }


def _github_item(
    *, number: int, title: str, state: str, web_path: str, match: Dict[str, Any], pull: bool = False
) -> Dict[str, Any]:
    """An item of ``search/issues-and-pull-requests`` with its one text match; with ``pull``, an open pull request that
    is not merged."""
    item: Dict[str, Any] = {
        FIELD_NUMBER: number,
        FIELD_TITLE: title,
        FIELD_STATE: state,
        FIELD_HTML_URL: f"{GITHUB_WEB}/{web_path}/{number}",
        FIELD_LABELS: [],
        FIELD_USER: {FIELD_LOGIN: AUTHOR_LOGIN},
        FIELD_CREATED_AT: GITHUB_CREATED_AT,
        FIELD_TEXT_MATCHES: [match],
    }
    if pull:
        item[FIELD_PULL_REQUEST] = {
            FIELD_URL: f"https://api.github.com/repos/{GITHUB_REPOSITORY}/pulls/{number}",
            FIELD_HTML_URL: f"{GITHUB_WEB}/pull/{number}",
            FIELD_MERGED_AT: None,
        }
    return item


def _github_page(*, items: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """A whole GitHub search answer on one page: every item, a ``total_count`` naming exactly those, complete."""
    return {FIELD_TOTAL_COUNT: len(items), FIELD_INCOMPLETE_RESULTS: False, FIELD_ITEMS: list(items)}


GITHUB_OPEN_ISSUE = _github_item(
    number=OPEN_ISSUE,
    title=OPEN_ISSUE_TITLE,
    state=STATE_OPEN,
    web_path="issues",
    match=_github_text_match(
        object_type=OBJECT_ISSUE,
        object_url=f"{GITHUB_API_REPOSITORY}/issues/{OPEN_ISSUE}",
        prop=PROPERTY_TITLE,
        fragment=OPEN_ISSUE_TITLE,
    ),
)
GITHUB_CLOSED_ISSUE = _github_item(
    number=CLOSED_ISSUE,
    title=CLOSED_ISSUE_TITLE,
    state=STATE_CLOSED,
    web_path="issues",
    match=_github_text_match(
        object_type=OBJECT_ISSUE_COMMENT,
        object_url=f"{GITHUB_API_REPOSITORY}/issues/comments/{COMMENT_ID}",
        prop=PROPERTY_BODY,
        fragment=COMMENT_BODY,
    ),
)
GITHUB_PULL = _github_item(
    number=PULL,
    title=PULL_TITLE,
    state=STATE_OPEN,
    web_path="pull",
    match=_github_text_match(
        object_type=OBJECT_ISSUE,
        object_url=f"{GITHUB_API_REPOSITORY}/issues/{PULL}",
        prop=PROPERTY_TITLE,
        fragment=PULL_TITLE,
    ),
    pull=True,
)
#: ``issues/get-comment``'s answer for the comment hit, read by ``complete`` (D4).
GITHUB_COMMENT = {
    FIELD_ID: COMMENT_ID,
    FIELD_BODY: COMMENT_BODY,
    FIELD_USER: {FIELD_LOGIN: AUTHOR_LOGIN},
    FIELD_HTML_URL: f"{GITHUB_WEB}/issues/{CLOSED_ISSUE}#issuecomment-{COMMENT_ID}",
}
GITHUB_COMMIT = {
    FIELD_SHA: COMMIT_SHA,
    FIELD_HTML_URL: f"{GITHUB_WEB}/commit/{COMMIT_SHA}",
    FIELD_COMMIT: {FIELD_MESSAGE: COMMIT_MESSAGE},
}

# GitLab (D5): the configured project, the searches' URLs as the transport writes them, the parent list and the
# commit read.
GITLAB_HOST = "gitlab.example.com"
GITLAB_PROJECT_ID = 4242
GITLAB_TOKEN = "glpat-search-contract-fixture"  # pragma: allowlist secret
CONFIG_HOSTNAME = "hostname"
CONFIG_PROJECT_ID = "project_id"
CONFIG_TOKEN = "token"  # a config key name, not a secret
GITLAB_CONFIG: Mapping[str, Any] = {
    CONFIG_HOSTNAME: GITLAB_HOST,
    CONFIG_PROJECT_ID: GITLAB_PROJECT_ID,
    CONFIG_TOKEN: GITLAB_TOKEN,
}
GITLAB_PROJECT_API = f"https://{GITLAB_HOST}/api/v4/projects/{GITLAB_PROJECT_ID}"
GITLAB_WEB = f"https://{GITLAB_HOST}/group/project"
#: The page size ``Transport.pages`` adds to an offset-paged list, the largest (D5).
GITLAB_PER_PAGE = 100
GITLAB_SEARCH_TYPE = "basic"
SCOPE_ISSUES = "issues"
SCOPE_MERGE_REQUESTS = "merge_requests"
SCOPE_NOTES = "notes"
SCOPE_COMMITS = "commits"
GITLAB_STATE_OPENED = "opened"
GITLAB_STATE_CLOSED = "closed"
NOTEABLE_ISSUE = "Issue"
GITLAB_CREATED_AT = "2026-12-01T10:00:00.000Z"
#: How far a GitLab item's global ``id`` lies from its ``iid`` here, so the two never coincide.
GITLAB_ID_OFFSET = 1000
GITLAB_PARENT_ISSUES_URL = f"{GITLAB_PROJECT_API}/issues?iids[]={CLOSED_ISSUE}&per_page={GITLAB_PER_PAGE}"
GITLAB_COMMIT_URL = f"{GITLAB_PROJECT_API}/repository/commits/{COMMIT_SHA}"


def _gitlab_search_url(*, scope: str) -> str:
    """The URL of one search of ``analytics#search-a-project`` (D5): ``scope``, ``search`` the query text and
    ``search_type`` ``basic``, then the ``per_page`` ``Transport.pages`` adds."""
    return (
        f"{GITLAB_PROJECT_API}/search?scope={scope}&search={QUERY_TEXT}&search_type={GITLAB_SEARCH_TYPE}"
        f"&per_page={GITLAB_PER_PAGE}"
    )


def _gitlab_item(*, iid: int, title: str, state: str, web_path: str) -> Dict[str, Any]:
    """An issue or a merge request as the item scopes and the parent lists answer it."""
    return {
        FIELD_ID: GITLAB_ID_OFFSET + iid,
        FIELD_IID: iid,
        FIELD_PROJECT_ID: GITLAB_PROJECT_ID,
        FIELD_TITLE: title,
        FIELD_DESCRIPTION: "",
        FIELD_STATE: state,
        FIELD_LABELS: [],
        FIELD_AUTHOR: {FIELD_USERNAME: AUTHOR_LOGIN},
        FIELD_CREATED_AT: GITLAB_CREATED_AT,
        FIELD_WEB_URL: f"{GITLAB_WEB}/-/{web_path}/{iid}",
    }


GITLAB_OPEN_ISSUE = _gitlab_item(iid=OPEN_ISSUE, title=OPEN_ISSUE_TITLE, state=GITLAB_STATE_OPENED, web_path="issues")
GITLAB_CLOSED_ISSUE = _gitlab_item(
    iid=CLOSED_ISSUE, title=CLOSED_ISSUE_TITLE, state=GITLAB_STATE_CLOSED, web_path="issues"
)
GITLAB_MERGE_REQUEST = _gitlab_item(iid=PULL, title=PULL_TITLE, state=GITLAB_STATE_OPENED, web_path="merge_requests")
#: The comment on the closed issue, as the notes scope answers it: not a system note (D5).
GITLAB_NOTE = {
    FIELD_ID: COMMENT_ID,
    FIELD_BODY: COMMENT_BODY,
    FIELD_AUTHOR: {FIELD_USERNAME: AUTHOR_LOGIN},
    FIELD_CREATED_AT: GITLAB_CREATED_AT,
    FIELD_SYSTEM: False,
    FIELD_NOTEABLE_ID: GITLAB_ID_OFFSET + CLOSED_ISSUE,
    FIELD_NOTEABLE_TYPE: NOTEABLE_ISSUE,
    FIELD_NOTEABLE_IID: CLOSED_ISSUE,
    FIELD_PROJECT_ID: GITLAB_PROJECT_ID,
}
GITLAB_COMMIT = {
    FIELD_ID: COMMIT_SHA,
    FIELD_SHORT_ID: COMMIT_SHA[:8],
    FIELD_TITLE: COMMIT_SUBJECT,
    FIELD_MESSAGE: COMMIT_MESSAGE,
    FIELD_CREATED_AT: GITLAB_CREATED_AT,
    FIELD_PROJECT_ID: GITLAB_PROJECT_ID,
}
#: ``create#retrieve-a-commit``'s answer for the commit hit, read by ``complete`` (D5).
GITLAB_COMMIT_READ = {**GITLAB_COMMIT, FIELD_WEB_URL: f"{GITLAB_WEB}/-/commit/{COMMIT_SHA}"}


@dataclass(frozen=True)
class GitHubAnswer:
    """One ``GET`` the fake GitHub host answers: a path on the API host, the decoded query it must carry exactly, and
    the JSON body."""

    path: str
    query: Mapping[str, Any]
    body: Any


@dataclass(frozen=True)
class GitLabAnswer:
    """One ``GET`` the fake GitLab host answers: its exact URL, the query string included, and the JSON body."""

    url: str
    body: Any


@dataclass(frozen=True)
class EquivalentFakes:
    """One argv of ``issue search`` and what each fake answers to it, the two answers describing one backlog, the
    ``(kind, state, matched)`` of every hit expected on both, in D6's merge order, and the ``query`` both print (issue
    #187 design D6)."""

    label: str
    argv: Tuple[str, ...]
    github: Tuple[GitHubAnswer, ...]
    gitlab: Tuple[GitLabAnswer, ...]
    vocabulary: Tuple[Tuple[str, Optional[str], str], ...]
    query: str


EQUIVALENT_FAKES = (
    # No `--kind`: GitHub's two searches (`is:issue` answering both issues, the comment's by its text match, then
    # `is:pull-request`) and the comment read; GitLab's three scopes and the comment's parent list. Round one takes the
    # first hit of each search: the open issue, the PR/MR, and on GitLab the comment of the notes scope; round two the
    # comment on GitHub, the second hit of its `is:issue` search.
    EquivalentFakes(
        label="no-kind",
        argv=(*SEARCH_WORDS, QUERY_TEXT),
        github=(
            GitHubAnswer(
                path=GITHUB_SEARCH_ISSUES,
                query=_github_query(qualifiers="is:issue"),
                body=_github_page(items=(GITHUB_OPEN_ISSUE, GITHUB_CLOSED_ISSUE)),
            ),
            GitHubAnswer(
                path=GITHUB_SEARCH_ISSUES,
                query=_github_query(qualifiers="is:pull-request"),
                body=_github_page(items=(GITHUB_PULL,)),
            ),
            GitHubAnswer(path=GITHUB_COMMENT_PATH, query={}, body=GITHUB_COMMENT),
        ),
        gitlab=(
            GitLabAnswer(url=_gitlab_search_url(scope=SCOPE_ISSUES), body=[GITLAB_OPEN_ISSUE]),
            GitLabAnswer(url=_gitlab_search_url(scope=SCOPE_MERGE_REQUESTS), body=[GITLAB_MERGE_REQUEST]),
            GitLabAnswer(url=_gitlab_search_url(scope=SCOPE_NOTES), body=[GITLAB_NOTE]),
            GitLabAnswer(url=GITLAB_PARENT_ISSUES_URL, body=[GITLAB_CLOSED_ISSUE]),
        ),
        vocabulary=(
            (KIND_ISSUE, STATE_OPEN, MATCHED_TITLE_OR_BODY),
            (KIND_PR, STATE_OPEN, MATCHED_TITLE_OR_BODY),
            (KIND_ISSUE, STATE_CLOSED, MATCHED_COMMENT),
        ),
        query=QUERY_TEXT,
    ),
    # `--kind commit`: GitHub's commit search; GitLab's commits scope and the commit read.
    EquivalentFakes(
        label="kind-commit",
        argv=(*SEARCH_WORDS, QUERY_TEXT, OPTION_KIND, KIND_COMMIT),
        github=(
            GitHubAnswer(
                path=GITHUB_SEARCH_COMMITS,
                query=_github_query(qualifiers=""),
                body=_github_page(items=(GITHUB_COMMIT,)),
            ),
        ),
        gitlab=(
            GitLabAnswer(url=_gitlab_search_url(scope=SCOPE_COMMITS), body=[GITLAB_COMMIT]),
            GitLabAnswer(url=GITLAB_COMMIT_URL, body=GITLAB_COMMIT_READ),
        ),
        vocabulary=((KIND_COMMIT, None, MATCHED_MESSAGE),),
        query=QUERY_TEXT,
    ),
)


@dataclass(frozen=True)
class WrapperRun:
    """What one run of an entry script's ``main`` gave: its exit code, its standard output and error, and the messages
    it logged."""

    entry: str
    exit_code: object
    stdout: str
    stderr: str
    log: Tuple[str, ...]

    def described(self) -> str:
        """The run, for a failure message."""
        return f"{self.entry}: exit {self.exit_code}, stderr {self.stderr!r}, log {list(self.log)}"


def _github_exit_code(*, fixtures: ModuleType, wrapper: ModuleType, argv: Sequence[str]) -> object:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    main = getattr(wrapper, ENTRY_MAIN, None)
    assert callable(main), f"{GITHUB_ENTRY} defines no {ENTRY_MAIN}"
    try:
        return main(argv=list(argv))
    except SystemExit as exc:
        return fixtures.exit_code_of(exc=exc)


def _run_on_github(
    *,
    case: EquivalentFakes,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> WrapperRun:
    """Run ``case.argv`` through the GitHub entry script's ``main`` in a project whose origin is ``o/r``, against a
    fake GitHub host answering ``case.github``, inside its own ``monkeypatch.context()``."""
    fixtures = _github_fixtures()
    caplog.clear()
    with monkeypatch.context() as patch:
        fixtures.refuse_connections(monkeypatch=patch)
        project = fixtures.Project(config=fixtures.git_config(origin=GITHUB_ORIGIN))
        host = fixtures.enter_project(project=project, root=root, monkeypatch=patch)
        for answer in case.github:
            host.route(
                method=METHOD_GET, url=answer.path, replies=[fixtures.Reply(body=answer.body)], query=answer.query
            )
        wrapper = fixtures.load_script(path=GITHUB_ENTRY_SCRIPT, name=GITHUB_ENTRY_MODULE, monkeypatch=patch)
        exit_code = _github_exit_code(fixtures=fixtures, wrapper=wrapper, argv=case.argv)
        captured = capsys.readouterr()
        host.assert_every_request_routed()
    return WrapperRun(
        entry=GITHUB_ENTRY, exit_code=exit_code, stdout=captured.out, stderr=captured.err, log=tuple(caplog.messages)
    )


def _run_on_gitlab(
    *,
    case: EquivalentFakes,
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> WrapperRun:
    """Run ``case.argv`` through the GitLab entry script's ``main`` in a project whose ``config/gitlab.json`` names
    ``GITLAB_PROJECT_ID``, against a fake GitLab host answering ``case.gitlab``, inside its own
    ``monkeypatch.context()``; an unscripted request fails the run."""
    fixtures = _gitlab_fixtures()
    caplog.clear()
    with monkeypatch.context() as patch:
        fixtures.install_socket_guard(monkeypatch=patch)
        fake = fixtures.FakeGitLab().install(monkeypatch=patch)
        for answer in case.gitlab:
            fake.script(method=METHOD_GET, url=answer.url, body=answer.body)
        root.mkdir(parents=True, exist_ok=True)
        fixtures.write_config(root=root, config=GITLAB_CONFIG)
        patch.chdir(root)
        exit_code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=GITLAB_ENTRY_MODULE), argv=case.argv)
        captured = capsys.readouterr()
    return WrapperRun(
        entry=GITLAB_ENTRY, exit_code=exit_code, stdout=captured.out, stderr=captured.err, log=tuple(caplog.messages)
    )


def _document(*, run: WrapperRun, argv: Sequence[str]) -> Any:
    """The one JSON document ``run`` printed on standard output (D8)."""
    command = f"{run.entry} {' '.join(argv)}"
    assert run.stdout.strip(), f"`{command}` printed no document; {run.described()}"
    try:
        return json.loads(s=run.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"`{command}` did not print one JSON document ({exc}): {run.stdout!r}") from exc


def _key_tree(*, value: Any) -> Any:
    """The keys of ``value`` at every level, in order: an object as its ``(key, key tree)`` pairs, a list as its items'
    key trees, any other value as ``None``."""
    if isinstance(value, dict):
        return [(key, _key_tree(value=item)) for key, item in value.items()]
    if isinstance(value, list):
        return [_key_tree(value=item) for item in value]
    return None


def _query_of(*, document: Any) -> Any:
    """The ``query`` of ``document`` (issue #187 design D6); ``None`` for a document holding none."""
    return document.get(KEY_QUERY) if isinstance(document, dict) else None


def _vocabulary(*, run: WrapperRun, document: Any) -> List[Tuple[Any, ...]]:
    """The ``(kind, state, matched)`` of every hit of ``document``, in order; a document without a list of hits that
    each carry those keys fails here."""
    hits = document.get(KEY_HITS) if isinstance(document, dict) else None
    assert isinstance(hits, list) and all(
        isinstance(hit, dict) and all(key in hit for key in VOCABULARY_KEYS) for hit in hits
    ), f"{run.entry}'s document holds no list of hits, each with {list(VOCABULARY_KEYS)}: {document!r}"
    return [tuple(hit[key] for key in VOCABULARY_KEYS) for hit in hits]


@pytest.mark.parametrize(argnames="case", argvalues=EQUIVALENT_FAKES, ids=[case.label for case in EQUIVALENT_FAKES])
def test_equivalent_fakes_print_one_document_on_both_forges(
    case: EquivalentFakes,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-5.2, AC-2.2, AC-2.7 (D4 to D8): the same argv over the same backlog on both fakes exits alike, 0, and prints
    documents whose keys are equal at every level and whose hits' ``kind``, ``state`` and ``matched`` are equal on
    both forges and are the expected ones, in D6's merge order. Issue #187 AC-4.1, AC-4.2 (design D6): both documents
    hold one ``query``, the same on both forges, the query searched."""
    github = _run_on_github(case=case, root=tmp_path / "github", monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    gitlab = _run_on_gitlab(case=case, root=tmp_path / "gitlab", monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)
    assert github.exit_code == gitlab.exit_code, f"the exit codes differ: {github.described()}; {gitlab.described()}"
    assert github.exit_code == EXIT_OK, (
        f"both exit {github.exit_code}, not {EXIT_OK}: {github.described()}; {gitlab.described()}"
    )
    github_document = _document(run=github, argv=case.argv)
    gitlab_document = _document(run=gitlab, argv=case.argv)
    assert _key_tree(value=github_document) == _key_tree(value=gitlab_document), (
        f"the documents' keys differ:\n{GITHUB_ENTRY}: {github_document!r}\n{GITLAB_ENTRY}: {gitlab_document!r}"
    )
    github_query = _query_of(document=github_document)
    gitlab_query = _query_of(document=gitlab_document)
    assert github_query == gitlab_query == case.query, (
        f"the documents' query is {github_query!r} on {GITHUB_ENTRY} and {gitlab_query!r} on {GITLAB_ENTRY}, not "
        f"{case.query!r} on both"
    )
    github_vocabulary = _vocabulary(run=github, document=github_document)
    gitlab_vocabulary = _vocabulary(run=gitlab, document=gitlab_document)
    assert github_vocabulary == gitlab_vocabulary, (
        f"the hits' {list(VOCABULARY_KEYS)} differ: {GITHUB_ENTRY} {github_vocabulary}, {GITLAB_ENTRY} "
        f"{gitlab_vocabulary}"
    )
    assert github_vocabulary == list(case.vocabulary), (
        f"both print the hits {github_vocabulary}, not {list(case.vocabulary)}"
    )
