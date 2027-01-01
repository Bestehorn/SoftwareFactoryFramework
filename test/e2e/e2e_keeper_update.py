"""E2E: one ``fleet.py tick`` of the keeper runs the framework update check in an installed clone and, on available,
files the update issue on the clone's forge, with no model session (issue #167, ``change.md`` E2E; AC-1, AC-2, AC-4,
AC-5).

The clone is the ``installed_clone`` fixture's: its own ephemeral ``sff-test-*`` repository, cloned into the scenario's
workspace with the hook runtime installed, and deleted with the workspace however the test ends. The scenario calls
neither ``provision`` nor ``installed_clone`` and names no secret file (``test/test_e2e_layout.py``).

The setup:

1. The keeper is installed in the clone as ``e2e_keeper.py`` installs it (its ``_install_keeper``: every tracked file
   of its ``KEEPER_SOURCES``, ``src/payload/<path>`` written to ``<clone>/<path>``), the stage
   ``fleet_keeper/stages/framework_update.py`` with it, and the two update steps beside it by the same rule:
   ``src/payload/scripts/framework_update_check.py`` and ``src/payload/scripts/framework_update_issue.py``, tracked
   files only.
2. The clone's local git configuration gains the two helper entries of the forge suite's
   ``credential_helper_arguments``, in order, each with ``git config --add``, as
   ``test/forge/forge_framework_update.py`` authenticates its machines, so the git the steps run authenticates with
   the clone's token.
3. The framework source, ``update.source_url``: a local bare repository under the workspace holding the annotated
   release tag ``NEWEST_TAG``, pushed there from a work repository beside it, its listing asserted to hold the tag.
4. One commit in the clone, pushed to the default branch: ``.claude/FRAMEWORK_COMMIT`` naming ``INSTALLED_TAG`` and
   ``config/framework.json`` with ``delivery.host`` ``github``, ``delivery.trunk`` the default branch, ``update.mode``
   ``auto``, ``update.minimum_release_age_days`` 0 and ``update.source_url`` the source, so trunk and clone hold it.

The steps, each run of ``<clone>/scripts/fleet.py --host-root <workspace>/host-root <verb>`` under this interpreter
with the test marker ``-X sff_test_marker`` (``e2e_keeper.py`` ``_fleet_argv``) in the clone, bounded:

1. With ``update.mode`` ``off`` in the clone's working tree, ``tick`` exits 0; ``status --json`` exits 0 and its
   snapshot's one project, the clone's resolved directory, holds ``update_check`` ``{step: check, exit_status: 13,
   line: "off: update.mode is off; nothing checked", at: <last_tick.started_at>}``; no open issue of the repository
   carries ``framework-update``.
2. With ``update.mode`` ``auto`` again (the committed bytes), ``tick`` exits 0; ``status --json`` shows the clone's
   ``update_check`` as ``step`` ``file``, ``exit_status`` 0, a ``line`` ``in-progress NEWEST_TAG: issue #<N> (<how>)``
   and ``at`` the last tick's ``started_at``. The open issues labelled ``framework-update`` are then exactly one, titled
   ``Framework update to NEWEST_TAG``, numbered N, listed again every ``LIST_PAUSE_SECONDS`` until
   ``LIST_DEADLINE_SECONDS`` after the first list (github.com's list leaves a just-created issue out for a while, as
   that module records). Plain ``status`` exits 0 and writes, right after the clone's ``project`` line, an ``update``
   line naming the clone's directory, that line, ``file``, 0 and the tick's ``started_at``.

Every problem is collected and the test ends with one ``assert not problems``, whose message carries every run. A
setup step that fails fails the test there, on its own assertion. Every wait is bounded: each command by a timeout,
the re-list by a deadline. Nothing is pushed but the setup commit, which holds nothing under ``.github/workflows/``, so
no workflow runs.

``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module; the default configuration never does
(``test/test_e2e_layout.py``). CI's ``e2e`` job (``.github/workflows/ci.yml``) runs it. ``e2e_keeper.py`` installs
tracked files only, so a local run needs the stage module tracked.

Run: ``python scripts/run_checks.py --group e2e``.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(name=__name__)

ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTE_FILE = "__file__"
#: The keeper's own scenario, whose install and command helpers this one reuses, loaded by path under the name pytest
#: imports it by (``test/e2e`` is the rootdir and holds no ``__init__.py``).
KEEPER_SCENARIO_PATH = Path(__file__).resolve().parent / "e2e_keeper.py"
KEEPER_SCENARIO_MODULE = "e2e_keeper"

# --- Setup 1: the update steps beside the keeper (``framework_installer/layout.json``: ``src/payload/<path>``) -------
GIT = "git"
GIT_LS_FILES_ARGUMENTS = ("ls-files", "-z", "--")
NUL = "\0"
INSTALL_SOURCE_ROOT = Path("src") / "payload"
UPDATE_SOURCES = (
    "src/payload/scripts/framework_update_check.py",
    "src/payload/scripts/framework_update_issue.py",
)

# --- Setup 2 and 3: git (git-scm.com/docs: git-config, git-init, git-commit, git-tag, git-push, git-ls-remote) ------
GIT_EXIT_OK = 0
GIT_CONFIG = "config"
GIT_CONFIG_ADD_OPTION = "--add"
CONFIG_OPTION = "-c"
#: ``credential_helper_arguments`` gives two ``-c <key>=<value>`` options: the reset, then the github.com helper.
HELPER_OPTION_COUNT = 4
GIT_INIT = "init"
GIT_BARE_OPTION = "--bare"
GIT_COMMIT = "commit"
GIT_ALLOW_EMPTY_OPTION = "--allow-empty"
GIT_MESSAGE_OPTION = "-m"
GIT_TAG = "tag"
GIT_ANNOTATE_OPTION = "-a"
#: No signing for the source's annotated tag, as the support module's commit identity turns commit signing off.
TAG_UNSIGNED = "tag.gpgSign=false"
GIT_PUSH = "push"
GIT_TAGS_OPTION = "--tags"
GIT_LS_REMOTE = "ls-remote"
GIT_ADD = "add"
GIT_PATHSPEC_SEPARATOR = "--"
TAGS_PREFIX = "refs/tags/"
SOURCE_DIRECTORY = "framework-update-source.git"
SOURCE_WORK_DIRECTORY = "framework-update-source-work"
SOURCE_COMMIT_MESSAGE = "The framework whose release the keeper's update stage follows"
INSTALLED_TAG = "v2026.01.05"
NEWEST_TAG = "v2026.01.07"
NEWEST_MESSAGE = "Release v2026.01.07: the release the keeper's update stage files."

# --- Setup 4: the marker and the project settings (framework_settings.py ``PROJECT_FILE``) --------------------------
MARKER_FILE = Path(".claude") / "FRAMEWORK_COMMIT"
MARKER_LINE = "{sha} {date} {tag}\n"
MARKER_SHA = "5" * 40
MARKER_DATE = "2026-01-05"
PROJECT_FILE = Path("config") / "framework.json"
NAMESPACE_DELIVERY = "delivery"
NAMESPACE_UPDATE = "update"
MEMBER_HOST = "host"
MEMBER_TRUNK = "trunk"
MEMBER_MODE = "mode"
MEMBER_MINIMUM_RELEASE_AGE_DAYS = "minimum_release_age_days"
MEMBER_SOURCE_URL = "source_url"
HOST_GITHUB = "github"
MODE_AUTO = "auto"
MODE_OFF = "off"
NO_MINIMUM_RELEASE_AGE = 0
JSON_INDENT = 2
SETUP_COMMIT_MESSAGE = "Set the framework marker and the update settings of the keeper's update scenario"

# --- The steps: ``fleet.py`` verbs (design D14 of #107) and their bounds ---------------------------------------------
TICK_ARGUMENTS = ("tick",)
STATUS_JSON_ARGUMENTS = ("status", "--json")
STATUS_ARGUMENTS = ("status",)
#: ``tick``: the tick deadline ``hooklib.FLEET_TICK_DEADLINE_SECONDS`` (300 s) and two minutes of start and stop.
TICK_TIMEOUT_SECONDS = 420
#: ``status`` reads three files and starts no process (design D14 of #107).
STATUS_TIMEOUT_SECONDS = 60
HOST_ROOT_DIRECTORY = "host-root"
EXIT_OK = 0

# --- What the steps show (``change.md`` AC-5; framework_update_check.py, framework_update_issue.py) ------------------
KEY_STATUS = "status"
FIELD_PROJECTS = "projects"
FIELD_DIRECTORY = "directory"
FIELD_LAST_TICK = "last_tick"
FIELD_STARTED_AT = "started_at"
FIELD_UPDATE_CHECK = "update_check"
FIELD_STEP = "step"
FIELD_EXIT_STATUS = "exit_status"
FIELD_LINE = "line"
FIELD_AT = "at"
OUTCOME_MEMBERS = (FIELD_STEP, FIELD_EXIT_STATUS, FIELD_LINE, FIELD_AT)
STEP_CHECK = "check"
STEP_FILE = "file"
EXIT_OFF = 13
EXIT_FILED = 0
LINE_OFF = "off: update.mode is off; nothing checked"
#: ``file``'s line: ``in-progress <tag>: issue #<N> (created|reconciled|found)``.
LINE_IN_PROGRESS = re.compile(
    pattern=r"^in-progress "
    + re.escape(pattern=NEWEST_TAG)
    + r": issue #(?P<number>[0-9]+) \((created|reconciled|found)\)$"
)
GROUP_NUMBER = "number"
LINE_PROJECT = "project"
LINE_UPDATE = "update"
PLAIN_SEPARATOR = ": "
NAME_SPACING = r"[\s_-]+"
TOKEN_SEPARATORS = r"[\s,;:=()\[\]{}'\"]+"
SPACE = " "

# --- The forge, through the product wrapper in the clone (``issue list``; docs.github.com "List repository issues") --
LABEL_UPDATE = "framework-update"
TITLE = "Framework update to " + NEWEST_TAG
GROUP_ISSUE = "issue"
VERB_LIST = "list"
OPTION_STATE = "--state"
OPTION_LABELS = "--labels"
STATE_OPEN = "open"
FIELD_NUMBER = "number"
FIELD_TITLE = "title"
FIELD_LABELS = "labels"
FIELD_NAME = "name"
WRAPPER_EXIT_OK = 0
#: github.com's list of a label left just-created issues out for a while (``forge_framework_update.py`` DL-024): listed
#: again this long apart, until this long after the first list.
LIST_PAUSE_SECONDS = 5.0
LIST_DEADLINE_SECONDS = 180.0

# --- Text and the failure message -----------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
PROBLEM_BULLET = "- "
ARGUMENT_SEPARATOR = " "


@dataclass(frozen=True)
class NamedRun:
    """One bounded run of a ``fleet.py`` verb, as the failure message shows it: what it was, and its ``CommandRun``."""

    label: str
    run: Any


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _keeper_scenario() -> ModuleType:
    """``e2e_keeper.py``: the module ``sys.modules`` holds under ``e2e_keeper`` while its ``__file__`` resolves to that
    file (pytest imported it there), else the file loaded by path under that key, registered before it runs and taken
    off again when it raises."""
    loaded = sys.modules.get(KEEPER_SCENARIO_MODULE)
    if loaded is not None and _is_loaded_from(module=loaded, path=KEEPER_SCENARIO_PATH):
        return loaded
    spec = importlib.util.spec_from_file_location(name=KEEPER_SCENARIO_MODULE, location=KEEPER_SCENARIO_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"The keeper's scenario {KEEPER_SCENARIO_PATH} cannot be loaded",
            name=KEEPER_SCENARIO_MODULE,
            path=str(KEEPER_SCENARIO_PATH),
        )
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[KEEPER_SCENARIO_MODULE] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(KEEPER_SCENARIO_MODULE, None)
        raise
    return module


def _command(*, arguments: Sequence[str]) -> str:
    """``arguments`` as one line, for a message."""
    return ARGUMENT_SEPARATOR.join(arguments)


def _printed(*, invocation: Any) -> str:
    """What an ``Invocation`` answered, for a message: its exit code and both streams."""
    return f"exit {invocation.returncode}\nstandard output:\n{invocation.stdout}\nstandard error:\n{invocation.stderr}"


def _json_value(*, text: str) -> Any:
    """The JSON value ``text`` holds; ``None`` when it holds none."""
    try:
        return json.loads(s=text)
    except ValueError:
        return None


# --- The setup ------------------------------------------------------------------------------------------------------


def _install_update_steps(*, keeper: ModuleType, checkout: Path, clone: Path) -> List[str]:
    """Setup 1: the bytes of each file ``git ls-files`` lists in ``checkout`` for ``UPDATE_SOURCES`` written to its
    install path under ``clone``; a problem for a listing that fails and for a source it does not list."""
    listing = keeper._run_command(
        argv=[GIT, *GIT_LS_FILES_ARGUMENTS, *UPDATE_SOURCES], cwd=checkout, timeout=keeper.GIT_TIMEOUT_SECONDS
    )
    if listing.timed_out or listing.exit_code != EXIT_OK:
        return [f"`{GIT} ls-files` of the update steps in {checkout} failed: {LINE_END.join(listing.describe())}"]
    tracked = [path for path in listing.stdout.split(sep=NUL) if path]
    problems = [f"{checkout} does not track {source}" for source in UPDATE_SOURCES if source not in tracked]
    for path in tracked:
        target = clone / Path(path).relative_to(INSTALL_SOURCE_ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data=(checkout / path).read_bytes())
    return problems


def _git(*, git: Any, arguments: Sequence[str], authenticated: bool = False) -> Any:
    """The ``Invocation`` of ``git`` (a ``SubprocessGitRunner``) run with ``arguments``; an exit other than 0 fails
    the setup."""
    invocation = git.run(arguments=list(arguments), authenticated=authenticated)
    assert invocation.returncode == GIT_EXIT_OK, (
        f"`git {_command(arguments=arguments)}` did not exit {GIT_EXIT_OK}: {_printed(invocation=invocation)}"
    )
    return invocation


def _keep_one_credential_helper(*, support: ModuleType, git: Any, clone: Path) -> None:
    """Setup 2: the clone's local git configuration gains the two helper entries of ``credential_helper_arguments``,
    in its order, each with ``git config --add``: ``credential.helper`` empty, then the github.com helper."""
    options = support.credential_helper_arguments(clone=clone)
    flags, assignments = options[0::2], options[1::2]
    assert len(options) == HELPER_OPTION_COUNT and set(flags) == {CONFIG_OPTION}, (
        f"credential_helper_arguments gave {len(options)} arguments, not {HELPER_OPTION_COUNT // 2} `{CONFIG_OPTION} "
        f"<key>=<value>` options"
    )
    for assignment in assignments:
        key, separator, value = assignment.partition(support.CONFIG_ASSIGNMENT)
        assert separator and key, f"a helper option of credential_helper_arguments is no `<key>=<value>`: {key!r}"
        _git(git=git, arguments=[GIT_CONFIG, GIT_CONFIG_ADD_OPTION, key, value])


def _framework_source(*, support: ModuleType, workspace: Path) -> str:
    """Setup 3: a work repository under ``workspace`` with one empty commit and the annotated tag ``NEWEST_TAG``,
    pushed with ``--tags`` into a new bare repository beside it, whose listing is asserted to hold the tag. Answers the
    bare repository's path in forward-slash form, ``update.source_url``."""
    work = workspace / SOURCE_WORK_DIRECTORY
    work.mkdir()
    git = support.SubprocessGitRunner(clone=work)
    _git(git=git, arguments=[GIT_INIT])
    _git(git=git, arguments=[GIT_COMMIT, GIT_ALLOW_EMPTY_OPTION, GIT_MESSAGE_OPTION, SOURCE_COMMIT_MESSAGE])
    tag = [CONFIG_OPTION, TAG_UNSIGNED, GIT_TAG, GIT_ANNOTATE_OPTION, NEWEST_TAG, GIT_MESSAGE_OPTION, NEWEST_MESSAGE]
    _git(git=git, arguments=tag)
    source = (workspace / SOURCE_DIRECTORY).as_posix()
    _git(git=git, arguments=[GIT_INIT, GIT_BARE_OPTION, source])
    _git(git=git, arguments=[GIT_PUSH, source, GIT_TAGS_OPTION])
    listed = str(_git(git=git, arguments=[GIT_LS_REMOTE, GIT_TAGS_OPTION, source]).stdout)
    assert TAGS_PREFIX + NEWEST_TAG in listed, f"the framework source {source} lists no {NEWEST_TAG}: {listed!r}"
    return source


