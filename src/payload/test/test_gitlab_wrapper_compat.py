"""Tests for ``scripts/gitlab_wrapper.py``, the GitLab wrapper's entry script, and the subcommands it serves.

What is pinned (issue #13, ``design.md`` D3 and D7; UB-1, UB-2; issue #91 D7 and D9, AC-6.3, AC-7.3): ``_load_config``
refuses, with ``GitLabAPIError``, no settings at all and an absent, empty or ``PASTE_`` value of ``gitlab.hostname`` or
``gitlab.project_id``, naming the key and its origin; a missing, empty or ``PASTE_`` token, naming
``credentials/gitlab-pat.txt``; a token holding any character outside ``!`` to ``~``, naming its file (the token file,
or for a trailing line feed a ``config/gitlab.json`` git ignores, with ``U+000A``), and neither the message nor
``details`` holds the value; and a ``gitlab.token_type`` other than ``private``, ``bearer`` and ``job`` in the machine
file, naming the key and the file. ``main(argv=...)`` hands a delivery verb to ``steward_delegate`` with the rest of
argv unparsed and returns the steward's exit code; the script exits 2 on a usage error; and a fresh interpreter loads
the file by path with ``importlib.util.spec_from_file_location``, which the import bootstrap keeps possible once the
entry script imports ``gitlab_api`` (D3).

The ``issue`` subcommands (D6; UB-1, UB-2): ``test_a_subcommand_form`` holds one case per argv form and flag — each
pins the exact requests the fake host records (method, URL with its query, JSON body), the JSON on standard output and
the exit code; ``claim-check`` exits 0 when claimed or not open and 3 when open and unclaimed; ``issue start`` exits 1
with no PUT for a closed issue or one assigned to another user, and 1 when the re-read does not confirm the claim;
``issue reopen`` of an open issue sends no PUT; a config holding only the template's keys sends ``PRIVATE-TOKEN`` and
claims with ``in-progress``; a token in the process environment is never sent; and the script with no settings exits 1
naming ``gitlab.hostname``.

The claim verbs and the claim label (issue #101, design.md D1 to D5 and D8): ``issue start`` reads the issue, the
token's user and the claim label ``sff-claim-7`` by title (``include_ancestor_groups=false``); it acquires an absent
label by creating it with the claimer's description, posts the marked claim record comment, sends the one claim
``PUT`` where the label or the assignment is missing and re-reads the issue and the label, exiting 1 when that re-read
finds no claim label. A label naming another claimer or none, and a legacy claim (the in-progress label or an assignee
without the label), are refused with no write; a create error re-reads the label (another claimer: refused; this
claimer: acquired; absent: the create's error). ``issue release`` reads the label first: its own claim, or with
``--claim-host H`` host H's, is retired by the read's ``id`` and then the issue is read with the token's user and one
``PUT`` sends ``remove_labels`` and the other assignees' ids, or ``[0]``; another claimer's, or a label naming none,
exits 1 with no write; a ``--claim-host`` that matches nothing reads the issue, prints it and writes nothing; a retire
answering ``404`` writes nothing more, and one answering any other error exits 1 with no ``PUT``. A label read with no
integer ``id`` exits 1 with no write, in a start and in a release.
``claim-check`` reads the label after the issue and counts it as a claim. A bad ``--host``, ``--run-id`` or
``--claim-host`` is a usage error naming the option. Every label name, description, colour and claim record is this
file's literal, never read from the product; ``socket.gethostname`` is monkeypatched where a case gives no ``--host``.

The ``pipeline``, ``label``, ``mr`` and ``delete-branch`` subcommands (D6; UB-1) are forms of ``test_a_subcommand_form``
as well: ``pipeline status`` asks for the newest pipelines first, ``per_page`` the count (default 1), and prints the
first N; ``pipeline log`` prints text — per failed job of the latest pipeline a header line naming the job's id and
name, then its trace, or one line of text when no job failed or no pipeline exists; ``label list`` and ``mr checks``
read every page; ``delete-branch`` sends the branch as one encoded path segment. ``test_pipeline_wait_exit_codes`` pins
the skeleton's verdicts — 0 success, 10 for each status it ends on without success, 11 at the deadline — through
``main``, and from ``gitlab_api.commands.pipeline.pipeline_wait`` on a ``Transport`` whose clock moves only by the
pauses its ``sleep`` records, so no real time passes.

The settings and the token (issue #91, design D3, D7, D9; AC-5.6, AC-6.3, AC-7.3): the wrapper takes its token from
``credentials/gitlab-pat.txt`` when that file holds one, with or without ``config/framework.json``, and never sends the
token of a ``config/gitlab.json`` beside it; a legacy ``config/gitlab.json`` that git ignores still serves, its
``token_type`` included, and one whose ``token_type`` is none of the three exits 1 naming ``gitlab.token_type`` and
the file, sending nothing (UB-5, verifier refutation R8); a settings error (an unknown ``gitlab.speed``) exits 1
naming the key and the file; and ``gitlab.token_type`` in ``config/framework.local.json`` selects the credential
header.

The file options (issue #187, design.md D1, D3; AC-2.1, AC-2.4, AC-2.5, AC-3.1, AC-3.2, UB-1): ``issue create
--title-file --description-file`` and ``issue comment --body-file`` send the text of each file, its leading byte-order
mark and one final line end left out, in exactly the request the inline twin (``--title``, ``--description``,
``--body``) sends with that text, which holds ``"``, ``'``, a backtick, ``$``, a backslash and inner line ends. An
inline option given with its file option exits 2 with argparse's ``not allowed with``; a file option naming a path no
file is at, or a file whose bytes are not UTF-8, exits 2 with standard error holding ``argument <file option>:`` and the
path; ``issue create`` given neither ``--title`` nor ``--title-file``, and ``issue comment`` neither ``--body`` nor
``--body-file``, exit 2 with argparse's ``one of the arguments`` naming both; none sends a request. Each file lies in
the project and is named by a path relative to it, the working directory. The earlier ``issue create`` and ``issue
comment`` forms are unchanged.

The in-process tests write their config with ``gitlab_wrapper_fixtures.write_config`` into ``tmp_path``, the working
directory by ``monkeypatch.chdir``: ``hostname``, ``project_id`` and ``in_progress_label`` under ``gitlab`` in
``config/framework.json``, ``token_type`` in ``config/framework.local.json``, the token in
``credentials/gitlab-pat.txt``. A test that writes a legacy ``config/gitlab.json`` holding a token makes ``tmp_path`` a
git repository of its own whose ``.gitignore`` names the file (``ignored_project``): outside one, ``git check-ignore``
answers from whatever repository encloses ``tmp_path``. The tests load the entry script by path as
``test_wrapper_delivery.load`` does and call ``main(argv=...)``; the exit code is the return value or the
``SystemExit`` code. The fake GitLab host and the socket guard (``gitlab_wrapper_fixtures.py``, loaded by path) are
installed for every test. The subprocess tests run ``sys.executable`` with ``cwd=tmp_path``. Every token is a fake.

Issue #182's rows (its AC-2.1, AC-3.1 and AC-4.2; its design D1, D3, D7 and D8) run ``main`` through
``gitlab_wrapper_fixtures.run_main`` in a target whose ``.git`` holds the root record in the ``json.dumps`` form of that
design's D1 (``write_root_record``), naming a framework root beside it, each holding the files ``write_config`` writes
(``enter_configured_target``): the settings and the token are the root's, not the target's; a record naming a missing
directory exits 1 naming the record and that directory; and ``main`` calls ``framework_settings.framework_roots`` once,
counted by the stand-in of ``count_framework_roots``.

Run: ``python scripts/run_tests.py src/payload/test/test_gitlab_wrapper_compat.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import logging
import os
import re
import socket
import subprocess
import sys
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional, Sequence, Set, Tuple

import pytest

TEST_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
WRAPPER_FILE = SCRIPTS_DIR / "gitlab_wrapper.py"
WRAPPER_MODULE = "gitlab_wrapper_compat_under_test"
FIXTURES_FILE = TEST_DIR / "gitlab_wrapper_fixtures.py"
FIXTURES_MODULE = "gitlab_wrapper_fixtures"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

CONFIG_DIR = "config"
CONFIG_FILE_NAME = "gitlab.json"
TEXT_ENCODING = "utf-8"

# The files the wrapper reads since issue #91 (design D3, D7), relative to the project root and POSIX-style, as its
# refusals name them: the project file, the machine file, the token file, and the legacy config/gitlab.json.
PROJECT_FILE = f"{CONFIG_DIR}/framework.json"
MACHINE_FILE = f"{CONFIG_DIR}/framework.local.json"
TOKEN_FILE = "credentials/gitlab-pat.txt"
LEGACY_FILE = f"{CONFIG_DIR}/{CONFIG_FILE_NAME}"
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_GITLAB = "gitlab"
# The dotted keys a refusal names (design D2, D4, D9) and the origin of a value no file sets (D3); a refusal of an
# incomplete setting names its origin in parentheses (D9 `_refuse_incomplete`).
KEY_GITLAB_HOSTNAME = "gitlab.hostname"
KEY_GITLAB_PROJECT_ID = "gitlab.project_id"
KEY_GITLAB_TOKEN_TYPE = "gitlab.token_type"
ORIGIN_DEFAULT = "default"
# An unknown member of the project file's gitlab object, and the dotted name a settings error gives it (D4 step 4).
UNKNOWN_MEMBER = "speed"
KEY_GITLAB_UNKNOWN = "gitlab.speed"
# The code point the character refusal names for a trailing line feed (design D7, D9 `_refuse_token_characters`).
LINE_FEED_CODE_POINT = "U+000A"
# A message names a file POSIX-style or with the platform's separator; the check reads it with `/`.
BACKSLASH = "\\"
SLASH = "/"
# The delivery settings `test_delivery_verb_through_main` merges into the project file (issue #91 tasks T4).
MERGE_STEWARD = "steward"
HOST_GITLAB = "gitlab"
FIELD_MERGE = "merge"
FIELD_HOST = "host"

# The keys of config/gitlab.json as gitlab_wrapper_fixtures.write_config takes them (gitlab.* and the token).
FIELD_HOSTNAME = "hostname"
FIELD_PROJECT_ID = "project_id"
FIELD_TOKEN = "token"  # a config key name, not a secret
FIELD_TOKEN_TYPE = "token_type"
FIELD_IN_PROGRESS_LABEL = "in_progress_label"
REQUIRED_KEYS = (FIELD_HOSTNAME, FIELD_PROJECT_ID, FIELD_TOKEN)
PLACEHOLDER_MARKER = "PASTE_"

# Keys of the arguments the fake `subprocess.run` records.
SEEN_COMMAND = "command"
SEEN_INPUT = "input"
# The keyword a `subprocess.run` call may give its argument vector under, when not positionally.
RUN_ARGS = "args"

TOKEN = "glpat-wrapper-compat-test"  # pragma: allowlist secret
# Two printable halves around a refused character; neither may reach a refusal's message or details.
TOKEN_HEAD = "glpat-HeadPart"  # pragma: allowlist secret
TOKEN_TAIL = "TailPart-42"  # pragma: allowlist secret
# The characters a token may hold: `!` to `~`, printable ASCII without the space (design.md D7).
TOKEN_REFUSED_RUN = "[^!-~]+"
# Refused characters, built from their code points so this file stays ASCII.
ZERO_WIDTH_SPACE = chr(0x200B)
DELETE = chr(0x7F)
E_ACUTE = chr(0xE9)
# The token of a legacy config/gitlab.json beside a token file that holds TOKEN: never sent (issue #91 AC-6.3).
LEGACY_TOKEN = "glpat-test-only-0000"  # pragma: allowlist secret

STEWARD_SCRIPT_SUFFIX = "scripts/merge_steward.py"
STEWARD_TOKEN_FLAG = "--token-stdin"
STEWARD_EXIT_REFUSED = 4
EXIT_USAGE = 2
USAGE_PREFIX = "usage:"
TRACEBACK = "Traceback"
CHILD_TIMEOUT_SECONDS = 120

# A project that is a git repository of its own, whose .gitignore names config/gitlab.json, the machine file and
# credentials/ (issue #91 design § Testing Strategy): `git init -b main` with `test_merge_steward.py`'s IDENTITY
# options, hooks off, and the variables that point git at another repository removed from its environment.
GIT_PROGRAM = "git"
TRUNK_BRANCH = "main"
GIT_TIMEOUT_SECONDS = 60
GITIGNORE_FILE = ".gitignore"
GITLAB_IGNORED = (LEGACY_FILE, MACHINE_FILE, "credentials/")
NO_HOOKS_DIR_NAME = "gitlab-wrapper-compat-no-hooks"
#: The variables with which a parent git process points its children at its own repository (`git rev-parse
#: --local-env-vars`), as `merge_steward.GIT_LOCAL_ENV` lists them.
GIT_LOCAL_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
GIT_CONFIG_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")

# A fresh interpreter's program: load the entry script from the absolute path in argv[1] the way
# test_wrapper_delivery.load does; nothing puts the scripts directory on sys.path but the script itself (D3).
LOAD_BY_PATH = "; ".join(
    (
        "import importlib.util, logging, sys",
        "spec = importlib.util.spec_from_file_location('gitlab_wrapper_loaded_by_path', sys.argv[1])",
        "module = importlib.util.module_from_spec(spec)",
        "spec.loader.exec_module(module)",
        "assert issubclass(module.GitLabAPIError, Exception), 'gitlab_wrapper.GitLabAPIError stays importable'",
        "assert callable(module.main), 'gitlab_wrapper.main is callable'",
        "assert not logging.getLogger().handlers, 'loading gitlab_wrapper sets up no logging'",
    )
)


def load_fixtures() -> ModuleType:
    """The fake host module, loaded by path once per process (it is neither a test module nor a package member)."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_FILE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fixtures = load_fixtures()

TEMPLATE_CONFIG: Dict[str, Any] = {
    FIELD_HOSTNAME: fixtures.HOST,
    FIELD_PROJECT_ID: 1,
    FIELD_TOKEN: TOKEN,
    FIELD_IN_PROGRESS_LABEL: "in-progress",
}


@pytest.fixture(autouse=True)
def socket_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    fixtures.install_socket_guard(monkeypatch=monkeypatch)


@pytest.fixture(autouse=True)
def fake_gitlab(monkeypatch: pytest.MonkeyPatch) -> Any:
    return fixtures.FakeGitLab().install(monkeypatch=monkeypatch)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A scratch project as the working directory, with an empty ``config/``."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / CONFIG_DIR).mkdir()
    return tmp_path


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def identity(*, no_hooks: Path) -> List[str]:
    """``test_merge_steward.py``'s IDENTITY options, the hooks directory ``no_hooks``, an empty one."""
    return [
        "-c",
        f"core.hooksPath={no_hooks}",
        "-c",
        "user.name=test",
        "-c",
        "user.email=test@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "-c",
        "init.defaultBranch=main",
    ]


