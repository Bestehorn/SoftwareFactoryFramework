# Prompt — issue #104: release a parked fleet leg only while a live keeper owns it; define host paths in hooklib

Source: GitHub issue #104 (child H1 of #89, milestone "Fleet M0 Proof and primitives"), derived without an
interview (`qa_log.md`). Operator's filing prompt, verbatim: "File ALL issues using the issue intake agent. They will
be picked up separately by a worker."

Type: FEATURE.
Tier: M. The work spans hooklib's release predicate, its callers, gate_issue_loop's own release sequence and the
run-identity contract, and how ownership is proven is a design choice.

## Goal

A fleet leg is a headless session that the fleet keeper starts for one issue, in `MODE: SINGLE_ISSUE_FLEET`. When it
records `Phase: PARKED` with a `PARKED_ON:` value (waiting on CI, a landing, the trunk, an approval, an answer or a
drain), it may end its turn. This applies only while a LIVE keeper's ownership record names that leg's session.
Every other PARKED run stays unfinished for every Stop gate.

The fleet's host paths are defined once in hooklib, under a client-neutral host state root rather than
`~/.claude/fleet/`: the ownership record, the stop file and the keeper heartbeat. Every derivation of a run
directory and a counter path goes through one run-id function, so a later change of the run-id derivation (plan
child N1) is a single edit.

## Scope (the ask)

1. Apply the verdicts of X1 (#99, closed) that shape this child (issue: "if §6.1 is refuted, H1 shrinks to the
   vocabulary and the ownership contract").
2. hooklib: the host state root, the ownership-record, stop-file and heartbeat paths, and one run-id function.
3. The PARKED release rule in `hooklib.run_is_released`, preferably by having gate_issue_loop call the shared
   predicate rather than its own release sequence, and the same release in gate_session_verdict, gate_spec_stop and
   gate_no_idle_wait.
4. Every run-directory and counter derivation routes through the run-id function: gate_session_register,
   `resolve_run_dir`, `counter_path`, `hooks.py` except `_degraded_stop`, the supervisor, and gate_issue_loop's
   `RUN_ID: {sid[:8]}` broken-identity repair text. None of them builds these paths or slices a session id itself.
5. `clients/claude/docs/run-identity.md` §5 lists PARKED, the PARKED_ON values (ci, landing, trunk, approval,
   answer, drain) and the fleet mode with the rule that releases them, and keeps QUEUED a non-release.
6. Adversarial gate tests refuse each of these: a forged or stale ownership record, a foreign session, a
   placeholder PARKED_ON, a bold-spelled field, and a field inside a fenced block.

## Out of scope

The keeper itself (K1 #107) and the code that writes the ownership record. The fleet modes of the other gates (G1
#106). The fleet leg's command texts (G2 #108). Moving the state root (N2 #139). The run-id derivation change
itself (N1 #138).

## Integration points

- `src/hooks/hooklib.py`: `run_is_released`, `resolve_run_dir`, `counter_path`; new host paths and the run-id
  function.
- `src/hooks/gate_issue_loop.py` (its own release sequence), `gate_session_verdict.py`, `gate_spec_stop.py`,
  `gate_no_idle_wait.py`: the Stop gates.
- `src/hooks/gate_stop_failure.py` and `supervisor.py` (`judge`): `run_is_released` callers.
  `gate_session_register.py` and `hooks.py`: run-directory derivations.
- `clients/claude/docs/run-identity.md` §5.
- Tests: `src/hooks/tests/` `test_stop_gates.py`, `test_hook_state_lib.py`, `test_session_verdict.py`,
  `test_no_idle_wait.py`.

## Tests

Each acceptance criterion and each unchanged-behaviour clause is pinned by a test under `src/hooks/tests/`, and the
gates run for real through the dispatcher. End-to-end: issue #104 names K4's harness scenario (F6's e2e job, #103)
and X3. Neither exists yet. This change's own end-to-end check is therefore the dispatcher-level suite in CI's
`verify (tests)` job, with the harness scenario recorded as a residual for K4.

## Sources

`docs/reports/fleet-keeper-design-2026-12-04.md` §3, §5.4, §6.5, §8 needs 1 and 2, research §2 item 6;
`docs/reports/fleet-implementation-plan-2026-12-20.md` §5 H1.
