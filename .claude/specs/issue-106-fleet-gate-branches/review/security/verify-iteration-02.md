# Security review — VERIFY iteration 02 (issue #106, head 8e03fe7, delta 0ec4326..8e03fe7)

Probes ran against `git archive 8e03fe7 src/hooks` in the main checkout's `tmp/` (a second copy carried
0ec4326's `gate_fleet_stop.py`), through `gate.run` and `hooks.dispatch("pre-tool-use")` on the
`test_fleet_gates.StoppedLeg` arena, Python 3.14.2 on NTFS; removed afterwards.

## Iteration-01 findings — closed

- B1 — CLOSED. `_write_targets` returns every non-empty string of `file_path` and `path`; `is_state_write` needs at
  least one and `all(_is_state_target(...))`. Rows `fs_write-file-path-state-path-src` and
  `write-file-path-state-path-src` (`REFUSED_CALLS`) fail on the 0ec4326 gate (`Decision(exit_code=0, stdout='',
  stderr='')`, `assert 0 == 2`) and pass at 8e03fe7: `test_fleet_gates.py` 131 passed. Glossary "State-file write" and
  D5 `is_state_write` say the same.
- C1 — CLOSED. Row `fs_write-home-detour-state` fails on the 0ec4326 gate (exit 0) and passes at 8e03fe7. Probe:
  `~\..\<rel>` and `./~/../<rel>` → gate 2, dispatch 2. ` ~/../<rel>` and `~user/../<rel>` → 0. Kiro expands only an
  exact `~` first component (`sanitize_path_tool_arg`), so it expands neither and both land on the state file itself.
- C2 — CLOSED. `docs/findings-ledger.md` holds the row "gate_framework_paths | _target reads file_path before path,
  first wins; Kiro fs_write writes path, so file_path can mask it | … verify-iteration-01.md C2 | … | open".
- The B1/C1 rows live in `src/hooks/tests/test_fleet_gates.py`. The delta to `test/test_gate_fleet_stop_properties.py`
  adds only the scanner poisons ` )`, ` {` and ` 'open`, all refused as before.

## New findings

### C1 — `Path` equality folds KELVIN SIGN to `k`; NTFS keeps them apart (residual, not this delta)
Severity: C
Location: src/hooks/gate_fleet_stop.py § `_is_state_target`; design.md § D5 `is_state_write` ("`Path` equality is
case-insensitive on Windows, #104 D2")
Defect: `fs_write` `{"path": "<the state's relative path with the first 'k' of 'work' replaced by U+212A>"}` and
`Write` with that path absolute → gate 0, dispatch 0. `Path(<that path>) == state` is `True`. Writing it left
`agent-state` holding `['issue-work-orchestrator', 'issue-wor\u212a-orchestrator']` with the state text unchanged, so
the allowed write creates a different file. U+212A is the one non-ASCII character whose `str.lower()` is a single
ASCII letter, so the landing is always the state's own path with `k` swapped: a stray `resume_state.md`, not a file
the leg chooses. This is the landing class of iteration 01's C1. The comparison is #104 D2's, and the delta leaves it
unchanged.
Proposed-edit: none in this change; one findings-ledger row (fleet-stop gate: `Path` equality folds U+212A to `k`, NTFS
does not, so a write lands a stray state-shaped `resume_state.md`).

## Checked, no bypass (delta and fix sites)

- Non-string target fields. `fs_write` with `file_path` the state and `path` `["src/x.py"]`, `{"a": 1}` or `7`, and
  `Edit` with `file_path` `["src/x.py"]` and `path` the state → 0. The non-string field is no target. Kiro's `path` is
  a `String` (Q CLI `FsWrite`, iteration 01) and serde_json does not turn a list, object or number into one. Claude
  Code's string field is the state. So nothing outside the state is written.
- Empty and blank strings. `""` is no target, and the state is writable only when the other field is the state
  (`fs_write-file-path-empty-path-state`). `" "` beside the state → 2.
- Separators and drives. `src/../<rel>`, backslashed `<rel>`, same-drive `D:<rel>` and the state plus a trailing `/` →
  0, each resolving to the state, so they write the state or fail (a trailing `/` names no file). Another drive's
  `C:<rel>` → 2. `\\?\<run dir>\..\<run>\resume_state.md` → 2.
- Relative targets. They are joined to `project_dir` (`CLAUDE_PROJECT_DIR`, then the payload `cwd`), as before. A tool
  that joins the same string to another base gets the same normalised tail, so it lands at most a stray
  `resume_state.md` with the state's tail.
- `MultiEdit` names one `file_path`; a state target → 0, and its `edits` carry no path.
- Fail direction. A target whose resolution raises refuses the call:
  `test_a_state_target_that_cannot_be_resolved_is_refused[OSError|ValueError|RuntimeError]` and `Edit-nul-state`.
  `all()` runs inside the `try`.
- Named-parameter rewrites in the gates. `lib.is_placeholder(value=…)` matches `is_placeholder(value)`;
  `ctx.log(hook=, decision=, detail=)` matches `Context.log(self, hook, decision, detail)`; `_first_number(value=…)`
  matches `_first_number(value)`. A wrong keyword would raise a TypeError that `hooks.dispatch` passes over (fail open).
  `test_stop_gates.py` and `test_reinject.py`: 219 passed.
- Secrets. `git grep` for token, bearer, AWS and private-key patterns over the committed `evidence/` and the ledger at
  8e03fe7: no match. The new log lines carry `run=… tool=…` and the existing detail only.

## Known residual — refined, not re-filed

- Kiro's current tool list (kiro.dev/docs/tools: `fs_append`, `str_replace` and `delete_file` beside `fs_write`, the
  `write` tag) names write tools outside `TOOLS`. The existing ledger row "tools outside today's PreToolUse matcher
  are not refused under a stop" covers them.

READY — CLEAN
