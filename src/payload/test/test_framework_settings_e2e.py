"""End-to-end check of the settings accessor's command line (design § End-to-end check, AC-9.1).

The accessor, ``scripts/framework_settings.py``, runs as a child process (``sys.executable SCRIPT <args>``)
in a temporary git checkout whose remote is a local bare repository. Together the children drive ``get``,
``list --json``, ``set``, ``check``, ``--trunk`` and ``migrate``: a checkout on today's committed
``config/delivery.json`` and gitignored ``config/gitlab.json`` is migrated, its trunk is read before and after
the migration lands, and each refusal names the key or the ref at fault. No output of any child holds the
test token.

``SCRIPT`` is the accessor in the sibling ``scripts/`` directory, so the module finds it from
``src/payload/test/`` and from a project's ``test/``. Every git call passes the identity options of
``test_merge_steward.py`` (hooks off, a fixed user, no signing, ``main`` as the initial branch). Every child
runs with this process's environment minus every ``GIT_`` variable, so no git call of the test or of the
accessor can be pointed at another repository.

The two deploy-guard rows (AC-9.2, AC-5.6) copy ``merge_steward.py`` and the accessor into the checkout's
``scripts/``, so the steward's ``ROOT`` is the checkout. The checkout's only remote is ``upstream``, a local bare
repository; there is no ``origin``. Two commits on ``develop`` are pushed, and ``sys.executable
scripts/merge_steward.py deploy-guard --event-file event.json`` runs as a child: the tip is admitted (exit 0, ``the
tip of develop``) and the first commit is refused as superseded (exit 4, ``EXIT_REFUSED``). One row holds
``delivery.trunk`` and ``delivery.remote`` in ``config/framework.json``, the other the same values in a legacy
``config/delivery.json``. ``deploy-guard`` uses git only, so neither row needs a token or the network.

Run: ``python scripts/run_tests.py src/payload/test/test_framework_settings_e2e.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "framework_settings.py"

TEXT_ENCODING = "utf-8"
CHILD_TIMEOUT_SECONDS = 120
EXIT_OK = 0
EXIT_SETTINGS_ERROR = 1
TRACEBACK = "Traceback"
GIT_VARIABLE_PREFIX = "GIT_"

# The repositories.
REMOTE_DIR_NAME = "remote.git"
WORK_DIR_NAME = "work"
HOOKS_DIR_NAME = "no-hooks"
TRUNK = "main"
REMOTE_ORIGIN = "origin"
REMOTE_UPSTREAM = "upstream"
COMMIT_TODAYS_SETTINGS = "Commit the delivery settings in config/delivery.json"
COMMIT_MIGRATED_SETTINGS = "Move the delivery settings to config/framework.json"

# The files, relative to the checkout.
CONFIG_DIR = Path("config")
DELIVERY_JSON = CONFIG_DIR / "delivery.json"
GITLAB_JSON = CONFIG_DIR / "gitlab.json"
PROJECT_FILE = CONFIG_DIR / "framework.json"
MACHINE_FILE = CONFIG_DIR / "framework.local.json"
TOKEN_FILE = Path("credentials") / "gitlab-pat.txt"
GITIGNORE = Path(".gitignore")
GITIGNORE_TEXT = "config/gitlab.json\nconfig/framework.local.json\ncredentials/\n"

# The members of the settings files.
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_GITLAB = "gitlab"
MEMBER_MERGE = "merge"
MEMBER_HOSTNAME = "hostname"
MEMBER_PROJECT_ID = "project_id"
MEMBER_TOKEN = "token"
MERGE_STEWARD = "steward"
MERGE_DIRECT = "direct"
GITLAB_HOSTNAME = "gitlab.example.invalid"
GITLAB_PROJECT_PATH = "group/project"
TOKEN = "glpat-test-only-0000"  # pragma: allowlist secret
TOKEN_FILE_BYTES = (TOKEN + "\n").encode(TEXT_ENCODING)
TODAYS_DELIVERY_DOCUMENT = {MEMBER_MERGE: MERGE_STEWARD}
TODAYS_GITLAB_DOCUMENT = {MEMBER_HOSTNAME: GITLAB_HOSTNAME, MEMBER_PROJECT_ID: GITLAB_PROJECT_PATH, MEMBER_TOKEN: TOKEN}
MIGRATED_PROJECT_DOCUMENT = {
    NAMESPACE_DELIVERY: {MEMBER_MERGE: MERGE_STEWARD},
    NAMESPACE_GITLAB: {MEMBER_HOSTNAME: GITLAB_HOSTNAME, MEMBER_PROJECT_ID: GITLAB_PROJECT_PATH},
}
HAND_WRITTEN_MACHINE_DOCUMENT = {NAMESPACE_DELIVERY: {MEMBER_MERGE: MERGE_STEWARD}}

# The command line.
COMMAND_GET = "get"
COMMAND_LIST = "list"
COMMAND_SET = "set"
COMMAND_CHECK = "check"
COMMAND_MIGRATE = "migrate"
OPTION_TRUNK = "--trunk"
OPTION_JSON = "--json"
KEY_MERGE = "delivery.merge"
KEY_REMOTE = "delivery.remote"
KEY_TOKEN_TYPE = "gitlab.token_type"
KEY_MISSPELT = "delivery.steward.batch_sise"
VALUE_BEARER = "bearer"
VALUE_MISSPELT = "3"
FIELD_VALUE = "value"
FIELD_ORIGIN = "origin"

# What the children print.
LINE_LEGACY_STEWARD = '"steward" (config/delivery.json)'
LINE_TRUNK_LEGACY_STEWARD = '"steward" (refs/remotes/origin/main:config/delivery.json)'
LINE_TRUNK_MIGRATED_DIRECT = '"direct" (refs/remotes/origin/main:config/framework.json)'
ORIGIN_PROJECT_FILE = "config/framework.json"
ORIGIN_MACHINE_FILE = "config/framework.local.json"
NAMES_MIGRATE = "migrate"
MISSING_UPSTREAM_REF = "refs/remotes/upstream/main"
CHECKOUT_DIRECT_VALUE = '"direct"'

# The deploy guard (AC-9.2, AC-5.6): the steward beside the accessor, a develop trunk on the remote upstream.
STEWARD_SCRIPT = SCRIPT.parent / "merge_steward.py"
SCRIPTS_DIR_NAME = "scripts"
TRUNK_DEVELOP = "develop"
DEVELOP_HEAD_REF = f"refs/heads/{TRUNK_DEVELOP}"
SECOND_FILE = Path("CHANGES.txt")
SECOND_FILE_TEXT = "the second commit on develop\n"
COMMIT_DEVELOP_SETTINGS = "Set the trunk to develop and the remote to upstream"
COMMIT_DEVELOP_SECOND = "Add the second commit on develop"
MEMBER_TRUNK = "trunk"
MEMBER_REMOTE = "remote"
DEVELOP_ON_UPSTREAM_DOCUMENT = {MEMBER_TRUNK: TRUNK_DEVELOP, MEMBER_REMOTE: REMOTE_UPSTREAM}
FRAMEWORK_DEVELOP_ON_UPSTREAM_DOCUMENT = {NAMESPACE_DELIVERY: DEVELOP_ON_UPSTREAM_DOCUMENT}
COMMAND_DEPLOY_GUARD = "deploy-guard"
OPTION_EVENT_FILE = "--event-file"
EVENT_FILE_NAME = "event.json"
EVENT_AFTER = "after"
EXIT_REFUSED = 4  # merge_steward.EXIT_REFUSED
TEXT_TIP_OF_DEVELOP = f"the tip of {TRUNK_DEVELOP}"
TEXT_ON_DEVELOP = f"is on {TRUNK_DEVELOP}"
TEXT_SUPERSEDED = "superseded"


def identity_options(*, hooks: Path) -> List[str]:
    """The options of ``test_merge_steward.py``'s ``IDENTITY``: hooks off, a fixed user, no signing, ``main``."""
    return [
        "-c",
        f"core.hooksPath={hooks.as_posix()}",
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "init.defaultBranch=main",
    ]


