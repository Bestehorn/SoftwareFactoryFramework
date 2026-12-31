"""F:framework_update_ask (issue #95, design.md "End-to-end check"; AC-7.1, with AC-1.1, AC-2.1, AC-2.4, AC-3.1,
AC-3.4, AC-3.5, AC-3.7, AC-5.3, AC-5.4): the update steps ``framework_update_issue.py`` of two machines in ``ask``
mode, answered and steered by the operator's verbs, against this run's repository on github.com.

A module of its own, not steps of ``forge_framework_update.py``: that module's steps share state in order (#93
DL-018), its step 4 closes its newest tag's issue, which reads as a skip of that tag in the session's repository, and
it runs in ``auto``. This module runs after it in file order and reuses its machinery, written here: the module
fixture's shape, ``_invoke_together`` of ``test/forge/ephemeral.py`` with one working directory per process, and the
bounded re-list of a label's issues (#93 DL-024).

The setup, once for the module (``ask_machines``), in the session's repository ``ephemeral_repository`` and under the
session's workspace, the parent of the fixture's clone, in directories of its own:

- first, within the bounded re-list, no open issue labelled ``framework-update`` and none labelled
  ``framework-update-hold``: the one precondition the module reads of the state the modules before it leave;
- the framework source, ``update.source_url``: a local bare repository holding the three annotated release tags of
  ``RELEASES``, all newer than the other module's, pushed there from a work repository beside it; the middle tag's
  message has two paragraphs and a backtick in its first line;
- machine A, a clone made as the fixture makes its own (``prepare_clone``, then ``fetch_seed``), its local git
  configuration given the two helper entries of ``credential_helper_arguments`` and the entries of ``COMMIT_IDENTITY``
  (``user.name``, ``user.email``, ``commit.gpgSign false``), so the git the steps run, ``mode``'s commit included,
  authenticates with the clone's token and commits under the suite's identity;
- in A, on the remote's current default-branch tip, one commit of ``.claude/FRAMEWORK_COMMIT`` naming the oldest tag
  and ``config/framework.json`` with ``delivery.host`` ``github``, ``delivery.trunk`` the default branch,
  ``update.mode`` ``ask`` and ``update.source_url``, pushed from A; machine B, made the same way after the push and
  asserted to be at that commit, so its working tree names the GitHub wrapper;
- A's result file ``available <middle tag>``, in the check's form (JSON, an indent of 2, a closing LF).

A step starts the script as ``sys.executable -X sff_test_marker <script> ...`` in its machine's clone, ``<script>``
this checkout's ``src/payload/scripts/framework_update_issue.py``, through ``_invoke_together``. A take or a fail names
its machine as the claimer, ``--run-id forge-ask-run-a --host forge-ask-host-a`` in A and ``forge-ask-run-b`` /
``forge-ask-host-b`` in B. The test's own forge reads and writes go through ``ephemeral_repository.wrapper``, its git
through each machine's runner. What the steps print, record, comment and leave on the forge is this module's own
literals (design D1, D3 to D9), never read from the code under test; a comment the wrapper posts ends with a blank line
and ``<!-- software-factory-framework -->`` (issue #97).

The steps, one test each, in file order, each on the state the one before left; N is the one open update issue,
``Framework update to <middle tag>``:

1. ``test_ask_mode_files_the_question``: ``file`` in A exits 0 ``in-progress <middle>: issue #N (created)``; N carries
   ``framework-update`` and ``framework-update-awaiting-approval``; its body opens with the provenance lines, has no
   ``## Ask``, and holds, before ``## Releases crossed``, a ``## Question`` of the question line (the tag, its branch,
   the first line of its message in a code span longer than its longest backtick run, the oldest tag) and the three
   answers; A's record is ``in-progress`` N, waiting.
2. ``test_waiting_issue_is_not_taken``: ``take N`` in A exits 17 ``waiting #N: framework-update-awaiting-approval``,
   A's result file unchanged; ``claim-check N`` exits 3; ``framework-update-<middle>`` is absent.
3. ``test_approve_from_the_other_machine``: ``approve`` in B exits 0 ``approved #N: <middle> is ordinary backlog``; N
   carries ``framework-update`` alone; the approval comment is listed; B's record is ``in-progress`` N, not waiting.
4. ``test_approved_issue_becomes_a_pr``: ``take N`` in A exits 0 ``taken #N: framework-update-<middle> at <trunk
   tip>``, the branch at the trunk's tip; the test commits on it in A (``push_branch``), pushes, and opens its PR with
   ``create-pr --base``; B's result file ``available <newest tag>``, ``file`` in B exits 0 ``in-progress <middle>:
   issue #N (waiting for its PR)``, B's record is ``in-progress`` N with the middle tag, and N's title is unchanged.
5. ``test_status_names_mode_hold_issue_and_record``: ``status`` in A exits 0 ``mode ask at the trunk; hold none;
   update issue #N <middle> ready, claimed; record in-progress <middle> #N``.
6. ``test_mode_opens_a_settings_pr``: ``mode ask`` in A exits 0 ``update.mode is already ask at the trunk; nothing to
   change``; ``mode auto`` exits 0 ``settings PR #<P>: update.mode auto on settings-update-mode-auto-<stamp>; it takes
   effect when it merges``; P is open from that branch to the default branch; the branch's one commit, on the trunk's
   tip, changes ``config/framework.json`` alone, to ``update.mode`` ``auto``; the trunk is still the setup commit,
   ``ask``; A's ``git worktree list`` names A's clone alone. In a ``finally`` the test closes P and deletes its branch.
7. ``test_hold_and_release_on_the_update_issue``: ``hold`` in B exits 0 ``held: issue #N carries
   framework-update-hold``; ``hold-check`` in A exits 11 with that line; ``release`` in B exits 0 ``released: no open
   issue carries framework-update-hold``; N lacks the hold label; ``hold-check`` in A exits 0 ``no hold``.
8. ``test_failed_update_waits_for_the_operator``: ``fail N --run-id <A's> --host <A's> --reason <text>`` in A exits 0
   ``needs the operator #N: framework-update-needs-operator, the claim released``; N is open, carries
   ``framework-update-needs-operator``, and a comment holds the opening sentence, the reason alone between two equal
   backtick fences of at least three, and the closing sentence, in that order; ``claim-check N`` exits 3; the branch is
   present; ``take N`` in B exits 17 ``waiting #N: framework-update-needs-operator``, B's result file unchanged.
9. ``test_skip_closes_pr_branch_and_issue``: step 4's PR, the one open PR of ``framework-update-<middle>``; ``skip N``
   in B exits 0 ``skipped #N: <middle> will not be applied``; that PR is closed, the branch absent (``git ls-remote
   --exit-code`` exits 2), N closed with the skip comment listed; B's record is ``held`` ``skipped``.
10. ``test_hold_without_update_issue``: ``hold`` in A exits 0 naming the issue it created, the one open hold issue
    ``Framework updates held``, labelled ``framework-update-hold`` alone, its body opening with the three provenance
    lines; ``hold-check`` in A exits 11 naming it; ``release`` in A exits 0 with the released line and closes it, which
    a ``finally`` does when ``release`` did not; ``hold-check`` in A exits 0 ``no hold``.

Every read of a label's list waits for what it expects: it lists again every ``LIST_PAUSE_SECONDS`` until
``LIST_DEADLINE_SECONDS`` after its first list, because github.com's list left just-changed issues out for a while
(#93 DL-024), and a list that never settles fails naming every issue of the repository. The verbs that read a label's
list after a write of that label wait for it first: ``approve`` (step 3: N in the open ``framework-update`` list), step
7's ``hold-check``s and ``release`` (N in, then out of, the open hold list), step 10's ``hold`` (no open
``framework-update`` issue), ``hold-check`` and ``release`` (the hold issue in, then out of, the open hold list). The
verbs that read the update PRs of the branch after the test opened one, ``file`` in B (step 4) and ``skip`` (step 9),
wait the same way for that PR in ``list-prs --head framework-update-<middle>``. Every comment read waits, every
``COMMENT_PAUSE_SECONDS`` until ``COMMENT_DEADLINE_SECONDS`` pass, for the comment it expects.

Every issue, label, branch and PR lives in the run's repository, which the session's teardown deletes. The module
leaves no open update issue (step 9 closes N) and no hold (steps 7 and 10); nothing is pushed to the default branch
but the setup commit, which holds nothing under ``.github/workflows/`` (``fetch_seed`` asserts it of B's checkout), so
neither PR runs a workflow. Nothing here runs locally: the forge job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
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

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005 of #10).
SUPPORT_MODULE = "forge_ephemeral"

# The update steps (design D1): the script, under the checkout; the interpreter option that marks the forge suite's
# run; the steps and their options; the exit statuses this module reads.
SCRIPT_PARTS = ("src", "payload", "scripts", "framework_update_issue.py")
INTERPRETER_OPTION = "-X"
TEST_MARKER_OPTION = "sff_test_marker"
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
EXIT_DONE = 0
EXIT_HELD = 11
EXIT_WAITING = 17

# The modes and the labels (design D1, D6; #93 D8).
MODE_ASK = "ask"
MODE_AUTO = "auto"
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_AWAITING_APPROVAL = "framework-update-awaiting-approval"
LABEL_NEEDS_OPERATOR = "framework-update-needs-operator"

# The lines the steps print (design D1; #93 D2).
LINE_IN_PROGRESS = "in-progress {tag}: issue #{number} ({how})"
HOW_CREATED = "created"
HOW_WAITING_PR = "waiting for its PR"
LINE_WAITING = "waiting #{number}: {label}"
LINE_TAKEN = "taken #{number}: {branch} at {sha}"
LINE_APPROVED = "approved #{number}: {tag} is ordinary backlog"
LINE_SKIPPED = "skipped #{number}: {tag} will not be applied"
LINE_FAILED = f"needs the operator #{{number}}: {LABEL_NEEDS_OPERATOR}, the claim released"
LINE_HOLD_HELD = f"held: issue #{{number}} carries {LABEL_HOLD}"
LINE_NO_HOLD = "no hold"
LINE_RELEASED = f"released: no open issue carries {LABEL_HOLD}"
LINE_STATUS = "mode {mode} at the trunk; hold {hold}; update issue {issue}; record {record}"
STATUS_NONE = "none"
STATUS_ISSUE = "#{number} {tag} {readiness}, {claim}"
STATUS_READY = "ready"
STATUS_CLAIMED = "claimed"
STATUS_RECORD = "{state} {tag} #{number}"
LINE_MODE_ALREADY = "update.mode is already {mode} at the trunk; nothing to change"
# Design D9 step 2: the settings branch `settings-update-mode-<m>-<UTC stamp>`, the stamp `%Y%m%dT%H%M%SZ`.
GROUP_NUMBER = "number"
GROUP_BRANCH = "branch"
MODE_BRANCH_PREFIX = "settings-update-mode-"
MODE_STAMP_PATTERN = r"[0-9]{8}T[0-9]{6}Z"
LINE_MODE_PR = re.compile(
    pattern=r"^settings PR #(?P<number>[1-9][0-9]*): update\.mode "
    + re.escape(pattern=MODE_AUTO)
    + r" on (?P<branch>"
    + re.escape(pattern=MODE_BRANCH_PREFIX + MODE_AUTO + "-")
    + MODE_STAMP_PATTERN
    + r"); it takes effect when it merges$"
)

# The update issue, its branch and its body (design D3; #93 D5).
TITLE_FORMAT = "Framework update to {tag}"
BRANCH_FORMAT = "framework-update-{tag}"
HEADS_PREFIX = "refs/heads/"
TAGS_PREFIX = "refs/tags/"
PROVENANCE_LINES = (
    "Origin: framework-release",
    "Subject: process",
    f"Filing-rationale: HUMAN-REQUEST — update.mode {MODE_ASK} files one issue per framework release",
)
ASK_HEADING = "## Ask"
QUESTION_HEADING = "## Question"
RELEASES_HEADING = "## Releases crossed"
QUESTION_LINE = (
    "Apply framework release {tag} to this project, on the branch {branch}? Its notes open with {span}; the trunk has "
    "{installed}."
)
QUESTION_ANSWERS = (
    "- `/framework-update approve` (Recommended): the next free worker applies it and opens its PR.",
    "- `/framework-update skip`: this release is not applied; a newer release opens a new update issue.",
    "- `/framework-update mode auto`: approve it, and apply every later release without asking (a settings PR).",
)
#: Design D3: the code span's backtick string is one longer than the line's longest backtick run, one space inside
#: each end.
SPAN_CHARACTER = "`"
SPAN_FORMAT = "{fence} {text} {fence}"
BACKTICK_RUN = re.compile(pattern=r"`+")

# The comments the steps post (design D4, D5, D6) and the reason this module's fail gives: one line, no single quote.
APPROVE_COMMENT = (
    "Approved with `/framework-update approve`: the update to {tag} is ordinary backlog; the next free worker takes it "
    "on the branch framework-update-{tag}."
)
SKIP_COMMENT = (
    "Skipped with `/framework-update skip`: release {tag} is not applied here; a newer release opens a new update "
    "issue."
)
FAIL_OPENING = "The update to {tag} could not be finished and waits for the operator."
FAIL_CLOSING = (
    "`/framework-update approve {number}` lets a worker take it again on framework-update-{tag}; `/framework-update "
    "skip {number}` skips the release."
)
FAIL_REASON = "The forge suite stops the update run of v2026.02.02 here on purpose"
#: #93 D5's fence: a run of backticks longer than the text's longest run, at least three long.
FENCE_CHARACTER = "`"
MINIMUM_FENCE = 3
FENCED_LINES = 3
# Issue #97 design.md D1: the comment marker the wrapper ends every comment it writes with, after a blank line.
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"

# The hold issue `hold` creates when no update issue is open (design D7).
HOLD_ISSUE_TITLE = "Framework updates held"
HOLD_PROVENANCE_LINES = (
    "Origin: human-request",
    "Subject: process",
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until /framework-update "
    "release",
)

# The check's result file and its records (design D10; framework_update_check.py "THE CALL CONTRACT").
RESULT_FILENAME = "framework-update.json"
FIELD_STATE = "state"
FIELD_TAG = "tag"
FIELD_INSTALLED = "installed"
FIELD_REASON = "reason"
FIELD_ISSUE = "issue"
FIELD_WAITING = "waiting_for_approval"
STATE_AVAILABLE = "available"
STATE_HELD = "held"
STATE_IN_PROGRESS = "in-progress"
REASON_SKIPPED = "skipped"
JSON_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"

# The releases, all newer than forge_framework_update.py's: the oldest is the trunk's installed tag, the middle one the
# update issue's, the newest the one B's file reads while the update PR is open. Each message is its paragraphs, one
# `-m` each; the middle one's first line holds a backtick run, so its code span is two backticks long.
OLDEST_TAG = "v2026.02.01"
MIDDLE_TAG = "v2026.02.02"
NEWEST_TAG = "v2026.02.03"
MIDDLE_FIRST_LINE = "Release v2026.02.02: the `ask` release the operator approves in the forge suite."
RELEASES: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    (OLDEST_TAG, ("Release v2026.02.01: the release the ask-mode trunk has installed.",)),
    (MIDDLE_TAG, (MIDDLE_FIRST_LINE, "Its second paragraph stays out of the question.")),
    (NEWEST_TAG, ("Release v2026.02.03: the release filed while the update PR is open.",)),
)
SOURCE_DIRECTORY = "framework-update-ask-source.git"
SOURCE_WORK_DIRECTORY = "framework-update-ask-source-work"
SOURCE_COMMIT_MESSAGE = "The framework whose releases the forge suite's ask-mode steps follow"

# The setup commit: the trunk's marker (#93 D4 step 3: the third field of its first line is the tag) and the project
# settings file (framework_settings.py ``PROJECT_FILE``, its namespaces and members).
MARKER_FILE = Path(".claude") / "FRAMEWORK_COMMIT"
MARKER_LINE = "{sha} {date} {tag}" + LINE_END
MARKER_SHA = "6" * 40
MARKER_DATE = "2026-02-01"
PROJECT_FILE = Path("config") / "framework.json"
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_UPDATE = "update"
MEMBER_HOST = "host"
MEMBER_TRUNK = "trunk"
MEMBER_MODE = "mode"
MEMBER_SOURCE_URL = "source_url"
HOST_GITHUB = "github"
SETUP_COMMIT_MESSAGE = "Set the framework marker and the ask-mode settings of the forge suite's update steps"

# The test's own update PR of step 4 (``create-pr``).
UPDATE_PR_TITLE = "The forge suite's update PR of {branch}"
UPDATE_PR_BODY = "Refs #{number}: the forge suite's commit on {branch}."


@dataclass(frozen=True)
class MachineSpec:
    """One machine of the check before it exists: its name in messages, its clone's directory under the workspace,
    and the claimer its takes and its fail name."""

    name: str
    directory: str
    host: str
    run_id: str


MACHINE_A = MachineSpec(name="A", directory="framework-update-ask-a", host="forge-ask-host-a", run_id="forge-ask-run-a")
MACHINE_B = MachineSpec(name="B", directory="framework-update-ask-b", host="forge-ask-host-b", run_id="forge-ask-run-b")

# The product wrapper's subcommands and records this module sends (src/payload/scripts/github_api/commands/).
CMD_CALL = "call"
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
CMD_UPDATE_ISSUE = "update-issue"
CMD_CLAIM_CHECK = "claim-check"
CMD_GET_PR = "get-pr"
CMD_LIST_PRS = "list-prs"
CMD_DELETE_REMOTE_BRANCH = "delete-remote-branch"
GROUP_ISSUE = "issue"
VERB_LIST = "list"
#: docs/api-reference/github/rest/pulls.md "Update a pull request": ``state`` "one of: ``open``, ``closed``".
OPERATION_UPDATE_PULL = "pulls/update"
PARAMETER_PULL_NUMBER = "pull_number"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_HEAD = "--head"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
FIELD_ASSIGNMENT = "="
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"
WRAPPER_EXIT_OK = 0
#: ``claim-check``'s exits (issue #101): 0 claimed, 3 open and unclaimed.
CLAIM_CHECK_CLAIMED = 0
CLAIM_CHECK_UNCLAIMED = 3
CLAIM_CHECK_EXITS = (CLAIM_CHECK_CLAIMED, CLAIM_CHECK_UNCLAIMED)

# The fields of the printed records: an issue, a label, an issue comment, a pull request (docs.github.com "Get an
# issue", "List issue comments", "Get a pull request").
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_NAME = "name"
FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_REF = "ref"

# The bounded re-read of an issue's comments until the expected one is listed; GitHub gives no figure for how soon a
# created comment is listed, so the deadline is this module's own bound, as forge_framework_update.py's.
COMMENT_PAUSE_SECONDS = 2.0
COMMENT_DEADLINE_SECONDS = 120.0
#: #93 DL-024: github.com's list of a label left just-created issues out (CI run 51536975747), so every list read waits
#: for what it expects: listed again this long apart, until this long after the first list.
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0

# git (git-scm.com/docs: git-tag, git-config, git-ls-remote, git-fetch, git-show, git-diff, git-worktree).
GIT_EXIT_OK = 0
#: ``git ls-remote --exit-code``: "Exit with status "2" when no matching refs are found".
LS_REMOTE_NOT_FOUND = 2
GIT_INIT = "init"
GIT_BARE_OPTION = "--bare"
GIT_COMMIT = "commit"
GIT_ALLOW_EMPTY_OPTION = "--allow-empty"
GIT_MESSAGE_OPTION = "-m"
GIT_TAG = "tag"
GIT_ANNOTATE_OPTION = "-a"
GIT_PUSH = "push"
GIT_TAGS_OPTION = "--tags"
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"
GIT_CONFIG = "config"
GIT_CONFIG_ADD_OPTION = "--add"
GIT_LS_REMOTE = "ls-remote"
GIT_EXIT_CODE_OPTION = "--exit-code"
GIT_FETCH = "fetch"
GIT_NO_AUTO_GC_OPTION = "--no-auto-gc"
FETCH_HEAD = "FETCH_HEAD"
GIT_SHOW = "show"
BLOB_FORMAT = "{revision}:{path}"
PARENT_FORMAT = "{revision}^"
GIT_DIFF = "diff"
GIT_NAME_ONLY_OPTION = "--name-only"
GIT_WORKTREE = "worktree"
GIT_PORCELAIN_OPTION = "--porcelain"
#: ``git worktree list --porcelain``: each worktree's record opens with ``worktree <path>``.
WORKTREE_LINE_PREFIX = "worktree "
#: The field separator of ``ls-remote``'s lines.
FIELD_SEPARATOR = "\t"
CONFIG_OPTION = "-c"
#: No signing for the source's annotated tags, as ``COMMIT_IDENTITY`` turns commit signing off (DL-003 of issue #10).
TAG_UNSIGNED = "tag.gpgSign=false"
ARGUMENT_SEPARATOR = " "


@dataclass(frozen=True)
class Machine:
    """One machine of the check: its name in messages, its clone, the git runner bound to the clone, its result file
    in the clone's git directory, and the claimer its takes and its fail name."""

    name: str
    clone: Path
    git: Any
    result: Path
    host: str
    run_id: str

    @property
    def claimer(self) -> List[str]:
        """``--run-id <run id> --host <host>``, a take's or a fail's claimer options."""
        return [OPTION_RUN_ID, self.run_id, OPTION_HOST, self.host]


