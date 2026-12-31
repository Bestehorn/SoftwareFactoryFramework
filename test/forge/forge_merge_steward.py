"""F:merge_steward (issue #100 design D12, issue #102 design D14): the merge steward's tick, run in this process
against github.com, in two scenarios, each on a module fixture and a repository of its own:

- ``test_a_batch_lands_past_a_failing_pr`` on ``steward_queue``, ``batches_in_flight`` 1, one batch at a time (#100
  AC-5.1, AC-5.2, UB-11, end to end AC-2.1, AC-2.2, AC-2.6, AC-3.1, AC-3.2; #102 UB-12): a batch of passing pull
  requests lands by fast-forward past a pull request whose train CI fails, which is retried alone beside that batch and
  then leaves the queue with its issue returned as needs-rework;
- ``test_two_stacked_batches_land`` on ``stacked_queue``, ``batches_in_flight`` 2 and ``batch_size`` 1 (#102 AC-5.3,
  AC-5.4, end to end AC-1.3, AC-1.4, AC-2.1, AC-2.4): one tick builds two batches of one train each, the upper on the
  lower's train, and the next tick lands both by fast-forward, each pull request's landing naming the train that
  tested it.

Their own repositories (#100 UB-11, #102 DL-011). Neither fixture takes the session fixture ``ephemeral_repository``:
each refuses a distributed run (``refuse_distributed_run``), then holds its own ``provision`` of
``test/forge/ephemeral.py`` open around the module, under a ``tempfile.mkdtemp`` workspace of its own, with the wrapper
and git runners bound to ``<workspace>/clone``. This module pushes a workflow file and runs workflows, and the session
repository's tests rely on neither ever happening there (``forge_ci_security.py`` ``test_no_workflow_has_run``,
``forge_ci_search.py``); the two scenarios share no repository, so neither reads the other's queue or trains. The
sweep, the creation, the seed check and the teardown are ``provision``'s.

The setup, in each repository, in this order (``_set_up_queue``, the fixture's branches its parameter):

- ``.github/workflows/ci.yml``, the constant ``TRAIN_WORKFLOW``: ``on: workflow_dispatch`` only, ``permissions:
  contents: read``, one job on ``ubuntu-latest`` that checks out the dispatched ref (``actions/checkout@v5``,
  ``persist-credentials: false``) and runs ``test ! -e forge/steward-culprit.txt``. It is committed on the clone's
  default branch, pushed authenticated (the token's Workflows write), and awaited until ``call
  actions/list-repo-workflows`` lists it, because a dispatch runs only a workflow the default branch holds; every train
  inherits that file from the trunk it is built on;
- the six labels the steward reads and writes, from ``call issues/create-label``: ``queue``, ``queue-failed``,
  ``queue-retried``, ``needs-rework``, ``awaiting-verification`` and ``in-progress``;
- one issue per branch (``create-issue``, the support module's ``create_issue``), each labelled ``in-progress``
  (``label-add``);
- the fixture's branches, each pushed by the support module's ``push_branch`` with its one new file
  ``forge/<branch>.txt`` (asserted with ``git diff --name-only``) and each given a pull request (``create-pr``, the
  support module's ``create_pull_request``, base the default branch, body ``Refs #<its issue>``), in that order, so
  their numbers rise (asserted): ``steward_queue``'s ``steward-culprit``, ``steward-first`` and ``steward-second``,
  the culprit's file being the one the workflow refuses; ``stacked_queue``'s ``steward-stack-first`` and
  ``steward-stack-second``, whose files differ, so they do not overlap.

The steward, in process (``_steward_in_process``). ``src/payload/scripts/merge_steward.py`` is loaded by path under the
fixed ``sys.modules`` key ``STEWARD_MODULE``, ``sys.path`` restored after the load as the support module restores it
after its by-path load of the product wrapper. Its settings are ``{"delivery": {...}}`` in
``<workspace>/framework.json``, outside the clone, read with ``load_settings``: merge ``steward``, verification
``watcher``, trunk the default branch, host ``github``, and under ``steward`` ``retry_culprit_once`` true,
``require_pr_ci`` false (``GitHubAPI.head_ci`` reads check runs, and a fine-grained token has no Checks API access)
and ``ci_workflow`` ``ci.yml``, with the fixture's own: ``steward_queue``'s ``batches_in_flight`` 1, ``stacked_queue``'s
``batch_size`` 1 and ``batches_in_flight`` 2; every other key keeps its default (``deploy_workflow`` empty, so no
deploy is dispatched). Its ``Git`` works in the clone, ``Git.extra`` extended by
``credential_helper_arguments(clone=<clone>)``, the suite's per-command helper, so ``.git/config`` holds no token; its
``GitHubAPI`` takes the token ``read_test_token`` reads from the clone's credential file; then a ``Steward``. The
product file finds its clone from its own path, so a process of it would act on this checkout, and no forge module but
``ephemeral.py`` may start a process (``test/test_forge_suite_layout.py`` ``module_problems``): ``Steward.tick`` is
called directly, the code the merge-steward workflow runs after its argument parsing. Each fixture closes its
steward's ``Git`` before ``provision`` deletes the repository, and with it any queued run, and removes the workspace.

The rounds, ``test_a_batch_lands_past_a_failing_pr``: ``Steward.enqueue`` of the culprit, first and second, in that
order, each exiting 0 (the tick dispatch it sends answers 404, as the repository has no steward workflow, and
``enqueue`` reports it and goes on); the open ``queue`` list awaited until it lists exactly the three pull requests,
because github.com's label lists lag behind a write (#93 DL-024) and tick 1 plans from that list; then tick, wait,
tick, wait, tick. Each wait reads the train branches in flight with ``git ls-remote --heads`` and each one's
``ci_state`` through the steward's host, as the steward judges it, and ends when none is ``pending`` or ``missing``; a
train still running at ``TRAIN_DEADLINE_SECONDS`` fails the test, naming it.

- After tick 1: one batch in flight, every train of it holding the culprit (D12: three cumulative trains, all red once
  run).
- After tick 2 (AC-2.1, AC-2.2): nothing landed, the trunk still the workflow commit; the culprit carries ``queue`` and
  ``queue-retried``; in flight are one batch whose trains' ``Steward-PRs`` name only first and second, and one solo
  train whose ``Steward-Solo`` names the culprit.
- After tick 3 (AC-2.6, AC-3.1, AC-3.2, AC-5.1): the trunk is the batch's last train, the SHA read after tick 2, so it
  landed by fast-forward; first and second each carry a ``merge-steward: landed <sha> (PR #<n>,`` comment and are
  closed or merged; the culprit carries ``queue-failed`` and neither ``queue`` nor ``queue-retried``; its issue
  carries ``needs-rework`` and not ``in-progress``, with a ``merge-steward: PR #<n> left the queue`` comment naming
  ``CI failed on its solo retry`` and the solo train's run link; no ``steward/train-*`` branch remains.

The rounds, ``test_two_stacked_batches_land`` (#102 D14): ``Steward.enqueue`` of first and second, in that order, each
exiting 0 as above; the open ``queue`` list awaited until it lists exactly the two pull requests; then tick, wait,
tick, the wait as above.

- After tick 1 (AC-1.3, AC-1.4): two ordinary batches in flight, of one train each and no solo train among them: the
  lower one's ``Steward-PRs`` names first alone and its ``Steward-Base`` is the trunk; the upper one's ``Steward-PRs``
  names second alone and its ``Steward-Base`` is the lower train's SHA.
- After tick 2 (AC-2.1, AC-2.4, AC-5.3): the trunk is the upper train, the SHA read after tick 1, so both batches
  landed by fast-forward, the upper one on the lower one; first carries a ``merge-steward: landed <the lower train's
  SHA> (PR #<n>,`` comment and second a ``merge-steward: landed <the upper train's SHA> (PR #<n>,`` comment, each
  closed or merged; no ``steward/train-*`` branch remains.

The oracle. The asserts read the repository through the product wrapper (``get-pr``, ``get-issue``,
``get-issue-comments``) and git (``ls-remote --heads``, and the train commits' messages, fetched into the clone), never
through the steward's adapter. Every expected text is this module's own literal (design D6, D7). Every comment read
waits for the comment it expects, as every list read does; each wait re-reads ``*_PAUSE_SECONDS`` apart
(``time.sleep``) and fails the test ``*_DEADLINE_SECONDS`` after its first read began (``time.monotonic``), naming
what it awaited and its last read.

The operator setup it needs: the test token's Actions write (dispatching the trains' runs) and Workflows write (pushing
the workflow file), and GitHub-hosted runners for the test organization's private repositories (design D12). Nothing
here runs locally: the ``forge`` CI job runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import re
import sys
import tempfile
import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005 of #10).
SUPPORT_MODULE = "forge_ephemeral"
#: The prefixes of the fixtures' own workspace directories, each created under the temporary directory:
#: ``steward_queue``'s and ``stacked_queue``'s.
WORKSPACE_PREFIX = "sff-forge-steward-"
STACKED_WORKSPACE_PREFIX = "sff-forge-steward-stacked-"

# The steward under test, under the checkout, and the fixed `sys.modules` key of its by-path load; the exit `tick` and
# `enqueue` answer when they ran (the module docstring's EXIT CODES).
STEWARD_PARTS = ("src", "payload", "scripts", "merge_steward.py")
STEWARD_MODULE = "forge_merge_steward_product"
STEWARD_EXIT_OK = 0

# The steward's settings file, in the workspace (framework_settings.py: the project file, nested by key path), and the
# names of the delivery settings this module sets or reads (`python scripts/framework_settings.py schema`).
SETTINGS_FILE_NAME = "framework.json"
NAMESPACE_DELIVERY = "delivery"
MEMBER_MERGE = "merge"
MEMBER_VERIFICATION = "verification"
MEMBER_TRUNK = "trunk"
MEMBER_HOST = "host"
MEMBER_STEWARD = "steward"
MEMBER_RETRY_CULPRIT_ONCE = "retry_culprit_once"
MEMBER_REQUIRE_PR_CI = "require_pr_ci"
MEMBER_CI_WORKFLOW = "ci_workflow"
MEMBER_BATCH_SIZE = "batch_size"
MEMBER_BATCHES_IN_FLIGHT = "batches_in_flight"
MEMBER_GIT_USER_NAME = "git_user_name"
MEMBER_GIT_USER_EMAIL = "git_user_email"
MERGE_STEWARD = "steward"
VERIFICATION_WATCHER = "watcher"
HOST_GITHUB = "github"
JSON_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"

# The changes of `steward_queue` (D12 "The queue") and of `stacked_queue` (issue #102 D14 "Its queue"): their
# branches, in the order their pull requests are created, and the one file the support module's `push_branch` adds on
# each, `forge/<branch>.txt`, so the two of `stacked_queue` do not overlap.
CULPRIT_BRANCH = "steward-culprit"
FIRST_BRANCH = "steward-first"
SECOND_BRANCH = "steward-second"
CHANGE_BRANCHES = (CULPRIT_BRANCH, FIRST_BRANCH, SECOND_BRANCH)
STACK_FIRST_BRANCH = "steward-stack-first"
STACK_SECOND_BRANCH = "steward-stack-second"
STACK_BRANCHES = (STACK_FIRST_BRANCH, STACK_SECOND_BRANCH)
BRANCH_FILE_FORMAT = "forge/{branch}.txt"
CULPRIT_FILE = BRANCH_FILE_FORMAT.format(branch=CULPRIT_BRANCH)

# The CI the trains run (D12 "The CI the trains run"): dispatched only, reading contents only, red exactly when the
# culprit's file is in the checked-out tree. `actions/checkout` checks out the ref the workflow was dispatched on.
WORKFLOW_FILE_NAME = "ci.yml"
WORKFLOW_FILE = Path(".github") / "workflows" / WORKFLOW_FILE_NAME
WORKFLOW_COMMIT_MESSAGE = "Add the workflow the merge steward's trains run in the forge suite"
TRAIN_WORKFLOW = (
    "name: steward-train\n"
    "on: workflow_dispatch\n"
    "permissions:\n"
    "  contents: read\n"
    "jobs:\n"
    "  train:\n"
    "    runs-on: ubuntu-latest\n"
    "    steps:\n"
    "      - uses: actions/checkout@v5\n"
    "        with:\n"
    "          persist-credentials: false\n"
    f"      - run: test ! -e {CULPRIT_FILE}\n"
)

# The `delivery.steward` settings each fixture writes (D12 "The steward, in process"; issue #102 D14): the shared ones,
# then `steward_queue`'s one batch in flight (#102 UB-12) and `stacked_queue`'s two stacked batches of one train each.
ONE_BATCH_IN_FLIGHT = 1
STACKED_BATCHES_IN_FLIGHT = 2
STACKED_BATCH_SIZE = 1
SHARED_STEWARD_SETTINGS: Mapping[str, Any] = {
    MEMBER_RETRY_CULPRIT_ONCE: True,
    MEMBER_REQUIRE_PR_CI: False,
    MEMBER_CI_WORKFLOW: WORKFLOW_FILE_NAME,
}
FAILING_PR_STEWARD_SETTINGS: Mapping[str, Any] = {
    **SHARED_STEWARD_SETTINGS,
    MEMBER_BATCHES_IN_FLIGHT: ONE_BATCH_IN_FLIGHT,
}
STACKED_STEWARD_SETTINGS: Mapping[str, Any] = {
    **SHARED_STEWARD_SETTINGS,
    MEMBER_BATCH_SIZE: STACKED_BATCH_SIZE,
    MEMBER_BATCHES_IN_FLIGHT: STACKED_BATCHES_IN_FLIGHT,
}

# The labels (D12 "The queue"): the steward's defaults this module's settings keep (framework_settings.py
# `_STEWARD_ROWS`), each created in the repository before anything carries it.
LABEL_QUEUE = "queue"
LABEL_FAILED = "queue-failed"
LABEL_RETRIED = "queue-retried"
LABEL_REWORK = "needs-rework"
LABEL_AWAITING = "awaiting-verification"
LABEL_IN_PROGRESS = "in-progress"
LABELS = (LABEL_QUEUE, LABEL_FAILED, LABEL_RETRIED, LABEL_REWORK, LABEL_AWAITING, LABEL_IN_PROGRESS)

# What the setup creates, each naming its branch; a pull request's body references its issue (the steward's
# `reference_keywords` default holds `refs`, and no closing keyword is used under watcher verification).
ISSUE_TITLE = "The forge suite's merge steward issue of {branch}"
ISSUE_BODY = "The issue the merge steward lands or returns with the pull request of {branch}."
PULL_TITLE = "The forge suite's merge steward pull request of {branch}"
PULL_BODY = "Refs #{issue}"

# What the steward writes and the asserts read (design D6, D7; `Steward.after_landing`, `Steward.after_red_train`).
LANDED_COMMENT_START = "merge-steward: landed {sha} (PR #{number},"
LEFT_THE_QUEUE = "merge-steward: PR #{number} left the queue — "
RED_SOLO_REASON = "CI failed on its solo retry"

# The trains (D4, `Steward.build`): their branches `<train_prefix><batch>-<index>` under the default prefix, and the
# commit trailers that name a train's PRs, mark a solo train and name the commit its batch was built on (issue #102
# D2: the trunk, or the last train of the batch below it).
TRAIN_PREFIX = "steward/train-"
GROUP_BATCH = "batch"
GROUP_INDEX = "index"
TRAIN_BRANCH = re.compile(
    pattern=r"^" + re.escape(pattern=TRAIN_PREFIX) + r"(?P<batch>[0-9a-f]+)-(?P<index>[1-9][0-9]*)$"
)
GROUP_NAME = "name"
GROUP_VALUE = "value"
TRAILER = re.compile(pattern=r"^(?P<name>Steward-[A-Za-z]+):[ \t]*(?P<value>.*)$", flags=re.MULTILINE)
TRAILER_PRS = "Steward-PRs"
TRAILER_SOLO = "Steward-Solo"
TRAILER_BASE = "Steward-Base"
PR_REFERENCE = re.compile(pattern=r"#([1-9][0-9]*)")
#: The `ci_state` states of a train whose CI has not reached a result (`GitHubAPI.ci_state`).
CI_PENDING = "pending"
CI_MISSING = "missing"
RUNNING_STATES = (CI_PENDING, CI_MISSING)

# The product wrapper's subcommands and records this module sends (src/payload/scripts/github_api/commands/).
CMD_CALL = "call"
CMD_LABEL_ADD = "label-add"
CMD_GET_PR = "get-pr"
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
OPERATION_CREATE_LABEL = "issues/create-label"
OPERATION_LIST_WORKFLOWS = "actions/list-repo-workflows"
OPERATION_LIST_ISSUES = "issues/list-for-repo"
OPTION_RAW_FIELD = "-f"
OPTION_QUERY = "--query"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_LABELS = "--labels"
FIELD_ASSIGNMENT = "="
QUERY_STATE = "state"
QUERY_LABELS = "labels"
STATE_OPEN = "open"
STATE_CLOSED = "closed"
WRAPPER_EXIT_OK = 0

# The fields of the printed records: a label, an issue, a pull request, an issue comment and a workflow
# (docs.github.com "Create a label", "Get an issue", "Get a pull request", "List issue comments", "List repository
# workflows"); a listed item that is a pull request holds `pull_request` ("List repository issues").
FIELD_NAME = "name"
FIELD_NUMBER = "number"
FIELD_LABELS = "labels"
FIELD_BODY = "body"
FIELD_STATE = "state"
FIELD_MERGED = "merged"
FIELD_PATH = "path"
FIELD_PULL_REQUEST = "pull_request"

# git (git-scm.com/docs: git-add, git-commit, git-push, git-diff, git-ls-remote, git-fetch, git-log).
GIT_EXIT_OK = 0
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_COMMIT = "commit"
GIT_MESSAGE_OPTION = "-m"
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"
GIT_PUSH = "push"
GIT_DIFF = "diff"
GIT_NAME_ONLY_OPTION = "--name-only"
GIT_LS_REMOTE = "ls-remote"
GIT_HEADS_OPTION = "--heads"
GIT_FETCH = "fetch"
GIT_NO_AUTO_GC_OPTION = "--no-auto-gc"
GIT_LOG = "log"
GIT_ONE_COMMIT_OPTION = "-1"
GIT_MESSAGE_FORMAT_OPTION = "--format=%B"
HEADS_PREFIX = "refs/heads/"
#: The field separator of `ls-remote`'s lines, `<sha> TAB <ref>`.
FIELD_SEPARATOR = "\t"
ARGUMENT_SEPARATOR = " "

# The bounded waits. GitHub gives no figure for how soon a pushed workflow is listed, a label write reaches a label's
# list or a comment is listed, nor for how long a hosted runner takes to pick up and finish a dispatched job, so each
# deadline is this module's own bound; the list and comment bounds are those of forge_framework_update_ask.py.
WORKFLOW_PAUSE_SECONDS = 5.0
WORKFLOW_DEADLINE_SECONDS = 180.0
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0
COMMENT_PAUSE_SECONDS = 2.0
COMMENT_DEADLINE_SECONDS = 120.0
TRAIN_PAUSE_SECONDS = 15.0
TRAIN_DEADLINE_SECONDS = 1500.0


@dataclass(frozen=True)
class QueuedChange:
    """One change the queue holds: its branch, the commit ``push_branch`` pushed there, its issue and its pull
    request."""

    branch: str
    head: str
    issue: int
    pull: int


@dataclass(frozen=True)
class StewardQueue(ABC):
    """What a module fixture made: the repository its ``provision`` yielded, the steward and its host, the workflow
    commit the trunk is at, and the changes of its queue."""

    repository: Any
    steward: Any
    host: Any
    workflow_sha: str

    @property
    @abstractmethod
    def changes(self) -> Tuple[QueuedChange, ...]:
        """The changes, in the order their pull requests were created and are enqueued."""


@dataclass(frozen=True)
class FailingPrStewardQueue(StewardQueue):
    """What ``steward_queue`` made (D12): its three changes, the culprit, first and second."""

    culprit: QueuedChange
    first: QueuedChange
    second: QueuedChange

    @property
    def changes(self) -> Tuple[QueuedChange, QueuedChange, QueuedChange]:
        """The three changes, in the order their pull requests were created and are enqueued."""
        return (self.culprit, self.first, self.second)


@dataclass(frozen=True)
class StackedStewardQueue(StewardQueue):
    """What ``stacked_queue`` made (issue #102 D14): its two changes, first and second, on files of their own."""

    first: QueuedChange
    second: QueuedChange

    @property
    def changes(self) -> Tuple[QueuedChange, QueuedChange]:
        """The two changes, in the order their pull requests were created and are enqueued."""
        return (self.first, self.second)


@dataclass(frozen=True)
class RemoteTrain:
    """One train branch in flight, as git reads it from the repository: its branch, its commit, the batch and index its
    name holds, the commit its ``Steward-Base`` trailer names (empty when its commit carries no such trailer), the PRs
    its ``Steward-PRs`` trailer names, and those its ``Steward-Solo`` trailer names (``None`` when its commit carries
    no such trailer)."""

    branch: str
    sha: str
    batch: str
    index: int
    base: str
    prs: Tuple[int, ...]
    solo: Optional[Tuple[int, ...]]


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


def _await(
    *,
    read: Callable[[], Any],
    settled: Callable[..., bool],
    awaited: str,
    deadline_seconds: float,
    pause_seconds: float,
) -> Any:
    """The bounded re-read: ``read()`` until ``settled(value=...)`` holds of what it answered, read again
    ``pause_seconds`` later (``time.sleep``) until ``deadline_seconds`` after the first read began
    (``time.monotonic``), when the test fails naming ``awaited`` and the last read. Answers the settled read."""
    deadline = time.monotonic() + deadline_seconds
    while True:
        value = read()
        if settled(value=value):
            return value
        assert time.monotonic() < deadline, (
            f"not {awaited} {deadline_seconds:g} seconds after the first read; the last read: {value!r}"
        )
        logger.info("Not %s yet; the last read: %r; reading again", awaited, value)
        time.sleep(pause_seconds)


# ---------------------------------------------------------------------------------------------------------------------
# git in the clone, and the product wrapper in the clone
# ---------------------------------------------------------------------------------------------------------------------


def _git(*, repository: Any, arguments: Sequence[str], authenticated: bool = False) -> str:
    """The standard output, stripped, of git run in the clone with ``arguments``, with the suite's credential helper
    when ``authenticated``; an exit other than 0 fails the test with git's output."""
    invocation = repository.git.run(arguments=list(arguments), authenticated=authenticated)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return str(invocation.stdout).strip()


def _answer(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``, run in the clone; an exit other than 0 fails the
    test."""
    invocation = repository.wrapper.run(arguments=list(arguments))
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


def _number(*, record: Mapping[str, Any]) -> int:
    number = record.get(FIELD_NUMBER)
    assert isinstance(number, int), f"a record without an integer {FIELD_NUMBER}: {record}"
    return number


def _label_names(*, record: Mapping[str, Any]) -> List[str]:
    """The names of an issue's or a pull request's labels, sorted."""
    return sorted(str(label.get(FIELD_NAME)) for label in record.get(FIELD_LABELS) or [])


def _pull(*, repository: Any, number: int) -> Mapping[str, Any]:
    """``get-pr <number>``: the pull request as the wrapper prints it."""
    return _record(repository=repository, arguments=[CMD_GET_PR, str(number)])


def _issue(*, repository: Any, number: int) -> Mapping[str, Any]:
    """``get-issue <number>``: the issue as the wrapper prints it."""
    return _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])


def _comment_bodies(*, repository: Any, number: int) -> List[str]:
    """The bodies of the comments of issue or pull request ``number`` (``get-issue-comments``, every page)."""
    comments = _records(repository=repository, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])
    return [str(comment.get(FIELD_BODY)) for comment in comments]


def _await_comment(*, repository: Any, number: int, accepts: Callable[..., bool], awaited: str) -> None:
    """Issue or pull request ``number`` lists a comment whose body satisfies ``accepts(body=...)``, within the bounded
    re-read of its comments."""
    _await(
        read=lambda: _comment_bodies(repository=repository, number=number),
        settled=lambda value: any(accepts(body=body) for body in value),
        awaited=f"a comment of #{number} {awaited}",
        deadline_seconds=COMMENT_DEADLINE_SECONDS,
        pause_seconds=COMMENT_PAUSE_SECONDS,
    )


# ---------------------------------------------------------------------------------------------------------------------
# The repository's branches and trains, read with git
# ---------------------------------------------------------------------------------------------------------------------


def _remote_heads(*, repository: Any) -> Dict[str, str]:
    """Every branch of the repository and its commit, ``git ls-remote --heads origin`` in the clone, authenticated."""
    listed = _git(
        repository=repository,
        arguments=[GIT_LS_REMOTE, GIT_HEADS_OPTION, _support().ORIGIN_REMOTE],
        authenticated=True,
    )
    heads: Dict[str, str] = {}
    for line in listed.splitlines():
        sha, separator, ref = line.partition(FIELD_SEPARATOR)
        assert separator and ref.startswith(HEADS_PREFIX), f"`git {GIT_LS_REMOTE}` listed the line {line!r}"
        heads[ref[len(HEADS_PREFIX) :]] = sha
    return heads


def _trunk(*, repository: Any) -> str:
    """The commit the repository's default branch is at."""
    heads = _remote_heads(repository=repository)
    branch = repository.default_branch
    assert branch in heads, f"the repository has no branch {branch}; its branches are {sorted(heads)}"
    return heads[branch]


def _remote_trains(*, repository: Any) -> Dict[str, str]:
    """The train branches in flight, ``steward/train-*``, and their commits."""
    heads = _remote_heads(repository=repository)
    return {branch: sha for branch, sha in heads.items() if branch.startswith(TRAIN_PREFIX)}


def _numbers(*, text: str) -> Tuple[int, ...]:
    """The PR numbers a trailer's value names, ``#<n>`` each, in its order."""
    return tuple(int(found) for found in PR_REFERENCE.findall(string=text))


def _train(*, repository: Any, branch: str, sha: str) -> RemoteTrain:
    """The train ``branch`` at ``sha``: the batch and index its name holds, and the trailers of its commit's message
    (``git log -1 --format=%B``)."""
    named = TRAIN_BRANCH.fullmatch(string=branch)
    assert named is not None, f"the train branch {branch} is not named {TRAIN_PREFIX}<batch>-<index>"
    message = _git(repository=repository, arguments=[GIT_LOG, GIT_ONE_COMMIT_OPTION, GIT_MESSAGE_FORMAT_OPTION, sha])
    trailers = {match.group(GROUP_NAME): match.group(GROUP_VALUE).strip() for match in TRAILER.finditer(string=message)}
    solo = trailers.get(TRAILER_SOLO)
    return RemoteTrain(
        branch=branch,
        sha=sha,
        batch=named.group(GROUP_BATCH),
        index=int(named.group(GROUP_INDEX)),
        base=trailers.get(TRAILER_BASE, ""),
        prs=_numbers(text=trailers.get(TRAILER_PRS, "")),
        solo=None if solo is None else _numbers(text=solo),
    )


def _read_trains(*, repository: Any) -> List[RemoteTrain]:
    """Every train in flight, its commit fetched into the clone (an authenticated ``git fetch`` of the train branches,
    into ``FETCH_HEAD`` only) and read with git, in branch order."""
    trains = _remote_trains(repository=repository)
    if not trains:
        return []
    refs = [HEADS_PREFIX + branch for branch in sorted(trains)]
    _git(
        repository=repository,
        arguments=[GIT_FETCH, GIT_NO_AUTO_GC_OPTION, _support().ORIGIN_REMOTE, *refs],
        authenticated=True,
    )
    return [_train(repository=repository, branch=branch, sha=sha) for branch, sha in sorted(trains.items())]


def _ci_state(*, host: Any, branch: str, sha: str) -> Tuple[str, str]:
    """The train ``branch``'s CI state and run link at ``sha``, as the steward's host reads it (``ci_state``)."""
    state, url = host.ci_state(branch=branch, sha=sha)
    return str(state), str(url)


def _ci_states(*, host: Any, trains: Mapping[str, str]) -> Dict[str, Tuple[str, str]]:
    """Each train's CI state and run link."""
    return {branch: _ci_state(host=host, branch=branch, sha=sha) for branch, sha in trains.items()}


def _running(*, states: Mapping[str, Tuple[str, str]]) -> Dict[str, str]:
    """The trains of ``states`` whose CI has not reached a result, with their state."""
    return {branch: state for branch, (state, _url) in states.items() if state in RUNNING_STATES}


def _await_trains_finished(*, queue: StewardQueue, after: str) -> Dict[str, Tuple[str, str]]:
    """D12's wait: the trains in flight after ``after`` (one at least), read with ``git ls-remote``, until none is
    ``pending`` or ``missing``, within ``TRAIN_DEADLINE_SECONDS``; answers each one's state and run link."""
    trains = _remote_trains(repository=queue.repository)
    assert trains, f"no {TRAIN_PREFIX}* branch is in flight after {after}"
    states: Dict[str, Tuple[str, str]] = _await(
        read=lambda: _ci_states(host=queue.host, trains=trains),
        settled=lambda value: not _running(states=value),
        awaited=(
            f"every train in flight after {after} through CI (a train still pending or missing is named below; "
            "dispatching a train's run needs the token's Actions write, docs/forge-suite.md)"
        ),
        deadline_seconds=TRAIN_DEADLINE_SECONDS,
        pause_seconds=TRAIN_PAUSE_SECONDS,
    )
    logger.info("The trains in flight after %s finished CI: %s", after, states)
    return states


# ---------------------------------------------------------------------------------------------------------------------
# The setup
# ---------------------------------------------------------------------------------------------------------------------


def _load_steward() -> ModuleType:
    """``src/payload/scripts/merge_steward.py`` of this checkout, loaded by path under ``STEWARD_MODULE`` once per
    process and reused while ``sys.modules`` holds it there; it is registered before it runs, so its dataclasses
    resolve their module, and taken off again when it raises. The directory it puts on ``sys.path`` for the settings
    accessor beside it is taken off again once it is loaded."""
    path = _support().CHECKOUT.joinpath(*STEWARD_PARTS)
    loaded = sys.modules.get(STEWARD_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"the merge steward {path} is not a file"
    spec = importlib.util.spec_from_file_location(name=STEWARD_MODULE, location=path)
    assert spec is not None and spec.loader is not None, f"the merge steward {path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    search_path = list(sys.path)
    sys.modules[STEWARD_MODULE] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(STEWARD_MODULE, None)
        raise
    finally:
        sys.path[:] = search_path
    return module


def _push_workflow(*, repository: Any) -> str:
    """``TRAIN_WORKFLOW`` as ``.github/workflows/ci.yml``, committed by name on the clone's default branch and pushed
    authenticated; answers the commit."""
    target = repository.clone / WORKFLOW_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data=TRAIN_WORKFLOW.encode(encoding=TEXT_ENCODING))
    _git(repository=repository, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, WORKFLOW_FILE.as_posix()])
    _git(repository=repository, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, WORKFLOW_COMMIT_MESSAGE])
    sha = _git(repository=repository, arguments=[GIT_REV_PARSE, HEAD])
    _git(
        repository=repository,
        arguments=[GIT_PUSH, _support().ORIGIN_REMOTE, repository.default_branch],
        authenticated=True,
    )
    logger.info("Pushed the train workflow %s to %s at %s", WORKFLOW_FILE.as_posix(), repository.default_branch, sha)
    return sha


