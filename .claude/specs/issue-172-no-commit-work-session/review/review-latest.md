# Review — tasks iteration 01 (consolidated): APPROVED

Subject: `tasks.md` at a928929. Lanes: spec-review NOT-READY (0 A, 1 B), test-architect NOT-READY (0 A, 1 B). Both B
are the same defect; design review was approved at iteration 03.

## B, with its disposition

| Id | Lane ids | Defect | Fix |
|---|---|---|---|
| T1 | spec-review B1, test-architect B1 | the C3 refusal runs git for `enqueue-pr`/`dequeue-pr`, and three suites fake `subprocess.run` process-wide; no task owns them | T2.1 owns `test_github_wrapper_compat.py` and `test_wrapper_delivery.py`, T2.3 owns `test_gitlab_wrapper_compat.py`; their fakes answer only the steward's command and hand every other to the saved `subprocess.run`, every assertion unchanged; `test_wrapper_delivery.py` joins the Wave 2 command |

The fix is the two lanes' identical proposed edit, applied as written; every test file the edited commands name was
confirmed present in the worktree. No second tasks iteration is run (DL-021).

## C and D, applied

- test-architect C1 / spec-review C1: the two green-before rows are named.
- test-architect C2: the work-issue block is cut from its lead at a line start.
- test-architect C3: T2.10 keeps `selftest` last; Wave 2 runs `test_hook_state_lib.py`.
- test-architect C4 / spec-review C2: Wave 1 runs `test/test_git_hooks.py`; Wave 2 the two wrapper contract suites;
  Wave 3 `test_run_identity_parked.py`, `test_session_title.py`, `test_git_hooks.py`, `test_setup_prompts_*.py`,
  `test_release_install_instructions.py`, `test_post_activity_prompts.py`, `test_framework_entries.py`.
- spec-review D1: "Continue-work Step 2".
- Cut to stay under the cap: F.2 derives its rows from the design's `→ ledger` residuals instead of restating them.

Verdict: READY.
