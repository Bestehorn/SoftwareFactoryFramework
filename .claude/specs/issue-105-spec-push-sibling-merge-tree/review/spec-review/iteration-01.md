# Spec review — issue #105 — design iteration 01 — lane spec-review

### B1 — setup-claude Part 6.1 "Commit often; push once." is a Where location of AC-4 but is scoped out
Severity: B
Location: requirements.md § Requirement 4 AC-4.1, § Out of scope, § UB-4; design.md § D5.4, § D5.7, § D6 row "Part 6.1 push once"
Defect: The issue's Where names `prompts/setup-claude.txt` "Commit often; push once." (the Part 6.1 bullet `- **Commit often; push once.**`, the only such text in the file) and issue AC-4 binds every Where location; AC-4.1 omits it, Out of scope and UB-4 freeze it, while DL-002 says the change covers the Where list.
Material-because: issue AC-4 "at every location the Where names" is not met.
Proposed-edit: AC-4.1 add "and the `- **Commit often; push once.**` bullet of setup-claude Part 6.1"; delete "setup-claude Parts 6.1," from Out of scope (8.1, 12.1 and its appendix stay) and "and the Claude git commands of setup-claude Part 6.1" from UB-4; D5.4 add "setup-claude Part 6.1, `- **Commit often; push once.**` — one clause: the spec push at spec approval is the one push that is not a batch boundary and starts no CI wait (`ci-owns-the-test-suite.md`). AC-4.1; P-EXC."; delete "Parts 6.1," from D5.7; D6 row "Part 6.1 push once" groups "UB-4" → "P-EXC" (its kept phrase stays); Files: setup-claude gains Part 6.1.

### B2 — `/issues-work` keeps "PR (rebase, …)" for a branch that is now pushed
Severity: B
Location: requirements.md § opening scope paragraph, § Out of scope; design.md § D5.3, § D6, § Files
Defect: `clients/claude/commands/issues-work.md` "## The lifecycle to run" says "PR (rebase, line-by-line conflict resolution, push, open, …)"; the design edits the identical summary in setup-claude Part 13.3 (leaves "rebase on origin/main with line-by-line") but neither edits nor lists this shipped Claude text, so it still tells the worker to rebase the pushed branch at PR.
Material-because: contradicts AC-1.6 ("SHALL never rebase or force-push it") — wrong-behaviour.
Proposed-edit: D5.3 add "`clients/claude/commands/issues-work.md` "## The lifecycle to run" — "PR (rebase, line-by-line conflict resolution" → "PR (Remote Sync: `origin/<main>` merged into the pushed branch, the `git merge-tree --write-tree` test-merge against the sibling branches, line-by-line conflict resolution". AC-1.6, AC-3; P-MT; leaves "PR (rebase,"."; D6 a row "issues-work lifecycle" — `## The lifecycle to run` → H2_END_RE — P-MT, old phrase `PR (rebase,`; Files and the requirements scope paragraph name the file.

### B3 — AC-3.4, AC-3.7 and AC-2.5 are mapped to tests that pin none of them
Severity: B
Location: design.md § D6 phrase groups P-MT-D and P-SIB-D; § Acceptance Criteria Mapping rows "AC-2.1 to AC-2.5" and "AC-3.1 to AC-3.4, AC-3.7"
Defect: P-MT-D pins the merge-tree command, the ref pattern, the label lookup, `never read as clean` and `SIBLING_MERGE:`; no phrase pins D3 step 3b.e (the note on the issue, AC-3.4) or 3b.f (never merge a sibling, AC-3.7), and P-SIB-D pins nothing of D2's re-read at a later sync (AC-2.5), so deleting those steps leaves every row green.
Material-because: issue AC-3 "noting it on its issue" is not tested (AC-5.3: an assertion fails when its phrase is removed).
Proposed-edit: P-MT-D append `one note on issue X`, `never merge a sibling branch`; P-SIB-D append `does not yet name` (D2: "a sibling branch its decision log does not yet name").

### C1 — the orchestrator design doc keeps the rebase-only PR step
Severity: C
Location: design.md § Files
Defect: `docs/design/agents/issue-work-orchestrator.md` says "PR – rebase on origin/main with line-by-line conflict resolution" and "Remote Sync … (fetch + fast-forward/rebase"; post-activity.md item 3 requires the docs to follow the change, and Files omits the file.
Proposed-edit: Files → Edited gains "`docs/design/agents/issue-work-orchestrator.md` — the PR line and the Remote Sync bullet".

