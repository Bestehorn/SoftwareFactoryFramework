# Spec review: issue-215-forge-server-error-recovery, iteration 02 (tier S, combined lenses, delta)

change.md measures 7,989 B (`wc -c`), under the 8,000 B cap. The two edits below together cut 11 B.

### C1 — "the file's text" can be read as the raw title file
Severity: C
Location: change.md § Acceptance criteria (the helpers paragraph, `create_issue`'s title filter)
Defect: `_quote_bearing_issue` writes `BYTE_ORDER_MARK + QUOTED_TITLE + CR_LF`, and the wrapper sends
`text_file.read_text_file`'s value, which drops the byte-order mark and one final line end. So the title the issue
holds is `QUOTED_TITLE`. A helper given the file read with `Path.read_text` (`"\ufeff…\n"`) lists none on a read-back,
resends, and leaves a second quote-bearing issue. AC-7 ("the title its site sends today") already fixes the right
value, and no offline row checks what the site passes.
Proposed-edit: "(for `--title-file`, the file's text)" → "(for `--title-file`, `QUOTED_TITLE`)".

### C2 — AC-6's count has two readings for a helper
Severity: C
Location: change.md § Acceptance criteria AC-6; § Tests AC-6
Defect: a helper that gives up has sent `SERVER_ERROR_ATTEMPTS` creations and as many read-backs (AC-1, AC-6's
parenthetical). Both "the invocations sent" (AC-6) and "`SERVER_ERROR_ATTEMPTS` invocations" (Tests) then fit either
count, so T-1's assertion and T-3's message can be written to different numbers.
Proposed-edit: AC-6 "and the invocations sent." → "and that count."; Tests AC-6 "`SERVER_ERROR_ATTEMPTS`
invocations;" → "`SERVER_ERROR_ATTEMPTS` 5xx answers;".

## Delta checked, no finding
- Iteration-01 dispositions. B1 is resolved: AC-3 gives a `create-pr` resend answered 422 one more read-back, UB-3 says
  "a first creation answered 4xx", and Tests AC-3 carries the 422-then-one row. C1 is resolved: "nothing sent after
  it" and "no deletion after the 404". D1 is resolved: the `ERROR:` line comes from `_run_command`, its text from
  `transport._failed`. D2 is resolved: "every T-1 and T-2 row but UB-3's deletion row". The `create_issue` rows stay
  red too, because the helper is new.
- The `issue list` read-back. In `_issue_list.cmd_issue_list`, `--state` takes `all`, the read follows `link` to the
  last page with `per_page` `GITHUB_MAX_PER_PAGE`, every entry carrying `pull_request` is left out, and the result is
  one indented JSON list (`[]` for none, exit 0; a failure exits 1 with nothing printed). `claim.py` registers it
  (`add_list_verb`). `forge_framework_update` already sends `issue list --state all`.
  `docs/api-reference/github/rest/issues.md` gives `issue` for both `issues/list-for-repo` and `issues/create`, so a
  listed item holds every field the sites assert: number, title, body, state, labels, assignees, `html_url` and
  `created_at`.
- Title uniqueness. `ephemeral_repository` is session-scoped. In it the titles are: `forge_issue_search`'s
  `ISSUE_TITLE`, `CLOSED_TITLE` and `QUOTED_TITLE` (distinct module literals, made once by a module-scoped fixture or
  one test); `forge_subcommands`' `ISSUE_TITLE` (run id); `forge_claim_race`'s `RACE_TITLE` per round, `RECLAIM_`,
  `RETIRE_` and `CHECK_TITLE` (run id); `forge_collaboration`'s prefix + `uuid4().hex`; `forge_framework_update`'s
  `HOLD_TITLE` and `FACT_TITLE` (run id, each sent once). `forge_merge_steward` uses its own repositories, with
  `ISSUE_TITLE.format(branch=…)` over distinct `CHANGE_BRANCHES` and `STACK_BRANCHES`. The claim holds at every site.
- Sites and modules. The seven `CMD_CREATE_ISSUE` uses and the four `CMD_CREATE_PR` uses are exactly the Files sites.
  T-4 names their seven modules. `_support()` is absent only from `forge_claim_race` and `forge_collaboration`, the
  two Files names. Every other `create-pr`/`create-issue` text in `test/forge/forge_*.py` is a docstring or a comment.
  `test_forge_suite_layout.string_constants` already excludes docstrings, so the AC-7 row covering both literals can
  be written and fails today.
- Testability. Every AC and UB has an offline row through `_recording_runner` (generic `script`) and `_NotedPauses`
  (the module's `time`). "Beside an issue of another title" fails a helper that does not filter by title; the
  recorded read-back argv fails `--state open`; "nothing sent after it" fails a helper that keeps resending.
- Spec hygiene. There are no line numbers, byte counts or durations. Run ids and attempt numbers are identifiers, and
  the pause is the named `SERVER_ERROR_PAUSE_SECONDS`. No criterion goes beyond the ask: DL-002 records the
  `create-issue` widening against #215's ask and an observed 500, and the lagging-listing duplicate issue is a
  recorded Residual.
- Security. The error names the last `ERROR:` line (method, `render_url`-redacted URL, status) and a count. The token
  travels only in the transport's header. No helper argv holds a credential; titles and bodies are test literals.
- Operability. Nothing under `src/` changes (UB-1). The `forge` job on `pull_request` and on `push` to `main` is the
  E2E check, and a 5xx cannot be provoked on github.com, so the AC rows carry the proof.

## Coverage (tier S)
| Id | Test | Falsifiable |
|---|---|---|
| AC-1 | T-1: 5xx, then creation and read-back recorded, one pause, both helpers | yes |
| AC-2 | T-1: one listed is answered (issue beside another title); failed or two listed raise, nothing after | yes |
| AC-3 | T-1: every 5xx, empty read-back, equal creations; `create-pr` 422 then one listed | yes |
| AC-4 | T-1: every 5xx, then success: two equal deletions, one pause | yes |
| AC-5 | T-1: 404; 5xx then 404; no deletion after it | yes |
| AC-6 | T-1: all 5xx and empty read-backs; all-5xx deletions; message and count | yes; C2 fixes the count |
| AC-7 | T-2: `ast` of `test/forge/forge_*.py`, both literals, each site's helper call | yes |
| UB-1, UB-2 | transport suite unedited and green; no `src/` file in the diff | protects |
| UB-3 | T-1: 422 creation for each helper, 403 deletion; provision case unedited | yes |
| UB-4 | teardown, `created=None` and sweep tests unedited | protects |
| UB-5 | GitLab support and layout tests; `forge-gitlab` job | protects |
| E2E | `forge` job of the PR and trunk `ci` runs | yes |

No property test is owed: AC-3 and AC-4 parametrise over the 5xx statuses, and the other rows fix single values.

CLEAN (0 A, 0 B)

Verdict: READY
