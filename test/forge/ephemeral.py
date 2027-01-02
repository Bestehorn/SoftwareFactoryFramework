"""The forge suite's support module: what ``test/forge/`` runs beside pytest against the test organization (D10).

The forge suite (``test/forge/``, run by ``python scripts/run_tests.py --workers 1 test/forge``) drives the product
wrapper against an ephemeral ``sff-test-*`` repository of the test organization. This module holds the logic that
decides without the forge, so the default collection proves it (``test/test_forge_support.py``): the refusal of a
distributed run (D1), the per-command git credential helper (D3), the run id and the repository name it gives (D4),
where the test credential file is found, how its token is read and how the CI step writes it (D8), the teardown guard
and the leftover sweep (D9), and ``provision``, the context manager around one run's repository: it reads the test
token, prepares the clone, sweeps, creates and seeds the repository, and afterwards deletes it and removes the
workspace (D3 "The clone", D9). The runners are its one way out to a process (D10): ``SubprocessWrapperRunner`` starts
the product wrapper with the test marker, ``SubprocessGitRunner`` starts git, and the logic above takes a
``WrapperRunner`` or ``GitRunner``, so a test gives it a double; ``SubprocessWrapperRunner.run_together`` starts several
product-wrapper processes at once, through ``_invoke_together``, for the claim race tests (issue #101 D9
"Concurrency"), which can also give each process its own working directory (issue #93 DL-019). ``push_branch``
pushes one branch of the clone with one new file for the pull-request tests, ``forge_subcommands.py`` and
``forge_issue_search.py`` (issue #84 D10). ``create_pull_request`` and ``create_issue`` are the suite's one way to open
a pull request or an issue: a creation GitHub answers a 5xx is read back before it is resent, within
``SERVER_ERROR_ATTEMPTS``, and the teardown resends its deletion the same way (issue #215); ``create_ephemeral`` sends
the creation of a run's repository through the same recovery (issue #236 AC-5). ``claims_repository`` and
``companion_repository`` are the context managers around a run's second repositories, the claims place of the team
claim race (issue #191 design C8) and the companion of the companion session (issue #186 design C8): named by
``claims_name`` and ``companion_name``, each created as the run's repository is and deleted through the one guard and
resend loop every teardown shares, ``_delete_owned``, both through ``_run_repository``. ``prepare_companion_checkout``
prepares the companion's checkout with the credential helper and the commit identity in its local git config, and
``target_path_arguments`` gives the ``call`` path parameters naming the run's repository (issue #186 design C8).

Loaded by path, never imported by name and never collected: its name matches neither the default ``python_files`` nor
the suite's ``forge_*.py``, and under ``--import-mode=importlib`` a test directory's utility module is not importable.
It imports only the standard library at module level; the product wrapper, whose constants it reads, is loaded by path
on first use (``product_wrapper``). No function logs or prints a token.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import logging
import re
import shutil
import stat
import subprocess
import sys
import time
import uuid
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

# D1: xdist's ``worker_id`` fixture is ``master`` when xdist does not distribute; a worker's is ``gw<n>``.
CONTROLLER_WORKER_ID = "master"
FORGE_COMMAND = "python scripts/run_tests.py --workers 1 test/forge"

# D3 and D8: the credential files, relative to a working tree.
CREDENTIALS_DIRECTORY = Path("credentials")
#: The file the product wrapper reads its token from; the suite writes it only under its clone (UB-2).
CLONE_CREDENTIAL_FILE = CREDENTIALS_DIRECTORY / "github-pat.txt"
#: The operator's test token for the test organization, git-ignored like every file of ``credentials/``.
TEST_CREDENTIAL_FILE = CREDENTIALS_DIRECTORY / "github-sff-testing-pat.txt"
#: The test credential's setup note (D7), which every refusal of the test credential file points to.
SETUP_NOTE = "docs/forge-suite.md"

# D3: the global git options of an authenticated command. The empty value empties the helper list, so no configured
# helper (Git Credential Manager) is asked; the github.com helper is a shell snippet that answers only ``get``, from
# the clone's credential file, through the shell built-ins ``read`` and ``printf``.
CONFIG_OPTION = "-c"
HELPER_RESET = "credential.helper="
GITHUB_HELPER_KEY = "credential.https://github.com.helper"
CONFIG_ASSIGNMENT = "="
ACCESS_TOKEN_USERNAME = "x-access-token"
SHELL_QUOTE = "'"
HELPER_SNIPPET = (
    '!f() {{ test "$1" = get || return 0; read -r t < \'{credential}\' || test -n "$t"; '
    "printf 'username={username}\\npassword=%s\\n' \"$t\"; }}; f"
)

# D8: the main working tree is the parent of git's common directory, asked of git in the checkout.
GIT = "git"
GIT_COMMON_DIR_ARGUMENTS = ("rev-parse", "--path-format=absolute", "--git-common-dir")
GIT_EXIT_OK = 0
SECRET_NAME = "SFF_TEST_TOKEN"  # pragma: allowlist secret
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
#: The line ends ``subprocess.run`` in text mode, ``_invoke``'s capture, translates to ``LINE_END``
#: (``Popen._translate_newlines``); ``run_together`` translates the bytes it captures the same way (issue #101 D9).
WINDOWS_LINE_END = "\r\n"
CARRIAGE_RETURN = "\r"
#: The bound of every subprocess the suite starts.
SUBPROCESS_TIMEOUT_SECONDS = 300

#: D8: the working tree holding the suite, the repository root above ``test/forge/``: the ``checkout`` whose test
#: credential file a run reads.
CHECKOUT = Path(__file__).resolve().parents[2]
# D10: the product entry script the suite starts, and the fixed ``sys.modules`` key of its by-path load, whose
# ``TEST_MARKER_OPTION`` and ``EPHEMERAL_REPOSITORY_PREFIX`` this module reads rather than redefines.
PRODUCT_WRAPPER = CHECKOUT / "src" / "payload" / "scripts" / "github_wrapper.py"
PRODUCT_WRAPPER_MODULE = "forge_product_wrapper"
INTERPRETER_OPTION = "-X"
# D3, D10: every git command's working tree option and the suite's commit identity (a runner has no global one), with
# signing off, so no commit asks for a signing key on a machine whose git configuration signs (DL-003).
GIT_DIRECTORY_OPTION = "-C"
COMMIT_USER_NAME = "SFF Forge Suite"
COMMIT_USER_EMAIL = "forge-suite@example.invalid"
COMMIT_SIGNING = "false"
COMMIT_IDENTITY = (
    CONFIG_OPTION,
    f"user.name{CONFIG_ASSIGNMENT}{COMMIT_USER_NAME}",
    CONFIG_OPTION,
    f"user.email{CONFIG_ASSIGNMENT}{COMMIT_USER_EMAIL}",
    CONFIG_OPTION,
    f"commit.gpgSign{CONFIG_ASSIGNMENT}{COMMIT_SIGNING}",
)

# D4, D5: the run id, the UTC time of its creation then a random part, and the test organization, the one place the
# suite names it.
RUN_ID_TIME_FORMAT = "%Y%m%d%H%M%S"
RUN_ID_SEPARATOR = "-"
TEST_ORGANIZATION = "bestehorn-sff-test"
#: Issue #191 design C8: what the name of a run's claims place adds to the name of its repository.
CLAIMS_SUFFIX = "-claims"
#: Issue #186 design C8: what the name of a run's companion adds to the name of its repository.
COMPANION_SUFFIX = "-companion"

# D9: the records the teardown and the sweep send, as ``call`` arguments, and the listed repository's fields
# (docs.github.com "List organization repositories").
CALL_SUBCOMMAND = "call"
REPOSITORY_DELETE = "repos/delete"
REPOSITORY_LISTING = "repos/list-for-org"
PATH_OPTION = "--path"
PARAMETER_ASSIGNMENT = "="
OWNER_PARAMETER = "owner"
REPO_PARAMETER = "repo"
ORG_PARAMETER = "org"
FIELD_OWNER = "owner"
FIELD_LOGIN = "login"
FIELD_NAME = "name"
FIELD_CREATED_AT = "created_at"
CREATED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
FULL_NAME_SEPARATOR = "/"
#: A repository the test organization holds under the prefix is a leftover once it is older than this.
LEFTOVER_AGE = timedelta(days=1)
WRAPPER_EXIT_OK = 0
#: The product wrapper's exit on a ``GitHubAPIError``, and the status its ``ERROR:`` line names for a repository that
#: no longer exists (``transport._http_failure``: ``... failed: HTTP <status>``).
WRAPPER_API_FAILURE = 1
NOT_FOUND_ANSWER = re.compile(r"\bHTTP 404\b")

# Issue #215: a GitHub 5xx to a fixture's creation or to the teardown's deletion. The transport raises on the first
# answer to a POST or a DELETE (#161 AC-3, AC-4), so the suite reads a creation back before it resends it, and resends
# a deletion, each read-back and each resent deletion after a pause. Issue #236 AC-5: the creation of a run's
# repository, or of its claims place or its companion, recovers the same way (``create_ephemeral``).
#: The most invocations of one creation or deletion a call sends while each is answered a 5xx.
SERVER_ERROR_ATTEMPTS = 3
#: The pause before every read-back and every resent deletion; GitHub gives no figure for how soon a server error
#: passes, so it is the suite's own bound, the list pause of ``forge_framework_update.py``.
SERVER_ERROR_PAUSE_SECONDS = 5.0
#: A 5xx of the product wrapper's ``ERROR:`` line (``transport._failed``: ``... failed: HTTP <status>``), any status of
#: the class.
SERVER_ERROR_ANSWER = re.compile(r"\bHTTP 5[0-9]{2}\b")
#: The status GitHub refuses a ``create-pr`` with while a pull request of its head is open, and a repository creation
#: with while the organization holds its name: a resend's answer when the first creation, answered a 5xx, did create
#: its record after all.
VALIDATION_ANSWER = re.compile(r"\bHTTP 422\b")
#: The commands the two creation helpers send and read back with (``pulls.py``, ``list_prs.py``, ``issues.py``,
#: ``_issue_list.py``), and the field ``create_issue`` keeps its caller's records by.
CREATE_PR_SUBCOMMAND = "create-pr"
LIST_PRS_SUBCOMMAND = "list-prs"
CREATE_ISSUE_SUBCOMMAND = "create-issue"
HEAD_OPTION = "--head"
BASE_OPTION = "--base"
TITLE_OPTION = "--title"
BODY_OPTION = "--body"
ISSUE_LIST_ARGUMENTS = ("issue", "list", "--state", "all")
FIELD_TITLE = "title"

# D9 step 5: the creation (docs.github.com "Create an organization repository"), as ``call`` arguments, and the fields
# of its answer the record is made of; ``details`` of the refusal of a public repository carries the kept record.
REPOSITORY_CREATION = "repos/create-in-org"
RAW_FIELD_OPTION = "-f"
TYPED_FIELD_OPTION = "-F"
FIELD_PRIVATE = "private"
FIELD_AUTO_INIT = "auto_init"
FIELD_DEFAULT_BRANCH = "default_branch"
TYPED_TRUE = "true"
DETAIL_CREATED = "created"

# D3 "The clone", D8 "Writing", D9 steps 3 and 6: the clone under the workspace, its git files, its origin and the git
# commands that prepare and seed it.
CLONE_DIRECTORY = "clone"
GIT_METADATA_DIRECTORY = ".git"
GIT_EXCLUDE_FILE = Path(GIT_METADATA_DIRECTORY) / "info" / "exclude"
#: The line the clone's ``.git/info/exclude`` gains, so no commit of the clone holds its credential file.
EXCLUDED_CREDENTIALS = CREDENTIALS_DIRECTORY.as_posix() + "/"
#: Owner-only where the OS honours it; on Windows only the read-only flag follows a mode (docs.python.org ``os.chmod``).
CLONE_CREDENTIAL_MODE = 0o600
ORIGIN_REMOTE = "origin"
ORIGIN_URL = "https://github.com/{owner}/{name}.git"
GIT_INIT = "init"
GIT_REMOTE = "remote"
GIT_REMOTE_ADD = "add"
GIT_FETCH = "fetch"
GIT_CHECKOUT = "checkout"
GIT_RESET_BRANCH_OPTION = "-B"
GIT_TRACK_OPTION = "--track"
REMOTE_BRANCH_SEPARATOR = "/"
GIT_REV_PARSE = "rev-parse"
GIT_LS_TREE = "ls-tree"
GIT_RECURSIVE_OPTION = "-r"
GIT_NAME_ONLY_OPTION = "--name-only"
HEAD = "HEAD"
HEAD_TREE = "HEAD^{tree}"
SEED_REVISION_COUNT = 2
#: A seed path under this directory would start a workflow on the first push; the seed must hold none.
WORKFLOW_DIRECTORY = ".github/workflows/"
#: ``git ls-tree`` quotes a path holding an unusual character (``core.quotePath``); the directory part stays literal.
GIT_PATH_QUOTE = '"'

# Issue #84 D10 ``push_branch``: the git commands that make, commit, push and leave one branch of the clone, and its one
# new file, ``forge/<branch>.txt``: a name no other branch gives, outside ``credentials/``, ``.git/`` and
# ``.github/workflows/``, holding a line of text that names the branch and no token; the file and the commit message are
# named from the branch as ``test/forge_gitlab/ephemeral.py`` names them.
GIT_NEW_BRANCH_OPTION = "-b"
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
GIT_COMMIT = "commit"
GIT_MESSAGE_OPTION = "-m"
GIT_PUSH = "push"
GIT_SHOW_TOPLEVEL_OPTION = "--show-toplevel"
BRANCH_FILE_DIRECTORY = Path("forge")
BRANCH_FILE_SUFFIX = ".txt"
BRANCH_FILE_TEXT = "The forge suite's file of the branch {branch}." + LINE_END
BRANCH_COMMIT_MESSAGE = "Add the forge suite's file of the branch {branch}"

# Issue #186 design C8 (DL-024): the git command that writes one entry into a checkout's own configuration file, so
# a git the suite does not start, with no ``-c`` of the suite's, reads it.
GIT_CONFIG = "config"
GIT_LOCAL_OPTION = "--local"
GIT_CONFIG_ADD_OPTION = "--add"

# D9 step 7: ``remove_tree``'s retries, for the read-only attribute git gives its object files on Windows and a brief
# "in use by another process" lock there.
REMOVAL_ATTEMPTS = 5
REMOVAL_PAUSE_SECONDS = 0.5


class ForgeSuiteError(Exception):
    """A refusal or failure of the forge suite's support logic; ``details`` carries structured context, if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class ForgeSetupError(ForgeSuiteError):
    """The run cannot start, or its setup is refused: a distributed run, a missing or bad test credential, a clone
    path the credential helper cannot quote."""


