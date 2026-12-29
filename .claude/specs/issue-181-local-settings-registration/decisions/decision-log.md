# Decision Log

## DL-001 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M: one component (`src/hooks/`) with one design choice, the form of a full local registration beside the per-host record.
**Driver:** Issue #181 body `Tier: M`; `proportionality.md` tier M row (a fix across several functions of one component with a design choice).
**Alternatives considered:** S — rejected, a new registration form and a changed check contract are a design choice, not a bounded local fix.
**Evidence:** issue #181 `## Ask`; `src/hooks/hooks.py` `local_registration`, `registration_check`, `_add_per_host_entries`
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-002 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1: the checks need no mode record; they judge the file that registers. A `.claude/settings.json` holding framework entries is the committed install, judged as today; otherwise the local settings file must hold the full registration.
**Driver:** #177 (N1), which owns the mode record, is open and unspecified; AC-2 and AC-4 are stated in terms of which file registers.
**Alternatives considered:** read a mode record N1 writes — rejected, it makes #181 wait on #177 and a check that reads the registering file needs no mode.
**Evidence:** issue #181 `## Open questions`, AC-2, AC-4; issue #177 `## Open questions` (mode record location undecided)
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-29T01:35:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2: a framework registration in both `.claude/settings.json` and the local file's full form is drift; `registration --check` reports it and exits non-zero.
**Driver:** AC-3 (each harness event runs its gates exactly once); Claude Code documents that the same handler in several settings files "runs once" but defines no equality rule, so the design cannot rely on it.
**Alternatives considered:** tolerate both — rejected, AC-3 would rest on an undocumented de-duplication.
**Evidence:** issue #181 `## Open questions`, AC-3; Claude Code hooks documentation, "runs once" sentence, as reported by the 2026-12-29 research burst
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-004 — 2026-12-29T01:43:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The full local registration carries its own trailing marker, stripped by `main` like `--per-host` and never stepping aside, so each `registration --local` form removes only the launcher hooks it wrote; the draft's unmarked full form is rejected.
**Driver:** UB-2 (`registration --local` keeps every key and hook it did not write); #96 AC-1.5, pinned by `test_local_registration_writes_removes_and_preserves`.
**Alternatives considered:** no marker, both forms removing every launcher hook — rejected, it deletes a pasted copy of the shared block that the command never wrote.
**Evidence:** design.md "Decision needed" item 1; `src/hooks/hooks.py` `_is_per_host_hook`, `main` marker stripping
**Supersedes:** none
**Artifacts touched:** design.md

## DL-005 — 2026-12-29T01:43:23Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Accept the draft's items 2, 3 and 5 to 8: the option `registration --local --no-commit`; a committed install is a `settings.json` holding a framework entry or failing to parse; exit 2 when nothing registers, 1 for drift, in the local-only judgement; one view per launcher hook; selftest's start line carries the local verdict; `--no-commit` in a committed install records and `--check` reports both files.
**Driver:** AC-1 to AC-4; UB-1 keeps the committed install's exit codes.
**Alternatives considered:** refuse `--no-commit` in a committed install — rejected, a refusal is a new interface the ask does not name.
**Evidence:** design.md "Decision needed" items 2, 3, 5, 6, 7, 8
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-29T01:43:24Z — issue-work-orchestrator — phase:DESIGN

**Decision:** AC-4's selftest FAIL applies to a checkout whose `settings.json` holds no framework entry; a committed install missing an event keeps today's `--check` exit 1 and selftest WARN.
**Driver:** UB-1; `src/hooks/MIGRATION.md` records a release (StopFailure) that required a re-paste, so a FAIL there turns every unrepasted install red.
**Alternatives considered:** the literal AC-4 on every checkout — rejected, it breaks UB-1.
**Evidence:** design.md "Decision needed" item 4; requirements.md AC-4
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md
