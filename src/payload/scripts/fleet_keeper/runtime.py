"""The WorkerRuntime interface: how the keeper drives one client's headless legs (issue #107, AC-5.6, design D13).

``WorkerRuntime`` (abstract, ``CLIENT``, the client it drives) is the keeper's need 3 of the fleet keeper report's §8:
start a leg, resume it, read its stream and prove its hooks ran. A subclass defines every method below and is built
with no argument; one that leaves any of them undefined cannot be built, ``abc`` raising a ``TypeError`` that names the
method (P-5.6).

* ``start_command(*, project, issue, session_id, stream_path)``: the ``adapter.LegCommand`` that starts a leg on the
  issue numbered ``issue`` in the checkout ``project``, under ``session_id``, streaming into ``stream_path``.
* ``resume_command(*, project, session_id, event, stream_path)``: the ``LegCommand`` that resumes the leg of
  ``session_id`` on ``event``, the reason it resumes as the stage resuming it names it.
* ``read_result(*, exit_code, stream_path)``: the ``LegResult`` of an exited leg, read from its stream.
* ``hooks_live(*, project, session_id)``: whether the leg's hooks left their side effect in ``project``, the proof the
  report names in place of the client's own stream events.

``LegResult(error_category, usage, model, client_version)``: the error class of the leg's end (None when it ended
without one), its usage as the stream reports it, the model and the client version the stream names (None where it
names none).

The runtimes are the modules of ``fleet_keeper.runtimes``, found by ``discovery.discover`` with
``check_runtime_module``, D2's contract: ``CLIENT`` a non-empty string and ``RUNTIME`` a concrete subclass of
``WorkerRuntime``. The check answers the key ``(CLIENT,)`` and raises a ``KeeperError`` naming the module and the
member it misses, through the member checks of ``adapter``. K1 ships the package with no runtime; K2 #110 adds the
first. Standard library only, Python 3.9.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import ClassVar, Mapping, Optional, Tuple

from fleet_keeper.adapter import LegCommand, class_member, owner_name, required_member, text_member

# --- D2's runtime contract --------------------------------------------------------------------------------------------
MEMBER_CLIENT = "CLIENT"
MEMBER_RUNTIME = "RUNTIME"


@dataclass(frozen=True)
class LegResult:
    """What an exited leg's stream says (design D13): its error class (None: none), its usage, its model and its
    client's version (None where the stream names none)."""

    error_category: Optional[str]
    usage: Mapping[str, object]
    model: Optional[str]
    client_version: Optional[str]


class WorkerRuntime(ABC):
    """How the keeper drives the legs of the client ``CLIENT`` (design D13). A subclass defines every method and is
    built with no argument."""

    CLIENT: ClassVar[str]

    @abstractmethod
    def start_command(self, *, project: Path, issue: int, session_id: str, stream_path: Path) -> LegCommand:
        """The command that starts a leg on the issue `issue` in `project`, under `session_id`, streaming into
        `stream_path`."""

    @abstractmethod
    def resume_command(self, *, project: Path, session_id: str, event: str, stream_path: Path) -> LegCommand:
        """The command that resumes the leg of `session_id` in `project` on `event`, streaming into `stream_path`."""

    @abstractmethod
    def read_result(self, *, exit_code: int, stream_path: Path) -> LegResult:
        """The result of a leg that exited with `exit_code`, read from its stream `stream_path`."""

    @abstractmethod
    def hooks_live(self, *, project: Path, session_id: str) -> bool:
        """Whether the hooks of the leg of `session_id` left their side effect in `project`."""


def check_runtime_module(*, module: ModuleType) -> Tuple[str, ...]:
    """D2's runtime contract: `module`'s ``CLIENT`` is a non-empty string and its ``RUNTIME`` a concrete
    ``WorkerRuntime``. Answers ``(CLIENT,)``; raises ``KeeperError`` naming the module and the member it misses."""
    client = text_member(
        owner=owner_name(module=module),
        member=MEMBER_CLIENT,
        value=required_member(module=module, member=MEMBER_CLIENT),
    )
    class_member(module=module, member=MEMBER_RUNTIME, base=WorkerRuntime)
    return (client,)