class ForgeCommandError(ForgeSuiteError):
    """A wrapper or git invocation the suite depends on exited with a failure."""


class ForgeTeardownRefusedError(ForgeSuiteError):
    """The teardown was given a repository other than this run's; nothing was sent."""


class ForgeSweepRefusedError(ForgeSuiteError):
    """The sweep was given a repository that is no leftover; nothing was sent."""


def refuse_distributed_run(*, worker_id: str, command: str = FORGE_COMMAND) -> None:
    """D1: raises ``ForgeSetupError`` unless ``worker_id`` (xdist's fixture) is ``master``, since a session fixture
    runs once per xdist worker and each would create its own repository; the refusal names ``command``, the suite's
    one-process run (``FORGE_COMMAND`` by default)."""
    if worker_id != CONTROLLER_WORKER_ID:
        raise ForgeSetupError(
            message=(
                f"The forge suite is running in the xdist worker {worker_id}, and each worker would create its own "
                f"repository; run it in one process with --workers 1: {command}"
            )
        )


def credential_helper_arguments(
    *,
    clone: Path,
    helper_key: str = GITHUB_HELPER_KEY,
    username: str = ACCESS_TOKEN_USERNAME,
    credential_file: Path = CLONE_CREDENTIAL_FILE,
) -> List[str]:
    """D3: the global options that make one git command authenticate to the host of ``helper_key`` with the clone's
    token.

    ``helper_key`` is the git configuration key the helper is set under (``GITHUB_HELPER_KEY``, github.com, by
    default), ``username`` the user name it answers (``ACCESS_TOKEN_USERNAME`` by default) and ``credential_file`` the
    file it reads the token from, relative to ``clone`` (``CLONE_CREDENTIAL_FILE`` by default). The helper string holds
    that file's absolute path in forward-slash form, single-quoted so a space is literal, and never the token; a path
    holding a single quote raises ``ForgeSetupError``.
    """
    credential = (clone.absolute() / credential_file).as_posix()
    if SHELL_QUOTE in credential:
        raise ForgeSetupError(
            message=(
                f"The clone credential file {credential} holds a single quote, which the credential helper cannot "
                "quote; use a workspace whose path holds none"
            )
        )
    helper = HELPER_SNIPPET.format(credential=credential, username=username)
    return [CONFIG_OPTION, HELPER_RESET, CONFIG_OPTION, helper_key + CONFIG_ASSIGNMENT + helper]


def _git_output(*, arguments: Sequence[str], directory: Path) -> str:
    """The standard output of local git run in ``directory``, stripped; a failure to run raises ``ForgeSetupError``
    with git's standard error."""
    command = " ".join([GIT, *arguments])
    try:
        completed = subprocess.run(
            args=[GIT, *arguments],
            cwd=directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            timeout=SUBPROCESS_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ForgeSetupError(message=f"`{command}` could not run in {directory}: {exc}") from exc
    if completed.returncode != GIT_EXIT_OK:
        raise ForgeSetupError(
            message=f"`{command}` exited {completed.returncode} in {directory}: {completed.stderr.strip()}"
        )
    return completed.stdout.strip()


def main_working_tree(*, checkout: Path) -> Path:
    """The main working tree of the repository ``checkout`` belongs to: the parent of git's common directory, which a
    linked worktree shares with it."""
    return Path(_git_output(arguments=GIT_COMMON_DIR_ARGUMENTS, directory=checkout)).parent


def find_test_credential(*, checkout: Path, credential_file: Path = TEST_CREDENTIAL_FILE) -> Path:
    """D8: ``checkout``'s own test credential file ``credential_file``, a path relative to a working tree
    (``TEST_CREDENTIAL_FILE`` by default), else the main working tree's (a linked worktree holds no git-ignored file);
    with neither, ``ForgeSetupError`` naming both paths."""
    own = checkout / credential_file
    if own.is_file():
        logger.debug("The test credential file is %s", own)
        return own
    shared = main_working_tree(checkout=checkout) / credential_file
    if shared.is_file():
        logger.debug("The test credential file is the main working tree's %s", shared)
        return shared
    searched = f"{own} is not a file" if shared.resolve() == own.resolve() else f"neither {own} nor {shared} is a file"
    raise ForgeSetupError(
        message=(
            f"No test credential file: {searched}. Paste the test organization's token, on one line, into the "
            f"checkout's file ({SETUP_NOTE})"
        )
    )


def write_test_credential(
    *, token: str, checkout: Path, credential_file: Path = TEST_CREDENTIAL_FILE, secret_name: str = SECRET_NAME
) -> None:
    """D8 "CI": writes ``token`` and a line end as ``checkout``'s test credential file ``credential_file``, a path
    relative to a working tree (``TEST_CREDENTIAL_FILE`` by default); an empty ``token`` raises ``ForgeSetupError``
    naming the secret ``secret_name`` the token comes from (``SECRET_NAME`` by default) and writes nothing."""
    if not token:
        raise ForgeSetupError(
            message=(
                f"Wrote no test credential file: the secret {secret_name} is unavailable to this run (it is unset, or "
                "the run is a fork's or Dependabot's pull request, which receives no secrets)"
            )
        )
    path = checkout / credential_file
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data=(token + LINE_END).encode(encoding=TEXT_ENCODING))
    logger.info("Wrote the test credential file %s", path)


