# Standards review — design iteration 02 (delta) — issue #102

## Iteration-01 findings

- STD-B1 — resolved: design.md § User Prompts quotes the issue's Ask and draft acceptance criteria verbatim, the same
  blocks as requirements.md § User Prompts.
- STD-C1 — resolved: D3 writes `reverify(trunk=trunk)` and `flight = finish(trunk=trunk)`; D9 says `_do` forwards
  keyword arguments as well (`action(*args, **kwargs)`).
- STD-C2 — resolved: DL-011 records the own-repository choice and its alternative; the Decisions row D14 names DL-011.
- STD-D1 — resolved: D13 names the sections in docstrings as `issue #102 design D<n>`.
- STD-D2 — resolved: D0 reads "read from `src/payload/scripts/merge_steward.py` at 949034c".

Only the three findings below break a rule in the changed text. Both artefacts are within the tier-M caps and 120
columns.

### STD2-B1 — P2 says `FakeHost.calls` records label removals; today it records none
Severity: B
Location: design.md § Correctness Properties P2; § Testing Strategy (Test-side helpers)
Defect: P2 asserts on "`FakeHost.calls`, which records each `pr_remove_label`". But `FakeHost.pr_remove_label`
(`src/payload/test/test_merge_steward.py`) only calls `_maybe_fail` and edits `pr.labels`, and appends nothing to
`calls`: only the CI dispatch, the deploy, issue creation and the tick dispatch append. The helper list does not name
the change either.
Material-because: AC-3.3 ("leave its PRs queued with their labels and queue times"). As written, P2's clause against
removing `queue` can never fail, so a tick that removes `queue` and adds it again passes. The sentence also contradicts
the code it describes (`no-guessing.md`).
Proposed-edit: In P2 replace "and `FakeHost.calls`, which records each `pr_remove_label`, holds no removal" with "and
`FakeHost.calls` holds no removal". In the Test-side helpers list add "- `FakeHost.pr_remove_label` — also appends
`("remove-label", (number, label))` to `calls`, as the CI dispatch appends `("ci", branch)`; today it records no
removal."

### STD2-C1 — D9's new ancestry call is positional
Severity: C
Location: design.md § D9 (first bullet)
Defect: "`git.is_ancestor(sha, _landed_tip)`" is a call site added in this revision, and it is positional.
`coding-standards.md` rule 4 requires named parameters, and D4 says "Every call site names its arguments". Here the
argument order alone decides which commit must contain the other (`Git.is_ancestor(self, ancestor, descendant)`).
Proposed-edit: Replace "`git.is_ancestor(sha, _landed_tip)`" with "`git.is_ancestor(ancestor=sha,
descendant=_landed_tip)`".

### STD2-C2 — DL-009's timestamp is later than the time of this review
Severity: C
Location: decisions/decision-log.md § DL-009
Defect: DL-009 is stamped 2026-12-26T15:45Z, but DL-010 and DL-011 come after it and are stamped 15:08Z. `date -u`
printed 2026-12-26T15:18Z during this review, so DL-009's stamp is a time that had not yet come.
Proposed-edit: none to DL-009, because the log is append-only (`agent-state-convention.md` §2 rule 1). Each later
entry takes its timestamp from the clock, in the same call that appends it.

NOT-CLEAN (0 A, 1 B)

A=0 B=1 C=2 D=0
Verdict: NOT-READY
