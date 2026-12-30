"""The engine's framework entries agree with the hook runtime (issue #170, ``tasks.md`` task 1.3; AC-4.1; design D4
"The formats", DL-024).

``framework_installer/structured.py`` recognises the framework's hook group of a ``.claude/settings.json`` copy as
``hooks._is_dispatcher_entry`` does: its ``args`` hold the launcher or an earlier release's launcher, or its command
and args hold the dispatcher's path in either separator. The engine imports nothing from ``src/hooks/``, so it keeps its
own copies, ``structured.LAUNCHER``, ``structured.PREVIOUS_LAUNCHERS`` and ``structured.DISPATCHER_PATHS``, and this
test pins each to ``hooks.LAUNCHER``, ``hooks.PREVIOUS_LAUNCHERS`` and ``hooks.DISPATCHER_PATHS`` of this checkout's
``src/hooks/hooks.py``: a launcher the hook runtime changes and the engine does not would make the union keep the
framework's old group as a project entry and add the new one beside it (D4 "Alternatives").

The release's framework entries are its sources of those entries (issue #170, ``tasks.md`` task 2.3; AC-4.1; design D3
"The shipped sources"): the three ``framework-entries`` templates under ``templates``. Each source equals what it is
taken from in this checkout, so a source cannot drift from the setup prompt or the hook runtime it restates. The
oracles are read in the test, never copied into it: the ``hooks`` member of ``hooks.registration_block()`` of
``src/hooks/`` (the ``framework-paths`` gate included), and the fenced blocks of ``prompts/setup-claude.txt`` Part 5.1,
Part 8.1 and PART 3. A part is the text from its heading to the next ``## PART`` or ``### Part`` heading, and its block
is its first fenced block, as ``test_setup_prompts_gitignore.py`` cuts PART 3. A ``CLAUDE.md`` section and a
``.gitignore`` entry line are cut as design D4 "The formats" cuts them, CR LF read as LF; a section is compared without
the blank lines that end it, as the union appends a section after one blank line. Each test asserts its template
``is_file()`` before it reads it.

Loading: as ``test_framework_install_layout.py`` loads it, the shared
``src/payload/test/framework_installer_fixtures.py`` is loaded by path at import, and the engine is loaded by
``load_installer(monkeypatch=...)`` in the test's own body, inside its ``pytest.MonkeyPatch.context()``, so while task
1.12 has not written ``structured.py`` the test fails on that assertion. ``src/hooks/hooks.py`` is loaded by path with
``src/hooks/`` first on ``sys.path`` (it imports ``hooklib``), as ``test_kiro_hook_commands.py`` loads
``kiro_hooks.py``: the ``hooks`` and ``hooklib`` entries of ``sys.modules`` are taken out for the test and put back
after it, so an installed copy another test loaded is neither used here nor replaced. The registration discovers the
gates by importing each ``gate_*.py`` of ``src/hooks/`` by name, so those names are taken out of ``sys.modules`` while
it runs and put back after it, for the same reason. This test lives in ``test/`` because it reads both ``src/hooks/``
and ``src/payload/``, and the hooks suite is installed into projects, where ``src/payload/`` does not exist.

Rows:

* ``test_dispatcher_recognition_is_the_hooks_one`` (AC-4.1, D4, DL-024): ``structured.LAUNCHER`` equals
  ``hooks.LAUNCHER``, ``structured.PREVIOUS_LAUNCHERS`` equals ``hooks.PREVIOUS_LAUNCHERS`` and
  ``structured.DISPATCHER_PATHS`` equals ``hooks.DISPATCHER_PATHS``.
* ``test_settings_hooks_are_the_registration`` (AC-4.1, D3): the settings template's ``hooks`` member equals the
  ``hooks`` member of ``registration_block()``, whose ``PreToolUse`` matcher names every tool of the ``framework-paths``
  gate.
* ``test_settings_permissions_are_the_untailored_baseline`` (AC-4.1, D3): the settings template is an object of
  ``permissions`` and ``hooks``; its ``permissions`` are the Part 5.1 ``Bash(...)`` allow rules and ``Read(...)`` deny
  rules in the prompt's order, and none is an MCP or an ``aws`` rule.
* ``test_claude_md_sections_are_setup_sections`` (AC-4.1, D3): the ``CLAUDE.md`` template holds no preamble and the
  Part 8.1 template's ``## Always`` and ``## Fleet conventions (all agents and the main session)`` sections, in order.
* ``test_gitignore_lines_are_setup_lines`` (AC-4.1, D3): the ``.gitignore`` template's entry lines are PART 3's entry
  lines except ``config/gitlab.json``, in the prompt's order.

Run: ``python scripts/run_tests.py test/test_framework_entries.py``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Iterator, List, Set, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = ROOT / "src" / "payload" / "test" / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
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

# --- The hook runtime -----------------------------------------------------------------------------------------------
HOOKS_DIR = ROOT / "src" / "hooks"
HOOKS_PATH = HOOKS_DIR / "hooks.py"
HOOKS_MODULE = "hooks"
#: The modules loading `hooks.py` brings into `sys.modules`, swapped out for the test and restored after it.
HOOK_MODULES = (HOOKS_MODULE, "hooklib")

# --- The names compared (design D4 "The formats", DL-024) -----------------------------------------------------------
STRUCTURED_MODULE = "structured"
NAME_LAUNCHER = "LAUNCHER"
NAME_PREVIOUS_LAUNCHERS = "PREVIOUS_LAUNCHERS"
NAME_DISPATCHER_PATHS = "DISPATCHER_PATHS"
RECOGNITION_NAMES = (NAME_LAUNCHER, NAME_PREVIOUS_LAUNCHERS, NAME_DISPATCHER_PATHS)

# --- The release's sources of the framework entries (design D3 "The shipped sources") ------------------------------
ENTRIES_DIR = ROOT / "templates" / "framework-entries"
SETTINGS_TEMPLATE = ENTRIES_DIR / "settings.json.template"
CLAUDE_MD_TEMPLATE = ENTRIES_DIR / "CLAUDE.md.template"
GITIGNORE_TEMPLATE = ENTRIES_DIR / "gitignore.template"
SOURCE_MISSING = "does not exist: the release carries no such source of framework entries yet (issue #170, D3)"
CR_LF = "\r\n"
LF = "\n"

# --- The registration, the oracle of the settings source's `hooks` (design D3) --------------------------------------
NAME_REGISTRATION_BLOCK = "registration_block"
NAME_DISCOVER_GATES = "discover_gates"
REGISTRATION_NAMES = (NAME_REGISTRATION_BLOCK, NAME_DISCOVER_GATES)
GATE_GLOB = "gate_*.py"
#: The gate this change adds (design D12), and the dispatcher's name of the event it runs on.
FRAMEWORK_PATHS_GATE = "framework-paths"
GATE_EVENT = "pre-tool-use"
#: The settings members the registration writes: `hooks` maps an event to its groups, a tool event's group a matcher.
FIELD_HOOKS = "hooks"
FIELD_MATCHER = "matcher"
PRE_TOOL_USE = "PreToolUse"
MATCHER_SEPARATOR = "|"

# --- The setup prompt, the oracle of every other source (design D3) -------------------------------------------------
SETUP_PROMPT = ROOT / "prompts" / "setup-claude.txt"
PART_5_1_TITLE = "### Part 5.1 — "
PART_8_1_TITLE = "### Part 8.1 — "
PART_3_TITLE = "## PART 3 — "
#: What ends a part: the next part or sub-part heading.
NEXT_PART_RE = re.compile(pattern=r"^#{2,3} (?:PART|Part) ", flags=re.MULTILINE)
FENCED_BLOCK_RE = re.compile(pattern=r"^```[^\n]*\n(?P<body>.*?)^```[ \t]*$", flags=re.MULTILINE | re.DOTALL)
FENCED_BODY = "body"

# --- `.claude/settings.json` permissions (Part 5.1 and its "Tailor to the project" list) ----------------------------
FIELD_PERMISSIONS = "permissions"
FIELD_ALLOW = "allow"
FIELD_DENY = "deny"
SETTINGS_MEMBERS = (FIELD_HOOKS, FIELD_PERMISSIONS)
#: The rules the "Tailor to the project" list never drops: the `Bash(...)` allow rules and the `Read(...)` deny rules.
KEPT_ALLOW_PREFIX = "Bash("
KEPT_DENY_PREFIX = "Read("
#: The rules the list drops for a project that does not need them, which stay project entries.
TAILORED_PREFIXES = ("mcp__", "Bash(aws ")

# --- `CLAUDE.md` sections (Part 8.1's template; design D4 `SectionFormat`) -------------------------------------------
HEADING_PREFIX = "## "
FENCE = "```"
ALWAYS_HEADING = "## Always"
FLEET_HEADING = "## Fleet conventions (all agents and the main session)"
FRAMEWORK_HEADINGS = (ALWAYS_HEADING, FLEET_HEADING)

# --- `.gitignore` entry lines (PART 3's block; design D4 `LineFormat`) -----------------------------------------------
COMMENT_PREFIX = "#"
#: A project's own line, never a framework entry (AC-4.1, D3).
PROJECT_GITIGNORE_LINE = "config/gitlab.json"

#: A level-2 section of a `CLAUDE.md` text: its heading line and its text without the blank lines that end it.
Section = Tuple[str, str]


@pytest.fixture
def hooks_module() -> Iterator[ModuleType]:
    """``src/hooks/hooks.py``, loaded by path as a fresh module with ``src/hooks/`` first on ``sys.path``; ``sys.path``
    and the ``hooks`` and ``hooklib`` entries of ``sys.modules`` are restored after the test."""
    assert HOOKS_PATH.is_file(), f"{HOOKS_PATH.relative_to(ROOT).as_posix()} does not exist"
    saved_path = list(sys.path)
    saved_modules = {name: sys.modules.pop(name) for name in HOOK_MODULES if name in sys.modules}
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        spec = importlib.util.spec_from_file_location(name=HOOKS_MODULE, location=HOOKS_PATH)
        assert spec is not None and spec.loader is not None, f"cannot load {HOOKS_PATH}"
        module = importlib.util.module_from_spec(spec=spec)
        sys.modules[HOOKS_MODULE] = module
        spec.loader.exec_module(module=module)
        yield module
    finally:
        for name in HOOK_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path


@contextmanager
def _product_gates() -> Iterator[None]:
    """While it is open, discovery imports each ``gate_*.py`` of ``src/hooks/`` afresh: the gate names are taken out of
    ``sys.modules`` on entry, and on exit what discovery imported is dropped and what was there is put back."""
    names = tuple(path.stem for path in sorted(HOOKS_DIR.glob(pattern=GATE_GLOB)))
    saved_modules = {name: sys.modules.pop(name) for name in names if name in sys.modules}
    try:
        yield
    finally:
        for name in names:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _read_source(*, path: Path) -> str:
    """A source of framework entries, CR LF read as LF, after asserting that the release carries it."""
    assert path.is_file(), f"{_relative(path=path)} {SOURCE_MISSING}"
    return path.read_text(encoding="utf-8").replace(CR_LF, LF)


def _settings_source() -> Dict[str, Any]:
    """The settings source, parsed: a JSON object."""
    settings = json.loads(s=_read_source(path=SETTINGS_TEMPLATE))
    assert isinstance(settings, dict), f"{_relative(path=SETTINGS_TEMPLATE)} is no JSON object"
    return settings


def _part_block(*, title: str) -> str:
    """The body of the first fenced block of the setup prompt's part whose heading starts with ``title``."""
    assert SETUP_PROMPT.is_file(), f"{_relative(path=SETUP_PROMPT)} does not exist"
    text = SETUP_PROMPT.read_text(encoding="utf-8").replace(CR_LF, LF)
    heading = re.compile(pattern=rf"^{re.escape(title)}", flags=re.MULTILINE).search(string=text)
    assert heading is not None, f"{_relative(path=SETUP_PROMPT)} has no heading `{title}` in column 1"
    following = NEXT_PART_RE.search(string=text, pos=heading.end())
    part_end = len(text) if following is None else following.start()
    fence = FENCED_BLOCK_RE.search(string=text, pos=heading.end(), endpos=part_end)
    assert fence is not None, f"{_relative(path=SETUP_PROMPT)}: the part `{title}` has no fenced block"
    return fence.group(FENCED_BODY)


