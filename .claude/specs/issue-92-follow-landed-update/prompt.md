# Prompt — issue #92: machines follow a landed framework update

Derived from issue #92 (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/92); no interview.

Type: FEATURE
Tier: M. Hook logic in one library and two gates, rule text and messages on two clients, and one design choice:
the contract-change marker. No new subsystem.

## Goal

After a framework update lands on the trunk, every machine's main checkout must follow it. Today staleness is
decided by `CONTRACT_VERSION` alone. It reads `2026.11.02-delivery-8` at every release tag from `v2026.11.09` to
`v2026.12.21` and at the trunk head, so no release has ever been announced to a machine. Operator decision 4
(`docs/reports/framework-self-update-coordination-2026-12-20.md` §8, §9): "At once, except contract changes".

## Scope (the ask)

- The hooks report a checkout stale when a fetched trunk's marker (`<config dir>/FRAMEWORK_COMMIT`, third field)
  names a newer release tag than the checkout's own marker, whatever `CONTRACT_VERSION` holds.
- The fast-forward precondition is relaxed from "fully clean" to "strictly behind, and no path the fast-forward
  touches is modified or untracked". The rule text, both orchestrator texts and the hook messages state it alike.
- A release that changes the contract is taken only while no other registered run of the clone is live and
  unparked. Any other release is taken at once.
- A checkout that cannot be fast-forwarded is reported at session start and on the update issue. Nothing is forced.
- Claude and Kiro alike. The update issue closes when its PR has landed; a lagging machine reports its own lag.
- An automated end-to-end check: two clones of a local remote.

## Out of scope (the issue says so)

Detecting a new release on the framework's own remote (#90); the update issue and its branch lock (#93); the update
run and the command (#95).

## Acceptance criteria (draft, from the issue)

- AC-1 WHEN the marker on a fetched trunk names a newer release tag than the main checkout's marker, the hooks SHALL
  report the checkout stale, whatever `CONTRACT_VERSION` holds.
- AC-2 WHEN the checkout is stale and strictly behind, no path the fast-forward touches is modified or untracked, and
  the release is not marked as a contract change, the machine SHALL fast-forward at once; rule text and hook message
  SHALL state this same precondition.
- AC-3 WHERE a release carries the machine-readable contract-change marker, the fast-forward SHALL happen only while
  no registered run on the machine is active, or all are parked.
- AC-4 IF the checkout is diverged or dirty in a touched path, THEN session start SHALL report that on that machine,
  and nothing SHALL be forced.
- AC-5 The behaviour SHALL hold for Claude and Kiro; the update issue SHALL close when its PR has landed, and a
  lagging machine SHALL report its own lag.
- UB-1 The freshness check SHALL CONTINUE TO read local tracking refs only (no network) and to answer from its cache
  while they are unchanged.

## Open questions in the issue, and where they are settled

Decided in `decisions/decision-log.md` from the report, the code and the issue's comments, not asked:

- **The marker:** `CONTRACT_VERSION` (DL-002).
- **Parked:** finished, handed off, waiting on the operator, or `Phase: PARKED` (DL-003).
- **The blocked fast-forward:** reported on the update issue too, open or closed (DL-004; the issue's own work item
  says so).
