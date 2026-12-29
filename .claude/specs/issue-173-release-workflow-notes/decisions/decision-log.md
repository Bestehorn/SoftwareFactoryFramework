# Decision Log

## DL-001 — 2026-12-29T10:40:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: a workflow, a notes format, the release step and one reader in the update issue.
**Driver:** Issue #173 body `Tier: M`; `proportionality.md` tier M row; the body's "S if the issue keeps reading the tag message" does not apply because the workflow and the release step are new components.
**Alternatives considered:** S — rejected, a new workflow with a forge end-to-end test is more than a bounded local fix.
**Evidence:** issue #173 `## Ask`, `## Work items`; claim comment on #173
**Supersedes:** none
**Artifacts touched:** none

## DL-002 — 2026-12-29T10:40:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The workflow reacts to a pushed tag (and to a dispatch naming an existing tag); it never creates or moves a tag.
**Driver:** Issue #173 open question 2; AC-1 ("WHEN a release tag is pushed or the workflow is dispatched for a tag").
**Alternatives considered:** the workflow creates the tag — rejected: a tag pushed with `GITHUB_TOKEN` starts no other workflow, a tag ruleset's bypass list has no entry for GitHub Actions, and the wrapper's `call` gates `git/create-ref`.
**Evidence:** `docs/reports/framework-self-update-2026-11-29.md` §7 operator table and Appendix A; docs.github.com "GITHUB_TOKEN" ("events triggered by the GITHUB_TOKEN will not create a new workflow run"); `src/payload/scripts/github_api/commands/call.py` `GATED_OPERATIONS`
**Supersedes:** none
**Artifacts touched:** none

## DL-003 — 2026-12-29T10:40:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The notes live in the annotated tag's message in a fixed shape, and the published release carries the same text; the update issue keeps reading the messages over git.
**Driver:** Issue #173 open question 1; UB-1 (credential-free `git ls-remote`); AC-4 for GitLab-hosted projects, which read this repository's tags over git only.
**Alternatives considered:** notes generated from merged pull-request titles and read from the release object — rejected, the update step would need a REST call and a token it does not have today; a committed `notes/<tag>.md` — rejected, it adds a commit per release ahead of the tag and a second copy of the text the tag message already carries.
**Evidence:** `docs/reports/framework-self-update-coordination-2026-12-20.md` §4 ("No token, no API call"); `docs/reports/framework-self-update-2026-11-29.md` §5.3, §5.7; `src/payload/scripts/framework_update_issue.py` `release_notes`
**Supersedes:** none
**Artifacts touched:** none

## DL-004 — 2026-12-29T11:04:09Z — spec-author — phase:REQUIREMENTS

**Decision:** The notes' parts are plain marker lines (`Changes since <P>:`, `Operator action needed:`, `Contract: …`) in a fixed order, each list marker followed by a `- ` item; every other line is free.
**Driver:** Issue AC-3; `git tag`'s default cleanup `strip` removes `#` commentary lines, so headings would not survive a default tag.
**Alternatives considered:** Markdown `#` headings — rejected, stripped by the default cleanup; a fully fixed template — rejected, the operator's summary and prose are the point of the notes.
**Evidence:** git-scm.com/docs/git-tag `--cleanup`; design.md D1
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-005 — 2026-12-29T11:04:09Z — spec-author — phase:REQUIREMENTS

