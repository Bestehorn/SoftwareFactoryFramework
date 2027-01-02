"""Tests of the product GitHub wrapper in team mode (issue #191 design C3; AC-2.1 to AC-2.5, AC-3.1, AC-5.1, UB-1).

A clone is in team mode when its mode record (``framework-install-mode.json`` in its git common directory) holds
``"mode": "no-commit"`` and a claims place, its ``claims`` member. There the claim verbs ``start-issue``,
``release-issue`` and ``claim-check`` (and their ``issue`` twins) take, retire and read the claim label
``sff-claim-<N>`` on the claims place and only read the target, and the list verb ``list-claims`` / ``issue claims``
prints every claim label of the place (design C3, DL-006). Before any of them runs, ``_refuse_no_commit`` refuses a
place GitHub cannot name, the target as the place (one ``repos/get`` of each, DL-015) and, under the test marker, a
place that is no ``sff-test-*`` repository: exit 2 and one log record naming the place (AC-2.5, AC-5.1). An
unreadable record refuses the start and release verbs and leaves the claim check and the list verb reading the target
(AC-2.5, DL-013); outside team mode every claim verb addresses the target as before (UB-1).

Every test runs the entry script's ``main(argv=...)`` in-process, as ``test_github_wrapper_no_commit.py`` does, in a
``git init`` directory whose ``.git`` holds the record, seeded as the bytes ``install_mode.record_mode`` writes, and
whose ``.git/config`` names the ``origin`` ``o/r`` (``github_wrapper_fixtures.enter_project``), against the fake GitHub
host, which records every request. The host serves the target ``o/r`` and the claims place ``team/claims``, each
``repos/get`` answering its own ``id``, and also every request today's committed claim verbs send to the target (its
claim label, ``/user``, the issue's labels, assignees and comments, ``TARGET_BAIT``), so a team verb that sends one is
judged by the requests it sent: "no write to the target" is an assertion on the requests other than ``GET``, and
"nothing was sent" one on an empty list. Each command row asserts ``main``'s exit status first, so a verb or an option
not yet built is red on argparse's usage status or on the refusal of today's wrapper. No test opens a connection.

Issue #186's row (its UB-2; its design C3 step 6 and DL-012): the name comparison of a companion's identity read is
the companion's alone, outside ``_compare_with_target``, which keeps this module's comparison by ``id``; so a claims
place whose ``repos/get`` answers another ``full_name`` and its own ``id`` runs every claims verb as a place answering
its own name does.

Run: ``python scripts/run_tests.py src/payload/test/test_github_wrapper_team_claims.py`` (no network).
"""

from __future__ import annotations

import http.client
import importlib.util
import json
import logging
import re
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple, Type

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

SCRIPTS_DIR = HERE.parent / "scripts"
ENTRY_SCRIPT = SCRIPTS_DIR / "github_wrapper.py"
WRAPPER_MODULE = "github_wrapper_team_claims_under_test"

# --- The mode record, written as `install_mode.record_mode` writes it (issue #191 design C1) -----------------------
GIT_DIR_NAME = ".git"
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_CLAIMS = "claims"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
RECORD_INDENT = 2
RECORD_ENCODING = "utf-8"
LINE_FEED = "\n"

# --- git ----------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_INIT = ("init", "--quiet")
GIT_TIMEOUT_SECONDS = 60
GIT_SUCCESS = 0

# --- The directories a test builds under `tmp_path` ---------------------------------------------------------------
TEAM_DIR = "team"
CONTROL_DIR = "no-record"

# --- The target, the claims place and the test marker -------------------------------------------------------------
TARGET = f"{fx.OWNER}/{fx.REPOSITORY}"
TARGET_ID = 48151
PLACE_OWNER = "team"
PLACE_NAME = "claims"
PLACE = f"{PLACE_OWNER}/{PLACE_NAME}"
PLACE_ID = 62342
REPOSITORY_PATH_PREFIX = "/repos/"
PLACE_PATH = f"{REPOSITORY_PATH_PREFIX}{PLACE}"
PLACE_LABELS_PATH = f"{PLACE_PATH}/labels"
PLACE_CLAIM_LABEL_PATH = f"{PLACE_LABELS_PATH}/{fx.CLAIM_LABEL_NAME}"
FIELD_FULL_NAME = "full_name"
MARKER_OPTION = "sff_test_marker"
EPHEMERAL_TARGET = "sff-test-target"
EPHEMERAL_TARGET_PATH = f"{REPOSITORY_PATH_PREFIX}{fx.OWNER}/{EPHEMERAL_TARGET}"
EPHEMERAL_PROJECT = fx.Project(config=fx.git_config(origin=f"{fx.WEB_ORIGIN}/{fx.OWNER}/{EPHEMERAL_TARGET}.git"))

# --- What the team verbs print (design C3) and how a refusal reads -------------------------------------------------
KEY_CLAIMS = "claims"
KEY_HOST = "host"
KEY_RUN = "run"
#: How every refusal of `_refuse_no_commit` names the place (design C3 steps 4 to 6).
NAMED_PLACE = "claims place {place}"
#: Today's hint for a claim label naming no claimer, which a team refusal replaces by the claims place (design C3).
DELETION_CALL = "call issues/delete-label"
#: A create's own error line: GitHub's `failed: HTTP <status>`, and `answered <status>`, the wording design § Testing
#: Strategy names for it.
STATUS_LINE_RE = re.compile(pattern=r"\bHTTP [0-9]{3}\b|\banswered [0-9]{3}\b")

# --- The verbs ----------------------------------------------------------------------------------------------------
ISSUE_ARGUMENT = str(fx.CLAIM_NUMBER)
START_WORDS = ("start-issue",)
ISSUE_START_WORDS = (fx.ISSUE_GROUP, "start")
RELEASE_WORDS = ("release-issue",)
ISSUE_RELEASE_WORDS = (fx.ISSUE_GROUP, "release")
CLAIM_CHECK_WORDS = ("claim-check",)
ISSUE_CLAIM_CHECK_WORDS = (fx.ISSUE_GROUP, "claim-check")
LIST_WORDS = ("list-claims",)
ISSUE_LIST_WORDS = (fx.ISSUE_GROUP, "claims")
START_ARGV = (*START_WORDS, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS)
RELEASE_ARGV = (*RELEASE_WORDS, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS)
CLAIM_CHECK_ARGV = (*CLAIM_CHECK_WORDS, ISSUE_ARGUMENT)

