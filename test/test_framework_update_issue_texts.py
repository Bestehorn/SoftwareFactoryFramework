"""The texts that run, file, take, hold, install and describe the framework update steps (issue #93).

AC-1.1, AC-1.6, AC-4.2, AC-5.1, AC-9.1, AC-9.2 and UB-6, with the oracles of the design's Correctness Properties and
the phrases its D1, D7, D10 and D11 state:

- ``test_every_caller_runs_file_after_the_check`` (AC-1.1): each caller section of D10, Remote Sync of both
  orchestrators, step 2 of both ``continue-work`` texts and Step 3 of both ``close-session`` texts, names
  ``python scripts/framework_update_issue.py file`` exactly once, after ``python scripts/framework_update_check.py``,
  and one sentence of it holds ``exits 10``, that command, ``once from the project root`` and ``continues whatever``.
- ``test_filing_texts_name_framework_release`` (AC-1.6): the one line opening with ``Origin:`` of the filing rule's
  "Filing mechanics", of its Kiro twin in ``prompts/setup-kiro.txt`` and of both draft templates names
  ``framework-release``; in the rule and the twin one sentence holds ``framework-release``,
  ``scripts/framework_update_issue.py`` and ``nothing else writes it``; each template's line also names
  ``update steps``, the value marked as the update steps' own.
- ``test_update_merge_runs_hold_check_first`` (AC-4.2): step 8 of the ``## Task`` of ``prompts/update.txt`` names
  ``python scripts/framework_update_issue.py hold-check`` before its first ``merge the PR`` and its first
  ``enqueue-pr``, and one sentence holds the command and ``merge only when it exits 0 or 13``.
- ``test_select_takes_update_issue_first`` (AC-5.1): in each ``## SELECT`` the text before ``**Returned work
  first.**``, the update step, names the lowest-numbered open issue labelled ``framework-update`` of its tag,
  ``framework-update-awaiting-approval``, ``claim-check`` exit 3, ``scripts/framework_update_issue.py take <N>
  --run-id`` and that steps 1 to 4 never claim an issue labelled ``framework-update``.
- ``test_setup_copies_script_and_runs_labels`` (AC-9.1): setup-claude Part 5.3 and setup-kiro Part 6.2 name
  ``src/payload/scripts/framework_update_issue.py`` and, in one sentence with ``real token``,
  ``python scripts/framework_update_issue.py labels``; their subcommand lists name ``issue list``, ``list-prs`` and
  ``label create``, each in a sentence naming ``GitHub``, and ``mr list`` in one naming ``GitLab``; the update-check
  item of each Verification checklist and each "Shipped Python" list name ``scripts/framework_update_issue.py``.
- ``test_docs_name_the_script`` (AC-9.2): one sentence of "Writers" in ``docs/framework-update-check.md`` and in the
  module docstring of ``src/payload/scripts/framework_update_check.py`` (read as text and parsed with ``ast``, never
  imported) holds the update-steps phrases ``test_the_call_contract_is_stated`` reads and
  ``scripts/framework_update_issue.py``; one bullet of the map's ``## Layout`` names both the check's and the update
  steps' product paths.
- ``test_intake_never_drafts_framework_release`` (UB-6): the ``Origin:`` line of the issue-draft template and of the
  Kiro intake agent's template (its configuration's ``prompt`` member) still names the four other values, and every
  line of either that names ``framework-release`` names ``never drafted``. It passes on today's texts, which name
  ``framework-release`` nowhere; ``test_filing_texts_name_framework_release`` requires both templates to name it, so
  the pair never passes on a template that leaves the value out.

A section is found by its heading or opening words: each cut runs from its start, which occurs exactly once in the
text cut so far, to the first match of its end after it, else to the end of that text, and a section with nothing
after its start fails. Every file's existence is asserted before it is read. Phrases are matched on the section's
plain text: whitespace runs, line breaks included, folded to one space, backticks dropped, case ignored. A phrase
that starts or ends with a word character matches only where no path character adjoins it, so
``scripts/framework_update_issue.py`` is not found inside ``src/payload/scripts/framework_update_issue.py``. Where
several phrases must be stated together, one sentence holds them all; a sentence never spans two paragraphs or two
top-level bullets.

Run: ``python scripts/run_tests.py test/test_framework_update_issue_texts.py``.
"""

