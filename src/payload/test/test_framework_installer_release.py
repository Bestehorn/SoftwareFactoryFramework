"""Tests of the installer engine's release reader, ``framework_installer.release`` (issue #168, ``tasks.md`` task 3.2;
AC-1.1, AC-1.2, AC-2.3, AC-3.1; design § Data flow "The target", D5, D11, D12 and § Security Considerations "Links in a
release").

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as
``test_framework_installer_cache.py`` loads it. The engine is loaded by ``load_installer(monkeypatch=...)`` in each
test's own body, inside its ``pytest.MonkeyPatch.context()``, never at module level or in a pytest fixture (the
``tasks.md`` preamble), and ``release.py`` is the first module each test imports, so a missing ``release.py`` fails
each test on that assertion. Each name a test reads is asserted defined before it is read.

What the tests read of ``framework_installer.release`` (design § Components names the symbols; the interface is this):

* ``ReleaseFile``: one framework file of a release as the engine installs it. ``install_path`` (``str``): the path
  below the project root. ``source_path`` (``str``): its path in the release. ``content`` (``bytes``): the blob with
  its row's rewrite applied. ``executable`` (``bool``): the blob's ``ls-tree`` mode is ``100755`` or its row is an
  ``executable`` row (D12).
* ``read_release(*, cache, tag, trees, groups)``: the release's framework files, the target of § Data flow. ``cache``
  is the project's ``git.CacheGit`` whose ``ensure_release`` accepted ``tag``; ``read_release`` starts no fetch.
  ``trees`` holds the names of the present client trees (``claude``, ``kiro``, as a layout row's ``tree`` names them)
  and ``groups`` the chosen group names (``github``). A row is read when its tree is ``shared`` or in ``trees`` and it
  has no group or its group is in ``groups``. It returns a list or a tuple of ``ReleaseFile``, one per install path,
  sorted by install path. It reads ``layout.json`` in one ``cat-file --batch``, lists the tree with one ``ls-tree``
  and reads the blobs of the rows it reads in one more ``cat-file --batch``, all from the cache (AC-3.1).

  Its refusals: a ``120000`` (symlink) or ``160000`` (gitlink) entry under a row it reads raises
  ``errors.ReleaseError``. A path ``paths.checked_path`` refuses, an install path two blobs map, a blob that holds
  CR LF (D11), an exact ``source`` the release does not hold and a prefix that maps no blob (D5) each raise an
  ``errors.InstallerError``. The message of each refusal names the release path or the install path at fault
  (§ Operability "Logs").

Why AC-2.3: a blob with CR LF and a path the path rule refuses never reach the checksum file, so ``sha256sum --check``
in an LF checkout reads every recorded file at its recorded path with its recorded bytes (D11).

Rows:

* ``test_release_files_of_each_selection`` (AC-1.1, AC-1.2): over ``make_framework``'s two releases, for no tree,
  Claude, Kiro and both, each with and without the ``github`` group, the ``ReleaseFile`` fields equal the fixture's
  literals (``INSTALLED``, ``INSTALL_SOURCES``, ``EXECUTABLE_TARGETS``): the shared rows, the trees' rows and the
  chosen group's, the Kiro rewrite applied and ``ruff.toml`` excluded, sorted by install path. A read without Claude
  names no path under ``.claude/``, and a read without Kiro none under ``.kiro/``.
* ``test_release_read_from_the_cache`` (AC-3.1): with the framework source moved away after ``ensure_release``, each
  release still reads in full. Each read starts one ``ls-tree`` and two ``cat-file --batch`` processes and nothing
  else, each naming the cache as its ``--git-dir``; one batch reads exactly ``layout.json``'s name and the other
  exactly the read sources' names, from standard input; no argv holds an object name.
* ``test_release_refusals`` (AC-1.1, AC-2.3; D5, D11, § Security): one variant of the older release per refusal, each
  read with every tree and the group, so the row at fault is read: a blob with CR LF, an install path two prefix rows
  map, an exact source the release lacks, a prefix with no blob, a prefix whose only blob is excluded, a symlink and a
  gitlink under a row (``ReleaseError``) and a name ending in a period. Each is refused naming its path.
* ``test_release_look_alikes_accepted`` (AC-1.1; D5, D11): a blob with a lone CR, two prefix rows into one directory
  whose names differ, and a symlink under no row are read, and give the literal files.

The variant framework: ``make_variants`` commits each variant on ``main`` of one work repository and tags it, as
``FrameworkFixture.commit_release`` commits a release, and publishes it like the fixture framework, with no side tag.
An ``IndexEntry`` (a symlink, a gitlink, a name a Windows file system cannot hold) is committed through the index
alone (``hash-object -w``, ``update-index --cacheinfo`` under ``core.protectNTFS=false``), never through a checkout,
and every tag's tree is asserted to hold exactly its variant's entries.

The target's classes and structured sources (issue #170, ``tasks.md`` task 2.2; AC-1.2, AC-4.1; design D2, D3 "The
member", "Trees" and "Reading"). What the row reads besides the names above, each asserted defined before it is read:

* ``ReleaseFile.file_class`` (``str``, a dataclass field): the class its layout row gives, ``managed`` for a row that
  gives none, set by ``release_file`` from the row, so a prefix row gives its class to every file it maps (D2).
* ``read_target(*, cache, tag, trees, groups)``: a ``ReleaseTarget`` for the selection ``read_release`` takes. Its
  ``files`` are the selection's ``ReleaseFile`` objects, a list or a tuple sorted by install path, and ``read_release``
  returns files equal to them, in their order. Its ``structured`` is a list or a tuple of ``StructuredSource``, one per
  item of the layout's ``structured`` member whose format's tree is read, in any order, no install path twice:
  ``.claude/settings.json`` and ``CLAUDE.md`` when ``claude`` is in ``trees``, ``.gitignore`` always (D3 "Trees"). It
  reads the layout in one ``cat-file --batch``, lists the tree with one ``ls-tree``, and reads the read sources' blobs
  in the same ``cat-file --batch`` as the files' blobs, all from the cache (D3 "Reading", AC-3.1). A read source that
  holds CR LF raises ``errors.ReleaseError`` naming its release path and ``CR LF``, as ``read_contents`` refuses a
  file's blob.
* ``StructuredSource``: ``target`` (``str``), the structured file's install path; ``source`` (``str``), its release
  path; ``content`` (``bytes``), the blob as the release commits it.

* ``test_read_target_reads_structured_sources`` (AC-1.2, AC-4.1): over ``fx.CLASSED_RELEASE``, for every tree mix and
  group choice, ``read_target``'s files are the newer release's literal files (``INSTALLED``) each with its literal
  class (``CLASSED_FILE_CLASSES``: an exact row's, two prefix rows' on each file they map, and ``managed``), its
  structured sources are the literal ``CLASSED_STRUCTURED`` entries of the read trees, and ``read_release`` gives
  ``read_target(...).files``. Each read starts one ``ls-tree`` and two ``cat-file --batch`` processes, one batch
  exactly ``layout.json``'s name and the other exactly the files' and the read sources' names. One variant per
  structured source, that source's line feeds made CR LF, is refused naming the source.
* ``test_read_target_refuses_a_structured_source_that_is_no_file`` (AC-1.2, D3 "Reading"; verify-01 F-6, mutants R1
  and R2): over variants of ``fx.CLASSED_RELEASE``, a structured source the release does not hold is refused with a
  ``ReleaseError`` naming it ``not a file of the release``, and one committed as a symlink or a gitlink with one naming
  its kind and ``a structured source is a file``.

The rewrite each file records (issue #169, ``tasks.md`` task 1.3; AC-4, AC-5; design D5 "Reading a base"). What the
row reads besides the names above, asserted defined before it is read:

* ``ReleaseFile.rewrite`` (a dataclass field, ``Tuple[Tuple[str, str], ...]``, default ``()``): the ``(old, new)``
  pairs ``release_file`` applied to the file's blob, its row's rewrite in the layout's order, ``()`` for a row that
  names none, so a base read later is rewritten as its file was (D5).

* ``test_release_file_records_its_rewrite`` (AC-4, AC-5): over ``make_framework``'s two releases, each read with every
  tree and the group, the files are the fixture's literal install paths, the Kiro guide (``GUIDE_TARGET``, the one
  file a row naming the Kiro rewrite maps) records exactly ``KIRO_REWRITE``'s pairs, a tuple of pairs, and every other
  file ``()``.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_release.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, Dict, List, Mapping, NamedTuple, Optional, Sequence, Tuple

import pytest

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
RELEASE_MODULE = "release"
GIT_MODULE = "git"
ERRORS_MODULE = "errors"
NAME_RELEASE_FILE = "ReleaseFile"
NAME_READ_RELEASE = "read_release"
RELEASE_NAMES = (NAME_RELEASE_FILE, NAME_READ_RELEASE)
NAME_CACHE_GIT = "CacheGit"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_RELEASE_ERROR = "ReleaseError"
METHOD_ENSURE = "ensure"
METHOD_ENSURE_RELEASE = "ensure_release"
CACHE_METHODS = (METHOD_ENSURE, METHOD_ENSURE_RELEASE)
ATTRIBUTE_INSTALL_PATH = "install_path"
ATTRIBUTE_SOURCE_PATH = "source_path"
ATTRIBUTE_CONTENT = "content"
ATTRIBUTE_EXECUTABLE = "executable"
RELEASE_FILE_ATTRIBUTES = (ATTRIBUTE_INSTALL_PATH, ATTRIBUTE_SOURCE_PATH, ATTRIBUTE_CONTENT, ATTRIBUTE_EXECUTABLE)

#: A `ReleaseFile` as the tests compare it: install path, source path, installed content, executable.
Fields = Tuple[str, str, bytes, bool]

# --- The selections (design § Data flow, "The target") --------------------------------------------------------------
TAGS: Tuple[str, ...] = (fx.OLDER_TAG, fx.NEWER_TAG)
TREE_MIXES: Tuple[Tuple[str, ...], ...] = ((), (fx.TREE_CLAUDE,), (fx.TREE_KIRO,), (fx.TREE_CLAUDE, fx.TREE_KIRO))
GROUP_CHOICES: Tuple[Tuple[str, ...], ...] = ((), (fx.GROUP_GITHUB,))
ALL_TREES: Tuple[str, ...] = (fx.TREE_CLAUDE, fx.TREE_KIRO)
ALL_GROUPS: Tuple[str, ...] = (fx.GROUP_GITHUB,)
PREFIX_MARK = "/"

# --- The cache reads (AC-3.1; § Git calls "Calls") ------------------------------------------------------------------
LS_TREE_COMMAND = "ls-tree"
READ_COMMANDS = frozenset({LS_TREE_COMMAND, fx.CAT_FILE})
TAGS_PREFIX = "refs/tags/"
OBJECT_SEPARATOR = ":"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
MOVED_SOURCE_NAME = "framework-moved-away.git"

# --- The variant framework ------------------------------------------------------------------------------------------
VARIANTS_NAME = "variants"
BLOBS_DIR_NAME = "index-entry-blobs"
MODE_FILE = "100644"
MODE_EXECUTABLE = "100755"
MODE_SYMLINK = "120000"
MODE_GITLINK = "160000"
#: Lets a Windows host's git store a name its file system cannot hold; the entry never reaches a working tree.
NTFS_PROTECTION_OFF = (fx.COMMAND_FLAG, "core.protectNTFS=false")
ADD_CACHEINFO = ("update-index", "--add", "--cacheinfo")
CACHEINFO = "{mode},{object_id},{path}"
HASH_OBJECT = ("hash-object", "-w", "--no-filters", "--")
LS_TREE_ALL = ("ls-tree", "-r", "-z", "--full-tree")
RECORD_END = "\x00"
PATH_FIELD_SEPARATOR = "\t"
MODE_FIELD_SEPARATOR = " "
#: A gitlink's commit, which no git call here reads: one repeated digit, not a hex run the secret scan flags.
GITLINK_COMMIT = "1" * 40

# --- The variants' paths and contents -------------------------------------------------------------------------------
CRLF_RULES = b"# House rules\r\nRead them first.\r\n"
LONE_CR_RULES = b"# House rules\rwith a lone carriage return\n"
#: A rules prefix of the fixture framework only, joined from a real directory (`test/test_layout.py` checks literals).
CLIENTS_COMMON_PREFIX = "clients/common/"
COMMON_RULES_PREFIX = f"{CLIENTS_COMMON_PREFIX}rules/"
COMMON_RULE_SOURCE = f"{COMMON_RULES_PREFIX}common.md"
COMMON_RULE_TARGET = f"{fx.CLAUDE_RULES_TARGET}common.md"
COMMON_RULE = b"# A rule of both clients\n"
#: A blob of the second rules prefix with the name of the first prefix's `house rules.md`: one install path, two blobs.
TWIN_RULE_SOURCE = f"{COMMON_RULES_PREFIX}house rules.md"
TWIN_RULE = b"# The same install path as the Claude house rules\n"
LINK_TEXT = b"../outside.md"
LINK_OUTSIDE_SOURCE = "docs/link.md"
LINK_UNDER_ROW_SOURCE = f"{fx.HOOKS_PREFIX}linked.py"
LINK_UNDER_ROW_TARGET = f"{fx.CLAUDE_HOOKS_TARGET}linked.py"
GITLINK_SOURCE = f"{fx.GITHOOKS_PREFIX}vendored"
GITLINK_TARGET = f"{fx.GITHOOKS_TARGET}vendored"
#: A name whose last component ends in a period: the path rule refuses it (design § Security).
PERIOD_RULE_SOURCE = f"{fx.RULES_PREFIX}notes."
PERIOD_RULE_TARGET = f"{fx.CLAUDE_RULES_TARGET}notes."
PERIOD_RULE = b"# Notes\n"

# --- One read's outcome ---------------------------------------------------------------------------------------------
REFUSED = "refused naming its path"
ACCEPTED = "accepted"

# --- Issue #170: the target's classes and structured sources (design D2, D3) ----------------------------------------
NAME_READ_TARGET = "read_target"
NAME_RELEASE_TARGET = "ReleaseTarget"
NAME_STRUCTURED_SOURCE = "StructuredSource"
TARGET_NAMES = (NAME_RELEASE_FILE, NAME_READ_RELEASE, NAME_READ_TARGET, NAME_RELEASE_TARGET, NAME_STRUCTURED_SOURCE)
ATTRIBUTE_FILE_CLASS = "file_class"
ATTRIBUTE_FILES = "files"
ATTRIBUTE_STRUCTURED = "structured"
ATTRIBUTE_TARGET = "target"
ATTRIBUTE_SOURCE = "source"
TARGET_ATTRIBUTES = (ATTRIBUTE_FILES, ATTRIBUTE_STRUCTURED)
STRUCTURED_SOURCE_ATTRIBUTES = (ATTRIBUTE_TARGET, ATTRIBUTE_SOURCE, ATTRIBUTE_CONTENT)
#: Every selection `read_release` takes: each tree mix with and without the group.
SELECTIONS: Tuple[Tuple[Tuple[str, ...], Tuple[str, ...]], ...] = tuple(
    (trees, groups) for trees in TREE_MIXES for groups in GROUP_CHOICES
)
#: The classed release installs what the newer release installs (`fx.INSTALLED[fx.NEWER_TAG]`).
CLASSED_INSTALLS_AS = fx.NEWER_TAG
CLASSED_CASE = "classed"
#: The tree each structured target is read in (design D3 "Trees"): the settings and `CLAUDE.md` with Claude's,
#: `.gitignore` always.
STRUCTURED_TREES: Mapping[str, str] = MappingProxyType(
    {fx.SETTINGS_TARGET: fx.TREE_CLAUDE, fx.CLAUDE_MD_TARGET: fx.TREE_CLAUDE, fx.GITIGNORE: fx.TREE_SHARED}
)
#: One variant of the classed release per structured source, that source's line feeds made CR LF, each its own tag.
CR_LF_SOURCE_TAGS: Mapping[str, str] = MappingProxyType(
    {
        fx.SETTINGS_ENTRIES_SOURCE: "v2001.03.01",
        fx.CLAUDE_MD_ENTRIES_SOURCE: "v2001.03.02",
        fx.GITIGNORE_ENTRIES_SOURCE: "v2001.03.03",
    }
)
LF_BYTES = b"\n"
CR_LF_BYTES = b"\r\n"
#: What `read_contents`' refusal of a blob with CR LF names besides the release path.
CR_LF_MARK = "CR LF"
#: The structured source the variants of verify-01 F-6 take out of the classed release or commit as no file: the
#: `.gitignore`'s, read with every tree mix (design D3 "Trees"), so every read reaches its check.
BROKEN_SOURCE = fx.GITIGNORE_ENTRIES_SOURCE
BROKEN_SOURCE_TARGET = fx.GITIGNORE
#: What `check_structured_source`'s refusals name besides the source (design D3 "Reading").
NOT_A_RELEASE_FILE_MARK = "is not a file of the release"
STRUCTURED_FILE_MARK = "a structured source is a file"
SYMLINK_KIND = "a symlink"
GITLINK_KIND = "a gitlink"

#: A `ReleaseFile` with its class: install path, source path, installed content, executable, class.
ClassedFields = Tuple[str, str, bytes, bool, str]
#: A structured source as the tests compare it: install path to release path and content.
SourceFields = Dict[str, Tuple[str, bytes]]

# --- Issue #169: the rewrite each file records (design D5) ------------------------------------------------------------
ATTRIBUTE_REWRITE = "rewrite"
#: A rewrite as a `ReleaseFile` records it (design D5): its `(old, new)` pairs in the layout's order.
RewritePairs = Tuple[Tuple[str, str], ...]
#: What a file whose row names no rewrite records.
NO_REWRITE: RewritePairs = ()
#: The pairs each install path's row applies, for the install paths whose row names a rewrite: only the Kiro docs row
#: does, and the Kiro guide is the one file it maps (`fx.fixture_layout`).
RECORDED_REWRITES: Mapping[str, RewritePairs] = MappingProxyType({fx.GUIDE_TARGET: fx.KIRO_REWRITE})


class IndexEntry(NamedTuple):
    """A tree entry a variant commits through the index alone: `mode`, `path`, and the blob `data` (a symlink's
    target, a file's content) or, for a gitlink, the commit `object_id`."""

    mode: str
    path: str
    data: bytes = b""
    object_id: str = ""


class Variant(NamedTuple):
    """One release of the variant framework: its case name, its `fx.Release` and the entries only its index holds."""

    case: str
    release: Any
    entries: Tuple[IndexEntry, ...] = ()


class Refusal(NamedTuple):
    """A variant `read_release` refuses: the engine error class it raises and the paths one of which its message
    names."""

    variant: Variant
    named: Tuple[str, ...]
    error: str = NAME_INSTALLER_ERROR


class LookAlike(NamedTuple):
    """A variant that looks like a refused one and that `read_release` reads: the files it gives."""

    variant: Variant
    expected: List[Fields]


class TargetTypes(NamedTuple):
    """The engine classes `read_target`'s answer is checked against (issue #170, design D3 "Reading"), each loaded in
    the test's body, so typed as the engine module's attributes are."""

    target: Any
    release_file: Any
    source: Any


class ClassedRead(NamedTuple):
    """One read of the classed release for `trees` and `groups`: the git processes `read_target` started, its
    answer, and `read_release`'s answer for the same selection."""

    trees: Tuple[str, ...]
    groups: Tuple[str, ...]
    record: Any
    target: Any
    files: Any


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def require_methods(*, owner: Any, names: Sequence[str]) -> None:
    for name in names:
        assert callable(getattr(owner, name, None)), f"{owner.__name__} defines no method {name} (design D8)"


def file_fields(*, installed: Mapping[str, bytes], sources: Mapping[str, str]) -> List[Fields]:
    """The `ReleaseFile` fields of `installed` (install path to content), sorted by install path."""
    return [
        (path, sources[path], content, path in fx.EXECUTABLE_TARGETS) for path, content in sorted(installed.items())
    ]


def expected_files(*, tag: str, trees: Sequence[str], groups: Sequence[str]) -> List[Fields]:
    """The fixture's literal target of `tag` for `trees` and `groups`: the shared rows, the trees' and the groups'."""
    installed = fx.installed_files(tag=tag, parts=(fx.TREE_SHARED, *trees, *groups))
    return file_fields(installed=installed, sources=fx.INSTALL_SOURCES)


def older_files_with(*, added: Mapping[str, Tuple[str, bytes]]) -> List[Fields]:
    """The older release's target for every tree and the group, with `added` (install path to source and content)
    laid over it."""
    installed = fx.installed_files(tag=fx.OLDER_TAG, parts=(fx.TREE_SHARED, *ALL_TREES, *ALL_GROUPS))
    sources = dict(fx.INSTALL_SOURCES)
    for target, (source, content) in added.items():
        installed[target] = content
        sources[target] = source
    return file_fields(installed=installed, sources=sources)


def release_fields(*, files: Any, file_class: type) -> List[Fields]:
    """`read_release`'s answer as fields, in its order; it is asserted a list or tuple of `ReleaseFile` objects that
    each carry the four attributes."""
    assert isinstance(files, (list, tuple)), f"read_release returned {type(files).__name__}, not a list or a tuple"
    strays = [type(item).__name__ for item in files if not isinstance(item, file_class)]
    assert strays == [], f"read_release returned {strays}, not ReleaseFile objects"
    lacking = sorted({name for item in files for name in RELEASE_FILE_ATTRIBUTES if not hasattr(item, name)})
    assert lacking == [], f"a ReleaseFile carries no {lacking} (design § Data flow, 'The target')"
    return [(item.install_path, item.source_path, item.content, item.executable) for item in files]


def foreign_paths(*, trees: Sequence[str], paths: Sequence[str]) -> List[str]:
    """The install paths under the directory of a client tree that is not in `trees` (AC-1.2)."""
    absent = tuple(f"{directory}/" for tree, directory in fx.TREE_DIRS.items() if tree not in trees)
    return [path for path in paths if path.startswith(absent)]


def cache_dir_of(*, project: Any, source_form: str) -> Path:
    """Where D8 puts the cache of the source git is given as `source_form`, for a project that is not a linked
    worktree: `<root>/.git/framework-cache/<key>.git`."""
    return fx.cache_dir_for(common_dir=Path(project.root) / fx.GIT_DIR_NAME, source=source_form)


def release_cache(*, git: ModuleType, project: Any, source: str, tags: Sequence[str]) -> Any:
    """The cache of `source` for the project (`CacheGit.ensure`) holding each of `tags`, fetched from `source`
    (`ensure_release`)."""
    cache = git.CacheGit.ensure(root=project.root, common_dir=project.root / fx.GIT_DIR_NAME, source=source)
    assert isinstance(cache, git.CacheGit), f"CacheGit.ensure returned {cache!r}, not a CacheGit"
    for tag in tags:
        cache.ensure_release(tag=tag, source=source)
    return cache


def object_name(*, tag: str, path: str) -> str:
    """The object name of `path` at the tag `tag`, `refs/tags/<tag>:<path>` (AC-3.1)."""
    return f"{TAGS_PREFIX}{tag}{OBJECT_SEPARATOR}{path}"


def fed_names(*, data: bytes) -> List[str]:
    """The object names one `cat-file --batch` read from its standard input, one per line."""
    lines = data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=LINE_FEED)
    return lines[:-1] if lines and lines[-1] == "" else lines


