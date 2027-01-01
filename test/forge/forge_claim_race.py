"""F:claim_race (issue #101, design.md D9; AC-1.1 to AC-1.4, AC-2.1, AC-3.1, AC-3.2, AC-3.4, AC-3.5, AC-4.1, P1, P2;
issue #191 design C8, AC-7.1): the product wrapper's claim verbs, raced and released against this run's repository on
github.com, and, in a team, on the run's claims place.

Everything goes through the product wrapper, which ``ephemeral_repository.wrapper`` starts with the test marker in the
fixture clone, so every record targets the clone's ``origin``, the run's ``sff-test-<run id>`` repository, and no
invocation names a repository. Concurrent starts go through the same runner's ``run_together(argument_lists=...)``
(``test/forge/ephemeral.py``, D9 "Concurrency"), which starts every process before it waits for any and answers their
``Invocation``s in argument order. Every issue a test claims is a fresh one it creates (``create-issue``, sent by the
support module's ``create_issue``, issue #215 AC-7; the support module is ``sys.modules["forge_ephemeral"]``, which
``conftest.py`` registers when it loads ``ephemeral.py`` by path, read inside the test body, DL-005), and every claim
label, claim record comment and assignment lives in the run's repository, which the session's teardown deletes. The
team race's claim labels live on the claims place, which the support module creates and deletes: its clone's
``origin`` is the run's repository too, and the place is named only in that clone's mode record, so no invocation here
names a repository either.

The claimers are ``--host forge-host-<i> --run-id forge-run-<i>``. What a claim leaves behind is this module's own
literals (design D2), never read from the code under test: the repository label ``sff-claim-<N>`` of issue N, read
with ``call issues/get-label --path name=sff-claim-<N>`` (an exit 1 naming ``HTTP 404`` is no label), its description
``host=<host> run=<run>``; the issue's ``in-progress`` label and the token's login (``call users/get-authenticated``)
among its assignees (``get-issue``); and the claim record comment ``Claimed for host <host>, run <run>; claim label
sff-claim-<N>.``, which the wrapper stores marked (issue #97): a blank line and ``<!-- software-factory-framework -->``
after it (``get-issue-comments``).

A claim refusal is an exit 1 whose refusal, the first ``ERROR:`` line of standard error, is not the transport's
failure of a request (``GitHub API <method> <url> failed: ...``, a rate limit's included) and whose standard error
names the holder's host id or the claim label, each as a whole claimer id; a claimer refused for any other reason fails
the test naming the claimer and what it printed.

- ``test_concurrent_claimers_leave_one_holder``: for each of ``RACE_ISSUE_COUNT`` fresh issues, ``RACE_CLAIMER_COUNT``
  claimers run ``start-issue`` together: exactly one exits 0 with a claimed and verified verdict, every other exits 1
  with a claim refusal; the claim label names the winner, the issue carries ``in-progress`` and the login, and its
  comments, re-read every ``COMMENT_PAUSE_SECONDS`` until a claim record comment appears or ``COMMENT_DEADLINE_SECONDS``
  pass, hold exactly one, the winner's marked claim record (AC-1.1 to AC-1.3, AC-2.1, P1, P2).
- ``test_the_holder_reclaims_and_others_are_refused``: the holder's second start exits 0 and leaves the claim label,
  the issue's labels, its assignees and its comments as they were; another claimer's start (a claim refusal) and plain
  ``release-issue`` each exit 1 and leave the label, the labels and the assignees as they were (AC-1.4, AC-2.1, AC-3.2,
  P2).
- ``test_retire_by_host``: ``release-issue --claim-host`` of another host exits 0, its verdict ``claimed`` true, and
  changes nothing; of the holder's host it exits 0, ``claimed`` false, after which the claim label, ``in-progress`` and
  the login's assignment are gone; a new claimer's start then exits 0, and that claimer's plain ``release-issue`` exits
  0, ``claimed`` false, leaving the three gone again (AC-3.1, AC-3.4, AC-3.5).
- ``test_claim_check_counts_the_claim_label``: on a fresh, unclaimed issue ``claim-check`` exits 3; with its claim label
  made by ``call issues/create-label`` it exits 0, ``claimed`` true; with the label deleted again by ``call
  issues/delete-label`` it exits 3, ``claimed`` false (AC-4.1).
- ``test_team_claimers_race_on_the_claims_place`` (issue #191 design C8 steps 1 to 8, AC-7.1): a fresh issue N made
  through the fixture's clone; inside the support module's ``claims_repository``, the run's second repository
  ``sff-test-<run id>-claims``, deleted when the ``with`` ends, a no-commit clone of the run's repository in
  ``<workspace>/team-claims-clone``, prepared as ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its own,
  where the product ``install_mode.py set --mode no-commit --disclosure not-required --claims <place>`` records the
  place. Issue N's state, label names, assignee logins and comment ids, the run's repository's labels (``call
  issues/list-labels-for-repo``) and its branch heads (``git ls-remote --heads origin``, authenticated) are read
  through the fixture's clone. In the team clone ``claim-check`` exits 3; two claimers start N together: exactly one
  exits 0, its verdict naming the place, and the other exits 1 with a claim refusal; ``claim-check`` exits 0, and
  ``list-claims``, read again as the comments are until it lists N, lists exactly the winner's entry ``{number, host,
  run}``, while the run's repository holds no claim label, label or assignee of N. The winner's release, the other
  claimer's start and its release each exit 0, and ``list-claims``, read again within the same bound, lists no N.
  The first reads, read again, are equal.

The race stays within GitHub's secondary rate limits, with a few issues and a few claimers each, started together
only within one issue (docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api).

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
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005).
SUPPORT_MODULE = "forge_ephemeral"

WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a ``GitHubAPIError``: a refusal of a claim verb, or a request that failed.
WRAPPER_API_FAILURE = 1
ARGUMENT_SEPARATOR = " "

# The claim verbs and their options (issue #101 design D3, D4, D5, D8), and claim-check's exits (UB-1).
CMD_START_ISSUE = "start-issue"
CMD_RELEASE_ISSUE = "release-issue"
CMD_CLAIM_CHECK = "claim-check"
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
CLAIM_CHECK_CLAIMED = 0
CLAIM_CHECK_UNCLAIMED = 3
CLAIM_CHECK_EXITS = (CLAIM_CHECK_CLAIMED, CLAIM_CHECK_UNCLAIMED)

# The product wrapper's other subcommands and records (src/payload/scripts/github_api/).
CMD_CALL = "call"
CMD_GET_ISSUE = "get-issue"
CMD_GET_ISSUE_COMMENTS = "get-issue-comments"
OPERATION_GET_LABEL = "issues/get-label"
OPERATION_CREATE_LABEL = "issues/create-label"
OPERATION_DELETE_LABEL = "issues/delete-label"
OPERATION_AUTHENTICATED_USER = "users/get-authenticated"
OPTION_PATH = "--path"
OPTION_RAW_FIELD = "-f"
OPTION_TITLE = "--title"
OPTION_BODY = "--body"
PARAMETER_NAME = "name"
FIELD_ASSIGNMENT = "="

# The fields of the printed records: an issue, a label, an issue comment, the authenticated user (docs.github.com "Get
# an issue", "Get a label", "List issue comments", "Get the authenticated user"), and the claim verbs' verdicts.
FIELD_NUMBER = "number"
FIELD_ID = "id"
FIELD_NAME = "name"
FIELD_DESCRIPTION = "description"
FIELD_BODY = "body"
FIELD_LABELS = "labels"
FIELD_ASSIGNEES = "assignees"
FIELD_LOGIN = "login"
KEY_CLAIMED = "claimed"
KEY_VERIFIED = "verified"
KEY_EXIT_CODE = "exit_code"

#: The canonical "someone is working this issue" label the start adds and the release removes.
LABEL_IN_PROGRESS = "in-progress"

# Issue #101 design D2: the claim label of issue N, its description, and the claim record comment, as this module's
# own literals; issue #97 design D1: the comment marker the wrapper ends every comment it writes with, after a blank
# line.
CLAIM_LABEL_FORMAT = "sff-claim-{number}"
CLAIM_DESCRIPTION_FORMAT = "host={host} run={run}"
CLAIM_RECORD_FORMAT = "Claimed for host {host}, run {run}; claim label {label}."
#: What every claim record comment starts with, whoever posted it.
CLAIM_RECORD_PREFIX = "Claimed for host "
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"

# The claimers (D9): ``forge-host-<i>`` and ``forge-run-<i>``, an index per role, so no two roles share a claimer.
CLAIMER_HOST_FORMAT = "forge-host-{index}"
CLAIMER_RUN_FORMAT = "forge-run-{index}"
RACE_ISSUE_COUNT = 3
RACE_CLAIMER_COUNT = 4
RACE_CLAIMER_INDEXES = tuple(range(1, RACE_CLAIMER_COUNT + 1))
RECLAIM_HOLDER_INDEX = 5
RECLAIM_OTHER_INDEX = 6
RETIRE_HOLDER_INDEX = 7
RETIRE_OTHER_INDEX = 8
RETIRE_NEWCOMER_INDEX = 9
CHECK_CLAIMER_INDEX = 10

# A claim refusal: the product wrapper logs the error's message first, as ``ERROR: <message>`` (``LOG_FORMAT`` of
# ``github_wrapper.py``); the transport's failure of a request starts ``GitHub API`` (``github_api/transport.py``), and
# a ``404`` names ``HTTP 404``.
ERROR_PREFIX = "ERROR: "
TRANSPORT_FAILURE = re.compile(r"^GitHub API\b")
NOT_FOUND_ANSWER = re.compile(r"\bHTTP 404\b")
#: Around a claimer id or a label name named as a whole: no character of a claimer id before it, and after it neither
#: such a character nor a ``.`` that continues the id (design D2 ``CLAIMER_ID_RE``).
WHOLE_ID_BEFORE = r"(?<![A-Za-z0-9._-])"
WHOLE_ID_AFTER = r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9])"

# The bounded re-read of an issue's comments (D9) until its claim record comment appears; GitHub gives no figure for
# how soon a created comment is listed, so the deadline is this module's own bound.
COMMENT_PAUSE_SECONDS = 2.0
COMMENT_DEADLINE_SECONDS = 120.0

# The issues the tests create; the repository is the run's own, so every title is fixed but the run id.
RACE_TITLE = "Claim race {round} of the forge run {run_id}"
RECLAIM_TITLE = "Claim re-claim of the forge run {run_id}"
RETIRE_TITLE = "Claim retire-by-host of the forge run {run_id}"
CHECK_TITLE = "Claim check of the forge run {run_id}"
ISSUE_BODY = "An issue the forge suite's claim tests claim and release."

# Issue #191 design C8: the team race on the run's claims place. The list verb and the keys of the team verdicts and
# of a list entry (design C3), this module's own literals; the claimers, an index per role as above; the team clone's
# directory under the session's workspace, beside the fixture's clone and the no-commit session's.
CMD_LIST_CLAIMS = "list-claims"
OPERATION_LIST_LABELS = "issues/list-labels-for-repo"
FIELD_STATE = "state"
KEY_CLAIMS = "claims"
KEY_HOST = "host"
KEY_RUN = "run"
PLACE_SEPARATOR = "/"
STATE_OPEN = "open"
TEAM_FIRST_INDEX = 11
TEAM_SECOND_INDEX = 12
TEAM_CLAIMER_INDEXES = (TEAM_FIRST_INDEX, TEAM_SECOND_INDEX)
TEAM_TITLE = "Team claim race on the claims place of the forge run {run_id}"
TEAM_DIRECTORY = "team-claims-clone"

# The mode script (issue #172 design C2, issue #191 design C1) under the checkout, started as
# forge_no_commit_session.py `_set_mode` starts it; its `set`, the lines it prints, and the mode record it writes in
# the clone's git common directory.
MODE_SCRIPT_PARTS = ("src", "payload", "scripts", "install_mode.py")
INTERPRETER_OPTION = "-X"
TEST_MARKER_OPTION = "sff_test_marker"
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
RECORD_FILENAME = "framework-install-mode.json"

# The git commands of the team race: the branch heads of the run's repository, read through the fixture's clone.
GIT_EXIT_OK = 0
GIT_LS_REMOTE = "ls-remote"
GIT_HEADS_OPTION = "--heads"
ORIGIN_REMOTE = "origin"


@dataclass(frozen=True)
class Claimer:
    """One claimer of issue #101's glossary: the host id and the run id its start and release verbs give."""

    host: str
    run_id: str

    @classmethod
    def numbered(cls, *, index: int) -> Claimer:
        """The claimer ``--host forge-host-<index> --run-id forge-run-<index>``."""
        return cls(host=CLAIMER_HOST_FORMAT.format(index=index), run_id=CLAIMER_RUN_FORMAT.format(index=index))

    @property
    def options(self) -> List[str]:
        """``--host <host> --run-id <run id>``."""
        return [OPTION_HOST, self.host, OPTION_RUN_ID, self.run_id]

    @property
    def description(self) -> str:
        """The description of the claim label this claimer creates: ``host=<host> run=<run id>``."""
        return CLAIM_DESCRIPTION_FORMAT.format(host=self.host, run=self.run_id)

    @property
    def shown(self) -> str:
        """The claimer, as an assertion's message names it."""
        return f"the claimer host {self.host}, run {self.run_id}"

    def claim_record(self, *, label: str) -> str:
        """The claim record comment this claimer posts when it creates ``label``, as the wrapper stores it: marked."""
        text = CLAIM_RECORD_FORMAT.format(host=self.host, run=self.run_id, label=label)
        return text + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER


