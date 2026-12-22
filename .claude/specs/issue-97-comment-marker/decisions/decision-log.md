# Decision Log

## DL-001 — 2026-12-22T18:50:00Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M.
**Driver:** The ask spans three independent comment writers (both wrappers and the steward's own clients) and adds a public reader per wrapper package, with a design choice in where the marker is added.
**Alternatives considered:** Tier S (rejected: new public interface, more than one component, a design choice); tier L (rejected: no new subsystem).
**Evidence:** issue #97 body "Tier:" line and "Where" section; prompt.md "Integration points".
**Artifacts touched:** prompt.md, decisions/decision-log.md

## DL-002 — 2026-12-22T18:58:00Z — issue-work-orchestrator — phase:REQUIREMENTS

**Decision:** A comment write is an issue or PR conversation comment, a PR review comment, or an issue/MR note or thread note; review bodies, commit, gist, advisory, snippet, epic, draft and discussion comments are residuals.
**Driver:** The ask names "every issue, PR and MR comment"; its consumers (F3 claim records, K8 board) read issue comments only.
**Alternatives considered:** every operation with a body member (rejected: reaches gists and advisories, beyond the ask); the two named subcommands only (rejected: `call` posts the same comments).
**Evidence:** spec-researcher summary (families/issues.py, pulls.py, plan.py, create.py comment records; merge_steward.py GitHubAPI/GitLabAPI).
**Artifacts touched:** requirements.md (via spec-author)
