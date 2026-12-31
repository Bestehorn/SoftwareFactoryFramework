# Decision Log

## DL-001 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: `change.md`, one combined review pass with the security lens, one implementation wave.
**Driver:** Issue #176's `Tier:` line: "one check in the pre-push hook and one clone setting"; the gate change for `push.default` that would raise it stays out (DL-007).
**Alternatives considered:** Tier M; rejected: one component, the hook program, plus one setting written by the existing setup step. There is no new interface.
**Evidence:** issue #176 body, `Tier:` line and `## Ask`; `templates/githooks/pre-push` `PrePushHook.no_commit`; `src/payload/scripts/setup_hooks.py` `_enable_no_commit`
**Supersedes:** none
**Artifacts touched:** `.claude/specs/issue-176-no-commit-leak-guard/change.md`

## DL-002 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The framework paths are the clone's exclude file read by `install_mode._named_path`'s line grammar, without `hidden_paths`'s existence filter (settles the issue's open question 1).
**Driver:** The no-commit install writes every hidden path to the exclude file. #180 design D2 already reads the hidden install from it. A commit can carry a path that is absent from the work tree now. The #174 residual comment on #176 asks for a path that a companion bind moved away to be caught.
**Alternatives considered:** A list written beside the hooks at install time; rejected because no step writes one and it would drift from the exclude file. `hidden_paths` as it stands; rejected because its existence filter misses a deleted or moved path.
**Evidence:** `src/payload/scripts/install_mode.py` `hidden_paths`, `_named_path`; `.claude/specs/issue-180-no-commit-checks/design.md` D2; issue #176 comment of 2026-12-31T11:14:49Z
**Supersedes:** none
**Artifacts touched:** `change.md` Terms

## DL-003 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A pushed line's new commits are those its local oid reaches and that neither the clone's remote-tracking refs nor the remote oid reach. The remote oid counts only where the clone holds it as a commit.
**Driver:** AC-1 judges "a commit absent from the remote". The hook's first argument can be a URL rather than a remote name, so the guard uses every remote-tracking ref rather than one remote's.
**Alternatives considered:** Only `<remote oid>..<local oid>`; rejected because a new ref has no remote oid. Every commit the local oid reaches; rejected because it judges the upstream's own history.
**Evidence:** git-scm githooks, pre-push: the hook reads `<local ref> SP <local object name> SP <remote ref> SP <remote object name> LF` and receives the remote's name and location as arguments
**Supersedes:** none
**Artifacts touched:** `change.md` Terms

## DL-004 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** A changed path carries a framework path when it equals that path or lies below it. The comparison ignores case where the clone's `core.ignorecase` is true, as git's exclude matching does. Changed paths exclude deletions, and a merge's are the paths that differ from every parent.
**Driver:** With `/scripts/` excluded, `git -c core.ignorecase=true check-ignore --no-index -v Scripts/a.py` matches and the `false` form exits 1. `git diff-tree -c` names nothing for a clean merge, so a merge of the upstream is not refused.
**Alternatives considered:** Always case-sensitive; rejected because `git add -f Scripts/x` on NTFS would pass. Always case-insensitive; rejected because a target's own `Scripts/` on Linux would be refused.
**Evidence:** probe in a scratch repository with git 2.53.0.windows.1, 2026-12-31: the check-ignore exits 0 and 1; diff-tree `-c` on a clean merge prints nothing; `--root` names the root commit's file; `--diff-filter=d` drops a deletion
**Supersedes:** none
**Artifacts touched:** `change.md` Terms, AC-1

## DL-005 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** `setup_hooks.py --hook-source` writes the local `push.default nothing` and reads it back after `core.hooksPath`. The session-start repair does not write it.
**Driver:** The setup prompt's no-commit row for Part 2.3 already runs this command, so the setting is testable without a new step. The ask names the install, not the session start.
**Alternatives considered:** A sentence in the setup prompt only; rejected because nothing could test it. Also in `_repair_no_commit`; rejected as beyond the ask.
**Evidence:** `src/payload/scripts/setup_hooks.py` `_enable_no_commit`, `_repair_no_commit`; `prompts/setup-claude.txt` the no-commit branch table, Part 2.3 row
**Supersedes:** none
**Artifacts touched:** `change.md` AC-3

