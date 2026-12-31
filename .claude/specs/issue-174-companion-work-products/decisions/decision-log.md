# Decision Log

## DL-001 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The companion checkout is #182's framework root and holds, committed, the work products and the runtime the root must hold (`.claude/hooks/`, the framework's `scripts/`); the target keeps its stage-1 hidden carrier.
**Driver:** Issue #174 work item "Ledger, lessons and map resolve to the companion (roots of N9)"; operator decisions 3 and 7 on #166 (hidden-in-tree first; a team).
**Alternatives considered:** runtime ignored and installed per contributor — rejected, the committed marker would describe uncommitted files; a second record for work products only — rejected, reinvents #182's roots; moving the runtime out of the target — rejected, agent texts run `python scripts/…` from the session's directory.
**Evidence:** `src/hooks/hooks.py` `LAUNCHER` (exit 0 without `<root>/.claude/hooks/hooks.py`), `installed_project_dir`; `src/hooks/hooklib.py` `MARKER_FILENAME`; issue-182 design D5, D7
**Supersedes:** none
**Artifacts touched:** design.md D1

## DL-002 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The companion checkout sits beside the target clone (default `<parent>/<target name>-companion`); the bind refuses either nesting.
**Driver:** Issue #174 open question "Does the target clone sit beside the companion or nested in it?"; requirements AC-5.1 (absent from the target's tree).
**Alternatives considered:** target nested in the companion — rejected, CLAUDE.md/CLAUDE.local.md, ruff and pytest configuration are found in parent directories; companion nested in the target — rejected by AC-5.1 and in-tree tool reach.
**Evidence:** code.claude.com/docs/en/memory "How CLAUDE.md files load"; docs.astral.sh/ruff/configuration/ (closest config file); docs.pytest.org/en/stable/reference/customize.html (search upward); issue-180 design (target judged by its own configuration)
**Supersedes:** none
**Artifacts touched:** design.md D2

## DL-003 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The binding is #182's root record, written last by `companion bind` through `framework_settings.write_root_record`, which judges the text with the reader's own grammar.
**Driver:** Requirements AC-1.2; issue-182 requirements § Residuals ("a record writer refusing a root path outside printable ASCII (D1): #174").
**Alternatives considered:** a member of `framework-install-mode.json` — rejected, rewritten whole and unread by #182; a `config/framework.json` key — rejected, the file moves into the companion; a git config key — rejected, unread by #182.
**Evidence:** `src/payload/scripts/framework_settings.py` `framework_roots`, `_record_value`, `_is_usable_root`; `src/payload/scripts/install_mode.py` `record_mode`
**Supersedes:** none
**Artifacts touched:** design.md D3

## DL-004 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** `bind`, `show` and `commit` are a `companion` subcommand of `install_mode.py`; no new shipped module.
**Driver:** `install_mode.py` is shipped Always and is the no-commit path's local writer.
**Alternatives considered:** a new `companion.py` — rejected, a layout row, setup copy steps and an older install lacking it.
**Evidence:** `templates/README.md` "Shipped Python" (`scripts/install_mode.py` Always); issue-182 DL-007
**Supersedes:** none
**Artifacts touched:** design.md D5

## DL-005 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** A spec's target and target ref are `target.json` in its spec directory (origin URL without user information, `refs/heads/<branch>`, the commit), rewritten at each `companion commit --spec`.
**Driver:** Requirements AC-4.1; issue #174 `Tier:` line ("how a spec is tied to a target ref").
**Alternatives considered:** commit trailers — rejected, need `git log` and are lost to a rewritten history; git notes — rejected, not carried by the branch push; one index file — rejected, every concurrent spec commit would edit it.
**Evidence:** `src/payload/scripts/framework_update_check.py` `strip_user_information`, `_origin_url`
**Supersedes:** none
**Artifacts touched:** design.md D8

