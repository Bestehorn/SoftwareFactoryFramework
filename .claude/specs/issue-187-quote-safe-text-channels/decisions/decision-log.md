# Decision Log

## DL-001 — 2026-12-29T02:02:54Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Tier M, as filed: one contract change (text that does not cross argv) applied to both wrappers, the shared search contract and the instruction texts, with a design choice among the listed options.
**Driver:** Issue #187 body `Tier: M`; `proportionality.md` tier M row.
**Alternatives considered:** S — rejected, a new option family on two wrappers and a changed search document are a new interface.
**Evidence:** issue #187 `## Ask`, `## Options for the spec`; docs/reports/string-parameter-quoting-review-2026-12-27.md § Recommendations R1, R2, R4, R9
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-002 — 2026-12-29T02:02:54Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 1: a phrase option sits beside the free `QUERY`, which keeps its forge syntax unchanged; the adapter writes the forge quotes for each phrase.
**Driver:** UB-1 (inline `QUERY` continues to work as today); AC-1 (a phrase matches as one phrase from any shell).
**Alternatives considered:** replace forge quoting inside `QUERY` — rejected, it changes what an existing `QUERY` means and breaks UB-1.
**Evidence:** issue #187 `## Open questions`, AC-1, UB-1; report § Recommendations R1
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-003 — 2026-12-29T02:02:54Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 2: every free-text input of both wrappers is in scope; "GitLab first" is only the order of the implementation waves.
**Driver:** AC-2 ("Every free-text input of both wrappers SHALL have a way in that does not cross argv").
**Alternatives considered:** GitLab bodies only — rejected, it leaves the GitHub titles and messages of F2 exposed and does not meet AC-2.
**Evidence:** issue #187 AC-2, `## Open questions`; report § Layer 3 (the inventory of inputs with no file channel)
**Supersedes:** none
**Artifacts touched:** requirements.md

## DL-004 — 2026-12-29T02:02:54Z — issue-work-orchestrator — phase:CLASSIFY

**Decision:** Open question 3: the way in is a file only; no standard-input channel is added.
**Driver:** AC-2 needs one way in that does not cross argv; agents write files with their native Write tool and no shell, while a standard-input channel needs a shell pipe and a second contract per option.
**Alternatives considered:** standard input (`-`) beside the file — rejected as a second interface the ask does not need; reversible if a caller needs it.
**Evidence:** issue #187 `## Open questions`, AC-2, AC-3; `native-tools-over-shell.md` (files are written with Write); report § Recommendations R2
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-005 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** File options are named `--<name>-file PATH` beside each inline `--<name>`, on both wrappers.
**Driver:** AC-2; the spelling GitHub's `--body-file`, `glab`'s `--description-file` and `src/hooks/gate_filing.py` `BODYFILE_FLAGS` already use.
**Alternatives considered:** one generic `--text-file NAME=PATH` — rejected, no handler reads it and the filing gate does not know it.
**Evidence:** design.md § Decisions needed item 1, § D2, § D3
**Supersedes:** none
**Artifacts touched:** design.md

## DL-006 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Inline and file given together exit 2 at parse time (one mutually exclusive group per new pair); the existing GitHub `--body`/`--body-file` pair keeps its exit 1.
**Driver:** AC-3 (refuse before any request); UB-2 (the fork-pinned `BOTH_BODIES_REFUSAL` exit 1).
**Alternatives considered:** a handler refusal with exit 1 everywhere — rejected, it reads credentials before refusing.
**Evidence:** design.md § Decisions needed item 2, § D1; `github_api/commands/_common.py` `resolve_body`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-007 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `call` gains `--raw-field-file NAME=PATH` and `--field-file NAME=PATH`, appending to the members `-f`/`-F` share; GitLab's multipart `--file` stays separate.
**Driver:** AC-2 covers `call -f/-F`; a JSON string value always holds `"`.
**Alternatives considered:** `-f` only — rejected, it leaves every `-F` string argv-only.
**Evidence:** design.md § Decisions needed item 3, § D4
**Supersedes:** none
**Artifacts touched:** design.md

## DL-008 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** `QUERY` becomes optional; a search needs one of `QUERY`, `--query-file` or `--phrase`, and `QUERY` with `--query-file` exits 2, both checked in `SearchRequest.from_args`.
**Driver:** AC-1 (a phrase-only search); UB-1 (an inline `QUERY` works as today).
**Alternatives considered:** `QUERY` required — rejected, a phrase-only search would be impossible.
**Evidence:** design.md § Decisions needed item 4, § D6
**Supersedes:** none
**Artifacts touched:** design.md

