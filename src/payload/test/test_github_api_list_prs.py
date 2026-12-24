"""Tests of the GitHub wrapper's ``list-prs`` through the product entry script's ``main`` (issue #93 AC-7.2, the GitHub
half; design.md D9: ``github_api/commands/list_prs.py``).

Installed from ``src/payload/test/test_github_api_list_prs.py`` to ``test/test_github_api_list_prs.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Each row of ``LIST_PRS_CASES`` runs its ``list-prs …`` argv
through the entry script's ``main(argv=...)``, freshly loaded by path (``github_wrapper_fixtures.load_script``), in the
fixture project (``enter_project``: the fixture token, an ``origin`` naming ``o/r``) against the fake GitHub host. The
host serves ``pulls/list`` (``GET /repos/o/r/pulls``) from a list route: the ``page``/``per_page`` slice of the row's
pull requests, with a ``link`` ``rel="next"`` while some remain, for a request whose other query parameters are
exactly ``head`` ``o:<branch>`` (GitHub: "Filter pulls by head user or head organization and branch name in the format
of ``user:ref-name``", docs.github.com/en/rest/pulls/pulls#list-pull-requests; the owner the origin's) and the row's
``state`` (``open`` when no ``--state`` is given). A row is judged on:

- its exit code, 0;
- its standard output exactly: every page's pull requests in page order, each as the host answered it, as one list
  ``_common.print_json`` writes (two-space indent);
- every request the host received, in order: a ``GET`` of the pulls path whose query, ``page`` and ``per_page`` aside,
  is exactly ``head`` and ``state``, the pages asked for from the first to the last, one each, at least two for a row
  holding more pull requests than the largest page (``per_page`` 100), whatever page size the verb asks for; and
  every request routed (``assert_every_request_routed``).

The usage test reads the entry script's parser and docstring: the parser holds ``list-prs``, and a usage line names
``list-prs`` with AC-7.2's ``--head`` and ``--state``.

Every expected value is this module's own literal. While the verb is not written, argparse refuses ``list-prs`` with
exit 2, so every row fails on its exit code, and the usage test on its assertion that the parser holds ``list-prs``.
No test opens a connection.

Run: ``python scripts/run_tests.py test/test_github_api_list_prs.py`` (no network).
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

# The verb (D9) and its options (AC-7.2).
VERB_LIST_PRS = "list-prs"
OPTION_HEAD = "--head"
OPTION_STATE = "--state"
USAGE_OPTIONS = (OPTION_HEAD, OPTION_STATE)
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"

#: The update branch of a release (design D2 "open update PRs") and the ``head`` it is listed by: the origin's owner,
#: ``o``, then the branch.
BRANCH = "framework-update-v2026.12.24"
HEAD_FILTER = "o:framework-update-v2026.12.24"
QUERY_HEAD = "head"

# A pull request's fields beside the fixture module's.
FIELD_LABEL = "label"
HEAD_SHA = "3f786850e387550fdab836ed7e6dc881de23001b"  # pragma: allowlist secret

#: ``conventions.md`` "Pagination": the largest ``per_page``.
LARGEST_PAGE = 100
#: More pull requests than the largest page, so the list crosses a page boundary whatever page size is asked for.
MANY_PULLS = 130
FIRST_NUMBER = 300
#: The fewest pages a row of ``MANY_PULLS`` is read in.
LEAST_PAGES_OF_MANY = 2
EXCERPT = 600

Query = Dict[str, List[str]]


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


# ---------------------------------------------------------------------------------------------------------------------
# The host's pull requests
# ---------------------------------------------------------------------------------------------------------------------


def pull_entry(*, number: int, state: str) -> Dict[str, Any]:
    """A pull request of ``BRANCH`` as ``pulls/list`` answers it, cut to a few fields."""
    return {
        fx.FIELD_NUMBER: number,
        fx.FIELD_TITLE: f"Framework update to v2026.12.24 (attempt {number})",
        fx.FIELD_STATE: state,
        fx.FIELD_HEAD: {fx.FIELD_REF: BRANCH, FIELD_LABEL: HEAD_FILTER, fx.FIELD_SHA: HEAD_SHA},
        fx.FIELD_BASE: {fx.FIELD_REF: fx.BRANCH_MAIN},
        fx.FIELD_HTML_URL: f"{fx.WEB_ORIGIN}/{fx.OWNER}/{fx.REPOSITORY}/pull/{number}",
    }


def pulls(*, state: str, count: int) -> Tuple[Dict[str, Any], ...]:
    """``count`` pull requests of ``BRANCH`` in ``state``."""
    return tuple(pull_entry(number=number, state=state) for number in range(FIRST_NUMBER, FIRST_NUMBER + count))


OPEN_PULLS = pulls(state=STATE_OPEN, count=MANY_PULLS)
CLOSED_PULLS = pulls(state=STATE_CLOSED, count=MANY_PULLS)
MIXED_PULLS = (
    pull_entry(number=501, state=STATE_OPEN),
    pull_entry(number=502, state=STATE_CLOSED),
    pull_entry(number=503, state=STATE_CLOSED),
)


# ---------------------------------------------------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Asked:
    """A request as the oracle compares it: its method, where it went (``github_wrapper_fixtures.Endpoint``), its
    decoded query without ``page`` and ``per_page``, and the page it asked for (the first when it names none)."""

    method: str
    endpoint: Any
    query: Query
    page: str


def asked_of(*, request: Any) -> Asked:
    """``request`` as an ``Asked``."""
    query = {name: values for name, values in request.query.items() if name not in fx.PAGING_PARAMETERS}
    pages = request.query.get(fx.QUERY_PAGE) or [str(fx.FIRST_PAGE)]
    return Asked(method=request.method, endpoint=fx.Endpoint.of(url=request.url), query=query, page=pages[-1])


@dataclass(frozen=True)
class ListPrsCase:
    """One row: ``list-prs <arguments>`` against a host holding ``entries`` for ``head`` ``HEAD_FILTER`` and
    ``state``; it reads at least ``least_pages`` pages and prints every entry."""

    name: str
    arguments: Tuple[str, ...]
    state: str
    entries: Tuple[Mapping[str, Any], ...]
    least_pages: int

    @property
    def argv(self) -> Tuple[str, ...]:
        """The argv run through ``main``."""
        return (VERB_LIST_PRS, *self.arguments)

    @property
    def stdout(self) -> str:
        """The standard output expected: every entry as ``print_json`` writes one list."""
        return str(fx.printed_json(value=list(self.entries)))

    @property
    def filters(self) -> Dict[str, str]:
        """The query parameters every request carries, ``page`` and ``per_page`` aside."""
        return {QUERY_HEAD: HEAD_FILTER, fx.QUERY_STATE: self.state}

    @property
    def query(self) -> Query:
        """``filters`` as a request's decoded query holds them."""
        decoded: Query = fx.query_of(values=self.filters)
        return decoded

    def routes(self) -> Tuple[Any, ...]:
        """The host's list route of ``pulls/list`` for ``HEAD_FILTER`` and this row's ``state``."""
        return (fx.ListRouteSpec(url=fx.PULLS_PATH, items=self.entries, query=self.filters),)


