"""Backlog selection skips an issue with an open blocked-by dependency or open sub-issues (issue #98, AC-1 to AC-5).

SELECT in both clients' ``issue-work-orchestrator`` judged dependencies from the issue text alone, so an issue blocked
by an open one, or a tracking parent, could be selected. Each ``## SELECT`` now reads, in rank order, the native
blocked-by edges of the candidates (GitHub ``call issues/list-dependencies-blocked-by``, GitLab
``call plan#list-all-issue-links`` and its ``is_blocked_by`` links) and, on GitHub, the sub-issues
(``call issues/list-sub-issues``) of the shortlist only, each record with its ``--path`` parameter, skipping a
candidate with an open (GitLab ``opened``) blocker and naming it (AC-2) or with an open sub-issue as a tracking parent
(AC-3), and going to DONE when every candidate is skipped; each stop section counts such a candidate as not workable
(AC-1). ``/work-issue`` Step 1 and the named-issue paths of ``/auto-work`` (both clients) and ``/issues-work`` claim
no such issue and report it as a ``not started`` row of the SESSION verdict, which names both reasons, and Step 1
then records ``Phase: ABANDONED`` (AC-4). AC-5 is this module: it pins those rules at every site AC-5 names.

The text that stays (UB-1 to UB-3): SELECT still weighs the dependencies between issues its text states and still
discards an issue with its assignee set; the SESSION verdict still never rows an issue passed over in SELECT; Step 1
still stops on a closed or absent issue. UB-4 is ``test/test_toolchain_integrity.py``'s.

A row is one criterion, one site (the part of the file the criterion names, from a start marker that occurs once to the
next part of the same or a higher level) and one phrase: ``test_a_site_states_the_dependency_rule`` asserts the site
names the phrase. Whitespace runs, line breaks included, fold to one space before matching; a phrase that starts or
ends with a word character matches only as a whole token, so ``shortlisted`` never satisfies a row about ``shortlist``.

Run: ``python scripts/run_tests.py test/test_selection_dependencies.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

ORCHESTRATOR_CLAUDE = "clients/claude/agents/issue-work-orchestrator.md"
ORCHESTRATOR_KIRO = "clients/kiro/agents/issue-work-orchestrator.md"
WORK_ISSUE = "clients/claude/commands/work-issue.md"
AUTO_WORK_CLAUDE = "clients/claude/commands/auto-work.md"
AUTO_WORK_KIRO = "clients/kiro/prompts/auto-work.md"
ISSUES_WORK = "clients/claude/commands/issues-work.md"

# What ends a section: the next line opening a part of the same or a higher level.
H1_END_RE = re.compile(pattern=r"^# ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
# A level-2 part that may be the file's last runs to the next level-1 or level-2 heading or to the end of the text.
H2_OR_TEXT_END_RE = re.compile(pattern=r"^#{1,2} |\Z", flags=re.MULTILINE)
HEADING_END_RE = re.compile(pattern=r"^#{1,6} ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^\d+[a-z]?\. ", flags=re.MULTILINE)
STEP_END_RE = re.compile(pattern=r"^\*\*Step", flags=re.MULTILINE)
# A bullet of a `/work-issue` step (three spaces, a dash) ends at the next bullet of that indentation or the next step.
STEP_BULLET_END_RE = re.compile(pattern=r"^ {3}- |^\*\*Step", flags=re.MULTILINE)

WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"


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
    """One part of one shipped file: from ``start`` (which occurs once) to the first ``end`` after it."""

    path: str
    label: str
    start: str
    end: re.Pattern[str]

    def _span(self) -> str:
        """The section as written, line breaks and indentation kept."""
        source = _read(path=ROOT / self.path)
        assert source.count(self.start) == 1, f"{self.path}: `{self.start}` does not occur exactly once"
        begin = source.index(self.start)
        match = self.end.search(string=source, pos=begin + len(self.start))
        assert match is not None, f"{self.path}: nothing ends the section that opens with `{self.start}`"
        return source[begin : match.start()]

    def text(self) -> str:
        """The section's text, whitespace folded."""
        return _collapsed(text=self._span())


# The orchestrators (both): SELECT, the DONE it goes to, and the SESSION verdict every exit ends with.
SELECT_HEAD = "## SELECT"
DONE_HEAD = "## DONE"
VERDICT_HEAD = "# The SESSION verdict"
SELECT_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="SELECT", start=SELECT_HEAD, end=H2_END_RE)
SELECT_KIRO = Section(path=ORCHESTRATOR_KIRO, label="SELECT", start=SELECT_HEAD, end=H2_END_RE)
DONE_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="DONE", start=DONE_HEAD, end=H2_END_RE)
DONE_KIRO = Section(path=ORCHESTRATOR_KIRO, label="DONE", start=DONE_HEAD, end=H2_END_RE)
VERDICT_CLAUDE = Section(path=ORCHESTRATOR_CLAUDE, label="The SESSION verdict", start=VERDICT_HEAD, end=H1_END_RE)
VERDICT_KIRO = Section(path=ORCHESTRATOR_KIRO, label="The SESSION verdict", start=VERDICT_HEAD, end=H1_END_RE)

