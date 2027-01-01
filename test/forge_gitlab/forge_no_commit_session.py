"""F:no-commit-session: a clone of this run's project recorded as a no-commit install writes nothing to the tracker,
lands nothing, and opens its merge request only while its disclosure answer is ``not-required``, against gitlab.com
(issue #172, design.md § Testing Strategy "The end-to-end check", C2, C3; AC-1.1, AC-6.4, UB-3).

The steps, in one test, in the design's order, on the session's project ``ephemeral_project``:

1. An issue, created through the fixture's committed clone (``ephemeral_project.wrapper``) with ``issue create``,
   labelled ``forge-no-commit``, the label made first with ``label create``.
2. The no-commit clone: a directory of its own under the session's workspace, the parent of the fixture's clone, as
   ``forge_framework_update.py`` places its machines, prepared as the fixture prepares its own clone (the support
   module's ``prepare_clone``, then ``fetch_seed``), with a ``SubprocessWrapperRunner`` bound to it. The product
   ``src/payload/scripts/install_mode.py set --mode no-commit --disclosure not-required`` runs there through
   ``_REUSED._invoke_together``, that clone its one working directory, as ``forge_framework_update.py`` ``_run_steps``
   starts the update script (``sys.executable -X sff_test_marker <script> <arguments>``), its answer decoded by the
   support module's ``_invocation``: it exits 0 printing ``recorded no-commit`` and ``recorded disclosure
   not-required``, and the mode record is a file in the clone's git common directory, as ``git rev-parse
   --path-format=absolute --git-common-dir`` names it.
3. The issue read in the no-commit clone with the reads of ``forge_claim_race.py``: ``issue show`` (its state, its
   label names and its assignees' usernames) and ``call plan#list-all-issue-notes`` (the ids of its notes that are no
   system notes).
4. Every refused issue verb of the requirements' Glossary, in the no-commit clone: ``issue create``; ``issue
   comment``, ``issue start``, ``issue release``, ``issue label-add``, ``issue label-remove``, ``issue assign``,
   ``issue close`` and ``issue reopen`` on that issue; ``label create``; and ``call`` of the write record
   ``plan#create-an-issue-note`` on that issue. Each exits 2 with nothing on standard output and exactly one line on
   standard error, the no-commit line naming the verb as typed and the mode record; ``issue list --state all`` then
   lists no issue of the refused creation's title.
5. A branch pushed from the no-commit clone (``push_branch``) and its merge request opened there with ``mr create``,
   printed ``opened`` from that branch to the default branch; ``mr list --source-branch <branch>`` lists exactly it,
   ``opened``.
6. ``mr approve``, ``mr merge``, ``enqueue-pr`` and ``dequeue-pr`` on it: each exits 2 with the no-commit line, and
   ``mr get`` still reads it ``opened``, ``mr list --source-branch <branch>`` listing it alone.
7. ``install_mode.py set --mode no-commit --disclosure required``, run as in step 2, and a second branch pushed:
   ``mr create`` of it exits 2 with the line of ``the disclosure answer required``, and ``mr list --source-branch
   <branch> --state all`` lists none.
8. The issue read again as in step 3, equal to the first read.

The refusals of steps 4 and 6 are each judged, and every refusal that is not one is reported together. Every read,
push and merge-request opening of steps 3 and 5 to 8 runs in the no-commit clone, so they also prove UB-3: a
subcommand that is no refused verb runs as before. The lines are this module's own literals, the refusals of
``src/payload/scripts/gitlab_wrapper.py`` ``_refuse_no_commit`` (design C3 steps 3 and 4), which the wrapper logs as
the whole line (its log format is the message alone), never read from the code under test; the mode record a line
names is compared, resolved, with the clone's record. GitLab's lists are read once, as the GitLab neighbours read them
(``forge_framework_update_ask.py`` ``_merge_requests``): a lagging list shows no creation either, and the exit 2 of a
refused creation is what shows nothing was sent.

The clone's working tree is the default branch's tip. Once ``forge_framework_update.py`` and
``forge_framework_update_ask.py`` have run, that tip holds their ``config/framework.json``, which names this run's
project, so the wrapper reads the project there and the token from the clone's ``config/gitlab.json``, which git
ignores (``prepare_clone`` writes ``config/`` into ``.git/info/exclude``); with this module run alone, the tip is the
seed and ``config/gitlab.json`` answers both.

The support module is ``sys.modules["forge_gitlab_ephemeral"]``, which ``conftest.py`` registers when it loads
``ephemeral.py`` by path; it is read inside the test body. No process module is imported and no wrapper's entry point
is read here: every process is started by the support module. Every issue, label, branch and merge request lives in
the run's project, which the session's teardown deletes; its ``remove_tree`` of the workspace removes the no-commit
clone and its token copies. No push carries a ``.gitlab-ci.yml``, so no pipeline starts (``forge_subcommands.py``
``test_no_pipeline_has_run``). The ``forge-gitlab`` job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (#10's DL-005).
SUPPORT_MODULE = "forge_gitlab_ephemeral"
ARGUMENT_SEPARATOR = " "
LINE_SEPARATOR = "\n"

# The mode script (issue #172 design C2), relative to the support module's ``CHECKOUT``, started as
# forge_framework_update.py `_run_steps` starts the update steps; its `set` and the lines it prints.
MODE_SCRIPT_PATH = Path("src") / "payload" / "scripts" / "install_mode.py"
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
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
#: The product GitLab wrapper's exit on a refusal before any request, ``EXIT_PROJECT_REFUSED``: the no-commit
#: refusal's, a ``GitLabNoCommitRefusedError``, among them (design C3).
WRAPPER_EXIT_REFUSED = 2
RECORD_GROUP = "record"


@dataclass(frozen=True)
class RefusalLine:
    """One refusal of the GitLab wrapper (design C3 steps 3 and 4), as it is logged, the whole line: the verb as
    typed, ``head``, the mode record, then ``tail``."""

    head: str
    tail: str

    def pattern(self, *, verb: str) -> re.Pattern[str]:
        """The line of ``verb``, the mode record it names in the group ``record``."""
        return re.compile(
            pattern=re.escape(pattern=verb + self.head) + f"(?P<{RECORD_GROUP}>.+?)" + re.escape(pattern=self.tail)
        )


NO_COMMIT_LINE = RefusalLine(
    head=": this clone is a no-commit install (",
    tail="): a work session writes nothing to the target's tracker and lands no pull request; nothing was sent",
)
DISCLOSURE_REQUIRED_LINE = RefusalLine(
    head=": this clone records the disclosure answer required (",
    tail="): the operator discloses and opens this pull request by hand; nothing was sent",
)

# The product GitLab wrapper's subcommands, options and records this module sends (gitlab_api/commands/).
ISSUE_GROUP = "issue"
LABEL_GROUP = "label"
MR_GROUP = "mr"
ACTION_CREATE = "create"
ACTION_SHOW = "show"
ACTION_LIST = "list"
ACTION_GET = "get"
ACTION_COMMENT = "comment"
ACTION_START = "start"
ACTION_RELEASE = "release"
ACTION_LABEL_ADD = "label-add"
ACTION_LABEL_REMOVE = "label-remove"
ACTION_ASSIGN = "assign"
ACTION_CLOSE = "close"
ACTION_REOPEN = "reopen"
ACTION_APPROVE = "approve"
ACTION_MERGE = "merge"
CMD_CALL = "call"
CMD_ENQUEUE_PR = "enqueue-pr"
CMD_DEQUEUE_PR = "dequeue-pr"
OPTION_TITLE = "--title"
OPTION_DESCRIPTION = "--description"
OPTION_LABELS = "--labels"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_BODY = "--body"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_ME = "--me"
OPTION_STATE = "--state"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_REASON = "--reason"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
PARAMETER_ASSIGNMENT = "="
# The records read and sent with `call` (``families/plan.py`` "Notes API: List all issue notes" and "Notes API: Create
# an issue note") and their path parameter. The creation is a ``POST`` in neither ``GATED_OPERATIONS`` nor
# ``DESTRUCTIVE_OPERATIONS`` of ``call``, so only the no-commit refusal keeps it from being sent.
NOTES_RECORD = "plan#list-all-issue-notes"
NOTE_CREATION_RECORD = "plan#create-an-issue-note"
ISSUE_IID_PARAMETER = "issue_iid"
STATE_OPENED = "opened"
STATE_ALL = "all"

# The fields of the printed records (docs.gitlab.com/api/issues/, /api/labels/, /api/notes/, /api/merge_requests/).
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_NAME = "name"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_USERNAME = "username"
FIELD_BODY = "body"
FIELD_SYSTEM = "system"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"

# What the test creates through the committed clone, and what the refused verbs would write were they sent.
PROBE_LABEL = "forge-no-commit"
LABEL_COLOR = "#5319E7"
ADDED_LABEL = "forge-no-commit-added"
CREATED_LABEL = "forge-no-commit-created"
CLAIMER_HOST = "forge-host-no-commit"
CLAIMER_RUN = "forge-run-no-commit"
ISSUE_TITLE = "The issue a no-commit clone leaves as it found it, of the forge run {run_id}"
ISSUE_DESCRIPTION = "An issue the GitLab forge suite's no-commit clone reads and does not write."
REFUSED_ISSUE_TITLE = "The issue a no-commit clone does not create, of the forge run {run_id}"
REFUSED_ISSUE_DESCRIPTION = "An issue the GitLab forge suite's no-commit clone is refused."
NOTE_TEXT = "A note the GitLab forge suite's no-commit clone does not post."
DEQUEUE_REASON = "A reason the GitLab forge suite's no-commit clone does not post."

# The merge requests of steps 5 to 7: one branch each, pushed from the no-commit clone.
OPEN_BRANCH = "forge-no-commit-open"
DISCLOSED_BRANCH = "forge-no-commit-disclosure"
MR_TITLE = "The merge request of {branch} from a no-commit clone of the forge run {run_id}"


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
    """What the refused verbs leave as it was (steps 3 and 8): the issue's state, its label names and its assignees'
    usernames, each sorted, and the sorted ids of its notes that are no system notes."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    notes: Tuple[int, ...]


