"""framework_update_issue.py - the update steps of one clone: one update issue and one holder per release (#93),
and the operator's verbs and the update run's failure verb that answer and steer it (#95).

Installed from ``src/payload/scripts/framework_update_issue.py`` to ``scripts/framework_update_issue.py``, beside
``framework_update_check.py``, ``framework_settings.py``, ``suite_semaphore.py`` and the project's git wrapper; it
imports the first three from its own directory, as the check imports its siblings. Standard library only, Python
3.9+. Importing it puts its own directory on ``sys.path`` and configures no logging. It reaches the forge only through
the wrapper beside it, run as a child process, and the remotes only through git; it never reads a credential.

USAGE (from the project root)
  python scripts/framework_update_issue.py file
      after the check exits 10 ("available <tag>"): finds the release's open update issue, retargets an older one,
      skips a tag whose update issue was closed, or creates "Framework update to <tag>" and closes this run's own
      duplicate; records the issue in the check's result file
  python scripts/framework_update_issue.py take <N> --run-id <run id> [--host <host>]
      claims the open update issue N and pushes the trunk's tip to framework-update-<tag> with a lease that demands
      the branch be absent, or takes a dead holder's branch over with a lease on the tip it read
  python scripts/framework_update_issue.py hold-check
      before the merge of an update: whether an open issue carries framework-update-hold
  python scripts/framework_update_issue.py labels
      creates the four labels where the forge lacks them; setup runs it once a real token is pasted
  python scripts/framework_update_issue.py status
      the operator's view: update.mode at the trunk, the holds, the lowest open update issue and this clone's record
  python scripts/framework_update_issue.py approve [N]
      the operator approves N, else the lowest open update issue that waits for the operator: it becomes ordinary
      backlog
  python scripts/framework_update_issue.py skip [N]
      the operator skips N, else the lowest open update issue: its release is not applied
  python scripts/framework_update_issue.py hold
      holds every framework update on every machine until release ends it
  python scripts/framework_update_issue.py release
      ends every hold on every machine
  python scripts/framework_update_issue.py mode auto|ask|off
      opens a settings PR that sets update.mode in config/framework.json; it takes effect when the PR merges
  python scripts/framework_update_issue.py fail <N> --run-id <run id> [--host <host>] --reason <text>
      the update run could not finish N: N waits for the operator, the run's claim is released

EXIT STATUS
  0   EXIT_DONE            file: the update issue recorded, or no available record; take: taken; hold-check: no
                           hold; labels: the four labels exist; status: the line printed; approve: approved, or
                           nothing was waiting; skip: skipped; hold: a hold is on; release: released, or no hold;
                           mode: a settings PR opened, or the mode already set; fail: marked, the claim released
  1   EXIT_ERROR           a wrapper call, a git command, the settings or the record write failed; the details on
                           standard error, nothing on standard output
  2   EXIT_USAGE           usage (argparse's own exit)
  11  EXIT_HELD            file: the tag is skipped, or the trunk's installer lock holds it (rolled back); take,
                           hold-check: an open issue carries framework-update-hold
  12  EXIT_BUSY            file, take, approve, skip: another update step of this clone holds the lock file; nothing
                           done
  13  EXIT_OFF             file, take, hold-check: update.mode at the trunk is off: no forge call, no record
  14  EXIT_NOT_CONFIGURED  no wrapper beside the script, or update.source_url empty when file needs it
  15  EXIT_LANDED          file: the trunk already carries the tag; no forge call, no record
  16  EXIT_NOT_TAKEN       take: a live claim, a refused claim, a refused or failed push (the claim released), not
                           an open update issue, or a lower-numbered open update issue of its tag
  17  EXIT_WAITING         take: the issue carries framework-update-awaiting-approval or
                           framework-update-needs-operator
  18  EXIT_NO_UPDATE_ISSUE approve, skip, fail: N is not an open update issue, or none qualifies without N; nothing
                           written
  The statuses from eleven to fourteen mean what the check's statuses of those numbers mean.

OUTPUT: one line on standard output; an error and a usage error print nothing there, their details go to standard
error.
  file        nothing to file | in-progress <tag>: issue #<N> (found|created|reconciled|retargeted|waiting for its PR)
              | held <tag>: skipped | held <tag>: rolled-back | landed <tag> on the trunk
  take        taken #<N>: framework-update-<tag> at <sha> | taken over #<N>: framework-update-<tag> at <sha>
              | not taken #<N>: <reason> | waiting #<N>: framework-update-awaiting-approval
              | waiting #<N>: framework-update-needs-operator | held <tag>: hold
  hold-check  no hold | held: issue #<H> carries framework-update-hold
  labels      labels present
  status      mode <mode> at the trunk; hold <none | #<H>, ...>; update issue <none | #<N> <tag> <waiting for
              approval | needs the operator | waiting for approval and needs the operator | ready>, <claimed
              | unclaimed>>; record <none | <state> <tag>[ #<issue>][ waiting]>
  approve     approved #<N>: <tag> is ordinary backlog | approved #<N>: nothing was waiting
              | no update issue: none waits for the operator
  skip        skipped #<N>: <tag> will not be applied | no update issue: none is open
  hold        held: issue #<H> carries framework-update-hold
  release     released: no open issue carries framework-update-hold | no hold
  mode        settings PR #<P>: update.mode <mode> on <branch>; it takes effect when it merges
              | update.mode is already <mode> at the trunk; nothing to change
  fail        needs the operator #<N>: framework-update-needs-operator, the claim released
  approve, skip and fail with N
              no update issue: #<N> is not an open update issue
  file, take, approve and skip
              busy: another update step of this clone is running
  file, take and hold-check
              off: update.mode is off at the trunk; nothing done
  every step  not configured: <what is missing>

THE STEPS
  The trunk is refs/remotes/<delivery.remote>/<delivery.trunk> after the step's own git fetch; update.mode and
  update.source_url are read there (framework_settings --trunk), delivery.* from the working tree. The trunk's
  installed tag is the greater release tag of its .claude/FRAMEWORK_COMMIT and .kiro/FRAMEWORK_COMMIT. The trunk's
  holds are the release tags in the held_releases list of its installer lock, config/framework-lock.json (#171); a
  lock absent at the trunk, or one without that list, holds none. An update issue is an issue labelled
  framework-update whose title is exactly "Framework update to <tag>", <tag> a release tag.
  file: unless the result file holds an available record, nothing to file. Landed when the trunk's installed tag is
  the record's tag or newer. Else, when the trunk's holds hold the record's tag, held rolled-back, with no forge call
  and no wrapper resolved. Else the lowest-numbered open update issue of the tag or newer is recorded (found); else
  the lowest-numbered open update issue of an older tag is recorded with its own tag while an update PR of its
  branch is open (waiting for its PR), and otherwise retitled to the tag with a new body (retargeted; in ask mode
  framework-update-awaiting-approval is added first); else a closed update issue of the tag records held skipped;
  else the labels are created and the issue is created, labelled framework-update (and the waiting label in ask
  mode), and the open update issues of the tag are listed again, every 3 seconds until a list shows this run's own
  issue or 60 seconds pass (then the own issue is read, and the step fails naming its state and labels): the lowest
  number is recorded, and this run's own issue, when it is not the lowest, is commented "Duplicate of #<lowest>" and
  closed. No other issue is ever closed by file.
  The body opens with the lines Origin: framework-release, Subject: process and Filing-rationale: HUMAN-REQUEST, then
  holds "## Question" when the issue carries the waiting label after the write, else "## Ask", then the heading
  "## Releases crossed". Under it stands first the paragraph "The contract line of <tag>, computed from git: " and
  the target's contract line in an inline code span: "Contract: unchanged since <previous>" when the text of
  src/hooks/CONTRACT_VERSION, outer whitespace removed and an absent file read as empty, is the same at the target's
  tag and at <previous>, the greatest release tag the listing holds below the target, else "Contract: changed since
  <previous>" ("Contract: changed since no release tag" with none below), whatever the target's message says; then
  the tag message of every release crossed since the trunk's installed tag, each in a fenced code block longer than
  its longest run of backticks. Both are read from update.source_url over credential-free git alone: one listing,
  then one depth-one fetch of the crossed tags and <previous> into a temporary bare repository, removed afterwards.
  The question names the tag, its branch, the first line of the tag's message in an inline code span longer than
  that line's longest run of backticks ("(no notes)" for none) and the trunk's installed tag, then the three answers
  approve, skip and mode auto; no line of it opens with "/".
  take: N must be an open update issue without the waiting label, then without framework-update-needs-operator, and
  with no lower-numbered open update issue of its tag, with no live claim (claim-check exit 3). The branch
  framework-update-<tag> is read with git ls-remote; the open issues labelled framework-update-hold are listed
  immediately before the claim (any: held hold). After the claim, an absent branch is pushed the trunk's tip with
  --force-with-lease=refs/heads/framework-update-<tag>: (must not exist); a present one, a dead holder's, is pushed
  the trunk's tip when the tip read is its ancestor and the tip read otherwise, with
  --force-with-lease=refs/heads/framework-update-<tag>:<tip read>. A refused or failed push releases the claim with
  the same --run-id and --host. An accepted push keeps the claim and the branch.
  The verbs of #95 act in every mode. status and mode read update.mode at the trunk after their own fetch; approve,
  skip, hold, release and fail read delivery.* from the working tree alone. No step reads an issue comment.
  status: the open issues labelled framework-update-hold, in ascending order; the lowest open update issue, its
  waiting and needs-operator labels and its claim check; this clone's record. Nothing is written.
  approve: N, else the lowest open update issue carrying the waiting or the needs-operator label. The approval is
  commented on it, then each of those two labels it carries is removed, one per call, so a failure leaves a label
  for approve run again; with neither label, no forge write. Then the record.
  skip: N, else the lowest open update issue. Every open update PR of framework-update-<tag> is closed, the branch is
  read with git ls-remote --exit-code and deleted when the remote has it, the skip is commented and N closed; then
  the record. Once N is closed, file reads its tag as skipped on every machine, and skip N exits 18.
  hold: an open issue labelled framework-update-hold already holds: its number, nothing written. Else the labels are
  created and the lowest open update issue is labelled framework-update-hold, or, with none open, the hold issue
  "Framework updates held" is created, labelled framework-update-hold alone, opening with Origin: human-request,
  Subject: process and Filing-rationale: HUMAN-REQUEST.
  release: every open issue labelled framework-update-hold that is titled exactly "Framework updates held" is
  closed; every other loses that label alone.
  mode: with update.mode at the trunk already <mode>, nothing is done. Else the trunk's tip is checked out in a
  detached worktree in a temporary directory, framework_settings.set_value sets update.mode there, and
  config/framework.json alone is committed and pushed, the project's git hooks run (never --no-verify, each bounded
  by HOOKED_GIT_TIMEOUT_SECONDS), to settings-update-mode-<mode>-<UTC stamp> with
  --force-with-lease=refs/heads/<branch>: (must not exist); its PR against delivery.trunk is opened. The worktree is
  removed, its directory deleted and the worktrees pruned in every case. mode never merges and never writes the
  trunk.
  fail: N must be an open update issue. The labels are created, framework-update-needs-operator is added, the reason
  is commented in a fenced code block longer than its longest run of backticks, then the claim is released with
  the given --run-id and --host. N stays open and its branch stays.
  hold-check, labels, status, hold, release, mode and fail take no lock and write no record.

RECORDS: the check's result file, framework-update.json in the clone's shared git directory, replaced atomically
(framework_settings.write_atomically) while the step holds the check's lock file, framework-update.lock, which file,
take, approve and skip take in one non-blocking attempt for their whole run:
  found, created, reconciled, retargeted, waiting for its PR, taken, approve
                    {"state": "in-progress", "tag", "issue", "waiting_for_approval"}; the tag is the recorded
                    issue's own; waiting_for_approval is whether it carries the waiting label (false after take and
                    after approve)
  skipped by file, skip
                    {"state": "held", "tag", "reason": "skipped"}
  rolled back by file
                    {"state": "held", "tag", "reason": "rolled-back"}; the trunk's installer lock holds the tag
  hold at take      {"state": "held", "tag", "reason": "hold"}
  landed, off, busy, not taken, waiting at take, no update issue, an error, and every run of status, hold, release,
  mode and fail: no write

LABELS: framework-update marks the update issue; framework-update-hold, on any open issue, holds every update on every
machine; framework-update-awaiting-approval marks an update issue that waits for the operator's approval (ask mode);
framework-update-needs-operator marks an update issue the update run could not finish (fail), which take refuses
until approve removes it. The labels step creates all four.

THE FORGE: the wrapper beside this script that delivery.host names (github_wrapper.py or gitlab_wrapper.py), else the
first of gitlab_wrapper.py and github_wrapper.py that exists, run as [python, -X sff_test_marker when this interpreter
holds it, <wrapper>, ...] from the project root. Labels change only through label-add and label-remove, one label per
call, never a whole-set write; no push is ever forced. The issues closed: this run's own duplicate (file), the
skipped update issue (skip) and the hold issues (release). The PRs closed: the open update PRs of the skipped tag's
branch (skip: call pulls/update, call ai-coding#update-a-merge-request). The one branch deleted: framework-update-<tag>
of the skipped tag (skip: delete-remote-branch, delete-branch). The one PR opened: the settings PR (mode: create-pr,
mr create).
"""

from __future__ import annotations

