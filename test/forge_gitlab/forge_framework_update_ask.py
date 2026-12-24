"""F:framework-update ask: the operator's verbs and the update run's steps on two machines against this run's project
(issue #95, design.md "End-to-end check"; AC-7.1, with AC-1.1, AC-2.1, AC-2.4, AC-3.1, AC-3.4, AC-3.5, AC-3.7, AC-5.3
and AC-5.4).

The steps under test are this checkout's ``src/payload/scripts/framework_update_issue.py``, started as
``forge_framework_update.py`` starts them: ``sys.executable -X sff_test_marker <script> ...`` with a machine's clone as
the working directory, through ``_invoke_together`` of ``test/forge/ephemeral.py`` (the support module's ``_REUSED``)
given one working directory per process, each answer decoded as the support module's ``_invocation`` decodes it, so
the script starts the product GitLab wrapper beside it with the test marker and the wrapper's guard serves only the
run's ``bestehorn-sff-test/sff-test-<run id>``. What the tests read back goes through the fixture clone's wrapper
(``ephemeral_project.wrapper``) and git (``ephemeral_project.git``), and through a machine's own git.

The module fixture ``ask_world`` sets the module up once on the session project ``ephemeral_project``, under the
session's workspace (the fixture's ``tempfile.mkdtemp``, removed at the session's teardown):

- it asserts only that no update issue is open (an open issue labelled ``framework-update`` and titled ``Framework
  update to <tag>``) and that no open issue carries ``framework-update-hold``: ``forge_framework_update.py`` runs
  before this module in file order, its ``update_world`` refuses any issue labelled ``framework-update`` in the state
  ``all``, and its steps leave closed ones, which this module neither refuses nor counts;
- the framework source, a bare repository holding the annotated release tags v2021.01.01, v2021.02.01 and v2021.03.01,
  all newer than that module's; each message is a first line holding a run of two backticks, a blank line and a second
  paragraph; its path is ``update.source_url``;
- machines A and B under ``framework-update-ask/``, each prepared as that module prepares a machine (its own git
  directory, the fixture clone's token as ``credentials/gitlab-pat.txt`` and ``.git/sff-forge-token``, ``credentials/``
  excluded, ``CLONE_GIT_HELPER``'s two entries in its local git configuration, ``origin`` fetched and the default
  branch checked out at the remote's tip) and given, in its local git configuration too, the entries of
  ``COMMIT_IDENTITY`` (``user.name``, ``user.email``, ``commit.gpgSign`` false), since ``mode`` commits in a worktree
  of the clone with the clone's own configuration;
- on A, one commit of ``.claude/FRAMEWORK_COMMIT`` naming the oldest tag v2021.01.01 and of ``config/framework.json``
  with ``delivery.host`` ``gitlab``, ``delivery.trunk`` the default branch, ``gitlab.hostname``,
  ``gitlab.project_id``, ``update.mode`` ``ask`` and ``update.source_url``, pushed from A; B prepared after the push,
  so it is at A's commit; A's result file ``available v2021.02.01``, B's none.

The tests run in file order (the suite refuses a distributed run), each on the state the one before left (#93
DL-018); N is the update issue of v2021.02.01, the middle tag:

1. ``test_ask_mode_files_the_question`` (AC-1.1, AC-1.2): ``file`` in A exits 0 printing ``in-progress v2021.02.01:
   issue #N (created)``; N is the one open update issue, labelled ``framework-update`` and
   ``framework-update-awaiting-approval``; its description opens with the three provenance lines of ``ask`` mode, holds
   no ``## Ask``, and holds ``## Question`` before ``## Releases crossed``: the first line names the tag, its branch,
   the tag's first note line in an inline code span whose backtick string is longer than the line's backtick run, and
   the installed tag, then D3's three answers; ``## Releases crossed`` holds both lines of the message; A's record is
   ``in-progress`` naming N, waiting.
2. ``test_waiting_issue_is_not_taken`` (AC-7.1): ``take N --run-id forge-ask-run-a --host forge-ask-host-a`` in A exits
   17 printing ``waiting #N: framework-update-awaiting-approval``; ``issue claim-check N`` exits 3; the branch
   ``framework-update-v2021.02.01`` is absent; A's result file is unchanged.
3. ``test_approve_from_the_other_machine`` (AC-2.1): ``approve`` in B exits 0 printing ``approved #N: v2021.02.01 is
   ordinary backlog``; N carries ``framework-update`` alone and a note that is D4's approval comment; B's record is
   ``in-progress`` naming N, not waiting.
4. ``test_approved_issue_becomes_a_pr`` (AC-7.1): ``take N`` in A exits 0 printing ``taken #N:
   framework-update-v2021.02.01 at <the trunk's tip>``, the branch at that tip and A's record ``in-progress``, not
   waiting; the test commits ``forge/framework-update-ask.txt`` on a detached checkout of the branch in A, pushes it to
   the branch and opens its merge request with ``mr create --source <branch> --target <default branch> --title ...``,
   which ``mr list --source-branch <branch>`` lists; B's result file written ``available v2021.03.01``, ``file`` in B
   exits 0 printing ``in-progress v2021.02.01: issue #N (waiting for its PR)``, B's record is ``in-progress`` naming N
   and v2021.02.01, not waiting, and N is still titled ``Framework update to v2021.02.01``.
5. ``test_status_names_mode_hold_issue_and_record`` (AC-3.7): ``status`` in A exits 0 printing ``mode ask at the trunk;
   hold none; update issue #N v2021.02.01 ready, claimed; record in-progress v2021.02.01 #N``; A's result file is
   unchanged.
6. ``test_mode_opens_a_settings_pr`` (AC-3.1, AC-3.2): ``mode ask`` in A exits 0 printing ``update.mode is already ask
   at the trunk; nothing to change``; ``mode auto`` exits 0 printing ``settings PR #<P>: update.mode auto on
   settings-update-mode-auto-<UTC stamp>; it takes effect when it merges``; ``mr get <P>`` reads it ``opened``, from
   that branch to the default branch, titled ``Set update.mode to auto``; the branch's commit, fetched by A, has the
   trunk's tip as its parent, changes ``config/framework.json`` alone and holds ``update.mode`` ``auto`` there; the
   trunk's tip is unchanged and its ``config/framework.json`` still holds ``ask``; ``git worktree list --porcelain`` in
   A names A's clone alone; A's result file is unchanged. In a ``finally`` the test closes the merge request (``call
   ai-coding#update-a-merge-request`` with ``state_event=close``) and deletes its branch (``delete-branch``).
7. ``test_hold_and_release_on_the_update_issue`` (AC-3.4, AC-3.5): ``hold`` in B exits 0 printing ``held: issue #N
   carries framework-update-hold`` and N carries the label; ``hold-check`` in A exits 11 printing that line;
   ``release`` in B exits 0 printing ``released: no open issue carries framework-update-hold``; N is open, labelled
   ``framework-update``, without the hold label; ``hold-check`` in A exits 0 printing ``no hold``.
8. ``test_failed_update_waits_for_the_operator`` (AC-5.3, AC-5.4): ``fail N --run-id forge-ask-run-a --host
   forge-ask-host-a --reason <text>`` in A, the text holding a run of three backticks and no ``'``, exits 0 printing
   ``needs the operator #N: framework-update-needs-operator, the claim released``; N is open and carries
   ``framework-update-needs-operator`` and one note that opens with D6's first sentence, holds the reason in a fenced
   code block whose fence is longer than the reason's backtick run, and holds D6's closing sentence; ``issue
   claim-check N`` exits 3; the branch is present; ``take N`` in B exits 17 printing ``waiting #N:
   framework-update-needs-operator``, B's result file unchanged.
9. ``test_skip_closes_pr_branch_and_issue`` (AC-2.4): ``skip N`` in B exits 0 printing ``skipped #N: v2021.02.01 will
   not be applied``; ``mr list --source-branch <branch> --state all`` lists step 4's merge request alone, ``closed``;
   ``git ls-remote --exit-code`` of the branch exits 2; N is closed with a note that is D5's skip comment; B's record is
   ``held`` ``skipped``.
10. ``test_hold_without_update_issue`` (AC-3.4, AC-3.5): ``hold`` in A exits 0 printing ``held: issue #H carries
    framework-update-hold``; H is open, titled ``Framework updates held``, labelled ``framework-update-hold`` alone, its
    description opening with D7's three provenance lines; ``hold-check`` in B exits 11 printing that line; ``release``
    in B exits 0 printing the released line and H is closed; ``hold-check`` in A exits 0 printing ``no hold``.

Before each verb that reads a label's list after a write of that label, the test first awaits that list with the
bounded re-list of #93 DL-024, listed again every ``LIST_PAUSE_SECONDS`` until ``LIST_DEADLINE_SECONDS`` after the
first list, at the places design.md names for GitHub: ``approve`` (N in the open ``framework-update`` list), step 7's
``hold-check``s and ``release`` (N in, then out of, the open hold list), step 10's ``hold`` (no open update issue),
``hold-check`` and ``release`` (H in, then out of, the open hold list). ``forge_framework_update.py`` reads GitLab's
lists once; a list in the awaited state returns at the first read, so the re-list costs one list on GitLab unless the
list lags.

What the steps print, comment and record is this module's literals (design.md D1, D3 to D7), never read from the code
under test. Everything is created inside the run's project, which the session's teardown deletes; no push carries a
``.gitlab-ci.yml``, so no merge request runs a pipeline; step 4's merge request is closed by ``skip`` and step 6's by
the test, and the module leaves no update issue open and no hold on.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

import json
import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (#10's DL-005).
SUPPORT_MODULE = "forge_gitlab_ephemeral"
ARGUMENT_SEPARATOR = " "
LINE_SEPARATOR = "\n"
TEXT_ENCODING = "utf-8"

# The steps under test (design.md D1), relative to the support module's ``CHECKOUT``, and how they are started: this
# interpreter with the test marker, which the script forwards to every wrapper it starts.
SCRIPT_PATH = Path("src") / "payload" / "scripts" / "framework_update_issue.py"
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
STEP_FILE = "file"
STEP_TAKE = "take"
STEP_HOLD_CHECK = "hold-check"
STEP_APPROVE = "approve"
STEP_SKIP = "skip"
STEP_HOLD = "hold"
STEP_RELEASE = "release"
STEP_STATUS = "status"
STEP_MODE = "mode"
STEP_FAIL = "fail"
OPTION_RUN_ID = "--run-id"
OPTION_HOST = "--host"
OPTION_REASON = "--reason"
MODE_ASK = "ask"
MODE_AUTO = "auto"

# The labels, the update issue's title and branch, and the lines its body opens with in ask mode (#93 D5, D8; D6).
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_AWAITING_APPROVAL = "framework-update-awaiting-approval"
LABEL_NEEDS_OPERATOR = "framework-update-needs-operator"
UPDATE_TITLE = "Framework update to {tag}"
#: An update issue's title, whatever its tag (#93 ``TITLE_RE``), applied with ``fullmatch``.
UPDATE_TITLE_PATTERN = re.compile(pattern=r"Framework update to \S+")
BRANCH_NAME = "framework-update-{tag}"
HEADS_PREFIX = "refs/heads/"
PROVENANCE_LINES = (
    "Origin: framework-release",
    "Subject: process",
    "Filing-rationale: HUMAN-REQUEST — update.mode " + MODE_ASK + " files one issue per framework release",
)

# The question of an issue that waits for the operator (design.md D3).
QUESTION_HEADING = "## Question"
ASK_HEADING = "## Ask"
RELEASES_HEADING = "## Releases crossed"
#: A second-level heading; ``### <tag>`` under ``## Releases crossed`` is none.
SECTION_PREFIX = "## "
#: D3's first line: each placeholder filled with ``re.escape`` of its text; ``fence`` is the backtick string of the
#: inline code span around the first note line, one space inside each end.
QUESTION_FIRST_LINE = (
    r"Apply framework release {tag} to this project, on the branch {branch}\? Its notes open with "
    r"(?P<fence>`+) {note} (?P=fence); the trunk has {installed}\."
)
QUESTION_ANSWERS = (
    "- `/framework-update approve` (Recommended): the next free worker applies it and opens its PR.",
    "- `/framework-update skip`: this release is not applied; a newer release opens a new update issue.",
    "- `/framework-update mode auto`: approve it, and apply every later release without asking (a settings PR).",
)
BACKTICK_RUN = re.compile(pattern=r"`+")
FENCE_GROUP = "fence"

# The steps' exit statuses and lines (design.md D1; #93 D2).
EXIT_DONE = 0
EXIT_HELD = 11
EXIT_WAITING = 17
FILED_LINE = "in-progress {tag}: issue #{number} ({how})"
FILED_CREATED_LINE = re.compile(pattern=r"in-progress (?P<tag>\S+): issue #(?P<number>[0-9]+) \(created\)")
HOW_WAITING_FOR_PR = "waiting for its PR"
WAITING_LINE = "waiting #{number}: {label}"
TAKEN_LINE = "taken #{number}: {branch} at {sha}"
APPROVED_LINE = "approved #{number}: {tag} is ordinary backlog"
SKIPPED_LINE = "skipped #{number}: {tag} will not be applied"
FAILED_LINE = "needs the operator #{number}: " + LABEL_NEEDS_OPERATOR + ", the claim released"
HOLD_LINE = "held: issue #{number} carries " + LABEL_HOLD
HOLD_LINE_PATTERN = re.compile(pattern=r"held: issue #(?P<number>[0-9]+) carries " + re.escape(pattern=LABEL_HOLD))
NO_HOLD_LINE = "no hold"
RELEASED_LINE = "released: no open issue carries " + LABEL_HOLD
STATUS_LINE = (
    "mode {mode} at the trunk; hold {hold}; update issue #{number} {tag} {readiness}, {claim}; record {record}"
)
STATUS_NONE = "none"
STATUS_READY = "ready"
STATUS_CLAIMED = "claimed"
STATUS_RECORD = "{state} {tag} #{number}"
MODE_ALREADY_LINE = "update.mode is already {mode} at the trunk; nothing to change"
#: ``mode auto``'s line: the settings PR's number and its branch, ``settings-update-mode-<m>-<%Y%m%dT%H%M%SZ>`` (D9).
SETTINGS_PR_LINE = re.compile(
    pattern=r"settings PR #(?P<number>[0-9]+): update\.mode "
    + MODE_AUTO
    + r" on (?P<branch>settings-update-mode-"
    + MODE_AUTO
    + r"-[0-9]{8}T[0-9]{6}Z); it takes effect when it merges"
)
SETTINGS_PR_TITLE = "Set update.mode to {mode}"
NUMBER_GROUP = "number"
TAG_GROUP = "tag"
BRANCH_GROUP = "branch"

# The wrapper marks every note it writes (`gitlab_api/comment_marker.py`), restated here as the test's own literal:
# the stored body of a note ``T`` is ``T + MARKER_SEPARATOR + COMMENT_MARKER``.
COMMENT_MARKER = "<!-- software-factory-framework -->"
MARKER_SEPARATOR = "\n\n"

# The comments the verbs write on the update issue (design.md D4, D5, D6).
APPROVE_COMMENT = (
    "Approved with `/framework-update approve`: the update to {tag} is ordinary backlog; the next free worker takes it "
    "on the branch framework-update-{tag}."
)
SKIP_COMMENT = (
    "Skipped with `/framework-update skip`: release {tag} is not applied here; a newer release opens a new update "
    "issue."
)
FAIL_COMMENT_OPENING = "The update to {tag} could not be finished and waits for the operator."
FAIL_COMMENT_CLOSING = (
    "`/framework-update approve {number}` lets a worker take it again on framework-update-{tag}; "
    "`/framework-update skip {number}` skips the release."
)
#: The reason step 8 gives ``fail``: no ``'`` (D11 item 8), and a run of three backticks, so its fence must be longer.
FAIL_REASON = "The forge suite stopped the update of the run {run_id} on purpose, at ``` a run of three backticks."
#: A fenced code block holding exactly the reason (filled with ``re.escape`` of it), applied with ``re.MULTILINE``.
FENCED_REASON = r"^(?P<fence>`{{3,}})[^`\n]*\n{reason}\n(?P=fence)[ \t]*$"

# The hold issue ``hold`` creates when no update issue is open (design.md D7).
HOLD_ISSUE_TITLE = "Framework updates held"
HOLD_PROVENANCE_LINES = (
    "Origin: human-request",
    "Subject: process",
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until /framework-update "
    "release",
)

# The two machines and the framework source, under the session's workspace, in directories of this module's own.
WORLD_DIRECTORY = "framework-update-ask"
MACHINE_A = "ask-machine-a"
MACHINE_B = "ask-machine-b"
RUN_A = "forge-ask-run-a"
RUN_B = "forge-ask-run-b"
HOST_A = "forge-ask-host-a"
HOST_B = "forge-ask-host-b"
SOURCE_WORK_DIRECTORY = "ask-framework-work"
SOURCE_BARE_DIRECTORY = "ask-framework-source.git"
SOURCE_COMMIT_MESSAGE = "The forge suite's ask-mode framework"

# The release tags, all newer than forge_framework_update.py's: the oldest the trunk's installed tag, the middle the
# update issue's, the newest the one step 4's ``file`` in B is given.
INSTALLED_TAG = "v2021.01.01"
INSTALLED_DATE = "2021-01-01"
MIDDLE_TAG = "v2021.02.01"
NEWEST_TAG = "v2021.03.01"
RELEASE_TAGS = (INSTALLED_TAG, MIDDLE_TAG, NEWEST_TAG)
RELEASE_NOTE_LINE = "The forge suite's ask-mode release {tag}, its first line holding a `` run of two backticks."
RELEASE_NOTE_PARAGRAPH = "Its second paragraph, which the question leaves out."
RELEASE_MESSAGE = RELEASE_NOTE_LINE + LINE_SEPARATOR + LINE_SEPARATOR + RELEASE_NOTE_PARAGRAPH

# The setup commit: the marker (its first line's third field the installed tag) and the project file.
MARKER_PATH = Path(".claude") / "FRAMEWORK_COMMIT"
MARKER_TEXT = "{commit} {date} {tag}\n"
SETTINGS_PATH = Path("config") / "framework.json"
SETTINGS_INDENT = 2
NAMESPACE_DELIVERY = "delivery"
MEMBER_HOST = "host"
MEMBER_TRUNK = "trunk"
NAMESPACE_GITLAB = "gitlab"
MEMBER_HOSTNAME = "hostname"
MEMBER_PROJECT_ID = "project_id"
NAMESPACE_UPDATE = "update"
MEMBER_MODE = "mode"
MEMBER_SOURCE_URL = "source_url"
DELIVERY_HOST = "gitlab"
SETTINGS_COMMIT_MESSAGE = "Install the framework {tag} in ask mode for the forge run {run_id}"

# Step 4's work on the update branch and its merge request.
WORK_FILE = Path("forge") / "framework-update-ask.txt"
WORK_FILE_TEXT = "The forge suite's work on the update to {tag} in the run {run_id}.\n"
WORK_COMMIT_MESSAGE = "Apply the forge suite's update to {tag} for the run {run_id}"
UPDATE_MR_TITLE = "Framework update to {tag} for the forge run {run_id}"

# A machine's credential files: the wrapper's token file, kept out of every commit, beside git's token file.
WRAPPER_TOKEN_FILE = Path("credentials") / "gitlab-pat.txt"
EXCLUDED_CREDENTIALS = WRAPPER_TOKEN_FILE.parent.as_posix() + "/"

# The check's result file in a machine's git directory and its records (#93 D3, design.md D10).
RESULT_FILENAME = "framework-update.json"
RECORD_INDENT = 2
RECORD_LINE_END = "\n"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
FIELD_REASON = "reason"
STATE_AVAILABLE = "available"
STATE_IN_PROGRESS = "in-progress"
STATE_HELD = "held"
REASON_SKIPPED = "skipped"

# The product GitLab wrapper's subcommands and options the tests read back and act with (gitlab_api/commands/).
WRAPPER_EXIT_OK = 0
#: ``issue claim-check`` of an open issue that nothing claims.
CLAIM_CHECK_UNCLAIMED = 3
ISSUE_GROUP = "issue"
MR_GROUP = "mr"
ACTION_LIST = "list"
ACTION_SHOW = "show"
ACTION_CREATE = "create"
ACTION_GET = "get"
ACTION_CLAIM_CHECK = "claim-check"
ACTION_CLOSE = "close"
CMD_CALL = "call"
CMD_DELETE_BRANCH = "delete-branch"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_TITLE = "--title"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
STATE_ALL = "all"
# The records read and sent with ``call``: the notes of an issue (``families/plan.py`` "Notes API: List all issue
# notes") and the update of a merge request (``families/ai_coding.py`` "Merge requests API: Update a merge request",
# whose ``state_event`` is one of ``close`` and ``reopen``), neither in ``call``'s gated or destructive sets.
NOTES_RECORD = "plan#list-all-issue-notes"
MR_UPDATE_RECORD = "ai-coding#update-a-merge-request"
ISSUE_IID_PARAMETER = "issue_iid"
MR_IID_PARAMETER = "merge_request_iid"
STATE_EVENT_PARAMETER = "state_event"
STATE_EVENT_CLOSE = "close"
PARAMETER_ASSIGNMENT = "="
# The fields of the printed records (docs.gitlab.com/api/issues/, /api/merge_requests/, /api/notes/; ``delete-branch``).
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_LABELS = "labels"
FIELD_DESCRIPTION = "description"
FIELD_BODY = "body"
FIELD_SYSTEM = "system"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"
FIELD_BRANCH = "branch"
FIELD_DELETED = "deleted"

#: #93 DL-024: a list read the next verb depends on is listed again this long apart, until this long after the first
#: list; GitLab gives no figure for how soon an issue's label change is listed, so the bounds are this module's own.
LIST_PAUSE_SECONDS = 2.0
LIST_DEADLINE_SECONDS = 60.0

# The git commands the setup and the checks run.
GIT_EXIT_OK = 0
#: ``git ls-remote --exit-code``: "Exit with status "2" when no matching refs are found"
#: (git-scm.com/docs/git-ls-remote).
LS_REMOTE_NOT_FOUND = 2
GIT_INIT = "init"
GIT_BARE_OPTION = "--bare"
GIT_COMMIT = "commit"
GIT_ALLOW_EMPTY_OPTION = "--allow-empty"
GIT_MESSAGE_OPTION = "-m"
GIT_TAG = "tag"
GIT_ANNOTATE_OPTION = "-a"
#: No tag is signed, whatever the machine's configuration (``tag.gpgSign``).
GIT_NO_TAG_SIGNING = ("-c", "tag.gpgSign=false")
GIT_PUSH = "push"
GIT_LS_REMOTE = "ls-remote"
GIT_TAGS_OPTION = "--tags"
GIT_EXIT_CODE_OPTION = "--exit-code"
GIT_REMOTE = "remote"
GIT_REMOTE_ADD = "add"
GIT_FETCH = "fetch"
GIT_CHECKOUT = "checkout"
GIT_RESET_BRANCH_OPTION = "-B"
GIT_TRACK_OPTION = "--track"
GIT_DETACH_OPTION = "--detach"
GIT_REV_PARSE = "rev-parse"
GIT_ADD = "add"
GIT_SHOW = "show"
GIT_DIFF = "diff"
GIT_NAME_ONLY_OPTION = "--name-only"
GIT_WORKTREE = "worktree"
GIT_WORKTREE_LIST = "list"
GIT_PORCELAIN_OPTION = "--porcelain"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_CONFIG = "config"
GIT_LOCAL_OPTION = "--local"
GIT_ADD_VALUE_OPTION = "--add"
HEAD = "HEAD"
FETCH_HEAD = "FETCH_HEAD"
ORIGIN_REMOTE = "origin"
REMOTE_BRANCH_SEPARATOR = "/"
TAG_REFSPEC = "refs/tags/{tag}:refs/tags/{tag}"
TAG_REF = "refs/tags/{tag}"
REFSPEC = "{source}:{destination}"
BLOB_NAME = "{revision}:{path}"
PARENT_REVISION = "{revision}^"
#: ``git worktree list --porcelain``: each worktree opens with ``worktree <path>`` (git-scm.com/docs/git-worktree).
WORKTREE_LINE_PREFIX = "worktree "
#: The field separator of ``ls-remote``'s lines.
FIELD_SEPARATOR = "\t"


@dataclass(frozen=True)
class Machine:
    """One machine of the check: its name, its clone (the project root its steps run in), the support module's git
    runner bound to the clone, its result file, and the run id and host its claims name."""

    name: str
    clone: Path
    git: Any
    result: Path
    run_id: str
    host: str


@dataclass(frozen=True)
class AskWorld:
    """What ``ask_world`` set up: the two machines and the trunk's tip, the commit A pushed."""

    machine_a: Machine
    machine_b: Machine
    trunk_tip: str


