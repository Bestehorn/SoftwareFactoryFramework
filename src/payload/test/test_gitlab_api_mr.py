"""Tests for ``mr list`` and ``mr create``'s title on the GitLab wrapper, each through the product's ``main`` against
the fake GitLab host (issue #93, design.md D9; AC-7.2; issue #187, design.md D1, D3).

Every case runs ``main(argv=["mr", "list", "--source-branch", <branch>, ...])`` in a scratch project whose settings
(``gitlab_wrapper_fixtures.write_config``) name the project ``4242`` on the fake host. What is pinned:

- the requests, exactly (D9): one ``GET /projects/4242/merge_requests`` per page, the record
  ``ai-coding#list-project-merge-requests`` (``rest/ai-coding.md`` "List project merge requests"), its query exactly
  ``source_branch=<branch>``, ``state=<state>`` and the transport's ``per_page=100``, and for a later page
  ``page=<x-next-page>``; no other attribute and no body. The query is compared as a set of pairs, since D9 gives the
  attributes and not their order. A call without ``--state`` sends ``opened`` (AC-7.2: the verb's default, where the
  API's own is ``all``), and each of ``opened``, ``closed``, ``locked``, ``merged`` and ``all`` given is sent as given;
- every page is read: the first page names a second by ``x-next-page``, which is read, and nothing after the page whose
  ``x-next-page`` is empty;
- standard output is one JSON list of every page's merge requests, in page order, exactly as ``print_json`` writes it
  (``commands/_common.py``: indented by 2, then a line end), ``[]`` when the only page answers none; exit 0;
- the entry script's usage block (D9, "each entry script's usage block names its new verbs"): the ``mr`` group's
  parser holds ``list``, one usage line of the docstring names ``mr list``, and that entry (the line and the comment
  lines under it, up to the next usage line) names every option string of the verb's parser but ``-h`` and ``--help``.

The forge values and records are this module's own literals; only the usage test reads the option strings from the
verb's parser. The base wrapper has no ``mr list``: argparse exits 2 there, so every ``main`` case fails on its exit
code assertion, and the usage test on the ``mr`` group holding no ``list``. The fake GitLab host and the socket guard
(``gitlab_wrapper_fixtures.py``, loaded by path) are installed for every test; the pages are queued with
``script_next``, so whatever request the verb sends is answered and judged by the request assertion.

``mr create``'s title (issue #187, design.md D1, D3; AC-2.1, AC-2.4, AC-2.5, AC-3.1, AC-3.2, UB-1): ``--title-file``
sends the text of the file, its leading byte-order mark and its final CR LF left out, in exactly the request
``--title`` sends with that text, which holds ``"``, ``'``, a backtick, ``$`` and a backslash: one ``POST
/projects/4242/merge_requests`` whose JSON body is the source branch, the target branch, the title and
``remove_source_branch``. ``--title`` with ``--title-file`` exits 2 with argparse's ``not allowed with``; a
``--title-file`` naming a path no file is at, or a file whose bytes are not UTF-8, exits 2 with standard error holding
``argument --title-file:`` and the path; neither option exits 2 with argparse's ``one of the arguments`` naming both;
none sends a request. Each file lies in the project and is named by a path relative to it, the working directory.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_mr.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Optional, Sequence, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_mr_list_under_test"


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
TOKEN = "glpat-gitlab-api-mr-list-test"  # pragma: allowlist secret
PROJECT_ID = 4242
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

GROUP_NAME = "mr"
VERB_NAME = "list"
VERB = (GROUP_NAME, VERB_NAME)
# AC-7.2's option strings.
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_STATE = "--state"
HELP_OPTIONS = ("-h", "--help")

METHOD_GET = "GET"
EXIT_OK = 0
HEADER_NEXT_PAGE = "x-next-page"
LAST_PAGE = ""  # an empty `x-next-page`: no next page
FIRST_PAGE_NUMBER = 1

# `ai-coding#list-project-merge-requests`: `GET /projects/:id/merge_requests` (rest/ai-coding.md "List project merge
# requests"), and the query attributes D9 sends, with the transport's page size (conventions.md "Offset-based").
MERGE_REQUESTS_URL = f"{fixtures.REST_BASE}/projects/{PROJECT_ID}/merge_requests"
PARAM_SOURCE_BRANCH = "source_branch"
PARAM_STATE = "state"
PARAM_PER_PAGE = "per_page"
PARAM_PAGE = "page"
MAX_PER_PAGE = "100"

# AC-7.2's states, the verb's default, and the branch of D2's "open update PRs" (design.md D2 table).
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
STATE_LOCKED = "locked"
STATE_MERGED = "merged"
STATE_ALL = "all"
DEFAULT_STATE = STATE_OPENED
TAG = "v2026.12.24"
SOURCE_BRANCH = f"framework-update-{TAG}"
TARGET_BRANCH = "main"

# The `print_json` form (commands/_common.py): JSON indented by 2, then a line end.
JSON_INDENT = 2
LINE_END = "\n"

# --- The forge's records (rest/ai-coding.md "List project merge requests" response attributes) ---------------------

FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"
FIELD_WEB_URL = "web_url"
MERGE_REQUEST_ID_OFFSET = 7000
WEB_BASE = f"https://{fixtures.HOST}/bestehorn/update-project/-/merge_requests"
FIRST_IID = 21
SECOND_IID = 22


def merge_request(*, iid: int, state: str) -> Dict[str, Any]:
    """A merge request of ``SOURCE_BRANCH`` as the list answers it."""
    return {
        FIELD_ID: MERGE_REQUEST_ID_OFFSET + iid,
        FIELD_IID: iid,
        FIELD_TITLE: f"Update the framework to {TAG}",
        FIELD_STATE: state,
        FIELD_SOURCE_BRANCH: SOURCE_BRANCH,
        FIELD_TARGET_BRANCH: TARGET_BRANCH,
        FIELD_WEB_URL: f"{WEB_BASE}/{iid}",
    }


# --- Fixtures and helpers ----------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory, holding the settings and the token the entry script reads."""
    monkeypatch.chdir(path=tmp_path)
    fixtures.write_config(root=tmp_path, config=CONFIG)
    return tmp_path


