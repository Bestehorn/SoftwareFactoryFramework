# Design — issue #173: release the framework through a workflow that writes release notes

Tier: M (DL-001). Requirements: `requirements.md` (AC-1.1 to AC-4.2, UB-1 to UB-6). Decisions: DL-002, DL-003 (settled
at classification), DL-004 to DL-021.

## User Prompts

Copied from `prompts.md`.

> ## 2026-12-29 — the run that picked the issue
>
> User message (the command that started the autonomous run):
>
> > /auto-work
>
> The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
> `.claude/agents/issue-work-orchestrator.md` exactly."
>
> The run selected #173 from a fresh snapshot: its `Depends on` line reads "nothing; independent of
> #168", and no tracker dependency or sub-issue is open.

> ## The issue's ask, verbatim (body of #173)
>
> > A release is today an annotated tag `vYYYY.MM.DD[.N]` pushed by hand. Its message is the only release note; no
> > procedure is documented, nothing checks the tag, and there are no release objects and no workflow that reacts to
> > a tag. Release the framework through a workflow that checks the tag and publishes a GitHub release with notes of
> > a fixed shape, and have the update issue show them: an operator in `ask` mode decides on them.
>
> > File it
>
> > Operator's precondition, not a work item: tag protection (a ruleset) and immutable releases are switched on by
> > hand; both are off today. While they are off the workflow must not assume that a tag cannot move or that a
> > release cannot be edited.

## Overview

Four pieces, one per issue acceptance criterion:

| Piece | Path | Ships to projects |
|---|---|---|
| The contract line and the previous release tag (D2, D3) | `src/payload/scripts/framework_update_issue.py` | yes (the reader) |
| The release tool: `notes` drafts a message, `publish` checks a tag and publishes its release (D4 to D8) | `scripts/framework_release.py` (new) | no — a repository tool |
| The workflow (D9) | `.github/workflows/release.yml` (new) | no — a project file |
| The update issue's contract paragraph (D10) | `src/payload/scripts/framework_update_issue.py` `render_body`, `release_notes`, `crossed_tags` | yes |

Plus the procedure `docs/releasing.md` with a map pointer (D11) and the tests (D12, Testing Strategy). The operator
still writes and pushes the tag (DL-002); the workflow reacts to it, checks it and publishes; the update issue reads
messages over git as today (DL-003).

## Design

### D1 — The notes' shape (DL-004)

The notes are the annotated tag's message. Its lines, in order:

```
Release <tag>[: <the operator's summary>]

Changes since <previous>:
- <one item per change>

Operator action needed:
- <what a project's operator must do, or none>

Contract: <changed|unchanged> since <previous>
```

`<previous>` is the previous release tag (requirements Glossary), or `no release tag`
(`framework_update_check.NO_RELEASE_TAG`) when there is none. The markers are plain lines, never `#` headings:
`git tag`'s default cleanup mode `strip` removes commentary lines (git-scm.com/docs/git-tag, `--cleanup`), so a `#`
marker would vanish; the procedure tags with `--cleanup=verbatim`, and the shape survives either mode.

`check_notes(*, message: str, previous: Optional[str], contract: str) -> None` (in the release tool) reads
`message.splitlines()` and collects one problem per broken rule, then raises `RefusedNotesError` with every problem
in `details` and named in its message:

1. exactly one line starts with `Changes since `, and it is `Changes since <previous>:` (AC-3.2);
2. exactly one line is `Operator action needed:` (AC-3.3);
3. exactly one line starts with `Contract:`, and it equals `contract`, the line D2 computes (AC-3.4);
4. the three lines stand in that order (AC-3.5);
5. the line right after the changes line, and the line right after the operator line, start with `- ` (AC-3.2,
   AC-3.3).

Every other line is free: the first line, prose between the parts, more list items. Constants (named in the tool):
`TITLE_LINE = "Release {tag}"`, `CHANGES_PREFIX = "Changes since "`, `CHANGES_LINE = "Changes since {previous}:"`,
`OPERATOR_LINE = "Operator action needed:"`, `LIST_ITEM_PREFIX = "- "`, `NO_ITEM = "- none"`.

### D2 — The previous release tag and the contract line (DL-005)

- `previous_release_tag(*, names: Iterable[str], tag: str) -> Optional[str]`: among `names`, the release tags whose
  `framework_update_check.release_tag_key` is below `tag`'s, the greatest; None when there is none. Names that are no
  release tag are ignored, and `tag` itself is never its own previous.
- `contract_text(*, git: GitRunner, location: Sequence[str], ref: str, env: Optional[Dict[str, str]] = None) -> str`:
  `git <location> ls-tree -z --name-only <ref> -- src/hooks/CONTRACT_VERSION` (`LS_TREE`, `NUL_TERMINATED`,
  `NAME_ONLY`, `END_OF_OPTIONS`); when the path is listed, `git <location> show <ref>:src/hooks/CONTRACT_VERSION`
  (`SHOW`, `BLOB_NAME`), decoded with `TEXT_ENCODING` and `DECODE_ERRORS`, outer whitespace removed; "" when it is
  not listed. `location` is the `GIT_DIR_OPTION` of the update steps' temporary repository, or empty in a clone.
- `contract_line(*, git, location, ref, previous: Optional[str], env=None) -> str`: with no previous,
  `Contract: changed since no release tag`; else `changed` when `contract_text` of `ref` differs from that of
  `refs/tags/<previous>`, `unchanged` when equal, formatted `CONTRACT_LINE = "Contract: {state} since {previous}"`.

This is AC-3.4 exactly: an absent file reads as empty, a whitespace-only difference is no change. The path is the
framework repository's own (`src/hooks/CONTRACT_VERSION`), which every release tag's tree holds — the trees the
update steps fetch are this repository's tags, not a project's installed copy.

