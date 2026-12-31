# Spec review iteration 02: issue-167-keeper-update-check (tier S, combined pass, delta)

change.md measures 7,980 bytes (`wc -c`), under its 8,000-byte cap. No acceptance-criterion or unchanged-behaviour id was added: AC-1 to AC-5 and UB-1 to UB-5 are the same set as before.

## Iteration-01 findings

- B1: RESOLVED. The Tests AC-5 row now reads "plain `status` writes one `update` line after that project's line naming its directory, line, step, exit status and time, none for an entry without it". E2E (2) reads "the plain `status` `update` line names the clone, the `in-progress <tag>` line, `file`, 0 and the tick's `started_at`". A renderer that writes only `update: <line>` now fails both.
- C1: RESOLVED. AC-3 now says "and a project left without a step has no outcome" (DL-012). This agrees with AC-5 "null for an entry not served that tick", and `loop.Keeper._begin` builds a fresh `ProjectEntry` for every tick.
- C2: RESOLVED. AC-5 reads "its members `step` (the last, `check` or `file`), `exit_status` (null without one), `line` (...) and `at` (the tick's `started_at`)".
- C3: RESOLVED. The preamble reads "both streams captured as bytes, decoded as UTF-8 with `errors="replace"` (`forges/github.py` `stream_text`)" (DL-011). Checked in the code: `stream_text` decodes bytes with `STREAM_ENCODING` (`"utf-8"`) and `DECODE_ERRORS` (`"replace"`), strips them, and answers `""` when nothing was captured. `list_output` passes `encoding=STREAM_ENCODING` without `errors` and catches `UnicodeDecodeError`, which confirms the strict precedent that DL-011 rejects. The Tests AC-3 row adds "check 1 with no line and a non-UTF-8 standard error".
- C4: RESOLVED. AC-5 reads "else the stage's text naming the exit status or cause; never standard error". AC-3 still sends standard error to the WARNING only.
- C5: RESOLVED. The Tests AC-1 row reads "`check_stage_module` accepts the module and its `ORDER` exceeds `project_state.ORDER`". Checked in the code: `stages/project_state.py` has `ORDER = 0`; `stage.check_stage_module` checks only that `ORDER` is an `int` and not a `bool`; `loop.stage_order` sorts the stages by (`ORDER`, `STAGE`).
- C6: RESOLVED. Residuals: "A failed listing writes no stamp, so an unlistable source is listed every tick; bounding that is the check's (#90)."
- D1: RESOLVED. UB-5 test: "`test_fleet_keeper.py` unedited but its two module lists and the text naming them."
- Cap cuts: applied. The Tests preamble now reads "the `fx` fixtures, `loop.Keeper` with a `NullAdapter`, a recording `subprocess.run` double", and AC-3 no longer carries "(error, usage, busy and not configured included)".

## Delta: new findings

The revision introduced no A or B defect. These fix sites were checked against the code and are consistent:
- The `stream_text` reference is permitted: `fleet_keeper.forges.github` lies under `fx.PACKAGE`, so P-5.1's `KEEPER_IMPORT_ROOTS` allows it.
- `TickContext` holds `started_at`, `projects`, `expired`, `monotonic` and `remaining()`.
- `CLASS_ACT` is held by `SAFE_MODE` and by an earlier failure (`HOLDING_CONDITIONS`, `FAILURE_HELD_CLASSES`).
- `NullAdapter.calls` exists.
- `status_shown` will read entries without the new member: the existing `status_entries` fixture has no `update_check`, and the AC-5 row covers that case with "none for an entry without it".
- `project_entry_problems` compares a subset of fields, so the added snapshot member breaks no existing row (UB-5).

### C1: the test of the C3 decoding fix cannot catch a strict text-mode capture
Severity: C
Location: change.md § Tests, AC-1 row ("captured streams") and AC-3 row ("a non-UTF-8 standard error")
Defect: A recording `subprocess.run` double hands back the bytes the test gives it, whatever `encoding` the call passes. So a stage that captures as `list_output` does (`encoding="utf-8"`, strict) still decodes the test's bytes through `stream_text`, and it passes the AC-3 row. On a real Windows pipe, that same call raises `UnicodeDecodeError` out of `run`. The AC-1 row pins the argv, cwd, `stdin` and `env`, but it does not say that the streams are captured as bytes.
Evidence: `forges/github.py` `list_output` (`encoding=STREAM_ENCODING`, `except UnicodeDecodeError`); change.md preamble ("captured as bytes"); DL-011.
Proposed-edit: in the AC-1 row, replace "captured streams and no `env`" with "captured streams as bytes and no `env`". This adds 9 bytes, which still fits under the cap.

Verdict: READY (CLEAN, A+B = 0)
