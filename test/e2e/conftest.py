"""The end-to-end suite's shared setup: the fleet harness's fixtures and its one-process run (issue #99, design.md D9
and D0.10; issue #103, design.md D8).

Importing this file puts the repository root first on ``sys.path``, so ``verify_deployed_runner.py`` imports the
repository's ``cdk/`` package: ``[tool.setuptools] packages = []`` installs none, and the e2e run's rootdir is
``test/e2e``, the directory of its ``pytest.ini``. ``test/e2e/`` holds no ``__init__.py``. Like
``test/client_contract/conftest.py``, it then loads three files by path, each reused while ``sys.modules`` holds an
entry under its key whose ``__file__`` resolves to the same file: ``test/fleet_support/installed_clone.py`` under
``fleet_installed_clone``, ``test/forge/ephemeral.py`` under ``forge_ephemeral``, and ``fake_claude.py`` under
``fake_claude``, the name the scenarios import it by. The default collection imports this file too and collects no test
here: it imports only the standard library and pytest at module level, and loading the three modules runs only their
imports and constants, so importing it starts no process, sends nothing and reads no credential (UB-1).

``installed_clone`` (function scope) gives each scenario a repository of its own (AC-3.1): it first refuses a run that
xdist distributes, naming ``E2E_COMMAND``, then holds ``installed_clone`` of ``installed_clone.py`` open around the test
under a fresh ``tempfile.mkdtemp`` workspace. ``provision``'s ``finally`` deletes the repository and removes the
workspace, whether the scenario passes, fails or raises (AC-3.2). ``fake_client`` copies the fake into
``<workspace>/client/``, beside the clone, so the same teardown removes it.

``pytest_cmdline_main`` makes every e2e run one process (AC-4.2). pytest calls it only for an initial conftest, which
this file is for the e2e group's ``test/e2e`` argument and for the verifier's command, whose file lies in this
directory. Marked ``tryfirst`` and registered after the xdist plugin, it runs before xdist's own ``tryfirst``
``pytest_cmdline_main`` and sets ``numprocesses`` to 0, whatever ``-n`` ``scripts/run_tests.py`` passed; xdist then
sets ``dist`` to ``no`` and starts no worker. The default run never loads this file as an initial conftest (its
``test`` path adds only ``test/test*`` directories) and keeps its workers. ``refuse_distributed_run`` stays the
backstop.

Run: ``python scripts/run_checks.py --group e2e``. The deployed-runner verifier:
``python scripts/run_tests.py test/e2e/verify_deployed_runner.py -o addopts=``.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any, Iterator

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ATTRIBUTE_FILE = "__file__"
#: The shared fixture that provisions a repository and installs the hook runtime into its clone, and the fixed
#: ``sys.modules`` key of its by-path load (design.md D8).
INSTALLED_CLONE_PATH = ROOT / "test" / "fleet_support" / "installed_clone.py"
INSTALLED_CLONE_MODULE = "fleet_installed_clone"
#: The forge suite's support module, whose ``refuse_distributed_run`` the fixture calls, and its fixed key;
#: ``installed_clone.py`` loads it under the same key.
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
#: The fake client, whose ``install`` makes each scenario's copy, and its fixed key, the name the scenarios import.
FAKE_PATH = ROOT / "test" / "e2e" / "fake_claude.py"
FAKE_MODULE = "fake_claude"

#: The one-process command a distributed run is refused with (issue #103, design.md D8).
E2E_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e -o addopts="
#: The fake client's directory, beside the installed clone in the scenario's workspace (design.md D2, D8).
CLIENT_DIRECTORY = "client"
#: The prefix of each scenario's workspace directory, created under the temporary directory.
WORKSPACE_PREFIX = "sff-e2e-"
#: xdist's worker count that runs every test in the main process ("Use `-n 0` to disable xdist").
ONE_PROCESS_WORKERS = 0


def _is_loaded_from(*, module: ModuleType, path: Path) -> bool:
    """``module``'s ``__file__`` resolves to ``path``."""
    location = getattr(module, ATTRIBUTE_FILE, None)
    return location is not None and Path(str(location)).resolve() == path.resolve()


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` and reused while ``sys.modules`` holds an entry under
    ``name`` whose ``__file__`` resolves to ``path``; it is registered there before it runs, so its dataclasses resolve
    their module, and taken off again when it raises. A file that cannot be loaded raises ``ImportError``."""
    loaded = sys.modules.get(name)
    if loaded is not None and _is_loaded_from(module=loaded, path=path):
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    if spec is None or spec.loader is None:
        raise ImportError(f"The e2e suite's support module {path} cannot be loaded", name=name, path=str(path))
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


INSTALLED_CLONE = _load_by_path(path=INSTALLED_CLONE_PATH, name=INSTALLED_CLONE_MODULE)
EPHEMERAL = _load_by_path(path=EPHEMERAL_PATH, name=EPHEMERAL_MODULE)
FAKE = _load_by_path(path=FAKE_PATH, name=FAKE_MODULE)


@pytest.fixture
def installed_clone(worker_id: str) -> Iterator[Any]:
    """This scenario's ``InstalledClone`` (AC-3.1, AC-3.2): its own ephemeral repository, cloned, with the hook runtime
    installed, torn down after the test.

    ``worker_id`` is xdist's fixture: any value but ``master`` raises ``ForgeSetupError`` naming ``E2E_COMMAND``
    before anything is created. The workspace is a fresh ``tempfile.mkdtemp`` directory; ``provision`` creates
    ``<workspace>/clone`` and removes the workspace in its ``finally``.
    """
    EPHEMERAL.refuse_distributed_run(worker_id=worker_id, command=E2E_COMMAND)
    workspace = Path(tempfile.mkdtemp(prefix=WORKSPACE_PREFIX))
    with INSTALLED_CLONE.installed_clone(checkout=ROOT, workspace=workspace) as clone:
        yield clone


@pytest.fixture
def fake_client(installed_clone: Any) -> Path:
    """This scenario's copy of the fake client (design.md D2): ``fake_claude.py`` installed in ``<workspace>/client/``,
    beside the clone, so ``provision``'s teardown removes it with the workspace."""
    return FAKE.install(directory=installed_clone.clone.parent / CLIENT_DIRECTORY)


@pytest.hookimpl(tryfirst=True)
def pytest_cmdline_main(config: pytest.Config) -> None:
    """Makes an e2e run one process (design.md D8): ``numprocesses`` becomes 0 before xdist's own ``tryfirst`` hook
    reads it. It returns nothing, so pytest's other ``pytest_cmdline_main`` implementations, xdist's included, still
    run and the run goes on."""
    config.option.numprocesses = ONE_PROCESS_WORKERS