@dataclass(frozen=True)
class WrapperVerb:
    """One verb of the product GitLab wrapper: its words as typed, which a refusal names, and the arguments after
    them."""

    words: Tuple[str, ...]
    arguments: Tuple[str, ...]

    @property
    def verb(self) -> str:
        """The verb as a refusal names it: its words, joined by a space (``issue start``)."""
        return ARGUMENT_SEPARATOR.join(self.words)

    @property
    def argv(self) -> List[str]:
        """The product wrapper's arguments: the words, then the arguments."""
        return [*self.words, *self.arguments]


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


def _printed(*, invocation: Any) -> str:
    """What an invocation answered, for a failure message: its exit code and both streams."""
    return f"exit {invocation.returncode}\nstandard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"


def _answer(*, wrapper: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product GitLab wrapper ``wrapper`` starts printed for ``arguments``; an exit other than 0 fails the
    test with what it printed."""
    invocation = wrapper.run(arguments=list(arguments))
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation.json()


def _record(*, wrapper: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product GitLab wrapper printed for ``arguments``."""
    answer = _answer(wrapper=wrapper, arguments=arguments)
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, wrapper: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product GitLab wrapper printed for ``arguments``, every page of a paged record."""
    answer = _answer(wrapper=wrapper, arguments=arguments)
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
    """The issue's label names, sorted."""
    labels = issue.get(FIELD_LABELS)
    assert isinstance(labels, list), f"issue #{issue.get(FIELD_IID)} has no {FIELD_LABELS} list: {issue}"
    return sorted(str(label) for label in labels)


def _assignee_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The usernames of the issue's assignees, sorted."""
    assignees = issue.get(FIELD_ASSIGNEES)
    assert isinstance(assignees, list) and all(isinstance(person, dict) for person in assignees), (
        f"issue #{issue.get(FIELD_IID)} has no {FIELD_ASSIGNEES} list of users: {issue}"
    )
    return sorted(str(person.get(FIELD_USERNAME)) for person in assignees)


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


def _create_probe_issue(*, project: Any) -> int:
    """Step 1, through the fixture's committed clone: ``label create`` of ``PROBE_LABEL``, then ``issue create --title
    <title> --description <ISSUE_DESCRIPTION> --labels <PROBE_LABEL>``. Answers the issue's ``iid``, the issue asserted
    open, titled so and carrying ``PROBE_LABEL`` alone."""
    label_arguments = [LABEL_GROUP, ACTION_CREATE, OPTION_NAME, PROBE_LABEL, OPTION_COLOR, LABEL_COLOR]
    label = _record(wrapper=project.wrapper, arguments=label_arguments)
    assert label.get(FIELD_NAME) == PROBE_LABEL, f"`{_command(arguments=label_arguments)}` printed {label}"
    title = ISSUE_TITLE.format(run_id=project.run_id)
    arguments = [
        ISSUE_GROUP,
        ACTION_CREATE,
        OPTION_TITLE,
        title,
        OPTION_DESCRIPTION,
        ISSUE_DESCRIPTION,
        OPTION_LABELS,
        PROBE_LABEL,
    ]
    created = _record(wrapper=project.wrapper, arguments=arguments)
    iid = _iid(item=created)
    opened = (created.get(FIELD_TITLE), created.get(FIELD_STATE), _labels(issue=created))
    assert opened == (title, STATE_OPENED, [PROBE_LABEL]), (
        f"the created issue #{iid} is {created}, not open {title!r} labelled {PROBE_LABEL} alone"
    )
    logger.info("Created the issue #%s through the committed clone", iid)
    return iid


def _no_commit_clone(*, project: Any) -> NoCommitClone:
    """Step 2: the clone ``<workspace>/no-commit-clone``, the workspace the parent of the fixture's clone, prepared as
    the fixture prepares its own (``prepare_clone`` with the test token, then ``fetch_seed`` of the default branch),
    its git runner given ``CLONE_GIT_HELPER``, its product-wrapper runner bound to it, and its mode record in the git
    common directory that ``git rev-parse --path-format=absolute --git-common-dir`` names there."""
    support = _support()
    clone = project.clone.parent / NO_COMMIT_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone, helper=support.CLONE_GIT_HELPER)
    credential = support.find_test_credential(checkout=support.CHECKOUT, credential_file=support.TEST_CREDENTIAL_FILE)
    support.prepare_clone(clone=clone, token=support.read_test_token(path=credential), path=project.path, git=git)
    support.fetch_seed(git=git, default_branch=project.default_branch)
    common = Path(_git_output(git=git, arguments=support._REUSED.GIT_COMMON_DIR_ARGUMENTS))
    logger.info("Prepared the no-commit clone %s", clone)
    return NoCommitClone(
        clone=clone,
        git=git,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
        record=common / RECORD_FILENAME,
    )


