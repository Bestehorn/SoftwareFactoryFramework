# Security review — design iteration 02 (delta) — issue #180

## Iteration-01 findings

- B1 — RESOLVED. D5 now leaves every tracked file named `.secrets.baseline` out of the file list, which is what the
  committed run's `is_baseline_file` does (`os.path.basename(filename) == _get_baseline_filename()`, so it matches at
  any depth), and the test and the Glossary say the same. I re-ran the probe with the venv's detect-secrets, using a
  copy of this repository's baseline under `tmp/` (removed afterwards). It scanned 3654 tracked files not named
  `.secrets.baseline`, in batches of 150, with `--baseline tmp/.../secrets.baseline`, and every batch exited 0. In
  iteration 01 the same copy gave exit 1 with 12 findings.
- C1 to C6 — all six are now in requirements.md § Residuals. C5 is also covered by the exit-3 rule.
- The exit-3 rule, for a single invocation: no. `pre_commit_hook.py` `main` returns 1 when `new_secrets` is
  non-empty, before `should_update_baseline` runs. 3 is returned only after that, and `trim` only drops or re-lines
  entries, so it adds none. Across batches, yes: see B2.

### B2 — A batched secret scan keeps the first batch's exit 3, so the 3-as-0 rule can pass a later batch's new secret
Severity: B
Location: design.md § D5 "The baseline copy (DL-010)"; § Error handling (the exit-3 row); § Test plan
`test_detect_secrets_scans_a_copy_of_the_target_baseline`
Defect: `run_check` runs a batched check as several commands and keeps the first non-zero exit code
(`code = code or command_code`). The design places the 3-as-0 rule in two places that disagree. D5 applies it to
each command ("a command's exit 3"). The error row applies it to the whole check ("the detect-secrets check
passes"). No test runs a batched scan. If the rule is applied to the whole check, commands that answer 3 and then 1
give code 3, and the check prints PASS.
Evidence:
- `src/payload/scripts/run_checks.py` `run_check`, `invocations`, `batches` (`MAX_COMMAND_LINE_CHARS`).
- `detect_secrets/pre_commit_hook.py` `should_update_baseline` returns True whenever `baseline_version != VERSION`.
  So the first batch that finds no new secret exits 3 when the baseline comes from a different version. The e2e
  target is built that way, and D8 installs `detect-secrets` with no pinned version.
- Probe (venv detect-secrets, files under `tmp/`, removed afterwards). Batch 1, an audited file with baseline
  `version` 1.0.0, exits 3 ("The baseline file was updated."). Batch 2, a file with a new secret, exits 1
  ("Secret Keyword", `b.ini:2`). `code or` over the two gives 3. The same two files in one command exit 1.
Material-because: security — when a target's tracked-file list needs more than one command, a new secret outside the
first batch passes the target's secret scan, which contradicts AC-2.1.
Proposed-edit:
- D5: replace "in the no-commit mode the detect-secrets check takes a command's exit 3 as 0" with "in the no-commit
  mode `run_check` takes each detect-secrets command's exit 3 as 0 before it keeps the first non-zero exit code, so
  another command's exit 1 still fails the check".
- Error handling: the row reads "a detect-secrets command exited 3, having found no new secret | that command counts
  as exit 0; any other command's non-zero exit still fails the check (D5) | —".
- `test_detect_secrets_scans_a_copy_of_the_target_baseline`: append "; a batched run whose commands answer 3 then 1
  gives a FAIL with exit 1".

### B3 — An empty `.bandit` `exclude` puts an empty entry first in `-x`, and bandit then scans no file
Severity: B
Location: design.md § D3 (the `.bandit` sentence; the bandit row); § D5 (the `bandit` row)
Defect: for `exclude =`, `configparser` returns the empty string, and "where that read yields one" lets that value
through. Joining it before H(BANDIT_PATHS) gives `-x ,scripts/...`. bandit keeps the empty entry
(`bandit/core/manager.py` `discover_files`, `excluded_paths.split(",")`). It then drops every file that contains an
entry (`_is_file_included`, `any(x in path ...)`), and every path contains the empty string.
Evidence:
- Probe: bandit 1.9.4 in the venv; a `.bandit` holding `[bandit]` and `exclude =`; one file under `scripts/` with
  three findings; files under `tmp/`, removed afterwards. `configparser` gives `''`.
- `--ini .bandit -r scripts` exits 1 with 3 issues.
- Adding `-x ,scripts/run_tests.py` exits 0 with "No issues identified." and "Total lines of code: 0".
- Adding `-x scripts/run_tests.py` exits 1.
- bandit on its own ignores an empty ini value (`bandit/cli/main.py` `_log_option_source`:
  `ini_val if ini_val else arg_val`), so only the composed list causes this.
Material-because: security — the target configures bandit, yet its bandit half judges none of the target's source and
prints PASS (contradicts AC-2.1).
Proposed-edit:
- D3: replace "where that read yields one" with "where that read yields a non-empty value, as bandit takes it
  (`bandit/cli/main.py` `_log_option_source`)".
- D5 bandit row: `[-x <the .bandit exclude where not empty, then H(BANDIT_PATHS), comma-joined>]`.
- `test_target_halves_take_the_target_configuration`: append "; a `.bandit` whose `exclude` is empty gives a `-x`
  list of the hidden paths alone".

## New text checked, no finding

- mypy `--exclude=^<h>/?$`. D4 escapes `<h>` as a regular expression, mypy applies each pattern with
  `re.search(exclude, subpath_str)` and no flags (`mypy/modulefinder.py` `matches_exclude`), and D2 already refuses
  `*`, `?`, `[` and `\`. A `.`, `+` or `(` in a path therefore matches only itself, and the `^`/`$` anchors stop the
  pattern matching a longer path. The token is `--opt=value`, so it is never read as an option. Only someone who can
  already write `.git/hooks` can write the exclude file, so this crosses no trust boundary.
- The `.bandit` read. bandit reads the file with the default `configparser.ConfigParser()` (`bandit/core/utils.py`
  `parse_ini_file`), the same reader D3 names. When the value is not empty, putting it first gives the same entries
  bandit reads itself. Apart from B3, the order adds no exclusion.
- The e2e child environment. `child_environment()` (`test_framework_update_check_e2e.py`) removes `GIT_*`, the
  project-dir variables and `PYTHONPATH`. It is passed as `env=`, `os.environ` is never changed, and the child runs
  this repository's own copies. The fixture secret has a precedent: `test_run_checks.py` already carries
  `pragma: allowlist secret`.

NOT-CLEAN (0 A, 2 B)

Verdict: NOT-READY (A+B = 2)
