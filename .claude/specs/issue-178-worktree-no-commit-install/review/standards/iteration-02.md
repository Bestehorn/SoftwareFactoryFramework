# Standards review — design iteration 02, delta 070620f..d045b4b (issue #178)

## Iteration-01 findings

- C1 CLOSED. The D1 shared-readers paragraph now names `_read_bytes` among the readers that take `command`. It also
  states that `worktree_request` and `worktree_plan` collect every reader error into the one `WorktreeRefusalError`.
  `_collected` catches every `InstallModeError` (`install_mode.py` `_collected`). D5 converts a read-back failure into
  `WorktreePlaceError`, so no companion class leaves the verb.
- C2 CLOSED. D1 now says EXIT CODES gains the failed write or read-back for worktree-install. The REFUSALS heading
  "(each before any write)" holds for R1 to R9.
- D1 CLOSED. D3 reads `_runtime_roots(clone=clone)`.
- D2 CLOSED. `RULES_RELATIVE` and `LOCAL_SETTINGS_RELATIVE` are built from `CLAUDE_DIR_NAME`, and `SCOPED_TEMP_PARTS`
  from `SCRATCH_DIR_NAME` (both in `install_mode.py`). `LOCAL_SETTINGS_PER_WORKTREE` compares against
  `framework_settings.WINDOWS_OS_NAME`, which exists, and `install_mode.py` already imports `framework_settings`.

## New findings

### C3 — R8's `git check-ignore` judgement names no reader, and `ignore_problems` cannot serve as it stands
Severity: C
Location: design.md § Error handling R8; § D1 (the paragraph on the readers shared with `companion bind`)
Defect: R8 runs "the call `ignore_problems` makes for `companion bind`", but the design names no reader for it, and
neither of the two ways to build it conforms:
- Calling `ignore_problems` (`install_mode.py`) as it stands does not work for this verb. It also judges
  `IGNORE_PROBES` (`credentials/any-name`, `.claude/settings.local.json`, `.claude/agent-state/any-name`), and it
  writes every reason as `companion bind: … so a machine file moved there could be committed`. D1's list of readers
  that take the `command` keyword does not include it. Called as it is, R8's lines would not start
  `worktree-install:`, and R8 would judge three probe paths that no destination holds.
- Writing the call anew in `worktree_plan` repeats the request and NUL parse in `ignore_problems`, against
  `design-principles.md` item 2 (reuse before adding).

The exit status is the same either way.
Proposed-edit: append to the D1 shared-readers paragraph: "`ignore_problems`'s request and parse are factored into
`_unignored(*, checkout, paths, command)`. It returns the paths `git check-ignore` does not report ignored, and a
failed run raises an `InstallModeError` naming `GitRun.failure()`. `ignore_problems` keeps its probes and its text,
and R8 calls `_unignored` once over every planned destination."

### D3 — The Inputs line stops at DL-014
Severity: D
Location: design.md § head ("Inputs: … `decisions/decision-log.md` DL-001 to DL-014")
Defect: DL-017 to DL-019 record decisions on design.md (Artifacts touched: design.md), but the Inputs line does not
include them.
Proposed-edit: "`decisions/decision-log.md` DL-001 to DL-019".

No delta text violates a project rule:
- No line number or measurement was added (`proportionality.md`).
- `## Residuals` is nine lines (cap 10).
- design.md is 40,450 B and requirements.md is 14,925 B (caps 60,000 / 20,000).
- Deviations flagged keep the numbers 3 and 4 by DL-017.
- The restated AC-2.3 and AC-6.2 narrow those criteria as B3 directed; no new criterion id was added.

Verdict: READY — CLEAN (0 A, 0 B)