START_SPELLINGS = (pytest.param(START_WORDS, id="start-issue"), pytest.param(ISSUE_START_WORDS, id="issue-start"))
RELEASE_SPELLINGS = (
    pytest.param(RELEASE_WORDS, id="release-issue"),
    pytest.param(ISSUE_RELEASE_WORDS, id="issue-release"),
)
CLAIM_CHECK_SPELLINGS = (
    pytest.param(CLAIM_CHECK_WORDS, id="claim-check"),
    pytest.param(ISSUE_CLAIM_CHECK_WORDS, id="issue-claim-check"),
)
LIST_SPELLINGS = (pytest.param(LIST_WORDS, id="list-claims"), pytest.param(ISSUE_LIST_WORDS, id="issue-claims"))
#: The four claims verbs of AC-2.5 and AC-5.1, each in its flat spelling.
FOUR_VERBS = (
    pytest.param(START_ARGV, id="start-issue"),
    pytest.param(RELEASE_ARGV, id="release-issue"),
    pytest.param(CLAIM_CHECK_ARGV, id="claim-check"),
    pytest.param(LIST_WORDS, id="list-claims"),
)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test marker is not set unless a test sets it (AC-5.1's row does), so every origin here is served."""
    monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@pytest.fixture(autouse=True)
def _every_record(caplog: pytest.LogCaptureFixture) -> None:
    """Every log record of the run is captured, whatever its level."""
    caplog.set_level(level=logging.DEBUG)


# --- The record ---------------------------------------------------------------------------------------------------


def record_bytes(*, document: Mapping[str, Any]) -> bytes:
    """The mode record holding ``document``, as ``install_mode.record_mode`` writes one: indent 2 and a line feed."""
    return (json.dumps(obj=dict(document), indent=RECORD_INDENT) + LINE_FEED).encode(encoding=RECORD_ENCODING)


def team_record(*, place: Any) -> bytes:
    """A no-commit record whose ``claims`` member is ``place``."""
    return record_bytes(document={FIELD_MODE: MODE_NO_COMMIT, FIELD_CLAIMS: place})


TEAM_RECORD = team_record(place=PLACE)
NO_COMMIT_RECORD = record_bytes(document={FIELD_MODE: MODE_NO_COMMIT})
COMMITTED_RECORD = record_bytes(document={FIELD_MODE: MODE_COMMITTED})


def record_path(*, root: Path) -> Path:
    """The mode record of the clone at ``root``: ``framework-install-mode.json`` in its ``.git``."""
    return root / GIT_DIR_NAME / RECORD_FILENAME


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name ``path``: as given and resolved, each in the platform's and the ``/``
    form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


# --- One run of the entry script ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: the clone it ran in, its exit code, its standard output, the requests
    the fake host received and the log messages."""

    root: Path
    exit_code: int
    stdout: str
    requests: Tuple[Any, ...]
    messages: Tuple[str, ...]


def git_init(*, root: Path) -> None:
    """``git init --quiet`` in ``root``, created first; a failure is an assertion naming git's output."""
    root.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        args=[GIT_PROGRAM, *GIT_INIT],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == GIT_SUCCESS, f"git init in {root}: {completed.stdout!r} {completed.stderr!r}"


def run_main(*, wrapper: ModuleType, argv: Sequence[str]) -> int:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises."""
    main = getattr(wrapper, "main", None)
    assert callable(main), f"{ENTRY_SCRIPT} defines no main"
    try:
        result = main(argv=list(argv))
    except SystemExit as exc:
        return int(fx.exit_code_of(exc=exc))
    assert isinstance(result, int), f"main(argv={list(argv)}) returned {result!r}, not an exit code"
    return result


def run_team(
    *,
    argv: Sequence[str],
    routes: Sequence[Any],
    record: Optional[bytes],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
    project: Any = None,
) -> Run:
    """Run ``argv`` through a freshly loaded entry script's ``main`` in a ``git init`` directory at ``root`` holding
    ``project`` (by default the fixture credential and the ``origin`` ``o/r``) and, unless ``record`` is None, the mode
    record holding ``record``, against a fake host holding ``routes``."""
    git_init(root=root)
    host = fx.enter_project(
        project=fx.PROJECT if project is None else project, root=root, monkeypatch=monkeypatch, routes=routes
    )
    if record is not None:
        record_path(root=root).write_bytes(data=record)
    wrapper = fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=monkeypatch)
    capsys.readouterr()
    caplog.clear()
    exit_code = run_main(wrapper=wrapper, argv=argv)
    captured = capsys.readouterr()
    host.assert_every_request_routed()
    return Run(
        root=root,
        exit_code=exit_code,
        stdout=captured.out,
        requests=tuple(host.requests),
        messages=tuple(entry.getMessage() for entry in caplog.records),
    )


def outcome_of(*, run: Run) -> str:
    """``run`` described for an assertion message: its exit code, output, requests and log."""
    sent = [f"{request.method} {request.url}" for request in run.requests]
    return f"exit {run.exit_code}; stdout {run.stdout!r}; requests {sent}; log {list(run.messages)}"


def sent_of(*, run: Run) -> List[Tuple[str, str]]:
    """The method and the path of every request the run sent, in order."""
    return [(request.method, request.path) for request in run.requests]


def writes_of(*, run: Run) -> List[Any]:
    """The requests other than ``GET`` the run sent, in the golden comparison's form (``NonGetRequest``)."""
    return [fx.NonGetRequest.of(request=request) for request in run.requests if request.method != fx.METHOD_GET]


def verdict_of(*, run: Run) -> Any:
    """The run's standard output parsed as one JSON value; an output that is not JSON fails the test, naming it."""
    try:
        return json.loads(s=run.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(f"the standard output is not one JSON value ({error}): {outcome_of(run=run)}") from None


def messages_holding(*, run: Run, texts: Sequence[str]) -> List[str]:
    """The run's log messages that hold every one of ``texts``."""
    return [message for message in run.messages if all(text in message for text in texts)]


def messages_matching(*, run: Run, patterns: Sequence[str]) -> List[str]:
    """The run's log messages that every one of the regular expressions ``patterns`` searches."""
    return [message for message in run.messages if all(re.search(pattern, message) for pattern in patterns)]


def assert_one_message(*, run: Run, texts: Sequence[str]) -> None:
    """Exactly one of the run's log messages holds every one of ``texts``."""
    holding = messages_holding(run=run, texts=texts)
    assert len(holding) == 1, f"no single log record holds {list(texts)}: {outcome_of(run=run)}"


# --- The host's routes --------------------------------------------------------------------------------------------


def _static(*, method: str, url: str, reply: Any) -> Any:
    """A static route answering ``method`` on ``url`` with ``reply``."""
    return fx.StaticRouteSpec(method=method, url=url, replies=(reply,))


def repository_body(*, repository_id: Any, full_name: str) -> Dict[str, Any]:
    """A repository as ``repos/get`` answers it, cut to its ``id`` and ``full_name``."""
    return {fx.FIELD_ID: repository_id, FIELD_FULL_NAME: full_name}


def repository_read(*, path: str, body: Any) -> Any:
    """``GET`` of the repository at ``path`` (``repos/get``), answered with ``body``."""
    return _static(method=fx.METHOD_GET, url=path, reply=fx.Reply(body=body))


def place_label_reads(*, replies: Sequence[Any]) -> Any:
    """``GET`` of the place's claim label ``sff-claim-5`` (``issues/get-label``), answered with ``replies`` in turn."""
    return fx.claim_label_reads(replies=replies, url=PLACE_CLAIM_LABEL_PATH)


def place_label_create(*, reply: Any) -> Any:
    """``POST`` of a label on the place (``issues/create-label``), answered with ``reply``."""
    return _static(method=fx.METHOD_POST, url=PLACE_LABELS_PATH, reply=reply)


def place_label_retire(*, reply: Any) -> Any:
    """``DELETE`` of the place's claim label (``issues/delete-label``), answered with ``reply``."""
    return _static(method=fx.METHOD_DELETE, url=PLACE_CLAIM_LABEL_PATH, reply=reply)


def label_entry(*, label_id: int, name: str, description: Optional[str]) -> Dict[str, Any]:
    """A repository label as ``issues/list-labels-for-repo`` lists it, cut to a few fields."""
    return {
        fx.FIELD_ID: label_id,
        fx.FIELD_NAME: name,
        fx.FIELD_COLOR: fx.CLAIM_LABEL_COLOR,
        fx.FIELD_DESCRIPTION: description,
    }


PLACE_READ = repository_read(path=PLACE_PATH, body=repository_body(repository_id=PLACE_ID, full_name=PLACE))
TARGET_READ = repository_read(path=fx.REPOSITORY_PATH, body=repository_body(repository_id=TARGET_ID, full_name=TARGET))
#: The target check of design C3 step 6 (DL-015): one ``repos/get`` of the place and one of the target.
TARGET_CHECK = (PLACE_READ, TARGET_READ)
TARGET_CHECK_PATHS = (PLACE_PATH, fx.REPOSITORY_PATH)
TARGET_CHECK_REQUESTS = sorted((fx.METHOD_GET, path) for path in TARGET_CHECK_PATHS)

#: Issue 5 on the target: assigned to another login and carrying the in-progress label, which a committed start
#: refuses without --force and a committed claim check counts; open and unclaimed; closed.
TAKEN_ON_THE_TARGET = fx.claim_entry(labels=(fx.LABEL_IN_PROGRESS,), assignees=(fx.OTHER_LOGIN,))
OPEN_ON_THE_TARGET = fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT,))
CLOSED_ON_THE_TARGET = fx.claim_entry(state=fx.STATE_CLOSED)
TARGET_ISSUE_LABELS_PATH = f"{fx.ISSUE_5_PATH}/labels"
TARGET_ISSUE_ASSIGNEES_PATH = f"{fx.ISSUE_5_PATH}/assignees"
TARGET_IN_PROGRESS_PATH = f"{TARGET_ISSUE_LABELS_PATH}/{fx.LABEL_IN_PROGRESS}"

