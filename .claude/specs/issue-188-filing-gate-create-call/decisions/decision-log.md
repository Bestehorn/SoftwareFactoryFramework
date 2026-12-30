# Decision Log

## DL-001 — 2026-12-28T21:21:20Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S, and a `bash`/`sh`/`zsh`/`dash -c` string is parsed as a command (depth 3) rather than declared a residual.
**Driver:** issue #188 open question 1; its Tier line names `gate_filing.py` and its suite only; today `CREATE_RE` on the raw text catches `bash -c "<create call>"`, so a residual would loosen the gate.
**Alternatives considered:** declare `-c` strings a residual beside interpreter calls — rejected, it turns a block into an unnoted allow.
**Evidence:** `src/hooks/gate_filing.py` `CREATE_RE` comment ("`bash -c \"` is not in the class"); issue #188 body, Open questions.
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-188-filing-gate-create-call/change.md`

## DL-002 — 2026-12-28T21:21:20Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Kiro's `executePwsh` registration stays the residual it is; it is not taken into this change.
**Driver:** issue #188 open question 2; registering a tool name changes `clients/kiro/` and the setup prompt, outside the issue's two files (its Tier line makes that M); #131 carries the Kiro V3 hooks.
**Alternatives considered:** register `executePwsh` here — rejected, out of the ask's files.
**Evidence:** issue #188 body, Tier line and Open questions; `prompts/setup-kiro.txt` RESIDUAL on `execute_bash`.
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-188-filing-gate-create-call/change.md`

## DL-003 — 2026-12-28T21:21:20Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** #130's shared table of accepted and refused bodies does not take this issue's cases; they live in the gate's suite.
**Driver:** issue #188 open question 3; #130 is wrapper-side provenance and is not built, so there is no table to extend.
**Alternatives considered:** create the table here — rejected, it is #130's design.
**Evidence:** issue #188 body, Source ("Neighbour: #130 (wrapper-side provenance)").
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-188-filing-gate-create-call/change.md`

## DL-004 — 2026-12-28T21:41:35Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** All of review iteration 01 is applied: the wrapper is found wherever it stands, `eval`/`powershell -Command`/`cmd /c` strings join `-c` strings, past depth 3 and an unclosed heredoc fall to the raw-text judgement; `python -c`/`-m` code and `gh`/`glab` behind other launchers become RULE-only.
**Driver:** review/combined/iteration-01.md B1 to B4, C1 to C7, D1.
**Alternatives considered:** `gh`/`glab` wherever they stand too — rejected, `echo gh issue create` would be a create call, the AC-1 defect; parsing `python -c` code — rejected, Python is not shell.
**Evidence:** `src/hooks/gate_merge_steward.py` `script_call` (the wrapper found by last path component); review iteration-01 B1 measured today's exit 2 for each launch form.
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-188-filing-gate-create-call/change.md`

## DL-005 — 2026-12-28T22:38:51Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Rework 1 takes all of verify 01. A `$(…)`, `<(…)`, `>(…)` or backtick is lexed as the command it is, so a heredoc in it ends at its delimiter (R-1) and a create call in it is judged like a command string, same depth (F-1). A prefix command's option skips its value (`env -u X`, F-2). R-2 to R-8 each get a row that fails under the mutant that survived.
**Driver:** evidence/verify/verify-01.md R-1 to R-8, F-1, F-2.
**Alternatives considered:** F-1 as a residual — rejected: a create call in a substitution is a simple command, so AC-2 covers it, and main gave it the indirect note where the wave gives nothing; keeping the parenthesis counter and adding heredocs to it — rejected, it duplicates the token loop.
**Evidence:** verify-01.md R-1 (`git commit -m "$(cat <<'EOF'…)"` gets the note), F-1 (`N=$(… create-issue …)` exit 0, no note), F-2 (`env -u X gh issue create` exit 0, main 2).
**Supersedes:** none
**Artifacts touched:** `src/hooks/gate_filing.py`, `src/hooks/tests/test_gate_filing.py`, `change.md`

## DL-006 — 2026-12-28T23:17:05Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Rework 2 (reject cycle 2 of 3) takes all of verify 02. A `case` pattern's `)` closes no substitution. `$((…))` is arithmetic, skipped to its `))`. `${…}` counts its braces and reads a substitution inside it. A create call's command string is judged too. Each surviving mutant gets a row, and deep nesting gets a test that a decision comes back.
**Driver:** evidence/verify/verify-02.md V2-1 to V2-8; V2-2 is a regression the rework introduced.
**Alternatives considered:** a `case` in a substitution made unsplittable (the raw-text note) — rejected, AC-1 then notes a commit message that creates nothing; the `((…))` command left as today — kept, it matches main and f8cad36.
**Evidence:** verify-02.md V2-1 (`X="$(case $v in a) gh issue create …;; esac)"` exit 0 silent), V2-2 (`X=$((1<<2)); … create-issue … bad.md` note, f8cad36 2), V2-3, V2-4.
**Supersedes:** none
**Artifacts touched:** `src/hooks/gate_filing.py`, `src/hooks/tests/test_gate_filing.py`, `change.md`

