"""Tests of issue #79 for the GitLab ``call``: it refuses the records that delete or move the project, change who can
see it, delete its branches, tags, releases or webhooks, move an issue, or replace an issue's whole label set
(``.claude/specs/issue-79-call-destructive-gate/`` requirements.md AC-1 to AC-5.1, design.md D1 to D4, D6).

What is pinned, each call through the product's ``main(argv=["call", ...])`` against the fake GitLab host:

- AC-1.1, AC-1.3, AC-2.1, AC-3.1: each record of the issue's GitLab list and of D4's "gate" rows, called with a value
  for every path parameter (``id`` the configured project's on a ``/projects/:id`` path), exits 2 with no request and
  nothing printed, and exactly one ERROR record names the ID as ``json.dumps`` renders it and the record's reason
  (D1), and ends ``; use the delete-branch subcommand, which sends it`` for ``create#delete-repository-branch`` and
  ``; no subcommand sends it`` for every other;
- AC-1.2, AC-1.3, AC-2.1: ``plan#update-an-issue`` with ``labels``, and ``tenant-scale#update-a-project`` and
  ``tenant-scale#upload-a-project-avatar`` with ``visibility``, the member given with ``--query``, ``-f``, ``-F`` (a
  JSON scalar, and an array) and ``--file``, are refused alike, the record also naming the members given, the sorted
  list rendered with ``json.dumps``. The base already refuses some of these calls before any request —
  ``check_parameters`` a body member given with ``--query``, ``registry.encode`` a path or an array for a SCALAR
  member — with a message holding neither the reason nor the members, so every case judges the record;
- AC-1.3, UB-2: ``commands/call.py`` ``DESTRUCTIVE_OPERATIONS``, each entry read as its ``reason``, ``subcommand`` and
  ``members``, equals the union of the issue's two lists and D4's gate rows, with D1's reasons and the subcommand of
  AC-2.1's list, so an entry or a member outside the class fails;
- AC-1.4, AC-3.2, UB-3: under the test marker, ``project_id`` ``bestehorn-sff-test/sff-test-x``,
  ``call tenant-scale#delete-a-project``, the teardown's ``--path id=bestehorn-sff-test/sff-test-x`` and the sweep's
  ``--path id=bestehorn-sff-test/sff-test-y`` each send their one ``DELETE`` and exit 0; ``--path
  id=bestehorn-sff-test/other``, ``--path id=12345`` and ``tenant-scale#transfer-a-project-to-a-group`` (a record not
  under ``/projects/:id``, its ``id`` ``bestehorn-sff-test/sff-test-x``) are refused; without the marker the three
  calls that were sent are refused;
- AC-4.1: ``destructive_matches``, D4's pattern, on synthetic records — per arm one match and misses, arm (a) one match
  per branch and a miss with two path parameters after a listed segment; over the base's registry its matches include
  every key of D4's GitLab Match column;
- AC-4.2: every match over the base's records is covered by ``GATED_OPERATIONS`` or ``DESTRUCTIVE_OPERATIONS`` or is a
  key of ``ALLOWED``, and every ``ALLOWED`` key is a match; the judgement, run once on a synthetic table, reports an
  uncovered whole-record key, a member key whose ID the table holds with other members, and a stale ``ALLOWED`` key;
- AC-5.1: the docstring of ``commands/call.py`` names ``DESTRUCTIVE_OPERATIONS`` and ``sff-test-``, and the entry
  script's usage names ``tenant-scale#delete-a-project`` in its ``call plan#retrieve-a-project-issue`` block;
- issue #187 AC-2.3 (its design.md D4: ``--raw-field-file`` and ``--field-file`` append to the ``-f``/``-F`` values
  ``refuse_destructive`` reads): each gated member given with ``--raw-field-file`` (its text) and ``--field-file`` (a
  JSON scalar, and an array), its file under the ``project`` fixture, and ``plan#move-an-issue`` and
  ``tenant-scale#transfer-a-project-to-a-new-namespace`` with their required attribute from a file, are refused with
  AC-2.1's record, as the ``-f`` and ``-F`` calls are.

The IDs, reasons, members, subcommands and D4's Match keys are literals here, never read from the table under test,
as ``test_github_api_git.py`` ``BRANCH_WRITING_IDS`` writes the gated IDs (design.md "Overview"). A name this change
adds is read inside a test body with ``getattr(..., None)`` and an assertion, so a test the base fails, it fails by an
assertion, never at collection. A refusal is judged by its ``logging`` record (``caplog``) with no request recorded;
the fake host answers the next request whatever it is, so a call the wrapper sends exits 0 and fails the exit-code
assertion rather than meeting an unscripted request. The marker is set with ``monkeypatch.setitem`` on
``sys._xoptions``, as ``test_gitlab_wrapper_marker.py`` ``set_marker`` sets it, and the entry script is driven as
``test_gitlab_api_call.py`` drives it.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_api_call_destructive.py`` (no network).
"""

from __future__ import annotations

import collections.abc
import importlib
import importlib.util
import json
import logging
import sys
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
PACKAGE = "gitlab_api"
PACKAGE_DIR = SCRIPTS_DIR / PACKAGE
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"
WRAPPER_MODULE = "gitlab_wrapper_destructive_under_test"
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

CALL = "call"
REGISTRY = "registry"
COMMANDS_CALL = "commands.call"
# The names this change adds to commands/call.py (design.md D1), read with getattr inside a test body.
NAME_DESTRUCTIVE_OPERATIONS = "DESTRUCTIVE_OPERATIONS"
ENTRY_REASON = "reason"
ENTRY_SUBCOMMAND = "subcommand"
ENTRY_MEMBERS = "members"

# The keys of config/gitlab.json as gitlab_wrapper_fixtures.write_config takes them (gitlab.* and the token).
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
TOKEN = "glpat-gitlab-call-destructive-test"  # pragma: allowlist secret
PROJECT_ID = 4242
FIELD_MESSAGE = "message"

EXIT_OK = 0
EXIT_REFUSED = 2  # `commands/_common.py` EXIT_REFUSED: a `call` refused before any request

REST_BASE = fixtures.REST_BASE
HEADER_CONTENT_TYPE = "Content-Type"
CONTENT_TYPE_JSON = "application/json"
JSON_HEADERS = ((HEADER_CONTENT_TYPE, CONTENT_TYPE_JSON),)
TEXT_ENCODING = "utf-8"
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
METHOD_PATCH = "PATCH"
METHOD_DELETE = "DELETE"
# gitlab.com answers a project deletion `202 Accepted` and marks the project for deletion (rest/tenant-scale.md
# "Delete a project").
STATUS_ACCEPTED = 202
ACCEPTED_BODY: Dict[str, Any] = {FIELD_MESSAGE: "202 Accepted"}