def git(*, cwd: Path, args: Sequence[str], no_hooks: Path) -> None:
    done = subprocess.run(
        [GIT_PROGRAM, *identity(no_hooks=no_hooks), *args],
        cwd=str(cwd),
        env=git_env(),
        capture_output=True,
        text=True,
        check=False,
        stdin=subprocess.DEVNULL,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    if done.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {cwd}: {done.stderr}")


def init_ignoring_repository(*, root: Path, no_hooks: Path) -> None:
    """``root`` initialised as its own git repository whose ``.gitignore`` names ``GITLAB_IGNORED``."""
    git(cwd=root, args=["init", "-q", "-b", TRUNK_BRANCH], no_hooks=no_hooks)
    ignored = "".join(f"{name}\n" for name in GITLAB_IGNORED)
    (root / GITIGNORE_FILE).write_bytes(data=ignored.encode(encoding=TEXT_ENCODING))


@pytest.fixture(scope="session")
def no_hooks(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An empty hooks directory for every git call: a machine-wide hooks directory would otherwise run."""
    return tmp_path_factory.mktemp(basename=NO_HOOKS_DIR_NAME)


@pytest.fixture
def ignored_project(project: Path, no_hooks: Path) -> Path:
    """``project`` as a git repository of its own whose ``.gitignore`` names config/gitlab.json: the wrapper takes a
    token from that file only where git ignores it (issue #91 design D7)."""
    init_ignoring_repository(root=project, no_hooks=no_hooks)
    return project


def load_wrapper() -> ModuleType:
    """The entry script, loaded by path afresh, as ``test_wrapper_delivery.load`` loads a wrapper."""
    spec = importlib.util.spec_from_file_location(name=WRAPPER_MODULE, location=WRAPPER_FILE)
    assert spec and spec.loader, f"{WRAPPER_FILE} is missing"
    module = importlib.util.module_from_spec(spec=spec)
    spec.loader.exec_module(module=module)
    return module


def config_with(*, changes: Optional[Mapping[str, Any]] = None, removed: Sequence[str] = ()) -> Dict[str, Any]:
    """The template's keys with ``changes`` applied and the ``removed`` keys left out."""
    config = {key: value for key, value in TEMPLATE_CONFIG.items() if key not in removed}
    config.update(changes or {})
    return config


def write_json(*, path: Path, content: Mapping[str, Any]) -> None:
    path.write_text(json.dumps(content), encoding=TEXT_ENCODING)


def main_exit_code(*, wrapper: ModuleType, argv: Sequence[str]) -> Any:
    """``main(argv=argv)``'s exit code: its return value, or the code of the ``SystemExit`` it raised."""
    assert "argv" in inspect.signature(wrapper.main).parameters, (
        "the entry script's main takes the argument vector: main(argv=None) -> int (design.md D7)"
    )
    try:
        return wrapper.main(argv=list(argv))
    except SystemExit as exit_request:
        return exit_request.code


def is_steward_command(*, command: Any) -> bool:
    """Whether ``command``, the argument vector a ``subprocess.run`` call was given, runs the merge steward: its second
    item, the script, ends with ``scripts/merge_steward.py`` read with ``/`` as the separator."""
    if not isinstance(command, (list, tuple)) or len(command) < 2:
        return False
    return str(command[1]).replace(BACKSLASH, SLASH).endswith(STEWARD_SCRIPT_SUFFIX)


def capture_steward(*, monkeypatch: pytest.MonkeyPatch, code: int) -> Dict[str, Any]:
    """Replace ``subprocess.run`` so the steward is not executed: the steward's command (``is_steward_command``) fills
    the returned dict with what it was given and answers ``code``; every other command, such as a git call of the
    wrapper's own checks (issue #172 design C3), goes to the real ``subprocess.run``, saved before the replacement."""
    seen: Dict[str, Any] = {}
    real_run = subprocess.run

    def fake_run(*popenargs: Any, **kwargs: Any) -> Any:
        command: Any = popenargs[0] if popenargs else kwargs.get(RUN_ARGS)
        if not is_steward_command(command=command):
            return real_run(*popenargs, **kwargs)
        seen[SEEN_COMMAND] = list(command)
        seen.update(kwargs)
        return subprocess.CompletedProcess(args=command, returncode=code)

    monkeypatch.setattr(subprocess, "run", fake_run)
    return seen


def run_child(*, args: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run ``args`` in a child process from ``cwd`` and decode its output as UTF-8 (D7 reconfigures both streams)."""
    return subprocess.run(
        args=list(args),
        cwd=str(cwd),
        capture_output=True,
        encoding=TEXT_ENCODING,
        errors="replace",
        timeout=CHILD_TIMEOUT_SECONDS,
        check=False,
    )


def printable_pieces(*, value: str) -> List[str]:
    """The runs of ``value`` a token may hold; a refusal that echoed the value would echo one of them."""
    return [piece for piece in re.split(pattern=TOKEN_REFUSED_RUN, string=value) if piece]


class Refusal(NamedTuple):
    """One refusal of ``_load_config``: the config ``fixtures.write_config`` writes (``None``: no file at all), or with
    ``legacy`` the object written as ``config/gitlab.json`` in a project git ignores it in; the texts the message
    names, each read with ``/`` as the separator; the value nothing reported may contain (``None``: not pinned)."""

    config: Optional[Dict[str, Any]]
    named: Tuple[str, ...]
    hidden: Optional[str] = None
    legacy: bool = False


def shown_origin(*, origin: str) -> str:
    """``origin`` as a refusal of an incomplete setting names it: in parentheses (issue #91 design D9)."""
    return f"({origin})"


def refusal_cases() -> List[Any]:
    """One case per refusal rule of ``_load_config`` (issue #13 design.md D7, issue #91 D7 and D9): a setting named by
    its dotted key and its origin (``default`` where no file sets it), a token by the token file, a token character by
    its file, a refused ``gitlab.token_type`` by the key and the machine file. ``token-trailing-newline`` is the legacy
    form: in the token file a trailing line feed ends the line, in a ``config/gitlab.json`` the token is taken as held
    and refused, naming ``U+000A``, which only the character refusal names (issue #91 § Testing Strategy)."""
    unset_hostname = (KEY_GITLAB_HOSTNAME, shown_origin(origin=ORIGIN_DEFAULT))
    cases = [pytest.param(Refusal(config=None, named=unset_hostname), id="file-missing")]
    dotted = {FIELD_HOSTNAME: KEY_GITLAB_HOSTNAME, FIELD_PROJECT_ID: KEY_GITLAB_PROJECT_ID}
    for key in REQUIRED_KEYS:
        placeholder = f"{PLACEHOLDER_MARKER}YOUR_{key.upper()}_HERE"
        absent: Tuple[str, ...] = (TOKEN_FILE,)
        written: Tuple[str, ...] = (TOKEN_FILE,)
        if key in dotted:
            absent = (dotted[key], shown_origin(origin=ORIGIN_DEFAULT))
            written = (dotted[key], shown_origin(origin=PROJECT_FILE))
        forms = [
            ("absent", config_with(removed=(key,)), absent),
            ("empty", config_with(changes={key: ""}), written),
            ("placeholder", config_with(changes={key: placeholder}), written),
        ]
        for form_id, config, named in forms:
            cases.append(pytest.param(Refusal(config=config, named=named), id=f"{key}-{form_id}"))
    legacy_newline = f"{TOKEN}\n"
    cases.append(
        pytest.param(
            Refusal(
                config=config_with(changes={FIELD_TOKEN: legacy_newline}),
                named=(LINE_FEED_CODE_POINT, LEGACY_FILE),
                hidden=legacy_newline,
                legacy=True,
            ),
            id="token-trailing-newline",
        )
    )
    refused_tokens = [
        ("token-zero-width-space", f"{TOKEN_HEAD}{ZERO_WIDTH_SPACE}{TOKEN_TAIL}"),
        ("token-space", f"{TOKEN_HEAD} {TOKEN_TAIL}"),  # U+0020, just below `!`
        ("token-delete", f"{TOKEN_HEAD}{DELETE}{TOKEN_TAIL}"),  # U+007F, just above `~`
        ("token-non-ascii", f"{TOKEN_HEAD}{E_ACUTE}{TOKEN_TAIL}"),
    ]
    for case, token in refused_tokens:
        refusal = Refusal(config=config_with(changes={FIELD_TOKEN: token}), named=(TOKEN_FILE,), hidden=token)
        cases.append(pytest.param(refusal, id=case))
    unknown_type = Refusal(
        config=config_with(changes={FIELD_TOKEN_TYPE: "oauth"}), named=(KEY_GITLAB_TOKEN_TYPE, MACHINE_FILE)
    )
    cases.append(pytest.param(unknown_type, id="token_type-unknown"))
    return cases


@pytest.mark.parametrize("refusal", refusal_cases())
def test_load_config_refusals(refusal: Refusal, project: Path, no_hooks: Path) -> None:
    """Issue #91 AC-6.3, AC-7.3: each refusal names the dotted key and its origin, or the token's file, and never the
    token."""
    if refusal.legacy:
        init_ignoring_repository(root=project, no_hooks=no_hooks)
        write_json(path=project / LEGACY_FILE, content=refusal.config or {})
    elif refusal.config is not None:
        fixtures.write_config(root=project, config=refusal.config)
    wrapper = load_wrapper()
    with pytest.raises(wrapper.GitLabAPIError) as refused:
        wrapper._load_config()
    message = str(refused.value)
    shown = message.replace(BACKSLASH, SLASH)
    for text in refusal.named:
        assert text in shown, f"the refusal names {text!r}: {message!r}"
    if refusal.hidden is not None:
        details = refused.value.details
        reported = message if details is None else f"{message}\n{details}"
        for piece in printable_pieces(value=refusal.hidden):
            assert piece not in reported, "a refused token is named by its file, never echoed (issue #91 design D9)"


@pytest.mark.parametrize(
    ("verb", "args", "steward_verb"),
    [
        pytest.param("dequeue-pr", ["77", "--reason", "x"], "dequeue", id="dequeue-pr"),
        pytest.param("enqueue-pr", ["77"], "enqueue", id="enqueue-pr"),
        pytest.param("queue-status", ["--json"], "status", id="queue-status"),
        pytest.param("wait-landed", ["77", "--timeout-seconds", "540"], "wait-landed", id="wait-landed"),
        pytest.param("check-handoff", ["412"], "check-handoff", id="check-handoff"),
        pytest.param("check-landed", ["77", "78"], "check-landed", id="check-landed"),
    ],
)
def test_delivery_verb_through_main(
    verb: str,
    args: List[str],
    steward_verb: str,
    project: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
) -> None:
    # Issue #91 AC-7.3, tasks T4: the delivery settings merged into the project file write_config returns.
    project_file = fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    settings: Dict[str, Any] = json.loads(s=project_file.read_text(encoding=TEXT_ENCODING))
    settings[NAMESPACE_DELIVERY] = {FIELD_MERGE: MERGE_STEWARD, FIELD_HOST: HOST_GITLAB}
    write_json(path=project_file, content=settings)
    seen = capture_steward(monkeypatch=monkeypatch, code=STEWARD_EXIT_REFUSED)
    wrapper = load_wrapper()
    assert main_exit_code(wrapper=wrapper, argv=[verb, *args]) == STEWARD_EXIT_REFUSED, (
        "main returns the steward's exit code unchanged"
    )
    command = seen.get(SEEN_COMMAND)
    assert command is not None, f"main({[verb, *args]}) did not run the merge steward"
    assert command[1].replace("\\", "/").endswith(STEWARD_SCRIPT_SUFFIX)
    assert command[2:] == [STEWARD_TOKEN_FLAG, steward_verb, *args], "the rest of argv reaches the steward unparsed"
    assert TOKEN not in " ".join(command), "the token never reaches argv"
    assert str(seen.get(SEEN_INPUT, "")).startswith(TOKEN), f"the token of {TOKEN_FILE} goes on stdin"
    assert fake_gitlab.requests == [], "a delivery verb sends no GitLab request of its own"


@pytest.mark.parametrize(
    "argv",
    [pytest.param([], id="no-subcommand"), pytest.param(["no-such-command"], id="unknown-subcommand")],
)
def test_script_usage_error_exits_2(argv: List[str], tmp_path: Path) -> None:
    # No config/gitlab.json: main parses before it loads the config (design.md D7), so a usage error is reported as
    # one whatever the config, and the child has no host it could reach.
    completed = run_child(args=[sys.executable, str(WRAPPER_FILE), *argv], cwd=tmp_path)
    assert completed.returncode == EXIT_USAGE, (
        f"a usage error exits {EXIT_USAGE} through argparse, got {completed.returncode}; stderr:\n{completed.stderr}"
    )
    assert USAGE_PREFIX in completed.stderr, f"argparse prints the usage on stderr:\n{completed.stderr}"
    assert TRACEBACK not in completed.stderr, f"a usage error is not a crash:\n{completed.stderr}"


def test_script_loads_by_path(tmp_path: Path) -> None:
    # `-I`: neither the working directory, the program's directory nor PYTHONPATH reaches sys.path, so only the
    # entry script's own bootstrap can make `gitlab_api` importable (design.md D3).
    completed = run_child(args=[sys.executable, "-I", "-c", LOAD_BY_PATH, str(WRAPPER_FILE)], cwd=tmp_path)
    assert completed.returncode == 0, (
        f"a fresh interpreter loads {WRAPPER_FILE} by path; exit {completed.returncode}, stderr:\n{completed.stderr}"
    )


# --- The subcommands (design.md D6; UB-1, UB-2) ---------------------------------------------------------------------

# This repository's settings template (templates/config/framework.json.template, issue #91 design D8; UB-2).
TEMPLATE_FILE = Path(__file__).resolve().parents[3] / "templates" / "config" / "framework.json.template"

REST_BASE = fixtures.REST_BASE
PROJECT_ID = TEMPLATE_CONFIG[FIELD_PROJECT_ID]
# The page size the transport adds to an offset-paged list: conventions.md "Offset-based" maximum (design.md D4).
PER_PAGE = "per_page=100"
HEADER_NEXT_PAGE = "x-next-page"
HEADER_CONTENT_TYPE = "Content-Type"
CONTENT_TYPE_JSON = "application/json"
# The three credential headers (design.md D4 "Credentials"); a request carries exactly one of them.
HEADER_PRIVATE_TOKEN = "PRIVATE-TOKEN"
HEADER_AUTHORIZATION = "Authorization"
HEADER_JOB_TOKEN = "JOB-TOKEN"

METHOD_GET = "GET"
METHOD_POST = "POST"
METHOD_PUT = "PUT"
METHOD_DELETE = "DELETE"
EXIT_OK = 0
EXIT_API_ERROR = 1
EXIT_CLAIM_UNCLAIMED = 3
# `pipeline wait`'s verdicts, the skeleton's EXIT_WAIT_NOT_SUCCESS and EXIT_WAIT_TIMEOUT (design.md D6).
EXIT_WAIT_NOT_SUCCESS = 10
EXIT_WAIT_TIMEOUT = 11

# Request and response keys: rest/plan.md "Issues API" and "Notes API", rest/software-supply-chain-security.md "Users
# API", and `issue claim-check`'s own output (design.md D6).
FIELD_ID = "id"
FIELD_IID = "iid"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"
FIELD_STATE = "state"
FIELD_LABELS = "labels"
FIELD_ASSIGNEE = "assignee"
FIELD_ASSIGNEES = "assignees"
FIELD_USERNAME = "username"
FIELD_UPDATED_AT = "updated_at"
FIELD_BODY = "body"
FIELD_NOTEABLE_IID = "noteable_iid"
FIELD_MESSAGE = "message"
FIELD_ADD_LABELS = "add_labels"
FIELD_REMOVE_LABELS = "remove_labels"
FIELD_ASSIGNEE_IDS = "assignee_ids"
FIELD_STATE_EVENT = "state_event"
FIELD_CLAIMED = "claimed"

STATE_OPENED = "opened"
STATE_CLOSED = "closed"
EVENT_CLOSE = "close"
EVENT_REOPEN = "reopen"
# `assignee_ids: [0]` unassigns everyone (rest/plan.md "Update an issue").
UNASSIGN_ID = 0

IN_PROGRESS = "in-progress"  # TEMPLATE_CONFIG's in_progress_label and the default (design.md D7)
CONFIGURED_LABEL = "claimed-by-a-worker"
OTHER_LABEL = "needs-triage"
IID = 7
SECOND_IID = 8
ISSUE_TITLE = "Fix the parser"
ISSUE_DESCRIPTION = "Steps to reproduce: run the parser on an empty file."
NOTE_ID = 501
NOTE_BODY = "Claimed; working on it."
#: The comment marker (issue #97 D1), written out here and never read from the product: ``issue comment`` sends the
#: literal marked text of its body, the body, two line feeds and the marker (issue #97 AC-2.1).
COMMENT_MARKER = "<!-- software-factory-framework -->"
COMMENT_MARKER_SEPARATOR = "\n\n"
NOTE_BODY_MARKED = NOTE_BODY + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
UPDATED_BEFORE = "2026-11-10T08:00:00.000Z"
UPDATED_AFTER = "2026-11-10T08:05:00.000Z"
UNKNOWN_USERNAME = "nobody-by-this-name"

# The token's owner (`GET /user`), another user, and the user `--user` names (`GET /users?username=...`).
ME: Dict[str, Any] = {FIELD_ID: 42, FIELD_USERNAME: "maintainer"}
OTHER_USER: Dict[str, Any] = {FIELD_ID: 99, FIELD_USERNAME: "someone-else"}
NAMED_USER: Dict[str, Any] = {FIELD_ID: 77, FIELD_USERNAME: "alice"}

# Variables GitLab clients read a token from (glab, python-gitlab, GitLab CI/CD); the wrapper reads none of them.
ENVIRONMENT_TOKENS: Dict[str, str] = {
    "GITLAB_TOKEN": "glpat-environment-gitlab-token",  # pragma: allowlist secret
    "GITLAB_PRIVATE_TOKEN": "glpat-environment-private-token",  # pragma: allowlist secret
    "GITLAB_ACCESS_TOKEN": "glpat-environment-access-token",  # pragma: allowlist secret
    "PRIVATE_TOKEN": "glpat-environment-bare-private-token",  # pragma: allowlist secret
    "CI_JOB_TOKEN": "glcbt-environment-job-token",  # pragma: allowlist secret
}

# Template values for the template's `PASTE_` placeholders (UB-2).
TEMPLATE_FILLED: Dict[str, Any] = {FIELD_PROJECT_ID: 4242, FIELD_TOKEN: TOKEN}

# --- The claim label and the claimer (issue #101, design.md D1 to D5, D8) -----------------------------------------
# Written out here and never read from the product: the claim label of issue IID (`sff-claim-` and the iid), the `id`
# its read answers (the retire deletes by it, D1, D4), its colour in the `#RRGGBB` form plan#create-a-project-label
# takes (D2: the commands module holds it; the GitHub cases' `ededed`), and the read's query: a project label only.
CLAIM_LABEL = "sff-claim-7"
CLAIM_LABEL_ID = 611
CLAIM_COLOR = "#ededed"
NO_ANCESTOR_GROUPS = "include_ancestor_groups=false"
# The claimer the cases name with `--host` and `--run-id`, its label description and its claim record comment (D2).
CLAIM_HOST = "build-host-1"
CLAIM_RUN = "run-0001"
CLAIMER_OPTIONS = ("--host", CLAIM_HOST, "--run-id", CLAIM_RUN)
CLAIM_DESCRIPTION = "host=build-host-1 run=run-0001"
CLAIM_RECORD = "Claimed for host build-host-1, run run-0001; claim label sff-claim-7."
CLAIM_NOTE_ID = 502
# Another claimer on another host; this host under another run; and a description no claimer reads from, as its
# trailing text keeps it outside the whole-string pattern although it begins with this claimer's fields (D2, D3, D4).
OTHER_CLAIM_HOST = "other-host-2"
OTHER_CLAIM_RUN = "run-0002"
OTHER_HOST_DESCRIPTION = "host=other-host-2 run=run-0002"
OTHER_RUN_DESCRIPTION = "host=build-host-1 run=run-0002"
NO_CLAIMER_DESCRIPTION = "host=build-host-1 run=run-0001 (by hand)"
# How a refused start says to free an abandoned claim, as GitHub's does: retire the holder's host, or delete a label
# that names no claimer.
RETIRE_OTHER_HOST_HINT = "issue release 7 --claim-host other-host-2"
DELETE_LABEL_HINT = "call plan#delete-a-project-label --path label_id="
# The defaults (D8): `socket.gethostname` answers FIXED_HOST_NAME; the run defaults to `unnamed`.
FIXED_HOST_NAME = "fixed-test-host"
DEFAULT_RUN = "unnamed"
DEFAULT_DESCRIPTION = "host=fixed-test-host run=unnamed"
DEFAULT_CLAIM_RECORD = "Claimed for host fixed-test-host, run unnamed; claim label sff-claim-7."
# The caps (D2): Linux's HOST_NAME_MAX, and what GitHub's 100-character description leaves after `host=`, ` run=`
# and the host cap.
HOST_CAP = 64
RUN_CAP = 26
HOST_OVER_CAP = "h" * (HOST_CAP + 1)
RUN_OVER_CAP = "r" * (RUN_CAP + 1)
OPTION_HOST = "--host"
OPTION_RUN_ID = "--run-id"
OPTION_CLAIM_HOST = "--claim-host"
# conventions.md "Responses": `201` with the new resource for creates, `204` for deletes without a body.
CREATED = 201
NO_CONTENT = 204
# The statuses the label records answer here (rest/plan.md "Project labels API"; conventions.md "Body shapes"): a
# read or a retire of no label, a create of a title that exists, a create the token may not make, a lost answer.
NOT_FOUND = 404
FORBIDDEN = 403
CONFLICT = 409
SERVER_ERROR = 500
LABEL_NOT_FOUND = {FIELD_MESSAGE: "404 Label Not Found"}
LABEL_EXISTS = {FIELD_MESSAGE: "Label already exists"}
CREATE_FORBIDDEN_TEXT = "403 Forbidden"
CREATE_FORBIDDEN = {FIELD_MESSAGE: CREATE_FORBIDDEN_TEXT}
SERVER_ERROR_TEXT = "500 Internal Server Error"
SERVER_ERROR_ANSWER = {FIELD_MESSAGE: SERVER_ERROR_TEXT}
# A retire the token may not make: its answer, and the error text the failed release logs (AC-3.1, UB-6).
RETIRE_FORBIDDEN_TEXT = "403 Forbidden"
RETIRE_FORBIDDEN = {FIELD_MESSAGE: RETIRE_FORBIDDEN_TEXT}
# A claim label read answering no integer `id`, the `id` a retire deletes by (D1, D4): the refusal names the read's
# operation (rest/plan.md "Project labels API") and the missing `id`.
READ_LABEL_OPERATION = "plan#retrieve-a-project-label"
NO_INTEGER_ID = f"without an integer {FIELD_ID!r}"
ISSUE_COMMANDS_FILE = SCRIPTS_DIR / "gitlab_api" / "commands" / "issue.py"
ISSUE_COMMANDS_MODULE = "gitlab_api.commands.issue"
ERRORS_MODULE = "gitlab_api.errors"
RESOLVE_CLAIMER = "resolve_claimer"


class Exchange(NamedTuple):
    """One request a subcommand must send, and the fake host's answer to it."""

    method: str
    url: str
    sent: Any = None  # the JSON body the request carries; None: no body
    status: int = 200
    headers: Tuple[Tuple[str, str], ...] = ()
    answer: Any = None  # the response body, sent as JSON


class FormCase(NamedTuple):
    """One argv form: the requests it sends with their answers, the JSON on standard output, the exit code."""

    argv: Tuple[str, ...]
    exchanges: Tuple[Exchange, ...]
    printed: Any  # the JSON value printed on standard output; None: nothing is printed
    exit_code: int = EXIT_OK
    config_changes: Tuple[Tuple[str, Any], ...] = ()  # applied to TEMPLATE_CONFIG for this case
    logged: Tuple[str, ...] = ()  # texts the logged diagnostics name (a refusal naming the holder, issue #101 D3)


def issues_url(*, base: str = REST_BASE, project: Any = PROJECT_ID) -> str:
    return f"{base}/projects/{project}/issues"


def issue_url(*, base: str = REST_BASE, project: Any = PROJECT_ID, iid: int = IID) -> str:
    return f"{issues_url(base=base, project=project)}/{iid}"


def user_url(*, base: str = REST_BASE) -> str:
    return f"{base}/user"


def users_url(*, username: str) -> str:
    return f"{REST_BASE}/users?username={username}"


def with_query(*, url: str, pairs: Sequence[str]) -> str:
    """``url`` with the already-encoded ``pairs`` as its query, in the order given."""
    return f"{url}?{'&'.join(pairs)}"


def issue_record(
    *,
    iid: int = IID,
    state: str = STATE_OPENED,
    labels: Sequence[str] = (),
    assignees: Sequence[Mapping[str, Any]] = (),
    updated_at: str = UPDATED_BEFORE,
) -> Dict[str, Any]:
    """An issue as ``GET /projects/:id/issues/:issue_iid`` returns it, with the fields the subcommands read."""
    people = [dict(person) for person in assignees]
    return {
        FIELD_ID: 9000 + iid,
        FIELD_IID: iid,
        FIELD_TITLE: ISSUE_TITLE,
        FIELD_STATE: state,
        FIELD_LABELS: list(labels),
        FIELD_ASSIGNEES: people,
        FIELD_ASSIGNEE: people[0] if people else None,
        FIELD_UPDATED_AT: updated_at,
    }


def form(
    *,
    case_id: str,
    argv: Sequence[str],
    exchanges: Sequence[Exchange],
    printed: Any,
    exit_code: int = EXIT_OK,
    config_changes: Optional[Mapping[str, Any]] = None,
    logged: Sequence[str] = (),
) -> Any:
    case = FormCase(
        argv=tuple(argv),
        exchanges=tuple(exchanges),
        printed=printed,
        exit_code=exit_code,
        config_changes=tuple((config_changes or {}).items()),
        logged=tuple(logged),
    )
    return pytest.param(case, id=case_id)


# --- The claim label's exchanges (issue #101, design.md D1) ---------------------------------------------------------


def labels_url(*, base: str = REST_BASE, project: Any = PROJECT_ID) -> str:
    """``/projects/:id/labels``: where the claim label is created."""
    return f"{base}/projects/{project}/labels"


def claim_label_url(*, base: str = REST_BASE, project: Any = PROJECT_ID) -> str:
    """The claim label's read: by title, a project label only (design.md D1)."""
    return with_query(url=f"{labels_url(base=base, project=project)}/{CLAIM_LABEL}", pairs=(NO_ANCESTOR_GROUPS,))


def notes_url(*, base: str = REST_BASE, project: Any = PROJECT_ID) -> str:
    return f"{issue_url(base=base, project=project)}/notes"


def claim_label_record(*, description: str) -> Dict[str, Any]:
    """The claim label as the Project labels API returns it."""
    return {FIELD_ID: CLAIM_LABEL_ID, FIELD_NAME: CLAIM_LABEL, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: description}


def claim_label_read(*, description: str, base: str = REST_BASE, project: Any = PROJECT_ID) -> Exchange:
    """The claim label's read answering a label of ``description``."""
    return Exchange(
        method=METHOD_GET,
        url=claim_label_url(base=base, project=project),
        answer=claim_label_record(description=description),
    )


def claim_label_absent(*, base: str = REST_BASE, project: Any = PROJECT_ID) -> Exchange:
    """The claim label's read answering ``404``: no claim (design.md D1)."""
    return Exchange(
        method=METHOD_GET, url=claim_label_url(base=base, project=project), status=NOT_FOUND, answer=LABEL_NOT_FOUND
    )


def claim_label_answering(*, answer: Any) -> Exchange:
    """The claim label's read answering ``answer``, a label record as the case writes it."""
    return Exchange(method=METHOD_GET, url=claim_label_url(), answer=answer)


def claim_label_without_id() -> Dict[str, Any]:
    """This claimer's label as its read might answer it with no ``id``: nothing a retire could delete by (D4)."""
    record = claim_label_record(description=CLAIM_DESCRIPTION)
    del record[FIELD_ID]
    return record


def claim_label_create(
    *,
    description: str = CLAIM_DESCRIPTION,
    status: int = CREATED,
    answer: Any = None,
    base: str = REST_BASE,
    project: Any = PROJECT_ID,
) -> Exchange:
    """The claim label's create, its body ``name``, ``color`` and ``description``; answered ``201`` with the label
    unless ``status`` and ``answer`` say otherwise."""
    created = claim_label_record(description=description) if answer is None else answer
    return Exchange(
        method=METHOD_POST,
        url=labels_url(base=base, project=project),
        sent={FIELD_NAME: CLAIM_LABEL, FIELD_COLOR: CLAIM_COLOR, FIELD_DESCRIPTION: description},
        status=status,
        answer=created,
    )


def claim_record_post(*, record: str = CLAIM_RECORD, base: str = REST_BASE, project: Any = PROJECT_ID) -> Exchange:
    """The claim record comment, its body the record's marked text: the record, a blank line, the comment marker."""
    marked = record + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
    return Exchange(
        method=METHOD_POST,
        url=notes_url(base=base, project=project),
        sent={FIELD_BODY: marked},
        status=CREATED,
        answer={FIELD_ID: CLAIM_NOTE_ID, FIELD_BODY: marked, FIELD_NOTEABLE_IID: IID},
    )


def claim_label_retire(*, status: int = NO_CONTENT, answer: Any = None) -> Exchange:
    """The retire: ``DELETE`` of the claim label by the ``id`` its read answered (design.md D1, D4)."""
    return Exchange(method=METHOD_DELETE, url=f"{labels_url()}/{CLAIM_LABEL_ID}", status=status, answer=answer)


def claim_put(
    *, answer: Dict[str, Any], label: str = IN_PROGRESS, base: str = REST_BASE, project: Any = PROJECT_ID
) -> Exchange:
    """The one claim ``PUT``: the in-progress label added, the token's user assigned."""
    return Exchange(
        method=METHOD_PUT,
        url=issue_url(base=base, project=project),
        sent={FIELD_ADD_LABELS: label, FIELD_ASSIGNEE_IDS: [ME[FIELD_ID]]},
        answer=answer,
    )


def release_issue_step(
    *, before: Dict[str, Any], remaining_ids: Sequence[int], released: Dict[str, Any]
) -> Tuple[Exchange, ...]:
    """The release's issue step (design.md D4): read the issue and the token's user, then one ``PUT`` removing the
    in-progress label and setting ``assignee_ids`` to ``remaining_ids``, the other assignees' ids or ``[0]``."""
    return (
        Exchange(method=METHOD_GET, url=issue_url(), answer=before),
        Exchange(method=METHOD_GET, url=user_url(), answer=ME),
        Exchange(
            method=METHOD_PUT,
            url=issue_url(),
            sent={FIELD_REMOVE_LABELS: IN_PROGRESS, FIELD_ASSIGNEE_IDS: list(remaining_ids)},
            answer=released,
        ),
    )


def start_exchanges(
    *,
    base: str = REST_BASE,
    project: Any = PROJECT_ID,
    label: str = IN_PROGRESS,
    description: str = CLAIM_DESCRIPTION,
    record: str = CLAIM_RECORD,
) -> Tuple[Tuple[Exchange, ...], Dict[str, Any]]:
    """``issue start 7`` that acquires the claim (issue #101 design.md D3): read the issue, resolve the token's user,
    read the claim label (absent), create it with ``description``, post the claim record comment ``record``, ONE claim
    PUT, re-read the issue and the claim label; and the re-read issue, which is what the subcommand prints."""
    url = issue_url(base=base, project=project)
    before = issue_record(labels=(OTHER_LABEL,))
    claimed = issue_record(labels=(OTHER_LABEL, label), assignees=(ME,))
    verified = issue_record(labels=(OTHER_LABEL, label), assignees=(ME,), updated_at=UPDATED_AFTER)
    exchanges = (
        Exchange(method=METHOD_GET, url=url, answer=before),
        Exchange(method=METHOD_GET, url=user_url(base=base), answer=ME),
        claim_label_absent(base=base, project=project),
        claim_label_create(description=description, base=base, project=project),
        claim_record_post(record=record, base=base, project=project),
        claim_put(label=label, answer=claimed, base=base, project=project),
        Exchange(method=METHOD_GET, url=url, answer=verified),
        claim_label_read(description=description, base=base, project=project),
    )
    return exchanges, verified


def issue_list_cases() -> List[Any]:
    """``issue list`` and each of its flags alone: every page (offset paging, design.md D4 ``pages``)."""
    first = issue_record(iid=IID)
    second = issue_record(iid=SECOND_IID, labels=(OTHER_LABEL,))
    cases = [
        form(
            case_id="issue-list",
            argv=("issue", "list"),
            exchanges=(
                Exchange(
                    method=METHOD_GET,
                    url=with_query(url=issues_url(), pairs=(PER_PAGE,)),
                    headers=((HEADER_NEXT_PAGE, "2"),),
                    answer=[first],
                ),
                Exchange(
                    method=METHOD_GET,
                    url=with_query(url=issues_url(), pairs=(PER_PAGE, "page=2")),
                    headers=((HEADER_NEXT_PAGE, ""),),
                    answer=[second],
                ),
            ),
            printed=[first, second],
        )
    ]
    # One flag at a time, so the query's order is the flag's pair and then the transport's page size.
    flags = [
        ("issue-list-state", ("--state", STATE_OPENED), "state=opened"),
        ("issue-list-assignee-any", ("--assignee", "*"), "assignee_id=Any"),
        ("issue-list-assignee-none", ("--assignee", "none"), "assignee_id=None"),
        ("issue-list-assignee-username", ("--assignee", NAMED_USER[FIELD_USERNAME]), "assignee_username[]=alice"),
        ("issue-list-labels", ("--labels", IN_PROGRESS), "labels=in-progress"),
    ]
    for case_id, flag, pair in flags:
        cases.append(
            form(
                case_id=case_id,
                argv=("issue", "list", *flag),
                exchanges=(
                    Exchange(
                        method=METHOD_GET, url=with_query(url=issues_url(), pairs=(pair, PER_PAGE)), answer=[first]
                    ),
                ),
                printed=[first],
            )
        )
    return cases


def issue_create_cases() -> List[Any]:
    """``issue show``, ``issue create`` with each optional flag, ``issue comment``."""
    shown = issue_record(labels=(OTHER_LABEL,), assignees=(OTHER_USER,))
    created = issue_record()
    note = {FIELD_ID: NOTE_ID, FIELD_BODY: NOTE_BODY, FIELD_NOTEABLE_IID: IID}
    creates = [
        ("issue-create", (), {}),
        ("issue-create-description", ("--description", ISSUE_DESCRIPTION), {FIELD_DESCRIPTION: ISSUE_DESCRIPTION}),
        ("issue-create-labels", ("--labels", OTHER_LABEL), {FIELD_LABELS: OTHER_LABEL}),
    ]
    cases = [
        form(
            case_id="issue-show",
            argv=("issue", "show", str(IID)),
            exchanges=(Exchange(method=METHOD_GET, url=issue_url(), answer=shown),),
            printed=shown,
        )
    ]
    for case_id, flag, extra in creates:
        cases.append(
            form(
                case_id=case_id,
                argv=("issue", "create", "--title", ISSUE_TITLE, *flag),
                exchanges=(
                    Exchange(
                        method=METHOD_POST, url=issues_url(), sent={FIELD_TITLE: ISSUE_TITLE, **extra}, answer=created
                    ),
                ),
                printed=created,
            )
        )
    cases.append(
        form(
            case_id="issue-comment",
            argv=("issue", "comment", str(IID), "--body", NOTE_BODY),
            exchanges=(
                Exchange(
                    method=METHOD_POST, url=f"{issue_url()}/notes", sent={FIELD_BODY: NOTE_BODY_MARKED}, answer=note
                ),
            ),
            printed=note,
        )
    )
    return cases


def issue_claim_cases() -> List[Any]:
    """``issue start`` (the default and a configured label), ``issue release`` of an issue with no claim label (today's
    argv, design.md D8; the issue step keeps the other assignees, D4), ``label-add``, ``label-remove``."""
    exchanges, verified = start_exchanges()
    configured_exchanges, configured_verified = start_exchanges(label=CONFIGURED_LABEL)
    released = issue_record(labels=(OTHER_LABEL,))
    labelled = issue_record(labels=(OTHER_LABEL, IN_PROGRESS))
    shared = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(OTHER_USER, ME, NAMED_USER))
    kept = issue_record(labels=(OTHER_LABEL,), assignees=(OTHER_USER, NAMED_USER), updated_at=UPDATED_AFTER)
    return [
        form(
            case_id="issue-start",
            argv=("issue", "start", str(IID), *CLAIMER_OPTIONS),
            exchanges=exchanges,
            printed=verified,
        ),
        form(
            case_id="issue-start-configured-label",
            argv=("issue", "start", str(IID), *CLAIMER_OPTIONS),
            exchanges=configured_exchanges,
            printed=configured_verified,
            config_changes={FIELD_IN_PROGRESS_LABEL: CONFIGURED_LABEL},
        ),
        form(
            case_id="issue-release",
            argv=("issue", "release", str(IID)),
            exchanges=(
                claim_label_absent(),
                *release_issue_step(
                    before=shared, remaining_ids=(OTHER_USER[FIELD_ID], NAMED_USER[FIELD_ID]), released=kept
                ),
            ),
            printed=kept,
        ),
        form(
            case_id="issue-label-add",
            argv=("issue", "label-add", str(IID), "--labels", IN_PROGRESS),
            exchanges=(
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_ADD_LABELS: IN_PROGRESS}, answer=labelled),
            ),
            printed=labelled,
        ),
        form(
            case_id="issue-label-remove",
            argv=("issue", "label-remove", str(IID), "--labels", IN_PROGRESS),
            exchanges=(
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_REMOVE_LABELS: IN_PROGRESS}, answer=released),
            ),
            printed=released,
        ),
    ]


