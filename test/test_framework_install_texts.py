"""The update run drives the installer engine on a project with a lock (issue #168, AC-8.1, AC-9.1 to AC-9.4, UB-3).

On a project with a lock (``config/framework-lock.json``) the update run no longer inventories and copies the files
the lock records by hand: ``prompts/update.txt`` step 4 takes the delta table's rows for them from
``framework_install.py plan --release <tag>``, step 5 opens its writes with ``apply --release <tag>`` in the worktree
and merges each ``changed since install`` path as it merges any file, and steps 2 and 7 read and commit what those
calls produce (AC-9.1, AC-9.2, design D14). Steps 4 and 5 keep today's directions for the assets the lock does not
record (AC-9.3), step 5 keeps its merge rules (UB-3), and both orchestrators' ``## UPDATE`` item 4 name the two calls
(AC-9.4). The project's pre-merge pipeline runs ``verify --offline`` as a check of the ``lint`` group, so the PART 7
pipelines, whose lint job runs that group, need no change (AC-8.1, design D13).

Issue #170 (AC-3.5, UB-7, design D14) adds the ``merge`` category to step 4's sentence, and to step 5, after the paths
``apply`` copies, the paths it merges and the ``conflict`` paths it leaves, which are merged as a ``changed since
install`` path is; the Kiro agent descriptors stay verbatim, and every #168 phrase stays. No added line opens with a
number and a full stop, so each line of ``## Task`` that does opens the next step.

Issue #169 (AC-5, design D12, D13) adds to step 4, after its lock sentences, that a project with no lock whose pinned
release ships the installer's ``layout.json`` is adopted first, in a PR of its own, and that a project holding no
``scripts/framework_install.py`` runs the export's entry script from the worktree's root; and to the DOCUMENTATION part
of each setup prompt (``prompts/setup-claude.txt`` PART 9, ``prompts/setup-kiro.txt`` PART 12) the adoption document's
``cp`` line in the fenced block that opens with ``mkdir -p docs``, and after it the sentence that names ``adopt`` for an
install with no lock. A PART ends at the next ``## PART`` heading, as its markdown templates hold lines that open with
``#``. The adoption document's release path is built from a prefix (``TEMPLATES_DOCS_PREFIX``), as
``test/test_framework_install_layout.py`` builds a path no tracked file holds yet (#170 DL-028), so
``test/test_layout.py`` reads no path in this module that the change adds.

A row is one site, the part of the file the criterion names, and one phrase it must name, or two phrases it must name
in order. A site is found by its cuts, each from opening words that occur once in the text cut so far to the first
line that ends it: the steps of ``prompts/update.txt`` are numbered items of its ``## Task``, and ``## UPDATE`` item 4
is a numbered item of that section, each ending at the next line that opens with ``<digit>. `` or ``#``. Whitespace
runs, line breaks included, fold to one space before matching (the rule of
``test/test_release_install_instructions.py``); a phrase that starts or ends with a word character matches only as a
whole token, so ``lint`` never matches ``linter``.

Run: ``python scripts/run_tests.py test/test_framework_install_texts.py``.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

UPDATE_PROMPT = "prompts/update.txt"
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
ORCHESTRATORS = (ORCHESTRATOR_CLAUDE, ORCHESTRATOR_KIRO)
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"

TEXT_ENCODING = "utf-8"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
LINE_FEED = "\n"
BLANK = " "

# What ends a section: the next line opening a part of the same or a higher level.
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
# A step or item ends at the next line opening a numbered item or a heading (design D14: no added line opens so).
ITEM_END_RE = re.compile(pattern=r"^(?:\d+[a-z]?\. |#)", flags=re.MULTILINE)
# The number of each line that opens a numbered item; the steps of ``## Task`` count up from the first.
ITEM_NUMBER_RE = re.compile(pattern=r"^(\d+[a-z]?)\. ", flags=re.MULTILINE)
FIRST_STEP = 1
# A job of a YAML block ends at the next line that is not indented; a matrix ends at the job's steps.
YAML_TOP_LEVEL_END_RE = re.compile(pattern=r"^\S", flags=re.MULTILINE)
YAML_STEPS_END_RE = re.compile(pattern=r"^[ \t]*steps:", flags=re.MULTILINE)
# A PART of a setup prompt ends at the next PART: the markdown templates inside it hold lines that open with `#`.
PART_END_RE = re.compile(pattern=r"^## PART ", flags=re.MULTILINE)
# A fenced block ends at its closing fence.
FENCE_END_RE = re.compile(pattern=r"^```", flags=re.MULTILINE)

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"

# The opening words each section starts at.
TASK = "## Task"
UPDATE_STEP_2_OPENING = "2. Already current?"
UPDATE_STEP_4_OPENING = "4. Diff before changing anything."
UPDATE_STEP_5_OPENING = "5. First copy"
UPDATE_STEP_7_OPENING = "7. Write the marker"
UPDATE_SECTION = "## UPDATE"
UPDATE_ITEM_4_OPENING = "4. `prompts/update.txt` of `<tag>`"
KIRO_PART_7_1 = "### Part 7.1 — GitLab (`.gitlab-ci.yml`)"
KIRO_PART_7_2 = "### Part 7.2 — GitHub Actions (`.github/workflows/`)"
KIRO_LINT_JOB = "\nlint:\n"
KIRO_MATRIX = "matrix:"
CLAUDE_PART_7 = "## PART 7 — CI / CD WORKFLOW"
CLAUDE_PART_9 = "## PART 9 — DOCUMENTATION"
KIRO_PART_12 = "## PART 12 — DOCUMENTATION"
# The documentation cp block of each DOCUMENTATION part opens with this line (#169 D12).
DOCS_BLOCK_OPENING = "mkdir -p docs\n"

AC_8_1 = "AC-8.1"
AC_9_1 = "AC-9.1"
AC_9_2 = "AC-9.2"
AC_9_3 = "AC-9.3"
AC_9_4 = "AC-9.4"
UB_3 = "UB-3"
AC_3_5_ISSUE_170 = "#170 AC-3.5"
UB_7_ISSUE_170 = "#170 UB-7"
AC_5_ISSUE_169 = "#169 AC-5"

# The engine's two calls as the update run makes them, for the tag step 1 pinned.
PLAN_COMMAND = "`python scripts/framework_install.py plan --release <tag> --source <framework>`"
APPLY_COMMAND = "`python scripts/framework_install.py apply --release <tag> --source <framework>`"

# AC-9.1, D14 step 2: under a lock, no delta is a plan that names only paths left to the merge.
STEP_2_NO_DELTA = (
    "On a project with a lock (`config/framework-lock.json`), no delta means that step 4's `plan` names no path other"
    " than a `changed since install` path that the lock lists as left to the update run's merge, and that the"
    " inventory of the assets the lock does not record finds none."
)
# AC-9.1, D14 step 4: the plan's lines are the delta table's rows for the paths the lock records; #170 D14 names the
# `merge` category among them.
STEP_4_NOT_BY_HAND = (
    "On a project with a lock (`config/framework-lock.json`), the paths the lock records are not inventoried by hand."
)
STEP_4_RUN_PLAN = f"Run {PLAN_COMMAND} for the tag step 1 pinned."
STEP_4_TABLE_ROWS = (
    "Each line it prints is a category (`replace`, `add`, `remove`, `merge` or `changed since install`) and a path,"
    " and those lines are the table's rows for those paths."
)
STEP_4_PLAN_STOPS = "A refusal or error of `plan` stops the update with the reason it printed."
# AC-9.1, D14 step 5: `apply` in the worktree, after the step's first sentence, in place of copying by hand.
STEP_5_FIRST_SENTENCE_END = 'per the "Settings" section\'s item 1.'
STEP_5_NEXT_WRITE = f"On a project with a lock, the next write is {APPLY_COMMAND} in the worktree."
STEP_5_APPLY_WRITES = (
    "It writes every path the plan names `replace` or `add`, deletes every path it names `remove` and writes the lock,"
    " so none of those paths is copied by hand."
)
# #170 AC-3.5, #170 D14 step 5: after the paths copied by hand, `apply` writes each path it merges, names each one it
# leaves as `conflict`, and the update run merges only the conflict paths, as it merges a changed since install path.
STEP_5_MERGE_WRITTEN = (
    "It also writes each path the plan names `merge` that it merges without a conflict, and prints `conflict`, a TAB"
    " and the path for each one it leaves as it was."
)
STEP_5_CONFLICT_MERGED = (
    "In this step a path `apply` merged is not merged by hand; each path it prints as `conflict` is merged as a"
    " `changed since install` path is."
)
# AC-9.1, D14 step 7: `apply` wrote the lock, which is committed no later than the marker.
STEP_7_LOCK_WRITTEN = (
    "A project with a lock does not write the lock here: `apply` wrote `config/framework-lock.json` and"
    " `config/framework-lock.sha256` in step 5, and they are committed no later than the marker."
)
# AC-9.2, D14 step 5: every path changed since install goes to this step's merge.
STEP_5_CHANGED_MERGED = "Each path the plan names `changed since install` is merged as this step describes"
# AC-9.3: steps 4 and 5 keep today's directions, scoped to the assets the lock does not record.
STEP_4_INVENTORY = (
    "Inventory every framework asset in this project and classify it against its canonical source in the export:"
    " up-to-date, missing, outdated, locally customized, relocated (the framework moved it), or obsolete (the"
    " framework no longer has it)."
)
STEP_4_KEEP_TABLE = "Keep the table; it goes into the PR."
STEP_4_UNRECORDED_INVENTORIED = "The assets the lock does not record are inventoried as above."
STEP_5_WORKLIST = "Apply the setup prompt with the delta as your worklist."
STEP_5_UNRECORDED_APPLIED = "the setup prompt is applied to the assets the lock does not record."
# UB-3: step 5's merge rules for a file changed since install.
STEP_5_MIGRATION_AWARE_MERGE = (
    "Its migration-aware merge rule is the update procedure: project-specific values and content are preserved,"
    " conflicts are flagged, relocated assets are installed at the new location before the old copy is removed,"
    " obsolete assets are removed only when nothing references them."
)
STEP_5_VERBATIM_DESCRIPTORS = (
    "ONE kind of asset is taken VERBATIM from the export, never three-way merged: the Kiro agent descriptors under"
    " `clients/kiro/agents/`"
)
STEP_5_STEERING_THREE_WAY = (
    "The Kiro steering copies of kernel rules ARE three-way merged like the Claude rules (base: the framework revision"
    " the project last installed; ours: the project's file; theirs: the export), with the FRONT MATTER taken from the"
    " export (`inclusion: always`, which the Claude rule file lacks)"
)
# AC-9.4, D14 `## UPDATE` item 4: after the delta-table sentence, the table is the plan and step 5 opens with apply.
ITEM_4_DELTA_TABLE = "the delta table its PR carries (step 4)."
ITEM_4_TABLE_IS_PLAN = (
    f"On a project with a lock (`config/framework-lock.json`), that table is the output of {PLAN_COMMAND}"
)
ITEM_4_APPLY_IN_WORKTREE = (
    f"step 5 opens its writes with {APPLY_COMMAND} in the worktree, as update.txt steps 4 and 5 say"
)
ITEM_4_REFUSAL = "a refusal of either stops update.txt, which is item 8's case."
# AC-8.1, D13: the Kiro pipelines run the lint group, and setup-claude PART 7 takes them from the Kiro standard.
KIRO_LINT_SCRIPT = "script: [python scripts/run_checks.py --group lint]"
KIRO_LINT_GROUP = "lint"
KIRO_MATRIX_RUN = "run: python scripts/run_checks.py --group ${{ matrix.group }}"
CLAUDE_IDENTICAL = "Assistant-agnostic and identical to the Kiro standard."
CLAUDE_ONE_COMMAND = "`python scripts/run_checks.py --group <lint|types|security|tests>`"
CLAUDE_COPY_FROM_KIRO = (
    "Kiro Part 7.0–7.2 carries the full GitLab and GitHub Actions YAML for this shape — copy it from there rather"
    " than reconstructing it."
)
# #169 D12: the adoption document, its release path built from a prefix (#170 DL-028, the module docstring).
TEMPLATES_DOCS_PREFIX = "templates/docs/"
DOCS_PREFIX = "docs/"
ADOPTION_DOCUMENT_NAME = "framework-adoption.md"
ADOPTION_DOCUMENT_SOURCE = f"{TEMPLATES_DOCS_PREFIX}{ADOPTION_DOCUMENT_NAME}"
ADOPTION_DOCUMENT_TARGET = f"{DOCS_PREFIX}{ADOPTION_DOCUMENT_NAME}"
SHIPPED_LAYOUT = "src/payload/scripts/framework_installer/layout.json"
# #169 AC-5, D13 step 4, after its lock sentences: a project with no lock is adopted first, in a PR of its own.
STEP_4_ADOPT_FIRST = (
    f"A project with no lock whose pinned release ships `{SHIPPED_LAYOUT}` is adopted first, in a PR of its own, as"
    f" the export's `{ADOPTION_DOCUMENT_SOURCE}` describes, and this update runs after that PR merged."
)
# #169 AC-5, D13 step 4: a project holding no entry script runs the export's, so its first update runs from its lock.
STEP_4_EXPORT_ENTRY_SCRIPT = (
    "Where the project holds no `scripts/framework_install.py`, each `framework_install.py` command of steps 4 and 5"
    " runs as `python <staging>/src/payload/scripts/framework_install.py` from the worktree's root."
)
# #169 D12: the documentation cp block of setup-claude PART 9 and setup-kiro PART 12 installs the adoption document.
ADOPTION_CP_LINE = f"cp {ADOPTION_DOCUMENT_SOURCE} {DOCS_PREFIX}"
# #169 AC-5, D13, after that block: an install with no lock takes its lock with `adopt`.
SETUP_ADOPT_SENTENCE = (
    "An existing install with no `config/framework-lock.json` takes its lock with `framework_install.py adopt`, as"
    f" `{ADOPTION_DOCUMENT_TARGET}` describes."
)


def _read(path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _collapsed(text: str) -> str:
    """The text with each whitespace run, line breaks included, collapsed to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text)


