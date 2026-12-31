# Research — the Claude Code headless CLI, stream-json and hook payloads (for issue #103)

Gathered by a spec-researcher burst on 2026-12-30 from the Claude Code documentation. Source pages:
code.claude.com/docs/en/cli-reference, /headless, /agent-sdk/agent-loop, /agent-sdk/typescript, /hooks,
/hooks-guide#stop-hook-hits-the-block-cap, /settings#settings-precedence.

## Flags

- `-p` / `--print`: print response without interactive mode.
- `--session-id <uuid>`: use a specific session id; must be a valid UUID.
- `--resume` / `-r <id|name|path.jsonl>`: resume a session. A plain resume keeps the original id (`--fork-session`
  makes a new one); SessionStart then gets `source: "resume"` (`"fork"` with `--fork-session`).
- `--output-format text|json|stream-json`; `--verbose` shows full turn-by-turn output. No sentence says stream-json
  requires `--verbose`, but every stream-json example pairs them; the fake treats the pair as required.
- `--max-turns <n>`: limit agentic turns, print mode only; unlimited by default.
- `--settings <path|inline JSON>`: an extra settings source, precedence "Command line" (after managed, before local,
  project, user). Hook entries MERGE across settings levels. `--settings '{"disableAllHooks": true}'` turns off every
  non-managed hook for one run. `--bare` skips hook discovery; without it `claude -p` runs the project's hooks.

## stream-json

- First event is `system`/`init` unless SessionStart startup events (`hook_started`, `hook_progress`,
  `hook_response`) precede it.
- `init` fields: `type`, `subtype`, `uuid`, `session_id`, `apiKeySource`, `claude_code_version`, `cwd`, `tools`,
  `mcp_servers`, `model`, `permissionMode`, `slash_commands`, `output_style`, `skills`, `plugins`.
- `result` fields: `type`, `subtype`, `uuid`, `session_id`, `duration_ms`, `duration_api_ms`, `is_error`,
  `num_turns`, `stop_reason`, `total_cost_usd`, `usage`, `modelUsage`, `permission_denials`; `success` also carries
  `result`. Error subtypes `error_max_turns`, `error_during_execution`, `error_max_budget_usd`,
  `error_max_structured_output_retries` carry `errors: string[]` and no `result`.
- `assistant`: one content block per message, several may share one `message.id`; `parent_tool_use_id` null in the
  main conversation. `user` messages carry each tool result.
- Minimal lines built from the documented names (not doc examples):

```
{"type":"system","subtype":"init","uuid":"…","session_id":"…","apiKeySource":"…","claude_code_version":"…","cwd":"…","tools":[],"mcp_servers":[],"model":"…","permissionMode":"default","slash_commands":[],"output_style":"default","skills":[],"plugins":[]}
{"type":"assistant","uuid":"…","session_id":"…","parent_tool_use_id":null,"message":{"id":"msg_1","role":"assistant","model":"…","content":[{"type":"text","text":"done"}],"stop_reason":"end_turn","usage":{}}}
{"type":"result","subtype":"success","uuid":"…","session_id":"…","duration_ms":1,"duration_api_ms":1,"is_error":false,"num_turns":1,"result":"done","stop_reason":"end_turn","total_cost_usd":0,"usage":{},"modelUsage":{},"permission_denials":[]}
```

## Hooks

- Common input: `session_id`, `prompt_id` (absent until the first user input), `transcript_path`, `cwd`,
  `scratchpad_dir`, `permission_mode` (not every event), `effort`, `model`, `context_window`, `hook_event_name`;
  `agent_id`/`agent_type` inside a subagent. `model`, `context_window`, `scratchpad_dir` are version-gated: optional.
- SessionStart adds `source` (`startup`, `resume`, `clear`, `compact`, `fork`), optional `model`, `agent_type`,
  `session_title`. PreToolUse adds `tool_name`, `tool_input`, `tool_use_id` (`mcp_server` for MCP tools). Stop adds
  `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`.
- A command hook reads its JSON on stdin. Shell form (no `args`) runs `sh -c` on macOS/Linux and Git Bash on
  Windows; exec form (`args`) spawns directly. It runs in the current directory with Claude Code's environment and can
  read `CLAUDE_PROJECT_DIR`. Default timeout 600 s. Matching hooks run in parallel; one handler defined in several
  settings files runs once.
- Exit 0: JSON fields apply when stdout is exactly one JSON object; SessionStart's plain stdout goes to context.
  Exit 2: blocking — PreToolUse blocks the call, Stop prevents the stop and continues the conversation, SessionStart
  cannot block; stderr is the reason. Other codes: non-blocking error, unless valid JSON was printed.
- JSON output: universal `continue` (false ends the turn), `stopReason`, `systemMessage`. Stop: `decision: "block"`
  plus `reason`. PreToolUse: `hookSpecificOutput.permissionDecision` `allow|deny|ask|defer`. SessionStart:
  `hookSpecificOutput.additionalContext`.
- Stop: `stop_hook_active` is true when already continuing because of a stop hook. Eight consecutive blocks, then
  the next block is overridden; the count resets each time a tool is called. `continue: false` beats exit 2. A blank
  stdout with `No such file`/`can't open` in stderr is a missing script, not a block. A timed-out Stop hook is no
  decision.

## API errors

- Headless: `is_error: true` while `subtype` stays `"success"`; optional `api_error_status`.
- The assistant message's optional `error`: `authentication_failed`, `oauth_org_not_allowed`, `account_on_hold`,
  `billing_error`, `rate_limit`, `overloaded` (only on `api_retry`), `invalid_request`, `model_not_found`,
  `server_error` (an HTTP 529 that ends the turn), `max_output_tokens`, `cloud_credential_error`, `unknown`.
- `system/api_retry` carries `attempt`, `max_retries`, `retry_delay_ms`, `error_status`, `error`.
- StopFailure fires when the turn ends on an API error; it receives `error`, `last_assistant_message` holds the error
  text; its output and exit code are ignored.
- The CLI exits non-zero when the run fails, 143 on SIGTERM; error subtypes exit non-zero.

## Not found in the documentation (the design decides)

- How a blocked Stop interacts with `--max-turns` and with the eight-block cap in `-p`.
- The exit code of a run ending with `is_error: true, subtype: "success"`.
- An explicit statement that stream-json needs `--verbose`.