def _await_workflow_listed(*, repository: Any) -> None:
    """``call actions/list-repo-workflows`` lists ``.github/workflows/ci.yml``, within the bounded re-read."""
    _await(
        read=lambda: [
            workflow.get(FIELD_PATH)
            for workflow in _records(repository=repository, arguments=[CMD_CALL, OPERATION_LIST_WORKFLOWS])
        ],
        settled=lambda value: WORKFLOW_FILE.as_posix() in value,
        awaited=f"{OPERATION_LIST_WORKFLOWS} listing {WORKFLOW_FILE.as_posix()}",
        deadline_seconds=WORKFLOW_DEADLINE_SECONDS,
        pause_seconds=WORKFLOW_PAUSE_SECONDS,
    )


def _create_labels(*, repository: Any) -> None:
    """Each of ``LABELS``, created with ``call issues/create-label -f name=<label>``."""
    for label in LABELS:
        created = _record(
            repository=repository,
            arguments=[CMD_CALL, OPERATION_CREATE_LABEL, OPTION_RAW_FIELD, FIELD_NAME + FIELD_ASSIGNMENT + label],
        )
        assert created.get(FIELD_NAME) == label, f"the created label is {created}, not {label}"


def _create_issue(*, repository: Any, branch: str) -> int:
    """The issue of ``branch`` (``create-issue``, sent by the support module's ``create_issue``), labelled
    ``in-progress`` (``label-add``); answers its number."""
    title = ISSUE_TITLE.format(branch=branch)
    created = _support().create_issue(
        wrapper=repository.wrapper,
        arguments=[OPTION_TITLE, title, OPTION_BODY, ISSUE_BODY.format(branch=branch)],
        title=title,
    )
    assert isinstance(created, dict), f"the creation of the issue of {branch} answered no JSON object: {created!r}"
    number = _number(record=created)
    labelled = _records(repository=repository, arguments=[CMD_LABEL_ADD, str(number), OPTION_LABELS, LABEL_IN_PROGRESS])
    names = [label.get(FIELD_NAME) for label in labelled]
    assert LABEL_IN_PROGRESS in names, f"issue #{number} carries {names} after `{CMD_LABEL_ADD}`"
    logger.info("Created the issue #%s of %s", number, branch)
    return number