# ---------------------------------------------------------------------------------------------------------------------
# The records, the runners and the product wrapper (D10)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Invocation:
    """What one product-wrapper or git process answered: its exit code, standard output and standard error."""

    returncode: int
    stdout: str
    stderr: str

    def json(self) -> Any:
        """The standard output read as JSON, as the wrapper prints a record's answer; output that is no JSON raises
        ``ForgeCommandError``."""
        try:
            return json.loads(s=self.stdout)
        except ValueError as exc:
            raise ForgeCommandError(message=f"The invocation printed no JSON: {exc}") from exc


@dataclass(frozen=True)
class CreatedRepository:
    """The repository this run's creation answered with (D9 step 5): the one the teardown may delete."""

    owner: str
    name: str
    default_branch: str


@dataclass(frozen=True)
class RepositoryRecord:
    """One repository of the test organization's listing, as the sweep judges it: ``created_at`` is aware UTC."""

    owner: str
    name: str
    created_at: datetime

    @property
    def full_name(self) -> str:
        return self.owner + FULL_NAME_SEPARATOR + self.name

    @classmethod
    def of(cls, *, item: Mapping[str, Any]) -> RepositoryRecord:
        """The record of one listed item: its ``owner.login``, ``name`` and ``created_at`` (``%Y-%m-%dT%H:%M:%SZ``,
        UTC); an item without them, or with a ``created_at`` of another form, raises ``ForgeCommandError``."""
        owner = item.get(FIELD_OWNER)
        login = owner.get(FIELD_LOGIN) if isinstance(owner, Mapping) else None
        name = item.get(FIELD_NAME)
        created = item.get(FIELD_CREATED_AT)
        if not (isinstance(login, str) and isinstance(name, str) and isinstance(created, str)):
            raise ForgeCommandError(
                message=(
                    f"A listed repository holds no {FIELD_OWNER}.{FIELD_LOGIN}, {FIELD_NAME} and {FIELD_CREATED_AT} "
                    f"text; its fields are {sorted(item)}"
                )
            )
        try:
            created_at = datetime.strptime(created, CREATED_AT_FORMAT).replace(tzinfo=timezone.utc)
        except ValueError as exc:
            raise ForgeCommandError(
                message=(
                    f"The listed repository {login}{FULL_NAME_SEPARATOR}{name} has a {FIELD_CREATED_AT} not of the "
                    f"form {CREATED_AT_FORMAT}: {created!r}"
                )
            ) from exc
        return cls(owner=login, name=name, created_at=created_at)


