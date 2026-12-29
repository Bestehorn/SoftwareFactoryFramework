"""Tests of the GitHub wrapper's ``label create`` through the product entry script's ``main`` (issue #93 AC-7.3, the
GitHub half; design.md D9: ``github_api/commands/label.py``, a ``label`` group, the spelling GitLab already has).

Installed from ``src/payload/test/test_github_api_label.py`` to ``test/test_github_api_label.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Each row of ``CREATE_CASES`` runs ``label create --name
framework-update --color 0e8a16 --description …`` through the entry script's ``main(argv=...)``, freshly loaded by path
(``github_wrapper_fixtures.load_script``), in the fixture project (``enter_project``: the fixture token, an ``origin``
naming ``o/r``) against the fake GitHub host, which answers ``issues/create-label`` (``POST /repos/o/r/labels``) and
``issues/get-label`` (``GET /repos/o/r/labels/framework-update``) with the row's replies. A row is judged on its exit
code; its standard output exactly (the label as ``_common.print_json`` writes it, or nothing); every request the host
received, in order, as ``github_wrapper_fixtures.NonGetRequest`` compares it (method, path, decoded query, JSON body);
the log records that must name the create's error; and every request routed (``assert_every_request_routed``):

- a label that is absent: the create answers ``201`` with it; exit 0 printing that answer, one request;
- a label that exists: the create answers GitHub's ``422`` "Validation Failed" ``already_exists`` (rest/issues.md
  "Create a label"; the answer ``claim._names_taken`` reads), the read answers the label; exit 0 printing the label as
  read, the create then the read;
- a create refused (``403``) while no such label exists (the read answers ``404``): the create's error, exit 1, nothing
  on standard output, a log record naming the create's message.

Every row also holds the route it does not expect, so a request too many fails on the request list, not on an unrouted
request. The usage test reads the entry script's parser and docstring: the parser holds the ``label`` group with
``create``, and a usage line names ``label create`` with AC-7.3's ``--name``, ``--color`` and ``--description``.

Every expected value is this module's own literal. While the verb is not written, argparse refuses ``label create``
with exit 2, so every row fails on its exit code, and the usage test on its assertion that the parser holds a
``label`` group. No test opens a connection.

The file options (issue #187 AC-2.1, AC-2.4, AC-2.5; its design D2, D9). ``FILE_CASES`` run ``label create`` with
``--name-file`` and ``--description-file`` naming files of the fixture project, relative to its root (the working
directory): the name file holds a byte-order mark, the name and a CR LF end, the description file a description holding
``"``, ``'``, a backtick, ``$`` and a backslash, then an LF end. Each row exits 0, prints the created label and sends
the one create, its ``name`` and ``description`` the text of the file, exactly what the inline option sends with that
text. ``REFUSAL_CASES`` give an inline option with its file option, and neither of the required ``--name`` pair: each
exits 2 with argparse's own error line (``not allowed with``, ``one of the arguments``) naming both options of the
pair, prints nothing and sends nothing; the two files exist, so no row is refused for its file. The usage test reads
the ``label create`` parser and its usage entry: the parser holds both file options and the entry names every option
of the parser. While the file options are not written, argparse refuses them as unrecognized arguments (or ``--name``
as required) with exit 2, so the ``FILE_CASES`` rows fail on their exit code, the ``REFUSAL_CASES`` rows on their
assertion that standard error holds argparse's error line, and the usage test on its assertion that the parser holds
the file options.

Run: ``python scripts/run_tests.py test/test_github_api_label.py`` (no network).
"""

from __future__ import annotations

import argparse
import importlib.util
import logging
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

# The verb (D9) and its options (AC-7.3).
GROUP_LABEL = "label"
VERB_CREATE = "create"
CREATE = (GROUP_LABEL, VERB_CREATE)
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_DESCRIPTION = "--description"
USAGE_OPTIONS = (OPTION_NAME, OPTION_COLOR, OPTION_DESCRIPTION)