import abc
import argparse
import contextlib
import datetime
import json
import logging
import os
import re
import subprocess  # nosec B404  # git and the wrapper beside this script, each with a fixed argv, never a shell
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import (
    IO,
    Callable,
    ClassVar,
    ContextManager,
    Dict,
    FrozenSet,
    Iterable,
    Iterator,
    List,
    Optional,
    Sequence,
    Tuple,
)

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/framework_update_issue.py`, the interpreter already put this directory first; loaded by
    # path, it did not. Either way the check, the settings accessor and the lock primitive beside the script import.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings
import framework_update_check
import suite_semaphore

LOGGER_NAME = "framework_update_issue"
PROGRAM = "framework_update_issue.py"
logger = logging.getLogger(name=LOGGER_NAME)
SCRIPT_DIRECTORY = Path(__file__).resolve().parent

# --- Exit statuses (design D2; #95 design D1) -----------------------------------------------------------------------
EXIT_DONE = 0
EXIT_ERROR = 1
EXIT_USAGE = 2  # argparse's own exit
EXIT_HELD = 11
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_LANDED = 15
EXIT_NOT_TAKEN = 16
EXIT_WAITING = 17
EXIT_NO_UPDATE_ISSUE = 18

# --- The command line -----------------------------------------------------------------------------------------------
CMD_FILE = "file"
CMD_TAKE = "take"
CMD_HOLD_CHECK = "hold-check"
CMD_LABELS = "labels"
# Issue #95 design D1: the operator's verbs and the update run's failure verb.
CMD_STATUS = "status"
CMD_APPROVE = "approve"
CMD_SKIP = "skip"
CMD_HOLD = "hold"
CMD_RELEASE = "release"
CMD_MODE = "mode"
CMD_FAIL = "fail"
OPTION_RUN_ID = "--run-id"
OPTION_HOST = "--host"
OPTION_REASON = "--reason"
ARGUMENT_COMMAND = "command"
ARGUMENT_NUMBER = "number"
ARGUMENT_MODE = "mode"
COMMAND_METAVAR = "STEP"
NUMBER_METAVAR = "N"
NUMBER_OPTIONAL = "?"

# --- The labels (design D8; #95 DL-003) -----------------------------------------------------------------------------
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_AWAITING_APPROVAL = "framework-update-awaiting-approval"
LABEL_NEEDS_OPERATOR = "framework-update-needs-operator"
#: #95 design D4 step 3: the labels an update issue waits for the operator by, in the order `approve` removes them.
OPERATOR_LABELS: Tuple[str, ...] = (LABEL_AWAITING_APPROVAL, LABEL_NEEDS_OPERATOR)


@dataclass(frozen=True)
class LabelSpec:
    """One label the steps use: its name, its colour (six hexadecimal digits, no leading '#') and its description."""

    name: str
    color: str
    description: str


LABELS: Tuple[LabelSpec, ...] = (
    LabelSpec(name=LABEL_UPDATE, color="1d76db", description="The update issue of a framework release."),
    LabelSpec(name=LABEL_HOLD, color="b60205", description="On any open issue: holds every framework update."),
    LabelSpec(
        name=LABEL_AWAITING_APPROVAL,
        color="fbca04",
        description="A framework update issue that waits for the operator's approval.",
    ),
    LabelSpec(
        name=LABEL_NEEDS_OPERATOR,
        color="d93f0b",
        description="A framework update that could not be finished; it waits for the operator.",
    ),
)

# --- Titles, branches, issue states ---------------------------------------------------------------------------------
TITLE_FORMAT = "Framework update to {tag}"
TITLE_RE = re.compile(pattern=r"^Framework update to (?P<tag>\S+)$")
TITLE_TAG_GROUP = "tag"
BRANCH_FORMAT = "framework-update-{tag}"
HEADS_PREFIX = "refs/heads/"
ISSUE_OPEN = "open"
ISSUE_CLOSED = "closed"
GITLAB_OPENED = "opened"

# --- The records (design D3): the check's own names ------------------------------------------------------------------
RESULT_FILENAME = framework_update_check.RESULT_FILENAME
LOCK_FILENAME = framework_update_check.LOCK_FILENAME
FIELD_STATE = framework_update_check.FIELD_STATE
FIELD_TAG = framework_update_check.FIELD_TAG
FIELD_REASON = framework_update_check.FIELD_REASON
FIELD_ISSUE = framework_update_check.FIELD_ISSUE
FIELD_WAITING = framework_update_check.FIELD_WAITING
STATE_AVAILABLE = framework_update_check.STATE_AVAILABLE
STATE_HELD = framework_update_check.STATE_HELD
STATE_IN_PROGRESS = framework_update_check.STATE_IN_PROGRESS
REASON_SKIPPED = framework_update_check.REASON_SKIPPED
REASON_HOLD = framework_update_check.REASON_HOLD
#: Issue #171 design D3: the reason of a release the trunk's installer lock holds, the check's own constant.
REASON_ROLLED_BACK = framework_update_check.REASON_ROLLED_BACK
MARKER_PATHS = framework_update_check.MARKER_PATHS
#: Issue #171 design D2: the installer lock, relative to the root, whose `held_releases` the trunk's holds are read
#: from (`framework_update_check.lock_holds`).
INSTALLER_LOCK_RELATIVE = framework_update_check.LOCK_RELATIVE
NO_RELEASE_TAG = framework_update_check.NO_RELEASE_TAG

# --- The lines (design D2) ------------------------------------------------------------------------------------------
LINE_NOTHING = "nothing to file"
LINE_IN_PROGRESS = "in-progress {tag}: issue #{number} ({how})"
HOW_FOUND = "found"
HOW_CREATED = "created"
HOW_RECONCILED = "reconciled"
HOW_RETARGETED = "retargeted"
HOW_WAITING_PR = "waiting for its PR"
LINE_HELD = "held {tag}: {reason}"
LINE_LANDED = "landed {tag} on the trunk"
LINE_TAKEN = "taken #{number}: {branch} at {sha}"
LINE_TAKEN_OVER = "taken over #{number}: {branch} at {sha}"
LINE_NOT_TAKEN = "not taken #{number}: {reason}"
LINE_WAITING = f"waiting #{{number}}: {LABEL_AWAITING_APPROVAL}"
LINE_NO_HOLD = "no hold"
LINE_HOLD_CHECK_HELD = f"held: issue #{{number}} carries {LABEL_HOLD}"
LINE_LABELS = "labels present"
LINE_BUSY = "busy: another update step of this clone is running"
LINE_OFF = "off: update.mode is off at the trunk; nothing done"
LINE_NOT_CONFIGURED = "not configured: {missing}"
REASON_NOT_UPDATE_ISSUE = "not an open update issue"
REASON_LOWER = "issue #{lower} is a lower-numbered open update issue of {tag}"
REASON_LIVE_CLAIM = "it has a live claim"
REASON_CLAIM_REFUSED = "the claim was refused"
REASON_PUSH_REFUSED = "the push of {branch} was refused or failed; the claim is released"

# --- The lines of issue #95 (its design D1) -------------------------------------------------------------------------
LINE_WAITING_OPERATOR = f"waiting #{{number}}: {LABEL_NEEDS_OPERATOR}"
LINE_APPROVED = "approved #{number}: {tag} is ordinary backlog"
LINE_NOTHING_WAITING = "approved #{number}: nothing was waiting"
LINE_SKIPPED = "skipped #{number}: {tag} will not be applied"
LINE_NEEDS_OPERATOR = f"needs the operator #{{number}}: {LABEL_NEEDS_OPERATOR}, the claim released"
LINE_RELEASED = f"released: no open issue carries {LABEL_HOLD}"
LINE_MODE_PR = "settings PR #{number}: update.mode {mode} on {branch}; it takes effect when it merges"
LINE_MODE_ALREADY = "update.mode is already {mode} at the trunk; nothing to change"
LINE_NO_UPDATE_ISSUE = "no update issue: {what}"
WHAT_NOT_UPDATE_ISSUE = "#{number} is not an open update issue"
WHAT_NONE_WAITING = "none waits for the operator"
WHAT_NONE_OPEN = "none is open"
LINE_STATUS = "mode {mode} at the trunk; hold {holds}; update issue {issue}; record {record}"
STATUS_NONE = "none"
STATUS_JOINER = ", "
STATUS_HOLD = "#{number}"
STATUS_ISSUE = "#{number} {tag} {labels}, {claim}"
STATUS_WAITING = "waiting for approval"
STATUS_NEEDS_OPERATOR = "needs the operator"
#: AC-3.7: an update issue carrying both labels names both.
STATUS_LABEL_JOINER = " and "
STATUS_READY = "ready"
STATUS_CLAIMED = "claimed"
STATUS_UNCLAIMED = "unclaimed"
STATUS_OF_LABEL: Dict[str, str] = {
    LABEL_AWAITING_APPROVAL: STATUS_WAITING,
    LABEL_NEEDS_OPERATOR: STATUS_NEEDS_OPERATOR,
}
STATUS_RECORD = "{state} {tag}"
STATUS_RECORD_ISSUE = " #{issue}"
STATUS_RECORD_WAITING = " waiting"

# --- The wrappers (design D2) ---------------------------------------------------------------------------------------
GITHUB_WRAPPER = "github_wrapper.py"
GITLAB_WRAPPER = "gitlab_wrapper.py"
#: The wrappers in the order tried when `delivery.host` names none (`hooklib.project_wrapper`).
WRAPPER_ORDER: Tuple[str, ...] = (GITLAB_WRAPPER, GITHUB_WRAPPER)
HOST_GITHUB = "github"
HOST_GITLAB = "gitlab"
HOST_WRAPPERS: Dict[str, str] = {HOST_GITHUB: GITHUB_WRAPPER, HOST_GITLAB: GITLAB_WRAPPER}
MISSING_WRAPPER = f"no {GITLAB_WRAPPER} or {GITHUB_WRAPPER} beside {PROGRAM}"
MISSING_SOURCE_URL = f"{framework_settings.KEY_UPDATE_SOURCE_URL} is empty"
#: The interpreter option that marks a forge suite's run; forwarded to every wrapper this script starts (DL-020).
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
#: The bound on one wrapper call: a list reads every page, a claim makes several requests.
WRAPPER_TIMEOUT_SECONDS = 300
#: `claim-check`'s exits: 0 claimed (or not open), 3 open and unclaimed (`github_api/commands/claim.py`).
CLAIM_CHECK_LIVE = 0
CLAIM_CHECK_FREE = 3
CLAIM_CHECK_EXITS: FrozenSet[int] = frozenset({CLAIM_CHECK_LIVE, CLAIM_CHECK_FREE})
WRAPPER_SUCCESS: FrozenSet[int] = frozenset({0})
# The wrappers' verbs and options (the D2 operation table).
VERB_ISSUE = "issue"
VERB_LIST = "list"
VERB_SHOW = "show"
VERB_CREATE = "create"
VERB_COMMENT = "comment"
VERB_CLOSE = "close"
VERB_LABEL = "label"
VERB_LABEL_ADD = "label-add"
VERB_CLAIM_CHECK = "claim-check"
VERB_START = "start"
VERB_RELEASE = "release"
VERB_MR = "mr"
VERB_CALL = "call"
VERB_GET_ISSUE = "get-issue"
VERB_CREATE_ISSUE = "create-issue"
VERB_COMMENT_ISSUE = "comment-issue"
VERB_UPDATE_ISSUE = "update-issue"
VERB_LIST_PRS = "list-prs"
VERB_START_ISSUE = "start-issue"
VERB_RELEASE_ISSUE = "release-issue"
# Issue #95 design D2: one label removed, a PR created, a PR closed, a branch deleted.
VERB_LABEL_REMOVE = "label-remove"
VERB_CREATE_PR = "create-pr"
VERB_DELETE_REMOTE_BRANCH = "delete-remote-branch"
VERB_DELETE_BRANCH = "delete-branch"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_LABEL = "--label"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_BODY_FILE = "--body-file"
OPTION_DESCRIPTION = "--description"
OPTION_HEAD = "--head"
OPTION_BASE = "--base"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPERATION_UPDATE_AN_ISSUE = "plan#update-an-issue"
#: #95 design D2: GitHub's "Update a pull request" and GitLab's "Update a merge request", outside both wrappers'
#: gated and destructive sets (`commands/call.py`).
OPERATION_PULLS_UPDATE = "pulls/update"
OPERATION_UPDATE_A_MERGE_REQUEST = "ai-coding#update-a-merge-request"
PARAM_ISSUE_IID = "issue_iid"
PARAM_TITLE = "title"
PARAM_DESCRIPTION = "description"
PARAM_PULL_NUMBER = "pull_number"
PARAM_MERGE_REQUEST_IID = "merge_request_iid"
PARAM_STATE = "state"
PARAM_STATE_EVENT = "state_event"
#: GitLab's `state_event` of a close ("one of: `close`, `reopen`").
STATE_EVENT_CLOSE = "close"
ASSIGNMENT_FORMAT = "{name}={value}"
LABEL_SEPARATOR = ","
GITLAB_COLOR_PREFIX = "#"
OPTION_PREFIX = "-"
#: A `delivery.remote` or `delivery.trunk` starting with one of these is an option or a forced refspec to git.
NAME_FORBIDDEN_FIRST: Tuple[str, ...] = (OPTION_PREFIX, "+")
BODY_DIRECTORY_PREFIX = "framework-update-body-"
BODY_FILENAME = "body.md"
# The JSON members of the wrappers' answers.
MEMBER_NUMBER = "number"
MEMBER_IID = "iid"
MEMBER_TITLE = "title"
MEMBER_STATE = "state"
MEMBER_LABELS = "labels"
MEMBER_NAME = "name"

# --- The body (design D5) -------------------------------------------------------------------------------------------
BODY_ORIGIN = "Origin: framework-release"
BODY_SUBJECT = "Subject: process"
BODY_RATIONALE = "Filing-rationale: HUMAN-REQUEST — update.mode {mode} files one issue per framework release"
BODY_ASK_HEADING = "## Ask"
BODY_ASK = "Apply framework release {tag} to this project, on the branch {branch}. The trunk has {installed}."
BODY_RELEASES_HEADING = "## Releases crossed"
BODY_RELEASE_HEADING = "### {tag}"
#: Issue #173 design D10: the paragraph under `## Releases crossed`, the target's contract line in a code span.
BODY_CONTRACT = "The contract line of {tag}, computed from git: {span}"
FENCE_CHARACTER = "`"
MINIMUM_FENCE = 3
BACKTICK_RUN_RE = re.compile(pattern=r"`+")
DUPLICATE_COMMENT = "Duplicate of #{number}"

# --- The question (#95 design D3) -----------------------------------------------------------------------------------
BODY_QUESTION_HEADING = "## Question"
BODY_QUESTION = (
    "Apply framework release {tag} to this project, on the branch {branch}? Its notes open with {span}; the trunk "
    "has {installed}."
)
BODY_ANSWERS: Tuple[str, ...] = (
    "- `/framework-update approve` (Recommended): the next free worker applies it and opens its PR.",
    "- `/framework-update skip`: this release is not applied; a newer release opens a new update issue.",
    "- `/framework-update mode auto`: approve it, and apply every later release without asking (a settings PR).",
)
#: The span of a tag message with no first line.
NO_NOTES = "(no notes)"
#: CommonMark 0.31.2 section 6.1: one space inside each end of a code span is removed when both ends hold one.
SPAN_PADDING = " "

# --- The reconcile (design D4 step 8, DL-024) -----------------------------------------------------------------------
#: GitHub's list of an issue's label left a just-created issue out (CI run 51536975747): the reconcile lists again
#: this long after a list without this run's own issue, until this long after its first list.
RECONCILE_PAUSE_SECONDS = 3.0
RECONCILE_DEADLINE_SECONDS = 60.0
LOG_LISTING_AGAIN = "issue #%s is not in the list of the open issues labelled %s yet; listing again"
UNLISTED_ISSUE = (
    "issue #{number}, created by this run, is not in the list of the open issues labelled {label} {seconds:g} "
    "seconds after the first list; it reads {state}, labelled {labels}"
)
NO_LABELS = "none"
LABEL_JOINER = ", "

