"""F:framework-update: two machines' update steps against this run's project (issue #93, design.md "End-to-end
check"; AC-10.1, AC-10.2, AC-1.5, AC-2.1, AC-4.1, AC-4.2, AC-5.4).

The steps under test are this checkout's ``src/payload/scripts/framework_update_issue.py``, its absolute path built
from the support module's ``CHECKOUT``, started as ``sys.executable -X sff_test_marker <script> ...`` with a machine's
clone as the working directory, so the script starts the product GitLab wrapper beside it with the test marker and the
wrapper's guard serves only the run's ``bestehorn-sff-test/sff-test-<run id>``. Every start goes through
``_invoke_together`` of ``test/forge/ephemeral.py`` (the support module's ``_REUSED``), given one working directory per
process, which starts every process before it waits for any (DL-019); each answer is decoded as the support module's
``run_together`` decodes it (``_invocation``). What the tests read back goes through the fixture clone's wrapper
(``ephemeral_project.wrapper``) and git (``ephemeral_project.git``).

The module fixture ``update_world`` sets the module up once on the session project ``ephemeral_project``, under the
session's workspace (the fixture's ``tempfile.mkdtemp``, removed at the session's teardown), never under pytest's
``tmp_path``:

- the framework source, a bare repository holding the annotated release tags v2020.02.01 and v2020.03.01, each with
  its own message; its path is ``update.source_url``;
- machine A, a clone with its own git directory: ``git init``; the fixture clone's token file's bytes, never logged,
  as ``credentials/gitlab-pat.txt`` (the wrapper's) and ``.git/sff-forge-token`` (git's), ``credentials/`` kept out of
  every commit by ``.git/info/exclude``; in its local git configuration the two helper entries of the suite's D3
  (``CLONE_GIT_HELPER``): ``credential.helper`` empty, then the gitlab.com helper reading the clone's own token file,
  so no other configured helper is asked; ``origin`` the project, fetched, the default branch checked out at the
  remote's tip;
- on A, one commit of ``.claude/FRAMEWORK_COMMIT`` naming the older tag v2020.01.01 and of ``config/framework.json``
  with ``delivery.host`` ``gitlab``, ``delivery.trunk`` the default branch, ``update.mode`` ``auto`` and
  ``update.source_url``, plus ``gitlab.hostname`` and ``gitlab.project_id``: once ``config/framework.json`` exists the
  wrapper reads the ``gitlab.*`` keys there and no longer from a ``config/gitlab.json``; pushed from A;
- machine B, prepared as A after the push, so it is at A's commit; the fixture clone stays at the seed;
- each machine's result file, ``framework-update.json`` in its git directory, written as ``available v2020.03.01``
  with ``installed v2020.01.01``.

The tests run in file order (the suite refuses a distributed run), each on the state the one before left (DL-018):

- ``test_two_filers_leave_one_open_issue`` (AC-10.1, AC-1.5, AC-2.1): ``file`` in A and B together; both exit 0 naming
  the one open issue ``Framework update to v2020.03.01`` labelled ``framework-update`` (and not
  ``framework-update-awaiting-approval``: the mode is ``auto``); every other issue of that title the two created is
  closed and carries a note whose first line is ``Duplicate of #<the open one>``; both result files are
  ``in-progress`` naming the open issue; its description opens with the three provenance lines and holds both tags'
  messages, and under ``## Releases crossed``, before the first release, only the paragraph naming the target's
  contract line computed from git, ``Contract: unchanged since v2020.02.01``, in a code span (issue #173 design D10,
  AC-4.2).
- ``test_hold_stops_take`` (AC-4.1, AC-4.2): with an open issue labelled ``framework-update-hold`` (the function
  fixture ``hold_issue``, which closes it afterwards unless the test did, so no hold outlives the test in the shared
  project), ``take`` of the update issue in A exits 11 printing ``held v2020.03.01: hold`` and records ``held``
  ``hold``; ``issue claim-check`` of it still exits 3 and the branch ``framework-update-v2020.03.01`` is absent;
  ``hold-check`` exits 11 naming the hold issue; once it is closed, ``hold-check`` exits 0 printing ``no hold``.
- ``test_two_racing_claimers_one_holder`` (AC-10.1): both result files are first written ``available`` again, a
  record ``take`` neither reads nor writes unless it takes, so the winner's write shows as a change; then ``take <N>
  --run-id forge-run-a`` in A and ``--run-id forge-run-b`` in B together. Exactly one exits 0 printing ``taken #<N>:
  framework-update-v2020.03.01 at <the trunk's tip>``, the other exits 16 printing ``not taken #<N>: ...``; the branch
  is at the trunk's tip; the claim label ``sff-claim-<N>``, read with ``call plan#retrieve-a-project-label --query
  include_ancestor_groups=false``, describes the winner's run (``run=<run id>``); only the winner's result file
  changed, to ``in-progress`` with N and ``waiting_for_approval`` false.
- ``test_closed_issue_skips_tag`` (AC-5.4): the update issue closed with ``issue close``; A's result file written
  ``available`` again; ``file`` in A exits 11 printing ``held v2020.03.01: skipped``, records ``held`` ``skipped`` and
  leaves no open update issue of the tag.
- ``test_forge_facts`` (AC-10.2): a create push from A of the seed, a commit other than the branch's tip, onto the
  existing branch with the empty lease ``--force-with-lease=refs/heads/framework-update-v2020.03.01:`` exits non-zero
  with its porcelain line flagged ``!``, and the branch stays at the trunk's tip; an issue ``issue create`` printed is
  in the next ``issue list --state opened --labels framework-update`` (the list the steps read), and is closed again;
  ``label create`` of ``framework-update``, which ``label list`` lists, exits 0 printing that label.

What the steps print and record is this module's literals, never read from the code under test. Everything is created
inside the run's project, which the session's teardown deletes; no push carries a ``.gitlab-ci.yml``, so no pipeline
starts (``forge_subcommands.py`` ``test_no_pipeline_has_run``).

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

import json
import logging
import re
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (#10's DL-005).
SUPPORT_MODULE = "forge_gitlab_ephemeral"
ARGUMENT_SEPARATOR = " "
LINE_SEPARATOR = "\n"
TEXT_ENCODING = "utf-8"

# The steps under test (design.md D2), relative to the support module's ``CHECKOUT``, and how they are started: this
# interpreter with the test marker, which the script forwards to every wrapper it starts.
SCRIPT_PATH = Path("src") / "payload" / "scripts" / "framework_update_issue.py"
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
STEP_FILE = "file"
STEP_TAKE = "take"
STEP_HOLD_CHECK = "hold-check"
OPTION_RUN_ID = "--run-id"

# The labels, the update issue's title and branch, and the lines its body opens with (design.md D1, D5, D8).
LABEL_UPDATE = "framework-update"
LABEL_HOLD = "framework-update-hold"
LABEL_AWAITING_APPROVAL = "framework-update-awaiting-approval"
LABEL_UPDATE_COLOR = "#1d76db"
LABEL_UPDATE_DESCRIPTION = "The update issue of a framework release."
UPDATE_TITLE = "Framework update to {tag}"
BRANCH_NAME = "framework-update-{tag}"
HEADS_PREFIX = "refs/heads/"
UPDATE_MODE = "auto"
PROVENANCE_LINES = (
    "Origin: framework-release",
    "Subject: process",
    "Filing-rationale: HUMAN-REQUEST — update.mode " + UPDATE_MODE + " files one issue per framework release",
)
DUPLICATE_COMMENT = "Duplicate of #{number}"

# The steps' exit statuses and lines (design.md D2).
EXIT_DONE = 0
EXIT_HELD = 11
EXIT_NOT_TAKEN = 16
#: ``file``'s line for a recorded update issue: found, created, or reconciled after closing its own duplicate.
FILED_LINE = re.compile(pattern=r"in-progress (?P<tag>\S+): issue #(?P<number>[0-9]+) \((?:found|created|reconciled)\)")
HELD_LINE = "held {tag}: {reason}"
TAKEN_LINE = "taken #{number}: {branch} at {sha}"
NOT_TAKEN_START = "not taken #{number}: "
HOLD_CHECK_HELD_LINE = "held: issue #{number} carries " + LABEL_HOLD
NO_HOLD_LINE = "no hold"

# The two machines and the framework source, under the session's workspace (design.md "End-to-end check").
WORLD_DIRECTORY = "framework-update"
MACHINE_A = "machine-a"
MACHINE_B = "machine-b"
RUN_A = "forge-run-a"
RUN_B = "forge-run-b"
SOURCE_WORK_DIRECTORY = "framework-work"
SOURCE_BARE_DIRECTORY = "framework-source.git"
SOURCE_COMMIT_MESSAGE = "The forge suite's framework"

# The release tags: the trunk's installed tag, older than both release tags of the framework source, and the two
# release tags the update issue crosses, the newer the target; each tag's message names its tag.
INSTALLED_TAG = "v2020.01.01"
INSTALLED_DATE = "2020-01-01"
CROSSED_TAG = "v2020.02.01"
TARGET_TAG = "v2020.03.01"
RELEASE_TAGS = (CROSSED_TAG, TARGET_TAG)
RELEASE_MESSAGE = "The forge suite's framework release {tag}, whose notes the update issue carries."

# Issue #173 design D10: under ``## Releases crossed`` and before the first release's ``### `` heading, the description
# holds one paragraph naming the target's contract line, computed from git, in a code span. Both tags of
# ``RELEASE_TAGS`` are on the source's one commit, which holds no ``src/hooks/CONTRACT_VERSION``, so the target's line
# is ``unchanged`` since the release tag below it in the source, ``CROSSED_TAG``.
RELEASES_HEADING = "## Releases crossed"
RELEASE_HEADING_PREFIX = "### "
CONTRACT_LINE = "Contract: unchanged since v2020.02.01"
CONTRACT_PARAGRAPH = "The contract line of {tag}, computed from git: ` {line} `"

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
SETTINGS_COMMIT_MESSAGE = "Install the framework {tag} for the forge run {run_id}"

# A machine's credential files: the wrapper's token file, kept out of every commit, beside git's token file.
WRAPPER_TOKEN_FILE = Path("credentials") / "gitlab-pat.txt"
EXCLUDED_CREDENTIALS = WRAPPER_TOKEN_FILE.parent.as_posix() + "/"

# The check's result file in a machine's git directory and its records (design.md D3).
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
REASON_HOLD = "hold"
REASON_SKIPPED = "skipped"

# The product GitLab wrapper's subcommands and options the tests read back with (gitlab_api/commands/).
WRAPPER_EXIT_OK = 0
#: ``issue claim-check`` of an open issue that nothing claims.
CLAIM_CHECK_UNCLAIMED = 3
ISSUE_GROUP = "issue"
LABEL_GROUP = "label"
ACTION_LIST = "list"
ACTION_SHOW = "show"
ACTION_CREATE = "create"
ACTION_CLOSE = "close"
ACTION_CLAIM_CHECK = "claim-check"
CMD_CALL = "call"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
OPTION_TITLE = "--title"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_DESCRIPTION = "--description"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
STATE_OPENED = "opened"
STATE_CLOSED = "closed"
STATE_ALL = "all"
# The records read with ``call`` (``families/plan.py`` "Project labels API" and "Notes API: List all issue notes") and
# their parameters; ``include_ancestor_groups`` false, so a group label of the same title is not read.
LABEL_READ_RECORD = "plan#retrieve-a-project-label"
NOTES_RECORD = "plan#list-all-issue-notes"
LABEL_ID_PARAMETER = "label_id"
ISSUE_IID_PARAMETER = "issue_iid"
ANCESTOR_GROUPS_PARAMETER = "include_ancestor_groups"
TEXT_FALSE = "false"
PARAMETER_ASSIGNMENT = "="
#: The claim label of issue N, ``sff-claim-<N>``, whose description ``host=<host> run=<run>`` names its claimer.
CLAIM_LABEL_PREFIX = "sff-claim-"
CLAIM_RUN = re.compile(pattern=r"(?<!\S)run=(?P<run>\S+)")
# The fields of the printed records (docs.gitlab.com/api/issues/, /api/labels/, /api/notes/).
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_LABELS = "labels"
FIELD_DESCRIPTION = "description"
FIELD_BODY = "body"
FIELD_SYSTEM = "system"
FIELD_NAME = "name"
# The issues the tests create themselves: the hold and the listing probe, each titled for its run.
HOLD_TITLE = "Forge framework update hold {hex} of run {run_id}"
PROBE_TITLE = "Forge framework update listing probe {hex} of run {run_id}"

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
GIT_PORCELAIN_OPTION = "--porcelain"
GIT_LS_REMOTE = "ls-remote"
GIT_TAGS_OPTION = "--tags"
GIT_EXIT_CODE_OPTION = "--exit-code"
GIT_REMOTE = "remote"
GIT_REMOTE_ADD = "add"
GIT_FETCH = "fetch"
GIT_CHECKOUT = "checkout"
GIT_RESET_BRANCH_OPTION = "-B"
GIT_TRACK_OPTION = "--track"
GIT_REV_PARSE = "rev-parse"
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_CONFIG = "config"
GIT_LOCAL_OPTION = "--local"
GIT_ADD_VALUE_OPTION = "--add"
HEAD = "HEAD"
ORIGIN_REMOTE = "origin"
REMOTE_BRANCH_SEPARATOR = "/"
TAG_REFSPEC = "refs/tags/{tag}:refs/tags/{tag}"
TAG_REF = "refs/tags/{tag}"
LEASE_OPTION = "--force-with-lease={ref}:{expect}"
EMPTY_LEASE = ""
REFSPEC = "{source}:{destination}"
#: The field separator of ``ls-remote``'s and ``push --porcelain``'s lines, and the flag of a rejected ref
#: (git-scm.com/docs/git-push, OUTPUT).
FIELD_SEPARATOR = "\t"
REJECTED_FLAG = "!"
REF_SEPARATOR = ":"


@dataclass(frozen=True)
class Machine:
    """One machine of the check: its name, its clone (the project root its steps run in), the support module's git
    runner bound to the clone, its result file and its run id."""

    name: str
    clone: Path
    git: Any
    result: Path
    run_id: str


@dataclass(frozen=True)
class UpdateWorld:
    """What ``update_world`` set up: the two machines and the trunk's tip, the commit A pushed."""

    machine_a: Machine
    machine_b: Machine
    trunk_tip: str

    @property
    def machines(self) -> Tuple[Machine, Machine]:
        return (self.machine_a, self.machine_b)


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


