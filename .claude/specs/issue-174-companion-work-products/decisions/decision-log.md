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
