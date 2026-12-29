"""The installed clone of the client-contract suite (issue #99, design "The installed clone"; AC-2.1 to AC-2.4).

Each scenario of ``test/client_contract/`` runs in a clone of its own ephemeral ``sff-test-*`` repository, with the
hook runtime of the checkout installed in it. ``installed_clone`` is that context manager: inside
``forge_ephemeral.provision`` it installs the hooks into the clone (``install_framework``) and yields an
``InstalledClone``; ``provision``'s own ``finally`` deletes the repository and removes the workspace, whether the
scenario passes, fails or raises.

``install_framework`` copies the bytes of each tracked ``src/hooks/`` file to the install path the installer's layout
gives it under ``.claude/hooks/`` (``hook_files``), then puts the ``hooks`` value the clone's own ``hooks.py
registration`` prints under ``hooks`` in ``<clone>/.claude/settings.json``, keeping every other key of the file and
creating a missing one. The only processes it starts are ``git ls-files`` and that registration run; it makes no forge
call.

Loaded by path under ``fleet_installed_clone`` (the suite's ``conftest.py`` and the default tests), never imported by
name. At import it loads ``test/forge/ephemeral.py`` under ``forge_ephemeral``, and the installer package of
``src/payload/scripts/framework_installer/`` under ``framework_installer``, whose ``layout`` imports
``framework_installer.errors`` by absolute name. Every load follows ``test/forge/conftest.py`` ``_load_ephemeral``: a
``sys.modules`` entry is reused only while its ``__file__`` resolves to the same file. Importing this module starts no
process and opens no connection.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import subprocess
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Iterator, List, Optional, Sequence

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
ATTRIBUTE_FILE = "__file__"

# --- The modules loaded by path (design "Collection", "The installed clone") ----------------------------------------
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
INSTALLER_DIRECTORY = ROOT / "src" / "payload" / "scripts" / "framework_installer"
INSTALLER_PACKAGE = "framework_installer"
INSTALLER_INIT = INSTALLER_DIRECTORY / "__init__.py"
#: Loaded before ``layout``, which imports it by absolute name.
ERRORS_PATH = INSTALLER_DIRECTORY / "errors.py"
ERRORS_MODULE = INSTALLER_PACKAGE + ".errors"
LAYOUT_PATH = INSTALLER_DIRECTORY / "layout.py"
LAYOUT_MODULE = INSTALLER_PACKAGE + ".layout"

# --- The tracked hook files and their install paths (AC-2.2) --------------------------------------------------------
GIT = "git"
HOOKS_SOURCE = "src/hooks/"
GIT_LS_FILES_ARGUMENTS = ("ls-files", "-z", "--", HOOKS_SOURCE)
NUL = "\0"
#: The install paths ``hook_files`` keeps: those under the hooks directory of the Claude tree.
HOOKS_TARGET = ".claude/hooks/"

# --- The registration and the settings file (AC-2.2, AC-2.4) --------------------------------------------------------
CONFIG_DIRECTORY = Path(".claude")
HOOKS_SCRIPT = CONFIG_DIRECTORY / "hooks" / "hooks.py"
SETTINGS_FILE = CONFIG_DIRECTORY / "settings.json"
ISOLATED_OPTION = "-I"
REGISTRATION = "registration"
KEY_HOOKS = "hooks"
JSON_INDENT = 2
LINE_END = "\n"
TEXT_ENCODING = "utf-8"
EXIT_OK = 0
PROCESS_TIMEOUT_SECONDS = 300

# --- The clone's agent state, as ``hooklib`` writes it --------------------------------------------------------------
#: ``hooklib`` ``state_base``: ``<project>/.claude/agent-state``.
AGENT_STATE_DIRECTORY = CONFIG_DIRECTORY / "agent-state"
#: ``hooklib`` ``ORCHESTRATOR_DIRNAME`` and ``RUNS_DIRNAME``; a run's directory is named by its session id's first
#: eight characters.
ORCHESTRATOR_DIRECTORY = "issue-work-orchestrator"
RUNS_DIRECTORY = "runs"
RUN_KEY_LENGTH = 8
#: ``hooklib`` ``decision_log``: one ``<stamp>\t<name>\t<decision>\t<detail>`` line per gate invocation, in a dated
#: ``.log`` file of this directory.
DECISIONS_DIRECTORY = ".hook-decisions"
DECISION_LOG_PATTERN = "*.log"
DECISION_SEPARATOR = "\t"
DECISION_FIELD_COUNT = 4
DECISION_NAME_FIELD = 1
DECISION_VALUE_FIELD = 2


class InstalledCloneError(Exception):
    """A failure of the installed clone's support logic; ``details`` carries structured context, if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


class InstallCommandError(InstalledCloneError):
    """``git ls-files`` or the clone's ``hooks.py registration`` could not run, exited with a failure, or printed no
    ``hooks`` object."""


