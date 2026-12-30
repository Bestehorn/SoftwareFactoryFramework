# Best-practice review — VERIFY, iteration verify-01 (delta on the implemented diff, issue #170)

Sources: the vendors' official pages, fetched 2026-12-30. No MCP documentation server covers git, Claude Code, Kiro or
the Python standard library, so none was used.
Scope: `git diff origin/main...HEAD -- src clients prompts templates test docs` at `a8f6016`, limited to the external
technologies the change touches: `git merge-file`, Claude Code PreToolUse hooks and their `settings.json` entry, Kiro
CLI agent `preToolUse` hooks, `git symbolic-ref` on a reftable HEAD, `json` and CRLF handling, and Python 3.9.

## New findings

None.

## Checked without finding

- **`git merge-file`** (`framework_installer/git.py` `IsolatedGit.merge_file`; https://git-scm.com/docs/git-merge-file).
  - `MERGE_FILE_ARGUMENTS = ("merge-file", "-p", "-q")`. Per the docs, `-p` means "Send results to standard output
    instead of overwriting <current>", and `-q` means "Quiet; do not warn about conflicts".
  - Exit status, per the docs: "negative on error, and the number of conflicts otherwise (truncated to 127 if there are
    more than that many conflicts). If the merge was clean, the exit value is 0." The code maps 0 to the merged
    output, `MERGE_CONFLICT_STATUSES = range(1, 128)` to `None`, and any other status to `GitCallError`.
    - A negative status shows up as 255 on POSIX and as 4294967295 in Windows `returncode`.
    - `die()` exits 128.
    - None of these is in 1..127, so every error case raises.
  - Isolation:
    - The three operands are written to a fresh `tempfile.TemporaryDirectory`, so the project tree is never an operand.
    - `--object-id` is not used. The docs require its blobs to be in the current repository, and these blobs are in
      the release cache.
    - The run uses the `IsolatedGit.run` prefix, which empties `credential.helper` and `core.askPass` and sets
      `credential.interactive=false`. Stdin is `DEVNULL` and the call has a timeout.
    - The project config is read because `cwd` is the project root. Of the documented settings, only
      `merge.conflictStyle` (the `--diff3`/`--zdiff3` default) and `-L` labels change the output, and both affect
      conflict markers only. A conflict returns `None` and its output is discarded, as design D6 and UB-8 say.
  - Line endings: `commands.py` `merged_content` passes `normalised(data=current)` with the cache's base and target, so
    all three operands are LF, which matches D6's "All three are LF".
