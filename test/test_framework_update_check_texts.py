"""The texts that run, install and describe the daily framework update check (issue #90).

AC-6.1, AC-6.2, AC-7.1 to AC-7.5 and UB-1, with the oracles of the design's Correctness Properties and the phrases
its D8 and D9 state:

- ``test_every_caller_runs_the_check_after_its_network_step`` (AC-6.1, UB-1): each caller section of D8, Remote Sync
  of both orchestrators, step 2 of both ``continue-work`` texts and Step 3 of both ``close-session`` texts, names
  ``python scripts/framework_update_check.py`` exactly once, after the phrase of the network step it already takes
  (``fetch origin``, or ``via the wrapper`` where it reads the forge through the wrapper); it says that it continues
  whatever the check exits, and one sentence of it says that the check is never re-issued, its 11 being a held
  release and not a wait's timeout (C1).
- ``test_the_call_contract_is_stated`` (AC-6.2): ``docs/framework-update-check.md`` and the module docstring of
  ``src/payload/scripts/framework_update_check.py``, read as text and parsed with ``ast``, never imported, each state
  D9's contract: the command, no argument, the project root, every exit status followed by its meaning, the three
  files and the directory they lie in, the result file's states and members, and both writers. Issue #171 (AC-1.1,
  AC-1.2, AC-2.1, its design D8): the reasons of ``held`` include ``rolled-back``.
- ``test_the_setup_prompts_ask_the_mode_once`` (AC-7.1): setup-claude Rule 7 and setup-kiro Rule 6 hold
  ``update.mode``, ``ask (Recommended)``, ``auto`` and ``off`` in that order, and one sentence naming
  ``config/framework.json`` and ``already sets update.mode``, the condition that skips the question.
- ``test_the_copy_steps_record_the_mode_and_the_url`` (AC-7.2): setup-claude Part 5.3 and setup-kiro Part 6.2 copy the
  script, set ``update.mode``, run ``record-source --framework``, say in one sentence that ``remote get-url origin`` is
  never run on its own, name the ``user information`` that is removed, and never ``set update.source_url``.
- ``test_update_step_7_records_the_url`` (AC-7.3): step 7 of the ``## Task`` of ``prompts/update.txt`` opens with
  ``7. Write the marker``, holds the same command and statement, and no ``set update.source_url``.
- ``test_the_checklists_verify_the_keys`` (AC-7.4): the Verification checklists of setup-claude Part 11 and setup-kiro
  PART 13 hold ``get update.mode``, ``get update.source_url`` and ``no user information``.
- ``test_the_shipped_python_lists_name_the_check`` (AC-7.4): each setup prompt's "Shipped Python" list names
  ``scripts/framework_update_check.py``.
- ``test_the_map_names_the_check`` (AC-7.5): one bullet of the map's ``## Layout`` names
  ``src/payload/scripts/framework_update_check.py`` and ``docs/framework-update-check.md``.

A section is found by its heading or opening words: each cut runs from its start, which occurs exactly once in the
text cut so far, to the first match of its end after it, else to the end of that text, and a section with nothing
after its start fails. Every file's existence is asserted before it is read. Phrases are matched on the section's
plain text: whitespace runs, line breaks included, folded to one space, backticks dropped, case ignored. A phrase
that starts or ends with a word character matches only where no path character adjoins it, so
``scripts/framework_update_check.py`` is not found inside ``src/payload/scripts/framework_update_check.py``. Where
several phrases must be stated together, one sentence holds them all; a sentence never spans two paragraphs or two
top-level bullets of a prompt's step.

Run: ``python scripts/run_tests.py test/test_framework_update_check_texts.py``.
"""

from __future__ import annotations

import ast
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
CONTINUE_WORK_CLAUDE = "clients/claude/commands/continue-work.md"
CONTINUE_WORK_KIRO = "clients/kiro/prompts/continue-work.md"
CLOSE_SESSION_CLAUDE = "clients/claude/commands/close-session.md"
CLOSE_SESSION_KIRO = "clients/kiro/prompts/close-session.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
UPDATE_PROMPT = "prompts/update.txt"
LLM_MAP = "docs/forLLMConsumption.md"
CONTRACT_DOC = "docs/framework-update-check.md"
CHECK_SOURCE = "src/payload/scripts/framework_update_check.py"