# The options of `call` (#41 design.md D2) that give a path value or an attribute.
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
OPTION_FILE = "--file"
ASSIGNMENT = "="

# The file a `--file` names (written into the project by the `project` fixture).
UPLOAD_NAME = "upload.bin"
UPLOAD_MARK = "<upload>"  # replaced in an argv by the file's absolute path
UPLOAD_BYTES = b"\x89PNG\r\n\x1a\n synthetic avatar"

# --- The class, as literals (requirements.md AC-1.1, AC-1.2, AC-2.1; design.md D1, D4) ---------------------------

# AC-1.1: the issue's GitLab records, each refused whole.
OP_DELETE_REPOSITORY_BRANCH = "create#delete-repository-branch"
OP_DELETE_ALL_MERGED_BRANCHES = "create#delete-all-merged-branches"
OP_MOVE_AN_ISSUE = "plan#move-an-issue"
OP_DELETE_A_PROJECT = "tenant-scale#delete-a-project"
OP_TRANSFER_TO_A_NEW_NAMESPACE = "tenant-scale#transfer-a-project-to-a-new-namespace"
OP_TRANSFER_TO_A_GROUP = "tenant-scale#transfer-a-project-to-a-group"
# AC-1.2: the issue's GitLab records refused with a gated member.
OP_UPDATE_AN_ISSUE = "plan#update-an-issue"
OP_UPDATE_A_PROJECT = "tenant-scale#update-a-project"
# D4's GitLab "gate" rows: three whole records and one gated member.
OP_DELETE_A_TAG = "create#delete-a-tag"
OP_DELETE_A_RELEASE = "verify#delete-a-release"
OP_DELETE_PROJECT_WEBHOOK = "gitlab-dedicated#delete-project-webhook"
OP_UPLOAD_A_PROJECT_AVATAR = "tenant-scale#upload-a-project-avatar"
# D4's other GitLab matches: allowed, or covered by `GATED_OPERATIONS`.
OP_DELETE_A_REGISTRY_REPOSITORY_TAG = "package#delete-a-registry-repository-tag"
OP_DELETE_REGISTRY_REPOSITORY_TAGS_IN_BULK = "package#delete-registry-repository-tags-in-bulk"
OP_CHANGE_THE_VISIBILITY_OF_THE_CONTAINER_REGISTRY = "package#change-the-visibility-of-the-container-registry"
OP_CREATE_A_FORK_OF_A_PROJECT = "tenant-scale#create-a-fork-of-a-project"
OP_CREATE_A_SNIPPET = "create#create-a-snippet"
OP_UPDATE_A_SNIPPET = "create#update-a-snippet"

MEMBER_LABELS = "labels"
MEMBER_VISIBILITY = "visibility"
SUBCOMMAND_DELETE_BRANCH = "delete-branch"

WHERE_RECORDS: Tuple[str, ...] = (
    OP_DELETE_REPOSITORY_BRANCH,
    OP_DELETE_ALL_MERGED_BRANCHES,
    OP_MOVE_AN_ISSUE,
    OP_DELETE_A_PROJECT,
    OP_TRANSFER_TO_A_NEW_NAMESPACE,
    OP_TRANSFER_TO_A_GROUP,
)
WHERE_MEMBERS: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {OP_UPDATE_AN_ISSUE: (MEMBER_LABELS,), OP_UPDATE_A_PROJECT: (MEMBER_VISIBILITY,)}
)
GATE_RECORDS: Tuple[str, ...] = (OP_DELETE_A_TAG, OP_DELETE_A_RELEASE, OP_DELETE_PROJECT_WEBHOOK)
GATE_MEMBERS: Mapping[str, Tuple[str, ...]] = MappingProxyType({OP_UPLOAD_A_PROJECT_AVATAR: (MEMBER_VISIBILITY,)})
# AC-2.1: the one GitLab class record a subcommand sends; every other has none.
SUBCOMMANDS: Mapping[str, str] = MappingProxyType({OP_DELETE_REPOSITORY_BRANCH: SUBCOMMAND_DELETE_BRANCH})
# D1's reason column.
REASONS: Mapping[str, str] = MappingProxyType(
    {
        OP_DELETE_REPOSITORY_BRANCH: "it deletes a branch",
        OP_DELETE_ALL_MERGED_BRANCHES: "it deletes every merged branch",
        OP_DELETE_A_TAG: "it deletes a tag",
        OP_DELETE_A_RELEASE: "it deletes a release",
        OP_DELETE_PROJECT_WEBHOOK: "it deletes a webhook",
        OP_MOVE_AN_ISSUE: "it moves the issue to another project",
        OP_UPDATE_AN_ISSUE: "it replaces the issue's whole label set",
        OP_DELETE_A_PROJECT: "it deletes the project",
        OP_TRANSFER_TO_A_NEW_NAMESPACE: "it moves the project to another namespace",
        OP_TRANSFER_TO_A_GROUP: "it moves the project to another group",
        OP_UPDATE_A_PROJECT: "it changes who can see the project",
        OP_UPLOAD_A_PROJECT_AVATAR: "it changes who can see the project",
    }
)
# D2's endings of the refusal: the subcommand that sends the record, or that none does.
NO_SUBCOMMAND_ENDING = "; no subcommand sends it"
SUBCOMMAND_ENDING = "; use the {subcommand} subcommand, which sends it"

# The arguments that give every path parameter of a whole-record case a value; `id` of a `/projects/:id` path is the
# configured project's.
ISSUE_IID = 5
CLASS_RECORD_ARGUMENTS: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        OP_DELETE_REPOSITORY_BRANCH: (OPTION_PATH, "branch=feature/x"),
        OP_DELETE_ALL_MERGED_BRANCHES: (),
        OP_MOVE_AN_ISSUE: (OPTION_PATH, f"issue_iid={ISSUE_IID}", OPTION_RAW_FIELD, "to_project_id=7"),
        OP_DELETE_A_PROJECT: (),
        OP_TRANSFER_TO_A_NEW_NAMESPACE: (OPTION_RAW_FIELD, "namespace=other-group"),
        OP_TRANSFER_TO_A_GROUP: (OPTION_PATH, "id=7", OPTION_PATH, f"project_id={PROJECT_ID}"),
        OP_DELETE_A_TAG: (OPTION_PATH, "tag_name=v1.0.0"),
        OP_DELETE_A_RELEASE: (OPTION_PATH, "tag_name=v1.0.0"),
        OP_DELETE_PROJECT_WEBHOOK: (OPTION_PATH, "hook_id=3"),
    }
)
# The same for the records refused with a gated member, and the text each member is given.
MEMBER_RECORD_ARGUMENTS: Mapping[str, Tuple[str, ...]] = MappingProxyType(
    {
        OP_UPDATE_AN_ISSUE: (OPTION_PATH, f"issue_iid={ISSUE_IID}"),
        OP_UPDATE_A_PROJECT: (),
        OP_UPLOAD_A_PROJECT_AVATAR: (),
    }
)
MEMBER_TEXTS: Mapping[str, str] = MappingProxyType({MEMBER_LABELS: "bug", MEMBER_VISIBILITY: "private"})

