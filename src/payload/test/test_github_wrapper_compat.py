"""Compatibility tests of the product GitHub wrapper's entry script, ``scripts/github_wrapper.py`` (UB-1.1, UB-1.2,
UB-1.3, UB-2.1, UB-3.2).

Installed from ``src/payload/test/test_github_wrapper_compat.py`` to ``test/test_github_wrapper_compat.py``, beside
``scripts/github_wrapper.py`` and ``scripts/github_api/``. Every golden case of ``github_wrapper_fixtures.CASES``
(loaded by path) runs through the entry script's ``main(argv=...)`` in a temporary project, the fixture
``credentials/github-pat.txt`` and a ``.git/config`` with a GitHub ``origin``, against the fake GitHub host: standard
output is read with ``capsys``, the exit code is ``main``'s return value or its ``SystemExit``. The golden values are
the own output of the fork the product replaced, the copy of ``scripts/github_wrapper.py`` at the tag
``v2026.11.10.1``; ``test/test_github_wrapper_fork_parity.py`` runs the same table against that copy in the framework
repository. The delivery verbs reach a faked ``subprocess.run`` in place of the steward, and one test runs the script by
path in a child interpreter that stops at its credential refusal. The claimer's defaults, which no golden case can fix
(issue #101 design D8), run the claim verbs with ``socket.gethostname`` answering a fixed name; a claimer id given to
``--host``, ``--run-id`` or ``--claim-host`` that no claim can record is a usage error, and ``resolve_claimer`` called
with such a run id refuses it naming ``--run-id``. No test opens a connection.

Issue #182's rows (its AC-2.1, AC-2.2, AC-3.1 and AC-4.2; its design D1, D3, D7 and D8) run ``main`` in a target whose
``.git`` holds the root record in the ``json.dumps`` form of that design's D1 (``write_root_record``), naming a
framework root beside it (``enter_configured_target``): the credential refusal names the root's
``credentials/github-pat.txt`` while the target holds a token file of its own; the root's token reaches the target's
``origin``; a record naming a missing directory exits 2 naming the record and that directory; and ``run_main`` given
``roots_calls`` counts ``main``'s calls of ``framework_settings.framework_roots`` (``count_framework_roots``).

Run: ``python scripts/run_tests.py test/test_github_wrapper_compat.py`` (no network).
"""

from __future__ import annotations

import argparse
import http.client
import importlib
import importlib.util
import inspect
import json
import logging
import re
import socket
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Set, Tuple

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
PACKAGE_DIR = SCRIPTS_DIR / "github_api"
WRAPPER_MODULE = "github_wrapper_under_test"
PYTHON_GLOB = "*.py"
SCRIPT_TIMEOUT_SECONDS = 120

# The delivery verbs (UB-1.2) and the steward they delegate to (src/payload/test/test_wrapper_delivery.py).
DELIVERY_CONFIG = Path("config") / "delivery.json"
FIELD_MERGE = "merge"
FIELD_HOST = "host"
MERGE_STEWARD = "steward"
HOST_GITHUB = "github"
HOST_GITLAB = "gitlab"
STEWARD_SCRIPT_SUFFIX = "scripts/merge_steward.py"
STEWARD_STDIN_OPTION = "--token-stdin"
STEWARD_REFUSED = 4  # the steward's "refused, the reason printed"; any code the wrapper must pass through unchanged
KWARG_INPUT = "input"
KWARG_ENV = "env"

# UB-2.1's static check: no read of the process environment anywhere in the entry script or the package.
ENVIRONMENT_READ = re.compile(r"\b(?:environ|getenv)\b")
TOKEN_OPTION_WORD = "token"
GET_ISSUE_1 = ("get-issue", "1")
ISSUE_1_PATH = f"{fx.ISSUES_PATH}/1"
STEWARD_DELEGATE_PARAMETERS = ["verb", "args", "token", "host"]

# UB-5 (issue #91 design D9): only the delivery verbs read a setting, so a project file the settings accessor refuses
# leaves every other verb as it was.
FRAMEWORK_CONFIG = "config/framework.json"
NAMESPACE_DELIVERY = "delivery"
HOST_REFUSED = "bitbucket"  # not one of the values `delivery.host` allows ("", github, gitlab)
REFUSED_FRAMEWORK_SETTINGS = json.dumps({NAMESPACE_DELIVERY: {FIELD_HOST: HOST_REFUSED}})

# Issue #182 (design D1, D3): the root record in a checkout's git directory, which no `commondir` file points elsewhere,
# so it is the git common directory; its one member; and the directories each row builds under `tmp_path`.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
RECORD_ENCODING = "utf-8"
TARGET_NAME = "target"
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
#: The settings accessor the entry script imports, and the resolver every listed script calls once (design D3).
ACCESSOR_ATTRIBUTE = "framework_settings"
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the settings accessor has no framework_roots (issue #182, design D3)"
#: A framework root holding neither a credentials file nor a `.git/config`.
EMPTY_ROOT = fx.Project(credential=None, config=None)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test here fails if anything it runs in this process opens a socket connection."""
    fx.refuse_connections(monkeypatch=monkeypatch)


def load_wrapper(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The product entry script, freshly loaded by path as ``test_wrapper_delivery.load`` loads it."""
    return fx.load_script(path=ENTRY_SCRIPT, name=WRAPPER_MODULE, monkeypatch=monkeypatch)


def count_framework_roots(*, wrapper: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]) -> None:
    """Wrap the ``framework_roots`` of the settings accessor ``wrapper`` imports in a counting stand-in for the rest of
    the test: each call's keyword arguments are appended to ``calls`` and the real function answers (issue #182,
    AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails on that assertion
    and is never patched."""
    accessor = getattr(wrapper, ACCESSOR_ATTRIBUTE, None)
    assert isinstance(accessor, ModuleType), f"{ENTRY_SCRIPT} imports no {ACCESSOR_ATTRIBUTE}"
    assert hasattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=ATTRIBUTE_FRAMEWORK_ROOTS, value=counting_framework_roots)