from __future__ import annotations

import ast
import json
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
CONTINUE_WORK_CLAUDE = "clients/claude/commands/continue-work.md"
CONTINUE_WORK_KIRO = "clients/kiro/prompts/continue-work.md"
CLOSE_SESSION_CLAUDE = "clients/claude/commands/close-session.md"
CLOSE_SESSION_KIRO = "clients/kiro/prompts/close-session.md"
FILING_RULE_CLAUDE = "clients/claude/rules/issue-filing-discipline.md"
DRAFT_TEMPLATE_CLAUDE = "clients/claude/docs/issue-draft-template.md"
INTAKE_AGENT_KIRO = "clients/kiro/agents/issue-intake-agent.json"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
UPDATE_PROMPT = "prompts/update.txt"
LLM_MAP = "docs/forLLMConsumption.md"
CONTRACT_DOC = "docs/framework-update-check.md"
CHECK_SOURCE = "src/payload/scripts/framework_update_check.py"
# The member of the Kiro agent configuration that holds its prompt, the intake's draft template among it.
FIELD_PROMPT = "prompt"

# The headings and opening words each section starts at.
REMOTE_SYNC = "Remote Sync(target ="
CONTINUE_PLACE_CLAUDE = "**Then re-establish your place from disk"
CONTINUE_PLACE_KIRO = "**Re-establish your place from disk"
CONTINUE_STEP_2_CLAUDE = "2. Check each against reality"
CONTINUE_STEP_2_KIRO = "2. Verify that recorded state against reality"
CLOSE_SESSION_STEP_3 = "**Step 3 —"
SELECT = "## SELECT"
RETURNED_WORK_FIRST = "**Returned work first.**"
FILING_MECHANICS = "## Filing mechanics"
PROVENANCE_LINES_KIRO = "**Mandatory provenance lines in every filed body**"
TASK = "## Task"
STEP_8_OPENING = "8. Verify per the setup prompt's checklist"
PART_5_3 = "### Part 5.3 —"
PART_6_2 = "### Part 6.2 —"
PART_11 = "## PART 11 —"
PART_13 = "## PART 13 —"
VERIFICATION_CHECKLIST = "### Verification checklist"
UPDATE_CHECK_ITEM = "Framework update check"
SHIPPED_PYTHON = "### Shipped Python"
WRITERS_HEADING = "## Writers"
WRITERS_PARAGRAPH = "Writers:"
LAYOUT = "## Layout"
# The line of a provenance block or a draft template that carries the `Origin` values, indentation aside.
ORIGIN_OPENING = "Origin:"

# What ends a section: the next part of the same or a higher level.
FENCE_END_RE = re.compile(pattern=r"^[ \t]*```", flags=re.MULTILINE)
BOLD_PARAGRAPH_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
NUMBERED_STEP_END_RE = re.compile(pattern=r"^\d+\. ", flags=re.MULTILINE)
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"\n[ \t]*\n")
UPDATE_STEP_8_RE = re.compile(pattern=r"^8\. ", flags=re.MULTILINE)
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

# AC-1.1, the caller sentence of design D10: after the check, on exit 10, `file` once, whatever it exits.
CHECK_COMMAND = "python scripts/framework_update_check.py"
FILE_COMMAND = "python scripts/framework_update_issue.py file"
EXITS_10 = "exits 10"
ONCE_FROM_THE_PROJECT_ROOT = "once from the project root"
CONTINUES_WHATEVER = "continues whatever"
FILE_SENTENCE = (EXITS_10, FILE_COMMAND, ONCE_FROM_THE_PROJECT_ROOT, CONTINUES_WHATEVER)

# AC-1.6, design D1: the value on every `Origin:` line, the rule's and the twin's sentence, the templates' marking.
FRAMEWORK_RELEASE = "framework-release"
ISSUE_SCRIPT = "scripts/framework_update_issue.py"
NOTHING_ELSE_WRITES_IT = "nothing else writes it"
RULE_SENTENCE = (FRAMEWORK_RELEASE, ISSUE_SCRIPT, NOTHING_ELSE_WRITES_IT)
UPDATE_STEPS = "update steps"
TEMPLATE_ORIGIN_PHRASES = (FRAMEWORK_RELEASE, UPDATE_STEPS)

