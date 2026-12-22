# Review — design iteration 01 (consolidated)

Lanes: spec-review CLEAN, test-architect NOT-CLEAN (0 A, 1 B) NOT-TEST-READY, standards CLEAN, best-practice CLEAN,
security CLEAN, devops CLEAN. Combined A+B = 1.

## A/B (gating)

- TA-B1 — no GitLab test fails if `send` marks the `body` of a record outside `COMMENT_WRITE_OPERATIONS` (UB-1, GitLab
  `call` clause). Edit: add `call plan#create-a-snippet-note -f body=x` (sent unchanged) to the GitLab unit module's
  negatives and to the UB-1 row of Correctness Properties.

## C/D (applied in the same pass)

- SR-C1 = BP-C1 (deduped) — unclosed fenced code block shows the marker: one line in requirements `## Residuals`.
- SR-C2 — whitespace-only body: `marked_text` returns it unchanged (the forge keeps deciding on an empty body); Glossary
  and D1 restated; the design residual on empty bodies deleted. Accepted (DL-004).
- BP-C2 — the visible-text check calls `feed` then `close`.
- BP-C3 — restate the quick-action residual: a quick action must be on its own line starting with `/`, so the marker
  line is none; what GitLab keeps of a quick-action-only note followed by the marker stays undocumented; no framework
  verb sends a quick action.
- SEC-C1 — Security Considerations: a collaborator can edit another's comment and the wrappers mark an edited person's
  comment through the update records, so login plus marker is not authorship either.
- SEC-C2 — `carries_marker`'s docstring says the marker is not proof of authorship.
- SEC-D1 — "comment marker" (never bare "marker") in both `commands/call.py` docstrings.
- DO-C1 — D3: `wait_landed`'s printed excerpt of the last `merge-steward:` comment now ends with the marker line.
- DO-C2 — Operability: a forge refusing a marked body is reported as today (wrapper error line with the HTTP status,
  exit 1; steward `http_json` raises `HostError`); a steward on the previous release reads marked comments unchanged.
- ST-C1 — the steward names the body member with a constant beside `COMMENT_MARKER` (coding-standards rule 1).
- ST-C2 — the test plan checks that neither `comment_marker.py` copy imports either wrapper package (the
  `_ci_contract.py` precedent).
- ST-D1 — property module renamed `test/test_github_api_comment_marker_properties.py`.
- ST-D2 — "the set lives beside the records it names" corrected: the set is in `registry.py`, the records in
  `families/*.py`.
- TA-C1 — `MarkingHost` marks only what goes through `pr_comment`/`issue_comment` and seeding; a scenario that appends
  to `issue.comments` directly is marked by the test itself, or AC-3.3 rests on the property module for it — say which.
- TA-C2 = SR-D3 (deduped) — AC-1.2 oracle: the text between `<!--` and `-->`, stripped, is `software-factory-framework`.
- TA-D1 — AC-2.2 oracle: "equals the value the call gave".
- SR-D1 — UB-5 drops `RETRY_MARK` (written, never read).
- SR-D2 — Requirement 3 parenthetical: the steward's `enqueue` posts the queued line; agents post it and
  `claim-started` through the wrappers.

## Rejections

None.

## Coverage (test-architect)

18 of 19 criteria COVERED; GAP: UB-1 GitLab `call` clause (TA-B1).
