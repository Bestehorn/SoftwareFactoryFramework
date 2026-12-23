"""The texts that install, migrate and name the framework settings (issue #91).

AC-5.12 to AC-5.14, AC-7.6 and AC-8.1 to AC-8.3, with the oracles of the design's Correctness Properties and the
phrases its D8 and D10 state. Since issue #91 one accessor, ``scripts/framework_settings.py``, answers every setting
from ``config/framework.json`` and the gitignored ``config/framework.local.json``; the GitLab token lives in
``credentials/gitlab-pat.txt``. So:

- ``test_no_live_text_names_an_old_settings_file`` (AC-8.3, AC-7.6): no tracked file under ``clients/``, ``prompts/``
  or ``templates/`` names ``config/delivery.json`` or ``config/gitlab.json``. A new file the wave adds, not yet
  committed and not ignored, is scanned too. The exceptions are the migration text of ``prompts/update.txt`` (its
  ``## Settings`` section, and in steps 5 and 9 of its ``## Task`` the sentence that names ``migrate``: step 5's
  opening clause and step 9's migrate sentence, design D8) and the ``config/gitlab.json`` line of each setup prompt's
  PART 3 ``.gitignore`` block.
- ``test_agents_are_told_to_run_the_accessor`` (AC-8.1): each D10 section that read the delivery mode from a file
  tells the agent to run ``python scripts/framework_settings.py get delivery.merge`` (and, where D10 says so,
  ``get delivery.verification``).
- ``test_mode_conditional_texts_name_the_key`` (AC-8.1): each D10 section that depends on a mode names its key, and
  where D10 gives one, the key with its value (``delivery.verification`` is ``watcher``).
- ``test_delivery_md_names_the_keys`` (AC-8.2): the delivery contract names the keys D10 gives it, section by
  section, and names ``schema``.
- ``test_the_setup_prompts_install_the_accessor_and_the_template`` (AC-5.13): each setup prompt's copy step
  (setup-claude Part 5.3, setup-kiro Part 6.2) copies the accessor whether or not a wrapper is installed, stubs the
  token file and its template and sets the GitLab keys; the prompt names the new template; its appendices list the
  template and the installed accessor.
- ``test_the_gitignore_blocks_ignore_the_machine_file`` (AC-5.13): each PART 3 block holds
  ``config/framework.local.json`` and keeps ``config/gitlab.json``; applied as a repository's ``.gitignore`` it
  ignores both and not the committed ``config/framework.json`` (git-check-ignore(1), EXIT STATUS).
- ``test_update_runs_migrate_in_the_worktree_and_the_main_checkout`` (AC-5.12): ``prompts/update.txt`` has its
  ``## Settings`` section, which copies ``config/gitlab.json`` before step 5 writes any file, writes nothing beside
  an old file until ``migrate`` has run, and commits before step 7 writes the marker; step 5 opens with that hold;
  step 9 runs ``migrate`` after the fast-forward and before the self-test.
- ``test_the_old_templates_are_gone`` (AC-5.14): ``delivery.json.template`` and ``gitlab.json.template`` are no
  longer under ``templates/config/``.
- ``test_the_template_validates_once_filled`` (AC-5.13): ``framework.json.template`` under ``templates/config/``,
  its placeholders filled and written as ``config/framework.json`` in a scratch root, is judged valid by the
  accessor's ``check`` run as a child process.

A section runs from its heading or opening phrase, which occurs once, to the next part of the same or a higher level.
Phrases are matched on the section's PLAIN text: whitespace runs folded to one space, backticks dropped, case
ignored. A phrase that starts or ends with a word character matches only where no path character adjoins it, so
``scripts/framework_settings.py`` is not found inside ``src/payload/scripts/framework_settings.py`` and
``credentials/gitlab-pat.txt`` not inside ``credentials/gitlab-pat.txt.template``. Where several phrases must be
stated together, one sentence holds them all.

The retired template paths are built from their parts, so ``test/test_layout.py`` does not read this module as
naming a framework path that no longer exists.

Run: ``python scripts/run_tests.py test/test_framework_settings_texts.py`` (needs git on PATH).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
UPDATE_PROMPT = "prompts/update.txt"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
SETUP_PROMPTS = (SETUP_CLAUDE, SETUP_KIRO)
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ISSUES_WORK = "clients/claude/commands/issues-work.md"
AUTO_WORK_CLAUDE = "clients/claude/commands/auto-work.md"
AUTO_WORK_KIRO = "clients/kiro/prompts/auto-work.md"
CLOSE_SESSION_CLAUDE = "clients/claude/commands/close-session.md"
CLOSE_SESSION_KIRO = "clients/kiro/prompts/close-session.md"
CONTINUE_WORK_CLAUDE = "clients/claude/commands/continue-work.md"
CONTINUE_WORK_KIRO = "clients/kiro/prompts/continue-work.md"
SPEC_PHASE_IMPLEMENT = "clients/common/phases/spec-phase-implement.md"
DELIVERY_DOC = "clients/common/docs/delivery.md"

# The accessor (commit 053b636) and the templates, the retired ones built from their parts.
ACCESSOR = ROOT / "src" / "payload" / "scripts" / "framework_settings.py"
TEMPLATE_CONFIG_DIR = Path("templates", "config")
NEW_TEMPLATE = (TEMPLATE_CONFIG_DIR / "framework.json.template").as_posix()
OLD_TEMPLATES = tuple(
    (TEMPLATE_CONFIG_DIR / name).as_posix() for name in ("delivery.json.template", "gitlab.json.template")
)

# The settings files and the commands the texts name.
PROJECT_FILE = "config/framework.json"
MACHINE_FILE = "config/framework.local.json"
OLD_DELIVERY_FILE = "config/delivery.json"
OLD_GITLAB_FILE = "config/gitlab.json"
TOKEN_FILE = "credentials/gitlab-pat.txt"
TOKEN_TEMPLATE = "credentials/gitlab-pat.txt.template"
TOKEN_PLACEHOLDER = "PASTE_YOUR_GITLAB_TOKEN_HERE"
ACCESSOR_SOURCE = "src/payload/scripts/framework_settings.py"
ACCESSOR_INSTALLED = "scripts/framework_settings.py"
TEMPLATE_NAME = "config/framework.json.template"
GET_MERGE = "python scripts/framework_settings.py get delivery.merge"
GET_VERIFICATION = "get delivery.verification"
MIGRATE_COMMAND = "python scripts/framework_settings.py migrate"
MIGRATE = "migrate"
KEY_MERGE = "delivery.merge"
KEY_VERIFICATION = "delivery.verification"
KEY_HOST = "delivery.host"
KEY_REFERENCE_KEYWORDS = "delivery.steward.reference_keywords"
KEY_LABELS = "delivery.steward.<name>_label"
KEY_GITLAB_HOSTNAME = "gitlab.hostname"
KEY_GITLAB_PROJECT_ID = "gitlab.project_id"
WATCHER_VERIFICATION = "delivery.verification is watcher"
SCHEMA_COMMAND = "schema"
WITHOUT_A_WRAPPER = "whether or not a wrapper is installed"

# AC-8.3: what no live text may name, and where it looks.
SCANNED_DIRS = ("clients", "prompts", "templates")
OLD_SETTINGS_FILE_RE = re.compile(pattern=r"config/(?:delivery|gitlab)\.json")

# The parts of prompts/update.txt: its `## Task` steps and its `## Settings` section (design D8).
TASK_HEADING_RE = re.compile(pattern=r"^## Task[ \t]*$", flags=re.MULTILINE)
SETTINGS_HEADING_RE = re.compile(pattern=r"^## Settings\b[^\n]*$", flags=re.MULTILINE)
H2_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
TASK_STEP_RE = re.compile(pattern=r"^(\d+)\. ", flags=re.MULTILINE)
STEP_HOLD = "5"
STEP_MAIN_CHECKOUT = "9"
MIGRATION_STEPS = (STEP_HOLD, STEP_MAIN_CHECKOUT)
STEP_NUMBER_GROUP = 1
# "## Settings" item 1: the copy, the hold and the commit, each stated in one sentence.
SETTINGS_COPY = ("in the update worktree", "before step 5 writes any file", OLD_GITLAB_FILE, "copied")
SETTINGS_HOLD = (
    OLD_DELIVERY_FILE,
    "nothing writes",
    PROJECT_FILE,
    TOKEN_FILE,
    f"until {MIGRATE_COMMAND} has run",
)
SETTINGS_COMMIT = (PROJECT_FILE, "committed", "the accessor and its readers", "before step 7 writes the marker")
# Step 5's opening clause: copy the old GitLab file and hold every write of the new files until `migrate`.
STEP_5_CLAUSE = (OLD_GITLAB_FILE, PROJECT_FILE, TOKEN_FILE, MIGRATE)
# Step 9: `migrate` runs in the main checkout after its fast-forward and before its self-test.
STEP_9_FAST_FORWARD = "merge --ff-only"
STEP_9_SELFTEST = "python .claude/hooks/hooks.py selftest"

# The setup prompts' PART 3 `.gitignore` block (as test/test_setup_prompts_gitignore.py cuts it).
PART_3_HEADING_RE = re.compile(pattern=r"^## PART 3 — \.gitignore[ \t]*$", flags=re.MULTILINE)
NEXT_PART_RE = re.compile(pattern=r"^## PART ", flags=re.MULTILINE)
FENCED_BLOCK_RE = re.compile(pattern=r"^```[^\n]*\n(?P<body>.*?)^```[ \t]*$", flags=re.MULTILINE | re.DOTALL)
FENCED_BODY = "body"
GITLAB_IGNORE_LINE_RE = re.compile(pattern=r"^[ \t]*config/gitlab\.json[ \t]*$", flags=re.MULTILINE)
GITIGNORE_ENTRIES = (MACHINE_FILE, OLD_GITLAB_FILE)
IGNORE_PROBES = ((MACHINE_FILE, True), (OLD_GITLAB_FILE, True), (PROJECT_FILE, False))

# What ends a section: the next part of the same or a higher level.
STEP_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
DISCOVERY_STEP_END_RE = re.compile(pattern=r"^D\d+\. ", flags=re.MULTILINE)
H1_END_RE = re.compile(pattern=r"^# ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"^[ \t]*$", flags=re.MULTILINE)
LINE_END_RE = re.compile(pattern=r"$", flags=re.MULTILINE)

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=- )")
WORD_CHAR_RE = re.compile(pattern=r"\w")
NO_PATH_CHARACTER_BEFORE = r"(?<![\w./-])"
NO_PATH_CHARACTER_AFTER = r"(?![\w-]|\.[\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
BLANK = " "

# The template's placeholders and what fills them (design D8).
PLACEHOLDER_RE = re.compile(pattern=r"\{\{[A-Z0-9_]+\}\}|PASTE_[A-Z0-9_]+")
PLACEHOLDER_VALUES = {
    "{{HOST}}": "gitlab",
    "{{DEPLOY_WORKFLOW_FILE}}": "deploy.yml",
    "PASTE_YOUR_PROJECT_ID_HERE": "group/project",
}
CHECK_COMMAND = "check"

GIT_OK = 0
CHECK_IGNORE_IGNORED = 0
CHECK_IGNORE_NOT_IGNORED = 1
EXIT_OK = 0
GIT_TIMEOUT_SECONDS = 60
CHILD_TIMEOUT_SECONDS = 120
GIT_VARIABLE_PREFIX = "GIT_"


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding="utf-8").replace("\r\n", LINE_FEED)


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


def _sentences(*, text: str) -> list[str]:
    """The sentences of ``text``, each in plain form."""
    return [_plain(text=sentence) for sentence in SENTENCE_END_RE.split(string=_folded(text=text))]


def _sentence_holding(*, sentences: list[str], phrases: tuple[str, ...]) -> bool:
    """Whether one sentence names every phrase."""
    return any(all(_names(text=sentence, phrase=phrase) for phrase in phrases) for sentence in sentences)


@dataclass(frozen=True)
class Section:
    """One part of one file: from ``start``, which occurs once, to the first ``end`` after it or the end of the file.

    With no ``start`` the section is the whole file.
    """

    path: str
    label: str
    start: str = ""
    end: re.Pattern[str] | None = None

    def raw(self) -> str:
        """The section as written, line breaks and indentation kept."""
        source = _read(path=ROOT / self.path)
        if not self.start:
            return source
        assert source.count(self.start) == 1, f"{self.path}: `{self.start}` does not occur exactly once"
        begin = source.index(self.start)
        stop = len(source)
        if self.end is not None:
            match = self.end.search(string=source, pos=begin + len(self.start))
            stop = len(source) if match is None else match.start()
        return source[begin:stop]

    def plain(self) -> str:
        return _plain(text=self.raw())


def _row_ids(rows: tuple[tuple[Section, str], ...]) -> list[str]:
    return [f"{section.path} {section.label}: {phrase}" for section, phrase in rows]


# --- AC-8.3, AC-7.6: no live text names an old settings file ----------------------------------------------------------


def _live_files() -> list[str]:
    """Every file under the scanned directories that git tracks, or holds untracked and does not ignore."""
    listing = subprocess.run(
        args=["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *SCANNED_DIRS],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=GIT_TIMEOUT_SECONDS,
    ).stdout
    return sorted({name for name in listing.split("\0") if name})


def _section_end(*, text: str, pos: int) -> int:
    """Where the `##` section that runs on from ``pos`` ends: the next `##` heading, or the end of the text."""
    following = H2_RE.search(string=text, pos=pos)
    return len(text) if following is None else following.start()


def _settings_spans(*, text: str) -> list[tuple[int, int]]:
    """Each `## Settings` section of prompts/update.txt, heading to the next `##` heading."""
    return [
        (heading.start(), _section_end(text=text, pos=heading.end()))
        for heading in SETTINGS_HEADING_RE.finditer(string=text)
    ]


def _task_steps(*, text: str) -> dict[str, tuple[int, int]]:
    """Each numbered step of prompts/update.txt's `## Task` section, by its number, as offsets into ``text``."""
    task = TASK_HEADING_RE.search(string=text)
    if task is None:
        return {}
    end = _section_end(text=text, pos=task.end())
    starts = list(TASK_STEP_RE.finditer(string=text, pos=task.end(), endpos=end))
    stops = [match.start() for match in starts[1:]] + [end]
    return {match.group(STEP_NUMBER_GROUP): (match.start(), stop) for match, stop in zip(starts, stops)}


