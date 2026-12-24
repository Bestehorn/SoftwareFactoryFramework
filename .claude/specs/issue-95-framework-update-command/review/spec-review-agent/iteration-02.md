# Spec review — issue #95 — iteration 02 (delta; completeness and consistency)

Reviewed against worktree HEAD 8d26376. Both artefacts are under their tier-M caps (`wc -c`: requirements.md 14,787,
design.md 54,554).

## Iteration-01 findings

| Finding | Judgement | Evidence (the text that now stands) |
|---|---|---|
| B1 | RESOLVED | AC-4.2: "pinning `<tag>` at its step 1 instead of the newest release, its step 8's push, PR, merge and enqueue replaced by AC-4.3 to AC-4.6". No path is left by which update.txt step 8's "merge only when it exits 0 or 13" governs the update run. |
| B2 | RESOLVED | D11 `work-issue.md` bullet: "UPDATE section replaces Steps 3 to 7 and Step 8's landing (a returned PR is re-claimed with `take <X> --run-id <run id>`); Step 8's close-out, on the branch `framework-update-<tag>`, and its SESSION verdict follow, also where UPDATE says refresh → LOAD_ISSUES". `work-issue.md` Step 8 is where the `start-issue <X>` re-claim lives, and D11 item 7 replaces QUEUE step 3's claim verb, which `issue-work-orchestrator.md` DONE reuses ("QUEUE step 3, returns included"). |
| B3 | RESOLVED | UB-3 row: "unchanged, except `ALL_LABELS` in `test_framework_update_issue.py`, which gains `framework-update-needs-operator` (AC-5.5)"; Testing Strategy: "#93's rows that compare the `label create` names to it expect four". `ALL_LABELS` is used by the label-create assertions and by the `every-label-present` parameter, which still holds with four labels. `forge_framework_update.py` asserts the created issue's labels only (`_label_names(...) == [label]`, auto mode), never the label set. |
| C1 | RESOLVED | Glossary "Hold issue": "titled exactly `Framework updates held` that carries `framework-update-hold`". D7 `release` lists that label first, so it agrees with the glossary and with the AC-3.5 property. |
| C2 | RESOLVED | D7 `hold`: "any → print the lowest, write nothing. Else `ensure_labels`, then ...". |
| C3 | RESOLVED | D12: "`mode auto` runs `mode auto` and, when it exits 0, `approve` without N, which also re-admits an update that needs the operator (AC-2.3); its no-update-issue status is no failure". |
| C4 | RESOLVED | D11 item 6: "any other status → no merge: item 8's case." |
| C5 | RESOLVED | Testing Strategy: "its six mappings and the empty `status`, and AC-6.2's settings-PR drive (the bounded wait, the one-pass fix, `delivery.merge`)". |
| C6 | RESOLVED | UB-2 and the D11 UB-2 paragraph: "writes only its own worktree, branch, PR and issue, and this machine's main checkout only through `prompts/update.txt` step 9's guarded fast-forward". |
| C7 | RESOLVED | E2E setup: "each with `COMMIT_IDENTITY`'s entries in its local git configuration". `test/forge/ephemeral.py` defines `COMMIT_IDENTITY` and `test/forge_gitlab/ephemeral.py` reuses it. The unit `mode` clone holds `user.name`, `user.email` and `commit.gpgSign false`. |
| C8 | RESOLVED | AC-1.3: "An issue labelled waiting before the mode became `auto` keeps the label until `approve` removes it (AC-6.1's `mode auto` runs it)". This agrees with D3, where a retarget keeps the question while `issue.waiting` holds (`Filing._retarget_or_wait` records `self.ask or issue.waiting`). |
| D1 | RESOLVED | D9 step 5: "bounded by the new constant `HOOKED_GIT_TIMEOUT_SECONDS`, which `GitRunner.run` takes as a `timeout` argument whose default is `framework_settings.GIT_TIMEOUT_SECONDS`". This matches `GitRunner.run(*, arguments, step, env=None)` and `_started`'s fixed timeout today. |

## The changed text, checked for new A or B defects

- **AC-4.7, AC-5.2, D11 item 7.** `update.txt` step 2 stops when the marker names the pinned commit AND step 4 finds no
  delta, and that stop is returned work under `delivery.md` §5. This agrees with AC-5.2's exclusion "other than at
  its step 2 for `<tag>`" and with D11 item 8's case list.
  - The re-take `take <N> --run-id <run id>` exists: `take` requires `--run-id`.
  - "its takeover keeps the branch" holds for a returned PR, whose commits are not on the trunk:
    `Taking._takeover_commit` keeps the read tip when it is not an ancestor of the trunk's tip.
  - A non-0 re-take that then releases is safe: the wrapper's release refuses, and writes nothing, when the claim
    label names another claimer (`claim.py` `_release_retires`).
- **D11 items 2, 6 and 8 (the local branch).** `git branch -D` runs only once `git log origin/..local` prints nothing.
  This matches MERGE_CLEANUP step 2, and QUEUE step 4 ("clean up the worktree and local branch as MERGE_CLEANUP step 2").
- **D7, the steward note.** `dequeue-pr` exists in both wrappers. `do-not-merge` is the default of `hold_label`
  (`framework_settings.py`).
- **The security bullet.** `update.minimum_release_age_days` exists (`KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS`).
- **D11 item 3.** The clone options are #93's `CREDENTIAL_FREE_OPTIONS` (`-c credential.helper= -c core.askPass=`).
- **D12.** The settings-PR fix worktree is not an `issue-<N>` path, so `gate_claim.py` allows it (`ISSUE_RE`).
  `framework_settings.py get delivery.merge` names an existing key (`KEY_DELIVERY_MERGE`).
- **The E2E list-lag paragraph.** It names the bounded re-list that `forge_framework_update.py` step 2
  (`test_hold_stops_take`) uses (`_await_issue_listed`). Each verb it lists reads a label list that the step before it
  wrote.
- **The AC-1.3 oracle and the AC-2.3/AC-2.4 property with decoys** agree with D3 and with `target_issue`.

No new A or B defect.

Verdict: READY
Counts: A 0, B 0, C 0, D 0 (new); iteration-01: 12 of 12 resolved
