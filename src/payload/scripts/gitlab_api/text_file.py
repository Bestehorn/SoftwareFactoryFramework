"""The text reader (issue #187, design.md D1): one text, shipped byte for byte as ``github_api/text_file.py`` and
``gitlab_api/text_file.py``.

Every free-text input of both wrappers has a file option beside its inline option (``--title-file`` beside
``--title``), so text holding ``"``, ``'``, a backtick, ``$``, a backslash or a line end reaches the forge as written,
whatever the caller's shell does to an argument. ``read_text_file`` is the ``type`` of every such file option: argparse
runs it while parsing, before any credential is read or request sent, and stores the text of the file under the inline
option's destination, so no handler reads anything new. The text of a file is its bytes decoded as UTF-8, one leading
byte-order mark and one final line end (CR LF, else LF) removed, every other character kept
(``without_final_line_end``). The path is read as given: relative to the working directory or absolute, nothing
expanded, and ``-`` is the file named ``-``, never standard input. A path that cannot be read as a file, and bytes that
are not UTF-8, are argparse's usage error (exit 2), whose message names the option and the path, rendered with
``json.dumps``, and nothing of the content. ``add_text_pair`` registers an inline option and its file option in one
mutually exclusive group, so both given, or neither of a required group, is argparse's exit 2 naming both.

A project installs only its host's package, so neither package can import the other: this module imports the standard
library only, nothing of either package and nothing relative, and ``test_github_api_text_file.py`` asserts that the two
files are one text. The merge steward, a standalone script, carries its own copy of the reader's rule and messages,
``read_reason_file`` (D5), which that test runs on the same examples.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

#: How the bytes of a file are decoded: strict UTF-8, an optional byte-order mark at the start skipped (Python
#: ``codecs``, "utf-8-sig": "On decoding, an optional UTF-8 encoded BOM at the start of the data will be skipped").
TEXT_FILE_ENCODING = "utf-8-sig"
#: What a file option appends to its inline option: ``--title`` and ``--title-file``.
FILE_OPTION_SUFFIX = "-file"
#: The metavar of every file option.
METAVAR_PATH = "PATH"
#: The final line ends the reader removes, one of them, CR LF before LF so that a CR LF end is removed whole.
LINE_ENDS = ("\r\n", "\n")
#: The help of a file option, naming its inline option.
HELP_FILE_OPTION = "the text of {option}, read from this UTF-8 file (its byte-order mark and final line end dropped)"
#: The refusals of ``read_text_file``, after the path rendered with ``json.dumps``; argparse prefixes the option.
REFUSAL_UNREADABLE = "{path} cannot be read as a file"
REFUSAL_NOT_UTF8 = "{path} is not UTF-8"


def without_final_line_end(*, text: str) -> str:
    """``text`` with one final CR LF removed, else one final LF, else ``text`` unchanged; every other character, a
    final CR alone and every inner line end included, is kept."""
    for line_end in LINE_ENDS:
        if text.endswith(line_end):
            return text[: -len(line_end)]
    return text


def read_text_file(text: str) -> str:
    """The ``type`` of every file option: the text of the file the path ``text`` names, read as given.

    The bytes are read whole by ``Path.read_bytes``, decoded with ``TEXT_FILE_ENCODING`` (strict, a leading byte-order
    mark skipped), and returned without their final line end (``without_final_line_end``). argparse passes the path
    positionally and handles only ``ArgumentTypeError``, ``TypeError`` and ``ValueError`` of a ``type``, so an
    ``OSError`` (no such file, a directory, no permission) raises ``argparse.ArgumentTypeError`` saying the path cannot
    be read as a file, and a ``UnicodeDecodeError`` one saying it is not UTF-8. Each names only the path, rendered with
    ``json.dumps``, and is raised ``from None``, because the decode error's own text names bytes of the content.
    """
    path = json.dumps(obj=text)
    try:
        data = Path(text).read_bytes()
    except OSError:
        raise argparse.ArgumentTypeError(REFUSAL_UNREADABLE.format(path=path)) from None
    try:
        decoded = data.decode(encoding=TEXT_FILE_ENCODING)
    except UnicodeDecodeError:
        raise argparse.ArgumentTypeError(REFUSAL_NOT_UTF8.format(path=path)) from None
    return without_final_line_end(text=decoded)


def add_text_pair(*, group: argparse._MutuallyExclusiveGroup, option: str, dest: str, help_text: str) -> None:
    """Register on ``group`` the inline option ``option`` and its file option, ``option`` + ``FILE_OPTION_SUFFIX``,
    both stored under ``dest``: the inline one the value given, help ``help_text``; the file one the text of the file
    its ``PATH`` names (``read_text_file``).

    ``group`` is a mutually exclusive group the caller creates, required when the inline option is required, so both
    given is argparse's "argument X: not allowed with argument Y" and neither of a required group its "one of the
    arguments X Y is required", each exit 2 before any request.
    """
    group.add_argument(option, dest=dest, help=help_text)
    group.add_argument(
        option + FILE_OPTION_SUFFIX,
        dest=dest,
        type=read_text_file,
        metavar=METAVAR_PATH,
        help=HELP_FILE_OPTION.format(option=option),
    )
