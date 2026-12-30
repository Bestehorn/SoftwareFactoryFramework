"""Tests of the installer engine's structured files, ``framework_installer.structured`` (issue #170, ``tasks.md`` task
1.3; AC-4.1, AC-4.2; design D3 "Trees", D4, § Testing Strategy, § Correctness Properties AC-4.1 and AC-4.2).

Loading: as in ``test_framework_installer_planning.py``, the shared ``framework_installer_fixtures.py`` is loaded by
path at import, and the engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function (the
``tasks.md`` preamble). ``structured.py`` is the first engine module each test imports, so while task 1.12 has not
written it each test fails on that assertion; ``errors.EntriesError`` and every name a test reads are asserted defined
before they are read. The module is pure (design § Components): no test here starts git or reads a file.

The interface these tests fix for ``framework_installer.structured`` (design § Components names the symbols; this is the
interface task 1.12 builds):

* ``EntryFormat``: abstract (``inspect.isabstract``), with the subclasses ``SettingsEntriesFormat``, ``SectionFormat``
  and ``LineFormat``. ``FORMATS`` maps each structured install path to an instance of its format, whose ``tree`` is the
  tree D3 "Trees" reads the path in: ``.claude/settings.json`` a ``SettingsEntriesFormat`` (``claude``), ``CLAUDE.md`` a
  ``SectionFormat`` (``claude``) and ``.gitignore`` a ``LineFormat`` (``shared``).
* An entry's identity is a tuple of strings (the lock records it as a JSON list): ``("permissions", <list name>,
  <rule>)``; ``("hooks", <Event>)`` for a group that runs the dispatcher; ``(<heading line>,)``, the heading line
  without its LF; ``(<the line without trailing white space>,)``. A group that does not run the dispatcher has the
  identity ``("hooks", <Event>, <its canonical JSON>)``, whose form these tests never pass in.
* ``union(*, path, copy, own, target)``: ``path`` a key of ``FORMATS``; ``copy`` the project copy's bytes, None for a
  missing file; ``own`` the identities the lock records for the path as the framework's own; ``target`` the bytes of
  the target release's source for the path, None when the target carries none. It returns the bytes D4 "The union"
  gives, and raises ``errors.EntriesError`` for a copy its format cannot parse.
* ``structured_outcomes(*, copies, own, targets)``: ``copies`` maps each judged path to its copy (None: missing);
  ``own`` and ``targets`` map a path to its own identities and to its target source, and a path absent from either has
  none. It returns a mapping of each path of ``copies`` to its ``StructuredOutcome``.
* ``StructuredOutcome``: ``category``, the word ``plan`` prints for the path (``merge`` or ``changed since install``,
  plain ``str`` values as ``project.STATE_*`` are) or None for an unnamed path; ``content``, the union's bytes, which
  ``apply`` writes, when ``category`` is ``merge``.
* ``errors.EntriesError``: an ``errors.InstallerError``. ``errors.ReleaseError``: what ``union`` and
  ``structured_outcomes`` raise for a target source the format cannot parse (DL-029).

The oracle (§ Correctness Properties AC-4.1, AC-4.2): ``FormatOracle`` restates D4's entry, identity and project text of
each format (``SettingsOracle``, ``SectionOracle``, ``LineOracle``) and parses the copy, the target and the union with
them, never with engine code. A copy is customised when it holds a target identity otherwise than as exactly one entry
equal to the target's (settings as parsed JSON, sections and lines as text with CR LF read as LF); its outcome is
``changed since install``. For any other copy, the union's entries, per list or event of the settings and over the
whole file otherwise, are the copy's in their order less each whose identity ``own`` holds and the target lacks, then
the target's that the copy lacks, in the target's order, each identity once. The project text is kept: the settings'
other members and their places (a new member goes at the end of its object), a ``CLAUDE.md`` preamble, the comment
lines of a ``.gitignore``. Settings are rendered as ``json.dumps(indent=2, ensure_ascii=False)`` plus LF. The outcome
is ``merge``, with the union as its content, when an entry is removed or appended, and unnamed otherwise, when the
union equals the copy. The drawn copies hold each project identity once (``generator_failures`` asserts it), since D4
says nothing of a copy that repeats one. A section, and a preamble, is compared without the blank lines that end it:
the one blank line D4 puts before an appended section ends the section before it, and the literal unions pin those
bytes; every drawn section ends in one blank line, so the comparison and D4's text comparison agree on the drawn
copies. The literal unions are checked against the oracle (``literal_example_failures``) before any engine call, so
the examples and the property state one rule.

Rows:

* ``test_union_holds_unowned_and_target_entries`` (AC-4.1, AC-4.2): Hypothesis per format over a target's entries (or
  no target), an ``own`` set, and a copy whose entries are drawn from the target's (equal, repeated or altered), from
  project entries and from framework entries the target dropped, with project text and CR LF: the relation above.
* ``test_missing_copy_holds_no_entry`` (AC-4.2): a missing copy unions to the target's literal entries, ``merge``.
* ``test_union_keeps_project_text_in_place`` (AC-4.1): literal files, the union's literal bytes: a ``CLAUDE.md``
  preamble and the project's own section, ``.gitignore`` comments, and the settings' ``$schema``, ``env``,
  ``permissions.defaultMode`` and ``permissions.blockWritesOutsideWorkingDirectories``, each byte-equal and in place.
* ``test_project_hook_group_is_kept`` (AC-4.1): a group whose command is ``python tools/secret_hooks.py`` is a project
  entry, kept in place, also under an event whose dispatcher group ``own`` holds and the target dropped.
* ``test_customised_framework_entry_is_left_to_merge`` (AC-4.2): a tailored ``## Always`` section, a dispatcher group
  in an older launcher form (either separator), one that runs an earlier release's launcher
  (``hooks.PREVIOUS_LAUNCHERS``) and two dispatcher groups for one event: ``changed since install``.
* ``test_formatting_alone_is_no_change`` (AC-4.2): a re-indented and a compact settings copy, and CR LF copies of all
  three files, are unnamed, and their union equals the copy.
* ``test_unparsable_copy_raises_entries_error`` (AC-4.2): a copy that is not UTF-8 (each path), a settings copy that is
  not JSON, not a JSON object, whose ``permissions`` or ``hooks`` is not a JSON object or whose event is not a list,
  and a settings copy that holds a list of the target as no list, make ``union`` raise ``EntriesError`` with its
  refusal, and the path is named ``changed since install``.
* ``test_unparsable_target_source_is_a_release_error`` (DL-029): each unparsable copy, as the target release's source,
  makes ``union`` and ``structured_outcomes`` raise ``errors.ReleaseError`` naming the path and the refusal.
* ``test_shapeless_hook_group_is_a_project_entry`` (AC-4.1): a group that is not an object, or whose ``hooks`` is not a
  list, runs no dispatcher, even one that names the dispatcher's path: it is kept in place, the target's group after.
* ``test_tailored_permissions_are_kept`` (AC-4.1, design D3 "The shipped sources"): a copy without the AWS and MCP rules
  of ``prompts/setup-claude.txt`` Part 5.1 keeps them absent, even where ``own`` names them.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_structured.py`` (pure: no git, no network).
"""

from __future__ import annotations

import abc
import collections.abc
import importlib.util
import inspect
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import hypothesis
import pytest
from hypothesis import strategies as st

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "framework_installer_fixtures.py"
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

# --- The engine's names (design § Components, D4) -------------------------------------------------------------------
STRUCTURED_MODULE = "structured"
ERRORS_MODULE = "errors"
NAME_ENTRY_FORMAT = "EntryFormat"
NAME_SETTINGS_FORMAT = "SettingsEntriesFormat"
NAME_SECTION_FORMAT = "SectionFormat"
NAME_LINE_FORMAT = "LineFormat"
NAME_FORMATS = "FORMATS"
NAME_UNION = "union"
NAME_OUTCOME = "StructuredOutcome"
NAME_OUTCOMES = "structured_outcomes"
STRUCTURED_NAMES: Tuple[str, ...] = (
    NAME_ENTRY_FORMAT,
    NAME_SETTINGS_FORMAT,
    NAME_SECTION_FORMAT,
    NAME_LINE_FORMAT,
    NAME_FORMATS,
    NAME_UNION,
    NAME_OUTCOME,
    NAME_OUTCOMES,
)
NAME_INSTALLER_ERROR = "InstallerError"
NAME_ENTRIES_ERROR = "EntriesError"
NAME_RELEASE_ERROR = "ReleaseError"
ERRORS_NAMES: Tuple[str, ...] = (NAME_INSTALLER_ERROR, NAME_ENTRIES_ERROR, NAME_RELEASE_ERROR)
ATTRIBUTE_TREE = "tree"
ATTRIBUTE_CATEGORY = "category"
ATTRIBUTE_CONTENT = "content"
OUTCOME_ATTRIBUTES: Tuple[str, ...] = (ATTRIBUTE_CATEGORY, ATTRIBUTE_CONTENT)

# --- The structured files and their formats (design D3 "Trees", D4 "The formats") -----------------------------------
SETTINGS_PATH = ".claude/settings.json"
CLAUDE_MD_PATH = "CLAUDE.md"
GITIGNORE_PATH = fx.GITIGNORE
STRUCTURED_PATHS: Tuple[str, ...] = (SETTINGS_PATH, CLAUDE_MD_PATH, GITIGNORE_PATH)
#: Each structured install path's format class and the tree it is read in.
FORMAT_CLASSES: Mapping[str, Tuple[str, str]] = MappingProxyType(
    {
        SETTINGS_PATH: (NAME_SETTINGS_FORMAT, fx.TREE_CLAUDE),
        CLAUDE_MD_PATH: (NAME_SECTION_FORMAT, fx.TREE_CLAUDE),
        GITIGNORE_PATH: (NAME_LINE_FORMAT, fx.TREE_SHARED),
    }
)

# --- The outcomes: the words `plan` prints (design D4 "`merge` or nothing", AC-4.2) ---------------------------------
MERGE = "merge"
CHANGED = "changed since install"

# --- Text -----------------------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
#: An encoding that writes a character outside ASCII as a byte UTF-8 cannot read.
LATIN_1 = "latin-1"
LF = "\n"
CRLF = "\r\n"
SPACE = " "
TAB = "\t"
Identity = Tuple[str, ...]

