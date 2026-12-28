"""Tests of the installer engine's lock files, ``framework_installer.lock`` (issue #168, ``tasks.md`` task 3.1; AC-2.1,
AC-2.2, AC-2.4, AC-3.5; design D1, D10 and § Lock and checksum file).

Loading: as in ``test_framework_installer_checksums.py``, the shared ``framework_installer_fixtures.py`` is loaded by
path at import, and the engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function (the
``tasks.md`` preamble). A missing engine module therefore fails each test on that assertion, and each name a test reads
is asserted defined before it is read. The module is pure (design § Components): no test here starts git.

What the tests read of ``framework_installer.lock`` (design § Components names the symbols; this is the interface task
3.4 builds):

* ``LOCK_PATH`` and ``CHECKSUM_PATH``: the lock JSON's and the checksum file's paths relative to the project root,
  ``/``-separated ``str``: ``config/framework-lock.json`` and ``config/framework-lock.sha256`` (D1).
* ``LOCK_FORMAT``: the one lock ``format`` the engine knows, the integer ``1``.
* ``FIELD_FORMAT``, ``FIELD_RELEASE_TAG``, ``FIELD_GROUPS``, ``FIELD_FILES``, ``FIELD_LEFT_TO_MERGE``: the lock JSON's
  member names, ``format``, ``release_tag``, ``groups``, ``files`` and ``left_to_merge`` (§ Lock and checksum file).
* ``Lock(*, release_tag, groups, files, digests, left_to_merge)``: one installation, built by keyword, with these five
  attributes. ``release_tag`` is the tag (``str``); ``groups`` the chosen groups and ``left_to_merge`` the install
  paths left to the update run's merge (each any collection of ``str``); ``files`` maps each install path to its
  source path in the release, and ``digests`` maps each install path to ``checksums.digest`` of its installed content
  (64 lower-case hexadecimal digits).
* ``render_lock(*, lock)``: the two lock files of ``lock``, a mapping of path relative to the root to the file's bytes,
  in write order: ``CHECKSUM_PATH`` first and ``LOCK_PATH`` last (§ Data flow, ``install`` step 4 and ``apply`` step
  3). The JSON is ``json.dumps(sort_keys=True, indent=2)`` of the five members plus LF, UTF-8 encoded, with ``groups``
  and ``left_to_merge`` sorted; the checksum file is one ``<hex>␠␠<path>`` LF line per ``files`` key, sorted by path
  (``checksums.render_checksums`` of ``digests``).
* ``read_lock(*, root)``: the ``Lock`` that ``root / LOCK_PATH`` and ``root / CHECKSUM_PATH`` hold. Without
  ``root / LOCK_PATH`` it raises ``errors.NoLockError``, the no-lock status of ``verify`` and ``status`` (D10). Every
  other refusal of § Lock and checksum file raises an ``errors.InstallerError`` that is not a ``NoLockError``, since
  ``verify`` exits with the error status, not the no-lock status, on a corrupt lock (AC-10.2).

Rows:

* ``test_lock_records_tag_paths_sources`` (AC-2.1): the fixture's dual install of the older release with the ``github``
  group, one path left to the merge, as a ``Lock``. The constants are D1's paths, format ``1`` and § Lock's member
  names. The rendered JSON's ``release_tag`` and ``files`` equal the fixture's literal (``OLDER_TAG``, and for each
  install path of ``INSTALLED`` its ``INSTALL_SOURCES`` source); the rendered checksum file is one line per install
  path with the test's own ``hashlib`` digest of its installed content; ``read_lock`` of the rendered files in a
  project root gives back the tag, the groups, the files, the digests and the path left to the merge.
* ``test_read_lock_refuses_mismatch`` (AC-2.2, § Lock and checksum file): lock files the test writes itself, not
  through ``render_lock``, in a temporary root. The valid pair is read. Each pair changed in one point is refused with
  an ``InstallerError`` that is not a ``NoLockError``: an extra checksum line, a missing one, a ``files`` key and a
  checksum line that are both ``../x``, a source path ``../x``, a ``format`` that is ``LOCK_FORMAT + 1``, is text or is
  absent, a ``left_to_merge`` path that is not a ``files`` key, and a missing checksum file. A missing lock JSON, with
  or without the checksum file, raises ``NoLockError``.
* ``test_lock_holds_no_url_or_hex`` (AC-2.4): the fixture lock's rendered files are UTF-8 text that ends in LF, with
  no CR and no NUL; neither holds ``://`` or ``@``; the JSON holds exactly § Lock's five members and no run of 40 or
  more hexadecimal digits, though each of the lock's digests is 64 of them (D1).
* ``test_render_is_byte_stable`` (AC-3.5): one lock built in two orders (``files``, ``digests``, ``groups`` and
  ``left_to_merge`` reversed), a non-ASCII path and paths with a space among its files, renders the same bytes both
  times, and they are the test's own ``json.dumps(sort_keys=True, indent=2)`` plus LF with sorted ``groups`` and
  ``left_to_merge``, and the test's own checksum file.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_lock.py`` (pure: no git, no network).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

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
LOCK_MODULE = "lock"
ERRORS_MODULE = "errors"
NAME_LOCK_PATH = "LOCK_PATH"
NAME_CHECKSUM_PATH = "CHECKSUM_PATH"
NAME_LOCK_FORMAT = "LOCK_FORMAT"
NAME_FIELD_FORMAT = "FIELD_FORMAT"
NAME_FIELD_RELEASE_TAG = "FIELD_RELEASE_TAG"
NAME_FIELD_GROUPS = "FIELD_GROUPS"
NAME_FIELD_FILES = "FIELD_FILES"
NAME_FIELD_LEFT_TO_MERGE = "FIELD_LEFT_TO_MERGE"
NAME_LOCK = "Lock"
NAME_READ_LOCK = "read_lock"
NAME_RENDER_LOCK = "render_lock"
NAME_INSTALLER_ERROR = "InstallerError"
NAME_NO_LOCK_ERROR = "NoLockError"
ERROR_NAMES = (NAME_INSTALLER_ERROR, NAME_NO_LOCK_ERROR)

# --- The lock files (design D1, § Lock and checksum file) -----------------------------------------------------------
LOCK_JSON_PATH = "config/framework-lock.json"
LOCK_CHECKSUM_PATH = "config/framework-lock.sha256"
#: Write order (§ Data flow, `install` step 4 and `apply` step 3): the checksum file first, the lock JSON last.
LOCK_FILES_IN_WRITE_ORDER = (LOCK_CHECKSUM_PATH, LOCK_JSON_PATH)
KNOWN_FORMAT = 1
JSON_FORMAT = "format"
JSON_RELEASE_TAG = "release_tag"
JSON_GROUPS = "groups"
JSON_FILES = "files"
JSON_LEFT_TO_MERGE = "left_to_merge"
LOCK_MEMBERS = frozenset({JSON_FORMAT, JSON_RELEASE_TAG, JSON_GROUPS, JSON_FILES, JSON_LEFT_TO_MERGE})
#: Each constant of the interface and the value D1 and § Lock and checksum file give it.
EXPECTED_CONSTANTS: Mapping[str, object] = {
    NAME_LOCK_PATH: LOCK_JSON_PATH,
    NAME_CHECKSUM_PATH: LOCK_CHECKSUM_PATH,
    NAME_LOCK_FORMAT: KNOWN_FORMAT,
    NAME_FIELD_FORMAT: JSON_FORMAT,
    NAME_FIELD_RELEASE_TAG: JSON_RELEASE_TAG,
    NAME_FIELD_GROUPS: JSON_GROUPS,
    NAME_FIELD_FILES: JSON_FILES,
    NAME_FIELD_LEFT_TO_MERGE: JSON_LEFT_TO_MERGE,
}
LOCK_NAMES = (*EXPECTED_CONSTANTS, NAME_LOCK, NAME_READ_LOCK, NAME_RENDER_LOCK)
JSON_INDENT = 2
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
LF = b"\n"
CR = b"\r"
CRLF = b"\r\n"
NUL = b"\x00"
#: The untagged `sha256sum` format's separator in text mode: a space, then the mode flag ` `.
DIGEST_SEPARATOR = "  "

# --- What the lock files never hold (AC-2.4, D1) --------------------------------------------------------------------
URL_SCHEME_SEPARATOR = "://"
USER_INFO_SEPARATOR = "@"
#: A run of 40 hexadecimal digits or more: a SHA-1 commit, or a SHA-256 digest (64).
HEX_RUN = re.compile(pattern=r"[0-9A-Fa-f]{40}")

# --- The paths the refusal cases add --------------------------------------------------------------------------------
EXTRA_TARGET = "scripts/extra.py"
EXTRA_CONTENT = b"EXTRA = 'not in the lock'\n"
#: The path that leaves the root, as a `files` key and checksum path, or as a source path (§ Security).
ESCAPING_PATH = "../x"
GROUP_STEWARD = "steward"
NON_ASCII_NAME = "r\u00e8gles.md"
NON_ASCII_TARGET = f"{fx.CLAUDE_RULES_TARGET}{NON_ASCII_NAME}"
NON_ASCII_SOURCE = f"{fx.RULES_PREFIX}{NON_ASCII_NAME}"
NON_ASCII_CONTENT = "# R\u00e8gles\n".encode(encoding=TEXT_ENCODING)
ALL_PARTS = (fx.TREE_SHARED, fx.GROUP_GITHUB, fx.TREE_CLAUDE, fx.TREE_KIRO)

# --- One read's outcome ---------------------------------------------------------------------------------------------
ACCEPTED = "accepted"
REFUSED = "refused"
NO_LOCK = "no lock"
RAISED = "raised {name}: {error}"
PROJECT_DIR = "project"


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def lf_reading(*, data: bytes) -> bytes:
    """`data` with each CR LF read as LF (design D11, the reading of `test/test_toolchain_integrity.py`)."""
    return data.replace(CRLF, LF)


def sha256_hex(*, data: bytes) -> str:
    """The SHA-256 of `data` as lower-case hexadecimal digits, the form `sha256sum` prints."""
    hasher = hashlib.sha256()
    hasher.update(data)
    return hasher.hexdigest()


def checksum_file(*, digests: Mapping[str, str]) -> bytes:
    """The checksum file the test builds itself: `<hex>␠␠<path>` and LF for each path, sorted by path, as UTF-8."""
    return b"".join(
        f"{digests[path]}{DIGEST_SEPARATOR}{path}{LINE_FEED}".encode(encoding=TEXT_ENCODING) for path in sorted(digests)
    )


def lock_json(*, document: Mapping[str, Any]) -> bytes:
    """The lock JSON the test builds itself: `json.dumps(sort_keys=True, indent=2)` plus LF, as UTF-8."""
    return (json.dumps(obj=document, sort_keys=True, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


@dataclass(frozen=True)
class LockLiteral:
    """A lock the test states itself: the tag, the groups, each install path's source and installed content, and the
    install paths left to the merge, in the order given."""

    release_tag: str
    groups: Tuple[str, ...]
    files: Mapping[str, str]
    contents: Mapping[str, bytes]
    left_to_merge: Tuple[str, ...]

    def digests(self) -> Dict[str, str]:
        """Each install path's digest: the SHA-256 of its installed content with CR LF read as LF."""
        return {path: sha256_hex(data=lf_reading(data=self.contents[path])) for path in self.files}

    def document(self) -> Dict[str, Any]:
        """The lock JSON's members (§ Lock and checksum file), `groups` and `left_to_merge` sorted."""
        return {
            JSON_FORMAT: KNOWN_FORMAT,
            JSON_RELEASE_TAG: self.release_tag,
            JSON_GROUPS: sorted(self.groups),
            JSON_FILES: dict(self.files),
            JSON_LEFT_TO_MERGE: sorted(self.left_to_merge),
        }

    def in_reverse_order(self) -> LockLiteral:
        """The same lock with every mapping and collection in the reverse order."""
        return LockLiteral(
            release_tag=self.release_tag,
            groups=tuple(reversed(self.groups)),
            files=dict(reversed(list(self.files.items()))),
            contents=dict(reversed(list(self.contents.items()))),
            left_to_merge=tuple(reversed(self.left_to_merge)),
        )

    def build(self, *, lock_module: ModuleType) -> Any:
        """This lock as the engine's `Lock`, its mappings and collections in this literal's order."""
        digests = self.digests()
        return lock_module.Lock(
            release_tag=self.release_tag,
            groups=self.groups,
            files=dict(self.files),
            digests={path: digests[path] for path in self.files},
            left_to_merge=self.left_to_merge,
        )


