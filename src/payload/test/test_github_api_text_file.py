"""The text reader of issue #187: ``text_file.py``, shipped as one text in both wrapper packages, and the merge
steward's own copy of its rule, ``read_reason_file`` (design.md D1, D5; AC-2.2, AC-2.4, AC-2.5, AC-2.6, AC-3.1, AC-3.2,
AC-3.4).

What is pinned:

- the two copies, ``github_api/text_file.py`` and ``gitlab_api/text_file.py``, are byte-identical, and every module
  each imports is of the standard library: nothing of either wrapper package and nothing relative (D1);
- ``read_text_file(text=...)`` of each copy and the steward's ``read_reason_file(text=...)`` give the text of a file:
  its bytes decoded as UTF-8 with one leading byte-order mark and one final CR LF or LF removed, every other character
  kept, ``"``, ``'``, a backtick, ``$``, a backslash and inner line ends included; a file with no final line end is
  read whole, one ending in two line ends keeps one, and an empty file is the empty text (AC-2.2);
- the path is read as given: relative to the working directory, or absolute, and ``-`` names the file called ``-``,
  never standard input (AC-2.6);
- a missing path and a directory raise ``argparse.ArgumentTypeError`` whose message is the path as ``json.dumps``
  renders it, then `` cannot be read as a file``; a file whose bytes are not UTF-8 one whose message is the path, then
  `` is not UTF-8``, raised ``from None``, its message holding no byte of the file (D1; AC-3.1, AC-3.2, AC-3.4);
- through a parser that ``add_text_pair`` builds, of each copy: a missing and a non-UTF-8 file exit 2, standard error
  holding ``argument --title-file:`` and the path and no byte of the file; the inline option and its file option store
  under one destination; both given exit 2 with argparse's ``not allowed with``; a required pair given neither exits 2
  with argparse's ``one of the arguments`` naming both (D1; AC-2.4, AC-2.5, AC-3.1, AC-3.2, AC-3.4).

Each copy, and the steward, is loaded by path from inside each test body (``_load_by_path``), registered in
``sys.modules`` under this module's own keys before it runs, as ``test_github_api_comment_marker.py`` loads its copies,
so while a copy is not written every test of it fails on the assertion naming the file, never the collection; every
member is read after an ``assert hasattr`` naming it, the steward's ``read_reason_file`` included. Every file is
written with ``Path.write_bytes`` and every expected text and message is this module's own literal, never computed by
the code under test. Like every suite under ``src/payload/test/``, this module is pytest-only; the Hypothesis property
of the same readers is ``test/test_github_api_text_file_properties.py``'s.

Run: ``python scripts/run_tests.py src/payload/test/test_github_api_text_file.py`` (no network).
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import io
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, FrozenSet, List

import pytest

PAYLOAD_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = PAYLOAD_DIR / "scripts"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
PACKAGES = (GITHUB_PACKAGE, GITLAB_PACKAGE)
TEXT_FILE = "text_file.py"
COPY_DESCRIPTION = "the text file copy"
STEWARD_FILE = SCRIPTS_DIR / "merge_steward.py"
STEWARD_MODULE = "merge_steward_text_file_under_test"
STEWARD_DESCRIPTION = "the merge steward"
STEWARD_ID = "merge_steward"
MODULE_SEPARATOR = "."
SOURCE_ENCODING = "utf-8"
#: The interpreter's list of standard-library top-level modules (Python 3.10+; CI runs 3.10, cross-wrapper decision X1).
STDLIB_MODULE_NAMES = "stdlib_module_names"
#: The attribute of ``sys`` a reader of standard input would read.
STDIN_ATTRIBUTE = "stdin"

# The names D1 gives the copies' members and D5 the steward's reader.
READ_TEXT_FILE = "read_text_file"
ADD_TEXT_PAIR = "add_text_pair"
READ_REASON_FILE = "read_reason_file"


@dataclass(frozen=True)
class TextFileCopy:
    """One copy of ``text_file.py``: its file and the fixed ``sys.modules`` key it is loaded under by path."""

    path: Path
    module: str


@dataclass(frozen=True)
class Reader:
    """One reader of the text of a file: the module that defines it, the ``sys.modules`` key that module is loaded
    under by path, what the assertion naming a missing file calls it, and the reader's name in it."""

    path: Path
    module: str
    description: str
    function: str