def environment_without_git_variables() -> Dict[str, str]:
    """This process's environment without any ``GIT_`` variable (a ``GIT_DIR`` set by a hook that runs the suite would
    otherwise point every child's git at that hook's repository)."""
    return {name: value for name, value in os.environ.items() if not name.upper().startswith(GIT_VARIABLE_PREFIX)}


class ChildSession:
    """Runs every child process of one test and keeps each child's output for the token check."""

    def __init__(self, *, base: Path, hooks: Path) -> None:
        self.base = base
        self.identity = identity_options(hooks=hooks)
        self.outputs: List[Tuple[str, str]] = []

    def run(self, *, argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        """Run ``argv`` from ``cwd``, bounded, with no input, and record both of its streams."""
        completed = subprocess.run(
            args=list(argv),
            cwd=str(cwd),
            env=environment_without_git_variables(),
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )
        label = " ".join(argv)
        self.outputs.extend([(label, completed.stdout), (label, completed.stderr)])
        return completed

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """Run one git command of the fixture; a failure is an assertion that names it."""
        completed = self.run(argv=["git", *self.identity, *args], cwd=cwd)
        if completed.returncode != EXIT_OK:
            raise AssertionError(f"git {' '.join(args)} exited {completed.returncode}:\n{completed.stderr}")
        return completed.stdout

    def settings(self, *, cwd: Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        """Run the accessor's command line from ``cwd``, the project root."""
        return self.run(argv=[sys.executable, str(SCRIPT), *args], cwd=cwd)

    def assert_no_output_holds_the_token(self) -> None:
        leaking = [label for label, text in self.outputs if TOKEN in text]
        assert not leaking, f"the output of these children holds the test token: {leaking}"


@pytest.fixture
def session(tmp_path: Path) -> ChildSession:
    hooks = tmp_path / HOOKS_DIR_NAME
    hooks.mkdir()
    return ChildSession(base=tmp_path, hooks=hooks)


def bare_remote_and_checkout(*, session: ChildSession, remote_name: str) -> Path:
    """A bare ``remote.git`` and a checkout ``work`` whose one remote, ``remote_name``, is that bare repository."""
    remote = session.base / REMOTE_DIR_NAME
    work = session.base / WORK_DIR_NAME
    session.git(cwd=session.base, args=["init", "--bare", "-b", TRUNK, remote.as_posix()])
    session.git(cwd=session.base, args=["init", "-b", TRUNK, work.as_posix()])
    session.git(cwd=work, args=["remote", "add", remote_name, remote.as_posix()])
    return work


def commit_and_push(
    *, session: ChildSession, work: Path, paths: Sequence[Path], message: str, remote_name: str, branch: str = TRUNK
) -> None:
    """Stage ``paths`` (deletions included), commit them and push ``branch``, the trunk ``main`` unless named. The
    remote is configured by ``git remote add``, so the push also moves its tracking ref,
    ``refs/remotes/<remote_name>/<branch>``."""
    session.git(cwd=work, args=["add", "--all", "--", *[path.as_posix() for path in paths]])
    session.git(cwd=work, args=["commit", "-m", message])
    session.git(cwd=work, args=["push", remote_name, branch])


def write_json(*, path: Path, document: object) -> bytes:
    """Write ``document`` as UTF-8 JSON with LF line ends and return the bytes written (they are compared later)."""
    data = (json.dumps(document, indent=2) + "\n").encode(TEXT_ENCODING)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def snapshot(*, path: Path) -> bytes:
    assert path.is_file(), f"{path} exists"
    return path.read_bytes()


def read_json(*, path: Path) -> object:
    return json.loads(snapshot(path=path).decode(TEXT_ENCODING))


def outcome(*, completed: subprocess.CompletedProcess[str]) -> str:
    return f"{completed.args}: exit {completed.returncode}\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"


def assert_succeeds(*, completed: subprocess.CompletedProcess[str]) -> None:
    assert completed.returncode == EXIT_OK, outcome(completed=completed)


def assert_prints(*, completed: subprocess.CompletedProcess[str], line: str) -> None:
    """The child exited 0 and printed exactly one line, ``line``."""
    assert_succeeds(completed=completed)
    assert completed.stdout.splitlines() == [line], outcome(completed=completed)


def assert_refused(*, completed: subprocess.CompletedProcess[str], named: str) -> None:
    """The child exited 1, its standard error names ``named``, and it printed no traceback."""
    assert completed.returncode == EXIT_SETTINGS_ERROR, outcome(completed=completed)
    assert named in completed.stderr, f"the refusal names {named}; {outcome(completed=completed)}"
    assert TRACEBACK not in completed.stderr, f"a refusal is not a crash; {outcome(completed=completed)}"


def test_the_cli_drives_a_repository_with_a_bare_remote(session: ChildSession) -> None:
    assert SCRIPT.is_file(), f"the accessor's command line is {SCRIPT}"
    work = bare_remote_and_checkout(session=session, remote_name=REMOTE_ORIGIN)

    # 1. Today's files: config/delivery.json and the .gitignore committed and pushed; config/gitlab.json, with a
    #    hostname, a project path and the test token, gitignored and untracked.
    (work / GITIGNORE).write_bytes(GITIGNORE_TEXT.encode(TEXT_ENCODING))
    write_json(path=work / DELIVERY_JSON, document=TODAYS_DELIVERY_DOCUMENT)
    write_json(path=work / GITLAB_JSON, document=TODAYS_GITLAB_DOCUMENT)
    commit_and_push(
        session=session,
        work=work,
        paths=[GITIGNORE, DELIVERY_JSON],
        message=COMMIT_TODAYS_SETTINGS,
        remote_name=REMOTE_ORIGIN,
    )

    # 2. Legacy mode answers from the old file, and the old files pass the check.
    assert_prints(completed=session.settings(cwd=work, args=[COMMAND_GET, KEY_MERGE]), line=LINE_LEGACY_STEWARD)
    assert_succeeds(completed=session.settings(cwd=work, args=[COMMAND_CHECK]))

    # 3. A project-scoped set beside an old file is refused and points at migrate.
    assert_refused(
        completed=session.settings(cwd=work, args=[COMMAND_SET, KEY_MERGE, MERGE_DIRECT]), named=NAMES_MIGRATE
    )
    assert not (work / PROJECT_FILE).exists(), f"a refused set writes no {PROJECT_FILE.as_posix()}"

    # 4. migrate wraps both objects, moves the token and deletes the old files; no child printed the token.
    assert_succeeds(completed=session.settings(cwd=work, args=[COMMAND_MIGRATE]))
    migrated = read_json(path=work / PROJECT_FILE)
    assert migrated == MIGRATED_PROJECT_DOCUMENT, f"the project file wraps both old objects: {migrated}"
    assert snapshot(path=work / TOKEN_FILE) == TOKEN_FILE_BYTES, f"{TOKEN_FILE.as_posix()} holds the token and LF"
    assert not (work / DELIVERY_JSON).exists(), f"migrate deletes {DELIVERY_JSON.as_posix()}"
    assert not (work / GITLAB_JSON).exists(), f"migrate deletes {GITLAB_JSON.as_posix()}"
    session.assert_no_output_holds_the_token()

    # 5. The trunk has not received the migration: it still answers from its config/delivery.json.
    assert_prints(
        completed=session.settings(cwd=work, args=[COMMAND_GET, KEY_MERGE, OPTION_TRUNK]),
        line=LINE_TRUNK_LEGACY_STEWARD,
    )

    # 6. A set, a commit and a push: the trunk now answers from its config/framework.json.
    assert_succeeds(completed=session.settings(cwd=work, args=[COMMAND_SET, KEY_MERGE, MERGE_DIRECT]))
    commit_and_push(
        session=session,
        work=work,
        paths=[CONFIG_DIR],
        message=COMMIT_MIGRATED_SETTINGS,
        remote_name=REMOTE_ORIGIN,
    )
    assert_prints(
        completed=session.settings(cwd=work, args=[COMMAND_GET, KEY_MERGE, OPTION_TRUNK]),
        line=LINE_TRUNK_MIGRATED_DIRECT,
    )

    # 7. The machine-scoped key goes to the machine file; list --json names each value's file.
    assert_succeeds(completed=session.settings(cwd=work, args=[COMMAND_SET, KEY_TOKEN_TYPE, VALUE_BEARER]))
    listed = session.settings(cwd=work, args=[COMMAND_LIST, OPTION_JSON])
    assert_succeeds(completed=listed)
    listing = json.loads(listed.stdout)
    assert isinstance(listing, dict), outcome(completed=listed)
    assert listing.get(KEY_TOKEN_TYPE) == {FIELD_VALUE: VALUE_BEARER, FIELD_ORIGIN: ORIGIN_MACHINE_FILE}, listing
    assert listing.get(KEY_MERGE) == {FIELD_VALUE: MERGE_DIRECT, FIELD_ORIGIN: ORIGIN_PROJECT_FILE}, listing
    project_bytes = snapshot(path=work / PROJECT_FILE)
    machine_bytes = snapshot(path=work / MACHINE_FILE)

    # 8. A misspelt key is refused by name, and neither new file changes.
    assert_refused(
        completed=session.settings(cwd=work, args=[COMMAND_SET, KEY_MISSPELT, VALUE_MISSPELT]), named=KEY_MISSPELT
    )
    assert snapshot(path=work / PROJECT_FILE) == project_bytes, f"a refused set leaves {PROJECT_FILE.as_posix()}"
    assert snapshot(path=work / MACHINE_FILE) == machine_bytes, f"a refused set leaves {MACHINE_FILE.as_posix()}"

    # 9. A project-scoped key in the machine file fails the check by name; the machine file then gets its step-7
    #    bytes back.
    hand_written = write_json(path=work / MACHINE_FILE, document=HAND_WRITTEN_MACHINE_DOCUMENT)
    assert_refused(completed=session.settings(cwd=work, args=[COMMAND_CHECK]), named=KEY_MERGE)
    assert snapshot(path=work / MACHINE_FILE) == hand_written, "check writes nothing"
    (work / MACHINE_FILE).write_bytes(machine_bytes)

    # 10. With delivery.remote set to upstream, whose tracking ref does not exist, the trunk read is an error naming
    #     the ref, never the checkout's value.
    assert_succeeds(completed=session.settings(cwd=work, args=[COMMAND_SET, KEY_REMOTE, REMOTE_UPSTREAM]))
    trunk_read = session.settings(cwd=work, args=[COMMAND_GET, KEY_MERGE, OPTION_TRUNK])
    assert_refused(completed=trunk_read, named=MISSING_UPSTREAM_REF)
    # No fall back to the checkout's files: its value is not printed.
    assert CHECKOUT_DIRECT_VALUE not in trunk_read.stdout, outcome(completed=trunk_read)

    session.assert_no_output_holds_the_token()


def head_commit(*, session: ChildSession, work: Path) -> str:
    return session.git(cwd=work, args=["rev-parse", "HEAD"]).strip()


def develop_checkout_on_upstream(
    *, session: ChildSession, settings_file: Path, settings_document: object
) -> Tuple[Path, str, str]:
    """A checkout ``work`` whose only remote, ``upstream``, is a bare repository, with the steward and the accessor
    copied into ``work/scripts/`` (so the steward's ``ROOT`` is ``work``) and ``settings_file`` holding
    ``settings_document``. Two commits on ``develop`` are pushed, the first holding the settings file. Returns the
    checkout, the first commit and the tip."""
    assert SCRIPT.is_file(), f"the accessor is {SCRIPT}"
    assert STEWARD_SCRIPT.is_file(), f"the steward is {STEWARD_SCRIPT}"
    work = bare_remote_and_checkout(session=session, remote_name=REMOTE_UPSTREAM)
    remotes = session.git(cwd=work, args=["remote"]).split()
    assert remotes == [REMOTE_UPSTREAM], f"upstream is the checkout's only remote: {remotes}"
    session.git(cwd=work, args=["symbolic-ref", "HEAD", DEVELOP_HEAD_REF])
    scripts = work / SCRIPTS_DIR_NAME
    scripts.mkdir()
    for source in (STEWARD_SCRIPT, SCRIPT):
        shutil.copyfile(src=source, dst=scripts / source.name)

    write_json(path=work / settings_file, document=settings_document)
    commit_and_push(
        session=session,
        work=work,
        paths=[settings_file],
        message=COMMIT_DEVELOP_SETTINGS,
        remote_name=REMOTE_UPSTREAM,
        branch=TRUNK_DEVELOP,
    )
    first = head_commit(session=session, work=work)
    (work / SECOND_FILE).write_bytes(data=SECOND_FILE_TEXT.encode(encoding=TEXT_ENCODING))
    commit_and_push(
        session=session,
        work=work,
        paths=[SECOND_FILE],
        message=COMMIT_DEVELOP_SECOND,
        remote_name=REMOTE_UPSTREAM,
        branch=TRUNK_DEVELOP,
    )
    return work, first, head_commit(session=session, work=work)


def deploy_guard(*, session: ChildSession, work: Path, sha: str) -> subprocess.CompletedProcess[str]:
    """Write the event ``{"after": sha}`` to ``work/event.json`` and run the checkout's steward on it, from ``work``:
    ``sys.executable scripts/merge_steward.py deploy-guard --event-file event.json``."""
    write_json(path=work / EVENT_FILE_NAME, document={EVENT_AFTER: sha})
    steward = (Path(SCRIPTS_DIR_NAME) / STEWARD_SCRIPT.name).as_posix()
    return session.run(
        argv=[sys.executable, steward, COMMAND_DEPLOY_GUARD, OPTION_EVENT_FILE, EVENT_FILE_NAME], cwd=work
    )


def assert_the_guard_reads_develop_on_upstream(*, work: Path, session: ChildSession, first: str, tip: str) -> None:
    """The steward fetched ``develop`` from ``upstream``: it admits the tip and refuses the first commit as
    superseded. A steward that read the defaults would fetch ``origin``, which this checkout does not have."""
    admitted = deploy_guard(session=session, work=work, sha=tip)
    assert admitted.returncode == EXIT_OK, f"the tip of develop on upstream is admitted; {outcome(completed=admitted)}"
    assert TEXT_TIP_OF_DEVELOP in admitted.stdout, outcome(completed=admitted)
    assert TRACEBACK not in admitted.stderr, outcome(completed=admitted)

    refused = deploy_guard(session=session, work=work, sha=first)
    assert refused.returncode == EXIT_REFUSED, f"an older develop commit is refused; {outcome(completed=refused)}"
    assert f"{first} {TEXT_ON_DEVELOP}" in refused.stdout, outcome(completed=refused)
    assert TEXT_SUPERSEDED in refused.stdout, outcome(completed=refused)
    assert TRACEBACK not in refused.stderr, outcome(completed=refused)


def test_deploy_guard_reads_trunk_and_remote_from_framework_json(session: ChildSession) -> None:
    """AC-9.2: with ``delivery.trunk = develop`` and ``delivery.remote = upstream`` in ``config/framework.json`` and no
    ``config/delivery.json``, ``deploy-guard`` judges against ``refs/remotes/upstream/develop``."""
    work, first, tip = develop_checkout_on_upstream(
        session=session, settings_file=PROJECT_FILE, settings_document=FRAMEWORK_DEVELOP_ON_UPSTREAM_DOCUMENT
    )
    assert not (work / DELIVERY_JSON).exists(), f"this row has no {DELIVERY_JSON.as_posix()}"

    assert_the_guard_reads_develop_on_upstream(work=work, session=session, first=first, tip=tip)


def test_deploy_guard_reads_a_legacy_delivery_json(session: ChildSession) -> None:
    """AC-5.6: the same values in a legacy ``config/delivery.json``, with no ``config/framework.json``, give the same
    exits and lines."""
    work, first, tip = develop_checkout_on_upstream(
        session=session, settings_file=DELIVERY_JSON, settings_document=DEVELOP_ON_UPSTREAM_DOCUMENT
    )
    assert not (work / PROJECT_FILE).exists(), f"this row has no {PROJECT_FILE.as_posix()}"

    assert_the_guard_reads_develop_on_upstream(work=work, session=session, first=first, tip=tip)
