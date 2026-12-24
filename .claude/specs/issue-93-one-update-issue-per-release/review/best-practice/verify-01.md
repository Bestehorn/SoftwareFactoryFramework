# Best-practice review — issue #93, implementation verify 1

No documentation MCP server covers git, GitHub, GitLab, CommonMark or the Python standard library. The sources are
the official pages (fetched 2026-12-24), the repository's forge reference `docs/api-reference/`, and probes with git
2.53.0.windows.1 against throwaway repositories under `tmp/issue-93-bpv/`, since deleted. Subject: `git diff
37995cd..073e2c3 -- src test`.

## The choices checked (they conform)

- Push: `--porcelain` with `--force-with-lease=<ref>:` (create) or `:<X>` (takeover), a SHA source onto a full
  `refs/heads/` destination. The flag is read from standard output by ref name. A push counts as accepted only on
  exit 0 with `*` (create) or ` `/`=` (takeover). Probe: absent branch `*` `[new branch]`, exit 0; another commit
  onto it `!` `[rejected] (stale info)`, exit 1.
- `ls-remote --exit-code <remote> refs/heads/<b>`: 2 means absent. Tips are kept only on an exact ref name, because a
  pattern matches a ref's tail (git-ls-remote). Then `fetch --no-auto-gc <remote> refs/heads/<b>` runs before
  `merge-base --is-ancestor`, whose exits map 0, 1 and other (git-merge-base). The ancestry test runs before the
  claim (DL-023), so a git error leaves no claim to release.
- Trunk: `fetch --no-auto-gc <remote> <trunk>` moved the tracking ref (probe: `30bffa6..3f5489e main -> origin/main`;
  git-fetch "CONFIGURED REMOTE-TRACKING BRANCHES"). `ls-tree -z --name-only <ref> -- <paths>` listed
  `.claude/FRAMEWORK_COMMIT` without `-r`, and printed nothing (exit 0) for an absent `.kiro/` marker. `-z` turns off
  path quoting. `git show <ref>:<path>` of a blob "shows the plain contents" (git-show).
- Notes: `CREDENTIAL_FREE_OPTIONS` is exactly `-c credential.helper= -c core.askPass=` (`LISTING_OPTIONS[1:5]`).
  `--git-dir=<bare> fetch --no-auto-gc --depth=1 --no-tags <url> refs/tags/<t>:refs/tags/<t> ...` fetched both
  annotated tags (exit 0). `for-each-ref --format=%00%(refname)%00%(contents)` gave NUL-separated names and messages
  ("%00 interpolates to \0 (NUL)", git-for-each-ref). This repository's release tags are unsigned
  (`%(contents:signature)` is empty for each), so `%(contents)` holds only the message.
- GitHub verbs: `issues/list-for-repo` with `state` open/closed/all, `labels` and `per_page` 100, paged by `Link`,
  with `pull_request` entries dropped (rest/issues.md "List repository issues"). `pulls/list` with `head`
  `<owner>:<branch>`. `create-label`, then `get-label`, where 404 means absent; the colour goes without `#`. The
  `Duplicate of #<N>` comment is GitHub's documented marking: "type 'Duplicate of' followed by an issue or pull
  request number in the body of a new comment" (docs.github.com/en/issues/tracking-your-work-with-issues/
  administering-issues/marking-issues-or-pull-requests-as-a-duplicate).
- GitLab verbs: `list-project-merge-requests` takes `source_branch` and `state`. The API defaults `state` to `all`;
  the verb sends `opened` (rest/ai-coding.md). `label create` reads the label back with `retrieve-a-project-label` by
  name, and the colour goes with `#`. `call`'s `-f` splits at the first `=` (`call.py`), so a body holding `=` arrives
  whole.
- Encoding: both wrappers reconfigure their streams to UTF-8 and read the `--body-file` bytes as UTF-8. The script
  writes and decodes UTF-8 to match.
- Fences: `max(3, longest backtick run + 1)` backticks, per CommonMark 0.31.2 section 4.5 (passed at design
  iteration 2).
- Python 3.9: `subprocess.run` with `capture_output`, `encoding`, `errors` and `timeout`; `TemporaryDirectory(prefix)`;
  `TemporaryFile` as a child's stream; `contextlib.nullcontext(enter_result)`; `add_subparsers(dest, required=True)`;
  `sys._xoptions` for `-X` (docs.python.org/3/using/cmdline.html). Every keyword call names a parameter that is
  positional-or-keyword in 3.9. `CompletedProcess[str]` and `_SubParsersAction[...]` appear only in postponed
  annotations. No 3.9 interpreter is installed here; the green capture ran on win32 CPython 3.14.2.

### C1 — The take push runs the clone's pre-push hook inside the 60-second git bound
Severity: C
Location: src/payload/scripts/framework_update_issue.py § `Taking._pushed`, `GitRunner._started`; design.md § D2
  `GitRunner`, § D6 step 7
Defect: `git push` runs the pre-push hook unless `--no-verify` is given: "The default is `--verify`, giving the hook
  a chance to prevent the push" (git-scm.com/docs/git-push). The shipped `templates/githooks/pre-push` runs the
  pre-push stage (mypy, `--all-files`). While CI-outage mode is declared, it also runs the full suite through
  `scripts/run_tests.py`. `GitRunner` bounds the push at `framework_settings.GIT_TIMEOUT_SECONDS` (60). When that
  bound expires, `subprocess.run` kills only git: "If the timeout expires, the child process will be killed and waited
  for" (docs.python.org/3/library/subprocess.html). The hook's suite keeps running.
Material-because: wrong-behaviour in one declared mode. Under CI-outage mode, every `take` times out, releases its
  claim and exits 16, so AC-3.1 and AC-3.5 never hold. Each attempt also leaves a suite holding a host-wide slot (a
  subset suite took 321.53 s in evidence/green/wave-2.txt). The forge suites' clones configure no `core.hooksPath`,
  so the end-to-end check never reaches the hook.
Proposed-edit: none inside this change. `--no-verify` is forbidden by `ci-owns-the-test-suite.md`, and refusing a
  `take` under a declared outage would be a new mechanism. Recorded under Residuals for a decision.

## Residuals

- C1: decide whether a `take` push may skip the pre-push hook, or whether `take` answers "not taken" while
  `ci-outage-mode` is declared. The commit pushed is the trunk tip or the dead holder's own tip, and both are already
  on the remote. Either option needs the operator's decision, not this change.

CLEAN: 0 A, 0 B.

Verdict: READY
