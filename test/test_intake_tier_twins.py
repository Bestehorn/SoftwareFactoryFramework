"""Both intake twins suggest a tier S, M or L and report it in a ``Tier`` row (issue #184, AC-4).

The Claude twin is ``clients/claude/agents/issue-intake-agent.md``, read as text; the Kiro twin is the ``prompt``
member of ``clients/kiro/agents/issue-intake-agent.json``, parsed from the JSON. A section runs from its level-1
heading (a line opening with ``# ``) to the next level-1 heading outside a fenced block, or to the end, so the
drafting template's ``# <Concise title ...>`` line, inside its fence, ends nothing.

- ``test_one_tier_suggestion_section`` (AC-1): the line ``# Tier Suggestion`` occurs once, and its section names the
  twin's proportionality path (``proportionality.md``, ``.kiro/steering/proportionality.md``), ``S —``, ``M —``,
  ``L —`` and ``SMALLER tier``.
- ``test_no_scope_indicator`` (AC-1): the text names no ``SCOPE_*`` value, no ``Suggested Scope`` and no
  ``scope indicator`` (case ignored, whitespace runs folded), and the word ``tier`` stands in each of its
  ``# Mission Statement``, ``# Evidence Requirements`` and ``# Operating Principles`` sections.
- ``test_tier_line_follows_filing_rationale`` (AC-2, Kiro only; the Claude template is
  ``clients/claude/docs/issue-draft-template.md``, which UB-3 leaves alone): in the ``# Drafting Phase`` section's
  first fenced block the line after the ``Filing-rationale:`` line opens with ``Tier: S | M | L — ``, the block holds
  no ``## Suggested Scope``, and a bullet line of the validation checklist after the block names ``Tier:``.
- ``test_completion_block_rows`` (AC-3): in the ``# Completion Block`` section, the labels of the specimen table's
  rows and the labels of the legend after it each equal Outcome, Issue, Gate, Tier, Provenance, Evidence, Ledger,
  State, in that order. A legend label is the first word of a line indented exactly six spaces and followed by two
  or more spaces; a deeper-indented line continues the entry above it.
- ``test_kiro_descriptor_keeps_its_encoding`` (UB-1, Kiro only): the raw descriptor decodes as UTF-8 and holds no
  ``\\u`` escape, so its non-ASCII characters stay written as themselves.

Run: ``python scripts/run_tests.py test/test_intake_tier_twins.py``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

CLAUDE_INTAKE = "clients/claude/agents/issue-intake-agent.md"
KIRO_INTAKE = "clients/kiro/agents/issue-intake-agent.json"
CLAUDE_PROPORTIONALITY = "proportionality.md"
KIRO_PROPORTIONALITY = ".kiro/steering/proportionality.md"

# A Kiro agent descriptor carries its instructions as one JSON string.
FIELD_PROMPT = "prompt"

UTF_8 = "utf-8"
CRLF = "\r\n"
LF = "\n"
EM_DASH = "—"
FENCE = "```"
LEVEL_ONE_PREFIX = "# "
BULLET_PREFIX = "- "

TIER_HEADING = "# Tier Suggestion"
MISSION_HEADING = "# Mission Statement"
EVIDENCE_HEADING = "# Evidence Requirements"
PRINCIPLES_HEADING = "# Operating Principles"
DRAFTING_HEADING = "# Drafting Phase"
COMPLETION_HEADING = "# Completion Block"

# AC-1: what the tier section states besides the twin's proportionality path.
TIER_SECTION_PHRASES = (f"S {EM_DASH}", f"M {EM_DASH}", f"L {EM_DASH}", "SMALLER tier")
# AC-1: what neither twin may name anywhere, and the sections that name the tier where Kiro named the scope indicator.
FORBIDDEN_RES: tuple[re.Pattern[str], ...] = (
    re.compile(pattern=r"SCOPE_[A-Z]"),
    re.compile(pattern=r"Suggested Scope", flags=re.IGNORECASE),
    re.compile(pattern=r"scope indicator", flags=re.IGNORECASE),
)
TIER_WORD_RE = re.compile(pattern=r"\btier\b", flags=re.IGNORECASE)
TIER_WORD_HEADINGS = (MISSION_HEADING, EVIDENCE_HEADING, PRINCIPLES_HEADING)

# AC-2: the drafting template's tier line, the line it follows, and the section it replaces.
FILING_RATIONALE_PREFIX = "Filing-rationale:"
TIER_LINE_PREFIX = f"Tier: S | M | L {EM_DASH} "
SUGGESTED_SCOPE_HEADING = "## Suggested Scope"
TIER_FIELD = "Tier:"

# AC-3: the Completion Block's rows, its table syntax, and what makes a legend line a label.
EXPECTED_ROWS = ("Outcome", "Issue", "Gate", "Tier", "Provenance", "Evidence", "Ledger", "State")
TABLE_ROW_PREFIX = "| "
TABLE_HEADER = "| Field | Value |"
TABLE_SEPARATOR = "|---|---|"
CELL_SEPARATOR = "|"
LEGEND_LABEL_RE = re.compile(pattern=r"^ {6}(\S+) {2,}")
SPECIMEN_TABLE = "specimen table"
LEGEND = "legend"

# UB-1: a JSON unicode escape, the two bytes backslash and `u`.
UNICODE_ESCAPE_RE = re.compile(pattern=rb"\\u")

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
# Characters of folded text shown on each side of a phrase that is still there.
CONTEXT_CHARS = 60


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT)} does not exist"
    return path.read_text(encoding=UTF_8).replace(CRLF, LF)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    """``phrase`` as a token: a word character at either end may not continue a longer word or hyphenated name."""
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=phrase[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=phrase[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=phrase) + tail)


def _is_fence(line: str) -> bool:
    return line.lstrip().startswith(FENCE)


def _level_one_headings(lines: list[str]) -> list[int]:
    """The indices of the lines that open a level-1 heading outside a fenced block."""
    positions: list[int] = []
    fenced = False
    for index, line in enumerate(lines):
        if _is_fence(line=line):
            fenced = not fenced
        elif not fenced and line.startswith(LEVEL_ONE_PREFIX):
            positions.append(index)
    return positions


def _opens(line: str, heading: str) -> bool:
    """Whether ``line`` is the heading ``heading``, alone or followed by a space and more words."""
    return line == heading or line.startswith(f"{heading} ")


def _section(lines: list[str], heading: str, where: str) -> list[str]:
    """The lines of the one level-1 section ``heading`` opens, its heading first, to the next level-1 heading."""
    headings = _level_one_headings(lines=lines)
    opening = [index for index in headings if _opens(line=lines[index], heading=heading)]
    assert len(opening) == 1, f"{where}: {len(opening)} level-1 headings open with {heading!r}, not exactly one"
    later = [index for index in headings if index > opening[0]]
    return lines[opening[0] : later[0] if later else len(lines)]


def _first_fenced_block(lines: list[str], where: str) -> tuple[list[str], list[str]]:
    """The lines inside the first fenced block of ``lines``, and the lines after its closing fence."""
    fences = [index for index, line in enumerate(lines) if _is_fence(line=line)]
    assert len(fences) >= 2, f"{where}: {len(fences)} fence lines, so no closed fenced block"
    return lines[fences[0] + 1 : fences[1]], lines[fences[1] + 1 :]


@dataclass(frozen=True)
class IntakeTwin:
    """One intake twin: its file, its test id, and the proportionality path its tier section cites."""

    path: str
    label: str
    proportionality_path: str

    def where(self) -> str:
        return f"{self.path} ({self.label})"

    def text(self) -> str:
        """The twin's instructions, CRLF folded to LF."""
        return _read(path=ROOT / self.path)

    def lines(self) -> list[str]:
        return self.text().split(sep=LF)

    def section(self, heading: str) -> list[str]:
        return _section(lines=self.lines(), heading=heading, where=self.where())