# --- The settings members (design D4 `SettingsEntriesFormat`; prompts/setup-claude.txt Part 5.1) --------------------
FIELD_SCHEMA = "$schema"
FIELD_ENV = "env"
FIELD_PERMISSIONS = "permissions"
FIELD_HOOKS = "hooks"
FIELD_DEFAULT_MODE = "defaultMode"
FIELD_BLOCK_WRITES = "blockWritesOutsideWorkingDirectories"
FIELD_MATCHER = "matcher"
FIELD_TYPE = "type"
FIELD_COMMAND = "command"
FIELD_ARGS = "args"
FIELD_TIMEOUT = "timeout"
LIST_ALLOW = "allow"
LIST_DENY = "deny"
LIST_ASK = "ask"
PERMISSION_LISTS: Tuple[str, ...] = (LIST_ALLOW, LIST_DENY, LIST_ASK)
#: The members of the settings object that hold entries; every other member is project text.
CONTAINER_MEMBERS = frozenset({FIELD_PERMISSIONS, FIELD_HOOKS})
SETTINGS_INDENT = 2
SCHEMA_URL = "https://json.schemastore.org/claude-code-settings.json"
DEFAULT_MODE = "acceptEdits"
#: A project's title with a character outside ASCII.
PROJECT_TITLE = "Pr\u00fcfstand"
#: A project member with a character outside ASCII, which `ensure_ascii=False` writes as it is.
ENV_MEMBER: Mapping[str, str] = MappingProxyType({"PROJECT_TITLE": PROJECT_TITLE})

# --- The hook events and the dispatcher (src/hooks/hooks.py `LAUNCHER`, `DISPATCHER_PATHS`, `registration_block`) ---
EVENT_PRE_TOOL_USE = "PreToolUse"
EVENT_STOP = "Stop"
EVENT_SESSION_START = "SessionStart"
EVENT_POST_TOOL_USE = "PostToolUse"
HOOK_EVENTS: Tuple[str, ...] = (EVENT_PRE_TOOL_USE, EVENT_STOP, EVENT_SESSION_START, EVENT_POST_TOOL_USE)
EVENT_ARGUMENTS: Mapping[str, str] = MappingProxyType(
    {
        EVENT_PRE_TOOL_USE: "pre-tool-use",
        EVENT_STOP: "stop",
        EVENT_SESSION_START: "session-start",
        EVENT_POST_TOOL_USE: "post-tool-use",
    }
)
#: `hooks.LAUNCHER`, written out: the program a framework group runs (design D4; DL-024 pins the engine's copy).
LAUNCHER = (
    "import os,sys,runpy;"
    "d=os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd();"
    "g=os.path.join(d,'.git');"
    "t=os.path.isfile(g) and open(g,'rb').read().decode('utf-8','replace').strip() or '';"
    "g=g if os.path.isdir(g) else t.startswith('gitdir:') and os.path.join(d,t[7:].strip()) or '';"
    "c=os.path.join(g,'commondir');"
    "c=g and (os.path.isfile(c) and os.path.join(g,open(c,'rb').read().decode('utf-8','replace').strip()) or g);"
    "f=c and os.path.join(c,'framework-root.json');"
    "e=f and os.path.exists(f);"
    "b=(e and os.path.isfile(f) and open(f,'rb').read().decode('latin-1') or '')"
    ".replace(chr(13),'').replace(chr(10),'');"
    "s=b.split(chr(34));"
    "v=all(' '<=x<='~' for x in b) and chr(92) not in b and len(s)==5"
    " and s[0].strip(' ')=='{' and s[1]=='root' and s[2].strip(' ')==':' and s[4].strip(' ')=='}' and s[3] or '';"
    "u=v and os.path.isabs(v) and (os.name!='nt' or v[1:3]==':/')"
    " and ' /' not in v+'/' and './' not in v+'/' and os.path.isdir(v);"
    "e and not u and sys.exit('no usable framework root in '+f);"
    "p=os.path.join(u and v or d,'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
#: `hooks.PREVIOUS_LAUNCHERS[0]`, written out: an earlier release's launcher, whose group is still the framework's.
PREVIOUS_LAUNCHER = (
    "import os,sys,runpy;"
    "p=os.path.join(os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd(),'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
INTERPRETER = "python"
INTERPRETER_FLAGS: Tuple[str, ...] = ("-I", "-X", "utf8")
PROGRAM_FLAG = "-c"
COMMAND_TYPE = "command"
DISPATCHER_TIMEOUT = 30
LONGER_TIMEOUT = 60
SHELL_MATCHER = "Bash"
WIDENED_MATCHER = "Bash|Write|Edit"
WRITE_MATCHER = "Write|Edit"
#: `hooks.DISPATCHER_PATHS`, written out: the dispatcher's path in an older command form, in either separator.
DISPATCHER_PATH_SLASH = ".claude/hooks/hooks.py"
DISPATCHER_PATH_BACKSLASH = ".claude\\hooks\\hooks.py"
DISPATCHER_PATHS: Tuple[str, ...] = (DISPATCHER_PATH_SLASH, DISPATCHER_PATH_BACKSLASH)
OLDER_COMMAND = "python {path} {event}"
#: A project's own hook commands: none runs the dispatcher, though the first two name a `*hooks.py` file.
PROJECT_HOOKS_COMMAND = "python tools/secret_hooks.py"
PROJECT_HOOKS_POST_COMMAND = "python tools/secret_hooks.py post"
LINT_HOOK_COMMAND = "npm run lint-hook"
PROJECT_COMMANDS: Tuple[str, ...] = (PROJECT_HOOKS_COMMAND, PROJECT_HOOKS_POST_COMMAND, LINT_HOOK_COMMAND)
PROJECT_TIMEOUT = 10

# --- `CLAUDE.md` sections (design D4 `SectionFormat`; prompts/setup-claude.txt Part 8.1) -----------------------------
HEADING_PREFIX = "## "
FENCE = "```"
FENCE_OPEN = "```markdown"
HEADING_ALWAYS = "## Always"
HEADING_FLEET = "## Fleet conventions (all agents and the main session)"
HEADING_THIS_PROJECT = "## This project"
HEADING_NOTES = "## Project notes"
HEADING_BUILD = "## Build"
#: A heading the lock may record as the framework's own and that no drawn file holds.
HEADING_DROPPED = "## A section an older release shipped"
TAILORED_LINE = "- Tailored by the project."

# --- `.gitignore` lines (design D4 `LineFormat`; prompts/setup-claude.txt PART 3) ------------------------------------
COMMENT_PREFIX = "#"
LINE_DROPPED = "an-older-release-dir/"

# --- The property -----------------------------------------------------------------------------------------------
PROPERTY_EXAMPLES = 200
NO_CUSTOMISATION = "none"
REPEATED = "repeated"
ALTERED = "altered"
CUSTOMISATIONS: Tuple[str, ...] = (NO_CUSTOMISATION, REPEATED, ALTERED)
SETTINGS_INDENTS: Tuple[Optional[int], ...] = (SETTINGS_INDENT, 4, None)
COMPACT_SEPARATORS = (",", ":")


# --- Building the literal files -------------------------------------------------------------------------------------


def dispatcher_group(
    *, event: str, matcher: Optional[str] = None, timeout: int = DISPATCHER_TIMEOUT, launcher: str = LAUNCHER
) -> Dict[str, Any]:
    """The group `hooks.py registration` prints for `event` (`hooks.registration_block`): the launcher in exec form;
    with `launcher` an earlier release's, the group that release registered."""
    hook = {
        FIELD_TYPE: COMMAND_TYPE,
        FIELD_COMMAND: INTERPRETER,
        FIELD_ARGS: [*INTERPRETER_FLAGS, PROGRAM_FLAG, launcher, EVENT_ARGUMENTS[event]],
        FIELD_TIMEOUT: timeout,
    }
    group: Dict[str, Any] = {FIELD_HOOKS: [hook]}
    return group if matcher is None else {FIELD_MATCHER: matcher, **group}


def framework_group(*, event: str) -> Dict[str, Any]:
    """The framework's group of `event` as a release carries it: the shell matcher for `PreToolUse` only."""
    return dispatcher_group(event=event, matcher=SHELL_MATCHER if event == EVENT_PRE_TOOL_USE else None)


def older_group(*, event: str, path: str) -> Dict[str, Any]:
    """A dispatcher group in an older command form: `python <dispatcher path> <event>` as its command."""
    command = OLDER_COMMAND.format(path=path, event=EVENT_ARGUMENTS[event])
    hook = {FIELD_TYPE: COMMAND_TYPE, FIELD_COMMAND: command, FIELD_TIMEOUT: DISPATCHER_TIMEOUT}
    return {FIELD_MATCHER: SHELL_MATCHER, FIELD_HOOKS: [hook]}


def project_group(*, command: str, matcher: Optional[str] = None) -> Dict[str, Any]:
    """A project's own hook group: `command` in shell form, which runs no dispatcher."""
    group: Dict[str, Any] = {
        FIELD_HOOKS: [{FIELD_TYPE: COMMAND_TYPE, FIELD_COMMAND: command, FIELD_TIMEOUT: PROJECT_TIMEOUT}]
    }
    return group if matcher is None else {FIELD_MATCHER: matcher, **group}


def altered_groups(*, event: str) -> Tuple[Dict[str, Any], ...]:
    """Dispatcher groups of `event` that differ from the framework's: both older forms, an earlier release's launcher,
    a longer timeout and a matcher a project gate widened."""
    return (
        older_group(event=event, path=DISPATCHER_PATH_SLASH),
        older_group(event=event, path=DISPATCHER_PATH_BACKSLASH),
        dispatcher_group(event=event, launcher=PREVIOUS_LAUNCHER),
        dispatcher_group(event=event, matcher=SHELL_MATCHER, timeout=LONGER_TIMEOUT),
        dispatcher_group(event=event, matcher=WIDENED_MATCHER),
    )


def settings_bytes(
    *, document: Mapping[str, Any], indent: Optional[int] = SETTINGS_INDENT, ensure_ascii: bool = False
) -> bytes:
    """`document` as a settings file: D4's rendering (`json.dumps(indent=2, ensure_ascii=False)` plus LF) by default."""
    return (json.dumps(obj=document, indent=indent, ensure_ascii=ensure_ascii) + LF).encode(encoding=TEXT_ENCODING)


def text_bytes(*, text: str, crlf: bool = False) -> bytes:
    """`text` as a file's bytes, each LF written as CR LF when `crlf`."""
    return (text.replace(LF, CRLF) if crlf else text).encode(encoding=TEXT_ENCODING)


def decoded(*, data: bytes) -> str:
    """A file's bytes as text, each CR LF read as LF (design D4)."""
    return data.decode(encoding=TEXT_ENCODING).replace(CRLF, LF)


PRE_TOOL_USE_GROUP = framework_group(event=EVENT_PRE_TOOL_USE)
STOP_GROUP = framework_group(event=EVENT_STOP)
SECRET_GROUP = project_group(command=PROJECT_HOOKS_COMMAND, matcher=WRITE_MATCHER)
SECRET_POST_GROUP = project_group(command=PROJECT_HOOKS_POST_COMMAND)

# --- The target releases' sources (design D3 "The shipped sources") and the identities the lock records ------------
RULE_RUFF = "Bash(ruff check:*)"
RULE_PYTEST = "Bash(pytest:*)"
RULE_NPM = "Bash(npm test:*)"
RULE_GIT_PUSH = "Bash(git push:*)"
RULE_CREDENTIALS = "Read(./credentials/**)"
RULE_AWS_ACCOUNTS = "Read(./config/aws_accounts.json)"
#: The rules the property draws a target's and a copy's lists from, few enough that the two often share one.
RULE_POOL: Tuple[str, ...] = (RULE_RUFF, RULE_PYTEST, RULE_GIT_PUSH, RULE_NPM, RULE_CREDENTIALS, RULE_AWS_ACCOUNTS)
#: The settings documents are plain dicts, which `json.dumps` writes; no test changes one.
TARGET_SETTINGS: Dict[str, Any] = {
    FIELD_PERMISSIONS: {LIST_ALLOW: [RULE_RUFF, RULE_PYTEST], LIST_DENY: [RULE_CREDENTIALS]},
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP], EVENT_STOP: [STOP_GROUP]},
}
SETTINGS_OWN: Tuple[Identity, ...] = (
    (FIELD_PERMISSIONS, LIST_ALLOW, RULE_RUFF),
    (FIELD_PERMISSIONS, LIST_ALLOW, RULE_PYTEST),
    (FIELD_PERMISSIONS, LIST_DENY, RULE_CREDENTIALS),
    (FIELD_HOOKS, EVENT_PRE_TOOL_USE),
    (FIELD_HOOKS, EVENT_STOP),
)
ALWAYS_SECTION = (
    f"{HEADING_ALWAYS}\n"
    "- The project venv for everything (`use-venv.md`).\n"
    "- Tests pass (`tests-must-not-fail.md`).\n"
    "\n"
)
TAILORED_ALWAYS_SECTION = ALWAYS_SECTION[: -len(LF)] + f"{TAILORED_LINE}{LF}{LF}"
FLEET_SECTION = f"{HEADING_FLEET}\n- `continuous-work.md`: work until finished.\n"
TARGET_CLAUDE_MD = ALWAYS_SECTION + FLEET_SECTION
CLAUDE_MD_OWN: Tuple[Identity, ...] = ((HEADING_ALWAYS,), (HEADING_FLEET,))
LINE_TMP = "tmp/"
LINE_CREDENTIALS = "credentials/*"
LINE_TEMPLATES = "!credentials/*.template"
TARGET_GITIGNORE = f"{LINE_TMP}\n{LINE_CREDENTIALS}\n{LINE_TEMPLATES}\n"
GITIGNORE_OWN: Tuple[Identity, ...] = ((LINE_TMP,), (LINE_CREDENTIALS,), (LINE_TEMPLATES,))

