# Standards review — issue #97 comment marker — iteration 01

Lane: standards-reviewer. Scope: `requirements.md`, `design.md` (whole artefacts, tier M).

### C1 — The steward's comment payload names its JSON member with a string literal
Severity: C
Location: design.md § D3
Defect: D3 prescribes `{"body": marked_text(text=text)}` for `GitHubAPI.pr_comment`, `GitLabAPI.pr_comment` and
  `GitLabAPI.issue_comment`. That names a JSON member with a string literal on a line the change rewrites, while
  `coding-standards.md` rule 1 asks for a constant and D1 already names the same member `FIELD_BODY` for the wrappers.
  It is graded C, not B, because `merge_steward.py` builds every request payload with literal member names today
  (`issue_create`, `issue_set_body`, `GitHubAPI.pr_comment`), and the text of rule 1 is about field access.
Material-because: unmaintainable-by-rule `coding-standards.md` (rule 1); ambiguous, so C.
Proposed-edit: in D3, replace "defines `COMMENT_MARKER` and `COMMENT_SEPARATOR` with the values of D1" with "defines
  `COMMENT_MARKER`, `COMMENT_SEPARATOR` and `COMMENT_FIELD_BODY` with the values of D1's `MARKER`, `SEPARATOR` and
  `FIELD_BODY`". Replace "send `{"body": marked_text(text=text)}`" with "send
  `{COMMENT_FIELD_BODY: marked_text(text=text)}`".

### C2 — The byte-identical precedent's import-isolation check is not carried over
Severity: C
Location: design.md § Testing Strategy (`test_github_api_comment_marker.py` bullet); § D1
Defect: D1 says `comment_marker.py` imports nothing from either package and cites `commands/_ci_contract.py` as its
  precedent. That precedent's test, `src/payload/test/test_github_api_ci_contract.py` (module docstring: "neither
  imports either wrapper package or anything relative"), checks this property. The new test bullet checks only that
  the two copies are byte-identical. A copy that imports `github_api` would therefore pass here, where both packages
  are on the path, and fail in a GitLab project, which installs only `gitlab_api` (`_ci_contract.py` module
  docstring: "A project installs only its host's package").
Material-because: a C. The edit only makes the test check a property D1 already states; it adds no requirement.
Proposed-edit: in the `test_github_api_comment_marker.py` bullet, replace "the two `comment_marker.py` copies
  byte-identical" with "the two `comment_marker.py` copies byte-identical and importing neither wrapper package nor
  anything relative, as `test_github_api_ci_contract.py` pins `_ci_contract.py`".

### D1 — The property module's name does not follow the `test/` naming pattern
Severity: D
Location: design.md § Testing Strategy (Property)
Defect: Every Hypothesis module in `test/` starts with its package's name (`test_github_api_ci_properties.py`,
  `test_github_api_call_properties.py`, `test_gitlab_api_ci_properties.py`), and the existing one that covers both
  copies of a shared module uses the GitHub prefix (`test_github_api_ci_properties.py`).
Proposed-edit: replace `test/test_comment_marker_properties.py` with `test/test_github_api_comment_marker_properties.py`
  in § Testing Strategy and § Acceptance Criteria Mapping.

### D2 — "beside the records it names" misplaces the set
Severity: D
Location: design.md § D2
Defect: The records live in `families/*.py`; `COMMENT_WRITE_OPERATIONS` lives in `registry.py`.
Proposed-edit: replace "The set lives beside the records it names, one per package" with "The set lives in each
  package's `registry.py`, beside the `send` that reads it".

CLEAN
