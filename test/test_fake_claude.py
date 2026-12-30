"""The fake client's argument list, its script hand-over and its imports, offline (issue #103, design.md D1, D2, D3's
validation, Testing Strategy, Correctness Properties AC-1.1, AC-1.8, AC-2.1).

The subjects are loaded by path inside each test body, after an assertion that the file exists, in the order of design
Testing Strategy: ``test/e2e/fake_claude.py`` under ``fake_claude``, then ``test/client_contract/stream_reader.py`` and
``session_builder.py`` under their module names (``session_builder`` imports ``stream_reader`` by name), then
``src/hooks/hooklib.py`` under ``fake_claude_hooklib``, a name of its own. L, ``test/test_forge_suite_layout.py``, is
loaded by path in the AST bodies for its import and string-constant walkers, as
``test/test_framework_install_ci_job.py`` ``_layout`` does. A ``sys.modules`` entry is reused only while its
``__file__`` resolves to the same file.

A test that runs the fake builds a project in ``tmp_path``. Its ``.claude/settings.json`` registers ``recorder.py``, a
script the test writes, for SessionStart, PreToolUse (with a matcher), Stop and StopFailure in exec form: the command is
``sys.executable`` and the arguments are ``-I``, the recorder, the record file and a behaviour (an exit code, blocking
the first N runs through a counter file, a sleep). The recorder appends one JSON line holding the payload,
``CLAUDE_PROJECT_DIR`` and its working directory, writes a fixed reason to stderr and exits as configured. The test
installs the client (``install``), writes the script (``write_script``) and runs ``[sys.executable, "-I", client, ...]``
with the project as working directory, empty stdin and a bound.

Every test runs inside ``offline_guard()`` of ``test/test_client_contract_layout.py``, loaded by path in the body: no
connection, no ``claude`` process, no open under a ``credentials/`` directory. The property enters it in its body, never
through a fixture, as ``test/test_payload_shapes.py`` does: Hypothesis refuses a function-scoped fixture of a ``@given``
test.

- AC-1.1 (property): for generated plans (any prompt text, a leading ``-`` and a flag of the leg's set included, a
  positive turn limit, a UUID, resume or not, hook events or not), ``parse_arguments`` of
  ``session_builder.arguments(...)[1:]`` gives back the plan's values as an ``Arguments``.
- AC-1.1, AC-2.1 (refusals): a leg's argument list with ``--bare``, ``-h``, ``--help``, ``--permission-mode default``,
  ``--dangerously-skip-permissions`` or ``--script`` added, with ``--verbose`` taken out, or with a non-canonical
  ``--session-id`` or ``--resume`` value, exits 2 with stderr naming the argument, no record and no stdout, although
  its script exists.
- AC-1.1 (AST): every import of the fake, ``__import__`` and ``import_module`` included, is of a top-level module in
  ``sys.stdlib_module_names``, and none is relative.
- AC-1.8 (AST): every test of this file runs inside ``offline_guard()``: its body, its docstring aside, is one ``with``
  statement that enters it. The fake imports none of ``socket``, ``ssl``, ``http``, ``urllib``, ``ftplib``,
  ``smtplib`` and ``xmlrpc``, and holds no string constant but a docstring naming ``credentials`` (L's
  ``string_constants``). Each rule is first shown to find what it looks for in a synthetic sample.
- AC-2.1: ``Arguments`` holds exactly D1's six fields, so the argument set has no script option. With no
  ``scripts/<S>.json`` beside the client the fake exits 2 naming that path, and no hook runs. A script whose step at
  index 1 has an unknown action exits 2 naming that index, and no hook runs.

Every expected value is this module's own literal; the script's and the settings' keys are the fake's ``KEY_*`` and
``ACTION_*`` constants, which scenarios write scripts with.

Run: ``python scripts/run_tests.py test/test_fake_claude.py`` (no network).
"""

from __future__ import annotations

import ast
import dataclasses
import importlib.util
import json
import re
import subprocess
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, ContextManager, Mapping, Optional, Sequence

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = Path(__file__).resolve()
THIS_FILE_NAME = "test/test_fake_claude.py"
SOURCE_ENCODING = "utf-8"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
ATTRIBUTE_FILE = "__file__"
MODULE_SEPARATOR = "."

# --- The modules loaded by path (design Testing Strategy), in this order ---------------------------------------------
FAKE_PATH = ROOT / "test" / "e2e" / "fake_claude.py"
FAKE_NAME = "test/e2e/fake_claude.py"
FAKE_MODULE = "fake_claude"
FAKE_DESCRIPTION = "the fake client"
SUITE_DIRECTORY = ROOT / "test" / "client_contract"
READER_PATH = SUITE_DIRECTORY / "stream_reader.py"
READER_MODULE = "stream_reader"
BUILDER_PATH = SUITE_DIRECTORY / "session_builder.py"
BUILDER_MODULE = "session_builder"
HELPER_DESCRIPTION = "the client-contract helper"
HOOKLIB_PATH = ROOT / "src" / "hooks" / "hooklib.py"
#: A name of its own, so no ``hooklib`` another test imported is replaced (``test/test_framework_root_agreement.py``).
HOOKLIB_MODULE = "fake_claude_hooklib"
HOOKLIB_DESCRIPTION = "the hook runtime's library"
GUARD_PATH = ROOT / "test" / "test_client_contract_layout.py"
GUARD_MODULE = "client_contract_layout"
GUARD_DESCRIPTION = "the client-contract layout test, which holds the offline guard,"
GUARD_NAME = "offline_guard"
LAYOUT_PATH = ROOT / "test" / "test_forge_suite_layout.py"
LAYOUT_MODULE = "forge_suite_layout"
LAYOUT_DESCRIPTION = "the forge suite's layout test"