def _settings_text(*, default_branch: str, source_url: str, mode: str) -> str:
    """``config/framework.json``: ``delivery.host`` ``github``, ``delivery.trunk`` ``default_branch``, ``update.mode``
    ``mode``, ``update.minimum_release_age_days`` 0 and ``update.source_url`` ``source_url``."""
    document = {
        NAMESPACE_DELIVERY: {MEMBER_HOST: HOST_GITHUB, MEMBER_TRUNK: default_branch},
        NAMESPACE_UPDATE: {
            MEMBER_MODE: mode,
            MEMBER_MINIMUM_RELEASE_AGE_DAYS: NO_MINIMUM_RELEASE_AGE,
            MEMBER_SOURCE_URL: source_url,
        },
    }
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_END


def _write_text(*, path: Path, text: str) -> None:
    """``text`` as UTF-8 bytes at ``path``, its parent directories created."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def _setup_commit(*, support: ModuleType, repository: Any, source_url: str) -> None:
    """Setup 4: in the clone, on the default branch it has checked out, the marker naming ``INSTALLED_TAG`` and the
    settings file in ``auto``, added by name, committed and pushed to the default branch, authenticated."""
    clone = repository.clone
    _write_text(path=clone / MARKER_FILE, text=MARKER_LINE.format(sha=MARKER_SHA, date=MARKER_DATE, tag=INSTALLED_TAG))
    settings = _settings_text(default_branch=repository.default_branch, source_url=source_url, mode=MODE_AUTO)
    _write_text(path=clone / PROJECT_FILE, text=settings)
    _git(
        git=repository.git, arguments=[GIT_ADD, GIT_PATHSPEC_SEPARATOR, MARKER_FILE.as_posix(), PROJECT_FILE.as_posix()]
    )
    _git(git=repository.git, arguments=[GIT_COMMIT, GIT_MESSAGE_OPTION, SETUP_COMMIT_MESSAGE])
    push = [GIT_PUSH, support.ORIGIN_REMOTE, repository.default_branch]
    _git(git=repository.git, arguments=push, authenticated=True)


# --- The steps ------------------------------------------------------------------------------------------------------


def _fleet(*, keeper: ModuleType, clone: Path, host_root: Path, arguments: Sequence[str], timeout: float) -> Any:
    """``<clone>/scripts/fleet.py --host-root <host_root> <arguments>`` under this interpreter with the test marker, in
    the clone, bounded by ``timeout``: its ``CommandRun``."""
    argv = keeper._fleet_argv(
        marker=keeper._test_marker(), fleet=clone / keeper.FLEET_SCRIPT, host_root=host_root, arguments=arguments
    )
    return keeper._run_command(argv=argv, cwd=clone, timeout=timeout)


def _exit_problems(*, label: str, run: Any) -> List[str]:
    """``run`` ended within its bound and exited 0."""
    if run.timed_out:
        return [f"{label} outlived its bound and was killed"]
    return [] if run.exit_code == EXIT_OK else [f"{label} exited {run.exit_code}, not {EXIT_OK}"]


@dataclass(frozen=True)
class Shown:
    """What ``status --json`` showed of the clone: its snapshot entry's ``update_check`` (``None`` when it showed
    none) and the last tick's ``started_at``, with every problem of reading them."""

    outcome: Any
    started_at: Any
    problems: List[str]