@dataclass(frozen=True)
class Sent:
    """One request as this module compares it: its method, its URL without the query, its query pairs sorted, and
    whether it carried a body."""

    method: str
    url: str
    query: Tuple[Tuple[str, str], ...]
    has_body: bool


def sent_of(*, request: Any) -> Sent:
    """A recorded request as a ``Sent``: the query split into its decoded pairs, sorted."""
    split = urllib.parse.urlsplit(url=request.url)
    pairs = urllib.parse.parse_qsl(qs=split.query, keep_blank_values=True)
    return Sent(
        method=request.method,
        url=f"{split.scheme}://{split.netloc}{split.path}",
        query=tuple(sorted(pairs)),
        has_body=request.body is not None,
    )


def expected_page(*, state: str, page: int) -> Sent:
    """D9's request for page ``page`` of the merge requests of ``SOURCE_BRANCH`` in ``state``: ``source_branch``,
    ``state`` and ``per_page=100``, and ``page`` from the second page on; no body."""
    pairs = [(PARAM_SOURCE_BRANCH, SOURCE_BRANCH), (PARAM_STATE, state), (PARAM_PER_PAGE, MAX_PER_PAGE)]
    if page > FIRST_PAGE_NUMBER:
        pairs.append((PARAM_PAGE, str(page)))
    return Sent(method=METHOD_GET, url=MERGE_REQUESTS_URL, query=tuple(sorted(pairs)), has_body=False)


@dataclass(frozen=True)
class Run:
    """One run of the entry script: its exit code, its output and every request sent."""

    code: Any
    out: str
    err: str
    sent: Tuple[Sent, ...]

    def described(self) -> str:
        return f"exit {self.code}; stdout {self.out!r}; stderr {self.err!r}; requests {list(self.sent)}"