def _sentence_spans(*, text: str, start: int, end: int) -> list[tuple[int, int]]:
    """The sentences of ``text[start:end]`` as offsets into ``text``."""
    spans = []
    begin = start
    for boundary in SENTENCE_END_RE.finditer(string=text, pos=start, endpos=end):
        spans.append((begin, boundary.start()))
        begin = boundary.end()
    if begin < end:
        spans.append((begin, end))
    return spans


def _update_migration_spans(*, text: str) -> list[tuple[int, int]]:
    """prompts/update.txt's migration text: the `## Settings` section and the `migrate` sentence of steps 5 and 9."""
    spans = _settings_spans(text=text)
    steps = _task_steps(text=text)
    for number in MIGRATION_STEPS:
        if number not in steps:
            continue
        start, end = steps[number]
        spans.extend(
            (begin, stop)
            for begin, stop in _sentence_spans(text=text, start=start, end=end)
            if _names(text=_plain(text=text[begin:stop]), phrase=MIGRATE)
        )
    return spans


def _gitignore_body_span(*, text: str) -> tuple[int, int] | None:
    """The body of the first fenced block of a setup prompt's PART 3, as offsets into ``text``."""
    heading = PART_3_HEADING_RE.search(string=text)
    if heading is None:
        return None
    following = NEXT_PART_RE.search(string=text, pos=heading.end())
    part_end = len(text) if following is None else following.start()
    fence = FENCED_BLOCK_RE.search(string=text, pos=heading.end(), endpos=part_end)
    return None if fence is None else fence.span(FENCED_BODY)


