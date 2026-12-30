"""Tests of the installer engine's lock files, ``framework_installer.lock`` (issue #168, ``tasks.md`` task 3.1; AC-2.1,
AC-2.2, AC-2.4, AC-3.5; design D1, D10 and § Lock and checksum file), and its class records (issue #170, ``tasks.md``
tasks 2.1 and 3.4; AC-1.1, AC-1.5, AC-7.1, UB-3, UB-4; design D1, D7 "Shape" and "Recording", D9 ``own``,
§ Correctness Properties AC-1.1, AC-1.5 and AC-7.1).

Loading: as in ``test_framework_installer_checksums.py``, the shared ``framework_installer_fixtures.py`` is loaded by
path at import, and the engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body, inside its
``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function (the
``tasks.md`` preamble). A missing engine module therefore fails each test on that assertion, and each name a test reads
is asserted defined before it is read; a row of issue #170 asserts each ``Lock`` field and constant task 2.5 adds
before it passes or reads one (``dataclasses.fields(Lock)``, ``hasattr``). The module is pure (design § Components): no
test here starts git, since ``plan``, ``apply`` and ``verify`` refuse a lock ``read_lock`` refuses before their first
git process (#168 D8 "Order"), and ``own`` starts no process (D9 ``own``).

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

What the rows of issue #170 read (design D1 and D7; the interface task 2.5 builds):

* ``FIELD_CLASSES``, ``FIELD_REASONS``, ``FIELD_OVERLAYS`` and ``FIELD_FRAMEWORK_ENTRIES``: the lock JSON's four
  optional members, ``classes``, ``reasons``, ``overlays`` and ``framework_entries``.
* ``Lock`` keeps its five fields first, in their order, and gains after them ``classes`` (install path to class),
  ``reasons`` (install path to reason), ``overlays`` (``overlays.Overlay`` items in the lock's order) and
  ``framework_entries`` (structured install path to its entry identities, each a tuple of strings), each with an
  empty default; ``Lock.class_of(path=...)`` gives the recorded class, and ``managed`` for a path without one (UB-3).
* ``render_lock`` writes each of the four members only when it is not empty, into the same
  ``json.dumps(sort_keys=True, indent=2)`` plus LF: ``classes`` and ``reasons`` as objects, ``overlays`` as a list of
  objects that hold ``path``, ``kind`` and the kind's members (D7 "Shape"), and ``framework_entries`` as an object of
  install path to a list of identities, each a list of strings. The checksum file keeps one line per ``files`` key.
  ``read_lock`` reads each member when present, an absent one as empty, and refuses a lock that breaks a rule of D1
  "Rules" with one ``InstallerError`` that is neither a ``NoLockError`` nor a ``RefusedError``, whose message names
  the offending path and text (``plan``, ``apply`` and ``verify`` log it and exit 1, AC-1.5).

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

The rows of issue #170:

* ``test_lock_round_trips_class_records`` (AC-1.1, AC-7.1; § Correctness Properties AC-1.1, AC-7.1): Hypothesis over
  locks whose ``files`` keys take a class other than ``structured``, whose ``framework_entries`` keys are among D3's
  three paths with the class ``structured`` or ``project`` and identities of their format's shape (sorted, each once),
  with a reason for exactly the ``project`` paths and overlays of the four kinds, and the valid lock of the refusal
  rows as an example. ``render_lock`` gives the test's own checksum file and its own JSON of the members, the four
  optional ones present only when not empty; ``read_lock`` of those files gives back every field, each collection
  compared item by item in its order and each mapping as a dict (``read_lock(render_lock(lock)) == lock``);
  ``classes`` holds exactly one class per recorded path, and ``class_of`` gives it.
* ``test_read_lock_refuses_unknown_class_or_kind`` (AC-1.5; D1 "Rules", D7 "Shape"): parametrized over the valid lock
  changed in one point: an unknown class, an unknown kind, a missing kind member, an extra member, a CR in an overlay
  string, a ``project`` path without a reason, a reason for a path that is not ``project``, a class for a path the
  lock does not record, and ``structured`` on a ``files`` key. The valid lock is read. Each changed one is refused by
  ``read_lock`` with an ``InstallerError`` that is neither a ``NoLockError`` nor a ``RefusedError``, its message naming
  the case's texts (the offending path, and the offending class, kind, member, ``CR``, ``reason`` or ``structured``);
  ``plan``, ``apply``, ``verify`` and ``verify --offline``, run in process through ``cli.main`` from that directory,
  each exit 1 with those texts in their reasons. So does ``own PATH --reason TEXT`` (task 3.4) of a path the lock
  records, with a text that is not blank, since its first step is ``read_lock`` (D9 ``own`` step 1); it is checked by
  its own assertion after the four legs above. For the unknown class and the unknown kind, § Correctness Properties
  AC-1.5: Hypothesis over strings that are none of the six classes, and kinds that are none of the four: ``read_lock``
  raises an ``InstallerError``, never a ``NoLockError`` or a ``RefusedError``.
* ``test_lock_without_class_records_renders_today`` (UB-3, UB-4; D1 "Members"): a ``Lock`` built with its five fields
  alone, and one with the four class records empty, both render #168's literal bytes; ``read_lock`` of those bytes
  gives four empty records and ``class_of`` ``managed`` for every ``files`` key.
* ``test_read_lock_refuses_each_rule`` (verify-01 finding F-5, mutants L1 to L8; AC-1.5; D1 "Rules", D4): parametrized
  over a valid lock (``fixture_literal`` without class records, or ``base_record``) changed so that it breaks exactly
  one rule, each case id led by the mutant that drops that rule's check: ``classes`` not an object, ``reasons`` with a
  value that is no text (L1), an ``overlays`` item that is no object (L2), ``framework_entries`` not an object (L3), a
  blank reason (L4), a ``framework_entries`` key that is a ``files`` key too (L5), one that is none of D3's three paths
  (L6), a ``CLAUDE.md`` identity of two strings (L7), and one whose class is ``tolerant`` (L8). The valid lock is read;
  the changed one is refused by ``read_lock`` with an ``InstallerError`` that is neither a ``NoLockError`` nor a
  ``RefusedError``, whose details are one problem line naming the case's texts. With the rule's check dropped, the
  changed lock breaks no rule, so ``read_lock`` reads it.

Issue #171 (``tasks.md`` task 2.1; AC-5.2, UB-5; design D1, D2 and D6) adds the lock's holds. What its rows read:

* ``FIELD_HELD_RELEASES``: the lock JSON's member ``held_releases``, the check's own constant (D2).
* ``Lock.holds``: the release tags the lock holds, any collection of ``str``; a ``Lock`` built without it holds none
  (D1). Each row asserts the field (``dataclasses.fields``) before it builds a ``Lock`` with it, so it fails on that
  assertion before the change.
* ``render_lock`` writes ``held_releases`` beside the five members, sorted by ``release_tag_key``, each tag once, and
  only when ``holds`` is not empty; it refuses with an ``InstallerError`` a hold that the check's guarded reading of a
  tag refuses: no string, a string ``release_tag_key`` refuses, or one it raises ``ValueError`` on (D1, D2).
* ``read_lock`` reads the member into ``holds``: no member and ``[]`` are no hold, and a member that is not a list of
  release tags is refused with an ``InstallerError`` that is not a ``NoLockError``. ``read_lock_listing`` does not read
  it (D1).
* ``held_after(*, holds, release)``: the tags of ``holds`` newer than ``release`` by ``release_tag_key``, each once and
  sorted (D6).

Rows of #171:

* ``test_render_lock_writes_holds_sorted_once_and_only_when_held`` (D1, UB-5): holds out of order, two of them twice,
  render as the test's own JSON with ``held_releases`` in tag order, which is not their text order; empty holds and a
  lock built without them render today's bytes.
* ``test_render_lock_refuses_a_hold_the_check_refuses`` (D1, D2): one valid hold renders; that hold beside each entry
  the guarded reading refuses is refused.
* ``test_read_lock_reads_holds_and_refuses_a_member_not_a_list_of_tags`` (D1): no member, ``[]`` and a list of tags are
  read; each member that is no list, and each list holding a refused entry, is refused; ``read_lock_listing`` reads
  each refused pair.
* ``test_held_after`` (AC-5.2, D6): the tags kept, in order, for holds with older, equal, newer and repeated tags.
* ``test_lock_with_holds_keeps_format_and_checksums`` (UB-5): ``format`` 1, the five members and ``held_releases``,
  the checksum file of the lock without holds, and ``read_lock`` reading everything back.

The row of the two together (#170 D1 and D9 ``own``, #171 D1):

* ``test_lock_with_class_records_and_holds_round_trips``: ``base_record`` holding holds out of order renders the
  test's own JSON, the four records beside ``held_releases`` in tag order, and the checksum file of the same lock
  without either; ``read_lock`` and ``lock_from_bytes`` each read every record and the holds back; ``own PATH --reason
  TEXT`` keeps the holds and the other records, gives the path ``project`` and the reason, and leaves the checksum file.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_lock.py`` (pure: no git, no network).
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import importlib.util
import io
import json
import logging
import re
import string
import sys
from dataclasses import dataclass, fields
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Collection, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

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


# ====================================================================================================================
# Issue #170, task 2.1: the class records (design D1, D7 "Shape" and "Recording"; AC-1.1, AC-1.5, AC-7.1, UB-3, UB-4)
# ====================================================================================================================

# --- The engine's names of task 2.5 (design § Components, D1) -------------------------------------------------------
OVERLAYS_MODULE = "overlays"
CLI_MODULE = "cli"
NAME_OVERLAY = "Overlay"
NAME_MAIN = "main"
NAME_CLASS_OF = "class_of"
NAME_REFUSED_ERROR = "RefusedError"
JSON_CLASSES = "classes"
JSON_REASONS = "reasons"
JSON_OVERLAYS = "overlays"
JSON_FRAMEWORK_ENTRIES = "framework_entries"
#: Each constant of D1's four optional members and the member it names.
CLASS_RECORD_CONSTANTS: Mapping[str, str] = {
    "FIELD_CLASSES": JSON_CLASSES,
    "FIELD_REASONS": JSON_REASONS,
    "FIELD_OVERLAYS": JSON_OVERLAYS,
    "FIELD_FRAMEWORK_ENTRIES": JSON_FRAMEWORK_ENTRIES,
}
#: `Lock`'s five fields of #168 in their order, then the four D1 adds after them, each with an empty default.
LOCK_FIELDS_OF_168: Tuple[str, ...] = ("release_tag", "groups", "files", "digests", "left_to_merge")
LOCK_FIELD_CLASSES = "classes"
LOCK_FIELD_REASONS = "reasons"
LOCK_FIELD_OVERLAYS = "overlays"
LOCK_FIELD_FRAMEWORK_ENTRIES = "framework_entries"
CLASS_RECORD_FIELDS: Tuple[str, ...] = (
    LOCK_FIELD_CLASSES,
    LOCK_FIELD_REASONS,
    LOCK_FIELD_OVERLAYS,
    LOCK_FIELD_FRAMEWORK_ENTRIES,
)

# --- The classes (design D1; `ownership.py`) ------------------------------------------------------------------------
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
CLASS_STRUCTURED = "structured"
CLASS_SEEDED = "seeded"
CLASS_PROJECT = "project"
CLASS_TOLERANT = "tolerant"
ALL_CLASSES: FrozenSet[str] = frozenset(
    {CLASS_MANAGED, CLASS_MERGED, CLASS_STRUCTURED, CLASS_SEEDED, CLASS_PROJECT, CLASS_TOLERANT}
)
#: The classes a `files` key may record (§ Correctness Properties AC-1.1: every class but `structured`).
FILE_CLASSES: Tuple[str, ...] = (CLASS_MANAGED, CLASS_MERGED, CLASS_PROJECT, CLASS_SEEDED, CLASS_TOLERANT)
#: The classes a `framework_entries` key may record (D1 "Rules").
STRUCTURED_KEY_CLASSES: Tuple[str, ...] = (CLASS_STRUCTURED, CLASS_PROJECT)

# --- The overlays as the lock records them (design D7 "Shape") ------------------------------------------------------
KIND_REPLACE = "replace"
KIND_FRONT_MATTER = "front-matter"
KIND_PARAMETER = "parameter"
KIND_EXCLUDE = "exclude"
ALL_KINDS: FrozenSet[str] = frozenset({KIND_REPLACE, KIND_FRONT_MATTER, KIND_PARAMETER, KIND_EXCLUDE})
JSON_PATH = "path"
JSON_KIND = "kind"
JSON_TEXT = "text"
JSON_REPLACEMENT = "replacement"
JSON_LINE = "line"
JSON_NAME = "name"
JSON_VALUE = "value"

# --- The structured files and their identities (design D3, D4) ------------------------------------------------------
SETTINGS_TARGET = ".claude/settings.json"
CLAUDE_MD_TARGET = "CLAUDE.md"
GITIGNORE_TARGET = fx.GITIGNORE
STRUCTURED_TARGETS: Tuple[str, ...] = (SETTINGS_TARGET, CLAUDE_MD_TARGET, GITIGNORE_TARGET)
JSON_PERMISSIONS = "permissions"
JSON_HOOKS = "hooks"
HEADING_PREFIX = "## "
#: An entry's identity as the engine holds it: a tuple of strings (the lock records it as a JSON list).
Identity = Tuple[str, ...]

# --- The valid lock the refusal rows change (`base_record`) ---------------------------------------------------------
#: The class of each `files` key of `fixture_literal` that is not `managed`: one of each other file class.
BASE_CLASSES: Mapping[str, str] = {
    fx.PRE_COMMIT_TARGET: CLASS_SEEDED,
    fx.GITHUB_TOOL_TARGET: CLASS_MERGED,
    fx.UTIL_TARGET: CLASS_PROJECT,
    fx.AGENT_TARGET: CLASS_TOLERANT,
}
UTIL_REASON = "the project keeps its own util module"
REPLACE_TEXT = "House"
REPLACE_WITH = "Home"
FRONT_MATTER_LINE = "inclusion: always"
PARAMETER_NAME = "TEAM"
PARAMETER_VALUE = "platform"
#: The framework's own entries the valid lock records, each path's identities sorted (D1 `framework_entries`).
BASE_FRAMEWORK_ENTRIES: Mapping[str, Tuple[Identity, ...]] = {
    SETTINGS_TARGET: ((JSON_HOOKS, "PreToolUse"), (JSON_PERMISSIONS, "allow", "Bash(git status:*)")),
    GITIGNORE_TARGET: (("__pycache__/",),),
}
#: Where each kind's overlay stands in the valid lock's `overlays`.
REPLACE_INDEX = 0
FRONT_MATTER_INDEX = 1
PARAMETER_INDEX = 2

# --- The refusal cases (§ Testing Strategy `test_read_lock_refuses_unknown_class_or_kind`) --------------------------
CASE_UNKNOWN_CLASS = "unknown-class"
CASE_UNKNOWN_KIND = "unknown-kind"
CASE_MISSING_MEMBER = "missing-kind-member"
CASE_EXTRA_MEMBER = "extra-member"
CASE_CARRIAGE_RETURN = "carriage-return-in-overlay"
CASE_PROJECT_WITHOUT_REASON = "project-without-reason"
CASE_REASON_FOR_NON_PROJECT = "reason-for-non-project"
CASE_UNRECORDED_CLASS = "class-for-unrecorded-path"
CASE_STRUCTURED_FILE = "structured-on-files-key"
REFUSAL_CASE_NAMES: Tuple[str, ...] = (
    CASE_UNKNOWN_CLASS,
    CASE_UNKNOWN_KIND,
    CASE_MISSING_MEMBER,
    CASE_EXTRA_MEMBER,
    CASE_CARRIAGE_RETURN,
    CASE_PROJECT_WITHOUT_REASON,
    CASE_REASON_FOR_NON_PROJECT,
    CASE_UNRECORDED_CLASS,
    CASE_STRUCTURED_FILE,
)
UNKNOWN_CLASS = "borrowed"
UNKNOWN_KIND = "rename"
EXTRA_MEMBER = "comment"
EXTRA_MEMBER_VALUE = "an aside"
VALUE_WITH_CR = "plat\rform"
STRAY_REASON = "a reason for a managed file"
#: What the refusal of a CR names (D7 "Shape": no string holds a CR) and of a missing or a stray reason.
CR_WORD = "CR"
REASON_WORD = "reason"
DRAWN_SUFFIX = "-drawn"
REFUSED_ERROR = "a RefusedError"
INSTALLER_ERROR = "an InstallerError that is neither a NoLockError nor a RefusedError"

# --- The verbs that read the lock (design D1 "Reading"; #168 D8 "Order", D10) ---------------------------------------
VERB_PLAN = "plan"
VERB_APPLY = "apply"
VERB_VERIFY = "verify"
VERIFY_OFFLINE = "verify --offline"
OPTION_RELEASE = "--release"
OPTION_SOURCE = "--source"
OPTION_OFFLINE = "--offline"
#: A source no fetch may reach: each verb refuses the lock before its first git process.
MISSING_SOURCE_NAME = "no-framework.git"
#: `own PATH --reason TEXT` (design D9 `own`): a path the valid lock records as a `files` key, and a text that is not
#: blank, so the lock is the one thing `own` can refuse (its step 1, `read_lock`, comes before its checks).
VERB_OWN = "own"
OPTION_REASON = "--reason"
OWN_PATH = fx.TOOL_TARGET
OWN_REASON = "the project keeps its own tool"
EXIT_SUCCESS = 0
EXIT_ERROR = 1
LOG_FORMAT = "%(message)s"
ATTRIBUTE_STDOUT = "stdout"
ATTRIBUTE_STDERR = "stderr"

# --- #168's lock literal (UB-3, UB-4) -------------------------------------------------------------------------------
TODAY_FILES: Mapping[str, str] = {fx.TOOL_TARGET: fx.TOOL_SOURCE, fx.HOOKS_TARGET: fx.HOOKS_SOURCE}
TODAY_CONTENTS: Mapping[str, bytes] = {fx.TOOL_TARGET: fx.TOOL_OLDER, fx.HOOKS_TARGET: fx.HOOKS_OLDER}
#: The lock JSON of `today_literal` as #168's `render_lock` writes it: its five members and nothing else.
TODAY_LOCK_JSON = (
    "{\n"
    '  "files": {\n'
    f'    "{fx.HOOKS_TARGET}": "{fx.HOOKS_SOURCE}",\n'
    f'    "{fx.TOOL_TARGET}": "{fx.TOOL_SOURCE}"\n'
    "  },\n"
    '  "format": 1,\n'
    '  "groups": [\n'
    f'    "{fx.GROUP_GITHUB}"\n'
    "  ],\n"
    '  "left_to_merge": [\n'
    f'    "{fx.TOOL_TARGET}"\n'
    "  ],\n"
    f'  "release_tag": "{fx.OLDER_TAG}"\n'
    "}\n"
).encode(encoding=TEXT_ENCODING)
FIVE_FIELDS = "five fields"
EMPTY_RECORDS = "four empty class records"
ROUND_TRIP_DIR = "round-trip"

# --- Hypothesis domains (§ Correctness Properties AC-1.1, AC-1.5, AC-7.1) -------------------------------------------
PROPERTY_EXAMPLES = 100
REFUSAL_PROPERTY_EXAMPLES = 50
DIGESTED_MAX_SIZE = 8
IDENTITIES_MAX_COUNT = 4
OVERLAYS_MAX_COUNT = 4
TEXT_MAX_SIZE = 8
WORD_MAX_SIZE = 8
HEADING_MAX_WORDS = 4
LINE_MAX_SIZE = 12
DRAWN_TEXT_MAX_SIZE = 12
INSTALL_PATHS: Tuple[str, ...] = tuple(sorted(fx.INSTALL_SOURCES))
RELEASE_TAGS: Tuple[str, ...] = (fx.OLDER_TAG, fx.NEWER_TAG)
GROUP_NAMES: Tuple[str, ...] = (fx.GROUP_GITHUB, GROUP_STEWARD)
PERMISSION_LISTS: Tuple[str, ...] = ("allow", "ask", "deny")
HOOK_EVENTS: Tuple[str, ...] = ("PostToolUse", "PreToolUse", "SessionStart", "Stop", "UserPromptSubmit")
RULE_CHARACTERS = f"{string.ascii_letters}{string.digits} *:./_-"
WORD_CHARACTERS = f"{string.ascii_letters}{string.digits}()_-"
#: A `.gitignore` entry line's characters: no white space and no `#`, so every drawn line is an entry (D4).
LINE_CHARACTERS = f"{string.ascii_letters}{string.digits}/._-*!"
NAME_FIRST_CHARACTERS = f"{string.ascii_letters}_"
NAME_REST_CHARACTERS = f"{string.ascii_letters}{string.digits}_"
CARRIAGE_RETURN = "\r"
#: Overlay strings: UTF-8 text without a CR; a front-matter line also without a line feed (D7 "Shape").
OVERLAY_CHARACTERS = st.characters(codec=TEXT_ENCODING, exclude_characters=CARRIAGE_RETURN)
LINE_OF_TEXT_CHARACTERS = st.characters(codec=TEXT_ENCODING, exclude_characters=f"{CARRIAGE_RETURN}{LINE_FEED}")
#: A reason's characters: UTF-8 text of one line, without a control, format, unassigned or line separator character.
REASON_CHARACTERS = st.characters(codec=TEXT_ENCODING, exclude_categories=("C", "Zl", "Zp"))
ANY_CHARACTERS = st.characters(codec=TEXT_ENCODING)
#: Near misses of the six classes and of the four kinds, which the drawn strings join (AC-1.5).
NEAR_MISS_CLASSES: Tuple[str, ...] = ("", "Managed", "managed ", "MERGED", "owned", "structure")
NEAR_MISS_KINDS: Tuple[str, ...] = ("", "Replace", "front_matter", "frontmatter", "exclude ", "rewrite")


def _not_blank(text: str) -> bool:
    """`text` holds a character that is not white space (a strategy's `filter` calls it positionally)."""
    return text.strip() != ""


def _not_a_class(text: str) -> bool:
    """`text` is none of the six classes (a strategy's `filter` calls it positionally)."""
    return text not in ALL_CLASSES


def _not_a_kind(text: str) -> bool:
    """`text` is none of the four kinds (a strategy's `filter` calls it positionally)."""
    return text not in ALL_KINDS


def _joined(parts: Sequence[str]) -> str:
    """`parts` joined with nothing between them (a strategy's `map` calls it positionally)."""
    return "".join(parts)


def _bash_rule(inner: str) -> str:
    """A permission rule of `prompts/setup-claude.txt` Part 5.1's form (a strategy's `map` calls it positionally)."""
    return f"Bash({inner})"


def _heading_identity(words: Sequence[str]) -> Identity:
    """A `CLAUDE.md` section's identity: its heading line (D4 `SectionFormat`; a strategy's `map` calls it
    positionally)."""
    return (f"{HEADING_PREFIX}{' '.join(words)}",)


def _line_identity(line: str) -> Identity:
    """A `.gitignore` entry's identity: its line (D4 `LineFormat`; a strategy's `map` calls it positionally)."""
    return (line,)


OVERLAY_TEXTS = st.text(alphabet=OVERLAY_CHARACTERS, max_size=TEXT_MAX_SIZE)
SEARCHED_TEXTS = st.text(alphabet=OVERLAY_CHARACTERS, min_size=1, max_size=TEXT_MAX_SIZE)
FRONT_MATTER_LINES = st.text(alphabet=LINE_OF_TEXT_CHARACTERS, min_size=1, max_size=TEXT_MAX_SIZE)
PARAMETER_NAMES = st.tuples(
    st.sampled_from(elements=NAME_FIRST_CHARACTERS),
    st.text(alphabet=NAME_REST_CHARACTERS, max_size=TEXT_MAX_SIZE),
).map(pack=_joined)
REASON_TEXTS = st.text(alphabet=REASON_CHARACTERS, min_size=1, max_size=TEXT_MAX_SIZE).filter(condition=_not_blank)
#: Each kind's members, as (member, string) pairs (D7 "Shape").
KIND_MEMBER_STRATEGIES: Mapping[str, Any] = {
    KIND_REPLACE: st.tuples(
        st.tuples(st.just(value=JSON_TEXT), SEARCHED_TEXTS), st.tuples(st.just(value=JSON_REPLACEMENT), OVERLAY_TEXTS)
    ),
    KIND_FRONT_MATTER: st.tuples(st.tuples(st.just(value=JSON_LINE), FRONT_MATTER_LINES)),
    KIND_PARAMETER: st.tuples(
        st.tuples(st.just(value=JSON_NAME), PARAMETER_NAMES), st.tuples(st.just(value=JSON_VALUE), OVERLAY_TEXTS)
    ),
    KIND_EXCLUDE: st.just(value=()),
}
#: Each structured path's identities, of its format's shape (D4).
IDENTITIES: Mapping[str, Any] = {
    SETTINGS_TARGET: st.one_of(
        st.tuples(
            st.just(value=JSON_PERMISSIONS),
            st.sampled_from(elements=PERMISSION_LISTS),
            st.text(alphabet=RULE_CHARACTERS, min_size=1, max_size=TEXT_MAX_SIZE).map(pack=_bash_rule),
        ),
        st.tuples(st.just(value=JSON_HOOKS), st.sampled_from(elements=HOOK_EVENTS)),
    ),
    CLAUDE_MD_TARGET: st.lists(
        elements=st.text(alphabet=WORD_CHARACTERS, min_size=1, max_size=WORD_MAX_SIZE),
        min_size=1,
        max_size=HEADING_MAX_WORDS,
    ).map(pack=_heading_identity),
    GITIGNORE_TARGET: st.text(alphabet=LINE_CHARACTERS, min_size=1, max_size=LINE_MAX_SIZE).map(pack=_line_identity),
}
UNKNOWN_CLASSES = st.one_of(
    st.sampled_from(elements=NEAR_MISS_CLASSES), st.text(alphabet=ANY_CHARACTERS, max_size=DRAWN_TEXT_MAX_SIZE)
).filter(condition=_not_a_class)
UNKNOWN_KINDS = st.one_of(
    st.sampled_from(elements=NEAR_MISS_KINDS), st.text(alphabet=ANY_CHARACTERS, max_size=DRAWN_TEXT_MAX_SIZE)
).filter(condition=_not_a_kind)


# --- Locks with class records, as the test states them --------------------------------------------------------------


@dataclass(frozen=True)
class OverlayRecord:
    """One overlay as the lock records it: its install path, its kind and its kind's (member, string) pairs."""

    path: str
    kind: str
    members: Tuple[Tuple[str, str], ...] = ()

    def document(self) -> Dict[str, str]:
        """The overlay's object in the lock JSON: `path`, `kind` and the kind's members (D7 "Shape")."""
        return {JSON_PATH: self.path, JSON_KIND: self.kind, **dict(self.members)}

    def build(self, *, overlays_module: ModuleType) -> Any:
        """This overlay as the engine's `overlays.Overlay`."""
        return overlays_module.Overlay(path=self.path, kind=self.kind, members=dict(self.members))

    def view(self) -> Tuple[str, str, Tuple[Tuple[str, str], ...]]:
        """The path, the kind and the sorted members."""
        return self.path, self.kind, tuple(sorted(self.members))


def overlay_view(*, overlay: Any) -> Tuple[str, str, Tuple[Tuple[str, str], ...]]:
    """An engine `Overlay` in `OverlayRecord.view`'s form."""
    return overlay.path, overlay.kind, tuple(sorted(dict(overlay.members).items()))


@dataclass(frozen=True)
class ClassRecordLock:
    """A lock with class records (D1), as the test states it: #168's five members, each install path's class, the
    reasons of the `project` paths, the overlays in the lock's order and each structured path's identities, sorted.
    `groups` and `left_to_merge` are sorted, as `render_lock` writes them."""

    release_tag: str
    groups: Tuple[str, ...]
    files: Mapping[str, str]
    digests: Mapping[str, str]
    left_to_merge: Tuple[str, ...]
    classes: Mapping[str, str]
    reasons: Mapping[str, str]
    overlays: Tuple[OverlayRecord, ...]
    framework_entries: Mapping[str, Tuple[Identity, ...]]

    def recorded(self) -> List[str]:
        """Every path the lock records, sorted: each `files` key and each `framework_entries` key."""
        return sorted({*self.files, *self.framework_entries})

    def document(self) -> Dict[str, Any]:
        """The lock JSON's members: #168's five, then each of the four D1 adds only when it is not empty."""
        document: Dict[str, Any] = {
            JSON_FORMAT: KNOWN_FORMAT,
            JSON_RELEASE_TAG: self.release_tag,
            JSON_GROUPS: list(self.groups),
            JSON_FILES: dict(self.files),
            JSON_LEFT_TO_MERGE: list(self.left_to_merge),
        }
        if self.classes:
            document[JSON_CLASSES] = dict(self.classes)
        if self.reasons:
            document[JSON_REASONS] = dict(self.reasons)
        if self.overlays:
            document[JSON_OVERLAYS] = [overlay.document() for overlay in self.overlays]
        if self.framework_entries:
            document[JSON_FRAMEWORK_ENTRIES] = {
                path: [list(identity) for identity in identities] for path, identities in self.framework_entries.items()
            }
        return document

    def checksums(self) -> bytes:
        """The checksum file: one line per `files` key, none for a structured path (D1)."""
        return checksum_file(digests=self.digests)

    def view(self) -> Tuple[Any, ...]:
        """The nine fields, each collection as a tuple in its order and each mapping as a dict."""
        return (
            self.release_tag,
            self.groups,
            dict(self.files),
            dict(self.digests),
            self.left_to_merge,
            dict(self.classes),
            dict(self.reasons),
            tuple(overlay.view() for overlay in self.overlays),
            dict(self.framework_entries),
        )

    def build(self, *, lock_module: ModuleType, overlays_module: ModuleType) -> Any:
        """This lock as the engine's `Lock`, built by keyword with all nine fields."""
        return lock_module.Lock(
            release_tag=self.release_tag,
            groups=self.groups,
            files=dict(self.files),
            digests=dict(self.digests),
            left_to_merge=self.left_to_merge,
            classes=dict(self.classes),
            reasons=dict(self.reasons),
            overlays=tuple(overlay.build(overlays_module=overlays_module) for overlay in self.overlays),
            framework_entries=dict(self.framework_entries),
        )


def lock_view(*, lock: Any) -> Tuple[Any, ...]:
    """An engine `Lock`'s nine fields in `ClassRecordLock.view`'s form: each collection as a tuple of its items in its
    order, each mapping as a dict, each overlay as its path, kind and sorted members, each identity as a tuple."""
    entries = {
        path: tuple(tuple(identity) for identity in identities)
        for path, identities in dict(lock.framework_entries).items()
    }
    return (
        lock.release_tag,
        tuple(lock.groups),
        dict(lock.files),
        dict(lock.digests),
        tuple(lock.left_to_merge),
        dict(lock.classes),
        dict(lock.reasons),
        tuple(overlay_view(overlay=overlay) for overlay in lock.overlays),
        entries,
    )


def base_overlays() -> Tuple[OverlayRecord, ...]:
    """One overlay of each kind, at `REPLACE_INDEX`, `FRONT_MATTER_INDEX`, `PARAMETER_INDEX` and last the exclusion of
    a path the newer release adds."""
    return (
        OverlayRecord(
            path=fx.HOUSE_RULES_TARGET,
            kind=KIND_REPLACE,
            members=((JSON_TEXT, REPLACE_TEXT), (JSON_REPLACEMENT, REPLACE_WITH)),
        ),
        OverlayRecord(path=fx.GUIDE_TARGET, kind=KIND_FRONT_MATTER, members=((JSON_LINE, FRONT_MATTER_LINE),)),
        OverlayRecord(
            path=fx.TOOL_TARGET,
            kind=KIND_PARAMETER,
            members=((JSON_NAME, PARAMETER_NAME), (JSON_VALUE, PARAMETER_VALUE)),
        ),
        OverlayRecord(path=fx.ADDED_RULE_TARGET, kind=KIND_EXCLUDE),
    )


def base_record() -> ClassRecordLock:
    """The valid lock the refusal rows change in one point: `fixture_literal` with a class for every recorded path (one
    of each class among them), the reason of its `project` file, one overlay of each kind, and the framework entries of
    `.claude/settings.json` and `.gitignore` with the class `structured`."""
    literal = fixture_literal()
    classes = {path: BASE_CLASSES.get(path, CLASS_MANAGED) for path in literal.files}
    classes.update({path: CLASS_STRUCTURED for path in BASE_FRAMEWORK_ENTRIES})
    return ClassRecordLock(
        release_tag=literal.release_tag,
        groups=tuple(sorted(literal.groups)),
        files=dict(literal.files),
        digests=literal.digests(),
        left_to_merge=tuple(sorted(literal.left_to_merge)),
        classes=classes,
        reasons={fx.UTIL_TARGET: UTIL_REASON},
        overlays=base_overlays(),
        framework_entries=dict(BASE_FRAMEWORK_ENTRIES),
    )


@st.composite
def overlay_records(draw: st.DrawFn) -> OverlayRecord:
    """An overlay of one of the four kinds on an install path, its members of D7 "Shape"."""
    kind = draw(strategy=st.sampled_from(elements=sorted(KIND_MEMBER_STRATEGIES)))
    return OverlayRecord(
        path=draw(strategy=st.sampled_from(elements=INSTALL_PATHS)),
        kind=kind,
        members=draw(strategy=KIND_MEMBER_STRATEGIES[kind]),
    )


@st.composite
def class_record_locks(draw: st.DrawFn) -> ClassRecordLock:
    """§ Correctness Properties AC-1.1, AC-7.1: `files` keys with a class other than `structured`; `framework_entries`
    keys among D3's three paths, each with the class `structured` or `project` and identities of its format's shape,
    sorted and each once; a reason for exactly the `project` paths; overlays of the four kinds; `left_to_merge` among
    the recorded paths (D1 "Rules")."""
    paths = draw(strategy=st.lists(elements=st.sampled_from(elements=INSTALL_PATHS), min_size=1, unique=True))
    digests = {path: sha256_hex(data=draw(strategy=st.binary(max_size=DIGESTED_MAX_SIZE))) for path in paths}
    classes = {path: draw(strategy=st.sampled_from(elements=FILE_CLASSES)) for path in paths}
    structured = draw(strategy=st.lists(elements=st.sampled_from(elements=STRUCTURED_TARGETS), unique=True))
    entries: Dict[str, Tuple[Identity, ...]] = {}
    for path in structured:
        classes[path] = draw(strategy=st.sampled_from(elements=STRUCTURED_KEY_CLASSES))
        identities = draw(
            strategy=st.lists(elements=IDENTITIES[path], min_size=1, max_size=IDENTITIES_MAX_COUNT, unique=True)
        )
        entries[path] = tuple(sorted(identities))
    reasons = {path: draw(strategy=REASON_TEXTS) for path, value in classes.items() if value == CLASS_PROJECT}
    overlays = draw(strategy=st.lists(elements=overlay_records(), max_size=OVERLAYS_MAX_COUNT))
    left_to_merge = draw(strategy=st.lists(elements=st.sampled_from(elements=sorted(classes)), unique=True))
    groups = draw(strategy=st.lists(elements=st.sampled_from(elements=GROUP_NAMES), unique=True))
    return ClassRecordLock(
        release_tag=draw(strategy=st.sampled_from(elements=RELEASE_TAGS)),
        groups=tuple(sorted(groups)),
        files={path: fx.INSTALL_SOURCES[path] for path in paths},
        digests=digests,
        left_to_merge=tuple(sorted(left_to_merge)),
        classes=classes,
        reasons=reasons,
        overlays=tuple(overlays),
        framework_entries=entries,
    )


# --- The engine's `Lock` (D1 "`Lock`") ------------------------------------------------------------------------------


def field_default(*, field: Any) -> Optional[Any]:
    """A dataclass field's default, made by its factory when it has one; None when it has neither."""
    if field.default is not dataclasses.MISSING:
        return field.default
    if field.default_factory is not dataclasses.MISSING:
        return field.default_factory()
    return None


def class_record_problems(*, lock_class: Any) -> List[str]:
    """Each way `lock_class` falls short of D1's `Lock`: #168's five fields first in their order, then the four class
    records, each with an empty default, and `class_of`."""
    if not dataclasses.is_dataclass(lock_class):
        return [f"{lock_class!r} is not a dataclass"]
    fields = {field.name: field for field in dataclasses.fields(lock_class)}
    names = list(fields)
    problems: List[str] = []
    if tuple(names[: len(LOCK_FIELDS_OF_168)]) != LOCK_FIELDS_OF_168:
        problems.append(f"Lock's fields are {names}, not #168's five {list(LOCK_FIELDS_OF_168)} first")
    for name in CLASS_RECORD_FIELDS:
        if name not in fields:
            problems.append(f"Lock has no field {name} (design D1, task 2.5)")
            continue
        default = field_default(field=fields[name])
        if default is None or len(default) != 0:
            problems.append(f"Lock's field {name} has the default {default!r}, not an empty one (design D1)")
    if not hasattr(lock_class, NAME_CLASS_OF):
        problems.append(f"Lock has no {NAME_CLASS_OF} (design D1, task 2.5)")
    return problems


def load_class_records(*, installer: Any, names: Sequence[str]) -> ModuleType:
    """`framework_installer.lock` with `names` and D1's four member constants defined, each with its member's name,
    and its `Lock` asserted to be D1's."""
    lock_module = installer.module(name=LOCK_MODULE, names=(*names, *CLASS_RECORD_CONSTANTS))
    constants = {name: getattr(lock_module, name) for name in CLASS_RECORD_CONSTANTS}
    assert constants == dict(CLASS_RECORD_CONSTANTS), f"the lock's member constants are {constants} (design D1)"
    problems = class_record_problems(lock_class=lock_module.Lock)
    assert problems == [], f"framework_installer.lock.Lock is not D1's: {problems}"
    return lock_module


# --- The refusal cases (D1 "Rules", D7 "Shape") ---------------------------------------------------------------------


def with_class(*, document: Mapping[str, Any], path: str, value: str) -> Dict[str, Any]:
    """`document` with the class of `path` set to `value`."""
    return with_member(document=document, name=JSON_CLASSES, value={**document[JSON_CLASSES], path: value})


def with_reason(*, document: Mapping[str, Any], path: str, value: str) -> Dict[str, Any]:
    """`document` with the reason of `path` set to `value`."""
    return with_member(document=document, name=JSON_REASONS, value={**document[JSON_REASONS], path: value})


def with_overlay(*, document: Mapping[str, Any], index: int, overlay: Mapping[str, Any]) -> Dict[str, Any]:
    """`document` with its overlay at `index` replaced by `overlay`."""
    overlays = [dict(item) for item in document[JSON_OVERLAYS]]
    overlays[index] = dict(overlay)
    return with_member(document=document, name=JSON_OVERLAYS, value=overlays)


def with_overlay_kind(*, document: Mapping[str, Any], value: str) -> Dict[str, Any]:
    """`document` with the kind of its `replace` overlay set to `value`, its members kept."""
    replaced = with_member(document=document[JSON_OVERLAYS][REPLACE_INDEX], name=JSON_KIND, value=value)
    return with_overlay(document=document, index=REPLACE_INDEX, overlay=replaced)


@dataclass(frozen=True)
class RefusalCase:
    """One lock JSON that D1 "Rules" refuses: the valid lock changed in one point, the texts its refusal names, and for
    AC-1.5's property the change as a function of a drawn `value` and the strategy that draws it."""

    name: str
    document: Mapping[str, Any]
    needles: Tuple[str, ...]
    redraw: Optional[Callable[..., Dict[str, Any]]] = None
    values: Optional[Any] = None


def refusal_cases() -> Dict[str, RefusalCase]:
    """§ Testing Strategy's cases of `test_read_lock_refuses_unknown_class_or_kind`, by name."""
    base = base_record().document()
    overlays = base[JSON_OVERLAYS]
    cases = (
        RefusalCase(
            name=CASE_UNKNOWN_CLASS,
            document=with_class(document=base, path=fx.TOOL_TARGET, value=UNKNOWN_CLASS),
            needles=(fx.TOOL_TARGET, UNKNOWN_CLASS),
            redraw=functools.partial(with_class, document=base, path=fx.TOOL_TARGET),
            values=UNKNOWN_CLASSES,
        ),
        RefusalCase(
            name=CASE_UNKNOWN_KIND,
            document=with_overlay_kind(document=base, value=UNKNOWN_KIND),
            needles=(fx.HOUSE_RULES_TARGET, UNKNOWN_KIND),
            redraw=functools.partial(with_overlay_kind, document=base),
            values=UNKNOWN_KINDS,
        ),
        RefusalCase(
            name=CASE_MISSING_MEMBER,
            document=with_overlay(
                document=base,
                index=REPLACE_INDEX,
                overlay=without_member(document=overlays[REPLACE_INDEX], name=JSON_REPLACEMENT),
            ),
            needles=(fx.HOUSE_RULES_TARGET, JSON_REPLACEMENT),
        ),
        RefusalCase(
            name=CASE_EXTRA_MEMBER,
            document=with_overlay(
                document=base,
                index=FRONT_MATTER_INDEX,
                overlay=with_member(document=overlays[FRONT_MATTER_INDEX], name=EXTRA_MEMBER, value=EXTRA_MEMBER_VALUE),
            ),
            needles=(fx.GUIDE_TARGET, EXTRA_MEMBER),
        ),
        RefusalCase(
            name=CASE_CARRIAGE_RETURN,
            document=with_overlay(
                document=base,
                index=PARAMETER_INDEX,
                overlay=with_member(document=overlays[PARAMETER_INDEX], name=JSON_VALUE, value=VALUE_WITH_CR),
            ),
            needles=(fx.TOOL_TARGET, CR_WORD),
        ),
        RefusalCase(
            name=CASE_PROJECT_WITHOUT_REASON,
            document=without_member(document=base, name=JSON_REASONS),
            needles=(fx.UTIL_TARGET, REASON_WORD),
        ),
        RefusalCase(
            name=CASE_REASON_FOR_NON_PROJECT,
            document=with_reason(document=base, path=fx.TOOL_TARGET, value=STRAY_REASON),
            needles=(fx.TOOL_TARGET, REASON_WORD),
        ),
        RefusalCase(
            name=CASE_UNRECORDED_CLASS,
            document=with_class(document=base, path=EXTRA_TARGET, value=CLASS_MANAGED),
            needles=(EXTRA_TARGET,),
        ),
        RefusalCase(
            name=CASE_STRUCTURED_FILE,
            document=with_class(document=base, path=fx.TOOL_TARGET, value=CLASS_STRUCTURED),
            needles=(fx.TOOL_TARGET, CLASS_STRUCTURED),
        ),
    )
    return {case.name: case for case in cases}


def lock_outcome(*, lock_module: ModuleType, errors: ModuleType, root: Path) -> Tuple[str, str, Tuple[str, ...]]:
    """What `read_lock` of `root` gives: `ACCEPTED`, an empty message and no problem; or the kind of error it raised
    (`NO_LOCK`, `REFUSED_ERROR`, `INSTALLER_ERROR`, or any other), its message (an `InstallerError`'s with every
    detail) and its problem lines (`InstallerError.details`)."""
    try:
        lock_module.read_lock(root=root)
    except errors.NoLockError as error:
        return NO_LOCK, error.message, tuple(error.details)
    except errors.RefusedError as error:
        return REFUSED_ERROR, error.message, tuple(error.details)
    except errors.InstallerError as error:
        return INSTALLER_ERROR, LINE_FEED.join((error.message, *error.details)), tuple(error.details)
    except Exception as error:
        return RAISED.format(name=type(error).__name__, error=error), str(error), (str(error),)
    return ACCEPTED, "", ()


def lock_refusal(*, lock_module: ModuleType, errors: ModuleType, root: Path) -> Tuple[str, str]:
    """`lock_outcome`'s kind and message."""
    kind, message, _ = lock_outcome(lock_module=lock_module, errors=errors, root=root)
    return kind, message


def names_needle(*, text: str, needle: str) -> bool:
    """`text` names `needle`, as it is or as its `repr`."""
    return needle in text or repr(needle) in text


# --- Running a verb in process (the pattern of `test_framework_installer_commands.py`'s `Engine.run_in_process`) ---


@dataclass(frozen=True)
class VerbRun:
    """One verb run through `cli.main`: its exit status, its standard output and its reasons (the log records)."""

    status: int
    output: str
    log: str

    def text(self) -> str:
        """Standard output and the reasons together, for a check that a run names something."""
        return f"{self.output}{LINE_FEED}{self.log}"

    def described(self) -> str:
        return f"exit {self.status}\n--- stdout\n{self.output}\n--- reasons\n{self.log}"


def exit_status(*, code: object) -> int:
    """The status a `SystemExit` code stands for (argparse raises one for a usage error)."""
    if code is None:
        return EXIT_SUCCESS
    return code if isinstance(code, int) else EXIT_ERROR


def run_verb(*, cli: ModuleType, root: Path, arguments: Sequence[str]) -> VerbRun:
    """`cli.main(argv=arguments)` with `root` as the current directory, its standard streams and its log captured."""
    output = io.StringIO()
    errors = io.StringIO()
    handler = logging.StreamHandler(stream=errors)
    handler.setFormatter(fmt=logging.Formatter(fmt=LOG_FORMAT))
    logger = logging.getLogger()
    level = logger.level
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(path=root)
        patch.setattr(target=sys, name=ATTRIBUTE_STDOUT, value=output)
        patch.setattr(target=sys, name=ATTRIBUTE_STDERR, value=errors)
        logger.addHandler(hdlr=handler)
        logger.setLevel(level=logging.DEBUG)
        try:
            status: object = cli.main(argv=list(arguments))
        except SystemExit as stopped:
            status = exit_status(code=stopped.code)
        finally:
            logger.removeHandler(hdlr=handler)
            logger.setLevel(level=level)
    assert isinstance(status, int) and not isinstance(status, bool), f"cli.main returned {status!r}, not a status"
    return VerbRun(status=status, output=output.getvalue(), log=errors.getvalue())


def verb_arguments(*, source: str) -> Dict[str, List[str]]:
    """The verbs that read the lock (AC-1.5): `plan` and `apply` of the newer release, `verify` with `source` and
    `verify --offline`."""
    return {
        VERB_PLAN: [VERB_PLAN, OPTION_RELEASE, fx.NEWER_TAG, OPTION_SOURCE, source],
        VERB_APPLY: [VERB_APPLY, OPTION_RELEASE, fx.NEWER_TAG, OPTION_SOURCE, source],
        VERB_VERIFY: [VERB_VERIFY, OPTION_SOURCE, source],
        VERIFY_OFFLINE: [VERB_VERIFY, OPTION_OFFLINE],
    }


def own_arguments() -> List[str]:
    """`own PATH --reason TEXT` of a path the valid lock records, with a text that is not blank (AC-1.5, D9 `own`)."""
    return [VERB_OWN, OWN_PATH, OPTION_REASON, OWN_REASON]


def verb_failures(*, runs: Mapping[str, VerbRun], needles: Sequence[str]) -> Dict[str, str]:
    """Each run of `runs` that does not exit 1 or whose output and reasons do not name each of `needles`."""
    return {
        verb: run.described()
        for verb, run in runs.items()
        if run.status != EXIT_ERROR or not all(names_needle(text=run.text(), needle=needle) for needle in needles)
    }


# --- AC-1.1, AC-7.1: the class records round-trip -------------------------------------------------------------------


def test_lock_round_trips_class_records(tmp_path: Path) -> None:
    """AC-1.1, AC-7.1, D1, D7 "Recording": a lock with class records renders the test's own checksum file and JSON,
    the four members only when not empty, and `read_lock` reads every field back; `classes` holds exactly one class
    per recorded path, which `class_of` gives."""
    root = tmp_path / ROUND_TRIP_DIR
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = load_class_records(installer=installer, names=(NAME_LOCK, NAME_RENDER_LOCK, NAME_READ_LOCK))
        overlays_module = installer.module(name=OVERLAYS_MODULE, names=(NAME_OVERLAY,))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(record=class_record_locks())
        @hypothesis.example(record=base_record())
        def the_round_trip(record: ClassRecordLock) -> None:
            lock = record.build(lock_module=lock_module, overlays_module=overlays_module)
            rendered = dict(lock_module.render_lock(lock=lock))
            expected = {LOCK_CHECKSUM_PATH: record.checksums(), LOCK_JSON_PATH: lock_json(document=record.document())}
            assert rendered == expected, f"render_lock gave {rendered!r}, not {expected!r}"
            write_rendered(root=root, rendered=rendered)
            read = lock_module.read_lock(root=root)
            view = lock_view(lock=read)
            assert view == record.view(), f"read_lock read back {view}, not {record.view()}"
            recorded = record.recorded()
            assert sorted(read.classes) == recorded, f"the classes {read.classes} read back are not one per {recorded}"
            classes_of = {path: read.class_of(path=path) for path in recorded}
            assert classes_of == dict(record.classes), f"class_of gave {classes_of}, not {dict(record.classes)}"

        the_round_trip()


# --- AC-1.5: a lock with an unknown class or kind, or another broken rule, is the error status ----------------------


@pytest.mark.parametrize(argnames="case_name", argvalues=REFUSAL_CASE_NAMES)
def test_read_lock_refuses_unknown_class_or_kind(tmp_path: Path, case_name: str) -> None:
    """AC-1.5, D1 "Rules" and "Reading", D7 "Shape": the valid lock is read; the case's lock is refused by `read_lock`
    with an `InstallerError` that is neither a `NoLockError` nor a `RefusedError`, naming the case's texts, and `plan`,
    `apply`, `verify` and `own` each exit 1 naming them; for an unknown class and an unknown kind, so is every drawn
    one."""
    base = base_record()
    checksums = base.checksums()
    case = refusal_cases()[case_name]
    assert case.document != base.document(), f"the case {case_name} does not change the valid lock"
    valid_root = tmp_path / ACCEPTED
    write_lock_files(root=valid_root, json_data=lock_json(document=base.document()), checksum_data=checksums)
    root = tmp_path / case.name
    write_lock_files(root=root, json_data=lock_json(document=case.document), checksum_data=checksums)
    source = (tmp_path / MISSING_SOURCE_NAME).as_uri()
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = load_class_records(installer=installer, names=(NAME_READ_LOCK,))
        errors = installer.module(name=ERRORS_MODULE, names=(*ERROR_NAMES, NAME_REFUSED_ERROR))
        cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN,))
        valid = lock_refusal(lock_module=lock_module, errors=errors, root=valid_root)
        refusal, message = lock_refusal(lock_module=lock_module, errors=errors, root=root)
        runs = {
            verb: run_verb(cli=cli, root=root, arguments=arguments)
            for verb, arguments in verb_arguments(source=source).items()
        }
        own_run = run_verb(cli=cli, root=root, arguments=own_arguments())
        if case.redraw is not None and case.values is not None:
            redraw = case.redraw
            drawn_root = tmp_path / f"{case.name}{DRAWN_SUFFIX}"

            @hypothesis.settings(max_examples=REFUSAL_PROPERTY_EXAMPLES, deadline=None)
            @hypothesis.given(value=case.values)
            def every_drawn_value_is_refused(value: str) -> None:
                document = redraw(value=value)
                write_lock_files(root=drawn_root, json_data=lock_json(document=document), checksum_data=checksums)
                kind, drawn_message = lock_refusal(lock_module=lock_module, errors=errors, root=drawn_root)
                assert kind == INSTALLER_ERROR, (
                    f"read_lock of the {case.name} lock with {value!r} gave {kind}, not {INSTALLER_ERROR}: "
                    f"{drawn_message}"
                )

            every_drawn_value_is_refused()
    assert valid == (ACCEPTED, ""), f"read_lock did not read the valid lock with class records: {valid}"
    assert refusal == INSTALLER_ERROR, f"read_lock of the {case_name} lock gave {refusal}, not {INSTALLER_ERROR}"
    unnamed = [needle for needle in case.needles if not names_needle(text=message, needle=needle)]
    assert unnamed == [], f"read_lock's refusal of the {case_name} lock does not name {unnamed}: {message}"
    failures = verb_failures(runs=runs, needles=case.needles)
    assert failures == {}, (
        f"these verbs do not exit {EXIT_ERROR} naming {list(case.needles)} on the {case_name} lock: {failures}"
    )
    own_failures = verb_failures(runs={VERB_OWN: own_run}, needles=case.needles)
    assert own_failures == {}, (
        f"{VERB_OWN} {OWN_PATH} {OPTION_REASON} TEXT does not exit {EXIT_ERROR} naming {list(case.needles)} on the "
        f"{case_name} lock (AC-1.5, D9 `own` step 1): {own_failures}"
    )


