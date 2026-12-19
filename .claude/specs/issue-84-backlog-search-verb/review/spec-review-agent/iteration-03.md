# Spec review — issue #84 — design iteration 03 (spec lens, delta b74ea62..affd6c6)

Iteration-2 fix sites:
- B1 resolved. D5's first bullet compares labels casefolded on GitHub and exactly on GitLab, and cites `label.rb` `with_title` and `issue.py`. D2 declares `admits(..., fold_labels=)`, with true from the GitHub adapter and false from the GitLab adapter. The AC-1.4 entry and its property take both label rules.
- C1 resolved. D4's opening paragraph and `q` bullet, requirements AC-1.2, and the AC-1.1 and AC-1.2 entries all send `is:pull-request`. `--kind pr` and the `pr` hit kind are unchanged. `is:pull-request` matches the Note's spelling and the error text quoted in symfony/flex#974.
- D1 resolved. AC-2.5 now names "the ISO 8601 calendar date or date-time form that design.md D3 fixes".

The other changed regions are consistent with each other:
- D2's per-page searches agree with D6 steps 1 and 2 and with the AC-3.1 property ("each a list of pages of hits").
- The per-search `result_cap` case agrees with D4's `forge_cuts()`.
- The forced-drop GitHub cases agree with D5's re-check.
- D10's `push_branch` naming matches `test/forge_gitlab/ephemeral.py` `_branch_file` / `BRANCH_COMMIT_MESSAGE`. No `forge_subcommands.py` assertion reads `BRANCH_FILE` or `COMMIT_MESSAGE`.

### C1 — On GitLab, D2's "one list of hits per page" has a page boundary only for notes
Severity: C
Location: design.md § D2 (`SearchForge.searches`), § D5 (first paragraph; "Notes.")
Defect: D5 builds every GitLab search on `registry.pages`. That function returns `Transport.pages`, which yields items, not pages: "The items of every page of a list endpoint" (`gitlab_api/transport.py` `Transport.pages`, `yield from _page_items(...)`). So the GitLab adapter cannot see where a page ends. D5 defines a unit only for notes ("up to `MAX_PER_PAGE` in answer order"). It defines none for the `issues`, `merge_requests` and `commits` scopes, which the delta now requires to be yielded one list per page. Two implementers can therefore build different GitLab adapters for the same text: one that groups items by count, and one that yields a list per item. On a fake that scripts pages shorter than `MAX_PER_PAGE`, a count-grouped adapter requests later pages while it builds its first list. That fails the AC-3.1 example, "no page after the one holding the extra hit".
Proposed-edit: in D5's first paragraph, after "`Transport.pages` adds the largest `per_page` (`MAX_PER_PAGE`).", add "`registry.pages` yields items, not pages, so each GitLab search yields one list per answered item, and a notes list is D5's chunk." Alternatively, restate the notes rule's "Each page's answered notes, up to `MAX_PER_PAGE` in answer order" as the unit of every GitLab scope. The author picks one, and the AC-3.1 GitLab example's fake pages follow it.

### C2 — The `--author` help names `<slug>[bot]` for an app, a form GitHub's search docs do not document
Severity: C
Location: design.md § D3 (`--author` row), § D5 ("so the check drops no item GitHub's `label:` or `author:<login>` answered")
Defect: The delta's `--author` row tells a caller to pass an app as `<slug>[bot]`, and D4 sends that as `author:<slug>[bot]`. GitHub documents `author:app/robot` for "an integration account" (docs.github.com "Searching issues and pull requests", "Search by author"). The page lists no `author:<slug>[bot]` form, and no source I found confirms that GitHub's search accepts one. The other form also prints nothing: with `--author app/<slug>`, `Filters.admits` compares `app/<slug>` against `user.login` `<slug>[bot]` and drops the item. So the help text advertises an app form that the design does not show to work.
Proposed-edit: delete "(`<slug>[bot]` for an app)" from D3's `--author` row. Add one `## Residuals` line: "An item opened by a GitHub App: GitHub documents `author:app/<slug>`, which `Filters.admits` drops against `user.login` `<slug>[bot]`, and `author:<slug>[bot]` is undocumented."

CLEAN