# UB-6: the intake drafts the four other values only; the update steps' value is marked as never drafted.
NEVER_DRAFTED = "never drafted"
ORIGIN_HUMAN_REQUEST = "human-request"
ORIGIN_SPAWNED_DISCOVERY = "spawned-discovery"
ORIGIN_SPAWNED_RESIDUAL = "spawned-residual"
ORIGIN_AGENT_SWEEP = "agent-sweep"
OTHER_ORIGINS = (ORIGIN_HUMAN_REQUEST, ORIGIN_SPAWNED_DISCOVERY, ORIGIN_SPAWNED_RESIDUAL, ORIGIN_AGENT_SWEEP)

# AC-4.2, design D7: `hold-check` before the merge, and the merge only on 0 or 13 (the off status).
HOLD_CHECK_COMMAND = "python scripts/framework_update_issue.py hold-check"
MERGE_ONLY_ON_0_OR_13 = "merge only when it exits 0 or 13"
HOLD_CHECK_SENTENCE = (HOLD_CHECK_COMMAND, MERGE_ONLY_ON_0_OR_13)
# The merge of step 8 and its `enqueue-pr` path under the steward, both preceded by the check (DL-011).
MERGE_THE_PR = "merge the PR"
ENQUEUE_PR = "enqueue-pr"
MERGE_PHRASES = (MERGE_THE_PR, ENQUEUE_PR)

# AC-5.1, design D10: the update step of SELECT and what it names.
LOWEST_UPDATE_ISSUE = "lowest-numbered open issue labelled `framework-update` of its tag"
AWAITING_APPROVAL_LABEL = "framework-update-awaiting-approval"
TAKE_COMMAND = "scripts/framework_update_issue.py take <N> --run-id"
STEPS_1_TO_4_NEVER_CLAIM = "steps 1 to 4 never claim an issue labelled `framework-update`"
# AC-3.2, AC-3.3, AC-3.5: the worker's halves, what it does after each answer of `take`.
KEEPS_THE_CLAIM = "keeps the claim"
SELECTS_NEXT_ISSUE = "goes on to select its next issue"
GOES_ON_WITHOUT_IT = "goes on without it"
UPDATE_STEP_PHRASES = (
    LOWEST_UPDATE_ISSUE,
    AWAITING_APPROVAL_LABEL,
    TAKE_COMMAND,
    STEPS_1_TO_4_NEVER_CLAIM,
    KEEPS_THE_CLAIM,
    SELECTS_NEXT_ISSUE,
    GOES_ON_WITHOUT_IT,
)
# `claim-check` exit 3, the claim check's "no live claim", in the plain text: `exit 3` or `exits 3`.
CLAIM_CHECK_EXIT_3 = "claim-check exit 3"
CLAIM_CHECK_EXIT_3_RE = re.compile(
    pattern=NO_PATH_CHARACTER_BEFORE + r"claim-check\W{0,3}exits?\W{0,3}3(?![\w-]|\.\d)", flags=re.IGNORECASE
)

# AC-9.1, design D11: the copy step, the `labels` run once a real token is pasted, and the wrapper verbs per forge.
ISSUE_SOURCE = "src/payload/scripts/framework_update_issue.py"
LABELS_COMMAND = "python scripts/framework_update_issue.py labels"
REAL_TOKEN = "real token"
COPY_STEP_PHRASES = (ISSUE_SOURCE, LABELS_COMMAND)
# The instruction itself, not only its two parts in one sentence: a sentence saying not to run the step fails it.
RUN_LABELS_ONCE_PASTED = f"once a {REAL_TOKEN} is pasted, run {LABELS_COMMAND}"
LABELS_SENTENCE = (RUN_LABELS_ONCE_PASTED,)
GITHUB = "GitHub"
GITLAB = "GitLab"
ISSUE_LIST = "issue list"
LIST_PRS = "list-prs"
LABEL_CREATE = "label create"
MR_LIST = "mr list"
# Each verb of Requirement 7, stated in a sentence that names its forge.
FORGE_VERBS: tuple[tuple[str, str], ...] = (
    (GITHUB, ISSUE_LIST),
    (GITHUB, LIST_PRS),
    (GITHUB, LABEL_CREATE),
    (GITLAB, MR_LIST),
)