def fixture_literal() -> LockLiteral:
    """The fixture's dual install of the older release with the `github` group, one path left to the merge."""
    contents = fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)
    return LockLiteral(
        release_tag=fx.OLDER_TAG,
        groups=(fx.GROUP_GITHUB,),
        files={path: fx.INSTALL_SOURCES[path] for path in contents},
        contents=contents,
        left_to_merge=(fx.HOUSE_RULES_TARGET,),
    )


def ordering_literal() -> LockLiteral:
    """The fixture's dual install of the newer release plus a non-ASCII path, with two groups and three paths left to
    the merge, none of its collections in sorted order."""
    contents = fx.installed_files(tag=fx.NEWER_TAG, parts=ALL_PARTS)
    contents[NON_ASCII_TARGET] = NON_ASCII_CONTENT
    sources = {**fx.INSTALL_SOURCES, NON_ASCII_TARGET: NON_ASCII_SOURCE}
    return LockLiteral(
        release_tag=fx.NEWER_TAG,
        groups=(GROUP_STEWARD, fx.GROUP_GITHUB),
        files={path: sources[path] for path in contents},
        contents=contents,
        left_to_merge=(fx.AGENT_TARGET, fx.UTIL_TARGET, NON_ASCII_TARGET),
    )


# --- The lock files on disk -----------------------------------------------------------------------------------------


