# Test architect — design review, iteration 01

### B1 — Hypothesis properties placed in an installed suite
Severity: B
Location: design.md § Testing Strategy (claim-label bullet), § Files
Defect: P4's `hypothesis` properties go into `src/payload/test/`, a suite installed into projects.
Material-because: regression — `test/test_github_api_comment_marker_properties.py` (decision X1): "Hypothesis is a dev dependency, so this module lives in `test/` and is never installed into a project".
Proposed-edit: "`src/payload/test/test_{github,gitlab}_api_claim_label.py`: the examples; `test/test_{github,gitlab}_api_claim_label_properties.py`: P4 (X1)"; list both under § Files New.

### B2 — Default-claimer cases have no machine-independent seam; the c_only rule misses option cases
Severity: B
Location: design.md § D8 "Golden cases"; § Testing Strategy (invalid ids); § Acceptance Criteria Mapping UB-2
Defect: D8 gives every golden argv `--host`/`--run-id`, yet UB-2 maps to "golden cases without the options" and the strategy tests "an invalid defaulted host"; `GoldenCase` cannot fix `socket.gethostname()`; and a case giving a new option but refused before the label (not open, not found) is not `c_only`, so the fork answers exit 2.
Material-because: UB-2 and AC-1.5's defaulted half have no feasible test; `test_github_wrapper_fork_parity.py` fails.
Proposed-edit: "argv gives `--host` and `--run-id` in every case that reaches the claimer, each such case `c_only`; cases refused before it keep today's argv. The defaults are tested with `socket.gethostname` monkeypatched to a fixed name: in the claim-label tests (`resolve_claimer`: that host and `unnamed`; an invalid name refused naming `--host`) and in one compat test per wrapper where a start and a release without either option claim and release (UB-2)."

### B3 — Nothing proves `run_together` overlaps its processes
Severity: B
Location: design.md § D9 "Concurrency"; § Testing Strategy
Defect: The race rests on `_invoke_together` starting every process before waiting for any, and no test checks it; a serial `run_together` passes every assertion of `test_concurrent_claimers_leave_one_holder` (first wins, the rest refused at D3 step 4).
Material-because: AC-1.1 — the forge test cannot fail on a non-exclusive create under a serial harness.
Proposed-edit: add "`test/test_forge_support.py`: `_invoke_together`, `subprocess.Popen` replaced by a recorder, starts every argv as a list, no shell or `env`, before the first wait, and answers in argument order; `test/test_forge_gitlab_support.py` the same for the GitLab `run_together`."

### B4 — `test_claim_texts.py` cannot fail on two clauses of AC-5
Severity: B
Location: design.md § Testing Strategy (`test/test_claim_texts.py`)
Defect: It checks only `--run-id`; AC-5.1's host-id statement is unchecked, and a close or claim-removal site that never runs the release verb passes the span rule vacuously.
Material-because: AC-5.1, AC-5.2.
Proposed-edit: "each D10 section names its verb with `--run-id` — the start verb at the claim and re-claim sites, the release verb at the ambiguous-issue, RESOLVE, work-issue Step 8 and close-session Step 6 sites; the three AC-5.1 sites state that the claim records the host id; no code span in the D10 files runs a start verb, or a release verb without `--claim-host`, with an argument but without `--run-id`."

### B5 — The takeover span contradicts AC-5.2
Severity: B
Location: design.md § D10 work-issue Step 2; requirements.md AC-5.2
Defect: D10's takeover `release-issue <X> --claim-host <host>` passes no run id, which AC-5.2 and the span rule refuse, while D4 says `--claim-host` reads none.
Material-because: AC-5.2 is contradicted by the design's text, and the new test fails on it.
Proposed-edit: AC-5.2: "Every other start and release verb ..., but the retire-by-host form, which reads no run id (D4), SHALL pass the same run id; ...".

### B6 — A `PRESENT_ROWS` row breaks and is not listed
Severity: B
Location: requirements.md § Tests whose expectation changes
Defect: `test/test_wrapper_verb_instructions.py` `PRESENT_ROWS` holds `(STEP_6_CLAUDE, "issue label-remove")`; D10 replaces Step 6's `label-remove` with the release verb, so it fails; only the `ABSENT_ROWS` row is named.
Material-because: unmaintainable-by-rule `tests-must-not-fail.md` — an assertion changes only where the spec documents it.
Proposed-edit: append "and the `PRESENT_ROWS` row `(STEP_6_CLAUDE, "issue label-remove")` becomes `(STEP_6_CLAUDE, "issue release")` (D10)."