def _create_change(*, repository: Any, branch: str, issue: int, base: str) -> QueuedChange:
    """``branch`` pushed by the support module's ``push_branch`` from the default branch at ``base``, asserted to change
    exactly ``forge/<branch>.txt``, and its pull request (``create-pr`` into the default branch, body ``Refs
    #<issue>``, sent by the support module's ``create_pull_request``)."""
    support = _support()
    head = support.push_branch(git=repository.git, default_branch=repository.default_branch, branch=branch)
    changed = _git(repository=repository, arguments=[GIT_DIFF, GIT_NAME_ONLY_OPTION, base, head]).splitlines()
    expected = [BRANCH_FILE_FORMAT.format(branch=branch)]
    assert changed == expected, f"the branch {branch} at {head} changes {changed} on {base}, not {expected}"
    created = support.create_pull_request(
        wrapper=repository.wrapper,
        head=branch,
        base=repository.default_branch,
        title=PULL_TITLE.format(branch=branch),
        body=PULL_BODY.format(issue=issue),
    )
    assert isinstance(created, dict), (
        f"the creation of the pull request of {branch} answered no JSON object: {created!r}"
    )
    pull = _number(record=created)
    logger.info("Opened the pull request #%s of %s, referencing the issue #%s", pull, branch, issue)
    return QueuedChange(branch=branch, head=head, issue=issue, pull=pull)