def _shown_outcome(*, label: str, run: Any, clone: Path) -> Shown:
    """``status --json`` exited 0 and printed a snapshot whose ``projects`` is exactly one entry, the clone's resolved
    directory, and a ``last_tick``; its ``update_check`` and the tick's ``started_at``."""
    problems = _exit_problems(label=label, run=run)
    document = _json_value(text=run.stdout)
    status = document.get(KEY_STATUS) if isinstance(document, dict) else None
    if not isinstance(status, dict):
        return Shown(outcome=None, started_at=None, problems=problems + [f"{label} printed no snapshot object"])
    projects = status.get(FIELD_PROJECTS)
    last_tick = status.get(FIELD_LAST_TICK)
    started_at = last_tick.get(FIELD_STARTED_AT) if isinstance(last_tick, dict) else None
    if not isinstance(projects, list) or len(projects) != 1 or not isinstance(projects[0], dict):
        return Shown(outcome=None, started_at=started_at, problems=problems + [f"{label} shows {projects!r}"])
    entry = projects[0]
    expected = str(clone.resolve())
    if entry.get(FIELD_DIRECTORY) != expected:
        problems.append(f"{label} shows the project {entry.get(FIELD_DIRECTORY)!r}, not the clone {expected!r}")
    if FIELD_UPDATE_CHECK not in entry:
        problems.append(f"{label} shows the clone's entry {entry!r} with no `{FIELD_UPDATE_CHECK}` (AC-5)")
    return Shown(outcome=entry.get(FIELD_UPDATE_CHECK), started_at=started_at, problems=problems)