# The label the rows create (design D8's ``framework-update``), its colour in the form ``issues/create-label`` takes it
# (hexadecimal, no leading ``#``), and the colour and description of the label an earlier run left.
LABEL_NAME = "framework-update"
LABEL_COLOR = "0e8a16"
LABEL_DESCRIPTION = "An open issue that applies a framework release"
EXISTING_COLOR = "1d76db"
EXISTING_DESCRIPTION = "Created by an earlier update step"
LABEL_ID = 7401
FIELD_DEFAULT = "default"
LABEL_PATH = f"{fx.LABELS_PATH}/{LABEL_NAME}"
ARGV = (*CREATE, OPTION_NAME, LABEL_NAME, OPTION_COLOR, LABEL_COLOR, OPTION_DESCRIPTION, LABEL_DESCRIPTION)
#: The message of the create's refusal, ``github_wrapper_fixtures.CREATE_REFUSED``, which the entry script logs with the
#: error's details; the read's ``404`` says "Label does not exist".
CREATE_REFUSED_MESSAGE = "Resource not accessible by personal access token"
EXCERPT = 600


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


def label_entry(*, color: str, description: str) -> Dict[str, Any]:
    """The label ``LABEL_NAME`` as ``issues/create-label`` and ``issues/get-label`` answer it, cut to a few fields."""
    return {
        fx.FIELD_ID: LABEL_ID,
        fx.FIELD_URL: f"{fx.API_ORIGIN}{LABEL_PATH}",
        fx.FIELD_NAME: LABEL_NAME,
        fx.FIELD_COLOR: color,
        fx.FIELD_DESCRIPTION: description,
        FIELD_DEFAULT: False,
    }


CREATED_LABEL = label_entry(color=LABEL_COLOR, description=LABEL_DESCRIPTION)
EXISTING_LABEL = label_entry(color=EXISTING_COLOR, description=EXISTING_DESCRIPTION)
CREATE_SENT = fx.NonGetRequest(
    method=fx.METHOD_POST,
    path=fx.LABELS_PATH,
    body={fx.FIELD_NAME: LABEL_NAME, fx.FIELD_COLOR: LABEL_COLOR, fx.FIELD_DESCRIPTION: LABEL_DESCRIPTION},
)
READ_SENT = fx.NonGetRequest(method=fx.METHOD_GET, path=LABEL_PATH)


# ---------------------------------------------------------------------------------------------------------------------
# The rows
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CreateCase:
    """One row: ``ARGV`` against a host whose create answers ``create_reply`` and whose read answers ``read_reply``;
    it exits ``exit_code``, prints ``printed`` (``None``: nothing), sends exactly ``sent``, in order, and logs a record
    holding each of ``logged``."""

    name: str
    create_reply: Any
    read_reply: Any
    exit_code: int
    printed: Optional[Mapping[str, Any]]
    sent: Tuple[Any, ...]
    logged: Tuple[str, ...] = ()

    @property
    def stdout(self) -> str:
        """The standard output expected: the label as ``print_json`` writes it, or nothing."""
        return "" if self.printed is None else str(fx.printed_json(value=self.printed))

    def routes(self) -> Tuple[Any, ...]:
        """The create's route and the read's, each answering with this row's reply."""
        return (
            fx.StaticRouteSpec(method=fx.METHOD_POST, url=fx.LABELS_PATH, replies=(self.create_reply,)),
            fx.StaticRouteSpec(method=fx.METHOD_GET, url=LABEL_PATH, replies=(self.read_reply,)),
        )


def case_name(case: CreateCase) -> str:
    """The test id of a row."""
    return case.name


