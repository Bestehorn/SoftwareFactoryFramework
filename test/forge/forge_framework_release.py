"""F:framework_release (issue #173 design D12; end to end AC-1.2, AC-1.3, AC-1.4, AC-2.1, AC-2.2, AC-3.2 to AC-3.5):
the release step of ``scripts/framework_release.py``, its ``draft_notes`` and ``publish_release`` run in this process
against a repository of its own on github.com, its tags pushed with git and its releases read through the product
wrapper.

Its own repository. The module fixture ``release_check`` takes no ``ephemeral_repository``: it refuses a distributed
run (``refuse_distributed_run``), loads the tool, then holds its own ``provision`` of ``test/forge/ephemeral.py`` open
around the module, under a ``tempfile.mkdtemp`` workspace of its own, with the wrapper and git runners bound to
``<workspace>/clone``, as ``forge_merge_steward.py``'s fixtures do. This module pushes a workflow file and runs a
workflow, and the session repository's tests rely on neither ever happening there (``test/test_forge_suite_layout.py``
``own_repository_problems``). The sweep, the creation, the seed check and the teardown are ``provision``'s.

The tool in process (``_load_tool``). ``scripts/framework_release.py`` is loaded by path under the fixed
``sys.modules`` key ``TOOL_MODULE``, ``sys.path`` restored after the load (the tool puts ``src/payload/scripts`` first
on it, design D4), as ``forge_merge_steward.py`` ``_load_steward`` loads the steward. This module calls ``draft_notes``
and ``publish_release``, never the tool's command line, and starts no process of its own: its git runs through the
clone's ``SubprocessGitRunner``; the tool's forge is ``CountingForge``, an adapter around ``repository.wrapper`` that
records each call's arguments before it sends it; and the tool's git options are
``credential_helper_arguments(clone=<clone>)``, the suite's per-command helper, so ``.git/config`` holds no token.

The setup (``_set_up``), in design D12's order:

1. ``draft_notes`` for ``v2026.01.01`` at the seed commit, and the annotated ``v2026.01.01`` on the seed with that
   draft as its message (``git tag -a --cleanup=verbatim -F``);
2. one commit on the default branch adding ``.github/workflows/ci.yml``, the literal ``TRUNK_WORKFLOW`` (``on: push:
   branches: [<default branch>]``, ``permissions: contents: read``, one ``ubuntu-latest`` job whose one step runs
   ``true``), and ``src/hooks/CONTRACT_VERSION``, the literal ``CONTRACT_TEXT``; then one authenticated push of the
   default branch and ``v2026.01.01``;
3. the bounded re-read of ``call actions/list-workflow-runs --path workflow_id=ci.yml --query head_sha=<commit>
   --query event=push`` until a run is listed and every listed run is ``completed``, each concluded ``success``
   (asserted);
4. ``draft_notes`` for ``v2026.01.02`` at the commit, asserted equal to the literal ``DRAFT``: one change item, the
   commit's subject, and ``Contract: changed since v2026.01.01``;
5. the annotated ``v2026.01.02`` and ``v2026.1.3`` on the commit, ``DRAFT`` their message, and one authenticated push
   of the two tags;
6. the remote's tag listing (``git ls-remote --tags origin``), then the first ``publish_release`` for ``v2026.01.02``,
   its trunk the default branch, with its answer and its adapter kept.

The tests, each on the state the setup left; the releases are read with ``call repos/list-releases`` and the tags with
``git ls-remote --tags origin``:

- ``test_a_checked_tag_is_published_once`` (AC-1.3, AC-1.4, AC-2.1, AC-3.2 to AC-3.5): exactly one release, its
  ``tag_name`` and ``name`` ``v2026.01.02``, ``draft`` false, ``body`` ``DRAFT`` without its final line end and
  ``html_url`` the first publish's answer; the first publish sent one ``repos/create-release``; the tag listing is the
  one read before it;
- ``test_a_second_publish_changes_nothing`` (AC-2.2): ``publish_release`` again raises ``RefusedReleaseExistsError``
  naming the release's ``id`` (design D6 step 8) and sends no ``repos/create-release``; the releases and the tag
  listing are unchanged;
- ``test_a_misnamed_tag_publishes_nothing`` (AC-1.2): ``publish_release`` for the pushed ``v2026.1.3`` raises
  ``RefusedTagNameError`` before any forge call; the releases are unchanged;
- ``test_a_tag_without_trunk_ci_publishes_nothing`` (AC-1.4): ``publish_release`` for ``v2026.01.01``, whose seed
  commit no ``ci.yml`` run built, raises ``RefusedTrunkCiError`` naming that no run is listed (``NO_RUN_LISTED``),
  after one ``actions/list-workflow-runs`` and no ``repos/create-release``; the releases are unchanged.

Every expected text is this module's own literal. No ``release.yml`` is pushed: the release step is driven through its
real interfaces, git and the product wrapper against github.com, and the YAML that runs it is pinned by
``test/test_release_workflow.py``. The operator setup it needs is the test token's existing Contents, Actions and
Workflows write (``docs/forge-suite.md``), and GitHub-hosted runners for the test organization's private repositories,
as ``forge_merge_steward.py`` needs. Nothing here runs locally: the ``forge`` CI job runs it with the test token.

Run: ``python scripts/run_tests.py --workers 1 test/forge``.
"""

