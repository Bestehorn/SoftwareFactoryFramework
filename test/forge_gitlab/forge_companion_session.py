"""F:companion-session: a no-commit clone of this run's project, bound to a companion project, writes every tracker
verb to the companion and only its merge request to the target, against gitlab.com (issue #186, design C8; AC-9.1).

The steps, in one test, in design C8's order, on the session's project ``ephemeral_project`` (the target) and the run's
companion, the second project of the test group the support module's ``companion_project`` creates and deletes:

1. Target issue T, created through the fixture's committed clone (``ephemeral_project.wrapper``) with ``issue create``,
   labelled ``forge-companion-target``, the label made first with ``label create``, as
   ``forge_no_commit_session.py`` labels its issue; its ``iid`` and ``web_url`` kept (``_target_issue``).
2. Inside the support module's ``companion_project``, whose record is asserted to be the test group's project
   ``companion_path`` of the run id: the companion checkout (``prepare_companion_checkout``: its ``origin`` the
   companion, its ``config/gitlab.json`` naming the target, git's token helper in its local config) and a committed
   reader clone of the companion (``prepare_clone``, then ``fetch_seed`` of the companion's default branch, as the
   fixture prepares its own clone), each in a directory this module's own constant names under the session's
   workspace, the parent of the fixture's clone.
3. The no-commit clone of the target, in ``SESSION_DIRECTORY`` under that workspace (never
   ``forge_no_commit_session.py`` ``NO_COMMIT_DIRECTORY``), prepared as that module's ``_no_commit_clone`` prepares its
   clone. The product ``src/payload/scripts/install_mode.py set --mode no-commit --disclosure not-required``, then
   ``install_mode.py companion bind --path <checkout>``, each started there through ``_REUSED._invoke_together`` as
   ``forge_no_commit_session.py`` ``_set_mode`` starts it: the first exits 0 printing ``recorded no-commit`` and
   ``recorded disclosure not-required``, the second exits 0 printing ``bound <checkout>``, the checkout resolved with
   forward slashes. From then on the wrapper in the no-commit clone reads its settings and its token under the
   companion checkout (its root record), whose ``config/gitlab.json`` still names the target as ``project_id``.
4. Snapshot S0 through the fixture's committed clone (``_snapshot``): every issue (``issue list --state all``) and
   every merge request (``call ai-coding#list-project-merge-requests --query state=all``) of the target, keyed by
   kind and ``iid`` (GitLab numbers issues and merge requests separately), each with its state, its label names, its
   assignees' usernames and the ids of its notes whose ``system`` is false (``call plan#list-all-issue-notes`` and
   ``call plan#list-all-merge-request-notes``, as ``forge_no_commit_session.py`` ``_issue_read`` reads them), and the
   target's labels (``label list``: each ``id``, ``name``, ``description`` and ``color``).
5. In the no-commit clone, each write read back through the reader clone: the companion's labels ``in-progress`` (the
   wrapper's default in-progress label, unless the reader's ``label list`` lists it already) and
   ``forge-companion-added`` made with ``label create``; companion issue X (``issue create``), its description one
   unticked task item and ``Target: <T's web_url>``; ``issue start X --host forge-host-companion --run-id
   forge-run-companion``, the claimer arguments ``forge_claim_race.py`` passes, printing X, after which X's claim label
   ``sff-claim-<X>`` (``call plan#retrieve-a-project-label``) describes that claimer and X carries ``in-progress`` and
   the token's user (``call software-supply-chain-security#as-a-regular-user-1``); ``issue label-add X``; the
   checklist tick, ``call plan#update-an-issue --path issue_iid=<X> -f description=<the ticked description>`` with no
   ``id``, so the ``call`` defaults to the companion; and a second companion issue (``issue create``) naming T's
   ``web_url``.
6. A branch pushed from the fixture's committed clone (``push_branch``), its merge request opened from the no-commit
   clone (``mr create``), printed ``opened`` from that branch to the default branch, and listed open on the target by
   the fixture's committed clone (``mr list --source-branch <branch>``).
7. ``issue comment X --body <the merge request's web_url>``, read back, re-read within ``NOTE_DEADLINE_SECONDS``, as a
   note of X whose body is that URL marked with a blank line and ``<!-- software-factory-framework -->``; then
   ``issue close X``, read back ``closed``.
8. A tracker write naming the target, from the no-commit clone: ``call plan#create-an-issue-note`` with the support
   module's ``target_path_arguments`` (``--path id=<the target's full path>``) and ``--path issue_iid=<T>``. It exits 2
   with nothing on standard output and exactly one line on standard error, ``DESTINATION_LINE`` naming ``call``, the
   companion and the target. The GitLab wrapper logs the message alone (its log format is ``%(message)s``), so the line
   carries no ``ERROR:`` prefix.
9. Snapshot S1, read as S0 and read again every ``LIST_PAUSE_SECONDS`` until it holds the merge request's key, within
   ``LIST_DEADLINE_SECONDS``: every entry of S0 as S0 holds it, the target's labels as S0's, and the keys S1 holds
   beyond S0 exactly the merge request's.

The lines and values are this module's own literals, never read from the code under test. A companion issue naming T's
URL adds a system note to T, which AC-9.1 leaves out (design § Residuals), so only notes whose ``system`` is false are
compared.

The support module is ``sys.modules["forge_gitlab_ephemeral"]``, which ``conftest.py`` registers when it loads
``ephemeral.py`` by path; it is read inside the test body. This module expects of it, beside what the other modules
read, issue #186 design C8's GitLab support: ``companion_path(*, run_id)``, the companion's path in the test group;
``companion_project(*, project)``, a context manager around the run's companion yielding its ``CreatedProject`` and
deleting it afterwards; ``prepare_companion_checkout(*, checkout, token, companion, target, git)``, ``companion`` that
``CreatedProject`` and ``target`` the target's path in the test group (``ephemeral_project.path``), the checkout left on
the companion's default branch at its seed; and ``target_path_arguments(*, project)``, the arguments ``--path
id=<project's full path>``. No process module is imported and no wrapper's entry point is read here: every process is
started by the support module. Every label, issue and note of steps 5 and 7 lives in the companion, which
``companion_project`` deletes by its own path; T, the branch and the merge request live in the run's project, which the
session's teardown deletes; its ``remove_tree`` of the workspace removes the three clones and their token copies. No
push carries a ``.gitlab-ci.yml``, so no pipeline starts (``forge_subcommands.py`` ``test_no_pipeline_has_run``). The
``forge-gitlab`` job of CI runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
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

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (#10's DL-005).
SUPPORT_MODULE = "forge_gitlab_ephemeral"
ARGUMENT_SEPARATOR = " "
LINE_SEPARATOR = "\n"

# Steps 2 and 3: the directories of this module's three clones under the session's workspace, beside the fixture's.
CHECKOUT_DIRECTORY = "companion-checkout"
READER_DIRECTORY = "companion-reader"
SESSION_DIRECTORY = "companion-session-clone"

# The mode script (issue #172 design C2, issue #174 design D5), relative to the support module's ``CHECKOUT``, started
# as ``forge_no_commit_session.py`` ``_set_mode`` starts it; its ``set`` and ``companion bind`` and the lines they
# print.
MODE_SCRIPT_PATH = Path("src") / "payload" / "scripts" / "install_mode.py"
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
MODE_SET = "set"
MODE_COMPANION = "companion"
COMPANION_BIND = "bind"
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_NOT_REQUIRED = "not-required"
MODE_EXIT_OK = 0
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
LINE_BOUND = "bound {checkout}"

WRAPPER_EXIT_OK = 0
#: The product GitLab wrapper's exit on a refusal before any request, ``EXIT_PROJECT_REFUSED``: the companion route's
#: refusals, each a ``GitLabNoCommitRefusedError``, among them (design C4).
WRAPPER_EXIT_REFUSED = 2

# The product GitLab wrapper's subcommands and options this module sends (gitlab_api/commands/).
ISSUE_GROUP = "issue"
LABEL_GROUP = "label"
MR_GROUP = "mr"
ACTION_CREATE = "create"
ACTION_LIST = "list"
ACTION_SHOW = "show"
ACTION_START = "start"
ACTION_LABEL_ADD = "label-add"
ACTION_COMMENT = "comment"
ACTION_CLOSE = "close"
CMD_CALL = "call"
OPTION_TITLE = "--title"
OPTION_DESCRIPTION = "--description"
OPTION_LABELS = "--labels"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_BODY = "--body"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_STATE = "--state"
OPTION_SOURCE = "--source"
OPTION_TARGET = "--target"
OPTION_SOURCE_BRANCH = "--source-branch"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
PARAMETER_ASSIGNMENT = "="

# The records read and sent with `call` (``families/plan.py``: "Notes API: List all issue notes", "List all merge
# request notes", "Create an issue note", "Issues API: Update an issue", "Project labels API: Get a single project
# label"; ``families/ai_coding.py`` "Merge requests API: List project merge requests";
# ``families/software_supply_chain_security.py`` "Users API: As a regular user") and their parameters.
ISSUE_NOTES_RECORD = "plan#list-all-issue-notes"
MERGE_REQUEST_NOTES_RECORD = "plan#list-all-merge-request-notes"
MERGE_REQUESTS_RECORD = "ai-coding#list-project-merge-requests"
NOTE_CREATION_RECORD = "plan#create-an-issue-note"
ISSUE_UPDATE_RECORD = "plan#update-an-issue"
LABEL_READ_RECORD = "plan#retrieve-a-project-label"
CURRENT_USER_RECORD = "software-supply-chain-security#as-a-regular-user-1"
ISSUE_IID_PARAMETER = "issue_iid"
MERGE_REQUEST_IID_PARAMETER = "merge_request_iid"
LABEL_ID_PARAMETER = "label_id"
ANCESTOR_GROUPS_PARAMETER = "include_ancestor_groups"
TEXT_FALSE = "false"
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
STATE_ALL = "all"

# The fields of the printed records (docs.gitlab.com/api/issues/, /api/labels/, /api/notes/, /api/merge_requests/,
# /api/users/).
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_NAME = "name"
FIELD_COLOR = "color"
FIELD_DESCRIPTION = "description"
FIELD_TITLE = "title"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_USERNAME = "username"
FIELD_BODY = "body"
FIELD_SYSTEM = "system"
FIELD_WEB_URL = "web_url"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"

# Step 4: the kinds of a snapshot's keys, since GitLab numbers issues and merge requests separately.
KIND_ISSUE = "issue"
KIND_MERGE_REQUEST = "merge_request"

# What the session writes: the target's label, the companion's labels (the wrapper's default in-progress label among
# them), the claimer of ``forge_claim_race.py``'s shape, and what a claim leaves on the companion (issue #101 D2).
TARGET_LABEL = "forge-companion-target"
COMPANION_LABEL = "forge-companion-added"
IN_PROGRESS_LABEL = "in-progress"
LABEL_COLOR = "#0E8A16"
CLAIMER_HOST = "forge-host-companion"
CLAIMER_RUN = "forge-run-companion"
CLAIM_LABEL_PREFIX = "sff-claim-"
CLAIM_DESCRIPTION = "host={host} run={run}"
#: ``issue comment`` posts its body, a blank line, then this marker (issue #97 D2).
COMMENT_MARKER = "<!-- software-factory-framework -->"
MARKER_SEPARATOR = "\n\n"
TARGET_TITLE = "The target issue a companion session leaves as it found it, of the forge run {run_id}"
TARGET_DESCRIPTION = "An issue of the target that the GitLab forge suite's companion session names and never writes."
COMPANION_TITLE = "The companion issue of the forge run {run_id}"
SECOND_COMPANION_TITLE = "The second companion issue of the forge run {run_id}"
TASK_ITEM = "The companion session's one task item"
UNTICKED = "- [ ] "
TICKED = "- [x] "
TARGET_LINE = "Target: {url}"
DESCRIPTION_SEPARATOR = "\n\n"
FOREIGN_NOTE = "A note the GitLab forge suite's companion session does not post on the target."

# Step 6: the merge request's branch, pushed from the fixture's committed clone.
SESSION_BRANCH = "forge-companion-session"
MR_TITLE = "The merge request of {branch} from a companion session of the forge run {run_id}"

#: Step 8: design § Error handling's refusal of a tracker-write ``call`` naming another project (AC-3.1), the whole
#: line as the GitLab wrapper logs it: the verb, the companion's project path and the project the call names.
DESTINATION_LINE = (
    "{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; "
    "nothing was sent"
)

# The bounded re-reads: of X's notes until the comment appears (GitLab lists a just-posted note late, as
# ``forge_claim_race.py`` ``_await_claim_records`` waits for a claim record), and of S1 until it holds the merge
# request, each a pause between reads and a deadline measured with ``time.monotonic`` from before the first read.
NOTE_PAUSE_SECONDS = 2.0
NOTE_DEADLINE_SECONDS = 60.0
LIST_PAUSE_SECONDS = 2.0
LIST_DEADLINE_SECONDS = 60.0


@dataclass(frozen=True)
class CreatedItem:
    """An issue or merge request the session created: its ``iid`` and its ``web_url``, as its creation printed them."""

    iid: int
    web_url: str


@dataclass(frozen=True)
class CompanionSession:
    """Steps 2 and 3: the companion's ``CreatedProject``, its checkout, the product-wrapper runner of the reader clone,
    and the no-commit clone bound to the checkout with its git runner and its product-wrapper runner."""

    companion: Any
    checkout: Path
    reader: Any
    clone: Path
    git: Any
    wrapper: Any


@dataclass(frozen=True)
class TrackerItem:
    """One issue or merge request of a snapshot (step 4): its state, its label names and its assignees' usernames,
    each sorted, and the sorted ids of its notes whose ``system`` is false."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    notes: Tuple[int, ...]