def write_lock_files(*, root: Path, json_data: Optional[bytes], checksum_data: Optional[bytes]) -> None:
    """The lock JSON and the checksum file at their D1 paths under `root`, each left out when its data is None."""
    root.mkdir(parents=True, exist_ok=True)
    if json_data is not None:
        fx.write_bytes(path=root / LOCK_JSON_PATH, data=json_data)
    if checksum_data is not None:
        fx.write_bytes(path=root / LOCK_CHECKSUM_PATH, data=checksum_data)


def write_rendered(*, root: Path, rendered: Mapping[str, bytes]) -> None:
    """`render_lock`'s files under `root`, each at the relative path it is keyed by."""
    root.mkdir(parents=True, exist_ok=True)
    for relative, data in rendered.items():
        fx.write_bytes(path=root / relative, data=data)


def with_member(*, document: Mapping[str, Any], name: str, value: object) -> Dict[str, Any]:
    """`document` with the member `name` set to `value`."""
    changed = dict(document)
    changed[name] = value
    return changed


def without_member(*, document: Mapping[str, Any], name: str) -> Dict[str, Any]:
    """`document` without the member `name`."""
    changed = dict(document)
    del changed[name]
    return changed


def with_file(*, document: Mapping[str, Any], target: str, source: str) -> Dict[str, Any]:
    """`document` with one more `files` entry, `target` from `source`."""
    return with_member(document=document, name=JSON_FILES, value={**document[JSON_FILES], target: source})


