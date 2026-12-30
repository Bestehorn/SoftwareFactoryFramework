"""Tests of the installer engine's layout reader, ``framework_installer.layout`` (issue #168, ``tasks.md`` task 2.3;
AC-1.1, AC-1.2; design D5, D6).

Loading: as in ``test_framework_installer_git.py``, the shared ``framework_installer_fixtures.py`` is loaded by path at
import, and the engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function (the
``tasks.md`` preamble). A missing engine module therefore fails each test on that assertion, and each name a test reads
is asserted defined before it is read. The module is pure (design § Components): no test here starts git.

What the tests read of ``framework_installer.layout`` (design § Components names the symbols; the signatures are these):

* ``LAYOUT_FORMAT``: the one ``format`` the engine knows, the fixture layout's ``1``.
* ``parse_layout(*, content)``: the ``Layout`` that the bytes of a ``layout.json`` blob describe. A layout D5 does not
  allow raises an ``errors.InstallerError`` (any class of the engine's hierarchy).
* ``Layout``: ``rows``, the ``LayoutRow`` of each row of the file, and ``rewrites``, a mapping of each rewrite name to
  its ``(old, new)`` string pairs in the file's order.
* ``LayoutRow``: ``source``, ``target``, ``tree``, ``group`` (None when absent), ``exclude`` (a collection of names
  relative to the prefix, empty when absent), ``rewrite`` (None when absent), ``executable`` (False when absent), and
  ``target_of(*, path)``: the install path the row maps the release path ``path`` to, None when it does not map it.
* ``apply_rewrite(*, content, replacements)``: ``content`` (bytes) with one ``Layout.rewrites`` value applied.

Rows:

* ``test_parse_reads_every_row_kind`` (AC-1.1, D5): the fixture layout's exact, prefix, ``exclude``, ``group``,
  ``rewrite`` and ``executable`` rows and its ``kiro`` rewrite come back field for field.
* ``test_parse_refuses_invalid_layouts`` (AC-1.1, AC-1.2, D5): a layout that differs from the fixture's in one point is
  refused: an unknown ``format``, a ``claude`` target outside ``.claude/``, a ``kiro`` target outside ``.kiro/``, a
  ``shared`` target under either, and two rows that map one install path. AC-1.2 rests on the tree rule: no row of one
  tree, and no shared row, can write under the other tree. Two prefix rows into one directory, as D6 maps
  ``clients/claude/docs/`` and ``clients/common/docs/`` to ``.claude/docs/``, are accepted, and so is the fixture.
* ``test_prefix_row_maps_its_blobs`` (AC-1.1, D5): over every path of each fixture release, the rows map exactly the
  fixture's literal install paths (``INSTALLED``) from their sources (``INSTALL_SOURCES``), each from one row. A prefix
  row maps every blob under it at any depth except its ``exclude`` names; an exact row maps only its source.
* ``test_rewrite_is_successive_replace`` (AC-1.1, D6): Hypothesis over contents built from the rewrite's own strings,
  CR LF and non-UTF-8 bytes: ``apply_rewrite`` with the parsed ``kiro`` list equals that list's pairs applied as
  successive ``bytes.replace`` calls in its order, and turns the fixture's Kiro source into its literal installed bytes.

Ownership classes and the structured member (issue #170, ``tasks.md`` task 1.1; AC-1.2, UB-3; design D1, D2, D3 "The
member"). What these tests read besides the names above:

* ``framework_installer.ownership`` (new): ``CLASS_MANAGED``, ``CLASS_MERGED``, ``CLASS_STRUCTURED``, ``CLASS_SEEDED``,
  ``CLASS_PROJECT``, ``CLASS_TOLERANT``, ``CLASSES`` (the six) and ``ROW_CLASSES`` (the four a row may give).
* ``layout.FIELD_CLASS`` (``class``), ``layout.FIELD_STRUCTURED`` (``structured``), ``LayoutRow.file_class`` (default
  ``managed``), ``StructuredRow(target=..., source=...)`` and ``Layout.structured``, a tuple in the file's order.
* ``errors.ReleaseError``: the one error ``parse_layout`` raises for a layout's collected problems (D2, D3).

* ``test_row_class_is_read`` (AC-1.2, D1, D2): the class names are the design's literals; each row class, on a prefix
  row and an exact row, is that row's ``file_class`` while every other row is ``managed``; ``project``, ``structured``
  and an unknown value are each refused with a ``ReleaseError`` that names it, and all three at once in one.
* ``test_structured_member_is_read`` (AC-1.2, D3): the three targets come back as literal ``StructuredRow`` objects; an
  unknown target, a target twice, a row that maps a structured target and a member that is not a list are each refused
  with a ``ReleaseError`` that names the breach, and the item breaches at once in one.
* ``test_layout_without_new_members_reads_as_today`` (UB-3, D2, D3): the #168 fixture layout gives every row
  ``managed``, no ``structured`` item and today's fields, and a ``LayoutRow`` built as today is ``managed``.
* ``test_structured_item_not_an_object_is_refused`` (AC-1.2, D3 "Reading"; verify-01 F-6, mutant Y1): a ``structured``
  item that is a list, a string or null is refused with a ``ReleaseError`` naming it ``not an object``.
* ``test_prefix_row_onto_a_structured_target_is_refused`` (AC-1.2, D3, DL-029; verify-01 F-6, mutant Y2): a prefix row
  whose target directory holds ``.claude/settings.json`` is refused naming the row and the target; the same row with
  ``settings.json`` in its ``exclude``, or with no ``structured`` member, is accepted.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_layout.py`` (no git, no network).
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Set, Tuple, Type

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

# --- The engine's names (design § Components) -----------------------------------------------------------------------
LAYOUT_MODULE = "layout"
ERRORS_MODULE = "errors"
NAME_LAYOUT_FORMAT = "LAYOUT_FORMAT"
NAME_LAYOUT_ROW = "LayoutRow"
NAME_LAYOUT = "Layout"
NAME_PARSE_LAYOUT = "parse_layout"
NAME_APPLY_REWRITE = "apply_rewrite"
NAME_INSTALLER_ERROR = "InstallerError"
LAYOUT_NAMES = (NAME_LAYOUT_FORMAT, NAME_LAYOUT_ROW, NAME_LAYOUT, NAME_PARSE_LAYOUT, NAME_APPLY_REWRITE)
METHOD_TARGET_OF = "target_of"

# --- One parse's outcome --------------------------------------------------------------------------------------------
REFUSED = "refused"
ACCEPTED = "accepted"
RAISED = "raised {name}: {error}"

# --- The row kinds of D5 the fixture layout must hold ---------------------------------------------------------------
KIND_EXACT = "exact"
KIND_PREFIX = "prefix"
PREFIX_MARK = "/"
ROW_KINDS: FrozenSet[str] = frozenset(
    {KIND_EXACT, KIND_PREFIX, fx.FIELD_EXCLUDE, fx.FIELD_GROUP, fx.FIELD_REWRITE, fx.FIELD_EXECUTABLE}
)

# --- Layouts D5 refuses, and the ones it allows ---------------------------------------------------------------------
UNKNOWN_FORMAT = 2
ZERO_FORMAT = 0
FORMAT_AS_TEXT = "1"
#: Targets outside a tree although their text starts with the tree's directory name.
CLAUDE_LOOKALIKE_TARGET = ".claude-rules/"
KIRO_LOOKALIKE_TARGET = ".kiro-agents/"
#: A `claude` target in the other tree and one in neither, a `kiro` target likewise, a `shared` target in each tree.
CLAUDE_TARGET_IN_KIRO = ".kiro/rules/"
CLAUDE_TARGET_SHARED = "rules/"
KIRO_TARGET_IN_CLAUDE = ".claude/agents/"
KIRO_TARGET_SHARED = "agents/"
SHARED_TARGET_IN_CLAUDE = ".claude/tool.py"
SHARED_TARGET_IN_KIRO = ".kiro/githooks/"
#: D6 maps two prefixes into `.claude/docs/`: two prefix rows may share a target directory.
D6_CLAUDE_DOCS_ROWS: Tuple[Dict[str, Any], ...] = (
    {fx.FIELD_SOURCE: "clients/claude/docs/", fx.FIELD_TARGET: ".claude/docs/", fx.FIELD_TREE: fx.TREE_CLAUDE},
    {fx.FIELD_SOURCE: "clients/common/docs/", fx.FIELD_TARGET: ".claude/docs/", fx.FIELD_TREE: fx.TREE_CLAUDE},
)
#: A second exact row onto the fixture's `scripts/tool.py`.
SECOND_ROW_ONTO_TOOL: Dict[str, Any] = {
    fx.FIELD_SOURCE: fx.UNMAPPED_SOURCE,
    fx.FIELD_TARGET: fx.TOOL_TARGET,
    fx.FIELD_TREE: fx.TREE_SHARED,
}

# --- What single rows map (D5) --------------------------------------------------------------------------------------
#: Release paths and the install path the fixture's `src/hooks/` row (exclude `ruff.toml`) maps each to.
HOOKS_PROBES: Tuple[Tuple[str, Optional[str]], ...] = (
    (fx.HOOKS_SOURCE, fx.HOOKS_TARGET),
    (fx.UTIL_SOURCE, fx.UTIL_TARGET),
    (f"{fx.HOOKS_PREFIX}a/b/c/deep.py", f"{fx.CLAUDE_HOOKS_TARGET}a/b/c/deep.py"),
    (fx.RUFF_SOURCE, None),
    (fx.HOOKS_PREFIX.rstrip(PREFIX_MARK), None),
    ("src/hooksmith/a.py", None),
    (f"lib/{fx.HOOKS_PREFIX}a.py", None),
)
#: Release paths and the install path the fixture's exact `tool.py` row maps each to.
TOOL_PROBES: Tuple[Tuple[str, Optional[str]], ...] = (
    (fx.TOOL_SOURCE, fx.TOOL_TARGET),
    (f"{fx.TOOL_SOURCE}c", None),
    (fx.GITHUB_TOOL_SOURCE, None),
)

# --- The rewrite (D6) -----------------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
PROPERTY_EXAMPLES = 200
FRAGMENT_MAX_SIZE = 6
FRAGMENTS_MAX_COUNT = 16
#: The rewrite's own strings, pieces of them, CR LF, a space and bytes that are not UTF-8.
REWRITE_FRAGMENTS: Tuple[bytes, ...] = (
    *(text.encode(encoding=TEXT_ENCODING) for pair in fx.KIRO_REWRITE for text in pair),
    b".claude",
    b"/",
    b"rules/",
    b"hooks/",
    b".kiro",
    b"\r\n",
    b" ",
    b"\xff\xfe",
)
REWRITE_CONTENTS = st.lists(
    elements=st.one_of(st.sampled_from(REWRITE_FRAGMENTS), st.binary(max_size=FRAGMENT_MAX_SIZE)),
    max_size=FRAGMENTS_MAX_COUNT,
).map(pack=b"".join)
#: Each pair more than once, in an order the rewrite's is not, with CR LF and a non-UTF-8 byte.
ORDER_EXAMPLE = b".claude/c .claude/hooks/b.py .claude/rules/a.md .claude/rules/d.md\r\n.claude/hooks/\xff"

# --- The ownership classes (issue #170, design D1, D2) --------------------------------------------------------------
OWNERSHIP_MODULE = "ownership"
NAME_CLASSES = "CLASSES"
NAME_ROW_CLASSES = "ROW_CLASSES"
NAME_FIELD_CLASS = "FIELD_CLASS"
NAME_FIELD_STRUCTURED = "FIELD_STRUCTURED"
NAME_STRUCTURED_ROW = "StructuredRow"
NAME_RELEASE_ERROR = "ReleaseError"
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
CLASS_STRUCTURED = "structured"
CLASS_SEEDED = "seeded"
CLASS_PROJECT = "project"
CLASS_TOLERANT = "tolerant"
#: Each class name `ownership` defines and its literal value (D1).
OWNERSHIP_CLASS_NAMES: Mapping[str, str] = MappingProxyType(
    {
        "CLASS_MANAGED": CLASS_MANAGED,
        "CLASS_MERGED": CLASS_MERGED,
        "CLASS_STRUCTURED": CLASS_STRUCTURED,
        "CLASS_SEEDED": CLASS_SEEDED,
        "CLASS_PROJECT": CLASS_PROJECT,
        "CLASS_TOLERANT": CLASS_TOLERANT,
    }
)
ALL_CLASSES: Tuple[str, ...] = tuple(OWNERSHIP_CLASS_NAMES.values())
#: The classes a layout row may give (D2); a row without the member gives `managed`.
ROW_CLASSES: Tuple[str, ...] = (CLASS_MANAGED, CLASS_MERGED, CLASS_SEEDED, CLASS_TOLERANT)
#: A value that is no class at all.
UNKNOWN_CLASS = "replaced"
#: The values D2 refuses on a row: `project` (recorded by `own` alone), `structured` (D3's) and an unknown one.
REFUSED_ROW_CLASSES: Tuple[str, ...] = (CLASS_PROJECT, CLASS_STRUCTURED, UNKNOWN_CLASS)
#: The rows a class is given on: the Kiro agents prefix row (as D2 classes it) and an exact row.
CLASSED_SOURCES: Tuple[str, ...] = (fx.AGENTS_PREFIX, fx.TOOL_SOURCE)
#: The rows the collected refusal gives one refused class each, in `REFUSED_ROW_CLASSES`' order.
REFUSED_CLASS_SOURCES: Tuple[str, ...] = (fx.AGENTS_PREFIX, fx.TOOL_SOURCE, fx.RULES_PREFIX)
#: The layout members and the dataclass fields this change adds (D2, D3).
FIELD_CLASS = "class"
FIELD_STRUCTURED = "structured"
ATTRIBUTE_FILE_CLASS = "file_class"
ATTRIBUTE_STRUCTURED = "structured"

# --- The structured member (issue #170, design D3 "The member") -----------------------------------------------------
SETTINGS_TARGET = ".claude/settings.json"
CLAUDE_MD_TARGET = "CLAUDE.md"
#: Built from prefixes: task 2.7 writes `framework-entries/`, and `ROW_ONTO_SETTINGS`' source is invented row data.
TEMPLATES_PREFIX = "templates/"
CLAUDE_CLIENT_PREFIX = "clients/claude/"
ENTRIES_PREFIX = f"{TEMPLATES_PREFIX}framework-entries/"
SETTINGS_SOURCE = f"{ENTRIES_PREFIX}settings.json.template"
CLAUDE_MD_SOURCE = f"{ENTRIES_PREFIX}CLAUDE.md.template"
GITIGNORE_SOURCE = f"{ENTRIES_PREFIX}gitignore.template"
#: D3's three `(target, source)` items, in the order D3 names the targets.
STRUCTURED_PAIRS: Tuple[Tuple[str, str], ...] = (
    (SETTINGS_TARGET, SETTINGS_SOURCE),
    (CLAUDE_MD_TARGET, CLAUDE_MD_SOURCE),
    (fx.GITIGNORE, GITIGNORE_SOURCE),
)
#: A target that is none of D3's three, from a source whose path does not hold the target's text.
UNKNOWN_STRUCTURED_TARGET = ".claude/settings.local.json"
UNKNOWN_STRUCTURED_PAIR: Tuple[str, str] = (UNKNOWN_STRUCTURED_TARGET, f"{ENTRIES_PREFIX}local.template")
#: A second item for `.gitignore`, from a source whose path does not hold the target's text.
SECOND_GITIGNORE_PAIR: Tuple[str, str] = (fx.GITIGNORE, f"{ENTRIES_PREFIX}second-ignore.template")
#: An exact row onto the structured target `.claude/settings.json`, from a source that does not hold its text.
ROW_ONTO_SETTINGS: Dict[str, Any] = {
    fx.FIELD_SOURCE: f"{CLAUDE_CLIENT_PREFIX}settings.json",
    fx.FIELD_TARGET: SETTINGS_TARGET,
    fx.FIELD_TREE: fx.TREE_CLAUDE,
}
NOT_NAMED = "the message {message!r} does not name {name!r}"

# --- verify-01 F-6: a structured item that is not an object, a prefix row onto a structured target (D3, DL-029) ----
#: Items of the `structured` member that are not objects, by case: a `[target, source]` list, a bare target and null.
NON_OBJECT_ITEMS: Tuple[Tuple[str, Any], ...] = (
    ("item-a-list", [SETTINGS_TARGET, SETTINGS_SOURCE]),
    ("item-a-string", SETTINGS_TARGET),
    ("item-null", None),
)
#: What the refusal of a `structured` member whose first item is not an object names (design D3 "The member").
FIRST_ITEM_NOT_AN_OBJECT = f"{FIELD_STRUCTURED} item 0 is not an object"
#: A prefix row onto the whole `.claude/` directory, from `CLAUDE_CLIENT_PREFIX` (invented row data): it maps that
#: prefix's `settings.json` to the structured target `.claude/settings.json`, which D3's member names (DL-029).
CLAUDE_TREE_TARGET = ".claude/"
SETTINGS_NAME = "settings.json"
PREFIX_ROW_ONTO_CLAUDE: Dict[str, Any] = {
    fx.FIELD_SOURCE: CLAUDE_CLIENT_PREFIX,
    fx.FIELD_TARGET: CLAUDE_TREE_TARGET,
    fx.FIELD_TREE: fx.TREE_CLAUDE,
}
#: The same row with `settings.json` in its `exclude`: it maps no structured target.
PREFIX_ROW_EXCLUDING_SETTINGS: Dict[str, Any] = {**PREFIX_ROW_ONTO_CLAUDE, fx.FIELD_EXCLUDE: [SETTINGS_NAME]}


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def expected_fields(*, row: Mapping[str, Any]) -> Tuple[Any, ...]:
    """A fixture row's fields in `parsed_fields`' order, each optional field at its documented default."""
    return (
        row[fx.FIELD_SOURCE],
        row[fx.FIELD_TARGET],
        row[fx.FIELD_TREE],
        row.get(fx.FIELD_GROUP),
        frozenset(row.get(fx.FIELD_EXCLUDE, ())),
        row.get(fx.FIELD_REWRITE),
        bool(row.get(fx.FIELD_EXECUTABLE, False)),
    )


def parsed_fields(*, row: Any) -> Tuple[Any, ...]:
    """A `LayoutRow`'s fields."""
    return (row.source, row.target, row.tree, row.group, frozenset(row.exclude), row.rewrite, row.executable)


