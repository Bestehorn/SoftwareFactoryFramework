"""claim-before-worktree — PreToolUse(Bash) gate for the issue-work-orchestrator.

An agent must not create the per-issue worktree/branch for issue N until issue N is verifiably marked
in-progress on the tracker. When the command matches `git ... worktree add ... issue-<N>` (or `-b issue-<N>-slug`),
the gate runs the project's wrapper `issue claim-check <N>` (read-only): exit 3 = OPEN and UNCLAIMED -> block;
anything else -> allow. Fail-open by design: no issue number, no wrapper, no interpreter, or any wrapper error
allows, so the gate never wedges a session on infrastructure trouble.

The wrapper, the settings that choose it and the venv interpreter that runs it come from the framework root
(`Context.framework_root`, issue #182 design D5); the wrapper runs with the project directory as its working
directory, so it reads the project's own `origin`.

In a no-commit install (`hooklib.no_commit_install` of the project directory, issue #172 design C4) the session
makes no tracker claim, so the gate allows the worktree without running the wrapper and logs the allow naming the
mode. A malformed or a `committed` mode record reads as a committed install, and the claim check runs as before.
A no-commit clone whose record names a claims place (`hooklib.recorded_claims_place`, issue #191 design C5) is in
team mode: the gate runs the same one claim check as in a committed install, with the same verdicts.

A no-commit clone whose root record names the companion checkout (`install_mode.py companion bind`, issue #174) is in
companion mode (`hooklib.companion_mode`, issue #186 design C5): whatever claims place the mode record holds, the gate
runs the same one claim check with the wrapper of the framework root, the companion's copy, in the project directory,
and that wrapper sends the check to the companion's tracker. Exit 3 blocks, 0 allows, any other outcome allows with
the no-verdict note. A no-commit clone with no claims place and no companion bound is allowed without a wrapper call.
"""

from __future__ import annotations

import re
import subprocess  # nosec B404  # the project's own wrapper with a fixed argv, no shell

import hooklib as lib

HOOK = "claim-before-worktree"
EVENT = "pre-tool-use"  # the dispatcher runs this gate on this event
ORDER = 30  # framework gates 10..90; a project gate takes >100 (or <10 to run first)
SHELL_TOOLS = {"Bash", "shell", "execute_bash", "execute_cmd", "executeBash"}
TOOLS = SHELL_TOOLS  # PreToolUse only: the tool names this gate judges
UNCLAIMED_CODE = 3
DECISION_ALLOW = "ALLOW"
WORKTREE_ADD_RE = re.compile(r"git\s.*worktree\s+add")
ISSUE_RE = re.compile(r"issue-(\d+)", re.IGNORECASE)


def run(ctx: lib.Context) -> lib.Decision:
    """Block an issue's `git worktree add` while `claim-check` says the issue is open and unclaimed. In a no-commit
    install with no claims place and no companion bound the worktree is allowed with no wrapper run (issue #172 design
    C4); one that records a claims place is in team mode and runs the same claim check (issue #191 design C5); one in
    companion mode runs it too, whatever claims place is recorded, with the framework root's wrapper, the companion's
    copy, which sends it to the companion (issue #186 design C5)."""
    command = ctx.payload.command
    if not command or not WORKTREE_ADD_RE.search(command):
        return lib.allow()
    match = ISSUE_RE.search(command)
    if not match:
        return lib.allow()
    issue = match.group(1)

    project = ctx.project_dir
    if (
        lib.no_commit_install(project_dir=project)
        and lib.recorded_claims_place(project_dir=project) is None
        and not lib.companion_mode(project_dir=project, host=ctx.host)
    ):
        # No claim exists to check in a no-commit install without a claims place or a companion (issue #172 design
        # C4); one with a claims place is team mode (issue #191 design C5), and one in companion mode claims on the
        # companion (issue #186 design C5): both fall through to the claim check. `companion_mode` starts no process.
        ctx.log(hook=HOOK, decision=DECISION_ALLOW, detail=f"issue={issue} no-commit install: no tracker claim")
        return lib.allow()
    root = ctx.framework_root
    wrapper = lib.project_wrapper(project_dir=root)  # the queue host's wrapper first (the `delivery.host` setting)
    if wrapper is None:
        return lib.allow()
    interpreter = lib.python_interpreter(project_dir=root)
    if not interpreter:
        return lib.allow()

    try:
        completed = subprocess.run(  # nosec B603  # the project's own wrapper, fixed argv, no shell
            [interpreter, str(wrapper), "issue", "claim-check", issue],
            cwd=str(project),
            capture_output=True,
            text=True,
            timeout=25,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return _no_verdict(ctx, issue, f"claim-check could not run ({exc.__class__.__name__}: {exc})")
    said = (completed.stdout + completed.stderr).strip()
    if completed.returncode == 0:
        return lib.allow()
    if completed.returncode != UNCLAIMED_CODE:
        # Exit 2 is the wrapper's usage error — typically a wrapper that lacks the `issue claim-check`
        # subcommand; exit 1 an API error. Neither is a verdict, and allowing SILENTLY would hide a wrapper
        # that can never answer. The note rides on stderr (exit 0 routes it to the debug log) and the log.
        return _no_verdict(ctx, issue, f"claim-check exited {completed.returncode}: {said[:200]}")
    return lib.block(
        f"BLOCKED by {HOOK} hook: issue #{issue} is OPEN and NOT yet claimed in-progress on the tracker. Creating\n"
        "its worktree now risks duplicate work. Claim it FIRST with a single verified call:\n"
        f"    {interpreter} {wrapper} issue start {issue}\n"
        "(idempotent, fail-closed). If it is already claimed elsewhere, release your local lock and select\n"
        f"another issue. claim-check said:\n{said}"
    )


def _no_verdict(ctx: lib.Context, issue: str, detail: str) -> lib.Decision:
    ctx.log(HOOK, "NO_VERDICT", f"issue={issue} {detail}")
    return lib.allow(
        stderr=(
            f"{HOOK}: no verdict for issue #{issue} — {detail}. Allowing the worktree; the claim is NOT verified. "
            "Give the wrapper a working `issue claim-check` subcommand so this gate can decide.\n"
        )
    )