TARGETS: Mapping[str, bytes] = MappingProxyType(
    {
        SETTINGS_PATH: settings_bytes(document=TARGET_SETTINGS),
        CLAUDE_MD_PATH: text_bytes(text=TARGET_CLAUDE_MD),
        GITIGNORE_PATH: text_bytes(text=TARGET_GITIGNORE),
    }
)
OWN: Mapping[str, Tuple[Identity, ...]] = MappingProxyType(
    {SETTINGS_PATH: SETTINGS_OWN, CLAUDE_MD_PATH: CLAUDE_MD_OWN, GITIGNORE_PATH: GITIGNORE_OWN}
)

# --- The project copies and their literal unions (AC-4.1) -----------------------------------------------------------
COPY_SETTINGS: Dict[str, Any] = {
    FIELD_SCHEMA: SCHEMA_URL,
    FIELD_ENV: dict(ENV_MEMBER),
    FIELD_PERMISSIONS: {
        FIELD_DEFAULT_MODE: DEFAULT_MODE,
        LIST_ALLOW: [RULE_RUFF, RULE_NPM],
        FIELD_BLOCK_WRITES: True,
        LIST_DENY: [RULE_CREDENTIALS],
    },
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP]},
}
#: The copy's members in place; `Bash(pytest:*)` appended to its list, the `Stop` event to the end of `hooks`.
UNION_SETTINGS: Dict[str, Any] = {
    FIELD_SCHEMA: SCHEMA_URL,
    FIELD_ENV: dict(ENV_MEMBER),
    FIELD_PERMISSIONS: {
        FIELD_DEFAULT_MODE: DEFAULT_MODE,
        LIST_ALLOW: [RULE_RUFF, RULE_NPM, RULE_PYTEST],
        FIELD_BLOCK_WRITES: True,
        LIST_DENY: [RULE_CREDENTIALS],
    },
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP], EVENT_STOP: [STOP_GROUP]},
}
PREAMBLE = "# Project Engineering Standards (Claude Code)\n\nThe project's own preamble.\n\n"
PROJECT_SECTION = f"{HEADING_THIS_PROJECT}\n- The project's own facts.\n"
COPY_CLAUDE_MD = PREAMBLE + ALWAYS_SECTION + PROJECT_SECTION
#: The copy's bytes, then one blank line and the section the copy lacks.
UNION_CLAUDE_MD = COPY_CLAUDE_MD + LF + FLEET_SECTION
COPY_GITIGNORE = f"# Python\n__pycache__/\n\n# Framework\n{LINE_TMP}\n{LINE_CREDENTIALS}\n\n# Our build output\ndist/\n"
#: The copy's bytes, then one blank line and the line the copy lacks.
UNION_GITIGNORE = COPY_GITIGNORE + LF + f"{LINE_TEMPLATES}\n"


class UnionExample(NamedTuple):
    """A literal union: the copy, the target's source, the own identities and the union's bytes."""

    copy: bytes
    target: bytes
    own: Tuple[Identity, ...]
    union: bytes


KEEP_IN_PLACE_EXAMPLES: Mapping[str, UnionExample] = MappingProxyType(
    {
        SETTINGS_PATH: UnionExample(
            copy=settings_bytes(document=COPY_SETTINGS),
            target=TARGETS[SETTINGS_PATH],
            own=SETTINGS_OWN,
            union=settings_bytes(document=UNION_SETTINGS),
        ),
        CLAUDE_MD_PATH: UnionExample(
            copy=text_bytes(text=COPY_CLAUDE_MD),
            target=TARGETS[CLAUDE_MD_PATH],
            own=CLAUDE_MD_OWN,
            union=text_bytes(text=UNION_CLAUDE_MD),
        ),
        GITIGNORE_PATH: UnionExample(
            copy=text_bytes(text=COPY_GITIGNORE),
            target=TARGETS[GITIGNORE_PATH],
            own=GITIGNORE_OWN,
            union=text_bytes(text=UNION_GITIGNORE),
        ),
    }
)

# --- A project's hook groups (AC-4.1; design D4, `hooks._is_dispatcher_entry`) --------------------------------------
#: The older release registered `PostToolUse` too, so the lock records that event's dispatcher group as its own.
HOOK_GROUP_OWN: Tuple[Identity, ...] = (*SETTINGS_OWN, (FIELD_HOOKS, EVENT_POST_TOOL_USE))
COPY_WITH_PROJECT_GROUPS: Dict[str, Any] = {
    FIELD_PERMISSIONS: {LIST_ALLOW: [RULE_RUFF, RULE_PYTEST], LIST_DENY: [RULE_CREDENTIALS]},
    FIELD_HOOKS: {
        EVENT_PRE_TOOL_USE: [SECRET_GROUP, PRE_TOOL_USE_GROUP],
        EVENT_POST_TOOL_USE: [SECRET_POST_GROUP],
    },
}
UNION_WITH_PROJECT_GROUPS: Dict[str, Any] = {
    FIELD_PERMISSIONS: {LIST_ALLOW: [RULE_RUFF, RULE_PYTEST], LIST_DENY: [RULE_CREDENTIALS]},
    FIELD_HOOKS: {
        EVENT_PRE_TOOL_USE: [SECRET_GROUP, PRE_TOOL_USE_GROUP],
        EVENT_POST_TOOL_USE: [SECRET_POST_GROUP],
        EVENT_STOP: [STOP_GROUP],
    },
}

# --- The tailored permissions (prompts/setup-claude.txt Part 5.1, "Tailor to the project"; design D3, DL-011) -------
#: Part 5.1's `Bash(...)` allow rules and `Read(...)` deny rules: the rules no project tailors away.
BASELINE_ALLOW: Tuple[str, ...] = (
    RULE_RUFF,
    "Bash(ruff format:*)",
    "Bash(mypy:*)",
    "Bash(bandit:*)",
    RULE_PYTEST,
    "Bash(python scripts/github_wrapper.py:*)",
    "Bash(python scripts/gitlab_wrapper.py:*)",
    "Bash(git worktree:*)",
    "Bash(git fetch:*)",
    "Bash(git rebase:*)",
    RULE_GIT_PUSH,
)
BASELINE_DENY: Tuple[str, ...] = (RULE_AWS_ACCOUNTS, RULE_CREDENTIALS)
#: Part 5.1's rules a non-AWS project drops: the AWS MCP allow rules and the AWS/CDK deny rules.
MCP_ALLOW: Tuple[str, ...] = (
    "mcp__awslabs.aws-documentation-mcp-server__*",
    "mcp__awslabs.aws-iac-mcp-server__*",
    "mcp__awslabs.aws-api-mcp-server__*",
    "mcp__strands-agents-mcp-server__*",
    "mcp__awslabs.amazon-bedrock-agentcore-mcp-server__*",
)
AWS_DENY: Tuple[str, ...] = (
    "Bash(aws cloudformation create-stack:*)",
    "Bash(aws cloudformation update-stack:*)",
    "Bash(aws cloudformation delete-stack:*)",
    "Bash(aws s3api create-bucket:*)",
    "Bash(aws s3api delete-bucket:*)",
    "Bash(aws lambda create-function:*)",
    "Bash(aws lambda update-function-configuration:*)",
)
TAILORED_TARGET: Dict[str, Any] = {
    FIELD_PERMISSIONS: {LIST_ALLOW: list(BASELINE_ALLOW), LIST_DENY: list(BASELINE_DENY)},
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP]},
}
#: An older release that shipped the whole Part 5.1 baseline recorded every rule of it as its own.
TAILORED_OWN: Tuple[Identity, ...] = (
    *((FIELD_PERMISSIONS, LIST_ALLOW, rule) for rule in (*MCP_ALLOW, *BASELINE_ALLOW)),
    *((FIELD_PERMISSIONS, LIST_DENY, rule) for rule in (*AWS_DENY, *BASELINE_DENY)),
    (FIELD_HOOKS, EVENT_PRE_TOOL_USE),
)
TAILORED_COPY: Dict[str, Any] = {
    FIELD_SCHEMA: SCHEMA_URL,
    FIELD_PERMISSIONS: {
        LIST_ALLOW: [RULE_RUFF, RULE_PYTEST, RULE_NPM],
        LIST_DENY: [RULE_CREDENTIALS, RULE_AWS_ACCOUNTS],
    },
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP]},
}
#: The copy's rules in place, then the target's rules the copy lacks, in the target's order; no AWS or MCP rule.
TAILORED_UNION: Dict[str, Any] = {
    FIELD_SCHEMA: SCHEMA_URL,
    FIELD_PERMISSIONS: {
        LIST_ALLOW: [
            RULE_RUFF,
            RULE_PYTEST,
            RULE_NPM,
            "Bash(ruff format:*)",
            "Bash(mypy:*)",
            "Bash(bandit:*)",
            "Bash(python scripts/github_wrapper.py:*)",
            "Bash(python scripts/gitlab_wrapper.py:*)",
            "Bash(git worktree:*)",
            "Bash(git fetch:*)",
            "Bash(git rebase:*)",
            RULE_GIT_PUSH,
        ],
        LIST_DENY: [RULE_CREDENTIALS, RULE_AWS_ACCOUNTS],
    },
    FIELD_HOOKS: {EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP]},
}


