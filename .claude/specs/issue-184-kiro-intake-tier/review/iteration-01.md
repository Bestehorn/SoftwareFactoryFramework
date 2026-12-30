# Spec review — issue-184-kiro-intake-tier — iteration 01 (tier S, combined pass)

### B1 — AC-1's Mission, exception and principle clauses have no assertion that can fail
Severity: B
Location: change.md § Tests, `test_no_scope_indicator` (AC-1)
Defect: The decoded Kiro `prompt` matches `\btier\b` nowhere today, and its Mission bullet "A suggested scope indicator (quick-fix vs. spec-required)" matches neither `SCOPE_[A-Z]` nor `Suggested Scope`. So a T-2 that leaves that bullet as it is, or that deletes the evidence exception's "Suggested Scope" clause and the `CONSERVATIVE SCOPE LABELING` principle instead of naming the tier, passes all four named tests.
Material-because: AC-1 ("its Mission bullet, its evidence exception and its operating principle SHALL name the tier") is not tested.
Proposed-edit: replace the `test_no_scope_indicator` bullet with "- `test_no_scope_indicator` (AC-1): no match of `SCOPE_[A-Z]`, of `Suggested Scope` or, case-insensitively, of `scope indicator` in the text; and each of the `# Mission Statement`, `# Evidence Requirements` and `# Operating Principles` sections, up to the next level-1 heading, matches `\btier\b` case-insensitively." (The Claude twin's three sections carry "the suggested TIER", "the `Tier:` reason" and "THE SMALLER TIER WHEN UNCERTAIN", and it has no "scope indicator", so its parameters stay green.)

### B2 — The named checks cannot see a UB-1 or UB-2 regression inside the one-line `prompt`
Severity: B
Location: change.md § Tests, the closing "Red: … Green: … UB-1 is read from …" paragraph (UB-1, UB-2)
Defect: `prompt` is one physical line of the JSON file, and the raw file holds no `\u` escape today. The checks named are `git diff --numstat` (it reports one changed line whatever T-2 alters inside `prompt`), `json.loads` (it decodes equal text whether or not non-ASCII is escaped) and the two UB-2 modules, which pin only G.4's phrases (`test_wrapper_verb_instructions.py` `G4_INTAKE_KIRO`) and the `Origin:` line (`test_framework_update_issue_texts.py` `DRAFT_TEMPLATES`). So a changed G.1–G.3, a changed `Subject:`/`Spawned-from:`/`Filing-rationale:` line, a changed provenance checklist bullet, or a re-encode with `json.dumps`'s default `ensure_ascii=True` passes every check.
Material-because: UB-1 ("its non-ASCII characters written unescaped") and UB-2 ("SHALL CONTINUE TO read as today") are not protected. Failure class: regression.
Proposed-edit: replace the sentence "UB-1 is read from `git diff --numstat` and `git ls-files --eol` on the diff and from the `json.loads` every test above performs." with "UB-1 is read from `git diff --numstat` and `git ls-files --eol` on the diff and from the raw file holding no `\u` escape; UB-2 is read from a diff of the decoded `prompt` before and after T-2 (`json.loads` of `git show HEAD:clients/kiro/agents/issue-intake-agent.json` against the edited file), in which the only changed hunks are the passages T-2 names; UB-3 is read from `git diff --stat`, which names only the files of § Files."

### C1 — "the legend's labels" does not say how to handle the wrapped Gate entry
Severity: C
Location: change.md § Tests, `test_completion_block_rows` (AC-3)
Defect: In both twins the legend's `Gate` entry runs over four continuation lines. Those lines are indented deeper than the label lines, but the test text gives no rule for telling a label line from a continuation line.
Proposed-edit: after "the legend's labels" insert "(the first word of each legend line indented as the `Outcome` line)".

### D1 — AC-4's list of failure conditions leaves out the AC-2 condition its own test checks
Severity: D
Location: change.md § Acceptance criteria, AC-4
Defect: `test_tier_line_follows_filing_rationale` fails when the Kiro `Tier:` line is missing (AC-2), and T-1 says it covers "AC-1 to AC-3", but AC-4 names only the AC-1 and AC-3 conditions.
Proposed-edit: in AC-4, replace "names a `SCOPE_*` value, lacks its one `# Tier Suggestion` section, or lists its Completion Block rows otherwise than AC-3 states" with "departs from AC-1, from AC-2 (Kiro only) or from AC-3".

## Coverage (test-architect lens)

| Criterion | Named test | Fails on today's Kiro text |
|---|---|---|
| AC-1 one `# Tier Suggestion` section with S/M/L, the path, SMALLER tier | `test_one_tier_suggestion_section` | yes |
| AC-1 no `SCOPE_*`, no `Suggested Scope` | `test_no_scope_indicator` | yes |
| AC-1 Mission bullet, exception and principle name the tier | none (B1) | — |
| AC-2 `Tier:` line after `Filing-rationale:`, checklist bullet | `test_tier_line_follows_filing_rationale` | yes |
| AC-2 no `## Suggested Scope` | `test_no_scope_indicator` | yes |
| AC-3 eight rows in order, specimen and legend | `test_completion_block_rows` | yes |
| AC-4 | the module itself | — |
| UB-1 parse, CRLF/LF, other members | `json.loads`, `ls-files --eol`, `--numstat` | yes |
| UB-1 non-ASCII unescaped | none (B2) | — |
| UB-2 G.4 and the `Origin:` line | the two UB-2 modules | yes |
| UB-2 G.1–G.3, other provenance lines, checklist bullet | none (B2) | — |
| UB-3 | § Files; not stated in § Tests (B2 edit) | yes |

No criterion quantifies over an input domain, so no property-based test is needed.

## Verified with no finding
- The Kiro text that the spec says exists today does exist: `# Scope Indicator Classification`, the three `SCOPE_*` values, the Mission bullet, the "Suggested Scope" exception, `## Suggested Scope`, the checklist bullet, the `| Scope |` row and its legend entry, and `CONSERVATIVE SCOPE LABELING`. The Claude twin has eight rows, in AC-3's order. `prompts/setup-kiro.txt` § 8.35 installs `.kiro/steering/proportionality.md`. The file reads `i/lf w/crlf`.
- No consumer reads the Kiro Scope indicator. The only other `SCOPE_*` users are the product-management agents, which the ask does not cover. `gate_filing.py` does not parse `Tier:`. `test_layout.py` and `test_kiro_hook_commands.py` read members that UB-1 keeps.
- `E2E: not applicable` fits `always-test-e2e.md`, and its wording matches the precedent for prompt text (`issue-8-conditional-rule-refs`). CI job `verify`, matrix `tests`, runs `test/`.
- `change.md` is under the tier-S cap, carries no line numbers and no measurements, adds nothing beyond the ask, and contains no hedge words.

NOT-CLEAN (0 A, 2 B) — NOT-READY, A+B = 2