def _off_problems(*, shown: Shown) -> List[str]:
    """Step 1: the clone's outcome is the check's, 13 and the off line, at the tick's start (AC-4, AC-5)."""
    expected = {FIELD_STEP: STEP_CHECK, FIELD_EXIT_STATUS: EXIT_OFF, FIELD_LINE: LINE_OFF, FIELD_AT: shown.started_at}
    if shown.outcome == expected:
        return []
    return [f"with update.mode off the clone's update_check is {shown.outcome!r}, not {expected!r} (AC-4)"]


def _filed_number(*, shown: Shown) -> Tuple[Optional[int], List[str]]:
    """Step 2: the clone's outcome is the ``file`` step's, 0, an ``in-progress NEWEST_TAG`` line and the tick's start
    (AC-2, AC-5); the issue number its line names, ``None`` when it names none."""
    outcome = shown.outcome
    if not isinstance(outcome, dict):
        return None, [f"with update.mode auto the clone's update_check is {outcome!r}, not an object (AC-5)"]
    line = outcome.get(FIELD_LINE)
    matched = LINE_IN_PROGRESS.match(string=line) if isinstance(line, str) else None
    problems: List[str] = []
    seen = (outcome.get(FIELD_STEP), outcome.get(FIELD_EXIT_STATUS), outcome.get(FIELD_AT))
    if seen != (STEP_FILE, EXIT_FILED, shown.started_at) or sorted(outcome) != sorted(OUTCOME_MEMBERS):
        problems.append(f"the clone's update_check is {outcome!r}, not file, 0 at {shown.started_at!r} (AC-2)")
    if matched is None:
        problems.append(f"the clone's outcome line {line!r} is not `{LINE_IN_PROGRESS.pattern}` (AC-2)")
        return None, problems
    return int(matched.group(GROUP_NUMBER)), problems