- **Claude Code PreToolUse** (`src/hooks/gate_framework_paths.py`, `templates/framework-entries/settings.json.template`;
  https://code.claude.com/docs/en/hooks).
  - Blocking: per the docs, exit 2 "Blocks the tool call" and "The message that comes with the block is your hook's
    stderr". `run` returns `judged_decision`, which is `lib.block(reason=...)`, and that is `Decision(2, "", reason +
    "\n")`. So the refusal goes out as exit 2 with the reason on stderr.
  - Failure: an internal error returns allow (exit 0). This is the accepted fail-open, and the docs treat other exit
    codes as non-blocking.
  - The template's PreToolUse matcher is `Bash|Edit|MultiEdit|NotebookEdit|Write|executeBash|execute_bash|execute_cmd|`
    `fs_write|mcp__ccd_session_mgmt__archive_session|shell|write`. It contains only letters, digits, `_` and `|`. The
    docs class that as an "Exact string, or list of exact strings separated by `|`", so `write` matches only a tool
    named exactly `write` and never as a substring.
  - The entries use `"command": "python", "args": [...]`. The docs describe this exec form: "spawned directly with
    `args` as the argument vector, with no shell involved".
  - `TARGET_FIELDS` reads `file_path`, which Write and Edit carry per the docs, and `notebook_path`, which NotebookEdit
    carries.
- **Kiro CLI agent hooks** (`clients/kiro/agents/*.json`, `src/hooks/kiro_hooks.py`).
  - Descriptor form: per https://kiro.dev/docs/cli/2x-reference/ (page updated 2026-11-30), the 2.x embedded
    form's example is `"preToolUse": [{ "command": "npm run lint", "matcher": "fs_write" }]`. That is the shape every
    descriptor adds. The page says the matcher takes "exact names, aliases, and supported wildcard patterns".
  - V3 compatibility: https://kiro.dev/docs/cli/v3/hooks-migration/ says the legacy object form "remains accepted as
    compatibility input".
  - Tool names: https://kiro.dev/docs/reference/built-in-tools/ gives "Tool name : write / Aliases : fs_write, fsWrite".
    The `fs_write` matcher therefore selects the write tool. The gate's `TOOLS` holds both `fs_write` and `write`, so it
    acts on either name in `tool_name`.
  - Path field: `TARGET_FIELDS` includes `path`, the field the Kiro hook-event example carries in `tool_input`
    (https://kiro.dev/docs/hooks/types/).
  - Blocking: per the 2.x reference, "Exit code 2: (preToolUse only) Block tool execution. STDERR is returned to the
    agent." `kiro_hooks.main` passes the gate's exit code and stderr through unchanged for `preToolUse`.
  - V3 write tools: V3 puts `fs_append`, `str_replace` and `delete_file` under the `write` tag
    (https://kiro.dev/docs/tools/). That gap is already in the requirements Residuals and DL-002 (descriptors stay V2
    until #131), so it is not re-raised.
- **Branch read on a reftable HEAD** (`gate_framework_paths.py` `branch_of`).
  - The `ref: refs/heads/.invalid` stub is the documented reftable compatibility HEAD
    (https://git-scm.com/docs/reftable, "Backward compatibility").
  - The implementation runs `lib._git_bytes(args=["symbolic-ref", "--quiet", "HEAD"], cwd=root)` with no `--short`,
    which matches DL-025.
  - Status handling: 0 is the full refname, 1 is detached with `--quiet`, and anything else is unreadable and allowed.
    This is the documented "0 … 1 if the requested name is not a symbolic ref, or 128 if another error occurs"
    (https://git-scm.com/docs/git-symbolic-ref).
- **JSON and CRLF** (`framework_installer/structured.py`, `gate_framework_paths.py` `_lock_document`;
  https://docs.python.org/3.9/library/json.html).
  - Per the docs, `json.loads` raises `JSONDecodeError`, a "Subclass of `ValueError`", for an invalid document, and
    "This module's deserializer raises a `ValueError` when an initial BOM is present."
  - The engine turns `ValueError` and `RecursionError` into `EntriesError`, which gives the outcome `changed since
    install`. The gate fails open on `ValueError`, and that also covers the UTF-8 decode error, a `ValueError`
    subclass (https://docs.python.org/3.9/library/exceptions.html, hierarchy). So a BOM or a corrupt copy fails safe
    on both paths.
  - Settings are rendered with `json.dumps(indent=2, ensure_ascii=False) + "\n"`.
  - CRLF→LF normalisation before parsing and merging, and the LF write of a merged text file, are the documented D4
    choice.
- **Python 3.9.**
  - Shipped modules searched: `framework_installer/*.py`, `gate_framework_paths.py`, `kiro_hooks.py`, `hooklib.py`.
  - A Grep of those modules found no 3.10+ construct: no `match`/`case` statement, `zip(strict=)`, `kw_only`/`slots=`,
    `ignore_cleanup_errors`, `pairwise`, `except*`, `tomllib` or `typing.Self`. The `match` hits are variable names.
  - A Grep of the changed modules found no PEP 604 `X | None` union. Each of those modules has
    `from __future__ import annotations`.
  - The keyword calls `write_bytes(data=)`, `json.loads(s=)` and `Pattern.fullmatch(string=)` are valid 3.9 parameter
    names.

Verdict: READY
A+B = 0
CLEAN
