"""The Hypothesis properties of the ``call`` command's request bodies: its body members (issue #28 design D2, AC-1.3)
and its raw body (issue #46 design D1 and D2, AC-1.2); and of the message of its class refusal (issue #79 design D2,
AC-2.2).

``-F/--field NAME=JSON`` gives a body member whose value is the JSON text after the first ``=``, parsed by
``json.loads``. ``github_api.commands.call.json_member`` is that option's argparse ``type``; ``body_of`` joins the
members into the request body, one JSON object, or ``None`` when no member was given. The property: for a name drawn
from ``[a-z_][a-z0-9_]*`` and any JSON value, ``body_of(members=[json_member(text=f"{name}={json.dumps(obj=value)}")])``
is ``{name: value}``, and ``body_of(members=[])`` is ``None``.

``--input FILE`` gives the raw body: ``github_api.commands.call.read_input`` is that option's argparse ``type`` and
returns the file's bytes, which ``Transport.request_raw`` sends unchanged with the record's media type. The property:
for any bytes and each of ``application/octet-stream`` and ``text/plain``, the bytes written to a file in a
``tempfile.TemporaryDirectory`` come back from ``read_input(text=<the file's path>)``, and ``request_raw`` of them on
``https://api.github.com`` + ``/markdown/raw`` sends one request whose body is exactly those bytes and whose
``content-type`` is that media type. The fake host is ``src/payload/test/github_wrapper_fixtures.py``, loaded by path
as ``test_github_wrapper_contract.py`` loads it, and installed for each example in its own
``pytest.MonkeyPatch.context()``, with every socket connection refused, since Hypothesis refuses a function-scoped
fixture such as ``monkeypatch`` in the signature of a ``@given`` test.

``call actions/create-or-update-repo-secret`` writes a repository's secret, a record of the class issue #79 makes
``call`` refuse before any request, with a message that names the ID and fixed text only (design D2). The property:
for any texts drawn as its path values (``owner``, ``repo``, ``secret_name``) and its body values (``encrypted_value``,
``key_id``, each given with ``-f``), the call run through the product entry script's ``main`` without the test marker,
and the same call with fixed values (run once per process, since it depends on no drawn value), each exit 2 with no
request and an ERROR record holding the ID as ``json.dumps`` renders it, and the two calls log the same ERROR
messages. Each run builds its own temporary project
(``github_wrapper_fixtures.enter_project``, origin ``o/r``) in a ``tempfile.TemporaryDirectory`` under its own
``pytest.MonkeyPatch.context()``, against a fake host that answers the write's ``PUT`` with ``204``, so a wrapper
without the refusal sends it and exits 0. Its log records are collected by a handler on the root logger, since
Hypothesis refuses ``caplog`` in the signature of a ``@given`` test as it refuses ``monkeypatch``.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. It loads ``github_api`` from
``src/payload/scripts/``, put on ``sys.path`` by the ``scripts_on_path`` fixture as ``test_github_wrapper_coverage.py``
does. Each test takes that fixture through ``usefixtures``, not as an argument, because Hypothesis's
``function_scoped_fixture`` health check refuses a function-scoped fixture in the signature of a ``@given`` test. Each
test imports ``commands/call.py`` itself, so while the file is not written it fails on the assertion that names it.

Run: ``python scripts/run_tests.py test/test_github_api_call_properties.py``
"""

from __future__ import annotations

import functools
import importlib
import importlib.util
import json
import logging
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Tuple
from urllib.parse import quote

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
PACKAGE = "github_api"
COMMANDS = "commands"
CALL = "call"
CALL_MODULE = f"{PACKAGE}.{COMMANDS}.{CALL}"
CALL_FILE = SCRIPTS_DIR / PACKAGE / COMMANDS / f"{CALL}.py"

#: A body member name as AC-1.3's property draws it.
NAME_PATTERN = r"[a-z_][a-z0-9_]*"
NAMES = st.from_regex(regex=NAME_PATTERN, fullmatch=True)
#: Any JSON value: ``null``, a boolean, a number, a string, and arrays and objects of them (design § Correctness
#: Properties, AC-1.3). NaN and the infinities are not JSON, so ``json.dumps`` would write text no parser accepts.
JSON_VALUES: st.SearchStrategy[Any] = st.recursive(
    base=st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False, allow_infinity=False) | st.text(),
    extend=lambda inner: st.lists(elements=inner) | st.dictionaries(keys=st.text(), values=inner),
)


