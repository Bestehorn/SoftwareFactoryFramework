"""Release skew: the newest copy of the framework is the keeper (issue #107, AC-1.4, AC-1.5, design D6).

A copy is a framework root whose ``scripts`` directory holds ``fleet.py``. ``copy_of(root=...)`` answers its ``Copy``
(``root``, ``scripts_dir``, ``release``), or None when ``<root>/scripts/fleet.py`` is not a file. ``release`` is the
greatest ``hooklib.release_tag_key`` of the tag of each host's marker (``hooklib.local_marker`` and
``hooklib.marker_tag`` over ``hooklib.HOSTS``, the Claude and the Kiro ``FRAMEWORK_COMMIT``) that names a release, and
None when neither does, as ``framework_update_check.installed_tag`` takes the greater marker. Reading a copy reads its
two marker files and nothing else.

``highest(own=..., candidates=...)`` orders the copies by release, a copy without one lowest, and answers ``own``
whenever its release ties the highest, so a keeper defers only to a strictly newer copy; among candidates that tie
the first is kept. The own copy is ``copy_of`` of the running script's copy root; the candidates are the copies of the
available registered projects' framework roots (design D6, D14 step 4).

``delegate(copy=..., argv=...)`` runs the chosen copy's ``scripts/fleet.py`` with this interpreter, the test marker
options of ``interpreter.marker_options`` (so a delegated run under the e2e and forge suites keeps the marker, which
the copy reads from its own ``sys._xoptions``), ``--delegated`` and `argv`, with the standard streams and the working
directory inherited and no shell, waits for it and answers its exit code. Once ``Popen`` has
returned, and while it waits, it ignores SIGINT and, where ``signal`` defines it, SIGBREAK, because the child shares
the console and receives them itself; on POSIX it forwards SIGTERM to the child with ``Popen.send_signal`` ("On
Windows, SIGTERM is an alias for terminate()", docs.python.org/3.9/library/subprocess.html, so it is not forwarded
there). The handlers are changed only after ``Popen`` returned, so the child never inherits an ignored signal, and
each handler it replaced is back once it returns; a handler that was not installed from Python, which
``signal.getsignal`` answers as None and ``signal.signal`` does not accept, comes back as ``signal.SIG_DFL``. The
delegating process takes no lock and writes nothing; a ``--delegated`` run never delegates (design D6), which the
start-up that calls this module decides.

``hooklib`` is imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path``
before it imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import logging
import os
import signal
import subprocess  # nosec B404  # this interpreter running a copy's fleet.py, a fixed argv list, never a shell
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import FrameType
from typing import Any, Callable, Iterable, Iterator, List, Optional, Sequence, Tuple, Union

import hooklib
from fleet_keeper import interpreter

logger = logging.getLogger(name=__name__)

#: A release: ``hooklib.release_tag_key`` of a release tag, ``(year, month, day, N)``.
Release = Tuple[int, ...]
#: What ``signal.signal`` and ``signal.getsignal`` answer for a handler (typeshed's ``signal._HANDLER``).
SignalHandler = Union[Callable[[int, Optional[FrameType]], Any], int, signal.Handlers, None]

# --- A copy (design D6) ---------------------------------------------------------------------------------------------
#: The copy's scripts directory under its root, and the keeper's entry script in it.
SCRIPTS_DIRNAME = "scripts"
FLEET_SCRIPT = "fleet.py"
#: The hidden option that marks a delegated run, which never delegates again (design D6, D14).
DELEGATED_OPTION = "--delegated"

# --- The signals of a delegation (design D6) ------------------------------------------------------------------------
#: The signals the delegating process ignores while the copy runs, where ``signal`` defines them.
IGNORED_SIGNAL_NAMES: Tuple[str, ...] = ("SIGINT", "SIGBREAK")
#: The ``os.name`` on which SIGTERM is forwarded to the copy.
FORWARDING_OS_NAME = "posix"

# --- Messages -------------------------------------------------------------------------------------------------------
LOG_DELEGATING = "delegating to the newer copy %s (release %s); this copy's release is older"


@dataclass(frozen=True)
class Copy:
    """A copy of the framework that holds the keeper: its root, its ``scripts`` directory and its release, None when
    neither marker names a release tag (design D6)."""

    root: Path
    scripts_dir: Path
    release: Optional[Release]

    @property
    def script(self) -> Path:
        """``<scripts_dir>/fleet.py``, the copy's keeper entry script."""
        return self.scripts_dir / FLEET_SCRIPT


