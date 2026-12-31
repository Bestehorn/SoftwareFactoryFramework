# Test architect — tasks review, iteration 01 (issue 209, design 8ccfe28)

All of these checks pass:
- Every AC-1.1 to AC-5.3 and UB-1 to UB-12 is in at least one TEST task's `Validates:`.
- Each wave lists its TEST tasks before its IMPL tasks.
- Every file in a wave belongs to exactly one task.
- Every dependency points at an earlier wave: 2.1, 2.2 and 3.5 use 1.1's stubs; 2.3 copies 1.4's `setup_hooks.py`;
  2.8 uses 1.5's `names`.
- F.1 names `test/e2e_installer/e2e_git_hooks.py`, the job `installer-e2e` and both `ubuntu-latest` and
  `windows-latest`.

The reds land on assertions:
- 1.3 fails on the unknown `names` keyword at call time, which is a `FAILED` row, not a collection error.
- 2.1 fails on the byte-identity of the bash templates.
- 2.4 fails on the dispatcher order.
- 2.6 fails on the listing.
- 3.2 and 3.3 fail on the old rows.
- 3.5 fails on AC-5.2, because clone B gets no `scripts/setup_hooks.py` until 3.6's row.

2.5 (UB-9) is a regression guard that is green before and after.

### C1 — Two TEST tasks import a module that their wave creates
Severity: C
1.2 tests `setup_hooks.py` (1.4) and 2.3 tests `gate_git_hooks.py` (2.8). The `src/hooks/tests/` pattern imports the gate
at module top (`test_scoped_temp.py`: `import gate_scoped_temp`). For 2.3 that is a collection error, and
`.claude/hooks/red_for_right_reason.py` refuses a capture that holds "errors during collection" together with
`ModuleNotFoundError`. That is the whole wave-2 capture. `spec-implementer.md`'s remedy, a stub signature, lies outside
2.3's `Files:`. Add to 1.2 and to 2.3: "It loads the module under test by path after asserting that the file exists
(`src/payload/test/test_install_mode.py` `load_by_path`), so that its red is an assertion."

### C2 — Task text drops preconditions that carry the design's oracles
Severity: C
An implementer reads the design's obligations, so nothing is lost. Each of these preconditions is still what lets its
row fail, so restate them in the task:
- 1.2: "`GIT_CEILING_DIRECTORIES` at `tmp_path.parent`" (UB-11).
- 2.6: "…local value unset, and the listing holds no `local` entry" (AC-4.3).
- 3.5: "`foreign.gitconfig` names the absolute path, in forward slashes, of `foreign-hooks/`, outside both clones"
  (AC-5.1).

### C3 — Two tasks claim IDs that their text asserts nothing about
Severity: C
1.1 is a helper module, not collected and without an assertion, yet it claims UB-1, UB-2, UB-4 and UB-5. Those IDs are
carried by 2.1 and 2.2. 3.4 relaxes `resolves` and stays green before and after 3.6, yet it claims AC-4.1, which 3.1
carries. Coverage is unaffected. Restate the two lines as "1.1 … — Validates: UB-1, UB-2, UB-4, UB-5 (helper of 2.1,
2.2, 3.5; no assertion of its own)" and "3.4 … — Validates: AC-4.1 (keeps `test_layout.py` green after 3.6; no red of
its own)".

## Coverage

| ID | TEST task(s) | Status |
|---|---|---|
| AC-1.1 | 2.6, 3.5 | COVERED |
| AC-1.2 | 2.6 | COVERED |
| AC-1.3 | 1.2 (property) | COVERED |
| AC-1.4 | 1.2 | COVERED |
| AC-1.5 | 3.1 | COVERED |
| AC-1.6 | 3.1 | COVERED |
| AC-2.1 | 1.2, 2.3, 2.4, 3.5 | COVERED |
| AC-2.2 | 1.2, 2.3 | COVERED |
| AC-2.3 | 1.2, 2.3 | COVERED |
| AC-3.1 | 2.1, 2.3, 3.1 | COVERED |
| AC-3.2 | 1.2, 3.1, 3.2 | COVERED |
| AC-3.3 | 3.1, 3.2 | COVERED |
| AC-3.4 | 1.3, 2.3 | COVERED |
| AC-3.5 | 1.3, 2.3 | COVERED |
| AC-3.6 | 2.3 | COVERED |
| AC-4.1 | 3.1, 3.4; F.1 (CI verdict) | COVERED |
| AC-4.2 | 3.1 | COVERED |
| AC-4.3 | 2.6 | COVERED |
| AC-5.1 | 3.5; F.1 | COVERED |
| AC-5.2 | 3.5; F.1 | COVERED |
| AC-5.3 | 3.5; F.1 | COVERED |
| UB-1 | 1.1, 2.1 | COVERED |
| UB-2 | 1.1, 2.1 | COVERED |
| UB-3 | 2.2 | COVERED |
| UB-4 | 1.1, 2.1 | COVERED |
| UB-5 | 1.1, 2.2 (property) | COVERED |
| UB-6 | 1.2, 2.1 | COVERED |
| UB-7 | 1.2, 3.1, 3.2 | COVERED |
| UB-8 | 1.2, 2.3 | COVERED |
| UB-9 | 2.5 | COVERED |
| UB-10 | 1.2, 2.3, 3.3 | COVERED |
| UB-11 | 1.2, 2.3 | COVERED |
| UB-12 | 2.6 | COVERED |

Verdict: TEST-READY (0 A, 0 B, 3 C, 0 D; 33 COVERED, 0 GAP)