def _sections(*, text: str) -> Tuple[str, List[Section]]:
    """The preamble of a ``CLAUDE.md`` text and its level-2 sections, as design D4 cuts them: a section starts at a
    line that starts with ``## `` outside a fenced code block and runs through the line before the next one."""
    preamble: List[str] = []
    runs: List[List[str]] = []
    fenced = False
    for line in text.split(LF):
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and line.startswith(HEADING_PREFIX):
            runs.append([])
        (runs[-1] if runs else preamble).append(line)
    return LF.join(preamble), [(run[0], LF.join(run).rstrip(LF)) for run in runs]


def _entry_lines(*, text: str) -> List[str]:
    """The entry lines of a ``.gitignore`` text, as design D4 cuts them: each line that is not blank and does not
    start with ``#``, without its trailing white space."""
    return [line.rstrip() for line in text.split(LF) if line.rstrip() and not line.startswith(COMMENT_PREFIX)]


def test_dispatcher_recognition_is_the_hooks_one(hooks_module: ModuleType) -> None:
    """AC-4.1, D4, DL-024: the engine recognises the framework's hook group by the hook runtime's own launcher and
    dispatcher paths."""
    for name in RECOGNITION_NAMES:
        assert hasattr(hooks_module, name), f"src/hooks/hooks.py defines no {name}"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        structured = installer.module(name=STRUCTURED_MODULE, names=RECOGNITION_NAMES)
        assert structured.LAUNCHER == hooks_module.LAUNCHER, "structured.LAUNCHER is not hooks.LAUNCHER"
        assert structured.PREVIOUS_LAUNCHERS == hooks_module.PREVIOUS_LAUNCHERS, (
            "structured.PREVIOUS_LAUNCHERS is not hooks.PREVIOUS_LAUNCHERS"
        )
        assert structured.DISPATCHER_PATHS == hooks_module.DISPATCHER_PATHS, (
            f"structured.DISPATCHER_PATHS is {structured.DISPATCHER_PATHS!r}, not {hooks_module.DISPATCHER_PATHS!r}"
        )