def row_kinds(*, rows: Sequence[Mapping[str, Any]]) -> FrozenSet[str]:
    """The D5 row kinds among `rows`: exact or prefix by the source, and each optional field present."""
    kinds: Set[str] = set()
    for row in rows:
        kinds.add(KIND_PREFIX if row[fx.FIELD_SOURCE].endswith(PREFIX_MARK) else KIND_EXACT)
        kinds.update(field for field in (fx.FIELD_EXCLUDE, fx.FIELD_GROUP, fx.FIELD_REWRITE) if field in row)
        if row.get(fx.FIELD_EXECUTABLE) is True:
            kinds.add(fx.FIELD_EXECUTABLE)
    return frozenset(kinds)


def with_format(*, value: object) -> Dict[str, Any]:
    """The fixture layout with `format` set to `value`."""
    layout: Dict[str, Any] = fx.fixture_layout()
    layout[fx.FIELD_FORMAT] = value
    return layout


def without_format() -> Dict[str, Any]:
    """The fixture layout with no `format` member."""
    layout: Dict[str, Any] = fx.fixture_layout()
    del layout[fx.FIELD_FORMAT]
    return layout


def with_target(*, source: str, target: str) -> Dict[str, Any]:
    """The fixture layout with the target of its one row of `source` set to `target`."""
    layout: Dict[str, Any] = fx.fixture_layout()
    rows = [row for row in layout[fx.FIELD_ROWS] if row[fx.FIELD_SOURCE] == source]
    assert len(rows) == 1, f"the fixture layout has {len(rows)} rows of {source}, not one"
    rows[0][fx.FIELD_TARGET] = target
    return layout


