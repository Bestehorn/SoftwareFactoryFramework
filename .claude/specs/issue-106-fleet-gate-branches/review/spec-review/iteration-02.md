# spec-review — design iteration 02 (delta) — issue #106

Reviewed: `git diff 97286bf d0cadbf` of `requirements.md` and `design.md`, the fix sites of my iteration-01 findings,
and the restated texts against the code they cite. `requirements.md` 12,010 B (cap 20,000), `design.md` 48,875 B
(cap 60,000). No line number, byte count or duration entered either file.

## Iteration-01 A/B findings

- **A1 — RESOLVED.** design.md § Correctness Properties: `MESSAGE = st.text(alphabet=string.ascii_letters +
  " ;&|<>()#'", …)  # quoted: inert; no $`. None of its characters is in `FORBIDDEN_ANYWHERE = ("\\", "`", "$")`, and
  none is in the widened `FORBIDDEN_UNQUOTED = frozenset("<>()#{}*?[")`, which only matters unquoted anyway. `WORD`
  (`-_./:`) holds none of either set. So every `DRAIN` example satisfies the Glossary "Drain command" and AC-3.3.
  Every added `POISON` (`" ${ id; }"`, `" $x"`, `" {-f,x}"`, `" {a,b}"`, `" *"`) is appended after the last
  invocation, so each one is unquoted or holds `$`, and the property can fail.
- **B1 — RESOLVED.** P-AC3 moved to `test/test_gate_fleet_stop_properties.py`, which is unshipped and loads the gate
  by path "as `test/test_gate_framework_paths_contract.py` loads its gate". That file does this: it imports
  `hypothesis`, uses `spec_from_file_location`, and puts `src/hooks/` first on `sys.path`, then restores it.
  `hypothesis` is in `pyproject.toml`'s dev extras. `test/` is in `testpaths` (`src/hooks/tests`, `src/payload/test`,
  `test`), which `run_checks.py`'s `tests` group runs, so CI still runs the property. `test_fleet_gates.py` is now
  "pytest and the standard library only, and no sibling test module". `conftest.py` puts only `src/hooks` on the path
  (`HOOKS_DIR = Path(__file__).resolve().parent.parent`). § Acceptance Criteria Mapping, AC-3.1 to AC-3.4, names both
  files.
- **B2 — RESOLVED.** requirements.md AC-1.3: "WHEN the session-start gate gives a live fleet leg, or the issue-loop
  gate gives a live fleet leg in the fleet mode, the continuous-work contract …". This now agrees with AC-5.2 and with
  D3's `fleet_leg()` = `lib.mode_is_fleet(mode=mode) and ctx.live_fleet_leg()`.

C1 to C5 and D1 to D3 were applied as proposed:
- C1: the requirements § Residuals tool bullet, with K2 #110 named.
- C2: the Overview names #104's UB-1 and AC-2.3, and UB-4 reads "No Stop gate (#104's Glossary)".
- C3: the § Error handling clause, plus its Residuals line.
- C4: `lib.framework_follow_verdict` answers `lib.FollowVerdict(verdict=lib.FOLLOW, paths=(), more=0, runs=())`.
  That matches the `FollowVerdict` NamedTuple's fields, and `framework_follow_lines` prints `FOLLOW_MOVE` for FOLLOW.
- C5: § Files names the setup-claude.txt gate list (the "The gates the PreToolUse dispatcher runs" heading) and its
  Part 6 StopFailure paragraph, and setup-kiro.txt's **`preToolUse`** bullet. All three exist.
- D1 to D3: AC-1.4 "brake", the Glossary "one or more `-C <dir>`", and AC-3.1 "when the gates name one".

## Restated texts checked against the code (no finding)

- The literal oracles can fail.
  - `'Phase: PARKED'` is not in today's `_brake_message` "THE WAYS OUT" list (finished, handed off, not begun,
    proven pause), so AC-1.5's "after `THE WAYS OUT`" assertion tells the new text from today's.
  - Neither `CONTRACT`, `CONTRACT_TEXT` nor `REVISION_NOTICE.md` holds `Phase: PARKED` or `PARKED_ON:`.
  - The one existing "no run watchdog" (the brake's watchdog block) is not in the contract refusal that AC-1.3
    checks.
  - `FRAMEWORK REVISION {NEW_FRAMEWORK}` is the assertion `test_stop_gates.py` already makes (`NEW_FRAMEWORK =
    "9999.12.31-contract-9"`).
- The helpers the restated tests rely on all exist:
  - `hooks.dispatch(..., cwd=..., hooks_dir=..., *, host_root=...)`
  - `FleetArena.root` / `.host_root` / `.loop_decisions`
  - `test_reinject.HOOKS` and its `dispatch` helper
  - `test_stop_gates.HOOKS_DIR`
  - `hooks.EVENTS` holds `stop-failure`
  - the Stop event runs every gate and joins their stderr (only `pre-tool-use` breaks on a block), so the issue-loop
    text reaches the dispatcher tests' stderr.
- `FleetStopError(lib.FleetError)`: `hooklib.FleetError.__init__(self, message, details=None)`, so `details=None` is
  inherited (`coding-standards.md` §5, §6).
- The Rollback lever is real. `hooks.disabled_gates` reads `hooks.config.json` beside the dispatcher on every
  `dispatch`, and `kiro_hooks.py` dispatches with `hooks_dir=HERE`. `gate_framework_paths` lets a project write its
  own `hooks.config.json`.
- The scanner restatement is consistent in all five places:
  - the Glossary
  - AC-3.3
  - the D5 constants and the `simple_commands` rationale
  - the D6 stop text
  - § Security "Input handling"

  Every refused row added under "the expansions", "the globs" and "the refspecs" holds a `FORBIDDEN_ANYWHERE`
  character, an unquoted `FORBIDDEN_UNQUOTED` character, or a refspec other than `<B>` / `HEAD:<B>`. No allowed row
  of `test_a_stopped_leg_may_commit_and_push_its_branch` holds any of them.

## New findings

### C1 — AC-3.3's unquoted `}` clause has no row that fails without it
Severity: C
Location: design.md § Testing Strategy, `test_a_command_that_is_not_a_drain_command_is_refused`; § Correctness
Properties, `POISON`
Defect: The revision added `}` to AC-3.3 and `FORBIDDEN_UNQUOTED`, but no row or poison holds an unquoted `}` without
an unquoted `{`:
- every brace row (`git push {--delete,origin} <B>` …) and both brace poisons (`" {-f,x}"`, `" {a,b}"`) also hold `{`;
- in `git commit -m "${ rm -rf src; }"` the `}` is quoted, and the row is refused for its `$`.

So an implementation that leaves `}` out of `FORBIDDEN_UNQUOTED` passes the whole plan, although the row claims "one
row per clause". A lone `}` is inert in bash (brace expansion needs a matching `{`), so this is coverage, not
behaviour.
Proposed-edit: in that row's list, after "the globs `git add *.py`, `git add x?` and `git add [ab]`", insert "; the
lone brace `git add x }`".

### D1 — § Security "Trust boundary" now says the allow-list refuses every routed call
"it lets the leg save and park and refuses every shell and write call the matcher routes to it". The state-file write
and the drain command are shell and write calls the matcher routes, so read literally the sentence contradicts AC-3.2.
→ "…and refuses every other shell and write call the matcher routes to it."

## Residuals

None new from this lane. The design's three added residuals (the writable `BRANCH`, the unconstrained `<remote>`, and
the stopped leg outside the fleet mode) state no criterion and change none.

Verdict: READY — A+B = 0 — CLEAN
