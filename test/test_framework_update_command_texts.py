"""The texts that apply, answer, install and describe the framework update of issue #95.

AC-1.4, AC-4.1 to AC-4.9, AC-5.1, AC-5.2, AC-5.4, AC-6.1 to AC-6.5, UB-1, UB-2 and UB-6, with the phrases design D11,
D12 and D13 state for each file:

- ``test_update_run_asks_nothing`` (AC-1.4): in each orchestrator SELECT's update step still skips a waiting issue,
  and the UPDATE section says the run never asks the operator anything about the update.
- ``test_select_skips_needs_operator`` (AC-4.1, AC-5.4, UB-2, UB-6): SELECT's update step selects an issue carrying
  neither the waiting nor the needs-operator label, one sentence makes an exit 0 the run's current issue and goes to
  UPDATE, the step no longer says it ``applies no release``, and every other issue still ranks as today.
- ``test_update_section_applies_the_release`` (AC-4.1 to AC-4.3, AC-4.7, AC-5.1, AC-5.2): UPDATE, a section after
  SELECT, names the own-session sentence, the twin's worktree command, the clone of ``update.source_url``, the update
  prompt of the tag and its step-1 pin, the PR body's ``Refs #<N>``, the one-pass fix, ``delivery.verification``, a
  returned PR claimed again with ``take``, update.txt step 2's stop as returned work, the push before
  ``fail <N> --run-id`` and ``A red CI run is not this case``.
- ``test_update_merges_only_after_hold_check_and_issue_read`` (AC-4.4 to AC-4.6): UPDATE item 6 runs ``hold-check``
  and reads N immediately before the merge or the enqueue, and states each of its four outcomes in one sentence.
- ``test_update_prompt_names_update_run_branch`` (AC-4.8): one sentence of step 3 of ``prompts/update.txt`` names the
  update run's branch ``framework-update-<release tag>``, the one ``take`` pushed.
- ``test_hand_run_keeps_date_branch`` (UB-1): step 3 keeps the date-named branch, step 1 its pin of the newest release
  and step 8 its merge on 0 or 13. These rows pin unchanged text and pass before the change.
- ``test_work_issue_takes_update_issue`` (AC-4.9): one bullet of Step 1 of ``/work-issue`` claims an update issue with
  ``take`` and hands it to the UPDATE section.
- ``test_command_maps_every_subcommand`` (AC-6.1, AC-6.2): the command's frontmatter is the design's, line for line;
  its text maps each subcommand to its verb of the script, empty arguments to ``status`` and ``mode auto`` also to
  ``approve``, and drives a settings PR.
- ``test_kiro_prompt_and_install_texts`` (AC-6.3): the Kiro prompt's opening and mapping, the Kiro README's first
  section, Contents row and Install line, and setup-kiro's 8A.5, 9.4d, appendix bullet and report template.
- ``test_setup_claude_installs_command`` (AC-6.4): setup-claude Part 6.1's copy line and invocation, the APPENDIX, and
  Part 13.1's counts, which stay.
- ``test_docs_name_the_verbs`` (AC-6.5): the result-file rows and "Writers" of ``docs/framework-update-check.md`` name
  ``approve`` and ``skip``; the map's update-steps bullet names the seven new verbs, the four labels and the update run.

A section is found by cuts: each cut runs from its start, which occurs exactly once in the text cut so far (a cut
with no start opens at the start of that text), to the first match of its end after it, else to the end of that text,
and a section with nothing after its start fails. Every file's existence is asserted before it is read. Text is
matched with whitespace runs, line breaks included, folded to one space and case ignored. A phrase written without
backticks is matched on the text with its backticks dropped, and where it starts or ends with a word character no
path character may adjoin it, so ``/framework-update`` is not found in ``commands/framework-update.md``; a phrase
written with backticks, a verb's code span, must stand in the text with them. Where several phrases must be stated
together, one unit holds them all: a sentence (never spanning a paragraph, a bullet or a numbered item, at any
indentation), a line, or a bullet.

Run: ``python scripts/run_tests.py test/test_framework_update_command_texts.py``.
"""

from __future__ import annotations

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
WORK_ISSUE = "clients/claude/commands/work-issue.md"
COMMAND_CLAUDE = "clients/claude/commands/framework-update.md"
PROMPT_KIRO = "clients/kiro/prompts/framework-update.md"
README_KIRO = "clients/kiro/README.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
UPDATE_PROMPT = "prompts/update.txt"
CONTRACT_DOC = "docs/framework-update-check.md"
LLM_MAP = "docs/forLLMConsumption.md"

