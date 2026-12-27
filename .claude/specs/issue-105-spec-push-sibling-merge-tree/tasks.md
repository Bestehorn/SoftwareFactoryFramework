# Tasks — issue #105: push the reviewed spec at approval, read sibling specs, test-merge siblings at Remote Sync

Tier: M. Inputs: `requirements.md` (AC-1.1 to AC-5.4, UB-1 to UB-10), `design.md` (D0 to D6, Files, Testing Strategy,
Correctness Properties, Acceptance Criteria Mapping). An IMPL or DOC task writes the texts D5 gives its files; the
wording is the implementer's, the pinned phrases, cuts and orders are D6's.

Conventions for every wave:

- **Product paths only.** No task edits `scripts/`, `.claude/` outside this spec directory, `.kiro/`, `.github/`,
  `CLAUDE.md`, `config/toolchain.json`, `src/hooks/gate_tdd.py`, `templates/githooks/pre-push`,
  `src/payload/scripts/ci_outage_mode.py` (UB-3), `clients/claude/docs/run-identity.md` (UB-9) or any path design
  § Files does not name. Inside a file, only the sections D5 names change (UB-8); a passage D5 keeps word for word is
  not touched.
- **Prose, not structure.** A new passage — other than the Step 4 bullet and the two FIX paragraphs D5 adds — is prose
  inside its existing bullet, numbered item or paragraph, never a nested bullet or a line starting `**` (D5), so every
  D6 cut keeps its end.
- **Red on an assertion.** The module reads the texts and cuts the sections inside the test bodies; its parametrize
  ids come from constants, never from a file read, so collection succeeds against today's texts. A section whose start
  today's text lacks fails `Cut.apply`'s exactly-once assertion, a missing or misplaced phrase fails its row's
  assertion, an old phrase still present fails its absence assertion. No red row fails on collection, import or a
  fixture.
- **No skip, no xfail, no Hypothesis.** No criterion quantifies over an input domain: example tests only.
- **Captures** through `python scripts/run_tests.py <paths>`, saved as `evidence/red/wave-1.txt` and
  `evidence/green/wave-1.txt`. One commit for the wave.
- **Neighbours.** The green capture adds every test under `test/` that names an edited file, and the gate test of
  UB-3: `test/test_framework_follow_texts.py test/test_framework_update_check_texts.py
  test/test_framework_update_issue_texts.py test/test_framework_update_command_texts.py
  test/test_framework_settings_texts.py test/test_wrapper_verb_instructions.py test/test_selection_dependencies.py
  test/test_session_title.py test/test_no_ai_attribution_rule.py test/test_github_api_comment_marker_properties.py
  test/test_agent_rule_references.py test/test_layout.py test/test_post_activity_prompts.py
  test/test_release_install_instructions.py test/test_setup_prompts_hook_interpreter.py
  test/test_setup_prompts_gitignore.py test/test_setup_prompts_github_wrapper.py test/test_setup_prompts_gitlab_wrapper.py test/test_toolchain_manifest.py
  src/hooks/tests/test_tdd_gate.py`.

## Wave 1 — the texts and their test

Red: `python scripts/run_tests.py test/test_remote_sync_texts.py`: every row of a new phrase, a new section, an order
or an old phrase fails on an assertion; the kept-phrase rows, `test_no_gate_reads_sibling_merge` and the UB-1 rows of
the sections today's texts hold pass. Green: the same path and the neighbours.

