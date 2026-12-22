# Test architect — design review, iteration 02 (delta)

## Iteration-01 findings

| Id | Status | Evidence |
|---|---|---|
| B1 | RESOLVED | Testing Strategy: P4 in `test/test_github_api_claim_label_properties.py`; P4 oracle "`hypothesis` (`test/`)"; § Files New lists it. |
| B2 | RESOLVED | D8: options in every case reaching the claimer; `c_only` by new option or differing output / non-`GET`; defaults with `socket.gethostname` monkeypatched in both compat suites (both already run in process with `monkeypatch`); Mapping UB-2. Remaining ambiguity: C1. |
| B3 | RESOLVED | Testing Strategy `test/test_forge_support.py`, `test/test_forge_gitlab_support.py`: a `Popen` recorder, every start before the first wait, argument order, kill and wait on the bound; § Files Changed. |
| B4 | RESOLVED | A `PRESENT_ROWS` row per D10 site with `--run-id`, host-id statement rows at the three AC-5.1 sites, release rows at the ambiguous-issue, RESOLVE, Step 8, Step 6 and issue-tracking sites; the span test. The new "after the close" clause: B10. |
| B5 | RESOLVED | AC-5.2 and D10 exempt the retire-by-host form; the span test skips "a release verb without `--claim-host`" only. |
| B6 | RESOLVED | requirements § Tests whose expectation changes and D8 name the `PRESENT_ROWS` row change. |
| B7 | RESOLVED | Golden start: another holder and an unreadable label, each with and without `--force`; golden release: "its 'none' variants included". |
| B8 | RESOLVED | GitLab exchanges: create `409` / re-read another; create error / re-read this claimer; create error / label absent. |
| C1–C4, D1, D2 | RESOLVED | Properties drawn from the test's own alphabet; payload claim-label tests load by path inside the body (the properties module: D1 below); golden claim-check non-`404` error; `test_retire_by_host` plain release; P2; Mapping AC-3. |

## New findings

### B9 — GitLab's `404`-on-retire branch has no test
Severity: B
Location: design.md § Testing Strategy (GitLab exchanges); requirements.md AC-3.1
Defect: D4's new rule (a retire answering `404` writes nothing more and exits 0) has a golden case on GitHub only; the GitLab exchanges name only "release keeping other assignees", GitLab retires through its own code path (by `id`, `plan#delete-a-project-label`), and no forge test can produce a concurrent retire.
Material-because: AC-3.1 as restated ("unless the label was already deleted when it retired") on GitLab — a GitLab release that runs the issue step after the `404`, or exits 1 on it, passes every named test.
Proposed-edit: GitLab exchanges: "release (keeping other assignees; a retire answering `404`, no further write)".

### B10 — AC-5.2's "after the close" has no test
Severity: B
Location: design.md § Testing Strategy (`test/test_wrapper_verb_instructions.py`); requirements.md AC-5.2
Defect: The rows assert the release verb is present at RESOLVE and work-issue Step 8, not that it follows the close; a text that releases before `update-issue` closes X passes every row and the span test.
Material-because: AC-5.2 "(then after the close)", added in this iteration (DL-013).
Proposed-edit: append to the bullet: "; at RESOLVE (both orchestrators) and work-issue Step 8, the release verb with `--run-id` stands after the close (`update-issue`) in the section's text, as `test_the_housekeeping_agent_tries_the_wrapper_before_a_cli` orders its steps".

## C and D

- C1 D8 golden cases: "every case that reaches the claimer" is undefined for a plain release with no claim label (D4 decides it without a claimer) and is not stated for the GitLab exchanges, whose expected label bodies name a host; a case without `--host` then depends on the test machine's `socket.gethostname()`. Restate: "argv gives `--host` and `--run-id` in every start case past D3 step 1 and every release case without `--claim-host`, golden and GitLab alike". No parity case is lost: a release that drops `in-progress` is already `c_only` (`_release_cases` docstring).
- C2 D9 `test_concurrent_claimers_leave_one_holder`: the re-read stops when a claim record comment first appears, and lists lag writes (DL-002 driver), so "exactly one" cannot see a loser's later comment. Restate: "... hold one, marked, naming the winner; that no loser posts one is golden P2's oracle".
- C3 D2 caps: no named test checks that a description at both caps stays within GitHub's 100 characters; an over-long one is a create error, which D3 step 5 turns into exit 1 for a valid claimer. Restate the claim-label bullet: "...; `description_of` at both caps is at most 100 characters".
- C4 D9: the oracle holds whether a loser is refused at D3 step 4 (the label already read) or step 5 (the create refused), so a run whose creates do not overlap does not exercise D1. Restate: "a loser may be refused at D3 step 4 or step 5; step 5's branches are proven by the golden lost-race and the GitLab create-error cases".
- C5 (spec-review lens) `prompts/setup-kiro.txt`'s auto-work hook prompt tells the agent to "claim each issue with the fail-closed `issue start <N>`"; it is outside AC-5.2's list and the span test (`clients/` only), while the release `auto-work.md` names carries `--run-id`, so a claim made as told is refused at that release (D4 row 2). Route per scope freeze: `## Residuals`, or D10's "Unchanged" sentence restated.
- D1 Testing Strategy properties bullet: "loaded by path" → "loaded by path inside each test body", so its red is an assertion, not a collection error.

## Coverage

| Criterion | Tests | Fails on the defect | Status |
|---|---|---|---|
| AC-1.1 | forge race (both), `run_together` support tests, GitLab create errors | yes | COVERED |
| AC-1.2 | golden, GitLab, forge | yes | COVERED |
| AC-1.3 | golden `writes`, GitLab, forge | yes (C2) | COVERED |
| AC-1.4 | golden, forge | yes | COVERED |
| AC-1.5 | golden and GitLab exit 2, defaults monkeypatched, claim-label tests, parity | yes | COVERED |
| AC-2.1 | golden (`--force`, unreadable label), forge | yes | COVERED |
| AC-2.2 | golden, GitLab refusals | yes | COVERED |
| AC-3.1 | golden (incl. `404`), GitLab, forge | GitLab `404` (B9) | GAP |
| AC-3.2 | golden, forge | yes | COVERED |
| AC-3.3 | golden, GitLab | yes | COVERED |
| AC-3.4 | golden, forge | yes | COVERED |
| AC-3.5 | golden, forge | yes | COVERED |
| AC-3.6 | steward, prefix pins | yes | COVERED |
| AC-4.1 | golden, GitLab, forge | yes | COVERED |
| AC-5.1 | `PRESENT_ROWS` (verb, host statement) | yes | COVERED |
| AC-5.2 | `PRESENT_ROWS`, span test | order after the close (B10) | GAP |
| UB-1 | golden claim-check | yes | COVERED |
| UB-2 | compat defaults, parity | yes | COVERED |
| UB-3 | golden start | yes | COVERED |
| UB-4 | golden release | yes | COVERED |
| UB-5 | steward, claim-label | yes | COVERED |
| UB-6 | golden refusals, exit-2 cases, marker | yes | COVERED |

E2E in CI: `forge_claim_race.py` is collected by `python_files = forge_*.py` in `test/forge/pytest.ini` and `test/forge_gitlab/pytest.ini`, run by the `forge` and `forge-gitlab` jobs. COVERED 20, GAP 2.

Verdict: NOT-READY
A: 0 B: 2 C: 5 D: 1
