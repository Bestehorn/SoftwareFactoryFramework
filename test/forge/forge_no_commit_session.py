"""F:no_commit_session (issue #172, design.md § Testing Strategy "The end-to-end check", C2, C3; AC-1.1, AC-6.4, UB-3):
a clone of this run's repository recorded as a no-commit install writes nothing to the tracker, lands nothing, and
opens its pull request only while its disclosure answer is ``not-required``, against github.com.

The steps, in one test, in the design's order, on the session's repository ``ephemeral_repository``:

1. An issue, created through the fixture's committed clone (``ephemeral_repository.wrapper``): labelled
   ``forge-no-commit`` (the label made first with ``label create``), its body holding one unticked task item, and sent
   by the support module's ``create_issue``.
2. The no-commit clone: a directory of its own under the session's workspace, the parent of the fixture's clone, as
   ``forge_framework_update.py`` ``_machine`` places its machines, prepared as the fixture prepares its own clone
   (``prepare_clone``, then ``fetch_seed``, of ``test/forge/ephemeral.py``), with a ``SubprocessWrapperRunner`` bound
   to it. The product ``src/payload/scripts/install_mode.py set --mode no-commit --disclosure not-required`` runs there
   through the support module's ``_invoke_together``, that clone its one working directory, as ``_run_steps`` starts
   the update script (``sys.executable -X sff_test_marker <script> <arguments>``): it exits 0 printing ``recorded
   no-commit`` and ``recorded disclosure not-required``, and the mode record is a file in the clone's git common
   directory, as ``git rev-parse --path-format=absolute --git-common-dir`` names it.
3. The issue read in the no-commit clone, with the reads of ``forge_claim_race.py`` (``get-issue``,
   ``get-issue-comments``): its state, label names, assignee logins, comment ids and body.
4. Every refused issue verb of the requirements' Glossary on that issue, in the no-commit clone: the claim verbs and
   their ``issue`` twins, ``comment-issue``, ``update-issue``, ``reopen-issue``, ``checklist`` given ``--tick`` and
   given ``--untick``, ``label create``, and ``call`` of the write record ``issues/create-comment``. Each exits 2 with
   exactly one ``ERROR:`` line on standard error, the no-commit line naming the verb as typed and the mode record.
   The issue creation is sent by the support module's ``create_issue``: it raises ``ForgeCommandError``, whose message
   holds the exit 2 and that line for the verb ``support.CREATE_ISSUE_SUBCOMMAND`` (``_failure``), and no issue of its
   title is listed afterwards.
5. A branch pushed from the no-commit clone (``push_branch``) and its pull request opened there with
   ``create_pull_request``: ``list-prs --head <branch>`` lists exactly one, open, within the bounded re-list.
6. ``approve-pr``, ``merge-pr``, ``enqueue-pr`` and ``dequeue-pr`` on it: each exits 2 with the no-commit line, and
   ``get-pr`` still reads it open and not merged.
7. ``install_mode.py set --mode no-commit --disclosure required``, run as in step 2, and a second branch pushed:
   ``create_pull_request`` raises ``ForgeCommandError`` holding the exit 2 and the line of ``the disclosure answer
   required`` for the verb ``support.CREATE_PR_SUBCOMMAND``, and ``list-prs --head <branch> --state all`` lists none.
8. The issue read again as in step 3, equal to the first read.

The refusals of steps 4 and 6 are each judged, and every refusal that is not one is reported together. Every read,
push and pull-request opening of steps 3 and 5 to 8 runs in the no-commit clone, so they also prove UB-3: a subcommand
that is no refused verb runs as before. The lines are this module's own literals, the refusals of
``src/payload/scripts/github_wrapper.py`` ``_refuse_no_commit`` (design C3 steps 3 and 4), never read from the code
under test; the mode record a line names is compared, resolved, with the clone's record. ``list-prs --head`` left a
just-opened pull request out for a while (``forge_framework_update_ask.py`` ``_the_open_update_pull``), so step 5
lists again every ``LIST_PAUSE_SECONDS`` until ``LIST_DEADLINE_SECONDS`` after its first list; the empty lists of
steps 4 and 7 are read once, since a lagging list shows no creation either, and the exit 2 of the creation is what
shows nothing was sent.

The support module is ``sys.modules["forge_ephemeral"]``, which ``conftest.py`` registers when it loads
``ephemeral.py`` by path; it is read inside the test body (DL-005). No ``subprocess`` is imported and no wrapper's entry
point is read here: every process is started by the support module. Every issue, label, branch and pull request lives
in the run's repository, which the session's teardown deletes; its ``remove_tree`` of the workspace removes the
no-commit clone and its credential file. No branch touches ``.github/workflows/`` (``push_branch`` adds one file under
``forge/``), so no workflow runs. Nothing here runs locally: the forge job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

# The mode script (issue #172 design C2), under the checkout, started as forge_framework_update.py `_run_steps` starts
# the update steps; its `set` and the lines it prints.
MODE_SCRIPT_PARTS = ("src", "payload", "scripts", "install_mode.py")
INTERPRETER_OPTION = "-X"
TEST_MARKER_OPTION = "sff_test_marker"
MODE_SET = "set"
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_NOT_REQUIRED = "not-required"
DISCLOSURE_REQUIRED = "required"
MODE_EXIT_OK = 0
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
#: The mode record, in the clone's git common directory (issue #177; design "What a no-commit session reads").
RECORD_FILENAME = "framework-install-mode.json"

#: The no-commit clone's directory, under the session's workspace beside the fixture's clone.
NO_COMMIT_DIRECTORY = "no-commit-clone"

GIT_EXIT_OK = 0
WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a refusal before any request: the no-commit refusal's among them (design C3).
WRAPPER_EXIT_REFUSED = 2
ARGUMENT_SEPARATOR = " "
#: The product wrapper logs a refusal as ``ERROR: <message>`` (``LOG_FORMAT`` of ``github_wrapper.py``).
ERROR_PREFIX = "ERROR: "
RECORD_GROUP = "record"
#: How the support module's ``_failure`` names a creation's exit in the ``ForgeCommandError`` it raises.
HELPER_EXIT = "the product wrapper exited {code}: "


@dataclass(frozen=True)
class RefusalLine:
    """One refusal of the wrappers (design C3 steps 3 and 4), as it is logged: ``ERROR: ``, the verb as typed,
    ``head``, the mode record, then ``tail``."""

    head: str
    tail: str

    def pattern(self, *, verb: str) -> re.Pattern[str]:
        """The line of ``verb``, the mode record it names in the group ``record``."""
        return re.compile(
            pattern=re.escape(ERROR_PREFIX + verb + self.head) + f"(?P<{RECORD_GROUP}>.+?)" + re.escape(self.tail)
        )


NO_COMMIT_LINE = RefusalLine(
    head=": this clone is a no-commit install (",
    tail="): a work session writes nothing to the target's tracker and lands no pull request; nothing was sent",
)
DISCLOSURE_REQUIRED_LINE = RefusalLine(
    head=": this clone records the disclosure answer required (",
    tail="): the operator discloses and opens this pull request by hand; nothing was sent",
)

# The product wrapper's subcommands and records this module sends (src/payload/scripts/github_api/commands/).
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
CMD_GET_PR = "get-pr"
CMD_LIST_PRS = "list-prs"
CMD_START_ISSUE = "start-issue"
CMD_RELEASE_ISSUE = "release-issue"
CMD_LABEL_ADD = "label-add"
CMD_LABEL_REMOVE = "label-remove"
CMD_ASSIGN = "assign"
CMD_COMMENT_ISSUE = "comment-issue"
CMD_UPDATE_ISSUE = "update-issue"
CMD_REOPEN_ISSUE = "reopen-issue"
CMD_CHECKLIST = "checklist"
CMD_CALL = "call"
CMD_APPROVE_PR = "approve-pr"
CMD_MERGE_PR = "merge-pr"
CMD_ENQUEUE_PR = "enqueue-pr"
CMD_DEQUEUE_PR = "dequeue-pr"
GROUP_ISSUE = "issue"
GROUP_LABEL = "label"
VERB_START = "start"
VERB_RELEASE = "release"
VERB_CREATE = "create"
#: A write record (``POST``) in neither ``GATED_OPERATIONS`` nor ``DESTRUCTIVE_OPERATIONS`` of ``call``, so only the
#: no-commit refusal keeps it from being sent.
OPERATION_CREATE_COMMENT = "issues/create-comment"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_LABELS = "--labels"
OPTION_LABEL = "--label"
OPTION_ME = "--me"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
OPTION_STATE = "--state"
OPTION_TICK = "--tick"
OPTION_UNTICK = "--untick"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_HEAD = "--head"
OPTION_REASON = "--reason"
PARAMETER_ISSUE_NUMBER = "issue_number"
FIELD_ASSIGNMENT = "="
STATE_OPEN = "open"
STATE_CLOSED = "closed"
STATE_ALL = "all"

# The fields of the printed records: an issue, a label, an issue comment, a pull request (docs.github.com "Get an
# issue", "Get a label", "List issue comments", "Get a pull request").
FIELD_NUMBER = "number"
FIELD_STATE = "state"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_NAME = "name"
FIELD_LOGIN = "login"
FIELD_ID = "id"
FIELD_HEAD = "head"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_MERGED = "merged"

# What the test creates through the committed clone, and what the refused verbs would write were they sent.
PROBE_LABEL = "forge-no-commit"
PROBE_LABEL_COLOR = "5319e7"
ADDED_LABEL = "forge-no-commit-added"
CREATED_LABEL = "forge-no-commit-created"
CLAIMER_HOST = "forge-host-no-commit"
CLAIMER_RUN = "forge-run-no-commit"
TASK_MARK = "- [ ] "
TASK_ITEM = "The task item a refused checklist tick leaves unticked"
ISSUE_TITLE = "The issue a no-commit clone leaves as it found it, of the forge run {run_id}"
ISSUE_BODY = "An issue the forge suite's no-commit clone reads and does not write.\n\n" + TASK_MARK + TASK_ITEM
REFUSED_ISSUE_TITLE = "The issue a no-commit clone does not create, of the forge run {run_id}"
REFUSED_ISSUE_BODY = "An issue the forge suite's no-commit clone is refused."
COMMENT_TEXT = "A comment the forge suite's no-commit clone does not post."
DEQUEUE_REASON = "A reason the forge suite's no-commit clone does not post."

# The pull requests of steps 5 to 7: one branch each, pushed from the no-commit clone.
OPEN_BRANCH = "forge-no-commit-open"
DISCLOSED_BRANCH = "forge-no-commit-disclosure"
PULL_TITLE = "The pull request of {branch} from a no-commit clone of the forge run {run_id}"
PULL_BODY = "The pull request the forge suite's no-commit clone opens from {branch}."

#: The bounded re-list of a head's open pull requests, as forge_framework_update_ask.py waits for its own.
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0


@dataclass(frozen=True)
class NoCommitClone:
    """The no-commit clone of step 2: its directory, the git runner and the product-wrapper runner bound to it, and
    its mode record in its git common directory."""

    clone: Path
    git: Any
    wrapper: Any
    record: Path


@dataclass(frozen=True)
class IssueRead:
    """What the refused verbs leave as it was (steps 3 and 8): the issue's state, its label names and assignee logins,
    each sorted, its comment ids in their order, and its body, which a checklist tick writes."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    comments: Tuple[Any, ...]
    body: str


