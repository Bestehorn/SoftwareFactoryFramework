"""The release the install and update prompts pin, and the Kiro facts the shipped texts state (issue #77, AC-1 to AC-5).

An update pinned the framework's HEAD, so a project installed whatever had been merged, released or not. The
update prompt now pins the newest ``vYYYY.MM.DD[.N]`` tag ``origin`` lists and stops when the project already runs
it (AC-1, AC-2); a fresh setup pins it the same way and writes the three-field marker (AC-3); the root README tells
an agent how to install (AC-4); and the Kiro texts that contradict kiro.dev (no user-defined ``/name`` command, no
arguments for a file-based prompt, no compaction hook) are corrected (AC-5).

A row is one site, the part of the file the criterion names, and one phrase: ``test_a_site_drops_the_stale_phrase``
asserts the stale phrase is gone, ``test_a_site_names_the_release`` that the required phrase is there. Whitespace
runs, line breaks included, fold to one space before matching; a phrase that starts or ends with a word character
matches only as a whole token, so ``step 10`` never satisfies a row about ``step 1``. The steps of
``prompts/update.txt`` are numbered items of its ``## Task``, found by the opening words the change keeps, each
ending at the next numbered item.

Run: ``python scripts/run_tests.py test/test_release_install_instructions.py``.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

UPDATE_PROMPT = "prompts/update.txt"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
ROOT_README = "README.md"
KIRO_README = "clients/kiro/README.md"
KIRO_AUTO_WORK = "clients/kiro/prompts/auto-work.md"
KIRO_CLOSE_SESSION = "clients/kiro/prompts/close-session.md"
KIRO_HOOKS = "src/hooks/kiro_hooks.py"

# What ends a section: the next line opening a part of the same or a higher level.
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
# A file's first section runs from its start to its first second-level heading.
FIRST_H2_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
# A Kiro prompt's opening paragraphs end at the horizontal rule that opens its body.
HORIZONTAL_RULE_RE = re.compile(pattern=r"^---[ \t]*$", flags=re.MULTILINE)
# A setup prompt's final part is checked up to its checklist, where the marker must already be written.
VERIFICATION_CHECKLIST_RE = re.compile(pattern=r"^### Verification checklist", flags=re.MULTILINE)

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
# Characters of folded text shown on each side of a phrase that is still there.
CONTEXT_CHARS = 60


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT)} does not exist"
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def _collapsed(text: str) -> str:
    """The text with each whitespace run, line breaks included, collapsed to one space."""
    return WHITESPACE_RE.sub(repl=" ", string=text)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    """``phrase`` as a token: a word character at either end may not continue a longer word or hyphenated name."""
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=phrase[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=phrase[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=phrase) + tail)


@dataclass(frozen=True)
class Section:
    """One part of one shipped file: from ``start`` (which occurs once) to the first ``end`` after it.

    With no ``start`` the section opens at the start of the text; with no ``end`` it runs to the end of the text.
    """

    path: str
    label: str
    start: str = ""
    end: re.Pattern[str] | None = None

    def _source(self) -> str:
        return _read(path=ROOT / self.path)

    def _span(self) -> str:
        """The section as written, line breaks and indentation kept."""
        source = self._source()
        begin = 0
        if self.start:
            assert source.count(self.start) == 1, f"{self.path}: `{self.start}` does not occur exactly once"
            begin = source.index(self.start)
        stop = len(source)
        if self.end is not None:
            match = self.end.search(string=source, pos=begin + len(self.start))
            opening = f"`{self.start}`" if self.start else "the start of the text"
            assert match is not None, f"{self.path}: nothing ends the section that opens at {opening}"
            stop = match.start()
        return source[begin:stop]

    def text(self) -> str:
        """The section's text, whitespace folded."""
        return _collapsed(text=self._span())


@dataclass(frozen=True)
class ModuleDocstringSection(Section):
    """A section of a Python module's docstring."""

    def _source(self) -> str:
        docstring = ast.get_docstring(node=ast.parse(source=_read(path=ROOT / self.path)))
        assert docstring is not None, f"{self.path} has no module docstring"
        return docstring