# `/work-issue`: Step 0's bullet that lists the stops needing a recorded release, and Step 1, the fresh read of X.
EVERY_EXIT_BULLET = Section(
    path=WORK_ISSUE, label="Step 0 EVERY exit bullet", start="**EVERY exit from this command", end=STEP_BULLET_END_RE
)
WORK_ISSUE_STEP_1 = Section(
    path=WORK_ISSUE, label="Step 1", start="**Step 1: Read issue X fresh from the remote**", end=STEP_END_RE
)

# `/auto-work` (both): the outer-loop paragraph, its named-issue path, and item 1 of the only three exits.
OUTER_LOOP_HEAD = "Then run the outer loop until DONE"
STOP_ITEM_1_HEAD = "1. **DONE**"
OUTER_LOOP_CLAUDE = Section(
    path=AUTO_WORK_CLAUDE, label="outer-loop paragraph", start=OUTER_LOOP_HEAD, end=HEADING_END_RE
)
OUTER_LOOP_KIRO = Section(path=AUTO_WORK_KIRO, label="outer-loop paragraph", start=OUTER_LOOP_HEAD, end=HEADING_END_RE)
STOP_ITEM_1_CLAUDE = Section(
    path=AUTO_WORK_CLAUDE, label="When you may stop item 1", start=STOP_ITEM_1_HEAD, end=NUMBERED_ITEM_END_RE
)
STOP_ITEM_1_KIRO = Section(
    path=AUTO_WORK_KIRO, label="When you may stop item 1", start=STOP_ITEM_1_HEAD, end=NUMBERED_ITEM_END_RE
)

# `/issues-work`: its named-issue path and its lifecycle, the file's last part.
ISSUES_WORK_SCOPE = Section(
    path=ISSUES_WORK,
    label="Scope, and what does NOT let you stop",
    start="## Scope, and what does NOT let you stop",
    end=H2_END_RE,
)
ISSUES_WORK_LIFECYCLE = Section(
    path=ISSUES_WORK, label="The lifecycle to run", start="## The lifecycle to run", end=H2_OR_TEXT_END_RE
)

AC_1 = "AC-1"
AC_2 = "AC-2"
AC_3 = "AC-3"
AC_4 = "AC-4"
UB_1 = "UB-1"
UB_2 = "UB-2"
UB_3 = "UB-3"

# The edges a candidate's read names (AC-1), the GitLab link type that marks a blocker, and the three `call` records.
CALL_BLOCKED_BY = "call issues/list-dependencies-blocked-by"
CALL_SUB_ISSUES = "call issues/list-sub-issues"
CALL_ISSUE_LINKS = "call plan#list-all-issue-links"
IS_BLOCKED_BY = "is_blocked_by"
# Each record's path parameter, bound to its record: two GitHub records take `issue_number`, so a bare
# `--path issue_number=` would still be satisfied by one of them with the other's parameter gone.
BLOCKED_BY_PARAMETER = "list-dependencies-blocked-by --path issue_number="
SUB_ISSUES_PARAMETER = "list-sub-issues --path issue_number="
ISSUE_LINKS_PARAMETER = "list-all-issue-links --path issue_iid="
# The candidates are read in rank order, and only those read up to issue X are read.
IN_RANK_ORDER = "in rank order"
SHORTLIST = "shortlist"
NO_OTHER_EDGES = "no other issue's edges"
EVERY_CANDIDATE_SKIPPED = "every candidate is skipped"
# An edge is open in GitLab's spelling too (AC-2).
GITLAB_OPENED = "GitLab `opened`"
# The skip's record: the open blocker named (AC-2), the open sub-issue's parent recorded as such (AC-3). The AC-3 row
# is the clause's own words: SELECT's GitLab sentence also says `tracking parent`.
NAMING_THE_BLOCKER = "naming the blocker"
RECORDED_AS_TRACKING_PARENT = "recording it there as a tracking parent"
TRACKING_PARENT = "tracking parent"
# What a stop section counts as not workable (AC-1).
NOT_WORKABLE = "open blocker or open sub-issue"
# A named issue that is blocked or a tracking parent (AC-4).
NOT_STARTED_BLOCKED = "not started: blocked by #<M>"
NOT_STARTED_PARENT = "not started: tracking parent"
NOT_CLAIMED = "is not claimed and the run continues"
INVOKING_MESSAGE = "invoking message"
PHASE_ABANDONED = "`Phase: ABANDONED`"
EVERY_EXIT_STOP = '"X is blocked or a tracking parent" stop'
VERDICT_BLOCKED_BY = "blocked by #<M>"
# The text that stays (UB-1 to UB-3).
DEPENDENCIES_BETWEEN_ISSUES = "dependencies between issues"
ASSIGNEE_SET = "assignee set"
PASSED_OVER = "passed over in SELECT"
NOT_STARTED_CLOSED = "not started: closed"
NOT_STARTED_ABSENT = "not started: <the wrapper's error>"