@dataclass(frozen=True)
class RefusedVerb:
    """One refused verb: its words as typed, which its refusal names, and the arguments after them."""

    words: Tuple[str, ...]
    arguments: Tuple[str, ...]

    @property
    def verb(self) -> str:
        """The verb as the refusal names it: its words, joined by a space (``issue start``)."""
        return ARGUMENT_SEPARATOR.join(self.words)

    @property
    def argv(self) -> List[str]:
        """The product wrapper's arguments: the words, then the arguments."""
        return [*self.words, *self.arguments]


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


# ---------------------------------------------------------------------------------------------------------------------
# Steps 1 and 2: the issue, the no-commit clone and its mode record
# ---------------------------------------------------------------------------------------------------------------------


def _create_probe_issue(*, repository: Any) -> int:
    """Step 1, through the fixture's committed clone: ``label create`` of ``PROBE_LABEL``, then ``--title <title>
    --body <ISSUE_BODY> --labels <PROBE_LABEL>`` sent by the support module's ``create_issue``. Answers the issue's
    number, the issue asserted open and carrying ``PROBE_LABEL`` alone."""
    label_arguments = [GROUP_LABEL, VERB_CREATE, OPTION_NAME, PROBE_LABEL, OPTION_COLOR, PROBE_LABEL_COLOR]
    label = _record(wrapper=repository.wrapper, arguments=label_arguments)
    assert label.get(FIELD_NAME) == PROBE_LABEL, f"`{_command(arguments=label_arguments)}` printed {label}"
    title = ISSUE_TITLE.format(run_id=repository.run_id)
    issue = _support().create_issue(
        wrapper=repository.wrapper,
        arguments=[OPTION_TITLE, title, OPTION_BODY, ISSUE_BODY, OPTION_LABELS, PROBE_LABEL],
        title=title,
    )
    assert isinstance(issue, dict), f"the creation of the issue {title!r} answered no JSON object: {issue!r}"
    number = issue.get(FIELD_NUMBER)
    assert isinstance(number, int), f"the created issue has no integer {FIELD_NUMBER}: {issue}"
    labels = sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS])
    assert labels == [PROBE_LABEL] and issue.get(FIELD_STATE) == STATE_OPEN, (
        f"the created issue #{number} is {issue.get(FIELD_STATE)!r} and carries {labels}, not open with "
        f"[{PROBE_LABEL!r}]"
    )
    logger.info("Created the issue #%s through the committed clone", number)
    return number


