# Evidence report — issue #184

Port the Claude intake agent's tier suggestion to the Kiro twin. Tier S (`change.md`, DL-001), the tier handling
only (DL-002).

## What changed

`clients/kiro/agents/issue-intake-agent.json`, member `prompt` only. Its tier handling now matches the Claude twin:

- `# Scope Indicator Classification` and its three `SCOPE_*` values are replaced by `# Tier Suggestion`. The section
  has the Claude twin's S, M and L bullets and its "suggest the SMALLER tier" paragraph, and it cites
  `.kiro/steering/proportionality.md`.
- The Mission bullet names "a suggested tier". The evidence exception names "the `Tier:` reason". The principle
  `CONSERVATIVE SCOPE LABELING` becomes `THE SMALLER TIER WHEN UNCERTAIN`.
- The drafting template gains `Tier: S | M | L — <one line: why this size, judged from the ASK>` directly after
  `Filing-rationale:` and loses `## Suggested Scope`. Its checklist bullet about the indicator now requires the
  `Tier:` line.
- The Completion Block specimen and legend carry a `Tier` row where they carried `Scope`.

`test/test_intake_tier_twins.py` (new) runs over both twins and fails if either one names a `SCOPE_*` value or the
scope indicator, lacks its `# Tier Suggestion` section, or lists its Completion Block rows out of the order
Outcome, Issue, Gate, Tier, Provenance, Evidence, Ledger, State. For the Kiro template it also checks the `Tier:`
line, and for the Kiro descriptor that it holds no `\u` escape.

The edit decoded the descriptor, replaced each of the nine passages exactly once, and re-encoded only `prompt`
(DL-004). Every other byte of the file is unchanged.

## Captures

| Step | Red | Green |
|---|---|---|
| Wave 1 (T-1, T-2) | `red-t1.txt`: 4 failed, all AssertionError on the Kiro parameters; 4 passed (the Claude parameters and the encoding test) | `green-t2.txt`: 237 passed (`test_intake_tier_twins.py`, `test_framework_update_issue_texts.py`, `test_wrapper_verb_instructions.py`) |

`checks.txt`: `run_checks.py --group lint --group types --group security`, 5 of 5 passed.

## Unchanged behaviour, read from the diff

- UB-1: `git diff --numstat` reports `1 1 clients/kiro/agents/issue-intake-agent.json`. `git ls-files --eol` reports
  `i/lf w/crlf`. The descriptor parses, with the same members in the same order, and every member other than `prompt`
  is equal to the one on `origin/main`.
- UB-2 and UB-1's "only `prompt`": the decoded `prompt` diffed against
  `git show origin/main:clients/kiro/agents/issue-intake-agent.json` has nine hunks. The diff is quoted in full in
  `verify/ub-readout.txt`. They are the Mission bullet, the
  evidence exception, the tier section, the template line, the removed `## Suggested Scope` block, the checklist
  bullet, the specimen row, the legend line and the principle. Nothing in G.1–G.4, the provenance lines or their
  checklist bullet changes.
- UB-3: `git diff origin/main --stat` names no Claude file.

## Review and verification

- Combined review iteration 01: NOT-READY, with two B findings. B1: part of AC-1 had no test that could fail. B2: the
  UB-1 and UB-2 read-outs could miss a regression. Both were applied, along with C1 and D1 (DL-005).
- Combined review iteration 02: NOT-READY, with one A finding: the `tier` match was case-sensitive and would fail the
  unchanged Claude twin. The fix was one phrase, and C1 was applied too. Approved as reviewed at the tier-S cap of two
  iterations (DL-006).
- Verify iteration 01 (`verify/verify-01.md`): VERIFIED. It ran 37 mutants and 2 controls, each in a scratch copy:
  the 37 mutants were killed and the 2 controls stayed green. The mutants:
  - each passage reverted or reworded;
  - a phrase split across a line break;
  - Completion Block rows reordered;
  - a dash re-escaped, and the whole file dumped with `ensure_ascii`.
  There are no A, B or C findings. V-1 (D): the captures store the em dash as a Windows-1252 byte. V-2 (D): this
  report now cites the quoted diff.

## CI

PR 199's run 52422170813 on head e2b1a61 passed all 9 jobs (`ci-verdict.txt`). That is 8098 tests plus the
1273-test hook suite, 52 forge and 49 forge-gitlab tests. The base's run 52382661274 counted 8090, so the difference
is the new module's 8 items.

## Residuals

The rest of the 2026-09-30 intake revision that the Kiro twin lacks stays out (DL-002): the Ask/Where body shape, the
4,000-byte body cap, bounded exploration, and the `Direct fix` symbol wording. #135 removes that drift at its cause.