def refused_pairs(*, literal: LockLiteral) -> Tuple[Tuple[str, Optional[bytes], Optional[bytes]], ...]:
    """Each lock-file pair § Lock and checksum file refuses as corrupt, by case: the valid pair changed in one point
    (the lock JSON's bytes, the checksum file's bytes, None for a missing file)."""
    document = literal.document()
    digests = literal.digests()
    extra_digest = sha256_hex(data=EXTRA_CONTENT)
    first_target = sorted(digests)[0]
    valid_json = lock_json(document=document)
    valid_checksums = checksum_file(digests=digests)
    with_extra_line = checksum_file(digests={**digests, EXTRA_TARGET: extra_digest})
    return (
        ("extra-checksum-line", valid_json, with_extra_line),
        (
            "missing-checksum-line",
            valid_json,
            checksum_file(digests={path: value for path, value in digests.items() if path != first_target}),
        ),
        (
            "escaping-install-path",
            lock_json(document=with_file(document=document, target=ESCAPING_PATH, source=fx.UNMAPPED_SOURCE)),
            checksum_file(digests={**digests, ESCAPING_PATH: extra_digest}),
        ),
        (
            "escaping-source-path",
            lock_json(document=with_file(document=document, target=EXTRA_TARGET, source=ESCAPING_PATH)),
            with_extra_line,
        ),
        (
            "unknown-format",
            lock_json(document=with_member(document=document, name=JSON_FORMAT, value=KNOWN_FORMAT + 1)),
            valid_checksums,
        ),
        (
            "format-as-text",
            lock_json(document=with_member(document=document, name=JSON_FORMAT, value=str(KNOWN_FORMAT))),
            valid_checksums,
        ),
        ("no-format", lock_json(document=without_member(document=document, name=JSON_FORMAT)), valid_checksums),
        (
            "left-to-merge-not-a-file",
            lock_json(
                document=with_member(
                    document=document,
                    name=JSON_LEFT_TO_MERGE,
                    value=sorted([*document[JSON_LEFT_TO_MERGE], EXTRA_TARGET]),
                )
            ),
            valid_checksums,
        ),
        ("no-checksum-file", valid_json, None),
    )