def process_failures(*, call: Any, cache_dir: Path, marks: Sequence[str]) -> List[str]:
    """Each way one git process of a release read is not a cache read: a subcommand other than `ls-tree` and
    `cat-file`, a `--git-dir` other than the cache, or an object name on its command line."""
    failures: List[str] = []
    command = call.git.command if call.git is not None else ""
    if command not in READ_COMMANDS:
        failures.append(f"{call.argv} is not a read of the cache (ls-tree or cat-file --batch)")
    named = call.git.option_value(prefix=fx.GIT_DIR_OPTION) if call.git is not None else None
    if named is None or Path(named).resolve() != cache_dir.resolve():
        failures.append(f"{call.argv} does not read the cache {fx.GIT_DIR_OPTION}{cache_dir}")
    if any(mark in element for element in call.argv for mark in marks):
        failures.append(f"{call.argv} names an object on its command line (AC-3.1)")
    return failures


def batch_failures(*, record: Any, tag: str, sources: Sequence[str]) -> List[str]:
    """Each way a release read's `cat-file --batch` processes are not two batches on standard input, one of
    `layout.json`'s name and one of exactly the read sources' names."""
    batches: List[List[str]] = []
    failures: List[str] = []
    for call in record.git_commands(command=fx.CAT_FILE):
        if call.stdin is None:
            failures.append(f"{call.argv} reads no object names from its standard input")
            continue
        batches.append(sorted(fed_names(data=call.stdin)))
    expected = sorted(
        [
            [object_name(tag=tag, path=fx.LAYOUT_PATH)],
            sorted(object_name(tag=tag, path=source) for source in sources),
        ]
    )
    if sorted(batches) != expected:
        failures.append(f"cat-file --batch read the batches {sorted(batches)}, not {expected}")
    return failures