from __future__ import annotations

import importlib.util
import logging
import re
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterator, List, Mapping, Sequence, Tuple

import pytest

logger = logging.getLogger(name=__name__)

#: The ``sys.modules`` key of the by-path load of ``ephemeral.py`` that ``conftest.py`` registers (DL-005 of #10).
SUPPORT_MODULE = "forge_ephemeral"
#: The prefix of the fixture's own workspace directory, created under the temporary directory.
WORKSPACE_PREFIX = "sff-forge-release-"

# The release tool under test, under the checkout, and the fixed `sys.modules` key of its by-path load (design D4).
TOOL_PARTS = ("scripts", "framework_release.py")
TOOL_MODULE = "forge_framework_release_tool"

# The tags (design D12 "Setup"): the seed's release tag, the commit's release tag the tests publish, and the commit's
# misnamed tag, which `release_tag_key` refuses (a one-digit month and day).
FIRST_TAG = "v2026.01.01"
CHECKED_TAG = "v2026.01.02"
MISNAMED_TAG = "v2026.1.3"

# The trunk CI the commit's push runs (design D12 "Setup"): pushes to the default branch only, so no tag push starts
# it; reading contents only; one job whose one step runs `true`. `{branch}` is the repository's default branch.
WORKFLOW_FILE_NAME = "ci.yml"
WORKFLOW_FILE = Path(".github") / "workflows" / WORKFLOW_FILE_NAME
TRUNK_WORKFLOW = (
    "name: ci\n"
    "on:\n"
    "  push:\n"
    "    branches: [{branch}]\n"
    "permissions:\n"
    "  contents: read\n"
    "jobs:\n"
    "  check:\n"
    "    runs-on: ubuntu-latest\n"
    "    steps:\n"
    "      - run: 'true'\n"
)
# The contract file the commit adds (design D2: the framework repository's own path), absent at the seed, so the
# commit's contract line is `changed` since `v2026.01.01`.
CONTRACT_FILE = Path("src") / "hooks" / "CONTRACT_VERSION"
CONTRACT_TEXT = "2026.01.02-forge-release-check-1\n"
COMMIT_SUBJECT = "Add the trunk CI and the contract version of the forge suite's release check"

