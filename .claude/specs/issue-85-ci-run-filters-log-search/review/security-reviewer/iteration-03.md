# Security review — issue #85 design, iteration 3 (delta 916368a..72e0667)

Lane: security-reviewer. Subject: the changed lines of `requirements.md` and `design.md` in that one commit.

Iteration-2 findings:
- C2 — resolved. AC-4.2 now separates the runs bound ("send no request for a run beyond it") from the other bounds
  ("send no further request"). D6 step 1 states that no request is sent for a run past the bound and that the selected
  runs are searched under the other bounds. The AC-4.2 property names the `--max-runs` stop: no jobs request for a run
  past the bound (D6 step 1).

Delta checked and found to hold, so not raised:
- The restated AC-4.2 leaves every request bounded and read-only. After `--max-runs` is met, the only requests are the
  selected runs' jobs listings and logs, and D6 step 5's `--max-hits`, `--max-jobs` and `--max-bytes` check runs
  before each one. No route, method or grant is added beyond the `GET` records D5 and D6 list.
- D7's options pattern runs on log text the forge returns, which is untrusted input. Its quantified parts are
  separated by `=`, `,` and `]`, and `\w` matches none of those, so no two quantifiers compete for the same character
  and a line cannot cause catastrophic backtracking. `--max-bytes` still bounds a log's bytes. Matched marker text is
  removed and never evaluated. The rest is printed inside the JSON document as escaped data (D8, iteration 1).
- D6 step 5's and D8's naming of `cut`, D9's suffix wording, the AC-3.4, AC-7.1 and AC-7.2 entries, and the Residuals
  ledger row touch no trust boundary, input, credential or grant.

### C3 — `\w` in D7's options pattern matches more in Python than in GitLab (correctness lane)
Severity: C
Location: design.md § D7 (section markers, `logs_section_options_regex`)
Defect: The changed line copies GitLab's pattern `[\w+=\w+(, ?\w+=\w+)*]` (gitlab-org/gitlab `lib/gitlab/regex.rb`
`logs_section_options_regex`, `/(\[(?:\w+=\w+)(?:, ?(?:\w+=\w+))*\])?/`). Ruby's `\w` is ASCII: docs.ruby-lang.org
Regexp says "Matches a word character: equivalent to `[a-zA-Z0-9_]`". Python's `re` on a str pattern matches every
Unicode word character. Run here, `re.fullmatch(r'\w+', 'ä١')` is truthy, and with `re.ASCII` it is falsy. Built as
written, a marker whose options hold a non-ASCII letter or digit is removed and applied as a section here, while
GitLab keeps it as text, so the `step` this tool gives differs from GitLab's reading. This is not a security defect,
because a log's author can write a marker GitLab accepts either way.
Proposed-edit: after "(`logs_section_options_regex`, the space optional" insert "; `\w` as Ruby reads it,
`[A-Za-z0-9_]`".

CLEAN