def cache_read_failures(*, record: Any, cache_dir: Path, tag: str, sources: Sequence[str]) -> List[str]:
    """Each way one recorded `read_release` breaks AC-3.1 and § Data flow "The target": every process a cache read,
    one tree listing, the layout and the blobs each read in one batch from standard input."""
    marks = [
        f"{TAGS_PREFIX}{tag}{OBJECT_SEPARATOR}",
        *(f"{OBJECT_SEPARATOR}{path}" for path in (fx.LAYOUT_PATH, *sources)),
    ]
    failures: List[str] = []
    for call in record.git_processes():
        failures.extend(process_failures(call=call, cache_dir=cache_dir, marks=marks))
    listings = record.git_commands(command=LS_TREE_COMMAND)
    if len(listings) != 1:
        failures.append(f"{len(listings)} ls-tree processes, not one: {[call.argv for call in listings]}")
    failures.extend(batch_failures(record=record, tag=tag, sources=sources))
    return failures


# --- The variant framework ------------------------------------------------------------------------------------------


def variant_release(
    *,
    tag: str,
    changed: Optional[Mapping[str, bytes]] = None,
    removed: Sequence[str] = (),
    layout: Optional[Mapping[str, Any]] = None,
) -> Any:
    """The older release as `tag`, with `removed` taken out, `changed` laid over it and `layout` as its
    `layout.json`; a source the older release commits `100755` stays so when it is kept."""
    files = {path: data for path, data in fx.OLDER_RELEASE.files.items() if path not in removed}
    files.update(changed or {})
    if layout is not None:
        files[fx.LAYOUT_PATH] = fx.layout_bytes(layout=layout)
    executable = frozenset(path for path in fx.OLDER_RELEASE.executable if path in files)
    return fx.Release(tag=tag, files=MappingProxyType(files), executable=executable)


