"""The interpreter options the keeper passes to every Python child it starts (issue #107, design D11).

``TEST_MARKER_OPTION`` is the keeper's own copy of the wrappers' test marker: the interpreter option
``-X sff_test_marker``, which CPython maps to ``True`` in ``sys._xoptions``. Each wrapper family defines its own
(``github_api/commands/_common.py`` and ``gitlab_api/commands/_common.py``, both ``TEST_MARKER_OPTION``) and the keeper
imports neither, because a GitLab-only copy installs no ``github_api`` (design D11); a unit test pins the three equal.

``marker_options()`` answers ``("-X", TEST_MARKER_OPTION)`` while this interpreter holds the marker, read from
``sys._xoptions`` each time it is called, and an empty tuple otherwise; an interpreter without ``sys._xoptions`` holds
no marker. The forge client and the delegation put these options between ``sys.executable`` and the script they run,
so under the e2e and forge suites a project's wrapper serves only a throwaway repository and a delegated copy keeps
the marker (design D6, D11). Standard library only.
"""

from __future__ import annotations

import sys
from typing import Tuple

#: The wrappers' test marker, the value each family's ``commands/_common.py`` assigns to its ``TEST_MARKER_OPTION``.
TEST_MARKER_OPTION = "sff_test_marker"
#: The interpreter flag that sets an implementation-specific option (``python -X <option>``).
INTERPRETER_OPTION_FLAG = "-X"
#: The attribute of ``sys`` that holds the ``-X`` options; CPython defines it, so it is read with a default.
XOPTIONS_ATTRIBUTE = "_xoptions"


def marker_options() -> Tuple[str, ...]:
    """``("-X", TEST_MARKER_OPTION)`` while ``sys._xoptions`` holds the marker, read now; otherwise ``()``."""
    if TEST_MARKER_OPTION in getattr(sys, XOPTIONS_ATTRIBUTE, {}):
        return (INTERPRETER_OPTION_FLAG, TEST_MARKER_OPTION)
    return ()
