# Standards review — design iteration 04 (issue #84, delta cdc3c73..a597891)

## Iteration-3 findings at their fix sites

- D1 (`issue.py` symbol for the label comparison): resolved. D5's label bullet now reads "as `issue.py`
  `_verify_claim` compares labels". `gitlab_api/commands/issue.py` `_verify_claim` tests `label in labels`, an exact
  comparison, which is the GitLab rule the bullet states. The author bullet's `_named_user_id` still casefolds both
  sides (`username.casefold()`), as cited.

## The delta's other changes, checked against the project's rules

The revision touches `design.md` only (`git diff --stat cdc3c73 a597891`: one file).

- D5's GitLab unit against its source: `registry.pages` returns the generator `Transport.pages` gives
  (`gitlab_api/registry.py` `pages` docstring), and `Transport.pages` yields items (`yield from _page_items`), each
  page fetched only when the previous one is used up, with `per_page=MAX_PER_PAGE` added under `Paging.OFFSET`
  (`gitlab_api/transport.py` `Transport.pages`; `MAX_PER_PAGE` is defined there). `analytics#search-a-project` is
  declared `paging=Paging.OFFSET` (`gitlab_api/families/analytics.py`). So "one list per answered item" for the item
  scopes and a notes chunk of `MAX_PER_PAGE` notes in answer order describe what the existing transport yields. No new
  transport method is needed and none is declared.
- D5 against D2: D2's bullet now names D5 as giving GitLab's lists, and the "empty when every answer on the page
  drops" case is a dropped item (item scopes) or an all-dropped chunk (notes). Laziness holds at both granularities,
  because an item list never fetches an HTTP page before its item is pulled, and a full chunk ends at a page's
  last note.
- D5 against D6 and the AC-3.1 example: with no `--kind` and `--limit 1`, round one takes one hit each from `issues`
  and `merge_requests` and the empty first `notes` chunk. The driver then holds `limit + 1` hits, so D6 step 1 asks
  `notes` for no page beyond its first, and the recorded requests are exactly the three first pages, as the example
  states. A list finer than an HTTP page changes only the request count, never the flattened hit order the
  property's reference round merge reads.
- AC-1.4's property, "for both `fold_labels` values", matches D2's `Filters.admits(..., fold_labels=)` signature.
- D3's `--author` row and the new Residuals line: the parenthesis is removed and one line is added. `## Residuals`
  holds ten lines, within `proportionality.md`'s scope-freeze bound. No acceptance-criterion id, requirement or
  mechanism was added.

CLEAN
