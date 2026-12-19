# Spec review — issue #84 — design iteration 02 (spec lens, delta 24483c7..dd945b8)

Iteration-1 fix sites:
- B1 resolved. AC-7.1 names only the `prompts/setup-kiro.txt` copy, D9 drops the ladder site and `RUNG_2_LADDER`, and § Residuals carries the promotion line. No test compares `docs/ci-capacity-ladder.md` with its copy.
- B2 resolved. The per-list phrases match the current Part 5.3 and Part 6.2 lists and both "Subcommands you rely on" forms. The ABSENT row "plus a title/body search on the mechanism's terms" matches across the line break in the Rung 2 copy, because `Section.text` folds whitespace.
- C1 to C7 and D1 are resolved at their fix sites.

### B1 — GitLab label filter now casefolds titles that GitLab keeps distinct by case
Severity: B
Location: design.md § D5 (`Filters.admits`, first bullet), § D2 (`Filters`), § Correctness Properties AC-1.4
Defect: The delta changed the label check from exact to casefolded on both forges. GitLab label titles are case-sensitive: GitLab source `app/models/label.rb` declares `validates :title, uniqueness: { scope: [:group_id, :project_id] }` with no `case_sensitive: false`, and its `with_title` scope compares exactly. So a project can hold both "Bug" and "bug", and `--label bug` then prints an item that carries only "Bug". The new AC-1.4 case "a label … in another case [is] admitted" pins this on GitLab. The base package compares labels exactly (`issue.py`: `label in labels`, `in_progress_label in _labels(issue=issue)`).
Material-because: AC-1.4 — on GitLab the verb prints a hit whose item does not carry the named label (Glossary "Filters": "carries the label").
Proposed-edit: D5's first bullet becomes "the label equals one of the label names: casefolded on GitHub, whose `label:` qualifier is not case sensitive; exactly on GitLab, whose label titles are case-sensitive (GitLab source `app/models/label.rb` `with_title`), as `issue.py` compares labels;". D2 becomes "`Filters` with `admits(labels=, author=, created_at=, fold_labels=)` (D5), which GitHub calls with true and GitLab with false". In AC-1.4, replace "On both, a label and an author in another case are admitted." with "On both, an author in another case is admitted; a label in another case is admitted on GitHub and prints no hit on GitLab.". The property's reference takes both label rules.

### C1 — D4 sends `is:pr`, but the sources it cites for the 422 name `is:pull-request` (author point 2)
Severity: C
Location: design.md § D4 (first paragraph, `q`), § Correctness Properties AC-1.1, AC-1.2; requirements.md § AC-1.2
Defect: Both sources that D4 cites for the 422 name `is:pull-request`. The REST Note says: "Requests that don't include the is:issue or is:pull-request qualifier will receive an HTTP 422". GitHub's answer to a fine-grained token is `"Query must include 'is:issue' or 'is:pull-request'"` (github.com/symfony/flex/issues/974, fixed by appending `+is:pull-request` in symfony/flex commit f96b8bf). The search-syntax page documents `is:pr` and `type:pr` but never says the check accepts them, and no other source I found says so. If the check does not accept `is:pr`, every GitHub search with no `--kind` or with `--kind pr` exits 1 on the forge suite's token. Only D10's cases would show it, and only in CI.
Proposed-edit: in D4, change "`is:issue`, then `is:pr`" to "`is:issue`, then `is:pull-request`", and change "`<kind>` being the search's `issue` or `pr`" to "the search's qualifier, `is:issue` or `is:pull-request`". AC-1.2 becomes "(GitHub `is:issue` or `is:pull-request`; …)". Make the same change in the AC-1.1 and AC-1.2 test entries. The `--kind pr` option and the `pr` hit kind stay as they are.

### D1 — AC-2.5's "not ISO 8601" names fewer texts than D3 refuses (author point 1)
Severity: D
Location: requirements.md § AC-2.5
Defect: The added "a week date" case is not a new criterion. It is a case of D3's restated grammar:
- Python 3.9's documented `fromisoformat` grammar, `YYYY-MM-DD[*HH[:MM[:SS[.fff[fff]]]][+HH:MM[:SS[.ffffff]]]]`, has no week date.
- From 3.11, `fromisoformat` reads one (docs.python.org/3.11: `datetime.fromisoformat('2011-W01-2T00:05:23.283')`, "Changed in version 3.11").
- So this case is what shows that the contract decides, not the interpreter. The base design already refused week dates on Python 3.9 and 3.10.

The case still asserts exit 2 for an ISO 8601 text, though, while AC-2.5 says it refuses "a created time that is not ISO 8601".
Proposed-edit: AC-2.5: "a created time outside the ISO 8601 calendar date or date-time form that design.md D3 fixes".

NOT-CLEAN (0 A, 1 B)
