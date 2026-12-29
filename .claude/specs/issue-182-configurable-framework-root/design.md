# Design — issue #182: a configurable framework root for the hooks and the scripts

Tier: M (DL-001). Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-002 to DL-004 from
classification, DL-005 onward from this design).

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

> ## The issue's ask, verbatim (body of #182)
>
> > Stage 2 prerequisite. Every root the framework reads is fixed. For a companion repository it
> > must tell apart the target clone (the code being changed) from the framework root (state, work
> > products, configuration, credentials) and read the second from one configured location. Scoped
> > to Claude Code.
>
> > Split 166 into child issues using the issue intake agent

> ## Operator decisions on the parent that bind this child (#166, 2026-12-28)
>
> > In scope, as its own child issues (Recommended)
>
> (Kiro: its own children; #193 carries the Kiro side of the framework root.)
>
> > Team from stage 1
>
> > Companion CI, local runs in stage 1

## Overview

One file, `framework-root.json` in the target clone's git common directory, names the framework root (DL-002). Four
readers interpret it by one grammar (D1): the launcher, before any library loads (D6); `hooklib.framework_root`, the
hook runtime's resolver (D4); `framework_settings.framework_roots`, the scripts' resolver (D3); and the git hooks (D10).
The hook runtime moves its framework reads under the root and keeps git state and harness files in the project
directory (D5). Each listed script splits its paths the same way (D7), names paths in messages as today when nothing is
configured (D8), and the two update scripts act on the framework root's own clone (D9). Nothing writes the record in
this change (D2). The end-to-end check runs in the existing `installer-e2e` job.

## D1 — The root record

**Where.** `<git common directory>/framework-root.json`: `hooklib.ROOT_RECORD_FILENAME` and
`framework_settings.ROOT_RECORD_FILE_NAME`, equal by a test (the idiom of `hooklib.UPDATE_RESULT_FILENAME`, which names
`framework_update_check.RESULT_FILENAME`). One record per clone, read from the main checkout and every linked worktree
alike (git-scm.com/docs/gitrepository-layout: the common directory is shared by the worktrees).

**Finding it without a process.** For a directory `d`, exactly the rule of `hooklib._git_dir_noexec` and
`hooklib._git_common_dir_noexec`: the git directory is `d/.git` when that is a directory, else the path after
`gitdir:` in the file `d/.git`, resolved against `d` when relative; the common directory is the path in that git
directory's `commondir` file, resolved against the git directory when relative, else the git directory itself. `d` is
configured when that common directory holds the record. A directory that is not the top of a checkout has no `.git`
and is not configured. Claude Code sets `CLAUDE_PROJECT_DIR` to "the directory the session started in"
(code.claude.com/docs/en/hooks); a session started in a subdirectory of a checkout is therefore not configured, and the
launcher looks for `<subdirectory>/.claude/hooks/hooks.py`, finds none and exits 0 — exactly what today's launcher
does there.

**Grammar.** Every reader applies it to the record's bytes, identically: every carriage return and line feed is
removed; what remains is printable ASCII only (space through tilde, the POSIX locale's `print` class,
pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap07.html §7.3.1), holds no backslash, and splits at the double
quote into exactly five parts, in order: `{`, `root`, `:`, the value, `}`, the first, third and fifth compared after
stripping spaces (U+0020) only. That is the text `json.dumps({"root": value})` writes for a printable-ASCII value
with no double quote or backslash, optionally followed by a line end. A JSON escape has a backslash, and a tab, a
byte-order mark, a non-breaking space or any other non-ASCII byte is outside the class, so every reader refuses each
alike and the raw text is the value. Member name: `hooklib.ROOT_RECORD_FIELD` and `framework_settings.ROOT_MEMBER`,
both `"root"`.

**Usable.** Every reader tests the value's form before anything touches it, so a value of another form (a
`//host/share` path) is never opened: an absolute path in the form `Path.as_posix()` gives on the platform — starting
with `/` on POSIX, with a drive letter, `:` and `/` on Windows (`os.name == "nt"`; the git hooks: D10) — no
`/`-separated part of which ends in a space or a period, a `.` or `..` part included (Windows path normalization
removes a part's final period, and the last part's trailing spaces and periods,
learn.microsoft.com/dotnet/standard/io/file-path-formats "Trim characters"; Git Bash removes neither). Then it names
an existing directory. Any other record, and a record path that is a directory, makes the root not usable.

## D2 — No writer command in this change

The ask is reading the root from one configured location; writing it is the companion install's (#174, the record's
first writer). The tests and the end-to-end check write the record with the `json.dumps` form of D1. A `set`/`get`
pair would add an interface #174 has not asked for yet (DL-006).

## D3 — The scripts' resolver: `framework_settings.framework_roots`

```python
@dataclass(frozen=True)
class FrameworkRoots:
    framework: Path          # where the framework's files live
    target: Path             # where the target clone's own state is read
    record: Optional[Path]   # the root record, None when not configured

class FrameworkRootError(SettingsError): ...

def framework_roots(*, start: Path, default: Path) -> FrameworkRoots: ...
```