def _mode_script() -> Path:
    """This checkout's ``src/payload/scripts/install_mode.py``, an absolute path built from the support module's
    ``CHECKOUT``; a script that is not a file fails."""
    script = _support().CHECKOUT / MODE_SCRIPT_PATH
    assert script.is_file(), f"the mode script {script} is not a file"
    return script


def _set_mode(*, no_commit: NoCommitClone, disclosure: str) -> None:
    """``install_mode.py set --mode no-commit --disclosure <disclosure>`` in the no-commit clone, started as
    ``sys.executable -X sff_test_marker <script> ...`` through ``_REUSED._invoke_together``, the clone its one working
    directory, and decoded by the support module's ``_invocation``: it exits 0 printing ``recorded no-commit`` and
    ``recorded disclosure <disclosure>``, and the mode record is a file."""
    support = _support()
    arguments = [MODE_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, disclosure]
    argv = [sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(_mode_script()), *arguments]
    completed = support._REUSED._invoke_together(argv_lists=[argv], directory=None, directories=[no_commit.clone])
    assert len(completed) == 1, f"`_invoke_together` answered {len(completed)} processes for one mode script run"
    invocation = support._invocation(
        returncode=completed[0].returncode, stdout=completed[0].stdout, stderr=completed[0].stderr
    )
    command = _command(arguments=arguments)
    assert invocation.returncode == MODE_EXIT_OK, (
        f"`install_mode.py {command}` in the no-commit clone did not exit {MODE_EXIT_OK}: "
        f"{_printed(invocation=invocation)}"
    )
    expected = [LINE_RECORDED.format(mode=MODE_NO_COMMIT), LINE_RECORDED_DISCLOSURE.format(answer=disclosure)]
    printed = invocation.stdout.splitlines()
    assert printed == expected, f"`install_mode.py {command}` printed {printed}, not {expected}"
    assert no_commit.record.is_file(), f"`install_mode.py {command}` left no mode record {no_commit.record}"
    logger.info("The no-commit clone records the disclosure answer %s", disclosure)