def _write_settings(*, repository: Any, steward: Mapping[str, Any]) -> Path:
    """``{"delivery": {...}}`` (D12 "The steward, in process"), ``steward`` its ``delivery.steward`` settings, as
    ``framework.json`` in the workspace, the parent of the clone; answers its path."""
    document = {
        NAMESPACE_DELIVERY: {
            MEMBER_MERGE: MERGE_STEWARD,
            MEMBER_VERIFICATION: VERIFICATION_WATCHER,
            MEMBER_TRUNK: repository.default_branch,
            MEMBER_HOST: HOST_GITHUB,
            MEMBER_STEWARD: dict(steward),
        }
    }
    path = repository.clone.parent / SETTINGS_FILE_NAME
    path.write_bytes(data=(json.dumps(obj=document, indent=JSON_INDENT) + LINE_END).encode(encoding=TEXT_ENCODING))
    return path


def _set_up_queue(*, repository: Any, branches: Sequence[str]) -> Tuple[str, List[QueuedChange]]:
    """D12's setup (issue #102 D14: shared, ``branches`` its parameter): ``TRAIN_WORKFLOW`` pushed and awaited, the
    labels, one issue per branch of ``branches``, then each branch with its pull request, in that order, their numbers
    rising (asserted); answers the workflow commit and the changes, in the order of ``branches``."""
    workflow_sha = _push_workflow(repository=repository)
    _await_workflow_listed(repository=repository)
    _create_labels(repository=repository)
    issues = [_create_issue(repository=repository, branch=branch) for branch in branches]
    changes = [
        _create_change(repository=repository, branch=branch, issue=issue, base=workflow_sha)
        for branch, issue in zip(branches, issues)
    ]
    pulls = [change.pull for change in changes]
    assert all(lower < upper for lower, upper in zip(pulls, pulls[1:])), (
        f"the pull requests of {list(branches)} are {', '.join(f'#{pull}' for pull in pulls)}: their numbers do not "
        "rise"
    )
    return workflow_sha, changes


