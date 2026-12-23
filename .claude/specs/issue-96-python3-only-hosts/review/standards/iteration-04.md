# Standards review — issue #96 design, iteration 04 (delta)

## Iteration-03 findings

- D1 (a broken wrap in the `local_settings_file` paragraph) — RESOLVED. design.md § D1 now fills its lines; no line
  carries "reads, without starting a" alone.

## Findings in the changed text

### D1 — the AC-3.1 row names `HERE` where `_install` uses `HOOKS_DIR`
Severity: D
Location: design.md § Test plan, AC-3.1 row `test_only_the_resolver_looks_an_interpreter_up`
Defect: The row says "`HERE.glob("*.py")`, as `_install` copies", but `src/hooks/tests/test_dispatcher.py` `_install`
  iterates `HOOKS_DIR.glob("*.py")`; `HERE` is a constant of `hooks.py`, and the test modules name the hooks directory
  `HOOKS_DIR`. Both resolve to the same directory, so the row's meaning holds.
Proposed-edit: replace "`HERE.glob("*.py")`, as `_install` copies" with "`HOOKS_DIR.glob("*.py")`, as `_install`
  copies".

The rest of the changed text follows the project's rules and conventions:
- The split of `_git_dir_noexec` out of `hooklib._git_common_dir_noexec` reuses code by composition
  (`design-principles.md` rule 2). `refs_fingerprint` still calls `_git_common_dir_noexec` unchanged. The only
  `gitdir:` reader under `src/` is that helper, so nothing is duplicated. The name follows `_git_common_dir_noexec`, and
  the "every new definition precedes `selftest()`" sentence covers the new helper.
- AC-1.5 loses its write-failure clause and "naming the file" by deletion only, as `proportionality.md` § Scope freeze
  allows. § D3 step 2 still cites AC-1.5 for a stricter outcome (exit 2 naming the file). Step 4 ties its `False`-return
  exit 2 to AC-1.1 ("the exit 0 of AC-1.1 follows a write"). The test row still asserts both. DL-006 records the
  withdrawal.
- The cited anchors exist. `update.txt` step 5 applies the setup prompt, step 8 names "the PR's single post-merge step",
  and step 9 runs `selftest` in the main checkout. `setup-claude.txt` Part 12.1 holds the
  `python .claude/hooks/hooks.py selftest` command. `hooks.main`'s unknown-event branch returns 2. `INTERPRETER_FLAGS`
  is `["-I", "-X", "utf8"]`, which holds no `-B`, so the `__pycache__` exclusion is grounded.
- D7 leads with `python` and gives `python3` as the alternative. The phrase test still finds the
  `python3 .claude/hooks/hooks.py registration --local` string in each named part.
- Neither requirements.md nor design.md has a line over 120 columns.

Verdict: READY
CLEAN