# --- The customised copies (AC-4.2; design D4 "A customised framework entry") ---------------------------------------


def settings_with_hooks(*, hooks: Mapping[str, Any]) -> bytes:
    """The target's permissions with `hooks` as the copy's `hooks` member."""
    return settings_bytes(document={FIELD_PERMISSIONS: TARGET_SETTINGS[FIELD_PERMISSIONS], FIELD_HOOKS: dict(hooks)})


CUSTOMISED_COPIES: Mapping[str, Tuple[str, bytes]] = MappingProxyType(
    {
        "tailored Always section": (
            CLAUDE_MD_PATH,
            text_bytes(text=PREAMBLE + TAILORED_ALWAYS_SECTION + FLEET_SECTION),
        ),
        "older launcher form, slash": (
            SETTINGS_PATH,
            settings_with_hooks(
                hooks={
                    EVENT_PRE_TOOL_USE: [older_group(event=EVENT_PRE_TOOL_USE, path=DISPATCHER_PATH_SLASH)],
                    EVENT_STOP: [STOP_GROUP],
                }
            ),
        ),
        "older launcher form, backslash": (
            SETTINGS_PATH,
            settings_with_hooks(
                hooks={
                    EVENT_PRE_TOOL_USE: [older_group(event=EVENT_PRE_TOOL_USE, path=DISPATCHER_PATH_BACKSLASH)],
                    EVENT_STOP: [STOP_GROUP],
                }
            ),
        ),
        "an earlier release's launcher": (
            SETTINGS_PATH,
            settings_with_hooks(
                hooks={
                    EVENT_PRE_TOOL_USE: [
                        dispatcher_group(event=EVENT_PRE_TOOL_USE, matcher=SHELL_MATCHER, launcher=PREVIOUS_LAUNCHER)
                    ],
                    EVENT_STOP: [STOP_GROUP],
                }
            ),
        ),
        "two dispatcher groups for one event": (
            SETTINGS_PATH,
            settings_with_hooks(
                hooks={
                    EVENT_PRE_TOOL_USE: [
                        PRE_TOOL_USE_GROUP,
                        dispatcher_group(event=EVENT_PRE_TOOL_USE, matcher=WRITE_MATCHER),
                    ],
                    EVENT_STOP: [STOP_GROUP],
                }
            ),
        ),
    }
)

# --- The copies that differ from their union in formatting alone (AC-4.2; design D4 "`merge` or nothing") -----------
FORMATTING_COPIES: Mapping[str, Tuple[str, bytes]] = MappingProxyType(
    {
        "settings re-indented": (SETTINGS_PATH, settings_bytes(document=TARGET_SETTINGS, indent=4)),
        "settings on one line": (
            SETTINGS_PATH,
            (json.dumps(obj=TARGET_SETTINGS, separators=COMPACT_SEPARATORS) + LF).encode(encoding=TEXT_ENCODING),
        ),
        "settings in CR LF": (SETTINGS_PATH, settings_bytes(document=TARGET_SETTINGS).replace(b"\n", b"\r\n")),
        "CLAUDE.md in CR LF": (CLAUDE_MD_PATH, text_bytes(text=UNION_CLAUDE_MD, crlf=True)),
        ".gitignore in CR LF": (GITIGNORE_PATH, text_bytes(text=UNION_GITIGNORE, crlf=True)),
    }
)

# --- The hook groups that launch nothing (AC-4.1; design D4, `hooks._hook_launches`) --------------------------------
#: Groups of `Stop` that are not an object, or whose `hooks` is not a list: none runs the dispatcher, though the first
#: names its path, so each is a project entry.
SHAPELESS_GROUPS: Mapping[str, Any] = MappingProxyType(
    {
        "a group that is not an object": OLDER_COMMAND.format(
            path=DISPATCHER_PATH_SLASH, event=EVENT_ARGUMENTS[EVENT_STOP]
        ),
        "a group with no hooks": {FIELD_MATCHER: SHELL_MATCHER},
        "a group whose hooks is null": {FIELD_MATCHER: SHELL_MATCHER, FIELD_HOOKS: None},
    }
)
#: Each shapeless group kept in place under `Stop`, the target's `Stop` group appended after it.
SHAPELESS_GROUP_EXAMPLES: Mapping[str, UnionExample] = MappingProxyType(
    {
        case: UnionExample(
            copy=settings_with_hooks(hooks={EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP], EVENT_STOP: [group]}),
            target=TARGETS[SETTINGS_PATH],
            own=SETTINGS_OWN,
            union=settings_with_hooks(
                hooks={EVENT_PRE_TOOL_USE: [PRE_TOOL_USE_GROUP], EVENT_STOP: [group, STOP_GROUP]}
            ),
        )
        for case, group in SHAPELESS_GROUPS.items()
    }
)


# --- The copies a format cannot parse, or whose entries the union cannot place (AC-4.2; design D4 "The formats") ----


class RefusedFile(NamedTuple):
    """A structured file the engine refuses: its path, its bytes and the words of the refusal its error names."""

    path: str
    data: bytes
    refusal: str


def latin_1_bytes(*, text: str) -> bytes:
    """`text` as Latin-1 bytes, which UTF-8 cannot read where `text` holds a character outside ASCII."""
    return text.encode(encoding=LATIN_1)


#: The files a format cannot parse: each refused as a copy (`EntriesError`) and as a target source (`ReleaseError`).
UNPARSABLE_COPIES: Mapping[str, RefusedFile] = MappingProxyType(
    {
        "not JSON": RefusedFile(
            path=SETTINGS_PATH,
            data=b'{"permissions": {"allow": ["Bash(pytest:*)"\n',
            refusal=f"{SETTINGS_PATH} is not JSON",
        ),
        "not a JSON object": RefusedFile(
            path=SETTINGS_PATH, data=b"[]\n", refusal=f"{SETTINGS_PATH} is not a JSON object"
        ),
        "settings not UTF-8": RefusedFile(
            path=SETTINGS_PATH,
            data=latin_1_bytes(text=json.dumps(obj={FIELD_ENV: dict(ENV_MEMBER)}, ensure_ascii=False) + LF),
            refusal=f"{SETTINGS_PATH} is not UTF-8 text",
        ),
        "CLAUDE.md not UTF-8": RefusedFile(
            path=CLAUDE_MD_PATH,
            data=latin_1_bytes(text=f"{PREAMBLE}{HEADING_THIS_PROJECT}\n- The {PROJECT_TITLE} is the test bench.\n"),
            refusal=f"{CLAUDE_MD_PATH} is not UTF-8 text",
        ),
        ".gitignore not UTF-8": RefusedFile(
            path=GITIGNORE_PATH,
            data=latin_1_bytes(text=f"# The {PROJECT_TITLE} build output\ndist/\n"),
            refusal=f"{GITIGNORE_PATH} is not UTF-8 text",
        ),
        "permissions not a JSON object": RefusedFile(
            path=SETTINGS_PATH,
            data=settings_bytes(document={FIELD_PERMISSIONS: [RULE_PYTEST]}),
            refusal=f"{SETTINGS_PATH}: {FIELD_PERMISSIONS} is not a JSON object",
        ),
        "hooks not a JSON object": RefusedFile(
            path=SETTINGS_PATH,
            data=settings_bytes(document={FIELD_HOOKS: [STOP_GROUP]}),
            refusal=f"{SETTINGS_PATH}: {FIELD_HOOKS} is not a JSON object",
        ),
        # An event the target carries none of, so no appended entry reaches the event either.
        "an event's groups not a list": RefusedFile(
            path=SETTINGS_PATH,
            data=settings_bytes(document={FIELD_HOOKS: {EVENT_POST_TOOL_USE: SECRET_POST_GROUP}}),
            refusal=f"{SETTINGS_PATH}: {FIELD_HOOKS}.{EVENT_POST_TOOL_USE} is not a list",
        ),
    }
)
#: The settings copies that parse but hold a list of the target as no list: the union has no place for its entries.
UNPLACEABLE_COPIES: Mapping[str, RefusedFile] = MappingProxyType(
    {
        "a target list held as a rule": RefusedFile(
            path=SETTINGS_PATH,
            data=settings_bytes(
                document={
                    FIELD_PERMISSIONS: {LIST_ALLOW: RULE_RUFF, LIST_DENY: [RULE_CREDENTIALS]},
                    FIELD_HOOKS: TARGET_SETTINGS[FIELD_HOOKS],
                }
            ),
            refusal=(
                f"{SETTINGS_PATH}: {FIELD_PERMISSIONS}.{LIST_ALLOW} is not a list, so "
                f"{(FIELD_PERMISSIONS, LIST_ALLOW, RULE_RUFF)!r} has no place"
            ),
        ),
    }
)
REFUSED_COPIES: Mapping[str, RefusedFile] = MappingProxyType({**UNPARSABLE_COPIES, **UNPLACEABLE_COPIES})
#: The words a `ReleaseError` for a target source starts with, before the path and the format's refusal.
TARGET_REFUSAL = "the target release's entries of"


