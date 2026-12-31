# Security review — design iteration 01 — issue #180

### B1 — The baseline copy switches off detect-secrets' baseline-file filter, so the target's `.secrets.baseline` fails its own scan
Severity: B
Location: design.md § D5 (the `detect-secrets` row; "The baseline copy (DL-005)"); requirements.md § Glossary "Target's source"; AC-2.1
Defect: the hook stores the `--baseline` argument verbatim as the `is_baseline_file` filter's `filename`, and that filter only drops a scanned file whose basename equals the stored value. With `--baseline R/secrets.baseline`, the tracked `.secrets.baseline` in `<tracked files>` is therefore scanned, and every `hashed_secret` line in it is reported as a new secret.
Evidence: `detect_secrets/settings.py` `configure_settings_from_baseline` (`filters['detect_secrets.filters.common.is_baseline_file'] = {'filename': filename}`); `detect_secrets/filters/common.py` `is_baseline_file` (`os.path.basename(filename) == _get_baseline_filename()`). Run on this repository's baseline, with the copy under `tmp/` removed afterwards: `pre_commit_hook --baseline tmp/probe-baseline-copy/secrets.baseline .secrets.baseline` exits 1 with 12 findings ("Hex High Entropy String" and "Secret Keyword" at six lines, `.secrets.baseline:140` to `:177`). `--baseline .secrets.baseline .secrets.baseline` exits 0. No planned test catches it: the unit tests record argv, and the end-to-end target has no baseline.
Material-because: security — in the no-commit mode the target's only configured secret gate fails on every run wherever its baseline lists an audited result, so it can never pass and stops working as a gate; it also contradicts AC-2.1, since the target's own scan configuration leaves that file out.
Proposed-edit: in D5's row replace `<tracked files>` with `<tracked files other than .secrets.baseline>`. Append to the DL-005 bullet: "The hook's baseline-file filter matches only the path `--baseline` names (`detect_secrets/settings.py` `configure_settings_from_baseline`, `filters/common.py` `is_baseline_file`), so the file list leaves out the tracked `.secrets.baseline`, as that filter does in today's scan." In `test_detect_secrets_scans_a_copy_of_the_target_baseline` add "and the file list holds no `.secrets.baseline`". In the Glossary replace "the tracked files for the secret scan" with "the tracked files other than `.secrets.baseline` for the secret scan".

### C1 — D2 neither keeps a hidden path inside the clone nor keeps bandit's list separator out of it
Severity: C
Location: design.md § D2 (third bullet); § Security considerations (second bullet)
Defect: D2 refuses only `*`, `?`, `[` and `\`, and "under `clone.root`" is not defined on the resolved path. The line `/src/../..` passes D2, and H(P) takes it because its first part is `src`. F(P) then holds every `.py` file below the clone's parent, which the framework halves judge, and bandit writes snippets of those files to `reports/bandit-framework.txt`. A symbolic link reaches outside the clone the same way. A `,` splits bandit's `-x` value (`bandit/core/manager.py` `discover_files`, `excluded_paths.split(",")`), so an existing file `scripts/a,src` drops all of `src` from the target's bandit half. No trust boundary is crossed: `.git/info/exclude` can only be written by someone who can already write `.git/hooks`, and Rule 8 writes none of these forms.
Proposed-edit: D2's third bullet reads: "it drops the leading `/` and one trailing `/`, and keeps the rest where it is not empty, holds no `,`, and names an existing file or directory whose resolved path lies below the resolved `clone.root`;". In § Security considerations, end the second bullet with "and none names a path outside the clone (D2)".

### C2 — bandit also matches every `-x` entry as a substring of a path
Severity: C
Location: design.md § D5 (the `bandit` row; the target-halves bullet)
Defect: `bandit/core/manager.py` `_is_file_included` drops a file when any `-x` entry is a substring of its path (`any(x in path for x in excluded_path_strings)`). On Linux and macOS the hidden `scripts/run_tests.py` therefore also drops a target file such as `src/pkg/scripts/run_tests.py` from the target's bandit half, and no half scans that file.
Proposed-edit: add to requirements.md § Residuals: "bandit's `-x` also drops a target file whose path contains a hidden path (`bandit/core/manager.py` `_is_file_included`): a findings-ledger row."

### C3 — A security check's note reads as a plain PASS in the summary block
Severity: C
Location: design.md § D5 "Notes"; requirements.md AC-2.2, § Residuals
Defect: a note is a passing `PY -c print(...)`, and `run_checks.py` `emit_summary` prints `[PASS] security/bandit  exit 0` for it, the same in `--summary-from`. The note's text appears only in the run log. Most targets have no `[tool.bandit]` or `.bandit`, and Rule 8 skips `.secrets.baseline` (#179), so a typical summary shows both security checks as PASS while neither judged the target's source. DL-001 and AC-2.2 settle pass-with-note, so naming the note in the summary would be new scope.
Proposed-edit: add to requirements.md § Residuals: "A note passes as `[PASS]` in the summary block and in `--summary-from`, so a security check that judged none of the target's source reads like one that judged it: a findings-ledger row."

### C4 — With a root record, every worktree of the clone shares one baseline copy
Severity: C
Location: design.md § D5 "The baseline copy (DL-005)", § D7; requirements.md AC-5.1
Defect: the root record lives in the git common directory that linked worktrees share (`framework_settings.py` docstring, THE FRAMEWORK ROOT), so `R/secrets.baseline` is the same file for every worktree. Two concurrent runs replace each other's copy between the copy and the hook, so one worktree's scan can run against the other branch's allow-list.
Proposed-edit: D5 and D7: "copies `.secrets.baseline` to the checkout's `reports/secrets.baseline`", which Rule 8's `/reports/` hides in every worktree. AC-5.1: "... and the bandit reports under the framework root's `reports/`, and the secret scan's baseline copy under the checkout's `reports/`".

### C5 — An exit 3 on the copy fails the check on every run
Severity: C
Location: design.md § D5 "The baseline copy (DL-005)"
Defect: when line numbers drift and no secret is new, the hook rewrites the copy and exits 3 (`detect_secrets/pre_commit_hook.py` `main`, `should_update_baseline`). The check fails, and the next run copies the stale tracked baseline again. The hook's message then says `git add` for the copy, a hidden file. D5 cites the exit 3 only to show that the tracked file is not written.
Proposed-edit: append to the DL-005 bullet: "An exit 3 fails the check on every run until the target's tracked baseline is updated; the hook's `git add` line names the copy, not the file to update."

### C6 — Every git failure falls back to the committed install
Severity: C
Location: design.md § D1 step 2, § Error handling (the `NotAGitRepositoryError` row); requirements.md AC-6.3; DL-008
Defect: `framework_update_check.common_git_dir` raises the error that `Clone.at` turns into `NotAGitRepositoryError` for more than "not a git repository": a timeout at `GIT_TIMEOUT_SECONDS`, a git that cannot start, and any non-zero exit, including a `safe.directory` refusal. A no-commit clone whose git fails therefore runs the committed lines: `ruff check` without `--no-fix`, which writes tracked files where the target sets `fix = true`, and the framework's coverage gate. DL-008 rejects that outcome for a malformed record, and AC-6.3 only covers the case where git names no clone.
Proposed-edit: D1 step 2 and the Error-handling row: "A `NotAGitRepositoryError` where the root holds no `.git` entry is the committed install, with one line on standard error; where it holds one, the error refuses the run as a `ModeRecordError` does."

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
