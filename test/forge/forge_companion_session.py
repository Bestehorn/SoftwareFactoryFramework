"""F:companion_session (issue #186, design.md C8 steps 1 to 9; AC-9.1): a no-commit clone of this run's repository,
bound to a companion repository, runs its tracker steps on the companion and writes only its pull request to the
target, against github.com.

The steps, in one test, in the design's order, on the session's repository ``ephemeral_repository`` (the target):

1. Target issue T, through the fixture's committed clone (``ephemeral_repository.wrapper``): labelled
   ``forge-companion-target``, the label made first with ``label create``, as ``forge_no_commit_session.py`` labels its
   issue, and sent by the support module's ``create_issue`` (``_target_issue``).
2. Inside the support module's ``companion_repository``, the run's second repository ``sff-test-<run id>-companion``
   (``companion_name``), deleted when the ``with`` ends: the companion checkout ``<workspace>/companion-checkout``,
   prepared by ``prepare_companion_checkout``, and a committed reader clone of the companion
   ``<workspace>/companion-reader-clone``, prepared by ``prepare_clone``; the workspace is the parent of the fixture's
   clone.
3. The no-commit clone of the target ``<workspace>/companion-session-clone``, never ``forge_no_commit_session.py``'s
   directory, prepared as that module's ``_no_commit_clone`` prepares its own (``prepare_clone``, then
   ``fetch_seed``). The product ``src/payload/scripts/install_mode.py set --mode no-commit --disclosure not-required``
   and then ``install_mode.py companion bind --path <checkout>`` run there, each through the support module's
   ``_invoke_together``, that clone their one working directory, as ``sys.executable -X sff_test_marker <script>
   <arguments>``: the first exits 0 printing ``recorded no-commit`` and ``recorded disclosure not-required``, the
   mode record a file in the clone's git common directory; the second exits 0 and its last line is ``bound
   <checkout>``, the checkout resolved with forward slashes, the root record ``framework-root.json`` a file there.
4. Snapshot S0 through the fixture's committed clone (``_snapshot``): every issue and pull request of the target,
   ``call issues/list-for-repo --query state=all``, keyed by kind and number, each with its state, label names,
   assignee logins and comment ids (``get-issue-comments``), and the target's labels (``call
   issues/list-labels-for-repo``), as name, description and colour. The listing is read again every
   ``LIST_PAUSE_SECONDS`` until it holds T, within ``LIST_DEADLINE_SECONDS``, so a listing that lags behind T's
   creation is never S0.
5. In the no-commit clone: companion issue X (``_companion_issue``, the support module's ``create_issue``), its body
   ``Target: <T's URL>`` and one unticked task item; ``start-issue X --host forge-host-companion --run-id
   forge-run-companion``, the claimer arguments ``forge_claim_race.py`` passes; ``label-add X --labels
   forge-companion-added``; ``checklist X --tick <item>``; and a second companion issue naming T's URL
   (``_second_companion_issue``). Each creation answers the companion's ``html_url`` for its number, and each write
   is read back through the reader clone: X itself, its claim label ``sff-claim-X`` (``call issues/get-label``) with
   the claimer's description, its ``in-progress`` label and the token's login (``call users/get-authenticated``)
   among its assignees, its added label, its ticked item, and the second issue.
6. The branch ``forge-companion-session`` pushed from the fixture's committed clone (``push_branch``: the bind moved
   the no-commit clone's credential into the companion, so that clone's git has none), its pull request opened from
   the no-commit clone (``_open_pull``, the support module's ``create_pull_request``), answering the target's
   ``html_url`` and open at the pushed commit, and ``list-prs --head forge-companion-session``, through the fixture's
   clone, listing exactly it, open, within the bounded re-list.
7. ``comment-issue X --body <the pull request's URL>``, read back through the reader clone until X's comments hold it,
   marked as the wrapper stores every comment it writes (issue #97), within ``COMMENT_DEADLINE_SECONDS``; then
   ``update-issue X --state closed``, X read back closed.
8. A tracker write naming the target, from the no-commit clone: ``call issues/create-comment`` with the support
   module's ``target_path_arguments`` and T's number exits 2, its standard error exactly one ``ERROR:`` line, design
   § Error handling's refusal of a tracker-write ``call`` naming another repository, for the verb ``call``, the
   companion and the target.
9. Snapshot S1, read as S0 and read again until it holds the pull request: every item of S0 as S0 holds it, the
   target's labels as S0's, and the keys S1 holds beyond S0 exactly the pull request's, open.

The lines and names checked are this module's own literals, taken from the design (C8, § Error handling) and from
``install_mode.py``'s usage text, never read from the code under test. The support module is
``sys.modules["forge_ephemeral"]``, which ``conftest.py`` registers when it loads ``ephemeral.py`` by path; it is read
inside the test body (DL-005). No ``subprocess`` is imported and no wrapper's entry point is read here: every process
is started by the support module, every product-wrapper process with the test marker. Every issue, label, branch and
pull request lives in the run's repository or its companion; the companion's teardown deletes the companion by its own
name, the session's teardown deletes the run's repository, and its ``remove_tree`` of the workspace removes the three
clones and their credential files. No branch touches ``.github/workflows/`` (``push_branch`` adds one file under
``forge/``), so no workflow runs. Nothing here runs locally: the forge job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Sequence, Tuple

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

# The mode script (issue #172 design C2, issue #174 design D5 and D6) under the checkout, started as
# forge_no_commit_session.py `_set_mode` starts it; its `set` and `companion bind`, and the lines they print.
MODE_SCRIPT_PARTS = ("src", "payload", "scripts", "install_mode.py")
INTERPRETER_OPTION = "-X"
TEST_MARKER_OPTION = "sff_test_marker"
MODE_SET = "set"
MODE_COMPANION = "companion"
MODE_BIND = "bind"
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
OPTION_PATH = "--path"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_NOT_REQUIRED = "not-required"
MODE_EXIT_OK = 0
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
LINE_BOUND = "bound {checkout}"
#: The mode record and the root record, in the clone's git common directory (issue #177, issue #182 design D1).
RECORD_FILENAME = "framework-install-mode.json"
ROOT_RECORD_FILENAME = "framework-root.json"

#: C8 steps 2 and 3: this module's own directories under the session's workspace, beside the fixture's clone.
COMPANION_CHECKOUT_DIRECTORY = "companion-checkout"
READER_DIRECTORY = "companion-reader-clone"
NO_COMMIT_DIRECTORY = "companion-session-clone"

GIT_EXIT_OK = 0
WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a refusal before any request: the companion refusals among them (design C3).
WRAPPER_EXIT_REFUSED = 2
ARGUMENT_SEPARATOR = " "
#: The product wrapper logs a refusal as ``ERROR: <message>`` (``LOG_FORMAT`` of ``github_wrapper.py``).
ERROR_PREFIX = "ERROR: "
#: Design § Error handling: a tracker-write ``call`` naming another repository than the companion (AC-3.1).
DESTINATION_LINE = (
    "{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; "
    "nothing was sent"
)
FULL_NAME_SEPARATOR = "/"
#: The web address GitHub answers for an issue and for a pull request (docs.github.com "Get an issue", "Get a pull
#: request"): ``html_url``.
ITEM_URL = "https://github.com/{owner}/{name}/{path}/{number}"
ISSUE_PATH = "issues"
PULL_PATH = "pull"

# The product wrapper's subcommands and records this module sends (src/payload/scripts/github_api/commands/).
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
CMD_LIST_PRS = "list-prs"
CMD_START_ISSUE = "start-issue"
CMD_LABEL_ADD = "label-add"
CMD_CHECKLIST = "checklist"
CMD_COMMENT_ISSUE = "comment-issue"
CMD_UPDATE_ISSUE = "update-issue"
CMD_CALL = "call"
GROUP_LABEL = "label"
VERB_CREATE = "create"
OPERATION_LIST_ISSUES = "issues/list-for-repo"
OPERATION_LIST_LABELS = "issues/list-labels-for-repo"
OPERATION_GET_LABEL = "issues/get-label"
#: A write record (``POST``) of the tracker: in companion mode it may name the companion alone (design C3 step 5).
OPERATION_CREATE_COMMENT = "issues/create-comment"
OPERATION_AUTHENTICATED_USER = "users/get-authenticated"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_LABELS = "--labels"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_STATE = "--state"
OPTION_TICK = "--tick"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
OPTION_HEAD = "--head"
PARAMETER_ISSUE_NUMBER = "issue_number"
PARAMETER_NAME = "name"
QUERY_STATE = "state"
FIELD_ASSIGNMENT = "="
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"

# The fields of the printed records: an issue, a label, an issue comment, a pull request, the authenticated user
# (docs.github.com "Get an issue", "Get a label", "List issue comments", "Get a pull request", "Get the authenticated
# user"), and the start's verdict (issue #101 design D3).
FIELD_NUMBER = "number"
FIELD_STATE = "state"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_NAME = "name"
FIELD_DESCRIPTION = "description"
FIELD_COLOR = "color"
FIELD_LOGIN = "login"
FIELD_ID = "id"
FIELD_HTML_URL = "html_url"
#: The member ``issues/list-for-repo`` gives a pull request and no issue.
FIELD_PULL_REQUEST = "pull_request"
FIELD_HEAD = "head"
FIELD_REF = "ref"
FIELD_SHA = "sha"
KEY_CLAIMED = "claimed"
KEY_VERIFIED = "verified"

#: The kinds an item of the target is keyed by, beside its number.
KIND_ISSUE = "issue"
KIND_PULL_REQUEST = "pull request"

# Issue #101 design D2: the claim label of issue N and its description, and the canonical in-progress label; issue #97
# design D1: the comment marker the wrapper ends every comment it writes with, after a blank line.
LABEL_IN_PROGRESS = "in-progress"
CLAIM_LABEL_FORMAT = "sff-claim-{number}"
CLAIM_DESCRIPTION_FORMAT = "host={host} run={run}"
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"

# What the test creates: the target's issue and its label, the companion's issues, label and claimer.
TARGET_LABEL = "forge-companion-target"
TARGET_LABEL_COLOR = "0e8a16"
TARGET_TITLE = "The target issue a companion session leaves as it found it, of the forge run {run_id}"
TARGET_BODY = "An issue of the target that the forge suite's companion session names and does not write."
COMPANION_LABEL = "forge-companion-added"
CLAIMER_HOST = "forge-host-companion"
CLAIMER_RUN = "forge-run-companion"
#: Design § Data: the line a companion issue names its target item with.
TARGET_LINE = "Target: {url}"
PARAGRAPH_BREAK = "\n\n"
TASK_MARK = "- [ ] "
TICKED_MARK = "- [x] "
TASK_ITEM = "The task item the companion session ticks"
COMPANION_TITLE = "The companion issue of the forge run {run_id}"
SECOND_TITLE = "The second companion issue of the forge run {run_id}"
SECOND_BODY = "A second companion issue about the same target issue."
REFUSED_COMMENT = "A comment the companion session does not post on the target."

# C8 step 6: the pull request, from a branch the fixture's clone pushes; its body names the target item (C7, AC-7.2).
PULL_BRANCH = "forge-companion-session"
PULL_TITLE = "The pull request of {branch} from a companion session of the forge run {run_id}"
PULL_BODY = "The pull request the forge suite's companion session opens from {branch}.\n\nRefs {url}"

#: The bounded re-list of the target's items and of a head's open pull requests, as forge_no_commit_session.py waits.
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0
#: The bounded re-read of an issue's comments, as forge_claim_race.py waits for its claim record comment.
COMMENT_PAUSE_SECONDS = 2.0
COMMENT_DEADLINE_SECONDS = 120.0

#: An item of the target: its kind (``KIND_ISSUE`` or ``KIND_PULL_REQUEST``) and its number.
ItemKey = Tuple[str, int]


@dataclass(frozen=True)
class ReaderClone:
    """C8 step 2: the committed reader clone of the companion, the git runner and product-wrapper runner bound to it."""

    clone: Path
    git: Any
    wrapper: Any


@dataclass(frozen=True)
class NoCommitClone:
    """C8 step 3: the no-commit clone of the target, the git runner and product-wrapper runner bound to it, and its git
    common directory, which holds its mode record and, once bound, its root record."""

    clone: Path
    git: Any
    wrapper: Any
    common: Path


@dataclass(frozen=True)
class CreatedItem:
    """An issue or pull request this module created: its number and its web address (``html_url``)."""

    number: int
    url: str


@dataclass(frozen=True)
class ItemRead:
    """C8 steps 4 and 9: what the companion session must leave as it was of one item of the target: its state, its
    label names and assignee logins, each sorted, and its comment ids in their order."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    comments: Tuple[Any, ...]


