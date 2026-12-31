# Security review — design iteration 04 (delta) — issue #180

Scope: the change from `8ffcafa` to `64da944` in `requirements.md` and `design.md`. The text that changed is the
Overview bullet, D2's hidden-install paragraph, D4's `follow_imports` sentence, the D5 `detect-secrets` row, the
Security considerations bullet, the Glossary entry "Target's source", Requirement 3's story, the Residuals "Hidden
paths" line, and the test-plan rows.

## Iteration-03 findings

- B1 — RESOLVED. The no-commit secret-scan list is now the tracked files that are not named `.secrets.baseline` and
  that are no framework file. The definition is the same in the D5 row, D2's final sentence, the Overview bullet ("leaves
  out only the framework files") and the Glossary. The Glossary defines a framework file as a Python file that is a
  hidden path or lies below one, so a tracked hidden `.env` stays in the list.
  - Probe. I used the venv's detect-secrets 1.5.0 on a temporary repository under `tmp/`, which I removed afterwards.
    The index tracks:
    - `.env`, holding a `DB_PASSWORD=` line;
    - `app.py`;
    - `cfgdir/local.py`, holding a `password = '…'` line;
    - a `.secrets.baseline` with no results.
  - The exclude file holds `/.env` and `/cfgdir`. `git status --porcelain` shows only the four staged files.
  - The committed install's list is `git ls-files` (`run_checks.py` `tracked_files` and `detect_secrets_argv`). The hook
    exits 1 and reports `.env:1` and `cfgdir\local.py:1`.
  - The iteration-04 no-commit list is `.env app.py`, with the baseline copy under `reports/`. The hook exits 1 and
    reports "Secret Type: Secret Keyword, Location: .env:1". This is the same verdict the committed install gives for the
    file iteration 03 dropped.
  - The test plan pins this. `test_target_halves_exclude_every_hidden_path_under_their_paths` asserts three things over
    the stubbed tracked files: a hidden `.py` file is not in the detect-secrets list, a `.py` file below a hidden
    directory is not in it, and a hidden `.env` is in it.

## Changed text checked — no new demonstrable risk

- **Tracked framework file left out of the secret scan.** In the probe, the same list without `.env` is `app.py`, and
  the hook exits 0, although the tracked `cfgdir/local.py` holds a keyword secret.
  - This is the case iteration 03's proposed edit kept on purpose. AC-2.3 (frozen) requires it: no check that judges
    the target's source may run on a framework file. Residuals record it in "no secret scan reads a tracked framework
    file".
  - It arises only where the operator's own anchored entry names a tracked `.py` file. In the hidden install that setup
    writes, every framework file is untracked: Rule 8 writes the entries before the paths exist (#177 AC-2.2). So
    `git ls-files` lists none of them in either mode.
  - Not an A/B, because it is a recorded residual of a frozen acceptance criterion, and this delta did not introduce
    it. Iteration 03 left out more.
- **Security considerations bullet.** The carve-out says the secret-scan list may hold a tracked hidden file as a
  positional argument. That is accurate, and it is not new: `detect_secrets_argv` today passes
  `(PY, *DETECT_SECRETS_ARGS, *tracked_files())` with no `--`. So a tracked file whose name starts with `-` reaches the
  hook's argv in the committed install already. The rest of the bullet still holds for the other checks: a hidden path
  reaches them only as an `--opt=value` token, inside bandit's `-x` value, or as a framework file whose path starts with
  a name of `P` (D2 `H(P)` and `F(P)`).
- **D2 paragraph.** "A tracked Python file at or below it is a framework file and is judged as one" matches `F(P)`
  (`.py` files at or below a path of `H(P)`).
  - Where the boundary is not exact, the error falls on the safe side. A tracked hidden file with another suffix
    (`.pyi`, `.PY`) is not a framework file, so it is scanned, as in the committed install.
  - "Below" is read by path component, the way `H(P)` matches a "first `/`-separated part". No text lets a sibling
    such as `src/fwx/` count as below `src/fw`.
- **D4 `follow_imports`.** The added condition only narrows when mypy reports errors from a hidden module. No input,
  credential or command crosses a trust boundary.
- **Test-plan rows (C1, C2).** Reading `streams.err + caplog.text` and `SystemExit.code`, and naming the quoted
  `"bandit[toml]"`, change assertions and texts only. Nothing is executed by a shell, and no secret or input-derived
  path is logged.
- **Requirements text.** Requirement 3's story and the reworded Residuals line add no mechanism and no trust boundary.

## Findings

None at A or B. No C or D.

CLEAN

Verdict: READY (A+B = 0)
