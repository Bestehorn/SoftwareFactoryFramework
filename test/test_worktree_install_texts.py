"""The texts that name the no-commit worktree step, and the Kiro and end-to-end pins (issue #178, design D7, D8, D9, §
Testing Strategy "Text").

The step is ``python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<X>``, run in the no-commit
mode right after a flow's ``git worktree add``. One parametrized test per property, a row's id being ``<path>
<label>``:

- T1, P-1.1 (AC-1.1, AC-1.2, AC-1.3, AC-7.1, UB-1):
  ``test_the_step_comes_right_after_the_worktree_add``: in ``work-issue.md`` Step 3 and the orchestrator's ``##
  PREPARE`` step 2, the first ``python scripts/install_mode.py get``, then the first step command, lie after the ``git
  worktree add`` command and before the first mention of everything the passage names after that command today (Step
  3: the ``WORKTREE`` record bullet, ``git -C <worktree>``, the venv bullet, ``companion show``; step 2: "Resolve and
  record", the venv being step 3). ``test_the_step_is_the_no_commit_branch_only``: one sentence of each passage holds
  ``no-commit``, the step's command, "from the session's directory", "before any other command", "delegate" and
  "whether or not a companion is bound"; one holds ``committed``, ``not-installed`` and "no step".
  ``test_a_rework_worktree_is_cut_as_its_creation_passage_cuts_it``: the rework sentence of ``work-issue.md`` Step 8
  ("FRESH worktree cut from") says "as Step 3 cuts it", that of ``## MERGE_CLEANUP`` step 4 "as PREPARE step 2 cuts
  it".
- T2, P-4.2 (AC-4.2): ``test_a_failed_step_removes_the_worktree_and_escalates``: each creation passage names the
  failure path of either trigger ("get or the step exits non-zero"), no other command in the worktree, no delegate,
  the removal of the worktree and of its branch, one escalation as for a hard blocker quoting the standard error, and
  its site's escalation section.
- T3, P-7.1 (AC-7.1, UB-1): ``test_a_teardown_takes_the_carried_install_with_it``: one sentence of each teardown
  passage (``work-issue.md``'s close-out bullet and the first bullet of its escalation, ``## MERGE_CLEANUP`` step 2,
  ``close-session.md`` Step 6) names the ``no-commit mode`` and the ``carried install``, and ``## HAND_OFF`` step 4 says
  "worktree, with its carried install". ``test_a_teardown_keeps_todays_commands`` (a pin: green before and after this
  change's texts): each teardown passage still holds today's removal, and none names ``worktree-install``.
- T4, P-7.2 (AC-7.2): ``test_rule_8_no_longer_lists_the_worktree_install``: the one sentence of setup's Rule 8 that
  says "lacks capabilities" names ``#183`` and not ``#178`` (issue #172's design C6 removed ``#172`` from it).
  ``test_a_setup_worktree_paragraph_names_the_step``: one sentence of Part 13's paragraph "Per issue the orchestrator
  works in a git worktree" and one of Part 13.1b's item 3 each name the ``no-commit mode`` and the step's command.
- T5, P-8.2 (UB-4): ``test_the_claim_gate_sees_the_worktree_add_and_not_the_step``: in each creation passage,
  ``gate_claim.WORKTREE_ADD_RE`` matches every code span that opens with ``git worktree add`` and no code span that
  holds the step's command, and no code span holds both.
- T6, P-8.3 (UB-5): ``test_no_kiro_file_names_the_step`` (a pin): no file under ``clients/kiro/``, and not
  ``prompts/setup-kiro.txt``, holds ``worktree-install``.
- T7, P-5.1 (AC-5.1, AC-5.2): ``test_the_end_to_end_check_is_collected_with_its_rows`` (a pin):
  ``test/e2e_installer/e2e_worktree_install.py`` exists, defines the five rows of design § Testing Strategy "End to
  end", and matches a ``python_files`` pattern of ``test/e2e_installer/pytest.ini``; the existing pin of the
  ``installer-e2e`` job, ``test/test_framework_install_ci_job.py`` ``E2E_COMMAND``, is AC-5.2's command.

Sections are cut as ``test/test_companion_texts.py`` cuts them, its helpers copied here: each cut runs from its start,
which occurs exactly once in the text cut so far, to the first match of its end after it, else to the end of that
text, and a section with nothing after its start fails; a cut of the setup prompt skips an end inside a fenced block
that opens after its start. The texts are read and cut inside the test bodies, so every row is collected whatever the
texts say, and a missing file or section fails an assertion naming it before any phrase is read. Every phrase is
matched on the section's plain text: whitespace runs folded to one space, backticks dropped, case ignored; a phrase
that starts or ends with a word character matches only as a whole token. Where phrases must be stated together, one
sentence holds them all; a sentence never spans two paragraphs or two top-level bullets, and fenced blocks and table
lines are not prose.

Loading: ``src/hooks/gate_claim.py`` is loaded by path under a ``sys.modules`` name of this module's own, with
``src/hooks/`` first on ``sys.path`` for its ``import hooklib``; ``sys.path`` and the ``hooklib`` entry of
``sys.modules`` are restored after, as ``test/test_framework_root_agreement.py`` loads the dispatcher.
``test/test_framework_install_ci_job.py`` is loaded by path without a ``sys.modules`` entry.

Run: ``python scripts/run_tests.py test/test_worktree_install_texts.py``.
"""