def _iid(*, issue: Mapping[str, Any]) -> int:
    """The issue's integer ``iid``."""
    iid = issue.get(FIELD_IID)
    assert isinstance(iid, int) and not isinstance(iid, bool), f"an issue without an integer {FIELD_IID}: {issue}"
    return iid


def _labels(*, issue: Mapping[str, Any]) -> List[str]:
    """The issue's label names."""
    labels = issue.get(FIELD_LABELS)
    assert isinstance(labels, list), f"issue #{issue.get(FIELD_IID)} has no {FIELD_LABELS} list: {issue}"
    return [str(label) for label in labels]


def _update_issues(*, project: Any, state: str) -> List[Mapping[str, Any]]:
    """The issues of ``state`` labelled ``framework-update`` and titled ``Framework update to v2020.03.01``, as
    ``issue list --state <state> --labels framework-update`` prints them (every page)."""
    listed = _records(
        project=project, arguments=[ISSUE_GROUP, ACTION_LIST, OPTION_STATE, state, OPTION_LABELS, LABEL_UPDATE]
    )
    title = UPDATE_TITLE.format(tag=TARGET_TAG)
    return [issue for issue in listed if issue.get(FIELD_TITLE) == title]


def _the_open_update_issue(*, project: Any) -> int:
    """The ``iid`` of the one open update issue of the target tag, asserted to be the only one."""
    opened = _update_issues(project=project, state=STATE_OPENED)
    assert len(opened) == 1, (
        f"{len(opened)} open issues are titled {UPDATE_TITLE.format(tag=TARGET_TAG)!r} and labelled {LABEL_UPDATE}, "
        f"not one: {[_iid(issue=issue) for issue in opened]}"
    )
    return _iid(issue=opened[0])


