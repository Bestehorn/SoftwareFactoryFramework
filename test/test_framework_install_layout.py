"""The shipped install layout matches the setup prompts (issue #168, ``tasks.md`` task 6.2; AC-1.1; design D5, D6 and
§ Testing Strategy "Shipped layout").

The engine installs a release's file set from the ``layout.json`` that release ships
(``src/payload/scripts/framework_installer/layout.json``, design D5). This framework test reads repository-only files,
so it lives in ``test/``. ``test_layout_matches_setup_prompts`` parses the shipped file with the engine's own
``framework_installer.layout.parse_layout`` and checks the five points of § Testing Strategy "Shipped layout", each
against an oracle taken from the repository or from the design, never from engine code:

1. its ``claude`` rows equal the ``.claude/`` rows of ``LAYOUT`` in ``scripts/toolchain_manifest.py``, the
   ``src/hooks/`` row excluding ``ruff.toml``;
2. its ``kiro`` rows are exactly the glossary's Kiro layout as design § Testing Strategy spells it (``KIRO_ROWS``):
   ``clients/kiro/agents/`` to ``.kiro/agents/``, ``clients/kiro/prompts/`` to ``.kiro/prompts/``, ``src/hooks/`` to
   ``.kiro/hooks-bin/`` excluding ``ruff.toml`` and ``MIGRATION.md``, and ``clients/common/phases/`` to
   ``.kiro/specs/_workflow/phases/`` and ``clients/common/docs/`` to ``.kiro/docs/`` with the rewrite ``kiro``;
3. its ``kiro`` rewrite equals the ``sed`` program of ``prompts/setup-kiro.txt`` ``### 8A.1``, read from that section
   and parsed as literal ``s#old#new#g`` commands in their order;
4. its ``shared`` rows are exactly D6's ``shared`` rows (``D6_SHARED``), with D6's ``group`` and ``executable`` values,
   and every tracked file a ``shared`` row maps installs where ``toolchain_manifest.install_path(source=...)`` puts it;
   issue #169 D12 adds the adoption document's exact row after the ``codebuild-ci-backup-mechanism.md`` row
   (``ADOPTION_DOCUMENT_SOURCE`` to ``ADOPTION_DOCUMENT_TARGET``);
5. every row resolves against ``git ls-files`` of this checkout: an exact ``source`` is a tracked file, a prefix maps at
   least one tracked file, each ``exclude`` name is a tracked file under its prefix, and no two rows install tracked
   files at one path;
6. (issue #170 task 3.2, AC-1.4, design D2) the one row that gives a ``class`` member is ``clients/kiro/agents/`` to
   ``.kiro/agents/``, and it gives ``tolerant`` (``D2_ROW_CLASSES``, read from the file's JSON), and the engine reads
   each row's ``file_class`` as that class, ``managed`` for every other row;
7. (issue #170 task 3.2, design D3) the ``structured`` member names exactly D3's three install paths, each from D3's
   source under ``templates/framework-entries/`` (``D3_STRUCTURED``), and each source is a tracked file.

A row is compared field for field (``RowFacts``: source, target, tree, group, exclude, rewrite, executable); its class
is point 6's. Every difference of every point is collected and reported in one assertion.

Loading: as ``test_github_api_call_properties.py`` loads its fixtures, the shared
``src/payload/test/framework_installer_fixtures.py`` is loaded by path at import. The engine is loaded by
``load_installer(monkeypatch=...)`` in the test's own body, inside its ``pytest.MonkeyPatch.context()``, and the shipped
``layout.json`` is read there too (the ``tasks.md`` preamble). The test asserts that the file exists before it parses
it, so while task 6.4 has not written it the test fails on that assertion. ``scripts/toolchain_manifest.py`` is loaded
by path as ``test/test_toolchain_manifest.py`` loads it.

Run: ``python scripts/run_tests.py test/test_framework_install_layout.py`` (needs git on PATH).
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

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

# --- The shipped layout and the engine's names (design D5, § Components) --------------------------------------------
LAYOUT_FILE = ROOT / fx.LAYOUT_PATH
LAYOUT_MISSING = f"{fx.LAYOUT_PATH} is not a file: the shipped layout.json is not written yet (issue #168, task 6.4)"
LAYOUT_MODULE = "layout"
ERRORS_MODULE = "errors"
NAME_PARSE_LAYOUT = "parse_layout"
NAME_LAYOUT_ROW = "LayoutRow"
NAME_INSTALLER_ERROR = "InstallerError"
LAYOUT_NAMES = (NAME_PARSE_LAYOUT, NAME_LAYOUT_ROW)
DETAIL_SEPARATOR = "; "

# --- The toolchain manifest tool, whose LAYOUT is the Claude layout (glossary) --------------------------------------
TOOLCHAIN_FILE = ROOT / "scripts" / "toolchain_manifest.py"
TOOLCHAIN_MODULE = "toolchain_manifest"
TOOLCHAIN_NAME = "scripts/toolchain_manifest.py"
NAME_TOOLCHAIN_LAYOUT = "LAYOUT"
NAME_INSTALL_PATH = "install_path"
NAME_MANIFEST_ERROR = "ManifestError"
TOOLCHAIN_NAMES = (NAME_TOOLCHAIN_LAYOUT, NAME_INSTALL_PATH, NAME_MANIFEST_ERROR)
ATTRIBUTE_FILE = "__file__"

# --- Trees, groups, the rewrite and the excludes (design D5, D6) ----------------------------------------------------
TREE_SHARED = fx.TREE_SHARED
TREE_CLAUDE = fx.TREE_CLAUDE
TREE_KIRO = fx.TREE_KIRO
REWRITE_KIRO = fx.REWRITE_KIRO
GROUP_GITHUB = "github"
GROUP_GITLAB = "gitlab"
GROUP_STEWARD = "steward"
PREFIX_MARK = "/"
CLAUDE_TREE_PREFIX = ".claude/"
HOOKS_SOURCE = "src/hooks/"
RUFF_NAME = "ruff.toml"
MIGRATION_NAME = "MIGRATION.md"
#: D6: the `claude` row of `src/hooks/` leaves out `ruff.toml` (`config/toolchain.json` `not_installed`).
CLAUDE_HOOKS_EXCLUDE: FrozenSet[str] = frozenset({RUFF_NAME})
#: D6: the `kiro` row of `src/hooks/` leaves out `ruff.toml` and `MIGRATION.md` (setup-kiro 8A.2).
KIRO_HOOKS_EXCLUDE: FrozenSet[str] = frozenset({RUFF_NAME, MIGRATION_NAME})

# --- setup-kiro `### 8A.1`'s `sed` program (design D6) --------------------------------------------------------------
SETUP_KIRO = ROOT / "prompts" / "setup-kiro.txt"
SETUP_KIRO_NAME = "prompts/setup-kiro.txt"
REWRITE_SECTION = "### 8A.1"
HEADING_END = " "
#: The heading that ends the section: the next `##` or `###` heading.
SECTION_END = re.compile(pattern=r"#{2,3} ")
GROUP_PROGRAM = "program"
GROUP_OLD = "old"
GROUP_NEW = "new"
GROUP_CHAR = "char"
SED_PROGRAM = re.compile(pattern=r"\bsed '(?P<program>[^']*)'")
SED_COMMAND_SEPARATOR = ";"
SED_SUBSTITUTION = re.compile(pattern=r"s#(?P<old>[^#]+)#(?P<new>[^#]*)#g")
#: A backslash that makes the next character literal in a POSIX basic regular expression.
BRE_ESCAPE = re.compile(pattern=r"\\(?P<char>[.*\[\]^$\\/#])")
BRE_UNESCAPE = rf"\g<{GROUP_CHAR}>"
#: The characters that are not literal in a basic regular expression unless escaped.
BRE_SPECIAL: FrozenSet[str] = frozenset(".*[]^$\\")
#: The characters that are not literal in a `sed` replacement.
SED_REPLACEMENT_SPECIAL: FrozenSet[str] = frozenset("&\\")

# --- git ls-files ---------------------------------------------------------------------------------------------------
LS_FILES = ("ls-files", "-z")
GIT_LS_FILES = "git ls-files"
NUL = "\0"
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"

# --- The classes and the structured member (issue #170, design D2, D3) ----------------------------------------------
NAME_LAYOUT = "Layout"
FIELD_ROWS = fx.FIELD_ROWS
FIELD_SOURCE = fx.FIELD_SOURCE
FIELD_TARGET = fx.FIELD_TARGET
FIELD_CLASS = "class"
FIELD_STRUCTURED = "structured"
ATTRIBUTE_FILE_CLASS = "file_class"
ATTRIBUTE_STRUCTURED = "structured"
#: The dataclass fields this change adds (D2, D3), each the name of the class that holds it.
ISSUE_170_FIELDS: Tuple[Tuple[str, str], ...] = (
    (NAME_LAYOUT_ROW, ATTRIBUTE_FILE_CLASS),
    (NAME_LAYOUT, ATTRIBUTE_STRUCTURED),
)
CLASS_MANAGED = "managed"
CLASS_TOLERANT = "tolerant"
KIRO_AGENTS_SOURCE = "clients/kiro/agents/"
KIRO_AGENTS_TARGET = ".kiro/agents/"
#: D2, AC-1.4: the one shipped row that gives a class, as `(source, target)`, and the class it gives. A row that gives
#: none reads as `managed`.
D2_ROW_CLASSES: Mapping[Tuple[str, str], str] = MappingProxyType(
    {(KIRO_AGENTS_SOURCE, KIRO_AGENTS_TARGET): CLASS_TOLERANT}
)
#: D3 "The shipped sources", built from prefixes as `test/test_layout.py` asks of a test's paths (DL-028).
TEMPLATES_PREFIX = "templates/"
ENTRIES_PREFIX = f"{TEMPLATES_PREFIX}framework-entries/"
SETTINGS_TARGET = ".claude/settings.json"
CLAUDE_MD_TARGET = "CLAUDE.md"
GITIGNORE_TARGET = ".gitignore"
#: D3: each structured install path and the release path of its framework entries, in the order D3 names them.
D3_STRUCTURED: Tuple[Tuple[str, str], ...] = (
    (SETTINGS_TARGET, f"{ENTRIES_PREFIX}settings.json.template"),
    (CLAUDE_MD_TARGET, f"{ENTRIES_PREFIX}CLAUDE.md.template"),
    (GITIGNORE_TARGET, f"{ENTRIES_PREFIX}gitignore.template"),
)
#: Issue #169 D12: the operator document of adoption, installed by an exact `shared` row; its release path is built
#: from a prefix as D3's sources are (#170 DL-028), as no tracked file holds it before task 4.6.
ADOPTION_DOCUMENT_NAME = "framework-adoption.md"
ADOPTION_DOCUMENT_SOURCE = f"{TEMPLATES_PREFIX}docs/{ADOPTION_DOCUMENT_NAME}"
ADOPTION_DOCUMENT_TARGET = f"docs/{ADOPTION_DOCUMENT_NAME}"


# --- The rows the layout must hold ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class RowFacts:
    """One layout row as this test compares it: every field design D5 gives a row."""

    source: str
    target: str
    tree: str
    group: Optional[str] = None
    exclude: FrozenSet[str] = frozenset()
    rewrite: Optional[str] = None
    executable: bool = False


#: The glossary's Kiro layout, as design § Testing Strategy "Shipped layout" spells it (D6's `kiro` rows).
KIRO_ROWS: Tuple[RowFacts, ...] = (
    RowFacts(source="clients/kiro/agents/", target=".kiro/agents/", tree=TREE_KIRO),
    RowFacts(source="clients/kiro/prompts/", target=".kiro/prompts/", tree=TREE_KIRO),
    RowFacts(source=HOOKS_SOURCE, target=".kiro/hooks-bin/", tree=TREE_KIRO, exclude=KIRO_HOOKS_EXCLUDE),
    RowFacts(
        source="clients/common/phases/", target=".kiro/specs/_workflow/phases/", tree=TREE_KIRO, rewrite=REWRITE_KIRO
    ),
    RowFacts(source="clients/common/docs/", target=".kiro/docs/", tree=TREE_KIRO, rewrite=REWRITE_KIRO),
)

#: D6's `shared` rows, written out from its table: (source, target, group, executable). Issue #209 (design C2, C6)
#: replaces the row of the bash setup template with the row of the Python setup step.
D6_SHARED: Tuple[Tuple[str, str, Optional[str], bool], ...] = (
    ("src/payload/scripts/run_tests.py", "scripts/run_tests.py", None, False),
    ("src/payload/scripts/suite_semaphore.py", "scripts/suite_semaphore.py", None, False),
    ("src/payload/scripts/run_checks.py", "scripts/run_checks.py", None, False),
    ("src/payload/scripts/ci_outage_mode.py", "scripts/ci_outage_mode.py", None, False),
    ("src/payload/scripts/framework_settings.py", "scripts/framework_settings.py", None, False),
    ("src/payload/scripts/install_mode.py", "scripts/install_mode.py", None, False),
    ("src/payload/scripts/framework_update_check.py", "scripts/framework_update_check.py", None, False),
    ("src/payload/scripts/framework_update_issue.py", "scripts/framework_update_issue.py", None, False),
    ("src/payload/scripts/reap_agent_temp.py", "scripts/reap_agent_temp.py", None, False),
    ("src/payload/scripts/memory_compile.py", "scripts/memory_compile.py", None, False),
    ("src/payload/scripts/framework_install.py", "scripts/framework_install.py", None, False),
    ("src/payload/scripts/framework_installer/", "scripts/framework_installer/", None, False),
    ("src/payload/test/test_reap_agent_temp.py", "test/test_reap_agent_temp.py", None, False),
    ("src/payload/test/test_instruction_corpus_budget.py", "test/test_instruction_corpus_budget.py", None, False),
    ("templates/githooks/", ".githooks/", None, True),
    ("src/payload/scripts/setup_hooks.py", "scripts/setup_hooks.py", None, False),
    ("templates/docs/codebuild-ci-backup-mechanism.md", "docs/codebuild-ci-backup-mechanism.md", None, False),
    (ADOPTION_DOCUMENT_SOURCE, ADOPTION_DOCUMENT_TARGET, None, False),
    ("src/payload/scripts/github_wrapper.py", "scripts/github_wrapper.py", GROUP_GITHUB, False),
    ("src/payload/scripts/github_api/", "scripts/github_api/", GROUP_GITHUB, False),
    ("src/payload/scripts/gitlab_wrapper.py", "scripts/gitlab_wrapper.py", GROUP_GITLAB, False),
    ("src/payload/scripts/gitlab_api/", "scripts/gitlab_api/", GROUP_GITLAB, False),
    ("src/payload/scripts/merge_steward.py", "scripts/merge_steward.py", GROUP_STEWARD, False),
    ("src/payload/test/test_merge_steward.py", "test/test_merge_steward.py", GROUP_STEWARD, False),
    ("src/payload/test/test_wrapper_delivery.py", "test/test_wrapper_delivery.py", GROUP_STEWARD, False),
)
SHARED_ROWS: Tuple[RowFacts, ...] = tuple(
    RowFacts(source=source, target=target, tree=TREE_SHARED, group=group, executable=executable)
    for source, target, group, executable in D6_SHARED
)


# --- Loading --------------------------------------------------------------------------------------------------------


def load_toolchain_manifest(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`scripts/toolchain_manifest.py`, loaded by path; a module of that name from another file is set aside until
    `monkeypatch` is undone, and each name the test reads is asserted defined."""
    assert TOOLCHAIN_FILE.is_file(), f"{TOOLCHAIN_NAME} is not a file: the Claude layout's LAYOUT is missing"
    loaded = sys.modules.get(TOOLCHAIN_MODULE)
    if loaded is not None and Path(str(getattr(loaded, ATTRIBUTE_FILE, ""))).resolve() == TOOLCHAIN_FILE.resolve():
        module = loaded
    else:
        spec = importlib.util.spec_from_file_location(name=TOOLCHAIN_MODULE, location=TOOLCHAIN_FILE)
        assert spec is not None and spec.loader is not None, f"cannot load {TOOLCHAIN_FILE}"
        module = importlib.util.module_from_spec(spec=spec)
        monkeypatch.setitem(dic=sys.modules, name=TOOLCHAIN_MODULE, value=module)
        spec.loader.exec_module(module=module)
    for name in TOOLCHAIN_NAMES:
        assert hasattr(module, name), f"{TOOLCHAIN_NAME} defines no {name}"
    return module


