# Prompts — issue #106

## 2026-12-30 — the session prompt

The operator invoked `/auto-work` to work the open-issue backlog autonomously. The issue-work orchestrator picked
#106 and derived `prompt.md` from the issue body. No interview took place.

## 2026-12-30 — the driving prompt (issue #106 body, verbatim)

> Origin: human-request / Subject: product / Tier: M — three gates of the hook runtime gain fleet branches and one gate
> is new, with a design choice in what the stop gate still allows / Parent: #89 / Blocked-by: #104 (H1, now CLOSED,
> merged as 283b33a).
>
> Ask: For a live fleet leg, gate_reinject and gate_issue_loop tell the leg to park at its waits and that the keeper,
> not the leg, fast-forwards the checkout, and they ask for no watchdog. gate_stop_failure prints nothing and records;
> for a keeper-owned run it still records the failure but writes no supervisor resume request, because the keeper
> resumes the leg itself and two drivers must not resume one session. A new PreToolUse fleet stop gate refuses further
> tool calls with 'park now' while the keeper's stop file for the session exists, the cooperative stop channel.
> gate_claim stays as it is: under Decision 11 the leg claims its own issue, so claim-check exits 0 as it does today.
>
> Where: `src/hooks/gate_reinject.py` `run` (the injected texts: `wait-landed`, `merge --ff-only`, the CronCreate
> watchdog); `src/hooks/gate_issue_loop.py` `CONTRACT_TEXT`, `_contract_message`, `_freshness_message`,
> `_landed_message`, `_handoff_message`, `_brake_message` (the refusal texts); `src/hooks/gate_stop_failure.py` `run`
> (`stop_failure.json` and the `.resume-requests/<run-id>.json` resume request); `src/hooks/gate_fleet_stop.py` (new,
> the PreToolUse fleet stop gate); tests `src/hooks/tests/test_reinject.py`, `src/hooks/tests/test_stop_gates.py`,
> `src/hooks/tests/test_fleet_gates.py` (new).
>
> Draft ACs:
> - AC-1 While a run is a live fleet leg, no text that gate_reinject or gate_issue_loop injects or refuses with shall
>   contain `wait-landed`, `CronCreate` or `merge --ff-only`, as a test asserts.
> - AC-2 While a keeper's ownership record names the session, gate_stop_failure shall record the failure in the run's
>   stop_failure.json and write no supervisor resume request.
> - AC-3 While the stop file for a fleet session exists, the fleet stop gate shall refuse every tool call except
>   writing the run's own state file and the commit and push of its issue branch, with a reason that tells the leg to
>   park on drain.
> - AC-4 When the checkout's framework is stale during a fleet leg, gate_reinject and gate_issue_loop shall tell the
>   leg to park at its next wait instead of fast-forwarding, leaving the sanctioned-move precondition text to #92.
> - AC-5 If no fleet ownership record names the session, then every gate shall decide exactly as it does today, as the
>   existing tests show.
>
> E2E: K6's stop-park-resume scenario in F6's e2e job runs the real fleet stop gate under the fake client, and X3
> asserts a real leg parks within the stop bound.
>
> Work items: fleet-leg branches in gate_reinject and gate_issue_loop (AC-1, AC-4); gate_stop_failure records but
> writes no resume request for a keeper-owned run (AC-2); new PreToolUse gate src/hooks/gate_fleet_stop.py on the
> keeper's stop file (AC-3); extend test_reinject.py and test_stop_gates.py, add test_fleet_gates.py (AC-1..AC-5).
>
> Sources: docs/reports/fleet-keeper-design-2026-12-04.md §5.5 (gate branches and their texts test; the gate_claim
> branch is superseded by Decision 11), §5.2 (/supervise stays for desktop sessions), §3 "Stopping a leg" (stop gate),
> §3 "A framework upgrade" (gate texts), §3 "API errors and outages" (failure recorded for the keeper);
> docs/reports/fleet-implementation-plan-2026-12-20.md §5 G1.
