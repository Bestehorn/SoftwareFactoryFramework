# Standards review — design iteration 01 — issue #100

### STD-B1 — The steward's behaviour change can merge without its end-to-end check
Severity: B
Location: design.md § Overview (the two-parts paragraph) and § D13
Defect: D13 lets part 1 (D1 to D11, which changes how `Steward.plan`, `Steward.finish` and `after_red_train` treat a
queued PR) land on its own whatever Q-001's answer ("Part 1 does not depend on it"), so the runtime change can reach the
trunk before `test/forge/forge_merge_steward.py`, the end-to-end check requirements.md names, exists; `qa_log.md`
Q-001 offers that split only as the operator's second option.
Material-because: unmaintainable-by-rule always-test-e2e.md — "Every change that alters runtime behaviour ships an
automated end-to-end check … named in the spec's test plan together with the job that runs it."
Proposed-edit: In § Overview replace "part 2 (AC-5) needs the test token's new permissions (`qa_log.md` Q-001) and lands
once the token carries them." with "part 2 (AC-5) needs the test token's new permissions (`qa_log.md` Q-001); both
merge together." In § D13 replace "Part 1 does not depend on it." with "Part 1 is built and committed meanwhile and
merges with part 2, so the steward's new behaviour ships with its end-to-end check (`always-test-e2e.md`); it merges
alone only if the operator answers Q-001 by leaving the token as it is, and AC-5 then stays open on the issue."

### STD-B2 — D10's departure from the logging rule is not a recorded decision
Severity: B
Location: design.md § D10, § Decisions, § Residuals; decisions/decision-log.md
Defect: D10's choice is the conformant one (`Report.say` is the module's one reporting path: it carries the dry-run
prefix and fills `Report.lines`, which `test_merge_steward.py` asserts on; `merge_steward.py` imports no `logging`; and
converting the module is outside the ask, per design-principles.md rules 2 and 4 and proportionality.md's scope
freeze). But it is a choice between alternatives against coding-standards.md rule 3 ("Logging, not print"), and the
decision log and the Decisions table do not record it, and the module-wide deviation it inherits goes nowhere.
Material-because: unmaintainable-by-rule agent-state-convention.md §2 rule 4 (an entry is owed for "a design choice
between alternatives"); without the record, every later review raises coding-standards.md rule 3 again against each
new `Report.say` line.
Proposed-edit: (1) Append to decisions/decision-log.md: "## DL-008 — <ISO-timestamp> — spec-author — phase:DESIGN /
**Decision:** The steward's new report lines go through `Report.say`, not `logging`. / **Driver:** coding-standards.md
rule 3 against the module's one reporting path; converting the module is not in issue #100's ask. / **Alternatives
considered:** `logging` for the new lines only (two output paths in one CI log, no dry-run prefix, absent from
`Report.lines`); converting the module (outside the ask). / **Evidence:** `merge_steward.py` `Report.say`;
`test_merge_steward.py` assertions on `report.lines`. / **Supersedes:** none / **Artifacts touched:** design.md".
(2) Add a Decisions row: "| D10 | New report lines use `Report.say`, not `logging` | the module's one reporting path;
the print is pre-existing (DL-008) |". (3) Add to § Residuals: "`merge_steward.py` prints through `Report.say` where
coding-standards.md rule 3 asks for `logging`; converting the module is not in this ask (a findings-ledger row,
written with D11's)."

### STD-C1 — The pseudo-code shows positional calls
Severity: C
Location: design.md § D5, § D6
Defect: The pseudo-code calls `build(trunk, chosen)`, `build(trunk, [solo], solo=True)`, `eligibility(pr, landed,
ahead=…, closed)` and `_train_states(trains)` positionally. The design states named arguments only for
`overlap_exempt`, `_end_retry` and the `solo` keyword. coding-standards.md rule 4 requires named parameters at every
call site, and the module's existing calls (`self.land(batch, states, trunk, landed_upto)`) do not follow it, so they
are no model to copy.
Proposed-edit: After D5's pseudo-code add: "Pseudo-code: every new or changed call site names its arguments
(coding-standards.md rule 4), and `_train_states` is keyword-only, like `overlap_exempt` and `_end_retry`."

### STD-D1 — D8's last sentence does not parse
Severity: D
Location: design.md § D8
Defect: "this steward gives a PR an older one labelled a solo train" does not say what it means.
Proposed-edit: "this steward builds a solo train for a PR that an older steward labelled `retried_label`."

NOT-CLEAN (0 A, 2 B)

A: 0, B: 2, C: 1, D: 1
Verdict: NOT-READY
