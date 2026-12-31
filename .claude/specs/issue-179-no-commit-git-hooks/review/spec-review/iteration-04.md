# Spec review — issue #179, design iteration 04 (DELTA 167b511..d834db9), lane spec-review

## Iteration-03 items

My own:

- C1 resolved: requirements.md § Glossary "Chained directory" holds the proposed text (the work tree's top, or
  `$GIT_DIR` for the hooks of a received push). design.md § C4 `mirror_names` says its callers join a relative value to
  the top, also for those hooks. § Residuals' findings-ledger bullet ends with the divergence, and the section stays at
  ten lines. C2 step 1 still passes `top=Path.cwd()`, so the hook and the glossary now agree.
- C2 resolved: § Correctness Properties AC-2.4, the empty-value row puts stubs at the top and in `<common>/hooks`.
- D1 resolved: C2 step 1 reads "For an empty `value` it returns None, so nothing is chained and no mirror name is
  found."

Other items in `review/review-latest.md`, checked at their fix sites:

- R1 resolved. The AC-2.4 row is as above. AC-1.2 gains the empty-global example (exit 0, record `global` and `""`,
  not null, no mirrored `commit-msg`). It can be implemented as written. `setup_hooks._entries` splits
  `global NUL NUL` into `ScopedValue(scope="global", value="")`. `resolves` joins `""` to the top, so the value does not
  resolve and C4 step 3.5 writes the record. C1's grammar admits a string value. C2 step 1 gives no chained directory
  for `""`, so `mirror_names` finds no name.
- Standards C1 resolved: the § Testing Strategy `git_hook_stubs.py` entry. `test/git_hook_stubs.py` holds
  `TOOL_PROGRAMS = (PROGRAM_PRE_COMMIT, PROGRAM_PYTHON)` with `PROGRAM_PYTHON = "python"`, `refuse_unknown_programs`,
  and `RECORDER_TEMPLATE`, so the entry names symbols that exist.
- Devops D1 resolved: § Operability Rollback compares with the absolute `<git common dir>/framework-hooks` in forward
  slashes. That matches C4 step 6, `write_local(value=hooks.as_posix())`, where `common_dir` resolves `hooks`.
- DL-018 resolved: AC-5.6 has no ordering clause. C5 step 3.3 still copies before step 3.5 writes the record. The
  AC-5.6 row asserts no order. No other text cites AC-5.6 for an order (grep over requirements.md and design.md). AC-1.9
  keeps its own order for the setup step, which is not part of this delta.
- Deviation 7 resolved: it lists iteration 02 (AC-1.2, AC-5.2) and iteration 03 (AC-5.6, DL-018). These match the
  requirements.md diffs 23b0a64..1217470 and 167b511..d834db9.

Both headers name DL-001 to DL-018. DL-018 is in `decisions/decision-log.md`. At d834db9, requirements.md and design.md
are both within the tier-M caps.

Checked with no defect found:

- The deleted Residuals bullet ("This repository's installed copies") loses no information. § Operability "Release"
  still says this repository's toolchain copies change only when the release is promoted.
- AC-1.9 ("the chained directory of this run") and AC-5.6 read the restated glossary entry. For the five received-push
  names with a relative value, the design judges mirror names from the top. That is the divergence § Residuals now
  records, so it is not a new defect.

## Findings

### D1 — Deviation 7 does not list the iteration-03 change of the glossary's chained directory
Severity: D
Location: design.md § Deviations flagged, item 7
Defect: Iteration 01 lists "the glossary's full checks" as a changed meaning. Iteration 03 lists only AC-5.6, but the
glossary "Chained directory" now joins a received push's relative value to `$GIT_DIR`, and AC-1.9, AC-2.1 and AC-5.6
read that term.
Proposed-edit: "Iteration 03: AC-5.6 (its clause on the order before the chain record removed; C5 keeps the order,
DL-018); the glossary's chained directory (a received push's hooks join a relative value to `$GIT_DIR`)."

READY — CLEAN (0 A, 0 B)
