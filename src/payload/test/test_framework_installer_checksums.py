"""Tests of the installer engine's digests and checksum file, ``framework_installer.checksums`` (issue #168,
``tasks.md`` task 2.2; AC-2.2, AC-3.5; design D11 and § Lock and checksum file).

Loading: the shared ``framework_installer_fixtures.py`` is loaded by path at import, as the wrapper suites load
``github_wrapper_fixtures.py``. The engine is loaded by ``load_installer(monkeypatch=...)`` in each test's own body,
inside its ``pytest.MonkeyPatch.context()``, never at module level, in a pytest fixture or in a ``@given`` function
(the ``tasks.md`` preamble). A missing engine module therefore fails each test on that assertion, and each name a test
reads is asserted defined before it is read.

What the tests read of ``framework_installer.checksums`` (design § Components names the functions; the signatures are
these):

* ``normalised(*, data)``: ``data`` (``bytes``) with each CR LF read as LF, the reading ``normalised`` in
  ``test/test_toolchain_integrity.py`` makes (D11).
* ``digest(*, data)``: the SHA-256 of ``normalised(data=data)`` as 64 lower-case hexadecimal digits (``str``), the
  form ``sha256sum`` prints.
* ``render_checksums(*, digests)``: the checksum file (``bytes``, UTF-8) for a mapping of install path to digest: one
  ``<hex>␠␠<path>`` line per path, each ending in LF, sorted by path, and no other line (§ Lock and checksum file;
  GNU coreutils "cksum output modes", untagged, text mode).
* ``parse_checksums(*, data)``: the mapping of install path to digest that such a file holds.

Rows:

* ``test_one_line_per_file`` (AC-2.2): Hypothesis over maps of install path to content. The paths are in the domain
  ``paths.checked_path`` accepts (§ Security "Paths from tree listings and the lock"), spaces, a leading ``*`` and
  non-ASCII names among them; the contents hold CR LF among them. ``digest`` of each content equals the test's own
  ``hashlib`` digest of its CR LF read as LF. ``render_checksums`` of the test's digests holds exactly one LF line per
  path and equals the file the test builds itself; ``parse_checksums`` of that file returns the digests.
* ``test_digest_ignores_crlf`` (AC-3.5, D11): Hypothesis over LF contents (no CR LF; lone CRs among them, as a release
  blob holds no CR LF): ``digest(c) == digest(c with LF→CRLF)``, both equal ``hashlib``'s digest of ``c``'s raw
  bytes (what ``sha256sum`` prints for the file on an LF checkout, AC-2.3), and ``normalised`` reads the CR LF form
  back as ``c``.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_installer_checksums.py`` (pure: no git, no network).
"""

from __future__ import annotations

import hashlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Mapping, Tuple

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
CHECKSUMS_MODULE = "checksums"
NAME_NORMALISED = "normalised"
NAME_DIGEST = "digest"
NAME_RENDER_CHECKSUMS = "render_checksums"
NAME_PARSE_CHECKSUMS = "parse_checksums"

# --- The checksum file (§ Lock and checksum file; coreutils "cksum output modes") -----------------------------------
TEXT_ENCODING = "utf-8"
LINE_FEED = "\n"
LF = b"\n"
CR = b"\r"
CRLF = b"\r\n"
#: The untagged format's separator in text mode: a space, then the mode flag ` ` (a `*` would mean binary).
DIGEST_SEPARATOR = "  "

# --- The property domains -------------------------------------------------------------------------------------------
PROPERTY_EXAMPLES = 200
MAP_MAX_SIZE = 8
COMPONENT_MAX_SIZE = 10
COMPONENTS_MAX = 3
CONTENT_MAX_SIZE = 48
SEGMENT_MAX_SIZE = 16
SEGMENTS_MAX = 6
PATH_SEPARATOR = "/"
#: The components `checked_path` refuses in any case (git `path.c` `is_ntfs_dotgit`).
RESERVED_COMPONENTS = frozenset({".git", "git~1"})
TRAILING_PERIOD = "."
#: Characters that bias the generated names toward the checksum format's own separators and mode flag.
NAME_LOOKALIKES = (" ", "*", "-", "#")
#: Contents with CR LF and lone CR among them, so the map's digests exercise the CR LF reading.
CONTENT_EXAMPLES: Tuple[bytes, ...] = (b"", LF, CRLF, b"a\r\nb\r\n", b"a\nb\n", b"a\rb\n", CR)
#: Line texts with a lone CR inside them; none ends in CR, so a join with LF makes no CR LF.
SEGMENT_EXAMPLES: Tuple[bytes, ...] = (b"", b" ", b"a\rb", b"\r ", b"# House rules")


# --- Values the tests compute themselves ----------------------------------------------------------------------------


def lf_reading(*, data: bytes) -> bytes:
    """`data` with each CR LF read as LF (the reading of `test/test_toolchain_integrity.py`'s `normalised`)."""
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


def accepted_component(component: str) -> bool:
    """A name component `checked_path` accepts: not `.git` or `git~1` in any case, not ending in a space or a period
    (`.` and `..` end in one)."""
    last = component[-1:]
    return component.lower() not in RESERVED_COMPONENTS and not last.isspace() and last != TRAILING_PERIOD


