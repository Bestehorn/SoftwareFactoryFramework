"""Tests of the product GitHub wrapper's no-commit refusal (issue #172 design C3; AC-1.1, AC-1.2, AC-6.4, UB-1, UB-3,
UB-5).

In a no-commit install (the mode record ``framework-install-mode.json`` in the clone's git common directory holds
``"mode": "no-commit"``) the entry script ``scripts/github_wrapper.py`` refuses every refused verb of the requirements'
Glossary before the steward or any handler runs: exit 2, no request, no steward started, and one log record naming the
verb, the no-commit mode and the record (design C3 step 3). ``create-pr`` opens its pull request only where the
record's disclosure answer is ``not-required``; ``required`` and ``unasked`` refuse naming the answer (C3 step 4). A
record that exists and ``install_mode`` cannot read refuses a write naming it and its problem, and leaves a read alone
(AC-1.2). A committed record changes nothing (UB-1), no subcommand outside the Glossary changes or starts a process
(UB-3), and the test marker's refusal still comes first (UB-5).

Every test runs the entry script's ``main(argv=...)`` in-process, as ``test_github_wrapper_marker.py`` does, in a
``git init`` directory whose ``.git`` holds the record and whose ``.git/config`` names a GitHub ``origin``
(``github_wrapper_fixtures.enter_project``, the fixtures module loaded by path), against the fake GitHub host, which
records every request in ``Run.requests``; ``steward_delegate`` is replaced by a ``StewardRecorder``, which records
every steward start, so "nothing was sent" is an assertion on two empty lists. Each refused row first runs the same
argv with no record, which sends its request or starts the steward, so a refusal is judged against an argv that writes.
The golden cases of ``github_wrapper_fixtures.CASES`` give most argv and their host routes. No test opens a connection.

``test_every_subcommand_is_classified`` walks the entry script's parser and judges each leaf with the classifier design
C3 step 1 names, ``_no_commit_kind(*, args)``, which returns ``REFUSED``, ``OPENS_PULL`` or None, and, since issue #191
(design C3 § Classification), ``CLAIMS_WRITE`` for the start and release verbs and ``CLAIMS_READ`` for the claim check
and the list verb. Issue #191's rows here keep the rest as it was in a team clone (a no-commit record holding the
claims place ``team/claims``): a ``call`` of a write record naming the place stays refused (UB-3), the marker's refusal
still comes first (UB-6), and a failing import leaves the claim check and the list verb reading the target (UB-1);
the team verbs themselves are ``test_github_wrapper_team_claims.py``'s.

Design C3 step 2's import of ``install_mode`` is judged through the wrapper's own import statement: a meta path finder
put first on ``sys.meta_path`` (``InstallModeImport``) answers for ``install_mode`` alone, as a missing module
(``MissingInstallMode``: UB-1, the verb is sent) or as a module whose import raises (``FailingInstallMode``: exit 2,
naming the error). ``call`` of an ID no record declares is classified None and reaches ``cmd_call``'s own refusal.

Issue #186 (its design C3 and § The verb routing table) adds the tracker class: ``_is_tracker(*, args)`` answers true
for a tracker verb, a handler of ``TRACKER_HANDLERS`` or ``call`` of a tracker record, and false for a pull-request
verb, and the classification test judges every leaf with it. Every tracker verb looks for a companion through
``install_mode`` (C3 step 2), so the UB-1 rows gain tracker reads, which read the target as before with no record, a
committed one, no ``install_mode`` or one whose import fails; a tracker verb may start the mode read's one process and
a pull-request verb none. The marker's refusal still comes first in companion mode (UB-5): a clone whose root record
names a companion checkout (``bind_companion``).

Run: ``python scripts/run_tests.py src/payload/test/test_github_wrapper_no_commit.py`` (no network).
"""

from __future__ import annotations

import abc
import argparse
import functools
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import json
import logging
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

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
WRAPPER_MODULE = "github_wrapper_no_commit_under_test"
STEWARD_DELEGATE = "steward_delegate"
CALL_MODULE = "github_api.commands.call"
CALL_MODULE_PATH = SCRIPTS_DIR / "github_api" / "commands" / "call.py"
GATED_OPERATIONS = "GATED_OPERATIONS"
DESTRUCTIVE_OPERATIONS = "DESTRUCTIVE_OPERATIONS"

# --- The mode record (issue #177 design D2, issue #172 design C2), written as `install_mode.record_mode` writes it --
GIT_DIR_NAME = ".git"
RECORD_FILENAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"
FIELD_CLAIMS = "claims"
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_REQUIRED = "required"
DISCLOSURE_NOT_REQUIRED = "not-required"
DISCLOSURE_UNASKED = "unasked"
DISCLOSURE_OF_ANOTHER_VALUE = "maybe"
RECORD_INDENT = 2
RECORD_ENCODING = "utf-8"
LINE_FEED = "\n"
#: Issue #191: a team's claims place, a repository beside the target, and its labels.
TEAM_PLACE_OWNER = "team"
TEAM_PLACE_NAME = "claims"
TEAM_PLACE = f"{TEAM_PLACE_OWNER}/{TEAM_PLACE_NAME}"
TEAM_LABELS_PATH = f"/repos/{TEAM_PLACE}/labels"
TEAM_CLAIM_LABEL_PATH = f"{TEAM_LABELS_PATH}/{fx.CLAIM_LABEL_NAME}"
#: What every refusal of issue #191 design C3 steps 4 to 6 names: the claims place.
NAMED_CLAIMS_PLACE = "claims place"

# --- git ----------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_INIT = ("init", "--quiet")
GIT_TIMEOUT_SECONDS = 60
GIT_SUCCESS = 0

# --- The refusals of design C3, steps 3 and 4: each the wrapper's one log record, ``{record}`` the mode record -----
NO_COMMIT_REFUSAL = (
    "{verb}: this clone is a no-commit install ({record}): a work session writes nothing to the target's tracker and "
    "lands no pull request; nothing was sent"
)
DISCLOSURE_REQUIRED_REFUSAL = (
    "{verb}: this clone records the disclosure answer required ({record}): the operator discloses and opens this pull "
    "request by hand; nothing was sent"
)
DISCLOSURE_UNASKED_REFUSAL = (
    "{verb}: this clone records the disclosure answer unasked ({record}): the operator records it with python "
    "scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent"
)
#: What the criteria name in those lines (AC-1.1, AC-6.4).
NAMED_NO_COMMIT = "no-commit"
NAMED_REQUIRED = "the disclosure answer required"
NAMED_UNASKED = "the disclosure answer unasked"
NAMED_SET_COMMAND = "install_mode.py set --mode no-commit --disclosure"
#: What a refusal names besides the record for a member of another value (design C2 `read_disclosure`).
NAMED_DISCLOSURE_MEMBER = FIELD_DISCLOSURE

# --- The classifier of design C3 step 1 ---------------------------------------------------------------------------
CLASSIFIER = "_no_commit_kind"
KIND_REFUSED = "REFUSED"
KIND_OPENS_PULL = "OPENS_PULL"
#: Issue #191 design C3 § Classification: the kinds of the claim verbs that write on the claims place and read it.
KIND_CLAIMS_WRITE = "CLAIMS_WRITE"
KIND_CLAIMS_READ = "CLAIMS_READ"
ATTRIBUTE_HANDLER = "handler"
DEST_TICK = "tick"
DEST_UNTICK = "untick"
A_CHECKLIST_ITEM = "wire the parser"

# --- The test marker (UB-5), named here as test_github_wrapper_marker.py names it ----------------------------------
MARKER_OPTION = "sff_test_marker"
MARKER_REPOSITORY_SHOWN = f"{fx.OWNER}/{fx.REPOSITORY}"

# --- The directories a test builds under `tmp_path` ---------------------------------------------------------------
CONTROL_DIR = "no-record"
NO_COMMIT_DIR = "no-commit"
TEAM_DIR = "team"
COMMITTED_DIR = "committed"
UNREADABLE_DIR = "unreadable"

# --- Routes of the argv no golden case holds ----------------------------------------------------------------------
GRAPHQL_PATH = "/graphql"
USER_REPOS_PATH = "/user/repos"
ORG_REPOS_PATH = f"/orgs/{fx.OWNER}/repos"
ISSUE_5_LOCK_PATH = f"{fx.ISSUE_5_PATH}/lock"
ISSUE_5_LABELS_PATH = f"{fx.ISSUE_5_PATH}/labels"
RUNS_PATH = f"{fx.REPOSITORY_PATH}/actions/runs"
COMPANION_NAME = "sff-test-companion"
FIELD_FULL_NAME = "full_name"
FIELD_COLOR = "color"
LABEL_NAME = "sff-no-commit"
LABEL_COLOR = "0e8a16"
QUERY_HEAD = "head"
HEAD_FILTER = f"{fx.OWNER}:{fx.FEATURE_BRANCH}"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_FIELD = "-F"
ISSUE_NUMBER_PATH = "issue_number=5"

# The GraphQL bodies the fake host answers (graphql/conventions.md): a mutation's data, and a connection's one page.
FIELD_DATA = "data"
FIELD_PIN_ISSUE = "pinIssue"
FIELD_ISSUE = "issue"
FIELD_CLIENT_MUTATION_ID = "clientMutationId"
FIELD_REPOSITORY = "repository"
FIELD_MERGE_QUEUE = "mergeQueue"
FIELD_ENTRIES = "entries"
FIELD_NODES = "nodes"
FIELD_PAGE_INFO = "pageInfo"
FIELD_HAS_NEXT_PAGE = "hasNextPage"
FIELD_END_CURSOR = "endCursor"
ISSUE_NODE_ID = "I_1"
FIELD_ISSUE_ID = "issueId"
VARIABLE_INPUT = "input"
PIN_INPUT = f"{VARIABLE_INPUT}={json.dumps(obj={FIELD_ISSUE_ID: ISSUE_NODE_ID})}"
ADD_LABELS_FIELD = f"labels={json.dumps(obj=['bug'])}"
OP_PIN_ISSUE = "graphql/pinIssue"
OP_MERGE_QUEUE = "graphql/Repository.mergeQueue"
OP_ISSUES_LOCK = "issues/lock"
OP_ISSUES_ADD_LABELS = "issues/add-labels"
OP_REPOS_GET = "repos/get"
OP_CREATE_FOR_USER = "repos/create-for-authenticated-user"
OP_CREATE_IN_ORG = "repos/create-in-org"
#: Issue #186 § The verb routing table: records whose path is `/repos/{owner}/{repo}/issues` or `.../labels`, or
#: starts with one of them and `/` (tracker records), and records outside both (`/user/issues`, a pull's comments).
OP_ISSUES_CREATE = "issues/create"
OP_ISSUES_GET = "issues/get"
OP_LIST_COMMENTS_FOR_REPO = "issues/list-comments-for-repo"
OP_REACTIONS_FOR_ISSUE = "reactions/create-for-issue"
OP_LIST_LABELS_FOR_REPO = "issues/list-labels-for-repo"
OP_GET_LABEL = "issues/get-label"
OP_PULLS_UPDATE = "pulls/update"
OP_LIST_FOR_USER = "issues/list-for-authenticated-user"
OP_REACTIONS_FOR_REVIEW_COMMENT = "reactions/create-for-pull-request-review-comment"