def _gitignore_line_spans(*, text: str) -> list[tuple[int, int]]:
    """The `config/gitlab.json` lines of a setup prompt's PART 3 `.gitignore` block."""
    body = _gitignore_body_span(text=text)
    if body is None:
        return []
    return [line.span() for line in GITLAB_IGNORE_LINE_RE.finditer(string=text, pos=body[0], endpos=body[1])]


def _excepted_spans(*, name: str, text: str) -> list[tuple[int, int]]:
    """The parts of ``name`` that AC-8.3 allows to name an old settings file."""
    if name == UPDATE_PROMPT:
        return _update_migration_spans(text=text)
    if name in SETUP_PROMPTS:
        return _gitignore_line_spans(text=text)
    return []


def _blanked(*, text: str, spans: list[tuple[int, int]]) -> str:
    """``text`` with every character of the spans but a line feed replaced by a blank, so line numbers hold."""
    if not spans:
        return text
    characters = list(text)
    for start, end in spans:
        for index in range(start, end):
            if characters[index] != LINE_FEED:
                characters[index] = BLANK
    return "".join(characters)


def test_no_live_text_names_an_old_settings_file() -> None:
    names = _live_files()
    assert UPDATE_PROMPT in names, f"`git ls-files` under {SCANNED_DIRS} does not list {UPDATE_PROMPT}"
    hits = []
    for name in names:
        path = ROOT / name
        if not path.is_file():
            continue
        try:
            text = _read(path=path)
        except UnicodeDecodeError:
            continue
        scanned = _blanked(text=text, spans=_excepted_spans(name=name, text=text))
        for match in OLD_SETTINGS_FILE_RE.finditer(string=scanned):
            line = scanned.count(LINE_FEED, 0, match.start()) + 1
            hits.append(f"{name}:{line}: {match.group(0)}")
    assert not hits, (
        f"live texts that still name {OLD_DELIVERY_FILE} or {OLD_GITLAB_FILE} outside the migration text of "
        f"{UPDATE_PROMPT} and the PART 3 `.gitignore` line (name the key or the delivery settings in "
        f"{PROJECT_FILE} instead):\n" + "\n".join(hits)
    )