@contextmanager
def _steward_in_process(*, repository: Any, steward_settings: Mapping[str, Any]) -> Iterator[Tuple[Any, Any]]:
    """D12 "The steward, in process" (issue #102 D14: shared, the settings its parameter): the steward module loaded,
    ``steward_settings`` written and read with ``load_settings``, its ``Git`` in the clone with the suite's credential
    helper, its ``GitHubAPI`` with the test token, then a ``Steward``; yields the steward and its host, and closes the
    steward's ``Git`` afterwards, whether the body returned or raised."""
    support = _support()
    module = _load_steward()
    settings = module.load_settings(path=_write_settings(repository=repository, steward=steward_settings))
    git = module.Git(
        cwd=repository.clone,
        user_name=str(settings.steward[MEMBER_GIT_USER_NAME]),
        user_email=str(settings.steward[MEMBER_GIT_USER_EMAIL]),
    )
    try:
        git.extra.extend(support.credential_helper_arguments(clone=repository.clone))
        token = support.read_test_token(path=repository.clone / support.CLONE_CREDENTIAL_FILE)
        host = module.GitHubAPI(token=token, settings=settings, git=git)
        steward = module.Steward(settings=settings, git=git, host=host, report=module.Report())
        yield steward, host
    finally:
        git.close()


