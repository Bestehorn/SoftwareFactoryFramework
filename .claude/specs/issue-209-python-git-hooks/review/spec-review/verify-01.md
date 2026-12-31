# Verify 01: issue 209, implementation 678a13c..fee74db (PR 218) against the approved design

Checked component by component against design C1 to C6, DL-019 to DL-024 and the frozen AC/UB set:

- C1. `templates/githooks/pre-commit` and `pre-push` are one blob (326d7af). The first line is `#!/usr/bin/env python`
  and the blob holds no CR. The stage comes from `Path(__file__).name`, and any other name exits 1 naming itself. The
  root grammar, the platform test, the tool order (`Scripts/<tool>.exe`, then `bin/<tool>`), the config choice, and the
  pre-commit and pre-push flows keep the bash hooks' texts and streams. The one exception is the pre-push remedy line
  (AC-4.2). Children get argument lists and no shell, and both streams are reconfigured with `backslashreplace` and
  `line_buffering=True`.
- C2. `setup_hooks.py` runs `enable` steps 1 to 8 and `session_start` steps 1 to 7 in the design's order, and its lines
  and exit statuses match the C2 table. The record constants and `GIT_LOCAL_ENV` are copies, held equal by
  `test_the_copied_constants_equal_their_sources`.
- C3. `enable_tracked_hooks` runs inside `naming_written` in both `write_all` and `apply_changes`, and re-raises as
  `InstallerError`. `install --plan-only` returns before `write_all`. `OwnCommand` (DL-023) and `RollbackCommand` write
  through their own `FileWriter`, so neither runs the step, which matches C3's scope.
- C4. `gate_git_hooks.py` follows steps 1 to 6: the child argv, the status mapping, and the interpreter line, whose text
  matches the design. `hook_interpreter`'s `names` defaults to `HOOK_INTERPRETERS`, and its message is unchanged for
  the default names. `gate_tdd.py` is unchanged (Q5).
- C5. Both prompts carry every row of the C5 table, and `update.txt` step 3 does too. The only prompt text beyond the
  table is the gate-list additions, which DL-020 records.
- C6. The template is deleted and its `layout.json` row is replaced. `.gitattributes` and `templates/README.md` follow
  C6. The `toolchain_manifest.py` `LAYOUT` row, the `test_toolchain_manifest.py` `MAPPING` row,
  `docs/forLLMConsumption.md` and every `config/toolchain.json` file are untouched. No file under `prompts/`,
  `clients/`, `templates/`, or `src/` outside its two test suites names `scripts/setup-hooks.sh`, except `update.txt`'s
  obsolete-file sentence.
- AC-4.1. CI run 52954935867 on fee74db reports `success`, including `installer-e2e` on `ubuntu-latest` and
  `windows-latest`. Each of those jobs collected `e2e_git_hooks.py` with four passes
  (`evidence/regress/ci-52954935867-fee74db.txt`).

No unrecorded deviation, and no behaviour beyond the frozen criteria. The added `BLOCKED` row in
`test_bypass_spellings.py` pins existing UB-9 behaviour.

### C1 — F.1 is unticked although its evidence is captured
Severity: C
Location: tasks.md § Final, F.1
Defect: The F.1 box is `[ ]`, but `evidence/regress/ci-52954935867-fee74db.txt` already quotes the PR head's
`installer-e2e` verdict on both runners, read through the wrapper, which is F.1's stated merge condition.
Material-because: none. This is bookkeeping that the Authoritative Writer owns (`agent-state-convention.md` §1c).
Proposed-edit: tick F.1, citing `evidence/regress/ci-52954935867-fee74db.txt`.

### C2 — one residual that the design routes to the ledger has no row
Severity: C
Location: design.md § Residuals, "The extensionless hooks' lint and type checks, and `file-organization.md` rule 3's
wording for them: ledger rows"
Defect: `docs/findings-ledger.md` holds the rule-3 wording row (subject `file-organization.md`) but no row for the
lint and type-check gap of the extensionless hooks (design § Deviations flagged 2).
Material-because: none. The residual routing is incomplete, and no acceptance criterion is affected.
Proposed-edit: `python scripts/memory_compile.py ledger add --subject "git hooks lint" --finding "ruff and mypy select
no extensionless file; templates/githooks/* are checked by test_git_hooks.py and its ast and import rows only"
--evidence "issue-209 design.md Deviations flagged 2" --why "outside #209's ask"`

Residuals: none new.

A 0, B 0, C 2, D 0
CLEAN
Verdict: READY
