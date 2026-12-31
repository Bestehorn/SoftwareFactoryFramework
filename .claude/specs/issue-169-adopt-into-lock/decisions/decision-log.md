# Decision Log

## DL-001 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one new engine verb (`adopt`) across the lock, the classes and the settings, with a design choice in how the base is found; plus the operator document and the prompt lines.
**Driver:** issue #169 body, "Tier: M" line and its Ask; `proportionality.md` tier table (several components, a design choice).
**Alternatives considered:** S — rejected, a new verb with a new lock member is a new interface.
**Evidence:** `research/codebase.md` §1 (verbs, `Lock`), §4.
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1: the base is recorded PER FILE, in a new optional member of the format-1 lock, for each file `adopt` classes merged; the lock's `release_tag` stays the one release the project is adopted at.
**Driver:** AC-1 "merged with that version as its base"; with one base per project, `merge_bases` would merge an older file against the lock release's content, so base equals theirs and the update would keep the old content.
**Alternatives considered:** one release per project — rejected for the reason above; record such a file as managed with its installed digest — rejected, AC-1 names merged, and online `verify` would report it `release differs`.
**Evidence:** `framework_installer/lock.py` `Lock` (one `release_tag`); `commands.py` `merge_bases`, `merged_content`; `verifying.py` `check_release`; #170 design D1 (optional members, no format bump).
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The candidate earlier versions are every release tag the cache holds plus the commit a marker names; a file's base is found by CONTENT, not by the target layout's source path, because the four projects' install commits predate today's source tree.
**Driver:** AC-2; `git ls-tree` of 5a18930, b5ccd93 and 510b377 shows `claude-agents/`, `claude-commands/`, `kiro-prompts/` and no `clients/`, which first appears at `v2026.11.09`; a base equal to the installed content merges to the target whatever path it came from.
**Alternatives considered:** match only at the target row's source path — rejected, no October install would match anything.
**Evidence:** `git ls-tree --name-only` of those three commits and of `v2026.11.09` (run 2026-12-31T02:34Z); `research/codebase.md` §3 (markers).
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2: `adopt` runs AFTER `framework_settings.py migrate`; where an old settings file exists without `config/framework.json`, it refuses with the settings module's migrate-first message and changes nothing.
**Driver:** AC-3 writes `update.mode` and `update.source_url`; `set_value` refuses every project key in that state.
**Alternatives considered:** run migrate inside adopt — rejected, migrate deletes the old files and is its own reviewed step.
**Evidence:** `framework_settings.py` `_refuse_beside_old_files`, `MESSAGE_MIGRATE_FIRST`, `migrate`.
**Artifacts touched:** decisions/decision-log.md

## DL-005 — 2026-12-31T02:34:12Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 3: the operator document ships, under `templates/docs/` with an exact `layout.json` row, written project-agnostic.
**Driver:** the Ask "the framework also ships the document"; `templates/docs/README.md` admits only project-agnostic documents and ships them through a layout row.
**Alternatives considered:** keep it in `docs/` — rejected, `docs/README.md` says `docs/` is never installed into a project.
**Evidence:** `templates/docs/README.md`; `docs/README.md`; `layout.json` row of `codebuild-ci-backup-mechanism.md`.
**Artifacts touched:** decisions/decision-log.md

