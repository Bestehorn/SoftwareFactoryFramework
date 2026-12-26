# Findings Ledger

Findings recorded but deliberately NOT filed as issues, per
`.claude/rules/issue-filing-discipline.md`. Active rows only: a row older than six weeks
is promoted to an issue, enforced by a test or rule (`enforced <path>`), or archived
verbatim to docs/archive/findings-ledger-<YYYY-MM>.md by /compile-memory. Nothing is
deleted from git; what changes is what a session loads.

| Date | Subject | Finding | Evidence | Why not filed | Status |
|---|---|---|---|---|---|
| 2026-11-11 | github_api pulls | pulls/update-branch declared and refused by call (None gate) | issue-14 DL-002 | closes the issue-32 DL-002 row | enforced src/payload/test/test_github_api_pulls.py |
| 2026-11-11 | github_api code-scanning | code-scanning/commit-autofix declared and refused by call (None gate) | issue-14 DL-002 | closes the issue-31 DL-003 row | enforced src/payload/test/test_github_api_code_scanning.py |
| 2026-11-11 | github_api copilot | content-exclusion record sends any body key (body_params {*}) | issue-14 DL-002 | closes the issue-33 DL-004 row | enforced src/payload/test/test_github_api_copilot.py |
| 2026-11-11 | gitlab_api package | Conan v1 project endpoints and the NuGet /v2 upload stay pending: several keys under one Reference | issue-43 requirements Residuals; DL-003 | routed to #63 F1 | promoted #63 |
| 2026-11-11 | gitlab_api package | the two ${CI_REGISTRY} keys stay pending: they need the registry host, a /jwt/auth token, a second origin | issue-43 requirements Residuals; DL-002 | routed to #63 F4 | promoted #63 |
| 2026-11-11 | gitlab_api package | Conan v1 project endpoints and the NuGet v2 upload mapped: several keys per Reference | issue-63 design D1, D8 | closes the issue-43 DL-003 row | enforced src/payload/test/test_gitlab_api_package.py |
| 2026-11-11 | gitlab_api package | the two ${CI_REGISTRY} keys mapped: sent to the registry host with its jwt/auth token | issue-63 design D4, D8 | closes the issue-43 DL-002 row | enforced src/payload/test/test_gitlab_api_package.py |
| 2026-11-11 | gitlab_api plan | emoji MR/snippet and group notification_settings keys mapped: several per Reference | issue-63 design D1, D8 | closes the issue-39 Residuals row | enforced src/payload/test/test_gitlab_api_plan.py |
| 2026-11-11 | gitlab_api security | other endpoints, HOST path, X-Gitlab header control mapped | issue-63 design D1, D4, D5 | closes the issue-42 DL-003 row | enforced src/payload/test/test_gitlab_api_software_supply_chain_security.py |
| 2026-11-11 | gitlab_api security | risk-management PENDING empty: other dependency_list_exports endpoints | issue-63 design D1, D8 | closes the issue-42 DL-003 row | enforced src/payload/test/test_gitlab_api_security_risk_management.py |
| 2026-11-11 | gitlab_api openapi-only | NuGet symbol-file Symbolchecksum header declared, sent when the call gives it | issue-63 design D5 | closes the issue-40 Residuals row | enforced src/payload/test/test_gitlab_api_openapi_only.py |
| 2026-11-11 | gitlab_api create | archive[.format], the two-:id group SSH certificate path and changelog.txt mapped | issue-63 design D1-D3, D8 | closes the issue-35 Residuals row | enforced src/payload/test/test_gitlab_api_create.py |
| 2026-11-11 | gitlab_api verify | later endpoints of multi-endpoint sections mapped; globs, merge-train add stay pending | issue-63 design D1, D8 | closes issue-37 DL-003 row in part | enforced src/payload/test/test_gitlab_api_verify.py |
| 2026-11-11 | gitlab_api 13 stages | developer-experience PENDING empty: the literal example endpoints | issue-63 design D1, D8 | closes the issue-38 DL-002 row here | enforced src/payload/test/test_gitlab_api_developer_experience.py |
| 2026-11-11 | gitlab_api 13 stages | fulfillment PENDING empty: the other ldap_group_links endpoint | issue-63 design D1, D8 | closes the issue-38 DL-002 row here | enforced src/payload/test/test_gitlab_api_fulfillment.py |
| 2026-11-11 | gitlab_api 13 stages | tenant-scale PENDING empty: the two-:id token paths and other endpoints | issue-63 design D1, D2, D8 | closes the issue-38 DL-002 row here | enforced src/payload/test/test_gitlab_api_tenant_scale.py |
| 2026-11-11 | gitlab_api 13 stages | S3 import's two-level override_params rows recorded; call refuses it | issue-63 design D6, D8 | closes the issue-38 DL-002 row here | enforced src/payload/test/test_gitlab_api_gitlab_dedicated.py |
| 2026-11-11 | gitlab_api plan | clone-an-issue and create-a-merge-request-note declared; call refuses both (None gate) | issue-15 DL-002 | closes the issue-39 DL-003 row | enforced src/payload/test/test_gitlab_api_plan.py |
| 2026-11-11 | gitlab_api create | the 12 create branch writers declared; call refuses each (None gate) | issue-15 DL-002 | closes the issue-35 DL-002 row (create part) | enforced src/payload/test/test_gitlab_api_create.py |
| 2026-11-11 | gitlab_api ai-coding | rebase-a-merge-request declared; call refuses it (None gate) | issue-15 DL-002 | closes the issue-35 DL-002 row (rebase part) | enforced src/payload/test/test_gitlab_api_ai_coding.py |
| 2026-11-11 | gitlab_api verify | the two artifact glob downloads sent; the merge-train add refused (None gate) | issue-15 DL-002 | closes the rest of the issue-37 DL-003 row | enforced src/payload/test/test_gitlab_api_verify.py |
| 2026-11-11 | gitlab_api orbit | retrieve-a-deployed-skill-file glob read declared and sent | issue-15 DL-002 | closes the orbit part of the issue-38 DL-002 row | enforced src/payload/test/test_gitlab_api_orbit.py |
| 2026-11-11 | gitlab_api agent-foundations | flow trigger and restart declared; call refuses both | issue-15 DL-002 | closes the flow part of the issue-38 DL-005 row | enforced src/payload/test/test_gitlab_api_agent_foundations.py |
| 2026-11-11 | gitlab_api dedicated | archive imports and import-relation declared, call refuses each | issue-15 DL-002 | closes the imports of the issue-38 DL-005 row | enforced src/payload/test/test_gitlab_api_gitlab_dedicated.py |
| 2026-11-11 | gitlab_api package | PUT projects/:id/ (container registry visibility) declared; call refuses it | issue-15 DL-002 | closes the issue-43 DL-006 row | enforced src/payload/test/test_gitlab_api_package.py |
| 2026-11-12 | forge provision | failed wrapper load before provision's try leaves an empty temp dir | test/forge/ephemeral.py provision; #10 task 4.5 | not observed; reaper clears it | open |
| 2026-11-12 | forge S4 scope | merge steward and delivery CI not yet tested against a real forge (S4 names them) | #10 design.md Residuals | outside #10's ask | open |
| 2026-11-12 | forge origin guard | the marker guard judges the repository name only, not the owner | #10 requirements.md Residuals | the token reaches only the test org | open |
| 2026-11-12 | ci.yml report job | report uses if: always(); GitHub advises !cancelled() for a job that checks out | #10 review best-practice iteration-01 C1 | pre-existing, workflow-wide | open |
| 2026-11-12 | ci.yml action pins | checkout@v4 and setup-python@v5 declare the deprecated Node 20 runtime | #10 review best-practice iteration-01 C2 | workflow-wide; runners still run them | open |
| 2026-11-12 | forge CI secret | no protected deployment environment gates SFF_TEST_TOKEN | #10 review security iteration-01 | same-repo authors are trusted; outside the ask | open |
| 2026-11-12 | github wrapper origin | without the marker an owner holding @ is still accepted | #10 review security iteration-01 | pre-existing; UB-3 keeps it | open |
| 2026-11-12 | github wrapper 403 | a 403 refusal does not print X-Accepted-GitHub-Permissions | #10 review devops iteration-01 | enhancement; GitHub's message suffices | open |
| 2026-11-12 | forge token expiry | an expired test token fails every forge job until secret and file are renewed | #10 review devops iteration-01 | operator duty; docs/forge-suite.md | open |
| 2026-11-12 | forge local interrupt | an interrupted local run leaves its workspace with the clone's token copy in temp | #10 design.md Residuals | reap_agent_temp --scoped-temp --apply clears it | open |
| 2026-11-12 | forge CI credential | write_test_credential writes the CI file with the default mode | #10 review security verify-01 C1 | hosted runners are single-use VMs | open |
| 2026-11-12 | forge create answer | a create exiting 0 with an unreadable answer keeps created None; repo left for the sweep | #10 review spec-review verify-01 C1 | not observed | open |
| 2026-11-12 | forge checks family | the checks family is named, not called: fine-grained tokens cannot call the Checks API | #10 design.md D6 | token-kind limit | open |
| 2026-11-13 | forge local credential | the main checkout has no credentials/github-sff-testing-pat.txt; only local forge runs need it | #10 comment 6834467302 | operator machine setup; docs/forge-suite.md | open |
| 2026-11-22 | forge-gitlab rate limit | gitlab.com's proposed Free per-user limit (git included) is not in effect; runs of one service account would share it | issue-11 review devops iter-01 C4 | not yet in effect | open |
| 2026-11-22 | forge-gitlab git helper | reused SubprocessGitRunner resets helpers only for authenticated commands; an unauthenticated remote one asks the user's helper | issue-11 security iter-01 C3 | no such command | open |
| 2026-11-22 | forge-gitlab confinement | the layout rule confines create-a-project and delete-a-project only; create-a-project-for-a-user would pass it | issue-11 task 3.2 report; design D6 | D6 calls no such record | open |
| 2026-11-22 | run_tests --cov | run_tests.py reads --cov=<path> as its own --coverage flag and exits 2, so pytest-cov cannot be scoped to one path | issue-11 evidence/verify/refutation-report.md | outside issue 11's diff | open |
| 2026-11-22 | ci.yml action pins | checkout@v4 and setup-python@v5 target deprecated Node.js 20; runners force Node.js 24 with a warning | issue-11 best-practice verify-01 C2 | every job shares the pins | open |
| 2026-11-22 | named-parameter rule scope | merged suites call re/ast positionally though coding-standards rule 4 says named parameters at all call sites | issue-11 standards verify-01 C1 | codebase-wide practice | open |
| 2026-12-04 | gitlab_api issue claim | issue start/assign replace the assignee set; issue release unassigns all | issue-78 change.md Residuals | not one of #78's four GitHub defects | open |
| 2026-12-04 | clients intake, product-mgmt agents | Discovery globs scripts/*issue*,*ticket*,*bug*, missing both wrappers (both clients) | issue-78 change.md Residuals | same defect as #78 item 9; not its work item | open |
| 2026-12-04 | merge_steward docstring | its wrapper-verb list omits record-landing | issue-78 evidence/verify/refutation-report.md | outside #78 AC-1.3 (check-pr only) | open |
| 2026-12-04 | github_api forge suite | no sff-test-* case for get-logs --failed-only, release-issue, --body-file | issue-78 change.md Residuals | get-logs needs a red workflow run there | open |
| 2026-12-04 | issue-78 verify review | C1-C2, D1-D2 open: ladder updated_at on GitLab, present-rows for 5 sites, get-logs help, item 10 wording | issue-78 review/spec-review-agent/verify-01.md | below A/B; VERIFY opens no round | open |
| 2026-12-05 | issue-77 phrase tests | a reworded false sentence can pass any finite phrase list; 3 verifier rounds found more | issue-77 refutation-report.md; DL-008 | accepted at the proof cap; prose reviewed | open |
| 2026-12-05 | kiro @name invocations | clients/kiro/README.md Contents and setup-kiro PART 1 show only the pre-V3 @name form | issue-77 change.md Residuals | outside #77 AC-5 (false claims only) | open |
| 2026-12-05 | test/forge fetch_seed | the GitHub suite's fetch_seed fetches once after creation, as the GitLab one did | issue-77-gitlab-seed-fetch-wait change.md Residuals | no GitHub failure of that kind recorded | open |
| 2026-12-05 | forge_gitlab support, local | two git-commit steps hit the 60 s bound under host load; green on rerun and in CI | issue-77-gitlab-seed-fetch-wait red/wave-1.txt | load-bound; no CI failure | open |
| 2026-12-07 | gitlab_api call class | archive/unarchive-a-project, pages_access_level=public and CI/CD variable writes stay callable | issue-79 requirements.md Residuals | outside #79's Where list and AC-4.1 pattern | open |
| 2026-12-07 | call class, access grants | collaborator, deploy-key, member, share and access-token records stay callable on both forges | issue-79 requirements.md Residuals | grants access, not in #79's class | open |
| 2026-12-07 | call class, other deletes | label, review/commit comment, issue note/thread, issue and pipeline deletes stay callable | issue-79 requirements.md Residuals | outside #79's Where list and AC-4.1 pattern | open |
| 2026-12-07 | github_api marker exception | transport re-sends a 307 from a renamed sff-test-* repo's old name (RESENT_METHODS) | issue-79 design.md Security Considerations | residual of the marker exception Q1 accepted | open |
| 2026-12-07 | call marker exception, renames | a real repo can be renamed into sff-test-* and then deleted under the marker | issue-79 security verify-01.md C1 | two deliberate steps; rename not in #79's class | open |
| 2026-12-19 | ci-capacity-ladder.md | Rung 2 verb list gains issue search at promotion | #84 design.md Residuals | the doc is read against the installed wrapper | open |
| 2026-12-19 | wrapper commands/ | after #85, two contract modules per package share count and instant readers | #84 review/standards-reviewer/iteration-01.md C7 | copies may drift; fold after both land | open |
| 2026-12-19 | git-push.md, ladder Rung 0 | pick a run via call ...runs-for-repo --query head_sha= until ci runs is promoted | issue-85 design.md Residuals | then name ci runs --sha in both | open |
| 2026-12-19 | forge suites, ci grep | no sff-test-* red-run case: needs Workflows write on the token, GitLab runner verification | issue-85 DL-003, issue comment | operator-only grants | open |
| 2026-12-20 | ci-capacity-ladder.md | Rung 2 search step names issue search | v2026.12.20 promotion; RUNG_2_LADDER rows | closes the 2026-12-19 #84 Residuals row | enforced test/test_wrapper_verb_instructions.py |
| 2026-12-22 | text tests | A phrase-presence test misses a negation inserted before a pinned phrase | issue-98 spec evidence/REPORT.md R1 | inherent to presence tests; nothing observed | open |
| 2026-12-22 | merge_steward after_red_train | interrupted culprit judgement may skip _return_issue's issue comment on resume | code reading, #97 task 1.3 | not reproduced; theoretical | open |
| 2026-12-23 | gitlab_api issue claim | issue release unassigned every assignee; it now keeps the others | issue-101 design.md D4 | closes the 2026-12-04 row in part | enforced src/payload/test/test_gitlab_wrapper_compat.py |
| 2026-12-23 | gitlab_api exceptions | raises pass the message positionally package-wide (coding-standards rule 4) | issue-101 review/standards/verify-iteration-01.md C1 | needs a package-wide message= pass | open |
| 2026-12-23 | kiro hooks | python3-only macOS/Linux host runs no Kiro gate: no per-host layer | .claude/specs/issue-96-python3-only-hosts/decisions/decision-log.md DL-003 | deferred: #96 AC-1; setup-kiro.txt stops that install | open |
| 2026-12-23 | gitlab claim | issue start: name-taken create + unreadable re-read raises the create error; GitHub twin fixed | #96 DL-010; gitlab_api/commands/issue.py _acquire | not observed on GitLab | open |
| 2026-12-23 | hooks atomic writes | write_json_atomic, gate_scoped_temp: one os.replace try (Windows refusal) | issue 91 DL-014 | no failure seen there | open |
| 2026-12-23 | orchestrator landing check | merge-base --is-ancestor <sha> origin/<main> uses a short name a tag can override | #92 design Residuals; SE1-1 | outside #92's ask; not observed | open |
| 2026-12-23 | hooklib refs_fingerprint | with reftable refs a fetch leaves the fingerprint unchanged, so the freshness cache can hide a release | #92 design Residuals; BP1-6 | pre-existing; no reftable clone observed | open |
| 2026-12-23 | hooklib framework_follow_lines | the printed fast-forward carries the trunk ref unquoted; a ref with shell characters is not refused | #92 design Residuals | refs come from local remote config; not observed | open |
| 2026-12-23 | hooklib is_main_checkout | a main checkout made with --separate-git-dir has a .git file, so it gets the lag line only and no verdict | #92 review/best-practice verify-01 C1 | fails safe; no such checkout observed | open |
| 2026-12-23 | hooklib framework_stale_cached | a failed or timed-out git call reads as not stale and is cached until a fetch moves a tracking ref | #92 review/best-practice verify-01 C2 | pre-existing; not observed | open |
| 2026-12-23 | gate_reinject working-tree note | the session-start working-tree note runs git status without --no-optional-locks | #92 review/best-practice verify-01 C3 | pre-existing; no lock contention observed | open |
| 2026-12-24 | framework_update_check listing | protocol.allow not pinned in the ls-remote argv (never; always for https, ssh, file) | issue-90 design.md Residuals | would close the :// transport route; no misuse observed | open |
| 2026-12-24 | setup-kiro.txt Step F | runs git remote get-url origin on the project's origin; a token in that URL would enter the session | issue-90 security verify-01 SE-V1 | outside issue 90; none observed | open |
| 2026-12-24 | update-issue take | take skips the trunk-carries-tag check | #93 design.md Residuals | new scope; AC-3.6 refuses while the survivor is open | open |
| 2026-12-24 | update-issue file | duplicate closed without GitHub state_reason duplicate | #93 review/best-practice/iteration-01.md C3 | needs a new wrapper option | open |
| 2026-12-24 | update-step list reads | GitHub list lag can hide a fresh hold or close from take/file | issue-93 DL-024, DL-026 | no damage observed; design change | open |
| 2026-12-24 | update-step take push | pre-push hook may outrun the 60 s git bound in CI-outage mode | issue-93 best-practice verify-01 C1 | needs a hook-or-refuse choice | open |
| 2026-12-24 | update-issue operator verbs | no gate refuses an agent that runs approve, skip or mode; one shared login hides who ran it | #95 design.md Residuals | needs a fleet account (#128) | open |
| 2026-12-24 | update-issue approve/skip | other machines' start lines lag an approve or skip until their next check, take or tag | #95 design.md Residuals | no damage observed; design change | open |
| 2026-12-24 | session-start update line | names an update issue that needs the operator as in progress | #95 design.md Residuals; #90 records | no damage observed | open |
| 2026-12-24 | framework-update mode | settings branch stays on the remote after a failed PR create; a retry pushes another | #95 review/devops/iteration-01.md C4 | no damage observed; cleanup design | open |
| 2026-12-24 | update run clone | clone skips url_refusals; a quote in update.source_url ends the single quotes | #95 review/security iteration-01 C1, iteration-02 C5 | trunk-only value; scope frozen | open |
| 2026-12-24 | update-issue skip | skip closes without GitHub state_reason not_planned | #95 design.md Residuals | needs a new wrapper option | open |
| 2026-12-24 | forge update suites | the ask modules copy the helpers of forge_framework_update.py | #95 review/standards/verify-01.md STD-C3 | each forge module keeps its own; UB-3 froze the old one | open |
| 2026-12-24 | update mode clean-up | no test fails ModeStep's temp-dir cleanup or worktree prune | #95 verify-02.md V2-1, V2-2 | C: D9 names a failure handler only for worktree remove | open |
| 2026-12-24 | github wrapper 5xx | transport retries rate limits only; a 502 on merge-pr failed the PR round trip | CI run 51616354579 forge, forge_subcommands | one observation; retrying a merge PUT is a design choice | open |
| 2026-12-24 | gitlab ephemeral project | API read by path answered 404 just after create; provision waits only for git | CI run 51616354579 forge-gitlab forge_ci_search | one observation; a readiness wait needs a forge to prove | open |
| 2026-12-24 | merge_steward reporting | the module reports through Report.say (print), not logging (coding-standards rule 3) | #100 review/standards/iteration-01.md STD-B2, DL-008 | module-wide; converting it is outside #100 | open |
| 2026-12-24 | forge S4 scope | merge steward forge test added; delivery CI still untested on a forge | #100 design.md D12 | the steward half of the 2026-11-12 row is #100's AC-5 | promoted #100 |
| 2026-12-24 | merge_steward queue list | nothing refuses a listed PR whose fresh read is closed or unlabelled | merge_steward.py queued_prs, eligibility | not observed; list lag after a landing unmeasured | open |
| 2026-12-24 | merge_steward queue list | pointer for the row above: the analysis and when to fix it | #100 DL-012; review/devops/verify-01.md OPS-V1-C1 | scope freeze; fix if the forge job shows it | open |
| 2026-12-24 | merge_steward status | status --json shows a solo train as a one-train batch; only the log, label and comment tell it apart | #100 review/devops/verify-01.md OPS-V1-C2 | UB-10 keeps the shape; outside #100 | open |
| 2026-12-21 | git-push.md, Rung 0, PM dedupe | name ci runs --sha and issue search | STEP_F_GIT_PUSH, RUNG_0_LADDER, PM_DEDUPE rows | closes the 2026-12-19 #85 Residuals row | enforced test/test_wrapper_verb_instructions.py |