def layout_with_common_rules() -> Dict[str, Any]:
    """The fixture layout with a second prefix row into `.claude/rules/`, as D6 maps two prefixes to `.claude/docs/`."""
    layout: Dict[str, Any] = fx.fixture_layout()
    layout[fx.FIELD_ROWS].append(
        {fx.FIELD_SOURCE: COMMON_RULES_PREFIX, fx.FIELD_TARGET: fx.CLAUDE_RULES_TARGET, fx.FIELD_TREE: fx.TREE_CLAUDE}
    )
    return layout


def stored_blob(*, framework: Any, blob: Path, data: bytes) -> str:
    """The object id of `data`, written into the work repository's object store from the file `blob`."""
    fx.write_bytes(path=blob, data=data)
    return str(framework.git(args=[*HASH_OBJECT, blob.as_posix()])).strip()


def commit_variant(*, framework: Any, variant: Variant, blobs: Path) -> None:
    """`variant` as the next commit of `main`, tagged: its files through the working tree, as
    `FrameworkFixture.commit_release` commits them, then its entries through the index alone."""
    release = variant.release
    fx.clear_tree(root=framework.root)
    for relative, data in release.files.items():
        fx.write_bytes(path=framework.root / relative, data=data)
    framework.git(args=fx.ADD_ALL)
    framework.set_modes(release=release)
    for index, entry in enumerate(variant.entries):
        blob = blobs / f"{release.tag}-{index}"
        object_id = entry.object_id or stored_blob(framework=framework, blob=blob, data=entry.data)
        cacheinfo = CACHEINFO.format(mode=entry.mode, object_id=object_id, path=entry.path)
        framework.git(args=[*NTFS_PROTECTION_OFF, *ADD_CACHEINFO, cacheinfo])
    framework.git(args=[*fx.COMMIT, fx.RELEASE_COMMIT.format(tag=release.tag)])
    framework.git(args=[*fx.TAG_ANNOTATED, fx.TAG_MESSAGE.format(tag=release.tag), release.tag])