### C2 — D1 item 3 names the verbs the UB-1 test forbids
Severity: C
Location: design.md § D1 item 3; § D6 `test_no_spec_approval_text_opens_a_pr`
Defect: D1 item 3 reads "no `create-pr`, no `mr create`, no `ci runs`, no `wait-run`"; written into a P-PUSH-D section, it turns the UB-1 row red, which asserts the absence of `create-pr` and `mr create` whatever surrounds them.
Proposed-edit: D1 item 3 → "**No PR or MR and no CI wait** (AC-1.3): nothing is opened, no run is looked up or awaited."; D6 UB-1 row adds "(these sections never name the PR verbs, not even negated)".

### C3 — D0 misstates when the TDD gate checks CI-OUTAGE MODE
Severity: C
Location: design.md § D0 first bullet
Defect: `gate_tdd._judge_push` returns allow at `is_implementation_phase` before any task, capture or outage check, so "or no task is marked `[x]`" and "Under CI-OUTAGE MODE the gate would ask for a full-suite capture" are false at spec approval; only `templates/githooks/pre-push` would run the suite.
Proposed-edit: "`_judge_push` allows a push outright while `Phase` is no implementation phase (`hooklib.is_implementation_phase`: IMPLEMENT/VERIFY); at spec approval the run is in `Phase: FIX`, so the spec push passes the gate unchanged. Under CI-OUTAGE MODE `templates/githooks/pre-push` would run the full suite: DL-008's skip avoids it."

### C4 — the design cites the decision log as it stood before DL-009 to DL-011
Severity: C
Location: design.md header, § D1 heading, § D2 closing paragraph, § D4 closing paragraph, § Residuals; requirements.md § Residuals
Defect: The header says "DL-001 to DL-008"; D2 calls its read "the one point where the design departs from the wording of a DL entry", which DL-009 already records; D4 and both Residuals say DL-007 allows the `/auto-work` set-aside, which DL-010 supersedes; D1's exit reading is DL-011's.
Proposed-edit: header "DL-001 to DL-011"; D1 heading "(…; DL-008, DL-011)"; D2 paragraph → "DL-009 replaces DL-005's `git show <branch>:<path>` read with the three-dot diff of step 2."; D4 and both Residuals "DL-007 also allows" / "DL-007 lets" → "DL-010 drops DL-007's set-aside:".

### C5 — the push-once Self-check still reads as covering every push
Severity: C
Location: design.md § D5.4 first bullet ("and the Self-check stay")
Defect: "## Self-check" of `ci-owns-the-test-suite.md` and of setup-kiro 8.34 opens "Before pushing, confirm: paired tests green and captured; the batch is complete rather than a probe", which the spec push (nothing built) cannot satisfy.
Proposed-edit: "… the Self-check's "Before pushing" reads "Before the batch push" in both copies; "One CI run per fix batch" step 4 stays (UB-2)."

### C6 — UB-10 names six modules as the tests that pin the edited files
Severity: C
Location: requirements.md § UB-10; design.md § Correctness Properties UB-10
Defect: `test/test_framework_settings_texts.py`, `test_framework_update_command_texts.py`, `test_no_ai_attribution_rule.py` and `test_github_api_comment_marker_properties.py` also read the edited files and are not named.
Proposed-edit: UB-10 → "Every test under `test/` that reads an edited file (among them …) SHALL CONTINUE TO pass."; property "the six named modules" → "those modules".

### D1 — "setup-kiro 9.4 to 9.7" spans 9.4a, which D5.5 edits
Severity: D
Location: requirements.md § Out of scope; design.md § D5.7
Proposed-edit: "setup-kiro 9.4 to 9.7" → "setup-kiro 9.4 and 9.5 to 9.7".

### D2 — D5.3's Claude push-once bullet omits the outage clause AC-4.1 and D6 pin
Severity: D
Location: design.md § D5.3 third bullet
Proposed-edit: append "; skipped while CI-OUTAGE MODE is declared".

### D3 — a host measurement in D0; prompts.md stops at DL-008
Severity: D
Location: design.md § D0 third bullet; prompts.md § Exchanges in this spec
Proposed-edit: delete "(exit 128, git 2.53.0.windows.1)" (the decision log holds the evidence); prompts.md appends the DL-009 to DL-011 decisions.

Verdict: NOT-READY
A=0 B=3 C=6 D=3