def with_rows(*, rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """The fixture layout with `rows` added after its own."""
    layout: Dict[str, Any] = fx.fixture_layout()
    layout[fx.FIELD_ROWS].extend(dict(row) for row in rows)
    return layout


def refused_layouts() -> Tuple[Tuple[str, Dict[str, Any]], ...]:
    """Each layout D5 does not allow, by case: the fixture layout changed in one point."""
    return (
        ("unknown-format", with_format(value=UNKNOWN_FORMAT)),
        ("format-zero", with_format(value=ZERO_FORMAT)),
        ("format-as-text", with_format(value=FORMAT_AS_TEXT)),
        ("no-format", without_format()),
        ("claude-target-in-kiro", with_target(source=fx.RULES_PREFIX, target=CLAUDE_TARGET_IN_KIRO)),
        ("claude-target-in-no-tree", with_target(source=fx.RULES_PREFIX, target=CLAUDE_TARGET_SHARED)),
        ("claude-target-beside-claude", with_target(source=fx.RULES_PREFIX, target=CLAUDE_LOOKALIKE_TARGET)),
        ("kiro-target-in-claude", with_target(source=fx.AGENTS_PREFIX, target=KIRO_TARGET_IN_CLAUDE)),
        ("kiro-target-in-no-tree", with_target(source=fx.AGENTS_PREFIX, target=KIRO_TARGET_SHARED)),
        ("kiro-target-beside-kiro", with_target(source=fx.AGENTS_PREFIX, target=KIRO_LOOKALIKE_TARGET)),
        ("shared-exact-target-in-claude", with_target(source=fx.TOOL_SOURCE, target=SHARED_TARGET_IN_CLAUDE)),
        ("shared-prefix-target-in-kiro", with_target(source=fx.GITHOOKS_PREFIX, target=SHARED_TARGET_IN_KIRO)),
        ("two-exact-rows-one-target", with_rows(rows=(SECOND_ROW_ONTO_TOOL,))),
        ("group-row-onto-a-shared-target", with_target(source=fx.GITHUB_TOOL_SOURCE, target=fx.TOOL_TARGET)),
    )


def allowed_layouts() -> Tuple[Tuple[str, Dict[str, Any]], ...]:
    """Layouts D5 and D6 allow, by case."""
    return (
        ("the-fixture-layout", fx.fixture_layout()),
        ("two-prefix-rows-into-one-directory", with_rows(rows=D6_CLAUDE_DOCS_ROWS)),
    )


def parse_outcome(*, layout_module: ModuleType, refused: Type[BaseException], layout: Mapping[str, Any]) -> str:
    """`REFUSED` when `parse_layout` refuses `layout` with `refused`, `ACCEPTED` when it parses it, else what it
    raised."""
    try:
        layout_module.parse_layout(content=fx.layout_bytes(layout=layout))
    except refused:
        return REFUSED
    except Exception as error:
        return RAISED.format(name=type(error).__name__, error=error)
    return ACCEPTED


def only_row(*, rows: Sequence[Any], source: str) -> Any:
    """The one parsed row whose source is `source`."""
    found = [row for row in rows if row.source == source]
    assert len(found) == 1, f"the parsed layout has {len(found)} rows of {source}, not one"
    return found[0]


def mapped_targets(*, rows: Sequence[Any], paths: Sequence[str]) -> Dict[str, List[str]]:
    """Each install path that one of `rows` maps one of `paths` to, with every (row, path) mapping there."""
    found: Dict[str, List[str]] = {}
    for row in rows:
        for path in paths:
            target = row.target_of(path=path)
            if target is not None:
                found.setdefault(target, []).append(path)
    return found


def expected_targets(*, tag: str) -> Dict[str, List[str]]:
    """The fixture's literal for `tag`: each install path of every part, with its one source."""
    return {target: [fx.INSTALL_SOURCES[target]] for part in fx.INSTALLED[tag].values() for target in part}


def successive_replace(*, content: bytes) -> bytes:
    """D6's oracle: the fixture's `kiro` pairs as successive `bytes.replace` calls over the whole content, in order."""
    result = content
    for old, new in fx.KIRO_REWRITE:
        result = result.replace(old.encode(encoding=TEXT_ENCODING), new.encode(encoding=TEXT_ENCODING))
    return result


def field_names(*, cls: Any) -> FrozenSet[str]:
    """The names of the dataclass `cls`'s fields."""
    return frozenset(field.name for field in dataclasses.fields(class_or_instance=cls))


def with_classes(*, classes: Mapping[str, Any]) -> Dict[str, Any]:
    """The fixture layout with the row of each source in `classes` given that value as its `class` member."""
    layout: Dict[str, Any] = fx.fixture_layout()
    sources = {row[fx.FIELD_SOURCE] for row in layout[fx.FIELD_ROWS]}
    assert set(classes) <= sources, f"the fixture layout has no rows of {sorted(set(classes) - sources)}"
    for row in layout[fx.FIELD_ROWS]:
        if row[fx.FIELD_SOURCE] in classes:
            row[FIELD_CLASS] = classes[row[fx.FIELD_SOURCE]]
    return layout


def classes_by_source(*, rows: Sequence[Any]) -> Dict[str, str]:
    """Each parsed row's source and its `file_class`."""
    return {row.source: row.file_class for row in rows}


def read_classes(*, layout_module: ModuleType, value: str) -> Dict[str, str]:
    """Each row's `file_class` as `parse_layout` reads the fixture layout with `value` on `CLASSED_SOURCES`' rows."""
    layout = with_classes(classes={source: value for source in CLASSED_SOURCES})
    return classes_by_source(rows=layout_module.parse_layout(content=fx.layout_bytes(layout=layout)).rows)


def expected_classes(*, value: str) -> Dict[str, str]:
    """D2's oracle for `with_classes` over `CLASSED_SOURCES`: `value` on those rows, `managed` on every other."""
    return {
        row[fx.FIELD_SOURCE]: value if row[fx.FIELD_SOURCE] in CLASSED_SOURCES else CLASS_MANAGED
        for row in fx.fixture_layout()[fx.FIELD_ROWS]
    }


def refused_class_layouts() -> Tuple[Tuple[str, Dict[str, Any], Tuple[str, ...]], ...]:
    """Each layout whose row class D2 refuses, by case, with the values its one `ReleaseError` must name."""
    alone = tuple(
        (f"class-{value}", with_classes(classes={fx.AGENTS_PREFIX: value}), (value,)) for value in REFUSED_ROW_CLASSES
    )
    pairs = zip(REFUSED_CLASS_SOURCES, REFUSED_ROW_CLASSES)
    together = with_classes(classes={source: value for source, value in pairs})
    return (*alone, ("each-refused-class-on-its-own-row", together, REFUSED_ROW_CLASSES))


def structured_items(*, pairs: Sequence[Tuple[str, str]]) -> List[Dict[str, str]]:
    """The `structured` member's items for `(target, source)` pairs, in their order."""
    return [{fx.FIELD_TARGET: target, fx.FIELD_SOURCE: source} for target, source in pairs]


def with_structured(*, member: Any, rows: Sequence[Mapping[str, Any]] = ()) -> Dict[str, Any]:
    """The fixture layout with `rows` added after its own and `member` as its `structured` member."""
    layout = with_rows(rows=rows)
    layout[FIELD_STRUCTURED] = member
    return layout


def refused_structured_layouts() -> Tuple[Tuple[str, Dict[str, Any], Tuple[str, ...]], ...]:
    """Each layout whose `structured` member D3 refuses, by case, with what its one `ReleaseError` must name."""
    return (
        (
            "unknown-target",
            with_structured(member=structured_items(pairs=(*STRUCTURED_PAIRS, UNKNOWN_STRUCTURED_PAIR))),
            (UNKNOWN_STRUCTURED_TARGET,),
        ),
        (
            "target-twice",
            with_structured(member=structured_items(pairs=(*STRUCTURED_PAIRS, SECOND_GITIGNORE_PAIR))),
            (fx.GITIGNORE,),
        ),
        (
            "row-maps-a-structured-target",
            with_structured(member=structured_items(pairs=STRUCTURED_PAIRS), rows=(ROW_ONTO_SETTINGS,)),
            (SETTINGS_TARGET,),
        ),
        (
            "member-not-a-list",
            with_structured(member={target: source for target, source in STRUCTURED_PAIRS}),
            (FIELD_STRUCTURED,),
        ),
        (
            "every-item-breach-at-once",
            with_structured(
                member=structured_items(pairs=(*STRUCTURED_PAIRS, UNKNOWN_STRUCTURED_PAIR, SECOND_GITIGNORE_PAIR)),
                rows=(ROW_ONTO_SETTINGS,),
            ),
            (UNKNOWN_STRUCTURED_TARGET, fx.GITIGNORE, SETTINGS_TARGET),
        ),
    )


def refusal_failures(
    *, layout_module: ModuleType, refused: Type[BaseException], layout: Mapping[str, Any], names: Sequence[str]
) -> List[str]:
    """What is wrong with `parse_layout`'s answer to `layout`: nothing when it raises `refused` with a message that
    names each of `names`."""
    try:
        layout_module.parse_layout(content=fx.layout_bytes(layout=layout))
    except refused as error:
        message = str(error)
        return [NOT_NAMED.format(message=message, name=name) for name in names if name not in message]
    except Exception as error:
        return [RAISED.format(name=type(error).__name__, error=error)]
    return [ACCEPTED]


# --- D5: reading the layout -----------------------------------------------------------------------------------------


def test_parse_reads_every_row_kind() -> None:
    """AC-1.1, design D5: `parse_layout` reads the fixture layout's `format`, its `kiro` rewrite and each of its rows,
    one of every kind, field for field."""
    fixture_rows = fx.fixture_layout()[fx.FIELD_ROWS]
    assert row_kinds(rows=fixture_rows) == ROW_KINDS, "the fixture layout lacks a row kind of design D5"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=LAYOUT_NAMES)
        layout = layout_module.parse_layout(content=fx.FIXTURE_LAYOUT_BYTES)
        known_format = layout_module.LAYOUT_FORMAT
        layout_class = layout_module.Layout
        row_class = layout_module.LayoutRow
    assert known_format == fx.LAYOUT_FORMAT_VALUE, f"LAYOUT_FORMAT is {known_format!r}"
    assert isinstance(layout, layout_class), f"parse_layout returned {type(layout).__name__}, not a Layout"
    rows = list(layout.rows)
    strays = [type(row).__name__ for row in rows if not isinstance(row, row_class)]
    assert strays == [], f"Layout.rows holds {strays}, not LayoutRow objects"
    parsed = sorted((parsed_fields(row=row) for row in rows), key=repr)
    expected = sorted((expected_fields(row=row) for row in fixture_rows), key=repr)
    assert parsed == expected, f"parse_layout read the rows {parsed}, not the fixture's {expected}"
    rewrites = {name: [tuple(pair) for pair in pairs] for name, pairs in layout.rewrites.items()}
    assert rewrites == {fx.REWRITE_KIRO: list(fx.KIRO_REWRITE)}, f"parse_layout read the rewrites {rewrites}"


