# Design review, iteration 03 (delta), lane spec-review-agent (issue #93, tier M)

Iteration-02 findings, each checked at its fix site: C1 resolved (Testing Strategy: "`run_together`'s cases and the
existing `_invoke_together` cases keep passing unchanged: one `directory` for every argv stays the default"; the Files
row of both `ephemeral.py` says the same; the three `_invoke_together(..., directory=tmp_path)` cases of
`test/test_forge_support.py` keep their form). C2 resolved (AC-5.1 "the lowest-numbered open update issue of a tag";
D10 "The lowest-numbered open issue labelled `framework-update` of its tag, when it is without ..."). D1 resolved
(Overview "mode, issue, waiting, lowest, ...", the order of D6 step 2). D2 resolved (the E2E script by its absolute
path, built from `CHECKOUT`, which both `test/forge/ephemeral.py` and `test/forge_gitlab/ephemeral.py` define beside
`PRODUCT_WRAPPER`; the check takes its root from `Path.cwd()` in `framework_update_check.main`, so the clone as working
directory is the project root). D3 resolved (Operability "is not taken while its survivor is open (AC-3.6, Residuals)").

Fix sites checked with no material defect:
- The AC-3.4 oracle (X carrying its own commit, absent from the taker's clone, `take` exits 0 and the remote stays X)
  agrees with D6: without step 4's fetch, `merge-base --is-ancestor` on an absent X exits neither 0 nor 1, so the case
  fails as intended; with it, the push of X onto X is up to date and D6 step 8 accepts `=` on the takeover. git prints
  that `=` line under `--porcelain` with no `--verbose`: `transport_push` passes `verbose | porcelain` as the verbose
  argument of `transport_print_push_status`, whose up-to-date loop is guarded by `if (verbose)` (git `transport.c`).
  The same holds for AC-3.3's case "one at T (`=`, counted refused)".
- The AC-8.2 oracle (`labels` exits 0 with its `label create` calls sent under a held lock) and the AC-4.1/AC-4.2
  oracle ("also while another step holds the lock") agree with D3 and D8.
- D10's exit-1 sentence: after exit 1 the run keeps `.locks/issue-<N>.lock` and selects again; a re-selection of N
  stops at SELECT step 3, which drops an issue whose lock a live run owns
  (`clients/claude/agents/issue-work-orchestrator.md` "ACQUIRE THE LOCAL LOCK"), so no SELECT loop on N follows.
- The setup commit in clone A on the remote's current default-branch tip: the other modules of the session only push
  side branches from the fixture's clone (`push_branch`) and merge PRs into the default branch (`forge_subcommands.py`
  `merge-pr`), so the fixture's clone staying at the seed breaks none of them.
- The GitLab suite's concurrent start is `_REUSED._invoke_together` of `test/forge/ephemeral.py`, as the E2E text
  names it.
- D5's notes fetch with `--no-auto-gc`; D5's fence sentence with the GitHub clause removed; AC-5.1 against D10.

### C1 — The AC-5.1 oracle does not name the lowest-numbered rule AC-5.1 now states
Severity: C
Location: design.md § Correctness Properties (AC-5.1)
Defect: The iteration-02 edit added "the lowest-numbered open update issue of a tag" to AC-5.1 and D10, but the
oracle's phrase list (`framework-update`, `framework-update-awaiting-approval`, `claim-check` exit 3,
`framework_update_issue.py take <N> --run-id`, steps 1 to 4) does not include it, so a SELECT text that drops the rule
passes the text test; `take` still refuses such an issue (AC-3.6, exit 16), so behaviour is protected.
Proposed-edit: AC-5.1 oracle, replace "names `framework-update`, `framework-update-awaiting-approval`" with "names
`framework-update`, the lowest-numbered open issue of its tag, `framework-update-awaiting-approval`".

Verdict: READY
