# DevOps / IaC review — issue #100 design, iteration 01

## Findings

### OPS-B1 — The documented downgrade stops the queue once the new key is set
Severity: B
Location: design.md § Operability ("Turning it off", "A downgrade mid-flight is safe (D8)"); § D8 "Mixed versions"
Defect: Operability advises `delivery.steward.overlap_exempt_paths: []` to turn the exemption off and calls a
downgrade safe, but the previous release's accessor refuses that key as unknown, so after the downgrade every tick and
every delivery verb exits 2 and the steward cannot land the PR that would remove the key.
Evidence: `framework_settings.py` module docstring ("Both new files are validated whole on every read: an unknown
key … is a `SettingsError`") and `_member_problems` ("unknown key"); `merge_steward._read_delivery` turns it into
`ConfigError`, exit 2; the tick runs the default branch's steward and `config/framework.json`
(`templates/ci/github-merge-steward.yml.template`, "Check out the default branch").
Material-because: wrong-behaviour — following the spec's rollback text halts every landing, and only a trunk write
outside the steward recovers it.
Proposed-edit: replace "A downgrade mid-flight is safe (D8)." with "A downgrade mid-flight is safe (D8) when the same
change removes `delivery.steward.overlap_exempt_paths` from `config/framework.json`: an older accessor refuses the key
as unknown (exit 2), and the steward then lands nothing, the PR that would remove it included."

### OPS-B2 — A cancelled solo train on a moved trunk is never judged
Severity: B
Location: design.md § D6 `finish` pseudo-code, the moved-trunk branch; requirements.md AC-3.1
Defect: The branch names only "red or error" and "green", but `_train_states` also yields `cancelled`, so such a solo
train is deleted unjudged, the PR keeps `retried_label`, and a new solo train is built every round with no drop and no
report line.
Evidence: `GitHubAPI.ci_state` and `GitLabAPI.ci_state` return `("cancelled", url)` as a state of its own;
`Steward.land` passes `errored=state in ("error", "cancelled")`; the "AC-3.2 (not run)" row tests a cancelled solo train
only on an unmoved trunk, through `land`.
Material-because: AC-3.1 (a solo train that "could not run its CI to a result" removes the PR from the queue) is not
met for that state, and the extra CI stops being bounded to one retry.
Proposed-edit: replace "else: red or error -> after_red_train(..., solo=True); green -> _end_retry(...)" with "else:
green -> _end_retry(...); any other state (failure, error, cancelled) -> after_red_train(..., solo=True,
errored=state in (error, cancelled))".

### OPS-C1 — D9's "in flight" can be read as "present"
Severity: C
Location: design.md § D9
Defect: Read as "no ordinary batch branch exists", `_landing_due` never treats the solo PR as due in the state where
the solo train and the batch beside it have both finished and no tick has run yet, though that tick would judge both.
The `steward-wake` job and the schedule still tick, so this only delays the landing.
Proposed-edit: replace "and no ordinary batch is in flight" with "and no train of an ordinary batch is still pending".

### OPS-C2 — The forge test spends the test organization's private-repository Actions usage
Severity: C
Location: design.md § D12 "Operator setup it needs"; qa_log.md Q-001; DL-007
Defect: The test's train runs execute in a private repository (`create_ephemeral` refuses a non-private one) on every
`forge` job run, which runs on every pull request and every push to main. GitHub blocks private-repository usage once
the included usage is consumed and no payment method is on file (docs.github.com "GitHub Actions billing"). If that
happens, the trains never run, the test fails and the `report` job fails every PR. Q-001 asks only about the token's
permissions, and DL-007 records runner availability as unverified.
Proposed-edit: in D12 "Operator setup it needs", after "run jobs for its private repositories" add ", within an Actions
usage that every `forge` job run draws on (no payment method: usage is blocked once the included usage is spent)", and
ask about it in the same batch as Q-001.

### OPS-C3 — Part 1 alone is runtime behaviour without its end-to-end run
Severity: C
Location: design.md § D13
Defect: If a release is tagged between part 1 and part 2, the release carries the solo retry and the exemption before
the forge test has ever run (`always-test-e2e.md`). The issue cannot close without part 2, so nothing is lost.
Proposed-edit: add to D13 Part 1: "Until part 2's `forge` job is green, part 1 counts as unit-tested only, and the
issue records it so."

## Concerns checked, clean

- CI load: bounded. D5 and AC-2.3 allow one solo train per round. In serial mode that is two runs in flight, as
  Operability states. Solo trains use the train prefix, so `steward-wake` (`startsWith(github.ref_name,
  'steward/train-')`, GitLab `^steward\/train-`) wakes the steward for them without a template change, at one extra
  tick per solo train.
- Signals: every new state gives one. The retry, solo-passed and drop each post a PR comment; the drop also posts an
  issue comment and returns the issue. D10 adds report lines for the planned, waiting and judged solo train, and a
  refused entry exits 2 naming the key and the entry. The one gap is OPS-B2.
- Interrupted ticks (UB-5): covered. `CULPRIT_MARK`, `SOLO_PASSED_MARK` and the `_landed_upto` path make a repeated
  judgement idempotent. `http_json` treats a DELETE 404 as success, so removing a label twice is harmless.
- Rollback by settings: `[]` restores today's overlap test (AC-1.6). `retry_culprit_once: false` still gives an errored
  train its solo retry, as Operability says. D8's mixed-version claim holds against `finish`: an older steward's push of
  a solo train onto a trunk that moved this tick is refused as a non-fast-forward, so nothing lands. The one gap is
  OPS-B1.
- Forge job: needs no workflow edit. The `forge` job runs `python scripts/run_tests.py --workers 1 test/forge`,
  `test/forge/pytest.ini` collects `forge_*.py`, and `test_forge_suite_layout.py` checks every collected `test_`
  function. `config/toolchain.json` lists `templates/ci/*` as not installed and calls `.github/workflows/ci.yml` "the
  project's own".
- Cleanup: `provision`'s `finally` deletes the repository and the workspace on a pass, a failure or a
  `KeyboardInterrupt`. After a killed job, a later run's sweep deletes the leftover once it is `LEFTOVER_AGE` old, and
  `test_no_leftover_survives_the_sweep` checks that. The age bound keeps the module fixture's second sweep off the
  session repository.
- Token: the needs are verified. Dispatch is Actions write and listing runs is Actions read (docs.github.com
  "Permissions required for fine-grained personal access tokens"). Pushing the workflow file needs Workflows write.
- Two parts: each is green on its own. Part 1 touches no forge or layout test, and `test_framework_settings_texts.py`
  pins only §1, §2, §5 and §6 of `delivery.md`, not §3 or §4. Part 2 changes `docs/forge-suite.md` and
  `TOKEN_PERMISSIONS` together.
- E2E: a pipeline job. The `forge` job runs on `pull_request` and on push to `main`, and the `report` job fails without
  it. No step needs a person; the token change is one-time setup.

NOT-CLEAN (0 A, 2 B)

A: 0, B: 2, C: 3, D: 0
Verdict: NOT-READY
