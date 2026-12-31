"""The keeper's cadence (issue #107, design D7; AC-2.1, AC-2.3): when the next tick is due and whether it is a forge
pass.

``next_tick`` answers design D7's table for the loop's state at ``now``, both start times None before the first tick:

* no tick yet, or a leg exit pending: due, and a forge pass (AC-2.2, AC-2.3);
* ``TICK_INTERVAL_SECONDS`` or more since the last tick started: due (AC-2.1), and a forge pass when
  ``FORGE_PASS_INTERVAL_SECONDS`` or more have passed since the last forge pass started, or none has started (AC-2.3);
* otherwise: not due, and ``wait_seconds`` is the rest of the interval since the last tick started.

A due tick waits nothing, so its ``wait_seconds`` is zero. Every time is a reading of one monotonic clock, in seconds.

Standard library only, and pure (design § Components): ``next_tick`` reads no clock, holds no state and touches no
file; the loop passes it every input and keeps the start times itself.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

#: A tick starts every minute, measured from the start of the previous tick (AC-2.1).
TICK_INTERVAL_SECONDS = 60
#: A tick five minutes or more after the previous forge pass started is a forge pass (AC-2.3).
FORGE_PASS_INTERVAL_SECONDS = 300
#: What a due tick waits before it starts.
NO_WAIT_SECONDS = 0.0


@dataclass(frozen=True)
class TickDecision:
    """The answer of ``next_tick``: whether a tick is due now, whether it is a forge pass, and how long the loop waits
    before it asks again when it is not due."""

    due: bool
    forge_pass: bool
    wait_seconds: float


def forge_pass_due(*, now: float, last_forge_pass_started: Optional[float]) -> bool:
    """Whether a tick starting at `now` is a forge pass by the interval: no forge pass has started, or
    ``FORGE_PASS_INTERVAL_SECONDS`` or more have passed since the last one started (AC-2.3)."""
    if last_forge_pass_started is None:
        return True
    return now - last_forge_pass_started >= FORGE_PASS_INTERVAL_SECONDS


def next_tick(
    *,
    now: float,
    last_tick_started: Optional[float],
    last_forge_pass_started: Optional[float],
    exit_pending: bool,
) -> TickDecision:
    """Design D7's table at `now`: the first tick and a tick with a leg exit pending are due forge passes; a tick an
    interval after the last start is due, and a forge pass when `forge_pass_due` says so; otherwise the tick is not
    due and waits the rest of the interval."""
    if last_tick_started is None or exit_pending:
        return TickDecision(due=True, forge_pass=True, wait_seconds=NO_WAIT_SECONDS)
    elapsed = now - last_tick_started
    if elapsed >= TICK_INTERVAL_SECONDS:
        return TickDecision(
            due=True,
            forge_pass=forge_pass_due(now=now, last_forge_pass_started=last_forge_pass_started),
            wait_seconds=NO_WAIT_SECONDS,
        )
    return TickDecision(due=False, forge_pass=False, wait_seconds=TICK_INTERVAL_SECONDS - elapsed)
