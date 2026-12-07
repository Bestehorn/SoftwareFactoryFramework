# Standards review — VERIFY, implemented diff 3186d59..9d184dd — pass 01

### C1 — Positional arguments to keyword-accepting stdlib callables in the new tests
Severity: C
Location: `src/payload/test/test_github_api_call_destructive.py` § `assert_one_refusal_record`, `segments_after_root`,
`_static_indexes`, `REPOS_DELETE_NAMED`, `named`, `refusal_patterns`; `src/payload/test/test_gitlab_api_call_destructive.py`
§ fixture `project`
Defect: `re.compile(pattern)`, `re.compile(rf"...")`, `re.escape(...)`, `.split(SEGMENT_SEPARATOR)`,
`pattern.fullmatch(segment)` and `monkeypatch.chdir(tmp_path)` pass arguments by position to callables that take
keywords, against `coding-standards.md` rule 4. Conformance is ambiguous: the payload suites use both forms for these
calls (`monkeypatch.chdir(path=...)` in `test_gitlab_api_graphql_only.py` and `test_gitlab_wrapper_marker.py`,
positional in `test_gitlab_api_call.py` and the family suites), and every project callable the diff calls, in code and
tests, gets keywords.
Material-because: none; it does not gate.
Proposed-edit: `re.compile(pattern=pattern)`, `re.compile(pattern=rf"...")`, `re.escape(pattern=...)`,
`.split(sep=SEGMENT_SEPARATOR)`, `pattern.fullmatch(string=segment)`, `monkeypatch.chdir(path=tmp_path)`.

### C2 — GitLab `call.py` reads `labels` from the `issue` command module, not from `_common.py`
Severity: C
Location: `src/payload/scripts/gitlab_api/commands/call.py` § `MEMBER_LABELS`
Defect: `MEMBER_LABELS = issue.FIELD_LABELS` means two command modules now read `FIELD_LABELS`. The
`gitlab_api/commands/_common.py` module docstring puts "the `FIELD_*` keys more than one command module reads or sends"
in `_common.py` and keeps "a key only one module reads" in that module. It is C because `call.py` compares the name
against argument names and does not read or send it as a JSON key. The GitHub side reads `FIELD_LABELS` from
`github_api/commands/_common.py`.
Material-because: none; it does not gate.
Proposed-edit: move `FIELD_LABELS = "labels"` from `gitlab_api/commands/issue.py` to `gitlab_api/commands/_common.py`,
import it in `issue.py` and `call.py`, and write `MEMBER_LABELS = FIELD_LABELS`.

### C3 — The commit message says five ledger rows; the diff adds four
Severity: C
Location: commit 9d184dd message § last paragraph
Defect: "Five findings-ledger rows record the residuals" is wrong: `docs/findings-ledger.md` gains four rows dated
2026-12-07. The first row covers both the GitLab archive bullet and the GitLab exposure bullet of `requirements.md`
`## Residuals`, so all five bullets are recorded. The commit is on no remote branch (`git branch -r --contains
9d184dd` printed nothing).
Material-because: none; it does not gate.
Proposed-edit: "Four findings-ledger rows record the five residuals." (amend before the push).

### D1 — "no subcommand sends it" spelled three ways
Severity: D
Location: `github_api/commands/call.py` § `NO_SUBCOMMAND_SENDS_IT`, `refuse_gated`; `gitlab_api/commands/call.py` §
`NO_SUBCOMMAND_SENDS_IT`, `DESTRUCTIVE_NO_SUBCOMMAND`
Defect: GitHub adds `NO_SUBCOMMAND_SENDS_IT`, but `refuse_gated` still writes the text inline. GitLab adds
`DESTRUCTIVE_NO_SUBCOMMAND` next to the existing `NO_SUBCOMMAND_SENDS_IT`; the two differ only in the separator.
Proposed-edit: in GitHub `refuse_gated`, `raise ValueError(f"{refused}: {NO_SUBCOMMAND_SENDS_IT}")`.

### D2 — A carried comment names `github_wrapper.py` as where the marker values are defined
Severity: D
Location: `gitlab_api/commands/_common.py` § the comment above `TEST_MARKER_OPTION`
Defect: "The values are github_wrapper.py's `TEST_MARKER_OPTION` and `EPHEMERAL_REPOSITORY_PREFIX`" no longer points
at the definition. This change defines both in `github_api/commands/_common.py`, and `github_wrapper.py` imports them.
Proposed-edit: "The values are `github_api/commands/_common.py`'s `TEST_MARKER_OPTION` and
`EPHEMERAL_REPOSITORY_PREFIX`; nothing is imported from that package."

CLEAN