def tracked_files() -> List[str]:
    """Every path `git ls-files` lists in this checkout: the current product tree."""
    completed = fx.run_bounded(argv=[fx.GIT_PROGRAM, *LS_FILES], cwd=ROOT)
    assert completed.returncode == fx.GIT_SUCCESS, f"{GIT_LS_FILES} failed; {fx.outcome(completed=completed)}"
    paths = [path for path in completed.stdout.split(sep=NUL) if path]
    assert paths, f"{GIT_LS_FILES} lists no file in {ROOT}"
    return paths


def parse_shipped(*, layout_module: ModuleType, errors: ModuleType, content: bytes) -> Any:
    """The shipped layout as `parse_layout` reads it; a refusal fails the test on an assertion naming every problem."""
    try:
        return layout_module.parse_layout(content=content)
    except errors.InstallerError as error:
        reasons = DETAIL_SEPARATOR.join(error.details)
        raise AssertionError(f"parse_layout refuses the shipped {fx.LAYOUT_PATH}: {reasons}") from error


# --- Point 1: the Claude layout -------------------------------------------------------------------------------------


def claude_rows(*, toolchain: ModuleType) -> List[RowFacts]:
    """The `.claude/` rows of `LAYOUT`, the `src/hooks/` row excluding `ruff.toml` (design D6)."""
    rows = [
        RowFacts(
            source=source,
            target=target,
            tree=TREE_CLAUDE,
            exclude=CLAUDE_HOOKS_EXCLUDE if source == HOOKS_SOURCE else frozenset(),
        )
        for source, target in toolchain.LAYOUT
        if target.startswith(CLAUDE_TREE_PREFIX)
    ]
    assert any(row.source == HOOKS_SOURCE for row in rows), (
        f"{TOOLCHAIN_NAME} LAYOUT maps no {HOOKS_SOURCE} into {CLAUDE_TREE_PREFIX}, so {RUFF_NAME} is excluded nowhere"
    )
    return rows