def run_main(
    *,
    wrapper: ModuleType,
    argv: Sequence[str],
    monkeypatch: Optional[pytest.MonkeyPatch] = None,
    roots_calls: Optional[List[Dict[str, Any]]] = None,
) -> int:
    """The exit code of ``wrapper.main(argv=argv)``: its return value, or the code of the ``SystemExit`` it raises.
    Given ``roots_calls``, the accessor's ``framework_roots`` is first wrapped through ``monkeypatch`` in the counting
    stand-in of ``count_framework_roots``, which appends each call to that list."""
    main = getattr(wrapper, "main", None)
    assert callable(main), f"{ENTRY_SCRIPT} defines no main"
    assert "argv" in inspect.signature(main).parameters, (
        f"{ENTRY_SCRIPT}: main takes no argv; design D6 gives the entry script main(argv=None) -> int"
    )
    if roots_calls is not None:
        assert monkeypatch is not None, "counting framework_roots needs the test's monkeypatch"
        count_framework_roots(wrapper=wrapper, monkeypatch=monkeypatch, calls=roots_calls)
    try:
        result = main(argv=list(argv))
    except SystemExit as exc:
        return fx.exit_code_of(exc=exc)
    assert isinstance(result, int), f"main(argv={list(argv)}) returned {result!r}, not an exit code"
    return result


def write_root_record(*, target: Path, value: str) -> Path:
    """The root record of issue #182's design D1 in ``target``'s ``.git``, holding ``value`` in the ``json.dumps``
    form of that design's D1, as its D2 has the tests write it: the record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_bytes(data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=RECORD_ENCODING))
    return record


def enter_configured_target(
    *,
    base: Path,
    target_files: Any,
    root_files: Any,
    monkeypatch: pytest.MonkeyPatch,
    routes: Sequence[Any] = (),
) -> Tuple[Any, Path, Path]:
    """``root_files`` (a ``Project``) built in ``base/framework-root``; ``target_files`` built in ``base/target`` by
    ``fx.enter_project``, which makes it the working directory and installs the fake host holding ``routes``; and the
    target's root record naming the framework root: the fake host, the framework root and the record."""
    framework = base / FRAMEWORK_ROOT_NAME
    framework.mkdir(parents=True)
    root_files.build(root=framework)
    target = base / TARGET_NAME
    host = fx.enter_project(project=target_files, root=target, monkeypatch=monkeypatch, routes=routes)
    record = write_root_record(target=target, value=framework.as_posix())
    return host, framework, record


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name ``path``: as given and resolved, each in the platform's and the ``/``
    form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(*, text: str, path: Path) -> bool:
    """Whether ``text`` names ``path`` in one of its ``path_texts``."""
    return any(form in text for form in path_texts(path=path))


def logged_text(*, caplog: pytest.LogCaptureFixture, stderr: str) -> str:
    """Every log record's message, one per line, then standard error."""
    return "\n".join([*(record.getMessage() for record in caplog.records), stderr])


def _option_strings(*, parser: argparse.ArgumentParser) -> Iterator[Tuple[str, str]]:
    """Every option string of ``parser`` and of each of its subparsers, at any depth, with the parser's prog."""
    for action in parser._actions:
        for option in action.option_strings:
            yield parser.prog, option
        if isinstance(action, argparse._SubParsersAction):
            for subparser in action.choices.values():
                yield from _option_strings(parser=subparser)


@pytest.mark.parametrize(argnames="case", argvalues=fx.CASES, ids=fx.case_name)
def test_a_subcommand_matches_its_golden_case(
    case: Any,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-1.1: the product writes the fork's standard output, exits with the fork's code and sends the fork's requests
    other than ``GET``; a C-only case's deviation (no ``--token-stdin``, no userinfo in a refusal) holds too."""
    caplog.set_level(level=logging.DEBUG)
    host = fx.enter_project(project=case.project, root=tmp_path, monkeypatch=monkeypatch, routes=case.routes)
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=case.argv)
    captured = capsys.readouterr()
    fx.assert_outcome(
        case=case, outcome=fx.Outcome(stdout=captured.out, exit_code=exit_code, requests=tuple(host.requests))
    )
    fx.assert_log(case=case, records=caplog.records, stderr=captured.err)
    host.assert_every_request_routed()


@dataclass
class StewardRun:
    """A faked ``subprocess.run`` that answers only the steward's command, the one whose second word ends with
    ``scripts/merge_steward.py``: it records that command and its keyword arguments and answers with ``exit_code``.
    Every other command (the git a wrapper runs to find its clone) goes to ``real``, the saved ``subprocess.run``."""

    exit_code: int
    real: Callable[..., Any]
    calls: List[Tuple[List[str], Dict[str, Any]]] = field(default_factory=list)

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        given = args[0] if args else kwargs.get("args", ())
        command = [str(word) for word in given]
        if len(command) < 2 or not command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX):
            return self.real(*args, **kwargs)
        self.calls.append((command, dict(kwargs)))
        return subprocess.CompletedProcess(args=command, returncode=self.exit_code)


def _write_delivery_config(*, root: Path, host: str) -> None:
    target = root / DELIVERY_CONFIG
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(data=json.dumps({FIELD_MERGE: MERGE_STEWARD, FIELD_HOST: host}), encoding="utf-8")