# --- Issue #186: a companion bound to the clone (`install_mode.py companion bind`), as the root record names it ------
ROOT_RECORD_FILENAME = "framework-root.json"
ROOT_MEMBER = "root"
COMPANION_DIR = "companion"
#: The companion's `origin`, no sff-test-* repository (design § Correctness Properties AC-8.1's `owner/real`).
COMPANION_OWNER = "owner"
COMPANION_REPOSITORY = "real"
COMPANION_SHOWN = f"{COMPANION_OWNER}/{COMPANION_REPOSITORY}"
#: The companion checkout's files: the fixture credential, which the wrapper reads under the framework root the root
#: record names (`_bind_framework_root`), and a `.git/config` naming the companion's `origin`.
COMPANION_PROJECT = fx.Project(config=fx.git_config(origin=f"{fx.WEB_ORIGIN}/{COMPANION_SHOWN}.git"))
#: What every companion refusal of issue #186 design § Error handling says of the companion.
NAMED_THE_COMPANION = "the companion "


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def _no_marker(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test marker is not set unless a test sets it (UB-5's row does), so every origin here is served."""
    monkeypatch.delitem(dic=sys._xoptions, name=MARKER_OPTION, raising=False)


@dataclass
class StewardRecorder:
    """Stands in for the entry script's ``steward_delegate``, as in ``test_github_wrapper_marker.py``: records each
    delivery verb and its arguments, never the token, and answers 0, so a delivery verb nothing refuses exits 0."""

    calls: List[Tuple[str, List[str], str]] = field(default_factory=list)

    def __call__(self, *, verb: str, args: List[str], token: str, host: str) -> int:
        del token  # the delegate's token is the fixture credential; nothing here judges it
        self.calls.append((verb, list(args), host))
        return int(fx.EXIT_OK)


def command_of(*, args: Sequence[Any], kwargs: Mapping[str, Any]) -> List[str]:
    """The command a ``subprocess.run`` call runs: its first positional argument, or its ``args`` keyword."""
    given = args[0] if args else kwargs.get("args", ())
    return [str(word) for word in given]


def is_steward_command(*, command: Sequence[str]) -> bool:
    """Whether ``command`` runs the merge steward: its second word ends with ``scripts/merge_steward.py``."""
    return len(command) > 1 and command[1].replace("\\", "/").endswith("scripts/merge_steward.py")


@dataclass
class ProcessRecorder:
    """Stands in for ``subprocess.run`` during one run: records every command, then hands the call to ``real``, the
    saved ``subprocess.run``; a steward command is answered with ``steward_exit`` and never run."""

    real: Callable[..., Any]
    steward_exit: int = int(fx.EXIT_OK)
    commands: List[List[str]] = field(default_factory=list)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        command = command_of(args=args, kwargs=kwargs)
        self.commands.append(command)
        if is_steward_command(command=command):
            return subprocess.CompletedProcess(args=command, returncode=self.steward_exit)
        return self.real(*args, **kwargs)

    def steward_commands(self) -> List[List[str]]:
        """The steward commands among the recorded ones."""
        return [command for command in self.commands if is_steward_command(command=command)]


@dataclass(frozen=True)
class Run:
    """One in-process run of the entry script: the module it ran in, its exit code, what it wrote, the requests the
    fake host received, the steward starts, the log messages and the commands ``subprocess.run`` was handed."""

    wrapper: ModuleType
    root: Path
    exit_code: int
    stdout: str
    stderr: str
    requests: Tuple[Any, ...]
    steward_calls: Tuple[Tuple[str, List[str], str], ...]
    messages: Tuple[str, ...]
    commands: Tuple[Tuple[str, ...], ...]


@dataclass(frozen=True)
class Invocation:
    """One argv of a row: ``verb``, the subcommand words a refusal names; ``argv``, its ``routes`` and its ``project``,
    or ``golden``, the name of the ``CASES`` row that holds all three; ``steward``, whether it is a delivery verb,
    which starts the steward rather than sending a request; ``operation_id``, the record of a ``call`` row;
    ``reads``, whether it is a tracker read (issue #186), whose run with no record exits 0 having sent a ``GET``."""

    verb: str
    argv: Tuple[str, ...] = ()
    routes: Tuple[Any, ...] = ()
    project: Any = None
    golden: Optional[str] = None
    steward: bool = False
    operation_id: Optional[str] = None
    reads: bool = False

    def resolved(self) -> Invocation:
        """This invocation, its argv, routes and project read from its golden case where it names one."""
        if self.golden is None:
            return self
        case = golden_case(name=self.golden)
        return Invocation(
            verb=self.verb,
            argv=tuple(case.argv),
            routes=tuple(case.routes),
            project=case.project,
            steward=self.steward,
            operation_id=self.operation_id,
            reads=self.reads,
        )


def golden_case(*, name: str) -> Any:
    """The row of ``CASES`` named ``name``; a name no row holds fails the test rather than its collection."""
    cases = {case.name: case for case in fx.CASES}
    assert name in cases, f"github_wrapper_fixtures.CASES holds no case {name!r}"
    return cases[name]


def record_bytes(*, mode: str, disclosure: Optional[str] = None, claims: Optional[str] = None) -> bytes:
    """The mode record as ``install_mode.record_mode`` writes it: one JSON object, its members in the order mode,
    disclosure, claims (issue #191 design C1), indent 2 and a line feed."""
    document: Dict[str, str] = {FIELD_MODE: mode}
    if disclosure is not None:
        document[FIELD_DISCLOSURE] = disclosure
    if claims is not None:
        document[FIELD_CLAIMS] = claims
    return (json.dumps(obj=document, indent=RECORD_INDENT) + LINE_FEED).encode(encoding=RECORD_ENCODING)


NO_COMMIT_RECORD = record_bytes(mode=MODE_NO_COMMIT)
COMMITTED_RECORD = record_bytes(mode=MODE_COMMITTED)
#: A team's record (issue #191): a no-commit install whose claims place is ``team/claims``.
TEAM_RECORD = record_bytes(mode=MODE_NO_COMMIT, claims=TEAM_PLACE)


def record_path(*, root: Path) -> Path:
    """The mode record of the clone at ``root``: ``framework-install-mode.json`` in its ``.git``."""
    return root / GIT_DIR_NAME / RECORD_FILENAME


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name ``path``: as given and resolved, each in the platform's and the ``/``
    form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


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


def bind_companion(*, root: Path, companion: Path) -> None:
    """Bind the clone at ``root`` to the companion checkout ``companion`` as ``install_mode.py companion bind`` leaves
    it (issue #174): ``companion`` a ``git init`` checkout holding ``COMPANION_PROJECT``, and the root record in the
    clone's ``.git`` naming it, ``{"root": <its POSIX form>}`` and a line feed, as
    ``framework_settings.write_root_record`` writes it."""
    git_init(root=companion)
    COMPANION_PROJECT.build(root=companion)
    document = json.dumps(obj={ROOT_MEMBER: companion.as_posix()}) + LINE_FEED
    (root / GIT_DIR_NAME / ROOT_RECORD_FILENAME).write_bytes(data=document.encode(encoding=RECORD_ENCODING))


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


def run_in_clone(
    *,
    invocation: Invocation,
    root: Path,
    record: Optional[bytes],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
    steward: Optional[Callable[..., int]] = None,
    companion: Optional[Path] = None,
) -> Run:
    """Run ``invocation`` through a freshly loaded entry script's ``main`` in a ``git init`` directory at ``root``
    holding the invocation's project (the fixture credential and a GitHub ``origin``) and, unless ``record`` is None,
    the mode record holding ``record``, against a fake host holding the invocation's routes. ``steward_delegate`` is a
    fresh ``StewardRecorder``, ``steward`` where one is given, and the entry script's own where ``steward`` is
    ``keep_real_steward``. Where ``companion`` is given, the clone is bound to that checkout (``bind_companion``).
    Every ``subprocess.run`` call of the run is recorded and then run, a steward command answered with 0 instead."""
    git_init(root=root)
    project = fx.PROJECT if invocation.project is None else invocation.project
    host = fx.enter_project(project=project, root=root, monkeypatch=monkeypatch, routes=invocation.routes)
    if record is not None:
        record_path(root=root).write_bytes(data=record)
    if companion is not None:
        bind_companion(root=root, companion=companion)
    wrapper = fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=monkeypatch)
    recorder = StewardRecorder()
    if steward is not keep_real_steward:
        monkeypatch.setattr(target=wrapper, name=STEWARD_DELEGATE, value=recorder if steward is None else steward)
    processes = ProcessRecorder(real=subprocess.run)
    capsys.readouterr()
    caplog.clear()
    monkeypatch.setattr(target=subprocess, name="run", value=processes)
    try:
        exit_code = run_main(wrapper=wrapper, argv=invocation.argv)
    finally:
        monkeypatch.setattr(target=subprocess, name="run", value=processes.real)
    captured = capsys.readouterr()
    host.assert_every_request_routed()
    return Run(
        wrapper=wrapper,
        root=root,
        exit_code=exit_code,
        stdout=captured.out,
        stderr=captured.err,
        requests=tuple(host.requests),
        steward_calls=tuple(recorder.calls),
        messages=tuple(record.getMessage() for record in caplog.records),
        commands=tuple(tuple(command) for command in processes.commands),
    )


def keep_real_steward(**kwargs: Any) -> int:
    """A marker for ``run_in_clone``'s ``steward``: keep the entry script's own ``steward_delegate``. Never called."""
    raise AssertionError(f"keep_real_steward is a marker, never a delegate: {kwargs}")


def outcome_of(*, run: Run) -> str:
    """``run`` described for an assertion message: its exit code, output, requests, steward starts and log."""
    sent = [f"{request.method} {request.url}" for request in run.requests]
    return (
        f"exit {run.exit_code}; stdout {run.stdout!r}; requests {sent}; steward {list(run.steward_calls)}; "
        f"log {list(run.messages)}"
    )


def writes_of(*, run: Run) -> List[Any]:
    """The requests other than ``GET`` the run sent."""
    return [request for request in run.requests if request.method != fx.METHOD_GET]


def expected_refusals(*, template: str, verb: str, root: Path) -> Set[str]:
    """``template`` for ``verb`` with each text by which it may name the mode record of the clone at ``root``."""
    return {template.format(verb=verb, record=text) for text in path_texts(path=record_path(root=root))}


def assert_one_refusal(*, run: Run, expected: Set[str]) -> None:
    """Exactly one of the run's log messages is one of ``expected``."""
    matching = [message for message in run.messages if message in expected]
    assert len(matching) == 1, f"no single log record is {sorted(expected)[0]!r} (or its record in another form): " + (
        outcome_of(run=run)
    )


def assert_sent_nothing(*, run: Run) -> None:
    """A refusal: exit 2, no request, no steward started, nothing printed, and no record holds the token."""
    assert run.exit_code == run.wrapper.EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), f"a refusal sent requests: {outcome_of(run=run)}"
    assert run.steward_calls == (), f"a refusal started the steward: {outcome_of(run=run)}"
    assert run.stdout == "", outcome_of(run=run)
    leaking = [message for message in run.messages if fx.FIXTURE_TOKEN in message]
    assert leaking == [], f"a log record holds the token: {leaking}"
    assert fx.FIXTURE_TOKEN not in run.stderr, "standard error holds the token"


