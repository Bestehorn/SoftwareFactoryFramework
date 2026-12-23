# Test architect — design review, iteration 01 (issue #92)

## Findings

### TA1-1 — The HOLD scenario asserts tokens the D6 text never prints
Severity: B
Location: design.md § End-to-end check, scenario 2; § Correctness Properties, AC-3.6
Defect: "Session start prints `HOLD`" and "prints FOLLOW" name strings that neither the D6 head nor the D6 HOLD and FOLLOW lines contain, and AC-3.6's "nothing to do" is asserted nowhere.
Material-because: AC-6.1 and AC-3.6: the oracle is undefined, so the scenario fails against a D6-conformant message or is written against an unspecified string.
Proposed-edit: Scenario 2: "Session start prints `Nothing to do`, that run's id, and no `merge --ff-only`" and "... prints the `merge --ff-only origin/main` line". AC-3.6: "... names the run ids and says `Nothing to do`." Scenarios 3 and 4 assert D6's `modified, staged or untracked here` and `HEAD is not an ancestor of`.

### TA1-2 — No test sees the loop gate refuse on DIVERGED
Severity: B
Location: design.md § Correctness Properties, AC-2.3; § End-to-end check, scenario 4
Defect: The AC-2.3 property names no verdict, scenario 3 is the only non-FOLLOW Stop, and scenario 4 runs no Stop, so a gate that falls through on DIVERGED as on HOLD passes.
Material-because: AC-2.3 requires the refusal on FOLLOW, BLOCKED and DIVERGED.
Proposed-edit: AC-2.3: "Parametrized over FOLLOW, BLOCKED and DIVERGED, the loop gate refuses once and names `framework-ack-<tag>`; BLOCKED and DIVERGED also give the `AWAITING_USER` instruction; after the acknowledgement it falls through to the brake."

### TA1-3 — Precedence over HOLD and "only for a stale checkout" are untested
Severity: B
Location: design.md § Correctness Properties, AC-4.1 to AC-4.3
Defect: Only DIVERGED before BLOCKED is exercised; no case puts a local commit or a changed touched path beside a contract change and a live unparked run, and nothing shows that a checkout that is not stale starts no verdict git call.
Material-because: AC-3.2 ("unless it is DIVERGED or BLOCKED") and AC-4.3: a HOLD-first order silences a machine that cannot follow and passes every listed case.
Proposed-edit: Add: "with a contract change and a live unparked run, a local commit gives DIVERGED and a modified touched path gives BLOCKED"; "with a checkout that is not stale, the recorder sees no `merge-base` or `diff` call from either gate".

### TA1-4 — The lag report is asserted on FOLLOW only
Severity: B
Location: design.md § Correctness Properties, AC-2.2, AC-5.2; § End-to-end check, scenarios 2 to 4
Defect: Both tags are checked only beside the FOLLOW command; no HOLD, BLOCKED or DIVERGED session start is checked for the head.
Material-because: AC-5.2 ("Every stale report") and the issue's AC-5: the machines that cannot follow are the lagging ones, and a head printed on FOLLOW only passes.
Proposed-edit: "AC-2.2, AC-5.2: for each of the four verdicts, `gate_reinject` prints the head with both tags (`no release tag` for a missing one); on FOLLOW the command, then the notice path. With differing contracts it prints `CONTRACT_VERSION <local> -> <trunk>`."

### TA1-5 — The old-condition check cannot fail on four D10 sections
Severity: B
Location: design.md § D10 ("None keeps ..."); § Correctness Properties, AC-2.4
Defect: The check looks only for an empty `git status --porcelain`, while `prompts/update.txt` step 9 says "has no uncommitted changes", `prompts/setup-claude.txt` Part 12.1 "a clean, strictly-behind checkout", Part 12.2b "the clean, strictly-behind checkout" and "clean and strictly behind", and `src/hooks/MIGRATION.md` §3b "clean and strictly behind".
Material-because: AC-2.4: those sections can keep the old condition beside P1 and the test still passes.
Proposed-edit: D10: "None keeps the clean-checkout condition: no `prints nothing`, `no uncommitted changes`, `clean, strictly-behind` or `clean and strictly behind`." AC-2.4: "... and none holds one of those phrases (whitespace-normalized)."

### TA1-6 — The heartbeat half of "live" is never isolated
Severity: B
Location: design.md § Correctness Properties, AC-3.2 to AC-3.5
Defect: "`active` with a fresh heartbeat" does not put the state file's mtime outside the window; a state file the test just wrote is fresh, so an implementation that reads the mtime alone passes every case, E2E scenario 2 included.
Material-because: AC-3.3 (the newer of `last_heartbeat` and the mtime) is untested for `last_heartbeat`.
Proposed-edit: "Holding: `active` with a fresh heartbeat and a state mtime outside the window; `active` with no heartbeat and a fresh state mtime."

