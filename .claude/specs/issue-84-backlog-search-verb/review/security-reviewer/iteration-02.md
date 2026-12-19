# Security review — issue #84 design, iteration 2 (delta 24483c7..dd945b8)

Lane: security-reviewer. Subject: the changed regions of `requirements.md` and `design.md`, and the fix sites of
this lane's iteration-1 findings.

## Iteration-1 findings at their fix sites

- B1 (GitHub filter values spliced into `q`): resolved. D5 runs `Filters.admits` on every answered GitHub item
  against `labels[].name`, `user.login` (a null `user` names no author) and `created_at`. D4 makes `github_item_hits`
  take only admitted items, so `complete` sends no `issues/get-comment` read for a dropped item. The AC-1.4 GitHub
  entry holds the two examples (an `--author` with a space, a `--label` with `"`). The `"` Residuals line is gone.
  § Security Considerations "The query" states the re-check. GitHub logins hold no space, so an injected `--author`
  admits nothing. The created ends reach `q` only as `YYYY-MM-DDTHH:MM:SS+00:00` (D4), never as typed, so the
  space separator D3 now accepts cannot split a term.
- C1 (widened hit's `number`/`comment_id`): resolved. The text is applied verbatim to the `QUERY` Residuals line.
- C2 (`page_responses` origin check): resolved. The text is in D2 and § Security Considerations "Credential", and
  the code bears it out: `github_api/transport.py` `_send` raises when `origin(url=url) != origin(url=allowed_origin)`,
  and `_page_items` passes `allowed_origin=API_ROOT`.

## Changed regions

- Two GitHub searches with no `--kind` (D4, D6, `forge_cuts`): each `q` is `<QUERY> repo:<owner>/<repo> is:<kind>`
  plus the filters. The `QUERY` widening stays the residual that passed in iteration 1, and the added `is:<kind>` does
  not contradict it. Both searches are read-only `GET`s through the same record, `Accept` and origin check. Splitting
  `result_cap` per search affects only the `cut` names. The doubled search-rate use is an availability matter: the
  `_send` back-off covers it, and so does the D10 pause.
- `Filters.admits` casefolded on both forges: it only removes items from a forge's answer and never adds one, so it
  cannot widen a search on either forge.
- The new D2 deviation (the GitHub searches skip `registry.pages`' query-name check): they send only the two constant
  names `q` and `per_page`. No caller-supplied name reaches the query.
- D3 `refuse_usage` ordering: the credential file is read before the handler's check, and nothing is sent before that
  check. The ephemeral guard still runs before every handler.
- D5 `search_type=basic`: one more constant query value, encoded by the transport.
- D10 `push_branch` move: `test/forge_gitlab/ephemeral.py` `push_branch` sends its push through the `GitRunner` with
  `authenticated=True`, which supplies the credential-helper options. The GitHub `_push_branch` does the same through
  `_git(..., authenticated=True)`. So the move puts no token on a command line. The restated no-workflow claim holds:
  `test/forge/forge_fixture.py` asserts the seed holds nothing under `WORKFLOW_DIRECTORY` (`.github/workflows/`).
- D8, D9 and the requirements edits (AC-1.3, AC-1.4, AC-7.1) touch no trust boundary.

No A or B finding.

CLEAN
