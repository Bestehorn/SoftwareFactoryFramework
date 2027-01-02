# Security review — issue #194 design, iteration 02 (delta 01305d8..1def9d2)

## Iteration-01 findings

- B1 (the search bullet could search `credentials/`) — CLOSED. D5's search bullet now names "a framework path the
  install wrote (`.kiro`, a file under `scripts/`) ... never `.` and never `credentials/`", with the pinned phrase
  `git grep --untracked --no-exclude-standard` kept and `<path>` replaced by `<framework path>`. § Security
  Considerations "Search" says the same. TXT-18 holds Rule 8's fenced blocks equal to `RULE_8_TEXT`, so a rewording
  that drops the exclusion fails.
- C1 (Rule 8 leaves out the guard's limits) — CLOSED. The sentence after D5's table matches
  `prompts/setup-claude.txt` Rule 8's sentence word for word ("does not cover a person's `git push --no-verify`, a push
  from another clone, a `core.hooksPath` ..., or a file hidden only by an unanchored or glob line").
- Residuals (symlinked `.kiro`; Step E under `required` and GitLab `-o merge_request.create`): both now in design.md
  § Residuals, routed to the ledger and to #196.

## Delta check (no new finding)

- Searching `.kiro`: the delta names `.kiro` as a search path. This exposes nothing new. In the committed install
  `.kiro/` is tracked and none of the PART 3 `.gitignore` lines covers `.kiro/settings/mcp.json`, so Kiro's own grep
  already searches it. Part 0.1 also reads the existing `mcp.json` in both modes ("Read the existing file first;
  preserve every existing server entry").
- Disclosure when Rule 7 runs no `set`: the answer is recorded "before any other write". Until then
  `get --disclosure` prints `unasked`, and the wrappers refuse `create-pr` and `mr create`, so it fails closed. The
  Summary now shows `unasked`. The delta adds no way to open a pull request without disclosure.
- Rule 8's opening sentence: setup's `install_mode.py` commands still run from `<staging>`, the pinned release export
  of Rule 6. Nothing changes about where code is trusted from.
- `MARKER_ENTRY` removal: `src/payload/scripts/install_mode.py` has one reader (`add_excludes(... MARKER_ENTRY ...)`
  in `write_marker`). The replacement entry is built from `ENTRY_ANCHOR` and `relative`. `relative` comes only from
  `MARKER_OF` through argparse `choices=CLIENTS`, and `_refuse_marker_line` and `_refuse_tracked` still run before any
  write. No path taken from input reaches a write.
- E2E: builds its steering files from `prompts/setup-kiro.txt` with `Path.read_text` and writes only under the test
  repository T. It handles no credential, and its marker sha is one repeated digit.

CLEAN