def assert_sent_as_the_control(*, run: Run, control: Run) -> None:
    """``run`` exits, prints, sends and starts the steward exactly as ``control`` did."""
    assert run.exit_code == control.exit_code, f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"
    assert run.stdout == control.stdout, f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"
    assert run.requests == control.requests, f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"
    assert run.steward_calls == control.steward_calls, f"{outcome_of(run=run)}; the control: {outcome_of(run=control)}"


def assert_the_control_writes(*, control: Run, invocation: Invocation) -> None:
    """The argv with no record is one the wrapper sends: exit 0, and a write sent or the steward started once."""
    assert control.exit_code == fx.EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
    if invocation.steward:
        assert len(control.steward_calls) == 1, f"the control run started no steward: {outcome_of(run=control)}"
    else:
        assert writes_of(run=control), f"the control run sent no write: {outcome_of(run=control)}"


def assert_the_control_sends(*, control: Run, invocation: Invocation) -> None:
    """The argv with no record is one the wrapper sends: for a tracker read (``reads``) as ``assert_the_control_reads``
    judges it, for any other as ``assert_the_control_writes`` does."""
    if invocation.reads:
        assert_the_control_reads(control=control)
        return
    assert_the_control_writes(control=control, invocation=invocation)


def call_records(*, wrapper: ModuleType) -> ModuleType:
    """The ``github_api.commands.call`` module beside ``wrapper``'s entry script: loading the entry script put its
    directory on ``sys.path``; a module imported from any other directory fails the test."""
    del wrapper  # loaded first, so that its directory is on `sys.path`
    module = importlib.import_module(name=CALL_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == CALL_MODULE_PATH.resolve(), f"{CALL_MODULE} was imported from {loaded_from}"
    return module


def assert_a_plain_write_record(*, wrapper: ModuleType, operation_id: str) -> None:
    """``operation_id`` is in neither ``GATED_OPERATIONS`` nor ``DESTRUCTIVE_OPERATIONS``, so only the no-commit
    refusal can refuse it (design § Correctness Properties AC-1.1)."""
    call = call_records(wrapper=wrapper)
    assert operation_id not in getattr(call, GATED_OPERATIONS), f"{operation_id} is a record call itself refuses"
    assert operation_id not in getattr(call, DESTRUCTIVE_OPERATIONS), f"{operation_id} is a record call refuses"


# --- The argv of the rows ------------------------------------------------------------------------------------------


def _static(*, method: str, url: str, reply: Any) -> Any:
    """A static route answering ``method`` on ``url`` with ``reply``."""
    return fx.StaticRouteSpec(method=method, url=url, replies=(reply,))


LOCK_ROUTE = _static(method=fx.METHOD_PUT, url=ISSUE_5_LOCK_PATH, reply=fx.Reply(status=fx.NO_CONTENT))
LABEL_CREATED = {fx.FIELD_NAME: LABEL_NAME, FIELD_COLOR: LABEL_COLOR}
LABEL_CREATE_ROUTE = _static(
    method=fx.METHOD_POST, url=fx.LABELS_PATH, reply=fx.Reply(status=fx.CREATED, body=LABEL_CREATED)
)
ADD_LABELS_ROUTE = _static(
    method=fx.METHOD_POST, url=ISSUE_5_LABELS_PATH, reply=fx.Reply(body=fx.label_list(names=("bug",)))
)
PIN_ROUTE = _static(
    method=fx.METHOD_POST,
    url=GRAPHQL_PATH,
    reply=fx.Reply(
        body={
            FIELD_DATA: {FIELD_PIN_ISSUE: {FIELD_CLIENT_MUTATION_ID: None, FIELD_ISSUE: {fx.FIELD_ID: ISSUE_NODE_ID}}}
        }
    ),
)
MERGE_QUEUE_ROUTE = _static(
    method=fx.METHOD_POST,
    url=GRAPHQL_PATH,
    reply=fx.Reply(
        body={
            FIELD_DATA: {
                FIELD_REPOSITORY: {
                    FIELD_MERGE_QUEUE: {
                        FIELD_ENTRIES: {
                            FIELD_NODES: [],
                            FIELD_PAGE_INFO: {FIELD_HAS_NEXT_PAGE: False, FIELD_END_CURSOR: None},
                        }
                    }
                }
            }
        }
    ),
)
REPOSITORY_ROUTE = _static(
    method=fx.METHOD_GET,
    url=fx.REPOSITORY_PATH,
    reply=fx.Reply(body={FIELD_FULL_NAME: f"{fx.OWNER}/{fx.REPOSITORY}", fx.FIELD_NAME: fx.REPOSITORY}),
)
COMPANION_CREATED = fx.Reply(
    status=fx.CREATED, body={FIELD_FULL_NAME: f"{fx.OWNER}/{COMPANION_NAME}", fx.FIELD_NAME: COMPANION_NAME}
)

COMMENT_ISSUE = Invocation(verb="comment-issue", golden="comment-issue/exit-0/body")
CREATE_PR = Invocation(verb="create-pr", golden="create-pr/exit-0/head-title-body")
ENQUEUE_PR = Invocation(verb="enqueue-pr", argv=("enqueue-pr", "77"), steward=True)
DEQUEUE_PR = Invocation(verb="dequeue-pr", argv=("dequeue-pr", "77", "--reason", "superseded"), steward=True)
GET_ISSUE = Invocation(verb="get-issue", golden="get-issue/exit-0/https-origin")

#: The refused verbs of the requirements' Glossary (GitHub), each an argv the wrapper sends with no record; the
#: `call` row's record is in neither GATED_OPERATIONS nor DESTRUCTIVE_OPERATIONS.
REFUSED_INVOCATIONS = (
    pytest.param(Invocation(verb="start-issue", golden="start-issue/exit-0/open-and-unclaimed"), id="start-issue"),
    pytest.param(
        Invocation(verb="release-issue", golden="release-issue/exit-0/label-and-your-assignment-dropped"),
        id="release-issue",
    ),
    pytest.param(Invocation(verb="label-add", golden="label-add/exit-0/added-beside-the-others"), id="label-add"),
    pytest.param(Invocation(verb="label-remove", golden="label-remove/exit-0/name-with-a-slash"), id="label-remove"),
    pytest.param(Invocation(verb="assign", golden="assign/exit-0/me"), id="assign"),
    pytest.param(Invocation(verb="issue start", golden="issue/start/exit-0/open-and-unclaimed"), id="issue-start"),
    pytest.param(
        Invocation(verb="issue release", golden="issue/release/exit-0/label-and-your-assignment-dropped"),
        id="issue-release",
    ),
    pytest.param(
        Invocation(verb="issue label-add", golden="issue/label-add/exit-0/added-beside-the-others"),
        id="issue-label-add",
    ),
    pytest.param(
        Invocation(verb="issue label-remove", golden="issue/label-remove/exit-0/name-with-a-slash"),
        id="issue-label-remove",
    ),
    pytest.param(Invocation(verb="issue assign", golden="issue/assign/exit-0/me"), id="issue-assign"),
    pytest.param(COMMENT_ISSUE, id="comment-issue"),
    pytest.param(Invocation(verb="update-issue", golden="update-issue/exit-0/close"), id="update-issue"),
    pytest.param(Invocation(verb="create-issue", golden="create-issue/exit-0/title-body-labels"), id="create-issue"),
    pytest.param(
        Invocation(verb="reopen-issue", golden="reopen-issue/exit-0/reopened-and-verified"), id="reopen-issue"
    ),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/tick-verified"), id="checklist-tick"),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/untick-keeps-crlf"), id="checklist-untick"),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/tick-file"), id="checklist-tick-file"),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/untick-file"), id="checklist-untick-file"),
    pytest.param(
        Invocation(
            verb="label create",
            argv=("label", "create", "--name", LABEL_NAME, "--color", LABEL_COLOR),
            routes=(LABEL_CREATE_ROUTE,),
        ),
        id="label-create",
    ),
    pytest.param(Invocation(verb="approve-pr", golden="approve-pr/exit-0/approve"), id="approve-pr"),
    pytest.param(Invocation(verb="merge-pr", golden="merge-pr/exit-0/merge-by-default"), id="merge-pr"),
    pytest.param(ENQUEUE_PR, id="enqueue-pr"),
    pytest.param(DEQUEUE_PR, id="dequeue-pr"),
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_ISSUES_LOCK, OPTION_PATH, ISSUE_NUMBER_PATH),
            routes=(LOCK_ROUTE,),
            operation_id=OP_ISSUES_LOCK,
        ),
        id="call-a-write-record",
    ),
)