# The headings and opening words each section starts at.
REMOTE_SYNC = "Remote Sync(target ="
CONTINUE_PLACE_CLAUDE = "**Then re-establish your place from disk"
CONTINUE_PLACE_KIRO = "**Re-establish your place from disk"
CONTINUE_STEP_2_CLAUDE = "2. Check each against reality"
CONTINUE_STEP_2_KIRO = "2. Verify that recorded state against reality"
CLOSE_SESSION_STEP_3 = "**Step 3 —"
RULE_7_CLAUDE = "### Rule 7:"
RULE_6_KIRO = "### Rule 6:"
PART_5_3 = "### Part 5.3 —"
PART_6_2 = "### Part 6.2 —"
PART_11 = "## PART 11 —"
PART_13 = "## PART 13 —"
VERIFICATION_CHECKLIST = "### Verification checklist"
SHIPPED_PYTHON = "### Shipped Python"
TASK = "## Task"
STEP_7_OPENING = "7. Write the marker"
LAYOUT = "## Layout"

# What ends a section: the next part of the same or a higher level.
FENCE_END_RE = re.compile(pattern=r"^[ \t]*```", flags=re.MULTILINE)
BOLD_PARAGRAPH_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
NUMBERED_STEP_END_RE = re.compile(pattern=r"^\d+\. ", flags=re.MULTILINE)
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
UPDATE_STEP_7_RE = re.compile(pattern=r"^7\. ", flags=re.MULTILINE)
UPDATE_STEP_END_RE = re.compile(pattern=r"^(?:\d+[a-z]?\. |#{2,3} )", flags=re.MULTILINE)

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=- )")
BULLET_BOUNDARY_RE = re.compile(pattern=r"\n(?=- )")
WORD_CHAR_RE = re.compile(pattern=r"\w")
NO_PATH_CHARACTER_BEFORE = r"(?<![\w./-])"
NO_PATH_CHARACTER_AFTER = r"(?![\w-]|\.[\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# C1, the caller text of design D8, and the network steps the callers already take (UB-1).
CHECK_COMMAND = "python scripts/framework_update_check.py"
FETCH_ORIGIN = "fetch origin"
VIA_THE_WRAPPER = "via the wrapper"
CONTINUES_WHATEVER_IT_EXITS = "continues whatever it exits"
NEVER_RE_ISSUED = "never re-issued"
HELD_RELEASE_NOT_A_TIMEOUT = "its 11 is a held release, not a wait's timeout"
NEVER_RE_ISSUED_SENTENCE = (NEVER_RE_ISSUED, HELD_RELEASE_NOT_A_TIMEOUT)

