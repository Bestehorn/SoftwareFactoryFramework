# Standards review — issue #177, design iteration 02 (delta, c37e723..a5e4ad0)

## Prior findings

- B1 — RESOLVED. D1 imports `common_git_dir(root=...)` and `RELEASE_TAG_RE` from `framework_update_check`, as `framework_update_issue.py` does (`import framework_update_check`). D3 matches the tag with the imported pattern. AC-4.1 drops the pinning property. The end-to-end sequence places and excludes `framework_update_check.py` and `suite_semaphore.py`. The import closure is complete: `framework_update_check.py` imports only `framework_settings` and `suite_semaphore` beyond the standard library, and `suite_semaphore.py` and `framework_settings.py` import only the standard library. All three are `D6_SHARED` rows of `test/test_framework_install_layout.py`, so a Kiro-only install has them too.
- C1 — RESOLVED (D3: "the module's own `_emit`, written as `framework_settings._emit` is").
- C2 — RESOLVED (D1's installer-engine bullet names `row_is_read` and the Kiro-only project).
- C3 — RESOLVED (D7: the items 6, 7 row; item 5a's pre-push sentence skipped under #179).

DL-018's order (`exclude`, then the write) introduces no standards defect. D3's "Refusals, each before any write" still comes before the `exclude` write, because that is a write too. `requirements.md` AC-2.2 and AC-4.1 fix no order, and nothing in the design still says write-then-exclude. DL-014 to DL-019 follow the `agent-state-convention.md` §2 schema, and the log only grew, so it stays append-only.

## New findings

### C4 — The marker date pattern is importable from the module D3 now imports, and D3 names only the tag pattern
Severity: C
Location: design.md § D3 (the `marker` refusal)
Defect: The revised bullet takes the tag pattern from `framework_update_check` but leaves the `YYYY-MM-DD` field unnamed. That module also exports `CALENDAR_DATE_RE` (`([0-9]{4})-([0-9]{2})-([0-9]{2})`, ASCII) and already uses it with `fullmatch` (`framework_update_check.py`, the `CALENDAR_DATE_RE.fullmatch(string=value)` call). As written, the implementer can add a second date pattern beside an importable one. That is the B1 pattern again, under `design-principles.md` 2.
Proposed-edit: replace "a `YYYY-MM-DD` date and a release tag `framework_update_check.RELEASE_TAG_RE` fully matches" with "a date `framework_update_check.CALENDAR_DATE_RE` fully matches and a release tag `framework_update_check.RELEASE_TAG_RE` fully matches".

### C5 — `tempfile.mkdtemp` with no `dir` lands inside an installed target's working tree
Severity: C
Location: design.md § D6 (Rule 7's staging sentence, DL-017)
Defect: Without `dir`, `mkdtemp` uses `gettempdir()`, which follows `TMPDIR`/`TEMP`/`TMP` (docs.python.org/3/library/tempfile.html). In a target the framework is already installed in, `src/hooks/gate_scoped_temp.py` points those at `<project>/tmp/os-temp` through `.claude/settings.local.json`, as `no-environment-vars.md` Clarification 2 sanctions. D5 registers the hooks in that same file in the no-commit mode. So when setup runs again in such a target, `mkdtemp` puts the staging inside the working tree. That contradicts "outside the target's working tree", which AC-1.1's text property pins. The question case is not affected, because there the target holds no framework. This is a cross-lane pointer to the security lane (iteration-01 C3).
Proposed-edit: replace "(`tempfile.mkdtemp`, docs.python.org/3/library/tempfile.html), outside the target's working tree and git directory" with "(`tempfile.mkdtemp` with `dir` set to a directory outside the target's working tree and git directory, docs.python.org/3/library/tempfile.html; without `dir` it follows the session's `TMPDIR`, which in an installed target is that target's own `tmp/os-temp`)".

Verdict: CLEAN