@pytest.mark.parametrize(
    argnames=("argv", "steward_verb", "steward_args"),
    argvalues=[
        pytest.param(("enqueue-pr", "77"), "enqueue", ["77"], id="enqueue-pr"),
        pytest.param(
            ("dequeue-pr", "77", "--reason", "superseded by #78"),
            "dequeue",
            ["77", "--reason", "superseded by #78"],
            id="dequeue-pr",
        ),
        pytest.param(("queue-status",), "status", [], id="queue-status"),
        pytest.param(("queue-status", "--json"), "status", ["--json"], id="queue-status-json"),
        pytest.param(
            ("wait-landed", "77", "--timeout-seconds", "540"),
            "wait-landed",
            ["77", "--timeout-seconds", "540"],
            id="wait-landed",
        ),
        pytest.param(("check-handoff", "412"), "check-handoff", ["412"], id="check-handoff"),
        pytest.param(("check-landed", "77", "78"), "check-landed", ["77", "78"], id="check-landed"),
    ],
)
def test_a_delivery_verb_delegates_to_the_steward(
    argv: Tuple[str, ...],
    steward_verb: str,
    steward_args: List[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """UB-1.2: ``main`` hands the steward ``--token-stdin <steward verb> <args>`` with the file's token on standard
    input only and returns the steward's code; on a host that is not the queue's it returns ``EXIT_DELIVERY_ELSEWHERE``
    and runs nothing."""
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch)
    _write_delivery_config(root=tmp_path, host=HOST_GITHUB)
    steward = StewardRun(exit_code=STEWARD_REFUSED, real=subprocess.run)
    monkeypatch.setattr(target=subprocess, name="run", value=steward)
    wrapper = load_wrapper(monkeypatch=monkeypatch)

    assert run_main(wrapper=wrapper, argv=argv) == STEWARD_REFUSED, "the steward's exit code passes through"
    assert len(steward.calls) == 1, f"the steward ran {len(steward.calls)} times"
    command, kwargs = steward.calls[0]
    assert command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX), command
    assert command[2:] == [STEWARD_STDIN_OPTION, steward_verb, *steward_args]
    assert fx.FIXTURE_TOKEN not in " ".join(command), "the token never reaches argv"
    assert str(kwargs.get(KWARG_INPUT, "")).startswith(fx.FIXTURE_TOKEN), "the file's token goes on standard input"
    assert KWARG_ENV not in kwargs, "nothing passes through the environment"

    steward.calls.clear()
    _write_delivery_config(root=tmp_path, host=HOST_GITLAB)
    assert run_main(wrapper=wrapper, argv=argv) == wrapper.EXIT_DELIVERY_ELSEWHERE
    assert steward.calls == [], "a host that is not the queue's never runs the steward"
    assert host.requests == [], "a delivery verb sends no API request of its own"


