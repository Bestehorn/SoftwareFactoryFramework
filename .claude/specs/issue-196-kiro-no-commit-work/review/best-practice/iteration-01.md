# Best-practice review — issue #196, design iteration 01

No MCP documentation server covers kiro.dev, git-scm.com or the Python standard library (none is installed); the
official web pages were read on 2027-01-01.

Checked and found as the design states them, so none is a finding:
- kiro.dev/docs/cli/2x-reference/: STDIN JSON, "Exit code 2: (preToolUse only) Block tool execution", the
  matcher is the tool name, and `execute_bash` is in the `tools` example.
- kiro.dev/docs/hooks/types/: the five Pre Tool Use payload fields.
- kiro.dev/docs/cli/v3/hooks-migration/: the `tool_tags` sentence, and the `shell` → `execute_bash` row. The page's
  example payload has `tool_name` and `tool_input` as top-level keys, as Resolution 1 builds them.
- kiro.dev/docs/reference/built-in-tools/: `shell` with the aliases `execute_bash` and `execute_cmd`, no input key.
- kiro.dev/docs/cli/steering/: custom agents load steering only through `resources`.
- git: a linked worktree reads its exclude file from the common directory (gitrepository-layout § info, and
  `git rev-parse --git-path info/exclude` in a linked worktree under git 2.53). `worktree remove` refuses only an
  unclean worktree and takes `--force` otherwise, as AC-2.5 and the PREPARE failure path state.
- `shlex.split`: on Windows it splits the shipped `execute_bash` command into the expected seven words (observed),
  and `sys.executable` replaces the first word after the split, so no Windows path is ever split.

### C1 — The `command`-key residual can name its source
Severity: C
Location: design.md § Residuals, third bullet ("Kiro's documentation names no input key for the shell tool")
Defect: The bullet calls `tool_input.command` "not a documented Kiro fact". The Kiro pages do name no key. But Kiro
  CLI is the renamed Amazon Q Developer CLI (kiro.dev/docs/upgrade-guides/migrating-from-q/, and the AWS upgrade page
  docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/upgrade-to-kiro.html), and that CLI's published tool schema
  (github.com/aws/amazon-q-developer-cli, `crates/chat-cli/src/cli/chat/tools/tool_index.json`, `execute_bash`)
  declares `command` as its required string input. The residual is still correct not to gate: the check stops at the
  launcher (AC-7.2), the payload is the one AC-2.3 fixes, and `hooklib.Payload.command` is unchanged code (UB-4).
Material-because: none. This is a clarification only; the residual stays a residual.
Proposed-edit: replace the bullet with "Kiro's documentation pages name no input key for the shell tool. The tool
  schema of its predecessor, Amazon Q Developer CLI (`tool_index.json`, `execute_bash`), declares `command` as
  required, and `command` is the key `hooklib.Payload.command` reads for both hosts. The check stops at the launcher
  (AC-7.2)."

### C2 — The descriptor's write paths are regex-shaped, but Kiro documents globs (outside the ask)
Severity: C
Location: design.md § C3 (the shipped descriptor's `toolsSettings.write.allowedPaths`)
Defect: kiro.dev/docs/cli/2x-reference/ describes `allowedPaths` as "Gitignore-style glob patterns for
  auto-approved file paths" (its example is `src/**`). The shipped descriptor holds regex-shaped entries (`src/.*`,
  `test/.*`, `\\.gitignore`). This predates #196, and the ask does not cover it. It does not weaken AC-6.4: taking an
  entry out of the list can only withdraw a pre-approval, whatever pattern dialect Kiro applies.
Material-because: none for this change. Recorded as a residual.
Proposed-edit: none in this change. Add one findings-ledger row at implementation: the regex-shaped
  `toolsSettings.write.allowedPaths` of `clients/kiro/agents/*.json` against the documented glob form.

Verdict: CLEAN — READY (0 A, 0 B; 2 C)