def run_mr_list(*, fake: Any, capsys: pytest.CaptureFixture[str], options: Sequence[str]) -> Run:
    """``main(argv=["mr", "list", "--source-branch", SOURCE_BRANCH, *options])`` of a freshly loaded entry script, in
    the ``project`` fixture."""
    argv = [*VERB, OPTION_SOURCE_BRANCH, SOURCE_BRANCH, *options]
    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=argv)
    captured = capsys.readouterr()
    sent = tuple(sent_of(request=request) for request in fake.requests)
    return Run(code=code, out=captured.out, err=captured.err, sent=sent)


def queue_pages(*, fake: Any, pages: Sequence[Sequence[Dict[str, Any]]]) -> None:
    """Queue one answer per page for whatever request comes next: each page but the last names the next page by
    ``x-next-page``, the last names none."""
    for number, items in enumerate(pages, start=FIRST_PAGE_NUMBER):
        next_page = str(number + 1) if number < len(pages) else LAST_PAGE
        fake.script_next(headers=((HEADER_NEXT_PAGE, next_page),), body=[dict(item) for item in items])


def printed(*, value: Any) -> str:
    """``value`` as ``print_json`` writes it."""
    return json.dumps(obj=value, indent=JSON_INDENT) + LINE_END


# --- AC-7.2: the source branch, the state, every page, one JSON list -------------------------------------------------


@dataclass(frozen=True)
class ListCase:
    """The options given after ``--source-branch``, the ``state`` they send, and the merge requests each page
    answers."""

    options: Tuple[str, ...]
    state: str
    pages: Tuple[Tuple[Dict[str, Any], ...], ...]


def two_pages(*, first_state: str, second_state: str) -> Tuple[Tuple[Dict[str, Any], ...], ...]:
    """One merge request on each of two pages."""
    return (
        (merge_request(iid=FIRST_IID, state=first_state),),
        (merge_request(iid=SECOND_IID, state=second_state),),
    )


LIST_CASES = (
    pytest.param(
        ListCase(options=(), state=DEFAULT_STATE, pages=two_pages(first_state=STATE_OPENED, second_state=STATE_OPENED)),
        id="no-state-sends-opened",
    ),
    *(
        pytest.param(
            ListCase(
                options=(OPTION_STATE, state), state=state, pages=two_pages(first_state=state, second_state=state)
            ),
            id=f"state-{state}",
        )
        for state in (STATE_OPENED, STATE_CLOSED, STATE_LOCKED, STATE_MERGED)
    ),
    pytest.param(
        ListCase(
            options=(OPTION_STATE, STATE_ALL),
            state=STATE_ALL,
            pages=two_pages(first_state=STATE_OPENED, second_state=STATE_MERGED),
        ),
        id="state-all",
    ),
    pytest.param(ListCase(options=(), state=DEFAULT_STATE, pages=((),)), id="no-merge-request"),
)