# --- A keeper leg (``session_builder.arguments``) -------------------------------------------------------------------
PLAN_NAME = "fake-client-leg"
PROMPT = "Work the scripted session"
MAX_TURNS = 4
SESSION_ID = "0f8fad5b-d9cb-469f-a165-70867728950e"
#: The ``--settings`` value of the property's plans; the property parses argument lists and opens no file.
PROPERTY_SETTINGS_FILE = Path("leg-settings.json")
#: D1: the fields of ``Arguments``, in order; none is a script option (AC-2.1).
ARGUMENT_FIELDS = ("prompt", "settings", "max_turns", "session_id", "resume", "include_hook_events")

# --- The property's strategies (AC-1.1) ------------------------------------------------------------------------------
DASH = "-"
#: Prompts argparse would read as an option, were the prompt not taken out first (D1): a flag of the leg's set, a help
#: flag and the print flag itself.
FLAG_PROMPTS = (
    "-p",
    "--verbose",
    "--output-format",
    "--settings",
    "--max-turns",
    "--session-id",
    "--resume",
    "--include-hook-events",
    "-h",
    "--help",
)
#: A turn limit of the property: positive, as ``--max-turns`` takes (D1).
MAX_GENERATED_TURNS = 2**31 - 1
PROMPTS = st.one_of(  # positional: st.one_of takes *args
    st.text(),
    st.text().map(pack=lambda text: DASH + text),
    st.sampled_from(elements=FLAG_PROMPTS),
)
TURN_LIMITS = st.integers(min_value=1, max_value=MAX_GENERATED_TURNS)

# --- The project in ``tmp_path`` (design Testing Strategy) -----------------------------------------------------------
PROJECT_DIRECTORY = "project"
CLAUDE_DIRECTORY = ".claude"
SETTINGS_NAME = "settings.json"
LEG_SETTINGS_NAME = "leg-settings.json"
CLIENT_DIRECTORY = "client"
RECORDER_NAME = "recorder.py"
RECORD_NAME = "records.jsonl"
COUNTER_SUFFIX = ".count"
ISOLATED_FLAG = "-I"
#: A registered handler's ``type`` (D4: the only type the fake runs).
HANDLER_TYPE_COMMAND = "command"
EVENT_SESSION_START = "SessionStart"
EVENT_PRE_TOOL_USE = "PreToolUse"
EVENT_STOP = "Stop"
EVENT_STOP_FAILURE = "StopFailure"
RECORDED_EVENTS = (EVENT_SESSION_START, EVENT_PRE_TOOL_USE, EVENT_STOP, EVENT_STOP_FAILURE)
#: The PreToolUse group's matcher.
TOOL_MATCHER = "Bash"
#: Every bound on one run of the fake; a refusal ends at once.
FAKE_TIMEOUT_SECONDS = 60

# --- The recorder (design Testing Strategy): its record's keys, its reason and its exits ------------------------------
RECORD_PAYLOAD = "payload"
RECORD_PROJECT_DIR = "project_dir"
RECORD_CWD = "cwd"
PROJECT_DIR_VARIABLE = "CLAUDE_PROJECT_DIR"
RECORDER_REASON = "the recorder's fixed reason"
#: A hook's blocking exit (code.claude.com/docs/en/hooks, "Exit code 2").
EXIT_BLOCK = 2
RECORDER_HEADER = "\n".join(
    [
        "import json",
        "import os",
        "import sys",
        "import time",
        "from pathlib import Path",
        "",
        f"KEY_PAYLOAD = {RECORD_PAYLOAD!r}",
        f"KEY_PROJECT_DIR = {RECORD_PROJECT_DIR!r}",
        f"KEY_CWD = {RECORD_CWD!r}",
        f"PROJECT_DIR_VARIABLE = {PROJECT_DIR_VARIABLE!r}",
        f"REASON = {RECORDER_REASON!r}",
        f"BLOCK = {EXIT_BLOCK!r}",
        f"ENCODING = {TEXT_ENCODING!r}",
        f"DECODE_ERRORS = {DECODE_ERRORS!r}",
    ]
)
RECORDER_BODY = r'''

def payload_of(*, text):
    """The payload JSON on standard input, or the text itself when it is no JSON."""
    try:
        return json.loads(s=text)
    except ValueError:
        return text


def runs_before(*, counter):
    """The runs the counter file counted before this one, which it counts."""
    seen = int(counter.read_text(encoding=ENCODING)) if counter.is_file() else 0
    counter.write_text(data=str(seen + 1), encoding=ENCODING)
    return seen


def main(*, argv):
    """Records one line, writes the reason to stderr, sleeps, then exits 2 for the first ``block_first`` runs and
    ``exit_code`` after them."""
    record, exit_code, block_first, counter, sleep_seconds = argv
    text = sys.stdin.buffer.read().decode(encoding=ENCODING, errors=DECODE_ERRORS)
    line = {
        KEY_PAYLOAD: payload_of(text=text),
        KEY_PROJECT_DIR: os.environ.get(PROJECT_DIR_VARIABLE),
        KEY_CWD: str(Path.cwd()),
    }
    with Path(record).open(mode="a", encoding=ENCODING) as stream:
        stream.write(json.dumps(obj=line) + "\n")
    sys.stderr.write(REASON)
    sys.stderr.flush()
    time.sleep(float(sleep_seconds))
    if int(block_first) > 0 and runs_before(counter=Path(counter)) < int(block_first):
        return BLOCK
    return int(exit_code)


sys.exit(main(argv=sys.argv[1:]))
'''
RECORDER_SOURCE = RECORDER_HEADER + RECORDER_BODY