# --- AC-8.1: agents run the accessor; a mode-dependent text names its key --------------------------------------------

D3_CLAUDE = Section(
    path=ORCHESTRATOR_CLAUDE, label="D3. Conventions", start="D3. **Conventions.**", end=DISCOVERY_STEP_END_RE
)
D3_KIRO = Section(
    path=ORCHESTRATOR_KIRO, label="D3. Conventions", start="D3. **Conventions.**", end=DISCOVERY_STEP_END_RE
)
WORK_ISSUE_STEP_7 = Section(path=WORK_ISSUE, label="Step 7", start="**Step 7:", end=STEP_END_RE)
ISSUES_WORK_LIFECYCLE = Section(
    path=ISSUES_WORK, label="The lifecycle to run", start="## The lifecycle to run", end=H2_END_RE
)
AUTO_WORK_SETUP_CLAUDE = Section(
    path=AUTO_WORK_CLAUDE, label="Setup, then the loop", start="# Setup, then the loop", end=H1_END_RE
)
AUTO_WORK_SETUP_KIRO = Section(
    path=AUTO_WORK_KIRO, label="Setup, then the loop", start="# Setup, then the loop", end=H1_END_RE
)

ACCESSOR_ROWS: tuple[tuple[Section, str], ...] = (
    (D3_CLAUDE, GET_MERGE),
    (D3_CLAUDE, GET_VERIFICATION),
    (D3_KIRO, GET_MERGE),
    (D3_KIRO, GET_VERIFICATION),
    (WORK_ISSUE_STEP_7, GET_MERGE),
    (WORK_ISSUE_STEP_7, GET_VERIFICATION),
    (ISSUES_WORK_LIFECYCLE, GET_MERGE),
    (AUTO_WORK_SETUP_CLAUDE, GET_MERGE),
    (AUTO_WORK_SETUP_KIRO, GET_MERGE),
)


