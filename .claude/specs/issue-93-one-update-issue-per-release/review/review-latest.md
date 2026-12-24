# Design review — latest consolidation (issue #93)

Iteration 01, six lanes: spec-review-agent 0 A / 3 B, standards 0 A / 1 B, best-practice 0 A / 2 B, security 1 A / 3 B,
devops 0 A / 4 B, test-architect 1 A / 5 B. 2 A and 18 B across 6 lanes → 16 root causes. Verdict: NOT-READY.
Iteration 02: 0 A / 2 B (test-architect only), section "Iteration 02 (delta)". Verdict: NOT-READY.

## Root causes (every A and B, with the lane ids that report it)

1. The hold fails open at the merge (security A1, spec B2, devops C2): merge only after `hold-check` exits 0 or 13;
   `hold-check` takes no lock (it writes no record); AC-4.2 and AC-8.2 restated to agree.
2. The end-to-end check assumes a repository per test (test-architect A1, devops B3): the suites give one repository
   per session; restate the setup as the session repository and order the steps so the hold runs before the claim
   race (1, 3, 2, 4, 5), or release the winner's claim before the hold step.
3. The race helper cannot start the script in two clones (test-architect B1, devops C3): restate the race tool and
   add the helper change of both `ephemeral.py` files (a working directory per process) and their tests to Files.
4. The takeover's ancestry test needs a commit never fetched (spec B3, best-practice B2): fetch the branch ref after
   `ls-remote`; map `merge-base --is-ancestor` exits 0 / 1 / other explicitly.
5. The empty lease does not refuse a push of the same commit (best-practice B1): on the create push only the `*`
   porcelain flag counts as accepted, `=` is refused; restate E2E step 5 and AC-10.2.
6. The ordinary SELECT path can claim an update issue (spec B1): steps 1 to 4 never claim an issue labelled
   `framework-update`.
7. A failed `take` leaves its local lock (standards B1, spec C3): which exits keep `.locks/issue-<N>.lock` and which
   release it, stated in D10.
8. The notes fetch can hand over a stored credential (security B1, best-practice C2, spec C4): the fetch carries
   `-c credential.helper= -c core.askPass=` as the listing does.
9. Tag messages are interpreted by the forge (security B2): each message in a fenced block longer than any backtick
   run inside it.
10. The retarget can lose the ask-mode label (security B3): the waiting label is added before the retitle.
11. A leftover duplicate can be taken (devops B1): `take` refuses an issue when a lower-numbered open update issue of
    the same tag exists.
12. Operability names claim-release paths that do not exist (devops B2): restate as the session's own close-out or an
    operator `release-issue`.
13. The E2E clones can authenticate as the developer (devops B4): the clones reset the credential helper list in the
    two-entry form `test/forge/ephemeral.py` uses.
14. No test checks either forge class's argv (test-architect B2): unit tests of `GitHubUpdateForge` and
    `GitLabUpdateForge` against a recording `WrapperRunner` for every row of the operation table.
15. No case sets the working tree apart from the trunk (test-architect B3): cases where the working tree's marker and
    `update.mode` differ from the trunk's.
16. Weak oracles (test-architect B4, B5): AC-1.5 asserts the exact provenance lines; the text tests assert the order
    of the SELECT step before "Returned work first" with its exclusions, the setup checklists and shipped-Python lists,
    and "Writers".

C and D findings of every lane are applied in the same pass where they restate or remove text.

## Iteration 02 (delta)

spec-review-agent READY, standards READY, best-practice READY, security READY, devops READY, test-architect 0 A / 2 B.
Every iteration-01 finding is resolved in all six lanes. Open: 2 B → 2 root causes, plus C/D restatements.

1. The AC-3.4 takeover case passes without the branch fetch (test-architect B1): the oracle asserts `take` exits 0
   and records `in-progress` with N and `<tag>`, and the remote stays X.
2. `labels` under a held lock has no case (test-architect B2): the AC-8.1/AC-8.2 oracle adds `labels` exiting 0 with
   its `label create` calls sent while another step holds the lock.

C/D in the same pass: the E2E script by its absolute path (best-practice C1, test-architect C1, devops D1, spec D2);
"during this step" (test-architect C2); D10 exit 1 goes on to select, rewrapped to 120 columns (standards C1);
`--no-auto-gc` on the notes fetch (standards C2); Operability "never taken" against Residuals (devops C1, spec D3);
the E2E setup commit made in clone A (devops C2); the Overview order waiting before lowest (devops D2, spec D1); the
existing `_invoke_together(..., directory=...)` form kept (spec C1); AC-5.1 aligned with D10 on the lowest-numbered
issue of its tag (spec C2); the GitHub clause of D5's fence sentence removed (security D1).

## Iteration 03 (delta)

spec-review-agent READY (C1), test-architect 0 A / 1 B: both name the same fix — the AC-5.1 text oracle names the
lowest-numbered open issue of its tag. Applied verbatim by the conductor in design.md § Correctness Properties. Every
lane's last verdict is READY or has only that restatement open. Verdict: APPROVED-AS-REVIEWED (DL-022).

## Tasks review 01

test-architect READY (C1 T-1.9's signature assertion, C2 two issue-search suites in the wave-1 green set),
spec-review-agent READY (C1 `test_wrapper_verb_instructions.py` in that set, paid for by dropping the per-task red
commands the wave red run covers; C2 `git diff --merge-base`; C3 the docs-deviation check). All applied by the
conductor in tasks.md.

## VERIFY 01 (head 073e2c3, CI run 51536975747)

security READY (C1), best-practice READY (C1), test-architect READY (C1), standards NOT-READY (B1, B2), adversarial
verifier REFUTED (F-1, F-2, F-3). 3 B-or-worse across 2 lanes plus the red CI run → 4 root causes, all in rework 1:

1. github.com's label list left just-created issues out (verifier F-1, the `forge` job): the reconcile and the
   suite's list reads wait, bounded, for what they expect (DL-024).
2. Positional keyword-capable arguments (standards B1, C1): named at the sites the change added.
3. A commit subject over 72 characters (standards B2): the series is rebuilt on a new branch (DL-025).
4. Two vacuous or missing oracles (verifier F-2, F-3): the AC-9.1 instruction pinned, the push that cannot run driven
   (DL-027).

C/D in the same pass: `delivery.*` refused as a refspec before the fetch (security C1); the worker phrases of
AC-3.2/3.3/3.5 (test-architect C1); the spec's Files row and T-1.14 (standards C2); host constants (standards D1).

## Residuals (left out of this change)

- devops residual: `take` does not check whether the trunk already carries the tag (new scope).
- best-practice C3: closing the duplicate with GitHub `state_reason` `duplicate` needs a new wrapper option.
- best-practice verify C1 and the single list reads of `take` and the skip check under list lag (DL-026, ledger).
