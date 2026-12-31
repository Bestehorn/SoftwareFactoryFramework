"""The keeper's liveness and its status snapshot (issue #107, AC-2.7, design D14 and D15).

``liveness(heartbeat=..., status=..., now=...)`` answers what ``fleet.py status`` reports as the keeper's state, by the
rules the gates apply to the heartbeat (``hooklib.fleet_ownership``, checks 8 and 9 of #104 design D2):

* ``running``: ``heartbeat``, the parsed heartbeat file, is a JSON object whose ``hooklib.FLEET_HEARTBEAT_FIELDS``
  (``keeper_id``, ``beat_at``) are non-empty strings, and whose ``beat_at``, stripped of surrounding whitespace as the
  gates strip it, parses with ``hooklib.HEARTBEAT_FORMAT`` as UTC and lies within
  ``hooklib.FLEET_HEARTBEAT_STALE_SECONDS`` of ``now`` (seconds since the epoch) either way; other members are ignored;
* ``stale``: any other heartbeat, a content that is not a JSON object included;
* ``stopped``: no heartbeat (``heartbeat`` None) and a snapshot whose ``mode`` is ``stopped``;
* ``absent``: no heartbeat and no snapshot, or a snapshot in another mode.

The heartbeat decides whenever there is one, so a beat beside a ``stopped`` snapshot is ``running`` or ``stale``.

``write_status(path=..., status=...)`` writes the status snapshot of design D15 (``fleet/host/status.json``, built by
``paths.HostPaths.status``) as JSON with ``hooklib.write_json_atomic``, a temporary file beside it replacing it, and
answers True; it answers False when the write fails with ``OSError`` (a non-empty directory at ``path`` among them,
``os.replace`` refusing it), logging the path. ``read_status(path=...)`` answers the snapshot as written: the JSON
object the file holds, or None when the file is absent, cannot be read (logged) or holds no JSON object.

Nothing here builds the snapshot's members; the keeper writes them (design D15's table). ``hooklib`` is imported by
name, as ``paths`` imports it: the keeper's entry script places the hooks directory of its own copy on ``sys.path``
before it imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple

import hooklib

logger = logging.getLogger(name=__name__)

# --- The snapshot's mode (design D15) -------------------------------------------------------------------------------
FIELD_MODE = "mode"
MODE_RUNNING = "running"
MODE_SAFE = "safe"
MODE_STOPPED = "stopped"
MODES: Tuple[str, ...] = (MODE_RUNNING, MODE_SAFE, MODE_STOPPED)

# --- The answers of ``liveness`` (design D14) -----------------------------------------------------------------------
LIVENESS_RUNNING = "running"
LIVENESS_STALE = "stale"
LIVENESS_STOPPED = "stopped"
LIVENESS_ABSENT = "absent"
LIVENESS_ANSWERS: Tuple[str, ...] = (LIVENESS_RUNNING, LIVENESS_STALE, LIVENESS_STOPPED, LIVENESS_ABSENT)

#: The encoding the snapshot is read in: ``hooklib.write_json_atomic`` writes UTF-8.
TEXT_ENCODING = "utf-8"

# --- Messages -------------------------------------------------------------------------------------------------------
LOG_NOT_WRITTEN = "status snapshot %s not written"
LOG_NOT_READ = "status snapshot %s not read: %s"


def beat_is_live(*, heartbeat: object, now: float) -> bool:
    """`heartbeat` is a JSON object whose ``hooklib.FLEET_HEARTBEAT_FIELDS`` are non-empty strings and whose
    ``beat_at``, stripped, parses with ``hooklib.HEARTBEAT_FORMAT`` as UTC within
    ``hooklib.FLEET_HEARTBEAT_STALE_SECONDS`` of `now` either way (the gates' checks 8 and 9)."""
    if not isinstance(heartbeat, dict):
        return False
    values = [heartbeat.get(name) for name in hooklib.FLEET_HEARTBEAT_FIELDS]
    if not all(isinstance(value, str) and value for value in values):
        return False
    stamp = heartbeat[hooklib.FLEET_FIELD_BEAT_AT].strip()
    try:
        beat = datetime.strptime(stamp, hooklib.HEARTBEAT_FORMAT)  # strptime takes its arguments positionally
    except ValueError:
        return False
    beat_at = beat.replace(tzinfo=timezone.utc).timestamp()
    return abs(now - beat_at) <= hooklib.FLEET_HEARTBEAT_STALE_SECONDS


def liveness(*, heartbeat: object, status: Optional[Mapping[str, Any]], now: float) -> str:
    """``running`` or ``stale`` for a heartbeat (`heartbeat` not None) by ``beat_is_live``; with none, ``stopped``
    when the snapshot `status` is in ``mode: stopped``, else ``absent`` (design D14)."""
    if heartbeat is not None:
        return LIVENESS_RUNNING if beat_is_live(heartbeat=heartbeat, now=now) else LIVENESS_STALE
    if status is not None and status.get(FIELD_MODE) == MODE_STOPPED:
        return LIVENESS_STOPPED
    return LIVENESS_ABSENT


def write_status(*, path: Path, status: Dict[str, Any]) -> bool:
    """The snapshot `status` written to `path` as JSON with ``hooklib.write_json_atomic``: True once written, False
    when the write fails with ``OSError`` (design D15)."""
    written: bool = hooklib.write_json_atomic(path=path, data=status)
    if not written:
        logger.warning(LOG_NOT_WRITTEN, path)
    return written


def read_status(*, path: Path) -> Optional[Dict[str, Any]]:
    """The JSON object `path` holds, the snapshot as written; None when the file is absent, cannot be read or decoded
    (logged), or holds no JSON object (design D15)."""
    try:
        text = path.read_text(encoding=TEXT_ENCODING)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        logger.warning(LOG_NOT_READ, path, type(error).__name__)
        return None
    try:
        data = json.loads(s=text)
    except (ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None