def _no_commit_clone(*, repository: Any) -> NoCommitClone:
    """Step 2: the clone ``<workspace>/no-commit-clone``, the workspace the parent of the fixture's clone, prepared as
    the fixture prepares its own (``prepare_clone`` with the test token, then ``fetch_seed`` of the default branch),
    its product-wrapper runner bound to it, and its mode record in the git common directory that ``git rev-parse
    --path-format=absolute --git-common-dir`` names there."""
    support = _support()
    clone = repository.clone.parent / NO_COMMIT_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    support.prepare_clone(clone=clone, token=token, name=repository.name, git=git)
    support.fetch_seed(git=git, default_branch=repository.default_branch)
    common = Path(_git_output(git=git, arguments=support.GIT_COMMON_DIR_ARGUMENTS))
    logger.info("Prepared the no-commit clone %s", clone)
    return NoCommitClone(
        clone=clone,
        git=git,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
        record=common / RECORD_FILENAME,
    )


def _mode_script() -> Path:
    """This checkout's ``src/payload/scripts/install_mode.py``, an absolute path built from ``CHECKOUT``; a script
    that is not a file fails."""
    script = _support().CHECKOUT.joinpath(*MODE_SCRIPT_PARTS)
    assert script.is_file(), f"the mode script {script} is not a file"
    return script