@pytest.fixture(scope="module")
def steward_queue(worker_id: str) -> Iterator[FailingPrStewardQueue]:
    """This scenario's own repository (#100 UB-11) and what D12 sets up in it, then the steward in process with one
    batch in flight (``batches_in_flight`` 1, issue #102 UB-12); afterwards the steward's ``Git`` is closed and
    ``provision`` deletes the repository and removes the workspace.

    ``worker_id`` is xdist's fixture: any value but ``master`` raises ``ForgeSetupError`` before anything is created.
    The workspace is a fresh ``tempfile.mkdtemp`` directory; ``provision`` creates ``<workspace>/clone``, to which both
    runners are bound.
    """
    support = _support()
    support.refuse_distributed_run(worker_id=worker_id)
    workspace = Path(tempfile.mkdtemp(prefix=WORKSPACE_PREFIX))
    clone = workspace / support.CLONE_DIRECTORY
    with support.provision(
        checkout=support.CHECKOUT,
        workspace=workspace,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
        git=support.SubprocessGitRunner(clone=clone),
    ) as repository:
        workflow_sha, changes = _set_up_queue(repository=repository, branches=CHANGE_BRANCHES)
        culprit, first, second = changes
        with _steward_in_process(repository=repository, steward_settings=FAILING_PR_STEWARD_SETTINGS) as (
            steward,
            host,
        ):
            yield FailingPrStewardQueue(
                repository=repository,
                steward=steward,
                host=host,
                workflow_sha=workflow_sha,
                culprit=culprit,
                first=first,
                second=second,
            )