class HookMappingError(InstalledCloneError):
    """The layout gives one tracked ``src/hooks/`` file more than one install path under ``.claude/hooks/``."""


class SettingsFileError(InstalledCloneError):
    """The clone's existing ``.claude/settings.json`` is not a JSON object."""


# --- Loading by path ------------------------------------------------------------------------------------------------


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str, package: bool = False) -> ModuleType:
    """The file ``path`` loaded by path as the module ``name`` (a package searched in its own directory when
    ``package``), reused while ``sys.modules`` holds an entry whose ``__file__`` resolves to it; it is registered there
    before it runs, so its dataclasses and its absolute imports of its own package resolve, and taken off again when it
    raises. A file that cannot be loaded raises ``ImportError``."""
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    if package:
        spec = importlib.util.spec_from_file_location(
            name=name, location=path, submodule_search_locations=[str(path.parent)]
        )
    else:
        spec = importlib.util.spec_from_file_location(name=name, location=path)
    if spec is None or spec.loader is None:
        raise ImportError(f"The module {path} cannot be loaded as {name}", name=name, path=str(path))
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _load_layout() -> ModuleType:
    """The installer's ``layout`` module, after its package and the ``errors`` module it imports by absolute name."""
    _load_by_path(path=INSTALLER_INIT, name=INSTALLER_PACKAGE, package=True)
    _load_by_path(path=ERRORS_PATH, name=ERRORS_MODULE)
    return _load_by_path(path=LAYOUT_PATH, name=LAYOUT_MODULE)


EPHEMERAL = _load_by_path(path=EPHEMERAL_PATH, name=EPHEMERAL_MODULE)
LAYOUT = _load_layout()


# --- The processes (AC-2.4) -----------------------------------------------------------------------------------------


def _run(*, argv: Sequence[str], directory: Path) -> str:
    """The standard output of ``argv``, run as a list in ``directory`` with no standard input and a bound; a process
    that cannot start, outlives the bound or exits with a failure raises ``InstallCommandError``."""
    command = " ".join(argv)
    try:
        completed = subprocess.run(
            args=list(argv),
            cwd=directory,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            timeout=PROCESS_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise InstallCommandError(message=f"`{command}` could not run in {directory}: {exc}") from exc
    if completed.returncode != EXIT_OK:
        raise InstallCommandError(
            message=f"`{command}` exited {completed.returncode} in {directory}: {completed.stderr.strip()}"
        )
    return completed.stdout


# --- The hook files (AC-2.2) ----------------------------------------------------------------------------------------


def _tracked_hook_sources(*, checkout: Path) -> List[str]:
    """The paths ``git ls-files -z -- src/hooks/`` lists in ``checkout``, so no untracked file or cache is copied."""
    listing = _run(argv=[GIT, *GIT_LS_FILES_ARGUMENTS], directory=checkout)
    return [path for path in listing.split(sep=NUL) if path]


def _hook_target(*, rows: Sequence[Any], path: str) -> Optional[str]:
    """The install path under ``.claude/hooks/`` that ``rows`` give the release path ``path`` through
    ``LayoutRow.target_of``, ``None`` when they give none; more than one raises ``HookMappingError``."""
    targets = [row.target_of(path=path) for row in rows]
    hooks_targets = [target for target in targets if target is not None and target.startswith(HOOKS_TARGET)]
    if len(hooks_targets) > 1:
        raise HookMappingError(
            message=f"The layout installs {path} at {len(hooks_targets)} paths under {HOOKS_TARGET}: {hooks_targets}",
            details={path: hooks_targets},
        )
    return hooks_targets[0] if hooks_targets else None


def hook_files(*, checkout: Path) -> Dict[str, str]:
    """Each path ``git ls-files -z -- src/hooks/`` lists in ``checkout``, mapped to the install path the rows of
    ``checkout``'s ``layout.json`` (``layout.parse_layout``) give it under ``.claude/hooks/``; a path they give none is
    left out, so the row's ``exclude`` drops ``ruff.toml``."""
    layout = LAYOUT.parse_layout(content=(checkout / LAYOUT.LAYOUT_PATH).read_bytes())
    mapped: Dict[str, str] = {}
    for path in _tracked_hook_sources(checkout=checkout):
        target = _hook_target(rows=layout.rows, path=path)
        if target is not None:
            mapped[path] = target
    return mapped


# --- The install (AC-2.2, AC-2.4) -----------------------------------------------------------------------------------


def _copy_hook_files(*, checkout: Path, clone: Path) -> int:
    """Writes the bytes of each of ``hook_files``' sources in ``checkout`` to its install path under ``clone``;
    answers how many files it wrote."""
    mapped = hook_files(checkout=checkout)
    for source, target in mapped.items():
        destination = clone / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data=(checkout / source).read_bytes())
    return len(mapped)


