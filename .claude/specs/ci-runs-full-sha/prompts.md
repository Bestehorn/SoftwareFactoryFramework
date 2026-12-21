# Prompts: ci-runs-full-sha

## 2026-12-20 — assistant (closing the "Push and update main" turn)

Observed while verifying the push of 574b4fc: `ci runs --sha 574b4fc` (a short SHA) printed `"runs": []` with exit 0,
while the full SHA found run 50646878305. Question put to the operator: "Make `ci runs --sha` refuse a short SHA
instead of printing no runs?"

## 2026-12-21 — operator

Fix it here

## 2026-12-21 — assistant

Tier S: `--sha` gets the type function `full_sha` in the shared contract (both copies), so a short SHA, a branch name
or any text but 40 or 64 hexadecimal characters exits 2 while parsing, on `ci runs` and `ci grep`, on both forges.
Upper-case hexadecimal is read as lower case. Spec: `change.md`; decision: `decisions/decision-log.md` DL-001.