def _invoke(*, argv: List[str], directory: Optional[Path]) -> Invocation:
    """Runs ``argv`` as a list, never through a shell, in ``directory`` (the current one when ``None``), with no
    standard input, no ``env`` and the suite's timeout; a process that cannot start or outlives the timeout raises
    ``ForgeCommandError``."""
    try:
        completed = subprocess.run(
            args=argv,
            cwd=directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            timeout=SUBPROCESS_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ForgeCommandError(message=f"`{' '.join(argv)}` could not run in {directory}: {exc}") from exc
    return Invocation(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)


def _stop_processes(*, processes: Sequence[subprocess.Popen[bytes]]) -> None:
    """Kills each of ``processes``, then finishes each one's ``communicate()``, which reads what is left of its pipes
    and reaps it: the cleanup ``Popen.communicate`` documents after ``TimeoutExpired``
    (docs.python.org/3/library/subprocess.html), never ``wait()``. A kill that raises ``OSError`` is logged, and the
    others are still killed."""
    for process in processes:
        try:
            process.kill()
        except OSError as exc:
            logger.debug("Could not kill `%s`: %s", " ".join(str(part) for part in process.args), exc)
    for process in processes:
        process.communicate()


def _working_directories(
    *, count: int, directory: Optional[Path], directories: Optional[Sequence[Path]]
) -> List[Optional[Path]]:
    """Issue #93 DL-019: the working directory of each of ``count`` processes started together: ``directories``, one
    per process, when given, else ``directory`` for every one; ``directories`` of another length than ``count`` raises
    ``ForgeCommandError``."""
    if directories is None:
        return [directory] * count
    if len(directories) != count:
        raise ForgeCommandError(
            message=(
                f"{count} processes to start together were given {len(directories)} working directories, not one "
                "each; none was started"
            )
        )
    return list(directories)


def _invoke_together(
    *, argv_lists: Sequence[Sequence[str]], directory: Optional[Path], directories: Optional[Sequence[Path]] = None
) -> List[subprocess.CompletedProcess[bytes]]:
    """Issue #101 D9 "Concurrency": starts every argv of ``argv_lists`` as ``_invoke`` starts one, as a list, never
    through a shell, in ``directory`` (the current one when ``None``), with no standard input and no ``env``, both
    streams captured as bytes, and every one before it waits for the first; answers each process's exit code and
    bytes, in the order of ``argv_lists``.

    ``directories`` (issue #93 DL-019), when given, holds one working directory per argv, at its place in
    ``argv_lists``, and ``directory`` is then not read; of another length than ``argv_lists`` it raises
    ``ForgeCommandError`` and nothing is started. Without it, ``directory`` serves every argv.

    Each process's ``communicate`` is bounded by ``SUBPROCESS_TIMEOUT_SECONDS``, as ``_invoke`` bounds its process.
    When a process cannot start, or outlives its bound, every started process not yet finished is stopped
    (``_stop_processes``) and ``ForgeCommandError`` names the failing argv and its working directory.
    """
    working_directories = _working_directories(count=len(argv_lists), directory=directory, directories=directories)
    processes: List[subprocess.Popen[bytes]] = []
    answers: List[subprocess.CompletedProcess[bytes]] = []
    current: Sequence[str] = ()
    current_directory: Optional[Path] = directory
    try:
        for current, current_directory in zip(argv_lists, working_directories):
            processes.append(
                subprocess.Popen(
                    args=current,
                    cwd=current_directory,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
            )
        for current, current_directory, process in zip(argv_lists, working_directories, processes):
            stdout, stderr = process.communicate(timeout=SUBPROCESS_TIMEOUT_SECONDS)
            answers.append(
                subprocess.CompletedProcess(args=current, returncode=process.returncode, stdout=stdout, stderr=stderr)
            )
    except (OSError, subprocess.SubprocessError) as exc:
        _stop_processes(processes=processes[len(answers) :])
        raise ForgeCommandError(
            message=(
                f"`{' '.join(current)}` could not run in {current_directory}, started together with "
                f"{len(argv_lists) - 1} other processes, which were stopped: {exc}"
            )
        ) from exc
    return answers


def _as_text(*, data: bytes) -> str:
    """``data`` as ``_invoke``'s text-mode capture hands a stream back: decoded as UTF-8, strictly, with every
    ``\\r\\n`` and ``\\r`` translated to ``\\n`` (``Popen._translate_newlines``)."""
    return data.decode(encoding=TEXT_ENCODING).replace(WINDOWS_LINE_END, LINE_END).replace(CARRIAGE_RETURN, LINE_END)


class WrapperRunner(ABC):
    """Runs the product wrapper with given arguments and answers with the process's ``Invocation``."""

    @abstractmethod
    def run(self, *, arguments: Sequence[str]) -> Invocation:
        """The ``Invocation`` of the product wrapper run with ``arguments``."""


class SubprocessWrapperRunner(WrapperRunner):
    """The one place the suite starts the product wrapper: this interpreter, the test marker ``-X
    <TEST_MARKER_OPTION>``, ``PRODUCT_WRAPPER`` and the arguments, in ``directory`` (the clone, whose ``origin`` every
    record targets). ``run_together`` starts several such processes at once (issue #101 D9 "Concurrency")."""

    def __init__(self, *, directory: Path) -> None:
        self.directory = directory

    def _argv(self, *, arguments: Sequence[str]) -> List[str]:
        """The argv the product wrapper is started with for ``arguments``."""
        marker = str(product_wrapper().TEST_MARKER_OPTION)
        return [sys.executable, INTERPRETER_OPTION, marker, str(PRODUCT_WRAPPER), *arguments]

    def run(self, *, arguments: Sequence[str]) -> Invocation:
        return _invoke(argv=self._argv(arguments=arguments), directory=self.directory)

    def run_together(self, *, argument_lists: Sequence[Sequence[str]]) -> List[Invocation]:
        """Issue #101 D9 "Concurrency": the ``Invocation`` of each of ``argument_lists``, in their order, the product
        wrapper started with each as ``run`` starts it and every process started before the first is waited for
        (``_invoke_together``); each stream reads as ``run`` reads it (``_as_text``). A process that cannot start, or
        outlives ``SUBPROCESS_TIMEOUT_SECONDS``, raises ``ForgeCommandError`` once every started one is stopped."""
        completed = _invoke_together(
            argv_lists=[self._argv(arguments=arguments) for arguments in argument_lists], directory=self.directory
        )
        return [
            Invocation(
                returncode=answer.returncode, stdout=_as_text(data=answer.stdout), stderr=_as_text(data=answer.stderr)
            )
            for answer in completed
        ]


class GitRunner(ABC):
    """Runs git in the clone with given arguments and answers with the process's ``Invocation``."""

    @abstractmethod
    def run(self, *, arguments: Sequence[str], authenticated: bool = False) -> Invocation:
        """The ``Invocation`` of git run with ``arguments``; ``authenticated`` adds D3's credential helper options."""


class SubprocessGitRunner(GitRunner):
    """Starts git: the options of ``helper(clone=<clone>)`` when ``authenticated``, the suite's commit identity, ``-C
    <clone>`` and the arguments. ``helper`` gives D3's credential helper options for the clone; it is
    ``credential_helper_arguments`` by default, the github.com helper."""

    def __init__(self, *, clone: Path, helper: Callable[..., List[str]] = credential_helper_arguments) -> None:
        self.clone = clone
        self.helper = helper

    def run(self, *, arguments: Sequence[str], authenticated: bool = False) -> Invocation:
        helper = self.helper(clone=self.clone) if authenticated else []
        argv = [GIT, *helper, *COMMIT_IDENTITY, GIT_DIRECTORY_OPTION, str(self.clone), *arguments]
        return _invoke(argv=argv, directory=None)


def product_wrapper(*, path: Path = PRODUCT_WRAPPER, module_name: str = PRODUCT_WRAPPER_MODULE) -> ModuleType:
    """The product wrapper ``path``, an absolute resolved path (``PRODUCT_WRAPPER`` by default), loaded by path under
    the ``sys.modules`` key ``module_name`` (``PRODUCT_WRAPPER_MODULE`` by default) on first use and reused while
    ``sys.modules`` holds it under that key.

    Never loaded at import, so loading this module changes no ``sys.path``; the directory the wrapper puts on
    ``sys.path`` for its package is taken off again once it is loaded. A missing script raises ``ForgeSetupError``.
    """
    loaded = sys.modules.get(module_name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    if not path.is_file():
        raise ForgeSetupError(message=f"The product wrapper {path} does not exist")
    spec = importlib.util.spec_from_file_location(name=module_name, location=path)
    if spec is None or spec.loader is None:
        raise ForgeSetupError(message=f"The product wrapper {path} cannot be loaded")
    module = importlib.util.module_from_spec(spec=spec)
    search_path = list(sys.path)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(module_name, None)
        raise
    finally:
        sys.path[:] = search_path
    return module


def _ephemeral_prefix() -> str:
    """The product wrapper's ``EPHEMERAL_REPOSITORY_PREFIX``, the prefix the marker lets through (D2)."""
    return str(product_wrapper().EPHEMERAL_REPOSITORY_PREFIX)


# ---------------------------------------------------------------------------------------------------------------------
# The run id (D4) and the two deletion paths (D9)
# ---------------------------------------------------------------------------------------------------------------------


def new_run_id() -> str:
    """D4: the UTC time as ``%Y%m%d%H%M%S``, ``-``, then a fresh ``uuid4`` hex; digits, lowercase hex and ``-`` only, so
    the product wrapper's ``GITHUB_REPOSITORY_PATTERN`` reads the repository name it gives back whole."""
    return datetime.now(tz=timezone.utc).strftime(RUN_ID_TIME_FORMAT) + RUN_ID_SEPARATOR + uuid.uuid4().hex


def ephemeral_name(*, run_id: str) -> str:
    """D4: the name of the run's repository, the product wrapper's ``EPHEMERAL_REPOSITORY_PREFIX`` then ``run_id``."""
    return _ephemeral_prefix() + run_id


def claims_name(*, run_id: str) -> str:
    """Issue #191 design C8: the name of the run's claims place, ``ephemeral_name(run_id=run_id)`` then ``-claims``;
    it starts with the product wrapper's ``EPHEMERAL_REPOSITORY_PREFIX``, so the test marker lets it through as a claims
    place and the sweep's ``is_leftover`` reads it as a leftover target is read."""
    return ephemeral_name(run_id=run_id) + CLAIMS_SUFFIX


def companion_name(*, run_id: str) -> str:
    """Issue #186 design C8: the name of the run's companion, ``ephemeral_name(run_id=run_id)`` then ``-companion``, as
    ``claims_name`` names the claims place; it starts with the product wrapper's ``EPHEMERAL_REPOSITORY_PREFIX``, so the
    test marker lets it through and the sweep's ``is_leftover`` reads it as a leftover target is read."""
    return ephemeral_name(run_id=run_id) + COMPANION_SUFFIX


def _path_argument(*, parameter: str, value: str) -> List[str]:
    """A ``call`` path parameter, ``--path <parameter>=<value>``."""
    return [PATH_OPTION, parameter + PARAMETER_ASSIGNMENT + value]


def _repository_path_arguments(*, owner: str, name: str) -> List[str]:
    """The ``call`` path parameters naming the repository ``<owner>/<name>``, ``--path owner=<owner> --path
    repo=<name>``."""
    return [
        *_path_argument(parameter=OWNER_PARAMETER, value=owner),
        *_path_argument(parameter=REPO_PARAMETER, value=name),
    ]


def _deletion_arguments(*, owner: str, name: str) -> List[str]:
    """D9's ``call repos/delete --path owner=<owner> --path repo=<name>``."""
    return [CALL_SUBCOMMAND, REPOSITORY_DELETE, *_repository_path_arguments(owner=owner, name=name)]


def _listing_arguments() -> List[str]:
    """D9 step 4's ``call repos/list-for-org --path org=bestehorn-sff-test``, which the sweep lists the test
    organization's repositories with and ``create_ephemeral`` reads a creation back with (issue #236 AC-5)."""
    return [CALL_SUBCOMMAND, REPOSITORY_LISTING, *_path_argument(parameter=ORG_PARAMETER, value=TEST_ORGANIZATION)]


def _failure(*, action: str, invocation: Invocation) -> ForgeCommandError:
    """The error of a wrapper invocation that exited with a failure: ``action``, the exit code and its standard
    error."""
    return ForgeCommandError(
        message=f"{action} failed: the product wrapper exited {invocation.returncode}: {invocation.stderr.strip()}"
    )


def _answered(*, invocation: Invocation, answer: re.Pattern[str]) -> bool:
    """Whether ``invocation`` exited ``WRAPPER_API_FAILURE`` with ``answer`` on its standard error: a request GitHub
    answered with the status ``answer`` matches."""
    return invocation.returncode == WRAPPER_API_FAILURE and answer.search(string=invocation.stderr) is not None


def _server_error(*, action: str, invocation: Invocation, sent: int) -> str:
    """Issue #215: the last ``ERROR:`` line of ``invocation``, the ``sent``-th of ``action``, answered a 5xx
    (``SERVER_ERROR_ANSWER``), its method, URL and status, logged as a warning; an invocation answered anything else
    raises ``_failure`` of ``action`` on that first answer (UB-3: a 4xx that is no rate limit is never resent)."""
    if not _answered(invocation=invocation, answer=SERVER_ERROR_ANSWER):
        raise _failure(action=action, invocation=invocation)
    lines = [line.strip() for line in invocation.stderr.splitlines() if SERVER_ERROR_ANSWER.search(string=line)]
    last = lines[-1]
    logger.warning(
        "%s was answered a server error, invocation %d of at most %d: %s", action, sent, SERVER_ERROR_ATTEMPTS, last
    )
    return last


def _server_errors_spent(*, action: str, sent: str, last: str) -> ForgeCommandError:
    """Issue #215 AC-6: the error of ``action`` once ``SERVER_ERROR_ATTEMPTS`` invocations, ``sent``, were answered a
    5xx: their count and ``last``, the last one's ``ERROR:`` line (method, URL, status)."""
    return ForgeCommandError(
        message=f"{action} failed: {SERVER_ERROR_ATTEMPTS} {sent} were answered a server error; the last: {last}"
    )


def _delete_owned(*, wrapper: WrapperRunner, created: CreatedRepository, own: str) -> None:
    """D9 step 7's guard and resend loop, shared by the two teardowns of a run (issue #191 design C8): deletes
    ``created``, a repository this run created, when it is ``bestehorn-sff-test/<own>``, and nothing else.

    A record that is not ``bestehorn-sff-test/<own>`` raises ``ForgeTeardownRefusedError`` naming it and the
    repository ``own`` names, nothing sent (AC-2.2). Otherwise ``call repos/delete`` is sent (AC-2.1), and a success
    ends the teardown. Issue #215: a deletion answered a 5xx is resent after a pause of ``SERVER_ERROR_PAUSE_SECONDS``,
    through the module's ``time``, at most ``SERVER_ERROR_ATTEMPTS`` sent in all (AC-4); once every one was answered a
    5xx, ``ForgeCommandError`` names the last ``ERROR:`` line and their count (AC-6). A deletion answered ``HTTP 404``,
    the first or a resend, counts the repository deleted, as ``delete_leftover`` counts it, and nothing more is sent
    (AC-5); any other failure raises ``ForgeCommandError`` naming the target on its first answer (UB-3).
    """
    target = created.owner + FULL_NAME_SEPARATOR + created.name
    if (created.owner, created.name) != (TEST_ORGANIZATION, own):
        raise ForgeTeardownRefusedError(
            message=(
                f"The teardown refuses to delete {target}: this run's repository is "
                f"{TEST_ORGANIZATION}{FULL_NAME_SEPARATOR}{own}; nothing was sent"
            )
        )
    arguments = _deletion_arguments(owner=created.owner, name=created.name)
    action = f"Deleting this run's repository {target}"
    last = ""
    for sent in range(1, SERVER_ERROR_ATTEMPTS + 1):
        if sent > 1:
            time.sleep(SERVER_ERROR_PAUSE_SECONDS)
        invocation = wrapper.run(arguments=arguments)
        if invocation.returncode == WRAPPER_EXIT_OK:
            logger.info("Deleted this run's repository %s", target)
            return
        if _answered(invocation=invocation, answer=NOT_FOUND_ANSWER):
            logger.info("This run's repository %s was already deleted", target)
            return
        last = _server_error(action=action, invocation=invocation, sent=sent)
    raise _server_errors_spent(action=action, sent="deletions", last=last)


def delete_ephemeral(*, wrapper: WrapperRunner, created: Optional[CreatedRepository], run_id: str) -> None:
    """D9 step 7, the teardown guard: deletes the repository this run created, and only it.

    ``created`` is ``None`` when the creation never succeeded: nothing is sent (AC-2.3). Otherwise ``_delete_owned``
    of ``created`` with the own name ``ephemeral_name(run_id=run_id)``: a record of another owner or name raises
    ``ForgeTeardownRefusedError`` naming it and this run's repository, nothing sent (AC-2.2); this run's repository is
    sent ``call repos/delete`` (AC-2.1), resent on a 5xx and counted deleted on ``HTTP 404``, as ``_delete_owned``
    states (issue #215 AC-4 to AC-6, UB-3).
    """
    if created is None:
        logger.info("This run created no repository; the teardown deletes nothing")
        return
    _delete_owned(wrapper=wrapper, created=created, own=ephemeral_name(run_id=run_id))


def is_leftover(*, record: RepositoryRecord, now: datetime) -> bool:
    """D9: whether ``record`` is the test organization's, its name starts with ``EPHEMERAL_REPOSITORY_PREFIX``, and
    it was created more than ``LEFTOVER_AGE`` before ``now`` (aware UTC); a day old or less is kept."""
    return (
        record.owner == TEST_ORGANIZATION
        and record.name.startswith(_ephemeral_prefix())
        and now - record.created_at > LEFTOVER_AGE
    )


def select_leftovers(*, records: Iterable[RepositoryRecord], now: datetime) -> List[RepositoryRecord]:
    """D9: exactly the records of ``records`` that ``is_leftover`` at ``now``, in their order."""
    return [record for record in records if is_leftover(record=record, now=now)]


def _listed_records(*, invocation: Invocation) -> List[RepositoryRecord]:
    """The records of a listing's printed JSON array; anything but an array of objects raises
    ``ForgeCommandError``."""
    listed = invocation.json()
    if not isinstance(listed, list) or not all(isinstance(item, Mapping) for item in listed):
        raise ForgeCommandError(message=f"The listing of {TEST_ORGANIZATION} printed no array of repositories")
    return [RepositoryRecord.of(item=item) for item in listed]


def sweep_leftovers(*, wrapper: WrapperRunner, now: datetime) -> None:
    """D9 step 4: lists the test organization's repositories with ``call repos/list-for-org --path
    org=bestehorn-sff-test`` (``call`` reads every page), a failure raising ``ForgeCommandError``, then deletes each
    leftover at ``now`` with ``delete_leftover``."""
    invocation = wrapper.run(arguments=_listing_arguments())
    if invocation.returncode != WRAPPER_EXIT_OK:
        raise _failure(action=f"Listing the repositories of {TEST_ORGANIZATION}", invocation=invocation)
    for record in select_leftovers(records=_listed_records(invocation=invocation), now=now):
        delete_leftover(wrapper=wrapper, record=record, now=now)


def delete_leftover(*, wrapper: WrapperRunner, record: RepositoryRecord, now: datetime) -> None:
    """D9: deletes one leftover with ``call repos/delete``.

    A record that is no leftover at ``now`` raises ``ForgeSweepRefusedError`` naming it, nothing sent. An answer of
    exit 1 with ``HTTP 404`` on standard error counts as deleted (a concurrent run's sweep deleted it first); any other
    failure raises ``ForgeCommandError``.
    """
    if not is_leftover(record=record, now=now):
        raise ForgeSweepRefusedError(
            message=(
                f"The sweep refuses to delete {record.full_name}: it is no {TEST_ORGANIZATION} repository named "
                f"{_ephemeral_prefix()}* and created more than {LEFTOVER_AGE} before {now.isoformat()}; nothing was "
                "sent"
            )
        )
    invocation = wrapper.run(arguments=_deletion_arguments(owner=record.owner, name=record.name))
    if invocation.returncode == WRAPPER_EXIT_OK:
        logger.info("Deleted the leftover repository %s, created %s", record.full_name, record.created_at.isoformat())
        return
    if invocation.returncode == WRAPPER_API_FAILURE and NOT_FOUND_ANSWER.search(string=invocation.stderr):
        logger.info("The leftover repository %s was already deleted", record.full_name)
        return
    raise _failure(action=f"Deleting the leftover repository {record.full_name}", invocation=invocation)


# ---------------------------------------------------------------------------------------------------------------------
# The test token (D8) and the provision of one run's repository (D3 "The clone", D9 steps 1 to 7)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class EphemeralRepository:
    """The repository one run owns, as ``provision`` yields it (D9): the run id, the repository's owner, name and
    default branch, its seed commit and tree, the moment of the run's sweep (aware UTC), the clone, and the two
    runners bound to the clone. It holds no token, so neither does its ``repr``."""

    run_id: str
    owner: str
    name: str
    default_branch: str
    seed_sha: str
    seed_tree_sha: str
    swept_at: datetime
    clone: Path
    wrapper: WrapperRunner
    git: GitRunner


def read_test_token(*, path: Path) -> str:
    """D8 "Reading": the token of the test credential file ``path``, refused as the product wrapper's ``_load_token``
    refuses its own file, through the product's ``_one_token`` and ``PLACEHOLDER``.

    A missing or unreadable file, a file that is not one token, an empty one and the placeholder each raise
    ``ForgeSetupError`` naming ``path`` and none of its contents. Nothing logs the token.
    """
    product = product_wrapper()
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ForgeSetupError(
            message=f"The test credential file {path} cannot be read ({exc.strerror}); see {SETUP_NOTE}"
        ) from None
    not_one_token = (
        f"The test credential file {path} does not hold a single token. Paste only the test organization's token, on "
        f"one line, into this file ({SETUP_NOTE})"
    )
    try:
        token: str = product._one_token(data=data, refusal=not_one_token)
    except product.GitHubAPIError:
        raise ForgeSetupError(message=not_one_token) from None
    if not token or token == product.PLACEHOLDER:
        raise ForgeSetupError(
            message=(
                f"The test credential file {path} is empty or still holds the placeholder. Paste the test "
                f"organization's token, on one line, into this file ({SETUP_NOTE})"
            )
        )
    return token


def _origin_url(*, name: str) -> str:
    """D3's ``origin`` of the test organization's repository ``name``: no userinfo, so ``.git/config`` holds no
    token."""
    return ORIGIN_URL.format(owner=TEST_ORGANIZATION, name=name)


def _run_git(*, git: GitRunner, arguments: Sequence[str], authenticated: bool = False) -> Invocation:
    """``git`` run with ``arguments``; an exit other than 0 raises ``ForgeCommandError`` with git's standard error."""
    invocation = git.run(arguments=arguments, authenticated=authenticated)
    if invocation.returncode != GIT_EXIT_OK:
        raise ForgeCommandError(
            message=(
                f"`{GIT} {' '.join(arguments)}` exited {invocation.returncode} in the clone: "
                f"{invocation.stderr.strip()}"
            )
        )
    return invocation


def _write_clone_credential(*, clone: Path, token: str) -> None:
    """D8 "Writing": the clone's ``credentials/github-pat.txt``, created owner-only (``CLONE_CREDENTIAL_MODE``) and
    then given ``token`` and ``\\n`` as bytes; a file already there raises ``FileExistsError``, so none is
    overwritten."""
    credential = clone / CLONE_CREDENTIAL_FILE
    credential.parent.mkdir()
    credential.touch(mode=CLONE_CREDENTIAL_MODE, exist_ok=False)
    credential.write_bytes(data=(token + LINE_END).encode(encoding=TEXT_ENCODING))


def _exclude_credentials(*, clone: Path) -> None:
    """D8 "Writing": appends ``credentials/`` to the clone's ``.git/info/exclude``, on a line of its own, so no commit
    of the clone holds its credential file."""
    exclude = clone / GIT_EXCLUDE_FILE
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_bytes() if exclude.is_file() else b""
    line_end = LINE_END.encode(encoding=TEXT_ENCODING)
    separator = line_end if existing and not existing.endswith(line_end) else b""
    exclude.write_bytes(data=existing + separator + EXCLUDED_CREDENTIALS.encode(encoding=TEXT_ENCODING) + line_end)


def prepare_clone(*, clone: Path, token: str, name: str, git: GitRunner) -> None:
    """D9 step 3 (D3 "The clone"): creates ``clone`` with ``Path.mkdir`` and runs ``git init`` in it, writes its
    credential file and exclude line (D8), then ``git remote add origin`` of the test organization's repository
    ``name``. ``git`` is bound to ``clone``; its commands run unauthenticated, and a failure raises
    ``ForgeCommandError``."""
    clone.mkdir()
    _run_git(git=git, arguments=[GIT_INIT])
    _write_clone_credential(clone=clone, token=token)
    _exclude_credentials(clone=clone)
    _run_git(git=git, arguments=[GIT_REMOTE, GIT_REMOTE_ADD, ORIGIN_REMOTE, _origin_url(name=name)])


def _field_argument(*, option: str, field: str, value: str) -> List[str]:
    """A ``call`` body member, ``<option> <field>=<value>``: ``-f`` for text, ``-F`` for a JSON value."""
    return [option, field + PARAMETER_ASSIGNMENT + value]


def _creation_arguments(*, name: str) -> List[str]:
    """D9 step 5's ``call repos/create-in-org --path org=bestehorn-sff-test -f name=<name> -F private=true -F
    auto_init=true``."""
    return [
        CALL_SUBCOMMAND,
        REPOSITORY_CREATION,
        *_path_argument(parameter=ORG_PARAMETER, value=TEST_ORGANIZATION),
        *_field_argument(option=RAW_FIELD_OPTION, field=FIELD_NAME, value=name),
        *_field_argument(option=TYPED_FIELD_OPTION, field=FIELD_PRIVATE, value=TYPED_TRUE),
        *_field_argument(option=TYPED_FIELD_OPTION, field=FIELD_AUTO_INIT, value=TYPED_TRUE),
    ]


def _created_record(*, answer: Any, requested: str) -> CreatedRepository:
    """The record of a creation's printed answer, its ``owner.login``, ``name`` and ``default_branch``; an answer
    without them raises ``ForgeCommandError``."""
    fields: Mapping[str, Any] = answer if isinstance(answer, Mapping) else {}
    owner = fields.get(FIELD_OWNER)
    login = owner.get(FIELD_LOGIN) if isinstance(owner, Mapping) else None
    name = fields.get(FIELD_NAME)
    branch = fields.get(FIELD_DEFAULT_BRANCH)
    if not (isinstance(login, str) and isinstance(name, str) and isinstance(branch, str)):
        raise ForgeCommandError(
            message=(
                f"The creation of {TEST_ORGANIZATION}{FULL_NAME_SEPARATOR}{requested} answered no "
                f"{FIELD_OWNER}.{FIELD_LOGIN}, {FIELD_NAME} and {FIELD_DEFAULT_BRANCH} text"
            )
        )
    return CreatedRepository(owner=login, name=name, default_branch=branch)


def create_ephemeral(*, wrapper: WrapperRunner, name: str) -> CreatedRepository:
    """D9 step 5: creates the test organization's repository ``name``, private, with an initial commit.

    Issue #236 AC-5: the creation goes through ``_create_recovering``. A creation answered a 5xx is read back with
    ``call repos/list-for-org --path org=bestehorn-sff-test``, kept to the repositories whose ``name`` is ``name``
    (``_named``): the one listed is the answer; none listed resends the creation; a resend answered ``HTTP 422`` (the
    organization holds the name) is read back once more, so no recovery creates a second repository. A first creation
    answered anything else raises ``ForgeCommandError`` on that answer (UB-4): nothing was created. The answered
    record's ``owner.login``, ``name`` and ``default_branch``, whether the creation printed it or the read-back listed
    it, make the record; a record whose ``private`` is not true raises ``ForgeSetupError`` whose ``details`` keep the
    record under ``DETAIL_CREATED``, so the teardown still deletes the repository.
    """
    target = TEST_ORGANIZATION + FULL_NAME_SEPARATOR + name
    answer = _create_recovering(
        wrapper=wrapper,
        creation=_creation_arguments(name=name),
        read_back=_listing_arguments(),
        keep=functools.partial(_named, name=name),
        subject=f"this run's repository {target}",
        duplicate_answer=VALIDATION_ANSWER,
    )
    created = _created_record(answer=answer, requested=name)
    logger.info("Created this run's repository %s", created.owner + FULL_NAME_SEPARATOR + created.name)
    private = answer.get(FIELD_PRIVATE)
    if private is not True:
        raise ForgeSetupError(
            message=(
                f"This run's repository {target} was created with {FIELD_PRIVATE} {private!r}, not private; the "
                "teardown deletes it"
            ),
            details={DETAIL_CREATED: created},
        )
    return created


def _kept_record(*, error: ForgeSuiteError) -> Optional[CreatedRepository]:
    """The record a refused creation kept in its ``details`` (``create_ephemeral``), else ``None``."""
    kept = (error.details or {}).get(DETAIL_CREATED)
    return kept if isinstance(kept, CreatedRepository) else None


def _seed_workflows(*, listing: str) -> List[str]:
    """The paths of a ``git ls-tree -r --name-only`` ``listing`` under ``.github/workflows/``; a quoted path is read
    without its opening quote, since the quoting escapes only the unusual characters after the directory part."""
    paths = [line[len(GIT_PATH_QUOTE) :] if line.startswith(GIT_PATH_QUOTE) else line for line in listing.splitlines()]
    return [path for path in paths if path.startswith(WORKFLOW_DIRECTORY)]


def fetch_seed(*, git: GitRunner, default_branch: str) -> Tuple[str, str]:
    """D9 step 6 (D3 "The clone"): an authenticated ``git fetch origin`` and ``git checkout -B <default branch> --track
    origin/<default branch>``, then the seed's commit and tree (``git rev-parse HEAD HEAD^{tree}``), answered in that
    order.

    A seed whose ``git ls-tree -r --name-only HEAD`` names a path under ``.github/workflows/`` raises
    ``ForgeSetupError``; a git failure, or a ``rev-parse`` answering other than two revisions, raises
    ``ForgeCommandError``.
    """
    tracked = ORIGIN_REMOTE + REMOTE_BRANCH_SEPARATOR + default_branch
    _run_git(git=git, arguments=[GIT_FETCH, ORIGIN_REMOTE], authenticated=True)
    _run_git(git=git, arguments=[GIT_CHECKOUT, GIT_RESET_BRANCH_OPTION, default_branch, GIT_TRACK_OPTION, tracked])
    revisions = _run_git(git=git, arguments=[GIT_REV_PARSE, HEAD, HEAD_TREE]).stdout.split()
    if len(revisions) != SEED_REVISION_COUNT:
        raise ForgeCommandError(
            message=(
                f"`{GIT} {GIT_REV_PARSE} {HEAD} {HEAD_TREE}` answered {len(revisions)} revisions, not "
                f"{SEED_REVISION_COUNT}"
            )
        )
    listing = _run_git(git=git, arguments=[GIT_LS_TREE, GIT_RECURSIVE_OPTION, GIT_NAME_ONLY_OPTION, HEAD]).stdout
    workflows = _seed_workflows(listing=listing)
    if workflows:
        raise ForgeSetupError(
            message=(
                f"The seed of this run's repository holds paths under {WORKFLOW_DIRECTORY}, whose workflows a push "
                f"would start: {workflows}"
            )
        )
    return revisions[0], revisions[1]


def _clear_read_only(*, root: Path) -> None:
    """Adds the owner's write permission to ``root`` and to everything under it that is no symbolic link: on Windows
    that clears the read-only attribute git gives its object files, which refuses their removal. A path that cannot be
    changed is passed over; the next removal attempt names what is left."""
    try:
        paths = [root, *root.rglob(pattern="*")]
    except OSError as exc:
        logger.debug("Could not list %s to clear its read-only attributes: %s", root, exc)
        return
    for path in paths:
        try:
            if not path.is_symlink():
                path.chmod(mode=path.stat().st_mode | stat.S_IWRITE)
        except OSError as exc:
            logger.debug("Could not clear the read-only attribute of %s: %s", path, exc)


def remove_tree(*, path: Path) -> None:
    """D9 step 7: removes the directory ``path`` and everything under it; a ``path`` that no longer exists is done.

    A refused removal is retried, up to ``REMOVAL_ATTEMPTS`` attempts ``REMOVAL_PAUSE_SECONDS`` apart, after clearing
    the read-only attribute git gives its object files on Windows; the pause also outlasts a brief "in use by another
    process" lock there. The last refusal raises ``ForgeSuiteError`` naming ``path``.
    """
    for attempt in range(1, REMOVAL_ATTEMPTS + 1):
        if not path.exists():
            return
        try:
            shutil.rmtree(path=path)
            return
        except OSError as exc:
            if attempt == REMOVAL_ATTEMPTS:
                raise ForgeSuiteError(message=f"Could not remove {path} in {REMOVAL_ATTEMPTS} attempts: {exc}") from exc
            logger.debug("Removing %s was refused (%s); retrying", path, exc)
        _clear_read_only(root=path)
        time.sleep(REMOVAL_PAUSE_SECONDS)


@contextmanager
def provision(
    *, checkout: Path, workspace: Path, wrapper: WrapperRunner, git: GitRunner
) -> Iterator[EphemeralRepository]:
    """D9: one run's repository around the ``with`` body; ``wrapper`` and ``git`` are bound to ``<workspace>/clone``.

    1. Before the ``try``, the run id and the repository's name; nothing is sent. 2. The test token,
    ``read_test_token`` of ``find_test_credential(checkout=checkout)``, a local of this function only. 3.
    ``prepare_clone``. 4. ``sweep_leftovers`` at the UTC now, kept as ``swept_at``. 5. ``create_ephemeral``, whose
    creation answered a 5xx is read back before it is resent, so exactly one repository of the name is created (issue
    #236 AC-5). 6.
    ``fetch_seed``, then the yield of the ``EphemeralRepository``. 7. In the ``finally``, whether a step or the body
    returned or raised: ``delete_ephemeral`` of step 5's record (``None`` when the creation never succeeded, so
    nothing is deleted), then, in its own ``finally``, ``remove_tree`` of ``workspace``; a failure of either is raised.
    """
    run_id = new_run_id()
    name = ephemeral_name(run_id=run_id)
    clone = workspace / CLONE_DIRECTORY
    created: Optional[CreatedRepository] = None
    try:
        token = read_test_token(path=find_test_credential(checkout=checkout))
        prepare_clone(clone=clone, token=token, name=name, git=git)
        # The generator's frame lives on through the yield; the token does not.
        del token
        swept_at = datetime.now(tz=timezone.utc)
        sweep_leftovers(wrapper=wrapper, now=swept_at)
        try:
            record = create_ephemeral(wrapper=wrapper, name=name)
        except ForgeSetupError as refused:
            created = _kept_record(error=refused)
            raise
        created = record
        seed_sha, seed_tree_sha = fetch_seed(git=git, default_branch=record.default_branch)
        yield EphemeralRepository(
            run_id=run_id,
            owner=record.owner,
            name=record.name,
            default_branch=record.default_branch,
            seed_sha=seed_sha,
            seed_tree_sha=seed_tree_sha,
            swept_at=swept_at,
            clone=clone,
            wrapper=wrapper,
            git=git,
        )
    finally:
        try:
            delete_ephemeral(wrapper=wrapper, created=created, run_id=run_id)
        finally:
            remove_tree(path=workspace)


# ---------------------------------------------------------------------------------------------------------------------
# The second repositories of a run: its claims place (issue #191 design C8) and its companion (issue #186 design C8)
# ---------------------------------------------------------------------------------------------------------------------


@contextmanager
def _run_repository(*, repository: EphemeralRepository, name: str) -> Iterator[CreatedRepository]:
    """Issue #186 design C8, the one body of ``claims_repository`` and ``companion_repository``: the test
    organization's repository ``name``, a second repository of ``repository``'s run, around the ``with`` body, created
    and deleted through ``repository``'s wrapper, the fixture's runner; the session fixture is unchanged (issue #191
    DL-011).

    Inside the ``try``: ``create_ephemeral`` of ``name``, private, with an initial commit, a creation answered a 5xx
    read back before it is resent, so exactly one repository is created (issue #236 AC-5); a refused creation's kept
    record (``_kept_record``) taken as the record; then the yield of the record. In the ``finally``, whether the
    creation or the body returned or raised: ``_delete_owned`` of the record, its own name ``name``, so nothing but
    this run's repository ``name`` is deleted; ``None``, a creation that never succeeded, deletes nothing, as
    ``provision`` deletes nothing then. A failure of the deletion is raised.
    """
    created: Optional[CreatedRepository] = None
    try:
        try:
            record = create_ephemeral(wrapper=repository.wrapper, name=name)
        except ForgeSetupError as refused:
            created = _kept_record(error=refused)
            raise
        created = record
        yield record
    finally:
        if created is None:
            logger.info("This run created no repository %s; its teardown deletes nothing", name)
        else:
            _delete_owned(wrapper=repository.wrapper, created=created, own=name)


@contextmanager
def claims_repository(*, repository: EphemeralRepository) -> Iterator[CreatedRepository]:
    """Issue #191 design C8: the run's claims place around the ``with`` body, the second repository of the test
    organization named ``claims_name`` of ``repository``'s run id, created, yielded and deleted by
    ``_run_repository``: deleted by its own name whether the creation or the body returned or raised, and nothing
    deleted when the creation never succeeded."""
    with _run_repository(repository=repository, name=claims_name(run_id=repository.run_id)) as record:
        yield record


@contextmanager
def companion_repository(*, repository: EphemeralRepository) -> Iterator[CreatedRepository]:
    """Issue #186 design C8 step 2 (AC-9.1): the run's companion around the ``with`` body, the second repository of
    the test organization named ``companion_name`` of ``repository``'s run id, created, yielded and deleted by
    ``_run_repository``: deleted by its own name whether the creation or the body returned or raised, and nothing
    deleted when the creation never succeeded. The record yielded holds its ``owner``, ``name`` and
    ``default_branch``."""
    with _run_repository(repository=repository, name=companion_name(run_id=repository.run_id)) as record:
        yield record


def _config_entries(*, options: Sequence[str]) -> List[Tuple[str, str]]:
    """The ``(key, value)`` entries of the git global options ``options``, each a ``-c <key>=<value>`` pair, in their
    order, the key ending at the first ``=`` as git reads a ``-c``; ``options`` that are not such pairs raise
    ``ForgeSetupError`` naming how many there are and none of their values."""
    settings = list(options[1::2])
    paired = len(options) % 2 == 0 and all(option == CONFIG_OPTION for option in options[::2])
    if not paired or not all(CONFIG_ASSIGNMENT in setting for setting in settings):
        raise ForgeSetupError(
            message=f"{len(options)} git options are not {CONFIG_OPTION} <key>{CONFIG_ASSIGNMENT}<value> pairs"
        )
    entries: List[Tuple[str, str]] = []
    for setting in settings:
        key, _, value = setting.partition(CONFIG_ASSIGNMENT)
        entries.append((key, value))
    return entries


def _write_local_config(*, git: GitRunner, options: Sequence[str]) -> None:
    """Issue #186 design C8 (DL-024): every entry of the git global options ``options`` (``_config_entries``), in their
    order, appended to the configuration file of the checkout ``git`` is bound to with ``git config --local --add <key>
    <value>``, so a git started there with no ``-c`` reads them in that order after the system's and the user's
    configuration; a failure raises ``ForgeCommandError``."""
    for key, value in _config_entries(options=options):
        _run_git(git=git, arguments=[GIT_CONFIG, GIT_LOCAL_OPTION, GIT_CONFIG_ADD_OPTION, key, value])


def prepare_companion_checkout(*, checkout: Path, token: str, name: str, default_branch: str, git: GitRunner) -> None:
    """Issue #186 design C8 step 2 (DL-024): the companion checkout ``checkout`` of the test organization's repository
    ``name``, ``git`` bound to it.

    ``prepare_clone`` of ``checkout`` with ``token`` and ``name``, then ``fetch_seed`` of ``default_branch``, so the
    checkout is on the companion's default branch at its seed; then D3's credential helper of ``checkout``
    (``credential_helper_arguments``) and the suite's commit identity, as ``COMMIT_IDENTITY`` holds it (``user.name``,
    ``user.email``, ``commit.gpgSign false``), written into the checkout's local git config (``_write_local_config``),
    so the commit and the push of ``companion bind``, which ``install_mode.run_git`` starts with no ``-c``, run on a
    runner with no global identity and authenticate with the checkout's credential file. A checkout path the helper
    cannot quote raises ``ForgeSetupError`` before anything is written; a git failure raises ``ForgeCommandError``. The
    token is written only as the checkout's credential file, and neither logged nor held by its configuration.
    """
    options = [*credential_helper_arguments(clone=checkout), *COMMIT_IDENTITY]
    prepare_clone(clone=checkout, token=token, name=name, git=git)
    fetch_seed(git=git, default_branch=default_branch)
    _write_local_config(git=git, options=options)
    logger.info("Prepared the companion checkout %s of %s", checkout, TEST_ORGANIZATION + FULL_NAME_SEPARATOR + name)


def target_path_arguments(*, repository: EphemeralRepository) -> List[str]:
    """Issue #186 design C8 step 8: the ``call`` path parameters naming the run's own repository, ``--path
    owner=<owner> --path repo=<name>`` of ``repository``, so no test module gives a targeting literal
    (``test/test_forge_suite_layout.py`` ``TARGETING_ARGUMENT``)."""
    return _repository_path_arguments(owner=repository.owner, name=repository.name)


# ---------------------------------------------------------------------------------------------------------------------
# The pushed branch of the pull-request tests (issue #84 D10)
# ---------------------------------------------------------------------------------------------------------------------


def _branch_file(*, branch: str) -> Path:
    """Issue #84 D10: the one new file of ``branch``, relative to the clone: ``forge/<branch>.txt``."""
    return BRANCH_FILE_DIRECTORY / (branch + BRANCH_FILE_SUFFIX)


def _working_tree(*, git: GitRunner) -> Path:
    """The working tree ``git`` is bound to, as ``git rev-parse --show-toplevel`` answers it; a git failure, or an
    empty answer, raises ``ForgeCommandError``."""
    answer = _run_git(git=git, arguments=[GIT_REV_PARSE, GIT_SHOW_TOPLEVEL_OPTION]).stdout.strip()
    if not answer:
        raise ForgeCommandError(message=f"`{GIT} {GIT_REV_PARSE} {GIT_SHOW_TOPLEVEL_OPTION}` answered no working tree")
    return Path(answer)


def push_branch(*, git: GitRunner, default_branch: str, branch: str) -> str:
    """Issue #84 D10: pushes ``branch``, made from ``default_branch`` with one new file, and answers its commit's SHA.

    ``git checkout -b <branch> <default branch>``; the file ``forge/<branch>.txt`` (``_branch_file``) written in the
    working tree and added by name, never with ``git add -A``; ``git commit -m`` with ``BRANCH_COMMIT_MESSAGE`` of
    ``branch``; the commit's SHA, ``git rev-parse HEAD``; an authenticated ``git push origin <branch>``; then, in a
    ``finally``, ``git checkout <default branch>``, so the clone is back on the default branch even when a step failed.
    Every git command runs through ``git``, bound to the clone; an exit other than 0 raises ``ForgeCommandError`` naming
    the command, which never holds the token.
    """
    _run_git(git=git, arguments=[GIT_CHECKOUT, GIT_NEW_BRANCH_OPTION, branch, default_branch])
    try:
        relative = _branch_file(branch=branch)
        target = _working_tree(git=git) / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data=BRANCH_FILE_TEXT.format(branch=branch).encode(encoding=TEXT_ENCODING))
        _run_git(git=git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, relative.as_posix()])
        _run_git(git=git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, BRANCH_COMMIT_MESSAGE.format(branch=branch)])
        pushed = _run_git(git=git, arguments=[GIT_REV_PARSE, HEAD]).stdout.strip()
        _run_git(git=git, arguments=[GIT_PUSH, ORIGIN_REMOTE, branch], authenticated=True)
    finally:
        _run_git(git=git, arguments=[GIT_CHECKOUT, default_branch])
    logger.info("Pushed the branch %s at %s", branch, pushed)
    return pushed