# prompts/update.txt: the numbered items of `## Task` the change keeps by their opening words, and the deliverable.
UPDATE_STEP_1 = Section(path=UPDATE_PROMPT, label="Task step 1", start="1. Pin the framework", end=NUMBERED_ITEM_END_RE)
UPDATE_STEP_2 = Section(path=UPDATE_PROMPT, label="Task step 2", start="2. Already current?", end=NUMBERED_ITEM_END_RE)
UPDATE_STEP_7 = Section(path=UPDATE_PROMPT, label="Task step 7", start="7. Write the marker", end=NUMBERED_ITEM_END_RE)
UPDATE_DELIVERABLE = Section(path=UPDATE_PROMPT, label="Deliverable", start="## Deliverable", end=H2_END_RE)

# The setup prompts: the global execution rules, and the final part up to its verification checklist.
GLOBAL_RULES_HEAD = "## GLOBAL EXECUTION RULES"
GLOBAL_RULES_CLAUDE = Section(path=SETUP_CLAUDE, label="GLOBAL EXECUTION RULES", start=GLOBAL_RULES_HEAD, end=H2_END_RE)
GLOBAL_RULES_KIRO = Section(path=SETUP_KIRO, label="GLOBAL EXECUTION RULES", start=GLOBAL_RULES_HEAD, end=H2_END_RE)
FINAL_PART_CLAUDE = Section(
    path=SETUP_CLAUDE,
    label="PART 11 before its Verification checklist",
    start="## PART 11 — FINAL VERIFICATION AND REPORT",
    end=VERIFICATION_CHECKLIST_RE,
)
FINAL_PART_KIRO = Section(
    path=SETUP_KIRO,
    label="PART 13 before its Verification checklist",
    start="## PART 13 — FINAL VERIFICATION AND MIGRATION REPORT",
    end=VERIFICATION_CHECKLIST_RE,
)

# The root README's section for an agent that is asked to install the framework.
FOR_AGENTS = Section(path=ROOT_README, label="For agents", start="## For agents", end=H2_END_RE)

# The Kiro sites that state what Kiro cannot do.
KIRO_README_FIRST = Section(path=KIRO_README, label="first section", end=FIRST_H2_RE)
KIRO_README_FILE = Section(path=KIRO_README, label="whole file")
KIRO_HOOKS_DOCSTRING = ModuleDocstringSection(path=KIRO_HOOKS, label="module docstring")
SETUP_KIRO_8A_2 = Section(path=SETUP_KIRO, label="8A.2", start="### 8A.2 ", end=H3_END_RE)
SETUP_KIRO_8A_5 = Section(path=SETUP_KIRO, label="8A.5", start="### 8A.5 ", end=H3_END_RE)
SETUP_KIRO_APPENDIX_8A_5 = Section(
    path=SETUP_KIRO,
    label="appendix Reusable prompts (PART 8A.5)",
    start="### Reusable prompts (PART 8A.5)",
    end=H3_END_RE,
)
AUTO_WORK_OPENING = Section(path=KIRO_AUTO_WORK, label="opening paragraphs", end=HORIZONTAL_RULE_RE)
CLOSE_SESSION_OPENING = Section(path=KIRO_CLOSE_SESSION, label="opening paragraphs", end=HORIZONTAL_RULE_RE)

AC_1 = "AC-1"
AC_2 = "AC-2"
AC_3 = "AC-3"
AC_4 = "AC-4"
AC_5 = "AC-5"

# The marker's three fields in the order step 2 reads them: the sha first, the release tag last. Step 7 and the setup
# prompts' final parts write the pinned sha; step 2 reads the marker any update wrote.
MARKER_FIELDS = "<pinned framework sha> <YYYY-MM-DD> <release tag>"
STEP_2_MARKER_FIELDS = "<framework sha> <YYYY-MM-DD> <release tag>"
# Step 1's stop: either missing condition stops the update and installs nothing.
STEP_1_STOP_CLAUSE = "no `origin`, or `origin` lists no `v*` tag, stop and report that, installing nothing"

