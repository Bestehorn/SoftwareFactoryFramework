# DevOps / operability review — issue #79, design iteration 2 (delta)

B1 of iteration 1 (B-SWEEP) is resolved. Design § Correctness Properties AC-1.4 now sends four argv in process under
the marker. Two are the teardown's, the GitHub `--path repo=sff-test-x` and the GitLab `--path
id=bestehorn-sff-test/sff-test-x`. The other two are the sweep's, `--path repo=sff-test-y` and `--path
id=bestehorn-sff-test/sff-test-y`, against the origin or configured project `bestehorn-sff-test/sff-test-x`. These are
the argv the forge suites send. `test/forge/ephemeral.py` `_deletion_arguments` builds `call repos/delete --path
owner=<owner> --path repo=<name>`, and `delete_ephemeral` and `delete_leftover` both use it. `test/forge_gitlab/ephemeral.py`
`_deletion_arguments` builds `call tenant-scale#delete-a-project --path id=<namespace>/<path>`, always a full path and
never a number. A `marker_exception` that tied the target to the origin or to the configured project would now fail
the `sff-test-y` cases. UB-3 names those cases, and D3's "The exception judges only the target" matches the D3 target
rules. `is_ephemeral_project` in `gitlab_wrapper._is_ephemeral_project` is a non-empty namespace plus a name starting
`sff-test-`. It accepts `bestehorn-sff-test/sff-test-y` and refuses `bestehorn-sff-test/other` and `12345`.

The delta changes nothing in CI or in what the forge jobs do. `.github/workflows/ci.yml` is not in § Files, and the
`forge` and `forge-gitlab` commands, `run_tests.py --workers 1 test/forge` and `… test/forge_gitlab`, are the ones
the E2E line cites. The AC-5.2 map tests go into `test/test_github_wrapper_contract.py` and
`test/test_gitlab_wrapper_contract.py`, which already exist under the `test` testpath (`pyproject.toml`). D3 moves
`PROJECT_PATH_SEPARATOR` into `gitlab_api/commands/_common.py`, and nothing the forge suites read breaks. The wrapper
still imports `EPHEMERAL_PROJECT_PREFIX` and keeps `_is_ephemeral_project` bound as module attributes, which are what
`test/test_forge_gitlab_support.py` `PRODUCT_SYMBOLS` and `test/forge_gitlab/ephemeral.py` `_ephemeral_prefix` read.
`test/forge_gitlab/ephemeral.py` and `forge_fixture.py` define their own `PROJECT_PATH_SEPARATOR`. No forge module
other than the two `ephemeral.py` files calls a record of D1's table: their `call` IDs are reads, plus
`reactions/create-for-issue`, `issues/create-label` and `plan#add-an-emoji-reaction-to-a-resource`.

### C1 — The E2E line overstates when the delete runs and when it fails the job
Severity: C
Location: requirements.md § E2E; design.md § Testing Strategy "End to end" and § Correctness Properties UB-3
Defect: "Their teardown sends the class delete … on every run" is not exact. `delete_ephemeral` sends it only when
  the creation succeeded (`created is None` sends nothing). "Either fails the job when the delete exits other than 0"
  is not exact for the sweep either. `delete_leftover` counts exit 1 with `HTTP 404` (GitHub) as deleted. It counts
  `answered 404`, or `answered 400` with `has already been marked for deletion` (GitLab `_already_handled`), as
  handled. On GitLab the sweep also sends nothing for a leftover already scheduled for deletion. The claim the
  evidence rests on still holds: a class refusal exits 2, and neither path tolerates exit 2.
Proposed-edit: In requirements.md § E2E, replace "Their teardown sends the class delete through the marker exception
  on every run, and their sweep sends it only when a leftover older than a day exists; either fails the job when the
  delete exits other than 0." with "Their teardown sends the class delete through the marker exception whenever the
  run created its repository or project, and their sweep sends it for each leftover older than a day; a refusal
  (exit 2) fails the job on either path." In design.md "End to end" and UB-3, replace "on every run" with "whenever
  the run created one".

CLEAN