@pytest.fixture(scope="module")
def stacked_queue(worker_id: str) -> Iterator[StackedStewardQueue]:
    """Issue #102 D14: this scenario's own repository (DL-011), made as ``steward_queue``'s is, and in it D12's setup
    with the branches ``steward-stack-first`` and ``steward-stack-second``, then the steward in process with
    ``batch_size`` 1 and ``batches_in_flight`` 2; afterwards the steward's ``Git`` is closed and ``provision`` deletes
    the repository and removes the workspace.

    ``worker_id`` is xdist's fixture: any value but ``master`` raises ``ForgeSetupError`` before anything is created.
    The workspace is a fresh ``tempfile.mkdtemp`` directory of its own; ``provision`` creates ``<workspace>/clone``, to
    which both runners are bound.
    """
    support = _support()
    support.refuse_distributed_run(worker_id=worker_id)
    workspace = Path(tempfile.mkdtemp(prefix=STACKED_WORKSPACE_PREFIX))
    clone = workspace / support.CLONE_DIRECTORY
    with support.provision(
        checkout=support.CHECKOUT,
        workspace=workspace,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
        git=support.SubprocessGitRunner(clone=clone),
    ) as repository:
        workflow_sha, changes = _set_up_queue(repository=repository, branches=STACK_BRANCHES)
        first, second = changes
        with _steward_in_process(repository=repository, steward_settings=STACKED_STEWARD_SETTINGS) as (steward, host):
            yield StackedStewardQueue(
                repository=repository,
                steward=steward,
                host=host,
                workflow_sha=workflow_sha,
                first=first,
                second=second,
            )


# ---------------------------------------------------------------------------------------------------------------------
# The rounds
# ---------------------------------------------------------------------------------------------------------------------


def _queued_pulls(*, repository: Any) -> List[int]:
    """The pull requests of the open ``queue`` list, ``call issues/list-for-repo --query state=open --query
    labels=queue`` (the listing ``GitHubAPI.queued_prs`` reads), sorted."""
    items = _records(
        repository=repository,
        arguments=[
            CMD_CALL,
            OPERATION_LIST_ISSUES,
            OPTION_QUERY,
            QUERY_STATE + FIELD_ASSIGNMENT + STATE_OPEN,
            OPTION_QUERY,
            QUERY_LABELS + FIELD_ASSIGNMENT + LABEL_QUEUE,
        ],
    )
    return sorted(_number(record=item) for item in items if FIELD_PULL_REQUEST in item)


def _await_queue_listed(*, queue: StewardQueue) -> None:
    """The open ``queue`` list holds exactly the pull requests of the queue's changes, within the bounded re-list (#93
    DL-024)."""
    expected = sorted(change.pull for change in queue.changes)
    _await(
        read=lambda: _queued_pulls(repository=queue.repository),
        settled=lambda value: value == expected,
        awaited=f"the open {LABEL_QUEUE} list holding exactly the pull requests {expected}",
        deadline_seconds=LIST_DEADLINE_SECONDS,
        pause_seconds=LIST_PAUSE_SECONDS,
    )


def _enqueue(*, queue: StewardQueue) -> None:
    """``Steward.enqueue`` of each of the queue's changes, in the order of ``changes`` (the culprit, first and second;
    or first and second), each exiting 0."""
    for change in queue.changes:
        exit_code = queue.steward.enqueue(number=change.pull, allow_pending=False)
        assert exit_code == STEWARD_EXIT_OK, f"`enqueue {change.pull}` ({change.branch}) exited {exit_code}"


def _tick(*, queue: StewardQueue, round_number: int) -> None:
    """One ``Steward.tick``, which exits 0."""
    logger.info("Steward tick %s", round_number)
    exit_code = queue.steward.tick()
    assert exit_code == STEWARD_EXIT_OK, f"steward tick {round_number} exited {exit_code}"


def _assert_one_batch_holding_the_culprit(*, queue: FailingPrStewardQueue) -> None:
    """After tick 1: the trains in flight are one batch of three cumulative trains, no solo train among them, and each
    names the culprit in its ``Steward-PRs``."""
    trains = _read_trains(repository=queue.repository)
    batches = sorted({train.batch for train in trains})
    ordinary = len(batches) == 1 and all(train.solo is None for train in trains)
    assert ordinary and len(trains) == len(queue.changes), (
        f"tick 1 left in flight {trains}, not one batch of {len(queue.changes)} ordinary trains"
    )
    without = [train.branch for train in trains if queue.culprit.pull not in train.prs]
    assert not without, f"the trains {without} of tick 1 do not hold the culprit #{queue.culprit.pull}: {trains}"


def _assert_nothing_landed(*, queue: FailingPrStewardQueue) -> None:
    """After tick 2: the trunk is still the workflow commit, and the culprit carries ``queue`` and ``queue-retried``
    (AC-2.1)."""
    trunk = _trunk(repository=queue.repository)
    assert trunk == queue.workflow_sha, (
        f"after tick 2 the trunk is {trunk}, not the workflow commit {queue.workflow_sha}"
    )
    labels = _label_names(record=_pull(repository=queue.repository, number=queue.culprit.pull))
    missing = [label for label in (LABEL_QUEUE, LABEL_RETRIED) if label not in labels]
    assert not missing, f"after tick 2 the culprit #{queue.culprit.pull} carries {labels}, without {missing}"


def _assert_retried_alone(*, queue: FailingPrStewardQueue) -> Tuple[RemoteTrain, RemoteTrain]:
    """After tick 2 (AC-2.2): one solo train in flight, whose ``Steward-Solo`` names the culprit alone, beside one batch
    whose trains' ``Steward-PRs`` name only first and second, its last train naming both; answers that last train and
    the solo train."""
    trains = _read_trains(repository=queue.repository)
    solos = [train for train in trains if train.solo is not None]
    assert [train.solo for train in solos] == [(queue.culprit.pull,)], (
        f"after tick 2 the trains carrying {TRAILER_SOLO} are {solos}, not one naming the culprit #{queue.culprit.pull}"
    )
    batch = [train for train in trains if train.solo is None]
    expected = sorted([queue.first.pull, queue.second.pull])
    named = sorted({number for train in batch for number in train.prs})
    assert len({train.batch for train in batch}) == 1 and named == expected, (
        f"after tick 2 the ordinary trains are {batch}: not one batch whose {TRAILER_PRS} name only {expected}"
    )
    last = max(batch, key=lambda train: train.index)
    assert sorted(last.prs) == expected, f"the batch's last train {last} does not hold both of {expected}"
    return last, solos[0]


def _assert_change_landed(*, repository: Any, change: QueuedChange, sha: str) -> None:
    """``change``'s pull request carries a ``merge-steward: landed <sha> (PR #<n>,`` comment and is closed or
    merged."""
    start = LANDED_COMMENT_START.format(sha=sha, number=change.pull)
    _await_comment(
        repository=repository,
        number=change.pull,
        accepts=lambda body: body.startswith(start),
        awaited=f"starting {start!r}",
    )
    pull = _pull(repository=repository, number=change.pull)
    found = (pull.get(FIELD_STATE), pull.get(FIELD_MERGED))
    assert found[0] == STATE_CLOSED or found[1] is True, (
        f"the landed pull request #{change.pull} ({change.branch}) reads (state, merged) {found}"
    )


def _assert_batch_landed(*, queue: FailingPrStewardQueue, last: RemoteTrain) -> None:
    """After tick 3 (AC-2.6, AC-5.1): the trunk is the batch's last train as read after tick 2, first and second
    landed, and no train branch remains."""
    trunk = _trunk(repository=queue.repository)
    assert trunk == last.sha, f"after tick 3 the trunk is {trunk}, not the batch's last train {last}"
    for change in (queue.first, queue.second):
        _assert_change_landed(repository=queue.repository, change=change, sha=last.sha)
    remaining = _remote_trains(repository=queue.repository)
    assert not remaining, f"after tick 3 the train branches {remaining} remain"