def _listed(*, repository: Any, arguments: Sequence[str]) -> Tuple[Optional[List[Mapping[str, Any]]], str]:
    """The JSON array of objects the product wrapper printed for ``arguments``, ``None`` for another answer, and what
    it printed."""
    invocation = repository.wrapper.run(arguments=list(arguments))
    answer = _json_value(text=invocation.stdout) if invocation.returncode == WRAPPER_EXIT_OK else None
    if not isinstance(answer, list) or not all(isinstance(item, dict) for item in answer):
        return None, _printed(invocation=invocation)
    return answer, _printed(invocation=invocation)


def _label_names(*, issue: Mapping[str, Any]) -> List[str]:
    """The names of an issue's labels."""
    labels = issue.get(FIELD_LABELS)
    return [
        str(label.get(FIELD_NAME)) for label in (labels if isinstance(labels, list) else []) if isinstance(label, dict)
    ]


def _no_update_issue_problems(*, repository: Any) -> List[str]:
    """Step 1: no open issue of the repository carries ``framework-update`` (AC-4)."""
    arguments = [GROUP_ISSUE, VERB_LIST, OPTION_STATE, STATE_OPEN]
    issues, printed = _listed(repository=repository, arguments=arguments)
    if issues is None:
        return [f"`{_command(arguments=arguments)}` printed no JSON array of objects: {printed}"]
    carrying = [issue.get(FIELD_NUMBER) for issue in issues if LABEL_UPDATE in _label_names(issue=issue)]
    return [f"with update.mode off the open issues {carrying} carry {LABEL_UPDATE} (AC-4)"] if carrying else []


