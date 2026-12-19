# Best-practice review — iteration 04 (delta)

Lane: best-practice-reviewer. Delta: cdc3c73..a597891, `design.md` only (`git diff --stat` shows `requirements.md`
unchanged). No GitHub or GitLab documentation MCP server is installed. I read the product source and fetched
docs.github.com and gitlab.com on 2026-12-19.

## Iteration-3 findings at their fix sites

My lane had no findings in iteration 3. There is nothing to resolve.

## Changed regions checked and consistent

- D5's GitLab unit against D2, D6 and the AC-3.1 example:
  - The new claim holds. `gitlab_api/registry.py` `pages` returns "the items of every page" from `transport.pages`.
    `gitlab_api/transport.py` `Transport.pages` yields each page's items, "each page fetched only when the previous
    one is used up". The next `_send` runs only when the generator is resumed after a page's last item. The
    `analytics#search-a-project` record (`gitlab_api/families/analytics.py`) is `Paging.OFFSET`, so
    `per_page=MAX_PER_PAGE` (100) is added. That equals GitLab's documented maximum (`docs/api-reference/gitlab/
    conventions.md`, `per_page` default 20, maximum 100).
  - Item scopes, one list per answered item: there is no page boundary for the driver to see. A list after a page's
    last item resumes the generator and sends the next page. D6's "asks for a page beyond its first only while it
    holds fewer than `limit + 1` hits" is therefore a rule about when the driver pulls a list. It matches D2's "fetches
    a page only when the previous one is used up".
  - Notes chunk of `MAX_PER_PAGE` items: when a page is full, taking exactly `MAX_PER_PAGE` items stops after that
    page's last item without resuming the generator, so the chunk is that page. A short last page ends the iterator.
    `_next_page_url` finds no next page, so no further request is sent.
  - AC-3.1 GitLab example, traced: `--limit 1` needs 2 hits. Round one gets `issues` page 1 (1 held), then
    `merge_requests` page 1 (2 held), then `notes` page 1 as one chunk, all system notes, so the list is empty. The
    driver holds `limit + 1` hits, so it pulls no second notes chunk and page 2 is never asked for: three requests. An
    adapter that skips the empty chunk would send a fourth request for notes page 2, and the example rejects it. An
    adapter that tests the iterator for exhaustion by pulling one item more also sends that fourth request, and the
    example rejects it too.
  - Pages that GitLab shortens: `app/services/search_service.rb` `redact_unauthorized_results` redacts after
    pagination. For an `ActiveRecord::Relation` it returns `results_collection.id_not_in(...)` and re-queries, so the
    page keeps its limit. Only array results are re-paginated short through `Kaminari.paginate_array`. The API path
    is `lib/api/search.rb` → `search_service.search_objects`. Basic search, which D5 pins, gives relations, so the
    notes chunk and the forge page stay the same. No finding.
- `Filters.admits` label rule, "as `issue.py` `_verify_claim` compares labels": `gitlab_api/commands/issue.py`
  `_verify_claim` tests `label in labels`, an exact comparison. That matches GitLab's case-sensitive titles, which
  iteration 3 checked.
- D3 `--author` without "(`<slug>[bot]` for an app)", and the new Residuals line on GitHub App authors: the citations
  hold.
  - docs.github.com "Searching issues and pull requests", "Search by author", documents `author:app/USERNAME`
    ("`author:app/robot` matches issues created by the integration account named 'robot'"). The table has no
    `[bot]` form.
  - docs.github.com "Automating Dependabot with GitHub Actions" gives
    `github.event.pull_request.user.login == 'dependabot[bot]'`.
  - So `--author app/<slug>` sent as `author:app/<slug>` is answered by GitHub but compared with `user.login`
    `<slug>[bot]`, and `Filters.admits` drops it, as the line states. The line is a residual and adds no mechanism.
- The Testing Strategy property now runs both `fold_labels` values. It touches no external API.

## Findings

None.

## Verdict

CLEAN