def no_lock_pairs(*, literal: LockLiteral) -> Tuple[Tuple[str, Optional[bytes], Optional[bytes]], ...]:
    """Each lock-file pair without the lock JSON, by case: the project holds no lock (D10, `errors.NoLockError`)."""
    return (
        ("no-lock-files", None, None),
        ("checksum-file-only", None, checksum_file(digests=literal.digests())),
    )


def read_outcome(*, lock_module: ModuleType, errors: ModuleType, root: Path) -> str:
    """`NO_LOCK` for a `NoLockError`, `REFUSED` for any other `InstallerError`, `ACCEPTED` when `read_lock` reads the
    lock, else what it raised."""
    try:
        lock_module.read_lock(root=root)
    except errors.NoLockError:
        return NO_LOCK
    except errors.InstallerError:
        return REFUSED
    except Exception as error:
        return RAISED.format(name=type(error).__name__, error=error)
    return ACCEPTED


def read_back(*, lock: Any) -> Tuple[str, List[str], Dict[str, str], Dict[str, str], List[str]]:
    """A `Lock`'s five attributes, its collections sorted."""
    return (
        lock.release_tag,
        sorted(lock.groups),
        dict(lock.files),
        dict(lock.digests),
        sorted(lock.left_to_merge),
    )


def expected_read_back(*, literal: LockLiteral) -> Tuple[str, List[str], Dict[str, str], Dict[str, str], List[str]]:
    return (
        literal.release_tag,
        sorted(literal.groups),
        dict(literal.files),
        literal.digests(),
        sorted(literal.left_to_merge),
    )


def rendered_files(*, rendered: Mapping[str, bytes]) -> List[str]:
    """The paths `render_lock` gave, in its order."""
    return list(rendered)


