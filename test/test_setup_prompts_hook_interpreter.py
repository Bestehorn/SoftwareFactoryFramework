"""The setup and update prompts install hooks that start on a python3-only host (issue #96, AC-4.1 to AC-4.3).

The shared registration names `python`; a host without it records `python3` entries in its local settings file with
`registration --local`. ``prompts/setup-claude.txt`` (Part 6.2, Part 12.1, Part 12.2) and the step of
``prompts/update.txt`` that brings the main checkout forward give that command, started with `python3`, before the
`selftest` that proves the hooks start, on every machine and without the project's venv (AC-4.1);
``prompts/setup-kiro.txt`` checks the host with `hooks.py interpreter` before Part 8A installs the descriptors and
stops, with the remedy, when the answer is not `python` (AC-4.2); and no prompt, nor the ``hooklib.py`` or the
``kiro_hooks.py`` module docstring, still says that `python` resolves on PATH everywhere (AC-4.3).

A section runs from its heading to the next heading of the same or a higher level; a step of ``prompts/update.txt``
is a numbered item of its ``## Task``, ending at the next numbered item. Whitespace runs, line breaks included, fold
to one space before a phrase is matched, and a phrase that starts or ends with a word character matches only as a
whole token. "Before" is an index comparison: the phrase occurs in the folded text that precedes the anchor. A
paragraph is a run of lines between blank lines.

Run: ``python scripts/run_tests.py test/test_setup_prompts_hook_interpreter.py``.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

PROMPTS_DIR = "prompts"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
UPDATE_PROMPT = "prompts/update.txt"
HOOKLIB = "src/hooks/hooklib.py"
KIRO_HOOKS = "src/hooks/kiro_hooks.py"

# The headings and opening words that start each section, and the name each site goes by in a failure message.
PART_6_2 = "### Part 6.2 "
PART_12_1 = "### Part 12.1 "
PART_12_2 = "### Part 12.2 "
TASK = "## Task"
STEP_9 = "9. Bring THIS machine's main checkout forward"
KIRO_8A_1 = "### 8A.1 "
PART_6_2_SITE = f"{SETUP_CLAUDE} Part 6.2"
PART_12_1_SITE = f"{SETUP_CLAUDE} Part 12.1"
PART_12_2_SITE = f"{SETUP_CLAUDE} Part 12.2"
TASK_SITE = f"{UPDATE_PROMPT} ## Task"
STEP_9_SITE = f"{UPDATE_PROMPT} ## Task step 9"
KIRO_8A_1_SITE = f"{SETUP_KIRO} 8A.1"

# What ends a section: the next second- or third-level heading; a step also ends at the next numbered item.
SECTION_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
STEP_END_RE = re.compile(pattern=r"^(?:\d+[a-z]?\. |#{2,3} )", flags=re.MULTILINE)
# A fenced bash block, fences included, and each of its lines.
BASH_BLOCK_RE = re.compile(pattern=r"^[ \t]*```bash[ \t]*\n.*?^[ \t]*```", flags=re.MULTILINE | re.DOTALL)
LINE_RE = re.compile(pattern=r"^.*$", flags=re.MULTILINE)
COMMENT_MARK = "#"
# In folded text a sentence ends at a terminal mark followed by the folded space; a paragraph ends at a blank line.
SENTENCE_END_RE = re.compile(pattern=r"[.!?]\s")
BLANK_LINES_RE = re.compile(pattern=r"\n(?:[ \t]*\n)+")

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"

# The command a python3-only host runs to record its per-host entries, and the anchors it must precede.
PYTHON3_REGISTRATION = "python3 .claude/hooks/hooks.py registration --local"
SELFTEST = "hooks.py selftest"
EVERY_MACHINE = "every machine"
VENV = "venv"

# The Kiro host check: the command, the hosts it runs on, the stop and the remedy, before 8A.1 creates the directory.
INTERPRETER_COMMAND = "hooks.py interpreter"
MACOS = "macOS"
LINUX = "Linux"
KIRO_AGENTS_MKDIR = "mkdir -p .kiro/agents"
# The instruction itself, so a sentence that merely names a stop (the Windows one: "the check would stop that host")
# cannot stand in for it.
STOP_RE = re.compile(pattern=r"(?<![\w-])stop the install(?![\w-])", flags=re.IGNORECASE)
REMEDY_RE = re.compile(pattern=r"mak(?:e|ing) `?python`? resolve")
STOP_ITEM = "the instruction to stop the install"
REMEDY_ITEM = "the remedy of making `python` resolve"

# The claim AC-4.3 retires, in both spellings the shipped texts carry, and the sites that may no longer carry it.
STALE_PHRASES = ("resolves on PATH on every machine", "`python` resolves on PATH")
STALE_SITES = (PROMPTS_DIR, HOOKLIB, KIRO_HOOKS)
MODULE_DOCSTRING = "module docstring"


@dataclass(frozen=True)
class Section:
    """A part of a text: where it begins in that text, and the part as written."""

    begin: int
    text: str


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _section(text: str, start: str, end: re.Pattern[str], where: str) -> Section:
    """The part of ``text`` from ``start``, which occurs once, to the first match of ``end`` after it, else the end."""
    assert text.count(start) == 1, f"{where}: `{start.strip()}` does not occur exactly once"
    begin = text.index(start)
    match = end.search(string=text, pos=begin + len(start))
    stop = len(text) if match is None else match.start()
    return Section(begin=begin, text=text[begin:stop])


def _folded(text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=" ", string=text)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    """``phrase`` as a token: a word character at either end may not continue a longer word or hyphenated name."""
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=phrase[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=phrase[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=phrase) + tail)


def _holds(text: str, phrase: str) -> bool:
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _first_index(text: str, phrase: str, where: str) -> int:
    match = _phrase_re(phrase=phrase).search(string=text)
    assert match is not None, f"{where}: `{phrase}` does not occur"
    return match.start()


def _before_occurrence(text: str, phrase: str, where: str) -> str:
    """The folded text before the first occurrence of ``phrase``."""
    folded = _folded(text=text)
    return folded[: _first_index(text=folded, phrase=phrase, where=where)]


def _before_sentence_holding(text: str, phrase: str, where: str) -> str:
    """The folded text before the sentence that holds the first occurrence of ``phrase``."""
    folded = _folded(text=text)
    at = _first_index(text=folded, phrase=phrase, where=where)
    ends = [match.end() for match in SENTENCE_END_RE.finditer(string=folded, pos=0, endpos=at)]
    return folded[: ends[-1] if ends else 0]


def _before_bash_line_holding(text: str, phrase: str, where: str) -> str:
    """The folded text before the first line of a bash block whose command, outside a comment, holds ``phrase``."""
    starts = [
        block.start() + line.start()
        for block in BASH_BLOCK_RE.finditer(string=text)
        for line in LINE_RE.finditer(string=block.group())
        if _holds(text=line.group().split(sep=COMMENT_MARK, maxsplit=1)[0], phrase=phrase)
    ]
    assert starts, f"{where}: no bash block holds a `{phrase}` command line"
    return _folded(text=text[: starts[0]])


def _paragraphs_ending_by(text: str, at: int) -> list[str]:
    """The paragraphs of ``text`` that end at or before index ``at``, each folded."""
    paragraphs: list[str] = []
    begin = 0
    for gap in BLANK_LINES_RE.finditer(string=text):
        if gap.start() > at:
            break
        paragraphs.append(_folded(text=text[begin : gap.start()]))
        begin = gap.end()
    return paragraphs


def _kiro_check_gaps(paragraph: str) -> list[str]:
    """What the Kiro host check paragraph does not give: the two hosts, the stop, the remedy."""
    gaps = [f"`{host}`" for host in (MACOS, LINUX) if not _holds(text=paragraph, phrase=host)]
    if STOP_RE.search(string=paragraph) is None:
        gaps.append(STOP_ITEM)
    if REMEDY_RE.search(string=paragraph) is None:
        gaps.append(REMEDY_ITEM)
    return gaps


def _setup_claude_part(start: str, where: str) -> Section:
    return _section(text=_read(path=ROOT / SETUP_CLAUDE), start=start, end=SECTION_END_RE, where=where)


def _update_step_9() -> Section:
    task = _section(text=_read(path=ROOT / UPDATE_PROMPT), start=TASK, end=SECTION_END_RE, where=TASK_SITE)
    return _section(text=task.text, start=STEP_9, end=STEP_END_RE, where=STEP_9_SITE)


def _stale_texts(site: str) -> dict[str, str]:
    """Each text of ``site`` by its name: every file under ``prompts/``, or a module's docstring."""
    if site == PROMPTS_DIR:
        files = sorted(path for path in (ROOT / PROMPTS_DIR).rglob(pattern="*") if path.is_file())
        return {path.relative_to(ROOT).as_posix(): _read(path=path) for path in files}
    docstring = ast.get_docstring(node=ast.parse(source=_read(path=ROOT / site)))
    assert docstring is not None, f"{site} has no {MODULE_DOCSTRING}"
    return {f"{site} {MODULE_DOCSTRING}": docstring}


