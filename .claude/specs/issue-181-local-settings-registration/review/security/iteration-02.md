# Security review — design iteration 02 (delta 91404bb..b840624)

| Iteration-01 finding | resolved? | evidence |
|---|---|---|
| X1 (B) | yes | requirements.md § Glossary "Framework entry" and design.md § D3 `_shared_file_registers` third bullet now carry the proposed text verbatim (DL-009). `python .claude/hooks/format_hooks.py` does not contain `.claude/hooks/hooks.py`, so it no longer selects the committed judgement. § Correctness Properties AC-4.1 and AC-4.2 test exactly that hook. Every form the framework has printed still matches: `LAUNCHER` has not changed since bbe515d introduced it (`git log -S`), and the form before the launcher was `args: ["${CLAUDE_PROJECT_DIR}/.claude/hooks/hooks.py", "<event>"]` (bbe515d^ `ClaudeCodeSetupPrompt.txt`). Every entry the narrow test counts is also an `_is_framework_entry` entry, so `registration_check` compares it (UB-1). The Both case now needs a real dispatcher entry in `.claude/settings.json`, so its plain `registration --local` remedy no longer leaves the checkout ungated. |
| X2 (C) | yes | § D4 first bullet and table row: in the Both case `_registration_line` WARNs carrying `_doubled_half`'s report. § Correctness Properties AC-3.2 tests it. |
| X3 (C) | yes | § Residuals N6 bullet: a macOS or Linux worktree reads the full registration but holds no `hooks.py`, and E2E step 1 does not model it. |
| X4 (C) | yes | § Security Considerations third bullet restated with the `disableAllHooks` limit; § Residuals last bullet. |

### Y1 — The narrowed framework-entry test keys on the current `LAUNCHER` text
Severity: C
Location: design.md § D3 `_shared_file_registers` (third bullet); requirements.md § Glossary "Framework entry"
Defect: The launcher clause matches only `args` that hold today's `hooks.LAUNCHER`. The launcher names the dispatcher
as `'.claude','hooks','hooks.py'` (`src/hooks/hooks.py` `LAUNCHER`), which the path clause `.claude/hooks/hooks.py`
does not match. So a block pasted under any other `LAUNCHER` text matches neither clause. Such a checkout would be
judged Local, and its `--no-commit` remedy would add a second dispatcher run beside the pasted one, which still runs.
`--check` would then exit 0. Today `_is_framework_entry` reports such a block as committed drift. This change has no
such exposure: `LAUNCHER` has not changed since bbe515d, and this design does not change it.
Proposed-edit: Append to the § D3 `_shared_file_registers` third bullet: "A block pasted under an earlier `LAUNCHER`
text matches neither clause, so a release that changes `LAUNCHER` changes which file registers for such a checkout."

CLEAN
