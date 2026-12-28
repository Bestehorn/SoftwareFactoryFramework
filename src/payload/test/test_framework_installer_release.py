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

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_release.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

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