def issue_start_cases() -> List[Any]:
    """``issue start 7`` per issue #101 design.md D3 beyond the acquire of ``issue_claim_cases``: the re-claim, the
    refusals by the claim label and by a legacy claim (no write), each branch of a create error, a re-read (D3 step 8)
    that finds no claim label after the claim's writes or after a re-claim's none, and a label read answering no
    integer ``id``."""
    argv = ("issue", "start", str(IID), *CLAIMER_OPTIONS)
    unclaimed = issue_record(labels=(OTHER_LABEL,))
    held = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,))
    held_again = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,), updated_at=UPDATED_AFTER)
    label_only = issue_record(labels=(OTHER_LABEL, IN_PROGRESS))
    mine_only = issue_record(labels=(OTHER_LABEL,), assignees=(ME,))
    reads = (
        Exchange(method=METHOD_GET, url=issue_url(), answer=unclaimed),
        Exchange(method=METHOD_GET, url=user_url(), answer=ME),
    )
    held_reads = (
        Exchange(method=METHOD_GET, url=issue_url(), answer=held),
        Exchange(method=METHOD_GET, url=user_url(), answer=ME),
    )
    reread_issue = Exchange(method=METHOD_GET, url=issue_url(), answer=held_again)
    verify = (reread_issue, claim_label_read(description=CLAIM_DESCRIPTION))
    # D3 step 8: the re-read issue carries the claim, and the claim label's re-read answers 404.
    verify_no_label = (reread_issue, claim_label_absent())
    legacy = [
        ("issue-start-legacy-label-alone-refused", label_only),
        ("issue-start-legacy-assignment-alone-refused", mine_only),
        ("issue-start-legacy-claim-refused", held),
    ]
    cases = [
        # AC-1.4: the holder's re-run writes nothing: no label, no comment, no PUT; it re-reads and prints the issue.
        form(
            case_id="issue-start-reclaim-writes-nothing",
            argv=argv,
            exchanges=(*held_reads, claim_label_read(description=CLAIM_DESCRIPTION), *verify),
            printed=held_again,
        ),
        # AC-1.4, Residual R2: a re-run after a start that failed past the create completes the issue, posts nothing.
        form(
            case_id="issue-start-reclaim-completes-the-issue",
            argv=argv,
            exchanges=(*reads, claim_label_read(description=CLAIM_DESCRIPTION), claim_put(answer=held), *verify),
            printed=held_again,
        ),
        # AC-2.1: another claimer's label refuses the start, naming the holder; nothing is written.
        form(
            case_id="issue-start-another-host-refused",
            argv=argv,
            exchanges=(*held_reads, claim_label_read(description=OTHER_HOST_DESCRIPTION)),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(OTHER_CLAIM_HOST, OTHER_CLAIM_RUN, RETIRE_OTHER_HOST_HINT),
        ),
        form(
            case_id="issue-start-another-run-refused",
            argv=argv,
            exchanges=(*held_reads, claim_label_read(description=OTHER_RUN_DESCRIPTION)),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(OTHER_CLAIM_RUN,),
        ),
        # AC-2.1: a label naming no claimer is refused, naming the claim label.
        form(
            case_id="issue-start-label-names-no-claimer-refused",
            argv=argv,
            exchanges=(*reads, claim_label_read(description=NO_CLAIMER_DESCRIPTION)),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(CLAIM_LABEL, DELETE_LABEL_HINT),
        ),
        # D3 step 5, the race lost: the create answers 409 and the re-read names the holder; no comment, no PUT.
        form(
            case_id="issue-start-create-conflict-another-holds",
            argv=argv,
            exchanges=(
                *reads,
                claim_label_absent(),
                claim_label_create(status=CONFLICT, answer=LABEL_EXISTS),
                claim_label_read(description=OTHER_HOST_DESCRIPTION),
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(OTHER_CLAIM_HOST,),
        ),
        # D3 step 5, the answer lost: the create errors and the re-read names this claimer, which acquired it.
        form(
            case_id="issue-start-create-error-this-claimer-holds",
            argv=argv,
            exchanges=(
                *reads,
                claim_label_absent(),
                claim_label_create(status=SERVER_ERROR, answer=SERVER_ERROR_ANSWER),
                claim_label_read(description=CLAIM_DESCRIPTION),
                claim_record_post(),
                claim_put(answer=held),
                *verify,
            ),
            printed=held_again,
        ),
        # D3 step 5: the create errors and the re-read finds no label: the create's error; no comment, no PUT.
        form(
            case_id="issue-start-create-error-label-absent",
            argv=argv,
            exchanges=(
                *reads,
                claim_label_absent(),
                claim_label_create(status=FORBIDDEN, answer=CREATE_FORBIDDEN),
                claim_label_absent(),
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(CREATE_FORBIDDEN_TEXT,),
        ),
        # AC-1.2, UB-3: the acquire's create, comment and PUT are sent, the re-read issue carries the claim, but the
        # re-read finds no claim label: exit 1 naming the label, nothing printed, so no claim is reported.
        form(
            case_id="issue-start-claim-label-not-on-re-read",
            argv=argv,
            exchanges=(
                *reads,
                claim_label_absent(),
                claim_label_create(),
                claim_record_post(),
                claim_put(answer=held),
                *verify_no_label,
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(CLAIM_LABEL,),
        ),
        # AC-1.2, UB-3: the holder's re-run writes nothing, and the re-read finds its claim label gone: exit 1.
        form(
            case_id="issue-start-reclaim-claim-label-not-on-re-read",
            argv=argv,
            exchanges=(*held_reads, claim_label_read(description=CLAIM_DESCRIPTION), *verify_no_label),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(CLAIM_LABEL,),
        ),
        # AC-3.1, D1: a claim label read answering no integer `id` refuses the start, naming it; nothing is written.
        form(
            case_id="issue-start-label-without-an-id-refused",
            argv=argv,
            exchanges=(*reads, claim_label_answering(answer=claim_label_without_id())),
            printed=None,
            exit_code=EXIT_API_ERROR,
            logged=(READ_LABEL_OPERATION, NO_INTEGER_ID),
        ),
    ]
    # AC-2.2: a legacy claim, no claim label but the in-progress label or the token's user's assignment, is refused.
    for case_id, before in legacy:
        cases.append(
            form(
                case_id=case_id,
                argv=argv,
                exchanges=(
                    Exchange(method=METHOD_GET, url=issue_url(), answer=before),
                    Exchange(method=METHOD_GET, url=user_url(), answer=ME),
                    claim_label_absent(),
                ),
                printed=None,
                exit_code=EXIT_API_ERROR,
            )
        )
    return cases


def issue_release_cases() -> List[Any]:
    """``issue release 7`` per each row of issue #101 design.md D4 and its "none" variants, beyond the plain release
    of an issue with no claim label in ``issue_claim_cases``: the retire by the read's ``id`` before the issue step,
    the refusals with no write, ``--claim-host`` matching host H whatever the run and matching nothing, a retire
    answering ``404``, a retire answering another error (exit 1, the issue step not run) and a label read answering
    no integer ``id`` (exit 1, no write)."""
    plain = ("issue", "release", str(IID), *CLAIMER_OPTIONS)
    by_host = ("issue", "release", str(IID), OPTION_CLAIM_HOST, CLAIM_HOST)
    mine = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,))
    shared = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME, OTHER_USER))
    nobody = issue_record(labels=(OTHER_LABEL,), updated_at=UPDATED_AFTER)
    others = issue_record(labels=(OTHER_LABEL,), assignees=(OTHER_USER,), updated_at=UPDATED_AFTER)
    read_mine = Exchange(method=METHOD_GET, url=issue_url(), answer=mine)
    cases = [
        # AC-3.1: this claimer's label is retired, then the issue step; the only assignee was the token's user: [0].
        form(
            case_id="issue-release-own-claim",
            argv=plain,
            exchanges=(
                claim_label_read(description=CLAIM_DESCRIPTION),
                claim_label_retire(),
                *release_issue_step(before=mine, remaining_ids=(UNASSIGN_ID,), released=nobody),
            ),
            printed=nobody,
        ),
        # AC-3.1: the retire answers 404, another release retired it: nothing more is written; the read issue printed.
        form(
            case_id="issue-release-retire-answers-404",
            argv=plain,
            exchanges=(
                claim_label_read(description=CLAIM_DESCRIPTION),
                claim_label_retire(status=NOT_FOUND, answer=LABEL_NOT_FOUND),
                read_mine,
            ),
            printed=mine,
        ),
        # AC-3.4: --claim-host retires host H's label whatever its run; the issue step keeps the other assignee.
        form(
            case_id="issue-release-claim-host-retires-any-run",
            argv=by_host,
            exchanges=(
                claim_label_read(description=OTHER_RUN_DESCRIPTION),
                claim_label_retire(),
                *release_issue_step(before=shared, remaining_ids=(OTHER_USER[FIELD_ID],), released=others),
            ),
            printed=others,
        ),
    ]
    # AC-3.2: a plain release of another claimer's label, or of one naming no claimer, exits 1 and writes nothing.
    refused = [
        ("issue-release-another-host-refused", OTHER_HOST_DESCRIPTION),
        ("issue-release-another-run-refused", OTHER_RUN_DESCRIPTION),
        ("issue-release-label-names-no-claimer-refused", NO_CLAIMER_DESCRIPTION),
    ]
    for case_id, description in refused:
        cases.append(
            form(
                case_id=case_id,
                argv=plain,
                exchanges=(claim_label_read(description=description),),
                printed=None,
                exit_code=EXIT_API_ERROR,
            )
        )
    # AC-3.5: --claim-host H with no label, another host's, or one naming no claimer writes nothing and exits 0.
    untouched = [
        ("issue-release-claim-host-no-label-writes-nothing", claim_label_absent()),
        ("issue-release-claim-host-another-host-writes-nothing", claim_label_read(description=OTHER_HOST_DESCRIPTION)),
        (
            "issue-release-claim-host-label-names-no-claimer-writes-nothing",
            claim_label_read(description=NO_CLAIMER_DESCRIPTION),
        ),
    ]
    for case_id, label_read in untouched:
        cases.append(form(case_id=case_id, argv=by_host, exchanges=(label_read, read_mine), printed=mine))
    # AC-3.1, UB-6: a retire answering an error other than 404 exits 1 logging it; the issue step is not run, no PUT.
    failed_retires = [
        ("issue-release-retire-forbidden", FORBIDDEN, RETIRE_FORBIDDEN, RETIRE_FORBIDDEN_TEXT),
        ("issue-release-retire-server-error", SERVER_ERROR, SERVER_ERROR_ANSWER, SERVER_ERROR_TEXT),
    ]
    for case_id, status, answer, text in failed_retires:
        cases.append(
            form(
                case_id=case_id,
                argv=plain,
                exchanges=(
                    claim_label_read(description=CLAIM_DESCRIPTION),
                    claim_label_retire(status=status, answer=answer),
                ),
                printed=None,
                exit_code=EXIT_API_ERROR,
                logged=(text,),
            )
        )
    # AC-3.1: the retire deletes by the read's integer `id`; a read answering none exits 1 naming it: no DELETE, no PUT.
    no_integer_id = [
        ("issue-release-label-without-an-id", claim_label_without_id()),
        (
            "issue-release-label-id-not-an-integer",
            {**claim_label_record(description=CLAIM_DESCRIPTION), FIELD_ID: str(CLAIM_LABEL_ID)},
        ),
    ]
    for case_id, record in no_integer_id:
        cases.append(
            form(
                case_id=case_id,
                argv=plain,
                exchanges=(claim_label_answering(answer=record),),
                printed=None,
                exit_code=EXIT_API_ERROR,
                logged=(READ_LABEL_OPERATION, NO_INTEGER_ID),
            )
        )
    return cases


