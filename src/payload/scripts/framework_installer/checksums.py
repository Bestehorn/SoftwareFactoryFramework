"""The installer engine's digests and checksum file (issue #168, design D11 and § Lock and checksum file).

``normalised`` reads each CR LF of a content as LF, the reading of ``normalised`` in
``test/test_toolchain_integrity.py``, and ``digest`` is the SHA-256 of that reading as 64 lower-case hexadecimal
digits, the form ``sha256sum`` prints. A release blob holds no CR LF (D11), so on an LF checkout the raw ``sha256sum``
of an installed file equals its digest (AC-2.3), and a CRLF checkout of the same file has the same digest (AC-3.5).

``render_checksums`` writes ``config/framework-lock.sha256``: one ``<hex>␠␠<path>`` line per install path, each
ending in LF, sorted by path, as UTF-8 and nothing else (AC-2.2): GNU coreutils' untagged output in text mode, where
the second space is the mode flag. No escaping is needed, because ``paths.checked_path`` refuses a backslash, a CR and
an LF in an install path. ``parse_checksums`` reads such a file back, with each CR LF read as LF first, so a CRLF
checkout of the file reads as the file the engine wrote; a line that is not one of that format, a path named twice, a
text that is not UTF-8 or a file that does not end in LF raises ``InstallerError``.

Pure and standard library only: no process, no file and no git runner.
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, FrozenSet, List, Mapping

from framework_installer.errors import InstallerError

# --- The CR LF reading (design D11) ---------------------------------------------------------------------------------
LF = b"\n"
CRLF = b"\r\n"

# --- The checksum file (§ Lock and checksum file; coreutils "cksum output modes", untagged, text mode) ---------------
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
#: A space, then the text-mode flag ` ` (a `*` would mean binary).
DIGEST_SEPARATOR = "  "
LINE_FORMAT = "{digest}" + DIGEST_SEPARATOR + "{path}" + LINE_END
#: A SHA-256 as `sha256sum` prints it.
HEX_DIGEST_RE = re.compile(pattern=r"[0-9a-f]{64}")
#: One line of the file without its LF: group 1 is the digest, group 2 the install path.
CHECKSUM_LINE_RE = re.compile(pattern=r"([0-9a-f]{64})" + DIGEST_SEPARATOR + r"(.+)")
DIGEST_GROUP = 1
PATH_GROUP = 2
#: The characters an install path cannot hold and still stand in one line of the file.
LINE_BREAKS: FrozenSet[str] = frozenset({"\n", "\r"})


# --- Digests (design D11) -------------------------------------------------------------------------------------------


def normalised(*, data: bytes) -> bytes:
    """`data` with each CR LF read as LF."""
    return data.replace(CRLF, LF)  # bytes.replace takes its values positionally


def digest(*, data: bytes) -> str:
    """The SHA-256 of `normalised(data=data)` as 64 lower-case hexadecimal digits."""
    hasher = hashlib.sha256()
    hasher.update(normalised(data=data))  # a hash object's update takes its value positionally
    return hasher.hexdigest()


# --- The checksum file (§ Lock and checksum file) -------------------------------------------------------------------


def _line(*, path: str, file_digest: str) -> str:
    """The line of `path`, LF included; a digest that is not 64 lower-case hexadecimal digits, or a path that is empty
    or holds a CR or an LF, raises, since its line would not read back as itself."""
    if HEX_DIGEST_RE.fullmatch(string=file_digest) is None:
        raise InstallerError(message=f"the digest {file_digest!r} of {path!r} is not a SHA-256 in lower-case hex")
    if not path or not LINE_BREAKS.isdisjoint(path):
        raise InstallerError(message=f"the install path {path!r} cannot stand in one line of the checksum file")
    return LINE_FORMAT.format(digest=file_digest, path=path)


def render_checksums(*, digests: Mapping[str, str]) -> bytes:
    """The checksum file of `digests`, install path to digest: one `<hex>␠␠<path>` LF line per path, sorted by path,
    as UTF-8; a path that is not UTF-8 raises."""
    text = "".join(_line(path=path, file_digest=digests[path]) for path in sorted(digests))
    try:
        return text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        raise InstallerError(message=f"an install path of the checksum file is not {TEXT_ENCODING}") from None


def _lines(*, data: bytes) -> List[str]:
    """The lines of the checksum file `data`, without their LF, after the CR LF reading; a text that is not UTF-8 or
    a file that does not end in LF raises."""
    try:
        text = normalised(data=data).decode(encoding=TEXT_ENCODING)
    except UnicodeDecodeError:
        raise InstallerError(message=f"the checksum file is not {TEXT_ENCODING}") from None
    if not text:
        return []
    if not text.endswith(LINE_END):
        raise InstallerError(message="the checksum file does not end in a line feed")
    return text[: -len(LINE_END)].split(sep=LINE_END)


def parse_checksums(*, data: bytes) -> Mapping[str, str]:
    """The install path to digest map that the checksum file `data` holds; a line that is not `<hex>␠␠<path>`, or a
    path on more than one line, raises naming the line."""
    digests: Dict[str, str] = {}
    for number, line in enumerate(_lines(data=data), start=1):
        match = CHECKSUM_LINE_RE.fullmatch(string=line)
        if match is None:
            raise InstallerError(message=f"line {number} of the checksum file is not `<sha256>  <path>`: {line!r}")
        path = match.group(PATH_GROUP)
        if path in digests:
            raise InstallerError(message=f"line {number} of the checksum file names {path!r} again")
        digests[path] = match.group(DIGEST_GROUP)
    return digests