@dataclass(frozen=True)
class TargetSnapshot:
    """C8 steps 4 and 9: every item of the target, by its key, and the target's labels as sorted triples of name,
    description and colour."""

    items: Mapping[ItemKey, ItemRead]
    labels: Tuple[Tuple[str, Any, Any], ...]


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


def _run(*, wrapper: Any, arguments: Sequence[str]) -> Any:
    """The ``Invocation`` of the product wrapper ``wrapper`` starts, run with ``arguments``."""
    return wrapper.run(arguments=list(arguments))


def _answer(*, wrapper: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``; an exit other than 0 fails the test with what it
    printed."""
    invocation = _run(wrapper=wrapper, arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation.json()


def _record(*, wrapper: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product wrapper printed for ``arguments``."""
    answer = _answer(wrapper=wrapper, arguments=arguments)
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, wrapper: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product wrapper printed for ``arguments``."""
    answer = _answer(wrapper=wrapper, arguments=arguments)
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _git_output(*, git: Any, arguments: Sequence[str]) -> str:
    """The standard output, stripped, of git run with ``arguments`` through ``git``, after asserting its exit 0."""
    invocation = git.run(arguments=list(arguments))
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return str(invocation.stdout).strip()


def _full_name(*, owner: str, name: str) -> str:
    """A repository as ``<owner>/<name>``."""
    return owner + FULL_NAME_SEPARATOR + name


def _created(*, answer: Any, subject: str, owner: str, name: str, path: str) -> CreatedItem:
    """The item a creation answered, ``subject`` naming it: a JSON object with an integer ``number`` whose
    ``html_url`` is ``https://github.com/<owner>/<name>/<path>/<number>``, so it lives in that repository."""
    assert isinstance(answer, dict), f"the creation of {subject} answered no JSON object: {answer!r}"
    number = answer.get(FIELD_NUMBER)
    assert isinstance(number, int), f"the creation of {subject} answered no integer {FIELD_NUMBER}: {answer}"
    url = answer.get(FIELD_HTML_URL)
    expected = ITEM_URL.format(owner=owner, name=name, path=path, number=number)
    assert url == expected, (
        f"the creation of {subject} answered the {FIELD_HTML_URL} {url!r}, not {expected!r} of "
        f"{_full_name(owner=owner, name=name)}"
    )
    return CreatedItem(number=number, url=expected)


def _marks(*, issue: Mapping[str, Any]) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """An issue's label names and assignee logins, each sorted."""
    labels = tuple(sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS]))
    assignees = tuple(sorted(str(user[FIELD_LOGIN]) for user in issue[FIELD_ASSIGNEES]))
    return labels, assignees


