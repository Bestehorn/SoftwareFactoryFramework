"""Tests for ``label create`` on the GitLab wrapper, each through the product's ``main`` against the fake GitLab host
(issue #93, design.md D9; AC-7.3, UB-5).

Every case runs ``main(argv=["label", "create", "--name", N, "--color", C, ...])`` in a scratch project whose settings
(``gitlab_wrapper_fixtures.write_config``) name the project ``4242`` on the fake host. What is pinned:

- an absent label (UB-5): exactly what the verb sends today, one ``POST /projects/4242/labels``
  (``plan#create-a-project-label``) whose JSON body is ``name``, ``color`` and, only when the flag is given,
  ``description``; the created label printed as ``print_json`` writes it; exit 0. These rows pass on the base wrapper;
- a create that answers an error (AC-7.3): the same ``POST``, then one read-back,
  ``GET /projects/4242/labels/<name>`` (``plan#retrieve-a-project-label``, the label by its name as ``label_id``),
  with no query and no body. D9 names the record and no attribute of it; the record's own default
  (``include_ancestor_groups`` ``true``, ``rest/plan.md`` "Retrieve a project label") answers a group label of that
  name as well, which is a label of that name that exists afterwards (AC-7.3). The read answering the label prints it
  as ``print_json`` writes it and exits 0, whatever the create's error (a taken name, ``409``, or a lost answer,
  ``500``); the read answering ``404`` prints nothing and exits 1 with the create's error logged, not the read's.

The forge values and records are this module's own literals. The base wrapper exits 1 on any create error and sends no
read-back, so the found cases fail on their exit-code assertion and the absent case on its request assertion. The
fake GitLab host and the socket guard (``gitlab_wrapper_fixtures.py``, loaded by path) are installed for every test;
the create is scripted for its exact URL and the read-back queued with ``script_next``, so whatever second request the
verb sends is answered and judged by the request assertion.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_label.py`` (no network).
"""

from __future__ import annotations

import importlib.util
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_label_create_under_test"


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
TOKEN = "glpat-gitlab-api-label-create-test"  # pragma: allowlist secret
PROJECT_ID = 4242
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

VERB = ("label", "create")
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_DESCRIPTION = "--description"

METHOD_GET = "GET"
METHOD_POST = "POST"
EXIT_OK = 0
EXIT_API_ERROR = 1
HEADER_CONTENT_TYPE = "Content-Type"
CONTENT_TYPE_JSON = "application/json"
# A Content-Type's media type ends at its first `;`; a body that is no text is read with its bad bytes replaced.
MEDIA_TYPE_SEPARATOR = ";"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"

# `plan#create-a-project-label` (`POST /projects/:id/labels`) and `plan#retrieve-a-project-label`
# (`GET /projects/:id/labels/:label_id`), rest/plan.md "Project labels API".
LABELS_URL = f"{fixtures.REST_BASE}/projects/{PROJECT_ID}/labels"

# The label: one of design.md D8's names, a colour in GitLab's `#` and six hexadecimal digits form, a description.
LABEL_NAME = "framework-update"
LABEL_COLOR = "#1d76db"
LABEL_DESCRIPTION = "A framework release this project has not installed yet"
LABEL_ID = 801
READ_URL = f"{LABELS_URL}/{LABEL_NAME}"

# The statuses the label records answer here (conventions.md "Responses" and "Body shapes"): a create, a create of a
# name that is taken, one whose answer was lost, one the token may not make, and a read of no label.
STATUS_OK = 200
STATUS_CREATED = 201
STATUS_FORBIDDEN = 403
STATUS_NOT_FOUND = 404
STATUS_CONFLICT = 409
STATUS_SERVER_ERROR = 500

# The `print_json` form (commands/_common.py): JSON indented by 2, then a line end.
JSON_INDENT = 2
LINE_END = "\n"

# --- The forge's records (rest/plan.md "Project labels API") ---------------------------------------------------------

