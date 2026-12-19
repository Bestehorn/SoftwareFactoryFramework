"""F:ci_search (#85): the GitLab wrapper's ``ci runs`` and ``ci grep`` on gitlab.com, against this run's project (issue
#85, design.md "Testing Strategy"; AC-6.1, UB-5).

Each test takes the session's ``ephemeral_project`` (``test/forge_gitlab/conftest.py``) and runs the product GitLab
wrapper through its ``wrapper``, which starts it with the test marker in the fixture clone, so every request targets the
project of the clone's ``config/gitlab.json``, the run's ``bestehorn-sff-test/sff-test-<run id>``; no invocation names
a project. That project has never run a pipeline: its seed holds no ``.gitlab-ci.yml``, its creation turned Auto DevOps
off (issue #11's design.md D9 step 6), and this module creates, changes and pushes nothing, so ``forge_subcommands.py``
``test_no_pipeline_has_run`` still holds (UB-5).

- ``test_ci_runs_lists_no_pipeline_for_a_filter``, once per run filter of AC-1.1: ``ci runs`` with ``--workflow CI``
  (a pipeline name), ``--branch`` the project's default branch, ``--sha`` the seed commit, ``--event push``, ``--status
  success``, ``--actor`` the token's own username (``call software-supply-chain-security#as-a-regular-user-1``, ``GET
  /user``, docs.gitlab.com/api/users/ "As a regular user"), ``--created-from`` the moment of the session's sweep
  (``swept_at``) and ``--created-to`` the current time exits 0 and prints exactly ``{"runs": [], "cut": null}``: GitLab
  took the filter and listed no pipeline, and no cut is stated, since no pipeline remains;
- ``test_ci_grep_without_a_run_finds_nothing``: ``ci grep error`` with no run id and no run filter searches the newest
  pipeline, of which there is none, so it exits 10 and prints exactly ``{"hits": [], "unretrievable": [], "cut": []}``.

The verbs' option strings, the vocabulary names (D3), the pattern and the expected documents (D8) are this module's own
literals, never read from the wrapper. Every request is a read, which the token's scope ``api`` covers.

Run: ``python scripts/run_tests.py --workers 1 test/forge_gitlab`` (with the test credential file,
``docs/forge-suite.md``).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable, Dict, Mapping, Sequence

import pytest

WRAPPER_EXIT_OK = 0
#: ``ci grep``'s exit when every log was read and no line matched (design.md D6 step 6; AC-4.4).
CI_EXIT_NO_HIT = 10
ARGUMENT_SEPARATOR = " "

# The product GitLab wrapper's ``call`` and its record of the token's own user (``gitlab_api/families/
# software_supply_chain_security.py``, "Users API: As a regular user", ``GET /user``), and that record's field.
CALL = "call"
USER_RECORD = "software-supply-chain-security#as-a-regular-user-1"
FIELD_USERNAME = "username"

# The ``ci`` group, its verbs and its run filters (design.md D4).
CI_GROUP = "ci"
VERB_RUNS = "runs"
VERB_GREP = "grep"
OPTION_WORKFLOW = "--workflow"
OPTION_BRANCH = "--branch"
OPTION_SHA = "--sha"
OPTION_EVENT = "--event"
OPTION_STATUS = "--status"
OPTION_ACTOR = "--actor"
OPTION_CREATED_FROM = "--created-from"
OPTION_CREATED_TO = "--created-to"
#: A pipeline name, what ``--workflow`` takes on GitLab (D4); D3's vocabulary names ``push`` and ``success``.
PIPELINE_NAME = "CI"
EVENT_PUSH = "push"
STATUS_SUCCESS = "success"
#: The pattern ``ci grep`` searches.
GREP_PATTERN = "error"

# D8's documents: ``ci runs`` listing no pipeline and stating no cut; ``ci grep`` with no hit, no unretrievable log and
# no cut.
KEY_RUNS = "runs"
KEY_CUT = "cut"
KEY_HITS = "hits"
KEY_UNRETRIEVABLE = "unretrievable"
NO_RUNS: Dict[str, Any] = {KEY_RUNS: [], KEY_CUT: None}
NOTHING_FOUND: Dict[str, Any] = {KEY_HITS: [], KEY_UNRETRIEVABLE: [], KEY_CUT: []}


def _document(*, project: Any, arguments: Sequence[str], exit_code: int) -> Any:
    """The JSON the product GitLab wrapper printed for ``arguments``, run in the clone, after asserting that it exited
    ``exit_code``; another exit fails the test with the wrapper's standard error."""
    invocation = project.wrapper.run(arguments=list(arguments))
    command = ARGUMENT_SEPARATOR.join(arguments)
    assert invocation.returncode == exit_code, (
        f"`{command}` exited {invocation.returncode}, not {exit_code}: {invocation.stderr.strip()}"
    )
    return invocation.json()


