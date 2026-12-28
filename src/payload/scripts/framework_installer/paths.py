"""The installer engine's path checks (issue #168, design § Components and § Security Considerations, "Paths from tree
listings and the lock"): ``checked_path`` and ``target_on_disk``.

``checked_path`` judges one ``/``-separated path text, a source or an install path from a release's tree listing or
from the lock. It refuses a path that is empty, absolute (a leading ``/``) or holds a ``\\``; a path with a component
that is empty, ``.`` or ``..``; a path that holds a ``:``, a control character (Unicode general category ``Cc``) or a
non-UTF-8 name (the ``surrogateescape`` decoding of its bytes, so a lone surrogate); and a path with a component that
is ``.git`` or ``git~1`` in any case (git ``path.c`` ``is_ntfs_dotgit``) or that ends in a space or a period, the two
characters Windows trims from a name's end. No accepted path holds a line break or a backslash, so the checksum file
needs no ``sha256sum`` escaping (design § Lock and checksum file), and none leaves the root.

``target_on_disk`` judges where an accepted install path lands below the project root: it reads each component below
the root with ``Path.lstat()`` and refuses a symlink or, on Windows, an entry whose ``st_reparse_tag`` is
``stat.IO_REPARSE_TAG_MOUNT_POINT`` (a junction), so no write, delete or read of a framework file leaves the root.
The root itself is not judged, and a component that does not exist yet ends the walk.

Each refusal raises ``RefusedError`` (a refusal before any write, design D8 "Order") naming the path and the clause it
breaks; the path is shown through ``repr``, so a control character or a lone surrogate in it cannot break a log line.
Standard library only, and pure: no process, no git runner.
"""

from __future__ import annotations

import os
import stat
import sys
import unicodedata
from pathlib import Path
from typing import FrozenSet, List, Tuple

from framework_installer.errors import InstallerError, RefusedError

# --- The path rule (design § Security Considerations, "Paths from tree listings and the lock") ----------------------
SEPARATOR = "/"
TEXT_ENCODING = "utf-8"
#: Unicode general category of a control character (U+0000 to U+001F and U+007F to U+009F).
CONTROL_CATEGORY = "Cc"
#: The characters the rule refuses anywhere in a path, besides the control characters.
REFUSED_CHARACTERS: FrozenSet[str] = frozenset({"\\", ":"})
#: The components the rule refuses: empty (a leading, doubled or trailing separator), `.` and `..`.
DOT_COMPONENTS: FrozenSet[str] = frozenset({"", ".", ".."})
#: The names the rule refuses in any case of their letters (git `path.c` `is_ntfs_dotgit`), lower case.
GIT_NAMES: FrozenSet[str] = frozenset({".git", "git~1"})
#: The characters a refused component ends in: Windows trims both from a name's end.
TRIMMED_ENDINGS: Tuple[str, ...] = (" ", ".")
#: How `target_on_disk` names the path it judges.
TARGET_WHAT = "target"


# --- checked_path ---------------------------------------------------------------------------------------------------


def _refuse(*, what: str, text: str, reason: str) -> RefusedError:
    """The refusal of `text`, the path `what` names, for `reason`."""
    return RefusedError(message=f"{what} {text!r} is refused: {reason}")


def _check_characters(*, text: str, what: str) -> None:
    """Refuses a `\\`, a `:` or a control character anywhere in `text`, and a `text` that is not UTF-8."""
    for character in text:
        if character in REFUSED_CHARACTERS or unicodedata.category(character) == CONTROL_CATEGORY:
            raise _refuse(what=what, text=text, reason=f"it holds the character {character!r}")
    try:
        text.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        raise _refuse(what=what, text=text, reason=f"it is not a {TEXT_ENCODING} name") from None


def _check_component(*, component: str, text: str, what: str) -> None:
    """Refuses a `component` of `text` that is empty, `.` or `..`, that is `.git` or `git~1` in any case, or that ends
    in a space or a period."""
    if component in DOT_COMPONENTS:
        raise _refuse(what=what, text=text, reason=f"it has the component {component!r}")
    if component.lower() in GIT_NAMES:
        raise _refuse(what=what, text=text, reason=f"its component {component!r} names git's own directory")
    if component.endswith(TRIMMED_ENDINGS):
        raise _refuse(what=what, text=text, reason=f"its component {component!r} ends in a space or a period")


def checked_path(*, text: str, what: str) -> str:
    """`text` when the path rule accepts it; a path the rule refuses raises `RefusedError` naming `what`, the path and
    the clause it breaks."""
    if not text:
        raise RefusedError(message=f"{what} is refused: it is empty")
    if text.startswith(SEPARATOR):
        raise _refuse(what=what, text=text, reason="it is absolute")
    _check_characters(text=text, what=what)
    for component in text.split(sep=SEPARATOR):
        _check_component(component=component, text=text, what=what)
    return text


# --- target_on_disk -------------------------------------------------------------------------------------------------


def _is_link(*, status: os.stat_result) -> bool:
    """`status`, read by `Path.lstat()`, is a symlink or, on Windows, a junction (a mount-point reparse point)."""
    if stat.S_ISLNK(status.st_mode):  # S_ISLNK takes its mode positionally
        return True
    if sys.platform == "win32":  # not os.name: mypy narrows on sys.platform, and st_reparse_tag is Windows-only
        return status.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
    return False


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


def target_on_disk(*, root: Path, path: str) -> Path:
    """The file `path` (an install path, `/`-separated) names below `root`, when no component of it below `root` is a
    symlink or a junction; one that is raises `RefusedError` naming it. A component that does not exist yet ends the
    walk, and `root` itself is not judged."""
    parts = checked_path(text=path, what=TARGET_WHAT).split(sep=SEPARATOR)
    walked: List[str] = []
    current = root
    for part in parts:
        walked.append(part)
        current = current / part
        try:
            status = current.lstat()
        except (FileNotFoundError, NotADirectoryError):
            break
        except OSError as error:
            raise InstallerError(
                message=f"{TARGET_WHAT} {path!r}: {SEPARATOR.join(walked)!r} cannot be read: {_reason(error=error)}"
            ) from None
        if _is_link(status=status):
            raise RefusedError(
                message=f"{TARGET_WHAT} {path!r} is refused: {SEPARATOR.join(walked)!r} below the root is a link"
            )
    return root.joinpath(*parts)
