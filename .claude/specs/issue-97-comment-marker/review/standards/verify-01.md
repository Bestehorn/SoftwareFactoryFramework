# Standards review — issue #97 comment marker — verify 01

Lane: standards-reviewer. Scope: the implemented diff `a90e595..6f9d55d -- src test docs`.

### ST-B1 — New call sites in the steward suite pass keyword-capable arguments positionally
Severity: B
Location: `src/payload/test/test_merge_steward.py` § `ON_BOTH_HOSTS`, `MADE_ON_BOTH_HOSTS`, `FakeHost.add_issue`,
  `CLAIM_STARTED_AT`, `test_an_interrupted_culprit_judgement_writes_one_culprit_comment`, and the `parametrize`
  decorators of `test_a_steward_comment_is_sent_as_its_marked_text`,
  `test_an_already_marked_steward_comment_is_sent_unchanged`, `test_the_steward_creates_an_issue_with_its_text_as_given`,
  `test_the_steward_rewrites_an_issue_body_as_given`, `test_the_last_landing_line_wins_on_marked_comments`,
  `test_claim_started_reads_a_marked_hand_off_note`
Defect: Eleven call sites this change adds pass positional arguments where the callee accepts keywords:
  `pytest.mark.parametrize` (eight calls, `argnames`/`argvalues`), `dt.datetime(2026, 10, 26, 8, 0, 0, …)`,
  `ms.Issue(number, "open", body, list(labels), stored)` and `pytest.raises(ms.HostError)`. The same change names
  these arguments elsewhere: `argnames=`/`argvalues=` in `test_github_api_comment_marker.py` and
  `test_gitlab_api_comment_marker.py`, `datetime(year=…, month=…, day=…)` in
  `test/test_github_api_comment_marker_properties.py`, and the steward's own `_call(method=…, path=…, payload=…)`.
  `pytest.raises(expected_exception=…)` has 33 precedents under `test/`.
Material-because: unmaintainable-by-rule `coding-standards.md`, rule 4 "Named parameters at all call sites", which the
  rule file headlines "NO EXCEPTIONS". The rule outranks the positional style the rest of this file uses.
Proposed-edit: in `test_merge_steward.py`, in the added lines only:
  - `pytest.mark.parametrize("world", HOST_CLASSES, indirect=True, ids=HOST_IDS)` →
    `pytest.mark.parametrize(argnames="world", argvalues=HOST_CLASSES, indirect=True, ids=HOST_IDS)`, and likewise
    `argnames="make_world", argvalues=HOST_CLASSES` in `MADE_ON_BOTH_HOSTS`;
  - each of the six new `@pytest.mark.parametrize(<names tuple>, <values>, …)` →
    `@pytest.mark.parametrize(argnames=<names tuple>, argvalues=<values>, …)`;
  - `dt.datetime(2026, 10, 26, 8, 0, 0, tzinfo=dt.timezone.utc)` →
    `dt.datetime(year=2026, month=10, day=26, hour=8, tzinfo=dt.timezone.utc)`;
  - `ms.Issue(number, "open", body, list(labels), stored)` →
    `ms.Issue(number=number, state="open", body=body, labels=list(labels), comments=stored)` (the `Issue` dataclass
    fields in `merge_steward.py`);
  - `pytest.raises(ms.HostError)` → `pytest.raises(expected_exception=ms.HostError)`.
  Leave the forced positional calls as they are: `git(cwd, *args)`, `World.set_trains(*states)`, `pytest.param(*values)`
  and the built-ins (`getattr`, `hasattr`, `dict.setdefault`, `list.append`, `object.__new__`).

### ST-D1 — The module docstring of `comment_marker.py` uses a bare "the marker" a few times
Severity: D
Location: `src/payload/scripts/github_api/comment_marker.py` and its twin § module docstring, `marked_text`
Defect: D2's "comment marker, never a bare marker" convention names other docstrings, not this module's. Here every
  bare "the marker" follows "the comment marker ``MARKER``", so it is unambiguous. This is wording only.
Proposed-edit: none required. If it is touched, make the identical edit to both copies, because
  `test_the_two_comment_marker_copies_are_one_text` pins their bytes.

Checked and conforming, no finding: both `comment_marker.py` copies are one blob (`c3c8a8e`) and import only `typing`.
Every `FIELD_*`/`COMMENT_FIELD_BODY` constant is used for JSON members. All imports are absolute. Shipped code has no
`print` or `os.path` and uses only the standard library. `ruff check` and `ruff format --check` pass on all 20 changed
`.py` files. `mypy src` reports "Success: no issues found in 267 source files". No line this diff adds is wider than 120
columns. The constant comments follow each registry's convention (`#:` in `github_api`, `#` in `gitlab_api`). Hypothesis
stays in `test/`, as `test_github_api_ci_properties.py` does, and the other tests sit in `src/payload/test/` beside
their modules. The per-module `_load_by_path` copies follow eight existing modules. The map is 12,299 B, under its
40,000 B cap. No toolchain path changed, and no commit, name or text carries attribution.

NOT-CLEAN (0 A, 1 B)