## DL-006 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** `companion commit` takes a lock, commits with a pathspec, integrates by merge (never rebase), pushes without force, and exits 3 keeping the commit when the merge or push fails; the bind seeds Part 9's `merge=union` lines.
**Driver:** Requirements AC-2.3, AC-3.1; operator decision 7 (a team); one companion checkout shared by every session of the clone.
**Alternatives considered:** plain git commands in the agent texts — rejected, the target record would be hand-written and sessions would sweep each other's staged files; rebase — rejected, needs `--autostash` on a dirty shared checkout.
**Evidence:** git-scm.com/docs/git-commit `--only`; git-scm.com/docs/git-merge PRE-MERGE CHECKS; git-scm.com/docs/git-rebase `--autostash`; `prompts/setup-claude.txt` Part 9 union lines
**Supersedes:** none
**Artifacts touched:** design.md D7

## DL-007 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The move takes each hidden path absent from the companion, drops one with the same bytes, and refuses the whole bind on any other bytes; it commits before writing the record and deletes from the target last, so a re-run completes a stopped bind.
**Driver:** Requirements AC-5.1, AC-5.2, UB-2.
**Alternatives considered:** the companion's copy wins — rejected, AC-5.1 needs the target's bytes present; a merge of differing files — rejected, scope (residual).
**Evidence:** `src/payload/scripts/install_mode.py` `hidden_paths`, `_is_tracked`; `prompts/setup-claude.txt` Rule 8 entry rule
**Supersedes:** none
**Artifacts touched:** design.md D6

## DL-008 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** Agents learn the companion from one "Companion" paragraph of `CLAUDE.local.md` and from `companion show` in the spec steps of `/work-issue`, the orchestrator, the spec conductor and `/auto-work`; rules and phase fragments keep their text.
**Driver:** Requirements AC-2.2, AC-3.2; the work-product paths of the agent texts are relative to the session's directory.
**Alternatives considered:** editing every rule and phase file that names a work product — rejected, the paragraph covers them once; a SessionStart line — rejected, subagents do not receive it.
**Evidence:** code.claude.com/docs/en/sub-agents "What loads at startup" (`CLAUDE.local.md`); no `omitClaudeMd` in `clients/claude/agents/`
**Supersedes:** none
**Artifacts touched:** design.md D9

## DL-009 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** Setup gains Rule 9 (question, create through the wrapper's `call` with privacy checked, an existing companion's privacy read, join without the work products it holds, bind); Rules 6, 7 and 8 keep their text.
**Driver:** Requirements AC-1.1, UB-5; `test/test_install_mode_texts.py` pins Rules 6 and 7.
**Alternatives considered:** a third option in Rule 6's question — rejected, changes the reviewed install-mode question; a shipped `companion create` — rejected, forge code and a token read in the install path.
**Evidence:** `test/forge/ephemeral.py` `REPOSITORY_CREATION`, `FIELD_PRIVATE`; `test/forge_gitlab/ephemeral.py` `PROJECT_CREATION`, `FIELD_VISIBILITY`; `docs/api-reference/github/rest/repos.md` `repos/create-for-authenticated-user`
**Supersedes:** none
**Artifacts touched:** design.md D10

