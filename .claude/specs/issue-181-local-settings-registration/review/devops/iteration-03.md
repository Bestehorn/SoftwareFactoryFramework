# DevOps / operability review — design iteration 03 (issue #181)

| Iteration-02 finding | resolved? | evidence |
|---|---|---|
| O5 (B) | yes | § D5 now restates both zero-failure sentences of Part 12.1. Each quoted "before" matches `prompts/setup-claude.txt` word for word: "The suite and the self-test must both report zero failures." and "Zero failures across every module AND the self-test is the acceptance criterion for this Part", which the Part follows with its parenthetical. § Operability now reads "restates its two zero-failure sentences". DL-012 supersedes DL-008. No test pins either sentence (a search of the worktree outside `.claude/` for both phrases finds nothing), so the restatement breaks no CI check. |
| O6 (D) | yes | § Operability: "2 where `.claude/settings.json` holds no framework entry and nothing registers (today 1)". This also holds for a permissions-only file and for a file holding only `format_hooks.py`: today `registration_check` reports every event as "no framework entry", or reports field drift, and exits 1 either way. |
| O7 (C) | yes | § Residuals, #177 bullet: "update.txt's memory-compile item 6 exit codes (a missing `settings.json` now takes the Local rows)". The sentence it points to is in `prompts/update.txt`: "2 when `.claude/settings.json` is missing or does not parse". |

Delta checked for new defects; none found:

- § D3, `_shared_file_registers` with `_is_dispatcher_entry`, and the new `LAUNCHER` sentence. No existing install changes verdict because of it. Today's `LAUNCHER` text was introduced in bbe515d, and `git log --follow -S` finds no later change to it. The form before bbe515d was `[python, str(HERE / "hooks.py"), event]`, which spells the dispatcher path, so the path clause matches it. The sentence describes a future release only.
- § D3 Local, the resolver-error report. It now names the local settings file, which `hooklib.local_settings_file` computes "without starting a process" (its docstring), as `per_host_check` does today, so that branch has no new failure mode. The prose now agrees with the "Local, no interpreter" table row.
- § Testing UB-1, the older dispatcher-path cases. They are cases of existing `src/hooks/tests/test_dispatcher.py` tests, so `verify (tests)` runs them in CI unchanged.
- § Overview, § Residuals (ten lines) and § Decisions needed: rewording only, with no operational effect.

CLEAN
