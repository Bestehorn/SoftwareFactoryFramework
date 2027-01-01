"""The no-commit overrides of the work texts, the rules and the delivery docs (issue #172, design C5).

The phrase oracles of design § Correctness Properties, one parametrized test per criterion taking one row per site
the properties name for it, a row's id being ``<path> <label>``:

- ``test_a_no_commit_text_claims_locally_and_keeps_the_notes`` (AC-1.4): the work-issue block, the orchestrator
  section, auto-work's non-negotiable 3 and its "Keep issue N itself updated live" bullet, continue-work's Step 2, the
  close-session block's Step 3 bullet and the "Trackers differ" paragraph of ``issue-tracking.md`` state the local lock
  as the claim, no tracker write, a findings-ledger row for a defect, no ``framework_update_issue.py file`` and the
  notes in ``qa_log.md`` and ``resume_state.md``, each site what C5 puts there.
- ``test_a_no_commit_text_keeps_the_spec_out_of_the_commits`` (AC-3.1): the work-issue block names the unbound spec
  directory, no spec commit and no spec push at Step 5, and commits of code and tests only; the orchestrator section
  no SPEC PUSH and code and tests.
- ``test_a_no_commit_text_leaves_the_ledger_rows_uncommitted`` (AC-3.2): the work-issue block and the orchestrator
  section leave the ledger rows and lessons uncommitted in the main checkout's hidden files, the block keeping the
  bound bullets as written; the rows paragraph of "The findings ledger" names ``issue-filing-gate`` refusing every
  create and, with no companion bound, a row that stays uncommitted.
- ``test_the_no_commit_pull_request_body_names_the_change_only`` (AC-3.3): the work-issue block's body names ``Refs
  #X``, the change and its tests, and no path the clone's exclude file hides.
- ``test_a_no_commit_text_names_the_exclude_remedy`` (AC-4.2): the "What to commit" paragraph of ``keep-git-clean.md``
  and the close-session block's Step 4 bullet name ``python scripts/install_mode.py exclude <entry>``.
- ``test_a_no_commit_text_awaits_every_run_of_the_head`` (AC-5.1): the work-issue block lists the head's runs once the
  pull request is open (``ci runs --sha``, ``mr checks``), awaits each with the bounded wait re-issued on 11, lists
  again after the last wait; the orchestrator section names ``ci runs --sha``, ``mr checks`` and the GitLab listing
  rule.
- ``test_a_no_commit_text_ends_at_the_end_state_row`` (AC-5.2): the work-issue block writes the end-state row and then
  ``Phase: DONE`` and ``Status: COMPLETED``; the orchestrator section names the end state, the single-issue release,
  and, in one sentence, a loop's ``pull request open`` in ``issue_queue.md`` and refresh → LOAD_ISSUES.
- ``test_a_no_commit_text_blocks_a_head_whose_ci_did_not_pass`` (AC-5.3): the work-issue block fixes a red run as Step
  7 does and names both ``blocked`` rows, each with an ``AWAITING_USER`` line naming the pull request.
- ``test_a_no_commit_text_runs_no_delivery_mode`` (AC-5.4): the work-issue block runs none of Step 8's modes nor Step
  7's first bullet, reads neither delivery setting, and names ``record-landing`` and ``check-handoff``; the
  orchestrator section does not run PR step 5.
- ``test_a_no_commit_close_out_keeps_the_worktree`` (AC-5.5): one sentence of the work-issue block, of the
  orchestrator section and of the worktree bullet of ``keep-git-clean.md`` keeps the worktree, the branch, the remote
  branch where one exists and the lock, in that order; each site says it pushes nothing; the block also runs
  ``CronDelete`` and stops at an existing ``.locks/issue-<X>.lock``, the orchestrator's SELECT skips one; the
  close-session block's Step 6 bullet keeps what work-issue's close-out keeps, pushes nothing, releases no claim.
- ``test_a_session_end_text_names_the_no_commit_end_state`` (AC-5.8): ``delivery.md`` sections 1 and 7, "The SESSION
  verdict" and continue-work's definition of done name ``pull request open — target CI green`` for a no-commit
  install; the ``HANDED_OFF`` bullet of ``run-identity.md`` section 5 names the end state for one; the close-session
  Issues grammar names ``worked → pull request open, target CI green``; auto-work's ``/goal`` condition names the pull
  request open with the target's CI green.
- ``test_a_no_commit_text_stops_before_the_push_without_a_disclosure`` (AC-6.5): the work-issue block runs ``get
  --disclosure`` before the push, pushes and opens nothing on ``required`` or ``unasked``, names both ``blocked`` rows,
  the branch and worktree of the hand disclosure and the operator's ``set`` command, and runs no ``install_mode.py
  set``; the orchestrator section names ``get --disclosure`` and no ``install_mode.py set``.

Issue #191 adds one test, from design C6 and the AC-6.1 row of its § Testing Strategy:

- ``test_the_team_claim_at_each_site`` (AC-6.1, UB-2), one row per site of C6's table, each site in its own
  placeholders. Every site names ``install_mode.py get --claims``. A site that takes the claim (the work-issue block's
  Step 2 bullet, the orchestrator section's SELECT bullet, auto-work's non-negotiable 3) runs both start spans, says a
  refused start ``releases the lock``, holds ``none`` and ``local lock only`` in one sentence, in either order as C6
  words it both ways, and names ``any other exit`` and ``standard error``. A site that releases the claim or keeps it
  for its release (the Step 2 bullet, auto-work's ambiguous-issue drop, continue-work's Step 5, the close-session
  block's Step 6 bullet, the "Trackers differ" paragraph) runs both release spans and holds a release span, ``right
  before`` and ``lock`` in one sentence, in that order. Each site also says what its own row adds: the Step 2 bullet
  ``claims place``, ``not taken``, ``merged or closed`` and a lock stop telling the operator to release the claim and
  then remove the lock (``not started: locked``, ``merged or closed``, a release span and ``lock`` in one sentence, in
  that order); the SELECT bullet ``next candidate``; the drop ``no release``; Step 5 ``claims place`` and ``claiming
  run``; "Trackers differ" ``claims place``, ``claim label`` and both start spans.

A section is found by its heading, bold lead or opening words: each cut runs from its start, which occurs exactly once
in the text cut so far, to the first match of its end after it, else to the end of that text, and a section with
nothing after its start fails, as ``test/test_remote_sync_texts.py`` cuts. A block the change adds is cut from its lead
at a line start, inside the text design C5 places it in: the work-issue block from ``**No-commit install**`` inside
the text from ``**Step 0:`` up to ``**Step 1:``; the close-session block from ``**In a no-commit install**`` inside the
text from "Scope" up to ``**Step 1``, to the next bold lead; the orchestrator section from ``# The no-commit install``
inside the text from ``# Discovery`` up to ``# The Outer Loop``. A block written anywhere else is not found. The
work-issue block's Step 2 bullet and the orchestrator section's SELECT bullet end at the next bullet of their list's own
depth, so each keeps its sub-bullets; the ambiguous-issue drop is found as the escalation item of "When you may stop"
that holds it; continue-work's Step 5 runs to the end of its paragraph. The texts
are read and cut inside the test bodies, so every row is collected whatever the texts say, and a missing section fails
an assertion that names its start. Every phrase is matched on the section's plain text: whitespace runs, line breaks
included, folded to one space, backticks dropped, the ``**`` of bold and the ``'`` of a quoted name kept, case
ignored. A phrase that starts or ends with a word character matches only as a whole token. A claim span is its verb
(GitHub ``start-issue`` or ``release-issue``, GitLab ``issue start`` or ``issue release``) as a whole token, a space,
one issue placeholder of the site's own (``<X>``, ``<N>``, ``<iid>``) and `` --run-id <run id>``. Where phrases must be
stated together, one sentence holds them in their order; a sentence never spans two paragraphs or two bullets, and
fenced blocks and table lines are not prose. Only the product files under ``clients/`` are read, never their
installed copies.

Run: ``python scripts/run_tests.py test/test_no_commit_work_texts.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The product files whose texts are checked.
WORK_ISSUE = "clients/claude/commands/work-issue.md"
ORCHESTRATOR = "clients/claude/agents/issue-work-orchestrator.md"
AUTO_WORK = "clients/claude/commands/auto-work.md"
CONTINUE_WORK = "clients/claude/commands/continue-work.md"
CLOSE_SESSION = "clients/claude/commands/close-session.md"
KEEP_GIT_CLEAN = "clients/claude/rules/keep-git-clean.md"
ISSUE_TRACKING = "clients/claude/rules/issue-tracking.md"
ISSUE_FILING = "clients/claude/rules/issue-filing-discipline.md"
DELIVERY = "clients/common/docs/delivery.md"
RUN_IDENTITY = "clients/claude/docs/run-identity.md"

# The criteria, as the failure messages name them.
AC_1_4 = "AC-1.4"
AC_3_1 = "AC-3.1"
AC_3_2 = "AC-3.2"
AC_3_3 = "AC-3.3"
AC_4_2 = "AC-4.2"
AC_5_1 = "AC-5.1"
AC_5_2 = "AC-5.2"
AC_5_3 = "AC-5.3"
AC_5_4 = "AC-5.4"
AC_5_5 = "AC-5.5"
AC_5_8 = "AC-5.8"
AC_6_1 = "AC-6.1"
AC_6_5 = "AC-6.5"

# The leads the change adds, each at a line start, and the text design C5 places each in.
STEP_0 = "**Step 0:"
WORK_ISSUE_LEAD = "\n**No-commit install**"
DISCOVERY_HEADING = "\n# Discovery"
ORCHESTRATOR_HEADING = "\n# The no-commit install"
SCOPE_PARAGRAPH = "**Scope: THIS session only.**"
CLOSE_SESSION_LEAD = "\n**In a no-commit install**"
CLOSE_SESSION_STEP_3 = "- Step 3"
CLOSE_SESSION_STEP_4 = "- Step 4"
CLOSE_SESSION_STEP_6 = "- Step 6"

# The headings, bold leads and opening words of the sites that exist today.
SESSION_VERDICT_HEADING = "\n# The SESSION verdict"
ISSUES_BLOCK = "**The Issues block**"
NON_NEGOTIABLES_HEADING = "# The five non-negotiables"
NON_NEGOTIABLE_3 = "3. **CLAIM EVERY ISSUE"
COMPACTION_HEADING = "# Surviving a full context window"
LIVE_UPDATES_BULLET = "- Keep issue N itself updated live"
BELT_AND_BRACES = "**Belt and braces.**"
RECONCILE_STEP_2 = "2. Check each against reality"
DEFINITION_OF_DONE = "**Then continue the recorded phase to a terminal state.**"
WHAT_TO_COMMIT_HEADING = "## What to commit vs. what never to commit"
PRINCIPLE_PARAGRAPH = "Principle:"
WORKTREES_HEADING = "## Worktrees and branches"
EPHEMERAL_BULLET = "- Per-issue/per-task worktrees"
GOAL_PARAGRAPH = "The goal:"
FINDINGS_LEDGER_HEADING = "## The findings ledger"
ROWS_PARAGRAPH = "**Rows are written ONLY with**"
DELIVERY_SECTION_1 = "## 1. The modes"
DELIVERY_SECTION_7 = "## 7. How a session ends"
VOCABULARY_HEADING = "## 5. THE FIELD VOCABULARY"
HANDED_OFF_BULLET = "- **`HANDED_OFF` releases"

# The bullets, numbered items and opening words of the sites of design C6 (issue #191) that exist today.
WORK_ISSUE_STEP_2 = "- Step 2"
SELECT_BULLET = "- SELECT"
WHEN_YOU_MAY_STOP_HEADING = "\n# When you may stop"
ESCALATION_ITEM = "2. **A single batched escalation**"
RESUME_STEP_5 = "5. Resume the recorded outer phase"

# What ends a section: the step, heading, bold lead, bullet, numbered item or paragraph named.
STEP_1_END_RE = re.compile(pattern=r"^\*\*Step 1:", flags=re.MULTILINE)
CLOSE_SESSION_STEP_1_END_RE = re.compile(pattern=r"^\*\*Step 1 ", flags=re.MULTILINE)
OUTER_LOOP_END_RE = re.compile(pattern=r"^# The Outer Loop", flags=re.MULTILINE)
BOLD_LEAD_END_RE = re.compile(pattern=r"^\*\*", flags=re.MULTILINE)
BULLET_END_RE = re.compile(pattern=r"^[ \t]*- ", flags=re.MULTILINE)
NUMBERED_ITEM_END_RE = re.compile(pattern=r"^[ \t]*\d+\. ", flags=re.MULTILINE)
PARAGRAPH_END_RE = re.compile(pattern=r"\n[ \t]*\n", flags=re.MULTILINE)
H1_END_RE = re.compile(pattern=r"^# ", flags=re.MULTILINE)
H2_END_RE = re.compile(pattern=r"^#{1,2} ", flags=re.MULTILINE)
# A bullet at its list's own depth or shallower, so a bullet keeps its sub-bullets: the work-issue block's bullets
# stand three spaces in, the orchestrator section's at the line start.
WORK_ISSUE_BULLET_END_RE = re.compile(pattern=r"^ {0,3}- ", flags=re.MULTILINE)
ORCHESTRATOR_BULLET_END_RE = re.compile(pattern=r"^- ", flags=re.MULTILINE)

# How text is cut and matched.
WHITESPACE_RE = re.compile(pattern=r"\s+")
WORD_CHAR_RE = re.compile(pattern=r"\w")
TOKEN_HEAD = r"(?<![\w-])"
TOKEN_TAIL = r"(?![\w-])"
FENCED_BLOCK_RE = re.compile(pattern=r"^[ \t]*```[^\n]*\n.*?^[ \t]*```[ \t]*$", flags=re.MULTILINE | re.DOTALL)
SENTENCE_END_RE = re.compile(pattern=r"(?<=[.!?])\s+")
# A paragraph or a bullet, indented or not, never shares a sentence with the next one.
BLOCK_BOUNDARY_RE = re.compile(pattern=r"\n[ \t]*\n|\n(?=[ \t]*- )")
TABLE_MARK = "|"
CODE_MARK = "`"
LINE_FEED = "\n"
PARAGRAPH_BREAK = "\n\n"
CARRIAGE_RETURN_LINE_FEED = "\r\n"
BLANK = " "
TEXT_ENCODING = "utf-8"

# The words several sites share.
NO_COMMIT = "no-commit"
NO_COMMIT_INSTALL = "no-commit install"
END_STATE = "pull request open \N{EM DASH} target CI green"
END_STATE_WORDS = "end state"
QA_LOG = "qa_log.md"
RESUME_STATE = "resume_state.md"
LOCAL_LOCK_ONLY = "local lock only"
NO_FILE_COMMAND = "no framework_update_issue.py file"
PUSHES_NOTHING = "pushes nothing"
RELEASES_NO_CLAIM = "releases no claim"
AWAITING_USER = "AWAITING_USER"
EXCLUDE_COMMAND = "python scripts/install_mode.py exclude <entry>"
PHASE_DONE = "Phase: DONE"
STATUS_COMPLETED = "Status: COMPLETED"
LEDGER_ROWS_AND_LESSONS = "ledger rows and lessons"
STAY_UNCOMMITTED = "stay uncommitted"
HIDDEN_FILES = "hidden files"
MAIN_CHECKOUT = "main checkout"
OWNER_STATE = "whatever its owner's state"
NO_SET_COMMAND = "no install_mode.py set"

# AC-1.4: the claim is the local lock, the tracker takes no write, a defect becomes a ledger row, the update issue is
# not filed, and the notes go to the spec's qa_log.md and the run's resume_state.md (C5, per site).
WORK_ISSUE_LOCAL_RECORD_PHRASES = (
    LOCAL_LOCK_ONLY,
    "no tracker claim",
    "no parent link",
    "#183",
    "findings-ledger row",
    QA_LOG,
    RESUME_STATE,
    "ticks nothing",
    "comments on nothing",
    RELEASES_NO_CLAIM,
)
ORCHESTRATOR_LOCAL_RECORD_PHRASES = (NO_FILE_COMMAND, QA_LOG, "ledger row", LOCAL_LOCK_ONLY, "no note and no tick")
NON_NEGOTIABLE_3_PHRASES = (NO_COMMIT_INSTALL, LOCAL_LOCK_ONLY)
LIVE_UPDATES_PHRASES = (NO_COMMIT_INSTALL, QA_LOG)
RECONCILE_PHRASES = (NO_COMMIT_INSTALL, NO_FILE_COMMAND)
CLOSE_SESSION_STEP_3_PHRASES = (NO_FILE_COMMAND,)
TRACKERS_DIFFER_PHRASES = (NO_COMMIT_INSTALL, "takes no write", "the claim is the local lock", QA_LOG, RESUME_STATE)

# AC-3.1: the unbound spec directory, no spec commit and no spec push at Step 5, commits of code and tests only.
WORK_ISSUE_SPEC_PHRASES = (
    "<worktree>/.claude/specs/<slug>",
    "no spec commit",
    "no spec push",
    "Step 5",
    "code and tests only",
)
ORCHESTRATOR_SPEC_PHRASES = ("no SPEC PUSH", "code and tests")

# AC-3.2: the ledger rows and lessons stay uncommitted in the main checkout's hidden files; bound, as written.
WORK_ISSUE_LEDGER_PHRASES = (
    LEDGER_ROWS_AND_LESSONS,
    "memory_compile.py",
    STAY_UNCOMMITTED,
    HIDDEN_FILES,
    MAIN_CHECKOUT,
    "bound bullets",
    "as written",
)
ORCHESTRATOR_LEDGER_PHRASES = (LEDGER_ROWS_AND_LESSONS, STAY_UNCOMMITTED, HIDDEN_FILES, MAIN_CHECKOUT)
FINDINGS_LEDGER_PHRASES = (
    NO_COMMIT_INSTALL,
    "issue-filing-gate",
    "refuses every create",
    "no companion bound",
    "stays uncommitted",
)

# AC-3.3: the pull request body.
PULL_REQUEST_BODY_PHRASES = ("Refs #X", "the change and its tests", "no path the clone's exclude file hides")

# AC-4.2: the exclude entry in place of a .gitignore entry.
WHAT_TO_COMMIT_PHRASES = (NO_COMMIT_INSTALL, "exclude file", EXCLUDE_COMMAND, "instead")
CLOSE_SESSION_STEP_4_PHRASES = ("never-commit file", EXCLUDE_COMMAND)

# AC-5.1: the runs of the head listed once the pull request is open, each awaited, listed again after the last wait.
WORK_ISSUE_CI_WAIT_PHRASES = (
    "pull request is open",
    "ci runs --sha <full SHA>",
    "wait-run <id> --timeout-seconds 540",
    "mr checks <iid>",
    "newest pipeline of each ref",
    "a listing taken after a push leaving out every pipeline that a listing taken before that push held",
    "pipeline wait <id> --timeout-seconds 540",
    "re-issued while it exits 11",
    "listed again after the last wait",
    "awaited the same way",
)
ORCHESTRATOR_CI_WAIT_PHRASES = ("ci runs --sha", "mr checks", "leaving out every pipeline")

# AC-5.2: the end-state row, then the single-issue release; a loop goes on to its next issue.
WORK_ISSUE_END_STATE_PHRASES = (
    "last listing",
    END_STATE,
    "Tasks \N{EM DASH}",
    "#<n> open",
    "!<iid> open",
    "maintainers",
    PHASE_DONE,
    STATUS_COMPLETED,
)
ORCHESTRATOR_END_STATE_PHRASES = (END_STATE_WORDS, "single-issue", PHASE_DONE, STATUS_COMPLETED)
LOOP_CLAUSE = ("pull request open", "issue_queue.md", "refresh \N{RIGHTWARDS ARROW} LOAD_ISSUES")

# AC-5.3: a red run fixed as Step 7 fixes one; the two blocked rows, each with its AWAITING_USER line.
WORK_ISSUE_RED_CI_PHRASES = (
    "wait exits 10",
    "failed job",
    "as Step 7 fixes a red run",
    "blocked: CI run <id> did not pass",
    "second empty listing",
    "blocked: no CI run on the head",
    AWAITING_USER,
    "naming the pull request",
)

# AC-5.4: no delivery mode, no Step 7 first bullet, no delivery setting, no record-landing or check-handoff.
WORK_ISSUE_NO_DELIVERY_PHRASES = (
    "first bullet is not run",
    "none of its three modes",
    "neither delivery setting",
    "record-landing",
    "check-handoff",
)
ORCHESTRATOR_NO_DELIVERY_PHRASES = ("PR step 5 is not run",)

# AC-5.5: the close-out keeps the four items, in this order in one sentence, and pushes nothing; a locked issue is
# not taken.
KEPT_ITEMS = ("keeps", "worktree", "branch", "remote branch where one exists", "lock")
WORK_ISSUE_CLOSE_OUT_PHRASES = (
    PUSHES_NOTHING,
    "CronDelete",
    ".locks/issue-<X>.lock",
    OWNER_STATE,
    "not started: locked (<lock path>)",
)
ORCHESTRATOR_CLOSE_OUT_PHRASES = (PUSHES_NOTHING, ".locks/issue-<N>.lock", OWNER_STATE)
CLOSE_SESSION_STEP_6_PHRASES = ("keeps what work-issue's close-out keeps", PUSHES_NOTHING, RELEASES_NO_CLAIM)
EPHEMERAL_BULLET_PHRASES = (NO_COMMIT, PUSHES_NOTHING)

# AC-5.8: the end state named for a no-commit install.
END_STATE_PHRASES = (NO_COMMIT_INSTALL, END_STATE)
HANDED_OFF_PHRASES = (NO_COMMIT_INSTALL, END_STATE_WORDS)
ISSUES_GRAMMAR_PHRASES = ("worked \N{RIGHTWARDS ARROW} pull request open, target CI green",)
GOAL_PHRASES = (NO_COMMIT_INSTALL, "pull request open with the target's CI green")

# AC-6.5: the disclosure answer read before the push; nothing pushed or opened without not-required.
WORK_ISSUE_DISCLOSURE_PHRASES = (
    "Before the push",
    "python scripts/install_mode.py get --disclosure",
    "not-required",
    "no push and no pull request",
    "blocked: the target requires a disclosure",
    "push <branch> from <worktree>",
    "unasked",
    "blocked: no disclosure answer recorded",
    "install_mode.py set --mode no-commit --disclosure",
    NO_SET_COMMAND,
    AWAITING_USER,
)
ORCHESTRATOR_DISCLOSURE_PHRASES = ("get --disclosure", NO_SET_COMMAND)

# AC-6.1: the team claim, in C6's words.
CLAIMS_GET = "install_mode.py get --claims"
CLAIMS_PLACE = "claims place"
LOCK_RELEASE = "releases the lock"
NOT_TAKEN = "not taken"
RIGHT_BEFORE = "right before"
MERGED_OR_CLOSED = "merged or closed"
NONE_PRINTED = "none"
ANY_OTHER_EXIT = "any other exit"
STANDARD_ERROR = "standard error"
NEXT_CANDIDATE = "next candidate"
NO_RELEASE = "no release"
CLAIMING_RUN = "claiming run"
CLAIM_LABEL = "claim label"
LOCK_STOP = "not started: locked"
THE_LOCK = "lock"

# The claim verbs of each forge and the run id every span of one passes (C6).
GITHUB_START = "start-issue"
GITLAB_START = "issue start"
GITHUB_RELEASE = "release-issue"
GITLAB_RELEASE = "issue release"
EITHER_RELEASE = (GITHUB_RELEASE, GITLAB_RELEASE)
ISSUE_PLACEHOLDER = r"<[^<>\s]+>"
RUN_ID_ARGUMENT = " --run-id <run id>"

# Where a site takes the claim: the mode read, the lock a refused start releases, the local lock only where
# `get --claims` prints `none`, and the stop on any other exit with its standard error quoted.
CLAIM_STEP_PHRASES = (CLAIMS_GET, LOCK_RELEASE, NONE_PRINTED, LOCAL_LOCK_ONLY, ANY_OTHER_EXIT, STANDARD_ERROR)
# Where a site releases the claim or keeps it for its release: the mode read and the release right before the lock goes.
CLAIM_RELEASE_PHRASES = (CLAIMS_GET, RIGHT_BEFORE)
# What each site's row of C6's table adds.
WORK_ISSUE_TEAM_PHRASES = (*CLAIM_STEP_PHRASES, RIGHT_BEFORE, CLAIMS_PLACE, NOT_TAKEN, MERGED_OR_CLOSED)
ORCHESTRATOR_TEAM_PHRASES = (*CLAIM_STEP_PHRASES, NEXT_CANDIDATE)
NON_NEGOTIABLE_3_TEAM_PHRASES = CLAIM_STEP_PHRASES
AMBIGUOUS_DROP_TEAM_PHRASES = (*CLAIM_RELEASE_PHRASES, NO_RELEASE)
RESUME_TEAM_PHRASES = (*CLAIM_RELEASE_PHRASES, CLAIMS_PLACE, CLAIMING_RUN)
CLOSE_SESSION_STEP_6_TEAM_PHRASES = CLAIM_RELEASE_PHRASES
TRACKERS_DIFFER_TEAM_PHRASES = (*CLAIM_RELEASE_PHRASES, CLAIMS_PLACE, CLAIM_LABEL)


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


def _span_re(*, verbs: tuple[str, ...]) -> re.Pattern[str]:
    """One of the claim ``verbs``, as a whole token, run on one issue placeholder of the site's own (``<X>``, ``<N>``,
    ``<iid>``) with ``--run-id <run id>``, in plain form, case ignored."""
    verb = "|".join(re.escape(pattern=name) for name in verbs)
    return re.compile(
        pattern=TOKEN_HEAD + f"(?:{verb}) " + ISSUE_PLACEHOLDER + re.escape(pattern=RUN_ID_ARGUMENT),
        flags=re.IGNORECASE,
    )


def _holds(*, text: str, phrase: str) -> bool:
    """Whether the plain ``text`` holds ``phrase``, case ignored."""
    return _phrase_re(phrase=phrase).search(string=text) is not None


def _patterns_in_order(*, text: str, patterns: tuple[re.Pattern[str], ...]) -> bool:
    """Whether the plain ``text`` matches ``patterns`` in their order, each searched from the end of the one before."""
    position = 0
    for pattern in patterns:
        match = pattern.search(string=text, pos=position)
        if match is None:
            return False
        position = match.end()
    return True


def _in_order(*, text: str, phrases: tuple[str, ...]) -> bool:
    """Whether the plain ``text`` holds ``phrases`` in their order, each searched from the end of the one before."""
    return _patterns_in_order(text=text, patterns=tuple(_phrase_re(phrase=phrase) for phrase in phrases))


def _prose(*, text: str) -> str:
    """``text`` with each fenced block replaced by a paragraph break and without its table lines."""
    unfenced = FENCED_BLOCK_RE.sub(repl=PARAGRAPH_BREAK, string=text)
    lines = [line for line in unfenced.split(sep=LINE_FEED) if not line.lstrip().startswith(TABLE_MARK)]
    return LINE_FEED.join(lines)


def _sentences(*, text: str) -> list[str]:
    """The non-empty sentences of ``text``, each in plain form."""
    return [_plain(text=sentence) for sentence in SENTENCE_END_RE.split(string=_folded(text=text)) if sentence]


def _units(*, text: str) -> list[str]:
    """The prose sentences of ``text``, a paragraph or a bullet never sharing one, each in plain form."""
    return [
        sentence for block in BLOCK_BOUNDARY_RE.split(string=_prose(text=text)) for sentence in _sentences(text=block)
    ]


@dataclass(frozen=True)
class Cut:
    """One step of finding a section: from ``start`` to the first ``end`` after it, else to the end of the text, as
    ``test/test_remote_sync_texts.py`` ``Cut`` cuts one."""

    start: str
    end: re.Pattern[str] | None = None

    def apply(self, *, text: str, where: str) -> str:
        count = text.count(self.start)
        assert count == 1, f"{where}: {self.start!r} occurs {count} times, expected exactly once"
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
        assert _folded(text=text[len(start) :]), f"{self.where}: the section holds nothing after {start!r}"
        return text


@dataclass(frozen=True)
class Row:
    """One site of one criterion: the phrases its section holds, and the phrases one sentence of it holds in order."""

    section: Section
    phrases: tuple[str, ...]
    together: tuple[str, ...] = ()

    @property
    def where(self) -> str:
        return self.section.where

    def gaps(self) -> list[str]:
        """One line per phrase the section does not hold, and one when no sentence holds ``together`` in order."""
        text = self.section.found()
        plain = _plain(text=text)
        gaps = [f"does not say {phrase!r}" for phrase in self.phrases if not _holds(text=plain, phrase=phrase)]
        if self.together and not any(_in_order(text=unit, phrases=self.together) for unit in _units(text=text)):
            gaps.append(f"no sentence holds {self.together} in their order")
        return gaps


@dataclass(frozen=True)
class Needle:
    """What a section must hold: the name a failure message gives it, and its pattern on the plain text."""

    name: str
    pattern: re.Pattern[str]

    def found_in(self, *, text: str) -> bool:
        return self.pattern.search(string=text) is not None


def _phrase_needle(*, phrase: str) -> Needle:
    return Needle(name=repr(phrase), pattern=_phrase_re(phrase=phrase))


def _span_needle(*, verbs: tuple[str, ...]) -> Needle:
    return Needle(name=f"'{' or '.join(verbs)} <issue>{RUN_ID_ARGUMENT}'", pattern=_span_re(verbs=verbs))


@dataclass(frozen=True)
class Sentence:
    """Needles one prose sentence of a section holds together: in their order, or in any order where C6 words the
    clause both ways round."""

    needles: tuple[Needle, ...]
    ordered: bool = True

    @property
    def name(self) -> str:
        names = ", ".join(needle.name for needle in self.needles)
        return f"({names}) in their order" if self.ordered else f"({names})"

    def held_by(self, *, unit: str) -> bool:
        if self.ordered:
            return _patterns_in_order(text=unit, patterns=tuple(needle.pattern for needle in self.needles))
        return all(needle.found_in(text=unit) for needle in self.needles)


@dataclass(frozen=True)
class TeamRow(Row):
    """One site of design C6: the phrases its section holds, the claim spans it runs and the sentences it holds."""

    spans: tuple[Needle, ...] = ()
    sentences: tuple[Sentence, ...] = ()

    def gaps(self) -> list[str]:
        """``Row``'s gaps, one line per claim span the section does not run, and one per ``Sentence`` that no prose
        sentence of the section holds."""
        gaps = super().gaps()
        text = self.section.found()
        plain = _plain(text=text)
        units = _units(text=text)
        gaps.extend(f"does not run {span.name}" for span in self.spans if not span.found_in(text=plain))
        gaps.extend(
            f"no sentence holds {sentence.name}"
            for sentence in self.sentences
            if not any(sentence.held_by(unit=unit) for unit in units)
        )
        return gaps


def _ids(*, rows: tuple[Row, ...]) -> list[str]:
    return [row.where for row in rows]


# --- The sections of design C5 ----------------------------------------------------------------------------------------

WORK_ISSUE_BLOCK = Section(
    path=WORK_ISSUE,
    label="No-commit install block",
    cuts=(Cut(start=STEP_0, end=STEP_1_END_RE), Cut(start=WORK_ISSUE_LEAD)),
)
ORCHESTRATOR_SECTION = Section(
    path=ORCHESTRATOR,
    label="The no-commit install",
    cuts=(Cut(start=DISCOVERY_HEADING, end=OUTER_LOOP_END_RE), Cut(start=ORCHESTRATOR_HEADING, end=H1_END_RE)),
)
SESSION_VERDICT = Section(
    path=ORCHESTRATOR, label="The SESSION verdict", cuts=(Cut(start=SESSION_VERDICT_HEADING, end=H1_END_RE),)
)

CLOSE_SESSION_BLOCK_CUTS = (
    Cut(start=SCOPE_PARAGRAPH, end=CLOSE_SESSION_STEP_1_END_RE),
    Cut(start=CLOSE_SESSION_LEAD, end=BOLD_LEAD_END_RE),
)
CLOSE_SESSION_STEP_3_BULLET = Section(
    path=CLOSE_SESSION,
    label="no-commit block Step 3",
    cuts=(*CLOSE_SESSION_BLOCK_CUTS, Cut(start=CLOSE_SESSION_STEP_3, end=BULLET_END_RE)),
)
CLOSE_SESSION_STEP_4_BULLET = Section(
    path=CLOSE_SESSION,
    label="no-commit block Step 4",
    cuts=(*CLOSE_SESSION_BLOCK_CUTS, Cut(start=CLOSE_SESSION_STEP_4, end=BULLET_END_RE)),
)
CLOSE_SESSION_STEP_6_BULLET = Section(
    path=CLOSE_SESSION,
    label="no-commit block Step 6",
    cuts=(*CLOSE_SESSION_BLOCK_CUTS, Cut(start=CLOSE_SESSION_STEP_6, end=BULLET_END_RE)),
)
CLOSE_SESSION_ISSUES_GRAMMAR = Section(
    path=CLOSE_SESSION, label="Issues grammar", cuts=(Cut(start=ISSUES_BLOCK, end=BOLD_LEAD_END_RE),)
)

AUTO_WORK_NON_NEGOTIABLE_3 = Section(
    path=AUTO_WORK,
    label="non-negotiable 3",
    cuts=(Cut(start=NON_NEGOTIABLES_HEADING, end=H1_END_RE), Cut(start=NON_NEGOTIABLE_3, end=NUMBERED_ITEM_END_RE)),
)
AUTO_WORK_LIVE_UPDATES = Section(
    path=AUTO_WORK,
    label="Keep issue N itself updated live",
    cuts=(Cut(start=COMPACTION_HEADING, end=H1_END_RE), Cut(start=LIVE_UPDATES_BULLET, end=BULLET_END_RE)),
)
AUTO_WORK_GOAL = Section(
    path=AUTO_WORK, label="/goal condition", cuts=(Cut(start=BELT_AND_BRACES, end=PARAGRAPH_END_RE),)
)

CONTINUE_WORK_STEP_2 = Section(
    path=CONTINUE_WORK, label="Step 2", cuts=(Cut(start=RECONCILE_STEP_2, end=NUMBERED_ITEM_END_RE),)
)
CONTINUE_WORK_DONE = Section(
    path=CONTINUE_WORK, label="definition of done", cuts=(Cut(start=DEFINITION_OF_DONE, end=PARAGRAPH_END_RE),)
)

KEEP_GIT_CLEAN_WHAT_TO_COMMIT = Section(
    path=KEEP_GIT_CLEAN,
    label="What to commit",
    cuts=(Cut(start=WHAT_TO_COMMIT_HEADING, end=H2_END_RE), Cut(start=PRINCIPLE_PARAGRAPH, end=PARAGRAPH_END_RE)),
)
KEEP_GIT_CLEAN_WORKTREE_BULLET = Section(
    path=KEEP_GIT_CLEAN,
    label="worktree bullet",
    cuts=(Cut(start=WORKTREES_HEADING, end=H2_END_RE), Cut(start=EPHEMERAL_BULLET, end=BULLET_END_RE)),
)
ISSUE_TRACKING_TRACKERS_DIFFER = Section(
    path=ISSUE_TRACKING, label="Trackers differ", cuts=(Cut(start=GOAL_PARAGRAPH, end=PARAGRAPH_END_RE),)
)
ISSUE_FILING_ROWS_PARAGRAPH = Section(
    path=ISSUE_FILING,
    label="The findings ledger rows",
    cuts=(Cut(start=FINDINGS_LEDGER_HEADING, end=H2_END_RE), Cut(start=ROWS_PARAGRAPH, end=PARAGRAPH_END_RE)),
)

DELIVERY_SECTION_1_MODES = Section(
    path=DELIVERY, label="section 1", cuts=(Cut(start=DELIVERY_SECTION_1, end=H2_END_RE),)
)
DELIVERY_SECTION_7_VERDICT = Section(
    path=DELIVERY, label="section 7", cuts=(Cut(start=DELIVERY_SECTION_7, end=H2_END_RE),)
)
RUN_IDENTITY_HANDED_OFF = Section(
    path=RUN_IDENTITY,
    label="section 5 HANDED_OFF bullet",
    cuts=(Cut(start=VOCABULARY_HEADING, end=H2_END_RE), Cut(start=HANDED_OFF_BULLET, end=BULLET_END_RE)),
)

# --- The sites of design C6 that no section above is (issue #191) ----------------------------------------------------

WORK_ISSUE_STEP_2_BULLET = Section(
    path=WORK_ISSUE,
    label="No-commit install block Step 2",
    cuts=(*WORK_ISSUE_BLOCK.cuts, Cut(start=WORK_ISSUE_STEP_2, end=WORK_ISSUE_BULLET_END_RE)),
)
ORCHESTRATOR_SELECT_BULLET = Section(
    path=ORCHESTRATOR,
    label="The no-commit install SELECT",
    cuts=(*ORCHESTRATOR_SECTION.cuts, Cut(start=SELECT_BULLET, end=ORCHESTRATOR_BULLET_END_RE)),
)
AUTO_WORK_AMBIGUOUS_DROP = Section(
    path=AUTO_WORK,
    label="the ambiguous-issue drop",
    cuts=(Cut(start=WHEN_YOU_MAY_STOP_HEADING, end=H1_END_RE), Cut(start=ESCALATION_ITEM, end=NUMBERED_ITEM_END_RE)),
)
CONTINUE_WORK_STEP_5 = Section(
    path=CONTINUE_WORK, label="Step 5", cuts=(Cut(start=RESUME_STEP_5, end=PARAGRAPH_END_RE),)
)


# --- AC-1.4: the local claim, no tracker write, the notes kept locally ------------------------------------------------

LOCAL_RECORD_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_LOCAL_RECORD_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_LOCAL_RECORD_PHRASES),
    Row(section=AUTO_WORK_NON_NEGOTIABLE_3, phrases=NON_NEGOTIABLE_3_PHRASES),
    Row(section=AUTO_WORK_LIVE_UPDATES, phrases=LIVE_UPDATES_PHRASES),
    Row(section=CONTINUE_WORK_STEP_2, phrases=RECONCILE_PHRASES),
    Row(section=CLOSE_SESSION_STEP_3_BULLET, phrases=CLOSE_SESSION_STEP_3_PHRASES),
    Row(section=ISSUE_TRACKING_TRACKERS_DIFFER, phrases=TRACKERS_DIFFER_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=LOCAL_RECORD_ROWS, ids=_ids(rows=LOCAL_RECORD_ROWS))
def test_a_no_commit_text_claims_locally_and_keeps_the_notes(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, (
        f"{AC_1_4}: {row.where} does not state the local claim and the local notes as C5 does:\n" + LINE_FEED.join(gaps)
    )


# --- AC-3.1: the spec stays in the hidden tree ------------------------------------------------------------------------

SPEC_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_SPEC_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_SPEC_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=SPEC_ROWS, ids=_ids(rows=SPEC_ROWS))
def test_a_no_commit_text_keeps_the_spec_out_of_the_commits(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_3_1}: {row.where} does not keep the spec out of the commits:\n" + LINE_FEED.join(gaps)


# --- AC-3.2: the ledger rows and lessons stay uncommitted -------------------------------------------------------------

LEDGER_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_LEDGER_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_LEDGER_PHRASES),
    Row(section=ISSUE_FILING_ROWS_PARAGRAPH, phrases=FINDINGS_LEDGER_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=LEDGER_ROWS, ids=_ids(rows=LEDGER_ROWS))
def test_a_no_commit_text_leaves_the_ledger_rows_uncommitted(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_3_2}: {row.where} does not leave the ledger rows uncommitted:\n" + LINE_FEED.join(gaps)


# --- AC-3.3: the pull request body ------------------------------------------------------------------------------------

PULL_REQUEST_BODY_ROWS = (Row(section=WORK_ISSUE_BLOCK, phrases=PULL_REQUEST_BODY_PHRASES),)


@pytest.mark.parametrize(argnames="row", argvalues=PULL_REQUEST_BODY_ROWS, ids=_ids(rows=PULL_REQUEST_BODY_ROWS))
def test_the_no_commit_pull_request_body_names_the_change_only(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_3_3}: {row.where} does not state the pull request body:\n" + LINE_FEED.join(gaps)


# --- AC-4.2: the exclude entry is the remedy --------------------------------------------------------------------------

EXCLUDE_REMEDY_ROWS = (
    Row(section=KEEP_GIT_CLEAN_WHAT_TO_COMMIT, phrases=WHAT_TO_COMMIT_PHRASES),
    Row(section=CLOSE_SESSION_STEP_4_BULLET, phrases=CLOSE_SESSION_STEP_4_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=EXCLUDE_REMEDY_ROWS, ids=_ids(rows=EXCLUDE_REMEDY_ROWS))
def test_a_no_commit_text_names_the_exclude_remedy(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_4_2}: {row.where} does not name the exclude entry as the remedy:\n" + LINE_FEED.join(gaps)


# --- AC-5.1: every run of the head awaited ----------------------------------------------------------------------------

CI_WAIT_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_CI_WAIT_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_CI_WAIT_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=CI_WAIT_ROWS, ids=_ids(rows=CI_WAIT_ROWS))
def test_a_no_commit_text_awaits_every_run_of_the_head(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_1}: {row.where} does not await every run of the head:\n" + LINE_FEED.join(gaps)


# --- AC-5.2: the end-state row ----------------------------------------------------------------------------------------

END_STATE_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_END_STATE_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_END_STATE_PHRASES, together=LOOP_CLAUSE),
)


@pytest.mark.parametrize(argnames="row", argvalues=END_STATE_ROWS, ids=_ids(rows=END_STATE_ROWS))
def test_a_no_commit_text_ends_at_the_end_state_row(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_2}: {row.where} does not end at the end-state row:\n" + LINE_FEED.join(gaps)


# --- AC-5.3: a head whose CI did not pass -----------------------------------------------------------------------------

RED_CI_ROWS = (Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_RED_CI_PHRASES),)


@pytest.mark.parametrize(argnames="row", argvalues=RED_CI_ROWS, ids=_ids(rows=RED_CI_ROWS))
def test_a_no_commit_text_blocks_a_head_whose_ci_did_not_pass(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_3}: {row.where} does not handle a head whose CI did not pass:\n" + LINE_FEED.join(gaps)


# --- AC-5.4: no delivery mode -----------------------------------------------------------------------------------------

NO_DELIVERY_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_NO_DELIVERY_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_NO_DELIVERY_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=NO_DELIVERY_ROWS, ids=_ids(rows=NO_DELIVERY_ROWS))
def test_a_no_commit_text_runs_no_delivery_mode(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_4}: {row.where} does not leave the delivery modes out:\n" + LINE_FEED.join(gaps)


# --- AC-5.5: the close-out keeps the worktree, the branches and the lock ----------------------------------------------

CLOSE_OUT_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_CLOSE_OUT_PHRASES, together=KEPT_ITEMS),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_CLOSE_OUT_PHRASES, together=KEPT_ITEMS),
    Row(section=CLOSE_SESSION_STEP_6_BULLET, phrases=CLOSE_SESSION_STEP_6_PHRASES),
    Row(section=KEEP_GIT_CLEAN_WORKTREE_BULLET, phrases=EPHEMERAL_BULLET_PHRASES, together=KEPT_ITEMS),
)


@pytest.mark.parametrize(argnames="row", argvalues=CLOSE_OUT_ROWS, ids=_ids(rows=CLOSE_OUT_ROWS))
def test_a_no_commit_close_out_keeps_the_worktree(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_5}: {row.where} does not keep what a no-commit close-out keeps:\n" + LINE_FEED.join(gaps)


# --- AC-5.8: the end state where a session ends -----------------------------------------------------------------------

SESSION_END_ROWS = (
    Row(section=DELIVERY_SECTION_1_MODES, phrases=END_STATE_PHRASES),
    Row(section=DELIVERY_SECTION_7_VERDICT, phrases=END_STATE_PHRASES),
    Row(section=RUN_IDENTITY_HANDED_OFF, phrases=HANDED_OFF_PHRASES),
    Row(section=SESSION_VERDICT, phrases=END_STATE_PHRASES),
    Row(section=CLOSE_SESSION_ISSUES_GRAMMAR, phrases=ISSUES_GRAMMAR_PHRASES),
    Row(section=AUTO_WORK_GOAL, phrases=GOAL_PHRASES),
    Row(section=CONTINUE_WORK_DONE, phrases=END_STATE_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=SESSION_END_ROWS, ids=_ids(rows=SESSION_END_ROWS))
def test_a_session_end_text_names_the_no_commit_end_state(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_5_8}: {row.where} does not name the no-commit end state:\n" + LINE_FEED.join(gaps)


# --- AC-6.5: the disclosure answer stops the session before the push --------------------------------------------------

DISCLOSURE_ROWS = (
    Row(section=WORK_ISSUE_BLOCK, phrases=WORK_ISSUE_DISCLOSURE_PHRASES),
    Row(section=ORCHESTRATOR_SECTION, phrases=ORCHESTRATOR_DISCLOSURE_PHRASES),
)


@pytest.mark.parametrize(argnames="row", argvalues=DISCLOSURE_ROWS, ids=_ids(rows=DISCLOSURE_ROWS))
def test_a_no_commit_text_stops_before_the_push_without_a_disclosure(row: Row) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_6_5}: {row.where} does not stop before the push as C5 does:\n" + LINE_FEED.join(gaps)


# --- AC-6.1 (issue #191): the team claim at each site of design C6 ----------------------------------------------------

START_SPANS = (_span_needle(verbs=(GITHUB_START,)), _span_needle(verbs=(GITLAB_START,)))
RELEASE_SPANS = (_span_needle(verbs=(GITHUB_RELEASE,)), _span_needle(verbs=(GITLAB_RELEASE,)))
# The local lock only where `get --claims` prints `none`: C6's clause names `none` first, auto-work's row last.
NONE_SENTENCE = Sentence(
    needles=(_phrase_needle(phrase=NONE_PRINTED), _phrase_needle(phrase=LOCAL_LOCK_ONLY)), ordered=False
)
# The claim released with the release verb right before its local lock is removed or dropped.
RELEASE_SENTENCE = Sentence(
    needles=(
        _span_needle(verbs=EITHER_RELEASE),
        _phrase_needle(phrase=RIGHT_BEFORE),
        _phrase_needle(phrase=THE_LOCK),
    )
)
# Work-issue's lock stop: after the pull request is merged or closed the operator releases the claim, then removes
# the lock.
LOCK_STOP_SENTENCE = Sentence(
    needles=(
        _phrase_needle(phrase=LOCK_STOP),
        _phrase_needle(phrase=MERGED_OR_CLOSED),
        _span_needle(verbs=EITHER_RELEASE),
        _phrase_needle(phrase=THE_LOCK),
    )
)

TEAM_CLAIM_ROWS = (
    TeamRow(
        section=WORK_ISSUE_STEP_2_BULLET,
        phrases=WORK_ISSUE_TEAM_PHRASES,
        spans=(*START_SPANS, *RELEASE_SPANS),
        sentences=(NONE_SENTENCE, RELEASE_SENTENCE, LOCK_STOP_SENTENCE),
    ),
    TeamRow(
        section=ORCHESTRATOR_SELECT_BULLET,
        phrases=ORCHESTRATOR_TEAM_PHRASES,
        spans=START_SPANS,
        sentences=(NONE_SENTENCE,),
    ),
    TeamRow(
        section=AUTO_WORK_NON_NEGOTIABLE_3,
        phrases=NON_NEGOTIABLE_3_TEAM_PHRASES,
        spans=START_SPANS,
        sentences=(NONE_SENTENCE,),
    ),
    TeamRow(
        section=AUTO_WORK_AMBIGUOUS_DROP,
        phrases=AMBIGUOUS_DROP_TEAM_PHRASES,
        spans=RELEASE_SPANS,
        sentences=(RELEASE_SENTENCE,),
    ),
    TeamRow(
        section=CONTINUE_WORK_STEP_5,
        phrases=RESUME_TEAM_PHRASES,
        spans=RELEASE_SPANS,
        sentences=(RELEASE_SENTENCE,),
    ),
    TeamRow(
        section=CLOSE_SESSION_STEP_6_BULLET,
        phrases=CLOSE_SESSION_STEP_6_TEAM_PHRASES,
        spans=RELEASE_SPANS,
        sentences=(RELEASE_SENTENCE,),
    ),
    TeamRow(
        section=ISSUE_TRACKING_TRACKERS_DIFFER,
        phrases=TRACKERS_DIFFER_TEAM_PHRASES,
        spans=(*START_SPANS, *RELEASE_SPANS),
        sentences=(RELEASE_SENTENCE,),
    ),
)


@pytest.mark.parametrize(argnames="row", argvalues=TEAM_CLAIM_ROWS, ids=_ids(rows=TEAM_CLAIM_ROWS))
def test_the_team_claim_at_each_site(row: TeamRow) -> None:
    gaps = row.gaps()
    assert not gaps, f"{AC_6_1}: {row.where} does not state the team claim as C6 does:\n" + LINE_FEED.join(gaps)
