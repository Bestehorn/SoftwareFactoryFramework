"""Tests of the installer engine's bare cache, ``framework_installer.git.CacheGit`` (issue #168, ``tasks.md`` task 2.4;
AC-3.2, AC-3.3, AC-4.2; design D8 and § Git calls).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as the wrapper suites load
``github_wrapper_fixtures.py``. The engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body,
inside its ``pytest.MonkeyPatch.context()``, never at module level or in a pytest fixture (the ``tasks.md`` preamble).
Each test asserts every name it reads defined before it reads it, so a missing method fails it on an assertion.

What the tests read of ``framework_installer.git``, beside task 1.5's constructor ``CacheGit(*, root, cache)`` and its
``read_blobs(*, tag, paths)`` (design § Components names the class; D8, § Git calls and R2 §1 name the calls; the
signatures are these):

* ``CacheGit.ensure(*, root, common_dir, source)``, a class method: the ``CacheGit`` of the framework source
  ``source``'s own cache ``<common_dir>/framework-cache/<key>.git``, run from ``root``, ``<key>`` the first 16
  hexadecimal digits of the SHA-256 of the source as git is given it (``fx.cache_dir_for``). An absent cache is made
  with ``init --quiet --bare``, with an empty ``hooks-off/`` inside it; an existing one is kept (D8 "Cache", DL-013).
  ``ensure_release`` on it with another source raises ``errors.InstallerError`` before any git call.
* ``CacheGit.ensure_release(*, tag, source)``: the release ``tag`` in the cache. ``source`` is the framework source, a
  string: a URL, given to git as it is, or an existing directory, given as ``Path.resolve().as_uri()`` (D8 "Source
  refusals"). It fetches from it with R2 §1's refspecs, no ``+``, only when ``rev-parse --verify --quiet
  refs/tags/<tag>^{commit}`` fails, bounded by ``FETCH_TIMEOUT_SECONDS`` (D8 "Fetch"). A tag the cache still lacks
  after that fetch, and a tag whose commit ``refs/remotes/framework/main`` does not contain (``merge-base
  --is-ancestor``), raise ``errors.RefusedError``, whose message names the tag and never the source (D8 "Release
  check"). For a release it returns.
* ``CacheGit.list_tree(*, tag)``: the entries of ``ls-tree -r -z --full-tree refs/tags/<tag>``, each with ``mode``
  (the text git prints: ``100644``, ``100755``) and ``path`` (from the root of the tree).
* ``FETCH_TIMEOUT_SECONDS``: the fetch's bound, the ``timeout`` of its ``subprocess.run`` (§ Git calls "Process").

Rows:

* ``test_cache_is_bare`` (AC-3.2): ``ensure`` makes ``<git common dir>/framework-cache/<key>.git`` with one
  ``init --quiet --bare``. Before and after a fetch and a read, ``rev-parse --is-bare-repository`` prints ``true``, the
  cache holds no index, no linked worktree and no release path, ``hooks-off/`` is there and empty, and the project's
  files are unchanged. A second ``ensure`` keeps the fetched release.
* ``test_working_tree_never_read`` (AC-3.2): the source is the fixture's non-bare work repository, given as a
  directory, whose working tree and index were changed past the tag. The one fetch names the directory's file URL, and
  ``list_tree`` and ``read_blobs`` answer the committed tree and blobs.
* ``test_fetch_only_when_tag_absent`` (AC-3.3): for a tag the cache lacks the seam records one fetch and no other
  remote call. It fetches into the cache (its ``--git-dir``, its ``core.hooksPath`` at ``hooks-off/``) from the source,
  with § Git calls' options, exactly R2 §1's refspecs and no ``+``, bounded by ``FETCH_TIMEOUT_SECONDS``, and brings
  each ``v*`` tag's commit in. For that tag and another release the fetch brought, both cached, it records no remote
  call.
* ``test_each_source_has_its_own_cache`` (AC-3.3, DL-013): a second framework source that tags the same release on
  another commit gets its own cache: one fetch into it from that source, its tag's commit and not the first
  source's, the first source's release absent from it; the first source's cache refuses the second source.
* ``test_non_ancestor_tag_refused`` (AC-4.2): the side-branch tag, uncached and then cached, and a tag the source does
  not hold are each refused with ``RefusedError`` naming the tag and never the source; both releases on ``main`` are
  accepted.

Issue #169 (``tasks.md`` task 2.1; AC-2; design D3 "The candidates" and "Reading", § Testing Strategy "Git and cache")
reads, of a cache filled from the adoption framework of ``fx.make_adoption_framework`` (its own tags ``v2000.02.*``):

* ``CacheGit.release_tags(*, tag)``: the names of the release tags of the cache that order before ``tag`` by
  ``framework_update_check.release_tag_key`` and whose commits ``tag``'s commit contains (``for-each-ref --merged``).
* ``CacheGit.list_revision(*, revision)``: the entries of ``ls-tree -r -z --full-tree <revision>`` for any revision;
  ``list_tree(tag=...)`` is ``list_revision`` of ``refs/tags/<tag>``, its result unchanged.
* ``TreeEntry.object_id``: the object id of the entry, as ``rev-parse <revision>:<path>`` prints it.

Each row asserts the new method or field (``require_methods``, ``require_fields``) before it calls or reads it, so
before task 2.3 it fails on that assertion. Rows:

* ``test_release_tags_order_before_and_are_contained`` (AC-2): for each release of the adoption framework's ``main``,
  ``release_tags`` answers the releases of ``main`` before it, and makes no remote call. It never answers the given tag,
  the side-branch tag (which orders before the target and the release after it, on a commit neither contains) or a
  release after the given one, though the cache holds every one of them.
* ``test_list_revision_lists_a_commit`` (AC-2): ``list_revision`` of the untagged commit lists its tree, the newer
  release's paths and modes with the object ids ``rev-parse <commit>:<path>`` prints, its untagged hook's id other
  than the newer release's; ``list_revision`` of ``refs/tags/<target>`` equals ``list_tree`` of the target.
* ``test_tree_entry_carries_its_object_id`` (AC-2): for each release of ``main``, ``list_tree``'s entries are the
  release's committed paths and modes, each ``object_id`` equal to ``rev-parse refs/tags/<tag>:<path>``.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_cache.py`` (needs git on PATH; no
network).
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Tuple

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

# --- The engine's names (design § Components, D8) -------------------------------------------------------------------
GIT_MODULE = "git"
ERRORS_MODULE = "errors"
NAME_CACHE_GIT = "CacheGit"
NAME_FETCH_TIMEOUT = "FETCH_TIMEOUT_SECONDS"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_REFUSED_ERROR = "RefusedError"
METHOD_ENSURE = "ensure"
METHOD_ENSURE_RELEASE = "ensure_release"
METHOD_LIST_TREE = "list_tree"
METHOD_READ_BLOBS = "read_blobs"
CACHE_METHODS = (METHOD_ENSURE, METHOD_ENSURE_RELEASE, METHOD_LIST_TREE, METHOD_READ_BLOBS)
ENTRY_MODE = "mode"
ENTRY_PATH = "path"

# --- The cache (design D8 "Cache"; git-scm.com gitrepository-layout) ------------------------------------------------
HOOKS_OFF_DIR_NAME = "hooks-off"
INDEX_FILE_NAME = "index"
WORKTREES_DIR_NAME = "worktrees"
IS_BARE_REPOSITORY = ("rev-parse", "--is-bare-repository")
BARE_ANSWER = "true"
INIT_COMMAND = "init"
INIT_OPTIONS = ("--quiet", "--bare")

# --- The fetch (design D8 "Fetch", § Git calls "Calls"; R2 §1) ------------------------------------------------------
FETCH_COMMAND = "fetch"
FETCH_OPTIONS = ("--no-auto-gc", "--no-tags", "--quiet")
TAG_REFSPEC = "refs/tags/v*:refs/tags/v*"
MAIN_REFSPEC = "refs/heads/main:refs/remotes/framework/main"
REFSPECS: Tuple[str, ...] = (TAG_REFSPEC, MAIN_REFSPEC)
#: A refspec that starts with this forces the update (git-scm.com git-fetch, `<refspec>`); R2 §1 refuses it.
FORCE_MARK = "+"
HOOKS_PATH_KEY = "core.hookspath"
CONFIG_SEPARATOR = "="
KWARG_TIMEOUT = "timeout"
#: The git subcommands that talk to a remote repository.
REMOTE_COMMANDS = frozenset({FETCH_COMMAND, "ls-remote", "clone", "pull", "push", "remote"})
TAGS_PREFIX = "refs/tags/"

# --- The tree listing (git-scm.com git-ls-tree, OUTPUT FORMAT) ------------------------------------------------------
MODE_FILE = "100644"
MODE_EXECUTABLE = "100755"
PATH_SEPARATOR = "/"

# --- The working tree of the non-bare source, changed past the tag --------------------------------------------------
EDITED_TOOL = b"TOOL = 'edited in the working tree, never committed'\n"
STAGED_SOURCE = f"{fx.SCRIPTS_SOURCE_PREFIX}staged only.py"
STAGED = b"# staged in the index, never committed\n"
STAGE = ("add", "--")
STATUS_PORCELAIN = ("status", "--porcelain")
WORKING_TREE_READS = (fx.TOOL_SOURCE, fx.GUIDE_SOURCE, STAGED_SOURCE)
COMMITTED_ANSWERS: List[Optional[bytes]] = [fx.TOOL_NEWER, fx.GUIDE_NEWER, None]

# --- The refusal outcomes -------------------------------------------------------------------------------------------
ACCEPTED = "accepted"
REFUSED_NAMING_TAG = "RefusedError naming the tag"

# --- A second framework source (DL-013) -----------------------------------------------------------------------------
OTHER_FRAMEWORK_NAME = "other-framework"

# --- Issue #169: the adoption candidates (design D3 "The candidates" and "Reading") ---------------------------------
NAME_TREE_ENTRY = "TreeEntry"
METHOD_RELEASE_TAGS = "release_tags"
METHOD_LIST_REVISION = "list_revision"
ENTRY_OBJECT_ID = "object_id"
DESIGN_CACHE = "design D8"
DESIGN_CANDIDATES = "design D3 'The candidates'"
DESIGN_READING = "design D3 'Reading'"
REV_PARSE = "rev-parse"
#: `<revision>:<path>`, the object at `path` in `revision`'s tree (git-scm.com gitrevisions).
OBJECT_SEPARATOR = ":"
#: Each release of the adoption framework's `main` given to `release_tags`, and the tags it answers: the releases of
#: `main` that order before it, whose commits its commit contains. Never the given tag, never `ADOPTION_SIDE_TAG`, which
#: orders before the target and the release after it on a commit neither contains, and never a later release. The
#: fixture tags share one width, so their text order is their release order.
RELEASE_TAGS_BEFORE: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (fx.ADOPTION_OLDER_TAG, ()),
    (fx.ADOPTION_NEWER_TAG, (fx.ADOPTION_OLDER_TAG,)),
    (fx.ADOPTION_TARGET_TAG, (fx.ADOPTION_OLDER_TAG, fx.ADOPTION_NEWER_TAG)),
    (fx.ADOPTION_LATER_TAG, (fx.ADOPTION_OLDER_TAG, fx.ADOPTION_NEWER_TAG, fx.ADOPTION_TARGET_TAG)),
)


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def require_methods(*, owner: Any, names: Sequence[str], design: str = DESIGN_CACHE) -> None:
    for name in names:
        assert callable(getattr(owner, name, None)), f"{owner.__name__} defines no method {name} ({design})"


def require_fields(*, owner: Any, names: Sequence[str]) -> None:
    """Each of `names` is a field of the dataclass `owner`, so an entry carries it (design D3 "Reading")."""
    present = {field.name for field in dataclasses.fields(class_or_instance=owner)}
    missing = [name for name in names if name not in present]
    assert missing == [], f"{owner.__name__} has no field {missing} ({DESIGN_READING})"


def cache_dir_of(*, project: Any, source_form: str) -> Path:
    """Where D8 puts the cache of the source git is given as `source_form`, for a project that is not a linked
    worktree: `<root>/.git/framework-cache/<key>.git`."""
    return fx.cache_dir_for(common_dir=project.root / fx.GIT_DIR_NAME, source=source_form)


def ensure_cache(*, git: ModuleType, project: Any, source: str) -> Any:
    """`CacheGit.ensure` of `source` for `project`, its git common directory being `<root>/.git`; asserted a
    `CacheGit`."""
    cache = git.CacheGit.ensure(root=project.root, common_dir=project.root / fx.GIT_DIR_NAME, source=source)
    assert isinstance(cache, git.CacheGit), f"CacheGit.ensure returned {cache!r}, not a CacheGit"
    return cache


def in_cache(*, project: Any, cache_dir: Path, args: Sequence[str]) -> str:
    """One git command of the fixture against the cache, through `--git-dir`; a failure is an assertion."""
    return str(project.git(args=[f"{fx.GIT_DIR_OPTION}{cache_dir.as_posix()}", *args]))


def cached_commit(*, project: Any, cache_dir: Path, tag: str) -> str:
    """The commit the cache's `refs/tags/<tag>` names, peeled; a tag the cache lacks is an assertion."""
    revision = f"{TAGS_PREFIX}{tag}{fx.PEEL_TO_COMMIT}"
    return in_cache(project=project, cache_dir=cache_dir, args=[*fx.REV_PARSE_VERIFY, revision]).strip()


