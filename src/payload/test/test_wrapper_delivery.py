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

Run: ``python scripts/run_tests.py test/test_wrapper_delivery.py`` (no network; the steward is not executed).
"""

from __future__ import annotations

import importlib.util
import json
import logging
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple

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
    seen: Dict[str, Any] = {}

    def fake_run(command: List[str], **kwargs: Any) -> subprocess.CompletedProcess:
        seen["command"] = list(command)
        seen.update(kwargs)
        return subprocess.CompletedProcess(command, code)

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