def test_settings_hooks_are_the_registration(hooks_module: ModuleType) -> None:
    """AC-4.1, D3: the settings source's ``hooks`` member is the ``hooks`` member of ``registration_block()`` of
    ``src/hooks/``, whose ``PreToolUse`` matcher names every tool of the ``framework-paths`` gate."""
    for name in REGISTRATION_NAMES:
        assert hasattr(hooks_module, name), f"src/hooks/hooks.py defines no {name}"
    with _product_gates():
        registration = json.loads(s=hooks_module.registration_block())[FIELD_HOOKS]
        discovered = hooks_module.discover_gates(event=GATE_EVENT, hooks_dir=HOOKS_DIR)
    gates = {gate_name: gate_tools for gate_name, _order, gate_tools, _run in discovered}
    assert gates.get(FRAMEWORK_PATHS_GATE), f"src/hooks/ declares no `{FRAMEWORK_PATHS_GATE}` gate with TOOLS"
    matched: Set[str] = set()
    for group in registration.get(PRE_TOOL_USE, []):
        matched.update(str(group.get(FIELD_MATCHER, "")).split(MATCHER_SEPARATOR))
    unmatched = sorted(set(gates[FRAMEWORK_PATHS_GATE]) - matched)
    assert not unmatched, f"the registration's {PRE_TOOL_USE} matcher names none of {unmatched}"
    settings = _settings_source()
    assert FIELD_HOOKS in settings, f"{_relative(path=SETTINGS_TEMPLATE)} has no `{FIELD_HOOKS}` member"
    assert settings[FIELD_HOOKS] == registration, (
        f"{_relative(path=SETTINGS_TEMPLATE)}: `{FIELD_HOOKS}` is not the `{FIELD_HOOKS}` member of "
        f"hooks.registration_block() of src/hooks/ (events {sorted(settings[FIELD_HOOKS])} against "
        f"{sorted(registration)}; regenerate it with `python src/hooks/hooks.py registration`)"
    )


