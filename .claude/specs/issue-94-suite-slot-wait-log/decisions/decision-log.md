# Decision Log

## DL-001 — 2026-12-23T06:45:38Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M. The ask creates two interfaces that other issues use (the public lock pair, the wait-record format) plus the module's first test file.
**Driver:** Issue #94 body `Tier:` line; proportionality.md tier S excludes "new interface".
**Alternatives considered:** Tier S, rejected: AC-3 and AC-1 each define an interface that #107, #90 and #122 consume.
**Evidence:** Issue #94 body; #107 body "behind the host lock (F1's primitive"; #90 body "reuses the non-waiting lock `_try_lock`"; #122 body "F1's suite-slot waits".
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-23T06:45:38Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Keep the wait log next to the slots in the per-user lock directory, and serialize appends with the exported lock on a sibling lock file, never on the log itself.
**Driver:** AC-1 "host-local wait log"; `msvcrt.locking` locks are mandatory on Windows, so a lock on the log's own bytes would make a concurrent reader (K10) fail.
**Alternatives considered:** A per-project log, rejected: the cap and the capacity rule are host-wide. An unlocked `O_APPEND` write, rejected: the Windows CRT emulates append as a seek followed by a write, so two writers can overwrite each other.
**Evidence:** `src/payload/scripts/suite_semaphore.py` `default_lock_dir` (per user, shared by every project); fleet-keeper design §4 (one L per host).
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2026-12-23T07:03:36Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design brief cited as brief 1 to brief 7: a keyword-only public try_lock/unlock pair; the waits.jsonl record fields; appends serialized on waits.lock with a bounded retry; one rotated generation at 1 MiB; write failures logged as warnings; the WAIT LOG docstring as the contract; no config/toolchain.json edit.
**Driver:** Issue #94 AC-1 to AC-5; coding-standards.md rules 1, 3, 4; DL-002.
**Alternatives considered:** Keeping _try_lock/_unlock as aliases, rejected: no caller outside the module. An unbounded log, rejected: a host-local file with no reader until #122 must not grow without limit.
**Evidence:** Grep of the worktree for _try_lock (suite_semaphore.py only); design.md D1 to D6. Brief 7 evidence corrected by the author: the not_installed pattern src/payload/test/test_github_api_*.py covers the comment-marker test, so whether the new test module is installed is the next promotion's call (design.md Residuals).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-004 — 2026-12-23T07:25:35Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Start wave 1 (the characterization pins of T1) while the iteration-2 delta review runs.
**Driver:** parallel-by-default.md; T1 pins only unchanged behaviour (UB-1 to UB-5, AC-5.1, AC-5.2), which no open finding touches.
**Alternatives considered:** Wait for approval, rejected: idles the run for the review's duration with no risk reduced.
**Evidence:** review/review-latest.md iteration 1 (no finding changes a UB clause); tasks.md Wave 1.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_suite_semaphore.py

## DL-005 — 2026-12-23T07:35:29Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Fix the configured_cap crash on a cap file holding a non-decimal digit in this change (isdigit to isdecimal), with one test; do not file it.
**Driver:** issue-filing-discipline.md branch 2 (small and clear: one line, no design choice); observed ValueError, evidence/red/cap-file.txt.
**Alternatives considered:** A findings-ledger row, rejected: the fix is one line in the module under change. Its own issue, rejected for the same reason.
**Evidence:** evidence/red/cap-file.txt (ValueError: invalid literal for int()), evidence/green/cap-file.txt (12 passed); suite_semaphore.py configured_cap.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/suite_semaphore.py, src/payload/test/test_suite_semaphore.py, design.md (strftime called positionally: the stubs mypy checks reject format=)

## DL-006 — 2026-12-23T08:38:22Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Apply every material VERIFY finding in one rework batch: `_Wait` becomes a plain slotted class, the wait-log lock close is guarded, `default_cap` and nine test calls pass keywords, the docstring oracle matches indented field lines only, the E2E test releases its grandchild in `finally`, and design D3 names `_poll_until_taken` / `_record_wait(*, wait, outcome)`.
**Driver:** review/standards/verify-01.md B1, B2, C1; review/best-practice/verify-01.md C1, C2; review/security/verify-01.md C1; review/test-architect/verify-01.md C1.
**Alternatives considered:** keep the dataclass (rejected: `@dataclass` resolves string annotations through sys.modules, so an unregistered loader breaks); leave the C findings to a later change (rejected: each is a few lines in files this change owns).
**Evidence:** evidence/green/verify-rework.txt (32 passed, selftest 6 passed, 0 failed); `python -m pre_commit run mypy --hook-stage pre-push --all-files` Passed.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/suite_semaphore.py, src/payload/test/test_suite_semaphore.py, design.md

## DL-007 — 2026-12-23T08:54:29Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Close the verifier's refutations R1-R6 with stronger oracles, no product change: a first refused pass that takes time on the fake clock and a `datetime` that follows that clock (R1, R2), an os proxy that refuses the log write (R3), the strict log-name pattern for warnings (R4), a reading-order check (R5), and the indented field-line oracle (R6).
**Driver:** evidence/verify/refutation-report.md R1-R6 (surviving mutants M3-6, M3-52, M3-36, M3-32, M3-42, M3-49).
**Alternatives considered:** none; each survivor named the missing oracle.
**Evidence:** evidence/green/verify-rework.txt (32 passed, selftest 6 passed, 0 failed).
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_suite_semaphore.py

## DL-008 — 2026-12-23T09:11:06Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Close round-2 refutation R7 with a close-refusing os proxy and a waited `acquire` that must still take slot 0, and make the close warning name `waits.lock` rather than the directory (AC-1.8 "naming the file"); pin the DL-006 loader rationale with an unregistered-load test (survivor R2-1).
**Driver:** evidence/verify/refutation-report-02.md R7 (mutant R2-2, CI coverage lines 399-400) and R2-1.
**Alternatives considered:** keep the directory in the warning (rejected: AC-1.8 asks for the file, and the red run shows the message names only the directory).
**Evidence:** evidence/red/verify-rework-2.txt (1 failed, 33 passed: the warning does not name waits.lock); evidence/green/verify-rework-2.txt (34 passed, selftest 6 passed, 0 failed).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/suite_semaphore.py, src/payload/test/test_suite_semaphore.py, design.md