from __future__ import annotations

import ast
import configparser
import fnmatch
import functools
import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ORCHESTRATOR = "clients/claude/agents/issue-work-orchestrator.md"
CLOSE_SESSION = "clients/claude/commands/close-session.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
KIRO_CLIENT = "clients/kiro"

# The modules and files read by path.
HOOKS_SOURCE = ROOT / "src" / "hooks"
GATE_PATH = HOOKS_SOURCE / "gate_claim.py"
GATE_MODULE = "worktree_install_texts_gate_claim"
LIBRARY_IMPORT_NAME = "hooklib"
NAME_WORKTREE_ADD_RE = "WORKTREE_ADD_RE"
E2E_DIRECTORY = ROOT / "test" / "e2e_installer"
E2E_CHECK = E2E_DIRECTORY / "e2e_worktree_install.py"
E2E_CONFIG = E2E_DIRECTORY / "pytest.ini"
CI_JOB_TEST = ROOT / "test" / "test_framework_install_ci_job.py"
CI_JOB_MODULE = "worktree_install_texts_ci_job"
NAME_E2E_COMMAND = "E2E_COMMAND"

# The criteria, as the failure messages name them.
AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_1_3 = "AC-1.3"
AC_4_2 = "AC-4.2"
AC_5_1 = "AC-5.1"
AC_5_2 = "AC-5.2"
AC_7_1 = "AC-7.1"
AC_7_2 = "AC-7.2"
UB_1 = "UB-1"
UB_4 = "UB-4"
UB_5 = "UB-5"

# The headings and opening words each section starts at.
STEP_3 = "**Step 3:"
STEP_8 = "**Step 8:"
CLOSE_OUT = "**Close out \N{EM DASH} every mode"
ESCALATION_HEADING = "**Escalation and the ambiguous-issue path**"
ESCALATION_FIRST_BULLET = "If X is too ambiguous"
PREPARE_HEADING = "## PREPARE"
PREPARE_STEP_2 = "2. Create the worktree"
MERGE_CLEANUP_HEADING = "## MERGE_CLEANUP"
MERGE_CLEANUP_STEP_2 = "2. Clean up per **keep-git-clean**"
MERGE_CLEANUP_STEP_4 = "4. **Post-merge CI on the trunk"
HAND_OFF_HEADING = "## HAND_OFF"
HAND_OFF_STEP_4 = "4. Clean up as MERGE_CLEANUP step 2"
CLOSE_SESSION_STEP_6 = "**Step 6 \N{EM DASH}"
RULE_8 = "### Rule 8:"
PART_13 = "## PART 13 \N{EM DASH}"
PART_13_1B = "### Part 13.1b"
PART_13_PARAGRAPH = "Per issue the orchestrator works in a git worktree"
ITEM_3 = "3. **Per-issue worktree for parallel work.**"