# --- The fake's refusals (AC-1.1, AC-2.1) ----------------------------------------------------------------------------
#: D3's exit of every refusal, ``FakeClientError``.
EXIT_USAGE = 2
FINISH_TEXT = "DONE"
SAY_TEXT = "Reading the scripted step"
SCRIPTS_DIRECTORY = "scripts"
SCRIPT_SUFFIX = ".json"
SCRIPT_OPTION = "--script"
UNKNOWN_ACTION = "dance"
#: The unknown step's index in ``steps`` (zero-based), between a ``say`` and a ``finish`` step.
UNKNOWN_STEP_INDEX = 1
#: A word for the step, then its index as a number of its own (``step 1``, ``steps[1]``); no digit lies between.
STEP_NAMING = re.compile(pattern=rf"step\D*?(?<!\d){UNKNOWN_STEP_INDEX}(?!\d)", flags=re.IGNORECASE)

# --- The import and string rules (AC-1.1, AC-1.8) --------------------------------------------------------------------
#: The interpreter's standard-library top-level modules (Python 3.10+; CI runs 3.10).
STDLIB_MODULE_NAMES = "stdlib_module_names"
NETWORK_MODULES = ("socket", "ssl", "http", "urllib", "ftplib", "smtplib", "xmlrpc")
CREDENTIALS_WORD = "credentials"
#: Lines 3 to 6 each load a module outside the standard library: by name, from it, relatively and dynamically.
FOREIGN_SAMPLE = (
    '"""Imports the standard library on line 2 only."""\n'
    "import json\n"
    "import requests\n"
    "from yaml import safe_load\n"
    "from . import sibling\n"
    'LOADED = __import__("attrs")\n'
)
FOREIGN_SAMPLE_LINES = [3, 4, 5, 6]
#: Lines 3 to 6 each load a network module; line 7 names ``credentials`` in a string, the docstring does too.
NETWORK_SAMPLE = (
    '"""Names credentials in its docstring, which the rule leaves alone."""\n'
    "import json\n"
    "import socket\n"
    "from urllib import request\n"
    "import http.client\n"
    'SSL = __import__("ssl")\n'
    'TOKEN = "credentials/github-pat.txt"\n'
)
NETWORK_SAMPLE_LINES = [3, 4, 5, 6]
CREDENTIAL_SAMPLE_LINES = [7]
GUARD_FUNCTION = "_offline_guard"
TEST_PREFIX = "test_"
#: Two tests of the sample run outside the guard: one entirely, one in part.
GUARD_SAMPLE = (
    "def test_guarded():\n"
    '    """Its docstring is left aside."""\n'
    "    with _offline_guard():\n"
    "        assert True\n"
    "def test_unguarded():\n"
    "    assert True\n"
    "def test_partly_guarded():\n"
    "    with _offline_guard():\n"
    "        pass\n"
    "    assert True\n"
    "def helper():\n"
    "    pass\n"
)
GUARD_SAMPLE_UNGUARDED = ["test_unguarded", "test_partly_guarded"]


@dataclass(frozen=True)
class Subjects:
    """The modules loaded by path, in design Testing Strategy's order."""

    fake: ModuleType
    reader: ModuleType
    builder: ModuleType
    hooklib: ModuleType


@dataclass(frozen=True)
class Behaviour:
    """How a recorder entry ends (design Testing Strategy): it sleeps ``sleep_seconds``, then exits 2 for its first
    ``block_first`` runs, counted in a file, and ``exit_code`` after them; ``timeout`` is the entry's ``timeout`` in
    seconds, left out when ``None``."""

    exit_code: int = 0
    block_first: int = 0
    sleep_seconds: float = 0.0
    timeout: Optional[float] = None