# ---------------------------------------------------------------------------------------------------------------------
# Steps 3 and 8: the issue as the refused verbs must leave it
# ---------------------------------------------------------------------------------------------------------------------


def _issue_read(*, no_commit: NoCommitClone, iid: int) -> IssueRead:
    """Issue ``iid`` read in the no-commit clone: ``issue show`` and ``call plan#list-all-issue-notes`` (every page),
    as ``forge_claim_race.py`` ``_claim_state`` reads them."""
    issue = _record(wrapper=no_commit.wrapper, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])
    path = _assignment(name=ISSUE_IID_PARAMETER, value=str(iid))
    notes = _records(wrapper=no_commit.wrapper, arguments=[CMD_CALL, NOTES_RECORD, OPTION_PATH, path])
    posted = [note.get(FIELD_ID) for note in notes if note.get(FIELD_SYSTEM) is not True]
    numbered = [note_id for note_id in posted if isinstance(note_id, int) and not isinstance(note_id, bool)]
    assert numbered == posted, f"a note of issue #{iid} has no integer {FIELD_ID}: {posted}"
    return IssueRead(
        state=str(issue.get(FIELD_STATE)),
        labels=tuple(_labels(issue=issue)),
        assignees=tuple(_assignee_names(issue=issue)),
        notes=tuple(sorted(numbered)),
    )


