# Releasing the framework

A release of the framework is an annotated tag `vYYYY.MM.DD` or `vYYYY.MM.DD.N` on a commit of `main`. The tag's
message is the release's notes, in the fixed shape below. Pushing the tag starts `.github/workflows/release.yml`,
which runs `python scripts/framework_release.py publish`: it checks the tag and publishes a GitHub release whose body
is the tag's message. Projects read the tag, not the release: their update issue quotes the message of each release
it crosses and shows the target's contract line, computed from git. Design:
`.claude/specs/issue-173-release-workflow-notes/design.md` (D1 the notes, D6 the checks, D9 the workflow, D11 this
procedure).

This page is the maintainer's procedure. Run every command in Git Bash, from the root of a clone of this repository,
with the project venv active (`source venv/Scripts/activate`). Not in Windows PowerShell 5.1: its `>` is
"functionally equivalent to piping to `Out-File`", whose default encoding "Uses UTF-16 with the little-endian byte
order" (learn.microsoft.com "about_Redirection", "Out-File"), so a drafted message would reach the tag as UTF-16.
`notes` writes UTF-8 with `\n` line ends, and a Git Bash redirect keeps them. In the commands below `<T>` is the tag
and `<sha>` the full SHA of the commit it names.

## The notes

```text
Release <tag>[: <the operator's summary>]

Changes since <previous>:
- <one item per change>

Operator action needed:
- <what a project's operator must do, or none>

Contract: <changed|unchanged> since <previous>
```

`<previous>` is the greatest release tag below the tag among the tags `origin` lists, or `no release tag` when there
is none. `publish` refuses a message unless all of these hold:

- exactly one line starts with `Changes since `, and it is `Changes since <previous>:`;
- exactly one line is `Operator action needed:`;
- exactly one line starts with `Contract:`, and it is the line git computes: `changed` when
  `src/hooks/CONTRACT_VERSION` at the tagged commit differs from the file at `<previous>` (an absent file reads as
  empty, outer whitespace counts for nothing), else `unchanged`; with no previous release tag,
  `Contract: changed since no release tag`;
- the three lines stand in that order;
- the line right after the changes line, and the line right after the operator line, start with `- `.

Every other line is free: the first line, prose between the parts, more list items. The markers are plain lines,
never `#` headings: `git tag`'s default cleanup mode removes `#` lines.

## The procedure

1. Fetch.

   ```bash
   git fetch origin --prune --no-auto-gc
   ```

