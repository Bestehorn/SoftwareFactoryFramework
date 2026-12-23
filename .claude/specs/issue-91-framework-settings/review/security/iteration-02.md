READY

# Security review — design iteration 02 (delta), issue #91

## Iteration-1 findings

- **SEC-B1 — RESOLVED.** D8 step 4 now ends "A token that would differ is named as `the GitLab token`, never by
  value". § Correctness Properties AC-5.10 has the refused-run bullet: a `config/gitlab.json` token ending in a line
  feed, exit 1, nothing written, `caplog`/`capsys` clean. § Security Considerations repeats the rule. The refused run
  exists as the design states it. D7 rule 2 returns `"<t>\n"` as held. D8 step 3 targets the token file with it.
  D7 rule 1 reads `"<t>"` back stripped. So step 4 refuses. One reading of the new oracle is weak (SEC-C6).
- **SEC-C1 applied.** The Security Considerations bullet now names only `setup-claude.txt` Part 5.1
  (`Read(./credentials/**)`, still in `prompts/setup-claude.txt` PART 5.1) and says the Kiro setup has no deny.
- **SEC-C2 applied.** D8 step 6: "the token read back must also come from `credentials/gitlab-pat.txt`"; `gitlab_token`
  returns `(token, path)` (D1), so the source can be compared.
- **SEC-C3 applied.** D7 rule 2 and D6 step 4 pass `env=isolated_git_env()`. The function moves unchanged:
  `merge_steward.GIT_LOCAL_ENV` already strips `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_WORK_TREE`, `GIT_CONFIG*` and the
  `GIT_CONFIG_KEY_`/`VALUE_` prefixes. `merge_steward` binds both names to the accessor's (D9).
- **SEC-C4, SEC-C5:** both are recorded in § Residuals.

## The revised token handling (delta check)

- **mkstemp, fsync, cleanup.** `mkstemp` opens the file binary, `O_EXCL`, at mode 0o600. `os.replace` renames that
  inode, so the token file keeps 0o600. Its temporary name (`tmp…`, no suffix) matches `credentials/*` and none of the
  `!credentials/*.template` / `!credentials/README.md` exceptions (`prompts/setup-claude.txt` PART 3). So a
  temporary file that a killed process leaves behind is still gitignored and owner-only. The cleanup precedent,
  `hooklib.write_json_atomic`, removes its temporary file on `BaseException`. No new leak.
- **Write order.** Machine file, then token file. Every crash point resolves the token type as step 2 did:
  - before the token file holds a token, layer 3 (old `token_type`) and layer 4 (machine file) agree;
  - afterwards layer 4 alone answers.
  
  The deletes run only after step 6. Any exception in step 5 leaves both old files in place, and the token stays
  reachable through D7 rule 2. A re-run is idempotent: step 3 keeps a token the file already holds. No lost token.
- **Read-back source.** Covered by SEC-C2. The old file is deleted only after the new file has answered with the
  same token.
- **Isolated git env.** Covered by SEC-C3.
  - `check-ignore` consults the index by default, so a tracked `config/gitlab.json` is not ignored (exit 1). AC-6.2
    holds for the wrapper too.
  - Exit 128, or a git that cannot be started, refuses (D7 rule 2). The check fails closed.
  - The hooks call neither git path (D7: the token-type layer "needs no git call").
- **Trunk-name rule** (D6 step 2, AC-4.4).
  - `cat-file --batch` splits on the LF byte only. LF is a control character, and the rule refuses it.
  - A UTF-8 encoding of a non-ASCII character never contains byte 0x0A.
  - `:` is refused, so no value can form a `ref:path` of its own.
  - `~`, `^`, `@{` and `..` are refused, so no revision suffix gets through.
  - In `refs/remotes/<r>/<t>`, a lone `@` is never at position 0, so git does not read it as `HEAD`.
  - The names go on stdin, never into argv, so a leading `-` is not an option.
  
  No injection remains.
- **Messages.** No new refusal text holds the token:
  - D7 rules 2 and 3, and `read_token`'s `f"{exc}; …"`;
  - `_refuse_token_characters` (it names the source);
  - D4's JSON error, whose `JSONDecodeError.msg` never carries document text.
  
  D4 step 5 echoes a `token_type` value. `transport.token_type_of` echoes it today too (`{value!r}`), so this is
  not a regression.
- **No new scope.** The AC-4.4 character set is BP-C4's restatement of the existing criterion. The write order, the
  fsync, the read-back source and the isolated env tighten design text under AC-5.8, AC-6.2 and AC-4.4. The AC-5.10
  bullet is a test row. No AC id or requirement was added in the security area.

## New findings

### SEC-C6 — the AC-5.10 refused-run oracle can pass while the token is printed
Severity: C
Location: design.md § Correctness Properties AC-5.10, fourth bullet
Defect: In this case the held token is `"<t>\n"` (D7 rule 2 "as held"), and the oracle says "no record or stream
holds the token". A test that asserts the held string is absent passes on a leaky message in either of two ways:
- the message renders the value with `%r`, and `repr` writes the LF as the two characters `\n`;
- the message prints the stripped "after" value, which is a strict prefix of the held string.

The iteration-1 edit's "or a part of it" was dropped.
Proposed-edit: replace "and no record or stream holds the token." with "and no record or stream holds the token
without its line feed."

CLEAN
