# Framework-Update — answer or steer the framework update (Kiro)

Kiro counterpart of the Claude Code `/framework-update` command
(`clients/claude/commands/framework-update.md`). Installed to `.kiro/prompts/framework-update.md` and invoked in
Kiro CLI as **`/framework-update <subcommand>`** in V3 and **`@framework-update`** (status only) in the other CLI
engines. The Kiro IDE reaches the same body through the `framework-update.kiro.hook` `userTriggered` hook.

Run it from any session, whichever agent is active: the operator answers or steers the update from where they are,
one session already working an issue included.

---

Answer or steer this project's framework update: the operator's answer to an update issue's question, a hold on
every update, or the `update.mode` setting. The update issue (labelled `framework-update`, titled
`Framework update to <tag>`) is the one shared state: every answer is a label, a comment or a close on it, which every
machine's next update step reads from the forge, and the mode is the committed setting, changed by a settings PR.
Binding steering: `no-output-shortening` (read the script's whole output), `no-guessing` (report the line the script
printed, never what it should have done), `use-git-wrapper-scripts`, `use-venv`, and for the settings PR
`ci-owns-the-test-suite` and `keep-git-clean`. Never modify anything under `.claude/`.

**The subcommand.** `$ARGUMENTS` names the subcommand, empty meaning `status`; each runs one verb of
`python scripts/framework_update_issue.py` from the project root with the venv active, an issue number given as `12`
or `#12` being passed as `12`:

- `status`, or nothing → `python scripts/framework_update_issue.py status`: one line naming the mode at the trunk, the
  hold, the open update issue (waiting for approval, needs the operator, or ready; claimed or unclaimed) and this
  clone's record.
- `approve [N]` → `python scripts/framework_update_issue.py approve [N]`: comments the approval on N, then removes
  `framework-update-awaiting-approval` and `framework-update-needs-operator` from it, so the next free worker takes it
  on the branch `framework-update-<tag>`. Without N it acts on the lowest-numbered open update issue carrying either
  label.
- `skip [N]` → `python scripts/framework_update_issue.py skip [N]`: closes the open update PRs of
  `framework-update-<tag>`, deletes that branch, comments the skip on N and closes N; the release is not applied here,
  and a newer release opens a new update issue. Without N it acts on the lowest-numbered open update issue.
- `hold` → `python scripts/framework_update_issue.py hold`: puts `framework-update-hold` on the open update issue, or
  opens the issue `Framework updates held` carrying it; while a hold is on, no machine takes or merges an update.
- `release` → `python scripts/framework_update_issue.py release`: closes `Framework updates held` and takes the hold
  label off every other issue carrying it.
- `mode auto`, `mode ask` or `mode off` → `python scripts/framework_update_issue.py mode auto|ask|off` with the value
  given: opens a settings PR that sets `update.mode` in `config/framework.json`; it takes effect when that PR merges,
  because every update step reads the mode at the trunk.

**With no subcommand** (nothing was given, or the placeholder stands there unreplaced, as the `@` form on the engines
that interpolate none and the IDE hook leave it) the prompt runs status and lists the subcommands above, one line
each, for the operator to name in the next message. Every subcommand acts in every mode: an answer or a hold is
never refused because of `update.mode`. Any other argument, `fail` among them, is no subcommand: run nothing and
print the usage `[status | approve [N] | skip [N] | hold | release | mode auto|ask|off]`.

**`mode auto` also approves.** `mode auto` runs `mode auto` and, when it exits 0, `approve` without N, which also
re-admits an update that needs the operator; its no-update-issue status is no failure, so the question's third answer
approves the waiting release. `mode ask` and `mode off` run `mode` alone.

**What the status means.** Print the line the script wrote to standard output verbatim, then one sentence saying what
its exit status means:

- `0`: done as the line says. `approve`: approved, or nothing was waiting; `skip`: skipped; `hold`: a hold is on, the
  line naming its issue; `release`: released, or there was no hold; `status`: the line is the answer; `mode`: a
  settings PR opened (drive it, below), or `update.mode` already has that value at the trunk and nothing changed.
- `12` (`approve`, `skip`): another update step of this clone holds the lock, and nothing was done. Run it again once;
  busy again, report the line and do nothing more.
- `18` (`approve`, `skip`): N is not an open update issue, or without N none qualifies; nothing was written.
- `14`: no wrapper stands beside the script; nothing was done.
- `1`: a wrapper call, git, the settings or a record write failed; quote the error the script logged.
- `2`: the script's own usage check refused the arguments; quote it.

**The settings PR.** After `mode` prints a settings PR, the prompt drives it as the orchestrator's PR section steps 5
and 6 and QUEUE drive a PR (`.kiro/agents/issue-work-orchestrator.md`, `.kiro/docs/delivery.md`): its CI awaited with
the wrapper's bounded foreground wait, a red run fixed in one pass in a worktree of that branch (removed, with its
local branch, once its fix is pushed), then merge or enqueue per `python scripts/framework_settings.py get
delivery.merge`, the branch deleted after the landing. The wrapper is `python scripts/<wrapper>.py`:
`scripts/gitlab_wrapper.py` where `python scripts/framework_settings.py get delivery.host` prints `gitlab`, else
`scripts/github_wrapper.py`; the remote is the one `get delivery.remote` prints.