# --- UB-3, UB-4: a lock without class records is #168's -------------------------------------------------------------


def today_literal() -> LockLiteral:
    """The lock of `TODAY_LOCK_JSON`: two files of the older release in unsorted order, the `github` group and one path
    left to the merge."""
    return LockLiteral(
        release_tag=fx.OLDER_TAG,
        groups=(fx.GROUP_GITHUB,),
        files=dict(TODAY_FILES),
        contents=dict(TODAY_CONTENTS),
        left_to_merge=(fx.TOOL_TARGET,),
    )


def empty_class_records() -> Dict[str, Any]:
    """D1's four class records, each empty, by field name."""
    return {LOCK_FIELD_CLASSES: {}, LOCK_FIELD_REASONS: {}, LOCK_FIELD_OVERLAYS: (), LOCK_FIELD_FRAMEWORK_ENTRIES: {}}


def test_lock_without_class_records_renders_today(tmp_path: Path) -> None:
    """UB-3, UB-4, D1 "Members": a `Lock` of its five fields, and one whose four class records are empty, render
    #168's literal bytes; `read_lock` of them gives four empty records and the class `managed` for every file."""
    literal = today_literal()
    checksums = checksum_file(digests=literal.digests())
    own_json = lock_json(document=literal.document())
    assert own_json == TODAY_LOCK_JSON, f"the literal {TODAY_LOCK_JSON!r} is not the test's own JSON {own_json!r}"
    root = tmp_path / PROJECT_DIR
    write_lock_files(root=root, json_data=TODAY_LOCK_JSON, checksum_data=checksums)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK, NAME_READ_LOCK))
        problems = class_record_problems(lock_class=lock_module.Lock)
        assert problems == [], f"framework_installer.lock.Lock is not D1's: {problems}"
        five = literal.build(lock_module=lock_module)
        emptied = dataclasses.replace(five, **empty_class_records())  # it takes the object positionally only
        renders = {
            FIVE_FIELDS: dict(lock_module.render_lock(lock=five)),
            EMPTY_RECORDS: dict(lock_module.render_lock(lock=emptied)),
        }
        read = lock_module.read_lock(root=root)
        records = {name: getattr(read, name) for name in CLASS_RECORD_FIELDS}
        classes_of = {path: read.class_of(path=path) for path in literal.files}
    expected = {LOCK_CHECKSUM_PATH: checksums, LOCK_JSON_PATH: TODAY_LOCK_JSON}
    wrong = {name: files for name, files in renders.items() if files != expected}
    assert wrong == {}, f"a lock without class records does not render #168's bytes {expected!r}: {wrong!r}"
    held = {name: value for name, value in records.items() if len(value) != 0}
    assert held == {}, f"read_lock of #168's lock read class records {held}"
    managed = {path: CLASS_MANAGED for path in literal.files}
    assert classes_of == managed, f"class_of of #168's lock gave {classes_of}, not {managed} (UB-3)"