# --- Git (design D2, D4 to D6) ---------------------------------------------------------------------------------------
GIT_PROGRAM = framework_update_check.GIT_PROGRAM
TEXT_ENCODING = framework_update_check.TEXT_ENCODING
DECODE_ERRORS = framework_update_check.DECODE_ERRORS
LINE_END = framework_update_check.LINE_END
TAGS_PREFIX = framework_update_check.TAGS_PREFIX
LS_REMOTE = "ls-remote"
LISTING_OPTIONS = framework_update_check.LISTING_OPTIONS
#: The listing of the check without its leading program name (`GitRunner` adds it).
LISTING_ARGUMENTS: Tuple[str, ...] = LISTING_OPTIONS[1:]
#: The `-c` options of the check's listing: no credential helper and no askpass (design D5).
CREDENTIAL_FREE_OPTIONS: Tuple[str, ...] = LISTING_OPTIONS[1 : LISTING_OPTIONS.index(LS_REMOTE)]
FETCH = "fetch"
NO_AUTO_GC = "--no-auto-gc"
DEPTH_ONE = "--depth=1"
NO_TAGS = "--no-tags"
INIT = "init"
QUIET = "--quiet"
BARE = "--bare"
GIT_DIR_OPTION = "--git-dir={path}"
FOR_EACH_REF = "for-each-ref"
#: Each tag as NUL, its ref name, NUL and its message (`%00` is NUL in a for-each-ref format).
NOTES_FORMAT = "--format=%00%(refname)%00%(contents)"
TAGS_REFS = "refs/tags"
TAG_REFSPEC = "refs/tags/{tag}:refs/tags/{tag}"
NUL = "\0"
REV_PARSE = "rev-parse"
VERIFY = "--verify"
COMMIT_PEEL = "{ref}^{{commit}}"
LS_TREE = "ls-tree"
NUL_TERMINATED = "-z"
NAME_ONLY = "--name-only"
END_OF_OPTIONS = "--"
SHOW = "show"
BLOB_NAME = "{ref}:{path}"
EXIT_CODE_OPTION = "--exit-code"
#: `git ls-remote --exit-code`: "Exit with status "2" when no matching refs are found" (git-scm.com/docs/git-ls-remote).
LS_REMOTE_NOT_FOUND = 2
MERGE_BASE = "merge-base"
IS_ANCESTOR = "--is-ancestor"
#: `git merge-base --is-ancestor`: 0 an ancestor, 1 not; "Errors are signaled by a non-zero status that is not 1".
ANCESTOR_YES = 0
ANCESTOR_NO = 1
PUSH = "push"
PORCELAIN = "--porcelain"
LEASE_FORMAT = "--force-with-lease={ref}:{expect}"
REFSPEC_FORMAT = "{source}:{destination}"
PORCELAIN_SEPARATOR = "\t"
REF_SEPARATOR = ":"
#: The porcelain flags of an accepted push (git-scm.com/docs/git-push, OUTPUT): `*` a new ref for the create push;
#: ` ` a fast-forward or `=` up to date for the takeover. A create push answered `=` counts as refused (design D6).
CREATE_ACCEPTED: FrozenSet[str] = frozenset({"*"})
TAKEOVER_ACCEPTED: FrozenSet[str] = frozenset({" ", "="})
OBJECT_NAME_RE = re.compile(pattern=r"[0-9a-f]{40}(?:[0-9a-f]{24})?", flags=re.ASCII)
NOTES_DIRECTORY_PREFIX = "framework-update-notes-"
STEP_FETCH_TRUNK = "git fetch of the trunk"
STEP_TRUNK_TIP = "git rev-parse of the trunk"
STEP_TRUNK_MARKERS = "git ls-tree of the trunk's markers"
STEP_TRUNK_LOCK = "git ls-tree of the trunk's installer lock"
STEP_SHOW_TRUNK_FILE = "git show of {path} at the trunk"
STEP_LISTING = framework_update_check.LISTING_COMMAND
STEP_NOTES_INIT = "git init of the release notes' repository"
STEP_NOTES_FETCH = f"git fetch of the release notes from {framework_settings.KEY_UPDATE_SOURCE_URL}"
STEP_NOTES_READ = "git for-each-ref of the release notes"
# Issue #173 design D2, D3: the contract line of a release tag or a commit against its previous release tag.
#: A path in a git tree, `/`-separated: the framework repository's own file, which every release tag's tree holds.
CONTRACT_PATH = "src/hooks/CONTRACT_VERSION"
CONTRACT_PREFIX = "Contract:"
CONTRACT_LINE = f"{CONTRACT_PREFIX} {{state}} since {{previous}}"
CONTRACT_CHANGED = "changed"
CONTRACT_UNCHANGED = "unchanged"
STEP_CONTRACT_LIST = "git ls-tree of {path} at {ref}"
STEP_CONTRACT_SHOW = "git show of {path} at {ref}"
STEP_READ_BRANCH = "git ls-remote of {branch}"
STEP_FETCH_BRANCH = "git fetch of {branch}"
STEP_ANCESTRY = "git merge-base --is-ancestor"
STEP_PUSH = "git push of {branch}"
# Issue #95 design D9: the settings worktree.
WORKTREE = "worktree"
ADD = "add"
REMOVE = "remove"
PRUNE = "prune"
DETACH = "--detach"
FORCE = "--force"
COMMIT = "commit"
MESSAGE_OPTION = "-m"
HEAD = "HEAD"
STEP_WORKTREE_ADD = "git worktree add of the settings worktree"
STEP_WORKTREE_REMOVE = "git worktree remove of the settings worktree"
STEP_WORKTREE_PRUNE = "git worktree prune"
STEP_SETTINGS_DIRECTORY = "the settings worktree's temporary directory"
STEP_SETTINGS_ADD = f"git add of {framework_settings.PROJECT_RELATIVE} in the settings worktree"
STEP_SETTINGS_COMMIT = f"git commit of {framework_settings.PROJECT_RELATIVE} in the settings worktree"
#: A commit runs the project's pre-commit hook and a push its pre-push hook (lint, the scans, type checks), so
#: each is bounded apart from the settings' git timeout, which bounds a git command alone.
HOOKED_GIT_TIMEOUT_SECONDS = 600

# --- The comments, the hold issue and the settings PR (#95 design D4 to D9) ------------------------------------------
APPROVE_COMMENT = (
    "Approved with `/framework-update approve`: the update to {tag} is ordinary backlog; the next free worker takes "
    "it on the branch {branch}."
)
SKIP_COMMENT = (
    "Skipped with `/framework-update skip`: release {tag} is not applied here; a newer release opens a new update "
    "issue."
)
FAIL_OPENING = "The update to {tag} could not be finished and waits for the operator."
FAIL_CLOSING = (
    "`/framework-update approve {number}` lets a worker take it again on {branch}; `/framework-update skip {number}` "
    "skips the release."
)
#: Design D7: no update title (`TITLE_RE`) and no `framework-update` label, so the hold issue is never an update issue.
HOLD_TITLE = "Framework updates held"
HOLD_ORIGIN = "Origin: human-request"
HOLD_RATIONALE = (
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until /framework-update "
    "release"
)
HOLD_HEADING = "## Hold"
HOLD_SENTENCE = f"While this issue is open with the label {LABEL_HOLD}, no machine takes or merges a framework update."
HOLD_RELEASE_SENTENCE = "`/framework-update release` closes it."
HOLD_BODY = (
    LINE_END.join(
        (HOLD_ORIGIN, BODY_SUBJECT, HOLD_RATIONALE, "", HOLD_HEADING, "", HOLD_SENTENCE, HOLD_RELEASE_SENTENCE)
    )
    + LINE_END
)
#: Design D9: no `framework-update-` prefix, so no update step lists the branch's PR as an update PR.
MODE_BRANCH_FORMAT = "settings-update-mode-{mode}-{stamp}"
STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
MODE_DIRECTORY_PREFIX = "framework-update-mode-"
MODE_WORKTREE_NAME = "worktree"
MODE_SUBJECT = "Set update.mode to {mode}"
MODE_PR_BODY = (
    "`/framework-update mode {mode}` sets `update.mode` to `{mode}` in `config/framework.json`. Every update step "
    "reads the mode at the trunk, so it takes effect when this PR merges."
)
#: Design Operability: a push followed by a failed PR create leaves the branch on the remote, named on standard error.
LOG_BRANCH_LEFT = "the settings branch %s is on %s with no PR; open its PR, or delete it"


# --- Errors ---------------------------------------------------------------------------------------------------------


class UpdateIssueError(Exception):
    """A failed step: the message names the step, the call or the file at fault, never a credential. ``details`` holds
    one line per problem (the message itself when there is one), which ``main`` logs one per line."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class ForgeCallError(UpdateIssueError):
    """A wrapper call that could not run, exited with a status its operation does not expect, or printed an answer
    its operation cannot read."""


class GitStepError(UpdateIssueError):
    """A git command that could not run, timed out or exited with a status its step does not expect."""


class WorktreeError(GitStepError):
    """#95 design D9: the settings worktree's temporary directory could not be made."""


class RecordError(UpdateIssueError):
    """The result file could not be written."""


class NotConfiguredError(UpdateIssueError):
    """What the step needs is not configured (no wrapper, or ``update.source_url`` empty when ``file`` needs it):
    ``main`` answers ``EXIT_NOT_CONFIGURED`` with the line naming what is missing, never ``EXIT_ERROR``."""


class NoUpdateIssueError(UpdateIssueError):
    """#95 design D1: N is not an open update issue, or none qualifies without N; the message says which. ``main``
    answers ``EXIT_NO_UPDATE_ISSUE`` with its line, never ``EXIT_ERROR``."""


def _folded(*, data: bytes) -> str:
    """`data` as text, its whitespace folded to single spaces."""
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split())


def _emit(*, text: str) -> None:
    """The step's one line on standard output."""
    sys.stdout.write(text + LINE_END)


def _now() -> float:
    """The reconcile's clock (`time.monotonic`); the tests replace it."""
    return time.monotonic()


def _pause(*, seconds: float) -> None:
    """The reconcile's pause between two lists (`time.sleep`); the tests replace it."""
    time.sleep(seconds)


def utc_stamp() -> str:
    """#95 design D9: the UTC time now as `STAMP_FORMAT`, the stamp of a settings branch; the tests replace it."""
    now = datetime.datetime.now(tz=datetime.timezone.utc)
    return now.strftime(STAMP_FORMAT)  # typeshed declares strftime's format positional-only


def _required_key(*, tag: str) -> Tuple[int, int, int, int]:
    """`framework_update_check.release_tag_key` of a tag known to be a release tag; any other text raises."""
    key = framework_update_check.release_tag_key(tag=tag)
    if key is None:
        raise UpdateIssueError(message=f"{tag!r} is not a release tag")
    return key


# --- The issues -----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ForgeIssue:
    """An issue as a forge answers it: its number, title, state (`open` or `closed`) and label names."""

    number: int
    title: str
    state: str
    labels: Tuple[str, ...]


@dataclass(frozen=True)
class UpdateIssue:
    """An update issue: labelled `framework-update`, titled exactly `Framework update to <tag>`, <tag> a release
    tag."""

    number: int
    tag: str
    state: str
    labels: Tuple[str, ...]

    @property
    def waiting(self) -> bool:
        """Whether the issue carries `framework-update-awaiting-approval`."""
        return LABEL_AWAITING_APPROVAL in self.labels

    @property
    def needs_operator(self) -> bool:
        """Whether the issue carries `framework-update-needs-operator` (#95 design D6)."""
        return LABEL_NEEDS_OPERATOR in self.labels

    @property
    def operator_labels(self) -> Tuple[str, ...]:
        """The waiting and the needs-operator label, those the issue carries, in that order (#95 design D4 step 3)."""
        return tuple(label for label in OPERATOR_LABELS if label in self.labels)


def update_issue_of(*, issue: ForgeIssue) -> Optional[UpdateIssue]:
    """The update issue `issue` is, or None when it is none: not labelled `framework-update`, or a title that
    `TITLE_RE` rejects or whose tag `release_tag_key` refuses."""
    if LABEL_UPDATE not in issue.labels:
        return None
    match = TITLE_RE.fullmatch(string=issue.title)
    if match is None or framework_update_check.release_tag_key(tag=match.group(TITLE_TAG_GROUP)) is None:
        return None
    return UpdateIssue(
        number=issue.number, tag=match.group(TITLE_TAG_GROUP), state=issue.state, labels=tuple(issue.labels)
    )


def update_issues(*, issues: Sequence[ForgeIssue]) -> List[UpdateIssue]:
    """The update issues among `issues`; every other issue is left out."""
    found = [update_issue_of(issue=issue) for issue in issues]
    return [issue for issue in found if issue is not None]


def _lowest(*, issues: Sequence[UpdateIssue]) -> Optional[UpdateIssue]:
    return min(issues, key=lambda issue: issue.number, default=None)


def title_of(*, tag: str) -> str:
    return TITLE_FORMAT.format(tag=tag)


def branch_of(*, tag: str) -> str:
    return BRANCH_FORMAT.format(tag=tag)


# --- The wrapper and the forges (design D2) -------------------------------------------------------------------------


