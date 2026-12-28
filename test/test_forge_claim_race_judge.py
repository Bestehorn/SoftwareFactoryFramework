"""How ``test/forge_gitlab/forge_claim_race.py`` judges a loser of the claim race, without a forge.

``_refusal_problem`` answers ``None`` for a claim refusal and a reason otherwise. A ``429`` the GitLab transport waited
out and retried (``Transport._wait``'s WARNING ``... answered 429; retry <n> of <m> in <s> seconds``) is no reason:
the request went on, and the claim decided the exit. A ``429`` the transport gave up on
(``Transport._retry_rate_limit``: ``... answered 429 on <n> attempts; the retries are spent``) is named as a rate
limit. The standard errors are those trunk CI run 52378112533 printed, where every loser was refused by the claim
after one retried ``GET /user``.

Run: ``python scripts/run_tests.py test/test_forge_claim_race_judge.py`` (no network, no credential).
"""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

FORGE_MODULE_PATH = Path(__file__).resolve().parent / "forge_gitlab" / "forge_claim_race.py"
FORGE_MODULE_NAME = "forge_claim_race_under_judgement"

ISSUE_IID = 3
HOLDER_INDEX = 2
LOSER_INDEX = 1
COMMAND = "issue start 3 --host forge-host-1 --run-id forge-run-1"
RATE_LIMIT_NAMED = "was rate-limited"

RETRIED_READ = "GET https://gitlab.com/api/v4/user answered 429; retry 1 of 5 in 49 seconds"
HELD_ELSEWHERE = (
    "issue #3 is held elsewhere: the claim label sff-claim-3 names host forge-host-2, run forge-run-2, not host "
    "forge-host-1, run forge-run-1: not claimed, nothing changed; retire it, only when it is abandoned, with "
    "`issue release 3 --claim-host forge-host-2`"
)
SPENT_RETRIES = (
    "GET https://gitlab.com/api/v4/user answered 429 on 6 attempts; the retries are spent: 429 Too Many Requests"
)


@dataclass(frozen=True)
class Invocation:
    """The two fields of a wrapper invocation that ``_refusal_problem`` reads."""

    returncode: int
    stderr: str


def _load_forge_module() -> ModuleType:
    """The claim-race module, loaded by path once per process; nothing in it runs at import."""
    loaded = sys.modules.get(FORGE_MODULE_NAME)
    if loaded is not None:
        return loaded
    spec = importlib.util.spec_from_file_location(name=FORGE_MODULE_NAME, location=FORGE_MODULE_PATH)
    assert spec is not None and spec.loader is not None, f"cannot load {FORGE_MODULE_PATH}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[FORGE_MODULE_NAME] = module
    spec.loader.exec_module(module=module)
    return module


def _judge(*, stderr: str) -> object:
    race = _load_forge_module()
    return race._refusal_problem(
        invocation=Invocation(returncode=race.WRAPPER_EXIT_REFUSED, stderr=stderr),
        claimer=race.Claimer(index=LOSER_INDEX),
        holder=race.Claimer(index=HOLDER_INDEX),
        iid=ISSUE_IID,
        command=COMMAND,
    )


def test_a_retried_rate_limit_before_the_claim_refusal_is_a_refusal() -> None:
    problem = _judge(stderr=f"{RETRIED_READ}\n{HELD_ELSEWHERE}")
    assert problem is None, f"a loser refused by the claim after a retried 429 was judged: {problem}"


def test_a_rate_limit_whose_retries_are_spent_is_named() -> None:
    problem = _judge(stderr=f"{RETRIED_READ}\n{SPENT_RETRIES}")
    assert isinstance(problem, str) and RATE_LIMIT_NAMED in problem, f"a spent rate limit was judged {problem!r}"


def test_a_retried_rate_limit_alone_is_no_refusal() -> None:
    problem = _judge(stderr=RETRIED_READ)
    assert isinstance(problem, str), "a standard error naming neither the holder nor the label passed as a refusal"
    assert RATE_LIMIT_NAMED not in problem, f"a retried 429 was named as the rate limit: {problem}"