def issue_assign_cases() -> List[Any]:
    """``issue assign`` with ``--me``, ``--user U`` (and a username no user has), ``--unassign``."""
    mine = issue_record(assignees=(ME,))
    theirs = issue_record(assignees=(NAMED_USER,))
    nobody = issue_record()
    return [
        form(
            case_id="issue-assign-me",
            argv=("issue", "assign", str(IID), "--me"),
            exchanges=(
                Exchange(method=METHOD_GET, url=user_url(), answer=ME),
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_ASSIGNEE_IDS: [ME[FIELD_ID]]}, answer=mine),
            ),
            printed=mine,
        ),
        form(
            case_id="issue-assign-user",
            argv=("issue", "assign", str(IID), "--user", NAMED_USER[FIELD_USERNAME]),
            exchanges=(
                Exchange(method=METHOD_GET, url=users_url(username=NAMED_USER[FIELD_USERNAME]), answer=[NAMED_USER]),
                Exchange(
                    method=METHOD_PUT, url=issue_url(), sent={FIELD_ASSIGNEE_IDS: [NAMED_USER[FIELD_ID]]}, answer=theirs
                ),
            ),
            printed=theirs,
        ),
        form(
            case_id="issue-assign-user-unknown",
            argv=("issue", "assign", str(IID), "--user", UNKNOWN_USERNAME),
            exchanges=(Exchange(method=METHOD_GET, url=users_url(username=UNKNOWN_USERNAME), answer=[]),),
            printed=None,
            exit_code=EXIT_API_ERROR,
        ),
        form(
            case_id="issue-assign-unassign",
            argv=("issue", "assign", str(IID), "--unassign"),
            exchanges=(
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_ASSIGNEE_IDS: [UNASSIGN_ID]}, answer=nobody),
            ),
            printed=nobody,
        ),
    ]


def issue_state_cases() -> List[Any]:
    """``issue close``; ``issue reopen`` of a closed issue (an open one: ``test_issue_reopen_of_open_issue``)."""
    closed = issue_record(state=STATE_CLOSED)
    reopened = issue_record(updated_at=UPDATED_AFTER)
    return [
        form(
            case_id="issue-close",
            argv=("issue", "close", str(IID)),
            exchanges=(
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_STATE_EVENT: EVENT_CLOSE}, answer=closed),
            ),
            printed=closed,
        ),
        form(
            case_id="issue-reopen",
            argv=("issue", "reopen", str(IID)),
            exchanges=(
                Exchange(method=METHOD_GET, url=issue_url(), answer=closed),
                Exchange(method=METHOD_PUT, url=issue_url(), sent={FIELD_STATE_EVENT: EVENT_REOPEN}, answer=reopened),
            ),
            printed=reopened,
        ),
    ]


# --- The pipeline, label, mr and delete-branch subcommands (design.md D6; UB-1) ----------------------------------

# Request and response keys: rest/verify.md "Pipelines API" and "Jobs API", rest/plan.md "Project labels API",
# rest/ai-coding.md "Merge requests API" and "Merge request approvals API"; the keys of `pipeline wait`'s summary line
# (the skeleton's) and of `delete-branch`'s output (design.md D6).
FIELD_STATUS = "status"
FIELD_REF = "ref"
FIELD_WEB_URL = "web_url"
FIELD_NAME = "name"
FIELD_STAGE = "stage"
FIELD_COLOR = "color"
FIELD_SOURCE_BRANCH = "source_branch"
FIELD_TARGET_BRANCH = "target_branch"
FIELD_REMOVE_SOURCE_BRANCH = "remove_source_branch"
FIELD_SHOULD_REMOVE_SOURCE_BRANCH = "should_remove_source_branch"
FIELD_MERGE_STATUS = "merge_status"
FIELD_APPROVED = "approved"
FIELD_APPROVED_BY = "approved_by"
FIELD_USER = "user"
FIELD_BRANCH = "branch"
FIELD_DELETED = "deleted"
FIELD_TIMEOUT_SECONDS = "timeout_seconds"

STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
STATUS_RUNNING = "running"
# The statuses `pipeline wait` ends on without success: the skeleton's PIPELINE_TERMINAL_STATUSES less `success`.
NOT_SUCCESS_STATUSES = (STATUS_FAILED, "canceled", "skipped", "manual")
# The status `pipeline wait`'s summary line names when no poll was answered (the skeleton's).
STATUS_UNKNOWN = "unknown"
STATE_MERGED = "merged"
MERGE_STATUS_MERGEABLE = "can_be_merged"

# `pipeline status` and `pipeline log` ask for the newest pipelines first (design.md D6); `pipeline log` asks for one
# pipeline's failed jobs, `scope` sent as an array (rest/verify.md "List all jobs by pipeline"); a list read to its end
# asks for page 2 by page 1's `x-next-page` (design.md D4 `pages`).
NEWEST_FIRST = ("order_by=id", "sort=desc")
FAILED_JOBS = "scope[]=failed"
SECOND_PAGE = "page=2"
CONTENT_TYPE_TEXT = "text/plain; charset=utf-8"

PIPELINE_ID = 1201
OLDER_PIPELINE_ID = 1200
OLDEST_PIPELINE_ID = 1199
JOB_ID = 3001
SECOND_JOB_ID = 3002
JOB_NAME = "unit-tests"
SECOND_JOB_NAME = "lint"
JOB_TRACE = (
    "Running with gitlab-runner 17.5.0\n"
    "$ python scripts/run_tests.py\n"
    "FAILED test/test_parser.py::test_empty_file - AssertionError\n"
)
# A blank line inside a trace is part of it.
SECOND_JOB_TRACE = "$ ruff check .\n\nE501 Line too long (121 > 120)\n"
LABEL_ID = 601
LABEL_COLOR = "#d9534f"
NEW_LABEL = "blocked"
LABEL_DESCRIPTION = "Waiting on another issue."
MR_IID = 21
MR_TITLE = "Fix the parser on an empty file"
SOURCE_BRANCH = "feature/issue-13-parser"
# SOURCE_BRANCH as ONE path segment, `/` written %2F (conventions.md "URL-encoding path parameters", design.md D5).
BRANCH_SEGMENT = "feature%2Fissue-13-parser"
TARGET_BRANCH = "main"
# A refused approval is an error status, here 401 with GitLab's `message` body shape (conventions.md "Body shapes").
UNAUTHORIZED = 401
REFUSED_APPROVAL = {FIELD_MESSAGE: "401 Unauthorized"}

# `pipeline wait` through `main` waits the contract's bounded foreground wait. `pipeline_wait` on the fake clock gets a
# deadline three poll intervals after the start: its polls at 0, 15 and 30 seconds are answered, and its third pause
# brings the clock to the deadline, where the skeleton stops polling (it polls while the clock is BEFORE the deadline).
WAIT_TIMEOUT_SECONDS = 540
DIRECT_TIMEOUT_SECONDS = 45
POLL_INTERVAL_SECONDS = 15
POLLS_BEFORE_DEADLINE = DIRECT_TIMEOUT_SECONDS // POLL_INTERVAL_SECONDS
CLOCK_START_SECONDS = 1000.0
TOKEN_TYPE_PRIVATE = "private"  # a token_type value, not a secret
PIPELINE_COMMANDS_FILE = SCRIPTS_DIR / "gitlab_api" / "commands" / "pipeline.py"
PIPELINE_COMMANDS_MODULE = "gitlab_api.commands.pipeline"
TRANSPORT_MODULE = "gitlab_api.transport"