# --- D5: the layouts the engine refuses -----------------------------------------------------------------------------


def test_parse_refuses_invalid_layouts() -> None:
    """AC-1.1, AC-1.2, design D5: an unknown format, a tree's target outside its tree, a shared target in a tree and two
    rows onto one install path are each refused with an `InstallerError`; the fixture layout and D6's two prefix rows
    into `.claude/docs/` are not."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_PARSE_LAYOUT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        refusals = {
            case: parse_outcome(layout_module=layout_module, refused=errors.InstallerError, layout=layout)
            for case, layout in refused_layouts()
        }
        allowances = {
            case: parse_outcome(layout_module=layout_module, refused=errors.InstallerError, layout=layout)
            for case, layout in allowed_layouts()
        }
    not_refused = {case: outcome for case, outcome in refusals.items() if outcome != REFUSED}
    assert not_refused == {}, f"parse_layout did not refuse these layouts with an InstallerError (D5): {not_refused}"
    not_accepted = {case: outcome for case, outcome in allowances.items() if outcome != ACCEPTED}
    assert not_accepted == {}, f"parse_layout did not accept these layouts (D5, D6): {not_accepted}"


# --- D5: what the rows map ------------------------------------------------------------------------------------------


def test_prefix_row_maps_its_blobs() -> None:
    """AC-1.1, design D5: over every path of each fixture release, the rows map exactly the fixture's literal install
    paths, each from its one source; a prefix row maps every blob under it except its `exclude` names, and an exact
    row only its own source."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_LAYOUT_ROW, NAME_PARSE_LAYOUT))
        method = getattr(layout_module.LayoutRow, METHOD_TARGET_OF, None)
        assert callable(method), f"LayoutRow defines no method {METHOD_TARGET_OF} (design D5)"
        rows = list(layout_module.parse_layout(content=fx.FIXTURE_LAYOUT_BYTES).rows)
        mapped = {
            release.tag: mapped_targets(rows=rows, paths=sorted(release.files)) for release in fx.FIXTURE_RELEASES
        }
        hooks_row = only_row(rows=rows, source=fx.HOOKS_PREFIX)
        tool_row = only_row(rows=rows, source=fx.TOOL_SOURCE)
        hooks_answers = tuple((path, hooks_row.target_of(path=path)) for path, _ in HOOKS_PROBES)
        tool_answers = tuple((path, tool_row.target_of(path=path)) for path, _ in TOOL_PROBES)
    for release in fx.FIXTURE_RELEASES:
        expected = expected_targets(tag=release.tag)
        assert mapped[release.tag] == expected, f"at {release.tag} the rows map {mapped[release.tag]}, not {expected}"
    assert hooks_answers == HOOKS_PROBES, f"the {fx.HOOKS_PREFIX} row, exclude {fx.RUFF_NAME}, maps {hooks_answers}"
    assert tool_answers == TOOL_PROBES, f"the exact {fx.TOOL_SOURCE} row maps {tool_answers}"