def _assert_as_created(*, read: IssueRead, iid: int) -> None:
    """Step 3: the issue reads as step 1 created it: open, labelled ``PROBE_LABEL`` alone, with no assignee and no
    note that is no system note."""
    created = IssueRead(state=STATE_OPENED, labels=(PROBE_LABEL,), assignees=(), notes=())
    assert read == created, (
        f"issue #{iid}, read in the no-commit clone, is {read}, not open, labelled {PROBE_LABEL} alone, unassigned and "
        "without notes"
    )


# ---------------------------------------------------------------------------------------------------------------------
# The refusals (design C3)
# ---------------------------------------------------------------------------------------------------------------------


def _record_problem(*, no_commit: NoCommitClone, named: str, command: str) -> Optional[str]:
    """Whether the mode record a refusal of ``command`` names, resolved against the clone, is the clone's own: None,
    else the problem."""
    if (no_commit.clone / Path(named)).resolve() == no_commit.record.resolve():
        return None
    return f"`{command}` names the mode record {named!r}, not {no_commit.record}"


def _refusal_problem(*, no_commit: NoCommitClone, refused: WrapperVerb, line: RefusalLine) -> Optional[str]:
    """``refused`` run in the no-commit clone: None when it exits 2 with nothing on standard output and exactly one
    line on standard error, ``line`` for its verb naming the clone's mode record; else the problem, with what it
    printed."""
    command = _command(arguments=refused.argv)
    invocation = no_commit.wrapper.run(arguments=refused.argv)
    lines = [text for text in invocation.stderr.splitlines() if text.strip()]
    match = line.pattern(verb=refused.verb).fullmatch(string=lines[0]) if len(lines) == 1 else None
    if invocation.returncode != WRAPPER_EXIT_REFUSED or match is None or invocation.stdout.strip():
        return (
            f"`{command}` did not exit {WRAPPER_EXIT_REFUSED} with nothing on standard output and exactly one line on "
            f"standard error, the refusal `{refused.verb}{line.head}<record>{line.tail}`: "
            f"{_printed(invocation=invocation)}"
        )
    return _record_problem(no_commit=no_commit, named=match.group(RECORD_GROUP), command=command)