def bare_cache_failures(*, project: Any, cache_dir: Path) -> List[str]:
    """Each way the cache is not D8's bare repository: not bare, an index, a linked worktree, a release path checked
    out into it, or a `hooks-off/` that is missing or holds an entry."""
    if not cache_dir.is_dir():
        return [f"{cache_dir} is not a directory: the cache is not at <git common dir>/{fx.CACHE_DIR_NAME}/<key>.git"]
    failures: List[str] = []
    answer = in_cache(project=project, cache_dir=cache_dir, args=IS_BARE_REPOSITORY).strip()
    if answer != BARE_ANSWER:
        failures.append(f"rev-parse --is-bare-repository printed {answer!r}, not {BARE_ANSWER!r}")
    for name in (INDEX_FILE_NAME, WORKTREES_DIR_NAME):
        if (cache_dir / name).exists():
            failures.append(f"the cache holds {name}: git gave it a working tree")
    checked_out = sorted(
        {path.split(PATH_SEPARATOR)[0] for path in fx.OLDER_RELEASE.files if (cache_dir / path).exists()}
    )
    if checked_out:
        failures.append(f"the cache holds the release paths under {checked_out}")
    hooks_off = cache_dir / HOOKS_OFF_DIR_NAME
    if not hooks_off.is_dir():
        failures.append(f"{hooks_off} is not a directory")
    elif any(hooks_off.iterdir()):
        failures.append(f"{hooks_off} holds {sorted(entry.name for entry in hooks_off.iterdir())}, not nothing")
    return failures