# ====================================================================================================================
# Issue #170, verify-01 finding F-5: each rule of D1 "Rules" the reader checks, one lock per rule (AC-1.5, D4)
# ====================================================================================================================

# --- The cases, each led by the mutant of `framework_installer.lock` that drops the rule's check (verify-01) ---------
CASE_CLASSES_NOT_AN_OBJECT = "L1-classes-not-an-object"
CASE_REASONS_NOT_TEXT = "L1-reasons-value-not-text"
CASE_OVERLAY_NOT_AN_OBJECT = "L2-overlays-item-not-an-object"
CASE_ENTRIES_NOT_AN_OBJECT = "L3-framework-entries-not-an-object"
CASE_BLANK_REASON = "L4-blank-reason"
CASE_ENTRY_KEY_IS_FILES_KEY = "L5-framework-entries-key-is-files-key"
CASE_ENTRY_KEY_NOT_STRUCTURED = "L6-framework-entries-key-not-structured"
CASE_SECTION_OF_TWO_STRINGS = "L7-section-identity-of-two-strings"
CASE_ENTRY_KEY_TOLERANT = "L8-framework-entries-key-class-tolerant"
RULE_CASE_NAMES: Tuple[str, ...] = (
    CASE_CLASSES_NOT_AN_OBJECT,
    CASE_REASONS_NOT_TEXT,
    CASE_OVERLAY_NOT_AN_OBJECT,
    CASE_ENTRIES_NOT_AN_OBJECT,
    CASE_BLANK_REASON,
    CASE_ENTRY_KEY_IS_FILES_KEY,
    CASE_ENTRY_KEY_NOT_STRUCTURED,
    CASE_SECTION_OF_TWO_STRINGS,
    CASE_ENTRY_KEY_TOLERANT,
)
#: A reason of white space alone (D1 "Rules": a `project` path's reason is not blank).
BLANK_REASON = "   "
#: A `CLAUDE.md` section's heading line, and a second string no `SectionFormat` identity holds (D4).
SECTION_HEADING = f"{HEADING_PREFIX}House rules"
SECTION_SECOND_PART = "a second string"
#: The words of each rule's problem line, as `framework_installer.lock` writes them (D1 "Rules").
SHAPE_OBJECT_OF_PATH = "is not an object of path to"
SHAPE_LIST_OF_OBJECTS = "is not a list of objects"
SHAPE_OBJECT_OF_IDENTITIES = "is not an object of path to lists of identities"
BLANK_REASON_WORDS = "blank reason"
FILES_KEY_TOO_WORDS = f"which is a {JSON_FILES} key too"
NONE_OF_STRUCTURED_WORDS = f"which is none of {', '.join(STRUCTURED_TARGETS)}"
NOT_AN_IDENTITY_WORDS = "is not an identity of its format"
NEITHER_STRUCTURED_NOR_PROJECT_WORDS = f"is neither {CLASS_STRUCTURED} nor {CLASS_PROJECT}"