def _phrase_re(phrase: str) -> re.Pattern[str]:
    """``phrase`` as a token: a word character at either end may not continue a longer word or hyphenated name."""
    folded = _collapsed(text=phrase)
    head = TOKEN_HEAD if WORD_CHAR_RE.match(string=folded[0]) else ""
    tail = TOKEN_TAIL if WORD_CHAR_RE.match(string=folded[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=folded) + tail)


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` (which occurs once in the text cut so far) to the first ``end``
    after it.

    With no ``start`` the cut opens at the start of the text; with no ``end`` it runs to the end of the text.
    """

    start: str = ""
    end: re.Pattern[str] | None = None

    def apply(self, *, text: str, where: str) -> str:
        begin = 0
        if self.start:
            assert text.count(self.start) == 1, f"{where}: `{self.start.strip()}` does not occur exactly once"
            begin = text.index(self.start)
        stop = len(text)
        if self.end is not None:
            match = self.end.search(string=text, pos=begin + len(self.start))
            opening = f"`{self.start.strip()}`" if self.start else "the start of the text"
            assert match is not None, f"{where}: nothing ends the section that opens at {opening}"
            stop = match.start()
        return text[begin:stop]


@dataclass(frozen=True)
class Section:
    """One part of one shipped file, found by applying its cuts in order to the whole file."""

    path: str
    label: str
    cuts: tuple[Cut, ...] = ()

    @property
    def where(self) -> str:
        return f"{self.path} ({self.label})"

    def text(self) -> str:
        """The section's text, whitespace folded."""
        text = _read(path=ROOT / self.path)
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        return _collapsed(text=text)


@dataclass(frozen=True)
class Row(ABC):
    """What one criterion requires of one site."""

    criterion: str
    section: Section

    @property
    def where(self) -> str:
        return f"{self.criterion}: {self.section.where}"

    @property
    @abstractmethod
    def row_id(self) -> str:
        """The row's test id."""

    @abstractmethod
    def check(self) -> None:
        """Asserts the site states what the row requires."""


@dataclass(frozen=True)
class NamedRow(Row):
    """The site names ``phrase``."""

    phrase: str

    @property
    def row_id(self) -> str:
        return f"{self.criterion} {self.section.path} {self.section.label}: {self.phrase}"

    def check(self) -> None:
        found = _phrase_re(phrase=self.phrase).search(string=self.section.text())
        assert found is not None, f"{self.where} does not name {self.phrase!r}"


@dataclass(frozen=True)
class OrderedRow(Row):
    """The site names ``first`` and, after it, ``second``."""

    first: str
    second: str

    @property
    def row_id(self) -> str:
        return f"{self.criterion} {self.section.path} {self.section.label}: {self.first} before {self.second}"

    def check(self) -> None:
        text = self.section.text()
        first = _phrase_re(phrase=self.first).search(string=text)
        assert first is not None, f"{self.where} does not name {self.first!r}"
        second = _phrase_re(phrase=self.second).search(string=text, pos=first.end())
        assert second is not None, f"{self.where} does not name {self.second!r} after {self.first!r}"


def _update_step(*, label: str, opening: str) -> Section:
    """A numbered step of ``prompts/update.txt`` ``## Task``."""
    return Section(
        path=UPDATE_PROMPT,
        label=label,
        cuts=(Cut(start=TASK, end=H2_END_RE), Cut(start=opening, end=ITEM_END_RE)),
    )


def _update_item_4(*, path: str) -> Section:
    """Item 4 of an orchestrator's ``## UPDATE`` section."""
    return Section(
        path=path,
        label=f"{UPDATE_SECTION} item 4",
        cuts=(Cut(start=UPDATE_SECTION, end=H2_END_RE), Cut(start=UPDATE_ITEM_4_OPENING, end=ITEM_END_RE)),
    )


UPDATE_STEP_2 = _update_step(label="Task step 2", opening=UPDATE_STEP_2_OPENING)
UPDATE_STEP_4 = _update_step(label="Task step 4", opening=UPDATE_STEP_4_OPENING)
UPDATE_STEP_5 = _update_step(label="Task step 5", opening=UPDATE_STEP_5_OPENING)
UPDATE_STEP_7 = _update_step(label="Task step 7", opening=UPDATE_STEP_7_OPENING)
UPDATE_ITEMS_4 = tuple(_update_item_4(path=path) for path in ORCHESTRATORS)

KIRO_PART_7_1_CUT = Cut(start=KIRO_PART_7_1, end=H3_END_RE)
KIRO_PART_7_2_CUT = Cut(start=KIRO_PART_7_2, end=H3_END_RE)
KIRO_LINT_JOB_SECTION = Section(
    path=SETUP_KIRO,
    label="Part 7.1 lint job",
    cuts=(KIRO_PART_7_1_CUT, Cut(start=KIRO_LINT_JOB, end=YAML_TOP_LEVEL_END_RE)),
)
KIRO_MATRIX_SECTION = Section(
    path=SETUP_KIRO,
    label="Part 7.2 matrix",
    cuts=(KIRO_PART_7_2_CUT, Cut(start=KIRO_MATRIX, end=YAML_STEPS_END_RE)),
)
KIRO_PART_7_2_SECTION = Section(path=SETUP_KIRO, label="Part 7.2", cuts=(KIRO_PART_7_2_CUT,))
CLAUDE_PART_7_SECTION = Section(
    path=SETUP_CLAUDE,
    label="PART 7 before Part 7.1",
    cuts=(Cut(start=CLAUDE_PART_7, end=H3_END_RE),),
)


def _setup_part(*, path: str, label: str, heading: str) -> Section:
    """A PART of a setup prompt, from its heading to the next PART."""
    return Section(path=path, label=label, cuts=(Cut(start=heading, end=PART_END_RE),))


def _documentation_block(*, part: Section) -> Section:
    """The fenced block of ``part`` that opens with ``mkdir -p docs``: its documentation ``cp`` block (#169 D12)."""
    return Section(
        path=part.path,
        label=f"{part.label} documentation cp block",
        cuts=(*part.cuts, Cut(start=DOCS_BLOCK_OPENING, end=FENCE_END_RE)),
    )


SETUP_DOCUMENTATION_PARTS = (
    _setup_part(path=SETUP_CLAUDE, label="PART 9", heading=CLAUDE_PART_9),
    _setup_part(path=SETUP_KIRO, label="PART 12", heading=KIRO_PART_12),
)

# AC-9.1: step 4 names the plan and the delta table's rows, step 5 names apply in the worktree, and steps 2 and 7
# read and commit what the two calls produce.
ENGINE_CALL_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_2, phrase=STEP_2_NO_DELTA),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_4, phrase=STEP_4_NOT_BY_HAND),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_4, phrase=STEP_4_RUN_PLAN),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_4, phrase=STEP_4_TABLE_ROWS),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_4, phrase=STEP_4_PLAN_STOPS),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_5, phrase=STEP_5_NEXT_WRITE),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_5, phrase=STEP_5_APPLY_WRITES),
    OrderedRow(criterion=AC_9_1, section=UPDATE_STEP_5, first=STEP_5_FIRST_SENTENCE_END, second=STEP_5_NEXT_WRITE),
    NamedRow(criterion=AC_9_1, section=UPDATE_STEP_7, phrase=STEP_7_LOCK_WRITTEN),
)

# AC-9.2: step 5 merges every path the plan names changed since install.
CHANGED_PATH_ROWS: tuple[Row, ...] = (NamedRow(criterion=AC_9_2, section=UPDATE_STEP_5, phrase=STEP_5_CHANGED_MERGED),)

# AC-9.3: today's inventory and worklist sentences stay, and the lock's text scopes them to the unrecorded assets.
LOCKLESS_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=AC_9_3, section=UPDATE_STEP_4, phrase=STEP_4_INVENTORY),
    NamedRow(criterion=AC_9_3, section=UPDATE_STEP_4, phrase=STEP_4_KEEP_TABLE),
    NamedRow(criterion=AC_9_3, section=UPDATE_STEP_4, phrase=STEP_4_UNRECORDED_INVENTORIED),
    OrderedRow(
        criterion=AC_9_3,
        section=UPDATE_STEP_4,
        first=STEP_4_INVENTORY,
        second=STEP_4_UNRECORDED_INVENTORIED,
    ),
    NamedRow(criterion=AC_9_3, section=UPDATE_STEP_5, phrase=STEP_5_WORKLIST),
    NamedRow(criterion=AC_9_3, section=UPDATE_STEP_5, phrase=STEP_5_UNRECORDED_APPLIED),
)

# AC-9.4: both orchestrators' UPDATE item 4 name both calls, the worktree and the lock.
UPDATE_SECTION_ROWS: tuple[Row, ...] = tuple(
    row
    for section in UPDATE_ITEMS_4
    for row in (
        NamedRow(criterion=AC_9_4, section=section, phrase=ITEM_4_TABLE_IS_PLAN),
        NamedRow(criterion=AC_9_4, section=section, phrase=ITEM_4_APPLY_IN_WORKTREE),
        NamedRow(criterion=AC_9_4, section=section, phrase=ITEM_4_REFUSAL),
        OrderedRow(criterion=AC_9_4, section=section, first=ITEM_4_DELTA_TABLE, second=ITEM_4_TABLE_IS_PLAN),
    )
)

# UB-3: step 5 keeps the migration-aware merge, the verbatim Kiro descriptors and the steering three-way merge.
MERGE_RULE_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=UB_3, section=UPDATE_STEP_5, phrase=STEP_5_MIGRATION_AWARE_MERGE),
    NamedRow(criterion=UB_3, section=UPDATE_STEP_5, phrase=STEP_5_VERBATIM_DESCRIPTORS),
    NamedRow(criterion=UB_3, section=UPDATE_STEP_5, phrase=STEP_5_STEERING_THREE_WAY),
)

# #170 AC-3.5: step 5 names apply's merged writes and conflict paths after the paths apply copies, then the merge of
# each conflict path as a changed since install path.
MERGE_CATEGORY_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=AC_3_5_ISSUE_170, section=UPDATE_STEP_5, phrase=STEP_5_MERGE_WRITTEN),
    NamedRow(criterion=AC_3_5_ISSUE_170, section=UPDATE_STEP_5, phrase=STEP_5_CONFLICT_MERGED),
    OrderedRow(
        criterion=AC_3_5_ISSUE_170,
        section=UPDATE_STEP_5,
        first=STEP_5_APPLY_WRITES,
        second=STEP_5_MERGE_WRITTEN,
    ),
    OrderedRow(
        criterion=AC_3_5_ISSUE_170,
        section=UPDATE_STEP_5,
        first=STEP_5_MERGE_WRITTEN,
        second=STEP_5_CONFLICT_MERGED,
    ),
)

# #170 UB-7: the engine merges no Kiro agent descriptor, and step 5 still takes each one verbatim from the export.
DESCRIPTOR_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=UB_7_ISSUE_170, section=UPDATE_STEP_5, phrase=STEP_5_VERBATIM_DESCRIPTORS),
)

# AC-8.1: setup-kiro's GitLab lint job and GitHub matrix run the lint group; setup-claude PART 7 takes them from there.
LINT_GROUP_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=AC_8_1, section=KIRO_LINT_JOB_SECTION, phrase=KIRO_LINT_SCRIPT),
    NamedRow(criterion=AC_8_1, section=KIRO_MATRIX_SECTION, phrase=KIRO_LINT_GROUP),
    NamedRow(criterion=AC_8_1, section=KIRO_PART_7_2_SECTION, phrase=KIRO_MATRIX_RUN),
    NamedRow(criterion=AC_8_1, section=CLAUDE_PART_7_SECTION, phrase=CLAUDE_IDENTICAL),
    NamedRow(criterion=AC_8_1, section=CLAUDE_PART_7_SECTION, phrase=CLAUDE_ONE_COMMAND),
    NamedRow(criterion=AC_8_1, section=CLAUDE_PART_7_SECTION, phrase=CLAUDE_COPY_FROM_KIRO),
)

# #169 AC-5, D13: step 4 sends a project with no lock to its adoption first, after the step's lock sentences, and
# names the export's entry script for a project that holds none.
ADOPTION_STEP_ROWS: tuple[Row, ...] = (
    NamedRow(criterion=AC_5_ISSUE_169, section=UPDATE_STEP_4, phrase=STEP_4_ADOPT_FIRST),
    OrderedRow(criterion=AC_5_ISSUE_169, section=UPDATE_STEP_4, first=STEP_4_PLAN_STOPS, second=STEP_4_ADOPT_FIRST),
    NamedRow(criterion=AC_5_ISSUE_169, section=UPDATE_STEP_4, phrase=STEP_4_EXPORT_ENTRY_SCRIPT),
)

# #169 AC-5, D12, D13: each DOCUMENTATION part's documentation cp block installs the adoption document, and after it
# the part names `adopt` for an install with no lock.
ADOPTION_SETUP_ROWS: tuple[Row, ...] = tuple(
    row
    for part in SETUP_DOCUMENTATION_PARTS
    for row in (
        NamedRow(criterion=AC_5_ISSUE_169, section=_documentation_block(part=part), phrase=ADOPTION_CP_LINE),
        NamedRow(criterion=AC_5_ISSUE_169, section=part, phrase=SETUP_ADOPT_SENTENCE),
        OrderedRow(criterion=AC_5_ISSUE_169, section=part, first=ADOPTION_CP_LINE, second=SETUP_ADOPT_SENTENCE),
    )
)


def _row_ids(rows: tuple[Row, ...]) -> list[str]:
    return [row.row_id for row in rows]


@pytest.mark.parametrize("row", ENGINE_CALL_ROWS, ids=_row_ids(rows=ENGINE_CALL_ROWS))
def test_update_steps_call_the_engine(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", CHANGED_PATH_ROWS, ids=_row_ids(rows=CHANGED_PATH_ROWS))
def test_changed_paths_go_to_the_merge(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", LOCKLESS_ROWS, ids=_row_ids(rows=LOCKLESS_ROWS))
def test_lockless_steps_unchanged(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", UPDATE_SECTION_ROWS, ids=_row_ids(rows=UPDATE_SECTION_ROWS))
def test_update_sections_name_the_calls(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", MERGE_RULE_ROWS, ids=_row_ids(rows=MERGE_RULE_ROWS))
def test_step_5_merge_rules_kept(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", LINT_GROUP_ROWS, ids=_row_ids(rows=LINT_GROUP_ROWS))
def test_part_7_runs_the_lint_group(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", MERGE_CATEGORY_ROWS, ids=_row_ids(rows=MERGE_CATEGORY_ROWS))
def test_step_5_writes_merged_paths_and_merges_conflicts(row: Row) -> None:
    row.check()


@pytest.mark.parametrize("row", DESCRIPTOR_ROWS, ids=_row_ids(rows=DESCRIPTOR_ROWS))
def test_step_5_takes_descriptors_verbatim(row: Row) -> None:
    row.check()


@pytest.mark.parametrize(argnames="row", argvalues=ADOPTION_STEP_ROWS, ids=_row_ids(rows=ADOPTION_STEP_ROWS))
def test_step_4_adopts_a_project_without_a_lock(row: Row) -> None:
    row.check()


@pytest.mark.parametrize(argnames="row", argvalues=ADOPTION_SETUP_ROWS, ids=_row_ids(rows=ADOPTION_SETUP_ROWS))
def test_setup_parts_install_the_adoption_document(row: Row) -> None:
    row.check()


def test_task_steps_open_in_sequence() -> None:
    """Each line of ``## Task`` that opens with a number and a full stop opens the next step (#170 D14: no added line
    opens so, and ``ITEM_END_RE`` still ends each step where the next one opens)."""
    where = f"{UPDATE_PROMPT} ({TASK})"
    task = Cut(start=TASK, end=H2_END_RE).apply(text=_read(path=ROOT / UPDATE_PROMPT), where=where)
    numbers = ITEM_NUMBER_RE.findall(string=task)
    expected = [str(number) for number in range(FIRST_STEP, FIRST_STEP + len(numbers))]
    assert numbers == expected, f"{where}: the numbered lines open {numbers}, not the steps {expected} in sequence"
