# Research code map — issue #172

Source: a spec-researcher burst on the product files of the worktree at 859c318.

## 1. Tracker writes and pull-request steps in the work texts

**`clients/claude/commands/work-issue.md`**
- **Step 0:** the session title says an issue "joins when its claim succeeds (Step 2)".
- **Step 1:** reads only. A `framework-update` issue is taken with `framework_update_issue.py take`, which claims it
  and pushes the update branch.
- **Step 2:** claims with `start-issue <X> --run-id <run id>`. A takeover uses `release-issue --claim-host`, `call
  issues/delete-label` or `start-issue --force`. It also sets the parent/epic link.
- **Step 3:** runs `install_mode.py companion show`; exit 10 keeps the worktree spec directory. It also mentions the
  `claim-before-worktree` gate.
- **Step 4:** the open questions are posted "on the issue".
- **Step 5:** `git -C <worktree> add .claude/specs/<slug>`, a commit, then "The spec push" (`git -C <worktree> push -u
  origin '<branch>'`). The spec-approved note is posted "on issue X".
- **Step 6:**
  - the sibling-conflict note goes through `comment-issue`;
  - discovered defects are filed via `issue-intake-agent`;
  - ledger rows go through `memory_compile.py ledger add`, "committed IN THIS PR";
  - DOCUMENT: the writeup via `comment-issue`, the done checklist items ticked, then one commit.
- **Step 7:** the batch push, then "Open the PR via `create-pr`" (GitLab `mr create` plus `call
  ai-coding#update-a-merge-request`).
- **Step 8:**
  - steward: `enqueue-pr`, the queued note, and a re-claim with `start-issue` after a return;
  - direct + watcher: `approve-pr`, `merge-pr`, `merge_steward.py record-landing`, `check-handoff`, the hand-off note;
  - direct + session: merge, final comment, close via `update-issue`, then `release-issue`;
  - close-out: `delete-remote-branch` / `delete-branch`.
- **"Escalation and the ambiguous-issue path":** `comment-issue`, then `release-issue`.

**`clients/claude/agents/issue-work-orchestrator.md`**
- "Wrapper-only remote operations" lists every verb.
- "Two standing disciplines":
  - Remote Sync 1c runs `framework_update_issue.py file`, which creates an issue;
  - 3b.b lists sibling branches by the in-progress label (`list-issues --labels`);
  - 3b.e posts the conflict note;
  - discipline C files through issue intake.
- **SELECT:** the update issue is taken with `take`; step 4 claims.
- **UPDATE:** items 5–8 cover the pull request, the merge, `release-issue`, a pull-request close, and
  `framework_update_issue.py fail`.
- **CLASSIFY:** questions are posted on the issue.
- **FIX:**
  - the notes at phase transitions;
  - "SPEC PUSH at spec approval" (add, commit, push, then the note);
  - "COMPANION SPEC COMMIT";
  - step 1's ambiguous issue: `comment-issue` and `issue release`.
- **DOCUMENT:** a note, checklist ticks, a commit of "spec + code + tests + evidence + the ledger rows".
- **PR:**
  - step 2: "every changed, non-gitignored file is staged";
  - step 3: push;
  - step 4: `create-pr`;
  - step 5: `approve-pr`, `merge-pr`.
- **QUEUE:** `enqueue-pr`, the note, and the re-claim.
- **HAND_OFF:** `record-landing`, the note, the remote-branch delete.
- **RESOLVE:** comment, close, release.
- **Escalation:** "Post it to the issue".

**`clients/claude/commands/auto-work.md`**
- Non-negotiable 3: claim with `start-issue`.
- "Research, and the spec process": commit and push the spec.
- Compaction section: "Keep issue N itself updated live".
- "When you may stop" item 2: comment, then `release-issue`.
- The `/goal` text says "merged and closed or landed and handed off".

**`clients/claude/commands/continue-work.md`**
- Step 2: `framework_update_issue.py file`.
- Step 5: "re-claim, fix, re-enqueue".
- Done means "merged and closed, or … LANDED".

**`clients/claude/commands/close-session.md`**
- Step 2: `checklist <N> --tick`, `reopen-issue`, `start-issue`, a comment.
- Step 3: `framework_update_issue.py file`.
- Step 6: `release-issue`.
- Step 7: final comment and close.

**`clients/claude/commands/issues-work.md`** says it "pushes, merges and closes"; it defers to the orchestrator.

## 2. The claim gate (`src/hooks/gate_claim.py` `run`)