def marker_release(*, root: Path, host: Any) -> Optional[Release]:
    """``hooklib.release_tag_key`` of the tag of `host`'s marker in the copy `root`; None when the marker is absent or
    its tag field names no release tag."""
    line = hooklib.local_marker(project_dir=root, host=host)
    key: Optional[Release] = hooklib.release_tag_key(tag=hooklib.marker_tag(line=line))
    return key


def copy_of(*, root: Path) -> Optional[Copy]:
    """The ``Copy`` of `root` when ``<root>/scripts/fleet.py`` is a file, else None; its release is the greatest of
    the hosts' marker releases, None when neither marker names one (design D6)."""
    scripts_dir = root / SCRIPTS_DIRNAME
    if not (scripts_dir / FLEET_SCRIPT).is_file():
        return None
    releases = [key for key in (marker_release(root=root, host=host) for host in hooklib.HOSTS) if key is not None]
    return Copy(root=root, scripts_dir=scripts_dir, release=max(releases) if releases else None)


def release_order(*, copy: Copy) -> Tuple[bool, Release]:
    """The order of `copy` among copies: by its release, a copy without one lowest."""
    return (copy.release is not None, copy.release or ())


def highest(*, own: Copy, candidates: Iterable[Copy]) -> Copy:
    """The copy of the highest release among `own` and `candidates`, a copy without one lowest; `own` whenever its
    release ties the highest, otherwise the first candidate of the highest release (design D6)."""
    chosen = own
    for candidate in candidates:
        if release_order(copy=candidate) > release_order(copy=chosen):
            chosen = candidate
    return chosen


def delegation_argv(*, copy: Copy, argv: Sequence[str]) -> List[str]:
    """``[sys.executable, *marker_options(), <copy>/scripts/fleet.py, "--delegated", *argv]`` (design D6)."""
    return [sys.executable, *interpreter.marker_options(), str(copy.script), DELEGATED_OPTION, *argv]


def defined_signals(*, names: Sequence[str]) -> Tuple[int, ...]:
    """The numbers of the signals of `names` that this platform's ``signal`` defines, in the order of `names`."""
    return tuple(int(getattr(signal, name)) for name in names if hasattr(signal, name))


def forwarder(*, process: subprocess.Popen[bytes]) -> Callable[[int, Optional[FrameType]], None]:
    """A signal handler that sends the signal it receives on to `process` with ``Popen.send_signal``, which does
    nothing once the process has been reaped."""

    def forward(signum: int, frame: Optional[FrameType]) -> None:
        process.send_signal(sig=signum)

    return forward


def restore_handler(*, signum: int, handler: SignalHandler) -> None:
    """`handler` installed again for `signum`; ``signal.SIG_DFL`` for None, a handler not installed from Python."""
    signal.signal(signum, signal.SIG_DFL if handler is None else handler)  # signal.signal takes both positionally


@contextmanager
def handed_over(*, process: subprocess.Popen[bytes]) -> Iterator[None]:
    """While the body runs: SIGINT and SIGBREAK (where defined) ignored and, on POSIX, SIGTERM forwarded to `process`;
    afterwards each handler replaced is installed again, the last replaced first (design D6)."""
    replaced: List[Tuple[int, SignalHandler]] = []
    try:
        for signum in defined_signals(names=IGNORED_SIGNAL_NAMES):
            replaced.append((signum, signal.signal(signum, signal.SIG_IGN)))
        if os.name == FORWARDING_OS_NAME:
            terminate = int(signal.SIGTERM)
            replaced.append((terminate, signal.signal(terminate, forwarder(process=process))))
        yield
    finally:
        for signum, handler in reversed(replaced):
            restore_handler(signum=signum, handler=handler)


def delegate(*, copy: Copy, argv: Sequence[str]) -> int:
    """Run `copy`'s ``scripts/fleet.py`` with ``--delegated`` and `argv`, standard streams inherited, wait for it with
    SIGINT and SIGBREAK ignored and SIGTERM forwarded on POSIX, and answer its exit code (design D6). The handlers
    replaced are back once it returns; an ``OSError`` of ``Popen`` propagates."""
    logger.warning(LOG_DELEGATING, copy.script, copy.release)
    process = subprocess.Popen(args=delegation_argv(copy=copy, argv=argv))  # nosec B603  # fixed argv list, no shell
    with handed_over(process=process):
        return process.wait()
