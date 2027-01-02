"""The forge suite's support logic (S): ``test/forge/ephemeral.py`` exercised in the default collection.

``test/forge/`` is the forge suite, run only by its own command (``python scripts/run_tests.py --workers 1
test/forge``) against github.com. What its support module decides without the forge is proven here: the refusal of a
distributed run, the per-command credential helper git authenticates with, where the test credential file is found,
and the CI step's write of it; the run id and the repository name it gives (D4); the marker on every product-wrapper
invocation (D10); the teardown guard and the leftover sweep (D9); and the provision around them, its steps in order, the
test credential's refusals, the token written only to the clone, the refusal of a repository created other than private
and the stop of a run whose listing fails (D3 "The clone", D8, D9), and the workspace removal's retries. Only local git
runs (``git init``, ``git worktree add``, ``git credential fill``, ``git remote add``, ``git config``), in checkouts
under pytest's ``tmp_path``, and this interpreter, which ``_invoke_together`` starts in directories under it to write
their path (issue #93 DL-019); the wrapper runner's ``subprocess.run`` is replaced by a recorder, and the teardown and
the sweep are given ``RecordingWrapperRunner``, a ``WrapperRunner`` that records each argv and answers it from the
test's script. A provision is also given ``ScriptedGitRunner``, a ``GitRunner`` that records each argv, hands ``init``
and ``remote`` to real local git in the clone and answers the rest (``fetch``, ``checkout``, the seed's reads) from the
script without a process. ``remove_tree`` meets stand-ins for the ``shutil`` and ``time`` of ``ephemeral.py``, which
refuse a removal and note a pause without waiting. For issue #101 (D9 "Concurrency"), ``_invoke_together`` and
``SubprocessWrapperRunner.run_together`` meet ``_PopenRecorder``, a ``subprocess.Popen`` that records each start, wait,
kill and answer in one timeline and starts no process; so does ``_invoke_together`` given one working directory per
process (issue #93 AC-10.1, DL-019). No test opens a connection or needs a test credential file (UB-1).

For issue #215, ``create_pull_request``, ``create_issue`` and the teardown's ``delete_ephemeral`` meet a scripted GitHub
5xx through ``RecordingWrapperRunner`` (``_ServerErrorScript``), each refusal's standard error the ``ERROR:`` line the
product wrapper's ``_run_command`` writes from ``transport._failed``'s message, and ``_NotedPauses`` in place of the
``time`` of ``ephemeral.py``: the read-back before anything else, the one it lists answered, the resend, the bound and
its error, a 404 counted as deleted, and a 4xx raised on its first answer.

For issue #236 (AC-5, UB-4), ``create_ephemeral`` meets the same scripted 5xx, keyed by ``call``'s operation id
(``_OperationServerErrorScript``), since its creation ``call repos/create-in-org`` and its read-back ``call
repos/list-for-org`` share the command: the read-back before anything else, the repository of its name answered beside
its claims place, the resend, a resend's 422 read back once more, a listed repository that is not private refused with
its record kept, and a first 422 raised with no read-back.

``ephemeral.py`` is loaded by path from inside each test body through ``_ephemeral``, never at import and never in a
fixture, and nothing at this module's level names one of its symbols: this file collects whatever ``ephemeral.py``
holds, and a test whose symbol does not exist yet fails in its own body (``_require``). The test doubles are built from
the loaded module the same way, inside a helper a test body calls. ``test/forge/write_credential.py``, the CI step's
command, is loaded the same way, through ``_credential_step`` from inside the one test that runs its ``main``, and the
``SFF_TEST_TOKEN`` that ``main`` reads is set or removed only through that test's ``monkeypatch``. The product
wrapper, whose marker and origin pattern are the oracles of D10 and D4, is loaded by path for the test that reads it,
and its directory is on ``sys.path`` only until that test ends.

Run: ``python scripts/run_tests.py test/test_forge_support.py`` (needs git on PATH).
"""

from __future__ import annotations

import builtins
import importlib.util
import inspect
import io
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlencode

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parents[1]
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
#: The fixed ``sys.modules`` key of the by-path load; its dataclasses resolve their module through it.
EPHEMERAL_MODULE = "forge_ephemeral"

CREDENTIALS_DIRECTORY = "credentials"
TEST_CREDENTIAL_NAME = "github-sff-testing-pat.txt"
CLONE_CREDENTIAL_NAME = "github-pat.txt"
LINE_END = "\n"
WINDOWS_LINE_END = "\r\n"
TEXT_ENCODING = "utf-8"

# D1: xdist's ``worker_id`` fixture is ``master`` when xdist does not distribute, ``gw<n>`` in a worker.
DISTRIBUTED_WORKER_ID = "gw0"
CONTROLLER_WORKER_ID = "master"
SINGLE_WORKER_OPTION = "--workers 1"

# D3: the helper options, and what ``git credential fill`` is asked and answers.
CONFIG_OPTION = "-c"
HELPER_RESET = "credential.helper="
GITHUB_HELPER_PREFIX = "credential.https://github.com.helper=!"
HELPER_OPTION_COUNT = 4
CREDENTIAL_REQUEST = "protocol=https\nhost=github.com\n\n"
FIELD_SEPARATOR = "="
USER_FIELD = "username"
TOKEN_FIELD = "password"
ACCESS_TOKEN_USERNAME = "x-access-token"
DECOY_VALUE = "decoy"
#: A helper configured before D3's options, as a config file's would be; the reset must keep git from asking it.
DECOY_HELPER = f"!f() {{ printf '{USER_FIELD}={DECOY_VALUE}\\n{TOKEN_FIELD}={DECOY_VALUE}\\n'; }}; f"

# D8: the CI step's refusal of an empty secret.
UNAVAILABLE_TOKEN_MESSAGE = "the secret SFF_TEST_TOKEN is unavailable to this run"
# D8 "CI": the CI step's command, loaded by path as ``ephemeral.py`` is, the one environment variable its ``main``
# reads, and the exit codes ``main`` returns.
WRITE_CREDENTIAL_PATH = ROOT / "test" / "forge" / "write_credential.py"
WRITE_CREDENTIAL_MODULE = "forge_write_credential"
SECRET_VARIABLE = "SFF_TEST_TOKEN"  # pragma: allowlist secret
STEP_WROTE = 0
STEP_REFUSED = 1

GIT = "git"
GIT_EXIT_OK = 0
GIT_TIMEOUT_SECONDS = 60
#: Commits in the scratch checkouts: a runner has no global identity, and no signing key is asked for.
COMMIT_IDENTITY = (
    CONFIG_OPTION,
    "user.name=Forge Support Test",
    CONFIG_OPTION,
    "user.email=forge-support-test@example.invalid",
    CONFIG_OPTION,
    "commit.gpgSign=false",
)

# The product wrapper, loaded by path for the constants its guard and ``_detect_repo`` read (D2, D4).
PRODUCT_SCRIPTS = ROOT / "src" / "payload" / "scripts"
PRODUCT_WRAPPER_PATH = PRODUCT_SCRIPTS / "github_wrapper.py"
PRODUCT_WRAPPER_MODULE = "forge_support_product_wrapper"

# D4, D5: the test organization, the ephemeral name's prefix, and the run id's form and its origin URL (D3).
TEST_ORGANIZATION = "bestehorn-sff-test"
EPHEMERAL_PREFIX = "sff-test-"
RUN_ID_PATTERN = re.compile(r"([0-9]{14})-([0-9a-f]{32})")
RUN_ID_TIME_FORMAT = "%Y%m%d%H%M%S"
RUN_ID_SAMPLES = 64
UUID_VERSION = 4
ORIGIN_URL = "https://github.com/{owner}/{name}.git"
DEFAULT_BRANCH = "main"

# D10: what ``SubprocessWrapperRunner`` passes ``subprocess.run``.
INTERPRETER_OPTION = "-X"
MARKER_ARGV_LENGTH = 4
ARGV_KEYWORD = "args"
ENV_KEYWORD = "env"
CWD_KEYWORD = "cwd"
SHELL_KEYWORD = "shell"
RUN_ATTRIBUTE = "run"

# D9: the records the teardown and the sweep send.
CALL_SUBCOMMAND = "call"
DELETE_OPERATION = "repos/delete"
LIST_OPERATION = "repos/list-for-org"
PATH_OPTION = "--path"
OWNER_PARAMETER = "owner"
REPO_PARAMETER = "repo"
ORG_PARAMETER = "org"
LISTING_ARGUMENTS = (CALL_SUBCOMMAND, LIST_OPERATION, PATH_OPTION, f"{ORG_PARAMETER}={TEST_ORGANIZATION}")
#: A listed repository's fields (docs.github.com "List organization repositories"), and its ``created_at`` form.
FIELD_NAME = "name"
FIELD_FULL_NAME = "full_name"
FIELD_OWNER = "owner"
FIELD_LOGIN = "login"
FIELD_PRIVATE = "private"
FIELD_CREATED_AT = "created_at"
CREATED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
ONE_DAY = timedelta(days=1)
ONE_SECOND = timedelta(seconds=1)
LONG_AGO = timedelta(days=30)
SWEEP_NOW = datetime(year=2026, month=11, day=12, hour=12, tzinfo=timezone.utc)
#: The product wrapper's exit on a ``GitHubAPIError`` and the ``ERROR:`` line it writes (``transport._http_failure``).
WRAPPER_API_FAILURE = 1
HTTP_FAILURE = "ERROR: GitHub API DELETE https://api.github.com/repos/{full_name} failed: HTTP {status}"
NOT_FOUND_STATUS = 404
FORBIDDEN_STATUS = 403
OTHER_OWNER = "Bestehorn"
UNPREFIXED_NAME = "SoftwareFactoryFramework"

# The symbols each test needs of ``ephemeral.py`` (D4, D9, D10).
RUNNER_SYMBOLS = ("WrapperRunner", "Invocation")
RUN_ID_SYMBOLS = ("new_run_id", "ephemeral_name", "TEST_ORGANIZATION")
SUBPROCESS_RUNNER_SYMBOLS = (*RUNNER_SYMBOLS, "SubprocessWrapperRunner", "PRODUCT_WRAPPER")
TEARDOWN_SYMBOLS = (*RUNNER_SYMBOLS, "CreatedRepository", "delete_ephemeral")
SWEEP_SYMBOLS = (
    *RUNNER_SYMBOLS,
    "RepositoryRecord",
    "LEFTOVER_AGE",
    "is_leftover",
    "select_leftovers",
    "sweep_leftovers",
    "delete_leftover",
)

# AC-3.1, AC-3.2: the property's listings. Each drawn repository's owner, prefix and age side are drawn first, so the
# expected deletions follow from the draw and never from the code under test.
OTHER_OWNERS = (OTHER_OWNER, "octocat", "sff-test", "bestehorn-sff-test-archive")
NAME_SUFFIXES = st.from_regex(regex=r"[a-z0-9][a-z0-9-]{0,24}", fullmatch=True)
#: Names without the prefix, among them near misses (``sff-testing``, ``sff_test-1``, the prefix after the start).
UNPREFIXED_NAMES = st.from_regex(
    regex=r"(?:sff-test|sff_test-|test-sff-test-|x)?[a-z0-9][a-z0-9-]{0,24}", fullmatch=True
).filter(lambda name: not name.startswith(EPHEMERAL_PREFIX))
#: Ages in seconds at the sweep: a day or less (an hour in the future included) is kept, more than a day is deleted.
DAY_SECONDS = 86400
YOUNG_AGES = st.integers(min_value=-3600, max_value=DAY_SECONDS)
OLD_AGES = st.integers(min_value=DAY_SECONDS + 1, max_value=DAY_SECONDS * 400)
#: Whole seconds, as ``created_at`` is, so a drawn age is exactly the difference the sweep computes.
SWEEP_MOMENTS = st.datetimes(
    min_value=datetime(year=2024, month=1, day=1),
    max_value=datetime(year=2035, month=12, day=31),
    timezones=st.just(value=timezone.utc),
).map(lambda moment: moment.replace(microsecond=0))
MAX_LISTING = 12
SWEEP_EXAMPLES = 60


