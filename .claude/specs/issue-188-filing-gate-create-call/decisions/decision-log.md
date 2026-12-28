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
