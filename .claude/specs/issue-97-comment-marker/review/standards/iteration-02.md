# Standards review — issue #97 comment marker — iteration 02

Lane: standards-reviewer. Scope: the delta `e142ca1..e9b61d1` of `requirements.md` and `design.md`, and the fix sites
of ST-C1, ST-C2, ST-D1, ST-D2 (all four applied as proposed; no stale `test/test_comment_marker_properties.py`
reference remains in either artefact).

### D1 — Three delta lines break the artefact's 120-column prose wrap, one leaves a stub line
Severity: D
Location: design.md § D2 (docstrings bullet); § Testing Strategy (`test_github_api_comment_marker.py` bullet, Property
  bullet); § Operability
Defect: Every other prose line of `design.md` and `requirements.md` wraps at 120 columns. The delta adds three prose
  lines over 120: the D2 line ending "gains one line under the wrappers.", the line ending "`marked_text`,
  `marked_members`;" (the ST-C2 fix) and the line opening "- **Property, `test/test_github_api_comment_marker_properties.py`**"
  (the ST-D1 rename). § Operability breaks after "A forge that refuses a", which leaves a stub line.
Proposed-edit: reflow those four paragraphs to 120 columns, with no word changed.

CLEAN