def _load_by_path(*, path: Path, name: str, description: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` once per process and reused while ``sys.modules`` holds
    it; it is registered there before it runs, so its dataclasses resolve their module.

    Called from inside a test body, so a missing file fails that test with this assertion, never the collection.
    """
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    assert path.is_file(), f"{description} {path.relative_to(ROOT).as_posix()} does not exist"
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _ephemeral() -> ModuleType:
    """``test/forge/ephemeral.py``, the forge suite's support module, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=EPHEMERAL_PATH, name=EPHEMERAL_MODULE, description="the forge suite's support module")


def _credential_step() -> ModuleType:
    """``test/forge/write_credential.py``, the CI step's command, loaded by path (``_load_by_path``)."""
    return _load_by_path(path=WRITE_CREDENTIAL_PATH, name=WRITE_CREDENTIAL_MODULE, description="the CI step's command")


def _git(*, arguments: Sequence[str], cwd: Path, request: str = "") -> subprocess.CompletedProcess[str]:
    """Runs local git with ``request`` as its standard input; any exit but 0 fails the test with git's stderr."""
    result = subprocess.run(
        args=[GIT, *arguments],
        cwd=cwd,
        input=request,
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    assert result.returncode == GIT_EXIT_OK, (
        f"`git {' '.join(arguments)}` exited {result.returncode}: {result.stderr.strip()}"
    )
    return result


def _init_checkout(*, path: Path) -> None:
    """A ``git init`` checkout at ``path`` with one empty commit, so a worktree can be added from it."""
    path.mkdir(parents=True)
    _git(arguments=["init", "--quiet"], cwd=path)
    _git(arguments=[*COMMIT_IDENTITY, "commit", "--allow-empty", "--quiet", "--message", "seed"], cwd=path)


def _new_token(*, label: str) -> str:
    """A token no other file of the test holds."""
    return f"{label}-{uuid.uuid4().hex}"


def _write_credential(*, directory: Path, name: str, token: str) -> Path:
    """``directory/credentials/<name>`` holding ``token`` and a line end; returns its path."""
    path = directory / CREDENTIALS_DIRECTORY / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=(token + LINE_END).encode(encoding=TEXT_ENCODING))
    return path


def _answer_fields(*, text: str) -> Dict[str, str]:
    """The ``key=value`` lines of a ``git credential fill`` answer."""
    fields: Dict[str, str] = {}
    for line in text.splitlines():
        key, _, value = line.partition(FIELD_SEPARATOR)
        if key:
            fields[key] = value
    return fields


def _tree(*, root: Path) -> List[str]:
    """Every file and directory under ``root``, relative and in forward-slash form, sorted."""
    return sorted(path.relative_to(root).as_posix() for path in root.rglob(pattern="*"))


def _assert_found(*, found: object, expected: Path) -> None:
    assert isinstance(found, Path), f"find_test_credential returned {found!r}, not a Path"
    assert found.is_file(), f"find_test_credential returned {found}, which is not a file"
    assert found.samefile(other_path=expected), f"find_test_credential returned {found}, not {expected}"


def _names_one_of(*, message: str, paths: Sequence[Path]) -> bool:
    """Whether ``message`` holds one of ``paths`` (equivalent spellings of one file), native or forward-slash."""
    return any(form in message for path in paths for form in (str(path), path.as_posix()))


def test_a_distributed_run_is_refused() -> None:
    """AC-1.1: a session fixture runs once per xdist worker, so any worker id but ``master`` is refused."""
    forge = _ephemeral()
    assert issubclass(forge.ForgeSetupError, forge.ForgeSuiteError), "ForgeSetupError is a ForgeSuiteError (D10)"
    with pytest.raises(expected_exception=forge.ForgeSetupError) as refused:
        forge.refuse_distributed_run(worker_id=DISTRIBUTED_WORKER_ID)
    assert SINGLE_WORKER_OPTION in str(refused.value), f"the refusal does not say to run with {SINGLE_WORKER_OPTION}"
    assert forge.refuse_distributed_run(worker_id=CONTROLLER_WORKER_ID) is None


def test_the_credential_helper_answers_git_with_the_clone_token(tmp_path: Path) -> None:
    """AC-6.3 (D3): git, given the helper options, answers ``x-access-token`` and the clone file's token, though a
    helper is configured before them; no option holds the token; a clone path holding ``'`` is refused."""
    forge = _ephemeral()
    clone = tmp_path / "clone with space"
    token = _new_token(label="clone")
    _write_credential(directory=clone, name=CLONE_CREDENTIAL_NAME, token=token)

    options = list(forge.credential_helper_arguments(clone=clone))
    assert len(options) == HELPER_OPTION_COUNT and options[:3] == [CONFIG_OPTION, HELPER_RESET, CONFIG_OPTION], (
        f"the options are not the helper reset then the github.com helper: {options}"
    )
    assert options[3].startswith(GITHUB_HELPER_PREFIX), f"the second option is no github.com shell helper: {options}"
    assert not [option for option in options if token in option], "a helper option holds the clone's token"

    answer = _git(
        arguments=[CONFIG_OPTION, f"credential.helper={DECOY_HELPER}", *options, "credential", "fill"],
        cwd=tmp_path,
        request=CREDENTIAL_REQUEST,
    )
    fields = _answer_fields(text=answer.stdout)
    assert fields.get(USER_FIELD) == ACCESS_TOKEN_USERNAME, f"git answered the user {fields.get(USER_FIELD)!r}"
    # Compared into a bool first: pytest's introspection would print an answered password, which, were a configured
    # helper asked, is a real credential.
    answered_the_clone_token = fields.get(TOKEN_FIELD) == token
    assert answered_the_clone_token, "git did not answer the clone file's token"

    quoted = tmp_path / "the clone's directory"
    _write_credential(directory=quoted, name=CLONE_CREDENTIAL_NAME, token=_new_token(label="quoted"))
    with pytest.raises(expected_exception=forge.ForgeSetupError):
        forge.credential_helper_arguments(clone=quoted)


def test_the_test_credential_is_found_in_the_checkout_or_its_main_tree(tmp_path: Path) -> None:
    """AC-6.1 (D8): the checkout's own test credential file, else a linked worktree's main working tree's; with
    neither, the refusal names both paths."""
    forge = _ephemeral()
    main_tree = tmp_path / "main tree"
    _init_checkout(path=main_tree)
    main_credential = _write_credential(directory=main_tree, name=TEST_CREDENTIAL_NAME, token=_new_token(label="main"))
    _assert_found(found=forge.find_test_credential(checkout=main_tree), expected=main_credential)

    linked_tree = tmp_path / "linked tree"
    _git(arguments=["worktree", "add", "--detach", "--quiet", str(linked_tree)], cwd=main_tree)
    linked_credential = linked_tree / CREDENTIALS_DIRECTORY / TEST_CREDENTIAL_NAME
    assert not linked_credential.exists(), f"the new worktree already holds {linked_credential}"
    _assert_found(found=forge.find_test_credential(checkout=linked_tree), expected=main_credential)

    _write_credential(directory=linked_tree, name=TEST_CREDENTIAL_NAME, token=_new_token(label="linked"))
    _assert_found(found=forge.find_test_credential(checkout=linked_tree), expected=linked_credential)

    common_dir = _git(arguments=["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=linked_tree)
    main_credential_by_git = Path(common_dir.stdout.strip()).parent / CREDENTIALS_DIRECTORY / TEST_CREDENTIAL_NAME
    linked_credential.unlink()
    main_credential.unlink()
    with pytest.raises(expected_exception=forge.ForgeSetupError) as refused:
        forge.find_test_credential(checkout=linked_tree)
    message = str(refused.value)
    assert _names_one_of(message=message, paths=(linked_credential,)), (
        f"the refusal does not name {linked_credential}: {message}"
    )
    assert _names_one_of(message=message, paths=(main_credential, main_credential_by_git)), (
        f"the refusal does not name {main_credential}: {message}"
    )


def test_a_missing_secret_fails_the_credential_step(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3 (D5, D8 "CI"): an empty secret is refused and nothing is written; a token is written followed by a line
    end, as the checkout's test credential file. ``write_credential.main``, the CI step's command, given
    ``SFF_TEST_TOKEN`` unset or empty, logs the refusal, writes nothing and returns 1; given a token, it writes the
    checkout's test credential file and returns 0."""
    forge = _ephemeral()
    checkout = tmp_path / "checkout"
    (checkout / CREDENTIALS_DIRECTORY).mkdir(parents=True)
    before = _tree(root=checkout)

    with pytest.raises(expected_exception=forge.ForgeSetupError) as refused:
        forge.write_test_credential(token="", checkout=checkout)
    assert UNAVAILABLE_TOKEN_MESSAGE in str(refused.value), f"the refusal says: {refused.value}"
    assert _tree(root=checkout) == before, "the refused write left a file in the checkout"

    token = _new_token(label="ci")
    forge.write_test_credential(token=token, checkout=checkout)
    written = checkout / CREDENTIALS_DIRECTORY / TEST_CREDENTIAL_NAME
    assert _tree(root=checkout) == sorted([*before, written.relative_to(checkout).as_posix()]), (
        "the write touched another file than the test credential file"
    )
    assert written.read_bytes() in (
        (token + LINE_END).encode(encoding=TEXT_ENCODING),
        (token + WINDOWS_LINE_END).encode(encoding=TEXT_ENCODING),
    ), "the test credential file does not hold the token followed by a line end"

    _assert_the_credential_step_judges_the_secret(
        step=_credential_step(), checkout=tmp_path / "ci step checkout", monkeypatch=monkeypatch, caplog=caplog
    )


def _assert_the_credential_step_judges_the_secret(
    *, step: ModuleType, checkout: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AC-5.3 (D5, D8 "CI"): ``step.main(checkout=checkout)`` with ``SFF_TEST_TOKEN`` removed, then empty, logs the
    refusal, returns 1 and leaves ``checkout`` as it was; with a token, it writes the token and a line end as the
    checkout's test credential file, touches no other file, logs no record holding the token and returns 0."""
    (checkout / CREDENTIALS_DIRECTORY).mkdir(parents=True)
    before = _tree(root=checkout)
    caplog.set_level(level=logging.DEBUG)

    for unavailable in (None, ""):
        if unavailable is None:
            monkeypatch.delenv(name=SECRET_VARIABLE, raising=False)
        else:
            monkeypatch.setenv(name=SECRET_VARIABLE, value=unavailable)
        state = "unset" if unavailable is None else "empty"
        caplog.clear()
        exit_code = step.main(checkout=checkout)
        assert exit_code == STEP_REFUSED, f"main returned {exit_code!r} with {SECRET_VARIABLE} {state}, not 1"
        refusals = [record for record in caplog.records if UNAVAILABLE_TOKEN_MESSAGE in record.getMessage()]
        assert refusals, (
            f"main logged no record saying {UNAVAILABLE_TOKEN_MESSAGE!r} with {SECRET_VARIABLE} {state}: "
            f"{caplog.messages}"
        )
        assert _tree(root=checkout) == before, f"main left a file in the checkout with {SECRET_VARIABLE} {state}"

    token = _new_token(label="ci-step")
    monkeypatch.setenv(name=SECRET_VARIABLE, value=token)
    caplog.clear()
    exit_code = step.main(checkout=checkout)
    assert exit_code == STEP_WROTE, f"main returned {exit_code!r} with a token in {SECRET_VARIABLE}, not 0"
    written = checkout / CREDENTIALS_DIRECTORY / TEST_CREDENTIAL_NAME
    assert _tree(root=checkout) == sorted([*before, written.relative_to(checkout).as_posix()]), (
        "main touched another file than the checkout's test credential file"
    )
    assert written.read_bytes() in (
        (token + LINE_END).encode(encoding=TEXT_ENCODING),
        (token + WINDOWS_LINE_END).encode(encoding=TEXT_ENCODING),
    ), "main's test credential file does not hold the token followed by a line end"
    assert token not in caplog.text, "a record main logged holds the token"


# ---------------------------------------------------------------------------------------------------------------------
# The runners, the run id and the two deletion paths (D4, D9, D10)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Answer:
    """What a scripted product-wrapper invocation answers: its exit code, standard output and standard error."""

    returncode: int
    stdout: str = ""
    stderr: str = ""


SUCCESS = _Answer(returncode=0)


@dataclass(frozen=True)
class _SubprocessCall:
    """One call of the replaced ``subprocess.run``: its positional and keyword arguments, as given."""

    positional: Tuple[Any, ...]
    keywords: Dict[str, Any]

    def argv(self) -> List[str]:
        """The argv the call starts, each part as text; a call given none, or given a command string, fails the test."""
        given = self.keywords.get(ARGV_KEYWORD, self.positional[0] if self.positional else None)
        assert given is not None, f"subprocess.run received no argv: {self}"
        assert not isinstance(given, (str, bytes)), f"subprocess.run received a command string, not a list: {given!r}"
        return [str(part) for part in given]


@dataclass(frozen=True)
class _ListedRepository:
    """One repository of a drawn listing, with the three properties the expected deletions are computed from."""

    owner: str
    name: str
    age_seconds: int
    leftover: bool


def _listed_repository(
    *,
    in_organization: bool,
    prefixed: bool,
    old: bool,
    other_owner: str,
    suffix: str,
    unprefixed_name: str,
    young_age: int,
    old_age: int,
) -> _ListedRepository:
    """A listed repository built from its drawn owner side, prefix side and age side; it is a leftover exactly when it
    is the test organization's, its name has the prefix, and it is more than a day old (AC-3.1, AC-3.2)."""
    return _ListedRepository(
        owner=TEST_ORGANIZATION if in_organization else other_owner,
        name=EPHEMERAL_PREFIX + suffix if prefixed else unprefixed_name,
        age_seconds=old_age if old else young_age,
        leftover=in_organization and prefixed and old,
    )


LISTED_REPOSITORIES = st.builds(
    _listed_repository,
    in_organization=st.booleans(),
    prefixed=st.booleans(),
    old=st.booleans(),
    other_owner=st.sampled_from(elements=OTHER_OWNERS),
    suffix=NAME_SUFFIXES,
    unprefixed_name=UNPREFIXED_NAMES,
    young_age=YOUNG_AGES,
    old_age=OLD_AGES,
)
LISTINGS = st.lists(
    elements=LISTED_REPOSITORIES,
    max_size=MAX_LISTING,
    unique_by=lambda repository: (repository.owner, repository.name),
)


def _require(*, module: ModuleType, names: Sequence[str]) -> None:
    """Fails the calling test on this assertion while ``ephemeral.py`` lacks one of ``names``."""
    missing = [name for name in names if not hasattr(module, name)]
    assert not missing, f"the forge suite's support module defines no {', '.join(missing)}"


def _product_wrapper(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """``src/payload/scripts/github_wrapper.py``, loaded by path as a fresh module, for the constants its guard and
    ``_detect_repo`` read; its directory is first on ``sys.path``, and the module in ``sys.modules``, until the test
    ends."""
    assert PRODUCT_WRAPPER_PATH.is_file(), f"the product wrapper {PRODUCT_WRAPPER_PATH} does not exist"
    monkeypatch.syspath_prepend(path=str(PRODUCT_SCRIPTS))
    spec = importlib.util.spec_from_file_location(name=PRODUCT_WRAPPER_MODULE, location=PRODUCT_WRAPPER_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {PRODUCT_WRAPPER_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=PRODUCT_WRAPPER_MODULE, value=module)
    spec.loader.exec_module(module=module)
    return module


def _recording_runner(*, forge: ModuleType, script: Callable[..., _Answer]) -> Any:
    """A ``RecordingWrapperRunner``, the loaded module's ``WrapperRunner`` double: it records each argv in
    ``recorded`` and answers it with ``script(arguments=<the argv>)`` as an ``Invocation``; no process starts."""
    _require(module=forge, names=RUNNER_SYMBOLS)
    wrapper_runner: Any = forge.WrapperRunner

    class RecordingWrapperRunner(wrapper_runner):
        """Records each product-wrapper argv and answers it from the test's script."""

        def __init__(self) -> None:
            self.recorded: List[List[str]] = []

        def run(self, *, arguments: Sequence[str]) -> Any:
            argv = [str(part) for part in arguments]
            self.recorded.append(argv)
            answer = script(arguments=argv)
            return forge.Invocation(returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr)

    return RecordingWrapperRunner()


def _answer_every_invocation(*, answer: _Answer) -> Callable[..., _Answer]:
    """A script that answers every invocation with ``answer``."""

    def script(*, arguments: List[str]) -> _Answer:
        return answer

    return script


def _refuse_every_invocation(*, arguments: List[str]) -> _Answer:
    """A script for a runner that may be sent nothing: any invocation fails the test."""
    raise AssertionError(f"the product wrapper was invoked where nothing may be sent: {arguments}")


def _listing_item(*, owner: str, name: str, created_at: datetime) -> Dict[str, Any]:
    """One item of ``call repos/list-for-org``'s printed array, as GitHub lists a repository."""
    return {
        FIELD_NAME: name,
        FIELD_FULL_NAME: f"{owner}/{name}",
        FIELD_OWNER: {FIELD_LOGIN: owner},
        FIELD_PRIVATE: True,
        FIELD_CREATED_AT: created_at.strftime(CREATED_AT_FORMAT),
    }


def _sweep_script(*, items: Sequence[Dict[str, Any]], deletion: _Answer) -> Callable[..., _Answer]:
    """A script answering D9's listing with ``items`` printed as ``call`` prints a list, and every ``call
    repos/delete`` with ``deletion``; any other invocation fails the test."""
    listing = _Answer(returncode=0, stdout=json.dumps(obj=list(items), indent=2) + LINE_END)

    def script(*, arguments: List[str]) -> _Answer:
        if arguments == list(LISTING_ARGUMENTS):
            return listing
        if arguments[:2] == [CALL_SUBCOMMAND, DELETE_OPERATION]:
            return deletion
        raise AssertionError(f"the sweep sent an invocation the test scripted no answer for: {arguments}")

    return script


def _deletion(*, owner: str, name: str) -> List[str]:
    """D9's ``call repos/delete`` of ``owner/name``."""
    return [
        CALL_SUBCOMMAND,
        DELETE_OPERATION,
        PATH_OPTION,
        f"{OWNER_PARAMETER}={owner}",
        PATH_OPTION,
        f"{REPO_PARAMETER}={name}",
    ]


def _http_failure(*, full_name: str, status: int) -> _Answer:
    """The product wrapper's answer to a deletion GitHub refused with ``status``: exit 1 and its ``ERROR:`` line."""
    return _Answer(returncode=WRAPPER_API_FAILURE, stderr=HTTP_FAILURE.format(full_name=full_name, status=status))


def _run_id() -> str:
    """A run id of D4's form, made by the test: the UTC time, ``-``, a fresh ``uuid4`` hex."""
    return f"{datetime.now(tz=timezone.utc).strftime(RUN_ID_TIME_FORMAT)}-{uuid.uuid4().hex}"


def _fake_subprocess_run(*, calls: List[_SubprocessCall], answers: Sequence[_Answer]) -> Callable[..., Any]:
    """A ``subprocess.run`` that records each call in ``calls`` and answers the calls with ``answers`` in turn."""
    pending = list(answers)

    def run(*positional: Any, **keywords: Any) -> subprocess.CompletedProcess[str]:
        call = _SubprocessCall(positional=positional, keywords=dict(keywords))
        calls.append(call)
        assert pending, f"subprocess.run was called more often than the runner was: {call.argv()}"
        answer = pending.pop(0)
        return subprocess.CompletedProcess(
            args=call.argv(), returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr
        )

    return run


#: AC-4.3: product-wrapper invocations in two working directories, each with the answer its process gives.
MARKER_CASES: Tuple[Tuple[str, Tuple[str, ...], _Answer], ...] = (
    ("clone one", (CALL_SUBCOMMAND, "repos/get"), _Answer(returncode=0, stdout='{"name": "sff-test-x"}\n')),
    (
        "clone two",
        ("get-issue", "1"),
        _http_failure(full_name=f"{TEST_ORGANIZATION}/sff-test-x", status=NOT_FOUND_STATUS),
    ),
    ("clone two", LISTING_ARGUMENTS, _Answer(returncode=2, stderr="ERROR: refused\n")),
)


def test_a_run_id_is_unique_and_names_a_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.2 (D4): repeated ``new_run_id`` calls give pairwise distinct ids, each the UTC time of the call as
    ``%Y%m%d%H%M%S``, ``-``, and a ``uuid4`` hex; ``ephemeral_name`` prefixes the product wrapper's
    ``EPHEMERAL_REPOSITORY_PREFIX``, and the product's ``GITHUB_REPOSITORY_PATTERN`` reads D3's origin URL of that name
    back as ``("bestehorn-sff-test", <the name>)``."""
    forge = _ephemeral()
    _require(module=forge, names=RUN_ID_SYMBOLS)
    wrapper = _product_wrapper(monkeypatch=monkeypatch)
    assert forge.TEST_ORGANIZATION == TEST_ORGANIZATION, f"TEST_ORGANIZATION is {forge.TEST_ORGANIZATION!r} (D5)"

    started = datetime.now(tz=timezone.utc).replace(microsecond=0)
    run_ids = [forge.new_run_id() for _ in range(RUN_ID_SAMPLES)]
    finished = datetime.now(tz=timezone.utc)
    assert len(set(run_ids)) == len(run_ids), f"repeated calls gave an id twice: {sorted(run_ids)}"

    for run_id in run_ids:
        form = RUN_ID_PATTERN.fullmatch(string=run_id)
        assert form is not None, f"the run id {run_id!r} is not <UTC %Y%m%d%H%M%S>-<uuid4 hex> (D4)"
        stamp = datetime.strptime(form.group(1), RUN_ID_TIME_FORMAT).replace(tzinfo=timezone.utc)
        assert started <= stamp <= finished, f"the run id {run_id!r} does not hold the UTC time of the call"
        assert uuid.UUID(hex=form.group(2)).version == UUID_VERSION, f"the run id {run_id!r} holds no uuid4 hex"

        name = forge.ephemeral_name(run_id=run_id)
        assert name == wrapper.EPHEMERAL_REPOSITORY_PREFIX + run_id, f"ephemeral_name gave {name!r} for {run_id!r}"
        origin = ORIGIN_URL.format(owner=TEST_ORGANIZATION, name=name)
        read_back = wrapper.GITHUB_REPOSITORY_PATTERN.search(string=origin)
        assert read_back is not None and read_back.groups() == (TEST_ORGANIZATION, name), (
            f"the product wrapper reads the origin {origin} as {read_back.groups() if read_back else None}"
        )


def test_every_wrapper_invocation_carries_the_marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-4.3 (D10): every ``SubprocessWrapperRunner.run`` starts ``[sys.executable, "-X", <the product's
    TEST_MARKER_OPTION>, str(PRODUCT_WRAPPER), *arguments]`` as a list, in its directory, and passes ``subprocess.run``
    no ``env``; ``PRODUCT_WRAPPER`` is the product wrapper's absolute path, and the answer comes back as the
    ``Invocation``."""
    forge = _ephemeral()
    _require(module=forge, names=SUBPROCESS_RUNNER_SYMBOLS)
    assert issubclass(forge.SubprocessWrapperRunner, forge.WrapperRunner), "SubprocessWrapperRunner is a WrapperRunner"
    marker = _product_wrapper(monkeypatch=monkeypatch).TEST_MARKER_OPTION
    product_wrapper = Path(forge.PRODUCT_WRAPPER)
    assert product_wrapper.is_absolute() and product_wrapper.resolve() == PRODUCT_WRAPPER_PATH, (
        f"PRODUCT_WRAPPER is {product_wrapper}, not the absolute path of {PRODUCT_WRAPPER_PATH}"
    )

    calls: List[_SubprocessCall] = []
    answers = [answer for _, _, answer in MARKER_CASES]
    monkeypatch.setattr(
        target=forge.subprocess, name=RUN_ATTRIBUTE, value=_fake_subprocess_run(calls=calls, answers=answers)
    )
    for directory_name, arguments, answer in MARKER_CASES:
        directory = tmp_path / directory_name
        directory.mkdir(exist_ok=True)
        invocation = forge.SubprocessWrapperRunner(directory=directory).run(arguments=list(arguments))
        assert (invocation.returncode, invocation.stdout, invocation.stderr) == (
            answer.returncode,
            answer.stdout,
            answer.stderr,
        ), f"the Invocation of {list(arguments)} does not carry the process's answer: {invocation!r}"

    assert len(calls) == len(MARKER_CASES), f"{len(MARKER_CASES)} invocations started {len(calls)} processes"
    for call, (directory_name, arguments, _) in zip(calls, MARKER_CASES):
        argv = call.argv()
        assert argv[:MARKER_ARGV_LENGTH] == [sys.executable, INTERPRETER_OPTION, marker, str(forge.PRODUCT_WRAPPER)], (
            f"the invocation does not start with the interpreter, -X {marker} and the product wrapper: {argv}"
        )
        assert argv[MARKER_ARGV_LENGTH:] == list(arguments), (
            f"the wrapper's arguments are not {list(arguments)}: {argv}"
        )
        assert ENV_KEYWORD not in call.keywords, f"subprocess.run received an env for {argv}"
        assert len(call.positional) <= 1, f"subprocess.run received positional arguments past the argv: {call}"
        assert not call.keywords.get(SHELL_KEYWORD, False), f"subprocess.run ran {argv} through a shell"
        working_directory = call.keywords.get(CWD_KEYWORD)
        assert working_directory is not None and (
            Path(working_directory).resolve() == (tmp_path / directory_name).resolve()
        ), f"{argv} ran in {working_directory}, not in the runner's directory {tmp_path / directory_name}"


def test_the_teardown_deletes_only_this_runs_repository() -> None:
    """AC-2.1 (D9): given the record of this run's creation, the teardown sends exactly one ``call repos/delete
    --path owner=bestehorn-sff-test --path repo=sff-test-<run id>``."""
    forge = _ephemeral()
    _require(module=forge, names=TEARDOWN_SYMBOLS)
    run_id = _run_id()
    name = EPHEMERAL_PREFIX + run_id
    runner = _recording_runner(forge=forge, script=_answer_every_invocation(answer=SUCCESS))
    created = forge.CreatedRepository(owner=TEST_ORGANIZATION, name=name, default_branch=DEFAULT_BRANCH)

    forge.delete_ephemeral(wrapper=runner, created=created, run_id=run_id)

    assert runner.recorded == [_deletion(owner=TEST_ORGANIZATION, name=name)], (
        f"the teardown of {TEST_ORGANIZATION}/{name} sent {runner.recorded}"
    )


@pytest.mark.parametrize(
    argnames=("owner", "name_template"),
    argvalues=(
        pytest.param(OTHER_OWNER, "{prefix}{run_id}", id="another-owner"),
        pytest.param(TEST_ORGANIZATION, "{run_id}", id="a-name-without-the-prefix"),
        pytest.param(TEST_ORGANIZATION, "{prefix}{other_run_id}", id="another-runs-id"),
    ),
)
def test_the_teardown_refuses_any_other_target(owner: str, name_template: str) -> None:
    """AC-2.2 (D9): a created record of another owner, of a name without the prefix, or of another run's id is
    refused with ``ForgeTeardownRefusedError`` naming the refused ``owner/name`` and this run's; nothing is sent."""
    forge = _ephemeral()
    _require(module=forge, names=TEARDOWN_SYMBOLS)
    run_id = _run_id()
    name = name_template.format(prefix=EPHEMERAL_PREFIX, run_id=run_id, other_run_id=_run_id())
    runner = _recording_runner(forge=forge, script=_refuse_every_invocation)
    created = forge.CreatedRepository(owner=owner, name=name, default_branch=DEFAULT_BRANCH)

    with pytest.raises(expected_exception=forge.ForgeTeardownRefusedError) as refused:
        forge.delete_ephemeral(wrapper=runner, created=created, run_id=run_id)

    message = str(refused.value)
    assert f"{owner}/{name}" in message, f"the refusal does not name {owner}/{name}: {message}"
    own = f"{TEST_ORGANIZATION}/{EPHEMERAL_PREFIX}{run_id}"
    assert own in message, f"the refusal does not name this run's repository {own}: {message}"
    assert runner.recorded == [], f"the refused teardown sent {runner.recorded}"


@settings(deadline=None, max_examples=SWEEP_EXAMPLES)
@given(listing=LISTINGS, now=SWEEP_MOMENTS)
def test_the_sweep_deletes_exactly_the_old_ephemeral_repositories(
    listing: List[_ListedRepository], now: datetime
) -> None:
    """AC-3.1, AC-3.2 (D9): over listings of repositories of the test organization or another owner, with a name with
    the prefix or not, created either side of the one-day line, the sweep lists the organization once and then sends
    one ``call repos/delete`` per repository that is the organization's, prefixed and more than a day old, and none
    for any other; ``is_leftover`` and ``select_leftovers`` agree. The expected deletions come from the drawn sides."""
    forge = _ephemeral()
    _require(module=forge, names=SWEEP_SYMBOLS)
    items = [
        _listing_item(owner=drawn.owner, name=drawn.name, created_at=now - timedelta(seconds=drawn.age_seconds))
        for drawn in listing
    ]
    runner = _recording_runner(forge=forge, script=_sweep_script(items=items, deletion=SUCCESS))

    forge.sweep_leftovers(wrapper=runner, now=now)

    expected = sorted(_deletion(owner=drawn.owner, name=drawn.name) for drawn in listing if drawn.leftover)
    assert runner.recorded[:1] == [list(LISTING_ARGUMENTS)], f"the sweep did not list first: {runner.recorded}"
    assert sorted(runner.recorded[1:]) == expected, (
        f"the sweep at {now:%Y-%m-%dT%H:%M:%SZ} deleted {runner.recorded[1:]}, not {expected}"
    )
    records = [forge.RepositoryRecord.of(item=item) for item in items]
    leftovers = [forge.is_leftover(record=record, now=now) for record in records]
    assert leftovers == [drawn.leftover for drawn in listing], f"is_leftover judged {listing} as {leftovers}"
    selected = list(forge.select_leftovers(records=records, now=now))
    assert selected == [record for record, drawn in zip(records, listing) if drawn.leftover], (
        f"select_leftovers kept {selected} of {listing}"
    )


def test_the_sweep_boundaries_and_refusals() -> None:
    """AC-3.1, AC-3.2 (D9): exactly a day old is kept and a second more is deleted; a deletion answered with exit 1 and
    ``HTTP 404`` counts as deleted, any other failure raises ``ForgeCommandError``; ``delete_leftover`` of a repository
    that is no leftover raises ``ForgeSweepRefusedError`` naming it, and sends nothing."""
    forge = _ephemeral()
    _require(module=forge, names=SWEEP_SYMBOLS)
    assert forge.LEFTOVER_AGE == ONE_DAY, f"LEFTOVER_AGE is {forge.LEFTOVER_AGE!r}, not a day (D9)"
    a_day_old = _listing_item(
        owner=TEST_ORGANIZATION, name=f"{EPHEMERAL_PREFIX}a-day-old", created_at=SWEEP_NOW - ONE_DAY
    )
    just_over = _listing_item(
        owner=TEST_ORGANIZATION, name=f"{EPHEMERAL_PREFIX}just-over-a-day", created_at=SWEEP_NOW - ONE_DAY - ONE_SECOND
    )
    just_over_deletion = _deletion(owner=TEST_ORGANIZATION, name=just_over[FIELD_NAME])
    assert not forge.is_leftover(record=forge.RepositoryRecord.of(item=a_day_old), now=SWEEP_NOW), (
        "a repository exactly a day old is a leftover"
    )
    assert forge.is_leftover(record=forge.RepositoryRecord.of(item=just_over), now=SWEEP_NOW), (
        "a repository a day and a second old is no leftover"
    )

    swept = _recording_runner(forge=forge, script=_sweep_script(items=[a_day_old, just_over], deletion=SUCCESS))
    forge.sweep_leftovers(wrapper=swept, now=SWEEP_NOW)
    assert swept.recorded == [list(LISTING_ARGUMENTS), just_over_deletion], f"the sweep sent {swept.recorded}"

    not_found = _http_failure(full_name=just_over[FIELD_FULL_NAME], status=NOT_FOUND_STATUS)
    gone = _recording_runner(forge=forge, script=_sweep_script(items=[just_over], deletion=not_found))
    forge.sweep_leftovers(wrapper=gone, now=SWEEP_NOW)
    assert gone.recorded == [list(LISTING_ARGUMENTS), just_over_deletion], f"the sweep sent {gone.recorded}"

    forbidden = _http_failure(full_name=just_over[FIELD_FULL_NAME], status=FORBIDDEN_STATUS)
    refused_by_github = _recording_runner(forge=forge, script=_answer_every_invocation(answer=forbidden))
    with pytest.raises(expected_exception=forge.ForgeCommandError):
        forge.delete_leftover(
            wrapper=refused_by_github, record=forge.RepositoryRecord.of(item=just_over), now=SWEEP_NOW
        )
    assert refused_by_github.recorded == [just_over_deletion], f"the deletion sent {refused_by_github.recorded}"

    for no_leftover in (
        a_day_old,
        _listing_item(owner=OTHER_OWNER, name=f"{EPHEMERAL_PREFIX}another-owner", created_at=SWEEP_NOW - LONG_AGO),
        _listing_item(owner=TEST_ORGANIZATION, name=UNPREFIXED_NAME, created_at=SWEEP_NOW - LONG_AGO),
    ):
        runner = _recording_runner(forge=forge, script=_refuse_every_invocation)
        with pytest.raises(expected_exception=forge.ForgeSweepRefusedError) as refused:
            forge.delete_leftover(wrapper=runner, record=forge.RepositoryRecord.of(item=no_leftover), now=SWEEP_NOW)
        full_name = no_leftover[FIELD_FULL_NAME]
        assert full_name in str(refused.value), f"the refusal does not name {full_name}: {refused.value}"
        assert runner.recorded == [], f"the refused deletion of {full_name} sent {runner.recorded}"


# ---------------------------------------------------------------------------------------------------------------------
# Provisioning (D3 "The clone", D8, D9 steps 1 to 7)
# ---------------------------------------------------------------------------------------------------------------------

# The symbols the provisioning tests need of ``ephemeral.py`` (D9, D10).
GIT_RUNNER_SYMBOLS = ("GitRunner", "Invocation")
PROVISION_SYMBOLS = (
    *RUNNER_SYMBOLS,
    *GIT_RUNNER_SYMBOLS,
    "ForgeSetupError",
    "ForgeCommandError",
    "EphemeralRepository",
    "provision",
)

# D9: the test's tree. The workspace stands for the session fixture's ``tempfile.mkdtemp`` directory; the clone is
# ``<workspace>/clone``, and its git files are read where git writes them.
CHECKOUT_NAME = "checkout"
WORKSPACE_NAME = "workspace"
CLONE_NAME = "clone"
GIT_DIRECTORY = ".git"
GIT_CONFIG_NAME = "config"
GIT_INFO_DIRECTORY = "info"
GIT_EXCLUDE_NAME = "exclude"
ORIGIN_URL_KEY = "remote.origin.url"
#: D8: the line the clone's ``.git/info/exclude`` gains, so no commit of the clone holds its credential file.
EXCLUDED_CREDENTIALS = "credentials/"
SENTINEL_LABEL = "sentinel"

# D9 step 5: the creation, and the repository GitHub answers it with (docs.github.com "Create an organization
# repository"). The default branch is not ``main``, so a checkout of a branch the answer did not name is seen.
CREATE_OPERATION = "repos/create-in-org"
RAW_FIELD_OPTION = "-f"
TYPED_FIELD_OPTION = "-F"
NAME_FIELD = "name="
PRIVATE_FIELD = "private=true"
AUTO_INIT_FIELD = "auto_init=true"
FIELD_DEFAULT_BRANCH = "default_branch"
SEED_BRANCH = "trunk"
EMPTY_LISTING = _Answer(returncode=0, stdout=json.dumps(obj=[]) + LINE_END)
#: D9 step 4: the product wrapper's answer to a listing GitHub refused (``transport._http_failure``).
LISTING_FAILURE = _Answer(
    returncode=WRAPPER_API_FAILURE,
    stderr=f"ERROR: GitHub API GET https://api.github.com/orgs/{TEST_ORGANIZATION}/repos failed: HTTP 403",
)
CREATION_FAILURE = _Answer(
    returncode=WRAPPER_API_FAILURE,
    stderr=f"ERROR: GitHub API POST https://api.github.com/orgs/{TEST_ORGANIZATION}/repos failed: HTTP 422",
)
DELETION_FAILURE = _http_failure(full_name=f"{TEST_ORGANIZATION}/{EPHEMERAL_PREFIX}this-run", status=FORBIDDEN_STATUS)

# D3, D9 step 6: the git commands a provision runs, and what the scripted git answers them with.
GIT_INIT = "init"
GIT_REMOTE = "remote"
GIT_FETCH = "fetch"
GIT_CHECKOUT = "checkout"
GIT_REV_PARSE = "rev-parse"
GIT_LS_TREE = "ls-tree"
ORIGIN_REMOTE = "origin"
OPTION_PREFIX = "-"
#: The commands the scripted git hands to real local git in the clone: they write only the clone's ``.git/``.
LOCAL_GIT_SUBCOMMANDS = (GIT_INIT, GIT_REMOTE)
REMOTE_ADD = (GIT_REMOTE, "add", ORIGIN_REMOTE)
FETCH_ARGUMENTS = (GIT_FETCH, ORIGIN_REMOTE)
CHECKOUT_ARGUMENTS = (GIT_CHECKOUT, "-B", SEED_BRANCH, "--track", f"{ORIGIN_REMOTE}/{SEED_BRANCH}")
LS_TREE_ARGUMENTS = (GIT_LS_TREE, "-r", "--name-only", "HEAD")
SEED_SHA = "5eed" * 10
SEED_TREE_SHA = "7ee5" * 10
#: ``rev-parse``'s answer per revision D9 step 6 asks for.
SEED_REVISIONS = {"HEAD": SEED_SHA, "HEAD^{tree}": SEED_TREE_SHA}
SEED_TREE = ("README.md",)
WORKFLOW_SEED_TREE = (*SEED_TREE, ".github/workflows/ci.yml")

# AC-1.1: a provision's timeline, as the steps of D9 it shows.
WRAPPER_RUNNER = "wrapper"
GIT_RUNNER = "git"
BODY_RUNNER = "body"
STEP_INIT = "git init"
STEP_REMOTE = "git remote add origin <this run's URL>"
STEP_LISTING = "the listing"
STEP_CREATION = "the creation"
STEP_FETCH = "the authenticated git fetch origin"
STEP_CHECKOUT = "git checkout -B <default branch> --track origin/<default branch>"
STEP_READ = "the seed's reads"
STEP_BODY = "the body"
STEP_DELETION = "the deletion"
PREPARED_STEPS = (STEP_INIT, STEP_REMOTE, STEP_LISTING, STEP_CREATION, STEP_FETCH, STEP_CHECKOUT, STEP_READ)

# AC-6.2: the bad test credential files, one per refusal ``_load_token`` makes.
MISSING_CREDENTIAL = "missing"
EMPTY_CREDENTIAL = "empty"
PLACEHOLDER_CREDENTIAL = "the-placeholder"
TWO_TOKENS_CREDENTIAL = "two-tokens-on-two-lines"

# UB-2: the calls a read or a write of a file goes through, replaced by a recorder during a provision.
OPEN_TARGETS: Tuple[Tuple[ModuleType, str], ...] = ((builtins, "open"), (io, "open"), (os, "open"))


class _BodyFailure(Exception):
    """What a test body raises, to show that the teardown runs whatever the body does (AC-1.4)."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


@dataclass(frozen=True)
class _Event:
    """One entry of a provision's timeline: a wrapper or git invocation, or the body's entry. At a wrapper invocation,
    ``origin`` is the URL the clone's ``.git/config`` named then, ``None`` when it named none."""

    runner: str
    arguments: Tuple[str, ...] = ()
    authenticated: bool = False
    origin: Optional[str] = None


def _origin_url(*, name: str) -> str:
    """D3's origin URL of the test organization's repository ``name``."""
    return ORIGIN_URL.format(owner=TEST_ORGANIZATION, name=name)


def _creation(*, name: str) -> List[str]:
    """D9 step 5's ``call repos/create-in-org`` of ``name``."""
    return [
        CALL_SUBCOMMAND,
        CREATE_OPERATION,
        PATH_OPTION,
        f"{ORG_PARAMETER}={TEST_ORGANIZATION}",
        RAW_FIELD_OPTION,
        NAME_FIELD + name,
        TYPED_FIELD_OPTION,
        PRIVATE_FIELD,
        TYPED_FIELD_OPTION,
        AUTO_INIT_FIELD,
    ]


def _requested_name(*, arguments: Sequence[str]) -> str:
    """The repository name a creation asks for with ``-f name=<name>``; a creation naming none fails the test."""
    for option, value in zip(arguments, arguments[1:]):
        if option == RAW_FIELD_OPTION and value.startswith(NAME_FIELD):
            return value[len(NAME_FIELD) :]
    raise AssertionError(f"the creation names no repository with {RAW_FIELD_OPTION} {NAME_FIELD}<name>: {arguments}")


def _created_item(*, name: str, private: Any = True) -> Dict[str, Any]:
    """The repository the creation of ``name`` answers with, as GitHub answers it: ``private`` (true unless a test asks
    otherwise), ``SEED_BRANCH`` its default branch."""
    return {
        FIELD_NAME: name,
        FIELD_FULL_NAME: f"{TEST_ORGANIZATION}/{name}",
        FIELD_OWNER: {FIELD_LOGIN: TEST_ORGANIZATION},
        FIELD_PRIVATE: private,
        FIELD_DEFAULT_BRANCH: SEED_BRANCH,
    }


def _origin_of(*, clone: Path) -> Optional[str]:
    """The ``origin`` URL the clone's ``.git/config`` names, read by local git from that file alone; ``None`` while the
    file is absent or names none."""
    config = clone / GIT_DIRECTORY / GIT_CONFIG_NAME
    if not config.is_file():
        return None
    result = subprocess.run(
        args=[GIT, "config", "--file", str(config), "--get", ORIGIN_URL_KEY],
        capture_output=True,
        text=True,
        encoding=TEXT_ENCODING,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )
    return result.stdout.strip() if result.returncode == GIT_EXIT_OK else None


def _revisions(*, arguments: Sequence[str]) -> _Answer:
    """``rev-parse``'s answer: one line per revision asked for, options aside; a revision D9 step 6 does not ask for
    fails the test."""
    asked = [argument for argument in arguments[1:] if not argument.startswith(OPTION_PREFIX)]
    unknown = [revision for revision in asked if revision not in SEED_REVISIONS]
    assert asked and not unknown, f"the provision asked rev-parse for revisions the test scripted none for: {arguments}"
    return _Answer(returncode=GIT_EXIT_OK, stdout="".join(SEED_REVISIONS[revision] + LINE_END for revision in asked))


class _ProvisionScript:
    """The forge and the git one provision meets, scripted, noting every invocation and the body's entry in one
    ``timeline``, in order.

    The wrapper answers the listing with ``listing`` (no repository unless a test asks otherwise), the creation with
    the repository it names, ``private`` as given (``_created_item``), or with ``creation`` when one is given, and the
    deletion with ``deletion``; at each invocation it notes the clone's ``origin``. The git hands ``init`` and
    ``remote`` to real local git in the clone, which must exist by then, and answers ``fetch`` and ``checkout`` with
    success, ``rev-parse`` from ``SEED_REVISIONS`` and ``ls-tree -r --name-only HEAD`` with ``seed_tree``, starting no
    process. Any other invocation fails the test.
    """

    def __init__(
        self,
        *,
        clone: Path,
        seed_tree: Sequence[str],
        creation: Optional[_Answer],
        deletion: _Answer,
        listing: _Answer = EMPTY_LISTING,
        private: Any = True,
    ) -> None:
        self.clone = clone
        self.seed_tree = tuple(seed_tree)
        self.creation = creation
        self.deletion = deletion
        self.listing = listing
        self.private = private
        self.timeline: List[_Event] = []
        #: The repository name the creation asked for, once it was sent.
        self.name: Optional[str] = None

    def wrapper(self, *, arguments: List[str]) -> _Answer:
        """The script of the provision's ``RecordingWrapperRunner``."""
        self.timeline.append(
            _Event(runner=WRAPPER_RUNNER, arguments=tuple(arguments), origin=_origin_of(clone=self.clone))
        )
        if arguments == list(LISTING_ARGUMENTS):
            return self.listing
        if arguments[:2] == [CALL_SUBCOMMAND, CREATE_OPERATION]:
            self.name = _requested_name(arguments=arguments)
            if self.creation is not None:
                return self.creation
            created = _created_item(name=self.name, private=self.private)
            return _Answer(returncode=0, stdout=json.dumps(obj=created, indent=2) + LINE_END)
        if arguments[:2] == [CALL_SUBCOMMAND, DELETE_OPERATION]:
            return self.deletion
        raise AssertionError(f"the provision sent an invocation the test scripted no answer for: {arguments}")

    def git(self, *, arguments: List[str], authenticated: bool) -> _Answer:
        """The script of the provision's ``ScriptedGitRunner``."""
        self.timeline.append(_Event(runner=GIT_RUNNER, arguments=tuple(arguments), authenticated=authenticated))
        subcommand = arguments[0] if arguments else ""
        if subcommand in LOCAL_GIT_SUBCOMMANDS:
            assert self.clone.is_dir(), f"`git {' '.join(arguments)}` ran before the clone {self.clone} existed"
            completed = _git(arguments=arguments, cwd=self.clone)
            return _Answer(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
        if subcommand in (GIT_FETCH, GIT_CHECKOUT):
            return SUCCESS
        if subcommand == GIT_REV_PARSE:
            return _revisions(arguments=arguments)
        if arguments == list(LS_TREE_ARGUMENTS):
            return _Answer(returncode=GIT_EXIT_OK, stdout="".join(path + LINE_END for path in self.seed_tree))
        raise AssertionError(f"the provision ran a git command the test scripted no answer for: {arguments}")

    def enter(self) -> None:
        """Notes the body's entry."""
        self.timeline.append(_Event(runner=BODY_RUNNER))

    def steps(self) -> List[str]:
        """The timeline as D9's steps, consecutive seed reads as one; an invocation of no step is named as sent."""
        steps: List[str] = []
        for event in self.timeline:
            step = self._step(event=event)
            if step != STEP_READ or steps[-1:] != [STEP_READ]:
                steps.append(step)
        return steps

    def _step(self, *, event: _Event) -> str:
        if event.runner == BODY_RUNNER:
            return STEP_BODY
        if event.runner == GIT_RUNNER and not event.authenticated:
            if event.arguments[:1] == (GIT_INIT,):
                return STEP_INIT
            if event.arguments[:1] == (GIT_REV_PARSE,) or event.arguments == LS_TREE_ARGUMENTS:
                return STEP_READ
        name = self.name or ""
        steps = {
            (GIT_RUNNER, (*REMOTE_ADD, _origin_url(name=name)), False): STEP_REMOTE,
            (WRAPPER_RUNNER, LISTING_ARGUMENTS, False): STEP_LISTING,
            (WRAPPER_RUNNER, tuple(_creation(name=name)), False): STEP_CREATION,
            (GIT_RUNNER, FETCH_ARGUMENTS, True): STEP_FETCH,
            (GIT_RUNNER, CHECKOUT_ARGUMENTS, False): STEP_CHECKOUT,
            (WRAPPER_RUNNER, tuple(_deletion(owner=TEST_ORGANIZATION, name=name)), False): STEP_DELETION,
        }
        unexpected = (
            f"an unexpected {event.runner} invocation {list(event.arguments)} (authenticated: {event.authenticated})"
        )
        return steps.get((event.runner, event.arguments, event.authenticated), unexpected)


def _scripted_git_runner(*, forge: ModuleType, script: Callable[..., _Answer]) -> Any:
    """A ``ScriptedGitRunner``, the loaded module's ``GitRunner`` double: it records each argv with its
    ``authenticated`` flag in ``recorded`` and answers it with ``script(arguments=<the argv>, authenticated=<the
    flag>)`` as an ``Invocation``; it starts a process only where ``script`` does."""
    _require(module=forge, names=GIT_RUNNER_SYMBOLS)
    git_runner: Any = forge.GitRunner

    class ScriptedGitRunner(git_runner):
        """Records each git argv and answers it from the test's script."""

        def __init__(self) -> None:
            self.recorded: List[Tuple[List[str], bool]] = []

        def run(self, *, arguments: Sequence[str], authenticated: bool = False) -> Any:
            argv = [str(part) for part in arguments]
            self.recorded.append((argv, authenticated))
            answer = script(arguments=argv, authenticated=authenticated)
            return forge.Invocation(returncode=answer.returncode, stdout=answer.stdout, stderr=answer.stderr)

    return ScriptedGitRunner()


def _refuse_every_git_command(*, arguments: List[str], authenticated: bool) -> _Answer:
    """A script for a git runner that may run nothing: any command fails the test."""
    raise AssertionError(f"git was run where nothing may run: {arguments} (authenticated: {authenticated})")


@dataclass(frozen=True)
class _Provisioning:
    """A scripted provision's inputs: under ``root``, a ``git init`` checkout holding the test credential file with
    ``token`` and a sentinel ``credentials/github-pat.txt`` (UB-2), the workspace, and the two doubles, which note in
    ``script``'s timeline."""

    root: Path
    checkout: Path
    workspace: Path
    token: str
    test_credential: Path
    sentinel: Path
    script: _ProvisionScript
    wrapper: Any
    git: Any

    @property
    def clone(self) -> Path:
        """D9 step 3's ``<workspace>/clone``."""
        return self.workspace / CLONE_NAME


def _provisioning(
    *,
    forge: ModuleType,
    tmp_path: Path,
    seed_tree: Sequence[str] = SEED_TREE,
    creation: Optional[_Answer] = None,
    deletion: _Answer = SUCCESS,
    listing: _Answer = EMPTY_LISTING,
    private: Any = True,
) -> _Provisioning:
    """A scripted provision's tree under ``tmp_path`` and its two doubles, sharing one ``_ProvisionScript``."""
    checkout = tmp_path / CHECKOUT_NAME
    _init_checkout(path=checkout)
    token = _new_token(label="test")
    test_credential = _write_credential(directory=checkout, name=TEST_CREDENTIAL_NAME, token=token)
    sentinel = _write_credential(directory=checkout, name=CLONE_CREDENTIAL_NAME, token=_new_token(label=SENTINEL_LABEL))
    workspace = tmp_path / WORKSPACE_NAME
    workspace.mkdir()
    script = _ProvisionScript(
        clone=workspace / CLONE_NAME,
        seed_tree=seed_tree,
        creation=creation,
        deletion=deletion,
        listing=listing,
        private=private,
    )
    return _Provisioning(
        root=tmp_path,
        checkout=checkout,
        workspace=workspace,
        token=token,
        test_credential=test_credential,
        sentinel=sentinel,
        script=script,
        wrapper=_recording_runner(forge=forge, script=script.wrapper),
        git=_scripted_git_runner(forge=forge, script=script.git),
    )


@dataclass(frozen=True)
class _Entered:
    """What a provision's body found on entry: the yielded repository and its ``repr``, the moment, the clone's files,
    and the files of the test's tree that held the token, the sentinel aside (its content is compared on its own)."""

    repository: Any
    representation: str
    at: datetime
    clone_is_directory: bool
    #: Kept out of the ``repr``, so that pytest's introspection of a failed assertion never prints the token.
    clone_credential: Optional[bytes] = field(repr=False)
    exclude_lines: Tuple[str, ...]
    git_config: str
    holders: Tuple[str, ...]


def _holders(*, setup: _Provisioning) -> List[str]:
    """The files under the test's tree holding the token, relative and in forward-slash form, the sentinel aside."""
    token = setup.token.encode(encoding=TEXT_ENCODING)
    return sorted(
        path.relative_to(setup.root).as_posix()
        for path in setup.root.rglob(pattern="*")
        if path.is_file() and path != setup.sentinel and token in path.read_bytes()
    )


def _text_of(*, path: Path) -> str:
    """The text of ``path``; empty while it is no file."""
    return path.read_text(encoding=TEXT_ENCODING) if path.is_file() else ""


def _enter(*, repository: Any, setup: _Provisioning) -> _Entered:
    """What the body of a provision over ``setup`` finds on entry (``_Entered``)."""
    git_directory = setup.clone / GIT_DIRECTORY
    credential = setup.clone / CREDENTIALS_DIRECTORY / CLONE_CREDENTIAL_NAME
    exclude = _text_of(path=git_directory / GIT_INFO_DIRECTORY / GIT_EXCLUDE_NAME)
    return _Entered(
        repository=repository,
        representation=repr(repository),
        at=datetime.now(tz=timezone.utc),
        clone_is_directory=setup.clone.is_dir(),
        clone_credential=credential.read_bytes() if credential.is_file() else None,
        exclude_lines=tuple(line.strip() for line in exclude.splitlines()),
        git_config=_text_of(path=git_directory / GIT_CONFIG_NAME),
        holders=tuple(_holders(setup=setup)),
    )


def _provide(*, forge: ModuleType, setup: _Provisioning, entered: List[_Entered], body_raises: bool) -> None:
    """One ``provision`` over ``setup``. Its body notes what it found in ``entered`` and its entry in the timeline, then
    returns or raises ``_BodyFailure``; it asserts nothing, so a teardown error cannot hide a failed assertion."""
    with forge.provision(
        checkout=setup.checkout, workspace=setup.workspace, wrapper=setup.wrapper, git=setup.git
    ) as repository:
        entered.append(_enter(repository=repository, setup=setup))
        setup.script.enter()
        if body_raises:
            raise _BodyFailure(message="the test body raised")


@dataclass(frozen=True)
class _ProvisionCase:
    """One way a provision ends: the seed's tree, whether the body raises, the deletion's answer, whether the body is
    entered, and the error of ``ephemeral.py`` the context then raises, by name (``None``: the body's own, or none)."""

    seed_tree: Tuple[str, ...]
    body_raises: bool
    deletion: _Answer
    yields: bool
    error: Optional[str] = None


PROVISION_CASES = (
    pytest.param(
        _ProvisionCase(seed_tree=SEED_TREE, body_raises=False, deletion=SUCCESS, yields=True), id="the-body-returns"
    ),
    pytest.param(
        _ProvisionCase(seed_tree=SEED_TREE, body_raises=True, deletion=SUCCESS, yields=True), id="the-body-raises"
    ),
    pytest.param(
        _ProvisionCase(
            seed_tree=WORKFLOW_SEED_TREE, body_raises=False, deletion=SUCCESS, yields=False, error="ForgeSetupError"
        ),
        id="a-workflow-in-the-seed",
    ),
    pytest.param(
        _ProvisionCase(
            seed_tree=SEED_TREE, body_raises=False, deletion=DELETION_FAILURE, yields=True, error="ForgeCommandError"
        ),
        id="the-deletion-fails",
    ),
)


def _expected_error(*, forge: ModuleType, case: _ProvisionCase) -> Any:
    """The exception the context raises in ``case``: the body's ``_BodyFailure``, the named error of ``ephemeral.py``,
    or ``None``."""
    if case.body_raises:
        return _BodyFailure
    return getattr(forge, case.error) if case.error is not None else None


def _deletions(*, setup: _Provisioning) -> List[List[str]]:
    """The ``call repos/delete`` invocations the provision's wrapper recorded."""
    return [argv for argv in setup.wrapper.recorded if argv[:2] == [CALL_SUBCOMMAND, DELETE_OPERATION]]


def _assert_yielded(*, forge: ModuleType, entered: _Entered, setup: _Provisioning, started: datetime) -> None:
    """AC-1.1, AC-1.3 (D9): the yielded ``EphemeralRepository`` names this run's repository as the creation answered
    it, the seed the git reads answered, the time of the sweep, the existing clone, and the runners it was given."""
    repository = entered.repository
    assert isinstance(repository, forge.EphemeralRepository), f"provision yielded {type(repository)}, no record"
    assert (repository.owner, repository.name, repository.default_branch) == (
        TEST_ORGANIZATION,
        setup.script.name,
        SEED_BRANCH,
    ), f"the yielded repository is {repository.owner}/{repository.name} on {repository.default_branch}"
    assert repository.name == EPHEMERAL_PREFIX + repository.run_id, (
        f"the run id {repository.run_id!r} is not the name's"
    )
    assert (repository.seed_sha, repository.seed_tree_sha) == (SEED_SHA, SEED_TREE_SHA), (
        f"the yielded seed is {repository.seed_sha} {repository.seed_tree_sha}, not the git reads' answer"
    )
    swept_at = repository.swept_at
    assert isinstance(swept_at, datetime) and swept_at.utcoffset() == timedelta(0), f"swept_at is {swept_at!r}"
    assert started.replace(microsecond=0) <= swept_at <= entered.at, f"swept_at {swept_at} is not this run's sweep"
    assert entered.clone_is_directory and Path(repository.clone).resolve() == setup.clone.resolve(), (
        f"the yielded clone is {repository.clone}, not the existing {setup.clone}"
    )
    assert repository.wrapper is setup.wrapper and repository.git is setup.git, "the yielded runners are not the given"


@pytest.mark.parametrize(argnames="case", argvalues=PROVISION_CASES)
def test_provisioning_runs_in_order(tmp_path: Path, case: _ProvisionCase) -> None:
    """AC-1.1, AC-1.3, AC-1.4 (D3 "The clone", D9): one provision runs ``git init`` in the created ``<workspace>/clone``
    and adds D3's origin, lists the organization, sends exactly one creation of ``sff-test-<run id>``, fetches
    authenticated and checks the answered default branch out, then reads the seed; every wrapper invocation meets the
    clone's origin of this run's repository. Whether the body returns or raises, after the context exactly one
    deletion of this run's repository is recorded and the workspace no longer exists; a seed naming
    ``.github/workflows/ci.yml`` raises ``ForgeSetupError`` before the yield and the deletion is still sent; a deletion
    answering exit 1 raises ``ForgeCommandError`` and the workspace is still removed."""
    forge = _ephemeral()
    _require(module=forge, names=PROVISION_SYMBOLS)
    setup = _provisioning(forge=forge, tmp_path=tmp_path, seed_tree=case.seed_tree, deletion=case.deletion)
    expected_error = _expected_error(forge=forge, case=case)
    entered: List[_Entered] = []
    started = datetime.now(tz=timezone.utc)

    if expected_error is None:
        _provide(forge=forge, setup=setup, entered=entered, body_raises=case.body_raises)
    else:
        with pytest.raises(expected_exception=expected_error):
            _provide(forge=forge, setup=setup, entered=entered, body_raises=case.body_raises)

    expected_steps = [*PREPARED_STEPS, *([STEP_BODY] if case.yields else []), STEP_DELETION]
    assert setup.script.steps() == expected_steps, f"the provision ran {setup.script.steps()}, not {expected_steps}"
    name = str(setup.script.name)
    assert name.startswith(EPHEMERAL_PREFIX) and RUN_ID_PATTERN.fullmatch(string=name[len(EPHEMERAL_PREFIX) :]), (
        f"the creation asked for {name!r}, not sff-test-<run id> (D4)"
    )
    origins = [event.origin for event in setup.script.timeline if event.runner == WRAPPER_RUNNER]
    assert set(origins) == {_origin_url(name=name)}, f"the wrapper ran where the clone's origin was {origins}"
    assert _deletions(setup=setup) == [_deletion(owner=TEST_ORGANIZATION, name=name)], (
        f"the provision sent the deletions {_deletions(setup=setup)}"
    )
    assert not setup.workspace.exists(), f"the workspace {setup.workspace} outlived the provision"
    assert len(entered) == (1 if case.yields else 0), f"the body was entered {len(entered)} times"
    if case.yields:
        _assert_yielded(forge=forge, entered=entered[0], setup=setup, started=started)


def test_no_creation_no_deletion(tmp_path: Path) -> None:
    """AC-2.3 (D9): ``delete_ephemeral`` given ``created=None`` sends nothing; a provision whose creation answers exit
    1 raises ``ForgeCommandError`` without entering the body, sends no ``repos/delete``, and removes the workspace."""
    forge = _ephemeral()
    _require(module=forge, names=(*PROVISION_SYMBOLS, "delete_ephemeral"))
    untouched = _recording_runner(forge=forge, script=_refuse_every_invocation)
    assert forge.delete_ephemeral(wrapper=untouched, created=None, run_id=_run_id()) is None
    assert untouched.recorded == [], f"the teardown of no creation sent {untouched.recorded}"

    setup = _provisioning(forge=forge, tmp_path=tmp_path, creation=CREATION_FAILURE)
    entered: List[_Entered] = []
    with pytest.raises(expected_exception=forge.ForgeCommandError):
        _provide(forge=forge, setup=setup, entered=entered, body_raises=False)

    expected_steps = [STEP_INIT, STEP_REMOTE, STEP_LISTING, STEP_CREATION]
    assert setup.script.steps() == expected_steps, f"the provision ran {setup.script.steps()}, not {expected_steps}"
    assert _deletions(setup=setup) == [], f"the provision whose creation failed sent {_deletions(setup=setup)}"
    assert entered == [], "the provision yielded though its creation failed"
    assert not setup.workspace.exists(), f"the workspace {setup.workspace} outlived the provision"


@pytest.mark.parametrize(
    argnames="private", argvalues=(pytest.param(False, id="private-false"), pytest.param(None, id="private-null"))
)
def test_a_repository_created_other_than_private_is_refused_and_deleted(tmp_path: Path, private: Any) -> None:
    """AC-1.1, AC-1.4 (D9 steps 5 and 7): a creation answered with ``private`` false or null makes ``provision`` raise
    ``ForgeSetupError`` before the seed is fetched and without entering the body; the teardown still sends exactly one
    ``repos/delete`` of the repository the creation answered with, and the workspace no longer exists."""
    forge = _ephemeral()
    _require(module=forge, names=PROVISION_SYMBOLS)
    setup = _provisioning(forge=forge, tmp_path=tmp_path, private=private)
    entered: List[_Entered] = []

    with pytest.raises(expected_exception=forge.ForgeSetupError):
        _provide(forge=forge, setup=setup, entered=entered, body_raises=False)

    expected_steps = [STEP_INIT, STEP_REMOTE, STEP_LISTING, STEP_CREATION, STEP_DELETION]
    assert setup.script.steps() == expected_steps, f"the provision ran {setup.script.steps()}, not {expected_steps}"
    name = str(setup.script.name)
    assert _deletions(setup=setup) == [_deletion(owner=TEST_ORGANIZATION, name=name)], (
        f"the provision of a repository created with private {private!r} sent the deletions {_deletions(setup=setup)}"
    )
    assert entered == [], f"the provision yielded a repository created with private {private!r}"
    assert not setup.workspace.exists(), f"the workspace {setup.workspace} outlived the provision"


def test_a_failed_listing_stops_the_run(tmp_path: Path) -> None:
    """AC-3.1 (D9 step 4): a listing answering exit 1 makes ``sweep_leftovers`` raise ``ForgeCommandError`` after the
    listing alone; in a provision it raises ``ForgeCommandError`` without entering the body, after the clone's
    preparation and the listing, with no creation and no deletion sent, and the workspace no longer exists."""
    forge = _ephemeral()
    _require(module=forge, names=(*PROVISION_SYMBOLS, "sweep_leftovers"))
    alone = _recording_runner(forge=forge, script=_answer_every_invocation(answer=LISTING_FAILURE))
    with pytest.raises(expected_exception=forge.ForgeCommandError):
        forge.sweep_leftovers(wrapper=alone, now=SWEEP_NOW)
    assert alone.recorded == [list(LISTING_ARGUMENTS)], f"the sweep whose listing failed sent {alone.recorded}"

    setup = _provisioning(forge=forge, tmp_path=tmp_path, listing=LISTING_FAILURE)
    entered: List[_Entered] = []
    with pytest.raises(expected_exception=forge.ForgeCommandError):
        _provide(forge=forge, setup=setup, entered=entered, body_raises=False)

    assert setup.wrapper.recorded == [list(LISTING_ARGUMENTS)], (
        f"the provision whose listing failed sent {setup.wrapper.recorded}, not the listing alone"
    )
    git_commands = [argv[:1] for argv, _ in setup.git.recorded]
    assert git_commands == [[GIT_INIT], [GIT_REMOTE]], (
        f"the provision whose listing failed ran git {setup.git.recorded}, not the clone's preparation alone"
    )
    assert entered == [], "the provision yielded though its listing failed"
    assert not setup.workspace.exists(), f"the workspace {setup.workspace} outlived the provision"


def _bad_credential_text(*, kind: str, placeholder: str) -> Optional[str]:
    """The text of a bad test credential file of ``kind``; ``None`` for a missing one."""
    texts = {
        EMPTY_CREDENTIAL: "",
        PLACEHOLDER_CREDENTIAL: placeholder + LINE_END,
        TWO_TOKENS_CREDENTIAL: _new_token(label="first") + LINE_END + _new_token(label="second") + LINE_END,
    }
    return texts.get(kind)


@pytest.mark.parametrize(
    argnames="kind", argvalues=(MISSING_CREDENTIAL, EMPTY_CREDENTIAL, PLACEHOLDER_CREDENTIAL, TWO_TOKENS_CREDENTIAL)
)
def test_a_bad_test_credential_fails_before_any_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    """AC-6.2 (D8, D9 step 2): a test credential file that is missing, empty, the product wrapper's ``PLACEHOLDER`` or
    two tokens on two lines makes ``provision`` raise ``ForgeSetupError`` naming the file and none of its text, before
    any wrapper or git invocation and without entering the body; the workspace no longer exists."""
    forge = _ephemeral()
    _require(module=forge, names=PROVISION_SYMBOLS)
    checkout = tmp_path / CHECKOUT_NAME
    _init_checkout(path=checkout)
    credential = checkout / CREDENTIALS_DIRECTORY / TEST_CREDENTIAL_NAME
    text = _bad_credential_text(kind=kind, placeholder=str(_product_wrapper(monkeypatch=monkeypatch).PLACEHOLDER))
    if text is not None:
        credential.parent.mkdir()
        credential.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    workspace = tmp_path / WORKSPACE_NAME
    workspace.mkdir()
    wrapper = _recording_runner(forge=forge, script=_refuse_every_invocation)
    git = _scripted_git_runner(forge=forge, script=_refuse_every_git_command)
    yielded: List[Any] = []

    with pytest.raises(expected_exception=forge.ForgeSetupError) as refused:
        with forge.provision(checkout=checkout, workspace=workspace, wrapper=wrapper, git=git) as repository:
            yielded.append(repository)

    message = str(refused.value)
    assert _names_one_of(message=message, paths=(credential,)), f"the refusal does not name {credential}: {message}"
    held = [line.strip() for line in (text or "").splitlines() if line.strip()]
    assert not [line for line in held if line in message], "the refusal holds the test credential file's text"
    assert (wrapper.recorded, git.recorded) == ([], []), f"the refused provision ran {wrapper.recorded} {git.recorded}"
    assert yielded == [], "the provision yielded with a bad test credential file"
    assert not workspace.exists(), f"the workspace {workspace} outlived the refused provision"


def _noting_open(*, original: Callable[..., Any], opened: List[Path]) -> Callable[..., Any]:
    """``original``, an ``open``, that first notes in ``opened`` the resolved path of a file it is given by name."""

    def noting_open(file: Any, *positional: Any, **keywords: Any) -> Any:
        if isinstance(file, (str, bytes, os.PathLike)):
            opened.append(Path(os.fsdecode(filename=file)).resolve())
        return original(file, *positional, **keywords)

    return noting_open


def _record_opens(*, patch: pytest.MonkeyPatch) -> List[Path]:
    """Replaces ``open``, ``io.open`` and ``os.open`` through ``patch`` with ``_noting_open``; returns the list the
    opened paths are noted in."""
    opened: List[Path] = []
    for target, attribute in OPEN_TARGETS:
        original = getattr(target, attribute)
        patch.setattr(target=target, name=attribute, value=_noting_open(original=original, opened=opened))
    return opened


def _assert_sentinel_untouched(*, setup: _Provisioning, content: bytes, opened: Sequence[Path]) -> None:
    """UB-2: the checkout's ``credentials/github-pat.txt`` keeps ``content``, and of the files named
    ``credentials/github-pat.txt`` the provision opened, none lies outside the clone."""
    assert setup.sentinel.read_bytes() == content, "the checkout's credentials/github-pat.txt changed"
    sentinel = setup.sentinel.resolve()
    assert sentinel not in opened, f"the provision opened the checkout's {sentinel}"
    clone = setup.workspace.resolve() / CLONE_NAME
    outside = [
        path
        for path in opened
        if (path.parent.name, path.name) == (CREDENTIALS_DIRECTORY, CLONE_CREDENTIAL_NAME) and clone not in path.parents
    ]
    assert outside == [], f"the provision opened a credentials/github-pat.txt outside its clone: {outside}"


def test_the_token_is_written_only_to_the_clone(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """AC-6.3, UB-2 (D3, D8): in a scripted provision's body, the files of the test's tree holding the token are the
    test credential file and the clone's ``credentials/github-pat.txt``, which holds exactly the token and ``\\n``; no
    recorded argv holds it, nor the clone's ``.git/config``, and its ``.git/info/exclude`` names ``credentials/``; no
    record captured at DEBUG holds it, nor the ``repr`` of the yielded ``EphemeralRepository``; afterwards only the
    test credential file holds it. The checkout's own ``credentials/github-pat.txt`` keeps its content, and no
    ``credentials/github-pat.txt`` outside the clone is opened."""
    forge = _ephemeral()
    _require(module=forge, names=PROVISION_SYMBOLS)
    setup = _provisioning(forge=forge, tmp_path=tmp_path)
    sentinel_content = setup.sentinel.read_bytes()
    entered: List[_Entered] = []
    caplog.set_level(level=logging.DEBUG)

    with pytest.MonkeyPatch.context() as patch:
        opened = _record_opens(patch=patch)
        _provide(forge=forge, setup=setup, entered=entered, body_raises=False)

    assert len(entered) == 1, f"the body was entered {len(entered)} times"
    found = entered[0]
    test_credential = setup.test_credential.relative_to(setup.root).as_posix()
    clone_credential = (setup.clone / CREDENTIALS_DIRECTORY / CLONE_CREDENTIAL_NAME).relative_to(setup.root).as_posix()
    assert list(found.holders) == sorted([test_credential, clone_credential]), f"the token was in {found.holders}"
    # Compared into a bool first, so that no assertion prints the file's bytes.
    written = found.clone_credential == (setup.token + LINE_END).encode(encoding=TEXT_ENCODING)
    assert written, "the clone's credentials/github-pat.txt does not hold exactly the test token and a \\n"
    recorded = [*setup.wrapper.recorded, *(argv for argv, _ in setup.git.recorded)]
    assert not [argv for argv in recorded if any(setup.token in part for part in argv)], (
        "a recorded argv holds the token"
    )
    assert setup.token not in found.git_config, "the clone's .git/config holds the token"
    assert EXCLUDED_CREDENTIALS in found.exclude_lines, f"the clone's .git/info/exclude names no {EXCLUDED_CREDENTIALS}"
    holding = [f"{record.name} {record.levelname}" for record in caplog.records if setup.token in record.getMessage()]
    assert holding == [] and setup.token not in caplog.text, f"captured log records hold the token: {holding}"
    assert setup.token not in found.representation, "the repr of the yielded EphemeralRepository holds the token"
    assert _holders(setup=setup) == [test_credential], "a file holding the token outlived the provision"
    _assert_sentinel_untouched(setup=setup, content=sentinel_content, opened=opened)


# ---------------------------------------------------------------------------------------------------------------------
# The workspace's removal (D9 step 7)
# ---------------------------------------------------------------------------------------------------------------------

REMOVAL_SYMBOLS = ("ForgeSuiteError", "REMOVAL_ATTEMPTS", "REMOVAL_PAUSE_SECONDS", "remove_tree")
#: The module attributes of ``ephemeral.py`` that ``remove_tree`` removes and pauses through.
SHUTIL_ATTRIBUTE = "shutil"
TIME_ATTRIBUTE = "time"
#: A workspace as a provision leaves it: one object file of the clone, which git makes read-only.
OBJECT_FILE = Path(CLONE_NAME) / GIT_DIRECTORY / "objects" / "5e" / ("ed" * 19)
OBJECT_CONTENT = b"blob 0\x00"


class _RefusingRemoval:
    """Stands in for the ``shutil`` of ``ephemeral.py``. Its ``rmtree`` notes each path it is given and the entries
    under it that are read-only then, refuses the first ``refusals`` calls with ``PermissionError``, as Windows refuses
    a read-only or in-use entry, and hands every later call to the real ``shutil.rmtree``."""

    def __init__(self, *, refusals: int) -> None:
        self.refusals = refusals
        self.calls: List[Path] = []
        self.read_only: List[List[str]] = []

    def rmtree(self, path: Any, **keywords: Any) -> None:
        tree = Path(path)
        self.calls.append(tree)
        self.read_only.append(_read_only_entries(root=tree))
        if len(self.calls) <= self.refusals:
            raise PermissionError(f"the test refused the removal of {tree}")
        shutil.rmtree(path=tree, **keywords)


class _NotedPauses:
    """Stands in for the ``time`` of ``ephemeral.py``: its ``sleep`` notes each pause and returns at once."""

    def __init__(self) -> None:
        self.pauses: List[float] = []

    def sleep(self, seconds: float) -> None:
        self.pauses.append(seconds)


def _read_only_entries(*, root: Path) -> List[str]:
    """The entries under ``root`` without the owner's write permission, relative and in forward-slash form, sorted."""
    return sorted(
        path.relative_to(root).as_posix() for path in root.rglob(pattern="*") if not path.stat().st_mode & stat.S_IWRITE
    )


def _workspace_with_an_object_file(*, root: Path) -> Path:
    """``root/workspace`` holding ``OBJECT_FILE``, read-only as git leaves it; returns the workspace."""
    workspace = root / WORKSPACE_NAME
    object_file = workspace / OBJECT_FILE
    object_file.parent.mkdir(parents=True)
    object_file.write_bytes(data=OBJECT_CONTENT)
    object_file.chmod(mode=stat.S_IREAD)
    return workspace


def _stand_ins(*, forge: ModuleType, monkeypatch: pytest.MonkeyPatch, refusals: int) -> Tuple[Any, Any]:
    """Replaces, through ``monkeypatch``, the ``shutil`` of ``forge`` with a ``_RefusingRemoval`` of ``refusals`` and
    its ``time`` with ``_NotedPauses``; returns both."""
    removal = _RefusingRemoval(refusals=refusals)
    pauses = _NotedPauses()
    monkeypatch.setattr(target=forge, name=SHUTIL_ATTRIBUTE, value=removal)
    monkeypatch.setattr(target=forge, name=TIME_ATTRIBUTE, value=pauses)
    return removal, pauses


def test_a_refused_removal_is_retried(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.4 (D9 step 7): ``remove_tree`` of a workspace whose first removal is refused clears the read-only attribute
    git gives its object files, pauses ``REMOVAL_PAUSE_SECONDS`` and removes the workspace on its second attempt; a
    path that no longer exists is done without an attempt."""
    forge = _ephemeral()
    _require(module=forge, names=REMOVAL_SYMBOLS)
    assert forge.REMOVAL_ATTEMPTS > 1, f"REMOVAL_ATTEMPTS is {forge.REMOVAL_ATTEMPTS!r}: a refusal is never retried"
    workspace = _workspace_with_an_object_file(root=tmp_path)
    removal, pauses = _stand_ins(forge=forge, monkeypatch=monkeypatch, refusals=1)

    forge.remove_tree(path=workspace)

    assert not workspace.exists(), f"the workspace {workspace} outlived its retried removal"
    assert removal.calls == [workspace, workspace], f"remove_tree attempted {removal.calls}, not two removals"
    assert removal.read_only == [[OBJECT_FILE.as_posix()], []], (
        f"the read-only entries at each attempt were {removal.read_only}: the retry did not clear them"
    )
    assert pauses.pauses == [forge.REMOVAL_PAUSE_SECONDS], f"remove_tree paused {pauses.pauses} between the attempts"

    forge.remove_tree(path=workspace)
    assert removal.calls == [workspace, workspace], f"remove_tree attempted to remove the gone {workspace}"


def test_a_removal_refused_every_time_fails_naming_the_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-1.4 (D9 step 7): ``remove_tree`` of a workspace whose every removal is refused makes ``REMOVAL_ATTEMPTS``
    attempts, ``REMOVAL_PAUSE_SECONDS`` apart, then raises ``ForgeSuiteError`` naming the workspace."""
    forge = _ephemeral()
    _require(module=forge, names=REMOVAL_SYMBOLS)
    attempts = forge.REMOVAL_ATTEMPTS
    assert attempts > 1, f"REMOVAL_ATTEMPTS is {attempts!r}: a refusal is never retried"
    workspace = _workspace_with_an_object_file(root=tmp_path)
    removal, pauses = _stand_ins(forge=forge, monkeypatch=monkeypatch, refusals=attempts)

    with pytest.raises(expected_exception=forge.ForgeSuiteError) as refused:
        forge.remove_tree(path=workspace)

    message = str(refused.value)
    assert _names_one_of(message=message, paths=(workspace,)), f"the failure does not name {workspace}: {message}"
    assert removal.calls == [workspace] * attempts, f"remove_tree attempted {removal.calls}, not {attempts} removals"
    assert pauses.pauses == [forge.REMOVAL_PAUSE_SECONDS] * (attempts - 1), (
        f"remove_tree paused {pauses.pauses} between its {attempts} attempts"
    )
    assert workspace.exists(), f"the workspace {workspace} is gone though every removal was refused"


# ---------------------------------------------------------------------------------------------------------------------
# Processes started together (issue #101 D9 "Concurrency")
# ---------------------------------------------------------------------------------------------------------------------

#: The symbols the concurrency tests need of ``ephemeral.py`` (issue #101 D9).
TOGETHER_SYMBOLS = ("_invoke_together", "ForgeCommandError", "SUBPROCESS_TIMEOUT_SECONDS")
RUN_TOGETHER_ATTRIBUTE = "run_together"
POPEN_ATTRIBUTE = "Popen"
STDIN_KEYWORD = "stdin"
STDOUT_KEYWORD = "stdout"
STDERR_KEYWORD = "stderr"
#: The ``Popen`` keywords that would decode the streams; D9's ``_invoke_together`` captures bytes.
TEXT_MODE_KEYWORDS = ("text", "universal_newlines", "encoding", "errors")
#: What ``_PopenRecorder`` notes in its timeline, per process.
EVENT_START = "started"
EVENT_START_REFUSED = "start refused"
EVENT_RETURNED = "communicate returned"
EVENT_TIMED_OUT = "communicate timed out"
EVENT_KILL = "killed"
EVENT_TERMINATE = "terminated"
EVENT_WAIT = "waited for"
COMMUNICATE_EVENTS = (EVENT_RETURNED, EVENT_TIMED_OUT)
#: The exit code a scripted process that timed out answers once it is killed, as a killed POSIX process reports it.
KILLED_RETURNCODE = -9
#: The scripted process whose start raises ``OSError``, or whose ``communicate`` outlives the bound: the middle one,
#: so a process is started before it and another is still to be started or waited for after it.
FAILING_PROCESS = 1


@dataclass(frozen=True)
class _ProcessScript:
    """What one scripted process does: the exit code and the two streams, as bytes, its ``communicate`` answers;
    whether its start raises ``OSError``; whether its ``communicate`` raises ``TimeoutExpired`` until it is killed."""

    returncode: int
    stdout: bytes = b""
    stderr: bytes = b""
    refuses_start: bool = False
    times_out: bool = False


@dataclass(frozen=True)
class _PopenEvent:
    """One entry of ``_PopenRecorder``'s timeline: what happened to the process of the ``process``-th scripted argv,
    and the ``timeout`` a ``communicate`` was given."""

    kind: str
    process: int
    timeout: Optional[float] = None


#: Three processes started together, each answering differently, so an answer in the wrong place is seen.
TOGETHER_SCRIPTS: Tuple[Tuple[Tuple[str, ...], _ProcessScript], ...] = (
    (("forge-process", "first"), _ProcessScript(returncode=0, stdout=b'{"claimed": 7}\n')),
    (
        ("forge-process", "second"),
        _ProcessScript(returncode=1, stderr=b"ERROR: issue 7 is claimed by host=forge-host-1 run=forge-run-1\n"),
    ),
    (
        ("forge-process", "third"),
        _ProcessScript(returncode=2, stdout=b"partial\n", stderr=b"ERROR: the claim label sff-claim-7 exists\n"),
    ),
)

#: The wrapper arguments ``run_together`` is given, each with what its process answers; the first answer's standard
#: output holds a character outside ASCII, which only a UTF-8 decoding reads back.
RUN_TOGETHER_CASES: Tuple[Tuple[Tuple[str, ...], _ProcessScript], ...] = (
    (
        ("start-issue", "7", "--host", "forge-host-1", "--run-id", "forge-run-1"),
        _ProcessScript(returncode=0, stdout='{"title": "caf\u00e9"}\n'.encode(encoding=TEXT_ENCODING)),
    ),
    (
        ("start-issue", "7", "--host", "forge-host-2", "--run-id", "forge-run-2"),
        _ProcessScript(returncode=1, stderr=b"ERROR: issue 7 is claimed by host=forge-host-1 run=forge-run-1\n"),
    ),
)


def _popen_argv(*, call: _SubprocessCall) -> List[str]:
    """The argv one ``Popen`` call starts, each part as text; a call given none, or given a command string, fails the
    test."""
    given = call.keywords.get(ARGV_KEYWORD, call.positional[0] if call.positional else None)
    assert given is not None, f"subprocess.Popen received no argv: {call}"
    assert not isinstance(given, (str, bytes)), f"subprocess.Popen received a command string, not a list: {given!r}"
    return [str(part) for part in given]


class _RecordedProcess:
    """A process ``_PopenRecorder`` started: it notes each ``communicate``, ``kill``, ``terminate`` and ``wait`` in the
    recorder's timeline and answers from its script; ``__exit__`` notes a wait, as ``Popen.__exit__`` waits."""

    def __init__(self, *, recorder: _PopenRecorder, index: int, argv: List[str]) -> None:
        self.recorder = recorder
        self.index = index
        self.args = argv
        self.returncode: Optional[int] = None
        self.killed = False

    def communicate(self, input: Optional[bytes] = None, timeout: Optional[float] = None) -> Tuple[bytes, bytes]:
        """The script's two streams; a process scripted to time out raises ``TimeoutExpired`` until it is killed."""
        script = self.recorder.scripts[self.index]
        if script.times_out and not self.killed:
            self.recorder.note(kind=EVENT_TIMED_OUT, process=self.index, timeout=timeout)
            raise subprocess.TimeoutExpired(cmd=self.args, timeout=0.0 if timeout is None else timeout)
        self.recorder.note(kind=EVENT_RETURNED, process=self.index, timeout=timeout)
        self.returncode = KILLED_RETURNCODE if script.times_out else script.returncode
        return script.stdout, script.stderr

    def kill(self) -> None:
        self.recorder.note(kind=EVENT_KILL, process=self.index)
        self.killed = True

    def terminate(self) -> None:
        self.recorder.note(kind=EVENT_TERMINATE, process=self.index)

    def wait(self, timeout: Optional[float] = None) -> Optional[int]:
        self.recorder.note(kind=EVENT_WAIT, process=self.index, timeout=timeout)
        return self.returncode

    def poll(self) -> Optional[int]:
        return self.returncode

    def __enter__(self) -> _RecordedProcess:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.recorder.note(kind=EVENT_WAIT, process=self.index)


class _PopenRecorder:
    """Stands in for ``subprocess.Popen``, as ``_fake_subprocess_run`` stands in for ``subprocess.run``: ``popen``
    records each call in ``calls``; its argv must be one of the scripted ``argv_lists``, whose script decides whether
    the start raises ``OSError`` or answers a ``_RecordedProcess``. Every start, refusal, ``communicate``, kill and
    wait is noted in ``events``, in order. No process starts."""

    def __init__(self, *, scripted: Sequence[Tuple[Sequence[str], _ProcessScript]]) -> None:
        self.argv_lists = [list(argv) for argv, _ in scripted]
        self.scripts = [script for _, script in scripted]
        self.calls: List[_SubprocessCall] = []
        self.events: List[_PopenEvent] = []

    def note(self, *, kind: str, process: int, timeout: Optional[float] = None) -> None:
        self.events.append(_PopenEvent(kind=kind, process=process, timeout=timeout))

    def popen(self, *positional: Any, **keywords: Any) -> _RecordedProcess:
        call = _SubprocessCall(positional=positional, keywords=dict(keywords))
        self.calls.append(call)
        argv = _popen_argv(call=call)
        assert argv in self.argv_lists, f"subprocess.Popen was given an argv the test scripted no process for: {argv}"
        index = self.argv_lists.index(argv)
        if self.scripts[index].refuses_start:
            self.note(kind=EVENT_START_REFUSED, process=index)
            raise OSError(f"the test refused to start {argv}")
        self.note(kind=EVENT_START, process=index)
        return _RecordedProcess(recorder=self, index=index, argv=argv)

    def started(self) -> List[int]:
        """The scripted processes that started, in the order they started."""
        return [event.process for event in self.events if event.kind == EVENT_START]

    def kinds(self) -> List[str]:
        return [event.kind for event in self.events]


def _together_recorder(
    *, monkeypatch: pytest.MonkeyPatch, forge: ModuleType, scripted: Sequence[Tuple[Sequence[str], _ProcessScript]]
) -> _PopenRecorder:
    """A ``_PopenRecorder`` of ``scripted``, put in place of the ``subprocess.Popen`` of ``forge`` through
    ``monkeypatch``."""
    recorder = _PopenRecorder(scripted=scripted)
    monkeypatch.setattr(target=forge.subprocess, name=POPEN_ATTRIBUTE, value=recorder.popen)
    return recorder


def _failing_scripts(*, refuses_start: bool, times_out: bool) -> List[Tuple[Tuple[str, ...], _ProcessScript]]:
    """``TOGETHER_SCRIPTS`` with the ``FAILING_PROCESS`` scripted to refuse its start or to outlive the bound."""
    argv, script = TOGETHER_SCRIPTS[FAILING_PROCESS]
    failing = _ProcessScript(
        returncode=script.returncode,
        stdout=script.stdout,
        stderr=script.stderr,
        refuses_start=refuses_start,
        times_out=times_out,
    )
    scripted = list(TOGETHER_SCRIPTS)
    scripted[FAILING_PROCESS] = (argv, failing)
    return scripted


def _assert_started_as_a_list(*, call: _SubprocessCall, directory: Path) -> None:
    """D9: one ``Popen`` call starts its process as ``_invoke`` does: the argv as a list, never through a shell, with no
    ``env`` and no standard input, in ``directory``; both streams are piped and captured as bytes."""
    argv = _popen_argv(call=call)
    assert len(call.positional) <= 1, f"subprocess.Popen received positional arguments past the argv: {call}"
    assert ENV_KEYWORD not in call.keywords, f"subprocess.Popen received an env for {argv}"
    assert not call.keywords.get(SHELL_KEYWORD, False), f"subprocess.Popen ran {argv} through a shell"
    assert call.keywords.get(STDIN_KEYWORD) == subprocess.DEVNULL, f"subprocess.Popen gave {argv} a standard input"
    piped = (call.keywords.get(STDOUT_KEYWORD), call.keywords.get(STDERR_KEYWORD))
    assert piped == (subprocess.PIPE, subprocess.PIPE), f"subprocess.Popen piped {piped} for {argv}, not both streams"
    decoding = [keyword for keyword in TEXT_MODE_KEYWORDS if call.keywords.get(keyword)]
    assert decoding == [], f"subprocess.Popen decodes the streams of {argv} ({decoding}); D9 captures bytes"
    working_directory = call.keywords.get(CWD_KEYWORD)
    assert working_directory is not None and Path(working_directory).resolve() == directory.resolve(), (
        f"{argv} ran in {working_directory}, not in {directory}"
    )


def _assert_started_before_waiting(*, recorder: _PopenRecorder) -> None:
    """D9: no process starts, and no start is refused, after the first ``communicate`` of any process."""
    kinds = recorder.kinds()
    first_wait = next((position for position, kind in enumerate(kinds) if kind in COMMUNICATE_EVENTS), len(kinds))
    late = [event for event in recorder.events[first_wait:] if event.kind in (EVENT_START, EVENT_START_REFUSED)]
    assert late == [], f"a process started after the first communicate: {recorder.events}"


def _assert_bounded(*, recorder: _PopenRecorder, bound: float) -> None:
    """D9: every ``communicate`` before the first kill is given a timeout of more than 0 and at most ``bound``."""
    kinds = recorder.kinds()
    first_kill = kinds.index(EVENT_KILL) if EVENT_KILL in kinds else len(kinds)
    waits = [event for event in recorder.events[:first_kill] if event.kind in COMMUNICATE_EVENTS]
    assert waits, f"no process was waited for: {recorder.events}"
    unbounded = [event for event in waits if event.timeout is None or not 0 < event.timeout <= bound]
    assert unbounded == [], f"a communicate was not bounded by SUBPROCESS_TIMEOUT_SECONDS ({bound}): {unbounded}"


def _assert_killed_and_finished(*, recorder: _PopenRecorder, processes: Sequence[int]) -> None:
    """D9, the cleanup ``Popen.communicate`` documents after ``TimeoutExpired``: each of ``processes`` is killed and its
    ``communicate()`` then finishes; no process is waited for with ``wait()``."""
    for process in processes:
        argv = recorder.argv_lists[process]
        own = [event.kind for event in recorder.events if event.process == process]
        assert EVENT_KILL in own, f"the started process {argv} was never killed: {own}"
        assert EVENT_RETURNED in own[own.index(EVENT_KILL) :], (
            f"the killed process {argv} had no communicate() finished after its kill: {own}"
        )
    waited = [event for event in recorder.events if event.kind == EVENT_WAIT]
    assert waited == [], f"wait() was called, which the cleanup after TimeoutExpired must not call: {waited}"


def test_processes_started_together_all_start_before_any_is_waited_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #101 AC-1.1 (D9 "Concurrency"): ``_invoke_together``, ``subprocess.Popen`` replaced by a recorder, starts
    every argv as a list, never through a shell, with no ``env`` and no standard input, both streams captured as bytes,
    in its directory, and every one before it waits for the first; each ``communicate`` is bounded by
    ``SUBPROCESS_TIMEOUT_SECONDS``, and the answers come back in the argument order."""
    forge = _ephemeral()
    _require(module=forge, names=TOGETHER_SYMBOLS)
    recorder = _together_recorder(monkeypatch=monkeypatch, forge=forge, scripted=TOGETHER_SCRIPTS)

    answers = list(forge._invoke_together(argv_lists=[list(argv) for argv, _ in TOGETHER_SCRIPTS], directory=tmp_path))

    expected = [(script.returncode, script.stdout, script.stderr) for _, script in TOGETHER_SCRIPTS]
    answered = [(answer.returncode, answer.stdout, answer.stderr) for answer in answers]
    assert answered == expected, f"_invoke_together answered {answered}, not the processes' answers in order"
    assert len(recorder.calls) == len(TOGETHER_SCRIPTS), (
        f"{len(TOGETHER_SCRIPTS)} argv lists started {len(recorder.calls)} processes"
    )
    assert sorted(recorder.started()) == list(range(len(TOGETHER_SCRIPTS))), (
        f"the processes started were {recorder.started()}, not every argv list once"
    )
    for call in recorder.calls:
        _assert_started_as_a_list(call=call, directory=tmp_path)
    _assert_started_before_waiting(recorder=recorder)
    _assert_bounded(recorder=recorder, bound=forge.SUBPROCESS_TIMEOUT_SECONDS)
    communicated = sorted({event.process for event in recorder.events if event.kind == EVENT_RETURNED})
    assert communicated == list(range(len(TOGETHER_SCRIPTS))), f"not every process was waited for: {recorder.events}"


def test_a_process_that_cannot_start_stops_every_started_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #101 AC-1.1 (D9 "Concurrency"): when a start raises ``OSError``, ``_invoke_together`` kills every process
    it started and finishes each one's ``communicate()``, calls no ``wait()``, then raises ``ForgeCommandError``."""
    forge = _ephemeral()
    _require(module=forge, names=TOGETHER_SYMBOLS)
    scripted = _failing_scripts(refuses_start=True, times_out=False)
    recorder = _together_recorder(monkeypatch=monkeypatch, forge=forge, scripted=scripted)

    with pytest.raises(expected_exception=forge.ForgeCommandError):
        forge._invoke_together(argv_lists=[list(argv) for argv, _ in scripted], directory=tmp_path)

    assert EVENT_START_REFUSED in recorder.kinds(), f"the refused start was never attempted: {recorder.events}"
    assert recorder.started(), f"no process started before the refused one: {recorder.events}"
    _assert_started_before_waiting(recorder=recorder)
    _assert_killed_and_finished(recorder=recorder, processes=recorder.started())


def test_a_process_outliving_the_bound_stops_every_started_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #101 AC-1.1 (D9 "Concurrency"): when a bounded ``communicate`` raises ``TimeoutExpired``,
    ``_invoke_together`` kills every started process not yet finished, the one that timed out included, and finishes
    each one's ``communicate()``, calls no ``wait()``, then raises ``ForgeCommandError``."""
    forge = _ephemeral()
    _require(module=forge, names=TOGETHER_SYMBOLS)
    scripted = _failing_scripts(refuses_start=False, times_out=True)
    recorder = _together_recorder(monkeypatch=monkeypatch, forge=forge, scripted=scripted)

    with pytest.raises(expected_exception=forge.ForgeCommandError):
        forge._invoke_together(argv_lists=[list(argv) for argv, _ in scripted], directory=tmp_path)

    kinds = recorder.kinds()
    assert EVENT_TIMED_OUT in kinds, (
        f"the process scripted to outlive the bound was never waited for: {recorder.events}"
    )
    assert sorted(recorder.started()) == list(range(len(scripted))), (
        f"the processes started were {recorder.started()}, not every argv list once"
    )
    _assert_started_before_waiting(recorder=recorder)
    _assert_bounded(recorder=recorder, bound=forge.SUBPROCESS_TIMEOUT_SECONDS)
    timed_out_at = kinds.index(EVENT_TIMED_OUT)
    finished = {event.process for event in recorder.events[:timed_out_at] if event.kind == EVENT_RETURNED}
    unfinished = [process for process in recorder.started() if process not in finished]
    assert FAILING_PROCESS in unfinished, f"the process that timed out had finished before: {recorder.events}"
    _assert_killed_and_finished(recorder=recorder, processes=unfinished)


def test_run_together_starts_each_argument_list_as_run_does(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #101 AC-1.1 (D9 "Concurrency"): ``SubprocessWrapperRunner.run_together`` starts each argument list as
    ``run`` starts it, ``[sys.executable, "-X", <the product's TEST_MARKER_OPTION>, str(PRODUCT_WRAPPER),
    *arguments]``, as a list with no shell and no ``env``, in the runner's directory, every one before it waits for the
    first, and answers each process's UTF-8 streams as an ``Invocation``, in the argument order."""
    forge = _ephemeral()
    _require(module=forge, names=SUBPROCESS_RUNNER_SYMBOLS)
    assert hasattr(forge.SubprocessWrapperRunner, RUN_TOGETHER_ATTRIBUTE), (
        "SubprocessWrapperRunner defines no run_together (issue #101 D9)"
    )
    marker = str(_product_wrapper(monkeypatch=monkeypatch).TEST_MARKER_OPTION)
    prefix = [sys.executable, INTERPRETER_OPTION, marker, str(forge.PRODUCT_WRAPPER)]
    scripted = [([*prefix, *arguments], script) for arguments, script in RUN_TOGETHER_CASES]
    recorder = _together_recorder(monkeypatch=monkeypatch, forge=forge, scripted=scripted)
    directory = tmp_path / CLONE_NAME
    directory.mkdir()

    invocations = list(
        forge.SubprocessWrapperRunner(directory=directory).run_together(
            argument_lists=[list(arguments) for arguments, _ in RUN_TOGETHER_CASES]
        )
    )

    not_invocations = [invocation for invocation in invocations if not isinstance(invocation, forge.Invocation)]
    assert not_invocations == [], f"run_together answered {not_invocations}, no Invocation"
    expected = [
        (script.returncode, script.stdout.decode(encoding=TEXT_ENCODING), script.stderr.decode(encoding=TEXT_ENCODING))
        for _, script in RUN_TOGETHER_CASES
    ]
    answered = [(invocation.returncode, invocation.stdout, invocation.stderr) for invocation in invocations]
    assert answered == expected, f"run_together answered {answered}, not the processes' answers in order"
    started_argv = sorted(_popen_argv(call=call) for call in recorder.calls)
    assert started_argv == sorted(recorder.argv_lists), (
        f"run_together started {started_argv}, not the interpreter, -X {marker}, the product wrapper and each list"
    )
    for call in recorder.calls:
        _assert_started_as_a_list(call=call, directory=directory)
    _assert_started_before_waiting(recorder=recorder)


# ---------------------------------------------------------------------------------------------------------------------
# Processes started together, each in its own working directory (issue #93 AC-10.1, DL-019)
# ---------------------------------------------------------------------------------------------------------------------

#: Issue #93 DL-019: the keyword of ``_invoke_together`` that gives each argv its own working directory.
DIRECTORIES_PARAMETER = "directories"
#: The working directory of the ``index``-th process started together, as each of two machines has its own clone.
OWN_DIRECTORY_TEMPLATE = "machine {index}"
#: What this interpreter runs to write its working directory, as the file system encodes it, and nothing else.
WORKING_DIRECTORY_PROGRAM = "import os, sys; sys.stdout.buffer.write(os.fsencode(os.getcwd()))"
ISOLATED_OPTION = "-I"
PROGRAM_OPTION = "-c"
PROCESS_EXIT_OK = 0
#: How many processes the run without ``directories`` starts in its one ``directory``.
SHARED_DIRECTORY_PROCESSES = 2


def _assert_takes_directories(*, function: Callable[..., Any]) -> None:
    """Issue #93 DL-019: ``function`` takes ``directories`` as a keyword-only parameter with a default, so a caller
    that gives one ``directory`` for every argv, as ``run_together`` does, need not name it; fails the calling test on
    this assertion while it does not."""
    signature = inspect.signature(obj=function)
    parameter = signature.parameters.get(DIRECTORIES_PARAMETER)
    assert parameter is not None, f"_invoke_together{signature} takes no {DIRECTORIES_PARAMETER} (issue #93 DL-019)"
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, (
        f"_invoke_together{signature} takes {DIRECTORIES_PARAMETER} as {parameter.kind.description}, not keyword-only"
    )
    assert parameter.default is not inspect.Parameter.empty, (
        f"_invoke_together{signature} has no default {DIRECTORIES_PARAMETER}: a caller of one directory must name it"
    )


def _own_directories(*, root: Path, count: int) -> List[Path]:
    """``count`` working directories under ``root``, created, one per process started together."""
    directories = [root / OWN_DIRECTORY_TEMPLATE.format(index=index) for index in range(count)]
    for directory in directories:
        directory.mkdir()
    return directories


def _assert_ran_in(*, answers: Sequence[Any], directories: Sequence[Path]) -> None:
    """Each of ``answers``, the answer of a process of ``WORKING_DIRECTORY_PROGRAM``, exited 0 having written the
    directory at its place in ``directories``."""
    assert len(answers) == len(directories), f"{len(directories)} processes gave {len(answers)} answers"
    for answer, directory in zip(answers, directories):
        assert answer.returncode == PROCESS_EXIT_OK, f"a process exited {answer.returncode}: {answer.stderr!r}"
        written = Path(os.fsdecode(filename=answer.stdout))
        assert written.is_dir() and written.samefile(other_path=directory), (
            f"the process started for {directory} ran in {written}"
        )


def test_processes_started_together_each_start_in_their_own_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #93 AC-10.1 (DL-019): ``_invoke_together`` takes ``directories``, keyword-only with a default; given one
    directory per argv, ``subprocess.Popen`` replaced by a recorder, it starts each argv as it starts one, as a list
    with no shell, no ``env`` and no standard input, both streams captured as bytes, in that argv's own directory, and
    every one before it waits for the first; each ``communicate`` is bounded by ``SUBPROCESS_TIMEOUT_SECONDS``, and
    the answers come back in the argument order. Without ``directories``, one ``directory`` serves every argv, which
    ``test_processes_started_together_all_start_before_any_is_waited_for`` keeps proving unchanged."""
    forge = _ephemeral()
    _require(module=forge, names=TOGETHER_SYMBOLS)
    _assert_takes_directories(function=forge._invoke_together)
    directories = _own_directories(root=tmp_path, count=len(TOGETHER_SCRIPTS))
    recorder = _together_recorder(monkeypatch=monkeypatch, forge=forge, scripted=TOGETHER_SCRIPTS)

    answers = list(
        forge._invoke_together(
            argv_lists=[list(argv) for argv, _ in TOGETHER_SCRIPTS], directory=None, directories=directories
        )
    )

    expected = [(script.returncode, script.stdout, script.stderr) for _, script in TOGETHER_SCRIPTS]
    answered = [(answer.returncode, answer.stdout, answer.stderr) for answer in answers]
    assert answered == expected, f"_invoke_together answered {answered}, not the processes' answers in order"
    assert len(recorder.calls) == len(TOGETHER_SCRIPTS), (
        f"{len(TOGETHER_SCRIPTS)} argv lists started {len(recorder.calls)} processes"
    )
    assert sorted(recorder.started()) == list(range(len(TOGETHER_SCRIPTS))), (
        f"the processes started were {recorder.started()}, not every argv list once"
    )
    for call in recorder.calls:
        own = directories[recorder.argv_lists.index(_popen_argv(call=call))]
        _assert_started_as_a_list(call=call, directory=own)
    _assert_started_before_waiting(recorder=recorder)
    _assert_bounded(recorder=recorder, bound=forge.SUBPROCESS_TIMEOUT_SECONDS)


def test_each_process_started_together_runs_in_its_own_directory(tmp_path: Path) -> None:
    """Issue #93 AC-10.1 (DL-019): this interpreter, started by ``_invoke_together`` with one argv, the same for each
    process, and ``directories``, one directory per process, writes its working directory: each answer, in the
    argument order, names its own directory. The same argv given one ``directory`` and no ``directories`` runs every
    process in that directory."""
    forge = _ephemeral()
    _require(module=forge, names=TOGETHER_SYMBOLS)
    _assert_takes_directories(function=forge._invoke_together)
    directories = _own_directories(root=tmp_path, count=len(TOGETHER_SCRIPTS))
    argv = [sys.executable, ISOLATED_OPTION, PROGRAM_OPTION, WORKING_DIRECTORY_PROGRAM]

    own = forge._invoke_together(argv_lists=[argv for _ in directories], directory=None, directories=directories)
    shared = forge._invoke_together(
        argv_lists=[argv for _ in range(SHARED_DIRECTORY_PROCESSES)], directory=directories[0]
    )

    _assert_ran_in(answers=own, directories=directories)
    _assert_ran_in(answers=shared, directories=[directories[0]] * SHARED_DIRECTORY_PROCESSES)


# ---------------------------------------------------------------------------------------------------------------------
# A GitHub 5xx to a creation or to the teardown's deletion (issue #215)
# ---------------------------------------------------------------------------------------------------------------------

#: Issue #215: the bound, the pause and the answer pattern of a 5xx, which every row of the recovery needs.
SERVER_ERROR_SYMBOLS = (
    "ForgeCommandError",
    "SERVER_ERROR_ATTEMPTS",
    "SERVER_ERROR_PAUSE_SECONDS",
    "SERVER_ERROR_ANSWER",
)
TEARDOWN_RESEND_SYMBOLS = (*TEARDOWN_SYMBOLS, *SERVER_ERROR_SYMBOLS)
PULL_REQUEST_HELPER = "create_pull_request"
ISSUE_HELPER = "create_issue"

#: The product wrapper's answer to a request GitHub refused: ``_run_command`` logs ``transport._failed``'s message
#: under ``LOG_FORMAT`` (``%(levelname)s: %(message)s``), the URL rendered by ``render_url`` (``json.dumps``), then,
#: for an error body, a ``Details:`` record of it indented as ``JSON_INDENT``; ``print_json`` prints a record the same.
API_ROOT = "https://api.github.com"
FAILED_REQUEST = "GitHub API {method} {url} failed: HTTP {status}"
ERROR_PREFIX = "ERROR: "
DETAILS_PREFIX = "Details: "
JSON_INDENT = 2
METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_DELETE = "DELETE"
#: Issue #215 AC-3, AC-4: the 5xx statuses a creation or a deletion is answered with. 500 is what GitHub answered in CI
#: runs 52869929623 and 52873764461; 502, 503 and 504 are the transport's ``TRANSIENT_STATUSES``, resent only for a
#: GET, HEAD or PUT, so a POST or DELETE answered one reaches the fixture as it came; 599 is the class's last status, so
#: an answer pattern that lists statuses rather than matching ``HTTP 5xx`` fails.
SERVER_ERROR_STATUSES = (500, 502, 503, 504, 599)
#: The 5xx of the single-value rows; AC-6's earlier attempts answer another, so its last ``ERROR:`` line is the one
#: that differs.
SERVER_ERROR_STATUS = 500
EARLIER_SERVER_ERROR_STATUS = 503
VALIDATION_STATUS = 422
#: A call that sends more invocations than this fails the test, so one that never stops resending ends.
SENT_CAP = 64

# The repository the helpers' records belong to, the records' fields and the read-backs' queries (``list_prs.py``,
# ``_issue_list.py``).
FORGE_REPOSITORY = f"{TEST_ORGANIZATION}/{EPHEMERAL_PREFIX}forge-support"
PULLS_PATH = f"/repos/{FORGE_REPOSITORY}/pulls"
ISSUES_PATH = f"/repos/{FORGE_REPOSITORY}/issues"
HTML_ROOT = "https://github.com"
QUERY_HEAD = "head"
QUERY_STATE = "state"
QUERY_PER_PAGE = "per_page"
PER_PAGE = 100
QUERY_SEPARATOR = "?"
HEAD_SEPARATOR = ":"
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_BODY = "body"
FIELD_STATE = "state"
FIELD_HTML_URL = "html_url"
FIELD_HEAD = "head"
FIELD_BASE = "base"
FIELD_REF = "ref"
FIELD_SHA = "sha"
FIELD_LABELS = "labels"
FIELD_MESSAGE = "message"
FIELD_ERRORS = "errors"
FIELD_RESOURCE = "resource"
FIELD_CODE = "code"
FIELD_FIELD = "field"
FIELD_STATUS = "status"
STATE_OPEN = "open"
STATE_ALL = "all"
CREATED_NUMBER = 8
OTHER_NUMBER = 7
SECOND_NUMBER = 9

# The commands the helpers send and the options of what a test gives them.
CREATE_PR_COMMAND = "create-pr"
LIST_PRS_COMMAND = "list-prs"
CREATE_ISSUE_COMMAND = "create-issue"
ISSUE_GROUP = "issue"
ISSUE_LIST_VERB = "list"
HEAD_OPTION = "--head"
BASE_OPTION = "--base"
TITLE_OPTION = "--title"
BODY_OPTION = "--body"
LABELS_OPTION = "--labels"
STATE_OPTION = "--state"

PULL_HEAD = "forge-support-head"
PULL_BASE = DEFAULT_BRANCH
PULL_TITLE = "The forge support test's pull request"
PULL_BODY = "Opened by the forge support test of issue #215."
PULL_HEAD_SHA = "4ead" * 10
#: ``create_pull_request``'s creation, in the order of today's ``create-pr`` sites, and its read-back.
CREATE_PR_ARGUMENTS = (
    CREATE_PR_COMMAND,
    HEAD_OPTION,
    PULL_HEAD,
    BASE_OPTION,
    PULL_BASE,
    TITLE_OPTION,
    PULL_TITLE,
    BODY_OPTION,
    PULL_BODY,
)
LIST_PRS_ARGUMENTS = (LIST_PRS_COMMAND, HEAD_OPTION, PULL_HEAD)

ISSUE_TITLE = "The forge support test's issue"
OTHER_ISSUE_TITLE = "Another issue of the repository"
ISSUE_BODY = "Opened by the forge support test of issue #215."
ISSUE_LABEL = "forge-support"
ISSUE_CREATED_AT = "2026-12-31T01:00:00Z"
#: The options a ``create_issue`` caller gives; the helper sends ``create-issue`` and them, and reads back by its title.
ISSUE_OPTIONS = (TITLE_OPTION, ISSUE_TITLE, BODY_OPTION, ISSUE_BODY, LABELS_OPTION, ISSUE_LABEL)
CREATE_ISSUE_ARGUMENTS = (CREATE_ISSUE_COMMAND, *ISSUE_OPTIONS)
ISSUE_LIST_ARGUMENTS = (ISSUE_GROUP, ISSUE_LIST_VERB, STATE_OPTION, STATE_ALL)

# AC-2: how the read-back that follows a 5xx fails to name one record.
READ_BACK_FAILED = "a-failed-read-back"
READ_BACK_OF_TWO = "a-read-back-listing-two"
#: AC-2: what a read-back prints that is no JSON array of records: the created record as an object, an array holding a
#: number alone, and the records listing exactly one beside a text (so a guard that asks whether any item is a record,
#: rather than every one, lets it through); and the phrase of the ``ForgeCommandError`` each raises.
READ_BACK_AN_OBJECT = "an-object"
READ_BACK_A_NUMBER_ALONE = "an-array-holding-a-number"
READ_BACK_RECORDS_BESIDE_A_TEXT = "records-beside-a-text"
NON_RECORD_TEXT = "not a record"
NO_ARRAY_OF_RECORDS = "printed no array of records"


@dataclass(frozen=True)
class _Sent:
    """One invocation a call sent, and how many pauses the module's ``time`` had noted before it."""

    arguments: Tuple[str, ...]
    pauses_before: int


def _sent(*, arguments: Sequence[str], pauses_before: int) -> _Sent:
    """The ``_Sent`` of ``arguments`` after ``pauses_before`` pauses."""
    return _Sent(arguments=tuple(arguments), pauses_before=pauses_before)


def _printed(*, value: Any) -> _Answer:
    """A successful invocation printing ``value`` as the wrapper's ``print_json`` does: indented JSON and a line end."""
    return _Answer(returncode=0, stdout=json.dumps(obj=value, indent=JSON_INDENT) + LINE_END)


def _failed_request(*, method: str, path: str, status: int) -> str:
    """``transport._failed``'s message for a ``method`` request of the API's ``path`` answered ``status``."""
    return FAILED_REQUEST.format(method=method, url=json.dumps(obj=API_ROOT + path), status=status)


def _refused(*, method: str, path: str, status: int, details: Optional[Mapping[str, Any]] = None) -> _Answer:
    """The product wrapper's answer to a ``method`` request of ``path`` GitHub answered ``status``: exit 1, its
    ``ERROR:`` line, and, for an error body ``details``, the ``ERROR: Details:`` record ``_run_command`` adds."""
    stderr = ERROR_PREFIX + _failed_request(method=method, path=path, status=status) + LINE_END
    if details is not None:
        stderr += ERROR_PREFIX + DETAILS_PREFIX + json.dumps(obj=details, indent=JSON_INDENT) + LINE_END
    return _Answer(returncode=WRAPPER_API_FAILURE, stderr=stderr)


def _validation_error(*, resource: str, message: str) -> Dict[str, Any]:
    """GitHub's ``validation-error`` body of a refused creation of ``resource``."""
    return {
        FIELD_MESSAGE: "Validation Failed",
        FIELD_ERRORS: [{FIELD_RESOURCE: resource, FIELD_CODE: "custom", FIELD_MESSAGE: message}],
        FIELD_STATUS: str(VALIDATION_STATUS),
    }


def _pull_record(*, number: int) -> Dict[str, Any]:
    """Pull request ``number`` of ``PULL_HEAD`` into ``PULL_BASE`` as ``create-pr`` prints it and ``list-prs`` lists it
    (``pull-request`` and ``pull-request-simple`` both hold these fields)."""
    return {
        FIELD_NUMBER: number,
        FIELD_TITLE: PULL_TITLE,
        FIELD_BODY: PULL_BODY,
        FIELD_STATE: STATE_OPEN,
        FIELD_HTML_URL: f"{HTML_ROOT}/{FORGE_REPOSITORY}/pull/{number}",
        FIELD_HEAD: {FIELD_REF: PULL_HEAD, FIELD_SHA: PULL_HEAD_SHA},
        FIELD_BASE: {FIELD_REF: PULL_BASE},
    }


def _issue_record(*, number: int, title: str) -> Dict[str, Any]:
    """Issue ``number`` titled ``title`` as ``create-issue`` prints it and ``issue list`` lists it (``issue``)."""
    return {
        FIELD_NUMBER: number,
        FIELD_TITLE: title,
        FIELD_BODY: ISSUE_BODY,
        FIELD_STATE: STATE_OPEN,
        FIELD_LABELS: [{FIELD_NAME: ISSUE_LABEL}],
        FIELD_HTML_URL: f"{HTML_ROOT}/{FORGE_REPOSITORY}/issues/{number}",
        FIELD_CREATED_AT: ISSUE_CREATED_AT,
    }


def _send_pull_request(*, forge: ModuleType, wrapper: Any) -> Any:
    """``create_pull_request`` of ``PULL_HEAD`` into ``PULL_BASE``, titled ``PULL_TITLE``, with ``PULL_BODY``."""
    return forge.create_pull_request(wrapper=wrapper, head=PULL_HEAD, base=PULL_BASE, title=PULL_TITLE, body=PULL_BODY)


def _send_issue(*, forge: ModuleType, wrapper: Any) -> Any:
    """``create_issue`` of ``ISSUE_OPTIONS``, read back by ``ISSUE_TITLE``."""
    return forge.create_issue(wrapper=wrapper, arguments=list(ISSUE_OPTIONS), title=ISSUE_TITLE)


@dataclass(frozen=True)
class _HelperCase:
    """One creation helper of ``ephemeral.py`` as the issue #215 rows drive it: its name and how a test calls it
    (``send``), the creation and the read-back it sends and the API paths they request, the record a successful
    creation prints and the helper answers, the read-back listing none, exactly one and two of it (each beside a record
    of another title where the helper keeps its caller's title), and GitHub's body of a refused creation."""

    function: str
    send: Callable[..., Any]
    creation: Tuple[str, ...]
    read_back: Tuple[str, ...]
    creation_path: str
    read_back_path: str
    created: Mapping[str, Any]
    listing_none: Tuple[Mapping[str, Any], ...]
    listing_one: Tuple[Mapping[str, Any], ...]
    listing_two: Tuple[Mapping[str, Any], ...]
    refusal_details: Mapping[str, Any]


PULL_REQUEST_CASE = _HelperCase(
    function=PULL_REQUEST_HELPER,
    send=_send_pull_request,
    creation=CREATE_PR_ARGUMENTS,
    read_back=LIST_PRS_ARGUMENTS,
    creation_path=PULLS_PATH,
    read_back_path=PULLS_PATH
    + QUERY_SEPARATOR
    + urlencode(
        query={
            QUERY_HEAD: TEST_ORGANIZATION + HEAD_SEPARATOR + PULL_HEAD,
            QUERY_STATE: STATE_OPEN,
            QUERY_PER_PAGE: PER_PAGE,
        },
        doseq=True,
    ),
    created=_pull_record(number=CREATED_NUMBER),
    listing_none=(),
    listing_one=(_pull_record(number=CREATED_NUMBER),),
    listing_two=(_pull_record(number=CREATED_NUMBER), _pull_record(number=SECOND_NUMBER)),
    refusal_details=_validation_error(
        resource="PullRequest",
        message=f"A pull request already exists for {TEST_ORGANIZATION}{HEAD_SEPARATOR}{PULL_HEAD}.",
    ),
)
ISSUE_CASE = _HelperCase(
    function=ISSUE_HELPER,
    send=_send_issue,
    creation=CREATE_ISSUE_ARGUMENTS,
    read_back=ISSUE_LIST_ARGUMENTS,
    creation_path=ISSUES_PATH,
    read_back_path=ISSUES_PATH
    + QUERY_SEPARATOR
    + urlencode(query={QUERY_STATE: STATE_ALL, QUERY_PER_PAGE: PER_PAGE}, doseq=True),
    created=_issue_record(number=CREATED_NUMBER, title=ISSUE_TITLE),
    listing_none=(_issue_record(number=OTHER_NUMBER, title=OTHER_ISSUE_TITLE),),
    listing_one=(
        _issue_record(number=OTHER_NUMBER, title=OTHER_ISSUE_TITLE),
        _issue_record(number=CREATED_NUMBER, title=ISSUE_TITLE),
    ),
    listing_two=(
        _issue_record(number=OTHER_NUMBER, title=OTHER_ISSUE_TITLE),
        _issue_record(number=CREATED_NUMBER, title=ISSUE_TITLE),
        _issue_record(number=SECOND_NUMBER, title=ISSUE_TITLE),
    ),
    refusal_details=_validation_error(resource="Label", message=f"The label {ISSUE_LABEL} is invalid."),
)
HELPER_CASES = (
    pytest.param(PULL_REQUEST_CASE, id=PULL_REQUEST_HELPER),
    pytest.param(ISSUE_CASE, id=ISSUE_HELPER),
)
SERVER_ERROR_CASES = tuple(pytest.param(status, id=f"HTTP-{status}") for status in SERVER_ERROR_STATUSES)


class _ServerErrorScript:
    """The forge a helper or the teardown meets under a GitHub 5xx. Each invocation is answered by its ``key``, here
    its command (its first argument): the n-th invocation of a key gets the n-th of ``answers[<key>]``, the last one
    repeating once they are spent, so a call that sends more than the row expects is seen in ``timeline``, where each
    invocation is noted with the pauses ``pauses`` had noted before it. A key without answers, or more than
    ``SENT_CAP`` invocations, fails the test."""

    def __init__(self, *, answers: Mapping[str, Sequence[_Answer]], pauses: _NotedPauses) -> None:
        self.answers = {key: list(scripted) for key, scripted in answers.items()}
        self.pauses = pauses
        self.timeline: List[_Sent] = []

    def key(self, *, arguments: Sequence[str]) -> str:
        """What ``answers`` is looked up by for an invocation of ``arguments``: its command, the first argument."""
        return arguments[0] if arguments else ""

    def answer(self, *, arguments: List[str]) -> _Answer:
        """The script of the call's ``RecordingWrapperRunner``."""
        self.timeline.append(_sent(arguments=arguments, pauses_before=len(self.pauses.pauses)))
        assert len(self.timeline) <= SENT_CAP, f"the call sent more than {SENT_CAP} invocations: {self.timeline}"
        key = self.key(arguments=arguments)
        scripted = self.answers.get(key)
        assert scripted, f"the call sent an invocation the test scripted no answer for: {arguments}"
        sent = sum(1 for entry in self.timeline if self.key(arguments=entry.arguments) == key)
        return scripted[min(sent, len(scripted)) - 1]


@dataclass(frozen=True)
class _ServerErrorForge:
    """A ``RecordingWrapperRunner`` answered by a ``_ServerErrorScript``, and the ``_NotedPauses`` that stands in for
    the ``time`` of ``ephemeral.py``."""

    wrapper: Any
    script: _ServerErrorScript
    pauses: _NotedPauses


def _server_error_forge(
    *,
    forge: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    answers: Mapping[str, Sequence[_Answer]],
    script_type: Callable[..., _ServerErrorScript] = _ServerErrorScript,
) -> _ServerErrorForge:
    """``answers`` scripted (``script_type``, ``_ServerErrorScript`` unless a row keys its answers otherwise) behind a
    ``RecordingWrapperRunner`` of ``forge``, with ``_NotedPauses`` put in place of its ``time`` through
    ``monkeypatch``."""
    pauses = _NotedPauses()
    monkeypatch.setattr(target=forge, name=TIME_ATTRIBUTE, value=pauses)
    script = script_type(answers=answers, pauses=pauses)
    return _ServerErrorForge(wrapper=_recording_runner(forge=forge, script=script.answer), script=script, pauses=pauses)


def _helper_answers(
    *, case: _HelperCase, creations: Sequence[_Answer], read_backs: Sequence[_Answer]
) -> Dict[str, List[_Answer]]:
    """The script of ``case``'s helper: its creations answered with ``creations``, its read-backs with
    ``read_backs``."""
    return {case.creation[0]: list(creations), case.read_back[0]: list(read_backs)}


def _assert_paused(*, forge: ModuleType, forged: _ServerErrorForge, count: int) -> None:
    """The call paused exactly ``count`` times, each ``SERVER_ERROR_PAUSE_SECONDS``, through the module's ``time``."""
    expected = [forge.SERVER_ERROR_PAUSE_SECONDS] * count
    assert forged.pauses.pauses == expected, f"the call paused {forged.pauses.pauses}, not {expected}"


def _assert_sent(*, forged: _ServerErrorForge, expected: Sequence[_Sent]) -> None:
    """The call sent exactly ``expected``, in order, each after the pauses it names."""
    assert forged.script.timeline == list(expected), f"the call sent {forged.script.timeline}, not {list(expected)}"


def _this_runs_deletion(*, run_id: str) -> Tuple[str, List[str]]:
    """This run's repository name and its ``call repos/delete``."""
    name = EPHEMERAL_PREFIX + run_id
    return name, _deletion(owner=TEST_ORGANIZATION, name=name)


def _tear_down(*, forge: ModuleType, wrapper: Any, run_id: str) -> Optional[BaseException]:
    """``delete_ephemeral`` of this run's created record through ``wrapper``: the ``ForgeSuiteError`` it raised, else
    ``None``, so that a row expecting no raise fails on its own assertion."""
    created = forge.CreatedRepository(
        owner=TEST_ORGANIZATION, name=EPHEMERAL_PREFIX + run_id, default_branch=DEFAULT_BRANCH
    )
    try:
        forge.delete_ephemeral(wrapper=wrapper, created=created, run_id=run_id)
    except forge.ForgeSuiteError as raised:
        return raised
    return None


def _repository_path(*, name: str) -> str:
    """The API path of the test organization's repository ``name``, which ``call repos/delete`` requests."""
    return f"/repos/{TEST_ORGANIZATION}/{name}"


def _names_the_count(*, message: str, count: int) -> bool:
    """Whether ``message`` holds ``count`` as a number of its own."""
    return re.search(pattern=rf"\b{count}\b", string=message) is not None


@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_creation_answered_5xx_is_read_back_and_the_one_listed_answered(
    monkeypatch: pytest.MonkeyPatch, case: _HelperCase
) -> None:
    """Issue #215 AC-1, AC-2: a helper's creation answered HTTP 500 is followed, after one pause of
    ``SERVER_ERROR_PAUSE_SECONDS``, by its read-back before anything else (``list-prs --head <head>``, ``issue list
    --state all``); a read-back listing exactly one, for ``create_issue`` beside an issue of another title, is answered,
    and no further creation is sent."""
    forge = _ephemeral()
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[_refused(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS)],
            read_backs=[_printed(value=list(case.listing_one))],
        ),
    )

    answer = case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[_sent(arguments=case.creation, pauses_before=0), _sent(arguments=case.read_back, pauses_before=1)],
    )
    _assert_paused(forge=forge, forged=forged, count=1)
    assert answer == case.created, f"{case.function} answered {answer!r}, not the one listed {case.created!r}"


@pytest.mark.parametrize(argnames="outcome", argvalues=(READ_BACK_FAILED, READ_BACK_OF_TWO))
@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_failed_or_ambiguous_read_back_raises(
    monkeypatch: pytest.MonkeyPatch, case: _HelperCase, outcome: str
) -> None:
    """Issue #215 AC-2: after a creation answered HTTP 500, a read-back that fails (its GET answered HTTP 500 too), or
    that lists two (for ``create_issue``, two of its title), raises ``ForgeCommandError``, and nothing is sent after
    it."""
    forge = _ephemeral()
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    read_back = (
        _refused(method=METHOD_GET, path=case.read_back_path, status=SERVER_ERROR_STATUS)
        if outcome == READ_BACK_FAILED
        else _printed(value=list(case.listing_two))
    )
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[_refused(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS)],
            read_backs=[read_back],
        ),
    )

    with pytest.raises(expected_exception=forge.ForgeCommandError):
        case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[_sent(arguments=case.creation, pauses_before=0), _sent(arguments=case.read_back, pauses_before=1)],
    )
    _assert_paused(forge=forge, forged=forged, count=1)


def _no_array_of_records(*, case: _HelperCase, printing: str) -> Any:
    """The JSON ``case``'s read-back prints for ``printing``: ``case``'s created record as an object, an array holding
    ``CREATED_NUMBER`` alone, or ``case``'s records listing exactly one beside ``NON_RECORD_TEXT``."""
    printed = {
        READ_BACK_AN_OBJECT: dict(case.created),
        READ_BACK_A_NUMBER_ALONE: [CREATED_NUMBER],
        READ_BACK_RECORDS_BESIDE_A_TEXT: [*case.listing_one, NON_RECORD_TEXT],
    }
    return printed[printing]


@pytest.mark.parametrize(
    argnames="printing",
    argvalues=(READ_BACK_AN_OBJECT, READ_BACK_A_NUMBER_ALONE, READ_BACK_RECORDS_BESIDE_A_TEXT),
)
@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_read_back_printing_no_array_of_records_raises(
    monkeypatch: pytest.MonkeyPatch, case: _HelperCase, printing: str
) -> None:
    """Issue #215 AC-2: after a creation answered HTTP 500, a read-back that succeeds but prints no JSON array of
    records (an object, an array holding a number, records beside a text) raises ``ForgeCommandError`` saying it printed
    no array of records, and nothing is sent after it: no resend of the creation (a resend is scripted to succeed)."""
    forge = _ephemeral()
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[
                _refused(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS),
                _printed(value=case.created),
            ],
            read_backs=[_printed(value=_no_array_of_records(case=case, printing=printing))],
        ),
    )

    with pytest.raises(expected_exception=forge.ForgeCommandError) as raised:
        case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[_sent(arguments=case.creation, pauses_before=0), _sent(arguments=case.read_back, pauses_before=1)],
    )
    _assert_paused(forge=forge, forged=forged, count=1)
    message = str(raised.value)
    assert NO_ARRAY_OF_RECORDS in message, f"the error does not say the read-back {NO_ARRAY_OF_RECORDS}: {message}"


@pytest.mark.parametrize(argnames="status", argvalues=SERVER_ERROR_CASES)
@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_creation_answered_5xx_and_listed_nowhere_is_resent(
    monkeypatch: pytest.MonkeyPatch, case: _HelperCase, status: int
) -> None:
    """Issue #215 AC-3: a creation answered ``status``, a 5xx, whose read-back lists none (for ``create_issue``, only an
    issue of another title), is resent as it was first sent, with the one pause before the read-back, and the helper
    answers what the successful resend printed."""
    forge = _ephemeral()
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[
                _refused(method=METHOD_POST, path=case.creation_path, status=status),
                _printed(value=case.created),
            ],
            read_backs=[_printed(value=list(case.listing_none))],
        ),
    )

    answer = case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=case.creation, pauses_before=0),
            _sent(arguments=case.read_back, pauses_before=1),
            _sent(arguments=case.creation, pauses_before=1),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=1)
    assert answer == case.created, f"{case.function} answered {answer!r}, not the resend's {case.created!r}"


@pytest.mark.parametrize(
    argnames="listed_again",
    argvalues=(pytest.param(True, id="listed-by-the-second-read-back"), pytest.param(False, id="listed-nowhere")),
)
def test_a_pull_request_resend_answered_422_is_read_back_once_more(
    monkeypatch: pytest.MonkeyPatch, listed_again: bool
) -> None:
    """Issue #215 AC-3: a ``create-pr`` answered HTTP 500, read back as none, whose resend GitHub refuses with 422 (a
    pull request of the head already exists), gets one more read-back after a second pause; listing exactly one, it is
    answered; listing none, ``ForgeCommandError`` is raised; either way no third creation is sent."""
    forge = _ephemeral()
    case = PULL_REQUEST_CASE
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[
                _refused(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS),
                _refused(
                    method=METHOD_POST,
                    path=case.creation_path,
                    status=VALIDATION_STATUS,
                    details=case.refusal_details,
                ),
            ],
            read_backs=[
                _printed(value=list(case.listing_none)),
                _printed(value=list(case.listing_one if listed_again else case.listing_none)),
            ],
        ),
    )

    if listed_again:
        answer = case.send(forge=forge, wrapper=forged.wrapper)
        assert answer == case.created, f"{case.function} answered {answer!r}, not the one listed {case.created!r}"
    else:
        with pytest.raises(expected_exception=forge.ForgeCommandError):
            case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=case.creation, pauses_before=0),
            _sent(arguments=case.read_back, pauses_before=1),
            _sent(arguments=case.creation, pauses_before=1),
            _sent(arguments=case.read_back, pauses_before=2),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=2)


@pytest.mark.parametrize(argnames="status", argvalues=SERVER_ERROR_CASES)
def test_a_deletion_answered_5xx_is_resent(monkeypatch: pytest.MonkeyPatch, status: int) -> None:
    """Issue #215 AC-4: the teardown's ``call repos/delete`` answered ``status``, a 5xx, is resent unchanged after one
    pause of ``SERVER_ERROR_PAUSE_SECONDS``; the resend succeeds and nothing is raised."""
    forge = _ephemeral()
    _require(module=forge, names=TEARDOWN_RESEND_SYMBOLS)
    run_id = _run_id()
    name, deletion = _this_runs_deletion(run_id=run_id)
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers={
            CALL_SUBCOMMAND: [
                _refused(method=METHOD_DELETE, path=_repository_path(name=name), status=status),
                SUCCESS,
            ]
        },
    )

    raised = _tear_down(forge=forge, wrapper=forged.wrapper, run_id=run_id)

    assert raised is None, f"the teardown whose deletion was answered HTTP {status} once raised {raised!r}"
    _assert_sent(
        forged=forged,
        expected=[_sent(arguments=deletion, pauses_before=0), _sent(arguments=deletion, pauses_before=1)],
    )
    _assert_paused(forge=forge, forged=forged, count=1)


@pytest.mark.parametrize(
    argnames="statuses",
    argvalues=(
        pytest.param((NOT_FOUND_STATUS,), id="a-404"),
        pytest.param((SERVER_ERROR_STATUS, NOT_FOUND_STATUS), id="a-5xx-then-a-404"),
    ),
)
def test_a_deletion_answered_404_counts_as_deleted(monkeypatch: pytest.MonkeyPatch, statuses: Tuple[int, ...]) -> None:
    """Issue #215 AC-5: a teardown deletion answered exit 1 with ``HTTP 404``, first or after a 5xx, counts the
    repository deleted: nothing is raised and no deletion is sent after the 404."""
    forge = _ephemeral()
    _require(module=forge, names=TEARDOWN_RESEND_SYMBOLS)
    run_id = _run_id()
    name, deletion = _this_runs_deletion(run_id=run_id)
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers={
            CALL_SUBCOMMAND: [
                _refused(method=METHOD_DELETE, path=_repository_path(name=name), status=status) for status in statuses
            ]
        },
    )

    raised = _tear_down(forge=forge, wrapper=forged.wrapper, run_id=run_id)

    assert raised is None, f"the teardown whose deletion was answered {statuses} raised {raised!r}"
    _assert_sent(
        forged=forged,
        expected=[_sent(arguments=deletion, pauses_before=sent) for sent in range(len(statuses))],
    )
    _assert_paused(forge=forge, forged=forged, count=len(statuses) - 1)


@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_creation_answered_5xx_at_every_attempt_raises_naming_the_last(
    monkeypatch: pytest.MonkeyPatch, case: _HelperCase
) -> None:
    """Issue #215 AC-6: a helper whose every creation is answered a 5xx and every read-back lists none sends
    ``SERVER_ERROR_ATTEMPTS`` creations, each followed by a pause and a read-back, then no further creation, and raises
    ``ForgeCommandError`` naming the last ``ERROR:`` line (``POST``, the URL, the status) and that count. The earlier
    creations are answered HTTP 503 and the last HTTP 500, so the last line is the one that differs."""
    forge = _ephemeral()
    _require(module=forge, names=(*SERVER_ERROR_SYMBOLS, case.function))
    attempts = forge.SERVER_ERROR_ATTEMPTS
    assert isinstance(attempts, int) and attempts > 1, f"SERVER_ERROR_ATTEMPTS is {attempts!r}: a 5xx is never resent"
    earlier = _refused(method=METHOD_POST, path=case.creation_path, status=EARLIER_SERVER_ERROR_STATUS)
    last = _refused(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS)
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[*([earlier] * (attempts - 1)), last],
            read_backs=[_printed(value=list(case.listing_none))],
        ),
    )

    with pytest.raises(expected_exception=forge.ForgeCommandError) as raised:
        case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(
        forged=forged,
        expected=[
            sent
            for attempt in range(attempts)
            for sent in (
                _sent(arguments=case.creation, pauses_before=attempt),
                _sent(arguments=case.read_back, pauses_before=attempt + 1),
            )
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=attempts)
    message = str(raised.value)
    last_line = _failed_request(method=METHOD_POST, path=case.creation_path, status=SERVER_ERROR_STATUS)
    assert last_line in message, f"the error does not name the last ERROR: line {last_line!r}: {message}"
    assert _names_the_count(message=message, count=attempts), f"the error does not name the {attempts} 5xx: {message}"


def test_a_deletion_answered_5xx_at_every_attempt_raises_naming_the_last(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #215 AC-6: a teardown whose every deletion is answered a 5xx sends ``SERVER_ERROR_ATTEMPTS`` deletions, a
    pause before each resend, then no further deletion, and raises ``ForgeCommandError`` naming the last ``ERROR:``
    line (``DELETE``, the URL, the status) and that count. The earlier deletions are answered HTTP 503 and the last
    HTTP 500, so the last line is the one that differs."""
    forge = _ephemeral()
    _require(module=forge, names=TEARDOWN_RESEND_SYMBOLS)
    attempts = forge.SERVER_ERROR_ATTEMPTS
    assert isinstance(attempts, int) and attempts > 1, f"SERVER_ERROR_ATTEMPTS is {attempts!r}: a 5xx is never resent"
    run_id = _run_id()
    name, deletion = _this_runs_deletion(run_id=run_id)
    path = _repository_path(name=name)
    earlier = _refused(method=METHOD_DELETE, path=path, status=EARLIER_SERVER_ERROR_STATUS)
    last = _refused(method=METHOD_DELETE, path=path, status=SERVER_ERROR_STATUS)
    forged = _server_error_forge(
        forge=forge, monkeypatch=monkeypatch, answers={CALL_SUBCOMMAND: [*([earlier] * (attempts - 1)), last]}
    )

    raised = _tear_down(forge=forge, wrapper=forged.wrapper, run_id=run_id)

    assert isinstance(raised, forge.ForgeCommandError), (
        f"the teardown whose every deletion was answered a 5xx raised {raised!r}, not ForgeCommandError"
    )
    _assert_sent(forged=forged, expected=[_sent(arguments=deletion, pauses_before=sent) for sent in range(attempts)])
    _assert_paused(forge=forge, forged=forged, count=attempts - 1)
    message = str(raised)
    last_line = _failed_request(method=METHOD_DELETE, path=path, status=SERVER_ERROR_STATUS)
    assert last_line in message, f"the error does not name the last ERROR: line {last_line!r}: {message}"
    assert _names_the_count(message=message, count=attempts), f"the error does not name the {attempts} 5xx: {message}"


@pytest.mark.parametrize(argnames="case", argvalues=HELPER_CASES)
def test_a_creation_answered_422_raises_on_its_first_answer(monkeypatch: pytest.MonkeyPatch, case: _HelperCase) -> None:
    """Issue #215 UB-3: a helper's first creation answered 422, a 4xx that is no rate limit, raises
    ``ForgeCommandError`` after that one invocation, with no read-back (scripted to list the record, so one would be
    answered) and no pause."""
    forge = _ephemeral()
    _require(module=forge, names=("ForgeCommandError", case.function))
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_helper_answers(
            case=case,
            creations=[
                _refused(
                    method=METHOD_POST,
                    path=case.creation_path,
                    status=VALIDATION_STATUS,
                    details=case.refusal_details,
                )
            ],
            read_backs=[_printed(value=list(case.listing_one))],
        ),
    )

    with pytest.raises(expected_exception=forge.ForgeCommandError):
        case.send(forge=forge, wrapper=forged.wrapper)

    _assert_sent(forged=forged, expected=[_sent(arguments=case.creation, pauses_before=0)])
    assert forged.pauses.pauses == [], f"the helper refused with 422 paused {forged.pauses.pauses}"


def test_a_deletion_answered_403_raises_after_one_invocation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #215 UB-3: a teardown deletion answered 403, a 4xx other than 404, raises ``ForgeCommandError`` after that
    one invocation, with no pause and no resend (a resend is scripted to succeed)."""
    forge = _ephemeral()
    _require(module=forge, names=(*TEARDOWN_SYMBOLS, "ForgeCommandError"))
    run_id = _run_id()
    name, deletion = _this_runs_deletion(run_id=run_id)
    forged = _server_error_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers={
            CALL_SUBCOMMAND: [
                _refused(method=METHOD_DELETE, path=_repository_path(name=name), status=FORBIDDEN_STATUS),
                SUCCESS,
            ]
        },
    )

    raised = _tear_down(forge=forge, wrapper=forged.wrapper, run_id=run_id)

    assert isinstance(raised, forge.ForgeCommandError), (
        f"the teardown whose deletion was answered 403 raised {raised!r}, not ForgeCommandError"
    )
    _assert_sent(forged=forged, expected=[_sent(arguments=deletion, pauses_before=0)])
    assert forged.pauses.pauses == [], f"the teardown refused with 403 paused {forged.pauses.pauses}"


# ---------------------------------------------------------------------------------------------------------------------
# A GitHub 5xx to the creation of a run's repository (issue #236)
# ---------------------------------------------------------------------------------------------------------------------

#: Issue #236 AC-5: what ``create_ephemeral``'s recovery needs of ``ephemeral.py``.
EPHEMERAL_CREATION_SYMBOLS = (
    *RUNNER_SYMBOLS,
    *SERVER_ERROR_SYMBOLS,
    "ForgeSuiteError",
    "ForgeSetupError",
    "CreatedRepository",
    "DETAIL_CREATED",
    "create_ephemeral",
)
#: The API path the creation requests (docs.github.com "Create an organization repository"), and GitHub's refusal of
#: a name the organization already holds: a resend's answer when the first creation, answered a 5xx, did create it.
ORGANIZATION_REPOSITORIES_PATH = f"/orgs/{TEST_ORGANIZATION}/repos"
REPOSITORY_RESOURCE = "Repository"
NAME_TAKEN_MESSAGE = "name already exists on this account"
#: What the name of a run's claims place adds to its repository's (issue #191 design C8): the listed neighbour whose
#: name starts with the run's own, so a read-back kept by anything but the whole name is seen.
CLAIMS_SUFFIX = "-claims"
LISTED_CREATED_AT = "2027-01-02T01:00:00Z"
CREATION_SERVER_ERROR = _refused(method=METHOD_POST, path=ORGANIZATION_REPOSITORIES_PATH, status=SERVER_ERROR_STATUS)
CREATION_NAME_TAKEN = _refused(
    method=METHOD_POST,
    path=ORGANIZATION_REPOSITORIES_PATH,
    status=VALIDATION_STATUS,
    details=_validation_error(resource=REPOSITORY_RESOURCE, message=NAME_TAKEN_MESSAGE),
)


class _OperationServerErrorScript(_ServerErrorScript):
    """A ``_ServerErrorScript`` that keys a ``call`` invocation by its operation id, its second argument: issue #236's
    creation ``call repos/create-in-org`` and its read-back ``call repos/list-for-org`` share the command, and each
    gets answers of its own. Any other invocation is keyed by its command, as ``_ServerErrorScript`` keys it."""

    def key(self, *, arguments: Sequence[str]) -> str:
        if len(arguments) > 1 and arguments[0] == CALL_SUBCOMMAND:
            return arguments[1]
        return super().key(arguments=arguments)


def _repository_listed(*, name: str, private: Any = True) -> Dict[str, Any]:
    """The test organization's repository ``name`` as ``call repos/list-for-org`` lists it (``minimal-repository``):
    the fields of ``_created_item``, ``private`` as given, and a ``created_at``."""
    return {**_created_item(name=name, private=private), FIELD_CREATED_AT: LISTED_CREATED_AT}


def _creation_answers(
    *, creations: Sequence[_Answer], listings: Sequence[Sequence[Mapping[str, Any]]]
) -> Dict[str, List[_Answer]]:
    """The script of ``create_ephemeral``, keyed by ``call``'s operation id: its creations answered with
    ``creations``, its read-backs printing ``listings`` in turn, as ``call`` prints a list."""
    return {
        CREATE_OPERATION: list(creations),
        LIST_OPERATION: [_printed(value=list(listing)) for listing in listings],
    }


def _creation_forge(
    *, forge: ModuleType, monkeypatch: pytest.MonkeyPatch, answers: Mapping[str, Sequence[_Answer]]
) -> _ServerErrorForge:
    """``_server_error_forge`` of ``answers``, keyed by ``call``'s operation id (``_OperationServerErrorScript``)."""
    return _server_error_forge(
        forge=forge, monkeypatch=monkeypatch, answers=answers, script_type=_OperationServerErrorScript
    )


def _create(*, forge: ModuleType, wrapper: Any, name: str) -> Tuple[Any, Optional[BaseException]]:
    """``create_ephemeral`` of ``name`` through ``wrapper``: the record it answered and ``None``, or ``None`` and the
    ``ForgeSuiteError`` it raised, so that a row fails on its own assertion whichever it does."""
    try:
        return forge.create_ephemeral(wrapper=wrapper, name=name), None
    except forge.ForgeSuiteError as raised:
        return None, raised


def _this_runs_name() -> str:
    """The name of this run's repository, ``sff-test-<run id>``."""
    return EPHEMERAL_PREFIX + _run_id()


def _record_of(*, forge: ModuleType, name: str) -> Any:
    """The ``CreatedRepository`` of the test organization's repository ``name``, as ``_created_item`` answers it."""
    return forge.CreatedRepository(owner=TEST_ORGANIZATION, name=name, default_branch=SEED_BRANCH)


def test_a_repository_creation_answered_5xx_is_read_back_and_the_listed_one_answered(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Issue #236 AC-5: ``create_ephemeral``'s creation answered HTTP 500 is followed, after one pause of
    ``SERVER_ERROR_PAUSE_SECONDS``, by ``call repos/list-for-org --path org=bestehorn-sff-test`` before anything else;
    the listing holds its repository after its claims place, whose name starts with its own, and the record of its
    repository is answered, with no further creation."""
    forge = _ephemeral()
    _require(module=forge, names=EPHEMERAL_CREATION_SYMBOLS)
    name = _this_runs_name()
    forged = _creation_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_creation_answers(
            creations=[CREATION_SERVER_ERROR],
            listings=[[_repository_listed(name=name + CLAIMS_SUFFIX), _repository_listed(name=name)]],
        ),
    )

    record, raised = _create(forge=forge, wrapper=forged.wrapper, name=name)

    assert raised is None, f"create_ephemeral whose creation was answered HTTP 500 raised {raised!r}"
    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=_creation(name=name), pauses_before=0),
            _sent(arguments=LISTING_ARGUMENTS, pauses_before=1),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=1)
    expected = _record_of(forge=forge, name=name)
    assert record == expected, f"create_ephemeral answered {record!r}, not the listed {expected!r}"


def test_a_repository_creation_answered_5xx_and_listed_nowhere_is_resent(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #236 AC-5: ``create_ephemeral``'s creation answered HTTP 500, whose read-back lists only its claims place,
    is resent as it was first sent, with the one pause before the read-back, and the record of what the successful
    resend printed is answered."""
    forge = _ephemeral()
    _require(module=forge, names=EPHEMERAL_CREATION_SYMBOLS)
    name = _this_runs_name()
    forged = _creation_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_creation_answers(
            creations=[CREATION_SERVER_ERROR, _printed(value=_created_item(name=name))],
            listings=[[_repository_listed(name=name + CLAIMS_SUFFIX)]],
        ),
    )

    record, raised = _create(forge=forge, wrapper=forged.wrapper, name=name)

    assert raised is None, f"create_ephemeral whose creation was answered HTTP 500 raised {raised!r}"
    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=_creation(name=name), pauses_before=0),
            _sent(arguments=LISTING_ARGUMENTS, pauses_before=1),
            _sent(arguments=_creation(name=name), pauses_before=1),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=1)
    expected = _record_of(forge=forge, name=name)
    assert record == expected, f"create_ephemeral answered {record!r}, not the resend's {expected!r}"


def test_a_repository_creation_resend_answered_422_is_read_back_once_more(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #236 AC-5: ``create_ephemeral``'s creation answered HTTP 500, read back as none, whose resend GitHub
    refuses with 422 (the organization holds the name: the first creation did create it), gets one more read-back
    after a second pause; it lists the repository alone, whose record is answered, and no third creation is sent."""
    forge = _ephemeral()
    _require(module=forge, names=EPHEMERAL_CREATION_SYMBOLS)
    name = _this_runs_name()
    forged = _creation_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_creation_answers(
            creations=[CREATION_SERVER_ERROR, CREATION_NAME_TAKEN],
            listings=[[], [_repository_listed(name=name)]],
        ),
    )

    record, raised = _create(forge=forge, wrapper=forged.wrapper, name=name)

    assert raised is None, f"create_ephemeral whose creation was answered HTTP 500, then 422, raised {raised!r}"
    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=_creation(name=name), pauses_before=0),
            _sent(arguments=LISTING_ARGUMENTS, pauses_before=1),
            _sent(arguments=_creation(name=name), pauses_before=1),
            _sent(arguments=LISTING_ARGUMENTS, pauses_before=2),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=2)
    expected = _record_of(forge=forge, name=name)
    assert record == expected, f"create_ephemeral answered {record!r}, not the listed {expected!r}"


@pytest.mark.parametrize(
    argnames="private", argvalues=(pytest.param(False, id="private-false"), pytest.param(None, id="private-null"))
)
def test_a_listed_repository_not_private_is_refused_keeping_its_record(
    monkeypatch: pytest.MonkeyPatch, private: Any
) -> None:
    """Issue #236 AC-5, UB-4: after a creation answered HTTP 500, a read-back listing the repository with ``private``
    false or null makes ``create_ephemeral`` raise ``ForgeSetupError`` whose ``details`` keep its record under
    ``DETAIL_CREATED``, so the teardown still deletes it; nothing is sent after the read-back (a resend is scripted to
    succeed)."""
    forge = _ephemeral()
    _require(module=forge, names=EPHEMERAL_CREATION_SYMBOLS)
    name = _this_runs_name()
    forged = _creation_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_creation_answers(
            creations=[CREATION_SERVER_ERROR, _printed(value=_created_item(name=name))],
            listings=[[_repository_listed(name=name, private=private)]],
        ),
    )

    _, raised = _create(forge=forge, wrapper=forged.wrapper, name=name)

    assert isinstance(raised, forge.ForgeSetupError), (
        f"create_ephemeral whose read-back listed its repository with private {private!r} raised {raised!r}, not "
        "ForgeSetupError"
    )
    kept = (raised.details or {}).get(forge.DETAIL_CREATED)
    expected = _record_of(forge=forge, name=name)
    assert kept == expected, f"the refusal's details keep {kept!r} under DETAIL_CREATED, not {expected!r}"
    _assert_sent(
        forged=forged,
        expected=[
            _sent(arguments=_creation(name=name), pauses_before=0),
            _sent(arguments=LISTING_ARGUMENTS, pauses_before=1),
        ],
    )
    _assert_paused(forge=forge, forged=forged, count=1)


def test_a_repository_creation_answered_422_raises_on_its_first_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Issue #236 UB-4: ``create_ephemeral``'s first creation answered 422, a 4xx that is no rate limit, raises
    ``ForgeCommandError`` after that one invocation, with no read-back (scripted to list the repository, so one would
    be answered) and no pause."""
    forge = _ephemeral()
    _require(module=forge, names=(*RUNNER_SYMBOLS, "ForgeSuiteError", "ForgeCommandError", "create_ephemeral"))
    name = _this_runs_name()
    forged = _creation_forge(
        forge=forge,
        monkeypatch=monkeypatch,
        answers=_creation_answers(creations=[CREATION_NAME_TAKEN], listings=[[_repository_listed(name=name)]]),
    )

    _, raised = _create(forge=forge, wrapper=forged.wrapper, name=name)

    assert isinstance(raised, forge.ForgeCommandError), (
        f"create_ephemeral whose first creation was answered 422 raised {raised!r}, not ForgeCommandError"
    )
    _assert_sent(forged=forged, expected=[_sent(arguments=_creation(name=name), pauses_before=0)])
    assert forged.pauses.pauses == [], f"create_ephemeral refused with 422 paused {forged.pauses.pauses}"
