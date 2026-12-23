# spec-review-agent — tasks review, iteration 01

### SRT1-1 — The wave red expectations make three unchanged-behaviour rows fail
Severity: B
Location: tasks.md § Wave 1 capture paragraph; § Wave 2 capture paragraph; conventions "Red for the right reason"
Defect: The conventions say rows that pin unchanged behaviour pass in the red run. Wave 1 says every T1 row fails, the
fresh-checkout case excepted, and Wave 2 says every T3 row fails. Three rows pass on today's code, though:
`test_the_check_starts_at_most_three_git_processes_and_no_fetch` (UB-1) and `test_a_newer_contract_alone_is_still_stale`
(UB-2) pass against today's `hooklib.framework_stale`, which makes three `_git` calls (`rev-parse`, `for-each-ref`,
`cat-file --batch`), fetches nothing and reports a newer contract as stale. `test_no_hook_moves_the_checkout` (UB-5)
passes against today's `gate_reinject.run` and `gate_issue_loop.run`, which start no `merge`, `checkout`, `reset` or
`update-ref`.
Material-because: UB-1, UB-2, UB-5 — the only way to meet the wave text is to gate these rows on a name the change adds.
Then no capture shows them passing on today's code, so nothing proves they pin today's behaviour.
Proposed-edit: Wave 1: "In the red run every T1 row fails on its `hasattr` assertion or its oracle, except the rows that
pin today's behaviour, which pass: `test_the_check_starts_at_most_three_git_processes_and_no_fetch`,
`test_a_newer_contract_alone_is_still_stale` and the fresh-checkout case of `test_the_verdict_order_and_no_cache`; every
existing row passes." Wave 2: "every T3 row except `test_no_hook_moves_the_checkout`, which pins UB-5 and passes;".

### SRT1-2 — No task writes the findings-ledger row that design § Residuals routes
Severity: B
Location: tasks.md § Final, T10; design.md § Residuals, last bullet
Defect: design § Residuals sends the orchestrator landing-check residual (the short name in `merge-base --is-ancestor
<merge-sha> origin/<main>`, SE1) to "a findings-ledger row". No task writes that row, and T10's Files list holds only
`evidence/REPORT.md`.
Material-because: unmaintainable-by-rule `issue-filing-discipline.md` — a row is written only with
`python scripts/memory_compile.py ledger add` and is "committed in the change they came from, before its push". T10
pushes without it.
Proposed-edit: in T10, before "Push and open the PR", add "- `python scripts/memory_compile.py ledger add` records the
landing-check residual of design § Residuals, committed before the push." Change Files to "`evidence/REPORT.md`,
`docs/findings-ledger.md`".

### SRT1-3 — T10's toolchain check leaves out two listed toolchain paths
Severity: C
Location: tasks.md § Final, T10, third bullet
Defect: The `git diff` pathspec names `.claude/hooks .claude/rules .claude/agents .claude/commands .claude/docs`. But
`config/toolchain.json` `files` also lists `.claude/specs/_workflow/phases/*.md` and
`docs/codebuild-ci-backup-mechanism.md`, and the check does not cover them.
Proposed-edit: add `.claude/specs/_workflow docs/codebuild-ci-backup-mechanism.md` to the pathspec.

### SRT1-4 — T8 names a cap test that does not measure the product file
Severity: C
Location: tasks.md § Wave 3, T8, second bullet
Defect: `test/test_instruction_corpus_budget.py` and its product copy `src/payload/test/test_instruction_corpus_budget.py`
both measure `RULES_DIR = ROOT / ".claude" / "rules"`, which is the installed rules. The wave-3 capture therefore never
measures `clients/claude/rules/keep-git-clean.md`, and the caps reach it only at promotion.
Proposed-edit: "`keep-git-clean.md` stays near its current length (design D10). `test_instruction_corpus_budget.py`
measures the installed `.claude/rules/`, so its caps apply to this file once a release is promoted, not in this wave's
capture."

### SRT1-5 — T2's heading leaves out D7, D5 and D9, which it implements
Severity: D
Location: tasks.md § Wave 1, T2 heading
Defect: T2's fourth bullet implements `UPDATE_ISSUE_TITLE` (D7). Its `framework_follow_lines` prints D5's command, and
its D1 to D4 functions take every path from a `Host` (D9). The heading names only "D1 to D4, D6 (...) and D8".
Proposed-edit: "T2 IMPL: design D1 to D4, D5's printed command, D6 (`framework_follow_lines`, `wrapper_text`), D7, D8
and D9's `Host` paths, in `hooklib`".

NOT-CLEAN (0 A, 2 B)