def committed_modes(*, variant: Variant) -> Dict[str, str]:
    """Each path `variant`'s tag must hold, with its mode."""
    release = variant.release
    modes = {path: MODE_EXECUTABLE if path in release.executable else MODE_FILE for path in release.files}
    modes.update({entry.path: entry.mode for entry in variant.entries})
    return modes


def listed_modes(*, framework: Any, tag: str) -> Dict[str, str]:
    """Each path the tag `tag` of the work repository holds, with its mode, from `ls-tree -r -z`."""
    modes: Dict[str, str] = {}
    for record in str(framework.git(args=[*LS_TREE_ALL, tag])).split(sep=RECORD_END):
        if record:
            meta, _, path = record.partition(PATH_FIELD_SEPARATOR)
            modes[path] = meta.split(sep=MODE_FIELD_SEPARATOR)[0]
    return modes


def make_variants(*, tmp_path: Path, variants: Sequence[Variant]) -> Any:
    """The variant framework under `tmp_path`: each of `variants` a tagged commit of `main`, published into a bare
    repository with `main` and every tag; every tag's tree is asserted to be exactly its variant's."""
    fx.assert_git_on_path()
    framework = fx.FrameworkFixture(
        root=tmp_path / f"{VARIANTS_NAME}{fx.WORK_SUFFIX}",
        bare=tmp_path / f"{VARIANTS_NAME}{fx.BARE_SUFFIX}",
        hooks=fx.no_hooks(tmp_path=tmp_path),
    )
    framework.git(args=[*fx.INIT, framework.root.as_posix()], cwd=tmp_path)
    for variant in variants:
        commit_variant(framework=framework, variant=variant, blobs=tmp_path / BLOBS_DIR_NAME)
    framework.publish()
    for variant in variants:
        listed = listed_modes(framework=framework, tag=variant.release.tag)
        expected = committed_modes(variant=variant)
        assert listed == expected, f"the variant {variant.case} commits {listed}, not {expected}"
    return framework


def refusals() -> Tuple[Refusal, ...]:
    """Each release `read_release` refuses (design § Data flow "The target", D5, D11, § Security), one change to the
    older release each; the variants with entries only the index holds come last."""
    return (
        Refusal(
            variant=Variant(
                case="blob-with-cr-lf",
                release=variant_release(tag="v2001.02.01", changed={fx.HOUSE_RULES_SOURCE: CRLF_RULES}),
            ),
            named=(fx.HOUSE_RULES_SOURCE, fx.HOUSE_RULES_TARGET),
        ),
        Refusal(
            variant=Variant(
                case="install-path-of-two-blobs",
                release=variant_release(
                    tag="v2001.02.02", changed={TWIN_RULE_SOURCE: TWIN_RULE}, layout=layout_with_common_rules()
                ),
            ),
            named=(fx.HOUSE_RULES_TARGET, fx.HOUSE_RULES_SOURCE, TWIN_RULE_SOURCE),
        ),
        Refusal(
            variant=Variant(
                case="exact-source-absent", release=variant_release(tag="v2001.02.03", removed=(fx.TOOL_SOURCE,))
            ),
            named=(fx.TOOL_SOURCE, fx.TOOL_TARGET),
        ),
        Refusal(
            variant=Variant(
                case="prefix-maps-no-blob", release=variant_release(tag="v2001.02.04", removed=(fx.PRE_COMMIT_SOURCE,))
            ),
            named=(fx.GITHOOKS_PREFIX, fx.GITHOOKS_TARGET),
        ),
        Refusal(
            variant=Variant(
                case="prefix-maps-only-excluded-names",
                release=variant_release(tag="v2001.02.05", removed=(fx.HOOKS_SOURCE, fx.UTIL_SOURCE)),
            ),
            named=(fx.HOOKS_PREFIX, fx.CLAUDE_HOOKS_TARGET),
        ),
        Refusal(
            variant=Variant(
                case="symlink-under-a-row",
                release=variant_release(tag="v2001.02.06"),
                entries=(IndexEntry(mode=MODE_SYMLINK, path=LINK_UNDER_ROW_SOURCE, data=LINK_TEXT),),
            ),
            named=(LINK_UNDER_ROW_SOURCE, LINK_UNDER_ROW_TARGET),
            error=NAME_RELEASE_ERROR,
        ),
        Refusal(
            variant=Variant(
                case="gitlink-under-a-row",
                release=variant_release(tag="v2001.02.07"),
                entries=(IndexEntry(mode=MODE_GITLINK, path=GITLINK_SOURCE, object_id=GITLINK_COMMIT),),
            ),
            named=(GITLINK_SOURCE, GITLINK_TARGET),
            error=NAME_RELEASE_ERROR,
        ),
        Refusal(
            variant=Variant(
                case="name-the-path-rule-refuses",
                release=variant_release(tag="v2001.02.08"),
                entries=(IndexEntry(mode=MODE_FILE, path=PERIOD_RULE_SOURCE, data=PERIOD_RULE),),
            ),
            named=(PERIOD_RULE_SOURCE, PERIOD_RULE_TARGET),
        ),
    )


def look_alikes() -> Tuple[LookAlike, ...]:
    """Releases that look like a refused one and break no rule, each with the files `read_release` gives; the variant
    with an entry only the index holds comes last."""
    return (
        LookAlike(
            variant=Variant(
                case="blob-with-a-lone-cr",
                release=variant_release(tag="v2001.01.01", changed={fx.HOUSE_RULES_SOURCE: LONE_CR_RULES}),
            ),
            expected=older_files_with(added={fx.HOUSE_RULES_TARGET: (fx.HOUSE_RULES_SOURCE, LONE_CR_RULES)}),
        ),
        LookAlike(
            variant=Variant(
                case="two-prefix-rows-into-one-directory",
                release=variant_release(
                    tag="v2001.01.02", changed={COMMON_RULE_SOURCE: COMMON_RULE}, layout=layout_with_common_rules()
                ),
            ),
            expected=older_files_with(added={COMMON_RULE_TARGET: (COMMON_RULE_SOURCE, COMMON_RULE)}),
        ),
        LookAlike(
            variant=Variant(
                case="symlink-under-no-row",
                release=variant_release(tag="v2001.01.03"),
                entries=(IndexEntry(mode=MODE_SYMLINK, path=LINK_OUTSIDE_SOURCE, data=LINK_TEXT),),
            ),
            expected=older_files_with(added={}),
        ),
    )