# The draft `draft_notes` gives for `v2026.01.02` at the commit (design D1, D5): the title, a blank line, the changes
# line and its one item, the commit's subject, a blank line, the operator block, a blank line, the contract line and
# one line end. The release's body is the draft without that final line end (design D6 step 10, as `_notes_of` reads a
# message).
LINE_END = "\n"
DRAFT = (
    "Release v2026.01.02\n"
    "\n"
    "Changes since v2026.01.01:\n"
    f"- {COMMIT_SUBJECT}\n"
    "\n"
    "Operator action needed:\n"
    "- none\n"
    "\n"
    "Contract: changed since v2026.01.01\n"
)
PUBLISHED_BODY = DRAFT[: -len(LINE_END)]
#: The file, in the workspace beside the clone, that each annotated tag's message is written to (design D11 step 5).
NOTES_FILE_NAME = "release-notes.txt"
TEXT_ENCODING = "utf-8"

#: Design D6 step 7: the refusal of a commit no trunk CI run built names that none is listed: a line holding `no` (or
#: `No`) and then `run` or `runs`, or `run` or `runs` and then `none`.
NO_RUN_LISTED = re.compile(pattern=r"\b[Nn]o\b[^\n]*\bruns?\b|\bruns?\b[^\n]*\bnone\b")
#: The attribute the tool's errors keep their problems under (design D4 "Errors": each `(message, details=None)`).
ATTRIBUTE_DETAILS = "details"

# The product wrapper's records this module and the tool send (design D7; src/payload/scripts/github_api/families/).
CMD_CALL = "call"
OPERATION_LIST_RUNS = "actions/list-workflow-runs"
OPERATION_LIST_RELEASES = "repos/list-releases"
OPERATION_CREATE_RELEASE = "repos/create-release"
OPTION_PATH = "--path"
OPTION_QUERY = "--query"
FIELD_ASSIGNMENT = "="
PARAMETER_WORKFLOW_ID = "workflow_id"
QUERY_HEAD_SHA = "head_sha"
QUERY_EVENT = "event"
EVENT_PUSH = "push"
WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a `GitHubAPIError`; a `404` names `HTTP 404` (`github_api/transport.py`): a workflow
#: file the repository does not know yet.
WRAPPER_API_FAILURE = 1
NOT_FOUND_ANSWER = re.compile(pattern=r"\bHTTP 404\b")

# The fields of the printed records: a workflow run and a release (docs.github.com "List workflow runs for a
# workflow", "List releases").
FIELD_ID = "id"
FIELD_STATUS = "status"
FIELD_CONCLUSION = "conclusion"
FIELD_TAG_NAME = "tag_name"
FIELD_NAME = "name"
FIELD_DRAFT = "draft"
FIELD_BODY = "body"
FIELD_HTML_URL = "html_url"
STATUS_COMPLETED = "completed"
CONCLUSION_SUCCESS = "success"

# git (git-scm.com/docs: git-add, git-commit, git-rev-parse, git-tag, git-push, git-ls-remote).
GIT_EXIT_OK = 0
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_COMMIT = "commit"
GIT_MESSAGE_OPTION = "-m"
GIT_REV_PARSE = "rev-parse"
HEAD = "HEAD"
GIT_TAG = "tag"
GIT_ANNOTATE_OPTION = "-a"
#: `git tag --cleanup=verbatim` keeps the message as written (design D1, D11 step 5).
GIT_VERBATIM_OPTION = "--cleanup=verbatim"
GIT_MESSAGE_FILE_OPTION = "-F"
GIT_PUSH = "push"
GIT_LS_REMOTE = "ls-remote"
GIT_TAGS_OPTION = "--tags"
TAGS_PREFIX = "refs/tags/"
CONFIG_OPTION = "-c"
#: No signing for the annotated tags, as the support module's `COMMIT_IDENTITY` turns commit signing off.
TAG_UNSIGNED = "tag.gpgSign=false"
#: The field separator of `ls-remote`'s lines, `<sha> TAB <ref>`.
FIELD_SEPARATOR = "\t"
ARGUMENT_SEPARATOR = " "

# The bounded re-read of the commit's trunk CI run. GitHub gives no figure for how soon a pushed workflow's run is
# listed, nor for how long a hosted runner takes to pick up and finish its job, so the bounds are this module's own,
# those of `forge_merge_steward.py`'s trains.
RUN_PAUSE_SECONDS = 15.0
RUN_DEADLINE_SECONDS = 1500.0
# The bounded re-read of the releases after the first publish: `repos/list-releases` listed no release two seconds
# after the create call had answered its URL (CI run 52553548777), so every test starts once the listing shows it.
LISTING_PAUSE_SECONDS = 2.0
LISTING_DEADLINE_SECONDS = 120.0


