# Test architect: design review, iteration 03 (#182), delta

## Iteration-02 findings

- T13 RESOLVED. The new rule applies on every platform, and every reader applies it:
  - D1 "Usable" now refuses a value "no `/`-separated part of which ends in a space or a period, a `.` or `..` part included".
  - The launcher's `u=` adds `' /' not in v+'/' and './' not in v+'/'`, with no `os.name` condition.
  - D10 adds `case "$ROOT_VALUE/" in *' /'* | *'./'*) ROOT_VALUE="" ;; esac` before the `OS` case.
  - Both resolvers apply D1 ("Every reader"), and D3's message names the rule.

  The tests now cover it:
  - The agreement table adds "a value whose last part ends in a space, one whose last part ends in a period, and one with an inner part ending in a period, each naming an existing directory".
  - The property's values add "one with a part ending in a space or a period".

  I measured this on this host (venv python, Git Bash, `OS=Windows_NT`):
  - **The fixture works on Windows.** `(base / "d ").mkdir()`, `"e."` and `"f./g"` create `d`, `e` and `f/g`. `os.path.isdir` is True for `<base>/d `, `<base>/e.` and `<base>/f./g`, so each row names an existing directory. The launcher's `u` is False for all three.
  - **The rows can fail on Linux.** The same calls create the literal names there (POSIX filenames exclude only `/` and NUL). So in `verify`, a reader that lacks the rule accepts the root and the row fails.
  - **The launcher and the resolvers agree.** The launcher's `u` and the per-part rule a resolver states (`any(p.endswith((' ', '.')) for p in v.split('/'))`) gave the same answer for all 13 values: `<base>/d `, `<base>/e.`, `<base>/f./g`, `<base>/d`, `<base>/`, `<base>/f/../d`, `<base>/./d`, `C:/`, `C:/Windows`, `C:/Windows `, `C:/Windows.`, `C:/Windows./System32`, `C:/Windows /System32`.
  - **The D10 `case` matches.** It empties `C:/Windows `, `C:/Windows.`, `C:/Windows./System32`, `C:/Windows /System32`, `C:/a/../b`, `C:/a/./b` and `/tmp/x `. It keeps `C:/Windows`, `C:/` and `/tmp/x`. `[ -d ]` is false for `C:/Windows ` and `C:/Windows.`, true for `C:/Windows`.
  - **The property catches a missing rule on Windows.** It is agreement over these values, so the local Windows paired run fails when a reader lacks the rule. Before the change, `os.path.isdir` accepted the trailing-space value while Git Bash refused it.
- T14 RESOLVED. The pre-push row adds "no work-tree `.pre-commit-config.yaml` … the stub `pre-commit` got `--config <root>/.pre-commit-config.yaml`". It also adds "a second pre-push row's record names a missing directory: the refusal names the record and no stub ran". `templates/githooks/pre-push` passes `--config "$PRECOMMIT_CONFIG"` before its outage branch, so a test can observe both. The D10 block runs before the venv lookup, so in the refusal row no stub runs.
- T15 RESOLVED. The row now reads "(not configured for the launcher and both resolvers, given the subdirectory; the root for `pre-commit`, which git runs from the top of the work tree)".
- T16 RESOLVED. The row now reads "…, `python_interpreter`, the release marker, the update record and the live-run read follow it".
- T17 RESOLVED. The text now reads "One Hypothesis property, run with `deadline=None`".
- T18 RESOLVED. Step 6 now reads "`core.excludesFile=<an empty file in tmp_path, outside the target>`". The target is `tmp_path/"target"`.

## New findings

None. The rest of the delta adds no criterion and changes no oracle:
- **The glossary** adds "in D1's form".
- **D3's message text.** The payload unusable cases assert the record and the missing directory, not the wording, and the new text still holds `<value>`.
- **The `OS` residual** restates S12, a C finding from the standards lane, so I do not raise it again.
- **The Input-handling sentence** for a root with no dispatcher restates AC-1.1, which the `test_dispatcher.py` row tests.
- **The Operability rollback text** is prose that no criterion covers.

## Coverage

| Criterion | Test(s) | Status |
|---|---|---|
| AC-1.1 | dispatcher (stub in target); agreement; E2E 3 | COVERED |
| AC-1.2 | framework_root; round3; follow; E2E 3 | COVERED |
| AC-1.3 | framework_root; delivery_gates | COVERED |
| AC-1.4 | framework_root (marker, update record); reinject; follow | COVERED |
| AC-1.5 | delivery_gates; reinject; follow; framework_root | COVERED |
| AC-2.1 | payload rows; memory_compile_root (ledger, lessons, map); E2E 4, 5 | COVERED |
| AC-2.2 | github compat; merge_steward; run_checks; memory_compile_root | COVERED |
| AC-2.3 | update_check; update_issue | COVERED |
| AC-2.4 | agreement: venv stubs, `--config` both ways (commit and pre-push), pre-push `run_tests.py` | COVERED |
| AC-3.1 | every payload unusable case (record and missing directory) | COVERED |
| AC-3.2 | agreement: commit and pre-push refusal names record, no stub ran | COVERED |
| AC-3.3 | agreement: launcher exit 1, stderr names record, no stub ran (part-rule rows included); `hooklib.framework_root` | COVERED |
| AC-4.1 | framework_root (patched `lib.framework_root`, eight readers); round3 | COVERED |
| AC-4.2 | counting stand-in in every payload configured case | COVERED |
| AC-4.3 | agreement layout table (part-rule rows, subdirectory per reader) and property (`deadline=None`) | COVERED |
| AC-5.1 | e2e_framework_root 1 to 5 | COVERED |
| AC-5.2 | e2e_framework_root 6 (excludes file outside the target) | COVERED |
| UB-1 | not-configured rows; existing suites | COVERED |
| UB-2 | delivery_gates; dispatcher | COVERED |
| UB-3 | dispatcher (`--local`, `--no-commit`, `--check`, previous-launcher spawn) | COVERED |
| UB-4 | framework_root (`KIRO`) | COVERED |
| UB-5 | agreement pre-push row; `ci_outage_mode.py` unchanged (D11) | COVERED |

22 COVERED, 0 GAP.

Verdict: READY
A=0 B=0 C=0 D=0