DEFAULT_BEHAVIOUR = Behaviour()


@dataclass(frozen=True)
class Project:
    """The project in ``tmp_path``: its directory (the fake's working directory), the installed client, the leg's
    ``--settings`` file and the recorder's record file."""

    directory: Path
    client: Path
    settings_file: Path
    record: Path


@dataclass(frozen=True)
class FakeRun:
    """One finished run of the fake: its exit code, and its stdout and stderr decoded as UTF-8."""

    exit_code: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class Refusal:
    """A leg's argument list outside the set (AC-1.1, AC-2.1): the list for ``session_id``, resumed or not, with
    ``removed`` taken out and ``added`` appended; ``named`` is the argument stderr must name."""

    named: str
    added: tuple[str, ...] = ()
    removed: Optional[str] = None
    session_id: str = SESSION_ID
    resume: bool = False


REFUSALS = {
    "bare": Refusal(named="--bare", added=("--bare",)),
    "short-help": Refusal(named="-h", added=("-h",)),
    "help": Refusal(named="--help", added=("--help",)),
    "permission-mode": Refusal(named="--permission-mode", added=("--permission-mode", "default")),
    "skip-permissions": Refusal(named="--dangerously-skip-permissions", added=("--dangerously-skip-permissions",)),
    "missing-verbose": Refusal(named="--verbose", removed="--verbose"),
    "upper-case-session-id": Refusal(named="--session-id", session_id=SESSION_ID.upper()),
    "hex-resume-id": Refusal(named="--resume", session_id=uuid.UUID(hex=SESSION_ID).hex, resume=True),
    "script-option": Refusal(named=SCRIPT_OPTION, added=(SCRIPT_OPTION, f"{SESSION_ID}{SCRIPT_SUFFIX}")),
}


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, after an assertion that it exists, loaded by path as the module ``name`` and reused while
    ``sys.modules`` holds an entry whose ``__file__`` resolves to it; it is registered there before it runs, so its
    dataclasses resolve their module, and taken off again when it raises (``test/test_payload_shapes.py``)."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {_relative(path=path)}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _offline_guard() -> ContextManager[Any]:
    """A fresh ``offline_guard()`` of ``test/test_client_contract_layout.py``, loaded by path."""
    module = _load_by_path(path=GUARD_PATH, name=GUARD_MODULE, description=GUARD_DESCRIPTION)
    guard = getattr(module, GUARD_NAME, None)
    assert callable(guard), f"{_relative(path=GUARD_PATH)} defines no {GUARD_NAME}"
    return guard()


def _subjects() -> Subjects:
    """The fake, then ``stream_reader.py`` and ``session_builder.py``, then ``hooklib.py``, each loaded by path."""
    fake = _load_by_path(path=FAKE_PATH, name=FAKE_MODULE, description=FAKE_DESCRIPTION)
    reader = _load_by_path(path=READER_PATH, name=READER_MODULE, description=HELPER_DESCRIPTION)
    builder = _load_by_path(path=BUILDER_PATH, name=BUILDER_MODULE, description=HELPER_DESCRIPTION)
    hooklib = _load_by_path(path=HOOKLIB_PATH, name=HOOKLIB_MODULE, description=HOOKLIB_DESCRIPTION)
    return Subjects(fake=fake, reader=reader, builder=builder, hooklib=hooklib)


def _layout() -> ModuleType:
    """L, ``test/test_forge_suite_layout.py``, loaded by path (``test/test_framework_install_ci_job.py``
    ``_layout``)."""
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE, description=LAYOUT_DESCRIPTION)


def _parsed(*, path: Path, description: str) -> ast.Module:
    """The AST of ``path``, after an assertion that the file exists."""
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    return ast.parse(source=path.read_text(encoding=SOURCE_ENCODING), filename=str(path))


# --- The project, the client and the run -----------------------------------------------------------------------------


def _handler(*, fake: ModuleType, recorder: Path, record: Path, counter: Path, behaviour: Behaviour) -> dict[str, Any]:
    """One exec-form handler running the recorder with ``behaviour``."""
    arguments = [
        ISOLATED_FLAG,
        str(recorder),
        str(record),
        str(behaviour.exit_code),
        str(behaviour.block_first),
        str(counter),
        str(behaviour.sleep_seconds),
    ]
    handler: dict[str, Any] = {
        fake.KEY_TYPE: HANDLER_TYPE_COMMAND,
        fake.KEY_COMMAND: sys.executable,
        fake.KEY_ARGS: arguments,
    }
    if behaviour.timeout is not None:
        handler[fake.KEY_TIMEOUT] = behaviour.timeout
    return handler


def _group(*, fake: ModuleType, event: str, handler: Mapping[str, Any]) -> dict[str, Any]:
    """The event's one group holding ``handler``; PreToolUse's carries ``TOOL_MATCHER``."""
    group: dict[str, Any] = {fake.KEY_HOOKS: [dict(handler)]}
    if event == EVENT_PRE_TOOL_USE:
        group[fake.KEY_MATCHER] = TOOL_MATCHER
    return group