class CountingForge:
    """The forge ``publish_release`` is given (design D12 "The tool in process"): ``repository.wrapper``, the product
    wrapper run in the clone, each call's arguments recorded, in order, before the call is sent."""

    def __init__(self, *, wrapper: Any) -> None:
        self.wrapper = wrapper
        self.calls: List[Tuple[str, ...]] = []

    def run(self, *, arguments: Sequence[str]) -> Any:
        """The ``Invocation`` of the product wrapper run with ``arguments``, which are recorded first."""
        self.calls.append(tuple(arguments))
        return self.wrapper.run(arguments=list(arguments))

    def count(self, *, operation: str) -> int:
        """How many of the recorded calls name the operation ID ``operation`` as one of their arguments."""
        return sum(1 for call in self.calls if operation in call)


@dataclass(frozen=True)
class RunState:
    """One listed workflow run, as the setup judges it: its ``id``, ``status`` and ``conclusion``."""

    run_id: Any
    status: Any
    conclusion: Any


@dataclass(frozen=True)
class ReleaseCheck:
    """What ``release_check`` made: the repository its ``provision`` yielded, the loaded tool, the tool's git options,
    the commit the checked tags name, the first publish's answer and adapter, and the tag listing read before it."""

    repository: Any
    tool: ModuleType
    git_options: Tuple[str, ...]
    commit: str
    published_url: str
    first_forge: CountingForge
    tags_before: Mapping[str, str]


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


def _records(*, repository: Any, arguments: Sequence[str]) -> List[Mapping[str, Any]]:
    """The JSON array of objects the product wrapper printed for ``arguments``, run in the clone; an exit other than 0
    fails the test."""
    invocation = repository.wrapper.run(arguments=list(arguments))
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    answer = invocation.json()
    assert isinstance(answer, list) and all(isinstance(item, dict) for item in answer), (
        f"`{_command(arguments=arguments)}` printed no JSON array of objects: {answer!r}"
    )
    return answer


def _tag_listing(*, repository: Any) -> Dict[str, str]:
    """Every tag ref of the repository and the object it names, peeled lines included: ``git ls-remote --tags origin``
    in the clone, authenticated."""
    listed = _git(
        repository=repository,
        arguments=[GIT_LS_REMOTE, GIT_TAGS_OPTION, _support().ORIGIN_REMOTE],
        authenticated=True,
    )
    tags: Dict[str, str] = {}
    for line in listed.splitlines():
        sha, separator, ref = line.partition(FIELD_SEPARATOR)
        assert separator and ref.startswith(TAGS_PREFIX), f"`git {GIT_LS_REMOTE} {GIT_TAGS_OPTION}` listed {line!r}"
        tags[ref] = sha
    return tags


def _releases(*, repository: Any) -> List[Mapping[str, Any]]:
    """Every release of the repository, drafts included (the test token has Contents write), ``call
    repos/list-releases``, every page."""
    return _records(repository=repository, arguments=[CMD_CALL, OPERATION_LIST_RELEASES])


def _release_records(*, repository: Any) -> List[Tuple[Any, ...]]:
    """Each release's ``id``, ``tag_name``, ``name``, ``draft`` and ``body``, ordered by ``id``: what a refused publish
    leaves unchanged."""
    records = [
        (
            release.get(FIELD_ID),
            release.get(FIELD_TAG_NAME),
            release.get(FIELD_NAME),
            release.get(FIELD_DRAFT),
            release.get(FIELD_BODY),
        )
        for release in _releases(repository=repository)
    ]
    return sorted(records, key=lambda record: str(record[0]))