def _support() -> ModuleType:
    """The GitLab forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """``arguments`` as one command line, for a failure message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _assignment(*, name: str, value: str) -> str:
    """A ``call`` parameter's ``<name>=<value>``."""
    return name + PARAMETER_ASSIGNMENT + value


def _update_branch() -> str:
    """The update branch of the middle tag, ``framework-update-v2021.02.01``."""
    return BRANCH_NAME.format(tag=MIDDLE_TAG)


def _update_ref() -> str:
    """The update branch's ref, ``refs/heads/framework-update-v2021.02.01``."""
    return HEADS_PREFIX + _update_branch()


# ---------------------------------------------------------------------------------------------------------------------
# The fixture clone's wrapper and git: what the tests read back
# ---------------------------------------------------------------------------------------------------------------------


def _assert_exit(*, project: Any, arguments: Sequence[str], expected: int) -> Any:
    """The ``Invocation`` of the product GitLab wrapper run with ``arguments`` in the fixture clone, asserted to have
    exited ``expected``."""
    invocation = project.wrapper.run(arguments=list(arguments))
    assert invocation.returncode == expected, (
        f"`{_command(arguments=arguments)}` exited {invocation.returncode}, not {expected}: {invocation.stderr.strip()}"
    )
    return invocation


def _record(*, project: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product GitLab wrapper printed for ``arguments``, after asserting that it exited 0."""
    answer = _assert_exit(project=project, arguments=arguments, expected=WRAPPER_EXIT_OK).json()
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, project: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product GitLab wrapper printed for ``arguments``, after asserting that it exited
    0."""
    answer = _assert_exit(project=project, arguments=arguments, expected=WRAPPER_EXIT_OK).json()
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _iid(*, item: Mapping[str, Any]) -> int:
    """The integer ``iid`` of an issue or a merge request."""
    iid = item.get(FIELD_IID)
    assert isinstance(iid, int) and not isinstance(iid, bool), f"a record without an integer {FIELD_IID}: {item}"
    return iid


def _labels(*, issue: Mapping[str, Any]) -> List[str]:
    """The issue's label names."""
    labels = issue.get(FIELD_LABELS)
    assert isinstance(labels, list), f"issue #{issue.get(FIELD_IID)} has no {FIELD_LABELS} list: {issue}"
    return [str(label) for label in labels]


def _issue(*, project: Any, iid: int) -> Mapping[str, Any]:
    """Issue ``iid`` as ``issue show <iid>`` prints it."""
    return _record(project=project, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])


