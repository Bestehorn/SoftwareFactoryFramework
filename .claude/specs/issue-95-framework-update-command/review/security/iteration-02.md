# Security review — iteration 02 (delta)

## Resolution of iteration 01

| ID | Sev | Judgement | The text that now stands |
|---|---|---|---|
| B1 | B | RESOLVED | Security Considerations, "Fetched code": "no step verifies that `<tag>` is the operator's release (signing is out of scope). In `auto` under `delivery.merge` `direct` such a tag is applied and merged with no person in the loop; `ask`, the hold and the release-age delay (`update.minimum_release_age_days`) are the operator's brakes." Residuals: "Release authenticity: no step proves `<tag>` is the operator's release; signed tags stay open (report section 9)." |
| B2 | B | RESOLVED | D11 item 8: "`--reason '<one line>'` — single quotes, the line holding no `'`, so Bash expands nothing in it (D6)"; D6 carries the same rule with the GNU Bash "Single Quotes" quote; the Untrusted-input bullet says "passed in single quotes". |
| C1 | C | APPLIED IN PART; residual routed | D11 item 3: "`git -c credential.helper= -c core.askPass= clone -- '<url>' <framework>` (#93's credential-free options)". The guard is declined to Residuals: "The update run's clone does not apply `url_refusals`; `skip` sends GitHub no `not_planned`: findings-ledger rows." |
| C2 | C | RESOLVED (known limit) | D5: "Known limit: GitLab's `mr list` filters by `source_branch` and `state` only (`gitlab_api/commands/mr.py` `list_mrs`), so `skip` also closes a fork's open MR of that branch name; a closed MR can be reopened." |
| C3 | C | RESOLVED | D3: "`<span>` is the text before the first line boundary `str.splitlines` recognises in `<tag>`'s tag message". |
| C4 | C | RESOLVED | Glossary: "Hold issue: an open issue titled exactly `Framework updates held` that carries `framework-update-hold` (`hold` creates it with that label alone)". This matches D7 `release`, which lists the labelled issues and closes those titled `HOLD_TITLE`. |

Evidence for the judgements:
- B2: a local Git Bash run of `printf '[%s]\n' '$(echo expanded) `echo expanded` $HOME'` printed
  ``[$(echo expanded) `echo expanded` $HOME]``. Nothing inside single quotes is expanded, so the fetched-text-executes
  path is closed.
- C1, clone form: `git clone -h` prints `usage: git clone [<options>] [--] <repo> [<dir>]`, so `--` ends option parsing
  before the URL. The `-c` pair equals `CREDENTIAL_FREE_OPTIONS` of `framework_update_issue.py`, which slices it from
  the check's listing (`framework_update_check.py`: `credential.helper=`, `core.askPass=`).
- C1, routing: Residuals names the findings ledger. A Grep for `url_refusals` under the worktree's `docs/` finds no row
  yet. Per `issue-filing-discipline.md` ("committed in the change they came from, before its push") the row is owed at
  implementation, not in the spec. The routing is recorded.

## New findings on the changed text

No new A or B. Checked:
- The single-quoted `--reason` rule (D6, D11 item 8, the Untrusted-input bullet).
- The new clone command form (D11 item 3).
- The Fetched-code bullet.
- D11 item 7's returned-work path (a fix PR `Refs #<N>` or the `reverify` label, never `fail`).
- The local-branch deletions at items 2, 6 and 8 (each behind the `git log origin/...` empty check).
- D12's settings-PR fix worktree.
- The glossary and D3 restatements.

None of them opens a new trust boundary or a new input path.

### C5 — C — design.md § D11 item 3; § Residuals (the `url_refusals` line)
Severity: C
Location: design.md § D11 item 3; § Residuals
Defect: The fix put the trunk's `update.source_url` inside single quotes on a Bash command line. A `'` in the value ends
that quoting, so any text after it reaches the shell unquoted. Nothing excludes the character: the schema has no rule
for it, and `url_refusals` would not refuse it either. Item 8 excludes `'` from the reason text, but item 3 has no such
rule for the URL.
Evidence:
- `framework_settings.SCHEMA` `Key(name=KEY_UPDATE_SOURCE_URL, kind=KIND_STRING, ..., allowed=None)`.
- `framework_update_check.url_refusals` checks only `OPTION_PREFIX`, `TRANSPORT_SEPARATOR` and user information.
- A local Git Bash run of `printf '[%s]\n' 'https://host/a'$(echo INJECTED)'b.git'` printed
  `[https://host/aINJECTEDb.git]`.

Only the trunk writes the value, through a settings PR or `record-source`. The trunk's writers already control the
scripts the agents run, so no trust boundary is crossed: a hardening opportunity, not a B.
Proposed-edit: Residuals, replace the last line with "- The update run's clone does not apply `url_refusals`, and a `'`
in `update.source_url` ends item 3's single quotes; `skip` sends GitHub no `not_planned`: findings-ledger rows." A guard
in item 3 would add scope (`proportionality.md` § Scope freeze).

Verdict: READY — CLEAN (0 A, 0 B); C: 1, D: 0
