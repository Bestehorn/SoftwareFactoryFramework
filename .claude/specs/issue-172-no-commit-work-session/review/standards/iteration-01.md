# Standards review — issue #172 design, iteration 01

### B1 — The work-text pattern is attributed to #174, which placed its overrides inside each step
Severity: B
Location: design.md § C5 (opening paragraph); § Patterns followed (fourth bullet)
Defect: #174 put "Bound to a companion" inside the steps it changes (`clients/claude/commands/work-issue.md` Steps 3, 5 "this bullet replaces the three below", 6); C5 puts one block before Step 1 overriding Steps 1 to 8, and a level-1 orchestrator section, so the cited convention is not the one applied.
Material-because: unmaintainable-by-rule design-principles.md (rule 4, established patterns) — the design claims a precedent it does not follow; the shape it does use is work-issue.md Step 1's `framework-update` bullet ("the agent definition's UPDATE section replaces Steps 3 to 7 and Step 8's landing").
Proposed-edit: C5's first sentence → "Each text gains one no-commit block that names every step it replaces, as work-issue.md Step 1 hands a `framework-update` issue to the orchestrator's UPDATE section; #174's in-step "Bound to a companion" bullets stay as written." Patterns followed, fourth bullet → "Each text's block follows work-issue.md Step 1's `framework-update` override: one place, read once, naming the steps it replaces."

### B2 — The departure from issue-filing-discipline.md is neither flagged nor stated in the rule
Severity: B
Location: design.md § Deviations flagged; § C4 `gate_filing.run`; § C5 `work-issue.md` (unbound and intake bullets); requirements.md AC-1.3, AC-3.2
Defect: `clients/claude/rules/issue-filing-discipline.md` "The findings ledger" has rows "committed in the change they came from, before its push", and "Filing mechanics" files through `issue-intake-agent` (branch 3, `HUMAN-REQUEST` included); the design keeps rows uncommitted in the hidden ledger and refuses every create, and Deviations flagged names neither.
Material-because: unmaintainable-by-rule issue-filing-discipline.md — the always-loaded rule keeps contradicting AC-1.3 and AC-3.2 in every no-commit session, unflagged.
Proposed-edit: add to Deviations flagged: "- `issue-filing-discipline.md` commits a ledger row with its change and files through `issue-intake-agent`. In a no-commit install with no companion bound the row stays uncommitted in the hidden ledger (AC-3.2) and nothing is filed (AC-1.3); the rule says so (C5)." C5 gains: "**`issue-filing-discipline.md`.** 'The findings ledger' gains 'in a no-commit install with no companion bound, a row stays uncommitted in the hidden ledger, and the filing gate refuses every create'."

### B3 — issue-tracking.md's deviation is flagged, but the rule keeps stating the opposite
Severity: B
Location: design.md § Deviations flagged (second bullet); § Overview "Rule and docs" row
Defect: "the rule's own text is unchanged", so `clients/claude/rules/issue-tracking.md` still requires the tracker claim, phase notes and "Every question put to the user, and the answer, goes on the issue as a comment, verbatim" in a no-commit session, while the design amends keep-git-clean.md for its deviation (AC-5.5).
Material-because: unmaintainable-by-rule issue-tracking.md — two binding texts contradict each other in every no-commit session; the deviation (justified by AC-1, DL-004) is not stated in the rule.
Proposed-edit: the bullet → "... put that record in `qa_log.md` and `resume_state.md` (DL-004), and the rule says so (C5)." C5 gains: "**`issue-tracking.md`.** The 'Trackers differ' sentence gains 'in a no-commit install the target's tracker takes no write: the claim is the local lock, and the notes, questions and answers go to the spec's `qa_log.md` and the run's `resume_state.md`'." The Overview row names `clients/claude/rules/issue-tracking.md`.

