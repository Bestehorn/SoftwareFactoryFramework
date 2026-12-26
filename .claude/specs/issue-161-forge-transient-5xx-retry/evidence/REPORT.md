# Evidence report — issue #161

Stop the forge wrappers failing on the first transient HTTP 5xx. Tier S (`change.md`, DL-001).

## What changed

Both product transports (`src/payload/scripts/github_api/transport.py`, `src/payload/scripts/gitlab_api/transport.py`,
`Transport._send`) resend a GET, HEAD or PUT answered 502, 503 or 504 at most three times, waiting 2, 4 and 8 seconds,
and raise the forge's API error naming the requests sent once the resends are spent. POST, PATCH and DELETE (GraphQL
included) and every other status raise on the first answer; the rate-limit retries are counted apart and unchanged.

## Captures

| Step | Red | Green |
|---|---|---|
| Wave 1 (T-1 to T-4) | `red-wave-1.txt`: 70 failed (all AssertionError), 417 passed; red-for-right-reason OK | `green-wave-1.txt`: 3945 passed (every github/gitlab suite of `src/payload/test`) |
| Rework 1 (V1-1, V1-2) | `red-rework-1.txt`: 3 failed (the GitHub message named 4 requests, not 5), 492 passed | `green-rework-1.txt`: 495 passed (both transport modules) |

`checks.txt` (wave 1) and `checks-rework-1.txt` (rework 1): `run_checks.py --group lint --group types --group
security`, 5 of 5 passed each.

## Review and verification

- Combined review iteration 01: NOT-READY on A1 (a resent DELETE could retire another host's claim label); DELETE left
  the resent set (DL-004). Iteration 02: B1 (size) closed by measurement, approved as reviewed (DL-005).
- Verify iteration 01 (`verify/verify-01.md`): 54 mutants, 52 killed. REFUTED V1-1 (no GitHub row saw a 5xx reset the
  rate-limit count) and V1-2 (the GitHub spent error named a constant 4). Rework 1 adds a row on each forge for both and
  names the requests actually sent (DL-006). V1-3 and V1-4 are notes. The security lens found no path for the token to
  leave its origin on a resend.
- Verify iteration 02 (`verify/verify-02.md`), a delta pass on V1-1 and V1-2: 15 mutants, 15 killed (9 GitHub, 6
  GitLab), red for the right reason, no behaviour change beyond the count in the message. VERIFIED.

## CI

The PR's run is the whole-suite verdict and the end-to-end check: its `forge` and `forge-gitlab` jobs drive the
changed request paths through the product wrappers against `sff-test-*` repositories (`ci-verdict.txt`).

## Ledger rows added

- `github transport getresponse`: an error from `h.getresponse` escapes the GitHub `Transport._send` unwrapped.