@dataclass(frozen=True)
class RuleCase:
    """One lock that breaks exactly one rule of D1 "Rules": the valid lock files it changes (JSON members and checksum
    file), the changed ones, and the texts its one problem line names."""

    valid_document: Mapping[str, Any]
    valid_checksums: bytes
    document: Mapping[str, Any]
    checksums: bytes
    needles: Tuple[str, ...]


def with_entries(
    *, document: Mapping[str, Any], path: str, identities: Sequence[Identity], value: str
) -> Dict[str, Any]:
    """`document` with the framework entries of `path` set to `identities` and the class of `path` to `value`."""
    entries = {**document[JSON_FRAMEWORK_ENTRIES], path: [list(identity) for identity in identities]}
    changed = with_member(document=document, name=JSON_FRAMEWORK_ENTRIES, value=entries)
    return with_class(document=changed, path=path, value=value)


def rule_cases() -> Dict[str, RuleCase]:
    """verify-01 F-5's cases, by name: L1 to L3 change a member's shape, so the reader stops before the rules and each
    is the lock without that member once the shape check is dropped (`fixture_literal`'s, or `base_record`'s without
    overlays, both valid); L4 to L8 change `base_record` in one point that no other rule judges."""
    plain = fixture_literal()
    plain_document = plain.document()
    plain_checksums = checksum_file(digests=plain.digests())
    base = base_record()
    base_document = base.document()
    base_checksums = base.checksums()
    overlay_as_path = [
        fx.GUIDE_TARGET if index == FRONT_MATTER_INDEX else item
        for index, item in enumerate(base_document[JSON_OVERLAYS])
    ]
    entries_without_paths = [list(identity) for identity in BASE_FRAMEWORK_ENTRIES[SETTINGS_TARGET]]
    gitignore_digest = sha256_hex(data=fx.GITIGNORE_BYTES)
    plain_cases = {
        CASE_CLASSES_NOT_AN_OBJECT: (
            with_member(document=plain_document, name=JSON_CLASSES, value=sorted(plain.files)),
            (f"{JSON_CLASSES} {SHAPE_OBJECT_OF_PATH}",),
        ),
        CASE_REASONS_NOT_TEXT: (
            with_member(document=plain_document, name=JSON_REASONS, value={fx.UTIL_TARGET: [UTIL_REASON]}),
            (f"{JSON_REASONS} {SHAPE_OBJECT_OF_PATH}",),
        ),
        CASE_ENTRIES_NOT_AN_OBJECT: (
            with_member(document=plain_document, name=JSON_FRAMEWORK_ENTRIES, value=entries_without_paths),
            (f"{JSON_FRAMEWORK_ENTRIES} {SHAPE_OBJECT_OF_IDENTITIES}",),
        ),
    }
    base_cases = {
        CASE_OVERLAY_NOT_AN_OBJECT: (
            with_member(document=base_document, name=JSON_OVERLAYS, value=overlay_as_path),
            (f"{JSON_OVERLAYS} {SHAPE_LIST_OF_OBJECTS}",),
        ),
        CASE_BLANK_REASON: (
            with_reason(document=base_document, path=fx.UTIL_TARGET, value=BLANK_REASON),
            (fx.UTIL_TARGET, BLANK_REASON_WORDS),
        ),
        CASE_ENTRY_KEY_NOT_STRUCTURED: (
            with_entries(
                document=base_document, path=EXTRA_TARGET, identities=((SECTION_HEADING,),), value=CLASS_STRUCTURED
            ),
            (EXTRA_TARGET, NONE_OF_STRUCTURED_WORDS),
        ),
        CASE_SECTION_OF_TWO_STRINGS: (
            with_entries(
                document=base_document,
                path=CLAUDE_MD_TARGET,
                identities=((SECTION_HEADING, SECTION_SECOND_PART),),
                value=CLASS_STRUCTURED,
            ),
            (CLAUDE_MD_TARGET, SECTION_SECOND_PART, NOT_AN_IDENTITY_WORDS),
        ),
        CASE_ENTRY_KEY_TOLERANT: (
            with_class(document=base_document, path=GITIGNORE_TARGET, value=CLASS_TOLERANT),
            (GITIGNORE_TARGET, CLASS_TOLERANT, NEITHER_STRUCTURED_NOR_PROJECT_WORDS),
        ),
    }
    cases = {
        name: RuleCase(
            valid_document=plain_document,
            valid_checksums=plain_checksums,
            document=document,
            checksums=plain_checksums,
            needles=needles,
        )
        for name, (document, needles) in plain_cases.items()
    }
    cases.update(
        {
            name: RuleCase(
                valid_document=base_document,
                valid_checksums=base_checksums,
                document=document,
                checksums=base_checksums,
                needles=needles,
            )
            for name, (document, needles) in base_cases.items()
        }
    )
    # L5: `.gitignore`, a `framework_entries` key of the class `structured` with an identity of its format, recorded as
    # a `files` key too, with its checksum line: no rule but "no `framework_entries` key is a `files` key" judges it.
    cases[CASE_ENTRY_KEY_IS_FILES_KEY] = RuleCase(
        valid_document=base_document,
        valid_checksums=base_checksums,
        document=with_file(document=base_document, target=GITIGNORE_TARGET, source=fx.UNMAPPED_SOURCE),
        checksums=checksum_file(digests={**base.digests, GITIGNORE_TARGET: gitignore_digest}),
        needles=(GITIGNORE_TARGET, FILES_KEY_TOO_WORDS),
    )
    return cases