def _registered_hooks(*, clone: Path) -> Any:
    """The ``hooks`` value a run of ``<clone>/.claude/hooks/hooks.py registration`` prints. A subprocess, since
    importing ``hooks.py`` edits ``sys.path`` and ``tool_matcher`` reads the directory the file runs from; output that
    is no object holding ``hooks`` raises ``InstallCommandError``."""
    script = clone / HOOKS_SCRIPT
    printed = _run(argv=[sys.executable, ISOLATED_OPTION, str(script), REGISTRATION], directory=clone)
    try:
        block = json.loads(s=printed)
    except ValueError as exc:
        raise InstallCommandError(message=f"`{script} {REGISTRATION}` printed no JSON: {exc}") from exc
    if not isinstance(block, dict) or KEY_HOOKS not in block:
        raise InstallCommandError(message=f"`{script} {REGISTRATION}` printed no object holding {KEY_HOOKS}")
    return block[KEY_HOOKS]


def _existing_settings(*, path: Path) -> Dict[str, Any]:
    """The JSON object of the settings file ``path``, empty when there is no file; a file that holds no JSON object
    raises ``SettingsFileError``."""
    if not path.is_file():
        return {}
    try:
        settings = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    except ValueError as exc:
        raise SettingsFileError(message=f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(settings, dict):
        raise SettingsFileError(message=f"{path} holds no JSON object")
    return settings


def _write_settings(*, clone: Path, hooks: Any) -> None:
    """``<clone>/.claude/settings.json`` with ``hooks`` under ``hooks`` and every other key of an existing file kept;
    a missing file is created."""
    path = clone / SETTINGS_FILE
    settings = _existing_settings(path=path)
    settings[KEY_HOOKS] = hooks
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(obj=settings, indent=JSON_INDENT) + LINE_END
    path.write_bytes(data=content.encode(encoding=TEXT_ENCODING))


def install_framework(*, checkout: Path, clone: Path) -> None:
    """Installs ``checkout``'s hook runtime into ``clone``: each mapped file's bytes (``hook_files``), then the
    registration the installed ``hooks.py`` prints, under ``hooks`` in ``<clone>/.claude/settings.json``."""
    copied = _copy_hook_files(checkout=checkout, clone=clone)
    _write_settings(clone=clone, hooks=_registered_hooks(clone=clone))
    logger.debug("Installed %d hook files and their registration into %s", copied, clone)


# --- The installed clone (AC-2.1, AC-2.3) ---------------------------------------------------------------------------


@dataclass(frozen=True)
class InstalledClone:
    """One scenario's clone as ``installed_clone`` yields it: the ``EphemeralRepository`` ``provision`` made, its
    clone, and the clone's agent-state directory, where the installed hooks keep their state."""

    repository: Any
    clone: Path
    state_base: Path

    def run_dir(self, *, session_id: str) -> Path:
        """``<state_base>/issue-work-orchestrator/runs/<session_id[:8]>``, the run directory the hooks give the
        session ``session_id``."""
        return self.state_base / ORCHESTRATOR_DIRECTORY / RUNS_DIRECTORY / session_id[:RUN_KEY_LENGTH]

    def decision_lines(self, *, name: str, decision: str) -> List[str]:
        """The tab-separated lines of ``.hook-decisions/*.log`` that ``hooklib.decision_log`` wrote for the gate
        ``name`` with the decision ``decision``, in file-name and then line order, without their line ends."""
        directory = self.state_base / ORCHESTRATOR_DIRECTORY / DECISIONS_DIRECTORY
        lines: List[str] = []
        for log in sorted(directory.glob(pattern=DECISION_LOG_PATTERN)):
            for line in log.read_text(encoding=TEXT_ENCODING).splitlines():
                fields = line.split(sep=DECISION_SEPARATOR, maxsplit=DECISION_FIELD_COUNT - 1)
                if (
                    len(fields) == DECISION_FIELD_COUNT
                    and fields[DECISION_NAME_FIELD] == name
                    and fields[DECISION_VALUE_FIELD] == decision
                ):
                    lines.append(line)
        return lines


@contextmanager
def installed_clone(*, checkout: Path, workspace: Path) -> Iterator[InstalledClone]:
    """One scenario's ``InstalledClone``: inside ``forge_ephemeral.provision`` of ``checkout`` and ``workspace``, with
    both runners bound to ``<workspace>/clone``, ``install_framework`` from ``checkout`` into the clone, then the yield.
    ``provision``'s ``finally`` deletes the repository and removes ``workspace`` however the body ends, and an
    exception of the body reaches it."""
    clone = workspace / EPHEMERAL.CLONE_DIRECTORY
    with EPHEMERAL.provision(
        checkout=checkout,
        workspace=workspace,
        wrapper=EPHEMERAL.SubprocessWrapperRunner(directory=clone),
        git=EPHEMERAL.SubprocessGitRunner(clone=clone),
    ) as repository:
        install_framework(checkout=checkout, clone=repository.clone)
        yield InstalledClone(
            repository=repository, clone=repository.clone, state_base=repository.clone / AGENT_STATE_DIRECTORY
        )