@pytest.mark.parametrize(("section", "phrase"), ACCESSOR_ROWS, ids=_row_ids(rows=ACCESSOR_ROWS))
def test_agents_are_told_to_run_the_accessor(section: Section, phrase: str) -> None:
    assert _names(text=section.plain(), phrase=phrase), f"{section.path} ({section.label}) does not say {phrase!r}"


CLOSE_SESSION_STEP_1_CLAUDE = Section(path=CLOSE_SESSION_CLAUDE, label="Step 1", start="**Step 1 —", end=STEP_END_RE)
CLOSE_SESSION_STEP_1_KIRO = Section(path=CLOSE_SESSION_KIRO, label="Step 1", start="**Step 1 —", end=STEP_END_RE)
CONTINUE_HEAD = "**Then continue the recorded phase"
CONTINUE_CLAUDE = Section(
    path=CONTINUE_WORK_CLAUDE, label="Then continue the recorded phase", start=CONTINUE_HEAD, end=PARAGRAPH_END_RE
)
CONTINUE_KIRO = Section(
    path=CONTINUE_WORK_KIRO, label="Then continue the recorded phase", start=CONTINUE_HEAD, end=PARAGRAPH_END_RE
)
END_TO_END_IN_CI = Section(
    path=SPEC_PHASE_IMPLEMENT,
    label="The end-to-end check runs in CI",
    start="## The end-to-end check runs in CI",
    end=H2_END_RE,
)

MODE_ROWS: tuple[tuple[Section, str], ...] = (
    (CLOSE_SESSION_STEP_1_CLAUDE, WATCHER_VERIFICATION),
    (CLOSE_SESSION_STEP_1_KIRO, WATCHER_VERIFICATION),
    (CONTINUE_CLAUDE, KEY_MERGE),
    (CONTINUE_CLAUDE, KEY_VERIFICATION),
    (CONTINUE_KIRO, KEY_MERGE),
    (CONTINUE_KIRO, KEY_VERIFICATION),
    (END_TO_END_IN_CI, WATCHER_VERIFICATION),
)


@pytest.mark.parametrize(("section", "phrase"), MODE_ROWS, ids=_row_ids(rows=MODE_ROWS))
def test_mode_conditional_texts_name_the_key(section: Section, phrase: str) -> None:
    assert _names(text=section.plain(), phrase=phrase), f"{section.path} ({section.label}) does not say {phrase!r}"


# --- AC-8.2: the delivery contract names its keys --------------------------------------------------------------------