def test_the_other_verbs_read_no_setting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-5 (issue #91 design D9): ``get-issue 1`` through ``main``, beside a ``config/framework.json`` that the
    settings accessor refuses (``delivery.host`` is ``bitbucket``), exits 0 and sends its one request: a verb other
    than the delivery verbs reads no setting."""
    issue_1 = fx.StaticRouteSpec(method=fx.METHOD_GET, url=ISSUE_1_PATH, replies=(fx.Reply(body=fx.ISSUE_5),))
    project = fx.Project(files=((FRAMEWORK_CONFIG, REFUSED_FRAMEWORK_SETTINGS),))
    host = fx.enter_project(project=project, root=tmp_path, monkeypatch=monkeypatch, routes=(issue_1,))

    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=GET_ISSUE_1)

    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_OK, f"exit {exit_code}; stderr {captured.err!r}"
    sent = [(request.method, request.path) for request in host.requests]
    assert sent == [(fx.METHOD_GET, ISSUE_1_PATH)], f"the requests sent: {sent}"
    host.assert_every_request_routed()


def test_the_script_runs_by_path(tmp_path: Path) -> None:
    """UB-1.3: run as ``python <scripts dir>/github_wrapper.py get-issue 1`` from an empty directory, the script finds
    its package beside it and reaches the credential refusal: exit 2, the credential file named on standard error."""
    completed = subprocess.run(
        args=[sys.executable, str(ENTRY_SCRIPT), *GET_ISSUE_1],
        cwd=tmp_path,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=SCRIPT_TIMEOUT_SECONDS,
        check=False,
    )
    assert completed.returncode == fx.EXIT_REFUSED, (
        f"exit {completed.returncode}; stdout {completed.stdout!r}; stderr {completed.stderr!r}"
    )
    assert str(fx.CREDENTIALS_FILE) in completed.stderr, (
        f"standard error does not name {fx.CREDENTIALS_FILE}: {completed.stderr!r}"
    )
    assert completed.stdout == ""


def test_the_credential_comes_only_from_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-2.1: without ``credentials/github-pat.txt`` the wrapper exits 2 and sends nothing; with it the request carries
    ``Bearer`` and the file's token; no file of the wrapper reads the environment and no option takes a token."""
    issue_1 = fx.StaticRouteSpec(method=fx.METHOD_GET, url=ISSUE_1_PATH, replies=(fx.Reply(body=fx.ISSUE_5),))
    wrapper = load_wrapper(monkeypatch=monkeypatch)

    without = fx.enter_project(
        project=fx.NO_CREDENTIAL, root=tmp_path / "without", monkeypatch=monkeypatch, routes=(issue_1,)
    )
    assert run_main(wrapper=wrapper, argv=GET_ISSUE_1) == fx.EXIT_REFUSED
    assert without.requests == [], "a request was sent without the credential file"

    host = fx.enter_project(project=fx.PROJECT, root=tmp_path / "with", monkeypatch=monkeypatch, routes=(issue_1,))
    assert run_main(wrapper=wrapper, argv=GET_ISSUE_1) == fx.EXIT_OK, capsys.readouterr().err
    sent = [request.header(name=fx.HEADER_AUTHORIZATION) for request in host.requests]
    assert sent == [f"Bearer {fx.FIXTURE_TOKEN}"]

    sources = [ENTRY_SCRIPT, *sorted(PACKAGE_DIR.rglob(PYTHON_GLOB))]
    reading = [str(path) for path in sources if ENVIRONMENT_READ.search(path.read_text(encoding="utf-8"))]
    assert reading == [], f"these files read the process environment: {reading}"

    build_parser = getattr(wrapper, "_build_parser", None)
    assert callable(build_parser), f"{ENTRY_SCRIPT} defines no _build_parser (design D6)"
    token_options = [
        f"{prog} {option}"
        for prog, option in _option_strings(parser=build_parser())
        if TOKEN_OPTION_WORD in option.lower()
    ]
    assert token_options == [], f"options that take a token: {token_options}"


def test_the_module_loads_without_credential_or_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """UB-3.2: loaded by path in a directory with neither credentials nor ``.git``, the fake host installed, the module
    raises nothing, sends nothing, sets up no logging, and exposes ``steward_delegate`` and
    ``EXIT_DELIVERY_ELSEWHERE``."""
    host = fx.enter_project(project=fx.Project(credential=None, config=None), root=tmp_path, monkeypatch=monkeypatch)
    configured: List[Dict[str, Any]] = []

    def record_configuration(**kwargs: Any) -> None:
        configured.append(kwargs)

    monkeypatch.setattr(target=logging, name="basicConfig", value=record_configuration)
    handlers = list(logging.getLogger().handlers)

    wrapper = load_wrapper(monkeypatch=monkeypatch)

    assert host.requests == [], "loading the module sent a request"
    assert configured == [], "loading the module set up logging"
    assert list(logging.getLogger().handlers) == handlers, "loading the module added a root log handler"
    assert list(inspect.signature(wrapper.steward_delegate).parameters) == STEWARD_DELEGATE_PARAMETERS
    assert isinstance(wrapper.EXIT_DELIVERY_ELSEWHERE, int)


# AC-4.1: what design D7's usage lines give the entry script's docstring for the operation call.
USAGE_CALL_TEXTS = (
    "call issues/get",
    "--path",
    "--query",
    "-f/--raw-field",
    "-F/--field",
    "JSON array",
    "indented JSON",
    "bytes unchanged",
    "exit 2",
)


def test_the_usage_names_the_operation_call(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.1: the entry script's ``__doc__`` names ``call`` with an operation ID, its options, its print forms and its
    refusal's exit code (design D7)."""
    usage = load_wrapper(monkeypatch=monkeypatch).__doc__
    assert isinstance(usage, str), f"{ENTRY_SCRIPT} has no module docstring"
    missing = [text for text in USAGE_CALL_TEXTS if text not in usage]
    assert missing == [], f"the usage of {ENTRY_SCRIPT} does not name: {missing}"


# AC-5.1: what design D6's usage lines give the entry script's docstring for the raw body input. None of these texts is
# in the docstring before D6's lines, so the test cannot pass on the earlier usage.
USAGE_RAW_BODY_TEXTS = (
    "call markdown/render-raw --input",
    "--input FILE",
    "standard input",
    "repos/upload-release-asset",
    "uploads.github.com",
    "with -f/-F",
)


def test_the_usage_names_the_raw_body_input(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-5.1: the entry script's ``__doc__`` names ``call`` with ``--input FILE``, its standard-input form, the two
    records it sends, the upload host, and its refusal beside ``-f/-F`` (design D6)."""
    usage = load_wrapper(monkeypatch=monkeypatch).__doc__
    assert isinstance(usage, str), f"{ENTRY_SCRIPT} has no module docstring"
    missing = [text for text in USAGE_RAW_BODY_TEXTS if text not in usage]
    assert missing == [], f"the usage of {ENTRY_SCRIPT} does not name: {missing}"


# Issue #72 AC-7: the usage lines of `get-jobs`, `rerun` and `cancel` in the module docstring of the copy at the tag
# v2026.11.10.1, each without the `# ...` comment some of them end with, as the entry script words its own comments.
USAGE_CI_LINES = (
    "python scripts/github_wrapper.py get-jobs <run_id> --failed-only",
    "python scripts/github_wrapper.py get-jobs <run_id> --show-steps",
    "python scripts/github_wrapper.py get-jobs <run_id> --step-status",
    "python scripts/github_wrapper.py get-jobs <run_id> --timing",
    "python scripts/github_wrapper.py get-jobs <run_id> --all-attempts",
    "python scripts/github_wrapper.py rerun <run_id> --failed-only",
    "python scripts/github_wrapper.py cancel <run_id>",
)


def test_the_usage_names_the_ci_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #72 AC-7: the entry script's ``__doc__`` carries the copy's usage lines of ``get-jobs``, ``rerun`` and
    ``cancel``."""
    usage = load_wrapper(monkeypatch=monkeypatch).__doc__
    assert isinstance(usage, str), f"{ENTRY_SCRIPT} has no module docstring"
    missing = [line for line in USAGE_CI_LINES if line not in usage]
    assert missing == [], f"the usage of {ENTRY_SCRIPT} does not carry: {missing}"


# ---------------------------------------------------------------------------------------------------------------------
# Issue #101 design D8: the claimer's defaults, which no golden case can fix, and the parser's refusal of a claimer id
# that no claim can record (AC-1.5, UB-2, UB-6). Every name, description and cap below is this test's own literal.
# ---------------------------------------------------------------------------------------------------------------------

CLAIM_COMMANDS_MODULE = "github_api.commands.claim"
CLAIM_COMMANDS_PATH = PACKAGE_DIR / "commands" / "claim.py"
ERRORS_MODULE = "github_api.errors"
ERRORS_PATH = PACKAGE_DIR / "errors.py"
API_ERROR = "GitHubAPIError"
RESOLVE_CLAIMER = "resolve_claimer"
GETHOSTNAME = "gethostname"

FIXED_HOST = "sff-fixed-host"
RUN_DEFAULT = "unnamed"
CLAIM_LABEL = f"sff-claim-{fx.CLAIM_NUMBER}"
CLAIM_DESCRIPTION = f"host={FIXED_HOST} run={RUN_DEFAULT}"
CLAIM_RECORD = f"Claimed for host {FIXED_HOST}, run {RUN_DEFAULT}; claim label {CLAIM_LABEL}."
FIELD_COLOR = "color"
CLAIM_COLOR_READ = "ededed"  # what the label reads answer; no test here judges the colour a create sends
CLAIM_LABEL_READ = {fx.FIELD_NAME: CLAIM_LABEL, FIELD_COLOR: CLAIM_COLOR_READ, fx.FIELD_DESCRIPTION: CLAIM_DESCRIPTION}
CLAIM_RECORD_ID = 9301

LABELS_PATH = f"{fx.REPOSITORY_PATH}/labels"
CLAIM_LABEL_PATH = f"{LABELS_PATH}/{CLAIM_LABEL}"
ISSUE_LABELS_PATH = f"{fx.ISSUE_5_PATH}/labels"
IN_PROGRESS_PATH = f"{ISSUE_LABELS_PATH}/{fx.LABEL_IN_PROGRESS}"
ASSIGNEES_PATH = f"{fx.ISSUE_5_PATH}/assignees"
COMMENTS_PATH = f"{fx.ISSUE_5_PATH}/comments"

# The caps of a claimer id (design D2): the host's is Linux's HOST_NAME_MAX (gethostname(2)); the run's is what
# GitHub's 100-character label description leaves after `host=`, ` run=` and a host at its cap.
HOST_NAME_MAX = 64
LABEL_DESCRIPTION_MAX = 100
RUN_ID_MAX = LABEL_DESCRIPTION_MAX - len("host=") - len(" run=") - HOST_NAME_MAX

OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
START_SPELLINGS = (("start-issue",), (fx.ISSUE_GROUP, "start"))
RELEASE_SPELLINGS = (("release-issue",), (fx.ISSUE_GROUP, "release"))
ISSUE_ARGUMENT = str(fx.CLAIM_NUMBER)

#: Each kind of claimer id a claim cannot record, with an example: outside `[A-Za-z0-9][A-Za-z0-9._-]*` (a space, an
#: `=`), or one character past the option's cap.
HOSTS_REFUSED = (("outside-the-pattern", "bad host"), ("past-the-cap", "h" * (HOST_NAME_MAX + 1)))
RUNS_REFUSED = (("outside-the-pattern", "bad=run"), ("past-the-cap", "r" * (RUN_ID_MAX + 1)))
#: Each verb's spellings, and each claimer option it takes with the ids that option refuses (design D8's table).
CLAIMER_OPTIONS = (
    (START_SPELLINGS, ((OPTION_HOST, HOSTS_REFUSED), (OPTION_RUN_ID, RUNS_REFUSED))),
    (
        RELEASE_SPELLINGS,
        ((OPTION_HOST, HOSTS_REFUSED), (OPTION_RUN_ID, RUNS_REFUSED), (OPTION_CLAIM_HOST, HOSTS_REFUSED)),
    ),
)


def _spelling_id(words: Tuple[str, ...]) -> str:
    """The test id of a verb's spelling: ``start-issue``, or ``issue/start`` for the nested one."""
    return "/".join(words)


def _refused_id_params() -> List[Any]:
    """One case per spelling, claimer option and refused id: the argv words, the option and the value."""
    return [
        pytest.param(words, option, value, id=f"{_spelling_id(words=words)}/{option}/{kind}")
        for spellings, options in CLAIMER_OPTIONS
        for words in spellings
        for option, refused in options
        for kind, value in refused
    ]


def _defaulted_host_params() -> List[Any]:
    """One case per kind of host name the default cannot record."""
    return [pytest.param(value, id=kind) for kind, value in HOSTS_REFUSED]


def _given_run_params() -> List[Any]:
    """One case per kind of run id a given ``--run-id`` cannot record."""
    return [pytest.param(value, id=kind) for kind, value in RUNS_REFUSED]


def _fix_the_host_name(*, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """Make ``socket.gethostname()`` answer ``name`` until the test ends, so no claimer depends on this machine."""

    def fixed_host_name() -> str:
        return name

    monkeypatch.setattr(target=socket, name=GETHOSTNAME, value=fixed_host_name)


def _claim_commands(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The product's claim commands module, ``github_api.commands.claim`` of the package beside the entry script:
    loading the entry script puts its directory on ``sys.path``, as running it does; a module imported from any other
    directory fails the test."""
    load_wrapper(monkeypatch=monkeypatch)
    module = importlib.import_module(name=CLAIM_COMMANDS_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == CLAIM_COMMANDS_PATH.resolve(), (
        f"{CLAIM_COMMANDS_MODULE} was imported from {loaded_from}, not from {CLAIM_COMMANDS_PATH}"
    )
    return module


def _api_error() -> Any:
    """The product's ``GitHubAPIError``, the class the entry script reports with exit 1: ``github_api.errors`` of the
    package beside the entry script, called after ``_claim_commands`` so that it is the module the claim commands
    raise from; a module imported from any other directory fails the test."""
    module = importlib.import_module(name=ERRORS_MODULE)
    loaded_from = Path(str(module.__file__)).resolve()
    assert loaded_from == ERRORS_PATH.resolve(), f"{ERRORS_MODULE} was imported from {loaded_from}, not {ERRORS_PATH}"
    return getattr(module, API_ERROR)


def _writes(*, host: Any) -> List[Any]:
    """The requests other than ``GET`` the fake host received, in order, in the golden comparison's form."""
    return [fx.NonGetRequest.of(request=request) for request in host.requests if request.method != fx.METHOD_GET]


def _log_messages(*, caplog: pytest.LogCaptureFixture) -> List[str]:
    """Every log record's message, in order."""
    return [record.getMessage() for record in caplog.records]


def _acquire_routes() -> Tuple[Any, ...]:
    """Issue 5 open and unclaimed, read with no claim label, and every write a start sends answered: the claim label's
    create, the claim record comment, the in-progress label and the assignment; the re-reads show the issue claimed
    and the label naming the fixed host and the unnamed run."""
    unclaimed = fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT,))
    claimed = fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT, fx.LABEL_IN_PROGRESS), assignees=(fx.USER_LOGIN,))
    return (
        fx.issue_reads(entries=(unclaimed, claimed)),
        fx.USER_READ,
        fx.StaticRouteSpec(
            method=fx.METHOD_GET, url=CLAIM_LABEL_PATH, replies=(fx.NOT_FOUND, fx.Reply(body=CLAIM_LABEL_READ))
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_POST, url=LABELS_PATH, replies=(fx.Reply(status=fx.CREATED, body=CLAIM_LABEL_READ),)
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_POST,
            url=COMMENTS_PATH,
            replies=(
                fx.Reply(
                    status=fx.CREATED,
                    body=fx.comment_entry(comment_id=CLAIM_RECORD_ID, issue_number=fx.CLAIM_NUMBER, body=CLAIM_RECORD),
                ),
            ),
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_POST,
            url=ISSUE_LABELS_PATH,
            replies=(fx.Reply(body=fx.label_list(names=(fx.LABEL_ENHANCEMENT, fx.LABEL_IN_PROGRESS))),),
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_POST, url=ASSIGNEES_PATH, replies=(fx.Reply(status=fx.CREATED, body=claimed),)
        ),
    )


def _release_routes() -> Tuple[Any, ...]:
    """Issue 5 claimed by the login, its claim label naming the fixed host and the unnamed run, and every write a
    release sends answered: the label's retire, the in-progress label's removal and the login's unassignment."""
    claimed = fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT, fx.LABEL_IN_PROGRESS), assignees=(fx.USER_LOGIN,))
    return (
        fx.StaticRouteSpec(method=fx.METHOD_GET, url=CLAIM_LABEL_PATH, replies=(fx.Reply(body=CLAIM_LABEL_READ),)),
        fx.StaticRouteSpec(method=fx.METHOD_DELETE, url=CLAIM_LABEL_PATH, replies=(fx.Reply(status=fx.NO_CONTENT),)),
        fx.issue_reads(entries=(claimed,)),
        fx.USER_READ,
        fx.StaticRouteSpec(
            method=fx.METHOD_DELETE,
            url=IN_PROGRESS_PATH,
            replies=(fx.Reply(body=fx.label_list(names=(fx.LABEL_ENHANCEMENT,))),),
        ),
        fx.StaticRouteSpec(
            method=fx.METHOD_DELETE,
            url=ASSIGNEES_PATH,
            replies=(fx.Reply(body=fx.claim_entry(labels=(fx.LABEL_ENHANCEMENT,))),),
        ),
    )