@dataclass(frozen=True)
class TargetSnapshot:
    """Steps 4 and 9: every issue and merge request of the target by its ``(kind, iid)``, and the target's labels, each
    its ``id``, ``name``, ``description`` and ``color``, in their ``repr`` order."""

    items: Mapping[Tuple[str, int], TrackerItem]
    labels: Tuple[Tuple[Any, Any, Any, Any], ...]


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


def _created(*, item: Mapping[str, Any], what: str) -> CreatedItem:
    """The ``iid`` and the ``web_url`` text of the created ``what``."""
    web_url = item.get(FIELD_WEB_URL)
    assert isinstance(web_url, str) and web_url, f"the created {what} has no {FIELD_WEB_URL} text: {item}"
    return CreatedItem(iid=_iid(item=item), web_url=web_url)


def _labels(*, item: Mapping[str, Any]) -> Tuple[str, ...]:
    """The label names of an issue or a merge request, sorted."""
    labels = item.get(FIELD_LABELS)
    assert isinstance(labels, list), f"#{item.get(FIELD_IID)} has no {FIELD_LABELS} list: {item}"
    return tuple(sorted(str(label) for label in labels))


def _assignee_names(*, item: Mapping[str, Any]) -> Tuple[str, ...]:
    """The usernames of the assignees of an issue or a merge request, sorted."""
    assignees = item.get(FIELD_ASSIGNEES)
    assert isinstance(assignees, list) and all(isinstance(person, dict) for person in assignees), (
        f"#{item.get(FIELD_IID)} has no {FIELD_ASSIGNEES} list of users: {item}"
    )
    return tuple(sorted(str(person.get(FIELD_USERNAME)) for person in assignees))