@dataclass(frozen=True)
class KiroIntakeTwin(IntakeTwin):
    """The Kiro twin: its instructions are the descriptor's ``prompt`` member, parsed from the JSON."""

    def text(self) -> str:
        descriptor = json.loads(s=_read(path=ROOT / self.path))
        assert isinstance(descriptor, dict), f"{self.path} is not a JSON object"
        assert FIELD_PROMPT in descriptor, f"{self.path} has no `{FIELD_PROMPT}` member"
        prompt = descriptor[FIELD_PROMPT]
        assert isinstance(prompt, str), f"{self.path}: `{FIELD_PROMPT}` is not a string"
        return prompt.replace(CRLF, LF)


CLAUDE_TWIN = IntakeTwin(path=CLAUDE_INTAKE, label="claude", proportionality_path=CLAUDE_PROPORTIONALITY)
KIRO_TWIN = KiroIntakeTwin(path=KIRO_INTAKE, label="kiro", proportionality_path=KIRO_PROPORTIONALITY)
TWINS: tuple[IntakeTwin, ...] = (CLAUDE_TWIN, KIRO_TWIN)


def _twin_ids(twins: tuple[IntakeTwin, ...]) -> list[str]:
    return [twin.label for twin in twins]


TWIN_IDS = _twin_ids(twins=TWINS)


@pytest.mark.parametrize(argnames="twin", argvalues=TWINS, ids=TWIN_IDS)
def test_one_tier_suggestion_section(twin: IntakeTwin) -> None:
    occurrences = twin.lines().count(TIER_HEADING)
    assert occurrences == 1, f"{twin.where()}: the line {TIER_HEADING!r} occurs {occurrences} times, not once"
    section = LF.join(twin.section(heading=TIER_HEADING))
    phrases = (twin.proportionality_path, *TIER_SECTION_PHRASES)
    missing = [phrase for phrase in phrases if _phrase_re(phrase=phrase).search(string=section) is None]
    assert not missing, f"{twin.where()}: the {TIER_HEADING!r} section does not name {missing}"