# D9: the call contract. The command, its working directory and where its files lie.
NO_ARGUMENT = "no argument"
PROJECT_ROOT = "project root"
COMMON_DIR_COMMAND = "git rev-parse --git-common-dir"
STAMP_FILENAME = "framework-update-stamp"
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
JSON_OBJECT = "JSON object"
# The result file's format (D3): its four states, its members and the reasons of `held`.
STATE_CURRENT = "current"
STATE_AVAILABLE = "available"
STATE_HELD = "held"
STATE_IN_PROGRESS = "in-progress"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_REASON = "reason"
FIELD_UNTIL = "until"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
REASON_COOLDOWN = "cooldown"
REASON_SKIPPED = "skipped"
REASON_HOLD = "hold"
# Issue #171 design D8: the update steps' `held` row gains the reason of a release a lock's `held_releases` holds.
REASON_ROLLED_BACK = "rolled-back"
CONTRACT_PHRASES = (
    CHECK_COMMAND,
    NO_ARGUMENT,
    PROJECT_ROOT,
    COMMON_DIR_COMMAND,
    STAMP_FILENAME,
    RESULT_FILENAME,
    LOCK_FILENAME,
    JSON_OBJECT,
    STATE_CURRENT,
    STATE_AVAILABLE,
    STATE_HELD,
    STATE_IN_PROGRESS,
    FIELD_STATE,
    FIELD_TAG,
    FIELD_INSTALLED,
    FIELD_REASON,
    FIELD_UNTIL,
    FIELD_ISSUE,
    FIELD_WAITING,
    REASON_COOLDOWN,
    REASON_SKIPPED,
    REASON_HOLD,
    REASON_ROLLED_BACK,
)
# D9's exit statuses, the values of D2's `EXIT_*` constants, each with the first words of its meaning. A status is
# stated where it is followed, across at most a few non-word characters and an optional `EXIT_*` name, by its meaning,
# as a row of D9's table reads: `| 10 | available <tag>: ...`.
EXIT_STATUS_MEANINGS: tuple[tuple[int, str], ...] = (
    (0, STATE_CURRENT),
    (10, STATE_AVAILABLE),
    (11, STATE_HELD),
    (12, "another check of this clone is running"),
    (13, "update.mode is off"),
    (14, "update.source_url is empty"),
    (1, "error"),
    (2, "usage"),
)
EXIT_STATUS_HEAD = r"(?<![\w.#/-])"
EXIT_STATUS_TAIL = r"(?![\w.-])"
EXIT_MEANING_GAP = r"\W{0,8}(?:EXIT_[A-Z_]+\W{0,8})?"
# D9 "Writers": the check writes its three records, the update steps theirs, each stated in one sentence.
THE_CHECK = "the check"
THE_UPDATE_STEPS = "the update steps"
WRITER_STATEMENTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("the check writes its records", (THE_CHECK, STATE_CURRENT, STATE_AVAILABLE, REASON_COOLDOWN)),
    ("the update steps write theirs", (THE_UPDATE_STEPS, STATE_IN_PROGRESS, REASON_SKIPPED, REASON_HOLD)),
)

# AC-7.1: the question of Rule 7 (Kiro Rule 6), in its order, and the condition that skips it.
KEY_UPDATE_MODE = "update.mode"
ASK_RECOMMENDED = "ask (Recommended)"
MODE_AUTO = "auto"
MODE_OFF = "off"
QUESTION_ORDER = (KEY_UPDATE_MODE, ASK_RECOMMENDED, MODE_AUTO, MODE_OFF)
PROJECT_FILE = "config/framework.json"
ALREADY_SETS_THE_MODE = "already sets update.mode"
SKIP_CONDITION = (PROJECT_FILE, ALREADY_SETS_THE_MODE)

# AC-7.2, AC-7.3: the copy steps and update step 7 record the mode and the URL.
INSTALLED_CHECK = "scripts/framework_update_check.py"
SET_MODE = "set update.mode"
RECORD_SOURCE = "record-source --framework"
GET_URL = "remote get-url origin"
NEVER_RUN_ON_ITS_OWN = "never run on its own"
USER_INFORMATION = "user information"
SET_SOURCE_URL = "set update.source_url"
URL_STATEMENT = (GET_URL, NEVER_RUN_ON_ITS_OWN)
COPY_STEP_PHRASES = (
    CHECK_SOURCE,
    INSTALLED_CHECK,
    SET_MODE,
    RECORD_SOURCE,
    GET_URL,
    NEVER_RUN_ON_ITS_OWN,
    USER_INFORMATION,
)
STEP_7_PHRASES = (RECORD_SOURCE, GET_URL, NEVER_RUN_ON_ITS_OWN, USER_INFORMATION)

# AC-7.4: the checklists verify both keys; the shipped-Python lists name the installed script.
GET_MODE = "get update.mode"
GET_SOURCE_URL = "get update.source_url"
NO_USER_INFORMATION = "no user information"
CHECKLIST_PHRASES = (GET_MODE, GET_SOURCE_URL, NO_USER_INFORMATION)