@pytest.fixture
def scripts_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The product scripts directory first on ``sys.path``, so ``github_api`` imports as the entry script imports it."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))


def _import_call_module() -> ModuleType:
    """``github_api.commands.call`` from the product scripts directory; while its file is not written, the calling test
    fails on this assertion, and a ``github_api`` imported from any other directory fails it too."""
    assert CALL_FILE.is_file(), f"{PACKAGE}/{COMMANDS}/{CALL}.py is not written: {CALL_FILE} does not exist"
    module = importlib.import_module(name=CALL_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == CALL_FILE.resolve(), f"{module.__name__} was imported from {loaded_from}, not {CALL_FILE}"
    return module


@pytest.mark.usefixtures("scripts_on_path")
# The first example imports ``commands/call.py`` and the modules it imports; a deadline would time that one-time cost
# against the later examples and report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(name=NAMES, value=JSON_VALUES)
def test_any_json_value_becomes_the_body_member(name: str, value: Any) -> None:
    """AC-1.3: a ``-F/--field`` member given as ``NAME=<the value as JSON>`` makes the body ``{name: value}``, and no
    member makes no body. The body also serializes as ``{name: value}`` does, since ``==`` alone holds ``1``, ``1.0``
    and ``true`` equal while JSON tells a number from a boolean."""
    call = _import_call_module()

    assert call.body_of(members=[]) is None

    expected = {name: value}
    body = call.body_of(members=[call.json_member(text=f"{name}={json.dumps(obj=value)}")])

    assert body == expected
    assert json.dumps(obj=body) == json.dumps(obj=expected)


# ---------------------------------------------------------------------------------------------------------------------
# Issue #46 AC-1.2 — the raw body: any bytes ``--input`` reads are sent as given
# ---------------------------------------------------------------------------------------------------------------------

FIXTURES_PATH = ROOT / "src" / "payload" / "test" / "github_wrapper_fixtures.py"
FIXTURES_MODULE = "github_wrapper_fixtures"
TRANSPORT = "transport"
TRANSPORT_MODULE = f"{PACKAGE}.{TRANSPORT}"
TRANSPORT_FILE = SCRIPTS_DIR / PACKAGE / f"{TRANSPORT}.py"
#: The request the property sends and the two media types it sends it as (design D2), as this module's own constants.
API_ROOT = "https://api.github.com"
MARKDOWN_RAW_PATH = "/markdown/raw"
CONTENT_TYPE_OCTET_STREAM = "application/octet-stream"
CONTENT_TYPE_TEXT = "text/plain"
RAW_MEDIA_TYPES = (CONTENT_TYPE_OCTET_STREAM, CONTENT_TYPE_TEXT)
RAW_MEDIA_TYPE_IDS = ("octet-stream", "text-plain")
INPUT_FILE_NAME = "body"
#: The fake host's answer to the request: rendered HTML, which the property does not judge.
RENDERED_HTML = b"<p>rendered</p>\n"
MEDIA_TYPE_HTML = "text/html; charset=utf-8"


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


def _import_transport_module() -> ModuleType:
    """``github_api.transport`` from the product scripts directory; one imported from any other directory fails the
    calling test on this assertion."""
    module = importlib.import_module(name=TRANSPORT_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == TRANSPORT_FILE.resolve(), f"{module.__name__} was imported from {loaded_from}"
    return module


@pytest.mark.usefixtures("scripts_on_path")
@pytest.mark.parametrize(argnames="media_type", argvalues=RAW_MEDIA_TYPES, ids=RAW_MEDIA_TYPE_IDS)
# As for the property above: the first example's imports would count against a deadline as unreliable timing.
@settings(deadline=None)
@given(body=st.binary())
def test_any_bytes_are_sent_as_given(media_type: str, body: bytes) -> None:
    """Issue #46 AC-1.2: any bytes, written to a file, come back from ``read_input(text=<the file's path>)`` as they
    are, and ``Transport.request_raw`` of them as ``media_type`` sends one request whose body is exactly those bytes,
    none added, removed, re-encoded or reordered, and whose ``content-type`` is ``media_type``."""
    call = _import_call_module()
    transport = _import_transport_module()

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / INPUT_FILE_NAME
        path.write_bytes(data=body)
        read = call.read_input(text=str(path))

    assert read == body, "read_input did not return the file's bytes"

    with pytest.MonkeyPatch.context() as patch:
        fx.refuse_connections(monkeypatch=patch)
        host = fx.FakeGitHub()
        answer = fx.Reply(body=RENDERED_HTML, headers={fx.HEADER_CONTENT_TYPE: MEDIA_TYPE_HTML})
        host.route(method=fx.METHOD_POST, url=MARKDOWN_RAW_PATH, replies=(answer,))
        host.install(monkeypatch=patch)
        transport.Transport(token=fx.FIXTURE_TOKEN).request_raw(
            method=fx.METHOD_POST, root=API_ROOT, path=MARKDOWN_RAW_PATH, data=read, content_type=media_type
        )

    host.assert_every_request_routed()
    assert len(host.requests) == 1, f"{len(host.requests)} requests: {host.urls()}"
    sent = host.requests[0]
    assert sent.url == f"{API_ROOT}{MARKDOWN_RAW_PATH}"
    assert sent.body == body, "the request's body is not the bytes given"
    assert sent.header(name=fx.HEADER_CONTENT_TYPE) == media_type


# ---------------------------------------------------------------------------------------------------------------------
# Issue #79 AC-2.2 — the class refusal logs the same message whatever values the call gives
# ---------------------------------------------------------------------------------------------------------------------

ENTRY_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
ENTRY_MODULE = "github_wrapper_call_properties"
ATTRIBUTE_MAIN = "main"
CMD_CALL = "call"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
ASSIGNMENT_SEPARATOR = "="
#: The test marker (issue #10 design D2), removed for every run: its exception must not let the call through.
MARKER_OPTION = "sff_test_marker"
#: ``EXIT_REFUSED``: a refusal decided before any request is sent.
EXIT_REFUSED = 2
#: The record the property calls, a whole record of the class (issue #79 AC-1.1), written as a literal.
OP_ACTIONS_REPO_WRITE = "actions/create-or-update-repo-secret"
#: Its path template, path parameters and body members, as ``rest/actions.md`` documents them, in argv order.
WRITE_PATH_TEMPLATE = "/repos/{owner}/{repo}/actions/secrets/{secret_name}"
WRITE_PATH_NAMES: Tuple[str, ...] = ("owner", "repo", "secret_name")
WRITE_BODY_NAMES: Tuple[str, ...] = ("encrypted_value", "key_id")
#: The values of the call each drawn call is compared with: the fixture origin's ``o/r``, and a value for the rest.
FIXED_WRITE_VALUES: Mapping[str, str] = dict(
    zip(WRITE_PATH_NAMES + WRITE_BODY_NAMES, ("o", "r", "DEPLOY_TOKEN", "c2VhbGVk", "568250167242549743"))
)
#: ``registry.expand`` percent-encodes a path value with nothing safe.
PATH_SAFE = ""


@dataclass(frozen=True)
class WriteRun:
    """One run of the write through the entry script's ``main``: its exit code, each request the fake host received
    (method and URL), and the message of each ERROR record."""

    exit_code: int
    requests: Tuple[str, ...]
    errors: Tuple[str, ...]


class RecordCollector(logging.Handler):
    """A handler that keeps every record it is handed, at every level."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.records: List[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        """Keep ``record``."""
        self.records.append(record)


def _write_argv(*, values: Mapping[str, str]) -> List[str]:
    """``call actions/create-or-update-repo-secret`` with ``--path`` for each path parameter and ``-f`` for each body
    member, each given its value of ``values``."""
    path = [
        argument
        for name in WRITE_PATH_NAMES
        for argument in (OPTION_PATH, f"{name}{ASSIGNMENT_SEPARATOR}{values[name]}")
    ]
    body = [
        argument
        for name in WRITE_BODY_NAMES
        for argument in (OPTION_RAW_FIELD, f"{name}{ASSIGNMENT_SEPARATOR}{values[name]}")
    ]
    return [CMD_CALL, OP_ACTIONS_REPO_WRITE, *path, *body]


def _write_path(*, values: Mapping[str, str]) -> str:
    """The path the write is sent to when nothing refuses it: the template with each path value percent-encoded."""
    encoded: Dict[str, str] = {name: quote(string=values[name], safe=PATH_SAFE) for name in WRITE_PATH_NAMES}
    return WRITE_PATH_TEMPLATE.format(**encoded)


def _exit_code(*, wrapper: ModuleType, argv: List[str]) -> int:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    main = getattr(wrapper, ATTRIBUTE_MAIN, None)
    assert callable(main), f"{ENTRY_SCRIPT} defines no {ATTRIBUTE_MAIN}"
    try:
        result = main(argv=argv)
    except SystemExit as exc:
        return int(fx.exit_code_of(exc=exc))
    assert isinstance(result, int), f"main(argv={argv!r}) returned {result!r}, not an exit code"
    return result


def _run_write(*, values: Mapping[str, str]) -> WriteRun:
    """Run the write with ``values`` through a freshly loaded entry script's ``main``, the test marker removed, in a
    temporary project holding the fixture credential and the origin ``o/r``, against a fake host that answers its
    ``PUT`` with ``204``; every socket connection is refused, and the root logger's records are collected."""
    collector = RecordCollector()
    root_logger = logging.getLogger()
    with tempfile.TemporaryDirectory() as directory, pytest.MonkeyPatch.context() as patch:
        fx.refuse_connections(monkeypatch=patch)
        patch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)
        answer = fx.StaticRouteSpec(
            method=fx.METHOD_PUT, url=_write_path(values=values), replies=(fx.Reply(status=fx.NO_CONTENT),)
        )
        host = fx.enter_project(project=fx.Project(), root=Path(directory), monkeypatch=patch, routes=(answer,))
        wrapper = fx.load_script(path=ENTRY_SCRIPT, name=ENTRY_MODULE, monkeypatch=patch)
        root_logger.addHandler(hdlr=collector)
        try:
            exit_code = _exit_code(wrapper=wrapper, argv=_write_argv(values=values))
        finally:
            root_logger.removeHandler(hdlr=collector)
    return WriteRun(
        exit_code=exit_code,
        requests=tuple(f"{request.method} {request.url}" for request in host.requests),
        errors=tuple(record.getMessage() for record in collector.records if record.levelno == logging.ERROR),
    )


@functools.lru_cache(maxsize=1)
def _fixed_write() -> WriteRun:
    """The write with ``FIXED_WRITE_VALUES``, run once per process: it depends on no drawn value, and each run of the
    entry script costs a temporary project and a fresh load."""
    return _run_write(values=FIXED_WRITE_VALUES)


@pytest.mark.usefixtures("scripts_on_path")
# Each example loads the entry script and runs the call; a deadline would time that against the examples.
@settings(deadline=None)
@given(owner=st.text(), repo=st.text(), secret_name=st.text(), encrypted_value=st.text(), key_id=st.text())
def test_the_class_refusal_logs_no_value(
    owner: str, repo: str, secret_name: str, encrypted_value: str, key_id: str
) -> None:
    """Issue #79 AC-2.2: for any path values and body values, ``call actions/create-or-update-repo-secret`` exits 2
    with no request and an ERROR record holding the ID as ``json.dumps`` renders it, as does the same call with fixed
    values (``_fixed_write``), and the two calls log the same ERROR messages: the refusal's message depends on no
    value given."""
    drawn_values = dict(zip(WRITE_PATH_NAMES + WRITE_BODY_NAMES, (owner, repo, secret_name, encrypted_value, key_id)))

    drawn = _run_write(values=drawn_values)
    fixed = _fixed_write()

    rendered = json.dumps(obj=OP_ACTIONS_REPO_WRITE)
    for label, run in (("drawn", drawn), ("fixed", fixed)):
        outcome = (
            f"the {label} call exited {run.exit_code}; sent {list(run.requests)}; ERROR records {list(run.errors)}"
        )
        assert run.exit_code == EXIT_REFUSED, outcome
        assert run.requests == (), outcome
        assert any(rendered in message for message in run.errors), outcome
    assert drawn.errors == fixed.errors, (
        f"the refusal's ERROR messages differ: drawn {list(drawn.errors)}, fixed {list(fixed.errors)}"
    )