def _refusal_problems(*, no_commit: NoCommitClone, verbs: Sequence[WrapperVerb], line: RefusalLine) -> List[str]:
    """The problem of each of ``verbs`` that is not refused with ``line`` (``_refusal_problem``), in their order."""
    found = [_refusal_problem(no_commit=no_commit, refused=refused, line=line) for refused in verbs]
    return [problem for problem in found if problem is not None]


# ---------------------------------------------------------------------------------------------------------------------
# Step 4: the refused issue verbs
# ---------------------------------------------------------------------------------------------------------------------


def _refused_title(*, run_id: str) -> str:
    """The title of the issue creation the no-commit clone is refused."""
    return REFUSED_ISSUE_TITLE.format(run_id=run_id)


def _refused_issue_verbs(*, iid: int, run_id: str) -> List[WrapperVerb]:
    """The refused verbs of the requirements' Glossary that create an issue, write issue ``iid`` or create a label of
    the project, each with arguments its parser takes: ``issue create``, the issue verbs on ``iid``, ``label create``,
    and ``call`` of ``plan#create-an-issue-note`` on ``iid``."""
    issue = str(iid)
    creation = (OPTION_TITLE, _refused_title(run_id=run_id), OPTION_DESCRIPTION, REFUSED_ISSUE_DESCRIPTION)
    claimer = (OPTION_HOST, CLAIMER_HOST, OPTION_RUN_ID, CLAIMER_RUN)
    label = (OPTION_NAME, CREATED_LABEL, OPTION_COLOR, LABEL_COLOR)
    note = (
        NOTE_CREATION_RECORD,
        OPTION_PATH,
        _assignment(name=ISSUE_IID_PARAMETER, value=issue),
        OPTION_RAW_FIELD,
        _assignment(name=FIELD_BODY, value=NOTE_TEXT),
    )
    return [
        WrapperVerb(words=(ISSUE_GROUP, ACTION_CREATE), arguments=creation),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_COMMENT), arguments=(issue, OPTION_BODY, NOTE_TEXT)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_START), arguments=(issue, *claimer)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_RELEASE), arguments=(issue, *claimer)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_LABEL_ADD), arguments=(issue, OPTION_LABELS, ADDED_LABEL)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_LABEL_REMOVE), arguments=(issue, OPTION_LABELS, PROBE_LABEL)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_ASSIGN), arguments=(issue, OPTION_ME)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_CLOSE), arguments=(issue,)),
        WrapperVerb(words=(ISSUE_GROUP, ACTION_REOPEN), arguments=(issue,)),
        WrapperVerb(words=(LABEL_GROUP, ACTION_CREATE), arguments=label),
        WrapperVerb(words=(CMD_CALL,), arguments=note),
    ]


def _assert_no_issue_titled(*, no_commit: NoCommitClone, title: str) -> None:
    """``issue list --state all`` in the no-commit clone lists no issue titled ``title``."""
    arguments = [ISSUE_GROUP, ACTION_LIST, OPTION_STATE, STATE_ALL]
    issues = _records(wrapper=no_commit.wrapper, arguments=arguments)
    created = [issue.get(FIELD_IID) for issue in issues if issue.get(FIELD_TITLE) == title]
    assert not created, f"the refused issue {title!r} is listed as {created} by `{_command(arguments=arguments)}`"