def _close_issue_if_open(*, project: Any, iid: int) -> None:
    """``issue close <iid>`` when issue ``iid`` is still open: the clean-up of a hold issue a failed step left."""
    if _issue(project=project, iid=iid).get(FIELD_STATE) == STATE_OPENED:
        _record(project=project, arguments=[ISSUE_GROUP, ACTION_CLOSE, str(iid)])


def _description(*, issue: Mapping[str, Any]) -> str:
    """The issue's description, asserted to be text."""
    description = issue.get(FIELD_DESCRIPTION)
    assert isinstance(description, str), f"issue #{issue.get(FIELD_IID)} has no description: {issue}"
    return description


def _labelled(*, project: Any, label: str, state: str) -> List[Mapping[str, Any]]:
    """The issues of ``state`` labelled ``label``, ``issue list --state <state> --labels <label>`` (every page)."""
    return _records(project=project, arguments=[ISSUE_GROUP, ACTION_LIST, OPTION_STATE, state, OPTION_LABELS, label])


def _update_titled(*, issues: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """The issues of ``issues`` titled ``Framework update to <tag>``."""
    return [issue for issue in issues if UPDATE_TITLE_PATTERN.fullmatch(string=str(issue.get(FIELD_TITLE))) is not None]


def _shown(*, issues: Sequence[Mapping[str, Any]]) -> str:
    """``issues`` as a failure message names them: number, title, state and labels."""
    return str(
        [
            f"#{issue.get(FIELD_IID)} {issue.get(FIELD_TITLE)!r} {issue.get(FIELD_STATE)} {issue.get(FIELD_LABELS)}"
            for issue in issues
        ]
    )


def _listed_once(
    *, project: Any, label: str, state: str, settled: Callable[..., bool], awaited: str
) -> List[Mapping[str, Any]]:
    """The bounded re-list (#93 DL-024): ``issue list --state <state> --labels <label>`` once ``settled(issues=...)``
    holds of it, listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until ``LIST_DEADLINE_SECONDS`` after the
    first list began (``time.monotonic``), when the test fails naming the last list and ``awaited``."""
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        listed = _labelled(project=project, label=label, state=state)
        if settled(issues=listed):
            return listed
        assert time.monotonic() < deadline, (
            f"the {state} issues labelled {label} are {_shown(issues=listed)} {LIST_DEADLINE_SECONDS:g} seconds after "
            f"the first list, not {awaited}"
        )
        logger.info(
            "The %s issues labelled %s are %s, not %s yet; listing again", state, label, _shown(issues=listed), awaited
        )
        time.sleep(LIST_PAUSE_SECONDS)


def _await_listed(*, project: Any, label: str, iid: int, listed: bool) -> None:
    """Issue ``iid`` is in the open list of ``label`` (``listed``), or out of it, within the bounded re-list."""

    def settled(*, issues: Sequence[Mapping[str, Any]]) -> bool:
        return (iid in [_iid(item=issue) for issue in issues]) == listed

    where = "in" if listed else "out of"
    _listed_once(
        project=project, label=label, state=STATE_OPENED, settled=settled, awaited=f"issue #{iid} {where} the list"
    )


def _the_open_update_issue(*, project: Any) -> int:
    """The ``iid`` of the one open update issue, titled ``Framework update to v2021.02.01``, within the bounded
    re-list."""
    title = UPDATE_TITLE.format(tag=MIDDLE_TAG)

    def settled(*, issues: Sequence[Mapping[str, Any]]) -> bool:
        return [issue.get(FIELD_TITLE) for issue in _update_titled(issues=issues)] == [title]

    listed = _listed_once(
        project=project,
        label=LABEL_UPDATE,
        state=STATE_OPENED,
        settled=settled,
        awaited=f"the one open update issue {title!r}",
    )
    return _iid(item=_update_titled(issues=listed)[0])


def _await_no_open_update_issue(*, project: Any) -> None:
    """No open issue labelled ``framework-update`` is titled ``Framework update to <tag>``, within the bounded
    re-list."""

    def settled(*, issues: Sequence[Mapping[str, Any]]) -> bool:
        return not _update_titled(issues=issues)

    _listed_once(project=project, label=LABEL_UPDATE, state=STATE_OPENED, settled=settled, awaited="no update issue")


def _note_bodies(*, project: Any, iid: int) -> List[str]:
    """The body of each note of issue ``iid`` that is no system note, ``call plan#list-all-issue-notes`` (every
    page)."""
    path = _assignment(name=ISSUE_IID_PARAMETER, value=str(iid))
    notes = _records(project=project, arguments=[CMD_CALL, NOTES_RECORD, OPTION_PATH, path])
    bodies = [note.get(FIELD_BODY) for note in notes if note.get(FIELD_SYSTEM) is not True]
    return [body for body in bodies if isinstance(body, str)]


def _stripped_lines(*, text: str) -> List[str]:
    """Each line of ``text``, stripped."""
    return [line.strip() for line in text.splitlines()]


def _remote_tip(*, project: Any, ref: str) -> Optional[str]:
    """The tip of ``ref`` on the project, ``git ls-remote --exit-code origin <ref>`` in the fixture clone,
    authenticated; ``None`` when it exits 2 (no such ref)."""
    arguments = [GIT_LS_REMOTE, GIT_EXIT_CODE_OPTION, ORIGIN_REMOTE, ref]
    invocation = project.git.run(arguments=arguments, authenticated=True)
    if invocation.returncode == LS_REMOTE_NOT_FOUND:
        return None
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` exited {invocation.returncode}: {invocation.stderr.strip()}"
    )
    lines = [line.split(sep=FIELD_SEPARATOR) for line in invocation.stdout.splitlines()]
    tips = [fields[0] for fields in lines if len(fields) == 2 and fields[1] == ref]
    assert len(tips) == 1, f"`git {_command(arguments=arguments)}` listed {invocation.stdout!r}, not one {ref}"
    return tips[0]


def _merge_requests(*, project: Any, branch: str, state: str) -> List[Mapping[str, Any]]:
    """The merge requests of the source branch ``branch`` in ``state``, ``mr list --source-branch <branch> --state
    <state>`` (every page)."""
    arguments = [MR_GROUP, ACTION_LIST, OPTION_SOURCE_BRANCH, branch, OPTION_STATE, state]
    return _records(project=project, arguments=arguments)


def _open_merge_request(*, project: Any, branch: str, title: str) -> int:
    """A merge request of ``branch`` into the default branch, ``mr create --source <branch> --target <default branch>
    --title <title>``, asserted to print it open between those branches; its ``iid``."""
    arguments = [
        MR_GROUP,
        ACTION_CREATE,
        OPTION_SOURCE,
        branch,
        OPTION_TARGET,
        project.default_branch,
        OPTION_TITLE,
        title,
    ]
    created = _record(project=project, arguments=arguments)
    printed = (created.get(FIELD_STATE), created.get(FIELD_SOURCE_BRANCH), created.get(FIELD_TARGET_BRANCH))
    expected = (STATE_OPENED, branch, project.default_branch)
    assert printed == expected, f"`{_command(arguments=arguments)}` printed {printed}, not {expected}: {created}"
    return _iid(item=created)


def _close_merge_request(*, project: Any, iid: int) -> None:
    """``call ai-coding#update-a-merge-request`` of merge request ``iid`` with ``state_event=close``, asserted to print
    it closed."""
    arguments = [
        CMD_CALL,
        MR_UPDATE_RECORD,
        OPTION_PATH,
        _assignment(name=MR_IID_PARAMETER, value=str(iid)),
        OPTION_RAW_FIELD,
        _assignment(name=STATE_EVENT_PARAMETER, value=STATE_EVENT_CLOSE),
    ]
    closed = _record(project=project, arguments=arguments)
    assert closed.get(FIELD_STATE) == STATE_CLOSED, f"`{_command(arguments=arguments)}` printed {closed}"


def _delete_branch(*, project: Any, branch: str) -> None:
    """``delete-branch <branch>``, asserted to print it deleted."""
    deleted = _record(project=project, arguments=[CMD_DELETE_BRANCH, branch])
    printed = (deleted.get(FIELD_BRANCH), deleted.get(FIELD_DELETED))
    assert printed == (branch, True), f"`{CMD_DELETE_BRANCH} {branch}` printed {deleted}"


# ---------------------------------------------------------------------------------------------------------------------
# The machines: git, the result files and the steps
# ---------------------------------------------------------------------------------------------------------------------


def _git(*, git: Any, arguments: Sequence[str]) -> str:
    """The standard output, stripped, of ``git`` run with ``arguments`` through its own local configuration (no
    per-command helper), asserted to have exited 0."""
    invocation = git.run(arguments=list(arguments))
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` exited {invocation.returncode}: {invocation.stderr.strip()}"
    )
    return str(invocation.stdout).strip()