def _create_issue(*, project: Any, title: str, label: str) -> int:
    """A fresh open issue ``title`` labelled ``label``, made with ``issue create``; its ``iid``."""
    created = _record(
        project=project, arguments=[ISSUE_GROUP, ACTION_CREATE, OPTION_TITLE, title, OPTION_LABELS, label]
    )
    iid = _iid(issue=created)
    opened = (created.get(FIELD_TITLE), created.get(FIELD_STATE), label in _labels(issue=created))
    assert opened == (title, STATE_OPENED, True), f"the created issue #{iid} is {created}, not open {title!r} {label}"
    return iid


def _close_issue(*, project: Any, iid: int) -> None:
    """``issue close <iid>``, asserted to print the issue closed."""
    closed = _record(project=project, arguments=[ISSUE_GROUP, ACTION_CLOSE, str(iid)])
    assert closed.get(FIELD_STATE) == STATE_CLOSED, f"`{ISSUE_GROUP} {ACTION_CLOSE} {iid}` printed {closed}"


def _note_first_lines(*, project: Any, iid: int) -> List[str]:
    """The first line of each note of issue ``iid`` that is no system note, ``call plan#list-all-issue-notes`` (every
    page)."""
    path = _assignment(name=ISSUE_IID_PARAMETER, value=str(iid))
    notes = _records(project=project, arguments=[CMD_CALL, NOTES_RECORD, OPTION_PATH, path])
    bodies = [note.get(FIELD_BODY) for note in notes if note.get(FIELD_SYSTEM) is not True]
    return [body.splitlines()[0] for body in bodies if isinstance(body, str) and body]