# --- Rows compared --------------------------------------------------------------------------------------------------


def facts_of(*, row: Any) -> RowFacts:
    """A parsed `LayoutRow` as this test compares it."""
    return RowFacts(
        source=row.source,
        target=row.target,
        tree=row.tree,
        group=row.group,
        exclude=frozenset(row.exclude),
        rewrite=row.rewrite,
        executable=row.executable,
    )


def rows_of(*, layout: Any, tree: str) -> List[RowFacts]:
    """The layout's rows of `tree`, in the file's order."""
    return [facts_of(row=row) for row in layout.rows if row.tree == tree]


def row_difference(*, what: str, expected: Sequence[RowFacts], actual: Sequence[RowFacts]) -> List[str]:
    """Each expected row the layout lacks and each row of the layout beyond them, a duplicate counted as a row."""
    unmatched = list(actual)
    missing: List[RowFacts] = []
    for row in expected:
        if row in unmatched:
            unmatched.remove(row)  # list.remove takes its value positionally
        else:
            missing.append(row)
    lacking = [f"{what}: the layout lacks {row}" for row in missing]
    beyond = [f"{what}: the layout holds {row}, which is not one of them" for row in unmatched]
    return lacking + beyond


# --- Point 3: the Kiro rewrite --------------------------------------------------------------------------------------