@dataclass(frozen=True)
class TeamClone:
    """Issue #191 design C8 step 2: the no-commit clone of the run's repository, its git runner and product-wrapper
    runner bound to it, and its mode record in its git common directory. The module's helpers take it as their
    ``repository``, of which they read only ``wrapper``."""

    clone: Path
    git: Any
    wrapper: Any
    record: Path


@dataclass(frozen=True)
class TargetRead:
    """Issue #191 design C8 steps 3 and 8: what the team race must leave as it was in the run's repository: issue N's
    state, its label names and assignee logins, each sorted, its comment ids in their order, the repository's labels
    as sorted pairs of name and description, and its branch heads, the sorted lines of ``git ls-remote --heads``."""

    state: str
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    comments: Tuple[Any, ...]
    repository_labels: Tuple[Tuple[str, Any], ...]
    heads: Tuple[str, ...]


def _support() -> ModuleType:
    """The forge suite's support module ``ephemeral.py``, as ``conftest.py`` registered its by-path load (DL-005)."""
    module = sys.modules.get(SUPPORT_MODULE)
    assert module is not None, f"no {SUPPORT_MODULE} in sys.modules: conftest.py did not load ephemeral.py"
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """The product wrapper's ``arguments`` as one line, for an assertion's message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _printed(*, invocation: Any) -> str:
    """What an invocation answered, for an assertion's message: its exit code and both streams."""
    return f"exit {invocation.returncode}\nstandard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"