# --- The oracle: D4's entries, identities and project text, restated -----------------------------------------------


@dataclass(frozen=True)
class Entry:
    """One entry of a structured file as the oracle reads it: the list or event that holds it (`()` for the text
    formats), its identity, and its value (a settings entry's parsed JSON, a section's or a line's text)."""

    container: Tuple[str, ...]
    identity: Identity
    value: Any


@dataclass(frozen=True)
class UnionCase:
    """One drawn input of the union: the copy's bytes, the target's source (None: the target carries none) and the
    identities the lock records as the framework's own."""

    copy: bytes
    target: Optional[bytes]
    own: Tuple[Identity, ...]


def lf_lines(*, text: str) -> List[str]:
    """The lines of `text`, each with its LF; a last line without one is kept as it is."""
    parts = text.split(sep=LF)
    lines = [f"{part}{LF}" for part in parts[:-1]]
    return [*lines, parts[-1]] if parts[-1] else lines


def draw_some(*, data: Any, pool: Sequence[Any], max_size: int) -> List[Any]:
    """Up to `max_size` distinct items of `pool`, in a drawn order; none from an empty pool."""
    if not pool:
        return []
    return list(data.draw(strategy=st.lists(elements=st.sampled_from(elements=pool), unique=True, max_size=max_size)))


def draw_customisation(*, data: Any, entries: Sequence[Any], alterations: Callable[..., Sequence[Any]]) -> List[Any]:
    """Nothing, or a target entry the copy holds twice more, or one altered form of a target entry under its identity
    (`alterations(entry=...)` gives them; an entry with none is held twice more instead)."""
    kind = data.draw(strategy=st.sampled_from(elements=CUSTOMISATIONS))
    if kind == NO_CUSTOMISATION or not entries:
        return []
    entry = data.draw(strategy=st.sampled_from(elements=entries))
    altered = list(alterations(entry=entry))
    if kind == REPEATED or not altered:
        return [entry, entry]
    return [data.draw(strategy=st.sampled_from(elements=altered))]


def draw_own(*, data: Any, candidates: Sequence[Identity]) -> Tuple[Identity, ...]:
    """A drawn set of `candidates` the lock records as the framework's own."""
    return tuple(draw_some(data=data, pool=list(dict.fromkeys(candidates)), max_size=len(candidates)))


class FormatOracle(abc.ABC):
    """The test's restatement of one format of D4: how a file's text reads as entries and project text, how two files
    compare, and the drawn inputs of the property."""

    def __init__(self, *, path: str) -> None:
        self.path = path

    @abc.abstractmethod
    def entries(self, *, text: str) -> List[Entry]:
        """The entries of `text` (CR LF read as LF), in the file's order."""

    @abc.abstractmethod
    def project_text_failures(self, *, copy: str, union: str) -> List[str]:
        """Each way `union` does not keep the project text of `copy` as it is and where it is."""

    def same_file(self, *, copy: str, union: str) -> bool:
        """Whether `union` is no change of `copy`: text with CR LF read as LF."""
        return copy == union

    @abc.abstractmethod
    def draw_case(self, *, data: Any) -> UnionCase:
        """One drawn input of the union property."""


# --- The settings oracle --------------------------------------------------------------------------------------------


def launches_dispatcher(*, hook: Any) -> bool:
    """`hooks._is_dispatcher_entry`'s test for one hook: the launcher or an earlier release's launcher in `args`, or
    the dispatcher's path in either separator in the command and args."""
    if not isinstance(hook, dict):
        return False
    raw_args = hook.get(FIELD_ARGS)
    args = raw_args if isinstance(raw_args, list) else []
    text = SPACE.join([str(hook.get(FIELD_COMMAND, "")), *(str(arg) for arg in args)])
    return LAUNCHER in args or PREVIOUS_LAUNCHER in args or any(path in text for path in DISPATCHER_PATHS)


def runs_dispatcher(*, group: Any) -> bool:
    """A hook group that runs the dispatcher: one of its hooks launches it."""
    if not isinstance(group, dict) or not isinstance(group.get(FIELD_HOOKS), list):
        return False
    return any(launches_dispatcher(hook=hook) for hook in group[FIELD_HOOKS])


def hook_identity(*, event: str, group: Any) -> Identity:
    """`("hooks", <Event>)` for the dispatcher's group, `("hooks", <Event>, <canonical JSON>)` for any other."""
    if runs_dispatcher(group=group):
        return (FIELD_HOOKS, event)
    return (FIELD_HOOKS, event, json.dumps(obj=group, sort_keys=True, separators=COMPACT_SEPARATORS))


def as_object(*, value: Any) -> Mapping[str, Any]:
    """`value` when it is a JSON object, else an empty one."""
    return value if isinstance(value, dict) else {}


def permission_entries(*, document: Mapping[str, Any]) -> List[Entry]:
    """Each string of each list under `permissions`, identified by its list and its rule."""
    return [
        Entry(container=(FIELD_PERMISSIONS, name), identity=(FIELD_PERMISSIONS, name, rule), value=rule)
        for name, rules in as_object(value=document.get(FIELD_PERMISSIONS)).items()
        if isinstance(rules, list)
        for rule in rules
    ]


def hook_entries(*, document: Mapping[str, Any]) -> List[Entry]:
    """Each group of each event under `hooks`."""
    return [
        Entry(container=(FIELD_HOOKS, event), identity=hook_identity(event=event, group=group), value=group)
        for event, groups in as_object(value=document.get(FIELD_HOOKS)).items()
        if isinstance(groups, list)
        for group in groups
    ]


def key_order_failures(*, where: str, copy_keys: Sequence[str], union_keys: Sequence[str]) -> List[str]:
    """The union's members of one object, when the copy's are not in the copy's order or a new one is not after them."""
    kept = [key for key in union_keys if key in copy_keys]
    expected = [key for key in copy_keys if key in union_keys]
    if kept == expected and list(union_keys[: len(kept)]) == kept:
        return []
    return [f"{where}: the union's members are {list(union_keys)}; the copy's are {list(copy_keys)}, new ones last"]


def member_failures(
    *, where: str, copy: Mapping[str, Any], union: Mapping[str, Any], holds_entries: Callable[..., bool]
) -> List[str]:
    """How the union's object `union` departs from the copy's `copy`: its members' order, and each member that holds
    no entry (`holds_entries` false), which is kept as it is."""
    failures = key_order_failures(where=where, copy_keys=list(copy), union_keys=list(union))
    for key, value in copy.items():
        if not holds_entries(key=key, value=value) and (key not in union or union[key] != value):
            failures.append(f"{where}: the member {key!r} is {union.get(key)!r} in the union, not {value!r}")
    return failures


def holds_top_entries(*, key: str, value: Any) -> bool:
    """A member of the settings object that holds entries: `permissions` or `hooks`."""
    del value
    return key in CONTAINER_MEMBERS


def holds_permission_entries(*, key: str, value: Any) -> bool:
    """A member of `permissions` that holds entries: a list."""
    del key
    return isinstance(value, list)


def holds_hook_entries(*, key: str, value: Any) -> bool:
    """Every member of `hooks` holds entries: an event's groups."""
    del key, value
    return True