def text_defects(*, name: str, data: bytes) -> List[str]:
    """How `data` falls short of a committed text file (AC-2.4): UTF-8, ending in LF, with no CR and no NUL."""
    defects: List[str] = []
    try:
        data.decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError as error:
        defects.append(f"{name} is not UTF-8: {error}")
    if not data.endswith(LF):
        defects.append(f"{name} does not end in a line feed")
    if CR in data:
        defects.append(f"{name} holds a carriage return")
    if NUL in data:
        defects.append(f"{name} holds a NUL byte")
    return defects


def leaks(*, name: str, data: bytes, forbidden: Sequence[str]) -> List[str]:
    """Each of `forbidden` that `data`, read as UTF-8, holds."""
    text = data.decode(encoding=TEXT_ENCODING, errors=fx.DECODE_ERRORS)
    return [f"{name} holds {needle!r}" for needle in forbidden if needle in text]


# --- AC-2.1: the lock records the tag, the install paths and their sources ------------------------------------------


def test_lock_records_tag_paths_sources(tmp_path: Path) -> None:
    """AC-2.1, D1, § Lock and checksum file: the rendered lock's `release_tag` and `files` are the fixture's literal,
    its checksum file holds each install path's digest, and `read_lock` reads the same lock back."""
    literal = fixture_literal()
    root = tmp_path / PROJECT_DIR
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=LOCK_NAMES)
        constants = {name: getattr(lock_module, name) for name in EXPECTED_CONSTANTS}
        rendered = lock_module.render_lock(lock=literal.build(lock_module=lock_module))
        order = rendered_files(rendered=rendered)
        assert order == list(LOCK_FILES_IN_WRITE_ORDER), f"render_lock gave the files {order}"
        write_rendered(root=root, rendered=rendered)
        read = read_back(lock=lock_module.read_lock(root=root))
    assert constants == dict(EXPECTED_CONSTANTS), f"the lock constants are {constants}"
    document = json.loads(rendered[LOCK_JSON_PATH].decode(encoding=TEXT_ENCODING))
    assert document[JSON_RELEASE_TAG] == fx.OLDER_TAG, f"the lock records the tag {document[JSON_RELEASE_TAG]!r}"
    expected_files = {path: fx.INSTALL_SOURCES[path] for path in fx.installed_files(tag=fx.OLDER_TAG, parts=ALL_PARTS)}
    assert document[JSON_FILES] == expected_files, f"the lock records the files {document[JSON_FILES]}"
    expected_checksums = checksum_file(digests=literal.digests())
    assert rendered[LOCK_CHECKSUM_PATH] == expected_checksums, (
        f"the checksum file is {rendered[LOCK_CHECKSUM_PATH]!r}, not {expected_checksums!r}"
    )
    expected = expected_read_back(literal=literal)
    assert read == expected, f"read_lock read back {read}, not {expected}"


# --- AC-2.2: read_lock refuses lock files that do not match ---------------------------------------------------------


