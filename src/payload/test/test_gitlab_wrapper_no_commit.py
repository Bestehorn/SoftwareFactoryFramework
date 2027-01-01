"""Tests of the product GitLab wrapper's no-commit refusal (issue #172 design C3; AC-1.1, AC-1.2, AC-6.4, UB-1, UB-3,
UB-5).

In a clone whose mode record, ``framework-install-mode.json`` in its git common directory, holds ``"mode":
"no-commit"``, the entry script ``scripts/gitlab_wrapper.py`` refuses every refused verb of the requirements' Glossary
(``issue create``, ``issue comment``, ``issue start``, ``issue release``, ``issue label-add``, ``issue label-remove``,
``issue assign``, ``issue close``, ``issue reopen``, ``label create``, ``mr approve``, ``mr merge``, ``enqueue-pr``,
``dequeue-pr``, and ``call`` of a record that is neither a read record nor exempt): exit 2, no request, no steward, and
one log record naming the verb, ``no-commit`` and the record. A record ``install_mode`` cannot read refuses such a verb,
naming the record and its problem (AC-1.2). ``mr create`` is sent only when the record's disclosure answer is
``not-required``; ``required`` and ``unasked`` refuse naming the answer, ``unasked`` also the ``set`` command the
operator records it with (AC-6.4). Sent although they write: the companion creation ``tenant-scale#create-a-project``,
and ``ai-coding#update-a-merge-request`` given ``description`` alone and no ``--input``. With no record or a
``committed`` one every subcommand is served as before (UB-1); in a no-commit clone every subcommand that is not a
refused verb is too (UB-3); and the test marker's refusal comes before the no-commit one (UB-5).

The seams are ``test_gitlab_wrapper_marker.py``'s: ``main(argv=...)`` of a freshly loaded entry script
(``gitlab_wrapper_fixtures.load_wrapper`` and ``run_main``) with the working directory a project whose settings and
token file ``gitlab_wrapper_fixtures.write_config`` writes, a fresh ``FakeGitLab`` recording every request, the socket
guard, and a ``StewardRecorder`` in place of ``steward_delegate``. Here the project is a ``git init`` directory whose
``.git`` holds the record (or none), so the wrapper reads the mode as it reads a real clone's. The fake host answers a
request a row scripts with its answer and any other with ``403``, queued by ``script_next``, so a wrapper without the
refusal sends and exits 1 rather than meeting an unscripted request. A control run with no record shows each refused
argv sends its request or starts the steward. ``test_every_subcommand_is_classified`` walks the parser and the delivery
verbs: each is refused, opens a merge request, is ``call``, or is in this file's allowed set, as ``_no_commit_kind``
classifies it.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_no_commit.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, FrozenSet, List, NamedTuple, Optional, Sequence, Tuple

import pytest

HERE = Path(__file__).resolve().parent
FIXTURES_FILE = HERE / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process as ``test_gitlab_wrapper_marker.load_fixtures`` loads it
    (it is neither a test module nor a package member)."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_FILE)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_FILE}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = load_fixtures()

# The package beside the entry script, for `call`'s refusal tables (`GATED_OPERATIONS`, `DESTRUCTIVE_OPERATIONS`).
if str(fx.SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(fx.SCRIPTS_DIR))

WRAPPER_MODULE = "gitlab_wrapper_no_commit_under_test"
CALL_MODULE = "gitlab_api.commands.call"
STEWARD_DELEGATE = "steward_delegate"
#: `gitlab_wrapper.HANDLER` and `gitlab_wrapper.DELIVERY_VERBS`: the default each subcommand's parser carries, and the
#: delivery verbs `_run` hands to the steward unparsed.
HANDLER = "handler"
NAME_DELIVERY_VERBS = "DELIVERY_VERBS"
#: Design C3's new names in the entry script, asserted with `hasattr` before they are read: the classifier and the two
#: kinds it returns besides None.
NAME_KIND = "_no_commit_kind"
NAME_REFUSED = "REFUSED"
NAME_OPENS_PULL = "OPENS_PULL"
NEW_WRAPPER_NAMES = (NAME_KIND, NAME_REFUSED, NAME_OPENS_PULL)

EXIT_OK = 0
#: The refusal's exit status, `gitlab_wrapper.EXIT_PROJECT_REFUSED` (design C3).
EXIT_REFUSED = 2
#: `gitlab_wrapper.DELIVERY_HOST`: the `host` the entry script hands `steward_delegate`.
DELIVERY_HOST = "gitlab"

# The keys of the settings `gitlab_wrapper_fixtures.write_config` takes, and of the answers the fake host gives.
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_NAME = "name"
FIELD_PATH = "path"
FIELD_DESCRIPTION = "description"
FIELD_MESSAGE = "message"
FIELD_DATA = "data"
FIELD_WORK_ITEM = "workItem"
FIELD_PATH_WITH_NAMESPACE = "path_with_namespace"

TOKEN = "glpat-no-commit-refusal-test"  # pragma: allowlist secret
PROJECT_ID = 1
CONFIG: Dict[str, Any] = {FIELD_HOSTNAME: fx.HOST, FIELD_PROJECT_ID: PROJECT_ID, FIELD_TOKEN: TOKEN}

# The mode record (`install_mode` FILES, issue #172 design C2), written here and never read from the product.
GIT_DIR_NAME = ".git"
RECORD_FILE_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
RECORD_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
NO_RECORD: Optional[bytes] = None
#: Records `install_mode` cannot read (its `_recorded_mode`), each with the words of the problem its error names.
NOT_JSON_RECORD = b"{not json\n"
NOT_UTF8_RECORD = b"\xff\xfe\x00"
OTHER_MODE = "hidden"
PROBLEM_NOT_JSON = "not valid JSON"
PROBLEM_NOT_UTF8 = "not UTF-8 text"
PROBLEM_OTHER_MODE = "must be one of"

# What design C3's refusals say (steps 3 and 4), and the marker's option (UB-5).
NO_COMMIT_WORD = MODE_NO_COMMIT
PHRASE_REQUIRED = "the disclosure answer required"
PHRASE_UNASKED = "the disclosure answer unasked"
PHRASE_SET_COMMAND = "install_mode.py set --mode no-commit --disclosure"
MARKER_OPTION = "sff_test_marker"

# A message names a path with the platform's separator or with `/`; it is read with `/`, case folded.
BACKSLASH = "\\"
SLASH = "/"

# The git of the arrangement: `git init` with the variables that point git at another repository removed from its
# environment, as `test_gitlab_wrapper_compat.git_env` removes them (`git rev-parse --local-env-vars`).
GIT_PROGRAM = "git"
GIT_INIT = ("init", "-q")
GIT_TIMEOUT_SECONDS = 60
GIT_LOCAL_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
GIT_CONFIG_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")
CLONE_NAME = "target"

# The requests and the answers of the fake host.
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
OK = 200
CREATED = 201
FORBIDDEN = 403
FORBIDDEN_ANSWER = {FIELD_MESSAGE: "403 Forbidden"}
#: The `403` answers queued for requests no row scripts: more than the longest control sends (`label create`: the
#: create, then the read of the label by its name).
UNSCRIPTED_ANSWERS = 4

# The values the argvs name.
ISSUE_IID = 7
MR_IID = 21
ISSUE_TITLE = "Fix the parser"
NOTE_BODY = "Claimed; working on it."
IN_PROGRESS = "in-progress"
LABEL_NAME = "blocked"
LABEL_COLOR = "#d9534f"
SOURCE_BRANCH = "feature/issue-7-parser"
TARGET_BRANCH = "main"
MR_TITLE = "Fix the parser on an empty file"
DEQUEUE_REASON = "withdrawn"
CLAIMER_OPTIONS = ("--host", "build-host-1", "--run-id", "run-0001")
COMPANION_NAME = "companion"
WORK_ITEM_ID = "gid://gitlab/WorkItem/1"
#: The description `ai-coding#update-a-merge-request` sends, read from a UTF-8 file in the project (its final line end
#: dropped, `text_file.read_text_file`).
DESCRIPTION_FILE = "description.md"
DESCRIPTION_TEXT = "Refs #7\n\nThe change and its tests."

# The argv groups whose subcommands are named by two words, and the compatibility verbs and records the rows send.
GROUPS = frozenset({"issue", "label", "mr", "pipeline", "ci"})
CALL = "call"
ISSUE_COMMENT = ("issue", "comment", str(ISSUE_IID), "--body", NOTE_BODY)
ISSUE_SHOW = ("issue", "show", str(ISSUE_IID))
MR_CREATE = ("mr", "create", "--source", SOURCE_BRANCH, "--target", TARGET_BRANCH, "--title", MR_TITLE)
MR_CREATE_WORDS = "mr create"
ENQUEUE = ("enqueue-pr", str(MR_IID))
QUEUE_STATUS = ("queue-status",)
#: A read record (`GET`), a GraphQL query, and the GitLab companion creation of Rule 9 (exempt, design C3 step 1).
OP_RETRIEVE_PROJECT = "tenant-scale#retrieve-a-project"
OP_WORK_ITEM = "graphql#workItem"
OP_CREATE_PROJECT = "tenant-scale#create-a-project"
RETRIEVE_PROJECT = (CALL, OP_RETRIEVE_PROJECT)
GRAPHQL_QUERY_CALL = (CALL, OP_WORK_ITEM, "-f", f"id={WORK_ITEM_ID}")
CREATE_PROJECT = (CALL, OP_CREATE_PROJECT, "-f", f"name={COMPANION_NAME}", "-f", f"path={COMPANION_NAME}")
#: Write records in neither `GATED_OPERATIONS` nor `DESTRUCTIVE_OPERATIONS`: a `POST`, the same on the merge-request
#: endpoint of an ID three records declare (`--endpoint`, looked up as `call.prepare_call` looks it up), and a GraphQL
#: mutation.
OP_ADD_SPENT_TIME = "plan#add-spent-time-for-an-issue"
OP_AWARD_EMOJI = "plan#add-an-emoji-reaction-to-a-resource"
AWARD_EMOJI_ON_MR = "POST /projects/:id/merge_requests/:merge_request_iid/award_emoji"
OP_WORK_ITEM_UPDATE = "graphql#workItemUpdate"
WRITE_RECORD_CALL = (CALL, OP_ADD_SPENT_TIME, "--path", f"issue_iid={ISSUE_IID}", "-f", "duration=3h")
ENDPOINT_WRITE_CALL = (
    CALL,
    OP_AWARD_EMOJI,
    "--path",
    f"merge_request_iid={MR_IID}",
    "-f",
    "name=thumbsup",
    "--endpoint",
    AWARD_EMOJI_ON_MR,
)
GRAPHQL_MUTATION_CALL = (
    CALL,
    OP_WORK_ITEM_UPDATE,
    "-F",
    f"input={json.dumps(obj={FIELD_ID: WORK_ITEM_ID, FIELD_TITLE: ISSUE_TITLE})}",
)
WRITE_RECORD_CALLS = (WRITE_RECORD_CALL, ENDPOINT_WRITE_CALL, GRAPHQL_MUTATION_CALL)
#: The merge-request update of the Glossary's exemption: `description` alone from a file; with `state_event` beside it;
#: and with `--input`.
OP_UPDATE_MR = "ai-coding#update-a-merge-request"
MR_UPDATE = (
    CALL,
    OP_UPDATE_MR,
    "--path",
    f"merge_request_iid={MR_IID}",
    "--raw-field-file",
    f"description={DESCRIPTION_FILE}",
)
MR_UPDATE_WITH_STATE = (*MR_UPDATE, "-f", "state_event=close")
MR_UPDATE_WITH_INPUT = (*MR_UPDATE, "--input", DESCRIPTION_FILE)

# The classification of every subcommand (design C3 step 1, the requirements' Glossary "Refused verb", UB-3): the
# refused verbs, the one that opens a merge request, `call` (classified by its record), and the allowed rest.
REFUSED_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset(
    {
        ("issue", "create"),
        ("issue", "comment"),
        ("issue", "start"),
        ("issue", "release"),
        ("issue", "label-add"),
        ("issue", "label-remove"),
        ("issue", "assign"),
        ("issue", "close"),
        ("issue", "reopen"),
        ("label", "create"),
        ("mr", "approve"),
        ("mr", "merge"),
        ("enqueue-pr",),
        ("dequeue-pr",),
    }
)
OPENS_PULL_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset({("mr", "create")})
CALL_COMMAND = (CALL,)
ALLOWED_COMMANDS: FrozenSet[Tuple[str, ...]] = frozenset(
    {
        ("delete-branch",),
        ("ci", "runs"),
        ("ci", "grep"),
        ("issue", "list"),
        ("issue", "show"),
        ("issue", "search"),
        ("issue", "claim-check"),
        ("label", "list"),
        ("mr", "list"),
        ("mr", "get"),
        ("mr", "checks"),
        ("pipeline", "status"),
        ("pipeline", "log"),
        ("pipeline", "wait"),
        ("queue-status",),
        ("wait-landed",),
        ("check-handoff",),
        ("check-landed",),
    }
)


def project_url(*, suffix: str = "") -> str:
    """``/projects/:id`` of the configured project, plus ``suffix``, under the fake host's REST base."""
    return f"{fx.REST_BASE}/projects/{PROJECT_ID}{suffix}"