def _set_mode(*, no_commit: NoCommitClone, disclosure: str) -> None:
    """``install_mode.py set --mode no-commit --disclosure <disclosure>`` in the no-commit clone, started as
    ``sys.executable -X sff_test_marker <script> ...`` through ``_invoke_together``, the clone its one working
    directory, each stream read as ``_as_text`` reads it: it exits 0 printing ``recorded no-commit`` and ``recorded
    disclosure <disclosure>``, and the mode record is a file."""
    support = _support()
    arguments = [MODE_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, disclosure]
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
    expected = [LINE_RECORDED.format(mode=MODE_NO_COMMIT), LINE_RECORDED_DISCLOSURE.format(answer=disclosure)]
    printed = invocation.stdout.splitlines()
    assert printed == expected, f"`install_mode.py {command}` printed {printed}, not {expected}"
    assert no_commit.record.is_file(), f"`install_mode.py {command}` left no mode record {no_commit.record}"


# ---------------------------------------------------------------------------------------------------------------------
# Steps 3 and 8: the issue as the refused verbs must leave it
# ---------------------------------------------------------------------------------------------------------------------


def _issue_read(*, no_commit: NoCommitClone, number: int) -> IssueRead:
    """Issue ``number`` read in the no-commit clone: ``get-issue`` and ``get-issue-comments`` (every page)."""
    issue = _record(wrapper=no_commit.wrapper, arguments=[CMD_GET_ISSUE, str(number)])
    comments = _records(wrapper=no_commit.wrapper, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])
    return IssueRead(
        state=str(issue.get(FIELD_STATE)),
        labels=tuple(sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS])),
        assignees=tuple(sorted(str(user[FIELD_LOGIN]) for user in issue[FIELD_ASSIGNEES])),
        comments=tuple(comment[FIELD_ID] for comment in comments),
        body=str(issue.get(FIELD_BODY) or ""),
    )