1. Read the PR number P and the branch B from the line `settings PR #<P>: update.mode <m> on <B>; it takes effect
   when it merges`.
2. The CI: the head's full SHA from `git ls-remote <remote> refs/heads/<B>`, the run's id from `ci runs --sha <sha>`,
   then `wait-run <id> --timeout-seconds 540` (GitLab `pipeline wait <id> --timeout-seconds 540`) in the foreground,
   re-issued while it exits 11; never a `sleep`, never a background task. Read the verdict with `get-pr-checks <P>`
   (GitLab `mr checks <P>`).
3. A red run: read the complete log of every job that did not succeed (`get-logs <run_id> --failed-only`, GitLab
   `pipeline log`, with `ci grep <pattern> <run_id> --failed-only` beside that read) and list every failure before
   changing anything. Then `git fetch <remote> --prune --no-auto-gc`, `git worktree add -b <B> .kiro/worktrees/<B>
   <remote>/<B>`, fix every cause there, commit, push once (`git -C .kiro/worktrees/<B> push <remote> <B>`, never
   `--no-verify`), remove the worktree (`git worktree remove .kiro/worktrees/<B>`) and its local branch
   (`git branch -D <B>`), and wait for the new run as in item 2.
4. Green, `delivery.merge` `direct`: `approve-pr <P>` then `merge-pr <P>` (GitLab `mr approve <P>` then
   `mr merge <P>`); where branch protection forbids self-approval, quote the refusal and leave the PR to its approver.
   Green, `steward`: `enqueue-pr <P>` (exit 4 prints why the queue refuses it: fix that, never work around it), then
   `wait-landed <P> --timeout-seconds 540` in the foreground, re-issued while it exits 11; exit 10 prints why the PR
   came back: fix every cause in one pass as in item 3, wait for its CI, enqueue again and wait again. After 3 returns,
   or 3 hours without a landing, stop waiting and report PR #<P> and the last `wait-landed` line to the operator.
5. Landed: delete the remote branch with `delete-remote-branch <B>` (GitLab `delete-branch <B>`) unless the host's
   delete-on-merge removed it, then run `python scripts/framework_update_issue.py status` once and print its line,
   which reads the mode at the trunk.

**Rolling back an applied release.** A rollback is no subcommand. Work in a worktree on a new branch
`framework-update-<YYYYMMDD>` based on the remote trunk, and there run
`python scripts/framework_install.py rollback --merge <merge commit>` with the merge commit of the update that
installed the lock's release. It reverts that merge in one local commit that also records the rolled-back tag as held
in the lock (`held_releases` in `config/framework-lock.json`), and it never pushes. Status 0 prints
`rolled back <tag> on <branch> at <commit>`; 22 is a refusal, `HEAD` and the working tree left as they were, and 1 a
failure; for either, quote the reason the script logged. Then push the branch once, open its PR through the wrapper
and drive it as **The settings PR.** items 2 to 5 drive one. An update merged by squash or by rebase has no merge
commit to revert: run `framework_install.py plan --release <previous> --rollback`, `<previous>` being the release it
replaced, then `framework_install.py apply --release <previous> --rollback`, merge each path `plan` names
`changed since install` as `prompts/update.txt` step 5 merges one, write the markers as step 7 writes them, commit,
and drive the PR the same way. While a release is held, `framework_update_check.py` answers `held` for
it and `framework_update_issue.py file` opens no update issue for it; a newer release ends the hold, as does a PR that
deletes the tag from `held_releases`. A release older than the one that ships the hold reads no hold: after rolling
back to one, run `skip` on the update issue that `file` opens for the rolled-back tag.

**What this prompt never does.** It never takes or applies an update: the orchestrator's UPDATE section does, in the
session that takes the update issue, and `fail` is that run's verb, not offered here. It never asks the operator
anything, because it is the operator's answer; listing the subcommands when none was given is no question.

**Known limits.** github.com's list of the issues carrying a label can leave a just-changed issue out for a while, so
another machine's next update step can lag a `hold` or a `release`; `status` run there shows what its list reads.
Under the merge steward the hold is read before the enqueue only: an update PR already queued is stopped with
`dequeue-pr <P> --reason-file <path>` (the reason written with your `write` tool to a file under `tmp/`, as
`.kiro/docs/wrapper-text.md` says) or the steward's hold label
(`python scripts/framework_settings.py get delivery.steward.hold_label`).

**Output** — the script's line verbatim and the sentence of what its status means; after a settings PR, also its
landing (`landed <sha>`) and the `status` line, or why it has not landed.