## DL-009 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The search document gains a first key `query`, the text the contract composed (free query, then the quoted phrases), written by `search_document` so both forges print one value.
**Driver:** AC-4; the equivalent-fakes parity test.
**Alternatives considered:** echo the forge's full request — rejected, it differs per forge (`repo:` on GitHub).
**Evidence:** design.md § Decisions needed item 5, § D6; `_search_contract.py` `search_document`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-010 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The shared quoting text is `clients/common/docs/wrapper-text.md`, installed by the existing `clients/common/docs/` layout rows and added to both setup prompts' copy lists.
**Driver:** AC-5 (one shared place, both clients).
**Alternatives considered:** a rule file — rejected, it would load into every session.
**Evidence:** design.md § Decisions needed item 6, § D8; `src/payload/scripts/framework_installer/layout.json`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-011 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** Label names given to look a label up (`--labels`, `--label`, search `--label`) are identifiers, not free text, and get no file option; `label create --name` and `--description` do.
**Driver:** a `"` in a label name has no GitHub search spelling (report F12); a `--labels-file` would make the `list-issues --label` abbreviation ambiguous, which `clients/kiro/agents/issue-intake-agent.json` uses and a golden `CASES` row pins.
**Alternatives considered:** file options for the lookups too — rejected, it breaks a pinned abbreviation for a value no forge can spell.
**Evidence:** design.md § Decisions needed item 7, § Residuals
**Supersedes:** DL-003, for label lookups only
**Artifacts touched:** requirements.md, design.md

## DL-012 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The new reader strips a leading byte-order mark and one final CR LF or LF; the existing `--body-file` keeps every byte (UB-2).
**Driver:** a title, needle or reason written with a trailing line end must send what the inline value sends.
**Alternatives considered:** keep every byte — rejected, a file-given title would carry a newline.
**Evidence:** design.md § Decisions needed item 8, § D1
**Supersedes:** none
**Artifacts touched:** design.md

## DL-013 — 2026-12-29T03:05:00Z — issue-work-orchestrator — phase:DESIGN

**Decision:** The reader is a byte-identical `text_file.py` in each package, pinned by an identity test, plus the steward's own `read_reason_file`.
**Driver:** the `_search_contract.py` and `comment_marker.py` precedent of one text shipped in both packages.
**Alternatives considered:** one top-level `scripts/text_file.py` — rejected, it adds a layout row and a cross-package import.
**Evidence:** design.md § Decisions needed item 9, § D1
**Supersedes:** none
**Artifacts touched:** design.md

## DL-014 — 2026-12-29T03:22:58Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The injected search-file reader is a `typing.Protocol` `TextReader` with `__call__(self, text: str) -> str`, so every call names its parameter.
**Driver:** standards B1 (coding-standards.md rule 4, named parameters at all call sites); a `Callable[[str], str]` admits only a positional call.
**Alternatives considered:** keep `Callable[[str], str]` with a positional call — rejected, rule 4 has no exception that covers it.
**Evidence:** review/standards/iteration-01.md#B1; design.md § D6 `add_search_arguments`
**Supersedes:** none
**Artifacts touched:** design.md

## DL-015 — 2026-12-29T03:35:21Z — issue-work-orchestrator — phase:DESIGN_REVIEW

**Decision:** The phrase criteria state what the wrapper sends (one quoted term); how a forge matches it is the forge's, and the non-adjacent negative search runs against GitLab only.
**Driver:** best-practice A3 (iteration 02): GitHub issue search does not require a quoted term's words adjacent or in order.
**Alternatives considered:** a client-side adjacency filter on GitHub hits — rejected, it adds a mechanism after the scope freeze and re-reads every hit's text.
**Evidence:** `github_wrapper.py issue search --kind issue '"forge intact"'` and `'"intact forge"'` both return #187 (exit 0), whose title and body hold neither pair; review/best-practice/iteration-02.md#A3
**Supersedes:** none
**Artifacts touched:** requirements.md, design.md

## DL-016 — 2026-12-29T03:56:48Z — issue-work-orchestrator — phase:TASKS

**Decision:** The forge case T11 has no red capture of its own: its rows run only in CI's forge jobs, which see the batch once, after the implementation; its red is the wave-2 parser rows that refuse the same options today.
**Driver:** tasks.md T11 and the push-once rule (ci-owns-the-test-suite.md); the forge credentials exist only in CI.
**Alternatives considered:** an extra push of a test-only commit to capture the forge red — rejected, a push to see a result is the probe the rule forbids.
**Evidence:** issue #84's tasks ("No red capture") as precedent; tasks.md § Red for the right reason
**Supersedes:** none
**Artifacts touched:** tasks.md