def test_part_6_2_gives_the_python3_command_before_the_selftest_sentence() -> None:
    part = _setup_claude_part(start=PART_6_2, where=PART_6_2_SITE)
    before = _before_sentence_holding(text=part.text, phrase=SELFTEST, where=PART_6_2_SITE)
    assert _holds(text=before, phrase=PYTHON3_REGISTRATION), (
        f"AC-4.1: {PART_6_2_SITE} does not give `{PYTHON3_REGISTRATION}` before the sentence holding `{SELFTEST}`"
    )


def test_part_12_1_gives_the_python3_command_before_the_selftest_line() -> None:
    part = _setup_claude_part(start=PART_12_1, where=PART_12_1_SITE)
    before = _before_bash_line_holding(text=part.text, phrase=SELFTEST, where=PART_12_1_SITE)
    assert _holds(text=before, phrase=PYTHON3_REGISTRATION), (
        f"AC-4.1: {PART_12_1_SITE} does not give `{PYTHON3_REGISTRATION}` before the `{SELFTEST}` command line of "
        "its bash block"
    )


def test_update_step_9_gives_the_python3_command_before_the_selftest() -> None:
    before = _before_occurrence(text=_update_step_9().text, phrase=SELFTEST, where=STEP_9_SITE)
    assert _holds(text=before, phrase=PYTHON3_REGISTRATION), (
        f"AC-4.1: {STEP_9_SITE} does not give `{PYTHON3_REGISTRATION}` before the step's `{SELFTEST}`"
    )