@pytest.mark.parametrize(argnames="invocation", argvalues=REFUSED_INVOCATIONS)
def test_every_refused_verb_exits_2_and_sends_nothing(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1 (design C3 step 3): each refused verb of the Glossary, an argv that with no mode record sends its write
    or starts the steward (the control run), exits 2 in a no-commit install, sends no request, starts no steward, and
    logs one record: ``<verb>: this clone is a no-commit install (<record>): ...; nothing was sent``."""
    caplog.set_level(level=logging.DEBUG)
    resolved = invocation.resolved()
    control = run_in_clone(
        invocation=resolved,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_the_control_writes(control=control, invocation=resolved)
    if resolved.operation_id is not None:
        assert_a_plain_write_record(wrapper=control.wrapper, operation_id=resolved.operation_id)

    refused = run_in_clone(
        invocation=resolved,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_nothing(run=refused)
    assert_one_refusal(
        run=refused, expected=expected_refusals(template=NO_COMMIT_REFUSAL, verb=resolved.verb, root=refused.root)
    )


# --- test_every_subcommand_is_classified --------------------------------------------------------------------------

#: The parser's leaves design C3 step 1 classifies REFUSED (the Glossary list but `checklist`, `call` and the claim
#: verbs, which issue #191 design C3 classifies apart).
REFUSED_WORDS: Tuple[Tuple[str, ...], ...] = (
    ("enqueue-pr",),
    ("dequeue-pr",),
    ("label-add",),
    ("label-remove",),
    ("assign",),
    ("issue", "label-add"),
    ("issue", "label-remove"),
    ("issue", "assign"),
    ("comment-issue",),
    ("update-issue",),
    ("create-issue",),
    ("reopen-issue",),
    ("label", "create"),
    ("approve-pr",),
    ("merge-pr",),
)
OPENS_PULL_WORDS: Tuple[Tuple[str, ...], ...] = (("create-pr",),)
#: Issue #191 design C3: the claim verbs that write on the claims place (CLAIMS_WRITE), and the claim check and the
#: list verb, which read it (CLAIMS_READ); each in its flat and its nested spelling.
CLAIMS_WRITE_WORDS: Tuple[Tuple[str, ...], ...] = (
    ("start-issue",),
    ("release-issue",),
    ("issue", "start"),
    ("issue", "release"),
)
CLAIMS_READ_WORDS: Tuple[Tuple[str, ...], ...] = (
    ("claim-check",),
    ("issue", "claim-check"),
    ("list-claims",),
    ("issue", "claims"),
)
#: The leaves of each kind, in the order ``REFUSED``, ``OPENS_PULL``, ``CLAIMS_WRITE``, ``CLAIMS_READ``.
CLASSIFIED_WORDS = (REFUSED_WORDS, OPENS_PULL_WORDS, CLAIMS_WRITE_WORDS, CLAIMS_READ_WORDS)
CHECKLIST_WORDS = ("checklist",)
CALL_WORDS = ("call",)
#: The leaves whose class their arguments decide: `checklist` (a tick or untick option) and `call` (the record).
JUDGED_BY_ARGUMENTS: Tuple[Tuple[str, ...], ...] = (CHECKLIST_WORDS, CALL_WORDS)
#: Every other leaf: reads, the CI and ref writes the design leaves unrefused (§ Residuals), and `queue-status`.
ALLOWED_WORDS: Tuple[Tuple[str, ...], ...] = (
    ("queue-status",),
    ("list-workflows",),
    ("list-runs",),
    ("get-run",),
    ("get-jobs",),
    ("get-logs",),
    ("rerun",),
    ("cancel",),
    ("wait-run",),
    ("ci", "runs"),
    ("ci", "grep"),
    ("issue", "search"),
    ("issue", "list"),
    ("list-issues",),
    ("get-issue",),
    ("get-issue-comments",),
    ("list-prs",),
    ("get-pr",),
    ("get-pr-checks",),
    ("delete-remote-branch",),
)
#: The delivery verbs the entry script hands to the steward unparsed: `_parse` gives them `Namespace(command=verb)`.
UNPARSED_DELIVERY_VERBS = ("wait-landed", "check-handoff", "check-landed")

# --- Issue #186 design C3 and § The verb routing table: the tracker class -----------------------------------------
TRACKER_HANDLERS_NAME = "TRACKER_HANDLERS"
TRACKER_CLASSIFIER = "_is_tracker"
#: The tracker verbs (the table's GitHub tracker row), each in every spelling; every other leaf but `call` is a
#: pull-request verb, the unparsed delivery verbs included, and `call` is judged by its record (`CALL_CLASSES`).
TRACKER_WORDS: Tuple[Tuple[str, ...], ...] = (
    *CLAIMS_WRITE_WORDS,
    *CLAIMS_READ_WORDS,
    ("label-add",),
    ("label-remove",),
    ("assign",),
    ("issue", "label-add"),
    ("issue", "label-remove"),
    ("issue", "assign"),
    ("list-issues",),
    ("get-issue",),
    ("get-issue-comments",),
    ("issue", "list"),
    ("issue", "search"),
    ("comment-issue",),
    ("create-issue",),
    ("update-issue",),
    ("reopen-issue",),
    CHECKLIST_WORDS,
    ("label", "create"),
)
#: `call` of each record, and whether it is a tracker verb: a REST record whose path is `/repos/{owner}/{repo}/issues`
#: or `/repos/{owner}/{repo}/labels`, or starts with one of them followed by `/`, is; every other REST record and every
#: GraphQL record, a query or a mutation, is not. (An ID no record declares is none either: the test adds those.)
CALL_CLASSES: Tuple[Tuple[str, bool], ...] = (
    (OP_ISSUES_CREATE, True),
    (OP_ISSUES_GET, True),
    (OP_ISSUES_LOCK, True),
    (OP_ISSUES_ADD_LABELS, True),
    (OP_LIST_COMMENTS_FOR_REPO, True),
    (OP_REACTIONS_FOR_ISSUE, True),
    (OP_LIST_LABELS_FOR_REPO, True),
    (OP_GET_LABEL, True),
    (OP_REPOS_GET, False),
    (OP_PULLS_UPDATE, False),
    (OP_LIST_FOR_USER, False),
    (OP_REACTIONS_FOR_REVIEW_COMMENT, False),
    (OP_CREATE_FOR_USER, False),
    (OP_CREATE_IN_ORG, False),
    (OP_PIN_ISSUE, False),
    (OP_MERGE_QUEUE, False),
)


def parser_leaves(
    *, parser: argparse.ArgumentParser, words: Tuple[str, ...] = (), values: Optional[Dict[str, Any]] = None
) -> Iterator[Tuple[Tuple[str, ...], argparse.Namespace]]:
    """Each leaf parser under ``parser``: its words, and the namespace ``parse_args`` gives it when no option is
    given (each subparsers destination set to the word chosen, each action's default, then ``set_defaults``'
    ``handler``)."""
    chosen: Dict[str, Any] = dict(values or {})
    nested = [action for action in parser._actions if isinstance(action, argparse._SubParsersAction)]
    if nested:
        for name, subparser in nested[0].choices.items():
            yield from parser_leaves(parser=subparser, words=(*words, name), values={**chosen, nested[0].dest: name})
        return
    for action in parser._actions:
        if action.dest == argparse.SUPPRESS or action.default is argparse.SUPPRESS or action.dest in chosen:
            continue
        chosen[action.dest] = parser.get_default(dest=action.dest)
    chosen[ATTRIBUTE_HANDLER] = parser.get_default(dest=ATTRIBUTE_HANDLER)
    yield words, argparse.Namespace(**chosen)


def _spelled(*, words: Tuple[str, ...]) -> str:
    """The subcommand ``words`` as typed."""
    return " ".join(words)


#: The tracker verbs as a row's ``verb`` names them; `call`, judged by its record, is not among them.
TRACKER_VERBS = frozenset(_spelled(words=words) for words in TRACKER_WORDS)


def _handler_name(*, handler: Any) -> str:
    """A handler as a failure message names it: its ``__name__``, else its ``repr``."""
    return str(getattr(handler, "__name__", repr(handler)))


def assert_the_tracker_class(*, wrapper: ModuleType, leaves: Mapping[Tuple[str, ...], argparse.Namespace]) -> None:
    """Issue #186 design C3: ``wrapper`` defines ``TRACKER_HANDLERS``, the handlers of the tracker verbs'
    ``TRACKER_WORDS`` leaves and no other, and ``_is_tracker``, which answers true for each of those leaves,
    ``checklist`` given no option, a tick or an untick, and ``call`` of each tracker record of ``CALL_CLASSES``, and
    false for every other leaf, each unparsed delivery verb, ``call`` of every other record of ``CALL_CLASSES`` and
    ``call`` of an ID no record declares."""
    missing = [name for name in (TRACKER_HANDLERS_NAME, TRACKER_CLASSIFIER) if not hasattr(wrapper, name)]
    assert missing == [], f"{ENTRY_SCRIPT} defines no {missing} (issue #186 design C3)"
    is_tracker = getattr(wrapper, TRACKER_CLASSIFIER)
    held = {_handler_name(handler=handler) for handler in getattr(wrapper, TRACKER_HANDLERS_NAME)}
    expected_held = {_handler_name(handler=getattr(leaves[words], ATTRIBUTE_HANDLER)) for words in TRACKER_WORDS}
    assert held == expected_held, f"{TRACKER_HANDLERS_NAME} holds {sorted(held)}, not {sorted(expected_held)}"

    judged: List[Tuple[str, argparse.Namespace, bool]] = [
        (_spelled(words=words), namespace, words in TRACKER_WORDS)
        for words, namespace in leaves.items()
        if words != CALL_WORDS
    ]
    checklist = vars(leaves[CHECKLIST_WORDS])
    judged.extend(
        (f"checklist given {dest}", argparse.Namespace(**{**checklist, dest: A_CHECKLIST_ITEM}), True)
        for dest in (DEST_TICK, DEST_UNTICK)
    )
    judged.extend((f"{verb} (unparsed)", argparse.Namespace(command=verb), False) for verb in UNPARSED_DELIVERY_VERBS)
    call = vars(leaves[CALL_WORDS])
    undeclared = ((UNDECLARED_REST_ID, False), (UNDECLARED_GRAPHQL_ID, False))
    judged.extend(
        (f"call {operation_id}", argparse.Namespace(**{**call, DEST_OPERATION_ID: operation_id}), expected)
        for operation_id, expected in (*CALL_CLASSES, *undeclared)
    )
    wrong: List[str] = []
    for named, namespace, expected in judged:
        answered = is_tracker(args=namespace)
        if answered is not expected:
            wrong.append(f"{named}: {answered!r}, not {expected!r}")
    assert wrong == [], f"_is_tracker misclassifies: {wrong}"


def test_every_subcommand_is_classified(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.1, UB-3 (design C3 step 1; issue #191 design C3 § Classification): every leaf of the entry script's
    parser is a refused verb, opens a pull request, is a claims verb that writes or reads, is ``call`` or
    ``checklist``, or is in the allowed set, and ``_no_commit_kind`` answers ``REFUSED``, ``OPENS_PULL``,
    ``CLAIMS_WRITE``, ``CLAIMS_READ`` and None for them, four distinct kinds; ``checklist`` is ``REFUSED`` given a tick
    or an untick and None given neither; the unparsed delivery verbs are None. Issue #186 AC-2.1 (its design C3): each
    leaf is also a tracker verb or a pull-request verb, as ``assert_the_tracker_class`` judges ``_is_tracker``."""
    wrapper = fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=monkeypatch)
    names = (CLASSIFIER, KIND_REFUSED, KIND_OPENS_PULL, KIND_CLAIMS_WRITE, KIND_CLAIMS_READ)
    missing = [name for name in names if not hasattr(wrapper, name)]
    assert missing == [], f"{ENTRY_SCRIPT} defines no {missing} (design C3 step 1, issue #191 design C3)"
    classify = getattr(wrapper, CLASSIFIER)
    refused = getattr(wrapper, KIND_REFUSED)
    kinds = [getattr(wrapper, name) for name in names[1:]]
    assert None not in kinds and len(set(kinds)) == len(kinds), f"the kinds are not four distinct values: {kinds}"
    expected_of = {
        **{words: kind for kind, class_words in zip(kinds, CLASSIFIED_WORDS) for words in class_words},
        **{words: None for words in ALLOWED_WORDS},
    }

    leaves = dict(parser_leaves(parser=wrapper._build_parser()))
    listed = {*expected_of, *JUDGED_BY_ARGUMENTS}
    unclassified = sorted(_spelled(words=words) for words in leaves if words not in listed)
    assert unclassified == [], f"subcommands in no class of design C3: {unclassified}"
    absent = sorted(_spelled(words=words) for words in listed if words not in leaves)
    assert absent == [], f"listed subcommands the parser does not have: {absent}"

    wrong: List[str] = []
    for words, namespace in leaves.items():
        if words in JUDGED_BY_ARGUMENTS:
            continue
        expected = expected_of[words]
        answered = classify(args=namespace)
        if answered != expected:
            wrong.append(f"{_spelled(words=words)}: {answered!r}, not {expected!r}")
    checklist = vars(leaves[CHECKLIST_WORDS])
    for dest, expected in ((None, None), (DEST_TICK, refused), (DEST_UNTICK, refused)):
        given = dict(checklist) if dest is None else {**checklist, dest: A_CHECKLIST_ITEM}
        answered = classify(args=argparse.Namespace(**given))
        if answered != expected:
            wrong.append(f"checklist given {dest or 'no option'}: {answered!r}, not {expected!r}")
    for verb in UNPARSED_DELIVERY_VERBS:
        answered = classify(args=argparse.Namespace(command=verb))
        if answered is not None:
            wrong.append(f"{verb} (unparsed): {answered!r}, not None")
    assert wrong == [], f"_no_commit_kind misclassifies: {wrong}"

    assert_the_tracker_class(wrapper=wrapper, leaves=leaves)


