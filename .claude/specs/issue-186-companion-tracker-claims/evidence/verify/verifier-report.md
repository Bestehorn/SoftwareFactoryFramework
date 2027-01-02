# Verifier report — issue #186, cycle 1

Head under test: `61d73629584a6923b68b5c43a44c55b4a08f2da9` (branch `issue-186-companion-tracker-claims`, PR 235).
Tests run: `python scripts/run_tests.py --workers 1 <named files | -k>` from the worktree. Captures: `cycle1-*.txt`.

## Claims

| Claim | Command | Result | Capture |
|---|---|---|---|
| S1 whole suite green on the head | `github_wrapper.py get-run / get-jobs / get-logs 53242525812` | FAILED-TO-REFUTE: attempt 2 `completed`/`success`, head_sha = HEAD, 10 jobs success; verify 12823 passed, forge 60, forge-gitlab 53, installer-e2e 60+60, e2e 3; no SKIPPED/XFAIL | cycle1-ci.txt |
| W1 C1 `bound_companion`, `remote_location` | M1 mode check, M2 drive prefix, M3 toplevel check | FAILED-TO-REFUTE: 4, 2, 2 failed on assertions | cycle1-mutant-w1-m1..m3.txt |
| W1 C2 `companion_mode` / `_recorded_root` | M4 no root record, M7 except re-raises | FAILED-TO-REFUTE: 4 failed; 1 failed (`test_an_unreadable_record_reads_as_no_record`) | cycle1-mutant-w1-m4.txt, -m7.txt |
| W1 KIRO clause, close-session AC-6.1 | M5, M6 text mutants | FAILED-TO-REFUTE: 1, 1 failed | cycle1-mutant-w1-m5.txt, -m6.txt |
| W2 C3 GitHub `_route` (AC-2.x, 3.1, 3.2, 8.1) | M1 route revert; M2 destination; M3 equal id; M4 name precheck; M5 full_name; M6 marker; M7 host; M8 checklist handler; M9 claims_place kept; M10 tracker record; M12 team-place name check | FAILED-TO-REFUTE: 237, 3, 6, 12, 18, 6, 6, 4, 12, 7, 4 failed (assertion or fake-host `pytest.fail`) | cycle1-mutant-w2-m1..m10.txt, -m12.txt |
| W2 C3+C4 tracker classification | M11/G8 `_is_tracker` always True, both wrappers | FAILED-TO-REFUTE: 50 failed | cycle1-mutant-w2-m11-g8.txt |
| W2 C4 GitLab `_route` | G1 revert, G1b; G2 foreign write; G3 origin host; G4 equal id; G5 path_with_namespace; G6 marker; G7 label-create handler | FAILED-TO-REFUTE: 35, 99, 3, 2, 18, 36, 18, 2 failed | cycle1-mutant-w2-g1..g7.txt, -g1b.txt |
| W2 C5 `gate_claim` (AC-5.1) | H1 drop `not companion_mode` | FAILED-TO-REFUTE: 3 unit failed; e2e row `test_a_gate_started_from_the_target_logs_under_the_companion` failed on its assertion (first run ended on a `git worktree add` timeout under host load, rerun failed for the right reason) | cycle1-mutant-w2-h1.txt, -h1-e2e.txt |
| W2 C6 `gate_filing` (AC-4.2) | H2 `_files_on_the_companion` False; H3 `wrapper=True`; H4 all->any | FAILED-TO-REFUTE: 2, 1, 1 failed | cycle1-mutant-w2-h2..h4.txt |
| W3 C7 texts (AC-4.1, 7.2, 7.3) | A: work-issue Refs URL, issue-tracking "takes only the pull request", intake `Target:` line, intake "never used" | FAILED-TO-REFUTE: all 4 killed | cycle1-mutant-w3-a.txt |
| W3 AC-7.1 deletion | C: drop "and the backlog is the companion's open issues" from auto-work.md | FAILED-TO-REFUTE: 1 failed (`no Companion bound text of it says 'open issues'`) | cycle1-mutant-w3-c.txt |
| W3 AC-7.1 owner | B: "companion's"->"target's" in auto-work.md and close-session.md Step 2; "companion issue X"->"target issue X" in work-issue.md Step 2 claim | **REFUTED (F1)**: `test_companion_texts.py` + `test_no_commit_work_texts.py` 80 passed, exit 0 | cycle1-mutant-w3-b.txt |
| Vacuity (step 3) | Grep of `git diff e6cbfa4 HEAD` over the test files for skip/xfail/importorskip/deselect/assert-free tests; removed asserts read | FAILED-TO-REFUTE: none added; each removed assert replaced or restructured; MODE_READ change sanctioned by task 2.2; CI logs hold no SKIPPED/XFAIL | cycle1-ci.txt |
| Red captures (step 4) | Read `evidence/red/wave-1..3.txt` | FAILED-TO-REFUTE: 16, 587, 11 failed, all AssertionError or fake-host `pytest.fail`; no import or collection error | evidence/red/ |
| Coverage of the change (step 5) | 11 paired files with `--coverage` | **REFUTED (F2)**: changed lines missed in `github_wrapper.py` and `gitlab_wrapper.py` (below); install_mode.py, gate_claim.py, gate_filing.py, hooklib.py added hunks hit (hooklib 1401-1402 hit by `test_framework_root`, W1-M7) | cycle1-green-and-coverage.txt, cycle1-green-rerun.txt |

