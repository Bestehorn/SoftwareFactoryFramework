# Spec review: issue #99, design iteration 02 (delta), lane spec-review (completeness and consistency)

## Iteration-01 findings

- **B1 RESOLVED.** design.md § Operability "Deploy.": "once the operator has put the token in the token file (the one
  manual act), the run executes `python -m cdk.deploy deploy` and then `python scripts/run_checks.py --group e2e`."
  The E2E line of requirements.md and design.md § D9 keep "on the operator's machine", which names a place, not who
  runs it.
- **C1 RESOLVED.** AC-2.4: "WHEN a second entry is appended to the accounts file and both entries' version context keys
  are set, THE app SHALL synthesize exactly two more stacks". The Testing Strategy fixture uses "one fixed fake version
  id per entry".
- **C2 RESOLVED.** AC-6.6: "IF `synth`, `diff` or `deploy` runs and `shutil.which("cdk")` finds no CDK CLI, THEN THE
  command SHALL refuse before any step". D7 "Before any step": "a `None` executable for `synth`, `diff` or `deploy`
  raises `CdkCliMissingError`".
- **C3 RESOLVED.** D10 "add an account" and Operability "A new account": "check that `aws codebuild
  list-source-credentials` lists no GITHUB entry (plan §11 "The GitHub credential")". That plan section says "an import
  replaces it".
- **C4 RESOLVED.** D2 step 1: "Top-level keys other than `accounts` (the file's `_comment`) are ignored."
  `config/aws_accounts.json` has `_comment` at its top level.
- **C5 RESOLVED.** prompts.md § 2026-12-26 quotes "#99 comment of 2026-12-26 10:49" and "#99 comment of 2026-12-26
  11:37" as block quotes. I diffed them line by line against the bodies that `github_wrapper.py get-issue-comments 99`
  returned, and they match.
- **D1 RESOLVED.** AC-6.1: "run `cdk bootstrap aws://<account>/<region>` (DL-005); ...; run the verifier (DL-007)."
- **D2 RESOLVED.** Scope line: "tests under `test/cdk/` and `test/e2e/`, and `test/test_e2e_layout.py`".

## Cross-lane fixes (G1 to G6 and the accepted C items): no contradiction found

- **G1.** AC-2.2 cites DL-009. D3 ("no termination protection, DL-009"), Correctness Properties AC-2.2 ("account, region
  and tag") and Operability ("Neither stack is termination-protected") agree. No other termination-protection text is
  left in either file.
- **G2.** Testing Strategy "Oracles" bans only `cdk/settings.py` names. `TOKEN_PLACEHOLDER` (AC-8.6) and `app_command`
  (AC-6.2) are in `cdk/token_store.py` and `cdk/deploy.py` (D1 table), so no example breaks the rule. These match
  their criteria and D7:
  - AC-4.3's "no `ManagedPolicyArns`";
  - the one journal in "Fakes" and in AC-6.1;
  - AC-6.7's three-entry example;
  - AC-1.3's profile and type examples;
  - AC-6.6's session and `os.environ` checks.
- **G3.** The failing-path examples of AC-5.4 and AC-7.3 match three places:
  - D6 steps 3 and 4: `TokenStoreError` names only the entry and the error code;
  - D7: `DeployStepError` and the per-entry failure line;
  - D8: the webhook's `url`, `payloadUrl` and `secret` "appear nowhere".
- **G4.** These agree:
  - D7's `run(..., token_path)`, with `main` passing `TOKEN_FILE`;
  - the step table's `token_path=token_path`;
  - D6's `store_token(..., token_path=TOKEN_FILE)`;
  - "no test reads or writes `TOKEN_FILE`".

  The AC-6.6 examples that go through `main` can be met with `synth` or `verify`, which never reach the token store.
- **G5.** Correctness Properties AC-3.1 ("`Name`, `Description` and `Tags`") agrees with AC-3.1 and with D3's `Tags.of`.
- **G6.** See B1.
- **Accepted C items.** These agree across both files:
  - DL-010's version-id check: D7, Correctness Properties AC-6.6 and "Process launch";
  - the one-key ini: AC-7.4, D9 and Correctness Properties AC-7.4;
  - D7 raises `DeployStepError`;
  - the rotation ends with deleting the old token on GitHub: D10 and Security Considerations;
  - the execution role resolves the token: D5 item 2 and Security Considerations;
  - D1's shorthand note;
  - the Testing note in D10;
  - devops D1's `diff` sentence in D7;
  - the two Residuals sections, which are identical and within the 10-line cap.
- **References.** Every new reference resolves:
  - `.claude/rules/per-worktree-venv.md` and `.claude/rules/dependencies.md`;
  - `scripts/run_tests.py` `COVERAGE_SOURCE`;
  - `scripts/run_checks.py` `BANDIT_PATHS`, `LINT_PATHS` (names `cdk`) and `e2e_argv` (`-o addopts=`);
  - plan §11 "Not verified" (the webhook delivery log), "Who gets a runner" item 2 and step 1 (L-9D07B6EF);
  - DL-001 to DL-010.

## Findings

### C1 — The Introduction still says adding an account is "one entry in the file and the same command"
Severity: C
Location: requirements.md § Introduction; design.md § Operability "A new account", § D10 "add an account"
Defect: The iteration-01 fix (devops C1, merged with spec-review C3) puts two steps before the entry: a quota raise in
the region, and a read-only check of the region's source credentials. The Introduction still reads "Adding an account
is one entry in the file and the same command."
Material-because: not material. requirements.md § Out of scope already excludes "the region and quota check" (plan §11
step 1), and the credential check writes nothing.
Proposed-edit: in the Introduction, change the sentence to "Adding an account is one entry in the file and the same
command, once its region meets plan §11 step 1 (`docs/aws-runner.md`)."

### D1 — The AC-6.6 example does not say which commands it refuses
Severity: D
Location: design.md § Correctness Properties AC-6.6
Defect: After the C2 fix, AC-6.6 refuses a missing CLI only under `synth`, `diff` and `deploy`. The example still
reads "no executable is refused with nothing recorded".
Material-because: not material (wording).
Proposed-edit: "under `synth`, `diff` and `deploy`, no executable is refused with nothing recorded".

### D2 — Two mapping rows leave out the verifier that the examples now name
Severity: D
Location: design.md § Acceptance Criteria Mapping, rows AC-8.1 and AC-8.6
Defect: Correctness Properties give the verifier two checks: AC-8.1's markers and self-reference, and AC-8.6's README
row (test-architect C8 and C9). The rows' Test column lists only "CI `verify` job" and `test/cdk/test_token_store.py`.
Material-because: not material (wording).
Proposed-edit: append "; verifier" to the Test column of both rows.

CLEAN

Verdict: READY (A+B = 0)