def _run_states(*, repository: Any, commit: str) -> List[RunState]:
    """The push runs of ``ci.yml`` for ``commit``, ``call actions/list-workflow-runs --path workflow_id=ci.yml --query
    head_sha=<commit> --query event=push``, as ``RunState``s; none while the repository does not know the workflow
    file yet (exit 1 naming ``HTTP 404``)."""
    arguments = [
        CMD_CALL,
        OPERATION_LIST_RUNS,
        OPTION_PATH,
        PARAMETER_WORKFLOW_ID + FIELD_ASSIGNMENT + WORKFLOW_FILE_NAME,
        OPTION_QUERY,
        QUERY_HEAD_SHA + FIELD_ASSIGNMENT + commit,
        OPTION_QUERY,
        QUERY_EVENT + FIELD_ASSIGNMENT + EVENT_PUSH,
    ]
    invocation = repository.wrapper.run(arguments=arguments)
    if invocation.returncode == WRAPPER_API_FAILURE and NOT_FOUND_ANSWER.search(string=invocation.stderr):
        logger.info("The repository does not know %s yet", WORKFLOW_FILE.as_posix())
        return []
    assert invocation.returncode == WRAPPER_EXIT_OK, (
        f"`{_command(arguments=arguments)}` did not exit {WRAPPER_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    runs = invocation.json()
    assert isinstance(runs, list) and all(isinstance(run, dict) for run in runs), (
        f"`{_command(arguments=arguments)}` printed no JSON array of runs: {runs!r}"
    )
    return [
        RunState(run_id=run.get(FIELD_ID), status=run.get(FIELD_STATUS), conclusion=run.get(FIELD_CONCLUSION))
        for run in runs
    ]


def _refusal_text(*, error: BaseException) -> str:
    """A refusal's message and each entry of its ``details``, one per line."""
    details = getattr(error, ATTRIBUTE_DETAILS, None)
    if details is None:
        entries: List[str] = []
    elif isinstance(details, str):
        entries = [details]
    else:
        entries = [str(entry) for entry in details]
    return LINE_END.join([str(error), *entries])


# ---------------------------------------------------------------------------------------------------------------------
# The setup
# ---------------------------------------------------------------------------------------------------------------------


def _load_tool() -> ModuleType:
    """``scripts/framework_release.py`` of this checkout, loaded by path under ``TOOL_MODULE`` once per process and
    reused while ``sys.modules`` holds it there; it is registered before it runs, so its dataclasses resolve their
    module, and taken off again when it raises. The directory it puts on ``sys.path`` for its product imports is taken
    off again once it is loaded."""
    path = _support().CHECKOUT.joinpath(*TOOL_PARTS)
    loaded = sys.modules.get(TOOL_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"the release tool {path} is not a file"
    spec = importlib.util.spec_from_file_location(name=TOOL_MODULE, location=path)
    assert spec is not None and spec.loader is not None, f"the release tool {path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    search_path = list(sys.path)
    sys.modules[TOOL_MODULE] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(TOOL_MODULE, None)
        raise
    finally:
        sys.path[:] = search_path
    return module


def _annotate(*, repository: Any, tag: str, commit: str, message: str) -> None:
    """The annotated, unsigned ``tag`` on ``commit`` in the clone, ``message`` its message: written as UTF-8 to
    ``NOTES_FILE_NAME`` in the workspace and given with ``git tag -a --cleanup=verbatim -F``."""
    notes = repository.clone.parent / NOTES_FILE_NAME
    notes.write_bytes(data=message.encode(encoding=TEXT_ENCODING))
    _git(
        repository=repository,
        arguments=[
            CONFIG_OPTION,
            TAG_UNSIGNED,
            GIT_TAG,
            GIT_ANNOTATE_OPTION,
            GIT_VERBATIM_OPTION,
            GIT_MESSAGE_FILE_OPTION,
            str(notes),
            tag,
            commit,
        ],
    )
    logger.info("Tagged %s on %s", tag, commit)


def _commit_trunk_ci(*, repository: Any) -> str:
    """``TRUNK_WORKFLOW`` for the default branch as ``.github/workflows/ci.yml`` and ``CONTRACT_TEXT`` as
    ``src/hooks/CONTRACT_VERSION``, added by name and committed on the clone's default branch as ``COMMIT_SUBJECT``;
    answers the commit."""
    files = (
        (WORKFLOW_FILE, TRUNK_WORKFLOW.format(branch=repository.default_branch)),
        (CONTRACT_FILE, CONTRACT_TEXT),
    )
    for relative, text in files:
        target = repository.clone / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    _git(repository=repository, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, *(path.as_posix() for path, _ in files)])
    _git(repository=repository, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, COMMIT_SUBJECT])
    return _git(repository=repository, arguments=[GIT_REV_PARSE, HEAD])


