# Security review — design iteration 01 — issue #92

### SE1-1 — The printed fast-forward names the trunk by a short name that a tag of the same name overrides
Severity: A
Location: design.md § D5 (the printed command); § D6 (FOLLOW, closing paragraph on `test_stop_gates.py`); § D10 (the `keep-git-clean.md`, `setup-kiro.txt` 8.29 and both Remote Sync 1b rows); § End-to-end check, scenario 1; § Correctness Properties, AC-2.4/AC-2.5
Defect: D3 checks ancestry and the touched paths against `refs/remotes/<stale.ref>`, but D5 prints `merge --ff-only <stale.ref>` (`origin/main`). Git resolves that short name with `refs/tags/origin/main` ahead of `refs/remotes/origin/main` (git-scm.com `gitrevisions`, rules 3 and 5, "the first match"). A plain `git fetch origin` (orchestrator Remote Sync, `--prune --no-auto-gc`, no `--no-tags`) also fetches "any tag that points into the histories being fetched" (git-scm.com `git-fetch`). So a collaborator who may push a branch and a tag, but not `main`, can push a commit on top of the trunk plus a lightweight tag `origin/main`. At the next release, FOLLOW is computed on the real trunk, the agent runs the printed command, and the checkout fast-forwards to the unreviewed commit. Its `.claude/hooks` then run at the next hook event on every machine that follows. The agent-run commands of D10 (`merge-base --is-ancestor HEAD origin/<main>`, `diff --quiet HEAD origin/<main>`, `merge --ff-only <remote>/<main>`) resolve the same short name the same way.
Material-because: security — FOLLOW lets a commit that never reached the protected trunk run as the hooks of every machine that follows. D5's argument that the command "refuses and changes nothing" holds only for the ref the verdict checked.
Proposed-edit:
- D5: replace "The printed command is `git -C "<project_dir>" merge --ff-only <stale.ref>`." with "The printed command is `git -C "<project_dir>" merge --ff-only refs/remotes/<stale.ref>`. That is the full name D3 checked, so no tag or local branch with the short name can stand in for it (git-scm.com `gitrevisions`: `refs/tags/<refname>` matches before `refs/remotes/<refname>`)."
- D6 closing paragraph: replace "and the text `merge --ff-only origin/main`" with "and the text `merge --ff-only refs/remotes/origin/main`. The one assertion in `test_freshness_stale_framework_not_yet_told_blocks` that names the old text is restated to the new one, because this spec changes that behaviour."
- End-to-end check, scenario 1: expect the exact line `git -C "<machine>" merge --ff-only refs/remotes/origin/main`.
- D10 rows and the Correctness Properties AC-2.4/AC-2.5 bullet: name the trunk `refs/remotes/origin/<main>` (Kiro rows the same) in every `merge-base --is-ancestor`, `diff --quiet` and `merge --ff-only` command.
- Side effect: the printed ref then always starts with `refs/` and can never start with `-`.

### SE1-2 — Security Considerations does not state the trust the FOLLOW verdict places in every fetched trunk
Severity: C
Location: design.md § Security Considerations, "Untrusted text"
Defect: The section lists working-tree paths and registry run ids as printed text. It omits the trunk-authored text that is also printed: the trunk ref's branch name (unquoted in the command, a known Residual) and the first line of the trunk's `CONTRACT_VERSION`. That line is printed raw in the session-start head, in the loop-gate head `FRAMEWORK REVISION <key>`, and in the `AWAITING_USER: ... framework <key>` line the agent is told to write. The section also omits the premise that makes all of this acceptable. `framework_stale` scans every remote, and FOLLOW runs that remote's trunk hooks at the next event, so each fetched remote's trunk is trusted as a release channel.
Proposed-edit: after the "Untrusted text" bullet, add "**Trust.** Every fetched remote's trunk is a release channel: following it runs its hooks. Its branch name and its `CONTRACT_VERSION` line are therefore printed as the release's own text. Only the marker's tag is filtered, by `RELEASE_TAG_RE`, before it reaches a command."

### SE1-3 — `RELEASE_TAG_RE` accepts non-ASCII digits
Severity: C
Location: design.md § D1, `RELEASE_TAG_RE`
Defect: In a `str` pattern, `\d` matches every Unicode decimal digit, and only `[0-9]` under `re.ASCII` (Python `re` docs, `\d`). The tag is the one trunk string that D6 places into an agent-run command (`issue search "Framework update to <tag>"`). It is also the ack key, and `_safe_token` maps every non-ASCII character to `_`, so two distinct non-ASCII tags would share one `framework-ack-` file.
Proposed-edit: `RELEASE_TAG_RE = re.compile(r"^v(\d{4})\.(\d{2})\.(\d{2})(?:\.(\d+))?$", re.ASCII)`.

### SE1-4 — The update-issue report's audience is not stated
Severity: C
Location: design.md § Security Considerations, "The host name"; § D6 BLOCKED/DIVERGED; requirements.md AC-4.4
Defect: The comment publishes `socket.gethostname()` and, for BLOCKED, local path names. On a public project, everyone can read them. Also, before the update issue exists, anyone can open an issue with that exact title and comment on it. The agent reads those comments to look for its host and tag. "Goes on an issue of the project's own forge" names neither fact.
Proposed-edit: replace the bullet with "**The host name** and, for BLOCKED, the named paths go on an issue of the project's own forge. Everyone who can read its issues can read them, and on a public project that is everyone. The agent reads that issue's comments only to find its own host and tag."

## Residuals

- C: the same short-name resolution affects `origin/<main>` uses outside this change. One example is the landing check `merge-base --is-ancestor <merge-sha> origin/<main>` in `clients/claude/agents/issue-work-orchestrator.md`, which a tag `origin/main` could make read as landed. This is a findings-ledger row, not part of this change.

NOT-CLEAN (1 A, 0 B)