def record_bytes(*, mode: str, disclosure: Optional[str] = None) -> bytes:
    """The mode record holding ``mode``, and ``disclosure`` where given, as ``install_mode.record_mode`` writes it:
    indent 2 and a line feed."""
    document = {FIELD_MODE: mode} if disclosure is None else {FIELD_MODE: mode, FIELD_DISCLOSURE: disclosure}
    return (json.dumps(obj=document, indent=RECORD_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING)


class Answer(NamedTuple):
    """One response the fake host serves for its exact method and URL."""

    method: str
    url: str
    body: Any
    status: int = OK


RETRIEVE_PROJECT_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(),
    body={FIELD_ID: PROJECT_ID, FIELD_PATH_WITH_NAMESPACE: "group/project"},
)
CREATE_PROJECT_URL = f"{fx.REST_BASE}/projects"
CREATE_PROJECT_ANSWER = Answer(
    method=METHOD_POST,
    url=CREATE_PROJECT_URL,
    body={FIELD_ID: PROJECT_ID + 1, FIELD_PATH_WITH_NAMESPACE: f"group/{COMPANION_NAME}"},
    status=CREATED,
)
WORK_ITEM_ANSWER = Answer(
    method=METHOD_POST, url=fx.GRAPHQL_URL, body={FIELD_DATA: {FIELD_WORK_ITEM: {FIELD_ID: WORK_ITEM_ID}}}
)
ISSUE_SHOW_ANSWER = Answer(
    method=METHOD_GET,
    url=project_url(suffix=f"/issues/{ISSUE_IID}"),
    body={FIELD_IID: ISSUE_IID, FIELD_TITLE: ISSUE_TITLE},
)
NOTE_ANSWER = Answer(
    method=METHOD_POST,
    url=project_url(suffix=f"/issues/{ISSUE_IID}/notes"),
    body={FIELD_ID: 501, FIELD_BODY: NOTE_BODY},
    status=CREATED,
)
MR_CREATE_URL = project_url(suffix="/merge_requests")
MR_RECORD = {FIELD_IID: MR_IID, FIELD_TITLE: MR_TITLE}
MR_CREATE_ANSWER = Answer(method=METHOD_POST, url=MR_CREATE_URL, body=MR_RECORD, status=CREATED)
MR_URL = project_url(suffix=f"/merge_requests/{MR_IID}")
MR_UPDATE_ANSWER = Answer(method=METHOD_PUT, url=MR_URL, body={**MR_RECORD, FIELD_DESCRIPTION: DESCRIPTION_TEXT})

