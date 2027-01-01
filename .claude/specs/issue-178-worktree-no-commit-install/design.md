# Design — issue #178: give framework-created worktrees a working no-commit install

Tier: M (DL-001). Satisfies `requirements.md` AC-1.1 to AC-7.2 and UB-1 to UB-5, nothing more. Inputs:
`research/worktree-install.md`, `research/issue-body.md`, `decisions/decision-log.md`.

## User Prompts

Verbatim from `prompts.md`, 2026-12-31, the run that picked #178:

> User (the /auto-work command): work the open-issue backlog autonomously, end to end, following
> `.claude/agents/issue-work-orchestrator.md`.

The issue's own ask (verbatim, from #178):

> In the no-commit mode the framework files are untracked. A linked worktree is a fresh checkout, so the per-issue
> worktree the framework creates off `origin/<main>` holds no `.claude/hooks`, `.claude/rules`, `scripts/` or local
> settings file. In that mode a worktree the framework creates must carry a working install, placed by a copy or link
> step after `git worktree add` and removed with the worktree. Claude Code only (Kiro is undecided on #166).

The operator's prompt on parent #166 that created the issue:

> Split 166 into child issues using the issue intake agent

## Overview

One new verb of the shipped `install_mode.py`, `worktree-install --path WORKTREE`, is the step. Run from the top of
the main checkout, it copies the hidden install's `.claude/hooks/`, `.claude/rules/` and hidden files under
`scripts/` into a linked worktree of the same clone at the same paths and, where Claude Code keeps the local settings
file with the worktree (Windows), writes the worktree's `.claude/settings.local.json` from the main checkout's with
its temp-directory values re-pointed. It judges everything before it writes anything, and undoes its own writes when
a write fails. Every carried path is matched by an anchored line of the clone's one exclude file, and the step confirms
with `git check-ignore` that it is ignored in the worktree: the worktree's status stays empty and a plain
`git worktree remove` deletes it with the worktree — no teardown verb. `/work-issue` Step 3 and the orchestrator's
`## PREPARE` step 2 run the step right after their `git worktree add` when `install_mode.py get` prints `no-commit`;
every teardown text states that the removal takes the carried install with it; the setup prompt drops #178 from Rule
8's not-yet-available list and names the step.

Nothing under `src/hooks/` changes: `hooks.LAUNCHER`, `installed_project_dir`, `registration`, `selftest`,
`hooklib.local_settings_file` and `gate_claim.WORKTREE_ADD_RE` are used as they are. Nothing in the clone's git common
directory is written. E2E: `test/e2e_installer/e2e_worktree_install.py`, run by the `installer-e2e` job of
`.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest`.

## Components

### D1 — The step: `install_mode.py worktree-install --path WORKTREE`

Files: `src/payload/scripts/install_mode.py`.

Symbols: `CMD_WORKTREE_INSTALL = "worktree-install"`, registered in `_parser` with `_add_command`; its option is the
existing `OPTION_PATH` (`--path`, `DEST_PATH`), metavar `WORKTREE`; handler `_command_worktree_install`; request
`worktree_request`; plan `worktree_plan`; writes `place_worktree`; output `LINE_PLACED = "placed {path}"` and
`LINE_INSTALLED = "installed {worktree}"`. The module docstring gains the verb under USAGE and its reasons under
REFUSALS; EXIT CODES keeps its codes and gains, for worktree-install, a failed write or read-back (the run's writes
undone, or each path `_undo` could not delete named); the docstring's first line names the worktree install.

Behaviour, from the working directory (the session's directory, the main checkout's top):

1. `worktree_request` judges the clone (Error handling, refusals R1 to R3): the working directory is the top of the
   main checkout of its clone; `read_mode` is `no-commit`; `--path`, resolved against the working directory, is a
   linked worktree of this clone, listed by `_working_trees` and not its first (main) entry.
2. `worktree_plan` surveys the main checkout (D3, D4), judges each source (R4 to R6), reads the bytes of each source
   it keeps into memory (`_read_bytes`; the Windows settings file then judged by R9), and judges each destination
   under the worktree (R7, R8). Every reason found is collected (`_collected`) and refused together.
3. `place_worktree` writes each planned file (D5); on success it prints one `placed <relative path>` line per file in
   plan order, then `installed <worktree, forward slashes>`, and exits 0.

The readers this verb shares with `companion bind` — `CheckoutWalk`, `found_set`, `_tracked`, `_working_trees`,
`_read_bytes` and the main-top judgement of `_refuse_not_main_top` (factored into `_main_top_problem`, which returns
the reason or None) — take a keyword `command` naming the running verb in their messages; its default is
`companion bind`, so the bind's messages and behaviour are unchanged. `worktree_request` and `worktree_plan` collect
(`_collected`) every error these readers raise into the one `WorktreeRefusalError`, so no companion class leaves
`worktree-install`. The request and parse of `ignore_problems` are factored into `_unignored(*, checkout, paths,
command)`, which both verbs call: it returns the paths `git -C <checkout> check-ignore` does not report ignored, and a
failed run raises an `InstallModeError` holding the line `ignore_problems` writes for it today (`GitRun.failure()`
named), `command` in place of `companion bind`. `ignore_problems` keeps its probes and its reasons, and
collects `_unignored`'s error into its returned list (`_collected`), so a failed run is its one reason, as today; R8
calls `_unignored` once over the planned destinations only.

Decision: a verb of `install_mode.py`.
Alternatives considered:
- A new script `scripts/worktree_install.py`: it needs its own Part 5.3 copy and exclude entry in
  `prompts/setup-claude.txt` and a toolchain manifest entry, and it repeats `hidden_paths`, `found_set` and the
  main-top judgement, which live in `install_mode.py` (the hidden install's reader since #180).
- A `hooks.py` subcommand: the dispatcher serves the Claude Code harness and reads nothing of the exclude file; and
  `hooks.HERE` is the directory of the copy that runs, so the main checkout's dispatcher would judge itself.
- A shell copy line in the flow texts, as `prompts/update.txt` "## Settings: config/framework.json (issue 91)" copies
  one file: not one command on Windows and Linux, it names no failing path (AC-4.1), refuses no tracked path (AC-6.2),
  and the end-to-end check could not run the flows' step (AC-1.3).
- `.worktreeinclude`: not honoured for a plain `git worktree add` (requirements, Open questions resolved 2).

### D2 — Copy, not link

The step writes regular files and real directories; it creates no symbolic link, junction or hard link.

Decision: copy. The evidence (`research/worktree-install.md` §5):
- A directory symlink at `<worktree>/.claude` makes Claude Code refuse to create a worktree there
  (code.claude.com/docs/en/worktrees, "Worktree creation fails on a symlinked path"; AC-6.1); `.claude/worktrees/`
  lies inside `.claude/`, so a linked `<worktree>/.claude` would hold the worktree itself.
- A `.claude/rules/` symlink to the main checkout is an external import that loads only after approval and then only
  rules without `paths`, and Edit and Write refuse to write through a link (code.claude.com/docs/en/memory).
- A linked dispatcher: `hooks.HERE` is `Path(__file__).resolve().parent`, so `hooks.installed_project_dir` names the
  main checkout and `selftest` judges the main checkout's registration, not the worktree's (AC-2.1 on Windows).
- Windows symlinks need SeCreateSymbolicLinkPrivilege or Developer Mode (docs.python.org/3/library/os.html,
  `os.symlink`).
- A junction: directories only; Python's `os` offers no call that creates one; before Git for Windows PR #6151
  (github.com/git-for-windows/git/pull/6151) `git worktree remove` traversed a junction and deleted its target's
  content, which breaks AC-3.3.
- A hard link: a change through one link is visible through every link
  (learn.microsoft.com/en-us/windows/win32/fileio/hard-links-and-junctions), so a worktree edit changes the main
  install (AC-3.3).
A copy needs no privilege on any OS, isolates the main install, and goes with a plain `git worktree remove` (D6). It
is a snapshot of the main install at the step; refreshing it is #183 (requirements, Out of scope).

### D3 — The carried set

`carried_roots(*, clone)` returns `_runtime_roots(clone=clone)` — `HOOKS_RELATIVE` (`.claude/hooks`), then each
`hidden_paths` entry that is `scripts` or lies under it — followed by `RULES_RELATIVE = f"{CLAUDE_DIR_NAME}/rules"`.
`found_set(checkout=<main>, roots=carried_roots(...), command=...)` walks them (`CheckoutWalk`: `__pycache__` never
entered; a path that resolves out of the main checkout is named and never read) and drops every path the main
checkout tracks. A kept file is carried only where it lies at or under an entry `hidden_paths` lists; one that does
not is refused (R6), because only an anchored line of the shared exclude file makes it ignored in the worktree (D6).

Decision: the minimum of DL-004 and nothing else.
- Carried: the untracked files under `.claude/hooks/` (the dispatcher, the library, the gates, `CONTRACT_VERSION`,
  `hooks.config.json` — what `selftest` copies and judges), under `.claude/rules/`, and under each hidden `scripts/`
  entry (`install_mode.py` with the modules it imports, `run_tests.py`, `run_checks.py`, `ci_outage_mode.py`, the
  commands the flows run as `cd <worktree> && …`); on Windows the local settings file (D4).
- Never walked: `.claude/worktrees/`, `.claude/agent-state/`, `.claude/specs/` (AC-6.4), because no carried root
  lies there.
- Not carried, `credentials/` (AC-6.3): no command the flows run with the worktree as working directory reads a
  credential. The only readers are the wrappers (`github_wrapper.CREDENTIALS_FILE`, `gitlab_wrapper`) and
  `merge_steward.py` through them; the GitHub wrapper reads the origin from the working directory's `.git/config`
  (`github_wrapper.GIT_CONFIG_FILE`, `_detect_repo`), which a linked worktree does not have, so the flows run it from
  the session's directory. The design therefore names no command under AC-6.3's exception.
- Not carried, the git hooks: the hook directory, its chain record and `core.hooksPath` are the common directory's
  (research §1; `PrePushHook` reads the framework root from it).
- Not carried, `.claude/agents`, `.claude/commands`, `.claude/skills`: read through from the main checkout
  (code.claude.com/docs/en/worktrees, "What worktrees share with the main checkout"; DL-004). The read-through holds
  where the worktree has no such directory at its root: the step creates none of them, and a branch that tracks one of
  them loads only its own copy, which is outside this ask.
- Not carried, `CLAUDE.local.md`, `.claude/docs/`, `.mcp.json`, `config/framework.json`, `.claude/FRAMEWORK_COMMIT`:
  `selftest` reads none of them and no command the flows run in the worktree needs one (of the settings module
  `run_checks.py` calls only `framework_settings.framework_roots`; `run_tests.py` reads the mode record and
  `hidden_paths`). A copied
  `CLAUDE.local.md` would load beside the main checkout's, which the directory walk above a nested worktree reaches
  (code.claude.com/docs/en/memory; research Open point 2).

### D4 — The local settings file on Windows

Symbols: `LOCAL_SETTINGS_RELATIVE = f"{CLAUDE_DIR_NAME}/settings.local.json"`;
`LOCAL_SETTINGS_PER_WORKTREE = os.name == framework_settings.WINDOWS_OS_NAME`, the rule of
`hooklib._local_settings_root` and of code.claude.com/docs/en/settings ("Where Claude Code keeps the local file in a
git repository"), a module constant the unit tests set to exercise both branches on any OS; `FIELD_ENV = "env"`;
`TEMP_VARIABLES = ("TMPDIR", "TEMP", "TMP")`; `SCOPED_TEMP_PARTS = (SCRATCH_DIR_NAME, "os-temp")`;
`local_settings_bytes(*, data, worktree, name)`.

Where `LOCAL_SETTINGS_PER_WORKTREE` holds, the plan adds one file: `local_settings_bytes` of the main checkout's
`.claude/settings.local.json` (which must lie at or under a `hidden_paths` entry, R6). The main checkout's file is
read as UTF-8 JSON and must be an object (R9). The written object is that object with its members in their order;
where its `env` member is an object, each of `TEMP_VARIABLES` it holds is replaced by
`str(<worktree resolved> / "tmp" / "os-temp")`, the form `gate_scoped_temp.run` writes (`str(scoped.resolve())`); no
variable is added, and every other member — the full local registration in `hooks`, `permissions` — is kept as it is.
It is serialized as JSON with indent 2, members unsorted and a final line feed, which is the object
`hooks.local_registration` writes. That writer's text mode gives CRLF line ends on Windows; every reader parses the
JSON, so the line ends do not matter, and the tests compare parsed objects. The registration holds no path
(`hooks.registration_block(no_commit=True)`: `<interpreter> -I -X utf8 -c <LAUNCHER> <event> --no-commit`), so it is
valid in the worktree as written. The temp directory itself is not created:
`gate_scoped_temp.run` creates it at the first session start there.

Elsewhere the step writes no local settings file: Claude Code and `hooklib.local_settings_file` read the main
checkout's for a linked worktree, and `selftest` judges that file.

Decision: re-point the copied file (AC-2.5). Alternatives considered: run `hooks.py registration --local --no-commit`
in the worktree (writes the registration but not `permissions`, and needs a working hook interpreter at the step);
write the file on every OS (a file no reader reads on macOS and Linux).

### D5 — Judge first, write second, undo on failure

`worktree_plan` returns a `WorktreePlan` (Data and records) only when no reason R4 to R9 was found. Every destination
is `<worktree>/<relative>`, the relative path a `CheckoutWalk` path; a carried path holding a `..` part is refused
(R5). A destination is planned only where nothing is there (`_holds` false), the worktree does not track it, its
nearest existing parent (`_nearest_existing`), resolved, is a directory equal to that parent's own path under the
resolved worktree (no link or `..` on the path), and `git check-ignore` in the worktree reports it ignored (R7, R8).
The plan records, deepest first, each directory on a destination's path below the worktree's top that does not exist
yet.

`place_worktree` writes each file with `_write` (`framework_settings.write_atomically`: a temporary file beside the
destination, fsync, replace; a failed write removes its temporary file) and reads it back. Each file is written
owner-only on POSIX (the mode `mkstemp` gives) and the source's mode is not copied: no carried file is executed
directly, and AC-2.3 compares bytes. On the first write or read-back that fails it calls `_undo`: every file this run
wrote is deleted, last first, then every directory the plan recorded that is now empty, deepest first; then it raises
`WorktreePlaceError`. A deletion that fails is named, never retried. The worktree is left as `git worktree add` made
it, which is what DL-005's removal then takes away.

Decision: refuse an existing destination rather than overwrite or accept equal bytes. Alternative: hold a destination
with equal bytes, as `_planned` does for `companion bind` (a re-run writes nothing). Rejected: a flow never re-runs
the step — a non-zero step removes the worktree (AC-4.2) — and a fresh worktree holds no carried path.

### D6 — Teardown: a plain `git worktree remove`, no verb

`git worktree remove` checks cleanliness with `status --porcelain --ignore-submodules=none --untracked-files=normal`,
without `--ignored`, and then deletes the work tree with `remove_dir_recursively` (`builtin/worktree.c`
`check_clean_worktree`, `delete_git_work_tree`, github.com/git/git master; git-scm.com/docs/git-worktree "remove").
The exclude file is the common directory's and serves every worktree (git-scm.com/docs/gitrepository-layout
`info`; git-scm.com/docs/gitignore). Every carried file lies under an anchored entry (D3), and R8 has confirmed with
`git check-ignore` in the worktree that it is ignored, so it does not block a plain removal (AC-3.2) and is deleted
with the directory (AC-3.1); being copies, nothing outside the worktree is reached (AC-3.3). gitignore(5), PATTERN
FORMAT: patterns of `$GIT_COMMON_DIR/info/exclude` "are treated as if they are specified at the root of the working
tree, i.e. a leading "/" in such patterns anchors the match at the root of the repository", so each anchored entry
anchors at the linked worktree's top; the end-to-end check asserts it.

Decision: no teardown verb; the teardown texts keep today's commands (UB-1). Alternative: a `worktree-uninstall` verb
deleting the carried files before the removal — it adds a command to four teardowns and protects nothing git does not
already delete.

### D7 — The flow texts

Files: `clients/claude/commands/work-issue.md`, `clients/claude/agents/issue-work-orchestrator.md`,
`clients/claude/commands/close-session.md`.

The step's text, the same in both creation sites (AC-1.3, AC-7.1), placed directly after the `git worktree add`
command and before every command the site names after it:
- the condition: `python scripts/install_mode.py get`, run from the session's directory; it prints `no-commit` → run
  `python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<X>` from the session's directory,
  as its own command, before any other command runs in the worktree — its venv included — and before any delegate is
  dispatched for it (AC-1.1), whether or not a companion is bound (AC-1.2); it prints `committed` or
  `not-installed` → no step, as today (UB-1);
- the failure path (AC-4.2): `get` or the step exits non-zero → run no other command in the worktree and dispatch no
  delegate for it; remove it and its branch as the site's teardown does (`git worktree remove
  .claude/worktrees/issue-<X>`, `--force` only where git refuses because the step was stopped mid-write — nothing but
  the step has run there — then `git branch -D issue-<X>-<slug>`); escalate once as for a hard blocker, quoting the
  standard error on the issue.

Sites:
- `work-issue.md` "Step 3: Worktree off freshly-fetched `origin/<main>`": a new bullet directly after the
  `git worktree add` bullet, before the `WORKTREE`/`BRANCH` record bullet and the per-worktree venv bullet; its
  escalation is "Escalation and the ambiguous-issue path".
- `issue-work-orchestrator.md` `## PREPARE` step 2: the same sentences directly after the `git worktree add …`
  command sentence, before "Resolve and record"; step 3 (the venv) follows; no step is renumbered; its escalation is
  `# Escalation`.
- The rework worktree "cut from `origin/<main>`" — `work-issue.md` Step 8 (`verification: session`) and
  `## MERGE_CLEANUP` step 4 — gains "as Step 3 cuts it" / "as PREPARE step 2 cuts it", so the step runs there too
  (AC-1.1, the Glossary's per-issue worktree).

Teardowns (AC-7.1): each removal sentence gains one clause, in the no-commit mode the removal takes the worktree's
carried install with it, every carried path being excluded, so the plain removal succeeds; no command is added or
changed (UB-1): `work-issue.md` "Close out — every mode" and the first bullet of "Escalation and the
ambiguous-issue path"; `## MERGE_CLEANUP` step 2; `## HAND_OFF` step 4's parenthesis ("worktree, with its carried
install"); `close-session.md` "Step 6 — Your worktree, branch, lock AND claim markers are gone".

### D8 — The setup prompt

File: `prompts/setup-claude.txt`.
- Rule 8, the sentence "The no-commit mode also lacks capabilities …": "the per-issue worktree's install (#178), "
  is removed; the update (#183) and the work session (#172) stay (AC-7.2).
- Part 13's paragraph "Per issue the orchestrator works in a git worktree under `.claude/worktrees/issue-<n>/`" and
  the `/work-issue` mode's item 3 "**Per-issue worktree for parallel work.**" each gain one sentence: in the no-commit
  mode (Rule 8) the flows run `python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<n>` right
  after that `git worktree add`, which copies the hidden install into the worktree, and the worktree's removal takes it
  with it.

### D9 — The `claim-before-worktree` gate (UB-4)

`gate_claim.run` searches the Bash command text with `WORKTREE_ADD_RE` (`git\s.*worktree\s+add`). The step never
creates a worktree: it takes one `git worktree add` already made, so each flow's `git worktree add` stays a literal
command of its own text, which the gate sees and blocks until the claim is visible. The step's command line
(`python scripts/install_mode.py worktree-install --path .claude/worktrees/issue-<X>`) holds no `git` word followed by
whitespace, so the gate allows it and asks no tracker. `gate_claim.py` does not change.

### D10 — The map

File: `docs/forLLMConsumption.md`: the `install_mode.py` entry names `worktree-install --path WORKTREE` in one
sentence, and the `installer-e2e` sentence names `test/e2e_installer/e2e_worktree_install.py`.

## Data and records

No record is added. What the step reads and writes:

| Path | Read | Written |
|---|---|---|
| `<common>/framework-install-mode.json` | `read_mode` | never |
| `<common>/info/exclude` | `hidden_paths` | never |
| `<common>/framework-root.json`, `framework-hooks/` | never | never (UB-3) |
| `<common>/framework-hooks-chain.json`, `core.hooksPath` | never | never (UB-3) |
| `git worktree list --porcelain`, `git rev-parse --show-toplevel`/`--absolute-git-dir` | yes | never |
| `git ls-files` in both checkouts, `git check-ignore` in the worktree (`run_git`, `isolated_git_env`) | yes | never |
| the main checkout's carried files (on Windows also `.claude/settings.local.json`) | bytes, once, at the plan | never |
| `<worktree>/<relative>` for each planned file | read back | once |

In memory (frozen dataclasses of `install_mode.py`): `CarriedFile(relative: str, data: bytes)`;
`WorktreeRequest(clone: Clone, worktree: Path)` (`worktree` resolved); `WorktreePlan(request: WorktreeRequest,
files: Tuple[CarriedFile, ...], created: Tuple[Path, ...])`, `files` in `found_set` order with the settings file
last, `created` deepest first.

Standard output on exit 0: `placed <relative>` per file, then `installed <worktree>`. Exit codes, as the module's:
0 done; 1 an install-mode error, each reason on its own standard-error line; 2 a usage error (argparse's own).

## Error handling

Errors (each an `InstallModeError`, so `main` logs its `details` one per line and exits 1, no traceback):
`WorktreeInstallError(InstallModeError)`, the base; `WorktreeRefusalError(WorktreeInstallError)`, a refusal before any
write, `details` every reason; `WorktreePlaceError(WorktreeInstallError)`, a failed write or read-back after `_undo`.

Refusals, all collected, each line starting `worktree-install:` and naming its path; one of them writes nothing:
- R1 the working directory is not the top of the main checkout of its clone (`_main_top_problem`), or not in git;
- R2 the install state is not `no-commit` (the state named: `committed`, `not-installed`, or the record's error);
- R3 `--path` resolves to no linked worktree of this clone (not listed by `git worktree list`, or the main checkout);
- R4 the main checkout holds no `.claude/hooks/hooks.py` file (no install to carry);
- R5 a carried source whose relative path holds a `..` part, or whose resolved path is not
  `<main checkout resolved>/<relative>` as the OS compares paths (it resolves out of the main checkout, or a link inside
  it points elsewhere), named and never read — judged in `worktree_plan`, so `CheckoutWalk` and `companion bind` are
  unchanged;
- R6 a carried source lies under no `hidden_paths` entry;
- R7 a destination the worktree tracks (`_tracked` in the worktree over the carried roots; AC-6.2);
- R8 a destination where anything exists, or whose nearest existing parent, resolved, is not its own path under the
  resolved worktree (a link or a `..` on the path) or is no directory, or that `git -C <worktree> check-ignore --stdin
  -z` does not report ignored (`_unignored`, D1, called once over the planned destinations only; `ignore_problems`
  and its probes are not used);
- R9 on Windows, the main checkout's `.claude/settings.local.json` missing, unreadable, not UTF-8 JSON or not an
  object.
A git call that fails or does not finish is a reason naming its command (`GitRun.failure`).

A failed write or read-back (AC-4.1): standard error names the destination and the OS or settings error, then
`worktree-install: nothing placed remains in <worktree>`, or one line per file or directory `_undo` could not
delete. A step stopped from outside (a killed process) can leave a temporary file beside a destination; the flows'
failure path removes the worktree with `--force` where git then refuses (D7).

The flows read only the exit status and quote standard error (AC-4.2, D7).

## Correctness Properties

- **P-1.1** (AC-1.1, AC-1.2, AC-1.3, AC-7.1, UB-1) In `work-issue.md` Step 3 and in `## PREPARE` step 2 the `get`
  condition, then the step's command, lie after the `git worktree add` command and before every command the passage
  names after it, with "before any other command" and "delegate"; `no-commit` → the step, `committed` or
  `not-installed` → no step (UB-1), whether or not a companion is bound (AC-1.2). The rework sentence of
  `work-issue.md` Step 8 ("a FRESH worktree cut from `origin/<main>`") names "as Step 3 cuts it", and that of
  `## MERGE_CLEANUP` step 4 "as PREPARE step 2 cuts it". Oracle: text positions (T1).
- **P-1.2** (AC-1.2) With a root record naming a companion checkout, the step exits 0 and places the same paths and
  bytes as without one. Oracle: the two runs' placed sets compared (U3).
- **P-2.1** (AC-2.1) After the step, `python .claude/hooks/hooks.py selftest` from the worktree's top, with no
  `CLAUDE_PROJECT_DIR`, exits 0 and prints no `FAIL` line. Oracle: the child's exit and output (E5).
- **P-2.2** (AC-2.2) After the step, `git -C <worktree> status --porcelain --untracked-files=all` prints nothing.
  Oracle: git (U2, E3).
- **P-2.3** (AC-2.3, AC-6.3, AC-6.4) For every generated hidden layout, the untracked files under the worktree after
  the step are exactly the layout's files under `.claude/hooks/`, `.claude/rules/` and the hidden `scripts/` entries,
  `__pycache__/` excepted, each with its generated bytes; none of its `credentials/`, `.claude/worktrees/`,
  `.claude/agent-state/` or `.claude/specs/` files and no unhidden `scripts/` file. Oracle: the test's own layout
  (U1, property-based).
- **P-2.4** (AC-2.4, UB-2) The PreToolUse launch of the local settings file Claude Code reads for the worktree, with
  `CLAUDE_PROJECT_DIR` the worktree and a `git commit --no-verify -m x` payload, exits 0 before the step (inert) and
  exits 2 naming `forbidden` after it. Oracle: the two children (E2, E6).
- **P-2.5** (AC-2.5) For every JSON object, `local_settings_bytes` gives the same object with each `TEMP_VARIABLES`
  member of an object `env` equal to `str(<worktree> / "tmp" / "os-temp")` and every other member equal; the
  command writes that file where `LOCAL_SETTINGS_PER_WORKTREE` holds and none where it does not. Oracle: the test's own
  rewrite (U4, property-based); on Windows the real file's `hooks` and `permissions` equal the main checkout's and its
  temp values name the worktree's `tmp/os-temp` (E4).
- **P-3.1** (AC-3.1, AC-3.2) A plain `git worktree remove` of the populated worktree exits 0; its directory is gone and
  `git worktree list --porcelain` does not name it. Oracle: git and the filesystem (E7).
- **P-3.2** (AC-3.3, UB-3) Every file of the main checkout's hidden install holds its bytes after the step and after
  the removal; the records UB-3 names and `git config --local --get core.hooksPath` are unchanged. Oracle: snapshots
  (E1, E7, U7).
- **P-4.1** (AC-4.1) Each refusal R1 to R9 exits 1, names its path on standard error and writes nothing; a write or
  read-back failing at any planned file exits 1, names that path and its error, and leaves the worktree's listing of
  files and directories as before the step. Oracle: the listing before and after (U5, U6).
- **P-4.2** (AC-4.2) Both creation passages name the failure path for either trigger — `get` exits non-zero, or the
  step exits non-zero — with no other command, no delegate, the removal, and one escalation quoting standard error.
  Oracle: phrases (T2).
- **P-5.1** (AC-5.1, AC-5.2) `test/e2e_installer/e2e_worktree_install.py` exists, defines each row § End to end names,
  and matches `pytest.ini`'s `python_files`, and the `installer-e2e` job's command is unchanged
  (`test/test_framework_install_ci_job.py` `E2E_COMMAND`, existing). Oracle: the file's own text and `fnmatch` (T7),
  and the existing pin.
- **P-6.1** (AC-6.1) After the step `<worktree>/.claude` is a directory that is no symbolic link and no reparse point,
  and `<worktree>/.claude/worktrees` does not exist. Oracle: `os.lstat` — `stat.S_ISLNK`, and on Windows
  `st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT` (docs.python.org/3.9/library/os.html, `os.lstat` "Changed
  in version 3.8", `stat_result.st_file_attributes`) (U8, E3).
- **P-6.2** (AC-6.2) The worktree's tracked files and their bytes, and every file under the fixture outside the
  worktree (`__pycache__/` excepted), are the same before and after the step; a tracked destination and a destination
  whose parent lies out of the worktree are refused before any write. Oracle: snapshots (E3) and the refusal rows (U5).
- **P-7.1** (AC-7.1, UB-1) Each teardown passage holds the carried-install clause. `work-issue.md` "Close out — every
  mode" and `## MERGE_CLEANUP` step 2 still hold `git worktree remove .claude/worktrees/issue-<X>`, and
  `close-session.md` Step 6 `git worktree remove`, each unchanged (UB-1); `## HAND_OFF` step 4 still holds "as
  MERGE_CLEANUP step 2" and the escalation bullet "remove the worktree"; no teardown passage names `worktree-install`.
  Oracle: phrases (T3).
- **P-7.2** (AC-7.2) Rule 8's "lacks capabilities" sentence names #183 and #172 and not #178; Part 13's paragraph and
  item 3 each name the step's command and the no-commit mode. Oracle: phrases (T4) and the updated pin
  (`RULE_8_TEXT`).
- **P-8.1** (UB-1) `worktree-install` in a `committed` clone refuses (R2) and writes nothing (U5); T1 and T3 (today's
  removal commands) hold.
- **P-8.2** (UB-4) `gate_claim.WORKTREE_ADD_RE` matches the `git worktree add` command of each creation passage and
  not the step's command. Oracle: the gate's own pattern (T5).
- **P-8.3** (UB-5) No file under `clients/kiro/` and not `prompts/setup-kiro.txt` names `worktree-install`. Oracle:
  a scan (T6).

## Testing Strategy

### Unit — `src/payload/test/test_install_mode_worktree.py` (new)

Beside `test_install_mode_companion.py`, as `test_install_mode.py` builds its fixtures: real git repositories under
`tmp_path`, a linked worktree from `git worktree add`, the hidden install written with `install_mode.exclude`
entries, `install_mode.main(argv=[...])` run with `monkeypatch.chdir` to the main checkout's top, standard streams
captured. Property rows use `hypothesis` with the module's example bound, a module-scoped clone and a fresh worktree
per example (the `PropertyClone` pattern).
- U1 `test_the_step_carries_every_hidden_file_and_nothing_else` — P-2.3, property-based over layouts; also the
  `placed` lines and the `installed` line.
- U2 `test_the_worktree_status_is_empty_after_the_step` — P-2.2.
- U3 `test_a_bound_companion_changes_nothing_the_step_places` — P-1.2.
- U4 `test_the_local_settings_file_is_rewritten_for_the_worktree` — P-2.5: property-based over
  `local_settings_bytes`, then the command with `LOCAL_SETTINGS_PER_WORKTREE` set true and false.
- U5 `test_a_refusal_names_its_path_and_writes_nothing` — P-4.1, P-6.2, P-8.1, one example per R1 to R9 and per
  condition of R5 and R8. R5: an exclude line `/scripts/../credentials` over a `credentials/` file; a directory link
  inside `.claude/rules/` to the main checkout's `credentials/`; a directory link inside `.claude/hooks/` pointing out
  of the main checkout — each link made with `test_install_mode_companion.py` `make_directory_link`, a junction on
  Windows, which needs no privilege. R8: a destination already present; one whose nearest existing parent is a file;
  the out-of-worktree case judged with a base the destination does not lie under; a hidden `scripts/` file entry that
  a `!` line of a `.gitignore` the worktree tracks re-includes, so `git check-ignore` does not report it.
- U6 `test_a_failed_write_undoes_every_write_and_names_the_path` — P-4.1: `framework_settings.write_atomically`
  replaced to raise `SettingsError` at a chosen planned file, and in a second example to write other bytes there, so
  the read-back fails; each time the worktree's listing of files and directories equals the one before the step.
- U7 `test_the_step_leaves_the_clone_records_unchanged` — P-3.2 (UB-3), in a clone holding each UB-3 record: a root
  record as U3 writes it, a `framework-hooks/` file, the chain record and a local `core.hooksPath`.
- U8 `test_the_step_makes_no_link` — P-6.1.
Regression: `src/payload/test/test_install_mode.py` and `test_install_mode_companion.py` run unchanged (the shared
readers' `command` keyword).

### Text — `test/test_worktree_install_texts.py` (new); `test/test_companion_texts.py` (edited)

Passages cut as `test_companion_texts.py` cuts them (its `Cut`/`Section` pattern, folded text, backticks dropped):
`work-issue.md` from `**Step 3:` to `**Step 4:`, its Step 8, its "Close out — every mode" bullet and "Escalation and
the ambiguous-issue path"; the orchestrator's `## PREPARE` step 2, `## MERGE_CLEANUP` steps 2 and 4, `## HAND_OFF`
step 4; `close-session.md` Step 6; `setup-claude.txt` Rule 8, Part 13's paragraph and item 3.
- T1 P-1.1 · T2 P-4.2 · T3 P-7.1 · T4 P-7.2 · T5 P-8.2, `src/hooks/gate_claim.py` loaded by path with `src/hooks/`
  first on `sys.path`, restored after (as `test/test_framework_root_agreement.py` loads the hook library) · T6 P-8.3
  · T7 P-5.1.
`test_companion_texts.py` `RULE_8_TEXT` loses the clause D8 removes; `test_rule_8_keeps_its_text` then pins the new
text.

### End to end — `test/e2e_installer/e2e_worktree_install.py` (new)

Pattern of `e2e_no_commit_git_hooks.py` and `e2e_framework_root.py`:
`src/payload/test/test_framework_update_check_e2e.py` loaded by path under this module's own `sys.modules` key
(`run_bounded`, `child_environment`, `UpdateProject.identity`); no framework module imported; every script a
`sys.executable` child; an empty system and a minimal global gitconfig given to children through their `env` argument
only; every fixture git call with `-C`, the identity options and an empty `core.excludesFile`; `CLAUDE_PROJECT_DIR`
absent from every child's environment except where a step names it. The world is built once per module, lazily
(`LazyWorld`), in `tmp_path_factory`; no network, forge, credential or person.

Fixture:
1. A bare `remote.git`; `target/`, a repository with a tracked `README.md` and one commit on `main`, `origin` the
   remote, pushed, then fetched, so `origin/main` exists.
2. The hidden install, from the target's top, as Rule 8 writes it: this checkout's `src/payload/scripts/install_mode.py`
   `set --mode no-commit`, then `exclude /.claude /scripts/install_mode.py /scripts/framework_settings.py
   /scripts/framework_update_check.py /scripts/suite_semaphore.py /tmp __pycache__/`; those four scripts copied to
   `target/scripts/`; `src/hooks/*.py` and `CONTRACT_VERSION` to `target/.claude/hooks/`; `clients/claude/rules/*.md`
   to `target/.claude/rules/`; `target/.claude/settings.local.json` holding a `permissions` object and an `env` object
   whose `TMPDIR`, `TEMP` and `TMP` name `<target>/tmp/os-temp`; then `python .claude/hooks/hooks.py registration
   --local --no-commit` from the target's top. Fixture checks: `selftest` there exits 0; the target's status is empty.

Sequence and assertions:
- E1 snapshot: the bytes of every file the fixture placed (`__pycache__/` excepted), and of the UB-3 records, with
  `git config --local --get core.hooksPath`.
- E2 `git worktree add .claude/worktrees/issue-7 -b issue-7-worktree-install origin/main` from the target's top (the
  flows' form); the PreToolUse args of the local settings file Claude Code reads for the worktree (the worktree's on
  Windows, the target's elsewhere — code.claude.com/docs/en/settings) launched with `sys.executable` in place of
  `command`, `CLAUDE_PROJECT_DIR` the worktree, cwd the worktree, the `git commit --no-verify -m x` payload: exit 0
  (UB-2; on Windows the worktree has no such file yet, so the target's args are used). Then the E3 snapshot's "before"
  half.
- E3 `python scripts/install_mode.py get` from the target's top prints `no-commit`; `python scripts/install_mode.py
  worktree-install --path .claude/worktrees/issue-7` from there exits 0 (AC-1.3); directly after it, before any other
  git call, the worktree's tracked files with their bytes and every file outside the worktree, `__pycache__/` excepted,
  equal the "before" half (AC-6.2); then the worktree's status is empty (AC-2.2); `<worktree>/.claude` passes P-6.1's
  oracle and `<worktree>/.claude/worktrees` is absent (AC-6.1).
- E4 on Windows, `<worktree>/.claude/settings.local.json`: `hooks` and `permissions` equal the target's, and each
  `TMPDIR`, `TEMP` and `TMP` is `Path` equal to `<worktree resolved>/tmp/os-temp` (AC-2.5); elsewhere the step wrote
  no such file (D4).
- E5 `python .claude/hooks/hooks.py selftest` from the worktree's top: exit 0, no line holding `FAIL` (AC-2.1).
- E6 the E2 launch again, on Windows with the PreToolUse args of the worktree's own local settings file, which the
  step wrote: exit 2, standard error holding `forbidden` (AC-2.4).
- E7 the E1 files hold their bytes (AC-3.3); the worktree's `git status --porcelain --untracked-files=all` output is
  recorded and quoted in the removal's assertion message; `git worktree remove .claude/worktrees/issue-7`, plain,
  exits 0 (AC-3.2); the directory is gone and `git worktree list --porcelain` does not name it (AC-3.1); the E1 files
  and records again hold their bytes (AC-3.3, UB-3).

Rows: `test_the_step_places_a_clean_install` (E3), `test_the_windows_local_settings_file_is_the_worktrees` (E4),
`test_selftest_passes_in_the_worktree` (E5), `test_the_worktree_dispatcher_blocks_a_bypass` (E2, E6),
`test_a_plain_remove_takes_the_install_and_leaves_the_main_one` (E1, E7). Run by the `installer-e2e` job on
`ubuntu-latest` and `windows-latest` through `python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`,
collected by `python_files = e2e_*.py`; the job does not change.

## Files

Written by this change (product and this repository's own files only):
- `src/payload/scripts/install_mode.py` — D1, D3, D4, D5 and the docstring.
- `src/payload/test/test_install_mode_worktree.py` — new, the unit rows.
- `test/test_worktree_install_texts.py` — new, the text rows.
- `test/test_companion_texts.py` — `RULE_8_TEXT`.
- `test/e2e_installer/e2e_worktree_install.py` — new, the end-to-end check.
- `clients/claude/commands/work-issue.md` — Step 3, Step 8's rework sentence, the close-out, the escalation bullet.
- `clients/claude/agents/issue-work-orchestrator.md` — `## PREPARE` step 2, `## MERGE_CLEANUP` steps 2 and 4,
  `## HAND_OFF` step 4.
- `clients/claude/commands/close-session.md` — Step 6.
- `prompts/setup-claude.txt` — Rule 8's sentence, Part 13's paragraph, item 3.
- `docs/forLLMConsumption.md` — D10.

Not written: `src/hooks/`, `clients/kiro/`, `prompts/setup-kiro.txt`, `.github/workflows/`, `templates/`, any
toolchain path.

## Deviations flagged

3. `test/test_companion_texts.py` pins Rule 8's whole text (`RULE_8_TEXT`, #174's UB-5); AC-7.2 changes that text, so
   the pin is updated to the new text, not weakened.
4. The rework worktree sentences (`work-issue.md` Step 8, `## MERGE_CLEANUP` step 4) are edited although AC-7.1 names
   only Step 3 and `## PREPARE` step 2: AC-1.1 covers every per-issue worktree, the Glossary's rework one included.

## Residuals

- On macOS and Linux a worktree session reads the main checkout's local settings file, whose `env` names the main
  checkout's `tmp/os-temp`, so such a session's temp residue is the main checkout's. Not this ask: a ledger row.
- A session started in a worktree has no `.claude/docs/`, marker or `config/framework.json`, and reaches the main
  checkout's `CLAUDE.local.md` only through the directory walk (research Open point 2). Not this ask: a ledger row.
- Requirements' residuals stand unchanged (the stage-1 spec directory under the worktree; the not-owned local file).
- On Windows the copied `./`-relative `Read` deny rules (Part 5.1) anchor at the worktree: a findings-ledger row.
- A branch tracking `.claude/agents`, `commands` or `skills` loads only its copy in a worktree: a findings-ledger row.
- Promotion installs `src/payload/test/test_install_mode*.py` in `test/` unless `not_installed`: a findings-ledger row.
- A refusal the main checkout or the trunk causes recurs for every issue selected next: a findings-ledger row.
- R8 relies on `check-ignore` honouring a `!` re-include, fixed in git 2.26.0; no minimum is named: a ledger row.
