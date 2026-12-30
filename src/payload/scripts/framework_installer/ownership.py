"""The installer engine's ownership classes (issue #170, design D1, D2): the six values the lock records for a
framework file, and the four a release's layout row may give.

* ``managed``: replaced when unchanged since install, left to the update run's merge when changed (AC-2.1, AC-2.2);
* ``merged``: three-way merged by ``apply`` (AC-3.2);
* ``structured``: one of D3's three files, whose entries the framework owns, never given by a row (D3, D4);
* ``seeded``: written only when no file is at its path (AC-5.1);
* ``project``: the project's own, recorded by ``own`` alone and never given by a row (AC-5.2, AC-5.3);
* ``tolerant``: a Kiro agent descriptor whose in-place rewrite ``apply`` undoes when its backup matches (AC-6.1).

A row without a ``class`` member gives ``CLASS_MANAGED``, and so does a locked path the lock records no class for
(UB-3). Pure: names only, no process, no file. Standard library only.
"""

from __future__ import annotations

from typing import FrozenSet

# --- The classes (design D1) ----------------------------------------------------------------------------------------
CLASS_MANAGED = "managed"
CLASS_MERGED = "merged"
CLASS_STRUCTURED = "structured"
CLASS_SEEDED = "seeded"
CLASS_PROJECT = "project"
CLASS_TOLERANT = "tolerant"
#: Every class the lock may record (D1, AC-1.5).
CLASSES: FrozenSet[str] = frozenset(
    {CLASS_MANAGED, CLASS_MERGED, CLASS_STRUCTURED, CLASS_SEEDED, CLASS_PROJECT, CLASS_TOLERANT}
)
#: The classes a layout row may give (D2): `structured` comes from the layout's `structured` member, `project` from
#: `own`.
ROW_CLASSES: FrozenSet[str] = frozenset({CLASS_MANAGED, CLASS_MERGED, CLASS_SEEDED, CLASS_TOLERANT})