def _claim_description(*, project: Any, iid: int) -> str:
    """The description of issue ``iid``'s claim label ``sff-claim-<iid>``, read by its title as a project label."""
    arguments = [
        CMD_CALL,
        LABEL_READ_RECORD,
        OPTION_PATH,
        _assignment(name=LABEL_ID_PARAMETER, value=CLAIM_LABEL_PREFIX + str(iid)),
        OPTION_QUERY,
        _assignment(name=ANCESTOR_GROUPS_PARAMETER, value=TEXT_FALSE),
    ]
    label = _record(project=project, arguments=arguments)
    description = label.get(FIELD_DESCRIPTION)
    assert isinstance(description, str), f"issue #{iid}'s claim label has no description: {label}"
    return description


def _branch_ref() -> str:
    """The update branch of the target tag, ``refs/heads/framework-update-v2020.03.01``."""
    return HEADS_PREFIX + BRANCH_NAME.format(tag=TARGET_TAG)


def _branch_tip(*, project: Any) -> Optional[str]:
    """The update branch's tip on the project, ``git ls-remote --exit-code origin <ref>`` in the fixture clone,
    authenticated; ``None`` when it exits 2 (no such branch)."""
    ref = _branch_ref()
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


def _available() -> Dict[str, object]:
    """The check's record ``available v2020.03.01``, installed v2020.01.01."""
    return {FIELD_STATE: STATE_AVAILABLE, FIELD_TAG: TARGET_TAG, FIELD_INSTALLED: INSTALLED_TAG}


def _in_progress(*, number: int) -> Dict[str, object]:
    """The steps' record of the update issue ``number`` of the target tag in ``auto`` mode."""
    return {FIELD_STATE: STATE_IN_PROGRESS, FIELD_TAG: TARGET_TAG, FIELD_ISSUE: number, FIELD_WAITING: False}


def _held(*, reason: str) -> Dict[str, object]:
    """The steps' record ``held`` of the target tag for ``reason``."""
    return {FIELD_STATE: STATE_HELD, FIELD_TAG: TARGET_TAG, FIELD_REASON: reason}