### C findings
- TA1-7 (C) E2E scenario 1: the closing "prints no `FRAMEWORK STALE`" also passes when `gate_reinject` raises (the dispatcher prints `skipped after an internal error` and goes on). Edit: "prints `Continuous work is in force` and no `FRAMEWORK STALE`, and stderr holds no `skipped after an internal error`."
- TA1-8 (C) AC-1.4: "leave the second remote's answer intact" names no observable. Edit: "the second remote carries the greatest tag, and the result is its ref, tag and contract."
- TA1-9 (C) E2E scenario 3: "Stop refuses once" becomes "Stop exits 2 and its stderr names `framework-ack-v2026.12.21.10` and the `AWAITING_USER` instruction."
- TA1-10 (C) E2E scenario 3, UB-5: the first session start writes an untracked `.claude/settings.local.json` (`gate_scoped_temp`) and `.claude/hooks/__pycache__/`. Edit: "HEAD and `git status --porcelain`, taken after the fixture's first session start, are unchanged."
- TA1-11 (C) § Testing Strategy, "Unchanged": step 9 and Part 12 stay bound by `test/test_framework_settings_texts.py::test_update_runs_migrate_in_the_worktree_and_the_main_checkout` (`merge --ff-only`, then `migrate`, then `hooks.py selftest`) and `test/test_setup_prompts_hook_interpreter.py` (step 9 found by `9. Bring THIS machine's main checkout forward`; the Part 12.1 and 12.2 cases). Edit: name both there.
- TA1-12 (C) D1 step 3: "The call runs in bytes", but `_git` is text-mode; extending its signature breaks the `counting(args, cwd, stdin=None, timeout=10.0)` stub of `test_freshness_cache_spares_git_while_the_refs_are_unchanged`, which D6 says passes unchanged. Edit: "through a bytes helper beside `_git`, whose signature is unchanged."
- TA1-13 (C) E2E: `test_reinject` checks the 10,000-character cap (case 6c) on a non-stale arena only. Edit: scenarios 1 and 3 assert it too.

No existing test's expectation changes: `test_stop_gates.Freshness` gives FOLLOW (its one registry entry is the current session), key `NEW_FRAMEWORK`, `merge --ff-only origin/main`; `test_reinject.py` asserts no freshness text. Wave order waits for `tasks.md`.

## Coverage

CP = § Correctness Properties in `test_framework_follow.py`; TX = `test/test_framework_follow_texts.py`; sN = E2E scenario N, collected by `testpaths` and run in `ci.yml` `verify`, `tests` leg; SG = the existing `test_stop_gates.py` case.

| Criterion | Tests | State |
|---|---|---|
| AC-1.1 | CP; s1 | COVERED |
| AC-1.2 | CP grid; s1 | COVERED |
| AC-1.3 | CP | COVERED |
| AC-1.4 | CP | COVERED |
| AC-1.5 | CP | COVERED |
| AC-2.1 | CP; s1 | COVERED |
| AC-2.2 | CP; s1 | COVERED |
| AC-2.3 | CP; s1, s3, s5 | GAP (TA1-2) |
| AC-2.4 | TX | GAP (TA1-5) |
| AC-2.5 | TX | COVERED |
| AC-3.1 | CP | COVERED |
| AC-3.2 | CP; s2 | GAP (TA1-3) |
| AC-3.3 | CP | GAP (TA1-6) |
| AC-3.4 | CP; s2 | COVERED |
| AC-3.5 | CP | COVERED |
| AC-3.6 | CP; s2 | GAP (TA1-1) |
| AC-3.7 | TX | COVERED |
| AC-4.1 | CP; s4 | COVERED |
| AC-4.2 | CP; s3 | COVERED |
| AC-4.3 | CP | GAP (TA1-3) |
| AC-4.4 | CP; s3 | COVERED |
| AC-5.1 | CP; s5 | COVERED |
| AC-5.2 | CP | GAP (TA1-4) |
| AC-5.3 | TX | COVERED |
| AC-6.1 | s1 to s5 | GAP (TA1-1) |
| UB-1 | CP | COVERED |
| UB-2 | CP; SG | COVERED |
| UB-3 | CP; SG | COVERED |
| UB-4 | CP; SG | COVERED |
| UB-5 | CP; s2 to s4 | COVERED |

NOT-READY — NOT-CLEAN (0 A, 6 B); 22 COVERED, 8 GAP.
