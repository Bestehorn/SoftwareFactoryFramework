"""The texts of the install-mode question and the no-commit install (issues #172, #177, #179 and #180).

AC-1.1, AC-1.2, AC-2.3, AC-2.4, AC-3.1, AC-4.1, AC-5.1, AC-5.2 and UB-1 of #177, with the text oracles of its design's
Correctness Properties and the rows of its D9; AC-7.2 of #180, with the rows of Rule 8 its design D8 writes; AC-7.1
to AC-7.4 and UB-6 of #179, with the rows of Rule 8 and the Part 12.1 clause its design C7 writes, the messages naming
these as ``#179 AC-7.n``; AC-6.6 and AC-6.7 of #172, with the disclosure question of Rule 8 its design C6 writes,
the messages naming these as ``#172 AC-6.n``; and AC-6.2 and AC-6.3 of #191, with the team question of Rule 8 its
design C7 writes, the messages naming these as ``#191 AC-6.n``. Every section is of ``prompts/setup-claude.txt`` unless
named:

- ``test_rule_6_asks_the_install_mode_question`` (AC-1.1, AC-1.2): Rule 6 holds exactly one question block, a fenced
  block whose first line asks a question; it is at most five lines, and its option lines are exactly
  ``committed (Recommended)`` then ``no-commit``, the recommended option first.
- ``test_rule_6_writes_nothing_until_it_is_answered`` (AC-1.1): one sentence of Rule 6 asks where ``get`` prints
  ``not-installed``: it names ``ask`` with no negation word in the clause before it, and is not the one that asks
  nothing; and one holds "write nothing in the target's working tree or git directory" and "until it is answered".
- ``test_rule_6_puts_rule_7_first`` (AC-1.1): one sentence of Rule 6 states that Rule 7's pin and export come first.
- ``test_rule_7_stages_outside_the_target`` (AC-1.1): one sentence of Rule 7 holds ``staging directory``, the one
  phrase "outside the target's working tree and git directory", ``tempfile.mkdtemp`` and ``gettempdir``.
- ``test_both_questions_go_in_one_message`` (AC-1.2): one sentence of Rule 6 and one of Rule 7 each hold
  "one message", with no negation word in the clause before it, and name the other rule.
- ``test_rule_6_records_the_answer_first`` (AC-5.1): one sentence of Rule 6 names ``install_mode.py set --mode`` and
  "before any other write".
- ``test_rule_6_takes_the_state_from_the_script`` (AC-5.2): the one ``- Install state?`` line of Rule 6's discovery
  runs ``<staging>/src/payload/scripts/install_mode.py get`` from the target root and names its three answers; one
  sentence asks nothing and applies the mode where ``committed`` or ``no-commit`` is printed; "partial prior setup"
  is gone.
- ``test_rules_6_and_7_keep_their_reviewed_text`` (AC-1.1, AC-1.2, AC-5.1, AC-5.2): the folded form of Rule 6 and of
  Rule 7, the whole section with its fenced blocks, whitespace folded and backticks kept so every fence line and code
  span stays in place, is ``RULE_6_TEXT`` and ``RULE_7_TEXT``, the text reviewed against design D6, since a rewording
  that reverses an obligation, or a fence line moved across a sentence, can pass every phrase and negation check
  above; a mismatch names the first sentence, in folded form, where each side differs.
- ``test_rule_8_is_the_no_commit_mode_only`` (UB-1): the first sentence after the ``### Rule 8:`` heading names the
  ``no-commit mode``.
- ``test_rule_8_defines_the_branches_and_the_entries`` (AC-2.3): one sentence of Rule 8 defines **untracked only**
  with ``does not track``, ``install_mode.py exclude`` and ``before``, and one names ``build/`` and ``/lib/`` with
  ``left out`` (design D4's entry rule).
- ``test_every_row_of_rule_8_takes_one_branch`` (AC-2.3, AC-7.2, #179 AC-7.4): Rule 8's table, parsed row by row, has
  two cells a row; each branch cell starts with exactly one of "untracked only", "shipped command:" and "skipped: #"
  and names no other, and a skipped row names at least one issue and only issues of #172, #176, #178 and #183, so no
  row names #180 or #179 as a skipped step.
- ``test_rule_8_has_a_row_for_each_diverging_step`` (AC-2.3, AC-3.1, AC-4.1, AC-7.2, #179 AC-7.1 to AC-7.3, #179
  UB-6): for each diverging step design #177 D7 lists, as #180 D8 and #179 C7 change them, exactly one row's step cell
  names the step's phrases, and its branch cell starts with the step's branch and names the step's issues; the Part
  8.1 row names ``CLAUDE.local.md``, ``instructions --from`` and ``merging an existing``, the Part 11 marker row
  ``install_mode.py marker``, the hooks row the shipped command of #181; the Part 4 row takes "untracked only" and
  names ``python -m pip install``, ``"bandit[toml]"`` with its quotes and #180, and the row of Part 11 checklist items
  4, 5 takes "untracked only" and names #180, ``bandit finding`` and ``addopts``. The rows #179 C7 writes take
  "shipped command": the hook files' row and the Part 2.3 ``core.hooksPath`` row name ``python scripts/setup_hooks.py
  --hook-source <staging>/templates/githooks`` (#179 AC-7.1), the Part 2.3 row also ``absolute``,
  ``framework-hooks``, ``.git/hooks``, ``Cowardly refusing``, ``husky`` and ``session start`` (#179 AC-7.2); the row
  of Part 11 checklist items 3 and 5a's pre-push sentence names ``core.hooksPath``, ``framework-hooks``, ``own
  pre-commit hook``, ``run_checks.py`` and ``local run``, its step cell neither ``5b`` nor ``14``, and the row of
  items 5b, 14 is skipped naming #172, its step cell neither ``items 3`` nor ``5a`` (#179 AC-7.3). Every other step
  holds as before (#179 UB-6). Issue #209 deletes Part 2.2 item 5 (its design C5): the step cell of the hook files'
  row names ``items 1, 2, 4`` and neither ``items 1, 2, 4, 5`` nor ``scripts/setup-hooks.sh``, and the Part 2.3
  ``core.hooksPath`` row still holds (UB-10).
- ``test_no_cell_of_rule_8_names_issue_179`` (#179 AC-7.4): no cell of Rule 8's table names #179.
- ``test_no_text_says_the_gate_skips_a_no_commit_install`` (#179 AC-7.4): no sentence of the prompt, prose, fenced
  block or table line, names both ``gate_git_hooks.py`` and "no-commit install is skipped".
- ``test_rule_8_asks_the_disclosure_question`` (#172 AC-6.6, AC-6.7): among Rule 8's question blocks exactly one
  has a first line naming ``disclose``; it is at most five lines and its option lines are exactly
  ``required (Recommended)`` then ``not-required``, the recommended option first; one prose sentence of Rule 8 names
  ``install_mode.py set --mode no-commit --disclosure <answer>``; and Rule 8 no longer names "the work session's
  tracker writes and merge (#172)" among the capabilities the mode lacks.
- ``test_rule_8_asks_the_team_question`` (#191 AC-6.2, AC-6.3): among Rule 8's question blocks exactly one has a first
  line naming ``team``, and it comes after the disclosure question's block; it is at most five lines, its option lines
  are exactly ``alone (Recommended)`` then ``team``, the alone option names the ``local lock`` and the team option the
  ``claims place``, ``private`` and "every contributor can write". One prose sentence of Rule 8 holds the team
  question, the five-line shape of ``continuous-work.md``, "one message", with no negation word in the clause before
  it, the disclosure question and "whenever that is asked"; one holds the team answer, the claims place, ``private``,
  ``--claims <place>`` and the disclosure ``set``; one holds every contributor, the ``Write role`` with GitHub's
  role page, "deleting a label" and ``Planner or above`` with GitLab's labels page; and one holds the fine-grained
  token with its quote and its page, the target's owner, "selects both", and for another owner the ``personal access
  token (classic)`` with its quote (design #191 C7).
- ``test_part_11_item_16_checks_the_status`` (AC-2.4): the one item ``16.`` of Part 11's Verification checklist names
  ``git status --porcelain --untracked-files=all``, "prints nothing", ``install_mode.py exclude``, ``.gitignore``,
  ``re-included``, ``deletes`` and "Files preserved / merged"; and, as issue #231 AC-1.3 has its remedy take the form
  Rule 8 gives every ``exclude``, one of its sentences names ``--entries-file`` with no negation word in the clause
  before it, the messages naming this as ``#231 AC-1.3``.
- ``test_the_situation_names_the_install_mode`` (AC-2.4): the ``## Situation`` of Part 11's report template has one
  ``- Install mode:`` line naming ``committed`` and ``no-commit`` and a ``- Skipped in the no-commit mode:`` line.
- ``test_part_5_3_copies_the_script_beside_the_settings_accessor`` (UB-1): one sentence of Part 5.3 copies
  ``src/payload/scripts/framework_settings.py`` to ``scripts/framework_settings.py`` and names
  ``src/payload/scripts/install_mode.py`` and ``scripts/install_mode.py``.
- ``test_the_committed_install_keeps_its_wording`` (UB-1): Part 8.1 still holds "Create or merge a root CLAUDE.md"
  and Part 12.2 "Replace the hooks block of .claude/settings.json".
- ``test_the_shipped_python_list_names_the_script`` (UB-1, D9): the prompt's "Shipped Python" list names
  ``scripts/install_mode.py``.
- ``test_the_templates_readme_ships_the_script_always`` (UB-1, D9): one row of the "Shipped Python" table of
  ``templates/README.md`` is ``scripts/install_mode.py``, and its "When to use" cell starts with "Always".
- ``test_the_map_names_the_script`` (UB-1, D9): one bullet of the map's ``## Layout`` names
  ``src/payload/scripts/install_mode.py``, ``framework-install-mode.json``, Rule 8 and ``e2e_install_mode.py``.

A section is found by its heading inside the test body: each cut runs from its start, which occurs exactly once in
the text cut so far, to the first match of its end after it that lies outside a fenced block (the report template's
own headings lie inside one), else to the end of that text; a section with nothing after its start fails, so a
missing heading such as ``### Rule 8:`` fails an assertion that names it. Every file's existence is asserted before
it is read. Phrases are matched on plain text: whitespace runs, line breaks included, folded to one space, backticks
dropped, case ignored. A phrase that starts or ends with a word character matches only as a whole token; one that
names a path (holds a ``/``) matches only where no path character precedes it, so ``scripts/install_mode.py`` is
not found inside ``src/payload/scripts/install_mode.py``, while any other phrase may follow a directory or a module
name, so ``install_mode.py exclude`` is found in ``<staging>/src/payload/scripts/install_mode.py exclude`` and
``gettempdir`` in ``tempfile.gettempdir()``. Where phrases must be stated together, one sentence holds them all; a
sentence never spans two paragraphs or two top-level bullets, and fenced blocks and table lines are not prose. The
clause before a phrase runs from the last comma, semicolon or colon ahead of its first match, else from the
sentence's start, to that match; a negation word (``NEGATIONS``) is matched there as a whole token, so the ``not`` of
``not-installed`` and the ``no`` of ``no-commit`` are none.

Run: ``python scripts/run_tests.py test/test_install_mode_texts.py``.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
SETUP_CLAUDE = "prompts/setup-claude.txt"
TEMPLATES_README = "templates/README.md"
LLM_MAP = "docs/forLLMConsumption.md"

# The criteria, as the failure messages name them.
AC_1_1 = "AC-1.1"
AC_1_2 = "AC-1.2"
AC_2_3 = "AC-2.3"
AC_2_4 = "AC-2.4"
AC_3_1 = "AC-3.1"
AC_4_1 = "AC-4.1"
AC_5_1 = "AC-5.1"
AC_5_2 = "AC-5.2"
AC_7_2 = "AC-7.2"
UB_1 = "UB-1"
# Issue #179's own Requirement 7 (its design C7): its ids repeat those of #180, so each names its issue.
AC_7_1_OF_179 = "#179 AC-7.1"
AC_7_2_OF_179 = "#179 AC-7.2"
AC_7_3_OF_179 = "#179 AC-7.3"
AC_7_4_OF_179 = "#179 AC-7.4"
# Issue #231's criterion: its ids repeat those of #177, so it names its issue.
AC_1_3_OF_231 = "#231 AC-1.3"

# The headings and opening words each section starts at.
RULE_6 = "### Rule 6:"
RULE_7 = "### Rule 7:"
RULE_8 = "### Rule 8:"
PART_5_3 = "### Part 5.3 —"
PART_8_1 = "### Part 8.1 —"
PART_11 = "## PART 11 —"
PART_12_2 = "### Part 12.2 —"
VERIFICATION_CHECKLIST = "### Verification checklist"
REPORT = "### Report"
SITUATION = "## Situation"
SHIPPED_PYTHON = "### Shipped Python"
SHIPPED_PYTHON_TABLE = "| Shipped Python:"
LAYOUT = "## Layout"

# What ends a section: the next part of the same or a higher level; a blank line ends a table.
SUBSECTION_END_RE = re.compile(pattern=r"^(?:#{1,3} |---[ \t]*$)", flags=re.MULTILINE)
H1_TO_H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H1_TO_H3_END_RE = re.compile(pattern=r"^#{1,3} ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)
BLANK_LINE_END_RE = re.compile(pattern=r"^[ \t]*$", flags=re.MULTILINE)
# A Verification checklist item opens with its number at the start of a line (`5.`, `5a.`, `11b.`).
CHECKLIST_ITEM_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
ITEM_16_RE = re.compile(pattern=r"^16\. ", flags=re.MULTILINE)
ITEM_16 = "16."

# Fenced blocks, tables and the question block.
FENCE_LINE_RE = re.compile(pattern=r"^[ \t]*```[^\n]*$", flags=re.MULTILINE)
FENCED_BLOCK_RE = re.compile(
    pattern=r"^[ \t]*```[^\n]*\n(?P<body>.*?)^[ \t]*```[ \t]*$", flags=re.MULTILINE | re.DOTALL
)
FENCED_BODY = "body"
TABLE_MARK = "|"
TABLE_RULE_RE = re.compile(pattern=r"^\|(?:[ \t]*:?-+:?[ \t]*\|)+[ \t]*$")
TABLE_CELLS = 2
OPTION_MARK = "- "
OPTION_LABEL_END = ":"
QUESTION_MARK = "?"
# `continuous-work.md`: a question is five lines at most.
MAX_QUESTION_LINES = 5

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=- )")
BULLET_BOUNDARY_RE = re.compile(pattern=r"\n(?=- )")
WORD_CHAR_RE = re.compile(pattern=r"\w")
ISSUE_RE = re.compile(pattern=r"#(\d+)")
NO_PATH_CHARACTER_BEFORE = r"(?<![\w./-])"
NO_NAME_CHARACTER_BEFORE = r"(?<![\w-])"
NO_PATH_CHARACTER_AFTER = r"(?![\w-]|\.[\w-])"
PATH_SEPARATOR = "/"
CODE_MARK = "`"
LINE_FEED = "\n"
PARAGRAPH_BREAK = "\n\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# The mode script (design D1) and the commands the prompt runs (D3, D6, D7).
SCRIPT_SOURCE = "src/payload/scripts/install_mode.py"
SCRIPT_INSTALLED = "scripts/install_mode.py"
STAGED_SCRIPT = "<staging>/src/payload/scripts/install_mode.py"
GET_COMMAND = "install_mode.py get"
SET_COMMAND = "install_mode.py set --mode"
EXCLUDE_COMMAND = "install_mode.py exclude"
# #231 AC-1.3: every `exclude` setup runs takes its entries from a file, never as arguments.
ENTRIES_FILE_OPTION = "--entries-file"
MARKER_COMMAND = "install_mode.py marker"
INSTRUCTIONS_COMMAND = "instructions --from"
HOOKS_COMMAND = "hooks.py registration --local --no-commit"
STATUS_COMMAND = "git status --porcelain --untracked-files=all"
# The answers of `get` (D3) and the option labels of the question (D6), in their order.
MODE_COMMITTED = "committed"
MODE_NO_COMMIT = "no-commit"
NOT_INSTALLED = "not-installed"
OPTION_LABELS = ("committed (Recommended)", MODE_NO_COMMIT)

# AC-1.1, AC-1.2, AC-5.1, AC-5.2: Rules 6 and 7 (D6).
RULE_6_NAME = "Rule 6"
RULE_7_NAME = "Rule 7"
RULE_8_NAME = "Rule 8"
ASK = "ask"
ASK_NOTHING = "ask nothing"
WRITE_NOTHING_SENTENCE = ("write nothing in the target's working tree or git directory", "until it is answered")
RULE_7_FIRST_SENTENCE = (RULE_7_NAME, "pin", "export", "first")
STAGING_SENTENCE = (
    "staging directory",
    "outside the target's working tree and git directory",
    "tempfile.mkdtemp",
    "gettempdir",
)
ONE_MESSAGE = "one message"
# A negation word in the clause before an obligation's verb turns the obligation around; a clause mark ends a clause.
NEGATIONS = ("never", "not", "no", "nothing", "don't")
CLAUSE_MARK_RE = re.compile(pattern=r"[,;:]")
RECORD_SENTENCE = (SET_COMMAND, "before any other write")
INSTALL_STATE_ITEM = "- Install state?"
INSTALL_STATE_PHRASES = (STAGED_SCRIPT, GET_COMMAND, "target root", MODE_COMMITTED, MODE_NO_COMMIT, NOT_INSTALLED)
RECORDED_MODE_SENTENCE = (MODE_COMMITTED, MODE_NO_COMMIT, ASK_NOTHING, "apply that mode")
PARTIAL_PRIOR_SETUP = "partial prior setup"
# The criteria Rules 6 and 7 state as a whole, difflib's tag for a run of sentences both sides share, and what stands
# for a side that holds no sentence where the two part.
REVIEWED_TEXT_CRITERIA = (AC_1_1, AC_1_2, AC_5_1, AC_5_2)
CRITERIA_SEPARATOR = ", "
EQUAL_OPCODE = "equal"
NO_SENTENCE = "(none)"

# AC-2.3, AC-3.1, AC-4.1, UB-1: Rule 8 (D4, D7), and AC-7.2 (#180 D8). The branch markers are lower case, as a branch
# cell is compared.
NO_COMMIT_MODE = "no-commit mode"
UNTRACKED_ONLY = "untracked only"
SHIPPED_COMMAND = "shipped command:"
SKIPPED = "skipped: #"
BRANCHES = (UNTRACKED_ONLY, SHIPPED_COMMAND, SKIPPED)
UNTRACKED_ONLY_SENTENCE = (UNTRACKED_ONLY, "does not track", EXCLUDE_COMMAND, "before")
LEFT_OUT_SENTENCE = ("build/", "/lib/", "left out")
# #179 AC-7.4: issue #179 provides the hook steps, so no skipped row names it.
SKIP_ISSUES = frozenset({172, 176, 178, 183})
ISSUE_172 = "#172"
ISSUE_179 = "#179"
ISSUE_180 = "#180"
ISSUE_181 = "#181"
ISSUE_183 = "#183"
LOCAL_INSTRUCTIONS = "CLAUDE.local.md"
MERGING_AN_EXISTING = "merging an existing"
# Issue #209 deletes Part 2.2 item 5, the copy of the bash setup script (design C5, C6): the hook files' row names the
# items left and neither the old enumeration nor the script.
HOOK_FILES_ITEMS = "items 1, 2, 4"
DELETED_HOOK_FILES_ITEMS = "items 1, 2, 4, 5"
DELETED_SETUP_SCRIPT = "scripts/setup-hooks.sh"
SETTINGS_SOURCE = "src/payload/scripts/framework_settings.py"
SETTINGS_INSTALLED = "scripts/framework_settings.py"
# AC-7.2: what the untracked-only rows of Part 4 and of Part 11 checklist items 4, 5 name (design #180 D8); the
# package keeps its double quotes, as Part 2.1 writes ".[dev,cdk]".
PIP_INSTALL = "python -m pip install"
BANDIT_PACKAGE = '"bandit[toml]"'
BANDIT_FINDING = "bandit finding"
ADDOPTS = "addopts"
# #179 AC-7.1 to AC-7.3: the no-commit hook steps' command and what their rows state (design #179 C7).
HOOK_SOURCE = "--hook-source"
SETUP_HOOKS_COMMAND = f"python scripts/setup_hooks.py {HOOK_SOURCE} <staging>/templates/githooks"
FRAMEWORK_HOOKS = "framework-hooks"
CORE_HOOKS_PATH = "core.hooksPath"
HOOKS_PATH_ROW_PHRASES = (
    SETUP_HOOKS_COMMAND,
    "absolute",
    FRAMEWORK_HOOKS,
    ".git/hooks",
    "Cowardly refusing",
    "husky",
    "session start",
)
NO_COMMIT_CHECKS_ROW_PHRASES = (CORE_HOOKS_PATH, FRAMEWORK_HOOKS, "own pre-commit hook", "run_checks.py", "local run")
ITEM_3 = "items 3"
ITEM_5A = "5a"
ITEM_5B = "5b"
ITEM_14 = "14"
# #179 AC-7.4: Part 12.1's bullet for the session-start gate no longer says that it skips a no-commit install.
GATE_GIT_HOOKS = "gate_git_hooks.py"
NO_COMMIT_INSTALL_SKIPPED = "no-commit install is skipped"
# Issue #172's Requirement 6 (its design C6): Rule 8's disclosure question, its option labels in their order, the
# command that records the answer, and the capability Rule 8 no longer lists as missing. Each id names its issue, as
# #179's do.
AC_6_6_OF_172 = "#172 AC-6.6"
AC_6_7_OF_172 = "#172 AC-6.7"
DISCLOSE = "disclose"
DISCLOSURE_OPTION_LABELS = ("required (Recommended)", "not-required")
DISCLOSURE_SET_COMMAND = f"{SET_COMMAND} {MODE_NO_COMMIT} --disclosure <answer>"
TRACKER_WRITES_AND_MERGE = "the work session's tracker writes and merge (#172)"
# Issue #191's Requirement 6 (its design C7): Rule 8's team question, asked in the disclosure question's message, its
# option labels in their order and what each option names, the record of a team answer, the roles a team answer needs
# with their pages, and the token it needs with its page and its quotes. Each id names its issue, as #172's do; each
# page is split across two literals only to keep 120 columns.
AC_6_2_OF_191 = "#191 AC-6.2"
AC_6_3_OF_191 = "#191 AC-6.3"
TEAM = "team"
ALONE_RECOMMENDED = "alone (Recommended)"
TEAM_OPTION_LABELS = (ALONE_RECOMMENDED, TEAM)
CLAIMS_PLACE = "claims place"
OPTION_PHRASES = (
    (ALONE_RECOMMENDED, ("local lock",)),
    (TEAM, (CLAIMS_PLACE, "private", "every contributor can write")),
)
TEAM_MESSAGE_SENTENCE = (
    "team question",
    "five-line shape",
    "continuous-work.md",
    ONE_MESSAGE,
    "disclosure question",
    "whenever that is asked",
)
CLAIMS_OPTION = "--claims <place>"
TEAM_RECORD_SENTENCE = ("team answer", CLAIMS_PLACE, "private", CLAIMS_OPTION, DISCLOSURE_SET_COMMAND)
GITHUB_ROLES_PAGE = (
    "https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/"
    "managing-repository-roles/repository-roles-for-an-organization"
)
GITLAB_LABELS_PAGE = "https://docs.gitlab.com/user/project/labels/"
TOKENS_PAGE = (
    "https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/"
    "managing-your-personal-access-tokens"
)
ROLES_SENTENCE = (
    "every contributor",
    "Write role",
    GITHUB_ROLES_PAGE,
    "deleting a label",
    "Planner or above",
    GITLAB_LABELS_PAGE,
)
TOKEN_SENTENCE = (
    "fine-grained personal access token",
    '"is limited to access resources owned by a single user or organization"',
    TOKENS_PAGE,
    "target's owner",
    "selects both",
    "another owner",
    "personal access token (classic)",
    '"can access every repository that you can access"',
)

# AC-2.4: Part 11's checklist item 16 and the report's Situation (D8); #231 AC-1.3: item 16's remedy names the file
# form, affirmed.
ITEM_16_PHRASES = (
    STATUS_COMMAND,
    "prints nothing",
    EXCLUDE_COMMAND,
    ENTRIES_FILE_OPTION,
    ".gitignore",
    "re-included",
    "deletes",
    "Files preserved / merged",
)
INSTALL_MODE_LINE = "- Install mode:"
SKIPPED_LINE = "- Skipped in the no-commit mode:"

# UB-1: the committed install's wording, the copy sentence of Part 5.3 (D1), and the docs (D9).
COPY_SENTENCE = (SETTINGS_SOURCE, SETTINGS_INSTALLED, SCRIPT_SOURCE, SCRIPT_INSTALLED)
CREATE_OR_MERGE = "Create or merge a root `CLAUDE.md`"
REPLACE_HOOKS = "Replace the `hooks` block of `.claude/settings.json`"
ALWAYS = "Always"
MAP_BULLET_PHRASES = (SCRIPT_SOURCE, "framework-install-mode.json", RULE_8_NAME, "e2e_install_mode.py")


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
    """``phrase`` in plain form, case ignored, as a whole token; a path phrase may not follow a path character."""
    plain = _plain(text=phrase)
    head = ""
    if WORD_CHAR_RE.match(string=plain[0]):
        head = NO_PATH_CHARACTER_BEFORE if PATH_SEPARATOR in plain else NO_NAME_CHARACTER_BEFORE
    tail = NO_PATH_CHARACTER_AFTER if WORD_CHAR_RE.match(string=plain[-1]) else ""
    return re.compile(pattern=head + re.escape(pattern=plain) + tail, flags=re.IGNORECASE)


def _names(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` names ``phrase``."""
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _missing(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """One line per phrase the plain ``text`` does not name."""
    return [f"does not name {phrase!r}" for phrase in phrases if not _names(text=text, phrase=phrase)]


def _named(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """One line per phrase the plain ``text`` names."""
    return [f"names {phrase!r}" for phrase in phrases if _names(text=text, phrase=phrase)]


def _fenced_bodies(*, text: str) -> list[str]:
    """The bodies of the fenced blocks of ``text``, as written."""
    return [match.group(FENCED_BODY) for match in FENCED_BLOCK_RE.finditer(string=text)]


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


def _sentence_holding(*, sentences: list[str], phrases: tuple[str, ...]) -> bool:
    """Whether one sentence names every phrase."""
    return any(not _missing(text=sentence, phrases=phrases) for sentence in sentences)


def _clause_before(*, sentence: str, phrase: str) -> str | None:
    """The text of the plain ``sentence`` from the last clause mark ahead of the first match of ``phrase``, else from
    its start, to that match; None where the sentence does not name ``phrase``."""
    match = _phrase_re(phrase=phrase).search(string=sentence)
    if match is None:
        return None
    head = sentence[: match.start()]
    marks = list(CLAUSE_MARK_RE.finditer(string=head))
    return head[marks[-1].end() :] if marks else head


def _affirms(*, sentence: str, phrase: str) -> bool:
    """Whether the plain ``sentence`` names ``phrase`` with no negation word in the clause before it."""
    clause = _clause_before(sentence=sentence, phrase=phrase)
    return clause is not None and not any(_names(text=clause, phrase=negation) for negation in NEGATIONS)


def _lines(*, text: str) -> list[str]:
    """The non-blank lines of ``text``, each in plain form."""
    return [_plain(text=line) for line in text.split(sep=LINE_FEED) if line.strip()]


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


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text.

    With ``outside_fences`` an ``end`` inside a fenced block that opens after ``start`` does not end the section; a
    cut that starts inside a fenced block (the report template's Situation) matches every ``end``.
    """

    start: str
    end: re.Pattern[str] | None = None
    outside_fences: bool = True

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
        """The section as written; it must hold something after its start."""
        text = _read(path=ROOT / self.path)
        for cut in self.cuts:
            text = cut.apply(text=text, where=self.where)
        start = self.cuts[-1].start
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after `{start}`"
        return text


def _gap_report(*, criterion: str, section: Section, gaps: list[str]) -> str:
    return f"{criterion}: {section.where} does not state what design #177 states:\n" + LINE_FEED.join(gaps)


PART_11_CUT = Cut(start=PART_11, end=H1_TO_H2_END_RE)
RULE_6_SECTION = Section(path=SETUP_CLAUDE, label="Rule 6", cuts=(Cut(start=RULE_6, end=SUBSECTION_END_RE),))
RULE_7_SECTION = Section(path=SETUP_CLAUDE, label="Rule 7", cuts=(Cut(start=RULE_7, end=SUBSECTION_END_RE),))
RULE_8_SECTION = Section(path=SETUP_CLAUDE, label="Rule 8", cuts=(Cut(start=RULE_8, end=SUBSECTION_END_RE),))
PART_5_3_SECTION = Section(path=SETUP_CLAUDE, label="Part 5.3", cuts=(Cut(start=PART_5_3, end=H2_TO_H3_END_RE),))
PART_8_1_SECTION = Section(path=SETUP_CLAUDE, label="Part 8.1", cuts=(Cut(start=PART_8_1, end=H2_TO_H3_END_RE),))
PART_12_2_SECTION = Section(path=SETUP_CLAUDE, label="Part 12.2", cuts=(Cut(start=PART_12_2, end=H2_TO_H3_END_RE),))
CHECKLIST_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 11 Verification checklist",
    cuts=(PART_11_CUT, Cut(start=VERIFICATION_CHECKLIST, end=H1_TO_H3_END_RE)),
)
SITUATION_SECTION = Section(
    path=SETUP_CLAUDE,
    label="Part 11 Report, Situation",
    cuts=(
        PART_11_CUT,
        Cut(start=REPORT, end=H1_TO_H3_END_RE),
        Cut(start=SITUATION, end=H2_END_RE, outside_fences=False),
    ),
)
SHIPPED_PYTHON_SECTION = Section(
    path=SETUP_CLAUDE, label="Shipped Python", cuts=(Cut(start=SHIPPED_PYTHON, end=H2_TO_H3_END_RE),)
)
README_TABLE_SECTION = Section(
    path=TEMPLATES_README, label="Shipped Python table", cuts=(Cut(start=SHIPPED_PYTHON_TABLE, end=BLANK_LINE_END_RE),)
)
MAP_LAYOUT_SECTION = Section(path=LLM_MAP, label="## Layout", cuts=(Cut(start=LAYOUT, end=H1_TO_H2_END_RE),))


# --- AC-1.1, AC-1.2, AC-5.1, AC-5.2: Rules 6 and 7 ask the install mode first -------------------------------------


def _is_question_block(*, body: str) -> bool:
    """Whether a fenced block's first line asks a question and is no list item."""
    lines = _lines(text=body)
    return bool(lines) and lines[0].endswith(QUESTION_MARK) and not lines[0].startswith(OPTION_MARK)


def _option_labels(*, lines: list[str]) -> list[str]:
    """The label of each option line, the text between its ``- `` and its first colon."""
    return [
        line[len(OPTION_MARK) :].partition(OPTION_LABEL_END)[0].strip()
        for line in lines
        if line.startswith(OPTION_MARK)
    ]


def test_rule_6_asks_the_install_mode_question() -> None:
    raw = RULE_6_SECTION.found()
    questions = [body for body in _fenced_bodies(text=raw) if _is_question_block(body=body)]
    assert len(questions) == 1, (
        f"{AC_1_1}: {RULE_6_SECTION.where} holds {len(questions)} question blocks (a fenced block whose first line "
        "asks a question), expected exactly one"
    )
    lines = _lines(text=questions[0])
    gaps = []
    if len(lines) > MAX_QUESTION_LINES:
        gaps.append(f"{AC_1_2}: the question block is {len(lines)} lines, at most {MAX_QUESTION_LINES} allowed")
    labels = _option_labels(lines=lines[1:])
    if labels != list(OPTION_LABELS):
        gaps.append(
            f"{AC_1_1}, {AC_1_2}: the option lines offer {labels}, expected exactly {list(OPTION_LABELS)}, the "
            "recommended option first"
        )
    assert not gaps, f"{RULE_6_SECTION.where} does not ask the install mode as D6 states:\n" + LINE_FEED.join(gaps)


def test_rule_6_writes_nothing_until_it_is_answered() -> None:
    sentences = _units(text=RULE_6_SECTION.found())
    gaps = []
    asking = [
        sentence
        for sentence in sentences
        if _names(text=sentence, phrase=NOT_INSTALLED)
        and _affirms(sentence=sentence, phrase=ASK)
        and not _names(text=sentence, phrase=ASK_NOTHING)
    ]
    if not asking:
        gaps.append(
            f"no sentence asks the question where get prints {NOT_INSTALLED!r}: one naming {ASK!r} with none of "
            f"{NEGATIONS} in the clause before it, and not {ASK_NOTHING!r}"
        )
    if not _sentence_holding(sentences=sentences, phrases=WRITE_NOTHING_SENTENCE):
        gaps.append(f"no sentence holds all of {WRITE_NOTHING_SENTENCE}")
    assert not gaps, _gap_report(criterion=AC_1_1, section=RULE_6_SECTION, gaps=gaps)


def test_rule_6_puts_rule_7_first() -> None:
    sentences = _units(text=RULE_6_SECTION.found())
    assert _sentence_holding(sentences=sentences, phrases=RULE_7_FIRST_SENTENCE), (
        f"{AC_1_1}: no sentence of {RULE_6_SECTION.where}'s discovery holds all of {RULE_7_FIRST_SENTENCE}"
    )


def test_rule_7_stages_outside_the_target() -> None:
    sentences = _units(text=RULE_7_SECTION.found())
    assert _sentence_holding(sentences=sentences, phrases=STAGING_SENTENCE), (
        f"{AC_1_1}: no sentence of {RULE_7_SECTION.where} holds all of {STAGING_SENTENCE}"
    )


ONE_MESSAGE_SITES = ((RULE_6_SECTION, RULE_7_NAME), (RULE_7_SECTION, RULE_6_NAME))


@pytest.mark.parametrize(
    argnames=("section", "other_rule"),
    argvalues=ONE_MESSAGE_SITES,
    ids=[f"{section.label} names {other_rule}" for section, other_rule in ONE_MESSAGE_SITES],
)
def test_both_questions_go_in_one_message(section: Section, other_rule: str) -> None:
    phrases = (ONE_MESSAGE, other_rule)
    holding = [
        sentence
        for sentence in _units(text=section.found())
        if not _missing(text=sentence, phrases=phrases) and _affirms(sentence=sentence, phrase=ONE_MESSAGE)
    ]
    assert holding, (
        f"{AC_1_2}: no sentence of {section.where} holds all of {phrases} with none of {NEGATIONS} in the clause "
        f"before {ONE_MESSAGE!r}"
    )


def test_rule_6_records_the_answer_first() -> None:
    sentences = _units(text=RULE_6_SECTION.found())
    assert _sentence_holding(sentences=sentences, phrases=RECORD_SENTENCE), (
        f"{AC_5_1}: no sentence of {RULE_6_SECTION.where} holds all of {RECORD_SENTENCE}"
    )


def _fenced_items(*, text: str) -> list[str]:
    """The top-level ``- `` items of every fenced block of ``text``, each in plain form."""
    return [_plain(text=item) for body in _fenced_bodies(text=text) for item in BULLET_BOUNDARY_RE.split(string=body)]


def test_rule_6_takes_the_state_from_the_script() -> None:
    raw = RULE_6_SECTION.found()
    opening = INSTALL_STATE_ITEM.lower()
    items = [item for item in _fenced_items(text=raw) if item.lower().startswith(opening)]
    gaps = []
    if len(items) == 1:
        gaps.extend(
            f"the {INSTALL_STATE_ITEM!r} line {gap}" for gap in _missing(text=items[0], phrases=INSTALL_STATE_PHRASES)
        )
    else:
        gaps.append(f"{len(items)} discovery lines open with {INSTALL_STATE_ITEM!r}, expected exactly one")
    if not _sentence_holding(sentences=_units(text=raw), phrases=RECORDED_MODE_SENTENCE):
        gaps.append(f"no sentence holds all of {RECORDED_MODE_SENTENCE}")
    if _names(text=_plain(text=raw), phrase=PARTIAL_PRIOR_SETUP):
        gaps.append(f"still says {PARTIAL_PRIOR_SETUP!r}")
    assert not gaps, _gap_report(criterion=AC_5_2, section=RULE_6_SECTION, gaps=gaps)


# The folded form of Rules 6 and 7 as reviewed against design D6, each the whole section with its fenced blocks and
# its backticks. The checks above sample phrases; these pin the text, so a rewording that reverses AC-1.1 or AC-1.2,
# or a fence line that moves a sentence into or out of a question block, cannot pass.
RULE_6_TEXT = (
    "### Rule 6: Detect the situation first, then act Before doing anything, run a short discovery and STATE which "
    "situation applies. Only Rule 7's pin and export come first: the install-state line runs the mode script from that "
    "export, which lies outside the target. ``` - Is this a git repo? (git rev-parse --is-inside-work-tree) - Does "
    ".kiro/ exist? (Kiro project → coexistence mode, Rule 0) - Does .claude/ already exist? (Rule 1 merge) - Install "
    "state? (python <staging>/src/payload/scripts/install_mode.py get, run from the target root: committed, no-commit "
    "or not-installed) - Is there a pyproject.toml / requirements*.txt / setup.py / Pipfile? - Does src/ , test/ , "
    "cdk/ exist? - What is the git host? (.git/config remote origin → GitHub / GitLab / none) - Host OS? (affects venv "
    "activation path and templates) ``` The install state decides the install mode: - `committed` or `no-commit`: ask "
    "nothing and apply that mode. - `not-installed`: ask the question below, in the five-line shape of "
    "`continuous-work.md`, in one message with Rule 7's question when that is asked too; write nothing in the target's "
    "working tree or git directory until it is answered; then run `python "
    "<staging>/src/payload/scripts/install_mode.py set --mode <answer>` from the target root before any other write. "
    "Rule 7's question stays open as today. - Where the first discovery line finds no git repository, `get` is not "
    "run: the committed install is taken, unasked, and no record is written. Any other non-zero exit of `get` stops "
    "setup before any write, its standard error quoted in the report. ``` How should the framework be installed in "
    "this repository? - committed (Recommended): its files are committed here and shared with everyone who clones the "
    "repository. - no-commit: its files stay in this clone only, hidden by the clone's exclude file; nothing is "
    'committed. ``` Record this as "Situation" at the top of the final report; it names the install mode.'
)
RULE_7_TEXT = (
    "### Rule 7: Install from the newest release Pin the framework as `prompts/update.txt` step 1 does: its newest "
    "release, the highest `vYYYY.MM.DD[.N]` tag the framework's `origin` lists, exported once into a staging directory "
    "(in an update, the release step 1 pinned). The staging directory, `<staging>` below, is a new directory created "
    "for this setup that only the operator can write, outside the target's working tree and git directory: "
    "`tempfile.mkdtemp`, given a `dir` outside the target where `tempfile.gettempdir()` lies inside it, as it does "
    "under an installed target's scoped temp (docs.python.org/3/library/tempfile.html). Read this prompt and every "
    "framework file it installs from that export, never from the framework's working tree. Part 11 records the release "
    "in the marker. How the project takes later releases is the setting `update.mode`. Ask the operator once, at the "
    "start, in the five-line shape of `continuous-work.md`, and go on with the setup while the question is open: ``` "
    "How should this project take framework updates? - ask (Recommended): a daily check; each new release waits for "
    "your approval on its update issue. - auto: a daily check; the next free worker installs each new release through "
    "a reviewed PR. - off: no check; you run prompts/update.txt by hand when you want an update. ``` The question is "
    "not asked when `config/framework.json` already sets `update.mode`. When it is still unanswered by Part 5.3, which "
    "records the answer, the default `ask` stands and the report says so. When Rule 6 asks the install-mode question, "
    "both questions go in one message."
)
# Each rule's section, its reviewed text, and the name of the constant that holds that text.
REVIEWED_RULES = (
    (RULE_6_SECTION, RULE_6_TEXT, "RULE_6_TEXT"),
    (RULE_7_SECTION, RULE_7_TEXT, "RULE_7_TEXT"),
)


def _first_differing_sentences(*, reviewed: str, found: str) -> tuple[str, str]:
    """The first sentence of each folded text where the two part, ``NO_SENTENCE`` for a side that holds none there."""
    reviewed_sentences = SENTENCE_END_RE.split(string=reviewed)
    found_sentences = SENTENCE_END_RE.split(string=found)
    matcher = difflib.SequenceMatcher(isjunk=None, a=reviewed_sentences, b=found_sentences, autojunk=False)
    for opcode, reviewed_first, reviewed_last, found_first, found_last in matcher.get_opcodes():
        if opcode != EQUAL_OPCODE:
            return (
                reviewed_sentences[reviewed_first] if reviewed_first < reviewed_last else NO_SENTENCE,
                found_sentences[found_first] if found_first < found_last else NO_SENTENCE,
            )
    return NO_SENTENCE, NO_SENTENCE


def _reviewed_text_report(*, section: Section, constant: str, reviewed: str, found: str) -> str:
    reviewed_sentence, found_sentence = _first_differing_sentences(reviewed=reviewed, found=found)
    return LINE_FEED.join(
        (
            f"{CRITERIA_SEPARATOR.join(REVIEWED_TEXT_CRITERIA)}: {section.where} is not the text reviewed against "
            f"design #177 D6 ({constant}). The rule's text is the contract: re-review the change against design #177 "
            f"D6 and update {constant}.",
            f"first differing sentence, reviewed: {reviewed_sentence!r}",
            f"first differing sentence, found:    {found_sentence!r}",
        )
    )


@pytest.mark.parametrize(
    argnames=("section", "reviewed", "constant"),
    argvalues=REVIEWED_RULES,
    ids=[section.label for section, _reviewed, _constant in REVIEWED_RULES],
)
def test_rules_6_and_7_keep_their_reviewed_text(section: Section, reviewed: str, constant: str) -> None:
    found = _folded(text=section.found())
    assert found == reviewed, _reviewed_text_report(section=section, constant=constant, reviewed=reviewed, found=found)


# --- AC-2.3, AC-3.1, AC-4.1, AC-7.2, UB-1: Rule 8 governs every diverging step in the no-commit mode ---------------


def test_rule_8_is_the_no_commit_mode_only() -> None:
    body = RULE_8_SECTION.found().partition(LINE_FEED)[2]
    sentences = _units(text=body)
    assert sentences, f"{UB_1}: {RULE_8_SECTION.where} holds no sentence after its heading"
    assert _names(text=sentences[0], phrase=NO_COMMIT_MODE), (
        f"{UB_1}: the first sentence of {RULE_8_SECTION.where} does not name {NO_COMMIT_MODE!r}: {sentences[0]!r}"
    )


def test_rule_8_defines_the_branches_and_the_entries() -> None:
    sentences = _units(text=RULE_8_SECTION.found())
    gaps = [
        f"no sentence outside the table holds all of {phrases}"
        for phrases in (UNTRACKED_ONLY_SENTENCE, LEFT_OUT_SENTENCE)
        if not _sentence_holding(sentences=sentences, phrases=phrases)
    ]
    assert not gaps, _gap_report(criterion=AC_2_3, section=RULE_8_SECTION, gaps=gaps)


def _table_rows(*, section: Section) -> list[list[str]]:
    """The rows of the section's table below its header and rule lines, each a list of its cells in plain form."""
    unfenced = FENCED_BLOCK_RE.sub(repl=PARAGRAPH_BREAK, string=section.found())
    lines = [line.strip() for line in unfenced.split(sep=LINE_FEED) if line.strip().startswith(TABLE_MARK)]
    assert len(lines) > 2, f"{section.where} holds no table of a header line, a rule line and at least one row"
    assert TABLE_RULE_RE.match(string=lines[1]), f"{section.where}: the table's second line is no rule: {lines[1]!r}"
    return [[_plain(text=cell) for cell in line.strip(TABLE_MARK).split(sep=TABLE_MARK)] for line in lines[2:]]


def _skip_issue_gaps(*, step: str, branch: str) -> list[str]:
    """What a skipped branch cell lacks: at least one issue, and only issues of the siblings that provide a step."""
    issues = [int(number) for number in ISSUE_RE.findall(string=branch)]
    if issues and all(issue in SKIP_ISSUES for issue in issues):
        return []
    return [
        f"{step!r}: the skipped branch {branch!r} names the issues {issues}, expected at least one and only issues of "
        f"{sorted(SKIP_ISSUES)}"
    ]


def _row_gaps(*, row: list[str]) -> list[str]:
    """What one row of Rule 8's table lacks: two cells, and a branch cell that takes exactly one branch."""
    if len(row) != TABLE_CELLS:
        return [f"{row}: {len(row)} cells, expected {TABLE_CELLS}"]
    step, branch = row
    lowered = branch.lower()
    opening = [name for name in BRANCHES if lowered.startswith(name)]
    named = [name for name in BRANCHES if name in lowered]
    gaps = []
    if len(opening) != 1 or len(named) != 1:
        gaps.append(
            f"{step!r}: the branch cell {branch!r} starts with {opening} and names {named}, expected exactly one "
            f"of {BRANCHES}"
        )
    if lowered.startswith(SKIPPED):
        gaps.extend(_skip_issue_gaps(step=step, branch=branch))
    return gaps


def test_every_row_of_rule_8_takes_one_branch() -> None:
    gaps = [gap for row in _table_rows(section=RULE_8_SECTION) for gap in _row_gaps(row=row)]
    assert not gaps, _gap_report(criterion=AC_2_3, section=RULE_8_SECTION, gaps=gaps)


@dataclass(frozen=True)
class DivergingStep:
    """One diverging step of design D7: the phrases its step cell names, its branch, what its branch cell names, and
    the phrases its step cell no longer names (``absent``)."""

    label: str
    step: tuple[str, ...]
    branch: str
    names: tuple[str, ...] = ()
    criterion: str = AC_2_3
    absent: tuple[str, ...] = ()


DIVERGING_STEPS = (
    DivergingStep(label="Rule 1 merge into a tracked file", step=("Rule 1",), branch=UNTRACKED_ONLY),
    DivergingStep(label="Part 0.1 .mcp.json", step=("Part 0.1", ".mcp.json"), branch=UNTRACKED_ONLY),
    DivergingStep(label="Parts 0.2, 5.1 permissions", step=("0.2", "5.1", "permissions"), branch=UNTRACKED_ONLY),
    DivergingStep(
        label="Part 2.2 items 1, 2, 4 the hook files",
        step=("Part 2.2", HOOK_FILES_ITEMS, ".pre-commit-config.yaml", ".githooks/", ".secrets.baseline"),
        branch=SHIPPED_COMMAND,
        names=(SETUP_HOOKS_COMMAND,),
        criterion=AC_7_1_OF_179,
        absent=(DELETED_HOOK_FILES_ITEMS, DELETED_SETUP_SCRIPT),
    ),
    DivergingStep(label="Part 2.2 item 3 the check scripts", step=("Part 2.2", "item 3"), branch=UNTRACKED_ONLY),
    DivergingStep(
        label="Part 2.3 core.hooksPath",
        step=("Part 2.3", CORE_HOOKS_PATH),
        branch=SHIPPED_COMMAND,
        names=HOOKS_PATH_ROW_PHRASES,
        criterion=CRITERIA_SEPARATOR.join((AC_7_1_OF_179, AC_7_2_OF_179)),
    ),
    DivergingStep(
        label="Parts 3, 12.4, 13.1 .gitignore lines", step=("12.4", "13.1", ".gitignore"), branch=UNTRACKED_ONLY
    ),
    DivergingStep(
        label="Part 4 pyproject.toml",
        step=("Part 4", "pyproject.toml"),
        branch=UNTRACKED_ONLY,
        names=(PIP_INSTALL, BANDIT_PACKAGE, ISSUE_180),
        criterion=AC_7_2,
    ),
    DivergingStep(
        label="Part 5.3 the copies", step=("Part 5.3", SCRIPT_INSTALLED, SETTINGS_INSTALLED), branch=UNTRACKED_ONLY
    ),
    DivergingStep(
        label="Part 5.3 the update labels",
        step=("Part 5.3", "framework_update_issue.py labels"),
        branch=SKIPPED,
        names=(ISSUE_183,),
    ),
    DivergingStep(label="Part 5.4 the reaper", step=("Part 5.4",), branch=UNTRACKED_ONLY),
    DivergingStep(
        label="Parts 6.2, 12.2 the hooks block",
        step=("6.2", "12.2"),
        branch=SHIPPED_COMMAND,
        names=(HOOKS_COMMAND, ISSUE_181),
    ),
    DivergingStep(label="Part 7 the CI jobs", step=("Part 7",), branch=SKIPPED, names=(ISSUE_172,)),
    DivergingStep(label="Part 7.1 the steward", step=("Part 7.1",), branch=SKIPPED, names=(ISSUE_172,)),
    DivergingStep(
        label="Part 8.1 CLAUDE.md",
        step=("Part 8.1",),
        branch=UNTRACKED_ONLY,
        names=(LOCAL_INSTRUCTIONS, INSTRUCTIONS_COMMAND, MERGING_AN_EXISTING),
        criterion=AC_3_1,
    ),
    DivergingStep(
        label="Parts 8.2, 8.3, 12.1, 13.1 the .claude/ files", step=("8.2", "8.3", "12.1"), branch=UNTRACKED_ONLY
    ),
    DivergingStep(label="Part 9 the docs", step=("Part 9",), branch=UNTRACKED_ONLY),
    DivergingStep(
        label="Part 10 .vscode/settings.json", step=("Part 10", ".vscode/settings.json"), branch=UNTRACKED_ONLY
    ),
    DivergingStep(
        label="Part 11 the marker",
        step=("Part 11", "marker"),
        branch=UNTRACKED_ONLY,
        names=(MARKER_COMMAND,),
        criterion=AC_4_1,
    ),
    DivergingStep(label="Part 11 checklist items 6, 7", step=("Part 11", "6, 7"), branch=UNTRACKED_ONLY),
    DivergingStep(
        label="Part 11 checklist items 4, 5",
        step=("Part 11", "4, 5"),
        branch=UNTRACKED_ONLY,
        names=(ISSUE_180, BANDIT_FINDING, ADDOPTS),
        criterion=AC_7_2,
    ),
    DivergingStep(
        label="Part 11 checklist items 3, 5a",
        step=("Part 11", ITEM_3, ITEM_5A, "pre-push sentence"),
        branch=SHIPPED_COMMAND,
        names=NO_COMMIT_CHECKS_ROW_PHRASES,
        criterion=AC_7_3_OF_179,
        absent=(ITEM_5B, ITEM_14),
    ),
    DivergingStep(
        label="Part 11 checklist items 5b, 14",
        step=("Part 11", ITEM_5B, ITEM_14),
        branch=SKIPPED,
        names=(ISSUE_172,),
        criterion=AC_7_3_OF_179,
        absent=(ITEM_3, ITEM_5A),
    ),
)


@pytest.mark.parametrize(
    argnames="diverging", argvalues=DIVERGING_STEPS, ids=[diverging.label for diverging in DIVERGING_STEPS]
)
def test_rule_8_has_a_row_for_each_diverging_step(diverging: DivergingStep) -> None:
    rows = [row for row in _table_rows(section=RULE_8_SECTION) if len(row) == TABLE_CELLS]
    matching = [row for row in rows if not _missing(text=row[0], phrases=diverging.step)]
    assert len(matching) == 1, (
        f"{AC_2_3}: {len(matching)} rows of {RULE_8_SECTION.where}'s table have a step cell naming all of "
        f"{diverging.step}, expected exactly one"
    )
    step, branch = matching[0]
    branch_gaps = [] if branch.lower().startswith(diverging.branch) else [f"does not start with {diverging.branch!r}"]
    branch_gaps.extend(_missing(text=branch, phrases=diverging.names))
    gaps = [f"its branch cell {gap}" for gap in branch_gaps]
    gaps.extend(f"its step cell {gap}" for gap in _named(text=step, phrases=diverging.absent))
    assert not gaps, (
        f"{diverging.criterion}: the row {step!r} of {RULE_8_SECTION.where}'s table has the branch cell {branch!r}:\n"
        + LINE_FEED.join(gaps)
    )


def test_no_cell_of_rule_8_names_issue_179() -> None:
    naming = [
        cell for row in _table_rows(section=RULE_8_SECTION) for cell in row if _names(text=cell, phrase=ISSUE_179)
    ]
    assert not naming, (
        f"{AC_7_4_OF_179}: {len(naming)} cells of {RULE_8_SECTION.where}'s table name {ISSUE_179}, expected none:\n"
        + LINE_FEED.join(repr(cell) for cell in naming)
    )


def _every_sentence(*, text: str) -> list[str]:
    """The sentences of ``text`` in plain form: its prose sentences, then those of each paragraph of each fenced
    block, then those of each table line, so a negative check reads every line of the text."""
    fenced = [
        sentence
        for body in _fenced_bodies(text=text)
        for block in BLOCK_BOUNDARY_RE.split(string=body)
        for sentence in _sentences(text=block)
    ]
    tabled = [
        sentence
        for line in text.split(sep=LINE_FEED)
        if line.lstrip().startswith(TABLE_MARK)
        for sentence in _sentences(text=line)
    ]
    return _units(text=text) + fenced + tabled


def test_no_text_says_the_gate_skips_a_no_commit_install() -> None:
    phrases = (GATE_GIT_HOOKS, NO_COMMIT_INSTALL_SKIPPED)
    holding = [
        sentence
        for sentence in _every_sentence(text=_read(path=ROOT / SETUP_CLAUDE))
        if not _missing(text=sentence, phrases=phrases)
    ]
    assert not holding, (
        f"{AC_7_4_OF_179}: {len(holding)} sentences of {SETUP_CLAUDE} hold all of {phrases}, expected none, since "
        "design #179 C7 makes the statement false:\n" + LINE_FEED.join(repr(sentence) for sentence in holding)
    )


# --- #172 AC-6.6, AC-6.7: Rule 8 asks the disclosure question and no longer lacks the work session ----------------


def _question_blocks(*, text: str) -> list[list[str]]:
    """The lines, each in plain form, of every question block among the fenced blocks of ``text``, in their order."""
    return [_lines(text=body) for body in _fenced_bodies(text=text) if _is_question_block(body=body)]


def _blocks_asking(*, blocks: list[list[str]], phrase: str) -> list[int]:
    """The positions of the question blocks whose question, their first line, names ``phrase``."""
    return [position for position, lines in enumerate(blocks) if _names(text=lines[0], phrase=phrase)]


def _question_shape_gaps(*, lines: list[str], labels: tuple[str, ...], criterion: str) -> list[str]:
    """What one question block lacks: at most five lines, and option lines offering ``labels`` exactly, the
    recommended option first."""
    gaps = []
    if len(lines) > MAX_QUESTION_LINES:
        gaps.append(f"{criterion}: the question block is {len(lines)} lines, at most {MAX_QUESTION_LINES} allowed")
    offered = _option_labels(lines=lines[1:])
    if offered != list(labels):
        gaps.append(
            f"{criterion}: the option lines offer {offered}, expected exactly {list(labels)}, the recommended option "
            "first"
        )
    return gaps


def _asking_gap(*, asking: list[int], phrase: str, criterion: str) -> list[str]:
    """The gap line, empty when exactly one question block of Rule 8 asks a question naming ``phrase``."""
    if len(asking) == 1:
        return []
    return [
        f"{criterion}: {len(asking)} question blocks (a fenced block whose first line asks a question) ask a question "
        f"naming {phrase!r}, expected exactly one"
    ]


def _disclosure_question_gaps(*, blocks: list[list[str]]) -> list[str]:
    """What Rule 8's question blocks lack: exactly one whose question names the disclosure, of at most five lines and
    offering ``DISCLOSURE_OPTION_LABELS`` exactly, the recommended option first."""
    asking = _blocks_asking(blocks=blocks, phrase=DISCLOSE)
    gaps = _asking_gap(asking=asking, phrase=DISCLOSE, criterion=AC_6_6_OF_172)
    if gaps:
        return gaps
    return _question_shape_gaps(lines=blocks[asking[0]], labels=DISCLOSURE_OPTION_LABELS, criterion=AC_6_6_OF_172)


def test_rule_8_asks_the_disclosure_question() -> None:
    raw = RULE_8_SECTION.found()
    gaps = _disclosure_question_gaps(blocks=_question_blocks(text=raw))
    if not _sentence_holding(sentences=_units(text=raw), phrases=(DISCLOSURE_SET_COMMAND,)):
        gaps.append(f"{AC_6_6_OF_172}: no prose sentence names {DISCLOSURE_SET_COMMAND!r}")
    if _names(text=_plain(text=raw), phrase=TRACKER_WRITES_AND_MERGE):
        gaps.append(f"{AC_6_7_OF_172}: still names {TRACKER_WRITES_AND_MERGE!r} among the capabilities the mode lacks")
    assert not gaps, f"{RULE_8_SECTION.where} does not ask as design #172 C6 states:\n" + LINE_FEED.join(gaps)


# --- #191 AC-6.2, AC-6.3: Rule 8 asks the team question and names what a team answer needs ------------------------


def _option_phrase_gaps(*, lines: list[str]) -> list[str]:
    """What the team question's option lines lack: each option ``OPTION_PHRASES`` names states its phrases."""
    gaps = []
    for label, phrases in OPTION_PHRASES:
        for option in [line for line in lines[1:] if _option_labels(lines=[line]) == [label]]:
            gaps.extend(
                f"{AC_6_2_OF_191}: the {label!r} option {gap}" for gap in _missing(text=option, phrases=phrases)
            )
    return gaps


def _team_question_gaps(*, blocks: list[list[str]]) -> list[str]:
    """What Rule 8's question blocks lack: exactly one whose question names the team, after the disclosure question's
    block, of at most five lines, offering ``TEAM_OPTION_LABELS`` exactly, each option stating its phrases."""
    asking = _blocks_asking(blocks=blocks, phrase=TEAM)
    gaps = _asking_gap(asking=asking, phrase=TEAM, criterion=AC_6_2_OF_191)
    if gaps:
        return gaps
    position = asking[0]
    disclosure = _blocks_asking(blocks=blocks, phrase=DISCLOSE)
    if len(disclosure) != 1 or disclosure[0] >= position:
        gaps.append(
            f"{AC_6_2_OF_191}: the team question is question block {position + 1}, expected it after the one "
            f"disclosure question's block; the question blocks asking about {DISCLOSE!r} are {disclosure}"
        )
    lines = blocks[position]
    gaps.extend(_question_shape_gaps(lines=lines, labels=TEAM_OPTION_LABELS, criterion=AC_6_2_OF_191))
    gaps.extend(_option_phrase_gaps(lines=lines))
    return gaps


def _sentence_gap(*, sentences: list[str], phrases: tuple[str, ...], criterion: str) -> list[str]:
    """The gap line, empty when one prose sentence holds every phrase; it names what the closest sentence lacks."""
    lacking = [_missing(text=sentence, phrases=phrases) for sentence in sentences]
    if any(not missing for missing in lacking):
        return []
    closest = min(lacking, key=len, default=_missing(text="", phrases=phrases))
    return [f"{criterion}: no prose sentence holds all of {phrases}; the closest {CRITERIA_SEPARATOR.join(closest)}"]


def test_rule_8_asks_the_team_question() -> None:
    raw = RULE_8_SECTION.found()
    gaps = _team_question_gaps(blocks=_question_blocks(text=raw))
    sentences = _units(text=raw)
    in_one_message = [
        sentence
        for sentence in sentences
        if not _missing(text=sentence, phrases=TEAM_MESSAGE_SENTENCE)
        and _affirms(sentence=sentence, phrase=ONE_MESSAGE)
    ]
    if not in_one_message:
        gaps.append(
            f"{AC_6_2_OF_191}: no prose sentence holds all of {TEAM_MESSAGE_SENTENCE} with none of {NEGATIONS} in the "
            f"clause before {ONE_MESSAGE!r}"
        )
    for criterion, phrases in (
        (AC_6_2_OF_191, TEAM_RECORD_SENTENCE),
        (AC_6_3_OF_191, ROLES_SENTENCE),
        (AC_6_3_OF_191, TOKEN_SENTENCE),
    ):
        gaps.extend(_sentence_gap(sentences=sentences, phrases=phrases, criterion=criterion))
    assert not gaps, f"{RULE_8_SECTION.where} does not ask as design #191 C7 states:\n" + LINE_FEED.join(gaps)


# --- AC-2.4: Part 11 checks the status and the report names the mode ----------------------------------------------


def test_part_11_item_16_checks_the_status() -> None:
    checklist = CHECKLIST_SECTION.found()
    openings = list(ITEM_16_RE.finditer(string=checklist))
    assert len(openings) == 1, (
        f"{AC_2_4}: {len(openings)} lines of {CHECKLIST_SECTION.where} open item {ITEM_16}, expected exactly one"
    )
    following = CHECKLIST_ITEM_RE.search(string=checklist, pos=openings[0].end())
    item = checklist[openings[0].start() : len(checklist) if following is None else following.start()]
    gaps = _missing(text=_plain(text=item), phrases=ITEM_16_PHRASES)
    if not any(_affirms(sentence=sentence, phrase=ENTRIES_FILE_OPTION) for sentence in _units(text=item)):
        gaps.append(
            f"{AC_1_3_OF_231}: no sentence names {ENTRIES_FILE_OPTION!r} with none of {NEGATIONS} in the clause "
            "before it"
        )
    assert not gaps, f"{AC_2_4}: item {ITEM_16} of {CHECKLIST_SECTION.where}:\n" + LINE_FEED.join(gaps)


def test_the_situation_names_the_install_mode() -> None:
    lines = [line.lower() for line in _lines(text=SITUATION_SECTION.found())]
    mode_lines = [line for line in lines if line.startswith(INSTALL_MODE_LINE.lower())]
    gaps = []
    if len(mode_lines) == 1:
        gaps.extend(
            f"the {INSTALL_MODE_LINE!r} line {gap}"
            for gap in _missing(text=mode_lines[0], phrases=(MODE_COMMITTED, MODE_NO_COMMIT))
        )
    else:
        gaps.append(f"{len(mode_lines)} lines open with {INSTALL_MODE_LINE!r}, expected exactly one")
    if not any(line.startswith(SKIPPED_LINE.lower()) for line in lines):
        gaps.append(f"no line opens with {SKIPPED_LINE!r}")
    assert not gaps, _gap_report(criterion=AC_2_4, section=SITUATION_SECTION, gaps=gaps)


# --- UB-1: the committed install keeps its text; Part 5.3 and the docs ship the script ----------------------------


def test_part_5_3_copies_the_script_beside_the_settings_accessor() -> None:
    sentences = _units(text=PART_5_3_SECTION.found())
    assert _sentence_holding(sentences=sentences, phrases=COPY_SENTENCE), (
        f"{UB_1}: no sentence of {PART_5_3_SECTION.where} holds all of {COPY_SENTENCE}"
    )


COMMITTED_WORDING = ((PART_8_1_SECTION, CREATE_OR_MERGE), (PART_12_2_SECTION, REPLACE_HOOKS))


@pytest.mark.parametrize(
    argnames=("section", "phrase"),
    argvalues=COMMITTED_WORDING,
    ids=[section.label for section, _phrase in COMMITTED_WORDING],
)
def test_the_committed_install_keeps_its_wording(section: Section, phrase: str) -> None:
    assert _names(text=_plain(text=section.found()), phrase=phrase), (
        f"{UB_1}: {section.where} no longer holds {phrase!r}"
    )


def test_the_shipped_python_list_names_the_script() -> None:
    gaps = _missing(text=_plain(text=SHIPPED_PYTHON_SECTION.found()), phrases=(SCRIPT_INSTALLED,))
    assert not gaps, f"{UB_1}: {SHIPPED_PYTHON_SECTION.where} does not list the script:\n" + LINE_FEED.join(gaps)


def test_the_templates_readme_ships_the_script_always() -> None:
    naming = [row for row in _table_rows(section=README_TABLE_SECTION) if row[0] == SCRIPT_INSTALLED]
    assert len(naming) == 1, (
        f"{UB_1}: {len(naming)} rows of {README_TABLE_SECTION.where} are {SCRIPT_INSTALLED!r}, expected exactly one"
    )
    row = naming[0]
    assert len(row) == TABLE_CELLS and row[1].startswith(ALWAYS), (
        f"{UB_1}: the {SCRIPT_INSTALLED!r} row of {README_TABLE_SECTION.where} is {row}; its 'When to use' cell must "
        f"start with {ALWAYS!r}"
    )


def test_the_map_names_the_script() -> None:
    bullets = [_plain(text=bullet) for bullet in BULLET_BOUNDARY_RE.split(string=MAP_LAYOUT_SECTION.found())]
    naming = [bullet for bullet in bullets if not _missing(text=bullet, phrases=MAP_BULLET_PHRASES)]
    assert naming, f"{UB_1}: no bullet of {MAP_LAYOUT_SECTION.where} names all of {MAP_BULLET_PHRASES}"