def _make_available(*, machines: Sequence[Machine]) -> None:
    """Each machine's result file written as the check's ``available`` record."""
    for machine in machines:
        machine.result.write_bytes(data=_record_bytes(record=_available()))


def _result(*, machine: Machine) -> Any:
    """The JSON the machine's result file holds."""
    assert machine.result.is_file(), f"{machine.name} has no result file {machine.result}"
    return json.loads(s=machine.result.read_bytes().decode(encoding=TEXT_ENCODING))


def _step_argv(*, support: ModuleType, arguments: Sequence[str]) -> List[str]:
    """The argv a step is started with: this interpreter, the test marker, the script's absolute path, ``arguments``."""
    script = support.CHECKOUT / SCRIPT_PATH
    return [sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(script), *arguments]


def _run_steps(*, runs: Sequence[Tuple[Machine, Sequence[str]]]) -> List[Any]:
    """The ``Invocation`` of each step of ``runs``, in their order: each started in its machine's clone through
    ``_invoke_together``, every one started before the first is waited for (DL-019), and decoded as the support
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


def _outcomes(*, machines: Sequence[Machine], invocations: Sequence[Any]) -> str:
    """Every machine's ``_outcome``, one per line."""
    return LINE_SEPARATOR.join(
        _outcome(machine=machine, invocation=invocation) for machine, invocation in zip(machines, invocations)
    )


def _take_arguments(*, number: int, machine: Machine) -> List[str]:
    """``take <number> --run-id <the machine's run id>``."""
    return [STEP_TAKE, str(number), OPTION_RUN_ID, machine.run_id]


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


def _configure_helpers(*, support: ModuleType, git: Any, clone: Path) -> None:
    """The clone's local git configuration given the two entries of ``CLONE_GIT_HELPER(clone=<clone>)``, in their
    order: ``credential.helper`` empty, which empties the helper list read before it, then the gitlab.com helper
    reading the clone's own token file."""
    options = support.CLONE_GIT_HELPER(clone=clone)
    reused = support._REUSED
    pairs = list(zip(options[0::2], options[1::2]))
    assert pairs and all(option == reused.CONFIG_OPTION for option, _ in pairs), (
        f"CLONE_GIT_HELPER gave {len(options)} options, not pairs of {reused.CONFIG_OPTION} and an entry"
    )
    for _, entry in pairs:
        key, _, value = entry.partition(reused.CONFIG_ASSIGNMENT)
        _git(git=git, arguments=[GIT_CONFIG, GIT_LOCAL_OPTION, GIT_ADD_VALUE_OPTION, key, value])


def _prepare_machine(*, support: ModuleType, project: Any, base: Path, name: str, run_id: str, token: bytes) -> Machine:
    """Machine ``name`` under ``base``: a clone with its own git directory, its two credential files holding
    ``token``, ``credentials/`` excluded, the two helper entries in its local configuration, ``origin`` the project,
    fetched through that configuration, and the default branch checked out at the remote's tip."""
    clone = base / name
    clone.mkdir()
    git = support.SubprocessGitRunner(clone=clone, helper=support.CLONE_GIT_HELPER)
    _git(git=git, arguments=[GIT_INIT])
    support._write_owner_only(path=clone / support.CLONE_GIT_TOKEN_FILE, data=token)
    (clone / WRAPPER_TOKEN_FILE).parent.mkdir()
    support._write_owner_only(path=clone / WRAPPER_TOKEN_FILE, data=token)
    _exclude_credentials(support=support, clone=clone)
    _configure_helpers(support=support, git=git, clone=clone)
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
    return Machine(name=name, clone=clone, git=git, result=common / RESULT_FILENAME, run_id=run_id)