#: The Glossary's GitLab refused verbs, one argv each, the `call` one a write record.
REFUSED_ARGVS = (
    pytest.param(("issue", "create", "--title", ISSUE_TITLE), id="issue-create"),
    pytest.param(ISSUE_COMMENT, id="issue-comment"),
    pytest.param(("issue", "start", str(ISSUE_IID), *CLAIMER_OPTIONS), id="issue-start"),
    pytest.param(("issue", "release", str(ISSUE_IID), *CLAIMER_OPTIONS), id="issue-release"),
    pytest.param(("issue", "label-add", str(ISSUE_IID), "--labels", IN_PROGRESS), id="issue-label-add"),
    pytest.param(("issue", "label-remove", str(ISSUE_IID), "--labels", IN_PROGRESS), id="issue-label-remove"),
    pytest.param(("issue", "assign", str(ISSUE_IID), "--me"), id="issue-assign"),
    pytest.param(("issue", "close", str(ISSUE_IID)), id="issue-close"),
    pytest.param(("issue", "reopen", str(ISSUE_IID)), id="issue-reopen"),
    pytest.param(("label", "create", "--name", LABEL_NAME, "--color", LABEL_COLOR), id="label-create"),
    pytest.param(("mr", "approve", str(MR_IID)), id="mr-approve"),
    pytest.param(("mr", "merge", str(MR_IID)), id="mr-merge"),
    pytest.param(ENQUEUE, id="enqueue-pr"),
    pytest.param(("dequeue-pr", str(MR_IID), "--reason", DEQUEUE_REASON), id="dequeue-pr"),
    pytest.param(WRITE_RECORD_CALL, id="call-write-record"),
)
#: UB-3's subcommands that are not refused verbs: reads, a branch delete, a read record and the delivery verbs that
#: land nothing (`pipeline wait`, `ci grep` and `issue search` are classified by `test_every_subcommand_is_classified`).
ALLOWED_ARGVS = (
    pytest.param(("issue", "list"), id="issue-list"),
    pytest.param(ISSUE_SHOW, id="issue-show"),
    pytest.param(("issue", "claim-check", str(ISSUE_IID)), id="issue-claim-check"),
    pytest.param(("label", "list"), id="label-list"),
    pytest.param(("mr", "get", str(MR_IID)), id="mr-get"),
    pytest.param(("mr", "list", "--source-branch", SOURCE_BRANCH), id="mr-list"),
    pytest.param(("mr", "checks", str(MR_IID)), id="mr-checks"),
    pytest.param(("pipeline", "status"), id="pipeline-status"),
    pytest.param(("pipeline", "log"), id="pipeline-log"),
    pytest.param(("ci", "runs"), id="ci-runs"),
    pytest.param(("delete-branch", SOURCE_BRANCH), id="delete-branch"),
    pytest.param(RETRIEVE_PROJECT, id="call-read-record"),
    pytest.param(QUEUE_STATUS, id="queue-status"),
    pytest.param(("wait-landed", str(MR_IID), "--timeout-seconds", "540"), id="wait-landed"),
    pytest.param(("check-handoff", str(ISSUE_IID)), id="check-handoff"),
    pytest.param(("check-landed", str(MR_IID)), id="check-landed"),
)
#: AC-1.2's records, each with the words of its problem, and the writes they refuse: a handler verb, a delivery verb and
#: the verb that opens a merge request.
UNREADABLE_RECORDS = (
    pytest.param(NOT_JSON_RECORD, PROBLEM_NOT_JSON, id="not-json"),
    pytest.param(NOT_UTF8_RECORD, PROBLEM_NOT_UTF8, id="not-utf-8"),
    pytest.param(record_bytes(mode=OTHER_MODE), PROBLEM_OTHER_MODE, id="another-mode"),
)
UNREADABLE_WRITES = (
    pytest.param(ISSUE_COMMENT, id="issue-comment"),
    pytest.param(ENQUEUE, id="enqueue-pr"),
    pytest.param(MR_CREATE, id="mr-create"),
)
UNREADABLE_READS = (
    pytest.param(ISSUE_SHOW, (ISSUE_SHOW_ANSWER,), id="issue-show"),
    pytest.param(QUEUE_STATUS, (), id="queue-status"),
)
#: UB-1's rows: a tracker write, a delivery verb that lands, and the verb that opens a merge request.
COMMITTED_ROWS = (
    pytest.param(ISSUE_COMMENT, (NOTE_ANSWER,), id="issue-comment"),
    pytest.param(ENQUEUE, (), id="enqueue-pr"),
    pytest.param(MR_CREATE, (MR_CREATE_ANSWER,), id="mr-create"),
)
#: AC-6.4's refusals: the disclosure member (None: unasked) and the phrases its refusal holds (design C3 step 4).
DISCLOSURE_REFUSALS = (
    pytest.param(DISCLOSURE_REQUIRED, (PHRASE_REQUIRED,), id="required"),
    pytest.param(None, (PHRASE_UNASKED, PHRASE_SET_COMMAND), id="unasked"),
)
#: UB-5's rows, one per branch of `_run`: the handler branch and the delivery branch.
MARKER_ROWS = (pytest.param(ISSUE_COMMENT, id="issue-comment"), pytest.param(ENQUEUE, id="enqueue-pr"))


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.install_socket_guard(monkeypatch=monkeypatch)


