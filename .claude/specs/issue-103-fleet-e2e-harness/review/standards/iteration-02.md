# Standards review — issue #103 design, iteration 02 (delta d249a04..54477be)

## Iteration-01 B findings

- **B1 — CLOSED.** design.md § D10: "Its docstring's collection sentence says instead that no `python_files` pattern
  matches it, and its run line becomes the one documented command"; and, under "Four documents change with it":
  "`docs/forLLMConsumption.md` rewrites the `test/e2e/` entry (the harness, the `e2e` job, the verifier's command) and
  drops "whose e2e group needs AWS access" from the `test/e2e_installer/` entry". Both statements iteration 01 named
  are now rewritten, and § Files adds `docs/forge-suite.md`.
- **B2 — CLOSED.** design.md § D9 step 2: "with one `finish` step whose text is `FINISH_TEXT`, built from the fake's
  `KEY_STEPS`, `KEY_ACTION`, `KEY_TEXT` and `ACTION_FINISH`, never literal keys"; § Components: "Every JSON key it reads
  or writes is a named constant, which scenarios use when they write a script", and the table row exports "the `KEY_*`
  and `ACTION_*` constants".

Iteration-01 C1, D1 and D2 are applied: § D4 `shutil.which(cmd=command)` and `shutil.which(cmd=SHELL)`; § Components
`FakeInputError`; § D11 "its comment naming `e2e` too" and UB-2 "the report's `needs`, `if:` comment and verdict lines".

## A/B findings the delta introduced

None.

## C/D findings

### C1 — The conftest's and the layout test's docstrings stay false after the rename and D8
Severity: C
Location: design.md § D8 (first paragraph); § D12 (`test/test_e2e_layout.py`)
Defect: `test/e2e/conftest.py`'s module docstring says "so ``e2e_runner_deployed.py`` imports the repository's ``cdk/``
package" and "it imports only the standard library and changes nothing but ``sys.path``". `test/test_e2e_layout.py`'s
module docstring and `test_the_e2e_group_collects_one_test_per_entry`'s docstring say the e2e group collects the test
of ``e2e_runner_deployed.py``. After D10's rename and D8's `pytest` hook, fixtures and three by-path loads, these
statements are false, and D8 and D12 name only the `sys.path` line and the module constant.
Evidence: those docstrings; `post-activity.md` item 4 ("Flag deviations between docs and implementation").
Proposed-edit: in § D8, replace "keeps its line that puts the repository root first on `sys.path`." with "keeps its
line that puts the repository root first on `sys.path`; its docstring names `verify_deployed_runner.py` and the
by-path loads in place of "imports only the standard library and changes nothing but `sys.path`"." In § D12, replace
"its module constant names the verifier's new path" with "its module constant and the module's docstrings name the
verifier's new path".

### C2 — Saying "add" leaves forge-suite.md's "Only a machine that runs the forge suite locally" in conflict with the added text
Severity: C
Location: design.md § D10 (the `docs/forge-suite.md` bullet)
Defect: "The test credential file" says "Only a machine that runs the forge suite locally needs the file; in CI, the
`forge` job writes it from the secret." If the design only adds a sentence saying that a local e2e-group run needs the
file, "Only" stays in the doc and is false.
Evidence: `docs/forge-suite.md` "The test credential file", last paragraph.
Proposed-edit: replace "add that a local e2e-group run needs the GitHub file and that in CI the `e2e` job also writes
both files" with "restate their "Only a machine that runs … locally needs the file; in CI, the … job writes it"
sentences: a local forge-suite or e2e-group run needs the GitHub file, and in CI the `e2e` job also writes each file".

### C3 — The Node 20 residual adds a ledger row for a finding already recorded three times, and § Files leaves out the ledger
Severity: C
Location: design.md § Residuals (the `actions/checkout@v4` bullet); § Files
Defect: `docs/findings-ledger.md` already holds three open rows on these pins (subjects `ci.yml action pins`,
2026-11-22; `ci.yml`, #168, 2026-12-28; `release.yml, ci.yml`, #173, 2026-12-29). A new row duplicates them. Also, a
row this change writes must be committed in the same change (`issue-filing-discipline.md` "The findings ledger"), but
§ Files does not list `docs/findings-ledger.md`.
Evidence: `docs/findings-ledger.md` rows dated 2026-11-22, 2026-12-28 and 2026-12-29.
Proposed-edit: replace ": a findings-ledger row." with ", which the open `docs/findings-ledger.md` rows on these pins
already record (#168, #173); no new row."

### D1 — `SHELL` has the same name as the POSIX environment variable
Severity: D
Location: design.md § D4 "Running one entry"
Defect: `shutil.which(cmd=SHELL)` looks as if the fake reads `$SHELL`, and two bullets later the design cites
`no-environment-vars.md`.
Proposed-edit: in § D4, rename `SHELL` to `SHELL_PROGRAM` in both places it appears.

A: 0, B: 0, C: 3, D: 1

CLEAN

Verdict: READY
