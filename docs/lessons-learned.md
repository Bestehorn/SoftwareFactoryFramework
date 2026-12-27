# Lessons Learned

Each lesson is at most five lines. A lesson older than six weeks with `Enforced-by: none`
is enforced by a test, hook or rule line, or archived to docs/archive/ by /compile-memory.
Incident narratives belong in docs/archive/incidents/<date>-<slug>.md, never here.

## 2026-12-27 — A forge's label-filtered list can lag a label change; judge
- Date: 2026-12-27
- Lesson: A forge's label-filtered list can lag a label change; judge a PR landed by ancestry on the trunk, never by the listing.
- Enforced-by: src/payload/test/test_merge_steward.py
- Scope: merge steward