def test_part_12_2_gives_the_python3_command() -> None:
    part = _setup_claude_part(start=PART_12_2, where=PART_12_2_SITE)
    assert _holds(text=_folded(text=part.text), phrase=PYTHON3_REGISTRATION), (
        f"AC-4.1: {PART_12_2_SITE} does not give `{PYTHON3_REGISTRATION}`"
    )


def test_update_step_9_runs_the_command_on_every_machine() -> None:
    assert _holds(text=_folded(text=_update_step_9().text), phrase=EVERY_MACHINE), (
        f"AC-4.1: {STEP_9_SITE} does not name `{EVERY_MACHINE}`"
    )


def test_part_6_2_names_the_venv_before_the_selftest_sentence() -> None:
    # Part 6.2 already names `venv` in its `ruff-on-stop.sh` item, after the selftest sentence; the reason D7 adds
    # (the command runs without the project's venv) precedes that sentence with the command.
    part = _setup_claude_part(start=PART_6_2, where=PART_6_2_SITE)
    before = _before_sentence_holding(text=part.text, phrase=SELFTEST, where=PART_6_2_SITE)
    assert _holds(text=before, phrase=VENV), (
        f"AC-4.1: {PART_6_2_SITE} does not name `{VENV}` before the sentence holding `{SELFTEST}`"
    )


def test_update_step_9_names_the_venv() -> None:
    assert _holds(text=_folded(text=_update_step_9().text), phrase=VENV), (
        f"AC-4.1: {STEP_9_SITE} does not name `{VENV}`"
    )


def test_setup_kiro_checks_the_interpreter_before_the_descriptors() -> None:
    source = _read(path=ROOT / SETUP_KIRO)
    step = _section(text=source, start=KIRO_8A_1, end=SECTION_END_RE, where=KIRO_8A_1_SITE)
    mkdir_at = step.begin + _first_index(text=step.text, phrase=KIRO_AGENTS_MKDIR, where=KIRO_8A_1_SITE)
    holding = [
        paragraph
        for paragraph in _paragraphs_ending_by(text=source, at=mkdir_at)
        if _holds(text=paragraph, phrase=INTERPRETER_COMMAND)
    ]
    assert holding, (
        f"AC-4.2: no paragraph of {SETUP_KIRO} before the `{KIRO_AGENTS_MKDIR}` of 8A.1 holds `{INTERPRETER_COMMAND}`"
    )
    gaps = [_kiro_check_gaps(paragraph=paragraph) for paragraph in holding]
    assert [] in gaps, (
        f"AC-4.2: each paragraph of {SETUP_KIRO} holding `{INTERPRETER_COMMAND}` before 8A.1 lacks something: {gaps}"
    )


@pytest.mark.parametrize(argnames="site", argvalues=STALE_SITES)
def test_no_text_says_python_resolves_everywhere(site: str) -> None:
    hits = [
        f"{name}: {phrase!r}"
        for name, text in _stale_texts(site=site).items()
        for phrase in STALE_PHRASES
        if _holds(text=_folded(text=text), phrase=phrase)
    ]
    assert not hits, f"AC-4.3: {site} still says that `python` resolves on PATH everywhere: {hits}"
