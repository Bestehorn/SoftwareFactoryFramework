"""The Hypothesis properties of the GitLab ``call`` command: its ``-F/--field`` attributes (H of issue #41's design,
AC-1.3), and its refusal of a destructive call, which names no value (issue #79 AC-2.2).

``-F/--field NAME=JSON`` gives an attribute whose value is the JSON text after the first ``=``, parsed by
``json.loads``. ``gitlab_api.commands.call.json_member`` is that option's argparse ``type`` and returns
``(name, value)`` (design.md D2); ``gitlab_api.registry.encode`` places a BODY attribute of a JSON record natively in
``EncodedRequest.json_body`` (#13 AC-2.3). The property, for a name drawn from ``[a-z_][a-z0-9_]*`` and a value drawn
from the domain of one ``Kind`` (design.md "Correctness Properties", AC-1.3, its ``kind_values``):

- ``json_member(text=f"{name}={json.dumps(obj=value)}") == (name, value)``;
- ``registry.encode`` on a JSON record whose one BODY ``Param`` has that ``Kind``, given the value, has
  ``json_body == {name: value}``.

Each half also compares the JSON text of the two sides, since ``==`` alone holds ``1``, ``1.0`` and ``true`` equal
while JSON tells a number from a boolean. ``FILE`` is not in the domain (its value is a path, given by ``--file``), and
neither is a top-level ``null``, which ``encode`` does not send (requirements.md Residuals).

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1); the shipped suite under ``src/payload/test/`` stays pytest-only. It loads ``gitlab_api`` from
``src/payload/scripts/``, put on ``sys.path`` by the ``scripts_on_path`` fixture, as
``test/test_github_api_call_properties.py`` does for ``github_api``. The test takes that fixture through
``usefixtures``, not as an argument, because Hypothesis's ``function_scoped_fixture`` health check refuses a
function-scoped fixture in the signature of a ``@given`` test. The test imports ``commands/call.py`` itself, after
asserting its file exists, so while the file is not written it fails on the assertion that names it.

Issue #79's AC-2.2 (``.claude/specs/issue-79-call-destructive-gate/`` design.md "Correctness Properties"): for any
texts ``st.text()`` draws as the values of a call of the class — the path values ``id`` and ``issue_iid`` and the body
value of ``plan#update-an-issue -f labels=<text>``, and the query value of
``tenant-scale#delete-a-project --query full_path=<text>`` — the call exits 2 with no request, an ERROR record holds
the ID rendered with ``json.dumps``, and the ERROR records are those of the same call given fixed values. Each call
runs through the product entry script's ``main`` against the fake GitLab host
(``src/payload/test/gitlab_wrapper_fixtures.py``, loaded by path), which answers the next request whatever it is: a
wrapper that sends the call exits 0 (1 for a path value that is not one segment) and fails the exit assertion on the
first example. Hypothesis refuses a function-scoped fixture (``monkeypatch``, ``caplog``) in a ``@given`` signature,
so each call opens its own ``pytest.MonkeyPatch.context()`` — the working directory a module-scoped project holding
``config/gitlab.json`` with a numeric ``project_id``, the test marker out of ``sys._xoptions``, the fake host and the
socket guard installed — and a handler on the root logger collects its records.

Run: ``python scripts/run_tests.py test/test_gitlab_api_call_properties.py``
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, List, Sequence, Tuple

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
PACKAGE = "gitlab_api"
COMMANDS = "commands"
CALL = "call"
REGISTRY = "registry"
CALL_MODULE = f"{PACKAGE}.{COMMANDS}.{CALL}"
REGISTRY_MODULE = f"{PACKAGE}.{REGISTRY}"
CALL_FILE = SCRIPTS_DIR / PACKAGE / COMMANDS / f"{CALL}.py"
REGISTRY_FILE = SCRIPTS_DIR / PACKAGE / f"{REGISTRY}.py"

#: The record ``encode`` is given: a JSON-body ``PUT`` on a path without placeholders, so every value is an attribute.
OPERATION_ID = "properties#json-body-attribute"
METHOD_PUT = "PUT"
PLACEHOLDER_FREE_PATH = "/issues"

#: An attribute name as AC-1.3's property draws it.
NAME_PATTERN = r"[a-z_][a-z0-9_]*"
NAMES = st.from_regex(regex=NAME_PATTERN, fullmatch=True)
#: A string, number or boolean. NaN and the infinities are not JSON, so ``json.dumps`` would write text no parser
#: accepts and ``json_member`` refuses (D2).
SCALARS: st.SearchStrategy[Any] = (
    st.booleans() | st.integers() | st.floats(allow_nan=False, allow_infinity=False) | st.text()
)
#: Any JSON value: ``null``, a scalar, and arrays and objects of them.
JSON_VALUES: st.SearchStrategy[Any] = st.recursive(
    base=st.none() | SCALARS,
    extend=lambda inner: st.lists(elements=inner) | st.dictionaries(keys=st.text(), values=inner),
)
#: The domain of each ``Kind`` a ``-F`` value can take, keyed by the ``registry.Kind`` member name (design.md
#: "Correctness Properties", AC-1.3).
KIND_VALUES: dict[str, st.SearchStrategy[Any]] = {
    "SCALAR": SCALARS,
    "ARRAY": st.lists(elements=JSON_VALUES),
    "HASH": st.dictionaries(keys=st.text(), values=JSON_VALUES),
    "ARRAY_OF_HASHES": st.lists(elements=st.dictionaries(keys=st.text(), values=JSON_VALUES)),
}
#: A ``Kind`` member name with a value drawn from that ``Kind``'s domain.
KINDS_AND_VALUES: st.SearchStrategy[tuple[str, Any]] = st.sampled_from(elements=sorted(KIND_VALUES)).flatmap(
    expand=lambda kind: st.tuples(st.just(value=kind), KIND_VALUES[kind])
)

# --- Issue #79 AC-2.2: the refusal of a destructive call names no value ------------------------------------------

#: The fake GitLab host the payload suite installs, loaded by path, and the name the entry script is loaded under.
FIXTURES_FILE = ROOT / "src" / "payload" / "test" / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_call_properties_under_test"
PROJECT_DIR_NAME = "gitlab-call-refusal-property"
#: The keys of ``config/gitlab.json`` (templates/config/gitlab.json.template) and a numeric configured project.
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-gitlab-call-properties-test"  # pragma: allowlist secret
CONFIGURED_PROJECT = 4242
#: The test marker (issue #10 design D2), taken out of ``sys._xoptions`` for each call.
MARKER_OPTION = "sff_test_marker"
#: ``commands/_common.py`` ``EXIT_REFUSED``: a ``call`` refused before any request.
EXIT_REFUSED = 2
#: The answer to whatever request a wrapper that sends the call sends.
ANSWER_HEADERS = (("Content-Type", "application/json"),)
ANSWER_BODY = b"{}"
#: The two class records (issue #79 AC-1.1, AC-1.2), as literals, and the names their calls give.
OP_UPDATE_AN_ISSUE = "plan#update-an-issue"
OP_DELETE_A_PROJECT = "tenant-scale#delete-a-project"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
PATH_ID = "id"
PATH_ISSUE_IID = "issue_iid"
MEMBER_LABELS = "labels"
QUERY_FULL_PATH = "full_path"
ASSIGNMENT = "="
#: The fixed values the drawn calls are compared with.
FIXED_ID = "group/project"
FIXED_ISSUE_IID = "5"
FIXED_LABELS = "bug"
FIXED_FULL_PATH = "group/project"


def _load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process, as ``test/test_gitlab_wrapper_contract.py`` loads it."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_FILE)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_FILE}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


class _ErrorRecords(logging.Handler):
    """Collects every record at ERROR or above that reaches the root logger while it is attached."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.records: List[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@dataclass(frozen=True)