- [ ] T-1.1 TEST (design D6): `test/test_remote_sync_texts.py` as D6 states it — the layout of
  `test/test_framework_follow_texts.py` (`ROOT`, path constants, `_read`, `_folded`, `_plain`, `_phrase_re`, `_holds`,
  the frozen `Cut` and `Section` with `found()`), the ends, one constant per phrase, the groups P-PUSH to P-DELIV, the
  Sections rows, and the eleven tests of the Tests table, each parametrized over its rows with ids `<path> <label>` and
  every failure naming the section and the missing, kept or misplaced phrase; the Old phrases, Orders and Kept phrases
  lists as the rows of their tests, the order walk searching each phrase from the end of the previous match (as
  `test/test_framework_update_check_texts.py` `_order_gaps` does); `test_no_gate_reads_sibling_merge`, one test that
  globs `src/hooks/*.py` in its body, asserts the list is not empty, then asserts that no file holds `SIBLING_MERGE`.
  Named parameters; no shared helper module.
  Files: `test/test_remote_sync_texts.py`. Depends: none. Validates: AC-1.1 to AC-1.6, AC-2.1 to AC-2.5, AC-3.1 to
  AC-3.8, AC-4.1 to AC-4.3, AC-5.1 to AC-5.3, AC-5.4 (the `verify` job's `tests` leg on the PR head), UB-1, UB-2,
  UB-4 to UB-7, UB-9; UB-3, UB-8 and UB-10 through the neighbours of the green capture and the verifier's
  `git diff --name-only`. Run: the wave's red command.
  Done when: the red capture holds the failures the Red line names, each an assertion, and the rows it names as
  passing pass.
- [ ] T-1.2 IMPL (design D1, D2, D3 steps 2 and 3b, D4, D5.1): Step 4's `- **Sibling specs before the first
  review.**` bullet after the Tier S bullet (D2 with its step 5's entry and `spec-author` brief), and "→ the
  sibling specs →" in the Tier M/L and Tier S chains; Step 5's title, D1's spec push in place of the "**Do NOT push
  it on its own.**" bullet, the confirm bullet with the `git -C <worktree> log 'origin/<branch>..HEAD'` evidence
  and D1's note, without "and append a `DL-NNN` entry"; Step 6's `- Run **Remote Sync**` bullet with D3 step 2's
  integration, the test-merge and its `SIBLING_MERGE:` line; Step 7's `- Remote Sync the worktree once more` bullet
  with the same integration and test-merge, then D4's reaction before the push. Step 7's "**Push ONCE.**" bullet and
  its CI wait stay word for word.
  Files: `clients/claude/commands/work-issue.md`. Depends: T-1.1. Validates: AC-1.1 to AC-1.6, AC-2.1 to AC-2.5,
  AC-3.1 to AC-3.3, AC-3.5, AC-3.6, UB-1, UB-2, UB-6. Run: the wave's green command.
  Done when: every D6 row cut from this file passes, the Step 4, Step 5 and Step 7 sync orders included.
- [ ] T-1.3 IMPL (design D1 to D4, D5.2): "# Merging" ("in the PR step's integration"); "Subcommands you rely on"
  gaining `list-prs --head <branch>` (`mr list --source-branch <branch>`); discipline B's opening paragraph (integrate
  into YOUR OWN issue branch, rebased before its first push and merged into after; every sync test-merges against the
  sibling branches), its six call points word for word; the Remote Sync block as D3 states it — steps 1, 1b and 1c
  untouched, the new steps in the `3b.`/`3c.` form, no fenced block of their own, `framework_update_check.py` named
  once; FIX notes ("approved and pushed"), the PERIODIC REMOTE SYNC clause, the new "SIBLING SPECS while the spec is
  written" (D2) and "SPEC PUSH at spec approval" (D1) paragraphs after it, FIX steps 2 and 3 in D5.2's order; PR
  step 1 ("point 5", D3 step 2's integration, the test-merge, D4's reaction). PR steps 3 and 6 stay word for word.
  Files: `clients/claude/agents/issue-work-orchestrator.md`. Depends: T-1.1. Validates: AC-1.1 to AC-1.6, AC-2.1 to
  AC-2.5, AC-3.1 to AC-3.8, UB-1, UB-2, UB-5 to UB-7. Run: the wave's green command.
  Done when: every D6 row cut from this file passes, and `test/test_framework_follow_texts.py`,
  `test/test_framework_update_check_texts.py` and `test/test_framework_update_issue_texts.py` stay green (UB-5; the
  block keeps `framework_update_check.py` and `framework_update_issue.py file` once each), and
  `test/test_wrapper_verb_instructions.py` stays green.
- [ ] T-1.4 IMPL (design D1 to D4, D5.2): the D5.2 locations T-1.3 lists, written from D5.2 in the Kiro twin — the
  Subcommands addition in the twin's slash form, `list-prs --head <branch>` / `mr list --source-branch <branch>`;
  `.kiro/` paths where its text already reads them; its `write` tool where D2 step 5 and D3 step 3b.e name the file
  tool, never a shell command.
  Files: `clients/kiro/agents/issue-work-orchestrator.md`. Depends: T-1.1. Validates: AC-1.1 to AC-1.6, AC-2.1 to
  AC-2.5, AC-3.1 to AC-3.8, UB-1, UB-2, UB-5 to UB-7. Run: the wave's green command.
  Done when: as T-1.3, for this file.
- [ ] T-1.5 IMPL (design D5.3): both auto-work texts — non-negotiable 4 (integrate, never a force push, the
  `git merge-tree --write-tree` test-merge recorded in the run state, the six call points kept) and the
  `- Commit the reviewed spec artifacts` bullet (the sibling specs before the first review, the spec push after
  approval); the Claude `- **Commit often, push once` bullet's spec-push exception; `/issues-work` "## The lifecycle
  to run" PR entry as D5.3 words it.
  Files: `clients/claude/commands/auto-work.md`, `clients/kiro/prompts/auto-work.md`,
  `clients/claude/commands/issues-work.md`. Depends: T-1.1. Validates: AC-1.2 to AC-1.4, AC-1.6, AC-2.1 to AC-2.5,
  AC-3.1, AC-4.1. Run: the wave's green command.
  Done when: the NN4, spec bullet, push-once and lifecycle rows pass.
- [ ] T-1.6 DOC (design D5.6): the README's "## Mandatory merge agent (`code-merge-reviewer`)" reads "(in Remote Sync
  and the PR step's integration)"; the design doc's lifecycle `PR` line and its "**Remote Sync.**" bullet as D5.6
  words them.
  Files: `clients/claude/README.md`, `docs/design/agents/issue-work-orchestrator.md`. Depends: T-1.1. Validates:
  AC-1.6 (the README's old-phrase row; the design doc has no D6 row). Run: the wave's green command.
  Done when: the README row passes and the neighbours stay green; the verifier's `git diff` shows the design doc's
  lifecycle `PR` line and "**Remote Sync.**" bullet as D5.6 words them.
- [ ] T-1.7 IMPL (design D5.4): `ci-owns-the-test-suite.md` "## Commit often; push once" gains the spec-push bullet
  after "**The push is the batching boundary.**", and "## Self-check" reads "Before the batch push, confirm"; "## One
  CI run per fix batch" stays; `delivery.md` §2 gains D5.4's spec-push bullet with the GitLab and GitHub trigger
  sentences.
  Files: `clients/claude/rules/ci-owns-the-test-suite.md`, `clients/common/docs/delivery.md`. Depends: T-1.1.
  Validates: AC-4.1, AC-4.3, UB-2. Run: the wave's green command.
  Done when: the ci-owns and delivery §2 rows pass, `test/test_framework_settings_texts.py` (its §2 cut) and
  `test/test_wrapper_verb_instructions.py` stay green, and the diff shows "## Self-check" reading "Before the batch
  push, confirm".
- [ ] T-1.8 IMPL (design D5.4, D5.5): `prompts/setup-claude.txt` — the Part 6.1 push-once clause (its "`git-push`
  pushes when the batch is COMPLETE" kept), the Part 8.2 kernel bullet, Part 13.1b item 4, Part 13.1c item 4, and
  Part 13.3's lifecycle paragraph and "Standing disciplines" paragraph. Parts 8.1, 12.1 and the appendix stay (D5.7).
  Files: `prompts/setup-claude.txt`. Depends: T-1.1. Validates: AC-1.2 to AC-1.6, AC-2.1 to AC-2.5, AC-3.1, AC-4.1,
  AC-4.2, UB-2. Run: the wave's green command.
  Done when: every D6 row cut from this file passes and the setup-prompt neighbours stay green.
- [ ] T-1.9 IMPL (design D5.4, D5.5): `prompts/setup-kiro.txt` — the 8.25 "## Core rule" sentence, the 8.34 bullet
  and Self-check wording inside its fenced steering body, the 8A.5 non-negotiable (4) clause, the 9.4a hook prompt
  clause. 8A.2, 9.4 and 9.5 to 9.7 stay (D5.5, D5.7).
  Files: `prompts/setup-kiro.txt`. Depends: T-1.1. Validates: AC-3.1, AC-4.1, AC-4.2, UB-2, UB-4.
  Run: the wave's green command.
  Done when: every D6 row cut from this file passes, the 9.4 Step B, Step E and 9.7 kept rows among them; the diff
  shows the 8.34 Self-check reading "Before the batch push, confirm".

## Final

E2E: not applicable in this change — it alters instruction texts only; design § Testing Strategy names the real-client
pilot of X3 (#119) that exercises them.

## Coverage

| Id | TEST | IMPL or DOC |
|---|---|---|
| AC-1.1 | T-1.1 | T-1.2, T-1.3, T-1.4 |
| AC-1.2 to AC-1.4 | T-1.1 | T-1.2, T-1.3, T-1.4, T-1.5, T-1.8 |
| AC-1.5 | T-1.1 | T-1.2, T-1.3, T-1.4, T-1.8 |
| AC-1.6 | T-1.1 | T-1.2 to T-1.6, T-1.8 |
| AC-2.1 to AC-2.5 | T-1.1 | T-1.2, T-1.3, T-1.4, T-1.5, T-1.8 |
| AC-3.1 | T-1.1 | T-1.2 to T-1.5, T-1.8, T-1.9 |
| AC-3.2, AC-3.3 | T-1.1 | T-1.2, T-1.3, T-1.4 |
| AC-3.4, AC-3.7, AC-3.8 | T-1.1 | T-1.3, T-1.4 |
| AC-3.5, AC-3.6 | T-1.1 | T-1.2, T-1.3, T-1.4 |
| AC-4.1 | T-1.1 | T-1.5, T-1.7, T-1.8, T-1.9 |
| AC-4.2 | T-1.1 | T-1.8, T-1.9 |
| AC-4.3 | T-1.1 | T-1.7 |
| AC-5.1 to AC-5.3 | T-1.1 | none: the module itself |
| AC-5.4 | T-1.1 (CI `verify` / `tests`) | none: `.github/workflows/ci.yml` unchanged |
| UB-1 | T-1.1 | T-1.2, T-1.3, T-1.4 |
| UB-2 | T-1.1 | T-1.2, T-1.3, T-1.4, T-1.7, T-1.8, T-1.9 (kept word for word) |
| UB-3 | T-1.1 (neighbour `src/hooks/tests/test_tdd_gate.py`; verifier diff) | none: no task edits those files |
| UB-4 | T-1.1 | T-1.9 (kept) |
| UB-5 | T-1.1; the follow and update-check text tests | T-1.3, T-1.4 |
| UB-6 | T-1.1 | T-1.2, T-1.3, T-1.4 |
| UB-7 | T-1.1 | T-1.3, T-1.4 |
| UB-8 | T-1.1 (verifier diff; the neighbours) | every IMPL and DOC task: D5's sections only |
| UB-9 | T-1.1 | none: no task edits a hook or `run-identity.md` |
| UB-10 | T-1.1 (the neighbours, green capture and CI) | every IMPL and DOC task |