## DL-006 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** The guard runs first in the no-commit pre-push hook, before the chained hook and the full checks. A refusal starts neither.
**Driver:** The draft AC-2 says a passing guard passes the push "on to the remaining pre-push checks". The guard is cheap and the full checks run a suite.
**Alternatives considered:** After the chained hook; rejected because the target's hook would then run on a push that is refused anyway.
**Evidence:** issue #176 draft AC-2; `templates/githooks/pre-push` `PrePushHook.no_commit`, `full_checks`
**Supersedes:** none
**Artifacts touched:** `change.md` AC-1, AC-2

## DL-007 — 2026-12-31T20:48:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open questions 2 and 3 are residuals. A path that the upstream itself tracks, and `gate_tdd.py` refusing `git -c push.default=` and `git config push.default`, go to the findings ledger.
**Driver:** The issue's `Tier:` line says a gate change for `push.default` would raise the tier. The install refuses to hide a tracked path (`_refuse_tracked`). Neither is an observed defect.
**Alternatives considered:** Fold the gate change in; rejected by `proportionality.md` (the ask decides).
**Evidence:** issue #176 `## Open questions`; `src/payload/scripts/install_mode.py` `_refuse_tracked`; `src/hooks/gate_tdd.py` `HOOKS_PATH_RE`
**Supersedes:** none
**Artifacts touched:** `change.md` Residuals

## DL-008 — 2026-12-31T20:51:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2 is settled here, not left as a residual. A changed path that a remote-tracking ref of the clone, or the remote oid, already holds is the target's own path, and the guard passes it.
**Driver:** Rule 8 hides whole directories with one entry (`/.claude`) and keeps `/reports/` from Part 3. A target that tracks `.claude/settings.json` would otherwise have every change to that file refused. Rule 8's "untracked only" makes a path the target tracks no framework file.
**Alternatives considered:** Refuse every carry; rejected because it refuses the target's own tracked work. Judge additions only; rejected because the ask also names a change.
**Evidence:** `prompts/setup-claude.txt` Rule 8, the entry bullets and the "untracked only" branch
**Supersedes:** DL-007 (its open-question-2 part; the gate residual stands)
**Artifacts touched:** `change.md` Terms, AC-2, Residuals

## DL-009 — 2026-12-31T21:22:00Z — issue-work-orchestrator — phase:FIX

**Decision:** Approve `change.md` as reviewed after iteration 02, tier S's last. Its B1, C1, D1 and D2 are applied as the restatements it proposes, and no third pass is run.
**Driver:** `proportionality.md` gives tier S at most 2 review iterations. Iteration 02 found 0 A and 1 B, and the B is a one-phrase restatement ("an absent remote oid") that changes no real push.
**Alternatives considered:** A third pass; rejected because it is over the tier's cap.
**Evidence:** review/combined/iteration-02.md#B1, #C1, #D1, #D2
**Supersedes:** none
**Artifacts touched:** `change.md` AC-3, AC-5, UB-1, Tests

## DL-010 — 2026-12-31T22:58:00Z — issue-work-orchestrator — phase:PROOF_GATE

**Decision:** Answer verify-iteration-01 with test rows only: V1 a root commit, V2 the remote's own history through a tracking ref and through the remote oid, V3 a merge whose path one parent holds, V4 the why of each exclude case; V5 (a ref naming a tree or a blob) is a ledger row, V6 stays as DL-003 designs it.
**Driver:** review/adversarial-verifier/verify-iteration-01.md: every probe inside the Terms was refused or passed as designed, so the B findings are test gaps, not product defects; V5 lies outside the Terms (commits only) and needs plumbing, V6 needs an unguarded push the residuals name.
**Alternatives considered:** Judging tree and blob refs in the guard; rejected, it adds a mechanism the frozen scope does not ask for.
**Evidence:** verify-iteration-01.md#V1..#V6; mutant run of the new rows, evidence/green/proof-gate-01-mutants.txt
**Supersedes:** none
**Artifacts touched:** `test/test_git_hooks.py`, `change.md` Tests and Residuals, `docs/findings-ledger.md`