def committed_tree(*, release: Any) -> Dict[str, str]:
    """The blobs `release` committed, path to the mode `ls-tree` prints for it."""
    return {path: MODE_EXECUTABLE if path in release.executable else MODE_FILE for path in release.files}


def listed_tree(*, listing: Sequence[Any]) -> Dict[str, str]:
    """`list_tree`'s entries as path to mode, each entry asserted to carry both and every path listed once."""
    assert all(hasattr(entry, ENTRY_MODE) and hasattr(entry, ENTRY_PATH) for entry in listing), (
        f"list_tree's entries {listing!r} do not each carry {ENTRY_MODE} and {ENTRY_PATH}"
    )
    tree = {str(entry.path): str(entry.mode) for entry in listing}
    assert len(tree) == len(listing), f"list_tree names a path twice: {listing!r}"
    return tree


def listed_objects(*, listing: Sequence[Any]) -> Dict[str, Tuple[str, str]]:
    """A listing's entries as path to mode and object id, every path listed once."""
    tree = {str(entry.path): (str(entry.mode), str(entry.object_id)) for entry in listing}
    assert len(tree) == len(listing), f"the listing names a path twice: {listing!r}"
    return tree


def object_ids_at(*, project: Any, cache_dir: Path, revision: str, paths: Sequence[str]) -> Dict[str, str]:
    """Path to the object id `rev-parse <revision>:<path>` prints in the cache, for each of `paths`, in one call."""
    names = [f"{revision}{OBJECT_SEPARATOR}{path}" for path in paths]
    answers = in_cache(project=project, cache_dir=cache_dir, args=[REV_PARSE, *names]).splitlines()
    assert len(answers) == len(names), f"rev-parse answered {answers} for {names}"
    return dict(zip(paths, answers))


