# Spec review: issue #99, design iteration 01, lane spec-review (completeness and consistency)

### B1 — The deploy is assigned to the operator, though the ask leaves them only the token
Severity: B
Location: design.md § Operability, "Deploy."
Defect: "The operator, from merged main in the venv ... the token in the file, then `python -m cdk.deploy deploy`"
makes a person run the deploy and, after it, the end-to-end check. requirements.md § Introduction says "The one manual
act left is the GitHub token", and the operator's answer (§ User Prompts, #99 comment 8123716714) is "yes" to "Shall I
create the runner role and the webhook filter group with the dev profile?".
Material-because: it contradicts the ask's condition that only the token's value stays the operator's. It also makes
the E2E evidence of AC-7.4 wait for a person to run a command, which `.claude/rules/always-test-e2e.md` ("No human step
is ever part of a test") and `.claude/rules/continuous-work.md` ("waiting for a human to run something you can run")
rule out.
Proposed-edit: replace the first sentence of the "Deploy." bullet with: "**Deploy.** From merged main, in the venv,
with Node.js 22 or later, the CDK CLI and the entry's profile on the machine: once the operator has put the token in
the token file (the one manual act), the run executes `python -m cdk.deploy deploy` and then
`python scripts/run_checks.py --group e2e`." `docs/aws-runner.md` (D10) keeps the same commands for whoever runs them.

### C1 — AC-2.4 counts two new stacks where AC-2.1 builds one
Severity: C
Location: requirements.md § Requirement 2, AC-2.4
Defect: AC-2.1 adds an entry's runner stack only when that entry's version context key is set. Appending an entry
without the key therefore synthesizes one more stack, not "exactly two". design.md § Correctness Properties AC-2.4
silently passes a version id for each entry.
Proposed-edit: "WHEN a second entry is appended to the accounts file and the version context keys of both entries are
set, THE app SHALL synthesize exactly two more stacks, that entry's, ..." (rest unchanged).

### C2 — AC-6.6 refuses `verify` without the CDK CLI; D7 does not
Severity: C
Location: requirements.md § Requirement 6, AC-6.6; design.md § D7 "Before any step"
Defect: AC-6.6 refuses every command when `shutil.which("cdk")` finds nothing. D7 raises `CdkCliMissingError` only for
`synth`, `diff` and `deploy`, and `verify` runs no process (design.md § Correctness Properties AC-6.4).
Proposed-edit: AC-6.6: "IF `synth`, `diff` or `deploy` runs and `shutil.which("cdk")` finds no CDK CLI, THEN THE
command SHALL refuse before any step; THE command SHALL run the CLI from the repository root with a fixed argv, no
shell and no environment variable set."

### C3 — "Add an account" does not mention the region's one GitHub credential
Severity: C
Location: design.md § D10 (`docs/aws-runner.md`, "add an account"); design.md § Operability "A new account"
Defect: AC-1.4 only checks account and region pairs inside the file. A new entry in a region whose
`list-source-credentials` already lists a GITHUB credential (for example the gateway's in us-west-2) would either
replace that credential or fail. Plan §11 "The GitHub credential" says: "an import replaces it", "a second one declared
through CloudFormation fails". The add-an-account step does not say so. (The `dev` region was read empty:
`aws codebuild list-source-credentials --profile bestehorn-learning --region eu-central-1` returned
`"sourceCredentialsInfos": []`.)
Proposed-edit: in D10, "add an account (an entry in `config/aws_accounts.json` through a PR, in a region whose
`aws codebuild list-source-credentials` lists no GITHUB entry, plan §11 'The GitHub credential'; then
`deploy --env <name>`)", and the same clause in Operability "A new account".

### C4 — The loader's handling of top-level keys other than `accounts` is not stated
Severity: C
Location: design.md § D2 step 1; requirements.md § Requirement 1, AC-1.2
Defect: `config/aws_accounts.json` holds a top-level `_comment`. D2's "Other keys are ignored" covers only an entry's
keys. A loader that refuses unknown top-level keys would still meet AC-1.2 but would refuse today's file, which UB-6
says stays unchanged.
Proposed-edit: append to D2 step 1: "Top-level keys other than `accounts` (the file's `_comment`) are ignored."

### C5 — prompts.md does not hold the assistant's responses
Severity: C
Location: prompts.md § 2026-12-26
Defect: `.claude/rules/document-user-prompts.md` rule 2 requires prompts.md to capture "every user message and every
assistant response". The configuration list of #99 comments of 2026-12-26 10:49 and 11:37 appears there only as a
pointer.
Proposed-edit: paste those two comments verbatim under § 2026-12-26.

### D1 — AC-6.1 cites the bootstrap decision at the verifier step
Severity: D
Location: requirements.md § Requirement 6, AC-6.1
Proposed-edit: "...; run `cdk bootstrap aws://<account>/<region>` (DL-005); ...; run the verifier (DL-007)."

### D2 — The scope line leaves out `test/test_e2e_layout.py`
Severity: D
Location: requirements.md header ("Scope")
Defect: design.md § Files creates `test/test_e2e_layout.py`, which is in neither `test/cdk/` nor `test/e2e/`.
Proposed-edit: "tests under `test/cdk/` and `test/e2e/`, and `test/test_e2e_layout.py`".

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