def _await_trunk_run(*, repository: Any, commit: str) -> None:
    """Design D12's bounded re-read: the push runs of ``ci.yml`` for ``commit`` until one is listed and every listed
    run is ``completed``, within ``RUN_DEADLINE_SECONDS``; then each is asserted to have concluded ``success``."""
    states: List[RunState] = _await(
        read=lambda: _run_states(repository=repository, commit=commit),
        settled=lambda value: bool(value) and all(state.status == STATUS_COMPLETED for state in value),
        awaited=(
            f"a {STATUS_COMPLETED} push run of {WORKFLOW_FILE.as_posix()} for {commit} (running it needs GitHub-hosted "
            "runners for the test organization's private repositories)"
        ),
        deadline_seconds=RUN_DEADLINE_SECONDS,
        pause_seconds=RUN_PAUSE_SECONDS,
    )
    failed = [state for state in states if state.conclusion != CONCLUSION_SUCCESS]
    assert not failed, (
        f"the push runs of {WORKFLOW_FILE.as_posix()} for {commit} did not all conclude success: {states}"
    )
    logger.info("The trunk CI of %s concluded %s: %s", commit, CONCLUSION_SUCCESS, states)


def _publish(*, tool: ModuleType, repository: Any, git_options: Sequence[str], tag: str, forge: CountingForge) -> Any:
    """The tool's ``publish_release`` of ``tag`` in the clone, its trunk the default branch, its forge ``forge``."""
    return tool.publish_release(
        root=repository.clone,
        tag=tag,
        trunk=repository.default_branch,
        forge=forge,
        git_options=list(git_options),
    )


def _set_up(*, repository: Any, tool: ModuleType) -> ReleaseCheck:
    """Design D12 "Setup", in its order (the module docstring's steps 1 to 6); answers what the tests read."""
    support = _support()
    git_options = tuple(support.credential_helper_arguments(clone=repository.clone))
    first_draft = tool.draft_notes(
        root=repository.clone, tag=FIRST_TAG, commit=repository.seed_sha, git_options=list(git_options)
    )
    assert isinstance(first_draft, str), f"draft_notes for {FIRST_TAG} answered {first_draft!r}, not a text"
    _annotate(repository=repository, tag=FIRST_TAG, commit=repository.seed_sha, message=first_draft)
    commit = _commit_trunk_ci(repository=repository)
    _git(
        repository=repository,
        arguments=[GIT_PUSH, support.ORIGIN_REMOTE, repository.default_branch, TAGS_PREFIX + FIRST_TAG],
        authenticated=True,
    )
    logger.info("Pushed %s at %s and %s", repository.default_branch, commit, FIRST_TAG)
    _await_trunk_run(repository=repository, commit=commit)
    draft = tool.draft_notes(root=repository.clone, tag=CHECKED_TAG, commit=commit, git_options=list(git_options))
    assert draft == DRAFT, f"draft_notes for {CHECKED_TAG} at {commit} answered {draft!r}, not {DRAFT!r}"
    for tag in (CHECKED_TAG, MISNAMED_TAG):
        _annotate(repository=repository, tag=tag, commit=commit, message=draft)
    _git(
        repository=repository,
        arguments=[GIT_PUSH, support.ORIGIN_REMOTE, TAGS_PREFIX + CHECKED_TAG, TAGS_PREFIX + MISNAMED_TAG],
        authenticated=True,
    )
    tags_before = _tag_listing(repository=repository)
    missing = [tag for tag in (FIRST_TAG, CHECKED_TAG, MISNAMED_TAG) if TAGS_PREFIX + tag not in tags_before]
    assert not missing, f"the repository lists no tag {missing} after the pushes: {tags_before}"
    forge = CountingForge(wrapper=repository.wrapper)
    published = _publish(tool=tool, repository=repository, git_options=git_options, tag=CHECKED_TAG, forge=forge)
    assert isinstance(published, str), f"publish_release of {CHECKED_TAG} answered {published!r}, not a URL"
    logger.info("Published %s: %s, after the calls %s", CHECKED_TAG, published, forge.calls)
    _await(
        read=lambda: _release_records(repository=repository),
        settled=lambda value: any(record[1] == CHECKED_TAG for record in value),
        awaited=f"the releases listing the release of {CHECKED_TAG}",
        deadline_seconds=LISTING_DEADLINE_SECONDS,
        pause_seconds=LISTING_PAUSE_SECONDS,
    )
    return ReleaseCheck(
        repository=repository,
        tool=tool,
        git_options=git_options,
        commit=commit,
        published_url=published,
        first_forge=forge,
        tags_before=tags_before,
    )


