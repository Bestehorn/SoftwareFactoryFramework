# Spec review — issue #85 — design iteration 01 (spec lens)

### B1 — The ladder doc this repository reads names a verb its installed wrapper lacks
Severity: B
Location: design.md § D9 (the `docs/ci-capacity-ladder.md` Rung 0 bullet); requirements.md § AC-7.1
Defect: `docs/ci-capacity-ladder.md` is not in `config/toolchain.json`, and the installed `.claude/rules/remote-ci-must-pass.md` sends this repository's sessions to it the moment CI cannot run. The D9 edit therefore applies at merge. The installed `scripts/github_wrapper.py` has no `ci` group (no `ci_group.py` under `scripts/github_api/commands/`), so it refuses `ci runs` with exit 2 until a release holding the verbs is promoted. design.md § Residuals already holds `.claude/commands/git-push.md` back for this reason but leaves this file out.
Material-because: regression. Between merge and promotion, Rung 0 tells this repository's sessions to run a command that fails, because they run on the installed release (`project-specific.md` rule 2).
Proposed-edit: in D9, replace the bullet's first clause with "`prompts/setup-kiro.txt`'s copy of Rung 0: the run of the head SHA is `ci runs --sha <sha>`; in both Rung 0 copies, "Quote the `runner_name=… labels=… steps=N` lines" is restated as …" (the rest unchanged). Add to design.md § Residuals: "`docs/ci-capacity-ladder.md` Rung 0, read here on the installed wrapper, gains `ci runs --sha <sha>` when the release holding the verbs is promoted, as `.claude/commands/git-push.md` does." In AC-7.1, replace "`docs/ci-capacity-ladder.md` Rung 0" with "the Rung 0 copy in `prompts/setup-kiro.txt`". In Correctness Properties AC-7.1, delete the `ci runs --sha` `PRESENT_ROWS` row for `docs/ci-capacity-ladder.md` and keep both `ABSENT_ROWS` rows.

### B2 — The one `cut` value hides a later bound behind `--max-runs`
Severity: B
Location: design.md § D6 steps 1 and 5; § D8, `ci grep` `cut`
Defect: Step 1 sets the `"--max-runs"` cut when the runs are selected. With the defaults this happens whenever no run id is given and the repository holds more than one run. Step 5 then prints "One cut ...: the first met", so a later `--max-hits`, `--max-jobs` or `--max-bytes` stop inside the searched runs is never stated.
Material-because: AC-4.2. A bound was reached and its cut is not stated, so a reader of `"cut": "--max-runs"` takes the searched run's hits as complete.
Proposed-edit: in D6 step 5, replace "One cut is printed: the first met." with "`cut` names every bound met, in the order met." In D8, replace the `ci grep` cut with `"cut": ["--max-runs" | "--max-jobs" | "--max-hits" | "--max-bytes", ...]`, an empty list when no bound was met. In the Testing Strategy forge case and Correctness Properties AC-4.2/AC-6.1, `ci grep`'s "no cut" becomes `"cut": []`. Add an AC-4.2 case where `--max-runs` and `--max-hits` are both met and both are named.

### C1 — The byte bound reads differently in the glossary and in D4/D6
Severity: C
Location: requirements.md § Glossary "Bound"; design.md § D4 `--max-bytes`, § D6 step 3
Defect: The glossary calls a bound "the most ... log bytes the log-search verb handles". D6 reads a whole log past `--max-bytes` and only refuses the next read, which AC-3.3 ("in full") requires.
Proposed-edit: append to the glossary's "Bound": "; the byte bound is checked before each log request, and a log is read whole (AC-3.3)".

### C2 — Whether an unretrievable read counts toward `--max-jobs` is open
Severity: C
Location: design.md § D6 step 5 ("logs read equal `--max-jobs`")
Defect: "Logs read" does not say whether a failed read counts. If it does not, the number of log requests is unbounded whenever reads fail.
Proposed-edit: replace "logs read equal `--max-jobs`" with "log requests sent, unretrievable ones included, equal `--max-jobs`".