def _settings_bytes(*, support: ModuleType, project: Any, source_url: str) -> bytes:
    """The setup commit's ``config/framework.json``: the delivery, GitLab and update keys of the check."""
    document = {
        NAMESPACE_DELIVERY: {MEMBER_HOST: DELIVERY_HOST, MEMBER_TRUNK: project.default_branch},
        NAMESPACE_GITLAB: {MEMBER_HOSTNAME: support.GITLAB_HOSTNAME, MEMBER_PROJECT_ID: project.full_path},
        NAMESPACE_UPDATE: {MEMBER_MODE: UPDATE_MODE, MEMBER_SOURCE_URL: source_url},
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
def update_world(ephemeral_project: Any) -> UpdateWorld:
    """The module's setup (design.md "End-to-end check"), once, on the session project: no update issue and no update
    branch yet; the framework source; machine A and the setup commit pushed from it; machine B after the push, at
    that commit; both result files ``available``."""
    support = _support()
    project = ephemeral_project
    listed = _records(
        project=project, arguments=[ISSUE_GROUP, ACTION_LIST, OPTION_STATE, STATE_ALL, OPTION_LABELS, LABEL_UPDATE]
    )
    assert not listed, f"the project has issues labelled {LABEL_UPDATE} already: {[_iid(issue=i) for i in listed]}"
    assert _branch_tip(project=project) is None, f"the project has the branch {_branch_ref()} already"
    base = project.clone.parent / WORLD_DIRECTORY
    base.mkdir()
    source_url, framework_commit = _framework_source(support=support, base=base)
    token = (project.clone / support.CLONE_GIT_TOKEN_FILE).read_bytes()
    machine_a = _prepare_machine(support=support, project=project, base=base, name=MACHINE_A, run_id=RUN_A, token=token)
    tip = _push_setup_commit(
        support=support, project=project, machine=machine_a, source_url=source_url, framework_commit=framework_commit
    )
    machine_b = _prepare_machine(support=support, project=project, base=base, name=MACHINE_B, run_id=RUN_B, token=token)
    head_b = _git(git=machine_b.git, arguments=[GIT_REV_PARSE, HEAD])
    assert head_b == tip, f"{MACHINE_B} is at {head_b}, not at the setup commit {tip} {MACHINE_A} pushed"
    world = UpdateWorld(machine_a=machine_a, machine_b=machine_b, trunk_tip=tip)
    _make_available(machines=world.machines)
    logger.info("Machines %s and %s are at the trunk's tip %s", MACHINE_A, MACHINE_B, tip)
    return world


@pytest.fixture()
def hold_issue(ephemeral_project: Any) -> Iterator[int]:
    """An open issue labelled ``framework-update-hold`` for one test, closed after it unless the test closed it, so no
    hold outlives the test in the session's project."""
    project = ephemeral_project
    title = HOLD_TITLE.format(hex=uuid.uuid4().hex, run_id=project.run_id)
    iid = _create_issue(project=project, title=title, label=LABEL_HOLD)
    yield iid
    issue = _record(project=project, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])
    if issue.get(FIELD_STATE) != STATE_CLOSED:
        _close_issue(project=project, iid=iid)


# ---------------------------------------------------------------------------------------------------------------------
# The five steps, in file order (DL-018)
# ---------------------------------------------------------------------------------------------------------------------


def _assert_duplicates_closed(*, project: Any, survivor: int, machines: Sequence[Machine]) -> None:
    """Every closed update issue of the target tag, each one a filer created, is numbered above ``survivor`` and
    carries a note ``Duplicate of #<survivor>``; with the survivor, no more issues than filers."""
    duplicates = [_iid(issue=issue) for issue in _update_issues(project=project, state=STATE_CLOSED)]
    assert len(duplicates) + 1 <= len(machines), (
        f"{len(machines)} filers left the issue #{survivor} and the closed issues {duplicates}: more than one each"
    )
    comment = DUPLICATE_COMMENT.format(number=survivor)
    for duplicate in duplicates:
        assert duplicate > survivor, f"the closed issue #{duplicate} is numbered below the open #{survivor}"
        first_lines = _note_first_lines(project=project, iid=duplicate)
        assert comment in first_lines, f"the closed issue #{duplicate} has no note {comment!r}: {first_lines}"


def _before_first_release(*, description: str) -> List[str]:
    """The lines of ``description`` that are not blank, after its line ``## Releases crossed`` and before its first
    line opening with ``### ``; a description without that heading fails."""
    lines = description.splitlines()
    assert RELEASES_HEADING in lines, f"the update issue's description has no line {RELEASES_HEADING!r}:\n{description}"
    after = lines[lines.index(RELEASES_HEADING) + 1 :]
    releases = [index for index, line in enumerate(after) if line.startswith(RELEASE_HEADING_PREFIX)]
    end = releases[0] if releases else len(after)
    return [line for line in after[:end] if line.strip()]


def test_two_filers_leave_one_open_issue(ephemeral_project: Any, update_world: UpdateWorld) -> None:
    project = ephemeral_project
    machines = update_world.machines
    invocations = _run_steps(runs=[(machine, [STEP_FILE]) for machine in machines])
    outcomes = _outcomes(machines=machines, invocations=invocations)
    assert all(invocation.returncode == EXIT_DONE for invocation in invocations), (
        f"`{STEP_FILE}` did not exit {EXIT_DONE} on both machines:\n{outcomes}"
    )
    opened = _update_issues(project=project, state=STATE_OPENED)
    assert len(opened) == 1, f"{len(opened)} update issues are open, not one: {opened}\n{outcomes}"
    survivor = opened[0]
    number = _iid(issue=survivor)
    labels = _labels(issue=survivor)
    assert LABEL_UPDATE in labels and LABEL_AWAITING_APPROVAL not in labels, (
        f"the open update issue #{number} carries {labels}: {LABEL_UPDATE} and not {LABEL_AWAITING_APPROVAL} in "
        f"{UPDATE_MODE} mode"
    )
    for machine, invocation in zip(machines, invocations):
        line = FILED_LINE.fullmatch(string=invocation.stdout.strip())
        named = None if line is None else (line.group("tag"), int(line.group("number")))
        assert named == (TARGET_TAG, number), (
            f"{machine.name}'s `{STEP_FILE}` names {named}, not issue #{number} of {TARGET_TAG}:\n{outcomes}"
        )
        assert _result(machine=machine) == _in_progress(number=number), (
            f"{machine.name}'s result file holds {_result(machine=machine)}, not {_in_progress(number=number)}"
        )
    _assert_duplicates_closed(project=project, survivor=number, machines=machines)
    description = survivor.get(FIELD_DESCRIPTION)
    assert isinstance(description, str), f"the open update issue #{number} has no description: {survivor}"
    opening = tuple(description.splitlines()[: len(PROVENANCE_LINES)])
    assert opening == PROVENANCE_LINES, f"issue #{number}'s description opens {opening}, not {PROVENANCE_LINES}"
    missing = [tag for tag in RELEASE_TAGS if RELEASE_MESSAGE.format(tag=tag) not in description]
    assert not missing, f"issue #{number}'s description lacks the messages of {missing}:\n{description}"
    paragraph = CONTRACT_PARAGRAPH.format(tag=TARGET_TAG, line=CONTRACT_LINE)
    shown = _before_first_release(description=description)
    assert shown == [paragraph], (
        f"issue #{number}'s description holds {shown} under {RELEASES_HEADING!r} before its first release, not "
        f"[{paragraph!r}]:\n{description}"
    )


