# Spec review — issue #84 — design iteration 01 (spec lens)

### B1 — The ladder doc this repository reads names a verb its installed wrapper lacks
Severity: B
Location: requirements.md § AC-7.1; design.md § D9 (Rung 2 bullet, `RUNG_2_LADDER` rows), § Residuals
Defect: `docs/ci-capacity-ladder.md` is not in `config/toolchain.json`, and the installed `.claude/rules/remote-ci-must-pass.md` sends this repository's sessions to it, so D9's Rung 2 edit applies at merge. The installed `scripts/github_api/commands/` has no `issue search`, so the duplicate check Rung 2 then names exits 2 until a release is promoted. § Residuals holds back only the wrapper and the toolchain agents.
Material-because: regression — between merge and promotion, Rung 2's duplicate check in this repository runs a verb the installed wrapper refuses (`project-specific.md` rule 2); #85 resolved the same case for Rung 0 this way.
Proposed-edit: in AC-7.1, replace "`docs/ci-capacity-ladder.md` "## Rung 2" and its copy in `prompts/setup-kiro.txt`" with "the copy of `docs/ci-capacity-ladder.md` "## Rung 2" in `prompts/setup-kiro.txt`". In D9, drop `docs/ci-capacity-ladder.md` from the Rung 2 bullet, and drop `RUNG_2_LADDER` and its rows. Append to § Residuals: "`docs/ci-capacity-ladder.md` Rung 2, read here on the installed wrapper, gains `issue search` when the release holding the verb is promoted; one findings-ledger row records it."

### B2 — One "issue search" row per Section cannot fail when one host's list lacks the verb
Severity: B
Location: design.md § D9 Lists and Tests (`PRESENT_ROWS`); § Correctness Properties AC-7.1, AC-7.2
Defect: Part 5.3 and Part 6.2 each hold a GitHub list and a GitLab list, and the orchestrator entries pair a GitHub verb with its GitLab spelling. One "issue search" row at `PART_5_3`, `PART_6_2`, `SUBCOMMANDS_CLAUDE` or `SUBCOMMANDS_KIRO` passes when only one host's list or spelling carries the verb. No row pins the AC-7.1 texts' "the same spelling on" clause, which is what states the GitLab spelling there.
Material-because: AC-7.4 — the test must assert that each text of AC-7.1 and AC-7.2 names the verb on each host, and the designed rows pass with the GitLab list of Part 5.3 or Part 6.2 unedited.
Proposed-edit: in D9 Lists, name each insertion: the GitHub lists of Part 5.3 and Part 6.2 read `` `list-issues`, `issue search` ``; the Part 5.3 GitLab list `` `issue list/show/create/comment/close/reopen`, `issue search` ``; the Part 6.2 GitLab list `` `issue list`, `issue search` ``. In Tests, replace the "issue search" rows at those Sections with these phrases (two rows each at `PART_5_3` and `PART_6_2`), with "issue search (`issue search`)" at `SUBCOMMANDS_CLAUDE` and "issue search / `issue search`" at `SUBCOMMANDS_KIRO`, and add "the same spelling on" at each AC-7.1 Section. In Correctness Properties AC-7.1, AC-7.2, replace "There is one "issue search" row per Section, because the spelling is the same on both hosts." with "Each row ties the spelling to one host's list or entry, because the same spelling cannot show which list holds it."

### C1 — Round one can read past AC-3.1's stop (author point 2)
Severity: C
Location: design.md § D6 steps 1–2; § Correctness Properties AC-3.1
Defect: AC-1.1 needs every search sent, but D6 has round one take a hit from every search. Round one holds at most one hit per search, so this matters only with `--limit 1` and no `--kind` on GitLab. There the notes search starts with 2 hits held and reads page after page until it finds a kept note (filters, kind, `system`), which goes past AC-3.1's stop. Nothing else in AC-1.1 and AC-3.1 conflicts.
Proposed-edit: D6 step 1: "Round one sends every search (AC-1.1). A search asks for a page beyond its first only while the driver holds fewer than `limit + 1` hits." In the AC-3.1 property: "it sends every search, and asks for no page beyond a search's first once it holds `limit + 1` hits."