FIELD_ID = "id"
FIELD_NAME = "name"
FIELD_COLOR = "color"
FIELD_DESCRIPTION = "description"
FIELD_MESSAGE = "message"
LABEL_EXISTS_TEXT = "Label already exists"
LOST_ANSWER_TEXT = "500 Internal Server Error"
CREATE_FORBIDDEN_TEXT = "403 Forbidden"
LABEL_NOT_FOUND_TEXT = "404 Label Not Found"


def label_record(*, description: Optional[str]) -> Dict[str, Any]:
    """The label as the Project labels API returns it from a create and from a read."""
    return {FIELD_ID: LABEL_ID, FIELD_NAME: LABEL_NAME, FIELD_COLOR: LABEL_COLOR, FIELD_DESCRIPTION: description}


def error_body(*, text: str) -> Dict[str, Any]:
    """An error answer in GitLab's ``message`` body shape (conventions.md "Body shapes")."""
    return {FIELD_MESSAGE: text}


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


def sent_body(*, request: Any) -> Any:
    """A recorded request's body: decoded JSON under ``Content-Type: application/json``, else its text; ``None`` when
    it carried none."""
    if request.body is None:
        return None
    content_type = str(request.header(name=HEADER_CONTENT_TYPE) or "").split(sep=MEDIA_TYPE_SEPARATOR)[0].strip()
    text = request.body.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
    return json.loads(s=text) if content_type == CONTENT_TYPE_JSON else text


@dataclass(frozen=True)
class Run:
    """One run of the entry script: its exit code, its output and the ``(method, URL, body)`` of every request."""

    code: Any
    out: str
    err: str
    sent: Tuple[Tuple[str, str, Any], ...]

    def described(self) -> str:
        return f"exit {self.code}; stdout {self.out!r}; stderr {self.err!r}; requests {list(self.sent)}"


def run_label_create(*, fake: Any, capsys: pytest.CaptureFixture[str], options: Sequence[str]) -> Run:
    """``main(argv=["label", "create", "--name", LABEL_NAME, "--color", LABEL_COLOR, *options])`` of a freshly loaded
    entry script, in the ``project`` fixture."""
    argv = [*VERB, OPTION_NAME, LABEL_NAME, OPTION_COLOR, LABEL_COLOR, *options]
    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=argv)
    captured = capsys.readouterr()
    sent = tuple((request.method, request.url, sent_body(request=request)) for request in fake.requests)
    return Run(code=code, out=captured.out, err=captured.err, sent=sent)


def create_body(*, description: Optional[str]) -> Dict[str, Any]:
    """The create's JSON body: ``name`` and ``color``, and ``description`` only when one is given."""
    body: Dict[str, Any] = {FIELD_NAME: LABEL_NAME, FIELD_COLOR: LABEL_COLOR}
    if description is not None:
        body[FIELD_DESCRIPTION] = description
    return body


def printed(*, value: Any) -> str:
    """``value`` as ``print_json`` writes it."""
    return json.dumps(obj=value, indent=JSON_INDENT) + LINE_END


def logged_errors(*, caplog: pytest.LogCaptureFixture) -> List[str]:
    """The messages of the log records at ``ERROR``."""
    return [record.getMessage() for record in caplog.records if record.levelno == logging.ERROR]