class _Outcome:
    """One call through the entry script's ``main``: its exit code, the requests the fake host received and the
    messages of its ERROR records."""

    code: Any
    sent: Tuple[Tuple[str, str], ...]
    messages: Tuple[str, ...]


@pytest.fixture(scope="module")
def call_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A project holding ``config/gitlab.json`` (the fake host's hostname, a numeric ``project_id``), shared by every
    example of this module's AC-2.2 properties; module-scoped, so Hypothesis takes it in a ``@given`` signature."""
    fixtures = _load_fixtures()
    root = tmp_path_factory.mktemp(basename=PROJECT_DIR_NAME)
    config = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: CONFIGURED_PROJECT, FIELD_TOKEN: TOKEN}
    fixtures.write_config(root=root, config=config)
    return root


def _run_call(*, project: Path, argv: Sequence[str]) -> _Outcome:
    """``call <argv>`` through a freshly loaded entry script's ``main``, in ``project``, without the test marker,
    against a fake host that answers the next request with ``{}``; every patch is undone when it returns."""
    fixtures = _load_fixtures()
    collector = _ErrorRecords()
    root_logger = logging.getLogger()
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(path=project)
        patch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)
        fixtures.install_socket_guard(monkeypatch=patch)
        fake = fixtures.FakeGitLab().install(monkeypatch=patch)
        fake.script_next(headers=ANSWER_HEADERS, body=ANSWER_BODY)
        root_logger.addHandler(hdlr=collector)
        try:
            code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=[CALL, *argv])
        finally:
            root_logger.removeHandler(hdlr=collector)
    return _Outcome(
        code=code,
        sent=tuple((request.method, request.url) for request in fake.requests),
        messages=tuple(record.getMessage() for record in collector.records),
    )


