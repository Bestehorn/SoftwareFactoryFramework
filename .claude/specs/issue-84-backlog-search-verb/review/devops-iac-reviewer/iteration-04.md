# DevOps / IaC review — design iteration 04, delta cdc3c73..a597891 (issue #84)

## Iteration-3 findings of this lane at their fix sites

None to check: iteration 03 of this lane was CLEAN with no C or D.

## Changed regions checked

The delta touches `design.md` only (`git diff --stat cdc3c73 a597891`: one file). No IaC, workflow, deploy stage or CI
job is touched. D10 and the E2E paragraph (the `forge` and `forge-gitlab` jobs, no human step) are unchanged.

- D5's GitLab unit, against the code it cites:
  - `gitlab_api/registry.py` `pages` returns the generator from `Transport.pages`. `Transport.pages` does
    `yield from _page_items(...)` and only then computes `_next_page_url` and sends the next page. The next page is
    therefore sent only when the item after a page's last item is asked for.
  - `analytics#search-a-project` is `Paging.OFFSET` (`gitlab_api/families/analytics.py`), so `per_page=MAX_PER_PAGE`
    is added, and a full page holds `MAX_PER_PAGE` items.
  - Item scopes, one list per answered item. A next page is sent only when the driver asks for the list after a
    page's last item. D6 step 1 allows that only while the driver holds fewer than `limit + 1` hits. This adds no
    request compared with lists per page.
  - Notes, `MAX_PER_PAGE` at a time in answer order. A chunk is exactly one full page, and completing it sends nothing
    more, because the generator is suspended at that page's last yield. A short last page ends the generator with no
    request.
- The AC-3.1 GitLab example, walked through D6 (no `--kind`, `--limit 1`):
  - In round one, `issues` gives its one hit (1 held) and `merge_requests` gives its one hit (2 held, which is
    `limit + 1`).
  - `notes` is still sent in round one (AC-1.1). Its first chunk is the full page of system notes, all dropped by
    D5's third drop. No note is left, so no parent list is read.
  - The driver holds `limit + 1`, so `notes` asks for no second list (D6 step 1). `complete` reads nothing for GitLab
    item hits, because D5 reads only for commit hits.
  - The requests are exactly the three first pages, as the example states.
  - Under `FakeGitLab.script` (unscripted request fails), the example also fails an adapter that pulls the next note
    before it yields a full chunk, because that pull would send page 2.
- D2's bullet hands GitLab's lists to D5. Read with D5's lists as its pages, D6's laziness and stop rules hold
  unchanged, so D2, D5, D6 and the example agree on which requests are sent.
- Runtime effect: no request added, no new failure mode, no new exit. The rate-limit path is unchanged: `Transport`
  waits out a 429, then raises `GitLabRateLimitError`, exit 1.
- The `--author` row no longer carries `<slug>[bot]`. D10's `--author` case passes the token's own login
  (`users/get-authenticated`; GitLab `software-supply-chain-security#as-a-regular-user-1`), so the forge jobs are
  unaffected. The GitHub App line is a residual and touches no runtime path.
- `Filters.admits` property over both `fold_labels` values: the Hypothesis module in `test/` is already named in
  the Testing Strategy properties row and runs in the CI suite. No job changes.
- "`issue.py` `_verify_claim`": text only.

CLEAN
