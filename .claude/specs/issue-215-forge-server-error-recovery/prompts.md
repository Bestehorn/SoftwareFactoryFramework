# Prompts — issue-215-forge-server-error-recovery

## Operator — the start of the run

> /auto-work

Work the open backlog autonomously. This run works issue #215, "Stop a GitHub HTTP 500 on a POST or DELETE turning the
forge job red", filed from the `forge` failures of the CI runs of #213 and #214; its ask:

> two CI runs of this repository's `ci` workflow red on the `forge` job for one root cause, neither change touching
> `test/forge/` or the wrapper

## 2026-12-31 — issue-work-orchestrator

Classified the issue tier S and recorded the layer in `decisions/decision-log.md` (DL-001): the forge fixtures absorb
the 500, not the shipped transport. A fixture's `create-pr` answered 5xx reads the head's pull requests back with
`list-prs` and resends only when none is open, within a bound; the teardown's repository delete resends on a 5xx
within a bound and counts a 404 as deleted, as `delete_leftover` counts it.

## 2026-12-31 — spec-author

Wrote `change.md` from the ask and DL-001: AC-1 to AC-7, UB-1 to UB-5, the files, the tests with the `forge` job as
the end-to-end check, one wave of tasks, and the residuals routed to one findings-ledger row.
