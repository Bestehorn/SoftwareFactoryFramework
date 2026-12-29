"""The engine's framework entries agree with the hook runtime (issue #170, ``tasks.md`` task 1.3; AC-4.1; design D4
"The formats", DL-024).

``framework_installer/structured.py`` recognises the framework's hook group of a ``.claude/settings.json`` copy as
``hooks._is_dispatcher_entry`` does: its ``args`` hold the launcher, or its command and args hold the dispatcher's path
in either separator. The engine imports nothing from ``src/hooks/``, so it keeps its own copies, ``structured.LAUNCHER``
and ``structured.DISPATCHER_PATHS``, and this test pins each to ``hooks.LAUNCHER`` and ``hooks.DISPATCHER_PATHS`` of
this checkout's ``src/hooks/hooks.py``: a launcher the hook runtime changes and the engine does not would make the
union keep the framework's old group as a project entry and add the new one beside it (D4 "Alternatives").

Loading: as ``test_framework_install_layout.py`` loads it, the shared
``src/payload/test/framework_installer_fixtures.py`` is loaded by path at import, and the engine is loaded by
``load_installer(monkeypatch=...)`` in the test's own body, inside its ``pytest.MonkeyPatch.context()``, so while task
1.12 has not written ``structured.py`` the test fails on that assertion. ``src/hooks/hooks.py`` is loaded by path with
``src/hooks/`` first on ``sys.path`` (it imports ``hooklib``), as ``test_kiro_hook_commands.py`` loads
``kiro_hooks.py``: the ``hooks`` and ``hooklib`` entries of ``sys.modules`` are taken out for the test and put back
after it, so an installed copy another test loaded is neither used here nor replaced. This test lives in ``test/``
because it reads both ``src/hooks/`` and ``src/payload/``, and the hooks suite is installed into projects, where
``src/payload/`` does not exist.

Rows:

* ``test_dispatcher_recognition_is_the_hooks_one`` (AC-4.1, D4, DL-024): ``structured.LAUNCHER`` equals
  ``hooks.LAUNCHER`` and ``structured.DISPATCHER_PATHS`` equals ``hooks.DISPATCHER_PATHS``.

Run: ``python scripts/run_tests.py test/test_framework_entries.py``.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Iterator

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = ROOT / "src" / "payload" / "test" / "framework_installer_fixtures.py"
FIXTURES_MODULE = "framework_installer_fixtures"


def _load_fixtures() -> ModuleType:
    """The shared fixtures, loaded by path once per process; ``sys.modules`` holds them for their dataclasses."""
    loaded = sys.modules.get(FIXTURES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == FIXTURES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FIXTURES_MODULE, location=FIXTURES_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FIXTURES_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FIXTURES_MODULE] = module
    spec.loader.exec_module(module=module)
    return module


fx = _load_fixtures()

# --- The hook runtime -----------------------------------------------------------------------------------------------
HOOKS_DIR = ROOT / "src" / "hooks"
HOOKS_PATH = HOOKS_DIR / "hooks.py"
HOOKS_MODULE = "hooks"
#: The modules loading `hooks.py` brings into `sys.modules`, swapped out for the test and restored after it.
HOOK_MODULES = (HOOKS_MODULE, "hooklib")

# --- The names compared (design D4 "The formats", DL-024) -----------------------------------------------------------
STRUCTURED_MODULE = "structured"
NAME_LAUNCHER = "LAUNCHER"
NAME_DISPATCHER_PATHS = "DISPATCHER_PATHS"
RECOGNITION_NAMES = (NAME_LAUNCHER, NAME_DISPATCHER_PATHS)


@pytest.fixture
def hooks_module() -> Iterator[ModuleType]:
    """``src/hooks/hooks.py``, loaded by path as a fresh module with ``src/hooks/`` first on ``sys.path``; ``sys.path``
    and the ``hooks`` and ``hooklib`` entries of ``sys.modules`` are restored after the test."""
    assert HOOKS_PATH.is_file(), f"{HOOKS_PATH.relative_to(ROOT).as_posix()} does not exist"
    saved_path = list(sys.path)
    saved_modules = {name: sys.modules.pop(name) for name in HOOK_MODULES if name in sys.modules}
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        spec = importlib.util.spec_from_file_location(name=HOOKS_MODULE, location=HOOKS_PATH)
        assert spec is not None and spec.loader is not None, f"cannot load {HOOKS_PATH}"
        module = importlib.util.module_from_spec(spec=spec)
        sys.modules[HOOKS_MODULE] = module
        spec.loader.exec_module(module=module)
        yield module
    finally:
        for name in HOOK_MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved_modules)
        sys.path[:] = saved_path


def test_dispatcher_recognition_is_the_hooks_one(hooks_module: ModuleType) -> None:
    """AC-4.1, D4, DL-024: the engine recognises the framework's hook group by the hook runtime's own launcher and
    dispatcher paths."""
    for name in RECOGNITION_NAMES:
        assert hasattr(hooks_module, name), f"src/hooks/hooks.py defines no {name}"
    with pytest.MonkeyPatch.context() as patch:
        installer = fx.load_installer(monkeypatch=patch)
        structured = installer.module(name=STRUCTURED_MODULE, names=RECOGNITION_NAMES)
        assert structured.LAUNCHER == hooks_module.LAUNCHER, "structured.LAUNCHER is not hooks.LAUNCHER"
        assert structured.DISPATCHER_PATHS == hooks_module.DISPATCHER_PATHS, (
            f"structured.DISPATCHER_PATHS is {structured.DISPATCHER_PATHS!r}, not {hooks_module.DISPATCHER_PATHS!r}"
        )
