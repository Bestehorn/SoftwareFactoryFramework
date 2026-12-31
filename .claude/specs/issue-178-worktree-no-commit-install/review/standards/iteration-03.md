# Standards review — design iteration 03, delta d045b4b..7aa746d (issue #178)

## Iteration-02 findings

- C3 CLOSED. D1 now factors the request and parse of `ignore_problems` into `_unignored(*, checkout, paths,
  command)`. Both verbs call it, so the code is reused, not repeated (`design-principles.md` item 2). R8 calls
  `_unignored` over the planned destinations only and states that `ignore_problems` and its `IGNORE_PROBES` are not
  used. The `command` keyword gives R8's lines the `worktree-install:` prefix.
  The signature takes keyword-only parameters (`coding-standards.md` item 4). It raises the module base
  `InstallModeError`, as `_read_bytes` and the instructions reader already do (`install_mode.py`), and that base
  holds `details=None` (items 5 and 6). It reuses the existing `CHECK_IGNORE` constant. The name `_unignored` is
  new in `src/`: the one match is the test function `team_token_unignored`.
- D3 CLOSED. The Inputs line reads DL-001 to DL-019.

## New findings

### C4 — How `ignore_problems` keeps its failed-run reason once `_unignored` raises is not stated
Severity: C
Location: design.md § D1 (the paragraph on the readers shared with `companion bind`)
Defect: Today `ignore_problems` returns its failed-run line as one item of its list, and `_companion_problems`
extends its collected reasons with that list (`install_mode.py` `ignore_problems`, `_companion_problems`). Under D1,
`_unignored` raises instead. "`ignore_problems` keeps its probes and its reasons" holds only if `ignore_problems`
catches that error. If the error escaped, `_companion_problems` would lose every reason it had already collected, and
the bind's behaviour would change. The existing `_collected` already does this catch, but the design does not name
it.
Proposed-edit: in D1 replace "`ignore_problems` keeps its probes and its reasons;" with "`ignore_problems` keeps its
probes and its reasons, the failed run's line among them (`_collected` over `_unignored`);".

### D4 — The Inputs line stops at DL-019
Severity: D
Location: design.md § head ("Inputs: … `decisions/decision-log.md` DL-001 to DL-019")
Defect: DL-020 to DL-022 record decisions on design.md (Artifacts touched: design.md), but the Inputs line does not
include them.
Proposed-edit: "`decisions/decision-log.md` DL-001 to DL-022".

## Other delta text

The other changed text breaks no project rule:
- Behaviour step 2 now reads only the sources it keeps, after R4 to R6, and R9 judges the settings file once it is
  read. This agrees with R5 ("named and never read") and with DL-022.
- U5 reuses `test_install_mode_companion.py` `make_directory_link`, which exists. It adds no third copy of the
  helper.
- D5 now says "owner-only on POSIX". The data-flow table is split into more rows with the same values, the E2E
  paragraph is only rewrapped, and one Residuals wording was cut. None of these changes behaviour.
- Nothing in the delta adds a line number, measurement or new acceptance-criterion id (`proportionality.md`).
- `## Residuals` is nine lines (cap 10).
- design.md is 41,479 B and requirements.md is 14,925 B (caps 60,000 / 20,000).
- DL-020 to DL-022 follow the entry schema of `agent-state-convention.md` §2: one-line Decision, Driver and
  Evidence, each with cited evidence.

Verdict: CLEAN (0 A, 0 B)