CREATE_CASES: Tuple[CreateCase, ...] = (
    CreateCase(
        name="exit-0/an-absent-label-is-created-and-printed",
        create_reply=fx.Reply(status=fx.CREATED, body=CREATED_LABEL),
        read_reply=fx.Reply(body=CREATED_LABEL),
        exit_code=fx.EXIT_OK,
        printed=CREATED_LABEL,
        sent=(CREATE_SENT,),
    ),
    CreateCase(
        name="exit-0/an-existing-label-is-read-back-and-printed",
        create_reply=fx.LABEL_ALREADY_EXISTS,
        read_reply=fx.Reply(body=EXISTING_LABEL),
        exit_code=fx.EXIT_OK,
        printed=EXISTING_LABEL,
        sent=(CREATE_SENT, READ_SENT),
    ),
    CreateCase(
        name="exit-1/a-refused-create-of-an-absent-label-fails-with-its-error",
        create_reply=fx.CREATE_REFUSED,
        read_reply=fx.LABEL_MISSING,
        exit_code=fx.EXIT_API_ERROR,
        printed=None,
        sent=(CREATE_SENT, READ_SENT),
        logged=(CREATE_REFUSED_MESSAGE,),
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
    project: Any = fx.PROJECT,
) -> Ran:
    """Run ``argv`` through the product entry script's ``main(argv=...)`` in ``project`` (the fixture project unless
    given) under ``root``, against a fresh fake host holding ``routes``; a ``SystemExit`` gives its code."""
    host = fx.enter_project(project=project, root=root, monkeypatch=monkeypatch, routes=routes)
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    try:
        exit_code = wrapper.main(argv=list(argv))
    except SystemExit as exc:
        exit_code = fx.exit_code_of(exc=exc)
    captured = capsys.readouterr()
    return Ran(exit_code=int(exit_code), stdout=str(captured.out), stderr=str(captured.err), host=host)


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="case", argvalues=CREATE_CASES, ids=case_name)
def test_label_create_existing_is_success(
    case: CreateCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.3 (D9): ``label create`` sends ``issues/create-label`` with ``name``, ``color`` and ``description``; on an
    error answer it reads ``issues/get-label``: present, it exits 0 printing the label as read; absent, it fails with
    the create's error, exit 1, nothing printed. A create that succeeds prints its answer and reads nothing."""
    caplog.set_level(level=logging.DEBUG)
    ran = run_main(argv=ARGV, routes=case.routes(), root=tmp_path, monkeypatch=monkeypatch, capsys=capsys)
    assert ran.exit_code == case.exit_code, (
        f"{case.name}: exit {ran.exit_code}, not {case.exit_code}; stdout {ran.stdout[:EXCERPT]!r}; "
        f"stderr {ran.stderr[:EXCERPT]!r}"
    )
    assert ran.stdout == case.stdout, f"{case.name}: the standard output is {ran.stdout[:EXCERPT]!r}"
    sent = [fx.NonGetRequest.of(request=request) for request in ran.requests]
    assert sent == list(case.sent), f"{case.name}: the requests sent were {ran.host.urls()}"
    messages = [record.getMessage() for record in caplog.records]
    unlogged = [text for text in case.logged if not any(text in message for message in messages)]
    assert unlogged == [], f"{case.name}: no log record names {unlogged}: {messages}"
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


def test_the_usage_block_names_label_create(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-7.3 (D9): the entry script's parser holds the ``label`` group with ``create``, and its docstring a usage line
    naming ``label create`` whose entry names ``--name``, ``--color`` and ``--description``."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    group = _subcommands(parser=wrapper._build_parser()).get(GROUP_LABEL)
    assert group is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{GROUP_LABEL}` group"
    verb = _subcommands(parser=group).get(VERB_CREATE)
    assert verb is not None, f"the `{GROUP_LABEL}` group of {fx.PRODUCT_SCRIPT} has no `{VERB_CREATE}` verb"
    entries = _usage_entries(usage=usage, words=CREATE)
    assert entries, f"no usage line of {fx.PRODUCT_SCRIPT} names `{GROUP_LABEL} {VERB_CREATE}`"
    unnamed = [option for entry in entries for option in USAGE_OPTIONS if not _names_option(text=entry, option=option)]
    assert unnamed == [], f"the `{GROUP_LABEL} {VERB_CREATE}` usage entry does not name {unnamed}:\n{LF.join(entries)}"


# ---------------------------------------------------------------------------------------------------------------------
# The file options (issue #187 AC-2.1, AC-2.4, AC-2.5; its design D2, D9)
# ---------------------------------------------------------------------------------------------------------------------

OPTION_NAME_FILE = "--name-file"
OPTION_DESCRIPTION_FILE = "--description-file"
FILE_OPTIONS = (OPTION_NAME_FILE, OPTION_DESCRIPTION_FILE)
HELP_OPTIONS = ("-h", "--help")

#: argparse's own words for a mutually exclusive pair given twice, and for a required pair given neither.
ARGPARSE_NOT_ALLOWED_WITH = "not allowed with"
ARGPARSE_ONE_OF_THE_ARGUMENTS = "one of the arguments"

#: The files the rows name, relative to the project root, which is the working directory.
NAME_FILE = "label-name.txt"
DESCRIPTION_FILE = "label-description.txt"
BYTE_ORDER_MARK = "\ufeff"
CRLF = "\r\n"
#: A description holding ``"``, ``'``, a backtick, ``$`` and a backslash: the characters a shell changes in argv.
QUOTED_DESCRIPTION = 'Applies a "framework" release: the `update` step\'s $HOME and C:\\tmp stay as written'
#: Each file's bytes as text: a byte-order mark and one final line end, which the text of the file drops.
NAME_FILE_TEXT = BYTE_ORDER_MARK + LABEL_NAME + CRLF
DESCRIPTION_FILE_TEXT = QUOTED_DESCRIPTION + LF
NAME_FILE_ENTRY = (NAME_FILE, NAME_FILE_TEXT)
DESCRIPTION_FILE_ENTRY = (DESCRIPTION_FILE, DESCRIPTION_FILE_TEXT)

# The argv of each option a row gives.
NAME_INLINE = (OPTION_NAME, LABEL_NAME)
NAME_FROM_FILE = (OPTION_NAME_FILE, NAME_FILE)
COLOR_GIVEN = (OPTION_COLOR, LABEL_COLOR)
DESCRIPTION_INLINE = (OPTION_DESCRIPTION, LABEL_DESCRIPTION)
DESCRIPTION_FROM_FILE = (OPTION_DESCRIPTION_FILE, DESCRIPTION_FILE)

QUOTED_LABEL = label_entry(color=LABEL_COLOR, description=QUOTED_DESCRIPTION)
#: The create ``label create --name framework-update --color 0e8a16 --description <QUOTED_DESCRIPTION>`` sends.
QUOTED_CREATE_SENT = fx.NonGetRequest(
    method=fx.METHOD_POST,
    path=fx.LABELS_PATH,
    body={fx.FIELD_NAME: LABEL_NAME, fx.FIELD_COLOR: LABEL_COLOR, fx.FIELD_DESCRIPTION: QUOTED_DESCRIPTION},
)


def label_routes(*, created: Mapping[str, Any]) -> Tuple[Any, ...]:
    """The create's route answering ``201`` with ``created``, and the read's answering it, which no row expects: a
    request too many fails on the request list, not on an unrouted request."""
    return (
        fx.StaticRouteSpec(
            method=fx.METHOD_POST, url=fx.LABELS_PATH, replies=(fx.Reply(status=fx.CREATED, body=created),)
        ),
        fx.StaticRouteSpec(method=fx.METHOD_GET, url=LABEL_PATH, replies=(fx.Reply(body=created),)),
    )


@dataclass(frozen=True)
class FileCase:
    """One row: ``label create`` given ``argv`` after its verb, in the fixture project holding ``files``, against a
    host whose create answers ``created``; it exits 0, prints ``created`` and sends ``sent`` alone."""

    name: str
    argv: Tuple[str, ...]
    files: Tuple[Tuple[str, str], ...]
    created: Mapping[str, Any]
    sent: Any


def file_case_name(case: FileCase) -> str:
    """The test id of a file row."""
    return case.name


FILE_CASES: Tuple[FileCase, ...] = (
    FileCase(
        name="exit-0/name-file-sends-the-text-of-the-file-as-the-name",
        argv=(*NAME_FROM_FILE, *COLOR_GIVEN, *DESCRIPTION_INLINE),
        files=(NAME_FILE_ENTRY,),
        created=CREATED_LABEL,
        sent=CREATE_SENT,
    ),
    FileCase(
        name="exit-0/description-file-sends-the-text-of-the-file-as-the-description",
        argv=(*NAME_INLINE, *COLOR_GIVEN, *DESCRIPTION_FROM_FILE),
        files=(DESCRIPTION_FILE_ENTRY,),
        created=QUOTED_LABEL,
        sent=QUOTED_CREATE_SENT,
    ),
    FileCase(
        name="exit-0/both-file-options-send-the-text-of-each-file",
        argv=(*NAME_FROM_FILE, *COLOR_GIVEN, *DESCRIPTION_FROM_FILE),
        files=(NAME_FILE_ENTRY, DESCRIPTION_FILE_ENTRY),
        created=QUOTED_LABEL,
        sent=QUOTED_CREATE_SENT,
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=FILE_CASES, ids=file_case_name)
def test_label_create_file_options_send_the_text_of_the_file(
    case: FileCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #187 AC-2.1 (design D2): ``--name-file`` and ``--description-file`` send the text of their file where
    ``--name`` and ``--description`` send theirs: one create, its ``name`` and ``description`` the file's text with
    the byte-order mark and the final line end dropped and every quote, backtick, ``$`` and backslash kept; the created
    label printed, exit 0."""
    ran = run_main(
        argv=(*CREATE, *case.argv),
        routes=label_routes(created=case.created),
        root=tmp_path,
        monkeypatch=monkeypatch,
        capsys=capsys,
        project=fx.Project(files=case.files),
    )
    assert ran.exit_code == fx.EXIT_OK, (
        f"{case.name}: exit {ran.exit_code}, not {fx.EXIT_OK}; stdout {ran.stdout[:EXCERPT]!r}; "
        f"stderr {ran.stderr[:EXCERPT]!r}"
    )
    assert ran.stdout == str(fx.printed_json(value=case.created)), (
        f"{case.name}: the standard output is {ran.stdout[:EXCERPT]!r}"
    )
    sent = [fx.NonGetRequest.of(request=request) for request in ran.requests]
    assert sent == [case.sent], f"{case.name}: the requests sent were {sent}"
    ran.host.assert_every_request_routed()


@dataclass(frozen=True)
class RefusalCase:
    """One refusal row: ``label create`` given ``argv`` after its verb, in the fixture project holding both files,
    against a host that answers the create; it exits 2 with an argparse error line holding ``words`` and naming each
    of ``options``, prints nothing on standard output and sends nothing."""

    name: str
    argv: Tuple[str, ...]
    words: str
    options: Tuple[str, str]


def refusal_case_name(case: RefusalCase) -> str:
    """The test id of a refusal row."""
    return case.name


REFUSAL_CASES: Tuple[RefusalCase, ...] = (
    RefusalCase(
        name="exit-2/name-and-name-file-both-given",
        argv=(*NAME_INLINE, *NAME_FROM_FILE, *COLOR_GIVEN),
        words=ARGPARSE_NOT_ALLOWED_WITH,
        options=(OPTION_NAME, OPTION_NAME_FILE),
    ),
    RefusalCase(
        name="exit-2/description-and-description-file-both-given",
        argv=(*NAME_INLINE, *COLOR_GIVEN, *DESCRIPTION_INLINE, *DESCRIPTION_FROM_FILE),
        words=ARGPARSE_NOT_ALLOWED_WITH,
        options=(OPTION_DESCRIPTION, OPTION_DESCRIPTION_FILE),
    ),
    RefusalCase(
        name="exit-2/neither-name-nor-name-file-given",
        argv=(*COLOR_GIVEN, *DESCRIPTION_INLINE),
        words=ARGPARSE_ONE_OF_THE_ARGUMENTS,
        options=(OPTION_NAME, OPTION_NAME_FILE),
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=REFUSAL_CASES, ids=refusal_case_name)
def test_label_create_refuses_a_pair_given_twice_or_not_at_all(
    case: RefusalCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Issue #187 AC-2.4, AC-2.5 (design D1, D2): an inline option given with its file option, and neither of the
    required ``--name`` pair, are argparse's usage error: exit 2, an error line naming both options, nothing printed
    and no request sent."""
    ran = run_main(
        argv=(*CREATE, *case.argv),
        routes=label_routes(created=CREATED_LABEL),
        root=tmp_path,
        monkeypatch=monkeypatch,
        capsys=capsys,
        project=fx.Project(files=(NAME_FILE_ENTRY, DESCRIPTION_FILE_ENTRY)),
    )
    assert ran.exit_code == fx.EXIT_REFUSED, (
        f"{case.name}: exit {ran.exit_code}, not {fx.EXIT_REFUSED}; stderr {ran.stderr[:EXCERPT]!r}"
    )
    errors = [line for line in ran.stderr.splitlines() if case.words in line]
    assert errors, f"{case.name}: no line of standard error says {case.words!r}: {ran.stderr[:EXCERPT]!r}"
    unnamed = [option for option in case.options if not _names_option(text=errors[0], option=option)]
    assert unnamed == [], f"{case.name}: the error line does not name {unnamed}: {errors[0]!r}"
    assert ran.stdout == "", f"{case.name}: the standard output is {ran.stdout[:EXCERPT]!r}"
    assert ran.requests == (), f"{case.name}: a usage error sent {ran.host.urls()}"


def test_the_usage_block_names_the_label_file_options(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #187 AC-2.1 (design D2, D9): the ``label create`` parser holds ``--name-file`` and
    ``--description-file``, and the ``label create`` usage entry of the entry script's docstring names every option of
    that parser but ``-h`` and ``--help``."""
    wrapper = fx.load_script(path=fx.PRODUCT_SCRIPT, name=fx.PRODUCT_MODULE, monkeypatch=monkeypatch)
    usage = wrapper.__doc__
    assert isinstance(usage, str), f"{fx.PRODUCT_SCRIPT} has no module docstring"
    group = _subcommands(parser=wrapper._build_parser()).get(GROUP_LABEL)
    assert group is not None, f"{fx.PRODUCT_SCRIPT}'s parser has no `{GROUP_LABEL}` group"
    verb = _subcommands(parser=group).get(VERB_CREATE)
    assert verb is not None, f"the `{GROUP_LABEL}` group of {fx.PRODUCT_SCRIPT} has no `{VERB_CREATE}` verb"
    options = [option for action in verb._actions for option in action.option_strings if option not in HELP_OPTIONS]
    absent = [option for option in FILE_OPTIONS if option not in options]
    assert absent == [], f"the `{GROUP_LABEL} {VERB_CREATE}` parser takes no {absent}; it takes {options}"
    entries = _usage_entries(usage=usage, words=CREATE)
    assert entries, f"no usage line of {fx.PRODUCT_SCRIPT} names `{GROUP_LABEL} {VERB_CREATE}`"
    unnamed = [option for entry in entries for option in options if not _names_option(text=entry, option=option)]
    assert unnamed == [], f"the `{GROUP_LABEL} {VERB_CREATE}` usage entry does not name {unnamed}:\n{LF.join(entries)}"