class WrapperRunner:
    """The wrapper beside this script, run as a child of this interpreter from the project root: the test marker
    forwarded when this interpreter holds it, standard input closed, both streams captured as text, bounded."""

    def __init__(self, *, root: Path, wrapper: Path) -> None:
        self.root = root
        self.wrapper = wrapper

    def argv(self, *, arguments: Sequence[str]) -> List[str]:
        marker = [INTERPRETER_OPTION, TEST_MARKER] if TEST_MARKER in sys._xoptions else []
        return [sys.executable, *marker, str(self.wrapper), *arguments]

    def run(self, *, arguments: Sequence[str]) -> subprocess.CompletedProcess[str]:
        """The wrapper's exit status and its two streams; a wrapper that cannot start or does not finish raises."""
        try:
            return subprocess.run(  # nosec B603  # this interpreter and the wrapper beside the script, fixed argv
                args=self.argv(arguments=arguments),
                cwd=str(self.root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                encoding=TEXT_ENCODING,
                errors=DECODE_ERRORS,
                check=False,
                timeout=WRAPPER_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            message = (
                f"{self.wrapper.name} {_verb(arguments=arguments)} did not finish within {WRAPPER_TIMEOUT_SECONDS}s"
            )
        except OSError as error:
            message = f"{self.wrapper.name} {_verb(arguments=arguments)} could not run: {error.strerror or error}"
        raise ForgeCallError(message=message)


def _verb(*, arguments: Sequence[str]) -> str:
    """The verb words of a wrapper argv (at most two, up to the first option or number), naming the call in a message
    without its values."""
    words: List[str] = []
    for part in arguments[:2]:
        if part.startswith(OPTION_PREFIX) or part.isdigit():
            break
        words.append(part)
    return " ".join(words)


def _number_of(*, entry: object, member: str) -> int:
    """The positive integer `entry[member]`; anything else raises."""
    value = entry.get(member) if isinstance(entry, dict) else None
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ForgeCallError(message=f"an answer without a positive integer {member}")
    return value


def _label_names(*, value: object) -> Tuple[str, ...]:
    """The label names of an issue: a list of names (GitLab) or of objects with a `name` (GitHub)."""
    if not isinstance(value, list):
        raise ForgeCallError(message=f"an issue whose {MEMBER_LABELS} is no list")
    names: List[str] = []
    for label in value:
        name = label.get(MEMBER_NAME) if isinstance(label, dict) else label
        if not isinstance(name, str):
            raise ForgeCallError(message=f"an issue label without a {MEMBER_NAME}")
        names.append(name)
    return tuple(names)


def _entries(*, document: object) -> List[object]:
    if not isinstance(document, list):
        raise ForgeCallError(message="a list call that printed no JSON list")
    return list(document)


class UpdateForge(abc.ABC):
    """The forge operations of the steps (the D2 operation table, and the four #95 design D2 adds), each one wrapper
    call: a subclass names its forge's argv, its issue number member, its open state and its label colour form; an
    unexpected exit raises `ForgeCallError`, except the claim, whose refusal is its answer."""

    NUMBER_MEMBER: ClassVar[str]
    OPEN_STATE: ClassVar[str]
    COLOR_PREFIX: ClassVar[str]

    def __init__(self, *, runner: WrapperRunner) -> None:
        self.runner = runner

    # The operations.
    def list_issues(self, *, label: str, state: str) -> List[ForgeIssue]:
        document = self._document(arguments=self._list_arguments(label=label, state=self._state_text(state=state)))
        return [self._issue_of(entry=entry) for entry in _entries(document=document)]

    def read_issue(self, *, number: int) -> ForgeIssue:
        return self._issue_of(entry=self._document(arguments=self._read_arguments(number=number)))

    def create_issue(self, *, title: str, body: str, labels: Sequence[str]) -> int:
        joined = LABEL_SEPARATOR.join(labels)
        with self._body_value(body=body) as value:
            document = self._document(arguments=self._create_arguments(title=title, body=value, labels=joined))
        return _number_of(entry=document, member=self.NUMBER_MEMBER)

    def comment_issue(self, *, number: int, body: str) -> None:
        self._run(arguments=self._comment_arguments(number=number, body=body))

    def close_issue(self, *, number: int) -> None:
        self._run(arguments=self._close_arguments(number=number))

    def retitle_issue(self, *, number: int, title: str, body: str) -> None:
        with self._body_value(body=body) as value:
            self._run(arguments=self._retitle_arguments(number=number, title=title, body=value))

    def add_label(self, *, number: int, label: str) -> None:
        self._run(arguments=self._add_label_arguments(number=number, label=label))

    def open_update_prs(self, *, branch: str) -> List[int]:
        document = self._document(arguments=self._pull_requests_arguments(branch=branch))
        return [_number_of(entry=entry, member=self.NUMBER_MEMBER) for entry in _entries(document=document)]

    def create_label(self, *, name: str, color: str, description: str) -> None:
        self._run(
            arguments=[
                VERB_LABEL,
                VERB_CREATE,
                OPTION_NAME,
                name,
                OPTION_COLOR,
                f"{self.COLOR_PREFIX}{color}",
                OPTION_DESCRIPTION,
                description,
            ]
        )

    def has_live_claim(self, *, number: int) -> bool:
        completed = self._run(arguments=self._claim_check_arguments(number=number), accepted=CLAIM_CHECK_EXITS)
        return completed.returncode == CLAIM_CHECK_LIVE

    def claim(self, *, number: int, run_id: str, host: Optional[str] = None) -> bool:
        arguments = [*self._claim_arguments(number=number), *_claimer_options(run_id=run_id, host=host)]
        completed = self.runner.run(arguments=arguments)
        if completed.returncode == 0:
            return True
        logger.warning("%s exited %s: %s", _verb(arguments=arguments), completed.returncode, completed.stderr.strip())
        return False

    def release(self, *, number: int, run_id: str, host: Optional[str] = None) -> None:
        self._run(arguments=[*self._release_arguments(number=number), *_claimer_options(run_id=run_id, host=host)])

    def remove_label(self, *, number: int, label: str) -> None:
        """#95 design D2: exactly one label removed, every other label of the issue kept."""
        self._run(arguments=self._remove_label_arguments(number=number, label=label))

    def create_pull_request(self, *, head: str, base: str, title: str, body: str) -> int:
        """#95 design D2: the PR (GitLab: MR) of `head` against `base`; the number created."""
        with self._body_value(body=body) as value:
            document = self._document(
                arguments=self._create_pull_request_arguments(head=head, base=base, title=title, body=value)
            )
        return _number_of(entry=document, member=self.NUMBER_MEMBER)

    def close_pull_request(self, *, number: int) -> None:
        """#95 design D2: the PR (GitLab: MR) `number` closed, its branch kept."""
        self._run(arguments=self._close_pull_request_arguments(number=number))

    def delete_branch(self, *, branch: str) -> None:
        """#95 design D2: the remote branch `branch` deleted through the wrapper's own verb."""
        self._run(arguments=self._delete_branch_arguments(branch=branch))

    # The calls.
    def _run(
        self, *, arguments: Sequence[str], accepted: FrozenSet[int] = WRAPPER_SUCCESS
    ) -> subprocess.CompletedProcess[str]:
        completed = self.runner.run(arguments=arguments)
        if completed.returncode not in accepted:
            said = " ".join((completed.stderr or "").split())
            raise ForgeCallError(message=f"{_verb(arguments=arguments)} exited {completed.returncode}: {said}")
        return completed

    def _document(self, *, arguments: Sequence[str]) -> object:
        completed = self._run(arguments=arguments)
        try:
            return json.loads(s=completed.stdout)
        except ValueError:
            pass
        raise ForgeCallError(message=f"{_verb(arguments=arguments)} printed no JSON")

    def _issue_of(self, *, entry: object) -> ForgeIssue:
        if not isinstance(entry, dict) or not isinstance(entry.get(MEMBER_TITLE), str):
            raise ForgeCallError(message=f"an issue that is no JSON object with a {MEMBER_TITLE}")
        return ForgeIssue(
            number=_number_of(entry=entry, member=self.NUMBER_MEMBER),
            title=entry[MEMBER_TITLE],
            state=self._issue_state(value=entry.get(MEMBER_STATE)),
            labels=_label_names(value=entry.get(MEMBER_LABELS)),
        )

    def _issue_state(self, *, value: object) -> str:
        if value == self.OPEN_STATE:
            return ISSUE_OPEN
        if value == ISSUE_CLOSED:
            return ISSUE_CLOSED
        raise ForgeCallError(message=f"an issue of the unknown {MEMBER_STATE} {value!r}")

    def _state_text(self, *, state: str) -> str:
        """The forge's spelling of the issue state `open` or `closed`."""
        return self.OPEN_STATE if state == ISSUE_OPEN else state

    # The argv of each forge.
    @abc.abstractmethod
    def _body_value(self, *, body: str) -> ContextManager[str]:
        """What the create and the retitle pass for `body`: a file holding it, or the text itself."""

    @abc.abstractmethod
    def _list_arguments(self, *, label: str, state: str) -> List[str]: ...

    @abc.abstractmethod
    def _read_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _create_arguments(self, *, title: str, body: str, labels: str) -> List[str]: ...

    @abc.abstractmethod
    def _comment_arguments(self, *, number: int, body: str) -> List[str]: ...

    @abc.abstractmethod
    def _close_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _retitle_arguments(self, *, number: int, title: str, body: str) -> List[str]: ...

    @abc.abstractmethod
    def _add_label_arguments(self, *, number: int, label: str) -> List[str]: ...

    @abc.abstractmethod
    def _pull_requests_arguments(self, *, branch: str) -> List[str]: ...

    @abc.abstractmethod
    def _claim_check_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _claim_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _release_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _remove_label_arguments(self, *, number: int, label: str) -> List[str]: ...

    @abc.abstractmethod
    def _create_pull_request_arguments(self, *, head: str, base: str, title: str, body: str) -> List[str]: ...

    @abc.abstractmethod
    def _close_pull_request_arguments(self, *, number: int) -> List[str]: ...

    @abc.abstractmethod
    def _delete_branch_arguments(self, *, branch: str) -> List[str]: ...


def _claimer_options(*, run_id: str, host: Optional[str]) -> List[str]:
    """`--run-id R`, and `--host H` when a host is given."""
    options = [OPTION_RUN_ID, run_id]
    if host is not None:
        options.extend((OPTION_HOST, host))
    return options


@contextlib.contextmanager
def _body_file(*, body: str) -> Iterator[str]:
    """The path of a file holding `body`'s UTF-8 bytes in a temporary directory, removed when the block ends."""
    with tempfile.TemporaryDirectory(prefix=BODY_DIRECTORY_PREFIX) as directory:
        path = Path(directory) / BODY_FILENAME
        path.write_bytes(data=body.encode(encoding=TEXT_ENCODING))
        yield str(path)


class GitHubUpdateForge(UpdateForge):
    """The GitHub column of the D2 table: `github_wrapper.py`; a body goes through `--body-file`."""

    NUMBER_MEMBER = MEMBER_NUMBER
    OPEN_STATE = ISSUE_OPEN
    COLOR_PREFIX = ""

    def _body_value(self, *, body: str) -> ContextManager[str]:
        return _body_file(body=body)

    def _list_arguments(self, *, label: str, state: str) -> List[str]:
        return [VERB_ISSUE, VERB_LIST, OPTION_STATE, state, OPTION_LABELS, label]

    def _read_arguments(self, *, number: int) -> List[str]:
        return [VERB_GET_ISSUE, str(number)]

    def _create_arguments(self, *, title: str, body: str, labels: str) -> List[str]:
        return [VERB_CREATE_ISSUE, OPTION_TITLE, title, OPTION_BODY_FILE, body, OPTION_LABELS, labels]

    def _comment_arguments(self, *, number: int, body: str) -> List[str]:
        return [VERB_COMMENT_ISSUE, str(number), OPTION_BODY, body]

    def _close_arguments(self, *, number: int) -> List[str]:
        return [VERB_UPDATE_ISSUE, str(number), OPTION_STATE, ISSUE_CLOSED]

    def _retitle_arguments(self, *, number: int, title: str, body: str) -> List[str]:
        return [VERB_UPDATE_ISSUE, str(number), OPTION_TITLE, title, OPTION_BODY_FILE, body]

    def _add_label_arguments(self, *, number: int, label: str) -> List[str]:
        return [VERB_LABEL_ADD, str(number), OPTION_LABELS, label]

    def _pull_requests_arguments(self, *, branch: str) -> List[str]:
        return [VERB_LIST_PRS, OPTION_HEAD, branch]

    def _claim_check_arguments(self, *, number: int) -> List[str]:
        return [VERB_CLAIM_CHECK, str(number)]

    def _claim_arguments(self, *, number: int) -> List[str]:
        return [VERB_START_ISSUE, str(number)]

    def _release_arguments(self, *, number: int) -> List[str]:
        return [VERB_RELEASE_ISSUE, str(number)]

    def _remove_label_arguments(self, *, number: int, label: str) -> List[str]:
        return [VERB_LABEL_REMOVE, str(number), OPTION_LABEL, label]

    def _create_pull_request_arguments(self, *, head: str, base: str, title: str, body: str) -> List[str]:
        return [VERB_CREATE_PR, OPTION_HEAD, head, OPTION_BASE, base, OPTION_TITLE, title, OPTION_BODY_FILE, body]

    def _close_pull_request_arguments(self, *, number: int) -> List[str]:
        return [
            VERB_CALL,
            OPERATION_PULLS_UPDATE,
            OPTION_PATH,
            ASSIGNMENT_FORMAT.format(name=PARAM_PULL_NUMBER, value=number),
            OPTION_RAW_FIELD,
            ASSIGNMENT_FORMAT.format(name=PARAM_STATE, value=ISSUE_CLOSED),
        ]

    def _delete_branch_arguments(self, *, branch: str) -> List[str]:
        return [VERB_DELETE_REMOTE_BRANCH, branch]


class GitLabUpdateForge(UpdateForge):
    """The GitLab column of the D2 table: `gitlab_wrapper.py`; a body goes as the argument's text, the retitle through
    `call plan#update-an-issue` with no labels member; `mr create` takes no description, so a PR's body is not sent."""

    NUMBER_MEMBER = MEMBER_IID
    OPEN_STATE = GITLAB_OPENED
    COLOR_PREFIX = GITLAB_COLOR_PREFIX

    def _body_value(self, *, body: str) -> ContextManager[str]:
        return contextlib.nullcontext(enter_result=body)

    def _list_arguments(self, *, label: str, state: str) -> List[str]:
        return [VERB_ISSUE, VERB_LIST, OPTION_STATE, state, OPTION_LABELS, label]

    def _read_arguments(self, *, number: int) -> List[str]:
        return [VERB_ISSUE, VERB_SHOW, str(number)]

    def _create_arguments(self, *, title: str, body: str, labels: str) -> List[str]:
        return [VERB_ISSUE, VERB_CREATE, OPTION_TITLE, title, OPTION_DESCRIPTION, body, OPTION_LABELS, labels]

    def _comment_arguments(self, *, number: int, body: str) -> List[str]:
        return [VERB_ISSUE, VERB_COMMENT, str(number), OPTION_BODY, body]

    def _close_arguments(self, *, number: int) -> List[str]:
        return [VERB_ISSUE, VERB_CLOSE, str(number)]

    def _retitle_arguments(self, *, number: int, title: str, body: str) -> List[str]:
        return [
            VERB_CALL,
            OPERATION_UPDATE_AN_ISSUE,
            OPTION_PATH,
            ASSIGNMENT_FORMAT.format(name=PARAM_ISSUE_IID, value=number),
            OPTION_RAW_FIELD,
            ASSIGNMENT_FORMAT.format(name=PARAM_TITLE, value=title),
            OPTION_RAW_FIELD,
            ASSIGNMENT_FORMAT.format(name=PARAM_DESCRIPTION, value=body),
        ]

    def _add_label_arguments(self, *, number: int, label: str) -> List[str]:
        return [VERB_ISSUE, VERB_LABEL_ADD, str(number), OPTION_LABELS, label]

    def _pull_requests_arguments(self, *, branch: str) -> List[str]:
        return [VERB_MR, VERB_LIST, OPTION_SOURCE_BRANCH, branch]

    def _claim_check_arguments(self, *, number: int) -> List[str]:
        return [VERB_ISSUE, VERB_CLAIM_CHECK, str(number)]

    def _claim_arguments(self, *, number: int) -> List[str]:
        return [VERB_ISSUE, VERB_START, str(number)]

    def _release_arguments(self, *, number: int) -> List[str]:
        return [VERB_ISSUE, VERB_RELEASE, str(number)]

    def _remove_label_arguments(self, *, number: int, label: str) -> List[str]:
        return [VERB_ISSUE, VERB_LABEL_REMOVE, str(number), OPTION_LABELS, label]

    def _create_pull_request_arguments(self, *, head: str, base: str, title: str, body: str) -> List[str]:
        return [VERB_MR, VERB_CREATE, OPTION_SOURCE, head, OPTION_TARGET, base, OPTION_TITLE, title]

    def _close_pull_request_arguments(self, *, number: int) -> List[str]:
        return [
            VERB_CALL,
            OPERATION_UPDATE_A_MERGE_REQUEST,
            OPTION_PATH,
            ASSIGNMENT_FORMAT.format(name=PARAM_MERGE_REQUEST_IID, value=number),
            OPTION_RAW_FIELD,
            ASSIGNMENT_FORMAT.format(name=PARAM_STATE_EVENT, value=STATE_EVENT_CLOSE),
        ]

    def _delete_branch_arguments(self, *, branch: str) -> List[str]:
        return [VERB_DELETE_BRANCH, branch]


FORGE_OF_WRAPPER: Dict[str, Callable[..., UpdateForge]] = {
    GITHUB_WRAPPER: GitHubUpdateForge,
    GITLAB_WRAPPER: GitLabUpdateForge,
}


def make_forge(*, root: Path, host: str) -> UpdateForge:
    """The forge of the wrapper beside this script (design D2): the one `host` (`delivery.host`) names, else the first
    of `WRAPPER_ORDER` that exists, the rule of `hooklib.project_wrapper`. None raises `NotConfiguredError`."""
    names = list(WRAPPER_ORDER)
    named = HOST_WRAPPERS.get(host.strip().lower())
    if named is not None:
        names.insert(0, named)
    for name in names:
        wrapper = SCRIPT_DIRECTORY / name
        if wrapper.is_file():
            return FORGE_OF_WRAPPER[name](runner=WrapperRunner(root=root, wrapper=wrapper))
    raise NotConfiguredError(message=MISSING_WRAPPER)


def ensure_labels(*, forge: UpdateForge) -> None:
    """`label create` for each of `LABELS` (an existing label answers success, design D9); every failure is collected
    and raised together, after each label was tried."""
    failures: List[str] = []
    for label in LABELS:
        try:
            forge.create_label(name=label.name, color=label.color, description=label.description)
        except ForgeCallError as error:
            failures.extend(error.details)
    if failures:
        raise ForgeCallError(message="; ".join(failures), details=failures)


def open_labelled(*, forge: UpdateForge, label: str) -> List[ForgeIssue]:
    """The open issues carrying `label`, as the forge lists them; an issue the list answers closed is left out."""
    return [issue for issue in forge.list_issues(label=label, state=ISSUE_OPEN) if issue.state == ISSUE_OPEN]


def open_update_issues(*, forge: UpdateForge) -> List[UpdateIssue]:
    """The open update issues: the open issues labelled `framework-update` whose title names a release tag."""
    return update_issues(issues=open_labelled(forge=forge, label=LABEL_UPDATE))


def target_issue(
    *, forge: UpdateForge, number: Optional[int], qualifies: Callable[..., bool], missing: str
) -> UpdateIssue:
    """#95 design D1: N's update issue when N is an open update issue; without N, the lowest-numbered open update
    issue that `qualifies(issue=...)` accepts. Neither raises `NoUpdateIssueError`, its message `missing` when none
    qualifies."""
    if number is not None:
        issue = update_issue_of(issue=forge.read_issue(number=number))
        if issue is None or issue.state != ISSUE_OPEN:
            raise NoUpdateIssueError(message=WHAT_NOT_UPDATE_ISSUE.format(number=number))
        return issue
    found = _lowest(issues=[issue for issue in open_update_issues(forge=forge) if qualifies(issue=issue)])
    if found is None:
        raise NoUpdateIssueError(message=missing)
    return found


def _waits_for_operator(*, issue: UpdateIssue) -> bool:
    """`approve`'s choice without N (#95 design D4 step 2): the issue carries the waiting or the needs-operator
    label."""
    return bool(issue.operator_labels)


def _any_update_issue(*, issue: UpdateIssue) -> bool:
    """`skip`'s choice without N (#95 design D5 step 1): any open update issue."""
    return True


# --- Git (design D2) ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class GitResult:
    """One git command's exit status, its standard output and its standard error, folded."""

    returncode: int
    output: bytes
    errors: str


class GitRunner:
    """git from the root it is given with a fixed argv and no shell, the remote or the URL one element of it: standard
    input closed, both streams to files (as `framework_update_check._run_listing` runs), bounded by the settings' git
    timeout unless a step gives its own."""

    def __init__(self, *, root: Path) -> None:
        self.root = root

    def run(
        self,
        *,
        arguments: Sequence[str],
        step: str,
        env: Optional[Dict[str, str]] = None,
        timeout: int = framework_settings.GIT_TIMEOUT_SECONDS,
    ) -> GitResult:
        """`git <arguments>` under `env` (`framework_settings.isolated_git_env()` when None), bounded by `timeout`
        seconds; a git that cannot start or does not finish raises `GitStepError` naming `step`."""
        environment = framework_settings.isolated_git_env() if env is None else env
        try:
            with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
                returncode = self._started(
                    argv=[GIT_PROGRAM, *arguments],
                    environment=environment,
                    output=output,
                    errors=errors,
                    timeout=timeout,
                )
                output.seek(0)  # git's inherited handle moved the shared file position; seek takes it positionally
                errors.seek(0)
                return GitResult(returncode=returncode, output=output.read(), errors=_folded(data=errors.read()))
        except subprocess.TimeoutExpired:
            message = f"{step} did not finish within {timeout} seconds"
        except OSError as error:
            message = f"{step} could not run: {error.strerror or error}"
        raise GitStepError(message=message)

    def check(
        self,
        *,
        arguments: Sequence[str],
        step: str,
        env: Optional[Dict[str, str]] = None,
        timeout: int = framework_settings.GIT_TIMEOUT_SECONDS,
    ) -> bytes:
        """`run`'s standard output; any exit but 0 raises `GitStepError` naming `step` and git's standard error."""
        result = self.run(arguments=arguments, step=step, env=env, timeout=timeout)
        if result.returncode != 0:
            raise GitStepError(message=f"{step} exited {result.returncode}: {result.errors}")
        return result.output

    def _started(
        self, *, argv: List[str], environment: Dict[str, str], output: IO[bytes], errors: IO[bytes], timeout: int
    ) -> int:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, the remote or the URL one element, no shell
            args=argv,
            cwd=str(self.root),
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=errors,
            check=False,
            timeout=timeout,
        )
        return completed.returncode


def _object_name(*, text: str, step: str) -> str:
    """`text` stripped when it is a full object name; anything else raises naming `step`."""
    name = text.strip()
    if OBJECT_NAME_RE.fullmatch(string=name) is None:
        raise GitStepError(message=f"{step} printed no object name")
    return name


# --- The project, the settings and the trunk --------------------------------------------------------------------------


@dataclass(frozen=True)
class ResultFiles:
    """The check's result file and lock file in the clone's shared git directory (design D3)."""

    result: Path
    lock: Path


class Project:
    """The project root, its git, and the check's files."""

    def __init__(self, *, root: Path) -> None:
        self.root = root
        self.git = GitRunner(root=root)

    def result_files(self) -> ResultFiles:
        common = framework_update_check.common_git_dir(root=self.root)
        return ResultFiles(result=common / RESULT_FILENAME, lock=common / LOCK_FILENAME)


@dataclass(frozen=True)
class Delivery:
    """The working tree's `delivery.remote`, `delivery.trunk` and `delivery.host`."""

    remote: str
    trunk: str
    host: str

    @property
    def trunk_ref(self) -> str:
        return f"{framework_settings.REMOTE_REFS_PREFIX}{self.remote}/{self.trunk}"


@dataclass(frozen=True)
class Trunk:
    """The trunk after the step's own fetch: its ref's settings `update.mode` and `update.source_url`."""

    delivery: Delivery
    mode: str
    source_url: str


@dataclass(frozen=True)
class Outcome:
    """A step's exit status and its one line."""

    status: int
    line: str


OFF_OUTCOME = Outcome(status=EXIT_OFF, line=LINE_OFF)


def _text_setting(*, settings: framework_settings.Settings, key: str) -> str:
    value = settings.value(key=key)
    if not isinstance(value, str):
        raise UpdateIssueError(message=f"{key}: must be a string")
    return value


def _name_setting(*, settings: framework_settings.Settings, key: str) -> str:
    """A remote or a branch name that git reads as neither an option nor a refspec, checked before the trunk's fetch:
    it starts with neither '-' nor '+' and holds no whitespace, no control character and nothing
    `framework_settings` refuses in a ref part (`REF_FORBIDDEN_CHARACTERS`, `REF_FORBIDDEN_SEQUENCES`)."""
    value = _text_setting(settings=settings, key=key)
    unsafe = any(
        character.isspace() or not character.isprintable() or character in framework_settings.REF_FORBIDDEN_CHARACTERS
        for character in value
    )
    if (
        not value
        or value.startswith(NAME_FORBIDDEN_FIRST)
        or unsafe
        or any(sequence in value for sequence in framework_settings.REF_FORBIDDEN_SEQUENCES)
    ):
        raise UpdateIssueError(
            message=f"{key}: {value!r} must be a name that starts with neither '{OPTION_PREFIX}' nor '+' and can "
            f"name a ref: no whitespace, no control character, none of "
            f"{' '.join(sorted(framework_settings.REF_FORBIDDEN_CHARACTERS))}, and neither of "
            f"{' '.join(framework_settings.REF_FORBIDDEN_SEQUENCES)}"
        )
    return value


def read_delivery(*, root: Path) -> Delivery:
    settings = framework_settings.read_settings(root=root, namespaces=(framework_settings.NAMESPACE_DELIVERY,))
    return Delivery(
        remote=_name_setting(settings=settings, key=framework_settings.KEY_DELIVERY_REMOTE),
        trunk=_name_setting(settings=settings, key=framework_settings.KEY_DELIVERY_TRUNK),
        host=_text_setting(settings=settings, key=framework_settings.KEY_DELIVERY_HOST),
    )


def read_trunk(*, project: Project) -> Trunk:
    """`delivery.*` from the working tree, `git fetch --no-auto-gc <remote> <trunk>`, then `update.mode` and
    `update.source_url` at the trunk (design D4 step 2)."""
    delivery = read_delivery(root=project.root)
    project.git.check(arguments=[FETCH, NO_AUTO_GC, delivery.remote, delivery.trunk], step=STEP_FETCH_TRUNK)
    settings = framework_settings.read_settings(
        root=project.root, namespaces=(framework_settings.NAMESPACE_UPDATE,), trunk=True
    )
    return Trunk(
        delivery=delivery,
        mode=_text_setting(settings=settings, key=framework_settings.KEY_UPDATE_MODE),
        source_url=_text_setting(settings=settings, key=framework_settings.KEY_UPDATE_SOURCE_URL),
    )


def trunk_files(*, project: Project, trunk: Trunk, paths: Sequence[str], step: str) -> Dict[str, bytes]:
    """The bytes at the trunk of each of `paths` (POSIX, relative to the root) that `git ls-tree -z --name-only` lists
    there, by path, in the order of `paths`: one listing named `step`, then one `git show` of each listed path. A path
    absent at the trunk is left out (design D4 step 3; #171 design D2)."""
    ref = trunk.delivery.trunk_ref
    listed = project.git.check(arguments=[LS_TREE, NUL_TERMINATED, NAME_ONLY, ref, END_OF_OPTIONS, *paths], step=step)
    present = set(listed.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL))
    files: Dict[str, bytes] = {}
    for path in paths:
        if path in present:
            files[path] = project.git.check(
                arguments=[SHOW, BLOB_NAME.format(ref=ref, path=path)], step=STEP_SHOW_TRUNK_FILE.format(path=path)
            )
    return files


