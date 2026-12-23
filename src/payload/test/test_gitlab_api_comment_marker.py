"""The GitLab wrapper marks every comment it posts or edits with the comment marker of issue #97 (design.md D2;
AC-2.1, AC-2.2, AC-2.3, UB-1, UB-2, UB-3, UB-4).

What is pinned, each request through the product's ``main(argv=...)`` against the fake GitLab host:

- ``registry.COMMENT_WRITE_OPERATIONS`` equals this module's literal list of D2's ten operation IDs, and every ``POST``
  or ``PUT`` record of any family whose path has a ``notes`` or ``discussions`` segment after an ``issues`` or
  ``merge_requests`` one and that declares a ``body`` body attribute is in it (AC-2.2);
- ``issue comment`` sends the literal marked text of its body, the body, two line feeds, then
  ``<!-- software-factory-framework -->``, the marker in it once, and ``issue comment 1 --body " "`` sends ``" "``
  (AC-2.1);
- ``call`` of each ID of the set but ``plan#create-a-merge-request-note`` sends the literal marked text of an unmarked
  ``body`` and an already-marked ``body`` as given, and every other path and body value as given (AC-2.2, AC-2.3);
- ``call create#update-a-merge-request-thread-note -F resolved=true`` sends a body without ``body`` (UB-2);
  ``call plan#create-a-merge-request-note -f body=x`` is still refused, exit 2 with its message and no request (UB-4);
  ``issue create --description`` and ``call plan#create-a-snippet-note -f body=x`` send their text as given (UB-1);
- standard output is the fake forge's reply, as ``print_json`` writes it (UB-3).

Red for the right reason (tasks.md preamble): ``registry.COMMENT_WRITE_OPERATIONS`` is read only after an
``assert hasattr`` naming it. A test that sends a text as given from a comment write (a white-space body, an
already-marked body) first asserts that the record is in that set, so it proves the marking leaves the text alone
rather than that no marking exists. The unchanged-behaviour cases (UB-1, UB-2, UB-4) reach nothing this change adds.
Every expected text is this module's own literal, never computed by the code under test.

``src/payload/scripts`` (``scripts/`` once installed) goes on ``sys.path`` so ``gitlab_api`` imports absolutely; a
package module a test reads is imported inside the test. The fake GitLab host and the socket guard
(``gitlab_wrapper_fixtures.py``, loaded by path) are installed for every test.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_comment_marker.py`` (no network).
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
from typing import Any, Dict, List, Sequence, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
PACKAGE = "gitlab_api"
PACKAGE_DIR = SCRIPTS_DIR / PACKAGE
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_comment_marker_under_test"
MODULE_SUFFIX = ".py"
MODULE_SEPARATOR = "."

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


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

REGISTRY = "registry"
REGISTRY_FILE = "gitlab_api/registry.py"
# The set D2 adds to gitlab_api/registry.py, and the attribute of each family module that holds its records.
COMMENT_WRITE_OPERATIONS = "COMMENT_WRITE_OPERATIONS"
OPERATIONS = "OPERATIONS"

# D2's ten GitLab comment writes (requirements.md glossary "Comment write"), each the record's operation ID.
OP_CREATE_AN_ISSUE_NOTE = "plan#create-an-issue-note"
OP_UPDATE_AN_ISSUE_NOTE = "plan#update-an-issue-note"
OP_CREATE_A_MERGE_REQUEST_NOTE = "plan#create-a-merge-request-note"
OP_UPDATE_A_MERGE_REQUEST_NOTE = "plan#update-a-merge-request-note"
OP_CREATE_AN_ISSUE_THREAD = "create#create-an-issue-thread"
OP_ADD_A_NOTE_TO_AN_ISSUE_THREAD = "create#add-a-note-to-an-issue-thread"
OP_UPDATE_AN_ISSUE_THREAD_NOTE = "create#update-an-issue-thread-note"
OP_CREATE_A_MERGE_REQUEST_THREAD = "create#create-a-merge-request-thread"
OP_ADD_NOTE_TO_A_MERGE_REQUEST_THREAD = "create#add-note-to-a-merge-request-thread"
OP_UPDATE_A_MERGE_REQUEST_THREAD_NOTE = "create#update-a-merge-request-thread-note"
COMMENT_WRITE_IDS = (
    OP_CREATE_AN_ISSUE_NOTE,
    OP_UPDATE_AN_ISSUE_NOTE,
    OP_CREATE_A_MERGE_REQUEST_NOTE,
    OP_UPDATE_A_MERGE_REQUEST_NOTE,
    OP_CREATE_AN_ISSUE_THREAD,
    OP_ADD_A_NOTE_TO_AN_ISSUE_THREAD,
    OP_UPDATE_AN_ISSUE_THREAD_NOTE,
    OP_CREATE_A_MERGE_REQUEST_THREAD,
    OP_ADD_NOTE_TO_A_MERGE_REQUEST_THREAD,
    OP_UPDATE_A_MERGE_REQUEST_THREAD_NOTE,
)
# A record outside the set that declares a `body` body attribute (UB-1; requirements.md Residuals: snippets).
OP_CREATE_A_SNIPPET_NOTE = "plan#create-a-snippet-note"

# The completeness scan (tasks.md 2.2): a write method, a comment segment after a parent segment, a `body` attribute.
WRITE_METHODS = frozenset({"POST", "PUT"})
PARENT_SEGMENTS = frozenset({"issues", "merge_requests"})
COMMENT_SEGMENTS = frozenset({"notes", "discussions"})
PATH_SEPARATOR = "/"

# The keys of config/gitlab.json as gitlab_wrapper_fixtures.write_config takes them (gitlab.* and the token).
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-gitlab-api-comment-marker-test"  # pragma: allowlist secret
PROJECT_ID = 4242

EXIT_OK = 0
EXIT_REFUSED = 2  # a refused `call` (gitlab_api/commands/_common.py EXIT_REFUSED)
METHOD_POST = "POST"
METHOD_PUT = "PUT"
# The `print_json` form (commands/_common.py): JSON indented by 2, then a line end.
JSON_INDENT = 2
LINE_END = "\n"

# The wrapper's words: the `call` subcommand and its options, and the `issue` subcommands this module runs.
CALL = "call"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
ISSUE = "issue"
ISSUE_COMMENT = "comment"
ISSUE_CREATE = "create"
OPTION_BODY = "--body"
OPTION_TITLE = "--title"
OPTION_DESCRIPTION = "--description"
ASSIGNMENT_SEPARATOR = "="

# Request and response members (rest/plan.md "Notes API", "Issues API"; rest/create.md "Discussions API").
FIELD_BODY = "body"
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"
FIELD_CONFIDENTIAL = "confidential"
FIELD_INTERNAL = "internal"
FIELD_CREATED_AT = "created_at"
FIELD_COMMIT_ID = "commit_id"
FIELD_POSITION = "position"
FIELD_POSITION_TYPE = "position_type"
FIELD_NEW_PATH = "new_path"
FIELD_NEW_LINE = "new_line"
FIELD_RESOLVED = "resolved"

# The path parameters of the records the cases call, and the values the cases give them.
PATH_ISSUE_IID = "issue_iid"
PATH_MERGE_REQUEST_IID = "merge_request_iid"
PATH_NOTE_ID = "note_id"
PATH_DISCUSSION_ID = "discussion_id"
PATH_SNIPPET_ID = "snippet_id"
ISSUE_IID = 1
MERGE_REQUEST_IID = 5
NOTE_ID = 301
SNIPPET_ID = 3
DISCUSSION_ID = "6a9c1750b37d513a43987b574953fceb50b03ce7"  # pragma: allowlist secret
COMMIT_ID = "4273cbb5d1e2a0f9c8b7a6e5d4c3b2a1f0e9d8c7"  # pragma: allowlist secret
CREATED_AT = "2026-12-22T10:00:00Z"
POSITION: Dict[str, Any] = {FIELD_POSITION_TYPE: "text", FIELD_NEW_PATH: "README.md", FIELD_NEW_LINE: 3}

# The comment marker as this module writes it (design.md D1), a comment text and its literal marked text: the text,
# two line feeds, then the comment marker.
MARKER_LITERAL = "<!-- software-factory-framework -->"
CLAIM = "Claimed by the fleet."
CLAIM_MARKED = "Claimed by the fleet.\n\n<!-- software-factory-framework -->"
WHITE_SPACE_BODY = " "
# The text tasks.md 2.2 gives the refused merge request note and the snippet note.
PLAIN_BODY = "x"
ISSUE_TITLE = "Parser drops the last line"
ISSUE_DESCRIPTION = "Steps to reproduce: parse a file without a final line end."
# The message `call` refuses the merge request note with (commands/call.py `refuse_gated`), unchanged (UB-4).
GATED_REFUSAL = 'call refuses the GitLab operation "plan#create-a-merge-request-note": no subcommand sends it'


def project_url(*, path: str) -> str:
    """``path`` under the configured project's ``/projects/:id``, as the transport sends it."""
    return f"{fixtures.REST_BASE}/projects/{PROJECT_ID}{path}"