### C2 — Which created ends are refused depends on the interpreter (author point 1)
Severity: C
Location: design.md § D3 (created ends); requirements.md § AC-2.5
Defect: D3 refuses "what Python 3.9's `datetime.fromisoformat` cannot read". The running interpreter's `fromisoformat` reads that set only on 3.9 and 3.10. From 3.11 it also reads week dates and the basic format (docs.python.org/3.11, "Changed in version 3.11"). CI runs 3.10 (`.github/workflows/ci.yml`) and the venv runs 3.14 (`venv/pyvenv.cfg`), so one argv exits 2 in CI and 0 locally. Both versions take any single character as the separator, so a few non-ISO texts pass. No outcome is wrong on any version.
Proposed-edit: D3: "a created end outside the grammar Python 3.9's `fromisoformat` documents, with `T` or a space as the separator and a trailing `Z` read as `+00:00`, matched by `_search_contract.py` itself, so every supported interpreter refuses the same texts".

### C3 — AC-1.3 promises a comment hit the design records GitHub may not name (author point 4)
Severity: C
Location: requirements.md § AC-1.3; design.md § D4 step 3, § Residuals (`text_matches`)
Defect: The Residual says a comment that `text_matches` omits is not printed, and its item prints as `title_or_body`. AC-1.3 requires one comment hit per matched comment. GitHub documents that text matches cover comment bodies but not that they are complete, so the case has not been observed. The item is still printed, so the duplicate check still finds it.
Proposed-edit: AC-1.3: "… and one comment hit per comment the forge search names as matched (GitHub: a text match on the comment; GitLab: a note of the `notes` scope), …".

### C4 — The commit-plus-filter refusal comes after the credential (author point 3)
Severity: C
Location: design.md § D3 (the handler check); requirements.md § AC-2.5
Defect: The check runs after the credential is read. GitHub `main` refuses a missing credential with exit 2 (`EXIT_REFUSED`). GitLab's refused `config/gitlab.json` is a `GitLabAPIError`, which exits 1. Neither sends a request.
Proposed-edit: append to D3's handler paragraph: "A refused credential or config is reported first, with its wrapper's code (GitHub 2, GitLab 1)."

### C5 — A note chunk is one page only if it is cut before the drops
Severity: C
Location: design.md § D5 Notes
Defect: A chunk of "at most `MAX_PER_PAGE`" of the remaining notes straddles pages once a note is dropped. Building it then asks for the next page before this page's hits are used up, against D6 step 2.
Proposed-edit: "Each page's answered notes, up to `MAX_PER_PAGE` in answer order, are one chunk, and the drops above apply within it."

### C6 — The GitLab docstring's exit-code paragraph still gives 10 to `pipeline wait` alone
Severity: C
Location: design.md § D9 Usage docstrings
Defect: The "Exit codes:" paragraph of `gitlab_wrapper.py` says "10 and 11 `pipeline wait` (above)". D9 adds `issue search`'s 10 to the usage entry only, so the docstring would contradict itself.
Proposed-edit: add to D9: "In `gitlab_wrapper.py`'s Exit codes paragraph, 10 also names `issue search` with no hit."

### C7 — The issue's map work item has no design site
Severity: C
Location: requirements.md § Scope ("its work items"); design.md § D9
Defect: Issue #84's work item "Wrapper docs and `docs/forLLMConsumption.md`" is traced to AC-7.3 for the docstrings, but nothing in the spec names the map.
Proposed-edit: add to D9: "`docs/forLLMConsumption.md`: no edit; it names no wrapper subcommand but `call`."

### D1 — D8's "unless a forge cut is named" reads as a change of exit
Severity: D
Location: design.md § D8
Proposed-edit: "An answer with no hit prints `{"hits": [], "cut": [...]}`, the cut holding any forge cut, and exits 10 (AC-3.3)."

NOT-CLEAN (0 A, 2 B)
