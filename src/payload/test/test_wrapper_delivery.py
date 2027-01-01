"""Tests for the git wrapper's delivery verbs: `enqueue-pr`, `dequeue-pr`, `queue-status`.

Installed from ``src/payload/test/test_wrapper_delivery.py`` to ``test/test_wrapper_delivery.py``, next to
``scripts/github_wrapper.py`` and/or ``scripts/gitlab_wrapper.py``. The verbs DELEGATE to
``scripts/merge_steward.py`` (``steward_delegate``); what is pinned is the contract the steward and the
no-environment-vars rule rely on: the wrapper's token travels on stdin and never in argv, the steward's exit code
passes through unchanged, and a host that is not the queue's (a read-only archive or mirror) refuses.

The queue's host is the setting ``delivery.host``, which each wrapper reads through the settings accessor
``scripts/framework_settings.py`` beside it. The first two rows write the old ``config/delivery.json``, which the
accessor still reads while ``config/framework.json`` is absent; the same rows run on ``config/framework.json``, with an
old file naming the other host beside it that the project file overrides. An unset host is github. A settings error
refuses the verb with the wrapper's configuration-error exit (GitHub 2, GitLab 1): logged, never raised, and the
steward is not run.

The ``dequeue-pr`` rows (issue #187 design D5) run each wrapper's ``main(argv=...)`` in a project holding the token file
and the settings it reads before the hand-off: ``dequeue-pr 77 --reason-file <path>`` reaches the steward as
``dequeue 77 --reason-file <path>``, the steward reading the file, so the reason's text never crosses a shell; a GitHub
``dequeue-pr`` given neither ``--reason`` nor ``--reason-file`` is a usage error, and GitLab hands any argv unchanged.

Issue #182's rows (its AC-2.1, AC-2.2, AC-3.1 and AC-4.2; its design D1, D3, D7 and D8) run each wrapper's ``main`` in a
target whose ``.git`` holds the root record in the ``json.dumps`` form of that design's D1 (``write_root_record``),
naming a framework root beside it (``enter_configured_target``): the steward run is ``<root>/scripts/merge_steward.py``
with the target as its working directory, the queue's host is the root's ``delivery.host``, a record naming a missing
directory refuses the verb (GitHub 2, GitLab 1) naming the record and that directory, and ``run_main`` given
``roots_calls`` counts ``main``'s calls of ``framework_settings.framework_roots`` (``count_framework_roots``).

Run: ``python scripts/run_tests.py test/test_wrapper_delivery.py`` (no network; the steward is not executed).
"""

from __future__ import annotations

import importlib.util
import json
import logging
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
WRAPPERS = [p for p in (ROOT / "scripts" / "github_wrapper.py", ROOT / "scripts" / "gitlab_wrapper.py") if p.is_file()]
TOKEN = "wrapper-token-for-the-test"  # pragma: allowlist secret

# The settings the delivery verbs read (issue #91 design D9). Each file is named as a settings message names it:
# POSIX-style, relative to the project root.
FRAMEWORK_FILE = Path("config") / "framework.json"
DELIVERY_FILE = Path("config") / "delivery.json"
FRAMEWORK_FILE_NAME = "config/framework.json"
DELIVERY_FILE_NAME = "config/delivery.json"
NAMESPACE_DELIVERY = "delivery"
FIELD_MERGE = "merge"
FIELD_HOST = "host"
KEY_DELIVERY_HOST = "delivery.host"
MERGE_STEWARD = "steward"
HOST_GITHUB = "github"
HOST_GITLAB = "gitlab"
HOST_REFUSED = "bitbucket"  # not one of the values `delivery.host` allows ("", github, gitlab)
NOT_JSON = "{not json"
DELIVERY_VERB = "enqueue-pr"
DELIVERY_ARGS = ("77",)
STEWARD_EXIT = 4  # the steward's "refused, the reason printed"; any code the wrapper must pass through unchanged
SETTINGS_ERROR_EXIT = {HOST_GITHUB: 2, HOST_GITLAB: 1}  # each wrapper's configuration-error exit (AC-7.2)
SEEN_COMMAND = "command"
KWARG_INPUT = "input"
KWARG_ENV = "env"
STEWARD_SCRIPT_SUFFIX = "scripts/merge_steward.py"
STEWARD_STDIN_OPTION = "--token-stdin"