def section_text(*, text: str, heading: str) -> str:
    """The lines of the one section whose heading line starts with `heading`, up to the next `##` or `###` heading."""
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line.startswith(f"{heading}{HEADING_END}")]
    assert len(starts) == 1, f"{SETUP_KIRO_NAME} holds {len(starts)} sections headed {heading}, not one"
    body: List[str] = []
    for line in lines[starts[0] + 1 :]:
        if SECTION_END.match(string=line):
            break
        body.append(line)
    return LINE_FEED.join(body)


def literal_pattern(*, pattern: str) -> str:
    """The text a `sed` basic regular expression matches, asserted to hold no unescaped special character."""
    special = sorted({char for char in BRE_ESCAPE.sub(repl="", string=pattern) if char in BRE_SPECIAL})
    assert not special, f"the sed pattern {pattern!r} of {SETUP_KIRO_NAME} {REWRITE_SECTION} is no literal: {special}"
    return BRE_ESCAPE.sub(repl=BRE_UNESCAPE, string=pattern)


def literal_replacement(*, replacement: str) -> str:
    """A `sed` replacement, asserted to hold neither `&` nor a backslash, so it is the text it inserts."""
    special = sorted({char for char in replacement if char in SED_REPLACEMENT_SPECIAL})
    assert not special, f"the sed replacement {replacement!r} of {SETUP_KIRO_NAME} is no literal: {special}"
    return replacement


