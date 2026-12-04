# Spec review — issue 77 — spec-review-agent — iteration 02 (tier S, combined lenses, delta)

## Iteration-01 findings at the current revision

| Finding | Status | Evidence |
|---|---|---|
| B1 | resolved | AC-5 names `### 8A.5`; § Tests and `ABSENT_ROWS` carry ``NO user-defined `/name` slash commands``, `` `@auto-work`, not `/auto-work` ``, `do NOT accept arguments` (8A.5) and ``(NOT `/name` `` (appendix); HEAD `prompts/setup-kiro.txt` holds each inside that section; all four rows are red in `evidence/red/wave-1.txt` |
| B2 | resolved | AC-1 reads `fetch origin tag <tag> --no-auto-gc`; the `fetch origin tag` row still matches that form |
| C1 | applied | ``no `origin` `` row present, red |
| C2 | applied | AC-3 "(in an update, the release step 1 pinned)"; no contradiction with `prompts/update.txt` step 1 "never chased mid-run" |
| C3 | applied | `rev-parse "<tag>^{commit}"` in AC-1 and in the row |
| C4 | applied | `## Residuals` third line; the PostCompact half is restated in AC-5 ("a hook its `EVENTS` does not register, the re-inject staying at every `agentSpawn`"), which matches HEAD `src/hooks/kiro_hooks.py` `EVENTS` (`agentSpawn`, `preToolUse`, `postToolUse`, `stop`) and adds no mechanism |
| D1 | applied | kiro.dev/docs/hooks/types (fetched 2026-12-04): "In Kiro CLI 3.1.0 or later, the `PostCompact` trigger fires after a CLI V3 session compacts its conversation" |

Delta check of the site list: a search of the seven files at HEAD for `user-defined`, `no arguments`,
`not accept arguments`, `compaction hook` and `/name` returns hits only inside the seven AC-5 sites, plus the
`prompts/setup-kiro.txt` PART 1 mapping row (`@name`, no false claim), which `## Residuals` names. The section starts
`### 8A.5 `, `### Reusable prompts (PART 8A.5)` and `### 8A.2 ` each occur once (their red rows fail on the phrase
assertion, past the once-only start assertion), and every one of the 44 rows is red before the prose change (`44 failed`).

### D1 — AC-5 cites DL-002 for the source DL-005 carries
Severity: D
Location: change.md § AC-5
Defect: "(kiro.dev/docs/hooks/types, DL-002)" pairs the new URL with DL-002, whose Evidence still cites
kiro.dev/docs/cli/hooks; DL-005 is the entry that cites kiro.dev/docs/hooks/types and supersedes DL-002's citation.
Proposed-edit: replace "(kiro.dev/docs/hooks/types, DL-002)" with "(kiro.dev/docs/hooks/types, DL-005)".

## Coverage (test-architect lens)

| Criterion | Test | Red before the prose change | Passes on still-wrong prose? |
|---|---|---|---|
| AC-1 | `test_a_site_drops_the_stale_phrase` (step 1, `## Deliverable`), `test_a_site_names_the_release` (six step-1 rows) | yes, all nine | no |
| AC-2 | step 7 absent row; steps 2, 7 `<release tag>`; step 2 `first field` | yes, all four | no |
| AC-3 | both `## GLOBAL EXECUTION RULES`; both final parts up to `### Verification checklist` | yes, all six | no |
| AC-4 | seven `README.md` `## For agents` rows | yes (the section does not exist) | no |
| AC-5 | fifteen absent rows over the seven sites; `.kiro/skills/`, `kiro.dev/docs/skills`, `PostCompact` present rows | yes, all eighteen | no |
| UB-1, UB-2 | `test/test_toolchain_integrity.py`, `test/test_toolchain_manifest.py`, unedited | green at HEAD; `pinned_commit` reads `split()[0]` | n/a |

CLEAN