def _assert_refused_alike(*, operation_id: str, drawn: _Outcome, fixed: _Outcome) -> None:
    """Issue #79 AC-2.2: the call given the drawn values and the call given the fixed values each exit 2 with no
    request, an ERROR record of the drawn call holds the ID rendered with ``json.dumps``, and both log the same
    messages."""
    for values, outcome in (("drawn", drawn), ("fixed", fixed)):
        assert outcome.code == EXIT_REFUSED, (
            f"call {operation_id} with the {values} values exits {EXIT_REFUSED}, refused as destructive (issue #79 "
            f"AC-2.2); got {outcome}"
        )
        assert outcome.sent == (), f"call {operation_id} with the {values} values sent {outcome.sent}"
    rendered = json.dumps(obj=operation_id)
    assert any(rendered in message for message in drawn.messages), f"no ERROR record holds {rendered}: {drawn.messages}"
    assert drawn.messages == fixed.messages, (
        f"the refusal depends on the values given (issue #79 AC-2.2): {drawn.messages} != {fixed.messages}"
    )


def _update_issue_argv(*, project_id: str, issue_iid: str, labels: str) -> List[str]:
    """``plan#update-an-issue --path id=<project_id> --path issue_iid=<issue_iid> -f labels=<labels>``."""
    return [
        OP_UPDATE_AN_ISSUE,
        OPTION_PATH,
        f"{PATH_ID}{ASSIGNMENT}{project_id}",
        OPTION_PATH,
        f"{PATH_ISSUE_IID}{ASSIGNMENT}{issue_iid}",
        OPTION_RAW_FIELD,
        f"{MEMBER_LABELS}{ASSIGNMENT}{labels}",
    ]


def _delete_project_argv(*, full_path: str) -> List[str]:
    """``tenant-scale#delete-a-project --query full_path=<full_path>``."""
    return [OP_DELETE_A_PROJECT, OPTION_QUERY, f"{QUERY_FULL_PATH}{ASSIGNMENT}{full_path}"]


@pytest.fixture
def scripts_on_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """The product scripts directory first on ``sys.path``, so ``gitlab_api`` imports as the entry script imports it."""
    monkeypatch.syspath_prepend(path=str(SCRIPTS_DIR))


