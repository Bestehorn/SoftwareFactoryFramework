# Best-practice review — issue #180 design, iteration 02 (delta)

No documentation MCP server covers these tools. Sources: the venv's packages (ruff 0.17.8, bandit 1.9.4,
detect-secrets 1.5.0, mypy 2.5.0, Python 3.14.2, Windows) and official docs (2026-12-30). Each case was reproduced in a
scratch repository under `tmp/`, since deleted.

## Iteration-01 findings

- **A1 RESOLVED.** With `.secrets.baseline` left out of the list, an audited copy reports no secret: exit 3 (copy
  version `1.4.0`) or 0 (copy version `1.5.0`). With it in the list, exit 1 at `.secrets.baseline`.
- **A2 RESOLVED** for a non-empty `exclude`: `-x src/vendored,<H>` and `-x src/vendored,src/other,<H>` keep the
  `.bandit` exclusions and the hidden ones, and the value is the one `configparser` gives (`utils.py` `parse_ini_file`).
  `-c pyproject.toml` `exclude_dirs` plus `-x <H>` keeps both (`manager.py` `discover_files`). The empty value is B2.
- **A3 RESOLVED.** `--no-fix --no-fix-only` with `fix-only`, `fix`, or both set: F401 reported, file byte-identical.
- **B1 RESOLVED.** The hook returns 3 only after its `new_secrets` check passed (`pre_commit_hook.py` `main`). Two
  runs on a replaced copy each exit 3. A new unaudited tracked secret exits 1. The tracked baseline is unchanged
  (`git diff --exit-code` 0).
- Other new claims hold. `--exclude=^<h>/?$` drops `src/aws_config.py` and `src/hidden_dir/`. The config's `exclude`
  still applies (`matches_exclude`: `relpath(...).replace(os.sep, "/")`, which is the identity on POSIX; ini and toml
  `exclude` are lists the `append` action extends). An absolute `--baseline` exits 3. `lint.select` then
  `lint.ignore` reports PLR0913, and the reverse order passes (DL-012).

## New findings

### B1 — mypy's `--exclude` does not stop it judging a hidden module the target imports
Severity: B
Location: design.md § D4 (the mypy bullet), § D5 (the `mypy` row)
Defect: `--exclude` only limits directory discovery: "`--exclude` does not affect mypy's discovery of files via import
  following" (mypy.readthedocs.io/en/stable/command_line.html, `--exclude`). The framework's design has an AWS
  target's code import `src/aws_config.py` ("Profiles are resolved through `src/aws_config.py`",
  `prompts/setup-claude.txt`). Reproduced: `[tool.mypy] disallow_any_expr = true`, `src/app.py` doing
  `import aws_config`, and the shipped `src/payload/src/aws_config.py` copied to `src/`. Then
  `mypy src --exclude=^src/aws_config\.py/?$` reports 7 errors in `src\aws_config.py` ("checked 1 source file"). With
  `--follow-imports=silent` added, only `src/app.py`'s own error is reported.
Material-because: AC-2.3 — the mypy target half judges a framework file wherever the target imports it.
Proposed-edit: write the D5 row as `PY -m mypy src [--exclude=^<h>/?$ … --follow-imports=silent]`, with the flag
  present exactly when H((`src`,)) is non-empty. Add to D4's mypy bullet: "mypy still follows an import into an
  excluded file (mypy command-line docs, `--exclude`), so the half also passes `--follow-imports=silent`, which reports
  no error in a module that is not a discovered source; every target module under `src` is one". Have
  `test_target_halves_exclude_every_hidden_path_under_their_paths` assert the flag. (Removal alternative: a Residuals
  line "a hidden module under `src` that the target imports is still judged by mypy". This leaves AC-2.3 unmet for that
  case, which is the conductor's call.)

### B2 — An empty `.bandit` `exclude` opens the `-x` list with an empty entry, and bandit then scans nothing
Severity: B
Location: design.md § D3 (the sentence "A `.bandit` file's `exclude` is … where that read yields one"), § D5 (the
  `bandit` row)
Defect: `configparser` gives `''` for `exclude =`, and D3 takes any value the read gives. `-x ,<H>` then holds an
  empty entry, and `_is_file_included` drops every path for which `any(x in path for x in excluded_path_strings)` is
  true, which `"" in path` always is (`bandit/core/manager.py`). Bandit alone treats the empty value as unset
  (`cli/main.py` `_log_option_source`: `ini_val if ini_val else arg_val`). Reproduced: `--ini .bandit -r src scripts`
  reports all seven seeded files. `-x ,src/hidden.py,src/hidden_dir,scripts/hidden_s.py` reports none.
Material-because: security — the bandit target half scans no file and passes.
Proposed-edit: in D3 replace "where that read yields one" with "where that read yields a non-empty value (bandit takes
  an empty `exclude` as unset, `cli/main.py` `_log_option_source`, and an empty `-x` entry excludes every file,
  `core/manager.py` `_is_file_included`)". In `test_target_halves_take_the_target_configuration`, the `.bandit` cases
  include `exclude =`, whose `-x` list is H(`BANDIT_PATHS`) alone.

### B3 — `bandit[toml]` unquoted fails in zsh, the default macOS shell
Severity: B
Location: design.md § D8 (the `PIP_PACKAGES` bullet; the Part 4 row's `python -m pip install … bandit[toml] …`)
Defect: in zsh, `bandit[toml]` is a glob pattern. NOMATCH is on in zsh mode: "If a pattern for filename generation has
  no matches, print an error, instead of leaving it unchanged in the argument list"
  (zsh.sourceforge.io/Doc/Release/Options.html). zsh is "the default shell for all newly created user accounts,
  starting with macOS 10.15" (support.apple.com/en-us/102360). So the command stops before pip runs. The packaging
  guide quotes every extra ('SomePackage[PDF]' / "SomePackage[PDF]",
  packaging.python.org/en/latest/tutorials/installing-packages/, "Installing extras"), as Part 4 already writes
  `pip install -e ".[dev,cdk]"`. (zsh is not on this host, so this case was not run.)
Material-because: AC-7.2 and AC-7.1 — on macOS the Part 4 row installs no tool, and the SKIP reason's command fails
  when it is run as printed.
Proposed-edit: in the Part 4 row write `python -m pip install ruff mypy "bandit[toml]" detect-secrets pytest
  pytest-xdist`. In the `PIP_PACKAGES` bullet add "a package holding `[` is printed in double quotes:
  `install it with: <PY> -m pip install "bandit[toml]"`". `test_a_missing_tool_names_its_pip_command` asserts the
  quoted form for bandit.

NOT-CLEAN (0 A, 3 B)

Verdict: NOT-READY (A+B = 3)