# The headings and opening words each section starts at.
SELECT = "## SELECT"
UPDATE = "## UPDATE"
RETURNED_WORK_FIRST = "**Returned work first.**"
ITEM_6_OPENING = "6. Immediately before"
TASK = "## Task"
UPDATE_STEP_1_OPENING = "1. Pin the framework"
UPDATE_STEP_3_OPENING = "3. Isolate."
UPDATE_STEP_8_OPENING = "8. Verify per the setup prompt's checklist"
WORK_ISSUE_STEP_1 = "**Step 1: Read issue X fresh from the remote**"
KIRO_PROMPT_HEADING = "# Framework-Update — answer or steer the framework update (Kiro)"
CONTENTS = "## Contents"
INSTALL = "## Install"
SETUP_KIRO_8A_5 = "### 8A.5 "
SETUP_KIRO_9_4D = "#### 9.4d "
SETUP_KIRO_APPENDIX_PROMPTS = "### Reusable prompts (PART 8A.5)"
SETUP_KIRO_REPORT_PROMPTS = "- Reusable prompts in `.kiro/prompts/` (PART 8A.5):"
SETUP_CLAUDE_PART_6_1 = "### Part 6.1 — User-invoked workflows"
SETUP_CLAUDE_PART_13_1 = "### Part 13.1 — What gets installed"
SETUP_CLAUDE_APPENDIX = "## APPENDIX — QUICK REFERENCE"
FILES = "## Files"
WRITERS = "## Writers"
LAYOUT = "## Layout"

# What ends a section: the next part of the same or a higher level.
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H1_TO_H4_END_RE = re.compile(pattern=r"^#{1,4} ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
BOLD_PARAGRAPH_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
UPDATE_STEP_END_RE = re.compile(pattern=r"^(?:\d+[a-z]?\. |#{2,3} )", flags=re.MULTILINE)
TOP_LEVEL_BULLET_END_RE = re.compile(pattern=r"^- ", flags=re.MULTILINE)
HORIZONTAL_RULE_RE = re.compile(pattern=r"^---[ \t]*$", flags=re.MULTILINE)
RETURNED_WORK_FIRST_RE = re.compile(pattern=re.escape(pattern=RETURNED_WORK_FIRST))

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=[ \t]*(?:- |\d+[a-z]?\. ))")
WORD_CHAR_RE = re.compile(pattern=r"\w")
NO_PATH_CHARACTER_BEFORE = r"(?<![\w./-])"
NO_PATH_CHARACTER_AFTER = r"(?![\w-]|\.[\w-])"
CODE_MARK = "`"
TABLE_CELL_MARK = "|"
FRONTMATTER_FENCE = "---"
LINE_FEED = "\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# The update steps' script and the verbs it runs.
ISSUE_SCRIPT = "scripts/framework_update_issue.py"
ISSUE_SOURCE = "src/payload/scripts/framework_update_issue.py"
SCRIPT_COMMAND = f"python {ISSUE_SCRIPT}"
HOLD_CHECK_COMMAND = f"{SCRIPT_COMMAND} hold-check"

# AC-1.4, design D11: SELECT skips a waiting issue; the update run asks the operator nothing.
SKIPS_WAITING = "without framework-update-awaiting-approval"
NEVER_ASKS = "never asks the operator anything about it"

# AC-4.1, AC-5.4, UB-2, UB-6, design D11 SELECT: the selection, the exit-0 sentence, the dropped clause, the ranking.
SELECTION = "without framework-update-awaiting-approval and framework-update-needs-operator"
EXIT_0_SENTENCE = (
    "Exit 0: the update issue is issue X",
    "CURRENT_ISSUE",
    "go to UPDATE instead of PREPARE",
    "until UPDATE ends",
)
APPLIES_NO_RELEASE = "applies no release"
OTHER_ISSUES_RANK = "every other issue ranks as today"
NOTHING_INTERRUPTED = "nothing in flight is interrupted"

# AC-4.1 to AC-4.3, AC-4.7, AC-5.1, AC-5.2, design D11 UPDATE items 1 to 5, 7 and 8.
OWN_SESSION = ("applies the update itself, in this session", "never a subagent, a background task or another session")
WORKTREE_COMMAND_CLAUDE = (
    "git worktree add -b framework-update-<tag> .claude/worktrees/issue-<N> origin/framework-update-<tag>"
)
WORKTREE_COMMAND_KIRO = (
    "git worktree add -b framework-update-<tag> .kiro/worktrees/issue-<N> origin/framework-update-<tag>"
)
SOURCE_URL_COMMAND = "python scripts/framework_settings.py get update.source_url --trunk"
CREDENTIAL_FREE_CLONE = "git -c credential.helper= -c core.askPass= clone"
UPDATE_PROMPT_OF_TAG = "git -C <framework> show <tag>:prompts/update.txt"
PIN = "step 1 pins <tag> instead of the newest release"
REFS_BODY = "the body naming the issue Refs #<N>"
ONE_PASS = "a red run is fixed in one pass"
UNDER_VERIFICATION = "closes under delivery.verification"
RETAKE = ("claimed again with take <N> --run-id <run id>", "in place of QUEUE step 3's claim verb")
STEP_2_RETURNED = ("already current", "is returned work", "never with fail")
PUSH_TO_BRANCH = "push the worktree's work to framework-update-<tag>"
FAIL_COMMAND = f"{SCRIPT_COMMAND} fail <N> --run-id <run id> --reason"
NOT_THIS_CASE = "A red CI run is not this case"