2. Choose a commit of `main` whose `ci.yml` push run concluded `success`: list the trunk's recent commits, then the
   push runs of the one you choose (`--sha` takes the full SHA; a short one exits 2).

   ```bash
   git log -n 10 --first-parent --format='%H %s' origin/main
   python scripts/github_wrapper.py ci runs --workflow ci.yml --branch main --event push --sha <sha>
   ```

   A newer push can replace a pending trunk run (`ci.yml`'s concurrency group), so a commit whose push run was
   cancelled, or that has none, is not releasable: `publish` refuses it (check 7).

3. Name the tag: `v<YYYY.MM.DD>` for the day, or `v<YYYY.MM.DD>.<N>` with the next free `N` when the day has a
   release tag already (`.1` after the bare name, then `.2`). The day's tags:

   ```bash
   git ls-remote --tags origin 'refs/tags/v<YYYY.MM.DD>*'
   ```

4. Draft the notes at the chosen commit.

   ```bash
   mkdir -p tmp
   python scripts/framework_release.py notes --tag=<T> --commit=<sha> > tmp/release-notes.txt
   ```

   `notes` lists `origin`'s tags, fetches the previous release tag, and writes one change item per first-parent
   commit since it (a pull request's merge as its title and `(#<number>)`), the operator block `- none` and the
   contract line. It creates and pushes nothing; a refusal exits 1 with its reasons on standard error. Edit the file:
   the first line's summary, the change items' wording, and the operator block (`- none`, or the steps a project's
   operator must take). Leave the changes line and the contract line as computed.

5. Tag the commit and push the tag, one tag per push; then delete the draft.

   ```bash
   git tag -a --cleanup=verbatim -F tmp/release-notes.txt <T> <sha>
   git push origin <T>
   rm tmp/release-notes.txt
   ```

   `--cleanup=verbatim` keeps the message exactly as the file holds it. One tag per push, because GitHub creates no
   `push` event when more than three tags are pushed at once.

6. Wait for the release run.

   ```bash
   python scripts/github_wrapper.py list-runs --workflow release.yml
   python scripts/github_wrapper.py wait-run <id> --timeout-seconds 540
   ```

   `wait-run` blocks, bounded: exit 0 the run succeeded, 10 it concluded otherwise, 11 the timeout passed first, so
   run it again. A successful run's log holds `published <T>: <url>`. A refused run's log names every reason, one per
   line:

   ```bash
   python scripts/github_wrapper.py get-logs <id>
   ```

7. Act on a refusal as the table under "Remedies" gives it. Dispatch the tag when no run started (more than three
   tags pushed at once, or a tagged commit without `release.yml`); dispatch it again, keeping it, once the cause has
   passed, when its only refusal was a trunk run not yet `completed` or its run failed on a git or forge error. Then
   wait as in step 6.

   ```bash
   python scripts/github_wrapper.py call actions/create-workflow-dispatch --path workflow_id=release.yml \
     -f ref=main -F 'inputs={"tag":"<T>"}'
   ```

   Delete any other refused tag, fix the cause and tag the next `.N` (steps 3 to 6).

   ```bash
   git push origin :refs/tags/<T>
   git tag -d <T>
   ```

8. The precondition: tag protection (a ruleset) and immutable releases are switched on by hand in the repository's
   settings. Until then a tag can move and a release can be edited, and the workflow assumes neither: it reads every
   fact when it runs. Once the ruleset is on, its "Restrict deletions" rule ("selected by default") leaves step 7's
   deletion to "users with bypass permissions" (docs.github.com "Available rules for rulesets").

9. Promotion is unchanged: a release reaches this repository's toolchain through `prompts/update.txt` on a
   `framework-update-*` branch.

## The workflow

`.github/workflows/release.yml` has one job, `publish`, on `ubuntu-latest`:

- Triggers: a push of a tag matching `v**`, every tag starting with `v`, so a misnamed one fails visibly and other
  tags start nothing; and `workflow_dispatch` with one required input, `tag`, the name of an existing tag. No
  `pull_request` or `pull_request_target`: the write token never meets a fork's code.
- Permissions, at the top level only: `contents: write` for the create call and `actions: read` for the runs listing;
  every other scope is `none`.
- Concurrency per tag (`release-<tag>`), never cancelling a running job: a pushed and a dispatched run of one tag run
  one after the other, and the second refuses on the existing release.
- The checkout is the default branch with full history, so the tool, its product imports and the product wrapper
  `src/payload/scripts/github_wrapper.py` are `main`'s. The workflow file that runs is the tagged commit's for a tag
  push and `main`'s for step 7's dispatch.
- The one step pipes the job's own token on standard input to
  `python scripts/framework_release.py publish --tag="$RELEASE_TAG" --token-stdin`; the tag reaches the step through
  its `env:`, never expanded into the script. The tool writes the token to the checkout's `credentials/github-pat.txt`,
  owner-only, for that run alone, and removes it afterwards. No repository secret is used.

`publish` exits 0 once the release is created, printing `published <T>: <url>`; 1 when a check refused the tag or a
step failed, every reason on standard error, one per line, and nothing published by that run; 2 on a usage error.

## The checks, in order

Every check before the last only reads, so a refused run publishes nothing.

| # | Check | The refusal's message |
|---|---|---|
| 1 | the name is a release tag | `'<T>' is no release tag: vYYYY.MM.DD or vYYYY.MM.DD.N, the date a calendar date` |
| 2 | `origin` lists the tag, as an annotated tag | `origin lists no refs/tags/<T>`, or `<T> is not an annotated tag: …` |
| 3 | one forced fetch of the tag, its previous release tag and `main` | `git fetch of … from origin exited <n>: …` |
| 4 | the fetched tag is the listed one | `refs/tags/<T> moved while the checks ran: …` |
| 5 | the notes have their shape | `the notes break their fixed shape: …`, each broken rule named |
| 6 | the tagged commit is `main`'s tip or an ancestor of it | `the tagged commit <C> is neither the tip of main nor an ancestor of it` |
| 7 | a push run of `ci.yml` on `main` for the tagged commit concluded `success` | `the trunk CI of <C> has no successful push run of ci.yml on main: …`, each listed run as `run <id>: status <status>, conclusion <conclusion>`, or `no push run of ci.yml on main is listed for <C>` |
| 8 | no release of the tag exists, draft or published | `release <id> of <T> exists already (draft: <draft>)` |
| 9 | `origin` still lists the tag as check 2 read it | `refs/tags/<T> moved while the checks ran: …` |
| 10 | one `call repos/create-release`, the message as its body | `call repos/create-release exited <n>: …`, or `… printed no html_url: …` |

A git command or a wrapper call that fails at any check names its step or its call (`<step> exited <n>: …`,
`call <operation> exited <n>: …`).

## Remedies

| Refusal | Remedy |
|---|---|
| no run started: more than three tags pushed at once, or the tagged commit has no `release.yml` | dispatch the tag (step 7) |
| a misnamed tag (1), a lightweight tag (2), notes out of shape (5) | delete the tag, fix the cause (the name, `git tag -a`, the message) and tag the next `.N` |
| the tag moved (4, 9) | delete the tag, fix the cause and tag the next `.N` |
| a commit off `main` (6); a trunk run that completed without `success`, or none listed (7) | delete the tag and tag the next `.N` on a releasable commit (step 2) |
| a trunk run not yet `completed` (7: a status other than `completed`) | keep the tag; wait for that run (`wait-run <id>`), and once it concluded `success`, dispatch the tag again |
| a git error or a wrapper call that failed | keep the tag; dispatch it again once the cause has passed |
| the create call failed (10) | keep the tag; read the releases first (`python scripts/github_wrapper.py call repos/list-releases`) and dispatch again only when none is the tag's; a second run refuses at check 8 rather than publishing twice |
| a release of the tag exists (8) | this run published nothing, and the existing release stands; a wrong one is deleted as "Rollback" gives it |
| `origin` lists no such tag (2) | the dispatch named a tag `origin` does not list: dispatch the name of a pushed tag |

## Rollback

`call` refuses `repos/delete-release` (`DESTRUCTIVE_OPERATIONS` in `src/payload/scripts/github_api/commands/call.py`)
and no subcommand sends it, so a wrong release is deleted on the repository's Releases page. That withdraws nothing
from projects, which read the tag; the tag stays the operator's to keep or delete.

## Monitoring

The release run's own status; there is no alarm.