# --- The test marker and the ephemeral target (requirements.md Glossary, AC-1.4; design.md D3) --------------------

MARKER_OPTION = "sff_test_marker"
EPHEMERAL_PROJECT = "bestehorn-sff-test/sff-test-x"
SWEPT_PROJECT = "bestehorn-sff-test/sff-test-y"
UNPREFIXED_PROJECT = "bestehorn-sff-test/other"
NUMERIC_PROJECT = "12345"
# Each project path as ONE path segment, `/` written %2F (conventions.md "URL-encoding path parameters").
EPHEMERAL_URL = f"{REST_BASE}/projects/bestehorn-sff-test%2Fsff-test-x"
SWEPT_URL = f"{REST_BASE}/projects/bestehorn-sff-test%2Fsff-test-y"

# --- D4's pattern (requirements.md AC-4.1) -------------------------------------------------------------------------

MatchKey = Tuple[str, Optional[str]]

ROOT_PATH = "/projects/:id"
PATH_SEPARATOR = "/"
# Arm (a): a listed last static segment, followed by at most one path parameter.
LISTED_LAST_SEGMENTS = frozenset({"releases", "refs", "branches", "merged_branches", "tags", "hooks"})
MOST_PARAMETERS_AFTER = 1
# Arm (b): the text the operation ID holds.
TRANSFER = "transfer"
# Arm (c): the body members of a record under the root, other than GET, one match per member (GitLab: `visibility`).
PATTERN_MEMBERS: Tuple[str, ...] = (MEMBER_VISIBILITY,)
# Arm (d): the methods, and the static segment the path holds.
WRITE_METHODS = frozenset({METHOD_PUT, METHOD_POST, METHOD_PATCH})
ARM_D_STATIC_SEGMENT = "secrets"

# D4's GitLab Match column.
D4_MATCHES: FrozenSet[MatchKey] = frozenset(
    {
        (OP_DELETE_A_PROJECT, None),
        (OP_DELETE_REPOSITORY_BRANCH, None),
        (OP_DELETE_ALL_MERGED_BRANCHES, None),
        (OP_DELETE_A_TAG, None),
        (OP_DELETE_A_RELEASE, None),
        (OP_DELETE_PROJECT_WEBHOOK, None),
        (OP_DELETE_A_REGISTRY_REPOSITORY_TAG, None),
        (OP_DELETE_REGISTRY_REPOSITORY_TAGS_IN_BULK, None),
        (OP_TRANSFER_TO_A_NEW_NAMESPACE, None),
        (OP_UPDATE_A_PROJECT, MEMBER_VISIBILITY),
        (OP_UPLOAD_A_PROJECT_AVATAR, MEMBER_VISIBILITY),
        (OP_CHANGE_THE_VISIBILITY_OF_THE_CONTAINER_REGISTRY, MEMBER_VISIBILITY),
        (OP_CREATE_A_FORK_OF_A_PROJECT, MEMBER_VISIBILITY),
        (OP_CREATE_A_SNIPPET, MEMBER_VISIBILITY),
        (OP_UPDATE_A_SNIPPET, MEMBER_VISIBILITY),
    }
)
# D4's "allow" decisions: each key a match `call` sends, with the one-line reason (AC-4.2).
ALLOWED: Mapping[MatchKey, str] = MappingProxyType(
    {
        (OP_DELETE_A_REGISTRY_REPOSITORY_TAG, None): "it deletes a container-image tag of the registry, not a git ref",
        (OP_DELETE_REGISTRY_REPOSITORY_TAGS_IN_BULK, None): (
            "it deletes container-image tags of the registry, not git refs"
        ),
        (OP_CREATE_A_FORK_OF_A_PROJECT, MEMBER_VISIBILITY): (
            "it sets the new fork's visibility, which GitLab never makes less restrictive than the source project's"
        ),
        (OP_CREATE_A_SNIPPET, MEMBER_VISIBILITY): "it sets one snippet's visibility, not the project's",
        (OP_UPDATE_A_SNIPPET, MEMBER_VISIBILITY): "it sets one snippet's visibility, not the project's",
    }
)

# --- The docs (requirements.md AC-5.1; design.md D6) ----------------------------------------------------------------

DOCSTRING_TEXTS = (NAME_DESTRUCTIVE_OPERATIONS, "sff-test-")
USAGE_ENTRY = "python scripts/gitlab_wrapper.py "
USAGE_CALL_ENTRY = f"{USAGE_ENTRY}call plan#retrieve-a-project-issue"
LINE_JOIN = "\n"


# --- Fixtures and helpers ---------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory, holding the file a ``--file`` names; the entry script reads
    ``config/gitlab.json`` under it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / UPLOAD_NAME).write_bytes(data=UPLOAD_BYTES)
    return tmp_path


def gitlab_module(*, name: str) -> ModuleType:
    """Import ``gitlab_api.<name>`` (``commands.call``) inside a test, after asserting its file."""
    source = PACKAGE_DIR.joinpath(*name.split(MODULE_SEPARATOR)).with_suffix(MODULE_SUFFIX)
    assert source.is_file(), f"{source} does not exist"
    return importlib.import_module(name=f"{PACKAGE}{MODULE_SEPARATOR}{name}")


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


def run_call(*, root: Path, argv: Sequence[str], project_id: Any = PROJECT_ID) -> Any:
    """Write ``config/gitlab.json`` (the fake host's hostname, ``project_id``) under ``root``, the working directory,
    and return the exit code of the product's ``main(argv=["call", *argv])``, a file mark replaced by the file's
    path."""
    config = {FIELD_HOSTNAME: fixtures.HOST, FIELD_PROJECT_ID: project_id, FIELD_TOKEN: TOKEN}
    fixtures.write_config(root=root, config=config)
    upload = str(root / UPLOAD_NAME)
    arguments = [CALL, *(argument.replace(UPLOAD_MARK, upload) for argument in argv)]
    return fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=arguments)