def test_read_lock_refuses_mismatch(tmp_path: Path) -> None:
    """AC-2.2, § Lock and checksum file, D10: `read_lock` reads the valid pair, refuses each pair changed in one point
    with an `InstallerError` that is not a `NoLockError`, and raises `NoLockError` without the lock JSON."""
    literal = fixture_literal()
    valid_root = tmp_path / ACCEPTED
    write_lock_files(
        root=valid_root,
        json_data=lock_json(document=literal.document()),
        checksum_data=checksum_file(digests=literal.digests()),
    )
    refused_roots: Dict[str, Path] = {}
    for case, json_data, checksum_data in refused_pairs(literal=literal):
        refused_roots[case] = tmp_path / case
        write_lock_files(root=refused_roots[case], json_data=json_data, checksum_data=checksum_data)
    no_lock_roots: Dict[str, Path] = {}
    for case, json_data, checksum_data in no_lock_pairs(literal=literal):
        no_lock_roots[case] = tmp_path / case
        write_lock_files(root=no_lock_roots[case], json_data=json_data, checksum_data=checksum_data)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_READ_LOCK,))
        errors = installer.module(name=ERRORS_MODULE, names=ERROR_NAMES)
        valid = read_outcome(lock_module=lock_module, errors=errors, root=valid_root)
        refusals = {
            case: read_outcome(lock_module=lock_module, errors=errors, root=root)
            for case, root in refused_roots.items()
        }
        absences = {
            case: read_outcome(lock_module=lock_module, errors=errors, root=root)
            for case, root in no_lock_roots.items()
        }
    assert valid == ACCEPTED, f"read_lock did not read the valid lock files: {valid}"
    not_refused = {case: outcome for case, outcome in refusals.items() if outcome != REFUSED}
    assert not_refused == {}, (
        f"read_lock did not refuse these lock files with an InstallerError other than NoLockError: {not_refused}"
    )
    not_no_lock = {case: outcome for case, outcome in absences.items() if outcome != NO_LOCK}
    assert not_no_lock == {}, f"read_lock did not raise NoLockError without {LOCK_JSON_PATH}: {not_no_lock}"


# --- AC-2.4: no credential, no URL, no commit -----------------------------------------------------------------------


def test_lock_holds_no_url_or_hex() -> None:
    """AC-2.4, D1: both lock files are committed text; neither holds a URL separator or user information, and the
    JSON holds § Lock's five members and no hexadecimal run of a commit or a digest."""
    literal = fixture_literal()
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK))
        rendered = lock_module.render_lock(lock=literal.build(lock_module=lock_module))
        order = rendered_files(rendered=rendered)
    assert sorted(order) == sorted(LOCK_FILES_IN_WRITE_ORDER), f"render_lock gave the files {order}"
    defects = [defect for name in order for defect in text_defects(name=name, data=rendered[name])]
    assert defects == [], f"the lock files are not committed text: {defects}"
    found = [
        leak
        for name in order
        for leak in leaks(name=name, data=rendered[name], forbidden=(URL_SCHEME_SEPARATOR, USER_INFO_SEPARATOR))
    ]
    assert found == [], f"the lock files hold a URL or its user information: {found}"
    text = rendered[LOCK_JSON_PATH].decode(encoding=TEXT_ENCODING)
    members = sorted(json.loads(text))
    assert members == sorted(LOCK_MEMBERS), f"the lock JSON holds the members {members}"
    runs = HEX_RUN.findall(text)
    assert runs == [], f"the lock JSON holds hexadecimal runs of a commit or a digest: {runs}"


# --- AC-3.5: the same lock gives the same bytes ---------------------------------------------------------------------


def test_render_is_byte_stable() -> None:
    """AC-3.5, § Lock and checksum file: a lock renders `json.dumps(sort_keys=True, indent=2)` plus LF with sorted
    `groups` and `left_to_merge`, and its sorted checksum file, whatever the order it was built in."""
    literal = ordering_literal()
    reverse = literal.in_reverse_order()
    assert list(reverse.files) != list(literal.files), "the reversed literal holds its files in the same order"
    unsorted = [
        list(literal.groups) != sorted(literal.groups),
        list(literal.left_to_merge) != sorted(literal.left_to_merge),
    ]
    assert all(unsorted), "the literal's groups and left_to_merge must be out of sorted order to test the sort"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK))
        forward_files = dict(lock_module.render_lock(lock=literal.build(lock_module=lock_module)))
        reverse_files = dict(lock_module.render_lock(lock=reverse.build(lock_module=lock_module)))
    expected = {
        LOCK_CHECKSUM_PATH: checksum_file(digests=literal.digests()),
        LOCK_JSON_PATH: lock_json(document=literal.document()),
    }
    assert forward_files == expected, f"render_lock gave {forward_files!r}, not {expected!r}"
    assert reverse_files == forward_files, (
        f"the same lock built in the reverse order renders {reverse_files!r}, not {forward_files!r}"
    )
