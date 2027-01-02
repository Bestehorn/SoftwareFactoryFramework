"""The texts of the Kiro setup's install-mode question and its no-commit path (issue #194).

The rows TXT-1 to TXT-19 of design #194 § Testing Strategy "Text pins", with the oracles of its § Correctness
Properties. Every section is of ``prompts/setup-kiro.txt`` unless named:

- ``test_rule_6_stages_outside_the_target`` (TXT-1; AC-1.1, UB-3): ``### Rule 6:`` occurs once and its heading is
  ``### Rule 6: Install from the newest release``; one sentence of Rule 6 holds ``staging directory``, ``<staging>
  below``, "only the operator can write", "outside the target's working tree and git directory",
  ``tempfile.mkdtemp`` and ``gettempdir`` (design D3).
- ``test_rule_7_asks_the_install_mode_question`` (TXT-2; AC-1.1): Rule 7 holds exactly one question block, a fenced
  block whose first line asks a question; it is at most five lines, its option lines are exactly ``committed
  (Recommended)`` then ``no-commit``, and it is the one question block of ``prompts/setup-claude.txt`` Rule 6 as
  written.
- ``test_rule_7_writes_nothing_until_it_is_answered`` (TXT-3; AC-1.1, AC-1.2): one sentence of Rule 7 asks where
  ``get`` prints ``not-installed`` (it names ``ask`` with no negation word in the clause before it, and is not the one
  that asks nothing); one holds "write nothing in the target's working tree or git directory" and "until it is
  answered"; one names ``<staging>/src/payload/scripts/install_mode.py set --mode <answer>``, ``target root`` and
  "before any other write".
- ``test_rule_7_reads_the_state_with_get`` (TXT-4; AC-1.3, UB-2): sentences of Rule 7 read the install state right
  after Rule 6's pin and export and before anything is written; run ``<staging>/src/payload/scripts/install_mode.py
  get`` from the target root, with no negation word in the clause before it; take the committed install, unasked,
  with no record written, where ``git rev-parse --is-inside-work-tree`` finds no repository; stop setup before any
  write on any other non-zero exit, its standard error quoted; read ``.kiro/FRAMEWORK_COMMIT`` with no record as
  ``committed``; and ask nothing and apply the mode where ``committed`` or ``no-commit`` is printed.
- ``test_the_questions_go_in_one_message`` (TXT-5; AC-1.4), per rule: one sentence of Rule 6 holds "one message" and
  names Rule 7; one of Rule 7 names Rule 6 and "Rule 8's disclosure question"; one of Rule 8 names Rule 7 and Rule 6;
  each with no negation word in the clause before "one message".
- ``test_rule_8_defines_the_branches_and_the_entries`` (TXT-6; AC-2.2, AC-2.3, AC-2.4): one sentence each of Rule 8
  defines the three branches; states the entry rule (``install_mode.py exclude``, "anchored by a leading /");
  ``/.kiro``; the three one-entry directories; the directories never hidden whole; Part 1's no empty directory; the
  global excludes file (``core.excludesFile``) that takes no entry; and the PART 3 lines left out (``!``, ``build/``,
  ``dist/``, ``/lib/``, ``/var/``, ``cdk/``).
- ``test_every_row_of_rule_8_takes_one_branch`` (TXT-7; AC-2.4, AC-2.8; issue #196 UB-5): Rule 8's table, parsed row
  by row, has two cells a row; each branch cell starts with exactly one of "untracked only", "shipped command:" and
  "skipped: #" and names no other; a skipped cell names at least one issue and only issues of ``SKIP_ISSUES`` (#195,
  #196), which keeps #196 for the ``skipped: #196`` rows that stay once the capabilities sentence no longer names it
  (issue #196 DL-007).
- ``test_rule_8_has_a_row_for_each_diverging_step`` (TXT-8; AC-2.4 to AC-2.8, AC-3.1, AC-4.1), per row R1 to R27 of
  design D5: exactly one row's step cell, in plain form, is the step cell D5 gives, and its branch cell starts with
  the row's branch and names the phrases and code spans D5 gives it.
- ``test_rule_8_names_the_capabilities_not_yet_available`` (TXT-9; AC-2.9; issue #196 AC-6.5): exactly one sentence of
  Rule 8 names the capabilities the mode lacks as not yet available and the update of this install (#195), and it
  names no other issue: not the Kiro work session (#196), which issue #196 provides (design DL-009, issue #196
  DL-007).
- ``test_rule_8_asks_the_disclosure_question`` (TXT-10; AC-6.1, AC-6.2): Rule 8 holds exactly one question block; it
  is at most five lines, its first line names ``disclose``, its option lines are exactly ``required (Recommended)``
  then ``not-required``, and it is, as written, the one question block of ``prompts/setup-claude.txt`` Rule 8 whose
  first line names ``disclose`` (the rule also asks #191's team question); the sentences of Rule 8 put it in the one
  message of Rule 7, ask it alone where ``get`` prints ``no-commit`` and ``get --disclosure`` prints ``unasked``, and
  record it with ``install_mode.py set --mode no-commit --disclosure <answer>`` right after Rule 7's ``set``, the
  report's Summary naming it.
- ``test_rule_8_holds_the_search_bullet`` (TXT-11; AC-4.2): exactly one fenced block of Rule 8 names ``grep``,
  ``glob``, ``exclude file``, ``.kiro/``, ``read tool`` and ``git grep --untracked --no-exclude-standard``; it is one
  top-level bullet; and the branch cell of R18 names ``native-tools-over-shell.md``.
- ``test_rule_8_holds_the_step_a_remedy`` (TXT-12; AC-2.7): exactly one fenced block of Rule 8 names ``python
  scripts/install_mode.py exclude``; one of its sentences opens as Step A's paragraph does and adds an anchored entry
  to the exclude file with that command, with no negation word in the clause before it, never to ``.gitignore``; one
  verifies that ``git status`` no longer lists the file. Issue #231 AC-4 has the command take the entry ``/<path>``
  from a file under ``tmp/`` (excluded as ``/tmp``) with ``--entries-file <file>``, in place of ``exclude /<path>``
  run on Windows from PowerShell or Command Prompt.
- ``test_part_6_2_copies_the_mode_script`` (TXT-13; AC-2.7, UB-1): exactly one top-level bullet of Part 6.2 opens with
  ``- scripts/install_mode.py:``; it is the bullet right after the ``- scripts/framework_settings.py:`` one and copies
  ``src/payload/scripts/install_mode.py`` in every install with ``scripts/framework_settings.py``; exactly one bullet
  of "Shipped Python referenced by this prompt" opens with ``- scripts/install_mode.py`` and names ``always``, Rules 7
  and 8 and PART 6.2 (design D6).
- ``test_part_13_writes_the_kiro_marker_in_the_no_commit_mode`` (TXT-14; AC-3.1): the sentence of PART 13's opening
  right after its marker sentence names the ``no-commit mode``, ``install_mode.py marker --client kiro`` and Rule 8,
  and the opening names no ``.claude/`` path (design D7).
- ``test_part_13_item_14_checks_the_status`` (TXT-15; AC-2.5, AC-2.9): the one item ``14.`` of PART 13's Verification
  checklist follows item 13 and names ``git status --porcelain --untracked-files=all``, "prints nothing", the
  exclusion of a path with no entry and the check run again, the re-included file setup deletes, "Files preserved
  (existing)", and that no item checks that a file is tracked or committed.
- ``test_the_summary_names_mode_disclosure_and_skips`` (TXT-16; AC-1.5, AC-2.9, AC-6.2): the three bullets right after
  ``- Migration date:`` in the report's ``## Summary`` open with ``- Install mode:`` (both modes, asked, recorded, not
  a git repository), ``- Disclosure answer:`` (its four answers) and ``- Skipped in the no-commit mode:`` (Rule 8's
  skips and the capabilities not yet available, with their issue).
- ``test_the_committed_install_keeps_its_wording`` (TXT-17; UB-1), a guard that passes before the change: 8.37's fenced
  block still holds "Search with the search tools" and names no ``git grep``; Step A of 9.4's fenced block still holds
  "add an entry to .gitignore"; Part 2.3 still names ``git config --local core.hooksPath .githooks`` (design DL-011).
- ``test_rules_7_8_and_item_14_keep_their_reviewed_text`` (TXT-18; AC-1.1 to AC-1.3, AC-2.6, AC-2.9): the folded form
  of Rule 7, Rule 8 and PART 13 item 14, whitespace folded and backticks kept, is ``RULE_7_TEXT`` (design D4),
  ``RULE_8_TEXT`` (D5: its prose, its table as the header line ``| Diverging step | No-commit branch |``, the rule
  line ``|---|---|`` and one line per row R1 to R27, and its fenced blocks) and ``ITEM_14_TEXT`` (D7), since a
  rewording that reverses an obligation passes every phrase check above; a mismatch names the first sentence, in
  folded form, where each side differs (design DL-017). Issue #231 AC-4 replaces Rule 8's paragraph that ran every
  ``install_mode.py exclude`` from PowerShell or Command Prompt with the rule that every one setup runs takes its
  entries from a file under ``<staging>`` with ``--entries-file``, and Step A's remedy with the file form; PART 13
  item 14 keeps its text. The same pin holds Rule 6's staging paragraph to
  ``RULE_6_STAGING_TEXT`` (D3; AC-1.1, UB-3) and Part 6.2's mode-script bullet to ``MODE_SCRIPT_BULLET_TEXT`` (D6;
  AC-2.7, UB-1), whose phrase checks TXT-1 and TXT-13 a negation passes (design DL-023), and, in plain form, Rule 6's
  one-message sentence to ``RULE_6_ONE_MESSAGE_TEXT`` (D3; AC-1.4) and PART 13's no-commit marker sentence to
  ``NO_COMMIT_MARKER_TEXT`` (D7; AC-3.1), which a rewording passes TXT-5 and TXT-14 with (design DL-024).
- ``test_the_map_names_the_kiro_no_commit_install`` (TXT-19; design D8): the one top-level bullet of the ``## Layout``
  of ``docs/forLLMConsumption.md`` that opens with ``src/payload/scripts/install_mode.py`` names
  ``.kiro/FRAMEWORK_COMMIT``, ``--client kiro``, ``prompts/setup-kiro.txt`` and ``e2e_kiro_no_commit.py``.

Text is cut and matched with the helpers of ``test/test_install_mode_texts.py`` (``Cut``, ``Section``, ``_units``,
``_names``, ``_affirms`` and their kin), loaded by path once per process and kept in ``sys.modules`` under a key of
this module's own, as ``test/test_git_hooks_texts.py`` ``_load_helpers`` loads them; that module's docstring states how
a section is cut and how sentences, clauses, negation words and phrases are matched. A section is cut inside the test
body: Rules 6, 7 and 8, Part 2.3, Part 6.2, 8.37 and "Shipped Python" each run from their heading to the next heading
of level three or higher or ``---`` line outside a fenced block, 9.4 to the next heading of level four or higher and
the map's ``## Layout`` to the next of level two or higher, so a missing ``### Rule 7:`` or ``### Rule 8:`` fails an
assertion that names it.

The end-to-end check ``test/e2e_installer/e2e_kiro_no_commit.py`` loads this module by path for the steering texts it
installs: ``part_8_37_block`` and ``part_9_4_block`` (each fenced body as written), ``step_a_paragraph`` (the
paragraph of Step A that Rule 8's remedy replaces, without its line ends), ``rule_8_search_bullet`` and
``rule_8_step_a_remedy`` (each fenced body of Rule 8 as written). The prompt is read with ``Path.read_text`` in UTF-8,
whose universal newlines give a CRLF checkout the same texts.

Run: ``python scripts/run_tests.py test/test_kiro_no_commit_texts.py``.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

import pytest

HELPERS_PATH = Path(__file__).resolve().parent / "test_install_mode_texts.py"
HELPERS_MODULE = "kiro_no_commit_texts_install_mode_helpers"


def _load_helpers() -> ModuleType:
    """The text helpers, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(HELPERS_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == HELPERS_PATH:
        return loaded
    assert HELPERS_PATH.is_file(), f"{HELPERS_PATH} does not exist: the text helpers of issue #177"
    spec = importlib.util.spec_from_file_location(name=HELPERS_MODULE, location=HELPERS_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {HELPERS_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[HELPERS_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


texts = _load_helpers()

# The criteria, as the failure messages name them.
AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_1_3 = "AC-1.3"
AC_1_4 = "AC-1.4"
AC_1_5 = "AC-1.5"
AC_2_1 = "AC-2.1"
AC_2_2 = "AC-2.2"
AC_2_3 = "AC-2.3"
AC_2_4 = "AC-2.4"
AC_2_5 = "AC-2.5"
AC_2_6 = "AC-2.6"
AC_2_7 = "AC-2.7"
AC_2_8 = "AC-2.8"
AC_2_9 = "AC-2.9"
AC_3_1 = "AC-3.1"
AC_4_1 = "AC-4.1"
AC_4_2 = "AC-4.2"
AC_6_1 = "AC-6.1"
AC_6_2 = "AC-6.2"
UB_1 = "UB-1"
UB_2 = "UB-2"
UB_3 = "UB-3"
# The criterion of issue #196 that restates TXT-9 (its requirements AC-6.5).
ISSUE_196_AC_6_5 = "issue #196 AC-6.5"
# Issue #231's criterion: its ids repeat those of #194, so it names its issue.
AC_4_OF_231 = "#231 AC-4"
CRITERIA_SEPARATOR = ", "

LINE_FEED = "\n"
SETUP_KIRO = "prompts/setup-kiro.txt"

# The headings and opening words each section starts at.
RULE_6 = "### Rule 6:"
RULE_6_HEADING = "### Rule 6: Install from the newest release"
RULE_7 = "### Rule 7:"
RULE_8 = "### Rule 8:"
PART_2_3 = "### Part 2.3 —"
PART_6_2 = "### Part 6.2 —"
PART_8_37 = "### 8.37 `native-tools-over-shell.md`"
PART_9_4 = "#### 9.4 `git-workflow-shared.md`"
STEP_A = "## Step A:"
PART_13 = "## PART 13 —"
VERIFICATION_CHECKLIST = "### Verification checklist"
MIGRATION_REPORT = "### Migration report"
SUMMARY = "## Summary"
SHIPPED_PYTHON = "### Shipped Python referenced by this prompt"

# What ends 9.4: the next heading of level four or higher; what separates the paragraphs of Step A.
H1_TO_H4_END_RE = re.compile(pattern=r"^#{1,4} ", flags=re.MULTILINE)
PARAGRAPH_BREAK_RE = re.compile(pattern=r"\n[ \t]*\n")

# The checklist items item 14 follows (design D7).
ITEM_13 = "13. "
ITEM_14 = "14. "

# The commands and paths the texts name (design D1 to D7).
TARGET_ROOT = "target root"
STAGED_GET_COMMAND = "<staging>/src/payload/scripts/install_mode.py get"
STAGED_SET_COMMAND = "<staging>/src/payload/scripts/install_mode.py set --mode <answer>"
GIT_REPO_PROBE = "git rev-parse --is-inside-work-tree"
KIRO_DIR = ".kiro/"
KIRO_ENTRY = "/.kiro"
KIRO_MARKER = ".kiro/FRAMEWORK_COMMIT"
MARKER_FIELDS = "<pinned framework sha> <YYYY-MM-DD> <release tag>"
KIRO_MARKER_COMMAND = "install_mode.py marker --client kiro"
CLAUDE_DIR = ".claude/"
NATIVE_TOOLS_STEERING = "native-tools-over-shell.md"
STEP_A_OPENING = "For each file that doesn't belong"
STEP_A_REMEDY_COMMAND = "python scripts/install_mode.py exclude"
FILES_PRESERVED = '"Files preserved (existing)"'
PIP_TOOLS = 'python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest pytest-xdist'
GIT_COMMON_HOOKS = "<git common dir>/framework-hooks"
LEFT_OUT = "left out"
ISSUE_176 = "#176"
ISSUE_180 = "#180"
ISSUE_195 = "#195"
ISSUE_196 = "#196"
# AC-2.8: a skipped step of the Kiro no-commit mode names the Kiro children of #166 (design DL-004).
SKIP_ISSUES = frozenset({195, 196})


def _section(*, label: str, start: str, end: re.Pattern[str]) -> Any:
    """One section of the Kiro setup prompt, from ``start`` to the first ``end`` after it outside a fenced block."""
    return texts.Section(path=SETUP_KIRO, label=label, cuts=(texts.Cut(start=start, end=end),))


RULE_6_SECTION = _section(label="Rule 6", start=RULE_6, end=texts.SUBSECTION_END_RE)
RULE_7_SECTION = _section(label="Rule 7", start=RULE_7, end=texts.SUBSECTION_END_RE)
RULE_8_SECTION = _section(label="Rule 8", start=RULE_8, end=texts.SUBSECTION_END_RE)
PART_2_3_SECTION = _section(label="Part 2.3", start=PART_2_3, end=texts.SUBSECTION_END_RE)
PART_6_2_SECTION = _section(label="Part 6.2", start=PART_6_2, end=texts.SUBSECTION_END_RE)
PART_8_37_SECTION = _section(label="8.37", start=PART_8_37, end=texts.SUBSECTION_END_RE)
PART_9_4_SECTION = _section(label="9.4", start=PART_9_4, end=H1_TO_H4_END_RE)
SHIPPED_PYTHON_SECTION = _section(label="Shipped Python", start=SHIPPED_PYTHON, end=texts.SUBSECTION_END_RE)
PART_13_OPENING_SECTION = _section(label="PART 13 opening", start=PART_13, end=texts.H1_TO_H3_END_RE)
PART_13_CUT = texts.Cut(start=PART_13, end=texts.H1_TO_H2_END_RE)
CHECKLIST_SECTION = texts.Section(
    path=SETUP_KIRO,
    label="PART 13 Verification checklist",
    cuts=(PART_13_CUT, texts.Cut(start=VERIFICATION_CHECKLIST, end=texts.H1_TO_H3_END_RE)),
)
SUMMARY_SECTION = texts.Section(
    path=SETUP_KIRO,
    label="PART 13 Migration report, Summary",
    cuts=(
        PART_13_CUT,
        texts.Cut(start=MIGRATION_REPORT, end=texts.H1_TO_H3_END_RE),
        texts.Cut(start=SUMMARY, end=texts.H2_END_RE, outside_fences=False),
    ),
)


def _gap_report(*, where: str, gaps: list[str]) -> str:
    return f"{where} does not state what design #194 states:\n" + LINE_FEED.join(gaps)


def _holding_gaps(*, sentences: list[str], groups: tuple[tuple[str, tuple[str, ...]], ...]) -> list[str]:
    """One line per group of phrases, under its criterion, that no one sentence names all of."""
    return [
        f"{criterion}: no sentence holds all of {phrases}"
        for criterion, phrases in groups
        if not texts._sentence_holding(sentences=sentences, phrases=phrases)
    ]


def _holding_indexes(*, sentences: list[str], phrases: tuple[str, ...]) -> list[int]:
    """The positions of the sentences that name every phrase."""
    return [index for index, sentence in enumerate(sentences) if not texts._missing(text=sentence, phrases=phrases)]


def _bullets(*, text: str) -> list[str]:
    """The text before the first top-level ``- `` bullet, then each such bullet, each in plain form."""
    return [texts._plain(text=bullet) for bullet in texts.BULLET_BOUNDARY_RE.split(string=text)]


def _opening_indexes(*, bullets: list[str], opening: str) -> list[int]:
    """The positions of the plain bullets that open with ``opening``, case ignored."""
    return [index for index, bullet in enumerate(bullets) if bullet.lower().startswith(opening.lower())]


# --- The cuts the end-to-end check installs (design § Testing Strategy, "The end-to-end check" step 5) -------------


def _fenced_body(*, section: Any) -> str:
    """The body of the section's one fenced block, as written."""
    bodies = texts._fenced_bodies(text=section.found())
    assert len(bodies) == 1, f"{section.where} holds {len(bodies)} fenced blocks, expected exactly one"
    return str(bodies[0])


def part_8_37_block() -> str:
    """The steering file ``native-tools-over-shell.md`` as 8.37 writes it: its fenced body, as written."""
    return _fenced_body(section=PART_8_37_SECTION)


def part_9_4_block() -> str:
    """The steering file ``git-workflow-shared.md`` as 9.4 writes it: its fenced body, as written."""
    return _fenced_body(section=PART_9_4_SECTION)


def step_a_paragraph(*, block: str) -> str:
    """The paragraph of Step A of a 9.4 ``block`` that opens with ``STEP_A_OPENING``, as written, without the line
    ends around it: the paragraph Rule 8's remedy replaces in the no-commit mode."""
    where = f"{PART_9_4_SECTION.where} {STEP_A}"
    step = texts.Cut(start=STEP_A, end=texts.H2_END_RE, outside_fences=False).apply(text=block, where=where)
    paragraphs = [
        paragraph.strip(LINE_FEED)
        for paragraph in PARAGRAPH_BREAK_RE.split(string=step)
        if paragraph.strip(LINE_FEED).startswith(STEP_A_OPENING)
    ]
    assert len(paragraphs) == 1, f"{where}: {len(paragraphs)} paragraphs open with {STEP_A_OPENING!r}, expected one"
    return paragraphs[0]


def _rule_8_block(*, phrases: tuple[str, ...], label: str, criterion: str) -> str:
    """The body of the one fenced block of Rule 8 that names every phrase, as written."""
    bodies = [
        body
        for body in texts._fenced_bodies(text=RULE_8_SECTION.found())
        if not texts._missing(text=texts._plain(text=body), phrases=phrases)
    ]
    assert len(bodies) == 1, (
        f"{criterion}: {len(bodies)} fenced blocks of {RULE_8_SECTION.where} name all of {phrases}, expected exactly "
        f"one, {label}"
    )
    return str(bodies[0])


# AC-4.2: what the search bullet names (design D5, TXT-11).
SEARCH_BULLET_PHRASES = (
    "grep",
    "glob",
    "exclude file",
    KIRO_DIR,
    "read tool",
    "git grep --untracked --no-exclude-standard",
)


def rule_8_search_bullet() -> str:
    """Rule 8's search bullet, which the no-commit mode writes into 8.37's file after its search bullet."""
    return _rule_8_block(phrases=SEARCH_BULLET_PHRASES, label="the search bullet", criterion=AC_4_2)


def rule_8_step_a_remedy() -> str:
    """Rule 8's Step A remedy, which the no-commit mode writes into 9.4's file in place of ``step_a_paragraph``."""
    return _rule_8_block(phrases=(STEP_A_REMEDY_COMMAND,), label="Step A's remedy", criterion=AC_2_7)


# --- AC-1.1, UB-3: Rule 6 stages the release outside the target -----------------------------------------------------

STAGING_SENTENCE = (*texts.STAGING_SENTENCE, "<staging> below", "only the operator can write")


def test_rule_6_stages_outside_the_target() -> None:
    raw = RULE_6_SECTION.found()
    gaps = []
    heading = raw.partition(LINE_FEED)[0].strip()
    if heading != RULE_6_HEADING:
        gaps.append(f"{UB_3}: the heading is {heading!r}, expected {RULE_6_HEADING!r}")
    if not texts._sentence_holding(sentences=texts._units(text=raw), phrases=STAGING_SENTENCE):
        gaps.append(f"{AC_1_1}: no sentence holds all of {STAGING_SENTENCE}")
    assert not gaps, _gap_report(where=RULE_6_SECTION.where, gaps=gaps)


# --- AC-1.1 to AC-1.4, UB-2: Rule 7 reads the install state and asks the install mode ------------------------------


def _question_blocks(*, section: Any) -> list[str]:
    """The bodies of the section's question blocks, fenced blocks whose first line asks a question, as written."""
    return [body for body in texts._fenced_bodies(text=section.found()) if texts._is_question_block(body=body)]


def _question_gaps(*, block: str, labels: tuple[str, ...], criterion: str) -> list[str]:
    """What a question block lacks: at most five lines, and exactly ``labels`` as its option labels, in order."""
    lines = texts._lines(text=block)
    gaps = []
    if len(lines) > texts.MAX_QUESTION_LINES:
        gaps.append(f"{criterion}: the question block is {len(lines)} lines, at most {texts.MAX_QUESTION_LINES}")
    offered = texts._option_labels(lines=lines[1:])
    if offered != list(labels):
        gaps.append(
            f"{criterion}: the option lines offer {offered}, expected exactly {list(labels)}, the recommended one first"
        )
    return gaps


def _same_block_gaps(*, block: str, source: Any, criterion: str, asking: str | None = None) -> list[str]:
    """What sets ``block`` apart from the one question block of ``source``, which it must be as written; with
    ``asking``, from the one question block of ``source`` whose question, its first line, names ``asking``, for a
    ``source`` that asks more than one question (``prompts/setup-claude.txt`` Rule 8 also asks #191's team question)."""
    expected = [
        body
        for body in _question_blocks(section=source)
        if asking is None or texts._names(text=texts._lines(text=body)[0], phrase=asking)
    ]
    if expected == [block]:
        return []
    which = "the one question block" if asking is None else f"the one question block asking about {asking!r}"
    return [f"{criterion}: the question block is not {which} of {source.where}: {block!r} != {expected!r}"]


def test_rule_7_asks_the_install_mode_question() -> None:
    blocks = _question_blocks(section=RULE_7_SECTION)
    assert len(blocks) == 1, (
        f"{AC_1_1}: {RULE_7_SECTION.where} holds {len(blocks)} question blocks (a fenced block whose first line asks "
        "a question), expected exactly one"
    )
    gaps = _question_gaps(block=blocks[0], labels=texts.OPTION_LABELS, criterion=AC_1_1)
    gaps.extend(_same_block_gaps(block=blocks[0], source=texts.RULE_6_SECTION, criterion=AC_1_1))
    assert not gaps, _gap_report(where=RULE_7_SECTION.where, gaps=gaps)


RECORD_SENTENCE = (STAGED_SET_COMMAND, TARGET_ROOT, "before any other write")


def test_rule_7_writes_nothing_until_it_is_answered() -> None:
    sentences = texts._units(text=RULE_7_SECTION.found())
    gaps = []
    asking = [
        sentence
        for sentence in sentences
        if texts._names(text=sentence, phrase=texts.NOT_INSTALLED)
        and texts._affirms(sentence=sentence, phrase=texts.ASK)
        and not texts._names(text=sentence, phrase=texts.ASK_NOTHING)
    ]
    if not asking:
        gaps.append(
            f"{AC_1_1}: no sentence asks the question where get prints {texts.NOT_INSTALLED!r}: one naming "
            f"{texts.ASK!r} with none of {texts.NEGATIONS} in the clause before it, and not {texts.ASK_NOTHING!r}"
        )
    gaps.extend(
        _holding_gaps(sentences=sentences, groups=((AC_1_1, texts.WRITE_NOTHING_SENTENCE), (AC_1_2, RECORD_SENTENCE)))
    )
    assert not gaps, _gap_report(where=RULE_7_SECTION.where, gaps=gaps)


STATE_SENTENCES = (
    (
        AC_1_3,
        (
            "Rule 6's pin and export",
            "before anything is written in the target's working tree or git directory",
            "read the install state",
            TARGET_ROOT,
        ),
    ),
    (
        AC_1_3,
        (GIT_REPO_PROBE, "no git repository", "get is not run", "committed install", "unasked", "no record is written"),
    ),
    (AC_1_3, ("any other non-zero exit", "stops setup before any write", "standard error quoted in the report")),
    (
        UB_2,
        (
            texts.MODE_COMMITTED,
            texts.MODE_NO_COMMIT,
            texts.NOT_INSTALLED,
            KIRO_MARKER,
            "no record",
            "reads as committed",
        ),
    ),
    (UB_2, texts.RECORDED_MODE_SENTENCE),
)


def test_rule_7_reads_the_state_with_get() -> None:
    sentences = texts._units(text=RULE_7_SECTION.found())
    gaps = _holding_gaps(sentences=sentences, groups=STATE_SENTENCES)
    if not any(
        texts._names(text=sentence, phrase=TARGET_ROOT) and texts._affirms(sentence=sentence, phrase=STAGED_GET_COMMAND)
        for sentence in sentences
    ):
        gaps.append(
            f"{AC_1_3}: no sentence runs {STAGED_GET_COMMAND!r} from the {TARGET_ROOT} with none of {texts.NEGATIONS} "
            "in the clause before it"
        )
    assert not gaps, _gap_report(where=RULE_7_SECTION.where, gaps=gaps)


ONE_MESSAGE_SITES = (
    (RULE_6_SECTION, (texts.RULE_7_NAME,)),
    (RULE_7_SECTION, (texts.RULE_6_NAME, "Rule 8's disclosure question")),
    (RULE_8_SECTION, (texts.RULE_7_NAME, texts.RULE_6_NAME)),
)


@pytest.mark.parametrize(
    argnames=("section", "others"),
    argvalues=ONE_MESSAGE_SITES,
    ids=[section.label for section, _others in ONE_MESSAGE_SITES],
)
def test_the_questions_go_in_one_message(section: Any, others: tuple[str, ...]) -> None:
    phrases = (texts.ONE_MESSAGE, *others)
    holding = [
        sentence
        for sentence in texts._units(text=section.found())
        if not texts._missing(text=sentence, phrases=phrases)
        and texts._affirms(sentence=sentence, phrase=texts.ONE_MESSAGE)
    ]
    assert holding, (
        f"{AC_1_4}: no sentence of {section.where} holds all of {phrases} with none of {texts.NEGATIONS} in the clause "
        f"before {texts.ONE_MESSAGE!r}"
    )


# --- AC-2.2 to AC-2.9, AC-3.1, AC-4.1, AC-4.2: Rule 8 governs every diverging step in the no-commit mode ------------

ENTRY_RULE_SENTENCES = (
    (AC_2_4, texts.UNTRACKED_ONLY_SENTENCE),
    (AC_2_4, ("shipped command", "a command the framework ships performs the step without a commit")),
    (AC_2_4, ("skipped: #N", "the step does not run", "the report names it with issue N")),
    (
        AC_2_2,
        (
            "every path is excluded before the Part that creates it writes it",
            texts.EXCLUDE_COMMAND,
            "anchored by a leading /",
        ),
    ),
    (AC_2_2, (KIRO_ENTRY, "covers everything setup writes under", KIRO_DIR)),
    (AC_2_2, ("venv/", "tmp/", "credentials/", "one entry each", "/venv", "/tmp", "/credentials")),
    (
        AC_2_2,
        (
            "every other file setup creates takes its own entry",
            "scripts/",
            "test/",
            "docs/",
            "config/",
            "src/",
            ".vscode/",
            "never hidden whole",
        ),
    ),
    (AC_2_2, ("Part 1 creates no empty directory",)),
    (AC_2_2, ("no entry is written to the global excludes file", "core.excludesFile")),
    (
        AC_2_3,
        ("PART 3", "go to the exclude file as written", "!", "build/", "dist/", "/lib/", "/var/", "cdk/", LEFT_OUT),
    ),
)


def test_rule_8_defines_the_branches_and_the_entries() -> None:
    gaps = _holding_gaps(sentences=texts._units(text=RULE_8_SECTION.found()), groups=ENTRY_RULE_SENTENCES)
    assert not gaps, _gap_report(where=RULE_8_SECTION.where, gaps=gaps)


def _row_gaps(*, row: list[str]) -> list[str]:
    """What one row of Rule 8's table lacks: two cells, a branch cell that takes exactly one branch, and, for a
    skipped step, at least one issue and only issues of ``SKIP_ISSUES``."""
    if len(row) != texts.TABLE_CELLS:
        return [f"{row}: {len(row)} cells, expected {texts.TABLE_CELLS}"]
    step, branch = row
    lowered = branch.lower()
    opening = [name for name in texts.BRANCHES if lowered.startswith(name)]
    named = [name for name in texts.BRANCHES if name in lowered]
    gaps = []
    if len(opening) != 1 or len(named) != 1:
        gaps.append(
            f"{AC_2_4}: {step!r}: the branch cell {branch!r} starts with {opening} and names {named}, expected exactly "
            f"one of {texts.BRANCHES}"
        )
    issues = [int(number) for number in texts.ISSUE_RE.findall(string=branch)]
    if lowered.startswith(texts.SKIPPED) and not (issues and all(issue in SKIP_ISSUES for issue in issues)):
        gaps.append(
            f"{AC_2_8}: {step!r}: the skipped branch {branch!r} names the issues {issues}, expected at least one and "
            f"only issues of {sorted(SKIP_ISSUES)}"
        )
    return gaps


def test_every_row_of_rule_8_takes_one_branch() -> None:
    gaps = [gap for row in texts._table_rows(section=RULE_8_SECTION) for gap in _row_gaps(row=row)]
    assert not gaps, _gap_report(where=f"{RULE_8_SECTION.where}'s table", gaps=gaps)


@dataclass(frozen=True)
class DivergingStep:
    """One row of design D5's table: its step cell as D5 writes it, its branch, the phrases its branch cell names,
    and the criterion the row serves."""

    label: str
    step: str
    branch: str
    names: tuple[str, ...] = ()
    criterion: str = AC_2_4


R18_STEP = "PART 8: the steering files and 8.25's `docs/ci-capacity-ladder.md`"
DIVERGING_STEPS = (
    DivergingStep(
        label="R1 Rule 1 merge into a tracked file",
        step="Rule 1: a merge into a file the target tracks",
        branch=texts.UNTRACKED_ONLY,
        names=(
            "a tracked path is not written",
            ".gitignore",
            "re-includes",
            "is deleted at PART 13 item 14",
            FILES_PRESERVED,
        ),
        criterion=AC_2_5,
    ),
    DivergingStep(
        label="R2 Part 0.1 mcp.json",
        step="Part 0.1: `.kiro/settings/mcp.json`",
        branch=texts.UNTRACKED_ONLY,
        criterion=AC_4_1,
    ),
    DivergingStep(
        label="R3 Part 1 the directory tree",
        step="Part 1: the directory tree",
        branch=texts.UNTRACKED_ONLY,
        names=("no empty directory is created",),
        criterion=AC_2_2,
    ),
    DivergingStep(
        label="R4 Part 1 the Cline and Amazon Q migration",
        step="Part 1: the migration from Cline / Amazon Q",
        branch=texts.UNTRACKED_ONLY,
        names=(KIRO_DIR, ".clinerules/", ".amazonq/", "are not deleted", FILES_PRESERVED),
    ),
    DivergingStep(
        label="R5 Parts 2.1, 4.2 pyproject.toml",
        step='Parts 2.1, 4.2: `pip install -e ".[dev,cdk]"` and `pyproject.toml`',
        branch=texts.UNTRACKED_ONLY,
        names=(
            "pyproject.toml is not written",
            "venv/",
            PIP_TOOLS,
            "pytest-cov",
            texts.ADDOPTS,
            "--cov",
            "scripts/run_checks.py",
            "scripts/run_tests.py",
            ISSUE_180,
        ),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R6 Part 2.2 items 1, 2, 4 the hook files",
        step=(
            "Part 2.2 items 1, 2, 4: `.pre-commit-config.yaml`, `.githooks/` with its moved hooks, index mode, "
            "`.gitattributes` rule and commit, `.secrets.baseline`"
        ),
        branch=texts.SHIPPED_COMMAND,
        names=(
            texts.SETUP_HOOKS_COMMAND,
            f"{GIT_COMMON_HOOKS}/",
            "no .pre-commit-config.yaml",
            ".githooks/",
            ".gitattributes line",
            ".secrets.baseline is written",
            "nothing is moved out of .git/hooks",
        ),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R7 Part 2.2 item 3 the check scripts",
        step="Part 2.2 item 3: the check scripts",
        branch=texts.UNTRACKED_ONLY,
    ),
    DivergingStep(
        label="R8 Part 2.2 item 5, Part 6.4 the README notes",
        step="Part 2.2 item 5, Part 6.4: the `README.md` notes",
        branch=texts.UNTRACKED_ONLY,
        names=("README.md is not written",),
    ),
    DivergingStep(
        label="R9 Part 2.3 core.hooksPath",
        step="Part 2.3: `core.hooksPath`",
        branch=texts.SHIPPED_COMMAND,
        names=(
            texts.SETUP_HOOKS_COMMAND,
            TARGET_ROOT,
            texts.CORE_HOOKS_PATH,
            "absolute",
            GIT_COMMON_HOOKS,
            "push.default",
            ".git/hooks",
            "pre-push hook refuses",
            "anchored entry of the exclude file",
            ISSUE_176,
        ),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R10 PART 3 .gitignore lines",
        step="PART 3: `.gitignore` lines",
        branch=texts.UNTRACKED_ONLY,
        names=("entry rule", texts.EXCLUDE_COMMAND),
        criterion=AC_2_3,
    ),
    DivergingStep(
        label="R11 Part 4.1 the legacy dependency files",
        step="Part 4.1: the migration of legacy dependency files",
        branch=texts.UNTRACKED_ONLY,
        names=(
            "nothing is migrated",
            "pyproject.toml is not written",
            "Makefile",
            "Dockerfile",
            "is edited or deleted",
        ),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R12 PART 5 the AWS configuration",
        step="PART 5: `config/aws_accounts.json.template`, `config/aws_accounts.json`, `src/aws_config.py`",
        branch=texts.UNTRACKED_ONLY,
        names=("a tracked src/aws_config.py is not edited",),
    ),
    DivergingStep(
        label="R13 Part 6.2 the copies",
        step=(
            "Part 6.2: the copies (`scripts/install_mode.py` among them), the credential stubs, `set update.mode`, the "
            "GitLab keys and `record-source` into `config/framework.json`"
        ),
        branch=texts.UNTRACKED_ONLY,
        criterion=AC_2_7,
    ),
    DivergingStep(
        label="R14 Part 6.2 the update labels",
        step="Part 6.2: `framework_update_issue.py labels`",
        branch=texts.SKIPPED,
        names=(ISSUE_195,),
        criterion=AC_2_8,
    ),
    DivergingStep(
        label="R15 PART 6.1 the scoped temp",
        step="PART 6.1 (scoped temp): the reaper, its test, `tmp/os-temp`, a wrapper script",
        branch=texts.UNTRACKED_ONLY,
    ),
    DivergingStep(
        label="R16 Parts 7.0 to 7.4 the CI jobs",
        step="Parts 7.0 to 7.4: the CI jobs",
        branch=texts.SKIPPED,
        names=(ISSUE_196,),
        criterion=AC_2_8,
    ),
    DivergingStep(
        label="R17 Part 7.5 the steward",
        step=(
            "Part 7.5: the steward, its workflows, the delivery keys of `config/framework.json`, the labels, the "
            "bootstrap pull requests"
        ),
        branch=texts.SKIPPED,
        names=(ISSUE_196,),
        criterion=AC_2_8,
    ),
    DivergingStep(
        label="R18 PART 8 the steering files",
        step=R18_STEP,
        branch=texts.UNTRACKED_ONLY,
        names=(NATIVE_TOOLS_STEERING, "(8.37)", "holds the search bullet below"),
        criterion=CRITERIA_SEPARATOR.join((AC_4_1, AC_4_2)),
    ),
    DivergingStep(
        label="R19 PART 8A the agents, phases, docs, hook scripts and prompts",
        step=(
            "PART 8A: `.kiro/agents/`, `.kiro/specs/_workflow/phases/`, `.kiro/docs/`, `.kiro/hooks-bin/`, "
            "`.kiro/prompts/`"
        ),
        branch=texts.UNTRACKED_ONLY,
        names=("a tracked .kiro/hooks-bin/*.sh is not deleted",),
        criterion=AC_4_1,
    ),
    DivergingStep(
        label="R20 PART 9 the hooks and 9.4",
        step="PART 9: `.kiro/hooks/` and `git-workflow-shared.md` (9.4)",
        branch=texts.UNTRACKED_ONLY,
        names=("9.4's Step A holds the remedy below",),
        criterion=CRITERIA_SEPARATOR.join((AC_2_7, AC_4_1)),
    ),
    DivergingStep(
        label="R21 PART 9 the .clinerules/workflows/ migration",
        step="PART 9: the migration from `.clinerules/workflows/`",
        branch=texts.UNTRACKED_ONLY,
        names=(".kiro/hooks/", ".clinerules/workflows/ is not deleted", FILES_PRESERVED),
        criterion=AC_4_1,
    ),
    DivergingStep(
        label="R22 PARTS 10, 11 the spec templates and the settings",
        step="PARTS 10, 11: `.kiro/specs/templates/`, `.vscode/settings.json`, `.kiro/settings.json`",
        branch=texts.UNTRACKED_ONLY,
        criterion=AC_4_1,
    ),
    DivergingStep(
        label="R23 PART 12 the docs and the memory tools",
        step=(
            "PART 12: the docs, `test/test_instruction_corpus_budget.py`, `scripts/memory_compile.py`, the "
            "`.gitattributes` union lines, the `framework_install.py adopt` lock, the `@compile-memory` run"
        ),
        branch=texts.UNTRACKED_ONLY,
        names=("no .gitattributes line is written", "@compile-memory edits no tracked file"),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R24 PART 13 the marker",
        step="PART 13: the marker",
        branch=texts.UNTRACKED_ONLY,
        names=(f'{KIRO_MARKER_COMMAND} --line "{MARKER_FIELDS}"',),
        criterion=AC_3_1,
    ),
    DivergingStep(
        label="R25 PART 13 checklist items 3, 5a",
        step="PART 13 checklist items 3 and 5a's pre-push sentence",
        branch=texts.SHIPPED_COMMAND,
        names=(
            "setup_hooks.py",
            "exited 0",
            "git config --get core.hooksPath",
            GIT_COMMON_HOOKS,
            "git config --get push.default",
            "checks no tracked file",
            "makes no commit",
            LEFT_OUT,
        ),
        criterion=CRITERIA_SEPARATOR.join((AC_2_1, AC_2_6)),
    ),
    DivergingStep(
        label="R26 PART 13 checklist items 4, 5",
        step="PART 13 checklist items 4, 5",
        branch=texts.UNTRACKED_ONLY,
        names=(ISSUE_180, "scripts/", texts.BANDIT_FINDING, "reverts both", texts.ADDOPTS, LEFT_OUT),
        criterion=AC_2_6,
    ),
    DivergingStep(
        label="R27 PART 13 checklist items 5b, 12, 11's post-deploy clause",
        step="PART 13 checklist items 5b, 12 and item 11's post-deploy clause",
        branch=texts.SKIPPED,
        names=(ISSUE_196,),
        criterion=AC_2_8,
    ),
)


def _rows_for(*, step: str) -> list[list[str]]:
    """The rows of Rule 8's table whose step cell, in plain form, is ``step`` in plain form."""
    plain = texts._plain(text=step)
    return [
        row for row in texts._table_rows(section=RULE_8_SECTION) if len(row) == texts.TABLE_CELLS and row[0] == plain
    ]


@pytest.mark.parametrize(
    argnames="diverging", argvalues=DIVERGING_STEPS, ids=[diverging.label for diverging in DIVERGING_STEPS]
)
def test_rule_8_has_a_row_for_each_diverging_step(diverging: DivergingStep) -> None:
    rows = _rows_for(step=diverging.step)
    assert len(rows) == 1, (
        f"{AC_2_4}: {len(rows)} rows of {RULE_8_SECTION.where}'s table have the step cell "
        f"{texts._plain(text=diverging.step)!r}, expected exactly one"
    )
    step, branch = rows[0]
    gaps = [] if branch.lower().startswith(diverging.branch) else [f"does not start with {diverging.branch!r}"]
    gaps.extend(texts._missing(text=branch, phrases=diverging.names))
    assert not gaps, (
        f"{diverging.criterion}: the row {step!r} of {RULE_8_SECTION.where}'s table has the branch cell {branch!r}:\n"
        + LINE_FEED.join(gaps)
    )


CAPABILITIES_SENTENCE = (
    "lacks capabilities",
    "not yet available",
    f"update of this install ({ISSUE_195})",
)
# Issue #196 AC-6.5: the capabilities sentence names the update of this install alone, since issue #196 provides the
# Kiro work session; ``SKIP_ISSUES`` keeps #196 for the ``skipped: #196`` rows (issue #196 DL-007, UB-5).
CAPABILITY_ISSUES = frozenset({195})


def test_rule_8_names_the_capabilities_not_yet_available() -> None:
    holding = [
        sentence
        for sentence in texts._units(text=RULE_8_SECTION.found())
        if not texts._missing(text=sentence, phrases=CAPABILITIES_SENTENCE)
    ]
    assert len(holding) == 1, (
        f"{AC_2_9}: {len(holding)} sentences of {RULE_8_SECTION.where} hold all of {CAPABILITIES_SENTENCE}, expected "
        "exactly one"
    )
    issues = sorted({int(number) for number in texts.ISSUE_RE.findall(string=holding[0])})
    assert issues == sorted(CAPABILITY_ISSUES), (
        f"{AC_2_9}, {ISSUE_196_AC_6_5}: the sentence {holding[0]!r} names the issues {issues}, expected exactly "
        f"{sorted(CAPABILITY_ISSUES)} (design #194 DL-009, issue #196 DL-007)"
    )


DISCLOSURE_SENTENCES = (
    (AC_6_1, ("disclosure question", "one message of Rule 7", "only to a no-commit answer")),
    (
        AC_6_1,
        (
            texts.GET_COMMAND,
            texts.MODE_NO_COMMIT,
            "install_mode.py get --disclosure",
            "unasked",
            "asked without Rule 7's question",
        ),
    ),
    (AC_6_2, (texts.DISCLOSURE_SET_COMMAND, "right after Rule 7's set", "report's Summary names it")),
)


def test_rule_8_asks_the_disclosure_question() -> None:
    blocks = _question_blocks(section=RULE_8_SECTION)
    assert len(blocks) == 1, (
        f"{AC_6_1}: {RULE_8_SECTION.where} holds {len(blocks)} question blocks (a fenced block whose first line asks "
        "a question), expected exactly one"
    )
    gaps = _question_gaps(block=blocks[0], labels=texts.DISCLOSURE_OPTION_LABELS, criterion=AC_6_1)
    question = texts._lines(text=blocks[0])[0]
    if not texts._names(text=question, phrase=texts.DISCLOSE):
        gaps.append(f"{AC_6_1}: the question {question!r} does not name {texts.DISCLOSE!r}")
    gaps.extend(_same_block_gaps(block=blocks[0], source=texts.RULE_8_SECTION, criterion=AC_6_1, asking=texts.DISCLOSE))
    gaps.extend(_holding_gaps(sentences=texts._units(text=RULE_8_SECTION.found()), groups=DISCLOSURE_SENTENCES))
    assert not gaps, _gap_report(where=RULE_8_SECTION.where, gaps=gaps)


def test_rule_8_holds_the_search_bullet() -> None:
    bullet = rule_8_search_bullet()
    gaps = []
    items = texts.BULLET_BOUNDARY_RE.split(string=bullet.strip())
    if len(items) != 1 or not items[0].startswith(texts.OPTION_MARK):
        gaps.append(f"{AC_4_2}: the search bullet is not one bullet opening with {texts.OPTION_MARK!r}: {bullet!r}")
    rows = _rows_for(step=R18_STEP)
    if len(rows) != 1 or not texts._names(text=rows[0][1], phrase=NATIVE_TOOLS_STEERING):
        gaps.append(
            f"{AC_4_2}: the rows {rows} of step {R18_STEP!r}: expected one whose branch names {NATIVE_TOOLS_STEERING!r}"
        )
    assert not gaps, _gap_report(where=RULE_8_SECTION.where, gaps=gaps)


# #231 AC-4: the remedy's command takes its entry from a file under `tmp/` with `--entries-file`, never as an argument.
STEP_A_REMEDY_FILE_COMMAND = f"{STEP_A_REMEDY_COMMAND} {texts.ENTRIES_FILE_OPTION} <file>"
STEP_A_REMEDY_SENTENCES = (
    (
        CRITERIA_SEPARATOR.join((AC_2_7, AC_4_OF_231)),
        (
            STEP_A_OPENING,
            "add an anchored entry",
            "exclude file",
            "/<path>",
            "a file under tmp/",
            "excluded as /tmp",
            STEP_A_REMEDY_FILE_COMMAND,
            "never to .gitignore",
        ),
    ),
    (AC_2_7, ("Verify git status no longer lists it",)),
)


def test_rule_8_holds_the_step_a_remedy() -> None:
    sentences = texts._units(text=rule_8_step_a_remedy())
    gaps = _holding_gaps(sentences=sentences, groups=STEP_A_REMEDY_SENTENCES)
    if not any(texts._affirms(sentence=sentence, phrase=STEP_A_REMEDY_COMMAND) for sentence in sentences):
        gaps.append(
            f"{AC_2_7}: no sentence names {STEP_A_REMEDY_COMMAND!r} with none of {texts.NEGATIONS} in the clause "
            "before it"
        )
    assert not gaps, _gap_report(where=f"{RULE_8_SECTION.where}, Step A's remedy", gaps=gaps)


# --- AC-2.7, UB-1: Part 6.2 copies the mode script in every install ------------------------------------------------

SETTINGS_BULLET = f"- {texts.SETTINGS_INSTALLED}:"
MODE_SCRIPT_BULLET = f"- {texts.SCRIPT_INSTALLED}:"
SHIPPED_MODE_SCRIPT = f"- {texts.SCRIPT_INSTALLED}"
COPY_PHRASES = (
    "copy from",
    texts.SCRIPT_SOURCE,
    "in every install",
    texts.SETTINGS_INSTALLED,
    "Rules 7 and 8",
    "scripts/run_checks.py",
    "scripts/run_tests.py",
    "install mode",
)
SHIPPED_PHRASES = ("always", "Rules 7 and 8", "PART 6.2")


def _part_6_2_gaps() -> list[str]:
    """What Part 6.2 lacks: one mode-script bullet, right after the settings accessor's, copying in every install."""
    bullets = _bullets(text=PART_6_2_SECTION.found())
    copying = _opening_indexes(bullets=bullets, opening=MODE_SCRIPT_BULLET)
    if len(copying) != 1:
        return [f"{AC_2_7}: {len(copying)} bullets of Part 6.2 open with {MODE_SCRIPT_BULLET!r}, expected exactly one"]
    gaps = [f"{AC_2_7}: its bullet {gap}" for gap in texts._missing(text=bullets[copying[0]], phrases=COPY_PHRASES)]
    if _opening_indexes(bullets=bullets, opening=SETTINGS_BULLET) != [copying[0] - 1]:
        gaps.append(f"{UB_1}: its bullet is not the one right after the one bullet that opens with {SETTINGS_BULLET!r}")
    return gaps


def _shipped_python_gaps() -> list[str]:
    """What "Shipped Python referenced by this prompt" lacks: one bullet listing the mode script, always."""
    bullets = _bullets(text=SHIPPED_PYTHON_SECTION.found())
    listing = _opening_indexes(bullets=bullets, opening=SHIPPED_MODE_SCRIPT)
    if len(listing) != 1:
        return [f"{AC_2_7}: {len(listing)} bullets of Shipped Python open with {SHIPPED_MODE_SCRIPT!r}, expected one"]
    return [
        f"{AC_2_7}: its Shipped Python bullet {gap}"
        for gap in texts._missing(text=bullets[listing[0]], phrases=SHIPPED_PHRASES)
    ]


def test_part_6_2_copies_the_mode_script() -> None:
    gaps = _part_6_2_gaps() + _shipped_python_gaps()
    assert not gaps, _gap_report(where=f"{SETUP_KIRO} Part 6.2 and Shipped Python", gaps=gaps)


# --- AC-3.1, AC-2.5, AC-2.9, AC-1.5, AC-6.2: PART 13 writes the Kiro marker, checks the status, reports the mode -----

MARKER_SENTENCE = (KIRO_MARKER, MARKER_FIELDS)
NO_COMMIT_MARKER_SENTENCE = (texts.NO_COMMIT_MODE, KIRO_MARKER_COMMAND, texts.RULE_8_NAME)


def test_part_13_writes_the_kiro_marker_in_the_no_commit_mode() -> None:
    raw = PART_13_OPENING_SECTION.found()
    sentences = texts._units(text=raw)
    marker = _holding_indexes(sentences=sentences, phrases=MARKER_SENTENCE)
    no_commit = _holding_indexes(sentences=sentences, phrases=NO_COMMIT_MARKER_SENTENCE)
    gaps = []
    if len(marker) != 1:
        gaps.append(f"{AC_3_1}: {len(marker)} sentences hold all of {MARKER_SENTENCE}, expected one, the marker's")
    if len(no_commit) != 1:
        gaps.append(f"{AC_3_1}: {len(no_commit)} sentences hold all of {NO_COMMIT_MARKER_SENTENCE}, expected one")
    elif len(marker) == 1 and no_commit != [marker[0] + 1]:
        gaps.append(f"{AC_3_1}: the sentence holding {NO_COMMIT_MARKER_SENTENCE} is not the one after the marker's")
    if texts._names(text=texts._plain(text=raw), phrase=CLAUDE_DIR):
        gaps.append(f"{AC_3_1}: names {CLAUDE_DIR!r}")
    assert not gaps, _gap_report(where=PART_13_OPENING_SECTION.where, gaps=gaps)


def _checklist_items() -> list[str]:
    """The items of PART 13's Verification checklist, each from its number to the next item's, as written."""
    checklist = CHECKLIST_SECTION.found()
    starts = [match.start() for match in texts.CHECKLIST_ITEM_RE.finditer(string=checklist)]
    return [checklist[start:end] for start, end in zip(starts, [*starts[1:], len(checklist)])]


def _item_14() -> tuple[str, str]:
    """PART 13's checklist item 14 as written, and the item before it (empty where it is the first)."""
    items = _checklist_items()
    numbered = [index for index, item in enumerate(items) if item.startswith(ITEM_14)]
    assert len(numbered) == 1, (
        f"{AC_2_9}: {len(numbered)} items of {CHECKLIST_SECTION.where} open with {ITEM_14!r}, expected exactly one"
    )
    index = numbered[0]
    return items[index], (items[index - 1] if index else "")


def _item_14_text() -> str:
    return _item_14()[0]


ITEM_14_PHRASES = (
    "No-commit mode",
    texts.RULE_8_NAME,
    texts.STATUS_COMMAND,
    "prints nothing",
    "has no entry",
    texts.EXCLUDE_COMMAND,
    "check run again",
    "re-included",
    ".gitignore",
    "setup deletes that file",
    FILES_PRESERVED,
    "no item checks that a file is tracked or committed",
)


def test_part_13_item_14_checks_the_status() -> None:
    item, previous = _item_14()
    gaps = [f"{AC_2_9}: item 14 {gap}" for gap in texts._missing(text=texts._plain(text=item), phrases=ITEM_14_PHRASES)]
    if not previous.startswith(ITEM_13):
        gaps.append(f"{AC_2_9}: item 14 follows {previous.partition(LINE_FEED)[0]!r}, expected item 13")
    assert not gaps, _gap_report(where=CHECKLIST_SECTION.where, gaps=gaps)


MIGRATION_DATE_BULLET = "- Migration date:"
SUMMARY_BULLETS = (
    (
        AC_1_5,
        "- Install mode:",
        (texts.MODE_COMMITTED, texts.MODE_NO_COMMIT, "asked", "recorded", "not a git repository"),
    ),
    (AC_6_2, "- Disclosure answer:", ("required", "not-required", "unasked", "none: committed install")),
    (AC_2_9, "- Skipped in the no-commit mode:", (texts.RULE_8_NAME, "not yet available", "issue")),
)


def test_the_summary_names_mode_disclosure_and_skips() -> None:
    bullets = _bullets(text=SUMMARY_SECTION.found())
    dates = _opening_indexes(bullets=bullets, opening=MIGRATION_DATE_BULLET)
    assert len(dates) == 1, (
        f"{SUMMARY_SECTION.where}: {len(dates)} bullets open with {MIGRATION_DATE_BULLET!r}, expected exactly one"
    )
    following = bullets[dates[0] + 1 :]
    gaps = []
    for offset, (criterion, opening, phrases) in enumerate(SUMMARY_BULLETS):
        bullet = following[offset] if offset < len(following) else ""
        if not bullet.lower().startswith(opening.lower()):
            gaps.append(
                f"{criterion}: bullet {offset + 1} after {MIGRATION_DATE_BULLET!r} is {bullet!r}, expected one that "
                f"opens with {opening!r}"
            )
            continue
        gaps.extend(
            f"{criterion}: the {opening!r} bullet {gap}" for gap in texts._missing(text=bullet, phrases=phrases)
        )
    assert not gaps, _gap_report(where=SUMMARY_SECTION.where, gaps=gaps)


# --- UB-1: the committed install writes 8.37, 9.4 and Part 2.3 as today (a guard) ----------------------------------


def _part_9_4_step_a() -> str:
    return step_a_paragraph(block=part_9_4_block())


@dataclass(frozen=True)
class KeptWording:
    """A text the committed install writes unchanged: what it still holds and what it still lacks."""

    label: str
    text: Callable[[], str]
    holds: tuple[str, ...]
    lacks: tuple[str, ...] = ()


KEPT_WORDING = (
    KeptWording(label="8.37", text=part_8_37_block, holds=("Search with the search tools",), lacks=("git grep",)),
    KeptWording(label="9.4 Step A", text=_part_9_4_step_a, holds=("add an entry to .gitignore",)),
    KeptWording(label="Part 2.3", text=PART_2_3_SECTION.found, holds=("git config --local core.hooksPath .githooks",)),
)


@pytest.mark.parametrize(argnames="kept", argvalues=KEPT_WORDING, ids=[kept.label for kept in KEPT_WORDING])
def test_the_committed_install_keeps_its_wording(kept: KeptWording) -> None:
    plain = texts._plain(text=kept.text())
    gaps = texts._missing(text=plain, phrases=kept.holds) + texts._named(text=plain, phrases=kept.lacks)
    assert not gaps, (
        f"{UB_1}: {SETUP_KIRO} {kept.label} is not the committed install's text, which the no-commit mode leaves as "
        "written (design #194 DL-011):\n" + LINE_FEED.join(gaps)
    )


# --- AC-1.1 to AC-1.3, AC-2.6, AC-2.9: Rules 7 and 8 and item 14 keep their reviewed text --------------------------

# The folded form of Rule 7 (design D4), Rule 8 (D5, its table one line per row R1 to R27) and PART 13 item 14 (D7):
# the whole section with its fenced blocks and backticks. The checks above sample phrases; these pin the text, so a
# rewording that reverses an obligation of AC-2.6 or AC-2.9 cannot pass (design DL-017). Issue #196 restates Rule 8's
# PART 8A row (its design C3 clause) and its capabilities sentence (its design C7, AC-6.4, AC-6.5).
RULE_7_TEXT = (
    "### Rule 7: The install mode Right after Rule 6's pin and export, and before anything is written in the target's "
    "working tree or git directory, read the install state from the target root. Where `git rev-parse "
    "--is-inside-work-tree` does not print `true`, the target is no git repository: `get` is not run, the committed "
    "install is taken, unasked, and no record is written. Otherwise run `python "
    "<staging>/src/payload/scripts/install_mode.py get` from the target root. It prints `committed`, `no-commit` or "
    "`not-installed`; a target that holds `.kiro/FRAMEWORK_COMMIT` and no record reads as `committed`. - `committed` "
    "or `no-commit`: ask nothing and apply that mode. - `not-installed`: ask the question below, in the five-line "
    "shape of `continuous-work.md` (Part 8.33), in one message with Rule 6's question when that is asked too and with "
    "Rule 8's disclosure question; write nothing in the target's working tree or git directory until it is answered; "
    "then run `python <staging>/src/payload/scripts/install_mode.py set --mode <answer>` from the target root before "
    "any other write. - Any other non-zero exit of `get` stops setup before any write, its standard error quoted in "
    "the report. ``` How should the framework be installed in this repository? - committed (Recommended): its files "
    "are committed here and shared with everyone who clones the repository. - no-commit: its files stay in this clone "
    "only, hidden by the clone's exclude file; nothing is committed. ``` The Migration Report's Summary names the "
    "install mode and how it was reached: asked, recorded, or not a git repository."
)
RULE_8_TEXT = (
    "### Rule 8: The no-commit mode In the no-commit mode only, this rule governs every Part the way Rule 1 does; no "
    "Part's own text changes for it. Every `install_mode.py` command setup runs under this rule and in PART 13 runs as "
    "`python <staging>/src/payload/scripts/install_mode.py <command>` from the target root, as in Rule 7. Each "
    "diverging step in the table takes exactly one of these branches: - **untracked only**: the file is written only "
    "where the target does not track its path, its entry written with `install_mode.py exclude` before the file. - "
    "**shipped command**: a command the framework ships performs the step without a commit. - **skipped: #N**: the "
    "step does not run, and the report names it with issue N. Every path is excluded before the Part that creates it "
    "writes it, by `install_mode.py exclude` with entries anchored by a leading `/`: - `/.kiro` covers everything "
    "setup writes under `.kiro/`; - `venv/`, `tmp/` and `credentials/` take one entry each: `/venv`, `/tmp`, "
    "`/credentials`; - every other file setup creates takes its own entry (`/scripts/run_tests.py`, "
    "`/config/framework.json`, `/.vscode/settings.json`), so a directory the target may use itself (`scripts/`, "
    "`test/`, `docs/`, `config/`, `src/`, `.vscode/`) is never hidden whole; - Part 1 creates no empty directory: a "
    "directory appears when a later Part writes a file into it; - of PART 3's lines, only those that match what setup "
    "or a tool it installs writes go to the exclude file as written (such as `__pycache__/`, `*.py[cod]`, `venv/`, the "
    "tool caches, `/reports/`, `tmp/`, `credentials/*`); the `!` lines and the build-output and root-directory lines "
    "(`build/`, `dist/`, `/lib/`, `/var/`, the `cdk/` lines and their kind) are left out. Every `install_mode.py "
    'exclude` setup runs (the list above, the "PART 3: `.gitignore` lines" row, PART 13 item 14) takes its entries '
    "from a file under `<staging>`, one entry per line, with `--entries-file <file>`, never as arguments, because on "
    "Windows Kiro's default terminal can be Git Bash, which rewrites an argument that starts with `/` into a Windows "
    "path (msys2.org/docs/filesystem-paths/), the rule `clients/common/docs/wrapper-text.md` § 4 gives the wrappers' "
    "file options; `exclude` refuses an entry so rewritten and writes nothing, and setup stops before that Part "
    "writes. No entry is written to the "
    "global excludes file (`core.excludesFile`), whose paths Kiro's read tool refuses (kiro.dev/docs/kiroignore/). The "
    "kept lines also cover what the tools generate, such as the `scripts/__pycache__/` a script's own import writes; "
    "PART 13 item 14 catches a path setup created without an entry. | Diverging step | No-commit branch | |---|---| | "
    "Rule 1: a merge into a file the target tracks | untracked only: a tracked path is not written, and a file the "
    'target\'s `.gitignore` re-includes is deleted at PART 13 item 14; "Files preserved (existing)" lists both | | '
    "Part 0.1: `.kiro/settings/mcp.json` | untracked only | | Part 1: the directory tree | untracked only: no empty "
    "directory is created | | Part 1: the migration from Cline / Amazon Q | untracked only: the destinations under "
    '`.kiro/` are written; `.clinerules/` and `.amazonq/` are not deleted, and "Files preserved (existing)" lists them '
    '| | Parts 2.1, 4.2: `pip install -e ".[dev,cdk]"` and `pyproject.toml` | untracked only: `pyproject.toml` is not '
    'written; the check tools go into `venv/` by name, `python -m pip install ruff mypy "bandit[toml]" detect-secrets '
    "pytest pytest-xdist`, with `pytest-cov` where the target's pytest `addopts` carries `--cov`, and "
    "`scripts/run_checks.py` and `scripts/run_tests.py` take the target's own configuration (#180) | | Part 2.2 items "
    "1, 2, 4: `.pre-commit-config.yaml`, `.githooks/` with its moved hooks, index mode, `.gitattributes` rule and "
    "commit, `.secrets.baseline` | shipped command: Part 2.3's `python scripts/setup_hooks.py --hook-source "
    "<staging>/templates/githooks` places the hooks in `<git common dir>/framework-hooks/`; no "
    "`.pre-commit-config.yaml`, `.githooks/`, `.gitattributes` line or `.secrets.baseline` is written, and nothing is "
    "moved out of `.git/hooks` | | Part 2.2 item 3: the check scripts | untracked only | | Part 2.2 item 5, Part 6.4: "
    "the `README.md` notes | untracked only: `README.md` is not written | | Part 2.3: `core.hooksPath` | shipped "
    "command: `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks`, run from the target root, "
    "sets the local `core.hooksPath` to the absolute `<git common dir>/framework-hooks` and records the value it "
    "replaced, and sets the local `push.default` to `nothing`; the framework hooks run that value's hooks (else "
    "`.git/hooks`) first, and the pre-push hook refuses a push whose new commits add or change a path an anchored "
    "entry of the exclude file hides (#176) | | PART 3: `.gitignore` lines | untracked only: the lines the entry rule "
    "above keeps, written to the exclude file with `install_mode.py exclude` | | Part 4.1: the migration of legacy "
    "dependency files | untracked only: nothing is migrated: `pyproject.toml` is not written, and no legacy file, "
    "document, CI file, Makefile or Dockerfile is edited or deleted | | PART 5: `config/aws_accounts.json.template`, "
    "`config/aws_accounts.json`, `src/aws_config.py` | untracked only: a tracked `src/aws_config.py` is not edited | | "
    "Part 6.2: the copies (`scripts/install_mode.py` among them), the credential stubs, `set update.mode`, the GitLab "
    "keys and `record-source` into `config/framework.json` | untracked only | | Part 6.2: `framework_update_issue.py "
    "labels` | skipped: #195 | | PART 6.1 (scoped temp): the reaper, its test, `tmp/os-temp`, a wrapper script | "
    "untracked only | | Parts 7.0 to 7.4: the CI jobs | skipped: #196 | | Part 7.5: the steward, its workflows, the "
    "delivery keys of `config/framework.json`, the labels, the bootstrap pull requests | skipped: #196 | | PART 8: the "
    "steering files and 8.25's `docs/ci-capacity-ladder.md` | untracked only: `native-tools-over-shell.md` (8.37) "
    "holds the search bullet below | | PART 8A: `.kiro/agents/`, `.kiro/specs/_workflow/phases/`, `.kiro/docs/`, "
    "`.kiro/hooks-bin/`, `.kiro/prompts/` | untracked only: a tracked `.kiro/hooks-bin/*.sh` is not deleted, and "
    "`.kiro/agents/issue-work-orchestrator.json` is written without the `\\\\.gitignore` entry of its "
    "`toolsSettings.write.allowedPaths` | | PART "
    "9: `.kiro/hooks/` and `git-workflow-shared.md` (9.4) | untracked only: 9.4's Step A holds the remedy below | | "
    "PART 9: the migration from `.clinerules/workflows/` | untracked only: the hooks are written under `.kiro/hooks/`; "
    '`.clinerules/workflows/` is not deleted, and "Files preserved (existing)" lists it | | PARTS 10, 11: '
    "`.kiro/specs/templates/`, `.vscode/settings.json`, `.kiro/settings.json` | untracked only | | PART 12: the docs, "
    "`test/test_instruction_corpus_budget.py`, `scripts/memory_compile.py`, the `.gitattributes` union lines, the "
    "`framework_install.py adopt` lock, the `@compile-memory` run | untracked only: no `.gitattributes` line is "
    "written, and `@compile-memory` edits no tracked file | | PART 13: the marker | untracked only: `install_mode.py "
    'marker --client kiro --line "<pinned framework sha> <YYYY-MM-DD> <release tag>"` | | PART 13 checklist items 3 '
    "and 5a's pre-push sentence | shipped command: item 3 checks that Part 2.3's `setup_hooks.py` exited 0, that `git "
    "config --get core.hooksPath` prints the absolute `<git common dir>/framework-hooks` and that `git config --get "
    "push.default` prints `nothing`; it checks no tracked file, no commit and no pre-commit stage, and makes no "
    "commit; item 5a's pre-push sentence is left out, because the push reads no marker | | PART 13 checklist items 4, "
    "5 | untracked only: run as written on the target's own configuration (#180); item 4 seeds its two failures in two "
    "framework files under `scripts/`, a lint error and a bandit finding, and reverts both; item 5's `addopts` bullet "
    "is left out | | PART 13 checklist items 5b, 12 and item 11's post-deploy clause | skipped: #196 | The pre-push "
    "hook's guard does not cover a person's `git push --no-verify`, a push from another clone, a `core.hooksPath` that "
    "no longer names the framework hook directory, or a file hidden only by an unanchored or glob line, such as "
    "`scripts/__pycache__/`. The no-commit mode also lacks capabilities that are no step of this prompt, and the "
    "report names each as not yet available: the update of this install (#195). **The "
    "disclosure question**, in the five-line shape of `continuous-work.md` (Part 8.33), goes in the one message of "
    "Rule 7 when Rule 7 asks the install-mode question, and applies only to a `no-commit` answer. Where Rule 7's "
    "`install_mode.py get` prints `no-commit` and `install_mode.py get --disclosure`, run the same way, prints "
    "`unasked`, it is asked without Rule 7's question, in one message with Rule 6's question where that is asked too. "
    "The answer is recorded with `install_mode.py set --mode no-commit --disclosure <answer>` right after Rule 7's "
    "`set`, or, where Rule 7 runs none, before any other write, and the report's Summary names it. The wrappers read "
    "it: `create-pr` and `mr create` open no pull request while it is `required` or `unasked`; the framework writes no "
    "disclosure. ``` Does this repository require contributors to disclose AI-assisted work in their pull requests? - "
    "required (Recommended): each work session stops before its push; you disclose and open the pull request by hand. "
    "- not-required: each work session pushes its branch and opens the pull request itself. ``` **The search bullet.** "
    '`native-tools-over-shell.md` (8.37) holds this bullet right after its "Search with the search tools" bullet: '
    "```markdown - This clone is a no-commit install: Kiro's grep and glob tools skip every path the clone's exclude "
    "file (`info/exclude` in the git common directory) hides, `.kiro/` included. Read such a path by its path with the "
    "read tool. Search a framework path the install wrote (`.kiro`, a file under `scripts/`) with the shell, the one "
    "search this rule leaves to the shell, naming that path, never `.` and never `credentials/`: `git grep --untracked "
    "--no-exclude-standard -n -e <pattern> -- <framework path>`. ``` **Step A's remedy.** In `git-workflow-shared.md` "
    "(9.4), Step A's paragraph \"For each file that doesn't belong, add an entry to .gitignore (preserve existing). "
    "Verify `git status` no longer lists ignored files.\" reads: ```markdown For each file that doesn't belong, add an "
    "anchored entry for it to the clone's exclude file, never to `.gitignore`, which the target tracks: write "
    "`/<path>` to a file under `tmp/` (excluded as `/tmp`), one entry per line, and run `python "
    "scripts/install_mode.py exclude --entries-file <file>`. Verify `git status` no longer lists it. ```"
)
ITEM_14_TEXT = (
    "14. **No-commit mode** (Rule 8) — `git status --porcelain --untracked-files=all` prints nothing (it lists one "
    "line per untracked file, whatever the clone's `status.showUntrackedFiles`). A path it lists that setup created "
    "and that has no entry is excluded with `install_mode.py exclude` and the check run again; a file setup created "
    "that it still lists once its entry is present is re-included by a `!` line of the target's `.gitignore`, whose "
    "lines take precedence over the exclude file's (git-scm.com/docs/gitignore), so setup deletes that file and "
    '"Files preserved (existing)" lists its path, as Rule 8\'s Rule 1 row lists a tracked path. In this mode no item '
    "checks that a file is tracked or committed (Rule 8)."
)
RULE_6_STAGING_TEXT = (
    "Pin the framework as `prompts/update.txt` step 1 does: its newest release, the highest `vYYYY.MM.DD[.N]` tag the "
    "framework's `origin` lists, exported once into a staging directory (in an update, the release step 1 pinned). The "
    "staging directory, `<staging>` below, is a new directory created for this setup that only the operator can write, "
    "outside the target's working tree and git directory: `tempfile.mkdtemp`, given a `dir` outside the target that "
    "only the operator can write, where `tempfile.gettempdir()` lies inside it "
    "(docs.python.org/3/library/tempfile.html). Read this prompt and every framework file it installs from that "
    "export, never from the framework's working tree. PART 13 records the release in the marker."
)
MODE_SCRIPT_BULLET_TEXT = (
    "- `scripts/install_mode.py`: copy from `src/payload/scripts/install_mode.py` in every install, with "
    "`scripts/framework_settings.py`: the mode script Rules 7 and 8 run from the staging export, through which "
    "`scripts/run_checks.py` and `scripts/run_tests.py` read the install mode; it imports `framework_settings.py`, "
    "`framework_update_check.py` and `suite_semaphore.py` from its own directory."
)
STAGING_DIRECTORY = "staging directory"


def _rule_6_staging_paragraph() -> str:
    """The one paragraph of Rule 6 that names the staging directory, as written."""
    paragraphs = [
        paragraph
        for paragraph in RULE_6_SECTION.found().split(sep=texts.PARAGRAPH_BREAK)
        if texts._names(text=texts._plain(text=paragraph), phrase=STAGING_DIRECTORY)
    ]
    assert len(paragraphs) == 1, (
        f"{AC_1_1}: {len(paragraphs)} paragraphs of {RULE_6_SECTION.where} name {STAGING_DIRECTORY!r}, expected one"
    )
    return paragraphs[0]


def _mode_script_bullet() -> str:
    """The one top-level bullet of Part 6.2 that opens with ``- scripts/install_mode.py:``, as written."""
    bullets = [
        bullet
        for bullet in texts.BULLET_BOUNDARY_RE.split(string=PART_6_2_SECTION.found())
        if texts._plain(text=bullet).lower().startswith(MODE_SCRIPT_BULLET.lower())
    ]
    assert len(bullets) == 1, (
        f"{AC_2_7}: {len(bullets)} bullets of {PART_6_2_SECTION.where} open with {MODE_SCRIPT_BULLET!r}, expected one"
    )
    return bullets[0]


# Two sentences pinned in plain form, backticks dropped, as ``texts._units`` cuts them.
RULE_6_ONE_MESSAGE_TEXT = "When Rule 7 asks the install-mode question, both questions go in one message."
NO_COMMIT_MARKER_TEXT = (
    "In the no-commit mode the marker is written with install_mode.py marker --client kiro (Rule 8)."
)
RULE_6_ONE_MESSAGE = (texts.ONE_MESSAGE, texts.RULE_7_NAME)


def _one_sentence(*, section: Any, phrases: tuple[str, ...], criterion: str) -> str:
    """The one sentence of ``section``, in plain form, that names every phrase."""
    sentences = texts._units(text=section.found())
    holding = _holding_indexes(sentences=sentences, phrases=phrases)
    assert len(holding) == 1, (
        f"{criterion}: {len(holding)} sentences of {section.where} hold all of {phrases}, expected one"
    )
    return sentences[holding[0]]


def _rule_6_one_message_sentence() -> str:
    return _one_sentence(section=RULE_6_SECTION, phrases=RULE_6_ONE_MESSAGE, criterion=AC_1_4)


def _no_commit_marker_sentence() -> str:
    return _one_sentence(section=PART_13_OPENING_SECTION, phrases=NO_COMMIT_MARKER_SENTENCE, criterion=AC_3_1)


@dataclass(frozen=True)
class ReviewedText:
    """One text whose folded form is pinned: where it is, how it is cut, its reviewed text and the design section."""

    label: str
    where: str
    found: Callable[[], str]
    reviewed: str
    constant: str
    design: str
    criteria: str


REVIEWED_TEXTS = (
    ReviewedText(
        label="Rule 7",
        where=RULE_7_SECTION.where,
        found=RULE_7_SECTION.found,
        reviewed=RULE_7_TEXT,
        constant="RULE_7_TEXT",
        design="D4",
        criteria=CRITERIA_SEPARATOR.join((AC_1_1, AC_1_2, AC_1_3)),
    ),
    ReviewedText(
        label="Rule 8",
        where=RULE_8_SECTION.where,
        found=RULE_8_SECTION.found,
        reviewed=RULE_8_TEXT,
        constant="RULE_8_TEXT",
        design="D5",
        criteria=CRITERIA_SEPARATOR.join((AC_2_6, AC_2_9, AC_4_OF_231)),
    ),
    ReviewedText(
        label="PART 13 item 14",
        where=f"{CHECKLIST_SECTION.where} item 14",
        found=_item_14_text,
        reviewed=ITEM_14_TEXT,
        constant="ITEM_14_TEXT",
        design="D7",
        criteria=AC_2_9,
    ),
    ReviewedText(
        label="Rule 6 staging paragraph",
        where=f"{RULE_6_SECTION.where} staging paragraph",
        found=_rule_6_staging_paragraph,
        reviewed=RULE_6_STAGING_TEXT,
        constant="RULE_6_STAGING_TEXT",
        design="D3",
        criteria=CRITERIA_SEPARATOR.join((AC_1_1, UB_3)),
    ),
    ReviewedText(
        label="Part 6.2 mode-script bullet",
        where=f"{PART_6_2_SECTION.where} mode-script bullet",
        found=_mode_script_bullet,
        reviewed=MODE_SCRIPT_BULLET_TEXT,
        constant="MODE_SCRIPT_BULLET_TEXT",
        design="D6",
        criteria=CRITERIA_SEPARATOR.join((AC_2_7, UB_1)),
    ),
    ReviewedText(
        label="Rule 6 one-message sentence",
        where=f"{RULE_6_SECTION.where} one-message sentence",
        found=_rule_6_one_message_sentence,
        reviewed=RULE_6_ONE_MESSAGE_TEXT,
        constant="RULE_6_ONE_MESSAGE_TEXT",
        design="D3",
        criteria=AC_1_4,
    ),
    ReviewedText(
        label="PART 13 no-commit marker sentence",
        where=f"{PART_13_OPENING_SECTION.where} no-commit marker sentence",
        found=_no_commit_marker_sentence,
        reviewed=NO_COMMIT_MARKER_TEXT,
        constant="NO_COMMIT_MARKER_TEXT",
        design="D7",
        criteria=AC_3_1,
    ),
)


def _reviewed_text_report(*, reviewed: ReviewedText, found: str) -> str:
    reviewed_sentence, found_sentence = texts._first_differing_sentences(reviewed=reviewed.reviewed, found=found)
    return LINE_FEED.join(
        (
            f"{reviewed.criteria}: {reviewed.where} is not the text reviewed against design #194 {reviewed.design} "
            f"({reviewed.constant}). The text is the contract: re-review the change against design #194 "
            f"{reviewed.design} and update {reviewed.constant}.",
            f"first differing sentence, reviewed: {reviewed_sentence!r}",
            f"first differing sentence, found:    {found_sentence!r}",
        )
    )


@pytest.mark.parametrize(argnames="reviewed", argvalues=REVIEWED_TEXTS, ids=[text.label for text in REVIEWED_TEXTS])
def test_rules_7_8_and_item_14_keep_their_reviewed_text(reviewed: ReviewedText) -> None:
    """Each text of ``REVIEWED_TEXTS``, Rules 7 and 8, item 14 and the sentences DL-023 and DL-024 add, folded, is its
    reviewed constant."""
    found = texts._folded(text=reviewed.found())
    assert found == reviewed.reviewed, _reviewed_text_report(reviewed=reviewed, found=found)


# --- D8: the map's install-mode bullet names the Kiro no-commit install ---------------------------------------------

DESIGN_D8 = "D8"
MAP_SCRIPT_BULLET = f"- {texts.SCRIPT_SOURCE}"
CLIENT_KIRO_OPTION = "--client kiro"
KIRO_E2E_MODULE = "e2e_kiro_no_commit.py"
MAP_KIRO_PHRASES = (KIRO_MARKER, CLIENT_KIRO_OPTION, SETUP_KIRO, KIRO_E2E_MODULE)


def test_the_map_names_the_kiro_no_commit_install() -> None:
    layout = texts.MAP_LAYOUT_SECTION
    bullets = _bullets(text=layout.found())
    naming = _opening_indexes(bullets=bullets, opening=MAP_SCRIPT_BULLET)
    assert len(naming) == 1, (
        f"{DESIGN_D8}: {len(naming)} top-level bullets of {layout.where} open with {MAP_SCRIPT_BULLET!r}, expected "
        "exactly one, the install-mode bullet"
    )
    gaps = [
        f"{DESIGN_D8}: its bullet {gap}" for gap in texts._missing(text=bullets[naming[0]], phrases=MAP_KIRO_PHRASES)
    ]
    assert not gaps, _gap_report(where=f"{layout.where}, the {MAP_SCRIPT_BULLET!r} bullet,", gaps=gaps)