# AC-9.2, design D11: the update-steps sentence of "Writers" names the script; the map's bullet names both scripts.
THE_UPDATE_STEPS = "the update steps"
STATE_IN_PROGRESS = "in-progress"
REASON_SKIPPED = "skipped"
REASON_HOLD = "hold"
WRITERS_SENTENCE = (THE_UPDATE_STEPS, STATE_IN_PROGRESS, REASON_SKIPPED, REASON_HOLD, ISSUE_SCRIPT)
MAP_BULLET_PHRASES = (CHECK_SOURCE, ISSUE_SOURCE)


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


def _sentence_gaps(*, raw: str, phrases: tuple[str, ...]) -> list[str]:
    """One line when no sentence of ``raw`` holds every phrase."""
    return [] if _sentence_holding(sentences=_units(text=raw), phrases=phrases) else [f"no sentence holds {phrases}"]


def _origin_line(*, raw: str, where: str) -> str:
    """The one line of ``raw`` that opens with ``Origin:``, indentation aside, in plain form."""
    lines = [line for line in raw.split(sep=LINE_FEED) if line.lstrip().startswith(ORIGIN_OPENING)]
    assert len(lines) == 1, f"{where}: {len(lines)} lines open with `{ORIGIN_OPENING}`, expected exactly one"
    return _plain(text=lines[0])


# --- Where a text comes from: a file, a module docstring, a member of a JSON configuration ---------------------------


@dataclass(frozen=True)
class Source(ABC):
    """One text a section is cut from; reading it asserts its file exists."""

    path: str

    @property
    @abstractmethod
    def kind(self) -> str:
        """What part of the file the text is, in a failure message; empty for the whole file."""

    @abstractmethod
    def text(self) -> str:
        """The text, as written, with LF line breaks."""

    @property
    def where(self) -> str:
        return f"{self.path}{self.kind}"


class FileSource(Source):
    """The file, read whole."""

    @property
    def kind(self) -> str:
        return ""

    def text(self) -> str:
        return _read(path=ROOT / self.path)


class DocstringSource(Source):
    """The module docstring of a Python file, parsed with ``ast`` and never imported."""

    @property
    def kind(self) -> str:
        return " (the module docstring)"

    def text(self) -> str:
        source = _read(path=ROOT / self.path)
        try:
            tree = ast.parse(source=source)
        except SyntaxError as error:
            raise AssertionError(f"{self.path}: the source does not parse: {error}") from error
        docstring = ast.get_docstring(node=tree)
        assert docstring, f"{self.path}: no module docstring could be read from the parsed source"
        return docstring


@dataclass(frozen=True)
class JsonMemberSource(Source):
    """One string member of a JSON object file, the Kiro agent configuration's prompt."""

    member: str

    @property
    def kind(self) -> str:
        return f" (its {self.member!r} member)"

    def text(self) -> str:
        document = json.loads(s=_read(path=ROOT / self.path))
        assert isinstance(document, dict), f"{self.path}: not a JSON object"
        value = document.get(self.member)
        assert isinstance(value, str), f"{self.path}: no string member {self.member!r}"
        return value.replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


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
    """One part of one text, found by applying its cuts in order to the whole text; no cut is the whole text."""

    source: Source
    label: str
    cuts: tuple[Cut, ...] = ()

    @property
    def where(self) -> str:
        return f"{self.source.where} {self.label}"

    def found(self) -> str:
        """The section as written; it must hold something after its start."""
        text = self.source.text()
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start if self.cuts else ""
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text


class Located(Protocol):
    """Anything a row is parametrized over: it says where its text is."""

    @property
    def where(self) -> str: ...


def _ids(*, items: tuple[Located, ...]) -> list[str]:
    return [item.where for item in items]


# --- AC-1.1: every caller runs `file` once on exit 10, after the check, whatever it exits ---------------------------