def _assert_as_created(*, read: IssueRead, number: int) -> None:
    """Step 3: the issue reads as step 1 created it: open, labelled ``PROBE_LABEL`` alone, with no assignee, no
    comment, and the unticked task item a tick would flip."""
    assert (read.state, read.labels, read.assignees, read.comments) == (STATE_OPEN, (PROBE_LABEL,), (), ()), (
        f"issue #{number}, read in the no-commit clone, is not open, labelled {PROBE_LABEL} alone, unassigned and "
        f"without comments: {read}"
    )
    assert TASK_MARK + TASK_ITEM in read.body, f"issue #{number} holds no unticked {TASK_ITEM!r}: {read.body!r}"


# ---------------------------------------------------------------------------------------------------------------------
# The refusals (design C3)
# ---------------------------------------------------------------------------------------------------------------------


def _record_problem(*, no_commit: NoCommitClone, named: str, command: str) -> Optional[str]:
    """Whether the mode record a refusal of ``command`` names, resolved against the clone, is the clone's own: None,
    else the problem."""
    if (no_commit.clone / Path(named)).resolve() == no_commit.record.resolve():
        return None
    return f"`{command}` names the mode record {named!r}, not {no_commit.record}"


def _refusal_problem(*, no_commit: NoCommitClone, refused: RefusedVerb, line: RefusalLine) -> Optional[str]:
    """``refused`` run in the no-commit clone: None when it exits 2 and its standard error holds exactly one
    ``ERROR:`` line, ``line`` for its verb naming the clone's mode record; else the problem, with what it printed."""
    command = _command(arguments=refused.argv)
    invocation = _run(wrapper=no_commit.wrapper, arguments=refused.argv)
    errors = [text for text in invocation.stderr.splitlines() if text.startswith(ERROR_PREFIX)]
    match = line.pattern(verb=refused.verb).fullmatch(string=errors[0]) if len(errors) == 1 else None
    if invocation.returncode != WRAPPER_EXIT_REFUSED or match is None:
        return (
            f"`{command}` did not exit {WRAPPER_EXIT_REFUSED} with exactly one {ERROR_PREFIX.strip()} line, the "
            f"refusal of `{refused.verb}`{line.head}<record>{line.tail}: {_printed(invocation=invocation)}"
        )
    return _record_problem(no_commit=no_commit, named=match.group(RECORD_GROUP), command=command)


def _refusal_problems(*, no_commit: NoCommitClone, verbs: Sequence[RefusedVerb], line: RefusalLine) -> List[str]:
    """The problem of each of ``verbs`` that is not refused with ``line`` (``_refusal_problem``), in their order."""
    found = [_refusal_problem(no_commit=no_commit, refused=refused, line=line) for refused in verbs]
    return [problem for problem in found if problem is not None]


def _assert_creation_refused(*, no_commit: NoCommitClone, error: Exception, verb: str, line: RefusalLine) -> None:
    """The ``ForgeCommandError`` a support creation helper raised for ``verb`` names the exit 2 as ``_failure`` names
    it, and holds exactly one ``ERROR:`` line, ``line`` for ``verb`` naming the clone's mode record."""
    message = str(error)
    exited = HELPER_EXIT.format(code=WRAPPER_EXIT_REFUSED)
    assert exited in message, f"the refused `{verb}` raised {message!r}, which does not name `{exited.strip()}`"
    match = line.pattern(verb=verb).search(string=message)
    assert match is not None and message.count(ERROR_PREFIX) == 1, (
        f"the refused `{verb}` raised {message!r}, which holds not exactly one {ERROR_PREFIX.strip()} line, the "
        f"refusal `{verb}{line.head}<record>{line.tail}`"
    )
    problem = _record_problem(no_commit=no_commit, named=match.group(RECORD_GROUP), command=verb)
    assert problem is None, problem


# ---------------------------------------------------------------------------------------------------------------------
# Step 4: the refused issue verbs
# ---------------------------------------------------------------------------------------------------------------------


