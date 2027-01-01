# Decision Log

## DL-001 — 2027-01-01T05:37:22Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: a feature across the wrappers' claim verbs, the install record, the claim gate and the work texts, with one design choice (where the shared place lives).
**Driver:** #191 body, "Tier: M"; `proportionality.md` tier table.
**Alternatives considered:** S (no: it adds an interface, a claims place and its verbs).
**Evidence:** #191 § Ask and § Where; research/shared-claim-place.md § 1.
**Supersedes:** none
**Artifacts touched:** none

## DL-002 — 2027-01-01T05:37:22Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The shared place is the existing claim label `sff-claim-<N>` created on a claims repository (GitHub) or claims project (GitLab) that is not the target and that every contributor can write.
**Driver:** the #166 report § 8 item 7 makes the place "that issue's design choice"; the issue's end-to-end item needs claimers racing on an ephemeral `sff-test-*` forge repository.
**Alternatives considered:** `mkdir` locks on a shared filesystem (atomicity on a network filesystem not guaranteed; CI cannot race two machines on it; no carry-over to #186); a compare-and-swap git ref (rejected by #101 D1; a push from the target clone runs the no-commit pre-push checks).
**Evidence:** research/shared-claim-place.md § 4; `test/forge/forge_claim_race.py` `test_concurrent_claimers_leave_one_holder`; `.claude/specs/issue-101-exclusive-claims/design.md` D1.
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2027-01-01T05:37:22Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** "Backlog state" is the claims only; notes and questions stay in the spec directory and the run's state, as #172 decided.
**Driver:** #191 open question 2.
**Alternatives considered:** notes on the claims repository (that is #186's companion tracker, stage 2).
**Evidence:** `.claude/specs/issue-172-no-commit-work-session/decisions/decision-log.md` DL-004.
**Supersedes:** none
**Artifacts touched:** none

## DL-004 — 2027-01-01T05:37:22Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** An abandoned claim is retired with the existing release by claimer host (`release-issue N --claim-host H`, `issue release N --claim-host H`) against the claims place; carrying claims over to #186 is left to #186 (the claims repository may be the one `companion bind` later binds).
**Driver:** #191 open question 3.
**Alternatives considered:** an expiry or heartbeat on the label (a new mechanism; scope is stage 1).
**Evidence:** `claim.py` `cmd_release_issue`; research/shared-claim-place.md § 1.
**Supersedes:** none
**Artifacts touched:** none

## DL-005 — 2027-01-01T05:37:22Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The install records the claims place in the clone's install-mode record (a member beside `mode` and `disclosure`), never in a committed file; with no claims place recorded, #172's behaviour holds unchanged.
**Driver:** #191 work item "how the install records it"; the record is per clone, in the git common directory, and already read by both wrappers and the hooks.
**Alternatives considered:** a `framework_settings.py` key in `config/framework.json` (a file the no-commit install hides in the tree, shared by every clone of a companion later).
**Evidence:** `install_mode.py` `record_mode`, `read_disclosure`; `hooklib.recorded_install_mode`; `github_wrapper._refuse_no_commit`.
**Supersedes:** none
**Artifacts touched:** none

## DL-006 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** The list verb is `list-claims` and `issue claims` on GitHub (one `ClaimSubcommand` entry, as every claim verb has a flat and a nested spelling) and `issue claims` on GitLab (its verbs live in groups).
**Driver:** requirements.md Glossary "List verb" (the design names it); AC-3.1.
**Alternatives considered:** `issue list --claims` (overloads the issue listing with label output); a `claims` top-level group (no other claim verb lives there).
**Evidence:** `github_api/commands/claim.py` `CLAIM_SUBCOMMANDS`, `register`; `gitlab_api/commands/issue.py` `_register_claims`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** `_refuse_no_commit` returns the validated claims place and the entry point sets it on `args` (`claims_place` / `claims_project`); the existing claim handlers branch on it and call the existing label helpers with the place.
**Driver:** AC-2.1 to AC-2.5; the conductor's constraint to reuse the claim helpers and to learn the place through `install_mode` on #172's import path.
**Alternatives considered:** handlers reading the record themselves (a second reader path and a second refusal site); a separate team handler set (a second claim implementation).
**Evidence:** `github_wrapper.main` and `gitlab_wrapper._run` call `_refuse_no_commit` before the handler; `claim.py` `_read_claim_label`, `_acquire_claim_label`, `_retire_claim_label` take owner and repo; `issue.py` `_read_claim_label`, `_acquire`, `_retire_claim_label` take project.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** An unreadable mode record refuses all four claims verbs with exit 2, the claim check and the list verb included.
**Driver:** AC-2.5 ("every claim verb and the list verb SHALL exit 2" where the record cannot be read).
**Alternatives considered:** the claim check and the list verb read the target as #172 left a read (contradicts AC-2.5).
**Evidence:** requirements.md AC-2.5; `test_github_wrapper_no_commit.py` `test_an_unreadable_record_leaves_a_read_alone` uses `get-issue` only; `test_gitlab_wrapper_no_commit.py` `UNREADABLE_READS` holds `issue show` and `queue-status` only.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** GitLab decides "the claims place is the target" from the text where both are paths or both numeric, and from one read of the claims project (`tenant-scale#retrieve-a-project`, its `id` or `path_with_namespace`) where exactly one is numeric.
**Driver:** AC-2.5 (the place is the target); AC-1.2 admits a path or a numeric id, and `gitlab.project_id` may be either.
**Alternatives considered:** text only (misses an id naming the target's path); refusing a numeric claims place (narrows AC-1.2).
**Evidence:** `docs/api-reference/gitlab/rest/tenant-scale.md` "Retrieve a project"; `test/forge_gitlab/forge_fixture.py` reads `path_with_namespace`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** Only a JSON string matching `CLAIMS_PLACE_RE` is a claims place in the record; a JSON number, null or list is refused.
**Driver:** AC-1.3 (a member that is not a claims place, null included, exits 1); `set` writes the place as text.
**Alternatives considered:** a JSON integer accepted as a GitLab id (a second form of one value that `set` never writes).
**Evidence:** `install_mode.py` `record_mode` writes members as given strings; requirements.md AC-1.2, AC-1.3.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check is one test in each `forge_claim_race.py`, whose claims place a support-module context manager creates and deletes behind a name guard.
**Driver:** AC-7.1; `module_problems` and `gitlab_module_problems` let only the support module create or delete a repository or project.
**Alternatives considered:** a new forge module (copies the claimers, `run_together` use and the race judge); a session fixture (every forge test pays for a second repository).
**Evidence:** `test/forge/forge_claim_race.py` `test_concurrent_claimers_leave_one_holder`, `_is_claim_refusal`; `test/forge_gitlab/forge_claim_race.py` `_refusal_problem`; `test/forge/ephemeral.py` `provision`, `delete_ephemeral`.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2027-01-01T06:10:09Z — spec-author — phase:DESIGN

**Decision:** Rule 8's team question recommends `alone`.
**Driver:** AC-6.2; `continuous-work.md` puts the recommended option first, and AC-6.2 lists the alone option first.
**Alternatives considered:** recommending `team` (needs a claims place the operator must create before answering).
**Evidence:** requirements.md AC-6.2; `prompts/setup-claude.txt` Rule 8 disclosure question block.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2027-01-01T06:12:09Z — spec-author — phase:DESIGN

**Decision:** An unreadable mode record or claims member refuses the start and release verbs with exit 2 as #172 refuses a write, while the claim check and the list verb read the target as #172 leaves every read; exit 2 for every claims verb is kept for a place the forge cannot name and for the target as the place.
**Driver:** the conductor's ruling on the AC-2.5 gap; AC-2.5 restated in two parts.
**Alternatives considered:** exit 2 for all four verbs on an unreadable record (DL-008: the gate then allows with its no-verdict note instead of blocking on exit 3).
**Evidence:** requirements.md AC-2.5; `hooklib.recorded_install_mode` reads an unreadable record as None; `gate_claim.run` blocks on exit 3.
**Supersedes:** DL-008
**Artifacts touched:** requirements.md, design.md

## DL-014 — 2027-01-01T06:35:56Z — spec-author — phase:DESIGN

**Decision:** The GitLab team start refuses naming `sff-claim-<N>` and an unknown holder where the create answers `409` and the re-read shows no label, as GitHub's `_refuse_unreadable_taken_label` does; any other create error is raised as it is.
**Driver:** review R1 (spec-review B1 = test-architect B1); AC-2.2, AC-7.1.
**Alternatives considered:** spec-review's restatement qualifying GitLab in AC-2.2 and AC-7.1 (the refusal names the create's own error); refusing on any create error (a token that cannot write the place would read as a lost race).
**Evidence:** `gitlab_api/commands/issue.py` `_acquire`; `github_api/commands/claim.py` `_names_taken`, `_refuse_unreadable_taken_label`; `test/forge_gitlab/forge_claim_race.py` `_refusal_problem`; `docs/api-reference/gitlab/conventions.md` `409`; review/test-architect/iteration-01.md#B1.
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2027-01-01T06:35:56Z — spec-author — phase:DESIGN

**Decision:** GitHub's `_refuse_no_commit` decides "the claims place is the target" from one `repos/get` read of the place and one of the target, refusing with exit 2 where the `id`s are equal and where either read raises or answers no integer `id`, which closes the former-name residual; GitLab's DL-009 read refuses an answer holding no integer `id` or string `path_with_namespace`.
**Driver:** review-latest.md design correction (security C2, C3); AC-2.5.
**Alternatives considered:** the casefolded text of the place and the origin (a former name on either side passes, GitHub redirects it); the reads in the team handler (`_run_command` maps a handler's `GitHubAPIError` to exit 1, AC-2.5 needs 2).
**Evidence:** `docs/api-reference/github/rest/repos.md` "Get a repository"; `github_api/transport.py` `CredentialStrippingRedirectHandler`; `github_wrapper.main` (`EXIT_REFUSED`), `_run_command` (`EXIT_API_ERROR`); review/security/iteration-01.md#C2, #C3.
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-016 — 2027-01-01T08:18:06Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** GitLab's reads-and-pushes claim-check rows compare against the no-record run only; the one-process bound of tasks.md T2.1 is asserted on GitHub's harness alone.
**Driver:** T2.3 report: the GitLab no-commit harness records no subprocesses; adding that is a harness change outside T2.3's Files and the frozen scope.
**Alternatives considered:** a subprocess recorder in `gitlab_wrapper_fixtures.py` (a fixture change no task owns).
**Evidence:** `src/payload/test/test_gitlab_wrapper_no_commit.py` `ALLOWED_ARGVS` comment; `src/payload/test/gitlab_wrapper_fixtures.py`.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_gitlab_wrapper_no_commit.py

## DL-017 — 2027-01-01T08:37:51Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Accept T3.1's reading of C6: claim sites carry the start spans, the `none` sentence, `any other exit` and `standard error`; release sites the release spans and sentence; every span in both forge forms; T3.2's Rule 8 text carries AC-6.3's two role links in place of C7's citation note.
**Driver:** AC-6.1 names every site and the § Testing Strategy row lists one token set; AC-6.3 gives the links; security "Fail direction" relies on the stop at `get --claims`.
**Alternatives considered:** only the tokens each C6 row spells out (leaves SELECT and non-negotiable 3 without the fail direction AC-6.1 requires).
**Evidence:** `test/test_no_commit_work_texts.py` `test_the_team_claim_at_each_site`; `test/test_companion_texts.py` `RULE_8_TEXT`.
**Supersedes:** none
**Artifacts touched:** test/test_no_commit_work_texts.py, test/test_install_mode_texts.py, test/test_companion_texts.py

## DL-018 — 2027-01-01T08:58:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** GitLab's handler-side mixed-form read that itself fails raises as the API error it is (exit 1, nothing written); exit 2 stays for the compared answers C4 lists. T2.1's `_the_target_as` expected reads corrected to the place then the target, the order of design C3 step 6.
**Driver:** T2.4 and T2.2 reports; design C4 "The team branch" (the read is the handler's first request) and C3 step 6 (DL-015).
**Alternatives considered:** moving the GitLab read into `_refuse_no_commit` for exit 2 (C4 places it in the handler).
**Evidence:** `gitlab_api/commands/issue.py` `_refuse_the_target_as_claims`; `test_github_wrapper_team_claims.py` `_the_target_as`, `TARGET_CHECK_PATHS`.
**Supersedes:** none
**Artifacts touched:** src/payload/scripts/gitlab_api/commands/issue.py, src/payload/test/test_github_wrapper_team_claims.py

## DL-019 — 2027-01-01T09:25:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** An unexpected `get --claims` exit at SELECT releases step 3's lock and the issue is not taken; SELECT goes on as after any failed claim, as `auto-work.md` words it; no stop-selecting rule is added.
**Driver:** T3.4 report; AC-6.1 ("stop the claim step ... the issue not taken"), C6's SELECT row (a failed claim releases the lock, SELECT takes the next candidate).
**Alternatives considered:** stop selecting on the first failure (a rule AC-6.1 does not state; the frozen scope).
**Evidence:** `clients/claude/agents/issue-work-orchestrator.md` "The no-commit install"; `clients/claude/commands/auto-work.md` non-negotiable 3.
**Supersedes:** none
**Artifacts touched:** clients/claude/agents/issue-work-orchestrator.md, clients/claude/commands/auto-work.md

## DL-020 — 2027-01-01T10:05:00Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Verify 01's REFUTED V1 to V3 are closed with tests only: the unanswered `repos/get` read, GitLab's non-object listed label and `project_number`'s bool guard are pinned so M11 and M12 are killed; the product code stays as it is.
**Driver:** review/verify-01.md V1, V2, V3 (surviving mutants M11, M12); CI run 53117543457 green.
**Alternatives considered:** removing the three guards (they are the fail-closed arms DL-009 and DL-015 name).
**Evidence:** review/verify-01.md#V1, #V2, #V3; `github_wrapper.py` `_repository_id`; `gitlab_api/commands/issue.py` `_claim_entry`; `gitlab_api/commands/_common.py` `project_number`.
**Supersedes:** none
**Artifacts touched:** src/payload/test/test_github_wrapper_team_claims.py, src/payload/test/test_gitlab_wrapper_team_claims.py