def refusal_outcome(*, release_module: ModuleType, errors: ModuleType, cache: Any, refusal: Refusal) -> str:
    """`REFUSED` when `read_release` refuses the variant with `refusal.error` naming one of its paths, `ACCEPTED`
    when it reads it, else how its error departs from that."""
    try:
        release_module.read_release(cache=cache, tag=refusal.variant.release.tag, trees=ALL_TREES, groups=ALL_GROUPS)
    except errors.InstallerError as error:
        message = str(error)
        if not isinstance(error, getattr(errors, refusal.error)):
            return f"{type(error).__name__}, not {refusal.error}: {message}"
        if not any(path.rstrip(PREFIX_MARK) in message for path in refusal.named):
            return f"{refusal.error} naming none of {list(refusal.named)}: {message}"
        return REFUSED
    return ACCEPTED


def accepted_outcome(*, release_module: ModuleType, errors: ModuleType, cache: Any, tag: str) -> Any:
    """What `read_release` gives for `tag` with every tree and the group: its files as fields, or its refusal."""
    try:
        files = release_module.read_release(cache=cache, tag=tag, trees=ALL_TREES, groups=ALL_GROUPS)
    except errors.InstallerError as error:
        return f"refused with {type(error).__name__}: {error}"
    return release_fields(files=files, file_class=release_module.ReleaseFile)


# --- Issue #170: the classed release (design D2, D3) ----------------------------------------------------------------


def classed_variant(*, tag: str, changed: Mapping[str, bytes], removed: Sequence[str] = ()) -> Any:
    """The classed release as `tag`, with `removed` taken out of its tree and `changed` laid over it."""
    files = {path: data for path, data in fx.CLASSED_RELEASE.files.items() if path not in removed}
    files.update(changed)
    return fx.Release(tag=tag, files=MappingProxyType(files), executable=fx.CLASSED_RELEASE.executable)


def cr_lf_refusals() -> Tuple[Refusal, ...]:
    """One variant of the classed release per structured source, that source's line feeds made CR LF; each is refused
    with a `ReleaseError` naming the source (design D3 "Reading", D11)."""
    refusals: List[Refusal] = []
    for source, tag in CR_LF_SOURCE_TAGS.items():
        # bytes.replace takes its arguments positionally only
        cr_lf_content = fx.CLASSED_RELEASE.files[source].replace(LF_BYTES, CR_LF_BYTES)
        release = classed_variant(tag=tag, changed={source: cr_lf_content})
        variant = Variant(case=f"{source}-with-cr-lf", release=release)
        refusals.append(Refusal(variant=variant, named=(source,), error=NAME_RELEASE_ERROR))
    return tuple(refusals)


def structured_source_refusals() -> Tuple[Refusal, ...]:
    """One variant of the classed release per refusal of `release.check_structured_source` (design D3 "Reading"):
    `BROKEN_SOURCE` taken out of its tree, then committed as a symlink and as a gitlink instead; each is refused with
    a `ReleaseError` whose message names every text of its `named`. The variants with entries only the index holds
    come last."""
    return (
        Refusal(
            variant=Variant(
                case="structured-source-absent",
                release=classed_variant(tag="v2001.04.01", changed={}, removed=(BROKEN_SOURCE,)),
            ),
            named=(BROKEN_SOURCE, BROKEN_SOURCE_TARGET, NOT_A_RELEASE_FILE_MARK),
            error=NAME_RELEASE_ERROR,
        ),
        Refusal(
            variant=Variant(
                case="structured-source-a-symlink",
                release=classed_variant(tag="v2001.04.02", changed={}, removed=(BROKEN_SOURCE,)),
                entries=(IndexEntry(mode=MODE_SYMLINK, path=BROKEN_SOURCE, data=LINK_TEXT),),
            ),
            named=(BROKEN_SOURCE, BROKEN_SOURCE_TARGET, SYMLINK_KIND, STRUCTURED_FILE_MARK),
            error=NAME_RELEASE_ERROR,
        ),
        Refusal(
            variant=Variant(
                case="structured-source-a-gitlink",
                release=classed_variant(tag="v2001.04.03", changed={}, removed=(BROKEN_SOURCE,)),
                entries=(IndexEntry(mode=MODE_GITLINK, path=BROKEN_SOURCE, object_id=GITLINK_COMMIT),),
            ),
            named=(BROKEN_SOURCE, BROKEN_SOURCE_TARGET, GITLINK_KIND, STRUCTURED_FILE_MARK),
            error=NAME_RELEASE_ERROR,
        ),
    )


def require_file_class(*, release_file: type) -> None:
    """`ReleaseFile` has the dataclass field `file_class` (design D2)."""
    names = [field.name for field in dataclasses.fields(release_file)]
    assert ATTRIBUTE_FILE_CLASS in names, f"ReleaseFile has no field {ATTRIBUTE_FILE_CLASS} (design D2): {names}"


def classed_expected_files(*, trees: Sequence[str], groups: Sequence[str]) -> List[ClassedFields]:
    """The classed release's literal target for `trees` and `groups`: the newer release's files, each with the class
    `fx.CLASSED_FILE_CLASSES` gives its install path."""
    return [
        (path, source, content, executable, fx.CLASSED_FILE_CLASSES[path])
        for path, source, content, executable in expected_files(tag=CLASSED_INSTALLS_AS, trees=trees, groups=groups)
    ]


def classed_fields(*, files: Any, release_file: type) -> List[ClassedFields]:
    """`files` as fields with each file's class, in their order; they are asserted `ReleaseFile` objects as
    `release_fields` asserts them."""
    plain = release_fields(files=files, file_class=release_file)
    return [
        (path, source, content, executable, item.file_class)
        for (path, source, content, executable), item in zip(plain, files)
    ]


def expected_structured(*, trees: Sequence[str]) -> SourceFields:
    """The classed release's literal structured sources read for `trees`: each target whose tree (design D3 "Trees")
    is `shared` or one of `trees`, with its release path and committed bytes."""
    read_trees = {fx.TREE_SHARED, *trees}
    return {target: entry for target, entry in fx.CLASSED_STRUCTURED.items() if STRUCTURED_TREES[target] in read_trees}


def structured_fields(*, items: Any, source_type: type) -> SourceFields:
    """`ReleaseTarget.structured` as install path to release path and content; it is asserted a list or a tuple of
    `StructuredSource` objects that each carry the three attributes, no install path twice."""
    assert isinstance(items, (list, tuple)), f"ReleaseTarget.structured is {type(items).__name__}, not a list or tuple"
    strays = [type(item).__name__ for item in items if not isinstance(item, source_type)]
    assert strays == [], f"ReleaseTarget.structured holds {strays}, not StructuredSource objects"
    lacking = sorted({name for item in items for name in STRUCTURED_SOURCE_ATTRIBUTES if not hasattr(item, name)})
    assert lacking == [], f"a StructuredSource carries no {lacking} (design D3 'Reading')"
    targets = [item.target for item in items]
    assert len(set(targets)) == len(targets), f"ReleaseTarget.structured names an install path twice: {targets}"
    return {item.target: (item.source, item.content) for item in items}


