# Review — latest (design iteration 02, delta)

Lanes: spec-review READY, best-practice READY, security READY, test-architect READY (44 rows COVERED, 0 GAP),
devops NOT-READY (1 B). Standards was READY in iteration 01. Total 0 A, 1 B.

| Group | Finding | Root cause | Fix |
|---|---|---|---|
| G7 | devops B1 | the G6 fix runs the deploy from a linked worktree, which holds no git-ignored token file | resolve the token file as the forge tests resolve their credential (DL-011) |

Accepted C/D (restatements): spec-review C1, D1, D2; best-practice C1, D1; security C1 (says how the run learns of a
missing token), C2 (the `main` example replaces `subprocess.run` and `shutil.which` and reads no live file), C3 (a
36-character id holding `&`), C4 (`store_token` errors checked under `pytest.raises`); devops C1 (the run's deploy
under `suite_semaphore.py run --`), C2 (a botocore error ends the entry, AC-6.7), D1 (`AppContextError`);
test-architect C1–C5 (C2 merged with security C2; C4 adds UUID-shaped fake version ids).

Iteration 03: devops and security review the delta (DL-011 and the C items); test-architect and spec-review review
tasks.md (tasks iteration 01) in the same dispatch.