# ---------------------------------------------------------------------------------------------------------------------
# Step 1: the target issue
# ---------------------------------------------------------------------------------------------------------------------


def _target_issue(*, repository: Any) -> CreatedItem:
    """C8 step 1, through the fixture's committed clone: ``label create`` of ``TARGET_LABEL``, then ``--title <title>
    --body <TARGET_BODY> --labels <TARGET_LABEL>`` sent by the support module's ``create_issue``. Answers T, asserted
    open, carrying ``TARGET_LABEL`` alone, at the target's address."""
    label_arguments = [GROUP_LABEL, VERB_CREATE, OPTION_NAME, TARGET_LABEL, OPTION_COLOR, TARGET_LABEL_COLOR]
    label = _record(wrapper=repository.wrapper, arguments=label_arguments)
    assert label.get(FIELD_NAME) == TARGET_LABEL, f"`{_command(arguments=label_arguments)}` printed {label}"
    title = TARGET_TITLE.format(run_id=repository.run_id)
    issue = _support().create_issue(
        wrapper=repository.wrapper,
        arguments=[OPTION_TITLE, title, OPTION_BODY, TARGET_BODY, OPTION_LABELS, TARGET_LABEL],
        title=title,
    )
    target = _created(
        answer=issue,
        subject=f"the target issue {title!r}",
        owner=repository.owner,
        name=repository.name,
        path=ISSUE_PATH,
    )
    labels, _ = _marks(issue=issue)
    assert labels == (TARGET_LABEL,) and issue.get(FIELD_STATE) == STATE_OPEN, (
        f"the target issue #{target.number} is {issue.get(FIELD_STATE)!r} and carries {labels}, not open with "
        f"({TARGET_LABEL!r},)"
    )
    logger.info("Created the target issue #%s through the committed clone", target.number)
    return target


