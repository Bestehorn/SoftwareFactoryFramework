"""The texts that bring a machine's main checkout forward to a landed framework release (issue #92).

AC-2.4, AC-2.5, AC-3.7 and AC-5.3, with the oracles of the design's Correctness Properties and the phrases its D2, D5
and D10 state:

- ``test_every_text_states_the_follow_precondition`` (AC-2.4): each section AC-2.4 lists states P1, "strictly behind"
  and "no path the fast-forward touches is modified, staged or untracked", and P2's "live and not parked"; every
  ``merge --ff-only`` in it reads ``merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/`` (D5), and
  every ``merge-base --is-ancestor HEAD`` and ``diff --quiet HEAD`` names a trunk under ``refs/remotes/`` (DL-009).
- ``test_no_text_keeps_the_clean_checkout_precondition`` (AC-2.4): none of those sections holds ``prints nothing``,
  ``no uncommitted changes``, ``clean, strictly-behind`` or ``clean and strictly behind``.
- ``test_both_orchestrators_compare_the_marker_with_diff_quiet`` (AC-2.5): each orchestrator's Remote Sync step 1b
  holds ``diff --quiet HEAD refs/remotes/<remote>/<main> -- <marker> <contract>`` with its host's two paths, and no
  ``<rev>:<path>`` argument naming a framework path.
- ``test_the_kiro_orchestrator_names_the_loop_gate`` (AC-2.4, design D9): the Kiro step 1b says that the loop gate
  enforces it once per release, and no longer says that Kiro has no Stop-time handshake.
- ``test_migration_md_says_a_contract_change_bumps_contract_version`` (AC-3.7): ``src/hooks/MIGRATION.md`` section 3
  holds the D2 sentence.
- ``test_update_step_9_closes_on_landing_and_each_machine_reports_its_lag`` (AC-5.3): step 9 of
  ``prompts/update.txt`` holds the D10 sentence, each of its two clauses as written.

A section is found by its heading: each cut runs from its start, which occurs exactly once in the text cut so far, to
the first match of its end after it, else to the end of that text, and a section with nothing after its start fails.
Phrases are matched on the section's plain text: whitespace runs, line breaks included, folded to one space, backticks
dropped, case ignored. The commands are matched in that plain text with their case. The old phrases are matched on the
folded text with its backticks kept, so a backticked ``nothing to migrate`` after ``prints`` is not ``prints
nothing``. A phrase that starts or ends with a word character matches only as a whole token.

Run: ``python scripts/run_tests.py test/test_framework_follow_texts.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
KEEP_GIT_CLEAN = "clients/claude/rules/keep-git-clean.md"
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
MIGRATION = "src/hooks/MIGRATION.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
UPDATE_PROMPT = "prompts/update.txt"

# The headings and opening words each section starts at.
SANCTIONED_MOVE = "**The one sanctioned move"
KIRO_KEEP_GIT_CLEAN = "### 8.29 "
REMOTE_SYNC_1B = "1b. Framework freshness."
MIGRATION_3 = "## 3. The mechanism"
MIGRATION_3B = "### 3b. "
PART_12_1 = "### Part 12.1 "
REVISION_NOTICE_BULLET = "- `REVISION_NOTICE.md` —"
FRESHNESS = "FRESHNESS"
PART_12_2B = "### Part 12.2b "
OTHER_MACHINES = "**Other machines**"
TASK = "## Task"
STEP_9 = "9. Bring THIS machine's main checkout forward"

# What ends a section: the next bullet, numbered item or heading of the same or a higher level.
BULLET_OR_HEADING_END_RE = re.compile(pattern=r"^(?:[ \t]*- |#{1,6} )", flags=re.MULTILINE)
H3_END_RE = re.compile(pattern=r"^### ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
BULLET_END_RE = re.compile(pattern=r"^[ \t]*- ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^(?:[ \t]*\d+\. |#{2,3} )", flags=re.MULTILINE)
REMOTE_SYNC_STEP_END_RE = re.compile(pattern=r"^(?:[ \t]{0,2}\d+[a-z]?\. |[ \t]*```)", flags=re.MULTILINE)
UPDATE_STEP_END_RE = re.compile(pattern=r"^(?:\d+[a-z]?\. |#{2,3} )", flags=re.MULTILINE)

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
BLANK = " "
EXCERPT_CHARACTERS = 90

# P1 and P2, in the words design D10 gives them.
STRICTLY_BEHIND = "strictly behind"
TOUCHED_PATHS_CLEAN = "no path the fast-forward touches is modified, staged or untracked"
LIVE_AND_NOT_PARKED = "live and not parked"
PRECONDITION_PHRASES = (STRICTLY_BEHIND, TOUCHED_PATHS_CLEAN, LIVE_AND_NOT_PARKED)

# The commands: D5's fast-forward, and the two checks that name the trunk by its full ref (DL-009, DL-012).
FAST_FORWARD = "merge --ff-only"
D5_FAST_FORWARD = "merge --ff-only --no-overwrite-ignore --no-autostash refs/remotes/"
ANCESTRY_CHECK = "merge-base --is-ancestor HEAD"
DIFF_CHECK = "diff --quiet HEAD"
TRUNK_PREFIX = "refs/remotes/"
TRUNK_GROUP = "trunk"
TRUNK_ARGUMENT = r"(?: (?P<trunk>\S+))?"
TRUNK_CHECK_RES = tuple(
    (command, re.compile(pattern=TOKEN_HEAD + re.escape(pattern=command) + TOKEN_TAIL + TRUNK_ARGUMENT))
    for command in (ANCESTRY_CHECK, DIFF_CHECK)
)

# The clean-checkout condition no text keeps (design D10).
OLD_PHRASES = ("prints nothing", "no uncommitted changes", "clean, strictly-behind", "clean and strictly behind")

# Remote Sync step 1b (AC-2.5): the comparison, each host's two paths, and the argument form it never uses.
DIFF_QUIET_FORM = "diff --quiet HEAD refs/remotes/<remote>/<main> -- <marker> <contract>"
DIFF_QUIET_RE = re.compile(pattern=TOKEN_HEAD + r"diff --quiet HEAD (?P<trunk>\S+) -- ")
CLAUDE_MARKER_PATHS = (".claude/FRAMEWORK_COMMIT", ".claude/hooks/CONTRACT_VERSION")
KIRO_MARKER_PATHS = (".kiro/FRAMEWORK_COMMIT", ".kiro/hooks-bin/CONTRACT_VERSION")
PATH_TRAILING_PUNCTUATION = ").,;:"
REV_PATH_RE = re.compile(pattern=r"[^\s:]+:\.(?:claude|kiro)/\S*")

# The Kiro step 1b: the loop-gate sentence of design D10 in, the sentence design D9 restates out.
LOOP_GATE_SENTENCE = "the loop gate enforces this once per release if you skip it"
NO_HANDSHAKE_SENTENCE = "Kiro has no Stop-time handshake"

# MIGRATION.md section 3: the sentence of design D2.
CONTRACT_CHANGE_SENTENCE = (
    "A release that changes the contract (state fields, gate vocabulary) bumps `CONTRACT_VERSION`, and its release "
    "notes say so: every machine then holds that release while another registered run there is live and not parked "
    "(§3b)."
)

# prompts/update.txt step 9: the sentence of design D10, in its two clauses.
UPDATE_ISSUE_CLOSES = "the update issue closes when its PR has landed"
EACH_MACHINE_FOLLOWS = "every other machine follows on its own and reports its own lag at session start"
STEP_9_CLAUSES = (UPDATE_ISSUE_CLOSES, EACH_MACHINE_FOLLOWS)


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding="utf-8").replace("\r\n", LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks: the form the phrases and the commands are matched in."""
    return _folded(text=text.replace(CODE_MARK, ""))