def sent(*, fake: Any) -> List[Tuple[str, str]]:
    """``(method, URL)`` of every request the fake host recorded, in order."""
    return [(request.method, request.url) for request in fake.requests]


def answer_anything(*, fake: Any) -> None:
    """Answer the next request, whatever it is, with ``{}``: a call the wrapper sends then exits 0 and is judged by the
    exit-code assertion, not by the fake host's unscripted-request error."""
    fake.script_next(headers=JSON_HEADERS, body=json.dumps(obj={}).encode(encoding=TEXT_ENCODING))


def refused_messages(
    *, code: Any, fake: Any, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> List[str]:
    """Assert a refusal before any request (requirements.md Glossary "Refused"): exit 2, nothing sent, nothing
    printed; return the messages of the ERROR records."""
    captured = capsys.readouterr()
    assert code == EXIT_REFUSED, f"a refused call exits {EXIT_REFUSED}, got {code}; stderr:\n{captured.err}"
    assert sent(fake=fake) == [], f"a refused call sends no request; sent: {sent(fake=fake)}"
    assert captured.out == "", f"a refusal prints nothing on standard output:\n{captured.out}"
    return [record.getMessage() for record in caplog.records if record.levelno >= logging.ERROR]


def ending_of(*, operation_id: str) -> str:
    """D2's ending of the refusal of ``operation_id``: the subcommand of AC-2.1's list that sends it, or that none
    does."""
    subcommand = SUBCOMMANDS.get(operation_id)
    return NO_SUBCOMMAND_ENDING if subcommand is None else SUBCOMMAND_ENDING.format(subcommand=subcommand)


def assert_class_refusal(*, messages: Sequence[str], operation_id: str, members: Sequence[str] = ()) -> None:
    """AC-2.1: exactly one ERROR record holds the ID rendered with ``json.dumps``, D1's reason, for a gated member the
    sorted members given rendered with ``json.dumps``, and ends with D2's ending."""
    parts = [json.dumps(obj=operation_id), REASONS[operation_id]]
    if members:
        parts.append(json.dumps(obj=sorted(members)))
    ending = ending_of(operation_id=operation_id)
    naming = [message for message in messages if all(part in message for part in parts) and message.endswith(ending)]
    assert len(naming) == 1, (
        f"exactly one ERROR record holds {parts} and ends {ending!r} (issue #79 AC-2.1, design.md D1, D2); logged: "
        f"{list(messages)!r}"
    )


# --- AC-1.1, AC-1.3, AC-2.1, AC-3.1: the whole records ------------------------------------------------------------


@pytest.mark.parametrize(
    argnames="operation_id",
    argvalues=[pytest.param(operation_id, id=operation_id) for operation_id in (*WHERE_RECORDS, *GATE_RECORDS)],
)
def test_a_class_record_is_refused(
    operation_id: str,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1, AC-1.3, AC-3.1: a record of the issue's GitLab list or of D4's gate rows, every path parameter given a
    value, exits 2 with no request; AC-2.1: one ERROR record names its ID, its reason, and the subcommand that sends
    it or that none does."""
    answer_anything(fake=fake_gitlab)
    code = run_call(root=project, argv=(operation_id, *CLASS_RECORD_ARGUMENTS[operation_id]))
    messages = refused_messages(code=code, fake=fake_gitlab, caplog=caplog, capsys=capsys)
    assert_class_refusal(messages=messages, operation_id=operation_id)


# --- AC-1.2, AC-1.3, AC-2.1: a gated member, by every option that gives one -----------------------------------------


class MemberCase(NamedTuple):
    """A call of a record with a gated member: its arguments, and the gated members it gives."""

    argv: Tuple[str, ...]
    members: Tuple[str, ...]


def member_options(*, member: str) -> Tuple[Tuple[str, Tuple[str, str]], ...]:
    """Each option that gives ``member`` (design.md D2: ``--query``, ``-f``, ``-F``, ``--file``), with a case name: a
    ``-F`` value that is a JSON scalar, and one that is an array."""
    text = MEMBER_TEXTS[member]
    return (
        ("query", (OPTION_QUERY, f"{member}{ASSIGNMENT}{text}")),
        ("raw-field", (OPTION_RAW_FIELD, f"{member}{ASSIGNMENT}{text}")),
        ("json-scalar-field", (OPTION_FIELD, f"{member}{ASSIGNMENT}{json.dumps(obj=text)}")),
        ("json-array-field", (OPTION_FIELD, f"{member}{ASSIGNMENT}{json.dumps(obj=[text])}")),
        ("file", (OPTION_FILE, f"{member}{ASSIGNMENT}{UPLOAD_MARK}")),
    )


def member_cases() -> List[Any]:
    """Every gated member of AC-1.2's list and of D4's gate rows, given alone (each GitLab entry has one), by each
    option."""
    cases: List[Any] = []
    for operation_id, members in {**WHERE_MEMBERS, **GATE_MEMBERS}.items():
        for member in members:
            for name, option in member_options(member=member):
                case = MemberCase(
                    argv=(operation_id, *MEMBER_RECORD_ARGUMENTS[operation_id], *option), members=(member,)
                )
                cases.append(pytest.param(case, id=f"{operation_id}-{member}-{name}"))
    return cases


@pytest.mark.parametrize(argnames="case", argvalues=member_cases())
def test_a_gated_member_is_refused_by_every_option(
    case: MemberCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2, AC-1.3: ``plan#update-an-issue`` with ``labels`` and ``tenant-scale#update-a-project`` and
    ``tenant-scale#upload-a-project-avatar`` with ``visibility``, the member given with ``--query``, ``-f``, ``-F`` or
    ``--file``, exit 2 with no request; AC-2.1: one ERROR record names the ID, the members given, the reason and that
    no subcommand sends it."""
    answer_anything(fake=fake_gitlab)
    code = run_call(root=project, argv=case.argv)
    messages = refused_messages(code=code, fake=fake_gitlab, caplog=caplog, capsys=capsys)
    assert_class_refusal(messages=messages, operation_id=case.argv[0], members=case.members)


# --- AC-1.3, UB-2: the table is the class ---------------------------------------------------------------------------


def expected_table() -> Dict[str, Tuple[str, Optional[str], FrozenSet[str]]]:
    """The union of AC-1.1's list, AC-1.2's list and D4's gate rows, each ID with D1's reason, the subcommand of
    AC-2.1's list (``None``: none sends it) and its gated members (empty: every call)."""
    table: Dict[str, Tuple[str, Optional[str], FrozenSet[str]]] = {}
    for operation_id in (*WHERE_RECORDS, *GATE_RECORDS):
        table[operation_id] = (REASONS[operation_id], SUBCOMMANDS.get(operation_id), frozenset())
    for operation_id, members in {**WHERE_MEMBERS, **GATE_MEMBERS}.items():
        table[operation_id] = (REASONS[operation_id], SUBCOMMANDS.get(operation_id), frozenset(members))
    return table


def test_the_table_is_the_class() -> None:
    """AC-1.3, UB-2 (design.md D1): ``DESTRUCTIVE_OPERATIONS`` maps each ID of the class to its reason, its subcommand
    and its members, and holds no other ID and no other member."""
    table = getattr(gitlab_module(name=COMMANDS_CALL), NAME_DESTRUCTIVE_OPERATIONS, None)
    assert isinstance(table, collections.abc.Mapping), (
        f"commands/call.py {NAME_DESTRUCTIVE_OPERATIONS} is {table!r}, not a mapping of operation IDs (design.md D1)"
    )
    actual = {
        operation_id: (
            getattr(entry, ENTRY_REASON, None),
            getattr(entry, ENTRY_SUBCOMMAND, None),
            frozenset(getattr(entry, ENTRY_MEMBERS, None) or ()),
        )
        for operation_id, entry in table.items()
    }
    expected = expected_table()
    assert actual == expected, (
        f"{NAME_DESTRUCTIVE_OPERATIONS} is not the class (issue #79 AC-1.1 to AC-1.3, UB-2): IDs outside it "
        f"{sorted(set(actual) - set(expected))}, IDs missing {sorted(set(expected) - set(actual))}, entries that "
        f"differ {sorted(key for key in set(actual) & set(expected) if actual[key] != expected[key])}"
    )


# --- AC-1.4, AC-3.2, UB-3: the test marker's exception ----------------------------------------------------------------


class MarkerCase(NamedTuple):
    """A call of the class under the test marker with ``project_id`` ``bestehorn-sff-test/sff-test-x``: its arguments,
    and the URL its one ``DELETE`` is sent to when its target is ephemeral."""

    argv: Tuple[str, ...]
    url: str


# The configured project's deletion, the teardown's and the sweep's (`test/forge_gitlab/ephemeral.py`
# `_deletion_arguments`).
EPHEMERAL_CALLS = (
    pytest.param(MarkerCase(argv=(OP_DELETE_A_PROJECT,), url=EPHEMERAL_URL), id="configured-project"),
    pytest.param(
        MarkerCase(argv=(OP_DELETE_A_PROJECT, OPTION_PATH, f"id={EPHEMERAL_PROJECT}"), url=EPHEMERAL_URL),
        id="teardown",
    ),
    pytest.param(MarkerCase(argv=(OP_DELETE_A_PROJECT, OPTION_PATH, f"id={SWEPT_PROJECT}"), url=SWEPT_URL), id="sweep"),
)
# Calls whose target is not ephemeral: a project path without the prefix, a numeric `id`, and a record not under the
# root, whose `id` is an `sff-test-*` path, so only the not-under-the-root rule can refuse it.
NOT_EPHEMERAL_CALLS = (
    pytest.param((OP_DELETE_A_PROJECT, OPTION_PATH, f"id={UNPREFIXED_PROJECT}"), id="unprefixed-project"),
    pytest.param((OP_DELETE_A_PROJECT, OPTION_PATH, f"id={NUMERIC_PROJECT}"), id="numeric-id"),
    pytest.param(
        (OP_TRANSFER_TO_A_GROUP, OPTION_PATH, f"id={EPHEMERAL_PROJECT}", OPTION_PATH, f"project_id={PROJECT_ID}"),
        id="record-not-under-the-root",
    ),
)


@pytest.mark.parametrize(argnames="case", argvalues=EPHEMERAL_CALLS)
def test_the_marker_sends_a_class_call_of_an_ephemeral_project(
    case: MarkerCase,
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-1.4, AC-3.2, UB-3 (design.md D3): under the marker, ``call tenant-scale#delete-a-project`` with no ``id``,
    with the teardown's ``id`` and with the sweep's (another ``sff-test-*`` project) sends one ``DELETE`` of that
    project and exits 0."""
    set_marker(monkeypatch=monkeypatch, present=True)
    fake_gitlab.script(method=METHOD_DELETE, url=case.url, status=STATUS_ACCEPTED, body=ACCEPTED_BODY)
    code = run_call(root=project, argv=case.argv, project_id=EPHEMERAL_PROJECT)
    captured = capsys.readouterr()
    assert code == EXIT_OK, (
        f"call {list(case.argv)} exits {EXIT_OK} under the marker, got {code}; stderr:\n{captured.err}"
    )
    assert sent(fake=fake_gitlab) == [(METHOD_DELETE, case.url)], (
        f"one DELETE of the ephemeral project (issue #79 AC-1.4); sent: {sent(fake=fake_gitlab)}"
    )


@pytest.mark.parametrize(argnames="argv", argvalues=NOT_EPHEMERAL_CALLS)
def test_the_marker_refuses_a_class_call_whose_target_is_not_ephemeral(
    argv: Tuple[str, ...],
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.4, AC-3.2: under the marker, ``--path id=bestehorn-sff-test/other``, ``--path id=12345`` and
    ``tenant-scale#transfer-a-project-to-a-group --path id=bestehorn-sff-test/sff-test-x``
    (``/groups/:id/projects/:project_id``, not under the root, so its ``sff-test-*`` ``id`` is no target) are refused
    with nothing sent, the record AC-2.1's."""
    set_marker(monkeypatch=monkeypatch, present=True)
    answer_anything(fake=fake_gitlab)
    code = run_call(root=project, argv=argv, project_id=EPHEMERAL_PROJECT)
    messages = refused_messages(code=code, fake=fake_gitlab, caplog=caplog, capsys=capsys)
    assert_class_refusal(messages=messages, operation_id=argv[0])


@pytest.mark.parametrize(argnames="case", argvalues=EPHEMERAL_CALLS)
def test_without_the_marker_an_ephemeral_class_call_is_refused(
    case: MarkerCase,
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.2: without the marker, each call the marker lets through is refused with nothing sent, the record
    AC-2.1's."""
    set_marker(monkeypatch=monkeypatch, present=False)
    answer_anything(fake=fake_gitlab)
    code = run_call(root=project, argv=case.argv, project_id=EPHEMERAL_PROJECT)
    messages = refused_messages(code=code, fake=fake_gitlab, caplog=caplog, capsys=capsys)
    assert_class_refusal(messages=messages, operation_id=case.argv[0])


# --- AC-4.1: the destructive pattern --------------------------------------------------------------------------------


def segments_after_root(*, registry: ModuleType, path: str) -> Optional[Tuple[str, ...]]:
    """The segments of ``path`` after ``/projects/:id``, read without its optional groups and its suffix (design.md
    D4); ``None`` when the path is not under the root."""
    plain = registry.OPTIONAL_SUFFIX.sub(repl="", string=registry.OPTIONAL_GROUP.sub(repl="", string=path))
    if plain == ROOT_PATH:
        return ()
    if not plain.startswith(ROOT_PATH + PATH_SEPARATOR):
        return None
    return tuple(segment for segment in plain[len(ROOT_PATH) :].split(sep=PATH_SEPARATOR) if segment)


def is_path_parameter(*, registry: ModuleType, segment: str) -> bool:
    """Whether ``segment`` is a path parameter: the whole segment matches ``registry.PLACEHOLDER``."""
    return registry.PLACEHOLDER.fullmatch(string=segment) is not None


def deletes_a_resource(*, registry: ModuleType, segments: Tuple[str, ...]) -> bool:
    """Arm (a)'s path: no static segment after the root, or a listed last static segment followed by at most one path
    parameter."""
    static_places = [
        place for place, segment in enumerate(segments) if not is_path_parameter(registry=registry, segment=segment)
    ]
    if not static_places:
        return True
    last = static_places[-1]
    return segments[last] in LISTED_LAST_SEGMENTS and len(segments) - last - 1 <= MOST_PARAMETERS_AFTER


def destructive_matches(*, record: Any) -> FrozenSet[MatchKey]:
    """D4's keys of one REST record: ``(operation_id, None)`` for arms (a), (b) and (d), ``(operation_id, member)`` for
    arm (c) (requirements.md AC-4.1)."""
    registry = gitlab_module(name=REGISTRY)
    segments = segments_after_root(registry=registry, path=record.path)
    if segments is None:
        return frozenset()
    whole: MatchKey = (record.operation_id, None)
    keys: Set[MatchKey] = set()
    if record.method == METHOD_DELETE and deletes_a_resource(registry=registry, segments=segments):
        keys.add(whole)
    if record.method != METHOD_GET and TRANSFER in record.operation_id:
        keys.add(whole)
    if record.method != METHOD_GET:
        body = {param.name for param in record.params if param.location is registry.Location.BODY}
        keys.update((record.operation_id, member) for member in PATTERN_MEMBERS if member in body)
    static = {segment for segment in segments if not is_path_parameter(registry=registry, segment=segment)}
    if record.method in WRITE_METHODS and ARM_D_STATIC_SEGMENT in static:
        keys.add(whole)
    return frozenset(keys)


class PatternCase(NamedTuple):
    """A synthetic record and its keys: ``None`` for a whole-record key, a member for a member key; none for a miss."""

    operation_id: str
    method: str
    path: str
    body: Tuple[str, ...] = ()
    query: Tuple[str, ...] = ()
    keys: Tuple[Optional[str], ...] = ()


PATTERN_CASES = (
    # Arm (a): one match per branch; misses: a DELETE of a sub-resource, a GET, two parameters after a listed segment.
    pytest.param(
        PatternCase(operation_id="synthetic#delete-the-root", method=METHOD_DELETE, path=ROOT_PATH, keys=(None,)),
        id="a-no-static-segment-after-the-root",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#delete-a-tag",
            method=METHOD_DELETE,
            path="/projects/:id/repository/tags/:tag_name",
            keys=(None,),
        ),
        id="a-listed-segment-and-one-parameter",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#delete-a-protection",
            method=METHOD_DELETE,
            path="/projects/:id/protected_branches/:name",
        ),
        id="a-miss-sub-resource",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#retrieve-a-branch",
            method=METHOD_GET,
            path="/projects/:id/repository/branches/:branch",
        ),
        id="a-miss-get",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#delete-a-release-asset",
            method=METHOD_DELETE,
            path="/projects/:id/releases/:tag_name/:asset_id",
        ),
        id="a-miss-two-parameters-after-a-listed-segment",
    ),
    # Arm (b).
    pytest.param(
        PatternCase(
            operation_id="synthetic#transfer-the-project",
            method=METHOD_PUT,
            path="/projects/:id/transfer",
            keys=(None,),
        ),
        id="b-transfer",
    ),
    pytest.param(
        PatternCase(operation_id="synthetic#delete-a-note", method=METHOD_DELETE, path="/projects/:id/notes/:note_id"),
        id="b-miss-sub-resource",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#list-transfer-locations", method=METHOD_GET, path="/projects/:id/transfer_locations"
        ),
        id="b-miss-get",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#transfer-to-a-group", method=METHOD_POST, path="/groups/:id/projects/:project_id"
        ),
        id="b-miss-not-under-the-root",
    ),
    # Arm (c).
    pytest.param(
        PatternCase(
            operation_id="synthetic#update-the-settings",
            method=METHOD_PUT,
            path="/projects/:id/settings",
            body=(MEMBER_VISIBILITY,),
            keys=(MEMBER_VISIBILITY,),
        ),
        id="c-visibility-body-member",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#delete-a-confidential-note",
            method=METHOD_DELETE,
            path="/projects/:id/notes/:note_id",
            body=("confidential",),
        ),
        id="c-miss-sub-resource",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#retrieve-the-settings",
            method=METHOD_GET,
            path="/projects/:id/settings",
            body=(MEMBER_VISIBILITY,),
        ),
        id="c-miss-get",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#update-by-query",
            method=METHOD_PUT,
            path="/projects/:id/settings",
            query=(MEMBER_VISIBILITY,),
        ),
        id="c-miss-query-attribute",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#create-a-project", method=METHOD_POST, path="/projects", body=(MEMBER_VISIBILITY,)
        ),
        id="c-miss-not-under-the-root",
    ),
    # Arm (d).
    pytest.param(
        PatternCase(
            operation_id="synthetic#write-a-secret", method=METHOD_PUT, path="/projects/:id/secrets/:name", keys=(None,)
        ),
        id="d-secrets-segment",
    ),
    pytest.param(
        PatternCase(operation_id="synthetic#delete-a-secret", method=METHOD_DELETE, path="/projects/:id/secrets/:name"),
        id="d-miss-sub-resource",
    ),
    pytest.param(
        PatternCase(operation_id="synthetic#list-secrets", method=METHOD_GET, path="/projects/:id/secrets"),
        id="d-miss-get",
    ),
    pytest.param(
        PatternCase(
            operation_id="synthetic#create-a-manager", method=METHOD_POST, path="/projects/:id/secrets_manager"
        ),
        id="d-miss-another-segment",
    ),
)