def _refused_issue_verbs(*, number: int) -> List[RefusedVerb]:
    """The refused verbs of the requirements' Glossary that write issue ``number`` or the repository's labels, each
    with arguments its parser takes: the claim verbs and their ``issue`` twins, ``comment-issue``, ``update-issue``,
    ``reopen-issue``, ``checklist`` with ``--tick`` and with ``--untick``, ``label create``, and ``call`` of
    ``issues/create-comment``."""
    issue = str(number)
    claimer = (OPTION_HOST, CLAIMER_HOST, OPTION_RUN_ID, CLAIMER_RUN)
    label = (OPTION_NAME, CREATED_LABEL, OPTION_COLOR, PROBE_LABEL_COLOR)
    comment = (OPTION_RAW_FIELD, FIELD_BODY + FIELD_ASSIGNMENT + COMMENT_TEXT)
    issue_path = (OPTION_PATH, PARAMETER_ISSUE_NUMBER + FIELD_ASSIGNMENT + issue)
    return [
        RefusedVerb(words=(CMD_START_ISSUE,), arguments=(issue, *claimer)),
        RefusedVerb(words=(CMD_RELEASE_ISSUE,), arguments=(issue, *claimer)),
        RefusedVerb(words=(CMD_LABEL_ADD,), arguments=(issue, OPTION_LABELS, ADDED_LABEL)),
        RefusedVerb(words=(CMD_LABEL_REMOVE,), arguments=(issue, OPTION_LABEL, PROBE_LABEL)),
        RefusedVerb(words=(CMD_ASSIGN,), arguments=(issue, OPTION_ME)),
        RefusedVerb(words=(GROUP_ISSUE, VERB_START), arguments=(issue, *claimer)),
        RefusedVerb(words=(GROUP_ISSUE, VERB_RELEASE), arguments=(issue, *claimer)),
        RefusedVerb(words=(GROUP_ISSUE, CMD_LABEL_ADD), arguments=(issue, OPTION_LABELS, ADDED_LABEL)),
        RefusedVerb(words=(GROUP_ISSUE, CMD_LABEL_REMOVE), arguments=(issue, OPTION_LABEL, PROBE_LABEL)),
        RefusedVerb(words=(GROUP_ISSUE, CMD_ASSIGN), arguments=(issue, OPTION_ME)),
        RefusedVerb(words=(CMD_COMMENT_ISSUE,), arguments=(issue, OPTION_BODY, COMMENT_TEXT)),
        RefusedVerb(words=(CMD_UPDATE_ISSUE,), arguments=(issue, OPTION_STATE, STATE_CLOSED)),
        RefusedVerb(words=(CMD_REOPEN_ISSUE,), arguments=(issue,)),
        RefusedVerb(words=(CMD_CHECKLIST,), arguments=(issue, OPTION_TICK, TASK_ITEM)),
        RefusedVerb(words=(CMD_CHECKLIST,), arguments=(issue, OPTION_UNTICK, TASK_ITEM)),
        RefusedVerb(words=(GROUP_LABEL, VERB_CREATE), arguments=label),
        RefusedVerb(words=(CMD_CALL,), arguments=(OPERATION_CREATE_COMMENT, *issue_path, *comment)),
    ]


def _assert_issue_creation_refused(*, repository: Any, no_commit: NoCommitClone) -> None:
    """The issue creation in the no-commit clone, sent by the support module's ``create_issue``, raises
    ``ForgeCommandError`` refusing it with the no-commit line for ``CREATE_ISSUE_SUBCOMMAND``, and ``issue list --state
    all`` lists no issue of its title."""
    support = _support()
    title = REFUSED_ISSUE_TITLE.format(run_id=repository.run_id)
    with pytest.raises(expected_exception=support.ForgeCommandError) as refused:
        support.create_issue(
            wrapper=no_commit.wrapper, arguments=[OPTION_TITLE, title, OPTION_BODY, REFUSED_ISSUE_BODY], title=title
        )
    _assert_creation_refused(
        no_commit=no_commit, error=refused.value, verb=support.CREATE_ISSUE_SUBCOMMAND, line=NO_COMMIT_LINE
    )
    issues = _records(wrapper=no_commit.wrapper, arguments=list(support.ISSUE_LIST_ARGUMENTS))
    created = [issue.get(FIELD_NUMBER) for issue in issues if issue.get(FIELD_TITLE) == title]
    assert not created, f"the refused issue {title!r} is listed as {created}"


