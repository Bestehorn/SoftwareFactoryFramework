"""The client-contract suite's hook payload recorder (issue #99, design.md "The capture hook and the shapes",
"Collection"; AC-5.2, AC-5.4, AC-6.3).

``settings_writer.write_settings(capture=(capture_hook, capture_file))`` registers this file for ``SessionStart``,
``PreToolUse``, ``Stop`` and ``StopFailure``: the client starts it as ``<python> -I capture_hook.py <capture_file>``
with the hook payload JSON on standard input. ``main`` appends one JSON object, one line, to ``<capture_file>``,
creating the file on its first record:

- ``hook_event_name`` and ``session_id``, copied from the payload (null when the payload lacks one);
- ``shape``, the payload's shape (``payload_shapes.shape_of`` with nothing flattened);
- ``marker``, the value of ``SFF_CONTRACT_MARKER`` in this process's environment, or null.

Nothing else of the payload is written. The record carries no ``type``, so ``stream_reader.kind_of`` names its kind by
its ``hook_event_name`` and ``stream_reader.read_events`` reads the file back. ``main`` prints nothing on standard
output and returns 0 whatever happens: output or a blocking exit would be a hook decision, and a Stop decision would
hold the turn the stop-gate scenario judges. A payload that is no JSON object, a missing capture path or a failed write
is logged on standard error and no record is written, so the scenario that reads the file sees the record missing.

``-I`` keeps this file's directory off ``sys.path``, so ``payload_shapes.py``, which defines the record's keys and the
marker's name, is loaded by path from this file's directory under ``payload_shapes``, as ``conftest.py``
``_load_by_path`` loads its modules. Standard library otherwise; importing this file loads nothing and writes nothing.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Optional, Sequence, Tuple

logger = logging.getLogger(name=__name__)

#: The shapes helper beside this file, and the ``sys.modules`` key it is loaded under (design "Collection").
PAYLOAD_SHAPES_MODULE = "payload_shapes"
PAYLOAD_SHAPES_PATH = Path(__file__).resolve().parent / f"{PAYLOAD_SHAPES_MODULE}.py"
#: ``shape_of`` flattens no key of a hook payload (design "The capture hook and the shapes").
NOT_NESTED: Tuple[str, ...] = ()
#: The one argument: the capture file the record is appended to.
ARGUMENT_COUNT = 1
TEXT_ENCODING = "utf-8"
LINE_END = "\n"
#: The hook's one exit code, recorded or not: it never blocks or fails its event.
EXIT_CODE = 0
LOG_FORMAT = "capture_hook %(levelname)s: %(message)s"

#: The ``details`` keys of a ``CaptureError``.
DETAIL_ARGUMENTS = "arguments"
DETAIL_PAYLOAD_TYPE = "payload_type"


class CaptureError(ValueError):
    """A capture the hook cannot make: no single capture-file argument, a payload that is no JSON object; ``details``
    carries structured context, if any."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.details = details


def _load_payload_shapes() -> ModuleType:
    """``payload_shapes.py``, loaded by path under ``payload_shapes`` and reused while ``sys.modules`` holds an entry
    under that name whose ``__file__`` resolves to it; it is registered there before it runs and taken off again when
    it raises. A file that cannot be loaded raises ``ImportError``."""
    loaded = sys.modules.get(PAYLOAD_SHAPES_MODULE)
    if loaded is not None and Path(str(loaded.__file__)).resolve() == PAYLOAD_SHAPES_PATH:
        return loaded
    spec = importlib.util.spec_from_file_location(name=PAYLOAD_SHAPES_MODULE, location=PAYLOAD_SHAPES_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(
            f"The capture hook's shapes module {PAYLOAD_SHAPES_PATH} cannot be loaded",
            name=PAYLOAD_SHAPES_MODULE,
            path=str(PAYLOAD_SHAPES_PATH),
        )
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[PAYLOAD_SHAPES_MODULE] = module
    try:
        spec.loader.exec_module(module=module)
    except BaseException:
        sys.modules.pop(PAYLOAD_SHAPES_MODULE, None)
        raise
    return module


def _capture_file(*, arguments: Sequence[str]) -> Path:
    """The capture file ``arguments`` names, its one element; any other count raises ``CaptureError``."""
    if len(arguments) != ARGUMENT_COUNT:
        raise CaptureError(
            message=f"The capture hook takes exactly {ARGUMENT_COUNT} argument, the capture file; it got "
            f"{len(arguments)}",
            details={DETAIL_ARGUMENTS: len(arguments)},
        )
    return Path(arguments[0])


def _payload(*, data: bytes) -> Dict[str, Any]:
    """The hook payload ``data`` holds, parsed (the JSON parser detects its UTF-8); data that is no JSON object raises
    ``CaptureError``, naming the parse error or the type, never a payload value."""
    try:
        payload = json.loads(s=data)
    except ValueError as exc:
        raise CaptureError(message=f"The hook payload is not JSON: {type(exc).__name__}") from exc
    if not isinstance(payload, dict):
        payload_type = type(payload).__name__
        raise CaptureError(
            message=f"The hook payload is a {payload_type}, not a JSON object",
            details={DETAIL_PAYLOAD_TYPE: payload_type},
        )
    return payload


def _record(*, payload: Dict[str, Any], shapes: ModuleType) -> Dict[str, Any]:
    """The capture record of ``payload``: its ``hook_event_name`` and ``session_id``, its shape with nothing
    flattened, and the ``SFF_CONTRACT_MARKER`` value of this process's environment, or null."""
    return {
        shapes.RECORD_HOOK_EVENT_NAME: payload.get(shapes.RECORD_HOOK_EVENT_NAME),
        shapes.RECORD_SESSION_ID: payload.get(shapes.RECORD_SESSION_ID),
        shapes.RECORD_SHAPE: shapes.shape_of(document=payload, nested=NOT_NESTED),
        shapes.RECORD_MARKER: os.environ.get(shapes.MARKER_VARIABLE),
    }


def _append(*, path: Path, record: Dict[str, Any]) -> None:
    """Appends ``record`` to ``path`` as one JSON line in one write, creating the file when it does not exist."""
    line = (json.dumps(obj=record, sort_keys=True) + LINE_END).encode(encoding=TEXT_ENCODING)
    with path.open(mode="ab") as stream:
        stream.write(line)


def _standard_input() -> bytes:
    """Everything on standard input, as bytes; a process with no standard input raises ``CaptureError``."""
    if sys.stdin is None:
        raise CaptureError(message="The capture hook has no standard input to read a payload from")
    return sys.stdin.buffer.read()


def main() -> int:
    """Records the hook payload on standard input in the capture file the one argument names (module docstring);
    returns 0 whether it recorded or, having logged why on standard error, did not."""
    try:
        capture_file = _capture_file(arguments=sys.argv[1:])
        payload = _payload(data=_standard_input())
        shapes = _load_payload_shapes()
        _append(path=capture_file, record=_record(payload=payload, shapes=shapes))
    except (ValueError, ImportError, OSError) as exc:
        # ValueError covers CaptureError and payload_shapes.ShapeError.
        logger.error("No capture record was written: %s", exc)
    return EXIT_CODE


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format=LOG_FORMAT, stream=sys.stderr)
    sys.exit(main())