SELECT_PHRASES: tuple[tuple[str, str], ...] = (
    (AC_1, IN_RANK_ORDER),
    (AC_1, CALL_BLOCKED_BY),
    (AC_1, CALL_SUB_ISSUES),
    (AC_1, CALL_ISSUE_LINKS),
    (AC_1, BLOCKED_BY_PARAMETER),
    (AC_1, SUB_ISSUES_PARAMETER),
    (AC_1, ISSUE_LINKS_PARAMETER),
    (AC_1, IS_BLOCKED_BY),
    (AC_1, SHORTLIST),
    (AC_1, NO_OTHER_EDGES),
    (AC_2, GITLAB_OPENED),
    (AC_2, NAMING_THE_BLOCKER),
    (AC_3, RECORDED_AS_TRACKING_PARENT),
    (AC_1, EVERY_CANDIDATE_SKIPPED),
    (UB_1, DEPENDENCIES_BETWEEN_ISSUES),
    (UB_3, ASSIGNEE_SET),
)
NAMED_PATH_PHRASES: tuple[tuple[str, str], ...] = (
    (AC_4, NOT_STARTED_BLOCKED),
    (AC_4, NOT_STARTED_PARENT),
    (AC_4, NOT_CLAIMED),
)

# Each group of sites, by the criterion and phrase every site of the group must name.
SITE_GROUPS: tuple[tuple[tuple[Section, ...], tuple[tuple[str, str], ...]], ...] = (
    ((SELECT_CLAUDE, SELECT_KIRO), SELECT_PHRASES),
    (
        (DONE_CLAUDE, DONE_KIRO, STOP_ITEM_1_CLAUDE, STOP_ITEM_1_KIRO, ISSUES_WORK_LIFECYCLE),
        ((AC_1, NOT_WORKABLE),),
    ),
    (
        (WORK_ISSUE_STEP_1,),
        (
            (AC_4, CALL_BLOCKED_BY),
            (AC_4, CALL_SUB_ISSUES),
            (AC_4, CALL_ISSUE_LINKS),
            (AC_4, BLOCKED_BY_PARAMETER),
            (AC_4, SUB_ISSUES_PARAMETER),
            (AC_4, ISSUE_LINKS_PARAMETER),
            (AC_2, GITLAB_OPENED),
            (AC_4, NOT_STARTED_BLOCKED),
            (AC_4, NOT_STARTED_PARENT),
            (AC_4, PHASE_ABANDONED),
            (UB_2, NOT_STARTED_CLOSED),
            (UB_2, NOT_STARTED_ABSENT),
        ),
    ),
    ((EVERY_EXIT_BULLET,), ((AC_4, EVERY_EXIT_STOP),)),
    ((OUTER_LOOP_CLAUDE, OUTER_LOOP_KIRO, ISSUES_WORK_SCOPE), NAMED_PATH_PHRASES),
    ((OUTER_LOOP_KIRO,), ((AC_4, INVOKING_MESSAGE),)),
    (
        (VERDICT_CLAUDE, VERDICT_KIRO),
        ((AC_4, VERDICT_BLOCKED_BY), (AC_4, TRACKING_PARENT), (UB_2, PASSED_OVER)),
    ),
)

ROWS: tuple[tuple[str, Section, str], ...] = tuple(
    (criterion, section, phrase)
    for sections, phrases in SITE_GROUPS
    for section in sections
    for criterion, phrase in phrases
)


def _row_ids(rows: tuple[tuple[str, Section, str], ...]) -> list[str]:
    return [f"{criterion} {section.path} {section.label}: {phrase}" for criterion, section, phrase in rows]


@pytest.mark.parametrize(("criterion", "section", "phrase"), ROWS, ids=_row_ids(rows=ROWS))
def test_a_site_states_the_dependency_rule(criterion: str, section: Section, phrase: str) -> None:
    found = _phrase_re(phrase=phrase).search(string=section.text())
    assert found is not None, f"{criterion}: {section.path} ({section.label}) does not name {phrase!r}"