@dataclass(frozen=True)
class Caller:
    """One caller section of design D10, which runs the check and, on its exit 10, `file`."""

    section: Section

    @property
    def where(self) -> str:
        return self.section.where

    def gaps(self) -> list[str]:
        """One line per part of D10's caller sentence the section does not state where it must."""
        raw = self.section.found()
        plain = _plain(text=raw)
        runs = [match.start() for match in _phrase_re(phrase=FILE_COMMAND).finditer(string=plain)]
        check = _phrase_re(phrase=CHECK_COMMAND).search(string=plain)
        gaps = []
        if len(runs) != 1:
            gaps.append(f"names {FILE_COMMAND!r} {len(runs)} times, expected exactly once")
        if check is None:
            gaps.append(f"does not name the check's command {CHECK_COMMAND!r}")
        else:
            gaps.extend(
                f"names {FILE_COMMAND!r} at plain offset {run}, before the check's command ends at {check.end()}"
                for run in runs
                if run < check.end()
            )
        gaps.extend(_sentence_gaps(raw=raw, phrases=FILE_SENTENCE))
        return gaps


CALLERS = (
    Caller(
        section=Section(
            source=FileSource(path=ORCHESTRATOR_CLAUDE),
            label="Remote Sync",
            cuts=(Cut(start=REMOTE_SYNC, end=FENCE_END_RE),),
        )
    ),
    Caller(
        section=Section(
            source=FileSource(path=ORCHESTRATOR_KIRO),
            label="Remote Sync",
            cuts=(Cut(start=REMOTE_SYNC, end=FENCE_END_RE),),
        )
    ),
    Caller(
        section=Section(
            source=FileSource(path=CONTINUE_WORK_CLAUDE),
            label="Then re-establish your place from disk, step 2",
            cuts=(
                Cut(start=CONTINUE_PLACE_CLAUDE, end=BOLD_PARAGRAPH_END_RE),
                Cut(start=CONTINUE_STEP_2_CLAUDE, end=NUMBERED_STEP_END_RE),
            ),
        )
    ),
    Caller(
        section=Section(
            source=FileSource(path=CONTINUE_WORK_KIRO),
            label="Re-establish your place from disk, step 2",
            cuts=(
                Cut(start=CONTINUE_PLACE_KIRO, end=BOLD_PARAGRAPH_END_RE),
                Cut(start=CONTINUE_STEP_2_KIRO, end=NUMBERED_STEP_END_RE),
            ),
        )
    ),
    Caller(
        section=Section(
            source=FileSource(path=CLOSE_SESSION_CLAUDE),
            label="Step 3",
            cuts=(Cut(start=CLOSE_SESSION_STEP_3, end=BOLD_PARAGRAPH_END_RE),),
        )
    ),
    Caller(
        section=Section(
            source=FileSource(path=CLOSE_SESSION_KIRO),
            label="Step 3",
            cuts=(Cut(start=CLOSE_SESSION_STEP_3, end=BOLD_PARAGRAPH_END_RE),),
        )
    ),
)


@pytest.mark.parametrize(argnames="caller", argvalues=CALLERS, ids=_ids(items=CALLERS))
def test_every_caller_runs_file_after_the_check(caller: Caller) -> None:
    gaps = caller.gaps()
    assert not gaps, f"AC-1.1: {caller.where} does not run `file` as D10 states:\n" + "\n".join(gaps)


# --- AC-1.6, UB-6: the filing texts name `framework-release`; the intake's templates never draft it ----------------


@dataclass(frozen=True)
class FilingText(ABC):
    """One text of design D1 that lists the `Origin` values a filed body may carry."""

    section: Section

    @property
    def where(self) -> str:
        return self.section.where

    def origin_line(self, *, raw: str) -> str:
        """The section's one ``Origin:`` line, in plain form."""
        return _origin_line(raw=raw, where=self.where)

    @abstractmethod
    def gaps(self) -> list[str]:
        """One line per part of D1 the text does not state (AC-1.6)."""


class FilingRuleText(FilingText):
    """The filing rule's provenance block and the sentence after it that names the value as the update steps' own."""

    def gaps(self) -> list[str]:
        raw = self.section.found()
        gaps = [f"its `{ORIGIN_OPENING}` line {gap}" for gap in self._origin_gaps(raw=raw)]
        gaps.extend(_sentence_gaps(raw=raw, phrases=RULE_SENTENCE))
        return gaps

    def _origin_gaps(self, *, raw: str) -> list[str]:
        return _missing(text=self.origin_line(raw=raw), phrases=(FRAMEWORK_RELEASE,))