def test_the_claimer_defaults_to_the_host_name_and_the_unnamed_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.5, UB-2 (design D2, D8): given neither ``--host`` nor ``--run-id``, ``resolve_claimer`` answers the
    machine's host name, as ``socket.gethostname()`` gives it, and the run ``unnamed``."""
    _fix_the_host_name(monkeypatch=monkeypatch, name=FIXED_HOST)
    claim = _claim_commands(monkeypatch=monkeypatch)
    assert hasattr(claim, RESOLVE_CLAIMER), f"{CLAIM_COMMANDS_PATH} defines no {RESOLVE_CLAIMER} (design D2)"
    claimer = getattr(claim, RESOLVE_CLAIMER)(host=None, run_id=None)
    assert (claimer.host, claimer.run_id) == (FIXED_HOST, RUN_DEFAULT), (
        f"{RESOLVE_CLAIMER}(host=None, run_id=None) answered {claimer!r}"
    )


@pytest.mark.parametrize(argnames="run_id", argvalues=_given_run_params())
def test_the_claimer_refuses_a_given_run_id_no_claim_can_record(run_id: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.5 (design D2): ``resolve_claimer`` given a valid host and a run id outside the claimer pattern or past the
    run cap raises the wrapper's ``GitHubAPIError``, which exits 1, its message naming ``--run-id``. The parser's own
    check refuses such a value first (exit 2), so only a direct call reaches the handler's refusal."""
    claim = _claim_commands(monkeypatch=monkeypatch)
    api_error = _api_error()
    assert hasattr(claim, RESOLVE_CLAIMER), f"{CLAIM_COMMANDS_PATH} defines no {RESOLVE_CLAIMER} (design D2)"
    with pytest.raises(expected_exception=api_error) as raised:
        getattr(claim, RESOLVE_CLAIMER)(host=FIXED_HOST, run_id=run_id)
    assert OPTION_RUN_ID in str(raised.value), f"the refusal does not name {OPTION_RUN_ID}: {raised.value}"


@pytest.mark.parametrize(argnames="host_name", argvalues=_defaulted_host_params())
@pytest.mark.parametrize(argnames="words", argvalues=START_SPELLINGS, ids=_spelling_id)
def test_a_start_refuses_a_defaulted_host_name_no_claim_can_record(
    words: Tuple[str, ...],
    host_name: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.5 (design D2): a machine whose host name is outside the claimer pattern or past the host cap, the start
    given no ``--host``, exits 1 naming ``--host`` and writes nothing; every write a claim sends is routed, so a start
    that claims anyway exits 0."""
    caplog.set_level(level=logging.DEBUG)
    _fix_the_host_name(monkeypatch=monkeypatch, name=host_name)
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch, routes=_acquire_routes())
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=(*words, ISSUE_ARGUMENT))
    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_API_ERROR, f"exit {exit_code}; stdout {captured.out!r}"
    assert captured.out == "", "a refused start printed a verdict"
    assert _writes(host=host) == [], "a refused start wrote"
    messages = _log_messages(caplog=caplog)
    assert any(OPTION_HOST in message for message in messages), f"no log record names {OPTION_HOST}: {messages}"
    host.assert_every_request_routed()


# What a sent request raises when its answer never arrives, outside urllib's ``URLError`` wrapping: the host closed the
# connection before the status line, a status line that is not HTTP's, a reset, a read timeout. Each takes its message
# positionally only. Observed in CI run 52355417121: ``update-issue`` ended in a ``RemoteDisconnected`` traceback.
REMOTE_DISCONNECTED_TEXT = "Remote end closed connection without response"
UNANSWERED_FAILURES = [
    pytest.param(http.client.RemoteDisconnected(REMOTE_DISCONNECTED_TEXT), id="remote-disconnected"),
    pytest.param(http.client.BadStatusLine("garbage"), id="bad-status-line"),
    pytest.param(ConnectionResetError("Connection reset by peer"), id="connection-reset"),
    pytest.param(socket.timeout("timed out"), id="read-timeout"),
]


@pytest.mark.parametrize(argnames="failure", argvalues=UNANSWERED_FAILURES)
def test_a_request_whose_answer_never_arrives_exits_1_with_a_message(
    failure: Exception,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A request that was sent and got no answer exits 1 with one ERROR naming the failure, as an API error does;
    the failure does not leave ``main`` as a traceback, and the request is sent once."""
    caplog.set_level(level=logging.DEBUG)
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch, routes=())

    def never_answers(*, request: Any) -> Any:
        host.requests.append(fx.RecordedRequest.of(request=request))
        raise failure

    monkeypatch.setattr(target=host, name="answer", value=never_answers)
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=GET_ISSUE_1)
    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_API_ERROR, f"exit {exit_code}; stdout {captured.out!r}"
    assert captured.out == "", "a request that got no answer printed a document"
    assert len(host.requests) == 1, f"sent {len(host.requests)} times: a request that got no answer is not resent"
    errors = [record.getMessage() for record in caplog.records if record.levelno == logging.ERROR]
    assert len(errors) == 1, f"one ERROR for the one failure: {errors}"
    assert type(failure).__name__ in errors[0] and str(failure) in errors[0], f"the ERROR names the failure: {errors}"


