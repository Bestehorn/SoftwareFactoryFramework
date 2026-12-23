# Decision Log

## DL-001 — 2026-12-23T09:34:05Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier L: a new settings subsystem plus a breaking move of the delivery and GitLab keys across both wrappers, the merge steward, the hooks, the CI templates and both clients.
**Driver:** Issue #91 body Tier line; proportionality.md tier L "a new subsystem or a cross-cutting change"; decision 7 ("One file for everything now").
**Alternatives considered:** Tier M, rejected: the ask is a new subsystem and a cross-cutting breaking change, not one feature across a few components.
**Evidence:** Issue #91 body; docs/reports/framework-self-update-coordination-2026-12-20.md section 3 "Existing files" and section 9 answer 7; 93 files under src/, clients/, templates/, prompts/, test/ and docs/ name delivery.json or gitlab.json (Grep).
**Supersedes:** none
**Artifacts touched:** prompt.md

## DL-002 — 2026-12-23T09:44:46Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Settle the issue's three open questions without asking: config/aws_accounts.json stays (application configuration read by src/aws_config.py); the GitLab token moves to credentials/gitlab-pat.txt, read like credentials/github-pat.txt; the fallback to the old files lasts one release and its removal is a recorded residual.
**Driver:** Issue #91 open questions; coordination report section 3 "Existing files" (proposals for aws_accounts.json and the token); continuous-work.md (reversible decisions are never asked).
**Alternatives considered:** credentials/gitlab-token.txt, rejected: the name breaks the *-pat.txt precedent (github-pat.txt, gitlab-sff-testing-pat.txt) for a small accuracy gain. Moving aws_accounts.json, rejected: it is the application's own configuration, not a framework setting.
**Evidence:** src/payload/scripts/github_wrapper.py CREDENTIALS_FILE, _load_token; src/payload/scripts/merge_steward.py read_token (refuses a token in a tracked file); test/forge_gitlab/ephemeral.py TEST_CREDENTIAL_FILE.
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2026-12-23T09:44:46Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design brief, B1 to B9 (design.md cites them). B1: one accessor, src/payload/scripts/framework_settings.py, imported by scripts and loaded by path by the hooks. B2: its schema is data in that module, printed by a schema command. B3: nested JSON mirroring the old files. B4: key scopes. B5: one validation rule, and how each reader fails. B6: --trunk takes delivery.remote and delivery.trunk from the local files. B7: the legacy fallback, including the token. B8: a migrate command that update.txt runs. B9: an end-to-end test in CI.
**Driver:** Issue #91 AC-1 to AC-5 and work items; research in tmp/issue-91-research-code.md, -text.md and -infra.md (hooks run under python -I and import nothing from scripts/; Python 3.9 floor; no jsonschema).
**Alternatives considered:** The accessor in src/hooks/, rejected: the scripts would have to find .claude/hooks or .kiro/hooks-bin. A subprocess per hook read, rejected: it adds a process to gates that run on every Stop. A separate schema JSON file, rejected: src/payload/ ships Python only, templates/config/* is not installed here, and data in the module cannot drift from its validator. Flat dotted keys in the file, rejected: nesting makes the migration a wrap of the old objects.
**Evidence:** src/hooks/hooks.py INTERPRETER_FLAGS and selftest; config/toolchain.json not_installed templates/config/*; src/hooks/hooklib.py delivery_settings (fails open); merge_steward.py load_settings (exit 2).
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-004 — 2026-12-23T10:26:15Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the spec author's reading of B7: the GitLab wrapper, like the steward, takes a config/gitlab.json token only while git ignores that file, except outside any git repository, where it keeps working as today (AC-5.6, UB-5). credentials/gitlab-pat.txt wins only when it holds a real token, so a PASTE_ stub never hides a working old token.
**Driver:** DL-002 (token home); issue #91 UB-1 "every run that works today keeps working"; merge_steward.py read_token refuses a token in a tracked file.
**Alternatives considered:** Narrow AC-6.2 so the wrapper accepts a tracked file: rejected, it keeps a committed token usable, which the steward already refuses.
**Evidence:** design.md D7 and requirements.md AC-5.6, UB-5; src/payload/scripts/github_wrapper.py _one_token.
**Supersedes:** none
**Artifacts touched:** none

## DL-005 — 2026-12-23T10:26:15Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the author's legacy-mode semantics: old-file values keep each reader's own checks (check and migrate read strictly); reads are per namespace, so a broken delivery.json cannot fail a GitLab command; the old token_type applies while credentials/gitlab-pat.txt is absent; set of a project key refuses in legacy mode and names migrate; migrate refuses unless every key and the token resolve the same before and after.
**Driver:** Issue #91 UB-1 and AC-3; gitlab_wrapper._load_config never opens delivery.json today.
**Alternatives considered:** Strict validation of old files in every reader: rejected, it would refuse runs that work today.
**Evidence:** design.md D5, D7, D8; src/hooks/hooklib.py delivery_settings; merge_steward.py load_settings; gitlab_wrapper._refuse_incomplete.
**Supersedes:** none
**Artifacts touched:** none

## DL-006 — 2026-12-23T11:12:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Correct DL-004: a config/gitlab.json token is used only when `git check-ignore` exits 0, so outside any git repository (exit 128) it is refused; that refusal is the one stated exception to "a run that succeeds today succeeds" (AC-5.6, AC-6.2, UB-5).
**Driver:** spec-author iteration-1 report (DL-004 contradicts D7 rule 2); review/test-architect/iteration-01.md B4 (exit 128 outside a repository).
**Alternatives considered:** Accept the token outside a repository: rejected, nothing could then prove the file is not committed somewhere.
**Evidence:** requirements.md AC-5.6, AC-6.2, UB-5; design.md D7.
**Supersedes:** DL-004
**Artifacts touched:** none

## DL-007 — 2026-12-23T11:12:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Place the stdlib import scan and the hooklib source reads in test/test_framework_settings_readers.py (wave 1), not test/test_framework_settings_texts.py (wave 3), where BP-A1 and ST-B1 disagreed.
**Driver:** review/best-practice/iteration-01.md BP-A1; review/standards/iteration-01.md ST-B1.
**Alternatives considered:** BP-A1's texts module: rejected, it would move the check out of the wave whose code it checks.
**Evidence:** tasks.md T1 Files; design.md § Testing Strategy.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md, tasks.md

## DL-008 — 2026-12-23T11:20:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Correct DL-007's waves: test/test_framework_settings_readers.py is created in wave 1 (T1, the stdlib import scan) and extended in wave 2 (T4, the scan that no reader opens an old file), each beside the code it checks.
**Driver:** review/standards/iteration-02.md ST-C5.
**Evidence:** tasks.md T1 and T4 Files lines.
**Supersedes:** DL-007
**Artifacts touched:** none

## DL-009 — 2026-12-23T11:25:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Restate DL-005 with the iteration-1 narrowing: the old token_type applies while credentials/gitlab-pat.txt holds no token (not merely while it is absent), and set refuses a project key only while config/framework.json is absent and an old file exists; the rest of DL-005 stands.
**Driver:** review/spec-review/iteration-01.md B1, B2; review/spec-review/iteration-02.md C1.
**Evidence:** requirements.md AC-3.5, AC-5.5; design.md D3, D5, D7.
**Supersedes:** DL-005
**Artifacts touched:** none

## DL-010 — 2026-12-23T12:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Approve the spec for implementation after design iteration 3: every lane READY with 0 A/B; the five iteration-3 C findings applied by the conductor as restatements, without another review round.
**Driver:** review/review-latest.md (iteration 3); proportionality.md tier L cap of 6 design iterations.
**Alternatives considered:** A fourth round for the C edits: rejected, each is a wording restatement its lane proposed verbatim.
**Evidence:** review/spec-review/iteration-03.md, review/test-architect/iteration-03.md, review/devops/iteration-03.md (READY); standards, best-practice, security iteration-02.md (READY).
**Supersedes:** none
**Artifacts touched:** design.md, tasks.md, review/review-latest.md

## DL-011 — 2026-12-23T12:40:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Widen the AC-8.3 scan's update.txt exception to the `migrate` sentences of steps 5 and 9, and pin the bare token `schema` for AC-8.2, as the T7 test author found.
**Driver:** T7 author report: D8 requires step 5 to open with a clause naming config/gitlab.json, which the step-9-only exception would flag; AC-8.2 names `schema --json` while the oracle said `schema`.
**Alternatives considered:** Rewording D8's step-5 clause to avoid the file name: rejected, the clause must say which file to copy.
**Evidence:** design.md D8 "Step 5 begins with one clause"; requirements.md AC-8.3 ("the migration text of prompts/update.txt"); test/test_framework_settings_texts.py.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-23T12:55:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Admit the shipped accessor `framework_settings` by name in the two wrapper standard-library import scans; the standard-library property stays proven transitively by the accessor's own scan.
**Driver:** T6a report: test_gitlab_api_properties.py::test_standard_library_only and test_github_wrapper_coverage.py::test_the_wrapper_imports_only_the_standard_library refuse D9's `import framework_settings`.
**Alternatives considered:** Load the accessor by path in the wrappers to dodge the scan: rejected, it contradicts D1/D9 and hides a real import. Add the accessor to the GitLab scan's sources: rejected, its environment scan would refuse isolated_git_env's copy of the environment, which strips git variables rather than reading configuration.
**Evidence:** test/test_framework_settings_readers.py test_the_accessor_imports_only_the_standard_library; design.md D9.
**Supersedes:** none
**Artifacts touched:** test/test_gitlab_api_properties.py, test/test_github_wrapper_coverage.py

## DL-013 — 2026-12-23T13:05:48Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** D8's replacement comment line ends `(gitlab.* and the token).` instead of `(the gitlab.* settings and the token).`, and the call-properties `#:` line names `fixtures.write_config`, so each fits 120 columns.
**Driver:** `ruff check` E501 on all 30 rewritten lines (122 and 123 columns) with D8's wording verbatim.
**Alternatives considered:** Wrap the line over two comment lines: rejected, the one-line form keeps each module's diff to one line, as D8 intends.
**Evidence:** `python -m ruff check src/payload/test test/test_gitlab_api_call_properties.py` gives `All checks passed!` after the rewrite.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_gitlab_api_*.py, test/test_gitlab_api_call_properties.py, src/payload/test/test_gitlab_wrapper_compat.py

## DL-014 — 2026-12-23T14:02:29Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Fix both VERIFY B findings in one batch. `_write_atomically` retries `os.replace` on `PermissionError` (`_replace`, five attempts, half a second of pauses in all). update.txt step 5 and the Settings section's item 1 say the copy of `config/gitlab.json` is one shell `cp`. Apply all four C findings. Route the single-replace writers outside this diff to a ledger row.
**Driver:** BP4-B1: a `set` intermittently failed with `Access is denied` locally. SE4-B1: a Read/Write copy puts the token into the session. Also SE4-C1, ST4-C1, TA4-C1 and BP4-C1.
**Alternatives considered:** Fix hooklib.write_json_atomic and gate_scoped_temp here too: rejected as outside the ask (scope freeze), with no failure observed in those writers.
**Evidence:** review/best-practice/iteration-04.md#BP4-B1; review/security/iteration-04.md#SE4-B1; evidence/red/verify-rework.txt (3 failed against 42f3a58 for the right reason).
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/framework_settings.py, src/payload/test/test_framework_settings.py, src/hooks/tests/test_delivery_gates.py, prompts/update.txt, prompts/setup-claude.txt, prompts/setup-kiro.txt, design.md (D1), docs/findings-ledger.md

## DL-015 — 2026-12-23T16:20:47Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Reject the proof (PROOF_GATE cycle 1 of 3). Add a discriminating test for each of the 11 surviving mutants R1–R11 and change no production code, because each survivor's code already does what its criterion requires.
**Driver:** adversarial-verifier REFUTED R1–R11: 40 mutants applied, 11 stayed green on their paired tests and on all 15 changed test files.
**Alternatives considered:** Accept the survivors as equivalent mutants: rejected, every one changes behaviour that an AC or UB names.
**Evidence:** evidence/verify/verifier-report.md § 2 and § Refutations.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_framework_settings.py, src/payload/test/test_gitlab_wrapper_compat.py, src/payload/test/test_merge_steward.py

## DL-016 — 2026-12-23T17:32:44Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Reject the proof (PROOF_GATE cycle 2 of 3) on R12 alone: the retry tests record each pause and assert the growing sequence; no production change.
**Driver:** adversarial-verifier REFUTED R12: time.sleep in _replace replaced by pass stayed green; R1–R11 and 7 of 8 rework mutants killed.
**Alternatives considered:** Accept the pause as untestable timing: rejected, the pause is the fix's substance (BP4-B1 asked for a retry with delay).
**Evidence:** evidence/verify/verifier-report-2.md § R12; evidence/red/verify-r12.txt (2 failed on the mutant); evidence/green/verify-r12.txt (110 passed).
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_framework_settings.py