# ---------------------------------------------------------------------------------------------------------------------
# The creation of a pull request, an issue or a repository under a GitHub 5xx (issue #215; the repository, issue #236
# AC-5, through ``create_ephemeral``)
# ---------------------------------------------------------------------------------------------------------------------


def _every_record(*, record: Mapping[str, Any]) -> bool:
    """``create_pull_request``'s read-back filter: ``list-prs --head <head>`` lists the head's open pull requests
    alone, so every ``record`` it lists counts."""
    return True


def _titled(*, record: Mapping[str, Any], title: str) -> bool:
    """``create_issue``'s read-back filter, bound to its caller's ``title``: whether ``record``'s ``title`` is it."""
    return record.get(FIELD_TITLE) == title


def _named(*, record: Mapping[str, Any], name: str) -> bool:
    """Issue #236 AC-5: ``create_ephemeral``'s read-back filter, bound to its repository's ``name``: whether
    ``record``'s ``name`` is it, whole, so a listed claims place or companion, whose name starts with its run's, is
    not kept."""
    return record.get(FIELD_NAME) == name


def _read_back(
    *, wrapper: WrapperRunner, read_back: Sequence[str], keep: Callable[..., bool], subject: str
) -> List[Mapping[str, Any]]:
    """Issue #215 AC-1: after a pause of ``SERVER_ERROR_PAUSE_SECONDS``, through the module's ``time``, the records
    the ``read_back`` invocation lists that ``keep(record=<record>)`` keeps, in their order. A read-back that fails, or
    prints anything but a JSON array of objects, raises ``ForgeCommandError`` naming ``subject`` (AC-2)."""
    time.sleep(SERVER_ERROR_PAUSE_SECONDS)
    command = " ".join(read_back)
    invocation = wrapper.run(arguments=list(read_back))
    if invocation.returncode != WRAPPER_EXIT_OK:
        raise _failure(action=f"Reading {subject} back with `{command}`", invocation=invocation)
    listed = invocation.json()
    if not isinstance(listed, list) or not all(isinstance(item, Mapping) for item in listed):
        raise ForgeCommandError(message=f"`{command}`, reading {subject} back, printed no array of records")
    return [item for item in listed if keep(record=item)]