# AC-4.4 to AC-4.6, design D11 UPDATE item 6: the check and the read before the merge, then each outcome.
NO_MERGE = "no merge"
OPENING_SENTENCE = (
    "Immediately before PR step 5's merge or QUEUE's enqueue",
    HOLD_CHECK_COMMAND,
    "a read of N",
    "get-issue N",
    "issue show N",
)
OUTCOME_MERGE = ("exit 0, N open and titled Framework update to <tag>", "merge or enqueue as for any PR")
OUTCOME_HELD = (
    "exit 11 or 13",
    NO_MERGE,
    "comment the printed line on N",
    "release-issue N --run-id <run id>",
    "issue release N --run-id <run id>",
    "keep the PR and the remote branch",
)
OUTCOME_GONE = (
    "N closed",
    "retitled",
    NO_MERGE,
    "close the PR",
    "delete-remote-branch",
    "delete-branch",
    "release the claim",
)
OUTCOME_OTHER = ("any other status", NO_MERGE, "item 8's case")
EXIT_13_STOPS = "Exit 13 stops the update run"

# AC-4.8, design D11: update.txt step 3's sentence for the update run.
UPDATE_RUN_SENTENCE = (
    "An update run",
    "Framework update to <release tag>",
    f"{SCRIPT_COMMAND} take",
    "works instead in the worktree on the branch framework-update-<release tag> that take pushed",
    "fetched from the remote",
    "the orchestrator's UPDATE section",
)

# UB-1: a run by hand keeps step 1's pin, step 3's date-named branch and step 8's merge on 0 or 13.
STEP_1_PIN = "Pin the framework to its newest release"
DATE_BRANCH = "on a new branch named framework-update-<YYYYMMDD>"
BASED_ON_DEFAULT = "based on the remote default branch"
MERGE_ONLY_ON_0_OR_13 = "merge only when it exits 0 or 13"

# AC-4.9, design D11: the update-issue bullet of `/work-issue` Step 1, its four phrases.
WORK_ISSUE_BULLET = (
    f"{SCRIPT_COMMAND} take <X> --run-id <run id> instead of the claim verb",
    "UPDATE section replaces Steps 3 to 7 and Step 8's landing",
    "a returned PR is re-claimed with take <X> --run-id <run id>",
    "Step 8's close-out, on the branch framework-update-<tag>",
)

# AC-6.1, design D12: the command's frontmatter, as written, line for line.
FRONTMATTER_LINES = (
    "description: Answer or steer the framework update from any session — status, approve, skip, hold, release, or "
    "mode auto|ask|off (a settings PR).",
    'argument-hint: "[status | approve [N] | skip [N] | hold | release | mode auto|ask|off]"',
    "disable-model-invocation: true",
    "allowed-tools: Read, Write, Edit, Bash, Grep, Glob",
)
# AC-6.1, design D1 and D12: each subcommand runs its verb of the script; empty arguments run `status`.
SCRIPT_VERBS = (
    f"{SCRIPT_COMMAND} status",
    f"{SCRIPT_COMMAND} approve [N]",
    f"{SCRIPT_COMMAND} skip [N]",
    f"{SCRIPT_COMMAND} hold",
    f"{SCRIPT_COMMAND} release",
    f"{SCRIPT_COMMAND} mode auto|ask|off",
)
EMPTY_MEANS_STATUS = "$ARGUMENTS names the subcommand, empty meaning status"
MODE_AUTO_SENTENCE = (
    "mode auto runs mode auto",
    "when it exits 0, approve without N",
    "its no-update-issue status is no failure",
)
# AC-6.2, design D12: the settings PR driven as the orchestrator drives a PR.
SETTINGS_PR_SENTENCE = (
    "After mode prints a settings PR",
    "bounded foreground wait",
    "a red run fixed in one pass",
    "python scripts/framework_settings.py get delivery.merge",
)

# AC-6.3, design D12: the Kiro prompt, the Kiro README and setup-kiro.
KIRO_OPENING_PHRASES = (
    "Kiro counterpart of the Claude Code /framework-update command",
    "clients/claude/commands/framework-update.md",
    "Installed to .kiro/prompts/framework-update.md",
    "/framework-update <subcommand>",
    "in V3",
    "@framework-update",
    "(status only)",
    "framework-update.kiro.hook",
)
NO_ARGUMENT_RUNS_STATUS = "runs status and lists the subcommands"
README_ARGUMENTS_SENTENCE = ("framework-update reads its subcommand from $ARGUMENTS", "the others read none")
README_STALE_ARGUMENTS = "prompts here read no argument"
README_ROW = (
    "framework-update.md",
    "/framework-update <subcommand> (CLI V3)",
    "@framework-update (other CLI engines)",
    '"Framework Update" hook (IDE)',
    "clients/claude/commands/framework-update.md",
)
KIRO_COPY_LINE = "cp clients/kiro/prompts/framework-update.md .kiro/prompts/"
KIRO_V3_INVOCATION = "/framework-update <subcommand>"
KIRO_AT_INVOCATION = "@framework-update"
HOOK_FILE = "framework-update.kiro.hook"
HOOK_NAME = 'name: "Framework Update"'
HOOK_TRIGGER = "trigger: userTriggered"
HOOK_ACTION = "action: askAgent"
HOOK_PROMPT = (
    "Read .kiro/prompts/framework-update.md COMPLETELY and execute it exactly as written, with no subcommand: run "
    "status and name the subcommands."
)
APPENDIX_BULLET = ("framework-update.md", KIRO_AT_INVOCATION, "9.4d")
PROMPT_NAME = "framework-update"

