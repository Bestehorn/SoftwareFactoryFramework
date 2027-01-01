"""F:claim-race: the GitLab wrapper's exclusive claims against this run's project (issue #101, design.md D9; AC-1.1 to
AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-4.1, P1, P2).

Every invocation goes through the product GitLab wrapper, which ``ephemeral_project.wrapper`` starts with the test
marker in the fixture clone, so every request takes the project of the clone's ``config/gitlab.json``, the run's
``bestehorn-sff-test/sff-test-<run id>``; no invocation names a project. Several claimers are started at once with the
runner's ``run_together``, which starts every process before it waits for any (D9 "Concurrency"). A claimer is
``--host forge-host-<i> --run-id forge-run-<i>``. The claim label of issue N, ``sff-claim-<N>``, is read with ``call
plan#retrieve-a-project-label --path label_id=sff-claim-<N> --query include_ancestor_groups=false`` (D1), exit 1 with
``answered 404`` meaning no claim. What a claim leaves is this module's literals, never read from the code under test
(tasks.md): the label's description ``host=<host> run=<run>`` (D2); the claim record comment ``Claimed for host
<host>, run <run>; claim label sff-claim-<N>.``, marked with a blank line and ``<!-- software-factory-framework -->``
(issue #97); and the wrapper's default in-progress label ``in-progress``, which the module fixture
``in_progress_label`` makes with ``label create`` unless ``label list`` lists it already.

- ``test_concurrent_claimers_leave_one_holder`` (AC-1.1 to AC-1.3, AC-2.1, P1): for each of several fresh issues,
  several claimers run ``issue start <N>`` together. Exactly one exits 0, printing the issue; every other exits 1 with
  a claim refusal, a standard error naming the winner's host, or naming the claim label on a line that is no
  transport answer (``answered <status>``). A claimer refused for another reason fails the test naming it, a rate
  limit the transport gave up on (``answered 429`` with no ``; retry`` after it) by name; a ``429`` the transport
  waited out and retried is no refusal reason. The claim label names the winner; the issue carries the in-progress
  label and the token's user (``call software-supply-chain-security#as-a-regular-user-1``); its notes (``call
  plan#list-all-issue-notes``), re-read until a claim record appears (bounded), hold exactly one, the winner's, marked.
- ``test_the_holder_reclaims_and_others_are_refused`` (AC-1.4, AC-2.1, AC-3.2, P2): the holder's re-run exits 0 and
  posts nothing; another claimer's ``issue start`` and plain ``issue release`` each exit 1 with a claim refusal; the
  claim label's ``id`` and description, the issue's labels and assignees, and its notes that are no system notes stay
  as the holder's start left them.
- ``test_retire_by_host`` (AC-3.1, AC-3.4, AC-3.5): ``issue release <N> --claim-host`` of another host exits 0 and
  changes nothing; of the holder's host exits 0, after which the claim label, the in-progress label and the user's
  assignment are gone; a new claimer's start then exits 0, and that claimer's plain release exits 0 and leaves the
  three gone again.
- ``test_claim_check_counts_the_claim_label`` (AC-4.1): ``issue claim-check`` of a fresh issue exits 3; a claim label
  made with ``call plan#create-a-project-label`` makes it exit 0 with ``claimed`` true; once ``issue release <N>
  --claim-host`` of the label's host retires it, it exits 3 again.
- ``test_team_claimers_race_on_the_claims_place`` (issue #191 AC-7.1, design C8): a team of two claimers races on the
  claims place of a no-commit clone. 1. A fresh issue N through the fixture's committed clone. 2. The support
  module's ``claims_project`` entered, the run's claims place ``bestehorn-sff-test/sff-test-<run id>-claims``; the
  team clone, a clone of the run's project in a directory of its own under the session's workspace, prepared as
  ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its clone, with its own product-wrapper runner; the
  product ``install_mode.py set --mode no-commit --disclosure not-required --claims <place>`` run there through
  ``_REUSED._invoke_together``, printing its three ``recorded`` lines. 3. Through the committed clone, issue N's
  state, labels, assignees and notes that are no system notes (as ``_claim_state`` reads them), the project's labels
  (``label list``, each its ``id``, ``name`` and ``description``) and its branch heads (an authenticated ``git
  ls-remote --heads origin``); the issue open, unlabelled, unassigned and without notes. 4. ``issue claim-check <N>``
  in the team clone exits 3, printing ``{iid, state, claims, claimed}`` with ``claimed`` false. 5. Claimers 1 and 2
  start N together in the team clone (``run_together``): exactly one exits 0, printing ``claimed`` true, and the other
  is refused by the claim as the race above judges a loser (``_refusal_problem``). 6. The claim check exits 0 with
  ``claimed`` true, and ``issue claims``, the list verb, re-read until it lists an entry for N (bounded as
  ``_await_claim_records``), lists exactly ``{iid, host, run}`` of the winner for N; step 3's reads are unchanged. 7.
  The winner's plain release exits 0 with ``claimed`` false, the other claimer's start then exits 0, its release exits
  0, and the list verb, re-read within the same bound until it lists no entry for N, lists none. 8. Step 3's reads
  again, equal to the first. The team clone's invocations, too, take the run's project from the clone's
  ``config/gitlab.json``; the claims place is named only in its mode record, and only the support module creates,
  reads by ``id`` or deletes it.

Every issue and note is created inside the run's project, and every label inside it but the team race's claim labels,
which live on the claims place that ``claims_project`` deletes; the session's teardown deletes the run's project and
removes the team clone with the workspace. Nothing here pushes, so no pipeline starts (``forge_subcommands.py``
``test_no_pipeline_has_run``). The token's scope ``api`` covers every invocation. The bounded re-read is
``time.monotonic`` deadline and a pause between reads, as the support module's ``wait_until_checked`` polls.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

import logging
import re
import sys
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

logger = logging.getLogger(__name__)

WRAPPER_EXIT_OK = 0
#: The product GitLab wrapper's exit on a ``GitLabClaimError`` or any other ``GitLabAPIError``, logged on standard
#: error; a transport failure's line there carries ``Transport._send``'s ``"{method} {url} answered {status}: ..."``.
WRAPPER_EXIT_REFUSED = 1
#: ``issue claim-check`` of an open issue that nothing claims (D5).
CLAIM_CHECK_UNCLAIMED = 3
ARGUMENT_SEPARATOR = " "
LINE_SEPARATOR = "\n"

# The product GitLab wrapper's subcommands and their options (src/payload/scripts/gitlab_api/commands/; D8).
LABEL_GROUP = "label"
ISSUE_GROUP = "issue"
ACTION_CREATE = "create"
ACTION_LIST = "list"
ACTION_SHOW = "show"
ACTION_START = "start"
ACTION_RELEASE = "release"
ACTION_CLAIM_CHECK = "claim-check"
CMD_CALL = "call"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_TITLE = "--title"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
OPTION_RAW_FIELD = "-f"
PARAMETER_ASSIGNMENT = "="

# The records read and sent with `call` (``families/plan.py`` "Project labels API" and "Notes API: List all issue
# notes", ``families/software_supply_chain_security.py`` "Users API: As a regular user" ``GET /user``) and their
# parameters: the label's ``:label_id`` (an id or a title) and the issue's ``:issue_iid`` are path parameters,
# ``include_ancestor_groups`` a query attribute, false so that a group label of the same title is not read (D1).
LABEL_READ_RECORD = "plan#retrieve-a-project-label"
LABEL_CREATE_RECORD = "plan#create-a-project-label"
NOTES_RECORD = "plan#list-all-issue-notes"
CURRENT_USER_RECORD = "software-supply-chain-security#as-a-regular-user-1"
LABEL_ID_PARAMETER = "label_id"
ISSUE_IID_PARAMETER = "issue_iid"
ANCESTOR_GROUPS_PARAMETER = "include_ancestor_groups"
TEXT_FALSE = "false"

# The fields of the printed records (docs.gitlab.com/api/labels/, /api/issues/, /api/notes/, /api/users/) and of
# ``issue claim-check``'s ``{iid, state, claimed}`` (D5).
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
FIELD_CLAIMED = "claimed"
STATE_OPENED = "opened"

# What a claim leaves, the test's own literals (tasks.md; D2): the in-progress label the clone's configuration leaves
# at the wrapper's default, the claim label's name and description, and the claim record comment, marked once
# (issue #97, design.md D1).
IN_PROGRESS_LABEL = "in-progress"
LABEL_COLOR = "#1F75CB"
CLAIM_LABEL_PREFIX = "sff-claim-"
CLAIM_DESCRIPTION = "host={host} run={run}"
CLAIM_RECORD = "Claimed for host {host}, run {run}; claim label {label}."
#: How every claim record starts, whoever posted it: a note starting so is counted as one.
CLAIM_RECORD_START = "Claimed for host "
COMMENT_MARKER = "<!-- software-factory-framework -->"
MARKER_SEPARATOR = "\n\n"

# D9's claimers and issues: claimer ``i`` is ``--host forge-host-<i> --run-id forge-run-<i>``, ``i`` from 1, each
# issue fresh and titled for its test, its run and a fresh ``uuid.uuid4().hex``.
HOST_FORMAT = "forge-host-{index}"
RUN_FORMAT = "forge-run-{index}"
FIRST_CLAIMER = 1
ISSUE_TITLE = "Forge claim {purpose} issue {hex} of run {run_id}"
RACE_PURPOSE = "race"
RECLAIM_PURPOSE = "reclaim"
RETIRE_PURPOSE = "retire"
CLAIM_CHECK_PURPOSE = "claim-check"
#: D9: several fresh issues, each started by several claimers together. A start sends at most nine requests (D3: the
#: issue, the user and the label read, the create, its re-read, the claim record, the ``PUT`` and the two re-reads) and
#: only the winner posts a note, within gitlab.com's 2,000 authenticated requests and 60 issue notes a minute
#: (docs/api-reference/gitlab/conventions.md "GitLab.com limits that matter for an automation client").
RACE_ISSUES = 3
RACE_CLAIMERS = 4

# How a standard error is judged (D9): a label read's 404 means no claim; a rate limit fails the race by name; a line
# holding a transport answer names the claim label only in its URL. A rate limit is a ``429`` the transport gave up
# on (``Transport._retry_rate_limit``'s ``"{method} {url} answered 429 on {n} attempts; the retries are spent"``),
# never one it waited out and retried (``Transport._wait``'s WARNING ``"... answered 429; retry {n} of {m} in {s}
# seconds"``), after which the request went on and the claim decided the exit.
NOT_FOUND_ANSWER = re.compile(pattern=r"\banswered 404\b")
RATE_LIMITED_ANSWER = re.compile(pattern=r"\banswered 429\b(?!; retry )")
TRANSPORT_ANSWER = re.compile(pattern=r"\banswered [0-9]{3}\b")
# An id of ``[A-Za-z0-9][A-Za-z0-9._-]*`` (D2) as a word of its own: not a part of a longer id; a full stop may end
# its sentence.
ID_MENTION_BEFORE = r"(?<![\w.-])"
ID_MENTION_AFTER = r"(?![\w-]|\.[\w-])"

# The bounded re-read of the notes until a claim record appears (D9): the pause between two reads and the deadline,
# measured with ``time.monotonic`` from before the first read.
CLAIM_RECORD_PAUSE_SECONDS = 2.0
CLAIM_RECORD_DEADLINE_SECONDS = 60.0

# Issue #191 design C8, the team race: the ``sys.modules`` key of the by-path load of ``ephemeral.py`` that
# ``conftest.py`` registers, the team clone's directory under the session's workspace beside the fixture's clone, the
# claimers racing, and the purpose of the race's issue.
SUPPORT_MODULE = "forge_gitlab_ephemeral"
TEAM_DIRECTORY = "team-clone"
TEAM_CLAIMERS = 2
TEAM_PURPOSE = "team"
# The mode script (issue #172 design C2, issue #191 design C1), relative to the support module's ``CHECKOUT``, started
# as ``forge_no_commit_session.py`` ``_set_mode`` starts it, its ``set`` and the lines it prints, in their order.
MODE_SCRIPT_PATH = Path("src") / "payload" / "scripts" / "install_mode.py"
INTERPRETER_OPTION = "-X"
TEST_MARKER = "sff_test_marker"
MODE_SET = "set"
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
OPTION_CLAIMS = "--claims"
MODE_NO_COMMIT = "no-commit"
DISCLOSURE_NOT_REQUIRED = "not-required"
MODE_EXIT_OK = 0
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
LINE_RECORDED_CLAIMS = "recorded claims {place}"
# The list verb, ``issue claims``, and the keys a team verb and the list verb print (issue #191 design C4): ``claims``
# the claims place, ``host`` and ``run`` a claim label's holder.
ACTION_CLAIMS = "claims"
FIELD_CLAIMS = "claims"
FIELD_HOST = "host"
FIELD_RUN = "run"
# C8 step 3: the branch heads of the run's project, read with an authenticated ``git ls-remote --heads origin`` in the
# fixture's clone.
GIT_EXIT_OK = 0
GIT_LS_REMOTE = "ls-remote"
GIT_HEADS_OPTION = "--heads"
ORIGIN_REMOTE = "origin"


@dataclass(frozen=True)
class Claimer:
    """Claimer ``index`` of D9: ``--host forge-host-<index> --run-id forge-run-<index>``."""

    index: int

    @property
    def host(self) -> str:
        return HOST_FORMAT.format(index=self.index)

    @property
    def run_id(self) -> str:
        return RUN_FORMAT.format(index=self.index)

    @property
    def description(self) -> str:
        """The claim label's description naming this claimer, ``host=<host> run=<run>`` (D2)."""
        return CLAIM_DESCRIPTION.format(host=self.host, run=self.run_id)

    def options(self) -> List[str]:
        """``--host <host> --run-id <run>``."""
        return [OPTION_HOST, self.host, OPTION_RUN_ID, self.run_id]

    def host_named_in(self, *, text: str) -> bool:
        """Whether ``text`` names this claimer's host as a word of its own."""
        mention = re.compile(pattern=ID_MENTION_BEFORE + re.escape(pattern=self.host) + ID_MENTION_AFTER)
        return mention.search(string=text) is not None