DELIVERY_1_HEADING = Section(path=DELIVERY_DOC, label="section 1 heading", start="## 1.", end=LINE_END_RE)
DELIVERY_1 = Section(path=DELIVERY_DOC, label="section 1", start="## 1.", end=H2_END_RE)
DELIVERY_2 = Section(path=DELIVERY_DOC, label="section 2", start="## 2.", end=H2_END_RE)
DELIVERY_5 = Section(path=DELIVERY_DOC, label="section 5", start="## 5.", end=H2_END_RE)
DELIVERY_6_HEADING = Section(path=DELIVERY_DOC, label="section 6 heading", start="## 6.", end=LINE_END_RE)
DELIVERY_WHOLE = Section(path=DELIVERY_DOC, label="whole file")

DELIVERY_ROWS: tuple[tuple[Section, str], ...] = (
    (DELIVERY_1_HEADING, KEY_MERGE),
    (DELIVERY_1_HEADING, KEY_VERIFICATION),
    (DELIVERY_1, GET_MERGE),
    (DELIVERY_2, KEY_REFERENCE_KEYWORDS),
    (DELIVERY_5, KEY_HOST),
    (DELIVERY_6_HEADING, KEY_LABELS),
    (DELIVERY_WHOLE, SCHEMA_COMMAND),
)


@pytest.mark.parametrize(("section", "phrase"), DELIVERY_ROWS, ids=_row_ids(rows=DELIVERY_ROWS))
def test_delivery_md_names_the_keys(section: Section, phrase: str) -> None:
    assert _names(text=section.plain(), phrase=phrase), f"{section.path} ({section.label}) does not name {phrase!r}"


# --- AC-5.13: the setup prompts install the accessor, the template and the token file --------------------------------


# The GitLab half of the copy step (design D8): the token file and its template stubbed with the placeholder, and the
# two GitLab keys set; and the one sentence that copies the accessor for every project.
COPY_STEP_NAMES = (TOKEN_FILE, TOKEN_TEMPLATE, TOKEN_PLACEHOLDER, KEY_GITLAB_HOSTNAME, KEY_GITLAB_PROJECT_ID)
ACCESSOR_COPY = (ACCESSOR_SOURCE, WITHOUT_A_WRAPPER)


@dataclass(frozen=True)
class SetupPrompt:
    """One setup prompt: its copy step and its two appendices."""

    path: str
    copy_step: Section
    templates: Section
    shipped_python: Section

    def copy_units(self) -> list[str]:
        """The copy step's sentences, a paragraph or a top-level bullet never sharing one, each in plain form."""
        return [
            sentence
            for block in BLOCK_BOUNDARY_RE.split(string=self.copy_step.raw())
            for sentence in _sentences(text=block)
        ]

    def gaps(self) -> list[str]:
        """One line per phrase the prompt does not state where it must."""
        copy_step = self.copy_step.plain()
        where = f"{self.path} ({self.copy_step.label})"
        gaps = [
            f"{where} does not name {phrase!r}"
            for phrase in COPY_STEP_NAMES
            if not _names(text=copy_step, phrase=phrase)
        ]
        if not _sentence_holding(sentences=self.copy_units(), phrases=ACCESSOR_COPY):
            gaps.append(f"{where}: no sentence copies {ACCESSOR_SOURCE!r} {WITHOUT_A_WRAPPER!r}")
        if not _names(text=_plain(text=_read(path=ROOT / self.path)), phrase=NEW_TEMPLATE):
            gaps.append(f"{self.path} does not name {NEW_TEMPLATE!r}")
        if not _names(text=self.templates.plain(), phrase=TEMPLATE_NAME):
            gaps.append(f"{self.path} ({self.templates.label}) does not list {TEMPLATE_NAME!r}")
        if not _names(text=self.shipped_python.plain(), phrase=ACCESSOR_INSTALLED):
            gaps.append(f"{self.path} ({self.shipped_python.label}) does not list {ACCESSOR_INSTALLED!r}")
        return gaps


SETUP_CLAUDE_PROMPT = SetupPrompt(
    path=SETUP_CLAUDE,
    copy_step=Section(path=SETUP_CLAUDE, label="Part 5.3", start="### Part 5.3 —", end=H3_END_RE),
    templates=Section(path=SETUP_CLAUDE, label="Templates referenced", start="### Templates referenced", end=H3_END_RE),
    shipped_python=Section(path=SETUP_CLAUDE, label="Shipped Python", start="### Shipped Python", end=H3_END_RE),
)
SETUP_KIRO_PROMPT = SetupPrompt(
    path=SETUP_KIRO,
    copy_step=Section(path=SETUP_KIRO, label="Part 6.2", start="### Part 6.2 —", end=H3_END_RE),
    templates=Section(path=SETUP_KIRO, label="Templates referenced", start="### Templates referenced", end=H3_END_RE),
    shipped_python=Section(path=SETUP_KIRO, label="Shipped Python", start="### Shipped Python", end=H3_END_RE),
)
SETUP_PROMPT_ROWS = (SETUP_CLAUDE_PROMPT, SETUP_KIRO_PROMPT)