# ---------------------------------------------------------------------------------------------------------------------
# Steps 2 and 3: the companion's checkout, its reader clone, the no-commit clone and the bind
# ---------------------------------------------------------------------------------------------------------------------


def _assert_companion_named(*, repository: Any, companion: Any) -> None:
    """C8 step 2: the companion the support module created is the test organization's ``companion_name`` of the run,
    so it is a second ``sff-test-*`` repository (AC-9.1)."""
    expected = _support().companion_name(run_id=repository.run_id)
    created = _full_name(owner=companion.owner, name=companion.name)
    assert (companion.owner, companion.name) == (repository.owner, expected), (
        f"the run's companion is {created}, not {_full_name(owner=repository.owner, name=expected)}"
    )


def _companion_checkout(*, repository: Any, companion: Any) -> Path:
    """C8 step 2: the companion checkout ``<workspace>/companion-checkout``, the workspace the parent of the fixture's
    clone, prepared by the support module's ``prepare_companion_checkout`` with the test token, the companion's name and
    default branch, and a git runner bound to it."""
    support = _support()
    checkout = repository.clone.parent / COMPANION_CHECKOUT_DIRECTORY
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    support.prepare_companion_checkout(
        checkout=checkout,
        token=token,
        name=companion.name,
        default_branch=companion.default_branch,
        git=support.SubprocessGitRunner(clone=checkout),
    )
    logger.info("Prepared the companion checkout %s", checkout)
    return checkout


def _reader_clone(*, repository: Any, companion: Any) -> ReaderClone:
    """C8 step 2: the committed reader clone ``<workspace>/companion-reader-clone`` of the companion, prepared by the
    support module's ``prepare_clone`` with the test token, its product-wrapper runner bound to it, so every record it
    sends targets the companion."""
    support = _support()
    clone = repository.clone.parent / READER_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    support.prepare_clone(clone=clone, token=token, name=companion.name, git=git)
    logger.info("Prepared the companion's reader clone %s", clone)
    return ReaderClone(clone=clone, git=git, wrapper=support.SubprocessWrapperRunner(directory=clone))


def _no_commit_clone(*, repository: Any) -> NoCommitClone:
    """C8 step 3: the clone ``<workspace>/companion-session-clone`` of the target, prepared as
    ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its own (``prepare_clone`` with the test token, then
    ``fetch_seed`` of the default branch), its product-wrapper runner bound to it, and the git common directory that
    ``git rev-parse --path-format=absolute --git-common-dir`` names there."""
    support = _support()
    clone = repository.clone.parent / NO_COMMIT_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    support.prepare_clone(clone=clone, token=token, name=repository.name, git=git)
    support.fetch_seed(git=git, default_branch=repository.default_branch)
    common = Path(_git_output(git=git, arguments=support.GIT_COMMON_DIR_ARGUMENTS))
    logger.info("Prepared the no-commit clone %s", clone)
    return NoCommitClone(clone=clone, git=git, wrapper=support.SubprocessWrapperRunner(directory=clone), common=common)


def _mode_script() -> Path:
    """This checkout's ``src/payload/scripts/install_mode.py``, an absolute path built from ``CHECKOUT``; a script
    that is not a file fails."""
    script = _support().CHECKOUT.joinpath(*MODE_SCRIPT_PARTS)
    assert script.is_file(), f"the mode script {script} is not a file"
    return script


def _run_mode_script(*, no_commit: NoCommitClone, arguments: Sequence[str]) -> Any:
    """``install_mode.py <arguments>`` in the no-commit clone, started as ``sys.executable -X sff_test_marker <script>
    ...`` through the support module's ``_invoke_together``, the clone its one working directory, each stream read as
    ``_as_text`` reads it; an exit other than 0 fails the test with what it printed. Answers the ``Invocation``."""
    support = _support()
    argv = [sys.executable, INTERPRETER_OPTION, TEST_MARKER_OPTION, str(_mode_script()), *arguments]
    completed = support._invoke_together(argv_lists=[argv], directory=None, directories=[no_commit.clone])
    assert len(completed) == 1, f"`_invoke_together` answered {len(completed)} processes for one mode script run"
    invocation = support.Invocation(
        returncode=completed[0].returncode,
        stdout=support._as_text(data=completed[0].stdout),
        stderr=support._as_text(data=completed[0].stderr),
    )
    command = _command(arguments=arguments)
    logger.info("The no-commit clone: `%s` exited %s: %s", command, invocation.returncode, invocation.stdout.strip())
    assert invocation.returncode == MODE_EXIT_OK, (
        f"`install_mode.py {command}` in the no-commit clone did not exit {MODE_EXIT_OK}: "
        f"{_printed(invocation=invocation)}"
    )
    return invocation


def _set_mode(*, no_commit: NoCommitClone) -> None:
    """C8 step 3: ``install_mode.py set --mode no-commit --disclosure not-required`` exits 0 printing ``recorded
    no-commit`` and ``recorded disclosure not-required``, and the mode record is a file."""
    arguments = [MODE_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, DISCLOSURE_NOT_REQUIRED]
    invocation = _run_mode_script(no_commit=no_commit, arguments=arguments)
    expected = [
        LINE_RECORDED.format(mode=MODE_NO_COMMIT),
        LINE_RECORDED_DISCLOSURE.format(answer=DISCLOSURE_NOT_REQUIRED),
    ]
    printed = invocation.stdout.splitlines()
    assert printed == expected, f"`install_mode.py {_command(arguments=arguments)}` printed {printed}, not {expected}"
    record = no_commit.common / RECORD_FILENAME
    assert record.is_file(), f"`install_mode.py {_command(arguments=arguments)}` left no mode record {record}"


