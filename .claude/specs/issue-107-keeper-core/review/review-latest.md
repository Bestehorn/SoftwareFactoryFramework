# Review — issue #107, design iteration 02 (delta, commit 3efbb6d)

| Lane | Verdict | A | B |
|---|---|---|---|
| spec-review | READY | 0 | 0 |
| test-architect | NOT-READY | 0 | 3 |
| standards | READY (iteration 01) | 0 | 0 |
| best-practice | READY (iteration 01) | 0 | 0 |
| security | READY (iteration 01) | 0 | 0 |
| devops | READY (iteration 01) | 0 | 0 |

Iteration 01's B findings are resolved, except test-architect B6, which is still partly open as B2 below. The three B findings come from two root causes.

1. **Oracles that cannot fail.**
   - **P-2.6 (abandoned tick):** assert on what follows the release: the second stage recorded no call, and the next tick runs its stages and writes the heartbeat. `FakeClock` raises when its time stops moving, so a skipped tick that does not advance the schedule fails instead of hanging. Spec-review C1 joins this: the heartbeat bytes oracle must read a value the injected clock controls, or the design must say `beat_at` comes from `hooklib.utc_stamp()` and the oracle must change to one that can fail.
   - **P-4.1 `events-unreadable`:** use a read-refusing `PermissionError` double for the first tick only, never `os.chmod`, which on Windows sets only the read-only flag. The oracle: `events.jsonl` holds exactly the one `rebuilt` record. Spec-review C3 joins this: D10 step 6 says the rebuild replaces the log (written anew through a temporary file and a rename), so the cause clears and nothing is appended to the unreadable file.
   - Findings: test-architect B1, B2; spec-review C1, C3.
2. **Restated AC-5.2 has no test of its order.** P-5.2 adds three cases: the candidate order, the fall-through to `.kiro/hooks-bin`, and "neither holds both". Each asserts `InstalledHooks.directory`, and the text says "the directories" as AC-5.2 does. Findings: test-architect B3; spec-review C6.

Fix every A/B finding, and the cheap C and D findings, each as its lane file proposes:

- **spec-review:**
  - **C2:** the fake stage waits until the exit is queued. This is the same race as test-architect C1.
  - **C4:** the in-process tests that run keep or tick start-up use `cwd=tmp_path`.
  - **C5:** D9's outage sentence is restated for a missing cache.
  - **D1:** AC-2.7's "each project that tick served" includes the projects AC-4.4 skips, as D14 and D15 print them.
- **test-architect:**
  - **C1:** as spec-review C2.
  - **C2:** `conditions` names exactly the condition written, and P-2.7 writes a condition file.
  - **C3:** `heartbeat.json` is a directory.
  - **C4:** `FakeClock.wait` returns at once when the event is already set.
  - **C5:** the blocked stage's Event is released in a `finally`.

Scope is frozen at the issue's acceptance criteria. Every fix restates or removes text; none adds a requirement, a mechanism or a protocol.