LABEL_OURS = fx.label_held(description=fx.CLAIM_DESCRIPTION)
LABEL_CREATED = fx.Reply(status=fx.CREATED, body=fx.claim_label_entry(description=fx.CLAIM_DESCRIPTION))
RETIRED = fx.Reply(status=fx.NO_CONTENT)
#: Every request today's committed claim verbs send to the target but its issue read: the target's claim label read,
#: ``/user``, the target's label create and retire, the claim record comment, the in-progress label's add and removal
#: and the assignment's. A team verb sends none of them; each is routed so that one that does is judged by the
#: requests it sent, not by an unrouted request.
TARGET_BAIT = (
    fx.claim_label_reads(replies=(fx.NOT_FOUND,)),
    fx.USER_READ,
    fx.claim_label_create(reply=LABEL_CREATED),
    fx.claim_label_retire(reply=RETIRED),
    fx.CLAIM_RECORD_ROUTE,
    _static(
        method=fx.METHOD_POST,
        url=TARGET_ISSUE_LABELS_PATH,
        reply=fx.Reply(body=fx.label_list(names=(fx.LABEL_IN_PROGRESS,))),
    ),
    _static(
        method=fx.METHOD_POST,
        url=TARGET_ISSUE_ASSIGNEES_PATH,
        reply=fx.Reply(status=fx.CREATED, body=TAKEN_ON_THE_TARGET),
    ),
    _static(method=fx.METHOD_DELETE, url=TARGET_IN_PROGRESS_PATH, reply=fx.Reply(body=fx.label_list(names=()))),
    _static(method=fx.METHOD_DELETE, url=TARGET_ISSUE_ASSIGNEES_PATH, reply=fx.Reply(body=OPEN_ON_THE_TARGET)),
)

ISSUE_READ = (fx.METHOD_GET, fx.ISSUE_5_PATH)
PLACE_LABEL_READ = (fx.METHOD_GET, PLACE_CLAIM_LABEL_PATH)
PLACE_LABEL_CREATE = (fx.METHOD_POST, PLACE_LABELS_PATH)
PLACE_LABEL_RETIRE = (fx.METHOD_DELETE, PLACE_CLAIM_LABEL_PATH)
#: The one write of a team start that acquires: the place's ``sff-claim-5`` naming this claimer.
PLACE_LABEL_CREATED = fx.NonGetRequest(
    method=fx.METHOD_POST,
    path=PLACE_LABELS_PATH,
    body={
        fx.FIELD_NAME: fx.CLAIM_LABEL_NAME,
        fx.FIELD_COLOR: fx.CLAIM_LABEL_COLOR,
        fx.FIELD_DESCRIPTION: fx.CLAIM_DESCRIPTION,
    },
)
PLACE_LABEL_RETIRED = fx.NonGetRequest(method=fx.METHOD_DELETE, path=PLACE_CLAIM_LABEL_PATH)

#: The holder a refusal names, by the description of the label it refuses (AC-2.2, AC-2.3): another claimer's host
#: and run; another run of this host, that run. Any other description names no claimer.
HOLDER_PATTERNS: Mapping[str, Tuple[str, ...]] = {
    fx.OTHER_CLAIMER_DESCRIPTION: tuple(fx.HOLDER_NAMED.refusal),
    fx.ANOTHER_RUN_DESCRIPTION: tuple(fx.ANOTHER_RUN_NAMED.refusal),
}


def start_routes(*, issue: Mapping[str, Any], label_replies: Sequence[Any], create: Any = LABEL_CREATED) -> Tuple:
    """A team start's host: the target check, issue 5 on the target as ``issue``, the place's claim label answered
    with ``label_replies`` in turn, its create answered with ``create``, and ``TARGET_BAIT``."""
    return (
        *TARGET_CHECK,
        fx.issue_reads(entries=(issue,)),
        place_label_reads(replies=label_replies),
        place_label_create(reply=create),
        *TARGET_BAIT,
    )


def release_routes(*, label_replies: Sequence[Any], retire: Any = RETIRED) -> Tuple:
    """A team release's host: the target check, the place's claim label answered with ``label_replies``, its retire
    answered with ``retire``, and issue 5 on the target with ``TARGET_BAIT``, neither of which a team release sends."""
    return (
        *TARGET_CHECK,
        place_label_reads(replies=label_replies),
        place_label_retire(reply=retire),
        fx.issue_reads(entries=(TAKEN_ON_THE_TARGET,)),
        *TARGET_BAIT,
    )


def assert_after_the_target_check(*, run: Run, expected: Sequence[Tuple[str, str]], ordered: bool = True) -> None:
    """The run's first two requests are the target check's two repository reads, in either order (design C3 step 6),
    and the rest are exactly ``expected``: in order, or, with ``ordered`` false, in any order."""
    requests = sent_of(run=run)
    assert sorted(requests[:2]) == TARGET_CHECK_REQUESTS, (
        f"the run does not start with the target check's repository reads: {outcome_of(run=run)}"
    )
    rest = requests[2:]
    if ordered:
        assert rest == list(expected), (
            f"after the target check the run sent not {list(expected)}: {outcome_of(run=run)}"
        )
    else:
        assert sorted(rest) == sorted(expected), f"after the target check not {list(expected)}: {outcome_of(run=run)}"


def assert_the_refusal_names(*, run: Run, description: str) -> None:
    """A refusal over a claim label of ``description``: one naming another claimer names that holder
    (``HOLDER_PATTERNS``); one naming no claimer names the label and the claims place, the place where a person who
    can write there deletes it, and no record holds today's ``call`` (design C3, the team ``_retire_hint``)."""
    patterns = HOLDER_PATTERNS.get(description)
    if patterns is not None:
        assert messages_matching(run=run, patterns=patterns), f"no log record names the holder: {outcome_of(run=run)}"
        return
    naming = messages_holding(run=run, texts=(fx.CLAIM_LABEL_NAME, PLACE))
    assert naming, f"no log record names {fx.CLAIM_LABEL_NAME} and the claims place {PLACE}: {outcome_of(run=run)}"
    calling = messages_holding(run=run, texts=(DELETION_CALL,))
    assert calling == [], f"a team refusal names {DELETION_CALL!r}: {calling}"


def start_verdict() -> Dict[str, Any]:
    """A team start's verdict on issue 5 (design C3 ``_team_start``): claimed on the place and verified."""
    return {
        fx.FIELD_NUMBER: fx.CLAIM_NUMBER,
        fx.FIELD_STATE: fx.STATE_OPEN,
        KEY_CLAIMS: PLACE,
        fx.KEY_CLAIMED: True,
        fx.KEY_VERIFIED: True,
    }


