# DevOps / operability review — issue #79, design iteration 1

### B1 — The sweep's delete of another run's `sff-test-*` target is proven by no test that runs the real wrapper
Severity: B
Location: design.md § Correctness Properties, AC-1.4 and UB-3; design.md § Testing Strategy, "End to end"
Defect: AC-1.4's sent cases name only a defaulted target: the origin's `repo`, or the configured `id`. The sweep's
  calls name another run's target. On GitHub it sends `call repos/delete --path owner=bestehorn-sff-test --path
  repo=sff-test-<older run>` from a clone whose origin is this run's `sff-test-<run id>`. On GitLab it sends
  `call tenant-scale#delete-a-project --path id=bestehorn-sff-test/sff-test-<older run>` while this run's project is
  configured. Only `delete_leftover` (`test/forge/ephemeral.py`, `test/forge_gitlab/ephemeral.py`) sends these calls.
  `test/test_forge_support.py` and `test/test_forge_gitlab_support.py` check them only through a recording
  `WrapperRunner` double. The `forge` and `forge-gitlab` jobs reach them only when a leftover older than `LEFTOVER_AGE`
  exists. So a `marker_exception` that also required the target to equal the origin or the configured project would
  pass every case the design lists, and it would refuse every sweep.
Material-because: UB-3 ("the forge suites' teardown and sweep … SHALL CONTINUE TO delete the `sff-test-*`
  repository or project they target") is not protected. This is the regression failure class. A refused sweep exits 2.
  `delete_leftover` raises that as `ForgeCommandError`, and `provision` runs the sweep before the creation. So once any
  run's teardown fails to complete, every later `forge` and `forge-gitlab` job fails at its sweep, and so does the
  `report` verdict that requires both. The leftover stays until someone deletes it by hand.
Proposed-edit: In Correctness Properties AC-1.4, after "send their one `DELETE` and exit 0;", insert: "so do the
  teardown's and the sweep's argv, `call repos/delete --path owner=bestehorn-sff-test --path repo=sff-test-x` and
  `… --path repo=sff-test-y` (origin `bestehorn-sff-test/sff-test-x`), and `call tenant-scale#delete-a-project --path
  id=bestehorn-sff-test/sff-test-x` and `… --path id=bestehorn-sff-test/sff-test-y` (configured
  `bestehorn-sff-test/sff-test-x`);". In Correctness Properties UB-3, replace "and the forge CI jobs (the real delete)"
  with "AC-1.4's teardown and sweep argv run through `main` (the wrapper sends them), and the forge CI jobs (the
  teardown's real delete on every run; the sweep's only when a leftover older than a day exists)". In Testing Strategy,
  "End to end", replace "whose teardown and sweep send the class delete" with "whose teardown sends the class delete on
  every run, and whose sweep sends it when a leftover older than a day exists,".

NOT-CLEAN (0 A, 1 B)
