# Iteration 04 — VERIFY of the implemented diff

Security lane, issue #91, PR 151, head 42f3a5814206551015248d4dd16a0cab35c06791 against base
de87cc60dd4be099da0cbce332476021b7da3373 (`.claude/specs` excluded).

## Findings

### SE4-B1 — the update copies `config/gitlab.json` without naming a method, and the rules push it through Read and Write, which puts the GitLab token into the agent's context
Severity: B
Location: prompts/update.txt § "Settings: config/framework.json (issue 91)" item 1 ("is copied into the worktree,
where it is gitignored too"), and step 5's first clause ("First copy `config/gitlab.json` …")
Defect: The new step tells the update agent to copy the main checkout's `config/gitlab.json` into the update
worktree. That file holds the plaintext token. The step never says how to copy it.
- The always-loaded `native-tools-over-shell.md` self-check says "Does this command only read, search or write a
  file? Then it is a Read, Grep, Glob, Write or Edit call". That sends a copy through Read and then Write.
- No deny rule covers `config/gitlab.json`. Design § Security Considerations says so. `setup-claude.txt` Part 5.1
  denies only `Read(./credentials/**)`, and the Kiro setup has no read deny at all.

Scenario: the update agent runs Read on `<main checkout>/config/gitlab.json`, then Write into the worktree. The
token is now in the model request, the session transcript and any compaction summary. Before this change no step
asked an agent to touch that file. The token stayed inside the wrappers, which never print it.
Material-because: security — the change adds an agent step that sends the GitLab token into chat and the transcript,
which `use-git-wrapper-scripts.md` forbids ("NEVER echo credential contents into chat, logs").
Proposed-edit:
- In item 1, replace "is copied into the worktree, where it is gitignored too." with "is copied into the worktree
  with one shell copy (`cp <main checkout>/config/gitlab.json config/gitlab.json`), never through the Read and
  Write tools, because it holds the token; there it is gitignored too."
- In step 5, replace "First copy `config/gitlab.json`" with "First copy `config/gitlab.json` with `cp` (never Read
  and Write: it holds the token)".

### SE4-C1 — the setup texts say the steward never reads a tracked token file, but nothing checks that for the token files
Severity: C
Location: prompts/setup-claude.txt Part 7.1 item 1 "The token."; prompts/setup-kiro.txt PART 7.5 "The token and the
host"
Defect: setup-claude.txt says the steward "reads the wrapper's token file, `credentials/github-pat.txt` or
`credentials/gitlab-pat.txt` — never a tracked file". setup-kiro.txt says it "never [reads] a token from a tracked
file". The code does not do that check:
- `merge_steward.read_token` asks git nothing about either token file.
- `framework_settings.gitlab_token` asks git nothing about the token file either. Only `config/gitlab.json` gets
  `git check-ignore` (`_refuse_unless_ignored`).

So if someone runs `git add -f credentials/gitlab-pat.txt`, the steward still reads that file. What keeps the token
files untracked is the `credentials/*` line in `.gitignore`, not the steward. Both texts also leave out the
`config/gitlab.json` source that still works for one release. The gap in `migrate` is already in § Residuals. This
finding is only about the wording.
Proposed-edit:
- setup-claude.txt: replace "— never a tracked file." with "— and, for one release, the `token` of
  `config/gitlab.json` only while git ignores that file."
- setup-kiro.txt: replace "and never a token from a tracked file" with "and, for one release, the `token` of
  `config/gitlab.json` only while git ignores that file".

## Verdict

NOT-READY

NOT-CLEAN (0 A, 1 B)
