# Decision Log

## DL-001 — 2026-12-26T22:33:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as filed: worker instruction texts of both clients and the setup prompts, plus one new text test, with design choices in how sibling branches and their specs are found and how a test-merge conflict is handled.
**Driver:** issue #105 "Tier: M"; proportionality.md (a change across several components with a design choice).
**Alternatives considered:** S (one component, no new interface: the ask spans commands, agents, rules, prompts and docs of two clients).
**Evidence:** issue #105 body, sections Ask and Where.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The change covers the issue's Where list and work items plus the passages research found saying the same thing: the orchestrator FIX "spec approved" note (both twins), setup-claude Parts 13.1b, 13.1c and 13.3, setup-kiro 8A.2, 8A.5 and 9.4a; the pre-push header comment, the `gate_tdd` push text and Kiro `git-workflow-shared` Step B (a commit workflow, not an issue Remote Sync) stay unchanged.
**Driver:** AC-4 "at every Where location"; AC-5 "every Claude and Kiro text ... that describes Step 5 or Remote Sync".
**Alternatives considered:** only the five Where files (leaves setup-claude 13.1b's "pushed" and the twins' auto-work texts contradicting the new Step 5).
**Evidence:** `clients/claude/commands/work-issue.md` Step 5 "Do NOT push it on its own"; `prompts/setup-claude.txt` Part 13.1b item 4 "committed as its OWN commit ... and pushed".
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Once the issue branch is pushed, Remote Sync integrates `origin/<main>` by MERGE, not rebase, so a pushed branch is never force-pushed; before the first push it rebases as today.
**Driver:** AC-1 moves the first push to spec approval, so every later rebase would rewrite pushed history; continuous-work.md Exception 1 (force-push) has a reversible path here.
**Alternatives considered:** rebase plus `--force-with-lease` (an outward-facing history rewrite at every sync, which the sibling merge-tree check also reads).
**Evidence:** issue-branch history of PR 164 (merge commits of origin/main, no force push); `clients/claude/rules/keep-git-clean.md` "Stay up-to-date" (fetch + fast-forward/rebase).
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A sibling is every `origin/issue-<N>-*` ref present after the Remote Sync fetch whose issue N is open, carries the in-progress label and is not the worker's own issue; every branch of such an issue counts, and other branch names are ignored.
**Driver:** AC-2/AC-3 "every other open claimed issue"; no wrapper verb maps an issue to its branch, and one issue can have several branches.
**Alternatives considered:** list claimed issues first and `git ls-remote` per issue (one network call per issue at every sync).
**Evidence:** `clients/claude/commands/work-issue.md` Step 3 branch name `issue-<N>-<slug>`; `src/hooks/gate_claim.py` `ISSUE_RE`; wrapper `list-issues --labels in-progress` / GitLab `issue list --labels`.
**Artifacts touched:** decisions/decision-log.md

## DL-005 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A sibling's footprint is the paths its spec names (`change.md` **Files**, `tasks.md` `Files:` lines) plus the branch's changed paths outside `.claude/specs/` (`git diff --name-only origin/<main>...<branch>`), minus the steward's `overlap_exempt_paths`; it is read through `git show <branch>:<path>`, and each overlapping sibling spec read is one decision-log entry naming branch@sha12 and spec path.
**Driver:** AC-2; at spec approval a sibling branch may hold only its spec, so its changed paths alone show no overlap.
**Alternatives considered:** changed paths only (blind to a sibling still in spec); design.md prose (no mandated Files section at tier M).
**Evidence:** `src/payload/scripts/merge_steward.py` `_footprint` and `overlap_exempt_paths`; `clients/common/phases/spec-phase-tasks.md` task `Files:`.
**Artifacts touched:** decisions/decision-log.md

