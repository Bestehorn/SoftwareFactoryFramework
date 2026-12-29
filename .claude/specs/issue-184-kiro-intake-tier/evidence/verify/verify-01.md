# Verification 01 — issue-184-kiro-intake-tier (tier S, one wave)

Subject: branch `issue-184-kiro-intake-tier`, HEAD `e2b1a612eb08a7a8f06a9473f90678ce015700ee`, PR 199, base
`origin/main` `4617e9e` (the merge base). Verified from regenerated captures; prior `evidence/` was not trusted.

Captures (this directory):
- `full-suite.txt`: the CI run, its jobs, the `verify (tests)` summary, and the base SHA's summary.
- `mutant-wave-1.txt`: 39 scratch roots (37 mutants, 2 controls), the judge, and the worktree green re-check.
- `ub-readout.txt`: `git ls-files --eol`, `--numstat`, `--stat`, the decoded-descriptor comparison with the
  quoted nine-hunk prompt diff, and the tier section compared with the Claude twin's.

Method: each mutant root holds a renamed copy of the HEAD test module (`ROOT` is its parent) plus both twins, one
of them mutated. Kiro mutants re-encode only `prompt` with `ensure_ascii=False`, which reproduces HEAD's raw line
byte for byte. All roots ran in one `scripts/run_tests.py --junit` call. The judge compared the failing tests in
the JUnit file with each mutant's expected kills.

## Claims

| # | Claim | Method | Verdict | Capture |
|---|---|---|---|---|
| 1 | CI is green on the head SHA | `get-run 52422170813`: completed/success, head_sha = worktree HEAD; `get-jobs`: 9/9 success; `verify (tests)` `8098 passed`, base run 52382661274 `8090 passed` (+8 = the new module's 8 items) | FAILED-TO-REFUTE | full-suite.txt |
| 2 | AC-1 one `# Tier Suggestion` section: Kiro path, S/M/L, SMALLER tier | K01 revert section, K18 duplicate heading, K19 lowercase heading, K20 drop L, K21 Claude path, K22 drop SMALLER, C04, C05, C07: all killed; the section equals the Claude twin's with whitespace folded and the path mapped | FAILED-TO-REFUTE | mutant-wave-1.txt, ub-readout.txt |
| 3 | AC-1 no `SCOPE_*`, `Suggested Scope`, `scope indicator` | K23 phrase split by a line break, K24 `SCOPE_QUICK_FIX` in G.1, K25 `Suggested\nScope`, K26 uppercase `SCOPE INDICATOR`, C01, C06: killed | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 4 | AC-1 Mission bullet, evidence exception, principle name the tier | K02/K04/K06 revert each passage, K03/K05/K07 neutral rewording, K27 `frontier`: killed; K28 (lowercase `tier` only) control green | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 5 | AC-2 `Tier:` line directly after `Filing-rationale:`, no `## Suggested Scope`, checklist bullet | K08 drop line, K09 restore block, K10 blank line between, K11 `S/M/L`, K12 drop `Tier:` bullet, K13 revert bullet: killed | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 6 | AC-3 eight rows in order, specimen and legend | K14 swap Gate/Tier rows, K15 `Scope` row, K16 swap legend Outcome/Tier, K17 `Scope` label, C02, C03: killed | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 7 | AC-4 the module fails when either twin breaks AC-1..AC-3 | K00 whole wave reverted fails exactly the 4 Kiro tests; 7 Claude mutants killed; CTRL green | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 8 | UB-1 other members unchanged, unescaped non-ASCII, `i/lf w/crlf` | 12 non-`prompt` members equal, same order; only raw line 3 (`"prompt"`) differs; working tree CRLF 51 / bare LF 0, index LF; 0 `\u` bytes, 85 unescaped non-ASCII; `--numstat` `1 1`; K29 one re-escaped dash and K30 `ensure_ascii` dump: killed | FAILED-TO-REFUTE | ub-readout.txt, mutant-wave-1.txt |
| 9 | UB-2 only the nine passages change; G.1–G.4, provenance lines and bullet as before | decoded diff: 9 hunks (Mission, exception, tier section, template line, removed block, checklist bullet, specimen row, legend line, principle); `# The Filing Gate` section identical; the 4 provenance lines and their bullet identical; UB-2 modules green, 237 passed | FAILED-TO-REFUTE | ub-readout.txt, mutant-wave-1.txt |
| 10 | UB-3 no Claude file changed | `git diff origin/main --stat` names no `clients/claude` path | FAILED-TO-REFUTE | ub-readout.txt |
| 11 | Red was for the right reason | `red-t1.txt`: 4 failed, all `AssertionError` on the Kiro parameters; the Claude parameters and the encoding test passed. The test module is unchanged from c07109e to HEAD, and `clients/` at c07109e equals origin/main. K00 reproduces the same 4 AssertionErrors | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 12 | No vacuous test | no skip/xfail/deselect/commented test in the module; `testpaths` includes `test/`; every test asserts; the CI log has no SKIPPED/XFAIL/XPASS line | FAILED-TO-REFUTE | full-suite.txt |
| 13 | Every changed line is exercised | each of the nine passages has at least one killing mutant (claims 2–6); each assertion branch of the module fails under at least one mutant | FAILED-TO-REFUTE | mutant-wave-1.txt |
| 14 | The Kiro text reads correctly to a Kiro agent | the prompt cites only `.kiro/` paths. `.kiro/steering/proportionality.md` is installed by `prompts/setup-kiro.txt` §8.35, and its S/M/L rows match the section. No scope-indicator vocabulary is left. The citation style matches the existing `.kiro/steering/issue-filing-discipline.md` and `issue-tracking.md` citations (`resources` is empty for all three). The other remaining `SCOPE_*` users are the product-management agents, which the ask does not cover | FAILED-TO-REFUTE | ub-readout.txt |

Judge result: `mutant roots judged: 39; problems: 0`. The worktree re-check gave `237 passed`.

## Findings

### V-1 — Captures are Windows-1252, not UTF-8
Severity: D
`evidence/red-t1.txt` (and this run's captures) hold the em dash of the assertion messages as byte 0x97, so a UTF-8
reader shows U+FFFD. The pass/fail counts and the test ids read correctly, so the evidence value is unaffected.

### V-2 — The draft REPORT.md does not quote the decoded-prompt diff
Severity: D
`change.md` § Tests says the decoded `prompt` diff is "quoted in `evidence/REPORT.md`". The untracked draft names
the nine hunks but quotes none of them, and it still carries `VERIFY_PLACEHOLDER` and `CI_PLACEHOLDER`. The quoted
diff is in `ub-readout.txt`, and REPORT.md can cite it there.

No A, B or C finding.

## Tree

No worktree file was mutated: every mutant ran in scratch copies under the main checkout's `tmp/verify-184/`,
which was removed afterwards. HEAD is still `e2b1a61` and `git diff --stat HEAD` is empty. The untracked files
are the pre-existing `evidence/REPORT.md`, this `evidence/verify/` directory, and `evidence/ci-verdict.txt`, which
appeared during the run from another writer; the verifier wrote nothing outside `evidence/verify/`. Nothing was
committed.

VERIFIED
