# Spec review, iteration 02 (lane spec-review, delta) — issue #102

Iteration-01 findings, all resolved as intended: B1 (AC-4.1, AC-4.2, the glossary's free slot, D1's meaning, D3's loop
and bullet, D8 "Whom it waits for", D15, the AC-4.2 row, DL-010); B2 (the setting-3 row splits the lowest-red and
moved-trunk oracles); C1 (D9 "and whenever it returns False"); C2 (AC-2.6 "at most one deploy (`trigger_deploy`)", D9's
GitLab bullet, D13's GitLab comment, both matching the template's DEPLOY SUPERSESSION text); D1 (the row relabelled);
D2 (the Scope line, D14's docstring sentence). At setting 1 the new loop, D8's same-base wait and D10's free slot
reproduce merge_steward.py `tick` (`if self.finish(trunk)`), `_finish_solo(beside=in_flight)` and `_landing_due`
(`not batches and self.check(number)[0]`): a solo train is built only by a plan on an empty stack, so the one ordinary
batch beside it has its base. The rows other lanes changed (AC-1.5 second case, AC-2.5 with PR 4, AC-2.7 full stack,
AC-4.4 setting-2 case, setting-3 moved trunk) were traced through D3, D5, D6 and D8 and hold.

### C1 — D9 describes `_do` as forwarding keyword arguments, which it does not today
Severity: C
Location: design.md § D9 (the `_deploy_landed` bullet)
Spec text: "one `trigger_deploy(sha=_landed_tip)` through `_do`, which forwards keyword arguments as well
(`action(*args, **kwargs)`)"
Defect: the sentence states as a fact a property the code lacks and does not say D9 adds it.
Evidence: merge_steward.py `Steward._do(self, what, action, *args)` calls `action(*args)`.
Proposed-edit: "through `_do`, which D9 extends to forward keyword arguments (`*args, **kwargs`, `action(*args,
**kwargs)`; today it forwards positional ones only)".

### C2 — P2's queue-time oracle relies on a recording `FakeHost` does not make
Severity: C
Location: design.md § Correctness Properties P2; § Testing Strategy (test-side helpers)
Spec text: "`FakeHost.calls`, which records each `pr_remove_label`, holds no removal of `queue` from such a PR"
Defect: `FakeHost.pr_remove_label` calls `_maybe_fail` and edits the PR's labels. It appends nothing to `self.calls`,
which holds only `("create", …)`, `("ci", …)`, `("deploy", …)` and `("tick", …)` entries. If the sentence is taken as
already true, the assertion passes whatever the steward removes, so AC-3.3's "queue times" clause stays unobserved
(test-architect iteration-01 C4).
Evidence: src/payload/test/test_merge_steward.py `FakeHost.pr_remove_label`, `FakeHost.calls`. The one exact `calls`
assertion, `test_dry_run_changes_nothing`, runs a dry run, which makes no host write, so adding the recording breaks
no existing row.
Proposed-edit: P2: "…and `FakeHost.calls`, into which this change makes `FakeHost.pr_remove_label` record
`("remove_label", (number, label))`, holds no removal of `queue` from such a PR." Test-side helpers, add:
"`FakeHost.pr_remove_label` records its call in `calls` (P2)."

CLEAN
Verdict: READY
A=0 B=0 C=2 D=0