def _import_product_module(*, module_name: str, module_file: Path) -> ModuleType:
    """``module_name`` from the product scripts directory; while ``module_file`` is not written, the calling test fails
    on this assertion, and a ``gitlab_api`` imported from any other directory fails it too."""
    assert module_file.is_file(), f"{module_name} is not written: {module_file} does not exist"
    module = importlib.import_module(name=module_name)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == module_file.resolve(), f"{module.__name__} was imported from {loaded_from}, not {module_file}"
    return module


def _json_body_operation(*, registry: ModuleType, name: str, kind: Any) -> Any:
    """A JSON-body record whose one ``Param`` is the BODY attribute ``name`` of ``kind``."""
    return registry.RestOperation(
        operation_id=OPERATION_ID,
        method=METHOD_PUT,
        path=PLACEHOLDER_FREE_PATH,
        params=(registry.Param(name=name, location=registry.Location.BODY, kind=kind),),
        body=registry.BodyFormat.JSON,
    )


@pytest.mark.usefixtures("scripts_on_path")
# The first example imports ``commands/call.py`` and the modules it imports; a deadline would time that one-time cost
# against the later examples and report it as unreliable timing, which is not what the property states.
@settings(deadline=None)
@given(name=NAMES, kind_and_value=KINDS_AND_VALUES)
def test_any_json_value_becomes_the_attribute_value(name: str, kind_and_value: tuple[str, Any]) -> None:
    """AC-1.3: an attribute given as ``-F NAME=<the value as JSON>`` is ``(name, value)``, and a JSON record's BODY
    attribute of that ``Kind`` given the value is sent natively as the body ``{name: value}``."""
    call = _import_product_module(module_name=CALL_MODULE, module_file=CALL_FILE)
    registry = _import_product_module(module_name=REGISTRY_MODULE, module_file=REGISTRY_FILE)
    kind_name, value = kind_and_value

    member = call.json_member(text=f"{name}={json.dumps(obj=value)}")

    assert member == (name, value)
    member_name, member_value = member
    assert json.dumps(obj=member_value) == json.dumps(obj=value)

    operation = _json_body_operation(registry=registry, name=name, kind=registry.Kind[kind_name])
    encoded = registry.encode(operation=operation, values={member_name: member_value})

    expected = {name: value}
    assert encoded.json_body == expected
    assert json.dumps(obj=encoded.json_body) == json.dumps(obj=expected)


# Each example runs the entry script twice; a deadline would time those runs, which is not what the property states.
@settings(deadline=None)
@given(project_id=st.text(), issue_iid=st.text(), labels=st.text())
def test_a_label_set_refusal_names_no_value(call_project: Path, project_id: str, issue_iid: str, labels: str) -> None:
    """Issue #79 AC-2.2: ``plan#update-an-issue`` with ``labels``, any texts as its path values and as the value of
    ``labels``, is refused as the same call with fixed values is, in the same messages."""
    drawn = _run_call(
        project=call_project, argv=_update_issue_argv(project_id=project_id, issue_iid=issue_iid, labels=labels)
    )
    fixed = _run_call(
        project=call_project,
        argv=_update_issue_argv(project_id=FIXED_ID, issue_iid=FIXED_ISSUE_IID, labels=FIXED_LABELS),
    )
    _assert_refused_alike(operation_id=OP_UPDATE_AN_ISSUE, drawn=drawn, fixed=fixed)


@settings(deadline=None)
@given(full_path=st.text())
def test_a_project_deletion_refusal_names_no_value(call_project: Path, full_path: str) -> None:
    """Issue #79 AC-2.2: ``tenant-scale#delete-a-project --query full_path=<text>``, any text as the query value, is
    refused as the same call with a fixed value is, in the same messages."""
    drawn = _run_call(project=call_project, argv=_delete_project_argv(full_path=full_path))
    fixed = _run_call(project=call_project, argv=_delete_project_argv(full_path=FIXED_FULL_PATH))
    _assert_refused_alike(operation_id=OP_DELETE_A_PROJECT, drawn=drawn, fixed=fixed)
