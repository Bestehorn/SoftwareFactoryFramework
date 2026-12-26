# Standards review — design iteration 03 (delta) — issue #102

## Iteration-02 findings

- STD2-B1 — resolved. The Test-side helpers list now names `FakeHost.pr_remove_label` appending
  `("remove-label", (number, label))` to `calls`, and P2 says this change adds that record. Both match the code:
  `FakeHost.pr_remove_label` (`src/payload/test/test_merge_steward.py`) only calls `_maybe_fail` and edits `pr.labels`,
  and `trigger_ci` appends `("ci", branch)`. The added record breaks none of the existing rows, so "No existing row
  changes its expectation" holds. Every assertion on `world.host.calls` is an `in` or `not in` test except
  `test_dry_run_changes_nothing`'s `calls == []`, and under a dry run `_do` never calls `pr_remove_label`. The only
  other mention of `FakeHost` (`test/test_github_api_comment_marker_properties.py`) is in a docstring.
- STD2-C1 — resolved. D9 writes `git.is_ancestor(ancestor=sha, descendant=_landed_tip)`, which matches
  `Git.is_ancestor(self, ancestor: str, descendant: str)`.
- STD2-C2 — no edit was owed. No decision-log entry was appended this round, so no new timestamp needs checking.

## This round's text

I checked the D2 loop-batch sentence, D9's "dispatches no deploy" and `_do` sentences, D10's free-slot bullet, the
setting-1 case of the AC-2.7 row, and P3:

- Named parameters: the new call sites name their arguments (`trigger_deploy(sha=_landed_tip)`, `is_ancestor` above).
  D9's claim that `_do` forwards only positional arguments today is true: `Steward._do(self, what, action, *args)`
  calls `action(*args)`. D10's "(today: no batch in flight)" is true: `_landing_due` returns
  `not batches and self.check(number)[0]`.
- No line number, byte count, duration or other measurement was added.
- 120 columns: no line of design.md or requirements.md is longer than 120 characters. `wc -c` gives design.md
  47,732 B (cap 60,000) and requirements.md 15,471 B (cap 20,000).
- Decision-log coverage: every restatement this round falls under an existing entry. D10's slot rule is DL-010, and
  the D9 wording is DL-008. Only one table cell, below, leaves this out.

### STD3-D1 — the Decisions table's DL-010 row does not name D10
Severity: D
Location: design.md § Decisions (row "D3, D8, D15")
Defect: D10's third bullet now applies DL-010 ("at 1, a solo train in flight holds it"), but the table row that names
DL-010 lists only D3, D8 and D15. The decision is logged, so only the design's traceability is incomplete.
Proposed-edit: Replace "| D3, D8, D15 | At setting 1 a solo train in flight holds the one slot" with "| D3, D8, D10,
D15 | At setting 1 a solo train in flight holds the one slot".

CLEAN

A=0 B=0 C=0 D=1
Verdict: READY