class DraftTemplateText(FilingText):
    """A draft template of the issue-intake agent, whose `Origin:` line marks the value as never drafted."""

    def gaps(self) -> list[str]:
        line = self.origin_line(raw=self.section.found())
        return [f"its `{ORIGIN_OPENING}` line {gap}" for gap in _missing(text=line, phrases=TEMPLATE_ORIGIN_PHRASES)]

    def intake_gaps(self) -> list[str]:
        """UB-6: the four other values stay on the `Origin:` line, and every line naming the value never drafts it."""
        raw = self.section.found()
        gaps = [
            f"its `{ORIGIN_OPENING}` line {gap}"
            for gap in _missing(text=self.origin_line(raw=raw), phrases=OTHER_ORIGINS)
        ]
        gaps.extend(
            f"the line {plain!r} names {FRAMEWORK_RELEASE!r} without {NEVER_DRAFTED!r}"
            for plain in (_plain(text=line) for line in raw.split(sep=LINE_FEED))
            if _names(text=plain, phrase=FRAMEWORK_RELEASE) and not _names(text=plain, phrase=NEVER_DRAFTED)
        )
        return gaps


DRAFT_TEMPLATES = (
    DraftTemplateText(section=Section(source=FileSource(path=DRAFT_TEMPLATE_CLAUDE), label="the draft template")),
    DraftTemplateText(
        section=Section(
            source=JsonMemberSource(path=INTAKE_AGENT_KIRO, member=FIELD_PROMPT), label="the intake's draft template"
        )
    ),
)
FILING_TEXTS: tuple[FilingText, ...] = (
    FilingRuleText(
        section=Section(
            source=FileSource(path=FILING_RULE_CLAUDE),
            label="Filing mechanics",
            cuts=(Cut(start=FILING_MECHANICS, end=H1_TO_H2_END_RE),),
        )
    ),
    FilingRuleText(
        section=Section(
            source=FileSource(path=SETUP_KIRO),
            label="the provenance lines of steering issue-filing-discipline.md",
            cuts=(Cut(start=PROVENANCE_LINES_KIRO, end=BOLD_PARAGRAPH_END_RE),),
        )
    ),
    *DRAFT_TEMPLATES,
)


@pytest.mark.parametrize(argnames="filing_text", argvalues=FILING_TEXTS, ids=_ids(items=FILING_TEXTS))
def test_filing_texts_name_framework_release(filing_text: FilingText) -> None:
    gaps = filing_text.gaps()
    assert not gaps, f"AC-1.6: {filing_text.where} does not list {FRAMEWORK_RELEASE!r} as D1 states:\n" + "\n".join(
        gaps
    )


@pytest.mark.parametrize(argnames="template", argvalues=DRAFT_TEMPLATES, ids=_ids(items=DRAFT_TEMPLATES))
def test_intake_never_drafts_framework_release(template: DraftTemplateText) -> None:
    gaps = template.intake_gaps()
    assert not gaps, f"UB-6: {template.where} lets the intake draft {FRAMEWORK_RELEASE!r}:\n" + "\n".join(gaps)


# --- AC-4.2: the merge of prompts/update.txt runs `hold-check` first and merges only on 0 or 13 ----------------------

UPDATE_TASK = Section(
    source=FileSource(path=UPDATE_PROMPT), label="## Task", cuts=(Cut(start=TASK, end=H1_TO_H2_END_RE),)
)


def _update_step_8() -> str:
    """Step 8 of the ``## Task`` of prompts/update.txt: from the one line that opens it to the next step or heading."""
    task = UPDATE_TASK.found()
    openings = list(UPDATE_STEP_8_RE.finditer(string=task))
    assert len(openings) == 1, f"{UPDATE_TASK.where}: {len(openings)} lines open step 8, expected exactly one"
    following = UPDATE_STEP_END_RE.search(string=task, pos=openings[0].end())
    return task[openings[0].start() : len(task) if following is None else following.start()]


