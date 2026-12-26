# Decision Log

## DL-001 — 2026-12-26T14:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier S: the ask is one adapter's hit attribution (`github_api/commands/_issue_search.py`); the shared contract keeps its `matched` vocabulary.
**Driver:** issue #159 Ask and its Tier line ("S — one adapter's hit attribution; M if the chosen design adds a `matched` value"); DL-002 adds no value.
**Alternatives considered:** M with a new `matched` value (DL-002 option b).
**Evidence:** issue #159 body `## Ask`, `Tier:`; `_search_contract.py` `MATCHED_TITLE_OR_BODY`, `MATCHED_COMMENT`.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-002 — 2026-12-26T14:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1 is option (a): a text match whose `object_type` is null names no object; the adapter reads the item's comments (`issues/list-comments`) and prints a comment hit for each comment whose body holds the match's phrase (the fragment before its `\x1f\x1e` marker), compared on letters and digits only, casefolded; no such comment keeps the item hit.
**Driver:** issue #159 AC-1, AC-2 and title ("Name the comment"); the probe of 2026-12-26 (issue #159 comment): four quoted comment-only matches answered `object_type` null, `object_url` `https://api.github.com`, `matches` `[]`, fragment = phrase + `\x1f\x1e`; no fragment is a verbatim or white-space-collapsed substring of its comment, every one is after removing all but letters and digits.
**Alternatives considered:** (b) a new `matched` value: no request, but a contract change on both wrappers and the comment still unnamed; (c) no other GitHub source documents the comment (docs.github.com "Text match metadata" says nothing of a null `object_type`).
**Evidence:** `_issue_search.py` `_comment_id`, `github_item_hits`; issue #159 probe comment; docs.github.com/en/rest/search/search "Text match metadata".
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-003 — 2026-12-26T14:15Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2 needs no GitLab case: a GitLab notes hit is the note itself, its own `id` (`_kept_note`), so no GitLab hit can claim a title/body match a note made; whether basic search reads quotes literally does not change any label.
**Driver:** issue #159 open question 2 and work item 5; AC-3 holds because the vocabulary is unchanged (DL-001).
**Alternatives considered:** a `test/forge_gitlab/` quoted case: it would test GitLab's matching, not the label at stake.
**Evidence:** `gitlab_api/commands/_issue_search.py` `_kept_note`, `SCOPE_NOTES`; docs.gitlab.com/api/search/ "Search a project" notes example (the note's `id`, `noteable_iid`); docs.gitlab.com/user/search/ ("exact substring matching", no quote syntax).
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md

## DL-004 — 2026-12-26T14:45Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Accept iteration 01's B1, C1, C2 and D1 as proposed, by restatement: the comments reach `github_item_hits` as a keyword defaulting to none (the property test stays unedited), a non-string `fragment` gives an empty phrase, `_await_hit` also returns its document, the residual names the schema's null `object_type`; cuts keep change.md under its cap.
**Driver:** review/combined/iteration-01.md B1, C1, C2, D1; the spec-author's note that the probe saw the null shape only for phrases of five to eight words, so the two-word forge phrase may answer well formed and pass before the fix: the unit rows carry the red, the forge case guards the behaviour.
**Alternatives considered:** a longer forge phrase: `COMMENT_BODY` holds no other adjacent words free of an apostrophe that A does not also hold (spec-author report).
**Evidence:** review/combined/iteration-01.md; test/test_github_api_issue_search_properties.py; test/forge/forge_issue_search.py COMMENT_BODY, _await_hit.
**Supersedes:** none
**Artifacts touched:** change.md, decisions/decision-log.md

## DL-005 — 2026-12-26T15:00Z — issue-work-orchestrator — phase:SPEC_REVIEW

**Decision:** Approve change.md for implementation after combined review iteration 02.
**Driver:** review/combined/iteration-02.md Verdict READY, A=0 B=0 C=0 D=0; every iteration-01 finding RESOLVED.
**Evidence:** review/combined/iteration-02.md; `wc -c change.md` 7989, no line over 120 columns.
**Supersedes:** none
**Artifacts touched:** decisions/decision-log.md