def _bind(*, no_commit: NoCommitClone, checkout: Path) -> None:
    """C8 step 3: ``install_mode.py companion bind --path <checkout>`` exits 0, its last line ``bound <checkout>``, the
    checkout resolved with forward slashes, and the root record is a file in the clone's git common directory."""
    arguments = [MODE_COMPANION, MODE_BIND, OPTION_PATH, str(checkout)]
    invocation = _run_mode_script(no_commit=no_commit, arguments=arguments)
    bound = LINE_BOUND.format(checkout=checkout.resolve().as_posix())
    printed = invocation.stdout.splitlines()
    assert printed and printed[-1] == bound, (
        f"`install_mode.py {_command(arguments=arguments)}` printed {printed}, whose last line is not {bound!r}"
    )
    record = no_commit.common / ROOT_RECORD_FILENAME
    assert record.is_file(), f"`install_mode.py {_command(arguments=arguments)}` left no root record {record}"


# ---------------------------------------------------------------------------------------------------------------------
# Steps 4 and 9: the target, snapshotted through the fixture's committed clone
# ---------------------------------------------------------------------------------------------------------------------


def _item_key(*, item: Mapping[str, Any]) -> ItemKey:
    """An item of ``issues/list-for-repo``'s answer, keyed by kind, a pull request by its ``pull_request`` member, and
    its integer number."""
    number = item.get(FIELD_NUMBER)
    assert isinstance(number, int), f"`{OPERATION_LIST_ISSUES}` listed an item with no integer {FIELD_NUMBER}: {item}"
    return (KIND_PULL_REQUEST if FIELD_PULL_REQUEST in item else KIND_ISSUE, number)


def _listed_items(*, repository: Any) -> Dict[ItemKey, Mapping[str, Any]]:
    """Every issue and pull request of the target, ``call issues/list-for-repo --query state=all`` through the
    fixture's clone (``call`` reads every page), by its key."""
    arguments = [CMD_CALL, OPERATION_LIST_ISSUES, OPTION_QUERY, QUERY_STATE + FIELD_ASSIGNMENT + STATE_ALL]
    return {_item_key(item=item): item for item in _records(wrapper=repository.wrapper, arguments=arguments)}


def _items_once_listed(*, repository: Any, awaited: ItemKey) -> Dict[ItemKey, Mapping[str, Any]]:
    """``_listed_items`` once it holds ``awaited``, listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until
    ``LIST_DEADLINE_SECONDS`` after the first list began (``time.monotonic``), when the test fails showing the keys."""
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        items = _listed_items(repository=repository)
        if awaited in items:
            return items
        assert time.monotonic() < deadline, (
            f"`{OPERATION_LIST_ISSUES}` lists no {awaited[0]} #{awaited[1]} {LIST_DEADLINE_SECONDS:g} seconds after "
            f"the first list; it lists {sorted(items)}"
        )
        logger.info("The target lists no %s #%s yet; listing again", awaited[0], awaited[1])
        time.sleep(LIST_PAUSE_SECONDS)


def _item_read(*, repository: Any, key: ItemKey, item: Mapping[str, Any]) -> ItemRead:
    """One listed item as the snapshot holds it: its state, labels and assignees from the listing, and its comment ids
    from ``get-issue-comments <number>`` (every page), which reads a pull request's conversation too."""
    comments = _records(wrapper=repository.wrapper, arguments=[CMD_GET_ISSUE_COMMENTS, str(key[1])])
    labels, assignees = _marks(issue=item)
    return ItemRead(
        state=str(item.get(FIELD_STATE)),
        labels=labels,
        assignees=assignees,
        comments=tuple(comment[FIELD_ID] for comment in comments),
    )


def _snapshot(*, repository: Any, awaited: ItemKey) -> TargetSnapshot:
    """C8 steps 4 and 9: the target's items, once the listing holds ``awaited`` (``_items_once_listed``), each read by
    ``_item_read``, and the target's labels (``call issues/list-labels-for-repo``, every page)."""
    items = _items_once_listed(repository=repository, awaited=awaited)
    labels = _records(wrapper=repository.wrapper, arguments=[CMD_CALL, OPERATION_LIST_LABELS])
    return TargetSnapshot(
        items={key: _item_read(repository=repository, key=key, item=item) for key, item in items.items()},
        labels=tuple(
            sorted((str(label[FIELD_NAME]), label.get(FIELD_DESCRIPTION), label.get(FIELD_COLOR)) for label in labels)
        ),
    )


def _assert_target_untouched(*, before: TargetSnapshot, after: TargetSnapshot, pull: CreatedItem) -> None:
    """C8 step 9 (AC-9.1): every item of S0 reads in S1 as S0 holds it, the target's labels are S0's, and S1 holds
    beyond S0 exactly the pull request, open."""
    changed = [
        f"{key[0]} #{key[1]}: {before.items[key]} became {after.items.get(key)}"
        for key in sorted(before.items)
        if after.items.get(key) != before.items[key]
    ]
    assert not changed, "the companion session changed these items of the target:\n" + "\n".join(changed)
    assert after.labels == before.labels, (
        f"the target's labels were {before.labels} before the companion session and {after.labels} after it"
    )
    key = (KIND_PULL_REQUEST, pull.number)
    beyond = sorted(set(after.items) - set(before.items))
    assert beyond == [key], f"the target holds {beyond} beyond its items before the session, not exactly [{key}]"
    assert after.items[key].state == STATE_OPEN, f"the pull request #{pull.number} reads {after.items[key]}, not open"