# AC-7.5: the map's one Layout bullet names the script and the topic doc.
MAP_BULLET_PHRASES = (CHECK_SOURCE, CONTRACT_DOC)


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks: the form every phrase is matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _phrase_re(*, phrase: str) -> re.Pattern[str]:
    """``phrase`` in plain form, case ignored; at a word-character end no path character may adjoin it."""
    plain = _plain(text=phrase)
    head = NO_PATH_CHARACTER_BEFORE if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = NO_PATH_CHARACTER_AFTER if WORD_CHAR_RE.match(string=plain[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)


def _names(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` names ``phrase``."""
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _missing(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """One line per phrase the plain ``text`` does not name."""
    return [f"does not name {phrase!r}" for phrase in phrases if not _names(text=text, phrase=phrase)]


def _sentences(*, text: str) -> list[str]:
    """The sentences of ``text``, each in plain form."""
    return [_plain(text=sentence) for sentence in SENTENCE_END_RE.split(string=_folded(text=text))]


def _units(*, text: str) -> list[str]:
    """The sentences of ``text``, a paragraph or a top-level bullet never sharing one, each in plain form."""
    return [sentence for block in BLOCK_BOUNDARY_RE.split(string=text) for sentence in _sentences(text=block)]


def _sentence_holding(*, sentences: list[str], phrases: tuple[str, ...]) -> bool:
    """Whether one sentence names every phrase."""
    return any(all(_names(text=sentence, phrase=phrase) for phrase in phrases) for sentence in sentences)


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text."""

    start: str
    end: re.Pattern[str] | None = None

    def apply(self, *, text: str, where: str) -> str:
        count = text.count(self.start)
        assert count == 1, f"{where}: `{self.start}` occurs {count} times, expected exactly once"
        begin = text.index(self.start)
        stop = len(text)
        if self.end is not None:
            match = self.end.search(string=text, pos=begin + len(self.start))
            stop = len(text) if match is None else match.start()
        return text[begin:stop]


@dataclass(frozen=True)
class Section:
    """One part of one file, found by applying its cuts in order to the whole file."""

    path: str
    label: str
    cuts: tuple[Cut, ...]

    @property
    def where(self) -> str:
        return f"{self.path} {self.label}"

    def found(self) -> str:
        """The section as written; it must hold something after its start."""
        text = _read(path=ROOT / self.path)
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text


def _section_ids(*, sections: tuple[Section, ...]) -> list[str]:
    return [section.where for section in sections]


# --- AC-6.1, UB-1: every caller runs the check once, after the network step it already takes ------------------------


@dataclass(frozen=True)
class Caller:
    """One caller section of design D8 and the phrase of the network step it already takes."""

    section: Section
    network_step: str

    def gaps(self) -> list[str]:
        """One line per part of C1 the section does not state where it must."""
        raw = self.section.found()
        plain = _plain(text=raw)
        runs = [match.start() for match in _phrase_re(phrase=CHECK_COMMAND).finditer(string=plain)]
        network = _phrase_re(phrase=self.network_step).search(string=plain)
        gaps = []
        if len(runs) != 1:
            gaps.append(f"names {CHECK_COMMAND!r} {len(runs)} times, expected exactly once")
        if network is None:
            gaps.append(f"does not name its network step {self.network_step!r}")
        else:
            gaps.extend(
                f"names {CHECK_COMMAND!r} at plain offset {run}, before its network step {self.network_step!r} ends "
                f"at {network.end()}"
                for run in runs
                if run < network.end()
            )
        gaps.extend(_missing(text=plain, phrases=(CONTINUES_WHATEVER_IT_EXITS,)))
        if not _sentence_holding(sentences=_sentences(text=raw), phrases=NEVER_RE_ISSUED_SENTENCE):
            gaps.append(f"no sentence holds all of {NEVER_RE_ISSUED_SENTENCE}")
        return gaps


REMOTE_SYNC_CLAUDE = Section(
    path=ORCHESTRATOR_CLAUDE, label="Remote Sync", cuts=(Cut(start=REMOTE_SYNC, end=FENCE_END_RE),)
)
REMOTE_SYNC_KIRO = Section(
    path=ORCHESTRATOR_KIRO, label="Remote Sync", cuts=(Cut(start=REMOTE_SYNC, end=FENCE_END_RE),)
)
CONTINUE_STEP_2_CLAUDE_SECTION = Section(
    path=CONTINUE_WORK_CLAUDE,
    label="Then re-establish your place from disk, step 2",
    cuts=(
        Cut(start=CONTINUE_PLACE_CLAUDE, end=BOLD_PARAGRAPH_END_RE),
        Cut(start=CONTINUE_STEP_2_CLAUDE, end=NUMBERED_STEP_END_RE),
    ),
)
CONTINUE_STEP_2_KIRO_SECTION = Section(
    path=CONTINUE_WORK_KIRO,
    label="Re-establish your place from disk, step 2",
    cuts=(
        Cut(start=CONTINUE_PLACE_KIRO, end=BOLD_PARAGRAPH_END_RE),
        Cut(start=CONTINUE_STEP_2_KIRO, end=NUMBERED_STEP_END_RE),
    ),
)
CLOSE_SESSION_STEP_3_CLAUDE = Section(
    path=CLOSE_SESSION_CLAUDE, label="Step 3", cuts=(Cut(start=CLOSE_SESSION_STEP_3, end=BOLD_PARAGRAPH_END_RE),)
)
CLOSE_SESSION_STEP_3_KIRO = Section(
    path=CLOSE_SESSION_KIRO, label="Step 3", cuts=(Cut(start=CLOSE_SESSION_STEP_3, end=BOLD_PARAGRAPH_END_RE),)
)

CALLERS = (
    Caller(section=REMOTE_SYNC_CLAUDE, network_step=FETCH_ORIGIN),
    Caller(section=REMOTE_SYNC_KIRO, network_step=FETCH_ORIGIN),
    Caller(section=CONTINUE_STEP_2_CLAUDE_SECTION, network_step=FETCH_ORIGIN),
    Caller(section=CONTINUE_STEP_2_KIRO_SECTION, network_step=VIA_THE_WRAPPER),
    Caller(section=CLOSE_SESSION_STEP_3_CLAUDE, network_step=VIA_THE_WRAPPER),
    Caller(section=CLOSE_SESSION_STEP_3_KIRO, network_step=VIA_THE_WRAPPER),
)


@pytest.mark.parametrize(argnames="caller", argvalues=CALLERS, ids=[caller.section.where for caller in CALLERS])
def test_every_caller_runs_the_check_after_its_network_step(caller: Caller) -> None:
    gaps = caller.gaps()
    assert not gaps, f"AC-6.1: {caller.section.where} does not run the check as C1 states:\n" + "\n".join(gaps)


# --- AC-6.2: the call contract, in the topic doc and in the script's docstring ---------------------------------------


def _exit_status_re(*, status: int, meaning: str) -> re.Pattern[str]:
    """``status`` as a whole number, then, past a few non-word characters and an optional `EXIT_*` name, ``meaning``."""
    return re.compile(
        pattern=EXIT_STATUS_HEAD
        + str(status)
        + EXIT_STATUS_TAIL
        + EXIT_MEANING_GAP
        + re.escape(pattern=_plain(text=meaning)),
        flags=re.IGNORECASE,
    )


@dataclass(frozen=True)
class ContractText(ABC):
    """One text that states the call contract of design D9."""

    path: str

    @property
    @abstractmethod
    def kind(self) -> str:
        """What this text is, in a failure message."""

    @abstractmethod
    def text(self) -> str:
        """The text, as written."""

    @property
    def where(self) -> str:
        return f"{self.path} ({self.kind})"

    def gaps(self) -> list[str]:
        """One line per part of D9 the text does not state."""
        raw = self.text()
        plain = _plain(text=raw)
        gaps = _missing(text=plain, phrases=CONTRACT_PHRASES)
        gaps.extend(
            f"does not state exit {status} followed by its meaning {meaning!r}"
            for status, meaning in EXIT_STATUS_MEANINGS
            if _exit_status_re(status=status, meaning=meaning).search(string=plain) is None
        )
        sentences = _sentences(text=raw)
        gaps.extend(
            f"no sentence states that {what}: {phrases}"
            for what, phrases in WRITER_STATEMENTS
            if not _sentence_holding(sentences=sentences, phrases=phrases)
        )
        return gaps


class DocumentContractText(ContractText):
    """The topic doc, read whole."""

    @property
    def kind(self) -> str:
        return "the topic doc"

    def text(self) -> str:
        return _read(path=ROOT / self.path)


def _module_docstring(*, source: str) -> str | None:
    """The module docstring of ``source``, parsed and never imported; ``None`` when it has none or does not parse."""
    try:
        tree = ast.parse(source=source)
    except SyntaxError:
        return None
    return ast.get_docstring(node=tree)


class DocstringContractText(ContractText):
    """The module docstring of the script, the copy every project installs."""

    @property
    def kind(self) -> str:
        return "the module docstring"

    def text(self) -> str:
        docstring = _module_docstring(source=_read(path=ROOT / self.path))
        assert docstring, f"{self.path}: no module docstring could be read from the parsed source"
        return docstring


CONTRACT_TEXTS = (DocumentContractText(path=CONTRACT_DOC), DocstringContractText(path=CHECK_SOURCE))


@pytest.mark.parametrize(
    argnames="contract", argvalues=CONTRACT_TEXTS, ids=[contract.where for contract in CONTRACT_TEXTS]
)
def test_the_call_contract_is_stated(contract: ContractText) -> None:
    gaps = contract.gaps()
    assert not gaps, f"AC-6.2: {contract.where} does not state the call contract of D9:\n" + "\n".join(gaps)


# --- AC-7.1: the setup prompts ask the mode once ---------------------------------------------------------------------


def _order_gaps(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """Whether the plain ``text`` names ``phrases`` in their order, each after the one before it."""
    position = 0
    previous = ""
    for phrase in phrases:
        match = _phrase_re(phrase=phrase).search(string=text, pos=position)
        if match is None:
            after = f" after {previous!r}" if previous else ""
            return [f"does not name {phrase!r}{after}; expected the order {phrases}"]
        position = match.end()
        previous = phrase
    return []


MODE_QUESTIONS = (
    Section(path=SETUP_CLAUDE, label="Rule 7", cuts=(Cut(start=RULE_7_CLAUDE, end=SUBSECTION_END_RE),)),
    Section(path=SETUP_KIRO, label="Rule 6", cuts=(Cut(start=RULE_6_KIRO, end=SUBSECTION_END_RE),)),
)


@pytest.mark.parametrize(argnames="section", argvalues=MODE_QUESTIONS, ids=_section_ids(sections=MODE_QUESTIONS))
def test_the_setup_prompts_ask_the_mode_once(section: Section) -> None:
    raw = section.found()
    gaps = _order_gaps(text=_plain(text=raw), phrases=QUESTION_ORDER)
    if not _sentence_holding(sentences=_units(text=raw), phrases=SKIP_CONDITION):
        gaps.append(f"no sentence states the condition that skips the question: {SKIP_CONDITION}")
    assert not gaps, f"AC-7.1: {section.where} does not ask the update mode as D8 states:\n" + "\n".join(gaps)


# --- AC-7.2, AC-7.3: the copy steps and update step 7 record the mode and the URL ------------------------------------


def _url_gaps(*, raw: str, phrases: tuple[str, ...]) -> list[str]:
    """What a step that records ``update.source_url`` does not state, and the setter it must never use for it."""
    plain = _plain(text=raw)
    gaps = _missing(text=plain, phrases=phrases)
    if not _sentence_holding(sentences=_units(text=raw), phrases=URL_STATEMENT):
        gaps.append(f"no sentence states that {GET_URL!r} is {NEVER_RUN_ON_ITS_OWN!r}")
    if _names(text=plain, phrase=SET_SOURCE_URL):
        gaps.append(f"names {SET_SOURCE_URL!r}; the URL is recorded with {RECORD_SOURCE!r} only")
    return gaps


COPY_STEPS = (
    Section(path=SETUP_CLAUDE, label="Part 5.3", cuts=(Cut(start=PART_5_3, end=H2_TO_H3_END_RE),)),
    Section(path=SETUP_KIRO, label="Part 6.2", cuts=(Cut(start=PART_6_2, end=H2_TO_H3_END_RE),)),
)


@pytest.mark.parametrize(argnames="section", argvalues=COPY_STEPS, ids=_section_ids(sections=COPY_STEPS))
def test_the_copy_steps_record_the_mode_and_the_url(section: Section) -> None:
    gaps = _url_gaps(raw=section.found(), phrases=COPY_STEP_PHRASES)
    assert not gaps, f"AC-7.2: {section.where} does not install the check as D8 states:\n" + "\n".join(gaps)


UPDATE_TASK = Section(path=UPDATE_PROMPT, label="## Task", cuts=(Cut(start=TASK, end=H1_TO_H2_END_RE),))


def _update_step_7() -> str:
    """Step 7 of the ``## Task`` of prompts/update.txt: from the one line that opens it to the next step or heading."""
    task = UPDATE_TASK.found()
    openings = list(UPDATE_STEP_7_RE.finditer(string=task))
    assert len(openings) == 1, f"{UPDATE_TASK.where}: {len(openings)} lines open step 7, expected exactly one"
    following = UPDATE_STEP_END_RE.search(string=task, pos=openings[0].end())
    return task[openings[0].start() : len(task) if following is None else following.start()]


def test_update_step_7_records_the_url() -> None:
    step = _update_step_7()
    gaps = [] if step.startswith(STEP_7_OPENING) else [f"does not open with {STEP_7_OPENING!r}"]
    gaps.extend(_url_gaps(raw=step, phrases=STEP_7_PHRASES))
    assert not gaps, f"AC-7.3: {UPDATE_PROMPT} step 7 does not record the URL as D8 states:\n" + "\n".join(gaps)


# --- AC-7.4: the checklists verify the keys; the shipped-Python lists name the check ----------------------------------

CHECKLISTS = (
    Section(
        path=SETUP_CLAUDE,
        label="Part 11 Verification checklist",
        cuts=(Cut(start=PART_11, end=H1_TO_H2_END_RE), Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE)),
    ),
    Section(
        path=SETUP_KIRO,
        label="PART 13 Verification checklist",
        cuts=(Cut(start=PART_13, end=H1_TO_H2_END_RE), Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE)),
    ),
)


@pytest.mark.parametrize(argnames="section", argvalues=CHECKLISTS, ids=_section_ids(sections=CHECKLISTS))
def test_the_checklists_verify_the_keys(section: Section) -> None:
    gaps = _missing(text=_plain(text=section.found()), phrases=CHECKLIST_PHRASES)
    assert not gaps, f"AC-7.4: {section.where} does not verify the update keys:\n" + "\n".join(gaps)


SHIPPED_PYTHON_LISTS = (
    Section(path=SETUP_CLAUDE, label="Shipped Python", cuts=(Cut(start=SHIPPED_PYTHON, end=H2_TO_H3_END_RE),)),
    Section(path=SETUP_KIRO, label="Shipped Python", cuts=(Cut(start=SHIPPED_PYTHON, end=H2_TO_H3_END_RE),)),
)


@pytest.mark.parametrize(
    argnames="section", argvalues=SHIPPED_PYTHON_LISTS, ids=_section_ids(sections=SHIPPED_PYTHON_LISTS)
)
def test_the_shipped_python_lists_name_the_check(section: Section) -> None:
    gaps = _missing(text=_plain(text=section.found()), phrases=(INSTALLED_CHECK,))
    assert not gaps, f"AC-7.4: {section.where} does not list the check:\n" + "\n".join(gaps)


# --- AC-7.5: the map names the check and its topic doc --------------------------------------------------------------

MAP_LAYOUT = Section(path=LLM_MAP, label="## Layout", cuts=(Cut(start=LAYOUT, end=H1_TO_H2_END_RE),))


def test_the_map_names_the_check() -> None:
    bullets = [_plain(text=bullet) for bullet in BULLET_BOUNDARY_RE.split(string=MAP_LAYOUT.found())]
    naming = [bullet for bullet in bullets if not _missing(text=bullet, phrases=MAP_BULLET_PHRASES)]
    assert naming, f"AC-7.5: no bullet of {MAP_LAYOUT.where} names all of {MAP_BULLET_PHRASES}"