def tag_revision(*, tag: str) -> str:
    """The revision of the tag `tag`, `refs/tags/<tag>`."""
    return f"{TAGS_PREFIX}{tag}"


def remote_calls(*, record: Any) -> List[Any]:
    """Every recorded git process whose subcommand talks to a remote repository."""
    return [call for call in record.git_processes() if call.git is not None and call.git.command in REMOTE_COMMANDS]


def same_path(*, given: Optional[str], expected: Path) -> bool:
    return given is not None and Path(given).resolve() == expected.resolve()


def hooks_paths(*, call: Any) -> List[str]:
    """The value of each `-c core.hooksPath=<value>` among a git call's global options (the key in any case)."""
    values: List[str] = []
    for setting in call.git.configs():
        key, _, value = str(setting).partition(CONFIG_SEPARATOR)
        if key.lower() == HOOKS_PATH_KEY:
            values.append(value)
    return values


def fetch_failures(*, call: Any, source_form: str, cache_dir: Path) -> List[str]:
    """Each way one recorded fetch breaks D8 "Fetch" and § Git calls: into the cache with its hooks off, from the
    source as git is given it, with the three options and exactly R2 §1's refspecs, none forced."""
    failures: List[str] = []
    arguments = list(call.git.arguments)
    operands = [argument for argument in arguments if not argument.startswith(fx.OPTION_PREFIX)]
    if not operands or operands[0] != source_form:
        failures.append(f"{call.argv} does not fetch from the source {source_form!r} (its first operand)")
    if sorted(operands[1:]) != sorted(REFSPECS):
        failures.append(f"{call.argv} fetches the refspecs {operands[1:]}, not exactly {list(REFSPECS)}")
    forced = [argument for argument in arguments if argument.startswith(FORCE_MARK)]
    if forced:
        failures.append(f"{call.argv} forces the refspecs {forced}")
    missing = [option for option in FETCH_OPTIONS if option not in arguments]
    if missing:
        failures.append(f"{call.argv} lacks the fetch options {missing}")
    if not same_path(given=call.git.option_value(prefix=fx.GIT_DIR_OPTION), expected=cache_dir):
        failures.append(f"{call.argv} does not fetch into {fx.GIT_DIR_OPTION}{cache_dir}")
    hooks = hooks_paths(call=call)
    if not hooks or not same_path(given=hooks[-1], expected=cache_dir / HOOKS_OFF_DIR_NAME):
        failures.append(f"{call.argv} does not set core.hooksPath to {cache_dir / HOOKS_OFF_DIR_NAME}")
    return failures


