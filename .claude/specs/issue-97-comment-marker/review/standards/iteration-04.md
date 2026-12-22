# Standards review — issue #97 comment marker — iteration 04

Lane: standards-reviewer. Scope: the delta `78dba56..4fe8de2` of `requirements.md` and the fix site of ST-B1.

ST-B1 is applied. requirements.md `## Residuals` now has 10 non-blank lines, the same text as the iteration-03
Proposed-edit with the leading list indent removed. All six residual items are kept with their routing, and no line
of requirements.md is wider than 120 characters. The rationale that was cut now sits in decisions/decision-log.md
DL-005: monotonic id, schema fields, one line each for Decision, Driver and Evidence, cited URLs, no quote of the
artefact. Its `add_spent_time` claim holds: `gitlab_api/families/plan.py` and `gitlab_wrapper.py` record time through
`/issues/:issue_iid/add_spent_time`. design.md `## Residuals` is one line, a pointer to requirements.md, so it is
within the cap. The only design.md lines over 120 characters are table rows, which are excepted as in iteration 03.

No findings.

CLEAN