def _update_issue_problems(*, repository: Any, number: Optional[int]) -> List[str]:
    """Step 2: the open issues labelled ``framework-update`` are exactly one, titled ``TITLE`` and numbered
    ``number``, listed again every ``LIST_PAUSE_SECONDS`` until ``LIST_DEADLINE_SECONDS`` after the first list; a
    ``number`` of ``None`` lists once (AC-2)."""
    arguments = [GROUP_ISSUE, VERB_LIST, OPTION_STATE, STATE_OPEN, OPTION_LABELS, LABEL_UPDATE]
    deadline = time.monotonic() + LIST_DEADLINE_SECONDS
    while True:
        issues, printed = _listed(repository=repository, arguments=arguments)
        shown = None if issues is None else [(issue.get(FIELD_NUMBER), issue.get(FIELD_TITLE)) for issue in issues]
        if shown == [(number, TITLE)]:
            return []
        if number is None or time.monotonic() >= deadline:
            return [f"the open issues labelled {LABEL_UPDATE} are {shown!r}, not [({number!r}, {TITLE!r})]: {printed}"]
        logger.info("The open issues labelled %s are %s, not yet issue #%s; listing again", LABEL_UPDATE, shown, number)
        time.sleep(LIST_PAUSE_SECONDS)


def _line_name(*, name: str) -> str:
    """A plain line's name without case, ``_`` and ``-`` read as spaces."""
    return re.sub(pattern=NAME_SPACING, repl=SPACE, string=name.strip().lower())