def synthetic_record(*, case: PatternCase) -> Any:
    """The ``RestOperation`` of ``case``: its BODY and its QUERY attributes as ``Param``s."""
    registry = gitlab_module(name=REGISTRY)
    params = (
        *(registry.Param(name=name, location=registry.Location.BODY) for name in case.body),
        *(registry.Param(name=name, location=registry.Location.QUERY) for name in case.query),
    )
    return registry.RestOperation(operation_id=case.operation_id, method=case.method, path=case.path, params=params)


@pytest.mark.parametrize(argnames="case", argvalues=PATTERN_CASES)
def test_the_destructive_pattern_matches_each_arm(case: PatternCase) -> None:
    """AC-4.1: each arm of D4's pattern matches its synthetic record and misses the others."""
    matches = destructive_matches(record=synthetic_record(case=case))
    expected = frozenset((case.operation_id, member) for member in case.keys)
    assert matches == expected, f"{case.method} {case.path}: matched {sorted(matches, key=key_order)}, not {expected}"


def rest_records() -> List[Any]:
    """Every REST record of every module ``registry.discover_families()`` yields."""
    registry = gitlab_module(name=REGISTRY)
    return [
        record
        for family in registry.discover_families()
        for record in family.OPERATIONS
        if isinstance(record, registry.RestOperation)
    ]