def classed_read(
    *, release_module: ModuleType, cache: Any, trees: Tuple[str, ...], groups: Tuple[str, ...]
) -> ClassedRead:
    """`read_target` of the classed release for `trees` and `groups`, its git processes recorded, and `read_release`
    for the same selection, outside the recording."""
    with fx.recording_processes() as record:
        target = release_module.read_target(cache=cache, tag=fx.CLASSED_TAG, trees=trees, groups=groups)
    files = release_module.read_release(cache=cache, tag=fx.CLASSED_TAG, trees=trees, groups=groups)
    return ClassedRead(trees=trees, groups=groups, record=record, target=target, files=files)


def classed_read_failures(*, read: ClassedRead, types: TargetTypes, cache_dir: Path) -> List[str]:
    """Each way one read of the classed release departs from the literal target: its files and their classes (D2),
    its structured sources (D3 "Trees"), `read_release`'s files, and the cache reads (D3 "Reading", AC-3.1)."""
    where = f"{fx.CLASSED_TAG}, trees {list(read.trees)}, groups {list(read.groups)}"
    target = read.target
    assert isinstance(target, types.target), f"read_target gave {type(target).__name__} for {where}, not ReleaseTarget"
    lacking = [name for name in TARGET_ATTRIBUTES if not hasattr(target, name)]
    assert lacking == [], f"read_target's ReleaseTarget for {where} carries no {lacking} (design D3 'Reading')"
    failures: List[str] = []
    files = classed_fields(files=target.files, release_file=types.release_file)
    expected = classed_expected_files(trees=read.trees, groups=read.groups)
    if files != expected:
        failures.append(f"read_target's files for {where} are {files}, not {expected} (design D2)")
    sources = structured_fields(items=target.structured, source_type=types.source)
    expected_sources = expected_structured(trees=read.trees)
    if sources != expected_sources:
        failures.append(f"read_target's structured sources for {where} are {sources}, not {expected_sources} (D3)")
    release_fields(files=read.files, file_class=types.release_file)
    if list(read.files) != list(target.files):
        failures.append(f"read_release for {where} gave {read.files}, not read_target(...).files {target.files}")
    read_sources = [source for _, source, _, _, _ in expected] + [source for source, _ in expected_sources.values()]
    batch = cache_read_failures(record=read.record, cache_dir=cache_dir, tag=fx.CLASSED_TAG, sources=read_sources)
    failures.extend(f"reading {where}: {failure}" for failure in batch)
    return failures


def read_target_outcome(
    *, release_module: ModuleType, errors: ModuleType, cache: Any, refusal: Refusal, named: Sequence[str]
) -> str:
    """`REFUSED` when `read_target` refuses the variant, read with every tree and the group, with `refusal.error` and
    a message that names each of `named`; `ACCEPTED` when it reads it, else how its error departs from that."""
    try:
        release_module.read_target(cache=cache, tag=refusal.variant.release.tag, trees=ALL_TREES, groups=ALL_GROUPS)
    except errors.InstallerError as error:
        message = str(error)
        if not isinstance(error, getattr(errors, refusal.error)):
            return f"{type(error).__name__}, not {refusal.error}: {message}"
        if not all(text in message for text in named):
            return f"{refusal.error} naming not all of {list(named)}: {message}"
        return REFUSED
    return ACCEPTED


def cr_lf_outcome(*, release_module: ModuleType, errors: ModuleType, cache: Any, refusal: Refusal) -> str:
    """`REFUSED` when `read_target` refuses the variant with `refusal.error` naming its source and `CR LF`, as
    `read_contents` refuses a file's blob; `ACCEPTED` when it reads it, else how its error departs from that."""
    return read_target_outcome(
        release_module=release_module,
        errors=errors,
        cache=cache,
        refusal=refusal,
        named=[*refusal.named, CR_LF_MARK],
    )


# --- Issue #169: the rewrite each file records (design D5) ------------------------------------------------------------


def require_rewrite(*, release_file: type) -> None:
    """`ReleaseFile` has the dataclass field `rewrite` (issue #169 design D5)."""
    names = [field.name for field in dataclasses.fields(class_or_instance=release_file)]
    assert ATTRIBUTE_REWRITE in names, f"ReleaseFile has no field {ATTRIBUTE_REWRITE} (issue #169 design D5): {names}"


def expected_rewrites(*, tag: str) -> Dict[str, RewritePairs]:
    """Each install path `tag` installs for every tree and the group, with the pairs its row applies: the Kiro
    rewrite's for the Kiro guide, none for every other file."""
    paths = [path for path, _, _, _ in expected_files(tag=tag, trees=ALL_TREES, groups=ALL_GROUPS)]
    return {path: RECORDED_REWRITES.get(path, NO_REWRITE) for path in paths}


# --- AC-1.1, AC-1.2: the files of each selection --------------------------------------------------------------------


def test_release_files_of_each_selection(tmp_path: Path) -> None:
    """AC-1.1, AC-1.2, design § Data flow "The target": `read_release` gives the shared rows' files, the present
    trees' and the chosen groups', each with its source, its rewritten content and its mode, sorted by install path."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=RELEASE_NAMES)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        cache = release_cache(git=git, project=project, source=framework.url, tags=TAGS)
        answers = {
            (tag, trees, groups): release_module.read_release(cache=cache, tag=tag, trees=trees, groups=groups)
            for tag in TAGS
            for trees in TREE_MIXES
            for groups in GROUP_CHOICES
        }
        file_class = release_module.ReleaseFile
    for (tag, trees, groups), files in answers.items():
        where = f"{tag}, trees {list(trees)}, groups {list(groups)}"
        read = release_fields(files=files, file_class=file_class)
        expected = expected_files(tag=tag, trees=trees, groups=groups)
        assert sorted(read) == expected, f"read_release gave {read} for {where}, not {expected}"
        assert read == expected, f"read_release's files for {where} are not sorted by install path: {read}"
        foreign = foreign_paths(trees=trees, paths=[path for path, _, _, _ in read])
        assert foreign == [], f"read_release for {where} gives paths of a tree that is not present (AC-1.2): {foreign}"


# --- AC-3.1: every object from the cache, the names on stdin --------------------------------------------------------


def test_release_read_from_the_cache(tmp_path: Path) -> None:
    """AC-3.1, design § Data flow "The target": a release reads in full from the cache alone, through one listing and
    two batches whose object names go on standard input, never on a command line."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    reads: Dict[str, Tuple[Any, Any]] = {}
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=RELEASE_NAMES)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        cache = release_cache(git=git, project=project, source=framework.url, tags=TAGS)
        framework.bare.rename(target=tmp_path / MOVED_SOURCE_NAME)
        for tag in TAGS:
            with fx.recording_processes() as record:
                files = release_module.read_release(cache=cache, tag=tag, trees=ALL_TREES, groups=ALL_GROUPS)
            reads[tag] = (record, files)
        file_class = release_module.ReleaseFile
    for tag, (record, files) in reads.items():
        expected = expected_files(tag=tag, trees=ALL_TREES, groups=ALL_GROUPS)
        read = release_fields(files=files, file_class=file_class)
        assert read == expected, f"read_release gave {read} for {tag} with the source moved away, not {expected}"
        sources = [source for _, source, _, _ in expected]
        cache_dir = cache_dir_of(project=project, source_form=framework.url)
        failures = cache_read_failures(record=record, cache_dir=cache_dir, tag=tag, sources=sources)
        assert failures == [], f"reading {tag}: {failures}"


