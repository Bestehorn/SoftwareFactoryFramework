# Review — design iteration 01 (consolidated)

Design at 01305d8. Four lanes CLEAN (spec-review, standards, best-practice, devops); two NOT-CLEAN, one B each.
Verdict: NOT-READY (0 A, 2 B) — back to the author for one pass that fixes both B and applies the C and D below.

## B (gate the loop)

- security B1: D5's 8.37 search bullet lets a session run `git grep --untracked --no-exclude-standard` over `.` or
  `credentials/`, which Rule 8 excludes and which holds the tokens; the bullet names only a framework path the install
  wrote (`.kiro`, a file under `scripts/`), never `.` and never `credentials/`; § Security Considerations' "Search"
  line says the same. The pinned phrase `git grep --untracked --no-exclude-standard` stays.
- test-architect B1: AC-2.6 (no `.pre-commit-config.yaml`, `.githooks/`, `.gitattributes` line, `.secrets.baseline`,
  `pyproject.toml` written) and AC-2.9 (no tracked-or-committed check) have no test that can fail; TXT-18 pins Rule 8
  and PART 13 item 14 by their reviewed text (`RULE_8_TEXT`, `ITEM_14_TEXT`), as `test_rules_6_and_7_keep_their_reviewed_text`
  does, and lists AC-2.6 and AC-2.9.

## C and D (applied in the same pass; each restates, clarifies or removes)

- test-architect C1: the E2E builds the steering files from `prompts/setup-kiro.txt`, never from its own literals, and
  drops the parse check of a file the fixture writes itself.
- test-architect C2: P-1.4 names the rules each "one message" sentence names (D3's Rule 6 sentence names Rule 7).
- test-architect C3: UNIT-2, UNIT-5 and TXT-17 are marked as guards, green before the change, each in a TEST task
  with a row that fails today.
- best-practice C1: E2E-2 resolves `check-ignore`'s source path against the test repository's root before comparing.
- best-practice C2: the probe residual (DL-003) also names the agents' `file://.kiro/steering/**/*.md` resources glob.
- security C1: Rule 8 carries setup-claude Rule 8's sentence on what the pre-push guard does not cover.
- devops C1: the text tests read `prompts/setup-kiro.txt` with `Path.read_text` (CRLF on the Windows leg).
- devops D1: § Operability says an error prints one line per problem.
- standards C1 = spec-review D2: Rule 8's opening sentence covers "every `install_mode.py` command setup runs", so the
  Step A remedy's installed `python scripts/install_mode.py exclude` is not read as run from `<staging>`.
- standards C2: D2 removes `MARKER_ENTRY` when `write_marker` builds the entry from `relative` (no reader left).
- spec-review C1: when the disclosure question is asked alone (the install is already no-commit), Rule 7 names when
  its answer is recorded, since no `set` runs then.
- spec-review C2: the Summary's disclosure line shows `unasked` when the question was not answered.
- standards D1 = spec-review D1: the header's binding decisions run to DL-016.
- standards D2 (a `KIRO_MARKER_RELATIVE` preference): not applied; it follows the module's `MARKER_RELATIVE` pattern.

## Residuals (routed at ship time, none added to the ask)

- security: a target tracking `.kiro` as a symlink gets every `.kiro/` write outside its tree — a ledger row.
- security: with the disclosure answer `required`, 9.4 Step E still pushes; GitLab's `-o merge_request.create`
  opens an MR without a wrapper call — to #196.
- best-practice: a `.gitignore` re-including `/.kiro` itself makes item 14's delete rule remove the install — a row.
- devops: a refused `set`, `exclude` or `marker` has no stated outcome in either setup prompt — a ledger row.
- devops: no command switches a no-commit install back to committed (exclude entries stay) — a ledger row.
