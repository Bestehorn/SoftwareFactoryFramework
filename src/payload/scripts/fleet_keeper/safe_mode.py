"""The keeper's safe mode (issue #107, design D9; AC-3.1, AC-3.3): when consecutive failing ticks enter it and
consecutive healthy ticks leave it.

``SafeMode(enter_after=..., leave_after=...)`` starts normal with both streaks zero. ``record(healthy=...)`` applies one
tick by design D9's table, and changes only what the tick's cell names:

=========  ==================================================  ==================================================
State      Healthy tick                                        Failing tick
=========  ==================================================  ==================================================
normal     failing streak reset                                failing streak + 1; at ``enter_after``, safe mode
                                                               with both streaks reset (AC-3.1)
safe       healthy streak + 1; at ``leave_after``, normal      healthy streak reset
           with both streaks reset (AC-3.3)
=========  ==================================================  ==================================================

So in normal mode the healthy streak stays zero, and in safe mode the failing streak stays zero. The thresholds are
the configuration's, one or more (design D4). What makes a tick failing is the loop's to judge (design D9); this
module only counts.

Standard library only, and pure (design § Components): the streaks live in memory, so a restarted keeper starts
outside safe mode and re-derives everything.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(init=False)
class SafeMode:
    """Whether the keeper is in safe mode (``active``), and the consecutive failing ticks of normal mode
    (``failing_streak``) and healthy ticks of safe mode (``healthy_streak``) that count towards a change."""

    enter_after: int
    leave_after: int
    active: bool
    failing_streak: int
    healthy_streak: int

    def __init__(self, *, enter_after: int, leave_after: int) -> None:
        self.enter_after = enter_after
        self.leave_after = leave_after
        self.active = False
        self.failing_streak = 0
        self.healthy_streak = 0

    def record(self, *, healthy: bool) -> None:
        """Apply one tick, healthy or failing, by the row of the current mode."""
        if self.active:
            self.record_safe(healthy=healthy)
        else:
            self.record_normal(healthy=healthy)

    def record_normal(self, *, healthy: bool) -> None:
        """Normal mode: a healthy tick resets the failing streak; a failing tick adds one to it and, at
        ``enter_after``, enters safe mode with both streaks reset (AC-3.1)."""
        if healthy:
            self.failing_streak = 0
            return
        self.failing_streak += 1
        if self.failing_streak >= self.enter_after:
            self.switch(active=True)

    def record_safe(self, *, healthy: bool) -> None:
        """Safe mode: a failing tick resets the healthy streak; a healthy tick adds one to it and, at ``leave_after``,
        leaves safe mode with both streaks reset (AC-3.3)."""
        if not healthy:
            self.healthy_streak = 0
            return
        self.healthy_streak += 1
        if self.healthy_streak >= self.leave_after:
            self.switch(active=False)

    def switch(self, *, active: bool) -> None:
        """Enter (`active` True) or leave safe mode, both streaks reset."""
        self.active = active
        self.failing_streak = 0
        self.healthy_streak = 0