def _record_bytes(*, record: Mapping[str, object]) -> bytes:
    """A result file's bytes: JSON with an indent of two and a closing line end."""
    return (json.dumps(obj=record, indent=RECORD_INDENT) + RECORD_LINE_END).encode(encoding=TEXT_ENCODING)


def _available(*, tag: str) -> Dict[str, object]:
    """The check's record ``available <tag>``, installed v2021.01.01."""
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: tag, FIELD_INSTALLED: INSTALLED_TAG}


def _in_progress(*, number: int, waiting: bool) -> Dict[str, object]:
    """The steps' record of the update issue ``number`` of the middle tag, ``waiting`` or not."""
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: MIDDLE_TAG, FIELD_ISSUE: number, FIELD_WAITING: waiting}


def _held(*, reason: str) -> Dict[str, object]:
    """The steps' record ``held`` of the middle tag for ``reason``."""
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: MIDDLE_TAG, FIELD_REASON: reason}


def _result(*, machine: Machine) -> Any:
    """The JSON the machine's result file holds."""
    assert machine.result.is_file(), f"{machine.name} has no result file {machine.result}"
    return json.loads(s=machine.result.read_bytes().decode(encoding=TEXT_ENCODING))


def _assert_result(*, machine: Machine, expected: Mapping[str, object]) -> None:
    """The machine's result file holds ``expected``."""
    held = _result(machine=machine)
    assert held == expected, f"{machine.name}'s result file holds {held}, not {expected}"