def _the_one(*, listed: Sequence[Mapping[str, Any]], read_back: Sequence[str], subject: str) -> Mapping[str, Any]:
    """Issue #215 AC-2: the one record of ``listed``, what the ``read_back`` invocation listed of ``subject``; any other
    count raises ``ForgeCommandError`` naming it."""
    if len(listed) != 1:
        raise ForgeCommandError(
            message=(
                f"`{' '.join(read_back)}` listed {len(listed)} records of {subject} after a server error, not exactly "
                "one"
            )
        )
    logger.info("The read-back lists %s once; it is the answer", subject)
    return listed[0]


def _create_recovering(
    *,
    wrapper: WrapperRunner,
    creation: Sequence[str],
    read_back: Sequence[str],
    keep: Callable[..., bool],
    subject: str,
    duplicate_answer: Optional[re.Pattern[str]] = None,
) -> Any:
    """Issue #215, the one recovery loop of ``create_pull_request``, ``create_issue`` and, since issue #236 AC-5,
    ``create_ephemeral``: sends ``creation``, which creates ``subject``, and answers the JSON record a successful one
    prints.

    A creation answered a 5xx (``SERVER_ERROR_ANSWER``) is followed by ``_read_back`` of ``read_back``, kept by
    ``keep``, before anything else (AC-1): exactly one listed is answered and no creation follows; more than one, or a
    failed read-back, raises ``ForgeCommandError`` (AC-2); none, while fewer than ``SERVER_ERROR_ATTEMPTS`` creations
    were sent, resends ``creation`` unchanged, with no pause of its own (AC-3). A resend answered ``duplicate_answer``,
    the refusal of a record the earlier creation did create (``VALIDATION_ANSWER`` for a pull request or a repository,
    ``None`` where there is none), gets one more ``_read_back``, which lists exactly one or raises ``ForgeCommandError``
    (AC-3). Once ``SERVER_ERROR_ATTEMPTS`` creations were answered a 5xx and each read-back listed none,
    ``ForgeCommandError`` names the last ``ERROR:`` line and that count (AC-6). A first creation answered anything else
    raises ``ForgeCommandError`` on that answer, with no read-back and no pause (UB-3).
    """
    action = f"Creating {subject}"
    last = ""
    for sent in range(1, SERVER_ERROR_ATTEMPTS + 1):
        invocation = wrapper.run(arguments=list(creation))
        if invocation.returncode == WRAPPER_EXIT_OK:
            return invocation.json()
        if sent > 1 and duplicate_answer is not None and _answered(invocation=invocation, answer=duplicate_answer):
            logger.warning("%s: the resend was refused as a duplicate; reading it back once more", action)
            listed = _read_back(wrapper=wrapper, read_back=read_back, keep=keep, subject=subject)
            return _the_one(listed=listed, read_back=read_back, subject=subject)
        last = _server_error(action=action, invocation=invocation, sent=sent)
        listed = _read_back(wrapper=wrapper, read_back=read_back, keep=keep, subject=subject)
        if listed:
            return _the_one(listed=listed, read_back=read_back, subject=subject)
    raise _server_errors_spent(action=action, sent="creations, each read back as none,", last=last)