GITHUB_COPY = TextFileCopy(path=SCRIPTS_DIR / GITHUB_PACKAGE / TEXT_FILE, module="github_text_file_under_test")
GITLAB_COPY = TextFileCopy(path=SCRIPTS_DIR / GITLAB_PACKAGE / TEXT_FILE, module="gitlab_text_file_under_test")
TEXT_FILE_COPIES = (GITHUB_COPY, GITLAB_COPY)
READERS = (
    Reader(path=GITHUB_COPY.path, module=GITHUB_COPY.module, description=COPY_DESCRIPTION, function=READ_TEXT_FILE),
    Reader(path=GITLAB_COPY.path, module=GITLAB_COPY.module, description=COPY_DESCRIPTION, function=READ_TEXT_FILE),
    Reader(path=STEWARD_FILE, module=STEWARD_MODULE, description=STEWARD_DESCRIPTION, function=READ_REASON_FILE),
)
READER_IDS = (GITHUB_PACKAGE, GITLAB_PACKAGE, STEWARD_ID)
ON_EACH_COPY = pytest.mark.parametrize(argnames="text_file_copy", argvalues=TEXT_FILE_COPIES, ids=PACKAGES)
ON_EACH_READER = pytest.mark.parametrize(argnames="reader", argvalues=READERS, ids=READER_IDS)

# The bytes the example files are made of, written here: a UTF-8 byte-order mark and the line ends.
BOM = b"\xef\xbb\xbf"
LF = b"\n"
CRLF = b"\r\n"
CR = b"\r"
# The same characters in a text an example expects.
BOM_TEXT = "\ufeff"
LF_TEXT = "\n"
CRLF_TEXT = "\r\n"
CR_TEXT = "\r"
#: A text holding each character AC-2.2 names: `"`, `'`, a backtick, `$` and a backslash.
QUOTING_TEXT = r"""Say "it's done" in `echo $HOME` from C:\temp\ and \"stop\"."""
QUOTING_BYTES = QUOTING_TEXT.encode(encoding=SOURCE_ENCODING)
TITLE = "Fix the quoting"
TITLE_BYTES = TITLE.encode(encoding=SOURCE_ENCODING)
INNER_CRLF_TEXT = "First line\r\nSecond line\r\nThird line"
INNER_LF_TEXT = "First line\n\nSecond line"
NON_ASCII_TEXT = "Gr\u00fc\u00dfe \u65e5\u672c \U0001f600"
#: A sentinel written into every refused file: no refusal may show any of it (AC-3.4).
CONTENT_SENTINEL = "PRIVATE-NOTE-7Q"
#: Bytes that are not UTF-8 (a lone 0xFF and 0xFE), between sentinel text; ``UnicodeDecodeError`` names the first.
NOT_UTF8_BYTES = CONTENT_SENTINEL.encode(encoding=SOURCE_ENCODING) + b" \xff\xfe " + TITLE_BYTES
#: How ``UnicodeDecodeError`` names the undecodable byte; a refusal holding it shows a byte of the file.
DECODE_ERROR_BYTE = "0xff"

# The file names the examples write and name, relative to the working directory.
TEXT_NAME = "text.txt"
ABSENT_NAME = "absent.txt"
FOLDER_NAME = "folder"
NOT_UTF8_NAME = "latin.txt"
DASH_NAME = "-"
NOTES_DIR = "notes"
TITLE_NAME = "title.txt"
RELATIVE_TITLE = f"{NOTES_DIR}/{TITLE_NAME}"
FIRST_DIR = "first"
SECOND_DIR = "second"
FIRST_TITLE = "The first directory's title"
SECOND_TITLE = "The second directory's title"
#: What standard input holds while ``-`` is read: a reader that took ``-`` for standard input would give it.
STANDARD_INPUT_TEXT = "Standard input, never read"