def _step_argv(*, support: ModuleType, arguments: Sequence[str]) -> List[str]:
    """The argv a step is started with: this interpreter, the test marker, the script's absolute path, ``arguments``."""
    script = support.CHECKOUT / SCRIPT_PATH
    return [sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(script), *arguments]


def _run_steps(*, runs: Sequence[Tuple[Machine, Sequence[str]]]) -> List[Any]:
    """The ``Invocation`` of each step of ``runs``, in their order: each started in its machine's clone through
    ``_invoke_together``, every one started before the first is waited for (#93 DL-019), and decoded as the support
    module's ``run_together`` decodes an answer (``_invocation``)."""
    support = _support()
    completed = support._REUSED._invoke_together(
        argv_lists=[_step_argv(support=support, arguments=arguments) for _, arguments in runs],
        directory=None,
        directories=[machine.clone for machine, _ in runs],
    )
    return [
        support._invocation(returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr)
        for answer in completed
    ]


def _run_step(*, machine: Machine, arguments: Sequence[str]) -> Any:
    """The ``Invocation`` of one step in ``machine``'s clone, started as ``_run_steps`` starts it."""
    return _run_steps(runs=[(machine, arguments)])[0]


def _outcome(*, machine: Machine, invocation: Any) -> str:
    """One machine's step as a failure message names it: its exit, its line and its standard error."""
    return (
        f"{machine.name}: exit {invocation.returncode}, standard output {invocation.stdout.strip()!r}, standard "
        f"error {invocation.stderr.strip()}"
    )


def _assert_step(*, machine: Machine, arguments: Sequence[str], expected_exit: int, expected_line: str) -> Any:
    """The ``Invocation`` of the step ``arguments`` in ``machine``, asserted to have exited ``expected_exit`` printing
    exactly ``expected_line``."""
    invocation = _run_step(machine=machine, arguments=arguments)
    answered = (invocation.returncode, invocation.stdout.strip())
    assert answered == (expected_exit, expected_line), (
        f"`{_command(arguments=arguments)}` in {machine.name} is not exit {expected_exit} {expected_line!r}: "
        f"{_outcome(machine=machine, invocation=invocation)}"
    )
    return invocation


def _matched_step(
    *, machine: Machine, arguments: Sequence[str], expected_exit: int, pattern: re.Pattern[str]
) -> re.Match[str]:
    """The match of ``pattern`` on the one line the step ``arguments`` printed in ``machine``, asserted to have exited
    ``expected_exit`` with a line ``pattern`` matches whole."""
    invocation = _run_step(machine=machine, arguments=arguments)
    line = pattern.fullmatch(string=invocation.stdout.strip())
    assert invocation.returncode == expected_exit and line is not None, (
        f"`{_command(arguments=arguments)}` in {machine.name} is not exit {expected_exit} with a line matching "
        f"{pattern.pattern!r}: {_outcome(machine=machine, invocation=invocation)}"
    )
    return line


def _take_arguments(*, number: int, machine: Machine) -> List[str]:
    """``take <number> --run-id <the machine's run id> --host <the machine's host>``."""
    return [STEP_TAKE, str(number), OPTION_RUN_ID, machine.run_id, OPTION_HOST, machine.host]


def _fetched(*, machine: Machine, ref: str) -> str:
    """The commit ``ref`` names on the project: ``git fetch origin <ref>`` in ``machine``, then ``FETCH_HEAD``."""
    _git(git=machine.git, arguments=[GIT_FETCH, ORIGIN_REMOTE, ref])
    return _git(git=machine.git, arguments=[GIT_REV_PARSE, FETCH_HEAD])


def _mode_at(*, machine: Machine, revision: str) -> object:
    """``update.mode`` of ``config/framework.json`` at ``revision`` in ``machine``'s repository."""
    blob = BLOB_NAME.format(revision=revision, path=SETTINGS_PATH.as_posix())
    document = json.loads(s=_git(git=machine.git, arguments=[GIT_SHOW, blob]))
    assert isinstance(document, dict), f"{blob} holds no JSON object: {document!r}"
    update = document.get(NAMESPACE_UPDATE)
    assert isinstance(update, dict), f"{blob} holds no {NAMESPACE_UPDATE} object: {document}"
    return update.get(MEMBER_MODE)


def _worktrees(*, machine: Machine) -> List[Path]:
    """The worktrees ``git worktree list --porcelain`` names in ``machine``, each path resolved."""
    listed = _git(git=machine.git, arguments=[GIT_WORKTREE, GIT_WORKTREE_LIST, GIT_PORCELAIN_OPTION])
    return [
        Path(line[len(WORKTREE_LINE_PREFIX) :]).resolve()
        for line in listed.splitlines()
        if line.startswith(WORKTREE_LINE_PREFIX)
    ]


def _commit_on_update_branch(*, project: Any, machine: Machine) -> str:
    """Step 4's work: on a detached checkout of the update branch's fetched tip in ``machine``, the file
    ``forge/framework-update-ask.txt`` written, added and committed by name, and pushed to the branch; then, in a
    ``finally``, the default branch checked out again. Its commit's SHA."""
    fetched = _fetched(machine=machine, ref=_update_ref())
    _git(git=machine.git, arguments=[GIT_CHECKOUT, GIT_DETACH_OPTION, fetched])
    try:
        target = machine.clone / WORK_FILE
        target.parent.mkdir(parents=True, exist_ok=True)
        text = WORK_FILE_TEXT.format(tag=MIDDLE_TAG, run_id=project.run_id)
        target.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
        named = WORK_FILE.as_posix()
        message = WORK_COMMIT_MESSAGE.format(tag=MIDDLE_TAG, run_id=project.run_id)
        _git(git=machine.git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, named])
        _git(git=machine.git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, message, GIT_PATHSPEC_SEPARATOR, named])
        pushed = _git(git=machine.git, arguments=[GIT_REV_PARSE, HEAD])
        refspec = REFSPEC.format(source=HEAD, destination=_update_ref())
        _git(git=machine.git, arguments=[GIT_PUSH, ORIGIN_REMOTE, refspec])
    finally:
        _git(git=machine.git, arguments=[GIT_CHECKOUT, project.default_branch])
    return pushed


# ---------------------------------------------------------------------------------------------------------------------
# The setup (design.md "End-to-end check")
# ---------------------------------------------------------------------------------------------------------------------


def _framework_source(*, support: ModuleType, base: Path) -> Tuple[str, str]:
    """The framework source under ``base``: one empty commit tagged with each of ``RELEASE_TAGS``, annotated with its
    message, pushed into a bare repository; its path, as ``update.source_url`` names it, and the commit."""
    work = base / SOURCE_WORK_DIRECTORY
    work.mkdir()
    work_git = support.SubprocessGitRunner(clone=work, helper=support.CLONE_GIT_HELPER)
    _git(git=work_git, arguments=[GIT_INIT])
    _git(git=work_git, arguments=[GIT_COMMIT, GIT_ALLOW_EMPTY_OPTION, GIT_MESSAGE_OPTION, SOURCE_COMMIT_MESSAGE])
    commit = _git(git=work_git, arguments=[GIT_REV_PARSE, HEAD])
    for tag in RELEASE_TAGS:
        message = RELEASE_MESSAGE.format(tag=tag)
        _git(
            git=work_git,
            arguments=[*GIT_NO_TAG_SIGNING, GIT_TAG, GIT_ANNOTATE_OPTION, tag, GIT_MESSAGE_OPTION, message],
        )
    bare = base / SOURCE_BARE_DIRECTORY
    bare.mkdir()
    bare_git = support.SubprocessGitRunner(clone=bare, helper=support.CLONE_GIT_HELPER)
    _git(git=bare_git, arguments=[GIT_INIT, GIT_BARE_OPTION])
    source = bare.as_posix()
    _git(git=work_git, arguments=[GIT_PUSH, source, *[TAG_REFSPEC.format(tag=tag) for tag in RELEASE_TAGS]])
    listed = _git(git=work_git, arguments=[GIT_LS_REMOTE, GIT_TAGS_OPTION, source])
    missing = [tag for tag in RELEASE_TAGS if TAG_REF.format(tag=tag) not in listed]
    assert not missing, f"the framework source {source} lists no {missing}: {listed!r}"
    return source, commit


def _exclude_credentials(*, support: ModuleType, clone: Path) -> None:
    """``credentials/`` appended to the clone's ``.git/info/exclude``, on a line of its own."""
    exclude = clone / support.GIT_EXCLUDE_FILE
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_bytes() if exclude.is_file() else b""
    line_end = LINE_SEPARATOR.encode(encoding=TEXT_ENCODING)
    separator = line_end if existing and not existing.endswith(line_end) else b""
    exclude.write_bytes(data=existing + separator + EXCLUDED_CREDENTIALS.encode(encoding=TEXT_ENCODING) + line_end)


