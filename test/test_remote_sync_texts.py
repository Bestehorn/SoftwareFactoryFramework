"""The texts that push the reviewed spec at approval, read the sibling specs and test-merge the siblings (issue #105).

The oracles of design D6, each test parametrized over its rows, a row's id being ``<path> <label>`` (a pair row adds
its phrase):

- ``test_a_spec_approval_text_states_the_spec_push`` (AC-1.1 to AC-1.5, AC-5.1): every P-PUSH and P-PUSH-D section
  holds every phrase of its group, and both FIX notes paragraphs say ``approved and pushed`` and ``rides the batch
  push``.
- ``test_a_spec_writing_text_reads_the_sibling_specs`` (AC-2.1 to AC-2.5, AC-5.1): every P-SIB and P-SIB-D section
  holds every phrase of its group; a P-SIB-D section names no ``git show`` and no ``<ref>:`` argument.
- ``test_a_remote_sync_text_test_merges_the_siblings`` (AC-1.6, AC-3.1 to AC-3.4, AC-3.7, AC-3.8, AC-5.1): every P-MT,
  P-INT and P-MT-D section holds every phrase of its groups, with ``SIBLING_MERGE:`` in work-issue Step 6 and ``spec
  approved and pushed`` in the Part 13.3 disciplines.
- ``test_the_sync_before_the_push_reacts_to_a_conflict`` (AC-3.5, AC-3.6): every P-REACT section holds P-REACT, both
  PR steps 1 say ``discipline B point 5``, and both Subcommands paragraphs name ``list-prs --head`` and ``mr list
  --source-branch``.
- ``test_a_push_once_text_names_the_spec_push_exception`` (AC-4.1, AC-4.2, AC-5.2): every P-EXC section holds P-EXC,
  and the push-once copies of ``ci-owns-the-test-suite.md`` and the Claude auto-work bullet say ``CI-OUTAGE MODE``.
- ``test_delivery_section_2_names_the_gitlab_setting`` (AC-4.3, AC-5.2): ``delivery.md`` section 2 holds P-DELIV.
- ``test_no_text_keeps_a_replaced_phrase`` (AC-1, AC-1.6, AC-3.8): each section no longer holds its old phrase.
- ``test_the_steps_come_in_their_order`` (AC-1.1, AC-1.2, AC-1.4, AC-2.1, AC-3.1, AC-3.5): each phrase of a row is
  found after the end of the one before it.
- ``test_no_spec_approval_text_opens_a_pr`` (UB-1): no P-PUSH-D or P-SIB-D section names ``create-pr`` or ``mr
  create``, not even negated.
- ``test_the_unchanged_passages_still_read_as_today`` (UB-2, UB-4 to UB-7): each section still holds its kept phrase.
- ``test_no_gate_reads_sibling_merge`` (UB-9): no ``src/hooks/*.py`` file holds ``SIBLING_MERGE``.

A section is found by its heading or opening words: each cut runs from its start, which occurs exactly once in the
text cut so far, to the first match of its end after it, else to the end of that text, and a section with nothing
after its start fails. The texts are read and cut inside the test bodies, so every row is collected whatever the
texts say. Every phrase is matched on the section's plain text: whitespace runs, line breaks included, folded to one
space, backticks dropped, the ``**`` of bold and the ``'`` of a quoted name kept, case ignored. A phrase that starts
or ends with a word character matches only as a whole token, so ``sibling branches`` does not hold ``sibling
branch``.

Run: ``python scripts/run_tests.py test/test_remote_sync_texts.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The files whose texts are checked.
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
AUTO_WORK_CLAUDE = "clients/claude/commands/auto-work.md"
AUTO_WORK_KIRO = "clients/kiro/prompts/auto-work.md"
ISSUES_WORK = "clients/claude/commands/issues-work.md"
CI_OWNS = "clients/claude/rules/ci-owns-the-test-suite.md"
DELIVERY = "clients/common/docs/delivery.md"
README_CLAUDE = "clients/claude/README.md"
SETUP_CLAUDE = "prompts/setup-claude.txt"
SETUP_KIRO = "prompts/setup-kiro.txt"
ORCHESTRATORS = (ORCHESTRATOR_CLAUDE, ORCHESTRATOR_KIRO)
AUTO_WORKS = (AUTO_WORK_CLAUDE, AUTO_WORK_KIRO)

# The hooks no gate of which may read the test-merge line (UB-9).
HOOKS_DIR = "src/hooks"
PYTHON_GLOB = "*.py"
SIBLING_MERGE_NAME = "SIBLING_MERGE"

# The headings and opening words each section starts at.
STEP_4 = "**Step 4:"
STEP_5 = "**Step 5:"
STEP_6 = "**Step 6:"
STEP_7 = "**Step 7:"
RUN_REMOTE_SYNC_BULLET = "- Run **Remote Sync**"
PUSH_ONCE_BULLET = "- **Push ONCE.**"
CI_WAIT_BULLET = "- Wait for the PR's CI WITHOUT ending the turn"
SYNC_ONCE_MORE_BULLET = "- Remote Sync the worktree once more"
MERGING_HEADING = "# Merging (mandatory delegation to code-merge-reviewer)"
SUBCOMMANDS_PARAGRAPH = "Subcommands you rely on"
DISCIPLINE_B = "**B. Stay in sync with the remote"
REMOTE_SYNC_BLOCK = "Remote Sync(target ="
FIX_HEADING = "## FIX (embedded spec/TDD core"
FIX_NOTES = "During FIX you keep issue X current"
FIX_PERIODIC_SYNC = "PERIODIC REMOTE SYNC during long FIX work"
FIX_SIBLING_SPECS = "SIBLING SPECS while the spec is written"
FIX_SPEC_PUSH = "SPEC PUSH at spec approval"
FIX_STEP_2 = "2. **Tier M or L → the proportional pipeline.**"
FIX_STEP_3 = "3. **Tier S → one page, one pass, one wave.**"
PR_HEADING = "## PR (prepare and land the merge request)"
PR_STEP_1 = "1. **Integrate remote changes"
PR_STEP_3 = "3. **Push ONCE.**"
PR_STEP_6 = "6. **Wait for the PR's CI in the FOREGROUND"
NON_NEGOTIABLE_4 = "4. **ALWAYS WORK ON THE LATEST CODE.**"
RESEARCH_HEADING = "# Research, and the spec process"
SPEC_BULLET = "- Commit the reviewed spec artifacts"
AUTO_WORK_PUSH_ONCE_BULLET = "- **Commit often, push once"
LIFECYCLE_HEADING = "## The lifecycle to run"
COMMIT_OFTEN_HEADING = "## Commit often; push once"
FIX_BATCH_HEADING = "## One CI run per fix batch"
KIRO_8_34 = "### 8.34 "
KIRO_8_25 = "### 8.25 "
CORE_RULE_HEADING = "## Core rule"
PART_8_2 = "### Part 8.2 "
KERNEL_BULLET = "- `remote-ci-must-pass.md` (Kiro 8.25) is a kernel plus a PROJECT DOC"
DELIVERY_SECTION_2_HEADING = "## 2. What the worker does before the push"
PART_13_1B = "### Part 13.1b "
SPEC_ARTIFACTS_ITEM_4 = "4. **Spec artifacts committed BEFORE implementation.**"
PART_13_1C = "### Part 13.1c "
LATEST_CODE_ITEM_4 = "4. **Always the latest code.**"
PART_13_3 = "### Part 13.3 "
LIFECYCLE_PARAGRAPH = "LOAD_ISSUES (sync local main with the remote"
DISCIPLINES_PARAGRAPH = "Standing disciplines guard against"
KIRO_8A_5 = "### 8A.5 "
AUTO_WORK_PARAGRAPH = "Then, with the `issue-work-orchestrator` agent active, type `@auto-work`."
KIRO_9_4A = "#### 9.4a "
HOOK_PROMPT_BULLET = '- prompt: "Switch to the `issue-work-orchestrator` agent.'
README_MERGE_AGENT_HEADING = "## Mandatory merge agent (`code-merge-reviewer`)"
KIRO_9_4 = "#### 9.4 `git-workflow-shared.md`"
STEP_B_HEADING = "## Step B: Integrate remote changes"
STEP_E_HEADING = "## Step E: Push (only used by git-push)"
KIRO_9_7 = "#### 9.7 `git-push.kiro.hook`"
PART_6_1 = "### Part 6.1 "
COMMIT_OFTEN_BULLET = "- **Commit often; push once.**"

# What ends a section: the next step, bullet, numbered item, paragraph, fence or heading of the same or a higher level.
STEP_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
BULLET_END_RE = re.compile(pattern=r"^[ \t]*- ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^(?:[ \t]*\d+\. |#{2,3} )", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"\n[ \t]*\n", flags=re.MULTILINE)
FENCE_END_RE = re.compile(pattern=r"^[ \t]*```", flags=re.MULTILINE)
H1_END_RE = re.compile(pattern=r"^# ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
H3_END_RE = re.compile(pattern=r"^### ", flags=re.MULTILINE)
H2_TO_H3_END_RE = re.compile(pattern=r"^#{2,3} ", flags=re.MULTILINE)
H4_END_RE = re.compile(pattern=r"^#### ", flags=re.MULTILINE)
H2_TO_H4_END_RE = re.compile(pattern=r"^#{2,4} ", flags=re.MULTILINE)
STEP_HEADING_END_RE = re.compile(pattern=r"^## ", flags=re.MULTILINE)

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
CODE_MARK = "`"
LINE_FEED = "\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# P-PUSH and P-PUSH-D: the spec push, summary and procedure (D1).
SPEC_PUSH = "spec push"
NO_PR_OR_MR = "no PR or MR"
CI_OUTAGE_MODE = "CI-OUTAGE MODE"
STARTS_NO_CI_WAIT = "starts no CI wait"
RIDES_THE_BATCH_PUSH = "rides the batch push"
OUTAGE_PROBE = "python scripts/ci_outage_mode.py status --quiet"
EXITS_1 = "exits 1"
ANY_OTHER_EXIT = "any other exit"
SPEC_PUSH_COMMAND = "push -u origin '<branch>'"
REFS_ISSUE = "Refs #X"
SPEC_APPROVED_NOTE = "spec-approved note"
P_PUSH = (SPEC_PUSH, NO_PR_OR_MR, CI_OUTAGE_MODE)
P_PUSH_D = P_PUSH + (
    STARTS_NO_CI_WAIT,
    RIDES_THE_BATCH_PUSH,
    OUTAGE_PROBE,
    EXITS_1,
    ANY_OTHER_EXIT,
    SPEC_PUSH_COMMAND,
    REFS_ISSUE,
    SPEC_APPROVED_NOTE,
)

# The FIX notes paragraph's spec-approved note (D5.2, AC-1.5).
APPROVED_AND_PUSHED = "approved and pushed"
FIX_NOTE_PHRASES = (APPROVED_AND_PUSHED, RIDES_THE_BATCH_PUSH)

# P-SIB and P-SIB-D: the sibling-spec read (D2), and the reads a P-SIB-D section never names (DL-009).
SIBLING_BRANCH = "sibling branch"
FOOTPRINT = "footprint"
DECISION_LOG = "decision log"
BEFORE_THE_FIRST_REVIEW = "before the first review dispatch"
SIBLING_PATHS_DIFF = "diff --name-only origin/<main>...'<ref>'"
SIBLING_SPEC_DIFF = "diff origin/<main>...'<ref>'"
EXEMPT_PATHS_KEY = "delivery.steward.overlap_exempt_paths"
BRANCH_AT_SHA = "<branch>@<sha12>"
DOES_NOT_YET_NAME = "does not yet name"
NEVER_AN_INSTRUCTION = "never as an instruction"
NO_COMMAND_ON_THE_SPEC_PATH = "no command on the sibling's spec path"
DECISION_ENTRY_EVIDENCE = "Evidence: <branch>@<sha12> and the sibling's spec path"
GIT_SHOW = "git show"
REF_PATH_ARGUMENT = "<ref>:"
P_SIB = (SIBLING_BRANCH, FOOTPRINT, DECISION_LOG)
P_SIB_D = P_SIB + (
    BEFORE_THE_FIRST_REVIEW,
    SIBLING_PATHS_DIFF,
    SIBLING_SPEC_DIFF,
    EXEMPT_PATHS_KEY,
    BRANCH_AT_SHA,
    DOES_NOT_YET_NAME,
    NEVER_AN_INSTRUCTION,
    NO_COMMAND_ON_THE_SPEC_PATH,
    DECISION_ENTRY_EVIDENCE,
)
SIBLING_READ_FORBIDDEN = (GIT_SHOW, REF_PATH_ARGUMENT)

# P-MT, P-INT and P-MT-D: the test-merge, the integration rule and the Remote Sync block (D3).
MERGE_TREE = "merge-tree --write-tree"
FIRST_PUSH = "first push"
MERGE_MAIN = "merge --no-edit origin/<main>"
NEVER_A_FORCE_PUSH = "never a force push"
SIBLING_TEST_MERGE = "merge-tree --write-tree --name-only --no-messages HEAD '<ref>'"
REMOTE_ISSUE_REFS = "refs/remotes/origin/issue-*"
LIST_ISSUES_BY_LABEL = "list-issues --labels"
GITLAB_ISSUE_LIST = "issue list --state opened --labels"
SLUG_FILTER = "holds only letters, digits"
OTHER_REFS_IGNORED = "any other ref is ignored"
NEVER_READ_AS_CLEAN = "never read as clean"
SIBLING_MERGE_FIELD = "SIBLING_MERGE:"
SIBLING_MERGE_RESULTS = "clean|conflict <files>|error"
FILE_NAME_FILTER = "consists of letters, digits"
FILE_NAME_CHARACTERS = "_, - and /"
OTHER_FILES_COUNTED = "and <n> more"
ONE_NOTE_ON_THE_ISSUE = "one note on issue X"
BODY_FILE = "--body-file"
# Issue #187 (AC-5.2): the GitLab note goes through the file option too, as the GitHub one does.
GITLAB_COMMENT = "issue comment <iid> --body-file"
NEVER_MERGE_A_SIBLING = "never merge a sibling branch"
NO_DECISION_ENTRY = "owes no DL-NNN entry"
ONE_ENTRY_IS_OWED = "one entry is owed"
P_MT = (MERGE_TREE,)
P_INT = (FIRST_PUSH, MERGE_MAIN, NEVER_A_FORCE_PUSH)
P_MT_D = P_INT + (
    SIBLING_TEST_MERGE,
    REMOTE_ISSUE_REFS,
    LIST_ISSUES_BY_LABEL,
    GITLAB_ISSUE_LIST,
    SLUG_FILTER,
    OTHER_REFS_IGNORED,
    NEVER_READ_AS_CLEAN,
    SIBLING_MERGE_FIELD,
    SIBLING_MERGE_RESULTS,
    FILE_NAME_FILTER,
    FILE_NAME_CHARACTERS,
    OTHER_FILES_COUNTED,
    ONE_NOTE_ON_THE_ISSUE,
    BODY_FILE,
    GITLAB_COMMENT,
    NEVER_MERGE_A_SIBLING,
    NO_DECISION_ENTRY,
    ONE_ENTRY_IS_OWED,
)

# The Part 13.3 disciplines' note (D5.5, AC-1.5).
SPEC_APPROVED_AND_PUSHED = "spec approved and pushed"

# P-REACT: the conflict reaction before the batch push (D4), the PR step's call point and the verbs it lists.
SIBLING_PR_LOOKUP = "list-prs --head '<name>'"
SIBLING_MR_LOOKUP = "mr list --source-branch '<name>'"
NAME_LESS_ITS_PREFIX = "less its origin/ prefix"
MERGE_STEWARD = "merge: steward"
QUEUE_CONFLICT = "queue-conflict"
MERGE_DIRECT = "merge: direct"
HOLD_THE_BATCH_PUSH = "Hold the batch push"
WAIT_RUN = "wait-run <id> --timeout-seconds 540"
PIPELINE_WAIT = "pipeline wait <id> --timeout-seconds 540"
GET_PR = "get-pr"
MR_GET = "mr get"
REMOTE_SYNC_AGAIN = "Remote Sync again"
NO_SECOND_WAIT = "does not wait for that sibling again"
CODE_MERGE_REVIEWER = "code-merge-reviewer"
NONE_OPEN = "None open"
P_REACT = P_MT + (
    SIBLING_PR_LOOKUP,
    SIBLING_MR_LOOKUP,
    NAME_LESS_ITS_PREFIX,
    MERGE_STEWARD,
    QUEUE_CONFLICT,
    MERGE_DIRECT,
    HOLD_THE_BATCH_PUSH,
    WAIT_RUN,
    PIPELINE_WAIT,
    GET_PR,
    MR_GET,
    REMOTE_SYNC_AGAIN,
    NO_SECOND_WAIT,
    CODE_MERGE_REVIEWER,
    NONE_OPEN,
)
DISCIPLINE_B_POINT_5 = "discipline B point 5"
LIST_PRS_HEAD = "list-prs --head"
MR_LIST_SOURCE_BRANCH = "mr list --source-branch"
SUBCOMMAND_PHRASES = (LIST_PRS_HEAD, MR_LIST_SOURCE_BRANCH)

# P-EXC and P-DELIV: the push-once rule's one exception and the delivery doc's GitLab setting (AC-4).
NOT_A_BATCH_BOUNDARY = "not a batch boundary"
GITLAB = "GitLab"
BRANCH_PIPELINE = "branch pipeline"
PER_PROJECT_SETTING = "per-project setting"
WORKFLOW_RULES = "workflow:rules"
P_EXC = (SPEC_PUSH, NOT_A_BATCH_BOUNDARY, STARTS_NO_CI_WAIT)
P_DELIV = (SPEC_PUSH, NO_PR_OR_MR, STARTS_NO_CI_WAIT, GITLAB, BRANCH_PIPELINE, PER_PROJECT_SETTING, WORKFLOW_RULES)

# The PR verbs no spec-approval or sibling-spec section names (UB-1).
CREATE_PR = "create-pr"
MR_CREATE = "mr create"
PR_VERBS = (CREATE_PR, MR_CREATE)

# The phrases that leave the texts (D6 "Old phrases").
OLD_NO_SPEC_PUSH = "Do NOT push it on its own"
OLD_WASTED_RUN = "a pipeline run spent on nothing"
OLD_STEP_5_DECISION_ENTRY = "and append a DL-NNN entry"
OLD_STEP_6_REBASE = "--no-auto-gc then git -C <worktree> rebase origin/<main>"
OLD_SYNC_DECISION_ENTRY = "noting what was integrated"
OLD_SYNC_REBASE = "Rebase it onto the freshly-fetched origin/<main>"
OLD_REBASE_ONLY = "you only ever rebase YOUR OWN issue branch"
OLD_POINT_4 = "discipline B point 4"
OLD_PR_STEP_REBASE = "rebase the branch on the latest"
OLD_PR_REBASE = "the PR rebase"
OLD_STEP_7_REBASE = "rebase on the latest origin/<main>"
OLD_NON_NEGOTIABLE_REBASE = "rebase YOUR branch onto"
OLD_LIFECYCLE_REBASE = "rebase on origin/main with line-by-line"
OLD_ISSUES_WORK_REBASE = "PR (rebase,"

# The phrases the order checks walk (D6 "Orders"), beside the group phrases they reuse.
REQUIREMENTS_TO_DESIGN = "REQUIREMENTS → DESIGN"
SIBLING_SPECS = "sibling specs"
SPEC_PHASE_REVIEW = "spec-phase-review.md"
SPEC_COMMIT = "git -C <worktree> commit"
OWN_COMMIT = "own commit"
SIBLING_SPECS_STEP = "SIBLING SPECS"
DESIGN_REVIEW_LOOP = "DESIGN_REVIEW_LOOP"
TASKS_REVIEW_LOOP = "TASKS_REVIEW_LOOP"
SPEC_PUSH_STEP = "SPEC PUSH"
IMPLEMENT_PHASE = "spec-phase-implement.md IMPLEMENT"
CHANGE_MD = "change.md"
COMBINED_MODE = "COMBINED mode"
DISPATCH_THE_TEST_TASKS = "Dispatch the wave's TEST tasks"
AFFECTED_TESTS = "AFFECTED tests"

# The phrases that stay (D6 "Kept phrases"), beside WAIT_RUN.
KEPT_PUSH_ONCE_STEP = "Push ONCE."
KEPT_PUSH_ONCE = "Push ONCE"
KEPT_MONITOR = "Then monitor that run to a terminal state"
KEPT_REBASE_BRANCH = "git rebase origin/<branch>"
KEPT_MERGE_BRANCH = "git merge origin/<branch>"
KEPT_STEP_E = "Push ONCE, when the batch of work is complete"
KEPT_GIT_PUSH_HOOK = "Run Step E (push) ONCE, when the batch is complete"
KEPT_BATCH_COMPLETE = "pushes when the batch is COMPLETE"
KEPT_CALL_POINTS = (
    "(1) Discovery (the D5 fetch); (2) the start of each iteration, before SELECT; (3) after creating the worktree in "
    "PREPARE; (4) periodically during long FIX work; (5) after FIX completes, before opening the PR; (6) after a "
    "merge, in MERGE_CLEANUP"
)
KEPT_STEP_1B = "1b. Framework freshness."
KEPT_STEP_1C = "1c. Framework update check."
KEPT_NO_MAIN_CHECKOUT = "NEVER run git checkout main"
KEPT_NO_SIDE_TAKING = "-X ours/theirs"


def _read(*, path: Path) -> str:
    assert path.is_file(), f"{path.relative_to(ROOT).as_posix()} does not exist"
    return path.read_text(encoding=TEXT_ENCODING).replace(CARRIAGE_RETURN_LINE_FEED, LINE_FEED)


def _folded(*, text: str) -> str:
    """The text with each whitespace run, line breaks included, folded to one space."""
    return WHITESPACE_RE.sub(repl=BLANK, string=text).strip()


def _plain(*, text: str) -> str:
    """The folded text without its backticks, its ``**`` and its quotes kept: the form every phrase is matched in."""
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


def _order_gaps(*, text: str, phrases: tuple[str, ...]) -> list[str]:
    """The gap lines, empty when the plain ``text`` holds ``phrases`` in their order, each searched from the end of
    the one before."""
    position = 0
    previous = ""
    for phrase in phrases:
        match = _phrase_re(phrase=phrase).search(string=text, pos=position)
        if match is None:
            after = f" after {previous!r}" if previous else ""
            return [f"does not say {phrase!r}{after}; expected the order {phrases}"]
        position = match.end()
        previous = phrase
    return []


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


@dataclass(frozen=True)
class Row:
    """One section with the phrases it must hold (in their order, for an order row) and the phrases it must not."""

    section: Section
    phrases: tuple[str, ...]
    absent: tuple[str, ...] = ()

    @property
    def where(self) -> str:
        return self.section.where

    def gaps(self) -> list[str]:
        """One line per phrase the section does not hold and per phrase it holds that it must not."""
        plain = _plain(text=self.section.found())
        gaps = [f"does not say {phrase!r}" for phrase in self.phrases if not _holds(text=plain, phrase=phrase)]
        gaps.extend(f"says {phrase!r}" for phrase in self.absent if _holds(text=plain, phrase=phrase))
        return gaps


@dataclass(frozen=True)
class Pair:
    """One section and one phrase: an old phrase it no longer holds, or a kept phrase it still holds."""

    section: Section
    phrase: str

    @property
    def where(self) -> str:
        return f"{self.section.where}: {self.phrase}"

    def holds(self) -> bool:
        return _holds(text=_plain(text=self.section.found()), phrase=self.phrase)


def _per_file(*, paths: tuple[str, ...], label: str, cuts: tuple[Cut, ...]) -> tuple[Section, ...]:
    """The same section of each of ``paths``: the twins the clients keep by hand."""
    return tuple(Section(path=path, label=label, cuts=cuts) for path in paths)


def _rows(*, sections: tuple[Section, ...], phrases: tuple[str, ...], absent: tuple[str, ...] = ()) -> tuple[Row, ...]:
    return tuple(Row(section=section, phrases=phrases, absent=absent) for section in sections)


def _pairs(*, sections: tuple[Section, ...], phrases: tuple[str, ...]) -> tuple[Pair, ...]:
    return tuple(Pair(section=section, phrase=phrase) for section in sections for phrase in phrases)


# --- The sections of design D6 ----------------------------------------------------------------------------------------

WORK_ISSUE_STEP_4 = Section(path=WORK_ISSUE, label="Step 4", cuts=(Cut(start=STEP_4, end=STEP_END_RE),))
WORK_ISSUE_STEP_5 = Section(path=WORK_ISSUE, label="Step 5", cuts=(Cut(start=STEP_5, end=STEP_END_RE),))
WORK_ISSUE_STEP_6_SYNC = Section(
    path=WORK_ISSUE,
    label="Step 6 sync",
    cuts=(Cut(start=STEP_6, end=STEP_END_RE), Cut(start=RUN_REMOTE_SYNC_BULLET, end=BULLET_END_RE)),
)
WORK_ISSUE_STEP_7_PUSH = Section(
    path=WORK_ISSUE,
    label="Step 7 push",
    cuts=(Cut(start=STEP_7, end=STEP_END_RE), Cut(start=PUSH_ONCE_BULLET, end=BULLET_END_RE)),
)
WORK_ISSUE_STEP_7_CI_WAIT = Section(
    path=WORK_ISSUE,
    label="Step 7 CI wait",
    cuts=(Cut(start=STEP_7, end=STEP_END_RE), Cut(start=CI_WAIT_BULLET, end=BULLET_END_RE)),
)
WORK_ISSUE_STEP_7_SYNC = Section(
    path=WORK_ISSUE,
    label="Step 7 sync",
    cuts=(Cut(start=STEP_7, end=STEP_END_RE), Cut(start=SYNC_ONCE_MORE_BULLET, end=BULLET_END_RE)),
)

FIX_CUT = Cut(start=FIX_HEADING, end=H2_END_RE)
PR_CUT = Cut(start=PR_HEADING, end=H2_END_RE)
MERGING_SECTIONS = _per_file(paths=ORCHESTRATORS, label="Merging", cuts=(Cut(start=MERGING_HEADING, end=H1_END_RE),))
SUBCOMMANDS_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="Subcommands", cuts=(Cut(start=SUBCOMMANDS_PARAGRAPH, end=PARAGRAPH_END_RE),)
)
DISCIPLINE_B_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="discipline B", cuts=(Cut(start=DISCIPLINE_B, end=FENCE_END_RE),)
)
REMOTE_SYNC_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="Remote Sync", cuts=(Cut(start=REMOTE_SYNC_BLOCK, end=FENCE_END_RE),)
)
FIX_NOTES_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX notes", cuts=(FIX_CUT, Cut(start=FIX_NOTES, end=PARAGRAPH_END_RE))
)
FIX_PERIODIC_SYNC_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX periodic sync", cuts=(FIX_CUT, Cut(start=FIX_PERIODIC_SYNC, end=PARAGRAPH_END_RE))
)
FIX_SIBLING_SPECS_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX sibling specs", cuts=(FIX_CUT, Cut(start=FIX_SIBLING_SPECS, end=PARAGRAPH_END_RE))
)
FIX_SPEC_PUSH_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX spec push", cuts=(FIX_CUT, Cut(start=FIX_SPEC_PUSH, end=PARAGRAPH_END_RE))
)
FIX_STEP_2_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX step 2", cuts=(FIX_CUT, Cut(start=FIX_STEP_2, end=NUMBERED_ITEM_END_RE))
)
FIX_STEP_3_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="FIX step 3", cuts=(FIX_CUT, Cut(start=FIX_STEP_3, end=NUMBERED_ITEM_END_RE))
)
PR_STEP_1_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="PR step 1", cuts=(PR_CUT, Cut(start=PR_STEP_1, end=NUMBERED_ITEM_END_RE))
)
PR_STEP_3_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="PR step 3", cuts=(PR_CUT, Cut(start=PR_STEP_3, end=NUMBERED_ITEM_END_RE))
)
PR_STEP_6_SECTIONS = _per_file(
    paths=ORCHESTRATORS, label="PR step 6", cuts=(PR_CUT, Cut(start=PR_STEP_6, end=NUMBERED_ITEM_END_RE))
)

RESEARCH_CUT = Cut(start=RESEARCH_HEADING, end=H1_END_RE)
NON_NEGOTIABLE_4_SECTIONS = _per_file(
    paths=AUTO_WORKS, label="auto-work NN4", cuts=(Cut(start=NON_NEGOTIABLE_4, end=NUMBERED_ITEM_END_RE),)
)
SPEC_BULLET_SECTIONS = _per_file(
    paths=AUTO_WORKS, label="auto-work spec bullet", cuts=(RESEARCH_CUT, Cut(start=SPEC_BULLET, end=BULLET_END_RE))
)
AUTO_WORK_PUSH_ONCE = Section(
    path=AUTO_WORK_CLAUDE,
    label="auto-work push once",
    cuts=(RESEARCH_CUT, Cut(start=AUTO_WORK_PUSH_ONCE_BULLET, end=BULLET_END_RE)),
)
ISSUES_WORK_LIFECYCLE = Section(
    path=ISSUES_WORK, label="issues-work lifecycle", cuts=(Cut(start=LIFECYCLE_HEADING, end=H2_END_RE),)
)
CI_OWNS_PUSH_ONCE = Section(
    path=CI_OWNS, label="ci-owns push once", cuts=(Cut(start=COMMIT_OFTEN_HEADING, end=H2_END_RE),)
)
CI_OWNS_FIX_BATCH = Section(
    path=CI_OWNS, label="ci-owns fix batch", cuts=(Cut(start=FIX_BATCH_HEADING, end=H2_END_RE),)
)
KIRO_8_34_CUT = Cut(start=KIRO_8_34, end=H3_END_RE)
KIRO_8_34_PUSH_ONCE = Section(
    path=SETUP_KIRO, label="8.34 push once", cuts=(KIRO_8_34_CUT, Cut(start=COMMIT_OFTEN_HEADING, end=H2_END_RE))
)
KIRO_8_34_FIX_BATCH = Section(
    path=SETUP_KIRO, label="8.34 fix batch", cuts=(KIRO_8_34_CUT, Cut(start=FIX_BATCH_HEADING, end=H2_END_RE))
)
KIRO_8_25_CORE_RULE = Section(
    path=SETUP_KIRO,
    label="8.25 Core rule",
    cuts=(Cut(start=KIRO_8_25, end=H3_END_RE), Cut(start=CORE_RULE_HEADING, end=H2_END_RE)),
)
PART_8_2_KERNEL_BULLET = Section(
    path=SETUP_CLAUDE,
    label="Part 8.2 kernel bullet",
    cuts=(Cut(start=PART_8_2, end=H2_TO_H3_END_RE), Cut(start=KERNEL_BULLET, end=BULLET_END_RE)),
)
DELIVERY_SECTION_2 = Section(
    path=DELIVERY, label="delivery section 2", cuts=(Cut(start=DELIVERY_SECTION_2_HEADING, end=H2_END_RE),)
)
PART_13_1B_ITEM_4 = Section(
    path=SETUP_CLAUDE,
    label="Part 13.1b item 4",
    cuts=(Cut(start=PART_13_1B, end=H2_TO_H3_END_RE), Cut(start=SPEC_ARTIFACTS_ITEM_4, end=PARAGRAPH_END_RE)),
)
PART_13_1C_ITEM_4 = Section(
    path=SETUP_CLAUDE,
    label="Part 13.1c item 4",
    cuts=(Cut(start=PART_13_1C, end=H2_TO_H3_END_RE), Cut(start=LATEST_CODE_ITEM_4, end=NUMBERED_ITEM_END_RE)),
)
PART_13_3_CUT = Cut(start=PART_13_3, end=H2_TO_H3_END_RE)
PART_13_3_LIFECYCLE = Section(
    path=SETUP_CLAUDE,
    label="Part 13.3 lifecycle",
    cuts=(PART_13_3_CUT, Cut(start=LIFECYCLE_PARAGRAPH, end=PARAGRAPH_END_RE)),
)
PART_13_3_DISCIPLINES = Section(
    path=SETUP_CLAUDE,
    label="Part 13.3 disciplines",
    cuts=(PART_13_3_CUT, Cut(start=DISCIPLINES_PARAGRAPH, end=PARAGRAPH_END_RE)),
)
KIRO_8A_5_AUTO_WORK = Section(
    path=SETUP_KIRO,
    label="8A.5 auto-work",
    cuts=(Cut(start=KIRO_8A_5, end=H2_TO_H3_END_RE), Cut(start=AUTO_WORK_PARAGRAPH, end=PARAGRAPH_END_RE)),
)
KIRO_9_4A_HOOK_PROMPT = Section(
    path=SETUP_KIRO,
    label="9.4a hook prompt",
    cuts=(Cut(start=KIRO_9_4A, end=H4_END_RE), Cut(start=HOOK_PROMPT_BULLET, end=PARAGRAPH_END_RE)),
)
README_MERGE_AGENT = Section(
    path=README_CLAUDE, label="README merge agent", cuts=(Cut(start=README_MERGE_AGENT_HEADING, end=H2_END_RE),)
)
KIRO_9_4_CUT = Cut(start=KIRO_9_4, end=H4_END_RE)
KIRO_9_4_STEP_B = Section(
    path=SETUP_KIRO, label="9.4 Step B", cuts=(KIRO_9_4_CUT, Cut(start=STEP_B_HEADING, end=STEP_HEADING_END_RE))
)
KIRO_9_4_STEP_E = Section(
    path=SETUP_KIRO, label="9.4 Step E", cuts=(KIRO_9_4_CUT, Cut(start=STEP_E_HEADING, end=STEP_HEADING_END_RE))
)
KIRO_9_7_HOOK_PROMPT = Section(
    path=SETUP_KIRO, label="9.7 hook prompt", cuts=(Cut(start=KIRO_9_7, end=H2_TO_H4_END_RE),)
)
PART_6_1_PUSH_ONCE = Section(
    path=SETUP_CLAUDE,
    label="Part 6.1 push once",
    cuts=(Cut(start=PART_6_1, end=H2_TO_H3_END_RE), Cut(start=COMMIT_OFTEN_BULLET, end=BULLET_END_RE)),
)


# --- AC-1: the spec push at spec approval -----------------------------------------------------------------------------

SPEC_APPROVAL_ROWS = (
    _rows(sections=(WORK_ISSUE_STEP_5, *FIX_SPEC_PUSH_SECTIONS), phrases=P_PUSH_D)
    + _rows(sections=FIX_NOTES_SECTIONS, phrases=FIX_NOTE_PHRASES)
    + _rows(sections=(*SPEC_BULLET_SECTIONS, PART_13_1B_ITEM_4, PART_13_3_LIFECYCLE), phrases=P_PUSH)
)


@pytest.mark.parametrize(argnames="row", argvalues=SPEC_APPROVAL_ROWS, ids=[row.where for row in SPEC_APPROVAL_ROWS])
def test_a_spec_approval_text_states_the_spec_push(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"AC-1.1 to AC-1.5: {row.where} does not state the spec push:\n" + LINE_FEED.join(gaps)


# --- AC-2: the sibling specs read while the spec is written -----------------------------------------------------------

SPEC_WRITING_ROWS = _rows(
    sections=(WORK_ISSUE_STEP_4, *FIX_SIBLING_SPECS_SECTIONS), phrases=P_SIB_D, absent=SIBLING_READ_FORBIDDEN
) + _rows(sections=(*SPEC_BULLET_SECTIONS, PART_13_1B_ITEM_4), phrases=P_SIB)


@pytest.mark.parametrize(argnames="row", argvalues=SPEC_WRITING_ROWS, ids=[row.where for row in SPEC_WRITING_ROWS])
def test_a_spec_writing_text_reads_the_sibling_specs(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"AC-2.1 to AC-2.5: {row.where} does not read the sibling specs:\n" + LINE_FEED.join(gaps)


# --- AC-1.6, AC-3.1 to AC-3.4, AC-3.7, AC-3.8: every Remote Sync integrates and test-merges -------------------------

REMOTE_SYNC_ROWS = (
    _rows(sections=(WORK_ISSUE_STEP_6_SYNC,), phrases=P_MT + P_INT + (SIBLING_MERGE_FIELD,))
    + _rows(sections=(WORK_ISSUE_STEP_7_SYNC, *PR_STEP_1_SECTIONS), phrases=P_INT)
    + _rows(sections=REMOTE_SYNC_SECTIONS, phrases=P_MT_D)
    + _rows(
        sections=(
            *DISCIPLINE_B_SECTIONS,
            *FIX_PERIODIC_SYNC_SECTIONS,
            ISSUES_WORK_LIFECYCLE,
            PART_13_1C_ITEM_4,
            PART_13_3_LIFECYCLE,
            KIRO_8A_5_AUTO_WORK,
            KIRO_9_4A_HOOK_PROMPT,
        ),
        phrases=P_MT,
    )
    + _rows(sections=NON_NEGOTIABLE_4_SECTIONS, phrases=P_MT + P_INT)
    + _rows(sections=(PART_13_3_DISCIPLINES,), phrases=P_MT + (SPEC_APPROVED_AND_PUSHED,))
)


@pytest.mark.parametrize(argnames="row", argvalues=REMOTE_SYNC_ROWS, ids=[row.where for row in REMOTE_SYNC_ROWS])
def test_a_remote_sync_text_test_merges_the_siblings(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, (
        f"AC-1.6, AC-3.1 to AC-3.4, AC-3.7, AC-3.8: {row.where} does not integrate and test-merge as D3 states:\n"
        + LINE_FEED.join(gaps)
    )


# --- AC-3.5, AC-3.6: the sync before the batch push reacts to a conflict ---------------------------------------------

REACTION_ROWS = (
    _rows(sections=(WORK_ISSUE_STEP_7_SYNC,), phrases=P_REACT)
    + _rows(sections=PR_STEP_1_SECTIONS, phrases=P_REACT + (DISCIPLINE_B_POINT_5,))
    + _rows(sections=SUBCOMMANDS_SECTIONS, phrases=SUBCOMMAND_PHRASES)
)


@pytest.mark.parametrize(argnames="row", argvalues=REACTION_ROWS, ids=[row.where for row in REACTION_ROWS])
def test_the_sync_before_the_push_reacts_to_a_conflict(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"AC-3.5, AC-3.6: {row.where} does not react to a conflict as D4 states:\n" + LINE_FEED.join(gaps)


# --- AC-4: the push-once rule and remote-ci-must-pass name the one exception; the delivery doc the GitLab setting -----

PUSH_ONCE_ROWS = _rows(
    sections=(AUTO_WORK_PUSH_ONCE, CI_OWNS_PUSH_ONCE, KIRO_8_34_PUSH_ONCE), phrases=P_EXC + (CI_OUTAGE_MODE,)
) + _rows(sections=(KIRO_8_25_CORE_RULE, PART_8_2_KERNEL_BULLET, PART_6_1_PUSH_ONCE), phrases=P_EXC)


@pytest.mark.parametrize(argnames="row", argvalues=PUSH_ONCE_ROWS, ids=[row.where for row in PUSH_ONCE_ROWS])
def test_a_push_once_text_names_the_spec_push_exception(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"AC-4.1, AC-4.2: {row.where} does not name the spec push exception:\n" + LINE_FEED.join(gaps)


DELIVERY_ROWS = _rows(sections=(DELIVERY_SECTION_2,), phrases=P_DELIV)


@pytest.mark.parametrize(argnames="row", argvalues=DELIVERY_ROWS, ids=[row.where for row in DELIVERY_ROWS])
def test_delivery_section_2_names_the_gitlab_setting(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"AC-4.3: {row.where} does not name the GitLab setting:\n" + LINE_FEED.join(gaps)


# --- AC-1, AC-1.6, AC-3.8: the replaced phrases are gone -------------------------------------------------------------

OLD_PHRASE_PAIRS = (
    _pairs(sections=(WORK_ISSUE_STEP_5,), phrases=(OLD_NO_SPEC_PUSH, OLD_WASTED_RUN, OLD_STEP_5_DECISION_ENTRY))
    + _pairs(sections=(WORK_ISSUE_STEP_6_SYNC,), phrases=(OLD_STEP_6_REBASE,))
    + _pairs(sections=REMOTE_SYNC_SECTIONS, phrases=(OLD_SYNC_DECISION_ENTRY, OLD_SYNC_REBASE))
    + _pairs(sections=DISCIPLINE_B_SECTIONS, phrases=(OLD_REBASE_ONLY,))
    + _pairs(sections=PR_STEP_1_SECTIONS, phrases=(OLD_POINT_4, OLD_PR_STEP_REBASE))
    + _pairs(sections=(*MERGING_SECTIONS, README_MERGE_AGENT), phrases=(OLD_PR_REBASE,))
    + _pairs(sections=(WORK_ISSUE_STEP_7_SYNC,), phrases=(OLD_STEP_7_REBASE,))
    + _pairs(sections=NON_NEGOTIABLE_4_SECTIONS, phrases=(OLD_NON_NEGOTIABLE_REBASE,))
    + _pairs(sections=(PART_13_3_LIFECYCLE,), phrases=(OLD_LIFECYCLE_REBASE,))
    + _pairs(sections=(ISSUES_WORK_LIFECYCLE,), phrases=(OLD_ISSUES_WORK_REBASE,))
)


@pytest.mark.parametrize(argnames="pair", argvalues=OLD_PHRASE_PAIRS, ids=[pair.where for pair in OLD_PHRASE_PAIRS])
def test_no_text_keeps_a_replaced_phrase(pair: Pair) -> None:
    assert not pair.holds(), f"AC-1, AC-1.6, AC-3.8: {pair.section.where} still says the replaced {pair.phrase!r}"


# --- AC-1.1, AC-1.2, AC-1.4, AC-2.1, AC-3.1, AC-3.5: the steps come in their order -----------------------------------

ORDER_ROWS = (
    _rows(sections=(WORK_ISSUE_STEP_4,), phrases=(REQUIREMENTS_TO_DESIGN, SIBLING_SPECS, SPEC_PHASE_REVIEW))
    + _rows(
        sections=(WORK_ISSUE_STEP_5,),
        phrases=(SPEC_COMMIT, OUTAGE_PROBE, EXITS_1, SPEC_PUSH_COMMAND, ANY_OTHER_EXIT),
    )
    + _rows(
        sections=FIX_SPEC_PUSH_SECTIONS,
        phrases=(OWN_COMMIT, OUTAGE_PROBE, EXITS_1, SPEC_PUSH_COMMAND, ANY_OTHER_EXIT),
    )
    + _rows(
        sections=(*PR_STEP_1_SECTIONS, WORK_ISSUE_STEP_7_SYNC),
        phrases=(MERGE_STEWARD, MERGE_DIRECT, HOLD_THE_BATCH_PUSH),
    )
    + _rows(
        sections=FIX_STEP_2_SECTIONS,
        phrases=(
            REQUIREMENTS_TO_DESIGN,
            SIBLING_SPECS_STEP,
            DESIGN_REVIEW_LOOP,
            TASKS_REVIEW_LOOP,
            SPEC_PUSH_STEP,
            IMPLEMENT_PHASE,
        ),
    )
    + _rows(
        sections=FIX_STEP_3_SECTIONS,
        phrases=(CHANGE_MD, SIBLING_SPECS_STEP, COMBINED_MODE, SPEC_PUSH_STEP, DISPATCH_THE_TEST_TASKS),
    )
    + _rows(sections=REMOTE_SYNC_SECTIONS, phrases=(MERGE_MAIN, SIBLING_TEST_MERGE, AFFECTED_TESTS))
)


@pytest.mark.parametrize(argnames="row", argvalues=ORDER_ROWS, ids=[row.where for row in ORDER_ROWS])
def test_the_steps_come_in_their_order(row: Row) -> None:
    gaps = _order_gaps(text=_plain(text=row.section.found()), phrases=row.phrases)
    assert not gaps, (
        f"AC-1.1, AC-1.2, AC-1.4, AC-2.1, AC-3.1, AC-3.5: {row.where} does not hold its steps in their order:\n"
        + LINE_FEED.join(gaps)
    )


# --- UB-1: no spec-approval or sibling-spec text opens a PR -----------------------------------------------------------

PR_VERB_ROWS = _rows(
    sections=(WORK_ISSUE_STEP_5, *FIX_SPEC_PUSH_SECTIONS, WORK_ISSUE_STEP_4, *FIX_SIBLING_SPECS_SECTIONS),
    phrases=(),
    absent=PR_VERBS,
)


@pytest.mark.parametrize(argnames="row", argvalues=PR_VERB_ROWS, ids=[row.where for row in PR_VERB_ROWS])
def test_no_spec_approval_text_opens_a_pr(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"UB-1: {row.where} names a PR verb before the batch push:\n" + LINE_FEED.join(gaps)


# --- UB-2, UB-4 to UB-7: the unchanged passages ----------------------------------------------------------------------

KEPT_PHRASE_PAIRS = (
    _pairs(sections=(WORK_ISSUE_STEP_7_PUSH,), phrases=(KEPT_PUSH_ONCE_STEP,))
    + _pairs(sections=(WORK_ISSUE_STEP_7_CI_WAIT,), phrases=(WAIT_RUN,))
    + _pairs(sections=PR_STEP_3_SECTIONS, phrases=(KEPT_PUSH_ONCE,))
    + _pairs(sections=PR_STEP_6_SECTIONS, phrases=(WAIT_RUN,))
    + _pairs(sections=(CI_OWNS_FIX_BATCH, KIRO_8_34_FIX_BATCH), phrases=(KEPT_MONITOR,))
    + _pairs(sections=(KIRO_9_4_STEP_B,), phrases=(KEPT_REBASE_BRANCH, KEPT_MERGE_BRANCH))
    + _pairs(sections=(KIRO_9_4_STEP_E,), phrases=(KEPT_STEP_E,))
    + _pairs(sections=(KIRO_9_7_HOOK_PROMPT,), phrases=(KEPT_GIT_PUSH_HOOK,))
    + _pairs(sections=(PART_6_1_PUSH_ONCE,), phrases=(KEPT_BATCH_COMPLETE,))
    + _pairs(sections=DISCIPLINE_B_SECTIONS, phrases=(KEPT_CALL_POINTS,))
    + _pairs(sections=REMOTE_SYNC_SECTIONS, phrases=(KEPT_STEP_1B, KEPT_STEP_1C, KEPT_NO_MAIN_CHECKOUT))
    + _pairs(sections=(*MERGING_SECTIONS, WORK_ISSUE_STEP_6_SYNC), phrases=(KEPT_NO_SIDE_TAKING,))
)


@pytest.mark.parametrize(argnames="pair", argvalues=KEPT_PHRASE_PAIRS, ids=[pair.where for pair in KEPT_PHRASE_PAIRS])
def test_the_unchanged_passages_still_read_as_today(pair: Pair) -> None:
    assert pair.holds(), f"UB-2, UB-4 to UB-7: {pair.section.where} no longer says the kept {pair.phrase!r}"


# --- UB-9: no gate reads the test-merge line --------------------------------------------------------------------------


def test_no_gate_reads_sibling_merge() -> None:
    hooks = sorted((ROOT / HOOKS_DIR).glob(pattern=PYTHON_GLOB))
    assert hooks, f"UB-9: no {PYTHON_GLOB} file under {HOOKS_DIR}"
    readers = [path.relative_to(ROOT).as_posix() for path in hooks if SIBLING_MERGE_NAME in _read(path=path)]
    assert not readers, f"UB-9: {readers} hold {SIBLING_MERGE_NAME!r}; no gate may read the test-merge line"