def sed_pairs(*, program: str) -> List[Tuple[str, str]]:
    """The `(old, new)` pairs of a `sed` program of `s#old#new#g` commands separated by `;`, in their order."""
    pairs: List[Tuple[str, str]] = []
    for command in program.split(sep=SED_COMMAND_SEPARATOR):
        text = command.strip()
        match = SED_SUBSTITUTION.fullmatch(string=text)
        assert match is not None, f"{text!r} in {SETUP_KIRO_NAME} {REWRITE_SECTION} is no s#old#new#g command"
        pairs.append(
            (
                literal_pattern(pattern=match.group(GROUP_OLD)),
                literal_replacement(replacement=match.group(GROUP_NEW)),
            )
        )
    return pairs


def setup_kiro_rewrite() -> List[Tuple[str, str]]:
    """The one `sed` program of setup-kiro `### 8A.1`, as `(old, new)` pairs in its order (design D6)."""
    section = section_text(text=SETUP_KIRO.read_text(encoding=TEXT_ENCODING), heading=REWRITE_SECTION)
    programs = sorted({match.group(GROUP_PROGRAM) for match in SED_PROGRAM.finditer(string=section)})
    assert len(programs) == 1, f"{SETUP_KIRO_NAME} {REWRITE_SECTION} holds {len(programs)} sed programs: {programs}"
    pairs = sed_pairs(program=programs[0])
    assert pairs, f"the sed program of {SETUP_KIRO_NAME} {REWRITE_SECTION} holds no command"
    return pairs