def fetch_timeouts(*, record: Any) -> List[Any]:
    """The `timeout` of each recorded `subprocess.run` of a git fetch."""
    return [
        call.kwargs.get(KWARG_TIMEOUT)
        for call in record.runs
        if call.git is not None and call.git.command == FETCH_COMMAND
    ]


def release_outcome(*, cache: Any, errors: ModuleType, tag: str, source: str, source_forms: Sequence[str]) -> str:
    """What `ensure_release` does with `tag`: `ACCEPTED`, `REFUSED_NAMING_TAG`, or how its error departs from that."""
    try:
        cache.ensure_release(tag=tag, source=source)
    except errors.InstallerError as error:
        message = str(error)
        if not isinstance(error, errors.RefusedError):
            return f"{type(error).__name__}, not {NAME_REFUSED_ERROR}: {message}"
        if any(form in message for form in source_forms):
            return f"{NAME_REFUSED_ERROR} naming the source: {message}"
        if tag not in message:
            return f"{NAME_REFUSED_ERROR} not naming the tag: {message}"
        return REFUSED_NAMING_TAG
    return ACCEPTED


# --- AC-3.2: the cache is bare --------------------------------------------------------------------------------------


def test_cache_is_bare(tmp_path: Path) -> None:
    """AC-3.2, design D8 "Cache": the cache is a bare repository at `<git common dir>/framework-cache/<key>.git` with
    an empty `hooks-off/`, and a fetch and a read into it create no working tree."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    before = fx.snapshot(root=project.root)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        with fx.recording_processes() as record:
            cache = ensure_cache(git=git, project=project, source=framework.url)
        inits = record.git_commands(command=INIT_COMMAND)
        assert len(inits) == 1, f"ensure made {len(inits)} git init calls: {[call.argv for call in inits]}"
        lacking = [option for option in INIT_OPTIONS if option not in inits[0].git.arguments]
        assert lacking == [], f"{inits[0].argv} lacks {lacking}: the cache is made with init --quiet --bare (D8)"
        assert bare_cache_failures(project=project, cache_dir=cache_dir) == []
        cache.ensure_release(tag=fx.OLDER_TAG, source=framework.url)
        listing = listed_tree(listing=cache.list_tree(tag=fx.OLDER_TAG))
        answers = cache.read_blobs(tag=fx.OLDER_TAG, paths=(fx.TOOL_SOURCE,))
        again = ensure_cache(git=git, project=project, source=framework.url)
        kept = again.read_blobs(tag=fx.OLDER_TAG, paths=(fx.TOOL_SOURCE,))
    assert listing == committed_tree(release=fx.OLDER_RELEASE), listing
    assert list(answers) == [fx.TOOL_OLDER], answers
    assert list(kept) == [fx.TOOL_OLDER], f"a second ensure lost the fetched release: {kept!r}"
    assert bare_cache_failures(project=project, cache_dir=cache_dir) == []
    assert fx.snapshot(root=project.root) == before, "the cache work changed a project file outside .git"


# --- AC-3.2: a source's working tree is never read ------------------------------------------------------------------


def test_working_tree_never_read(tmp_path: Path) -> None:
    """AC-3.2, § Git calls "What git reads": a non-bare source whose working tree and index changed past the tag is
    fetched from its repository, so the cache answers the committed tree and blobs."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    fx.write_bytes(path=framework.root / fx.TOOL_SOURCE, data=EDITED_TOOL)
    (framework.root / fx.GUIDE_SOURCE).unlink()
    fx.write_bytes(path=framework.root / STAGED_SOURCE, data=STAGED)
    framework.git(args=[*STAGE, STAGED_SOURCE])
    assert framework.git(args=STATUS_PORCELAIN).strip(), "the source's working tree holds no change past the tag"
    source = str(framework.root)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        cache = ensure_cache(git=git, project=project, source=source)
        with fx.recording_processes() as record:
            cache.ensure_release(tag=fx.NEWER_TAG, source=source)
            listing = listed_tree(listing=cache.list_tree(tag=fx.NEWER_TAG))
            answers = cache.read_blobs(tag=fx.NEWER_TAG, paths=WORKING_TREE_READS)
    fetches = record.git_commands(command=FETCH_COMMAND)
    assert len(fetches) == 1, f"{len(fetches)} fetches: {[call.argv for call in record.git_processes()]}"
    directory_url = framework.root.resolve().as_uri()
    cache_dir = cache_dir_of(project=project, source_form=directory_url)
    assert fetch_failures(call=fetches[0], source_form=directory_url, cache_dir=cache_dir) == []
    assert listing == committed_tree(release=fx.NEWER_RELEASE), f"list_tree answered {listing}"
    assert list(answers) == COMMITTED_ANSWERS, f"read_blobs answered {answers!r} for {WORKING_TREE_READS}"