def _configure(*, support: ModuleType, git: Any, options: Sequence[str], add: bool) -> None:
    """The clone's local git configuration given each entry of ``options``, pairs of ``-c`` and ``<key>=<value>``, in
    their order: with ``git config --local --add`` when ``add`` (a key given twice keeps both values, as
    ``CLONE_GIT_HELPER``'s entries need), else with ``git config --local``."""
    reused = support._REUSED
    pairs = list(zip(options[0::2], options[1::2]))
    assert pairs and len(options) == 2 * len(pairs), f"{len(options)} options are no pairs of an option and an entry"
    assert all(option == reused.CONFIG_OPTION for option, _ in pairs), (
        f"the options {list(options)} are not pairs of {reused.CONFIG_OPTION} and an entry"
    )
    adding = [GIT_ADD_VALUE_OPTION] if add else []
    for _, entry in pairs:
        key, _, value = entry.partition(reused.CONFIG_ASSIGNMENT)
        _git(git=git, arguments=[GIT_CONFIG, GIT_LOCAL_OPTION, *adding, key, value])


def _prepare_machine(
    *, support: ModuleType, project: Any, base: Path, name: str, run_id: str, host: str, token: bytes
) -> Machine:
    """Machine ``name`` under ``base``: a clone with its own git directory, its two credential files holding
    ``token``, ``credentials/`` excluded, ``COMMIT_IDENTITY``'s entries and ``CLONE_GIT_HELPER``'s two entries in its
    local configuration, ``origin`` the project, fetched through that configuration, and the default branch checked out
    at the remote's tip."""
    clone = base / name
    clone.mkdir()
    git = support.SubprocessGitRunner(clone=clone, helper=support.CLONE_GIT_HELPER)
    _git(git=git, arguments=[GIT_INIT])
    support._write_owner_only(path=clone / support.CLONE_GIT_TOKEN_FILE, data=token)
    (clone / WRAPPER_TOKEN_FILE).parent.mkdir()
    support._write_owner_only(path=clone / WRAPPER_TOKEN_FILE, data=token)
    _exclude_credentials(support=support, clone=clone)
    _configure(support=support, git=git, options=support.COMMIT_IDENTITY, add=False)
    _configure(support=support, git=git, options=support.CLONE_GIT_HELPER(clone=clone), add=True)
    _git(
        git=git,
        arguments=[GIT_REMOTE, GIT_REMOTE_ADD, ORIGIN_REMOTE, support.ORIGIN_URL.format(full_path=project.full_path)],
    )
    _git(git=git, arguments=[GIT_FETCH, ORIGIN_REMOTE])
    tracked = ORIGIN_REMOTE + REMOTE_BRANCH_SEPARATOR + project.default_branch
    _git(
        git=git,
        arguments=[GIT_CHECKOUT, GIT_RESET_BRANCH_OPTION, project.default_branch, GIT_TRACK_OPTION, tracked],
    )
    common = Path(_git(git=git, arguments=list(support._REUSED.GIT_COMMON_DIR_ARGUMENTS)))
    return Machine(name=name, clone=clone, git=git, result=common / RESULT_FILENAME, run_id=run_id, host=host)


def _settings_bytes(*, support: ModuleType, project: Any, source_url: str) -> bytes:
    """The setup commit's ``config/framework.json``: the delivery, GitLab and update keys of the check, ``update.mode``
    ``ask``."""
    document = {
        NAMESPACE_DELIVERY: {MEMBER_HOST: DELIVERY_HOST, MEMBER_TRUNK: project.default_branch},
        NAMESPACE_GITLAB: {MEMBER_HOSTNAME: support.GITLAB_HOSTNAME, MEMBER_PROJECT_ID: project.full_path},
        NAMESPACE_UPDATE: {MEMBER_MODE: MODE_ASK, MEMBER_SOURCE_URL: source_url},
    }
    return (json.dumps(obj=document, indent=SETTINGS_INDENT) + LINE_SEPARATOR).encode(encoding=TEXT_ENCODING)


def _push_setup_commit(
    *, support: ModuleType, project: Any, machine: Machine, source_url: str, framework_commit: str
) -> str:
    """The setup commit, made in ``machine`` on the remote's default-branch tip and pushed from there: the marker
    naming the installed tag and ``config/framework.json``, added and committed by name; its SHA, the trunk's tip."""
    marker = machine.clone / MARKER_PATH
    marker.parent.mkdir(exist_ok=True)
    text = MARKER_TEXT.format(commit=framework_commit, date=INSTALLED_DATE, tag=INSTALLED_TAG)
    marker.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    settings = machine.clone / SETTINGS_PATH
    settings.parent.mkdir(exist_ok=True)
    settings.write_bytes(data=_settings_bytes(support=support, project=project, source_url=source_url))
    named = [MARKER_PATH.as_posix(), SETTINGS_PATH.as_posix()]
    message = SETTINGS_COMMIT_MESSAGE.format(tag=INSTALLED_TAG, run_id=project.run_id)
    _git(git=machine.git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, *named])
    _git(git=machine.git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, message, GIT_PATHSPEC_SEPARATOR, *named])
    tip = _git(git=machine.git, arguments=[GIT_REV_PARSE, HEAD])
    _git(git=machine.git, arguments=[GIT_PUSH, ORIGIN_REMOTE, project.default_branch])
    return tip


@pytest.fixture(scope="module")
def ask_world(ephemeral_project: Any) -> AskWorld:
    """The module's setup (design.md "End-to-end check"), once, on the session project: no update issue open and no
    hold on; the framework source; machine A and the setup commit pushed from it; machine B after the push, at that
    commit; A's result file ``available v2021.02.01``."""
    support = _support()
    project = ephemeral_project
    opened = _update_titled(issues=_labelled(project=project, label=LABEL_UPDATE, state=STATE_OPENED))
    assert not opened, f"the project has open update issues already: {_shown(issues=opened)}"
    holds = _labelled(project=project, label=LABEL_HOLD, state=STATE_OPENED)
    assert not holds, f"the project has open issues labelled {LABEL_HOLD} already: {_shown(issues=holds)}"
    base = project.clone.parent / WORLD_DIRECTORY
    base.mkdir()
    source_url, framework_commit = _framework_source(support=support, base=base)
    token = (project.clone / support.CLONE_GIT_TOKEN_FILE).read_bytes()
    machine_a = _prepare_machine(
        support=support, project=project, base=base, name=MACHINE_A, run_id=RUN_A, host=HOST_A, token=token
    )
    tip = _push_setup_commit(
        support=support, project=project, machine=machine_a, source_url=source_url, framework_commit=framework_commit
    )
    machine_b = _prepare_machine(
        support=support, project=project, base=base, name=MACHINE_B, run_id=RUN_B, host=HOST_B, token=token
    )
    head_b = _git(git=machine_b.git, arguments=[GIT_REV_PARSE, HEAD])
    assert head_b == tip, f"{MACHINE_B} is at {head_b}, not at the setup commit {tip} {MACHINE_A} pushed"
    machine_a.result.write_bytes(data=_record_bytes(record=_available(tag=MIDDLE_TAG)))
    logger.info("Machines %s and %s are at the trunk's tip %s, update.mode %s", MACHINE_A, MACHINE_B, tip, MODE_ASK)
    return AskWorld(machine_a=machine_a, machine_b=machine_b, trunk_tip=tip)


# ---------------------------------------------------------------------------------------------------------------------
# What the steps write, checked (design.md D3, D6, D9)
# ---------------------------------------------------------------------------------------------------------------------


def _longest_backtick_run(*, text: str) -> int:
    """The length of the longest run of backticks in ``text``; 0 when it holds none."""
    return max((len(run) for run in BACKTICK_RUN.findall(string=text)), default=0)


def _assert_question(*, number: int, description: str) -> None:
    """D3 on issue ``number``'s ``description``: no ``## Ask``; ``## Question`` after the provenance lines, the next
    second-level heading ``## Releases crossed``; between them exactly D3's first line, its code span's backtick string
    longer than the note line's longest run, and the three answers; ``## Releases crossed`` holds both lines of the
    middle tag's message."""
    lines = _stripped_lines(text=description)
    assert ASK_HEADING not in lines, f"issue #{number}'s description holds {ASK_HEADING}:\n{description}"
    headings = [index for index, line in enumerate(lines) if line.startswith(SECTION_PREFIX)]
    named = [lines[index] for index in headings]
    assert named[:2] == [QUESTION_HEADING, RELEASES_HEADING], (
        f"issue #{number}'s sections are {named}, not {QUESTION_HEADING} then {RELEASES_HEADING}:\n{description}"
    )
    start, end = headings[0], headings[1]
    assert start >= len(PROVENANCE_LINES), f"issue #{number}'s {QUESTION_HEADING} precedes its provenance lines"
    question = [line for line in lines[start + 1 : end] if line]
    assert len(question) == 1 + len(QUESTION_ANSWERS), (
        f"issue #{number}'s {QUESTION_HEADING} holds {len(question)} lines, not {1 + len(QUESTION_ANSWERS)}: {question}"
    )
    note = RELEASE_NOTE_LINE.format(tag=MIDDLE_TAG)
    first_line = re.compile(
        pattern=QUESTION_FIRST_LINE.format(
            tag=re.escape(pattern=MIDDLE_TAG),
            branch=re.escape(pattern=_update_branch()),
            note=re.escape(pattern=note),
            installed=re.escape(pattern=INSTALLED_TAG),
        )
    )
    first = first_line.fullmatch(string=question[0])
    assert first is not None, f"issue #{number}'s question opens {question[0]!r}, not D3's line naming {note!r}"
    fence = first.group(FENCE_GROUP)
    longest = _longest_backtick_run(text=note)
    assert len(fence) > longest, (
        f"the code span's backtick string {fence!r} is not longer than the note's run {longest}"
    )
    assert tuple(question[1:]) == QUESTION_ANSWERS, (
        f"issue #{number}'s question answers {question[1:]}, not {list(QUESTION_ANSWERS)}"
    )
    crossed = lines[end + 1 :]
    missing = [line for line in (note, RELEASE_NOTE_PARAGRAPH) if line not in crossed]
    assert not missing, f"issue #{number}'s {RELEASES_HEADING} lacks {missing}:\n{description}"