def _run(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The product wrapper's ``Invocation`` for ``arguments``, run in the clone."""
    return repository.wrapper.run(arguments=list(arguments))


def _answer(*, repository: Any, arguments: Sequence[str]) -> Any:
    """The JSON the product wrapper printed for ``arguments``; an exit other than 0 fails the test with what it
    printed."""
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


def _login(*, repository: Any) -> str:
    """The login of the account the test token belongs to, ``call users/get-authenticated``: the assignee every
    claim adds, whichever claimer makes it."""
    user = _record(repository=repository, arguments=[CMD_CALL, OPERATION_AUTHENTICATED_USER])
    login = user.get(FIELD_LOGIN)
    assert isinstance(login, str) and login, f"`{OPERATION_AUTHENTICATED_USER}` answered no {FIELD_LOGIN}: {user}"
    return login


def _fresh_issue(*, repository: Any, title: str) -> int:
    """A new open issue, ``create-issue --title <title> --body <ISSUE_BODY>``, sent by the support module's
    ``create_issue``: its number, asserted to be an integer and the issue to carry no label and no assignee."""
    issue = _support().create_issue(
        wrapper=repository.wrapper, arguments=[OPTION_TITLE, title, OPTION_BODY, ISSUE_BODY], title=title
    )
    assert isinstance(issue, dict), f"the creation of the issue {title!r} answered no JSON object: {issue!r}"
    number = issue[FIELD_NUMBER]
    assert isinstance(number, int), f"the created issue has no integer number: {issue}"
    assert not issue[FIELD_LABELS] and not issue[FIELD_ASSIGNEES], f"the created issue #{number} is marked: {issue}"
    logger.info("Created the issue #%s for the claim tests", number)
    return number


def _label_name(*, number: int) -> str:
    """The claim label of issue ``number``: ``sff-claim-<number>``."""
    return CLAIM_LABEL_FORMAT.format(number=number)


def _label_parameter(*, number: int) -> List[str]:
    """``--path name=sff-claim-<number>``, the claim label's one path parameter of the label records."""
    return [OPTION_PATH, PARAMETER_NAME + FIELD_ASSIGNMENT + _label_name(number=number)]


def _claim_label(*, repository: Any, number: int) -> Optional[Mapping[str, Any]]:
    """Issue ``number``'s claim label as ``call issues/get-label`` prints it, or ``None`` when the read exits 1 naming
    ``HTTP 404``; any other answer fails the test."""
    label = _label_name(number=number)
    arguments = [CMD_CALL, OPERATION_GET_LABEL, *_label_parameter(number=number)]
    invocation = _run(repository=repository, arguments=arguments)
    if invocation.returncode == WRAPPER_API_FAILURE and NOT_FOUND_ANSWER.search(string=invocation.stderr):
        return None
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` neither read the label nor answered HTTP 404: "
        f"{_printed(invocation=invocation)}"
    )
    answer = invocation.json()
    assert isinstance(answer, dict) and answer.get(FIELD_NAME) == label, (
        f"`{_command(arguments=arguments)}` printed {answer!r}, not the label {label}"
    )
    return answer


def _marks(*, repository: Any, number: int) -> Tuple[List[str], List[str]]:
    """Issue ``number``'s label names and assignee logins as ``get-issue`` prints them, each sorted."""
    issue = _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])
    labels = sorted(label[FIELD_NAME] for label in issue[FIELD_LABELS])
    assignees = sorted(user[FIELD_LOGIN] for user in issue[FIELD_ASSIGNEES])
    return labels, assignees


def _comments(*, repository: Any, number: int) -> List[Mapping[str, Any]]:
    """Issue ``number``'s comments as ``get-issue-comments`` prints them, every page, in their order."""
    return _records(repository=repository, arguments=[CMD_GET_ISSUE_COMMENTS, str(number)])


def _claim_records(*, comments: Sequence[Mapping[str, Any]]) -> List[str]:
    """The bodies of the claim record comments among ``comments``, whoever posted them, in their order."""
    bodies = [str(comment[FIELD_BODY]) for comment in comments]
    return [body for body in bodies if body.startswith(CLAIM_RECORD_PREFIX)]


def _comments_once_recorded(*, repository: Any, number: int) -> List[Mapping[str, Any]]:
    """D9's bounded re-read: issue ``number``'s comments once they hold a claim record comment, read again
    ``COMMENT_PAUSE_SECONDS`` later (``time.sleep``) until ``COMMENT_DEADLINE_SECONDS`` after the first read began
    (``time.monotonic``), when the test fails showing the last comments."""
    deadline = time.monotonic() + COMMENT_DEADLINE_SECONDS
    while True:
        comments = _comments(repository=repository, number=number)
        if _claim_records(comments=comments):
            return comments
        assert time.monotonic() < deadline, (
            f"issue #{number} holds no claim record comment {COMMENT_DEADLINE_SECONDS:g} seconds after the first "
            f"read; its comments are {comments}"
        )
        logger.info("Issue #%s lists no claim record comment yet; reading its comments again", number)
        time.sleep(COMMENT_PAUSE_SECONDS)


def _start_arguments(*, number: int, claimer: Claimer) -> List[str]:
    """``start-issue <number> --host <host> --run-id <run id>``."""
    return [CMD_START_ISSUE, str(number), *claimer.options]


def _release_arguments(*, number: int, claimer: Claimer) -> List[str]:
    """The plain release, ``release-issue <number> --host <host> --run-id <run id>``."""
    return [CMD_RELEASE_ISSUE, str(number), *claimer.options]


def _retire_arguments(*, number: int, host: str) -> List[str]:
    """The retire-by-host, ``release-issue <number> --claim-host <host>``."""
    return [CMD_RELEASE_ISSUE, str(number), OPTION_CLAIM_HOST, host]


def _assert_start_verdict(*, invocation: Any, arguments: Sequence[str]) -> None:
    """``invocation``, a start, exited 0 printing a verdict that is ``claimed`` and ``verified`` (design D3 step 8)."""
    command = _command(arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, f"`{command}` did not exit 0: {_printed(invocation=invocation)}"
    verdict = invocation.json()
    assert isinstance(verdict, dict) and verdict.get(KEY_CLAIMED) is True and verdict.get(KEY_VERIFIED) is True, (
        f"`{command}` printed {verdict!r}, not a verdict that is {KEY_CLAIMED} and {KEY_VERIFIED}"
    )


def _claim(*, repository: Any, number: int, claimer: Claimer) -> None:
    """``claimer``'s start of issue ``number`` exits 0 with a claimed and verified verdict."""
    arguments = _start_arguments(number=number, claimer=claimer)
    _assert_start_verdict(invocation=_run(repository=repository, arguments=arguments), arguments=arguments)


def _release(*, repository: Any, arguments: Sequence[str], claimed: bool) -> None:
    """The release ``arguments`` exits 0 printing a verdict whose ``claimed`` is ``claimed``: true only while a claim
    label remains after it (design D4)."""
    verdict = _record(repository=repository, arguments=arguments)
    assert verdict.get(KEY_CLAIMED) is claimed, (
        f"`{_command(arguments=arguments)}` printed {verdict}, its {KEY_CLAIMED} not {claimed}"
    )


def _refusal(*, invocation: Any) -> Optional[str]:
    """The refusal an invocation logged: the text of the first ``ERROR:`` line of its standard error, or ``None``."""
    for line in invocation.stderr.splitlines():
        if line.startswith(ERROR_PREFIX):
            return line[len(ERROR_PREFIX) :]
    return None


def _names_whole(*, text: str, identifier: str) -> bool:
    """Whether ``text`` names ``identifier`` as a whole claimer id or label name, not as a part of a longer one."""
    pattern = re.compile(pattern=WHOLE_ID_BEFORE + re.escape(pattern=identifier) + WHOLE_ID_AFTER)
    return pattern.search(string=text) is not None


def _is_claim_refusal(*, invocation: Any, holder: Claimer, label: str) -> bool:
    """Whether ``invocation`` is a claim refusal: exit 1, its refusal no transport failure of a request, and its
    standard error naming ``holder``'s host id or the claim label ``label``."""
    refusal = _refusal(invocation=invocation)
    if invocation.returncode != WRAPPER_API_FAILURE or refusal is None or TRANSPORT_FAILURE.match(string=refusal):
        return False
    return _names_whole(text=invocation.stderr, identifier=holder.host) or _names_whole(
        text=invocation.stderr, identifier=label
    )


def _assert_held(*, repository: Any, number: int, holder: Claimer, login: str) -> None:
    """AC-1.2: issue ``number``'s claim label names ``holder``, and the issue carries ``in-progress`` and ``login``."""
    label = _claim_label(repository=repository, number=number)
    assert label is not None, (
        f"issue #{number} has no claim label {_label_name(number=number)}; {holder.shown} holds it"
    )
    assert label.get(FIELD_DESCRIPTION) == holder.description, (
        f"the claim label of issue #{number} reads {label}, its {FIELD_DESCRIPTION} not {holder.description!r}"
    )
    labels, assignees = _marks(repository=repository, number=number)
    assert LABEL_IN_PROGRESS in labels, f"issue #{number}, held by {holder.shown}, carries only the labels {labels}"
    assert login in assignees, f"issue #{number}, held by {holder.shown}, is assigned only to {assignees}, not {login}"


def _assert_free(*, repository: Any, number: int, login: str) -> None:
    """AC-3.1: issue ``number`` has no claim label, no ``in-progress`` label and no assignment of ``login``."""
    label = _claim_label(repository=repository, number=number)
    assert label is None, f"issue #{number} still has the claim label {label}"
    labels, assignees = _marks(repository=repository, number=number)
    assert LABEL_IN_PROGRESS not in labels, f"issue #{number} still carries {LABEL_IN_PROGRESS}: {labels}"
    assert login not in assignees, f"issue #{number} is still assigned to {login}: {assignees}"


def _claim_state(*, repository: Any, number: int) -> Tuple[Optional[Mapping[str, Any]], List[str], List[str]]:
    """What a refused verb must leave as it was: issue ``number``'s claim label, its labels and its assignees."""
    labels, assignees = _marks(repository=repository, number=number)
    return _claim_label(repository=repository, number=number), labels, assignees


def _claim_check(*, repository: Any, number: int) -> Tuple[int, Mapping[str, Any]]:
    """``claim-check <number>``: its exit code, 0 or 3, and its verdict, asserted to agree with the exit code."""
    arguments = [CMD_CLAIM_CHECK, str(number)]
    invocation = _run(repository=repository, arguments=arguments)
    command = _command(arguments=arguments)
    assert invocation.returncode in CLAIM_CHECK_EXITS, (
        f"`{command}` exited neither {CLAIM_CHECK_CLAIMED} nor {CLAIM_CHECK_UNCLAIMED}: "
        f"{_printed(invocation=invocation)}"
    )
    verdict = invocation.json()
    assert isinstance(verdict, dict) and verdict.get(KEY_EXIT_CODE) == invocation.returncode, (
        f"`{command}` exited {invocation.returncode} printing {verdict!r}"
    )
    return invocation.returncode, verdict


def test_concurrent_claimers_leave_one_holder(ephemeral_repository: Any) -> None:
    """AC-1.1 to AC-1.3, AC-2.1, P1, P2: for each of ``RACE_ISSUE_COUNT`` fresh issues, ``RACE_CLAIMER_COUNT`` claimers
    start it together; exactly one exits 0, every other exits 1 with a claim refusal, and the issue ends held by the
    winner alone, with exactly one claim record comment, the winner's, marked."""
    repository = ephemeral_repository
    login = _login(repository=repository)
    claimers = [Claimer.numbered(index=index) for index in RACE_CLAIMER_INDEXES]
    for race in range(1, RACE_ISSUE_COUNT + 1):
        number = _fresh_issue(repository=repository, title=RACE_TITLE.format(round=race, run_id=repository.run_id))
        label = _label_name(number=number)
        argument_lists = [_start_arguments(number=number, claimer=claimer) for claimer in claimers]
        invocations = list(repository.wrapper.run_together(argument_lists=argument_lists))
        assert len(invocations) == len(claimers), (
            f"`run_together` answered {len(invocations)} invocations for {len(claimers)} claimers of issue #{number}"
        )
        results = list(zip(claimers, invocations))
        everyone = "\n".join(f"{claimer.shown}: {_printed(invocation=invocation)}" for claimer, invocation in results)
        winners = [(claimer, invocation) for claimer, invocation in results if invocation.returncode == WRAPPER_EXIT_OK]
        assert len(winners) == 1, f"{len(winners)} claimers of issue #{number} exited 0, not one:\n{everyone}"
        winner, won = winners[0]
        logger.info("Issue #%s went to %s", number, winner.shown)
        _assert_start_verdict(invocation=won, arguments=_start_arguments(number=number, claimer=winner))
        refused_otherwise = [
            f"{claimer.shown}: {_printed(invocation=invocation)}"
            for claimer, invocation in results
            if claimer != winner and not _is_claim_refusal(invocation=invocation, holder=winner, label=label)
        ]
        assert not refused_otherwise, (
            f"issue #{number} went to {winner.shown}, and these claimers did not exit {WRAPPER_API_FAILURE} with a "
            f"claim refusal naming {winner.host} or {label}:\n" + "\n".join(refused_otherwise)
        )
        _assert_held(repository=repository, number=number, holder=winner, login=login)
        records = _claim_records(comments=_comments_once_recorded(repository=repository, number=number))
        expected = winner.claim_record(label=label)
        assert records == [expected], (
            f"issue #{number}, won by {winner.shown}, holds the claim record comments {records}, not exactly "
            f"[{expected!r}]"
        )


def test_the_holder_reclaims_and_others_are_refused(ephemeral_repository: Any) -> None:
    """AC-1.4, AC-2.1, AC-3.2, P2: the holder's second start exits 0 and writes nothing; another claimer's start and
    plain release each exit 1 and leave the claim label, the issue's labels and its assignees as they were."""
    repository = ephemeral_repository
    login = _login(repository=repository)
    holder = Claimer.numbered(index=RECLAIM_HOLDER_INDEX)
    other = Claimer.numbered(index=RECLAIM_OTHER_INDEX)
    number = _fresh_issue(repository=repository, title=RECLAIM_TITLE.format(run_id=repository.run_id))
    label = _label_name(number=number)
    _claim(repository=repository, number=number, claimer=holder)
    _assert_held(repository=repository, number=number, holder=holder, login=login)
    comments = _comments_once_recorded(repository=repository, number=number)
    claimed = _claim_state(repository=repository, number=number)

    _claim(repository=repository, number=number, claimer=holder)
    assert _claim_state(repository=repository, number=number) == claimed, (
        f"{holder.shown}'s second start of issue #{number} changed its claim: {claimed} became "
        f"{_claim_state(repository=repository, number=number)}"
    )
    after = _comments(repository=repository, number=number)
    assert [comment[FIELD_ID] for comment in after] == [comment[FIELD_ID] for comment in comments], (
        f"{holder.shown}'s second start of issue #{number} posted a comment: {comments} became {after}"
    )

    start = _start_arguments(number=number, claimer=other)
    started = _run(repository=repository, arguments=start)
    assert _is_claim_refusal(invocation=started, holder=holder, label=label), (
        f"`{_command(arguments=start)}`, of an issue {holder.shown} holds, is no claim refusal naming {holder.host} or "
        f"{label}: {_printed(invocation=started)}"
    )
    release = _release_arguments(number=number, claimer=other)
    released = _run(repository=repository, arguments=release)
    refusal = _refusal(invocation=released)
    assert released.returncode == WRAPPER_API_FAILURE and refusal is not None, (
        f"`{_command(arguments=release)}`, of an issue {holder.shown} holds, did not exit {WRAPPER_API_FAILURE} with a "
        f"refusal: {_printed(invocation=released)}"
    )
    assert not TRANSPORT_FAILURE.match(string=refusal), (
        f"`{_command(arguments=release)}` failed a request instead of refusing: {_printed(invocation=released)}"
    )
    assert _claim_state(repository=repository, number=number) == claimed, (
        f"{other.shown}'s refused start and release of issue #{number} changed its claim: {claimed} became "
        f"{_claim_state(repository=repository, number=number)}"
    )


def test_retire_by_host(ephemeral_repository: Any) -> None:
    """AC-3.1, AC-3.4, AC-3.5: ``--claim-host`` of another host changes nothing; of the holder's host it frees the
    issue, which a new claimer then claims and releases with a plain release."""
    repository = ephemeral_repository
    login = _login(repository=repository)
    holder = Claimer.numbered(index=RETIRE_HOLDER_INDEX)
    other = Claimer.numbered(index=RETIRE_OTHER_INDEX)
    newcomer = Claimer.numbered(index=RETIRE_NEWCOMER_INDEX)
    number = _fresh_issue(repository=repository, title=RETIRE_TITLE.format(run_id=repository.run_id))
    _claim(repository=repository, number=number, claimer=holder)
    _assert_held(repository=repository, number=number, holder=holder, login=login)
    claimed = _claim_state(repository=repository, number=number)

    _release(repository=repository, arguments=_retire_arguments(number=number, host=other.host), claimed=True)
    assert _claim_state(repository=repository, number=number) == claimed, (
        f"the retire of {other.host}'s claim on issue #{number}, which {holder.shown} holds, changed its claim: "
        f"{claimed} became {_claim_state(repository=repository, number=number)}"
    )

    _release(repository=repository, arguments=_retire_arguments(number=number, host=holder.host), claimed=False)
    _assert_free(repository=repository, number=number, login=login)

    _claim(repository=repository, number=number, claimer=newcomer)
    _assert_held(repository=repository, number=number, holder=newcomer, login=login)
    _release(repository=repository, arguments=_release_arguments(number=number, claimer=newcomer), claimed=False)
    _assert_free(repository=repository, number=number, login=login)


def test_claim_check_counts_the_claim_label(ephemeral_repository: Any) -> None:
    """AC-4.1: on an otherwise unclaimed issue, ``claim-check`` exits 0, ``claimed`` true, while its claim label
    exists, and 3, ``claimed`` false, before the label is made and once it is deleted."""
    repository = ephemeral_repository
    claimer = Claimer.numbered(index=CHECK_CLAIMER_INDEX)
    number = _fresh_issue(repository=repository, title=CHECK_TITLE.format(run_id=repository.run_id))
    label = _label_name(number=number)

    unclaimed = _claim_check(repository=repository, number=number)
    assert unclaimed[0] == CLAIM_CHECK_UNCLAIMED and unclaimed[1].get(KEY_CLAIMED) is False, (
        f"`{CMD_CLAIM_CHECK} {number}` of a fresh issue answered {unclaimed}"
    )

    made = _record(
        repository=repository,
        arguments=[
            CMD_CALL,
            OPERATION_CREATE_LABEL,
            OPTION_RAW_FIELD,
            FIELD_NAME + FIELD_ASSIGNMENT + label,
            OPTION_RAW_FIELD,
            FIELD_DESCRIPTION + FIELD_ASSIGNMENT + claimer.description,
        ],
    )
    assert made.get(FIELD_NAME) == label, f"`{OPERATION_CREATE_LABEL}` of {label} printed {made}"
    labels, assignees = _marks(repository=repository, number=number)
    assert not labels and not assignees, f"issue #{number} carries the labels {labels} and the assignees {assignees}"
    held = _claim_check(repository=repository, number=number)
    assert held[0] == CLAIM_CHECK_CLAIMED and held[1].get(KEY_CLAIMED) is True, (
        f"`{CMD_CLAIM_CHECK} {number}` with the claim label {label} answered {held}"
    )

    deletion = [CMD_CALL, OPERATION_DELETE_LABEL, *_label_parameter(number=number)]
    deleted = _run(repository=repository, arguments=deletion)
    assert deleted.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=deletion)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=deleted)}"
    )
    assert _claim_label(repository=repository, number=number) is None, f"{label} is still there after its deletion"
    retired = _claim_check(repository=repository, number=number)
    assert retired[0] == CLAIM_CHECK_UNCLAIMED and retired[1].get(KEY_CLAIMED) is False, (
        f"`{CMD_CLAIM_CHECK} {number}` after {label} was deleted answered {retired}"
    )


# ---------------------------------------------------------------------------------------------------------------------
# The team race on the run's claims place (issue #191 design C8)
# ---------------------------------------------------------------------------------------------------------------------


def _git_output(*, git: Any, arguments: Sequence[str], authenticated: bool = False) -> str:
    """The standard output, stripped, of git run with ``arguments`` through ``git`` (with D3's credential helper
    when ``authenticated``), after asserting its exit 0."""
    invocation = git.run(arguments=list(arguments), authenticated=authenticated)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return str(invocation.stdout).strip()


def _team_clone(*, repository: Any) -> TeamClone:
    """C8 step 2: the clone ``<workspace>/team-claims-clone``, the workspace the parent of the fixture's clone,
    prepared as ``forge_no_commit_session.py`` ``_no_commit_clone`` prepares its own (``prepare_clone`` with the test
    token, then ``fetch_seed`` of the default branch), its product-wrapper runner bound to it, and its mode record in
    the git common directory that ``git rev-parse --path-format=absolute --git-common-dir`` names there."""
    support = _support()
    clone = repository.clone.parent / TEAM_DIRECTORY
    git = support.SubprocessGitRunner(clone=clone)
    token = support.read_test_token(path=support.find_test_credential(checkout=support.CHECKOUT))
    support.prepare_clone(clone=clone, token=token, name=repository.name, git=git)
    support.fetch_seed(git=git, default_branch=repository.default_branch)
    common = Path(_git_output(git=git, arguments=support.GIT_COMMON_DIR_ARGUMENTS))
    logger.info("Prepared the team clone %s", clone)
    return TeamClone(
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


def _record_team_mode(*, team: TeamClone, place: str) -> None:
    """C8 step 2: ``install_mode.py set --mode no-commit --disclosure not-required --claims <place>`` in the team
    clone, started as ``sys.executable -X sff_test_marker <script> ...`` through the support module's
    ``_invoke_together``, the clone its one working directory, each stream read as ``_as_text`` reads it: it exits 0
    printing ``recorded no-commit``, ``recorded disclosure not-required`` and ``recorded claims <place>``, and the mode
    record is a file."""
    support = _support()
    disclosure = [OPTION_DISCLOSURE, DISCLOSURE_NOT_REQUIRED]
    arguments = [MODE_SET, OPTION_MODE, MODE_NO_COMMIT, *disclosure, OPTION_CLAIMS, place]
    argv = [sys.executable, INTERPRETER_OPTION, TEST_MARKER_OPTION, str(_mode_script()), *arguments]
    completed = support._invoke_together(argv_lists=[argv], directory=None, directories=[team.clone])
    assert len(completed) == 1, f"`_invoke_together` answered {len(completed)} processes for one mode script run"
    invocation = support.Invocation(
        returncode=completed[0].returncode,
        stdout=support._as_text(data=completed[0].stdout),
        stderr=support._as_text(data=completed[0].stderr),
    )
    command = _command(arguments=arguments)
    logger.info("The team clone: `%s` exited %s: %s", command, invocation.returncode, invocation.stdout.strip())
    assert invocation.returncode == MODE_EXIT_OK, (
        f"`install_mode.py {command}` in the team clone did not exit {MODE_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    expected = [
        LINE_RECORDED.format(mode=MODE_NO_COMMIT),
        LINE_RECORDED_DISCLOSURE.format(answer=DISCLOSURE_NOT_REQUIRED),
        LINE_RECORDED_CLAIMS.format(place=place),
    ]
    printed = invocation.stdout.splitlines()
    assert printed == expected, f"`install_mode.py {command}` printed {printed}, not {expected}"
    assert team.record.is_file(), f"`install_mode.py {command}` left no mode record {team.record}"


def _target_read(*, repository: Any, number: int) -> TargetRead:
    """C8 steps 3 and 8, through the fixture's clone: issue ``number`` (``get-issue``, ``get-issue-comments``), the
    run's repository's labels (``call issues/list-labels-for-repo``, every page) and its branch heads (``git
    ls-remote --heads origin``, authenticated)."""
    issue = _record(repository=repository, arguments=[CMD_GET_ISSUE, str(number)])
    comments = _comments(repository=repository, number=number)
    labels = _records(repository=repository, arguments=[CMD_CALL, OPERATION_LIST_LABELS])
    heads = _git_output(
        git=repository.git, arguments=[GIT_LS_REMOTE, GIT_HEADS_OPTION, ORIGIN_REMOTE], authenticated=True
    )
    described = {str(label[FIELD_NAME]): label.get(FIELD_DESCRIPTION) for label in labels}
    return TargetRead(
        state=str(issue.get(FIELD_STATE)),
        labels=tuple(sorted(str(label[FIELD_NAME]) for label in issue[FIELD_LABELS])),
        assignees=tuple(sorted(str(user[FIELD_LOGIN]) for user in issue[FIELD_ASSIGNEES])),
        comments=tuple(comment[FIELD_ID] for comment in comments),
        repository_labels=tuple(sorted(described.items())),
        heads=tuple(sorted(heads.splitlines())),
    )


def _assert_on_place(*, verdict: Any, place: str, command: str) -> None:
    """A team verdict names the claims place ``place`` under ``claims`` (design C3)."""
    assert isinstance(verdict, dict) and verdict.get(KEY_CLAIMS) == place, (
        f"`{command}` printed {verdict!r}, its {KEY_CLAIMS} not the claims place {place}"
    )


def _team_check(*, team: TeamClone, number: int, place: str, expected: int) -> None:
    """``claim-check <number>`` in the team clone exits ``expected``, its verdict ``claimed`` exactly when that is 0,
    and names the claims place ``place``."""
    exit_code, verdict = _claim_check(repository=team, number=number)
    claimed = expected == CLAIM_CHECK_CLAIMED
    assert exit_code == expected and verdict.get(KEY_CLAIMED) is claimed, (
        f"`{CMD_CLAIM_CHECK} {number}` in the team clone exited {exit_code} printing {verdict}, not {expected} with "
        f"{KEY_CLAIMED} {claimed}"
    )
    _assert_on_place(verdict=verdict, place=place, command=f"{CMD_CLAIM_CHECK} {number}")


def _assert_team_start(*, invocation: Any, arguments: Sequence[str], place: str) -> None:
    """``invocation``, a team start, exited 0 with a claimed and verified verdict naming the claims place
    ``place``."""
    _assert_start_verdict(invocation=invocation, arguments=arguments)
    _assert_on_place(verdict=invocation.json(), place=place, command=_command(arguments=arguments))


def _team_claim(*, team: TeamClone, number: int, claimer: Claimer, place: str) -> None:
    """``claimer``'s start of issue ``number`` in the team clone exits 0 with a claimed and verified verdict naming
    the claims place ``place``."""
    arguments = _start_arguments(number=number, claimer=claimer)
    _assert_team_start(invocation=_run(repository=team, arguments=arguments), arguments=arguments, place=place)


def _team_release(*, team: TeamClone, number: int, claimer: Claimer, place: str) -> None:
    """``claimer``'s plain release of issue ``number`` in the team clone exits 0 printing a verdict whose ``claimed``
    is false and which names the claims place ``place``."""
    arguments = _release_arguments(number=number, claimer=claimer)
    verdict = _record(repository=team, arguments=arguments)
    assert verdict.get(KEY_CLAIMED) is False, (
        f"`{_command(arguments=arguments)}` printed {verdict}, its {KEY_CLAIMED} not False"
    )
    _assert_on_place(verdict=verdict, place=place, command=_command(arguments=arguments))


def _team_race(*, team: TeamClone, number: int, place: str) -> Tuple[Claimer, Claimer]:
    """C8 step 5: the two team claimers start issue ``number`` together in the team clone (``run_together``): exactly
    one exits 0 with a claimed and verified verdict naming the claims place, and the other exits 1 with a claim
    refusal naming the winner's host or the claim label (``_is_claim_refusal``). Answers the winner and the other."""
    claimers = [Claimer.numbered(index=index) for index in TEAM_CLAIMER_INDEXES]
    label = _label_name(number=number)
    argument_lists = [_start_arguments(number=number, claimer=claimer) for claimer in claimers]
    invocations = list(team.wrapper.run_together(argument_lists=argument_lists))
    assert len(invocations) == len(claimers), (
        f"`run_together` answered {len(invocations)} invocations for {len(claimers)} team claimers of issue #{number}"
    )
    results = list(zip(claimers, invocations))
    everyone = "\n".join(f"{claimer.shown}: {_printed(invocation=invocation)}" for claimer, invocation in results)
    winners = [(claimer, invocation) for claimer, invocation in results if invocation.returncode == WRAPPER_EXIT_OK]
    assert len(winners) == 1, f"{len(winners)} team claimers of issue #{number} exited 0, not one:\n{everyone}"
    winner, won = winners[0]
    logger.info("Issue #%s went to %s on the claims place %s", number, winner.shown, place)
    _assert_team_start(invocation=won, arguments=_start_arguments(number=number, claimer=winner), place=place)
    others = [(claimer, invocation) for claimer, invocation in results if claimer != winner]
    refused_otherwise = [
        f"{claimer.shown}: {_printed(invocation=invocation)}"
        for claimer, invocation in others
        if not _is_claim_refusal(invocation=invocation, holder=winner, label=label)
    ]
    assert not refused_otherwise, (
        f"issue #{number} went to {winner.shown} on the claims place {place}, and these team claimers did not exit "
        f"{WRAPPER_API_FAILURE} with a claim refusal naming {winner.host} or {label}:\n" + "\n".join(refused_otherwise)
    )
    return winner, others[0][0]


def _claim_entry(*, number: int, claimer: Claimer) -> Dict[str, Any]:
    """The list verb's entry of issue ``number`` held by ``claimer`` (design C3): ``{number, host, run}``."""
    return {FIELD_NUMBER: number, KEY_HOST: claimer.host, KEY_RUN: claimer.run_id}


def _entries_of(*, team: TeamClone, number: int) -> List[Mapping[str, Any]]:
    """The entries for issue ``number`` of ``list-claims`` in the team clone, in their order."""
    entries = _records(repository=team, arguments=[CMD_LIST_CLAIMS])
    return [entry for entry in entries if entry.get(FIELD_NUMBER) == number]


def _entries_once_listed(*, team: TeamClone, number: int, listed: bool) -> List[Mapping[str, Any]]:
    """C8 steps 6 and 7, the bounded re-read of ``_comments_once_recorded``: the entries for issue ``number`` of
    ``list-claims`` in the team clone once there is one (``listed``) or none (not ``listed``), read again
    ``COMMENT_PAUSE_SECONDS`` later (``time.sleep``) until ``COMMENT_DEADLINE_SECONDS`` after the first read began
    (``time.monotonic``), when the test fails showing the last entries."""
    wanted = "an entry" if listed else "no entry"
    deadline = time.monotonic() + COMMENT_DEADLINE_SECONDS
    while True:
        entries = _entries_of(team=team, number=number)
        if bool(entries) is listed:
            return entries
        assert time.monotonic() < deadline, (
            f"`{CMD_LIST_CLAIMS}` in the team clone lists not {wanted} for issue #{number} "
            f"{COMMENT_DEADLINE_SECONDS:g} seconds after the first read; its entries for it are {entries}"
        )
        logger.info("`%s` does not list %s for issue #%s yet; reading it again", CMD_LIST_CLAIMS, wanted, number)
        time.sleep(COMMENT_PAUSE_SECONDS)


def test_team_claimers_race_on_the_claims_place(ephemeral_repository: Any) -> None:
    """Issue #191 AC-7.1 (design C8 steps 1 to 8): on the run's claims place, a second ``sff-test-*`` repository the
    support module creates and deletes, recorded in a no-commit clone of the run's repository, two claimers with
    different ``--host`` values start one open issue together: exactly one exits 0 and the other exits 1 naming the
    holder or the claim label; the list verb shows the holder; after the holder's release the other's start exits 0.
    Issue N's state, labels, assignees and comments, the run's repository's labels and its branch heads are the same
    after the race as before it."""
    repository = ephemeral_repository
    support = _support()
    number = _fresh_issue(repository=repository, title=TEAM_TITLE.format(run_id=repository.run_id))
    with support.claims_repository(repository=repository) as created:
        place = created.owner + PLACE_SEPARATOR + created.name
        team = _team_clone(repository=repository)
        _record_team_mode(team=team, place=place)
        before = _target_read(repository=repository, number=number)
        assert (before.state, before.labels, before.assignees, before.comments) == (STATE_OPEN, (), (), ()), (
            f"issue #{number}, read through the fixture's clone, is not open, unlabelled, unassigned and without "
            f"comments: {before}"
        )

        _team_check(team=team, number=number, place=place, expected=CLAIM_CHECK_UNCLAIMED)
        winner, other = _team_race(team=team, number=number, place=place)
        _team_check(team=team, number=number, place=place, expected=CLAIM_CHECK_CLAIMED)
        entries = _entries_once_listed(team=team, number=number, listed=True)
        expected = _claim_entry(number=number, claimer=winner)
        assert entries == [expected], (
            f"`{CMD_LIST_CLAIMS}` lists {entries} for issue #{number}, won by {winner.shown}, not exactly [{expected}]"
        )
        held = _claim_state(repository=repository, number=number)
        assert held == (None, [], []), (
            f"issue #{number}, held by {winner.shown} on the claims place {place}, has in the run's repository the "
            f"claim label, labels and assignees {held}, not none"
        )

        _team_release(team=team, number=number, claimer=winner, place=place)
        _team_claim(team=team, number=number, claimer=other, place=place)
        _team_release(team=team, number=number, claimer=other, place=place)
        entries = _entries_once_listed(team=team, number=number, listed=False)
        assert entries == [], f"`{CMD_LIST_CLAIMS}` lists {entries} for issue #{number} after both releases"

        after = _target_read(repository=repository, number=number)
        assert after == before, (
            f"the run's repository read {before} before the team race on the claims place {place} and {after} after it"
        )