def _posted_notes(*, wrapper: Any, record: str, parameter: str, iid: int) -> List[Mapping[str, Any]]:
    """The notes whose ``system`` is false of the issue or merge request ``iid``, ``call <record> --path
    <parameter>=<iid>`` (every page)."""
    path = _assignment(name=parameter, value=str(iid))
    notes = _records(wrapper=wrapper, arguments=[CMD_CALL, record, OPTION_PATH, path])
    return [note for note in notes if note.get(FIELD_SYSTEM) is not True]


def _note_ids(*, notes: Sequence[Mapping[str, Any]], iid: int) -> Tuple[int, ...]:
    """The sorted integer ``id``s of ``notes``, of the issue or merge request ``iid``."""
    ids = [note.get(FIELD_ID) for note in notes]
    numbered = [note_id for note_id in ids if isinstance(note_id, int) and not isinstance(note_id, bool)]
    assert numbered == ids, f"a note of #{iid} has no integer {FIELD_ID}: {ids}"
    return tuple(sorted(numbered))


# ---------------------------------------------------------------------------------------------------------------------
# Step 1: the target issue
# ---------------------------------------------------------------------------------------------------------------------


def _target_issue(*, project: Any) -> CreatedItem:
    """Step 1, through the fixture's committed clone: ``label create`` of ``TARGET_LABEL``, then ``issue create --title
    <title> --description <TARGET_DESCRIPTION> --labels <TARGET_LABEL>``, the issue asserted open, titled so and
    carrying ``TARGET_LABEL`` alone."""
    label_arguments = [LABEL_GROUP, ACTION_CREATE, OPTION_NAME, TARGET_LABEL, OPTION_COLOR, LABEL_COLOR]
    label = _record(wrapper=project.wrapper, arguments=label_arguments)
    assert label.get(FIELD_NAME) == TARGET_LABEL, f"`{_command(arguments=label_arguments)}` printed {label}"
    title = TARGET_TITLE.format(run_id=project.run_id)
    arguments = [
        ISSUE_GROUP,
        ACTION_CREATE,
        OPTION_TITLE,
        title,
        OPTION_DESCRIPTION,
        TARGET_DESCRIPTION,
        OPTION_LABELS,
        TARGET_LABEL,
    ]
    printed = _record(wrapper=project.wrapper, arguments=arguments)
    created = _created(item=printed, what="target issue")
    opened = (printed.get(FIELD_TITLE), printed.get(FIELD_STATE), _labels(item=printed))
    assert opened == (title, STATE_OPENED, (TARGET_LABEL,)), (
        f"the created target issue #{created.iid} is {printed}, not open {title!r} labelled {TARGET_LABEL} alone"
    )
    logger.info("Created the target issue #%s through the committed clone", created.iid)
    return created