def rewrite_problems(*, layout: Any) -> List[str]:
    """How the layout's `kiro` rewrite differs from setup-kiro `### 8A.1`'s `sed` program."""
    expected = setup_kiro_rewrite()
    if REWRITE_KIRO not in layout.rewrites:
        return [f"the layout holds no rewrite {REWRITE_KIRO!r}; {SETUP_KIRO_NAME} {REWRITE_SECTION} gives {expected}"]
    actual = [tuple(pair) for pair in layout.rewrites[REWRITE_KIRO]]
    if actual != expected:
        return [f"the rewrite {REWRITE_KIRO!r} is {actual}; {SETUP_KIRO_NAME} {REWRITE_SECTION} gives {expected}"]
    return []


# --- Point 4: the shared targets against LAYOUT ---------------------------------------------------------------------


def install_path_problems(*, layout: Any, toolchain: ModuleType, tracked: Sequence[str]) -> List[str]:
    """Each tracked file a `shared` row installs at a path other than the one `install_path` gives its source."""
    problems: List[str] = []
    for row in (row for row in layout.rows if row.tree == TREE_SHARED):
        for path in tracked:
            target = row.target_of(path=path)
            if target is None:
                continue
            try:
                expected = toolchain.install_path(source=path)
            except toolchain.ManifestError as error:
                problems.append(f"the {TREE_SHARED} row {row.source} installs {path}, unmapped in LAYOUT: {error}")
                continue
            if target != expected:
                problems.append(f"the {TREE_SHARED} row {row.source} installs {path} at {target}; LAYOUT at {expected}")
    return problems