def set_marker(*, monkeypatch: pytest.MonkeyPatch, present: bool) -> None:
    """Put the test marker in ``sys._xoptions``, as ``-X sff_test_marker`` does, or take it out, until the test ends."""
    if present:
        monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)
    else:
        monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """No test marker unless a test sets it, so the project guard lets the configured project through."""
    set_marker(monkeypatch=monkeypatch, present=False)


@dataclass
class StewardRecorder:
    """Stands in for the entry script's ``steward_delegate``, as ``test_gitlab_wrapper_marker.StewardRecorder`` does:
    records each delivery verb, its arguments and its host, never the token, and answers 0."""

    calls: List[Tuple[str, List[str], str]] = field(default_factory=list)

    def __call__(self, *, verb: str, args: List[str], token: str, host: str) -> int:
        del token  # the delegate's token is the config's; nothing here judges it
        self.calls.append((verb, list(args), host))
        return EXIT_OK


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: its exit code, what it wrote, the requests the fake host received, the
    steward's calls and the messages of the log records it emitted."""

    exit_code: Any
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    steward_calls: Tuple[Tuple[str, List[str], str], ...]
    messages: Tuple[str, ...]


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def init_clone(*, root: Path) -> Path:
    """``root`` made a git repository of its own with ``git init``: its ``.git`` is its git common directory."""
    root.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        args=[GIT_PROGRAM, *GIT_INIT],
        cwd=str(root),
        env=git_env(),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == 0, f"git init failed in {root}: {completed.stderr}"
    return root