def test_update_merge_runs_hold_check_first() -> None:
    step = _update_step_8()
    plain = _plain(text=step)
    gaps = [] if step.startswith(STEP_8_OPENING) else [f"does not open with {STEP_8_OPENING!r}"]
    check = _phrase_re(phrase=HOLD_CHECK_COMMAND).search(string=plain)
    merges = {phrase: _phrase_re(phrase=phrase).search(string=plain) for phrase in MERGE_PHRASES}
    gaps.extend(f"does not name its merge {phrase!r}" for phrase, merge in merges.items() if merge is None)
    if check is None:
        gaps.append(f"does not name {HOLD_CHECK_COMMAND!r}")
    else:
        gaps.extend(
            f"names {phrase!r} at plain offset {merge.start()}, before {HOLD_CHECK_COMMAND!r} at {check.start()}"
            for phrase, merge in merges.items()
            if merge is not None and merge.start() < check.start()
        )
    gaps.extend(_sentence_gaps(raw=step, phrases=HOLD_CHECK_SENTENCE))
    assert not gaps, f"AC-4.2: {UPDATE_PROMPT} step 8 does not hold the merge as D7 states:\n" + "\n".join(gaps)


# --- AC-5.1: SELECT takes the update issue first, with `take`, and never claims it otherwise ------------------------


@dataclass(frozen=True)
class SelectSection:
    """The ``## SELECT`` of one orchestrator, whose update step is all of it before ``**Returned work first.**``."""

    section: Section

    @property
    def where(self) -> str:
        return self.section.where

    def update_step(self) -> str:
        """The text of SELECT that precedes its returned-work step."""
        select = self.section.found()
        count = select.count(RETURNED_WORK_FIRST)
        assert count == 1, f"{self.where}: `{RETURNED_WORK_FIRST}` occurs {count} times, expected exactly once"
        return select[: select.index(RETURNED_WORK_FIRST)]

    def gaps(self) -> list[str]:
        """One line per part of D10's update step the text before ``**Returned work first.**`` does not name."""
        plain = _plain(text=self.update_step())
        gaps = _missing(text=plain, phrases=UPDATE_STEP_PHRASES)
        if CLAIM_CHECK_EXIT_3_RE.search(string=plain) is None:
            gaps.append(f"does not name {CLAIM_CHECK_EXIT_3!r}")
        return gaps


SELECT_SECTIONS = (
    SelectSection(
        section=Section(
            source=FileSource(path=ORCHESTRATOR_CLAUDE), label=SELECT, cuts=(Cut(start=SELECT, end=H1_TO_H2_END_RE),)
        )
    ),
    SelectSection(
        section=Section(
            source=FileSource(path=ORCHESTRATOR_KIRO), label=SELECT, cuts=(Cut(start=SELECT, end=H1_TO_H2_END_RE),)
        )
    ),
)


@pytest.mark.parametrize(argnames="select", argvalues=SELECT_SECTIONS, ids=_ids(items=SELECT_SECTIONS))
def test_select_takes_update_issue_first(select: SelectSection) -> None:
    gaps = select.gaps()
    assert not gaps, (
        f"AC-5.1: {select.where} does not take the update issue before `{RETURNED_WORK_FIRST}` as D10 states:\n"
        + "\n".join(gaps)
    )


# --- AC-9.1: the setup prompts copy the script, run `labels`, list the verbs and name the script ---------------------


@dataclass(frozen=True)
class SetupPrompt:
    """The parts of one setup prompt that install the update steps (design D11)."""

    copy_step: Section
    checklist_item: Section
    shipped_python: Section

    @property
    def where(self) -> str:
        return self.copy_step.source.path

    def gaps(self) -> list[str]:
        """One line per part of D11 the prompt does not state where it must."""
        raw = self.copy_step.found()
        units = _units(text=raw)
        gaps = [f"{self.copy_step.label} {gap}" for gap in _missing(text=_plain(text=raw), phrases=COPY_STEP_PHRASES)]
        gaps.extend(f"{self.copy_step.label}: {gap}" for gap in _sentence_gaps(raw=raw, phrases=LABELS_SENTENCE))
        gaps.extend(
            f"{self.copy_step.label}: no sentence names {verb!r} with {forge!r}"
            for forge, verb in FORGE_VERBS
            if not _sentence_holding(sentences=units, phrases=(forge, verb))
        )
        for listing in (self.checklist_item, self.shipped_python):
            plain = _plain(text=listing.found())
            gaps.extend(f"{listing.label} {gap}" for gap in _missing(text=plain, phrases=(ISSUE_SCRIPT,)))
        return gaps