# ---------------------------------------------------------------------------------------------------------------------
# Steps 5 to 7: the pull requests
# ---------------------------------------------------------------------------------------------------------------------


def _await_one_open_pull(*, no_commit: NoCommitClone, branch: str) -> Mapping[str, Any]:
    """The open pull requests of ``branch`` (``list-prs --head <branch>`` in the no-commit clone) are exactly one,
    listed again ``LIST_PAUSE_SECONDS`` later (``time.sleep``) until ``LIST_DEADLINE_SECONDS`` after the first list
    began (``time.monotonic``); answers it."""
    arguments = [CMD_LIST_PRS, OPTION_HEAD, branch]
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        pulls = _records(wrapper=no_commit.wrapper, arguments=arguments)
        if len(pulls) == 1:
            return pulls[0]
        numbers = [pull.get(FIELD_NUMBER) for pull in pulls]
        assert time.monotonic() < deadline, (
            f"`{_command(arguments=arguments)}` lists {numbers} {LIST_DEADLINE_SECONDS:g} seconds after the first "
            "list, not exactly one pull request"
        )
        logger.info("The open pull requests of %s are %s, not one yet; listing again", branch, numbers)
        time.sleep(LIST_PAUSE_SECONDS)


def _open_pull(*, repository: Any, no_commit: NoCommitClone) -> int:
    """Step 5: ``OPEN_BRANCH`` pushed from the no-commit clone (``push_branch``) and its pull request opened there
    (``create_pull_request``), asserted open at the pushed commit; ``list-prs --head OPEN_BRANCH`` lists exactly it,
    open. Answers its number."""
    support = _support()
    pushed = support.push_branch(git=no_commit.git, default_branch=repository.default_branch, branch=OPEN_BRANCH)
    created = support.create_pull_request(
        wrapper=no_commit.wrapper,
        head=OPEN_BRANCH,
        base=repository.default_branch,
        title=PULL_TITLE.format(branch=OPEN_BRANCH, run_id=repository.run_id),
        body=PULL_BODY.format(branch=OPEN_BRANCH),
    )
    assert isinstance(created, dict), f"the pull request of {OPEN_BRANCH} answered no JSON object: {created!r}"
    number = created.get(FIELD_NUMBER)
    head = created.get(FIELD_HEAD)
    opened = (created.get(FIELD_STATE), head.get(FIELD_REF), head.get(FIELD_SHA)) if isinstance(head, dict) else None
    assert isinstance(number, int) and opened == (STATE_OPEN, OPEN_BRANCH, pushed), (
        f"the pull request of {OPEN_BRANCH} answered {created}, not an open one at {pushed}"
    )
    logger.info("The no-commit clone opened the pull request #%s of %s", number, OPEN_BRANCH)
    listed = _await_one_open_pull(no_commit=no_commit, branch=OPEN_BRANCH)
    assert (listed.get(FIELD_NUMBER), listed.get(FIELD_STATE)) == (number, STATE_OPEN), (
        f"`{CMD_LIST_PRS} {OPTION_HEAD} {OPEN_BRANCH}` lists {listed}, not the open pull request #{number}"
    )
    return number


def _landing_verbs(*, number: int) -> List[RefusedVerb]:
    """Step 6: the refused verbs that approve, merge, enqueue or dequeue pull request ``number``."""
    pull = str(number)
    return [
        RefusedVerb(words=(CMD_APPROVE_PR,), arguments=(pull,)),
        RefusedVerb(words=(CMD_MERGE_PR,), arguments=(pull,)),
        RefusedVerb(words=(CMD_ENQUEUE_PR,), arguments=(pull,)),
        RefusedVerb(words=(CMD_DEQUEUE_PR,), arguments=(pull, OPTION_REASON, DEQUEUE_REASON)),
    ]