# --- call ----------------------------------------------------------------------------------------------------------

CALL_INVOCATIONS = (
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_ISSUES_ADD_LABELS, OPTION_PATH, ISSUE_NUMBER_PATH, OPTION_FIELD, ADD_LABELS_FIELD),
            routes=(ADD_LABELS_ROUTE,),
            operation_id=OP_ISSUES_ADD_LABELS,
        ),
        False,
        id="rest-write-refused",
    ),
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_PIN_ISSUE, OPTION_FIELD, PIN_INPUT),
            routes=(PIN_ROUTE,),
            operation_id=OP_PIN_ISSUE,
        ),
        False,
        id="graphql-mutation-refused",
    ),
    pytest.param(
        Invocation(verb="call", argv=("call", OP_REPOS_GET), routes=(REPOSITORY_ROUTE,)),
        True,
        id="rest-read-sent",
    ),
    pytest.param(
        Invocation(
            verb="call",
            argv=(
                "call",
                OP_MERGE_QUEUE,
                OPTION_RAW_FIELD,
                f"owner={fx.OWNER}",
                OPTION_RAW_FIELD,
                f"name={fx.REPOSITORY}",
                OPTION_RAW_FIELD,
                f"branch={fx.BRANCH_MAIN}",
            ),
            routes=(MERGE_QUEUE_ROUTE,),
        ),
        True,
        id="graphql-query-sent",
    ),
)


@pytest.mark.parametrize(argnames=("invocation", "sent"), argvalues=CALL_INVOCATIONS)
def test_a_write_record_call_is_refused_and_a_read_record_call_is_sent(
    invocation: Invocation,
    sent: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1, UB-3 (design C3 step 1): in a no-commit install ``call`` of a REST record whose method is not ``GET``,
    or of a GraphQL mutation, is refused as a refused verb is; ``call`` of a ``GET`` record or of a GraphQL query is
    sent as with no record. Each argv is first run with no record, where it is sent."""
    caplog.set_level(level=logging.DEBUG)
    control = run_in_clone(
        invocation=invocation,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert control.exit_code == fx.EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
    assert control.requests, f"the control run sent nothing: {outcome_of(run=control)}"
    if invocation.operation_id is not None:
        assert_a_plain_write_record(wrapper=control.wrapper, operation_id=invocation.operation_id)

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    if sent:
        assert_sent_as_the_control(run=run, control=control)
    else:
        assert_sent_nothing(run=run)
        assert_one_refusal(
            run=run, expected=expected_refusals(template=NO_COMMIT_REFUSAL, verb=invocation.verb, root=run.root)
        )


OP_CREATE_LABEL = "issues/create-label"
OP_DELETE_LABEL = "issues/delete-label"
TEAM_PLACE_PATHS = (OPTION_PATH, f"owner={TEAM_PLACE_OWNER}", OPTION_PATH, f"repo={TEAM_PLACE_NAME}")
#: ``call`` of the label writes the team verbs make, addressed to the claims place by ``--path owner=``/``repo=``.
CLAIMS_PLACE_CALLS = (
    pytest.param(
        Invocation(
            verb="call",
            argv=(
                "call",
                OP_CREATE_LABEL,
                *TEAM_PLACE_PATHS,
                OPTION_RAW_FIELD,
                f"name={fx.CLAIM_LABEL_NAME}",
                OPTION_RAW_FIELD,
                f"color={fx.CLAIM_LABEL_COLOR}",
                OPTION_RAW_FIELD,
                f"description={fx.CLAIM_DESCRIPTION}",
            ),
            routes=(
                _static(
                    method=fx.METHOD_POST,
                    url=TEAM_LABELS_PATH,
                    reply=fx.Reply(status=fx.CREATED, body=fx.claim_label_entry(description=fx.CLAIM_DESCRIPTION)),
                ),
            ),
            operation_id=OP_CREATE_LABEL,
        ),
        id=OP_CREATE_LABEL,
    ),
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_DELETE_LABEL, *TEAM_PLACE_PATHS, OPTION_PATH, f"name={fx.CLAIM_LABEL_NAME}"),
            routes=(_static(method=fx.METHOD_DELETE, url=TEAM_CLAIM_LABEL_PATH, reply=fx.Reply(status=fx.NO_CONTENT)),),
            operation_id=OP_DELETE_LABEL,
        ),
        id=OP_DELETE_LABEL,
    ),
)


@pytest.mark.parametrize(argnames="invocation", argvalues=CLAIMS_PLACE_CALLS)
def test_a_write_call_naming_the_claims_place_is_refused(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-3 (issue #191 design C3 § Classification): in team mode ``call`` of a write record naming the claims place
    by ``--path owner=``/``repo=`` (the create and the delete of a claim label there) stays refused as every refused
    verb is: exit 2, nothing sent, one record ``call: this clone is a no-commit install (<record>): ...``. Each argv
    is first run with no record, where it writes on the place."""
    caplog.set_level(level=logging.DEBUG)
    control = run_in_clone(
        invocation=invocation,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_the_control_writes(control=control, invocation=invocation)
    assert [request.path for request in writes_of(run=control)] == [invocation.routes[0].url], outcome_of(run=control)
    assert invocation.operation_id is not None
    assert_a_plain_write_record(wrapper=control.wrapper, operation_id=invocation.operation_id)

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / TEAM_DIR,
        record=TEAM_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_nothing(run=run)
    assert_one_refusal(
        run=run, expected=expected_refusals(template=NO_COMMIT_REFUSAL, verb=invocation.verb, root=run.root)
    )


COMPANION_CREATIONS = (
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_CREATE_FOR_USER, OPTION_RAW_FIELD, f"name={COMPANION_NAME}"),
            routes=(_static(method=fx.METHOD_POST, url=USER_REPOS_PATH, reply=COMPANION_CREATED),),
        ),
        USER_REPOS_PATH,
        id=OP_CREATE_FOR_USER,
    ),
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_CREATE_IN_ORG, OPTION_PATH, f"org={fx.OWNER}", OPTION_RAW_FIELD, f"name={COMPANION_NAME}"),
            routes=(_static(method=fx.METHOD_POST, url=ORG_REPOS_PATH, reply=COMPANION_CREATED),),
        ),
        ORG_REPOS_PATH,
        id=OP_CREATE_IN_ORG,
    ),
)