# Each stale phrase, by the criterion and the site that may no longer carry it.
ABSENT_ROWS: tuple[tuple[str, Section, str], ...] = (
    # The framework's HEAD is neither the pin nor the next update's target; step 1 names no HEAD at all.
    (AC_1, UPDATE_STEP_1, "rev-parse HEAD"),
    (AC_1, UPDATE_STEP_1, "later HEAD"),
    (AC_1, UPDATE_STEP_1, "HEAD"),
    (AC_1, UPDATE_DELIVERABLE, "newer HEAD"),
    # With no release on `origin` the update stops; it never falls back to a local tag (DL-004) or to a branch.
    (AC_1, UPDATE_STEP_1, "newest local tag"),
    (AC_1, UPDATE_STEP_1, "origin/main"),
    # The marker has three fields; the two-field form is gone from the step that writes it.
    (AC_2, UPDATE_STEP_7, "`<pinned framework sha> <YYYY-MM-DD>`"),
    # A Kiro setup writes the Kiro marker, not the Claude one.
    (AC_3, FINAL_PART_KIRO, ".claude/FRAMEWORK_COMMIT"),
    # Kiro runs a skill as `/name` with `$ARGUMENTS`, a V3 file prompt takes arguments, and PostCompact fires.
    (AC_5, KIRO_README_FIRST, "no user-defined `/name` slash commands"),
    (AC_5, KIRO_README_FIRST, "File-based prompts take no arguments"),
    (AC_5, KIRO_README_FIRST, "no direct Kiro prompt equivalent"),
    (AC_5, KIRO_README_FIRST, "prefix only"),
    (AC_5, KIRO_README_FIRST, "accepts no arguments"),
    (AC_5, KIRO_HOOKS_DOCSTRING, "no compaction hook"),
    (AC_5, SETUP_KIRO_8A_2, "no compaction hook"),
    (AC_5, SETUP_KIRO_8A_5, "NO user-defined `/name` slash commands"),
    (AC_5, SETUP_KIRO_8A_5, "`@auto-work`, not `/auto-work`"),
    (AC_5, SETUP_KIRO_8A_5, "do NOT accept arguments"),
    (AC_5, SETUP_KIRO_APPENDIX_8A_5, "no user-defined slash commands"),
    (AC_5, SETUP_KIRO_APPENDIX_8A_5, "(NOT `/name`"),
    (AC_5, SETUP_KIRO_APPENDIX_8A_5, "take no arguments"),
    (AC_5, AUTO_WORK_OPENING, "not `/name`"),
    (AC_5, AUTO_WORK_OPENING, "take no arguments"),
    (AC_5, CLOSE_SESSION_OPENING, "not `/name`"),
    (AC_5, CLOSE_SESSION_OPENING, "take no arguments"),
)

