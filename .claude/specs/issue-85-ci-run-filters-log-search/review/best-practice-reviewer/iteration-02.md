# Best-practice review — design iteration 02 (delta, 916368a)

No installed documentation MCP server covers GitHub, GitLab or Python: gitlab-org/gitlab `master` and the local
CPython standard library, read 2026-12-19.

Iteration-1 findings at their fix sites:

- C1 — resolved: D7 removes the header at a line start and directly after a CR inside the line; its pattern is
  gitlab-org/gitlab `lib/gitlab/ci/trace/stream.rb` `TIMESTAMP_HEADER_REGEX`.
- C2 — resolved as the design.md `## Residuals` line.
- C3 — resolved; one precision point in the restated text remains (C1 below).
- C4 — resolved: "its first 19 characters (`YYYY-MM-DDTHH:MM:SS`) kept as the line's second, read as UTC".
- C5 — resolved as the design.md `## Residuals` line.

### C1 — GitLab: a section option list's comma takes an optional space
Severity: C
Location: design.md § D7, GitLab section markers
Defect: the restated grammar writes the options as `[key=value(, key=value)*]`, which reads as a comma and a space,
  while GitLab reads `(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?` (gitlab-org/gitlab `lib/gitlab/regex.rb`
  `logs_section_options_regex`): the space is optional, and a key and a value are word characters.
Risk: a marker written `[collapsed=true,x=y]` is a section to GitLab but not to an implementation of the text as
  written, so its text stays in the searched line and its lines stay with the enclosing section; only `collapsed` is
  documented, so this is a clarification.
Proposed-edit: replace "optionally `[key=value(, key=value)*]`" with "optionally `[key=value(,key=value)*]`, each key
  and value of word characters, an optional space after each comma (`logs_section_options_regex`)".

### C2 — The author's AC-4.2 point: consistent with D6; one oracle names only step 5
Severity: C
Location: design.md § D6 step 1; design.md § Correctness Properties AC-4.2
Defect: no contradiction under the glossary, where a bound is "the most runs ... the log-search verb handles":
  `--max-runs` is reached at the run past the last selected one, and D6 sends no request for it (run ids past the
  bound are never used; D5's listing reads no page past the one holding the extra row), while the selected runs are
  searched under the other bounds. The literal reading, "met at selection, then no request at all", would make the
  default search (`--max-runs` 1, no filter) of a repository holding two runs read no log. What remains is the AC-4.2
  oracle "the recorded requests end where D6 step 5 stops", which names a step that never checks `--max-runs`.
Risk: the `--max-runs` case's request list is read off D6 step 1 by the test author instead of off the stated oracle.
Proposed-edit: in D6 step 1, after "its extra row meeting `--max-runs`", insert "; no request is sent for a run past
  the bound, and the selected runs are searched under the other bounds"; in § Correctness Properties AC-4.2, replace
  "where D6 step 5 stops" with "where D6 step 1 (`--max-runs`) or step 5 stops".

CLEAN