# --- Point 5: every row against git ls-files ------------------------------------------------------------------------


def row_source_problems(*, row: Any, known: FrozenSet[str], mapped: Sequence[str]) -> List[str]:
    """How one row fails to resolve against the tracked files `known`, of which it maps `mapped`."""
    where = f"the {row.tree} row {row.source} -> {row.target}"
    problems: List[str] = []
    if not row.source.endswith(PREFIX_MARK) and row.source not in known:
        problems.append(f"{where}: its source is not a tracked file ({GIT_LS_FILES})")
    if row.source.endswith(PREFIX_MARK) and not mapped:
        problems.append(f"{where}: it maps no tracked file ({GIT_LS_FILES})")
    for name in sorted(row.exclude):
        if f"{row.source}{name}" not in known:
            problems.append(f"{where}: its exclude {name} names no tracked file under it ({GIT_LS_FILES})")
    return problems


def tracked_problems(*, layout: Any, tracked: Sequence[str]) -> List[str]:
    """Each row that does not resolve against `git ls-files`, and each install path two mapped files share."""
    known = frozenset(tracked)
    problems: List[str] = []
    installs: Dict[str, List[str]] = {}
    for row in layout.rows:
        mapped = [path for path in tracked if row.target_of(path=path) is not None]
        problems.extend(row_source_problems(row=row, known=known, mapped=mapped))
        for path in mapped:
            installs.setdefault(row.target_of(path=path), []).append(f"{path} ({row.tree} row {row.source})")
    for target, sources in sorted(installs.items()):
        if len(sources) > 1:
            problems.append(f"{target} is installed from more than one tracked file: {', '.join(sources)}")
    return problems


# --- Point 6: the row classes (issue #170, design D2) ---------------------------------------------------------------


def assert_issue_170_fields(*, layout_module: ModuleType) -> None:
    """The engine's `LayoutRow` has `file_class` and its `Layout` has `structured` (D2, D3), so points 6 and 7 read
    them."""
    for class_name, field_name in ISSUE_170_FIELDS:
        holder = getattr(layout_module, class_name, None)
        assert holder is not None, f"the engine's {LAYOUT_MODULE} module defines no {class_name}"
        names = {field.name for field in dataclasses.fields(class_or_instance=holder)}
        assert field_name in names, f"the engine's {LAYOUT_MODULE}.{class_name} has no field {field_name}"


