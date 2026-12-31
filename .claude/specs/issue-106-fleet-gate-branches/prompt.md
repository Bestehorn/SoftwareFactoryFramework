# Prompt — issue #106: give the gates a fleet mode and add a cooperative fleet stop gate

Source: GitHub issue #106 (child G1 of #89, milestone "M1 One headless worker on one Windows host"), derived without
an interview. Origin: human-request. Subject: product. Blocked-by: #104 (H1), closed, merged as 283b33a.

Type: FEATURE.
Tier: M. Three gates of the hook runtime gain fleet branches and one gate is new, with a design choice in what the
stop gate still allows.

## Goal

For a live fleet leg, `gate_reinject` and `gate_issue_loop` tell the leg to park at its waits and that the keeper, not
the leg, fast-forwards the checkout, and they ask for no watchdog. `gate_stop_failure` prints nothing and records; for a
keeper-owned run it still records the failure but writes no supervisor resume request, because the keeper resumes the
leg itself and two drivers must not resume one session. A new PreToolUse fleet stop gate refuses further tool calls
with "park now" while the keeper's stop file for the session exists, the cooperative stop channel. `gate_claim` stays
as it is: under Decision 11 the leg claims its own issue, so claim-check exits 0 as it does today.

## Scope (the ask)

1. Fleet-leg branches in `gate_reinject` and `gate_issue_loop` (issue AC-1, AC-4).
2. `gate_stop_failure` records but writes no resume request for a keeper-owned run (issue AC-2).
3. A new PreToolUse gate `src/hooks/gate_fleet_stop.py` on the keeper's stop file (issue AC-3).
4. Every gate decides as today when no fleet ownership record names the session (issue AC-5).
5. Tests: extend `src/hooks/tests/test_reinject.py` and `src/hooks/tests/test_stop_gates.py`; add
   `src/hooks/tests/test_fleet_gates.py`.

## Out of scope

`gate_claim` (Decision 11). The keeper, which writes the heartbeat, the ownership records and the stop file (K1 #107,
K2 #110, K6 #117). The leg's command texts (G2 #108). The supervisor (`/supervise` stays for desktop sessions). The
sanctioned-move precondition text (#92).

## Integration points

- `src/hooks/gate_reinject.py` `run`: the injected texts (`wait-landed`, `merge --ff-only`, the CronCreate watchdog).
- `src/hooks/gate_issue_loop.py` `CONTRACT_TEXT`, `_contract_message`, `_freshness_message`, `_landed_message`,
  `_handoff_message`, `_brake_message`: the refusal texts.
- `src/hooks/gate_stop_failure.py` `run`: `stop_failure.json` and the `.resume-requests/<run-id>.json` request.
- `src/hooks/gate_fleet_stop.py` (new): the PreToolUse fleet stop gate.
- `src/hooks/hooklib.py`: #104's `fleet_ownership`, `fleet_stop_path`, `Context.host_root`.

## Tests

Each acceptance criterion and unchanged-behaviour clause is pinned by a test under `src/hooks/tests/`. End-to-end: the
issue names K6's stop-park-resume scenario in F6's e2e job (#103, built on another branch) and X3; this change's own
check is the dispatcher-level suite in CI's `verify` job, and those scenarios are residuals for their issues.

## Sources

`docs/reports/fleet-keeper-design-2026-12-04.md` §5.5, §5.2, §3 "Stopping a leg", §3 "A framework upgrade", §3 "API
errors and outages"; `docs/reports/fleet-implementation-plan-2026-12-20.md` §5 G1.
