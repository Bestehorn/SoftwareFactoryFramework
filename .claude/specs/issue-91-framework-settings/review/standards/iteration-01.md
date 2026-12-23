NOT-READY

# Standards review — design iteration 01 — issue #91

### ST-B1 — Two framework-only checks are placed in the shipped suite `src/payload/test/`
Severity: B
Location: design.md § Testing Strategy (`test_framework_settings_readers.py`); § Correctness Properties AC-2.5, AC-2.6 (third bullet); tasks.md T1, T4
Rule: tech-stack.md (shipped code stays Python 3.9-compatible); testing.md rule 1 (`test/` holds the framework's own tests); cross-wrapper decision X1 (`.claude/specs/issue-13-gitlab-wrapper-foundation/review/review-latest.md`: "Shipped suites under `src/payload/test/` stay pytest-only and Python 3.9").
Defect: The AC-2.6 AST scan uses `sys.stdlib_module_names`, which exists only from Python 3.10 (`pyproject.toml` `requires-python = ">=3.9"`). `test_no_reader_opens_an_old_file` reads `src/hooks/hooklib.py`, a path no installed project has. Both sit in `src/payload/test/`, which is laid out like a project and partly copied into projects (`prompts/setup-claude.txt` copies `test_merge_steward.py` and `test_wrapper_delivery.py`).
Material-because: unmaintainable-by-rule tech-stack.md: § Residuals leaves open whether `test_framework_settings*.py` is installed, and an installed copy fails on 3.9 and on the missing `src/hooks/`.
Proposed-edit: § Testing Strategy: replace "`src/payload/test/test_framework_settings_readers.py` (new; AC-7.5)" with "`test/test_framework_settings_readers.py` (new; AC-7.5 and the AC-2.6 import scan; framework-only, CI's Python 3.10, as X1 places `test/test_gitlab_api_properties.py`)". Move the AC-2.5/AC-2.6 bullet "an AST scan finds no import outside `sys.stdlib_module_names` ..." into that module as `test_the_accessor_imports_only_the_standard_library`, and add that name to the mapping row. tasks.md: in T1, move "including the AST scan ..." to that module and add the module to T1's Files and to the wave-1 capture. In T4's Files, replace `src/payload/test/test_framework_settings_readers.py` with `test/test_framework_settings_readers.py`.

### ST-B2 — The spec depends on a research file in `tmp/`
Severity: B
Location: design.md § D10 (the `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` row); § D9 "CI templates"; § Correctness Properties AC-8.1
Rule: file-organization.md rule 4 ("Deleting `tmp/` must never break the solution").
Defect: The D10 row says "every other site the research lists as (a), (a*) or (c)". AC-8.1's oracles are "each (a) section of D10" and "each (a*) section", and D9 cites "the research's note C". The classes are defined only in the gitignored `tmp/issue-91-research-text.md`, and no row of D10's table carries one of these labels.
Material-because: unmaintainable-by-rule file-organization.md: once `tmp/` is cleaned, T7 cannot tell which D10 rows each phrase test covers.
Proposed-edit: D10 row: replace "every other site the research lists as (a), (a*) or (c):" with "every other site that names `config/delivery.json` or `config/gitlab.json`:". AC-8.1: replace "each (a) section of D10" with "each D10 row whose new text tells the agent to run the command", and "each (a*) section" with "each D10 row whose new text names a key and its value". D9: delete "(the research's note C)".

### ST-B3 — `_settings_module` reports a failed load by returning `None`
Severity: B
Location: design.md § D1 "Hooks"; § D9 `delivery_settings` steps 1 and 2
Rule: coding-standards.md rule 5 (no sentinel values for errors); rule 4 (named parameters at call sites).
Defect: "The function returns `None` when the file is absent and when any exception escapes the load", and that `None` is cached, so `None` also signals a failed load. D9 step 1 calls `_settings_module(project_dir)` positionally. D9 step 2 already has the `except Exception:  # noqa: BLE001` where UB-3's fail-open belongs.
Material-because: unmaintainable-by-rule coding-standards.md.
Proposed-edit: D1: replace "The function returns `None` when the file is absent and when any exception escapes the load." with "The function returns `None` when the file is absent; an exception raised by the load propagates. The cache holds loaded modules only." D9 steps 1-2: "`module = _settings_module(project_dir=project_dir)` and `module.read_settings(...)` both run inside one `except Exception:  # noqa: BLE001`, which returns `dict(DELIVERY_DEFAULTS)`. An absent accessor (`None`) returns it too."

### ST-C1 — The accessor's git calls lose the steward's environment isolation
Severity: C
Location: design.md § D7 "The token" step 2; § D6 step 4
Rule: design-principles.md rule 4. Convention: `merge_steward.Git.run` passes `env=isolated_git_env()` (`GIT_LOCAL_ENV`: "Run from a git hook or under another git command, the steward would otherwise read and push a different clone").
Evidence: Today `read_token` runs `check-ignore` through `Git(ROOT, ...)`, so the isolation applies. D9 moves that check to `gitlab_token`, which runs it, and the `--trunk` `cat-file`, with the inherited environment.
Remedy: Move `GIT_LOCAL_ENV` and `isolated_git_env` into `framework_settings`, use them for its git calls, and have `merge_steward` import them. If that counts as new scope, record it as a Residual.

### ST-C2 — Reader call sites write settings keys as literals
Severity: C
Location: design.md § D2 "Defaults"; § D3 "Namespaces"; § D9 hooklib steps 2-3 and the `merge_steward.py` bullets
Rule: coding-standards.md rule 1 (ambiguous: a key passed to the accessor stands for a JSON member path).
Evidence: In hooklib and merge_steward, D9 writes `("delivery",)`, `f"delivery.{name}"` and `prefix="delivery.steward."`. The github_wrapper bullet uses `NAMESPACE_DELIVERY` and `KEY_DELIVERY_HOST`. D1 exports only `NAMESPACES`.
Remedy: Add the namespace, prefix and key constants to D1's exports. D9 uses them in every reader; hooklib reads them from the loaded module.

### ST-C3 — A failed replace leaves the temporary file in `config/` or `credentials/`
Severity: C
Location: design.md § D5 "`set` writes as follows" step 3; § D8 step 5
Rule: file-organization.md rule 4. Precedent: `hooklib.write_json_atomic` ("A failed write removes its temp file (measured on Windows ...)").
Remedy: Append to D5 step 3: "A failed write or replace removes the temporary file, as `hooklib.write_json_atomic` does."

### ST-C4 — The token file's creation does not match the precedent it cites
Severity: C
Location: design.md § D8 step 5
Rule: coding-standards.md rule 8 (`pathlib` for the filesystem).
Evidence: D8 cites `test/forge/ephemeral.py` `CLONE_CREDENTIAL_MODE` as its precedent. That module's `_write_clone_credential` uses `credential.touch(mode=CLONE_CREDENTIAL_MODE, exist_ok=False)`, not `os.open`.
Remedy: Delete the precedent claim, or use `Path.touch(mode=0o600, exist_ok=False)` on the temporary path.

### ST-D1 — The corpus bound covers the Claude rule but not its Kiro twin
Severity: D
Location: design.md § D10 (the `parallel-by-default.md` row); tasks.md T10
Evidence: `prompts/setup-kiro.txt` 8.36 writes the same sentence into always-on steering, which `test_always_on_kiro_steering_within_cap` caps.
Remedy: "the rule's line, and its Kiro twin in `setup-kiro.txt` 8.36, stay no longer than today's".

### ST-D2 — T11's toolchain check leaves out some toolchain paths
Severity: D
Location: tasks.md T11
Evidence: project-specific.md's Toolchain row also names `CLAUDE.md`, `.githooks/`, `.github/workflows/` and `test/test_instruction_corpus_budget.py`.
Remedy: Add these paths to the `git diff origin/main --name-only` list.

NOT-CLEAN (0 A, 3 B)