### D3 — The shared pieces live in the shipped update-issue script (DL-006)

`src/payload/scripts/framework_update_issue.py` gains, beside its git constants: `CONTRACT_PATH`,
`CONTRACT_PREFIX = "Contract:"`, `CONTRACT_LINE`, `CONTRACT_CHANGED = "changed"`, `CONTRACT_UNCHANGED = "unchanged"`,
the step names `STEP_CONTRACT_LIST` and `STEP_CONTRACT_SHOW`, and D2's three functions. The update issue needs them
(D10), so they ship; the release tool imports them, so AC-3.4 has one definition that the step checking a tag and the
issue showing it cannot read differently.

### D4 — The release tool `scripts/framework_release.py` (DL-007, DL-020)

A repository tool, like `scripts/toolchain_manifest.py`, whose docstring reads "A repository tool, like
scripts/api_reference/: it is never listed under `files`": never shipped, never in `config/toolchain.json`, so the
`toolchain-paths` gate (`.claude/hooks/gate_toolchain_paths.py`, which reads only `files`) and
`test/test_toolchain_integrity.py` leave it alone. Standard library only, Python 3.9-compatible, absolute imports,
named parameters, `pathlib`, JSON members through constants.

**Imports.** It puts `src/payload/scripts` (resolved from its own location) first on `sys.path`, then imports
`framework_update_check` and `framework_update_issue` — the product copies, the ones holding D3 before any promotion.
The installed `scripts/framework_update_issue.py` beside it is the last promoted release (`project-specific.md`
rule 2). `framework_update_issue` already puts its own directory on `sys.path` when absent, so its siblings resolve
from the product directory as well.

**Command line.**

```
python scripts/framework_release.py notes   --tag=<T> [--commit=<C>]               # the draft on standard output
python scripts/framework_release.py publish --tag=<T> [--trunk=main] [--token-stdin] # "published <T>: <html_url>"
```

`notes` writes the draft's `TEXT_ENCODING` bytes to `sys.stdout.buffer`, as `framework_update_issue._body_file`
writes a body's to its file, so the file a Git Bash redirect creates (D11) holds UTF-8 with `\n` line ends whatever
the interpreter's locale. Exit 0: done. Exit 1: refused or failed; every reason on standard error, one per line, and
this run published nothing. Exit 2: usage (argparse). `--commit` defaults to `HEAD`, `--trunk` to `main`.

**Functions** (the command line is a thin layer over them; the tests call them):

- `check_tag_name(*, tag: str) -> None` — `release_tag_key` None raises `RefusedTagNameError` (AC-1.2).
- `check_notes(...)` — D1.
- `draft_notes(*, root: Path, tag: str, commit: str, git_options: Sequence[str]) -> str` — D5.
- `publish_release(*, root: Path, tag: str, trunk: str, forge: ForgeRunner, git_options: Sequence[str]) -> str` —
  D6; answers the release's `html_url`.
- `token_file(*, root: Path, token: str) -> Iterator[None]` — a `contextlib.contextmanager`, D8.

`ForgeRunner` is any object with `run(*, arguments: Sequence[str])` answering `returncode`, `stdout`, `stderr`:
`framework_update_issue.WrapperRunner` on the command line, the forge suite's `SubprocessWrapperRunner` in the
end-to-end check. `git_options` are put before every git command that reaches the remote (`ls-remote`, `fetch`);
the command line passes none, the end-to-end check passes `credential_helper_arguments(clone=...)`. Git runs through
`framework_update_issue.GitRunner(root=root)`. On the command line `root` is the repository holding the tool
(`Path(__file__).resolve().parents[1]`) and the forge is `WrapperRunner(root=root,
wrapper=root / "src/payload/scripts/github_wrapper.py")` (D7).

**Errors** (each `(message, details=None)`):

```
ReleaseError
├── ReleaseRefusedError            a check refused the tag
│   ├── RefusedTagNameError        AC-1.2
│   ├── RefusedTagMissingError     the remote lists no such tag
│   ├── RefusedNotesError          AC-3.1 to AC-3.6
│   ├── RefusedNotOnTrunkError     AC-1.3
│   ├── RefusedTrunkCiError        AC-1.4
│   ├── RefusedReleaseExistsError  AC-2.2
│   └── RefusedTagMovedError       AC-2.3
└── ReleaseStepError               a forge call exited non-zero, `merge-base --is-ancestor` exited neither 0 nor 1,
                                   or the token was empty or its file could not be created (D8)
```

A git command that fails or cannot run (`GitStepError`) and a wrapper that cannot start or finish (`ForgeCallError`)
arrive as `framework_update_issue.UpdateIssueError`; the command line reports them as exit 1.

### D5 — The draft: `notes` (DL-008)

1. `check_tag_name(tag=tag)`.
2. `git <options> ls-remote --tags origin`; `previous = previous_release_tag(names=release_tags(listing=listing),
   tag=tag)` (`framework_update_check.release_tags`, which skips peeled `^{}` lines).
3. With a previous: `git <options> fetch --no-tags --no-auto-gc origin +refs/tags/<P>:refs/tags/<P>`, so the
   clone's `P` is the remote's.
4. `git log --first-parent --reverse --format=%x00%s%x00%b refs/tags/<P>..<C>` (no previous: `<C>`), each record
   split at NUL as `_notes_of` splits its output. A subject that fully matches
   `MERGE_SUBJECT_RE = Merge pull request #(?P<number>[0-9]+) from \S+` becomes `- <first non-blank body line>
   (#<number>)` — the pull request's title, which GitHub writes as the merge body's first line — or `- <subject>` when
   the body is blank; any other commit becomes `- <subject>`. No commit: `- none`.