def _plain_lines(*, text: str) -> List[Tuple[str, str]]:
    """The ``Name: value`` lines of ``text``, in order."""
    found: List[Tuple[str, str]] = []
    for line in text.splitlines():
        name, separator, value = line.partition(PLAIN_SEPARATOR)
        if separator and name.strip():
            found.append((_line_name(name=name), value.strip()))
    return found


def _plain_update_problems(*, run: Any, clone: Path, shown: Shown) -> List[str]:
    """Step 2: plain ``status`` exited 0 and wrote, right after its one ``project`` line, an ``update`` line naming the
    clone's directory, the outcome's line and ``at``, and, apart from them, ``file`` and 0 as words (AC-5)."""
    problems = _exit_problems(label="plain `status`", run=run)
    lines = _plain_lines(text=run.stdout)
    projects = [index for index, (name, _) in enumerate(lines) if name == LINE_PROJECT]
    updates = [index for index, (name, _) in enumerate(lines) if name == LINE_UPDATE]
    if len(projects) != 1 or updates != [projects[0] + 1]:
        return problems + [f"plain `status` wrote {lines!r}, not one update line after its one project line (AC-5)"]
    value = lines[updates[0]][1]
    outcome = shown.outcome if isinstance(shown.outcome, dict) else {}
    texts = [str(clone.resolve()), str(outcome.get(FIELD_LINE)), str(shown.started_at)]
    rest = value
    for text in texts:
        rest = rest.replace(text, SPACE)
    words = [token.lower() for token in re.split(pattern=TOKEN_SEPARATORS, string=rest) if token]
    missing = [text for text in texts if text not in value]
    missing += [word for word in (STEP_FILE, str(EXIT_FILED)) if word not in words]
    return problems + ([f"plain `status`'s update line {value!r} does not name {missing!r} (AC-5)"] if missing else [])


def _failure_message(*, problems: Sequence[str], runs: Sequence[NamedRun]) -> str:
    """The one assertion's message: each problem, then each run of a ``fleet.py`` verb."""
    shown: List[str] = ["the keeper's update scenario found these problems:"]
    shown += [PROBLEM_BULLET + problem for problem in problems]
    for named in runs:
        shown += [f"--- {named.label} ---", *named.run.describe()]
    return LINE_END.join(shown)


