# Spec review — issue-184-kiro-intake-tier — iteration 02 (tier S, combined pass, delta of fa090b6)

## Iteration 01 findings

- B1: resolved, apart from the case rule in A1. `test_no_scope_indicator` now rejects `scope indicator` and requires
  `tier` in the three sections. In the decoded Kiro `prompt`, every match of `scope indicator`, `Suggested Scope` and
  `SCOPE_[A-Z]` sits in a passage T-2 names: the tier section, the Mission bullet, the evidence exception, the template,
  the checklist, the Completion Block and the principle. The Claude twin has none. So the stronger check asks for no
  edit outside T-2, and none that UB-3 forbids.
- B2: resolved. The raw Kiro file holds no `\u` sequence today and does hold unescaped non-ASCII characters. That means
  `test_kiro_descriptor_keeps_its_encoding` passes at red and fails if the file is re-encoded with `ensure_ascii=True`.
  The decoded-`prompt` diff covers G.1–G.3, the provenance lines and their checklist bullet. `origin/main` is the
  branch's merge base, and no trunk commit since then touches the three intake files.
- C1: resolved. In both twins, each legend label line is indented exactly six spaces and followed by two or more spaces
  (`Provenance` by exactly two). Every continuation line is indented deeper.
- D1: resolved. The new AC-4 wording names only conditions that AC-1 and AC-2 already state.

### A1 — The `tier` assertion is case-sensitive as written and fails on the unchanged Claude twin
Severity: A
Location: change.md § Tests, `test_no_scope_indicator` (AC-1)
Defect: The bullet marks only `scope indicator` as "(case ignored)" and gives `tier` as a backticked literal, the same
  way `SMALLER tier` in `test_one_tier_suggestion_section` is a case-exact literal. But the Claude twin's
  `# Evidence Requirements` section contains the word only as "the `Tier:` reason", with a capital T. A literal match of
  `tier` therefore fails the Claude parameter, both before and after T-2.
Material-because: The spec's Red ("the Claude parameters … pass") and Green ("all pass") can only hold if
  `clients/claude/agents/issue-intake-agent.md` is edited, and UB-3 freezes that file. So the change cannot be
  implemented as written. Iteration 01's B1 edit said "case-insensitively"; fa090b6 dropped that word.
Proposed-edit: replace "and the word `tier` in each of its" with "and, case ignored, the word `tier` in each of its".

### C1 — The decoded-prompt diff is captured to a file outside the evidence set
Severity: C
Location: change.md § Tests, the closing "Red: … Green: …" paragraph (UB-1, UB-2)
Defect: `proportionality.md` § "Evidence is test output" limits `evidence/` to captured test runs, the CI verdict and the
  verifier report, "nothing else". `spec-conductor.md` lays the directory out as `evidence/{red,green,regress,verify}/`
  plus `evidence/REPORT.md`. `evidence/prompt-diff.txt` fits none of these.
Proposed-edit: replace "captured as `evidence/prompt-diff.txt`" with "quoted in `evidence/REPORT.md`".

## Coverage (test-architect lens, after fa090b6)

| Criterion | Named test or read-out | Fails on today's Kiro text |
|---|---|---|
| AC-1 one `# Tier Suggestion` section with S/M/L, the path, SMALLER tier | `test_one_tier_suggestion_section` | yes |
| AC-1 no `SCOPE_*`, no `Suggested Scope`, no `scope indicator` | `test_no_scope_indicator` | yes |
| AC-1 Mission bullet, exception and principle name the tier | `test_no_scope_indicator` | yes; the Claude parameter is red as written (A1) |
| AC-2 `Tier:` line after `Filing-rationale:`, checklist bullet | `test_tier_line_follows_filing_rationale` | yes |
| AC-3 eight rows in order, specimen and legend | `test_completion_block_rows` | yes |
| AC-4 | the module itself | — |
| UB-1 non-ASCII unescaped | `test_kiro_descriptor_keeps_its_encoding` | no (regression guard) |
| UB-1 other members, CRLF/LF | `git diff --numstat`, `git ls-files --eol` | read-out |
| UB-2 G.4 and the `Origin:` line | the two UB-2 modules | no (regression guard) |
| UB-2 G.1–G.3, other provenance lines, checklist bullet | decoded-`prompt` diff against `origin/main` | read-out |
| UB-3 | `git diff --stat origin/main` | read-out |

No criterion quantifies over an input domain, so no property-based test is needed.

NOT-CLEAN (1 A, 0 B) — NOT-READY, A+B = 1