@pytest.mark.parametrize(argnames="words", argvalues=START_SPELLINGS, ids=_spelling_id)
def test_a_start_given_neither_option_claims_for_the_host_name_and_the_unnamed_run(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-2 (design D8): a start given neither ``--host`` nor ``--run-id`` creates the claim label ``sff-claim-5``
    with the description ``host=<the host name> run=unnamed`` and exits 0."""
    caplog.set_level(level=logging.DEBUG)
    _fix_the_host_name(monkeypatch=monkeypatch, name=FIXED_HOST)
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch, routes=_acquire_routes())
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=(*words, ISSUE_ARGUMENT))
    captured = capsys.readouterr()
    created = [
        request.json() for request in host.requests if request.method == fx.METHOD_POST and request.path == LABELS_PATH
    ]
    assert len(created) == 1, f"{len(created)} claim label creations; requests {host.urls()}"
    assert (created[0].get(fx.FIELD_NAME), created[0].get(fx.FIELD_DESCRIPTION)) == (CLAIM_LABEL, CLAIM_DESCRIPTION), (
        f"the claim label was created as {created[0]!r}"
    )
    assert exit_code == fx.EXIT_OK, f"exit {exit_code}; stdout {captured.out!r}; log {_log_messages(caplog=caplog)}"
    host.assert_every_request_routed()


@pytest.mark.parametrize(argnames="words", argvalues=RELEASE_SPELLINGS, ids=_spelling_id)
def test_a_release_given_neither_option_retires_the_claim_of_the_host_name_and_the_unnamed_run(
    words: Tuple[str, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """UB-2 (design D4, D8): a release given neither ``--host`` nor ``--run-id``, reading a claim label whose
    description is ``host=<the host name> run=unnamed``, retires it, then removes the in-progress label and the
    login's assignment, and exits 0."""
    caplog.set_level(level=logging.DEBUG)
    _fix_the_host_name(monkeypatch=monkeypatch, name=FIXED_HOST)
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch, routes=_release_routes())
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=(*words, ISSUE_ARGUMENT))
    captured = capsys.readouterr()
    assert _writes(host=host) == [
        fx.NonGetRequest(method=fx.METHOD_DELETE, path=CLAIM_LABEL_PATH),
        fx.NonGetRequest(method=fx.METHOD_DELETE, path=IN_PROGRESS_PATH),
        fx.NonGetRequest(method=fx.METHOD_DELETE, path=ASSIGNEES_PATH, body={fx.FIELD_ASSIGNEES: [fx.USER_LOGIN]}),
    ], f"the release's writes, requests {host.urls()}"
    assert exit_code == fx.EXIT_OK, f"exit {exit_code}; stdout {captured.out!r}; log {_log_messages(caplog=caplog)}"
    host.assert_every_request_routed()


