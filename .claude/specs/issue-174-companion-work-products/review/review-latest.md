# Review — issue #174, design iteration 02 (delta, commit e53e94d)

| Lane | Verdict | A | B |
|---|---|---|---|
| spec-review | READY | 0 | 0 |
| test-architect | NOT-READY | 0 | 3 |
| standards | READY | 0 | 0 |
| best-practice | READY | 0 | 0 |
| security | READY | 0 | 0 |
| devops | NOT-READY | 0 | 1 |

Every iteration-01 A and B finding is resolved. The four new B findings come from two root causes.

1. **The merge D9 resolves by hand runs outside `companion.lock`.**
   - Another session's `companion commit` must not unstage or abort that merge. D7 step 5 refuses, exit 1 naming the merge in progress, while `MERGE_HEAD` is present.
   - D7 step 6 unstages nothing while `MERGE_HEAD` is present, and aborts only a merge the same call started.
   - The Error-handling row names the refusal.
   - D5's claim that the lock serialises every write is restated to match.
   - Findings: devops O8 (B); spec-review C2.
2. **Test fixtures that fail a correct implementation, or miss a defect.**
   - Every companion checkout a test makes, and every checkout the scripts commit in during a test, is configured with a committer identity, as `World.configure_identity` does (`test/forge/ephemeral.py` `COMMIT_IDENTITY` is the precedent), so the scripts' own commits run on a CI runner with no global identity.
   - End-to-end step 2 lists Rule 8's exclude entries, so step 6's stray ledger is ignored.
   - A bind row runs with the bind's own record already present, the re-run that setup makes.
   - Findings: test-architect B1, B2, B3.

Fix every B finding, and the cheap C and D findings, each as its lane file proposes:

- **Merges git refuses before starting.** D5's standard error carries git's folded standard error. D9 Step 5's first exit-3 branch reads "a failed fetch, a merge git refused before starting, or a failed push" (devops O9, best-practice C2, spec-review C1).
- **spec-review:**
  - **C3:** the fixed-path ignore checks are restored beside the per-file check.
  - **C4:** the re-run claim is limited to a seeded `.gitignore` that passes.
  - **C5:** Part 11 item 12 checks the ledger where it was made.
  - **D1:** `--message-file`.
- **test-architect:**
  - **C1:** the staged-path row also asserts the path is still staged.
  - **C2:** the machine files are present for the ignore refusals.
  - **C3:** a junction on Windows.
- **standards C-08:** the `<user>@` removal is `install_mode`'s own step, and `strip_user_information` is unchanged.
- **best-practice C1:** only the deny rule uses the `//` form.
- **security:**
  - **C1:** the deny rule is written before the bind.
  - **C2:** the sentence on what `additionalDirectories` loads.
  - **C3:** a destination that is a symbolic link is judged by its own resolved path.

Scope is frozen at the issue's acceptance criteria. Every fix restates or removes text; none adds a requirement, a mechanism or a protocol.