SETUP_PROMPTS = (
    SetupPrompt(
        copy_step=Section(
            source=FileSource(path=SETUP_CLAUDE), label="Part 5.3", cuts=(Cut(start=PART_5_3, end=H2_TO_H3_END_RE),)
        ),
        checklist_item=Section(
            source=FileSource(path=SETUP_CLAUDE),
            label="Part 11 Verification checklist, Framework update check",
            cuts=(
                Cut(start=PART_11, end=H1_TO_H2_END_RE),
                Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE),
                Cut(start=UPDATE_CHECK_ITEM, end=NUMBERED_STEP_END_RE),
            ),
        ),
        shipped_python=Section(
            source=FileSource(path=SETUP_CLAUDE),
            label="Shipped Python",
            cuts=(Cut(start=SHIPPED_PYTHON, end=H2_TO_H3_END_RE),),
        ),
    ),
    SetupPrompt(
        copy_step=Section(
            source=FileSource(path=SETUP_KIRO), label="Part 6.2", cuts=(Cut(start=PART_6_2, end=H2_TO_H3_END_RE),)
        ),
        checklist_item=Section(
            source=FileSource(path=SETUP_KIRO),
            label="PART 13 Verification checklist, Framework update check",
            cuts=(
                Cut(start=PART_13, end=H1_TO_H2_END_RE),
                Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE),
                Cut(start=UPDATE_CHECK_ITEM, end=NUMBERED_STEP_END_RE),
            ),
        ),
        shipped_python=Section(
            source=FileSource(path=SETUP_KIRO),
            label="Shipped Python",
            cuts=(Cut(start=SHIPPED_PYTHON, end=H2_TO_H3_END_RE),),
        ),
    ),
)


@pytest.mark.parametrize(argnames="setup", argvalues=SETUP_PROMPTS, ids=_ids(items=SETUP_PROMPTS))
def test_setup_copies_script_and_runs_labels(setup: SetupPrompt) -> None:
    gaps = setup.gaps()
    assert not gaps, f"AC-9.1: {setup.where} does not install the update steps as D11 states:\n" + "\n".join(gaps)


# --- AC-9.2: both "Writers" and the map name the script --------------------------------------------------------------


@dataclass(frozen=True)
class DocText(ABC):
    """One text of design D11 that must name the update steps' script."""

    section: Section

    @property
    def where(self) -> str:
        return self.section.where

    @abstractmethod
    def gaps(self) -> list[str]:
        """One line per part of D11 the text does not state."""


class WritersText(DocText):
    """A "Writers" part of the call contract, whose update-steps sentence names the script."""

    def gaps(self) -> list[str]:
        return _sentence_gaps(raw=self.section.found(), phrases=WRITERS_SENTENCE)


class LayoutBulletText(DocText):
    """The map's ``## Layout``, one bullet of which names the check and the update steps' script."""

    def gaps(self) -> list[str]:
        bullets = [_plain(text=bullet) for bullet in BULLET_BOUNDARY_RE.split(string=self.section.found())]
        naming = [bullet for bullet in bullets if not _missing(text=bullet, phrases=MAP_BULLET_PHRASES)]
        return [] if naming else [f"no bullet names all of {MAP_BULLET_PHRASES}"]


DOC_TEXTS: tuple[DocText, ...] = (
    WritersText(
        section=Section(
            source=FileSource(path=CONTRACT_DOC),
            label=WRITERS_HEADING,
            cuts=(Cut(start=WRITERS_HEADING, end=H1_TO_H2_END_RE),),
        )
    ),
    WritersText(
        section=Section(
            source=DocstringSource(path=CHECK_SOURCE),
            label=WRITERS_PARAGRAPH,
            cuts=(Cut(start=WRITERS_PARAGRAPH, end=PARAGRAPH_END_RE),),
        )
    ),
    LayoutBulletText(
        section=Section(source=FileSource(path=LLM_MAP), label=LAYOUT, cuts=(Cut(start=LAYOUT, end=H1_TO_H2_END_RE),))
    ),
)


@pytest.mark.parametrize(argnames="doc", argvalues=DOC_TEXTS, ids=_ids(items=DOC_TEXTS))
def test_docs_name_the_script(doc: DocText) -> None:
    gaps = doc.gaps()
    assert not gaps, f"AC-9.2: {doc.where} does not name {ISSUE_SCRIPT!r} as D11 states:\n" + "\n".join(gaps)