# --- AC-1.1, AC-2.3: the releases the engine refuses ----------------------------------------------------------------


def test_release_refusals(tmp_path: Path) -> None:
    """AC-1.1, AC-2.3, design D5, D11 and § Security Considerations "Links in a release": a blob with CR LF, an
    install path of two blobs, an exact source the release lacks, a prefix that maps no blob, a link or gitlink under a
    row and a name the path rule refuses are each refused, naming the path at fault."""
    cases = refusals()
    framework = make_variants(tmp_path=tmp_path, variants=[case.variant for case in cases])
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=(NAME_READ_RELEASE,))
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR, NAME_RELEASE_ERROR))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        tags = [case.variant.release.tag for case in cases]
        cache = release_cache(git=git, project=project, source=framework.url, tags=tags)
        outcomes = [
            (
                case.variant.case,
                refusal_outcome(release_module=release_module, errors=errors, cache=cache, refusal=case),
            )
            for case in cases
        ]
    assert outcomes == [(case.variant.case, REFUSED) for case in cases]


# --- AC-1.1: what looks like a refusal and is not -------------------------------------------------------------------


def test_release_look_alikes_accepted(tmp_path: Path) -> None:
    """AC-1.1, design D5 and D11: a blob with a lone CR (no CR LF), two prefix rows into one directory whose blobs'
    names differ (D6's `.claude/docs/`), and a symlink no row maps are read, and give the literal files."""
    cases = look_alikes()
    framework = make_variants(tmp_path=tmp_path, variants=[case.variant for case in cases])
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=RELEASE_NAMES)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        tags = [case.variant.release.tag for case in cases]
        cache = release_cache(git=git, project=project, source=framework.url, tags=tags)
        outcomes = [
            (
                case.variant.case,
                accepted_outcome(
                    release_module=release_module, errors=errors, cache=cache, tag=case.variant.release.tag
                ),
            )
            for case in cases
        ]
    assert outcomes == [(case.variant.case, case.expected) for case in cases]


# --- Issue #170 AC-1.2, AC-4.1: the target's classes and structured sources -----------------------------------------


def test_read_target_reads_structured_sources(tmp_path: Path) -> None:
    """Issue #170 AC-1.2, AC-4.1, design D2 and D3 "Reading": `read_target` gives each file its row's class, a prefix
    row's on each file it maps, and the structured sources of the read trees, their blobs read in the files' batch;
    `read_release` gives `read_target(...).files`; a structured source with CR LF is refused naming it."""
    every_part = (fx.TREE_SHARED, *ALL_TREES, *ALL_GROUPS)
    mapped = sorted(fx.installed_files(tag=CLASSED_INSTALLS_AS, parts=every_part))
    classed_paths = sorted(fx.CLASSED_FILE_CLASSES)
    assert classed_paths == mapped, f"the fixture gives classes to {classed_paths}, not to every mapped path {mapped}"
    refusals = cr_lf_refusals()
    classed = Variant(case=CLASSED_CASE, release=fx.CLASSED_RELEASE)
    framework = make_variants(tmp_path=tmp_path, variants=[classed, *(refusal.variant for refusal in refusals)])
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=TARGET_NAMES)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR, NAME_RELEASE_ERROR))
        require_file_class(release_file=release_module.ReleaseFile)
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        tags = [fx.CLASSED_TAG, *(refusal.variant.release.tag for refusal in refusals)]
        cache = release_cache(git=git, project=project, source=framework.url, tags=tags)
        reads = [
            classed_read(release_module=release_module, cache=cache, trees=trees, groups=groups)
            for trees, groups in SELECTIONS
        ]
        outcomes = [
            (
                refusal.variant.case,
                cr_lf_outcome(release_module=release_module, errors=errors, cache=cache, refusal=refusal),
            )
            for refusal in refusals
        ]
        types = TargetTypes(
            target=release_module.ReleaseTarget,
            release_file=release_module.ReleaseFile,
            source=release_module.StructuredSource,
        )
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    failures = [
        failure for read in reads for failure in classed_read_failures(read=read, types=types, cache_dir=cache_dir)
    ]
    assert failures == [], LINE_FEED.join(failures)
    assert outcomes == [(refusal.variant.case, REFUSED) for refusal in refusals]


# --- verify-01 F-6: a structured source that is no file of the release (issue #170 D3 "Reading") -------------------


def test_read_target_refuses_a_structured_source_that_is_no_file(tmp_path: Path) -> None:
    """verify-01 F-6, mutants R1 and R2; issue #170 AC-1.2, design D3 "Reading": a structured item whose `source` the
    release's tree does not hold is refused with a `ReleaseError` naming the source, its target and `is not a file of
    the release` (mutant R1 drops that refusal, so the read goes on to the blob batch); one whose `source` the tree
    holds as a symlink or a gitlink is refused with one naming the source, its target, the kind and `a structured
    source is a file`, as a read row's link is refused (mutant R2 drops that refusal, so the entry is read as a
    blob)."""
    refusals = structured_source_refusals()
    framework = make_variants(tmp_path=tmp_path, variants=[refusal.variant for refusal in refusals])
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=(NAME_READ_TARGET,))
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR, NAME_RELEASE_ERROR))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        tags = [refusal.variant.release.tag for refusal in refusals]
        cache = release_cache(git=git, project=project, source=framework.url, tags=tags)
        outcomes = [
            (
                refusal.variant.case,
                read_target_outcome(
                    release_module=release_module, errors=errors, cache=cache, refusal=refusal, named=refusal.named
                ),
            )
            for refusal in refusals
        ]
    assert outcomes == [(refusal.variant.case, REFUSED) for refusal in refusals]


# --- Issue #169 AC-4, AC-5: the rewrite each file records (design D5) -------------------------------------------------


def test_release_file_records_its_rewrite(tmp_path: Path) -> None:
    """Issue #169 AC-4, AC-5, design D5 "Reading a base": `release_file` records on each `ReleaseFile` the pairs it
    applied, the Kiro rewrite's `(old, new)` pairs in the layout's order for the Kiro guide and `()` for every other
    file, so a base read later is rewritten as its file was."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        release_module = installer.module(name=RELEASE_MODULE, names=RELEASE_NAMES)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_rewrite(release_file=release_module.ReleaseFile)
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        cache = release_cache(git=git, project=project, source=framework.url, tags=TAGS)
        answers = {
            tag: release_module.read_release(cache=cache, tag=tag, trees=ALL_TREES, groups=ALL_GROUPS) for tag in TAGS
        }
        file_class = release_module.ReleaseFile
    for tag, files in answers.items():
        read = release_fields(files=files, file_class=file_class)
        expected = expected_rewrites(tag=tag)
        paths = [path for path, _, _, _ in read]
        assert paths == list(expected), f"read_release gave the install paths {paths} for {tag}, not {list(expected)}"
        assert fx.GUIDE_TARGET in expected, f"{tag} installs no Kiro guide {fx.GUIDE_TARGET} with every tree"
        recorded = {item.install_path: item.rewrite for item in files}
        assert recorded == expected, f"the files of {tag} record the rewrites {recorded}, not {expected} (design D5)"