ISSUE_PATH = f"/issues/{ISSUE_IID}"
MERGE_REQUEST_PATH = f"/merge_requests/{MERGE_REQUEST_IID}"


# --- Fixtures and helpers ---------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory; the entry script reads ``config/gitlab.json`` under it."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def gitlab_module(*, name: str) -> ModuleType:
    """Import ``gitlab_api.<name>`` inside a test, after asserting its file exists."""
    source = PACKAGE_DIR.joinpath(*name.split(sep=MODULE_SEPARATOR)).with_suffix(MODULE_SUFFIX)
    assert source.is_file(), f"{source} does not exist"
    return importlib.import_module(name=f"{PACKAGE}{MODULE_SEPARATOR}{name}")


def comment_write_operations(*, registry: ModuleType) -> Any:
    """``registry.COMMENT_WRITE_OPERATIONS``, read after the assertion naming it (tasks.md preamble)."""
    assert hasattr(registry, COMMENT_WRITE_OPERATIONS), (
        f"{REGISTRY_FILE} defines no {COMMENT_WRITE_OPERATIONS}, the set of D2's comment writes"
    )
    return getattr(registry, COMMENT_WRITE_OPERATIONS)


def assert_a_comment_write(*, operation_id: str) -> None:
    """Assert ``operation_id`` is in ``registry.COMMENT_WRITE_OPERATIONS``: a text such a record sends as given is then
    left alone by the marking, not sent by a record that is never marked."""
    operations = comment_write_operations(registry=gitlab_module(name=REGISTRY))
    assert operation_id in operations, f"{operation_id} is not in {REGISTRY_FILE} {COMMENT_WRITE_OPERATIONS}"


