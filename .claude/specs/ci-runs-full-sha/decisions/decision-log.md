# Decision Log

## DL-001 — 2026-12-21T10:30:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: `--sha` gets the type function `full_sha` in the shared contract, accepting 40 or 64 hexadecimal digits read in lower case and refusing any other text with argparse's exit 2, on both verbs and both forges.
**Driver:** the operator's "Fix it here" on the question in `prompts.md`; `ci runs --sha 574b4fc` printed `"runs": []` with exit 0 while the full SHA found run 50646878305.
**Alternatives considered:** resolve a prefix to the full SHA through the commits API (a request before the listing and a new forge operation: a design change, not this ask); warn on a short SHA and still send it (the empty list stays a wrong answer).
**Evidence:** `src/payload/scripts/github_api/commands/_ci_contract.py` `full_sha`, `add_run_filter_arguments`; `evidence/red/wave-1.txt`, `evidence/green/wave-1.txt`; `docs/api-reference/github/rest/actions.md` (`head_sha`, no format stated).
**Artifacts touched:** `change.md`, `prompts.md`, both `_ci_contract.py` copies, `test_github_api_ci_contract.py`, both entry scripts' usage headers, `docs/forLLMConsumption.md`.