## DL-010 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** `gate_tdd` and `gate_spec_stop` try `ctx.framework_root / CURRENT_SPEC` first.
**Driver:** Requirements AC-2.2, UB-3; issue-182 residual (spec and evidence directories of `gate_tdd`, `gate_spec_stop`: #174).
**Alternatives considered:** rely on absolute `CURRENT_SPEC` only — rejected, a relative value would leave both evidence gates silent.
**Evidence:** `src/hooks/gate_tdd.py` `_resolve_spec_dir`; `src/hooks/gate_spec_stop.py` `_resolve_spec_root` ("resolves to no directory" allows)
**Supersedes:** none
**Artifacts touched:** design.md D11

## DL-011 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check uses local bare repositories as both remotes and runs in `installer-e2e`; no ephemeral forge repository.
**Driver:** `always-test-e2e.md`; the conductor's brief (forge-side only if the design needs a forge call); no added code calls a forge.
**Alternatives considered:** ephemeral `sff-test-*` repositories in the `e2e` job — rejected, they would exercise only the wrapper records the forge suites already assert.
**Evidence:** `docs/forLLMConsumption.md` "The installer's end-to-end suite" (`installer-e2e`, no token); `test/forge/forge_fixture.py` `test_the_run_owns_a_private_seeded_repository`
**Supersedes:** none
**Artifacts touched:** design.md D12, requirements.md "End-to-end check"

## DL-012 — 2026-12-31T04:12:57Z — spec-author — phase:DESIGN

**Decision:** The bind also moves `credentials/` and `config/framework.local.json` into the companion, ignored there, and refuses a companion whose ignore rules do not cover them.
**Driver:** #182 reads the credentials and the machine settings under the framework root; requirements AC-1.4.
**Alternatives considered:** leave them in the target — rejected, the bound wrappers would find no token.
**Evidence:** issue-182 design D7 (`CREDENTIALS_FILE`, `_load_token` under the root); `src/payload/scripts/framework_settings.py` `_Files`
**Supersedes:** none
**Artifacts touched:** design.md D1, D6

## DL-013 — 2026-12-31T04:23:34Z — issue-work-orchestrator — phase:DESIGN

**Decision:** tier M: a feature across several components (settings writer, `install_mode.py` commands, setup Rule 9, the spec gates) with design choices, and no new subsystem.
**Driver:** the issue's ask (#174 § Ask) and `proportionality.md` § Tiers; the drafted spec sits under the M caps.
**Alternatives considered:** L (a new subsystem — rejected: the companion reuses N9's root and the existing wrapper records).
**Evidence:** requirements.md § Acceptance criteria (AC-1 to AC-6); design.md § Files.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-014 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** After the bind, Rule 9 merges the checkout into the target's `.claude/settings.local.json` `permissions.additionalDirectories` and the absolute deny rule `Read(//<checkout>/credentials/**)`, written in the documentation's POSIX form (`//c/x` for `C:\x`), one text for best-practice B2 and security B1.
**Driver:** best-practice B1, B2; security B1; AC-2.2; the relative `Read(./credentials/**)` of Part 5.1 matches only `<cwd>/credentials/**`.
**Alternatives considered:** `--add-dir` at each launch — not taken, no file setup writes carries it.
**Evidence:** code.claude.com/docs/en/permissions "Working directories", "Read and Edit" pattern table and its Windows normalisation sentence; code.claude.com/docs/en/settings (`permissions.additionalDirectories`); `prompts/setup-claude.txt` Part 5.1
**Supersedes:** none
**Artifacts touched:** design.md D10, Data flow, Security considerations, Testing strategy

## DL-015 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** An existing companion is bound only when its clone URL names the host of the target's `origin` and the forge's read answer, named by `--path` values taken from that URL, gives `visibility` `private`; with no forge Rule 9 asks nothing.
**Driver:** spec-review B2, C4; security B2, B3; test-architect B3; AC-1.1.
**Alternatives considered:** GitHub's `private` — rejected, it is also true for an `internal` repository.
**Evidence:** docs.github.com/en/enterprise-cloud@latest/rest/repos/repos (`visibility` public, private, internal); `src/payload/scripts/github_api/commands/call.py` `path_values` (owner and repo default to the target's origin); `src/payload/scripts/gitlab_api/commands/call.py` (`:id` one percent-encoded part)
**Supersedes:** none
**Artifacts touched:** design.md D10, Security considerations, Testing strategy

## DL-016 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `companion commit` leaves a merge refused while the index holds another path to git's own pre-merge check (exit 3, no `MERGE_HEAD`, not aborted), unstages its paths after a failed commit, aborts only with `MERGE_HEAD` present, exits 3 on a failed fetch, and runs `fetch --no-auto-gc` and `push` under `listing_env()` with standard input closed.
**Driver:** best-practice B3; devops O2, O6, O7; standards B-01, C-03.
**Alternatives considered:** a separate staged-path check before the merge — not taken, git's pre-merge check already refuses that merge.
**Evidence:** git-scm.com/docs/git-merge PRE-MERGE CHECKS ("the index must match `HEAD`") and `--abort` ("when `MERGE_HEAD` is present"); `src/payload/scripts/framework_update_check.py` `listing_env`, `_run_listing`; `src/payload/scripts/framework_installer/git.py` `FETCH_OPTIONS`
**Supersedes:** none
**Artifacts touched:** design.md D5, D6 step 5, D7 step 6, Error handling, Security considerations

## DL-017 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** After a stopped merge the agent texts run again the merge D5's standard error names, delegate its conflict to `code-merge-reviewer` and run `companion commit` again; a failed fetch or push still rides the next `companion commit`.
**Driver:** spec-review B5; best-practice C1; devops O3 (one root cause, three proposals).
**Alternatives considered:** devops O3's operator action quoted in the spec-approved note — not taken, Remote Sync already delegates every conflict; O3's standard-error content (the merge and the conflicting paths) is kept in D5.
**Evidence:** `clients/claude/commands/work-issue.md` Remote Sync (`code-merge-reviewer`); `clients/claude/agents/issue-work-orchestrator.md` "Merging (mandatory delegation to code-merge-reviewer)"
**Supersedes:** none
**Artifacts touched:** design.md D5, D9

## DL-018 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** A planned destination, or its nearest existing parent, must resolve to `P` or below it, correcting security B4's "strictly below `P`"; the source path passes `install_mode._is_under`.
**Driver:** security B4.
**Alternatives considered:** "strictly below `P`" as proposed — rejected, in an empty companion the nearest existing parent of `P/docs/forLLMConsumption.md` is `P` itself, so every move would be refused.
**Evidence:** `src/payload/scripts/install_mode.py` `_is_under` (strictly below `base`, existing paths only)
**Supersedes:** none
**Artifacts touched:** design.md D6 step 3, Error handling, Testing strategy

## DL-019 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** A `--path` that is not absolute is refused before it is resolved and its refusal row is kept (standards C-04); test-architect C1's deletion of the row is not applied.
**Driver:** standards C-04; test-architect C1; AC-1.4 ("cannot be held as usable by the root record").
**Alternatives considered:** delete the row as test-architect C1 proposes — rejected, the refusal is reachable once it precedes `resolve()`.
**Evidence:** `src/payload/scripts/framework_settings.py` `_is_usable_root` (absolute paths only)
**Supersedes:** none
**Artifacts touched:** design.md D6 step 2, Security considerations

## DL-020 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The ignore judgement runs per machine file of the plan and again after the seed where `P` had no `.gitignore`, a failure there being a step 4 failure (exit 1, no record), not an AC-1.4 refusal.
**Driver:** security C1; spec-review B1 (AC-1.4 restated to a `.gitignore` the companion holds).
**Alternatives considered:** an `info/exclude` copy of the rules in the companion — not taken, a new mechanism; recorded as a residual.
**Evidence:** review/security/iteration-01.md#C1; requirements.md § Residuals
**Supersedes:** none
**Artifacts touched:** requirements.md AC-1.4, § Residuals; design.md D6 steps 2 and 4, Error handling

## DL-021 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** Rule 8's reviewed text is pinned as `RULE_8_TEXT` in the new `test/test_companion_texts.py`, so `test/test_install_mode_texts.py` stays the unchanged guard of UB-5.
**Driver:** test-architect B5; UB-5.
**Alternatives considered:** a third row of `REVIEWED_RULES` in `test/test_install_mode_texts.py` — not taken, that file is cited unchanged.
**Evidence:** `test/test_install_mode_texts.py` `REVIEWED_RULES`, `test_rules_6_and_7_keep_their_reviewed_text`
**Supersedes:** none
**Artifacts touched:** design.md Testing strategy, Acceptance criteria mapping

## DL-022 — 2026-12-31T04:50:51Z — spec-author — phase:DESIGN_REVIEW

**Decision:** tier M stands as DL-013 decided; its evidence is requirements.md § Requirements (AC-1 to AC-6) and design.md § Components.
**Driver:** standards C-07 (DL-013 cites headings the spec does not have).
**Evidence:** requirements.md § Requirements; design.md § Components
**Supersedes:** DL-013
**Artifacts touched:** decisions/decision-log.md

## DL-023 — 2026-12-31T05:13:03Z — spec-author — phase:DESIGN_REVIEW

**Decision:** `companion commit` refuses a merge in progress at D7 step 3, right after the lock, not at step 5 as devops O8 proposes; step 6 unstages nothing while `MERGE_HEAD` is present and aborts only a merge the call started; D5's lock sentence names the hand merge as outside the lock.
**Driver:** devops O8; spec-review C2 (one root cause); review-latest.md root cause 1.
**Alternatives considered:** the refusal at step 5 as proposed — corrected, step 4 writes `target.json` first, so the Error-handling row's "nothing written" would be false.
**Evidence:** review/devops/iteration-02.md#O8 (git 2.53.0 measurement); design.md D7 step 4; git-scm.com/docs/git-merge `--abort`
**Supersedes:** DL-016, its abort condition only
**Artifacts touched:** design.md D5, D7 steps 3 and 6, Error handling, Testing strategy (commit row)

## DL-024 — 2026-12-31T05:13:03Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The security note names the skills, commands and subagents an `additionalDirectories` entry in `.claude/settings.local.json` loads once the companion is trusted, and drops security C2's `enabledPlugins` and `extraKnownMarketplaces`.
**Driver:** security C2.
**Alternatives considered:** the sentence as proposed — corrected, the docs give those two settings keys for `--add-dir` and `/add-dir` directories only.
**Evidence:** code.claude.com/docs/en/permissions "Additional directories grant file access, not configuration" ("These exceptions apply to directories added with the `--add-dir` flag") and "Load skills from a directory listed in `settings.local.json`"
**Supersedes:** none
**Artifacts touched:** design.md Security considerations

## DL-025 — 2026-12-31T05:13:03Z — spec-author — phase:DESIGN_REVIEW

**Decision:** End-to-end step 2's exclude entries add `__pycache__/` to test-architect B2's list.
**Driver:** test-architect B2; End-to-end step 8 (`git status --porcelain --untracked-files=all` prints nothing in `target`).
**Alternatives considered:** the list as proposed — corrected, `install_mode.py`'s imports write `scripts/__pycache__/`, which no per-file entry hides.
**Evidence:** `prompts/setup-claude.txt` Rule 8 entry rule ("such as `__pycache__/`", "the `scripts/__pycache__/` the script's own import writes"); `test/e2e_installer/e2e_installer.py` module docstring
**Supersedes:** none
**Artifacts touched:** design.md End-to-end check step 2

## DL-026 — 2026-12-31T05:13:03Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The re-run claim is limited to a failed `add` or `commit` and a failure inside D6 step 7, in "Order and recovery" as well as in the Error-handling row spec-review C4 names.
**Driver:** spec-review C4; a copy whose read-back differs stays in `P` with other bytes, which a re-run's step 3 judges a conflict.
**Alternatives considered:** only the row spec-review C4 proposes — not taken, "Order and recovery" makes the same claim for every failure before step 7.
**Evidence:** design.md D6 step 3 ("other bytes → a conflict"), step 4, "Order and recovery"
**Supersedes:** none
**Artifacts touched:** design.md D6 "Order and recovery", Error handling

## DL-027 — 2026-12-31T05:13:03Z — spec-author — phase:DESIGN_REVIEW

**Decision:** The two machine-file ignore refusal rows run with the target holding both files and with neither, so both test-architect C2's per-file check and spec-review C3's restored fixed-path check have a row; the commit refusals add a merge in progress, so DL-023's refusal has a row.
**Driver:** test-architect C2; spec-review C3; devops O8.
**Alternatives considered:** test-architect C2 as written — extended, with the files always present no row fails when the fixed-path check is dropped.
**Evidence:** design.md D6 step 2, D7 step 3
**Supersedes:** none
**Artifacts touched:** design.md Testing strategy (refusals and commit rows)

## DL-028 — 2026-12-31T05:25:31Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** design approved at iteration 03 after applying the lanes' own Proposed-edits verbatim: test-architect B1 (the `!/credentials/team-token.txt` refusal case), C1–C3, and devops O10, O11 (Step 6 handles the merge-in-progress exit 1 as Step 5 does).
**Driver:** review/test-architect/iteration-03.md#B1,C1-C3; review/devops/iteration-03.md#O10,O11 (READY); every other lane READY at iteration 02.
**Alternatives considered:** a test-architect iteration 04 on a one-clause row the lane wrote itself (no judgement left to make; M cap is 4).
**Evidence:** design.md § Testing strategy bind refusals and commit rows, `test/test_companion_texts.py` row, End-to-end step 7, D7 step 6, D9 Steps 5 and 6.
**Supersedes:** DL-027 (its claim that the per-file check had a row)
**Artifacts touched:** design.md, review/review-latest.md, decisions/decision-log.md

## DL-029 — 2026-12-31T05:30:45Z — spec-author — phase:TASKS

**Decision:** Three waves: the record writer, the gates' first candidate and every operator text first; `companion show` and `commit` second; `companion bind`, the end-to-end check and the map last.
**Driver:** `parallel-by-default.md` (independent work in one wave); D6 steps 5 and 6 call D7 step 6 and D8's writer and D6 step 7 calls D3's writer; the three commands share `install_mode.py`, so they cannot share a wave.
**Alternatives considered:** the texts in a last wave, as issue-169's tasks place theirs — rejected, they import nothing and name no path this change creates; `bind` before `commit` — rejected, its commit and push are `commit`'s.
**Evidence:** design.md D3, D6 steps 5 to 7, D7 step 6, D8, § Components; `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists`
**Artifacts touched:** tasks.md

## DL-030 — 2026-12-31T05:30:45Z — spec-author — phase:TASKS

**Decision:** Wave 2's commit and show rows bind their clone with `write_root_record` and seed the companion's `.gitignore` and `.gitattributes` in the fixture, so they depend on no wave-3 code.
**Driver:** the wave rule (a wave depends only on earlier waves); the commit row's union merge needs D6 step 4's `.gitattributes`.
**Alternatives considered:** binding through `companion bind` — rejected, it is built in wave 3.
**Evidence:** design.md D3, D6 step 4, § Testing strategy (show and commit rows)
**Artifacts touched:** tasks.md

## DL-031 — 2026-12-31T06:40:00Z — issue-work-orchestrator — phase:TASKS_REVIEW

**Decision:** tasks approved at iteration 02, the M tasks cap, after applying test-architect iteration-02 B2 and C3 and spec-review iteration-02's D line verbatim; DL-029's "issue-169's tasks" means issue-177's tasks (spec-review iteration-01 D1).
**Driver:** review/test-architect/tasks-iteration-02.md#B2,C3 ("With B2's edit applied, both GAPs close and the lane is READY"); review/spec-review/tasks-iteration-02.md (READY).
**Alternatives considered:** a third tasks iteration (over the M cap of 2; the edits are the lanes' own text).
**Evidence:** tasks.md 1.3 (the orchestrator's PREPARE and DOCUMENT phrases, the `Cut`/`_holds` matching) and wave 1's command note.
**Supersedes:** DL-029 (its issue-169 citation only)
**Artifacts touched:** tasks.md, review/review-latest.md, decisions/decision-log.md

## DL-032 — 2026-12-31T09:19:03Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** `companion bind` judges `--path` as given before resolving it (a part ending in a space or a period is refused), takes `companion.lock` after steps 1 and 2, deletes a moved file only while P still holds its bytes, and refuses a spec name found in two checkouts.
**Driver:** task 3.1's report: on Windows `Path.resolve()` drops a part's trailing space, so D6 step 2's resolve-then-judge order would accept such a path; task 3.3's report.
**Alternatives considered:** `refuse_root` on the unresolved path (it judges the record text, not the argument's parts).
**Evidence:** src/payload/scripts/install_mode.py `_given_problem`, `bind_request`, `delete_moved`; test_install_mode_companion.py `test_bind_refuses[a-part-ending-in-a-space]`.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/install_mode.py, decisions/decision-log.md

## DL-033 — 2026-12-31T10:58:34Z — issue-work-orchestrator — phase:VERIFY

**Decision:** verification iteration 01's R1 to R3 are accepted as test gaps and closed by test rows only (a read-back mismatch, a non-ASCII companion path, a push the origin rejects), each proven to kill its surviving mutant; the code is unchanged.
**Driver:** review/adversarial-verifier/verify-iteration-01.md R1 (AC-5.1), R2 (AC-1.4), R3 (AC-3.1).
**Alternatives considered:** none (each mutant survived the full module and the end-to-end check).
**Evidence:** evidence/verify/mutant-wave-3-m2.txt, mutant-wave-3-m11.txt, mutant-wave-2-m10.txt.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_install_mode_companion.py, test/e2e_installer/e2e_companion.py, decisions/decision-log.md

## DL-034 — 2026-12-31T12:19:17Z — issue-work-orchestrator — phase:VERIFY

**Decision:** verification iteration 02 confirms R1 to R3 and the e2e weak spot closed and refutes R1b to R3b, three branch lines no test runs (the path-batch cut, the second ignore check after seeding, the branchless-companion refusal); they are closed by test rows only, PROOF_GATE cycle 2 of 3.
**Driver:** review/adversarial-verifier/verify-iteration-02.md R1b (AC-5.1), R2b (AC-1.4), R3b (AC-3.1).
**Alternatives considered:** none (each line is reachable and written by this branch).
**Evidence:** evidence/verify/reverify-02-r1.txt to reverify-02-r4.txt (each original mutant now fails its rows).
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_install_mode_companion.py, decisions/decision-log.md

## DL-035 — 2026-12-31T13:39:34Z — code-merge-reviewer — phase:VERIFY

**Decision:** merge origin/main 32b910c (issue 209, Python git hooks) with no textual conflict and pin test_companion_texts.py `RULE_8_TEXT` to the trunk's Rule 8, whose Part 2.2 hook files row is now items 1, 2, 4 with no `scripts/setup-hooks.sh`; no code changes.
**Driver:** `test_rule_8_keeps_its_text` (UB-5) failed after the merge on that row alone; this branch never edits Rule 8, so UB-5's base is the trunk's text.
**Alternatives considered:** restoring the old row in setup-claude.txt — rejected: it drops issue 209's intent and fails test_install_mode_texts.py's `DivergingStep.absent`.
**Evidence:** evidence/green/merge-32b910c.txt; the ledger union holds 154 base + 7 ours + 12 theirs = 173 distinct rows, each once; `companion bind` copies the hidden `scripts/` (so `setup_hooks.py`) and leaves `framework-install-mode.json` in place, so `setup_hooks.py --session-start` still exits 3 on a bound no-commit clone.
**Supersedes:** none
**Artifacts touched:** test/test_companion_texts.py, evidence/green/merge-32b910c.txt, decisions/decision-log.md

## DL-036 — 2026-12-31T15:24:28Z — code-merge-reviewer — phase:VERIFY

**Decision:** merge origin/main e9e7367 (issue 107, fleet keeper core) resolving its one conflict, the `install_mode.py` bullet's Designs list in docs/forLLMConsumption.md, as this branch's three-spec list followed by the trunk's new `src/payload/scripts/fleet.py` bullet; nothing dropped, no code changes.
**Driver:** `git merge --no-ff --no-commit origin/main` left docs/forLLMConsumption.md unmerged: this branch added the issue-174 spec to the Designs line the trunk's fleet.py bullet was inserted after.
**Alternatives considered:** none (a list extension and a new bullet are disjoint edits).
**Evidence:** evidence/green/merge-e9e7367.txt (1161 passed); the map is HEAD plus the fleet.py bullet and MERGE_HEAD plus this branch's four map edits, 27,182 bytes against the 40,000 cap; the ledger union holds 165 base + 8 ours + 5 theirs = 178 distinct rows, each once; only the two docs files were touched by both sides, and fleet_keeper resolves the root through `hooklib.framework_root`, which this branch leaves unchanged.
**Supersedes:** none
**Artifacts touched:** docs/forLLMConsumption.md, evidence/green/merge-e9e7367.txt, decisions/decision-log.md