# --- AC-3.3: a fetch only for a tag the cache lacks -----------------------------------------------------------------


def test_fetch_only_when_tag_absent(tmp_path: Path) -> None:
    """AC-3.3, design D8 "Fetch": one fetch from the source, with R2 §1's refspecs and no `+`, for a tag the cache
    lacks; none for a tag it holds."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT, NAME_FETCH_TIMEOUT))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        bound = git.FETCH_TIMEOUT_SECONDS
        assert isinstance(bound, (int, float)) and bound > 0, f"FETCH_TIMEOUT_SECONDS is {bound!r}, not a bound"
        cache = ensure_cache(git=git, project=project, source=framework.url)
        with fx.recording_processes() as uncached:
            cache.ensure_release(tag=fx.OLDER_TAG, source=framework.url)
        fetched = {tag: cached_commit(project=project, cache_dir=cache_dir, tag=tag) for tag in framework.commits}
        with fx.recording_processes() as cached:
            cache.ensure_release(tag=fx.OLDER_TAG, source=framework.url)
            cache.ensure_release(tag=fx.NEWER_TAG, source=framework.url)
    fetches = uncached.git_commands(command=FETCH_COMMAND)
    calls = [call.argv for call in uncached.git_processes()]
    assert len(fetches) == 1, f"{len(fetches)} fetches for the uncached tag {fx.OLDER_TAG}: {calls}"
    assert [call.argv for call in remote_calls(record=uncached)] == [fetches[0].argv], f"other remote calls: {calls}"
    assert fetch_failures(call=fetches[0], source_form=framework.url, cache_dir=cache_dir) == []
    assert fetch_timeouts(record=uncached) == [bound], "the fetch is not bounded by FETCH_TIMEOUT_SECONDS"
    assert fetched == framework.commits, "the fetch did not bring every release tag's commit into the cache"
    assert remote_calls(record=cached) == [], [call.argv for call in cached.git_processes()]


# --- AC-3.3, DL-013: each framework source has its own cache --------------------------------------------------------


def test_each_source_has_its_own_cache(tmp_path: Path) -> None:
    """AC-3.3, design D8 "Cache" (DL-013): a source that tags a release on another commit than the cached source is
    fetched into its own cache, so the release check reads that source's commit; the first cache refuses it."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    other = fx.make_framework(tmp_path=tmp_path, releases=(fx.NEWER_RELEASE,), name=OTHER_FRAMEWORK_NAME)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    assert other.commits[fx.NEWER_TAG] != framework.commits[fx.NEWER_TAG], "both sources tag one commit"
    first_dir = cache_dir_of(project=project, source_form=framework.url)
    second_dir = cache_dir_of(project=project, source_form=other.url)
    assert first_dir != second_dir, f"both sources' caches are {first_dir}"
    source_forms = (other.url, str(other.bare), other.bare.resolve().as_posix())
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR, NAME_REFUSED_ERROR))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        first = ensure_cache(git=git, project=project, source=framework.url)
        first.ensure_release(tag=fx.NEWER_TAG, source=framework.url)
        with fx.recording_processes() as record:
            second = ensure_cache(git=git, project=project, source=other.url)
            outcomes = [
                release_outcome(cache=second, errors=errors, tag=tag, source=other.url, source_forms=source_forms)
                for tag in (fx.OLDER_TAG, fx.NEWER_TAG)
            ]
        with fx.recording_processes() as refused:
            with pytest.raises(errors.InstallerError):
                first.ensure_release(tag=fx.NEWER_TAG, source=other.url)
    assert outcomes == [REFUSED_NAMING_TAG, ACCEPTED], f"the second source's cache answered {outcomes}"
    fetches = record.git_commands(command=FETCH_COMMAND)
    assert len(fetches) == 1, f"{len(fetches)} fetches: {[call.argv for call in record.git_processes()]}"
    assert fetch_failures(call=fetches[0], source_form=other.url, cache_dir=second_dir) == []
    assert cached_commit(project=project, cache_dir=second_dir, tag=fx.NEWER_TAG) == other.commits[fx.NEWER_TAG]
    assert cached_commit(project=project, cache_dir=first_dir, tag=fx.NEWER_TAG) == framework.commits[fx.NEWER_TAG]
    assert refused.git_processes() == [], [call.argv for call in refused.git_processes()]


