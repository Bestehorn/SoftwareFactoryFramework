"""F:ci_search (issue #85's slice): the ``ci runs`` and ``ci grep`` verbs, sent to this run's repository (AC-6.1, UB-5).

Each test runs the product wrapper's ``ci`` group through ``ephemeral_repository.wrapper``, with the test marker set,
the clone as the working directory and no ``--path``, so each verb reads the clone's ``origin``: this run's private
``sff-test-*`` repository of the test organization, whose seed holds no workflow file and to which no workflow file is
ever pushed, so no workflow has run in it. Each test asserts the invocation's exit code and the exact JSON document the
verb printed for such a repository (issue #85 design.md D8):

- ``ci runs`` once per run filter, each alone: ``--workflow ci.yml`` (a file name no workflow of the repository has, so
  ``actions/list-repo-workflows`` names none and no run is requested, AC-1.5), ``--branch`` the default branch,
  ``--sha`` the seed commit, ``--event push``, ``--status success``, ``--actor`` the token's own login (``call
  users/get-authenticated``), ``--created-from`` the session's ``swept_at`` and ``--created-to`` the current time: exit
  0 and ``{"runs": [], "cut": null}``, no run and no cut;
- ``ci grep error`` with no run id and no run filter, which searches the newest run: exit 10 and ``{"hits": [],
  "unretrievable": [], "cut": []}``, no hit, no unretrievable log and no cut.

Every request is a read: nothing is created, changed or pushed, so ``forge_ci_security.py`` ``test_no_workflow_has_run``
still holds (UB-5). The run listings need the repository permission Actions (read) that ``docs/forge-suite.md`` names.

Run: ``python scripts/run_tests.py --workers 1 test/forge``, with the test credential file in place
(``docs/forge-suite.md``).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

import pytest

# The product wrapper's ``ci`` group and its two verbs (``src/payload/scripts/github_api/commands/ci_group.py``), and
# the record that names the token's own login (``github_api/families/users.py``).
CI_GROUP = "ci"
CI_RUNS = "runs"
CI_GREP = "grep"
CALL_SUBCOMMAND = "call"
AUTHENTICATED_USER = "users/get-authenticated"
FIELD_LOGIN = "login"
ARGUMENT_SEPARATOR = " "

# The run filters of both verbs (design.md D4), each given alone to ``ci runs``.
OPTION_WORKFLOW = "--workflow"
OPTION_BRANCH = "--branch"
OPTION_SHA = "--sha"
OPTION_EVENT = "--event"
OPTION_STATUS = "--status"
OPTION_ACTOR = "--actor"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
RUN_FILTERS = (
    OPTION_WORKFLOW,
    OPTION_BRANCH,
    OPTION_SHA,
    OPTION_EVENT,
    OPTION_STATUS,
    OPTION_ACTOR,
    OPTION_CREATED_FROM,
    OPTION_CREATED_TO,
)
#: The file name of this repository's own workflow, ``.github/workflows/ci.yml``, which the run's repository lacks.
WORKFLOW_FILE = "ci.yml"
# Vocabulary names of design.md D3, each a GitHub value of the same spelling.
EVENT_PUSH = "push"
STATUS_SUCCESS = "success"
#: The pattern ``ci grep`` searches the newest run's job logs for.
GREP_PATTERN = "error"

# The exits of the ``ci`` verbs (requirements.md glossary): 0 for a listing or a search with a hit, 10 for a search with
# none.
WRAPPER_EXIT_OK = 0
WRAPPER_EXIT_NO_HIT = 10

# The documents the verbs print for a repository that never ran a workflow (design.md D8): no run and no cut; no hit,
# no unretrievable log and no cut.
KEY_RUNS = "runs"
KEY_CUT = "cut"
KEY_HITS = "hits"
KEY_UNRETRIEVABLE = "unretrievable"
NO_RUNS: Dict[str, Any] = {KEY_RUNS: [], KEY_CUT: None}
NO_HITS: Dict[str, Any] = {KEY_HITS: [], KEY_UNRETRIEVABLE: [], KEY_CUT: []}


def _described(*, invocation: Any) -> str:
    """What one invocation answered, for an assertion's message: its exit code, standard output and standard error."""
    return (
        f"the product wrapper exited {invocation.returncode}\n"
        f"standard output:\n{invocation.stdout}\n"
        f"standard error:\n{invocation.stderr}"
    )


def _own_login(*, repository: Any) -> str:
    """The login of the account the test token belongs to, as ``call users/get-authenticated`` in ``repository``'s
    clone answers it; an exit other than 0 or an answer without a login fails the test."""
    invocation = repository.wrapper.run(arguments=[CALL_SUBCOMMAND, AUTHENTICATED_USER])
    assert invocation.returncode == WRAPPER_EXIT_OK, f"{AUTHENTICATED_USER}: {_described(invocation=invocation)}"
    user = invocation.json()
    login = user.get(FIELD_LOGIN) if isinstance(user, dict) else None
    assert isinstance(login, str) and login, f"{AUTHENTICATED_USER} answered no {FIELD_LOGIN}: {user!r}"
    return login


def _filter_value(*, repository: Any, option: str) -> str:
    """The value the run filter ``option`` is given: the workflow file name, the default branch, the seed commit, the
    vocabulary names ``push`` and ``success``, the token's own login, the session's ``swept_at`` and the current time
    (each an ISO 8601 UTC time)."""
    if option == OPTION_ACTOR:
        return _own_login(repository=repository)
    values: Dict[str, str] = {
        OPTION_WORKFLOW: WORKFLOW_FILE,
        OPTION_BRANCH: repository.default_branch,
        OPTION_SHA: repository.seed_sha,
        OPTION_EVENT: EVENT_PUSH,
        OPTION_STATUS: STATUS_SUCCESS,
        OPTION_CREATED_FROM: repository.swept_at.isoformat(),
        OPTION_CREATED_TO: datetime.now(tz=timezone.utc).isoformat(),
    }
    return values[option]


@pytest.mark.parametrize(argnames="option", argvalues=RUN_FILTERS)
def test_ci_runs_lists_no_run_for_each_filter(ephemeral_repository: Any, option: str) -> None:
    """``ci runs <option> <value>``: exit 0 and ``{"runs": [], "cut": null}``, as no workflow has run in the
    repository."""
    arguments = [CI_GROUP, CI_RUNS, option, _filter_value(repository=ephemeral_repository, option=option)]
    command = ARGUMENT_SEPARATOR.join(arguments)
    invocation = ephemeral_repository.wrapper.run(arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_OK, f"`{command}`: {_described(invocation=invocation)}"
    document = invocation.json()
    assert document == NO_RUNS, f"`{command}` printed {document}, expected {NO_RUNS}"


def test_ci_grep_finds_no_hit_without_a_run(ephemeral_repository: Any) -> None:
    """``ci grep error`` with no run id: exit 10 and ``{"hits": [], "unretrievable": [], "cut": []}``, as the newest
    run it searches does not exist."""
    arguments = [CI_GROUP, CI_GREP, GREP_PATTERN]
    command = ARGUMENT_SEPARATOR.join(arguments)
    invocation = ephemeral_repository.wrapper.run(arguments=arguments)
    assert invocation.returncode == WRAPPER_EXIT_NO_HIT, f"`{command}`: {_described(invocation=invocation)}"
    document = invocation.json()
    assert document == NO_HITS, f"`{command}` printed {document}, expected {NO_HITS}"