def _assert_fail_comment(*, bodies: Sequence[str], number: int, reason: str) -> None:
    """D6's comment among issue ``number``'s note ``bodies``: one note opens with its first sentence, holds ``reason``
    in a fenced code block whose fence is longer than the reason's longest backtick run, and holds its closing
    sentence as a line."""
    opening = FAIL_COMMENT_OPENING.format(tag=MIDDLE_TAG)
    closing = FAIL_COMMENT_CLOSING.format(number=number, tag=MIDDLE_TAG)
    comments = [body for body in bodies if _stripped_lines(text=body)[:1] == [opening]]
    assert len(comments) == 1, f"{len(comments)} notes of issue #{number} open with {opening!r}, not one: {bodies}"
    comment = comments[0]
    block = re.compile(pattern=FENCED_REASON.format(reason=re.escape(pattern=reason)), flags=re.MULTILINE)
    fenced = block.search(string=comment)
    assert fenced is not None, f"issue #{number}'s note holds no fenced code block of exactly {reason!r}:\n{comment}"
    fence = fenced.group(FENCE_GROUP)
    longest = _longest_backtick_run(text=reason)
    assert len(fence) > longest, f"the reason's fence {fence!r} is not longer than its backtick run of {longest}"
    assert closing in _stripped_lines(text=comment), f"issue #{number}'s note lacks the line {closing!r}:\n{comment}"


def _assert_settings_pr(*, project: Any, world: AskWorld, machine: Machine, iid: int, branch: str) -> None:
    """D9 on the settings merge request ``iid`` of ``branch``: open from it to the default branch and titled for
    ``auto``; the branch's commit a child of the trunk's tip that changes ``config/framework.json`` alone, holding
    ``update.mode`` ``auto``; the trunk's tip unchanged, its mode still ``ask``; ``machine``'s clone its only
    worktree."""
    merge_request = _record(project=project, arguments=[MR_GROUP, ACTION_GET, str(iid)])
    fields = (FIELD_STATE, FIELD_SOURCE_BRANCH, FIELD_TARGET_BRANCH, FIELD_TITLE)
    read = tuple(merge_request.get(field) for field in fields)
    expected = (STATE_OPENED, branch, project.default_branch, SETTINGS_PR_TITLE.format(mode=MODE_AUTO))
    assert read == expected, f"the settings merge request !{iid} reads {read}, not {expected}"
    proposed = _fetched(machine=machine, ref=HEADS_PREFIX + branch)
    parent = _git(git=machine.git, arguments=[GIT_REV_PARSE, PARENT_REVISION.format(revision=proposed)])
    assert parent == world.trunk_tip, f"{branch}'s commit {proposed} has the parent {parent}, not {world.trunk_tip}"
    changed = _git(git=machine.git, arguments=[GIT_DIFF, GIT_NAME_ONLY_OPTION, world.trunk_tip, proposed]).splitlines()
    assert changed == [SETTINGS_PATH.as_posix()], f"{branch}'s commit changes {changed}, not {SETTINGS_PATH} alone"
    proposed_mode = _mode_at(machine=machine, revision=proposed)
    assert proposed_mode == MODE_AUTO, f"{branch}'s {SETTINGS_PATH} holds {MEMBER_MODE} {proposed_mode!r}"
    trunk_ref = HEADS_PREFIX + project.default_branch
    tip = _remote_tip(project=project, ref=trunk_ref)
    assert tip == world.trunk_tip, f"`{STEP_MODE} {MODE_AUTO}` moved the trunk from {world.trunk_tip} to {tip}"
    trunk_mode = _mode_at(machine=machine, revision=_fetched(machine=machine, ref=trunk_ref))
    assert trunk_mode == MODE_ASK, f"the trunk's {SETTINGS_PATH} holds {MEMBER_MODE} {trunk_mode!r}, not {MODE_ASK}"
    worktrees = _worktrees(machine=machine)
    assert worktrees == [machine.clone.resolve()], f"{machine.name}'s worktrees are {worktrees}, not its clone alone"


# ---------------------------------------------------------------------------------------------------------------------
# The ten steps, in file order (#93 DL-018)
# ---------------------------------------------------------------------------------------------------------------------


