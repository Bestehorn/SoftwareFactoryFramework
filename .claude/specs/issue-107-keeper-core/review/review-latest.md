# Review — issue #107, design iteration 01 (commit 7cf23f8)

| Lane | Verdict | A | B |
|---|---|---|---|
| spec-review | NOT-READY | 0 | 1 |
| test-architect | NOT-READY | 0 | 9 |
| standards | READY | 0 | 0 |
| best-practice | READY | 0 | 0 |
| security | READY | 0 | 0 |
| devops | READY | 0 | 0 |

The ten B findings come from three root causes.

1. **The tick schedule and its clock are under-specified.**
   - A skipped tick must move the schedule forward. D8 should set `last_tick_started` when a skipped tick is recorded, so it is recorded once per interval.
   - D8 must say which clock the deadline join reads, and how a test releases a blocked stage and stops the loop deterministically.
   - P-2.2 must observe that the exit tick starts at once, including an exit that arrives during a running tick.
   - P-2.6 must not depend on the heartbeat's modification-time resolution. Read the heartbeat's recorded time instead.
   - Findings: spec-review B1; test-architect B3, B4.
2. **Oracles that cannot fail, or are missing.**
   - **Lock ordering:** the lock is taken before `load_config` and before delegation (AC-3.4, AC-1.4).
   - **Status output:** the status reports STOP, DRAIN and PAUSE, and `fleet.py status` prints them (AC-2.5, AC-2.7).
   - **Stop mid-tick:** a stop requested during a tick starts no further stage (AC-2.8).
   - **The fleet-run half of the cache** (AC-4.3).
   - **No credential is read** (AC-5.5).
   - **"File unchanged":** the clauses of UB-1 to UB-3.
   - Every fix restates an existing test row or names its oracle. None adds a criterion.
   - Findings: test-architect B1, B2, B5, B7, B8, B9.
3. **The rebuild causes.** Each rebuild cause of AC-4.1 is tested on its own and on a cache-pass tick. D10 gives an unreadable `events.jsonl` its cause, which AC-4.1 already names. The rebuild rewrites the log; it does not append to an unreadable file. Findings: test-architect B6; devops C6.

Every A/B finding is to be fixed, along with the cheap C and D findings, each as its lane file proposes:

- **spec-review:** C1–C5, D1–D3. Under C4, real-process tests run with `cwd=tmp_path`. The promotion residual stays a residual.
- **test-architect:** C1–C5.
- **standards:**
  - **C1:** the research note and D16 cite `project-specific.md` rule 1.
  - **C2:** ban `hooklib.Context`.
  - **C3:** named arguments.
  - **C4–C6, D1.**
- **best-practice:**
  - **C1:** the stop handler only sets a flag.
  - **C2:** ignore SIGINT after `Popen` returns.
  - **D1.**
- **security:**
  - **C1:** the trust statement.
  - **C2:** host directories are created with mode `0o700`.
  - **C3:** error text carries no issue text.
  - **C4:** poll before `killpg`.
- **devops:**
  - **C1:** state the Windows end-to-end coverage honestly.
  - **C2:** the log path in the failure message.
  - **C3:** assert on `events.jsonl`.
  - **C4:** the log level and `keeper_id`.
  - **C5:** a forge outage and safe mode, stated as K1's behaviour.

Scope is frozen at the issue's acceptance criteria. Every fix restates or removes text; none adds a requirement, a mechanism or a protocol.