**Decision:** The previous release tag is the greatest listed release tag below the tag by `release_tag_key`; the contract line compares the stripped text of `src/hooks/CONTRACT_VERSION` (absent reads empty) and is `changed since no release tag` when there is no previous tag.
**Driver:** Issue AC-3 ("whether `CONTRACT_VERSION` differs from the previous release"); `.N` tags and a refused tag must order and compare the same way the update check orders them.
**Alternatives considered:** the previous tag by creation date — rejected, a re-tagged `.N` or a late push would reorder it; comparing raw bytes — rejected, a trailing line end would read as a contract change.
**Evidence:** `src/payload/scripts/framework_update_check.py` `release_tag_key`, `NO_RELEASE_TAG`; design.md D2
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-006 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** `previous_release_tag`, `contract_text`, `contract_line` and their constants live in the shipped `framework_update_issue.py`; the release tool imports them.
**Driver:** AC-3.4 and AC-4.2 must compute the same line; the update issue ships, the release tool does not.
**Alternatives considered:** a copy in the release tool — rejected, two definitions can drift; `framework_update_check.py` — rejected, the check never needs them (UB-1).
**Evidence:** `src/payload/scripts/framework_update_issue.py` `trunk_installed_tag` (the `LS_TREE`/`SHOW` reading it reuses); design.md D3
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** The release step is a repository tool `scripts/framework_release.py` (`notes`, `publish`), never listed in `config/toolchain.json`, importing the product scripts from `src/payload/scripts` first on `sys.path`.
**Driver:** Issue work items "release step" and "notes format"; only this repository releases; the installed `scripts/framework_update_issue.py` lacks D3 until a promotion.
**Alternatives considered:** a shipped script in `src/payload/scripts/` — rejected, every project would install a capability only this repository uses; inline workflow shell — rejected, untestable and against the standard-library Python rule.
**Evidence:** `scripts/toolchain_manifest.py` module docstring ("never listed under `files`"); `.claude/hooks/gate_toolchain_paths.py` `_manifest`; `project-specific.md` rule 2
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** `notes` drafts the changes from the first-parent commits since the previous tag, a GitHub merge commit becoming its pull request's title, and computes the changes and contract lines; the operator edits only the summary, the items' wording and the operator block.
**Driver:** Issue AC-3 ("the changes since the previous release tag"); a draft that `publish` accepts unedited removes the hand-typed parts that the check refuses.
**Alternatives considered:** pull-request titles from the forge API — rejected, a token and a REST call for what git already holds; a hand-written message — rejected, the computed lines would be retyped.
**Evidence:** `git log` of `main`: merged pull requests are first-parent merge commits `Merge pull request #N from …` with the title as the body's first line; design.md D5
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** `publish` checks name, listing, fetch, fetched object, notes, ancestry, trunk CI (a `success` push run of `ci.yml` on the trunk for the tagged commit; none listed refuses), existing releases including drafts, then re-reads the tag before the one create call.
**Driver:** AC-1.2 to AC-1.4, AC-2.2, AC-2.3, AC-3.1; the precondition (a tag may move); `ci.yml` concurrency lets a newer push replace a pending trunk run.
**Alternatives considered:** trunk CI as "the latest run of main succeeded" — rejected, it says nothing about the tagged commit; a missing run treated as pass — rejected, AC-1.4 needs a success.
**Evidence:** `.github/workflows/ci.yml` `concurrency`; docs.github.com "List releases" (drafts for push access only), "Create a release" (`target_commitish` "Unused if the Git tag already exists"); design.md D6
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** The forge calls are the product wrapper's existing `call` operations (`actions/list-workflow-runs`, `repos/list-releases`, `repos/create-release`), the body sent with `--raw-field-file`.
**Driver:** `use-git-wrapper-scripts.md` (extend, never bypass); the installed wrapper has no `--raw-field-file`; the forge suite runs the product wrapper.
**Alternatives considered:** a new subcommand — rejected, it ships to every project for this repository's use only; the installed wrapper with `-f body=<text>` — rejected, text off argv (issue #187).
**Evidence:** `src/payload/scripts/github_api/commands/call.py` `OPTION_RAW_FIELD_FILE`, `GATED_OPERATIONS`, `DESTRUCTIVE_OPERATIONS`; `scripts/github_api/commands/call.py` option constants; `test/forge/ephemeral.py` `SubprocessWrapperRunner`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** The job's token is piped on standard input; the tool writes it to an owner-only `credentials/github-pat.txt` it creates exclusively and removes in a `finally`; the tag reaches the step through a step `env:` and `--tag=`.
**Driver:** `no-environment-vars.md`; the wrapper reads only its credential file; GitHub's script-injection guidance for untrusted input.
**Alternatives considered:** a token environment variable for the wrapper — rejected, the wrapper reads none by design; the tag expanded into the script — rejected, script injection.
**Evidence:** `templates/ci/github-merge-steward.yml.template` (`--token-stdin`); docs.github.com "Security hardening for GitHub Actions" (intermediate environment variable); actions/checkout README `persist-credentials`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-012 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** `release.yml` runs on `push: tags: ['v*']` and `workflow_dispatch` with a `tag` input, top-level `contents: write` and `actions: read` only, a per-tag concurrency group that never cancels a running job, and a default-branch checkout with full history.
**Driver:** AC-1.1, AC-2.2; DL-002 (react to an existing tag); a misnamed `v`-tag must fail visibly (AC-1.2).
**Alternatives considered:** a filter matching only well-formed names — rejected, a misnamed tag would start nothing and fail silently; checking out the tag — rejected, the tool would be the tagged commit's, not the trunk's.
**Evidence:** docs.github.com "Workflow syntax" (`permissions` unspecified set to `none`; concurrency pending cancellation), "Events that trigger workflows" (no event for more than three tags at once); `config/toolchain.json` `not_installed` `templates/ci/*`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** The update issue's contract line is always computed from git in the notes' temporary repository (the previous tag added to the one fetch), shown as one paragraph under `## Releases crossed`, never read from the notes.
**Driver:** AC-4.2; UB-2 (a message without the shape still files); UB-3 (one listing, one fetch); UB-4 (the sections before `## Releases crossed` keep their lines).
**Alternatives considered:** read the target's `Contract:` line — rejected, absent or wrong in exactly the releases the step refused or never saw; read it, else compute — rejected, two sources that can disagree.
**Evidence:** `src/payload/scripts/framework_update_issue.py` `crossed_tags`, `release_notes`, `render_body`; `src/payload/test/test_framework_update_issue.py` `assert_question_body`, `assert_ask_body`; `test/forge/forge_framework_update_ask.py` `_assert_question`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2026-12-29T11:04:09Z — spec-author — phase:DESIGN