def refusal_problems(*, lock_module: ModuleType, errors: ModuleType, root: Path) -> Tuple[str, Tuple[str, ...]]:
    """`lock_outcome`'s kind and problem lines."""
    kind, _, problems = lock_outcome(lock_module=lock_module, errors=errors, root=root)
    return kind, problems


@pytest.mark.parametrize(argnames="case_name", argvalues=RULE_CASE_NAMES)
def test_read_lock_refuses_each_rule(tmp_path: Path, case_name: str) -> None:
    """verify-01 F-5, mutants L1 to L8 (AC-1.5; D1 "Rules", D4), one per case id: the valid lock is read; the case's
    lock, which breaks exactly one rule, is refused by `read_lock` with an `InstallerError` that is neither a
    `NoLockError` nor a `RefusedError`, whose details are one problem line naming the case's texts. L1: `classes` not
    an object, `reasons` with a value that is no text; L2: an `overlays` item that is no object; L3:
    `framework_entries` not an object; L4: a blank reason; L5: a `framework_entries` key that is a `files` key too; L6:
    a `framework_entries` key that is none of D3's three paths; L7: a `CLAUDE.md` identity of two strings; L8: a
    `framework_entries` key of the class `tolerant`. Each mutant drops the one check, so `read_lock` reads its case."""
    case = rule_cases()[case_name]
    assert case.document != case.valid_document, f"the case {case_name} does not change the valid lock"
    valid_root = tmp_path / ACCEPTED
    write_lock_files(
        root=valid_root, json_data=lock_json(document=case.valid_document), checksum_data=case.valid_checksums
    )
    root = tmp_path / case_name
    write_lock_files(root=root, json_data=lock_json(document=case.document), checksum_data=case.checksums)
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = load_class_records(installer=installer, names=(NAME_READ_LOCK,))
        errors = installer.module(name=ERRORS_MODULE, names=(*ERROR_NAMES, NAME_REFUSED_ERROR))
        valid = refusal_problems(lock_module=lock_module, errors=errors, root=valid_root)
        refusal, problems = refusal_problems(lock_module=lock_module, errors=errors, root=root)
    assert valid == (ACCEPTED, ()), f"read_lock did not read the valid lock of the {case_name} case: {valid}"
    assert refusal == INSTALLER_ERROR, (
        f"read_lock of the {case_name} lock gave {refusal}, not {INSTALLER_ERROR}: {list(problems)}"
    )
    assert len(problems) == 1, f"the {case_name} lock does not break exactly one rule: {list(problems)}"
    unnamed = [needle for needle in case.needles if not names_needle(text=problems[0], needle=needle)]
    assert unnamed == [], f"read_lock's refusal of the {case_name} lock does not name {unnamed}: {problems[0]}"