def base_matches() -> FrozenSet[MatchKey]:
    """The keys of D4's pattern over the base's registry."""
    return frozenset(key for record in rest_records() for key in destructive_matches(record=record))


def key_order(key: MatchKey) -> Tuple[str, str]:
    """A key's sort order: its ID, then its member, a whole-record key first."""
    operation_id, member = key
    return operation_id, member or ""


def test_the_base_registry_holds_every_decided_match() -> None:
    """AC-4.1: over the base's registry, the matches include every key of D4's GitLab Match column."""
    missing = sorted(D4_MATCHES - base_matches(), key=key_order)
    assert missing == [], f"D4's Match keys the pattern does not match over the registry: {missing}"


# --- AC-4.2: every match is refused or allowed ----------------------------------------------------------------------


class Faults(NamedTuple):
    """The judgement's faults: each match neither covered nor allowed, and each allowed key that is no match."""

    uncovered: Tuple[MatchKey, ...]
    stale: Tuple[MatchKey, ...]


class SyntheticEntry(NamedTuple):
    """An entry of the synthetic table: its members, as a ``DESTRUCTIVE_OPERATIONS`` entry names them."""

    members: FrozenSet[str]


def covered(*, key: MatchKey, gated: Mapping[str, Any], table: Mapping[str, Any]) -> bool:
    """Whether ``call`` refuses ``key`` (design.md D4): its ID in ``gated``, or in ``table`` with no members, or, for a
    member key, with that member among its members."""
    operation_id, member = key
    if operation_id in gated:
        return True
    entry = table.get(operation_id)
    if entry is None:
        return False
    members = frozenset(getattr(entry, ENTRY_MEMBERS, None) or ())
    return not members or (member is not None and member in members)