@pytest.mark.parametrize(argnames=("words", "option", "value"), argvalues=_refused_id_params())
def test_a_claimer_id_no_claim_can_record_is_a_usage_error(
    words: Tuple[str, ...],
    option: str,
    value: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-1.5, UB-6 (design D2, D8): a ``--host``, ``--run-id`` or ``--claim-host`` value outside the claimer pattern
    or past its option's cap, flat or nested, exits 2 with ``argument <option>:`` on standard error and sends no
    request."""
    host = fx.enter_project(project=fx.PROJECT, root=tmp_path, monkeypatch=monkeypatch)
    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=(*words, ISSUE_ARGUMENT, option, value))
    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_REFUSED, f"exit {exit_code}; stderr {captured.err!r}"
    assert f"argument {option}:" in captured.err, f"standard error does not name {option}: {captured.err!r}"
    assert captured.out == ""
    sent = [f"{request.method} {request.url}" for request in host.requests]
    assert sent == [], f"a usage error sent requests: {sent}"


# ---------------------------------------------------------------------------------------------------------------------
# Issue #182: the framework root (AC-2.1, AC-2.2, AC-3.1, AC-4.2; design D1, D3, D7, D8)
# ---------------------------------------------------------------------------------------------------------------------


def _issue_1_route() -> Any:
    """``get-issue 1`` answered, so a run that sends it is recorded here rather than failed by the fake host."""
    return fx.StaticRouteSpec(method=fx.METHOD_GET, url=ISSUE_1_PATH, replies=(fx.Reply(body=fx.ISSUE_5),))


def test_a_configured_target_reads_the_credential_under_the_framework_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.1 (design D7, D8): from a target whose root record names a usable framework root that holds no
    ``credentials/github-pat.txt``, ``get-issue 1`` exits 2, sends nothing, and its refusal names
    ``<root>/credentials/github-pat.txt``, although the target holds a token file of its own."""
    caplog.set_level(level=logging.DEBUG)
    host, framework, _ = enter_configured_target(
        base=tmp_path,
        target_files=fx.PROJECT,
        root_files=EMPTY_ROOT,
        monkeypatch=monkeypatch,
        routes=(_issue_1_route(),),
    )

    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=GET_ISSUE_1)

    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_REFUSED, (
        f"exit {exit_code}: the target's {fx.CREDENTIALS_FILE} was read, not the framework root's; "
        f"requests {host.urls()}"
    )
    assert host.requests == [], f"a request was sent without the framework root's credential: {host.urls()}"
    credential = framework / fx.CREDENTIALS_FILE
    logged = logged_text(caplog=caplog, stderr=captured.err)
    assert names_path(text=logged, path=credential), f"the refusal does not name {credential}: {logged!r}"