@pytest.mark.parametrize(argnames=("invocation", "path"), argvalues=COMPANION_CREATIONS)
def test_the_companion_creations_are_sent(
    invocation: Invocation,
    path: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1 (design C3 step 1, the Glossary's exemptions): in a no-commit install Rule 9's companion creations,
    ``call repos/create-for-authenticated-user`` and ``call repos/create-in-org``, reach the fake host: exit 0 and
    their one ``POST``."""
    caplog.set_level(level=logging.DEBUG)

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
    sent = [(request.method, request.path) for request in run.requests]
    assert sent == [(fx.METHOD_POST, path)], outcome_of(run=run)


# --- The steward ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    argnames="invocation",
    argvalues=(pytest.param(ENQUEUE_PR, id="enqueue-pr"), pytest.param(DEQUEUE_PR, id="dequeue-pr")),
)
def test_enqueue_starts_no_steward(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1 (design C3): with the entry script's own ``steward_delegate``, ``enqueue-pr`` and ``dequeue-pr`` in a
    no-commit install exit 2 and hand no command to ``subprocess.run`` that runs ``scripts/merge_steward.py``; with no
    record the same argv does (the control run, whose steward command is answered and never run)."""
    caplog.set_level(level=logging.DEBUG)
    control = run_in_clone(
        invocation=invocation,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
        steward=keep_real_steward,
    )
    started = [command for command in control.commands if is_steward_command(command=command)]
    assert len(started) == 1, f"the control run started no steward: {outcome_of(run=control)}; {control.commands}"

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
        steward=keep_real_steward,
    )

    started = [command for command in run.commands if is_steward_command(command=command)]
    assert started == [], f"a no-commit install started the steward: {started}; {outcome_of(run=run)}"
    assert run.exit_code == run.wrapper.EXIT_REFUSED, outcome_of(run=run)
    assert run.requests == (), outcome_of(run=run)
    assert_one_refusal(
        run=run, expected=expected_refusals(template=NO_COMMIT_REFUSAL, verb=invocation.verb, root=run.root)
    )


# --- AC-1.2: a record install_mode cannot read ---------------------------------------------------------------------

#: Records that exist and `install_mode` cannot read, and the problem its refusal names (`_recorded_mode`).
UNREADABLE_RECORDS = (
    pytest.param(b"\xff\xfe{", "not UTF-8 text", id="not-utf-8"),
    pytest.param(b"{not json", "not valid JSON", id="not-json"),
    pytest.param(b"[]\n", "must hold one JSON object", id="not-an-object"),
    pytest.param(b'{"mode": "shared"}\n', "mode must be one of", id="another-mode"),
)


@pytest.mark.parametrize(argnames=("record", "problem"), argvalues=UNREADABLE_RECORDS)
@pytest.mark.parametrize(
    argnames="invocation",
    argvalues=(
        pytest.param(COMMENT_ISSUE, id="comment-issue"),
        pytest.param(ENQUEUE_PR, id="enqueue-pr"),
        pytest.param(CREATE_PR, id="create-pr"),
    ),
)
def test_an_unreadable_record_refuses_a_write_naming_it(
    invocation: Invocation,
    record: bytes,
    problem: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2 (design C3 step 2): a mode record that exists and ``install_mode`` cannot read makes a refused verb, and
    ``create-pr``, exit 2 with no request and no steward start, and one log record names the record and its
    problem."""
    caplog.set_level(level=logging.DEBUG)

    run = run_in_clone(
        invocation=invocation.resolved(),
        root=tmp_path / UNREADABLE_DIR,
        record=record,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_nothing(run=run)
    forms = path_texts(path=record_path(root=run.root))
    naming = [message for message in run.messages if problem in message and any(form in message for form in forms)]
    assert len(naming) == 1, f"no single log record names the record and {problem!r}: {outcome_of(run=run)}"


@pytest.mark.parametrize(argnames=("record", "problem"), argvalues=UNREADABLE_RECORDS)
def test_an_unreadable_record_leaves_a_read_alone(
    record: bytes,
    problem: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.2, UB-3 (design C3 step 1): the same unreadable records leave ``get-issue 5`` as it is with no record:
    the same exit, output and requests."""
    del problem  # a read names no problem: it reads no record
    caplog.set_level(level=logging.DEBUG)
    invocation = GET_ISSUE.resolved()
    control = run_in_clone(
        invocation=invocation,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / UNREADABLE_DIR,
        record=record,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert control.exit_code == fx.EXIT_OK, outcome_of(run=control)
    assert_sent_as_the_control(run=run, control=control)


# --- AC-6.4: the disclosure answer --------------------------------------------------------------------------------

DISCLOSURE_ANSWERS = (
    pytest.param(DISCLOSURE_NOT_REQUIRED, True, id=DISCLOSURE_NOT_REQUIRED),
    pytest.param(DISCLOSURE_REQUIRED, False, id=DISCLOSURE_REQUIRED),
    pytest.param(None, False, id=DISCLOSURE_UNASKED),
    pytest.param(DISCLOSURE_OF_ANOTHER_VALUE, False, id="another-value"),
)


@pytest.mark.parametrize(argnames=("disclosure", "sent"), argvalues=DISCLOSURE_ANSWERS)
def test_open_pull_is_sent_only_when_not_required(
    disclosure: Optional[str],
    sent: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-6.4 (design C3 step 4): in a no-commit install ``create-pr`` sends its ``POST`` and exits 0 only where the
    record's disclosure answer is ``not-required``; ``required``, no answer (``unasked``) and a member of another
    value exit 2 and send nothing, the last naming the record and the ``disclosure`` member."""
    caplog.set_level(level=logging.DEBUG)

    run = run_in_clone(
        invocation=CREATE_PR.resolved(),
        root=tmp_path / NO_COMMIT_DIR,
        record=record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure),
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    if sent:
        assert run.exit_code == fx.EXIT_OK, outcome_of(run=run)
        written = [(request.method, request.path) for request in writes_of(run=run)]
        assert written == [(fx.METHOD_POST, fx.PULLS_PATH)], outcome_of(run=run)
        return
    assert_sent_nothing(run=run)
    if disclosure == DISCLOSURE_OF_ANOTHER_VALUE:
        forms = path_texts(path=record_path(root=run.root))
        naming = [
            message
            for message in run.messages
            if NAMED_DISCLOSURE_MEMBER in message and any(form in message for form in forms)
        ]
        assert len(naming) == 1, f"no single log record names the record and its member: {outcome_of(run=run)}"


@pytest.mark.parametrize(
    argnames=("disclosure", "template", "named"),
    argvalues=(
        pytest.param(DISCLOSURE_REQUIRED, DISCLOSURE_REQUIRED_REFUSAL, (NAMED_REQUIRED,), id=DISCLOSURE_REQUIRED),
        pytest.param(None, DISCLOSURE_UNASKED_REFUSAL, (NAMED_UNASKED, NAMED_SET_COMMAND), id=DISCLOSURE_UNASKED),
    ),
)
def test_required_and_unasked_refuse_naming_the_answer(
    disclosure: Optional[str],
    template: str,
    named: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-6.4 (design C3 step 4): ``create-pr`` refused for ``required`` logs ``create-pr: this clone records the
    disclosure answer required (<record>): the operator discloses and opens this pull request by hand; nothing was
    sent``; for ``unasked``, the line naming that answer and the operator's ``install_mode.py set --mode no-commit
    --disclosure`` command."""
    caplog.set_level(level=logging.DEBUG)

    run = run_in_clone(
        invocation=CREATE_PR.resolved(),
        root=tmp_path / NO_COMMIT_DIR,
        record=record_bytes(mode=MODE_NO_COMMIT, disclosure=disclosure),
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_nothing(run=run)
    expected = expected_refusals(template=template, verb=CREATE_PR.verb, root=run.root)
    assert all(phrase in text for text in expected for phrase in named), (named, expected)
    assert_one_refusal(run=run, expected=expected)


# --- UB-1, UB-3, UB-5 ----------------------------------------------------------------------------------------------

ISSUE_5_ROUTE = _static(method=fx.METHOD_GET, url=fx.ISSUE_5_PATH, reply=fx.Reply(body=fx.ISSUE_5))
#: Issue #186 UB-1 (design C3 step 2): tracker reads, each of which looks for a companion through `install_mode` and
#: reads the target where none is found. Each row's no-record run exits 0 having sent a `GET`.
TRACKER_READ_INVOCATIONS = (
    pytest.param(Invocation(verb="get-issue", golden="get-issue/exit-0/https-origin", reads=True), id="get-issue"),
    pytest.param(
        Invocation(verb="get-issue-comments", golden="get-issue-comments/exit-0/every-page", reads=True),
        id="get-issue-comments",
    ),
    pytest.param(
        Invocation(verb="list-issues", golden="list-issues/exit-0/open-issues-without-pull-requests", reads=True),
        id="list-issues",
    ),
    pytest.param(
        Invocation(
            verb="issue list",
            argv=("issue", "list"),
            routes=(
                fx.ListRouteSpec(url=fx.ISSUES_PATH, items=fx.LISTED_ENTRIES, query={fx.QUERY_STATE: fx.STATE_OPEN}),
            ),
            reads=True,
        ),
        id="issue-list",
    ),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/count", reads=True), id="checklist-count"),
    pytest.param(
        Invocation(
            verb="call",
            argv=("call", OP_ISSUES_GET, OPTION_PATH, ISSUE_NUMBER_PATH),
            routes=(ISSUE_5_ROUTE,),
            reads=True,
        ),
        id="call-a-tracker-read-record",
    ),
)


@pytest.mark.parametrize(
    argnames="invocation",
    argvalues=(
        pytest.param(COMMENT_ISSUE, id="comment-issue"),
        pytest.param(ENQUEUE_PR, id="enqueue-pr"),
        pytest.param(CREATE_PR, id="create-pr"),
        *TRACKER_READ_INVOCATIONS,
    ),
)
def test_a_committed_record_sends_as_before(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-1: with the mode record holding ``committed``, ``comment-issue``, ``enqueue-pr`` and ``create-pr`` exit,
    print, send and start the steward exactly as with no record, and the no-record run writes. Issue #186 UB-1: so do
    the tracker reads, whose no-record run reads."""
    caplog.set_level(level=logging.DEBUG)
    resolved = invocation.resolved()
    control = run_in_clone(
        invocation=resolved,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_the_control_sends(control=control, invocation=resolved)

    run = run_in_clone(
        invocation=resolved,
        root=tmp_path / COMMITTED_DIR,
        record=COMMITTED_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_as_the_control(run=run, control=control)


#: The claims reads of issue #191 design C3, as a refusal or a row names them.
CLAIMS_READ_VERBS = ("claim-check", "issue claim-check", "list-claims", "issue claims")
#: The one process the mode read starts (`install_mode.Clone.at`, `framework_update_check.REV_PARSE_COMMON_DIR`): what
#: a tracker verb may hand ``subprocess.run`` in a no-commit install with no companion bound, once for each mode read.
MODE_READ_COMMAND = (GIT_PROGRAM, "rev-parse", "--git-common-dir")

#: Subcommands outside the Glossary's refused verbs: reads, the CI and ref writes the design leaves unrefused, and the
#: delivery verbs that land nothing.
UNREFUSED_INVOCATIONS = (
    pytest.param(GET_ISSUE, id="get-issue"),
    pytest.param(
        Invocation(verb="get-issue-comments", golden="get-issue-comments/exit-0/every-page"), id="get-issue-comments"
    ),
    pytest.param(
        Invocation(verb="list-issues", golden="list-issues/exit-0/open-issues-without-pull-requests"), id="list-issues"
    ),
    pytest.param(Invocation(verb="claim-check", golden="claim-check/exit-3/open-and-unclaimed"), id="claim-check"),
    pytest.param(
        Invocation(verb="issue claim-check", golden="issue/claim-check/exit-3/open-and-unclaimed"),
        id="issue-claim-check",
    ),
    pytest.param(Invocation(verb="checklist", golden="checklist/exit-0/count"), id="checklist-count"),
    pytest.param(Invocation(verb="get-pr", golden="get-pr/exit-0/pull-request"), id="get-pr"),
    pytest.param(
        Invocation(verb="get-pr-checks", golden="get-pr-checks/exit-0/check-runs-and-statuses"), id="get-pr-checks"
    ),
    pytest.param(Invocation(verb="list-workflows", golden="list-workflows/exit-0/every-workflow"), id="list-workflows"),
    pytest.param(Invocation(verb="list-runs", golden="list-runs/exit-0/default-limit-of-ten"), id="list-runs"),
    pytest.param(Invocation(verb="get-run", golden="get-run/exit-0/run"), id="get-run"),
    pytest.param(Invocation(verb="wait-run", golden="wait-run/exit-0/completed-success"), id="wait-run"),
    pytest.param(Invocation(verb="rerun", golden="rerun/exit-0/whole-run"), id="rerun"),
    pytest.param(Invocation(verb="cancel", golden="cancel/exit-0/requested"), id="cancel"),
    pytest.param(
        Invocation(verb="delete-remote-branch", golden="delete-remote-branch/exit-0/branch"), id="delete-remote-branch"
    ),
    pytest.param(
        Invocation(verb="call", argv=("call", OP_REPOS_GET), routes=(REPOSITORY_ROUTE,)), id="call-a-read-record"
    ),
    pytest.param(
        Invocation(
            verb="ci runs",
            argv=("ci", "runs"),
            routes=(fx.ListRouteSpec(url=RUNS_PATH, items=(), item_key=fx.FIELD_WORKFLOW_RUNS),),
        ),
        id="ci-runs",
    ),
    pytest.param(
        Invocation(
            verb="issue list",
            argv=("issue", "list"),
            routes=(
                fx.ListRouteSpec(url=fx.ISSUES_PATH, items=fx.LISTED_ENTRIES, query={fx.QUERY_STATE: fx.STATE_OPEN}),
            ),
        ),
        id="issue-list",
    ),
    pytest.param(
        Invocation(
            verb="list-prs",
            argv=("list-prs", "--head", fx.FEATURE_BRANCH),
            routes=(
                fx.ListRouteSpec(
                    url=fx.PULLS_PATH, items=(), query={QUERY_HEAD: HEAD_FILTER, fx.QUERY_STATE: fx.STATE_OPEN}
                ),
            ),
        ),
        id="list-prs",
    ),
    pytest.param(Invocation(verb="queue-status", argv=("queue-status",), steward=True), id="queue-status"),
    pytest.param(
        Invocation(verb="wait-landed", argv=("wait-landed", "77", "--timeout-seconds", "540"), steward=True),
        id="wait-landed",
    ),
    pytest.param(Invocation(verb="check-handoff", argv=("check-handoff", "5"), steward=True), id="check-handoff"),
    pytest.param(Invocation(verb="check-landed", argv=("check-landed", "77", "78"), steward=True), id="check-landed"),
)


@pytest.mark.parametrize(argnames="invocation", argvalues=UNREFUSED_INVOCATIONS)
def test_reads_and_pushes_are_unchanged_in_no_commit(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-3 (design C3 step 1), UB-2: in a no-commit install every subcommand outside the refused verbs exits, prints,
    sends and starts the steward exactly as with no record, and a pull-request verb hands ``subprocess.run`` no
    command: the classifier returns at once, reading no record and starting no git process. A tracker verb reads the
    record to look for a companion (issue #186 design C3 step 2, § Deviations flagged), and the claim check, a claims
    read, reads it again (issue #191 design C3), so a tracker verb may start ``git rev-parse --git-common-dir``, the
    mode read's one process, and no other."""
    caplog.set_level(level=logging.DEBUG)
    resolved = invocation.resolved()
    control = run_in_clone(
        invocation=resolved,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    run = run_in_clone(
        invocation=resolved,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_as_the_control(run=run, control=control)
    if resolved.verb in TRACKER_VERBS:
        others = [command for command in run.commands if command != MODE_READ_COMMAND]
        assert others == [], f"a tracker verb started processes but the mode read: {list(run.commands)}"
        return
    assert run.commands == (), f"a pull-request verb started processes: {list(run.commands)}"


#: Each row: the argv, the mode record, and whether a companion is bound (issue #186's companion mode).
MARKER_FIRST_ROWS = (
    pytest.param(COMMENT_ISSUE, NO_COMMIT_RECORD, False, id="comment-issue-no-commit"),
    pytest.param(COMMENT_ISSUE, TEAM_RECORD, False, id="comment-issue-team"),
    pytest.param(
        Invocation(verb="start-issue", golden="start-issue/exit-0/open-and-unclaimed"),
        TEAM_RECORD,
        False,
        id="start-team",
    ),
    pytest.param(
        Invocation(verb="claim-check", golden="claim-check/exit-3/open-and-unclaimed"),
        TEAM_RECORD,
        False,
        id="claim-check-team",
    ),
    pytest.param(COMMENT_ISSUE, NO_COMMIT_RECORD, True, id="comment-issue-companion"),
    pytest.param(GET_ISSUE, NO_COMMIT_RECORD, True, id="get-issue-companion"),
)


@pytest.mark.parametrize(argnames=("invocation", "record", "bound"), argvalues=MARKER_FIRST_ROWS)
def test_the_marker_refusal_comes_first(
    invocation: Invocation,
    record: bytes,
    bound: bool,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-5, UB-6 (issue #191 design C3: ``_refuse_no_commit`` stays right after ``_refuse_unless_ephemeral``): with the
    test marker set and an ``origin`` that names no ``sff-test-*`` repository, ``comment-issue`` in a no-commit or a
    team install, and a team start and claim check, are refused by the marker: exit 2, nothing sent, one log record
    naming the marker and the origin's ``owner/repo``, and no log record naming the no-commit mode, the claims place
    or ``team/claims``. Issue #186 UB-5: so are a tracker write and a tracker read in companion mode, a companion
    ``owner/real`` bound, and no log record names the companion."""
    caplog.set_level(level=logging.DEBUG)
    monkeypatch.setitem(dic=sys._xoptions, name=MARKER_OPTION, value=True)

    run = run_in_clone(
        invocation=invocation.resolved(),
        root=tmp_path / NO_COMMIT_DIR,
        record=record,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
        companion=tmp_path / COMPANION_DIR if bound else None,
    )

    assert_sent_nothing(run=run)
    marker = [message for message in run.messages if MARKER_OPTION in message and MARKER_REPOSITORY_SHOWN in message]
    assert len(marker) == 1, f"no single log record names {MARKER_OPTION}: {outcome_of(run=run)}"
    named = (NAMED_NO_COMMIT, NAMED_CLAIMS_PLACE, TEAM_PLACE, NAMED_THE_COMPANION, COMPANION_SHOWN)
    beside = [message for message in run.messages if any(text in message for text in named)]
    assert beside == [], f"the no-commit, the claims place or a companion refusal ran beside the marker's: {beside}"


# --- Design C3 step 2: the import of install_mode (UB-1 for an install older than #177; AC-1.1 fail closed) --------

INSTALL_MODE_MODULE = "install_mode"
IMPORT_FAILED_REFUSAL = (
    "{verb}: the install mode cannot be read: importing {module} raised {kind}: {error}; nothing was sent"
)
#: What the import system says where no finder finds a module, and where a module defines no name imported from it.
MODULE_NOT_FOUND = "No module named {name!r}"
NAME_NOT_FOUND = "cannot import name {name!r} from {module!r}"
A_MODULE_INSTALL_MODE_IMPORTS = "a_module_install_mode_imports"
A_NAME_INSTALL_MODE_IMPORTS = "A_NAME_INSTALL_MODE_IMPORTS"
RAISED_WHILE_IMPORTING = "install_mode's own code raised this while it was imported"
SYS_META_PATH = "meta_path"


def missing_module(*, name: str) -> ModuleNotFoundError:
    """What the import system raises where no finder finds the module ``name``: its message and its ``name``."""
    return ModuleNotFoundError(MODULE_NOT_FOUND.format(name=name), name=name)


def missing_name(*, name: str, module: str) -> ImportError:
    """What ``from <module> import <name>`` raises where ``module`` defines no ``name``."""
    return ImportError(NAME_NOT_FOUND.format(name=name, module=module), name=module)


def raised_while_importing() -> RuntimeError:
    """An error install_mode's own module code raises while it is imported."""
    return RuntimeError(RAISED_WHILE_IMPORTING)


class InstallModeImport(importlib.abc.MetaPathFinder):
    """A meta path finder for ``install_mode`` alone, consulted before every other: ``install`` puts it at the head of
    ``sys.meta_path`` and drops any ``install_mode`` already imported, so the import statement of the wrapper's own
    ``_install_mode_module`` reaches it. It counts each lookup of ``install_mode`` and leaves every other module to the
    finders after it."""

    def __init__(self) -> None:
        self.lookups = 0

    def install(self, *, monkeypatch: pytest.MonkeyPatch) -> None:
        """Be the first finder of ``sys.meta_path`` until the test ends, with no ``install_mode`` in ``sys.modules``."""
        monkeypatch.delitem(dic=sys.modules, name=INSTALL_MODE_MODULE, raising=False)
        monkeypatch.setattr(target=sys, name=SYS_META_PATH, value=[self, *sys.meta_path])

    def find_spec(
        self, fullname: str, path: Optional[Sequence[str]], target: Optional[ModuleType] = None
    ) -> Optional[importlib.machinery.ModuleSpec]:
        """None for every module but ``install_mode``; for it, ``install_mode_spec``."""
        del path, target  # a top-level module: the import system gives no path, and no module is reloaded
        if fullname != INSTALL_MODE_MODULE:
            return None
        self.lookups += 1
        return self.install_mode_spec()

    @abc.abstractmethod
    def install_mode_spec(self) -> Optional[importlib.machinery.ModuleSpec]:
        """What finding ``install_mode`` gives or raises."""


class MissingInstallMode(InstallModeImport):
    """An install older than #177, with no ``install_mode`` beside the wrapper: finding it raises what the import system
    raises where no finder finds a module, ``ModuleNotFoundError`` whose ``name`` is ``install_mode``."""

    def install_mode_spec(self) -> Optional[importlib.machinery.ModuleSpec]:
        """Raise ``ModuleNotFoundError`` naming ``install_mode``."""
        raise missing_module(name=INSTALL_MODE_MODULE)


class FailingInstallMode(InstallModeImport, importlib.abc.Loader):
    """An ``install_mode`` that is found and whose import fails: its loader raises ``error()`` as the module's own code
    would, and records each error it raised in ``raised``."""

    def __init__(self, *, error: Callable[[], Exception]) -> None:
        super().__init__()
        self.error = error
        self.raised: List[Exception] = []

    def install_mode_spec(self) -> Optional[importlib.machinery.ModuleSpec]:
        """A spec whose loader is this object."""
        return importlib.util.spec_from_loader(name=INSTALL_MODE_MODULE, loader=self)

    def create_module(self, spec: importlib.machinery.ModuleSpec) -> Optional[ModuleType]:
        """None: the import system creates the module."""
        del spec  # the default module is the one whose execution raises
        return None

    def exec_module(self, module: ModuleType) -> None:
        """Raise a fresh ``error()``, recorded first."""
        del module  # nothing of the module runs: its execution raises at once
        failure = self.error()
        self.raised.append(failure)
        raise failure


#: The verbs whose kind makes the wrapper read the mode: a refused verb, a delivery verb and `create-pr`.
MODE_READING_INVOCATIONS = (
    pytest.param(COMMENT_ISSUE, id="comment-issue"),
    pytest.param(ENQUEUE_PR, id="enqueue-pr"),
    pytest.param(CREATE_PR, id="create-pr"),
)
#: Import failures other than `install_mode` not found, each a factory of a fresh error.
IMPORT_FAILURES = (
    pytest.param(functools.partial(missing_module, name=A_MODULE_INSTALL_MODE_IMPORTS), id="another-module-not-found"),
    pytest.param(
        functools.partial(missing_name, name=A_NAME_INSTALL_MODE_IMPORTS, module=A_MODULE_INSTALL_MODE_IMPORTS),
        id="a-name-not-found",
    ),
    pytest.param(raised_while_importing, id="runtime-error"),
)


@pytest.mark.parametrize(argnames="invocation", argvalues=(*MODE_READING_INVOCATIONS, *TRACKER_READ_INVOCATIONS))
def test_an_install_without_install_mode_sends_as_before(
    invocation: Invocation,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-1 (design C3 step 2, an install older than #177): where importing ``install_mode`` raises
    ``ModuleNotFoundError`` naming ``install_mode``, ``comment-issue``, ``enqueue-pr`` and ``create-pr`` in a clone
    whose record holds ``no-commit`` exit, print, send and start the steward exactly as with no record: the wrapper
    looked for the script, found none, and left the verb unchanged. The no-record run, with ``install_mode``
    importable, writes. Issue #186 UB-1 (its design C3 step 2): so do the tracker reads, each of which looks for
    ``install_mode`` to find a companion, finds none and reads the target; their no-record run reads."""
    caplog.set_level(level=logging.DEBUG)
    resolved = invocation.resolved()
    control = run_in_clone(
        invocation=resolved,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_the_control_sends(control=control, invocation=resolved)
    missing = MissingInstallMode()
    missing.install(monkeypatch=monkeypatch)

    run = run_in_clone(
        invocation=resolved,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert missing.lookups > 0, f"the wrapper never imported {INSTALL_MODE_MODULE}: {outcome_of(run=run)}"
    assert_sent_as_the_control(run=run, control=control)


#: Issue #191 UB-1 (design C3 step 1): the claims reads, which a failing import leaves reading the target. Each row's
#: no-record run exits 0 having sent a `GET`.
CLAIMS_READ_IMPORT_INVOCATIONS = (
    pytest.param(
        Invocation(verb="claim-check", golden="claim-check/exit-0/claimed-by-the-in-progress-label", reads=True),
        id="claim-check",
    ),
    pytest.param(
        Invocation(
            verb="issue claim-check", golden="issue/claim-check/exit-0/claimed-by-the-in-progress-label", reads=True
        ),
        id="issue-claim-check",
    ),
    pytest.param(
        Invocation(
            verb="list-claims",
            argv=("list-claims",),
            routes=(fx.ListRouteSpec(url=fx.LABELS_PATH, items=()),),
            reads=True,
        ),
        id="list-claims",
    ),
    pytest.param(
        Invocation(
            verb="issue claims",
            argv=("issue", "claims"),
            routes=(fx.ListRouteSpec(url=fx.LABELS_PATH, items=()),),
            reads=True,
        ),
        id="issue-claims",
    ),
)


def assert_the_control_reads(*, control: Run) -> None:
    """The argv with no record is a read the wrapper sends: exit 0, and a ``GET`` sent."""
    assert control.exit_code == fx.EXIT_OK, f"the control run failed: {outcome_of(run=control)}"
    sent_a_read = any(request.method == fx.METHOD_GET for request in control.requests)
    assert sent_a_read, f"the control run sent no GET: {outcome_of(run=control)}"


@pytest.mark.parametrize(argnames="failure", argvalues=IMPORT_FAILURES)
@pytest.mark.parametrize(
    argnames="invocation",
    argvalues=(*MODE_READING_INVOCATIONS, *CLAIMS_READ_IMPORT_INVOCATIONS, *TRACKER_READ_INVOCATIONS),
)
def test_a_failing_install_mode_import_refuses_naming_it(
    invocation: Invocation,
    failure: Callable[[], Exception],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1 (design C3 step 2, fail closed): where ``install_mode`` is found and importing it raises anything but
    ``ModuleNotFoundError`` naming ``install_mode`` (that error naming another module, an ``ImportError``, a
    ``RuntimeError``), ``comment-issue``, ``enqueue-pr`` and ``create-pr`` in a no-commit clone exit 2, send nothing,
    start no steward, and log one record: ``<verb>: the install mode cannot be read: importing install_mode raised
    <kind>: <error>; nothing was sent``. The same argv with no record and ``install_mode`` importable writes.
    Issue #191 UB-1 (design C3 step 1): the claim check and the list verb in a team clone read the target exactly as
    their no-record run, which exits 0 having sent a ``GET``. Issue #186 UB-1 (its design C3 step 2: a failing import
    gives a tracker read the target's route): so do the other tracker reads in a no-commit clone."""
    caplog.set_level(level=logging.DEBUG)
    resolved = invocation.resolved()
    control = run_in_clone(
        invocation=resolved,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_the_control_sends(control=control, invocation=resolved)
    failing = FailingInstallMode(error=failure)
    failing.install(monkeypatch=monkeypatch)

    if resolved.reads:
        claims_read = resolved.verb in CLAIMS_READ_VERBS
        read = run_in_clone(
            invocation=resolved,
            root=tmp_path / (TEAM_DIR if claims_read else NO_COMMIT_DIR),
            record=TEAM_RECORD if claims_read else NO_COMMIT_RECORD,
            monkeypatch=monkeypatch,
            capsys=capsys,
            caplog=caplog,
        )
        assert_sent_as_the_control(run=read, control=control)
        return
    run = run_in_clone(
        invocation=resolved,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    raised_text = f"the import of {INSTALL_MODE_MODULE} raised {failing.raised}"
    assert len(failing.raised) == 1, f"{raised_text}: {outcome_of(run=run)}"
    raised = failing.raised[0]
    assert_sent_nothing(run=run)
    expected = IMPORT_FAILED_REFUSAL.format(
        verb=resolved.verb, module=INSTALL_MODE_MODULE, kind=type(raised).__name__, error=raised
    )
    assert_one_refusal(run=run, expected={expected})


# --- Design C3 step 1: `call` of an ID no record declares is left to the handler -----------------------------------

DEST_OPERATION_ID = "operation_id"
#: A REST ID and a GraphQL ID that no record declares (`registry.lookup`, `registry.graphql_lookup`).
UNDECLARED_REST_ID = "issues/levitate"
UNDECLARED_GRAPHQL_ID = "graphql/levitateIssue"
UNDECLARED_IDS = (
    pytest.param(UNDECLARED_REST_ID, id="rest-id"),
    pytest.param(UNDECLARED_GRAPHQL_ID, id="graphql-id"),
)
#: What the no-commit refusal's line says, whatever the verb and the record.
NAMED_NO_COMMIT_INSTALL = "this clone is a no-commit install"


def assert_no_record_declares(*, wrapper: ModuleType, operation_id: str) -> None:
    """``operation_id`` is declared by no record: the lookup ``cmd_call`` uses for it raises ``ValueError``."""
    registry = wrapper.registry
    graphql = operation_id.startswith(registry.GRAPHQL_ID_PREFIX)
    lookup = registry.graphql_lookup if graphql else registry.lookup
    with pytest.raises(ValueError):
        lookup(operation_id=operation_id)


@pytest.mark.parametrize(argnames="operation_id", argvalues=UNDECLARED_IDS)
def test_call_of_an_undeclared_id_is_classified_none(operation_id: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.1, UB-3 (design C3 step 1: an ID no record declares is left to the handler): ``_no_commit_kind`` answers
    None for the parser's ``call`` leaf given a REST or a GraphQL ID that no record declares."""
    wrapper = fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=monkeypatch)
    assert_no_record_declares(wrapper=wrapper, operation_id=operation_id)
    classify = getattr(wrapper, CLASSIFIER)
    leaves = dict(parser_leaves(parser=wrapper._build_parser()))
    namespace = argparse.Namespace(**{**vars(leaves[CALL_WORDS]), DEST_OPERATION_ID: operation_id})

    answered = classify(args=namespace)

    assert answered is None, f"_no_commit_kind answers {answered!r} for call {operation_id}, not None"


@pytest.mark.parametrize(argnames="operation_id", argvalues=UNDECLARED_IDS)
def test_call_of_an_undeclared_id_gets_the_handler_refusal(
    operation_id: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.1, UB-3 (design C3 step 1): in a no-commit install ``call`` of an ID no record declares reaches
    ``cmd_call``, which refuses it with exit 2 before any request as it does with no record: the one log record naming
    the ID is the no-record run's, and no record is the no-commit refusal."""
    caplog.set_level(level=logging.DEBUG)
    invocation = Invocation(verb="call", argv=("call", operation_id))
    named = json.dumps(obj=operation_id)
    control = run_in_clone(
        invocation=invocation,
        root=tmp_path / CONTROL_DIR,
        record=None,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )
    assert_no_record_declares(wrapper=control.wrapper, operation_id=operation_id)
    assert_sent_nothing(run=control)
    handler_refusal = [message for message in control.messages if named in message]
    assert len(handler_refusal) == 1, f"no single log record of the control names {named}: {outcome_of(run=control)}"

    run = run_in_clone(
        invocation=invocation,
        root=tmp_path / NO_COMMIT_DIR,
        record=NO_COMMIT_RECORD,
        monkeypatch=monkeypatch,
        capsys=capsys,
        caplog=caplog,
    )

    assert_sent_nothing(run=run)
    no_commit_refusals = expected_refusals(template=NO_COMMIT_REFUSAL, verb=invocation.verb, root=run.root)
    no_commit = [
        message for message in run.messages if message in no_commit_refusals or NAMED_NO_COMMIT_INSTALL in message
    ]
    assert no_commit == [], f"call {operation_id} got the no-commit refusal: {outcome_of(run=run)}"
    naming = [message for message in run.messages if named in message]
    assert naming == handler_refusal, f"not cmd_call's refusal of the control: {outcome_of(run=run)}"