# --- D6: the rewrite ------------------------------------------------------------------------------------------------


def test_rewrite_is_successive_replace() -> None:
    """AC-1.1, design D6: `apply_rewrite` with the parsed `kiro` list is that list's pairs applied as successive
    `bytes.replace` calls over the whole content, in its order, and gives the fixture's Kiro bytes."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_PARSE_LAYOUT, NAME_APPLY_REWRITE))
        replacements = layout_module.parse_layout(content=fx.FIXTURE_LAYOUT_BYTES).rewrites[fx.REWRITE_KIRO]

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(content=REWRITE_CONTENTS)
        @hypothesis.example(content=ORDER_EXAMPLE)
        def the_successive_replace_property(content: bytes) -> None:
            rewritten = layout_module.apply_rewrite(content=content, replacements=replacements)
            expected = successive_replace(content=content)
            assert rewritten == expected, f"apply_rewrite gave {rewritten!r} for {content!r}, not {expected!r}"

        the_successive_replace_property()
        installed = {
            source: layout_module.apply_rewrite(content=source, replacements=replacements)
            for source in (fx.GUIDE_OLDER, fx.GUIDE_NEWER)
        }
    expected_installed = {fx.GUIDE_OLDER: fx.GUIDE_OLDER_KIRO, fx.GUIDE_NEWER: fx.GUIDE_NEWER_KIRO}
    assert installed == expected_installed, f"apply_rewrite gave {installed}, not the fixture's {expected_installed}"


# --- Issue #170 D2: a row's class -----------------------------------------------------------------------------------


def test_row_class_is_read() -> None:
    """AC-1.2, design D1, D2: the class names are the design's literals; each of `ROW_CLASSES` on a prefix row and an
    exact row is that row's `file_class`, every other row's being `managed`; `project`, `structured` and an unknown
    value are each refused with one `ReleaseError` that names it, and all three at once with one that names each."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        ownership = installer.module(
            name=OWNERSHIP_MODULE, names=(*OWNERSHIP_CLASS_NAMES, NAME_CLASSES, NAME_ROW_CLASSES)
        )
        layout_module = installer.module(
            name=LAYOUT_MODULE, names=(NAME_FIELD_CLASS, NAME_LAYOUT_ROW, NAME_PARSE_LAYOUT)
        )
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_RELEASE_ERROR,))
        row_fields = field_names(cls=layout_module.LayoutRow)
        assert ATTRIBUTE_FILE_CLASS in row_fields, f"LayoutRow has no field {ATTRIBUTE_FILE_CLASS} (design D2)"
        engine_names = {name: getattr(ownership, name) for name in OWNERSHIP_CLASS_NAMES}
        engine_classes = sorted(ownership.CLASSES)
        engine_row_classes = sorted(ownership.ROW_CLASSES)
        field_class = layout_module.FIELD_CLASS
        read = {value: read_classes(layout_module=layout_module, value=value) for value in ROW_CLASSES}
        refusals = {
            case: refusal_failures(
                layout_module=layout_module, refused=errors.ReleaseError, layout=refused_layout, names=names
            )
            for case, refused_layout, names in refused_class_layouts()
        }
    assert engine_names == dict(OWNERSHIP_CLASS_NAMES), f"ownership names the classes {engine_names} (design D1)"
    assert engine_classes == sorted(ALL_CLASSES), f"ownership.CLASSES is {engine_classes} (design D1)"
    assert engine_row_classes == sorted(ROW_CLASSES), f"ownership.ROW_CLASSES is {engine_row_classes} (design D2)"
    assert field_class == FIELD_CLASS, f"layout.FIELD_CLASS is {field_class!r}, not {FIELD_CLASS!r} (design D2)"
    expected = {value: expected_classes(value=value) for value in ROW_CLASSES}
    assert read == expected, f"parse_layout read the row classes {read}, not {expected} (design D2)"
    failed = {case: failures for case, failures in refusals.items() if failures}
    assert failed == {}, f"parse_layout did not refuse these row classes with a ReleaseError naming them: {failed}"