def _registration(
    *, fake: ModuleType, root: Path, recorder: Path, record: Path, behaviours: Mapping[str, Behaviour]
) -> dict[str, Any]:
    """The project's ``.claude/settings.json``: the recorder for each of ``RECORDED_EVENTS``, its counter file in
    ``root``."""
    hooks: dict[str, Any] = {}
    for event in RECORDED_EVENTS:
        behaviour = behaviours.get(event, DEFAULT_BEHAVIOUR)
        counter = root / f"{event}{COUNTER_SUFFIX}"
        handler = _handler(fake=fake, recorder=recorder, record=record, counter=counter, behaviour=behaviour)
        hooks[event] = [_group(fake=fake, event=event, handler=handler)]
    return {fake.KEY_HOOKS: hooks}


def _installed(*, fake: ModuleType, directory: Path) -> Path:
    """The client ``install(directory=...)`` gives, after an assertion that it is a copy of the fake in ``directory``
    (D2)."""
    client = Path(fake.install(directory=directory))
    expected = directory / FAKE_PATH.name
    is_copy = client.resolve() == expected.resolve() and client.is_file()
    assert is_copy and client.read_bytes() == FAKE_PATH.read_bytes(), (
        f"install(directory={directory}) gave {client}, not a copy of {FAKE_NAME} at {expected} (D2)"
    )
    return client


def _project(*, fake: ModuleType, root: Path, behaviours: Optional[Mapping[str, Behaviour]] = None) -> Project:
    """A project in ``root`` whose ``.claude/settings.json`` registers the recorder for every event of
    ``RECORDED_EVENTS``, an empty leg ``--settings`` file, and the client installed beside the project."""
    directory = root / PROJECT_DIRECTORY
    (directory / CLAUDE_DIRECTORY).mkdir(parents=True)
    recorder = root / RECORDER_NAME
    recorder.write_text(data=RECORDER_SOURCE, encoding=TEXT_ENCODING)
    record = root / RECORD_NAME
    registration = _registration(fake=fake, root=root, recorder=recorder, record=record, behaviours=behaviours or {})
    settings_path = directory / CLAUDE_DIRECTORY / SETTINGS_NAME
    settings_path.write_text(data=json.dumps(obj=registration, indent=2), encoding=TEXT_ENCODING)
    settings_file = root / LEG_SETTINGS_NAME
    settings_file.write_text(data=json.dumps(obj={fake.KEY_HOOKS: {}}), encoding=TEXT_ENCODING)
    client = _installed(fake=fake, directory=root / CLIENT_DIRECTORY)
    return Project(directory=directory, client=client, settings_file=settings_file, record=record)


def _script_path(*, client: Path, session_id: str) -> Path:
    """D2: ``scripts/<session id>.json`` beside the client."""
    return client.resolve().parent / SCRIPTS_DIRECTORY / f"{session_id}{SCRIPT_SUFFIX}"


def _write_script(*, fake: ModuleType, client: Path, session_id: str, script: Mapping[str, Any]) -> Path:
    """The path ``write_script`` gives, after an assertion that it is ``scripts/<session_id>.json`` beside ``client``
    and holds ``script`` (D2)."""
    written = Path(fake.write_script(client=client, session_id=session_id, script=script))
    expected = _script_path(client=client, session_id=session_id)
    holds = written.resolve() == expected and expected.is_file()
    assert holds and json.loads(s=expected.read_text(encoding=TEXT_ENCODING)) == script, (
        f"write_script(session_id={session_id}) gave {written}, not {expected} holding {script!r} (D2)"
    )
    return expected


def _step(*, fake: ModuleType, action: str, text: str) -> dict[str, Any]:
    return {fake.KEY_ACTION: action, fake.KEY_TEXT: text}


def _finish_script(*, fake: ModuleType) -> dict[str, Any]:
    """A script of one ``finish`` step."""
    return {fake.KEY_STEPS: [_step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT)]}


def _leg_argv(*, builder: ModuleType, project: Project, session_id: str, resume: bool) -> list[str]:
    """A keeper leg's argument list, ``session_builder.arguments`` without its program, for the project's
    ``--settings`` file and with hook events."""
    plan = builder.SessionPlan(
        name=PLAN_NAME, prompt=PROMPT, max_turns=MAX_TURNS, resume=resume, include_hook_events=True
    )
    argv = builder.arguments(plan=plan, session_id=session_id, settings_file=project.settings_file)
    assert argv[0] == builder.CLAUDE, f"session_builder.arguments starts {argv[0]!r}, not the program {builder.CLAUDE}"
    return list(argv[1:])


def _decoded(*, data: Optional[bytes]) -> str:
    return "" if data is None else data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)