@pytest.mark.parametrize(argnames="case", argvalues=LIST_CASES)
def test_mr_list_filters_by_source_branch(
    case: ListCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-7.2 (D9): ``mr list --source-branch <branch>`` sends ``ai-coding#list-project-merge-requests`` with
    ``source_branch`` the branch, ``state`` the one given or ``opened`` without ``--state``, the transport's
    ``per_page`` and nothing else, reads every page the answers name, and prints one JSON list of every page's merge
    requests in page order; exit 0, also when none is answered."""
    queue_pages(fake=fake_gitlab, pages=case.pages)

    run = run_mr_list(fake=fake_gitlab, capsys=capsys, options=case.options)

    assert run.code == EXIT_OK, f"`mr list` exits {EXIT_OK}: {run.described()}"
    expected = tuple(
        expected_page(state=case.state, page=number) for number in range(FIRST_PAGE_NUMBER, len(case.pages) + 1)
    )
    assert run.sent == expected, (
        f"one GET per page, the query exactly source_branch, state and paging (D9): expected {list(expected)}; "
        f"{run.described()}"
    )
    merge_requests = [item for page in case.pages for item in page]
    assert run.out == printed(value=merge_requests), (
        f"one JSON list of every page's merge requests, as print_json writes it: {run.described()}"
    )


# --- D9: the usage block names the verb ------------------------------------------------------------------------------

#: A usage line of the entry script's docstring starts with this, after its indentation; ``mr list``'s matches the
#: pattern, the verb named whole.
USAGE_LINE_PREFIX = "python scripts/gitlab_wrapper.py "
MR_LIST_USAGE = re.compile(pattern=r"^python scripts/gitlab_wrapper\.py mr list(?![\w-])")
#: Each comment line under a usage line starts with it, after its indentation.
COMMENT_MARKER = "#"
#: What joins the lines of the entry, each stripped of its indentation and its ``#``, and replaces every run of white
#: space: a phrase wrapped onto the next line reads as one.
ENTRY_JOIN = " "
WHITE_SPACE = re.compile(pattern=r"\s+")
#: An option string named whole: no letter, digit, ``_`` or ``-`` on either side.
OPTION_EDGE_BEFORE = r"(?<![\w-])"
OPTION_EDGE_AFTER = r"(?![\w-])"


def subcommand_parser(*, parser: argparse.ArgumentParser, name: str) -> Optional[argparse.ArgumentParser]:
    """The parser of ``parser``'s subcommand ``name``; ``None`` when it has no such subcommand."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            chosen = action.choices.get(name)
            return chosen if isinstance(chosen, argparse.ArgumentParser) else None
    return None


def usage_entry(*, doc: str) -> str:
    """The ``mr list`` entry of the usage ``doc``: its one usage line and every line under it up to the next usage
    line or the blank line ending the list, each stripped of its indentation and its ``#``, joined with one space and
    every run of white space made one space."""
    lines = doc.splitlines()
    starts = [number for number, line in enumerate(lines) if MR_LIST_USAGE.match(string=line.strip()) is not None]
    assert len(starts) == 1, (
        f"the docstring of {fixtures.WRAPPER_FILE.name} holds {len(starts)} usage lines naming `mr list`, expected "
        "one (design.md D9: each entry script's usage block names its new verbs)"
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


def test_the_usage_block_names_mr_list() -> None:
    """D9, AC-7.2: the entry script's parser holds ``mr list``, one usage line of its docstring names it, and that
    entry names every option string of the verb's parser but ``-h`` and ``--help``."""
    wrapper = fixtures.load_wrapper(module_name=WRAPPER_MODULE)
    group = subcommand_parser(parser=wrapper.build_parser(), name=GROUP_NAME)
    assert group is not None, f"{fixtures.WRAPPER_FILE.name} has no `{GROUP_NAME}` group"
    verb = subcommand_parser(parser=group, name=VERB_NAME)
    assert verb is not None, f"the `{GROUP_NAME}` group of {fixtures.WRAPPER_FILE.name} has no `{VERB_NAME}` (D9)"
    doc = wrapper.__doc__
    assert doc, f"{fixtures.WRAPPER_FILE} has no module docstring"

    entry = usage_entry(doc=doc)

    options = [option for action in verb._actions for option in action.option_strings if option not in HELP_OPTIONS]
    assert OPTION_SOURCE_BRANCH in options and OPTION_STATE in options, (
        f"the `{GROUP_NAME} {VERB_NAME}` parser takes {OPTION_SOURCE_BRANCH} and {OPTION_STATE} (AC-7.2): {options}"
    )
    missing = [option for option in options if not names_option(text=entry, option=option)]
    assert not missing, (
        f"the `mr list` usage entry of {fixtures.WRAPPER_FILE.name} names every option of the verb (D9); missing "
        f"{missing}. The entry reads: {entry}"
    )


# --- Issue #187 (design.md D1, D3): `mr create`'s title, inline or in a file ------------------------------------------

CREATE_VERB = (GROUP_NAME, "create")
# The option strings of `mr create` (design.md D3), each this module's literal.
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_TITLE = "--title"
OPTION_TITLE_FILE = "--title-file"
METHOD_POST = "POST"
EXIT_USAGE = 2
# conventions.md "Responses": `201` with the new resource for a create.
CREATED = 201
# The body key `ai-coding#create-a-merge-request` takes beside the branches and the title (rest/ai-coding.md "Create
# a merge request").
FIELD_REMOVE_SOURCE_BRANCH = "remove_source_branch"
TEXT_ENCODING = "utf-8"
# The title holds every `"`, `'`, backtick, `$` and backslash of it; its file adds a byte-order mark and a CR LF end,
# which are not part of the file's text (design.md D1). The mark is built from its code point: this file stays ASCII.
BYTE_ORDER_MARK = chr(0xFEFF)
CR_LF = "\r\n"
QUOTED_MR_TITLE = 'Update the framework to "v2026.12.24": it\'s `$TAG` on C:\\main\\'
# The files a case writes in the project, the working directory, each named by a path relative to it (AC-2.6).
TITLE_FILE = "title.txt"
ABSENT_FILE = "absent.txt"  # never written
NOT_UTF8_FILE = "latin.txt"
# 0xE9 opens a three-byte sequence that the space cannot continue; 0xFF and 0xFE open none.
NOT_UTF8_BYTES = b"caf\xe9 \xff\xfe"
PROJECT_TEXT_FILES = (
    (TITLE_FILE, (BYTE_ORDER_MARK + QUOTED_MR_TITLE + CR_LF).encode(encoding=TEXT_ENCODING)),
    (NOT_UTF8_FILE, NOT_UTF8_BYTES),
)
# argparse's own words (docs.python.org/3.9/library/argparse.html, "Mutual exclusion" and "type"): today's
# `unrecognized arguments` and `the following arguments are required`, also exit 2, hold none of them.
NOT_ALLOWED_WITH = "argument {second}: not allowed with argument {first}"
ONE_OF_REQUIRED = re.compile(pattern=r"one of the arguments (?P<options>.+?) is required")
FILE_REFUSAL = "argument {option}:"


@dataclass(frozen=True)
class CreateRun:
    """One run of ``mr create``: its exit code, its output, and every request's method, URL and JSON body."""

    code: Any
    out: str
    err: str
    sent: Tuple[Tuple[str, str, Any], ...]

    def described(self) -> str:
        return f"exit {self.code}; stdout {self.out!r}; stderr {self.err!r}; requests {list(self.sent)}"


def json_body(*, request: Any) -> Any:
    """A recorded request's body decoded as JSON; ``None`` when it carried none."""
    return None if request.body is None else request.json()


def write_text_files(*, project: Path) -> None:
    """Every file of ``PROJECT_TEXT_FILES`` in ``project``, written as bytes so no line end is translated."""
    for name, data in PROJECT_TEXT_FILES:
        (project / name).write_bytes(data=data)


def run_mr_create(
    *, project: Path, fake: Any, capsys: pytest.CaptureFixture[str], title_options: Sequence[str]
) -> CreateRun:
    """``main(argv=["mr", "create", "--source", SOURCE_BRANCH, "--target", TARGET_BRANCH, *title_options])`` of a
    freshly loaded entry script, in ``project`` (the ``project`` fixture, the working directory), its text files
    written."""
    write_text_files(project=project)
    argv = [*CREATE_VERB, OPTION_SOURCE, SOURCE_BRANCH, OPTION_TARGET, TARGET_BRANCH, *title_options]
    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=argv)
    captured = capsys.readouterr()
    sent = tuple((request.method, request.url, json_body(request=request)) for request in fake.requests)
    return CreateRun(code=code, out=captured.out, err=captured.err, sent=sent)


def refused_mr_create(
    *, project: Path, fake: Any, capsys: pytest.CaptureFixture[str], title_options: Sequence[str]
) -> str:
    """Run ``mr create`` with ``title_options``; assert exit 2 and no request sent, and return standard error."""
    run = run_mr_create(project=project, fake=fake, capsys=capsys, title_options=title_options)
    assert run.code == EXIT_USAGE, f"`mr create` exits {EXIT_USAGE}: {run.described()}"
    assert run.sent == (), f"a usage error sends no request: {run.described()}"
    return run.err


TITLE_FORMS = (
    pytest.param((OPTION_TITLE, QUOTED_MR_TITLE), id="title-inline"),
    pytest.param((OPTION_TITLE_FILE, TITLE_FILE), id="title-file"),
)


@pytest.mark.parametrize(argnames="title_options", argvalues=TITLE_FORMS)
def test_mr_create_sends_the_title_inline_or_from_its_file(
    title_options: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1, UB-1 (design.md D1, D3): ``--title-file`` sends the text of the file, its byte-order mark and its CR LF
    end left out, where ``--title`` sends the value given; both forms send the one create and print its answer."""
    created = {**merge_request(iid=FIRST_IID, state=STATE_OPENED), FIELD_TITLE: QUOTED_MR_TITLE}
    fake_gitlab.script(method=METHOD_POST, url=MERGE_REQUESTS_URL, status=CREATED, body=created)

    run = run_mr_create(project=project, fake=fake_gitlab, capsys=capsys, title_options=title_options)

    assert run.code == EXIT_OK, f"`mr create` exits {EXIT_OK}: {run.described()}"
    body = {
        FIELD_SOURCE_BRANCH: SOURCE_BRANCH,
        FIELD_TARGET_BRANCH: TARGET_BRANCH,
        FIELD_TITLE: QUOTED_MR_TITLE,
        FIELD_REMOVE_SOURCE_BRANCH: True,
    }
    assert run.sent == ((METHOD_POST, MERGE_REQUESTS_URL, body),), (
        f"one create, the title exactly as written: {run.described()}"
    )
    assert run.out == printed(value=created), f"the created merge request, as print_json writes it: {run.described()}"


def test_mr_create_given_title_and_title_file_is_a_usage_error(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.4 (design.md D1): ``--title`` then ``--title-file`` naming a readable file: argparse refuses the second,
    naming both; exit 2, nothing sent."""
    err = refused_mr_create(
        project=project,
        fake=fake_gitlab,
        capsys=capsys,
        title_options=(OPTION_TITLE, QUOTED_MR_TITLE, OPTION_TITLE_FILE, TITLE_FILE),
    )
    expected = NOT_ALLOWED_WITH.format(second=OPTION_TITLE_FILE, first=OPTION_TITLE)
    assert expected in err, f"argparse refuses the pair with {expected!r}:\n{err}"


@pytest.mark.parametrize(
    argnames="path",
    argvalues=(pytest.param(ABSENT_FILE, id="missing"), pytest.param(NOT_UTF8_FILE, id="not-utf8")),
)
def test_mr_create_with_an_unreadable_title_file_is_a_usage_error_naming_the_option_and_the_path(
    path: str, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1, AC-3.2 (design.md D1): argparse refuses the file through the option's ``type``, exits 2 with standard
    error naming ``--title-file`` and the path, and nothing is sent."""
    err = refused_mr_create(project=project, fake=fake_gitlab, capsys=capsys, title_options=(OPTION_TITLE_FILE, path))
    assert FILE_REFUSAL.format(option=OPTION_TITLE_FILE) in err, f"the usage error names {OPTION_TITLE_FILE}:\n{err}"
    assert path in err, f"the usage error names the path {path!r}:\n{err}"


def test_mr_create_given_no_title_is_a_usage_error_naming_both_options(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5 (design.md D1, D3): the title is required as exactly one of ``--title`` and ``--title-file``; given
    neither, argparse exits 2 naming both, nothing sent."""
    err = refused_mr_create(project=project, fake=fake_gitlab, capsys=capsys, title_options=())
    match = ONE_OF_REQUIRED.search(string=err)
    assert match is not None, f"the usage error is argparse's 'one of the arguments ... is required':\n{err}"
    assert sorted(match.group("options").split()) == sorted((OPTION_TITLE, OPTION_TITLE_FILE)), (
        f"the usage error names {OPTION_TITLE} and {OPTION_TITLE_FILE}:\n{err}"
    )
