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

## DL-003 — 2026-12-22T19:08:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Mark in each wrapper registry's `send`, keyed by a per-package `COMMENT_WRITE_OPERATIONS` set; marker `<!-- software-factory-framework -->` appended after a blank line; the steward keeps its own copy; the not-rendered check uses the forges' render endpoints.
**Driver:** `send` is the one path both named subcommands and `call` take; the steward readers are `^`-anchored MULTILINE patterns; `call` sends a record's fixed accept, so `body_html` would need an in-process transport.
**Alternatives considered:** Transport path matching (paths already expanded); per-subcommand marking (`call` bypasses it); a leading marker (breaks `CLAIM_STARTED_RE`, `LANDED_RE`, `wait_landed`'s prefix filter).
**Evidence:** design.md D1-D3, Testing Strategy; spec-researcher summary (registry.send, merge_steward readers).
**Artifacts touched:** design.md

## DL-004 — 2026-12-22T19:25:00Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** Accept SR-C2: a whitespace-only body is sent unchanged, not marked.
**Driver:** Marking "" would turn a body the forge decides on today into an invisible marker-only comment.
**Alternatives considered:** keep marking "" and leave the forge answer as a residual (rejected: posts a comment no person can see).
**Evidence:** review/spec-review/iteration-01.md#C2; github_api/commands/issues.py cmd_comment_issue refuses only a None body.
**Artifacts touched:** requirements.md Glossary, design.md D1 (via spec-author)