def _phrase_re(*, phrase: str, ignore_case: bool) -> re.Pattern[str]:
    """``phrase`` in plain form; at a word-character end it may not continue a longer word or hyphenated name."""
    plain = _plain(text=phrase)
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=plain[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=plain[-1]) else ""
    flags = re.IGNORECASE if ignore_case else 0
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=flags)


def _holds(*, text: str, phrase: str) -> bool:
    """Whether ``text`` holds ``phrase``, case ignored."""
    return _phrase_re(phrase=phrase, ignore_case=True).search(string=text) is not None


def _excerpt(*, text: str, at: int) -> str:
    return text[at : at + EXCERPT_CHARACTERS]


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


SANCTIONED_MOVE_CLAUDE = Section(
    path=KEEP_GIT_CLEAN,
    label="The one sanctioned move",
    cuts=(Cut(start=SANCTIONED_MOVE, end=BULLET_OR_HEADING_END_RE),),
)
SANCTIONED_MOVE_KIRO = Section(
    path=SETUP_KIRO,
    label="8.29 The one sanctioned move",
    cuts=(Cut(start=KIRO_KEEP_GIT_CLEAN, end=H3_END_RE), Cut(start=SANCTIONED_MOVE, end=BULLET_OR_HEADING_END_RE)),
)
REMOTE_SYNC_CLAUDE = Section(
    path=ORCHESTRATOR_CLAUDE,
    label="Remote Sync 1b",
    cuts=(Cut(start=REMOTE_SYNC_1B, end=REMOTE_SYNC_STEP_END_RE),),
)
REMOTE_SYNC_KIRO = Section(
    path=ORCHESTRATOR_KIRO,
    label="Remote Sync 1b",
    cuts=(Cut(start=REMOTE_SYNC_1B, end=REMOTE_SYNC_STEP_END_RE),),
)
MIGRATION_SECTION_3B = Section(
    path=MIGRATION,
    label="section 3b",
    cuts=(Cut(start=MIGRATION_3B, end=SUBSECTION_END_RE),),
)
PART_12_1_FRESHNESS = Section(
    path=SETUP_CLAUDE,
    label="Part 12.1 REVISION_NOTICE.md bullet FRESHNESS paragraph",
    cuts=(
        Cut(start=PART_12_1, end=H2_TO_H3_END_RE),
        Cut(start=REVISION_NOTICE_BULLET, end=BULLET_END_RE),
        Cut(start=FRESHNESS),
    ),
)
PART_12_2B_OTHER_MACHINES = Section(
    path=SETUP_CLAUDE,
    label="Part 12.2b item 4 Other machines",
    cuts=(Cut(start=PART_12_2B, end=H2_TO_H3_END_RE), Cut(start=OTHER_MACHINES, end=NUMBERED_ITEM_END_RE)),
)
UPDATE_STEP_9 = Section(
    path=UPDATE_PROMPT,
    label="step 9",
    cuts=(Cut(start=TASK, end=H2_TO_H3_END_RE), Cut(start=STEP_9, end=UPDATE_STEP_END_RE)),
)
MIGRATION_SECTION_3 = Section(
    path=MIGRATION,
    label="section 3",
    cuts=(Cut(start=MIGRATION_3, end=H1_TO_H3_END_RE),),
)