# --- Issue #170 D3: the structured member ---------------------------------------------------------------------------


def test_structured_member_is_read() -> None:
    """AC-1.2, design D3 "The member": the three targets come back as literal `StructuredRow` objects in the file's
    order; an unknown target, a target twice, a row that maps a structured target and a member that is not a list are
    each refused with one `ReleaseError` that names the breach, and the three item breaches with one naming each."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(
            name=LAYOUT_MODULE, names=(NAME_FIELD_STRUCTURED, NAME_STRUCTURED_ROW, NAME_LAYOUT, NAME_PARSE_LAYOUT)
        )
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_RELEASE_ERROR,))
        layout_fields = field_names(cls=layout_module.Layout)
        assert ATTRIBUTE_STRUCTURED in layout_fields, f"Layout has no field {ATTRIBUTE_STRUCTURED} (design D3)"
        field_structured = layout_module.FIELD_STRUCTURED
        row_class = layout_module.StructuredRow
        layout = layout_module.parse_layout(
            content=fx.layout_bytes(layout=with_structured(member=structured_items(pairs=STRUCTURED_PAIRS)))
        )
        structured = tuple(layout.structured)
        literal_rows = tuple(row_class(target=target, source=source) for target, source in STRUCTURED_PAIRS)
        refusals = {
            case: refusal_failures(
                layout_module=layout_module, refused=errors.ReleaseError, layout=refused_layout, names=names
            )
            for case, refused_layout, names in refused_structured_layouts()
        }
    assert field_structured == FIELD_STRUCTURED, f"layout.FIELD_STRUCTURED is {field_structured!r} (design D3)"
    strays = [type(row).__name__ for row in structured if not isinstance(row, row_class)]
    assert strays == [], f"Layout.structured holds {strays}, not StructuredRow objects (design D3)"
    pairs = tuple((row.target, row.source) for row in structured)
    assert pairs == STRUCTURED_PAIRS, f"parse_layout read the structured items {pairs}, not {STRUCTURED_PAIRS}"
    assert structured == literal_rows, f"Layout.structured is {structured}, not the literal rows {literal_rows}"
    failed = {case: failures for case, failures in refusals.items() if failures}
    assert failed == {}, f"these structured members were not refused with a ReleaseError naming the breach: {failed}"


# --- Issue #170 UB-3: a layout written before classes ---------------------------------------------------------------


def test_layout_without_new_members_reads_as_today() -> None:
    """UB-3, design D2, D3: the #168 fixture layout, with no `class` and no `structured` member, gives every row the
    class `managed`, no structured item and today's fields; a `LayoutRow` built as today's code builds one is
    `managed`."""
    fixture_rows = fx.fixture_layout()[fx.FIELD_ROWS]
    strays = [row[fx.FIELD_SOURCE] for row in fixture_rows if FIELD_CLASS in row]
    assert strays == [], f"the fixture layout's rows {strays} give a class: it is not #168's layout"
    assert FIELD_STRUCTURED not in fx.fixture_layout(), "the fixture layout has a structured member: it is not #168's"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_LAYOUT, NAME_LAYOUT_ROW, NAME_PARSE_LAYOUT))
        row_fields = field_names(cls=layout_module.LayoutRow)
        layout_fields = field_names(cls=layout_module.Layout)
        assert ATTRIBUTE_FILE_CLASS in row_fields, f"LayoutRow has no field {ATTRIBUTE_FILE_CLASS} (design D2)"
        assert ATTRIBUTE_STRUCTURED in layout_fields, f"Layout has no field {ATTRIBUTE_STRUCTURED} (design D3)"
        layout = layout_module.parse_layout(content=fx.FIXTURE_LAYOUT_BYTES)
        classes = classes_by_source(rows=layout.rows)
        structured = tuple(layout.structured)
        parsed = sorted((parsed_fields(row=row) for row in layout.rows), key=repr)
        built = layout_module.LayoutRow(source=fx.TOOL_SOURCE, target=fx.TOOL_TARGET, tree=fx.TREE_SHARED)
        built_class = built.file_class
    expected = {row[fx.FIELD_SOURCE]: CLASS_MANAGED for row in fixture_rows}
    assert classes == expected, f"the #168 layout's rows read the classes {classes}, not {expected} (UB-3)"
    assert structured == (), f"the #168 layout read the structured items {structured}, not none (design D3)"
    expected_rows = sorted((expected_fields(row=row) for row in fixture_rows), key=repr)
    assert parsed == expected_rows, f"the #168 layout read the rows {parsed}, not today's {expected_rows}"
    assert built_class == CLASS_MANAGED, f"a LayoutRow built without file_class is {built_class!r} (design D2)"


# --- verify-01 F-6: the structured member's items and the prefix rows (issue #170 D3 "Reading", DL-029) -----------


def test_structured_item_not_an_object_is_refused() -> None:
    """verify-01 F-6, mutant Y1; issue #170 AC-1.2, design D3 "The member" and "Reading": a `structured` item that is
    not an object (a `[target, source]` list, a bare target, null), ahead of D3's three items, is refused with one
    `ReleaseError` naming `structured item 0 is not an object`. Mutant Y1 drops that check, so the item's members are
    read off a value that has none and `parse_layout` raises no `ReleaseError` naming it."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_PARSE_LAYOUT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_RELEASE_ERROR,))
        refusals = {
            case: refusal_failures(
                layout_module=layout_module,
                refused=errors.ReleaseError,
                layout=with_structured(member=[item, *structured_items(pairs=STRUCTURED_PAIRS)]),
                names=(FIRST_ITEM_NOT_AN_OBJECT,),
            )
            for case, item in NON_OBJECT_ITEMS
        }
    failed = {case: failures for case, failures in refusals.items() if failures}
    assert failed == {}, f"structured items that are not objects were not refused with a ReleaseError (D3): {failed}"


