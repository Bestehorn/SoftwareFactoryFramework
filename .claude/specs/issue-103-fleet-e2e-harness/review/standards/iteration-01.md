# Standards review — issue #103 design, iteration 01

### B1 — The rename leaves two statements false that D10 does not list for update
Severity: B
Location: design.md § D10 (the run-line sentence and the "Three documents change with it" list); § Files ("Moved: … (docstring only)")
Defect: D10 limits the verifier's edit to its docstring's run line and the map's edit to the `test/e2e/` entry. Two statements become false after the rename and stay as they are. The verifier's docstring says "``test/e2e/pytest.ini`` (``python_files = e2e_*.py``) collects this module", and the map's `test/e2e_installer/` entry says "Kept apart from `test/e2e/`, whose e2e group needs AWS access".
Evidence: `test/e2e/e2e_runner_deployed.py` module docstring, second paragraph; `docs/forLLMConsumption.md` "The installer's end-to-end suite `test/e2e_installer/`" bullet; design.md § D10 says no configuration collects `verify_deployed_runner.py`, and § D11 says the e2e group runs in CI with no AWS access.
Material-because: unmaintainable-by-rule `post-activity.md` (item 3 "Update docs in `docs/` for any changes", item 4 "Flag deviations between docs and implementation"). The map is what every session reads first (`pre-work.md` item 1), and it would contradict the new `e2e` job.
Proposed-edit: in § D10, replace "Its body is unchanged. Its docstring's run line becomes the one documented command:" with "Its body is unchanged. Its docstring's collection sentence now says that no configuration collects it, and its run line becomes the one documented command:". Replace the map bullet with "`docs/forLLMConsumption.md` rewrites the `test/e2e/` entry (the harness, the `e2e` job, the verifier's command) and the `test/e2e_installer/` entry's reason for keeping apart from `test/e2e/`, which no longer needs AWS access;".

### B2 — The first scenario writes the script's JSON keys as string literals
Severity: B
Location: design.md § D9 step 2
Defect: D9 writes the scenario's script as `{"steps": [{"action": "finish", "text": FINISH_TEXT}]}`, so `e2e_session_hooks.py` would carry the keys and the action value as literals. § Components puts the named-constant rule on `fake_claude.py` alone. It also says the fake can be imported "for … its constants".
Evidence: `.claude/rules/coding-standards.md` item 1 ("JSON field access via constants, not string literals", "NO EXCEPTIONS"). The comparable scenario modules use constants: `test/client_contract/contract_stop_gate.py` (`fields={stream_reader.KEY_HOOK_EVENT: STOP_EVENT}`) and `test/e2e_installer/e2e_ownership_classes.py` (`AGENT_OLDER`, `AGENT_NEWER`). This scenario is also the template that K1 #107 onwards will copy (§ Operability "A new scenario").
Material-because: unmaintainable-by-rule `coding-standards.md`. If the fake renames a key constant, the scenario's literal no longer matches and nothing flags it.
Proposed-edit: in § D9 step 2, replace `script={"steps": [{"action": "finish", "text": FINISH_TEXT}]}` with "`script=` one `finish` step with `FINISH_TEXT` as its text, its keys and its action value taken from the fake's exported constants, never string literals (`coding-standards.md` item 1)". In § Components, after "Every JSON key it reads or writes is a named constant", add ", which scenarios use when they write a script".

### C1 — D4's argv snippets call `shutil.which` positionally, against the design's own named-argument line
Severity: C
Location: design.md § D4 "Running one entry"; § Components ("every call names its arguments")
Defect: D4 writes `[shutil.which(command), *args]` and `[shutil.which("sh"), "-c", command]`. § Components and `coding-standards.md` item 4 say every call names its arguments, so the snippet copied as written would break the rule.
Evidence: `.claude/rules/coding-standards.md` item 4; the existing layout tests name stdlib arguments (`test/test_forge_gitlab_layout.py` `GITLAB_SECRET_EXPRESSION.match(string=secret)`, `re.compile(pattern=…)`).
Material-because: unmaintainable-by-rule `coding-standards.md`, only if the snippet is copied as written.
Proposed-edit: in § D4, replace `shutil.which(command)` with `shutil.which(cmd=command)`, and `shutil.which("sh")` with `shutil.which(cmd=SHELL)`.

### D1 — `FakeScriptError` also names settings-source and state-file errors
Severity: D
Location: design.md § Components (exception paragraph); § D4 "Sources", "Merge"; § D3 (the state-file sentence)
Defect: A malformed `--settings` source, a non-`command` handler and a missing `resume_state.md` are all raised as `FakeScriptError`, but none of them is a script.
Proposed-edit: in § Components, replace "and `FakeScriptError` covers the script, a settings source and the run's state file" with "and `FakeScriptError` covers the script, the session's inputs (a settings source) and the run's state file".

### D2 — The report's `if: always()` comment still lists only the four old jobs
Severity: D
Location: design.md § D11 (the `report` bullets); § Correctness Properties UB-2 (the diff record check)
Defect: The `report` job's comment "WITHOUT this, a failed verify leg, forge job or installer-e2e leg skips the verdict" would stay incomplete. UB-2's diff list ("the header comment, the `e2e` job, and the report's `needs` and verdict lines") does not allow it to be corrected.
Proposed-edit: in § D11, replace "with `if: always()` kept" with "with `if: always()` kept and its comment naming the `e2e` job too". In § Correctness Properties UB-2, replace "the report's `needs` and verdict lines" with "the report's `needs`, `if:` comment and verdict lines".

A: 0, B: 2, C: 1, D: 2

Verdict: NOT-READY

NOT-CLEAN (0 A, 2 B)
