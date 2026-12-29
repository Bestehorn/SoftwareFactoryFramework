# DevOps / IaC review — issue #173 — design iteration 03 (delta 7f81659..83a3cca)

## Iteration-02 findings

- O8 — RESOLVED. D4 "Command line": "`notes` writes the draft's `TEXT_ENCODING` bytes to `sys.stdout.buffer`, as
  `framework_update_issue._body_file` writes a body's to its file, so the file a Git Bash redirect creates (D11) holds
  UTF-8 with `\n` line ends whatever the interpreter's locale". Testing Strategy pins it: "`main` with `notes`, its
  `sys.stdout` a `cp1252` text stream with `\r\n` line ends over a byte buffer (the stream Windows Python gives a
  redirect), leaves in that buffer exactly the draft's UTF-8 bytes, a subject holding `—` included". Checks:
  - `_body_file` does what the design says: `path.write_bytes(data=body.encode(encoding=TEXT_ENCODING))`.
  - `TEXT_ENCODING` is `"utf-8"` (`framework_update_check.py`, re-exported by `framework_update_issue.py`).
  - Measured with the venv's Python, piped through Git Bash, a text-layer write and a buffer write of the same
    string produced `b'text\x97\r\nbuffer\xe2\x80\x94\n'`. The buffer write is UTF-8 with `\n`. The text layer is
    exactly the cp1252/`\r\n` stream the new test models.
  - D11's lead-in still asks for Git Bash. DL-020 keeps that ("running the procedure from Git Bash stands"), and it
    remains correct: a PowerShell 5.1 `>` re-encodes a native command's output.
- O9 — RESOLVED. D11 step 7: "its only refusal was a trunk run not yet `completed`". Operability "Failure": "a tag
  refused only because its trunk run was not yet `completed`". D6 step 7 still refuses with each run's `status` and
  `conclusion`, so the operator can tell a pending run from a failed one.

## Delta checked, no new defect

- D9 "Checkout": "the dispatched ref's for a dispatch, `main`'s for D11 step 7's `-f ref=main`". This matches
  docs.github.com "Events that trigger workflows", `workflow_dispatch`, where `GITHUB_REF` is the "Branch or tag that
  received dispatch". The same page says "This event will only trigger a workflow run if the workflow file exists on
  the default branch". Step 7 dispatches with `ref=main` once `release.yml` has merged, so this does not conflict.
  `docs/api-reference/github/rest/actions.md` `actions/create-workflow-dispatch` makes `ref` a required body field
  and lists `inputs` as an object, which is the form step 7 sends.
- D8 `token_file`: `Path.touch(mode=0o600, exist_ok=False)` then `write_bytes`, as
  `test/forge/ephemeral.py` `_write_clone_credential` does (`credential.touch(mode=CLONE_CREDENTIAL_MODE,
  exist_ok=False)`, then `write_bytes`). `exist_ok=False` opens with `O_EXCL`, so an existing file still raises
  before any write, and the "left as it was" claim holds. The runner is `ubuntu-latest`, so the mode bits apply.
- D5 and D6 step 2 `release_tags(listing=listing)` matches `framework_update_check.release_tags(*, listing: bytes)`.
- Testing Strategy: the `main` / `publish --token-stdin` case monkeypatches both functions, so it writes no file
  under any root. That is consistent with "every file written under `tmp_path`".
- Operability "Failure", "Rollback" and "Monitoring" have no other changes. Their remedies still match D11 step 7
  and D6.

CLEAN
Verdict: READY
A=0 B=0 C=0 D=0
