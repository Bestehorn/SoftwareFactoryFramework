"""The texts and the layout rows of issue #209 (design C5, C6): the setup prompts, ``prompts/update.txt``,
``templates/githooks/`` and ``src/payload/scripts/framework_installer/layout.json``, held to the clauses of design
§ Correctness Properties for AC-1.5, AC-1.6, AC-3.1, AC-3.2, AC-3.3, AC-4.1, AC-4.2 and UB-7, as issue #229 restates
them for its hook header (design C1, § The header, § Testing Strategy "Pins this change restates or removes"; its
DL-003 supersedes #209's "no template starts a shell" pin). A bare criterion id is #209's; a criterion of #229 is
named with its issue, here and in the failure messages:

- ``test_part_2_3_has_the_setup_agent_run_the_setup_step`` (AC-1.5), per setup prompt: one prose sentence of Part 2.3
  names ``python scripts/setup_hooks.py`` and the setup agent, with no negation word in the clause before the command;
  every prose sentence of Parts 2.2 and 2.3 that names the command names who runs it: the setup agent,
  ``framework_install.py`` or the session-start gate.
- ``test_no_sentence_affirms_running_the_retired_script`` (AC-1.5), per setup prompt: no prose sentence of the prompt,
  nor of its Parts 2.2 and 2.3 cut on their own, names ``setup-hooks.sh`` and ``run`` with no negation word in the
  clause before ``run`` (``_affirms``).
- ``test_update_step_3_runs_the_staged_setup_step`` (AC-1.6): one prose sentence of step 3 ("Isolate") of
  ``prompts/update.txt`` names ``python <staging>/src/payload/scripts/setup_hooks.py`` with no negation word in the
  clause before it.
- ``test_the_row_ships_in_the_shared_tree`` (AC-3.1, AC-3.2; #229 UB-4): exactly one row has the source
  ``templates/githooks/`` and exactly one the source ``src/payload/scripts/setup_hooks.py``; each has its target
  (``.githooks/``, ``scripts/setup_hooks.py``) and the tree ``shared``.
- ``test_no_row_installs_a_shell_script_as_a_hook_or_the_setup_step`` (AC-3.3; #229 UB-4), per target ``.githooks/``
  and ``scripts/setup_hooks.py``: at least one row targets it, and no source file of such a row (each file under a
  prefix source, less the row's ``exclude``) has a first line that names ``sh`` or ``bash``, but for a ``.githooks/``
  source whose first two lines are the header and which parses as Python 3.9 (``ast.parse`` with
  ``feature_version=(3, 9)``): that one is accepted. The ``scripts/setup_hooks.py`` target accepts no shell line.
- ``test_each_githooks_template_starts_with_the_header`` (#229 AC-2.1): ``templates/githooks/`` holds files, and the
  first two lines of each, split at the line feed and kept whole, are the header.
- ``test_the_retired_setup_template_is_gone`` (AC-4.1): the bash setup template under ``templates/`` does not exist.
- ``test_no_row_installs_the_retired_script`` (AC-4.1): no row targets ``scripts/setup-hooks.sh``.
- ``test_no_shipped_file_names_the_retired_script`` (AC-4.2): no file under ``prompts/``, ``clients/``, ``templates/``
  or ``src/``, but ``src/hooks/tests/`` and ``src/payload/test/``, holds the bytes of ``scripts/setup-hooks.sh``. The
  files are what ``git ls-files`` lists as tracked or as untracked and not ignored; ``prompts/update.txt`` is the next
  test's.
- ``test_update_names_the_retired_script_only_as_obsolete`` (AC-4.2): every prose sentence of ``prompts/update.txt``
  that holds ``scripts/setup-hooks.sh`` names ``obsolete`` and one of ``remove``, ``removes``, ``removed``, and the
  file holds it nowhere else (no fenced block, no table line).
- ``test_the_hooks_row_stays_executable`` (UB-7): the ``templates/githooks/`` row keeps ``"executable": true``.
- ``test_part_2_2_commits_the_hooks_executable`` (UB-7), per setup prompt: one prose sentence of Part 2.2 names
  ``--chmod=+x`` and ``.githooks/``.

Text is cut and matched with the helpers of ``test/test_install_mode_texts.py`` (``Cut``, ``Section``, ``_units``,
``_names``, ``_affirms``), loaded by path once per process and kept in ``sys.modules`` for its dataclasses, as
``test/test_framework_install_layout.py`` ``_load_fixtures`` loads its fixtures; that module's docstring states how
sentences, clauses, negation words and phrases are matched. Part 2.2 runs from its ``### Part 2.2 —`` heading and Part
2.3 from its own, each to the next heading of level three or higher or ``---`` line outside a fenced block; step 3 is
the ``3. Isolate.`` item of ``## Task``, up to the next numbered item. A first line names a shell where ``sh`` or
``bash`` stands as a word that no word character, dot or hyphen precedes: ``#!/bin/sh`` and ``#!/usr/bin/env bash``
name one, a ``.sh`` suffix does not.

The header is the two lines of #229 design § The header: ``#!/bin/sh``, then the line that reads the record and
``exec``s the recorded command, or the first hook command where nothing is recorded, on the hook's own file. Its record
key and that command are ``setup_hooks.RECORD_KEY`` and ``setup_hooks.HOOK_COMMANDS[0]``, read with ``ast`` inside the
row that needs them (the script is not run), so a setup step without them fails the row on an assertion.

This file never spells the retired template's path in one piece: ``test/test_layout.py`` checks every framework path a
live file names, and the template no longer exists once task 3.6 deletes it.

Run: ``python scripts/run_tests.py test/test_git_hooks_texts.py`` (needs git on PATH).
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
HELPERS_PATH = Path(__file__).resolve().parent / "test_install_mode_texts.py"
HELPERS_MODULE = "git_hooks_texts_install_mode_helpers"


def _load_helpers() -> ModuleType:
    """The text helpers, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(HELPERS_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == HELPERS_PATH:
        return loaded
    assert HELPERS_PATH.is_file(), f"{HELPERS_PATH} does not exist: the text helpers of issue #177"
    spec = importlib.util.spec_from_file_location(name=HELPERS_MODULE, location=HELPERS_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {HELPERS_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[HELPERS_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


texts = _load_helpers()

# The criteria, as the failure messages name them.
AC_1_5 = "AC-1.5"
AC_1_6 = "AC-1.6"
AC_3_1 = "AC-3.1"
AC_3_2 = "AC-3.2"
AC_3_3 = "AC-3.3"
AC_4_1 = "AC-4.1"
AC_4_2 = "AC-4.2"
UB_7 = "UB-7"
ISSUE_229_AC_2_1 = "#229 AC-2.1"
ISSUE_229_UB_4 = "#229 UB-4"

TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
LINE_FEED_BYTES = b"\n"
CARRIAGE_RETURN = "\r"
PATH_SEPARATOR = "/"
ANY_NAME = "*"

# The files whose texts are checked.
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
SETUP_PROMPTS = (SETUP_CLAUDE, SETUP_KIRO)
PROMPT_IDS = [Path(prompt).name for prompt in SETUP_PROMPTS]
UPDATE = "prompts/update.txt"
LAYOUT_JSON = "src/payload/scripts/framework_installer/layout.json"

# The headings and opening words each section starts at, and what ends a numbered step of update.txt.
PART_2_2 = "### Part 2.2 —"
PART_2_3 = "### Part 2.3 —"
PART_2_2_LABEL = "Part 2.2"
PART_2_3_LABEL = "Part 2.3"
PARTS_2_2_AND_2_3 = ((PART_2_2, PART_2_2_LABEL), (PART_2_3, PART_2_3_LABEL))
TASK = "## Task"
STEP_3 = "3. Isolate."
STEP_3_LABEL = "## Task step 3"
STEP_RE = re.compile(pattern=r"^\d+\. ", flags=re.MULTILINE)

# The setup step (design C2) and the commands the texts name for it (C5).
SETUP_STEP_SOURCE = "src/payload/scripts/setup_hooks.py"
SETUP_STEP_TARGET = "scripts/setup_hooks.py"
SETUP_COMMAND = "python scripts/setup_hooks.py"
STAGED_SETUP_COMMAND = "python <staging>/src/payload/scripts/setup_hooks.py"
SETUP_AGENT = "setup agent"
# AC-1.5: who runs the setup step.
RUNNERS = (SETUP_AGENT, "framework_install.py", "session-start gate")
RUN = "run"

# The bash files the change retires (design C6). The template's path is joined from parts (module docstring).
RETIRED_SCRIPT_NAME = "setup-hooks.sh"
RETIRED_SCRIPT = f"scripts/{RETIRED_SCRIPT_NAME}"
RETIRED_SCRIPT_BYTES = RETIRED_SCRIPT.encode(encoding=TEXT_ENCODING)
TEMPLATES_PREFIX = "templates/"
TEMPLATE_SUFFIX = ".template"
RETIRED_TEMPLATE = f"{TEMPLATES_PREFIX}{RETIRED_SCRIPT_NAME}{TEMPLATE_SUFFIX}"
# AC-4.2: update.txt names the retired script only as an obsolete file that the update removes.
OBSOLETE = "obsolete"
REMOVE_WORDS = ("remove", "removes", "removed")

# The tracked hooks and their index mode (UB-7).
GITHOOKS_SOURCE = "templates/githooks/"
GITHOOKS_TARGET = ".githooks/"
CHMOD = "--chmod=+x"
EXECUTABLE_SENTENCE = (CHMOD, GITHOOKS_TARGET)

# The fields of layout.json and its shared tree.
FIELD_ROWS = "rows"
FIELD_SOURCE = "source"
FIELD_TARGET = "target"
FIELD_TREE = "tree"
FIELD_EXCLUDE = "exclude"
FIELD_EXECUTABLE = "executable"
TREE_SHARED = "shared"
# AC-3.3: the targets no shell script may be installed at.
SHELL_FREE_TARGETS = (GITHOOKS_TARGET, SETUP_STEP_TARGET)

# #229 design § The header: the two lines both hook files begin with, the second built from the setup step's record
# key and its first hook command, and the Python the whole file still parses as (#229 UB-4).
HEADER_SHELL_LINE = "#!/bin/sh"
HEADER_COMMAND_LINE = "'''':; c=$(git config --local --get {key}); exec \"${{c:-{command}}}\" \"$0\" \"$@\" # '''"
NAME_RECORD_KEY = "RECORD_KEY"
NAME_HOOK_COMMANDS = "HOOK_COMMANDS"
HEADER_NAMES = (NAME_RECORD_KEY, NAME_HOOK_COMMANDS)
HEADER_LINE_COUNT = 2
PYTHON_FLOOR = (3, 9)

# `sh` or `bash` as a word that no word character, dot or hyphen precedes, and no word character, hyphen or suffix
# follows: `#!/bin/sh` and `#!/usr/bin/env bash` name a shell, `setup-hooks.sh` does not.
SHELL_RE = re.compile(pattern=r"(?<![\w.-])(?:ba)?sh(?![\w-]|\.[\w-])")

# The AC-4.2 scan: the trees it reads, the test trees it leaves out, and how it lists their files.
GIT = "git"
LS_FILES = ("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--")
SCANNED_TREES = ("prompts", "clients", "templates", "src")
UNSCANNED_TREES = ("src/hooks/tests/", "src/payload/test/")
NUL = "\0"


# --- Sections and rows ----------------------------------------------------------------------------------------------


def _part(*, path: str, start: str, label: str) -> Any:
    """Part 2.2 or 2.3 of a setup prompt, to the next heading of level three or higher or ``---`` line."""
    return texts.Section(path=path, label=label, cuts=(texts.Cut(start=start, end=texts.SUBSECTION_END_RE),))


def _part_units(*, path: str, start: str, label: str) -> List[str]:
    """The prose sentences of one part, each in plain form."""
    return texts._units(text=_part(path=path, start=start, label=label).found())


STEP_3_SECTION = texts.Section(
    path=UPDATE,
    label=STEP_3_LABEL,
    cuts=(texts.Cut(start=TASK, end=texts.H2_END_RE), texts.Cut(start=STEP_3, end=STEP_RE)),
)


def _names_any(*, sentence: str, phrases: tuple[str, ...]) -> bool:
    """Whether the plain ``sentence`` names at least one of ``phrases``."""
    return any(texts._names(text=sentence, phrase=phrase) for phrase in phrases)


def _layout_rows() -> List[Dict[str, Any]]:
    """The rows of the shipped ``layout.json``."""
    path = ROOT / LAYOUT_JSON
    assert path.is_file(), f"{LAYOUT_JSON} does not exist"
    return json.loads(s=path.read_text(encoding=TEXT_ENCODING))[FIELD_ROWS]


def _first_line(*, path: Path) -> str:
    """The first line of a file, without its line end."""
    head = path.read_bytes().split(sep=LINE_FEED_BYTES, maxsplit=1)[0]
    return head.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).rstrip(CARRIAGE_RETURN)


def _shell_gaps(*, paths: List[Path]) -> List[str]:
    """One line per path that is missing or whose first line names a shell."""
    gaps = []
    for path in paths:
        where = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            gaps.append(f"{where} does not exist")
        elif SHELL_RE.search(string=_first_line(path=path)):
            gaps.append(f"{where}: the first line {_first_line(path=path)!r} names a shell")
    return gaps


def _sources(*, row: Dict[str, Any]) -> List[Path]:
    """The files a row installs from: its source, or each file under a prefix source less the row's ``exclude``."""
    source = row[FIELD_SOURCE]
    if not source.endswith(PATH_SEPARATOR):
        return [ROOT / source]
    base = ROOT / source
    excluded = set(row.get(FIELD_EXCLUDE, ()))
    return sorted(
        path
        for path in base.rglob(pattern=ANY_NAME)
        if path.is_file() and path.relative_to(base).as_posix() not in excluded
    )


def _setup_step_literals(*, names: Tuple[str, ...]) -> Dict[str, Any]:
    """The value of each of ``names`` that a module-level assignment of the setup step binds to a literal, read with
    ``ast``: the script is not run. A name it binds to no literal fails the row on an assertion."""
    path = ROOT / SETUP_STEP_SOURCE
    assert path.is_file(), f"{SETUP_STEP_SOURCE} does not exist"
    tree = ast.parse(source=path.read_text(encoding=TEXT_ENCODING), filename=str(path))
    found: Dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            target, value = node.target.id, node.value
        else:
            continue
        if target not in names:
            continue
        try:
            found[target] = ast.literal_eval(node_or_string=value)
        except ValueError:
            found.pop(target, None)
    missing = [name for name in names if name not in found]
    assert not missing, f"{SETUP_STEP_SOURCE} binds no literal to {missing} at module level (#229 design C2)"
    return found


def _header() -> Tuple[str, str]:
    """The two lines of #229 design § The header, built from ``setup_hooks.RECORD_KEY`` and
    ``setup_hooks.HOOK_COMMANDS[0]``."""
    literals = _setup_step_literals(names=HEADER_NAMES)
    key, commands = literals[NAME_RECORD_KEY], literals[NAME_HOOK_COMMANDS]
    assert isinstance(key, str) and key, f"setup_hooks.{NAME_RECORD_KEY} is {key!r}, not a non-empty string"
    assert isinstance(commands, tuple) and commands and isinstance(commands[0], str), (
        f"setup_hooks.{NAME_HOOK_COMMANDS} is {commands!r}, not a non-empty tuple of commands"
    )
    return (HEADER_SHELL_LINE, HEADER_COMMAND_LINE.format(key=key, command=commands[0]))


def _leading_lines(*, path: Path) -> Tuple[str, ...]:
    """The first two lines of a file, split at the line feed and kept whole: a carriage return stays in its line."""
    lines = path.read_bytes().split(sep=LINE_FEED_BYTES, maxsplit=HEADER_LINE_COUNT)[:HEADER_LINE_COUNT]
    return tuple(line.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS) for line in lines)


def _parses_as_python(*, path: Path) -> bool:
    """Whether a file decodes as UTF-8 and parses as Python 3.9."""
    try:
        ast.parse(
            source=path.read_bytes().decode(encoding=TEXT_ENCODING),
            filename=str(path),
            feature_version=PYTHON_FLOOR,
        )
    except (SyntaxError, ValueError):
        return False
    return True


def _starts_with_the_header(*, path: Path, header: Tuple[str, str]) -> bool:
    """Whether a file exists, begins with the two ``header`` lines and parses as Python 3.9: the hook of #229 design
    C1, which git starts through the shell and which stays a Python program (#229 UB-4)."""
    return path.is_file() and _leading_lines(path=path) == header and _parses_as_python(path=path)


# --- AC-1.5: the setup agent runs the setup step; nothing runs the bash script --------------------------------------


@pytest.mark.parametrize(argnames="prompt", argvalues=SETUP_PROMPTS, ids=PROMPT_IDS)
def test_part_2_3_has_the_setup_agent_run_the_setup_step(prompt: str) -> None:
    part_2_2 = _part_units(path=prompt, start=PART_2_2, label=PART_2_2_LABEL)
    part_2_3 = _part_units(path=prompt, start=PART_2_3, label=PART_2_3_LABEL)
    gaps = []
    if not any(
        texts._names(text=sentence, phrase=SETUP_AGENT) and texts._affirms(sentence=sentence, phrase=SETUP_COMMAND)
        for sentence in part_2_3
    ):
        gaps.append(
            f"no prose sentence of {PART_2_3_LABEL} names {SETUP_COMMAND!r} and {SETUP_AGENT!r} with none of "
            f"{texts.NEGATIONS} in the clause before the command"
        )
    gaps.extend(
        f"a sentence names {SETUP_COMMAND!r} but not who runs it, one of {RUNNERS}: {sentence!r}"
        for sentence in part_2_2 + part_2_3
        if texts._names(text=sentence, phrase=SETUP_COMMAND) and not _names_any(sentence=sentence, phrases=RUNNERS)
    )
    assert not gaps, f"{AC_1_5}: {prompt} does not have the setup agent run the setup step (design C5):\n" + (
        LINE_FEED.join(gaps)
    )


def _sentences_running_the_retired_script(*, prompt: str) -> List[str]:
    """The prose sentences of the whole prompt, and of its Parts 2.2 and 2.3 cut on their own, that name
    ``setup-hooks.sh`` and ``run`` with no negation word in the clause before ``run``; each once, in order."""
    whole = texts._units(text=texts._read(path=ROOT / prompt))
    parts = [
        sentence
        for start, label in PARTS_2_2_AND_2_3
        for sentence in _part_units(path=prompt, start=start, label=label)
    ]
    found: List[str] = []
    for sentence in whole + parts:
        if sentence in found or not texts._names(text=sentence, phrase=RETIRED_SCRIPT_NAME):
            continue
        if texts._affirms(sentence=sentence, phrase=RUN):
            found.append(sentence)
    return found


@pytest.mark.parametrize(argnames="prompt", argvalues=SETUP_PROMPTS, ids=PROMPT_IDS)
def test_no_sentence_affirms_running_the_retired_script(prompt: str) -> None:
    found = _sentences_running_the_retired_script(prompt=prompt)
    assert not found, (
        f"{AC_1_5}: these prose sentences of {prompt} name {RETIRED_SCRIPT_NAME!r} and {RUN!r} with none of "
        f"{texts.NEGATIONS} in the clause before {RUN!r}:\n" + LINE_FEED.join(repr(sentence) for sentence in found)
    )


# --- AC-1.6: the update run executes the staged setup step ----------------------------------------------------------


def test_update_step_3_runs_the_staged_setup_step() -> None:
    sentences = texts._units(text=STEP_3_SECTION.found())
    assert any(texts._affirms(sentence=sentence, phrase=STAGED_SETUP_COMMAND) for sentence in sentences), (
        f"{AC_1_6}: no prose sentence of {STEP_3_SECTION.where} names {STAGED_SETUP_COMMAND!r} with none of "
        f"{texts.NEGATIONS} in the clause before it"
    )


# --- AC-3.1, AC-3.2, AC-3.3: the hooks and the setup step ship as Python in the shared tree --------------------------


@dataclass(frozen=True)
class SharedRow:
    """One row the layout puts in the ``shared`` tree, and the criterion that names it."""

    label: str
    source: str
    target: str
    criterion: str


SHARED_ROWS = (
    SharedRow(label="githooks", source=GITHOOKS_SOURCE, target=GITHOOKS_TARGET, criterion=AC_3_1),
    SharedRow(label="setup_hooks", source=SETUP_STEP_SOURCE, target=SETUP_STEP_TARGET, criterion=AC_3_2),
)


@pytest.mark.parametrize(argnames="expected", argvalues=SHARED_ROWS, ids=[row.label for row in SHARED_ROWS])
def test_the_row_ships_in_the_shared_tree(expected: SharedRow) -> None:
    rows = [row for row in _layout_rows() if row[FIELD_SOURCE] == expected.source]
    assert len(rows) == 1, (
        f"{expected.criterion}, {ISSUE_229_UB_4}: {len(rows)} rows of {LAYOUT_JSON} have the source "
        f"{expected.source!r}, expected exactly one, installing it at {expected.target!r} in the tree {TREE_SHARED!r}"
    )
    found = (rows[0].get(FIELD_TARGET), rows[0].get(FIELD_TREE))
    assert found == (expected.target, TREE_SHARED), (
        f"{expected.criterion}, {ISSUE_229_UB_4}: the {expected.source!r} row of {LAYOUT_JSON} has the target and "
        f"tree {found}, expected {(expected.target, TREE_SHARED)}"
    )


@pytest.mark.parametrize(argnames="target", argvalues=SHELL_FREE_TARGETS, ids=list(SHELL_FREE_TARGETS))
def test_no_row_installs_a_shell_script_as_a_hook_or_the_setup_step(target: str) -> None:
    rows = [row for row in _layout_rows() if row[FIELD_TARGET].startswith(target)]
    assert rows, f"{AC_3_3}: no row of {LAYOUT_JSON} targets {target!r}"
    # #229 UB-4: only a hook may start with the header, and only while the whole file stays Python 3.9.
    header: Optional[Tuple[str, str]] = _header() if target == GITHOOKS_TARGET else None
    gaps = []
    for row in rows:
        sources = _sources(row=row)
        if not sources:
            gaps.append(f"the row {row[FIELD_SOURCE]!r} -> {row[FIELD_TARGET]!r} has no source file")
        judged = [path for path in sources if header is None or not _starts_with_the_header(path=path, header=header)]
        gaps.extend(_shell_gaps(paths=judged))
    accepted = f", other than a hook starting with the header {header!r} that parses as Python 3.9" if header else ""
    assert not gaps, (
        f"{AC_3_3}, {ISSUE_229_UB_4}: a row of {LAYOUT_JSON} targeting {target!r} installs a shell script{accepted}:\n"
        + LINE_FEED.join(gaps)
    )


# --- #229 AC-2.1: each hook template starts with the header -----------------------------------------------------------


def test_each_githooks_template_starts_with_the_header() -> None:
    directory = ROOT / GITHOOKS_SOURCE
    assert directory.is_dir(), f"{GITHOOKS_SOURCE} is not a directory"
    hooks = sorted(path for path in directory.iterdir() if path.is_file())
    assert hooks, f"{ISSUE_229_AC_2_1}: {GITHOOKS_SOURCE} holds no file"
    header = _header()
    gaps = []
    for path in hooks:
        found = _leading_lines(path=path)
        if found != header:
            gaps.append(f"{path.relative_to(ROOT).as_posix()}: the first two lines are {found!r}")
    assert not gaps, (
        f"{ISSUE_229_AC_2_1}: a file of {GITHOOKS_SOURCE} does not start with the two lines of #229 design "
        f"§ The header, {header!r}:\n" + LINE_FEED.join(gaps)
    )


# --- AC-4.1: the bash files are gone --------------------------------------------------------------------------------


def test_the_retired_setup_template_is_gone() -> None:
    assert not (ROOT / RETIRED_TEMPLATE).exists(), (
        f"{AC_4_1}: {RETIRED_TEMPLATE} still exists; design C6 deletes it with its {LAYOUT_JSON} row"
    )


def test_no_row_installs_the_retired_script() -> None:
    rows = [
        f"{row[FIELD_SOURCE]} -> {row[FIELD_TARGET]}" for row in _layout_rows() if row[FIELD_TARGET] == RETIRED_SCRIPT
    ]
    assert not rows, f"{AC_4_1}: these rows of {LAYOUT_JSON} install {RETIRED_SCRIPT}:\n" + LINE_FEED.join(rows)


# --- AC-4.2: no shipped text names the bash script, but update.txt's obsolete-file sentence -------------------------


def _shipped_files() -> List[str]:
    """The tracked and the untracked, not ignored, files of the scanned trees, less the test trees and update.txt."""
    assert shutil.which(GIT) is not None, f"{GIT} is not on PATH: the {AC_4_2} scan lists its files with git ls-files"
    listing = subprocess.run(args=[GIT, *LS_FILES, *SCANNED_TREES], cwd=str(ROOT), check=True, capture_output=True)
    names = {name for name in listing.stdout.decode(encoding=TEXT_ENCODING).split(sep=NUL) if name}
    return sorted(name for name in names if not name.startswith(UNSCANNED_TREES) and name != UPDATE)


def _lines_naming_the_retired_script(*, name: str) -> List[str]:
    """``<file>:<line>: <text>`` for each line of the file that holds the retired script's path."""
    path = ROOT / name
    if not path.is_file():
        return []
    data = path.read_bytes()
    if RETIRED_SCRIPT_BYTES not in data:
        return []
    lines = data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=LINE_FEED)
    return [f"{name}:{number}: {line.strip()}" for number, line in enumerate(lines, start=1) if RETIRED_SCRIPT in line]


def test_no_shipped_file_names_the_retired_script() -> None:
    files = _shipped_files()
    assert files, f"git ls-files lists no file under {SCANNED_TREES}"
    hits = [hit for name in files for hit in _lines_naming_the_retired_script(name=name)]
    assert not hits, (
        f"{AC_4_2}: these lines under {SCANNED_TREES}, outside {UNSCANNED_TREES}, name {RETIRED_SCRIPT}:\n"
        + LINE_FEED.join(hits)
    )


def _is_obsolete_file_sentence(*, sentence: str) -> bool:
    """Whether the plain ``sentence`` names the retired script as an obsolete file that the update removes."""
    return texts._names(text=sentence, phrase=OBSOLETE) and _names_any(sentence=sentence, phrases=REMOVE_WORDS)


def test_update_names_the_retired_script_only_as_obsolete() -> None:
    raw = texts._read(path=ROOT / UPDATE)
    holding = [sentence for sentence in texts._units(text=raw) if RETIRED_SCRIPT in sentence]
    gaps = [
        f"a prose sentence names it, but not as an obsolete file the update removes: {sentence!r}"
        for sentence in holding
        if not _is_obsolete_file_sentence(sentence=sentence)
    ]
    in_prose = sum(sentence.count(RETIRED_SCRIPT) for sentence in holding)
    outside_prose = texts._plain(text=raw).count(RETIRED_SCRIPT) - in_prose
    if outside_prose:
        gaps.append(f"it is named {outside_prose} times outside prose (a fenced block or a table line)")
    assert not gaps, f"{AC_4_2}: {UPDATE} names {RETIRED_SCRIPT} other than as an obsolete file:\n" + (
        LINE_FEED.join(gaps)
    )


# --- UB-7: the tracked hooks still ship executable ------------------------------------------------------------------


def test_the_hooks_row_stays_executable() -> None:
    rows = [row for row in _layout_rows() if row[FIELD_SOURCE] == GITHOOKS_SOURCE]
    assert len(rows) == 1, f"{UB_7}: {len(rows)} rows of {LAYOUT_JSON} have the source {GITHOOKS_SOURCE!r}"
    assert rows[0].get(FIELD_EXECUTABLE) is True, (
        f'{UB_7}: the {GITHOOKS_SOURCE!r} row of {LAYOUT_JSON} is {rows[0]}; it must keep "{FIELD_EXECUTABLE}": true'
    )


@pytest.mark.parametrize(argnames="prompt", argvalues=SETUP_PROMPTS, ids=PROMPT_IDS)
def test_part_2_2_commits_the_hooks_executable(prompt: str) -> None:
    sentences = _part_units(path=prompt, start=PART_2_2, label=PART_2_2_LABEL)
    assert texts._sentence_holding(sentences=sentences, phrases=EXECUTABLE_SENTENCE), (
        f"{UB_7}: no prose sentence of {prompt} {PART_2_2_LABEL} holds all of {EXECUTABLE_SENTENCE}"
    )
