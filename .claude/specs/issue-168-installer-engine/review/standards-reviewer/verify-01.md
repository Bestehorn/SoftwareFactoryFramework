# Standards review — VERIFY 01 (origin/main...60fb688, issue #168)

Checked, no finding: `ruff check` and `ruff format --check` pass on the 34 changed Python files; `mypy src` reports
"Success: no issues found in 317 source files"; `run_tests.py` on `test/test_layout.py`,
`test/test_framework_install_{layout,texts,ci_job}.py`, `test/test_forge_suite_layout.py` and
`src/payload/test/test_framework_installer_{layout,paths}.py`: 110 passed. An AST scan of the engine, its tests, the
fixtures and the e2e module found no call to a function of the diff with a positional argument; the other positional
calls go to positional-only builtins (`bytes.replace`, `str.join`, `dict.get`, `hasher.update`), argparse flag names,
and one `str.split` (D1). JSON members are read through `FIELD_*`/`KEY_*` constants in the engine and the tests.
`InstallerError(message, details=None)` is the one base of the five kinds. Imports are absolute, and the entry
script uses the `sys.path` bootstrap of `framework_update_check.py`, `github_wrapper.py` and `merge_steward.py`.
Reasons go through `logging` and results through `sys.stdout.write`, which is how `framework_settings.py` and
`framework_update_check.py` write theirs. File work is `pathlib` (`os.chmod` and `os.fsdecode` are not `os.path`).
Only child-process mappings are built, and no environment variable is set. Shipped code has no third-party import,
and the suites' `hypothesis` is declared in `pyproject.toml`. `.github/workflows/ci.yml` is the project's own file
(`config/toolchain.json` `not_installed` `templates/ci/*`), not toolchain. No commit, branch or added text
attributes the work to a tool: the one hit, `CLAUDE_IDENTICAL`, quotes `prompts/setup-claude.txt`.

### B1 — The entry script's USAGE omits `plan` and `apply` and says exit 22 belongs to `install` alone
Severity: B
Location: src/payload/scripts/framework_install.py § module docstring (USAGE, "Exit status")
Defect: The docstring lists only `install`, `verify` and `status` and says "22 refused (install)". But
`cli.build_parser` adds `plan` and `apply`, `UpdateCommand.refusals` gives both exit 22 (their no-lock case included,
DL-010), and design D10 states "22 refused (`install`, `plan`, `apply`, including their no-lock and bad-tag cases)".
Wave 6 (69dd20f) updated `cli.py` for the two verbs but left `framework_install.py` as wave 5 (09407fc) wrote it
(`git diff 09407fc 69dd20f --stat` lists only `cli.py`).
Material-because: unmaintainable-by-rule post-activity.md (item 4, an unflagged deviation between docs and
implementation). An installed script's docstring is the copy of its call contract that every project gets, as
`framework_update_check.py`'s USAGE and "THE CALL CONTRACT" are, and `prompts/update.txt` steps 4 and 5 send the update
run to the two verbs this one leaves out.
Proposed-edit: after the `install` entry of USAGE insert
"  python scripts/framework_install.py plan --release TAG [--source SOURCE]
      prints each path an update of this project to TAG replaces, adds, removes or leaves to the merge: the category,
      a TAB and the path; writes nothing outside the bare cache
  python scripts/framework_install.py apply --release TAG [--source SOURCE]
      on a framework-update-* branch with a clean working tree, writes the plan's files and the lock; commits nothing"
and replace "21 no lock (verify, status), 22 refused (install)." with "21 no lock (verify, status), 22 refused
(install, plan, apply, their no-lock and bad-tag cases included)."

### C1 — The engine repeats the same private helpers in several modules
Severity: C
Location: src/payload/scripts/framework_installer/ § `git._reason`, `paths._reason`, `project._reason`, `lock._read`;
`layout._document`/`lock._document`, `_check_format`, `_raise_if_any`
Defect: `_reason(*, error)` is defined three times with one body and written out inline a fourth time in
`lock._read`. The two `_document` and the two `_check_format` differ only in the exception class, the message prefix
and the CR LF reading. coding-standards.md rule 10 asks for reusable units. But `framework_settings._reason` and
`framework_update_check._reason` show that this codebase keeps such helpers per module, so this is not a violation.
Proposed-edit: none required. If these modules are edited, add one `os_reason(*, error)` to `errors.py` and call it
from all four sites.

### C2 — Three commit subjects are longer than 72 characters
Severity: C
Location: branch issue-168-installer-engine § commits 0e57deb, 652ecb8, 9b1fce7
Defect: no-ai-attribution.md asks for commit subjects of at most 72 characters. `git log --format=%s` measures these
three at 86, 75 and 73. PRs land as merge commits here (#189, #165), so these subjects reach main. The branch is
already pushed (HEAD equals `origin/issue-168-installer-engine`), so rewording them needs a force-push
(continuous-work.md exception 1). main already has 32 of its last 300 non-merge subjects over 72.
Proposed-edit: none on the pushed branch; keep later subjects to 72 characters or fewer.

### C3 — Residual: the promoting branch must name the new product tests under `not_installed`
Severity: C
Location: src/payload/test/test_framework_installer_*.py, framework_installer_fixtures.py § scripts/toolchain_manifest.py
`LAYOUT`
Defect: `LAYOUT` maps `src/payload/` to the project root. So when the release that carries this change is promoted,
these files are listed as installed `test/...` toolchain files unless `not_installed` names them. `not_installed`
already names `src/payload/test/test_framework_settings*.py` and `test_framework_update_check*.py` for the same
reason ("the product suite runs it on every change"). `config/toolchain.json` changes only at promotion, so this
belongs to that `framework-update-*` branch and not to this diff.
Proposed-edit: none in this change.

### D1 — One `str.split` passes its separator positionally
Severity: D
Location: src/payload/scripts/framework_installer/layout.py § `_components`
Defect: `trimmed.split(PATH_SEPARATOR)`, while the rest of the diff writes `split(sep=...)` (`paths.checked_path`,
`checksums._lines`). Neighbouring scripts split positionally (`github_api/registry.py`, `run_tests.py`), so this is
about consistency only.
Proposed-edit: `return trimmed.split(sep=PATH_SEPARATOR)`.

Verdict: FINDINGS (A=0, B=1)
