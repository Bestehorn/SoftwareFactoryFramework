# Templates

Skeleton files referenced by `prompts/setup-kiro.txt` and
`prompts/setup-claude.txt` (the templates are assistant-agnostic and
shared by both). Each template is a minimum viable starting point; the
agent copies it into the target project (renaming `*.template` to the
final filename) and then extends or adapts it as the project evolves.

The Python the prompts install is not here: it lives in [`src/payload/`](../src/payload/),
laid out exactly like the target project (so its path there IS its path in the project),
where it is linted and tested before any project receives it. It is listed in the second
table. `docs/` holds the one document shipped verbatim ([`docs/README.md`](docs/README.md)).

| Template | Target path in project | When to use |
|---|---|---|
| `config/aws_accounts.json.template` | `config/aws_accounts.json.template` | Always (any project that talks to AWS) |
| `githooks/pre-commit` | `.githooks/pre-commit` | Always (tracked hook: lint + security, no tests) |
| `githooks/pre-push` | `.githooks/pre-push` | Always (tracked hook: type check; suite only during a declared CI outage) |
| `pre-commit-config.yaml.template` | `.pre-commit-config.yaml` | Always |
| `config/framework.json.template` | `config/framework.json` | Always |
| `framework-entries/settings.json.template` | `.claude/settings.json` (its framework entries; the file stays the project's) | Always, read by the installer and never copied (the `structured` member of `src/payload/scripts/framework_installer/layout.json` names it): the `Bash(...)` allow and `Read(...)` deny rules of `prompts/setup-claude.txt` Part 5.1, and the `hooks` member of `hooks.registration_block()` of `src/hooks/`. An update adds the entries a copy lacks and keeps every project entry |
| `framework-entries/CLAUDE.md.template` | `CLAUDE.md` (its framework sections; the file stays the project's) | Always, read by the installer and never copied: the `## Always` and `## Fleet conventions (all agents and the main session)` sections of the `CLAUDE.md` template in `prompts/setup-claude.txt` Part 8.1. An update adds the sections a copy lacks and keeps the project's preamble and sections |
| `framework-entries/gitignore.template` | `.gitignore` (its framework lines; the file stays the project's) | Always, read by the installer and never copied: the entry lines of `prompts/setup-claude.txt` PART 3, less the old GitLab settings file's line, which stays a project entry. An update adds the lines a copy lacks and keeps every project line |
| `ci/github-merge-steward.yml.template` | `.github/workflows/merge-steward.yml` | GitHub + steward (the tick, started by dispatches only — no `workflow_run`, which a GITHUB_TOKEN-started train can never fire; a weak 30-minute schedule as the safety net; never cancelled) |
| `ci/github-steward-wake.yml.template` | a job appended to the project's CI workflow | GitHub + steward (`steward-wake`: when a train's CI is done, it dispatches the steward with the run's GITHUB_TOKEN — the one event that token may start) |
| `ci/github-deploy.yml.template` | `.github/workflows/deploy.yml` (or merged into the existing deploy) | GitHub + steward or watcher (the deploy job's FIRST step admits only the trunk's tip, read from the event file and checked from the default branch, so a re-run of that job alone checks again — no `env:` maps; one deploy per environment at a time, `cancel-in-progress: false`, the newest pending deploy supersedes; the verdict job last). Under the steward its ADMISSION must accept the steward's dispatch: a trunk push by `GITHUB_TOKEN` starts no workflow |
| `ci/gitlab-delivery.gitlab-ci.yml.template` | merged into `.gitlab-ci.yml` | GitLab + steward or watcher (the tick job in a REAL stage — GitLab runs no pipeline made only of `.pre`/`.post` jobs; the `.not-on-tick` rule as `!reference` or anchor, since a job's own `rules:` replaces an `extends`ed list; train pipelines, deploy supersession, the verdict job) |
| `docs/codebuild-ci-backup-mechanism.md` | `docs/codebuild-ci-backup-mechanism.md` | Always, copied verbatim (how to build the CI fallback onto CodeBuild-hosted runners; see [`docs/README.md`](docs/README.md)) |

| Shipped Python: path under `src/payload/` = path in the project | When to use |
|---|---|
| `src/aws_config.py` | Always (any project that talks to AWS) |
| `scripts/run_tests.py` | Always (the ONE test invocation: bounded workers, no fail-fast; holds a host-wide suite slot for any run wider than named files) |
| `scripts/suite_semaphore.py` | Always (the host-wide cap on concurrent suites: `max(1, cores // 4)` slots per user, OS file locks the kernel releases on exit; `run_tests.py` takes a slot, a synth or `npm test` runs under `python scripts/suite_semaphore.py run -- <cmd>`; `selftest` proves it on the host) |
| `scripts/run_checks.py` | Always (runs every check, reports every failure; CI calls this) |
| `scripts/ci_outage_mode.py` | Always (declares/clears the CI-outage marker the pre-push hook reads) |
| `scripts/setup_hooks.py` | Always (ENABLES the git hooks per clone: in a committed install it points the local `core.hooksPath` at the tracked `.githooks`; in a no-commit install `python scripts/setup_hooks.py --hook-source <staging>/templates/githooks` copies the hook program into `<git common dir>/framework-hooks/` with its mirror copies, records the value it replaced in the chain record `framework-hooks-chain.json`, and points the local `core.hooksPath` at that absolute directory; in either mode it records the Python command the git hooks start with, the first of `python` and `python3` that runs Python 3.9 or later, in the local `framework.gitHookCommand`, which both hook files' two-line `#!/bin/sh` header starts, and copies `.git/config` aside before each write, restoring it when a write damages the file; `framework_install.py install` and `apply` (committed only), the setup prompts' Part 2.3, `prompts/update.txt` step 3 and the session-start gate run it) |
| `scripts/framework_settings.py` | Always (the settings accessor; the hooks, the wrappers and the steward read through it) |
| `scripts/install_mode.py` | Always (the install-mode record's reader, the no-commit path's local writes and the companion commands `companion bind`, `companion show` and `companion commit`, setup-claude's Rules 6, 8 and 9 and setup-kiro's Rules 7 and 8) |
| `scripts/github_wrapper.py` | GitHub-hosted projects (includes the REQUIRED blocking `wait-run`, and `enqueue-pr` / `dequeue-pr` / `queue-status` delegating to the merge steward) |
| `scripts/gitlab_wrapper.py` | GitLab-hosted projects (includes the REQUIRED blocking `pipeline wait`, and the same three queue subcommands) |
| `test/test_instruction_corpus_budget.py` | Always (caps the always-loaded corpus and the memory docs; the mechanical half of the token budget) |
| `scripts/memory_compile.py` | Always (report budgets; archive aged ledger rows and lessons; drop the exact duplicate rows a `union` merge can carry; move incident text out of rules — run by `/compile-memory`) |
| `scripts/reap_agent_temp.py` | Always (bounded removal of the session-scoped temp and of known agent-tooling residue in the shared OS temp; `/close-session` runs it) |
| `test/test_reap_agent_temp.py` | With the reaper |
| `scripts/merge_steward.py` | With the delivery settings (the merge queue, the train builder and the post-deploy verdict; run by CI; an agent session runs `enqueue` / `dequeue` / `status` / `wait-landed` / `check-handoff` / `check-landed` through the wrapper's delivery verbs, and `check-pr` only as `python scripts/merge_steward.py check-pr <pr>`) |
| `test/test_merge_steward.py` | With the steward (drives it against a real bare git origin and a fake host) |
| `test/test_wrapper_delivery.py` | With the steward (pins the wrapper's delivery verbs: the token on stdin, the exit code passed through, an archive host refusing) |

Git hooks pattern: in a committed install the hooks themselves are TRACKED
files under the project's `.githooks/` directory (copied from
`templates/githooks/`), so they are committed and shared with every
clone. `templates/githooks/` holds the Python hook program: `pre-commit`
and `pre-push` are the same
file, which takes its stage from its own name and runs the framework
root's venv tools. The setup step, `scripts/setup_hooks.py` (from
`src/payload/scripts/`), points `core.hooksPath` at `.githooks` once per
clone (overriding any system-level hooks dir such as git-defender) and,
outside Windows, ensures the hooks are executable. In either install mode
it also records the Python command the git hooks start with, the first of
`python` and `python3` that runs Python 3.9 or later, in the local
`framework.gitHookCommand`, which both hook files' two-line `#!/bin/sh`
header starts (`python` where nothing is recorded), and copies
`.git/config` aside before each write, restoring it when a write damages
the file.
`framework_install.py install` and `apply` run it after their last
write, the setup prompts run it in Part 2.3, `prompts/update.txt` runs
the staged copy in step 3, and the session-start gate repairs a clone
whose value does not resolve to `.githooks`. The setup prompt also
MIGRATES any pre-existing customized `.git/hooks/*` into the tracked
`.githooks/`.

In a no-commit install nothing of this is committed or written in the work
tree. From the target's top, `python scripts/setup_hooks.py --hook-source
<staging>/templates/githooks` copies both files into
`<git common dir>/framework-hooks/`, which every worktree of the clone
shares, plus a mirror copy of `pre-commit` under each other hook name (such
as `commit-msg`) that the target's own hook directory holds. It records the
`core.hooksPath` value it replaced, with its scope, in the chain record
`<git common dir>/framework-hooks-chain.json`, then points the local
`core.hooksPath` at the absolute framework hook directory. Each framework
hook first chains to the target's own hook of its name, in the recorded
value's directory, else `.git/hooks`, with git's arguments and input, and
fails with that hook's status. A commit runs nothing else. A push then runs
the full checks, `scripts/run_checks.py --group lint --group types --group
security` and then `scripts/run_tests.py`, as a local run: stage 1, until
the companion CI of #175 runs them. The session-start gate replaces and
chains a value that no longer names the framework hook directory (a husky
`prepare` rewrite, say) and adds the mirror copies it lacks.

## Where checks run (the contract these templates implement)

| Boundary | What runs | Cost |
|---|---|---|
| `pre-commit` hook | ruff lint, ruff-format, bandit (staged), secret scan | < 2 s |
| `pre-push` hook | mypy | seconds |
| `pre-push` hook, **CI-outage marker declared** | mypy + full suite, bounded workers | the exception |
| `pre-commit` hook (and every mirrored commit hook), **no-commit install** | only the target's own hook of that name; no framework check | the target's hook |
| `pre-push` hook, **no-commit install** | the target's own `pre-push`, then the full checks EVERY time: `run_checks.py --group lint --group types --group security`, then `run_tests.py`, bounded workers (a local run: stage 1, until the companion CI of #175) | the full checks, on every push |
| CI | every check + the full suite, **no fail-fast**, all failures reported together | authoritative |
| local, on demand | `scripts/run_tests.py` on the affected tests; `run_checks.py` for everything | your call |

In a committed install both git hooks run whole pre-commit *stages* rather than
named hook ids, so `.pre-commit-config.yaml`'s `stages:` fields decide what runs
when and adding a check needs no hook edit; a no-commit install has no such file,
and its push reads no CI-outage marker. The test suite is never a precondition for a commit;
`scripts/run_checks.py` is the same command CI runs, which is what keeps a local
pipeline run from drifting away from the real one during an outage.

The rule these templates implement is
`clients/claude/rules/ci-owns-the-test-suite.md` (Kiro steering 8.34 in
`prompts/setup-kiro.txt`). It records the three measured failures that made
the split necessary — hour-long commits, a host made unusable by `pytest -n auto`
across concurrent worktrees, and one CI run per failure — so read it before
"simplifying" any of this back.

## The memory budget (what the two newest templates implement)

Every byte of `CLAUDE.md` plus the unscoped `.claude/rules/*.md` is read into every model
call. Measured on three production projects, that corpus tripled after installation because
each incident appended a narrative to a rule, and the mandatory pre-work documents reached
1.7 MB. `test_instruction_corpus_budget.py` caps the corpus at 100,000 bytes, any single rule
at 12,000, the `paths:`-scoped rules at 45,000 in total, `docs/forLLMConsumption.md` and
`docs/lessons-learned.md` at 40,000 each and the active `docs/findings-ledger.md` at 60,000,
and fails on a rule that carries dated incident headings. `memory_compile.py` is the
mechanical half of the repair: it reports, archives ledger rows and lessons older than six
weeks to `docs/archive/` (verbatim, still in git), and moves dated incident sections out of
the rules. The judgment half — promote a finding to an issue, turn a lesson into a test — is
the `/compile-memory` command (`clients/claude/commands/compile-memory.md`, Kiro:
`clients/kiro/prompts/compile-memory.md`).

## Delivery: the merge steward (what the newest templates implement)

With ten or more pull requests in flight, merging each one directly cancels the trunk run of the
merge before it and starves the deploy that only a green trunk tip may start (measured
2026-10-25: 29 of 34 trunk runs cancelled in one day, about three deploys a day, 4.7 h queued).
The steward replaces "every session merges" with ONE trunk writer: a session whose PR is green
enqueues it and hands off; the steward builds cumulative trains of the queued PRs, runs the full
CI on each train, fast-forwards the trunk to the longest green prefix — so the commit that lands
is exactly the commit that was tested — and drops only the culprit. Deploys never cancel each
other; the newest pending one supersedes, and the verdict job verifies every issue whose landing
the deployed commit CONTAINS (`git merge-base --is-ancestor`). The agent-facing contract is
`clients/common/docs/delivery.md`; the design and its quality invariants are in
`docs/reports/delivery-redesign-2026-10-26.md`. GitLab Premium projects can use native merge
trains instead of the steward's queue and keep the verdict job.

## Conventions

- Template filenames end in `.template`. The agent strips that suffix
  when copying. (Exception: files under `githooks/` are real hook files
  with no suffix — they are copied verbatim into `.githooks/`, and the
  agent records the executable bit in the index via
  `git update-index --chmod=+x`.)
- Templates may contain `{{PLACEHOLDER}}` markers. The agent must
  resolve every marker before writing the destination file.
- Templates are minimum viable — the agent extends them per project
  needs. The original templates in this directory are never modified.