# The `dequeue-pr` rows (issue #187 design D5, AC-2.1, AC-2.5): the verb, the steward's verb, the reason options, and a
# reason file whose text holds `"`, `'`, a backtick and `$`, which no shell may reach.
DEQUEUE_VERB = "dequeue-pr"
STEWARD_DEQUEUE = "dequeue"
PR_NUMBER = "77"
REASON_OPTION = "--reason"
REASON_FILE_OPTION = "--reason-file"
REASON_FILE = Path("dequeue-reason.txt")
REASON_TEXT = 'superseded by "#78": it\'s `done`, $HOME kept'
USAGE_EXIT = 2  # argparse's usage-error exit
# What `main` reads before it hands a delivery verb to the steward. Every name is an `sff-test-*` one, which the
# test-marker guard of either wrapper serves.
TOKEN_FILES = {HOST_GITHUB: Path("credentials") / "github-pat.txt", HOST_GITLAB: Path("credentials") / "gitlab-pat.txt"}
GIT_CONFIG_FILE = Path(".git") / "config"
GITHUB_ORIGIN = "https://github.com/example/sff-test-delivery.git"
GIT_CONFIG_TEXT = f'[remote "origin"]\n\turl = {GITHUB_ORIGIN}\n'
NAMESPACE_GITLAB = "gitlab"
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
GITLAB_HOSTNAME = "gitlab.example.invalid"
GITLAB_PROJECT_ID = "example/sff-test-delivery"

# Issue #182 (design D1, D3, D7): the root record in a checkout's git directory, which no `commondir` file points
# elsewhere, so it is the git common directory; its one member; the directories each row builds under `tmp_path`; the
# steward script under the framework root; and each wrapper's refusal exit for a root record that names no usable root.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
RECORD_ENCODING = "utf-8"
TARGET_NAME = "target"
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
STEWARD_SCRIPT_PATH = Path("scripts") / "merge_steward.py"
STEWARD_ENQUEUE = "enqueue"
KWARG_CWD = "cwd"
ROOT_REFUSED_EXIT = {HOST_GITHUB: 2, HOST_GITLAB: 1}  # GitHubAPIError's EXIT_REFUSED, GitLabAPIError's EXIT_API_ERROR
#: The settings accessor each wrapper imports, and the resolver every listed script calls once (design D3).
ACCESSOR_ATTRIBUTE = "framework_settings"
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the settings accessor has no framework_roots (issue #182, design D3)"

#: The delivery verbs, their arguments and the steward verb each one runs.
DELIVERY_VERB_CASES = [
    pytest.param("enqueue-pr", ["77"], "enqueue", id="enqueue-pr"),
    pytest.param("dequeue-pr", ["77", "--reason", "x"], "dequeue", id="dequeue-pr"),
    pytest.param("queue-status", [], "status", id="queue-status"),
    pytest.param("wait-landed", ["77", "--timeout-seconds", "540"], "wait-landed", id="wait-landed"),
    pytest.param("check-handoff", ["412"], "check-handoff", id="check-handoff"),
    pytest.param("check-landed", ["77", "78"], "check-landed", id="check-landed"),
]

#: A settings error the delivery verbs meet: the file written, its text, and what the log must name besides the verb.
SETTINGS_ERROR_CASES = [
    pytest.param(
        FRAMEWORK_FILE,
        json.dumps({NAMESPACE_DELIVERY: {FIELD_HOST: HOST_REFUSED}}),
        (FRAMEWORK_FILE_NAME, KEY_DELIVERY_HOST),
        id="framework-json-refused-host",
    ),
    pytest.param(DELIVERY_FILE, NOT_JSON, (DELIVERY_FILE_NAME,), id="delivery-json-not-json"),
]


def load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"wrapper_under_test_{path.stem}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_of(path: Path) -> str:
    return "github" if path.stem.startswith("github") else "gitlab"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    return tmp_path


def capture(monkeypatch: pytest.MonkeyPatch, code: int) -> Dict[str, Any]:
    """Fake ``subprocess.run`` for the steward's command only, the one whose second word ends with
    ``scripts/merge_steward.py``: record it and its keyword arguments in the returned dict and answer ``code``. Every
    other command (the git a wrapper runs to find its clone) goes to the saved real ``subprocess.run``."""
    seen: Dict[str, Any] = {}
    real_run = subprocess.run

    def fake_run(*args: Any, **kwargs: Any) -> Any:
        given = args[0] if args else kwargs.get("args", ())
        command = [str(word) for word in given]
        if len(command) < 2 or not command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX):
            return real_run(*args, **kwargs)
        seen["command"] = command
        seen.update(kwargs)
        return subprocess.CompletedProcess(args=command, returncode=code)

    monkeypatch.setattr(subprocess, "run", fake_run)
    return seen