@dataclass(frozen=True)
class AskMachines:
    """What ``ask_machines`` made: the two machines and the setup commit both are at, the trunk's tip."""

    a: Machine
    b: Machine
    setup_sha: str


def _support() -> ModuleType:
    """The forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load (DL-005)."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """``arguments`` as one line, for an assertion's message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _printed(*, invocation: Any) -> str:
    """What an invocation answered, for an assertion's message: its exit code and both streams."""
    return f"exit {invocation.returncode}\nstandard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"


def _title() -> str:
    return TITLE_FORMAT.format(tag=MIDDLE_TAG)


def _branch() -> str:
    return BRANCH_FORMAT.format(tag=MIDDLE_TAG)


def _branch_ref() -> str:
    return HEADS_PREFIX + _branch()


def _marked(*, text: str) -> str:
    """``text`` as the wrapper stores a comment it posts: a blank line and the comment marker after it."""
    return text + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER


def _longest_backtick_run(*, text: str) -> int:
    return max((len(run) for run in BACKTICK_RUN.findall(string=text)), default=0)


def _code_span(*, text: str) -> str:
    """Design D3: ``text`` as an inline code span, its backtick string one longer than its longest backtick run, one
    space inside each end."""
    fence = SPAN_CHARACTER * (_longest_backtick_run(text=text) + 1)
    return SPAN_FORMAT.format(fence=fence, text=text)