5. `contract = contract_line(git=git, location=(), ref=<C>, previous=P)`.
6. The draft: `TITLE_LINE`, a blank line, the changes line and its items, a blank line, `OPERATOR_LINE` and `NO_ITEM`,
   a blank line, the contract line, one line end.

It creates and pushes nothing. Each computed part is what `publish` checks, so the draft tagged unedited on `<C>`
passes `check_notes` (a unit test).

### D6 — `publish`: the checks, in order (DL-009)

Every step only reads until step 10, the one forge write. A refusal raises before step 10, so nothing is published.

1. **Name** — `check_tag_name(tag=tag)`; no git, no forge (AC-1.2).
2. **Listing** — `git <options> ls-remote --tags origin`, once: `O`, the object of `refs/tags/<T>`; `C`, the object
   of `refs/tags/<T>^{}`; `P = previous_release_tag(names=release_tags(listing=listing), tag=T)`. No
   `refs/tags/<T>` → `RefusedTagMissingError`. No `^{}` line → a lightweight tag → `RefusedNotesError` "not an
   annotated tag" (AC-3.1).
3. **Fetch** — `git <options> fetch --no-tags --no-auto-gc origin +refs/tags/<T>:refs/tags/<T>
   [+refs/tags/<P>:refs/tags/<P>] +refs/heads/<trunk>:refs/remotes/origin/<trunk>`. Forced, because a checkout can
   hold its own copy of the tag (actions/checkout issue 290: an annotated tag checked out as a lightweight one).
4. **Fetched tag** — `git rev-parse refs/tags/<T>` is `O` and `git rev-parse refs/tags/<T>^{commit}` is `C`, else
   `RefusedTagMovedError` (AC-2.3).
5. **Notes** — the message from `git for-each-ref NOTES_FORMAT refs/tags/<T>`, read by `_notes_of`;
   `check_notes(message=message, previous=P, contract=contract_line(git=git, location=(), ref=refs/tags/<T>,
   previous=P))` (AC-3.2 to AC-3.6).
6. **On the trunk** — `git merge-base --is-ancestor <C> refs/remotes/origin/<trunk>` (`MERGE_BASE`, `IS_ANCESTOR`):
   `ANCESTOR_NO` → `RefusedNotOnTrunkError`; any other exit but `ANCESTOR_YES` → `ReleaseStepError` (AC-1.3).
7. **Trunk CI** — `call actions/list-workflow-runs --path workflow_id=ci.yml --query head_sha=<C> --query event=push
   --query branch=<trunk>`: passes when a listed run's `conclusion` is `success`; else `RefusedTrunkCiError` naming
   each listed run's `id`, `status` and `conclusion`, or that none is listed (AC-1.4).
8. **No release yet** — `call repos/list-releases`: an entry whose `tag_name` is `T` → `RefusedReleaseExistsError`
   naming its `id` and `draft` (AC-2.2). Drafts are listed: "Only users with push access will receive listings for
   draft releases" (docs.github.com "List releases"), and the workflow's token has `contents: write`.
9. **Re-read** — the listing of step 2 again; `O` or `C` changed, or the tag gone → `RefusedTagMovedError` (AC-2.3).
10. **Publish** — the message (as `_notes_of` reads it) written to a file in a temporary directory, then
    `call repos/create-release -f tag_name=<T> -f name=<T> -F draft=false --raw-field-file body=<file>`, no
    `target_commitish`: "Unused if the Git tag already exists" (docs.github.com "Create a release"), so GitHub
    creates no tag and moves none (AC-2.1). Omitted, the commit the page's workflow-file condition reads is the
    default branch's latest, which modifies no `.github/workflows/` file relative to the default branch, so that
    condition, which the `GITHUB_TOKEN` "cannot be authorized for", does not apply. A non-zero exit →
    `ReleaseStepError` naming the call. The answer's `html_url` is printed.

Order: the free check first, every git read before any forge read, the re-read last before the write. JSON members
through constants: `FIELD_WORKFLOW_RUNS`, `FIELD_TAG_NAME`, `FIELD_NAME`, `FIELD_BODY`, `FIELD_DRAFT`, `FIELD_ID`,
`FIELD_STATUS`, `FIELD_CONCLUSION`, `FIELD_HTML_URL`, `CONCLUSION_SUCCESS = "success"`.

### D7 — The forge calls are the product wrapper's `call` (DL-010)

The three operations are declared and `call` sends them: `actions/list-workflow-runs`, `repos/list-releases`,
`repos/create-release`; none is in `GATED_OPERATIONS` or `DESTRUCTIVE_OPERATIONS`
(`src/payload/scripts/github_api/commands/call.py`). A list operation prints every page as one JSON array
(`github_api/transport.py` follows each `rel="next"`; the runs sit under `workflow_runs`). `call` takes owner and repo
from the clone's `origin` ("owner and repo default to the origin in .git/config", `--path` help).