### B7 — No case for `--force` over a live claim or an unreadable claim label
Severity: B
Location: design.md § Testing Strategy (golden start, golden release)
Defect: The start list names "another holder" without `--force` and no label naming no claimer; the forge tests use neither.
Material-because: AC-2.1 ("names no claimer the wrapper can read", "`--force` SHALL NOT change this"), AC-3.2, AC-3.5.
Proposed-edit: golden start "... another holder, with and without `--force`; a label naming no claimer, with and without `--force` (exit 1, no write) ..."; golden release "each row of D4, its 'none' variants included".

### B8 — GitLab's create-error branches are untested
Severity: B
Location: design.md § Testing Strategy (GitLab exchanges)
Defect: Lost race, lost answer and create error with the label absent (D3 step 5) are named for GitHub only; GitLab keys on no status (D1) and the forge cannot produce a lost answer.
Material-because: AC-1.1, AC-1.2 on GitLab — a start that exits 1 after its create landed leaves no holder exiting 0.
Proposed-edit: "start (acquire; re-claim; another holder; create `409`, re-read names another; create errors, re-read names this claimer; create errors, label absent), release ...".

## C and D

- C1 P4: draw valid ids from the test's own alphabet and length, invalid ones holding a space, `=`, a line break, a leading `.`, `_` or `-`, or one character too many — never from `CLAIMER_ID_RE`.
- C2 Testing Strategy: load `claim_label.py` by path inside each test body (precedent `_load_by_path`), so red is an assertion, not a collection error.
- C3 golden claim-check: name a claim-label read answering an error other than `404` (exit 1; D5, UB-1).
- C4 D9: the issue's AC-3 ends "as the race test shows"; add the holder's plain release on a fresh issue (exit 0; label, in-progress label, assignment gone).
- D1 P2: golden `writes` lists every non-`GET`: "empty but for a refused create (D3 step 5)".
- D2 Mapping: "forge" for AC-3.1–AC-3.5 covers AC-3.2, AC-3.4, AC-3.5 only (D9).

## Coverage

| Criterion | Tests | Fails on the defect | Status |
|---|---|---|---|
| AC-1.1 | forge race | only if processes overlap (B3); GitLab (B8) | GAP |
| AC-1.2 | golden, GitLab, forge | yes | COVERED |
| AC-1.3 | golden, forge | yes | COVERED |
| AC-1.4 | golden, forge | yes | COVERED |
| AC-1.5 | golden, GitLab, claim-label, parity | defaulted host: no seam (B2) | GAP |
| AC-2.1 | golden, forge | `--force`, unreadable label (B7) | GAP |
| AC-2.2 | golden, GitLab refusals | yes | COVERED |
| AC-3.1 | golden, GitLab | yes (write order) | COVERED |
| AC-3.2 | golden, forge | yes | COVERED |
| AC-3.3 | golden, GitLab | yes | COVERED |
| AC-3.4 | golden, forge | yes | COVERED |
| AC-3.5 | golden, forge | yes | COVERED |
| AC-3.6 | steward, prefix pins | yes | COVERED |
| AC-4.1 | golden, GitLab, forge | yes | COVERED |
| AC-5.1 | `test_claim_texts.py` | host statement (B4) | GAP |
| AC-5.2 | `test_claim_texts.py` | missing release; takeover (B4, B5) | GAP |
| UB-1 | golden claim-check | yes | COVERED |
| UB-2 | parity, golden | infeasible as written (B2) | GAP |
| UB-3 | golden start | yes | COVERED |
| UB-4 | golden release | yes | COVERED |
| UB-5 | steward, claim-label | yes | COVERED |
| UB-6 | golden refusals | yes | COVERED |

E2E runs in CI (`forge`, `forge-gitlab`; `report` needs both). COVERED 16, GAP 6.

Verdict: NOT-READY
A: 0 B: 8 C: 4 D: 2