# D1's refusal messages: the path as ``json.dumps`` renders it, then what is wrong with it.
CANNOT_BE_READ = " cannot be read as a file"
ABSENT_REFUSAL = '"absent.txt" cannot be read as a file'
FOLDER_REFUSAL = '"folder" cannot be read as a file'
NOT_UTF8_REFUSAL = '"latin.txt" is not UTF-8'

# The pair the parser examples register, and the parser's program name.
PARSER_PROG = "text-pair"
OPTION_TITLE = "--title"
OPTION_TITLE_FILE = "--title-file"
DEST_TITLE = "title"
HELP_TITLE = "The title."
EXIT_USAGE = 2
#: argparse's words for a group's members given together and for a required group given none (argparse docs,
#: "Mutual exclusion"; ``ArgumentParser.parse_known_args``).
NOT_ALLOWED_WITH = "argument {second}: not allowed with argument {first}"
ONE_OF_REQUIRED = re.compile(pattern=r"one of the arguments (?P<options>.+?) is required")
GROUP_OPTIONS = "options"


@dataclass(frozen=True)
class ReadExample:
    """The bytes of a file and the text a reader is to give for it."""

    label: str
    data: bytes
    text: str


#: The files of the § Testing Strategy row and the text each reads as (AC-2.2).
READ_EXAMPLES = (
    ReadExample(label="bom-and-crlf-end-dropped", data=BOM + TITLE_BYTES + CRLF, text=TITLE),
    ReadExample(label="lf-end-dropped", data=TITLE_BYTES + LF, text=TITLE),
    ReadExample(label="no-final-line-end", data=TITLE_BYTES, text=TITLE),
    ReadExample(label="two-lf-ends-keep-one", data=TITLE_BYTES + LF + LF, text=TITLE + LF_TEXT),
    ReadExample(label="two-crlf-ends-keep-one", data=TITLE_BYTES + CRLF + CRLF, text=TITLE + CRLF_TEXT),
    ReadExample(label="a-final-cr-alone-kept", data=TITLE_BYTES + CR, text=TITLE + CR_TEXT),
    ReadExample(label="inner-crlf-kept", data=b"First line\r\nSecond line\r\nThird line\r\n", text=INNER_CRLF_TEXT),
    ReadExample(label="inner-lf-kept", data=b"First line\n\nSecond line\n", text=INNER_LF_TEXT),
    ReadExample(label="quotes-backtick-dollar-backslash-kept", data=QUOTING_BYTES + LF, text=QUOTING_TEXT),
    ReadExample(label="bom-then-quotes-and-crlf-end", data=BOM + QUOTING_BYTES + CRLF, text=QUOTING_TEXT),
    ReadExample(label="a-second-bom-kept", data=BOM + BOM + TITLE_BYTES, text=BOM_TEXT + TITLE),
    ReadExample(label="an-inner-bom-kept", data=TITLE_BYTES + BOM + LF, text=TITLE + BOM_TEXT),
    ReadExample(label="non-ascii-kept", data=NON_ASCII_TEXT.encode(encoding=SOURCE_ENCODING) + LF, text=NON_ASCII_TEXT),
    ReadExample(label="empty-file", data=b"", text=""),
    ReadExample(label="a-bom-alone", data=BOM, text=""),
    ReadExample(label="an-lf-alone", data=LF, text=""),
    ReadExample(label="a-crlf-alone", data=CRLF, text=""),
)


def _relative(*, path: Path) -> str:
    """``path`` relative to ``src/payload/``, as a failure message names it."""
    return path.relative_to(PAYLOAD_DIR).as_posix()


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {_relative(path=path)} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _named(*, module: ModuleType, name: str) -> Any:
    """The member ``name`` of ``module``; one it does not define fails the calling test on this assertion."""
    assert hasattr(module, name), f"{_relative(path=Path(str(module.__file__)))} defines no {name}"
    return getattr(module, name)