def _settings_texts(*, repository: Any, source_url: str) -> Dict[str, str]:
    """The settings file's text in each mode the steps use, the ``auto`` text the committed bytes."""
    return {
        mode: _settings_text(default_branch=repository.default_branch, source_url=source_url, mode=mode)
        for mode in (MODE_OFF, MODE_AUTO)
    }


def test_the_keeper_tick_files_the_framework_update(installed_clone: Any) -> None:
    """``change.md`` E2E (AC-1, AC-2, AC-4, AC-5): in an installed clone whose trunk names an older release than its
    framework source, a ``fleet.py tick`` with ``update.mode`` ``off`` records the check's off outcome and files
    nothing; with ``auto`` it records the ``file`` step's ``in-progress`` outcome, the forge holds exactly that one
    open update issue, and plain ``status`` shows the outcome on an ``update`` line; one assertion lists every
    problem."""
    keeper = _keeper_scenario()
    support = keeper._ephemeral()
    repository = installed_clone.repository
    clone = installed_clone.clone
    workspace = clone.parent
    host_root = workspace / HOST_ROOT_DIRECTORY
    problems = list(keeper._install_keeper(checkout=ROOT, clone=clone))
    problems += _install_update_steps(keeper=keeper, checkout=ROOT, clone=clone)
    _keep_one_credential_helper(support=support, git=repository.git, clone=clone)
    source_url = _framework_source(support=support, workspace=workspace)
    _setup_commit(support=support, repository=repository, source_url=source_url)
    settings = _settings_texts(repository=repository, source_url=source_url)
    runs: List[NamedRun] = []

    _write_text(path=clone / PROJECT_FILE, text=settings[MODE_OFF])
    off_tick = _fleet(
        keeper=keeper, clone=clone, host_root=host_root, arguments=TICK_ARGUMENTS, timeout=TICK_TIMEOUT_SECONDS
    )
    off_status = _fleet(
        keeper=keeper, clone=clone, host_root=host_root, arguments=STATUS_JSON_ARGUMENTS, timeout=STATUS_TIMEOUT_SECONDS
    )
    runs += [NamedRun(label="`tick`, update.mode off", run=off_tick), NamedRun(label="`status --json`", run=off_status)]
    problems += _exit_problems(label="`tick` with update.mode off", run=off_tick)
    off_shown = _shown_outcome(label="`status --json` after the off tick", run=off_status, clone=clone)
    problems += off_shown.problems + _off_problems(shown=off_shown)
    problems += _no_update_issue_problems(repository=repository)

    _write_text(path=clone / PROJECT_FILE, text=settings[MODE_AUTO])
    auto_tick = _fleet(
        keeper=keeper, clone=clone, host_root=host_root, arguments=TICK_ARGUMENTS, timeout=TICK_TIMEOUT_SECONDS
    )
    auto_status = _fleet(
        keeper=keeper, clone=clone, host_root=host_root, arguments=STATUS_JSON_ARGUMENTS, timeout=STATUS_TIMEOUT_SECONDS
    )
    plain = _fleet(
        keeper=keeper, clone=clone, host_root=host_root, arguments=STATUS_ARGUMENTS, timeout=STATUS_TIMEOUT_SECONDS
    )
    runs += [
        NamedRun(label="`tick`, update.mode auto", run=auto_tick),
        NamedRun(label="`status --json`", run=auto_status),
        NamedRun(label="`status`", run=plain),
    ]
    problems += _exit_problems(label="`tick` with update.mode auto", run=auto_tick)
    auto_shown = _shown_outcome(label="`status --json` after the auto tick", run=auto_status, clone=clone)
    number, filed_problems = _filed_number(shown=auto_shown)
    problems += auto_shown.problems + filed_problems
    problems += _update_issue_problems(repository=repository, number=number)
    problems += _plain_update_problems(run=plain, clone=clone, shown=auto_shown)
    assert not problems, _failure_message(problems=problems, runs=runs)