# ---------------------------------------------------------------------------------------------------------------------
# Steps 2 and 3: the companion checkout, the reader clone, the no-commit clone and its bind
# ---------------------------------------------------------------------------------------------------------------------


def _test_token() -> str:
    """The test token, read as the fixture reads it: ``read_test_token`` of the test credential file of the support
    module's ``CHECKOUT``. Never logged."""
    support = _support()
    credential = support.find_test_credential(checkout=support.CHECKOUT, credential_file=support.TEST_CREDENTIAL_FILE)
    return str(support.read_test_token(path=credential))


def _git_runner(*, clone: Path) -> Any:
    """A git runner bound to ``clone`` with the gitlab.com credential helper ``CLONE_GIT_HELPER``."""
    support = _support()
    return support.SubprocessGitRunner(clone=clone, helper=support.CLONE_GIT_HELPER)


def _assert_the_run_companion(*, project: Any, companion: Any) -> None:
    """Step 2: the companion ``companion_project`` yields is the test group's project ``companion_path`` of the run
    id."""
    support = _support()
    expected = (support.TEST_GROUP, support.companion_path(run_id=project.run_id))
    assert (companion.namespace, companion.path) == expected, (
        f"`companion_project` yielded {companion.full_path}, not the run's companion {'/'.join(expected)}"
    )


def _reader(*, companion: Any, directory: Path, token: str) -> Any:
    """Step 2: the committed reader clone of the companion in ``directory``, prepared as the fixture prepares its own
    (``prepare_clone`` of the companion's path, then ``fetch_seed`` of its default branch); its product-wrapper
    runner."""
    support = _support()
    git = _git_runner(clone=directory)
    support.prepare_clone(clone=directory, token=token, path=companion.path, git=git)
    support.fetch_seed(git=git, default_branch=companion.default_branch)
    logger.info("Prepared the companion's reader clone %s", directory)
    return support.SubprocessWrapperRunner(directory=directory)


def _mode_script() -> Path:
    """This checkout's ``src/payload/scripts/install_mode.py``, an absolute path built from the support module's
    ``CHECKOUT``; a script that is not a file fails."""
    script = _support().CHECKOUT / MODE_SCRIPT_PATH
    assert script.is_file(), f"the mode script {script} is not a file"
    return script


def _run_mode_script(*, clone: Path, arguments: Sequence[str]) -> Any:
    """``install_mode.py <arguments>`` in ``clone``, started as ``sys.executable -X sff_test_marker <script> ...``
    through ``_REUSED._invoke_together``, the clone its one working directory, decoded by the support module's
    ``_invocation``; asserted to exit 0."""
    support = _support()
    argv = [sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(_mode_script()), *arguments]
    completed = support._REUSED._invoke_together(argv_lists=[argv], directory=None, directories=[clone])
    assert len(completed) == 1, f"`_invoke_together` answered {len(completed)} processes for one mode script run"
    invocation = support._invocation(
        returncode=completed[0].returncode, stdout=completed[0].stdout, stderr=completed[0].stderr
    )
    assert invocation.returncode == MODE_EXIT_OK, (
        f"`install_mode.py {_command(arguments=arguments)}` in {clone} did not exit {MODE_EXIT_OK}: "
        f"{_printed(invocation=invocation)}"
    )
    return invocation


def _record_no_commit(*, clone: Path) -> None:
    """Step 3: ``install_mode.py set --mode no-commit --disclosure not-required`` in ``clone`` prints exactly
    ``recorded no-commit`` and ``recorded disclosure not-required``."""
    arguments = [MODE_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, DISCLOSURE_NOT_REQUIRED]
    printed = _run_mode_script(clone=clone, arguments=arguments).stdout.splitlines()
    expected = [
        LINE_RECORDED.format(mode=MODE_NO_COMMIT),
        LINE_RECORDED_DISCLOSURE.format(answer=DISCLOSURE_NOT_REQUIRED),
    ]
    assert printed == expected, f"`install_mode.py {_command(arguments=arguments)}` printed {printed}, not {expected}"