def _function(*, module: ModuleType, name: str) -> Callable[..., Any]:
    """The function ``name`` of ``module``, read after the assertion naming it (``_named``)."""
    member = _named(module=module, name=name)
    assert callable(member), f"{_relative(path=Path(str(module.__file__)))} {name} is {member!r}, not a function"
    return member


def _text_file_module(*, text_file_copy: TextFileCopy) -> ModuleType:
    """The copy ``text_file_copy`` of ``text_file.py``, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=text_file_copy.path, name=text_file_copy.module, description=COPY_DESCRIPTION)


def _read_function(*, reader: Reader) -> Callable[..., Any]:
    """The reader ``reader`` names: a copy's ``read_text_file`` (D1) or the steward's ``read_reason_file`` (D5)."""
    module = _load_by_path(path=reader.path, name=reader.module, description=reader.description)
    return _function(module=module, name=reader.function)


def _imported_modules(*, tree: ast.Module) -> List[str]:
    """The module each ``import`` and ``from ... import`` of ``tree`` names, top-level and nested; a relative import
    keeps its leading dots, so its first dotted part is never a standard-library name."""
    names: List[str] = []
    for node in ast.walk(node=tree):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names.append(MODULE_SEPARATOR * node.level + (node.module or ""))
    return names


def _standard_library() -> FrozenSet[str]:
    """The interpreter's standard-library top-level module names, read after the assertion that it has them."""
    names = getattr(sys, STDLIB_MODULE_NAMES, None)
    assert names is not None, f"sys.{STDLIB_MODULE_NAMES} needs Python 3.10+; this is {sys.version}"
    return frozenset(names)


def _refusal(*, read: Callable[..., Any], text: str) -> argparse.ArgumentTypeError:
    """The ``argparse.ArgumentTypeError`` ``read(text=text)`` raises; it must raise one, argparse handling no
    ``OSError`` or ``UnicodeDecodeError`` of a ``type`` function."""
    with pytest.raises(expected_exception=argparse.ArgumentTypeError) as raised:
        read(text=text)
    return raised.value


def _pair_parser(*, text_file_copy: TextFileCopy, required: bool) -> argparse.ArgumentParser:
    """A parser holding one mutually exclusive group, required when ``required``, into which the copy's
    ``add_text_pair`` registers ``--title`` and its file option under the destination ``title``."""
    add_text_pair = _function(module=_text_file_module(text_file_copy=text_file_copy), name=ADD_TEXT_PAIR)
    parser = argparse.ArgumentParser(prog=PARSER_PROG)
    group = parser.add_mutually_exclusive_group(required=required)
    add_text_pair(group=group, option=OPTION_TITLE, dest=DEST_TITLE, help_text=HELP_TITLE)
    return parser


def _usage_exit(*, parser: argparse.ArgumentParser, argv: List[str], capsys: pytest.CaptureFixture[str]) -> str:
    """Parse ``argv`` with ``parser``, assert it exits 2 and prints nothing on standard output, and return what it
    wrote on standard error."""
    with pytest.raises(expected_exception=SystemExit) as raised:
        parser.parse_args(args=argv)
    captured = capsys.readouterr()
    assert raised.value.code == EXIT_USAGE, (
        f"parsing {argv} exits {EXIT_USAGE}, got {raised.value.code}; stderr:\n{captured.err}"
    )
    assert captured.out == "", f"a usage error prints nothing on standard output:\n{captured.out}"
    return captured.err


# --- the copies are one text and import the standard library only (D1) ----------------------------------------------


def test_the_two_text_file_copies_are_one_text() -> None:
    """D1: both packages ship ``text_file.py``, byte for byte the same file."""
    for text_file_copy in TEXT_FILE_COPIES:
        assert text_file_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=text_file_copy.path)} does not exist"
    assert GITHUB_COPY.path.read_bytes() == GITLAB_COPY.path.read_bytes(), (
        f"{_relative(path=GITHUB_COPY.path)} and {_relative(path=GITLAB_COPY.path)} differ; they are one text"
    )


