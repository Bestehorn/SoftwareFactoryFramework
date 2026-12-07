# DevOps / operability review — issue #79, design iteration 3 (delta)

My iteration-2 C1 is applied, and the code bears out requirements.md § E2E. Both `ephemeral.py` `delete_ephemeral`
send nothing when `created is None`. A record kept from a refused non-private creation (`_kept_record`) is still
deleted. Any exit but 0 raises `_failure`. `provision` calls the teardown in its `finally`, and the session fixtures of
`test/forge/conftest.py` and `test/forge_gitlab/conftest.py` wrap `provision`. So a raise there is a failed teardown
report, which `_pytest/main.py` `Session.pytest_runtest_logreport` counts in `testsfailed`. `scripts/run_tests.py`
`main` returns pytest's code (`subprocess.call`), so the job goes red. On the sweep side, GitHub `delete_leftover` accepts
only exit 1 with `\bHTTP 404\b`. GitLab `_already_handled` accepts only exit 1 with `answered 404`, or with
`answered 400` plus `has already been marked for deletion`. Everything else raises. GitLab `sweep_leftovers` sends
nothing for a `record.scheduled` leftover. GitLab's `LEFTOVER_AGE` is `_REUSED.LEFTOVER_AGE`, so naming
`test/forge/ephemeral.py` for both forges is exact. The refusal is `EXIT_REFUSED = 2` (both `commands/_common.py`), and
neither path accepts it.

In `.github/workflows/ci.yml`, `on: pull_request` has no filter. It runs `forge` and `forge-gitlab` with the commands
the E2E line names, and `report` fails unless both are `success`. The runner starts the checkout's product wrapper
(`PRODUCT_WRAPPER`, `-X <TEST_MARKER_OPTION>`). A green run therefore shows that the pull request's gate let the
teardown's class delete through the marker exception, with exit 0. tasks.md F.1 names the same jobs and commands. F.2
is a read-only verifier step on CI's `tests` leg and local `git diff`, and needs no human. Nothing in the delta touches
CI, deployment or infrastructure.

### C1 — The design and F.1 drop the GitLab "not yet scheduled" qualifier of the sweep
Severity: C
Location: design.md § Testing Strategy "End to end"; design.md § Correctness Properties UB-3; tasks.md § Final F.1
Defect: All three sites say the sweep sends the class delete "for each leftover older than `test/forge/ephemeral.py`
  `LEFTOVER_AGE`". On GitLab, `sweep_leftovers` sends nothing for a leftover whose `marked_for_deletion_on` is set
  (`record.scheduled`). requirements.md § E2E states this ("on GitLab, one not yet scheduled for deletion"), so these
  three sites say less than requirements.md does.
Proposed-edit: At each of the three sites, after "`test/forge/ephemeral.py` `LEFTOVER_AGE`" insert "(on GitLab, one
  not yet scheduled for deletion)".

### D1 — The E2E line's GitLab "handled" clause omits exit 1 and calls a marked project "deleted"
Severity: D
Location: requirements.md § E2E
Defect: `_already_handled` requires `returncode == WRAPPER_API_FAILURE` (exit 1) on GitLab too. Its 400 case is a
  project already marked for deletion, not one already deleted. The parenthetical states exit 1 only for GitHub.
Proposed-edit: Replace "counts one already deleted as handled (GitHub exit 1 with `HTTP 404`; GitLab `answered 404`,
  or `answered 400` with "has already been marked for deletion")" with "counts one already deleted or marked for
  deletion as handled (exit 1 with GitHub's `HTTP 404`, or GitLab's `answered 404` or `answered 400` with "has already
  been marked for deletion")".

CLEAN