# --- #171: the holds the lock records (design D1, D2 and D6) --------------------------------------------------------
NAME_FIELD_HELD_RELEASES = "FIELD_HELD_RELEASES"
NAME_HELD_AFTER = "held_after"
NAME_READ_LOCK_LISTING = "read_lock_listing"
#: The field `Lock` gains (D1); `assert_lock_takes_holds` asserts it before a row builds a `Lock` with it.
LOCK_FIELD_HOLDS = "holds"
JSON_HELD_RELEASES = "held_releases"
LOCK_MEMBERS_WITH_HOLDS = LOCK_MEMBERS | {JSON_HELD_RELEASES}
#: Older than every fixture release.
ANCIENT_TAG = "v2000.01.01"
COUNTER_NINE_TAG = f"{fx.NEWER_TAG}.9"
COUNTER_TEN_TAG = f"{fx.NEWER_TAG}.10"
#: Holds in the order `release_tag_key` gives them, which is not their text order: as text, `COUNTER_TEN_TAG` sorts
#: before `COUNTER_NINE_TAG`.
HOLDS_IN_TAG_ORDER: Tuple[str, ...] = (fx.NEWER_TAG, COUNTER_NINE_TAG, COUNTER_TEN_TAG, fx.SIDE_TAG)
#: The same holds out of order, two of them twice.
HOLDS_OUT_OF_ORDER: Tuple[str, ...] = (
    fx.SIDE_TAG,
    COUNTER_TEN_TAG,
    fx.NEWER_TAG,
    COUNTER_NINE_TAG,
    fx.SIDE_TAG,
    COUNTER_TEN_TAG,
)
LATEST_NAME = "latest"
UNPADDED_TAG = "v2000.1.3"
NO_CALENDAR_DATE_TAG = "v2000.02.30"
#: A release tag after a space: `release_tag_key` matches the whole text, so it refuses it.
SPACED_TAG = f" {fx.NEWER_TAG}"
#: Digits `int` refuses with `ValueError`, past the interpreter's limit on the digits of an integer string, so
#: `release_tag_key` raises on the tag whose counter they are; the guarded reading refuses that tag (design D2).
COUNTER_PAST_THE_DIGIT_LIMIT = "1" * (sys.get_int_max_str_digits() + 1)
TAG_PAST_THE_DIGIT_LIMIT = f"{fx.NEWER_TAG}.{COUNTER_PAST_THE_DIGIT_LIMIT}"
#: Entries of a hold the check's guarded reading of a tag refuses (D1, D2), by case.
REFUSED_HOLD_ENTRIES: Tuple[Tuple[str, object], ...] = (
    ("a-number", 1),
    ("null", None),
    ("true", True),
    ("a-list-of-the-tag", [fx.NEWER_TAG]),
    ("an-object", {JSON_RELEASE_TAG: fx.NEWER_TAG}),
    ("an-empty-string", ""),
    ("latest", LATEST_NAME),
    ("unpadded", UNPADDED_TAG),
    ("no-calendar-date", NO_CALENDAR_DATE_TAG),
    ("after-a-space", SPACED_TAG),
    ("a-counter-past-the-digit-limit", TAG_PAST_THE_DIGIT_LIMIT),
)
#: `held_releases` members that are no list (D1), by case.
NOT_A_LIST_MEMBERS: Tuple[Tuple[str, object], ...] = (
    ("the-tag-as-a-string", fx.NEWER_TAG),
    ("an-object-keyed-by-the-tag", {fx.NEWER_TAG: fx.NEWER_TAG}),
    ("a-number", 1),
    ("null", None),
    ("true", True),
)
#: Empty holds, by case: each renders as the lock built without holds does (D1, UB-5).
EMPTY_HOLDS: Tuple[Tuple[str, Collection[str]], ...] = (
    ("an-empty-tuple", ()),
    ("an-empty-list", []),
    ("an-empty-frozenset", frozenset()),
)
#: `held_after(holds, release)` (D6), by case: the holds, the release, and the tags it keeps, in order.
HELD_AFTER_CASES: Tuple[Tuple[str, Collection[str], str, Tuple[str, ...]], ...] = (
    (
        "newer-kept-each-once-in-tag-order",
        (*HOLDS_OUT_OF_ORDER, fx.OLDER_TAG, ANCIENT_TAG),
        fx.OLDER_TAG,
        HOLDS_IN_TAG_ORDER,
    ),
    ("the-release-itself-dropped", (fx.NEWER_TAG, COUNTER_NINE_TAG), fx.NEWER_TAG, (COUNTER_NINE_TAG,)),
    (
        "a-release-with-a-counter",
        (fx.NEWER_TAG, COUNTER_TEN_TAG, COUNTER_NINE_TAG),
        COUNTER_NINE_TAG,
        (COUNTER_TEN_TAG,),
    ),
    ("every-hold-older", (ANCIENT_TAG, fx.OLDER_TAG, fx.NEWER_TAG), fx.SIDE_TAG, ()),
    ("no-hold", (), fx.NEWER_TAG, ()),
    (
        "a-set-of-holds",
        frozenset(HOLDS_IN_TAG_ORDER),
        fx.NEWER_TAG,
        (COUNTER_NINE_TAG, COUNTER_TEN_TAG, fx.SIDE_TAG),
    ),
)


