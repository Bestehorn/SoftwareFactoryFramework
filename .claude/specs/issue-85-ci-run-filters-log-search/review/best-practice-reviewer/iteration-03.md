# Best-practice review — design iteration 03 (delta, 916368a..HEAD)

No installed documentation MCP server covers GitHub, GitLab, Ruby or Python: gitlab-org/gitlab `master`
`lib/gitlab/regex.rb`, docs.ruby-lang.org `Regexp` (master) and the local CPython 3.14 `Lib/re/__init__.py`, read
2026-12-19.

Iteration-2 findings at their fix sites:

- C1 — resolved: D7 now writes the options as `[\w+=\w+(, ?\w+=\w+)*]`, the space optional, which is
  gitlab-org/gitlab `lib/gitlab/regex.rb` `logs_section_options_regex`, `/(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?/`;
  `build_trace_section_regex` still joins prefix, options and the `\r\033\[0K` suffix as D7 states.
- C2 — resolved: D6 step 1 states that no request is sent for a run past the bound and that the selected runs are
  searched under the other bounds; the AC-4.2 oracle names D6 step 1 for `--max-runs`; restated AC-4.2 agrees with
  both. No external API changes with it.

The D9 suffixes `runner=(none)` and `labels=-` match `ci.py` `_runner_suffix` (`NO_RUNNER`, "`-` without labels").

### C1 — D7's `\w` is Ruby's ASCII class; Python's `\w` on a `str` pattern is not
Severity: C
Location: design.md § D7, GitLab section markers (the restated options grammar)
Defect: the new text copies GitLab's `\w` into the spec's grammar, and Ruby's `\w` is "equivalent to `[a-zA-Z0-9_]`"
  (docs.ruby-lang.org `Regexp`), while Python's `\w` in a `str` pattern without `re.ASCII` "will match the range of
  Unicode alphanumeric characters" (CPython `re` module docstring).
Risk: an implementation that copies the pattern into Python `re` as written strips a marker whose option key or value
  holds a non-ASCII letter, where GitLab leaves it in the line; option values in practice are ASCII
  (`collapsed=true`), so this is a clarification.
Proposed-edit: after "`[\w+=\w+(, ?\w+=\w+)*]` (`logs_section_options_regex`, the space optional" insert ", `\w` the
  ASCII `[a-zA-Z0-9_]` as in Ruby".

CLEAN