def test_prefix_row_onto_a_structured_target_is_refused() -> None:
    """verify-01 F-6, mutant Y2; issue #170 AC-1.2, design D3 "The member", DL-029: a prefix row whose target directory
    holds a structured target the member names (`.claude/` holds `.claude/settings.json`) is refused with one
    `ReleaseError` naming the row's source and the target, as an exact row onto it is. The same row with
    `settings.json` in its `exclude` maps no structured target, and the row in a layout with no `structured` member
    breaks no rule of D3 (DL-029): both are accepted. Mutant Y2 reads every prefix row as mapping no target, so the
    first layout is accepted too."""
    member = structured_items(pairs=STRUCTURED_PAIRS)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        layout_module = installer.module(name=LAYOUT_MODULE, names=(NAME_PARSE_LAYOUT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_RELEASE_ERROR,))
        refused = refusal_failures(
            layout_module=layout_module,
            refused=errors.ReleaseError,
            layout=with_structured(member=member, rows=(PREFIX_ROW_ONTO_CLAUDE,)),
            names=(CLAUDE_CLIENT_PREFIX, SETTINGS_TARGET),
        )
        accepted = {
            case: parse_outcome(layout_module=layout_module, refused=errors.ReleaseError, layout=layout)
            for case, layout in (
                ("settings-excluded", with_structured(member=member, rows=(PREFIX_ROW_EXCLUDING_SETTINGS,))),
                ("no-structured-member", with_rows(rows=(PREFIX_ROW_ONTO_CLAUDE,))),
            )
        }
    assert refused == [], f"a prefix row onto a structured target was not refused with a ReleaseError (D3): {refused}"
    not_accepted = {case: outcome for case, outcome in accepted.items() if outcome != ACCEPTED}
    assert not_accepted == {}, f"parse_layout did not accept these prefix rows (D3, DL-029): {not_accepted}"