The tool runs the product wrapper `src/payload/scripts/github_wrapper.py`: the installed
`scripts/github_api/commands/call.py` has no `--raw-field-file` (issue #187 D4, not yet promoted), and the forge
suite's `SubprocessWrapperRunner` runs `ephemeral.PRODUCT_WRAPPER`, so the check and the workflow send the same calls.
This departs from the installed `scripts/github_wrapper.py` that `use-git-wrapper-scripts.md` names; the product
wrapper reads the same credential file. No new subcommand: a module of `src/payload/scripts/github_api/commands/`
ships to every project for a capability only this repository uses.

### D8 — The token reaches the wrapper through a file the tool owns (DL-011, DL-015)

The workflow step pipes the job's token to the tool, the merge-steward template's form
(`templates/ci/github-merge-steward.yml.template`: "The token reaches the script on stdin only"):

```
printf '%s\n' '${{ github.token }}' | python scripts/framework_release.py publish --tag="$RELEASE_TAG" --token-stdin
```

With `--token-stdin` the tool reads one line from standard input (an empty one → `ReleaseStepError`) and runs D6
inside `token_file(root=root, token=token)`. That context manager creates `root/credentials/github-pat.txt`
exclusively and owner-only (`Path.touch(mode=0o600, exist_ok=False)`, then `write_bytes`, as
`test/forge/ephemeral.py` `_write_clone_credential` writes the clone's copy; the directory created when absent),
yields, and in its `finally` removes only the file it created. An existing file raises `ReleaseStepError` before any
write and is left as it was. `main` passes its `root`; the tests pass `tmp_path`. The wrapper reads only
that file (`use-git-wrapper-scripts.md` "Credentials"); no environment variable carries the token and none is set.
The token never reaches an argv, a log line or a message. The checkout already keeps the same token in `.git/config`
(actions/checkout README, `persist-credentials`: "Whether to configure the token or SSH key with the local git
config", default `true`), so the file adds no reader outside the job. Without `--token-stdin` the wrapper uses the
operator's own file (a local run).

The tag reaches the step as `env: RELEASE_TAG: ${{ inputs.tag || github.ref_name }}` and the shell passes
`--tag="$RELEASE_TAG"`: the tag's expression is never expanded into the script (the token's is, in the
merge-steward template's form; docs.github.com "Secure use reference": "the preferred approach to handling untrusted
input is to set the value of the expression to an intermediate environment variable"), and the `=` form keeps a name
starting with `-` an argument. The step `env:` is the workflow's provided context, scoped to that step, as the
`forge` job's `SFF_TEST_TOKEN` step is in `ci.yml`.

### D9 — `.github/workflows/release.yml` (DL-012, DL-016, DL-018)

```yaml
name: release

on:
  push:
    tags: ['v**']
  workflow_dispatch:
    inputs:
      tag:
        description: The existing release tag to check and publish
        required: true
        type: string

concurrency:
  group: release-${{ inputs.tag || github.ref_name }}
  cancel-in-progress: false

permissions:
  contents: write
  actions: read

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.repository.default_branch }}
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - name: Check the tag and publish its release
        env:
          RELEASE_TAG: ${{ inputs.tag || github.ref_name }}
        run: printf '%s\n' '${{ github.token }}' | python scripts/framework_release.py publish --tag="$RELEASE_TAG" --token-stdin
```

- **Triggers.** `v**` is deliberately broad: every tag starting with `v`, a `/` included, runs (docs.github.com
  "Workflow syntax", filter pattern cheat sheet: `*` "does not match the `/` character", `**` "Matches zero or more
  of any character"), so a misnamed one fails visibly (AC-1.2); other tags start nothing. A dispatch names an
  existing tag (DL-002). No `pull_request` or `pull_request_target`: the write token never meets a fork's code.
  "Events will not be created for tags when more than three tags are pushed at once" (docs.github.com "Events that
  trigger workflows", `push`), so the procedure pushes one tag and names the dispatch.
- **Permissions**, top level only: `contents: write` for the create call, `actions: read` for the runs listing; "If
  you specify the access for any of these permissions, all of those that are not specified are set to `none`"
  (docs.github.com "Workflow syntax", `permissions`) (AC-1.1).
- **Concurrency** per tag, never cancelling a running job: a pushed and a dispatched run of one tag run one after the
  other, and the second fails on the existing release (AC-2.2). "By default, any existing `pending` job or workflow
  in the same concurrency group will be canceled" (same page; no `queue` key, so the default queue) only drops a
  duplicate that has not started.
- **Checkout** of the default branch with full history (actions/checkout README: `ref` "The branch, tag or SHA to
  checkout"; `fetch-depth` "0 indicates all history for all branches and tags"): the tool, its product imports and
  the wrapper are the default branch's. The workflow file that runs is the tagged commit's for a tag push and the
  dispatched ref's for a dispatch, `main`'s for D11 step 7's `-f ref=main` ("Each workflow run will use the version
  of the workflow that is present in the associated commit SHA or Git ref of the event", docs.github.com "Workflows";
  a dispatch's ref is the "Branch or tag that received dispatch", "Events that trigger workflows"); for a tag on a
  `main` commit it is a reviewed `release.yml`.
- **Python** and the two actions as `ci.yml` pins them (`actions/checkout@v4`, `actions/setup-python@v5`), so both
  workflows keep one set of pins; no install step (standard library only).
- **A project file.** `config/toolchain.json` lists no `.github/workflows/` file, and its `not_installed` entry
  `templates/ci/*` reads ".github/workflows/ci.yml is the project's own"; `release.yml` is the same kind of file.
  `ci.yml` is not edited, and the tests that read it are not edited (UB-5).

### D10 — The update issue shows the target's contract line, computed from git (DL-013)

- `crossed_tags(*, project, url, installed, tag) -> Crossed`, a frozen dataclass `Crossed(tags: List[str], previous:
  Optional[str])`: the same one listing as today; `tags` as today; `previous = previous_release_tag(names=<the
  listing's release tags>, tag=tag)`.
- `release_notes(*, project, url, tags, tag, previous) -> CrossedNotes`, a frozen dataclass `CrossedNotes(notes:
  Dict[str, str], contract: str)`: the refspecs of `tags`, plus `previous` when it is not among them, in the same one
  credential-free depth-one fetch under `listing_env()`; after the `for-each-ref` read and inside the same temporary
  directory, `contract = contract_line(git=project.git, location=[git_dir], ref=refs/tags/<tag>, previous=previous,
  env=env)`. A depth-one fetch holds each fetched tag's commit and tree, all `ls-tree` and `show` need. A crossed tag
  without a message still raises; the previous tag's message is fetched but never rendered.
- `render_body(*, mode, tag, installed, notes, contract, question)`: after `BODY_RELEASES_HEADING`, a blank line and
  `BODY_CONTRACT.format(tag=tag, span=code_span(text=contract))`, with
  `BODY_CONTRACT = "The contract line of {tag}, computed from git: {span}"`, then each crossed release as today. The
  paragraph sits under `## Releases crossed`, so the provenance lines and `## Ask` / `## Question` keep exactly their
  lines (UB-4: `assert_question_body` and the forge `_assert_question` twins count the question's lines;
  `assert_update_body` pins the paragraph).
- `Filing._body` passes `Crossed` and `CrossedNotes` through. `_create` and `_retarget_or_wait` both take their body
  from it, so a filed and a retargeted issue carry the paragraph; `GitHubUpdateForge` and `GitLabUpdateForge` receive
  the same text (AC-4.2). The module docstring's account of the body names the paragraph.
- Computed from git, never read from the notes: the listing offers every release tag, a refused or never-checked one
  included, and a message without D1's shape still files (UB-2); git gives the same line for every target.
- UB-1: `framework_update_check.py` is not edited. UB-3: still one listing and one fetch, both credential-free.

### D11 — The release procedure `docs/releasing.md` (DL-017)

The operator's procedure, every command run from Git Bash (a Windows PowerShell 5.1 `>` is "functionally
equivalent to piping to `Out-File`", whose `-Encoding` default `unicode` "Uses UTF-16 with the little-endian byte
order": learn.microsoft.com "about_Redirection", "Out-File"), in this order:

1. `git fetch origin --prune --no-auto-gc`.
2. Choose a commit of `main` whose `ci.yml` push run succeeded:
   `python scripts/github_wrapper.py ci runs --workflow ci.yml --branch main --event push --sha <full sha>`. A newer
   push can replace a pending trunk run (`ci.yml` concurrency), so a commit whose push run was cancelled, or that has
   none, is not releasable (AC-1.4).
3. Name the tag `v<YYYY.MM.DD>` for the day, or `v<YYYY.MM.DD>.<N>` with the next free `N`.
4. `python scripts/framework_release.py notes --tag=<T> --commit=<sha> > tmp/release-notes.txt`; edit the first
   line's summary, the change items' wording and the operator block (`- none` or the steps); leave the changes line
   and the contract line as computed.
5. `git tag -a --cleanup=verbatim -F tmp/release-notes.txt <T> <sha>`, then `git push origin <T>` — one tag per push;
   delete `tmp/release-notes.txt`.
6. Wait for the release run: `python scripts/github_wrapper.py list-runs --workflow release.yml`, then the wrapper's
   bounded `wait-run <id>` as `ci-owns-the-test-suite.md` gives it, re-issued while it reports a timeout. A refused
   run's log names every reason.
7. Dispatch the tag (`python scripts/github_wrapper.py call actions/create-workflow-dispatch --path
   workflow_id=release.yml -f ref=main -F 'inputs={"tag":"<T>"}'`) when no run started (more than three tags pushed
   at once, or a commit without `release.yml`); dispatch it again, keeping it, once the cause has passed when its only
   refusal was a trunk run not yet `completed` or its run failed on a git or forge error. Delete any other refused tag
   (`git push origin :refs/tags/<T>`, `git tag -d <T>`), fix the cause and tag the next `.N`.
8. The precondition: tag protection (a ruleset) and immutable releases are switched on by hand in the repository's
   settings; until then a tag can move and a release can be edited, and the workflow assumes neither. Once the
   ruleset is on, its "Restrict deletions" rule ("selected by default") leaves step 7's deletion to "users with
   bypass permissions" (docs.github.com "Available rules for rulesets").
9. Promotion is unchanged: `prompts/update.txt` on a `framework-update-*` branch.

`docs/forLLMConsumption.md` gains one `## Layout` bullet: `docs/releasing.md` — cutting a framework release with
`scripts/framework_release.py` (`notes`, `publish`) and `.github/workflows/release.yml`.

### D12 — The end-to-end check (DL-014)

`test/forge/forge_framework_release.py`, collected by the `forge` job (`test/forge/pytest.ini`
`python_files = forge_*.py`; the job runs `python scripts/run_tests.py --workers 1 test/forge`), so `ci.yml` is not
edited.

- **Its own repository.** A module fixture calls `refuse_distributed_run`, makes a `tempfile.mkdtemp` workspace and
  enters `provision(checkout=CHECKOUT, workspace=..., wrapper=SubprocessWrapperRunner(directory=clone),
  git=SubprocessGitRunner(clone=clone))`, as `forge_merge_steward.py`'s fixtures do; no function takes
  `ephemeral_repository`, so the session repository still runs no workflow (`own_repository_problems`).
- **The tool in process.** Loaded by path under a fixed `sys.modules` key with `sys.path` restored (as
  `forge_merge_steward.py` `_load_steward` loads the steward); the module calls `draft_notes` and `publish_release`,
  never `main`, and imports no `subprocess` (`module_problems`). The forge is a counting adapter around
  `repository.wrapper` that records each call's arguments; `git_options` are
  `credential_helper_arguments(clone=repository.clone)`.
- **Setup.** The test token's existing Contents, Actions and Workflows write (`docs/forge-suite.md`), no new
  permission. An annotated `v2026.01.01` on the seed commit, its message the draft `draft_notes` gives for it there.
  A commit on the default branch adding `.github/workflows/ci.yml` (the module's literal: `on: push: branches:
  [<default branch>]`, `permissions: contents: read`, one `ubuntu-latest` job whose one step runs `true`) and
  `src/hooks/CONTRACT_VERSION` (a literal). One
  authenticated push of the default branch and `v2026.01.01`. A bounded re-read of `call actions/list-workflow-runs
  --path workflow_id=ci.yml --query head_sha=<commit> --query event=push` until the run is `completed`, then its
  `conclusion` asserted `success`. `draft_notes` for `v2026.01.02` at the commit, asserted equal to the module's
  literal draft (one item, the commit's subject; `Contract: changed since v2026.01.01`). The annotated tags
  `v2026.01.02` and `v2026.1.3` on the commit, the draft as message, `--cleanup=verbatim`; one push of the two tags.
  Then the first `publish_release` for `v2026.01.02`, its answer and the adapter's calls recorded.
- **`test_a_checked_tag_is_published_once`** (AC-1.3, AC-1.4, AC-2.1, AC-3.2 to AC-3.5): `call repos/list-releases`
  lists exactly one release, `tag_name` and `name` `v2026.01.02`, `draft` false, `body` the draft without its final
  line end, `html_url` the answer; the adapter recorded one `repos/create-release`; the remote's tag listing equals
  the one read before the publish.
- **`test_a_second_publish_changes_nothing`** (AC-2.2): `publish_release` again raises `RefusedReleaseExistsError`;
  no `repos/create-release` call; the releases (`id`, `body`) and the tag listing are unchanged.
- **`test_a_misnamed_tag_publishes_nothing`** (AC-1.2): `publish_release` for the pushed `v2026.1.3` raises
  `RefusedTagNameError`; the adapter recorded no call; the releases are unchanged.
- **`test_a_tag_without_trunk_ci_publishes_nothing`** (AC-1.4): `publish_release` for `v2026.01.01`, whose commit
  no `ci.yml` run built, raises `RefusedTrunkCiError` naming that no run is listed; the adapter recorded one
  `actions/list-workflow-runs` and no `repos/create-release`; the releases are unchanged.

No `release.yml` is pushed: the check drives the release step through its real interfaces — git and the product
wrapper against github.com — and the YAML that runs it here is pinned by `test/test_release_workflow.py`.

## Testing Strategy

| Test | Kind | What |
|---|---|---|
| `test/test_framework_release.py` (new) | unit, real git | The tool loaded by path inside each test after an assertion that the file exists, as `test_framework_update_issue.py` `load_script` asserts `MISSING_SCRIPT`, the names D4 lists asserted as `require` asserts them; a bare `origin` and a clone under `tmp_path`; a fake forge answering `list-workflow-runs`, `list-releases`, `create-release` from canned JSON and recording calls. |
| `src/payload/test/test_framework_update_issue.py` | unit, real git | D2's functions and D10's body through the existing harness. |
| `test/test_release_workflow.py` (new) | static | `release.yml` and `ci.yml` read by `WorkflowReader`; the forge module's own repository. |
| `test/forge/forge_framework_release.py` (new) | end to end, `forge` job | D12. |
| `test/forge/forge_framework_update.py`, `test/forge_gitlab/forge_framework_update.py` | end to end, `forge` / `forge-gitlab` jobs | AC-4.2 on both forges. |

**`test/test_framework_release.py`.**
- Property (Hypothesis; AC-1.2 quantifies over names): for any text, `check_tag_name` raises `RefusedTagNameError`
  exactly when `release_tag_key` is None. Example: `publish_release` with a misnamed tag runs no git and no forge call.
- AC-1.3: a tag on a commit off `main` → `RefusedNotOnTrunkError`; on the tip and on an ancestor it passes.
- AC-1.4: no run, only `failure`, only `in_progress` → `RefusedTrunkCiError` naming them; a `success` beside a
  `failure` passes; the call's arguments are D6 step 7's.
- AC-2.1: the success path sends one `repos/create-release` with `tag_name`, `name`, `draft=false`, a body file
  holding the message, no `target_commitish`; `origin`'s tag listing is unchanged.
- AC-2.2: a published and a draft release of the tag each → `RefusedReleaseExistsError`, no create call.
- AC-2.3: the fake forge's `list-releases` answer moves the tag in `origin` (a new annotated tag on the same commit
  with another message, pushed with force) → `RefusedTagMovedError`, no create call; a tag moved before the fetch →
  `RefusedTagMovedError` at step 4.
- AC-3.1: a lightweight tag → `RefusedNotesError` "not an annotated tag".
- AC-3.2 to AC-3.6, a table: no changes line, the wrong previous tag, two changes lines, no operator line, two operator
  lines, no contract line, the wrong contract value, two contract lines, the parts out of order, the changes line not
  followed by a list item, the operator line not followed by a list item → `RefusedNotesError` naming that part (its
  `details` entry holds `CHANGES_PREFIX`, `OPERATOR_LINE`, `CONTRACT_PREFIX` or the word `order`); a valid message
  with a free first line and extra prose passes.
- The draft: merge commits → `<title> (#<n>)`, a direct commit → its subject, an empty range → `- none`; the draft
  tagged unedited publishes; `main` with `notes` and `draft_notes` monkeypatched to answer a draft whose change item
  holds `—`, its `sys.stdout` a `cp1252` text stream with `\r\n` line ends over a byte buffer (the stream Windows
  Python gives a redirect), leaves in that buffer exactly that draft's UTF-8 bytes.
- The token, every file written under `tmp_path`, never under the tool's own root: `token_file` creates the file
  owner-only (permission bits asserted where the platform has them) and removes it when its body returns and when it
  raises; an existing file is refused with `ReleaseStepError` and its bytes are unchanged; the token appears in no
  output or log; `main` with `publish --token-stdin`, `publish_release` and `token_file` monkeypatched and recording
  (so no file is written): an empty standard input exits 1 and calls neither, a token runs `publish_release` inside
  `token_file` given `main`'s `root` and that token.
- The import: the loaded tool's `framework_update_issue.__file__` is the product file.

**`src/payload/test/test_framework_update_issue.py`.**
- Property (AC-3.2's previous tag quantifies over listings): for any set of names and a release tag, the result of
  `previous_release_tag` is a listed release tag below it with no listed release tag between, or None when no listed
  release tag is below it.
- AC-3.4, a table of `contract_line` cases: changed, unchanged, whitespace-only difference, absent at the previous
  tag, absent at both, no previous tag.
- `FrameworkSource` gains `contracts: Mapping[str, Optional[str]]` (default empty: one commit, as today); when given,
  each tag gets a commit of its own writing (or removing, for None) `src/hooks/CONTRACT_VERSION`.
- `assert_update_body` gains `contract: str`: the paragraph stands after `## Releases crossed` and before the first
  `### `. `NOTES_CASES` pass `Contract: unchanged since v2026.01.06` (the target's previous tag; the default source's
  tags share one commit); their `one-release-crossed` row is the case where the previous tag is not crossed.
- `CONTRACT_CASES`, a new parametrized test: changed, unchanged, whitespace-only, absent at the previous tag, no
  previous release tag, a target whose message holds `Contract: unchanged since v2026.01.06` while its
  `src/hooks/CONTRACT_VERSION` differs from `v2026.01.06`'s (asserting `Contract: changed since v2026.01.06`), and a
  `WorldSpec(host=<gitlab>)` row. Each asserts the paragraph and, among every git command a monkeypatched wrapper
  around `GitRunner.run` (which `check` calls) records, that those naming the framework URL are exactly one
  `ls-remote` and one `fetch`, each holding `CREDENTIAL_FREE_OPTIONS` under `framework_update_check.listing_env()`,
  the fetch also `DEPTH_ONE` (UB-3).
- `test_file_retargets_without_update_pr_and_waits_with_one` asserts the paragraph in the retargeted body.
- The existing source's messages lack D1's shape and the existing filing tests pass (UB-2); the existing question and
  ask tests pass unedited (UB-4).

**`test/test_release_workflow.py`.** Loads `test/test_forge_suite_layout.py` by path (as
`test/test_framework_install_ci_job.py` does) for `WorkflowReader`, `ForgeModule` and `own_repository_problems`.
Asserts: `on` is exactly `push.tags ['v**']` and `workflow_dispatch` with one required string input `tag`; no
`pull_request` or `pull_request_target`; top-level `permissions` exactly `contents: write`, `actions: read`, no
job-level `permissions`; the concurrency group and `cancel-in-progress: false`; one job, whose steps are the checkout
(default branch, `fetch-depth: 0`), the Python setup and the one `run` command of D8, whose only `env` is exactly
`RELEASE_TAG: ${{ inputs.tag || github.ref_name }}`; no `secrets.` anywhere; `config/toolchain.json` `files` names
neither `.github/workflows/release.yml` nor `scripts/framework_release.py`; `own_repository_problems` finds nothing
in `test/forge/forge_framework_release.py`; `ci.yml`, read by the same reader, keeps `permissions` exactly
`contents: read` and `concurrency` exactly `group: ci-${{ github.ref }}`,
`cancel-in-progress: ${{ github.event_name == 'pull_request' }}` (UB-5).

**The forge update tests.** `_assert_update_issue` (`test/forge/forge_framework_update.py`) and the description check
of `test_two_filers_leave_one_open_issue` (`test/forge_gitlab/forge_framework_update.py`) assert the paragraph for
their target, `Contract: unchanged since <the release tag below it in their source>` — each source's tags share one
commit without the file.

Locally: `python scripts/run_tests.py test/test_framework_release.py test/test_release_workflow.py
src/payload/test/test_framework_update_issue.py`; the forge modules run in CI's `forge` and `forge-gitlab` jobs.

## Correctness Properties

- **AC-1.1** A `v`-tag push or a dispatch starts the one `publish` job with exactly `contents: write` and `actions:
  read`.
- **AC-1.2** For every name, `publish` refuses before any git or forge call exactly when `release_tag_key` refuses it.
- **AC-1.3** `publish` refuses every tag whose commit `merge-base --is-ancestor` does not place on the trunk.
- **AC-1.4** `publish` refuses unless a push run of `ci.yml` on the trunk for the tagged commit concluded `success`.
- **AC-2.1** A tag passing every check yields one `repos/create-release` call, named and bodied as the tag, and no
  ref change on the remote.
- **AC-2.2** A tag with any release, draft or published, yields no create call.
- **AC-2.3** A tag whose object or commit differs between step 2 and step 4 or step 9 yields no create call.
- **AC-3.1** A lightweight tag yields no create call.
- **AC-3.2 to AC-3.5** `check_notes` accepts a message exactly when D1's five rules hold.
- **AC-3.6** Each broken rule is named in the refusal; no create call follows.
- **AC-4.1** Every filed or retargeted body holds each crossed release's message, fenced, in tag order.
- **AC-4.2** Every filed or retargeted body, on either forge, holds `contract_line` of the target against its previous
  release tag, whatever the target's message holds.
- **UB-1** `framework_update_check.py` is unchanged.
- **UB-2** A message without D1's shape is filed and quoted as today.
- **UB-3** One listing and one depth-one fetch per body, both credential-free.
- **UB-4** The provenance lines and the `## Ask` / `## Question` lines are unchanged.
- **UB-5** `ci.yml` and the tests reading it are unchanged and pass.
- **UB-6** No installed file changes.

## Security Considerations

- **The token**: the job's `github.token`, piped on standard input into an owner-only file `token_file` creates
  exclusively and removes only when it created it; an existing file is refused and left as it was (D8); never an
  argv, an environment variable, a log line or a message; no `secrets.*` reference. Least privilege: `contents:
  write`, `actions: read`, every other scope `none` (D9).
- **Untrusted input**: the tag name is the one value from outside. It reaches the step through `env:` (no tag
  expression inside the script), the tool as one `--tag=` argument, and git only after `release_tag_key` accepted it;
  a listed previous tag passes the same check. No `pull_request` trigger, so no fork's code runs with the write token;
  a push or a dispatch needs write access already. Such a party can push a tag whose commit carries its own
  `release.yml` and skip every check, as it can create a release with its own credential: the checks guard against
  the operator's mistakes, not against such a party.
- **The notes** go to the forge as a file's text (`--raw-field-file`), never through a shell or an argv, and to the
  update issue inside a fence, as today.
- **The window between check and publish** is narrowed by D6 step 9; what remains is the residual below. The
  workflow trusts no earlier state: every fact is read when the run happens (the precondition).
- **Forge calls**: three declared `call` operations of the product wrapper (D7), neither gated nor destructive; the
  wrapper reads its credential from the file only.

## Operability

- **Failure**: exit 1 with every reason on standard error, one per line, in the release run's log; nothing published.
  `docs/releasing.md` maps each refusal to its remedy (D11 step 7): a misnamed, unannotated or ill-shaped tag is
  deleted and a `.N` tag pushed; a commit off `main` or without a successful trunk run is re-tagged on a releasable
  commit; a tag refused only because its trunk run was not yet `completed`, a run that failed on a git or forge
  error, and a run that never started are dispatched again, the tag kept.
- **A failed create call** names the call; the operator reads `call repos/list-releases` before dispatching again,
  and a second run fails on an existing release rather than publishing twice (AC-2.2).
- **Rollback**: `call` refuses `repos/delete-release` (`DESTRUCTIVE_OPERATIONS`; no subcommand sends it), so the
  operator deletes a wrong release on the repository's Releases page. That withdraws nothing from projects, which
  read the tag (DL-003); the tag is the operator's as today.
- **Monitoring**: the release run's own status; no alarm.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `release.yml` triggers, permissions (D9) | `test/test_release_workflow.py` |
| AC-1.2 | `check_tag_name` (D4, D6 step 1) | `test_framework_release.py` property and example; `forge_framework_release.py` `test_a_misnamed_tag_publishes_nothing` |
| AC-1.3 | D6 step 6 | `test_framework_release.py`; `test_a_checked_tag_is_published_once` |
| AC-1.4 | D6 step 7 | `test_framework_release.py`; `test_a_checked_tag_is_published_once`, `test_a_tag_without_trunk_ci_publishes_nothing` |
| AC-2.1 | D6 step 10 | `test_framework_release.py`; `test_a_checked_tag_is_published_once` |
| AC-2.2 | D6 step 8 | `test_framework_release.py`; `test_a_second_publish_changes_nothing` |
| AC-2.3 | D6 steps 4, 9 | `test_framework_release.py` |
| AC-3.1 | D6 step 2 | `test_framework_release.py` |
| AC-3.2 to AC-3.6 | `check_notes` (D1), `contract_line` (D2), `previous_release_tag` (D2), `draft_notes` (D5) | `test_framework_release.py` `check_notes` table and draft round trip; `src/payload/test/test_framework_update_issue.py` `previous_release_tag` property and `contract_line` table; `test_a_checked_tag_is_published_once` |
| AC-4.1 | `render_body` (D10) | `NOTES_CASES` test |
| AC-4.2 | `crossed_tags`, `release_notes`, `render_body` (D10) | `CONTRACT_CASES`, `NOTES_CASES`, the retarget test; the forge update tests on both forges |
| UB-1 | `framework_update_check.py` untouched | its existing suite |
| UB-2 | D10 (computed from git) | `NOTES_CASES` (messages without the shape) |
| UB-3 | `release_notes` (D10) | `CONTRACT_CASES` record of the git commands naming the framework URL |
| UB-4 | `render_body` placement (D10) | `assert_ask_body`, `assert_question_body`, forge `_assert_question` twins, unedited; `assert_update_body` |
| UB-5 | D9 (a new file only) | `test/test_forge_suite_layout.py`, `test/test_forge_gitlab_layout.py`, `test/test_framework_install_ci_job.py`, `test/cdk/test_boundaries.py`, unedited; `test/test_release_workflow.py` (`ci.yml`'s permissions and concurrency) |
| UB-6 | D4, D9 (project files) | `test/test_toolchain_integrity.py`; `test/test_release_workflow.py` |

## Residuals

- As `requirements.md` `## Residuals`: the operator switches on tag protection and immutable releases; ledger row
  "workflow ownership docs"; a refused tag stays listed until the operator deletes it; a tag moved or deleted
  between D6 step 9 and the create call (a moved one receives the release with the notes the checks read, a deleted
  one is created by GitHub at the default branch), closed by tag protection; the create call under the job's
  `GITHUB_TOKEN` first runs at the first real release, D12 creating with a token that holds Workflows write.
- `release.yml` itself runs only in this repository: the end-to-end check drives the release step against an
  ephemeral repository, and the YAML is pinned statically.
- Moving `actions/checkout` and `actions/setup-python` to their Node 24 majors edits `ci.yml`'s jobs (UB-5); both
  workflows keep today's pins (D9).