@ON_EACH_COPY
def test_a_text_file_copy_imports_only_the_standard_library(text_file_copy: TextFileCopy) -> None:
    """D1: every module ``text_file.py`` imports, top-level or nested, is of the standard library, so it imports
    nothing of either wrapper package, of which a project installs only one, and nothing relative."""
    assert text_file_copy.path.is_file(), f"{COPY_DESCRIPTION} {_relative(path=text_file_copy.path)} does not exist"
    standard_library = _standard_library()
    source = text_file_copy.path.read_text(encoding=SOURCE_ENCODING)
    names = _imported_modules(tree=ast.parse(source=source, filename=str(text_file_copy.path)))
    foreign = [name for name in names if name.split(sep=MODULE_SEPARATOR)[0] not in standard_library]
    assert foreign == [], f"{_relative(path=text_file_copy.path)} imports outside the standard library: {foreign}"


# --- AC-2.2: the text of a file ---------------------------------------------------------------------------------------


@ON_EACH_READER
@pytest.mark.parametrize(argnames="example", argvalues=READ_EXAMPLES, ids=[example.label for example in READ_EXAMPLES])
def test_a_file_reads_as_its_text(reader: Reader, example: ReadExample, tmp_path: Path) -> None:
    """AC-2.2: a file named by its absolute path reads as its bytes decoded as UTF-8, one leading byte-order mark and
    one final CR LF or LF removed, every other character kept."""
    read = _read_function(reader=reader)
    path = tmp_path / TEXT_NAME
    path.write_bytes(data=example.data)
    text = read(text=str(path))
    assert text == example.text, f"{reader.function} of a file holding {example.data!r} is {text!r}"


# --- AC-2.6: the path as given ----------------------------------------------------------------------------------------