def write_record(*, root: Path, data: Optional[bytes]) -> None:
    """The mode record of the clone at ``root`` holding exactly ``data``; none for ``NO_RECORD``."""
    path = root / GIT_DIR_NAME / RECORD_FILE_NAME
    if data is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(data=data)


def normalized(*, text: str) -> str:
    """``text`` as the assertions read it: ``/`` for every backslash, case folded."""
    return text.replace(BACKSLASH, SLASH).casefold()


@dataclass
class Harness:
    """A ``git init`` project (``root``) and the fixtures one in-process run of the entry script needs."""

    root: Path
    monkeypatch: pytest.MonkeyPatch
    capsys: pytest.CaptureFixture[str]
    caplog: pytest.LogCaptureFixture

    @property
    def shown_record(self) -> str:
        """The mode record's path as ``install_mode`` names it (``Clone.record_path``): the resolved git common
        directory and the record's name, with ``/``."""
        return ((self.root / GIT_DIR_NAME).resolve() / RECORD_FILE_NAME).as_posix()

    def run(self, *, argv: Sequence[str], record: Optional[bytes], answers: Sequence[Answer] = ()) -> Run:
        """Run ``argv`` through a freshly loaded entry script's ``main`` in ``root``, whose mode record holds exactly
        ``record`` (none for ``NO_RECORD``), against a fresh fake host serving ``answers`` and ``403`` to anything
        else; a fresh ``StewardRecorder`` stands in for ``steward_delegate``."""
        write_record(root=self.root, data=record)
        fx.write_config(root=self.root, config=CONFIG)
        self.monkeypatch.chdir(path=self.root)
        fake = fx.FakeGitLab().install(monkeypatch=self.monkeypatch)
        for answer in answers:
            fake.script(method=answer.method, url=answer.url, status=answer.status, body=answer.body)
        for _ in range(UNSCRIPTED_ANSWERS):
            fake.script_next(status=FORBIDDEN, body=FORBIDDEN_ANSWER)
        wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
        steward = StewardRecorder()
        self.monkeypatch.setattr(target=wrapper, name=STEWARD_DELEGATE, value=steward)
        logged = len(self.caplog.records)
        exit_code = fx.run_main(wrapper=wrapper, argv=argv)
        captured = self.capsys.readouterr()
        return Run(
            exit_code=exit_code,
            stdout=captured.out,
            stderr=captured.err,
            requests=tuple(fake.requests),
            steward_calls=tuple(steward.calls),
            messages=tuple(entry.getMessage() for entry in self.caplog.records[logged:]),
        )


@pytest.fixture
def harness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> Harness:
    caplog.set_level(level=logging.DEBUG)
    return Harness(root=init_clone(root=tmp_path / CLONE_NAME), monkeypatch=monkeypatch, capsys=capsys, caplog=caplog)


def outcome_of(*, run: Run) -> str:
    """``run`` described for an assertion message."""
    sent_requests = [f"{request.method} {request.url}" for request in run.requests]
    return (
        f"exit {run.exit_code}; stdout {run.stdout!r}; stderr {run.stderr!r}; requests {sent_requests}; "
        f"steward {list(run.steward_calls)}; logged {list(run.messages)}"
    )


def sent(*, run: Run) -> List[Tuple[str, str]]:
    """``(method, url)`` of each request ``run`` sent, in order."""
    return [(request.method, request.url) for request in run.requests]


def exchanges(*, run: Run) -> List[Tuple[str, str, Optional[bytes]]]:
    """``(method, url, body)`` of each request ``run`` sent, in order; the headers, which carry the token, left out."""
    return [(request.method, request.url, request.body) for request in run.requests]


def naming(*, run: Run, texts: Sequence[str]) -> List[str]:
    """The messages ``run`` logged that hold every one of ``texts``, each read with ``/`` and case folded."""
    wanted = [normalized(text=text) for text in texts]
    return [message for message in run.messages if all(piece in normalized(text=message) for piece in wanted)]


def verb_words(*, argv: Sequence[str]) -> str:
    """The verb of ``argv`` as the refusal names it: a group's subcommand by both words (``issue comment``), any other
    by its first (``enqueue-pr``, ``call``)."""
    return " ".join(argv[:2]) if argv[0] in GROUPS else argv[0]


def assert_refused(*, run: Run, texts: Sequence[str]) -> None:
    """Design C3 step 3 and AC-1.1: exit 2, no request, no steward, nothing printed, and exactly one log record holding
    every one of ``texts``; no log record holds the token."""
    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"
    assert run.steward_calls == (), f"a refusal started the steward: {outcome_of(run=run)}"
    assert run.stdout == "", outcome_of(run=run)
    refusals = naming(run=run, texts=texts)
    assert len(refusals) == 1, f"no single log record names {list(texts)}: {outcome_of(run=run)}"
    assert [message for message in run.messages if TOKEN in message] == [], "a log record holds the token"


