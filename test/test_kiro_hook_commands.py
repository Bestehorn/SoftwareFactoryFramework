"""Every Kiro agent descriptor starts its hooks with the command the Kiro builder makes (issue #96, AC-3.4).

``src/hooks/kiro_hooks.py`` carries the one-line program the descriptors run as ``KIRO_LAUNCHER`` and builds a hook
command with ``kiro_command(event, interpreter=hooks.SHARED_INTERPRETER)``: the interpreter, the interpreter flags of
``hooks.py``, ``-c``, the launcher in double quotes, and the Kiro event. Every hook command of every
``clients/kiro/agents/*.json`` equals the builder's string for its last whitespace-separated word, the event, so a
descriptor and the code that names the shared interpreter cannot drift apart.

Every descriptor also runs its ``preToolUse`` hook for Kiro's write tool (issue #170, AC-8.1, design D13): its
``hooks.preToolUse`` list holds an entry with matcher ``fs_write`` and the command ``kiro_command("preToolUse")``, and
the descriptors that ran ``preToolUse`` for ``execute_bash`` before keep that entry beside the new one.

The module is loaded by path from ``src/hooks/`` with that directory first on ``sys.path`` (it imports ``hooks``,
which imports ``hooklib``); the three module names are taken out of ``sys.modules`` for the test and put back after
it, so an installed copy another test loaded is neither used here nor replaced. This test lives in ``test/`` because
the hooks suite is also installed into projects, where ``clients/`` does not exist.

Run: ``python scripts/run_tests.py test/test_kiro_hook_commands.py``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, Iterator, List, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS_DIR = ROOT / "src" / "hooks"
KIRO_HOOKS_PATH = HOOKS_DIR / "kiro_hooks.py"
KIRO_AGENTS_DIR = ROOT / "clients" / "kiro" / "agents"
DESCRIPTOR_GLOB = "*.json"

KIRO_HOOKS_MODULE = "kiro_hooks"
# The modules loading kiro_hooks brings into sys.modules, swapped out for the test and restored after it.
HOOK_MODULES = (KIRO_HOOKS_MODULE, "hooks", "hooklib")

ATTR_KIRO_COMMAND = "kiro_command"
ATTR_KIRO_LAUNCHER = "KIRO_LAUNCHER"

# The Kiro agent descriptor's hooks: `hooks` maps an event to a list of entries, each with its `command` string.
KEY_HOOKS = "hooks"
KEY_COMMAND = "command"

# The one-line program every descriptor's hook command carries between its double quotes today.
EXPECTED_KIRO_LAUNCHER = (
    "import os,sys,runpy;"
    "p=os.path.join(os.getcwd(),'.kiro','hooks-bin','kiro_hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
# The shared interpreter and the interpreter flags the default command starts with.
SHARED_INTERPRETER = "python"
INTERPRETER_FLAGS = "-I -X utf8"
WORD_SEPARATOR = " "

# A `hooks.preToolUse` entry names the tool it runs for in `matcher` (design D13).
KEY_PRE_TOOL_USE = "preToolUse"
KEY_MATCHER = "matcher"
# The Kiro event the `preToolUse` entries start, as `kiro_command` takes it (a key of `kiro_hooks.EVENTS`).
EVENT_PRE_TOOL_USE = "preToolUse"
MATCHER_FS_WRITE = "fs_write"
MATCHER_EXECUTE_BASH = "execute_bash"
# The descriptors whose `hooks.preToolUse` held an `execute_bash` entry before issue #170; each keeps it (design D13).
DESCRIPTORS_WITH_EXECUTE_BASH = (
    "dead-code-removal-agent.json",
    "doc-reviewer-agent.json",
    "issue-housekeeping-agent.json",
    "issue-intake-agent.json",
    "issue-work-orchestrator.json",
    "product-management-agent.json",
    "spec-conductor.json",
    "spec-implementer.json",
)


@pytest.fixture
def kiro_hooks() -> Iterator[ModuleType]:
    """``src/hooks/kiro_hooks.py``, loaded by path as a fresh module with ``src/hooks/`` first on ``sys.path``;
    ``sys.path`` and the ``kiro_hooks``, ``hooks`` and ``hooklib`` entries of ``sys.modules`` are restored after the
    test."""
    assert KIRO_HOOKS_PATH.is_file(), f"{KIRO_HOOKS_PATH.relative_to(ROOT).as_posix()} does not exist"
    saved_path = list(sys.path)
    saved_modules = {name: sys.modules.pop(name) for name in HOOK_MODULES if name in sys.modules}
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        spec = importlib.util.spec_from_file_location(name=KIRO_HOOKS_MODULE, location=KIRO_HOOKS_PATH)
        assert spec is not None and spec.loader is not None, f"cannot load {KIRO_HOOKS_PATH}"
        module = importlib.util.module_from_spec(spec=spec)
        sys.modules[KIRO_HOOKS_MODULE] = module
        spec.loader.exec_module(module=module)
        yield module
    finally:
        for name in HOOK_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path


def _descriptor_hook_commands() -> List[Tuple[str, str, object]]:
    """Every hook entry's command of every Kiro agent descriptor: (descriptor file name, event key, command)."""
    found: List[Tuple[str, str, object]] = []
    for path in sorted(KIRO_AGENTS_DIR.glob(DESCRIPTOR_GLOB)):
        data = json.loads(path.read_text(encoding="utf-8"))
        hooks_by_event: Dict[str, object] = data.get(KEY_HOOKS) or {}
        assert isinstance(hooks_by_event, dict), f"{path.name}: `{KEY_HOOKS}` is not an object"
        for event_key, entries in hooks_by_event.items():
            assert isinstance(entries, list), f"{path.name}: `{KEY_HOOKS}.{event_key}` is not a list"
            for entry in entries:
                assert isinstance(entry, dict), f"{path.name}: an entry of `{KEY_HOOKS}.{event_key}` is no object"
                found.append((path.name, event_key, entry.get(KEY_COMMAND)))
    return found