def test_a_configured_target_sends_the_roots_token_to_the_targets_origin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.1, AC-2.2 (design D7): from a configured target holding no credentials file, ``get-issue 1``
    sends the framework root's token to the repository of the target's ``origin``, and exits 0; the root's own
    ``.git/config`` names a GitLab origin, which the wrapper would refuse."""
    caplog.set_level(level=logging.DEBUG)
    host, _, _ = enter_configured_target(
        base=tmp_path,
        target_files=fx.NO_CREDENTIAL,
        root_files=fx.FOREIGN_ORIGIN,
        monkeypatch=monkeypatch,
        routes=(_issue_1_route(),),
    )

    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=GET_ISSUE_1)

    captured = capsys.readouterr()
    logged = logged_text(caplog=caplog, stderr=captured.err)
    assert exit_code == fx.EXIT_OK, f"exit {exit_code}: the framework root's token was not read; log {logged!r}"
    sent = [(request.method, request.path, request.header(name=fx.HEADER_AUTHORIZATION)) for request in host.requests]
    assert sent == [(fx.METHOD_GET, ISSUE_1_PATH, f"Bearer {fx.FIXTURE_TOKEN}")], f"the requests sent: {sent}"
    host.assert_every_request_routed()


def test_a_target_whose_framework_root_is_missing_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes ``get-issue 1`` exit 2 and
    send nothing, and the refusal names the record and that directory."""
    caplog.set_level(level=logging.DEBUG)
    target = tmp_path / TARGET_NAME
    missing = tmp_path / MISSING_ROOT_NAME
    host = fx.enter_project(project=fx.PROJECT, root=target, monkeypatch=monkeypatch, routes=(_issue_1_route(),))
    record = write_root_record(target=target, value=missing.as_posix())

    exit_code = run_main(wrapper=load_wrapper(monkeypatch=monkeypatch), argv=GET_ISSUE_1)

    captured = capsys.readouterr()
    assert exit_code == fx.EXIT_REFUSED, f"exit {exit_code}: the root record was not read; requests {host.urls()}"
    assert host.requests == [], f"a target whose framework root is missing sent requests: {host.urls()}"
    logged = logged_text(caplog=caplog, stderr=captured.err)
    assert names_path(text=logged, path=record), f"the refusal does not name the record {record}: {logged!r}"
    assert names_path(text=logged, path=missing), f"the refusal does not name the directory {missing}: {logged!r}"
    assert not missing.exists(), f"the refusal created {missing}"


def test_main_resolves_the_framework_root_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 AC-4.2 (design D3): from a configured target, ``main`` calls the settings accessor's
    ``framework_roots`` once, and the run sends its one request."""
    host, _, _ = enter_configured_target(
        base=tmp_path,
        target_files=fx.NO_CREDENTIAL,
        root_files=fx.FOREIGN_ORIGIN,
        monkeypatch=monkeypatch,
        routes=(_issue_1_route(),),
    )
    roots_calls: List[Dict[str, Any]] = []

    exit_code = run_main(
        wrapper=load_wrapper(monkeypatch=monkeypatch),
        argv=GET_ISSUE_1,
        monkeypatch=monkeypatch,
        roots_calls=roots_calls,
    )

    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"
    assert exit_code == fx.EXIT_OK, f"exit {exit_code}; stderr {capsys.readouterr().err!r}"
    assert [request.path for request in host.requests] == [ISSUE_1_PATH], host.urls()
