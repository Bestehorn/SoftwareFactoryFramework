# Review — issue #174, design iteration 01 (commit a5a72e9)

| Lane | Verdict | A | B |
|---|---|---|---|
| spec-review | NOT-READY | 0 | 5 |
| test-architect | NOT-READY | 1 | 6 |
| standards | NOT-READY | 0 | 1 |
| best-practice | NOT-READY | 0 | 3 |
| security | NOT-READY | 0 | 4 |
| devops | NOT-READY | 0 | 4 |

The 1 A and 23 B findings come from seven root causes.

1. **The companion lies outside what the session may read and protect.**
   - Every Read and Edit under the companion prompts, or is denied under `claude -p`. D10 records the companion in the target's `.claude/settings.local.json` `permissions.additionalDirectories`.
   - The target's `Read(./credentials/**)` deny rule no longer covers the moved token. D10 adds the deny rule for `<companion>/credentials/**` in the documented absolute form.
   - Findings: best-practice B1, B2; security B1.
2. **The privacy of an existing companion.**
   - A companion is bound only when the target's forge holds it and reports it private. With no forge, Rule 9 asks nothing.
   - On GitHub, private means `visibility` is `private`, so an enterprise-internal repository is refused.
   - The read names the companion's owner and repository.
   - The texts test pins Rule 9's stops.
   - Findings: spec-review B2, C4; security B2, B3; test-architect B3.
3. **`companion commit`'s integration.**
   - It stages and commits only its paths, and refuses before the merge when the index holds anything else. A merge refused at git's pre-merge check is not aborted (no `MERGE_HEAD`).
   - A failed fetch after the commit is exit 3, like a failed merge or push.
   - Every fetch carries `--no-auto-gc`, and the network calls run with git's credential prompt off, as the update check's do.
   - A stopped merge does not "ride the next commit": the agent texts send the conflict to `code-merge-reviewer` and run `companion commit` again.
   - The conflict row asserts that the companion's origin branch still holds the teammate's commit.
   - The message goes to `git commit -F -`.
   - Findings: best-practice B3, C1; devops O2, O3, O6, O7; spec-review B5; standards B-01, C-03; test-architect B6.
4. **The bind's order and its re-run.**
   - A re-run commits copies that are present but uncommitted before it records or deletes anything.
   - A delete that fails after the record is written leaves a bound install that setup reports as bound, with its paragraph, and names the paths still to delete.
   - A row proves no target file is deleted before the record is written.
   - The join path makes Part 9's and Part 11's files where they belong whether or not the bind succeeds.
   - A second bind completes while the target's files are as the first left them.
   - Findings: devops O1, O4, O5; test-architect B1; spec-review B3, C5.
5. **Path safety and the refusal reasons.**
   - Every planned path and destination passes `install_mode._is_under` (no link or junction out of either checkout). A `--spec` that is a drive or anchor is refused.
   - The relative-path refusal is checked before resolving.
   - AC-1.4 is restated to D6's rule: a `.gitignore` the companion holds must ignore the credentials, the machine settings and the agent state.
   - Each refusal reason has a row, and the ignore check runs per moved file.
   - Findings: security B4, C1, C2; spec-review B1; standards C-04; test-architect B2, C1.
6. **Tests that cannot fail.**
   - End-to-end step 6 writes the stray work-product files before `git add -A`.
   - A successful bind asserts that the exclude file is unchanged.
   - Rule 8 is pinned word for word, and a gate row runs the Kiro host with a record present.
   - Findings: test-architect A1, B4, B5.
7. **The phase fragments stay in the clone.** The Companion paragraph excepts `.claude/specs/_workflow/`. Finding: spec-review B4.

Fix every A/B finding, and the cheap C and D findings, each as its lane file proposes:

- **spec-review:** C1–C3, D1, D2.
- **test-architect:** C2–C5.
- **standards:** C-01, C-02, C-05, C-06, C-07. C-07 is fixed by a new decision-log entry, never by editing DL-013.
- **security:** C3, C4.

Scope is frozen at the issue's acceptance criteria. Every fix restates or removes text; none adds a requirement, a mechanism or a protocol.
