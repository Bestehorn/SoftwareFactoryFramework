# Standards review — issue #105 design, iteration 01

### B1 — The GitLab sibling lookup lists closed issues
Severity: B
Location: design.md § D3 step 3b.b; § D0 (wrapper bullet); § D6 phrase group P-MT-D
Defect: `issue list --labels <label>` sends no state. `gitlab_api/commands/issue.py` `_register_reads` gives
`--state` no default, `list_issues` passes `args.state` through, and the registry drops a `None` value. GitLab
"List all project issues" (`docs/api-reference/gitlab/rest/plan.md`) defaults `state` to `all`. So on GitLab a
closed issue that still carries the label counts as a sibling. GitHub `list-issues` defaults to `open`
(`issues.py` `OPTION_STATE`, default `ISSUE_STATE_OPEN`).
Material-because: AC-3.1 and the Glossary "Sibling branch … whose issue N is open". On GitLab, a closed issue's
remaining branch is test-merged, noted on the issue (AC-3.4) and can hold the batch push (AC-3.5).
Proposed-edit: D3 3b.b "(GitLab `issue list --labels <label>`)" → "(GitLab `issue list --state opened --labels
<label>`; GitHub `list-issues` lists open issues by default)". D6 P-MT-D `issue list --labels` →
`issue list --state opened --labels`. D0 "`issue list --labels`" → "`issue list --state opened --labels`".

### B2 — The `/issues-work` lifecycle summary still rebases the pushed branch at the PR step
Severity: B
Location: design.md § D5 (no entry), § Files, § D6 old phrases; requirements.md § Out of scope (not named there)
Defect: `clients/claude/commands/issues-work.md` "## The lifecycle to run" keeps "PR (rebase, line-by-line conflict
resolution, push, open, …)". The design rewrites the same summary in setup-claude Part 13.3 ("rebase on origin/main
with line-by-line" leaves) and in `clients/claude/README.md` ("the PR rebase" leaves), but it does not list this
file. After the change, this is the only worker text that still tells the PR step to rebase.
Material-because: AC-1.6 ("WHILE the issue branch is pushed … SHALL never rebase or force-push it") is
contradicted for `/issues-work` runs, and AC-5.1 leaves one Claude text that describes the PR-step Remote Sync
unpinned.
Proposed-edit: add to D5.3: "`clients/claude/commands/issues-work.md`, '## The lifecycle to run' — 'PR (rebase,
line-by-line conflict resolution, push, …' → 'PR (Remote Sync: `origin/<main>` merged into the pushed branch,
rebased only before its first push, the `git merge-tree --write-tree` test-merge and its reaction, line-by-line
conflict resolution, push, …'. AC-1.6, AC-3; P-MT; leaves 'PR (rebase,'." Add the file to § Files (Edited). Add to
the D6 old phrases: "issues-work lifecycle — `PR (rebase,`".

### B3 — The rewritten Step 5 still asks for a decision-log entry at a phase transition
Severity: B
Location: design.md § D5.1, Step 5 (the confirm bullet)
Defect: Today's confirm bullet ends "Post a short progress comment … and append a `DL-NNN` entry". D5.1 rewrites
that bullet (adds the `log origin/<branch>..HEAD` evidence and the D1 note) but does not list the DL clause among
the phrases that leave. Spec approval and the spec push are a phase transition with no choice between
alternatives. D3 already removes the per-sync entry for the same reason.
Material-because: unmaintainable-by-rule `agent-state-convention.md` §2 rule 4 ("An entry is NOT owed for a phase
transition … a log that narrates the run is a defect of the log"). With the clause kept, every spec approval writes
a narration entry.
Proposed-edit: D5.1 Step 5, after "the confirm bullet adds the `git -C <worktree> log origin/<branch>..HEAD`
evidence and the note of D1 item 5", insert "and drops 'and append a `DL-NNN` entry'". In "leaves", add "and
append a `DL-NNN` entry".

### C1 — The design cites decisions that DL-009 and DL-010 superseded
Severity: C
Location: design.md header ("DL-001 to DL-008"); § D2, last paragraph; § D4, last paragraph; requirements.md
§ Residuals, first bullet; prompts.md § Exchanges in this spec
Defect: D2 says the design "departs from the wording of a DL entry; the conductor owns the record of it", but DL-009
is that record (it supersedes DL-005's read form). D4 and the requirements Residuals cite DL-007's set-aside, which
DL-010 supersedes. prompts.md ends at "stating DL-001 to DL-008" and lists no exchange for the DL-009/DL-010
revision, which touched both documents (`document-user-prompts.md` rule 2).
Proposed-edit: header → "DL-001 to DL-010". D2 last paragraph → "DL-009 replaces DL-005's `git show
<branch>:<path>` read with the three-dot diff of step 2, which shows the same spec text." D4 last paragraph →
"A loop run waits the same way (DL-010, superseding DL-007's set-aside): SELECT step 1 discards every in-progress
issue, the run's own included (Residuals)." Requirements Residuals: "DL-007 lets" → "DL-007 let (superseded by
DL-010)". The conductor appends the DL-009/DL-010 exchange to prompts.md.

### C2 — `list-issues` stops at 30 issues by default
Severity: C
Location: design.md § D3 step 3b.b
Defect: `github_api/commands/issues.py` `LIST_LIMIT_DEFAULT = 30`. `cmd_list_issues` stops printing once it
reaches `--limit` and gives no notice, so a fleet with more claimed issues than that leaves some siblings out of
the test-merge.
Proposed-edit: "`list-issues --labels <label>`" → "`list-issues --labels <label> --limit <a bound above the
claimed issues>`".

### C3 — D1 item 3 drops half of the precedent it cites
Severity: C
Location: design.md § D1 item 3 ("as `ci-owns-the-test-suite.md` treats a lapsed push credential")
Defect: The cited section keeps the work going and also says to "ask ONCE in the five-line shape of
`continuous-work.md`, naming the exact command the operator must run". D1 keeps only the first half, so a spec push
refused for a lapsed credential is not reported until the batch push.
Proposed-edit: append "; a refusal for a lapsed credential is asked once, in that rule's five-line shape, naming
the command the operator must run".

### C4 — The kept Self-check reads against the spec push
Severity: C
Location: design.md § D5.4 ("One CI run per fix batch step 4 and the Self-check stay (UB-2)")
Defect: `ci-owns-the-test-suite.md` "## Self-check" reads "Before pushing, confirm: paired tests green and captured;
the batch is complete rather than a probe". The new exception bullet says a spec push owes no paired tests, so the
kept Self-check line contradicts the bullet in the same file and in its 8.34 copy.
Proposed-edit: in D5.4, after the ci-owns bullet, add: "the Self-check's 'Before pushing, confirm' reads 'Before a
batch push, confirm' (here and in 8.34); its checks stay (UB-2)."

Checked and conforming: every wrapper verb and flag the design names exists in the product wrappers (`list-prs
--head/--state`, `mr list --source-branch/--state opened`, `ci runs --sha`, `wait-run … --timeout-seconds`,
`pipeline wait <id> --timeout-seconds`, `get-pr <n>`, `mr get <iid>`, `list-issues --labels`), as do
`ci_outage_mode.py status --quiet` and `framework_settings.py get delivery.steward.overlap_exempt_paths`. Every
edited file is a product file (`config/toolchain.json`). The `SIBLING_MERGE:` line is a plain field and is not
seeded (run-identity.md §3, §4). The waits are foreground and bounded, there is no force push and no environment
variable (DL-009). The test layout follows the five existing `*_texts.py` modules. The spec artefacts are within
the tier-M byte caps.

Verdict: NOT-READY — NOT-CLEAN (0 A, 3 B)
A=0 B=3 C=4 D=0