def class_problems(*, layout: Any, document: Mapping[str, Any]) -> List[str]:
    """AC-1.4, D2: the rows of the file that give a `class` member are exactly `D2_ROW_CLASSES`, and the engine reads
    each row's `file_class` as the class D2 gives it, `managed` for a row that gives none."""
    given = {
        (item[FIELD_SOURCE], item[FIELD_TARGET]): item[FIELD_CLASS]
        for item in document[FIELD_ROWS]
        if FIELD_CLASS in item
    }
    problems: List[str] = []
    if given != dict(D2_ROW_CLASSES):
        problems.append(
            f"the rows that give a {FIELD_CLASS} are {sorted(given.items())}; "
            f"D2 gives one: {sorted(D2_ROW_CLASSES.items())}"
        )
    for row in layout.rows:
        key = (row.source, row.target)
        expected = D2_ROW_CLASSES[key] if key in D2_ROW_CLASSES else CLASS_MANAGED
        if row.file_class != expected:
            problems.append(
                f"the {row.tree} row {row.source} -> {row.target} reads as {FIELD_CLASS} {row.file_class!r}; "
                f"D2 gives it {expected!r}"
            )
    return problems


# --- Point 7: the structured member (issue #170, design D3) ---------------------------------------------------------


def structured_problems(*, layout: Any, tracked: Sequence[str]) -> List[str]:
    """D3: the `structured` member names exactly D3's three install paths, each from D3's source, and each source is a
    tracked file (`git ls-files`)."""
    actual = sorted((item.target, item.source) for item in layout.structured)
    expected = sorted(D3_STRUCTURED)
    problems: List[str] = []
    if actual != expected:
        problems.append(f"the {FIELD_STRUCTURED} member names {actual}; D3 names {expected}")
    known = frozenset(tracked)
    problems.extend(
        f"the {FIELD_STRUCTURED} item {item.target}: its source {item.source} is not a tracked file ({GIT_LS_FILES})"
        for item in layout.structured
        if item.source not in known
    )
    return problems


# --- The test -------------------------------------------------------------------------------------------------------


def test_layout_matches_setup_prompts() -> None:
    """AC-1.1, D6: the shipped `layout.json` installs the Claude layout, the Kiro layout and the shared files the setup
    prompts install, with setup-kiro's rewrite, and every row resolves against the current product tree. Issue #170
    AC-1.4, D2, D3: the Kiro agents row alone gives a class, `tolerant`, and the `structured` member names D3's three
    install paths from tracked sources."""
    with pytest.MonkeyPatch.context() as patch:
        assert LAYOUT_FILE.is_file(), LAYOUT_MISSING
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=LAYOUT_NAMES)
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        content = LAYOUT_FILE.read_bytes()
        layout = parse_shipped(layout_module=layout_module, errors=errors, content=content)
        document = json.loads(s=content)
        assert_issue_170_fields(layout_module=layout_module)
        toolchain = load_toolchain_manifest(monkeypatch=patch)
        fx.assert_git_on_path()
        tracked = tracked_files()
        problems = [
            *row_difference(
                what=f"the {TREE_CLAUDE} rows against {TOOLCHAIN_NAME} LAYOUT's {CLAUDE_TREE_PREFIX} rows",
                expected=claude_rows(toolchain=toolchain),
                actual=rows_of(layout=layout, tree=TREE_CLAUDE),
            ),
            *row_difference(
                what=f"the {TREE_KIRO} rows against the glossary's Kiro layout",
                expected=KIRO_ROWS,
                actual=rows_of(layout=layout, tree=TREE_KIRO),
            ),
            *rewrite_problems(layout=layout),
            *row_difference(
                what=f"the {TREE_SHARED} rows against D6's",
                expected=SHARED_ROWS,
                actual=rows_of(layout=layout, tree=TREE_SHARED),
            ),
            *install_path_problems(layout=layout, toolchain=toolchain, tracked=tracked),
            *tracked_problems(layout=layout, tracked=tracked),
            *class_problems(layout=layout, document=document),
            *structured_problems(layout=layout, tracked=tracked),
        ]
    assert not problems, f"the shipped {fx.LAYOUT_PATH} does not match the setup prompts:\n" + LINE_FEED.join(problems)