@pytest.mark.parametrize("prompt", SETUP_PROMPT_ROWS, ids=[prompt.path for prompt in SETUP_PROMPT_ROWS])
def test_the_setup_prompts_install_the_accessor_and_the_template(prompt: SetupPrompt) -> None:
    gaps = prompt.gaps()
    assert not gaps, "the setup prompt does not install the settings accessor and its files:\n" + "\n".join(gaps)


class ScratchRepository:
    """A `git init` repository under tmp_path whose `.gitignore` is the given text.

    Every git call names an empty `core.excludesFile` and runs without the caller's `GIT_*` variables, so neither a
    developer's global ignore file nor an enclosing hook's repository can decide a verdict.
    """

    def __init__(self, *, parent: Path, gitignore: str) -> None:
        self.path = parent / "repo"
        self.path.mkdir()
        self._excludes_file = parent / "empty-global-excludes"
        self._excludes_file.write_bytes(b"")
        self._git(arguments=["init", "--quiet"], accepted=(GIT_OK,))
        (self.path / ".gitignore").write_bytes(gitignore.encode("utf-8"))

    def is_ignored(self, *, probe: str) -> bool:
        """`git check-ignore --no-index -q`: exit 0 is ignored, exit 1 is not, any other exit fails the test."""
        result = self._git(
            arguments=["check-ignore", "--no-index", "-q", probe],
            accepted=(CHECK_IGNORE_IGNORED, CHECK_IGNORE_NOT_IGNORED),
        )
        return result.returncode == CHECK_IGNORE_IGNORED

    def _git(self, *, arguments: list[str], accepted: tuple[int, ...]) -> subprocess.CompletedProcess[str]:
        environment = {name: value for name, value in os.environ.items() if not name.startswith(GIT_VARIABLE_PREFIX)}
        result = subprocess.run(
            args=["git", "-c", f"core.excludesFile={self._excludes_file.as_posix()}", *arguments],
            cwd=self.path,
            env=environment,
            capture_output=True,
            check=False,
            text=True,
            encoding="utf-8",
            timeout=GIT_TIMEOUT_SECONDS,
        )
        assert result.returncode in accepted, f"`git {' '.join(arguments)}` exited {result.returncode}: {result.stderr}"
        return result


def _verdict(*, ignored: bool) -> str:
    return "ignored" if ignored else "not ignored"


@pytest.mark.parametrize("prompt", SETUP_PROMPTS)
def test_the_gitignore_blocks_ignore_the_machine_file(prompt: str, tmp_path: Path) -> None:
    text = _read(path=ROOT / prompt)
    body = _gitignore_body_span(text=text)
    assert body is not None, f"{prompt}: no PART 3 `.gitignore` heading with a fenced block"
    block = text[body[0] : body[1]]
    lines = [line.strip() for line in block.splitlines()]
    missing = [entry for entry in GITIGNORE_ENTRIES if entry not in lines]
    assert not missing, f"{prompt}: the PART 3 `.gitignore` block has no line {missing}"
    repository = ScratchRepository(parent=tmp_path, gitignore=block)
    wrong = [
        f"{probe} is {_verdict(ignored=not expected)}, expected {_verdict(ignored=expected)}"
        for probe, expected in IGNORE_PROBES
        if repository.is_ignored(probe=probe) is not expected
    ]
    assert not wrong, f"{prompt}: with the PART 3 block as `.gitignore`: " + "; ".join(wrong)


# --- AC-5.12: the update migrates in its worktree and in the main checkout -------------------------------------------


def _settings_gaps(*, text: str) -> list[str]:
    """What the `## Settings` section of prompts/update.txt does not state (design D8, item 1)."""
    headings = list(SETTINGS_HEADING_RE.finditer(string=text))
    if len(headings) != 1:
        return [f"{UPDATE_PROMPT}: {len(headings)} `## Settings` headings in column 1, expected one"]
    start, end = _settings_spans(text=text)[0]
    sentences = _sentences(text=text[start:end])
    statements = (
        ("copies the old GitLab file before step 5", SETTINGS_COPY),
        ("writes nothing beside an old file until migrate", SETTINGS_HOLD),
        ("commits before the marker", SETTINGS_COMMIT),
    )
    return [
        f"{UPDATE_PROMPT} `## Settings`: no sentence {what}: {phrases}"
        for what, phrases in statements
        if not _sentence_holding(sentences=sentences, phrases=phrases)
    ]


