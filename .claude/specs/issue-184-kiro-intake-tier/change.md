# Change: the Kiro intake agent suggests a tier, as its Claude twin does

Tier: S. Kind: FEATURE (prompt text). E2E: not applicable — the change alters agent instructions, no runtime
behaviour; the twin tests below run in CI's `verify (tests)` job.

## User Prompts

> File an issue using the issue intake agent to port the tier section to the Kiro intake agent

Operator, 2026-12-27; issue #184 quotes it as its ask.

> /auto-work

Operator, 2026-12-27, starting this run.

## Ask

The Claude intake agent (`clients/claude/agents/issue-intake-agent.md`) suggests a tier S, M or L per
`proportionality.md` and reports it in a `Tier` row. The Kiro twin (`clients/kiro/agents/issue-intake-agent.json`,
member `prompt`) still classifies `SCOPE_QUICK_FIX` / `SCOPE_SPEC_REQUIRED` / `SCOPE_UNCLEAR`, drafts a
`## Suggested Scope` section and reports a `Scope` row. Port the tier handling, and only it, to the Kiro twin, citing
`.kiro/steering/proportionality.md` (installed by `prompts/setup-kiro.txt` 8.35). DL-001 to DL-004 record the
decisions.

## Acceptance criteria

- AC-1 The Kiro `prompt` SHALL carry exactly one `# Tier Suggestion` section, in place of
  `# Scope Indicator Classification`, stating S, M and L as the Claude twin's section does, citing
  `.kiro/steering/proportionality.md` and suggesting the smaller tier when uncertain; its Mission bullet, its evidence
  exception and its operating principle SHALL name the tier where they name the scope indicator today, and the
  `prompt` SHALL name no `SCOPE_*` value and no `Suggested Scope`.
- AC-2 The Kiro drafting template SHALL carry the line `Tier: S | M | L — <one line: why this size, judged from the
  ASK>` directly after its `Filing-rationale:` line and no `## Suggested Scope` section, and its validation checklist
  SHALL require the `Tier:` line in place of the Suggested Scope indicator.
- AC-3 The Kiro Completion Block specimen and its legend SHALL carry a `Tier` row where they carry `Scope` today, so
  both twins list the eight rows Outcome, Issue, Gate, Tier, Provenance, Evidence, Ledger, State in that order.
- AC-4 WHEN either intake twin names a `SCOPE_*` value or the scope indicator, lacks its one `# Tier Suggestion`
  section, or lists its Completion Block rows otherwise than AC-3 states, or the Kiro template lacks the AC-2 `Tier:`
  line, a test in `test/test_intake_tier_twins.py` SHALL fail.

## Unchanged behaviour

- UB-1 `clients/kiro/agents/issue-intake-agent.json` SHALL CONTINUE TO parse as JSON with every member other than
  `prompt` unchanged and its non-ASCII characters written unescaped, as today; the working tree keeps CRLF and the
  index LF (`git ls-files --eol` shows `i/lf w/crlf`), so `git diff --numstat` counts one changed line.
- UB-2 The Kiro filing gate G.1–G.4, the template's four provenance lines and its checklist bullet about them SHALL
  CONTINUE TO read as today; `test/test_framework_update_issue_texts.py` and `test/test_wrapper_verb_instructions.py`
  SHALL CONTINUE TO pass.
- UB-3 The Claude twin and `clients/claude/docs/issue-draft-template.md` SHALL CONTINUE TO read as today.

## Files

- `clients/kiro/agents/issue-intake-agent.json` — member `prompt` only (AC-1 to AC-3).
- `test/test_intake_tier_twins.py` — new (AC-4).

## Tests

`test/test_intake_tier_twins.py`, parametrized over both twins (the Claude markdown read as text, the Kiro `prompt`
parsed from the JSON):

- `test_one_tier_suggestion_section` (AC-1): the line `# Tier Suggestion` occurs exactly once; its section, to the
  next level-1 heading, names the twin's proportionality path (`proportionality.md` for Claude,
  `.kiro/steering/proportionality.md` for Kiro), `S —`, `M —`, `L —` and `SMALLER tier`.
- `test_no_scope_indicator` (AC-1): no match of `SCOPE_[A-Z]`, no `Suggested Scope` and no `scope indicator` (case
  ignored) in the text, and, case ignored, the word `tier` in each of its `# Mission Statement`, `# Evidence Requirements` and
  `# Operating Principles` sections (each to the next level-1 heading).
- `test_tier_line_follows_filing_rationale` (AC-2, Kiro only; the Claude template is `issue-draft-template.md`, which
  UB-3 leaves alone): in the Drafting Phase fence the line after `Filing-rationale:` opens with `Tier: S | M | L — `,
  and one checklist bullet names `Tier:`.
- `test_completion_block_rows` (AC-3): the specimen table's labels and the legend's labels each equal the eight
  labels of AC-3, in order. A legend label is the first word of a line indented exactly six spaces and followed by
  two or more spaces; a deeper-indented line continues the entry above it.
- `test_kiro_descriptor_keeps_its_encoding` (UB-1, Kiro only): the raw file decodes as UTF-8 and holds no `\u`
  escape.

Red: the Kiro parameters of the first four fail on their assertions before the `prompt` edit; the Claude parameters
and the encoding test pass. Green: all pass, together with the two UB-2 modules. The rest of UB-1 and UB-2 is read
from the decoded `prompt` diffed against `git show origin/main:clients/kiro/agents/issue-intake-agent.json`, quoted
in `evidence/REPORT.md`: only the passages T-2 names change. `git diff --numstat` counts the one `prompt` line
and `git ls-files --eol` shows `i/lf w/crlf`. UB-3 is read from `git diff --stat origin/main`, which names neither Claude file.

## Tasks

One wave. T-1 (TEST) writes `test/test_intake_tier_twins.py`; red is captured. T-2 (IMPL) edits the Kiro `prompt`
by decoding the JSON, replacing each named passage once and re-encoding only that member, so the other members' bytes
stay as they are; green is captured with the UB-2 modules.

- [ ] T-1 Twin tests (AC-4, covering AC-1 to AC-3) and the encoding test (UB-1)
- [ ] T-2 Kiro `prompt`: tier section, Mission bullet, evidence exception, template line, checklist, Completion Block,
  principle (AC-1 to AC-3, UB-1, UB-2)

## Residuals

- The rest of the 2026-09-30 intake revision the Kiro twin lacks (the Ask/Where body shape, the 4,000-byte body cap,
  bounded exploration, the `Direct fix` symbol wording) is not the ask (DL-002); #135, one source rendering every
  agent, removes the drift at its cause.
