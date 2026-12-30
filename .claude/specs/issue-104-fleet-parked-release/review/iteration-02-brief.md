# Delta brief: design review iteration 02, issue #104

The revision reviewed is commit 3a1c830. The previous one is 4b7dc21. See the diff with
`git -C <worktree> diff 4b7dc21 3a1c830 -- .claude/specs/issue-104-fleet-parked-release/requirements.md .claude/specs/issue-104-fleet-parked-release/design.md`.

Review the changed regions and the fix sites only. Text that passed in iteration 01 stays passed, unless the current change contradicts it. A finding on unchanged text must say which change contradicted it, or it is downgraded to C. The scope is frozen: an edit restates or removes, and never adds. No finding was rejected or downgraded in iteration 01.

## Applied (from review/review-latest.md)

- **R1:** AC-2.1 now says "none of today's releases applies".
- **R2:** AC-4.2's oracle: each §5 form, with `<run>` and `<PR>` written as `12`, matches `PARKED_ON_RE`; the four numbered forms as written do not.
- **R3:** D2: `fleet_ownership` never raises. An `OSError`, `ValueError` or `RuntimeError` in a check fails that check: a `PermissionError` gives `no record` at check 4 or `no heartbeat` at check 8, and a NUL in `project` gives `other project`. The Fail-direction bullet is restated. Unit and dispatcher rows cover these cases, with no `ABORTED` in the log.
- **R4:** `_phase_is_parked` delegates to `phase_is_parked`.
- **R5:** D6 uses `states.field(path=state, name=lib.STATE_PARKED_ON)` and the new hooklib constant `RESUME_REQUEST_SESSION_ID` (D7).
- **R6:** the Testing Strategy states the fleet arena's full field set, and each positive case is paired with its twin that has no record.
- **R7:** the unresolvable-root case replaces `Path.home` with one raising `RuntimeError`, passes no host root, and asserts `ctx.host_root is None`.
- **R8:** `mode_is_fleet` is tested over an exhaustive standard-library product: the positive spellings are true and the near-misses false.
- **R9:** check 9 is tested at the beat ± (bound + 1), stale, and at the beat ± bound, owned.
- **R10:** the `runs/` rung's state has no `SESSION_ID:` line and there is no registry entry; assertions compare whole values.
- **R11:** with `resume_requests_dir` replaced by a marker, both `gate_stop_failure.run` and `supervisor.requests_dir` must follow it.
- **R12:** an `ast` pin: no `environ`, `getenv` or `putenv` in `default_host_root`, `host_root_or_none` or `Context.host_root`.
- **R13:** UB-9 runs through the dispatcher. A recorder replaces `fleet_ownership`, and it stays empty for each single failing field test; the host root holds only the seeded files.
- **C and D items applied:**
  - spec-review: C1 to C5, D1, D2;
  - test-architect: C1 to C7;
  - standards: C1 (Operability says why `CONTRACT_VERSION` is not bumped, DL-004), C2 (one `host_root_or_none`), D1;
  - best-practice: C1 (the `KeyError` case);
  - security: C1 to C3 (the trust-boundary wording; `project` is "resolved … never read or run"; session ids checked with `fullmatch`, "in full" in AC-3.2).
- **To Residuals or tasks:** best-practice C2 and devops C1 go to Residuals for K1 #107. Test-architect C8 (stub the new names before red) carries to tasks.md.

Sizes: requirements.md 13,553 B (cap 20,000), design.md 40,975 B (cap 60,000).