# ---------------------------------------------------------------------------------------------------------------------
# Steps 5 to 7: the merge requests
# ---------------------------------------------------------------------------------------------------------------------


def _merge_request_creation(*, project: Any, branch: str) -> WrapperVerb:
    """``mr create --source <branch> --target <default branch> --title <title>``."""
    title = MR_TITLE.format(branch=branch, run_id=project.run_id)
    return WrapperVerb(
        words=(MR_GROUP, ACTION_CREATE),
        arguments=(OPTION_SOURCE, branch, OPTION_TARGET, project.default_branch, OPTION_TITLE, title),
    )


def _merge_requests(*, no_commit: NoCommitClone, branch: str, state: str) -> List[Mapping[str, Any]]:
    """The merge requests of the source branch ``branch`` in ``state``, ``mr list --source-branch <branch> --state
    <state>`` in the no-commit clone (every page)."""
    arguments = [MR_GROUP, ACTION_LIST, OPTION_SOURCE_BRANCH, branch, OPTION_STATE, state]
    return _records(wrapper=no_commit.wrapper, arguments=arguments)


def _open_merge_request(*, project: Any, no_commit: NoCommitClone) -> int:
    """Step 5: ``OPEN_BRANCH`` pushed from the no-commit clone (``push_branch``) and its merge request opened there
    (``mr create``), asserted printed ``opened`` from ``OPEN_BRANCH`` to the default branch; ``mr list
    --source-branch OPEN_BRANCH`` lists exactly it, ``opened``. Answers its ``iid``."""
    pushed = _support().push_branch(git=no_commit.git, default_branch=project.default_branch, branch=OPEN_BRANCH)
    creation = _merge_request_creation(project=project, branch=OPEN_BRANCH)
    created = _record(wrapper=no_commit.wrapper, arguments=creation.argv)
    iid = _iid(item=created)
    printed = (created.get(FIELD_STATE), created.get(FIELD_SOURCE_BRANCH), created.get(FIELD_TARGET_BRANCH))
    expected = (STATE_OPENED, OPEN_BRANCH, project.default_branch)
    assert printed == expected, f"`{_command(arguments=creation.argv)}` printed {printed}, not {expected}: {created}"
    logger.info("The no-commit clone opened the merge request !%s of %s at %s", iid, OPEN_BRANCH, pushed)
    listed = [
        (_iid(item=item), item.get(FIELD_STATE))
        for item in _merge_requests(no_commit=no_commit, branch=OPEN_BRANCH, state=STATE_OPENED)
    ]
    assert listed == [(iid, STATE_OPENED)], (
        f"`{MR_GROUP} {ACTION_LIST} {OPTION_SOURCE_BRANCH} {OPEN_BRANCH}` lists {listed}, not the open merge request "
        f"!{iid} alone"
    )
    return iid


def _landing_verbs(*, iid: int) -> List[WrapperVerb]:
    """Step 6: the refused verbs that approve, merge, enqueue or dequeue merge request ``iid``."""
    merge_request = str(iid)
    return [
        WrapperVerb(words=(MR_GROUP, ACTION_APPROVE), arguments=(merge_request,)),
        WrapperVerb(words=(MR_GROUP, ACTION_MERGE), arguments=(merge_request,)),
        WrapperVerb(words=(CMD_ENQUEUE_PR,), arguments=(merge_request,)),
        WrapperVerb(words=(CMD_DEQUEUE_PR,), arguments=(merge_request, OPTION_REASON, DEQUEUE_REASON)),
    ]