### B4 — The design prescribes positional call sites
Severity: B
Location: design.md § C4 `gate_claim.run`, `gate_filing.run`
Defect: `ctx.log(HOOK, "ALLOW", "issue=<n> …")` and `_no_commit_refusal(rule)` are positional, the decision a string literal, where newer gates call `ctx.log(hook=HOOK, decision=DECISION_ALLOW_DRAIN, detail=…)` (`src/hooks/gate_fleet_stop.py`, `gate_reinject.py`) and gate_filing's helpers are keyword-only (`_refusal(*, missing, rule)`).
Material-because: unmaintainable-by-rule coding-standards.md (rule 4, named parameters at all call sites).
Proposed-edit: "`ctx.log(hook=HOOK, decision=DECISION_ALLOW_NO_COMMIT, detail=f"issue={issue} no-commit install: no tracker claim")`, with `DECISION_ALLOW_NO_COMMIT = "ALLOW"`"; "gets `_no_commit_refusal(rule=rule)`".

### C1 — The wrapper's import failure of install_mode is unstated
Severity: C
Location: design.md § C3 step 2
Defect: C3 cites `run_tests.py` `install_mode_module`, which returns None only for an absent module and raises `InstallStateError` on any other import failure; C3 states only absence.
Proposed-edit: after "only an install older than #177 lacks it." add "Any other import failure refuses, naming it, as `install_mode_module` refuses the run."

### C2 — AC-5.3's no-run branch departs from remote-ci-must-pass.md unflagged
Severity: C
Location: requirements.md AC-5.3; design.md § Deviations flagged
Defect: `remote-ci-must-pass.md` "Core rule": "No CI configured at all (no `.github/workflows/`)? Say so; the push completes the operation"; AC-5.3 ends a head with no listed run as `blocked` with `AWAITING_USER`.
Proposed-edit: add to Deviations flagged: "- `remote-ci-must-pass.md` completes a push with no CI configured; a no-commit head that lists no run stops at `blocked: no CI run on the head` and asks the operator (AC-5.3)."

### C3 — Two "asked alone" setup questions on a re-run
Severity: C
Location: design.md § C6
Defect: Where `get` prints `no-commit`, `get --disclosure` prints `unasked` and `companion show` exits 10, C6 and Rule 9 each say their question "is asked alone", against `continuous-work.md` "How to ask" ("all in ONE message — never drip-fed").
Proposed-edit: "... prints `unasked`, in one message with Rule 9's question where that is asked too."

### C4 — Residuals carry no route, and one omits a Kiro twin
Severity: C
Location: design.md § Residuals; decision-log DL-005
Defect: `proportionality.md` "Scope freeze" routes each residual; six lines name no issue or ledger row (among them the fork head DL-005 calls "routed to its own issue", and the Rule 8 `skipped: #172` rows, which then name a closed issue as "the issue that will provide it"), and the Kiro line omits the keep-git-clean twin `prompts/setup-kiro.txt` §8.29 (`test/test_framework_follow_texts.py` `KIRO_KEEP_GIT_CLEAN`).
Proposed-edit: end each line with its route (`#<n>` or `ledger`); the Kiro line → "The Kiro work texts, the Kiro copies of the verdict words and `prompts/setup-kiro.txt` §8.29 (#196)."

### C5 — close-session rows 6 and 7 are unspecified in the no-commit block
Severity: C
Location: design.md § C5 `close-session.md`
Defect: Rows 6 and 7 of the fixed nine (worktree kept, nothing closed) are unspecified; `hooklib._can_close_problems` refuses CAN CLOSE over a ❌ row.
Proposed-edit: "Step 6's row is ✅ `kept for open PR #<n>`; Step 7's row is ✅ `no-commit: nothing written to the tracker`."

### D1 — Shorthand
Severity: D
Location: design.md § C2, § C3, § C5 `keep-git-clean.md`
Defect: `_record_object(path)` and `_no_commit_kind(args)` omit their neighbours' keyword-only `*` (`install_mode._recorded_mode(*, path)`); keep-git-clean.md says `exclude /<path>` where AC-4.2 says `exclude <entry>`.
Proposed-edit: `_record_object(*, path)`, `_no_commit_kind(*, args)`; one form of the exclude command in both texts.

## Deviations judged

- `keep-git-clean.md`: justified (the hidden spec exists only in the worktree; deleting the head branch closes the pull request) and stated in the rule (AC-5.5, C5). No finding.
- `issue-tracking.md`: justified by AC-1 and DL-004; not stated in the rule — B3.

Verdict: NOT-READY (0 A, 4 B)