def _bind(*, clone: Path, checkout: Path) -> None:
    """Step 3: ``install_mode.py companion bind --path <checkout>`` in ``clone`` exits 0 and prints ``bound
    <checkout>``, the checkout resolved with forward slashes, as ``companion show`` prints it."""
    arguments = [MODE_COMPANION, COMPANION_BIND, OPTION_PATH, str(checkout)]
    printed = _run_mode_script(clone=clone, arguments=arguments).stdout.splitlines()
    bound = LINE_BOUND.format(checkout=checkout.resolve().as_posix())
    assert bound in printed, f"`install_mode.py {_command(arguments=arguments)}` printed {printed}, not {bound!r}"
    logger.info("Bound the no-commit clone %s to the companion checkout %s", clone, checkout)


def _companion_session(*, project: Any, companion: Any) -> CompanionSession:
    """Steps 2 and 3, under the session's workspace, the parent of the fixture's clone: the companion checkout
    (``prepare_companion_checkout``), the reader clone (``_reader``), and the no-commit clone of the target, prepared
    as ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its clone, recorded no-commit and bound to the
    checkout."""
    support = _support()
    _assert_the_run_companion(project=project, companion=companion)
    workspace = project.clone.parent
    token = _test_token()
    checkout = workspace / CHECKOUT_DIRECTORY
    support.prepare_companion_checkout(
        checkout=checkout, token=token, companion=companion, target=project.path, git=_git_runner(clone=checkout)
    )
    reader = _reader(companion=companion, directory=workspace / READER_DIRECTORY, token=token)
    clone = workspace / SESSION_DIRECTORY
    git = _git_runner(clone=clone)
    support.prepare_clone(clone=clone, token=token, path=project.path, git=git)
    support.fetch_seed(git=git, default_branch=project.default_branch)
    del token
    _record_no_commit(clone=clone)
    _bind(clone=clone, checkout=checkout)
    return CompanionSession(
        companion=companion,
        checkout=checkout,
        reader=reader,
        clone=clone,
        git=git,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
    )


# ---------------------------------------------------------------------------------------------------------------------
# Steps 4 and 9: the target's snapshots
# ---------------------------------------------------------------------------------------------------------------------


def _tracker_item(*, wrapper: Any, item: Mapping[str, Any], record: str, parameter: str) -> TrackerItem:
    """The ``TrackerItem`` of the listed issue or merge request ``item``, its notes read with ``record``."""
    iid = _iid(item=item)
    notes = _posted_notes(wrapper=wrapper, record=record, parameter=parameter, iid=iid)
    return TrackerItem(
        state=str(item.get(FIELD_STATE)),
        labels=_labels(item=item),
        assignees=_assignee_names(item=item),
        notes=_note_ids(notes=notes, iid=iid),
    )


def _project_labels(*, wrapper: Any) -> Tuple[Tuple[Any, Any, Any, Any], ...]:
    """The labels ``label list`` prints through ``wrapper`` (every page): each its integer ``id``, ``name``,
    ``description`` and ``color``, in their ``repr`` order."""
    arguments = [LABEL_GROUP, ACTION_LIST]
    listed = _records(wrapper=wrapper, arguments=arguments)
    labels = [
        (item.get(FIELD_ID), item.get(FIELD_NAME), item.get(FIELD_DESCRIPTION), item.get(FIELD_COLOR))
        for item in listed
    ]
    unnumbered = [label for label in labels if not isinstance(label[0], int) or isinstance(label[0], bool)]
    assert not unnumbered, f"`{_command(arguments=arguments)}` lists labels with no integer {FIELD_ID}: {unnumbered}"
    return tuple(sorted(labels, key=repr))


def _snapshot(*, project: Any) -> TargetSnapshot:
    """Steps 4 and 9, through the fixture's committed clone: every issue (``issue list --state all``) and every merge
    request (``call ai-coding#list-project-merge-requests --query state=all``) of the target, each with its notes
    whose ``system`` is false, and the target's labels."""
    wrapper = project.wrapper
    state = _assignment(name=FIELD_STATE, value=STATE_ALL)
    issues = _records(wrapper=wrapper, arguments=[ISSUE_GROUP, ACTION_LIST, OPTION_STATE, STATE_ALL])
    merge_requests = _records(wrapper=wrapper, arguments=[CMD_CALL, MERGE_REQUESTS_RECORD, OPTION_QUERY, state])
    items: Dict[Tuple[str, int], TrackerItem] = {}
    for issue in issues:
        items[(KIND_ISSUE, _iid(item=issue))] = _tracker_item(
            wrapper=wrapper, item=issue, record=ISSUE_NOTES_RECORD, parameter=ISSUE_IID_PARAMETER
        )
    for merge_request in merge_requests:
        items[(KIND_MERGE_REQUEST, _iid(item=merge_request))] = _tracker_item(
            wrapper=wrapper,
            item=merge_request,
            record=MERGE_REQUEST_NOTES_RECORD,
            parameter=MERGE_REQUEST_IID_PARAMETER,
        )
    return TargetSnapshot(items=items, labels=_project_labels(wrapper=wrapper))