def _token_username(*, project: Any) -> str:
    """The username of the token's own user, as ``call software-supply-chain-security#as-a-regular-user-1`` answers
    it."""
    arguments = [CALL, USER_RECORD]
    user = _document(project=project, arguments=arguments, exit_code=WRAPPER_EXIT_OK)
    username = user.get(FIELD_USERNAME) if isinstance(user, Mapping) else None
    assert isinstance(username, str) and username, (
        f"`{ARGUMENT_SEPARATOR.join(arguments)}` answered no {FIELD_USERNAME} text: {user!r}"
    )
    return username


def _workflow(*, project: Any) -> str:
    """``--workflow``: a pipeline name."""
    return PIPELINE_NAME


def _branch(*, project: Any) -> str:
    """``--branch``: the project's default branch, as its creation answered it."""
    return str(project.default_branch)


def _sha(*, project: Any) -> str:
    """``--sha``: the seed commit."""
    return str(project.seed_sha)


def _event(*, project: Any) -> str:
    """``--event``: the vocabulary name ``push``."""
    return EVENT_PUSH


def _status(*, project: Any) -> str:
    """``--status``: the vocabulary name ``success``."""
    return STATUS_SUCCESS


def _actor(*, project: Any) -> str:
    """``--actor``: the token's own username."""
    return _token_username(project=project)


def _created_from(*, project: Any) -> str:
    """``--created-from``: the moment of the session's sweep, aware UTC, in ISO 8601."""
    swept_at: datetime = project.swept_at
    return swept_at.isoformat()


def _created_to(*, project: Any) -> str:
    """``--created-to``: the current time, aware UTC, in ISO 8601."""
    return datetime.now(tz=timezone.utc).isoformat()


#: Each run filter of AC-1.1 and how its value is read from the session's project.
RUN_FILTERS: Dict[str, Callable[..., str]] = {
    OPTION_WORKFLOW: _workflow,
    OPTION_BRANCH: _branch,
    OPTION_SHA: _sha,
    OPTION_EVENT: _event,
    OPTION_STATUS: _status,
    OPTION_ACTOR: _actor,
    OPTION_CREATED_FROM: _created_from,
    OPTION_CREATED_TO: _created_to,
}


@pytest.mark.parametrize(argnames="option", argvalues=list(RUN_FILTERS))
def test_ci_runs_lists_no_pipeline_for_a_filter(ephemeral_project: Any, option: str) -> None:
    """``ci runs <option> <value>`` on the project that has run no pipeline: exit 0, no run, no cut."""
    project = ephemeral_project
    value = RUN_FILTERS[option](project=project)
    arguments = [CI_GROUP, VERB_RUNS, option, value]
    printed = _document(project=project, arguments=arguments, exit_code=WRAPPER_EXIT_OK)
    assert printed == NO_RUNS, f"`{ARGUMENT_SEPARATOR.join(arguments)}` printed {printed!r}, not {NO_RUNS!r}"


def test_ci_grep_without_a_run_finds_nothing(ephemeral_project: Any) -> None:
    """``ci grep error`` with no run id and no run filter: the newest pipeline is searched, and there is none, so no
    hit, no unretrievable log, no cut, exit 10."""
    project = ephemeral_project
    arguments = [CI_GROUP, VERB_GREP, GREP_PATTERN]
    printed = _document(project=project, arguments=arguments, exit_code=CI_EXIT_NO_HIT)
    assert printed == NOTHING_FOUND, (
        f"`{ARGUMENT_SEPARATOR.join(arguments)}` printed {printed!r}, not {NOTHING_FOUND!r}"
    )
