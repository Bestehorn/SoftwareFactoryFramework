# DevOps / IaC review — issue #194 design, iteration 02 (delta 01305d8..1def9d2)

## Iteration-01 findings

- C1 (the Windows leg's CRLF checkout of `prompts/setup-kiro.txt`): CLOSED. The end-to-end check's step 5 now reads
  the prompt with `Path.read_text`. In Python 3.10, the version `installer-e2e` sets up, `Path.read_text` has no
  `newline` parameter and passes its parameters to `open()` (docs.python.org/3.10/library/pathlib.html), so the
  default universal newlines apply.
- D1 (the Operability error line): CLOSED. § Operability says "one line per problem on standard error, exit 1; a
  usage error is argparse's, exit 2". This matches `src/payload/scripts/install_mode.py` `main`, which logs every
  entry of `error.details` and returns `EXIT_ERROR`, and `EXIT_USAGE = 2  # argparse's own exit`.
- Both iteration-01 residuals (a refused `set`, `exclude` or `marker` has no stated outcome; no switch back to
  committed) are in § Residuals as ledger rows.

## The delta in this lane

- Where the end-to-end check runs: unchanged. The header still names `test/e2e_installer/e2e_kiro_no_commit.py`,
  which `test/e2e_installer/pytest.ini` collects and which the `installer-e2e` job runs on `ubuntu-latest` and
  `windows-latest` (`fail-fast: false`) through `python scripts/run_tests.py --workers 1 test/e2e_installer
  -o addopts=`. The `report` job gates on it (`.github/workflows/ci.yml`). Step 5 now takes the steering files from
  the prompt and E2E-5 drops a parse check. Neither adds a human step or moves the check out of the job.
- Observability of new failure modes: the only change is D1's restatement. The pre-push guard paragraph added to
  Rule 8 is setup-claude Rule 8's sentence (`prompts/setup-claude.txt`, "The pre-push hook's guard does not cover").
  Its folded text is the same; only the line wrap differs.
- Rollback: unchanged. Reverting the change rolls it back. Nothing reaches a target until a release is tagged and
  promoted.

CLEAN
