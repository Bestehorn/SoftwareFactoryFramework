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