def _step_5_gaps(*, text: str, steps: dict[str, tuple[int, int]]) -> list[str]:
    """Whether step 5 opens with the hold (design D8: copy the old GitLab file, write nothing until migrate)."""
    if STEP_HOLD not in steps:
        return [f"{UPDATE_PROMPT} `## Task`: no step {STEP_HOLD}"]
    start, end = steps[STEP_HOLD]
    if _sentence_holding(sentences=_sentences(text=text[start:end]), phrases=STEP_5_CLAUSE):
        return []
    return [f"{UPDATE_PROMPT} step {STEP_HOLD}: no sentence names all of {STEP_5_CLAUSE}"]


def _step_9_gaps(*, text: str, steps: dict[str, tuple[int, int]]) -> list[str]:
    """Whether step 9 runs migrate in the main checkout after its fast-forward and before its self-test."""
    if STEP_MAIN_CHECKOUT not in steps:
        return [f"{UPDATE_PROMPT} `## Task`: no step {STEP_MAIN_CHECKOUT}"]
    start, end = steps[STEP_MAIN_CHECKOUT]
    step = _plain(text=text[start:end])
    where = f"{UPDATE_PROMPT} step {STEP_MAIN_CHECKOUT}"
    fast_forward = _phrase_re(phrase=STEP_9_FAST_FORWARD).search(string=step)
    selftest = _phrase_re(phrase=STEP_9_SELFTEST).search(string=step)
    if fast_forward is None or selftest is None:
        return [f"{where}: does not name both {STEP_9_FAST_FORWARD!r} and {STEP_9_SELFTEST!r}"]
    runs = [match.start() for match in _phrase_re(phrase=MIGRATE_COMMAND).finditer(string=step)]
    if any(fast_forward.end() <= position < selftest.start() for position in runs):
        return []
    return [
        f"{where}: {MIGRATE_COMMAND!r} at plain offsets {runs}, none after {STEP_9_FAST_FORWARD!r} at "
        f"{fast_forward.start()} and before {STEP_9_SELFTEST!r} at {selftest.start()}"
    ]


def test_update_runs_migrate_in_the_worktree_and_the_main_checkout() -> None:
    text = _read(path=ROOT / UPDATE_PROMPT)
    steps = _task_steps(text=text)
    gaps = _settings_gaps(text=text) + _step_5_gaps(text=text, steps=steps) + _step_9_gaps(text=text, steps=steps)
    assert not gaps, "the update does not migrate the settings as design D8 states:\n" + "\n".join(gaps)


# --- AC-5.14, AC-5.13: the templates ---------------------------------------------------------------------------------


def test_the_old_templates_are_gone() -> None:
    present = [template for template in OLD_TEMPLATES if (ROOT / template).exists()]
    assert not present, f"retired templates still present (design D8): {present}"


def test_the_template_validates_once_filled(tmp_path: Path) -> None:
    template = ROOT / NEW_TEMPLATE
    assert template.is_file(), f"{NEW_TEMPLATE} does not exist"
    assert ACCESSOR.is_file(), f"{ACCESSOR.relative_to(ROOT).as_posix()} does not exist"
    text = _read(path=template)
    unknown = sorted(set(PLACEHOLDER_RE.findall(string=text)) - set(PLACEHOLDER_VALUES))
    assert not unknown, f"{NEW_TEMPLATE} holds placeholders this test cannot fill: {unknown}"
    filled = PLACEHOLDER_RE.sub(repl=lambda match: PLACEHOLDER_VALUES[match.group(0)], string=text)
    project_file = tmp_path / PROJECT_FILE
    project_file.parent.mkdir(parents=True)
    project_file.write_bytes(filled.encode("utf-8"))
    completed = subprocess.run(
        args=[sys.executable, str(ACCESSOR), CHECK_COMMAND],
        cwd=tmp_path,
        capture_output=True,
        check=False,
        text=True,
        encoding="utf-8",
        timeout=CHILD_TIMEOUT_SECONDS,
    )
    output = f"stdout: {completed.stdout!r}; stderr: {completed.stderr!r}"
    assert completed.returncode == EXIT_OK, (
        f"`{CHECK_COMMAND}` of the filled template exited {completed.returncode}: {output}"
    )
    assert PROJECT_FILE in completed.stdout, f"`{CHECK_COMMAND}` did not judge {PROJECT_FILE}: {output}"