def run_wrapper(*, root: Path, argv: Sequence[str]) -> Any:
    """Write ``config/gitlab.json`` (hostname the fake host's) under ``root``, the working directory, and return the
    exit code of the product's ``main(argv=argv)``."""
    config = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}
    fixtures.write_config(root=root, config=config)
    return fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=list(argv))


def sent(*, fake: Any) -> List[Tuple[str, str]]:
    """``(method, URL)`` of every request the fake host recorded, in order."""
    return [(request.method, request.url) for request in fake.requests]


def printed_json(*, value: Any) -> str:
    """``value`` as ``commands/_common.print_json`` writes it."""
    return json.dumps(obj=value, indent=JSON_INDENT) + LINE_END


def error_messages(*, caplog: pytest.LogCaptureFixture) -> List[str]:
    """The text of every log record at ERROR or above, in order: what the entry script writes to standard error."""
    return [record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR]


def note_reply(*, body: str) -> Dict[str, Any]:
    """A note as the fake forge answers a note write: its id and its body."""
    return {FIELD_ID: NOTE_ID, FIELD_BODY: body}


def sent_json_body(
    *,
    code: Any,
    fake: Any,
    capsys: pytest.CaptureFixture[str],
    method: str,
    url: str,
    reply: Any,
) -> Any:
    """Assert the run exited 0, sent one request, ``method`` to ``url``, and printed the fake forge's ``reply`` as
    ``print_json`` writes it (UB-3); return the JSON body that request carried."""
    captured = capsys.readouterr()
    assert code == EXIT_OK, f"the run exits {EXIT_OK}, got {code}; stderr:\n{captured.err}"
    assert sent(fake=fake) == [(method, url)], "one request: the record's method to its path with the values given"
    assert captured.out == printed_json(value=reply), (
        f"standard output is the forge's reply as print_json writes it (UB-3):\n{captured.out}"
    )
    return fake.requests[0].json()