@pytest.fixture(scope="module")
def release_check(worker_id: str) -> Iterator[ReleaseCheck]:
    """This module's own repository and what design D12 sets up in it, the first publish included; afterwards
    ``provision`` deletes the repository and removes the workspace.

    ``worker_id`` is xdist's fixture: any value but ``master`` raises ``ForgeSetupError`` before anything is created.
    The tool is loaded before the workspace exists, so a tool that cannot be loaded creates nothing. The workspace is a
    fresh ``tempfile.mkdtemp`` directory; ``provision`` creates ``<workspace>/clone``, to which both runners are bound.
    """
    support = _support()
    support.refuse_distributed_run(worker_id=worker_id)
    tool = _load_tool()
    workspace = Path(tempfile.mkdtemp(prefix=WORKSPACE_PREFIX))
    clone = workspace / support.CLONE_DIRECTORY
    with support.provision(
        checkout=support.CHECKOUT,
        workspace=workspace,
        wrapper=support.SubprocessWrapperRunner(directory=clone),
        git=support.SubprocessGitRunner(clone=clone),
    ) as repository:
        yield _set_up(repository=repository, tool=tool)


# ---------------------------------------------------------------------------------------------------------------------
# The tests
# ---------------------------------------------------------------------------------------------------------------------


def _refused_publish(*, check: ReleaseCheck, tag: str, refusal: Any) -> Tuple[BaseException, CountingForge]:
    """``publish_release`` of ``tag`` with a fresh ``CountingForge``, asserted to raise ``refusal``; answers the raised
    refusal and the adapter."""
    forge = CountingForge(wrapper=check.repository.wrapper)
    with pytest.raises(expected_exception=refusal) as raised:
        _publish(tool=check.tool, repository=check.repository, git_options=check.git_options, tag=tag, forge=forge)
    logger.info("publish_release of %s refused: %s, after the calls %s", tag, raised.value, forge.calls)
    return raised.value, forge


def test_a_checked_tag_is_published_once(release_check: ReleaseCheck) -> None:
    """AC-1.3, AC-1.4, AC-2.1, AC-3.2 to AC-3.5: the first publish of ``v2026.01.02`` made exactly one release, named
    and bodied as the tag, not a draft, at the URL it answered, with one create call and no tag created or moved."""
    check = release_check
    releases = _releases(repository=check.repository)
    assert len(releases) == 1, f"the repository lists {len(releases)} releases, not one: {releases}"
    expected = {
        FIELD_TAG_NAME: CHECKED_TAG,
        FIELD_NAME: CHECKED_TAG,
        FIELD_DRAFT: False,
        FIELD_BODY: PUBLISHED_BODY,
        FIELD_HTML_URL: check.published_url,
    }
    found = {field: releases[0].get(field) for field in expected}
    assert found == expected, f"the release reads {found}, not {expected}"
    created = check.first_forge.count(operation=OPERATION_CREATE_RELEASE)
    assert created == 1, (
        f"the first publish sent {created} `{OPERATION_CREATE_RELEASE}` calls, not one: {check.first_forge.calls}"
    )
    tags = _tag_listing(repository=check.repository)
    assert tags == dict(check.tags_before), (
        f"the repository's tags changed with the publish: {dict(check.tags_before)} before, {tags} after"
    )


