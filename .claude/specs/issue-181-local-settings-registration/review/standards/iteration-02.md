# Standards review — design iteration 02 (delta 91404bb..b840624) — issue #181

| Iteration-01 finding | resolved? | evidence |
|---|---|---|
| S1 (B) usage line is 121 columns | yes | § D2 CLI now prescribes `… --no-commit  # record every entry (settings.local.json)`; at the docstring's four-space indent it is 110 columns, and `ruff check --stdin-filename src/hooks/hooks.py -` run in the worktree reports `All checks passed!` |
| S2 (B) Operability lists one changed verdict | yes | § Operability first bullet names the `selftest` FAIL on a `python` host (nothing registers) and on a `python3` host (per-host record only), `--check` 2 where only project hooks and nothing registers (today 1, `registration_check` drift), and 1 where the file is absent and the local file holds the per-host record (today 2). The `format_hooks.py` case the X1 narrowing adds is a project-hooks-only `settings.json`, so the bullet covers it |
| S3 (B) DL-004..DL-006 cite a section no revision holds | yes | DL-007 appended; every section it cites exists at b840624: design § D1 "New constants" and "Hook predicates", § D2 "CLI", § D3 rows "Nothing registers" and "Local drift", `_launcher_views`, `_doubled_half`, § D4; requirements § Requirement 4 and AC-4.1. One item still lacks a pointer (S6, C) |
| S4 (C) `registration_block` named for its `hooks` object | yes | § D2 step 3 and § D3 `local_registration_check` read "the `hooks` object of `registration_block(…)`" |
| S5 (C) "absent" is not `registration_check`'s test | yes | § D3 `_shared_file_registers` first bullet reads "not a file (`path.is_file()`, as `registration_check` tests it) → `False`" |

### S6 — DL-007 leaves DL-005's item 3 without a pointer
Severity: C
Location: decisions/decision-log.md § DL-007 Evidence
Defect: DL-005 accepts item 3, "a committed install is a `settings.json` holding a framework entry or failing to parse",
but DL-007's re-pointed Evidence names sections only for items 2 and 5 to 8; item 3 lives in design.md § D3
`_shared_file_registers` and requirements.md UB-1 (the gap came from iteration-01 S3's own proposed edit).
Material-because: clarification — DL-005 as an entry cites evidence again (agent-state-convention.md §2 rule 3); one of
its six accepted items does not.
Proposed-edit: the log's writer appends DL-011 (Supersedes: DL-007's Evidence for DL-005; decisions unchanged) whose
Evidence adds "design.md § D3 `_shared_file_registers`; requirements.md UB-1 (DL-005 item 3)".

### S7 — The § D3 Local bullet still gives the resolver-error report its message alone
Severity: C
Location: design.md § D3, bullet "Local (otherwise)"
Defect: The delta's row "Local, no interpreter (AC-4.1)" and § Correctness Properties AC-4.1 make that report hold the
resolver's error, the local file and the `--no-commit` command spelled `<hook interpreter>` (DL-010), while the bullet
that specifies the branch still reads "A resolver error → 2, carrying its message."
Material-because: clarification — DL-010's fix changed the table and the test row but not the branch's prose; the test
row catches an implementation that follows the bullet.
Proposed-edit: "A resolver error → 2, carrying its message, the local settings file and
`<hook interpreter> .claude/hooks/hooks.py registration --local --no-commit` (DL-010)."

### S8 — "Decisions needed" stops at DL-009
Severity: C
Location: design.md § Decisions needed
Defect: The line reads "DL-004 to DL-009 settle every choice this design makes", while the header names DL-001..DL-010
and DL-010 settles the § D3 error-row split.
Material-because: clarification — a stale range in text the delta edited.
Proposed-edit: "None open: DL-004 to DL-010 settle every choice this design makes."

### S9 — The Glossary's "framework entry" maps to no symbol, and `_is_framework_entry` decides something wider
Severity: C
Location: design.md § D3 `_shared_file_registers`, third bullet; requirements.md § Glossary "Framework entry"
Defect: After the delta, "framework entry" in UB-1, AC-2.1, AC-4.1 and "Committed install" is the narrow test (the
launcher in `args`, or the dispatcher path), while `hooks._is_framework_entry` (docstring "A settings.json hook entry
that launches THIS dispatcher") keeps its `"hooks.py" in text` test and § D3 names no function for the narrow one, so
the term the criteria are stated in has no symbol and its namesake answers differently for `format_hooks.py`.
Material-because: risk — a reader tracing UB-1 to the code lands on `_is_framework_entry`; no documented rule is broken.
Proposed-edit: the third bullet becomes "an object → `True` exactly when an event array of its `hooks` object holds an
entry that `_is_dispatcher_entry` matches — the Glossary's framework entry: the same walk as `_is_framework_entry`,
with `LAUNCHER` in `args`, or `.claude/hooks/hooks.py` or `.claude\hooks\hooks.py` in the joined text, in place of
`hooks.py`. `_is_framework_entry`'s wider test does not decide which file registers; it still selects the entries
`registration_check` compares."

### S10 — The Overview's file list reads as three texts
Severity: D
Location: design.md § Overview, first paragraph
Defect: "the texts of § D5, `docs/forLLMConsumption.md` and `prompts/setup-claude.txt`" lists § D5 as a third item
beside the two files whose texts it names.
Material-because: wording.
Proposed-edit: "One component changes: `src/hooks/hooks.py`, with its tests in `src/hooks/tests/test_dispatcher.py`;
§ D5 also restates one text each in `docs/forLLMConsumption.md` and `prompts/setup-claude.txt`."

CLEAN