def assert_lock_takes_holds(*, lock_module: ModuleType) -> None:
    """`Lock` has the field #171 adds, so a row that builds a `Lock` with it fails here, on an assertion, before the
    change (the `tasks.md` preamble)."""
    names = [field.name for field in fields(class_or_instance=lock_module.Lock)]
    assert LOCK_FIELD_HOLDS in names, f"Lock has no field {LOCK_FIELD_HOLDS} (#171 design D1); its fields are {names}"


def assert_counter_past_the_digit_limit() -> None:
    """The premise of the digit-limit case: `int` raises `ValueError` on the counter of `TAG_PAST_THE_DIGIT_LIMIT`."""
    with pytest.raises(expected_exception=ValueError):
        int(COUNTER_PAST_THE_DIGIT_LIMIT)


def held_lock(*, literal: LockLiteral, lock_module: ModuleType, holds: Collection[object]) -> Any:
    """`literal` as the engine's `Lock`, holding `holds`."""
    built = literal.build(lock_module=lock_module)
    return lock_module.Lock(
        release_tag=built.release_tag,
        groups=built.groups,
        files=built.files,
        digests=built.digests,
        left_to_merge=built.left_to_merge,
        holds=holds,
    )


def held_document(*, literal: LockLiteral, member: object) -> Dict[str, Any]:
    """`literal`'s lock JSON members, with `held_releases` set to `member`."""
    return with_member(document=literal.document(), name=JSON_HELD_RELEASES, value=member)


def render_outcome(*, lock_module: ModuleType, errors: ModuleType, lock: Any) -> str:
    """`REFUSED` when `render_lock` raises an `InstallerError` for `lock`, `ACCEPTED` when it renders it, else what it
    raised."""
    try:
        lock_module.render_lock(lock=lock)
    except errors.InstallerError:
        return REFUSED
    except Exception as error:
        return RAISED.format(name=type(error).__name__, error=error)
    return ACCEPTED


def listing_outcome(*, lock_module: ModuleType, root: Path) -> object:
    """What `read_lock_listing` reads in `root`, or what it raised."""
    try:
        return lock_module.read_lock_listing(root=root)
    except Exception as error:
        return RAISED.format(name=type(error).__name__, error=error)


# --- #171 D1, UB-5: render_lock writes the holds --------------------------------------------------------------------


def test_render_lock_writes_holds_sorted_once_and_only_when_held() -> None:
    """#171 design D1, UB-5: `render_lock` writes `held_releases`, the lock's holds sorted by `release_tag_key` and
    each tag once, in the JSON beside the five members; a lock whose holds are empty, and one built without them,
    holds no hold and renders today's bytes, with no `held_releases` member."""
    literal = fixture_literal()
    assert list(HOLDS_IN_TAG_ORDER) != sorted(HOLDS_IN_TAG_ORDER), "the holds must order apart from their text"
    assert len(set(HOLDS_OUT_OF_ORDER)) < len(HOLDS_OUT_OF_ORDER), "the holds must name a tag twice to test the once"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK, NAME_FIELD_HELD_RELEASES))
        assert_lock_takes_holds(lock_module=lock_module)
        member = lock_module.FIELD_HELD_RELEASES
        built = literal.build(lock_module=lock_module)
        default_holds = list(built.holds)
        unheld = dict(lock_module.render_lock(lock=built))
        held = dict(
            lock_module.render_lock(
                lock=held_lock(literal=literal, lock_module=lock_module, holds=HOLDS_OUT_OF_ORDER),
            )
        )
        empty = {
            case: dict(lock_module.render_lock(lock=held_lock(literal=literal, lock_module=lock_module, holds=holds)))
            for case, holds in EMPTY_HOLDS
        }
    assert member == JSON_HELD_RELEASES, f"the lock names its holds {member!r}, not {JSON_HELD_RELEASES!r}"
    assert default_holds == [], f"a Lock built without holds holds {default_holds}"
    checksums = checksum_file(digests=literal.digests())
    expected_held = {
        LOCK_CHECKSUM_PATH: checksums,
        LOCK_JSON_PATH: lock_json(document=held_document(literal=literal, member=list(HOLDS_IN_TAG_ORDER))),
    }
    assert held == expected_held, f"render_lock gave {held!r}, not {expected_held!r}"
    today = {LOCK_CHECKSUM_PATH: checksums, LOCK_JSON_PATH: lock_json(document=literal.document())}
    assert unheld == today, f"a lock built without holds renders {unheld!r}, not {today!r}"
    differing = {case: files for case, files in empty.items() if files != today}
    assert differing == {}, f"a lock with empty holds does not render today's bytes {today!r}: {differing!r}"


def test_render_lock_refuses_a_hold_the_check_refuses() -> None:
    """#171 design D1, D2: `render_lock` refuses with an `InstallerError` a lock that holds, beside a valid hold, an
    entry the check's guarded reading of a tag refuses (no string, a string `release_tag_key` refuses, or one it
    raises `ValueError` on), so the engine never writes a lock `read_lock` would refuse; the valid hold renders."""
    literal = fixture_literal()
    assert_counter_past_the_digit_limit()
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK))
        errors = installer.module(name=ERRORS_MODULE, names=(NAME_INSTALLER_ERROR,))
        assert_lock_takes_holds(lock_module=lock_module)
        valid = render_outcome(
            lock_module=lock_module,
            errors=errors,
            lock=held_lock(literal=literal, lock_module=lock_module, holds=(fx.NEWER_TAG,)),
        )
        refusals = {
            case: render_outcome(
                lock_module=lock_module,
                errors=errors,
                lock=held_lock(literal=literal, lock_module=lock_module, holds=(fx.NEWER_TAG, entry)),
            )
            for case, entry in REFUSED_HOLD_ENTRIES
        }
    assert valid == ACCEPTED, f"render_lock did not render a lock holding {fx.NEWER_TAG}: {valid}"
    not_refused = {case: outcome for case, outcome in refusals.items() if outcome != REFUSED}
    assert not_refused == {}, f"render_lock did not refuse these holds with an InstallerError: {not_refused}"


