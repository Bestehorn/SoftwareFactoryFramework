# R2 — the Kiro work texts against their Claude no-commit twin (research burst, 2027-01-01)

Read at origin/main f8cf4bf. No file under `clients/kiro/` and no section of `prompts/setup-kiro.txt` names the
no-commit work mode. Kiro has no `work-issue` prompt (`clients/kiro/prompts/` holds auto-work, close-session,
compile-memory, continue-work, framework-update), so the Kiro orchestrator must carry what the Claude orchestrator
hands to `/work-issue`'s No-commit install block.

## Already in force for Kiro (no change)

- The gates (`src/hooks/kiro_hooks.py` runs the Claude Code gates with the Kiro host) key on
  `hooklib.no_commit_install`: the claim-gate allow, the filing-gate refusal, the issue-loop release.
- The wrappers' no-commit refusals (#172 AC-1.1) key on the same record.
- `.kiro/docs/delivery.md` is `clients/common/docs/delivery.md` (setup-kiro PART 8A); § 1 already names the end state
  `pull request open — target CI green`.

## Sites that need a change (Kiro today → Claude twin)

1. Orchestrator `clients/kiro/agents/issue-work-orchestrator.md`:
   - Discovery D3 reads no install mode (Claude D3: "Record the INSTALL MODE, read once with
     `python scripts/install_mode.py get`; where it prints `no-commit`, 'The no-commit install' below replaces…").
   - No `# The no-commit install` section (Claude has one between `# Discovery` and `# The Outer Loop`).
   - SELECT steps 1, 3, 4: tracker claim; step 3 reclaims a stale owner's lock; the framework-update `take` runs
     (Claude: local lock only; skip an issue whose lock exists whatever its owner's state; no framework-update issue).
   - PREPARE: no carry step (Claude step 2: `install_mode.py worktree-install --path …`, #178).
   - FIX: SPEC PUSH `git -C <worktree> add .kiro/specs/<slug>` (fails in a no-commit worktree: `/.kiro` is excluded
     and git add skips ignored files, git-scm.com/docs/git-add); FIX step 1 and "keep issue X current" write the
     tracker (Claude: "An unbound FIX runs no SPEC PUSH, and its ledger rows and lessons stay uncommitted in the main
     checkout's hidden files"; questions to `qa_log.md`).
   - DOCUMENT posts a note and commits spec + ledger (Claude: no note, no tick; code and tests only).
   - PR steps 2–6: step 5 approves and merges (Claude: step 3 after the `get --disclosure` check; step 5 not run,
     neither delivery setting read; step 6 waits for the head's CI and ends at the end state; GitLab uses
     `mr checks <iid>` and the newest pipeline of each `ref`).
   - QUEUE, HAND_OFF, MERGE_CLEANUP, RESOLVE run (Claude: not run; the close-out keeps worktree, branch, remote
     branch and lock; pushes nothing).
   - SESSION verdict lacks `pull request open — target CI green`; Escalation posts to the issue (Claude:
     `qa_log.md`).
2. `.json` descriptor: description "documents the fix on the issue… queues it with the merge steward";
   `write.allowedPaths` includes `\\.gitignore` — both contradict AC-3/AC-4.
3. `clients/kiro/prompts/auto-work.md`: non-negotiables 3 (tracker claim) and 5 (teardown after merge), "Keep issue N
   itself updated live", escalation item 2; Kiro `/goal` is iteration-bounded, so no completion condition exists.
4. `clients/kiro/prompts/continue-work.md`: Step 2 (`framework_update_issue.py file`), the resume step (re-claim,
   re-enqueue), the definition of done (Claude: "the end state `pull request open — target CI green` instead").
5. `clients/kiro/prompts/close-session.md`: no no-commit block after "Scope"; Step 4 "committed (or `.gitignore`d)";
   Step 6 removes worktree and releases the claim; the Issues grammar has no end-state value (Claude:
   `worked → pull request open, target CI green`).
6. `prompts/setup-kiro.txt`: § 8.29 (ADD to `.gitignore`; worktrees EPHEMERAL), § 8.30 (tracker writes), § 8.32
   (filing; #172 design § Residuals routes § 8.29, § 8.30, § 8.32 to #196), the `@auto-work` paragraph ("claim on pick
   via the fail-closed `issue start <N>`"), the 9.4a hook ("PR, CI, merge, close, repeat") and 9.4c texts.

## How Claude keys the mode and pins it

- `python scripts/install_mode.py get` printing `no-commit`; each block opens "in a committed install none of it
  applies". `get --claims` (`none` or a place), `get --disclosure` (`not-required`, `required`, `unasked`),
  `companion show` (exit 0 bound, 10 unbound).
- Spec, ledger, lessons out of the branch: no spec commit or push, commits carry code and tests only, rows and lessons
  uncommitted in the main checkout's hidden files, the PR body names no hidden path; the pre-push leak guard (#176) is
  the backstop.
- `test/test_no_commit_work_texts.py`: phrase constants (`END_STATE`, `LOCAL_LOCK_ONLY`, `NO_FILE_COMMAND`,
  `EXCLUDE_COMMAND`), `Cut(start, end)` chains, `Row(section, phrases, together)`, plain-text matching, one
  parametrized test per criterion. `test/test_kiro_no_commit_texts.py` loads `test_install_mode_texts.py`'s helpers by
  path, whole-text pins, a UB-1 guard `test_the_committed_install_keeps_its_wording`.

## N7's end state

#172 AC-5.1/5.2: the session lists the head's CI runs, waits for each, lists again; every run green → the end-state
row. `delivery.md` § 1: "waits for every CI run of its head, and ends at `pull request open — target CI green`".

## Shared versus separate

Shared: `clients/common/docs/*.md`, `clients/common/phases/*.md` (copied by `sed` into `.kiro/`). Separate: the Kiro
orchestrator `.md`/`.json`, `clients/kiro/prompts/*.md`, the steering § 8.29/8.30/8.32 inlined in `setup-kiro.txt`.
Tests reading Kiro texts today: `test_remote_sync_texts.py` (Kiro SPEC PUSH phrases, PR steps 1/3/6, non-negotiable 4,
9.4a), `test_selection_dependencies.py` (`SELECT_KIRO`), `test_framework_update_issue_texts.py`,
`test_framework_follow_texts.py` (§ 8.29's sanctioned move), `test_worktree_install_texts.py`
`test_no_kiro_file_names_the_step` (#178 UB-5: no Kiro file names `worktree-install`), `test_kiro_no_commit_texts.py`
TXT-9 (one sentence naming "the Kiro work session (#196)" as not yet available; `SKIP_ISSUES = {195, 196}`).

## Companion and team claims

The Kiro companion is #193 (out of scope: #194 and #174 say so). #191's Residuals route "The Kiro work texts: #196",
but Kiro setup Rule 8 asks no claims question and never names `--claims`, so no Kiro install records a claims place.

## Facts no source settles (for the orchestrator to decide, with precedent)

1. How a Kiro no-commit worktree gets `scripts/` — `worktree-install` carries `.claude/hooks`, `scripts`,
   `.claude/rules` (`install_mode.carried_roots`), and #178 UB-5 pins Kiro out of it (R1 answers).
2. Whether #196 adopts #191's team claim (Kiro setup records no claims place).
3. Whether #196 un-skips Rule 8's `skipped: #196` rows and rewrites TXT-9's sentence.
4. GitLab CI listing: `ci runs --sha` or `mr checks`.
5. The Kiro `/goal` takes no completion condition.