def _assert_culprit_returned(*, queue: FailingPrStewardQueue, solo_url: str) -> None:
    """After tick 3 (AC-3.1, AC-3.2): the culprit carries ``queue-failed`` and neither queue label; its issue carries
    ``needs-rework`` and not ``in-progress``, with a comment of its leaving the queue that names the failed solo retry
    and the solo train's run link."""
    culprit = queue.culprit
    labels = _label_names(record=_pull(repository=queue.repository, number=culprit.pull))
    kept = [label for label in (LABEL_QUEUE, LABEL_RETRIED) if label in labels]
    assert LABEL_FAILED in labels and not kept, (
        f"after tick 3 the culprit #{culprit.pull} carries {labels}: not {LABEL_FAILED} without {LABEL_QUEUE} and "
        f"{LABEL_RETRIED}"
    )
    issue = _label_names(record=_issue(repository=queue.repository, number=culprit.issue))
    assert LABEL_REWORK in issue and LABEL_IN_PROGRESS not in issue, (
        f"after tick 3 the culprit's issue #{culprit.issue} carries {issue}: not {LABEL_REWORK} without "
        f"{LABEL_IN_PROGRESS}"
    )
    left = LEFT_THE_QUEUE.format(number=culprit.pull)
    _await_comment(
        repository=queue.repository,
        number=culprit.issue,
        accepts=lambda body: left in body and RED_SOLO_REASON in body and solo_url in body,
        awaited=f"holding {left!r}, {RED_SOLO_REASON!r} and the solo train's run link {solo_url}",
    )


def test_a_batch_lands_past_a_failing_pr(steward_queue: FailingPrStewardQueue) -> None:
    """AC-5.1 (end to end AC-2.1, AC-2.2, AC-2.6, AC-3.1, AC-3.2): the three enqueues, then tick, wait, tick, wait,
    tick; the batch of first and second lands by fast-forward past the culprit, which is retried alone beside it and
    then leaves the queue, its issue returned as needs-rework."""
    queue = steward_queue
    _enqueue(queue=queue)
    _await_queue_listed(queue=queue)
    _tick(queue=queue, round_number=1)
    _assert_one_batch_holding_the_culprit(queue=queue)
    _await_trains_finished(queue=queue, after="tick 1")
    _tick(queue=queue, round_number=2)
    _assert_nothing_landed(queue=queue)
    last, solo = _assert_retried_alone(queue=queue)
    states = _await_trains_finished(queue=queue, after="tick 2")
    solo_url = states[solo.branch][1]
    assert solo_url, f"the solo train {solo.branch} reads no run link: {states[solo.branch]}"
    _tick(queue=queue, round_number=3)
    _assert_batch_landed(queue=queue, last=last)
    _assert_culprit_returned(queue=queue, solo_url=solo_url)


# ---------------------------------------------------------------------------------------------------------------------
# The rounds of the stacked scenario (issue #102 D14)
# ---------------------------------------------------------------------------------------------------------------------


def _assert_two_stacked_batches(*, queue: StackedStewardQueue) -> Tuple[RemoteTrain, RemoteTrain]:
    """After tick 1 (AC-1.3, AC-1.4): the trains in flight are two ordinary batches of one train each, the lower one's
    ``Steward-PRs`` naming first alone and its ``Steward-Base`` the trunk, the upper one's ``Steward-PRs`` naming
    second alone and its ``Steward-Base`` the lower train's SHA; answers the lower and the upper train."""
    trunk = _trunk(repository=queue.repository)
    trains = _read_trains(repository=queue.repository)
    batches = {train.batch for train in trains}
    ordinary = all(train.solo is None for train in trains)
    assert ordinary and len(trains) == len(queue.changes) and len(batches) == len(trains), (
        f"tick 1 left in flight {trains}, not {len(queue.changes)} ordinary batches of one train each"
    )
    on_trunk = [train for train in trains if train.base == trunk]
    assert len(on_trunk) == 1, (
        f"after tick 1 the trains whose {TRAILER_BASE} is the trunk {trunk} are {on_trunk}, not one: {trains}"
    )
    lower = on_trunk[0]
    upper = [train for train in trains if train.branch != lower.branch][0]
    assert lower.prs == (queue.first.pull,), (
        f"the lower batch's train {lower} names in its {TRAILER_PRS} {lower.prs}, not first #{queue.first.pull} alone"
    )
    assert upper.prs == (queue.second.pull,), (
        f"the upper batch's train {upper} names in its {TRAILER_PRS} {upper.prs}, not second #{queue.second.pull} alone"
    )
    assert upper.base == lower.sha, (
        f"the upper batch's train {upper} has the {TRAILER_BASE} {upper.base}, not the lower train's SHA {lower.sha}"
    )
    return lower, upper


def _assert_stack_landed(
    *, queue: StackedStewardQueue, lower: RemoteTrain, upper: RemoteTrain, states: Mapping[str, Tuple[str, str]]
) -> None:
    """After tick 2 (AC-2.1, AC-2.4, AC-5.3): the trunk is the upper train as read after tick 1, first landed with the
    lower train's SHA and second with the upper train's, and no train branch remains; ``states``, the trains' CI
    states and run links after tick 1, are named when the trunk is not the upper train."""
    trunk = _trunk(repository=queue.repository)
    assert trunk == upper.sha, (
        f"after tick 2 the trunk is {trunk}, not the upper batch's train {upper}; the lower train is {lower}; the "
        f"trains' CI states after tick 1 were {states}"
    )
    _assert_change_landed(repository=queue.repository, change=queue.first, sha=lower.sha)
    _assert_change_landed(repository=queue.repository, change=queue.second, sha=upper.sha)
    remaining = _remote_trains(repository=queue.repository)
    assert not remaining, f"after tick 2 the train branches {remaining} remain"


def test_two_stacked_batches_land(stacked_queue: StackedStewardQueue) -> None:
    """Issue #102 AC-5.3 (end to end AC-1.3, AC-1.4, AC-2.1, AC-2.4): the two enqueues, then tick, wait, tick; with
    ``batches_in_flight`` 2 and ``batch_size`` 1, tick 1 builds the batch of second on the train of the batch of first,
    and tick 2 lands both by fast-forward, the upper on the lower."""
    queue = stacked_queue
    _enqueue(queue=queue)
    _await_queue_listed(queue=queue)
    _tick(queue=queue, round_number=1)
    lower, upper = _assert_two_stacked_batches(queue=queue)
    states = _await_trains_finished(queue=queue, after="tick 1")
    _tick(queue=queue, round_number=2)
    _assert_stack_landed(queue=queue, lower=lower, upper=upper, states=states)