@dataclass(frozen=True)
class ClaimState:
    """What a claim of one issue consists of, as read back: the claim label's ``id`` and description (``None`` when
    there is none), the issue's labels and its assignees' usernames, each sorted, and the sorted ids of its notes that
    are no system notes."""

    label: Optional[Tuple[Any, Any]]
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    notes: Tuple[Any, ...]


@dataclass(frozen=True)
class TeamClone:
    """Issue #191 design C8 step 2: the team clone, a no-commit clone of the run's project whose mode record names the
    claims place: its directory, the git runner and the product-wrapper runner bound to it, and the claims place's
    full path."""

    clone: Path
    git: Any
    wrapper: Any
    place: str


@dataclass(frozen=True)
class TargetRead:
    """Issue #191 design C8 step 3, what a team's claims leave as it was on the run's project: issue N's state, its
    label names and its assignees' usernames, each sorted, and the sorted ids of its notes that are no system notes;
    the project's labels, each its ``id``, ``name`` and ``description``, in their ``repr`` order; and its branch heads,
    each a line of ``git ls-remote --heads origin``, sorted."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    notes: Tuple[Any, ...]
    project_labels: Tuple[Tuple[Any, Any, Any], ...]
    heads: Tuple[str, ...]


def _command(*, arguments: Sequence[str]) -> str:
    """``arguments`` as one command line, for a failure message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _assignment(*, name: str, value: str) -> str:
    """A ``call`` parameter's ``<name>=<value>``."""
    return name + PARAMETER_ASSIGNMENT + value