@ON_EACH_READER
def test_a_relative_path_is_read_from_the_working_directory(
    reader: Reader, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-2.6: ``notes/title.txt`` names the file of that path under the working directory: two directories hold a
    file of that relative path, and the one the process works in is read."""
    read = _read_function(reader=reader)
    for directory, title in ((FIRST_DIR, FIRST_TITLE), (SECOND_DIR, SECOND_TITLE)):
        notes = tmp_path / directory / NOTES_DIR
        notes.mkdir(parents=True)
        (notes / TITLE_NAME).write_bytes(data=title.encode(encoding=SOURCE_ENCODING) + LF)
    monkeypatch.chdir(path=tmp_path / SECOND_DIR)
    text = read(text=RELATIVE_TITLE)
    assert text == SECOND_TITLE, f"{reader.function}({RELATIVE_TITLE!r}) is {text!r}, not {SECOND_TITLE!r}"


@ON_EACH_READER
def test_a_dash_names_the_file_called_dash(reader: Reader, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-2.6: ``-`` names the file called ``-`` in the working directory, not standard input, which holds another
    text while the file is read."""
    read = _read_function(reader=reader)
    (tmp_path / DASH_NAME).write_bytes(data=BOM + QUOTING_BYTES + CRLF)
    monkeypatch.chdir(path=tmp_path)
    standard_input = io.TextIOWrapper(
        buffer=io.BytesIO(initial_bytes=STANDARD_INPUT_TEXT.encode(encoding=SOURCE_ENCODING)),
        encoding=SOURCE_ENCODING,
    )
    monkeypatch.setattr(target=sys, name=STDIN_ATTRIBUTE, value=standard_input)
    text = read(text=DASH_NAME)
    assert text == QUOTING_TEXT, f"{reader.function}({DASH_NAME!r}) is {text!r}, not the text of the file {DASH_NAME}"


# --- AC-3.1, AC-3.2, AC-3.4: an unreadable file is refused, naming the path and none of the content -------------------


@ON_EACH_READER
def test_a_missing_path_is_refused_naming_the_path(
    reader: Reader, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1: a relative path naming no file raises ``ArgumentTypeError``, the path as ``json.dumps`` renders it, then
    `` cannot be read as a file``."""
    read = _read_function(reader=reader)
    monkeypatch.chdir(path=tmp_path)
    message = str(_refusal(read=read, text=ABSENT_NAME))
    assert message == ABSENT_REFUSAL, f"{reader.function}({ABSENT_NAME!r}) says {message!r}"


@ON_EACH_READER
def test_a_missing_absolute_path_is_refused_naming_the_path(reader: Reader, tmp_path: Path) -> None:
    """AC-3.1: an absolute path naming no file raises ``ArgumentTypeError``, the path as ``json.dumps`` renders it,
    its separators included, then `` cannot be read as a file``."""
    read = _read_function(reader=reader)
    absent = str(tmp_path / ABSENT_NAME)
    message = str(_refusal(read=read, text=absent))
    assert message == json.dumps(obj=absent) + CANNOT_BE_READ, f"{reader.function}({absent!r}) says {message!r}"


@ON_EACH_READER
def test_a_directory_is_refused_naming_the_path(
    reader: Reader, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.1: a path naming a directory raises ``ArgumentTypeError``, the path as ``json.dumps`` renders it, then
    `` cannot be read as a file``."""
    read = _read_function(reader=reader)
    (tmp_path / FOLDER_NAME).mkdir()
    monkeypatch.chdir(path=tmp_path)
    message = str(_refusal(read=read, text=FOLDER_NAME))
    assert message == FOLDER_REFUSAL, f"{reader.function}({FOLDER_NAME!r}) says {message!r}"


@ON_EACH_READER
def test_a_file_that_is_not_utf8_is_refused_without_its_content(
    reader: Reader, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-3.2, AC-3.4: a file whose bytes are not UTF-8 raises ``ArgumentTypeError``, the path as ``json.dumps``
    renders it, then `` is not UTF-8``; it is raised ``from None``, so no decode error naming a byte of the file rides
    with it, and its message holds neither the file's text nor its undecodable byte."""
    read = _read_function(reader=reader)
    (tmp_path / NOT_UTF8_NAME).write_bytes(data=NOT_UTF8_BYTES)
    monkeypatch.chdir(path=tmp_path)
    refusal = _refusal(read=read, text=NOT_UTF8_NAME)
    message = str(refusal)
    assert message == NOT_UTF8_REFUSAL, f"{reader.function}({NOT_UTF8_NAME!r}) says {message!r}"
    assert CONTENT_SENTINEL not in message and DECODE_ERROR_BYTE not in message, f"the refusal shows content: {message}"
    assert refusal.__cause__ is None and refusal.__suppress_context__, (
        f"the refusal is not raised from None; it carries {refusal.__context__!r}"
    )


# --- through a parser add_text_pair builds (D1; AC-2.4, AC-2.5, AC-3.1, AC-3.2, AC-3.4) -------------------------------


@ON_EACH_COPY
def test_a_missing_file_option_path_exits_2_naming_the_option_and_the_path(
    text_file_copy: TextFileCopy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.1: ``--title-file absent.txt`` exits 2, standard error holding ``argument --title-file:`` and the path."""
    parser = _pair_parser(text_file_copy=text_file_copy, required=True)
    monkeypatch.chdir(path=tmp_path)
    err = _usage_exit(parser=parser, argv=[OPTION_TITLE_FILE, ABSENT_NAME], capsys=capsys)
    expected = f"argument {OPTION_TITLE_FILE}: {ABSENT_REFUSAL}"
    assert expected in err, f"the usage error is {expected!r}, naming the option and the path:\n{err}"


@ON_EACH_COPY
def test_a_non_utf8_file_option_file_exits_2_naming_the_option_and_the_path(
    text_file_copy: TextFileCopy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-3.2, AC-3.4: ``--title-file latin.txt``, a file whose bytes are not UTF-8, exits 2, standard error holding
    ``argument --title-file:`` and the path, and nothing of the file's content."""
    parser = _pair_parser(text_file_copy=text_file_copy, required=True)
    (tmp_path / NOT_UTF8_NAME).write_bytes(data=NOT_UTF8_BYTES)
    monkeypatch.chdir(path=tmp_path)
    err = _usage_exit(parser=parser, argv=[OPTION_TITLE_FILE, NOT_UTF8_NAME], capsys=capsys)
    expected = f"argument {OPTION_TITLE_FILE}: {NOT_UTF8_REFUSAL}"
    assert expected in err, f"the usage error is {expected!r}, naming the option and the path:\n{err}"
    assert CONTENT_SENTINEL not in err and DECODE_ERROR_BYTE not in err, f"the usage error shows content:\n{err}"


@ON_EACH_COPY
def test_the_inline_option_and_its_file_option_store_one_destination(
    text_file_copy: TextFileCopy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D1: ``--title TEXT`` and ``--title-file PATH`` each store under ``title`` and nowhere else; the inline value
    as given, the file option the text of its file."""
    parser = _pair_parser(text_file_copy=text_file_copy, required=True)
    (tmp_path / TITLE_NAME).write_bytes(data=BOM + QUOTING_BYTES + CRLF)
    monkeypatch.chdir(path=tmp_path)
    inline = vars(parser.parse_args(args=[OPTION_TITLE, QUOTING_TEXT]))
    assert inline == {DEST_TITLE: QUOTING_TEXT}, f"{OPTION_TITLE} gives the namespace {inline!r}"
    from_file = vars(parser.parse_args(args=[OPTION_TITLE_FILE, TITLE_NAME]))
    assert from_file == {DEST_TITLE: QUOTING_TEXT}, f"{OPTION_TITLE_FILE} gives the namespace {from_file!r}"


@ON_EACH_COPY
@pytest.mark.parametrize(
    argnames=("first", "second"),
    argvalues=((OPTION_TITLE, OPTION_TITLE_FILE), (OPTION_TITLE_FILE, OPTION_TITLE)),
    ids=("inline-first", "file-first"),
)
def test_both_options_of_a_pair_exit_2_not_allowed_with(
    text_file_copy: TextFileCopy,
    first: str,
    second: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-2.4: the inline option and its file option given together exit 2 with argparse's ``argument <second>: not
    allowed with argument <first>``, naming both; the file names a readable file, so the refusal is the pair's."""
    parser = _pair_parser(text_file_copy=text_file_copy, required=True)
    (tmp_path / TITLE_NAME).write_bytes(data=TITLE_BYTES + LF)
    monkeypatch.chdir(path=tmp_path)
    values = {OPTION_TITLE: TITLE, OPTION_TITLE_FILE: TITLE_NAME}
    err = _usage_exit(parser=parser, argv=[first, values[first], second, values[second]], capsys=capsys)
    expected = NOT_ALLOWED_WITH.format(second=second, first=first)
    assert expected in err, f"the usage error is argparse's {expected!r}:\n{err}"


@ON_EACH_COPY
def test_a_required_pair_given_neither_exits_2_naming_both(
    text_file_copy: TextFileCopy, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.5: a required pair given neither option exits 2 with argparse's ``one of the arguments ... is required``,
    naming ``--title`` and ``--title-file`` and nothing else."""
    parser = _pair_parser(text_file_copy=text_file_copy, required=True)
    err = _usage_exit(parser=parser, argv=[], capsys=capsys)
    match = ONE_OF_REQUIRED.search(string=err)
    assert match is not None, f"the usage error is argparse's 'one of the arguments ... is required':\n{err}"
    named = sorted(match.group(GROUP_OPTIONS).split())
    expected = sorted([OPTION_TITLE, OPTION_TITLE_FILE])
    assert named == expected, f"the usage error names {named}, not the pair {expected}:\n{err}"
