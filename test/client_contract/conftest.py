"""The client-contract suite's per-scenario fixture (issue #99, design.md "Collection", "The installed clone"; AC-1.3,
AC-2.1).

Importing this file puts the repository root first on ``sys.path``, as ``test/e2e/conftest.py`` does, so the scenarios
import the repository's ``cdk`` package by absolute name. It then loads ``test/fleet_support/installed_clone.py`` by
path under ``fleet_installed_clone`` and ``test/forge/ephemeral.py`` under ``forge_ephemeral``, each reused while
``sys.modules`` holds an entry whose ``__file__`` resolves to the same file (``test/forge/conftest.py``
``_load_ephemeral``). The default collection imports this file too and collects no scenario here: it imports only the
standard library and pytest at module level and defines this one fixture and no hook, and loading the two modules runs
only their imports and constants, so nothing is sent, no process starts and no credential is read.

``installed_clone`` (function scope) gives each scenario a repository of its own, as
``test/forge/forge_merge_steward.py`` ``steward_queue`` does: it first refuses a run that xdist distributes, naming the
suite's one-process command, then holds ``installed_clone`` of ``installed_clone.py`` open around the test under a
fresh ``tempfile.mkdtemp`` workspace.
``provision``'s ``finally`` deletes the repository and removes the workspace, whether the scenario passes, fails or
raises.

Run: ``python scripts/run_tests.py --workers 1 test/client_contract``.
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

#: The shared fixture that provisions a repository and installs the hook runtime into its clone, and the fixed
#: ``sys.modules`` key of its by-path load (design "Collection").
INSTALLED_CLONE_PATH = ROOT / "test" / "fleet_support" / "installed_clone.py"
INSTALLED_CLONE_MODULE = "fleet_installed_clone"
#: The forge suite's support module, whose ``refuse_distributed_run`` the fixture calls, and its fixed key (DL-005 of
#: issue #10); ``installed_clone.py`` loads it under the same key.
EPHEMERAL_PATH = ROOT / "test" / "forge" / "ephemeral.py"
EPHEMERAL_MODULE = "forge_ephemeral"
#: The suite's one-process run, which a refusal of a distributed run names.
CONTRACT_COMMAND = "python scripts/run_tests.py --workers 1 test/client_contract"
#: The prefix of each scenario's workspace directory, created under the temporary directory.
WORKSPACE_PREFIX = "sff-contract-"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file ``path``, loaded by path as the module ``name`` and reused while ``sys.modules`` holds an entry under
    ``name`` whose ``__file__`` resolves to ``path``; it is registered there before it runs, so its dataclasses resolve
    their module, and taken off again when it raises. A file that cannot be loaded raises ``ImportError``."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"The client-contract suite's support module {path} cannot be loaded",
            name=name,
            path=str(path),
        )
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def _load_installed_clone() -> ModuleType:
    """``installed_clone.py``, loaded by path under ``fleet_installed_clone`` (``_load_by_path``)."""
    return _load_by_path(path=INSTALLED_CLONE_PATH, name=INSTALLED_CLONE_MODULE)


def _load_ephemeral() -> ModuleType:
    """``ephemeral.py``, under ``forge_ephemeral``, where ``installed_clone.py`` loaded it (``_load_by_path``)."""
    return _load_by_path(path=EPHEMERAL_PATH, name=EPHEMERAL_MODULE)


INSTALLED_CLONE = _load_installed_clone()
EPHEMERAL = _load_ephemeral()


@pytest.fixture
def installed_clone(worker_id: str) -> Iterator[Any]:
    """This scenario's ``InstalledClone`` (AC-2.1): its own ephemeral repository, cloned, with the hook runtime
    installed, torn down after the test.

    ``worker_id`` is xdist's fixture: any value but ``master`` raises ``ForgeSetupError`` naming ``CONTRACT_COMMAND``
    before anything is created. The workspace is a fresh ``tempfile.mkdtemp`` directory; ``provision`` creates
    ``<workspace>/clone`` and removes the workspace in its ``finally``.
    """
    EPHEMERAL.refuse_distributed_run(worker_id=worker_id, command=CONTRACT_COMMAND)
    workspace = Path(tempfile.mkdtemp(prefix=WORKSPACE_PREFIX))
    with INSTALLED_CLONE.installed_clone(checkout=ROOT, workspace=workspace) as clone:
        yield clone