def _run_fake(*, project: Project, argv: Sequence[str]) -> FakeRun:
    """The client run as ``[sys.executable, "-I", client, *argv]`` in the project, stdin empty, output captured,
    within ``FAKE_TIMEOUT_SECONDS``; a run that outlives it fails the test with its output."""
    command = [sys.executable, ISOLATED_FLAG, str(project.client), *argv]
    try:
        completed = subprocess.run(
            args=command,
            cwd=project.directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=FAKE_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        pytest.fail(
            reason=(
                f"the fake outlived {FAKE_TIMEOUT_SECONDS} s: {command!r}; stdout {_decoded(data=exc.stdout)!r}, "
                f"stderr {_decoded(data=exc.stderr)!r}"
            )
        )
    return FakeRun(
        exit_code=completed.returncode,
        stdout=_decoded(data=completed.stdout),
        stderr=_decoded(data=completed.stderr),
    )


def _token_naming(*, token: str) -> re.Pattern[str]:
    """``token`` as a word of its own: no letter, digit, ``_`` or ``-`` on either side, so ``-h`` is not found in
    ``--help`` or ``--include-hook-events``."""
    return re.compile(pattern=rf"(?<![\w-]){re.escape(pattern=token)}(?![\w-])")


def _path_naming(*, path: Path) -> re.Pattern[str]:
    """``path`` as the platform writes it or with forward slashes."""
    spellings = sorted({str(path), path.as_posix()})
    return re.compile(pattern="|".join(re.escape(pattern=spelling) for spelling in spellings))


def _refusal_problems(*, run: FakeRun, project: Project, naming: re.Pattern[str], subject: str) -> list[str]:
    """A refusal (D1 to D3): exit 2, stderr naming ``subject`` (``naming``), and no hook run, so no record."""
    problems = []
    if run.exit_code != EXIT_USAGE:
        problems.append(f"exit code {run.exit_code}, not {EXIT_USAGE}")
    if naming.search(run.stderr) is None:
        problems.append(f"stderr does not name {subject}")
    if project.record.exists():
        records = project.record.read_text(encoding=TEXT_ENCODING)
        problems.append(f"a hook ran before the refusal: {records!r}")
    return problems


def _shown(*, problems: Sequence[str], run: FakeRun) -> str:
    return "\n".join(problems) + f"\nstdout: {run.stdout!r}\nstderr: {run.stderr!r}"


# --- The import, string and guard rules ------------------------------------------------------------------------------


def _standard_library() -> frozenset[str]:
    """``sys.stdlib_module_names``, after an assertion that this interpreter has it (Python 3.10+)."""
    names = getattr(sys, STDLIB_MODULE_NAMES, None)
    assert names is not None, f"sys.{STDLIB_MODULE_NAMES} needs Python 3.10+; this is {sys.version.split()[0]}"
    return frozenset(names)


def _imports(*, tree: ast.Module, layout: ModuleType) -> list[tuple[int, str]]:
    """The line and the module of every load of ``tree``: L's ``imported_modules`` and ``dynamic_imports``, and a
    relative import as its dots and module."""
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level:
            found.append((layout.line_of(node=node), MODULE_SEPARATOR * node.level + (node.module or "")))
            continue
        modules = layout.imported_modules(node=node) + layout.dynamic_imports(node=node)
        found += [(layout.line_of(node=node), module) for module in modules]
    return found


def _foreign_import_lines(*, tree: ast.Module, layout: ModuleType, standard_library: frozenset[str]) -> list[int]:
    """The lines that load a module whose top-level name is not in ``standard_library``; a relative import has
    none."""
    loads = _imports(tree=tree, layout=layout)
    return sorted({line for line, module in loads if module.split(sep=MODULE_SEPARATOR)[0] not in standard_library})


def _network_import_lines(*, tree: ast.Module, layout: ModuleType) -> list[int]:
    """The lines that load one of ``NETWORK_MODULES`` or a submodule of one."""
    loads = _imports(tree=tree, layout=layout)
    return sorted(
        {
            line
            for line, module in loads
            if any(layout.is_within(module=module, package=package) for package in NETWORK_MODULES)
        }
    )


def _credential_string_lines(*, tree: ast.Module, layout: ModuleType) -> list[int]:
    """The lines of the string constants but docstrings that name ``credentials`` (L's ``string_constants``)."""
    return sorted({line for line, text in layout.string_constants(tree=tree) if CREDENTIALS_WORD in text.casefold()})


def _enters_guard(*, statement: ast.stmt) -> bool:
    """``statement`` is a ``with`` one of whose items calls ``_offline_guard``."""
    return isinstance(statement, ast.With) and any(
        isinstance(item.context_expr, ast.Call)
        and isinstance(item.context_expr.func, ast.Name)
        and item.context_expr.func.id == GUARD_FUNCTION
        for item in statement.items
    )


def _runs_guarded(*, function: ast.FunctionDef) -> bool:
    """``function``'s body, its docstring aside, is one ``with`` statement that enters the guard."""
    body = function.body
    first = body[0]
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        body = body[1:]
    return len(body) == 1 and _enters_guard(statement=body[0])


def _tests_of(*, tree: ast.Module) -> list[ast.FunctionDef]:
    return [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name.startswith(TEST_PREFIX)]


def _unguarded_tests(*, tree: ast.Module) -> list[str]:
    """The module-level ``test_`` functions of ``tree`` that do not run inside the guard (``_runs_guarded``)."""
    return [function.name for function in _tests_of(tree=tree) if not _runs_guarded(function=function)]


# --- AC-1.1: the argument list ---------------------------------------------------------------------------------------


# The first example loads the subjects and the guard by path; a deadline would time that one-time cost against the
# later examples and report it as unreliable timing (`test/test_payload_shapes.py`).
@settings(deadline=None)
@given(
    prompt=PROMPTS,
    max_turns=TURN_LIMITS,
    session_id=st.uuids(),
    resume=st.booleans(),
    include_hook_events=st.booleans(),
)
def test_parse_arguments_gives_back_the_plan_of_every_leg(
    prompt: str, max_turns: int, session_id: uuid.UUID, resume: bool, include_hook_events: bool
) -> None:
    """AC-1.1 property: for any plan (any prompt text, a leading ``-`` and a flag of the leg's set included, a positive
    turn limit, a UUID, resume or not, hook events or not), ``parse_arguments`` of ``session_builder.arguments(...)``
    without its program is the plan's ``Arguments``. The guard is entered in the body, never through a fixture."""
    with _offline_guard():
        subjects = _subjects()
        builder = subjects.builder
        plan = builder.SessionPlan(
            name=PLAN_NAME, prompt=prompt, max_turns=max_turns, resume=resume, include_hook_events=include_hook_events
        )
        argv = builder.arguments(plan=plan, session_id=str(session_id), settings_file=PROPERTY_SETTINGS_FILE)
        assert argv[0] == builder.CLAUDE, f"session_builder.arguments starts {argv[0]!r}, not {builder.CLAUDE}"
        parsed = subjects.fake.parse_arguments(argv=argv[1:])
        expected = subjects.fake.Arguments(
            prompt=prompt,
            settings=str(PROPERTY_SETTINGS_FILE),
            max_turns=max_turns,
            session_id=str(session_id),
            resume=resume,
            include_hook_events=include_hook_events,
        )
        assert parsed == expected, f"parse_arguments({argv[1:]!r}) gave {parsed!r}, not {expected!r}"


@pytest.mark.parametrize(argnames="refusal", argvalues=list(REFUSALS.values()), ids=list(REFUSALS))
def test_an_argument_outside_the_leg_set_is_refused_before_any_hook(refusal: Refusal, tmp_path: Path) -> None:
    """AC-1.1, AC-2.1 (``--script``): a leg's argument list with an argument outside the set added, ``--verbose`` taken
    out, or a non-canonical session id exits 2, its stderr naming the argument, with no record and no stdout line;
    the script for the canonical id exists, so the refusal is the argument's (D1)."""
    with _offline_guard():
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        script = _finish_script(fake=subjects.fake)
        _write_script(fake=subjects.fake, client=project.client, session_id=SESSION_ID, script=script)
        argv = _leg_argv(
            builder=subjects.builder, project=project, session_id=refusal.session_id, resume=refusal.resume
        )
        assert refusal.removed is None or refusal.removed in argv, f"the leg's list holds no {refusal.removed}: {argv}"
        refused = [token for token in argv if token != refusal.removed] + list(refusal.added)
        run = _run_fake(project=project, argv=refused)
        naming = _token_naming(token=refusal.named)
        problems = _refusal_problems(run=run, project=project, naming=naming, subject=f"`{refusal.named}`")
        if run.stdout:
            problems.append("the refusal wrote to stdout")
        assert not problems, f"the fake given {refused!r}:\n" + _shown(problems=problems, run=run)


def test_the_fake_imports_only_the_standard_library() -> None:
    """AC-1.1 (AST): every module the fake loads, by an import statement, ``__import__`` or ``import_module``, has a
    top-level name in ``sys.stdlib_module_names``, and no import is relative. The rule first finds each kind of load
    in a synthetic sample."""
    with _offline_guard():
        layout = _layout()
        standard_library = _standard_library()
        sample = _foreign_import_lines(
            tree=ast.parse(source=FOREIGN_SAMPLE), layout=layout, standard_library=standard_library
        )
        assert sample == FOREIGN_SAMPLE_LINES, (
            f"the rule finds lines {sample} of its sample, not {FOREIGN_SAMPLE_LINES}"
        )
        tree = _parsed(path=FAKE_PATH, description=FAKE_DESCRIPTION)
        foreign = _foreign_import_lines(tree=tree, layout=layout, standard_library=standard_library)
        assert not foreign, f"{FAKE_NAME} loads a module outside the standard library on lines {foreign}"


# --- AC-1.8: offline ------------------------------------------------------------------------------------------------


def test_every_test_of_this_file_runs_inside_the_offline_guard() -> None:
    """AC-1.8 (AST): every module-level test of this file has a body that is, its docstring aside, one ``with``
    statement entering ``_offline_guard()``; the scan holds this test and the property, and first finds the two
    unguarded tests of a synthetic sample."""
    with _offline_guard():
        sample = _unguarded_tests(tree=ast.parse(source=GUARD_SAMPLE))
        assert sample == GUARD_SAMPLE_UNGUARDED, f"the rule finds {sample} in its sample, not {GUARD_SAMPLE_UNGUARDED}"
        tree = _parsed(path=THIS_FILE, description="this test file")
        scanned = {function.name for function in _tests_of(tree=tree)}
        own = {
            test_every_test_of_this_file_runs_inside_the_offline_guard.__name__,
            test_parse_arguments_gives_back_the_plan_of_every_leg.__name__,
        }
        assert own <= scanned, (
            f"the scan of {THIS_FILE_NAME} misses {sorted(own - scanned)}; it holds {sorted(scanned)}"
        )
        unguarded = _unguarded_tests(tree=tree)
        assert not unguarded, f"{THIS_FILE_NAME}: these tests do not run inside the offline guard: {unguarded}"


def test_the_fake_loads_no_network_module_and_names_no_credentials() -> None:
    """AC-1.8 (AST): the fake loads none of ``NETWORK_MODULES`` or their submodules, and no string constant of it but a
    docstring names ``credentials`` (L's ``string_constants``). Both rules first find what they look for in a
    synthetic sample, and leave its docstring alone."""
    with _offline_guard():
        layout = _layout()
        sample = ast.parse(source=NETWORK_SAMPLE)
        sample_network = _network_import_lines(tree=sample, layout=layout)
        sample_credentials = _credential_string_lines(tree=sample, layout=layout)
        found = (sample_network, sample_credentials)
        assert found == (NETWORK_SAMPLE_LINES, CREDENTIAL_SAMPLE_LINES), (
            f"the rules find lines {found} of their sample, not {(NETWORK_SAMPLE_LINES, CREDENTIAL_SAMPLE_LINES)}"
        )
        tree = _parsed(path=FAKE_PATH, description=FAKE_DESCRIPTION)
        problems = [
            f"{FAKE_NAME}:{line}: loads a network module" for line in _network_import_lines(tree=tree, layout=layout)
        ]
        problems += [
            f"{FAKE_NAME}:{line}: a string names `{CREDENTIALS_WORD}`"
            for line in _credential_string_lines(tree=tree, layout=layout)
        ]
        assert not problems, "the fake reaches the network or a credential:\n" + "\n".join(problems)


# --- AC-2.1: the script comes from the scenario ----------------------------------------------------------------------


def test_the_parsed_arguments_hold_no_script_option() -> None:
    """AC-2.1: ``Arguments`` holds exactly D1's six fields, in order, so the argument set has no script option; the
    ``--script`` case of the refusals shows the parser refuses one."""
    with _offline_guard():
        fake = _subjects().fake
        names = tuple(field.name for field in dataclasses.fields(class_or_instance=fake.Arguments))
        assert names == ARGUMENT_FIELDS, f"Arguments holds the fields {names}, not D1's {ARGUMENT_FIELDS}"


def test_a_missing_script_is_refused_naming_its_path(tmp_path: Path) -> None:
    """AC-2.1, D2: with no ``scripts/<S>.json`` beside the client, a leg's valid argument list exits 2, its stderr
    naming that path, and no hook runs."""
    with _offline_guard():
        subjects = _subjects()
        project = _project(fake=subjects.fake, root=tmp_path)
        expected = _script_path(client=project.client, session_id=SESSION_ID)
        assert not expected.exists(), f"the script {expected} exists before the test writes any"
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        problems = _refusal_problems(
            run=run, project=project, naming=_path_naming(path=expected), subject=f"the script {expected}"
        )
        assert not problems, f"the fake with no script at {expected}:\n" + _shown(problems=problems, run=run)


def test_an_unknown_action_is_refused_naming_its_step(tmp_path: Path) -> None:
    """AC-2.1, D3: a script whose step at index 1, between a ``say`` and a ``finish`` step, has an action D3 does not
    name exits 2, its stderr naming that step's index, and no hook runs."""
    with _offline_guard():
        subjects = _subjects()
        fake = subjects.fake
        project = _project(fake=fake, root=tmp_path)
        steps: list[dict[str, Any]] = [
            _step(fake=fake, action=fake.ACTION_SAY, text=SAY_TEXT),
            _step(fake=fake, action=fake.ACTION_FINISH, text=FINISH_TEXT),
        ]
        steps.insert(UNKNOWN_STEP_INDEX, {fake.KEY_ACTION: UNKNOWN_ACTION})
        _write_script(fake=fake, client=project.client, session_id=SESSION_ID, script={fake.KEY_STEPS: steps})
        argv = _leg_argv(builder=subjects.builder, project=project, session_id=SESSION_ID, resume=False)
        run = _run_fake(project=project, argv=argv)
        problems = _refusal_problems(run=run, project=project, naming=STEP_NAMING, subject=f"step {UNKNOWN_STEP_INDEX}")
        assert not problems, f"the fake with the unknown action {UNKNOWN_ACTION!r}:\n" + _shown(
            problems=problems, run=run
        )
