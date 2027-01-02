# Review — iteration 02 (delta, the last of tier S) — consolidated

Iteration 01, one combined pass with every lens (security mandatory: `exclude`'s input handling changes): 0 A, 2 B,
4 C, 2 D. Every finding applied as its proposed restatement (DL-006):

- **B1** — AC-1.1's UTF-8 `surrogateescape` decoding had no test: an example FILE holding `/caf\xe9` now expects
  exit 1, nothing written, the log naming it not valid Unicode text.
- **B2** — AC-1.2's usage-error rows were green on today's script: each now also asserts the error line names both
  `ENTRY` and `--entries-file`.
- C1 FILE as given (relative or absolute); C2 AC-3's message true on both channels; C3 Git for Windows' `bin/bash.exe`
  three directories above `git --exec-path`; C4 the E2E child's environment without the MSYS2 opt-out variables; D1
  cuts under the cap; D2 no hedge word.

Iteration 02 (delta): READY, 0 findings; every iteration-01 finding resolved in the text.

Verdict: APPROVED
