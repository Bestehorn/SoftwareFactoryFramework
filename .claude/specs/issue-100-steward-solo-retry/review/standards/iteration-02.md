# Standards review — design iteration 02 (delta) — issue #100

## Iteration-01 findings

- **STD-B1 — RESOLVED.** § Overview now ends "part 2 (AC-5) needs the test token's new permissions (`qa_log.md` Q-001);
  both merge together." § D13 Merging: "Parts 1 and 2 merge together, so the steward's new behaviour ships with its
  end-to-end check (`always-test-e2e.md`). Part 1 merges alone only if the operator answers Q-001 with "leave the token
  as it is"; AC-5 then stays open on the issue." DL-009 records it and supersedes DL-002's delivery sentence. Part 1
  "is not merged before Q-001 is answered", so no runtime change reaches the trunk ahead of the operator's choice.
- **STD-B2 — RESOLVED.** DL-008 records the decision ("The steward's new report lines go through the module's existing
  `Report.say`, not `logging`") with both alternatives, its driver and its evidence. The evidence holds:
  `merge_steward.py` `Report.say` prints, and the module imports no `logging`. § Decisions has the row "| D10 | New
  report lines use `Report.say`, not `logging` | the module's one reporting path; the print is pre-existing (DL-008) |".
  § Residuals names the findings-ledger row 'merge_steward reporting' (DL-008), and `docs/findings-ledger.md` holds
  that row with status `open`, one line, in the tool's column shape. § D10 cites DL-008.
- **STD-C1 — RESOLVED.** § D5: "The pseudo-code abbreviates its calls: every new or changed call site names its
  arguments (coding-standards.md rule 4), and `_train_states` is keyword-only, like `overlap_exempt` and
  `_end_retry`." § D6 types `_end_retry(*, number: int, url: str, train_sha: str)` as keyword-only, and § D7 says of
  `solo`: "call sites name it".
- **STD-D1 — RESOLVED.** § D8 now ends: "this steward builds a solo train for a PR that an older steward labelled
  `retried_label`."

## Edited sections (D5 to D13, Operability, Residuals, Testing Strategy)

I found no new A or B finding. Checked against the rules and the codebase:
- **Constants.** `TRAILER_SOLO` and `SOLO_PASSED_MARK` follow the existing pattern (`CULPRIT_MARK`, `RETRY_MARK`,
  `TRAILER_RE`).
- **Reuse before new abstractions** (design-principles.md rule 2). `_train_states` is today's reading of train states,
  factored out. The solo drop reuses `after_red_train` and `_return_issue`.
- **Cited symbols.** `_fresh_batch`, `_landing_due`, `_landed_upto`, `_still_landable`, `trains_in_flight`,
  `delete_trains`, `after_landing` and `after_batch_landed` all exist in `merge_steward.py`.
- **Breaking change** (design-principles.md rule 3). The downgrade constraint is flagged explicitly in § Operability,
  and § D8 points to it.
- **Toolchain** (project-specific.md rule 1). `.github/workflows/ci.yml` is unchanged (§ D12).
- **Findings ledger** (issue-filing-discipline.md). Rows go through `memory_compile.py ledger add` (§ D11).
  `promoted #N` has a precedent in the ledger's `gitlab_api package` rows.
- **Dependencies.** Hypothesis is already in `[project.optional-dependencies] dev` in `pyproject.toml`. `fnmatch` is
  standard library (dependencies.md, tech-stack.md).
- **Test helpers.** `FakeHost._maybe_fail` exists and `issue_comment` calls it. `TODAYS_STEWARD_DEFAULTS` exists in
  both test modules § Files names.
- **Forge test.** A `tempfile.mkdtemp` workspace and a by-path module load that restores `sys.path` have precedents in
  `test/forge/conftest.py` and `ephemeral.product_wrapper`. The test runs on an ephemeral `sff-test-*` repository
  (testing.md rule 5).
- **Test runs** go through `scripts/run_tests.py`, and the end-to-end check is named with its job, `forge` in
  `.github/workflows/ci.yml` (always-test-e2e.md).
- **Unchanged-behaviour tests.** Two existing tests change their expectation, and this spec states why (AC-3.2, AC-1.2)
  (tests-must-not-fail.md).
- **Scope freeze** (proportionality.md). The requirement ids are the ones the iteration-01 coverage table lists, so no
  acceptance criterion was added.
- **Caps** (proportionality.md). § Residuals is within its 10 lines, and both artefacts are under their tier-M byte
  caps.

### STD-C2 — "Merge together" does not say how part 2 reaches the trunk
Severity: C
Location: design.md § D13 (Part 2, Merging)
Defect: Part 2 "waits on a pushed branch with no PR", and the repository merges through PRs (CLAUDE.md "merge mode
direct"). Nothing says whether part 2 joins part 1's PR or gets its own PR merged in the same step. With two PRs, part 1
lands one merge ahead of its end-to-end check.
Material-because: ambiguous conformance with always-test-e2e.md (the runtime change ships with its check); a
clarification, not gating.
Proposed-edit: In § D13 Merging replace "Parts 1 and 2 merge together, so" with "Parts 1 and 2 merge together: once
Q-001 is answered, part 2's commits go onto part 1's branch and that one PR merges, so".

CLEAN

A: 0, B: 0, C: 1, D: 0
Verdict: READY
