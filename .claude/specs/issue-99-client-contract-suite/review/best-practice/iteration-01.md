# Best-practice review — iteration 01

No documentation MCP server for Claude Code or GitHub Actions is installed in this session; the official web
documentation was read on 2026-12-29.

### B1 — The held session's precondition passes for a background wait, so AC-7.3's held wait is not established
Severity: B
Location: design.md § Scenario: `contract_cold_resume.py` (AC-7.3)
Defect: The precondition on `H` (CHUNKS `wait_for.py` `tool_use` blocks, each answered by a `tool_result`, no
  permission denials) also holds when a Bash call sets `run_in_background`, whose `tool_result` returns at once and
  holds nothing inside the turn. tools-reference: "Claude can set `run_in_background: true` to start the command as a
  background task and continue working while it runs" (https://code.claude.com/docs/en/tools-reference); headless:
  "a `claude -p` run can stay open to wait for background work that Claude started"
  (https://code.claude.com/docs/en/headless). The prompt's "in the foreground" is an instruction to the model, not a
  check.
Material-because: AC-7.3 — the scenario can record the `§6.5` verdict that G2 #108 reads from a run in which no
  session held the wait inside its turn, so the criterion is not tested.
Proposed-edit: Replace "CHUNKS `tool_use` blocks whose command runs `wait_for.py`, each answered by a `tool_result`,
  and an empty `permission_denials` list" with "CHUNKS `tool_use` blocks whose command runs `wait_for.py` and whose
  input does not set `run_in_background` to true, each answered by a `tool_result`, and an empty `permission_denials`
  list". (The documented switch that removes the parameter, `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` in `H`'s
  settings `env` — env-vars: "Set to `1` to remove the `run_in_background` parameter from the Bash, PowerShell, and
  subagent tools", https://code.claude.com/docs/en/env-vars — closes the same gap if the author prefers it.)

### C1 — The lower bound makes only the proven direction a proof; a refuted verdict compares against placeholders
Severity: C
Location: design.md § Scenario: `contract_cold_resume.py` (AC-7.3), the "Held" bullet
Defect: The held figure takes `output_tokens` from streamed `assistant` events; the Agent SDK reference says this
  count "is a `message_start` placeholder and carries no real count, so read it from the result message's `usage`"
  (https://code.claude.com/docs/en/agent-sdk/typescript). The design states the soundness of `cold ≤ held` only;
  `refuted` (cold above the lower bound) is not a proof that cold exceeds the real held spend, and G2 #108 acts on it.
Proposed-edit: After "so `cold ≤ held` is a sound proof." add: "A refuted verdict compares against this lower bound
  and is logged with that qualifier."

### C2 — `actions/checkout@v4` and `actions/setup-python@v5` are Node 20 majors after the runners dropped Node 20
Severity: C
Location: design.md § The workflow (AC-8.1 to AC-8.7)
Defect: GitHub: "Beginning on June 16th, 2026, runners will begin using Node24 by default", and the runner is
  upgraded to "remove Node20 on September 23rd, 2026"
  (https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/). `checkout@v4` and
  `setup-python@v5` declare `using: node20` in their `action.yml`; `checkout@v5` and `setup-python@v6` declare
  `using: node24`. The pins run today (`.github/workflows/ci.yml` uses the same ones), so this is the better-supported
  alternative, not a defect of the ask.
Proposed-edit: none in this change; moving both workflows to `actions/checkout@v5` and `actions/setup-python@v6`
  together is a residual for a later change.

### D1 — The SDK credential rules are cited to documentation they come from the SDK source
Severity: D
Location: design.md § Scenario: `contract_broken_credentials.py` (AC-7.4)
Defect: "The AWS SDK for JavaScript v3 docs give two rules here" — the empty-container-variable and
  empty-file-variable fallbacks are read from the SDK source (`@aws-sdk/credential-provider-node` `remoteProvider`,
  `@smithy/shared-ini-file-loader` `getConfigFilepath`), not from a documentation page.
Proposed-edit: Replace "The AWS SDK for JavaScript v3 docs give two rules here" with "The AWS SDK for JavaScript v3
  source gives two rules here (`remoteProvider` in `@aws-sdk/credential-provider-node`, `getConfigFilepath` in
  `@smithy/shared-ini-file-loader`)".

NOT-CLEAN (0 A, 1 B)