def _assert_still_open(*, no_commit: NoCommitClone, number: int) -> None:
    """Step 6: ``get-pr <number>`` in the no-commit clone reads it open and not merged, and ``list-prs --head
    OPEN_BRANCH`` lists it alone."""
    pull = _record(wrapper=no_commit.wrapper, arguments=[CMD_GET_PR, str(number)])
    assert (pull.get(FIELD_STATE), pull.get(FIELD_MERGED)) == (STATE_OPEN, False), (
        f"pull request #{number} reads {pull.get(FIELD_STATE)!r}, merged {pull.get(FIELD_MERGED)!r} after the refused "
        "landing verbs, not open and unmerged"
    )
    arguments = [CMD_LIST_PRS, OPTION_HEAD, OPEN_BRANCH]
    listed = [item.get(FIELD_NUMBER) for item in _records(wrapper=no_commit.wrapper, arguments=arguments)]
    assert listed == [number], f"`{_command(arguments=arguments)}` lists {listed}, not [{number}]"


def _assert_disclosure_stops_the_pull(*, repository: Any, no_commit: NoCommitClone) -> None:
    """Step 7: with the disclosure answer ``required`` recorded, ``DISCLOSED_BRANCH`` pushed from the no-commit clone
    and its pull request sent by ``create_pull_request`` there, which raises ``ForgeCommandError`` refusing it with the
    line of ``the disclosure answer required`` for ``CREATE_PR_SUBCOMMAND``; ``list-prs --head DISCLOSED_BRANCH --state
    all`` lists none."""
    support = _support()
    _set_mode(no_commit=no_commit, disclosure=DISCLOSURE_REQUIRED)
    support.push_branch(git=no_commit.git, default_branch=repository.default_branch, branch=DISCLOSED_BRANCH)
    with pytest.raises(expected_exception=support.ForgeCommandError) as refused:
        support.create_pull_request(
            wrapper=no_commit.wrapper,
            head=DISCLOSED_BRANCH,
            base=repository.default_branch,
            title=PULL_TITLE.format(branch=DISCLOSED_BRANCH, run_id=repository.run_id),
            body=PULL_BODY.format(branch=DISCLOSED_BRANCH),
        )
    _assert_creation_refused(
        no_commit=no_commit, error=refused.value, verb=support.CREATE_PR_SUBCOMMAND, line=DISCLOSURE_REQUIRED_LINE
    )
    arguments = [CMD_LIST_PRS, OPTION_HEAD, DISCLOSED_BRANCH, OPTION_STATE, STATE_ALL]
    listed = [item.get(FIELD_NUMBER) for item in _records(wrapper=no_commit.wrapper, arguments=arguments)]
    assert not listed, f"`{_command(arguments=arguments)}` lists {listed} after the refused pull request"


def test_a_no_commit_clone_writes_nothing_and_opens_one_pull_request(ephemeral_repository: Any) -> None:
    """AC-1.1, AC-6.4, UB-3: in a clone recorded as a no-commit install, every refused issue verb and every landing
    verb exits 2 with the no-commit line and leaves the issue's state, labels, assignees, comments and body as they
    were; the pull request opens while the disclosure answer is ``not-required``, exactly one, open, and is refused
    with ``the disclosure answer required`` once that is recorded."""
    repository = ephemeral_repository
    number = _create_probe_issue(repository=repository)
    no_commit = _no_commit_clone(repository=repository)
    _set_mode(no_commit=no_commit, disclosure=DISCLOSURE_NOT_REQUIRED)
    before = _issue_read(no_commit=no_commit, number=number)
    _assert_as_created(read=before, number=number)

    problems = _refusal_problems(no_commit=no_commit, verbs=_refused_issue_verbs(number=number), line=NO_COMMIT_LINE)
    assert not problems, f"the no-commit clone did not refuse these writes of issue #{number}:\n" + "\n".join(problems)
    _assert_issue_creation_refused(repository=repository, no_commit=no_commit)

    pull = _open_pull(repository=repository, no_commit=no_commit)
    problems = _refusal_problems(no_commit=no_commit, verbs=_landing_verbs(number=pull), line=NO_COMMIT_LINE)
    assert not problems, f"the no-commit clone did not refuse these verbs of pull request #{pull}:\n" + "\n".join(
        problems
    )
    _assert_still_open(no_commit=no_commit, number=pull)
    _assert_disclosure_stops_the_pull(repository=repository, no_commit=no_commit)

    after = _issue_read(no_commit=no_commit, number=number)
    assert after == before, f"issue #{number} read {before} before the refused verbs and {after} after them"
