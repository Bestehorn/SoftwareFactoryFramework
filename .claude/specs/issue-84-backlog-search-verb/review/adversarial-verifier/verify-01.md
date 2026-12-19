# Adversarial verification 01 — issue #84 `issue search`

Tree under test: `issue-84-backlog-search-verb` at ac41a1c (waves cee0227, 29e06b4, ac41a1c), cut from origin/main
b2e434a. Captures are under `evidence/verify/`, regenerated in this pass; no prior capture was trusted.

| Id | Claim | Command | Result | Capture |
|---|---|---|---|---|
| S1 | Whole suite green on ac41a1c | `git branch -r --list "origin/issue-84*"` and the branch's upstream: none pushed (upstream `origin/main`, ahead 13), so no CI run; the dispatch forbids a local full suite | OUTSTANDING: CI on the pushed SHA is the verdict | `full-suite.txt` |
| W1 | Wave 1 paired tests catch the contract, transport and caller-text behaviour | `run_tests.py` CC + TR + PR + VI (336 items) per mutant | FAILED-TO-REFUTE: M1a round merge concatenates (3 failed), M1b completes past the limit (2), M1c eager `page_responses` (4), M1d intake text reverted (4), M1e `refuse_usage` never refuses (10) | `mutant-wave-1.txt` |
| W2 | Wave 2 paired tests catch the adapters | `run_tests.py` GH + GL + CC + PR + both marker modules (356 items) per mutant | FAILED-TO-REFUTE: M2a GitHub `_admitted` always true (12 failed), M2b `is:pull-request` never searched (15), M2c `result_cap` dropped at the cap page (1), M2d GitLab opened/closed swapped (19) | `mutant-wave-2.txt` |
| W3a | The layout suites keep every forge case running | the four wave-3 suites, M3b: module-level `pytest.mark.skip` in both `forge_issue_search.py` | FAILED-TO-REFUTE: 2 failed, `test_nothing_keeps_a_forge_test_from_running` and its GitLab twin | `mutant-wave-3.txt` |
| W3b | `push_branch` returns the clone to the default branch | the four wave-3 suites, M3a: the `finally` checkout removed | OUTSTANDING: 82 passed locally. The only killer is the asserted `restored == repository.seed_sha` in `forge_issue_search._pull_request` and `forge_subcommands._push_branch`, which run only in F.1 | `mutant-wave-3.txt` |
| VS | No vacuous or dodged test | Grep of the 11 changed test files (95 test functions) for skip, skipif, xfail, importorskip, deselect, `collect_ignore`, `assert True`, commented tests | FAILED-TO-REFUTE: no match. The judges assert exact exit code, stdout and request list; GitHub fakes assert every route used; GitLab fakes script exact URLs | this report |
| R1 | Wave-1 red for the right reason | Grep of `evidence/red/wave-1.txt` | FAILED-TO-REFUTE: 182 failed / 150 passed; no ImportError, ModuleNotFoundError, collection error, SKIPPED, XFAIL or deselected; failures are AssertionError | `evidence/red/wave-1.txt` |
| R2 | Wave-2 red for the right reason | Grep of `evidence/red/wave-2.txt` | FAILED-TO-REFUTE: 103 failed / 253 passed; same scan empty; e.g. "a failed request exits 1: exit 2 ... invalid choice: 'search'" | `evidence/red/wave-2.txt` |
| R3 | Wave 3 has no red | tasks.md "Wave 3" | FAILED-TO-REFUTE: no red by design (the verb lands in wave 2) | n/a |
| G | Clean tree green | `run_tests.py --coverage <every wave's paired files + F.2 suites> --cov-fail-under=0` | FAILED-TO-REFUTE: 1429 passed, exit 0 | `green-confirm.txt` |
| U1 | UB-1/UB-2: neither `github_api/commands/issues.py` nor `github_api/families/search.py` changed | `git diff --name-only origin/main...HEAD` | FAILED-TO-REFUTE: neither listed | `green-confirm.txt` |
| U2 | UB-1, UB-2, UB-5 suites unedited and green | the same run: fork parity, both compat, both call, `test_github_api_search.py`, `test_github_wrapper_coverage.py`, `test_gitlab_api_properties.py` | FAILED-TO-REFUTE: green, standard-library scans included | `green-confirm.txt` |
| U3 | UB-3, UB-4 | marker `REFUSED_ARGV` rows and VI branch-phrase rows in the same run; M1d | FAILED-TO-REFUTE | `green-confirm.txt`, `mutant-wave-1.txt` |
| C0 | The two contract copies are one text | `cmp` of both `_search_contract.py` | FAILED-TO-REFUTE: identical | this report |
| V1 | AC-2.6 as D4/D5 fix it: an unusable answer exits 1 (GitHub "Any other shape is a `GitHubAPIError`"; GitLab "an answered item ... that lacks a field a hit reads, is a `GitLabAPIError`") | coverage in `green-confirm.txt`; M2e (i)+(iv) on the wave-2 paired run | REFUTED: no test executes GitHub `_issue_search.py` 163, 169, 177, 185, 212, 226, 250-251, 273, GitLab `_issue_search.py` 142, 150, 158, 181-182, or contract 342-343 (both copies). M2e survives, 356 passed. Under M2e a malformed GitHub search page reads as an empty complete page and the verb prints no hit and exits 10, the "no duplicate" answer; a GitLab item without its title prints with `""` and exits 0 | `green-confirm.txt`, `mutant-wave-2.txt` |
| V2 | AC-1.3/AC-1.4: an item with a null `user` names no author (no match for `--author`, its hits printed without one) | coverage; M2e (ii) | REFUTED: GitHub `_author_login` line 236 unexecuted; M2e makes a null `user` end the search with exit 1 and survives | `green-confirm.txt`, `mutant-wave-2.txt` |
| V3 | AC-1.3: an item answered without `text_matches` still prints its item hit | coverage; M2e (iii) | REFUTED: GitHub `_text_matches` line 271 unexecuted; M2e makes such an item exit 1 and survives | `green-confirm.txt`, `mutant-wave-2.txt` |
| F | Forge modules match D10 and AC-6.1/AC-6.2 | read `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py` | FAILED-TO-REFUTE by reading. Each module comments on its run's item, checks the closed issue, the PR/MR kind and the commit kind, each through a bounded wait (GitHub 600 s, GitLab 180 s, 10 s pause), with whole-hit equality; the absent word comes last, exits 10 with exactly `{"hits": [], "cut": []}`; GitLab asserts the `#note_` URL, the token user as author and the commit `web_url`. Their RUN IS OUTSTANDING: F.1's GitHub `forge` job fails on HTTP 401 for `SFF_TEST_TOKEN` (runs 50497982354, 50482188168, as the dispatch reports), which only the operator can replace | this report |