@pytest.mark.parametrize("path", WRAPPERS, ids=lambda p: p.stem)
@pytest.mark.parametrize(
    ("verb", "args", "steward_verb"),
    [
        ("enqueue-pr", ["77"], "enqueue"),
        ("dequeue-pr", ["77", "--reason", "x"], "dequeue"),
        ("queue-status", [], "status"),
        ("wait-landed", ["77", "--timeout-seconds", "540"], "wait-landed"),
        ("check-handoff", ["412"], "check-handoff"),
        ("check-landed", ["77", "78"], "check-landed"),
    ],
)
def test_a_delivery_verb_runs_the_steward_with_the_token_on_stdin(
    path: Path, verb: str, args: List[str], steward_verb: str, project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wrapper = load(path)
    (project / "config" / "delivery.json").write_text(json.dumps({"merge": "steward", "host": host_of(path)}))
    seen = capture(monkeypatch, 4)
    assert wrapper.steward_delegate(verb, args, TOKEN, host_of(path)) == 4, "the steward's exit code passes through"
    command = seen["command"]
    assert command[1].replace("\\", "/").endswith("scripts/merge_steward.py")
    assert command[2:] == ["--token-stdin", steward_verb, *args]
    assert TOKEN not in " ".join(command), "the token never reaches argv"
    assert str(seen.get("input", "")).startswith(TOKEN)
    assert "env" not in seen, "nothing passes through the environment"


@pytest.mark.parametrize("path", WRAPPERS, ids=lambda p: p.stem)
def test_a_host_that_is_not_the_queues_refuses(path: Path, project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    wrapper = load(path)
    other = "gitlab" if host_of(path) == "github" else "github"
    (project / "config" / "delivery.json").write_text(json.dumps({"merge": "steward", "host": other}))
    seen = capture(monkeypatch, 0)
    assert wrapper.steward_delegate("enqueue-pr", ["77"], TOKEN, host_of(path)) == wrapper.EXIT_DELIVERY_ELSEWHERE
    assert seen == {}, "a read-only archive host never runs the steward"


def wrapper_id(path: Path) -> str:
    """A wrapper's test id: its file's stem."""
    return path.stem


def other_host(*, host: str) -> str:
    """The forge that is not ``host``."""
    return HOST_GITLAB if host == HOST_GITHUB else HOST_GITHUB


def write_text(*, root: Path, relative: Path, text: str) -> None:
    """Write ``text`` as UTF-8 to ``root / relative``, creating its directory."""
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(data=text, encoding="utf-8")


def write_framework_host(*, root: Path, host: Optional[str], old_host: str) -> None:
    """``config/framework.json`` holding ``delivery.merge`` ``steward`` and, unless ``host`` is ``None``,
    ``delivery.host`` ``host``; beside it an old ``config/delivery.json`` naming ``old_host``. Legacy mode holds only
    while the project file is absent (design D3), so the old file is never read, and a reader that still opens it
    answers ``old_host``."""
    delivery: Dict[str, str] = {FIELD_MERGE: MERGE_STEWARD}
    if host is not None:
        delivery[FIELD_HOST] = host
    write_text(root=root, relative=FRAMEWORK_FILE, text=json.dumps({NAMESPACE_DELIVERY: delivery}))
    write_text(root=root, relative=DELIVERY_FILE, text=json.dumps({FIELD_MERGE: MERGE_STEWARD, FIELD_HOST: old_host}))


def log_text(*, caplog: pytest.LogCaptureFixture) -> str:
    """Every log record's message, one per line."""
    return "\n".join(record.getMessage() for record in caplog.records)


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
@pytest.mark.parametrize(argnames=("verb", "args", "steward_verb"), argvalues=DELIVERY_VERB_CASES)
def test_a_delivery_verb_runs_the_steward_on_the_framework_json_host(
    path: Path, verb: str, args: List[str], steward_verb: str, project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-7.2, UB-5: with ``delivery.host`` in ``config/framework.json`` naming this wrapper's host, and an old
    ``config/delivery.json`` naming the other one beside it, the verb runs the steward with the token on standard input
    only, and the steward's exit code passes through."""
    wrapper = load(path=path)
    host = host_of(path=path)
    write_framework_host(root=project, host=host, old_host=other_host(host=host))
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = wrapper.steward_delegate(verb=verb, args=args, token=TOKEN, host=host)

    assert code == STEWARD_EXIT, f"exit {code}: the steward did not run, or its exit code did not pass through"
    command = seen[SEEN_COMMAND]
    assert command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX), command
    assert command[2:] == [STEWARD_STDIN_OPTION, steward_verb, *args]
    assert TOKEN not in " ".join(command), "the token never reaches argv"
    assert str(seen.get(KWARG_INPUT, "")).startswith(TOKEN), "the token goes on standard input"
    assert KWARG_ENV not in seen, "nothing passes through the environment"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_a_framework_json_host_that_is_not_the_queues_refuses(
    path: Path, project: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-7.2, UB-5: with ``delivery.host`` in ``config/framework.json`` naming the other host, and an old
    ``config/delivery.json`` naming this wrapper's host beside it, the verb refuses with ``EXIT_DELIVERY_ELSEWHERE``,
    runs no steward, and the refusal names ``delivery.host``."""
    caplog.set_level(level=logging.DEBUG)
    wrapper = load(path=path)
    host = host_of(path=path)
    write_framework_host(root=project, host=other_host(host=host), old_host=host)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = wrapper.steward_delegate(verb=DELIVERY_VERB, args=list(DELIVERY_ARGS), token=TOKEN, host=host)

    assert code == wrapper.EXIT_DELIVERY_ELSEWHERE, f"exit {code}; the steward ran with {seen.get(SEEN_COMMAND)}"
    assert seen == {}, "a host that is not the queue's never runs the steward"
    logged = log_text(caplog=caplog)
    assert KEY_DELIVERY_HOST in logged, f"the refusal does not name {KEY_DELIVERY_HOST}: {logged!r}"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
@pytest.mark.parametrize(argnames="framework_json", argvalues=[False, True], ids=["no-file", "framework-json-no-host"])
def test_an_unset_host_is_github(
    path: Path, framework_json: bool, project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """UB-1, AC-7.2: with no settings file, and with a ``config/framework.json`` that sets no ``delivery.host`` beside
    an old ``config/delivery.json`` naming gitlab, the queue's host is github: the GitHub wrapper runs the steward, and
    the GitLab wrapper refuses with ``EXIT_DELIVERY_ELSEWHERE`` and runs nothing, as today."""
    wrapper = load(path=path)
    host = host_of(path=path)
    if framework_json:
        write_framework_host(root=project, host=None, old_host=HOST_GITLAB)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = wrapper.steward_delegate(verb=DELIVERY_VERB, args=list(DELIVERY_ARGS), token=TOKEN, host=host)

    if host == HOST_GITHUB:
        assert code == STEWARD_EXIT, f"exit {code}: an unset host is github, so the GitHub wrapper runs the steward"
        assert SEEN_COMMAND in seen, "the steward never ran"
    else:
        assert code == wrapper.EXIT_DELIVERY_ELSEWHERE, f"exit {code}; the steward ran with {seen.get(SEEN_COMMAND)}"
        assert seen == {}, "an unset host is github, so the GitLab wrapper never runs the steward"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
@pytest.mark.parametrize(argnames=("relative", "text", "named"), argvalues=SETTINGS_ERROR_CASES)
def test_a_settings_error_refuses_the_delivery_verb_cleanly(
    path: Path,
    relative: Path,
    text: str,
    named: Tuple[str, ...],
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-7.2, UB-5: a settings error, either ``delivery.host`` ``bitbucket`` in ``config/framework.json`` or, with no
    project file, a ``config/delivery.json`` that is not JSON (today a ``JSONDecodeError``), makes ``steward_delegate``
    return the wrapper's configuration-error exit, 2 for GitHub and 1 for GitLab. It raises nothing and runs no
    steward, and the log names the verb and what was refused, with no traceback."""
    caplog.set_level(level=logging.DEBUG)
    wrapper = load(path=path)
    host = host_of(path=path)
    write_text(root=project, relative=relative, text=text)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    try:
        code = wrapper.steward_delegate(verb=DELIVERY_VERB, args=list(DELIVERY_ARGS), token=TOKEN, host=host)
    except Exception as exc:  # the row's assertion: a settings error never leaves the delivery verb as an exception
        pytest.fail(reason=f"steward_delegate raised {type(exc).__name__}: {exc}")

    assert code == SETTINGS_ERROR_EXIT[host], f"exit {code}; the steward ran with {seen.get(SEEN_COMMAND)}"
    assert seen == {}, "a settings error never runs the steward"
    logged = log_text(caplog=caplog)
    missing = [name for name in (DELIVERY_VERB, *named) if name not in logged]
    assert missing == [], f"the log does not name {missing}: {logged!r}"
    tracebacks = [record.getMessage() for record in caplog.records if record.exc_info is not None]
    assert tracebacks == [], f"records logged with a traceback: {tracebacks}"


def count_framework_roots(*, wrapper: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]) -> None:
    """Wrap the ``framework_roots`` of the settings accessor ``wrapper`` imports in a counting stand-in for the rest of
    the test: each call's keyword arguments are appended to ``calls`` and the real function answers (issue #182,
    AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails on that assertion
    and is never patched."""
    accessor = getattr(wrapper, ACCESSOR_ATTRIBUTE, None)
    assert isinstance(accessor, ModuleType), f"{wrapper.__file__} imports no {ACCESSOR_ATTRIBUTE}"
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
) -> Any:
    """``wrapper.main(argv=argv)``'s exit code: its return value, or the code of the ``SystemExit`` an argparse usage
    error raises. Given ``roots_calls``, the accessor's ``framework_roots`` is first wrapped through ``monkeypatch`` in
    the counting stand-in of ``count_framework_roots``, which appends each call to that list."""
    if roots_calls is not None:
        assert monkeypatch is not None, "counting framework_roots needs the test's monkeypatch"
        count_framework_roots(wrapper=wrapper, monkeypatch=monkeypatch, calls=roots_calls)
    try:
        return wrapper.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def enter_wrapper_project(*, root: Path, host: str, delivery_host: Optional[str] = None) -> None:
    """What the wrapper of ``host`` reads in ``main`` before it hands a delivery verb to the steward, written under
    ``root``: its token file, and ``config/framework.json`` naming ``delivery_host`` (``None``: ``host``) as
    ``delivery.host``; for GitHub a ``.git/config`` whose ``origin`` names a GitHub repository, for GitLab the
    ``gitlab.hostname`` and ``gitlab.project_id`` settings."""
    queue_host = host if delivery_host is None else delivery_host
    settings: Dict[str, Any] = {NAMESPACE_DELIVERY: {FIELD_MERGE: MERGE_STEWARD, FIELD_HOST: queue_host}}
    if host == HOST_GITHUB:
        write_text(root=root, relative=GIT_CONFIG_FILE, text=GIT_CONFIG_TEXT)
    else:
        settings[NAMESPACE_GITLAB] = {FIELD_HOSTNAME: GITLAB_HOSTNAME, FIELD_PROJECT_ID: GITLAB_PROJECT_ID}
    write_text(root=root, relative=FRAMEWORK_FILE, text=json.dumps(settings))
    write_text(root=root, relative=TOKEN_FILES[host], text=TOKEN)


def write_root_record(*, target: Path, value: str) -> Path:
    """The root record of issue #182's design D1 in ``target``'s ``.git``, holding ``value`` in the ``json.dumps``
    form of that design's D1, as its D2 has the tests write it: the record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_bytes(data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=RECORD_ENCODING))
    return record


def enter_configured_target(
    *, base: Path, host: str, target_delivery_host: str, monkeypatch: pytest.MonkeyPatch
) -> Tuple[Path, Path]:
    """``base/framework-root`` holding what the ``host`` wrapper reads before the hand-off (``enter_wrapper_project``),
    ``delivery.host`` ``host``; ``base/target`` holding the same with ``delivery.host`` ``target_delivery_host`` and a
    root record naming the framework root, made the working directory: the target and the framework root."""
    framework = base / FRAMEWORK_ROOT_NAME
    enter_wrapper_project(root=framework, host=host)
    target = base / TARGET_NAME
    enter_wrapper_project(root=target, host=host, delivery_host=target_delivery_host)
    write_root_record(target=target, value=framework.as_posix())
    monkeypatch.chdir(target)
    return target, framework


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message or an argument may name ``path``: as given and resolved, each in the platform's
    and the ``/`` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(*, text: str, path: Path) -> bool:
    """Whether ``text`` names ``path`` in one of its ``path_texts``."""
    return any(form in text for form in path_texts(path=path))


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_dequeue_pr_hands_the_steward_its_reason_file(
    path: Path, project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.1: ``dequeue-pr 77 --reason-file <path>`` through ``main`` hands the steward ``dequeue 77 --reason-file
    <path>``, the path as given and the file's text nowhere in argv, and returns the steward's exit code. GitHub parses
    it in ``dequeue-pr``'s group of ``--reason`` and ``--reason-file``; GitLab hands its argv after the verb unchanged,
    as it hands every delivery verb's."""
    wrapper = load(path=path)
    host = host_of(path=path)
    enter_wrapper_project(root=project, host=host)
    write_text(root=project, relative=REASON_FILE, text=REASON_TEXT)
    reason_path = str(project / REASON_FILE)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = run_main(wrapper=wrapper, argv=[DEQUEUE_VERB, PR_NUMBER, REASON_FILE_OPTION, reason_path])

    assert code == STEWARD_EXIT, f"exit {code}: the {host} wrapper did not hand {REASON_FILE_OPTION} to the steward"
    command = seen.get(SEEN_COMMAND)
    assert command is not None, "the steward never ran"
    assert command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX), command
    assert command[2:] == [STEWARD_STDIN_OPTION, STEWARD_DEQUEUE, PR_NUMBER, REASON_FILE_OPTION, reason_path]
    assert REASON_TEXT not in " ".join(command), "the file's text never reaches the steward's argv"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_dequeue_pr_given_neither_reason_option(
    path: Path, project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5: ``dequeue-pr 77`` with neither ``--reason`` nor ``--reason-file``. GitHub requires one of them:
    argparse's usage error exits 2 naming ``--reason`` on standard error, and the steward is not run. GitLab parses no
    delivery verb: it hands the steward ``dequeue 77`` unchanged, whose own parser gives the reason its default, and
    returns the steward's exit code."""
    wrapper = load(path=path)
    host = host_of(path=path)
    enter_wrapper_project(root=project, host=host)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = run_main(wrapper=wrapper, argv=[DEQUEUE_VERB, PR_NUMBER])

    if host == HOST_GITHUB:
        assert code == USAGE_EXIT, f"exit {code}; the steward ran with {seen.get(SEEN_COMMAND)}"
        assert seen == {}, "a dequeue-pr given no reason option never runs the steward"
        stderr = capsys.readouterr().err
        assert REASON_OPTION in stderr, f"the usage error does not name {REASON_OPTION}: {stderr!r}"
    else:
        assert code == STEWARD_EXIT, f"exit {code}: the GitLab wrapper did not hand dequeue-pr to the steward"
        command = seen.get(SEEN_COMMAND)
        assert command is not None, "the steward never ran"
        unparsed = [STEWARD_STDIN_OPTION, STEWARD_DEQUEUE, PR_NUMBER]
        assert command[2:] == unparsed, "the argv after the verb reaches the steward unparsed"


# --- Issue #182: the framework root (AC-2.1, AC-2.2, AC-3.1, AC-4.2; design D1, D3, D7, D8) ------------------------


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_a_configured_target_runs_the_framework_roots_steward(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #182 AC-2.1, AC-2.2 (design D7): from a target whose root record names a usable framework root, a
    delivery verb through ``main`` runs ``<root>/scripts/merge_steward.py`` with the token on standard input and the
    target as the steward's working directory, and returns the steward's exit code."""
    wrapper = load(path=path)
    host = host_of(path=path)
    target, framework = enter_configured_target(
        base=tmp_path, host=host, target_delivery_host=host, monkeypatch=monkeypatch
    )
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = run_main(wrapper=wrapper, argv=[DELIVERY_VERB, *DELIVERY_ARGS])

    assert code == STEWARD_EXIT, f"exit {code}: the steward did not run, or its exit code did not pass through"
    command = seen.get(SEEN_COMMAND)
    assert command is not None, "the steward never ran"
    steward = framework / STEWARD_SCRIPT_PATH
    assert command[1] in path_texts(path=steward), (
        f"the steward run is {command[1]!r}, the working directory's, not the framework root's {steward}"
    )
    assert command[2:] == [STEWARD_STDIN_OPTION, STEWARD_ENQUEUE, *DELIVERY_ARGS]
    assert TOKEN not in " ".join(command), "the token never reaches argv"
    assert str(seen.get(KWARG_INPUT, "")).startswith(TOKEN), "the token goes on standard input"
    assert KWARG_ENV not in seen, "nothing passes through the environment"
    working = seen.get(KWARG_CWD)
    assert working is None or str(working) in path_texts(path=target), f"the steward runs in {working}, not {target}"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_a_configured_target_reads_the_framework_roots_delivery_settings(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Issue #182 AC-2.1 (design D7): the queue's host is the framework root's ``delivery.host``: with the root's
    naming this wrapper's host and the target's naming the other one, a delivery verb through ``main`` runs the steward
    and returns its exit code."""
    caplog.set_level(level=logging.DEBUG)
    wrapper = load(path=path)
    host = host_of(path=path)
    enter_configured_target(
        base=tmp_path, host=host, target_delivery_host=other_host(host=host), monkeypatch=monkeypatch
    )
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = run_main(wrapper=wrapper, argv=[DELIVERY_VERB, *DELIVERY_ARGS])

    assert code == STEWARD_EXIT, (
        f"exit {code}: the target's {KEY_DELIVERY_HOST} was read, not the framework root's; "
        f"log {log_text(caplog=caplog)!r}"
    )
    assert SEEN_COMMAND in seen, "the steward never ran"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_a_target_whose_framework_root_is_missing_refuses_the_delivery_verb(
    path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes a delivery verb through
    ``main`` return the wrapper's refusal exit (GitHub 2, GitLab 1) and run no steward, and the log names the record
    and that directory."""
    caplog.set_level(level=logging.DEBUG)
    wrapper = load(path=path)
    host = host_of(path=path)
    target = tmp_path / TARGET_NAME
    missing = tmp_path / MISSING_ROOT_NAME
    enter_wrapper_project(root=target, host=host)
    record = write_root_record(target=target, value=missing.as_posix())
    monkeypatch.chdir(target)
    seen = capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)

    code = run_main(wrapper=wrapper, argv=[DELIVERY_VERB, *DELIVERY_ARGS])

    assert code == ROOT_REFUSED_EXIT[host], (
        f"exit {code}: the root record was not read; the steward ran with {seen.get(SEEN_COMMAND)}"
    )
    assert seen == {}, "a target whose framework root is missing never runs the steward"
    logged = log_text(caplog=caplog)
    assert names_path(text=logged, path=record), f"the log does not name the record {record}: {logged!r}"
    assert names_path(text=logged, path=missing), f"the log does not name the directory {missing}: {logged!r}"
    assert not missing.exists(), f"the refusal created {missing}"


@pytest.mark.parametrize(argnames="path", argvalues=WRAPPERS, ids=wrapper_id)
def test_main_resolves_the_framework_root_once(path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #182 AC-4.2 (design D3): from a configured target, a delivery verb's ``main`` calls the settings
    accessor's ``framework_roots`` once, and returns the steward's exit code."""
    wrapper = load(path=path)
    host = host_of(path=path)
    enter_configured_target(base=tmp_path, host=host, target_delivery_host=host, monkeypatch=monkeypatch)
    capture(monkeypatch=monkeypatch, code=STEWARD_EXIT)
    roots_calls: List[Dict[str, Any]] = []

    code = run_main(
        wrapper=wrapper, argv=[DELIVERY_VERB, *DELIVERY_ARGS], monkeypatch=monkeypatch, roots_calls=roots_calls
    )

    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"
    assert code == STEWARD_EXIT, f"exit {code}: the steward did not run, or its exit code did not pass through"