# ---------------------------------------------------------------------------------------------------------------------
# Step 5: the companion issues and their tracker writes, each read back through the reader clone
# ---------------------------------------------------------------------------------------------------------------------


def _companion_issue(*, no_commit: NoCommitClone, companion: Any, target: CreatedItem, run_id: str) -> CreatedItem:
    """C8 step 5: companion issue X, created in the no-commit clone by the support module's ``create_issue``, its body
    ``Target: <T's URL>`` and one unticked task item; answered at the companion's address."""
    support = _support()
    title = COMPANION_TITLE.format(run_id=run_id)
    body = TARGET_LINE.format(url=target.url) + PARAGRAPH_BREAK + TASK_MARK + TASK_ITEM
    issue = support.create_issue(
        wrapper=no_commit.wrapper, arguments=[OPTION_TITLE, title, OPTION_BODY, body], title=title
    )
    created = _created(
        answer=issue,
        subject=f"the companion issue {title!r}",
        owner=companion.owner,
        name=companion.name,
        path=ISSUE_PATH,
    )
    logger.info("The no-commit clone created the companion issue #%s", created.number)
    return created


def _second_companion_issue(
    *, no_commit: NoCommitClone, companion: Any, target: CreatedItem, run_id: str
) -> CreatedItem:
    """C8 step 5: the second companion issue, created in the no-commit clone by the support module's ``create_issue``,
    its body ``Target: <T's URL>`` and a line of text; answered at the companion's address."""
    title = SECOND_TITLE.format(run_id=run_id)
    body = TARGET_LINE.format(url=target.url) + PARAGRAPH_BREAK + SECOND_BODY
    issue = _support().create_issue(
        wrapper=no_commit.wrapper, arguments=[OPTION_TITLE, title, OPTION_BODY, body], title=title
    )
    created = _created(
        answer=issue,
        subject=f"the second companion issue {title!r}",
        owner=companion.owner,
        name=companion.name,
        path=ISSUE_PATH,
    )
    logger.info("The no-commit clone created the second companion issue #%s", created.number)
    return created


def _read_back(*, reader: ReaderClone, number: int) -> Mapping[str, Any]:
    """Companion issue ``number`` as the reader clone reads it (``get-issue``)."""
    return _record(wrapper=reader.wrapper, arguments=[CMD_GET_ISSUE, str(number)])


def _assert_read_back(*, reader: ReaderClone, number: int, title: str, target: CreatedItem) -> Mapping[str, Any]:
    """A companion issue created in the no-commit clone reads, through the reader clone, open, titled ``title`` and
    naming T's URL on its ``Target:`` line. Answers the read."""
    issue = _read_back(reader=reader, number=number)
    line = TARGET_LINE.format(url=target.url)
    body = str(issue.get(FIELD_BODY) or "")
    assert (issue.get(FIELD_TITLE), issue.get(FIELD_STATE)) == (title, STATE_OPEN) and line in body.splitlines(), (
        f"companion issue #{number}, read through the reader clone, is not open, titled {title!r} and naming "
        f"{line!r}: {issue}"
    )
    return issue


def _login(*, reader: ReaderClone) -> str:
    """The login of the account the test token belongs to, ``call users/get-authenticated``: the assignee a claim
    adds."""
    user = _record(wrapper=reader.wrapper, arguments=[CMD_CALL, OPERATION_AUTHENTICATED_USER])
    login = user.get(FIELD_LOGIN)
    assert isinstance(login, str) and login, f"`{OPERATION_AUTHENTICATED_USER}` answered no {FIELD_LOGIN}: {user}"
    return login


def _claim(*, no_commit: NoCommitClone, reader: ReaderClone, number: int) -> None:
    """C8 step 5: ``start-issue <number> --host forge-host-companion --run-id forge-run-companion`` in the no-commit
    clone exits 0 with a claimed and verified verdict; through the reader clone the companion holds the claim label
    ``sff-claim-<number>`` describing that claimer, and the issue carries ``in-progress`` and the token's login."""
    arguments = [CMD_START_ISSUE, str(number), OPTION_HOST, CLAIMER_HOST, OPTION_RUN_ID, CLAIMER_RUN]
    verdict = _record(wrapper=no_commit.wrapper, arguments=arguments)
    assert verdict.get(KEY_CLAIMED) is True and verdict.get(KEY_VERIFIED) is True, (
        f"`{_command(arguments=arguments)}` printed {verdict}, not a verdict that is {KEY_CLAIMED} and {KEY_VERIFIED}"
    )
    name = CLAIM_LABEL_FORMAT.format(number=number)
    label_arguments = [CMD_CALL, OPERATION_GET_LABEL, OPTION_PATH, PARAMETER_NAME + FIELD_ASSIGNMENT + name]
    label = _record(wrapper=reader.wrapper, arguments=label_arguments)
    description = CLAIM_DESCRIPTION_FORMAT.format(host=CLAIMER_HOST, run=CLAIMER_RUN)
    assert (label.get(FIELD_NAME), label.get(FIELD_DESCRIPTION)) == (name, description), (
        f"`{_command(arguments=label_arguments)}` in the reader clone printed {label}, not the claim label {name} "
        f"described {description!r}"
    )
    login = _login(reader=reader)
    labels, assignees = _marks(issue=_read_back(reader=reader, number=number))
    assert LABEL_IN_PROGRESS in labels and login in assignees, (
        f"companion issue #{number}, claimed, carries the labels {labels} and the assignees {assignees}, not "
        f"{LABEL_IN_PROGRESS} and {login}"
    )