def test_ask_mode_files_the_question(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    filer = ask_world.machine_a
    filed = _matched_step(machine=filer, arguments=[STEP_FILE], expected_exit=EXIT_DONE, pattern=FILED_CREATED_LINE)
    assert filed.group(TAG_GROUP) == MIDDLE_TAG, f"`{STEP_FILE}` created the issue of {filed.group(TAG_GROUP)}"
    number = int(filed.group(NUMBER_GROUP))
    listed = _the_open_update_issue(project=project)
    assert listed == number, f"`{STEP_FILE}` names issue #{number}, but the open update issue is #{listed}"
    issue = _issue(project=project, iid=number)
    labels = _labels(issue=issue)
    expected_labels = {LABEL_UPDATE, LABEL_AWAITING_APPROVAL}
    assert set(labels) == expected_labels, f"issue #{number} carries {labels}, not {sorted(expected_labels)}"
    description = _description(issue=issue)
    opening = tuple(description.splitlines()[: len(PROVENANCE_LINES)])
    assert opening == PROVENANCE_LINES, f"issue #{number}'s description opens {opening}, not {PROVENANCE_LINES}"
    _assert_question(number=number, description=description)
    _assert_result(machine=filer, expected=_in_progress(number=number, waiting=True))


def test_waiting_issue_is_not_taken(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    taker = ask_world.machine_a
    number = _the_open_update_issue(project=project)
    before = taker.result.read_bytes()
    _assert_step(
        machine=taker,
        arguments=_take_arguments(number=number, machine=taker),
        expected_exit=EXIT_WAITING,
        expected_line=WAITING_LINE.format(number=number, label=LABEL_AWAITING_APPROVAL),
    )
    _assert_exit(
        project=project, arguments=[ISSUE_GROUP, ACTION_CLAIM_CHECK, str(number)], expected=CLAIM_CHECK_UNCLAIMED
    )
    assert _remote_tip(project=project, ref=_update_ref()) is None, f"the refused `{STEP_TAKE}` left {_update_ref()}"
    assert taker.result.read_bytes() == before, f"the refused `{STEP_TAKE}` wrote {_result(machine=taker)}"


def test_approve_from_the_other_machine(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    approver = ask_world.machine_b
    # The bounded re-list awaits N in the open framework-update list, which `approve` without N reads.
    number = _the_open_update_issue(project=project)
    _assert_step(
        machine=approver,
        arguments=[STEP_APPROVE],
        expected_exit=EXIT_DONE,
        expected_line=APPROVED_LINE.format(number=number, tag=MIDDLE_TAG),
    )
    labels = _labels(issue=_issue(project=project, iid=number))
    assert labels == [LABEL_UPDATE], f"the approved issue #{number} carries {labels}, not {LABEL_UPDATE} alone"
    comment = APPROVE_COMMENT.format(tag=MIDDLE_TAG) + MARKER_SEPARATOR + COMMENT_MARKER
    bodies = [body.strip() for body in _note_bodies(project=project, iid=number)]
    assert comment in bodies, f"issue #{number} has no note {comment!r}: {bodies}"
    _assert_result(machine=approver, expected=_in_progress(number=number, waiting=False))


def test_approved_issue_becomes_a_pr(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    taker = ask_world.machine_a
    filer = ask_world.machine_b
    number = _the_open_update_issue(project=project)
    branch = _update_branch()
    _assert_step(
        machine=taker,
        arguments=_take_arguments(number=number, machine=taker),
        expected_exit=EXIT_DONE,
        expected_line=TAKEN_LINE.format(number=number, branch=branch, sha=ask_world.trunk_tip),
    )
    tip = _remote_tip(project=project, ref=_update_ref())
    assert tip == ask_world.trunk_tip, f"{branch} is at {tip}, not at the trunk's tip {ask_world.trunk_tip}"
    _assert_result(machine=taker, expected=_in_progress(number=number, waiting=False))

    pushed = _commit_on_update_branch(project=project, machine=taker)
    tip = _remote_tip(project=project, ref=_update_ref())
    assert tip == pushed, f"{branch} is at {tip}, not at the commit {pushed} {taker.name} pushed"
    title = UPDATE_MR_TITLE.format(tag=MIDDLE_TAG, run_id=project.run_id)
    iid = _open_merge_request(project=project, branch=branch, title=title)
    listed = [_iid(item=item) for item in _merge_requests(project=project, branch=branch, state=STATE_OPENED)]
    assert listed == [iid], f"the open merge requests of {branch} are {listed}, not !{iid} alone"

    filer.result.write_bytes(data=_record_bytes(record=_available(tag=NEWEST_TAG)))
    _assert_step(
        machine=filer,
        arguments=[STEP_FILE],
        expected_exit=EXIT_DONE,
        expected_line=FILED_LINE.format(tag=MIDDLE_TAG, number=number, how=HOW_WAITING_FOR_PR),
    )
    _assert_result(machine=filer, expected=_in_progress(number=number, waiting=False))
    title_now = _issue(project=project, iid=number).get(FIELD_TITLE)
    expected_title = UPDATE_TITLE.format(tag=MIDDLE_TAG)
    assert title_now == expected_title, f"issue #{number} is titled {title_now!r}, not {expected_title!r}"


def test_status_names_mode_hold_issue_and_record(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    reader = ask_world.machine_a
    number = _the_open_update_issue(project=project)
    before = reader.result.read_bytes()
    record = STATUS_RECORD.format(state=STATE_IN_PROGRESS, tag=MIDDLE_TAG, number=number)
    line = STATUS_LINE.format(
        mode=MODE_ASK,
        hold=STATUS_NONE,
        number=number,
        tag=MIDDLE_TAG,
        readiness=STATUS_READY,
        claim=STATUS_CLAIMED,
        record=record,
    )
    _assert_step(machine=reader, arguments=[STEP_STATUS], expected_exit=EXIT_DONE, expected_line=line)
    assert reader.result.read_bytes() == before, f"`{STEP_STATUS}` wrote {_result(machine=reader)}"


def test_mode_opens_a_settings_pr(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    mover = ask_world.machine_a
    before = mover.result.read_bytes()
    _assert_step(
        machine=mover,
        arguments=[STEP_MODE, MODE_ASK],
        expected_exit=EXIT_DONE,
        expected_line=MODE_ALREADY_LINE.format(mode=MODE_ASK),
    )
    opened = _matched_step(
        machine=mover, arguments=[STEP_MODE, MODE_AUTO], expected_exit=EXIT_DONE, pattern=SETTINGS_PR_LINE
    )
    iid = int(opened.group(NUMBER_GROUP))
    branch = opened.group(BRANCH_GROUP)
    try:
        _assert_settings_pr(project=project, world=ask_world, machine=mover, iid=iid, branch=branch)
        assert mover.result.read_bytes() == before, f"`{STEP_MODE}` wrote {_result(machine=mover)}"
    finally:
        _close_merge_request(project=project, iid=iid)
        _delete_branch(project=project, branch=branch)


def test_hold_and_release_on_the_update_issue(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    holder = ask_world.machine_b
    checker = ask_world.machine_a
    number = _the_open_update_issue(project=project)
    held = HOLD_LINE.format(number=number)
    _assert_step(machine=holder, arguments=[STEP_HOLD], expected_exit=EXIT_DONE, expected_line=held)
    labels = _labels(issue=_issue(project=project, iid=number))
    assert LABEL_HOLD in labels, f"`{STEP_HOLD}` left issue #{number} without {LABEL_HOLD}: {labels}"

    _await_listed(project=project, label=LABEL_HOLD, iid=number, listed=True)
    _assert_step(machine=checker, arguments=[STEP_HOLD_CHECK], expected_exit=EXIT_HELD, expected_line=held)
    _assert_step(machine=holder, arguments=[STEP_RELEASE], expected_exit=EXIT_DONE, expected_line=RELEASED_LINE)
    issue = _issue(project=project, iid=number)
    labels = _labels(issue=issue)
    kept = (issue.get(FIELD_STATE), LABEL_UPDATE in labels, LABEL_HOLD in labels)
    assert kept == (STATE_OPENED, True, False), (
        f"`{STEP_RELEASE}` left issue #{number} {issue.get(FIELD_STATE)} labelled {labels}: open, {LABEL_UPDATE} and "
        f"no {LABEL_HOLD} expected"
    )

    _await_listed(project=project, label=LABEL_HOLD, iid=number, listed=False)
    _assert_step(machine=checker, arguments=[STEP_HOLD_CHECK], expected_exit=EXIT_DONE, expected_line=NO_HOLD_LINE)


def test_failed_update_waits_for_the_operator(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    failer = ask_world.machine_a
    taker = ask_world.machine_b
    number = _the_open_update_issue(project=project)
    reason = FAIL_REASON.format(run_id=project.run_id)
    arguments = [STEP_FAIL, str(number), OPTION_RUN_ID, failer.run_id, OPTION_HOST, failer.host, OPTION_REASON, reason]
    _assert_step(
        machine=failer, arguments=arguments, expected_exit=EXIT_DONE, expected_line=FAILED_LINE.format(number=number)
    )
    issue = _issue(project=project, iid=number)
    labels = _labels(issue=issue)
    marked = (issue.get(FIELD_STATE), LABEL_NEEDS_OPERATOR in labels)
    assert marked == (STATE_OPENED, True), (
        f"`{STEP_FAIL}` left issue #{number} {issue.get(FIELD_STATE)} labelled {labels}, not open with "
        f"{LABEL_NEEDS_OPERATOR}"
    )
    _assert_fail_comment(bodies=_note_bodies(project=project, iid=number), number=number, reason=reason)
    _assert_exit(
        project=project, arguments=[ISSUE_GROUP, ACTION_CLAIM_CHECK, str(number)], expected=CLAIM_CHECK_UNCLAIMED
    )
    assert _remote_tip(project=project, ref=_update_ref()) is not None, f"`{STEP_FAIL}` removed {_update_ref()}"

    before = taker.result.read_bytes()
    _assert_step(
        machine=taker,
        arguments=_take_arguments(number=number, machine=taker),
        expected_exit=EXIT_WAITING,
        expected_line=WAITING_LINE.format(number=number, label=LABEL_NEEDS_OPERATOR),
    )
    assert taker.result.read_bytes() == before, f"the refused `{STEP_TAKE}` wrote {_result(machine=taker)}"


def test_skip_closes_pr_branch_and_issue(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    skipper = ask_world.machine_b
    number = _the_open_update_issue(project=project)
    branch = _update_branch()
    _assert_step(
        machine=skipper,
        arguments=[STEP_SKIP, str(number)],
        expected_exit=EXIT_DONE,
        expected_line=SKIPPED_LINE.format(number=number, tag=MIDDLE_TAG),
    )
    requests = _merge_requests(project=project, branch=branch, state=STATE_ALL)
    states = [(_iid(item=item), item.get(FIELD_STATE)) for item in requests]
    assert len(states) == 1 and states[0][1] == STATE_CLOSED, (
        f"the merge requests of {branch} are {states}, not step 4's one, {STATE_CLOSED}"
    )
    assert _remote_tip(project=project, ref=_update_ref()) is None, f"`{STEP_SKIP}` left {_update_ref()}"
    issue = _issue(project=project, iid=number)
    assert issue.get(FIELD_STATE) == STATE_CLOSED, f"`{STEP_SKIP}` left issue #{number} {issue.get(FIELD_STATE)}"
    comment = SKIP_COMMENT.format(tag=MIDDLE_TAG) + MARKER_SEPARATOR + COMMENT_MARKER
    bodies = [body.strip() for body in _note_bodies(project=project, iid=number)]
    assert comment in bodies, f"issue #{number} has no note {comment!r}: {bodies}"
    _assert_result(machine=skipper, expected=_held(reason=REASON_SKIPPED))


def test_hold_without_update_issue(ephemeral_project: Any, ask_world: AskWorld) -> None:
    project = ephemeral_project
    holder = ask_world.machine_a
    checker = ask_world.machine_b
    _await_no_open_update_issue(project=project)
    held = _matched_step(machine=holder, arguments=[STEP_HOLD], expected_exit=EXIT_DONE, pattern=HOLD_LINE_PATTERN)
    hold = int(held.group(NUMBER_GROUP))
    try:
        issue = _issue(project=project, iid=hold)
        read = (issue.get(FIELD_TITLE), issue.get(FIELD_STATE), _labels(issue=issue))
        assert read == (HOLD_ISSUE_TITLE, STATE_OPENED, [LABEL_HOLD]), (
            f"the hold issue #{hold} reads {read}, not an open {HOLD_ISSUE_TITLE!r} labelled {LABEL_HOLD} alone"
        )
        description = _description(issue=issue)
        opening = tuple(description.splitlines()[: len(HOLD_PROVENANCE_LINES)])
        assert opening == HOLD_PROVENANCE_LINES, f"the hold issue #{hold} opens {opening}, not {HOLD_PROVENANCE_LINES}"

        _await_listed(project=project, label=LABEL_HOLD, iid=hold, listed=True)
        line = HOLD_LINE.format(number=hold)
        _assert_step(machine=checker, arguments=[STEP_HOLD_CHECK], expected_exit=EXIT_HELD, expected_line=line)
        _assert_step(machine=checker, arguments=[STEP_RELEASE], expected_exit=EXIT_DONE, expected_line=RELEASED_LINE)
        state = _issue(project=project, iid=hold).get(FIELD_STATE)
        assert state == STATE_CLOSED, f"`{STEP_RELEASE}` left the hold issue #{hold} {state}"

        _await_listed(project=project, label=LABEL_HOLD, iid=hold, listed=False)
        _assert_step(machine=holder, arguments=[STEP_HOLD_CHECK], expected_exit=EXIT_DONE, expected_line=NO_HOLD_LINE)
    finally:
        _close_issue_if_open(project=project, iid=hold)