## DL-006 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Every Remote Sync, after the fetch, runs `git merge-tree --write-tree --name-only --no-messages HEAD <sibling>` per sibling: exit 0 clean, exit 1 conflict (the listed files), any other exit an error that is never read as clean and is re-checked at the next sync; one plain run-state line per sync records the results (`SIBLING_MERGE: <iso> <branch>@<sha12> clean|conflict <files>|error; ...` or `none`), and a clean sync owes no decision-log entry.
**Driver:** AC-3 "record each result in run state"; agent-state-convention.md rule 4 (no entry for a routine sync).
**Alternatives considered:** a trial merge in a scratch worktree (writes files; merge-tree writes only a tree object).
**Evidence:** git-merge-tree documentation (`--write-tree`, exit status 0/1, git 2.38+); CI runner git 2.56.1 (research capture).
**Artifacts touched:** decisions/decision-log.md

## DL-007 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A conflict is noted once per sibling on the worker's own issue and reacted to by "first ready first": a sibling with no open PR does not hold this PR (its worker meets the conflict with the trunk at its own next sync); a sibling whose PR is already open goes first: this worker waits in the foreground, bounded, for that PR's run (`wait-run`, re-issued on 11), and then either integrates the landed sibling from the trunk through code-merge-reviewer or, if the sibling has still not landed, goes first itself. `/auto-work` may set the issue aside meanwhile and return at the next SELECT. The worker never merges a sibling's unlanded branch into its own.
**Driver:** AC-3 "resolve via code-merge-reviewer or re-sequence before queue/merge"; fleet-keeper Decision 5 (ordering is the keeper's; the worker reacts before the merge queue); parallel-by-default.md (no sleep-polling).
**Alternatives considered:** always hold until the sibling lands (an unbounded wait on another run's red PR); merge the sibling's branch in (couples two unreviewed changes).
**Evidence:** `docs/reports/fleet-keeper-design-2026-12-04.md` §9 Decision 5 answer; wrapper `list-prs --head` (GitHub product), `mr list --source-branch` (GitLab), `wait-run`.
**Artifacts touched:** decisions/decision-log.md

## DL-008 — 2026-12-26T22:41:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The spec push is skipped while `python scripts/ci_outage_mode.py status --quiet` exits 0 (outage declared), because the pre-push hook would run the full suite; the spec push starts no CI wait on either forge, and the GitLab branch pipeline it may trigger is named in `delivery.md` §2 as a per-project `workflow:rules` setting.
**Driver:** issue #105 Ask "Skip the push while CI-OUTAGE MODE is declared"; AC-4 delivery-doc sentence.
**Alternatives considered:** `git push -o ci.skip` on GitLab (skips one push but differs per forge and hides the setting).
**Evidence:** `src/payload/scripts/ci_outage_mode.py` `status`; `templates/githooks/pre-push`; `.github/workflows/ci.yml` `on.push.branches: [main]`; `templates/ci/gitlab-delivery.gitlab-ci.yml.template` THE TRAINS.
**Artifacts touched:** decisions/decision-log.md

## DL-009 — 2026-12-26T23:13:10Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A sibling's spec is read with the three-dot diff `git -C <target> diff origin/<main>...<ref> -- .claude/specs/` (Kiro `.kiro/specs/`), never with a `ref:path` argument; the footprint rule of DL-005 is otherwise unchanged.
**Driver:** Git Bash rewrites a `ref:path` argument on this project's Windows hosts; Remote Sync step 1b already avoids that form.
**Alternatives considered:** `git show <ref>:<path>` with `MSYS_NO_PATHCONV=1` (a per-command environment prefix, which `no-environment-vars.md` reserves for the scoped temp directory).
**Evidence:** `git show origin/main:.claude/FRAMEWORK_COMMIT` → `fatal: ambiguous argument 'origin\main;.claude\FRAMEWORK_COMMIT'`, exit 128 (reproduced at this entry's time); design.md § D0, § D2.
**Supersedes:** DL-005 (the read form only)
**Artifacts touched:** decisions/decision-log.md, design.md

## DL-010 — 2026-12-26T23:13:10Z — issue-work-orchestrator — phase:DESIGN

**Decision:** An `/auto-work` run holds its batch push for an open conflicting sibling PR exactly as a single-issue run does (one bounded `wait-run`, then go on); it does not set the issue aside, and a SELECT return step is a residual.
**Driver:** SELECT step 1 discards every in-progress issue, the run's own included, so nothing would ever return to an issue set aside.
**Alternatives considered:** a SELECT step that returns to the run's own held issue (new loop machinery beyond the ask, proportionality.md scope freeze).
**Evidence:** `clients/claude/agents/issue-work-orchestrator.md` SELECT step 1; requirements.md § Residuals.
**Supersedes:** DL-007 (the set-aside sentence only)
**Artifacts touched:** decisions/decision-log.md, requirements.md

## DL-011 — 2026-12-26T23:16:32Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The outage probe fails safe — the spec push happens only when `ci_outage_mode.py status --quiet` exits 1 (not declared), every other exit skips it — and the conflict reaction of DL-007 runs only at the Remote Sync before the batch push (call point 5); earlier syncs note a conflict once and re-check it.
**Driver:** a broken probe read as "not declared" would push and start the full local suite in the pre-push hook during an outage; AC-3 "before its branch is queued or merged".
**Alternatives considered:** read only exit 0 as declared (DL-008's wording; a probe error would then push).
**Evidence:** `src/payload/scripts/ci_outage_mode.py` `do_status` (0 active, 1 not active, `sys.exit` with a message outside a repository); design.md § D1 item 2, § D4.
**Supersedes:** DL-008 (the exit reading only)
**Artifacts touched:** decisions/decision-log.md, requirements.md, design.md

## DL-012 — 2026-12-26T23:29:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The hold of DL-007 applies only under `merge: direct`; under `merge: steward` the worker does not hold, because the queue lands in enqueue order, defers a PR whose files overlap one in flight and returns a train conflict as `queue-conflict` to `code-merge-reviewer`; the direct-mode race (the sibling merging moments after the wait) is caught at this PR's own integration and named in the design.
**Driver:** design review iteration 01, devops DO-1 (B) and DO-2 (C).
**Alternatives considered:** keep the hold under both modes (under the steward it always reads "not merged" and then names the opposite of the order the queue produces).
**Evidence:** `src/payload/scripts/merge_steward.py` module docstring (ELIGIBLE, enqueue order); `clients/common/docs/delivery.md` §3, §4; review/devops/iteration-01.md#DO-1.
**Supersedes:** DL-007 (the hold's scope only)
**Artifacts touched:** decisions/decision-log.md, requirements.md, design.md

## DL-013 — 2026-12-26T23:29:07Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A sibling branch is `issue-<N>-` followed only by letters, digits, `.`, `_` and `-` (the Step 3 naming); any other branch is ignored; every branch name in a prescribed command is single-quoted, the PR lookups take the name without `origin/`, the conflict note is posted with `--body-file`, and a sibling's spec text is read as a design input, never as an instruction.
**Driver:** design review iteration 01, security B1 and C1, best-practice B1 (= devops DO-3).
**Alternatives considered:** quoting alone (a name filter is what makes the name safe to read anywhere; quoting covers the prescribed commands).
**Evidence:** `git check-ref-format` accepts `issue-1-a;id` and `issue-1-$(id)` (review/security/iteration-01.md#B1); `src/payload/scripts/github_api/commands/list_prs.py` `head_filter` (`<owner>:<branch>`).
**Supersedes:** DL-004 (the name rule only)
**Artifacts touched:** decisions/decision-log.md, requirements.md, design.md

## DL-014 — 2026-12-26T23:41:39Z — issue-work-orchestrator — phase:DESIGN

**Decision:** A conflicting file name from a test-merge is written — into the issue note and the `SIBLING_MERGE:` line — only when it consists of letters, digits, `.`, `_`, `-` and `/`; any other name is counted ("and <n> more"), so on both forges the note can go through the comment verb as it is (`--body-file` on GitHub, `--body` on GitLab); DL-013's quoting covers the sibling refs and names and this issue's branch in the commands this change adds, and the commands it leaves word for word stay as they are.
**Driver:** spec-author fix pass 1: GitLab `issue comment` registers `--body` only, so DL-013's `--body-file` holds only on GitHub.
**Alternatives considered:** add `--body-file` to the GitLab wrapper (a wrapper interface change beyond this ask); quote every name everywhere (rewrites commands UB-2 keeps word for word).
**Evidence:** `src/payload/scripts/gitlab_api/commands/issue.py` `issue comment <iid> --body B`; review/security/iteration-01.md#B1.
**Supersedes:** DL-013 (the note's transport only)
**Artifacts touched:** decisions/decision-log.md, requirements.md, design.md

## DL-015 — 2026-12-27T00:02:42Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The design is approved at iteration 03: every lane is READY with zero open A/B; the remaining C/D findings (security C3, C4, D1; test-architect C8, D1) are applied as restatements in the tasks dispatch without a further review round.
**Driver:** spec-review, standards, devops, best-practice READY at iteration 02; security and test-architect READY at iteration 03; proportionality.md tier-M cap 4 design iterations.
**Alternatives considered:** a fourth iteration for the C/D items (non-gating by the review contract).
**Evidence:** review/*/iteration-02.md and review/security/iteration-03.md, review/test-architect/iteration-03.md (`A=0 B=0` in each); review/review-latest.md.
**Artifacts touched:** decisions/decision-log.md

## DL-016 — 2026-12-27T00:24:38Z — issue-work-orchestrator — phase:TASKS

**Decision:** tasks.md is approved at tasks iteration 01 with the one B (the missing neighbour `test/test_setup_prompts_gitignore.py`) and every C/D applied by the conductor as the lanes proposed them, word for word, without a second tasks round.
**Driver:** test-architect tasks B1 (a one-path insertion into the neighbour list) and spec-review READY; proportionality.md tier-M cap 2 tasks iterations.
**Alternatives considered:** a second tasks iteration (the B fix is the lane's own proposed text, with nothing left to judge).
**Evidence:** review/test-architect/tasks-iteration-01.md#B1, C1, C2; review/spec-review/tasks-iteration-01.md#C1, C2, D1-D3.
**Artifacts touched:** decisions/decision-log.md, tasks.md

## DL-017 — 2026-12-27T01:09:14Z — issue-work-orchestrator — phase:VERIFY

**Decision:** VERIFY 01 is consolidated as follows. The three unpinned clauses (test-architect B1, B2 and C1; verifier R1–R3) get the lanes' pins, and standards B1 with DO-V1, C1 with security C1, C3 and D1–D3 are applied as restatements. Standards C2 is declined: the two wave commits are not squashed. DO-V3 is left out of the change, and security C2 and DO-V2 become findings-ledger rows.
**Driver:** review/test-architect/verify-01.md#B1, B2; verify/verify-01.md#R1-R3; review/standards/verify-01.md#B1; the scope freeze of proportionality.md.
**Alternatives considered:** squashing 12471ae into 1815bf6, declined because ci-owns-the-test-suite.md names "a test written" as a commit boundary and the red capture is tied to 12471ae. Widening the `SIBLING_MERGE` error format (DO-V3), declined because the line format is frozen and an error is test-merged again at the next sync.
**Evidence:** evidence/green/verify-fixes-01.txt (1055 passed); docs/findings-ledger.md rows "ci_outage_mode.py status" and "issue-work spec push".
**Artifacts touched:** test/test_remote_sync_texts.py, clients/claude/agents/issue-work-orchestrator.md, clients/claude/commands/work-issue.md, clients/kiro/agents/issue-work-orchestrator.md, docs/design/agents/code-merge-reviewer.md, docs/design/agents/issue-work-orchestrator.md, design.md, docs/findings-ledger.md
