# Best-practice review — design iteration 01

No installed documentation MCP server covers GitHub, GitLab or Python: `docs/api-reference/` first, then the
official web documentation and GitLab's own source, read 2026-12-19.

### C1 — GitLab: a runner header after a CR stays in the normalised text
Severity: C
Location: design.md § D7, GitLab `gitlab_log_lines`
Defect: D7 removes the `FF_TIMESTAMPS` header only where a line starts with it, but GitLab's parser also consumes one
  directly after a carriage return inside an LF-delimited line (gitlab-org/gitlab `lib/gitlab/ci/ansi2json/converter.rb`
  `get_timestamp`: `scanner.pos == 0 || scanner.string.getbyte(scanner.pos - 1) == 0x0d`; MR !278354 "only consume a
  Runner header at the start of a raw line, or after a carriage return"), which is how the runner writes CR-updated
  output (issue 368058: the append flag "can also happen on characters such as `\r`").
Risk: timestamps are on by default on gitlab.com (docs.gitlab.com "CI/CD job logs", "Generally available in GitLab
  18.9"), so a hit's `text`, `before` and `after` on such a line carry `…Z 00O+` fragments, the residue D7 exists to
  remove.
Proposed-edit: replace "is removed where a line starts with it" with "is removed where a line starts with it and
  wherever it directly follows a CR inside the line, as GitLab's `Ansi2json` converter consumes it".

### C2 — GitLab: a `+` continuation is searched apart from the line it continues
Severity: C
Location: design.md § D7, "A continuation line (`+`) stays a line of its own"
Defect: the header's last character `+` means the "line is continuation of previous line" (MR !154561 description),
  and GitLab's converter appends such a line to the previous one (`is_continued = … next_line&.at(TIMESTAMP_HEADER_LENGTH
  - 1) == '+'`); D7 keeps it separate.
Risk: a match that spans the runner's split is not found (exit 10 over a log that holds it), and the hit's `line`
  counts a line GitLab does not show.
Proposed-edit: replace the sentence with "A continuation line (`+`) is appended, its header removed, to the line it
  continues, as GitLab's converter does; the joined line keeps the first line's number." If the conductor rules that
  a mechanism, instead add to design.md `## Residuals`: "A GitLab line the runner split into a `+` continuation is
  searched as two lines; a match across the split is not found."

### C3 — GitLab: the section-marker grammar is narrower than GitLab's own
Severity: C
Location: design.md § D7, the section markers
Defect: D7 requires a leading `\e[0K` and accepts only `[collapsed=true]`; GitLab reads
  `section_((?:start)|(?:end)):(\d+):([a-zA-Z0-9_.-]+)`, then `(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?`, then `\r\033\[0K`
  (gitlab-org/gitlab `lib/gitlab/regex.rb` `build_trace_section_regex`): no leading `\e[0K`, any `key=value` options.
Risk: a marker GitLab renders as a section but D7 does not read is neither removed nor applied: its text stays in the
  searched line and its lines stay with the enclosing section.
Proposed-edit: replace the marker description with "the section markers as GitLab's `build_trace_section_regex`
  reads them — `section_start` or `section_end`, `:` digits, `:` a name of letters, digits, `_`, `.` or `-`, optionally
  `[key=value(, key=value)*]`, then `\r\e[0K` — each removed with an `\e[0K` directly before it".

### C4 — GitHub: the line's time must be cut to the second on the text, before it is parsed
Severity: C
Location: design.md § D7, GitHub `github_log_lines`
Defect: "its time, truncated to the second, kept" leaves open whether the cut precedes the parse; GitHub writes a
  seven-digit fraction (the cited evidence log, `2026-11-24T09:08:15.1697433Z`; the fixtures' `TESTS_JOB_LOG`), which
  Python 3.9's `datetime.fromisoformat` rejects (it reads `YYYY-MM-DD[*HH[:MM[:SS[.fff[fff]]]]][+HH:MM[:SS[.ffffff]]]`
  only — docs.python.org/3.9 `datetime.fromisoformat`), and `ci.py` `_parse_timestamp` turns the rejection into `None`.
Risk: read the other way, every line has no time and every hit `step: null` on 3.9 and on CI's 3.10
  (`.github/workflows/ci.yml` `python-version: '3.10'`), while a 3.11+ machine accepts it; the fixture's seven-digit
  times make the AC-3.4 cases catch it in CI, so this is a clarification.
Proposed-edit: replace "and its time, truncated to the second, kept" with "and its first 19 characters
  (`YYYY-MM-DDTHH:MM:SS`) kept as the line's second, read as UTC (Python 3.9's `fromisoformat` reads a three- or
  six-digit fraction only)".

### C5 — GitHub: step attribution by second-resolution times; GitHub documents a per-step log
Severity: C
Location: design.md § D7, GitHub attribution
Defect: under D7's rule, a step that starts and completes in the second its predecessor completes gets none of its
  lines — in docs.github.com's own "List jobs for a workflow run" example, step 2 completes and steps 3 ("Set up Ruby",
  `09:42:45` to `09:42:45`) and 4 start at `09:42:45`, so their lines of that second go to step 2 — while GitHub
  documents `actions/download-step-logs-for-workflow-run-job` ("a plain text file of logs for a specific step of a
  workflow job", docs.github.com "REST API endpoints for workflow jobs"; `docs/api-reference/github/rest/actions.md`),
  which attributes exactly at one request per step.
Risk: not material to the ask — AC-3.3 fixes the whole job log and the glossary leaves attribution to the design;
  recorded so the limit is stated.
Proposed-edit: add to design.md `## Residuals`: "GitHub step attribution reads second-resolution step times: a step
  that starts and ends in the second its predecessor ends gets no lines; `actions/download-step-logs-for-workflow-run-job`
  would attribute exactly, one request per step."

CLEAN