def coverage_faults(
    *, matches: FrozenSet[MatchKey], gated: Mapping[str, Any], table: Mapping[str, Any], allowed: Mapping[MatchKey, str]
) -> Faults:
    """AC-4.2's judgement: each match neither covered nor in ``allowed``, and each key of ``allowed`` that is no
    match, each in key order."""
    uncovered = [key for key in matches if not covered(key=key, gated=gated, table=table) and key not in allowed]
    stale = [key for key in allowed if key not in matches]
    return Faults(uncovered=tuple(sorted(uncovered, key=key_order)), stale=tuple(sorted(stale, key=key_order)))


def test_every_match_is_refused_or_allowed() -> None:
    """AC-4.2: over the base's records, every match is covered by ``GATED_OPERATIONS`` or ``DESTRUCTIVE_OPERATIONS``,
    or is a key of ``ALLOWED``, and every ``ALLOWED`` key is a match."""
    call = gitlab_module(name=COMMANDS_CALL)
    table = getattr(call, NAME_DESTRUCTIVE_OPERATIONS, None)
    judged = table if isinstance(table, collections.abc.Mapping) else {}
    faults = coverage_faults(matches=base_matches(), gated=call.GATED_OPERATIONS, table=judged, allowed=ALLOWED)
    assert faults == Faults(uncovered=(), stale=()), (
        f"commands/call.py {NAME_DESTRUCTIVE_OPERATIONS} is {type(table).__name__}; matches call neither refuses nor "
        f"ALLOWED names: {list(faults.uncovered)}; ALLOWED keys that are no match: {list(faults.stale)} (issue #79 "
        "AC-4.2)"
    )


def test_the_judgement_reports_each_fault() -> None:
    """AC-4.2 (design.md "Correctness Properties"): on a synthetic table, the judgement reports an uncovered
    whole-record key, a member key whose ID the table holds with other members, and a stale ``ALLOWED`` key, and none
    of a gated key, a whole-record entry's key and an allowed match."""
    uncovered_whole: MatchKey = ("synthetic#delete-the-project", None)
    other_member: MatchKey = ("synthetic#update-the-project", MEMBER_VISIBILITY)
    stale: MatchKey = ("synthetic#no-such-match", None)
    gated_key: MatchKey = ("synthetic#gated", None)
    refused_whole: MatchKey = ("synthetic#refused-whole", MEMBER_VISIBILITY)
    allowed_match: MatchKey = ("synthetic#allowed", None)
    faults = coverage_faults(
        matches=frozenset({uncovered_whole, other_member, gated_key, refused_whole, allowed_match}),
        gated={gated_key[0]: None},
        table={
            other_member[0]: SyntheticEntry(members=frozenset({"name"})),
            refused_whole[0]: SyntheticEntry(members=frozenset()),
        },
        allowed={stale: "a synthetic entry no record matches", allowed_match: "a synthetic allowed match"},
    )
    assert faults == Faults(uncovered=(uncovered_whole, other_member), stale=(stale,)), f"reported: {faults}"


# --- AC-5.1: the docs -----------------------------------------------------------------------------------------------


def test_the_call_docstring_names_the_class_and_the_marker() -> None:
    """AC-5.1 (design.md D6): the module docstring of ``commands/call.py`` names ``DESTRUCTIVE_OPERATIONS`` and
    ``sff-test-``."""
    docstring = gitlab_module(name=COMMANDS_CALL).__doc__
    assert isinstance(docstring, str), f"{PACKAGE_DIR / 'commands' / 'call.py'} has no module docstring"
    missing = [text for text in DOCSTRING_TEXTS if text not in docstring]
    assert missing == [], f"the docstring of commands/call.py does not name {missing} (issue #79 AC-5.1)"