# --- AC-2.2: the set of comment writes ------------------------------------------------------------------------------


def rest_records(*, registry: ModuleType) -> List[Any]:
    """Every REST record of every family module ``registry.discover_families`` finds."""
    return [
        record
        for family in registry.discover_families()
        for record in getattr(family, OPERATIONS)
        if isinstance(record, registry.RestOperation)
    ]


def has_comment_shape(*, registry: ModuleType, record: Any) -> bool:
    """Whether ``record`` is ``POST`` or ``PUT``, its path has a ``notes`` or ``discussions`` segment after an
    ``issues`` or ``merge_requests`` one, and it declares a ``body`` attribute in the body (tasks.md 2.2)."""
    if record.method not in WRITE_METHODS:
        return False
    segments = record.path.split(sep=PATH_SEPARATOR)
    parents = [index for index, segment in enumerate(segments) if segment in PARENT_SEGMENTS]
    if not parents or not any(segment in COMMENT_SEGMENTS for segment in segments[parents[0] + 1 :]):
        return False
    return any(param.name == FIELD_BODY and param.location is registry.Location.BODY for param in record.params)


def test_the_comment_write_operations_are_the_ten_records_of_d2() -> None:
    """AC-2.2 (D2): ``registry.COMMENT_WRITE_OPERATIONS`` holds D2's ten operation IDs, each once, and nothing else;
    and this module's ``call`` cases (``CALL_CASES``) are each of them but ``plan#create-a-merge-request-note``, which
    ``call`` refuses (UB-4)."""
    called = sorted(case.operation_id for case in CALL_CASES)
    ungated = sorted(
        operation_id for operation_id in COMMENT_WRITE_IDS if operation_id != OP_CREATE_A_MERGE_REQUEST_NOTE
    )
    assert called == ungated, f"this module's call cases are {called}, not {ungated}"
    operations = comment_write_operations(registry=gitlab_module(name=REGISTRY))
    assert not isinstance(operations, str), f"{COMMENT_WRITE_OPERATIONS} is a text, {operations!r}, not a set of IDs"
    assert sorted(operations) == sorted(COMMENT_WRITE_IDS), (
        f"{COMMENT_WRITE_OPERATIONS} is {sorted(operations)}, not D2's ten IDs {sorted(COMMENT_WRITE_IDS)}"
    )


def test_every_note_or_discussion_write_with_a_body_is_a_comment_write() -> None:
    """AC-2.2: every ``POST`` or ``PUT`` record of any family whose path has a ``notes`` or ``discussions`` segment
    after an ``issues`` or ``merge_requests`` one and that declares a ``body`` body attribute is in
    ``registry.COMMENT_WRITE_OPERATIONS``, so no such record goes unmarked."""
    registry = gitlab_module(name=REGISTRY)
    shaped = sorted(
        {
            record.operation_id
            for record in rest_records(registry=registry)
            if has_comment_shape(registry=registry, record=record)
        }
    )
    unscanned = [operation_id for operation_id in COMMENT_WRITE_IDS if operation_id not in shaped]
    assert unscanned == [], f"the scan reads every family's records, so it finds each of D2's ten IDs; not {unscanned}"
    operations = comment_write_operations(registry=registry)
    missing = [operation_id for operation_id in shaped if operation_id not in operations]
    assert missing == [], f"records of a comment write's shape missing from {COMMENT_WRITE_OPERATIONS}: {missing}"