# The sections AC-2.4 lists.
FOLLOW_SECTIONS = (
    SANCTIONED_MOVE_CLAUDE,
    SANCTIONED_MOVE_KIRO,
    REMOTE_SYNC_CLAUDE,
    REMOTE_SYNC_KIRO,
    MIGRATION_SECTION_3B,
    PART_12_1_FRESHNESS,
    PART_12_2B_OTHER_MACHINES,
    UPDATE_STEP_9,
)
FOLLOW_SECTION_IDS = [section.where for section in FOLLOW_SECTIONS]

ORCHESTRATOR_ROWS = ((REMOTE_SYNC_CLAUDE, CLAUDE_MARKER_PATHS), (REMOTE_SYNC_KIRO, KIRO_MARKER_PATHS))
ORCHESTRATOR_IDS = [section.where for section, _ in ORCHESTRATOR_ROWS]


def _missing_phrases(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    return [f"does not say {phrase!r}" for phrase in phrases if not _holds(text=text, phrase=phrase)]


def _fast_forward_gaps(*, text: str) -> list[str]:
    """Each ``merge --ff-only`` of the plain ``text`` that is not D5's form."""
    return [
        f"a fast-forward not in the form {D5_FAST_FORWARD!r}: {_excerpt(text=text, at=match.start())!r}"
        for match in _phrase_re(phrase=FAST_FORWARD, ignore_case=False).finditer(string=text)
        if not text[match.start() :].startswith(D5_FAST_FORWARD)
    ]


def _trunk_gaps(*, text: str) -> list[str]:
    """Each ``merge-base --is-ancestor HEAD`` and ``diff --quiet HEAD`` of the plain ``text`` whose trunk is not a full
    ref under ``refs/remotes/``."""
    return [
        f"`{command}` names the trunk {match.group(TRUNK_GROUP)!r}, not one under {TRUNK_PREFIX!r}: "
        f"{_excerpt(text=text, at=match.start())!r}"
        for command, pattern in TRUNK_CHECK_RES
        for match in pattern.finditer(string=text)
        if not (match.group(TRUNK_GROUP) or "").startswith(TRUNK_PREFIX)
    ]


@dataclass(frozen=True)
class DiffForm:
    """One ``diff --quiet HEAD <trunk> -- <paths>`` of a text: its trunk and the tokens after its ``--``."""

    trunk: str
    paths: tuple[str, ...]


def _diff_quiet_forms(*, text: str, count: int) -> list[DiffForm]:
    """Each ``diff --quiet HEAD <trunk> --`` of the plain ``text``, with the ``count`` tokens that follow it."""
    forms = []
    for match in DIFF_QUIET_RE.finditer(string=text):
        tokens = text[match.end() :].split(maxsplit=count)[:count]
        paths = tuple(token.rstrip(PATH_TRAILING_PUNCTUATION) for token in tokens)
        forms.append(DiffForm(trunk=match.group(TRUNK_GROUP), paths=paths))
    return forms


@pytest.mark.parametrize(argnames="section", argvalues=FOLLOW_SECTIONS, ids=FOLLOW_SECTION_IDS)
def test_every_text_states_the_follow_precondition(section: Section) -> None:
    plain = _plain(text=section.found())
    gaps = (
        _missing_phrases(text=plain, phrases=PRECONDITION_PHRASES)
        + _fast_forward_gaps(text=plain)
        + _trunk_gaps(text=plain)
    )
    assert not gaps, f"AC-2.4: {section.where} does not state the follow precondition:\n" + "\n".join(gaps)


@pytest.mark.parametrize(argnames="section", argvalues=FOLLOW_SECTIONS, ids=FOLLOW_SECTION_IDS)
def test_no_text_keeps_the_clean_checkout_precondition(section: Section) -> None:
    folded = _folded(text=section.found())
    kept = [phrase for phrase in OLD_PHRASES if _holds(text=folded, phrase=phrase)]
    assert not kept, f"AC-2.4: {section.where} still states the clean-checkout precondition: {kept}"


@pytest.mark.parametrize(argnames=("section", "paths"), argvalues=ORCHESTRATOR_ROWS, ids=ORCHESTRATOR_IDS)
def test_both_orchestrators_compare_the_marker_with_diff_quiet(section: Section, paths: tuple[str, ...]) -> None:
    plain = _plain(text=section.found())
    forms = _diff_quiet_forms(text=plain, count=len(paths))
    gaps = []
    if not any(form.trunk.startswith(TRUNK_PREFIX) and sorted(form.paths) == sorted(paths) for form in forms):
        gaps.append(f"no `{DIFF_QUIET_FORM}` naming {paths}; its `{DIFF_CHECK} <trunk> --` forms: {forms}")
    gaps.extend(f"a `<rev>:<path>` argument: {hit!r}" for hit in REV_PATH_RE.findall(string=plain))
    assert not gaps, f"AC-2.5: {section.where} does not detect a release as D10 states:\n" + "\n".join(gaps)


def test_the_kiro_orchestrator_names_the_loop_gate() -> None:
    plain = _plain(text=REMOTE_SYNC_KIRO.found())
    gaps = _missing_phrases(text=plain, phrases=(LOOP_GATE_SENTENCE,))
    if _holds(text=plain, phrase=NO_HANDSHAKE_SENTENCE):
        gaps.append(f"still says {NO_HANDSHAKE_SENTENCE!r}")
    assert not gaps, f"AC-2.4: {REMOTE_SYNC_KIRO.where} does not name the loop gate:\n" + "\n".join(gaps)


def test_migration_md_says_a_contract_change_bumps_contract_version() -> None:
    plain = _plain(text=MIGRATION_SECTION_3.found())
    gaps = _missing_phrases(text=plain, phrases=(CONTRACT_CHANGE_SENTENCE,))
    assert not gaps, f"AC-3.7: {MIGRATION_SECTION_3.where} does not hold the D2 sentence:\n" + "\n".join(gaps)


def test_update_step_9_closes_on_landing_and_each_machine_reports_its_lag() -> None:
    plain = _plain(text=UPDATE_STEP_9.found())
    gaps = _missing_phrases(text=plain, phrases=STEP_9_CLAUSES)
    assert not gaps, f"AC-5.3: {UPDATE_STEP_9.where} does not hold the D10 sentence:\n" + "\n".join(gaps)