# What ends a section: the next part of the same or a higher level, the next bold step, top-level bullet, numbered item
# or paragraph.
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
STEP_4_END_RE = re.compile(pattern=r"^\*\*Step 4:", flags=re.MULTILINE)
BOLD_LINE_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
# A bullet of a step opens at most three columns in; its continuation lines are indented further.
STEP_BULLET_END_RE = re.compile(pattern=r"^[ \t]{0,3}- ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"^[ \t]*$", flags=re.MULTILINE)

# Fenced blocks and tables, which are not prose.
FENCE_LINE_RE = re.compile(pattern=r"^[ \t]*```[^\n]*$", flags=re.MULTILINE)
FENCED_BLOCK_RE = re.compile(
    pattern=r"^[ \t]*```[^\n]*\n(?P<body>.*?)^[ \t]*```[ \t]*$", flags=re.MULTILINE | re.DOTALL
)
TABLE_MARK = "|"

# A code span of a markdown text, as written between its backticks.
CODE_SPAN_RE = re.compile(pattern=r"`(?P<code>[^`]+)`")
CODE_GROUP = "code"

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=- )")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
PARAGRAPH_BREAK = "\n\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# D7: the commands of a creation passage, and the step's command as the flows state it.
WORKTREE_ADD_COMMAND = "git worktree add .claude/worktrees/issue-<X> -b issue-<X>-<slug> origin/<main>"
WORKTREE_ADD_OPENING = "git worktree add"
GET_COMMAND = "python scripts/install_mode.py get"
STEP_COMMAND = "python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<X>"
STEP_VERB = "install_mode.py worktree-install"
STEP_NAME = "worktree-install"
STEP_NAME_BYTES = STEP_NAME.encode(encoding=TEXT_ENCODING)
WORKTREE_REMOVE_COMMAND = "git worktree remove .claude/worktrees/issue-<X>"
BRANCH_DELETE_COMMAND = "git branch -D issue-<X>-<slug>"

# T1, P-1.1: what each creation passage names after its `git worktree add` today.
RECORD_BULLET = "Record the ABSOLUTE worktree path"
GIT_IN_THE_WORKTREE = "git -C <worktree>"
VENV_BULLET = "provision the worktree's OWN venv"
COMPANION_SHOW = "install_mode.py companion show"
RESOLVE_AND_RECORD = "Resolve and record"

# T1, P-1.1: the condition's two branches (AC-1.1, AC-1.2, UB-1).
NO_COMMIT_SENTENCE = (
    "no-commit",
    STEP_COMMAND,
    "from the session's directory",
    "before any other command",
    "delegate",
    "whether or not a companion is bound",
)
NO_STEP_SENTENCE = ("committed", "not-installed", "no step")

# T1, P-1.1: the rework worktree is cut as the creation passage cuts it.
FRESH_WORKTREE = "FRESH worktree cut from"
AS_STEP_3_CUTS_IT = "as Step 3 cuts it"
AS_PREPARE_CUTS_IT = "as PREPARE step 2 cuts it"

# T2, P-4.2: the failure path, for either trigger, and each site's escalation section.
FAILURE_PATH = (
    "get or the step exits non-zero",
    "run no other command in the worktree",
    "dispatch no delegate",
    WORKTREE_REMOVE_COMMAND,
    BRANCH_DELETE_COMMAND,
    "escalate once",
    "hard blocker",
    "quoting the standard error",
)
WORK_ISSUE_ESCALATION = "Escalation and the ambiguous-issue path"
ORCHESTRATOR_ESCALATION = "Escalation"

# T3, P-7.1: the carried-install clause, and what each teardown keeps (UB-1).
CARRIED_CLAUSE = ("no-commit mode", "carried install")
HAND_OFF_CLAUSE = ("worktree, with its carried install",)
REMOVE_THE_WORKTREE = "remove the worktree"
AS_MERGE_CLEANUP_STEP_2 = "as MERGE_CLEANUP step 2"
PLAIN_REMOVE = "git worktree remove"

# T4, P-7.2: Rule 8's sentence and the step named in the setup prompt's worktree paragraphs.
LACKS_CAPABILITIES = "lacks capabilities"
# #172's design C6 ends the list at the update of this install, the work session having shipped.
STILL_NOT_AVAILABLE = ("#183",)
WORKTREE_INSTALL_ISSUE = "#178"
# D8 writes `issue-<n>`; item 3's own text writes `issue-<X>`: either placeholder names the step.
STEP_COMMAND_ANY_ISSUE = "python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<"
NO_COMMIT_MODE = "no-commit mode"

# T7, P-5.1: the rows of design § Testing Strategy "End to end", its collection and the job's command (AC-5.2).
E2E_ROWS = (
    "test_the_step_places_a_clean_install",
    "test_the_windows_local_settings_file_is_the_worktrees",
    "test_selftest_passes_in_the_worktree",
    "test_the_worktree_dispatcher_blocks_a_bypass",
    "test_a_plain_remove_takes_the_install_and_leaves_the_main_one",
)
PYTEST_SECTION = "pytest"
PYTHON_FILES_OPTION = "python_files"
E2E_JOB_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts="