def trunk_installed_tag(*, project: Project, trunk: Trunk) -> str:
    """The greater release tag of the trunk's markers (`marker_text_tag` of each), "" when neither holds one; a
    marker absent at the trunk counts as none (design D4 step 3)."""
    paths = [relative.as_posix() for relative in MARKER_PATHS]
    tags: List[str] = []
    for data in trunk_files(project=project, trunk=trunk, paths=paths, step=STEP_TRUNK_MARKERS).values():
        tag = framework_update_check.marker_text_tag(text=data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS))
        if tag:
            tags.append(tag)
    return max(tags, key=lambda tag: _required_key(tag=tag)) if tags else ""


def trunk_holds(*, project: Project, trunk: Trunk) -> Tuple[str, ...]:
    """Issue #171 design D2: the release tags the trunk's installer lock holds (`framework_update_check.lock_holds` of
    its bytes), read as `trunk_installed_tag` reads the trunk's markers; a lock absent at the trunk holds none."""
    files = trunk_files(project=project, trunk=trunk, paths=(INSTALLER_LOCK_RELATIVE,), step=STEP_TRUNK_LOCK)
    data = files.get(INSTALLER_LOCK_RELATIVE)
    return () if data is None else framework_update_check.lock_holds(data=data)


def trunk_tip(*, project: Project, trunk: Trunk) -> str:
    peeled = COMMIT_PEEL.format(ref=trunk.delivery.trunk_ref)
    output = project.git.check(arguments=[REV_PARSE, VERIFY, peeled], step=STEP_TRUNK_TIP)
    return _object_name(text=output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS), step=STEP_TRUNK_TIP)


def remote_branch_tip(*, project: Project, remote: str, branch: str) -> Optional[str]:
    """`git ls-remote --exit-code <remote> refs/heads/<branch>` (design D6 step 4, without its fetch): the branch's
    tip on the remote; None when the branch is absent (exit 2)."""
    ref = f"{HEADS_PREFIX}{branch}"
    step = STEP_READ_BRANCH.format(branch=branch)
    result = project.git.run(arguments=[LS_REMOTE, EXIT_CODE_OPTION, remote, ref], step=step)
    if result.returncode == LS_REMOTE_NOT_FOUND:
        return None
    if result.returncode != 0:
        raise GitStepError(message=f"{step} exited {result.returncode}: {result.errors}")
    tips = [
        fields[0]
        for fields in (
            line.split(sep=PORCELAIN_SEPARATOR)
            for line in result.output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines()
        )
        if len(fields) == 2 and fields[1] == ref
    ]
    if not tips:
        return None
    return _object_name(text=tips[0], step=step)


# --- The previous release tag and the contract line (#173 design D2, D3) --------------------------------------------


def previous_release_tag(*, names: Iterable[str], tag: str) -> Optional[str]:
    """#173 design D2: among `names`, the greatest release tag below the release tag `tag` by `release_tag_key`; None
    when none is below. A name that is no release tag is ignored; neither `tag` nor a name that orders as equal to it
    is its previous."""
    ceiling = _required_key(tag=tag)
    keyed = ((framework_update_check.release_tag_key(tag=name), name) for name in names)
    below = [(key, name) for key, name in keyed if key is not None and key < ceiling]
    if not below:
        return None
    return max(below, key=lambda pair: pair[0])[1]


