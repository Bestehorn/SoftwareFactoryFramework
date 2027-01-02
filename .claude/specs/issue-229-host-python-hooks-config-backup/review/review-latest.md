# Review — implemented diff, iteration 01 — consolidated

Design APPROVED at iteration 03 (DL-011), tasks APPROVED (DL-015); verifier VERIFIED at cycle 2. The diff panel over
`origin/main...6e6b831` (`review/<lane>/diff-iteration-01.md`): spec-review READY (D1), security READY (C1),
best-practice READY (C1, one residual), devops READY (C1, C2), test-architect NOT-READY (1 B), standards NOT-READY
(1 B). Verdict: NOT-READY (2 B), DL-021.

## Root causes (B) and the accepted edits

- **V1 — the unreadable-config damage has no oracle for git's error** (test-architect B1, AC-4.2). Accepted: a
  `DAMAGE_ROWS` row whose damage appends a section header with no closing `]`, asserting the failure names the config
  and git's error of the listing after the write.
- **V2 — five new call sites pass a keyword-capable argument positionally** (standards B1, `coding-standards.md`
  rule 4). Accepted: `os.close(fd=...)`, `with_name(name=...)`, `glob(pattern=...)` at the named sites.

## C and D findings

- spec-review D1 (the `--help` description names the recorded command): applied with V1 and V2.
- security C1 and best-practice C1 (a symlinked `.git/config`), best-practice's pyenv-win residual, standards C1
  (`PROBE_SOURCE`'s literal floor) and C2 (the no-commit end-to-end module's literals), devops C1 (the map's "once per
  clone" line) and C2 (no-commit hook copies never refreshed): findings-ledger rows, outside the frozen scope.