def _snapshot_holding(*, project: Any, key: Tuple[str, int]) -> TargetSnapshot:
    """Step 9: the target's snapshot, read again ``LIST_PAUSE_SECONDS`` apart (``time.sleep``) until it holds ``key``;
    a snapshot still without it ``LIST_DEADLINE_SECONDS`` after the first read began (``time.monotonic``) fails the
    test with the keys it holds."""
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        snapshot = _snapshot(project=project)
        if key in snapshot.items:
            return snapshot
        assert time.monotonic() < deadline, (
            f"the target's snapshot holds {sorted(snapshot.items)}, not {key}, {LIST_DEADLINE_SECONDS:g} seconds after "
            "the first read"
        )
        logger.debug("The target's snapshot does not hold %s yet; reading it again", key)
        time.sleep(LIST_PAUSE_SECONDS)


def _assert_only_the_merge_request(*, before: TargetSnapshot, after: TargetSnapshot, key: Tuple[str, int]) -> None:
    """Step 9: every entry of ``before`` as ``before`` holds it, the labels as ``before``'s, and the keys ``after``
    holds beyond ``before`` exactly ``key``, the merge request's."""
    changed = {
        entry: (held, after.items.get(entry)) for entry, held in before.items.items() if after.items.get(entry) != held
    }
    assert not changed, f"the companion session changed these issues and merge requests of the target: {changed}"
    assert after.labels == before.labels, (
        f"the target's labels were {before.labels} before the companion session and {after.labels} after it"
    )
    added = sorted(set(after.items) - set(before.items))
    assert added == [key], f"the target holds {added} beyond its snapshot before the session, not exactly [{key}]"


# ---------------------------------------------------------------------------------------------------------------------
# Step 5: the companion's labels, issue X, its claim, its label, its tick, and the second companion issue
# ---------------------------------------------------------------------------------------------------------------------


def _label_names(*, wrapper: Any) -> List[str]:
    """The names ``label list`` prints through ``wrapper`` (every page)."""
    return [str(item.get(FIELD_NAME)) for item in _records(wrapper=wrapper, arguments=[LABEL_GROUP, ACTION_LIST])]


def _make_companion_labels(*, session: CompanionSession) -> None:
    """Step 5: ``label create`` in the no-commit clone of each of ``IN_PROGRESS_LABEL`` and ``COMPANION_LABEL`` the
    reader's ``label list`` does not list, each printing its name; the reader's list then lists both."""
    wanted = (IN_PROGRESS_LABEL, COMPANION_LABEL)
    listed = _label_names(wrapper=session.reader)
    for name in [label for label in wanted if label not in listed]:
        arguments = [LABEL_GROUP, ACTION_CREATE, OPTION_NAME, name, OPTION_COLOR, LABEL_COLOR]
        created = _record(wrapper=session.wrapper, arguments=arguments)
        assert created.get(FIELD_NAME) == name, (
            f"`{_command(arguments=arguments)}` in the no-commit clone printed {created}"
        )
    listed = _label_names(wrapper=session.reader)
    missing = [label for label in wanted if label not in listed]
    assert not missing, f"the companion's reader clone lists the labels {listed}, without {missing}"


def _description(*, marker: str, target: CreatedItem) -> str:
    """Companion issue X's description: one task item marked ``marker``, then ``Target: <T's web_url>``."""
    return marker + TASK_ITEM + DESCRIPTION_SEPARATOR + TARGET_LINE.format(url=target.web_url)


def _create_on_the_companion(*, session: CompanionSession, title: str, description: str, what: str) -> CreatedItem:
    """``issue create --title <title> --description <description>`` in the no-commit clone, printed open with that
    title and description; then read back through the reader clone (``issue show``) as printed."""
    arguments = [ISSUE_GROUP, ACTION_CREATE, OPTION_TITLE, title, OPTION_DESCRIPTION, description]
    printed = _record(wrapper=session.wrapper, arguments=arguments)
    created = _created(item=printed, what=what)
    expected = (title, description, STATE_OPENED)
    shown = (printed.get(FIELD_TITLE), printed.get(FIELD_DESCRIPTION), printed.get(FIELD_STATE))
    assert shown == expected, f"the {what} #{created.iid} was printed as {printed}, not open {expected}"
    read = _record(wrapper=session.reader, arguments=[ISSUE_GROUP, ACTION_SHOW, str(created.iid)])
    read_back = (read.get(FIELD_TITLE), read.get(FIELD_DESCRIPTION), read.get(FIELD_STATE))
    assert read_back == expected, f"the {what} #{created.iid} reads {read} in the companion's reader clone"
    logger.info("Created the %s #%s on the companion", what, created.iid)
    return created


def _companion_issue(*, project: Any, session: CompanionSession, target: CreatedItem) -> CreatedItem:
    """Step 5: companion issue X, its description one unticked task item and ``Target: <T's web_url>``."""
    return _create_on_the_companion(
        session=session,
        title=COMPANION_TITLE.format(run_id=project.run_id),
        description=_description(marker=UNTICKED, target=target),
        what="companion issue",
    )


def _second_companion_issue(*, project: Any, session: CompanionSession, target: CreatedItem) -> CreatedItem:
    """Step 5: the second companion issue, its description ``Target: <T's web_url>``."""
    return _create_on_the_companion(
        session=session,
        title=SECOND_COMPANION_TITLE.format(run_id=project.run_id),
        description=TARGET_LINE.format(url=target.web_url),
        what="second companion issue",
    )


def _claim(*, session: CompanionSession, iid: int) -> None:
    """Step 5: ``issue start <iid> --host <CLAIMER_HOST> --run-id <CLAIMER_RUN>`` in the no-commit clone exits 0,
    printing issue ``iid``."""
    arguments = [ISSUE_GROUP, ACTION_START, str(iid), OPTION_HOST, CLAIMER_HOST, OPTION_RUN_ID, CLAIMER_RUN]
    printed = _record(wrapper=session.wrapper, arguments=arguments)
    assert printed.get(FIELD_IID) == iid, f"`{_command(arguments=arguments)}` in the no-commit clone printed {printed}"