def release_verdict(*, claimed: bool) -> Dict[str, Any]:
    """A team release's verdict on issue 5 (design C3 ``_team_release``): ``claimed`` true while a claim label
    remains on the place."""
    return {fx.FIELD_NUMBER: fx.CLAIM_NUMBER, KEY_CLAIMS: PLACE, fx.KEY_CLAIMED: claimed}


# --- AC-2.1: the start claims on the place and only reads the target -----------------------------------------------


@pytest.mark.parametrize(argnames="words", argvalues=START_SPELLINGS)
def test_team_start_claims_on_the_place_and_only_reads_the_target(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.1 (design C3 ``_team_start``): in team mode a start of issue 5, open on the target, assigned to another
    login and carrying the in-progress label, exits 0. Its requests are exactly the target check's two repository
    reads, the target issue's read, and the place's claim label read, create and re-read; its one write is the create
    of ``sff-claim-5`` naming the claimer on the place; it prints ``{number, state, claims, claimed, verified}``."""
    run = run_team(
        argv=(*words, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS),
        routes=start_routes(issue=TAKEN_ON_THE_TARGET, label_replies=(fx.NOT_FOUND, LABEL_OURS)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    assert_after_the_target_check(
        run=run, expected=(ISSUE_READ, PLACE_LABEL_READ, PLACE_LABEL_CREATE, PLACE_LABEL_READ)
    )
    assert writes_of(run=run) == [PLACE_LABEL_CREATED], outcome_of(run=run)
    assert verdict_of(run=run) == start_verdict(), outcome_of(run=run)


@pytest.mark.parametrize(argnames="words", argvalues=START_SPELLINGS)
def test_team_start_refuses_an_issue_that_is_not_open(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.1: in team mode a start of issue 5, closed on the target, exits 1 and writes nothing, on the place or on
    the target."""
    run = run_team(
        argv=(*words, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS),
        routes=start_routes(issue=CLOSED_ON_THE_TARGET, label_replies=(fx.NOT_FOUND, LABEL_OURS)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert run.stdout == "", outcome_of(run=run)


# --- AC-2.2: another holder, this claimer, a concurrent create, the fresh read --------------------------------------

HELD_BY_OTHERS = (
    pytest.param(fx.OTHER_CLAIMER_DESCRIPTION, (), id="another-claimer"),
    pytest.param(fx.OTHER_CLAIMER_DESCRIPTION, (fx.OPTION_FORCE,), id="another-claimer-forced"),
    pytest.param(fx.NO_CLAIMER_DESCRIPTION, (), id="no-claimer"),
    pytest.param(fx.NO_CLAIMER_DESCRIPTION, (fx.OPTION_FORCE,), id="no-claimer-forced"),
)


@pytest.mark.parametrize(argnames=("description", "options"), argvalues=HELD_BY_OTHERS)
def test_team_start_refuses_another_holder_or_none(
    description: str,
    options: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.2: in team mode a start over the place's claim label naming another claimer, or none, exits 1 with
    ``--force`` or without, writing nothing; it reads the target issue and the place's label only. The refusal names
    the holder; for a label naming none it names the label and the claims place, and no ``call``."""
    run = run_team(
        argv=(*START_WORDS, ISSUE_ARGUMENT, *options, *fx.CLAIMER_OPTIONS),
        routes=start_routes(issue=OPEN_ON_THE_TARGET, label_replies=(fx.label_held(description=description),)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(ISSUE_READ, PLACE_LABEL_READ))
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert_the_refusal_names(run=run, description=description)


@pytest.mark.parametrize(
    argnames="strict", argvalues=(pytest.param(False, id="re-claimed"), pytest.param(True, id="strict-refused"))
)
def test_team_start_reclaims_its_own_label(
    strict: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.2: in team mode a start over the place's claim label naming this claimer writes nothing and exits 0,
    verified by a fresh read of the place; under ``--strict`` it exits 1, writing nothing."""
    options = (fx.OPTION_STRICT,) if strict else ()
    run = run_team(
        argv=(*START_WORDS, ISSUE_ARGUMENT, *options, *fx.CLAIMER_OPTIONS),
        routes=start_routes(issue=OPEN_ON_THE_TARGET, label_replies=(LABEL_OURS,)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    if strict:
        assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
        assert writes_of(run=run) == [], outcome_of(run=run)
        return
    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(ISSUE_READ, PLACE_LABEL_READ, PLACE_LABEL_READ))
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert verdict_of(run=run) == start_verdict(), outcome_of(run=run)


@pytest.mark.parametrize(
    argnames="reread",
    argvalues=(
        pytest.param(fx.label_held(description=fx.OTHER_CLAIMER_DESCRIPTION), id="re-read-names-another"),
        pytest.param(fx.NOT_FOUND, id="re-read-shows-none"),
    ),
)
def test_team_start_loses_a_concurrent_create(
    reread: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.2: in team mode a start whose create of ``sff-claim-5`` on the place answers that the name is taken
    (``422`` ``already_exists``) exits 1, its one write the refused create. Where the place's re-read names another
    claimer the refusal names that holder; where it shows none, a record names ``sff-claim-5`` and no record holds the
    create's own status line."""
    run = run_team(
        argv=START_ARGV,
        routes=start_routes(
            issue=OPEN_ON_THE_TARGET, label_replies=(fx.NOT_FOUND, reread), create=fx.LABEL_ALREADY_EXISTS
        ),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
    assert_after_the_target_check(
        run=run, expected=(ISSUE_READ, PLACE_LABEL_READ, PLACE_LABEL_CREATE, PLACE_LABEL_READ)
    )
    assert writes_of(run=run) == [PLACE_LABEL_CREATED], outcome_of(run=run)
    if reread is not fx.NOT_FOUND:
        assert_the_refusal_names(run=run, description=fx.OTHER_CLAIMER_DESCRIPTION)
        return
    assert messages_holding(run=run, texts=(fx.CLAIM_LABEL_NAME,)), outcome_of(run=run)
    statuses = [message for message in run.messages if STATUS_LINE_RE.search(message)]
    assert statuses == [], f"the refusal carries the create's own status line: {statuses}"


def test_team_start_fails_when_the_fresh_read_shows_no_label(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.2: in team mode a start whose create lands but whose fresh read of the place shows no ``sff-claim-5``
    exits 1 and prints no verdict: it exits 0 only when a fresh read shows the label naming this claimer."""
    run = run_team(
        argv=START_ARGV,
        routes=start_routes(issue=OPEN_ON_THE_TARGET, label_replies=(fx.NOT_FOUND,)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
    assert_after_the_target_check(
        run=run, expected=(ISSUE_READ, PLACE_LABEL_READ, PLACE_LABEL_CREATE, PLACE_LABEL_READ)
    )
    assert writes_of(run=run) == [PLACE_LABEL_CREATED], outcome_of(run=run)
    assert run.stdout == "", outcome_of(run=run)


# --- AC-2.3: the release -------------------------------------------------------------------------------------------


@pytest.mark.parametrize(argnames="words", argvalues=RELEASE_SPELLINGS)
def test_team_release_retires_its_own_label_on_the_place(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3 (design C3 ``_team_release``): in team mode a plain release over the place's claim label naming this
    claimer retires it on the place and exits 0; past the target check it reads the place's label and sends the one
    ``DELETE``, nothing to the target; it prints ``{number, claims, claimed}``, ``claimed`` false."""
    run = run_team(
        argv=(*words, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS),
        routes=release_routes(label_replies=(LABEL_OURS,)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(PLACE_LABEL_READ, PLACE_LABEL_RETIRE))
    assert writes_of(run=run) == [PLACE_LABEL_RETIRED], outcome_of(run=run)
    assert verdict_of(run=run) == release_verdict(claimed=False), outcome_of(run=run)


@pytest.mark.parametrize(
    argnames="description",
    argvalues=(
        pytest.param(fx.OTHER_CLAIMER_DESCRIPTION, id="another-claimer"),
        pytest.param(fx.ANOTHER_RUN_DESCRIPTION, id="another-run-of-this-host"),
        pytest.param(fx.NO_CLAIMER_DESCRIPTION, id="no-claimer"),
    ),
)
def test_team_release_refuses_another_or_no_claimer(
    description: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3: in team mode a plain release over the place's claim label naming another claimer, or none, exits 1
    with no write; the refusal names the holder, or, for a label naming none, the label and the claims place, and no
    ``call``."""
    run = run_team(
        argv=RELEASE_ARGV,
        routes=release_routes(label_replies=(fx.label_held(description=description),)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_API_ERROR, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(PLACE_LABEL_READ,))
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert_the_refusal_names(run=run, description=description)


@pytest.mark.parametrize(argnames="words", argvalues=RELEASE_SPELLINGS)
def test_team_release_of_no_label_writes_nothing(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3: in team mode a plain release where the place holds no ``sff-claim-5`` writes nothing and exits 0,
    printing ``{number, claims, claimed: false}``."""
    run = run_team(
        argv=(*words, ISSUE_ARGUMENT, *fx.CLAIMER_OPTIONS),
        routes=release_routes(label_replies=(fx.NOT_FOUND,)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(PLACE_LABEL_READ,))
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert verdict_of(run=run) == release_verdict(claimed=False), outcome_of(run=run)


CLAIM_HOST_RELEASES = (
    pytest.param(fx.label_held(description=fx.OTHER_CLAIMER_DESCRIPTION), True, id="that-hosts-label-retired"),
    pytest.param(LABEL_OURS, False, id="another-hosts-label-kept"),
    pytest.param(fx.label_held(description=fx.NO_CLAIMER_DESCRIPTION), False, id="a-label-naming-none-kept"),
    pytest.param(fx.NOT_FOUND, False, id="no-label"),
)


@pytest.mark.parametrize(argnames=("label", "retired"), argvalues=CLAIM_HOST_RELEASES)
def test_team_release_by_claim_host(
    label: Any,
    retired: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3, DL-004: in team mode ``release-issue 5 --claim-host worker-b`` retires the place's claim label naming
    host ``worker-b``, whatever its run, and otherwise writes nothing; it exits 0 either way, its verdict's
    ``claimed`` true while a claim label remains on the place."""
    run = run_team(
        argv=(*RELEASE_WORDS, ISSUE_ARGUMENT, fx.OPTION_CLAIM_HOST, fx.OTHER_HOST),
        routes=release_routes(label_replies=(label,)),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    expected = (PLACE_LABEL_READ, PLACE_LABEL_RETIRE) if retired else (PLACE_LABEL_READ,)
    assert_after_the_target_check(run=run, expected=expected)
    assert writes_of(run=run) == ([PLACE_LABEL_RETIRED] if retired else []), outcome_of(run=run)
    remains = not retired and label is not fx.NOT_FOUND
    assert verdict_of(run=run) == release_verdict(claimed=remains), outcome_of(run=run)


def test_team_release_counts_a_404_retired(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.3: in team mode a plain release whose retire of the place's claim label answers ``404`` (another release
    retired it) counts it retired: exit 0, the one ``DELETE`` sent, nothing to the target, ``claimed`` false."""
    run = run_team(
        argv=RELEASE_ARGV,
        routes=release_routes(label_replies=(LABEL_OURS,), retire=fx.NOT_FOUND),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(PLACE_LABEL_READ, PLACE_LABEL_RETIRE))
    assert writes_of(run=run) == [PLACE_LABEL_RETIRED], outcome_of(run=run)
    assert verdict_of(run=run) == release_verdict(claimed=False), outcome_of(run=run)


# --- AC-2.4: the claim check ---------------------------------------------------------------------------------------

CLAIM_CHECKS = (
    pytest.param(fx.STATE_OPEN, True, fx.EXIT_OK, id="open-and-held-on-the-place"),
    pytest.param(fx.STATE_OPEN, False, fx.EXIT_OPEN_AND_UNCLAIMED, id="open-and-none-on-the-place"),
    pytest.param(fx.STATE_CLOSED, True, fx.EXIT_OK, id="closed-and-held-on-the-place"),
    pytest.param(fx.STATE_CLOSED, False, fx.EXIT_OK, id="closed-and-none-on-the-place"),
)


@pytest.mark.parametrize(argnames="words", argvalues=CLAIM_CHECK_SPELLINGS)
@pytest.mark.parametrize(argnames=("state", "held", "expected"), argvalues=CLAIM_CHECKS)
def test_team_claim_check_exits_3_only_when_open_and_the_place_holds_no_label(
    state: str,
    held: bool,
    expected: int,
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.4 (design C3 ``_team_claim_check``): in team mode the claim check of issue 5, which carries the
    in-progress label and an assignee on the target, reads the target issue and the place's claim label, writes
    nothing, and exits 3 only when the issue is open and the place holds no ``sff-claim-5``, else 0: the target's
    label and assignee do not count. It prints today's keys and ``claims``, ``claimed`` the place's label alone."""
    issue = fx.claim_entry(state=state, labels=(fx.LABEL_IN_PROGRESS,), assignees=(fx.OTHER_LOGIN,))
    label = fx.label_held(description=fx.OTHER_CLAIMER_DESCRIPTION) if held else fx.NOT_FOUND
    run = run_team(
        argv=(*words, ISSUE_ARGUMENT),
        routes=(*TARGET_CHECK, fx.issue_reads(entries=(issue,)), place_label_reads(replies=(label,)), *TARGET_BAIT),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == expected, outcome_of(run=run)
    assert_after_the_target_check(run=run, expected=(ISSUE_READ, PLACE_LABEL_READ), ordered=False)
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert verdict_of(run=run) == {
        fx.FIELD_NUMBER: fx.CLAIM_NUMBER,
        fx.FIELD_STATE: state,
        fx.FIELD_LABELS: [fx.LABEL_IN_PROGRESS],
        fx.FIELD_ASSIGNEES: [fx.OTHER_LOGIN],
        fx.KEY_CLAIMED: held,
        fx.KEY_EXIT_CODE: expected,
        KEY_CLAIMS: PLACE,
    }, outcome_of(run=run)


# --- AC-2.5: an unreadable record; a claims place the wrapper refuses ----------------------------------------------

#: Records ``install_mode`` cannot read, and no-commit records whose ``claims`` member is no claims place (AC-1.3).
UNREADABLE_RECORDS = (
    pytest.param(b"\xff\xfe{", id="not-utf-8"),
    pytest.param(b"{not json", id="not-json"),
    pytest.param(b"[]\n", id="not-an-object"),
    pytest.param(b'{"mode": "shared"}\n', id="another-mode"),
    pytest.param(team_record(place=None), id="claims-null"),
    pytest.param(team_record(place=PLACE_ID), id="claims-a-number"),
    pytest.param(team_record(place=[PLACE]), id="claims-a-list"),
    pytest.param(team_record(place=PLACE_NAME), id="claims-one-part"),
    pytest.param(team_record(place=f"{PLACE_OWNER}//{PLACE_NAME}"), id="claims-an-empty-part"),
)
TARGET_LABELS_PATH = fx.LABELS_PATH
#: The target's repository labels, which the list verb reads outside team mode.
TARGET_LABELS = (
    label_entry(label_id=801, name="sff-claim-9", description=fx.OTHER_CLAIMER_DESCRIPTION),
    label_entry(label_id=802, name=fx.LABEL_ENHANCEMENT, description=None),
    label_entry(label_id=803, name=fx.CLAIM_LABEL_NAME, description=fx.CLAIM_DESCRIPTION),
)
TARGET_LABELS_ROUTE = fx.ListRouteSpec(url=TARGET_LABELS_PATH, items=TARGET_LABELS)
TARGET_CLAIMS_LISTED = [
    {fx.FIELD_NUMBER: fx.CLAIM_NUMBER, KEY_HOST: fx.CLAIM_HOST, KEY_RUN: fx.CLAIM_RUN},
    {fx.FIELD_NUMBER: 9, KEY_HOST: fx.OTHER_HOST, KEY_RUN: fx.OTHER_RUN},
]


@dataclass(frozen=True)
class RecordRow:
    """A claims verb run beside an unreadable record: its argv and routes, and the exit of its no-record run, which
    the run repeats (None: the verb is refused, exit 2 naming the record)."""

    argv: Tuple[str, ...]
    routes: Tuple[Any, ...] = ()
    control_exit: Optional[int] = None


UNREADABLE_RECORD_VERBS = (
    pytest.param(RecordRow(argv=START_ARGV), id="start-issue"),
    pytest.param(RecordRow(argv=RELEASE_ARGV), id="release-issue"),
    pytest.param(
        RecordRow(
            argv=CLAIM_CHECK_ARGV,
            routes=(fx.issue_reads(entries=(OPEN_ON_THE_TARGET,)), fx.claim_label_reads(replies=(fx.NOT_FOUND,))),
            control_exit=fx.EXIT_OPEN_AND_UNCLAIMED,
        ),
        id="claim-check",
    ),
    pytest.param(RecordRow(argv=LIST_WORDS, routes=(TARGET_LABELS_ROUTE,), control_exit=fx.EXIT_OK), id="list-claims"),
)


def assert_refused_naming_the_record(*, run: Run) -> None:
    """A refusal of AC-2.5: exit 2, no request, nothing printed, and one log record naming the mode record."""
    assert run.exit_code == fx.EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"
    assert run.stdout == "", outcome_of(run=run)
    forms = path_texts(path=record_path(root=run.root))
    naming = [message for message in run.messages if any(form in message for form in forms)]
    assert len(naming) == 1, f"no single log record names the record: {outcome_of(run=run)}"


def assert_sent_as(*, run: Run, control: Run) -> None:
    """``run`` exits, prints and sends exactly as ``control`` did."""
    compared = f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"
    assert run.exit_code == control.exit_code, compared
    assert run.stdout == control.stdout, compared
    assert run.requests == control.requests, compared


@pytest.mark.parametrize(argnames="row", argvalues=UNREADABLE_RECORD_VERBS)
@pytest.mark.parametrize(argnames="record", argvalues=UNREADABLE_RECORDS)
def test_an_unreadable_record_refuses_start_and_release_and_leaves_the_reads_alone(
    record: bytes,
    row: RecordRow,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.5, DL-013 (design C3 steps 2 and 3): with a mode record ``install_mode`` cannot read, or a no-commit record
    whose ``claims`` member is no claims place, the start and release verbs exit 2 with no request and one log record
    naming the record; the claim check and the list verb read the target exactly as with no record, whose run exits
    as the row says having sent a ``GET``."""
    if row.control_exit is None:
        run = run_team(
            argv=row.argv,
            routes=row.routes,
            record=record,
            root=tmp_path / TEAM_DIR,
            monkeypatch=monkeypatch,
            capsys=capsys,
            caplog=caplog,
        )
        assert_refused_naming_the_record(run=run)
        return
    control = run_team(
        argv=row.argv,
        routes=row.routes,
        record=None,
        root=tmp_path / CONTROL_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert control.exit_code == row.control_exit, f"the control run: {outcome_of(run=control)}"
    assert any(request.method == fx.METHOD_GET for request in control.requests), outcome_of(run=control)

    run = run_team(
        argv=row.argv,
        routes=row.routes,
        record=record,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_as(run=run, control=control)


@dataclass(frozen=True)
class BadPlace:
    """A claims place ``_refuse_no_commit`` refuses (design C3 steps 5 and 6): the place recorded, the routes of its
    repository reads, the repository paths the refusal may read, and the one of them whose read fails, after which
    nothing is sent (None: no read fails, and the refusal sends exactly the reads of ``reads``)."""

    place: str
    routes: Tuple[Any, ...] = ()
    reads: Tuple[str, ...] = ()
    failing_read: Optional[str] = None


def repository_path(*, place: str) -> str:
    """The ``repos/get`` path of the repository ``place`` names."""
    return f"{REPOSITORY_PATH_PREFIX}{place}"


#: The target in other case, and a former name of the target, whose reads GitHub answers with the target's ``id``.
TARGET_IN_OTHER_CASE = TARGET.upper()
TARGET_FORMER_NAME = f"{fx.OWNER}/wrapper-before-its-rename"


def _the_target_as(*, place: str) -> BadPlace:
    """The place ``place`` whose ``repos/get`` answers the target's ``id``: both reads are sent, then the refusal."""
    path = repository_path(place=place)
    body = repository_body(repository_id=TARGET_ID, full_name=TARGET)
    return BadPlace(
        place=place, routes=(repository_read(path=path, body=body), TARGET_READ), reads=(path, fx.REPOSITORY_PATH)
    )


class UnansweredReply:
    """A read that gets no answer (DL-015), routed where a ``github_wrapper_fixtures.Reply`` is: the fake host records
    the request and asks the reply for its ``response``, which raises ``kind(text)``, as a sent request raises outside
    urllib's ``URLError`` wrapping when the host closes the connection before the status line or a read times out (the
    entry script's ``UNANSWERED_REQUEST_ERRORS``)."""

    def __init__(self, *, kind: Type[Exception], text: str) -> None:
        self.kind = kind
        self.text = text

    def response(self, *, url: str) -> Any:
        """Raise ``kind(text)`` in place of the answer to ``url``."""
        del url  # no answer arrives, whatever was asked
        raise self.kind(self.text)  # positional: an OSError and an HTTPException take their message positionally only


#: The host closed the connection before the status line; a read timed out.
PLACE_UNANSWERED = UnansweredReply(
    kind=http.client.RemoteDisconnected, text="Remote end closed connection without response"
)
TARGET_UNANSWERED = UnansweredReply(kind=socket.timeout, text="timed out")


def _failing(*, place_reply: Any = None, target_reply: Any = None) -> BadPlace:
    """The place ``team/claims`` whose read answers ``place_reply``, or whose target's read answers ``target_reply``:
    nothing is sent after the read that fails."""
    place = PLACE_READ if place_reply is None else _static(method=fx.METHOD_GET, url=PLACE_PATH, reply=place_reply)
    target = (
        TARGET_READ
        if target_reply is None
        else _static(method=fx.METHOD_GET, url=fx.REPOSITORY_PATH, reply=target_reply)
    )
    failing = PLACE_PATH if place_reply is not None else fx.REPOSITORY_PATH
    return BadPlace(place=PLACE, routes=(place, target), reads=TARGET_CHECK_PATHS, failing_read=failing)


BAD_PLACES = (
    pytest.param(BadPlace(place="a/b/c"), id="three-parts"),
    pytest.param(BadPlace(place="123"), id="a-number"),
    pytest.param(BadPlace(place="./x"), id="a-dot-part"),
    pytest.param(_the_target_as(place=TARGET_IN_OTHER_CASE), id="the-target-in-other-case"),
    pytest.param(_the_target_as(place=TARGET_FORMER_NAME), id="a-former-name-of-the-target"),
    pytest.param(_failing(place_reply=fx.NOT_FOUND), id="place-not-found"),
    pytest.param(_failing(place_reply=fx.Reply(body={FIELD_FULL_NAME: PLACE})), id="place-without-an-id"),
    pytest.param(
        _failing(place_reply=fx.Reply(body=repository_body(repository_id=str(PLACE_ID), full_name=PLACE))),
        id="place-id-not-an-integer",
    ),
    pytest.param(_failing(place_reply=PLACE_UNANSWERED), id="place-read-unanswered"),
    pytest.param(_failing(target_reply=fx.NOT_FOUND), id="target-not-found"),
    pytest.param(_failing(target_reply=fx.Reply(body={FIELD_FULL_NAME: TARGET})), id="target-without-an-id"),
    pytest.param(_failing(target_reply=TARGET_UNANSWERED), id="target-read-unanswered"),
)


def assert_the_refusal_reads(*, run: Run, case: BadPlace) -> None:
    """The refusal sent only repository reads of ``case.reads``, each at most once: exactly those where no read
    fails, else ending with the read that fails."""
    paths = [request.path for request in run.requests]
    assert all(request.method == fx.METHOD_GET for request in run.requests), outcome_of(run=run)
    if case.failing_read is None:
        assert sorted(paths) == sorted(case.reads), f"the refusal sent not {list(case.reads)}: {outcome_of(run=run)}"
        return
    assert set(paths) <= set(case.reads) and len(paths) == len(set(paths)), outcome_of(run=run)
    assert paths[-1:] == [case.failing_read], f"a request after the read that fails: {outcome_of(run=run)}"


@pytest.mark.parametrize(argnames="argv", argvalues=FOUR_VERBS)
@pytest.mark.parametrize(argnames="case", argvalues=BAD_PLACES)
def test_a_bad_claims_place_refuses_every_claims_verb_with_exit_2(
    case: BadPlace,
    argv: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-2.5, DL-015 (design C3 steps 5 and 6): in team mode a claims place that is no ``<owner>/<name>`` (three
    parts, digits, a ``.`` part: nothing sent), one whose ``repos/get`` answers the target's ``id`` (the target in
    other case, a former name of it: the two reads sent), and one whose read, or the target's, answers ``404`` or no
    integer ``id`` or gets no answer (no request after the read that fails) make each of the four claims verbs exit 2
    with no write, one log record naming the place."""
    run = run_team(
        argv=argv,
        routes=(*case.routes, fx.issue_reads(entries=(OPEN_ON_THE_TARGET,)), *TARGET_BAIT),
        record=team_record(place=case.place),
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_REFUSED, outcome_of(run=run)
    assert writes_of(run=run) == [], outcome_of(run=run)
    assert run.stdout == "", outcome_of(run=run)
    assert_the_refusal_reads(run=run, case=case)
    assert_one_message(run=run, texts=(NAMED_PLACE.format(place=case.place),))


# --- AC-3.1: the list verb -----------------------------------------------------------------------------------------

#: More labels than GitHub's largest page (``per_page`` 100), so the place's labels take two pages.
FILLER_COUNT = 100
FILLER_ID_BASE = 1000
FILLER_DESCRIPTION = "An area of the product"
PLACE_LABELS = (
    label_entry(label_id=901, name="sff-claim-12", description=fx.CLAIM_DESCRIPTION),
    # An unrelated label whose description names a claimer: the name alone decides.
    label_entry(label_id=902, name="bug", description=fx.OTHER_CLAIMER_DESCRIPTION),
    *(
        label_entry(label_id=FILLER_ID_BASE + index, name=f"area-{index:03d}", description=FILLER_DESCRIPTION)
        for index in range(FILLER_COUNT)
    ),
    label_entry(label_id=903, name="sff-claim-7", description=fx.NO_CLAIMER_DESCRIPTION),
    label_entry(label_id=904, name="sff-claim-05", description=fx.CLAIM_DESCRIPTION),
    label_entry(label_id=905, name="sff-claim-", description=fx.CLAIM_DESCRIPTION),
    label_entry(label_id=906, name="sff-claim-3", description=fx.OTHER_CLAIMER_DESCRIPTION),
)
PLACE_CLAIMS_LISTED = [
    {fx.FIELD_NUMBER: 3, KEY_HOST: fx.OTHER_HOST, KEY_RUN: fx.OTHER_RUN},
    {fx.FIELD_NUMBER: 7, fx.FIELD_DESCRIPTION: fx.NO_CLAIMER_DESCRIPTION},
    {fx.FIELD_NUMBER: 12, KEY_HOST: fx.CLAIM_HOST, KEY_RUN: fx.CLAIM_RUN},
]


@pytest.mark.parametrize(argnames="words", argvalues=LIST_SPELLINGS)
def test_the_list_verb_prints_every_claim_label_of_the_place(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.1 (design C3, the list verb): in team mode ``list-claims`` and ``issue claims`` exit 0 and print, as one
    JSON list sorted by number, every claim label of the place over its two pages: ``{number, host, run}`` for a
    label naming a claimer, ``{number, description}`` for one naming none; every other label, a claimer's
    description on an unrelated name and ``sff-claim-05`` included, is left out. Past the target check every request
    is a ``GET`` of the place's labels."""
    run = run_team(
        argv=words,
        routes=(*TARGET_CHECK, fx.ListRouteSpec(url=PLACE_LABELS_PATH, items=PLACE_LABELS), TARGET_LABELS_ROUTE),
        record=TEAM_RECORD,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    requests = sent_of(run=run)
    assert sorted(requests[:2]) == TARGET_CHECK_REQUESTS, outcome_of(run=run)
    pages = requests[2:]
    assert pages and set(pages) == {(fx.METHOD_GET, PLACE_LABELS_PATH)}, outcome_of(run=run)
    assert verdict_of(run=run) == PLACE_CLAIMS_LISTED, outcome_of(run=run)


OUTSIDE_TEAM_RECORDS = (
    pytest.param(None, id="no-record"),
    pytest.param(COMMITTED_RECORD, id="committed"),
    pytest.param(NO_COMMIT_RECORD, id="no-commit-without-claims"),
)


@pytest.mark.parametrize(argnames="words", argvalues=LIST_SPELLINGS)
@pytest.mark.parametrize(argnames="record", argvalues=OUTSIDE_TEAM_RECORDS)
def test_the_list_verb_reads_the_target_outside_team_mode(
    record: Optional[bytes],
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-3.1: with no record, a committed record, or a no-commit record holding no claims place, the list verb exits 0
    and prints the claim labels of the target, sending only ``GET`` requests of the target's labels."""
    run = run_team(
        argv=words,
        routes=(*TARGET_CHECK, TARGET_LABELS_ROUTE),
        record=record,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    requests = sent_of(run=run)
    assert requests and set(requests) == {(fx.METHOD_GET, TARGET_LABELS_PATH)}, outcome_of(run=run)
    assert verdict_of(run=run) == TARGET_CLAIMS_LISTED, outcome_of(run=run)


# --- AC-5.1: the test marker --------------------------------------------------------------------------------------

#: Issue 5 of the ephemeral target and its claim label: the reads today's claim check sends there.
EPHEMERAL_CLAIM_CHECK_BAIT = (
    _static(
        method=fx.METHOD_GET,
        url=f"{EPHEMERAL_TARGET_PATH}/issues/{fx.CLAIM_NUMBER}",
        reply=fx.Reply(body=OPEN_ON_THE_TARGET),
    ),
    _static(method=fx.METHOD_GET, url=f"{EPHEMERAL_TARGET_PATH}/labels/{fx.CLAIM_LABEL_NAME}", reply=fx.NOT_FOUND),
)


@pytest.mark.parametrize(argnames="argv", argvalues=FOUR_VERBS)
@pytest.mark.parametrize(
    argnames="place", argvalues=(pytest.param("owner/real", id="owner-real"), pytest.param("a/b/c", id="three-parts"))
)
def test_the_marker_refuses_a_claims_place_that_is_not_a_test_one(
    place: str,
    argv: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-5.1 (design C3 step 4): with the test marker set, an ``sff-test-*`` target and a team record whose claims
    place is no ``sff-test-*`` repository, each of the four claims verbs exits 2 and sends no request, one log record
    naming the claims place and the test marker."""
    monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)

    run = run_team(
        argv=argv,
        routes=EPHEMERAL_CLAIM_CHECK_BAIT,
        record=team_record(place=place),
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
        project=EPHEMERAL_PROJECT,
    )

    assert run.exit_code == fx.EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"
    assert_one_message(run=run, texts=(MARKER_OPTION, NAMED_PLACE.format(place=place)))


# --- UB-1: outside team mode the claim verbs address the target ----------------------------------------------------

OUTSIDE_TEAM_CLAIM_RECORDS = (
    pytest.param(None, id="no-record"),
    pytest.param(COMMITTED_RECORD, id="committed"),
    pytest.param(record_bytes(document={FIELD_MODE: MODE_COMMITTED, FIELD_CLAIMS: None}), id="committed-claims-null"),
    pytest.param(record_bytes(document={FIELD_MODE: MODE_COMMITTED, FIELD_CLAIMS: PLACE}), id="committed-claims-place"),
)
TARGET_CLAIM_GOLDENS = (
    pytest.param("start-issue/exit-0/open-and-unclaimed", id="start-issue"),
    pytest.param("issue/start/exit-0/open-and-unclaimed", id="issue-start"),
    pytest.param("release-issue/exit-0/your-claim-retired-then-the-issue-cleared", id="release-issue"),
    pytest.param("claim-check/exit-3/open-and-unclaimed", id="claim-check"),
)


def golden_case(*, name: str) -> Any:
    """The row of ``CASES`` named ``name``; a name no row holds fails the test rather than its collection."""
    cases = {case.name: case for case in fx.CASES}
    assert name in cases, f"github_wrapper_fixtures.CASES holds no case {name!r}"
    return cases[name]


@pytest.mark.parametrize(argnames="golden", argvalues=TARGET_CLAIM_GOLDENS)
@pytest.mark.parametrize(argnames="record", argvalues=OUTSIDE_TEAM_CLAIM_RECORDS)
def test_outside_team_mode_the_claim_verbs_address_the_target(
    record: Optional[bytes],
    golden: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-1: with no record, a committed record, and a committed record holding ``claims`` (null, or a claims place),
    the start, release and claim check verbs claim, release and check on the target exactly as their golden case
    says: its exit code, its standard output and its requests other than ``GET``."""
    case = golden_case(name=golden)

    run = run_team(
        argv=case.argv,
        routes=case.routes,
        record=record,
        root=tmp_path / TEAM_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
        project=case.project,
    )

    fx.assert_outcome(case=case, outcome=fx.Outcome(stdout=run.stdout, exit_code=run.exit_code, requests=run.requests))


# --- Issue #186 UB-2: a claims place answering another name -------------------------------------------------------

#: The name the place answers to its ``repos/get``, with its own ``id``: the recorded ``team/claims`` is a former name
#: of it, whose redirect GitHub follows (docs/api-reference/github/rest/repos.md "Get a repository").
PLACE_CURRENT_NAME = f"{PLACE_OWNER}/claims-after-its-rename"
RENAMED_PLACE_READ = repository_read(
    path=PLACE_PATH, body=repository_body(repository_id=PLACE_ID, full_name=PLACE_CURRENT_NAME)
)
#: The target check of issue #191 design C3 step 6 where the place answers another name.
RENAMED_TARGET_CHECK = (RENAMED_PLACE_READ, TARGET_READ)
OWN_NAME_DIR = "own-name"
ANOTHER_NAME_DIR = "another-name"


@dataclass(frozen=True)
class ClaimsVerbRow:
    """A claims verb run in team mode: its argv, the routes of its requests after the target check, and the exit of
    its run where the place answers its own name."""

    argv: Tuple[str, ...]
    routes: Tuple[Any, ...]
    exit_code: int


CLAIMS_VERB_ROWS = (
    pytest.param(
        ClaimsVerbRow(
            argv=START_ARGV,
            routes=(
                fx.issue_reads(entries=(OPEN_ON_THE_TARGET,)),
                place_label_reads(replies=(fx.NOT_FOUND, LABEL_OURS)),
                place_label_create(reply=LABEL_CREATED),
                *TARGET_BAIT,
            ),
            exit_code=fx.EXIT_OK,
        ),
        id="start-issue",
    ),
    pytest.param(
        ClaimsVerbRow(
            argv=RELEASE_ARGV,
            routes=(
                place_label_reads(replies=(LABEL_OURS,)),
                place_label_retire(reply=RETIRED),
                fx.issue_reads(entries=(TAKEN_ON_THE_TARGET,)),
                *TARGET_BAIT,
            ),
            exit_code=fx.EXIT_OK,
        ),
        id="release-issue",
    ),
    pytest.param(
        ClaimsVerbRow(
            argv=CLAIM_CHECK_ARGV,
            routes=(
                fx.issue_reads(entries=(OPEN_ON_THE_TARGET,)),
                place_label_reads(replies=(fx.NOT_FOUND,)),
                *TARGET_BAIT,
            ),
            exit_code=fx.EXIT_OPEN_AND_UNCLAIMED,
        ),
        id="claim-check",
    ),
    pytest.param(
        ClaimsVerbRow(
            argv=LIST_WORDS,
            routes=(fx.ListRouteSpec(url=PLACE_LABELS_PATH, items=PLACE_LABELS), TARGET_LABELS_ROUTE),
            exit_code=fx.EXIT_OK,
        ),
        id="list-claims",
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=CLAIMS_VERB_ROWS)
def test_a_claims_place_answering_another_name_runs_the_claims_verbs(
    row: ClaimsVerbRow,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #186 UB-2 (its design C3 step 6, DL-012: the ``full_name`` check is the companion caller's, outside
    ``_compare_with_target``): in team mode with no companion bound, a claims place whose ``repos/get`` answers another
    ``full_name`` than the recorded ``team/claims`` and its own ``id`` is not refused: each of the four claims verbs
    exits, prints and sends exactly as where the place answers its own name, which exits as the row says, and its
    first two requests are the target check's repository reads."""
    control = run_team(
        argv=row.argv,
        routes=(*TARGET_CHECK, *row.routes),
        record=TEAM_RECORD,
        root=tmp_path / OWN_NAME_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert control.exit_code == row.exit_code, (
        f"the run where the place answers its own name: {outcome_of(run=control)}"
    )

    run = run_team(
        argv=row.argv,
        routes=(*RENAMED_TARGET_CHECK, *row.routes),
        record=TEAM_RECORD,
        root=tmp_path / ANOTHER_NAME_DIR,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_as(run=run, control=control)
    assert sorted(sent_of(run=run)[:2]) == TARGET_CHECK_REQUESTS, (
        f"the run does not start with the target check's repository reads: {outcome_of(run=run)}"
    )