def _forbidden_hits(text: str) -> list[str]:
    """Each match of a forbidden phrase in ``text``, whitespace folded, with the folded text around it."""
    folded = WHITESPACE_RE.sub(repl=" ", string=text)
    return [
        f"{pattern.pattern!r} at ...{folded[max(0, match.start() - CONTEXT_CHARS) : match.end() + CONTEXT_CHARS]}..."
        for pattern in FORBIDDEN_RES
        for match in pattern.finditer(string=folded)
    ]


@pytest.mark.parametrize(argnames="twin", argvalues=TWINS, ids=TWIN_IDS)
def test_no_scope_indicator(twin: IntakeTwin) -> None:
    untiered = [
        heading
        for heading in TIER_WORD_HEADINGS
        if TIER_WORD_RE.search(string=LF.join(twin.section(heading=heading))) is None
    ]
    gaps = _forbidden_hits(text=twin.text()) + [f"the {heading!r} section names no tier" for heading in untiered]
    assert not gaps, f"{twin.where()}: {len(gaps)} gaps: " + " | ".join(gaps)


def _line_after(lines: list[str], prefix: str, where: str) -> str:
    """The line directly after the one line of ``lines`` that opens with ``prefix``."""
    positions = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    assert len(positions) == 1, f"{where}: {len(positions)} template lines open with {prefix!r}, not exactly one"
    assert positions[0] + 1 < len(lines), f"{where}: the {prefix!r} line is the template's last line"
    return lines[positions[0] + 1]


def test_tier_line_follows_filing_rationale() -> None:
    where = KIRO_TWIN.where()
    template, after = _first_fenced_block(lines=KIRO_TWIN.section(heading=DRAFTING_HEADING), where=where)
    following = _line_after(lines=template, prefix=FILING_RATIONALE_PREFIX, where=where)
    bullets = [line.strip() for line in after if line.strip().startswith(BULLET_PREFIX)]
    gaps: list[str] = []
    if not following.startswith(TIER_LINE_PREFIX):
        gaps.append(f"the line after {FILING_RATIONALE_PREFIX!r} is {following!r}, not {TIER_LINE_PREFIX!r}...")
    if any(SUGGESTED_SCOPE_HEADING in line for line in template):
        gaps.append(f"the template still holds {SUGGESTED_SCOPE_HEADING!r}")
    if not any(TIER_FIELD in bullet for bullet in bullets):
        gaps.append(f"no bullet line of the validation checklist names {TIER_FIELD!r}")
    assert not gaps, f"{where}: " + " | ".join(gaps)


def _table_labels(block: list[str]) -> tuple[str, ...]:
    """The first cell of each body row of the markdown table in ``block``, stripped."""
    rows = [
        line
        for line in block
        if line.startswith(TABLE_ROW_PREFIX) and line.rstrip() not in (TABLE_HEADER, TABLE_SEPARATOR)
    ]
    return tuple(row.split(sep=CELL_SEPARATOR)[1].strip() for row in rows)


def _legend_labels(lines: list[str]) -> tuple[str, ...]:
    """The first word of each line indented exactly six spaces whose first word two or more spaces follow."""
    matches = [LEGEND_LABEL_RE.match(string=line) for line in lines]
    return tuple(match.group(1) for match in matches if match is not None)


@pytest.mark.parametrize(argnames="twin", argvalues=TWINS, ids=TWIN_IDS)
def test_completion_block_rows(twin: IntakeTwin) -> None:
    specimen, after = _first_fenced_block(lines=twin.section(heading=COMPLETION_HEADING), where=twin.where())
    found = ((SPECIMEN_TABLE, _table_labels(block=specimen)), (LEGEND, _legend_labels(lines=after)))
    gaps = [f"the {part} lists {labels}" for part, labels in found if labels != EXPECTED_ROWS]
    assert not gaps, f"{twin.where()}: expected the rows {EXPECTED_ROWS}, but " + " and ".join(gaps)


def test_kiro_descriptor_keeps_its_encoding() -> None:
    path = ROOT / KIRO_TWIN.path
    assert path.is_file(), f"{KIRO_TWIN.path} does not exist"
    raw = path.read_bytes()
    try:
        raw.decode(encoding=UTF_8)
    except UnicodeDecodeError as error:
        raise AssertionError(f"{KIRO_TWIN.path} does not decode as UTF-8: {error}") from error
    offsets = [match.start() for match in UNICODE_ESCAPE_RE.finditer(string=raw)]
    assert not offsets, f"{KIRO_TWIN.path} holds a \\u escape at byte offsets {offsets}"
