# Q&A log — issue #209

The interview was skipped: the prompt was derived from issue #209 by the issue-work-orchestrator (autonomous run 1aba3b99). Any question that comes up goes on the issue and is recorded here verbatim.

## Q001 — 2026-12-30T14:06:56Z — posted on #209 as comment 8223423651

> Question for the operator: which interpreter name should the Python git hooks start with?
>
> A hook file names its interpreter in its first line, and no single name works on every machine. On this machine `python` is Python 3.14.2, while `python3` is the Microsoft Store alias, which prints "Python was not found". Git for Windows starts a hook through its own `env`, which looks the name up on PATH. Git config hooks with an absolute interpreter path need Git 2.54; this machine has 2.53.
>
> 1. `python` (recommended). It works here, on Windows Python installs and in CI. A Linux or Mac machine without a `python` command fails at commit, and the new session-start check reports that before any work starts.
> 2. `python3`. It works on every Linux and Mac. On this Windows machine every commit fails until a real `python3` is installed.
> 3. Keep a two-line shell starter that tries both. It works everywhere, but it keeps a shell script, which this issue asks to remove.
>
> Meanwhile the spec is written with option 1. The choice changes only the first line of each hook and the check's wording.
>
> The other open questions are decided from evidence, and the spec records each decision:
> - **The session-start check repairs the setting with `git config`.** Git serializes config writes behind `config.lock`. The truncated-config reports found online followed crashes, not concurrent git writes. If the write fails, the check prints the setup command instead.
> - **No-commit installs are skipped**, because #179 owns their hooks.
> - **No chaining to a system hooks tool.** A local `core.hooksPath` already overrides one today, so this is recorded as a residual.

Answer: pending.