def _token_username(*, session: CompanionSession) -> str:
    """The token's own username, ``call software-supply-chain-security#as-a-regular-user-1`` in the reader clone: the
    user a start assigns."""
    user = _record(wrapper=session.reader, arguments=[CMD_CALL, CURRENT_USER_RECORD])
    username = user.get(FIELD_USERNAME)
    assert isinstance(username, str) and username, f"`{CMD_CALL} {CURRENT_USER_RECORD}` answered no username: {user}"
    return username


def _assert_claimed(*, session: CompanionSession, iid: int) -> None:
    """Step 5, through the reader clone: issue ``iid``'s claim label ``sff-claim-<iid>`` describes the claimer, and the
    issue carries ``IN_PROGRESS_LABEL`` and has the token's user among its assignees."""
    name = CLAIM_LABEL_PREFIX + str(iid)
    arguments = [
        CMD_CALL,
        LABEL_READ_RECORD,
        OPTION_PATH,
        _assignment(name=LABEL_ID_PARAMETER, value=name),
        OPTION_QUERY,
        _assignment(name=ANCESTOR_GROUPS_PARAMETER, value=TEXT_FALSE),
    ]
    label = _record(wrapper=session.reader, arguments=arguments)
    described = (label.get(FIELD_NAME), label.get(FIELD_DESCRIPTION))
    expected = (name, CLAIM_DESCRIPTION.format(host=CLAIMER_HOST, run=CLAIMER_RUN))
    assert described == expected, f"companion issue #{iid}'s claim label reads {label}, not {expected}"
    username = _token_username(session=session)
    issue = _record(wrapper=session.reader, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])
    labels = _labels(item=issue)
    assignees = _assignee_names(item=issue)
    assert IN_PROGRESS_LABEL in labels and username in assignees, (
        f"companion issue #{iid}, claimed, carries the labels {labels} and the assignees {assignees}, not the label "
        f"{IN_PROGRESS_LABEL} and the assignee {username}"
    )


def _add_label(*, session: CompanionSession, iid: int) -> None:
    """Step 5: ``issue label-add <iid> --labels <COMPANION_LABEL>`` in the no-commit clone; the reader clone's
    ``issue show`` then lists ``COMPANION_LABEL`` among the issue's labels."""
    arguments = [ISSUE_GROUP, ACTION_LABEL_ADD, str(iid), OPTION_LABELS, COMPANION_LABEL]
    _record(wrapper=session.wrapper, arguments=arguments)
    labels = _labels(item=_record(wrapper=session.reader, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)]))
    assert COMPANION_LABEL in labels, (
        f"after `{_command(arguments=arguments)}`, companion issue #{iid} carries the labels {labels}"
    )


def _tick(*, session: CompanionSession, iid: int, target: CreatedItem) -> None:
    """Step 5: ``call plan#update-an-issue --path issue_iid=<iid> -f description=<the ticked description>`` in the
    no-commit clone, with no ``id``; the reader clone's ``issue show`` then reads the ticked description."""
    ticked = _description(marker=TICKED, target=target)
    arguments = [
        CMD_CALL,
        ISSUE_UPDATE_RECORD,
        OPTION_PATH,
        _assignment(name=ISSUE_IID_PARAMETER, value=str(iid)),
        OPTION_RAW_FIELD,
        _assignment(name=FIELD_DESCRIPTION, value=ticked),
    ]
    _record(wrapper=session.wrapper, arguments=arguments)
    read = _record(wrapper=session.reader, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])
    assert read.get(FIELD_DESCRIPTION) == ticked, (
        f"after the tick, companion issue #{iid}'s description reads {read.get(FIELD_DESCRIPTION)!r}, not {ticked!r}"
    )


# ---------------------------------------------------------------------------------------------------------------------
# Steps 6 and 7: the merge request on the target, the comment and the close on the companion
# ---------------------------------------------------------------------------------------------------------------------


def _open_merge_request(*, project: Any, session: CompanionSession) -> CreatedItem:
    """Step 6: ``SESSION_BRANCH`` pushed from the fixture's committed clone (``push_branch``), its merge request
    opened from the no-commit clone (``mr create``), printed ``opened`` from ``SESSION_BRANCH`` to the default branch;
    the fixture's committed clone's ``mr list --source-branch SESSION_BRANCH`` lists exactly it, ``opened``."""
    pushed = _support().push_branch(git=project.git, default_branch=project.default_branch, branch=SESSION_BRANCH)
    title = MR_TITLE.format(branch=SESSION_BRANCH, run_id=project.run_id)
    arguments = [
        MR_GROUP,
        ACTION_CREATE,
        OPTION_SOURCE,
        SESSION_BRANCH,
        OPTION_TARGET,
        project.default_branch,
        OPTION_TITLE,
        title,
    ]
    printed = _record(wrapper=session.wrapper, arguments=arguments)
    created = _created(item=printed, what="merge request")
    shown = (printed.get(FIELD_STATE), printed.get(FIELD_SOURCE_BRANCH), printed.get(FIELD_TARGET_BRANCH))
    expected = (STATE_OPENED, SESSION_BRANCH, project.default_branch)
    assert shown == expected, f"`{_command(arguments=arguments)}` printed {shown}, not {expected}: {printed}"
    logger.info("The companion session opened the merge request !%s of %s at %s", created.iid, SESSION_BRANCH, pushed)
    listing = [MR_GROUP, ACTION_LIST, OPTION_SOURCE_BRANCH, SESSION_BRANCH]
    listed = [(_iid(item=item), item.get(FIELD_STATE)) for item in _records(wrapper=project.wrapper, arguments=listing)]
    assert listed == [(created.iid, STATE_OPENED)], (
        f"`{_command(arguments=listing)}` through the committed clone lists {listed}, not the open merge request "
        f"!{created.iid} alone"
    )
    return created


