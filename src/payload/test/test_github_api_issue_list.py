"""Tests of the GitHub wrapper's ``issue list`` through the product entry script's ``main`` (issue #93 AC-7.1; design.md
D9: ``github_api/commands/_issue_list.py``, whose ``add_list_verb`` ``claim.register`` calls beside
``_issue_search.add_search_verb``, so the verb is in the nested ``issue`` group).

Installed from ``src/payload/test/test_github_api_issue_list.py`` to ``test/test_github_api_issue_list.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Each row of ``LIST_CASES`` runs its ``issue list …`` argv
through the entry script's ``main(argv=...)``, freshly loaded by path (``github_wrapper_fixtures.load_script``), in the
fixture project (``enter_project``: the fixture token, an ``origin`` naming ``o/r``) against the fake GitHub host. The
host serves ``issues/list-for-repo`` (``GET /repos/o/r/issues``) from a list route: the ``page``/``per_page`` slice of
the row's entries, with a ``link`` ``rel="next"`` while entries remain, for a request whose other query parameters are
exactly the row's ``state`` and ``labels``. A row is judged on:

- its exit code, 0;
- its standard output exactly: the issues of every page in page order, every entry carrying ``pull_request`` left out
  ("GitHub's REST API considers every pull request an issue", docs.github.com/en/rest/issues/issues#list-repository-
  issues), each entry as the host answered it, as one list ``_common.print_json`` writes (two-space indent);
- every request the host received, in order: a ``GET`` of the issues path whose query holds ``state`` (``open`` when no
  ``--state`` is given), ``labels`` as given and ``per_page`` ``100`` (``GITHUB_MAX_PER_PAGE``), the pages asked for
  from the first to the last, one each; and every request routed (``assert_every_request_routed``).

The usage test reads the entry script's parser and docstring: the ``issue`` group holds ``list``, and a usage line names
``issue list`` with AC-7.1's ``--state`` and ``--labels``.

Every expected value is this module's own literal. While the verb is not written, argparse refuses ``issue list`` with
exit 2, so every row fails on its exit code, and the usage test on its assertion that the ``issue`` group holds
``list``. No test opens a connection.

Run: ``python scripts/run_tests.py test/test_github_api_issue_list.py`` (no network).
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

# The verb (D9) and its options (AC-7.1).
ISSUE = "issue"
VERB_LIST = "list"
LIST = (ISSUE, VERB_LIST)
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
USAGE_OPTIONS = (OPTION_STATE, OPTION_LABELS)
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"

# The update issues' labels (design D8) the rows list by.
LABEL_UPDATE = "framework-update"
LABELS_UPDATE_AND_HOLD = "framework-update,framework-update-hold"

#: ``conventions.md`` "Pagination": the largest ``per_page``, which D9 sends as ``GITHUB_MAX_PER_PAGE``.
LARGEST_PAGE = 100
EXCERPT = 600

Query = Dict[str, List[str]]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------------------------------------------------
# The host's issue lists
# ---------------------------------------------------------------------------------------------------------------------

#: More entries than the largest page, so the list crosses a page boundary; every seventh a pull request, so both pages
#: hold some.
BACKLOG_SIZE = 150
PULL_REQUEST_EVERY = 7
FIRST_NUMBER = 1


def backlog(*, state: str, labels: Sequence[str]) -> Tuple[Dict[str, Any], ...]:
    """``BACKLOG_SIZE`` entries of ``state`` carrying ``labels``, every ``PULL_REQUEST_EVERY``-th a pull request."""
    return tuple(
        fx.issue_entry(
            number=number,
            title=f"Framework update to v2026.12.{number}",
            state=state,
            labels=labels,
            pull_request=number % PULL_REQUEST_EVERY == 0,
        )
        for number in range(FIRST_NUMBER, FIRST_NUMBER + BACKLOG_SIZE)
    )


OPEN_BACKLOG = backlog(state=STATE_OPEN, labels=(LABEL_UPDATE,))
CLOSED_BACKLOG = backlog(state=STATE_CLOSED, labels=(LABEL_UPDATE,))
#: One page of open and closed entries, a hold issue and a pull request among them.
MIXED_PAGE = (
    fx.issue_entry(number=201, title="Framework update to v2026.12.20", labels=(LABEL_UPDATE,)),
    fx.issue_entry(number=202, title="Hold every update", labels=("framework-update-hold",)),
    fx.issue_entry(number=203, title="Framework update branch", labels=(LABEL_UPDATE,), pull_request=True),
    fx.issue_entry(number=204, title="Framework update to v2026.12.05", state=STATE_CLOSED, labels=(LABEL_UPDATE,)),
)


# ---------------------------------------------------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Asked:
    """A request as the oracle compares it: its method, where it went (``github_wrapper_fixtures.Endpoint``), its
    decoded query without ``page``, and the page it asked for (the first when it names none)."""

    method: str
    endpoint: Any
    query: Query
    page: str


def asked_of(*, request: Any) -> Asked:
    """``request`` as an ``Asked``."""
    query = {name: values for name, values in request.query.items() if name != fx.QUERY_PAGE}
    pages = request.query.get(fx.QUERY_PAGE) or [str(fx.FIRST_PAGE)]
    return Asked(method=request.method, endpoint=fx.Endpoint.of(url=request.url), query=query, page=pages[-1])


@dataclass(frozen=True)
class ListCase:
    """One row: ``issue list <arguments>`` against a host holding ``entries`` for the query ``state`` and ``labels``;
    it reads ``pages`` pages and prints the entries that are no pull request."""

    name: str
    arguments: Tuple[str, ...]
    state: str
    labels: str
    entries: Tuple[Mapping[str, Any], ...]
    pages: int

    @property
    def argv(self) -> Tuple[str, ...]:
        """The argv run through ``main``."""
        return (*LIST, *self.arguments)

    @property
    def printed(self) -> List[Mapping[str, Any]]:
        """The entries the verb prints: every one without ``pull_request``, in order, as answered."""
        return [entry for entry in self.entries if fx.FIELD_PULL_REQUEST not in entry]

    @property
    def stdout(self) -> str:
        """The standard output expected: the printed entries as ``print_json`` writes one list."""
        return str(fx.printed_json(value=self.printed))

    def routes(self) -> Tuple[Any, ...]:
        """The host's list route of ``issues/list-for-repo`` for this row's ``state`` and ``labels``."""
        return (
            fx.ListRouteSpec(
                url=fx.ISSUES_PATH,
                items=self.entries,
                query={fx.QUERY_STATE: self.state, fx.QUERY_LABELS: self.labels},
            ),
        )

    def asked(self) -> List[Asked]:
        """The requests expected, in order: one ``GET`` per page, each with ``state``, ``labels`` and ``per_page``."""
        query = fx.query_of(
            values={fx.QUERY_STATE: self.state, fx.QUERY_LABELS: self.labels, fx.QUERY_PER_PAGE: LARGEST_PAGE}
        )
        endpoint = fx.Endpoint.of(url=f"{fx.API_ORIGIN}{fx.ISSUES_PATH}")
        return [
            Asked(method=fx.METHOD_GET, endpoint=endpoint, query=query, page=str(page))
            for page in range(fx.FIRST_PAGE, fx.FIRST_PAGE + self.pages)
        ]


def case_name(case: ListCase) -> str:
    """The test id of a row."""
    return case.name


LIST_CASES: Tuple[ListCase, ...] = (
    ListCase(
        name="no-state-sends-open-and-reads-both-pages",
        arguments=(OPTION_LABELS, LABEL_UPDATE),
        state=STATE_OPEN,
        labels=LABEL_UPDATE,
        entries=OPEN_BACKLOG,
        pages=2,
    ),
    ListCase(
        name="state-closed-reads-both-pages",
        arguments=(OPTION_STATE, STATE_CLOSED, OPTION_LABELS, LABEL_UPDATE),
        state=STATE_CLOSED,
        labels=LABEL_UPDATE,
        entries=CLOSED_BACKLOG,
        pages=2,
    ),
    ListCase(
        name="state-all-and-two-labels-on-one-page",
        arguments=(OPTION_STATE, STATE_ALL, OPTION_LABELS, LABELS_UPDATE_AND_HOLD),
        state=STATE_ALL,
        labels=LABELS_UPDATE_AND_HOLD,
        entries=MIXED_PAGE,
        pages=1,
    ),
    ListCase(
        name="no-issue-prints-an-empty-list",
        arguments=(OPTION_LABELS, LABEL_UPDATE),
        state=STATE_OPEN,
        labels=LABEL_UPDATE,
        entries=(),
        pages=1,
    ),
)


# ---------------------------------------------------------------------------------------------------------------------
# Running a row
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Ran:
    """What one run produced: its exit code, its standard output and error, and the fake host."""

    exit_code: int
    stdout: str
    stderr: str
    host: Any

    @property
    def requests(self) -> Tuple[Any, ...]:
        """Every request the host received, in order."""
        return tuple(self.host.requests)


def run_main(
    *,
    argv: Sequence[str],
    routes: Sequence[Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> Ran:
    """Run ``argv`` through the product entry script's ``main(argv=...)`` in the fixture project under ``root``,
    against a fresh fake host holding ``routes``; a ``SystemExit`` gives its code."""
    host = fx.enter_project(project=fx.PROJECT, root=root, monkeypatch=monkeypatch, routes=routes)
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    try:
        exit_code = wrapper.main(argv=list(argv))
    except SystemExit as exc:
        exit_code = fx.exit_code_of(exc=exc)
    captured = capsys.readouterr()
    return Ran(exit_code=int(exit_code), stdout=str(captured.out), stderr=str(captured.err), host=host)


def _output_difference(*, expected: Sequence[Mapping[str, Any]], stdout: str) -> str:
    """A short account of how ``stdout`` differs from the expected list, never a diff of the whole text."""
    try:
        printed = json.loads(s=stdout)
    except ValueError:
        return f"the standard output is no JSON document: {stdout[:EXCERPT]!r}"
    if not isinstance(printed, list):
        return f"the standard output is {stdout[:EXCERPT]!r}, not one JSON list"
    for index, (want, got) in enumerate(zip(expected, printed)):
        if want != got:
            return f"entry {index} is {got!r}, not {want!r}"
    if len(printed) != len(expected):
        return f"{len(printed)} entries were printed, not {len(expected)}"
    return "the list is not written as print_json writes it"


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=LIST_CASES, ids=case_name)
def test_issue_list_prints_every_page_without_pull_requests(
    case: ListCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-7.1 (D9): ``issue list`` sends ``issues/list-for-repo`` with ``state`` (``open`` without ``--state``),
    ``labels`` and ``per_page`` ``100``, follows ``link`` to the last page, leaves out every entry carrying
    ``pull_request``, prints the rest as one indented JSON list and exits 0."""
    ran = run_main(argv=case.argv, routes=case.routes(), root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == fx.EXIT_OK, (
        f"{case.name}: exit {ran.exit_code}, not {fx.EXIT_OK}; stdout {ran.stdout[:EXCERPT]!r}; "
        f"stderr {ran.stderr[:EXCERPT]!r}"
    )
    written_as_expected = ran.stdout == case.stdout  # compared outside the assert: a long list's diff is never built
    assert written_as_expected, f"{case.name}: {_output_difference(expected=case.printed, stdout=ran.stdout)}"
    asked = [asked_of(request=request) for request in ran.requests]
    assert asked == case.asked(), f"{case.name}: the requests sent were {ran.host.urls()}"
    ran.host.assert_every_request_routed()


# ---------------------------------------------------------------------------------------------------------------------
# The usage block (D9: "each entry script's usage block names its new verbs")
# ---------------------------------------------------------------------------------------------------------------------

USAGE_LINE = re.compile(pattern=r"^\s*python scripts/github_wrapper\.py\s+(?P<words>.*)$")
GROUP_WORDS = "words"
LF = "\n"


def _subcommands(*, parser: argparse.ArgumentParser) -> Dict[str, argparse.ArgumentParser]:
    """The subparsers of ``parser``, by name."""
    found: Dict[str, argparse.ArgumentParser] = {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            found.update(action.choices)
    return found


def _usage_entries(*, usage: str, words: Sequence[str]) -> List[str]:
    """Each usage entry of the verb ``words`` in ``usage``: from a usage line whose first words are ``words`` to the
    next usage line, or to the end of the indented usage block."""
    entries: List[str] = []
    current: Optional[List[str]] = None
    for line in usage.splitlines():
        match = USAGE_LINE.match(string=line)
        ends_block = bool(line.strip()) and not line[:1].isspace()
        if match is not None or ends_block:
            if current is not None:
                entries.append(LF.join(current))
            current = None
        if match is not None and match.group(GROUP_WORDS).split()[: len(words)] == list(words):
            current = [line]
        elif current is not None:
            current.append(line)
    if current is not None:
        entries.append(LF.join(current))
    return entries


def _names_option(*, text: str, option: str) -> bool:
    """Whether ``text`` names ``option`` as a whole option string."""
    return re.search(pattern=rf"(?<![\w-]){re.escape(pattern=option)}(?![\w-])", string=text) is not None


def test_the_usage_block_names_issue_list(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.1 (D9): the entry script's parser holds ``issue list``, and its docstring a usage line naming ``issue list``
    whose entry names ``--state`` and ``--labels``."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    group = _subcommands(parser=wrapper._build_parser()).get(ISSUE)
    assert group is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{ISSUE}` group"
    verb = _subcommands(parser=group).get(VERB_LIST)
    assert verb is not None, f"the `{ISSUE}` group of {fx.PRODUCT_SCRIPT} has no `{VERB_LIST}` verb"
    entries = _usage_entries(usage=usage, words=LIST)
    assert entries, f"no usage line of {fx.PRODUCT_SCRIPT} names `{ISSUE} {VERB_LIST}`"
    unnamed = [option for entry in entries for option in USAGE_OPTIONS if not _names_option(text=entry, option=option)]
    assert unnamed == [], f"the `{ISSUE} {VERB_LIST}` usage entry does not name {unnamed}:\n{LF.join(entries)}"
