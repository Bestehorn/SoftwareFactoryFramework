# Spec review — issue #103, design iteration 02 (delta, spec-review lane)

Reviewed: the diff d249a04..54477be of `requirements.md` and `design.md`, the current text of both, the consolidation
`review/review-latest.md`, `decisions/decision-log.md` (DL-004, DL-005).

## Iteration-01 B findings

### B1 — AC-1.7 contradicts D3's two session ends and their oracle: CLOSED
requirements.md § AC-1.7 now reads "IF one exits 2, THEN the fake SHALL continue the session instead of ending it,
unless Stop hooks have already continued it `CONTINUATION_CAP` times in a row since the last tool call (the client's
cap, code.claude.com/docs/en/hooks "Stop"), when it SHALL end the turn as if no hook blocked; IF the session needs an
assistant event beyond `--max-turns` of them, THEN the fake SHALL write a `result` event with `is_error` true and exit
non-zero." design.md § D3 no longer holds "AC-1.7's "reaches `--max-turns`" is read as …"; its closing paragraph ends
"A missing file is `FakeInputError` naming it: exit 2." Traced against D3 steps 2–3: a one-reply session under
`--max-turns 1` (D9) ends success, and an always-blocking Stop with no limit gives `CONTINUATION_CAP` + 1 Stop
records then success, as the AC-1.7 oracle states. The hooks reference's reset "each time Claude calls a tool" matches
D3's "A `tool` step resets `continuations`".

Iteration-01 C1–C6 and D1–D3 are applied (UB-1 citation, D1 prompt pre-extraction and the property's leading `-`,
AC-1.2's exit-2 exception, AC-2.3's `drain`, AC-4.5's "the first SHALL", DL-004, D10's docstring and map bullets,
the Residuals wording).

## New A/B defects introduced by the delta

None. Checked: AC-1.2 against D4's last paragraph, D6 items 1 and 3 and the AC-1.2 oracle (SessionStart hook events
always, the others with the flag); AC-1.1's `--resume <uuid>` against D1's canonical-form rule and the property;
AC-2.3's single-line E against D3's `str.splitlines()` rule and `hooklib.parse_state` (it splits with
`text.splitlines()`); UB-1's citation against `test/test_client_contract_layout.py` (`offline_guard`,
`_no_process_start` and `_load_conftest_offline` exist); D10's four documents against `docs/forLLMConsumption.md`
(the `test/e2e_installer/` entry holds "whose e2e group needs AWS access"), `docs/forge-suite.md` (both credential
sections say only the forge job writes the file) and the verifier's docstring ("``test/e2e/pytest.ini`` … collects
this module"); UB-2's `if:` comment against `ci.yml` `report`; D9's `KEY_*`/`ACTION_*` against the Components row.

## C — Clarifications / risks (optional)

### C1 — D1's parser keeps argparse's `-h`, which exits 0
Location: design.md § D1, parser sentence
Defect: D1 names `allow_abbrev=False` and the `error` override but not `add_help`; with the default, `-h`/`--help`
print usage to stdout and raise `SystemExit(0)`, which the `error` override does not intercept. AC-1.1 requires an
argument outside the set to exit non-zero naming it, and AC-1.2 requires every stdout line to be JSON.
Material-because: implemented as written, one argument outside AC-1.1's set gives exit 0 and a non-JSON stdout.
Evidence: probe on the venv's Python 3.14.2 with an `ArgumentParser(allow_abbrev=False)` subclass whose `error`
raises: `parse_args(['-h'])` → "SystemExit code 0" and the usage text; `parse_args(['--bare'])` → the override's
"unrecognized arguments: --bare".
Proposed-edit: "The parser has `add_help=False` and `allow_abbrev=False`, so `-h` is refused and `--verb` is not taken
for `--verbose`, and overrides …".

### C2 — The AC-1.7 oracle's `--max-turns` case holds only below the cap
Location: design.md § Correctness Properties AC-1.7
Defect: under D3 steps 2–3 a one-step script with an always-blocking Stop ends `error_max_turns` for a limit of at
most `CONTINUATION_CAP`, and ends success for any larger limit (the cap overrides block `CONTINUATION_CAP` + 1 before
the limit is reached). The oracle names no limit.
Evidence: design.md § D3 step 2 ("when `--max-turns` is given and `turns` equals it"), step 3 (re-end "one more
assistant text event … then step 3 again"; cap check "`continuations` already equals `CONTINUATION_CAP`").
Proposed-edit: "A Stop that always blocks, with `--max-turns` 1: `error_max_turns`, …".

### C3 — No oracle fails when the fake omits a hook event the delta now requires
Location: design.md § Correctness Properties AC-1.2, AC-1.5
Defect: the AC-1.2 oracle bounds hook events from above ("only SessionStart hook events come before the first
`system/init`; without it, no other hook event appears"), and AC-1.5's oracle does not say whether the flag is given;
a fake that writes no SessionStart hook event without the flag (the iteration-01 best-practice B1 fix, D6 item 1), or
no PreToolUse/Stop hook event with it, passes both.
Evidence: design.md § D4 last paragraph, § D6 items 1 and 3; the two oracle rows.
Proposed-edit: AC-1.2 oracle, append "Without the flag, each SessionStart entry has one `hook_started` and one
`hook_response` before `system/init`; with it, each PreToolUse and Stop entry that ran has both too."

## D — Minor nits (optional)

### D1 — `CONTINUATION_CAP` is a design symbol used undefined in requirements.md
Location: requirements.md § AC-1.7; design.md § Components, § D3
Defect: the requirement names `CONTINUATION_CAP` with no glossary entry; the Components row does not list it; D3 gives
its value only through the quote "eight times in a row".
Proposed-edit: add `CONTINUATION_CAP` to the `fake_claude.py` Components row; requirements.md AC-1.7 "unless Stop
hooks have already continued it as many times in a row as the client's cap allows (`CONTINUATION_CAP`, …)".

### D2 — D4 states no exit code for a settings-source `FakeInputError`
Location: design.md § D4 "Sources", "Merge"
Defect: D1, D2 and D3 each give exit 2 for their errors; D4's two `FakeInputError` sentences give none, while AC-1.2's
exception reads "when the fake refuses with exit 2".
Proposed-edit: in the module paragraph after the subclasses: "`main` exits 2 on every `FakeClientError`."

## Residuals

None.

A: 0, B: 0, C: 3, D: 2

Verdict: READY
