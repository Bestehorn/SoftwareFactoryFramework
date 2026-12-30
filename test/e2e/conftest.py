"""The end-to-end check's shared setup (issue #99, design.md D9 and D0.10).

Importing this file puts the repository root at the start of ``sys.path``, so ``e2e_runner_deployed.py`` imports the
repository's ``cdk/`` package: ``[tool.setuptools] packages = []`` installs none, and the e2e run's rootdir is
``test/e2e``, the directory of its ``pytest.ini``. ``test/e2e/`` holds no ``__init__.py``. The default collection
imports this file too and collects no test here: it imports only the standard library and changes nothing but
``sys.path``.

Run: ``python scripts/run_checks.py --group e2e``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: The one-process command a distributed run is refused with (issue #103, design.md D8).
E2E_COMMAND = "python scripts/run_tests.py --workers 1 test/e2e -o addopts="
#: The fake client's directory, beside the installed clone in the scenario's workspace (design.md D2, D8).
CLIENT_DIRECTORY = "client"


def pytest_cmdline_main(config: pytest.Config) -> None:
    """Makes an e2e run one process (design.md D8). Placeholder: changes nothing and lets pytest go on."""
    return None
