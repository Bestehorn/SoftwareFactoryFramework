# Design — issue #174: hold the work products in a private companion repository

Tier: M. Requirements: `requirements.md`. Codebase research: `research/codebase.md`. Decisions:
`decisions/decision-log.md` (DL-001 onward).

## User Prompts

The full conversation is in `prompts.md`. The ask, verbatim (body of #174):

> Core of stage 2 of the no-commit install. A private companion repository is created or bound for a target, and what
> the framework normally commits into the target is written and committed there instead: the specs
> (`.claude/specs/<feature>/`), the findings ledger and lessons, the project map (`docs/forLLMConsumption.md`), the
> delivery settings and the framework marker. A stage 1 install (work products hidden in the target's tree) can move
> to the companion, and the companion records which target and target ref a spec belongs to. Scoped to Claude Code.
>
> > Split 166 into child issues using the issue intake agent

Binding operator decisions (#166; `docs/reports/no-commit-install-research-2026-12-19.md` §8): the companion is the
target shape, reached through the hidden-in-tree stage 1; a team from stage 1; Kiro in its own children; no
disclosure written by the framework.

## Overview

The companion checkout becomes the framework root of #182 (D1): one root record in the target clone's git common
directory names it, so every reader #182 moved — the hooks' state, settings and marker, `memory_compile`'s map,
lessons and ledger, `framework_settings` — already acts on the companion. It sits beside the target clone, never
nested (D2). The binding is that record, written last by a new `install_mode.py companion bind` through a writer that
shares #182's grammar (D3, D5). The bind moves a stage-1 install's work products into the companion, copies the hook
runtime the root must hold, commits and pushes (D6). The spec workflow writes the spec under the companion and commits
and pushes it with `companion commit`, which also records the spec's target and target ref (D7, D8). The agents learn
the companion from one paragraph of the root instructions and from `companion show` (D9). Setup gains a companion rule
that creates or binds the repository (D10). The spec gates look under the framework root first (D11). The end-to-end
check runs on local bare repositories in `installer-e2e` (D12).

## D1 — The companion checkout is the framework root

The companion checkout is the directory #182's root record names. It holds, **committed**:

- the work products: `.claude/specs/<feature>/` (each with its `target.json`, D8), `docs/forLLMConsumption.md`,
  `docs/lessons-learned.md`, `docs/findings-ledger.md`, `docs/archive/`, `config/framework.json` (and
  `config/delivery.json` where one exists), `.claude/FRAMEWORK_COMMIT`;
- the runtime #182's readers take from the root: `.claude/hooks/` (the dispatcher `hooks.LAUNCHER` starts, the
  gates, `CONTRACT_VERSION`) and the framework's own files under `scripts/` (the settings accessor the hooks load,
  the wrappers, `run_tests.py`, `memory_compile.py`, `install_mode.py`);
- its own `.gitignore` and `.gitattributes` (D6 step 4).

It holds, **ignored**: `credentials/`, `config/framework.local.json`, `.claude/agent-state/`, `.claude/worktrees/`,
`venv/`, `tmp/`, `reports/` and the Python caches. The credentials and the machine settings are moved there by the
bind (D6), because #182 reads them under the root (#182 D7: `CREDENTIALS_FILE`, `_Files.machine`; DL-012).

The target clone keeps its stage-1 carrier, hidden as #177 left it: `CLAUDE.local.md`, `.claude/settings.local.json`,
`.claude/rules/`, `.claude/agents/`, `.claude/commands/`, `.claude/docs/`, `.claude/specs/_workflow/`, its copy of
`.claude/hooks/` and the framework's files under `scripts/`, `venv/`, `tmp/`. Agents run `python scripts/<name>.py`
from the session's directory, and `hooks.py registration --local --no-commit` and `selftest` judge the project of the
copy they run from (`hooks.installed_project_dir`), so these copies stay; the launcher itself ignores the target's
dispatcher once the record exists (#182 D6).

**Why committed runtime.** The marker is a committed work product and names the release of the files beside it
(`hooklib.MARKER_FILENAME`'s comment: "the framework's release marker beside the hooks"); a teammate who clones the
companion gets a root the launcher can start with no install step (decision 7, a team). **Alternatives.** The runtime
ignored in the companion and installed per contributor — rejected: the committed marker would describe files that are
not committed, and every joining contributor needs an install step. A second record naming a work-products directory
apart from the framework root — rejected: it reinvents #182's roots, whose readers already move the ledger, lessons,
map, settings and marker. Moving the runtime out of the target as well — rejected: every agent text runs `python
scripts/…` from the session's directory, outside this ask (DL-001).

## D2 — The companion sits beside the target clone

Setup's default checkout is `<parent of the target's main checkout>/<its directory name>-companion` (D10); the bind
accepts any absolute path that lies outside every working tree of the target clone and holds none of them (D6), and
the record holds it per clone, so two machines may place it differently.

**Not nested: the target inside the companion's working tree.** Claude Code "loads `CLAUDE.md` and `CLAUDE.local.md`
from your current working directory and the directories above it" (code.claude.com/docs/en/memory, "How CLAUDE.md
files load"): a companion holding either file would load it into every target session, and it counts against the
target's `AGENTS.md`. Ruff uses "the 'closest' config file in the directory hierarchy" (docs.astral.sh/ruff/
configuration/) and pytest searches "upward" from the common ancestor for its configuration file
(docs.pytest.org/en/stable/reference/customize.html): a target without its own configuration would be judged by the
companion's, contrary to #180's rule that the target is judged by its own. The companion's own `git status` would list
the nested clone as untracked.

**Not the companion inside the target's tree** (the nested repository of the report's §4.3): AC-5.1 requires the work
products absent from the target's working trees, and a directory there is searched by every in-tree tool (DL-002).

## D3 — Where the binding is recorded

The binding is the root record `<target git common directory>/framework-root.json` (#182 D1): one per clone, read
alike from the main checkout and every linked worktree, never committed. `install_mode.py companion bind` writes it as
its last write but the deletes (D6 step 7), through `framework_settings.write_root_record`:

```python
def refuse_root(*, root: Path) -> None: ...
def write_root_record(*, start: Path, root: Path) -> Path: ...
```

`write_root_record` first calls the public `refuse_root`, which judges the record text for `root` with the reader's
own `_record_value` and `_is_usable_root` and raises `FrameworkRootError` naming the path where the text would not
read back as a usable root; D6 step 2 calls it too. It then builds `json.dumps(obj={ROOT_MEMBER: root.as_posix()})`
and a line feed and writes it with `write_atomically` into `_common_directory(start=start)`. A `start` that is not the
top of a checkout raises `FrameworkRootError`; on any refusal nothing is written. One module holds the grammar for the
writer and the reader, which closes #182's residual "a record writer refusing a root path outside printable ASCII".

The reverse direction — which target and target ref each spec belongs to — is the spec's `target.json` (D8). The
agents read the binding through `companion show` and the root-instructions paragraph (D9).

**Alternatives.** A member of `framework-install-mode.json` — rejected: `install_mode.record_mode` rewrites the whole
record, and no #182 reader reads it. A key of `config/framework.json` — rejected: that file moves into the companion,
and a machine path would be committed. A `git config` key — rejected: #182's readers do not read it (DL-003).

## D4 — How each work product resolves to the companion

| Work product | Writer and reader | How it reaches the companion |
|---|---|---|
| Spec directory | the conductors and their delegates (Write, Edit); `gate_tdd`, `gate_spec_stop` | the conductors name `<companion>/.claude/specs/<slug>/` (D9); `CURRENT_SPEC` holds that absolute path; the gates also try the framework root for a relative value (D11) |
| Ledger, archive, lessons | `memory_compile.py ledger add`, `lesson add`, `search`, the archive steps | #182 D7: `_bind_roots` sets `LEDGER`, `LESSONS`, `ARCHIVE` under `roots.framework` |
| Map | agents (Read, Edit); `memory_compile.py report` | the root-instructions paragraph (D9); #182 D7 for `FOR_LLM` |
| Delivery settings | `framework_settings.py get`/`set`; `hooklib.delivery_settings` | #182 D3, D5: the accessor's root and `ctx.framework_root` |
| Marker | `hooklib.local_marker` via `framework_stale(marker_dir=ctx.framework_root)`, `gate_reinject.update_report`, `framework_update_check.installed_tag` | #182 D5, D9 |

Every row moves at the bind (D6) and is committed by the bind or by `companion commit` (D7). `install_mode.read_mode`
reads the target's own mode record, which stays `no-commit` (UB-4).

## D5 — The command line

```
python scripts/install_mode.py companion bind --path CHECKOUT
python scripts/install_mode.py companion show
python scripts/install_mode.py companion commit --message-file FILE [--spec SLUG] [--target CHECKOUT]
```

- `bind` runs from the target's main checkout; `show` and `commit` from any checkout of the target clone (the
  session's directory). `--target` defaults to the working directory.
- Exit statuses: 0 done; 1 refused or failed, each problem on standard error with no traceback; 2 a usage error
  (argparse's own exit); 3 (`EXIT_NOT_PUSHED`) committed, not pushed: standard error names the failed step with git's
  folded standard error, and after a stopped merge (`MERGE_HEAD` written) the merge to resolve,
  `git -C <companion> merge --no-edit refs/remotes/origin/<branch>`, and every path that conflicted; 10
  (`EXIT_NOT_BOUND`) `show` finds no companion bound.
- Refusals raise subclasses of `InstallModeError` with `details`, which `main` maps to exit 1; `show`'s not-bound
  answer and a failed fetch, merge or push are the command's result, mapped to `EXIT_NOT_BOUND` and
  `EXIT_NOT_PUSHED`.
- Lines on standard output: `moved <path>` (a spec directory is one line), `copied <path>`, `committed <commit>`,
  `nothing to commit`, `pushed <branch>`, `bound <checkout>`; `show` prints the checkout as the record holds it.
- `bind` and `commit` hold one lock, `companion.lock` in the companion's git common directory, opened as
  `framework_update_check.open_lock` opens its lock and taken with `suite_semaphore.try_lock`, retried with a pause
  until a bounded wait ends, then exit 1 naming the lock. It serializes every `bind` and `commit` on that checkout;
  the merge D9 Step 5 re-runs by hand is outside it, and `commit` refuses while that merge is in progress (D7 step 3).
- `--message-file` is read as UTF-8 text, its byte-order mark and one final line end dropped (the rule of
  `clients/common/docs/wrapper-text.md`); an unreadable, non-UTF-8 or empty file is refused.

**Placement.** The commands are a `companion` subcommand of `install_mode.py`, shipped Always (`templates/README.md`
"Shipped Python") and already the no-commit path's local writer; it imports `framework_settings`,
`framework_update_check` and, for the lock, `suite_semaphore` from its own directory. A new module would need a
`framework_installer/layout.json` row, copy steps in the setup prompt and a `D6_SHARED` row (#182 DL-007's reasons;
DL-004).

## D6 — `companion bind`: refusals, the move, the order

**Step 1 — the target.** `Clone.at(root=cwd)`; `read_mode` must print `no-commit` (UB-1); the working directory must
be the top of the main checkout (its git directory is the common directory); its clone must have an `origin`. A
record already present must name the same checkout (a re-run); one naming another is refused.

**Step 2 — the companion.** A `--path` that is not absolute is refused; then `P = Path(--path).resolve()`. Refused,
every reason listed, when: `refuse_root(root=P)` raises; `P` is not the top of a git checkout; its common directory is
the target's; it lies inside a working tree of the target clone (`git worktree list --porcelain`) or holds one; it has
no `origin`; it is on no branch (`git symbolic-ref -q HEAD`; an unborn branch is a branch); it holds a `.gitignore`
under which `credentials/<name>`, `config/framework.local.json`, `.claude/agent-state/<name>` or a machine file of
step 3, by its own path, is not ignored (`git -C P check-ignore`).

**Step 3 — the plan.** The sets below, each path relative to its checkout's top, each a file that exists and is hidden
(`git ls-files` does not list it); `__pycache__` is never taken. Each path resolves strictly below its checkout's
resolved top, as `install_mode._is_under` judges a `hidden_paths` entry, and its destination under `P`, or the
destination's nearest existing parent, resolves to `P` or below it; a destination that is a symbolic link
(`Path.is_symlink`, true for a dangling one) is never absent and is judged by its own resolved path; a path that fails
is a conflict, named and never read:

| Set | Found in | Action |
|---|---|---|
| Work products | the main checkout: the marker, `config/framework.json`, `config/delivery.json`, the map, the lessons, the ledger, every file under `docs/archive/` | moved, committed |
| Spec directories | the main checkout and every linked worktree: every file under `.claude/specs/<name>/`, `<name>` not `_workflow` | moved, committed, with `target.json` for that checkout (D8) |
| Machine files | the main checkout: every file under `credentials/`, `config/framework.local.json` | moved, ignored |
| Runtime | the main checkout: every file under `.claude/hooks/`, and every file of a `hidden_paths` entry under `scripts/` | copied only when `P` holds no `.claude/hooks/hooks.py`; committed |

Each path is judged against `P`: absent → taken; the same bytes → nothing copied but the path still planned, and a
moved path is still deleted from the target; other bytes → a conflict. One or more conflicts refuse the whole bind,
naming every conflicting path and never its contents (AC-5.2). A spec directory found in a checkout on no branch is
refused (AC-4.2). Steps 1 to 3 write nothing (AC-1.4).

**Step 4 — write into `P`.** Where `P` has none: `.gitignore` holding `/credentials/`, `/config/framework.local.json`,
`/.claude/agent-state/`, `/.claude/worktrees/`, `/venv/`, `/tmp/`, `/reports/`, `__pycache__/` and `*.py[cod]`, and
`.gitattributes` holding Part 9's `merge=union` lines. Where `P` had no `.gitignore`, step 2's ignore judgement runs
again after the seed, before any machine file is copied. Then every taken file copied, its bytes read back and
compared, and each moved spec's `target.json` (D8).

**Step 5 — commit.** D7 step 6's commit, over every planned path, the runtime, `.gitignore`, `.gitattributes` and the
`target.json` files that `git -C P status --porcelain -- <path>` lists — never a machine file — with the message
`Hold the work products of <target>` (`<target>` as D8 gives it). None listed → no commit.

**Step 6 — integrate and push**: the fetch, merge and push of D7 step 6. A failure is kept for the exit status (3)
and the bind goes on: the commit stays in `P` for the next `companion commit` (D9).

**Step 7 — record, then delete.** `write_root_record(start=<main checkout>, root=P)`; then every moved file is deleted
from the target, then every directory those deletes emptied, deepest first. The runtime is never deleted.

**Order and recovery.** Nothing in the target changes before the commit (step 5), and the record precedes the deletes,
so a failure before step 7 leaves a working stage-1 install (UB-2) plus copies in `P`, committed or not; a failure
inside step 7 leaves a bound install whose files left in the target `P` holds with their bytes. After a failed
commit or a failure inside step 7, a second `bind` completes while the target's files are as the first left them: it
judges them "the same bytes", commits what step 5 lists, then records and deletes; a file changed since is a conflict
(AC-5.2) (DL-007).

## D7 — `companion commit`

1. **The target checkout** `T` (`--target`, resolved): `framework_settings.framework_roots(start=T, default=T)` must
   return a record (exit 1 "not bound" otherwise), and the working directory's record, resolved, must be `T`'s
   record, resolved, so `T` is a checkout of the working directory's clone; the companion `P` is its `framework`. `T`
   must be on a branch, and its clone must have an `origin` (AC-4.2).
2. **The spec** (`--spec SLUG`): `SLUG` is one path part with no drive and no anchor, not `.`, `..` or `_workflow`,
   and `P/.claude/specs/SLUG` resolves to a directory directly under `P/.claude/specs`, resolved.
3. **The lock** (D5). Then, where `git -C P rev-parse -q --verify MERGE_HEAD` succeeds (a merge D9 Step 5 is
   resolving), exit 1 naming the merge in progress; nothing is written or staged.
4. **The record.** With `--spec`, `target.json` is written for `T` (D8).
5. **The paths.** The spec directory (with `--spec`) and `MEMORY_PATHS` — the ledger, the lessons, the map,
   `docs/archive/`, `config/framework.json`, `config/delivery.json` — kept where `git -C P status --porcelain -- <path>`
   lists them. None kept → `nothing to commit`, and step 6 runs from its fetch.
6. **Commit, integrate, push.** `git -C P add -- <paths>`; `git -C P commit -F - -- <paths>`, the message on standard
   input (D5's normalised text); a commit that fails unstages what the add staged (`git -C P reset -q -- <paths>`)
   unless `MERGE_HEAD` is present, and exits 1. Then `git -C P fetch --no-auto-gc origin`; where
   `refs/remotes/origin/<branch>` exists and is not an ancestor of `HEAD`,
   `git -C P merge --no-edit refs/remotes/origin/<branch>`: a merge git refuses at its pre-merge check (an
   overlapping change, or an index that does not match `HEAD`, such as a path another session staged) leaves no
   `MERGE_HEAD` and is not aborted, a merge this call started that stops (git exits 1, with no `MERGE_HEAD` before it
   and one after) is aborted (`git merge --abort`), and a merge git refuses because one is already in progress
   (exit 128) is not, and is the call's exit 3 as a merge refused, so the call leaves no merge of its own in progress; then, where the remote branch is
   absent or is not `HEAD`, `git -C P push origin HEAD:refs/heads/<branch>`. The `fetch` and `push` run with
   `framework_update_check.listing_env()` and standard input closed, as `_run_listing` runs `ls-remote`. A fetch,
   merge or push that fails → exit 3, the commit kept (AC-3.1).

**Why these git forms.** "If any paths are given on the command line", `git commit` takes their working-tree contents,
"disregarding any contents that have been staged for other paths" (git-scm.com/docs/git-commit, `--only`), so one
session never commits another's spec. The companion checkout is shared by every session of the clone: `git merge`
stops "when local uncommitted changes overlap with files" it must update and otherwise keeps them, provided the index
matches `HEAD` (git-scm.com/docs/git-merge, PRE-MERGE CHECKS), while `git rebase` needs `--autostash` to "run rebase
on a dirty worktree" (git-scm.com/docs/git-rebase), which would carry another session's edits. Two contributors'
ledger and lesson rows merge through the seeded `merge=union` lines. No form takes `--force` (DL-006).

The ledger, lessons, map and settings are shared files: whichever session commits first carries every row written
into them so far.

## D8 — The spec's target record (AC-4)

`<companion>/.claude/specs/<slug>/target.json`, one JSON object, indent 2 and a line feed, written with
`framework_settings.write_atomically`:

| Member (constant) | Value |
|---|---|
| `target` (`FIELD_TARGET`) | `framework_update_check.strip_user_information` of `git -C T remote get-url origin`, and the `<user>@` before the host removed from an `ssh://` or scp-like `<user>@<host>:<path>` URL; the second removal is a step of `install_mode`'s own, and `framework_update_check.strip_user_information` is unchanged |
| `ref` (`FIELD_REF`) | `git -C T symbolic-ref -q HEAD`, a `refs/heads/…` name |
| `commit` (`FIELD_COMMIT`) | `git -C T rev-parse HEAD`, the full commit name |

`companion commit --spec` rewrites it on every call, so its history in the companion follows the target ref through
the work; the bind writes it for each spec it moves, for the checkout the spec was found in. A `T` whose branch has no
commit is refused with the git step that failed.

**Alternatives.** Commit-message trailers — rejected: a reader needs `git log`, and a squashed or rewritten companion
history loses them. Git notes — rejected: a notes ref is a ref of its own that the branch push does not carry. One
index file for every spec — rejected: every pair of concurrent spec commits would edit it (DL-005).

## D9 — What the agents read

**The root-instructions paragraph.** Setup (D10) composes it into the file `install_mode.py instructions --from`
writes as `CLAUDE.local.md`, with the checkout's absolute path in place of `<companion>`:

```markdown
## Companion

This clone is bound to the companion checkout `<companion>`. Every work product an instruction names —
`.claude/specs/<feature>/` (every `<feature>` but `_workflow`, whose phase fragments stay in this clone),
`docs/forLLMConsumption.md`, `docs/lessons-learned.md`, `docs/findings-ledger.md`,
`docs/archive/`, `config/framework.json`, `.claude/FRAMEWORK_COMMIT` — is that path under `<companion>`: read and write
it there, never in this clone. Commit and push work products only with
`python scripts/install_mode.py companion commit`, run from this clone; never `git add` one here.
```

A non-fork custom subagent loads "`CLAUDE.local.md`" with the rest of the CLAUDE.md hierarchy
(code.claude.com/docs/en/sub-agents, "What loads at startup"), and no agent of `clients/claude/agents/` sets
`omitClaudeMd`, so the paragraph reaches every framework agent; the rule files keep their relative paths (DL-008).

**The spec steps.** Each edit is a branch taken only when `python scripts/install_mode.py companion show`, run from the
session's directory, exits 0; on exit 10 the text reads as today (UB-2); any other exit stops the step with its
standard error quoted.

| File | Section | Bound branch |
|---|---|---|
| `clients/claude/commands/work-issue.md` | Step 3 | the spec directory is `<companion>/.claude/specs/<slug>` (else `<worktree>/.claude/specs/<slug>`); `CURRENT_SPEC` mirrors it |
| | Step 4 | `prompt.md` and every delegate prompt name that spec directory; landed files are verified with `git -C <companion> status` |
| | Step 5 | `python scripts/install_mode.py companion commit --spec <slug> --target <worktree> --message-file <file>`, the message written to a file under `tmp/`: exit 0 pushed; exit 3 after a failed fetch, a merge git refused before starting, or a failed push: the commit rides the next `companion commit`, the reason in the spec-approved note; exit 3 after a stopped merge: the merge its standard error names is run again in the companion, its conflict delegated to `code-merge-reviewer` as Remote Sync delegates one, then `companion commit` runs again; exit 1 naming a merge in progress, or a hand merge git refuses because one is in progress: another session is resolving it; this session neither resolves nor aborts it, and runs `companion commit` again once that merge is concluded; nothing is added or committed in the worktree and no target branch is pushed at this step; evidence `git -C <companion> log --stat -1` and `git -C <worktree> status --porcelain` empty |
| | Step 6 | each worktree commit is followed by one `companion commit --spec <slug> --target <worktree> --message-file <file>`, its exit 3 and its exit 1 naming a merge in progress handled as in Step 5; DOCUMENT's ledger rows and evidence are committed in the companion, the worktree commit carrying code and tests |
| `clients/claude/agents/issue-work-orchestrator.md` | PREPARE step 4, "Worktree path discipline", SPEC PUSH, step 1, DOCUMENT | the same four changes |
| `clients/claude/agents/spec-conductor.md` | "Spec:" | the spec directory under the companion checkout, its commits made with `companion commit --spec <feature>` |
| `clients/claude/commands/auto-work.md` | "Commit the reviewed spec artifacts on the issue branch" | "(in the companion when one is bound: `work-issue.md` Step 5)" |

The phase fragments, the `spec-*` commands and the rules keep their text; the paragraph gives their relative paths
the companion's meaning.

## D10 — Setup: Rule 9, the companion repository

A new `### Rule 9: The companion repository` follows Rule 8 in `prompts/setup-claude.txt`; Rules 6, 7 and 8 keep their
text (UB-5, pinned by `test/test_install_mode_texts.py` and `test/test_companion_texts.py`). It governs the no-commit
mode only; with no forge it asks nothing and the install stays at stage 1, as the report says.

- **The question**, in the five-line shape, asked in the one message of Rule 6 when Rule 6 asks the install-mode
  question (and applied only to a `no-commit` answer), or alone when `install_mode.py get` prints `no-commit` and
  `companion show` exits 10:

  ```
  Where should this clone's specs, ledger, lessons, map and settings live?
  - a new companion (Recommended): a private repository created for them, cloned beside this clone, shared with your team.
  - an existing companion: the private repository whose clone URL you give, cloned beside this clone.
  - this clone only: hidden here, never committed or shared.
  ```

- **The checkout** is `<parent of the target root>/<target root's name>-companion`.
- **An existing companion** is cloned there with `git clone <URL> <checkout>` before Part 0, so the later Parts know
  what it holds. One that holds `.claude/FRAMEWORK_COMMIT` holds the team's work products: Part 5.3's
  `config/framework.json` writes, Part 9's map, lessons and ledger and Part 11's marker are not made in the target, and
  the report names each "held by the companion"; Part 11 item 12 judges the ledger after the bind: under the checkout
  when the companion is bound, in the target otherwise.
  An existing companion is bound only when the target's forge holds it and reports it private: after Part 5.3 has
  copied the wrapper and its credential, it is read from the target root with `python scripts/github_wrapper.py call
  repos/get --path owner=<owner> --path repo=<name>` or `python scripts/gitlab_wrapper.py call
  tenant-scale#retrieve-a-project --path id=<project path>`, each value taken from its clone URL. One whose URL names
  another host than the target's `origin`, or whose answer's `visibility` is not `private`, is not bound, and the
  report says so. When the companion is not bound, those Parts' files are made in the target as Rule 8 makes them,
  before the report.
- **A new companion** is created after Part 5.3, on the forge Rule 6 found, named `<target root's name>-companion`,
  by the wrapper run from the target root: GitHub `python scripts/github_wrapper.py call
  repos/create-for-authenticated-user -f name=<name> -F private=true` (or `repos/create-in-org --path org=<owner>` for
  an owner the answer names), GitLab `python scripts/gitlab_wrapper.py call tenant-scale#create-a-project -f
  name=<name> -f path=<name> -f visibility=private`; an answer whose `private` is not `true` or whose `visibility` is
  not `private` stops Rule 9. Both records take that field (`docs/api-reference/github/rest/repos.md`,
  `repos/create-for-authenticated-user`; `docs/api-reference/gitlab/rest/tenant-scale.md` "Create a project"). The
  repository is then cloned to the checkout.
- **The bind**, after Part 11 item 16. Before it, the absolute rule `Read(//<checkout>/credentials/**)` is merged into
  `permissions.deny` of the target's `.claude/settings.local.json`, as Part 5.1's rules are (Rule 1; only this rule
  writes the checkout in the `//` form of code.claude.com/docs/en/permissions "Read and Edit", `C:\x` written
  `//c/x`). Then `python scripts/install_mode.py companion bind --path <checkout>` from the target root. Exit 0, or 3
  named in the report. Any other exit: where `companion show` then exits 10, Rule 9 stops with the bind's standard
  error quoted, the install left at stage 1; where it exits 0, the bind is run once more (D6 "Order and recovery") and
  Rule 9 goes on as after exit 0, the report naming any path still left. After exit 0 or 3, the checkout, as
  `companion show` prints it, is merged into `permissions.additionalDirectories` of that file; then the root
  instructions are recomposed with D9's paragraph and written again with `install_mode.py instructions --from`
  (Rule 1 merging the existing `CLAUDE.local.md`).
- **Part 11** gains item 17: `companion show` prints the checkout; `git -C <checkout> status --porcelain` prints
  nothing; its `HEAD` is the commit of `refs/remotes/origin/<branch>`, unless the bind exited 3, as the report names;
  the target's `.claude/settings.local.json` lists the checkout in `permissions.additionalDirectories` and holds its
  credentials deny rule; item 16 still prints nothing. The report's `## Situation` gains
  `- Companion: [<checkout> (created / bound) / none]`.

**Why the wrapper's `call` and not shipped code.** The forge suites send `repos/create-in-org` and
`tenant-scale#create-a-project` with privacy asserted on the answer (`test/forge/ephemeral.py` `REPOSITORY_CREATION`,
`FIELD_PRIVATE`; `test/forge_gitlab/ephemeral.py` `PROJECT_CREATION`, `FIELD_VISIBILITY`);
`repos/create-for-authenticated-user` is judged only by Rule 9's check of `private` in its answer. A
`companion create` command would add forge code and a token read to the install path. The question is the operator's
consent to the outward-facing creation (`continuous-work.md`, Exception 1) (DL-009).

## D11 — The spec gates look under the framework root first

`gate_tdd._resolve_spec_dir` and `gate_spec_stop._resolve_spec_root` gain one first candidate,
`ctx.framework_root / spec_value`, ahead of today's project directory, recorded worktree and value as given. With no
record the framework root is the project directory, so the first two candidates are one and the order is today's
(UB-3); under Kiro it is always the project directory. A relative `CURRENT_SPEC: .claude/specs/<feature>` recorded by
a bound session therefore resolves to the companion's spec, and an absolute value resolves as today. Both comments
keep stating the shared order (DL-010).

## D12 — The end-to-end check uses local bare repositories

No code this change adds calls a forge: the bind and the commit push over git to whatever `origin` the companion
checkout has. A local bare repository as each `origin` exercises the same `fetch`, `merge` and `push`, and the job
`installer-e2e` already runs local-repository checks on Ubuntu and Windows with no token. Setup's forge calls are
D10's creation and read records through the product wrapper; the forge suites assert the private creation of
`repos/create-in-org` and `tenant-scale#create-a-project` on ephemeral `sff-test-*` repositories (DL-011).

## Components

| Path | Change |
|---|---|
| `src/payload/scripts/install_mode.py` | `companion bind`, `show`, `commit` (D5 to D8); docstring USAGE, FILES, EXIT CODES |
| `src/payload/scripts/framework_settings.py` | `refuse_root`, `write_root_record` (D3) |
| `src/hooks/gate_tdd.py`, `src/hooks/gate_spec_stop.py` | the first resolver candidate (D11) |
| `prompts/setup-claude.txt` | Rule 9, Part 11 item 17, the report's `- Companion:` line (D10); the "Shipped Python" entry of `scripts/install_mode.py` |
| `templates/README.md` | the "Shipped Python" entry of `scripts/install_mode.py` |
| `clients/claude/commands/work-issue.md`, `clients/claude/agents/issue-work-orchestrator.md`, `clients/claude/agents/spec-conductor.md`, `clients/claude/commands/auto-work.md` | the bound branches (D9) |
| `src/payload/test/test_install_mode_companion.py` | new (Testing) |
| `src/payload/test/test_framework_settings.py` | extended (Testing) |
| `src/hooks/tests/test_tdd_gate.py`, `src/hooks/tests/test_stop_gates.py` | extended (Testing) |
| `test/test_companion_texts.py` | new (Testing) |
| `test/e2e_installer/e2e_companion.py` | new (End-to-end check) |
| `test/e2e_installer/pytest.ini` | comment names the companion check |
| `docs/forLLMConsumption.md` | the `install_mode.py` and framework-root bullets |

## Data flow

1. **Setup.** Rule 9's answer → an existing companion cloned beside the target → the stage-1 install of Rule 8 (with
   Part 5.3's wrapper: a new companion created and cloned, an existing one's privacy read) → the checkout's
   credentials deny rule in the target's local settings → `companion bind`: plan, copy into the companion, commit,
   merge, push, root record, deletes → the checkout in the target's local settings, `CLAUDE.local.md` rewritten with
   the paragraph.
2. **A session.** The launcher reads the record and starts the companion's dispatcher; state, settings and marker are
   read there (#182).
3. **An issue.** `companion show` → the spec directory under the companion → delegates write it →
   `companion commit --spec`: `target.json`, a commit of the spec and the changed memory files, merge, push → code
   commits and the batch push on the target branch, which holds no work product.
4. **A teammate.** Clones the target and the companion → stage 1 without the work products the companion holds →
   `companion bind` moves nothing and copies no runtime → the same flow; each `companion commit` merges the other's
   pushes.

## Error handling

| Condition | Result |
|---|---|
| A refusal of D6 steps 1 to 3, of D7 steps 1 and 2, or D7 step 3's merge in progress | exit 1, every reason listed, nothing written |
| A conflict of the plan, a path resolving out of its checkout | exit 1 naming every path, never its contents; nothing written |
| A copy whose read-back differs, a failed `git add`/`commit` (a hook that refuses) | exit 1 with git's exit status and folded standard error, the paths the add staged unstaged unless `MERGE_HEAD` is present; the target unchanged, no record; after a failed `add` or `commit`, a re-run completes while the target's files are as this one left them |
| A machine file the seeded `.gitignore` does not ignore | exit 1 naming the file; the target unchanged, no record; `P` keeps the seeded `.gitignore`, so a re-run is refused at D6 step 2 (AC-1.4) until the companion's ignore rules change |
| A failed fetch, a merge refused or stopped, a rejected or failed push | exit 3, the commit kept, no merge of its own left in progress, standard error as D5 states |
| The lock not taken within the bounded wait | exit 1 naming the lock |
| An unusable record at `show` or `commit` | exit 1, `FrameworkRootError`'s message |
| A failure inside D6 step 7 | exit 1; standard error names each path left in the target, whose bytes the companion holds, and `companion bind --path <checkout>`, the re-run that deletes them |

Unbinding is not provided: deleting the record sends #182's readers back to the target, where the moved work products
no longer are.

## Security considerations

- **Privacy.** A new companion is created with `private=true` or `visibility=private` and the answer checked; an
  existing one is bound only when the target's forge holds it and reports its `visibility` `private` (D10). Specs,
  ledger and map leave the machine only by the companion's push.
- **Credentials.** They move into the companion's ignored `credentials/`; the bind refuses a companion whose
  `.gitignore` does not ignore each machine file it moves (D6 step 2), and every commit names its paths, never a
  machine file. The target's settings deny the Read tool `<checkout>/credentials/**` by an absolute rule written
  before the bind (D10). No message prints file contents; a conflict names paths only. The `target` URL written to
  `target.json` and to the bind's commit message has its user information removed, so a token in the target's
  `origin` URL never reaches the companion.
- **Who chooses the code the hooks run.** The record already redirects the launcher (#182 security note); the bind
  makes the companion's committed runtime the code every bound contributor's hooks run, so write access to the
  companion is write access to those hooks, as write access to a committed install's target is today; and since
  `companion commit` merges a collaborator's runtime change without review, beside the moved credentials, it is access
  to every bound contributor's token. Privacy is judged once, by Rule 9; a bind run by hand pushes to whatever
  `origin` the checkout has. The `additionalDirectories` entry also loads the companion's skills, commands and
  subagents (`.claude/skills/`, `.claude/commands/`, `.claude/agents/`) into a bound session once the companion is
  trusted (code.claude.com/docs/en/permissions, "Load skills from a directory listed in `settings.local.json`"), so
  the same write access chooses them.
- **Input.** `--path` is refused unless absolute, and `--path` and `--target` are resolved and judged before use;
  `--spec` is one path part with no drive and no anchor, never `.`, `..` or `_workflow`, resolving directly under
  `P/.claude/specs`; every planned path and destination stays inside its checkout (D6 step 3); git runs with a fixed
  argv, no shell, `framework_settings.isolated_git_env()` (the `fetch` and `push` with
  `framework_update_check.listing_env()` and standard input closed) and a timeout, each call carrying a `# nosec B603`
  marker as `install_mode._is_tracked` does. No push uses `--force`.

## Testing strategy

Example tests for the finite layouts; one Hypothesis property where a criterion quantifies over an input domain (the
record writer over path texts). Every git call in a test passes `-C <its own temporary repository>` and the identity
options of `test_framework_update_check_e2e.UpdateProject.identity`; remotes are local bare repositories. The scripts'
git keeps the host's configuration, so each companion checkout a test or the end-to-end check makes (the only
checkouts the scripts commit and merge in) gets, by `git config` in that checkout, `user.name`, `user.email`,
`commit.gpgSign false` and `core.hooksPath` naming an empty directory (for the failed-commit clause, the directory of
its refusing `pre-commit` hook), as `test_framework_update_issue.py` `World` configures its project clone
(`configure_identity`, #95 design D9).

| Test | Covers |
|---|---|
| `src/payload/test/test_install_mode_companion.py` (new): **bind refusals** — a committed install; a linked worktree as the working directory; a target clone without `origin`; a relative path; a path with a part ending in a space; a non-checkout; a subdirectory of another clone's checkout; a worktree of the target as the companion; the companion inside the target and the target inside the companion; no `origin`; a companion on no branch; a `.gitignore` that does not ignore `credentials/x`, one that does not ignore `config/framework.local.json` (each once with the target holding both files and once with neither), one of `/credentials/*` and `!/credentials/team-token.txt`, the target holding `credentials/team-token.txt`, refused naming that file, one that does not ignore `.claude/agent-state/x`; a record naming another checkout — each exit 1 naming the reason, the target's files, exclude file and common directory unchanged, the companion's status unchanged | AC-1.4, UB-1 |
| same module: **the move**, seeding the map, the lessons, the ledger, a `docs/archive/` file, `config/framework.json`, `config/delivery.json` and the marker — absent → moved; the same bytes → dropped from the target; other bytes in two paths → exit 1 naming both, nothing moved, no record; a `credentials` directory link (a junction on Windows, a symlink elsewhere, as `test_framework_installer_project.py` `make_directory_link` makes one) → exit 1 naming it, nothing moved; a spec in a linked worktree moved with that worktree's ref; a spec in a detached worktree refused; a tracked `docs/forLLMConsumption.md` of the target untouched; the runtime copied into a companion without a dispatcher and not into one with it, the target keeping its copy; credentials moved, ignored and absent from every companion commit; after a completed bind the clone's exclude file unchanged; after a completed bind, a moved work product put back in the target with its bytes (the state a failed step 7 leaves) → a second bind exits 0, deletes it, makes no commit, the record unchanged; a failed commit (a `pre-commit` hook of the companion that exits 1) → no record, nothing staged, and once the hook is removed a re-run commits the copies, then records and deletes; a record write that raises (`write_root_record` replaced, as `test_install_mode.py` replaces `add_excludes`, by a function raising `FrameworkRootError`) → exit 1, every moved file still in the target with its bytes, the companion's commit kept; an `origin` naming a missing directory → exit 3, record written, commit kept | AC-1.2, AC-4.1, AC-5.1, AC-5.2, AC-3.1, UB-4 |
| same module: **show** — exit 0 printing the checkout from the main checkout and a linked worktree; 10 with no record; 1 with an unusable record | AC-1.3, UB-2 |
| same module: **commit**, changing each of the map, the lessons, the ledger, a `docs/archive/` file, `config/framework.json` and `config/delivery.json` — `git show <commit>:.claude/specs/<slug>/target.json` holds the stripped URL of an `origin` carrying user information and of an scp-like `origin`, the ref and the commit; the commit holds the spec and the changed memory files only, another spec directory and a file staged outside the paths left out; a teammate's pushed ledger row merged by union and pushed; a conflicting map edit → exit 3, commit kept, no `MERGE_HEAD`, the origin's branch still the teammate's commit; a staged path outside the commit with a teammate's push to merge → exit 3, commit kept, no `MERGE_HEAD`, that path still staged with its bytes; refusals of a slug with `/`, `..`, `_workflow`, `C:`, a missing spec, a checkout of another clone, a detached checkout, a clone without `origin`, an unbound clone, a merge in progress, run with `--spec` and a changed spec (its staged resolution unchanged, no other path staged, the spec's `target.json` unchanged, standard error naming the merge) — each exit 1, nothing committed; a held lock → exit 1 naming it | AC-2.3, AC-3.1, AC-4.1, AC-4.2 |
| `src/payload/test/test_framework_settings.py` (extended): `write_root_record` round-trip through `framework_roots`; refusals of a relative path, a non-printable character, a part ending in a space or a period, a missing directory — `FrameworkRootError` naming the path, nothing written; **property** over path texts (printable ASCII, spaces, periods, non-ASCII, line ends): the writer writes exactly when `framework_roots` reads the written text back as that root | AC-1.2 |
| `src/hooks/tests/test_tdd_gate.py`, `src/hooks/tests/test_stop_gates.py` (extended): a record naming a root whose `.claude/specs/s/` holds red evidence and a relative `CURRENT_SPEC` → the push gate blocks and the stop gate refuses on that spec; a spec in both roots → the root's is judged; the same record under the Kiro host → the project directory's spec is judged; no record → today's verdicts | AC-2.2, UB-3, UB-5 |
| `test/test_companion_texts.py` (new): Rule 9 follows Rule 8 and names the no-commit mode first; one question block of at most five lines, options `a new companion (Recommended)`, `an existing companion`, `this clone only` in that order; the sentence asking nothing with no forge; `git clone` before `companion bind`; `Read(//<checkout>/credentials/**)` before `companion bind --path`, `additionalDirectories` after it; the two creation records with their privacy field, and the sentence stopping Rule 9 when the answer's `private` is not `true` or its `visibility` not `private`; the two read records with `--path` and `visibility`, and the sentence binding no existing companion the target's forge does not hold and report private; `companion bind --path`, the bind run once more where `companion show` exits 0 after it failed, `-companion`, "held by the companion", `additionalDirectories` and `Read(//<checkout>/credentials/**)`, item 17, the `- Companion:` line, D9's paragraph; the bound branches of D9 in each file (`companion show`, `companion commit --spec`, "nothing is added or committed in the worktree", `code-merge-reviewer`); Rule 8's folded section equal to a `RULE_8_TEXT` taken from this change's base, as `test/test_install_mode_texts.py` `test_rules_6_and_7_keep_their_reviewed_text` pins Rules 6 and 7; `test/test_install_mode_texts.py` unchanged | AC-1.1, AC-2.2, AC-3.2, UB-2, UB-5 |
| `test/e2e_installer/e2e_companion.py` (new) | AC-6.1 |

The existing suites of `install_mode.py` (`src/payload/test/test_install_mode.py`, `e2e_install_mode.py`) run unchanged
(UB-4); `test/test_framework_root_agreement.py` runs unchanged (the readers are untouched).

## End-to-end check

`test/e2e_installer/e2e_companion.py`, collected by `test/e2e_installer/pytest.ini`, run by `installer-e2e` of
`.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest` with
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. It loads `test_framework_update_check_e2e.py`
by path for `run_bounded`, `child_environment` and `UpdateProject.identity`, as `e2e_install_mode.py` does, runs
every git call with an empty `core.excludesFile` (`FixtureGit`'s rule) and configures each companion checkout as
§ Testing strategy states. Every script runs as a `sys.executable` child.

1. **World.** Bare `target-origin.git` with one commit on `main`, cloned as `target`; bare `companion-origin.git`,
   empty, cloned as `target-companion` beside it.
2. **Stage 1 in `target`**, by its command lines as `e2e_install_mode.py` does: `set --mode no-commit`, `exclude`
   with Rule 8's entry for every path this step and its scripts write (`/.claude`, each copied file under `scripts/`,
   `/config/framework.json`, `/docs/forLLMConsumption.md`, `/docs/lessons-learned.md`, `/docs/findings-ledger.md`,
   `/credentials`, `__pycache__/`), the copies of `src/hooks/*.py` to `.claude/hooks/` and of `src/payload/scripts/`
   to `scripts/`, `framework_settings.py set delivery.host github`, `marker --line`, a map file,
   `memory_compile.py ledger add` and `lesson add`, a spec `.claude/specs/feature-a/`, a linked worktree on
   `issue-1-a` holding `.claude/specs/issue-1-a/`, and `credentials/github-pat.txt`. Every work product's bytes are
   kept.
3. **The move.** `companion bind --path <target-companion>` from `target`: exit 0; each work product and spec in the
   companion with its kept bytes and absent from both target trees; each moved spec's `target.json`, read with
   `git show <commit>:.claude/specs/<slug>/target.json` from the bind's commit, names its checkout's ref and commit;
   the runtime committed; `credentials/github-pat.txt` present in the companion and not in
   `git ls-files`; `companion show` prints the checkout from `target` and the worktree; `companion-origin.git`'s
   branch is the companion's `HEAD`.
4. **Bound work.** A worktree on `issue-2-b` from `origin/main`; `<target-companion>/.claude/specs/issue-2-b/` written;
   `ledger add`, `lesson add` and `framework_settings.py set update.mode off` from `target` (each in the companion,
   none in `target`); `companion commit --spec issue-2-b --target <worktree> --message-file <file outside the
   target>`: exit 0, the commit's paths exactly the spec, the ledger, the lessons and `config/framework.json`,
   `git show <commit>:.claude/specs/issue-2-b/target.json` naming `target-origin.git`, `refs/heads/issue-2-b` and the
   worktree's commit, pushed.
5. **A gate.** One `PreToolUse` event through the real launcher from `target`, as `e2e_framework_root.py` step 3
   does: its decision line lands under `<target-companion>/.claude/agent-state/`.
6. **A target commit.** In the `issue-2-b` worktree a code file and a file at each of
   `.claude/specs/issue-2-b/stray.md` and `docs/findings-ledger.md`; `git add -A`, a commit and a push to
   `target-origin.git`: no commit of any `target-origin.git` branch names a work-product path (`git log --name-only`).
7. **A teammate.** `target-b` cloned from `target-origin.git`, `target-b-companion` from `companion-origin.git`; stage 1
   in `target-b` without the work products and without `credentials/`; `companion bind`: exit 0, nothing moved, nothing copied; a spec
   `issue-3-c` and a ledger row committed from `target-b`; then a ledger row and a `companion commit` from `target`:
   it merges `target-b`'s push and pushes, and `companion-origin.git` holds both contributors' specs and both rows.
8. **Clean trees.** `git status --porcelain --untracked-files=all` prints nothing in `target`, its worktrees,
   `target-b` and both companion checkouts.

Before the change step 3 exits 2 (`install_mode.py` has no `companion` command): the check is red for the reason it
exists.

## Acceptance criteria mapping

| Criterion | Where satisfied | Tests |
|---|---|---|
| AC-1.1 | D10 | `test_companion_texts.py` |
| AC-1.2 | D3, D6 step 7 | `test_install_mode_companion.py` (move), `test_framework_settings.py`, E2E step 3 |
| AC-1.3 | D5 | `test_install_mode_companion.py` (show), E2E step 3 |
| AC-1.4 | D6 steps 1 and 2 | `test_install_mode_companion.py` (refusals) |
| AC-2.1 | D4 (#182 readers) | E2E step 4 |
| AC-2.2 | D9, D11 | `test_companion_texts.py`, `test_tdd_gate.py`, `test_stop_gates.py` |
| AC-2.3 | D7 step 5 | `test_install_mode_companion.py` (commit), E2E step 4 |
| AC-2.4 | D1, D6 | E2E step 8 |
| AC-3.1 | D7 step 6, D6 step 6 | `test_install_mode_companion.py`, E2E steps 3, 4, 7 |
| AC-3.2 | D9 | `test_companion_texts.py` |
| AC-3.3 | D1, D9 | E2E step 6 |
| AC-4.1 | D8 | `test_install_mode_companion.py`, E2E steps 3 and 4 |
| AC-4.2 | D6 step 3, D7 step 1 | `test_install_mode_companion.py` |
| AC-5.1 | D6 | `test_install_mode_companion.py` (move), E2E step 3 |
| AC-5.2 | D6 step 3 | `test_install_mode_companion.py` (move) |
| AC-6.1 | End-to-end check | `e2e_companion.py` |
| UB-1 | D6 step 1 | refusals row |
| UB-2 | D5, D9 | show row, `test_companion_texts.py`, `test/test_remote_sync_texts.py` unchanged |
| UB-3 | D11 | `test_tdd_gate.py`, `test_stop_gates.py` |
| UB-4 | D4, D6 | the unchanged `install_mode` suites, the move row (exclude file), E2E step 6 |
| UB-5 | D10, D11 | `test_install_mode_texts.py` unchanged, `test_companion_texts.py` (`RULE_8_TEXT`), the gate rows (Kiro host) |

## Documentation to update

- `docs/forLLMConsumption.md`: the `install_mode.py` bullet names `companion bind`, `show`, `commit`, `target.json` and
  Rule 9; the framework-root bullet's "Nothing writes the record yet (#174)" becomes "`install_mode.py companion bind`
  writes it".
- `install_mode.py` docstring: USAGE, FILES (`framework-root.json` written, `companion.lock`, `target.json`), EXIT
  CODES 3 and 10, and the import sentence naming `suite_semaphore`. `framework_settings.py` docstring: the writer
  beside the resolver.
- `templates/README.md` and `prompts/setup-claude.txt` "Shipped Python": the `scripts/install_mode.py` entry names
  the companion commands and Rule 9, its `templates/README.md` cell still starting "Always".
- `test/e2e_installer/pytest.ini` comment: the installer's, the framework root's and the companion's checks.
- The next promotion gives `src/payload/test/test_install_mode_companion.py` a `not_installed` entry, as #182 noted
  for its new payload test.

## Residuals

As `requirements.md` § Residuals.
