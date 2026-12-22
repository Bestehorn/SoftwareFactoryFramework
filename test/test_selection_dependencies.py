"""Backlog selection skips an issue with an open blocked-by dependency or open sub-issues (issue #98, AC-1 to AC-5).

SELECT in both clients' ``issue-work-orchestrator`` judged dependencies from the issue text alone, so an issue blocked
by an open one, or a tracking parent, could be selected. Each ``## SELECT`` now ranks the issues and reads, in rank
order and through the wrapper, the native blocked-by edges of each candidate (GitHub
``call issues/list-dependencies-blocked-by``, GitLab ``call plan#list-all-issue-links`` and only its links whose
``link_type`` is ``is_blocked_by``) and, on GitHub only, its sub-issues (``call issues/list-sub-issues``), each record
with its ``--path`` parameter. The first candidate not skipped is X and no other issue's edges are read; a candidate
with an open (GitLab ``opened``) blocker is skipped and the blocker named in the step's ``DL-NNN`` entry (AC-2), one
with an open sub-issue is skipped and recorded there as a tracking parent (AC-3), and SELECT goes to DONE when every
candidate is skipped; each stop section counts such a candidate as not workable (AC-1). ``/work-issue`` Step 1 and the
named-issue paths of ``/auto-work`` (both clients) and ``/issues-work`` read a named issue as SELECT reads a candidate,
claim no such issue and report it as a ``not started`` row of the SESSION verdict, which names both reasons; Step 1
then records ``Phase: ABANDONED``, and the Kiro sentence adds no work-it-first ordering (AC-4). AC-5 is this module:
it pins those rules at every site AC-5 names.

The text that stays (UB-1 to UB-3): one row per unchanged SELECT step (returned work first, the in-progress and lock
discards, the ranking criteria and the footprint preference, the local lock, the claim); SELECT still weighs the
dependencies between issues its text states and still discards an issue with its assignee set, and on GitLab, which
reads no hierarchy, that discard keeps a tracking parent out; the SESSION verdict still never rows an issue passed over
in SELECT; Step 1 still stops on a closed or absent issue. UB-4 is ``test/test_toolchain_integrity.py``'s.

A row is one criterion, one site (the part of the file the criterion names, from a start marker that occurs once to the
next part of the same or a higher level) and one phrase: ``test_a_site_states_the_dependency_rule`` asserts the site
names the phrase, ``test_the_kiro_named_issue_path_adds_no_work_first_ordering`` that the Kiro sentence does not.
Whitespace runs, line breaks included, fold to one space before matching; a phrase that starts or ends with a word
character matches only as a whole token, so ``shortlisted`` never satisfies a row about ``shortlist``. Each phrase
carries the word that gives its clause its meaning (read, open, skips, record, the forge label), so an inverted or
swapped word fails its row as a deleted clause does. On the text
before this change every AC row fails and every UB row passes, except the two UB-3 rows on SELECT's GitLab sentence,
which this change wrote: they fail there too.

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
# Characters of folded text shown on each side of a phrase that should not be there.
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

# Each phrase carries its operative word (read, open, skips, record, the forge label), so a row fails when that word
# is inverted or swapped, not only when its clause is deleted.
# The ranked read (AC-1): the issues ranked, then each candidate's edges read in that order through the wrapper.
RANK_THE_ISSUES = "rank the issues by"
THEN_READ_IN_RANK_ORDER = "Then read, in rank order"
THROUGH_THE_WRAPPER = "through the wrapper"
EACH_CANDIDATES_BLOCKERS = "each candidate's blocked-by dependencies"
# The three `call` records, each under its forge's label, and the filter that keeps only GitLab's blocker links.
GITHUB_CALL_BLOCKED_BY = "(GitHub `call issues/list-dependencies-blocked-by"
CALL_SUB_ISSUES = "call issues/list-sub-issues"
GITLAB_CALL_ISSUE_LINKS = "GitLab `call plan#list-all-issue-links"
LINKS_WHOSE_TYPE_IS_BLOCKED_BY = "the links whose `link_type` is `is_blocked_by`"
# Sub-issues are a GitHub read only.
GITHUB_SUB_ISSUES = "on GitHub, its sub-issues"
# Each record's path parameter, bound to its record: two GitHub records take `issue_number`, so a bare
# `--path issue_number=` would still be satisfied by one of them with the other's parameter gone.
BLOCKED_BY_PARAMETER = "list-dependencies-blocked-by --path issue_number="
SUB_ISSUES_PARAMETER = "list-sub-issues --path issue_number="
ISSUE_LINKS_PARAMETER = "list-all-issue-links --path issue_iid="
# Only the candidates read up to issue X are read, X is the first not skipped, and all skipped is DONE.
SHORTLIST = "shortlist"
SHORTLIST_READ_UP_TO_X = "the candidates read up to X are the shortlist"
NO_OTHER_EDGES = "no other issue's edges are read"
FIRST_NOT_SKIPPED = "The first candidate not skipped is issue X"
EVERY_CANDIDATE_SKIPPED = "every candidate is skipped"
EVERY_SKIPPED_GOES_TO_DONE = "If every candidate is skipped, go to DONE"
# What open means, in both forges' spelling (AC-2, AC-3).
OPEN_STATE = "a blocker or sub-issue is open when its `state` is `open`"
GITLAB_OPENED = "GitLab `opened`"
STEP_1_OPEN_STATE = "`state` `open`, GitLab `opened`"
# The skip and its record: the open blocker skipped and named (AC-2), the open sub-issue's parent skipped and recorded
# as such (AC-3). The AC-3 rows are the clause's own words: SELECT's GitLab sentence also says `tracking parent`.
SKIP_OPEN_BLOCKER = "Skip a candidate with an open blocker"
NAMING_THE_BLOCKER = "naming the blocker"
BLOCKER_IN_ENTRY = "(`#<M>`) in this step's `DL-NNN` entry"
SKIP_OPEN_SUB_ISSUE = "and one with an open sub-issue, recording it there as a tracking parent"
RECORDED_AS_TRACKING_PARENT = "recording it there as a tracking parent"
TRACKING_PARENT = "tracking parent"
# GitLab reads no hierarchy; step 1's assignee discard keeps its tracking parent out (UB-3, written by this change).
GITLAB_NO_HIERARCHY = "GitLab reads no hierarchy"
ASSIGNEE_DISCARD_KEEPS_IT_OUT = "step 1's assignee discard keeps it out"
# What a stop section counts as not workable (AC-1).
NOT_WORKABLE = "open blocker or open sub-issue"
IS_NOT_WORKABLE = "open blocker or open sub-issue is not workable"
NOR_IS_SKIPPED_CANDIDATE = "nor is a candidate SELECT skips for an open blocker or open sub-issue"
DONE_WHEN_ONLY_SUCH_REMAIN = "DONE is reached when only such issues remain"
DONE_SKIPPED_CANDIDATE = "a candidate skipped for an open blocker"
ITEM_1_SKIPPED_CANDIDATE = "a candidate it skips for an open blocker"
LIFECYCLE_SKIPPED_CANDIDATE = "a candidate SELECT skips for an open blocker"
# A named issue that is blocked or a tracking parent (AC-4): read as SELECT reads a candidate, not claimed, rowed.
NAMED_ISSUE_WITH_OPEN_BLOCKER = "A named issue with an open blocked-by dependency"
KIRO_NAMED_ISSUE_WITH_OPEN_BLOCKER = "that has an open blocked-by dependency"
READ_AS_SELECT = "read as SELECT reads a candidate"
NAMED_ISSUE_CONDITION = "open blocked-by dependency or an open sub-issue"
NOT_CLAIMED = "is not claimed and the run continues"
CONTINUES_WITH_BACKLOG = "the run continues with the rest of the backlog"
VERDICT_ROWS_IT = "the SESSION verdict rows it"
ROW_OF_THE_VERDICT = "row of the SESSION verdict"
INVOKING_MESSAGE = "invoking message"
NAMES_IN_INVOKING_MESSAGE = "names in the invoking message"
NOT_STARTED_BLOCKED = "not started: blocked by #<M>"
NOT_STARTED_PARENT = "not started: tracking parent"
# `/work-issue` Step 1 (AC-4): X read as SELECT reads a candidate, not claimed, rowed, and the run abandoned.
READ_X_EDGES = "Read X's edges through the wrapper"
AS_SELECT_STEP_2 = "as the agent definition's SELECT step 2 reads a candidate"
STEP_1_ITS_BLOCKERS = "its blocked-by dependencies (GitHub"
STEP_1_IF_ONE_IS_OPEN = "If one of them is open"
DO_NOT_CLAIM_X = "do NOT claim X"
STEP_1_STOP = "X: stop with the SESSION verdict"
STEP_1_BLOCKED_ROW = "`not started: blocked by #<M>` row naming the open blocker"
STEP_1_PARENT_ROW = "`not started: tracking parent` row for an open sub-issue"
RECORD_PHASE_ABANDONED = "and record `Phase: ABANDONED`"
EVERY_EXIT_STOP = '"X is blocked or a tracking parent" stop'
EVERY_EXIT_STOP_IN_STEP_1 = '"X is blocked or a tracking parent" stop in Step 1'
# The SESSION verdict's `not started` reasons (AC-4).
VERDICT_BLOCKED_BY = "blocked by #<M>"
VERDICT_NOT_CLAIMED = "not claimed because it is `blocked by #<M>`"
VERDICT_OPEN_BLOCKER_GLOSS = "an open blocked-by dependency, or a"
VERDICT_PARENT = "a `tracking parent` with an open sub-issue"
# The text that stays (UB-1 to UB-3): one row per unchanged SELECT step, and the phrases the change kept.
RETURNED_WORK_FIRST = "Returned work first"
LIVE_LOCK_DISCARD = "LIVE local lock held by another run"
RANKING_CRITERIA = "impact / urgency / severity"
FOOTPRINT_PREFERENCE = "does NOT overlap a PR already queued or open"
LOCAL_LOCK = "ACQUIRE THE LOCAL LOCK"
TRACKER_CLAIM = "CLAIM IT IMMEDIATELY on the tracker"
DEPENDENCIES_BETWEEN_ISSUES = "dependencies between issues"
ASSIGNEE_SET = "assignee set"
PASSED_OVER = "passed over in SELECT"
NOT_STARTED_CLOSED = "not started: closed"
NOT_STARTED_ABSENT = "not started: <the wrapper's error>"
# The ordering the Kiro sentence may not add: the Claude commands' work-it-first wording (AC-4).
WORK_THAT_ONE_FIRST = "work that one first"
PRIORITIZE_THAT_ISSUE_FIRST = "prioritize that issue first"

SELECT_PHRASES: tuple[tuple[str, str], ...] = (
    (AC_1, RANK_THE_ISSUES),
    (AC_1, THEN_READ_IN_RANK_ORDER),
    (AC_1, THROUGH_THE_WRAPPER),
    (AC_1, EACH_CANDIDATES_BLOCKERS),
    (AC_1, GITHUB_CALL_BLOCKED_BY),
    (AC_1, CALL_SUB_ISSUES),
    (AC_1, GITLAB_CALL_ISSUE_LINKS),
    (AC_1, BLOCKED_BY_PARAMETER),
    (AC_1, SUB_ISSUES_PARAMETER),
    (AC_1, ISSUE_LINKS_PARAMETER),
    (AC_1, LINKS_WHOSE_TYPE_IS_BLOCKED_BY),
    (AC_1, GITHUB_SUB_ISSUES),
    (AC_1, SHORTLIST),
    (AC_1, SHORTLIST_READ_UP_TO_X),
    (AC_1, NO_OTHER_EDGES),
    (AC_1, FIRST_NOT_SKIPPED),
    (AC_2, OPEN_STATE),
    (AC_2, GITLAB_OPENED),
    (AC_2, SKIP_OPEN_BLOCKER),
    (AC_2, NAMING_THE_BLOCKER),
    (AC_2, BLOCKER_IN_ENTRY),
    (AC_3, SKIP_OPEN_SUB_ISSUE),
    (AC_3, RECORDED_AS_TRACKING_PARENT),
    (AC_1, EVERY_CANDIDATE_SKIPPED),
    (AC_1, EVERY_SKIPPED_GOES_TO_DONE),
    (UB_1, RETURNED_WORK_FIRST),
    (UB_1, LIVE_LOCK_DISCARD),
    (UB_1, RANKING_CRITERIA),
    (UB_1, DEPENDENCIES_BETWEEN_ISSUES),
    (UB_1, FOOTPRINT_PREFERENCE),
    (UB_1, LOCAL_LOCK),
    (UB_1, TRACKER_CLAIM),
    (UB_3, ASSIGNEE_SET),
    (UB_3, GITLAB_NO_HIERARCHY),
    (UB_3, ASSIGNEE_DISCARD_KEEPS_IT_OUT),
)
STEP_1_PHRASES: tuple[tuple[str, str], ...] = (
    (AC_4, READ_X_EDGES),
    (AC_4, AS_SELECT_STEP_2),
    (AC_4, STEP_1_ITS_BLOCKERS),
    (AC_4, GITHUB_CALL_BLOCKED_BY),
    (AC_4, CALL_SUB_ISSUES),
    (AC_4, GITLAB_CALL_ISSUE_LINKS),
    (AC_4, BLOCKED_BY_PARAMETER),
    (AC_4, SUB_ISSUES_PARAMETER),
    (AC_4, ISSUE_LINKS_PARAMETER),
    (AC_4, LINKS_WHOSE_TYPE_IS_BLOCKED_BY),
    (AC_4, GITHUB_SUB_ISSUES),
    (AC_4, STEP_1_IF_ONE_IS_OPEN),
    (AC_2, GITLAB_OPENED),
    (AC_2, STEP_1_OPEN_STATE),
    (AC_4, DO_NOT_CLAIM_X),
    (AC_4, STEP_1_STOP),
    (AC_4, NOT_STARTED_BLOCKED),
    (AC_4, NOT_STARTED_PARENT),
    (AC_4, STEP_1_BLOCKED_ROW),
    (AC_4, STEP_1_PARENT_ROW),
    (AC_4, RECORD_PHASE_ABANDONED),
    (UB_2, NOT_STARTED_CLOSED),
    (UB_2, NOT_STARTED_ABSENT),
)
NAMED_PATH_PHRASES: tuple[tuple[str, str], ...] = (
    (AC_4, NAMED_ISSUE_CONDITION),
    (AC_4, READ_AS_SELECT),
    (AC_4, NOT_STARTED_BLOCKED),
    (AC_4, NOT_STARTED_PARENT),
    (AC_4, NOT_CLAIMED),
    (AC_4, CONTINUES_WITH_BACKLOG),
)

# Each group of sites, by the criterion and phrase every site of the group must name.
SITE_GROUPS: tuple[tuple[tuple[Section, ...], tuple[tuple[str, str], ...]], ...] = (
    ((SELECT_CLAUDE, SELECT_KIRO), SELECT_PHRASES),
    (
        (DONE_CLAUDE, DONE_KIRO, STOP_ITEM_1_CLAUDE, STOP_ITEM_1_KIRO, ISSUES_WORK_LIFECYCLE),
        ((AC_1, NOT_WORKABLE),),
    ),
    ((DONE_CLAUDE, DONE_KIRO, STOP_ITEM_1_CLAUDE, ISSUES_WORK_LIFECYCLE), ((AC_1, IS_NOT_WORKABLE),)),
    ((STOP_ITEM_1_KIRO,), ((AC_1, NOR_IS_SKIPPED_CANDIDATE),)),
    ((DONE_CLAUDE, DONE_KIRO), ((AC_1, DONE_SKIPPED_CANDIDATE), (AC_1, DONE_WHEN_ONLY_SUCH_REMAIN))),
    ((STOP_ITEM_1_CLAUDE,), ((AC_1, ITEM_1_SKIPPED_CANDIDATE),)),
    ((ISSUES_WORK_LIFECYCLE,), ((AC_1, LIFECYCLE_SKIPPED_CANDIDATE),)),
    ((WORK_ISSUE_STEP_1,), STEP_1_PHRASES),
    ((EVERY_EXIT_BULLET,), ((AC_4, EVERY_EXIT_STOP), (AC_4, EVERY_EXIT_STOP_IN_STEP_1))),
    ((OUTER_LOOP_CLAUDE, OUTER_LOOP_KIRO, ISSUES_WORK_SCOPE), NAMED_PATH_PHRASES),
    ((OUTER_LOOP_CLAUDE, ISSUES_WORK_SCOPE), ((AC_4, NAMED_ISSUE_WITH_OPEN_BLOCKER), (AC_4, VERDICT_ROWS_IT))),
    (
        (OUTER_LOOP_KIRO,),
        (
            (AC_4, INVOKING_MESSAGE),
            (AC_4, NAMES_IN_INVOKING_MESSAGE),
            (AC_4, KIRO_NAMED_ISSUE_WITH_OPEN_BLOCKER),
            (AC_4, ROW_OF_THE_VERDICT),
        ),
    ),
    (
        (VERDICT_CLAUDE, VERDICT_KIRO),
        (
            (AC_4, VERDICT_BLOCKED_BY),
            (AC_4, VERDICT_NOT_CLAIMED),
            (AC_4, VERDICT_OPEN_BLOCKER_GLOSS),
            (AC_4, TRACKING_PARENT),
            (AC_4, VERDICT_PARENT),
            (UB_2, PASSED_OVER),
        ),
    ),
)

ROWS: tuple[tuple[str, Section, str], ...] = tuple(
    (criterion, section, phrase)
    for sections, phrases in SITE_GROUPS
    for section in sections
    for criterion, phrase in phrases
)

# Each phrase the Kiro named-issue sentence may not carry (AC-4: it adds no work-it-first ordering).
ABSENT_ROWS: tuple[tuple[str, Section, str], ...] = (
    (AC_4, OUTER_LOOP_KIRO, WORK_THAT_ONE_FIRST),
    (AC_4, OUTER_LOOP_KIRO, PRIORITIZE_THAT_ISSUE_FIRST),
)


def _row_ids(rows: tuple[tuple[str, Section, str], ...]) -> list[str]:
    return [f"{criterion} {section.path} {section.label}: {phrase}" for criterion, section, phrase in rows]


@pytest.mark.parametrize(("criterion", "section", "phrase"), ROWS, ids=_row_ids(rows=ROWS))
def test_a_site_states_the_dependency_rule(criterion: str, section: Section, phrase: str) -> None:
    found = _phrase_re(phrase=phrase).search(string=section.text())
    assert found is not None, f"{criterion}: {section.path} ({section.label}) does not name {phrase!r}"


@pytest.mark.parametrize(("criterion", "section", "phrase"), ABSENT_ROWS, ids=_row_ids(rows=ABSENT_ROWS))
def test_the_kiro_named_issue_path_adds_no_work_first_ordering(criterion: str, section: Section, phrase: str) -> None:
    text = section.text()
    match = _phrase_re(phrase=phrase).search(string=text)
    context = "" if match is None else text[max(0, match.start() - CONTEXT_CHARS) : match.end() + CONTEXT_CHARS]
    assert match is None, f"{criterion}: {section.path} ({section.label}) orders the named issue first: ...{context}..."