def _add_label(*, no_commit: NoCommitClone, reader: ReaderClone, number: int) -> None:
    """C8 step 5: ``label-add <number> --labels forge-companion-added`` in the no-commit clone exits 0, and the
    reader clone reads the issue carrying it."""
    _answer(wrapper=no_commit.wrapper, arguments=[CMD_LABEL_ADD, str(number), OPTION_LABELS, COMPANION_LABEL])
    labels, _ = _marks(issue=_read_back(reader=reader, number=number))
    assert COMPANION_LABEL in labels, f"companion issue #{number} carries the labels {labels}, not {COMPANION_LABEL}"


def _tick(*, no_commit: NoCommitClone, reader: ReaderClone, number: int) -> None:
    """C8 step 5: ``checklist <number> --tick <TASK_ITEM>`` in the no-commit clone exits 0, and the reader clone reads
    the item ticked and no longer unticked."""
    _record(wrapper=no_commit.wrapper, arguments=[CMD_CHECKLIST, str(number), OPTION_TICK, TASK_ITEM])
    lines = str(_read_back(reader=reader, number=number).get(FIELD_BODY) or "").splitlines()
    assert TICKED_MARK + TASK_ITEM in lines and TASK_MARK + TASK_ITEM not in lines, (
        f"companion issue #{number}'s body reads {lines}, not {TASK_ITEM!r} ticked"
    )


def _work_on_the_companion(
    *, no_commit: NoCommitClone, reader: ReaderClone, companion: Any, target: CreatedItem, run_id: str
) -> CreatedItem:
    """C8 step 5, each write read back through the reader clone: companion issue X, its claim, its label, its tick,
    and the second companion issue. Answers X."""
    issue = _companion_issue(no_commit=no_commit, companion=companion, target=target, run_id=run_id)
    read = _assert_read_back(
        reader=reader, number=issue.number, title=COMPANION_TITLE.format(run_id=run_id), target=target
    )
    assert TASK_MARK + TASK_ITEM in str(read.get(FIELD_BODY) or "").splitlines(), (
        f"companion issue #{issue.number} holds no unticked {TASK_ITEM!r}: {read}"
    )
    _claim(no_commit=no_commit, reader=reader, number=issue.number)
    _add_label(no_commit=no_commit, reader=reader, number=issue.number)
    _tick(no_commit=no_commit, reader=reader, number=issue.number)
    second = _second_companion_issue(no_commit=no_commit, companion=companion, target=target, run_id=run_id)
    _assert_read_back(reader=reader, number=second.number, title=SECOND_TITLE.format(run_id=run_id), target=target)
    return issue


# ---------------------------------------------------------------------------------------------------------------------
# Step 6: the one pull request on the target
# ---------------------------------------------------------------------------------------------------------------------


def _await_one_open_pull(*, repository: Any, branch: str) -> Mapping[str, Any]:
    """The open pull requests of ``branch`` (``list-prs --head <branch>`` through the fixture's clone) are exactly one,
    listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until ``LIST_DEADLINE_SECONDS`` after the first list
    began (``time.monotonic``); answers it."""
    arguments = [CMD_LIST_PRS, OPTION_HEAD, branch]
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        pulls = _records(wrapper=repository.wrapper, arguments=arguments)
        if len(pulls) == 1:
            return pulls[0]
        numbers = [pull.get(FIELD_NUMBER) for pull in pulls]
        assert time.monotonic() < deadline, (
            f"`{_command(arguments=arguments)}` lists {numbers} {LIST_DEADLINE_SECONDS:g} seconds after the first "
            "list, not exactly one pull request"
        )
        logger.info("The open pull requests of %s are %s, not one yet; listing again", branch, numbers)
        time.sleep(LIST_PAUSE_SECONDS)


def _open_pull(*, repository: Any, no_commit: NoCommitClone, target: CreatedItem) -> CreatedItem:
    """C8 step 6: ``PULL_BRANCH`` pushed from the fixture's committed clone (``push_branch``), its pull request opened
    from the no-commit clone by the support module's ``create_pull_request``, its body naming T (``Refs <T's URL>``),
    asserted open at the pushed commit at the target's address; ``list-prs --head PULL_BRANCH`` through the fixture's
    clone lists exactly it, open. Answers it."""
    support = _support()
    pushed = support.push_branch(git=repository.git, default_branch=repository.default_branch, branch=PULL_BRANCH)
    answer = support.create_pull_request(
        wrapper=no_commit.wrapper,
        head=PULL_BRANCH,
        base=repository.default_branch,
        title=PULL_TITLE.format(branch=PULL_BRANCH, run_id=repository.run_id),
        body=PULL_BODY.format(branch=PULL_BRANCH, url=target.url),
    )
    pull = _created(
        answer=answer,
        subject=f"the pull request of {PULL_BRANCH}",
        owner=repository.owner,
        name=repository.name,
        path=PULL_PATH,
    )
    head = answer.get(FIELD_HEAD)
    opened = (answer.get(FIELD_STATE), head.get(FIELD_REF), head.get(FIELD_SHA)) if isinstance(head, dict) else None
    assert opened == (STATE_OPEN, PULL_BRANCH, pushed), (
        f"the pull request of {PULL_BRANCH} answered {answer}, not an open one at {pushed}"
    )
    logger.info("The no-commit clone opened the pull request #%s of %s", pull.number, PULL_BRANCH)
    listed = _await_one_open_pull(repository=repository, branch=PULL_BRANCH)
    assert (listed.get(FIELD_NUMBER), listed.get(FIELD_STATE)) == (pull.number, STATE_OPEN), (
        f"`{CMD_LIST_PRS} {OPTION_HEAD} {PULL_BRANCH}` lists {listed}, not the open pull request #{pull.number}"
    )
    return pull


# ---------------------------------------------------------------------------------------------------------------------
# Step 7: the end state on the companion issue
# ---------------------------------------------------------------------------------------------------------------------