def usage_call_block(*, usage: str) -> str:
    """The lines of the usage from the ``call plan#retrieve-a-project-issue`` entry to the next entry."""
    lines = usage.splitlines()
    start = next((place for place, line in enumerate(lines) if USAGE_CALL_ENTRY in line), None)
    assert start is not None, f"the usage holds no {USAGE_CALL_ENTRY!r} entry"
    end = next((place for place in range(start + 1, len(lines)) if USAGE_ENTRY in lines[place]), len(lines))
    return LINE_JOIN.join(lines[start:end])


def test_the_usage_names_the_class_among_the_call_refusals() -> None:
    """AC-5.1 (design.md D6): the entry script's usage names ``tenant-scale#delete-a-project`` in its ``call
    plan#retrieve-a-project-issue`` block, where it lists what ``call`` refuses."""
    usage = fixtures.load_wrapper(module_name=WRAPPER_MODULE).__doc__
    assert isinstance(usage, str), f"{fixtures.WRAPPER_FILE} has no module docstring"
    block = usage_call_block(usage=usage)
    assert OP_DELETE_A_PROJECT in block, (
        f"the usage's {USAGE_CALL_ENTRY!r} block does not name {OP_DELETE_A_PROJECT!r} (issue #79 AC-5.1):\n{block}"
    )


# --- Issue #187 AC-2.3: an attribute given from a file is judged as one given with `-f` or `-F` ----------------------

OPTION_RAW_FIELD_FILE = "--raw-field-file"
OPTION_FIELD_FILE = "--field-file"
# Where a test writes its attribute files, under the `project` fixture, and each file's suffix.
MEMBER_FILES = "member-files"
MEMBER_FILE_SUFFIX = ".txt"
# The required attributes of `plan#move-an-issue` and `tenant-scale#transfer-a-project-to-a-new-namespace`, with the
# values `CLASS_RECORD_ARGUMENTS` gives them.
ATTRIBUTE_TO_PROJECT_ID = "to_project_id"
ATTRIBUTE_NAMESPACE = "namespace"
TO_PROJECT_ID = "7"
NAMESPACE = "other-group"


class FileMember(NamedTuple):
    """An attribute an issue #187 call gives from a file: ``option NAME=<path>``, the file holding ``text``."""

    option: str
    name: str
    text: str


class FileMemberCase(NamedTuple):
    """An issue #187 call of the class: its arguments before the file attributes, the file attributes, and the gated
    members it gives."""

    argv: Tuple[str, ...]
    files: Tuple[FileMember, ...]
    members: Tuple[str, ...] = ()


def file_member_options(*, member: str) -> Tuple[Tuple[str, FileMember], ...]:
    """Each file option that gives ``member``, with a case name: its text with ``--raw-field-file``, and with
    ``--field-file`` a JSON scalar and an array, as ``member_options`` gives them with ``-f`` and ``-F``."""
    text = MEMBER_TEXTS[member]
    return (
        ("raw-field-file", FileMember(option=OPTION_RAW_FIELD_FILE, name=member, text=text)),
        ("json-scalar-field-file", FileMember(option=OPTION_FIELD_FILE, name=member, text=json.dumps(obj=text))),
        ("json-array-field-file", FileMember(option=OPTION_FIELD_FILE, name=member, text=json.dumps(obj=[text]))),
    )


def file_member_cases() -> List[Any]:
    """Every gated member of AC-1.2's list and of D4's gate rows, given alone from a file by each file option; and two
    whole records whose required attribute comes from a file."""
    cases: List[Any] = []
    for operation_id, members in {**WHERE_MEMBERS, **GATE_MEMBERS}.items():
        for member in members:
            for name, file_member in file_member_options(member=member):
                case = FileMemberCase(
                    argv=(operation_id, *MEMBER_RECORD_ARGUMENTS[operation_id]), files=(file_member,), members=(member,)
                )
                cases.append(pytest.param(case, id=f"{operation_id}-{member}-{name}"))
    move = FileMemberCase(
        argv=(OP_MOVE_AN_ISSUE, OPTION_PATH, f"issue_iid={ISSUE_IID}"),
        files=(FileMember(option=OPTION_RAW_FIELD_FILE, name=ATTRIBUTE_TO_PROJECT_ID, text=TO_PROJECT_ID),),
    )
    transfer = FileMemberCase(
        argv=(OP_TRANSFER_TO_A_NEW_NAMESPACE,),
        files=(FileMember(option=OPTION_FIELD_FILE, name=ATTRIBUTE_NAMESPACE, text=json.dumps(obj=NAMESPACE)),),
    )
    cases.append(pytest.param(move, id=f"{OP_MOVE_AN_ISSUE}-raw-field-file"))
    cases.append(pytest.param(transfer, id=f"{OP_TRANSFER_TO_A_NEW_NAMESPACE}-field-file"))
    return cases


def file_member_arguments(*, directory: Path, files: Sequence[FileMember]) -> Tuple[str, ...]:
    """The arguments that give ``files``, each file written under ``directory`` first and named by its absolute
    path."""
    arguments: List[str] = []
    for each in files:
        path = directory / f"{each.name}{MEMBER_FILE_SUFFIX}"
        path.write_bytes(data=each.text.encode(encoding=TEXT_ENCODING))
        arguments.extend((each.option, f"{each.name}{ASSIGNMENT}{path}"))
    return tuple(arguments)


@pytest.mark.parametrize(argnames="case", argvalues=file_member_cases())
def test_a_member_from_a_file_is_refused_as_one_given_inline(
    case: FileMemberCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #187 AC-2.3 (design.md D4): ``plan#update-an-issue`` with ``labels`` and ``tenant-scale#update-a-project``
    and ``tenant-scale#upload-a-project-avatar`` with ``visibility``, the member given by ``--raw-field-file`` or
    ``--field-file``, and ``plan#move-an-issue`` and ``tenant-scale#transfer-a-project-to-a-new-namespace`` with their
    required attribute from a file, exit 2 with no request; AC-2.1: one ERROR record names the ID, the members given,
    the reason and that no subcommand sends it, as for the same call with ``-f`` or ``-F``."""
    directory = project / MEMBER_FILES
    directory.mkdir()
    answer_anything(fake=fake_gitlab)
    code = run_call(root=project, argv=(*case.argv, *file_member_arguments(directory=directory, files=case.files)))
    messages = refused_messages(code=code, fake=fake_gitlab, caplog=caplog, capsys=capsys)
    assert_class_refusal(messages=messages, operation_id=case.argv[0], members=case.members)
