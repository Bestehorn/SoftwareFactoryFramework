# Prompts — issue-161-forge-transient-5xx-retry

## 2026-12-26 — operator

> /auto-work

Work the open backlog autonomously. This run works issue #161, "Stop the forge wrappers failing on the first transient
HTTP 5xx"; its body is the ask:

> The product forge wrappers fail a request on the first HTTP 5xx from the forge.

## 2026-12-26 — issue-work-orchestrator

Classified the issue tier S and recorded the retry policy in `decisions/decision-log.md` (DL-001 to DL-003): a 502, 503
or 504 answer to a GET, HEAD, PUT or DELETE is resent at most 3 times, waiting 2, 4 and 8 seconds; a 500 and every
answer to a POST or PATCH raise on the first answer.

## 2026-12-26 — spec-author

Wrote `change.md` from the ask and that policy.