def project_url(*, path: str) -> str:
    """``path`` under the configured project's ``/projects/:id``."""
    return f"{REST_BASE}/projects/{PROJECT_ID}{path}"


def newest_pipelines_url(*, count: int) -> str:
    """``GET /projects/:id/pipelines`` for the ``count`` newest pipelines (design.md D6 ``pipeline status``)."""
    return with_query(url=project_url(path="/pipelines"), pairs=(*NEWEST_FIRST, f"per_page={count}"))


def pipeline_url() -> str:
    return project_url(path=f"/pipelines/{PIPELINE_ID}")


def merge_request_url(*, suffix: str = "") -> str:
    return project_url(path=f"/merge_requests/{MR_IID}{suffix}")


def web_url(*, kind: str, item_id: int) -> str:
    """The web page of one of the project's pipelines, jobs or merge requests."""
    return f"https://{fixtures.HOST}/group/project/-/{kind}/{item_id}"


def pipeline_record(*, pipeline_id: int = PIPELINE_ID, status: str = STATUS_FAILED) -> Dict[str, Any]:
    """A pipeline as the Pipelines API lists and returns it, with the fields the subcommands read."""
    return {
        FIELD_ID: pipeline_id,
        FIELD_STATUS: status,
        FIELD_REF: TARGET_BRANCH,
        FIELD_WEB_URL: web_url(kind="pipelines", item_id=pipeline_id),
    }


def job_record(*, job_id: int, name: str) -> Dict[str, Any]:
    """A failed job as ``GET /projects/:id/pipelines/:pipeline_id/jobs`` lists it."""
    return {
        FIELD_ID: job_id,
        FIELD_NAME: name,
        FIELD_STAGE: "test",
        FIELD_STATUS: STATUS_FAILED,
        FIELD_WEB_URL: web_url(kind="jobs", item_id=job_id),
    }


def label_record(*, label_id: int, name: str, description: Optional[str] = None) -> Dict[str, Any]:
    """A project label as the Project labels API lists and returns it."""
    return {FIELD_ID: label_id, FIELD_NAME: name, FIELD_COLOR: LABEL_COLOR, FIELD_DESCRIPTION: description}


def merge_request_record(*, state: str = STATE_OPENED) -> Dict[str, Any]:
    """A merge request as the Merge requests API returns it, with the fields its callers read."""
    return {
        FIELD_ID: 7000 + MR_IID,
        FIELD_IID: MR_IID,
        FIELD_TITLE: MR_TITLE,
        FIELD_STATE: state,
        FIELD_SOURCE_BRANCH: SOURCE_BRANCH,
        FIELD_TARGET_BRANCH: TARGET_BRANCH,
        FIELD_MERGE_STATUS: MERGE_STATUS_MERGEABLE,
        FIELD_WEB_URL: web_url(kind="merge_requests", item_id=MR_IID),
    }


def two_pages(*, url: str, first: List[Any], second: List[Any]) -> Tuple[Exchange, Exchange]:
    """A list read to its end by offset paging: the transport's page size, then ``page=2`` named by page 1's
    ``x-next-page``, which page 2 sends empty (design.md D4 ``pages``)."""
    return (
        Exchange(
            method=METHOD_GET,
            url=with_query(url=url, pairs=(PER_PAGE,)),
            headers=((HEADER_NEXT_PAGE, "2"),),
            answer=first,
        ),
        Exchange(
            method=METHOD_GET,
            url=with_query(url=url, pairs=(PER_PAGE, SECOND_PAGE)),
            headers=((HEADER_NEXT_PAGE, ""),),
            answer=second,
        ),
    )


def text_line_at(*, lines: Sequence[str], start: int) -> int:
    """The index of the first line from ``start`` on that is not blank; ``len(lines)`` when there is none."""
    return next((index for index in range(start, len(lines)) if lines[index].strip()), len(lines))


class TextOutput(ABC):
    """Standard output that is text, not JSON: ``check`` asserts what design.md D6 states of it."""

    @abstractmethod
    def check(self, *, out: str) -> None:
        """Assert that ``out``, the whole of standard output, is this output."""


@dataclass(frozen=True)
class JobTracesOutput(TextOutput):
    """``pipeline log`` with failed jobs (design.md D6): per job, in the order the jobs were listed, one header line
    naming the job's ``id`` and ``name``, then the job's trace line for line; blank lines may separate the blocks, and
    nothing else is printed."""

    jobs: Tuple[Tuple[int, str, str], ...]  # (id, name, trace) of each failed job

    def check(self, *, out: str) -> None:
        lines = out.splitlines()
        cursor = 0
        for job_id, name, trace in self.jobs:
            cursor = text_line_at(lines=lines, start=cursor)
            assert cursor < len(lines), f"no header line for job {job_id} ({name}); standard output:\n{out}"
            header = lines[cursor]
            assert str(job_id) in header and name in header, (
                f"job {job_id}'s header line names its id and its name {name!r}: {header!r}; standard output:\n{out}"
            )
            expected = trace.splitlines()
            shown = lines[cursor + 1 : cursor + 1 + len(expected)]
            assert shown == expected, f"job {job_id}'s trace follows its header line verbatim; standard output:\n{out}"
            cursor += 1 + len(expected)
        assert text_line_at(lines=lines, start=cursor) == len(lines), f"nothing follows the last trace:\n{out}"


@dataclass(frozen=True)
class OneLineOutput(TextOutput):
    """``pipeline log`` when no job failed or no pipeline exists (design.md D6): one line of text, not JSON."""

    def check(self, *, out: str) -> None:
        lines = [line for line in out.splitlines() if line.strip()]
        assert len(lines) == 1, f"one line on standard output, got {len(lines)}:\n{out}"
        assert isinstance(printed_value(out=out), str), f"a line of text, not a JSON value:\n{out}"


def pipeline_status_cases() -> List[Any]:
    """``pipeline status``: the newest pipeline; with ``--count 2`` the first two items of the page."""
    newest = pipeline_record(pipeline_id=PIPELINE_ID)
    older = pipeline_record(pipeline_id=OLDER_PIPELINE_ID, status=STATUS_SUCCESS)
    oldest = pipeline_record(pipeline_id=OLDEST_PIPELINE_ID, status=STATUS_SUCCESS)
    return [
        form(
            case_id="pipeline-status",
            argv=("pipeline", "status"),
            exchanges=(Exchange(method=METHOD_GET, url=newest_pipelines_url(count=1), answer=[newest]),),
            printed=[newest],
        ),
        form(
            case_id="pipeline-status-count",
            argv=("pipeline", "status", "--count", "2"),
            # A page holding more than asked for: only the first N items are printed (design.md D6).
            exchanges=(Exchange(method=METHOD_GET, url=newest_pipelines_url(count=2), answer=[newest, older, oldest]),),
            printed=[newest, older],
        ),
    ]


def pipeline_log_cases() -> List[Any]:
    """``pipeline log``: the latest pipeline, as ``pipeline status`` reads it; its failed jobs; each one's trace. One
    line when no job failed (the pipeline still runs) and when no pipeline exists, which reads no jobs."""
    latest = newest_pipelines_url(count=1)
    failed_jobs = with_query(url=f"{pipeline_url()}/jobs", pairs=(FAILED_JOBS,))
    traces = ((JOB_ID, JOB_NAME, JOB_TRACE), (SECOND_JOB_ID, SECOND_JOB_NAME, SECOND_JOB_TRACE))
    trace_exchanges = tuple(
        Exchange(
            method=METHOD_GET,
            url=project_url(path=f"/jobs/{job_id}/trace"),
            headers=((HEADER_CONTENT_TYPE, CONTENT_TYPE_TEXT),),
            answer=trace,
        )
        for job_id, _, trace in traces
    )
    jobs = [job_record(job_id=job_id, name=name) for job_id, name, _ in traces]
    return [
        form(
            case_id="pipeline-log",
            argv=("pipeline", "log"),
            exchanges=(
                Exchange(method=METHOD_GET, url=latest, answer=[pipeline_record(status=STATUS_FAILED)]),
                Exchange(method=METHOD_GET, url=failed_jobs, answer=jobs),
                *trace_exchanges,
            ),
            printed=JobTracesOutput(jobs=traces),
        ),
        form(
            case_id="pipeline-log-none-failed",
            argv=("pipeline", "log"),
            exchanges=(
                Exchange(method=METHOD_GET, url=latest, answer=[pipeline_record(status=STATUS_RUNNING)]),
                Exchange(method=METHOD_GET, url=failed_jobs, answer=[]),
            ),
            printed=OneLineOutput(),
        ),
        form(
            case_id="pipeline-log-no-pipeline",
            argv=("pipeline", "log"),
            exchanges=(Exchange(method=METHOD_GET, url=latest, answer=[]),),
            printed=OneLineOutput(),
        ),
    ]


def label_cases() -> List[Any]:
    """``label list`` (every page) and ``label create`` without and with ``--description``."""
    labels_url = project_url(path="/labels")
    listed = [label_record(label_id=LABEL_ID, name=IN_PROGRESS)]
    more = [label_record(label_id=LABEL_ID + 1, name=OTHER_LABEL)]
    cases = [
        form(
            case_id="label-list",
            argv=("label", "list"),
            exchanges=two_pages(url=labels_url, first=listed, second=more),
            printed=[*listed, *more],
        )
    ]
    creates = [
        ("label-create", (), {}),
        ("label-create-description", ("--description", LABEL_DESCRIPTION), {FIELD_DESCRIPTION: LABEL_DESCRIPTION}),
    ]
    for case_id, flag, extra in creates:
        created = label_record(label_id=LABEL_ID + 2, name=NEW_LABEL, description=extra.get(FIELD_DESCRIPTION))
        cases.append(
            form(
                case_id=case_id,
                argv=("label", "create", "--name", NEW_LABEL, "--color", LABEL_COLOR, *flag),
                exchanges=(
                    Exchange(
                        method=METHOD_POST,
                        url=labels_url,
                        sent={FIELD_NAME: NEW_LABEL, FIELD_COLOR: LABEL_COLOR, **extra},
                        status=CREATED,
                        answer=created,
                    ),
                ),
                printed=created,
            )
        )
    return cases