# --- AC-2.1: `issue comment` ----------------------------------------------------------------------------------------

ISSUE_NOTES_URL = project_url(path=f"{ISSUE_PATH}/notes")


def test_issue_comment_sends_the_marked_text(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1: ``issue comment`` posts the literal marked text of a body that does not carry the comment marker, the
    marker in it once; standard output is the forge's reply (UB-3)."""
    reply = note_reply(body=CLAIM_MARKED)
    fake_gitlab.script(method=METHOD_POST, url=ISSUE_NOTES_URL, body=reply)
    code = run_wrapper(root=project, argv=(ISSUE, ISSUE_COMMENT, str(ISSUE_IID), OPTION_BODY, CLAIM))
    body = sent_json_body(
        code=code, fake=fake_gitlab, capsys=capsys, method=METHOD_POST, url=ISSUE_NOTES_URL, reply=reply
    )
    assert body == {FIELD_BODY: CLAIM_MARKED}, f"issue comment sent {body!r}, not the literal marked text"
    assert body[FIELD_BODY].count(MARKER_LITERAL) == 1, f"the marker occurs other than once in {body[FIELD_BODY]!r}"


def test_issue_comment_sends_a_white_space_body_as_given(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1: ``issue comment 1 --body " "``, a comment write of a body of white space only, sends ``" "``."""
    assert_a_comment_write(operation_id=OP_CREATE_AN_ISSUE_NOTE)
    reply = note_reply(body=WHITE_SPACE_BODY)
    fake_gitlab.script(method=METHOD_POST, url=ISSUE_NOTES_URL, body=reply)
    code = run_wrapper(root=project, argv=(ISSUE, ISSUE_COMMENT, str(ISSUE_IID), OPTION_BODY, WHITE_SPACE_BODY))
    body = sent_json_body(
        code=code, fake=fake_gitlab, capsys=capsys, method=METHOD_POST, url=ISSUE_NOTES_URL, reply=reply
    )
    assert body == {FIELD_BODY: WHITE_SPACE_BODY}, f"issue comment sent {body!r}, not the white-space body as given"


# --- AC-2.2, AC-2.3: `call` of each comment write -------------------------------------------------------------------


@dataclass(frozen=True)
class Given:
    """A body attribute other than ``body`` a call gives: its option (``-f`` text or ``-F`` JSON), name and value."""

    option: str
    name: str
    value: Any

    def argument(self) -> str:
        """The ``NAME=VALUE`` argument: the text itself for ``-f``, the value as JSON for ``-F``."""
        text = self.value if self.option == OPTION_RAW_FIELD else json.dumps(obj=self.value)
        return f"{self.name}{ASSIGNMENT_SEPARATOR}{text}"


@dataclass(frozen=True)
class CommentWriteCase:
    """One comment write of D2 sent with ``call``: its ID, method, the path values given and the URL they make, and
    the other body attributes given."""

    operation_id: str
    method: str
    path_values: Tuple[Tuple[str, str], ...]
    url: str
    given: Tuple[Given, ...] = ()

    def argv(self, *, body: str) -> List[str]:
        """``call <id>``, each path value, ``-f body=<body>``, then each other body attribute."""
        arguments = [CALL, self.operation_id]
        for name, value in self.path_values:
            arguments += [OPTION_PATH, f"{name}{ASSIGNMENT_SEPARATOR}{value}"]
        arguments += [OPTION_RAW_FIELD, f"{FIELD_BODY}{ASSIGNMENT_SEPARATOR}{body}"]
        for attribute in self.given:
            arguments += [attribute.option, attribute.argument()]
        return arguments

    def members(self, *, body: str) -> Dict[str, Any]:
        """The JSON body the call is to send: ``body``, then every other attribute as given."""
        return {FIELD_BODY: body, **{attribute.name: attribute.value for attribute in self.given}}


ISSUE_IID_VALUE = ((PATH_ISSUE_IID, str(ISSUE_IID)),)
MERGE_REQUEST_IID_VALUE = ((PATH_MERGE_REQUEST_IID, str(MERGE_REQUEST_IID)),)
NOTE_ID_VALUE = ((PATH_NOTE_ID, str(NOTE_ID)),)
DISCUSSION_ID_VALUE = ((PATH_DISCUSSION_ID, DISCUSSION_ID),)
CREATED_AT_GIVEN = Given(option=OPTION_RAW_FIELD, name=FIELD_CREATED_AT, value=CREATED_AT)
NOT_CONFIDENTIAL_GIVEN = Given(option=OPTION_FIELD, name=FIELD_CONFIDENTIAL, value=False)

#: Each ID of the set but the gated ``plan#create-a-merge-request-note``, with the path parameters its record declares.
CALL_CASES = (
    CommentWriteCase(
        operation_id=OP_CREATE_AN_ISSUE_NOTE,
        method=METHOD_POST,
        path_values=ISSUE_IID_VALUE,
        url=project_url(path=f"{ISSUE_PATH}/notes"),
        given=(Given(option=OPTION_FIELD, name=FIELD_INTERNAL, value=True), CREATED_AT_GIVEN),
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_AN_ISSUE_NOTE,
        method=METHOD_PUT,
        path_values=(*ISSUE_IID_VALUE, *NOTE_ID_VALUE),
        url=project_url(path=f"{ISSUE_PATH}/notes/{NOTE_ID}"),
        given=(NOT_CONFIDENTIAL_GIVEN,),
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_A_MERGE_REQUEST_NOTE,
        method=METHOD_PUT,
        path_values=(*MERGE_REQUEST_IID_VALUE, *NOTE_ID_VALUE),
        url=project_url(path=f"{MERGE_REQUEST_PATH}/notes/{NOTE_ID}"),
        given=(NOT_CONFIDENTIAL_GIVEN,),
    ),
    CommentWriteCase(
        operation_id=OP_CREATE_AN_ISSUE_THREAD,
        method=METHOD_POST,
        path_values=ISSUE_IID_VALUE,
        url=project_url(path=f"{ISSUE_PATH}/discussions"),
        given=(CREATED_AT_GIVEN,),
    ),
    CommentWriteCase(
        operation_id=OP_ADD_A_NOTE_TO_AN_ISSUE_THREAD,
        method=METHOD_POST,
        path_values=(*ISSUE_IID_VALUE, *DISCUSSION_ID_VALUE),
        url=project_url(path=f"{ISSUE_PATH}/discussions/{DISCUSSION_ID}/notes"),
        given=(CREATED_AT_GIVEN,),
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_AN_ISSUE_THREAD_NOTE,
        method=METHOD_PUT,
        path_values=(*ISSUE_IID_VALUE, *DISCUSSION_ID_VALUE, *NOTE_ID_VALUE),
        url=project_url(path=f"{ISSUE_PATH}/discussions/{DISCUSSION_ID}/notes/{NOTE_ID}"),
    ),
    CommentWriteCase(
        operation_id=OP_CREATE_A_MERGE_REQUEST_THREAD,
        method=METHOD_POST,
        path_values=MERGE_REQUEST_IID_VALUE,
        url=project_url(path=f"{MERGE_REQUEST_PATH}/discussions"),
        given=(
            Given(option=OPTION_RAW_FIELD, name=FIELD_COMMIT_ID, value=COMMIT_ID),
            Given(option=OPTION_FIELD, name=FIELD_POSITION, value=POSITION),
        ),
    ),
    CommentWriteCase(
        operation_id=OP_ADD_NOTE_TO_A_MERGE_REQUEST_THREAD,
        method=METHOD_POST,
        path_values=(*MERGE_REQUEST_IID_VALUE, *DISCUSSION_ID_VALUE),
        url=project_url(path=f"{MERGE_REQUEST_PATH}/discussions/{DISCUSSION_ID}/notes"),
        given=(CREATED_AT_GIVEN,),
    ),
    CommentWriteCase(
        operation_id=OP_UPDATE_A_MERGE_REQUEST_THREAD_NOTE,
        method=METHOD_PUT,
        path_values=(*MERGE_REQUEST_IID_VALUE, *DISCUSSION_ID_VALUE, *NOTE_ID_VALUE),
        url=project_url(path=f"{MERGE_REQUEST_PATH}/discussions/{DISCUSSION_ID}/notes/{NOTE_ID}"),
    ),
)
ON_EACH_CALL_CASE = pytest.mark.parametrize(
    argnames="case", argvalues=CALL_CASES, ids=[case.operation_id for case in CALL_CASES]
)


@ON_EACH_CALL_CASE
def test_call_of_a_comment_write_sends_the_marked_text(
    case: CommentWriteCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.2: ``call`` of a comment write whose ``body`` does not carry the comment marker sends the literal marked
    text in its place, the marker in it once, and every other path and body value as given; standard output is the
    forge's reply (UB-3)."""
    reply = note_reply(body=CLAIM_MARKED)
    fake_gitlab.script(method=case.method, url=case.url, body=reply)
    code = run_wrapper(root=project, argv=case.argv(body=CLAIM))
    body = sent_json_body(code=code, fake=fake_gitlab, capsys=capsys, method=case.method, url=case.url, reply=reply)
    assert body == case.members(body=CLAIM_MARKED), (
        f"call {case.operation_id} sent {body!r}, not the literal marked text and the other values as given"
    )
    assert body[FIELD_BODY].count(MARKER_LITERAL) == 1, f"the marker occurs other than once in {body[FIELD_BODY]!r}"


@ON_EACH_CALL_CASE
def test_call_of_a_comment_write_sends_a_marked_text_as_given(
    case: CommentWriteCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.3: ``call`` of a comment write whose ``body`` already carries the comment marker (a note read back and
    sent through an update record, for one) sends it byte for byte, and every other value as given."""
    assert_a_comment_write(operation_id=case.operation_id)
    reply = note_reply(body=CLAIM_MARKED)
    fake_gitlab.script(method=case.method, url=case.url, body=reply)
    code = run_wrapper(root=project, argv=case.argv(body=CLAIM_MARKED))
    body = sent_json_body(code=code, fake=fake_gitlab, capsys=capsys, method=case.method, url=case.url, reply=reply)
    assert body == case.members(body=CLAIM_MARKED), (
        f"call {case.operation_id} sent {body!r}, not the already-marked text byte for byte and the other values as "
        "given"
    )


# --- UB-2, UB-4, UB-1: what stays as it is --------------------------------------------------------------------------


def test_a_thread_note_update_that_only_resolves_sends_no_body(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-2: ``call create#update-a-merge-request-thread-note -F resolved=true`` sends ``{"resolved": true}``, a body
    without ``body``; standard output is the forge's reply (UB-3)."""
    url = project_url(path=f"{MERGE_REQUEST_PATH}/discussions/{DISCUSSION_ID}/notes/{NOTE_ID}")
    reply = {FIELD_ID: NOTE_ID, FIELD_RESOLVED: True}
    fake_gitlab.script(method=METHOD_PUT, url=url, body=reply)
    argv = [CALL, OP_UPDATE_A_MERGE_REQUEST_THREAD_NOTE]
    for name, value in (*MERGE_REQUEST_IID_VALUE, *DISCUSSION_ID_VALUE, *NOTE_ID_VALUE):
        argv += [OPTION_PATH, f"{name}{ASSIGNMENT_SEPARATOR}{value}"]
    argv += [OPTION_FIELD, f"{FIELD_RESOLVED}{ASSIGNMENT_SEPARATOR}{json.dumps(obj=True)}"]
    code = run_wrapper(root=project, argv=argv)
    body = sent_json_body(code=code, fake=fake_gitlab, capsys=capsys, method=METHOD_PUT, url=url, reply=reply)
    assert body == {FIELD_RESOLVED: True}, f"the resolving update sent {body!r}"
    assert FIELD_BODY not in body, f"the resolving update sent a {FIELD_BODY} member: {body!r}"


def test_call_still_refuses_the_merge_request_note(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    """UB-4: ``call plan#create-a-merge-request-note -f body=x`` stays gated: exit 2, its message, no request."""
    # Answer whatever comes, so a request sent is judged by the oracle below, not by the fake's unscripted error.
    fake_gitlab.script_next(body={})
    argv = [
        CALL,
        OP_CREATE_A_MERGE_REQUEST_NOTE,
        OPTION_PATH,
        f"{PATH_MERGE_REQUEST_IID}{ASSIGNMENT_SEPARATOR}{MERGE_REQUEST_IID}",
        OPTION_RAW_FIELD,
        f"{FIELD_BODY}{ASSIGNMENT_SEPARATOR}{PLAIN_BODY}",
    ]
    code = run_wrapper(root=project, argv=argv)
    captured = capsys.readouterr()
    assert code == EXIT_REFUSED, f"the gated call exits {EXIT_REFUSED}, got {code}; stderr:\n{captured.err}"
    assert sent(fake=fake_gitlab) == [], "the gated call sends no request"
    assert captured.out == "", f"the refusal prints nothing on standard output:\n{captured.out}"
    messages = error_messages(caplog=caplog)
    assert GATED_REFUSAL in messages, f"the refusal is logged as before, {GATED_REFUSAL!r}; logged: {messages!r}"


def test_issue_create_sends_its_description_as_given(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1: ``issue create --description`` is not a comment write; its title and description go as given."""
    url = project_url(path="/issues")
    reply = {FIELD_IID: 9, FIELD_TITLE: ISSUE_TITLE, FIELD_DESCRIPTION: ISSUE_DESCRIPTION}
    fake_gitlab.script(method=METHOD_POST, url=url, body=reply)
    argv = (ISSUE, ISSUE_CREATE, OPTION_TITLE, ISSUE_TITLE, OPTION_DESCRIPTION, ISSUE_DESCRIPTION)
    code = run_wrapper(root=project, argv=argv)
    body = sent_json_body(code=code, fake=fake_gitlab, capsys=capsys, method=METHOD_POST, url=url, reply=reply)
    assert body == {FIELD_TITLE: ISSUE_TITLE, FIELD_DESCRIPTION: ISSUE_DESCRIPTION}, (
        f"issue create sent {body!r}, not its title and description as given"
    )


def test_call_of_a_snippet_note_sends_its_body_as_given(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-1: ``call plan#create-a-snippet-note -f body=x``, a record outside the set that declares ``body``, sends its
    text as given."""
    url = project_url(path=f"/snippets/{SNIPPET_ID}/notes")
    reply = {FIELD_ID: NOTE_ID, FIELD_BODY: PLAIN_BODY}
    fake_gitlab.script(method=METHOD_POST, url=url, body=reply)
    argv = [
        CALL,
        OP_CREATE_A_SNIPPET_NOTE,
        OPTION_PATH,
        f"{PATH_SNIPPET_ID}{ASSIGNMENT_SEPARATOR}{SNIPPET_ID}",
        OPTION_RAW_FIELD,
        f"{FIELD_BODY}{ASSIGNMENT_SEPARATOR}{PLAIN_BODY}",
    ]
    code = run_wrapper(root=project, argv=argv)
    body = sent_json_body(code=code, fake=fake_gitlab, capsys=capsys, method=METHOD_POST, url=url, reply=reply)
    assert body == {FIELD_BODY: PLAIN_BODY}, f"the snippet note sent {body!r}, not its text as given"