# --- AC-4.2: a tag main does not contain is refused -----------------------------------------------------------------


def test_non_ancestor_tag_refused(tmp_path: Path) -> None:
    """AC-4.2, design D8 "Release check": a tag whose commit the source's `main` does not contain, and a tag the
    source does not hold, are each refused naming the tag; a release on `main` is accepted."""
    framework = fx.make_framework(tmp_path=tmp_path, releases=fx.FIXTURE_RELEASES)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    source_forms = (framework.url, str(framework.bare), framework.bare.resolve().as_posix())
    cases: Tuple[Tuple[str, str, str], ...] = (
        ("side-branch tag, uncached", fx.SIDE_TAG, REFUSED_NAMING_TAG),
        ("tag the source does not hold", fx.ABSENT_TAG, REFUSED_NAMING_TAG),
        ("older release on main", fx.OLDER_TAG, ACCEPTED),
        ("newer release on main", fx.NEWER_TAG, ACCEPTED),
        ("side-branch tag, cached", fx.SIDE_TAG, REFUSED_NAMING_TAG),
    )
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR, NAME_REFUSED_ERROR))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        cache = ensure_cache(git=git, project=project, source=framework.url)
        outcomes = [
            (
                case,
                release_outcome(cache=cache, errors=errors, tag=tag, source=framework.url, source_forms=source_forms),
            )
            for case, tag, _ in cases
        ]
    assert outcomes == [(case, expected) for case, _, expected in cases]


# --- Issue #169 AC-2: the release tags a release contains -----------------------------------------------------------