def assert_same(*, run: Run, control: Run, record: str) -> None:
    """``run`` served as ``control`` was: the control sent a request or started the steward, and ``run`` exits the
    same, sends the same requests with the same bodies, gives the steward the same calls, and logs nothing naming the
    no-commit mode or the mode record."""
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"
    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert exchanges(run=run) == exchanges(run=control), f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert run.steward_calls == control.steward_calls, f"{outcome_of(run=run)} // control: {outcome_of(run=control)}"
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)
    assert naming(run=run, texts=(record,)) == [], outcome_of(run=run)


def assert_not_gated(*, operation_id: str) -> None:
    """The record ``operation_id`` is one ``call`` itself sends: in neither ``GATED_OPERATIONS`` nor
    ``DESTRUCTIVE_OPERATIONS``, so only the no-commit refusal can refuse it."""
    call_module = importlib.import_module(name=CALL_MODULE)
    assert operation_id not in call_module.GATED_OPERATIONS, f"{operation_id} is in GATED_OPERATIONS"
    assert operation_id not in call_module.DESTRUCTIVE_OPERATIONS, f"{operation_id} is in DESTRUCTIVE_OPERATIONS"


def leaf_namespace(*, parser: argparse.ArgumentParser, chosen: Dict[str, str]) -> argparse.Namespace:
    """The namespace ``parse_args`` gives a leaf subcommand given none of its own arguments: each action's default, the
    subcommand choices made on the way to it (``chosen``), and the handler its parser carries."""
    values: Dict[str, Any] = {
        action.dest: action.default for action in parser._actions if action.default != argparse.SUPPRESS
    }
    values.update(chosen)
    values[HANDLER] = parser.get_default(dest=HANDLER)
    return argparse.Namespace(**values)


def leaf_commands(
    *, parser: argparse.ArgumentParser, path: Tuple[str, ...] = (), chosen: Optional[Dict[str, str]] = None
) -> List[Tuple[Tuple[str, ...], argparse.Namespace]]:
    """Every leaf subcommand of ``parser``, by the words that choose it, with its ``leaf_namespace``."""
    choices = dict(chosen or {})
    choosers = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    if not choosers:
        return [(path, leaf_namespace(parser=parser, chosen=choices))]
    leaves: List[Tuple[Tuple[str, ...], argparse.Namespace]] = []
    for chooser in choosers:
        for name, sub in chooser.choices.items():
            leaves.extend(leaf_commands(parser=sub, path=(*path, name), chosen={**choices, chooser.dest: name}))
    return leaves


def expected_kinds(*, wrapper: ModuleType) -> Dict[Tuple[str, ...], Any]:
    """This file's classification as ``_no_commit_kind`` returns it: ``REFUSED``, ``OPENS_PULL`` or None."""
    kinds: Dict[Tuple[str, ...], Any] = {command: getattr(wrapper, NAME_REFUSED) for command in REFUSED_COMMANDS}
    kinds.update({command: getattr(wrapper, NAME_OPENS_PULL) for command in OPENS_PULL_COMMANDS})
    kinds.update({command: None for command in ALLOWED_COMMANDS})
    return kinds


# --- AC-1.1 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="argv", argvalues=REFUSED_ARGVS)
def test_every_refused_verb_exits_2_and_sends_nothing(argv: Tuple[str, ...], harness: Harness) -> None:
    """AC-1.1 (design C3 steps 1 to 3): a control run with no record sends the argv's request or starts the steward;
    with the no-commit record the same argv exits 2, sends no request, starts no steward, prints nothing, and logs one
    record naming the verb, ``no-commit`` and the record path. The write record of the ``call`` row is in neither
    ``GATED_OPERATIONS`` nor ``DESTRUCTIVE_OPERATIONS``."""
    control = harness.run(argv=argv, record=NO_RECORD)
    assert control.requests or control.steward_calls, f"the control run sent nothing: {outcome_of(run=control)}"
    if argv[0] == CALL:
        assert_not_gated(operation_id=argv[1])

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_refused(run=run, texts=(verb_words(argv=argv), NO_COMMIT_WORD, harness.shown_record))


def test_every_subcommand_is_classified() -> None:
    """AC-1.1, UB-3 (design C3 step 1): every leaf of the entry script's parser and every delivery verb is in this
    file's refused set, opens a merge request, is ``call``, or is in its allowed set, and ``_no_commit_kind`` gives
    each the kind this file gives it: ``REFUSED``, ``OPENS_PULL`` or None. A leaf is classified by the handler its
    parser carries, with the namespace ``parse_args`` would give it; a delivery verb by its name, with no namespace."""
    wrapper = fx.load_wrapper(module_name=WRAPPER_MODULE)
    missing = [name for name in NEW_WRAPPER_NAMES if not hasattr(wrapper, name)]
    assert missing == [], f"{fx.WRAPPER_FILE} does not define design C3's {missing}"
    leaves = leaf_commands(parser=wrapper.build_parser())
    delivery = [(verb,) for verb in getattr(wrapper, NAME_DELIVERY_VERBS)]
    expected = expected_kinds(wrapper=wrapper)
    walked = {path for path, _ in leaves} | set(delivery)
    classified = set(expected) | {CALL_COMMAND}
    assert walked == classified, (
        f"unclassified subcommands: {sorted(walked - classified)}; classified but gone: {sorted(classified - walked)}"
    )
    classify = getattr(wrapper, NAME_KIND)

    found = {path: classify(argv=list(path), args=args) for path, args in leaves if path != CALL_COMMAND}
    found.update({path: classify(argv=list(path), args=None) for path in delivery})

    wrong = {path: (found.get(path), kind) for path, kind in expected.items() if found.get(path) != kind}
    assert wrong == {}, f"(returned, expected) per subcommand _no_commit_kind misclassifies: {wrong}"


