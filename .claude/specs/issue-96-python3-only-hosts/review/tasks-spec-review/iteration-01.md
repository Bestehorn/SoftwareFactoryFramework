# Tasks review — spec-review lane, iteration 01

Artefact: `tasks.md` at 507d549 against `requirements.md` and `design.md` (D1–D7) at 507d549.

### B1 — T6 depends on T5's `SHARED_INTERPRETER`, which T5 adds in the same wave
Severity: B
Location: tasks.md § Wave 2, T6
Defect: D6 defines `kiro_command(event, interpreter=hooks.SHARED_INTERPRETER)` and D2 adds `SHARED_INTERPRETER` to
  `hooks.py`, which T5 owns in the same wave, yet T6 says `Depends: T4`; the default is evaluated when `kiro_hooks`
  is imported, so until T5 lands every import of `kiro_hooks` (T4's test included) raises `AttributeError`.
Material-because: unmaintainable-by-rule `parallel-by-default.md` (and `spec-phase-tasks.md` § Waves: "depend only
  on earlier waves") — the conductor dispatches T5 and T6 together, and T6's implementer runs its paired test while
  T5 is unwritten (`spec-implementer.md` § IMPL task).
Proposed-edit: move T4 to Wave 3 (TEST) and T6 to Wave 3 (IMPL) with "— Depends: T4, T5 —"; Wave 2's heading drops
  "the Kiro builder" and its capture reads "`python scripts/run_tests.py src/hooks/tests/test_dispatcher.py`; green
  adds `src/hooks/tests/test_delivery_gates.py src/hooks/tests/test_tdd_gate.py src/hooks/tests/test_round3.py`";
  Wave 3's red and green capture add `test/test_kiro_hook_commands.py`, and its heading adds "the Kiro builder".

### C1 — T10 depends on tasks of its own wave
Severity: C
Location: tasks.md § Wave 3, T10
Defect: T10 lists `Depends: T5, T6, T8, T9`; T8 and T9 are Wave 3 tasks, and none of T10's edits (the map line, the
  `hooks.py` statements of MIGRATION.md and REVISION_NOTICE.md, the Kiro ledger row) reads their output.
Proposed-edit: "— Depends: T5, T6 —" ("— Depends: T5 —" once B1 moves T6 into Wave 3).

### C2 — T7 and T8 anchor the setup-claude text at different `selftest` mentions
Severity: C
Location: tasks.md § Wave 3, T7 and T8
Defect: T7 asserts the command "appears before that part's `selftest`", but Part 12.1's first `selftest` is the
  `hooks.py` entry of its file list, while D7 puts the text before "its `selftest` command" (the run block that ends
  12.1); in Part 6.2, D7's anchor "before 'run it after installing, on every machine'" lies after the `selftest`
  token of that same sentence. A T7 keyed to the first mention stays red against a T8 that follows D7.
Proposed-edit: T7 "… appears before the sentence naming `hooks.py selftest` (Part 6.2) and before the `selftest`
  line of the closing run block (Part 12.1) …"; T8 "… Part 6.2 before the sentence naming `hooks.py selftest`,
  Part 12.1 before the `selftest` line of its run block, Part 12.2 …".

### C3 — the AC-4.3 docstring edits land waves before their test
Severity: C
Location: tasks.md § Wave 1 T2, § Wave 2 T6, § Wave 3 T7
Defect: T2 (Wave 1) and T6 (Wave 2) remove the docstring phrases that T7 (Wave 3) is the first to assert, so that
  half of AC-4.3 is never observed red (`spec-phase-tasks.md` § "Test-first inside each wave").
Proposed-edit: move "the module docstring drops 'resolves on PATH on every machine'" from T2 into T6, T6's Files
  "`src/hooks/kiro_hooks.py`, `src/hooks/hooklib.py`", and, with B1 applied, "— Depends: T4, T5, T7 —".

### C4 — green captures leave out suites that read the edited files
Severity: C
Location: tasks.md § Wave 1 and § Wave 3, capture lines
Defect: Wave 1 names "the gates that call `write_json_atomic`" but omits `src/hooks/tests/test_gate_overblock.py`,
  the suite that imports `gate_session_register` (a caller); Wave 3 omits `test/test_agent_rule_references.py`,
  which reads the `setup-kiro.txt` 8A.1 section T9 edits. Without B1, Wave 2 also omits
  `test/test_release_install_instructions.py`, which pins the `kiro_hooks.py` docstring T6 rewrites
  (`KIRO_HOOKS_DOCSTRING`).
Proposed-edit: Wave 1's green adds `src/hooks/tests/test_gate_overblock.py`; Wave 3's green adds
  `test/test_agent_rule_references.py`.

### C5 — T10 does not name every doc the change makes inaccurate
Severity: C
Location: tasks.md § Wave 3, T10
Defect: T10 limits MIGRATION.md to "a statement about the registration command", which leaves out §7 step 1 (the
  self-test "resolves `python` on PATH as the harness does"); §9 item 1 says `--check` exits 0 when
  `.claude/settings.json` equals the block, which AC-1.4 makes false on a python3 host; and
  `docs/design/agents/spec-workflow.md`, a live doc (`test/test_layout.py` treats only `docs/design/agents/*.txt` as
  historical), describes registration as "register the hooks in `.claude/settings.json`" and is not named. The
  design § Residuals "note on #96" has no task.
Proposed-edit: T10 "… `src/hooks/MIGRATION.md` §4 step 3, §7 step 1 and §9 item 1, `src/hooks/REVISION_NOTICE.md`
  item 9, `docs/design/agents/spec-workflow.md` (its hook-registration paragraph) …", Files adding
  `docs/design/agents/spec-workflow.md`; T11 adds "the design § Residuals note on #96".

### C6 — T10 "Validates: none" meets the fragment's delete rule
Severity: C
Location: tasks.md § Wave 3, T10
Defect: `spec-phase-tasks.md` § Traceability says "A task that validates nothing is deleted"; deleting T10 drops the
  Kiro ledger row that requirements § Residuals promises.
Proposed-edit: "— Validates: requirements § Residuals (the Kiro ledger row); `post-activity.md` item 3 (docs)".

### C7 — the final wave does not name the end-to-end check
Severity: C
Location: tasks.md § Verify, T11
Defect: `spec-phase-tasks.md` § "The final wave" requires the E2E check or `Not applicable`; T11 names neither,
  while design § End-to-end check names the subprocess rows in CI's `verify` job.
Proposed-edit: T11 "… E2E: the subprocess rows of T3 in CI's `verify` job (design § End-to-end check) …".

### D1 — T5's enumeration omits two D3/D5 items
Severity: D
Location: tasks.md § Wave 2, T5
Defect: the list names the `--check` branch and the `interpreter` subcommand but not the `registration --local`
  branch of `main()` (D3: resolve, exit 2 on `HookInterpreterNotFoundError` or no library) nor the self-test's
  scratch spawns on the resolved name, ending with the marker when not shared (D5).
Proposed-edit: add "the `registration --local` branch of `main()`, the self-test spawns on the resolved interpreter".

### D2 — ambiguous item references and wording
Severity: D
Location: tasks.md preamble, T2, T8
Defect: `update.txt` holds a `## Task` step 6 and step 8 besides the memory compile's item 6 and item 8; T2's
  "`local_settings_file` on both" does not say on both what; the preamble's `hasattr` rule names `hooklib` and
  `hooks` but T4 reads new `kiro_hooks` attributes.
Proposed-edit: T8 "item 6 ('The hooks are Python.') and item 8 ('Prove it.') of the memory compile, and
  `## Task` step 9"; T2 "`local_settings_file`, built on `_git_dir_noexec` and `_git_common_dir_noexec`"; preamble
  "a new `hooklib`, `hooks` or `kiro_hooks` attribute".

Verdict: NOT-READY (A+B = 1)
NOT-CLEAN (0 A, 1 B)