### C3 — AC-1.2's stopping condition differs from D5's
Severity: C
Location: requirements.md § AC-1.2; design.md § D5
Defect: AC-1.2 stops reading when the verb "holds as many runs as its limit". D5 reads until it holds one run more (for AC-1.3), and says so as "the design's reading".
Proposed-edit: in AC-1.2, replace "until it holds as many runs as its limit" with "until it holds one run more than its limit".

### C4 — GitHub's "newest first" order rests on no documented source
Severity: C
Location: design.md § D5 (GitHub rows); requirements.md § AC-1.2
Defect: `docs/api-reference/github/rest/actions.md` "List workflow runs for a repository" documents no order and no sort parameter. D5's evidence is `list-runs`' help text "List recent workflow runs", and no test can fail on the order: the fakes serve the order they are scripted with, and AC-6.1 has no run. `merge_steward.py` `ci_state` picks a run by `run_number`, not by list order.
Proposed-edit: in D5, replace "the order `cmd_list_runs` already prints as "recent workflow runs"" with "an order GitHub's record does not document". Add a Residuals line: "GitHub's run-list order is undocumented; AC-1.2's newest-first rests on it."

### C5 — The spec directory has no `prompts.md`
Severity: C
Location: spec directory (`prompts.md`)
Defect: `document-user-prompts.md` item 2 requires `prompts.md`. Every other spec under `.claude/specs/` has one; this one holds only `prompt.md` and `qa_log.md`.
Proposed-edit: create `prompts.md` holding the issue #85 `## Ask` quote as the one user prompt and the `qa_log.md` note that no interview took place.

### C6 — The attribution property's reference matches the cursor rule only on ordered input
Severity: C
Location: design.md § Correctness Properties AC-3.4 (GitHub property)
Defect: "The first step in `number` order whose `completed_at` is null or at least it" gives the same answer as D7's forward-only cursor only when the steps' `completed_at` never decreases in `number` order and the line seconds never decrease. Without that constraint, a generator produces cases where the two disagree.
Proposed-edit: append "; the generator draws step times non-decreasing in `number` order and line seconds non-decreasing, as a job log is written".

### C7 — The AC-5.1 entry claims a `main` case for criteria proven only by the parser comparison
Severity: C
Location: design.md § Correctness Properties AC-5.1; requirements.md § AC-5.1
Defect: The entry says "every criterion of Requirements 1 to 4 has a `main` case on both fakes". AC-2.1 and AC-4.1 rest on the parser comparison only.
Proposed-edit: in AC-5.1 (requirements), replace "For every criterion of Requirements 1 to 4" with "For every criterion of Requirements 1 to 4 but AC-2.1 and AC-4.1, which AC-5.2's parser test proves,". Restate the design entry to match.

### D1 — `search_lines` is not among D2's contents
Severity: D
Location: design.md § D2 (`_ci_contract.py` holdings)
Defect: The Testing Strategy, Correctness Properties AC-3.1/AC-3.4 and the mapping name `search_lines`, but D2's list of `_ci_contract.py` contents does not.
Proposed-edit: in D2, after "the shared normalisation of D7 (`split_log`, `strip_ansi`);", insert "the matcher `search_lines`;".

### D2 — The new test module names leave the package's convention
Severity: D
Location: design.md § Testing Strategy
Defect: `src/payload/test/` names a test module after the package module it covers (`test_github_api_call.py` and `test_gitlab_api_call.py` cover `commands/call.py`). `test_github_ci_group.py` and `test_gitlab_ci.py` do not follow this.
Proposed-edit: rename them `test_github_api_ci_group.py` and `test_gitlab_api_ci.py` throughout the design.

NOT-CLEAN (0 A, 2 B)