**Decision:** The end-to-end check provisions its own `sff-test-*` repository, pushes a trivial `ci.yml`, a commit and annotated tags, and calls the release tool's functions in process with a counting adapter around the suite's product-wrapper runner; `release.yml` itself is pinned by a static test.
**Driver:** `always-test-e2e.md`; the session repository must run no workflow; `module_problems` forbids `main`, `subprocess` and repository lifecycle calls in a forge module.
**Alternatives considered:** pushing `release.yml` and the tool into the ephemeral repository — rejected, it would copy product scripts into the test repository for no added interface; using the session repository — rejected, it must never run a workflow.
**Evidence:** `test/test_forge_suite_layout.py` `module_problems`, `own_repository_problems`; `test/forge/forge_merge_steward.py` `steward_queue`, `_load_steward`; `test/forge/ephemeral.py` `provision`, `credential_helper_arguments`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2026-12-29T11:32:35Z — spec-author — phase:DESIGN

**Decision:** The token file is written by `token_file(*, root, token)`, a context manager that creates `root/credentials/github-pat.txt` exclusively, refuses an existing file and leaves it untouched, and removes only the file it created; its tests pass `tmp_path` as `root`.
**Driver:** Design review iteration 01 X1 (B) and O6 (C): the `finally` could remove an operator's token, and the token tests ran against the tool's own root.
**Alternatives considered:** a `finally` around the exclusive create — rejected, it deletes an existing file on the refusal.
**Evidence:** review/security/iteration-01.md#X1; review/devops/iteration-01.md#O6; design.md D8
**Supersedes:** DL-011 (the file's root and lifetime; the stdin pipe and the `env:` tag stand)
**Artifacts touched:** design.md

## DL-016 — 2026-12-29T11:32:35Z — spec-author — phase:DESIGN

**Decision:** `release.yml` filters `push: tags: ['v**']`, so every tag starting with `v`, a `/` included, runs the release step.
**Driver:** Design review iteration 01 P1 (B); AC-1.1.
**Alternatives considered:** `v*` — rejected, a `v` tag holding `/` starts no run and fails silently.
**Evidence:** review/best-practice/iteration-01.md#P1; docs.github.com "Workflow syntax" filter pattern cheat sheet (`*` "does not match the `/` character"; `**` "Matches zero or more of any character")
**Supersedes:** DL-012 (the filter value only; the rest stands)
**Artifacts touched:** design.md

## DL-017 — 2026-12-29T11:32:35Z — spec-author — phase:DESIGN

**Decision:** `docs/releasing.md` runs every command of the release procedure from Git Bash.
**Driver:** Design review iteration 01 O1 (B): a Windows PowerShell 5.1 `>` writes the draft as UTF-16, which `check_notes` refuses.
**Alternatives considered:** the tool writing the draft file itself — rejected, a new option under the scope freeze.
**Evidence:** review/devops/iteration-01.md#O1; learn.microsoft.com "about_Redirection" (5.1: `>` "functionally equivalent to piping to `Out-File`"), "Out-File" 5.1 (`-Encoding` default `unicode`, "UTF-16 with the little-endian byte order")
**Supersedes:** none
**Artifacts touched:** design.md

## DL-018 — 2026-12-29T11:32:35Z — spec-author — phase:DESIGN

**Decision:** `release.yml` keeps `ci.yml`'s pins `actions/checkout@v4` and `actions/setup-python@v5`; moving both workflows to the Node 24 majors is a residual.
**Driver:** Design review iteration 01 P3 (C); UB-5 keeps `ci.yml`'s jobs as today, so its pins cannot move in this change.
**Alternatives considered:** the Node 24 majors in `release.yml` only — rejected, two pin sets for one repository; both workflows moved — rejected, it edits `ci.yml` (UB-5).
**Evidence:** review/best-practice/iteration-01.md#P3; `.github/workflows/ci.yml` `uses:` steps
**Supersedes:** none
**Artifacts touched:** design.md

## DL-019 — 2026-12-29T11:32:35Z — spec-author — phase:DESIGN

**Decision:** Four proposed edits were applied in corrected form: X4's `docs/forge-suite.md` table rows, O4's `rerun <id>` and O2's #171 sentence are left out, and T4's oracle counts only the git commands that name the framework URL.
**Driver:** The scope freeze (no new document edit or command); no file under `docs/` confirms what #171 covers; the update steps also run `fetch` and `ls-remote` against the project's own remote.
**Evidence:** review/security/iteration-01.md#X4; review/devops/iteration-01.md#O2, #O4; review/test-architect/iteration-01.md#T4; `src/payload/scripts/framework_update_issue.py` `read_trunk` (`STEP_FETCH_TRUNK`), `remote_branch_tip`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-020 — 2026-12-29T11:44:47Z — spec-author — phase:DESIGN

**Decision:** `notes` writes the draft's `TEXT_ENCODING` bytes to `sys.stdout.buffer`, so a Git Bash redirect stores UTF-8 with `\n` line ends whatever the interpreter's locale.
**Driver:** Design review iteration 02 P5 (B) and O8 (B): Windows Python before UTF-8 Mode encodes a redirected standard output in the ANSI code page, so a `—` reaches the tag as a cp1252 byte.
**Alternatives considered:** `python -X utf8` in D11 step 4 — rejected, it relies on the operator and keeps the text layer's `\r\n` in a verbatim tag; reconfiguring `sys.stdout` as `github_wrapper._force_utf8_output` does — rejected, the text layer still translates line ends on Windows.
**Evidence:** review/best-practice/iteration-02.md#P5; review/devops/iteration-02.md#O8; docs.python.org `sys.stdout` ("Non-character devices such as disk files and pipes use the system locale encoding (i.e. the ANSI codepage)"); `src/payload/scripts/framework_update_issue.py` `_body_file` (`write_bytes` of `body.encode(encoding=TEXT_ENCODING)`)
**Supersedes:** DL-017 (the draft's encoding: Git Bash alone does not make the draft UTF-8; running the procedure from Git Bash stands)
**Artifacts touched:** design.md

## DL-021 — 2026-12-29T11:44:47Z — spec-author — phase:DESIGN

**Decision:** Three iteration-02 edits were applied in corrected form: P5's test replaces `sys.stdout` with a `cp1252`, `\r\n` text stream over a byte buffer instead of using `capsysbinary`; T11's empty-input case asserts that neither monkeypatched function is called; X5 and P6 become one clause.
**Driver:** pytest's `capsysbinary` captures through a UTF-8, `newline=""` text layer, so a text write would pass the proposed test; with `publish_release` monkeypatched, "before any git call" is not observable; X5 and P6 name one defect.
**Evidence:** `venv/Lib/site-packages/_pytest/capture.py` `CaptureIO` (`encoding="UTF-8", newline=""`), `SysCaptureBinary.snap`; review/test-architect/iteration-02.md#T11; review/security/iteration-02.md#X5; review/best-practice/iteration-02.md#P6
**Supersedes:** none
**Artifacts touched:** design.md

## DL-022 — 2026-12-29T11:51:29Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Approve the design at iteration 03 (A=0 B=0 across every lane) and move to TASKS; T12 (C) is applied in the same author pass.
**Driver:** review/review-latest.md Iteration 03; best-practice, devops and test-architect iteration-03 READY, standards and security READY at iteration 02.
**Evidence:** review/best-practice/iteration-03.md, review/devops/iteration-03.md, review/test-architect/iteration-03.md#T12
**Artifacts touched:** review/review-latest.md

## DL-023 — 2026-12-29T12:00:35Z — spec-author — phase:TASKS

**Decision:** The Testing Strategy's `main notes` test monkeypatches `draft_notes` to answer a draft whose change item holds `—` and compares the buffer with that draft's UTF-8 bytes; T12 applied as proposed.
**Driver:** review/test-architect/iteration-03.md#T12 (C): D4 fixes `main`'s `root` to the tool's own checkout, where the test can create no commit whose subject holds `—`.
**Alternatives considered:** none
**Evidence:** design.md D4 (`root` is `Path(__file__).resolve().parents[1]`), § Testing Strategy `test/test_framework_release.py` "The draft"; review/test-architect/iteration-03.md#T12
**Supersedes:** none
**Artifacts touched:** design.md

## DL-024 — 2026-12-29T12:18:19Z — issue-work-orchestrator — phase:TASKS

**Decision:** Approve tasks.md at tasks iteration 02 (A=0 B=0 in both lanes) and start wave 1.
**Driver:** review/tasks/standards-iteration-02.md and review/tasks/test-architect-iteration-02.md READY.
**Evidence:** review/tasks/test-architect-iteration-02.md#TK1, review/tasks/standards-iteration-02.md#B1
**Artifacts touched:** decisions/decision-log.md

## DL-025 — 2026-12-29T13:50:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** T6 reads `actions/list-workflow-runs` through `call` as the flat JSON array of runs the product wrapper prints for a paged operation, not as an object with a `workflow_runs` member as § D6/§ D7 word it.
**Driver:** T4 implementer's report; the wrapper's real output shape.
**Alternatives considered:** read `workflow_runs` — every real call would then find no run and refuse.
**Evidence:** src/payload/scripts/github_api/commands/call.py `cmd_call` (`print_json(value=items)`); src/payload/scripts/github_api/families/actions.py `item_key="workflow_runs"`
**Artifacts touched:** none (T6's brief)

## DL-026 — 2026-12-29T14:30:00Z — issue-work-orchestrator — phase:IMPLEMENT

**Decision:** Accept T6 loading `framework_update_check` and `framework_update_issue` with `importlib.import_module` after putting `src/payload/scripts` first on `sys.path`, typed through local Protocols, instead of plain `import` statements.
**Driver:** T6 implementer's report: with plain imports `mypy scripts/framework_release.py` resolves the installed `scripts/` copy, which lacks § D3's names (five `attr-defined` errors); run-time behaviour is the same either way.
**Alternatives considered:** plain imports with `# type: ignore` — hides real type errors.
**Evidence:** scripts/framework_release.py (module imports); test/test_framework_release.py `test_the_tool_imports_the_product_update_scripts`
**Artifacts touched:** none

## DL-027 — 2026-12-29T16:00:36Z — issue-work-orchestrator — phase:VERIFY

**Decision:** The forge release module's fixture re-reads `repos/list-releases`, bounded, until it lists the first publish's release; no assertion changes.
**Driver:** CI run 52553548777: 3 failures in `forge_framework_release.py` (0 releases listed after the create call answered its URL; the release listed about two seconds later).
**Alternatives considered:** a re-read in each test (three copies of one wait); retrying the create in the tool (the create had succeeded).
**Evidence:** test/forge/forge_framework_release.py `_set_up`, `LISTING_DEADLINE_SECONDS`; CI run 52553548777 job `forge`
**Supersedes:** none
**Artifacts touched:** test/forge/forge_framework_release.py

## DL-028 — 2026-12-29T16:26:53Z — issue-work-orchestrator — phase:VERIFY

**Decision:** Accept verify-01's F1 to F4 as test gaps and rework with test rows only (stale previous tag, stale trunk, the script's exit status as a subprocess, a tag origin does not list); the tool is unchanged.
**Driver:** verifier-report.md F1 to F4: four mutants survived (`39 passed`, `47 passed`), no code defect found.
**Alternatives considered:** changing the tool (no mutant showed wrong behaviour of the unmutated code).
**Evidence:** evidence/verifier-report.md#Findings
**Supersedes:** none
**Artifacts touched:** test/test_framework_release.py
