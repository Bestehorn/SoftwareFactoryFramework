# Security review — iteration 02 (delta)

Lane: security. Subject: the rev-2 fix sites of iteration 01's A1, B1, B2, B3 and C1 (DL-016 to DL-021) and the text
the fix pass added. Unchanged text is not re-reviewed.

## Iteration-01 findings

- A1 — resolved. AC-4.2 merges "only when it exits 0 or with the off status"; D7 "merge only when it exits 0 or 13;
  on any other status do not merge"; D3 and AC-8.2 give `hold-check` no lock, so `EXIT_BUSY` cannot reach it, and
  `EXIT_ERROR` and `EXIT_NOT_CONFIGURED` both stop the merge: the hold fails closed.
- B1 — resolved. D5's fetch is `git -c credential.helper= -c core.askPass= fetch ...` under `listing_env()`; the two
  `-c` pairs are exactly those of `framework_update_check.LISTING_OPTIONS`; Security Considerations "Tokens" says the
  same for the listing and the fetch.
- B2 — resolved. D5 sets each message in a backtick fence longer than its longest backtick run and at least three.
  GitLab master's `Gitlab::QuickActions::Extractor#perform_regex` takes candidate lines only from
  `Banzai.render_result(content, pipeline: :quick_action)[:quick_action_paragraphs]`; `QuickActionPipeline` is
  `MarkdownFilter` then `QuickActionFilter`, which records the source positions of top-level paragraphs (MR !130782
  replaced the regex extractor). To the parser a fence of any length is a code block, never a paragraph, so a `/close`
  line inside it is not a quick action. The AC-1.5 case "a message holding a backtick fence and a `/close` line" pins
  the fence length.
- B3 — resolved. D4 step 5 adds `framework-update-awaiting-approval` before the retitle, and the AC-6.1 to AC-6.3
  oracle asserts "in `ask` the label write precedes the retitle (call order)".
- C1 — resolved. D2 `GitRunner`: standard input closed, both streams to files, `GIT_TIMEOUT_SECONDS`, a timeout
  raising `GitStepError`; `env=framework_settings.isolated_git_env()` (it removes the repository-redirecting variables
  and `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*`), `listing_env()` for the calls on `update.source_url`.

## New text, checked and clean

- D6 step 4's fetch of `refs/heads/framework-update-<tag>` reads the project's own remote with a ref built from a
  validated tag. The takeover lease names its expected value explicitly (`:<X>`), so a remote-tracking ref this fetch
  updates cannot weaken it.
- D6 step 8 counts a create push answered `=` as refused and releases the claim: the more conservative reading.
- Operability's `release-issue <N> --claim-host <host>` / `issue release <N> --claim-host <host>` is an existing
  operator verb (`github_api/commands/claim.py` `OPTION_CLAIM_HOST`, `gitlab_api/commands/issue.py` `issue release`
  usage line): no new authority.
- The E2E clones' two helper entries are `credential_helper_arguments` (`HELPER_RESET = "credential.helper="`, then
  the file helper, whose string holds the file's path and never the token). The script's listing and notes fetch
  reset the helper list again, so the local bare source is offered no credential.
- `hold-check` under `off` exits 13 without reading the hold: that is AC-6.3 and iteration 01's own proposed edit, so
  it is not reopened.

## Findings

### D1 — The GitHub half of the fence claim rests on CommonMark alone
Severity: D
Location: design.md § D5 (the sentence after the body template)
Defect: "so a reference or mention in it stays literal text" is inferred from CommonMark's "not parsed as inlines",
but `#N` references and `@name` mentions are forge extensions outside CommonMark, and GitHub's "Autolinked
references and URLs" page names only wikis and repository files as exclusions, which DL-021 also records.
Proposed-edit: delete ", so a reference or mention in it stays literal text"; the GitLab sentence after it carries the
quick-action claim, the one with a tracker side effect.

Verdict: READY