- It acts only on a Bash command matching `WORKTREE_ADD_RE` (`git\s.*worktree\s+add`).
- The issue number is the first `ISSUE_RE` (`issue-(\d+)`) match.
- It runs `[interpreter, wrapper, "issue", "claim-check", issue]` with `cwd=ctx.project_dir`; the wrapper and the
  interpreter come from `ctx.framework_root`.
- It blocks only on exit 3 (`UNCLAIMED_CODE`): `github_api/commands/claim.py` `cmd_claim_check` returns 3 for "open and
  unclaimed". Any other exit allows (`_no_verdict`).
- It does not read the install mode, so in the no-commit mode today an unclaimed issue's worktree is blocked.
- Tests:
  - `src/hooks/tests/test_delivery_gates.py`: `test_the_claim_gate_runs_the_wrapper_under_the_root_in_the_target`,
    `test_without_a_wrapper_under_the_root_the_claim_gate_allows_silently`;
  - `test/e2e_installer/e2e_framework_root.py` step 3;
  - `src/hooks/tests/test_dispatcher.py` (registration).
- No test covers exit 3 directly in `src/hooks/tests/`.

## 3. The filing gate (`src/hooks/gate_filing.py` `run`)

- It blocks a create call missing the `Origin:`, `Subject:`, `Filing-rationale:` or (spawned) `Spawned-from:` lines.
- `_create_arguments` finds `gh`/`glab issue create`, or a wrapper word followed by `create-issue` or `issue create`,
  nested commands included. It reads neither the install mode nor the settings.
- The wrapper's `call` verb is a declared residual of its docstring.
- No gate recognises `comment-issue`, `start-issue`, `checklist`, `update-issue` or `create-pr`.
  `src/hooks/gate_merge_steward.py` refuses `merge-pr` / `mr merge` and trunk pushes, only under `delivery.merge =
  steward`.
- `framework_update_issue.py file` creates issues through the wrapper as a child process, which no Bash gate sees.

## 4. Clean-tree checks and `.gitignore` wording

- **`src/hooks/gate_reinject.py` `run`** runs `lib._git(["status", "--porcelain"], ctx.project_dir)`. A non-empty
  result prints "Note: the working tree has {count} uncommitted change(s) … per keep-git-clean.md". No `--ignored`.
  Test: `src/hooks/tests/test_reinject.py` (`DIRTY_NOTE`).
- **`clients/claude/rules/keep-git-clean.md`:**
  - the intro requires an empty `git status --porcelain`;
  - "What to commit…": "If a never-commit file is not yet ignored, ADD a `.gitignore` entry rather than leaving it
    untracked"; `.gitignore`/`.gitattributes` updates are listed under COMMIT.
- **`clients/claude/commands/close-session.md` Step 4:** `git status --porcelain`, then `--untracked-files=all`;
  "anything that BELONGS gets committed (or `.gitignore`d)".
- **Other empty-status checks:** work-issue Steps 5 and 8, orchestrator D4.
- **Git honours the exclude file:**
  - git-scm.com/docs/gitignore: "Patterns read from `$GIT_COMMON_DIR/info/exclude`";
  - git-scm.com/docs/git-status: ignored files are not listed unless `--ignored`.
- **Where this is asserted:** `test/e2e_installer/e2e_install_mode.py` (AC-2.1) and `e2e_no_commit_git_hooks.py`
  (step 8). Readers of the exclude file: `install_mode.hidden_paths` and the #176 pre-push guard.
- **Consequence:**
  - git-scm.com/docs/git-add: "If you specify the exact filename of an ignored file, `git add` will fail";
  - Rule 8 excludes `/.claude` whole;
  - so `git add .claude/specs/<slug>` (Step 5) fails in the no-commit mode, and a forced add is refused at push by
    #176.

## 5. Delivery end state and the SESSION verdict

- **`clients/common/docs/delivery.md`:** "1. The modes" is a four-row table over `merge` × `verification`, and every
  row merges or enqueues. "7. How a session ends": "`CAN CLOSE` iff every row is `closed`, `landed — deploy check
  pending` or `filed`".
- **Orchestrator "The SESSION verdict":** the "Now" list is `closed` · `landed — deploy check pending` · `returned:`
  · `blocked:` · `filed` · `not started:`; "PR" allows `#<n> open`.
- **Other text sites:**
  - work-issue Step 8: "X as its `closed` or `landed — deploy check pending` row";
  - close-session "Output" grammar (`worked → closed | worked → landed, deploy check pending | worked → left open |
    filed`).