def _relative(*, path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{_relative(path=path)} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks: the form every phrase is matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _phrase_re(*, phrase: str) -> re.Pattern[str]:
    """``phrase`` in plain form, case ignored; at a word-character end it may not continue a longer word or name."""
    plain = _plain(text=phrase)
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=plain[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)


def _holds(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` holds ``phrase``, case ignored."""
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _first(*, text: str, phrase: str) -> int | None:
    """Where the plain ``text`` first holds ``phrase``; None where it does not."""
    match = _phrase_re(phrase=phrase).search(string=text)
    return None if match is None else match.start()


def _missing(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """The phrases the plain ``text`` does not hold."""
    return [phrase for phrase in phrases if not _holds(text=text, phrase=phrase)]


def _fenced_spans(*, text: str, begin: int) -> list[tuple[int, int]]:
    """The fenced blocks that open at or after ``begin``, each from its opening fence line to the end of its closing
    one; a block that is never closed runs to the end of the text."""
    spans = []
    opening = None
    for fence in FENCE_LINE_RE.finditer(string=text, pos=begin):
        if opening is None:
            opening = fence.start()
        else:
            spans.append((opening, fence.end()))
            opening = None
    if opening is not None:
        spans.append((opening, len(text)))
    return spans


def _prose(*, text: str) -> str:
    """``text`` with each fenced block replaced by a paragraph break and without its table lines."""
    unfenced = FENCED_BLOCK_RE.sub(repl=PARAGRAPH_BREAK, string=text)
    lines = [line for line in unfenced.split(sep=LINE_FEED) if not line.lstrip().startswith(TABLE_MARK)]
    return LINE_FEED.join(lines)


def _sentences(*, text: str) -> list[str]:
    """The non-empty sentences of ``text``, each in plain form."""
    return [_plain(text=sentence) for sentence in SENTENCE_END_RE.split(string=_folded(text=text)) if sentence]


def _units(*, text: str) -> list[str]:
    """The prose sentences of ``text``, a paragraph or a top-level bullet never sharing one, each in plain form."""
    return [
        sentence for block in BLOCK_BOUNDARY_RE.split(string=_prose(text=text)) for sentence in _sentences(text=block)
    ]


def _code_spans(*, text: str) -> list[str]:
    """The code spans of the markdown ``text``, each folded, in their order."""
    return [_folded(text=match.group(CODE_GROUP)) for match in CODE_SPAN_RE.finditer(string=text)]


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text.

    With ``outside_fences`` an ``end`` inside a fenced block that opens after ``start`` does not end the section, as
    ``test/test_companion_texts.py`` cuts the setup prompt; every cut of an agent or command text matches every
    ``end``.
    """

    start: str
    end: re.Pattern[str] | None = None
    outside_fences: bool = False

    def apply(self, *, text: str, where: str) -> str:
        count = text.count(self.start)
        assert count == 1, f"{where}: `{self.start}` occurs {count} times, expected exactly once"
        begin = text.index(self.start)
        return text[begin : self._stop(text=text, after=begin + len(self.start))]

    def _stop(self, *, text: str, after: int) -> int:
        if self.end is None:
            return len(text)
        fenced = _fenced_spans(text=text, begin=after) if self.outside_fences else []
        for match in self.end.finditer(string=text, pos=after):
            if not any(first <= match.start() < last for first, last in fenced):
                return match.start()
        return len(text)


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
        """The section as written; the file must exist and the section hold something after its start."""
        text = _read(path=ROOT / self.path)
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text

    def plain(self) -> str:
        """The section in plain form."""
        return _plain(text=self.found())


@dataclass(frozen=True)
class Row:
    """One section with the phrases it must hold: anywhere in it, or together in one sentence."""

    section: Section
    phrases: tuple[str, ...]
    label: str = ""

    @property
    def where(self) -> str:
        return f"{self.section.where}: {self.label}" if self.label else self.section.where

    def gaps(self) -> list[str]:
        """One line per phrase the section does not hold."""
        return [f"does not say {phrase!r}" for phrase in _missing(text=self.section.plain(), phrases=self.phrases)]

    def sentence_gaps(self) -> list[str]:
        """The gap line, empty when one prose sentence of the section holds every phrase."""
        lacking = [_missing(text=sentence, phrases=self.phrases) for sentence in _units(text=self.section.found())]
        if any(not missing for missing in lacking):
            return []
        closest = min(lacking, key=len, default=list(self.phrases))
        return [f"no sentence holds all of {self.phrases}; the closest lacks {closest}"]


@dataclass(frozen=True)
class Placement:
    """A creation passage: its ``git worktree add``, then ``get``, then the step, before everything in ``later``."""

    section: Section
    later: tuple[str, ...]

    @property
    def where(self) -> str:
        return self.section.where

    def gaps(self) -> list[str]:
        """One line per phrase the passage does not hold, else per phrase it first names out of its place."""
        plain = self.section.plain()
        order = (WORKTREE_ADD_COMMAND, GET_COMMAND, STEP_COMMAND)
        positions = {phrase: _first(text=plain, phrase=phrase) for phrase in order + self.later}
        missing = [f"does not say {phrase!r}" for phrase, position in positions.items() if position is None]
        if missing:
            return missing
        gaps = [
            f"first names {later!r} before {earlier!r}, expected after it"
            for earlier, later in zip(order, order[1:])
            if positions[later] <= positions[earlier]
        ]
        gaps += [
            f"first names {phrase!r} before the step's command, expected after it"
            for phrase in self.later
            if positions[phrase] <= positions[STEP_COMMAND]
        ]
        return gaps


# --- The sections -----------------------------------------------------------------------------------------------------

WORK_ISSUE_STEP_3 = Section(path=WORK_ISSUE, label="Step 3", cuts=(Cut(start=STEP_3, end=STEP_4_END_RE),))
STEP_8_CUT = Cut(start=STEP_8, end=BOLD_LINE_END_RE)
WORK_ISSUE_STEP_8 = Section(path=WORK_ISSUE, label="Step 8", cuts=(STEP_8_CUT,))
WORK_ISSUE_CLOSE_OUT = Section(
    path=WORK_ISSUE, label="Step 8 close-out", cuts=(STEP_8_CUT, Cut(start=CLOSE_OUT, end=STEP_BULLET_END_RE))
)
WORK_ISSUE_ESCALATION_BULLET = Section(
    path=WORK_ISSUE,
    label="escalation, first bullet",
    cuts=(
        Cut(start=ESCALATION_HEADING, end=BOLD_LINE_END_RE),
        Cut(start=ESCALATION_FIRST_BULLET, end=STEP_BULLET_END_RE),
    ),
)
ORCHESTRATOR_PREPARE_STEP_2 = Section(
    path=ORCHESTRATOR,
    label="PREPARE step 2",
    cuts=(Cut(start=PREPARE_HEADING, end=H1_TO_H2_END_RE), Cut(start=PREPARE_STEP_2, end=NUMBERED_ITEM_END_RE)),
)
MERGE_CLEANUP_CUT = Cut(start=MERGE_CLEANUP_HEADING, end=H1_TO_H2_END_RE)
ORCHESTRATOR_MERGE_CLEANUP_STEP_2 = Section(
    path=ORCHESTRATOR,
    label="MERGE_CLEANUP step 2",
    cuts=(MERGE_CLEANUP_CUT, Cut(start=MERGE_CLEANUP_STEP_2, end=NUMBERED_ITEM_END_RE)),
)
ORCHESTRATOR_MERGE_CLEANUP_STEP_4 = Section(
    path=ORCHESTRATOR,
    label="MERGE_CLEANUP step 4",
    cuts=(MERGE_CLEANUP_CUT, Cut(start=MERGE_CLEANUP_STEP_4, end=NUMBERED_ITEM_END_RE)),
)
ORCHESTRATOR_HAND_OFF_STEP_4 = Section(
    path=ORCHESTRATOR,
    label="HAND_OFF step 4",
    cuts=(Cut(start=HAND_OFF_HEADING, end=H1_TO_H2_END_RE), Cut(start=HAND_OFF_STEP_4, end=NUMBERED_ITEM_END_RE)),
)
CLOSE_SESSION_STEP_6_SECTION = Section(
    path=CLOSE_SESSION, label="Step 6", cuts=(Cut(start=CLOSE_SESSION_STEP_6, end=BOLD_LINE_END_RE),)
)
RULE_8_SECTION = Section(
    path=SETUP_CLAUDE, label="Rule 8", cuts=(Cut(start=RULE_8, end=SUBSECTION_END_RE, outside_fences=True),)
)
PART_13_CUT = Cut(start=PART_13, end=H1_TO_H2_END_RE, outside_fences=True)
PART_13_PARAGRAPH_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 13 worktree paragraph",
    cuts=(PART_13_CUT, Cut(start=PART_13_PARAGRAPH, end=PARAGRAPH_END_RE)),
)
ITEM_3_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 13.1b item 3",
    cuts=(
        PART_13_CUT,
        Cut(start=PART_13_1B, end=H1_TO_H3_END_RE, outside_fences=True),
        Cut(start=ITEM_3, end=NUMBERED_ITEM_END_RE),
    ),
)
CREATION_PASSAGES = (WORK_ISSUE_STEP_3, ORCHESTRATOR_PREPARE_STEP_2)


# --- T1, P-1.1: the step comes right after the worktree add, in the no-commit mode only -------------------------------

PLACEMENTS = (
    Placement(section=WORK_ISSUE_STEP_3, later=(RECORD_BULLET, GIT_IN_THE_WORKTREE, VENV_BULLET, COMPANION_SHOW)),
    Placement(section=ORCHESTRATOR_PREPARE_STEP_2, later=(RESOLVE_AND_RECORD,)),
)


@pytest.mark.parametrize(argnames="placement", argvalues=PLACEMENTS, ids=[row.where for row in PLACEMENTS])
def test_the_step_comes_right_after_the_worktree_add(placement: Placement) -> None:
    gaps = placement.gaps()
    assert not gaps, (
        f"{AC_1_1}, {AC_1_3}, {AC_7_1}: {placement.where} does not run the step's command {STEP_COMMAND!r} right "
        f"after its `git worktree add` and its `get`, before everything it names after them:\n" + LINE_FEED.join(gaps)
    )


CONDITION_ROWS = (
    Row(section=WORK_ISSUE_STEP_3, phrases=NO_COMMIT_SENTENCE, label="no-commit runs the step"),
    Row(section=WORK_ISSUE_STEP_3, phrases=NO_STEP_SENTENCE, label="committed or not-installed runs none"),
    Row(section=ORCHESTRATOR_PREPARE_STEP_2, phrases=NO_COMMIT_SENTENCE, label="no-commit runs the step"),
    Row(section=ORCHESTRATOR_PREPARE_STEP_2, phrases=NO_STEP_SENTENCE, label="committed or not-installed runs none"),
)


@pytest.mark.parametrize(argnames="row", argvalues=CONDITION_ROWS, ids=[row.where for row in CONDITION_ROWS])
def test_the_step_is_the_no_commit_branch_only(row: Row) -> None:
    gaps = row.sentence_gaps()
    assert not gaps, (
        f"{AC_1_1}, {AC_1_2}, {UB_1}: {row.where} does not state the step's condition as D7 states it:\n"
        + LINE_FEED.join(gaps)
    )


REWORK_ROWS = (
    Row(section=WORK_ISSUE_STEP_8, phrases=(FRESH_WORKTREE, AS_STEP_3_CUTS_IT)),
    Row(section=ORCHESTRATOR_MERGE_CLEANUP_STEP_4, phrases=(FRESH_WORKTREE, AS_PREPARE_CUTS_IT)),
)


@pytest.mark.parametrize(argnames="row", argvalues=REWORK_ROWS, ids=[row.where for row in REWORK_ROWS])
def test_a_rework_worktree_is_cut_as_its_creation_passage_cuts_it(row: Row) -> None:
    gaps = row.sentence_gaps()
    assert not gaps, (
        f"{AC_1_1}: the rework worktree of {row.where} is not cut as its creation passage cuts it:\n"
        + LINE_FEED.join(gaps)
    )


# --- T2, P-4.2: a failed step or `get` stops the worktree -------------------------------------------------------------

FAILURE_ROWS = (
    Row(section=WORK_ISSUE_STEP_3, phrases=FAILURE_PATH + (WORK_ISSUE_ESCALATION,)),
    Row(section=ORCHESTRATOR_PREPARE_STEP_2, phrases=FAILURE_PATH + (ORCHESTRATOR_ESCALATION,)),
)


@pytest.mark.parametrize(argnames="row", argvalues=FAILURE_ROWS, ids=[row.where for row in FAILURE_ROWS])
def test_a_failed_step_removes_the_worktree_and_escalates(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_4_2}: {row.where} does not name D7's failure path:\n" + LINE_FEED.join(gaps)


# --- T3, P-7.1: every teardown takes the carried install with it, with today's commands -------------------------------

CLAUSE_ROWS = (
    Row(section=WORK_ISSUE_CLOSE_OUT, phrases=CARRIED_CLAUSE),
    Row(section=WORK_ISSUE_ESCALATION_BULLET, phrases=CARRIED_CLAUSE),
    Row(section=ORCHESTRATOR_MERGE_CLEANUP_STEP_2, phrases=CARRIED_CLAUSE),
    Row(section=ORCHESTRATOR_HAND_OFF_STEP_4, phrases=HAND_OFF_CLAUSE),
    Row(section=CLOSE_SESSION_STEP_6_SECTION, phrases=CARRIED_CLAUSE),
)


@pytest.mark.parametrize(argnames="row", argvalues=CLAUSE_ROWS, ids=[row.where for row in CLAUSE_ROWS])
def test_a_teardown_takes_the_carried_install_with_it(row: Row) -> None:
    gaps = row.sentence_gaps()
    assert not gaps, (
        f"{AC_7_1}: {row.where} does not state that the removal takes the carried install with it:\n"
        + LINE_FEED.join(gaps)
    )


KEPT_ROWS = (
    Row(section=WORK_ISSUE_CLOSE_OUT, phrases=(WORKTREE_REMOVE_COMMAND, BRANCH_DELETE_COMMAND)),
    Row(section=WORK_ISSUE_ESCALATION_BULLET, phrases=(REMOVE_THE_WORKTREE,)),
    Row(section=ORCHESTRATOR_MERGE_CLEANUP_STEP_2, phrases=(WORKTREE_REMOVE_COMMAND, BRANCH_DELETE_COMMAND)),
    Row(section=ORCHESTRATOR_HAND_OFF_STEP_4, phrases=(AS_MERGE_CLEANUP_STEP_2,)),
    Row(section=CLOSE_SESSION_STEP_6_SECTION, phrases=(PLAIN_REMOVE,)),
)


@pytest.mark.parametrize(argnames="row", argvalues=KEPT_ROWS, ids=[row.where for row in KEPT_ROWS])
def test_a_teardown_keeps_todays_commands(row: Row) -> None:
    """A pin: green before and after this change's texts."""
    gaps = row.gaps()
    if _holds(text=row.section.plain(), phrase=STEP_NAME):
        gaps.append(f"names {STEP_NAME!r}; a teardown runs no step")
    assert not gaps, f"{AC_7_1}, {UB_1}: {row.where} does not keep today's teardown:\n" + LINE_FEED.join(gaps)


# --- T4, P-7.2: the setup prompt names the step -----------------------------------------------------------------------


def test_rule_8_no_longer_lists_the_worktree_install() -> None:
    sentences = [
        sentence for sentence in _units(text=RULE_8_SECTION.found()) if _holds(text=sentence, phrase=LACKS_CAPABILITIES)
    ]
    assert len(sentences) == 1, (
        f"{AC_7_2}: {len(sentences)} sentences of {RULE_8_SECTION.where} say {LACKS_CAPABILITIES!r}, expected one"
    )
    gaps = [f"does not name {issue!r}" for issue in _missing(text=sentences[0], phrases=STILL_NOT_AVAILABLE)]
    if _holds(text=sentences[0], phrase=WORKTREE_INSTALL_ISSUE):
        gaps.append(f"still lists {WORKTREE_INSTALL_ISSUE!r}, the per-issue worktree's install, as not yet available")
    assert not gaps, f"{AC_7_2}: {RULE_8_SECTION.where}: {sentences[0]!r}\n" + LINE_FEED.join(gaps)


SETUP_ROWS = (
    Row(section=PART_13_PARAGRAPH_SECTION, phrases=(NO_COMMIT_MODE, STEP_COMMAND_ANY_ISSUE)),
    Row(section=ITEM_3_SECTION, phrases=(NO_COMMIT_MODE, STEP_COMMAND_ANY_ISSUE)),
)


@pytest.mark.parametrize(argnames="row", argvalues=SETUP_ROWS, ids=[row.where for row in SETUP_ROWS])
def test_a_setup_worktree_paragraph_names_the_step(row: Row) -> None:
    gaps = row.sentence_gaps()
    assert not gaps, f"{AC_7_2}: {row.where} does not name the step for the no-commit mode:\n" + LINE_FEED.join(gaps)


# --- T5, P-8.2: the claim gate still sees the worktree add, and not the step ------------------------------------------


def _load_by_path(*, path: Path, name: str, register: bool) -> ModuleType:
    """The module at ``path`` loaded afresh as ``name``; registered in ``sys.modules`` before it runs when asked."""
    assert path.is_file(), f"{_relative(path=path)} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{_relative(path=path)} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    if register:
        sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


@functools.lru_cache(maxsize=1)
def _worktree_add_pattern() -> re.Pattern[str]:
    """``gate_claim.WORKTREE_ADD_RE`` from ``src/hooks/gate_claim.py``, loaded by path with ``src/hooks/`` first on
    ``sys.path`` for its ``import hooklib``; ``sys.path`` and the ``hooklib`` entry of ``sys.modules`` are restored
    after, so a library another test imported is neither used here nor replaced."""
    saved_path = list(sys.path)
    saved_library = sys.modules.pop(LIBRARY_IMPORT_NAME, None)
    sys.path.insert(0, str(HOOKS_SOURCE))
    try:
        gate = _load_by_path(path=GATE_PATH, name=GATE_MODULE, register=True)
    finally:
        for name in (LIBRARY_IMPORT_NAME, GATE_MODULE):
            sys.modules.pop(name, None)
        if saved_library is not None:
            sys.modules[LIBRARY_IMPORT_NAME] = saved_library
        sys.path[:] = saved_path
    assert hasattr(gate, NAME_WORKTREE_ADD_RE), f"gate_claim defines no {NAME_WORKTREE_ADD_RE}"
    pattern = getattr(gate, NAME_WORKTREE_ADD_RE)
    assert isinstance(pattern, re.Pattern), f"gate_claim.{NAME_WORKTREE_ADD_RE} is no compiled pattern: {pattern!r}"
    return pattern


@pytest.mark.parametrize(
    argnames="section", argvalues=CREATION_PASSAGES, ids=[section.where for section in CREATION_PASSAGES]
)
def test_the_claim_gate_sees_the_worktree_add_and_not_the_step(section: Section) -> None:
    pattern = _worktree_add_pattern()
    spans = _code_spans(text=section.found())
    adds = [span for span in spans if span.startswith(WORKTREE_ADD_OPENING)]
    steps = [span for span in spans if STEP_VERB in span]
    gaps = []
    if not adds:
        gaps.append(f"names no command that opens with {WORKTREE_ADD_OPENING!r}")
    gaps += [f"the gate's pattern does not match {span!r}" for span in adds if pattern.search(string=span) is None]
    gaps += [f"{span!r} runs the step inside the worktree add's command" for span in adds if STEP_VERB in span]
    if not steps:
        gaps.append(f"names no step command (a code span holding {STEP_VERB!r})")
    gaps += [f"the gate's pattern matches the step's command {span!r}" for span in steps if pattern.search(string=span)]
    assert not gaps, (
        f"{UB_4}: gate_claim.{NAME_WORKTREE_ADD_RE} ({pattern.pattern!r}) on the commands of {section.where}:\n"
        + LINE_FEED.join(gaps)
    )


# --- T6, P-8.3: Kiro is unaffected ------------------------------------------------------------------------------------


def test_no_kiro_file_names_the_step() -> None:
    """A pin: green before and after this change's texts."""
    kiro = ROOT / KIRO_CLIENT
    assert kiro.is_dir(), f"{KIRO_CLIENT} does not exist"
    files = sorted(path for path in kiro.rglob(pattern="*") if path.is_file())
    assert files, f"{KIRO_CLIENT} holds no file"
    setup_kiro = ROOT / SETUP_KIRO
    assert setup_kiro.is_file(), f"{SETUP_KIRO} does not exist"
    naming = [_relative(path=path) for path in (*files, setup_kiro) if STEP_NAME_BYTES in path.read_bytes()]
    assert not naming, f"{UB_5}: Kiro's files name {STEP_NAME!r}, which is Claude Code's only:\n" + LINE_FEED.join(
        naming
    )


# --- T7, P-5.1: the end-to-end check is collected with its rows and run by the unchanged job --------------------------


def test_the_end_to_end_check_is_collected_with_its_rows() -> None:
    """A pin: the check exists since task 1.2, and the job's command is pinned by its own suite."""
    tree = ast.parse(source=_read(path=E2E_CHECK))
    defined = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    gaps = [f"{_relative(path=E2E_CHECK)} defines no row {name}" for name in E2E_ROWS if name not in defined]
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(string=_read(path=E2E_CONFIG))
    patterns = parser.get(section=PYTEST_SECTION, option=PYTHON_FILES_OPTION, fallback="").split()
    if not any(fnmatch.fnmatch(name=E2E_CHECK.name, pat=pattern) for pattern in patterns):
        gaps.append(f"{_relative(path=E2E_CONFIG)} {PYTHON_FILES_OPTION} {patterns} does not collect {E2E_CHECK.name}")
    ci_job = _load_by_path(path=CI_JOB_TEST, name=CI_JOB_MODULE, register=False)
    assert hasattr(ci_job, NAME_E2E_COMMAND), f"{_relative(path=CI_JOB_TEST)} defines no {NAME_E2E_COMMAND}"
    pinned = getattr(ci_job, NAME_E2E_COMMAND)
    if pinned != E2E_JOB_COMMAND:
        gaps.append(f"{_relative(path=CI_JOB_TEST)} pins {pinned!r}, not AC-5.2's {E2E_JOB_COMMAND!r}")
    assert not gaps, f"{AC_5_1}, {AC_5_2}: the end-to-end check is not collected as designed:\n" + LINE_FEED.join(gaps)