def test_a_write_record_call_is_refused_and_a_read_record_call_is_sent(harness: Harness) -> None:
    """AC-1.1, UB-3 (design C3 step 1, the Glossary's "Read record"): with the no-commit record, ``call`` of a ``GET``
    record and of a GraphQL query is sent; ``call`` of a ``POST`` record, of the same on another endpoint of its ID
    (``--endpoint``) and of a GraphQL mutation, none of them in ``GATED_OPERATIONS`` or ``DESTRUCTIVE_OPERATIONS``,
    exits 2 with nothing sent and one log record naming ``call``, ``no-commit`` and the record path."""
    no_commit = record_bytes(mode=MODE_NO_COMMIT)
    read = harness.run(argv=RETRIEVE_PROJECT, record=no_commit, answers=(RETRIEVE_PROJECT_ANSWER,))
    assert read.exit_code == EXIT_OK, outcome_of(run=read)
    assert sent(run=read) == [(METHOD_GET, project_url())], outcome_of(run=read)
    query = harness.run(argv=GRAPHQL_QUERY_CALL, record=no_commit, answers=(WORK_ITEM_ANSWER,))
    assert sent(run=query) == [(METHOD_POST, fx.GRAPHQL_URL)], outcome_of(run=query)

    for argv in WRITE_RECORD_CALLS:
        assert_not_gated(operation_id=argv[1])
        run = harness.run(argv=argv, record=no_commit)
        assert_refused(run=run, texts=(CALL, NO_COMMIT_WORD, harness.shown_record))


def test_the_merge_request_update_record_is_not_refused(harness: Harness) -> None:
    """AC-1.1 and the Glossary's exemption (design C3 step 1; § Correctness Properties names this row
    ``test_the_merge_request_update_is_sent_with_description_alone``): with the no-commit record,
    ``call ai-coding#update-a-merge-request`` given ``description`` alone, through ``--raw-field-file``, sends its one
    ``PUT`` with that description; given ``-f state_event=close`` beside it, or given ``--input``, it exits 2 with
    nothing sent and one log record naming ``call``, ``no-commit`` and the record path."""
    text = DESCRIPTION_TEXT + LINE_END
    (harness.root / DESCRIPTION_FILE).write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    no_commit = record_bytes(mode=MODE_NO_COMMIT)

    alone = harness.run(argv=MR_UPDATE, record=no_commit, answers=(MR_UPDATE_ANSWER,))

    assert alone.exit_code == EXIT_OK, outcome_of(run=alone)
    assert sent(run=alone) == [(METHOD_PUT, MR_URL)], outcome_of(run=alone)
    assert alone.requests[0].json() == {FIELD_DESCRIPTION: DESCRIPTION_TEXT}, outcome_of(run=alone)
    for argv in (MR_UPDATE_WITH_STATE, MR_UPDATE_WITH_INPUT):
        run = harness.run(argv=argv, record=no_commit, answers=(MR_UPDATE_ANSWER,))
        assert_refused(run=run, texts=(CALL, NO_COMMIT_WORD, harness.shown_record))


def test_the_companion_creations_are_sent(harness: Harness) -> None:
    """AC-1.1 and the Glossary's exemption (design C3 step 1): with the no-commit record,
    ``call tenant-scale#create-a-project``, Rule 9's GitLab companion creation, sends its one ``POST /projects`` with
    its name and path, and logs nothing naming ``no-commit``."""
    run = harness.run(argv=CREATE_PROJECT, record=record_bytes(mode=MODE_NO_COMMIT), answers=(CREATE_PROJECT_ANSWER,))

    assert run.exit_code == EXIT_OK, outcome_of(run=run)
    assert sent(run=run) == [(METHOD_POST, CREATE_PROJECT_URL)], outcome_of(run=run)
    assert run.requests[0].json() == {FIELD_NAME: COMPANION_NAME, FIELD_PATH: COMPANION_NAME}, outcome_of(run=run)
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)


def test_enqueue_starts_no_steward(harness: Harness) -> None:
    """AC-1.1 (design C3, the delivery branch of ``_run``): ``enqueue-pr`` reaches the steward with no record; with the
    no-commit record it exits 2, starts no steward, sends nothing and logs one record naming ``enqueue-pr``,
    ``no-commit`` and the record path."""
    control = harness.run(argv=ENQUEUE, record=NO_RECORD)
    assert control.steward_calls == ((ENQUEUE[0], list(ENQUEUE[1:]), DELIVERY_HOST),), outcome_of(run=control)

    run = harness.run(argv=ENQUEUE, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_refused(run=run, texts=(ENQUEUE[0], NO_COMMIT_WORD, harness.shown_record))


# --- AC-1.2 -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("data", "problem"), argvalues=UNREADABLE_RECORDS)
@pytest.mark.parametrize(argnames="argv", argvalues=UNREADABLE_WRITES)
def test_an_unreadable_record_refuses_a_write_naming_it(
    argv: Tuple[str, ...], data: bytes, problem: str, harness: Harness
) -> None:
    """AC-1.2 (design C3 step 2): a mode record ``install_mode`` cannot read (not JSON, not UTF-8, another mode)
    refuses a refused verb, a delivery verb among them, and ``mr create``: exit 2, nothing sent, no steward, and one
    log record naming the record path and its problem."""
    run = harness.run(argv=argv, record=data, answers=(NOTE_ANSWER, MR_CREATE_ANSWER))

    assert_refused(run=run, texts=(harness.shown_record, problem))


@pytest.mark.parametrize(argnames=("argv", "answers"), argvalues=UNREADABLE_READS)
def test_an_unreadable_record_leaves_a_read_alone(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], harness: Harness
) -> None:
    """AC-1.2, UB-3 (design C3 step 1: None returns before the record is read): with a record that is not JSON, a read
    and a delivery verb that lands nothing are served as with no record, and nothing logged names the record."""
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)

    run = harness.run(argv=argv, record=NOT_JSON_RECORD, answers=answers)

    assert_same(run=run, control=control, record=harness.shown_record)


