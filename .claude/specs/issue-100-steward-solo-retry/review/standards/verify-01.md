# Standards review — VERIFY iteration 01 — issue #100

Scope: part 1 `origin/main...issue-100-steward-solo-retry-exempt-files` (d602260) and part 2
`issue-100-steward-solo-retry-exempt-files..issue-100-steward-forge-test` (44a59b8).

### STD-V-B1 — new and changed call sites pass arguments positionally
Severity: B
Location: `src/payload/scripts/merge_steward.py` § `Steward.land`, `Steward.after_red_train`, `overlap_exempt`,
`_refuse_exempt_paths`, `Steward._finish_solo`, `Steward._judge_solo`, `Steward._choose`;
`src/payload/test/test_merge_steward.py` § `batch_and_index`
Defect: This diff adds or edits call sites that pass arguments positionally even though each callee accepts
keywords. That breaks coding-standards.md rule 4 ("Named parameters at all call sites") and design.md § D5 ("every
new or changed call site names its arguments"). The sites are:
- `land` passes `culprit_train.prs[-1], url` positionally to `after_red_train`, in the call it edited to add `solo=`.
- The edited `retry =` line of `after_red_train` calls `self.s.label("retried_label")`; the new code elsewhere writes
  `self.s.label(key="retried_label")`.
- `overlap_exempt` and `_refuse_exempt_paths` make three `.split(PATH_SEPARATOR)` calls. The product modules that
  follow the rule write `split(sep=...)` (`framework_settings.py`, `framework_update_issue.py`,
  `github_api/commands/issues.py`).
- There are seven new `self.report.say(f"...")` calls; the callee is `def say(self, text: str)`.
- The test helper calls `branch.rsplit(TRAIN_INDEX_SEPARATOR, 2)`.
The module's existing positional calls are outside this change.
Material-because: unmaintainable-by-rule coding-standards.md (rule 4); the approved design's own D5 sentence commits
the change to it.
Proposed-edit: In `land`: `self.after_red_train(number=culprit_train.prs[-1], url=url, errored=state in ("error",
"cancelled"), train_sha=culprit_train.sha, solo=culprit_train.solo)`. In `after_red_train`: `retry = not solo and
allowed and self.s.label(key="retried_label") not in pr.labels`. In `overlap_exempt`: `path.split(sep=PATH_SEPARATOR)`
and `pattern.split(sep=PATH_SEPARATOR)`. In `_refuse_exempt_paths`: `entry.split(sep=PATH_SEPARATOR)`. In `_finish_solo`
(one call), `_judge_solo` (four) and `_choose` (two): `self.report.say(text=f"...")`. In `batch_and_index`:
`branch.rsplit(sep=TRAIN_INDEX_SEPARATOR, maxsplit=2)`. The `self._do(...)` calls in `_end_retry` stay as they are:
`_do(self, what, action, *args)` takes varargs, so its arguments cannot be named.

### STD-V-C1 — the 'merge_steward queue list' ledger row names no record of its analysis
Severity: C
Location: `docs/findings-ledger.md` § row 'merge_steward queue list' (added in 157738a)
Defect: The row's evidence cell names only code (`merge_steward.py queued_prs, eligibility`). issue-filing-discipline.md
says "The analysis lives in the decision log or the issue, and the row names where". Every other row of the active
ledger names a spec artefact, a review file, an issue or a CI run. Nothing records this finding: not the spec's
design, decision log or review files (a Grep for "queue list", "fresh read", "unlabelled" and "list lag" finds
nothing), and not the commit message of 157738a.
Material-because: ambiguous conformance with issue-filing-discipline.md § The findings ledger; not gating.
Proposed-edit: Append a decision-log entry recording the downgraded observation (agent-state-convention.md §2 rule
4). Then, as the 'forge S4 scope' rows do, append a later row for the same subject with
`python scripts/memory_compile.py ledger add --subject "merge_steward queue list" ... --evidence "#100
decisions/decision-log.md DL-<n>; merge_steward.py queued_prs, eligibility"`, keeping it at most 240 bytes.

## No other finding

Every other check I ran against the rules and the codebase's conventions came out clean:
- **Attribution.** The six commits of `origin/main..issue-100-steward-forge-test` carry no trailer and no tool name,
  and their subjects are imperative and at most 66 characters.
- **Toolchain.** Neither diff touches a path that `config/toolchain.json` installs. `clients/common/docs/delivery.md`
  is the edited file, not `.claude/docs/delivery.md`, and `.claude/specs/issue-100-…` is not listed.
- **Stack and dependencies.** `fnmatch`, `ntpath` and `string` are standard library. The `hypothesis` import in
  `test_merge_steward.py` has precedent in `test_framework_update_check.py` and `test_framework_update_issue.py`. It
  is declared in `pyproject.toml` (dev), and projects get it from the Part 4 dev table of `prompts/setup-kiro.txt`,
  which `setup-claude.txt` defers to.
- **Constants.** The new names are constants: `TRAILER_SOLO`, `SOLO_PASSED_MARK`, `STEWARD_OVERLAP_EXEMPT_PATHS`,
  `KEY_STEWARD_OVERLAP_EXEMPT_PATHS`, `PATH_SEPARATOR` and `EXEMPT_*`. The forge module reads every JSON member through
  `FIELD_*` or `MEMBER_*` constants. The test module's `{"steward": ...}` literals follow its existing rows.
- **Reporting.** The steward's new lines go through `Report.say` (DL-008). The forge module uses `logging` and has no
  `print`.
- **Lint.** I ran `ruff check` and `ruff format --check` (from stdin, no cache) on part 2's
  `test/forge/forge_merge_steward.py` and `test/test_forge_suite_layout.py`: "All checks passed!" and exit 0 for each.
  Part 1's `evidence/green/checks.txt` shows 5 checks passed, 0 failed.
- **Ledger.** The three new rows are 234, 196 and 214 bytes, each with the six cells of every other row.
- **Docs.** The §3 paragraph and §4 rows of `delivery.md`, `docs/forge-suite.md` (the opening paragraph, the Actions
  and Workflows rows, the "Not needed" sentence, the organization setting) and the map's forge-suite line match D11,
  D12 and the code. The map is 15,078 bytes.
- **Design.** The code matches D1 and D3 to D10:
  - `overlap_exempt`, `_train_states` and `_end_retry` are keyword-only.
  - `build(..., *, solo=False)` and `after_red_train(..., solo=False)` have the designed signatures.
  - The batch is built before the solo train.
  - A full batch skips only ordinary PRs.
  - `_landing_due` counts the ordinary batch beside a solo train.
  - The D1 meaning text, both D8 meaning texts, and the D6 and D7 comment texts appear in the code word for word.
- **Tests.** The tests live in their suites, their captures go through `scripts/run_tests.py`, and the forge test owns
  an ephemeral `sff-test-*` repository (testing.md rules 1, 4 and 5).

NOT-CLEAN (0 A, 1 B)

A: 0, B: 1, C: 1, D: 0
Verdict: NOT-READY
