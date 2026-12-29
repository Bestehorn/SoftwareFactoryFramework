"""The Hypothesis property of the text reader of issue #187 (design.md D1, D5 and § Correctness Properties AC-2.2) on
both copies of ``text_file.py``, ``github_api/text_file.py`` and ``gitlab_api/text_file.py`` (``read_text_file``), and
on the merge steward's own reader, ``read_reason_file`` in ``merge_steward.py``.

The property, on each of the three readers: for every text ``T`` of characters other than surrogates that does not
start with U+FEFF and does not end with CR, for no byte-order mark and for one, and for each final line end, LF and
CR LF, a file holding the UTF-8 bytes of the mark, ``T`` and the line end reads back as ``T``, character for character
(AC-2.2). A text starting with U+FEFF is read as a byte-order mark, and one ending in CR merges with an LF end into a
CR LF end, so both lie outside the domain; the examples of a file with no final line end are
``src/payload/test/test_github_api_text_file.py``'s. Drawn texts mix arbitrary characters with the ones AC-2.2 names
(``"``, ``'``, a backtick, ``$``, a backslash, CR, LF) and an inner U+FEFF, so each property run holds them.

Every module is loaded by path inside the test body (``_load_by_path``) under this module's own ``sys.modules`` keys,
the steward's apart from the ``merge_steward`` key of ``src/payload/test/test_merge_steward.py``, as
``test/test_github_api_comment_marker_properties.py`` loads its copies; so while a copy is not written every test of it
fails on the assertion that names the file, never the collection. Each reader, the steward's ``read_reason_file``
included, is read after an ``assert hasattr(...)`` that names it (``_named``). Each example's file is written with
``Path.write_bytes`` into a directory of the session-scoped ``tmp_path_factory``, because Hypothesis refuses a
function-scoped fixture such as ``tmp_path`` in a ``@given`` test.

Hypothesis is a dev dependency, so this module lives in ``test/`` and is never installed into a project (cross-wrapper
decision X1).

Run: ``python scripts/run_tests.py test/test_github_api_text_file_properties.py`` (no network).
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Literal, Tuple

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "src" / "payload" / "scripts"
TEXT_FILE = "text_file.py"
STEWARD_FILE = "merge_steward.py"
GITHUB_PACKAGE = "github_api"
GITLAB_PACKAGE = "gitlab_api"
STEWARD_ID = "merge_steward"
READER_IDS = (GITHUB_PACKAGE, GITLAB_PACKAGE, STEWARD_ID)
COPY_DESCRIPTION = "the text file copy"
STEWARD_DESCRIPTION = "the merge steward"
FILE_ENCODING = "utf-8"

# The names D1 gives the copies' reader and D5 the steward's.
READ_TEXT_FILE = "read_text_file"
READ_REASON_FILE = "read_reason_file"

# A byte-order mark and the line ends, as AC-2.2 and the glossary's "text of a file" name them; this module's own
# literals, never read from a module under test.
BOM = "\ufeff"
LF = "\n"
CR = "\r"
CRLF = CR + LF
#: No byte-order mark, or one.
BOMS = ("", BOM)
#: The final line ends the reader removes, one of them.
LINE_ENDS = (LF, CRLF)
#: The characters AC-2.2 names, the line ends' characters and an inner byte-order mark, drawn often.
NAMED_CHARACTERS = ('"', "'", "`", "$", "\\", CR, LF, BOM)
#: A text holding each named character, for the examples.
QUOTING_TEXT = r"""Say "it's done" in `echo $HOME` from C:\temp\ and \"stop\"."""
#: Each property's directory and file under ``tmp_path_factory``.
TEXT_BASENAME = "text"
TEXT_NAME = "text"

#: Examples per property: each writes and reads one small file, so the module runs in seconds.
TEXT_EXAMPLES = 60


@dataclass(frozen=True)
class Reader:
    """One reader of the text of a file: the module that defines it, the fixed ``sys.modules`` key that module is
    loaded under by path, what the assertion naming a missing file calls it, and the reader's name in it."""

    path: Path
    module: str
    description: str
    function: str