# AC-6.4, design D12: setup-claude installs the command and names it; Part 13.1's counts stay.
CLAUDE_COPY_LINE = "cp clients/claude/commands/framework-update.md .claude/commands/"
COMMAND_INVOCATION = "/framework-update"
FOUR_ENTRY_POINTS = "FOUR narrower entry points"
ALL_FIVE = "All five"

# AC-6.5, design D13: the docs name the verbs (as code spans), the four labels and the update run.
STATE_HELD = "`held`"
STATE_IN_PROGRESS = "`in-progress`"
VERB_APPROVE = "`approve`"
VERB_SKIP = "`skip`"
VERB_HOLD = "`hold`"
VERB_RELEASE = "`release`"
VERB_STATUS = "`status`"
VERB_MODE = "`mode`"
VERB_FAIL = "`fail`"
UPDATE_STEPS = "update steps"
WRITERS_SENTENCE = (UPDATE_STEPS, VERB_APPROVE, VERB_SKIP)
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_WAITING = "framework-update-awaiting-approval"
LABEL_NEEDS_OPERATOR = "framework-update-needs-operator"
UPDATE_RUN = "update run"
MAP_BULLET = (
    ISSUE_SOURCE,
    VERB_APPROVE,
    VERB_SKIP,
    VERB_HOLD,
    VERB_RELEASE,
    VERB_STATUS,
    VERB_MODE,
    VERB_FAIL,
    LABEL_UPDATE,
    LABEL_HOLD,
    LABEL_WAITING,
    LABEL_NEEDS_OPERATOR,
    UPDATE_RUN,
)
THREE_LABELS = "three labels"


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks: the form a phrase without backticks is matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _phrase_re(*, phrase: str) -> re.Pattern[str]:
    """``phrase`` as matched, case ignored: a code phrase as written, any other in plain form with no path character
    adjoining a word-character end."""
    if CODE_MARK in phrase:
        return re.compile(pattern=re.escape(pattern=_folded(text=phrase)), flags=re.IGNORECASE)
    plain = _plain(text=phrase)
    head = NO_PATH_CHARACTER_BEFORE if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = NO_PATH_CHARACTER_AFTER if WORD_CHAR_RE.match(string=plain[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)


def _matched_form(*, text: str, phrase: str) -> str:
    """The form of ``text`` that ``phrase`` is matched in: folded for a code phrase, plain for any other."""
    return _folded(text=text) if CODE_MARK in phrase else _plain(text=text)


def _names(*, text: str, phrase: str) -> bool:
    """Whether ``text`` names ``phrase``."""
    return _phrase_re(phrase=phrase).search(string=_matched_form(text=text, phrase=phrase)) is not None


def _offset(*, text: str, phrase: str) -> int | None:
    """Where ``phrase`` is first named in the matched form of ``text``, or None."""
    match = _phrase_re(phrase=phrase).search(string=_matched_form(text=text, phrase=phrase))
    return None if match is None else match.start()


def _blocks(*, raw: str) -> list[str]:
    """The paragraphs, bullets and numbered items of ``raw``, at any indentation, each folded."""
    return [_folded(text=block) for block in BLOCK_BOUNDARY_RE.split(string=raw) if block.strip()]


def _sentences(*, raw: str) -> list[str]:
    """The sentences of ``raw``, a block never sharing one with another, each folded."""
    return [sentence for block in _blocks(raw=raw) for sentence in SENTENCE_END_RE.split(string=block)]


def _lines(*, raw: str) -> list[str]:
    """The lines of ``raw`` that hold text, each folded."""
    return [_folded(text=line) for line in raw.split(sep=LINE_FEED) if line.strip()]


def _cells(*, line: str) -> list[str]:
    """The cells of a Markdown table row, each stripped; nothing for a line that is no table row."""
    if not line.lstrip().startswith(TABLE_CELL_MARK):
        return []
    return [cell.strip() for cell in line.strip().strip(TABLE_CELL_MARK).split(TABLE_CELL_MARK)]


# --- Where a text is: a section of one file, found by its cuts -------------------------------------------------------


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text."""

    start: str = ""
    end: re.Pattern[str] | None = None

    def apply(self, *, text: str, where: str) -> str:
        begin = 0
        if self.start:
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
    """One part of one file, found by applying its cuts in order to the whole file; no cut is the whole file."""

    path: str
    label: str
    cuts: tuple[Cut, ...] = ()

    @property
    def where(self) -> str:
        return f"{self.path} {self.label}"

    def source(self) -> str:
        """The whole file, which must exist."""
        return _read(path=ROOT / self.path)

    def found(self) -> str:
        """The section as written; it must hold something after its start."""
        text = self.source()
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start if self.cuts else ""
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text


# --- What a section must state: phrases named, stated together, absent, in order -------------------------------------


@dataclass(frozen=True)
class Site(ABC):
    """One section and what it must state: every ``named`` phrase, each ``together`` group within one unit, no
    ``absent`` phrase, and each ``ordered`` pair's first phrase before its second (both phrases without backticks)."""

    section: Section
    named: tuple[str, ...] = ()
    together: tuple[tuple[str, ...], ...] = ()
    absent: tuple[str, ...] = ()
    ordered: tuple[tuple[str, str], ...] = ()

    @property
    def where(self) -> str:
        return self.section.where

    @property
    @abstractmethod
    def unit(self) -> str:
        """What one unit of the section is, in a failure message."""

    @abstractmethod
    def units(self, *, raw: str) -> list[str]:
        """The units of ``raw`` that a ``together`` group must be stated within, each folded."""

    def gaps(self) -> list[str]:
        """One line per thing the section does not state as it must."""
        raw = self.section.found()
        return self._phrase_gaps(raw=raw) + self._together_gaps(raw=raw) + self._order_gaps(raw=raw)

    def _phrase_gaps(self, *, raw: str) -> list[str]:
        gaps = [f"does not name {phrase!r}" for phrase in self.named if not _names(text=raw, phrase=phrase)]
        gaps.extend(f"still names {phrase!r}" for phrase in self.absent if _names(text=raw, phrase=phrase))
        return gaps

    def _together_gaps(self, *, raw: str) -> list[str]:
        units = self.units(raw=raw)
        gaps = []
        for group in self.together:
            if any(all(_names(text=unit, phrase=phrase) for phrase in group) for unit in units):
                continue
            nowhere = [phrase for phrase in group if not _names(text=raw, phrase=phrase)]
            gaps.append(f"no {self.unit} names all of {group}; not named at all: {nowhere}")
        return gaps

    def _order_gaps(self, *, raw: str) -> list[str]:
        gaps = []
        for earlier, later in self.ordered:
            first = _offset(text=raw, phrase=earlier)
            second = _offset(text=raw, phrase=later)
            if first is None or second is None:
                gaps.append(f"does not name both {earlier!r} and {later!r}, the first before the second")
            elif second < first:
                gaps.append(f"names {later!r} at plain offset {second}, before {earlier!r} at {first}")
        return gaps


class SentenceSite(Site):
    """A section whose groups are each stated in one sentence."""

    @property
    def unit(self) -> str:
        return "sentence"

    def units(self, *, raw: str) -> list[str]:
        return _sentences(raw=raw)


class LineSite(Site):
    """A section whose groups are each stated on one line, a table row among them."""

    @property
    def unit(self) -> str:
        return "line"

    def units(self, *, raw: str) -> list[str]:
        return _lines(raw=raw)


class BulletSite(Site):
    """A section whose groups are each stated in one bullet, paragraph or numbered item."""

    @property
    def unit(self) -> str:
        return "bullet"

    def units(self, *, raw: str) -> list[str]:
        return _blocks(raw=raw)


@dataclass(frozen=True)
class OpeningSite(SentenceSite):
    """A prompt's opening paragraphs, in a file whose first line is ``first_line``."""

    first_line: str = ""

    def gaps(self) -> list[str]:
        written = self.section.source().split(sep=LINE_FEED, maxsplit=1)[0]
        gaps = [] if written == self.first_line else [f"opens with {written!r}, not {self.first_line!r}"]
        return gaps + super().gaps()


@dataclass(frozen=True)
class TableRowSite(LineSite):
    """One row of a table in the section, the one whose first cell is ``first_cell`` and which names every phrase of
    ``selected_by``; its last cell, the "Written by" column, names every phrase of ``last_cell``."""

    first_cell: str = ""
    selected_by: tuple[str, ...] = ()
    last_cell: tuple[str, ...] = ()

    def _rows(self, *, raw: str) -> list[list[str]]:
        rows = []
        for line in raw.split(sep=LINE_FEED):
            cells = _cells(line=line)
            if cells and cells[0] == self.first_cell and all(_names(text=line, phrase=p) for p in self.selected_by):
                rows.append(cells)
        return rows

    def gaps(self) -> list[str]:
        rows = self._rows(raw=self.section.found())
        if len(rows) != 1:
            return [f"{len(rows)} rows open with {self.first_cell!r} and name {self.selected_by}, expected one"]
        written_by = rows[0][-1]
        gaps = [
            f"its last cell {written_by!r} does not name {phrase!r}"
            for phrase in self.last_cell
            if not _names(text=written_by, phrase=phrase)
        ]
        return gaps + super().gaps()


@dataclass(frozen=True)
class FrontmatterSite(LineSite):
    """A command file whose frontmatter, between its opening ``---`` line and the next, is ``lines`` exactly."""

    lines: tuple[str, ...] = ()

    def gaps(self) -> list[str]:
        written = self.section.source().split(sep=LINE_FEED)
        if written[0] != FRONTMATTER_FENCE or FRONTMATTER_FENCE not in written[1:]:
            return [f"does not open with a frontmatter between two {FRONTMATTER_FENCE!r} lines"]
        frontmatter = written[1 : written.index(FRONTMATTER_FENCE, 1)]
        gaps = [f"its frontmatter lacks the line {line!r}" for line in self.lines if line not in frontmatter]
        gaps.extend(
            f"its frontmatter has the line {line!r}, not the design's" for line in frontmatter if line not in self.lines
        )
        return gaps + super().gaps()


class Located(Protocol):
    """Anything a row is parametrized over: it says where its text is."""

    @property
    def where(self) -> str: ...


def _ids(*, items: tuple[Located, ...]) -> list[str]:
    return [item.where for item in items]


def _gaps(*, sites: tuple[Site, ...]) -> list[str]:
    """Every site's gaps, each prefixed with where it is; a section that cannot be found is one gap of its own."""
    gaps = []
    for site in sites:
        try:
            gaps.extend(f"{site.where}: {gap}" for gap in site.gaps())
        except AssertionError as error:
            gaps.append(str(error))
    return gaps


# --- AC-1.4, AC-4.1 to AC-4.7, AC-5.1, AC-5.2, AC-5.4, UB-2, UB-6: SELECT and UPDATE of both orchestrators ----------


@dataclass(frozen=True)
class Orchestrator:
    """One twin of the issue-work orchestrator: SELECT takes the update issue, UPDATE, after it, applies the release."""

    path: str
    worktree_command: str

    @property
    def where(self) -> str:
        return self.path

    @property
    def select_update_step(self) -> Section:
        """SELECT's update step: all of SELECT before its returned-work step."""
        return Section(
            path=self.path,
            label=f"{SELECT} before {RETURNED_WORK_FIRST}",
            cuts=(Cut(start=SELECT, end=H1_TO_H2_END_RE), Cut(start=SELECT, end=RETURNED_WORK_FIRST_RE)),
        )

    @property
    def update(self) -> Section:
        """The UPDATE section, which stands after SELECT."""
        return Section(
            path=self.path,
            label=f"{UPDATE} after {SELECT}",
            cuts=(Cut(start=SELECT), Cut(start=UPDATE, end=H1_TO_H2_END_RE)),
        )

    @property
    def update_item_6(self) -> Section:
        """UPDATE item 6, the check and the read before the merge or the enqueue."""
        return Section(
            path=self.path,
            label=f"{UPDATE} item 6",
            cuts=self.update.cuts + (Cut(start=ITEM_6_OPENING, end=NUMBERED_ITEM_END_RE),),
        )

    def asking_sites(self) -> tuple[Site, ...]:
        return (
            SentenceSite(section=self.select_update_step, named=(SKIPS_WAITING,)),
            SentenceSite(section=self.update, named=(NEVER_ASKS,)),
        )

    def select_sites(self) -> tuple[Site, ...]:
        return (
            SentenceSite(
                section=self.select_update_step,
                named=(SELECTION, OTHER_ISSUES_RANK, NOTHING_INTERRUPTED),
                together=(EXIT_0_SENTENCE,),
                absent=(APPLIES_NO_RELEASE,),
            ),
        )

    def update_sites(self) -> tuple[Site, ...]:
        return (
            SentenceSite(
                section=self.update,
                named=(
                    self.worktree_command,
                    SOURCE_URL_COMMAND,
                    CREDENTIAL_FREE_CLONE,
                    UPDATE_PROMPT_OF_TAG,
                    PIN,
                    REFS_BODY,
                    ONE_PASS,
                    UNDER_VERIFICATION,
                    NOT_THIS_CASE,
                ),
                together=(OWN_SESSION, RETAKE, STEP_2_RETURNED),
                ordered=((PUSH_TO_BRANCH, FAIL_COMMAND),),
            ),
        )

    def merge_sites(self) -> tuple[Site, ...]:
        return (
            SentenceSite(
                section=self.update_item_6,
                named=(EXIT_13_STOPS,),
                together=(OPENING_SENTENCE, OUTCOME_MERGE, OUTCOME_HELD, OUTCOME_GONE, OUTCOME_OTHER),
            ),
        )


ORCHESTRATORS = (
    Orchestrator(path=ORCHESTRATOR_CLAUDE, worktree_command=WORKTREE_COMMAND_CLAUDE),
    Orchestrator(path=ORCHESTRATOR_KIRO, worktree_command=WORKTREE_COMMAND_KIRO),
)


@pytest.mark.parametrize(argnames="orchestrator", argvalues=ORCHESTRATORS, ids=_ids(items=ORCHESTRATORS))
def test_update_run_asks_nothing(orchestrator: Orchestrator) -> None:
    gaps = _gaps(sites=orchestrator.asking_sites())
    assert not gaps, f"AC-1.4: {orchestrator.where} does not keep the operator out as D11 states:\n" + "\n".join(gaps)


@pytest.mark.parametrize(argnames="orchestrator", argvalues=ORCHESTRATORS, ids=_ids(items=ORCHESTRATORS))
def test_select_skips_needs_operator(orchestrator: Orchestrator) -> None:
    gaps = _gaps(sites=orchestrator.select_sites())
    assert not gaps, (
        f"AC-4.1, AC-5.4, UB-2, UB-6: {orchestrator.where} SELECT does not take the update issue as D11 states:\n"
        + "\n".join(gaps)
    )


@pytest.mark.parametrize(argnames="orchestrator", argvalues=ORCHESTRATORS, ids=_ids(items=ORCHESTRATORS))
def test_update_section_applies_the_release(orchestrator: Orchestrator) -> None:
    gaps = _gaps(sites=orchestrator.update_sites())
    assert not gaps, (
        f"AC-4.1 to AC-4.3, AC-4.7, AC-5.1, AC-5.2: {orchestrator.where} UPDATE does not apply the release as D11 "
        "states:\n" + "\n".join(gaps)
    )


@pytest.mark.parametrize(argnames="orchestrator", argvalues=ORCHESTRATORS, ids=_ids(items=ORCHESTRATORS))
def test_update_merges_only_after_hold_check_and_issue_read(orchestrator: Orchestrator) -> None:
    gaps = _gaps(sites=orchestrator.merge_sites())
    assert not gaps, (
        f"AC-4.4 to AC-4.6: {orchestrator.where} UPDATE item 6 does not gate the merge as D11 states:\n"
        + "\n".join(gaps)
    )


# --- AC-4.8, UB-1: prompts/update.txt names the update run's branch and keeps the run by hand ------------------------

UPDATE_TASK_CUT = Cut(start=TASK, end=H1_TO_H2_END_RE)
UPDATE_STEP_1 = Section(
    path=UPDATE_PROMPT,
    label="## Task step 1",
    cuts=(UPDATE_TASK_CUT, Cut(start=UPDATE_STEP_1_OPENING, end=UPDATE_STEP_END_RE)),
)
UPDATE_STEP_3 = Section(
    path=UPDATE_PROMPT,
    label="## Task step 3",
    cuts=(UPDATE_TASK_CUT, Cut(start=UPDATE_STEP_3_OPENING, end=UPDATE_STEP_END_RE)),
)
UPDATE_STEP_8 = Section(
    path=UPDATE_PROMPT,
    label="## Task step 8",
    cuts=(UPDATE_TASK_CUT, Cut(start=UPDATE_STEP_8_OPENING, end=UPDATE_STEP_END_RE)),
)
UPDATE_RUN_BRANCH = SentenceSite(section=UPDATE_STEP_3, together=(UPDATE_RUN_SENTENCE,))
HAND_RUN_SITES: tuple[Site, ...] = (
    SentenceSite(section=UPDATE_STEP_1, named=(STEP_1_PIN,)),
    SentenceSite(section=UPDATE_STEP_3, named=(DATE_BRANCH, BASED_ON_DEFAULT)),
    SentenceSite(section=UPDATE_STEP_8, named=(MERGE_ONLY_ON_0_OR_13,)),
)


def test_update_prompt_names_update_run_branch() -> None:
    gaps = _gaps(sites=(UPDATE_RUN_BRANCH,))
    assert not gaps, f"AC-4.8: {UPDATE_PROMPT} step 3 does not name the update run's branch:\n" + "\n".join(gaps)


@pytest.mark.parametrize(argnames="site", argvalues=HAND_RUN_SITES, ids=_ids(items=HAND_RUN_SITES))
def test_hand_run_keeps_date_branch(site: Site) -> None:
    gaps = _gaps(sites=(site,))
    assert not gaps, f"UB-1: {site.where} no longer states the run by hand:\n" + "\n".join(gaps)


# --- AC-4.9: /work-issue claims an update issue with `take` and applies it as UPDATE says -----------------------------

WORK_ISSUE_UPDATE_BULLET = BulletSite(
    section=Section(path=WORK_ISSUE, label="Step 1", cuts=(Cut(start=WORK_ISSUE_STEP_1, end=BOLD_PARAGRAPH_END_RE),)),
    together=(WORK_ISSUE_BULLET,),
)


def test_work_issue_takes_update_issue() -> None:
    gaps = _gaps(sites=(WORK_ISSUE_UPDATE_BULLET,))
    assert not gaps, f"AC-4.9: {WORK_ISSUE} Step 1 does not hand an update issue to UPDATE:\n" + "\n".join(gaps)


# --- AC-6.1, AC-6.2: the command's frontmatter, its mapping and the settings-PR drive --------------------------------

COMMAND_SITES: tuple[Site, ...] = (
    FrontmatterSite(section=Section(path=COMMAND_CLAUDE, label="frontmatter"), lines=FRONTMATTER_LINES),
    SentenceSite(
        section=Section(path=COMMAND_CLAUDE, label="whole file"),
        named=(*SCRIPT_VERBS, EMPTY_MEANS_STATUS),
        together=(MODE_AUTO_SENTENCE, SETTINGS_PR_SENTENCE),
    ),
)


@pytest.mark.parametrize(argnames="site", argvalues=COMMAND_SITES, ids=_ids(items=COMMAND_SITES))
def test_command_maps_every_subcommand(site: Site) -> None:
    gaps = _gaps(sites=(site,))
    assert not gaps, f"AC-6.1, AC-6.2: {site.where} does not map the subcommands as D12 states:\n" + "\n".join(gaps)


# --- AC-6.3: the Kiro prompt and the Kiro install texts --------------------------------------------------------------

KIRO_SITES: tuple[Site, ...] = (
    OpeningSite(
        section=Section(
            path=PROMPT_KIRO,
            label="opening paragraphs",
            cuts=(Cut(start=KIRO_PROMPT_HEADING, end=HORIZONTAL_RULE_RE),),
        ),
        named=KIRO_OPENING_PHRASES,
        first_line=KIRO_PROMPT_HEADING,
    ),
    SentenceSite(
        section=Section(path=PROMPT_KIRO, label="whole file"),
        named=(*SCRIPT_VERBS, EMPTY_MEANS_STATUS, NO_ARGUMENT_RUNS_STATUS),
        together=(MODE_AUTO_SENTENCE,),
    ),
    SentenceSite(
        section=Section(path=README_KIRO, label="first section", cuts=(Cut(end=H2_END_RE),)),
        together=(README_ARGUMENTS_SENTENCE,),
        absent=(README_STALE_ARGUMENTS,),
    ),
    LineSite(
        section=Section(path=README_KIRO, label=CONTENTS, cuts=(Cut(start=CONTENTS, end=H1_TO_H2_END_RE),)),
        together=(README_ROW,),
    ),
    SentenceSite(
        section=Section(path=README_KIRO, label=INSTALL, cuts=(Cut(start=INSTALL, end=H1_TO_H2_END_RE),)),
        named=(KIRO_COPY_LINE,),
    ),
    SentenceSite(
        section=Section(path=SETUP_KIRO, label="8A.5", cuts=(Cut(start=SETUP_KIRO_8A_5, end=H1_TO_H3_END_RE),)),
        named=(KIRO_COPY_LINE, KIRO_V3_INVOCATION, KIRO_AT_INVOCATION),
    ),
    SentenceSite(
        section=Section(path=SETUP_KIRO, label="9.4d", cuts=(Cut(start=SETUP_KIRO_9_4D, end=H1_TO_H4_END_RE),)),
        named=(HOOK_FILE, HOOK_NAME, HOOK_TRIGGER, HOOK_ACTION, HOOK_PROMPT),
    ),
    BulletSite(
        section=Section(
            path=SETUP_KIRO,
            label="appendix Reusable prompts (PART 8A.5)",
            cuts=(Cut(start=SETUP_KIRO_APPENDIX_PROMPTS, end=H1_TO_H3_END_RE),),
        ),
        together=(APPENDIX_BULLET,),
    ),
    SentenceSite(
        section=Section(
            path=SETUP_KIRO,
            label="report template, Reusable prompts",
            cuts=(Cut(start=SETUP_KIRO_REPORT_PROMPTS, end=TOP_LEVEL_BULLET_END_RE),),
        ),
        named=(PROMPT_NAME,),
    ),
)


@pytest.mark.parametrize(argnames="site", argvalues=KIRO_SITES, ids=_ids(items=KIRO_SITES))
def test_kiro_prompt_and_install_texts(site: Site) -> None:
    gaps = _gaps(sites=(site,))
    assert not gaps, f"AC-6.3: {site.where} does not name the Kiro prompt as D12 states:\n" + "\n".join(gaps)


# --- AC-6.4: setup-claude installs the command and names it ----------------------------------------------------------

SETUP_CLAUDE_SITES: tuple[Site, ...] = (
    SentenceSite(
        section=Section(
            path=SETUP_CLAUDE, label="Part 6.1", cuts=(Cut(start=SETUP_CLAUDE_PART_6_1, end=H2_TO_H3_END_RE),)
        ),
        named=(CLAUDE_COPY_LINE, COMMAND_INVOCATION),
    ),
    SentenceSite(
        section=Section(
            path=SETUP_CLAUDE, label="APPENDIX", cuts=(Cut(start=SETUP_CLAUDE_APPENDIX, end=H1_TO_H2_END_RE),)
        ),
        named=(COMMAND_INVOCATION,),
    ),
    SentenceSite(
        section=Section(
            path=SETUP_CLAUDE, label="Part 13.1", cuts=(Cut(start=SETUP_CLAUDE_PART_13_1, end=H2_TO_H3_END_RE),)
        ),
        named=(FOUR_ENTRY_POINTS, ALL_FIVE),
    ),
)


@pytest.mark.parametrize(argnames="site", argvalues=SETUP_CLAUDE_SITES, ids=_ids(items=SETUP_CLAUDE_SITES))
def test_setup_claude_installs_command(site: Site) -> None:
    gaps = _gaps(sites=(site,))
    assert not gaps, f"AC-6.4: {site.where} does not install the command as D12 states:\n" + "\n".join(gaps)


# --- AC-6.5: the call contract and the map name the verbs ------------------------------------------------------------

DOC_SITES: tuple[Site, ...] = (
    TableRowSite(
        section=Section(
            path=CONTRACT_DOC,
            label=f"{FILES}, the update steps' {STATE_HELD} row",
            cuts=(Cut(start=FILES, end=H1_TO_H2_END_RE),),
        ),
        first_cell=STATE_HELD,
        selected_by=(ISSUE_SCRIPT,),
        last_cell=(VERB_SKIP,),
    ),
    TableRowSite(
        section=Section(
            path=CONTRACT_DOC,
            label=f"{FILES}, the {STATE_IN_PROGRESS} row",
            cuts=(Cut(start=FILES, end=H1_TO_H2_END_RE),),
        ),
        first_cell=STATE_IN_PROGRESS,
        last_cell=(VERB_APPROVE,),
    ),
    SentenceSite(
        section=Section(path=CONTRACT_DOC, label=WRITERS, cuts=(Cut(start=WRITERS, end=H1_TO_H2_END_RE),)),
        together=(WRITERS_SENTENCE,),
    ),
    BulletSite(
        section=Section(path=LLM_MAP, label=LAYOUT, cuts=(Cut(start=LAYOUT, end=H1_TO_H2_END_RE),)),
        together=(MAP_BULLET,),
        absent=(THREE_LABELS,),
    ),
)


@pytest.mark.parametrize(argnames="site", argvalues=DOC_SITES, ids=_ids(items=DOC_SITES))
def test_docs_name_the_verbs(site: Site) -> None:
    gaps = _gaps(sites=(site,))
    assert not gaps, f"AC-6.5: {site.where} does not name the new verbs as D13 states:\n" + "\n".join(gaps)