Green run: `1 failed, 1596 passed in 2822.37s`. The one failure,
`test_an_uncompared_companion_refuses_every_tracker_verb[companion-id-not-an-integer-get-issue]`, raised
`OSError: [WinError 1455] The paging file is too small` in the `git_init` fixture; rerun alone: `1 passed`
(cycle1-green-rerun.txt). CI ran the same test green on the head (S1).

## Findings

**F1 — AC-7.1 (and UB-2, UB-6): the tracker's owner is not pinned.** `test_the_companion_tracker_at_each_site`
searches the Companion bound texts for the phrase `open issues` and the claim span `start-issue <N> --run-id <run id>`
without the word that names whose tracker it is. Mutant W3-B rewrote three sites to run the backlog and the claim
on the TARGET (auto-work.md non-negotiable 3, close-session.md Step 2, work-issue.md Step 2 claim); the paired texts
tests stayed green (80 passed). A text telling a worker to claim on, or take the backlog from, the target passes
the AC-7.1 test.

**F2 — UB-1 / UB-2 (design C3 and C4 step 2): changed wrapper branches no test exercises.** In the coverage run:
`github_wrapper.py` 957 (`except install_mode.NotAGitRepositoryError: return None`) and 962-963
(`except install_mode.CompanionRecordError as error: raise GitHubAPIError(message=error.message)`) in
`_companion_checkout`; `gitlab_wrapper.py` 952-953 (`except install_mode.InstallModeError as error:
raise GitLabAPIError(message=str(error))`). All are added by the change (`git diff` against merge base
`e6cbfa4`). No test under `test/`, `src/payload/test/` or `src/hooks/tests/` names `CompanionRecordError`,
`NotAGitRepositoryError` or `_companion_checkout` for either wrapper. Deleting or inverting these branches is
caught by no test.

## Tree restoration

Every mutant was reverted before the next one. After the last (W3-C): `sha256sum -c tmp/verify-sha-before.txt`
printed `OK` for all 14 production and text files mutated in this cycle, and `git diff --quiet -- src clients test`
succeeded. Nothing committed or pushed; `.kiro/` untouched. My `tmp/verify-*.txt` files are deleted. Remaining
`git status` entries not written by this verifier: `decisions/decision-log.md` (modified) and
`review/*/diff-iteration-01.md` (untracked).

REFUTED F1 F2