def test_the_kiro_launcher_is_the_program_the_descriptors_carry(kiro_hooks: ModuleType) -> None:
    assert hasattr(kiro_hooks, ATTR_KIRO_LAUNCHER), f"kiro_hooks defines no {ATTR_KIRO_LAUNCHER}"
    assert kiro_hooks.KIRO_LAUNCHER == EXPECTED_KIRO_LAUNCHER


def test_every_descriptor_hook_command_is_the_builders_string(kiro_hooks: ModuleType) -> None:
    assert hasattr(kiro_hooks, ATTR_KIRO_COMMAND), f"kiro_hooks defines no {ATTR_KIRO_COMMAND}"
    commands = _descriptor_hook_commands()
    assert commands, f"no hook command found in {KIRO_AGENTS_DIR.relative_to(ROOT).as_posix()}/{DESCRIPTOR_GLOB}"
    mismatches = []
    for file_name, event_key, command in commands:
        if not isinstance(command, str) or not command.split():
            mismatches.append(f"{file_name} {KEY_HOOKS}.{event_key}: no command string ({command!r})")
            continue
        expected = kiro_hooks.kiro_command(event=command.split()[-1])
        if command != expected:
            mismatches.append(f"{file_name} {KEY_HOOKS}.{event_key}:\n  carries {command!r}\n  builder {expected!r}")
    assert not mismatches, "descriptor hook commands that are not kiro_command(<event>):\n" + "\n".join(mismatches)


def test_the_default_kiro_command_starts_the_shared_interpreter_with_the_flags(kiro_hooks: ModuleType) -> None:
    assert hasattr(kiro_hooks, ATTR_KIRO_COMMAND), f"kiro_hooks defines no {ATTR_KIRO_COMMAND}"
    events = list(kiro_hooks.EVENTS)
    assert events, "kiro_hooks.EVENTS names no event"
    for event in events:
        command = kiro_hooks.kiro_command(event=event)
        assert command.startswith(SHARED_INTERPRETER + WORD_SEPARATOR), f"{event}: {command!r}"
        assert command.startswith(SHARED_INTERPRETER + WORD_SEPARATOR + INTERPRETER_FLAGS + WORD_SEPARATOR), (
            f"{event}: {command!r} does not carry {INTERPRETER_FLAGS} after the interpreter"
        )
        assert command.split()[-1] == event, f"{event}: {command!r} does not end with its event"