## Changed lines left unexecuted that refute nothing

- Contract `positive_count` 183-184, both copies: a non-integer `--limit`. argparse turns a `ValueError` from a type
  function into a usage error ("ArgumentTypeError, TypeError, or ValueError ... is caught": docs.python.org,
  argparse, `type`), so exit 2 and no request hold with or without the lines. AC-2.5's listed "limit below one" is
  exercised (lines 185-186 run).
- GitHub `_state` 264: a state outside D7's table, which design § Residuals prints as spelled; no criterion.
- The unexecuted lines of `transport.py`, `claim.py`, GitLab `issue.py` and both entry scripts all lie outside the
  change's hunks (`git diff -U0 origin/main...HEAD`).

## What closes the findings

V1 to V3 are test gaps in wave 2, not observed forge failures. The local API reference carries no search item schema,
so a null `user` or an absent `text_matches` was not shown to occur on github.com. Fake-host cases through `main`
close them (AC-5.1's form): a malformed search page and a malformed GitLab item, each asserting exit 1 and the request
list; a null-`user` item with and without `--author`; and an item without `text_matches`.

## Tree restored

Every mutation (M1a-M1e, M2a-M2e, M3a, M3b) was reverted with `git checkout -- <file>`. After each,
`git status --porcelain` printed only `?? .claude/specs/issue-84-backlog-search-verb/evidence/REPORT.md` and
`?? .claude/specs/issue-84-backlog-search-verb/evidence/verify/`, and `git diff --stat` printed nothing. HEAD is
ac41a1c. `evidence/REPORT.md` is not this verifier's: it appeared during the pass and was not touched. No `.coverage`
file and nothing in `tmp/` remains. Nothing was committed or pushed; `.kiro/` was not touched.

REFUTED V1 V2 V3