def test_settings_permissions_are_the_untailored_baseline() -> None:
    """AC-4.1, D3: the settings source's ``permissions`` are the Part 5.1 rules that its "Tailor to the project" list
    never drops, in the prompt's order: the ``Bash(...)`` allow rules and the ``Read(...)`` deny rules."""
    baseline = json.loads(s=_part_block(title=PART_5_1_TITLE))[FIELD_PERMISSIONS]
    expected = {
        FIELD_ALLOW: [rule for rule in baseline[FIELD_ALLOW] if rule.startswith(KEPT_ALLOW_PREFIX)],
        FIELD_DENY: [rule for rule in baseline[FIELD_DENY] if rule.startswith(KEPT_DENY_PREFIX)],
    }
    assert expected[FIELD_ALLOW] and expected[FIELD_DENY], f"Part 5.1's baseline gives no kept rules: {expected}"
    settings = _settings_source()
    assert sorted(settings) == sorted(SETTINGS_MEMBERS), (
        f"{_relative(path=SETTINGS_TEMPLATE)} has the members {sorted(settings)}, not {sorted(SETTINGS_MEMBERS)}"
    )
    permissions = settings[FIELD_PERMISSIONS]
    assert isinstance(permissions, dict), f"{_relative(path=SETTINGS_TEMPLATE)}: `{FIELD_PERMISSIONS}` is no object"
    tailored = [
        rule
        for rules in permissions.values()
        if isinstance(rules, list)
        for rule in rules
        if str(rule).startswith(TAILORED_PREFIXES)
    ]
    assert not tailored, f"{_relative(path=SETTINGS_TEMPLATE)} holds the rules a project may drop: {tailored}"
    assert permissions == expected, (
        f"{_relative(path=SETTINGS_TEMPLATE)}: `{FIELD_PERMISSIONS}` is {permissions}, not Part 5.1's "
        f"`Bash(...)` allow and `Read(...)` deny rules {expected}"
    )