def contract_text(*, git: GitRunner, location: Sequence[str], ref: str, env: Optional[Dict[str, str]] = None) -> str:
    """#173 design D2: `CONTRACT_PATH` at `ref`, decoded, its outer whitespace removed; "" when the tree of `ref` holds
    no such file. `location` stands before each subcommand: the `--git-dir=<path>` of the update steps' temporary
    repository, or nothing in a clone."""
    listed = git.check(
        arguments=[*location, LS_TREE, NUL_TERMINATED, NAME_ONLY, ref, END_OF_OPTIONS, CONTRACT_PATH],
        step=STEP_CONTRACT_LIST.format(path=CONTRACT_PATH, ref=ref),
        env=env,
    )
    if CONTRACT_PATH not in listed.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL):
        return ""
    data = git.check(
        arguments=[*location, SHOW, BLOB_NAME.format(ref=ref, path=CONTRACT_PATH)],
        step=STEP_CONTRACT_SHOW.format(path=CONTRACT_PATH, ref=ref),
        env=env,
    )
    return data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).strip()


def contract_line(
    *,
    git: GitRunner,
    location: Sequence[str],
    ref: str,
    previous: Optional[str],
    env: Optional[Dict[str, str]] = None,
) -> str:
    """#173 design D2 (AC-3.4): `Contract: changed since no release tag` with no previous release tag; else `changed`
    when `contract_text` of `ref` differs from that of `refs/tags/<previous>`, `unchanged` when the two are equal."""
    if previous is None:
        return CONTRACT_LINE.format(state=CONTRACT_CHANGED, previous=NO_RELEASE_TAG)
    target = contract_text(git=git, location=location, ref=ref, env=env)
    before = contract_text(git=git, location=location, ref=f"{TAGS_PREFIX}{previous}", env=env)
    state = CONTRACT_UNCHANGED if target == before else CONTRACT_CHANGED
    return CONTRACT_LINE.format(state=state, previous=previous)


# --- The records (design D3) ----------------------------------------------------------------------------------------


def in_progress_record(*, tag: str, number: int, waiting: bool) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: tag, FIELD_ISSUE: number, FIELD_WAITING: waiting}


def held_record(*, tag: str, reason: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: tag, FIELD_REASON: reason}


def write_record(*, files: ResultFiles, record: Dict[str, object]) -> None:
    """`record` into the result file through `framework_settings.write_atomically`, the check's bytes."""
    data = framework_update_check.record_bytes(record=record)
    try:
        framework_settings.write_atomically(path=files.result, data=data, name=RESULT_FILENAME)
    except framework_settings.SettingsError as error:
        raise RecordError(message=error.message, details=error.details) from None


def under_lock(*, files: ResultFiles, step: Callable[[], Outcome]) -> Outcome:
    """Design D3: one non-blocking attempt on the lock file; busy answers at once, having done nothing; else `step`
    runs holding the lock, which is released before the call returns."""
    descriptor = framework_update_check.open_lock(path=files.lock)
    try:
        if not suite_semaphore.try_lock(fd=descriptor):
            return Outcome(status=EXIT_BUSY, line=LINE_BUSY)
        try:
            return step()
        finally:
            suite_semaphore.unlock(fd=descriptor)
    finally:
        os.close(fd=descriptor)


# --- The body (design D5; the question, #95 design D3) --------------------------------------------------------------


def _longest_backtick_run(*, text: str) -> int:
    return max((len(run) for run in BACKTICK_RUN_RE.findall(string=text)), default=0)


def _fence_of(*, text: str) -> str:
    """A fence for `text`: longer than its longest backtick run and at least `MINIMUM_FENCE` long (design D5)."""
    return FENCE_CHARACTER * max(MINIMUM_FENCE, _longest_backtick_run(text=text) + 1)


def _first_line(*, message: str) -> str:
    """The text before the first line boundary `str.splitlines` recognises; "" for no message."""
    lines = message.splitlines()
    return lines[0] if lines else ""


def code_span(*, text: str) -> str:
    """#95 design D3: `text` in an inline code span whose backtick string is longer than its longest backtick run,
    one space inside each end; `(no notes)` for no text."""
    if not text:
        return NO_NOTES
    fence = FENCE_CHARACTER * (_longest_backtick_run(text=text) + 1)
    return f"{fence}{SPAN_PADDING}{text}{SPAN_PADDING}{fence}"


def _ask_lines(*, tag: str, installed: str) -> List[str]:
    return [BODY_ASK_HEADING, "", BODY_ASK.format(tag=tag, branch=branch_of(tag=tag), installed=installed)]


def _question_lines(*, tag: str, installed: str, message: str) -> List[str]:
    """#95 design D3: `## Question`, the line naming the tag, its branch, its notes' first line and the installed tag,
    then the three answers; each line opens with a word or a list marker, never `/`."""
    question = BODY_QUESTION.format(
        tag=tag, branch=branch_of(tag=tag), span=code_span(text=_first_line(message=message)), installed=installed
    )
    return [BODY_QUESTION_HEADING, "", question, *BODY_ANSWERS]


def render_body(
    *, mode: str, tag: str, installed: str, notes: Sequence[Tuple[str, str]], contract: str, question: bool
) -> str:
    """The update issue's body: the provenance lines, the ask (with `question`, #95's question in its place), then
    under `## Releases crossed` the paragraph naming the target's contract line `contract` in a code span (#173 design
    D10), then each release crossed, in the order given, its tag message in a fence longer than its longest backtick
    run and at least `MINIMUM_FENCE` long."""
    shown = installed or NO_RELEASE_TAG
    if question:
        asked = _question_lines(tag=tag, installed=shown, message=dict(notes).get(tag, ""))
    else:
        asked = _ask_lines(tag=tag, installed=shown)
    lines = [BODY_ORIGIN, BODY_SUBJECT, BODY_RATIONALE.format(mode=mode), "", *asked, "", BODY_RELEASES_HEADING]
    lines.extend(("", BODY_CONTRACT.format(tag=tag, span=code_span(text=contract))))
    for name, message in notes:
        fence = _fence_of(text=message)
        lines.extend(("", BODY_RELEASE_HEADING.format(tag=name), "", fence, message, fence))
    return LINE_END.join(lines) + LINE_END


@dataclass(frozen=True)
class Crossed:
    """#173 design D10: the release tags a body crosses, in tag order, and the target's previous release tag among
    every release tag the listing holds, None when none is below the target."""

    tags: List[str]
    previous: Optional[str]


@dataclass(frozen=True)
class CrossedNotes:
    """#173 design D10: the tag message of each release crossed, by tag name, and the target's contract line computed
    from git."""

    notes: Dict[str, str]
    contract: str


def crossed_tags(*, project: Project, url: str, installed: str, tag: str) -> Crossed:
    """The release tags of the check's listing of `url` newer than `installed` (any, when it is "") and not newer
    than `tag`, in tag order, and (#173 design D10) the previous release tag of `tag` among every release tag of the
    same listing; a listing without `tag` raises."""
    listing = project.git.check(
        arguments=[*LISTING_ARGUMENTS, url, framework_update_check.LISTING_PATTERN],
        step=STEP_LISTING,
        env=framework_update_check.listing_env(),
    )
    listed = framework_update_check.release_tags(listing=listing)
    floor = framework_update_check.release_tag_key(tag=installed) if installed else None
    ceiling = _required_key(tag=tag)
    names = {
        name
        for name in listed
        if (floor is None or _required_key(tag=name) > floor) and _required_key(tag=name) <= ceiling
    }
    if tag not in names:
        raise GitStepError(message=f"{STEP_LISTING} lists no {tag}")
    return Crossed(
        tags=sorted(names, key=lambda name: _required_key(tag=name)),
        previous=previous_release_tag(names=listed, tag=tag),
    )


def _notes_of(*, output: bytes) -> Dict[str, str]:
    """The tag messages of `NOTES_FORMAT`'s output, by tag name: each record is NUL, its ref name, NUL, its message
    and for-each-ref's line end."""
    parts = output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=NUL)[1:]
    notes: Dict[str, str] = {}
    for name, contents in zip(parts[0::2], parts[1::2]):
        if name.startswith(TAGS_PREFIX):
            notes[name[len(TAGS_PREFIX) :]] = contents.rstrip()
    return notes


def release_notes(
    *, project: Project, url: str, tags: Sequence[str], tag: str, previous: Optional[str]
) -> CrossedNotes:
    """Design D5: in a temporary bare repository, one credential-free depth-one fetch of the `tags` from `url` under
    `listing_env()`, then their messages; #173 design D10: the same fetch takes `previous` too when it is not among
    them, and the contract line of `tag` against `previous` is read in that repository before it is removed. A tag
    of `tags` without its message raises; the previous tag's message is never answered."""
    env = framework_update_check.listing_env()
    fetched = list(tags) if previous is None or previous in tags else [*tags, previous]
    try:
        with tempfile.TemporaryDirectory(prefix=NOTES_DIRECTORY_PREFIX) as directory:
            git_dir = GIT_DIR_OPTION.format(path=directory)
            project.git.check(arguments=[INIT, QUIET, BARE, directory], step=STEP_NOTES_INIT, env=env)
            refspecs = [TAG_REFSPEC.format(tag=name) for name in fetched]
            project.git.check(
                arguments=[*CREDENTIAL_FREE_OPTIONS, git_dir, FETCH, NO_AUTO_GC, DEPTH_ONE, NO_TAGS, url, *refspecs],
                step=STEP_NOTES_FETCH,
                env=env,
            )
            output = project.git.check(
                arguments=[git_dir, FOR_EACH_REF, NOTES_FORMAT, TAGS_REFS], step=STEP_NOTES_READ, env=env
            )
            contract = contract_line(
                git=project.git, location=(git_dir,), ref=f"{TAGS_PREFIX}{tag}", previous=previous, env=env
            )
    except OSError as error:
        raise GitStepError(message=f"{STEP_NOTES_FETCH}: its directory failed: {error.strerror or error}") from None
    notes = _notes_of(output=output)
    missing = [name for name in tags if name not in notes]
    if missing:
        raise GitStepError(message=f"{STEP_NOTES_READ} holds no message of {', '.join(missing)}")
    return CrossedNotes(notes={name: notes[name] for name in tags}, contract=contract)


# --- file (design D4) -----------------------------------------------------------------------------------------------


class Filing:
    """Design D4 steps 4 to 8 for the target `tag`, on the trunk read, under the lock."""

    def __init__(
        self, *, project: Project, files: ResultFiles, trunk: Trunk, tag: str, installed: str, forge: UpdateForge
    ) -> None:
        self.project = project
        self.files = files
        self.trunk = trunk
        self.tag = tag
        self.installed = installed
        self.forge = forge
        self.key = _required_key(tag=tag)
        self.ask = trunk.mode == framework_settings.UPDATE_MODE_ASK

    def run(self) -> Outcome:
        open_issues = self._open_update_issues()
        found = _lowest(issues=[issue for issue in open_issues if _required_key(tag=issue.tag) >= self.key])
        if found is not None:
            return self._recorded(issue=found, tag=found.tag, waiting=found.waiting, how=HOW_FOUND)
        older = _lowest(issues=open_issues)
        if older is not None:
            return self._retarget_or_wait(issue=older)
        if self._skipped():
            write_record(files=self.files, record=held_record(tag=self.tag, reason=REASON_SKIPPED))
            return Outcome(status=EXIT_HELD, line=LINE_HELD.format(tag=self.tag, reason=REASON_SKIPPED))
        return self._create()

    def _open_update_issues(self) -> List[UpdateIssue]:
        return open_update_issues(forge=self.forge)

    def _skipped(self) -> bool:
        """Design D4 step 6: a closed update issue titled for the target."""
        closed = update_issues(issues=self.forge.list_issues(label=LABEL_UPDATE, state=ISSUE_CLOSED))
        return any(issue.tag == self.tag for issue in closed)

    def _retarget_or_wait(self, *, issue: UpdateIssue) -> Outcome:
        """Design D4 step 5: an open update PR of the older issue's branch waits for it; else the issue is retargeted,
        in `ask` mode labelled waiting first. #95 design D3: the body asks exactly when the issue waits after the
        write."""
        if self.forge.open_update_prs(branch=branch_of(tag=issue.tag)):
            return self._recorded(issue=issue, tag=issue.tag, waiting=issue.waiting, how=HOW_WAITING_PR)
        waiting = self.ask or issue.waiting
        body = self._body(question=waiting)
        if self.ask:
            self.forge.add_label(number=issue.number, label=LABEL_AWAITING_APPROVAL)
        self.forge.retitle_issue(number=issue.number, title=title_of(tag=self.tag), body=body)
        return self._recorded(issue=issue, tag=self.tag, waiting=waiting, how=HOW_RETARGETED)

    def _listed_with(self, *, own: UpdateIssue) -> List[UpdateIssue]:
        """Design D4 step 8 (DL-024): the open update issues of the target once a list shows `own`, listed again
        `RECONCILE_PAUSE_SECONDS` apart until `RECONCILE_DEADLINE_SECONDS` after the first list began. Every issue
        created before `own` is in the list that shows `own`; an `own` still unlisted then raises `_unlisted`."""
        deadline = _now() + RECONCILE_DEADLINE_SECONDS
        while True:
            survivors = [issue for issue in self._open_update_issues() if issue.tag == self.tag]
            if any(issue.number == own.number for issue in survivors):
                return survivors
            if _now() >= deadline:
                raise self._unlisted(number=own.number)
            logger.info(LOG_LISTING_AGAIN, own.number, LABEL_UPDATE)
            _pause(seconds=RECONCILE_PAUSE_SECONDS)

    def _unlisted(self, *, number: int) -> ForgeCallError:
        """The failure of a reconcile whose list never showed this run's issue `number`: the issue read, its state and
        labels named, so a list that lags reads apart from labels the create dropped."""
        issue = self.forge.read_issue(number=number)
        return ForgeCallError(
            message=UNLISTED_ISSUE.format(
                number=number,
                label=LABEL_UPDATE,
                seconds=RECONCILE_DEADLINE_SECONDS,
                state=issue.state,
                labels=LABEL_JOINER.join(issue.labels) or NO_LABELS,
            )
        )

    def _create(self) -> Outcome:
        """Design D4 steps 7 and 8: the body, the labels, the create, then the reconcile on a list that shows this
        run's own issue."""
        body = self._body(question=self.ask)
        ensure_labels(forge=self.forge)
        labels = (LABEL_UPDATE, LABEL_AWAITING_APPROVAL) if self.ask else (LABEL_UPDATE,)
        number = self.forge.create_issue(title=title_of(tag=self.tag), body=body, labels=labels)
        own = UpdateIssue(number=number, tag=self.tag, state=ISSUE_OPEN, labels=labels)
        lowest = min(self._listed_with(own=own), key=lambda issue: issue.number)
        if lowest.number == own.number:
            return self._recorded(issue=lowest, tag=self.tag, waiting=lowest.waiting, how=HOW_CREATED)
        self.forge.comment_issue(number=own.number, body=DUPLICATE_COMMENT.format(number=lowest.number))
        self.forge.close_issue(number=own.number)
        return self._recorded(issue=lowest, tag=self.tag, waiting=lowest.waiting, how=HOW_RECONCILED)

    def _body(self, *, question: bool) -> str:
        """D5's body for the target, asking with `question` (#95 design D3), with the target's contract line computed
        from git (#173 design D10); `update.source_url` empty raises `NotConfiguredError`, refused raises."""
        url = self.trunk.source_url
        if not url:
            raise NotConfiguredError(message=MISSING_SOURCE_URL)
        problems = framework_update_check.url_refusals(url=url)
        if problems:
            raise UpdateIssueError(message="; ".join(problems), details=problems)
        crossed = crossed_tags(project=self.project, url=url, installed=self.installed, tag=self.tag)
        read = release_notes(project=self.project, url=url, tags=crossed.tags, tag=self.tag, previous=crossed.previous)
        return render_body(
            mode=self.trunk.mode,
            tag=self.tag,
            installed=self.installed,
            notes=[(name, read.notes[name]) for name in crossed.tags],
            contract=read.contract,
            question=question,
        )

    def _recorded(self, *, issue: UpdateIssue, tag: str, waiting: bool, how: str) -> Outcome:
        write_record(files=self.files, record=in_progress_record(tag=tag, number=issue.number, waiting=waiting))
        return Outcome(status=EXIT_DONE, line=LINE_IN_PROGRESS.format(tag=tag, number=issue.number, how=how))


