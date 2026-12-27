# Verify 02 (delta) — issue #105 at aa11203

Graded: commit aa11203bd9f6e6824ad20a6d508ebb18517c8e60, "Pin the sibling-spec entry, the spec-approved note and the
none-open branch", on top of 1815bf6. Scope: the surviving mutants of verify-01 (R1, R2, R3) and the new none-open
pin. The whole-suite verdict is PENDING ON CI (the CI run of the PR head SHA); no local full suite was run.

## The delta under test

`git diff 1815bf6 aa11203 -- test/test_remote_sync_texts.py` adds three pins:

- `SPEC_APPROVED_NOTE = "spec-approved note"`, in `P_PUSH_D`;
- `DECISION_ENTRY_EVIDENCE = "Evidence: <branch>@<sha12> and the sibling's spec path"`, in `P_SIB_D`;
- `NONE_OPEN = "None open"`, in `P_REACT`.

It also rewords the `_order_gaps` docstring. The product texts change in three places: the GitLab `--body '<note>'`
quoting in work-issue Step 6 and the Claude orchestrator's 3b.e; "A loop run waits the same way" in the Claude PR
step 1; and the Kiro spec-push credential reference.

## Method

The scratch worktree came from
`git -C <worktree> worktree add --detach "D:/Code Workspace/CodingProjectSetupPrompt/tmp/i105-mutant" aa11203`
(exit 0; `git rev-parse HEAD` → `aa11203bd9f6e6824ad20a6d508ebb18517c8e60`). Each run there was
`python scripts/run_tests.py test/test_remote_sync_texts.py`, one mutation at a time, run sequentially, then
`git checkout -- .` and an empty `git status --porcelain`. The issue worktree was not edited.

## Results

| Id | Mutation (sentence deleted) | Result | Row red, quoted |
|---|---|---|---|
| base | none (before the mutants) | `111 passed` | — |
| R1 | work-issue Step 4: "and append one entry to the spec's decision log (…) `Decision:` … `Evidence:` `<branch>@<sha12>` and the sibling's spec path" | `1 failed, 110 passed` — killed | `work-issue.md Step 4`: `does not say "Evidence: <branch>@<sha12> and the sibling's spec path"` |
| R2a | Claude orchestrator "SIBLING SPECS while the spec is written": "and append one entry with the Edit tool, … `Evidence:` `<branch>@<sha12>` and the sibling's spec path" | `1 failed, 110 passed` — killed | `clients/claude/agents/issue-work-orchestrator.md FIX sibling specs`: `does not say "Evidence: <branch>@<sha12> and the sibling's spec path"` |
| R2b | Kiro orchestrator, same paragraph (e): "and append, with your `write` tool …, one entry to this spec's decision log (…) … `Evidence:` `<branch>@<sha12>` and the sibling's spec path" | `1 failed, 110 passed` — killed | `clients/kiro/agents/issue-work-orchestrator.md FIX sibling specs`: `does not say "Evidence: <branch>@<sha12> and the sibling's spec path"` |
| R3 | work-issue Step 5: "Post the spec-approved note on issue X, … with its reason (CI-OUTAGE MODE, or the push was refused: <reason>)." | `1 failed, 110 passed` — killed | `work-issue.md Step 5`: `does not say 'spec-approved note'` |
| N1 | work-issue Step 7 sync: "None open → it does not hold this push: its worker meets the conflict with the trunk at its own next sync; go on." | `1 failed, 110 passed` — killed | `work-issue.md Step 7 sync`: `does not say 'None open'` |
| N2 | Claude orchestrator PR step 1: "None open → it does not hold this PR: … go on." | `1 failed, 110 passed` — killed | `clients/claude/agents/issue-work-orchestrator.md PR step 1`: `does not say 'None open'` |
| N3 | Kiro orchestrator PR step 1: "None open → it does not hold this PR: … go on." | `1 failed, 110 passed` — killed | `clients/kiro/agents/issue-work-orchestrator.md PR step 1`: `does not say 'None open'` |
| base | none (after the mutants) | `111 passed` | — |

Before N1 to N3, a case-ignoring Grep for `none open` under `clients/` found exactly one occurrence in each of the
three files, and it is the deleted sentence in each case. So `NONE_OPEN` has no second match in its sections.

## Status of the verify-01 refutations

- R1 (AC-2.4, work-issue Step 4): it was a survivor at 1815bf6 and is killed at aa11203.
- R2 (AC-2.4, both orchestrators' SIBLING SPECS): it was a survivor at 1815bf6 and is killed at aa11203 in both.
- R3 (AC-1.5, work-issue Step 5): it was a survivor at 1815bf6 and is killed at aa11203.
- The none-open branch of AC-3.6 (Step 7 sync, both PR steps 1) is killed in all three.

No mutant of this delta survives. The verify-01 checks that passed (red audit, M1–M7, P5, vacuity scan, diff scope)
are not repeated here. At aa11203 the unmutated module passes all 111 rows.

## Tree restoration

`git worktree remove --force "D:/Code Workspace/CodingProjectSetupPrompt/tmp/i105-mutant"` exit 0, and the scratch
directory is gone. `git worktree list`:

```
D:/Code Workspace/CodingProjectSetupPrompt                             4812df3 [main]
D:/Code Workspace/CodingProjectSetupPrompt/.claude/worktrees/issue-105 aa11203 [issue-105-spec-push-sibling-merge-tree]
```

The issue worktree's HEAD is aa11203. It holds other actors' uncommitted changes: `review/review-latest.md` (modified)
and two reviewer `verify-02.md` files. None of them are this verifier's, and this file is the only one written here.

Verdict: VERIFIED