## DL-007 — 2026-12-28T23:33:37Z — issue-work-orchestrator — phase:VERIFY

**Decision:** A `$((` whose inner `(` a `)` closes before any `))` is read as a substitution opening with a subshell, as bash reads it; two creates-nothing rows pin the nested `${` and the escaped `}` of `_skip_parameter`, written after T-6.
**Driver:** bash prints `a` and `b` for `echo "[$((echo a); echo b)]"`; the rework-2 branch coverage left `_skip_parameter`'s escape and nesting branches unrun.
**Alternatives considered:** leave such a `$((` unsplittable — rejected, the raw-text judgement then notes a commit message that creates nothing and allows `N=$((gh issue create …); true)` with the note.
**Evidence:** evidence/red-rework-2b.txt (2 failed, 197 passed); evidence/green-rework-2.txt (222 passed); a probe of `_skip_parameter` mutants: without the escape branch the escaped-`}` row exits 2, without the nesting count the nested-`${` row exits 2.
**Supersedes:** none
**Artifacts touched:** `src/hooks/gate_filing.py`, `src/hooks/tests/test_gate_filing.py`, `change.md`

## DL-008 — 2026-12-29T00:18:25Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The two red CI runs after rework 2 are fixed in this change, outside the gate: the forge suite logs each update step's standard error, and the installer fixtures' git calls run with `maintenance.auto=false` and `gc.auto=0`; the forge filer's exit 1 stays an open ledger row.
**Driver:** CI 52409690960 (forge: `file` exited 1 on both machines, stderr unlogged, the four later tests waiting on its issue); CI 52413415178 (verify (tests): `test_redirecting_variables_ignored`, the decoy's before-snapshot held `.git/objects/maintenance.lock`).
**Alternatives considered:** set the lock aside in `whole_snapshot` — rejected, the detached maintenance would still run inside the repository while the test reads it; a re-run without the logging — rejected, a second exit 1 would again leave no cause.
**Evidence:** evidence/ci-verdict.txt (both runs); git-config documentation, `maintenance.auto` ("Defaults to true") and `maintenance.autoDetach` ("the maintenance process will detach"); no file under test/forge, src/payload or the installer tests refers to src/hooks.
**Supersedes:** none
**Artifacts touched:** `test/forge/forge_framework_update.py`, `src/payload/test/framework_installer_fixtures.py`, `docs/findings-ledger.md`

## DL-009 — 2026-12-29T00:34:27Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify 03 is the third reject cycle, so the merge waits on the operator (issue comment 8168967398); meanwhile V3-1 to V3-3 get their pin rows and V3-4 is fixed (a substitution, backtick or `${…}` inside `$((…))` is read), while V3-5 and V3-6 become residuals and V3-7 needs nothing.
**Driver:** evidence/verify/verify-03.md V3-1 to V3-8; the orchestrator's PROOF_GATE cap of 3 reject cycles.
**Alternatives considered:** treat `case` after `time` and a `case` pattern word (V3-5) here — rejected, it needs a pattern-position model for shapes the verifier graded C; quote-aware `${…}` defaults (V3-6) — rejected, the gate refuses, fails closed.
**Evidence:** evidence/red-rework-3.txt (4 failed, all `not blocked`, 207 passed); evidence/green-rework-3.txt (232 passed); bash prints `[4]` for `echo "[$(( $(echo 3) + 1 ))]"`.
**Supersedes:** none
**Artifacts touched:** `src/hooks/gate_filing.py`, `src/hooks/tests/test_gate_filing.py`, `change.md`

## DL-010 — 2026-12-30T13:06:59Z — issue-work-orchestrator — phase:MERGE

**Decision:** Merge PR 198 on a green CI run without a fourth check, as the operator answered; trunk (fcbda63, then f6ff05b with PR 207) merged into the branch first.
**Driver:** the operator's answer to issue 188 comment 8168967398, verbatim "Merge all three" (posted on the issue as comment 8221351414).
**Alternatives considered:** a fourth check (declined by the operator).
**Evidence:** evidence/merge-main-green.txt (296 passed after the second merge).
**Artifacts touched:** decisions/decision-log.md, evidence/merge-main-green.txt

## DL-011 — 2026-12-30T13:06:59Z — issue-work-orchestrator — phase:MERGE

**Decision:** Resolve the fcbda63 merge conflict in src/payload/test/framework_installer_fixtures.py by keeping trunk's NO_AUTOMATIC_MAINTENANCE in GitFixture.identity and one docstring citing both CI runs.
**Driver:** both sides fixed the same maintenance.lock snapshot race: this branch's bb91be1 as two literal options, trunk's 6c2c179 as the constant with the same two values.
**Alternatives considered:** keep both forms (each option passed twice, the constant unused); keep the literals (the constant unused, coding-standards.md rule 1).
**Evidence:** merge commit 1acee42; code-merge-reviewer run: 279 passed over the 12 fixture test files and test_gate_filing.py, installer E2E 8 passed, lint and types 3 passed.
**Artifacts touched:** src/payload/test/framework_installer_fixtures.py