# Each required phrase, by the criterion and the site that must carry it.
PRESENT_ROWS: tuple[tuple[str, Section, str], ...] = (
    # Step 1 finds the newest release on `origin`, pins its commit, exports the tag, and stops when there is none.
    (AC_1, UPDATE_STEP_1, "ls-remote --tags origin"),
    (AC_1, UPDATE_STEP_1, "fetch origin tag"),
    (AC_1, UPDATE_STEP_1, "--no-auto-gc"),
    (AC_1, UPDATE_STEP_1, 'rev-parse "<tag>^{commit}"'),
    (AC_1, UPDATE_STEP_1, "archive <tag>"),
    (AC_1, UPDATE_STEP_1, "no `origin`"),
    (AC_1, UPDATE_STEP_1, "no `v*` tag"),
    (AC_1, UPDATE_STEP_1, "installing nothing"),
    # Both conditions lead to the stop in one clause, so neither can be given another outcome.
    (AC_1, UPDATE_STEP_1, STEP_1_STOP_CLAUSE),
    # Steps 2 and 7 give the three-field marker; step 2 reads its first field and stops with nothing opened.
    (AC_2, UPDATE_STEP_2, "<release tag>"),
    (AC_2, UPDATE_STEP_2, STEP_2_MARKER_FIELDS),
    (AC_2, UPDATE_STEP_2, "no branch, no PR"),
    (AC_2, UPDATE_STEP_7, "<release tag>"),
    (AC_2, UPDATE_STEP_7, MARKER_FIELDS),
    (AC_2, UPDATE_STEP_2, "first field"),
    # A setup pins the release as the update does and writes the marker before its checklist.
    (AC_3, GLOBAL_RULES_CLAUDE, "`prompts/update.txt` step 1"),
    (AC_3, GLOBAL_RULES_CLAUDE, "from that export"),
    (AC_3, GLOBAL_RULES_KIRO, "`prompts/update.txt` step 1"),
    (AC_3, GLOBAL_RULES_KIRO, "from that export"),
    (AC_3, FINAL_PART_CLAUDE, "FRAMEWORK_COMMIT"),
    (AC_3, FINAL_PART_CLAUDE, ".claude/FRAMEWORK_COMMIT"),
    (AC_3, FINAL_PART_CLAUDE, "<release tag>"),
    (AC_3, FINAL_PART_CLAUDE, MARKER_FIELDS),
    (AC_3, FINAL_PART_CLAUDE, "`prompts/update.txt` step 7"),
    (AC_3, FINAL_PART_KIRO, "FRAMEWORK_COMMIT"),
    (AC_3, FINAL_PART_KIRO, ".kiro/FRAMEWORK_COMMIT"),
    (AC_3, FINAL_PART_KIRO, "<release tag>"),
    (AC_3, FINAL_PART_KIRO, MARKER_FIELDS),
    (AC_3, FINAL_PART_KIRO, "`prompts/update.txt` step 7"),
    # The README tells an agent where the release is, what not to install, and which prompt to follow.
    (AC_4, FOR_AGENTS, "ls-remote --tags"),
    (AC_4, FOR_AGENTS, "never main"),
    (AC_4, FOR_AGENTS, "CLAUDE.md"),
    (AC_4, FOR_AGENTS, ".claude/"),
    (AC_4, FOR_AGENTS, "not the target project"),
    (AC_4, FOR_AGENTS, "prompts/setup-claude.txt"),
    (AC_4, FOR_AGENTS, "prompts/setup-kiro.txt"),
    (AC_4, FOR_AGENTS, "prompts/update.txt"),
    # The Kiro README names skills and their source; the hook docstring names the compaction event.
    (AC_5, KIRO_README_FILE, ".kiro/skills/"),
    (AC_5, KIRO_README_FILE, "kiro.dev/docs/skills"),
    (AC_5, KIRO_HOOKS_DOCSTRING, "PostCompact"),
    # Each corrected site states the true fact, so a reworded false claim cannot pass for a removed one.
    (AC_5, KIRO_README_FIRST, "/prompt-name [arguments]"),
    (AC_5, KIRO_README_FIRST, "runs as `/name`"),
    (AC_5, KIRO_README_FIRST, "takes `$ARGUMENTS`"),
    (AC_5, SETUP_KIRO_8A_2, "PostCompact"),
    (AC_5, SETUP_KIRO_8A_5, "/prompt-name [arguments]"),
    (AC_5, SETUP_KIRO_8A_5, "$ARGUMENTS"),
    (AC_5, SETUP_KIRO_APPENDIX_8A_5, "/name [arguments]"),
    (AC_5, AUTO_WORK_OPENING, "in V3"),
    (AC_5, AUTO_WORK_OPENING, "may take arguments"),
    (AC_5, CLOSE_SESSION_OPENING, "in V3"),
    (AC_5, CLOSE_SESSION_OPENING, "may take arguments"),
)


def _row_ids(rows: tuple[tuple[str, Section, str], ...]) -> list[str]:
    return [f"{criterion} {section.path} {section.label}: {phrase}" for criterion, section, phrase in rows]


@pytest.mark.parametrize(("criterion", "section", "phrase"), ABSENT_ROWS, ids=_row_ids(rows=ABSENT_ROWS))
def test_a_site_drops_the_stale_phrase(criterion: str, section: Section, phrase: str) -> None:
    text = section.text()
    match = _phrase_re(phrase=phrase).search(string=text)
    context = "" if match is None else text[max(0, match.start() - CONTEXT_CHARS) : match.end() + CONTEXT_CHARS]
    assert match is None, f"{criterion}: {section.path} ({section.label}) still says {phrase!r}: ...{context}..."


@pytest.mark.parametrize(("criterion", "section", "phrase"), PRESENT_ROWS, ids=_row_ids(rows=PRESENT_ROWS))
def test_a_site_names_the_release(criterion: str, section: Section, phrase: str) -> None:
    found = _phrase_re(phrase=phrase).search(string=section.text())
    assert found is not None, f"{criterion}: {section.path} ({section.label}) does not name {phrase!r}"
