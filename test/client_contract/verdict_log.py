"""The client-contract suite's verdict lines (issue #99, design.md "Verdict lines"; AC-4.1, AC-4.2).

A scenario judges a design-note assumption from what its sessions showed and holds the result as a ``Verdict``.
``log_verdict`` logs it at INFO, through this module's logger, as one line: ``VERDICT_PREFIX`` followed by one
sorted-key JSON object of ``assumption``, ``signal``, ``verdict`` (``proven`` or ``refuted``), ``observed`` and the
``claude_code_version`` of the session's ``system/init`` event. The suite's ``log_cli`` settings print it in the job
log, where the wrapper's ``ci grep`` finds it by the prefix.

The verdict is computed from the observation alone (AC-4.2). What the plan relies on is the scenario's ``RELIED_ON``,
which ``expectation_problem`` compares a verdict against; a mismatch is a problem the scenario collects, never a change
to the verdict, so a rewritten ``RELIED_ON`` (AC-9.1) still logs ``refuted``.

Standard library and ``stream_reader`` only (imported by module name, as ``session_builder.py`` does); no ``assert``
(AC-4.1's rule over every module of ``test/client_contract/``).
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Mapping, Optional

import stream_reader

logger = logging.getLogger(name=__name__)

#: The fixed start of every verdict line, the text ``ci grep`` reads the job log for.
VERDICT_PREFIX = "CONTRACT-VERDICT "

# The verdict line's keys; the client version keeps the `system/init` key it is read from.
ASSUMPTION_KEY = "assumption"
SIGNAL_KEY = "signal"
VERDICT_KEY = "verdict"
OBSERVED_KEY = "observed"
VERSION_KEY = stream_reader.KEY_CLAUDE_CODE_VERSION

#: The two words a verdict is logged and relied on as.
PROVEN = "proven"
REFUTED = "refuted"
#: How a problem names an expectation that ``relied_on`` lacks.
NO_EXPECTATION = "no verdict"


@dataclass(frozen=True)
class Verdict:
    """One judged assumption: its id (``§2 Hook check`` or a design note §6 item), the signal it was judged by, whether
    the observation proved it, and the observed values (counts, booleans, categories, costs, token sums; never a
    payload value or a session id)."""

    assumption: str
    signal: str
    proven: bool
    observed: Mapping[str, Any]

    @property
    def pair(self) -> tuple[str, str]:
        """The (``assumption``, ``signal``) pair ``RELIED_ON`` is keyed by."""
        return (self.assumption, self.signal)

    @property
    def word(self) -> str:
        """``proven`` or ``refuted``, as the verdict line and ``RELIED_ON`` spell it."""
        return PROVEN if self.proven else REFUTED


def log_verdict(*, verdict: Verdict, init: Mapping[str, Any]) -> None:
    """Log ``verdict`` as one INFO verdict line, the client version taken from ``init``, the session's
    ``system/init`` event."""
    line = json.dumps(
        obj={
            ASSUMPTION_KEY: verdict.assumption,
            SIGNAL_KEY: verdict.signal,
            VERDICT_KEY: verdict.word,
            OBSERVED_KEY: dict(verdict.observed),
            VERSION_KEY: init[VERSION_KEY],
        },
        sort_keys=True,
    )
    logger.info("%s%s", VERDICT_PREFIX, line)


def expectation_problem(*, verdict: Verdict, relied_on: Mapping[tuple[str, str], str]) -> Optional[str]:
    """``None`` when ``verdict`` is what ``relied_on`` holds for its (``assumption``, ``signal``) pair; otherwise one
    problem naming the pair, the verdict and what the plan relies on (``no verdict`` when ``relied_on`` lacks the
    pair)."""
    expected = relied_on.get(verdict.pair)
    if expected == verdict.word:
        return None
    return (
        f"{verdict.assumption}, signal {verdict.signal}: judged {verdict.word}, "
        f"but the plan relies on {expected or NO_EXPECTATION}"
    )