## DL-006 — 2026-12-31T03:01:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept design D2/D3. A per-file base names either a release tag or a marker PATH; the commit is read from the marker file whenever the base is read, never stored. The candidate tags are only those that order before the target and whose commit the target's commit contains, which narrows DL-003's "every release tag".
**Driver:** `lock.py` module docstring: the lock holds "no URL, no commit and no digest" (#168 AC-2.4, detect-secrets on quoted hex). D2's validation needs each base to order before the lock's release.
**Alternatives considered:** store the commit in `bases` (rejected: breaks #168 AC-2.4); keep every tag (rejected: a side-branch or newer tag is not a version the project installed).
**Evidence:** `framework_installer/lock.py` docstring; `design.md` D2, D3.
**Supersedes:** DL-003 (its candidate set only; the content matching stands)
**Artifacts touched:** design.md

## DL-007 — 2026-12-31T03:01:48Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the remaining design choices as written: D1 (verb, refusal order, `BranchRule`, shared checks on `ReleaseCommand`, no `--group`/`--plan-only`), D4 (classification; a project path takes the target's digest; a differing tolerant file goes to `left_to_merge`), D5 (an unreadable base is a conflict in apply and `release differs` in verify), D6, D7, D8 (groups inferred), D9 to D13. The design review panel tests them.
**Driver:** the spec author's report; each choice lists its alternative in design.md.
**Alternatives considered:** per design.md, one per decision.
**Evidence:** `design.md` D1 to D13.
**Artifacts touched:** none

## DL-008 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** D7: `adopt` raises each `UpdateCheckError` and `SettingsError` of `read_settings`, `record_source` and `set_value` again as `InstallerError` with its message and details; a failure after the first write is a `WriteError` naming each file written, `config/framework.json` included.
**Driver:** standards B1; spec-review C2, C3; security SEC-C4 (review iteration 01, root cause 1).
**Alternatives considered:** make the two sibling errors subclass `InstallerError` (rejected: the sibling scripts stand alone, and `recorded_source` already re-raises); catch them in `cli.main` (rejected: `errors.py` gives `cli.main` one handler).
**Evidence:** `framework_update_check.UpdateCheckError(Exception)`; `framework_settings.SettingsError(Exception)`; `commands.ReleaseCommand.recorded_source`; `commands.naming_written` (`FileWriter.written` only); `errors.py` docstring.
**Artifacts touched:** design.md

## DL-009 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `with_bases` and the new `marker_commit` live in `commands.py`; `marker_commit` is the one reading of a marker's commit and resolves through `IsolatedGit.resolve_commit`, None being D3's refusal and D5's unreadable base.
**Driver:** standards B3; spec-review C1; security SEC-C1, SEC-C2(a) (root cause 3).
**Alternatives considered:** `release.with_bases` (rejected: `commands.py` imports `release.py`, and `release.py` reads only the cache); `required_commit` (rejected: its `GitCallError` is the error status and names the field).
**Evidence:** `commands.required_commit`, `commands.project_copy`, `commands.MERGE_ID_RE`; `git.IsolatedGit.resolve_commit`; review/standards/iteration-01.md#B3.
**Artifacts touched:** design.md

## DL-010 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** D1 step 4 calls a new public `framework_settings.refuse_beside_old_files(root=...)`, the check `set_value` makes, and re-raises its `SettingsError` as `RefusedError`.
**Driver:** standards B2 (root cause 2).
**Alternatives considered:** the check rebuilt in the engine from the public path constants (rejected: the migrate-first rule would live in two modules).
**Evidence:** `framework_settings._refuse_beside_old_files`, `framework_settings.set_value`; precedent `framework_update_check.is_release_tag` beside `_is_release_tag`.
**Artifacts touched:** design.md

## DL-011 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The operator document no longer tells how to record a proposed overlay by hand; `adopt` prints proposals only, and recording one is a design residual.
**Driver:** spec-review B1 (root cause 4).
**Alternatives considered:** keep the hand procedure with a corrected digest (rejected: needs a recording procedure the ask does not cover, and #170 ships no verb that writes an overlay).
**Evidence:** `verifying.check_offline`; `planning.ManagedRule`; `overlays.overlaid`; `lock.py` "Recording an overlay".
**Artifacts touched:** design.md

## DL-012 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The E2E runs `adopt`, `plan` and `apply` with this checkout's entry script on a project holding no engine files, runs PR B at the adopted release, judges literal oracles, and drops the third fixture release.
**Driver:** devops B1, C1; test-architect B4 (root causes 5, 6).
**Alternatives considered:** PR B at a later release in the E2E and the adopted release stated for the unit test (rejected: D13 pins PR B at PR A's release, the path every adoptee takes).
**Evidence:** `e2e_installer.ProjectSequence.engine` (`script` parameter), `e2e_installer.ENTRY_SCRIPT`; `UpdateCommand` tag check refuses only an older tag (`MESSAGE_OLDER_TAG`); review/devops/iteration-01.md#B1.
**Artifacts touched:** design.md

## DL-013 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** Undo after PR B: PR B first (`rollback --merge` at a later release, `git revert -m 1` at the same release), then PR A's merge, a lock conflict resolved by deleting the file.
**Driver:** devops B2 (root cause 7).
**Alternatives considered:** revert PR A first (rejected: `held_lock` leaves a modify/delete conflict on the lock).
**Evidence:** `commands.RollbackCommand.update_merge` (`merged_key <= parent_key` refused); `RollbackCommand.held_lock`.
**Artifacts touched:** design.md

## DL-014 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `refuse_lock` and `checked_trees` move to a new `NewLockCommand(ReleaseCommand)`, the base of `InstallCommand` and `AdoptCommand`.
**Driver:** standards C4.
**Alternatives considered:** move them to `ReleaseCommand` (rejected: `plan`, `apply` and `verify` would inherit a lock refusal they never run).
**Evidence:** `commands.UpdateCommand` (base of `PlanCommand`, `ApplyCommand`); `commands.InstallCommand.refuse_lock`, `checked_trees`.
**Artifacts touched:** design.md

## DL-015 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The candidate tags come from one `for-each-ref --merged=<target commit>` listing in `<oid> TAB <ref>` form, parsed by `framework_update_check.release_tags`, then filtered by order.
**Driver:** best-practice C1, D1; standards C3.
**Alternatives considered:** one `is_ancestor` call per tag with an own `%(refname:lstrip=2)` parser (rejected: one call does it, and the parser exists).
**Evidence:** https://git-scm.com/docs/git-for-each-ref (`--merged`); `framework_update_check.release_tags`, `LISTING_FIELD_SEPARATOR`.
**Artifacts touched:** design.md

## DL-016 — 2026-12-31T03:21:27Z — spec-author — phase:DESIGN_REVIEW

**Decision:** AC-1 to AC-4 are restated to what the design builds: the differing tolerant file left to merge, the marker printed as a base, a directory's `origin` URL, and AC-4's proposals as recurring line replacements the target holds.
**Driver:** spec-review C6, C7, D1, D2; the existing requirements residual on line-count changes.
**Alternatives considered:** widen D10 to every recurring difference (rejected: adds a mechanism under the scope freeze).
**Evidence:** `design.md` D4, D7, D9, D10; `requirements.md` § Residuals.
**Artifacts touched:** requirements.md

## DL-017 — 2026-12-31T03:36:26Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** DL-014 replaces DL-007's clause putting the shared checks on `ReleaseCommand`: the checks belong to `NewLockCommand`.
**Driver:** standards iteration-02 C2 (DL-014 carried no Supersedes line).
**Alternatives considered:** none
**Evidence:** review/standards/iteration-02.md#C2; DL-007, DL-014.
**Supersedes:** DL-007 (the `ReleaseCommand` clause only)
**Artifacts touched:** decisions/decision-log.md

## DL-018 — 2026-12-31T03:36:26Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The design is approved at iteration 02: every lane is READY with A+B = 0. The iteration-02 C findings are applied as restatements in the TASKS pass.
**Driver:** spec-review, test-architect, standards and devops at iteration 02 are READY; best-practice and security were READY at iteration 01.
**Alternatives considered:** a third design iteration for the C findings (rejected: C findings do not gate the loop).
**Evidence:** review/spec-review/iteration-02.md, review/test-architect/iteration-02.md, review/standards/iteration-02.md, review/devops/iteration-02.md (each `Verdict: READY`).
**Artifacts touched:** review/review-latest.md

## DL-019 — 2026-12-31T03:46:05Z — spec-author — phase:TASKS

**Decision:** The adoption fixtures get their own builder, `make_adoption_framework`, a `FrameworkFixture` subclass that commits the untagged commit and publishes its own side tag before the target; `make_framework` and its constants stay unchanged.
**Driver:** test-architect iteration-02 § Coverage "Fixtures" (`make_framework` orders every release before `SIDE_TAG`); design § Testing Strategy "New fixtures".
**Alternatives considered:** a side-tag parameter on `make_framework` (rejected: it still commits no untagged commit between releases, and `commit_side` branches only from the last release).
**Evidence:** `framework_installer_fixtures.make_framework` (its `SIDE_TAG` assertion), `FrameworkFixture.build`, `FrameworkFixture.commit_side`; review/test-architect/iteration-02.md.
**Artifacts touched:** tasks.md

## DL-020 — 2026-12-31T03:46:05Z — spec-author — phase:TASKS

**Decision:** Four waves and a final verification: fixtures, lock and release; cache reads, `marker_commit`, `with_bases` and `NewLockCommand`; the verb with its E2E; then D10's proposals, D5's base reading in `apply` and `verify`, `own`'s dropped base and the texts.
**Driver:** `spec-phase-tasks.md` (each IMPL after its TEST, disjoint files per wave); design § Testing Strategy puts the D10, D5 and D6 rows in `…adoption.py`, which needs the verb.
**Alternatives considered:** D10 in the verb's wave (rejected: one oversized `adoption.py` task); the E2E in the final wave (rejected: it would never run red).
**Evidence:** `commands.ApplyCommand.merged_writes` reads a base only for a `merge` path and `VerifyCommand.release_report` runs only without `--offline`, so the E2E's oracles (`replace`, `verify --offline`) turn green in wave 3.
**Artifacts touched:** tasks.md

## DL-021 — 2026-12-31T03:46:05Z — spec-author — phase:TASKS

**Decision:** `templates/docs/framework-adoption.md` refers to the old settings files without their paths; D12 item 2's content stands.
**Driver:** `test/test_framework_settings_texts.py::test_no_live_text_names_an_old_settings_file` scans `templates/` and allows the two paths only in `prompts/update.txt`'s migration text and the setup prompts' PART 3 block.
**Alternatives considered:** widening the test's exceptions (rejected: a test change the ask does not cover).
**Evidence:** `test_framework_settings_texts.SCANNED_DIRS`, `OLD_SETTINGS_FILE_RE`, `_excepted_spans`.
**Artifacts touched:** tasks.md

## DL-022 — 2026-12-31T04:03:13Z — issue-work-orchestrator — phase:TASKS

**Decision:** tasks.md is approved after tasks review iteration 01. Spec-review's A1 (stage before green) is applied as its own proposed edit, verbatim but shortened to fit the cap, together with test-architect C1 to C3 and D1 and spec-review C1, D1 and D2. No second tasks iteration is run.
**Driver:** review/spec-review/tasks-iteration-01.md (A1 and its proposed edit); review/test-architect/tasks-iteration-01.md (`Verdict: READY`, the same defect as C1).
**Alternatives considered:** a second tasks iteration (rejected: A1's fix is the reviewer's own text, and a mechanical one).
**Evidence:** tasks.md "Every wave" bullet 4 and the wave 1 and 2 command blocks; tasks.md is under its 15,000 B cap (`wc -c`).
**Artifacts touched:** tasks.md, design.md (rewrapped lines)

## DL-023 — 2026-12-31T07:55:56Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** fix the test logic of `e2e_adopt.py`: its expected changed sets gain the directories a verb creates to hold a new file (`with_new_parents`), as a snapshot records each directory; no expected file is removed.
**Driver:** task 3.3 report: `adopt did not change exactly the lock files and the settings: [] missing, [config] not expected` and the same for `apply` and `scripts/framework_installer`.
**Alternatives considered:** compare file paths only (a stray new directory would pass unseen).
**Evidence:** `framework_installer_fixtures.collect` (None for a directory); design § Data flow (adopt writes the lock files and `config/framework.json`, creating `config/` when absent).
**Supersedes:** none
**Artifacts touched:** test/e2e_installer/e2e_adopt.py, decisions/decision-log.md

## DL-024 — 2026-12-31T10:47:28Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `proposed_overlays` judges each `project` file against its closest reference (the target's content or a candidate, by `difflib.SequenceMatcher`; ties to the target, then the newer candidate), candidates passed in the index's order (tags newest first, then the markers); `merge_bases` takes the project `root` to read a marker's base.
**Driver:** tasks 4.4 and 4.5 reports; design D5 (a base at a marker's commit), D10.
**Alternatives considered:** ordering markers among tags by commit date (D10 orders only by ratio; a tie between a tag and a marker is untested).
**Evidence:** src/payload/scripts/framework_installer/adoption.py `proposed_overlays`, commands.py `merge_bases`; evidence/wave-4-green.txt (1919 passed; 29 passed).
**Supersedes:** none
**Artifacts touched:** adoption.py, commands.py, decisions/decision-log.md

## DL-025 — 2026-12-31T12:25:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** verification iteration 01's R1 to R3 (46 of 49 mutants killed) and standards B1 are closed by test rows and named arguments only (PROOF_GATE cycle 1 of 3); security D1's document sentence and the test-architect C1 check are applied; devops C1 takes a Residuals line and a ledger row; standards C1 (shared settings read) and D1 (a dataclass `CandidateIndex`) and verifier F1 (the e2e's one based file never edited) are not taken.
**Driver:** review/adversarial-verifier/verify-iteration-01.md R1 (AC-4), R2 (AC-4), R3 (AC-2, AC-3), F1, F2; review/standards B1, C1, D1; review/security SEC-V-D1; review/test-architect C1; review/devops C1.
**Alternatives considered:** a shared `ReleaseCommand.update_settings()` now — not material, two readers; editing the e2e's based file — the unit rows already kill W4-M1 and W3-M18.
**Evidence:** evidence/verify/mutant-wave-4-m12-full.txt, mutant-wave-4-m13-full.txt, mutant-wave-3-m19-full.txt; docs/findings-ledger.md row "installer adopt undo".
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_framework_installer_adoption.py, test_framework_installer_lock.py, test_framework_installer_release.py, templates/docs/framework-adoption.md, design.md, docs/findings-ledger.md, decisions/decision-log.md

## DL-026 — 2026-12-31T14:21:54Z — code-merge-reviewer — phase:VERIFY

**Decision:** merge origin/main 32b910c (issue 209) keeping both sides: the `framework_install.py` usage keeps #209's install setup-step clause and #169's `adopt` block, which now says `adopt` runs no setup step; the commands test docstring and its appended row sections keep both; the auto-merged `own` keeps #169's `bases` drop with #209's single `FileWriter` write; `e2e_adopt.py`'s project rows gain `e2e_installer`'s git hooks row; the ledger keeps all 7 + 12 new rows once.
**Driver:** after the merge, e2e_adopt `test_apply_after_adopt_writes_a_lock_without_bases` failed: `apply` from the adopted lock exits 1 with `.githooks is not a directory` (#209 UB-8), which proves #209's setup step runs on #169's adopted-lock `apply`; #209 design C3, AC-1.1 and AC-1.2 name `install` and `apply` alone, and #209 DL-023 kept `own` out of it.
**Alternatives considered:** `adopt` runs the setup step (a verb outside C3, and `adopt` writes no `.githooks/` file, per AC-1, so the first `apply` from its lock runs it); skip the setup step without `.githooks/` (breaks UB-8, rejected in #209 DL-019 and DL-024).
**Evidence:** evidence/merge-32b910c.txt (pre-fix e2e 1 failed, 32 passed; final 941 passed and 33 passed); commands.py `write_all`, `apply_changes`, `OwnCommand.run`; adoption.py `AdoptCommand.write_adoption`; e2e_adopt.py `GITHOOKS_ROWS`; issue-209 decisions/decision-log.md DL-019, DL-023, DL-024.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/framework_install.py, src/payload/scripts/framework_installer/adoption.py, src/payload/test/test_framework_installer_commands.py, test/e2e_installer/e2e_adopt.py, evidence/merge-32b910c.txt, decisions/decision-log.md

## DL-027 — 2026-12-31T19:02:43Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Fix the verifier observation O2 in place (the setup-step row also compares the modes under `.githooks/`) and record O1 as no defect.
**Driver:** verify-iteration-03 O1 (a logged traceback survives; no criterion forbids it) and O2 (an execute-bits-only setup step passes every row on POSIX).
**Alternatives considered:** a findings-ledger row for each; O2 is a few test lines, so issue-filing-discipline branch 2 fixes it now.
**Evidence:** review/adversarial-verifier/verify-iteration-03.md; src/payload/test/test_framework_installer_adoption.py hook_modes; evidence/green/mode-check.txt
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_framework_installer_adoption.py