def _assert_still_open(*, no_commit: NoCommitClone, iid: int) -> None:
    """Step 6: ``mr get <iid>`` in the no-commit clone reads it ``opened``, and ``mr list --source-branch
    OPEN_BRANCH`` lists it alone."""
    read = _record(wrapper=no_commit.wrapper, arguments=[MR_GROUP, ACTION_GET, str(iid)])
    assert read.get(FIELD_STATE) == STATE_OPENED, (
        f"merge request !{iid} reads {read.get(FIELD_STATE)!r} after the refused landing verbs, not {STATE_OPENED}"
    )
    listed = [_iid(item=item) for item in _merge_requests(no_commit=no_commit, branch=OPEN_BRANCH, state=STATE_OPENED)]
    assert listed == [iid], (
        f"`{MR_GROUP} {ACTION_LIST} {OPTION_SOURCE_BRANCH} {OPEN_BRANCH}` lists {listed} after the refused landing "
        f"verbs, not [{iid}]"
    )


def _assert_disclosure_stops_the_merge_request(*, project: Any, no_commit: NoCommitClone) -> None:
    """Step 7: with the disclosure answer ``required`` recorded, ``DISCLOSED_BRANCH`` pushed from the no-commit clone
    and its ``mr create`` refused there with the line of ``the disclosure answer required``; ``mr list
    --source-branch DISCLOSED_BRANCH --state all`` lists none."""
    _set_mode(no_commit=no_commit, disclosure=DISCLOSURE_REQUIRED)
    _support().push_branch(git=no_commit.git, default_branch=project.default_branch, branch=DISCLOSED_BRANCH)
    creation = _merge_request_creation(project=project, branch=DISCLOSED_BRANCH)
    problem = _refusal_problem(no_commit=no_commit, refused=creation, line=DISCLOSURE_REQUIRED_LINE)
    assert problem is None, problem
    listed = [
        _iid(item=item) for item in _merge_requests(no_commit=no_commit, branch=DISCLOSED_BRANCH, state=STATE_ALL)
    ]
    assert not listed, (
        f"`{MR_GROUP} {ACTION_LIST} {OPTION_SOURCE_BRANCH} {DISCLOSED_BRANCH} {OPTION_STATE} {STATE_ALL}` lists "
        f"{listed} after the refused merge request"
    )


def test_a_no_commit_clone_writes_nothing_and_opens_one_merge_request(ephemeral_project: Any) -> None:
    """AC-1.1, AC-6.4, UB-3: in a clone recorded as a no-commit install, every refused issue verb and every landing
    verb exits 2 with the no-commit line and leaves the issue's state, labels, assignees and notes as they were; the
    merge request opens while the disclosure answer is ``not-required``, exactly one, ``opened``, and is refused with
    ``the disclosure answer required`` once that is recorded."""
    project = ephemeral_project
    iid = _create_probe_issue(project=project)
    no_commit = _no_commit_clone(project=project)
    _set_mode(no_commit=no_commit, disclosure=DISCLOSURE_NOT_REQUIRED)
    before = _issue_read(no_commit=no_commit, iid=iid)
    _assert_as_created(read=before, iid=iid)

    verbs = _refused_issue_verbs(iid=iid, run_id=project.run_id)
    problems = _refusal_problems(no_commit=no_commit, verbs=verbs, line=NO_COMMIT_LINE)
    assert not problems, f"the no-commit clone did not refuse these writes of issue #{iid}:\n" + LINE_SEPARATOR.join(
        problems
    )
    _assert_no_issue_titled(no_commit=no_commit, title=_refused_title(run_id=project.run_id))

    merge_request = _open_merge_request(project=project, no_commit=no_commit)
    problems = _refusal_problems(no_commit=no_commit, verbs=_landing_verbs(iid=merge_request), line=NO_COMMIT_LINE)
    assert not problems, (
        f"the no-commit clone did not refuse these verbs of merge request !{merge_request}:\n"
        + LINE_SEPARATOR.join(problems)
    )
    _assert_still_open(no_commit=no_commit, iid=merge_request)
    _assert_disclosure_stops_the_merge_request(project=project, no_commit=no_commit)

    after = _issue_read(no_commit=no_commit, iid=iid)
    assert after == before, f"issue #{iid} read {before} before the refused verbs and {after} after them"
