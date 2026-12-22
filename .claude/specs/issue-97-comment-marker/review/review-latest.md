# Review — design iteration 02 (consolidated, delta e142ca1..e9b61d1)

Lanes: spec-review CLEAN, test-architect NOT-CLEAN (0 A, 1 B) NOT-TEST-READY, standards CLEAN, best-practice CLEAN,
security CLEAN, devops CLEAN. Combined A+B = 1. Every iteration-1 finding was confirmed applied by its lane.

## A/B (gating)

- TA-B1 = SR-C1 (deduped, stricter grade kept) — no test fails if `marked_text` marks a whitespace-only text (DL-004).
  Edit: AC-2.1 and AC-2.3 rows: for any `T` made only of white space (`""`, `" "`, `"\n\t"` among the examples), both
  `comment_marker.py` copies and `ms.marked_text` return `T`; both unit-module bullets add `comment-issue --body " "` /
  `issue comment 1 --body " "` sent as given.

## C/D (applied in the same pass)

- BP-C1 — quick-action residual restated: GitLab's Notes API "Note body normalization" runs and removes quick actions
  and trailing whitespace, so only the marker remains of a quick-action-only note; whether GitLab then saves and shows
  it is undocumented; `clients/claude/rules/issue-tracking.md` suggests GitLab `/spend`, so an agent's `issue comment`
  body can be a quick action.
- SEC-D1 — cite GitLab beside GitHub for editing another's comment (docs.gitlab.com/user/discussions/: Maintainer or
  Owner can edit a comment made by someone else).
- SR-D3 — an edited marked comment keeps its author and, unless the edit removes it, its comment marker.
- SR-D1 = DO-D1 (deduped) — requirements Overview and design Operability state the rule exactly: comments holding a
  character other than white space, posted or edited, carry the marker exactly once, appended unless already carried.
- SR-D2 — the D2 docstring bullet: all six docstrings say "comment marker", never a bare "marker"; only the two
  `commands/call.py` already name the test marker.
- ST-D1 — reflow the prose lines of design.md past the 120-column wrap (D2 docstring line, the ST-C2 line, the
  Property bullet) and the Operability stub line, no word changed.

## Rejections

None.

## Coverage (test-architect)

19 of 19 criteria COVERED; GAP: the DL-004 whitespace branch of "Marked text of T" (TA-B1).