GITHUB_READER = Reader(
    path=SCRIPTS_DIR / GITHUB_PACKAGE / TEXT_FILE,
    module="github_text_file_properties",
    description=COPY_DESCRIPTION,
    function=READ_TEXT_FILE,
)
GITLAB_READER = Reader(
    path=SCRIPTS_DIR / GITLAB_PACKAGE / TEXT_FILE,
    module="gitlab_text_file_properties",
    description=COPY_DESCRIPTION,
    function=READ_TEXT_FILE,
)
STEWARD_READER = Reader(
    path=SCRIPTS_DIR / STEWARD_FILE,
    module="merge_steward_text_file_properties",
    description=STEWARD_DESCRIPTION,
    function=READ_REASON_FILE,
)
READERS = (GITHUB_READER, GITLAB_READER, STEWARD_READER)
ON_EACH_READER = pytest.mark.parametrize(argnames="reader", argvalues=READERS, ids=READER_IDS)


def _in_domain(text: str) -> bool:
    """``text`` lies in the property's domain: it does not start with a byte-order mark, which the reader would take
    for the file's own, and does not end with CR, which would merge with an LF end into a CR LF end."""
    return not text.startswith(BOM) and not text.endswith(CR)


#: The surrogate category: a text holding a surrogate has no UTF-8 encoding.
SURROGATE_CATEGORIES: Tuple[Literal["Cs"], ...] = ("Cs",)
#: Texts of the domain: any character other than a surrogate, the named characters among them more often.
CHARACTERS = st.characters(exclude_categories=SURROGATE_CATEGORIES) | st.sampled_from(elements=NAMED_CHARACTERS)
TEXTS = st.text(alphabet=CHARACTERS).filter(condition=_in_domain)


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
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
    assert hasattr(module, name), f"{Path(str(module.__file__)).relative_to(ROOT).as_posix()} defines no {name}"
    return getattr(module, name)


def _read_function(*, reader: Reader) -> Callable[..., Any]:
    """The reader ``reader`` names: a copy's ``read_text_file`` (D1) or the steward's ``read_reason_file`` (D5)."""
    module = _load_by_path(path=reader.path, name=reader.module, description=reader.description)
    return _named(module=module, name=reader.function)


# --- AC-2.2: a file reads back as its text ----------------------------------------------------------------------------


@ON_EACH_READER
# The first example loads the module; a deadline would time that one-time cost against the later examples and report
# it as unreliable timing, which is not what the property states.
@settings(deadline=None, max_examples=TEXT_EXAMPLES)
@given(text=TEXTS, bom=st.sampled_from(elements=BOMS), end=st.sampled_from(elements=LINE_ENDS))
@example(text=QUOTING_TEXT, bom=BOM, end=CRLF)
@example(text=QUOTING_TEXT, bom="", end=LF)
@example(text="", bom=BOM, end=CRLF)
@example(text="First line\r\nSecond line\r\n", bom="", end=CRLF)
@example(text="First line\n\n", bom=BOM, end=LF)
@example(text="Before" + BOM + "after", bom=BOM, end=LF)
def test_a_file_reads_back_as_its_text(
    reader: Reader, tmp_path_factory: pytest.TempPathFactory, text: str, bom: str, end: str
) -> None:
    """AC-2.2 property: a file holding the UTF-8 bytes of ``bom``, ``text`` and ``end`` reads back as ``text``: the
    reader removes the one leading byte-order mark and the one final line end and keeps every other character."""
    read = _read_function(reader=reader)
    path = tmp_path_factory.mktemp(basename=TEXT_BASENAME) / TEXT_NAME
    path.write_bytes(data=(bom + text + end).encode(encoding=FILE_ENCODING))
    read_back = read(text=str(path))
    assert read_back == text, f"{reader.function} of the file {(bom + text + end)!r} is {read_back!r}, not {text!r}"