- **Code:**
  - `src/hooks/hooklib.py`: `_can_close_problems` uses `now.startswith(("closed", "landed", "filed"))`;
    `SESSION_TEMPLATE`;
  - `src/hooks/gate_session_verdict.py` `_message`: "Now is one of: …";
  - `src/hooks/gate_issue_loop.py` `run`: `RELEASE_TERMINAL`, `COMPLETION_VALUES`, `_delivered_by_queue`,
    `checked_release` (calls `check-handoff`);
  - `hooklib.release_kind`, `TERMINAL_PHASES`, `HANDOFF_PHASES`: where a new Phase value would sit.
- **Tests:**
  - `src/hooks/tests/test_session_verdict.py` (`test_can_close_must_be_true_for_every_issue_row`,
    `test_the_template_itself_passes`, `test_done_under_the_steward_is_checked_like_a_hand_off`,
    `test_done_without_queue_delivery_is_not_checked`);
  - `test/test_selection_dependencies.py` (`VERDICT_CLAUDE`, the `not started` rows).
- No test pins delivery.md §1 or §7.

## 6. Reading the install mode and detecting a companion

- **Command line:** `python scripts/install_mode.py get` prints `committed`, `no-commit` or `not-installed`.
- **In-process readers:**
  - `install_mode.read_mode(clone=install_mode.Clone.at(root=…))`;
  - `setup_hooks.recorded_mode(common=)`, `no_commit(common=)`;
  - the git-hook template's `no_commit_install(common=)`.
- **Hooks:** no mode reader in `src/hooks/hooklib.py`; `gate_git_hooks.py` reaches the mode only by running
  `setup_hooks.py --session-start`.
- **Companion:**
  - the binding is `framework-root.json` in the git common directory (`companion bind`,
    `framework_settings.write_root_record`);
  - "no companion bound" = `install_mode.py companion show` exits 10 (`EXIT_NOT_BOUND`);
  - hooks read the record as `hooklib.framework_root` / `Context.framework_root`.

## 7. What #177 records

- **The record:** `framework-install-mode.json` in the git common directory holds one member, `"mode"`;
  `install_mode.record_mode` writes exactly that, and readers ignore every other member.
- **`set` replaces the whole record**, so an extra member would be lost on the next `set`.
- **#177 also writes** the exclude entries, the local marker and `CLAUDE.local.md`.
- **Disclosure:**
  - no record has a disclosure field;
  - `.claude/specs/issue-177-no-commit-install-question/requirements.md` "Residuals" sends it to #172;
  - report §8 decision 5: "the install only records that the target requires a disclosure."

## 8. Phrase tests that pin the texts above

- **`test/test_companion_texts.py`:**
  - `test_a_spec_step_takes_the_bound_branch` pins work-issue Steps 3, 5, 6, orchestrator PREPARE, FIX (SPEC PUSH to
    step 1), DOCUMENT and the auto-work bullet;
  - `test_rule_8_keeps_its_text` pins Rule 8 verbatim (`RULE_8_TEXT`), including its `skipped: #172` rows (Part 7,
    Part 7.1, items 5b and 14).
- **`test/test_remote_sync_texts.py`:** pins the spec push, the sibling specs, the merge-tree test, the PR step 1
  reaction and delivery §2. `test_no_spec_approval_text_opens_a_pr` bars `create-pr` in the spec-push sections.
- **`test/test_wrapper_verb_instructions.py`:**
  - `test_every_start_and_release_in_a_work_text_names_the_run` (every start or release code span names
    `--run-id`);
  - `test_a_resolved_issue_is_released_after_its_close`.
- **`test/test_selection_dependencies.py`:** the SELECT claim step, work-issue Step 1, the verdict's `not started`
  rows.
- **`src/hooks/tests/test_session_verdict.py`:** the verdict code.

## Caveats

- **Kiro copies:** `clients/kiro/agents/issue-work-orchestrator.md` and `clients/kiro/prompts/close-session.md` carry
  the same verdict words; Kiro's work is #196.
- **Update issue:** whether `framework_update_check.py` / `framework_update_issue.py file` would create an issue in a
  no-commit clone is unverified.
- **Siblings:** sibling branches are found through the in-progress label, so they go unseen when no run claims
  (#191).
- **Worktrees:** a no-commit linked worktree carries no `.claude/` copy until #178.
- **Corpus budget:** whether a product-side test caps `clients/claude/rules/` is unverified.
