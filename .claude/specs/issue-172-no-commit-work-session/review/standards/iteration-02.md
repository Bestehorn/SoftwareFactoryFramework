# Standards review — issue #172 design, iteration 02 (delta 4090b8c..bb1b689)

## Iteration-01 B findings

| Id | Status | Evidence |
|---|---|---|
| B1 | FIXED | C5 opens "`work-issue.md`, `close-session.md` and the orchestrator each gain one no-commit block that names every step it replaces, as `work-issue.md` Step 1 hands a `framework-update` issue to the orchestrator's UPDATE section; #174's in-step "Bound to a companion" bullets stay as written". Patterns followed, fourth bullet, names the same override. The precedent exists: `clients/claude/commands/work-issue.md` Step 1 ("the agent definition's UPDATE section replaces Steps 3 to 7 and Step 8's landing") and `issue-work-orchestrator.md` `## UPDATE`. |
| B2 | FIXED | Deviations flagged gains the `issue-filing-discipline.md` bullet (AC-3.2, AC-1.3, "the rule says so (C5)"). C5 gains the `issue-filing-discipline.md` clause, AC-3.2 now requires it, and DL-017 records it. |
| B3 | FIXED | The Deviations bullet now ends "and the rule says so (C5)". C5 gains the `issue-tracking.md` "Trackers differ" clause, AC-1.4 requires it ("SHALL state the same claim and the same place of the notes"), and the Overview "Rules and docs" row names `issue-tracking.md`. |
| B4 | FIXED | C4 now reads `ctx.log(hook=HOOK, decision=DECISION_ALLOW_NO_COMMIT, detail=f"issue={issue} ...")`, which matches `gate_claim.run`'s `issue = match.group(1)`, and `_no_commit_refusal(rule=rule)`. C2/C3 also take the D1 keyword-only forms `_record_object(*, path)`, `_no_commit_kind(*, args)` and GitLab `_no_commit_kind(*, argv, args)`. |

## The two rule clauses (DL-017)

- **`issue-tracking.md`, the "Trackers differ" sentence.** The clause's parts are "takes no write", "the claim is the local lock", and "notes, questions and answers go to `qa_log.md` and `resume_state.md`". Each restates AC-1.1, AC-1.4 or the work-issue Step 2 and Steps 4 to 7 bullets. "Answers" adds nothing: AC-1.4 covers what `issue-tracking.md` puts on the issue, and Live updates puts "Every question put to the user, and the answer" there. The clause adds no claim verb code span, so `test_wrapper_verb_instructions.py` `test_every_start_and_release_in_a_work_text_names_the_run` (`TRACKING_RULE` is in `D10_CLIENT_FILES`) is unaffected. `CLAIMING_RULE` is also unaffected, because the Claiming bullet is not edited. The rule states its other overrides in the same prose register. No new behaviour.
- **`issue-filing-discipline.md`, the rows sentence of "The findings ledger".** The clause says a row stays uncommitted and the gate refuses every create. That is AC-3.2's wording, and AC-1.3 is the gate. It sits outside "Filing mechanics", so `test_framework_update_issue_texts.py` (`FilingRuleText`, the "Filing mechanics" cut) and `FILING_MECHANICS` in `test_wrapper_verb_instructions.py` read unchanged sections. No new behaviour. C1 covers one scoping imprecision.
- **Corpus budget.** `test/test_instruction_corpus_budget.py` measures `CLAUDE.md` plus every unscoped `.claude/rules/*.md`, the installed copies. It checks a total under `CORPUS_CAP_BYTES` (100,000), each file under `RULE_FILE_CAP_BYTES` (12,000) and at most one dated heading per rule. The product clauses enter that measure only at promotion. In a target project they enter it through the installed copy. Measured on this worktree: the corpus is 79,773 B, `issue-tracking.md` is 5,494 B and `issue-filing-discipline.md` is 5,894 B. Each clause is one sentence fragment and adds no heading, so neither cap is at risk.

## New findings (changed text only)

### C1 — The filing clause ties the gate's refusal to an unbound install
Severity: C
Location: design.md § C5 `issue-filing-discipline.md`; § Deviations flagged (third bullet)
Defect: Both texts put "the filing gate refuses every create" and "nothing is filed (AC-1.3)" under "in a no-commit install with no companion bound". AC-1.3 and C4 `gate_filing.run` refuse in every no-commit install, bound or not. The wording came from my own iteration-01 B2 edit. It fails closed, so it is not B.
Proposed-edit: the clause → "in a no-commit install the filing gate refuses every create, and with no companion bound a row stays uncommitted in the hidden ledger". The Deviations bullet's second sentence → "In a no-commit install nothing is filed (AC-1.3), and with no companion bound the row stays uncommitted in the hidden ledger (AC-3.2); the rule says so (C5)."

### C2 — The two new clauses' Kiro twins are not in the Kiro residual
Severity: C
Location: design.md § Residuals (Kiro line)
Defect: `prompts/setup-kiro.txt` §8.30 ("trackers differ (GitHub, GitLab, …)") and §8.32 ("**Rows are written ONLY with** … committed in the change they came from") carry the sentences C5 amends. The residual routes only §8.29 to #196. This is the same class as iteration-01 C4.
Proposed-edit: "The Kiro work texts, the Kiro copies of the verdict words and `prompts/setup-kiro.txt` §8.29, §8.30 and §8.32 → #196."

### D1 — The constant's name and value differ in kind from its one precedent
Severity: D
Location: design.md § C4 `gate_claim.run`
Defect: `DECISION_ALLOW_DRAIN = "ALLOW_DRAIN"` (`src/hooks/gate_fleet_stop.py`) names its own value. `DECISION_ALLOW_NO_COMMIT = "ALLOW"` names a reason that the value does not carry. The AC-2.1 test needs `ALLOW`.
Proposed-edit: `DECISION_ALLOW = "ALLOW"`, with the no-commit reason left in `detail`.

### D2 — The filing clause names the gate differently from the rule
Severity: D
Location: design.md § C5 `issue-filing-discipline.md`
Defect: The clause says "the filing gate". The rule's "Filing mechanics" names it "the `PreToolUse` gate `issue-filing-gate`".
Proposed-edit: "the `issue-filing-gate` gate refuses every create".

## Other changed text checked, no finding

- The Step 2 row `not started: locked (<lock path>)` fits the open `not started: <why>` grammar (`issue-work-orchestrator.md` "The SESSION verdict").
- The close-session Step 6 and 7 Details fit the 60-character Detail rule and the ✅ "Detail names the caveat" rule.
- Each Residuals line is routed per `proportionality.md` "Scope freeze" (DL-018).
- No changed text adds an environment variable, `print`, `os.path`, a relative import, a positional call site or a dependency.

Verdict: READY