def install_path(components: List[str]) -> str:
    return PATH_SEPARATOR.join(components)


def ends_without_cr(segment: bytes) -> bool:
    """A line text that neither holds CR LF nor ends in CR, so joining such texts with LF makes no CR LF."""
    return CRLF not in segment and not segment.endswith(CR)


def lf_content(segments: List[bytes]) -> bytes:
    return LF.join(segments)


def holds_no_crlf(content: bytes) -> bool:
    return CRLF not in content


#: The characters of a name component: UTF-8, no control, format, private or unassigned character, no line or
#: paragraph separator, and none of `/`, `\` and `:`.
COMPONENT_CHARACTERS = st.one_of(
    st.sampled_from(NAME_LOOKALIKES),
    st.characters(codec=TEXT_ENCODING, exclude_categories=("C", "Zl", "Zp"), exclude_characters="/\\:"),
)
COMPONENTS = st.text(alphabet=COMPONENT_CHARACTERS, min_size=1, max_size=COMPONENT_MAX_SIZE).filter(accepted_component)
INSTALL_PATHS = st.lists(elements=COMPONENTS, min_size=1, max_size=COMPONENTS_MAX).map(install_path)
CONTENTS = st.one_of(st.binary(max_size=CONTENT_MAX_SIZE), st.sampled_from(CONTENT_EXAMPLES))
FILE_MAPS = st.dictionaries(keys=INSTALL_PATHS, values=CONTENTS, max_size=MAP_MAX_SIZE)
SEGMENTS = st.one_of(st.binary(max_size=SEGMENT_MAX_SIZE), st.sampled_from(SEGMENT_EXAMPLES)).filter(ends_without_cr)
LF_CONTENTS = st.one_of(
    st.lists(elements=SEGMENTS, max_size=SEGMENTS_MAX).map(lf_content),
    st.sampled_from((b"", LF, LF * 3, b"a\rb\n", b"a\n\nb\n", CR)),
).filter(holds_no_crlf)


# --- AC-2.2: one line per framework file ----------------------------------------------------------------------------


def test_one_line_per_file() -> None:
    """AC-2.2, § Lock and checksum file: `render_checksums` gives exactly one `<hex>␠␠<path>` LF line per path, sorted
    by path, and `parse_checksums` returns the map; `digest` is the SHA-256 of the content with CR LF read as LF."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        checksums = installer.module(
            name=CHECKSUMS_MODULE, names=(NAME_DIGEST, NAME_RENDER_CHECKSUMS, NAME_PARSE_CHECKSUMS)
        )

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(files=FILE_MAPS)
        @hypothesis.example(files={fx.HOUSE_RULES_TARGET: b"# House rules\r\n", "*star.md": b"", "a/b c.md": LF})
        def the_line_property(files: Dict[str, bytes]) -> None:
            digests = {path: sha256_hex(data=lf_reading(data=content)) for path, content in files.items()}
            computed = {path: checksums.digest(data=content) for path, content in files.items()}
            assert computed == digests, f"digest of {files!r} is not the SHA-256 of the content with CR LF read as LF"
            rendered = checksums.render_checksums(digests=digests)
            assert isinstance(rendered, bytes), f"render_checksums gave {type(rendered).__name__}, not the file's bytes"
            lines = rendered.split(sep=LF)
            assert lines[-1] == b"", f"the checksum file {rendered!r} does not end in a line feed"
            assert len(lines) - 1 == len(files), f"{len(lines) - 1} lines for {len(files)} paths: {rendered!r}"
            expected = checksum_file(digests=digests)
            assert rendered == expected, f"render_checksums gave {rendered!r}, not {expected!r}"
            parsed = checksums.parse_checksums(data=expected)
            assert dict(parsed) == digests, f"parse_checksums read {parsed!r} from {expected!r}, not {digests!r}"

        the_line_property()


# --- AC-3.5: the digest is the same on a CRLF checkout --------------------------------------------------------------


def test_digest_ignores_crlf() -> None:
    """AC-3.5, D11: `digest(c) == digest(c with LF→CRLF)` for an LF content `c`, both equal to the SHA-256 of `c`'s
    raw bytes, and `normalised` reads the CR LF form back as `c`."""
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        checksums = installer.module(name=CHECKSUMS_MODULE, names=(NAME_NORMALISED, NAME_DIGEST))

        @hypothesis.settings(max_examples=PROPERTY_EXAMPLES, deadline=None)
        @hypothesis.given(content=LF_CONTENTS)
        @hypothesis.example(content=fx.GUIDE_OLDER)
        def the_crlf_property(content: bytes) -> None:
            crlf = content.replace(LF, CRLF)
            raw = sha256_hex(data=content)
            assert checksums.digest(data=content) == raw, f"digest of {content!r} is not its SHA-256"
            assert checksums.digest(data=crlf) == checksums.digest(data=content), (
                f"digest of {crlf!r} differs from digest of {content!r}"
            )
            assert checksums.normalised(data=crlf) == content, f"normalised did not read {crlf!r} back as {content!r}"
            assert checksums.normalised(data=content) == content, f"normalised changed the LF content {content!r}"

        the_crlf_property()