def test_hold_stops_take(ephemeral_project: Any, update_world: UpdateWorld, hold_issue: int) -> None:
    project = ephemeral_project
    taker = update_world.machine_a
    checker = update_world.machine_b
    number = _the_open_update_issue(project=project)
    taken = _run_step(machine=taker, arguments=_take_arguments(number=number, machine=taker))
    held = HELD_LINE.format(tag=TARGET_TAG, reason=REASON_HOLD)
    assert (taken.returncode, taken.stdout.strip()) == (EXIT_HELD, held), (
        f"`{STEP_TAKE} {number}` under the hold #{hold_issue} is not exit {EXIT_HELD} {held!r}: "
        f"{_outcome(machine=taker, invocation=taken)}"
    )
    assert _result(machine=taker) == _held(reason=REASON_HOLD), (
        f"{taker.name}'s result file holds {_result(machine=taker)}, not {_held(reason=REASON_HOLD)}"
    )
    _assert_exit(
        project=project, arguments=[ISSUE_GROUP, ACTION_CLAIM_CHECK, str(number)], expected=CLAIM_CHECK_UNCLAIMED
    )
    assert _branch_tip(project=project) is None, f"the held `{STEP_TAKE}` left the branch {_branch_ref()}"

    checked = _run_step(machine=checker, arguments=[STEP_HOLD_CHECK])
    named = HOLD_CHECK_HELD_LINE.format(number=hold_issue)
    assert (checked.returncode, checked.stdout.strip()) == (EXIT_HELD, named), (
        f"`{STEP_HOLD_CHECK}` under the hold #{hold_issue} is not exit {EXIT_HELD} {named!r}: "
        f"{_outcome(machine=checker, invocation=checked)}"
    )
    _close_issue(project=project, iid=hold_issue)
    released = _run_step(machine=checker, arguments=[STEP_HOLD_CHECK])
    assert (released.returncode, released.stdout.strip()) == (EXIT_DONE, NO_HOLD_LINE), (
        f"`{STEP_HOLD_CHECK}` after the hold #{hold_issue} was closed is not exit {EXIT_DONE} {NO_HOLD_LINE!r}: "
        f"{_outcome(machine=checker, invocation=released)}"
    )


def test_two_racing_claimers_one_holder(ephemeral_project: Any, update_world: UpdateWorld) -> None:
    project = ephemeral_project
    machines = update_world.machines
    number = _the_open_update_issue(project=project)
    _make_available(machines=machines)
    before = {machine.name: machine.result.read_bytes() for machine in machines}
    invocations = _run_steps(runs=[(machine, _take_arguments(number=number, machine=machine)) for machine in machines])
    outcomes = _outcomes(machines=machines, invocations=invocations)
    winners = [machine for machine, invocation in zip(machines, invocations) if invocation.returncode == EXIT_DONE]
    assert len(winners) == 1, f"{len(winners)} of the racing `{STEP_TAKE} {number}` exited {EXIT_DONE}:\n{outcomes}"
    winner = winners[0]
    branch = BRANCH_NAME.format(tag=TARGET_TAG)
    taken = TAKEN_LINE.format(number=number, branch=branch, sha=update_world.trunk_tip)
    refused = NOT_TAKEN_START.format(number=number)
    for machine, invocation in zip(machines, invocations):
        line = invocation.stdout.strip()
        if machine is winner:
            assert line == taken, f"the winner's line is not {taken!r}:\n{outcomes}"
            continue
        assert invocation.returncode == EXIT_NOT_TAKEN and line.startswith(refused), (
            f"the loser {machine.name} did not exit {EXIT_NOT_TAKEN} with a line starting {refused!r}:\n{outcomes}"
        )
        assert machine.result.read_bytes() == before[machine.name], (
            f"the loser {machine.name}'s result file changed to {_result(machine=machine)}"
        )
    tip = _branch_tip(project=project)
    assert tip == update_world.trunk_tip, f"{branch} is at {tip}, not at the trunk's tip {update_world.trunk_tip}"
    description = _claim_description(project=project, iid=number)
    runs = [match.group("run") for match in CLAIM_RUN.finditer(string=description)]
    assert runs == [winner.run_id], f"issue #{number}'s claim label reads {description!r}, not the run {winner.run_id}"
    assert _result(machine=winner) == _in_progress(number=number), (
        f"the winner {winner.name}'s result file holds {_result(machine=winner)}, not {_in_progress(number=number)}"
    )


