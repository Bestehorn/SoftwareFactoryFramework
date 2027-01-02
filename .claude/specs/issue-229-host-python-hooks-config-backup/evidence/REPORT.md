# Evidence report — issue #229: the git hooks start with the host's Python, and a guarded write backs up .git/config

Tier M. PR 234. Head 1c7b01d.

## Captures

| Wave | Tasks | Red | Green |
|---|---|---|---|
| 1 — the guarded write | 1.1–1.3 | `red/wave-1.txt`: 33 failed, 1033 passed; e2e 53 passed | `green/wave-1.txt`: 1066 passed; e2e 53 passed |
| 2 — selecting and recording the command | 2.1–2.6 | `red/wave-2.txt`: 240 failed, 893 passed; e2e 1 failed, 52 passed | `green/wave-2.txt`: 1133 passed; e2e 53 passed |
| 3 — the hook header, the gate, the texts | 3.1–3.8 | `red/wave-3.txt`: 6 failed, 4844 passed; e2e 1 failed, 54 passed | `green/wave-3.txt`: 4850 passed; e2e 55 passed |

F.1 ran on the merged head. `green/final.txt` shows 4905 passed, and 62 passed in the installer end-to-end suite. Every
red failure is an `AssertionError`; none is an import or collection error.

## CI verdict

Run 53257777794 on 1c7b01d concluded `success` at attempt 2 (`regress/ci-53257777794-1c7b01d.txt`):
- verify (tests): 12,239 passed, coverage 96%.
- installer-e2e: 62 passed on Windows and 62 on Ubuntu. Both rows of `e2e_hook_command.py` passed on each leg (AC-5.1,
  AC-5.2).
- forge: 59 passed. forge-gitlab: 52 passed. e2e: 3 passed.
- No job reported a skip or an xfail.

Attempt 1 failed one e2e fixture, outside the change. GitHub answered HTTP 500 to `create_ephemeral`'s repository
creation. The failed jobs were re-run with no code change (DL-023), and the missing recovery went to issue intake.
The earlier head's run 53228252448 (`regress/ci-53228252448-085e99c.txt`) is the verdict the verifier read at cycle 1.

## Verification

`verify/verifier-report.md`: **VERIFIED** at cycle 2.
- **Cycle 1 (085e99c):** 14 mutants killed. REFUTED on coverage: R1 (`_copy_aside`'s failure branches), R2 (five
  helpers of the guarded write and the restore) and R3 (`read_record`'s other exits) ran in no test.
- **Cycle 2 (250cbab):** six rows (19 cases) were added. Their branches ran in CI run 53238750254, and 12 further mutants
  were killed.
- **O1 (recorded, not graded):** on Linux no lock-mode row observes the descriptor's close.
- **Diff review iteration 01:** two B findings. The unreadable-config damage had no oracle for git's error, and five
  call sites passed positional arguments. e528eff fixed both: `verify/review-B1-red.txt` shows 14 failed with git's error
  dropped, and `verify/review-fix-green.txt` shows 328 passed.
- **Diff review iteration 02:** the test-architect and standards lanes are READY, with 19 of 19 criteria covered
  (`review/review-latest.md`, DL-022).
- **Host load:** two local green attempts failed on it and are kept beside the complete run. One was a 120 s fixture
  push timeout and the other a pytest `MemoryError`; each failed test passed when re-run alone.

## Residuals

Each line of design § Residuals that is routed to the ledger has one findings-ledger row. The diff review's C findings
have rows too: a symlinked `.git/config`, the pyenv-win shim, the probe source's literal floor, the no-commit
end-to-end literals, and no-commit hook copies never refreshed. Two lines are named in the PR body for the promotion
run: the map's "once per clone" line, and this repository's own `.githooks/` and `scripts/setup_hooks.py`.