def mr_cases() -> List[Any]:
    """``mr create``, ``mr get``, ``mr checks`` (every page), ``mr approve`` and a refused one, ``mr merge``."""
    opened = merge_request_record()
    merged = merge_request_record(state=STATE_MERGED)
    approval = {
        FIELD_ID: opened[FIELD_ID],
        FIELD_IID: MR_IID,
        FIELD_APPROVED: True,
        FIELD_APPROVED_BY: [{FIELD_USER: ME}],
    }
    checked = [pipeline_record(pipeline_id=PIPELINE_ID)]
    rechecked = [pipeline_record(pipeline_id=OLDER_PIPELINE_ID, status=STATUS_SUCCESS)]
    created = {
        FIELD_SOURCE_BRANCH: SOURCE_BRANCH,
        FIELD_TARGET_BRANCH: TARGET_BRANCH,
        FIELD_TITLE: MR_TITLE,
        FIELD_REMOVE_SOURCE_BRANCH: True,
    }
    return [
        form(
            case_id="mr-create",
            argv=("mr", "create", "--source", SOURCE_BRANCH, "--target", TARGET_BRANCH, "--title", MR_TITLE),
            exchanges=(
                Exchange(
                    method=METHOD_POST,
                    url=project_url(path="/merge_requests"),
                    sent=created,
                    status=CREATED,
                    answer=opened,
                ),
            ),
            printed=opened,
        ),
        form(
            case_id="mr-get",
            argv=("mr", "get", str(MR_IID)),
            exchanges=(Exchange(method=METHOD_GET, url=merge_request_url(), answer=opened),),
            printed=opened,
        ),
        form(
            case_id="mr-checks",
            argv=("mr", "checks", str(MR_IID)),
            exchanges=two_pages(url=merge_request_url(suffix="/pipelines"), first=checked, second=rechecked),
            printed=[*checked, *rechecked],
        ),
        form(
            case_id="mr-approve",
            argv=("mr", "approve", str(MR_IID)),
            exchanges=(Exchange(method=METHOD_POST, url=merge_request_url(suffix="/approve"), answer=approval),),
            printed=approval,
        ),
        # A refused approval (the own-MR caveat of commands/mr.py) is a GitLabAPIError: exit 1, nothing printed.
        form(
            case_id="mr-approve-refused",
            argv=("mr", "approve", str(MR_IID)),
            exchanges=(
                Exchange(
                    method=METHOD_POST,
                    url=merge_request_url(suffix="/approve"),
                    status=UNAUTHORIZED,
                    answer=REFUSED_APPROVAL,
                ),
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
        ),
        form(
            case_id="mr-merge",
            argv=("mr", "merge", str(MR_IID)),
            exchanges=(
                Exchange(
                    method=METHOD_PUT,
                    url=merge_request_url(suffix="/merge"),
                    sent={FIELD_SHOULD_REMOVE_SOURCE_BRANCH: True},
                    answer=merged,
                ),
            ),
            printed=merged,
        ),
    ]


def branch_cases() -> List[Any]:
    """``delete-branch <branch>``: the branch as ONE encoded segment; a delete answers ``204`` without a body
    (conventions.md "Responses")."""
    return [
        form(
            case_id="delete-branch",
            argv=("delete-branch", SOURCE_BRANCH),
            exchanges=(
                Exchange(
                    method=METHOD_DELETE,
                    url=project_url(path=f"/repository/branches/{BRANCH_SEGMENT}"),
                    status=NO_CONTENT,
                ),
            ),
            printed={FIELD_BRANCH: SOURCE_BRANCH, FIELD_DELETED: True},
        )
    ]


def subcommand_cases() -> List[Any]:
    """One case per argv form and flag of design.md D6."""
    return [
        *issue_list_cases(),
        *issue_create_cases(),
        *issue_claim_cases(),
        *issue_start_cases(),
        *issue_release_cases(),
        *issue_assign_cases(),
        *issue_state_cases(),
        *pipeline_status_cases(),
        *pipeline_log_cases(),
        *label_cases(),
        *mr_cases(),
        *branch_cases(),
    ]


def claim_check_cases() -> List[Any]:
    """``issue claim-check``: 0 claimed by the claim label, the in-progress label or an assignee, 0 not open, 3 open and
    unclaimed, 1 an API error, 2 a usage error (design.md "Correctness Properties", UB-1). The claim label is read after
    the issue in every case the issue's read answers (issue #101 design.md D5, AC-4.1)."""
    held = claim_label_read(description=CLAIM_DESCRIPTION)
    states = [
        ("label", issue_record(labels=(OTHER_LABEL, IN_PROGRESS)), claim_label_absent(), True, EXIT_OK),
        ("assignee", issue_record(labels=(OTHER_LABEL,), assignees=(OTHER_USER,)), claim_label_absent(), True, EXIT_OK),
        ("claim-label", issue_record(labels=(OTHER_LABEL,)), held, True, EXIT_OK),
        ("closed", issue_record(state=STATE_CLOSED), claim_label_absent(), False, EXIT_OK),
        ("closed-claim-label", issue_record(state=STATE_CLOSED), held, True, EXIT_OK),
        ("open-unclaimed", issue_record(labels=(OTHER_LABEL,)), claim_label_absent(), False, EXIT_CLAIM_UNCLAIMED),
    ]
    cases = [
        form(
            case_id=case_id,
            argv=("issue", "claim-check", str(IID)),
            exchanges=(Exchange(method=METHOD_GET, url=issue_url(), answer=issue), label_read),
            printed={FIELD_IID: IID, FIELD_STATE: issue[FIELD_STATE], FIELD_CLAIMED: claimed},
            exit_code=exit_code,
        )
        for case_id, issue, label_read, claimed, exit_code in states
    ]
    # UB-1: the claim label's read answering an error other than 404 exits 1, as every read error does.
    cases.append(
        form(
            case_id="claim-label-read-error",
            argv=("issue", "claim-check", str(IID)),
            exchanges=(
                Exchange(method=METHOD_GET, url=issue_url(), answer=issue_record(labels=(OTHER_LABEL,))),
                Exchange(method=METHOD_GET, url=claim_label_url(), status=SERVER_ERROR, answer=SERVER_ERROR_ANSWER),
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
        )
    )
    cases.append(
        form(
            case_id="not-found",
            argv=("issue", "claim-check", str(IID)),
            exchanges=(
                Exchange(method=METHOD_GET, url=issue_url(), status=404, answer={FIELD_MESSAGE: "404 Issue Not Found"}),
            ),
            printed=None,
            exit_code=EXIT_API_ERROR,
        )
    )
    cases.append(
        form(case_id="no-iid", argv=("issue", "claim-check"), exchanges=(), printed=None, exit_code=EXIT_USAGE)
    )
    return cases


def sent_body(*, request: Any) -> Any:
    """A recorded request's body: decoded JSON under ``Content-Type: application/json``, else its text."""
    if request.body is None:
        return None
    content_type = str(request.header(name=HEADER_CONTENT_TYPE) or "").split(";")[0].strip()
    text = request.body.decode(TEXT_ENCODING, errors="replace")
    return json.loads(text) if content_type == CONTENT_TYPE_JSON else text


def recorded(*, fake: Any) -> List[Tuple[str, str, Any]]:
    """``(method, URL, body)`` of every request the fake host recorded, in order."""
    return [(request.method, request.url, sent_body(request=request)) for request in fake.requests]


def expected_requests(*, exchanges: Sequence[Exchange]) -> List[Tuple[str, str, Any]]:
    return [(exchange.method, exchange.url, exchange.sent) for exchange in exchanges]


def printed_value(*, out: str) -> Any:
    """Standard output as the JSON value it holds; ``None`` when nothing was printed, the text when it is not JSON."""
    if not out.strip():
        return None
    try:
        return json.loads(out)
    except ValueError:
        return out


def script_exchanges(*, fake: Any, exchanges: Sequence[Exchange]) -> None:
    for exchange in exchanges:
        fake.script(
            method=exchange.method,
            url=exchange.url,
            status=exchange.status,
            headers=exchange.headers,
            body=exchange.answer,
        )


def check_form(
    *,
    case: FormCase,
    config: Mapping[str, Any],
    project: Path,
    fake: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: Optional[pytest.LogCaptureFixture] = None,
) -> None:
    """Run ``case`` through ``main`` with ``config`` written by ``fixtures.write_config`` (the gitlab.* settings, the
    machine file's token type and the token file, issue #91); assert as ``run_form`` does."""
    fixtures.write_config(root=project, config=config)
    run_form(case=case, fake=fake, capsys=capsys, caplog=caplog)


def run_form(
    *,
    case: FormCase,
    fake: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: Optional[pytest.LogCaptureFixture] = None,
) -> None:
    """Run ``case`` through ``main`` with whatever settings the working directory holds; assert its exit code, its
    exact requests and its standard output, in that order, then that the logged diagnostics name each of
    ``case.logged``. A ``TextOutput`` checks the text; any other ``printed`` is the JSON value."""
    script_exchanges(fake=fake, exchanges=case.exchanges)
    code = main_exit_code(wrapper=load_wrapper(), argv=case.argv)
    captured = capsys.readouterr()
    assert code == case.exit_code, (
        f"main({list(case.argv)}) exits {case.exit_code}, got {code}; stderr:\n{captured.err}"
    )
    assert recorded(fake=fake) == expected_requests(exchanges=case.exchanges), (
        "the recorded requests: method, URL with its query, JSON body (design.md D6)"
    )
    if isinstance(case.printed, TextOutput):
        case.printed.check(out=captured.out)
    else:
        assert printed_value(out=captured.out) == case.printed, f"standard output:\n{captured.out}"
    if case.logged:
        assert caplog is not None, "a case naming logged texts is checked with caplog"
        for text in case.logged:
            assert text in caplog.text, f"the logged diagnostic names {text!r}:\n{caplog.text}"


@pytest.mark.parametrize("case", subcommand_cases())
def test_a_subcommand_form(
    case: FormCase,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    check_form(
        case=case,
        config=config_with(changes=dict(case.config_changes)),
        project=project,
        fake=fake_gitlab,
        capsys=capsys,
        caplog=caplog,
    )


@pytest.mark.parametrize("case", claim_check_cases())
def test_claim_check_exit_codes(
    case: FormCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    check_form(case=case, config=TEMPLATE_CONFIG, project=project, fake=fake_gitlab, capsys=capsys)


class FakeClock:
    """The ``clock`` and ``sleep`` of a ``Transport``: the clock moves only by the pauses ``sleep`` records, so a wait
    ends at this clock's deadline and no real time passes. ``sleep`` takes ``seconds`` positionally, as
    ``time.sleep`` does."""

    def __init__(self, *, start: float) -> None:
        self.now = start
        self.sleeps: List[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float, /) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def refuse_real_sleep(seconds: float) -> None:
    raise AssertionError(f"time.sleep({seconds!r}): pipeline wait pauses through transport.sleep (design.md D6)")


class WaitCase(NamedTuple):
    """One verdict of ``pipeline wait``: ``via_main`` runs it through ``main``; ``pipeline_wait`` on the fake clock has
    its polls answered with ``polled``, pauses ``sleeps``, prints ``printed`` and returns ``exit_code``."""

    via_main: FormCase
    polled: Tuple[str, ...]
    sleeps: Tuple[float, ...]
    printed: Dict[str, Any]
    exit_code: int


def pipeline_wait_cases() -> List[Any]:
    """The skeleton's verdicts and summary line: 0 on ``success``, 10 on each status that ends without success, 11 at
    the deadline. Through ``main`` with ``--timeout-seconds 0`` no poll is sent and the summary names ``unknown``."""
    cases: List[Any] = []
    endings = [(STATUS_SUCCESS, EXIT_OK), *((status, EXIT_WAIT_NOT_SUCCESS) for status in NOT_SUCCESS_STATUSES)]
    for status, exit_code in endings:
        ended = pipeline_record(status=status)
        summary = {FIELD_ID: PIPELINE_ID, FIELD_STATUS: status, FIELD_WEB_URL: ended[FIELD_WEB_URL]}
        via_main = FormCase(
            argv=("pipeline", "wait", str(PIPELINE_ID), "--timeout-seconds", str(WAIT_TIMEOUT_SECONDS)),
            exchanges=(Exchange(method=METHOD_GET, url=pipeline_url(), answer=ended),),
            printed=summary,
            exit_code=exit_code,
        )
        case = WaitCase(
            via_main=via_main,
            polled=(STATUS_RUNNING, status),
            sleeps=(POLL_INTERVAL_SECONDS,),
            printed=summary,
            exit_code=exit_code,
        )
        cases.append(pytest.param(case, id=f"{status}-exits-{exit_code}"))
    timed_out = WaitCase(
        via_main=FormCase(
            argv=("pipeline", "wait", str(PIPELINE_ID), "--timeout-seconds", "0"),
            exchanges=(),
            printed={FIELD_ID: PIPELINE_ID, FIELD_STATUS: STATUS_UNKNOWN, FIELD_TIMEOUT_SECONDS: 0},
            exit_code=EXIT_WAIT_TIMEOUT,
        ),
        polled=(STATUS_RUNNING,) * POLLS_BEFORE_DEADLINE,
        sleeps=(POLL_INTERVAL_SECONDS,) * POLLS_BEFORE_DEADLINE,
        printed={FIELD_ID: PIPELINE_ID, FIELD_STATUS: STATUS_RUNNING, FIELD_TIMEOUT_SECONDS: DIRECT_TIMEOUT_SECONDS},
        exit_code=EXIT_WAIT_TIMEOUT,
    )
    cases.append(pytest.param(timed_out, id=f"timeout-exits-{EXIT_WAIT_TIMEOUT}"))
    return cases


def pipeline_commands() -> ModuleType:
    """``gitlab_api.commands.pipeline``, imported inside the test, so a module not written yet fails on an assertion."""
    assert PIPELINE_COMMANDS_FILE.is_file(), f"{PIPELINE_COMMANDS_FILE} is missing (design.md D6)"
    return importlib.import_module(name=PIPELINE_COMMANDS_MODULE)


@pytest.mark.parametrize("case", pipeline_wait_cases())
def test_pipeline_wait_exit_codes(
    case: WaitCase,
    project: Path,
    fake_gitlab: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(time, "sleep", refuse_real_sleep)
    check_form(case=case.via_main, config=TEMPLATE_CONFIG, project=project, fake=fake_gitlab, capsys=capsys)
    # The same verdict from pipeline_wait itself, polling through a Transport whose clock moves only when it sleeps.
    pipeline_wait = pipeline_commands().pipeline_wait
    fake_time = FakeClock(start=CLOCK_START_SECONDS)
    transport = importlib.import_module(name=TRANSPORT_MODULE).Transport(
        host=fixtures.HOST,
        token=TOKEN,
        token_type=TOKEN_TYPE_PRIVATE,
        sleep=fake_time.sleep,
        clock=fake_time.clock,
    )
    for status in case.polled:
        fake_gitlab.script(method=METHOD_GET, url=pipeline_url(), body=pipeline_record(status=status))
    sent_before = len(fake_gitlab.requests)
    code = pipeline_wait(
        transport=transport,
        project=str(PROJECT_ID),
        pipeline_id=PIPELINE_ID,
        timeout_seconds=DIRECT_TIMEOUT_SECONDS,
        interval_seconds=POLL_INTERVAL_SECONDS,
    )
    captured = capsys.readouterr()
    assert code == case.exit_code, f"pipeline_wait returns {case.exit_code}, got {code}; stderr:\n{captured.err}"
    assert recorded(fake=fake_gitlab)[sent_before:] == [(METHOD_GET, pipeline_url(), None)] * len(case.polled), (
        "one GET of the pipeline per poll, polled while the transport's clock is before the deadline"
    )
    assert fake_time.sleeps == list(case.sleeps), "a poll that does not end the wait is followed by one transport.sleep"
    assert printed_value(out=captured.out) == case.printed, f"the skeleton's summary line:\n{captured.out}"


class StartRefusal(NamedTuple):
    """An ``issue start`` that must exit 1: the first read, the re-read after the claim (``None``: nothing may be
    written), the texts the logged refusal names (the observed labels, design.md D6), the claim label's re-read after
    the claim (issue #101 design.md D3 step 8) and whether argv gives the claimer's options (a refusal at D3 step 1
    keeps today's argv, D8)."""

    before: Dict[str, Any]
    reread: Optional[Dict[str, Any]]
    observed: Tuple[str, ...]
    label_reread: str = CLAIM_DESCRIPTION
    claimer_options: bool = True


def written(*, fake: Any) -> List[Tuple[str, str, Any]]:
    """``(method, URL, body)`` of every request the fake host recorded that is not a ``GET``, in order."""
    return [request for request in recorded(fake=fake) if request[0] != METHOD_GET]


@pytest.mark.parametrize(
    "refusal",
    [
        pytest.param(
            StartRefusal(before=issue_record(state=STATE_CLOSED), reread=None, observed=(), claimer_options=False),
            id="closed",
        ),
        pytest.param(
            StartRefusal(before=issue_record(assignees=(OTHER_USER,)), reread=None, observed=()),
            id="assigned-to-another-user",
        ),
        pytest.param(
            StartRefusal(
                before=issue_record(labels=(OTHER_LABEL,)),
                reread=issue_record(labels=(OTHER_LABEL,), assignees=(ME,)),
                observed=(OTHER_LABEL,),
            ),
            id="re-read-lacks-the-label",
        ),
        pytest.param(
            StartRefusal(
                before=issue_record(labels=(OTHER_LABEL,)),
                reread=issue_record(labels=(OTHER_LABEL, IN_PROGRESS)),
                observed=(OTHER_LABEL,),
            ),
            id="re-read-lacks-the-assignee",
        ),
        pytest.param(
            StartRefusal(
                before=issue_record(labels=(OTHER_LABEL,)),
                reread=issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,)),
                observed=(OTHER_CLAIM_HOST,),
                label_reread=OTHER_HOST_DESCRIPTION,
            ),
            id="re-read-label-names-another-claimer",
        ),
    ],
)
def test_issue_start_refusals(
    refusal: StartRefusal,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=refusal.before)
    # Served whenever the handler resolves the token's user, reads the claim label or writes; not every refusal does.
    fake_gitlab.script(method=METHOD_GET, url=user_url(), body=ME)
    fake_gitlab.script(method=METHOD_GET, url=claim_label_url(), status=NOT_FOUND, body=LABEL_NOT_FOUND)
    fake_gitlab.script(
        method=METHOD_GET, url=claim_label_url(), body=claim_label_record(description=refusal.label_reread)
    )
    create = claim_label_create()
    comment = claim_record_post()
    claim = claim_put(answer=refusal.reread or refusal.before)
    for write in (create, comment):
        fake_gitlab.script(method=write.method, url=write.url, status=write.status, body=write.answer)
    if refusal.reread is not None:
        fake_gitlab.script(method=METHOD_PUT, url=issue_url(), body=refusal.reread)
        fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=refusal.reread)
    options = CLAIMER_OPTIONS if refusal.claimer_options else ()
    code = main_exit_code(wrapper=load_wrapper(), argv=["issue", "start", str(IID), *options])
    captured = capsys.readouterr()
    assert code == EXIT_API_ERROR, f"a refused or unconfirmed claim exits 1, got {code}; stderr:\n{captured.err}"
    expected = [] if refusal.reread is None else expected_requests(exchanges=(create, comment, claim))
    assert written(fake=fake_gitlab) == expected, (
        "a closed or foreign-assigned issue gets no write; otherwise the claim label's create, the claim record "
        "comment and exactly ONE claim PUT (issue #101 design.md D3)"
    )
    assert captured.out == "", "a refusal is a diagnostic on standard error, never a result on standard output"
    for text in refusal.observed:
        assert text in caplog.text, f"the logged refusal names what was observed ({text!r}):\n{caplog.text}"


# --- The claimer's options and defaults (issue #101, design.md D2, D8; AC-1.5, UB-2, UB-6) ------------------------


def claimer_usage_cases() -> List[Any]:
    """A given ``--host``, ``--run-id`` or ``--claim-host`` outside the claimer pattern or past its cap: argv and the
    option the usage error names."""
    start = ("issue", "start", str(IID))
    release = ("issue", "release", str(IID))
    cases = [
        ("start-host-with-a-space", (*start, OPTION_HOST, "build host", OPTION_RUN_ID, CLAIM_RUN), OPTION_HOST),
        ("start-host-past-the-cap", (*start, OPTION_HOST, HOST_OVER_CAP, OPTION_RUN_ID, CLAIM_RUN), OPTION_HOST),
        ("start-run-id-with-equals", (*start, OPTION_HOST, CLAIM_HOST, OPTION_RUN_ID, "run=1"), OPTION_RUN_ID),
        ("start-run-id-past-the-cap", (*start, OPTION_HOST, CLAIM_HOST, OPTION_RUN_ID, RUN_OVER_CAP), OPTION_RUN_ID),
        (
            "release-host-non-ascii",
            (*release, OPTION_HOST, f"h{E_ACUTE}st", OPTION_RUN_ID, CLAIM_RUN),
            OPTION_HOST,
        ),
        (
            "release-run-id-with-a-line-break",
            (*release, OPTION_HOST, CLAIM_HOST, OPTION_RUN_ID, "run-0001\n"),
            OPTION_RUN_ID,
        ),
        ("release-claim-host-leading-dot", (*release, OPTION_CLAIM_HOST, ".build-host-1"), OPTION_CLAIM_HOST),
        ("release-claim-host-past-the-cap", (*release, OPTION_CLAIM_HOST, HOST_OVER_CAP), OPTION_CLAIM_HOST),
    ]
    return [pytest.param(argv, option, id=case_id) for case_id, argv, option in cases]


@pytest.mark.parametrize(("argv", "option"), claimer_usage_cases())
def test_a_bad_claimer_value_is_a_usage_error(
    argv: Tuple[str, ...], option: str, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """UB-6, AC-1.5: argparse refuses the value through the option's ``type``, exits 2 naming the option, and nothing
    is sent."""
    fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    code = main_exit_code(wrapper=load_wrapper(), argv=argv)
    captured = capsys.readouterr()
    assert code == EXIT_USAGE, f"main({list(argv)}) exits {EXIT_USAGE}, got {code}; stderr:\n{captured.err}"
    assert f"argument {option}:" in captured.err, f"the usage error names {option}:\n{captured.err}"
    assert fake_gitlab.requests == [], "a usage error sends no request"


def fix_host_name(*, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    """``socket.gethostname`` answers ``name`` for the rest of the test (design.md D8)."""

    def fixed() -> str:
        return name

    monkeypatch.setattr(socket, "gethostname", fixed)


def issue_commands() -> ModuleType:
    """``gitlab_api.commands.issue``, imported inside the test, holding ``resolve_claimer`` (design.md D2)."""
    assert ISSUE_COMMANDS_FILE.is_file(), f"{ISSUE_COMMANDS_FILE} is missing"
    commands = importlib.import_module(name=ISSUE_COMMANDS_MODULE)
    assert hasattr(commands, RESOLVE_CLAIMER), (
        f"{ISSUE_COMMANDS_MODULE} defines {RESOLVE_CLAIMER}(*, host, run_id) (issue #101 design.md D2)"
    )
    return commands


def test_resolve_claimer_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """D2: ``host`` defaults to ``socket.gethostname()`` and ``run_id`` to ``unnamed``; given values are kept."""
    fix_host_name(monkeypatch=monkeypatch, name=FIXED_HOST_NAME)
    resolve_claimer = getattr(issue_commands(), RESOLVE_CLAIMER)
    defaulted = resolve_claimer(host=None, run_id=None)
    assert (defaulted.host, defaulted.run_id) == (FIXED_HOST_NAME, DEFAULT_RUN), defaulted
    given = resolve_claimer(host=CLAIM_HOST, run_id=CLAIM_RUN)
    assert (given.host, given.run_id) == (CLAIM_HOST, CLAIM_RUN), given


@pytest.mark.parametrize(
    "host_name",
    [pytest.param("build host", id="outside-the-pattern"), pytest.param(HOST_OVER_CAP, id="past-the-host-cap")],
)
def test_a_defaulted_host_outside_the_grammar_is_refused(
    host_name: str,
    project: Path,
    fake_gitlab: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-1.5, D2: a host name the claimer grammar refuses raises ``GitLabClaimError`` naming ``--host``; a start given
    no ``--host`` exits 1 naming it and writes nothing."""
    fix_host_name(monkeypatch=monkeypatch, name=host_name)
    resolve_claimer = getattr(issue_commands(), RESOLVE_CLAIMER)
    claim_error = importlib.import_module(name=ERRORS_MODULE).GitLabClaimError
    with pytest.raises(claim_error) as refusal:
        resolve_claimer(host=None, run_id=None)
    assert OPTION_HOST in str(refusal.value), f"the refusal names {OPTION_HOST}: {refusal.value}"
    fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=issue_record(labels=(OTHER_LABEL,)))
    fake_gitlab.script(method=METHOD_GET, url=user_url(), body=ME)
    fake_gitlab.script(method=METHOD_GET, url=claim_label_url(), status=NOT_FOUND, body=LABEL_NOT_FOUND)
    # Answers for any other request, so a write the refusal must not send is recorded and named, not raised.
    for _ in range(len(start_exchanges()[0])):
        fake_gitlab.script_next(body={})
    code = main_exit_code(wrapper=load_wrapper(), argv=["issue", "start", str(IID)])
    captured = capsys.readouterr()
    assert code == EXIT_API_ERROR, f"a refused defaulted host exits 1, got {code}; stderr:\n{captured.err}"
    assert written(fake=fake_gitlab) == [], "a refused defaulted host writes nothing (AC-1.5)"
    assert OPTION_HOST in caplog.text, f"the logged refusal names {OPTION_HOST}:\n{caplog.text}"


def default_claimer_cases() -> List[Any]:
    """UB-2: a start and a release given neither option, the host name fixed: the start creates the label with the
    defaulted description and posts the defaulted claim record; the release reads that label, retires it and runs the
    issue step."""
    exchanges, verified = start_exchanges(description=DEFAULT_DESCRIPTION, record=DEFAULT_CLAIM_RECORD)
    mine = issue_record(labels=(OTHER_LABEL, IN_PROGRESS), assignees=(ME,))
    nobody = issue_record(labels=(OTHER_LABEL,), updated_at=UPDATED_AFTER)
    return [
        form(case_id="start", argv=("issue", "start", str(IID)), exchanges=exchanges, printed=verified),
        form(
            case_id="release",
            argv=("issue", "release", str(IID)),
            exchanges=(
                claim_label_read(description=DEFAULT_DESCRIPTION),
                claim_label_retire(),
                *release_issue_step(before=mine, remaining_ids=(UNASSIGN_ID,), released=nobody),
            ),
            printed=nobody,
        ),
    ]


@pytest.mark.parametrize("case", default_claimer_cases())
def test_the_default_claimer_claims_and_releases(
    case: FormCase,
    project: Path,
    fake_gitlab: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fix_host_name(monkeypatch=monkeypatch, name=FIXED_HOST_NAME)
    check_form(case=case, config=TEMPLATE_CONFIG, project=project, fake=fake_gitlab, capsys=capsys)


def test_issue_reopen_of_open_issue(project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]) -> None:
    opened = issue_record(labels=(OTHER_LABEL,))
    case = FormCase(
        argv=("issue", "reopen", str(IID)),
        exchanges=(Exchange(method=METHOD_GET, url=issue_url(), answer=opened),),
        printed=opened,
    )
    check_form(case=case, config=TEMPLATE_CONFIG, project=project, fake=fake_gitlab, capsys=capsys)


def template_config(*, removed: Sequence[str]) -> Dict[str, Any]:
    """The ``gitlab`` object of templates/config/framework.json.template, its `PASTE_` placeholders filled and the
    token added from ``TEMPLATE_FILLED``, the ``removed`` keys left out: the keys write_config takes."""
    template = json.loads(TEMPLATE_FILE.read_text(encoding=TEXT_ENCODING))
    assert NAMESPACE_GITLAB in template, f"{TEMPLATE_FILE.name} has no {NAMESPACE_GITLAB} object (design D8)"
    gitlab = template[NAMESPACE_GITLAB]
    assert FIELD_TOKEN_TYPE not in gitlab, "the template leaves token_type out, so `private` is the default (UB-2)"
    assert FIELD_TOKEN not in gitlab, "the template holds no token: the token lives in credentials/gitlab-pat.txt"
    filled = {
        key: TEMPLATE_FILLED[key] if str(value).startswith(PLACEHOLDER_MARKER) else value
        for key, value in {**gitlab, FIELD_TOKEN: TEMPLATE_FILLED[FIELD_TOKEN]}.items()
        if key not in removed
    }
    assert not any(str(value).startswith(PLACEHOLDER_MARKER) for value in filled.values()), filled
    return filled


@pytest.mark.parametrize(
    "removed",
    [pytest.param((), id="template-keys"), pytest.param((FIELD_IN_PROGRESS_LABEL,), id="in_progress_label-omitted")],
)
def test_template_config_sends_private_token(
    removed: Tuple[str, ...], project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    config = template_config(removed=removed)
    base = f"https://{config[FIELD_HOSTNAME]}/api/v4"
    exchanges, verified = start_exchanges(base=base, project=TEMPLATE_FILLED[FIELD_PROJECT_ID], label=IN_PROGRESS)
    case = FormCase(argv=("issue", "start", str(IID), *CLAIMER_OPTIONS), exchanges=exchanges, printed=verified)
    check_form(case=case, config=config, project=project, fake=fake_gitlab, capsys=capsys)
    for request in fake_gitlab.requests:
        sent_headers = (
            request.header(name=HEADER_PRIVATE_TOKEN),
            request.header(name=HEADER_AUTHORIZATION),
            request.header(name=HEADER_JOB_TOKEN),
        )
        assert sent_headers == (TOKEN, None, None), (
            f"{request.method} {request.url} carries the token as PRIVATE-TOKEN and no other credential header"
        )


@pytest.mark.parametrize(
    ("config", "exit_code"),
    [
        pytest.param(TEMPLATE_CONFIG, EXIT_OK, id="config-token"),
        pytest.param(config_with(removed=(FIELD_TOKEN,)), EXIT_API_ERROR, id="no-config-token"),
    ],
)
def test_environment_token_ignored(
    config: Dict[str, Any],
    exit_code: int,
    project: Path,
    fake_gitlab: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    for name, value in ENVIRONMENT_TOKENS.items():
        monkeypatch.setenv(name=name, value=value)
    shown = issue_record()
    exchanges = (Exchange(method=METHOD_GET, url=issue_url(), answer=shown),) if exit_code == EXIT_OK else ()
    case = FormCase(
        argv=("issue", "show", str(IID)),
        exchanges=exchanges,
        printed=shown if exit_code == EXIT_OK else None,
        exit_code=exit_code,
    )
    check_form(case=case, config=config, project=project, fake=fake_gitlab, capsys=capsys)
    for request in fake_gitlab.requests:
        assert request.header(name=HEADER_PRIVATE_TOKEN) == TOKEN, f"the token comes from {TOKEN_FILE} only"
        sent_text = " ".join(
            [request.url, *request.headers.values(), (request.body or b"").decode(TEXT_ENCODING, errors="replace")]
        )
        for name, value in ENVIRONMENT_TOKENS.items():
            assert value not in sent_text, f"the value of {name} reached {request.method} {request.url}"


def test_script_without_config_exits_1(tmp_path: Path) -> None:
    """Issue #91 § Testing Strategy: with no settings file at all, the child's refusal names ``gitlab.hostname``, the
    first setting ``_load_config`` checks (design D9)."""
    completed = run_child(args=[sys.executable, str(WRAPPER_FILE), "issue", "show", str(IID)], cwd=tmp_path)
    assert completed.returncode == EXIT_API_ERROR, (
        f"no settings exits {EXIT_API_ERROR}, got {completed.returncode}; stderr:\n{completed.stderr}"
    )
    assert KEY_GITLAB_HOSTNAME in completed.stderr, f"the refusal names {KEY_GITLAB_HOSTNAME}:\n{completed.stderr}"
    assert TRACEBACK not in completed.stderr, f"a missing config is a refusal, not a crash:\n{completed.stderr}"


# --- The settings and the token (issue #91 design D3, D7, D9; AC-5.6, AC-6.3, AC-7.3) -----------------------------

TOKEN_TYPE_BEARER = "bearer"  # a token_type value, not a secret
TOKEN_TYPE_JOB = "job"  # a token_type value, not a secret
TOKEN_TYPE_UNKNOWN = "oauth"  # a token_type value none of the three, not a secret
BEARER_PREFIX = "Bearer "
CredentialHeaders = Tuple[Optional[str], Optional[str], Optional[str]]
# What each token type sends in PRIVATE-TOKEN, Authorization and JOB-TOKEN, in that order (issue #13 design.md D4
# "Credentials"): exactly one of them carries the token.
SENT_CREDENTIALS: Dict[str, CredentialHeaders] = {
    TOKEN_TYPE_PRIVATE: (TOKEN, None, None),
    TOKEN_TYPE_BEARER: (None, BEARER_PREFIX + TOKEN, None),
    TOKEN_TYPE_JOB: (None, None, TOKEN),
}


def credentials_sent(*, request: Any) -> CredentialHeaders:
    """The values of the three credential headers ``request`` carried; ``None`` for each it did not carry."""
    return (
        request.header(name=HEADER_PRIVATE_TOKEN),
        request.header(name=HEADER_AUTHORIZATION),
        request.header(name=HEADER_JOB_TOKEN),
    )


def everything_sent(*, request: Any) -> str:
    """Everything ``request`` sent, as text: its URL, its header values and its body."""
    body = (request.body or b"").decode(encoding=TEXT_ENCODING, errors="replace")
    return " ".join([request.url, *request.headers.values(), body])


def issue_show_case() -> FormCase:
    """``issue show 7``: one read of the issue, which is printed."""
    shown = issue_record()
    return FormCase(
        argv=("issue", "show", str(IID)),
        exchanges=(Exchange(method=METHOD_GET, url=issue_url(), answer=shown),),
        printed=shown,
    )


@pytest.mark.parametrize(
    "project_file",
    [pytest.param(True, id="beside-the-project-file"), pytest.param(False, id="in-legacy-mode")],
)
def test_the_token_comes_from_the_token_file(
    project_file: bool, ignored_project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-6.3, AC-6.1 (design D7, D9): the token of credentials/gitlab-pat.txt is the one sent, whether or not
    config/framework.json exists, and the token of a config/gitlab.json beside it, which git ignores, never is."""
    if project_file:
        fixtures.write_config(root=ignored_project, config=TEMPLATE_CONFIG)
    else:
        fixtures.write_token(root=ignored_project, token=TOKEN)
    write_json(path=ignored_project / LEGACY_FILE, content=config_with(changes={FIELD_TOKEN: LEGACY_TOKEN}))
    run_form(case=issue_show_case(), fake=fake_gitlab, capsys=capsys)
    for request in fake_gitlab.requests:
        assert credentials_sent(request=request) == SENT_CREDENTIALS[TOKEN_TYPE_PRIVATE], (
            f"{request.method} {request.url} carries the token of {TOKEN_FILE} as PRIVATE-TOKEN, and no other"
        )
        assert LEGACY_TOKEN not in everything_sent(request=request), (
            f"the token of {LEGACY_FILE} reached {request.method} {request.url}"
        )


@pytest.mark.parametrize(
    "token_type",
    [pytest.param(None, id="template-keys"), pytest.param(TOKEN_TYPE_BEARER, id="with-its-token-type")],
)
def test_a_legacy_gitlab_json_still_serves(
    token_type: Optional[str], ignored_project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-5.6 (design D3, D7): with neither config/framework.json nor a token file, a config/gitlab.json that git
    ignores serves as it does today: its hostname, its project_id and its token, sent as its token_type says."""
    changes: Dict[str, Any] = {} if token_type is None else {FIELD_TOKEN_TYPE: token_type}
    write_json(path=ignored_project / LEGACY_FILE, content=config_with(changes=changes))
    run_form(case=issue_show_case(), fake=fake_gitlab, capsys=capsys)
    expected = SENT_CREDENTIALS[token_type or TOKEN_TYPE_PRIVATE]
    for request in fake_gitlab.requests:
        assert credentials_sent(request=request) == expected, (
            f"{request.method} {request.url} carries the token of {LEGACY_FILE} as its token_type {token_type!r} says"
        )


def test_a_legacy_gitlab_json_with_an_unknown_token_type_exits_1(
    ignored_project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    """Verifier refutation R8, AC-5.6, UB-5 (design D3, D7, D9 `_token_type`): in legacy mode a config/gitlab.json that
    git ignores and whose ``token_type`` is none of ``private``, ``bearer`` and ``job`` is refused as it is today:
    exit 1, no request sent (so its token goes nowhere) and nothing printed, and the log names ``gitlab.token_type``
    and config/gitlab.json, never the token."""
    write_json(path=ignored_project / LEGACY_FILE, content=config_with(changes={FIELD_TOKEN_TYPE: TOKEN_TYPE_UNKNOWN}))
    # Answered, so a request the refusal must not send is recorded and named here, not raised by the fake host.
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=issue_record())
    code = main_exit_code(wrapper=load_wrapper(), argv=["issue", "show", str(IID)])
    captured = capsys.readouterr()
    assert code == EXIT_API_ERROR, (
        f"a legacy token_type {TOKEN_TYPE_UNKNOWN!r} exits {EXIT_API_ERROR}, got {code}; stderr:\n{captured.err}"
    )
    assert [(request.method, request.url) for request in fake_gitlab.requests] == [], (
        f"a refused token_type of {LEGACY_FILE} sends no request, so its token reaches no header"
    )
    assert captured.out == "", f"a refusal prints nothing on standard output:\n{captured.out}"
    logged = caplog.text.replace(BACKSLASH, SLASH)
    for text in (KEY_GITLAB_TOKEN_TYPE, LEGACY_FILE):
        assert text in logged, f"the logged refusal names {text!r}:\n{caplog.text}"
    assert TOKEN not in caplog.text, "the logged refusal never holds the token"


def test_a_settings_error_exits_1(
    project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    """AC-7.3 (design D4, D9): an unknown ``gitlab.speed`` in config/framework.json is a settings error: exit 1,
    nothing sent and nothing printed, and the log names the key and the file, never the token."""
    fixtures.write_config(root=project, config=config_with(changes={UNKNOWN_MEMBER: 1}))
    code = main_exit_code(wrapper=load_wrapper(), argv=["issue", "show", str(IID)])
    captured = capsys.readouterr()
    assert code == EXIT_API_ERROR, f"a settings error exits {EXIT_API_ERROR}, got {code}; stderr:\n{captured.err}"
    assert fake_gitlab.requests == [], "a settings error sends no request"
    assert captured.out == "", f"a refusal prints nothing on standard output:\n{captured.out}"
    logged = caplog.text.replace(BACKSLASH, SLASH)
    for text in (KEY_GITLAB_UNKNOWN, PROJECT_FILE):
        assert text in logged, f"the logged settings error names {text!r}:\n{caplog.text}"
    assert TOKEN not in caplog.text, "the logged settings error never holds the token"


@pytest.mark.parametrize(
    "token_type",
    [
        pytest.param(TOKEN_TYPE_BEARER, id="bearer"),
        pytest.param(TOKEN_TYPE_JOB, id="job"),
        pytest.param(TOKEN_TYPE_PRIVATE, id="private"),
    ],
)
def test_the_machine_file_sets_the_token_type(
    token_type: str, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-7.3 (design D2, D3, D9): ``gitlab.token_type`` in config/framework.local.json, the machine file, says how the
    token of credentials/gitlab-pat.txt is sent: ``bearer`` as ``Authorization: Bearer``, ``job`` as ``JOB-TOKEN``,
    ``private`` as ``PRIVATE-TOKEN``."""
    fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    write_json(path=project / MACHINE_FILE, content={NAMESPACE_GITLAB: {FIELD_TOKEN_TYPE: token_type}})
    run_form(case=issue_show_case(), fake=fake_gitlab, capsys=capsys)
    for request in fake_gitlab.requests:
        assert credentials_sent(request=request) == SENT_CREDENTIALS[token_type], (
            f"{request.method} {request.url} carries the token as {MACHINE_FILE}'s token_type {token_type!r} says"
        )


# AC-4.1 (issue #41): what design.md D7's usage lines give the entry script's docstring for the operation call.
USAGE_CALL_TEXTS = (
    "call plan#retrieve-a-project-issue",
    "--path",
    "--query",
    "-f/--raw-field",
    "-F/--field",
    "--file",
    "variables",
    "JSON array",
    "indented JSON",
    "empty body",
    "bytes unchanged",
    "exit 2",
)


def test_the_usage_names_the_operation_call() -> None:
    """AC-4.1: the entry script's ``__doc__`` names ``call`` with an operation ID, its options, a GraphQL record's
    variables, its print forms and its refusal's exit code (design.md D7)."""
    usage = load_wrapper().__doc__
    assert isinstance(usage, str), f"{WRAPPER_FILE} has no module docstring"
    missing = [text for text in USAGE_CALL_TEXTS if text not in usage]
    assert missing == [], f"the usage of {WRAPPER_FILE} does not name: {missing}"


# AC-9.1 (issue #63): the request forms design.md D11's usage lines give the entry script's docstring, and the
# `--path id=` one line of it holds twice (D2).
USAGE_REQUEST_FORM_TEXTS = (
    "--endpoint",
    "--path format=",
    "--header",
    "override_params[container_expiration_policy_attributes]",
)
USAGE_PATH_ID_GIVEN = "--path id="


def test_the_usage_names_the_request_forms() -> None:
    """Issue #63 AC-9.1 (design.md D11): the entry script's ``__doc__`` holds ``--endpoint``, two ``--path id=`` in
    one line, ``--path format=``, ``--header`` and ``override_params[container_expiration_policy_attributes]``."""
    usage = load_wrapper().__doc__
    assert isinstance(usage, str), f"{WRAPPER_FILE} has no module docstring"
    missing = [text for text in USAGE_REQUEST_FORM_TEXTS if text not in usage]
    assert missing == [], f"the usage of {WRAPPER_FILE} does not name: {missing} (issue #63 AC-9.1)"
    assert any(line.count(USAGE_PATH_ID_GIVEN) >= 2 for line in usage.splitlines()), (
        f"no line of the usage of {WRAPPER_FILE} holds {USAGE_PATH_ID_GIVEN!r} twice: the two values of a path "
        "holding id twice (issue #63 AC-9.1, design.md D2)"
    )


# --- The file options of `issue create` and `issue comment` (issue #187, design.md D1, D3) -------------------------
# Every option string, file name, text and argparse phrase is this file's literal, never read from the product.
OPTION_TITLE = "--title"
OPTION_TITLE_FILE = "--title-file"
OPTION_DESCRIPTION = "--description"
OPTION_DESCRIPTION_FILE = "--description-file"
OPTION_BODY = "--body"
OPTION_BODY_FILE = "--body-file"
# The text of a file (design.md D1): a leading byte-order mark and one final line end are not part of it; every `"`,
# `'`, backtick, `$`, backslash and inner line end is. The mark is built from its code point, so this file stays ASCII.
BYTE_ORDER_MARK = chr(0xFEFF)
CR_LF = "\r\n"
LF = "\n"
QUOTED_TITLE = 'Fix the "empty file" parser: it\'s `$HOME`\\cache'
QUOTED_DESCRIPTION = 'Run `parse "$FILE"`;\r\nit\'s C:\\data\\ that fails.\nNo error is expected.'
QUOTED_NOTE = 'Claimed: `git log` says "it\'s $REF" at C:\\repo\\.'
QUOTED_NOTE_MARKED = QUOTED_NOTE + COMMENT_MARKER_SEPARATOR + COMMENT_MARKER
# The files a case writes in the project, the working directory, each named by a path relative to it (AC-2.6).
TITLE_FILE = "title.txt"
DESCRIPTION_FILE = "description.txt"
NOTE_FILE = "note.txt"
ABSENT_FILE = "absent.txt"  # never written
NOT_UTF8_FILE = "latin.txt"
# 0xE9 opens a three-byte sequence that the space cannot continue; 0xFF and 0xFE open none.
NOT_UTF8_BYTES = b"caf\xe9 \xff\xfe"
# argparse's own words (docs.python.org/3.9/library/argparse.html, "Mutual exclusion" and "type"): today's
# `unrecognized arguments` and `the following arguments are required`, also exit 2, hold none of them.
NOT_ALLOWED_WITH = "argument {second}: not allowed with argument {first}"
ONE_OF_REQUIRED = re.compile(pattern=r"one of the arguments (?P<options>.+?) is required")
FILE_REFUSAL = "argument {option}:"


def file_bytes(*, text: str, mark: str = "", end: str = "") -> bytes:
    """``text`` as a file holds it: ``mark`` before it and ``end`` after it, UTF-8 encoded."""
    return (mark + text + end).encode(encoding=TEXT_ENCODING)


# The title file ends in CR LF, the description file in LF, both after a byte-order mark; the note file has neither.
PROJECT_TEXT_FILES = (
    (TITLE_FILE, file_bytes(text=QUOTED_TITLE, mark=BYTE_ORDER_MARK, end=CR_LF)),
    (DESCRIPTION_FILE, file_bytes(text=QUOTED_DESCRIPTION, mark=BYTE_ORDER_MARK, end=LF)),
    (NOTE_FILE, file_bytes(text=QUOTED_NOTE)),
    (NOT_UTF8_FILE, NOT_UTF8_BYTES),
)


def write_text_files(*, project: Path) -> None:
    """Every file of ``PROJECT_TEXT_FILES`` in ``project``, written as bytes so no line end is translated."""
    for name, data in PROJECT_TEXT_FILES:
        (project / name).write_bytes(data=data)


def text_pair_cases() -> List[Any]:
    """``issue create`` and ``issue comment`` with each text inline and in its file: both forms of one verb send the
    one request, the text exactly as written (AC-2.1, UB-1)."""
    created = issue_record()
    note = {FIELD_ID: NOTE_ID, FIELD_BODY: QUOTED_NOTE_MARKED, FIELD_NOTEABLE_IID: IID}
    create = Exchange(
        method=METHOD_POST,
        url=issues_url(),
        sent={FIELD_TITLE: QUOTED_TITLE, FIELD_DESCRIPTION: QUOTED_DESCRIPTION},
        answer=created,
    )
    comment = Exchange(method=METHOD_POST, url=notes_url(), sent={FIELD_BODY: QUOTED_NOTE_MARKED}, answer=note)
    forms = [
        (
            "issue-create-title-and-description-inline",
            ("issue", "create", OPTION_TITLE, QUOTED_TITLE, OPTION_DESCRIPTION, QUOTED_DESCRIPTION),
            create,
            created,
        ),
        (
            "issue-create-title-file-and-description-file",
            ("issue", "create", OPTION_TITLE_FILE, TITLE_FILE, OPTION_DESCRIPTION_FILE, DESCRIPTION_FILE),
            create,
            created,
        ),
        ("issue-comment-body-inline", ("issue", "comment", str(IID), OPTION_BODY, QUOTED_NOTE), comment, note),
        ("issue-comment-body-file", ("issue", "comment", str(IID), OPTION_BODY_FILE, NOTE_FILE), comment, note),
    ]
    return [
        form(case_id=case_id, argv=argv, exchanges=(exchange,), printed=answer)
        for case_id, argv, exchange, answer in forms
    ]


@pytest.mark.parametrize("case", text_pair_cases())
def test_a_text_file_sends_what_its_inline_option_sends(
    case: FormCase, project: Path, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-2.1, UB-1 (design.md D1, D3): ``--title-file``, ``--description-file`` and ``--body-file`` send the text of
    the file, its byte-order mark and final line end left out, where ``--title``, ``--description`` and ``--body``
    send the value given; the request, the output and the exit code of the two forms are one."""
    write_text_files(project=project)
    check_form(case=case, config=TEMPLATE_CONFIG, project=project, fake=fake_gitlab, capsys=capsys)


def refused_usage(*, argv: Sequence[str], project: Path, fake: Any, capsys: pytest.CaptureFixture[str]) -> str:
    """Run ``argv`` through ``main`` in ``project``, its settings and text files written; assert exit 2 and no request
    sent, and return standard error."""
    fixtures.write_config(root=project, config=TEMPLATE_CONFIG)
    write_text_files(project=project)
    code = main_exit_code(wrapper=load_wrapper(), argv=argv)
    captured = capsys.readouterr()
    assert code == EXIT_USAGE, f"main({list(argv)}) exits {EXIT_USAGE}, got {code}; stderr:\n{captured.err}"
    assert fake.requests == [], "a usage error sends no request"
    return captured.err


def both_given_cases() -> List[Any]:
    """Each pair's inline option, then its file option naming a readable file, so the refusal is the pair's."""
    create = ("issue", "create")
    comment = ("issue", "comment", str(IID))
    cases = [
        (
            "issue-create-title",
            (*create, OPTION_TITLE, QUOTED_TITLE, OPTION_TITLE_FILE, TITLE_FILE),
            OPTION_TITLE,
            OPTION_TITLE_FILE,
        ),
        (
            "issue-create-description",
            (
                *create,
                OPTION_TITLE,
                QUOTED_TITLE,
                OPTION_DESCRIPTION,
                QUOTED_DESCRIPTION,
                OPTION_DESCRIPTION_FILE,
                DESCRIPTION_FILE,
            ),
            OPTION_DESCRIPTION,
            OPTION_DESCRIPTION_FILE,
        ),
        (
            "issue-comment-body",
            (*comment, OPTION_BODY, QUOTED_NOTE, OPTION_BODY_FILE, NOTE_FILE),
            OPTION_BODY,
            OPTION_BODY_FILE,
        ),
    ]
    return [pytest.param(argv, first, second, id=case_id) for case_id, argv, first, second in cases]


@pytest.mark.parametrize(("argv", "first", "second"), both_given_cases())
def test_an_inline_option_with_its_file_option_is_a_usage_error(
    argv: Tuple[str, ...],
    first: str,
    second: str,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-2.4 (design.md D1): argparse refuses the second option of a pair given with the first, naming both; exit 2,
    nothing sent."""
    err = refused_usage(argv=argv, project=project, fake=fake_gitlab, capsys=capsys)
    expected = NOT_ALLOWED_WITH.format(second=second, first=first)
    assert expected in err, f"argparse refuses the pair with {expected!r}:\n{err}"


def unreadable_file_cases() -> List[Any]:
    """Each file option naming a path no file is at, and a file whose bytes are not UTF-8; the title file alone is the
    title of ``issue create``."""
    options = [
        ("title-file", ("issue", "create"), OPTION_TITLE_FILE),
        ("description-file", ("issue", "create", OPTION_TITLE, QUOTED_TITLE), OPTION_DESCRIPTION_FILE),
        ("body-file", ("issue", "comment", str(IID)), OPTION_BODY_FILE),
    ]
    files = [("missing", ABSENT_FILE), ("not-utf8", NOT_UTF8_FILE)]
    return [
        pytest.param((*verb, option, path), option, path, id=f"{case_id}-{kind}")
        for case_id, verb, option in options
        for kind, path in files
    ]


@pytest.mark.parametrize(("argv", "option", "path"), unreadable_file_cases())
def test_an_unreadable_text_file_is_a_usage_error_naming_the_option_and_the_path(
    argv: Tuple[str, ...],
    option: str,
    path: str,
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-3.1, AC-3.2 (design.md D1): argparse refuses the file through the option's ``type``, exits 2 with standard
    error naming the option and the path, and nothing is sent."""
    err = refused_usage(argv=argv, project=project, fake=fake_gitlab, capsys=capsys)
    assert FILE_REFUSAL.format(option=option) in err, f"the usage error names {option}:\n{err}"
    assert path in err, f"the usage error names the path {path!r}:\n{err}"


@pytest.mark.parametrize(
    ("argv", "options"),
    [
        pytest.param(
            ("issue", "create", OPTION_DESCRIPTION, QUOTED_DESCRIPTION),
            (OPTION_TITLE, OPTION_TITLE_FILE),
            id="issue-create-no-title",
        ),
        pytest.param(("issue", "comment", str(IID)), (OPTION_BODY, OPTION_BODY_FILE), id="issue-comment-no-body"),
    ],
)
def test_a_required_pair_given_neither_is_a_usage_error_naming_both(
    argv: Tuple[str, ...],
    options: Tuple[str, ...],
    project: Path,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """AC-2.5 (design.md D1, D3): the title of ``issue create`` and the body of ``issue comment`` are required as
    exactly one of the inline option and its file option; given neither, argparse exits 2 naming both, nothing sent."""
    err = refused_usage(argv=argv, project=project, fake=fake_gitlab, capsys=capsys)
    match = ONE_OF_REQUIRED.search(string=err)
    assert match is not None, f"the usage error is argparse's 'one of the arguments ... is required':\n{err}"
    assert sorted(match.group("options").split()) == sorted(options), f"the usage error names {list(options)}:\n{err}"


# --- Issue #182: the framework root (AC-2.1, AC-3.1, AC-4.2; design D1, D3, D7, D8) ----------------------------------

# The root record in a checkout's git directory, which no `commondir` file points elsewhere, so it is the git common
# directory (design D1); its one member; and the directories each row builds under `tmp_path`.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
GIT_DIR_NAME = ".git"
TARGET_NAME = "target"
FRAMEWORK_ROOT_NAME = "framework-root"
MISSING_ROOT_NAME = "missing-root"
# The settings accessor the entry script imports, and the resolver every listed script calls once (design D3).
ACCESSOR_ATTRIBUTE = "framework_settings"
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the settings accessor has no framework_roots (issue #182, design D3)"
# The project the target's own settings name; the framework root's are TEMPLATE_CONFIG's, PROJECT_ID.
TARGET_PROJECT_ID = 2
ISSUE_SHOW_ARGV = ("issue", "show", str(IID))


def write_root_record(*, target: Path, value: str) -> Path:
    """The root record of issue #182's design D1 in ``target``'s ``.git``, holding ``value`` in the ``json.dumps``
    form of that design's D1, as its D2 has the tests write it: the record's path."""
    record = target / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_bytes(data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=TEXT_ENCODING))
    return record


def enter_configured_target(
    *, base: Path, root_config: Mapping[str, Any], target_config: Mapping[str, Any], monkeypatch: pytest.MonkeyPatch
) -> Tuple[Path, Path]:
    """``base/framework-root`` holding the files ``fixtures.write_config`` writes for ``root_config``; ``base/target``
    holding those of ``target_config`` and a root record naming the framework root, made the working directory: the
    framework root and the record."""
    framework = base / FRAMEWORK_ROOT_NAME
    fixtures.write_config(root=framework, config=root_config)
    target = base / TARGET_NAME
    fixtures.write_config(root=target, config=target_config)
    record = write_root_record(target=target, value=framework.as_posix())
    monkeypatch.chdir(target)
    return framework, record


def count_framework_roots(*, wrapper: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]) -> None:
    """Wrap the ``framework_roots`` of the settings accessor ``wrapper`` imports in a counting stand-in for the rest of
    the test: each call's keyword arguments are appended to ``calls`` and the real function answers (issue #182,
    AC-4.2). The accessor is asserted to have it first, so an accessor without the resolver fails on that assertion
    and is never patched."""
    accessor = getattr(wrapper, ACCESSOR_ATTRIBUTE, None)
    assert isinstance(accessor, ModuleType), f"{WRAPPER_FILE} imports no {ACCESSOR_ATTRIBUTE}"
    assert hasattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=ATTRIBUTE_FRAMEWORK_ROOTS, value=counting_framework_roots)


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name ``path``: as given and resolved, each in the platform's and the ``/``
    form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def names_path(*, text: str, path: Path) -> bool:
    """Whether ``text`` names ``path`` in one of its ``path_texts``."""
    return any(form in text for form in path_texts(path=path))


def test_a_configured_target_reads_the_settings_under_the_framework_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.1 (design D7): from a target whose root record names a usable framework root, ``issue show 7``
    takes ``gitlab.project_id`` from the root's ``config/framework.json``: its one request names the root's project,
    not the target's, and it exits 0 printing the issue."""
    enter_configured_target(
        base=tmp_path,
        root_config=TEMPLATE_CONFIG,
        target_config=config_with(changes={FIELD_PROJECT_ID: TARGET_PROJECT_ID}),
        monkeypatch=monkeypatch,
    )
    shown = issue_record()
    for project_id in (PROJECT_ID, TARGET_PROJECT_ID):
        # Both answered, so a run that reads the target's settings is recorded here, not raised by the fake host.
        fake_gitlab.script(method=METHOD_GET, url=issue_url(project=project_id), body=shown)

    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=ISSUE_SHOW_ARGV)

    captured = capsys.readouterr()
    sent = [(request.method, request.url) for request in fake_gitlab.requests]
    assert sent == [(METHOD_GET, issue_url(project=PROJECT_ID))], (
        f"the requests sent: {sent}; the target's settings name the project {TARGET_PROJECT_ID}, the framework root's "
        f"the project {PROJECT_ID}"
    )
    assert code == EXIT_OK, f"exit {code}; log:\n{caplog.text}"
    assert printed_value(out=captured.out) == shown, f"standard output:\n{captured.out}"


def test_a_configured_target_sends_the_token_under_the_framework_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-2.1 (design D7): the token is the framework root's ``credentials/gitlab-pat.txt``: from a
    configured target holding the same settings and no token file, ``issue show 7`` exits 0 and its one request carries
    the root's token as ``PRIVATE-TOKEN``."""
    enter_configured_target(
        base=tmp_path,
        root_config=TEMPLATE_CONFIG,
        target_config=config_with(removed=(FIELD_TOKEN,)),
        monkeypatch=monkeypatch,
    )
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=issue_record())

    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=ISSUE_SHOW_ARGV)

    capsys.readouterr()
    assert code == EXIT_OK, (
        f"exit {code}: the target's {TOKEN_FILE} was read, not the framework root's; log:\n{caplog.text}"
    )
    sent = [credentials_sent(request=request) for request in fake_gitlab.requests]
    assert sent == [SENT_CREDENTIALS[TOKEN_TYPE_PRIVATE]], f"the credential headers sent: {sent}"


def test_a_target_whose_framework_root_is_missing_exits_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_gitlab: Any,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Issue #182 AC-3.1 (design D3, D7): a root record naming a missing directory makes ``issue show 7`` exit 1, send
    nothing and print nothing, and the logged refusal names the record and that directory."""
    caplog.set_level(level=logging.DEBUG)
    target = tmp_path / TARGET_NAME
    missing = tmp_path / MISSING_ROOT_NAME
    fixtures.write_config(root=target, config=TEMPLATE_CONFIG)
    record = write_root_record(target=target, value=missing.as_posix())
    monkeypatch.chdir(target)
    # Answered, so a request the refusal must not send is recorded and named here, not raised by the fake host.
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=issue_record())

    code = fixtures.run_main(wrapper=fixtures.load_wrapper(module_name=WRAPPER_MODULE), argv=ISSUE_SHOW_ARGV)

    captured = capsys.readouterr()
    sent = [(request.method, request.url) for request in fake_gitlab.requests]
    assert code == EXIT_API_ERROR, f"exit {code}: the root record was not read; requests {sent}"
    assert sent == [], f"a target whose framework root is missing sent requests: {sent}"
    assert captured.out == "", f"a refusal prints nothing on standard output:\n{captured.out}"
    assert names_path(text=caplog.text, path=record), f"the refusal does not name the record {record}:\n{caplog.text}"
    assert names_path(text=caplog.text, path=missing), f"the refusal does not name {missing}:\n{caplog.text}"
    assert not missing.exists(), f"the refusal created {missing}"


def test_main_resolves_the_framework_root_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_gitlab: Any, capsys: pytest.CaptureFixture[str]
) -> None:
    """Issue #182 AC-4.2 (design D3): from a configured target, ``main`` calls the settings accessor's
    ``framework_roots`` once, and the run exits 0."""
    enter_configured_target(
        base=tmp_path,
        root_config=TEMPLATE_CONFIG,
        target_config=config_with(removed=(FIELD_TOKEN,)),
        monkeypatch=monkeypatch,
    )
    fake_gitlab.script(method=METHOD_GET, url=issue_url(), body=issue_record())
    wrapper = fixtures.load_wrapper(module_name=WRAPPER_MODULE)
    roots_calls: List[Dict[str, Any]] = []
    count_framework_roots(wrapper=wrapper, monkeypatch=monkeypatch, calls=roots_calls)

    code = fixtures.run_main(wrapper=wrapper, argv=ISSUE_SHOW_ARGV)

    assert len(roots_calls) == 1, f"main called framework_roots {len(roots_calls)} times: {roots_calls}"
    assert code == EXIT_OK, f"exit {code}; stderr:\n{capsys.readouterr().err}"