def test_closed_issue_skips_tag(ephemeral_project: Any, update_world: UpdateWorld) -> None:
    project = ephemeral_project
    filer = update_world.machine_a
    number = _the_open_update_issue(project=project)
    _close_issue(project=project, iid=number)
    _make_available(machines=[filer])
    filed = _run_step(machine=filer, arguments=[STEP_FILE])
    skipped = HELD_LINE.format(tag=TARGET_TAG, reason=REASON_SKIPPED)
    assert (filed.returncode, filed.stdout.strip()) == (EXIT_HELD, skipped), (
        f"`{STEP_FILE}` after issue #{number} was closed is not exit {EXIT_HELD} {skipped!r}: "
        f"{_outcome(machine=filer, invocation=filed)}"
    )
    assert _result(machine=filer) == _held(reason=REASON_SKIPPED), (
        f"{filer.name}'s result file holds {_result(machine=filer)}, not {_held(reason=REASON_SKIPPED)}"
    )
    opened = [_iid(issue=issue) for issue in _update_issues(project=project, state=STATE_OPENED)]
    assert not opened, f"the skipping `{STEP_FILE}` left the open update issues {opened}"


def test_forge_facts(ephemeral_project: Any, update_world: UpdateWorld) -> None:
    project = ephemeral_project
    pusher = update_world.machine_a
    tip = update_world.trunk_tip
    ref = _branch_ref()
    assert _branch_tip(project=project) == tip, f"{ref} is not at the trunk's tip {tip}"
    other = project.seed_sha
    assert other != tip, f"the seed {other} is the branch's tip"
    lease = LEASE_OPTION.format(ref=ref, expect=EMPTY_LEASE)
    arguments = [GIT_PUSH, GIT_PORCELAIN_OPTION, lease, ORIGIN_REMOTE, REFSPEC.format(source=other, destination=ref)]
    pushed = pusher.git.run(arguments=arguments)
    lines = [line.split(sep=FIELD_SEPARATOR) for line in pushed.stdout.splitlines()]
    flags = [
        fields[0]
        for fields in lines
        if len(fields) >= 2 and fields[0] and (fields[1] == ref or fields[1].endswith(REF_SEPARATOR + ref))
    ]
    assert pushed.returncode != GIT_EXIT_OK and flags and flags[0].startswith(REJECTED_FLAG), (
        f"`git {_command(arguments=arguments)}` onto the existing {ref} exited {pushed.returncode} with the flags "
        f"{flags}, not non-zero with {REJECTED_FLAG!r}: {pushed.stdout!r} {pushed.stderr.strip()}"
    )
    assert _branch_tip(project=project) == tip, f"the refused push moved {ref} off the trunk's tip {tip}"

    title = PROBE_TITLE.format(hex=uuid.uuid4().hex, run_id=project.run_id)
    probe = _create_issue(project=project, title=title, label=LABEL_UPDATE)
    listed = _records(
        project=project, arguments=[ISSUE_GROUP, ACTION_LIST, OPTION_STATE, STATE_OPENED, OPTION_LABELS, LABEL_UPDATE]
    )
    _close_issue(project=project, iid=probe)
    numbers = [_iid(issue=issue) for issue in listed]
    assert probe in numbers, f"the issue #{probe} `{ISSUE_GROUP} {ACTION_CREATE}` printed is not listed: {numbers}"

    existing = _records(project=project, arguments=[LABEL_GROUP, ACTION_LIST])
    named = [label.get(FIELD_ID) for label in existing if label.get(FIELD_NAME) == LABEL_UPDATE]
    assert len(named) == 1, f"`{LABEL_GROUP} {ACTION_LIST}` lists {len(named)} labels {LABEL_UPDATE}, not one"
    created = _record(
        project=project,
        arguments=[
            LABEL_GROUP,
            ACTION_CREATE,
            OPTION_NAME,
            LABEL_UPDATE,
            OPTION_COLOR,
            LABEL_UPDATE_COLOR,
            OPTION_DESCRIPTION,
            LABEL_UPDATE_DESCRIPTION,
        ],
    )
    printed = (created.get(FIELD_NAME), created.get(FIELD_ID))
    assert printed == (LABEL_UPDATE, named[0]), (
        f"`{LABEL_GROUP} {ACTION_CREATE}` of the existing {LABEL_UPDATE} printed {printed}, not "
        f"{(LABEL_UPDATE, named[0])}"
    )