def file_step(*, project: Project, files: ResultFiles) -> Outcome:
    """Design D4 steps 1 to 3, then (#171 design D3) the trunk's hold, then `Filing`; run under the lock. A tag the
    trunk's installer lock holds records held `rolled-back` before `make_forge`, so no wrapper is resolved and no forge
    call is made."""
    record = framework_update_check.read_record(path=files.result)
    if record is None or record.get(FIELD_STATE) != STATE_AVAILABLE:
        return Outcome(status=EXIT_DONE, line=LINE_NOTHING)
    tag = str(record[FIELD_TAG])
    trunk = read_trunk(project=project)
    if trunk.mode == framework_settings.UPDATE_MODE_OFF:
        return OFF_OUTCOME
    installed = trunk_installed_tag(project=project, trunk=trunk)
    if installed and _required_key(tag=installed) >= _required_key(tag=tag):
        return Outcome(status=EXIT_LANDED, line=LINE_LANDED.format(tag=tag))
    if tag in trunk_holds(project=project, trunk=trunk):
        write_record(files=files, record=held_record(tag=tag, reason=REASON_ROLLED_BACK))
        return Outcome(status=EXIT_HELD, line=LINE_HELD.format(tag=tag, reason=REASON_ROLLED_BACK))
    forge = make_forge(root=project.root, host=trunk.delivery.host)
    return Filing(project=project, files=files, trunk=trunk, tag=tag, installed=installed, forge=forge).run()


# --- take (design D6) -----------------------------------------------------------------------------------------------


class Taking:
    """Design D6 for the issue `number`, under the lock."""

    def __init__(self, *, project: Project, files: ResultFiles, number: int, run_id: str, host: Optional[str]) -> None:
        self.project = project
        self.files = files
        self.number = number
        self.run_id = run_id
        self.host = host

    def run(self) -> Outcome:
        trunk = read_trunk(project=self.project)
        if trunk.mode == framework_settings.UPDATE_MODE_OFF:
            return OFF_OUTCOME
        forge = make_forge(root=self.project.root, host=trunk.delivery.host)
        issue = update_issue_of(issue=forge.read_issue(number=self.number))
        if issue is None or issue.state != ISSUE_OPEN:
            return self._not_taken(reason=REASON_NOT_UPDATE_ISSUE)
        refusal = self._refusal(forge=forge, issue=issue)
        if refusal is not None:
            return refusal
        return self._take(trunk=trunk, forge=forge, issue=issue)

    def _refusal(self, *, forge: UpdateForge, issue: UpdateIssue) -> Optional[Outcome]:
        """Design D6 steps 2 and 3: the waiting label, then (#95 design D6) the needs-operator label, both before any
        list, then a lower-numbered open update issue of the tag and a live claim."""
        if issue.waiting:
            return Outcome(status=EXIT_WAITING, line=LINE_WAITING.format(number=self.number))
        if issue.needs_operator:
            return Outcome(status=EXIT_WAITING, line=LINE_WAITING_OPERATOR.format(number=self.number))
        listed = update_issues(issues=forge.list_issues(label=LABEL_UPDATE, state=ISSUE_OPEN))
        lower = _lowest(issues=[other for other in listed if other.tag == issue.tag and other.number < self.number])
        if lower is not None:
            return self._not_taken(reason=REASON_LOWER.format(lower=lower.number, tag=issue.tag))
        if forge.has_live_claim(number=self.number):
            return self._not_taken(reason=REASON_LIVE_CLAIM)
        return None

    def _take(self, *, trunk: Trunk, forge: UpdateForge, issue: UpdateIssue) -> Outcome:
        """Design D6 steps 4 to 8: the branch read, the hold, the claim, the leased push, the record."""
        branch = branch_of(tag=issue.tag)
        remote = trunk.delivery.remote
        read_tip = self._read_branch(remote=remote, branch=branch)
        tip = trunk_tip(project=self.project, trunk=trunk)
        pushed = tip if read_tip is None else self._takeover_commit(read_tip=read_tip, tip=tip)
        if forge.list_issues(label=LABEL_HOLD, state=ISSUE_OPEN):
            write_record(files=self.files, record=held_record(tag=issue.tag, reason=REASON_HOLD))
            return Outcome(status=EXIT_HELD, line=LINE_HELD.format(tag=issue.tag, reason=REASON_HOLD))
        if not forge.claim(number=self.number, run_id=self.run_id, host=self.host):
            return self._not_taken(reason=REASON_CLAIM_REFUSED)
        if not self._pushed(remote=remote, branch=branch, commit=pushed, read_tip=read_tip):
            forge.release(number=self.number, run_id=self.run_id, host=self.host)
            return self._not_taken(reason=REASON_PUSH_REFUSED.format(branch=branch))
        write_record(files=self.files, record=in_progress_record(tag=issue.tag, number=self.number, waiting=False))
        line = LINE_TAKEN if read_tip is None else LINE_TAKEN_OVER
        return Outcome(status=EXIT_DONE, line=line.format(number=self.number, branch=branch, sha=pushed))

    def _read_branch(self, *, remote: str, branch: str) -> Optional[str]:
        """Design D6 step 4: the branch's tip on the remote, fetched into the clone; None when the branch is absent."""
        tip = remote_branch_tip(project=self.project, remote=remote, branch=branch)
        if tip is None:
            return None
        ref = f"{HEADS_PREFIX}{branch}"
        self.project.git.check(arguments=[FETCH, NO_AUTO_GC, remote, ref], step=STEP_FETCH_BRANCH.format(branch=branch))
        return tip

    def _takeover_commit(self, *, read_tip: str, tip: str) -> str:
        """Design D6 step 7: the trunk's tip when the tip read is its ancestor, else the tip read itself."""
        result = self.project.git.run(arguments=[MERGE_BASE, IS_ANCESTOR, read_tip, tip], step=STEP_ANCESTRY)
        if result.returncode == ANCESTOR_YES:
            return tip
        if result.returncode == ANCESTOR_NO:
            return read_tip
        raise GitStepError(message=f"{STEP_ANCESTRY} exited {result.returncode}: {result.errors}")

    def _pushed(self, *, remote: str, branch: str, commit: str, read_tip: Optional[str]) -> bool:
        """Design D6 steps 7 and 8: the push leased on the tip read (the empty lease when the branch was absent);
        whether it was accepted. A push that is refused, fails or cannot run is not accepted."""
        ref = f"{HEADS_PREFIX}{branch}"
        lease = LEASE_FORMAT.format(ref=ref, expect="" if read_tip is None else read_tip)
        refspec = REFSPEC_FORMAT.format(source=commit, destination=ref)
        step = STEP_PUSH.format(branch=branch)
        try:
            result = self.project.git.run(arguments=[PUSH, PORCELAIN, lease, remote, refspec], step=step)
        except GitStepError as error:
            logger.warning("%s", error.message)
            return False
        flag = _push_flag(output=result.output, ref=ref)
        accepted = CREATE_ACCEPTED if read_tip is None else TAKEOVER_ACCEPTED
        if result.returncode == 0 and flag is not None and flag in accepted:
            return True
        logger.warning("%s exited %s with the flag %r: %s", step, result.returncode, flag, result.errors)
        return False

    def _not_taken(self, *, reason: str) -> Outcome:
        return Outcome(status=EXIT_NOT_TAKEN, line=LINE_NOT_TAKEN.format(number=self.number, reason=reason))


def _push_flag(*, output: bytes, ref: str) -> Optional[str]:
    """The porcelain flag of `ref`'s line (`<flag> TAB <from>:<to> TAB <summary>`), None when no line names it."""
    for line in output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines():
        fields = line.split(sep=PORCELAIN_SEPARATOR)
        if len(fields) >= 2 and fields[0] and (fields[1] == ref or fields[1].endswith(f"{REF_SEPARATOR}{ref}")):
            return fields[0][0]
    return None


# --- hold-check and labels (design D7, D8) --------------------------------------------------------------------------


def hold_check_step(*, project: Project) -> Outcome:
    """Design D7: no lock, no record; the mode at the trunk, then the open issues labelled `framework-update-hold`."""
    trunk = read_trunk(project=project)
    if trunk.mode == framework_settings.UPDATE_MODE_OFF:
        return OFF_OUTCOME
    forge = make_forge(root=project.root, host=trunk.delivery.host)
    holds = forge.list_issues(label=LABEL_HOLD, state=ISSUE_OPEN)
    if holds:
        number = min(issue.number for issue in holds)
        return Outcome(status=EXIT_HELD, line=LINE_HOLD_CHECK_HELD.format(number=number))
    return Outcome(status=EXIT_DONE, line=LINE_NO_HOLD)


def labels_step(*, project: Project) -> Outcome:
    """Design D8: no lock, no record; `label create` for each label."""
    forge = make_forge(root=project.root, host=read_delivery(root=project.root).host)
    ensure_labels(forge=forge)
    return Outcome(status=EXIT_DONE, line=LINE_LABELS)


# --- The verbs of issue #95 (its design D1, D4 to D10) --------------------------------------------------------------


class VerbStep(abc.ABC):
    """One verb of issue #95 (design D1): the project, the working tree's `delivery.*` and the forge of the wrapper
    `delivery.host` names, read when the step is made; `run` acts in every mode."""

    def __init__(self, *, project: Project) -> None:
        self.project = project
        self.delivery = read_delivery(root=project.root)
        self.forge = make_forge(root=project.root, host=self.delivery.host)

    @abc.abstractmethod
    def run(self) -> Outcome:
        """The verb's exit status and its one line."""


class ApproveStep(VerbStep):
    """Design D4, under the lock: N, else the lowest open update issue that waits for the operator, commented, then
    each label it waits by removed, then the record."""

    def __init__(self, *, project: Project, files: ResultFiles, number: Optional[int]) -> None:
        super().__init__(project=project)
        self.files = files
        self.number = number

    def run(self) -> Outcome:
        issue = target_issue(
            forge=self.forge, number=self.number, qualifies=_waits_for_operator, missing=WHAT_NONE_WAITING
        )
        carried = issue.operator_labels
        if carried:
            comment = APPROVE_COMMENT.format(tag=issue.tag, branch=branch_of(tag=issue.tag))
            self.forge.comment_issue(number=issue.number, body=comment)
            for label in carried:
                self.forge.remove_label(number=issue.number, label=label)
        write_record(files=self.files, record=in_progress_record(tag=issue.tag, number=issue.number, waiting=False))
        line = LINE_APPROVED if carried else LINE_NOTHING_WAITING
        return Outcome(status=EXIT_DONE, line=line.format(number=issue.number, tag=issue.tag))


class SkipStep(VerbStep):
    """Design D5, under the lock: N, else the lowest open update issue; its update PRs closed, its branch deleted when
    the remote has it, the skip commented, the issue closed, then the record."""

    def __init__(self, *, project: Project, files: ResultFiles, number: Optional[int]) -> None:
        super().__init__(project=project)
        self.files = files
        self.number = number

    def run(self) -> Outcome:
        issue = target_issue(forge=self.forge, number=self.number, qualifies=_any_update_issue, missing=WHAT_NONE_OPEN)
        branch = branch_of(tag=issue.tag)
        for pull_request in self.forge.open_update_prs(branch=branch):
            self.forge.close_pull_request(number=pull_request)
        if remote_branch_tip(project=self.project, remote=self.delivery.remote, branch=branch) is not None:
            self.forge.delete_branch(branch=branch)
        self.forge.comment_issue(number=issue.number, body=SKIP_COMMENT.format(tag=issue.tag))
        self.forge.close_issue(number=issue.number)
        write_record(files=self.files, record=held_record(tag=issue.tag, reason=REASON_SKIPPED))
        return Outcome(status=EXIT_DONE, line=LINE_SKIPPED.format(number=issue.number, tag=issue.tag))


def fail_comment(*, tag: str, number: int, reason: str) -> str:
    """#95 design D6 step 3: the opening sentence, `reason` alone in a fence longer than its longest backtick run, then
    the two answers."""
    fence = _fence_of(text=reason)
    closing = FAIL_CLOSING.format(number=number, branch=branch_of(tag=tag))
    lines = [FAIL_OPENING.format(tag=tag), "", fence, reason, fence, "", closing]
    return LINE_END.join(lines) + LINE_END


class FailStep(VerbStep):
    """Design D6, no lock and no record: N must be an open update issue; the labels, the needs-operator label, the
    reason commented, then the claim released with the run id and host. N stays open, its branch stays."""

    def __init__(self, *, project: Project, number: int, run_id: str, host: Optional[str], reason: str) -> None:
        super().__init__(project=project)
        self.number = number
        self.run_id = run_id
        self.host = host
        self.reason = reason

    def run(self) -> Outcome:
        issue = target_issue(forge=self.forge, number=self.number, qualifies=_any_update_issue, missing=WHAT_NONE_OPEN)
        ensure_labels(forge=self.forge)
        self.forge.add_label(number=issue.number, label=LABEL_NEEDS_OPERATOR)
        self.forge.comment_issue(
            number=issue.number, body=fail_comment(tag=issue.tag, number=issue.number, reason=self.reason)
        )
        self.forge.release(number=issue.number, run_id=self.run_id, host=self.host)
        return Outcome(status=EXIT_DONE, line=LINE_NEEDS_OPERATOR.format(number=issue.number))