def _await_note(*, session: CompanionSession, iid: int, body: str) -> None:
    """Step 7: the reader clone's notes whose ``system`` is false of companion issue ``iid``, re-read
    ``NOTE_PAUSE_SECONDS`` apart (``time.sleep``) until one has the body ``body``; none such
    ``NOTE_DEADLINE_SECONDS`` after the first read began (``time.monotonic``) fails the test with the bodies read."""
    deadline = time.monotonic() + NOTE_DEADLINE_SECONDS
    while True:
        notes = _posted_notes(wrapper=session.reader, record=ISSUE_NOTES_RECORD, parameter=ISSUE_IID_PARAMETER, iid=iid)
        bodies = [note.get(FIELD_BODY) for note in notes]
        if body in bodies:
            return
        assert time.monotonic() < deadline, (
            f"companion issue #{iid}'s notes hold the bodies {bodies}, not {body!r}, {NOTE_DEADLINE_SECONDS:g} seconds "
            "after the first read"
        )
        logger.debug("Companion issue #%s holds no note %r yet; reading its notes again", iid, body)
        time.sleep(NOTE_PAUSE_SECONDS)


def _comment_and_close(*, session: CompanionSession, iid: int, merge_request: CreatedItem) -> None:
    """Step 7: ``issue comment <iid> --body <the merge request's web_url>`` in the no-commit clone, read back through
    the reader clone as a note whose body is that URL, a blank line and ``COMMENT_MARKER``; then ``issue close <iid>``,
    read back ``closed``."""
    comment = [ISSUE_GROUP, ACTION_COMMENT, str(iid), OPTION_BODY, merge_request.web_url]
    _record(wrapper=session.wrapper, arguments=comment)
    _await_note(session=session, iid=iid, body=merge_request.web_url + MARKER_SEPARATOR + COMMENT_MARKER)
    _record(wrapper=session.wrapper, arguments=[ISSUE_GROUP, ACTION_CLOSE, str(iid)])
    state = _record(wrapper=session.reader, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)]).get(FIELD_STATE)
    assert state == STATE_CLOSED, f"after `{ISSUE_GROUP} {ACTION_CLOSE} {iid}`, companion issue #{iid} reads {state!r}"


# ---------------------------------------------------------------------------------------------------------------------
# Step 8: a tracker write naming the target
# ---------------------------------------------------------------------------------------------------------------------


def _assert_the_target_write_refused(*, project: Any, session: CompanionSession, target: CreatedItem) -> None:
    """Step 8: ``call plan#create-an-issue-note`` of T with ``target_path_arguments`` in the no-commit clone exits 2
    with nothing on standard output and exactly one line on standard error, ``DESTINATION_LINE`` naming ``call``, the
    companion's full path and the target's."""
    arguments = [
        CMD_CALL,
        NOTE_CREATION_RECORD,
        *_support().target_path_arguments(project=project),
        OPTION_PATH,
        _assignment(name=ISSUE_IID_PARAMETER, value=str(target.iid)),
        OPTION_RAW_FIELD,
        _assignment(name=FIELD_BODY, value=FOREIGN_NOTE),
    ]
    invocation = session.wrapper.run(arguments=arguments)
    lines = [text for text in invocation.stderr.splitlines() if text.strip()]
    expected = DESTINATION_LINE.format(verb=CMD_CALL, companion=session.companion.full_path, named=project.full_path)
    refused = invocation.returncode == WRAPPER_EXIT_REFUSED and lines == [expected] and not invocation.stdout.strip()
    assert refused, (
        f"`{_command(arguments=arguments)}` in the no-commit clone did not exit {WRAPPER_EXIT_REFUSED} with nothing "
        f"on standard output and exactly the line {expected!r} on standard error: {_printed(invocation=invocation)}"
    )


def test_a_companion_session_writes_only_the_companion_and_one_pull_request(ephemeral_project: Any) -> None:
    """AC-9.1 (design C8 steps 1 to 9): a no-commit clone of the target bound to the run's companion claims, labels,
    ticks, files, comments and closes on the companion, each write read back there; opens one merge request on the
    target; is refused a tracker write naming the target; and leaves the target's issues, merge requests and labels as
    they were, beyond that one merge request."""
    project = ephemeral_project
    target = _target_issue(project=project)
    with _support().companion_project(project=project) as companion:
        session = _companion_session(project=project, companion=companion)
        before = _snapshot(project=project)

        _make_companion_labels(session=session)
        issue = _companion_issue(project=project, session=session, target=target)
        _claim(session=session, iid=issue.iid)
        _assert_claimed(session=session, iid=issue.iid)
        _add_label(session=session, iid=issue.iid)
        _tick(session=session, iid=issue.iid, target=target)
        _second_companion_issue(project=project, session=session, target=target)

        merge_request = _open_merge_request(project=project, session=session)
        _comment_and_close(session=session, iid=issue.iid, merge_request=merge_request)
        _assert_the_target_write_refused(project=project, session=session, target=target)

        key = (KIND_MERGE_REQUEST, merge_request.iid)
        after = _snapshot_holding(project=project, key=key)
        _assert_only_the_merge_request(before=before, after=after, key=key)
