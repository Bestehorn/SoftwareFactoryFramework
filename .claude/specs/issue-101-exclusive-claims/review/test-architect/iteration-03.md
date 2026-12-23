# Test architect — design review, iteration 03 (delta dc75450..7d37120)

## Iteration-02 findings

| Id | Status | Evidence |
|---|---|---|
| B9 | RESOLVED | Testing Strategy, GitLab exchanges: "release (keeping other assignees; a retire answering `404`, no further write)"; Data flow "retire answers 404 -> exit 0, no further writes". An exchange list whose label `DELETE` answers `404` and holds no later request fails a GitLab release that runs the issue step after it or exits 1. |
| B10 | RESOLVED | Testing Strategy, `test/test_wrapper_verb_instructions.py`: the release verb with `--run-id` after `update-issue` at RESOLVE (both orchestrators) and work-issue Step 8, by text position. The oracle can fail: `## RESOLVE` in both orchestrators and `WORK_ISSUE_STEP_8` each hold one `update-issue` close and no release verb today, so a text that releases before the close fails the order test, and one with no release fails the `PRESENT_ROWS` row. Moving from sub-step index to text position is stated (`Section.sub_steps` splits on `SUB_STEP_RE`, and these sections have no such steps). |
| C1 | ACCEPTED, corrected (DL-016) | `_release_cases`: `exit-0/not-claimed-writes-nothing`, `exit-0/your-assignment-without-the-label` and `exit-1/not-found` set no `c_only`, and none drops `in-progress`, so my claim that no parity case is lost was wrong. D4 ("Only a plain release whose claim label exists resolves the claimer") and D8 keep them as parity cases with no dependence on the host name. |
| C2 | RESOLVED | D9: "hold one, marked, naming the winner"; that no loser posts a claim record comment is proven by the golden `writes` (P2). |
| C3 | RESOLVED | Claim-label bullet: "`description_of` at both caps is at most GitHub's 100 characters". |
| C4 | RESOLVED | D9: a loser may be refused at step 4 or step 5, with step 5's branches proven by the golden lost-race and the GitLab create-error cases. |
| C5 | RESOLVED | D10 and AC-5.2 (DL-017) name the `auto-work.kiro.hook` prompt. It is a claim site, so "one `PRESENT_ROWS` row per D10 site" gives it a start-verb row. The module already bounds `SETUP_KIRO` sections (`STEP_F_SETUP_KIRO`, `FILING_RULE_SETUP_KIRO`), which matters because the span test reads `clients/` only. |
| D1 | RESOLVED | Properties bullet: "loaded by path inside each test body". |

## New findings

None at A or B. The changed text keeps every named seam real: `_load_by_path` and the `read_bytes` pin in `test_github_api_comment_marker.py` (the precedent for the merged claim-label module), `_REUSED` in `test/forge_gitlab/ephemeral.py`, and `_fake_subprocess_run` in `test/test_forge_support.py` (the recorder precedent for the restated cleanup on "cannot start or outlives the bound").

## C and D

- C1: D2's new macOS sentence says a defaulted host longer than `CLAIMER_HOST_MAX_LENGTH` "is refused naming `--host` (AC-1.5)". D8's defaults test says only "an invalid name is refused naming `--host`". An example that breaks the pattern satisfies that test, so a `resolve_claimer` that checks the pattern but not the cap passes every named test: on GitHub the over-long description then fails at the create (D3 step 5) with an error that does not name `--host`. Restate D8: "an invalid name, one outside `CLAIMER_ID_RE` and one a character over `CLAIMER_HOST_MAX_LENGTH`, is refused naming `--host` and writes nothing".
- C2: D2's new `claimer_of` clause (DL-018: an id over its cap reads as no claimer) has no named oracle, because P4's "invalid ids refused" names no function. Restate P4's Property cell: "... invalid ids refused by `claimer_host` and `claimer_run`, and a description holding one read by `claimer_of` as `None`". The properties module already draws ids one character past the cap.

## Coverage

| Criterion | Tests | Fails on the defect | Status |
|---|---|---|---|
| AC-1.1 | forge race (both), `run_together` support tests, GitLab create errors | yes | COVERED |
| AC-1.2 | golden, GitLab, forge | yes | COVERED |
| AC-1.3 | golden `writes`, GitLab, forge (marked comment naming the winner) | yes | COVERED |
| AC-1.4 | golden, forge | yes | COVERED |
| AC-1.5 | golden and GitLab exit 2, defaults with `socket.gethostname` monkeypatched, claim-label tests (caps within 100), parity | yes (over-cap default: C1) | COVERED |
| AC-2.1 | golden (`--force`, unreadable label), forge | yes | COVERED |
| AC-2.2 | golden, GitLab refusals | yes | COVERED |
| AC-3.1 | golden and GitLab (each with a retire answering `404`), forge | yes | COVERED |
| AC-3.2 | golden, forge | yes | COVERED |
| AC-3.3 | golden, GitLab (other assignees kept) | yes | COVERED |
| AC-3.4 | golden, forge `test_retire_by_host` | yes | COVERED |
| AC-3.5 | golden, forge `test_retire_by_host` | yes | COVERED |
| AC-3.6 | steward adapters, prefix pins | yes | COVERED |
| AC-4.1 | golden, GitLab, forge | yes | COVERED |
| AC-5.1 | `PRESENT_ROWS` (verb with `--run-id`, host statement) | yes | COVERED |
| AC-5.2 | `PRESENT_ROWS` (including the `setup-kiro.txt` Metadata bullet and hook prompt), span test, order after `update-issue` | yes | COVERED |
| UB-1 | golden claim-check (non-`404` error exits 1) | yes | COVERED |
| UB-2 | compat defaults, parity (absent-label release cases stay parity) | yes | COVERED |
| UB-3 | golden start | yes | COVERED |
| UB-4 | golden release | yes | COVERED |
| UB-5 | steward, claim-label | yes | COVERED |
| UB-6 | golden refusals, exit-2 cases, marker | yes | COVERED |

E2E in CI: `forge_claim_race.py` is collected by `python_files = forge_*.py` in `test/forge/pytest.ini` and `test/forge_gitlab/pytest.ini`, and the `forge` and `forge-gitlab` jobs run it. COVERED 22, GAP 0.

Verdict: READY
A: 0 B: 0 C: 2 D: 0