class HoldStep(VerbStep):
    """Design D7, no lock, no record, no mode read: a hold already on writes nothing; else the labels, then the hold
    label on the lowest open update issue, or the hold issue created."""

    def run(self) -> Outcome:
        holds = open_labelled(forge=self.forge, label=LABEL_HOLD)
        if holds:
            return Outcome(status=EXIT_DONE, line=LINE_HOLD_CHECK_HELD.format(number=min(i.number for i in holds)))
        ensure_labels(forge=self.forge)
        lowest = _lowest(issues=open_update_issues(forge=self.forge))
        if lowest is not None:
            self.forge.add_label(number=lowest.number, label=LABEL_HOLD)
            number = lowest.number
        else:
            number = self.forge.create_issue(title=HOLD_TITLE, body=HOLD_BODY, labels=(LABEL_HOLD,))
        return Outcome(status=EXIT_DONE, line=LINE_HOLD_CHECK_HELD.format(number=number))


class ReleaseStep(VerbStep):
    """Design D7, no lock, no record, no mode read: each open hold issue closed, every other open issue carrying the
    hold label unlabelled."""

    def run(self) -> Outcome:
        holds = sorted(open_labelled(forge=self.forge, label=LABEL_HOLD), key=lambda issue: issue.number)
        if not holds:
            return Outcome(status=EXIT_DONE, line=LINE_NO_HOLD)
        for issue in holds:
            if issue.title == HOLD_TITLE:
                self.forge.close_issue(number=issue.number)
            else:
                self.forge.remove_label(number=issue.number, label=LABEL_HOLD)
        return Outcome(status=EXIT_DONE, line=LINE_RELEASED)


def _record_text(*, record: Optional[Dict[str, object]]) -> str:
    """#95 design D1: `status`'s record part: `<state> <tag>[ #<issue>][ waiting]`, or `none`."""
    if record is None:
        return STATUS_NONE
    text = STATUS_RECORD.format(state=record.get(FIELD_STATE), tag=record.get(FIELD_TAG))
    if FIELD_ISSUE in record:
        text += STATUS_RECORD_ISSUE.format(issue=record[FIELD_ISSUE])
    if record.get(FIELD_WAITING) is True:
        text += STATUS_RECORD_WAITING
    return text


class StatusStep(VerbStep):
    """Design D8, no lock, no write: the mode at the trunk after its own fetch, the holds, the lowest open update issue
    and this clone's record, on one line."""

    def run(self) -> Outcome:
        trunk = read_trunk(project=self.project)
        holds = sorted({issue.number for issue in open_labelled(forge=self.forge, label=LABEL_HOLD)})
        held = STATUS_JOINER.join(STATUS_HOLD.format(number=number) for number in holds) or STATUS_NONE
        issue = self._issue_text(issue=_lowest(issues=open_update_issues(forge=self.forge)))
        record = framework_update_check.read_record(path=self.project.result_files().result)
        line = LINE_STATUS.format(mode=trunk.mode, holds=held, issue=issue, record=_record_text(record=record))
        return Outcome(status=EXIT_DONE, line=line)

    def _issue_text(self, *, issue: Optional[UpdateIssue]) -> str:
        """`#<N> <tag> <the labels it waits by, or ready>, <claimed | unclaimed>`, or `none`."""
        if issue is None:
            return STATUS_NONE
        labels = STATUS_LABEL_JOINER.join(STATUS_OF_LABEL[label] for label in issue.operator_labels) or STATUS_READY
        claim = STATUS_CLAIMED if self.forge.has_live_claim(number=issue.number) else STATUS_UNCLAIMED
        return STATUS_ISSUE.format(number=issue.number, tag=issue.tag, labels=labels, claim=claim)


class ModeStep(VerbStep):
    """Design D9, no lock, no record: the mode already at the trunk does nothing; else the settings PR from a detached
    worktree of the trunk's tip in a temporary directory, which is removed and pruned in every case."""

    def __init__(self, *, project: Project, mode: str) -> None:
        super().__init__(project=project)
        self.mode = mode

    def run(self) -> Outcome:
        trunk = read_trunk(project=self.project)
        if trunk.mode == self.mode:
            return Outcome(status=EXIT_DONE, line=LINE_MODE_ALREADY.format(mode=self.mode))
        tip = trunk_tip(project=self.project, trunk=trunk)
        branch = MODE_BRANCH_FORMAT.format(mode=self.mode, stamp=utc_stamp())
        try:
            directory = tempfile.TemporaryDirectory(prefix=MODE_DIRECTORY_PREFIX)
        except OSError as error:
            raise WorktreeError(message=f"{STEP_SETTINGS_DIRECTORY} failed: {error.strerror or error}") from None
        try:
            number = self._settings_pull_request(
                worktree=Path(directory.name) / MODE_WORKTREE_NAME, tip=tip, branch=branch
            )
        finally:
            self._discard(directory=directory)
            self._prune()
        return Outcome(status=EXIT_DONE, line=LINE_MODE_PR.format(number=number, mode=self.mode, branch=branch))

    def _settings_pull_request(self, *, worktree: Path, tip: str, branch: str) -> int:
        """Design D9 steps 3 to 6: the detached worktree, the setting, the commit and the push, then the PR; the
        worktree is removed once added, whatever follows."""
        self.project.git.check(arguments=[WORKTREE, ADD, DETACH, str(worktree), tip], step=STEP_WORKTREE_ADD)
        try:
            framework_settings.set_value(root=worktree, key=framework_settings.KEY_UPDATE_MODE, text=self.mode)
            self._commit_and_push(worktree=worktree, branch=branch)
            return self._opened(branch=branch)
        finally:
            self._remove(worktree=worktree)

    def _opened(self, *, branch: str) -> int:
        """Design D9 step 6: the settings PR of the pushed `branch`; a create that fails names the branch it left on
        the remote (Operability) before its error goes on."""
        try:
            return self.forge.create_pull_request(
                head=branch,
                base=self.delivery.trunk,
                title=MODE_SUBJECT.format(mode=self.mode),
                body=MODE_PR_BODY.format(mode=self.mode),
            )
        except UpdateIssueError:
            logger.error(LOG_BRANCH_LEFT, branch, self.delivery.remote)
            raise

    def _commit_and_push(self, *, worktree: Path, branch: str) -> None:
        """Design D9 step 5: in the worktree, `config/framework.json` alone committed and pushed to `branch` with the
        lease that demands it be absent; the project's hooks run, bounded by `HOOKED_GIT_TIMEOUT_SECONDS`. A push not
        answered `*` raises."""
        git = GitRunner(root=worktree)
        git.check(arguments=[ADD, END_OF_OPTIONS, framework_settings.PROJECT_RELATIVE], step=STEP_SETTINGS_ADD)
        git.check(
            arguments=[COMMIT, QUIET, MESSAGE_OPTION, MODE_SUBJECT.format(mode=self.mode)],
            step=STEP_SETTINGS_COMMIT,
            timeout=HOOKED_GIT_TIMEOUT_SECONDS,
        )
        ref = f"{HEADS_PREFIX}{branch}"
        lease = LEASE_FORMAT.format(ref=ref, expect="")
        refspec = REFSPEC_FORMAT.format(source=HEAD, destination=ref)
        step = STEP_PUSH.format(branch=branch)
        result = git.run(
            arguments=[PUSH, PORCELAIN, lease, self.delivery.remote, refspec],
            step=step,
            timeout=HOOKED_GIT_TIMEOUT_SECONDS,
        )
        flag = _push_flag(output=result.output, ref=ref)
        if result.returncode != 0 or flag not in CREATE_ACCEPTED:
            raise GitStepError(message=f"{step} exited {result.returncode} with the flag {flag!r}: {result.errors}")

    def _remove(self, *, worktree: Path) -> None:
        """Design D9 step 7: `git worktree remove --force` from the project root; a failure is logged, never raised over
        the step's own error."""
        try:
            self.project.git.check(arguments=[WORKTREE, REMOVE, FORCE, str(worktree)], step=STEP_WORKTREE_REMOVE)
        except GitStepError as error:
            logger.warning("%s", error.message)

    def _discard(self, *, directory: tempfile.TemporaryDirectory[str]) -> None:
        """Design D9 step 7: the temporary directory removed; a failure is logged, never raised over the step's own
        error."""
        try:
            directory.cleanup()
        except OSError as error:
            logger.warning("%s %s could not be removed: %s", STEP_SETTINGS_DIRECTORY, directory.name, error)

    def _prune(self) -> None:
        """Design D9 step 7: `git worktree prune` from the project root, so no registration outlives the step; a
        failure is logged."""
        try:
            self.project.git.check(arguments=[WORKTREE, PRUNE], step=STEP_WORKTREE_PRUNE)
        except GitStepError as error:
            logger.warning("%s", error.message)


# --- The command line -----------------------------------------------------------------------------------------------


def _command_file(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    files = project.result_files()
    return under_lock(files=files, step=lambda: file_step(project=project, files=files))


def _command_take(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    files = project.result_files()
    taking = Taking(project=project, files=files, number=arguments.number, run_id=arguments.run_id, host=arguments.host)
    return under_lock(files=files, step=taking.run)


def _command_hold_check(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return hold_check_step(project=project)


def _command_labels(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return labels_step(project=project)


def _command_status(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return StatusStep(project=project).run()


def _command_approve(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    files = project.result_files()
    return under_lock(
        files=files, step=lambda: ApproveStep(project=project, files=files, number=arguments.number).run()
    )


def _command_skip(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    files = project.result_files()
    return under_lock(files=files, step=lambda: SkipStep(project=project, files=files, number=arguments.number).run())


def _command_hold(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return HoldStep(project=project).run()


def _command_release(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return ReleaseStep(project=project).run()


def _command_mode(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    return ModeStep(project=project, mode=arguments.mode).run()


def _command_fail(*, arguments: argparse.Namespace, project: Project) -> Outcome:
    step = FailStep(
        project=project,
        number=arguments.number,
        run_id=arguments.run_id,
        host=arguments.host,
        reason=arguments.reason,
    )
    return step.run()


def _issue_number(text: str) -> int:
    """argparse's type of the N of `take`, `approve`, `skip` and `fail`: a positive integer."""
    try:
        number = int(text)
    except ValueError:
        number = 0
    if number <= 0:
        raise argparse.ArgumentTypeError(f"{text!r} is not a positive issue number")
    return number


def _add_claimer_options(*, parser: argparse.ArgumentParser) -> None:
    """`--run-id` (required) and `--host`, passed to the claim and the release."""
    parser.add_argument(OPTION_RUN_ID, required=True, help="the claimer's run id, passed to the claim and the release")
    parser.add_argument(OPTION_HOST, default=None, help="the claimer's host, passed to the claim and the release")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROGRAM,
        description="The framework update steps of this clone: one update issue and one holder per release, and the "
        "operator's verbs that answer and steer it.",
    )
    commands = parser.add_subparsers(dest=ARGUMENT_COMMAND, required=True, metavar=COMMAND_METAVAR)
    plain = (
        (CMD_FILE, _command_file, "find, retarget or create the update issue of the check's available tag"),
        (CMD_HOLD_CHECK, _command_hold_check, "whether an open issue carries framework-update-hold"),
        (CMD_LABELS, _command_labels, "create the four labels where the forge lacks them"),
        (CMD_STATUS, _command_status, "the mode at the trunk, the holds, the update issue and this clone's record"),
        (CMD_HOLD, _command_hold, "hold every framework update on every machine"),
        (CMD_RELEASE, _command_release, "end every hold of the framework updates"),
    )
    for name, handler, help_text in plain:
        commands.add_parser(name=name, help=help_text, description=help_text).set_defaults(handler=handler)
    take_help = "claim the update issue N and push framework-update-<tag> with a lease"
    take = commands.add_parser(name=CMD_TAKE, help=take_help, description=take_help)
    take.add_argument(ARGUMENT_NUMBER, type=_issue_number, metavar=NUMBER_METAVAR, help="the update issue")
    _add_claimer_options(parser=take)
    take.set_defaults(handler=_command_take)
    answers = (
        (CMD_APPROVE, _command_approve, "approve N, else the lowest open update issue that waits for the operator"),
        (CMD_SKIP, _command_skip, "skip N, else the lowest open update issue: its release is not applied"),
    )
    for name, handler, help_text in answers:
        answer = commands.add_parser(name=name, help=help_text, description=help_text)
        answer.add_argument(
            ARGUMENT_NUMBER,
            nargs=NUMBER_OPTIONAL,
            type=_issue_number,
            default=None,
            metavar=NUMBER_METAVAR,
            help="the update issue",
        )
        answer.set_defaults(handler=handler)
    mode_help = "open a settings PR that sets update.mode at the trunk"
    mode = commands.add_parser(name=CMD_MODE, help=mode_help, description=mode_help)
    mode.add_argument(ARGUMENT_MODE, choices=framework_settings.UPDATE_MODES, help="the mode the PR sets")
    mode.set_defaults(handler=_command_mode)
    fail_help = "mark the update issue N as waiting for the operator and release the update run's claim"
    fail = commands.add_parser(name=CMD_FAIL, help=fail_help, description=fail_help)
    fail.add_argument(ARGUMENT_NUMBER, type=_issue_number, metavar=NUMBER_METAVAR, help="the update issue")
    _add_claimer_options(parser=fail)
    fail.add_argument(OPTION_REASON, required=True, help="why the update run could not finish, one line")
    fail.set_defaults(handler=_command_fail)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    """One step on the framework root of the working directory, the project root, which
    `framework_settings.framework_roots` resolves once after the arguments parse: the root a usable root record names
    (issue #182, design D9), else the working directory. Its line on standard output and its exit status. A failure,
    or a root record that names no usable root, is logged one detail per line, with no traceback, and exits
    `EXIT_ERROR`; a usage error exits `EXIT_USAGE` (argparse's own exit)."""
    arguments = _parser().parse_args(args=None if argv is None else list(argv))
    working = Path.cwd()
    try:
        roots = framework_settings.framework_roots(start=working, default=working)
        outcome = arguments.handler(arguments=arguments, project=Project(root=roots.framework))
    except NotConfiguredError as missing:
        outcome = Outcome(status=EXIT_NOT_CONFIGURED, line=LINE_NOT_CONFIGURED.format(missing=missing.message))
    except NoUpdateIssueError as absent:
        outcome = Outcome(status=EXIT_NO_UPDATE_ISSUE, line=LINE_NO_UPDATE_ISSUE.format(what=absent.message))
    except (UpdateIssueError, framework_settings.SettingsError, framework_update_check.UpdateCheckError) as error:
        for detail in error.details:
            logger.error("%s", detail)
        return EXIT_ERROR
    _emit(text=outcome.line)
    return int(outcome.status)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