def test_release_tags_order_before_and_are_contained(tmp_path: Path) -> None:
    """Issue #169 AC-2, design D3 "The candidates": `release_tags` of a release answers the release tags of the cache
    that order before it and whose commits its commit contains: never the tag itself, the side-branch tag that orders
    before the target, or a release after it, though the cache holds each; it reads the cache alone."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT,))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        require_methods(owner=git.CacheGit, names=(METHOD_RELEASE_TAGS,), design=DESIGN_CANDIDATES)
        cache = ensure_cache(git=git, project=project, source=framework.url)
        cache.ensure_release(tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
        with fx.recording_processes() as record:
            answered = [(tag, list(cache.release_tags(tag=tag))) for tag, _ in RELEASE_TAGS_BEFORE]
    cached = {tag: cached_commit(project=project, cache_dir=cache_dir, tag=tag) for tag in framework.commits}
    assert cached == framework.commits, "the cache lacks a tag of the adoption framework: no exclusion is shown"
    names = [name for _, listed in answered for name in listed]
    assert all(isinstance(name, str) for name in names), f"release_tags answered {answered!r}, not tag names"
    expected = [(tag, list(before)) for tag, before in RELEASE_TAGS_BEFORE]
    assert [(tag, sorted(listed)) for tag, listed in answered] == expected, f"release_tags answered {answered}"
    assert remote_calls(record=record) == [], [call.argv for call in record.git_processes()]


# --- Issue #169 AC-2: a commit no tag names is listed ---------------------------------------------------------------


def test_list_revision_lists_a_commit(tmp_path: Path) -> None:
    """Issue #169 AC-2, design D3 "Reading": `list_revision` lists the tree of the adoption framework's untagged commit,
    each entry with its mode and the object id `rev-parse <commit>:<path>` prints; `list_revision` of
    `refs/tags/<tag>` is `list_tree(tag=<tag>)`."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    commit = framework.untagged_commit
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT, NAME_TREE_ENTRY))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        require_methods(owner=git.CacheGit, names=(METHOD_LIST_REVISION,), design=DESIGN_READING)
        require_fields(owner=git.TreeEntry, names=(ENTRY_OBJECT_ID,))
        cache = ensure_cache(git=git, project=project, source=framework.url)
        cache.ensure_release(tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
        listing = listed_objects(listing=cache.list_revision(revision=commit))
        by_tag = list(cache.list_revision(revision=tag_revision(tag=fx.ADOPTION_TARGET_TAG)))
        tree = list(cache.list_tree(tag=fx.ADOPTION_TARGET_TAG))
    newer = fx.ADOPTION_NEWER_RELEASE
    hook = fx.ADOPTION_UNTAGGED_HOOK_SOURCE
    at_commit = object_ids_at(project=project, cache_dir=cache_dir, revision=commit, paths=sorted(newer.files))
    at_newer = object_ids_at(project=project, cache_dir=cache_dir, revision=tag_revision(tag=newer.tag), paths=(hook,))
    assert at_commit[hook] != at_newer[hook], f"the untagged commit {commit} holds {newer.tag}'s {hook}"
    expected = {path: (mode, at_commit[path]) for path, mode in committed_tree(release=newer).items()}
    assert listing == expected, f"list_revision of the untagged commit {commit} answered {listing}"
    assert by_tag == tree, f"list_revision of {tag_revision(tag=fx.ADOPTION_TARGET_TAG)} is not list_tree's answer"


# --- Issue #169 AC-2: each tree entry carries its object id ---------------------------------------------------------


def test_tree_entry_carries_its_object_id(tmp_path: Path) -> None:
    """Issue #169 AC-2, design D3 "Reading": for each release of the adoption framework's `main`, `list_tree` answers
    the release's committed paths and modes, each entry's `object_id` the id `rev-parse refs/tags/<tag>:<path>`
    prints."""
    framework = fx.make_adoption_framework(tmp_path=tmp_path)
    project = fx.make_project(tmp_path=tmp_path, trees=(fx.TREE_CLAUDE,))
    cache_dir = cache_dir_of(project=project, source_form=framework.url)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        git = installer.module(name=GIT_MODULE, names=(NAME_CACHE_GIT, NAME_TREE_ENTRY))
        require_methods(owner=git.CacheGit, names=CACHE_METHODS)
        require_fields(owner=git.TreeEntry, names=(ENTRY_OBJECT_ID,))
        cache = ensure_cache(git=git, project=project, source=framework.url)
        cache.ensure_release(tag=fx.ADOPTION_TARGET_TAG, source=framework.url)
        listings = {
            release.tag: listed_objects(listing=cache.list_tree(tag=release.tag)) for release in framework.releases
        }
    expected: Dict[str, Dict[str, Tuple[str, str]]] = {}
    for release in framework.releases:
        ids = object_ids_at(
            project=project, cache_dir=cache_dir, revision=tag_revision(tag=release.tag), paths=sorted(release.files)
        )
        expected[release.tag] = {path: (mode, ids[path]) for path, mode in committed_tree(release=release).items()}
    differing = {tag: listing for tag, listing in listings.items() if listing != expected[tag]}
    assert differing == {}, f"list_tree's entries are not each path's mode and rev-parse object id: {differing}"