def test_a_second_publish_changes_nothing(release_check: ReleaseCheck) -> None:
    """AC-2.2: a second publish of ``v2026.01.02`` is refused because its release exists, naming the release, sends no
    create call, and leaves the releases and the tags as they were."""
    check = release_check
    releases = _release_records(repository=check.repository)
    tags = _tag_listing(repository=check.repository)
    existing = [record[0] for record in releases if record[1] == CHECKED_TAG]
    assert existing, f"the repository lists no release of {CHECKED_TAG} before the second publish: {releases}"
    error, forge = _refused_publish(check=check, tag=CHECKED_TAG, refusal=check.tool.RefusedReleaseExistsError)
    text = _refusal_text(error=error)
    unnamed = [release_id for release_id in existing if str(release_id) not in text]
    assert not unnamed, f"the refusal names no release {unnamed} of {CHECKED_TAG}: {text!r}"
    created = forge.count(operation=OPERATION_CREATE_RELEASE)
    assert created == 0, f"the second publish sent {created} `{OPERATION_CREATE_RELEASE}` calls: {forge.calls}"
    after = _release_records(repository=check.repository)
    assert after == releases, f"the releases changed with the second publish: {releases} before, {after} after"
    tags_after = _tag_listing(repository=check.repository)
    assert tags_after == tags, f"the tags changed with the second publish: {tags} before, {tags_after} after"


def test_a_misnamed_tag_publishes_nothing(release_check: ReleaseCheck) -> None:
    """AC-1.2: the publish of the pushed ``v2026.1.3``, no release tag, is refused before any forge call, and the
    releases are as they were."""
    check = release_check
    releases = _release_records(repository=check.repository)
    _, forge = _refused_publish(check=check, tag=MISNAMED_TAG, refusal=check.tool.RefusedTagNameError)
    assert forge.calls == [], f"the publish of {MISNAMED_TAG} sent forge calls before its refusal: {forge.calls}"
    after = _release_records(repository=check.repository)
    assert after == releases, f"the releases changed with the publish of {MISNAMED_TAG}: {releases} before, {after}"


def test_a_tag_without_trunk_ci_publishes_nothing(release_check: ReleaseCheck) -> None:
    """AC-1.4: the publish of ``v2026.01.01``, on the seed commit no ``ci.yml`` run built, is refused naming that no
    run is listed, after one runs listing and no create call, and the releases are as they were."""
    check = release_check
    releases = _release_records(repository=check.repository)
    error, forge = _refused_publish(check=check, tag=FIRST_TAG, refusal=check.tool.RefusedTrunkCiError)
    text = _refusal_text(error=error)
    assert NO_RUN_LISTED.search(string=text), (
        f"the refusal of {FIRST_TAG} does not name that no run is listed: {text!r}"
    )
    listings = forge.count(operation=OPERATION_LIST_RUNS)
    assert listings == 1, f"the publish of {FIRST_TAG} sent {listings} `{OPERATION_LIST_RUNS}` calls: {forge.calls}"
    created = forge.count(operation=OPERATION_CREATE_RELEASE)
    assert created == 0, f"the publish of {FIRST_TAG} sent {created} `{OPERATION_CREATE_RELEASE}` calls: {forge.calls}"
    after = _release_records(repository=check.repository)
    assert after == releases, f"the releases changed with the publish of {FIRST_TAG}: {releases} before, {after}"