def test_claude_md_sections_are_setup_sections() -> None:
    """AC-4.1, D3: the ``CLAUDE.md`` source holds Part 8.1's ``## Always`` and ``## Fleet conventions (all agents and
    the main session)`` sections, in order, and nothing else."""
    _template_preamble, template_sections = _sections(text=_part_block(title=PART_8_1_TITLE))
    expected = [section for section in template_sections if section[0] in FRAMEWORK_HEADINGS]
    assert [heading for heading, _text in expected] == list(FRAMEWORK_HEADINGS), (
        f"Part 8.1's template has the sections {[heading for heading, _text in template_sections]}, not each of "
        f"{list(FRAMEWORK_HEADINGS)} once"
    )
    preamble, sections = _sections(text=_read_source(path=CLAUDE_MD_TEMPLATE))
    assert not preamble.strip(), f"{_relative(path=CLAUDE_MD_TEMPLATE)} has text before its first section: {preamble!r}"
    assert [heading for heading, _text in sections] == list(FRAMEWORK_HEADINGS), (
        f"{_relative(path=CLAUDE_MD_TEMPLATE)} has the sections {[heading for heading, _text in sections]}, not "
        f"{list(FRAMEWORK_HEADINGS)}"
    )
    differing = [heading for (heading, text), (_heading, wanted) in zip(sections, expected) if text != wanted]
    assert not differing, f"{_relative(path=CLAUDE_MD_TEMPLATE)}: the sections {differing} are not Part 8.1's"


def test_gitignore_lines_are_setup_lines() -> None:
    """AC-4.1, D3: the ``.gitignore`` source's entry lines are PART 3's entry lines, in order, except a project's own
    ``config/gitlab.json``."""
    expected = [line for line in _entry_lines(text=_part_block(title=PART_3_TITLE)) if line != PROJECT_GITIGNORE_LINE]
    assert expected, "PART 3's `.gitignore` block has no entry line"
    lines = _entry_lines(text=_read_source(path=GITIGNORE_TEMPLATE))
    assert lines == expected, (
        f"{_relative(path=GITIGNORE_TEMPLATE)} has the entry lines {lines}, not PART 3's {expected} "
        f"(`{PROJECT_GITIGNORE_LINE}` left out)"
    )