# --- AC-6.4 -----------------------------------------------------------------------------------------------------------


def test_open_pull_is_sent_only_when_not_required(harness: Harness) -> None:
    """AC-6.4 (design C3 step 4): in a no-commit clone, ``mr create`` sends its ``POST`` when the record's disclosure
    answer is ``not-required``; with ``required``, and with no disclosure member (``unasked``), it exits 2 and sends
    nothing."""
    not_required = record_bytes(mode=MODE_NO_COMMIT, disclosure=DISCLOSURE_NOT_REQUIRED)
    opened = harness.run(argv=MR_CREATE, record=not_required, answers=(MR_CREATE_ANSWER,))
    assert opened.exit_code == EXIT_OK, outcome_of(run=opened)
    assert sent(run=opened) == [(METHOD_POST, MR_CREATE_URL)], outcome_of(run=opened)

    for disclosure in (DISCLOSURE_REQUIRED, None):
        record = record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure)
        run = harness.run(argv=MR_CREATE, record=record, answers=(MR_CREATE_ANSWER,))
        assert run.exit_code == EXIT_REFUSED, f"disclosure {disclosure!r}: {outcome_of(run=run)}"
        assert run.requests == (), f"disclosure {disclosure!r}: {outcome_of(run=run)}"


@pytest.mark.parametrize(argnames=("disclosure", "phrases"), argvalues=DISCLOSURE_REFUSALS)
def test_required_and_unasked_refuse_naming_the_answer(
    disclosure: Optional[str], phrases: Tuple[str, ...], harness: Harness
) -> None:
    """AC-6.4 (design C3 step 4): ``mr create`` refused for the answer ``required`` logs one record naming the verb,
    the record path and ``the disclosure answer required``; for ``unasked`` one naming ``the disclosure answer
    unasked`` and ``install_mode.py set --mode no-commit --disclosure``, the command the operator records it with."""
    run = harness.run(argv=MR_CREATE, record=record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure))

    assert_refused(run=run, texts=(MR_CREATE_WORDS, harness.shown_record, *phrases))


# --- UB-1, UB-3, UB-5 -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames=("argv", "answers"), argvalues=COMMITTED_ROWS)
def test_a_committed_record_sends_as_before(
    argv: Tuple[str, ...], answers: Tuple[Answer, ...], harness: Harness
) -> None:
    """UB-1: with the record ``{"mode": "committed"}``, ``issue comment``, ``enqueue-pr`` and ``mr create`` are served
    exactly as with no record: the same exit, requests and steward calls, and nothing logged naming the no-commit mode
    or the record."""
    control = harness.run(argv=argv, record=NO_RECORD, answers=answers)
    assert control.exit_code == EXIT_OK, outcome_of(run=control)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_COMMITTED), answers=answers)

    assert_same(run=run, control=control, record=harness.shown_record)


@pytest.mark.parametrize(argnames="argv", argvalues=ALLOWED_ARGVS)
def test_reads_and_pushes_are_unchanged_in_no_commit(argv: Tuple[str, ...], harness: Harness) -> None:
    """UB-3 (design C3 step 1: None for every other subcommand): in a no-commit clone each subcommand that is not a
    refused verb (a read, a branch delete, a read record, a delivery verb that lands nothing) is served as with no
    record: the same exit, requests and steward calls, and nothing logged naming the no-commit mode or the record."""
    control = harness.run(argv=argv, record=NO_RECORD)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert_same(run=run, control=control, record=harness.shown_record)


@pytest.mark.parametrize(argnames="argv", argvalues=MARKER_ROWS)
def test_the_marker_refusal_comes_first(argv: Tuple[str, ...], harness: Harness) -> None:
    """UB-5 (design C3: the no-commit refusal runs after ``_refuse_unless_ephemeral`` in both branches of ``_run``):
    with the test marker set, a project that is not an ``sff-test-*`` path and the no-commit record, a refused verb
    exits 2 with nothing sent and no steward, and logs one record naming the marker and none naming ``no-commit``."""
    set_marker(monkeypatch=harness.monkeypatch, present=True)

    run = harness.run(argv=argv, record=record_bytes(mode=MODE_NO_COMMIT))

    assert run.exit_code == EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert run.steward_calls == (), outcome_of(run=run)
    assert len(naming(run=run, texts=(MARKER_OPTION,))) == 1, outcome_of(run=run)
    assert naming(run=run, texts=(NO_COMMIT_WORD,)) == [], outcome_of(run=run)