def _pre_tool_use_by_descriptor() -> List[Tuple[str, object]]:
    """Every Kiro agent descriptor's ``hooks.preToolUse`` value: (descriptor file name, the value, None when the
    descriptor's ``hooks`` holds no ``preToolUse``)."""
    found: List[Tuple[str, object]] = []
    for path in sorted(KIRO_AGENTS_DIR.glob(DESCRIPTOR_GLOB)):
        data = json.loads(path.read_text(encoding="utf-8"))
        hooks_by_event: Dict[str, object] = data.get(KEY_HOOKS) or {}
        assert isinstance(hooks_by_event, dict), f"{path.name}: `{KEY_HOOKS}` is not an object"
        found.append((path.name, hooks_by_event.get(KEY_PRE_TOOL_USE)))
    return found


def _commands_for_matcher(entries: object, matcher: str) -> List[object]:
    """The commands of the entries of one ``hooks.preToolUse`` value whose ``matcher`` is ``matcher``; none when the
    value is not a list."""
    if not isinstance(entries, list):
        return []
    return [
        entry.get(KEY_COMMAND) for entry in entries if isinstance(entry, dict) and entry.get(KEY_MATCHER) == matcher
    ]


def _matchers(entries: object) -> object:
    """The matchers of one ``hooks.preToolUse`` value, for a failure message; the value itself when it is no list."""
    if not isinstance(entries, list):
        return entries
    return [entry.get(KEY_MATCHER) if isinstance(entry, dict) else entry for entry in entries]


def test_every_descriptor_runs_pre_tool_use_for_fs_write(kiro_hooks: ModuleType) -> None:
    assert hasattr(kiro_hooks, ATTR_KIRO_COMMAND), f"kiro_hooks defines no {ATTR_KIRO_COMMAND}"
    assert EVENT_PRE_TOOL_USE in kiro_hooks.EVENTS, f"kiro_hooks.EVENTS names no {EVENT_PRE_TOOL_USE}"
    expected = kiro_hooks.kiro_command(event=EVENT_PRE_TOOL_USE)
    descriptors = _pre_tool_use_by_descriptor()
    assert descriptors, f"no descriptor found in {KIRO_AGENTS_DIR.relative_to(ROOT).as_posix()}/{DESCRIPTOR_GLOB}"
    names = {name for name, _ in descriptors}
    absent = [name for name in DESCRIPTORS_WITH_EXECUTE_BASH if name not in names]
    assert not absent, f"descriptors that ran preToolUse for {MATCHER_EXECUTE_BASH} no longer exist: {absent}"
    problems = []
    for name, entries in descriptors:
        execute_bash_commands = _commands_for_matcher(entries=entries, matcher=MATCHER_EXECUTE_BASH)
        if name in DESCRIPTORS_WITH_EXECUTE_BASH and expected not in execute_bash_commands:
            problems.append(f"{name}: lost its {MATCHER_EXECUTE_BASH} entry ({_matchers(entries=entries)!r})")
        if expected not in _commands_for_matcher(entries=entries, matcher=MATCHER_FS_WRITE):
            problems.append(
                f"{name}: {KEY_HOOKS}.{KEY_PRE_TOOL_USE} holds no {MATCHER_FS_WRITE} entry with the builder's command"
                f" ({_matchers(entries=entries)!r})"
            )
    assert not problems, (
        f"descriptors whose {KEY_HOOKS}.{KEY_PRE_TOOL_USE} is not kiro_command({EVENT_PRE_TOOL_USE!r}) for"
        f" {MATCHER_FS_WRITE} beside every {MATCHER_EXECUTE_BASH} entry:\n" + "\n".join(problems)
    )