def create_pull_request(*, wrapper: WrapperRunner, head: str, base: str, title: str, body: str) -> Any:
    """Issue #215 AC-1 to AC-3, AC-6, AC-7: opens the pull request of ``head`` into ``base``, titled ``title`` with
    ``body``, with ``create-pr --head <head> --base <base> --title <title> --body <body>``, and answers the record the
    creation printed. A creation answered a 5xx is read back with ``list-prs --head <head>``, the head's open pull
    requests, and a resend answered ``HTTP 422`` (a pull request of the head is open) is read back once more, so no
    recovery leaves a second pull request (``_create_recovering``)."""
    return _create_recovering(
        wrapper=wrapper,
        creation=[CREATE_PR_SUBCOMMAND, HEAD_OPTION, head, BASE_OPTION, base, TITLE_OPTION, title, BODY_OPTION, body],
        read_back=[LIST_PRS_SUBCOMMAND, HEAD_OPTION, head],
        keep=_every_record,
        subject=f"the pull request of {head} into {base}",
        duplicate_answer=VALIDATION_ANSWER,
    )


def create_issue(*, wrapper: WrapperRunner, arguments: Sequence[str], title: str) -> Any:
    """Issue #215 AC-1 to AC-3, AC-6, AC-7: opens an issue with ``create-issue`` and its caller's ``arguments``, and
    answers the record the creation printed. A creation answered a 5xx is read back with ``issue list --state all``,
    which lists no pull request, kept to the issues whose ``title`` is ``title``: the title the arguments give, unique
    in its repository (for ``--title-file``, the file's text), so an issue the 5xx did create is found rather than
    opened twice (``_create_recovering``)."""
    return _create_recovering(
        wrapper=wrapper,
        creation=[CREATE_ISSUE_SUBCOMMAND, *arguments],
        read_back=list(ISSUE_LIST_ARGUMENTS),
        keep=functools.partial(_titled, title=title),
        subject=f"the issue {title!r}",
    )