# --- UB-5: an absent label is created as today -----------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames="description",
    argvalues=[
        pytest.param(None, id="without-description"),
        pytest.param(LABEL_DESCRIPTION, id="with-description"),
    ],
)
def test_label_create_absent_sends_what_it_sends_today(
    description: Optional[str], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-5 (D9 "unchanged for an absent label"): one ``POST /projects/4242/labels`` with ``name``, ``color`` and the
    description only when given, no read-back, the created label printed, exit 0."""
    created = label_record(description=description)
    fake_gitlab.script(method=METHOD_POST, url=LABELS_URL, status=STATUS_CREATED, body=created)
    options = () if description is None else (OPTION_DESCRIPTION, description)

    run = run_label_create(fake=fake_gitlab, capsys=capsys, options=options)

    assert run.code == EXIT_OK, f"`label create` of an absent label exits {EXIT_OK}: {run.described()}"
    assert run.sent == ((METHOD_POST, LABELS_URL, create_body(description=description)),), (
        f"exactly the one create, as today (UB-5): {run.described()}"
    )
    assert run.out == printed(value=created), f"the created label, as print_json writes it: {run.described()}"


# --- AC-7.3: a create error is read back ------------------------------------------------------------------------------


@dataclass(frozen=True)
class ReadBackCase:
    """The create's error answer, the read-back's answer, and what the verb then exits, prints and logs."""

    create_status: int
    create_text: str
    read_status: int
    read_answer: Dict[str, Any]
    exit_code: int
    out: str
    logged: Tuple[str, ...]
    not_logged: Tuple[str, ...]


FOUND_LABEL = label_record(description=LABEL_DESCRIPTION)

READ_BACK_CASES = (
    pytest.param(
        ReadBackCase(
            create_status=STATUS_CONFLICT,
            create_text=LABEL_EXISTS_TEXT,
            read_status=STATUS_OK,
            read_answer=FOUND_LABEL,
            exit_code=EXIT_OK,
            out=printed(value=FOUND_LABEL),
            logged=(),
            not_logged=(),
        ),
        id="name-taken-read-back-found",
    ),
    pytest.param(
        ReadBackCase(
            create_status=STATUS_SERVER_ERROR,
            create_text=LOST_ANSWER_TEXT,
            read_status=STATUS_OK,
            read_answer=FOUND_LABEL,
            exit_code=EXIT_OK,
            out=printed(value=FOUND_LABEL),
            logged=(),
            not_logged=(),
        ),
        id="answer-lost-read-back-found",
    ),
    pytest.param(
        ReadBackCase(
            create_status=STATUS_FORBIDDEN,
            create_text=CREATE_FORBIDDEN_TEXT,
            read_status=STATUS_NOT_FOUND,
            read_answer=error_body(text=LABEL_NOT_FOUND_TEXT),
            exit_code=EXIT_API_ERROR,
            out="",
            logged=(CREATE_FORBIDDEN_TEXT,),
            not_logged=(LABEL_NOT_FOUND_TEXT,),
        ),
        id="create-refused-read-back-absent",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=READ_BACK_CASES)
def test_label_create_existing_is_success(
    case: ReadBackCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.3 (D9): a create answering an error is followed by one read of the label by its name; a read that answers
    the label exits 0 printing it, whatever the create's error; a read answering ``404`` exits 1 with nothing printed
    and the create's error logged, not the read's."""
    caplog.set_level(level=logging.ERROR)
    fake_gitlab.script(
        method=METHOD_POST,
        url=LABELS_URL,
        status=case.create_status,
        body=error_body(text=case.create_text),
    )
    fake_gitlab.script_next(status=case.read_status, body=case.read_answer)

    run = run_label_create(fake=fake_gitlab, capsys=capsys, options=(OPTION_DESCRIPTION, LABEL_DESCRIPTION))

    assert run.code == case.exit_code, (
        f"`label create` after a {case.create_status} create and a {case.read_status} read-back exits "
        f"{case.exit_code} (AC-7.3): {run.described()}"
    )
    expected = (
        (METHOD_POST, LABELS_URL, create_body(description=LABEL_DESCRIPTION)),
        (METHOD_GET, READ_URL, None),
    )
    assert run.sent == expected, (
        f"the create, then one read-back of the label by its name with no query (D9): expected {list(expected)}; "
        f"{run.described()}"
    )
    assert run.out == case.out, f"standard output (AC-7.3): {run.described()}"
    errors = " ".join(logged_errors(caplog=caplog))
    missing = [text for text in case.logged if text not in errors]
    assert not missing, f"the create's error is logged (D9 'absent -> the error'): missing {missing}; logged {errors!r}"
    shown = [text for text in case.not_logged if text in errors]
    assert not shown, f"the read-back's 404 is not the error reported (D9): {shown} in {errors!r}"