# --- #171 D1: read_lock reads the holds -----------------------------------------------------------------------------


def test_read_lock_reads_holds_and_refuses_a_member_not_a_list_of_tags(tmp_path: Path) -> None:
    """#171 design D1: `read_lock` reads `held_releases` into `Lock.holds`, no member and `[]` being no hold. A member
    that is no list, and a list holding an entry the check's guarded reading of a tag refuses, are refused with an
    `InstallerError` that is not a `NoLockError` (#168 AC-10.2); `read_lock_listing` (`status`) does not read it."""
    literal = fixture_literal()
    assert_counter_past_the_digit_limit()
    checksums = checksum_file(digests=literal.digests())
    read_cases: Tuple[Tuple[str, Dict[str, Any], Tuple[str, ...]], ...] = (
        ("no-member", literal.document(), ()),
        ("an-empty-list", held_document(literal=literal, member=[]), ()),
        ("holds", held_document(literal=literal, member=list(HOLDS_IN_TAG_ORDER)), HOLDS_IN_TAG_ORDER),
    )
    read_roots: Dict[str, Path] = {}
    for case, document, _ in read_cases:
        read_roots[case] = tmp_path / case
        write_lock_files(root=read_roots[case], json_data=lock_json(document=document), checksum_data=checksums)
    refused_members = (
        *((f"entry-{case}", [fx.NEWER_TAG, entry]) for case, entry in REFUSED_HOLD_ENTRIES),
        *((f"member-{case}", member) for case, member in NOT_A_LIST_MEMBERS),
    )
    refused_roots: Dict[str, Path] = {}
    for case, member in refused_members:
        refused_roots[case] = tmp_path / case
        write_lock_files(
            root=refused_roots[case],
            json_data=lock_json(document=held_document(literal=literal, member=member)),
            checksum_data=checksums,
        )
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_LOCK, NAME_READ_LOCK, NAME_READ_LOCK_LISTING))
        errors = installer.module(name=ERRORS_MODULE, names=ERROR_NAMES)
        assert_lock_takes_holds(lock_module=lock_module)
        read = {case: sorted(lock_module.read_lock(root=root).holds) for case, root in read_roots.items()}
        refusals = {
            case: read_outcome(lock_module=lock_module, errors=errors, root=root)
            for case, root in refused_roots.items()
        }
        listings = {case: listing_outcome(lock_module=lock_module, root=root) for case, root in refused_roots.items()}
    expected_read = {case: sorted(holds) for case, _, holds in read_cases}
    assert read == expected_read, f"read_lock read the holds {read}, not {expected_read}"
    not_refused = {case: outcome for case, outcome in refusals.items() if outcome != REFUSED}
    assert not_refused == {}, (
        f"read_lock did not refuse these {JSON_HELD_RELEASES} members with an InstallerError other than NoLockError: "
        f"{not_refused}"
    )
    listing = (literal.release_tag, sorted(literal.files))
    not_listed = {case: outcome for case, outcome in listings.items() if outcome != listing}
    assert not_listed == {}, f"read_lock_listing did not read {listing} beside these members: {not_listed}"


# --- #171 AC-5.2, D6: the holds newer than a release ----------------------------------------------------------------


def test_held_after() -> None:
    """#171 AC-5.2, design D6: `held_after(holds, release)` gives exactly the tags of `holds` newer than `release` by
    `release_tag_key`, each once and in that order; a tag equal to or older than `release` is left out."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(name=LOCK_MODULE, names=(NAME_HELD_AFTER,))
        found = {
            case: list(lock_module.held_after(holds=holds, release=release))
            for case, holds, release, _ in HELD_AFTER_CASES
        }
    expected = {case: list(kept) for case, _, _, kept in HELD_AFTER_CASES}
    assert found == expected, f"held_after kept {found}, not {expected}"


# --- #171 UB-5: a lock with holds keeps its format and its checksum file --------------------------------------------


def test_lock_with_holds_keeps_format_and_checksums(tmp_path: Path) -> None:
    """#171 UB-5, design D1: a lock with holds keeps `format` 1 and § Lock's five members beside `held_releases`; its
    checksum file is the one the same lock without holds renders, one line per `files` key and none for a hold; and
    `read_lock` reads its five attributes and its holds back."""
    literal = fixture_literal()
    root = tmp_path / PROJECT_DIR
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = installer.module(
            name=LOCK_MODULE, names=(NAME_LOCK, NAME_RENDER_LOCK, NAME_READ_LOCK, NAME_LOCK_FORMAT)
        )
        assert_lock_takes_holds(lock_module=lock_module)
        lock_format = lock_module.LOCK_FORMAT
        rendered = dict(
            lock_module.render_lock(
                lock=held_lock(literal=literal, lock_module=lock_module, holds=HOLDS_IN_TAG_ORDER),
            )
        )
        unheld = dict(lock_module.render_lock(lock=literal.build(lock_module=lock_module)))
        write_rendered(root=root, rendered=rendered)
        read = lock_module.read_lock(root=root)
        read_holds = sorted(read.holds)
        attributes = read_back(lock=read)
    document = json.loads(rendered[LOCK_JSON_PATH].decode(encoding=TEXT_ENCODING))
    value = document.get(JSON_FORMAT)
    assert (lock_format, type(value), value) == (KNOWN_FORMAT, int, KNOWN_FORMAT), (
        f"a lock with holds records {JSON_FORMAT} {value!r}; the engine's format is {lock_format!r}"
    )
    members = sorted(document)
    assert members == sorted(LOCK_MEMBERS_WITH_HOLDS), f"the lock JSON with holds holds the members {members}"
    expected_checksums = checksum_file(digests=literal.digests())
    assert rendered[LOCK_CHECKSUM_PATH] == expected_checksums, (
        f"the checksum file of a lock with holds is {rendered[LOCK_CHECKSUM_PATH]!r}, not {expected_checksums!r}"
    )
    assert unheld[LOCK_CHECKSUM_PATH] == rendered[LOCK_CHECKSUM_PATH], (
        "the checksum file of a lock with holds is not the one of the same lock without holds"
    )
    lines = rendered[LOCK_CHECKSUM_PATH].decode(encoding=TEXT_ENCODING).splitlines()
    named = sorted(line.partition(DIGEST_SEPARATOR)[2] for line in lines)
    assert named == sorted(document[JSON_FILES]), f"the checksum file names {named}, not the files keys"
    expected = expected_read_back(literal=literal)
    assert attributes == expected, f"read_lock read back {attributes}, not {expected}"
    assert read_holds == sorted(HOLDS_IN_TAG_ORDER), f"read_lock read the holds {read_holds}"


# --- #170 D1 with #171 D1: the class records and the holds in one lock -----------------------------------------------
NAME_LOCK_FROM_BYTES = "lock_from_bytes"
COMBINED_DIR = "class-records-and-holds"


def held_class_record_lock(
    *, record: ClassRecordLock, lock_module: ModuleType, overlays_module: ModuleType, holds: Collection[str]
) -> Any:
    """`record` as the engine's `Lock`, built by keyword with its nine fields and holding `holds`."""
    built = record.build(lock_module=lock_module, overlays_module=overlays_module)
    return lock_module.Lock(
        release_tag=built.release_tag,
        groups=built.groups,
        files=built.files,
        digests=built.digests,
        left_to_merge=built.left_to_merge,
        classes=built.classes,
        reasons=built.reasons,
        overlays=built.overlays,
        framework_entries=built.framework_entries,
        holds=holds,
    )


def test_lock_with_class_records_and_holds_round_trips(tmp_path: Path) -> None:
    """#170 D1 and #171 D1 together: a lock with the four class records and holds out of order renders the test's own
    JSON, the records beside `held_releases` in tag order, and the checksum file of the same lock without either;
    `read_lock` and `lock_from_bytes` each read every record and the holds back; `own PATH --reason TEXT` keeps the
    holds and every other record, gives the path `project` and the reason, and leaves the checksum file as it was."""
    record = base_record()
    root = tmp_path / COMBINED_DIR
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        lock_module = load_class_records(
            installer=installer, names=(NAME_LOCK, NAME_RENDER_LOCK, NAME_READ_LOCK, NAME_LOCK_FROM_BYTES)
        )
        assert_lock_takes_holds(lock_module=lock_module)
        overlays_module = installer.module(name=OVERLAYS_MODULE, names=(NAME_OVERLAY,))
        cli = installer.module(name=CLI_MODULE, names=(NAME_MAIN,))
        lock = held_class_record_lock(
            record=record, lock_module=lock_module, overlays_module=overlays_module, holds=HOLDS_OUT_OF_ORDER
        )
        rendered = dict(lock_module.render_lock(lock=lock))
        plain = dict(lock_module.render_lock(lock=fixture_literal().build(lock_module=lock_module)))
        write_rendered(root=root, rendered=rendered)
        reads = {
            NAME_READ_LOCK: lock_module.read_lock(root=root),
            NAME_LOCK_FROM_BYTES: lock_module.lock_from_bytes(
                document=rendered[LOCK_JSON_PATH], checksums=rendered[LOCK_CHECKSUM_PATH]
            ),
        }
        owned = run_verb(cli=cli, root=root, arguments=own_arguments())
    held = with_member(document=record.document(), name=JSON_HELD_RELEASES, value=list(HOLDS_IN_TAG_ORDER))
    expected = {LOCK_CHECKSUM_PATH: record.checksums(), LOCK_JSON_PATH: lock_json(document=held)}
    assert rendered == expected, f"render_lock gave {rendered!r}, not {expected!r}"
    assert rendered[LOCK_CHECKSUM_PATH] == plain[LOCK_CHECKSUM_PATH], (
        "the checksum file of a lock with class records and holds is not the one of the same lock without either"
    )
    views = {name: (lock_view(lock=read), sorted(read.holds)) for name, read in reads.items()}
    expected_views = {name: (record.view(), sorted(HOLDS_IN_TAG_ORDER)) for name in reads}
    assert views == expected_views, f"the readers read back {views}, not {expected_views}"
    assert owned.status == EXIT_SUCCESS, f"{VERB_OWN} {OWN_PATH} on a lock with holds: {owned.described()}"
    project = with_class(document=held, path=OWN_PATH, value=CLASS_PROJECT)
    expected_owned = lock_json(document=with_reason(document=project, path=OWN_PATH, value=OWN_REASON))
    written = (root / LOCK_JSON_PATH).read_bytes()
    assert written == expected_owned, f"{VERB_OWN} wrote {written!r}, not {expected_owned!r}"
    checksums = (root / LOCK_CHECKSUM_PATH).read_bytes()
    assert checksums == rendered[LOCK_CHECKSUM_PATH], f"{VERB_OWN} changed the checksum file to {checksums!r}"