def containers_of(*, items: Sequence[Tuple[Tuple[str, str], Any]]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """The `permissions` and `hooks` objects that hold `items`, each list and event in order of first appearance."""
    permissions: Dict[str, Any] = {}
    hooks: Dict[str, Any] = {}
    for (member, name), value in items:
        holder = permissions if member == FIELD_PERMISSIONS else hooks
        holder.setdefault(name, []).append(value)  # dict.setdefault takes its key and default positionally
    return permissions, hooks


def reordered(*, data: Any, members: Mapping[str, Any]) -> Dict[str, Any]:
    """`members` in a drawn order."""
    keys = data.draw(strategy=st.permutations(values=list(members)))
    return {key: members[key] for key in keys}


class SettingsOracle(FormatOracle):
    """`.claude/settings.json`: permission rules and hook groups, every other member project text (D4)."""

    def entries(self, *, text: str) -> List[Entry]:
        document = json.loads(s=text)
        assert isinstance(document, dict), f"the oracle reads {text!r} as no JSON object"
        return [*permission_entries(document=document), *hook_entries(document=document)]

    def project_text_failures(self, *, copy: str, union: str) -> List[str]:
        copy_document = json.loads(s=copy)
        union_document = json.loads(s=union)
        rendered = json.dumps(obj=union_document, indent=SETTINGS_INDENT, ensure_ascii=False) + LF
        failures = [] if union == rendered else [f"the union is not rendered as json.dumps(indent=2): {union!r}"]
        failures.extend(
            member_failures(
                where="the object", copy=copy_document, union=union_document, holds_entries=holds_top_entries
            )
        )
        for member, holds_entries in ((FIELD_PERMISSIONS, holds_permission_entries), (FIELD_HOOKS, holds_hook_entries)):
            failures.extend(
                member_failures(
                    where=member,
                    copy=as_object(value=copy_document.get(member)),
                    union=as_object(value=union_document.get(member)),
                    holds_entries=holds_entries,
                )
            )
        return failures

    def same_file(self, *, copy: str, union: str) -> bool:
        return bool(json.loads(s=copy) == json.loads(s=union))

    def draw_case(self, *, data: Any) -> UnionCase:
        target_items = self.draw_target_items(data=data)
        target_absent = data.draw(strategy=st.booleans())
        kept = [item for item in target_items if data.draw(strategy=st.booleans())]
        project_items = self.draw_project_items(data=data, target_items=target_items)
        customised = (
            [] if target_absent else draw_customisation(data=data, entries=target_items, alterations=self.alterations)
        )
        ordered = data.draw(strategy=st.permutations(values=[*kept, *project_items, *customised]))
        copy = self.copy_bytes(data=data, document=self.copy_document(data=data, items=ordered))
        identities = (self.item_identity(item=item) for item in [*target_items, *project_items])
        candidates = [identity for identity in identities if identity is not None]
        own = draw_own(data=data, candidates=[*candidates, (FIELD_PERMISSIONS, LIST_DENY, AWS_DENY[0])])
        permissions, hooks = containers_of(items=target_items)
        members = ((FIELD_PERMISSIONS, permissions), (FIELD_HOOKS, hooks))
        target_document = {name: value for name, value in members if value}
        return UnionCase(copy=copy, target=None if target_absent else settings_bytes(document=target_document), own=own)

    @staticmethod
    def draw_target_items(*, data: Any) -> List[Tuple[Tuple[str, str], Any]]:
        """A target's permission rules (one to three per drawn list) and its dispatcher groups (one per event)."""
        lists = draw_some(data=data, pool=PERMISSION_LISTS, max_size=2)
        rules = st.lists(elements=st.sampled_from(elements=RULE_POOL), unique=True, min_size=1, max_size=3)
        items: List[Tuple[Tuple[str, str], Any]] = [
            ((FIELD_PERMISSIONS, name), rule) for name in lists for rule in data.draw(strategy=rules)
        ]
        events = draw_some(data=data, pool=HOOK_EVENTS, max_size=3)
        return [*items, *(((FIELD_HOOKS, event), framework_group(event=event)) for event in events)]

    @staticmethod
    def draw_project_items(
        *, data: Any, target_items: Sequence[Tuple[Tuple[str, str], Any]]
    ) -> List[Tuple[Tuple[str, str], Any]]:
        """Entries the target does not carry: rules, the project's own groups, and dispatcher groups of events the
        target has none for (a dropped framework entry when `own` names it)."""
        taken = {(container, value) for container, value in target_items if container[0] == FIELD_PERMISSIONS}
        free_rules = [
            (name, rule)
            for name in PERMISSION_LISTS
            for rule in RULE_POOL
            if ((FIELD_PERMISSIONS, name), rule) not in taken
        ]
        target_events = {container[1] for container, _ in target_items if container[0] == FIELD_HOOKS}
        groups = [(event, command) for event in HOOK_EVENTS for command in PROJECT_COMMANDS]
        free_events = [event for event in HOOK_EVENTS if event not in target_events]
        rules = draw_some(data=data, pool=free_rules, max_size=4)
        project_groups = draw_some(data=data, pool=groups, max_size=3)
        dropped = draw_some(data=data, pool=free_events, max_size=2)
        return [
            *(((FIELD_PERMISSIONS, name), rule) for name, rule in rules),
            *(((FIELD_HOOKS, event), project_group(command=command)) for event, command in project_groups),
            *(((FIELD_HOOKS, event), framework_group(event=event)) for event in dropped),
        ]

    @staticmethod
    def alterations(*, entry: Tuple[Tuple[str, str], Any]) -> Sequence[Tuple[Tuple[str, str], Any]]:
        """A dispatcher group's altered forms under its identity; a rule has none (its identity is its text)."""
        container, _ = entry
        if container[0] != FIELD_HOOKS:
            return ()
        return [(container, group) for group in altered_groups(event=container[1])]

    @staticmethod
    def item_identity(*, item: Tuple[Tuple[str, str], Any]) -> Optional[Identity]:
        """The identity the lock could record for a drawn item; None for a project group (canonical JSON)."""
        (member, name), value = item
        if member == FIELD_PERMISSIONS:
            return (FIELD_PERMISSIONS, name, value)
        return (FIELD_HOOKS, name) if runs_dispatcher(group=value) else None

    @staticmethod
    def copy_document(*, data: Any, items: Sequence[Tuple[Tuple[str, str], Any]]) -> Dict[str, Any]:
        """The copy's object: the items in their lists and events, and drawn project members, in a drawn order."""
        permissions, hooks = containers_of(items=items)
        if data.draw(strategy=st.booleans()):
            permissions[FIELD_DEFAULT_MODE] = DEFAULT_MODE
        if data.draw(strategy=st.booleans()):
            permissions[FIELD_BLOCK_WRITES] = True
        members: Dict[str, Any] = {}
        if data.draw(strategy=st.booleans()):
            members[FIELD_SCHEMA] = SCHEMA_URL
        if data.draw(strategy=st.booleans()):
            members[FIELD_ENV] = dict(ENV_MEMBER)
        if permissions:
            members[FIELD_PERMISSIONS] = reordered(data=data, members=permissions)
        if hooks:
            members[FIELD_HOOKS] = hooks
        return reordered(data=data, members=members)

    @staticmethod
    def copy_bytes(*, data: Any, document: Mapping[str, Any]) -> bytes:
        """The copy's file: a drawn indentation and escaping, LF or CR LF."""
        indent = data.draw(strategy=st.sampled_from(elements=SETTINGS_INDENTS))
        rendered = settings_bytes(document=document, indent=indent, ensure_ascii=data.draw(strategy=st.booleans()))
        return rendered.replace(b"\n", b"\r\n") if data.draw(strategy=st.booleans()) else rendered


# --- The CLAUDE.md oracle -------------------------------------------------------------------------------------------


def split_sections(*, text: str) -> Tuple[str, List[str]]:
    """The preamble of `text` and its level-2 sections: a section starts at a `## ` line outside a fenced block and
    runs through the line before the next one."""
    preamble: List[str] = []
    sections: List[List[str]] = []
    fenced = False
    for line in lf_lines(text=text):
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and line.startswith(HEADING_PREFIX):
            sections.append([])
        (sections[-1] if sections else preamble).append(line)
    return "".join(preamble), ["".join(lines) for lines in sections]


def without_closing_blank_lines(*, text: str) -> str:
    """`text` without the blank lines that end it: the separator D4 puts before an appended section ends the section
    (or the preamble) before it, so the oracle compares what is left."""
    trimmed = text.rstrip(LF)
    return f"{trimmed}{LF}" if trimmed else ""


def tailored(*, entry: str) -> Sequence[str]:
    """A section with one line more under its heading's identity."""
    return [entry[: -len(LF)] + f"{TAILORED_LINE}{LF}{LF}"]


class SectionOracle(FormatOracle):
    """`CLAUDE.md`: level-2 sections identified by their heading line; the preamble is project text (D4)."""

    def entries(self, *, text: str) -> List[Entry]:
        _, sections = split_sections(text=text)
        return [
            Entry(
                container=(),
                identity=(section.split(sep=LF, maxsplit=1)[0],),
                value=without_closing_blank_lines(text=section),
            )
            for section in sections
        ]

    def project_text_failures(self, *, copy: str, union: str) -> List[str]:
        copy_preamble, _ = split_sections(text=copy)
        union_preamble, _ = split_sections(text=union)
        if without_closing_blank_lines(text=union_preamble) == without_closing_blank_lines(text=copy_preamble):
            return []
        return [f"the union's preamble is {union_preamble!r}, not the copy's {copy_preamble!r}"]

    def draw_case(self, *, data: Any) -> UnionCase:
        headings = [HEADING_ALWAYS, HEADING_FLEET, HEADING_THIS_PROJECT, HEADING_NOTES, HEADING_BUILD]
        target_headings = draw_some(data=data, pool=headings, max_size=3)
        target_sections = [self.draw_section(data=data, heading=heading) for heading in target_headings]
        target_absent = data.draw(strategy=st.booleans())
        kept = [section for section in target_sections if data.draw(strategy=st.booleans())]
        project_headings = draw_some(
            data=data, pool=[heading for heading in headings if heading not in target_headings], max_size=2
        )
        project = [self.draw_section(data=data, heading=heading) for heading in project_headings]
        customised = (
            [] if target_absent else draw_customisation(data=data, entries=target_sections, alterations=tailored)
        )
        ordered = data.draw(strategy=st.permutations(values=[*kept, *project, *customised]))
        preambles = ("", PREAMBLE, "A preamble with no title.\n\n")
        copy = data.draw(strategy=st.sampled_from(elements=preambles)) + "".join(ordered)
        own = draw_own(
            data=data,
            candidates=[*((heading,) for heading in [*target_headings, *project_headings]), (HEADING_DROPPED,)],
        )
        return UnionCase(
            copy=text_bytes(text=copy, crlf=data.draw(strategy=st.booleans())),
            target=None if target_absent else text_bytes(text="".join(target_sections)),
            own=own,
        )

    @staticmethod
    def draw_section(*, data: Any, heading: str) -> str:
        """A section under `heading`: drawn body lines, a level-3 heading among them, an optional fenced block holding
        a level-2 heading line, and one blank line at its end."""
        body_lines = (
            "- The project venv for everything (`use-venv.md`).",
            "- Tests pass.",
            "### A level-3 heading",
            "",
        )
        body = data.draw(strategy=st.lists(elements=st.sampled_from(elements=body_lines), max_size=3))
        fenced = data.draw(strategy=st.one_of(st.none(), st.sampled_from(elements=(HEADING_ALWAYS, HEADING_FLEET))))
        lines = [heading, *body, *(() if fenced is None else (FENCE_OPEN, fenced, FENCE))]
        return "".join(f"{line}{LF}" for line in lines) + LF


# --- The .gitignore oracle ------------------------------------------------------------------------------------------


def file_lines(*, text: str) -> List[str]:
    """The lines of `text` without their LF."""
    return [line[: -len(LF)] if line.endswith(LF) else line for line in lf_lines(text=text)]


def trailing_white_space(*, entry: str) -> Sequence[str]:
    """A line with trailing white space, under the identity of the line without it."""
    return [f"{entry}{SPACE}", f"{entry}{TAB}"]


class LineOracle(FormatOracle):
    """`.gitignore`: every line that is not blank and is no comment, identified without trailing white space; comment
    and blank lines are project text (D4)."""

    def entries(self, *, text: str) -> List[Entry]:
        return [
            Entry(container=(), identity=(line.rstrip(),), value=line)
            for line in file_lines(text=text)
            if line.strip() and not line.startswith(COMMENT_PREFIX)
        ]

    def project_text_failures(self, *, copy: str, union: str) -> List[str]:
        copy_comments = [line for line in file_lines(text=copy) if line.startswith(COMMENT_PREFIX)]
        union_comments = [line for line in file_lines(text=union) if line.startswith(COMMENT_PREFIX)]
        if union_comments == copy_comments:
            return []
        return [f"the union's comment lines are {union_comments}, not the copy's {copy_comments}"]

    def draw_case(self, *, data: Any) -> UnionCase:
        pool = [LINE_TMP, LINE_CREDENTIALS, LINE_TEMPLATES, "__pycache__/", "dist/", ".venv/", "reports/"]
        target_lines = draw_some(data=data, pool=pool, max_size=4)
        target_absent = data.draw(strategy=st.booleans())
        kept = [line for line in target_lines if data.draw(strategy=st.booleans())]
        project = draw_some(data=data, pool=[line for line in pool if line not in target_lines], max_size=3)
        customised = (
            []
            if target_absent
            else draw_customisation(data=data, entries=target_lines, alterations=trailing_white_space)
        )
        comments = data.draw(
            strategy=st.lists(elements=st.sampled_from(elements=("# Python", "# Framework", "# Ours")), max_size=3)
        )
        blanks = [""] * data.draw(strategy=st.integers(min_value=0, max_value=2))
        ordered = data.draw(strategy=st.permutations(values=[*kept, *project, *customised, *comments, *blanks]))
        own = draw_own(data=data, candidates=[*((line,) for line in [*target_lines, *project]), (LINE_DROPPED,)])
        return UnionCase(
            copy=text_bytes(text="".join(f"{line}{LF}" for line in ordered), crlf=data.draw(strategy=st.booleans())),
            target=None if target_absent else text_bytes(text="".join(f"{line}{LF}" for line in target_lines)),
            own=own,
        )


ORACLES: Mapping[str, FormatOracle] = MappingProxyType(
    {
        SETTINGS_PATH: SettingsOracle(path=SETTINGS_PATH),
        CLAUDE_MD_PATH: SectionOracle(path=CLAUDE_MD_PATH),
        GITIGNORE_PATH: LineOracle(path=GITIGNORE_PATH),
    }
)


# --- The relation (§ Correctness Properties AC-4.1, AC-4.2) ---------------------------------------------------------


def is_customised(*, copy_entries: Sequence[Entry], target_entries: Sequence[Entry]) -> bool:
    """The copy holds a target identity otherwise than as exactly one entry equal to the target's."""
    for target_entry in target_entries:
        held = [entry for entry in copy_entries if entry.identity == target_entry.identity]
        if held and (len(held) != 1 or held[0].value != target_entry.value):
            return True
    return False


def expected_entries(
    *, copy_entries: Sequence[Entry], target_entries: Sequence[Entry], own: Sequence[Identity]
) -> List[Entry]:
    """D4 "The union": the copy's entries less each whose identity `own` holds and the target lacks, then the target's
    entries the copy lacks, in the target's order."""
    target_identities = {entry.identity for entry in target_entries}
    copy_identities = {entry.identity for entry in copy_entries}
    owned = set(own)
    kept = [entry for entry in copy_entries if entry.identity not in owned or entry.identity in target_identities]
    added = [entry for entry in target_entries if entry.identity not in copy_identities]
    return [*kept, *added]


def expected_category(
    *, copy_entries: Sequence[Entry], target_entries: Sequence[Entry], own: Sequence[Identity]
) -> Optional[str]:
    """`merge` when the union removes or appends an entry, None (unnamed) when it holds the copy's entries."""
    expected = expected_entries(copy_entries=copy_entries, target_entries=target_entries, own=own)
    unchanged = [entry.identity for entry in expected] == [entry.identity for entry in copy_entries]
    return None if unchanged else MERGE


def by_container(*, entries: Sequence[Entry]) -> Dict[Tuple[str, ...], List[Tuple[Identity, Any]]]:
    """The entries' identities and values, per list or event in order; an empty one is the same as none."""
    grouped: Dict[Tuple[str, ...], List[Tuple[Identity, Any]]] = {}
    for entry in entries:
        grouped.setdefault(entry.container, []).append((entry.identity, entry.value))  # positional dict API
    return grouped


def entry_failures(*, expected: Sequence[Entry], actual: Sequence[Entry]) -> List[str]:
    """Each list or event whose entries are not the expected ones in the expected order, and each identity the union
    holds more than once."""
    want = by_container(entries=expected)
    have = by_container(entries=actual)
    failures = [
        f"{list(container)}: the union holds {have.get(container, [])!r}, not {want.get(container, [])!r}"
        for container in sorted(set(want) | set(have))
        if have.get(container, []) != want.get(container, [])
    ]
    counts = Counter(entry.identity for entry in actual)
    failures.extend(f"the union holds {identity!r} {count} times" for identity, count in counts.items() if count > 1)
    return failures


def relation_failures(
    *, oracle: FormatOracle, copy: str, target: Optional[str], own: Sequence[Identity], union: str
) -> List[str]:
    """How the union `union` of a copy that is not customised departs from D4: its entries and its project text."""
    copy_entries = oracle.entries(text=copy)
    target_entries = [] if target is None else oracle.entries(text=target)
    expected = expected_entries(copy_entries=copy_entries, target_entries=target_entries, own=own)
    return [
        *entry_failures(expected=expected, actual=oracle.entries(text=union)),
        *oracle.project_text_failures(copy=copy, union=union),
    ]


def generator_failures(*, oracle: FormatOracle, case: UnionCase) -> List[str]:
    """Each project identity the drawn copy holds more than once: the domain holds each once."""
    target_entries = [] if case.target is None else oracle.entries(text=decoded(data=case.target))
    target_identities = {entry.identity for entry in target_entries}
    counts = Counter(
        entry.identity
        for entry in oracle.entries(text=decoded(data=case.copy))
        if entry.identity not in target_identities
    )
    return [f"the drawn copy holds {identity!r} {count} times" for identity, count in counts.items() if count > 1]


def literal_example_failures() -> List[str]:
    """Each literal union the oracle does not agree with: the examples and the property state one rule."""
    failures: List[str] = []
    examples = [
        *((path, example) for path, example in KEEP_IN_PLACE_EXAMPLES.items()),
        *((SETTINGS_PATH, example) for example in SHAPELESS_GROUP_EXAMPLES.values()),
        (
            SETTINGS_PATH,
            UnionExample(
                copy=settings_bytes(document=COPY_WITH_PROJECT_GROUPS),
                target=TARGETS[SETTINGS_PATH],
                own=HOOK_GROUP_OWN,
                union=settings_bytes(document=UNION_WITH_PROJECT_GROUPS),
            ),
        ),
        (
            SETTINGS_PATH,
            UnionExample(
                copy=settings_bytes(document=TAILORED_COPY),
                target=settings_bytes(document=TAILORED_TARGET),
                own=TAILORED_OWN,
                union=settings_bytes(document=TAILORED_UNION),
            ),
        ),
    ]
    for path, example in examples:
        oracle = ORACLES[path]
        copy = decoded(data=example.copy)
        target = decoded(data=example.target)
        if is_customised(copy_entries=oracle.entries(text=copy), target_entries=oracle.entries(text=target)):
            failures.append(f"{path}: the literal copy is customised")
        found = relation_failures(
            oracle=oracle, copy=copy, target=target, own=example.own, union=decoded(data=example.union)
        )
        failures.extend(f"{path}: {failure}" for failure in found)
    return failures


# --- Running the engine ---------------------------------------------------------------------------------------------


class Engine(NamedTuple):
    """The engine modules these tests read: `structured`, and `errors` for `EntriesError`."""

    structured: ModuleType
    errors: ModuleType


def format_failures(*, structured: ModuleType) -> List[str]:
    """How `EntryFormat` and `FORMATS` depart from D4: an abstract base, and each path an instance of its subclass
    with the tree D3 reads it in."""
    failures = [] if inspect.isabstract(structured.EntryFormat) else ["EntryFormat is not abstract"]
    formats = structured.FORMATS
    if not isinstance(formats, collections.abc.Mapping) or set(formats) != set(STRUCTURED_PATHS):
        return [*failures, f"FORMATS is {formats!r}, not a mapping of {list(STRUCTURED_PATHS)}"]
    for path, (class_name, tree) in FORMAT_CLASSES.items():
        format_class = getattr(structured, class_name)
        if not (isinstance(format_class, type) and issubclass(format_class, structured.EntryFormat)):
            failures.append(f"{class_name} is not a subclass of EntryFormat")
        elif not isinstance(formats[path], format_class):
            failures.append(f"FORMATS[{path!r}] is {formats[path]!r}, not a {class_name}")
        if getattr(formats[path], ATTRIBUTE_TREE, None) != tree:
            failures.append(f"FORMATS[{path!r}].tree is {getattr(formats[path], ATTRIBUTE_TREE, None)!r}, not {tree!r}")
    return failures


def engine_of(*, installer: Any) -> Engine:
    """`structured.py` first, so its absence is the assertion that fails; then `errors.EntriesError`."""
    structured = installer.module(name=STRUCTURED_MODULE, names=STRUCTURED_NAMES)
    errors = installer.module(name=ERRORS_MODULE, names=ERRORS_NAMES)
    assert issubclass(errors.EntriesError, errors.InstallerError), "EntriesError is not an InstallerError (design D4)"
    assert format_failures(structured=structured) == []
    return Engine(structured=structured, errors=errors)


def union_of(
    *, engine: Engine, path: str, copy: Optional[bytes], own: Sequence[Identity], target: Optional[bytes]
) -> bytes:
    """`union`'s answer for one path, asserted to be bytes."""
    result = engine.structured.union(path=path, copy=copy, own=tuple(own), target=target)
    assert isinstance(result, bytes), f"union returned {type(result).__name__}, not bytes"
    return result


def outcome_of(
    *, engine: Engine, path: str, copy: Optional[bytes], own: Sequence[Identity], target: Optional[bytes]
) -> Any:
    """`structured_outcomes`' answer for one judged path, asserted to be its `StructuredOutcome`."""
    outcomes = engine.structured.structured_outcomes(
        copies={path: copy}, own={path: tuple(own)}, targets={} if target is None else {path: target}
    )
    assert isinstance(outcomes, collections.abc.Mapping), f"structured_outcomes returned {type(outcomes).__name__}"
    assert set(outcomes) == {path}, f"structured_outcomes names {sorted(outcomes)}, not the judged path {path!r}"
    outcome = outcomes[path]
    assert isinstance(outcome, engine.structured.StructuredOutcome), f"{outcome!r} is not a StructuredOutcome"
    lacking = [name for name in OUTCOME_ATTRIBUTES if not hasattr(outcome, name)]
    assert lacking == [], f"a StructuredOutcome carries no {lacking}"
    return outcome


def outcome_failures(
    *, oracle: FormatOracle, outcome: Any, category: Optional[str], copy: str, union: bytes
) -> List[str]:
    """How the outcome departs from D4 "`merge` or nothing": its category, the union as a `merge`'s content, and an
    unnamed path's union equal to its copy."""
    failures: List[str] = []
    if outcome.category != category:
        failures.append(f"the outcome is {outcome.category!r}, not {category!r}")
    if category == MERGE and outcome.content != union:
        failures.append(f"the merge's content is {outcome.content!r}, not the union {union!r}")
    if category is None and not oracle.same_file(copy=copy, union=decoded(data=union)):
        failures.append(f"the path is unnamed, but its union {union!r} is not the copy {copy!r}")
    return failures


def property_failures(*, engine: Engine, oracle: FormatOracle, case: UnionCase) -> List[str]:
    """§ Correctness Properties AC-4.1, AC-4.2 for one drawn case."""
    copy = decoded(data=case.copy)
    target = None if case.target is None else decoded(data=case.target)
    copy_entries = oracle.entries(text=copy)
    target_entries = [] if target is None else oracle.entries(text=target)
    outcome = outcome_of(engine=engine, path=oracle.path, copy=case.copy, own=case.own, target=case.target)
    if is_customised(copy_entries=copy_entries, target_entries=target_entries):
        if outcome.category == CHANGED:
            return []
        return [f"the copy is customised, yet the outcome is {outcome.category!r}, not {CHANGED!r}"]
    union = union_of(engine=engine, path=oracle.path, copy=case.copy, own=case.own, target=case.target)
    category = expected_category(copy_entries=copy_entries, target_entries=target_entries, own=case.own)
    return [
        *relation_failures(oracle=oracle, copy=copy, target=target, own=case.own, union=decoded(data=union)),
        *outcome_failures(oracle=oracle, outcome=outcome, category=category, copy=copy, union=union),
    ]


# --- AC-4.1, AC-4.2: the union holds the unowned copy entries and the target's entries ------------------------------


@pytest.mark.parametrize("path", STRUCTURED_PATHS)
def test_union_holds_unowned_and_target_entries(path: str) -> None:
    """AC-4.1, AC-4.2, § Correctness Properties: a customised copy is `changed since install`; any other unions to its
    unowned entries and the target's, each once, in place, its project text kept, `merge` exactly when it changes."""
    assert literal_example_failures() == [], "the literal examples and the test's oracle state different rules"
    oracle = ORACLES[path]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(data=st.data())
        def the_union_property(data: Any) -> None:
            case = oracle.draw_case(data=data)
            assert generator_failures(oracle=oracle, case=case) == [], "the drawn copy repeats a project identity"
            assert property_failures(engine=engine, oracle=oracle, case=case) == []

        the_union_property()


# --- AC-4.2: a missing copy holds no entry --------------------------------------------------------------------------


@pytest.mark.parametrize("path", STRUCTURED_PATHS)
def test_missing_copy_holds_no_entry(path: str) -> None:
    """AC-4.2: a missing structured file counts as a copy that holds no entry, so its union is the target's literal
    entries and its outcome is `merge`, whatever the lock records as the framework's own."""
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        for own in ((), OWN[path]):
            union = union_of(engine=engine, path=path, copy=None, own=own, target=TARGETS[path])
            assert union == TARGETS[path], f"own {own}: the union of a missing copy is {union!r}"
            outcome = outcome_of(engine=engine, path=path, copy=None, own=own, target=TARGETS[path])
            assert (outcome.category, outcome.content) == (MERGE, TARGETS[path]), f"own {own}: {outcome!r}"


# --- AC-4.1: the project's text stays as it is and where it is ------------------------------------------------------


@pytest.mark.parametrize("path", STRUCTURED_PATHS)
def test_union_keeps_project_text_in_place(path: str) -> None:
    """AC-4.1: the union of each literal copy is the literal file: the project's preamble, own section, comments and
    settings members byte-equal and in place, the target's entries the copy lacks appended."""
    example = KEEP_IN_PLACE_EXAMPLES[path]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        union = union_of(engine=engine, path=path, copy=example.copy, own=example.own, target=example.target)
        assert union == example.union
        outcome = outcome_of(engine=engine, path=path, copy=example.copy, own=example.own, target=example.target)
        assert (outcome.category, outcome.content) == (MERGE, example.union)


# --- AC-4.1: a project's own hook group is a project entry ----------------------------------------------------------


def test_project_hook_group_is_kept() -> None:
    """AC-4.1, D4: a group whose command is `python tools/secret_hooks.py` runs no dispatcher, so it is a project
    entry: kept in place beside the dispatcher's group, and kept under `PostToolUse`, whose dispatcher group the lock
    records as the framework's own and the target dropped."""
    copy = settings_bytes(document=COPY_WITH_PROJECT_GROUPS)
    expected = settings_bytes(document=UNION_WITH_PROJECT_GROUPS)
    target = TARGETS[SETTINGS_PATH]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        union = union_of(engine=engine, path=SETTINGS_PATH, copy=copy, own=HOOK_GROUP_OWN, target=target)
        assert union == expected
        outcome = outcome_of(engine=engine, path=SETTINGS_PATH, copy=copy, own=HOOK_GROUP_OWN, target=target)
        assert (outcome.category, outcome.content) == (MERGE, expected)


# --- AC-4.2: a customised framework entry is left to the update run's merge -----------------------------------------


@pytest.mark.parametrize("case", sorted(CUSTOMISED_COPIES))
def test_customised_framework_entry_is_left_to_merge(case: str) -> None:
    """AC-4.2, D4 "A customised framework entry": a copy that holds a target identity as anything other than that one
    entry is named `changed since install`."""
    path, copy = CUSTOMISED_COPIES[case]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        outcome = outcome_of(engine=engine, path=path, copy=copy, own=OWN[path], target=TARGETS[path])
        assert outcome.category == CHANGED


# --- AC-4.2: formatting alone is no change --------------------------------------------------------------------------


@pytest.mark.parametrize("case", sorted(FORMATTING_COPIES))
def test_formatting_alone_is_no_change(case: str) -> None:
    """AC-4.2, D4 "`merge` or nothing": a settings copy is compared as parsed JSON, a text copy with CR LF read as LF,
    so a copy that differs from its union in formatting alone is unnamed."""
    path, copy = FORMATTING_COPIES[case]
    oracle = ORACLES[path]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        outcome = outcome_of(engine=engine, path=path, copy=copy, own=OWN[path], target=TARGETS[path])
        assert outcome.category is None
        union = union_of(engine=engine, path=path, copy=copy, own=OWN[path], target=TARGETS[path])
        assert oracle.same_file(copy=decoded(data=copy), union=decoded(data=union)), f"the union is {union!r}"


# --- AC-4.2: a copy the format cannot parse -------------------------------------------------------------------------


@pytest.mark.parametrize("case", sorted(REFUSED_COPIES))
def test_unparsable_copy_raises_entries_error(case: str) -> None:
    """AC-4.2, D4 "The formats"; verify-01 F-3, mutants S1 to S4: a copy that is not UTF-8 (S1: never read with
    replacement characters), a settings copy that is not JSON or not a JSON object, whose `permissions` or `hooks` is
    not a JSON object (S2) or whose event is not a list (S3), and one that holds a list of the target as no list (S4),
    make `union` raise `EntriesError` with its refusal, and the path is named `changed since install`."""
    copy = REFUSED_COPIES[case]
    target = TARGETS[copy.path]
    own = OWN[copy.path]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        with pytest.raises(expected_exception=engine.errors.EntriesError, match=re.escape(pattern=copy.refusal)):
            engine.structured.union(path=copy.path, copy=copy.data, own=own, target=target)
        outcome = outcome_of(engine=engine, path=copy.path, copy=copy.data, own=own, target=target)
        assert outcome.category == CHANGED


# --- DL-029: a target source the format cannot parse is a release the engine refuses --------------------------------


@pytest.mark.parametrize("case", sorted(UNPARSABLE_COPIES))
def test_unparsable_target_source_is_a_release_error(case: str) -> None:
    """DL-029, D4 "The formats"; verify-01 F-6, mutant S5: each file a format cannot parse, shipped as the target
    release's source, makes `union` and `structured_outcomes` raise `ReleaseError` naming the path and the refusal,
    never union the copy with an empty target nor name the path `changed since install`."""
    source = UNPARSABLE_COPIES[case]
    copy = KEEP_IN_PLACE_EXAMPLES[source.path].copy
    own = OWN[source.path]
    refusal = re.escape(pattern=f"{TARGET_REFUSAL} {source.path}: {source.refusal}")
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        with pytest.raises(expected_exception=engine.errors.ReleaseError, match=refusal):
            engine.structured.union(path=source.path, copy=copy, own=own, target=source.data)
        with pytest.raises(expected_exception=engine.errors.ReleaseError, match=refusal):
            engine.structured.structured_outcomes(
                copies={source.path: copy}, own={source.path: own}, targets={source.path: source.data}
            )


# --- AC-4.1: a hook group that launches nothing is a project entry --------------------------------------------------


@pytest.mark.parametrize("case", sorted(SHAPELESS_GROUP_EXAMPLES))
def test_shapeless_hook_group_is_a_project_entry(case: str) -> None:
    """AC-4.1, D4 `SettingsEntriesFormat`, `hooks._hook_launches`; verify-01 F-3, mutant S6: a group that is not an
    object, or whose `hooks` is not a list, launches nothing, so it runs no dispatcher even where its text names the
    dispatcher's path: it is a project entry, kept in place under its event, the target's group of the event after
    it, and the path is a `merge`."""
    example = SHAPELESS_GROUP_EXAMPLES[case]
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        union = union_of(engine=engine, path=SETTINGS_PATH, copy=example.copy, own=example.own, target=example.target)
        assert union == example.union
        outcome = outcome_of(
            engine=engine, path=SETTINGS_PATH, copy=example.copy, own=example.own, target=example.target
        )
        assert (outcome.category, outcome.content) == (MERGE, example.union)


# --- AC-4.1: the project's tailoring of the permissions is kept -----------------------------------------------------


def test_tailored_permissions_are_kept() -> None:
    """AC-4.1, D3 "The shipped sources": a project that dropped Part 5.1's AWS and MCP rules keeps them absent, even
    where the lock names them as the framework's own; the target's other rules are appended."""
    copy = settings_bytes(document=TAILORED_COPY)
    target = settings_bytes(document=TAILORED_TARGET)
    expected = settings_bytes(document=TAILORED_UNION)
    with pytest.MonkeyPatch.context() as patch:
        engine = engine_of(installer=fx.load_installer(monkeypatch=patch))
        union = union_of(engine=engine, path=SETTINGS_PATH, copy=copy, own=TAILORED_OWN, target=target)
        assert union == expected
        rules = [entry.value for entry in ORACLES[SETTINGS_PATH].entries(text=decoded(data=union))]
        assert [rule for rule in rules if rule in (*MCP_ALLOW, *AWS_DENY)] == []
        outcome = outcome_of(engine=engine, path=SETTINGS_PATH, copy=copy, own=TAILORED_OWN, target=target)
        assert (outcome.category, outcome.content) == (MERGE, expected)