`start` is the directory whose `.git` D1 reads (every listed script passes `Path.cwd()`); `default` is the root the
script uses today (`Path.cwd()`, `Path()` for a script that names files relative to the working directory, or the
module's `ROOT`). Not configured: `FrameworkRoots(framework=default, target=default, record=None)`, so every path and
its text are today's (UB-1). Configured with a usable root: `framework` is the value as a `Path`, `target` is `start`.
Configured and not usable: `FrameworkRootError`, a `SettingsError` whose `details` name the record and, where the
grammar matched, the value — "`<record>`: the framework root `<value>` is not a directory named by an absolute path
with no part ending in a space or a period" or "`<record>`: does not hold `{"root": "<absolute path>"}` in printable
ASCII". It reads files only and starts no process; an `OSError` reading the record
raises the same error naming the record and the `OSError`'s text.

**Why `framework_settings.py`.** It is shipped to every project whatever else is installed (`templates/README.md`
"Shipped Python": Always; `prompts/setup-claude.txt` Part 5.3 copies it "whether or not a wrapper is installed"; a
shared row of `framework_installer/layout.json`), every wrapper, the steward and both update scripts already import
it, and its import "only defines names". A new module would need a `layout.json` row, a `D6_SHARED` row in
`test/test_framework_install_layout.py`, copy steps in both setup prompts, and would break every script of an older
install that lacks it (DL-007). `memory_compile.py` and `run_checks.py` gain the import, by the idiom of
`framework_update_check.py` (put the script's own directory on `sys.path` when absent, then
`import framework_settings`).

**Called once per run** (AC-4.2): from `main` of each listed script, after argument parsing (a usage error keeps its
argparse exit) and before any framework file is read.

## D4 — The hook runtime's resolver: `hooklib.framework_root`

`framework_root(project_dir: Path, host: Host = CLAUDE) -> Path` returns the usable framework root of `project_dir`,
else `project_dir`; for `KIRO` it returns `project_dir` without reading anything (UB-4, DL-004). It reads the record
by D1, finding the common directory with `_git_common_dir_noexec`, starts no process, and never raises: an unreadable
or non-matching record reads as no record (AC-3.3), so a gate never blocks because of it. `Context.framework_root` is
`framework_root(project_dir=self.project_dir, host=self.host)`, computed once per dispatch; every reader of D5 that
runs with the library loaded takes its root from one of the two (AC-4.1).

The hook runtime cannot call the scripts' resolver — the accessor it would load lives under the root it is looking for
— and the scripts cannot import `hooklib`, which projects install under `.claude/hooks/`; each half carries its own
copy of D1, and `test/test_framework_root_agreement.py` holds them, the launcher and the git hooks to the same answers
(AC-4.3).

## D5 — The hook readers: what moves under the root, what stays

Moves under `Context.framework_root` (AC-1.2 to AC-1.4). Each parameter a reader gains is keyword-only and defaults
to `None`, which means the `project_dir` it is given today, so every existing call keeps today's result:

| Reader | Change |
|---|---|
| `Context.state_base` | `framework_root(project_dir=roots[0], host=self.host) / config_dir / AGENT_STATE_DIRNAME`, where `roots[0]` is the directory it picks today; so `Context.log` and `decision_log`, `resolve_run_dir`, the registry, every `counter_path`, `gate_stop_failure`'s resume requests and the freshness cache (`cache_dir=ctx.state_base / ORCHESTRATOR_DIRNAME`) follow |
| `hooks._degraded_stop` | the library-free Stop counter goes under the directory above `.claude/hooks` when the dispatcher runs from one — the root the launcher resolved — else today's ladder |
| `Context.contract_version` | `contract_version(project_dir=self.framework_root, host=self.host)` |
| `delivery_settings`, `project_wrapper`, `python_interpreter` | called with `ctx.framework_root` by `gate_claim`, `gate_issue_loop` (`_wrapper_verdict` and its settings read) and `gate_merge_steward` |
| `wrapper_text` | gains `framework_root`: the wrapper under it, named relative to the project directory when under it (today's text), else by its absolute `/` path |
| `framework_stale`, `framework_stale_cached` | gain `marker_dir`: the local marker (`local_marker`) and the cache key's `CACHE_KEY_MARKER` come from the framework root; callers pass `ctx.framework_root` |
| `live_unparked_runs`, `framework_follow_verdict` | gain `framework_root`: Claude Code's agent state is read under it, Kiro's under the project directory |
| `gate_reinject.update_report`, `update_record` | the marker and the update check's result record come from the framework root, whose clone D9 writes it in |

`revision_notice(ctx.hooks_dir)` needs no change: the dispatcher's own directory is under the root.

Stays in the project directory (AC-1.5): every git call — `framework_stale`'s `_trunk_refs` and `cat-file`,
`refs_fingerprint`, `is_main_checkout`, `_changed_touched_paths`, the follow command `framework_follow_lines` prints,
`gate_reinject`'s `git status --porcelain`, `gate_merge_steward.trunk_push`, `gate_tdd`'s common directory; the
wrapper's working directory (`cwd=str(project)` in `gate_claim` and `_wrapper_verdict`), so it reads the target's
`origin`; the harness files (`local_settings_file`, `gate_scoped_temp`'s writes); the files an agent names in a
command or a state field (`gate_filing`'s body file, the spec directories of `gate_tdd` and `gate_spec_stop`); and
remedy text built on `Host.hooks_dir` (`gate_no_sleep`'s `wait_for.py`), which stays relative — the work products and
that text are #174's.

The release judgement therefore compares the root's marker with the target trunk's copy of the same files. A target
whose trunk carries no framework files is never judged stale; the root's own trunk is #185's (DL-009).

## D6 — The launcher

The new `hooks.LAUNCHER` — single quotes only, no backslash, no `${` — finds the record by D1 and starts
`<root>/.claude/hooks/hooks.py`:

```python
LAUNCHER = (
    "import os,sys,runpy;"
    "d=os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd();"
    "g=os.path.join(d,'.git');"
    "t=os.path.isfile(g) and open(g,'rb').read().decode('utf-8','replace').strip() or '';"
    "g=g if os.path.isdir(g) else t.startswith('gitdir:') and os.path.join(d,t[7:].strip()) or '';"
    "c=os.path.join(g,'commondir');"
    "c=g and (os.path.isfile(c) and os.path.join(g,open(c,'rb').read().decode('utf-8','replace').strip()) or g);"
    "f=c and os.path.join(c,'framework-root.json');"
    "e=f and os.path.exists(f);"
    "b=(e and os.path.isfile(f) and open(f,'rb').read().decode('latin-1') or '')"
    ".replace(chr(13),'').replace(chr(10),'');"
    "s=b.split(chr(34));"
    "v=all(' '<=x<='~' for x in b) and chr(92) not in b and len(s)==5"
    " and s[0].strip(' ')=='{' and s[1]=='root' and s[2].strip(' ')==':' and s[4].strip(' ')=='}' and s[3] or '';"
    "u=v and os.path.isabs(v) and (os.name!='nt' or v[1:3]==':/')"
    " and ' /' not in v+'/' and './' not in v+'/' and os.path.isdir(v);"
    "e and not u and sys.exit('no usable framework root in '+f);"
    "p=os.path.join(u and v or d,'.claude','hooks','hooks.py');"
    "sys.argv=[p]+sys.argv[1:];"
    "os.path.isfile(p) and runpy.run_path(p,run_name='__main__')"
)
```

- It starts no process, imports nothing beyond today's `os`, `sys` and `runpy`, and keeps the dispatcher path as
  joined parts (`src/hooks/MIGRATION.md` §8's seam: grep `settings.json` for `hooks.py`). `latin-1` maps each byte to
  one character, so the `all(…)` test is D1's printable-ASCII test on the bytes; `' /'` or `'./'` in `v+'/'` is a part
  ending in a space or a period.
- No record → `d`, today's path (UB-1). Usable root without a dispatcher → exit 0 (AC-1.1, UB-2). A record that is
  present and not usable, a directory included → `sys.exit` with one line naming the record, which prints it to
  standard error and exits 1 (docs.python.org/3/library/sys.html, `sys.exit`), and no dispatcher starts (AC-3.3). A
  `.git`, `commondir` or record file that exists but cannot be read raises, and Python exits 1 with a traceback that
  names that file (docs.python.org/3/c-api/interp-lifecycle.html, `Py_RunMain`: "`1` for any other unhandled
  exception"). Claude Code treats any exit code other than 0 and 2 as a non-blocking error: "The action proceeds",
  and the operator sees a "`PreToolUse:<tool> hook failed` notice with your hook's stderr under it"
  (code.claude.com/docs/en/hooks, exit code output); the registration sets no `onFailure`, so the session is not
  wedged and every event names the record.
- Exec form is unchanged: `registration_block` still writes `[*INTERPRETER_FLAGS, "-c", LAUNCHER, event, *marker]`;
  with exec form "there is no shell" (code.claude.com/docs/en/hooks), so the text reaches Python as written.

**Registrations written with today's text (UB-3).** `hooks.PREVIOUS_LAUNCHERS` holds today's `LAUNCHER` verbatim.
`_is_launcher_hook`, `_is_framework_entry`, `_is_dispatcher_entry` and `_launch_event` accept any of `LAUNCHER` and
`PREVIOUS_LAUNCHERS`; `_launch_fields` reports `launch` as "the launcher", "a previous launcher" or "an older command
form". So `registration --local` (and `--no-commit`) removes a previous-launcher marked hook before adding the new one
— no doubled entry — and `registration --check` reports the previous text through `COMPARED_FIELDS` ("launch is 'a
previous launcher'; registration prints 'the launcher'"). A previous registration keeps starting
`<project>/.claude/hooks/hooks.py` and ignores a record; it changes only when the project re-registers through the
steps `prompts/update.txt` already runs on every promotion: items 6 and 8 of its § The memory compile re-paste the
block `hooks.py registration` prints and require `registration --check` to exit 0, and its step 9 runs
`registration --local` on every machine. Until then `selftest` reports the shared block on its existing WARN line
(`_registration_line`) and a per-host or local record on its FAIL line (`_hooks_start_line`), as for any registration
drift today. Nothing is forced on an existing install (DL-008).

## D7 — The listed scripts

Rule: AC-2.1's files (settings, credentials, ledger, lessons, map, reports) and the framework's own scripts are
addressed under `roots.framework`; the target's own state (AC-2.2) under `roots.target`, which is the working
directory when configured. A refusal (AC-3.1) leaves through each script's existing error path.

| Script | Under the framework root | Stays in the target | Refusal |
|---|---|---|---|
| `github_wrapper.py` | `CREDENTIALS_FILE` (`_load_token`), the delivery settings and `STEWARD_SCRIPT` (`steward_delegate`) | `GIT_CONFIG_FILE` (`_detect_repo`); the steward's working directory | `GitHubAPIError`, `EXIT_REFUSED` |
| `gitlab_wrapper.py` | `_read_settings`, `_load_token` (`gitlab_token`), the delivery settings and `STEWARD_SCRIPT` | the steward's working directory | `GitLabAPIError`, `EXIT_API_ERROR` |
| `framework_settings.py` `main` | the handler's `root` | — | `SettingsError` path, `EXIT_SETTINGS_ERROR` |
| `framework_update_check.py` `main` | `run_check` and `record_source` `root` (D9) | — | `SettingsError` path, `EXIT_ERROR` |
| `framework_update_issue.py` `main` | `Project(root=…)` (D9) | — | its error path, `EXIT_ERROR` |
| `run_checks.py` | `scripts/run_tests.py` (`tests_argv`, the pytest row of `CHECKS`, `e2e_argv`), `reports/` (`junit.xml`, `BANDIT_REPORT`, `--reports-dir`'s default), `HOOK_TESTS_DIR`, `FRAMEWORK_LOCK`, `FRAMEWORK_ENGINE` | `LINT_PATHS`, `BANDIT_PATHS`, `E2E_DIR`, `pyproject.toml`, `.secrets.baseline`, `tracked_files`, `mypy src`, every check's working directory | message on standard error, exit 2 |
| `memory_compile.py` | `FOR_LLM`, `LESSONS`, `LEDGER`, `ARCHIVE` | `CLAUDE_MD`, `RULES_DIR`, `STEERING_DIR`, `KIRO_FROZEN` | message on standard error, exit 2 |
| `merge_steward.py` | `ROOT`'s files: `CONFIG_PATH` (`--config`'s default), `_read_delivery`, `_gitlab_token`, `read_token`'s credentials, `make_host`'s cookie file | `Git(…)`'s repository | `merge_steward: <message>`, `EXIT_USAGE` |

- `memory_compile.py` and `merge_steward.py` pass `default=ROOT` (the parent of their own directory, as today);
  `main` rebinds the module's path constants from the result before it dispatches, so a test that patches `ROOT` and
  calls no `main` is unaffected, and `run_steward_main`'s explicit `--config` still wins. `memory_compile._rel` names a
  path relative to whichever root holds it, so its lines keep today's text. The docstring line "Paths are resolved
  from this file's location, never from the cwd" is restated: from the record of the working directory's clone, else
  from this file's location.
- `run_checks.py` keeps `CHECKS` and its argv text as today when not configured (`test_run_checks` asserts
  `-o reports/bandit.txt` in `--list`); when configured, the framework paths in argv are the root's absolute `/`
  paths.
- `ci_outage_mode.py` and `framework_installer` are not listed and do not change (D11).

## D8 — How a path is named (UB-1)

Each script passes as `default` the root it uses today, so with no record every path object, and therefore every
message, argv element and printed line, is today's: `credentials/github-pat.txt` stays relative, `memory_compile`'s
names stay relative to `ROOT`, `framework_settings`' origins stay relative to its root. With a usable root, a
framework file is `roots.framework / <its relative path>` and is named in full, except `framework_settings`' origins,
which stay relative to the root they are read from (E2E step 5); `gitlab_wrapper._shown_path` already names a path
outside the working directory as given. No message prints a credential's contents; the refusals of
`_load_token` keep naming the file only.

## D9 — The update scripts act on the root's clone

`framework_update_check.py` and `framework_update_issue.py` judge and update the framework install, which lives in the
root: the installed tag (`installed_tag`), the settings, `common_git_dir` (the stamp, the result record and the lock
file), the trunk read and the wrapper they run all use the framework root (AC-2.3). The target's trunk carries the
target's code, not the framework's release; reading it there would compare unrelated histories. A root that is not a
clone fails as `common_git_dir` fails today (`EXIT_ERROR`). `gate_reinject.update_record` reads the result record from
the framework root's common directory to match (D5). The update flow of a companion repository is #185 (DL-010).

## D10 — The git hooks

`templates/githooks/pre-commit` and `templates/githooks/pre-push` keep `GIT_COMMON_DIR` and `MAIN_CHECKOUT` as today and
then set `FRAMEWORK_ROOT`:

```bash
FRAMEWORK_ROOT="$MAIN_CHECKOUT"
ROOT_RECORD="$GIT_COMMON_DIR/framework-root.json"
if [ -e "$ROOT_RECORD" ]; then
    ROOT_VALUE="$(tr -d '\r\n' < "$ROOT_RECORD" |
        LC_ALL=C sed -n -E '/^[[:print:]]*$/s/^ *\{ *"root" *: *"([^"\\]*)" *\} *$/\1/p')" ||
        ROOT_VALUE=""
    case "$ROOT_VALUE/" in *' /'* | *'./'*) ROOT_VALUE="" ;; esac
    case "$ROOT_VALUE" in
        [A-Za-z]:/*) [ "${OS:-}" = Windows_NT ] || ROOT_VALUE="" ;;
        /*) [ "${OS:-}" != Windows_NT ] || ROOT_VALUE="" ;;
        *) ROOT_VALUE="" ;;
    esac
    if [ -z "$ROOT_VALUE" ] || [ ! -d "$ROOT_VALUE" ]; then
        echo "ERROR: $ROOT_RECORD names no usable framework root${ROOT_VALUE:+ ($ROOT_VALUE is not a directory)}" >&2
        exit 1
    fi
    FRAMEWORK_ROOT="$ROOT_VALUE"
fi
```

- `tr` and `sed` read the record with no JSON parser, by D1's grammar: `tr` removes every CR and LF; `sed` runs in
  the C locale, where `[[:print:]]` is exactly printable ASCII and LC_ALL takes precedence over every other locale
  variable (pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap07.html §7.3.1, V1_chap08.html §8.2), substitutes
  only a line wholly in that class, and matches spaces only around the tokens.
- Windows defines `OS=Windows_NT` as a default system variable (devblogs.microsoft.com/scripting, "Accessing
  Environmental Variables"), and a child process inherits its parent's variables
  (learn.microsoft.com/windows/win32/procthread/environment-variables), so the hook Git for Windows runs reads it; a
  hook started with an environment that lacks it refuses a drive-letter record (requirements § Residuals).
- The venv (`$FRAMEWORK_ROOT/venv/Scripts/…` or `…/bin/…`) and `$FRAMEWORK_ROOT/scripts/run_tests.py` come from the
  root; `.pre-commit-config.yaml` from `$WORK_TREE` first, else `$FRAMEWORK_ROOT` (AC-2.4). The refusal messages keep
  their text with `$FRAMEWORK_ROOT` in place of `$MAIN_CHECKOUT`, which is the same path with no record (UB-1).
- `OUTAGE_MARKER` stays `$GIT_COMMON_DIR/ci-outage-mode` (UB-5).
- An unusable record exits 1 naming the record before anything runs (AC-3.2). `pre-commit` runs under `set -e`; the
  `|| ROOT_VALUE=""` keeps a failed read on the message path.

## D11 — Not changed

`ci_outage_mode.py` keeps the marker in the working directory's common directory, where `pre-push` reads it (UB-5).
`framework_installer` (`cli.py`, `root=Path.cwd()`) is not in the ask's list; installing into a companion layout is
#174 and updating one #185. `hooks.installed_project_dir` keeps naming the project the hooks serve, so `selftest` and
`registration --local` run from the root judge the root's own settings files; registering a target from the root is
#174. `kiro_hooks.KIRO_LAUNCHER` and every `KIRO` path are unchanged (DL-004).

## Testing strategy

Tests reach new names as module attributes (`lib.framework_root`, `framework_settings.framework_roots`), never by
`from … import`, so a red run is an `AttributeError` or an assertion naming the path found, never a collection error
(`red_for_right_reason.WRONG_REASON_RE`). Example tests for the layouts, which are a finite table; one Hypothesis
property for AC-4.3, which quantifies over record texts (`hypothesis` is a dev dependency in `pyproject.toml`). Every
git call in a test passes `-C <its own temporary repository>` and the identity options of
`UpdateProject.identity` (hooks off, fixed user, no signing); the agreement test's commit and push add a later
`-c core.hooksPath=<copy>`, the only calls with hooks on. Its paths are compared as the hook prints them (`pwd` gives
the `/c/…` form under Git for Windows).

| Test | Kind | Covers | Red before the change |
|---|---|---|---|
| `test/test_framework_root_agreement.py` (new) | one layout table — no `.git`; main checkout without and with a usable record; linked worktree (`git worktree add`) with the record in the main checkout's common directory; a record naming a missing directory; a relative value; the other platform's absolute form; an escaped value; an extra member; not JSON; a byte-order mark; spaced but valid (`{ "root" : "<v>" }` and a line end); a record that is a directory; a value whose last part ends in a space, one whose last part ends in a period, and one with an inner part ending in a period, each naming an existing directory; a subdirectory of a configured checkout (not configured for the launcher and both resolvers, given the subdirectory; the root for `pre-commit`, which git runs from the top of the work tree) — judged by `hooklib.framework_root` (loaded by path), `framework_settings.framework_roots` (usable root or `FrameworkRootError`), the launcher (`-c LAUNCHER` with stub dispatchers that print their own path, `CLAUDE_PROJECT_DIR` set in the child's environment only; an unusable record: exit 1, standard error names the record, no stub ran) and `pre-commit` (a copy of `templates/githooks/` with its execute bit, run by `git -C <repo> commit --allow-empty`; the root holds stub venv executables at the paths the hooks test, which print their arguments, and a `scripts/run_tests.py`: `--config <work tree>/.pre-commit-config.yaml` with that file present, `--config <root>/.pre-commit-config.yaml` without it; an unusable record: the refusal names the record and no stub ran). A pre-push row pushes to a bare repository of its own with `ci-outage-mode` in the target's common directory and no work-tree `.pre-commit-config.yaml`: `CI-OUTAGE MODE is ACTIVE`, the stub `pre-commit` got `--config <root>/.pre-commit-config.yaml` and the stub python `<root>/scripts/run_tests.py`; a second pre-push row's record names a missing directory: the refusal names the record and no stub ran. One Hypothesis property, run with `deadline=None`, over record texts — D1's tokens with ASCII and non-ASCII whitespace, CR and LF, backslash and byte-order mark around and inside them; values an existing directory other than the checkout, one with a part ending in a space or a period, a missing one, a relative one, the other platform's form: the launcher and both resolvers agree on every example, `pre-commit` on a bounded `max_examples`. `hooklib.ROOT_RECORD_FILENAME` equals `framework_settings.ROOT_RECORD_FILE_NAME`. CI runs the module on Linux (`verify`); its Windows rows run in the local paired run on Windows, captured as evidence | AC-1.1, AC-2.4, AC-3.2, AC-3.3, AC-4.3, UB-5 | `lib` has no `framework_root`; the launcher's stub prints the project's path; the hook refuses naming the target's venv |
| `src/hooks/tests/test_framework_root.py` (new) | a target with a record and a root, built in `tmp_path`; the accessor from either layout, as `test_delivery_gates.ACCESSOR_SOURCES` | `Context.framework_root`, `Context.state_base` (and `Context.log` lands under the root), `Context.contract_version`, `python_interpreter` and `project_wrapper` from the root; with `lib.framework_root` patched to return a third directory, `state_base`, `contract_version`, the accessor, `project_wrapper`, `python_interpreter`, the release marker, the update record and the live-run read follow it; `KIRO` unchanged, `gate_scoped_temp` still writes the target's local settings | AC-1.2, AC-1.3, AC-1.4, AC-1.5, AC-4.1, UB-4 | `state_base` under the target |
| `src/hooks/tests/test_dispatcher.py` (extend: `_install`, `_spawn`) | launcher spawns | a usable root without `.claude/hooks/hooks.py` while the target holds a stub dispatcher that prints its path: exit 0, no output (today's launcher runs the stub); `test_registration_block_is_the_launcher_in_exec_form` also asserts no backslash; a previous-launcher entry counts for `_is_launcher_hook`, `registration --local` leaves one new-launcher entry per event, and so does `registration --local --no-commit` over a previous-launcher no-commit hook, `registration --check` names "a previous launcher", and spawning `PREVIOUS_LAUNCHERS[0]` with a record still starts the project's dispatcher | AC-1.1, UB-2, UB-3 | `PREVIOUS_LAUNCHERS` absent; `--local` keeps the old entry beside the new |
| `src/hooks/tests/test_round3.py` (extend: `_install(truncate_library=True)`) | degraded dispatcher under a root | `_degraded_stop`'s counter under the root's agent state, none in the target | AC-1.2 | counter in the target |
| `src/hooks/tests/test_delivery_gates.py` (extend: `arena`, `ACCESSOR_SOURCES`) | gates with the accessor and a recording wrapper stub under the root | `gate_claim` runs the root's wrapper with the target as working directory; `gate_merge_steward` reads the root's settings; `wrapper_text` names the root's wrapper; no accessor or no wrapper under the root → defaults / allow | AC-1.3, AC-1.5, UB-2 | the gate finds no wrapper and allows silently |
| `src/hooks/tests/test_reinject.py` (extend: `arena`) | SessionStart with a root | the FRAMEWORK UPDATE line from the root's result record and marker; the contract from the root; `git status --porcelain` of the target | AC-1.4, AC-1.5 | no update line |
| `src/hooks/tests/test_framework_follow.py` (extend) | real repositories | `framework_stale(marker_dir=…)` reads the root's marker and the target's refs; `live_unparked_runs(framework_root=…)` reads Claude Code runs under the root and Kiro runs under the project | AC-1.2, AC-1.4, AC-1.5 | marker and runs read in the target |
| `src/payload/test/test_framework_settings.py` (extend: `run_main`) | accessor from a configured target | `get` reads the root's `config/framework.json`; unusable → `EXIT_SETTINGS_ERROR`; not configured: today's origins | AC-2.1, AC-3.1, AC-4.2, UB-1 | `get` prints the default |
| `src/payload/test/test_framework_update_check.py` (extend: `call_main`) | root as a clone | result record, stamp and lock in the root's common directory; installed tag from the root; unusable → `EXIT_ERROR` | AC-2.3, AC-3.1 | the record lands in the target's common directory |
| `src/payload/test/test_framework_update_issue.py` (extend) | root as a clone | `Project` is the root; unusable → `EXIT_ERROR` | AC-2.3, AC-3.1 | `Project` is the target |
| `src/payload/test/test_github_wrapper_compat.py` (extend: `run_main`, `github_wrapper_fixtures.enter_project`) | wrapper from a configured target | the credential refusal names `<root>/credentials/github-pat.txt` while the target holds a token file; `origin` from the target; unusable → `EXIT_REFUSED` | AC-2.1, AC-2.2, AC-3.1 | the target's token file is read |
| `src/payload/test/test_gitlab_wrapper_compat.py` (extend: `gitlab_wrapper_fixtures.run_main`) | as above | settings and token from the root; unusable → `EXIT_API_ERROR` | AC-2.1, AC-3.1 | the target's settings are read |
| `src/payload/test/test_wrapper_delivery.py` (extend: `run_main`) | delivery verbs | the steward delegate runs `<root>/scripts/merge_steward.py` with the root's delivery settings | AC-2.1 | `scripts/merge_steward.py` of the working directory |
| `src/payload/test/test_merge_steward.py` (extend: `make_world`, `run_steward_main`) | steward from a configured target | `--config`'s default is the root's file; `Git` gets the target; unusable → `EXIT_USAGE` | AC-2.1, AC-2.2, AC-3.1 | the config of the script's parent directory |
| `src/payload/test/test_run_checks.py` (extend: `isolate`) | `--list` and argv | the root's `run_tests.py`, reports, hook tests, lock and engine; target paths unchanged; not configured: today's text; unusable → exit 2 | AC-2.1, AC-2.2, AC-3.1, UB-1 | relative framework paths |
| `src/payload/test/test_memory_compile_root.py` (new) | `memory_compile.py` and `framework_settings.py` copied into `A/scripts` of a temporary checkout `A`, a record naming `B` | `ledger add` and `lesson add` from `A` write `B/docs/findings-ledger.md` and `B/docs/lessons-learned.md` and nothing in `A`; `report` measures `A`'s `CLAUDE.md` and `B`'s `docs/forLLMConsumption.md` (seeded with a size unlike `A`'s); not configured: `A/docs`; unusable → exit 2 | AC-2.1, AC-2.2, AC-3.1, UB-1 | the row lands in `A/docs` |

Every payload row's unusable case writes a record naming a missing directory and asserts that the message names the
record and that directory (AC-3.1); its configured case wraps `framework_settings.framework_roots` in a counting
stand-in and asserts that `main` calls it once (AC-4.2). UB-5: the agreement test's pre-push row writes
`ci-outage-mode` in the target's common directory and asserts `CI-OUTAGE MODE is ACTIVE`.

## End-to-end check

`test/e2e_installer/e2e_framework_root.py`, collected by `test/e2e_installer/pytest.ini` (`python_files = e2e_*.py`)
and run by the CI job `installer-e2e` of `.github/workflows/ci.yml` on `ubuntu-latest` and `windows-latest` with
`python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`. It loads
`src/payload/test/test_framework_update_check_e2e.py` by path, as `e2e_installer._load_by_path` does, for
`child_environment`, `run_bounded`, `CHILD_TIMEOUT_SECONDS` and `UpdateProject.identity`, and loads nothing from
`e2e_installer.py`.

1. **Root** (`tmp_path/"root"`, a plain directory): `src/hooks/*.py` copied to `root/.claude/hooks/`,
   `src/payload/scripts/` to `root/scripts/` without `__pycache__`, and `root/config/framework.json` holding
   `{"delivery": {"host": "github"}}`; no credentials file.
2. **Target** (`tmp_path/"target"`): `git -C target init`, one committed file, and the record
   `json.dumps({"root": root.as_posix()})` written to `target/.git/framework-root.json`.
3. **A gate.** The `PreToolUse` args of the block `root/.claude/hooks/hooks.py registration` prints, started with
   `sys.executable` in place of the registered `command` by a `subprocess.run` with `CHILD_TIMEOUT_SECONDS` as its
   timeout (`run_bounded` takes no environment), working directory the target, `child_environment()` plus
   `CLAUDE_PROJECT_DIR=<target>` (as Claude Code sets it for a hook; `CHILD_ENVIRONMENT_REMOVED` drops it), and a
   payload whose Bash command is `git worktree add ../x -b issue-7-x`. Asserted: exit 0, standard error holds
   `claim-before-worktree: no verdict for issue #7`, and a `NO_VERDICT` line naming `issue=7` in
   `root/.claude/agent-state/issue-work-orchestrator/.hook-decisions/`: the root's dispatcher ran, read the root's
   settings, chose the root's `github_wrapper.py` and logged under the root.
4. **A ledger write.** `root/scripts/memory_compile.py ledger add --subject … --finding … --evidence … --why …` from the
   target: exit 0 and the row in `root/docs/findings-ledger.md`.
5. **A settings read.** `root/scripts/framework_settings.py get delivery.host` from the target: exit 0 and
   `"github" (config/framework.json)`.
6. **The target is clean.** `git -c core.excludesFile=<an empty file in tmp_path, outside the target> -C target
   status --porcelain --untracked-files=all` prints nothing; the flag lists every untracked file whatever
   `status.showUntrackedFiles` says (git-scm.com/docs/git-status), and the empty excludes file, as
   `e2e_installer.FixtureGit` gives `git add`, keeps a global ignore list from hiding a leaked file.

Before the change step 3 finds no dispatcher in the target and exits 0 with no decision line, and step 5 prints the
default `""`: the check is red for the reason it exists.

## Acceptance criteria mapping

| Criterion | Where satisfied | Tests |
|---|---|---|
| AC-1.1 | D6 | agreement test, `test_dispatcher.py`, E2E step 3 |
| AC-1.2 | D5 (`state_base`, `_degraded_stop`, `live_unparked_runs`) | `test_framework_root.py`, `test_round3.py`, `test_framework_follow.py`, E2E step 3 |
| AC-1.3 | D5 (accessor, wrapper, interpreter) | `test_framework_root.py`, `test_delivery_gates.py` |
| AC-1.4 | D5 (contract, marker, update record) | `test_framework_root.py`, `test_reinject.py`, `test_framework_follow.py` |
| AC-1.5 | D5 (stays in the project directory) | `test_delivery_gates.py`, `test_reinject.py`, `test_framework_follow.py`, `test_framework_root.py` |
| AC-2.1 | D3, D7, D8 | the payload rows, E2E steps 4 and 5 |
| AC-2.2 | D7 | `test_github_wrapper_compat.py`, `test_merge_steward.py`, `test_run_checks.py`, `test_memory_compile_root.py` |
| AC-2.3 | D9 | `test_framework_update_check.py`, `test_framework_update_issue.py` |
| AC-2.4 | D10 | agreement test, git-hook rows |
| AC-3.1 | D3, D7 | every payload row's unusable case |
| AC-3.2 | D10 | agreement test |
| AC-3.3 | D4, D6 | agreement test, the launcher's unusable rows |
| AC-4.1 | D4, D5 | `test_framework_root.py` (patched `lib.framework_root`), `test_round3.py` |
| AC-4.2 | D3 | every payload row's counting stand-in |
| AC-4.3 | D1, D4, D6, D10 | agreement test: the layout table and the property |
| AC-5.1, AC-5.2 | End-to-end check | `e2e_framework_root.py` |
| UB-1 | D3, D8 | the not-configured rows; the existing suites unchanged |
| UB-2 | D5, D6 | `test_delivery_gates.py`, `test_dispatcher.py` |
| UB-3 | D6 | `test_dispatcher.py` |
| UB-4 | D4 | `test_framework_root.py` |
| UB-5 | D10, D11 | agreement test, pre-push row |

## Security considerations

- **Who chooses the code that runs.** The record redirects the launcher to another directory's dispatcher. Writing
  the clone's git directory already lets a writer run code on the next git command (a hook in the hooks directory,
  git-scm.com/docs/githooks); the record adds no capability beyond that, and lives in the same place.
- **Input handling.** The grammar admits printable ASCII only, no escape and no quote in the value; a record that is
  not usable (D1) is no record to the hook runtime and a refusal, naming the record, to the launcher, the scripts and
  the git hooks, so it never leaves the gates off unseen (AC-3.3). A usable root that holds no
  `.claude/hooks/hooks.py` starts no gate and exits 0 with no output (AC-1.1). The value is only joined into paths and
  tested with `isdir`/`-d`, after its form; it is never executed, passed to a shell, or used as an argument other than
  a path.
- **No process, no environment change.** The launcher and `hooklib.framework_root` read files only;
  `CLAUDE_PROJECT_DIR` is read, never set, by shipped code; the git hooks read `OS` and give `LC_ALL=C` to their one
  `sed` only.
- **Credentials.** The resolvers read no credential; every refusal names paths only (D8).
- No new `subprocess` call in shipped code, so no new `nosec` marker.

## Operability

Rollout: a release, then `prompts/update.txt` (D6). Rollback: revert the promotion, taking the step below from this
release's `MIGRATION.md` §8, which the revert replaces with the older file. An older release recognises only its own
`LAUNCHER` (`hooks._is_launcher_hook`), so its `registration --local` neither removes nor replaces this release's
entries; before it runs, delete this release's `--per-host` and `--no-commit` entries from the local settings file
`registration --local` wrote (`hooklib.local_settings_file`: the main checkout's `.claude/settings.local.json` for a
linked worktree on macOS and Linux). An unusable record: the launcher exits 1 naming the record and the action proceeds
(AC-3.3); the listed scripts and the git hooks refuse and name the record (AC-3.1, AC-3.2). The end-to-end check runs
in CI (`installer-e2e`).

## Documentation to update

- `docs/forLLMConsumption.md`: one line under "Layout" for the root record and the two resolvers.
- `src/hooks/MIGRATION.md` §8: the launcher reads the root record; a previous registration keeps starting the in-tree
  dispatcher until it is re-registered; after a rollback, remove this release's per-host and no-commit entries before
  the older `registration --local` runs.
- `prompts/setup-claude.txt`, the paragraph on `<LAUNCHER>`: a root record in the clone's git common directory sends
  the launch to the framework root's dispatcher.
- `test/e2e_installer/pytest.ini` comment: the installer's and the framework root's end-to-end checks.
- Docstrings: `framework_settings.py` (the resolver and the record), `memory_compile.py` (path resolution),
  `framework_update_check.py` (the files live in the framework root's clone), `hooks.py` (`LAUNCHER`'s comment).
- `templates/README.md`: no new row and no new shipped script; the new hook-suite module ships with `src/hooks/`, and
  the next promotion gives `src/payload/test/test_memory_compile_root.py` a `not_installed` entry.
- `docs/reports/no-commit-install-research-2026-12-19.md` §3.2 is a dated report; the issue body records its stale
  sentence, and it is not edited.

## Residuals

As `requirements.md` § Residuals.
