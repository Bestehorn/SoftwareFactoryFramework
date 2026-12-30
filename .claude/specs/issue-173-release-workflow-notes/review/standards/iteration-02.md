# Standards review — issue #173 design, iteration 02 (delta)

## Iteration-01 findings

- S1 RESOLVED — § Testing Strategy: the `previous_release_tag` property and the AC-3.4 `contract_line` table now head
  the `src/payload/test/test_framework_update_issue.py` list and are gone from the `test/test_framework_release.py`
  list; the mapping row AC-3.2 to AC-3.6 reads "`test_framework_release.py` `check_notes` table and draft round trip;
  `src/payload/test/test_framework_update_issue.py` `previous_release_tag` property and `contract_line` table".
- S2 RESOLVED — § D7: "This departs from the installed `scripts/github_wrapper.py` that `use-git-wrapper-scripts.md`
  names; the product wrapper reads the same credential file." This is true as written. Both wrappers define
  `CREDENTIALS_FILE = Path("credentials") / "github-pat.txt"` and read it relative to the working directory, and
  `framework_update_issue.WrapperRunner.run` starts the wrapper with `cwd=str(self.root)`.
- S3 RESOLVED — § D4 "Errors": the `ReleaseStepError` leaf and the sentence after the tree read as proposed.
  `GitStepError` and `ForgeCallError` are `UpdateIssueError` subclasses in `src/payload/scripts/framework_update_issue.py`.
- S4 RESOLVED — the closing paragraph of § D6 lists `FIELD_WORKFLOW_RUNS`, `FIELD_NAME` and `FIELD_BODY`.
- S5 RESOLVED — § D1, the D4 tree, D6, D12 and Testing Strategy: all seven leaves carry the `Refused` prefix. A search
  finds no unprefixed name left in `design.md` or `requirements.md`.
- S6 RESOLVED — § Operability "Rollback": "`call` refuses `repos/delete-release` (`DESTRUCTIVE_OPERATIONS`; no
  subcommand sends it), so the operator deletes a wrong release on the repository's Releases page."
- S7 RESOLVED — § D8: "the tag's expression is never expanded into the script (the token's is, in the merge-steward
  template's form ...)"; § Security Considerations: "no tag expression inside the script".
- S8 RESOLVED at its four sites: steps 1 and 5 of D5 and of D6 now pass `tag=`, `git=` and `message=`. S10 names two
  calls in the same step lists that S8 missed.

## The two points weighed

D7: running `src/payload/scripts/github_wrapper.py` breaks no rule in substance.
- The rule forbids tools that bypass the wrapper's credential loading (`gh`, raw `curl`, direct `requests`/`urllib`).
  The product wrapper is that loader, and its only credential source is `credentials/github-pat.txt`.
- The rule itself puts every extension into the product wrapper.
- The installed `scripts/github_api/commands/call.py` has no `--raw-field-file` (a search finds no match), so the
  installed copy cannot send the body as a file.
- The departure from the named path is now stated, with its reason.
- The operator's commands in D11 stay on `scripts/github_wrapper.py`. The installed wrapper declares
  `actions/create-workflow-dispatch`, and the operation is not in its `GATED_OPERATIONS`.

No finding.

D8: the restated token file conforms.
- It stays under `credentials/`, which `.gitignore` ignores (`credentials/*`).
- No environment variable carries the token.
- The `root` that `main` passes is the directory `WrapperRunner` starts the wrapper in, so the file `token_file` writes
  is the file the product wrapper reads.
- The tests pass `tmp_path` as the root, which keeps them away from the operator's file.

One C on how the file is created (S9).

## New findings

### S9 — The token file is created with `os.open` where the codebase writes the same file through `pathlib`
Severity: C
Location: design.md § D8, the paragraph after the code block
Defect: D8 creates `credentials/github-pat.txt` with `os.open` (`O_CREAT | O_EXCL | O_WRONLY`, mode `0o600`). The
codebase already writes this same file, owner-only and refusing an existing one, through `pathlib`:
`test/forge/ephemeral.py` `_write_clone_credential` calls `credential.touch(mode=CLONE_CREDENTIAL_MODE, exist_ok=False)`
and then `write_bytes`. `coding-standards.md` rule 8 asks for `pathlib.Path` on the filesystem.
Proposed-edit: Replace "(`os.open` with `O_CREAT | O_EXCL | O_WRONLY`, mode `0o600`; the directory created when
absent)" with "(`Path.touch(mode=0o600, exist_ok=False)`, then `write_bytes`, as `test/forge/ephemeral.py`
`_write_clone_credential` writes the clone's copy; the directory created when absent)".

### S10 — Two calls of `release_tags` pass the listing by position
Severity: D
Location: design.md § D5 step 2; § D6 step 2
Defect: Both steps write `release_tags(listing)`. But `framework_update_check.release_tags(*, listing: bytes)` is
keyword-only, and its existing caller `crossed_tags` writes `release_tags(listing=listing)` (`coding-standards.md`
rule 4).
Proposed-edit: Write `release_tags(listing=listing)` in both steps.

### S11 — `token_file` is the only function in the list without a return type
Severity: D
Location: design.md § D4 "Functions", the `token_file` bullet
Defect: Every other signature in the list has a return type, but `token_file(*, root: Path, token: str)` has none
(`tech-stack.md`: typing for all type hints).
Proposed-edit: "`token_file(*, root: Path, token: str) -> Iterator[None]` — a `contextlib.contextmanager`, D8."

CLEAN
Verdict: READY
A=0 B=0 C=1 D=2