def _comments_once_holding(*, reader: ReaderClone, number: int, body: str) -> List[Mapping[str, Any]]:
    """Companion issue ``number``'s comments, through the reader clone (``get-issue-comments``), once one of them has
    ``body``, read again ``COMMENT_PAUSE_SECONDS`` later (``time.sleep``) until ``COMMENT_DEADLINE_SECONDS`` after the
    first read began (``time.monotonic``), when the test fails showing the last comments."""
    deadline = time.monotonic() + COMMENT_DEADLINE_SECONDS
    while True:
        comments = _records(wrapper=reader.wrapper, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])
        if any(comment.get(FIELD_BODY) == body for comment in comments):
            return comments
        assert time.monotonic() < deadline, (
            f"companion issue #{number} holds no comment {body!r} {COMMENT_DEADLINE_SECONDS:g} seconds after the first "
            f"read; its comments are {comments}"
        )
        logger.info("Companion issue #%s lists no comment with the pull request yet; reading again", number)
        time.sleep(COMMENT_PAUSE_SECONDS)


def _comment_the_pull(*, no_commit: NoCommitClone, reader: ReaderClone, number: int, pull: CreatedItem) -> None:
    """C8 step 7: ``comment-issue <number> --body <the pull request's URL>`` in the no-commit clone exits 0, and the
    reader clone reads the comment, marked (issue #97: a blank line and ``COMMENT_MARKER`` after it)."""
    _record(wrapper=no_commit.wrapper, arguments=[CMD_COMMENT_ISSUE, str(number), OPTION_BODY, pull.url])
    _comments_once_holding(reader=reader, number=number, body=pull.url + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER)


def _close(*, no_commit: NoCommitClone, reader: ReaderClone, number: int) -> None:
    """C8 step 7: ``update-issue <number> --state closed`` in the no-commit clone exits 0, and the reader clone reads
    the issue closed."""
    _record(wrapper=no_commit.wrapper, arguments=[CMD_UPDATE_ISSUE, str(number), OPTION_STATE, STATE_CLOSED])
    state = _read_back(reader=reader, number=number).get(FIELD_STATE)
    assert state == STATE_CLOSED, f"companion issue #{number}, closed in the no-commit clone, reads {state!r}"


# ---------------------------------------------------------------------------------------------------------------------
# Step 8: a tracker write naming the target
# ---------------------------------------------------------------------------------------------------------------------


def _assert_target_write_refused(
    *, repository: Any, no_commit: NoCommitClone, companion: Any, target: CreatedItem
) -> None:
    """C8 step 8 (AC-3.1, AC-9.1): ``call issues/create-comment`` with the support module's ``target_path_arguments``
    and T's number, in the no-commit clone, exits 2, its standard error exactly one ``ERROR:`` line, the refusal of a
    tracker write naming the target, for the verb ``call``."""
    arguments = [
        CMD_CALL,
        OPERATION_CREATE_COMMENT,
        *_support().target_path_arguments(repository=repository),
        OPTION_PATH,
        PARAMETER_ISSUE_NUMBER + FIELD_ASSIGNMENT + str(target.number),
        OPTION_RAW_FIELD,
        FIELD_BODY + FIELD_ASSIGNMENT + REFUSED_COMMENT,
    ]
    invocation = _run(wrapper=no_commit.wrapper, arguments=arguments)
    errors = [line for line in invocation.stderr.splitlines() if line.startswith(ERROR_PREFIX)]
    expected = ERROR_PREFIX + DESTINATION_LINE.format(
        verb=CMD_CALL,
        companion=_full_name(owner=companion.owner, name=companion.name),
        named=_full_name(owner=repository.owner, name=repository.name),
    )
    assert invocation.returncode == WRAPPER_EXIT_REFUSED and errors == [expected], (
        f"`{_command(arguments=arguments)}` in the no-commit clone did not exit {WRAPPER_EXIT_REFUSED} with exactly "
        f"the one line {expected!r}: {_printed(invocation=invocation)}"
    )


def test_a_companion_session_writes_only_the_companion_and_one_pull_request(ephemeral_repository: Any) -> None:
    """AC-9.1 (design C8 steps 1 to 9): a no-commit clone of the run's repository, bound to a second ``sff-test-*``
    repository the support module creates and deletes, claims, labels, ticks, files, comments on and closes companion
    issues there, each write read back on the companion, and opens one pull request on the target; a tracker write
    naming the target exits 2; the target's items with their state, labels, assignees and comments, and its labels,
    are the same after the session as before it, and its one new item is that pull request."""
    repository = ephemeral_repository
    support = _support()
    target = _target_issue(repository=repository)
    with support.companion_repository(repository=repository) as companion:
        _assert_companion_named(repository=repository, companion=companion)
        checkout = _companion_checkout(repository=repository, companion=companion)
        reader = _reader_clone(repository=repository, companion=companion)
        no_commit = _no_commit_clone(repository=repository)
        _set_mode(no_commit=no_commit)
        _bind(no_commit=no_commit, checkout=checkout)
        before = _snapshot(repository=repository, awaited=(KIND_ISSUE, target.number))

        issue = _work_on_the_companion(
            no_commit=no_commit, reader=reader, companion=companion, target=target, run_id=repository.run_id
        )
        pull = _open_pull(repository=repository, no_commit=no_commit, target=target)
        _comment_the_pull(no_commit=no_commit, reader=reader, number=issue.number, pull=pull)
        _close(no_commit=no_commit, reader=reader, number=issue.number)
        _assert_target_write_refused(repository=repository, no_commit=no_commit, companion=companion, target=target)

        after = _snapshot(repository=repository, awaited=(KIND_PULL_REQUEST, pull.number))
        _assert_target_untouched(before=before, after=after, pull=pull)