def _run(*, project: Any, arguments: Sequence[str]) -> Any:
    """The ``Invocation`` of the product GitLab wrapper run with ``arguments`` in the clone."""
    return project.wrapper.run(arguments=list(arguments))


def _assert_exit(*, project: Any, arguments: Sequence[str], expected: int) -> Any:
    """The ``Invocation`` of ``arguments``, asserted to have exited ``expected``."""
    invocation = _run(project=project, arguments=arguments)
    assert invocation.returncode == expected, (
        f"`{_command(arguments=arguments)}` exited {invocation.returncode}, not {expected}: {invocation.stderr.strip()}"
    )
    return invocation


def _answer(*, project: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product GitLab wrapper printed for ``arguments``, after asserting that it exited 0."""
    return _assert_exit(project=project, arguments=arguments, expected=WRAPPER_EXIT_OK).json()


def _record(*, project: Any, arguments: Sequence[str]) -> Mapping[str, Any]:
    """The one JSON object the product GitLab wrapper printed for ``arguments``."""
    answer = _answer(project=project, arguments=arguments)
    assert isinstance(answer, dict), f"`{_command(arguments=arguments)}` printed no JSON object: {answer!r}"
    return answer


def _records(*, project: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product GitLab wrapper printed for ``arguments``, every page of a paged record."""
    answer = _answer(project=project, arguments=arguments)
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


@pytest.fixture(scope="module")
def in_progress_label(ephemeral_project: Any) -> str:
    """The in-progress label a claim adds, the wrapper's default ``in-progress``, made in the run's project with
    ``label create`` unless ``label list`` lists it already, so every claim's ``add_labels`` names a label the project
    has, as a real backlog's does."""
    listed = _records(project=ephemeral_project, arguments=[LABEL_GROUP, ACTION_LIST])
    if IN_PROGRESS_LABEL not in [item.get(FIELD_NAME) for item in listed]:
        created = _record(
            project=ephemeral_project,
            arguments=[LABEL_GROUP, ACTION_CREATE, OPTION_NAME, IN_PROGRESS_LABEL, OPTION_COLOR, LABEL_COLOR],
        )
        assert created.get(FIELD_NAME) == IN_PROGRESS_LABEL, f"the created label is {created}"
    return IN_PROGRESS_LABEL


@pytest.fixture(scope="module")
def token_username(ephemeral_project: Any) -> str:
    """The token's own username, ``call software-supply-chain-security#as-a-regular-user-1`` (``GET /user``): the
    user every claimer's start assigns, since they all share the token."""
    user = _record(project=ephemeral_project, arguments=[CMD_CALL, CURRENT_USER_RECORD])
    username = user.get(FIELD_USERNAME)
    assert isinstance(username, str) and username, f"`{CMD_CALL} {CURRENT_USER_RECORD}` answered no username: {user}"
    return username


def _claim_label_name(*, iid: int) -> str:
    """The claim label of issue ``iid``, ``sff-claim-<iid>`` (D2)."""
    return CLAIM_LABEL_PREFIX + str(iid)


def _marked_record(*, iid: int, claimer: Claimer) -> str:
    """The body of ``claimer``'s claim record comment on issue ``iid``: the record, a blank line, the comment
    marker."""
    record = CLAIM_RECORD.format(host=claimer.host, run=claimer.run_id, label=_claim_label_name(iid=iid))
    return record + MARKER_SEPARATOR + COMMENT_MARKER


def _create_issue(*, project: Any, purpose: str) -> int:
    """A fresh open issue titled for ``purpose``, made with ``issue create``; its ``iid``."""
    title = ISSUE_TITLE.format(purpose=purpose, hex=uuid.uuid4().hex, run_id=project.run_id)
    created = _record(project=project, arguments=[ISSUE_GROUP, ACTION_CREATE, OPTION_TITLE, title])
    iid = created.get(FIELD_IID)
    assert isinstance(iid, int) and not isinstance(iid, bool), (
        f"the created issue has no integer {FIELD_IID}: {created}"
    )
    opened = (created.get(FIELD_TITLE), created.get(FIELD_STATE))
    assert opened == (title, STATE_OPENED), f"the created issue #{iid} is {created}"
    return iid


def _start_arguments(*, iid: int, claimer: Claimer) -> List[str]:
    """``issue start <iid> --host <host> --run-id <run>``."""
    return [ISSUE_GROUP, ACTION_START, str(iid), *claimer.options()]


def _release_arguments(*, iid: int, claimer: Claimer) -> List[str]:
    """The plain release ``issue release <iid> --host <host> --run-id <run>``."""
    return [ISSUE_GROUP, ACTION_RELEASE, str(iid), *claimer.options()]


def _retire_arguments(*, iid: int, host: str) -> List[str]:
    """The retire-by-host ``issue release <iid> --claim-host <host>``."""
    return [ISSUE_GROUP, ACTION_RELEASE, str(iid), OPTION_CLAIM_HOST, host]


def _claim_label(*, project: Any, iid: int) -> Optional[Mapping[str, Any]]:
    """Issue ``iid``'s claim label as ``call plan#retrieve-a-project-label`` answers it by its title, or ``None`` when
    the read exits 1 with ``answered 404``; any other answer fails the test."""
    arguments = [
        CMD_CALL,
        LABEL_READ_RECORD,
        OPTION_PATH,
        _assignment(name=LABEL_ID_PARAMETER, value=_claim_label_name(iid=iid)),
        OPTION_QUERY,
        _assignment(name=ANCESTOR_GROUPS_PARAMETER, value=TEXT_FALSE),
    ]
    invocation = _run(project=project, arguments=arguments)
    command = _command(arguments=arguments)
    if invocation.returncode == WRAPPER_EXIT_OK:
        answer = invocation.json()
        assert isinstance(answer, dict), f"`{command}` printed no JSON object: {answer!r}"
        return answer
    assert invocation.returncode == WRAPPER_EXIT_REFUSED and NOT_FOUND_ANSWER.search(string=invocation.stderr), (
        f"`{command}` exited {invocation.returncode}, neither {WRAPPER_EXIT_OK} nor {WRAPPER_EXIT_REFUSED} with "
        f"`answered 404`: {invocation.stderr.strip()}"
    )
    return None


def _issue(*, project: Any, iid: int) -> Mapping[str, Any]:
    """Issue ``iid`` as ``issue show`` prints it."""
    return _record(project=project, arguments=[ISSUE_GROUP, ACTION_SHOW, str(iid)])


def _labels(*, issue: Mapping[str, Any]) -> List[str]:
    """The issue's label names."""
    labels = issue.get(FIELD_LABELS)
    assert isinstance(labels, list), f"issue #{issue.get(FIELD_IID)} has no {FIELD_LABELS} list: {issue}"
    return [str(label) for label in labels]


def _assignee_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The usernames of the issue's assignees."""
    assignees = issue.get(FIELD_ASSIGNEES)
    assert isinstance(assignees, list) and all(isinstance(person, dict) for person in assignees), (
        f"issue #{issue.get(FIELD_IID)} has no {FIELD_ASSIGNEES} list of users: {issue}"
    )
    return [str(person.get(FIELD_USERNAME)) for person in assignees]


def _notes(*, project: Any, iid: int) -> List[Mapping[str, Any]]:
    """Every note of issue ``iid``, ``call plan#list-all-issue-notes`` (every page)."""
    path = _assignment(name=ISSUE_IID_PARAMETER, value=str(iid))
    return _records(project=project, arguments=[CMD_CALL, NOTES_RECORD, OPTION_PATH, path])


def _claim_records(*, notes: Sequence[Mapping[str, Any]]) -> List[str]:
    """The bodies of the claim records among ``notes``, sorted: every body starting ``Claimed for host ``."""
    bodies = [note.get(FIELD_BODY) for note in notes]
    return sorted(body for body in bodies if isinstance(body, str) and body.startswith(CLAIM_RECORD_START))


def _await_claim_records(*, project: Any, iid: int, count: int) -> List[str]:
    """D9's bounded re-read: issue ``iid``'s claim records once at least ``count`` of them are listed.

    The notes are read ``CLAIM_RECORD_PAUSE_SECONDS`` apart (``time.sleep``); fewer than ``count`` still listed
    ``CLAIM_RECORD_DEADLINE_SECONDS`` after the first read began (``time.monotonic``) fails the test with the bodies of
    the last read.
    """
    deadline = time.monotonic() + CLAIM_RECORD_DEADLINE_SECONDS
    while True:
        notes = _notes(project=project, iid=iid)
        records = _claim_records(notes=notes)
        if len(records) >= count:
            return records
        assert time.monotonic() < deadline, (
            f"issue #{iid} lists {len(records)} claim records, not {count}, {CLAIM_RECORD_DEADLINE_SECONDS:g} seconds "
            f"after the first read; its notes' bodies are {[note.get(FIELD_BODY) for note in notes]}"
        )
        logger.debug("Issue #%s lists %s claim records, not %s; reading its notes again", iid, len(records), count)
        time.sleep(CLAIM_RECORD_PAUSE_SECONDS)


def _claim_state(*, project: Any, iid: int) -> ClaimState:
    """Issue ``iid``'s ``ClaimState``, as its claim label, the issue and its notes read back."""
    label = _claim_label(project=project, iid=iid)
    issue = _issue(project=project, iid=iid)
    posted = [note.get(FIELD_ID) for note in _notes(project=project, iid=iid) if note.get(FIELD_SYSTEM) is not True]
    assert all(isinstance(note_id, int) and not isinstance(note_id, bool) for note_id in posted), (
        f"a note of issue #{iid} has no integer {FIELD_ID}: {posted}"
    )
    return ClaimState(
        label=None if label is None else (label.get(FIELD_ID), label.get(FIELD_DESCRIPTION)),
        labels=tuple(sorted(_labels(issue=issue))),
        assignees=tuple(sorted(_assignee_names(issue=issue))),
        notes=tuple(sorted(posted)),
    )


def _assert_unchanged(*, project: Any, iid: int, held: ClaimState, after: str) -> None:
    """Issue ``iid``'s claim reads back as ``held`` after ``after``."""
    state = _claim_state(project=project, iid=iid)
    assert state == held, f"after {after}, issue #{iid}'s claim reads {state}, not as before, {held}"


def _assert_started(*, project: Any, iid: int, claimer: Claimer) -> None:
    """``claimer``'s ``issue start <iid>`` exits 0, printing the issue."""
    printed = _record(project=project, arguments=_start_arguments(iid=iid, claimer=claimer))
    assert printed.get(FIELD_IID) == iid, f"the start of issue #{iid} by {claimer.description} printed {printed}"


def _assert_held(
    *,
    project: Any,
    iid: int,
    holder: Claimer,
    in_progress_label: str,
    username: str,
    earlier: Sequence[Claimer] = (),
) -> None:
    """Issue ``iid`` is held by ``holder``: its claim label is ``sff-claim-<iid>`` describing ``holder``, the issue
    carries ``in_progress_label`` and has ``username`` among its assignees, and its notes, re-read until one more claim
    record than ``earlier`` claimers posted is listed (``_await_claim_records``), hold exactly the marked claim records
    of ``earlier`` and of ``holder``."""
    name = _claim_label_name(iid=iid)
    label = _claim_label(project=project, iid=iid)
    assert label is not None, f"issue #{iid} has no claim label {name}, though {holder.description} holds it"
    described = (label.get(FIELD_NAME), label.get(FIELD_DESCRIPTION))
    assert described == (name, holder.description), (
        f"issue #{iid}'s claim label reads as {described}, not {(name, holder.description)}: {label}"
    )
    issue = _issue(project=project, iid=iid)
    labels = _labels(issue=issue)
    assignees = _assignee_names(issue=issue)
    assert in_progress_label in labels and username in assignees, (
        f"issue #{iid}, held by {holder.description}, carries the labels {labels} and the assignees {assignees}, not "
        f"the label {in_progress_label} and the assignee {username}"
    )
    claimers = [*earlier, holder]
    expected = sorted(_marked_record(iid=iid, claimer=claimer) for claimer in claimers)
    records = _await_claim_records(project=project, iid=iid, count=len(expected))
    assert records == expected, (
        f"issue #{iid}'s claim records are {records}, not exactly the marked records of "
        f"{[claimer.description for claimer in claimers]}, {expected}"
    )


def _assert_released(*, project: Any, iid: int, in_progress_label: str, username: str, after: str) -> None:
    """After ``after``, issue ``iid`` has no claim label, does not carry ``in_progress_label`` and has no assignee
    ``username``."""
    label = _claim_label(project=project, iid=iid)
    assert label is None, f"after {after}, issue #{iid}'s claim label {_claim_label_name(iid=iid)} is live: {label}"
    issue = _issue(project=project, iid=iid)
    labels = _labels(issue=issue)
    assignees = _assignee_names(issue=issue)
    assert in_progress_label not in labels and username not in assignees, (
        f"after {after}, issue #{iid} carries the labels {labels} and the assignees {assignees}; neither the label "
        f"{in_progress_label} nor the assignee {username} may remain"
    )


def _refusal_problem(*, invocation: Any, claimer: Claimer, holder: Claimer, iid: int, command: str) -> Optional[str]:
    """Why ``claimer``'s ``invocation`` of ``command`` is no claim refusal of issue ``iid``, held by ``holder``, or
    ``None`` when it is one (D9): exit 1, and a standard error that names ``holder``'s host, or names the claim label
    on a line holding no transport answer (where the label is only a part of a URL). A rate limit the transport gave
    up on, ``answered 429`` with no ``; retry`` after it, is named as such whatever else the standard error holds; a
    ``429`` it retried is not, since the request went on."""
    stderr = invocation.stderr.strip()
    who = claimer.description
    if invocation.returncode != WRAPPER_EXIT_REFUSED:
        return f"`{command}` of {who} exited {invocation.returncode}, not {WRAPPER_EXIT_REFUSED}: {stderr}"
    if RATE_LIMITED_ANSWER.search(string=stderr):
        return f"`{command}` of {who} was rate-limited (`answered 429`), not refused by the claim: {stderr}"
    if holder.host_named_in(text=stderr):
        return None
    label = _claim_label_name(iid=iid)
    mention = re.compile(pattern=ID_MENTION_BEFORE + re.escape(pattern=label) + ID_MENTION_AFTER)
    lines = stderr.splitlines()
    if any(mention.search(string=line) and not TRANSPORT_ANSWER.search(string=line) for line in lines):
        return None
    return (
        f"`{command}` of {who} exited {WRAPPER_EXIT_REFUSED} with an error naming neither the holder's host "
        f"{holder.host} nor the claim label {label} outside a transport answer, so it was refused for another reason: "
        f"{stderr}"
    )


def _outcomes(*, claimers: Sequence[Claimer], invocations: Sequence[Any]) -> str:
    """One line per claimer: its description, its exit code and its standard error."""
    return LINE_SEPARATOR.join(
        f"{claimer.description}: exit {invocation.returncode}: {invocation.stderr.strip()}"
        for claimer, invocation in zip(claimers, invocations)
    )


def _assert_claim_check(*, project: Any, iid: int, claimed: bool) -> None:
    """``issue claim-check <iid>`` of the open issue ``iid`` exits 0 and prints ``claimed`` true when ``claimed``,
    else exits 3 and prints it false (D5)."""
    arguments = [ISSUE_GROUP, ACTION_CLAIM_CHECK, str(iid)]
    expected = WRAPPER_EXIT_OK if claimed else CLAIM_CHECK_UNCLAIMED
    printed = _assert_exit(project=project, arguments=arguments, expected=expected).json()
    wanted = {FIELD_IID: iid, FIELD_STATE: STATE_OPENED, FIELD_CLAIMED: claimed}
    assert printed == wanted, f"`{_command(arguments=arguments)}` printed {printed!r}, not {wanted}"


def test_concurrent_claimers_leave_one_holder(
    ephemeral_project: Any, in_progress_label: str, token_username: str
) -> None:
    project = ephemeral_project
    claimers = [Claimer(index=index) for index in range(FIRST_CLAIMER, FIRST_CLAIMER + RACE_CLAIMERS)]
    for _ in range(RACE_ISSUES):
        iid = _create_issue(project=project, purpose=RACE_PURPOSE)
        argument_lists = [_start_arguments(iid=iid, claimer=claimer) for claimer in claimers]
        invocations = list(project.wrapper.run_together(argument_lists=argument_lists))
        assert len(invocations) == len(claimers), (
            f"`run_together` of {len(claimers)} starts of issue #{iid} answered {len(invocations)} invocations"
        )
        outcomes = _outcomes(claimers=claimers, invocations=invocations)
        started = list(zip(claimers, invocations, argument_lists))
        winners = [claimer for claimer, invocation, _ in started if invocation.returncode == WRAPPER_EXIT_OK]
        assert len(winners) == 1, (
            f"{len(winners)} of {len(claimers)} concurrent starts of issue #{iid} exited {WRAPPER_EXIT_OK}, not "
            f"exactly one:\n{outcomes}"
        )
        holder = winners[0]
        printed = invocations[claimers.index(holder)].json()
        assert isinstance(printed, dict) and printed.get(FIELD_IID) == iid, (
            f"the winning start of issue #{iid} by {holder.description} printed {printed!r}"
        )
        problems: List[str] = []
        for claimer, invocation, arguments in started:
            if claimer == holder:
                continue
            problem = _refusal_problem(
                invocation=invocation, claimer=claimer, holder=holder, iid=iid, command=_command(arguments=arguments)
            )
            if problem is not None:
                problems.append(problem)
        assert not problems, (
            f"a loser of the race for issue #{iid}, won by {holder.description}, was not refused by the claim:\n"
            + LINE_SEPARATOR.join(problems)
            + f"\nevery claimer:\n{outcomes}"
        )
        _assert_held(
            project=project, iid=iid, holder=holder, in_progress_label=in_progress_label, username=token_username
        )


def test_the_holder_reclaims_and_others_are_refused(
    ephemeral_project: Any, in_progress_label: str, token_username: str
) -> None:
    project = ephemeral_project
    holder = Claimer(index=FIRST_CLAIMER)
    other = Claimer(index=FIRST_CLAIMER + 1)
    iid = _create_issue(project=project, purpose=RECLAIM_PURPOSE)
    _assert_started(project=project, iid=iid, claimer=holder)
    _assert_held(project=project, iid=iid, holder=holder, in_progress_label=in_progress_label, username=token_username)
    held = _claim_state(project=project, iid=iid)

    _assert_started(project=project, iid=iid, claimer=holder)
    _assert_unchanged(project=project, iid=iid, held=held, after=f"the re-run of the holder {holder.description}")

    for arguments in (_start_arguments(iid=iid, claimer=other), _release_arguments(iid=iid, claimer=other)):
        command = _command(arguments=arguments)
        invocation = _run(project=project, arguments=arguments)
        problem = _refusal_problem(invocation=invocation, claimer=other, holder=holder, iid=iid, command=command)
        assert problem is None, problem
        _assert_unchanged(project=project, iid=iid, held=held, after=f"`{command}`")


def test_retire_by_host(ephemeral_project: Any, in_progress_label: str, token_username: str) -> None:
    project = ephemeral_project
    holder = Claimer(index=FIRST_CLAIMER)
    other = Claimer(index=FIRST_CLAIMER + 1)
    successor = Claimer(index=FIRST_CLAIMER + 2)
    iid = _create_issue(project=project, purpose=RETIRE_PURPOSE)
    _assert_started(project=project, iid=iid, claimer=holder)
    _assert_held(project=project, iid=iid, holder=holder, in_progress_label=in_progress_label, username=token_username)
    held = _claim_state(project=project, iid=iid)

    foreign = _retire_arguments(iid=iid, host=other.host)
    _assert_exit(project=project, arguments=foreign, expected=WRAPPER_EXIT_OK)
    _assert_unchanged(project=project, iid=iid, held=held, after=f"`{_command(arguments=foreign)}`")

    retire = _retire_arguments(iid=iid, host=holder.host)
    _assert_exit(project=project, arguments=retire, expected=WRAPPER_EXIT_OK)
    _assert_released(
        project=project,
        iid=iid,
        in_progress_label=in_progress_label,
        username=token_username,
        after=f"`{_command(arguments=retire)}`",
    )

    _assert_started(project=project, iid=iid, claimer=successor)
    _assert_held(
        project=project,
        iid=iid,
        holder=successor,
        in_progress_label=in_progress_label,
        username=token_username,
        earlier=[holder],
    )
    release = _release_arguments(iid=iid, claimer=successor)
    _assert_exit(project=project, arguments=release, expected=WRAPPER_EXIT_OK)
    _assert_released(
        project=project,
        iid=iid,
        in_progress_label=in_progress_label,
        username=token_username,
        after=f"`{_command(arguments=release)}`",
    )


def test_claim_check_counts_the_claim_label(ephemeral_project: Any) -> None:
    project = ephemeral_project
    owner = Claimer(index=FIRST_CLAIMER)
    iid = _create_issue(project=project, purpose=CLAIM_CHECK_PURPOSE)
    name = _claim_label_name(iid=iid)
    _assert_claim_check(project=project, iid=iid, claimed=False)

    created = _record(
        project=project,
        arguments=[
            CMD_CALL,
            LABEL_CREATE_RECORD,
            OPTION_RAW_FIELD,
            _assignment(name=FIELD_NAME, value=name),
            OPTION_RAW_FIELD,
            _assignment(name=FIELD_COLOR, value=LABEL_COLOR),
            OPTION_RAW_FIELD,
            _assignment(name=FIELD_DESCRIPTION, value=owner.description),
        ],
    )
    described = (created.get(FIELD_NAME), created.get(FIELD_DESCRIPTION))
    assert described == (name, owner.description), f"`{CMD_CALL} {LABEL_CREATE_RECORD}` answered {created}"
    _assert_claim_check(project=project, iid=iid, claimed=True)

    retire = _retire_arguments(iid=iid, host=owner.host)
    _assert_exit(project=project, arguments=retire, expected=WRAPPER_EXIT_OK)
    label = _claim_label(project=project, iid=iid)
    assert label is None, f"after `{_command(arguments=retire)}`, the claim label {name} is live: {label}"
    _assert_claim_check(project=project, iid=iid, claimed=False)


# ---------------------------------------------------------------------------------------------------------------------
# The team race on the claims place (issue #191 design C8)
# ---------------------------------------------------------------------------------------------------------------------


def _support() -> ModuleType:
    """The GitLab forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load; read
    inside the test body, so loading this module needs no support module."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _team_clone(*, project: Any, place: str) -> TeamClone:
    """C8 step 2: the clone ``<workspace>/team-clone``, the workspace the parent of the fixture's clone, prepared as
    ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its clone (``prepare_clone`` with the test token, then
    ``fetch_seed`` of the default branch), its git runner given ``CLONE_GIT_HELPER`` and its product-wrapper runner
    bound to it; ``place`` is the claims place its mode record is to name."""
    support = _support()
    clone = project.clone.parent / TEAM_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone, helper=support.CLONE_GIT_HELPER)
    credential = support.find_test_credential(checkout=support.CHECKOUT, credential_file=support.TEST_CREDENTIAL_FILE)
    support.prepare_clone(clone=clone, token=support.read_test_token(path=credential), path=project.path, git=git)
    support.fetch_seed(git=git, default_branch=project.default_branch)
    logger.info("Prepared the team clone %s", clone)
    return TeamClone(clone=clone, git=git, wrapper=support.SubprocessWrapperRunner(directory=clone), place=place)


def _mode_script() -> Path:
    """This checkout's ``src/payload/scripts/install_mode.py``, an absolute path built from the support module's
    ``CHECKOUT``; a script that is not a file fails."""
    script = _support().CHECKOUT / MODE_SCRIPT_PATH
    assert script.is_file(), f"the mode script {script} is not a file"
    return script


def _record_team(*, team: TeamClone) -> None:
    """C8 step 2: ``install_mode.py set --mode no-commit --disclosure not-required --claims <place>`` in the team
    clone, started as ``sys.executable -X sff_test_marker <script> ...`` through ``_REUSED._invoke_together``, the
    clone its one working directory, and decoded by the support module's ``_invocation``: it exits 0 printing exactly
    ``recorded no-commit``, ``recorded disclosure not-required`` and ``recorded claims <place>``."""
    support = _support()
    arguments = [
        MODE_SET,
        OPTION_MODE,
        MODE_NO_COMMIT,
        OPTION_DISCLOSURE,
        DISCLOSURE_NOT_REQUIRED,
        OPTION_CLAIMS,
        team.place,
    ]
    argv = [sys.executable, INTERPRETER_OPTION, TEST_MARKER, str(_mode_script()), *arguments]
    completed = support._REUSED._invoke_together(argv_lists=[argv], directory=None, directories=[team.clone])
    assert len(completed) == 1, f"`_invoke_together` answered {len(completed)} processes for one mode script run"
    invocation = support._invocation(
        returncode=completed[0].returncode, stdout=completed[0].stdout, stderr=completed[0].stderr
    )
    command = _command(arguments=arguments)
    assert invocation.returncode == MODE_EXIT_OK, (
        f"`install_mode.py {command}` in the team clone exited {invocation.returncode}, not {MODE_EXIT_OK}: "
        f"{invocation.stderr.strip()}"
    )
    expected = [
        LINE_RECORDED.format(mode=MODE_NO_COMMIT),
        LINE_RECORDED_DISCLOSURE.format(answer=DISCLOSURE_NOT_REQUIRED),
        LINE_RECORDED_CLAIMS.format(place=team.place),
    ]
    printed = invocation.stdout.splitlines()
    assert printed == expected, f"`install_mode.py {command}` printed {printed}, not {expected}"
    logger.info("The team clone records the claims place %s", team.place)


def _branch_heads(*, project: Any) -> Tuple[str, ...]:
    """The run's project's branch heads, the lines of an authenticated ``git ls-remote --heads origin`` in the
    fixture's clone, sorted; an exit other than 0 fails the test with git's standard error."""
    arguments = [GIT_LS_REMOTE, GIT_HEADS_OPTION, ORIGIN_REMOTE]
    invocation = project.git.run(arguments=arguments, authenticated=True)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` in the fixture's clone exited {invocation.returncode}, not "
        f"{GIT_EXIT_OK}: {invocation.stderr.strip()}"
    )
    return tuple(sorted(line.strip() for line in invocation.stdout.splitlines() if line.strip()))


def _project_labels(*, project: Any) -> Tuple[Tuple[Any, Any, Any], ...]:
    """The run's project's labels, ``label list`` (every page) in the fixture's clone: each its integer ``id``, its
    ``name`` and its ``description``, in their ``repr`` order."""
    arguments = [LABEL_GROUP, ACTION_LIST]
    listed = _records(project=project, arguments=arguments)
    labels = [(item.get(FIELD_ID), item.get(FIELD_NAME), item.get(FIELD_DESCRIPTION)) for item in listed]
    unnumbered = [label for label in labels if not isinstance(label[0], int) or isinstance(label[0], bool)]
    assert not unnumbered, f"`{_command(arguments=arguments)}` lists labels with no integer {FIELD_ID}: {unnumbered}"
    return tuple(sorted(labels, key=repr))


def _target_read(*, project: Any, iid: int) -> TargetRead:
    """C8 steps 3 and 8, through the fixture's committed clone: issue ``iid`` (``issue show``), its notes that are no
    system notes (``call plan#list-all-issue-notes``, every page), the project's labels and its branch heads."""
    issue = _issue(project=project, iid=iid)
    posted = [note.get(FIELD_ID) for note in _notes(project=project, iid=iid) if note.get(FIELD_SYSTEM) is not True]
    assert all(isinstance(note_id, int) and not isinstance(note_id, bool) for note_id in posted), (
        f"a note of issue #{iid} has no integer {FIELD_ID}: {posted}"
    )
    return TargetRead(
        state=str(issue.get(FIELD_STATE)),
        labels=tuple(sorted(_labels(issue=issue))),
        assignees=tuple(sorted(_assignee_names(issue=issue))),
        notes=tuple(sorted(posted)),
        project_labels=_project_labels(project=project),
        heads=_branch_heads(project=project),
    )


def _assert_target_unchanged(*, project: Any, iid: int, before: TargetRead, after: str) -> None:
    """After ``after``, the run's project reads as ``before`` (``_target_read``): the team's claims wrote nothing to
    it (AC-2.1, AC-2.3, AC-7.1)."""
    read = _target_read(project=project, iid=iid)
    assert read == before, f"after {after}, the run's project and its issue #{iid} read {read}, not as before, {before}"


def _team_output(*, team: TeamClone, iid: int, claimed: bool, state: bool) -> Dict[str, Any]:
    """What a team verb in ``team`` prints for issue ``iid`` (issue #191 design C4): ``{iid, state, claims, claimed}``
    for a start and a claim check (``state``, the issue open), ``{iid, claims, claimed}`` for a release."""
    printed: Dict[str, Any] = {FIELD_IID: iid}
    if state:
        printed[FIELD_STATE] = STATE_OPENED
    printed.update({FIELD_CLAIMS: team.place, FIELD_CLAIMED: claimed})
    return printed


def _assert_team_claim_check(*, team: TeamClone, iid: int, claimed: bool) -> None:
    """``issue claim-check <iid>`` of the open issue ``iid`` in the team clone exits 0 and prints ``claimed`` true when
    ``claimed``, else exits 3 and prints it false, the claims place named (AC-2.4)."""
    arguments = [ISSUE_GROUP, ACTION_CLAIM_CHECK, str(iid)]
    expected = WRAPPER_EXIT_OK if claimed else CLAIM_CHECK_UNCLAIMED
    printed = _assert_exit(project=team, arguments=arguments, expected=expected).json()
    wanted = _team_output(team=team, iid=iid, claimed=claimed, state=True)
    assert printed == wanted, f"`{_command(arguments=arguments)}` in the team clone printed {printed!r}, not {wanted}"


def _assert_team_started(*, team: TeamClone, iid: int, claimer: Claimer) -> None:
    """``claimer``'s ``issue start <iid>`` in the team clone exits 0, printing the claim on the claims place."""
    arguments = _start_arguments(iid=iid, claimer=claimer)
    printed = _record(project=team, arguments=arguments)
    wanted = _team_output(team=team, iid=iid, claimed=True, state=True)
    assert printed == wanted, f"`{_command(arguments=arguments)}` in the team clone printed {printed}, not {wanted}"


def _assert_team_released(*, team: TeamClone, iid: int, claimer: Claimer) -> None:
    """``claimer``'s plain ``issue release <iid>`` in the team clone exits 0, printing no claim left standing."""
    arguments = _release_arguments(iid=iid, claimer=claimer)
    printed = _record(project=team, arguments=arguments)
    wanted = _team_output(team=team, iid=iid, claimed=False, state=False)
    assert printed == wanted, f"`{_command(arguments=arguments)}` in the team clone printed {printed}, not {wanted}"


def _listed_claims(*, team: TeamClone, iid: int) -> List[Mapping[str, Any]]:
    """The entries for issue ``iid`` of the list verb, ``issue claims``, in the team clone (AC-3.1)."""
    listed = _records(project=team, arguments=[ISSUE_GROUP, ACTION_CLAIMS])
    return [entry for entry in listed if entry.get(FIELD_IID) == iid]


def _await_listed_claims(*, team: TeamClone, iid: int, listed: bool) -> List[Mapping[str, Any]]:
    """C8 steps 6 and 7, the bounded re-read of ``_await_claim_records``: issue ``iid``'s entries of the list verb in
    the team clone, once it lists one when ``listed``, or once it lists none otherwise.

    The list verb is read ``CLAIM_RECORD_PAUSE_SECONDS`` apart (``time.sleep``); a last read still otherwise
    ``CLAIM_RECORD_DEADLINE_SECONDS`` after the first read began (``time.monotonic``) fails the test with its entries.
    """
    wanted = "an entry" if listed else "no entry"
    deadline = time.monotonic() + CLAIM_RECORD_DEADLINE_SECONDS
    while True:
        entries = _listed_claims(team=team, iid=iid)
        if bool(entries) == listed:
            return entries
        assert time.monotonic() < deadline, (
            f"`{ISSUE_GROUP} {ACTION_CLAIMS}` in the team clone lists {entries} for issue #{iid}, not {wanted}, "
            f"{CLAIM_RECORD_DEADLINE_SECONDS:g} seconds after the first read"
        )
        logger.debug("`%s %s` lists %s for issue #%s; reading it again", ISSUE_GROUP, ACTION_CLAIMS, entries, iid)
        time.sleep(CLAIM_RECORD_PAUSE_SECONDS)


def _race_on_the_claims_place(*, team: TeamClone, iid: int, claimers: Sequence[Claimer]) -> Claimer:
    """C8 step 5: ``claimers`` start issue ``iid`` together in the team clone (``run_together``). Exactly one exits 0,
    printing the claim on the claims place; every other is refused by the claim (``_refusal_problem``: exit 1 naming
    the winner's host, or the claim label outside a transport answer). Answers the winner."""
    argument_lists = [_start_arguments(iid=iid, claimer=claimer) for claimer in claimers]
    invocations = list(team.wrapper.run_together(argument_lists=argument_lists))
    assert len(invocations) == len(claimers), (
        f"`run_together` of {len(claimers)} team starts of issue #{iid} answered {len(invocations)} invocations"
    )
    outcomes = _outcomes(claimers=claimers, invocations=invocations)
    started = list(zip(claimers, invocations, argument_lists))
    winners = [claimer for claimer, invocation, _ in started if invocation.returncode == WRAPPER_EXIT_OK]
    assert len(winners) == 1, (
        f"{len(winners)} of {len(claimers)} concurrent team starts of issue #{iid} exited {WRAPPER_EXIT_OK}, not "
        f"exactly one:\n{outcomes}"
    )
    holder = winners[0]
    printed = invocations[claimers.index(holder)].json()
    wanted = _team_output(team=team, iid=iid, claimed=True, state=True)
    assert printed == wanted, (
        f"the winning team start of issue #{iid} by {holder.description} printed {printed!r}, not {wanted}"
    )
    problems: List[str] = []
    for claimer, invocation, arguments in started:
        if claimer == holder:
            continue
        problem = _refusal_problem(
            invocation=invocation, claimer=claimer, holder=holder, iid=iid, command=_command(arguments=arguments)
        )
        if problem is not None:
            problems.append(problem)
    assert not problems, (
        f"a loser of the team race for issue #{iid}, won by {holder.description}, was not refused by the claim:\n"
        + LINE_SEPARATOR.join(problems)
        + f"\nevery claimer:\n{outcomes}"
    )
    return holder


def test_team_claimers_race_on_the_claims_place(ephemeral_project: Any) -> None:
    """Issue #191 AC-7.1 (design C8 steps 1 to 8): two claimers of a no-commit clone recorded with a claims place race
    for one open issue; exactly one holds it on the claims place, the list verb shows the holder, the other claims it
    once the holder releases, and the run's project, its issue, labels and branch heads, stay as they were."""
    project = ephemeral_project
    iid = _create_issue(project=project, purpose=TEAM_PURPOSE)
    with _support().claims_project(project=project) as place:
        team = _team_clone(project=project, place=place.full_path)
        _record_team(team=team)
        before = _target_read(project=project, iid=iid)
        created = (before.state, before.labels, before.assignees, before.notes)
        assert created == (STATE_OPENED, (), (), ()), (
            f"issue #{iid} reads {before}, not open, unlabelled, unassigned and without notes"
        )

        _assert_team_claim_check(team=team, iid=iid, claimed=False)
        claimers = [Claimer(index=index) for index in range(FIRST_CLAIMER, FIRST_CLAIMER + TEAM_CLAIMERS)]
        holder = _race_on_the_claims_place(team=team, iid=iid, claimers=claimers)
        successor = next(claimer for claimer in claimers if claimer != holder)

        _assert_team_claim_check(team=team, iid=iid, claimed=True)
        entries = _await_listed_claims(team=team, iid=iid, listed=True)
        held = [{FIELD_IID: iid, FIELD_HOST: holder.host, FIELD_RUN: holder.run_id}]
        assert entries == held, (
            f"`{ISSUE_GROUP} {ACTION_CLAIMS}` in the team clone lists {entries} for issue #{iid}, not exactly the "
            f"holder {holder.description}'s {held}"
        )
        _assert_target_unchanged(project=project, iid=iid, before=before, after=f"the claim of {holder.description}")

        _assert_team_released(team=team, iid=iid, claimer=holder)
        _assert_team_started(team=team, iid=iid, claimer=successor)
        _assert_team_released(team=team, iid=iid, claimer=successor)
        _await_listed_claims(team=team, iid=iid, listed=False)

        _assert_target_unchanged(
            project=project, iid=iid, before=before, after="the team's claims and releases on the claims place"
        )