# ---------------------------------------------------------------------------------------------------------------------
# git in a machine's clone or the framework source's work repository
# ---------------------------------------------------------------------------------------------------------------------


def _git(*, git: Any, arguments: Sequence[str], authenticated: bool = False) -> Any:
    """The ``Invocation`` of ``git`` (a ``SubprocessGitRunner``) run with ``arguments``; an exit other than 0 fails."""
    invocation = git.run(arguments=list(arguments), authenticated=authenticated)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation


def _revision(*, git: Any, revision: str) -> str:
    """The commit ``revision`` names in the repository ``git`` is bound to."""
    return str(_git(git=git, arguments=[GIT_REV_PARSE, revision]).stdout).strip()


def _remote_tip(*, machine: Machine, ref: str) -> Optional[str]:
    """The tip of ``ref`` on the run's repository, ``git ls-remote --exit-code origin <ref>`` in ``machine``'s clone;
    ``None`` when it exits 2 (no such ref). Any other exit, or a listing without exactly one line of ``ref``, fails."""
    arguments = [GIT_LS_REMOTE, GIT_EXIT_CODE_OPTION, _support().ORIGIN_REMOTE, ref]
    listed = machine.git.run(arguments=arguments, authenticated=True)
    if listed.returncode == LS_REMOTE_NOT_FOUND:
        return None
    assert listed.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` in machine {machine.name} exited neither {GIT_EXIT_OK} nor "
        f"{LS_REMOTE_NOT_FOUND}: {_printed(invocation=listed)}"
    )
    rows = [line.split(sep=FIELD_SEPARATOR) for line in listed.stdout.splitlines()]
    tips = [fields[0] for fields in rows if fields[1:] == [ref]]
    assert len(tips) == 1, f"`git {_command(arguments=arguments)}` listed {listed.stdout!r}, not one line of {ref}"
    return tips[0]


def _tag_arguments(*, tag: str, paragraphs: Sequence[str]) -> List[str]:
    """``git -c tag.gpgSign=false tag -a <tag> -m <paragraph> ...``: one ``-m`` per paragraph, which git joins with a
    blank line."""
    messages = [part for paragraph in paragraphs for part in (GIT_MESSAGE_OPTION, paragraph)]
    return [CONFIG_OPTION, TAG_UNSIGNED, GIT_TAG, GIT_ANNOTATE_OPTION, tag, *messages]


def _framework_source(*, workspace: Path) -> str:
    """The framework source under ``workspace``: a work repository with one empty commit and the annotated tags of
    ``RELEASES``, pushed with ``--tags`` into a new bare repository beside it, whose listing is asserted to hold every
    tag. Answers the bare repository's path in forward-slash form, ``update.source_url``."""
    support = _support()
    work = workspace / SOURCE_WORK_DIRECTORY
    work.mkdir()
    git = support.SubprocessGitRunner(clone=work)
    _git(git=git, arguments=[GIT_INIT])
    _git(git=git, arguments=[GIT_COMMIT, GIT_ALLOW_EMPTY_OPTION, GIT_MESSAGE_OPTION, SOURCE_COMMIT_MESSAGE])
    for tag, paragraphs in RELEASES:
        _git(git=git, arguments=_tag_arguments(tag=tag, paragraphs=paragraphs))
    source = (workspace / SOURCE_DIRECTORY).as_posix()
    _git(git=git, arguments=[GIT_INIT, GIT_BARE_OPTION, source])
    _git(git=git, arguments=[GIT_PUSH, source, GIT_TAGS_OPTION])
    listed = str(_git(git=git, arguments=[GIT_LS_REMOTE, GIT_TAGS_OPTION, source]).stdout)
    missing = [tag for tag, _ in RELEASES if TAGS_PREFIX + tag not in listed]
    assert not missing, f"the framework source {source} lists no {missing}: {listed!r}"
    logger.info("The framework source %s holds the tags %s", source, [tag for tag, _ in RELEASES])
    return source


def _add_config_entries(*, git: Any, options: Sequence[str], what: str) -> None:
    """Each ``-c <key>=<value>`` option of ``options``, in order, added to the clone's local git configuration with
    ``git config --add <key> <value>``; ``options`` that are not such pairs fail, naming ``what`` gave them."""
    support = _support()
    flags, assignments = list(options[0::2]), list(options[1::2])
    assert options and len(flags) == len(assignments) and set(flags) == {CONFIG_OPTION}, (
        f"{what} gave {len(options)} arguments, not `{CONFIG_OPTION} <key>=<value>` options"
    )
    for assignment in assignments:
        key, separator, value = assignment.partition(support.CONFIG_ASSIGNMENT)
        assert separator and key, f"an option of {what} is no `<key>=<value>`: {key!r}"
        _git(git=git, arguments=[GIT_CONFIG, GIT_CONFIG_ADD_OPTION, key, value])


def _machine(*, repository: Any, token: str, workspace: Path, spec: MachineSpec) -> Machine:
    """``spec``'s machine: its clone under ``workspace`` prepared as the fixture prepares its own (``prepare_clone``),
    its local git configuration given the helper entries of ``credential_helper_arguments``, then those of
    ``COMMIT_IDENTITY``, so the script's own git authenticates and commits as the suite does; then ``fetch_seed``: an
    authenticated fetch and a checkout of the default branch at the remote's current tip, whose tree is asserted to
    hold nothing under ``.github/workflows/``. Its result file is in its git directory, as ``git rev-parse
    --path-format=absolute --git-common-dir`` names it."""
    support = _support()
    clone = workspace / spec.directory
    git = support.SubprocessGitRunner(clone=clone)
    support.prepare_clone(clone=clone, token=token, name=repository.name, git=git)
    helper = support.credential_helper_arguments(clone=clone)
    _add_config_entries(git=git, options=helper, what="credential_helper_arguments")
    _add_config_entries(git=git, options=support.COMMIT_IDENTITY, what="COMMIT_IDENTITY")
    support.fetch_seed(git=git, default_branch=repository.default_branch)
    common = Path(str(_git(git=git, arguments=list(support.GIT_COMMON_DIR_ARGUMENTS)).stdout).strip())
    return Machine(
        name=spec.name,
        clone=clone,
        git=git,
        result=common / RESULT_FILENAME,
        host=spec.host,
        run_id=spec.run_id,
    )


def _write_text(*, path: Path, text: str) -> None:
    """``text`` as UTF-8 bytes at ``path``, its parent directories created."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def _settings_text(*, default_branch: str, source_url: str) -> str:
    """``config/framework.json``: ``delivery.host`` ``github`` and ``delivery.trunk`` ``default_branch``,
    ``update.mode`` ``ask`` and ``update.source_url`` ``source_url``."""
    document = {
        NAMESPACE_DELIVERY: {MEMBER_HOST: HOST_GITHUB, MEMBER_TRUNK: default_branch},
        NAMESPACE_UPDATE: {MEMBER_MODE: MODE_ASK, MEMBER_SOURCE_URL: source_url},
    }
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_END


def _setup_commit(*, machine: Machine, default_branch: str, source_url: str) -> str:
    """The setup commit, made in ``machine``'s clone on the default branch it has checked out and pushed from there:
    the marker naming ``OLDEST_TAG`` and the settings file, added by name, never with ``git add -A``. Answers its
    SHA."""
    marker = MARKER_LINE.format(sha=MARKER_SHA, date=MARKER_DATE, tag=OLDEST_TAG)
    _write_text(path=machine.clone / MARKER_FILE, text=marker)
    settings = _settings_text(default_branch=default_branch, source_url=source_url)
    _write_text(path=machine.clone / PROJECT_FILE, text=settings)
    paths = [MARKER_FILE.as_posix(), PROJECT_FILE.as_posix()]
    _git(git=machine.git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, *paths])
    _git(git=machine.git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, SETUP_COMMIT_MESSAGE])
    sha = _revision(git=machine.git, revision=HEAD)
    _git(git=machine.git, arguments=[GIT_PUSH, _support().ORIGIN_REMOTE, default_branch], authenticated=True)
    logger.info("Machine %s pushed the setup commit %s to %s", machine.name, sha, default_branch)
    return sha


def _mode_at(*, machine: Machine, revision: str) -> Any:
    """``update.mode`` of ``config/framework.json`` at ``revision`` of ``machine``'s clone (``git show``)."""
    blob = BLOB_FORMAT.format(revision=revision, path=PROJECT_FILE.as_posix())
    shown = _git(git=machine.git, arguments=[GIT_SHOW, blob])
    document = json.loads(s=str(shown.stdout))
    assert isinstance(document, dict) and isinstance(document.get(NAMESPACE_UPDATE), dict), (
        f"{PROJECT_FILE.as_posix()} at {revision} holds no `{NAMESPACE_UPDATE}` object: {document!r}"
    )
    return document[NAMESPACE_UPDATE].get(MEMBER_MODE)


def _worktrees(*, machine: Machine) -> List[Path]:
    """The worktrees of ``machine``'s clone, as ``git worktree list --porcelain`` names them, resolved."""
    listed = _git(git=machine.git, arguments=[GIT_WORKTREE, VERB_LIST, GIT_PORCELAIN_OPTION])
    return [
        Path(line[len(WORKTREE_LINE_PREFIX) :]).resolve()
        for line in str(listed.stdout).splitlines()
        if line.startswith(WORKTREE_LINE_PREFIX)
    ]


# ---------------------------------------------------------------------------------------------------------------------
# The result files (design D10)
# ---------------------------------------------------------------------------------------------------------------------


def _available_record(*, tag: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: tag, FIELD_INSTALLED: OLDEST_TAG}


def _in_progress_record(*, number: int, waiting: bool) -> Dict[str, object]:
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: MIDDLE_TAG, FIELD_ISSUE: number, FIELD_WAITING: waiting}


def _held_record(*, reason: str) -> Dict[str, object]:
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: MIDDLE_TAG, FIELD_REASON: reason}


def _write_record(*, machine: Machine, record: Mapping[str, object]) -> None:
    """``record`` as ``machine``'s result file, in the check's form: JSON, an indent of 2 and a closing LF."""
    data = json.dumps(obj=dict(record), indent=JSON_INDENT) + LINE_END
    machine.result.write_bytes(data=data.encode(encoding=TEXT_ENCODING))


def _read_record(*, machine: Machine) -> Any:
    """``machine``'s result file, read as JSON; a missing file fails."""
    assert machine.result.is_file(), f"machine {machine.name} has no result file {machine.result}"
    return json.loads(s=machine.result.read_text(encoding=TEXT_ENCODING))


def _assert_record(*, machine: Machine, expected: Mapping[str, object]) -> None:
    record = _read_record(machine=machine)
    assert record == dict(expected), f"machine {machine.name}'s result file holds {record}, not {dict(expected)}"


def _result_bytes(*, machine: Machine) -> Optional[bytes]:
    """``machine``'s result file's bytes, or ``None`` when it has none."""
    return machine.result.read_bytes() if machine.result.is_file() else None


# ---------------------------------------------------------------------------------------------------------------------
# The steps, started through the support module (#93 DL-019)
# ---------------------------------------------------------------------------------------------------------------------


def _script() -> Path:
    """This checkout's ``src/payload/scripts/framework_update_issue.py``, an absolute path built from ``CHECKOUT``;
    a script that is not a file fails."""
    script = _support().CHECKOUT.joinpath(*SCRIPT_PARTS)
    assert script.is_file(), f"the update steps {script} are not a file"
    return script


def _run_steps(*, runs: Sequence[Tuple[Machine, Sequence[str]]]) -> List[Any]:
    """The ``Invocation`` of each of ``runs``, in their order: the script started with the arguments of each, as
    ``sys.executable -X sff_test_marker <script> <arguments>``, in its machine's clone, every process started before
    the first is waited for (``_invoke_together`` with one working directory per process), each stream read as
    ``run_together`` reads it (``_as_text``)."""
    support = _support()
    script = str(_script())
    argv_lists = [[sys.executable, INTERPRETER_OPTION, TEST_MARKER_OPTION, script, *arguments] for _, arguments in runs]
    completed = support._invoke_together(
        argv_lists=argv_lists, directory=None, directories=[machine.clone for machine, _ in runs]
    )
    answers = [
        support.Invocation(
            returncode=answer.returncode,
            stdout=support._as_text(data=answer.stdout),
            stderr=support._as_text(data=answer.stderr),
        )
        for answer in completed
    ]
    for (machine, arguments), answer in zip(runs, answers):
        logger.info(
            "Machine %s: `%s` exited %s: %s",
            machine.name,
            _command(arguments=arguments),
            answer.returncode,
            answer.stdout.strip(),
        )
    return answers


def _step(*, machine: Machine, arguments: Sequence[str]) -> Any:
    """The ``Invocation`` of one step of ``machine`` (``_run_steps`` of one run)."""
    (answer,) = _run_steps(runs=[(machine, arguments)])
    return answer


def _line(*, machine: Machine, invocation: Any) -> str:
    """The one line a step printed on standard output; any other count fails."""
    lines = invocation.stdout.splitlines()
    assert len(lines) == 1, (
        f"machine {machine.name}'s step printed {len(lines)} lines, not one: {_printed(invocation=invocation)}"
    )
    return str(lines[0])


def _assert_exit(*, machine: Machine, invocation: Any, status: int) -> None:
    """A step of ``machine`` exited ``status``."""
    assert invocation.returncode == status, (
        f"machine {machine.name}'s step did not exit {status}: {_printed(invocation=invocation)}"
    )


def _assert_step(*, machine: Machine, invocation: Any, status: int, line: str) -> None:
    """A step of ``machine`` exited ``status`` and printed exactly ``line``."""
    _assert_exit(machine=machine, invocation=invocation, status=status)
    printed = _line(machine=machine, invocation=invocation)
    assert printed == line, f"machine {machine.name}'s step printed {printed!r}, not {line!r}"


def _take_arguments(*, number: int, machine: Machine) -> List[str]:
    """``take <number> --run-id <run id> --host <host>`` of ``machine``."""
    return [STEP_TAKE, str(number), *machine.claimer]


# ---------------------------------------------------------------------------------------------------------------------
# The forge, through the product wrapper in the fixture's clone
# ---------------------------------------------------------------------------------------------------------------------


def _run(*, repository: Any, arguments: Sequence[str]) -> Any:
    return repository.wrapper.run(arguments=list(arguments))


def _answer(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``; an exit other than 0 fails the test."""
    invocation = _run(repository=repository, arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation.json()


def _record(*, repository: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, repository: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product wrapper printed for ``arguments``."""
    answer = _answer(repository=repository, arguments=arguments)
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _number(*, issue: Mapping[str, Any]) -> int:
    number = issue.get(FIELD_NUMBER)
    assert isinstance(number, int), f"a record without an integer {FIELD_NUMBER}: {issue}"
    return number


def _label_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The names of an issue's labels, sorted."""
    return sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS])


def _shown(*, issues: Sequence[Mapping[str, Any]]) -> List[Tuple[Any, Any]]:
    """Each issue's number and title, for an assertion's message."""
    return [(issue.get(FIELD_NUMBER), issue.get(FIELD_TITLE)) for issue in issues]


def _issue(*, repository: Any, number: int) -> Mapping[str, Any]:
    """``get-issue <number>``: the issue as the wrapper prints it."""
    return _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])


def _labelled_issues(*, repository: Any, label: str, state: str) -> List[Mapping[str, Any]]:
    """``issue list --state <state> --labels <label>``: every page, pull requests left out."""
    return _records(
        repository=repository, arguments=[GROUP_ISSUE, VERB_LIST, OPTION_STATE, state, OPTION_LABELS, label]
    )


def _every_issue(*, repository: Any) -> List[Tuple[Any, Any, Any, List[str]]]:
    """Each issue of the repository, in any state and with any label, as (number, title, state, label names): shown
    beside a label list that never settled, so a lagging list reads apart from labels a write dropped."""
    issues = _records(repository=repository, arguments=[GROUP_ISSUE, VERB_LIST, OPTION_STATE, STATE_ALL])
    return [
        (issue.get(FIELD_NUMBER), issue.get(FIELD_TITLE), issue.get(FIELD_STATE), _label_names(issue=issue))
        for issue in issues
    ]


def _listed_once(
    *, repository: Any, label: str, state: str, settled: Callable[..., bool], awaited: str
) -> List[Mapping[str, Any]]:
    """The bounded re-list (#93 DL-024): ``issue list --state <state> --labels <label>`` once ``settled(issues=...)``
    holds of it, listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until ``LIST_DEADLINE_SECONDS`` after the
    first list began (``time.monotonic``), when the test fails naming the last list, ``awaited`` and every issue of the
    repository."""
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        listed = _labelled_issues(repository=repository, label=label, state=state)
        if settled(issues=listed):
            return listed
        assert time.monotonic() < deadline, (
            f"the {state} issues labelled {label} are {_shown(issues=listed)} {LIST_DEADLINE_SECONDS:g} seconds after "
            f"the first list, not {awaited}; every issue of the repository: {_every_issue(repository=repository)}"
        )
        logger.info(
            "The %s issues labelled %s are %s, not %s yet; listing again", state, label, _shown(issues=listed), awaited
        )
        time.sleep(LIST_PAUSE_SECONDS)


def _await_issue_listed(*, repository: Any, label: str, state: str, number: int, listed: bool) -> None:
    """Issue ``number`` is in the ``state`` list of ``label`` (``listed``), or out of it, within the bounded re-list."""
    _listed_once(
        repository=repository,
        label=label,
        state=state,
        settled=lambda issues: (number in [issue.get(FIELD_NUMBER) for issue in issues]) == listed,
        awaited=f"a list {'with' if listed else 'without'} issue #{number}",
    )


def _await_none_open(*, repository: Any, label: str) -> None:
    """No open issue carries ``label``, within the bounded re-list."""
    _listed_once(
        repository=repository,
        label=label,
        state=STATE_OPEN,
        settled=lambda issues: not issues,
        awaited="an empty list",
    )


def _the_open_update_issue(*, repository: Any) -> int:
    """The open issues labelled ``framework-update`` are exactly one, titled ``Framework update to <MIDDLE_TAG>``,
    within the bounded re-list; answers its number."""
    listed = _listed_once(
        repository=repository,
        label=LABEL_UPDATE,
        state=STATE_OPEN,
        settled=lambda issues: [issue.get(FIELD_TITLE) for issue in issues] == [_title()],
        awaited=f"exactly one titled {_title()!r}",
    )
    return _number(issue=listed[0])


def _the_open_hold_issue(*, repository: Any) -> int:
    """The open issues labelled ``framework-update-hold`` are exactly one, titled ``Framework updates held``, within
    the bounded re-list; answers its number."""
    listed = _listed_once(
        repository=repository,
        label=LABEL_HOLD,
        state=STATE_OPEN,
        settled=lambda issues: [issue.get(FIELD_TITLE) for issue in issues] == [HOLD_ISSUE_TITLE],
        awaited=f"exactly one titled {HOLD_ISSUE_TITLE!r}",
    )
    return _number(issue=listed[0])


def _close_issue(*, repository: Any, number: int) -> None:
    """``update-issue <number> --state closed``, the issue asserted closed."""
    closed = _record(repository=repository, arguments=[CMD_UPDATE_ISSUE, str(number), OPTION_STATE, STATE_CLOSED])
    assert closed.get(FIELD_STATE) == STATE_CLOSED, f"issue #{number} reads {closed.get(FIELD_STATE)!r} after its close"
    logger.info("Closed the issue #%s", number)


def _close_if_open(*, repository: Any, number: int) -> None:
    """Issue ``number`` closed by the test when it is still open (``_close_issue``)."""
    if _issue(repository=repository, number=number).get(FIELD_STATE) == STATE_OPEN:
        _close_issue(repository=repository, number=number)


def _comment_bodies(*, repository: Any, number: int) -> List[str]:
    comments = _records(repository=repository, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])
    return [str(comment.get(FIELD_BODY)) for comment in comments]


def _await_comment(*, repository: Any, number: int, accepts: Callable[..., bool], awaited: str) -> None:
    """The bounded re-read: issue ``number``'s comments until one body satisfies ``accepts(body=...)``, read again
    ``COMMENT_PAUSE_SECONDS`` later (``time.sleep``) until ``COMMENT_DEADLINE_SECONDS`` after the first read began
    (``time.monotonic``), when the test fails naming ``awaited`` and the comments listed."""
    deadline = time.monotonic() + COMMENT_DEADLINE_SECONDS
    while True:
        bodies = _comment_bodies(repository=repository, number=number)
        if any(accepts(body=body) for body in bodies):
            return
        assert time.monotonic() < deadline, (
            f"issue #{number} lists no comment {awaited} {COMMENT_DEADLINE_SECONDS:g} seconds after the first read; "
            f"its comments: {bodies}"
        )
        logger.info("Issue #%s lists no comment %s yet; reading its comments again", number, awaited)
        time.sleep(COMMENT_PAUSE_SECONDS)


def _await_exact_comment(*, repository: Any, number: int, text: str) -> None:
    """Issue ``number`` lists a comment whose body is ``text``, marked (``_marked``), within the bounded re-read."""
    expected = _marked(text=text)
    _await_comment(repository=repository, number=number, accepts=lambda body: body == expected, awaited=f"{expected!r}")


def _claim_check(*, repository: Any, number: int) -> int:
    """``claim-check <number>``'s exit code, asserted to be 0 (claimed) or 3 (unclaimed)."""
    arguments = [CMD_CLAIM_CHECK, str(number)]
    invocation = _run(repository=repository, arguments=arguments)
    assert invocation.returncode in CLAIM_CHECK_EXITS, (
        f"`{_command(arguments=arguments)}` exited neither {CLAIM_CHECK_CLAIMED} nor {CLAIM_CHECK_UNCLAIMED}: "
        f"{_printed(invocation=invocation)}"
    )
    return int(invocation.returncode)


def _assert_unclaimed(*, repository: Any, number: int, after: str) -> None:
    claimed = _claim_check(repository=repository, number=number)
    assert claimed == CLAIM_CHECK_UNCLAIMED, f"`{CMD_CLAIM_CHECK} {number}` exited {claimed} after {after}"


def _pull(*, repository: Any, number: int) -> Mapping[str, Any]:
    """``get-pr <number>``: the pull request as the wrapper prints it."""
    return _record(repository=repository, arguments=[CMD_GET_PR, str(number)])


def _branch_of(*, pull: Mapping[str, Any], side: str) -> Any:
    """The branch name of a pull request's ``head`` or ``base`` (``side``)."""
    end = pull.get(side)
    return end.get(FIELD_REF) if isinstance(end, dict) else None


def _the_open_update_pull(*, repository: Any) -> int:
    """The open pull requests of ``framework-update-<MIDDLE_TAG>`` (``list-prs --head <branch>``) are exactly one,
    listed again ``LIST_PAUSE_SECONDS`` apart until ``LIST_DEADLINE_SECONDS`` after the first list; answers its
    number."""
    arguments = [CMD_LIST_PRS, OPTION_HEAD, _branch()]
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        pulls = _records(repository=repository, arguments=arguments)
        if len(pulls) == 1:
            return _number(issue=pulls[0])
        assert time.monotonic() < deadline, (
            f"`{_command(arguments=arguments)}` lists {_shown(issues=pulls)} {LIST_DEADLINE_SECONDS:g} seconds after "
            "the first list, not exactly one pull request"
        )
        logger.info("The open pull requests of %s are %s, not one yet; listing again", _branch(), _shown(issues=pulls))
        time.sleep(LIST_PAUSE_SECONDS)


def _create_update_pull(*, repository: Any, number: int) -> int:
    """``create-pr --head framework-update-<MIDDLE_TAG> --base <default branch>`` with this module's title and a body
    naming ``Refs #<number>``, sent by the support module's ``create_pull_request``: the created pull request's number,
    the pull request asserted open."""
    pull = _support().create_pull_request(
        wrapper=repository.wrapper,
        head=_branch(),
        base=repository.default_branch,
        title=UPDATE_PR_TITLE.format(branch=_branch()),
        body=UPDATE_PR_BODY.format(number=number, branch=_branch()),
    )
    assert isinstance(pull, dict), (
        f"the creation of the update pull request of {_branch()} answered no JSON object: {pull!r}"
    )
    assert pull.get(FIELD_STATE) == STATE_OPEN, (
        f"the creation of the update pull request of {_branch()} answered {pull}"
    )
    logger.info("Opened the update pull request #%s of %s", _number(issue=pull), _branch())
    return _number(issue=pull)


def _close_pull(*, repository: Any, number: int) -> None:
    """``call pulls/update --path pull_number=<number> -f state=closed``, the pull request asserted closed."""
    arguments = [
        CMD_CALL,
        OPERATION_UPDATE_PULL,
        OPTION_PATH,
        PARAMETER_PULL_NUMBER + FIELD_ASSIGNMENT + str(number),
        OPTION_RAW_FIELD,
        FIELD_STATE + FIELD_ASSIGNMENT + STATE_CLOSED,
    ]
    closed = _record(repository=repository, arguments=arguments)
    assert closed.get(FIELD_STATE) == STATE_CLOSED, f"`{_command(arguments=arguments)}` printed {closed}"
    logger.info("Closed the pull request #%s", number)


def _delete_branch(*, repository: Any, branch: str) -> None:
    """``delete-remote-branch <branch>``, which exits 0."""
    arguments = [CMD_DELETE_REMOTE_BRANCH, branch]
    invocation = _run(repository=repository, arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    logger.info("Deleted the branch %s", branch)


# ---------------------------------------------------------------------------------------------------------------------
# The setup, once for the module
# ---------------------------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def ask_machines(ephemeral_repository: Any) -> AskMachines:
    """No open update issue and no hold, within the bounded re-list; then the framework source, machine A, the setup
    commit pushed from A, machine B made after it and asserted at it, and A's result file written ``available``
    ``MIDDLE_TAG``."""
    support = _support()
    repository = ephemeral_repository
    for label in (LABEL_UPDATE, LABEL_HOLD):
        _await_none_open(repository=repository, label=label)
    workspace = repository.clone.parent
    source_url = _framework_source(workspace=workspace)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    a = _machine(repository=repository, token=token, workspace=workspace, spec=MACHINE_A)
    setup_sha = _setup_commit(machine=a, default_branch=repository.default_branch, source_url=source_url)
    b = _machine(repository=repository, token=token, workspace=workspace, spec=MACHINE_B)
    b_head = _revision(git=b.git, revision=HEAD)
    assert b_head == setup_sha, f"machine B, made after the setup push, is at {b_head}, not at {setup_sha}"
    _write_record(machine=a, record=_available_record(tag=MIDDLE_TAG))
    return AskMachines(a=a, b=b, setup_sha=setup_sha)


# ---------------------------------------------------------------------------------------------------------------------
# Step 1: the question
# ---------------------------------------------------------------------------------------------------------------------


def _question_lines() -> List[str]:
    """Design D3: the question line of the middle tag, then the three answers."""
    question = QUESTION_LINE.format(
        tag=MIDDLE_TAG, branch=_branch(), span=_code_span(text=MIDDLE_FIRST_LINE), installed=OLDEST_TAG
    )
    return [question, *QUESTION_ANSWERS]


def _assert_question(*, body: str, number: int) -> None:
    """The update issue's ``body`` opens with the provenance lines, holds no ``## Ask``, and holds one ``## Question``
    before one ``## Releases crossed``, whose non-blank lines are exactly ``_question_lines()``; the middle tag's first
    note line stands on a line of its own after ``## Releases crossed``."""
    lines = body.splitlines()
    opening = tuple(lines[: len(PROVENANCE_LINES)])
    assert opening == PROVENANCE_LINES, f"the update issue #{number} opens with {opening}, not {PROVENANCE_LINES}"
    assert ASK_HEADING not in lines, f"the update issue #{number} holds {ASK_HEADING!r} in ask mode:\n{body}"
    headings = [lines.count(QUESTION_HEADING), lines.count(RELEASES_HEADING)]
    assert headings == [1, 1], f"the update issue #{number} holds its two headings {headings} times:\n{body}"
    start, end = lines.index(QUESTION_HEADING), lines.index(RELEASES_HEADING)
    assert len(PROVENANCE_LINES) <= start < end, f"the update issue #{number} misplaces {QUESTION_HEADING!r}:\n{body}"
    question = [line for line in lines[start + 1 : end] if line.strip()]
    assert question == _question_lines(), (
        f"the question of the update issue #{number} is {question}, not {_question_lines()}"
    )
    assert MIDDLE_FIRST_LINE in lines[end:], (
        f"the releases crossed of the update issue #{number} do not hold {MIDDLE_FIRST_LINE!r}:\n{body}"
    )


def test_ask_mode_files_the_question(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-1.1, AC-1.2: an ask-mode ``file`` creates the update issue with the waiting label and the question,
    and records it waiting."""
    repository = ephemeral_repository
    a = ask_machines.a
    filed = _step(machine=a, arguments=[STEP_FILE])
    _assert_exit(machine=a, invocation=filed, status=EXIT_DONE)
    number = _the_open_update_issue(repository=repository)
    line = LINE_IN_PROGRESS.format(tag=MIDDLE_TAG, number=number, how=HOW_CREATED)
    _assert_step(machine=a, invocation=filed, status=EXIT_DONE, line=line)
    issue = _issue(repository=repository, number=number)
    labels = _label_names(issue=issue)
    expected = sorted([LABEL_UPDATE, LABEL_AWAITING_APPROVAL])
    assert labels == expected, f"the update issue #{number} carries {labels}, not {expected}"
    body = issue.get(FIELD_BODY)
    assert isinstance(body, str), f"the update issue #{number} has the body {body!r}"
    _assert_question(body=body, number=number)
    _assert_record(machine=a, expected=_in_progress_record(number=number, waiting=True))


# ---------------------------------------------------------------------------------------------------------------------
# Step 2: the waiting issue is not taken
# ---------------------------------------------------------------------------------------------------------------------


def test_waiting_issue_is_not_taken(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1: ``take`` of the waiting issue exits waiting with no claim, no branch and no record."""
    repository = ephemeral_repository
    a = ask_machines.a
    number = _the_open_update_issue(repository=repository)
    before = _result_bytes(machine=a)
    taken = _step(machine=a, arguments=_take_arguments(number=number, machine=a))
    line = LINE_WAITING.format(number=number, label=LABEL_AWAITING_APPROVAL)
    _assert_step(machine=a, invocation=taken, status=EXIT_WAITING, line=line)
    assert _result_bytes(machine=a) == before, f"machine {a.name}'s result file changed after the waiting take"
    _assert_unclaimed(repository=repository, number=number, after="the waiting take")
    tip = _remote_tip(machine=a, ref=_branch_ref())
    assert tip is None, f"{_branch_ref()} exists at {tip} after the waiting take"


# ---------------------------------------------------------------------------------------------------------------------
# Step 3: approve from the other machine
# ---------------------------------------------------------------------------------------------------------------------


def test_approve_from_the_other_machine(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-2.1: ``approve`` in B, once N is in the open ``framework-update`` list, comments the approval,
    leaves N neither label and records it not waiting."""
    repository = ephemeral_repository
    b = ask_machines.b
    number = _the_open_update_issue(repository=repository)
    approved = _step(machine=b, arguments=[STEP_APPROVE])
    line = LINE_APPROVED.format(number=number, tag=MIDDLE_TAG)
    _assert_step(machine=b, invocation=approved, status=EXIT_DONE, line=line)
    labels = _label_names(issue=_issue(repository=repository, number=number))
    assert labels == [LABEL_UPDATE], f"the approved issue #{number} carries {labels}, not [{LABEL_UPDATE!r}]"
    _await_exact_comment(repository=repository, number=number, text=APPROVE_COMMENT.format(tag=MIDDLE_TAG))
    _assert_record(machine=b, expected=_in_progress_record(number=number, waiting=False))


# ---------------------------------------------------------------------------------------------------------------------
# Step 4: the approved issue is taken and becomes a PR
# ---------------------------------------------------------------------------------------------------------------------


def _assert_taken(*, repository: Any, machine: Machine, number: int) -> None:
    """``take <number>`` in ``machine`` exits 0 printing the branch at the trunk's tip, where the branch is."""
    taken = _step(machine=machine, arguments=_take_arguments(number=number, machine=machine))
    _assert_exit(machine=machine, invocation=taken, status=EXIT_DONE)
    trunk = _remote_tip(machine=machine, ref=HEADS_PREFIX + repository.default_branch)
    _assert_step(
        machine=machine,
        invocation=taken,
        status=EXIT_DONE,
        line=LINE_TAKEN.format(number=number, branch=_branch(), sha=trunk),
    )
    tip = _remote_tip(machine=machine, ref=_branch_ref())
    assert trunk is not None and tip == trunk, f"{_branch_ref()} is at {tip}, not at the trunk tip {trunk}"


def test_approved_issue_becomes_a_pr(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1: ``take`` in A exits 0 with the branch at the trunk's tip; a commit on it and its PR are opened; B's
    ``file`` for the newest tag records N with its own tag, waiting for its PR, and leaves N's title."""
    repository = ephemeral_repository
    a, b = ask_machines.a, ask_machines.b
    number = _the_open_update_issue(repository=repository)
    _assert_taken(repository=repository, machine=a, number=number)
    pushed = _support().push_branch(git=a.git, default_branch=repository.default_branch, branch=_branch())
    tip = _remote_tip(machine=a, ref=_branch_ref())
    assert tip == pushed, f"{_branch_ref()} is at {tip}, not at the pushed commit {pushed}"
    pull = _create_update_pull(repository=repository, number=number)
    listed = _the_open_update_pull(repository=repository)
    assert listed == pull, f"the open pull request of {_branch()} is #{listed}, not the one opened, #{pull}"
    _write_record(machine=b, record=_available_record(tag=NEWEST_TAG))
    filed = _step(machine=b, arguments=[STEP_FILE])
    line = LINE_IN_PROGRESS.format(tag=MIDDLE_TAG, number=number, how=HOW_WAITING_PR)
    _assert_step(machine=b, invocation=filed, status=EXIT_DONE, line=line)
    _assert_record(machine=b, expected=_in_progress_record(number=number, waiting=False))
    title = _issue(repository=repository, number=number).get(FIELD_TITLE)
    assert title == _title(), f"the update issue #{number} is titled {title!r}, not {_title()!r}"


# ---------------------------------------------------------------------------------------------------------------------
# Step 5: status
# ---------------------------------------------------------------------------------------------------------------------


def test_status_names_mode_hold_issue_and_record(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-3.7: ``status`` in A names the mode at the trunk, no hold, the claimed ready update issue and A's
    record."""
    repository = ephemeral_repository
    a = ask_machines.a
    number = _the_open_update_issue(repository=repository)
    issue = STATUS_ISSUE.format(number=number, tag=MIDDLE_TAG, readiness=STATUS_READY, claim=STATUS_CLAIMED)
    record = STATUS_RECORD.format(state=STATE_IN_PROGRESS, tag=MIDDLE_TAG, number=number)
    line = LINE_STATUS.format(mode=MODE_ASK, hold=STATUS_NONE, issue=issue, record=record)
    status = _step(machine=a, arguments=[STEP_STATUS])
    _assert_step(machine=a, invocation=status, status=EXIT_DONE, line=line)


# ---------------------------------------------------------------------------------------------------------------------
# Step 6: mode
# ---------------------------------------------------------------------------------------------------------------------


def _settings_pull(*, machine: Machine, invocation: Any) -> Tuple[int, str]:
    """``mode auto`` of ``machine`` exited 0 printing ``settings PR #<P>: update.mode auto on <branch>; it takes
    effect when it merges``; answers P and the branch."""
    _assert_exit(machine=machine, invocation=invocation, status=EXIT_DONE)
    printed = _line(machine=machine, invocation=invocation)
    matched = LINE_MODE_PR.fullmatch(string=printed)
    assert matched is not None, f"machine {machine.name}'s `{STEP_MODE} {MODE_AUTO}` printed {printed!r}"
    return int(matched.group(GROUP_NUMBER)), matched.group(GROUP_BRANCH)


def _assert_settings_pull(*, repository: Any, number: int, branch: str) -> None:
    """The settings PR ``number`` is open, from ``branch`` to the default branch."""
    pull = _pull(repository=repository, number=number)
    found = (pull.get(FIELD_STATE), _branch_of(pull=pull, side=FIELD_HEAD), _branch_of(pull=pull, side=FIELD_BASE))
    expected = (STATE_OPEN, branch, repository.default_branch)
    assert found == expected, f"the settings PR #{number} reads (state, head, base) {found}, not {expected}"


def _assert_settings_branch(*, machine: Machine, branch: str, trunk: str) -> None:
    """``branch``, fetched into ``machine``'s clone, is one commit on ``trunk`` that changes ``config/framework.json``
    alone, to ``update.mode`` ``auto``."""
    fetch = [GIT_FETCH, GIT_NO_AUTO_GC_OPTION, _support().ORIGIN_REMOTE, HEADS_PREFIX + branch]
    _git(git=machine.git, arguments=fetch, authenticated=True)
    tip = _revision(git=machine.git, revision=FETCH_HEAD)
    parent = _revision(git=machine.git, revision=PARENT_FORMAT.format(revision=tip))
    assert parent == trunk, f"the settings branch {branch} is at {tip}, whose parent is {parent}, not the trunk {trunk}"
    changed = str(_git(git=machine.git, arguments=[GIT_DIFF, GIT_NAME_ONLY_OPTION, trunk, tip]).stdout).splitlines()
    assert changed == [PROJECT_FILE.as_posix()], f"the settings branch {branch} changes {changed}"
    mode = _mode_at(machine=machine, revision=tip)
    assert mode == MODE_AUTO, f"the settings branch {branch} sets {NAMESPACE_UPDATE}.{MEMBER_MODE} {mode!r}"


def _assert_trunk_unchanged(*, repository: Any, machine: Machine, setup_sha: str) -> None:
    """The trunk is still the setup commit, whose ``update.mode`` is ``ask``."""
    trunk = _remote_tip(machine=machine, ref=HEADS_PREFIX + repository.default_branch)
    assert trunk == setup_sha, f"the trunk moved from the setup commit {setup_sha} to {trunk}"
    mode = _mode_at(machine=machine, revision=setup_sha)
    assert mode == MODE_ASK, f"the trunk sets {NAMESPACE_UPDATE}.{MEMBER_MODE} {mode!r}, not {MODE_ASK!r}"


def test_mode_opens_a_settings_pr(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-3.1, AC-3.2: ``mode ask`` changes nothing; ``mode auto`` opens a settings PR of a branch that sets
    ``update.mode`` ``auto``, leaving the trunk and A's worktree list as they were. The PR is closed and its branch
    deleted in a ``finally``."""
    repository = ephemeral_repository
    a = ask_machines.a
    already = _step(machine=a, arguments=[STEP_MODE, MODE_ASK])
    _assert_step(machine=a, invocation=already, status=EXIT_DONE, line=LINE_MODE_ALREADY.format(mode=MODE_ASK))
    opened = _step(machine=a, arguments=[STEP_MODE, MODE_AUTO])
    number, branch = _settings_pull(machine=a, invocation=opened)
    try:
        _assert_settings_pull(repository=repository, number=number, branch=branch)
        _assert_settings_branch(machine=a, branch=branch, trunk=ask_machines.setup_sha)
        _assert_trunk_unchanged(repository=repository, machine=a, setup_sha=ask_machines.setup_sha)
        worktrees = _worktrees(machine=a)
        assert worktrees == [a.clone.resolve()], f"machine {a.name}'s worktrees are {worktrees}, not its clone alone"
    finally:
        _close_pull(repository=repository, number=number)
        _delete_branch(repository=repository, branch=branch)


# ---------------------------------------------------------------------------------------------------------------------
# Step 7: hold and release on the update issue
# ---------------------------------------------------------------------------------------------------------------------


def test_hold_and_release_on_the_update_issue(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-3.4, AC-3.5: ``hold`` in B labels N, so ``hold-check`` in A exits 11; ``release`` in B unlabels it,
    so ``hold-check`` in A exits 0."""
    repository = ephemeral_repository
    a, b = ask_machines.a, ask_machines.b
    number = _the_open_update_issue(repository=repository)
    held_line = LINE_HOLD_HELD.format(number=number)
    held = _step(machine=b, arguments=[STEP_HOLD])
    _assert_step(machine=b, invocation=held, status=EXIT_DONE, line=held_line)
    _await_issue_listed(repository=repository, label=LABEL_HOLD, state=STATE_OPEN, number=number, listed=True)
    checked = _step(machine=a, arguments=[STEP_HOLD_CHECK])
    _assert_step(machine=a, invocation=checked, status=EXIT_HELD, line=held_line)
    released = _step(machine=b, arguments=[STEP_RELEASE])
    _assert_step(machine=b, invocation=released, status=EXIT_DONE, line=LINE_RELEASED)
    labels = _label_names(issue=_issue(repository=repository, number=number))
    assert LABEL_HOLD not in labels, f"the update issue #{number} still carries {LABEL_HOLD}: {labels}"
    _await_issue_listed(repository=repository, label=LABEL_HOLD, state=STATE_OPEN, number=number, listed=False)
    cleared = _step(machine=a, arguments=[STEP_HOLD_CHECK])
    _assert_step(machine=a, invocation=cleared, status=EXIT_DONE, line=LINE_NO_HOLD)


# ---------------------------------------------------------------------------------------------------------------------
# Step 8: a failed update waits for the operator
# ---------------------------------------------------------------------------------------------------------------------


def _holds_fenced_reason(*, body: str, number: int) -> bool:
    """``body`` holds, on lines of their own and in this order, ``FAIL_OPENING``, ``FAIL_REASON`` alone between two
    equal fences of at least ``MINIMUM_FENCE`` backticks, and ``FAIL_CLOSING``."""
    lines = body.splitlines()
    starts = [
        index
        for index in range(len(lines) - FENCED_LINES + 1)
        if lines[index + 1] == FAIL_REASON
        and lines[index] == lines[index + 2]
        and len(lines[index]) >= MINIMUM_FENCE
        and set(lines[index]) == {FENCE_CHARACTER}
    ]
    if not starts:
        return False
    before, after = lines[: starts[0]], lines[starts[0] + FENCED_LINES :]
    closing = FAIL_CLOSING.format(number=number, tag=MIDDLE_TAG)
    return FAIL_OPENING.format(tag=MIDDLE_TAG) in before and closing in after


def test_failed_update_waits_for_the_operator(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-5.3, AC-5.4: ``fail`` in A labels N, comments the fenced reason and releases the claim, keeping the
    branch; ``take`` in B then exits waiting and records nothing."""
    repository = ephemeral_repository
    a, b = ask_machines.a, ask_machines.b
    number = _the_open_update_issue(repository=repository)
    failed = _step(machine=a, arguments=[STEP_FAIL, str(number), *a.claimer, OPTION_REASON, FAIL_REASON])
    _assert_step(machine=a, invocation=failed, status=EXIT_DONE, line=LINE_FAILED.format(number=number))
    issue = _issue(repository=repository, number=number)
    assert issue.get(FIELD_STATE) == STATE_OPEN, f"the failed issue #{number} reads {issue.get(FIELD_STATE)!r}"
    labels = _label_names(issue=issue)
    assert LABEL_NEEDS_OPERATOR in labels, f"the failed issue #{number} carries {labels}, not {LABEL_NEEDS_OPERATOR}"
    _await_comment(
        repository=repository,
        number=number,
        accepts=lambda body: _holds_fenced_reason(body=body, number=number),
        awaited=f"holding the reason {FAIL_REASON!r} fenced",
    )
    _assert_unclaimed(repository=repository, number=number, after="the fail")
    tip = _remote_tip(machine=a, ref=_branch_ref())
    assert tip is not None, f"{_branch_ref()} is absent after the fail, which never touches the branch"
    before = _result_bytes(machine=b)
    taken = _step(machine=b, arguments=_take_arguments(number=number, machine=b))
    line = LINE_WAITING.format(number=number, label=LABEL_NEEDS_OPERATOR)
    _assert_step(machine=b, invocation=taken, status=EXIT_WAITING, line=line)
    assert _result_bytes(machine=b) == before, f"machine {b.name}'s result file changed after the refused take"


# ---------------------------------------------------------------------------------------------------------------------
# Step 9: skip
# ---------------------------------------------------------------------------------------------------------------------


def test_skip_closes_pr_branch_and_issue(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-2.4: ``skip N`` in B closes step 4's PR, deletes the branch, comments the skip, closes N and records
    the tag held skipped."""
    repository = ephemeral_repository
    b = ask_machines.b
    number = _the_open_update_issue(repository=repository)
    pull = _the_open_update_pull(repository=repository)
    skipped = _step(machine=b, arguments=[STEP_SKIP, str(number)])
    line = LINE_SKIPPED.format(number=number, tag=MIDDLE_TAG)
    _assert_step(machine=b, invocation=skipped, status=EXIT_DONE, line=line)
    state = _pull(repository=repository, number=pull).get(FIELD_STATE)
    assert state == STATE_CLOSED, f"the update pull request #{pull} reads {state!r} after the skip"
    tip = _remote_tip(machine=b, ref=_branch_ref())
    assert tip is None, f"{_branch_ref()} exists at {tip} after the skip"
    state = _issue(repository=repository, number=number).get(FIELD_STATE)
    assert state == STATE_CLOSED, f"the skipped issue #{number} reads {state!r}"
    _await_exact_comment(repository=repository, number=number, text=SKIP_COMMENT.format(tag=MIDDLE_TAG))
    _assert_record(machine=b, expected=_held_record(reason=REASON_SKIPPED))


# ---------------------------------------------------------------------------------------------------------------------
# Step 10: hold with no update issue
# ---------------------------------------------------------------------------------------------------------------------


def _assert_hold_issue(*, repository: Any, number: int) -> None:
    """Issue ``number`` is titled ``Framework updates held``, labelled ``framework-update-hold`` alone, and its body
    opens with the hold issue's three provenance lines."""
    issue = _issue(repository=repository, number=number)
    assert issue.get(FIELD_TITLE) == HOLD_ISSUE_TITLE, f"the hold issue #{number} is titled {issue.get(FIELD_TITLE)!r}"
    labels = _label_names(issue=issue)
    assert labels == [LABEL_HOLD], f"the hold issue #{number} carries {labels}, not [{LABEL_HOLD!r}]"
    body = issue.get(FIELD_BODY)
    assert isinstance(body, str), f"the hold issue #{number} has the body {body!r}"
    opening = tuple(body.splitlines()[: len(HOLD_PROVENANCE_LINES)])
    assert opening == HOLD_PROVENANCE_LINES, f"the hold issue #{number} opens with {opening}"


def _assert_held_and_released(*, repository: Any, machine: Machine, hold: int) -> None:
    """``hold-check`` in ``machine`` exits 11 naming ``hold``; ``release`` there exits 0 with the released line and
    leaves ``hold`` closed."""
    checked = _step(machine=machine, arguments=[STEP_HOLD_CHECK])
    _assert_step(machine=machine, invocation=checked, status=EXIT_HELD, line=LINE_HOLD_HELD.format(number=hold))
    released = _step(machine=machine, arguments=[STEP_RELEASE])
    _assert_step(machine=machine, invocation=released, status=EXIT_DONE, line=LINE_RELEASED)
    state = _issue(repository=repository, number=hold).get(FIELD_STATE)
    assert state == STATE_CLOSED, f"the hold issue #{hold} reads {state!r} after the release"


def test_hold_without_update_issue(ephemeral_repository: Any, ask_machines: AskMachines) -> None:
    """AC-7.1, AC-3.4, AC-3.5: with no open update issue, ``hold`` in A creates the hold issue, ``hold-check`` exits
    11, ``release`` closes it and ``hold-check`` exits 0; the hold issue is closed in a ``finally`` when the release
    did not close it."""
    repository = ephemeral_repository
    a = ask_machines.a
    _await_none_open(repository=repository, label=LABEL_UPDATE)
    held = _step(machine=a, arguments=[STEP_HOLD])
    _assert_exit(machine=a, invocation=held, status=EXIT_DONE)
    hold = _the_open_hold_issue(repository=repository)
    try:
        _assert_step(machine=a, invocation=held, status=EXIT_DONE, line=LINE_HOLD_HELD.format(number=hold))
        _assert_hold_issue(repository=repository, number=hold)
        _assert_held_and_released(repository=repository, machine=a, hold=hold)
    finally:
        _close_if_open(repository=repository, number=hold)
    _await_issue_listed(repository=repository, label=LABEL_HOLD, state=STATE_OPEN, number=hold, listed=False)
    cleared = _step(machine=a, arguments=[STEP_HOLD_CHECK])
    _assert_step(machine=a, invocation=cleared, status=EXIT_DONE, line=LINE_NO_HOLD)
