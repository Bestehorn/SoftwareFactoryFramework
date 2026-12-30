# Design review — devops — iteration 03 (delta)

Read for this pass: `review/iteration-03-brief.md`, my `review/devops/iteration-02.md`, and
`git diff ce02d58 8ffcafa` of `requirements.md` and `design.md`. I measured on a probe target under the worktree's
`tmp/`, using the project venv (detect-secrets 1.5.0, `detect_secrets/__version__.py` `VERSION`). The probe is
deleted, and `git status --porcelain --untracked-files=all` now prints nothing.

## Iteration-02 findings

B2 (the planted secret's kind) — RESOLVED. In design.md § Test plan, End-to-end, step 1, the target now holds one
`password = <value>` line. Only `KeywordDetector` finds it, and that plugin keeps `BasePlugin.verify`, so it sends no
request. Step 1 cites `detect_secrets/core/usage/filters.py` `parse_args` for this. Measured: `python -m detect_secrets
scan` over an `app.ini` holding `[db]` and a low-entropy `password = <value>` line reported one result, of type
"Secret Keyword", and nothing else. No plugin with its own `verify` matched, so the E2E stays offline.

C5 (the baseline version bound) — RESOLVED. Step 1 now names a `version` "from 1.1.0 on and below the installed one"
in today's shape. The probe ran the D5 argv shape, with no `--no-verify`:
`python -m detect_secrets.pre_commit_hook --baseline reports/secrets.baseline config/app.ini src/mod.py`. It ran on a
copy of a `scan`-written baseline whose entry was marked audited (`is_secret: false`):

| copy's `version` | exit | copy rewritten | `version` after |
|---|---|---|---|
| 1.1.0 | 3 | yes | 1.5.0 |
| 1.4.0 | 3 | yes | 1.5.0 |
| 1.5.0 (equal to the installed one) | 0 | no | 1.5.0 |

- Each exit 3 printed `The baseline file was updated.` and ``Please `git add reports\secrets.baseline` ``, with the
  path as it was passed. Step 4 replaces `\` with `/`, so it reads `reports/secrets.baseline` as it asserts.
- The author's note is correct: an equal version gives exit 0, not 3. `pre_commit_hook.py` `should_update_baseline`
  returns True when the versions differ, and otherwise only when the trimmed results differ from the loaded ones.
- After every run, the tracked `.secrets.baseline` was byte-identical to `git show HEAD:.secrets.baseline` (AC-1.2).
- A hand-written body gave exit 3 at 1.1.0 and at 1.4.0 on this Windows host, with no "new secret" exit 1. The body
  had one `KeywordDetector` entry, `filters_used: []`, a `/`-separated filename and a hash from `hashlib.sha1`.
  `detect_secrets/util/path.py` `convert_local_os_path` maps the filename when the baseline loads.

Correction to my iteration-02 C5 evidence: today's shape at version 1.0.3 also gave exit 3, not "Invalid baseline."
`core/upgrades/v1_1.py` `_add_new_default_filters` extends a `filters_used` that already exists. The `KeyError` comes
only below 1.0.0 (`v1_0.py` `_rename_high_entropy_string_arguments` pops `base64_limit`), or for a body without
`filters_used`. The 1.1.0 bound is enough, and stricter than it has to be. No edit is asked.

C6 (the fixture trips the repository scan) — RESOLVED. Step 1 now computes `hashed_secret` at run time with
`hashlib.sha1`, as `core/potential_secret.py` `PotentialSecret.hash_secret` does. Any source line that still holds a
scanned literal must carry `# pragma: allowlist secret` outside the string. In the probe, the run-time SHA-1 of the
value equalled the `hashed_secret` that `scan` wrote.

## The rest of the delta (CI and operability)

- D5 and Error handling: in the no-commit mode, each detect-secrets command's exit 3 counts as 0, and this happens
  before `run_check` keeps the first non-zero code. Another batch's exit 1 still fails the check, and the committed
  install keeps exit 3 a failure. `test_detect_secrets_scans_a_copy_of_the_target_baseline` covers both cases and is
  listed under UB-2. Nothing changes in CI beyond the tests.
- D2 now leaves hidden tracked files out of the secret-scan list. That adds no job, deploy or runtime surface. The
  Residuals line "no secret scan reads a hidden tracked file" records it, and the scope question belongs to the
  security lane.
- D1 and D6: `run_tests.py` writes its line through a module logger it leaves unconfigured. Measured:
  `python -I -c "import logging; logging.getLogger('run_tests').warning('run_tests: probe line')"` printed
  `run_tests: probe line` bare on standard error. The top-level imports of `run_tests.py` configure no logging. In
  `install_mode.py` and `run_checks.py`, `logging.basicConfig` sits under `if __name__ == "__main__":` or inside
  `main`, so the lazy import of `install_mode` that D1 adds leaves the last-resort handler in place.
- Where the E2E runs: it lives in `src/payload/test`, so the `tests` leg of the `verify` job collects it. That job is
  in `.github/workflows/ci.yml`: `ubuntu-latest`, Python 3.10, `pip install -e ".[dev]"`. The dev extras of
  `pyproject.toml` hold `"bandit[toml]"` and `detect-secrets`, and `bandit[toml]` is what Python 3.10 needs to read
  `-c pyproject.toml`.
- Timeouts: script children are bounded by `CHILD_TIMEOUT_SECONDS`, and git calls by
  `framework_settings.GIT_TIMEOUT_SECONDS`.
- Added by the delta: no job, no dependency, no network call and no manual step. The E2E stays an automated check
  with no human step (`always-test-e2e.md`). § Files still states that no toolchain file changes.

No new A or B finding.

CLEAN

A+B: 0

Verdict: READY