def case_name(case: ListPrsCase) -> str:
    """The test id of a row."""
    return case.name


LIST_PRS_CASES: Tuple[ListPrsCase, ...] = (
    ListPrsCase(
        name="no-state-sends-open-and-reads-every-page",
        arguments=(OPTION_HEAD, BRANCH),
        state=STATE_OPEN,
        entries=OPEN_PULLS,
        least_pages=LEAST_PAGES_OF_MANY,
    ),
    ListPrsCase(
        name="state-closed-reads-every-page",
        arguments=(OPTION_HEAD, BRANCH, OPTION_STATE, STATE_CLOSED),
        state=STATE_CLOSED,
        entries=CLOSED_PULLS,
        least_pages=LEAST_PAGES_OF_MANY,
    ),
    ListPrsCase(
        name="state-all-on-one-page",
        arguments=(OPTION_HEAD, BRANCH, OPTION_STATE, STATE_ALL),
        state=STATE_ALL,
        entries=MIXED_PULLS,
        least_pages=1,
    ),
    ListPrsCase(
        name="no-pull-request-prints-an-empty-list",
        arguments=(OPTION_HEAD, BRANCH),
        state=STATE_OPEN,
        entries=(),
        least_pages=1,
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
        return f"{len(printed)} pull requests were printed, not {len(expected)}"
    return "the list is not written as print_json writes it"


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=LIST_PRS_CASES, ids=case_name)
def test_list_prs_filters_by_owner_head(
    case: ListPrsCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-7.2 (D9): ``list-prs --head <branch>`` sends ``pulls/list`` with ``head`` ``<owner>:<branch>``, the
    origin's owner, and ``state`` (``open`` without ``--state``), reads every page by its ``link``, prints every pull
    request as one indented JSON list and exits 0."""
    ran = run_main(argv=case.argv, routes=case.routes(), root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == fx.EXIT_OK, (
        f"{case.name}: exit {ran.exit_code}, not {fx.EXIT_OK}; stdout {ran.stdout[:EXCERPT]!r}; "
        f"stderr {ran.stderr[:EXCERPT]!r}"
    )
    written_as_expected = ran.stdout == case.stdout  # compared outside the assert: a long list's diff is never built
    assert written_as_expected, f"{case.name}: {_output_difference(expected=case.entries, stdout=ran.stdout)}"
    asked = [asked_of(request=request) for request in ran.requests]
    endpoint = fx.Endpoint.of(url=f"{fx.API_ORIGIN}{fx.PULLS_PATH}")
    misdirected = [
        each for each in asked if (each.method, each.endpoint, each.query) != (fx.METHOD_GET, endpoint, case.query)
    ]
    assert misdirected == [], f"{case.name}: requests not of pulls/list for {case.query}: {ran.host.urls()}"
    pages = [each.page for each in asked]
    assert pages == [str(page) for page in range(fx.FIRST_PAGE, fx.FIRST_PAGE + len(pages))], (
        f"{case.name}: the pages asked for were {pages}, not each page once from the first"
    )
    assert len(pages) >= case.least_pages, f"{case.name}: {len(pages)} pages read, not at least {case.least_pages}"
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


def test_the_usage_block_names_list_prs(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.2 (D9): the entry script's parser holds ``list-prs``, and its docstring a usage line naming ``list-prs``
    whose entry names ``--head`` and ``--state``."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    verb = _subcommands(parser=wrapper._build_parser()).get(VERB_LIST_PRS)
    assert verb is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{VERB_LIST_PRS}` verb"
    entries = _usage_entries(usage=usage, words=(VERB_LIST_PRS,))
    assert entries, f"no usage line of {fx.PRODUCT_SCRIPT} names `{VERB_LIST_PRS}`"
    unnamed = [option for entry in entries for option in USAGE_OPTIONS if not _names_option(text=entry, option=option)]
    assert unnamed == [], f"the `{VERB_LIST_PRS}` usage entry does not name {unnamed}:\n{LF.join(entries)}"
