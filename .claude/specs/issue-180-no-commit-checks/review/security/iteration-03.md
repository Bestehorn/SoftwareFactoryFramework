# Security review — design iteration 03 (delta) — issue #180

## Iteration-02 findings

- B2 — RESOLVED. D5 and the Error-handling row now map exit 3 to 0 for each detect-secrets command before
  `run_check` keeps `code = code or command_code`, and the committed install keeps exit 3 a failure. The test plan
  covers it: over `long_file_list()` (which exists in `src/payload/test/test_run_checks.py`), batches answering 3 then
  1 give FAIL with exit 1, and the committed install's 3 gives FAIL. Across batches the copy loses nothing:
  `should_update_baseline` trims only the files of the batch it was given, and each file is in exactly one batch.
- B3 — RESOLVED. D3 and the D5 bandit row take the `.bandit` `exclude` only where it is not empty, and the test has the
  `exclude =` case. When both the exclude and H(BANDIT_PATHS) are empty, an empty `-x` value adds nothing either:
  `bandit/core/manager.py` `discover_files` splits the value only `if excluded_paths:` (venv bandit).

### B1 — D2/D5 now leave a tracked non-Python file out of the secret scan when the clone's exclude file names it
Severity: B
Location: design.md § D2 (the final sentence of the paragraph on the hidden install); § D5 (the `detect-secrets` row);
§ Test plan `test_target_halves_exclude_every_hidden_path_under_their_paths`; requirements.md § Glossary "Target's
source"; § Residuals "Hidden paths"
Defect: the detect-secrets list now leaves out every tracked file that is a hidden path or lies below one. Restated
AC-2.3 only reaches a framework file, which the Glossary defines as a Python file. So a tracked `.env`, `.ini`,
`.json` or key file that an anchored exclude entry names gets no secret scan in the no-commit mode.
Evidence:
- What D2 takes as a hidden path. It takes every anchored, wildcard-free entry that names an existing path, including
  "an anchored entry the operator adds for a file of their own". For git, such an entry over a tracked file does
  nothing. It is typically left over from keeping a local file private (`/.env`).
- Probe (venv detect-secrets 1.5.0, a temporary repository under `tmp/`, removed afterwards). The repository tracks
  `.env` (`DB_PASSWORD=...`), `app.py` and a `.secrets.baseline` with no results, and the exclude file holds `/.env`.
  - `git ls-files` lists `.env`, and `git status --porcelain` prints nothing.
  - The committed install's list (`run_checks.py` `tracked_files`, which is `git ls-files`) is `.env app.py`. The hook
    exits 1: "Secret Type: Secret Keyword, Location: .env:1".
  - The iteration-03 no-commit list is `app.py`. The hook exits 0.
- No other check covers the file in this mode:
  - Rule 8 of `prompts/setup-claude.txt` skips the framework's pre-commit config, its hooks and its baseline (#179),
    and its CI jobs (#172).
  - #179's hooks "will call these scripts" (requirements § Out of scope), so they would get the same list.
  - Only the target's own hook or CI could still catch it. Nothing in the spec establishes that the target has either.
- What the committed install does. Before this revision, D5 scanned every tracked file that is not named
  `.secrets.baseline`, as the committed install does.
Material-because: security — a secret committed to a tracked non-Python file that the clone's exclude file names
passes the no-commit secret scan, although the committed install's scan fails it, and no acceptance criterion asks for
leaving that file out.
Proposed-edit:
- design.md § D2: replace ", and the secret scan, whose list is the target's source, leaves it out." with "; the
  secret scan leaves it out only where it is a framework file (AC-2.3) and scans a tracked hidden file of any other
  kind, as the committed install does."
- design.md § D5 `detect-secrets` row: `<the target's source: tracked files not named .secrets.baseline that are no
  framework file>`.
- requirements.md § Glossary, Target's source: "the files under a check's paths (`LINT_PATHS` for ruff,
  `BANDIT_PATHS` for bandit, `src` for mypy) that are neither a hidden path nor below one; for the secret scan, the
  tracked files not named `.secrets.baseline` that are no framework file."
- design.md § Test plan `test_target_halves_exclude_every_hidden_path_under_their_paths`: replace "a hidden path
  among the stubbed tracked files is not in the detect-secrets list" with "among the stubbed tracked files, a hidden
  `.py` file is not in the detect-secrets list and a hidden `.env` is".
- requirements.md § Residuals "Hidden paths": replace "no secret scan reads a hidden tracked file" with "no secret
  scan reads a tracked framework file".

## The E2E fixture's planted secret and its hash — no finding

- What finds `password = fixture-only-value` in `config/app.ini`. Run in a scratch repository, `detect-secrets scan`
  reports exactly one result, of type "Secret Keyword", which is KeywordDetector's.
- No request is sent. Listing the installed plugins shows KeywordDetector keeps `BasePlugin.verify`, which returns
  `VerifiedResult.UNVERIFIED` without any I/O. The plugins that override `verify` (AWS, Cloudant, IBM COS/IAM,
  Mailchimp, Slack, Softlayer, Stripe, Telegram) are excluded by the E2E fixture's "a secret only KeywordDetector finds".
- The hash. `hashlib.sha1(value.encode()).hexdigest()` equals `PotentialSecret.hash_secret(value)` (both
  `74180881…`).
- This repository's own scan, using a copy of its `.secrets.baseline`:
  - A literal 40-hex hash in a `.py` line exits 1 ("Hex High Entropy String"), so computing it at run time is the
    right choice.
  - `PASSWORD_VALUE = "<value>"` exits 1, and exits 0 with `# pragma: allowlist secret`.
  - The ini text inside one string literal exits 0 either way.
  - So the design's pragma sentence covers every shape. The probe files were removed, and `tmp/` holds none of them.

## New text checked, no finding

- `run_tests.py`'s module logger and its coverage warning write fixed text, with no secret and no path from input.
- The quoted `"bandit[toml]"` appears only in a printed message and a prompt row. It is never executed by a shell.
- DL-013 (mypy follows imports into a hidden module) crosses no trust boundary.

NOT-CLEAN (0 A, 1 B)

Verdict: NOT-READY (A+B = 1)
