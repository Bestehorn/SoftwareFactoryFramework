# Evidence report — trunk repair after issue #77

| Criterion | Test (`test/test_forge_gitlab_support.py`) | Capture | Verdict |
|---|---|---|---|
| AC-1 a 404 fetch is retried until it succeeds | `test_the_seed_fetch_waits_for_a_new_projects_repository` | red/wave-1.txt, green/wave-1.txt | pass |
| AC-2 a 404 past the deadline raises | `test_the_seed_fetch_gives_up_at_its_deadline` | red/wave-1.txt, green/wave-1.txt | pass |
| AC-3 another failure raises at once | `test_the_seed_fetch_raises_at_once_on_another_failure` | red/wave-1.txt, green/wave-1.txt | pass |
| UB-1 the rest of provision unchanged | the module's other provisioning tests, `test/test_forge_gitlab_layout.py` | green/wave-1.txt (110 passed) | pass |

Red for the right reason: the three tests failed on the missing constants before T2 (`.claude/hooks/red_for_right_reason.py` OK). The end-to-end check is CI's `forge-gitlab` job against gitlab.com, on the PR run and on the trunk run after the merge; both run ids are in issue #77's closing comment.
