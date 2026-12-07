# DevOps / operability review — issue #79 VERIFY, pass 01 (implemented diff 3186d59..9d184dd)

Checked and found to hold, with no finding:
- The teardown and the sweep still delete under the marker. Both `ephemeral.py` files are unchanged in the diff.
  `SubprocessWrapperRunner.run` (both forges) starts `sys.executable -X <TEST_MARKER_OPTION> <PRODUCT_WRAPPER> ...`.
  `TEST_MARKER_OPTION` and `EPHEMERAL_REPOSITORY_PREFIX` / `EPHEMERAL_PROJECT_PREFIX` are still attributes of each
  entry script, now imported from `commands/_common.py`. `test_forge_support.py` and `test_forge_gitlab_support.py`
  read them and pass in `evidence/green/wave-1-neighbours.txt` (1443 passed).
- GitHub path: `cmd_call` → `path_values` (a given `--path repo=` wins over the origin's) → `refuse_destructive`.
  `repos/delete` has an empty `members`, so it reaches `marker_exception`, which reads `sys._xoptions` and checks that
  `repo` starts with `sff-test-`.
- GitLab path: `prepare_call` → `call_values` → `refuse_destructive`. `tenant-scale#delete-a-project` is
  `/projects/:id`, so `takes_project` holds. It has no `positional_names`, so `id` stays the given text, and
  `is_ephemeral_project` holds for `bestehorn-sff-test/sff-test-*`.
- Traced in the worktree's own code. A real `register` parser parsed the exact argv of `_deletion_arguments`,
  `list_group_projects`/`sweep_leftovers`, `read_test_group` and `_creation_arguments`. The calls ran against a
  transport that raises on first use:
  - Under `-X sff_test_marker`: the teardown delete, the sweep listing, a sweep delete of another run's `sff-test-*`
    target and the creation all reached the transport on both forges. GitLab's group read did too.
  - Without the marker: both deletes exited 2 with `call refuses the GitHub operation "repos/delete": it deletes the
    repository; no subcommand sends it` and the GitLab equivalent. The listings, the group read and the creation were
    still sent.
- No other caller is broken. In `test/forge/` and `test/forge_gitlab/`, the only `call` of a `DESTRUCTIVE_OPERATIONS`
  ID is the teardown and sweep delete. `repos/create-in-org` with `-F private=true` and `tenant-scale#create-a-project`
  with `-f visibility=private` are not in the table. No CI workflow, template or script invokes a class ID through
  `call`. The subcommands do not call `refuse_destructive`, which only the two `call.py` modules call.
- No CI file changed. `git diff --name-only 3186d59 9d184dd -- .github templates scripts config .githooks
  pyproject.toml ruff.toml .pre-commit-config.yaml` printed nothing.
- CI collects the new modules. The `verify` leg `tests` runs `scripts/run_checks.py --group tests` →
  `scripts/run_tests.py --workers auto --coverage --junitxml ...` with no path, so pytest uses `testpaths`, which
  includes `src/payload/test` (`pyproject.toml`). No `conftest.py` has `collect_ignore` or `pytest_ignore_collect`.
  `run_tests.py --collect-only` collected 116 tests from `test_github_api_call_destructive.py` and
  `test_gitlab_api_call_destructive.py`.
- Operability "Not applicable" holds. Nothing is deployed and no infrastructure is touched. The installed toolchain
  changes only at promotion, and a revert restores the base.

### C1 — The end-to-end verdict does not exist yet (risk, nothing to edit)
Severity: C
Location: tasks.md § Final F.1
Defect: 9d184dd is on no remote branch (`git branch -r --contains 9d184dd` printed nothing), so neither `forge` nor
  `forge-gitlab` has run the new gate against github.com or gitlab.com. The base 3186d59's run 47454834647
  (`completed success`, push to `main`) shows that both forge jobs and their secrets work, since `report` fails
  unless both succeed. READY in this lane covers the diff and the local trace only.
Proposed-edit: none to the artefacts. The conductor ticks F.1 only from a green `forge` and `forge-gitlab` on the
  PR's head SHA, quoted through the wrapper.

Counts: 0 A, 0 B, 1 C, 0 D.

CLEAN
