# Design — issue #91: framework settings, one committed file, a shipped schema and one accessor

Tier: L. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-001 onward). The design brief
of DL-003 is cited below as B1 to B9.

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## 2026-12-22 — the operator
>
> `/auto-work` (2026-12-22): work the entire open backlog autonomously, end to end, per
> `.claude/agents/issue-work-orchestrator.md`. The run selected issue #91
> (https://github.com/Bestehorn/SoftwareFactoryFramework/issues/91) after #94 closed. The issue body is the ask.
>
> ## 2026-12-23 — the orchestrator
>
> Selected #91 from a fresh snapshot. It has no open blocked-by edge, and the bodies of #90, #93 and #95 name it as
> their dependency, so it unblocks the most work. #92 is independent and smaller; #99 needs the operator's CodeBuild
> runner role and #100 a token scope. I claimed it, classified it tier L as its body states, and derived the spec from
> the issue body, the coordination report §3 and §9, and the current readers.

## Overview

A new module, `src/payload/scripts/framework_settings.py`, holds the schema and the resolution. It is both an
importable library and a CLI. Scripts import it from their own directory. The hooks load it by path from the project.
The readers keep their own value checks and failure stances, and replace only the code that opened a file. In legacy
mode the accessor hands those readers the old values unchecked, so every reader judges them as it does today. The new
files are validated strictly, by one rule.

| Piece | Change |
|---|---|
| `src/payload/scripts/framework_settings.py` | new: schema, `read_settings`, `gitlab_token`, CLI (D1 to D8) |
| `src/hooks/hooklib.py`, `src/hooks/gate_merge_steward.py` | read through the accessor, fail open (D9) |
| `src/payload/scripts/github_wrapper.py`, `gitlab_wrapper.py`, `gitlab_api/transport.py` | read through the accessor (D9) |
| `src/payload/scripts/merge_steward.py` | `load_settings` and `read_token` through the accessor (D9) |
| `templates/config/framework.json.template` | new; `delivery.json.template` and `gitlab.json.template` retired (D8) |
| `templates/ci/*.template`, `templates/README.md` | comments and rows (D8, D10) |
| `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt` | install, migrate, name the keys (D8, D10) |
| `clients/claude/`, `clients/kiro/`, `clients/common/` | agents run the accessor (D10) |

## Design

### D1 — The module and how each reader reaches it (B1)

- **Location.** `src/payload/scripts/framework_settings.py` installs as `scripts/framework_settings.py` (the LAYOUT
  row `src/payload/` to the project root in `scripts/toolchain_manifest.py`). The module uses the standard library
  only and must stay Python 3.9-compatible (`src/hooks/ruff.toml` `target-version`). It may use
  `from __future__ import annotations`. It defines no dataclass and no `NamedTuple`: `Key` and `Settings` are plain
  classes with `__slots__`. The module therefore executes under any name, whether or not it is in `sys.modules`
  (issue 94 found that `@dataclass` resolves a string annotation through `sys.modules`). At import it only defines
  names: no logging configuration, no `sys.path` change, no file access.
- **Scripts.** `github_wrapper.py` and `gitlab_wrapper.py` already put their own directory first on `sys.path` when
  it is missing there (the `SCRIPTS_DIR` bootstrap), and then import `framework_settings` at the top level beside
  their package. `merge_steward.py` gets the same bootstrap and import. It imports no sibling today. The tests that
  load these scripts by path (`test_merge_steward.py`'s `_SPEC`, `gitlab_wrapper_fixtures.load_wrapper`,
  `test_wrapper_delivery.load`) then import the accessor from `src/payload/scripts/`.
- **Hooks.** `hooks.py` starts hooks with `python -I` (`INTERPRETER_FLAGS`) and puts only the hooks directory on
  `sys.path`, so a hook cannot import from `scripts/`. A new `hooklib._settings_module(project_dir)` loads
  `<project_dir>/scripts/framework_settings.py` in three steps: `importlib.util.spec_from_file_location(name=
  "_sff_framework_settings", location=...)`, `module_from_spec`, then `spec.loader.exec_module`. It never makes a
  `sys.modules` entry. This is the docs.python.org "Importing a source file directly" recipe without its
  `sys.modules[module_name] = module` line, which the accessor does not need because it never imports itself. The
  function returns `None` when the file is absent; an exception raised by the load propagates to its caller. A
  loaded module is cached per resolved path for the life of the process, in a module-level dict that holds loaded
  modules only. Both clients' hooks use the same project path (`.claude/hooks` and `.kiro/hooks-bin` both sit under
  `project_dir`).

The public surface (each function takes keyword arguments only, per `coding-standards.md` rule 4):

```python
class SettingsError(Exception): ...        # __init__(self, message, details=None); names files and keys, never a token
class Key: ...                             # __slots__: name, kind, default, allowed, meaning, scope
SCHEMA: Tuple[Key, ...]
NAMESPACE_DELIVERY = "delivery"; NAMESPACE_GITLAB = "gitlab"; NAMESPACES = (NAMESPACE_DELIVERY, NAMESPACE_GITLAB)
PREFIX_DELIVERY = "delivery."; PREFIX_STEWARD = "delivery.steward."
PROJECT_FILE = Path("config") / "framework.json"            # the project file, relative to the root
KEY_DELIVERY_MERGE = "delivery.merge"; ...                # one KEY_* per key outside delivery.steward.*
GIT_LOCAL_ENV: Tuple[str, ...]                             # moved from merge_steward (D9)
def isolated_git_env() -> Dict[str, str]                   # moved from merge_steward; the env of every git call here
class Settings: ...
    def value(self, *, key: str) -> object
    def origin(self, *, key: str) -> str
    def under(self, *, prefix: str) -> Dict[str, object]   # {"batch_size": 4, ...} for prefix "delivery.steward."
    ignored: Tuple[str, ...]                               # D7
def defaults_under(*, prefix: str) -> Dict[str, object]
def read_settings(*, root: Path, namespaces: Sequence[str] = NAMESPACES, trunk: bool = False,
                  project_file: Optional[Path] = None) -> Settings
def gitlab_token(*, root: Path) -> Tuple[str, Path]
def check_files(*, root: Path, trunk: bool = False) -> List[str]   # the files judged; raises listing every problem
def set_value(*, root: Path, key: str, text: str) -> Path         # the file written
def migrate(*, root: Path) -> List[str]                           # one line per file written or deleted
def schema_document() -> List[Dict[str, object]]
def main(argv: Optional[Sequence[str]] = None) -> int
```

- `Settings.value` and `Settings.origin` raise a settings error for a key the schema does not hold, and for a key
  outside the namespaces that were read. A wrong call therefore fails loudly and never answers with a default.
- `SettingsError` is the base exception class; its one subclass, `TokenMissingError`, is "no token" (D7), which
  `migrate` catches as no token. Its message names the source and the key. Its `details` is the list
  of every problem found, which the CLI prints one per line (`coding-standards.md` rules 5 and 6).
- JSON members are read through module constants (`COMMENT_MEMBER = "_comment"`, `TOKEN_MEMBER = "token"`, the
  namespace and key names), never through literals at the use site (`coding-standards.md` rule 1). The readers pass
  the namespace, prefix and `KEY_*` constants too (D9).

### D2 — The schema (B2, B4)

`SCHEMA` is a tuple of `Key(name=..., kind=..., default=..., allowed=..., meaning=..., scope=...)`. Its order is the
order of the table below. The steward rows follow the order of `STEWARD_DEFAULTS`.

| Key | Kind | Default | Allowed | Scope |
|---|---|---|---|---|
| `delivery.merge` | string | `"direct"` | `steward`, `direct` | project |
| `delivery.verification` | string | `"session"` | `watcher`, `session`, `none` | project |
| `delivery.trunk` | string | `"main"` | none | project |
| `delivery.host` | string | `""` (unset) | `""`, `github`, `gitlab` | project |
| `delivery.remote` | string | `"origin"` | none | project |
| `delivery.steward.<name>`, each `STEWARD_DEFAULTS` name | the kind of today's value | `STEWARD_DEFAULTS[name]` | none | project |
| `gitlab.hostname` | string | `""` (unset) | none | project |
| `gitlab.project_id` | string-or-integer | `""` (unset) | none | project |
| `gitlab.in_progress_label` | string | `"in-progress"` | none | project |
| `gitlab.token_type` | string | `"private"` | `private`, `bearer`, `job` | machine |

- **Kinds.**
  - `string` accepts a `str`.
  - `integer` accepts an `int` that is not a `bool`.
  - `boolean` accepts a `bool`.
  - `string-list` accepts a `list` of `str`.
  - `string-or-integer` accepts a `str` or a non-`bool` `int`. `gitlab.project_id` needs it, because a numeric ID is
    written as a JSON number today (`test_gitlab_wrapper_compat.py` `TEMPLATE_FILLED`, `PROJECT_ID`).
  - A steward key's kind is that of its default: `batch_size`, `dispatch_grace_minutes`, `train_timeout_minutes` and
    `landing_grace_minutes` are `integer`; `parallel_trains`, `require_pr_ci`, `require_approval` and
    `retry_culprit_once` are `boolean`; `reference_keywords` is `string-list`; the rest are `string`.
- **Defaults.** The steward rows copy today's `STEWARD_DEFAULTS` literally. `merge_steward.STEWARD_DEFAULTS` becomes
  `framework_settings.defaults_under(prefix=framework_settings.PREFIX_STEWARD)`, so the module holds the only
  definition (AC-7.4).
  `hooklib.DELIVERY_DEFAULTS` stays as the hooks' built-in fallback (UB-3). A test pins it equal to the schema.
- **Allowed values** equal `merge_steward.MERGE_MODES`, `VERIFICATION_MODES` and `HOSTS`, plus `""` for the host
  (B4: unset), and `gitlab_api.transport.TokenType`'s values. The steward keeps its own tuples and its checks, which
  the schema does not replace (D9).
- **Not in the schema:** the steward's checks of value shape (`train_prefix` ends with `-` and holds no `..`;
  `reference_keywords` is a non-empty list of words, none of them a closing keyword). They stay in `load_settings`,
  so `check` does not report them (§ Residuals).
- **Meanings** are one line each, taken from today's descriptions: the `_comment` of
  `templates/config/delivery.json.template`, the comments of `STEWARD_DEFAULTS`, the "Credentials" key list of the
  `gitlab_wrapper` module docstring, and `clients/common/docs/delivery.md` §1.
- **`schema_document()`** returns one dict per key: `{"key", "type", "default", "allowed", "meaning", "scope"}`.
  `type` is the kind's name, and `allowed` is a list or `null`.

### D3 — Files, layers and origins (B3)

- **Format.** Both new files are JSON objects nested by key path:

  ```json
  {"_comment": "...", "delivery": {"merge": "steward", "steward": {"batch_size": 2}}, "gitlab": {"project_id": 42}}
  ```

  `_comment` is accepted and skipped at every object level. Files are read as UTF-8 and parsed with `json.loads`.
- **Paths.** `project_file` defaults to `root / PROJECT_FILE`. The machine file and the old files are
  its siblings: `framework.local.json`, `delivery.json` and `gitlab.json` in `project_file.parent`. The token file
  is always `root / "credentials" / "gitlab-pat.txt"`. Only `merge_steward.load_settings` passes `project_file`
  (`--config`), and the sibling rule lets its tests place every file in one temporary directory.
- **Layers**, each later one winning:
  1. the schema defaults;
  2. the project layer: the project file; in legacy mode the old files (D7); with `trunk=True` the trunk copy (D6);
  3. the legacy token-type layer: `config/gitlab.json`'s `token_type`, while the token file holds no token (D7,
     AC-5.5);
  4. the machine file.
- **Origins.**
  - `default`.
  - A file's path, POSIX-style and relative to `root`, for example `config/framework.json` or
    `config/delivery.json`. A `project_file` outside `root` is named by its path as given.
  - A trunk blob as `refs/remotes/<remote>/<trunk>:config/framework.json`.
- **Namespaces.** `read_settings(namespaces=...)` resolves only the namespaces asked for. Outside legacy mode both
  new files are read and validated whole, whatever the namespaces (one rule, B5). In legacy mode only the old files
  of the namespaces asked for are opened (AC-5.4). The hooks and the steward read `(NAMESPACE_DELIVERY,)`. The GitLab
  wrapper reads `(NAMESPACE_GITLAB,)` for its config and `(NAMESPACE_DELIVERY,)` in `steward_delegate`.
- **Legacy mode** holds when the project file does not exist (with `trunk=True`: when the trunk copy has no
  `config/framework.json`, D6). A missing machine file is an empty layer.

### D4 — Validation, and how each reader fails (B5)

`_problems(document, *, source, machine)` walks a parsed new file and returns one line per problem. The walk is:

1. The top level must be an object. Otherwise: `<source> must hold one JSON object`.
2. A member is either `_comment` (skipped), a namespace, or an unknown key: `<source>: <name>: unknown key`.
3. A namespace or an object key (`delivery.steward`) must hold an object. Otherwise:
   `<source>: <key>: must be an object`.
4. In an object, a member is either `_comment`, a schema key (judged by step 5), the prefix of an object key (walked
   by step 3), or an unknown key, reported with its full dotted name.
5. A value must be of its key's kind (`<source>: <key>: must be <kind>, not <JSON type>`) and, where the key has
   allowed values, one of them (`<source>: <key>: must be one of 'steward', 'direct', not 'queue'`).
6. In the machine file, a project-scoped key is refused:
   `<source>: <key>: is project-scoped; set it in config/framework.json`.

A file that does not parse gives `<source>: not valid JSON: <msg> at line <lineno>, column <colno>`, from
`json.JSONDecodeError`'s attributes. The file is never quoted, as `gitlab_wrapper._read_config` does today. A file that
cannot be decoded as UTF-8 gives `<source>: not UTF-8 text`. `read_settings` raises one `SettingsError` whose message
joins the problems with `; ` and whose `details` lists them.

Each reader keeps its stance on a settings error (B5):

| Reader | On a `SettingsError` | Exit |
|---|---|---|
| `hooklib.delivery_settings` | returns `DELIVERY_DEFAULTS` and prints nothing | none (the gate decides as with no settings) |
| `github_wrapper.steward_delegate` | `logger.error`, the steward is not run | 2 (`EXIT_REFUSED`) |
| `gitlab_wrapper` (`_load_config`, `steward_delegate`) | a `GitLabAPIError`, logged by `main` or by `steward_delegate` | 1 (`EXIT_API_ERROR`) |
| `merge_steward.load_settings`, `read_token` | a `ConfigError`, printed as `merge_steward: <message>` | 2 (`EXIT_USAGE`) |
| the CLI | every problem on stderr | 1 |

### D5 — The CLI (B2, B5)

`main` builds an `argparse` parser (`prog="framework_settings.py"`) with these subcommands:

| Command | Prints | Exit |
|---|---|---|
| `schema [--json]` | `--json`: `json.dumps(schema_document(), indent=2)`; plain: one line per key, `<key> (<scope>, <kind>, default <json>): <meaning>` | 0 |
| `get KEY [--trunk]` | `<json value> (<origin>)` | 0; 1 for an unknown key or a settings error |
| `list [--json] [--trunk]` | `--json`: `{"<key>": {"value": ..., "origin": ...}, ...}` in schema order; plain: `<key> = <json value> (<origin>)` per key | 0; 1 |
| `check [--trunk]` | `valid: <files judged>` | 0; 1 with every problem on stderr |
| `set KEY VALUE` | `<key> = <json value> (<file written>)` | 0; 1 |
| `migrate` | one line per file written or deleted, by path | 0; 1 |

- The root is `Path.cwd()`, the anchor the wrappers use. Agents run the command from the project root.
- Results go to standard output through `sys.stdout.write`. Refusals go through `logging` (logger
  `framework_settings`), which `if __name__ == "__main__"` sets up with `logging.basicConfig(level=logging.INFO,
  format="%(message)s")`, as `gitlab_wrapper.py` does. A `SettingsError` is caught in `main` and logged with its
  `details`. Nothing is printed with a traceback. A usage error is argparse's own exit 2. `set` and `migrate` offer
  no `--trunk`, so argparse refuses it.
- **`set` parses VALUE by kind:**
  - `string`: the text verbatim;
  - `integer`: an optional `-` and decimal digits, through `int`;
  - `boolean`: `true` or `false`;
  - `string-list`: a JSON array of strings;
  - `string-or-integer`: digits become an `int`, anything else stays the text.

  A text the kind cannot parse is a refused value.
- **`set` writes as follows.** The target is the project file for a project-scoped key and the machine file for a
  machine-scoped key. An absent target is `{}`; a target that does not parse is refused.
  1. The key's path is set, creating any enclosing object, and every other member stays where it is.
  2. The result and the other new file are validated with D4. Any problem refuses the call, and nothing is written
     (AC-3.4).
  3. The result is written as `json.dumps(obj, indent=2, ensure_ascii=False) + "\n"`, UTF-8 encoded, to the file
     `tempfile.mkstemp(dir=<the target's directory>)` creates, flushed with `os.fsync` and closed, then moved over
     the target with `os.replace`. docs.python.org: `mkstemp` has "no race conditions in the file's creation, assuming that the
     platform properly implements the os.O_EXCL flag", opens the file "in binary mode", and leaves "deleting the
     temporary file" to its user; `os.replace`: "If successful, the renaming will be an atomic operation (this is a
     POSIX requirement)". A failed write or replace removes the temporary file, as `hooklib.write_json_atomic` does,
     and raises a settings error that names the target and the OS error. `config/` is created when missing.
- **`set` beside an old file.** While the project file is absent and `config/delivery.json` or `config/gitlab.json`
  exists, a project-scoped key is refused with `config/framework.json does not exist yet: run python
  scripts/framework_settings.py migrate first` (AC-3.5). Writing the project file would switch every key off the old
  files at once. A machine-scoped key is written to the machine file as usual. With no file at all, `set` creates the
  project file (AC-3.3).
- **`set` touches nothing else.** It runs no git command and opens no pull request: delivering a changed project file
  is #95's.
- **`check`** judges the files in effect. Outside legacy mode those are both new files (D4), or with `--trunk` the
  trunk copy and the machine file. In legacy mode they are the old files under the strict reading of `migrate`
  (D8 step 1), plus the machine file. It lists every problem, not only the first.

### D6 — `--trunk` (B6)

1. `read_settings(trunk=True)` first resolves `delivery.remote` and `delivery.trunk` without the trunk, from the
   checkout's project file or old files.
2. Each value must hold no whitespace, no control character, none of `:`, `~`, `^`, `?`, `*`, `[` and `\`, and
   neither `..` nor `@{`, or it is a settings error that names the key. git-scm.com `git-check-ref-format` rules 3,
   4, 5, 8 and 10 forbid each of them in a ref name. This keeps each object name on one line of `cat-file`'s standard
   input, which "read[s] objects from stdin, one per line" (git-scm.com `git-cat-file`, BATCH OUTPUT), and keeps it
   from naming another revision.
3. `ref = f"refs/remotes/{remote}/{trunk}"`.
4. One process: `subprocess.run(["git", "cat-file", "--batch"], cwd=root, input=spec, capture_output=True,
   check=False, env=isolated_git_env())`, in bytes and without a shell. `spec` is `<ref>\n<ref>:config/framework.json\n
   <ref>:config/delivery.json\n`. This is the method `hooklib.framework_stale` uses. Nothing is fetched: the ref is
   the local tracking ref.
5. Each answer is either `<object> SP missing LF`, or `<oid> SP <type> SP <size> LF <contents> LF` (git-cat-file,
   OUTPUT). The parser reads each header line and then exactly `<size>` bytes and one LF.
   - A `missing` answer for `<ref>` raises `refs/remotes/<remote>/<trunk> does not exist: fetch <remote>`.
   - A git that cannot be started, or a non-zero exit, raises a settings error that names the command's failure. It
     never falls back to the checkout's files (AC-4.2).
6. The `config/framework.json` blob, when present, is the project layer, validated by D4 with
   `source=<ref>:config/framework.json`.
7. When that blob is missing, the trunk is in legacy mode. `delivery.*` comes from the `config/delivery.json` blob,
   read by D7. `gitlab.*` comes from the checkout's `config/gitlab.json`, which is gitignored, so no trunk holds it
   (AC-4.3).
8. The token-type layer and the machine file stay local.

### D7 — The legacy fallback (B7)

- **`config/delivery.json`**, when the `delivery` namespace is read in legacy mode:
  - a file that does not parse, or whose top level is not an object, raises a settings error that names the file
    (AC-5.3);
  - `merge`, `verification`, `trunk`, `host` and `remote` are taken as the file holds them;
  - a `steward` object's members that are `STEWARD_DEFAULTS` names are taken as held;
  - every other member, and a `steward` that is not an object, is skipped and listed in `Settings.ignored` by dotted
    name (`delivery.steward.batch_sise`, `delivery.steward`, `delivery.speed`);
  - `_comment` is skipped at both levels.
- **`config/gitlab.json`**, when the `gitlab` namespace is read in legacy mode:
  - `hostname`, `project_id` and `in_progress_label` are taken as held;
  - `token_type` forms the token-type layer (below);
  - `token` and `_comment` are skipped without being listed, and any other member is listed;
  - a file that does not parse, or is not an object, raises with the position only, as `_read_config` does today:
    the file holds the token.
- **No checks on values.** Nothing taken from an old file is checked against the schema (AC-5.2). Each reader keeps
  the checks it applies today, so it accepts and refuses what it does today (AC-5.6):
  - the hooks take a non-blank string and otherwise the default;
  - the wrappers take `host or "github"`;
  - the steward keeps `MERGE_MODES`, `VERIFICATION_MODES`, `HOSTS`, `train_prefix` and `reference_keywords`, and
    refuses the `Settings.ignored` entries that are `delivery.steward` or start with `delivery.steward.`, as its
    object and unknown-key checks do today;
  - the GitLab wrapper keeps `_refuse_incomplete` and `_token_type`.
- **The token-type layer.** Whenever `config/gitlab.json` exists and parses, and the token file holds no token (rule
  1 below), its `token_type` (when present) is the token-type layer. This holds in both modes. After another machine's
  migration lands, a machine that still has its old file keeps the token type of the token it still reads from that
  file. The rule needs no git call, so the hooks never pay one.
- **The token.** `gitlab_token(root=...)` returns `(token, path)` from the first source that holds a token: not
  empty once stripped, and not starting with `PASTE_` (`gitlab_wrapper.PLACEHOLDER_MARKER`).
  1. The token file, read as bytes, decoded as UTF-8 and stripped of outer whitespace, as
     `github_wrapper._one_token` reads `credentials/github-pat.txt`. A decode error raises a settings error that names
     the file.
  2. Otherwise the `token` of `root/config/gitlab.json`, as held. Before the token is taken,
     `git check-ignore -q config/gitlab.json` runs in `root` with `env=isolated_git_env()`, as `read_token` runs it
     today through `Git.run`. git-scm.com: exit "0 — One or more of the provided paths is ignored", "1 — None of the
     provided paths are ignored", "128 — A fatal error was encountered". Any exit but 0 raises `config/gitlab.json is
     not ignored by git, so it must not hold a token: put the token in credentials/gitlab-pat.txt`. A git that cannot
     be started raises a settings error that names `git check-ignore`. This is `merge_steward.read_token`'s rule,
     which now covers the wrapper too (AC-6.2).
  3. With neither source, the call raises `credentials/gitlab-pat.txt is missing or holds the placeholder: paste
     your GitLab token (one line) into it`.

  The rule applies whether or not the project file exists: machines keep their gitignored old file until they
  migrate (B7). No message holds the token.

### D8 — Migration and installation (B8)

**`migrate(root=...)`:**

1. **Read the old files strictly.** Each old file that exists must parse and be an object. Every member must be a
   schema key of its namespace (`config/gitlab.json` also allows `token`, and both allow `_comment`), and every value
   must pass D4 step 5. Any problem refuses the run, naming the key and the file. Nothing is written (AC-5.9).
2. **Before.** Resolve every key with `read_settings(root=root)`, and the token with `gitlab_token`, catching "no
   token" as no token.
3. **Targets.**
   - The project file is the existing one. When it is absent, it is
     `{"delivery": <config/delivery.json's object without _comment>, "gitlab": {<hostname, project_id,
     in_progress_label as held>}}`, a namespace left out when it is empty.
   - The machine file is the existing one, plus `gitlab.token_type` from `config/gitlab.json` when the machine file
     does not set it.
   - The token file keeps a token it already holds. Otherwise it receives `config/gitlab.json`'s `token`.
4. **The invariant.** Resolve every key from the targets in memory, as if the old files were gone. IF any value
   differs from step 2, or the token would differ, THEN refuse, naming the first key that differs, and write nothing
   (AC-5.8). A token that would differ is named as `the GitLab token`, never by value. On a checkout whose project
   file already exists, the old files answer nothing (D3). Deleting them therefore changes no value, and only the
   token and its type move.
5. **Write.** Each target that differs from the disk goes through the write of D5 step 3, the machine file before
   the token file, so every intermediate state resolves the token type as step 2 did. The token file receives the
   token and LF. `tempfile.mkstemp` makes its temporary file "readable and writable only by the creating user ID"
   (docs.python.org), so the file is owner-only where the OS honours a mode. `credentials/` is created when missing.
6. **Verify, then delete.** Read back with `read_settings(root=root)` and `gitlab_token`, and compare with step 2
   again. Where step 3 gave the token file a token, the token read back must also come from
   `credentials/gitlab-pat.txt`. Only then delete `config/delivery.json` and `config/gitlab.json`. If the read-back
   fails, the old files stay and the run exits 1 naming the problem.
7. **No old file** means `nothing to migrate`, exit 0, nothing written (AC-5.11).
8. **Output.** The output names paths only. The token is never printed or logged (AC-5.10).

**`prompts/update.txt`** gets a section `## Settings: config/framework.json (issue 91)` after "## Delivery". Its items:

1. In the update worktree, before step 5 writes any file, the main checkout's gitignored `config/gitlab.json`, when
   there is one, is copied into the worktree, where it is gitignored too. A linked worktree holds only tracked files,
   so without the copy `migrate` would lose the GitLab project keys. Step 5 installs the accessor and its readers like
   any asset: the hooks, `scripts/framework_settings.py`, the installed wrappers and `scripts/merge_steward.py`. Where
   the worktree then holds `config/delivery.json` or `config/gitlab.json`, nothing writes `config/framework.json` or
   `credentials/gitlab-pat.txt` until `python scripts/framework_settings.py migrate` has run: no template copy, no
   Part 5.3 (Kiro: Part 6.2) stub or `set`, and no "## Delivery" item 2 file. `migrate` writes them. The rest of
   Part 5.3 (Kiro: Part 6.2) and "## Delivery" item 2 then applies under setup Rule 1: a stub only where its file is
   missing, and a `set` only for a key `migrate` did not carry. `config/framework.json` and the deletion of
   `config/delivery.json` are committed in this update's hook commit, with the accessor and its readers, before step
   7 writes the marker. A refusal names the key: correct the old file and run it again. If a rebase meets a trunk
   change to `config/delivery.json`, take the trunk's `config/delivery.json`, remove `config/framework.json`, and
   repeat this item's copy, `migrate` and the `set` commands that followed it.
2. Step 9, after the fast-forward of the main checkout and before its self-test, runs `python
   scripts/framework_settings.py migrate` there. That moves this machine's token into `credentials/gitlab-pat.txt`
   and its `token_type` into `config/framework.local.json`, and deletes its `config/gitlab.json`.

Step 5 begins with one clause: first copy `config/gitlab.json` and hold every write of `config/framework.json` and
`credentials/gitlab-pat.txt` until `migrate`, per "## Settings" item 1.

Step 8's condition becomes "where `python scripts/framework_settings.py get delivery.merge` prints `"steward"`". "##
Delivery" item 1 ends "until `delivery.merge` says so". Item 2 writes its keys into `config/framework.json` with
`set`, after `migrate` where an old file exists: `delivery.host`, `delivery.trunk` and the workflow keys, with
`delivery.merge` and `delivery.verification` at their defaults. Item 3's switch becomes `set delivery.merge steward`
and `set delivery.verification watcher` (`none` where nothing deploys).

**`templates/config/framework.json.template`** (new):

```json
{
  "_comment": "Copy to config/framework.json (TRACKED). Only the values this project changes; every key, its default and its meaning: python scripts/framework_settings.py schema. Change a value with python scripts/framework_settings.py set <key> <value>; validate with check. Machine-only values (gitlab.token_type) go in config/framework.local.json (gitignored), the GitLab token in credentials/gitlab-pat.txt. Keep the gitlab object only on a GitLab project.",
  "delivery": {"host": "{{HOST}}", "steward": {"deploy_workflow": "{{DEPLOY_WORKFLOW_FILE}}"}},
  "gitlab": {"hostname": "gitlab.com", "project_id": "PASTE_YOUR_PROJECT_ID_HERE"}
}
```

`config/toolchain.json` lists `templates/config/*` under `not_installed`, so the template needs no manifest edit.

**The setup prompts:**

| Prompt | Section | Change |
|---|---|---|
| `setup-claude.txt` | PART 3 fenced block | under `# Sensitive config` keep `config/gitlab.json`; add `config/framework.local.json` |
| `setup-claude.txt` | Part 5.3 | copy `src/payload/scripts/framework_settings.py` to `scripts/framework_settings.py`, whether or not a wrapper is installed. For GitLab, stub `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template` (one line `PASTE_YOUR_GITLAB_TOKEN_HERE` each) and set `gitlab.hostname` and `gitlab.project_id` with `set`. The sentence keeps its copy of `gitlab_wrapper.py` and `gitlab_api/` (`test_setup_prompts_gitlab_wrapper.py`) |
| `setup-claude.txt` | Part 7.1 | the fenced block: `cp templates/config/framework.json.template config/framework.json # TRACKED: fill delivery.host, the workflows`; item 1 names `delivery.host`, `delivery.trunk`, `delivery.steward.ci_workflow`, `deploy_workflow`, `batch_size` and `parallel_trains`; the token sentence names `credentials/gitlab-pat.txt`; item 6's bootstrap keeps the defaults and switches with `set` |
| `setup-claude.txt` | Part 11 items 10 and 14 | item 14: `python scripts/framework_settings.py check` exits 0 and `get delivery.merge` names the mode |
| `setup-kiro.txt` | PART 3, Part 6.1 table, Part 6.2, Part 6.4, Part 7.5, 8.24, PART 13 item 12 | the same changes. In Part 6.2, `credentials/gitlab-pat.txt.template` and `credentials/gitlab-pat.txt` replace the two `config/gitlab.json` bullets, and `scripts/framework_settings.py` is copied from `src/payload/scripts/framework_settings.py` whether or not a wrapper is installed |
| both | appendices "Templates referenced", "Shipped Python" | `config/framework.json.template` replaces the two old templates; `scripts/framework_settings.py` is listed |

**Retired:** `templates/config/delivery.json.template` and `templates/config/gitlab.json.template`. Their rows in
`templates/README.md` give way to one row, `config/framework.json.template` to `config/framework.json`, "Always". The
"Shipped Python" table gains `scripts/framework_settings.py`, "Always (the settings accessor; the hooks, the wrappers
and the steward read through it)". The `scripts/merge_steward.py` row's "With `delivery.json`" becomes "With the
delivery settings". `test/test_layout.py` `test_every_framework_path_named_in_a_live_file_exists` refuses any live
file that still names a retired path. That includes the one comment line `# The keys of config/gitlab.json
(templates/config/gitlab.json.template; ...)` in each GitLab test module, `gitlab_api/transport.py` and
`test/test_gitlab_api_call_properties.py`. That line becomes `# The keys of config/gitlab.json as
gitlab_wrapper_fixtures.write_config takes them (the gitlab.* settings and the token).` No test logic changes.

### D9 — The code readers (B9)

**`src/hooks/hooklib.py`:**

- `DELIVERY_CONFIG` is removed. `DELIVERY_DEFAULTS` stays.
- New `SETTINGS_SCRIPT = Path("scripts") / "framework_settings.py"`, `SETTINGS_MODULE_NAME =
  "_sff_framework_settings"`, and the cache `_SETTINGS_MODULES: Dict[Path, ModuleType]`.
- `delivery_settings(project_dir)`:
  1. `module = _settings_module(project_dir=project_dir)` and `module.read_settings(root=project_dir,
     namespaces=(module.NAMESPACE_DELIVERY,))` both run inside one `except Exception:  # noqa: BLE001`, as
     hooklib's other fail-open reads, which returns `dict(DELIVERY_DEFAULTS)`. An absent accessor (`None`) returns it
     too. The module is project code, and any failure fails open (UB-3).
  2. For each key of `DELIVERY_DEFAULTS`, `value(key=module.PREFIX_DELIVERY + name)` is taken when it is a non-blank
     `str`, stripped, as today.
- `project_wrapper` is unchanged apart from its docstring, which now names `delivery.host`.
- The selftest's scratch project has no `scripts/` (`hooks.py` `selftest`), so it reads the defaults, as it does
  today with no delivery file.

**`src/hooks/gate_merge_steward.py`:** behaviour unchanged. The docstring and the refusal text name
`delivery.merge = steward` instead of `config/delivery.json: merge = steward`. The text keeps `enqueue-pr`, which
`test_the_trunk_is_written_only_by_the_steward` asserts. The `gate_claim.py` comment naming `config/delivery.json`
`host` names `delivery.host`.

**`src/payload/scripts/github_wrapper.py`:**

- `DELIVERY_CONFIG` is removed, and `import framework_settings` is added after the bootstrap.
- `steward_delegate(verb, args, token, host)` keeps its signature. It reads `framework_settings.read_settings(
  root=Path.cwd(), namespaces=(framework_settings.NAMESPACE_DELIVERY,))`. On `SettingsError` it calls
  `logger.error("%s: %s", verb, exc)` and returns `EXIT_REFUSED` (2), the code of a credential refusal (module
  docstring). Otherwise `primary = str(settings.value(key=framework_settings.KEY_DELIVERY_HOST) or HOST_GITHUB)`.
- The mismatch message names `delivery.host` instead of the file.
- The other verbs never call the accessor (UB-5).

**`src/payload/scripts/gitlab_wrapper.py`:**

- `CONFIG_FILE` and `DELIVERY_CONFIG` are removed. `REQUIRED_KEYS` becomes `REQUIRED_SETTINGS =
  (framework_settings.KEY_GITLAB_HOSTNAME, framework_settings.KEY_GITLAB_PROJECT_ID)`. `import framework_settings`
  is added after the `SCRIPTS_DIR` bootstrap.
- `_read_settings()` turns a `SettingsError` into `GitLabAPIError(str(exc))`.
- `_refuse_incomplete(*, settings)` refuses an empty or `PASTE_` value with `gitlab.hostname is not set (<origin>):
  run python scripts/framework_settings.py set gitlab.hostname <value>`.
- `_load_token()` returns `framework_settings.gitlab_token(root=Path.cwd())`. A `SettingsError` becomes a
  `GitLabAPIError`. `_refuse_token_characters(*, token, source)` names the source file, never the value.
- `_token_type(*, settings)` treats `None` or `""` as `private`. Anything else goes through `token_type_of`, and a
  refusal names the origin.
- `_load_config()` keeps its name and returns the same mapping: `FIELD_HOSTNAME`, `FIELD_PROJECT_ID`, `FIELD_TOKEN`,
  `FIELD_TOKEN_TYPE`, and `FIELD_IN_PROGRESS_LABEL` (a falsy value becomes `DEFAULT_IN_PROGRESS_LABEL`), in today's
  check order: hostname, project_id, then the token.
- `_refuse_unless_ephemeral` keeps its signature. Its message names `gitlab.project_id` instead of the file.
- `steward_delegate` reads `delivery.host`, and names it in the mismatch message, as the GitHub wrapper does. A
  `SettingsError` is logged as the GitHub
  wrapper logs it and returns `EXIT_API_ERROR` (1).
- The module docstring's "Exit codes" ("a refused setting or token") and "Credentials" sections list the four
  `gitlab.*` keys, the machine file, the token file and the one-release fallback.

**`src/payload/scripts/gitlab_api/transport.py`:** `FIELD_*`, `TokenType`, `token_type_of` and
`Transport.from_config` are unchanged. The comment above the fields, the module docstring's sentence on where the
token comes from, and the `TokenType` and `Transport.from_config` docstrings describe the mapping `_load_config`
builds. The docstring of `gitlab_api/commands/call.py` names `gitlab.project_id` instead of the file.

**`src/payload/scripts/merge_steward.py`:**

- The bootstrap and `import framework_settings` are added. `CONFIG_PATH = ROOT / framework_settings.PROJECT_FILE`.
  `STEWARD_DEFAULTS = framework_settings.defaults_under(prefix=framework_settings.PREFIX_STEWARD)`. `GIT_LOCAL_ENV`
  and `isolated_git_env` move to the accessor, and `merge_steward` binds both names to the accessor's, so `Git.run`
  and the tests' `ms.isolated_git_env()` are unchanged.
- `load_settings(path: Path = CONFIG_PATH)`:
  1. `read_settings(root=ROOT, namespaces=(framework_settings.NAMESPACE_DELIVERY,), project_file=path)`. A
     `SettingsError` becomes a `ConfigError` with its message.
  2. An `ignored` entry `delivery.steward` raises today's `'steward' must be an object`. Entries starting with
     `PREFIX_STEWARD` raise today's `unknown steward setting(s) [...] — a typo would silently use a default`, with
     the names after the prefix.
  3. `steward = settings.under(prefix=framework_settings.PREFIX_STEWARD)`. `merge`, `verification`, `trunk` and
     `remote` are `str(value)`; `host` is `str(value or "github")` (B4, UB-2, UB-4).
  4. Today's checks follow unchanged.
- `read_token`: the gitlab branch takes `framework_settings.gitlab_token(root=ROOT)[0]`. A `SettingsError` becomes
  `ConfigError(f"{exc}; or pass the token with --token-stdin (the wrapper's delivery verbs do) or --token-file")`.
  Today's empty-or-`PASTE` check stays. The github branch and the token options are unchanged.
- `main`'s enqueue refusal says `delivery.merge is {merge!r}; the steward is not this project's merge path (set
  delivery.merge to 'steward' to enable it)`. The non-JSON `HostError` of `http_json` ends `Set
  delivery.steward.cookie_file`. The `ConfigError` docstring and the module docstring name the settings.
- `--config` keeps its option name and now names a framework.json-shaped file (B9).

**CI templates (AC-7.6):** comments only.

- `github-merge-steward.yml.template`'s first line ends `(delivery.merge = steward in config/framework.json)`.
- `github-steward-wake.yml.template` names "the CI workflow `delivery.steward.ci_workflow` names".
- `gitlab-delivery.gitlab-ci.yml.template` says "`delivery.merge` and `delivery.verification` select the modes", and
  its merge-trains paragraph says `delivery.merge` keeps `steward`.

None passes `--config` or reads a file, and the steward job reads the default branch's `config/framework.json`.

### D10 — The texts (B9)

The rule for every edit: an instruction to read the mode becomes the command, a text that depends on a mode names
the key and value, and a description of the mechanism names "the delivery settings".

| File | Section | New text (the substance) |
|---|---|---|
| `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md` | "D3. Conventions" | record the delivery mode from `python scripts/framework_settings.py get delivery.merge` and `get delivery.verification` (defaults `direct`, `session`) |
| `clients/claude/commands/work-issue.md` | "Step 7" | run `python scripts/framework_settings.py get delivery.merge` and `get delivery.verification`, then read `.claude/docs/delivery.md` |
| `clients/claude/commands/issues-work.md` | "## The lifecycle to run" | the delivery mode from `python scripts/framework_settings.py get delivery.merge` |
| `clients/claude/commands/auto-work.md`, `clients/kiro/prompts/auto-work.md` | "# Setup, then the loop" | the delivery mode (`python scripts/framework_settings.py get delivery.merge`; default direct merge, session verification) |
| `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md` | "Step 1" | where `delivery.verification` is `watcher` |
| `clients/claude/commands/continue-work.md`, `clients/kiro/prompts/continue-work.md` | the paragraph "Then continue the recorded phase" | under the steward or watcher mode (`delivery.merge`, `delivery.verification`) |
| `clients/common/phases/spec-phase-implement.md` | "## The end-to-end check runs in CI" | where `delivery.verification` is `watcher` |
| `clients/common/docs/delivery.md` | §1 heading and the line under the table; §5; §6 heading | `## 1. The modes (delivery.merge, delivery.verification)`; "Unset = `direct` + `session`. Run `python scripts/framework_settings.py get delivery.merge` (and `delivery.verification`) at the PR step; never guess the mode; `schema` lists every key"; "`delivery.host`"; "names configurable as `delivery.steward.<name>_label`"; §2 `delivery.steward.reference_keywords` |
| the front-matter `description` of the Claude orchestrator, `work-issue.md`, `issues-work.md`, `close-session.md`; `clients/kiro/agents/issue-work-orchestrator.json` `description`; the Claude orchestrator's "# Conventions"; the Kiro orchestrator's "# Role and Identity"; `clients/claude/README.md` "Spec-driven + test-driven workflow"; `clients/claude/rules/parallel-by-default.md` "## What waits, and how" | — | "per the delivery settings" / "(`delivery.merge`)"; the rule's line, and its Kiro twin in `setup-kiro.txt` 8.36, stay no longer than today's (`test/test_instruction_corpus_budget.py`) |
| `prompts/setup-claude.txt`, `prompts/setup-kiro.txt` | every other site that names `config/delivery.json` or `config/gitlab.json`: the header changelog lines, PART 1 tree, Part 5.3 "In-progress convention", Parts 6.1, 6.2, 8.2/8.22, 8.36, 8A.2, 12.1, 12.2b, PART 13 intro, 13.3, the "Claude Code config files" appendix row | the key or "the delivery settings in `config/framework.json`"; Part 13.3: "then by `delivery.merge`: **QUEUE** (`steward`: `enqueue-pr` ...)" |
| `docs/forLLMConsumption.md` | "## Layout" | one bullet: `src/payload/scripts/framework_settings.py`, the settings accessor (schema, `get`/`list`/`set`/`check`/`migrate`), read by the hooks, wrappers and steward |

`src/hooks/MIGRATION.md` §9, a dated record of the 2026-10-26 migration, keeps its wording. It is outside the scan of
AC-8.3.

## Testing Strategy

The suites are the product suites `src/payload/test/` and `src/hooks/tests/`, and this repository's `test/`. CI's
`verify` job runs them in its `tests` leg (`run_checks.py --group tests`), as `pyproject.toml` `testpaths` lists them.
Each module is mypy-clean (`test/test_mypy_baseline.py`) and holds its expected strings in module constants
(`coding-standards.md` rule 1).

- **`src/payload/test/test_framework_settings.py`** (new; AC-1 to AC-6, UB-2). It loads `SCRIPT =
  Path(__file__).resolve().parents[1] / "scripts" / "framework_settings.py"` by path, unregistered, as
  `gitlab_wrapper_fixtures.load_wrapper` loads the wrapper. Every test works in `tmp_path`.
  - It holds `TODAYS_DEFAULTS`, a literal mapping of every key to today's default, copied from today's
    `STEWARD_DEFAULTS`, `DELIVERY_DEFAULTS` and the wrapper's defaults. That literal is the UB-2 oracle.
  - Seams:
    - `subprocess.run` is replaced by a recorder that delegates, to see the git calls;
    - `os.replace` and `tempfile.mkstemp` are spied;
    - the CLI runs in-process (`main(argv=...)` under `monkeypatch.chdir`) and as a `sys.executable` child with a
      bounded `timeout`.
  - Git fixtures run `git init -b main`, `git init --bare -b main` and `git push` against a local bare repository.
    Each call passes `test_merge_steward.py`'s `IDENTITY` options whole: `core.hooksPath=<an empty directory>`,
    `user.name`, `user.email`, `commit.gpgsign=false` and `init.defaultBranch=main`.
  - Every row that puts a token in `config/gitlab.json` runs in a `tmp_path` initialised as its own git repository,
    whose `.gitignore` names that file except in the AC-6.2 rows. Outside a repository of its own, `git check-ignore`
    answers from whatever repository encloses `tmp_path`.
- **`src/payload/test/test_framework_settings_e2e.py`** (new; AC-9, § End-to-end check). Its git calls use the same
  `IDENTITY` options and `git init -b main` / `git init --bare -b main` fixtures as `test_framework_settings.py`.
- **`test/test_framework_settings_readers.py`** (new; AC-2.6, AC-7.5). Framework-only: it reads `src/hooks/` and uses
  `sys.stdlib_module_names` (Python 3.10+), on CI's Python 3.10, as `test/test_gitlab_api_properties.py` holds the
  wrapper's import scan. The shipped suites stay Python 3.9.
  - `test_the_accessor_imports_only_the_standard_library`: an AST scan of the accessor finds no import outside
    `sys.stdlib_module_names`.
  - `test_no_reader_opens_an_old_file`: an AST scan of `src/hooks/hooklib.py`, `src/hooks/gate_merge_steward.py`,
    `github_wrapper.py`, `gitlab_wrapper.py`, `gitlab_api/transport.py` and `merge_steward.py`. It looks at string
    constants outside docstrings, f-string parts included, for the substrings `delivery.json` and `gitlab.json`, and
    at the absence of the removed path constants.
- **`src/payload/test/gitlab_wrapper_fixtures.py`.** `write_config(*, root, config)` keeps its signature and its
  input, the mapping of `config/gitlab.json`'s keys. It writes:
  - `hostname`, `project_id` and `in_progress_label` to `root/config/framework.json` under `gitlab`;
  - `token_type` to `root/config/framework.local.json`;
  - `token` with LF to `root/credentials/gitlab-pat.txt`;
  - any other member under `gitlab` in the project file, so that a test passing an odd key sees the refusal.

  It returns the project file. Every module that calls it changes nothing (B9). Its docstring states the mapping.
- **Hooks tests.**
  - `src/hooks/tests/test_delivery_gates.py` gets `install_accessor(arena)`, which copies the accessor into
    `arena/scripts/`. The source is the first that exists of `HOOKS_DIR.parent / "payload" / "scripts" /
    "framework_settings.py"` (this repository) and `HOOKS_DIR.parents[1] / "scripts" / "framework_settings.py"` (an
    installed `.claude/hooks/tests/`). When neither exists, an assertion names both paths.
  - `steward_project(arena, trunk, source)` runs `install_accessor` and writes either `config/framework.json` or
    `config/delivery.json`. A fixture parameter runs the steward-gate rows on both forms.
  - `src/hooks/tests/test_session_verdict.py`'s `steward_config` and `two_wrappers` write `config/framework.json`
    and install the accessor.
- **Wrapper and steward tests.**
  - `test_wrapper_delivery.py` keeps its delivery.json rows, which now exercise the fallback, and gains the same rows
    on `config/framework.json`. It is installed into projects next to the accessor, so both forms run there too.
  - `test_gitlab_wrapper_compat.py` writes `config/gitlab.json` itself with `write_json` (in `test_load_config_
    refusals`, `test_delivery_verb_through_main`, `check_form` and the claim tests), in a `tmp_path` that is no
    repository of its own, where `git check-ignore` answers from whatever encloses it. So each of those writes goes
    through `fixtures.write_config` instead, and `test_delivery_verb_through_main` merges its `delivery` object into
    the project file `write_config` returns. `refusal_cases` keeps its cases. The one whose meaning changes is
    `token-trailing-newline`: in the token file a trailing line feed ends the line (D7). That case moves to the
    legacy form, a `config/gitlab.json` in a git-initialised `tmp_path` whose `.gitignore` names it, where it is
    still refused and the message holds `U+000A`, which only the character refusal names. With no file at all, the
    `file-missing` case and `test_script_without_config_exits_1` assert that the refusal names `gitlab.hostname`.
  - `test_merge_steward.py`'s `World.__init__`, `test_a_closing_keyword_is_never_a_reference_keyword` and
    `test_a_direct_project_tick_is_green_and_lands_nothing` write their object as `{"delivery": {...}}` to a
    `framework.json`.
- **No property-based test.** No criterion quantifies over an open input domain. The resolution criteria quantify
  over the schema's keys, a finite tuple, so they are parametrized over `SCHEMA` exhaustively. The product suite uses
  no Hypothesis.
- **No skips.** Git is on PATH in CI and locally (`test/test_layout.py` already needs it).

## End-to-end check

E2E: `src/payload/test/test_framework_settings_e2e.py`, run by CI's `verify` job in its `tests` leg
(`.github/workflows/ci.yml`, `run_checks.py --group tests`).

- **`test_the_cli_drives_a_repository_with_a_bare_remote` (AC-9.1).** A bare `remote.git` and a checkout `work`
  whose `origin` is that bare repository. The accessor runs as a child, `sys.executable SCRIPT <args>`, with
  `cwd=work`:
  1. `work` commits `config/delivery.json` (`merge: steward`) and a `.gitignore` naming `config/gitlab.json`,
     `config/framework.local.json` and `credentials/`, and pushes `main`. `config/gitlab.json`, holding a hostname,
     a project path and a test token, stays untracked.
  2. `get delivery.merge` prints `"steward" (config/delivery.json)`, and `check` exits 0.
  3. `set delivery.merge direct` exits 1 and names `migrate`.
  4. `migrate` exits 0. Then `config/framework.json` wraps both objects and the token file holds the token. Both old
     files are gone, and no output of any child holds the token.
  5. `get delivery.merge --trunk` prints `"steward" (refs/remotes/origin/main:config/delivery.json)`: the trunk is
     still legacy.
  6. `set delivery.merge direct`, a commit and a push. `get delivery.merge --trunk` then prints `"direct"
     (refs/remotes/origin/main:config/framework.json)`.
  7. `set gitlab.token_type bearer`, then `list --json`: `gitlab.token_type` has origin `config/framework.local.json`
     and `delivery.merge` origin `config/framework.json`.
  8. `set delivery.steward.batch_sise 3` exits 1 naming the key, and both files are byte-identical before and after.
  9. A hand-written `{"delivery": {"merge": "steward"}}` in the machine file makes `check` exit 1 naming
     `delivery.merge`. The machine file then gets its step-7 bytes back.
  10. With `delivery.remote` set to `upstream`, `get delivery.merge --trunk` exits 1 naming
      `refs/remotes/upstream/main`.
- **`test_deploy_guard_reads_trunk_and_remote_from_framework_json` (AC-9.2).**
  1. `work/scripts/` receives copies of `merge_steward.py` and `framework_settings.py`, so the steward's `ROOT` is
     `work`.
  2. `config/framework.json` sets `delivery.trunk` to `develop` and `delivery.remote` to `upstream`. `upstream` is the
     bare repository and the checkout's only remote; it has no `origin`. Two commits on `develop` are pushed.
  3. `sys.executable scripts/merge_steward.py deploy-guard --event-file event.json`, with `{"after": <tip>}`, exits 0
     and prints `the tip of develop`.
  4. With the first commit instead, it exits 4 (`EXIT_REFUSED`) and prints `superseded`.

  `deploy-guard` uses git only: no token and no tracker (`main`: "git only: no token, no tracker"). So the check runs
  offline.
- **`test_deploy_guard_reads_a_legacy_delivery_json` (AC-5.6).** The same run with `config/delivery.json` holding the
  same values gives the same exits and lines.

## Correctness Properties

All are example tests, except the rows marked subprocess.

- **AC-1.1, AC-1.2:** `{key.name for key in SCHEMA}` equals the five delivery keys, the `delivery.steward.` prefix
  over `TODAYS_DEFAULTS`' steward names, and the four gitlab keys. Every entry has a non-empty `meaning`, a `scope` in
  `{project, machine}` and a known kind. No key's name contains `token` except `gitlab.token_type`.
- **AC-1.3:** the keys whose scope is `machine` are exactly `{"gitlab.token_type"}`.
- **AC-1.4 (subprocess):** `schema --json` parses as a list with one object per `SCHEMA` entry, in order. Each object
  has exactly the six fields, and `default` equals `TODAYS_DEFAULTS`. Exit 0.
- **AC-2.1:** parametrized over `SCHEMA`. For each key, a value of its kind other than the default is written into
  the project file: `value` returns it with origin `config/framework.json`. A third value in the machine file wins
  for a machine-scoped key. For a project-scoped key the machine file is refused (AC-3.1). With no file, the result
  is the default with origin `default`.
- **AC-2.2:** a project file with `_comment` at the top, in `delivery` and in `delivery.steward`, and holding one key
  only, resolves that key and defaults the rest.
- **AC-2.3 (subprocess):** `get delivery.steward.batch_size` prints `2 (config/framework.json)`, and `get
  delivery.merge` prints `"direct" (default)`.
- **AC-2.4 (subprocess):** `list --json` holds every key in schema order, each with exactly `value` and `origin`.
- **AC-2.5, AC-2.6:**
  - the module loads by path under a fresh name with no `sys.modules` entry, and `read_settings` works;
  - a child `python -I` that puts `SCRIPT`'s directory on `sys.path` imports `framework_settings`;
  - an AST scan finds no `dataclass` or `NamedTuple`;
  - `test_the_accessor_imports_only_the_standard_library` (`test/test_framework_settings_readers.py`).
- **AC-3.1:** parametrized cases, each naming the file and the dotted key:
  - an unknown top-level member;
  - `delivery.speed`;
  - `delivery.steward.batch_sise`;
  - `delivery.steward.batch_size` given `"4"`, and given `true`;
  - `delivery.merge` given `"queue"`;
  - `delivery` given a list;
  - `delivery.merge` given an object;
  - `delivery.merge` in the machine file;
  - `{not json`, whose message holds `line 1` and none of the file's text.

  One file with three problems yields three `details`.
- **AC-3.2:** `check` with two problems exits 1 and lists both, writing nothing (the directory listing and every
  file's bytes are unchanged). On valid files it exits 0 and names them.
- **AC-3.3:** `set delivery.steward.batch_size 2` creates `config/`, the file, `delivery` and `steward`. `set
  gitlab.token_type bearer` writes only the machine file. A second `set` keeps an existing `_comment` and a sibling
  key. Each kind's parse is checked: `true`, `-1`, `["refs"]`, `42` for `gitlab.project_id`.
- **AC-3.4:** an unknown key, `set delivery.merge queue`, `set delivery.steward.batch_size four`, and a valid `set`
  while the other new file holds a problem: each exits 1, and both files' bytes are unchanged.
- **AC-3.5:** with only `config/delivery.json`, `set delivery.merge direct` exits 1 naming `migrate` and creates no
  file, and so does `set gitlab.hostname h` with only `config/gitlab.json`. `set gitlab.token_type job` writes the
  machine file.
- **AC-3.6:** the `os.replace` spy sees one call, from a temporary file in the target's directory to the target. The
  recorder sees no git call during a `set`.
- **AC-3.7 (subprocess):** an unknown subcommand exits 2. A refused `set` exits 1 with no `Traceback` on stderr. A
  successful `get` exits 0.
- **AC-4.1 (git fixture):** after a push of a project file with `delivery.merge: steward`, a local edit to `direct`
  is not answered with `--trunk`. The value is `steward`, with origin `refs/remotes/origin/main:config/framework.json`.
  A machine-file `gitlab.token_type` still answers from `config/framework.local.json`.
- **AC-4.2:** a remote with no fetched `main` raises a message naming `refs/remotes/origin/main`, and the local value
  is not returned.
- **AC-4.3:** a trunk that holds only `config/delivery.json` answers `delivery.merge` from it, with the `:config/
  delivery.json` origin. `gitlab.hostname` comes from the checkout's `config/gitlab.json`.
- **AC-4.4:**
  - the recorder sees exactly one git process for a trunk read: argv `["git", "cat-file", "--batch"]`, its `input`
    holding the three object names, and `shell` never set;
  - a blob with a multi-line JSON body and a blob of an exact size are parsed;
  - `delivery.trunk` given `"main\nx"`, `"a b"`, `"a:b"`, `"main~1"`, `"main@{1}"` or `"a..b"` raises naming
    `delivery.trunk`, before any git call.
- **AC-5.1:** with only the old files, each delivery key and each project-scoped gitlab key answers from its file,
  with that origin. A machine-file key overrides.
- **AC-5.2:** `delivery.steward.batch_size: "4"` and `delivery.merge: "queue"` come back as held. `{"speed": 1,
  "steward": {"batch_sise": 3}}` lists `delivery.speed` and `delivery.steward.batch_sise` in `ignored`, and
  `"steward": "x"` lists `delivery.steward`. A `token` and a `_comment` are not listed.
- **AC-5.3, AC-5.4:** a `{not json` `config/delivery.json` makes a `delivery` read raise, naming the file, while a
  `gitlab` read succeeds. A broken `config/gitlab.json` raises with its position only, without its text, and a
  `delivery` read is unaffected. With the other namespace's old file a directory, so that any open of it raises, each
  read still succeeds.
- **AC-5.5:** `config/gitlab.json` with `token_type: bearer` and no token file answers `bearer` from
  `config/gitlab.json`, with and without a project file. A machine file's `job` wins. With a token file holding a
  token the layer is absent, and the answer is the project's value or the default. With a token file holding
  `PASTE_YOUR_GITLAB_TOKEN_HERE` the answer is still `bearer`.
- **AC-5.6 (subprocess, the E2E module):** `test_deploy_guard_reads_a_legacy_delivery_json`. Also, in the reader
  suites, every pre-existing delivery.json row stays green (`test_wrapper_delivery.py`, `test_delivery_gates.py`'s
  legacy parameter, `test_merge_steward.py`'s legacy cases).
- **AC-5.7:** both old files are migrated into exactly `{"delivery": <delivery.json minus _comment>, "gitlab":
  {"hostname", "project_id", "in_progress_label"}}`. The machine file holds `{"gitlab": {"token_type": ...}}`, and
  the token file holds the token and LF.
- **AC-5.8:**
  - for every key, `read_settings` before and after the run gives equal values;
  - `gitlab_token` gives the same token;
  - when the project file exists and the old `config/gitlab.json` holds another `hostname`, the run succeeds and the
    value stays the project file's;
  - when the machine file sets `token_type: job` and the old file `bearer`, the machine file is kept and the answer
    stays `job`;
  - a read-back failure, simulated by patching `read_settings` to raise once `config/framework.json` exists on disk,
    leaves both old files in place and exits 1.
- **AC-5.9:** `config/delivery.json` with `"speed": 1`, then with `"merge": "queue"`: each run exits 1 naming the key.
  Every file under `config/` and `credentials/` keeps its bytes, and no new file appears.
- **AC-5.10:**
  - on POSIX, `stat.S_IMODE` of the token file is `0o600`;
  - on every platform the `tempfile.mkstemp` spy sees the token file's temporary file made in `credentials/`;
  - with `caplog` and `capsys`, no record or stream holds the token;
  - the same `caplog`/`capsys` assertion on a refused run whose `config/gitlab.json` token ends in a line feed: exit
    1, nothing written, and no record or stream holds the token without its line feed, so neither the held value
    nor its `repr` appears.
- **AC-5.11:** an empty `config/` gives exit 0, `nothing to migrate` and no new file.
- **AC-5.12, AC-5.13, AC-5.14:** in `test/test_framework_settings_texts.py`:
  - AC-5.12: `prompts/update.txt`'s `## Settings` section names `migrate` in the update worktree and says that
    `config/gitlab.json` is copied before step 5 writes any file, and that where an old file exists nothing writes
    `config/framework.json` or `credentials/gitlab-pat.txt` until `migrate` has run; the section says the commit lands
    `before step 7 writes the marker`; and step 9 runs `migrate` after the fast-forward;
  - AC-5.13: each prompt's accessor copy (setup-claude Part 5.3, setup-kiro Part 6.2) holds
    `src/payload/scripts/framework_settings.py` and `whether or not a wrapper is installed`, and the prompt names
    `templates/config/framework.json.template`; its GitLab copy step names `credentials/gitlab-pat.txt` and `credentials/gitlab-pat.txt.template`; each PART 3
    `.gitignore` block holds `config/framework.local.json` and `config/gitlab.json`;
  - AC-5.14: the old templates are absent, and `test_every_framework_path_named_in_a_live_file_exists` stays green.
- **AC-6.1:**
  - a token file holding `glpat-a` wins over a gitlab.json token, whose file is ignored by git;
  - a token file holding `PASTE_YOUR_GITLAB_TOKEN_HERE` yields the gitlab.json token, with the gitlab.json path;
  - both hold whether or not `config/framework.json` exists.
- **AC-6.2:** in a git repository without a `.gitignore` entry, the gitlab.json token is refused with a message
  naming `config/gitlab.json` and not holding the token. With neither source, the message names
  `credentials/gitlab-pat.txt`.
- **AC-6.3:** `test_the_token_comes_from_the_token_file` (wrapper) and `test_a_token_is_never_read_from_a_tracked_
  file` (steward, extended with a token-file case). In the wrapper's refusal cases a token holding U+200B is refused,
  naming `credentials/gitlab-pat.txt`, with no piece of the token in the message.
- **AC-7.1:** `test_delivery_settings_reads_through_the_accessor`:
  - with the accessor installed and `config/framework.json` holding `merge: steward` and `trunk: develop`,
    `delivery_settings` returns them;
  - `sys.modules` gains no entry whose `__file__` is the installed accessor;
  - a value `"  steward "` in a legacy file comes back stripped.
- **AC-7.2:** `test_a_settings_error_refuses_the_delivery_verb_cleanly` (`test_wrapper_delivery.py`), parametrized
  over both wrappers. It calls each wrapper's `steward_delegate(verb=..., args=..., token=..., host=...)` with its
  `capture` fake of `subprocess.run`: first with `{"delivery": {"host": "bitbucket"}}` in `config/framework.json`,
  then with a `{not json` `config/delivery.json` and no project file, which crashes today. Each call returns 2
  (GitHub) or 1 (GitLab) and raises nothing, and the fake is never called. The log names the verb and, in the first
  case, `config/framework.json` and `delivery.host`, in the second `config/delivery.json`.
- **AC-7.3:** the reworked `test_load_config_refusals`. Each case names `gitlab.hostname`, `gitlab.project_id` or
  `credentials/gitlab-pat.txt`, plus the origin, and the hidden-token assertion stays. In
  `test_the_machine_file_sets_the_token_type`, `token_type: bearer` in the machine file sends `Authorization:
  Bearer`. `test_a_settings_error_exits_1`: an unknown `gitlab.speed` exits 1, and the log names `gitlab.speed` and
  `config/framework.json`.
- **AC-7.4:** in `test_the_steward_defaults_are_the_schemas`, `ms.STEWARD_DEFAULTS` equals the schema's defaults
  under `delivery.steward.` and equals the test's literal of today's dict. `test_the_configuration_is_validated` runs
  today's four cases wrapped in `{"delivery": ...}` in framework.json, and the same four as `delivery.json` beside an
  absent framework.json. Each raises `ConfigError`, the `batch_sise` case through `ignored` in the legacy form. The
  legacy form also runs `{"steward": "x"}`, which raises through `ignored` too.
- **AC-7.5:** `test_no_reader_opens_an_old_file` (`test/test_framework_settings_readers.py`), the AST scan.
- **AC-7.6:** the phrase rows. `git diff origin/main -- templates/ci/` in tasks T11 shows comment lines only.
- **AC-8.1, AC-8.2, AC-8.3:** `test/test_framework_settings_texts.py`:
  - `test_agents_are_told_to_run_the_accessor`: the D10 sections of both orchestrators' "D3. Conventions",
    `work-issue.md` "Step 7", `issues-work.md` and both `auto-work.md` each hold `python
    scripts/framework_settings.py get delivery.merge`;
  - `test_mode_conditional_texts_name_the_key`: the D10 sections of both `close-session.md`, both `continue-work.md`
    and `spec-phase-implement.md` each hold `delivery.verification` or `delivery.merge`;
  - `test_delivery_md_names_the_keys`: §1 to §6 name the keys of D10, and the file names `schema` (AC-8.2's
    `schema --json` command satisfies it);
  - `test_no_live_text_names_an_old_settings_file`: every tracked file under `clients/`, `prompts/` and
    `templates/`, except `prompts/update.txt`'s "## Settings" section and the `migrate` sentences of steps 5 and 9,
    and a
    `config/gitlab.json` line in a PART 3 fenced block.
- **AC-9.1, AC-9.2 (subprocess):** § End-to-end check.
- **UB-1:**
  - `test_a_project_without_the_steward_is_not_judged` (hooks, no files);
  - `test_an_absent_configuration_is_todays_behaviour` (steward);
  - `test_an_unset_host_is_github`: both wrappers' `steward_delegate` with no file delegates for the GitHub wrapper
    and refuses with `EXIT_DELIVERY_ELSEWHERE` for the GitLab wrapper, as today.
- **UB-2:**
  - `test_every_default_is_todays`: each schema default equals `TODAYS_DEFAULTS`;
  - `test_the_built_in_defaults_equal_the_schema` (hooks);
  - `test_without_a_host_the_old_order_stands`.
- **UB-3:** `test_the_hooks_fail_open_without_a_working_accessor`, parametrized: the accessor absent; a file holding
  a syntax error; one that raises at import; one whose `read_settings` raises; `config/framework.json` holding
  `{not json`. In every other case `config/framework.json` holds `{"delivery": {"merge": "steward"}}`, so a reader
  that bypasses the accessor answers `steward` and fails. In each case `delivery_settings` equals
  `DELIVERY_DEFAULTS` and `git push origin main` passes the gate. The existing `hooks.py selftest` rows of
  `test_dispatcher.py` stay green.
- **UB-4:** `test_a_settings_error_exits_2`: `merge_steward.py --config <framework.json holding delivery.speed>
  status` as a child exits 2 with `merge_steward:` and the key on stderr. Plus `test_the_configuration_is_validated`.
- **UB-5:** the existing rows of `test_wrapper_delivery.py` and `test_github_wrapper_compat.py`, and every module
  that calls `write_config`, green without an edit. The rows of `test_gitlab_wrapper_compat.py` whose setup moves to
  `write_config` keep their assertions, apart from the cases § Testing Strategy names. `test_the_other_verbs_read_
  no_setting` (`test_github_wrapper_compat.py`): `GET_ISSUE_1` through `main` in `fx.enter_project`, beside a
  `config/framework.json` holding `{"delivery": {"host": "bitbucket"}}`, exits 0.

## Security Considerations

- **The token.**
  - It is never a key, never in the committed file and never printed.
  - `migrate` creates the token file through `tempfile.mkstemp`, owner-only where the OS honours a mode (D8). It
    names only paths, and a token that would change as `the GitLab token`.
  - `setup-claude.txt` Part 5.1 denies `Read(./credentials/**)`, so a Claude Code agent never reads the moved
    token. `config/gitlab.json`, which no deny rule covers, holds it only until `migrate`. The Kiro setup has no
    read deny, as today.
  - Messages about `config/gitlab.json` give positions, never text.
  - A tracked `config/gitlab.json` never yields its token, a rule that now covers the wrapper as well as the steward
    (AC-6.2).
- **Project code in the hook process.** The hooks execute `<project_dir>/scripts/framework_settings.py` in-process.
  It is the project's own installed script, from the same release as the hooks. Today the hooks already run the
  project's `scripts/<host>_wrapper.py` (`gate_claim` through `project_wrapper`), so the trust boundary does not move.
  `python -I` keeps the environment from redirecting the load, and any exception fails open (UB-3).
- **`--trunk`.**
  - No shell is used; the object names go on standard input.
  - A remote or trunk name that could split a stdin line, form a `ref:path` of its own or name another revision is
    refused before git runs (D6).
  - `cat-file` reads local objects only. Every git call of the accessor runs with `isolated_git_env()` (D6, D7).
- **Writes.** `set` and `migrate` write only `config/framework.json`, `config/framework.local.json` and
  `credentials/gitlab-pat.txt` under the root, each by atomic replace. Neither runs a git command that writes.
- **The update worktree.** The copy of `config/gitlab.json` lands in a gitignored path and leaves with the worktree.
  The token file `migrate` writes there is gitignored (`credentials/*`) and leaves with it too.
- **CI.** The steward reads the default branch's committed settings, the same trust as `config/delivery.json`
  today. No CI template gains a step or a permission.

## Operability

- **Rollout.** The change reaches a project with the next release, through `prompts/update.txt` (D8). CI and other
  machines on a trunk that still has `config/delivery.json` keep working through the fallback (AC-5.6). A machine
  whose old `config/gitlab.json` stays behind keeps its token and token type (D7).
- **Diagnostics.** `check` names every problem. `get <key>` names where a value came from. `list --json` gives the
  whole picture. The hooks fail open without a record (UB-3). A settings error shows instead in `get` and `check`,
  which agents run per D10; in both wrappers' delivery verbs (AC-7.2); in every GitLab wrapper call (AC-7.3); and,
  for the committed file, in the steward's CI jobs (exit 2).
- **Rollback.** Reverting the update PR restores `config/delivery.json`. On a GitLab project the old release reads
  only `config/gitlab.json`. On each machine where `migrate` ran, the rollback writes it again: `hostname`,
  `project_id` and `in_progress_label` from `get gitlab.*`, `token_type` from `get gitlab.token_type`, and `token`
  from `credentials/gitlab-pat.txt`, never printed. Under `delivery.merge = steward` the revert lands through the
  steward this change ships, which `test_merge_steward.py`'s `World` rows exercise on `config/framework.json`.
- **Cost.** A hook event loads the accessor once per process and reads one or two small files. It starts no process
  except under `--trunk`, which no hook uses.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2 | `SCHEMA` | `test_the_schema_holds_exactly_the_delivery_and_gitlab_keys` |
| AC-1.3 | `SCHEMA` | `test_only_the_token_type_is_machine_scoped` |
| AC-1.4 | CLI `schema` | `test_schema_json_prints_one_object_per_key` |
| AC-2.1 | `read_settings` | `test_a_later_layer_wins_for_every_key` |
| AC-2.2 | `read_settings` | `test_nested_files_and_comments_are_read` |
| AC-2.3 | CLI `get` | `test_get_prints_the_value_and_its_origin` |
| AC-2.4 | CLI `list` | `test_list_json_maps_every_key_to_value_and_origin` |
| AC-2.5, AC-2.6 | module | `test_the_module_loads_by_path_unregistered_and_imports_from_its_directory`, `test_the_accessor_imports_only_the_standard_library` |
| AC-3.1 | `_problems` | `test_a_refused_file_names_the_file_and_every_key` |
| AC-3.2 | CLI `check` | `test_check_lists_every_problem_and_writes_nothing` |
| AC-3.3 | `set_value` | `test_set_writes_the_scoped_file_and_keeps_other_members` |
| AC-3.4 | `set_value` | `test_a_refused_set_leaves_both_files_unchanged` |
| AC-3.5 | `set_value` | `test_set_of_a_project_key_in_legacy_mode_names_migrate` |
| AC-3.6 | `set_value` | `test_set_replaces_the_file_atomically_and_runs_no_git` |
| AC-3.7 | `main` | `test_the_exit_codes_and_no_traceback` |
| AC-4.1 | `read_settings(trunk=True)` | `test_trunk_reads_the_project_layer_from_the_remote_ref` |
| AC-4.2 | D6 | `test_a_missing_trunk_ref_is_an_error_naming_it` |
| AC-4.3 | D6, D7 | `test_a_legacy_trunk_answers_from_its_delivery_json` |
| AC-4.4 | D6 | `test_the_trunk_read_is_one_cat_file_batch_with_names_on_stdin` |
| AC-5.1 | D7 | `test_legacy_mode_answers_from_the_old_files` |
| AC-5.2 | D7 | `test_legacy_values_pass_unchecked_and_unknown_members_are_listed` |
| AC-5.3, AC-5.4 | D7 | `test_a_broken_old_file_fails_only_its_namespace` |
| AC-5.5 | D7 | `test_the_old_token_type_sits_between_project_and_machine` |
| AC-5.6 | every reader | `test_deploy_guard_reads_a_legacy_delivery_json`, `test_a_delivery_verb_runs_the_steward_with_the_token_on_stdin`, `test_the_trunk_is_written_only_by_the_steward` (legacy parameter), `test_a_legacy_gitlab_json_still_serves`, `test_the_configuration_is_validated`, `test_a_legacy_delivery_json_is_read_as_today` |
| AC-5.7 | `migrate` | `test_migrate_wraps_the_old_files` |
| AC-5.8 | `migrate` | `test_migrate_keeps_every_resolved_value_and_the_token` |
| AC-5.9 | `migrate` | `test_migrate_refuses_an_unknown_key_and_changes_nothing` |
| AC-5.10 | `migrate` | `test_migrate_writes_the_token_owner_only_and_never_prints_it` |
| AC-5.11 | `migrate` | `test_migrate_without_old_files_is_a_no_op` |
| AC-5.12 | `prompts/update.txt` | `test_update_runs_migrate_in_the_worktree_and_the_main_checkout` |
| AC-5.13 | setup prompts, template | `test_the_setup_prompts_install_the_accessor_and_the_template`, `test_the_gitignore_blocks_ignore_the_machine_file`, `test_the_template_validates_once_filled`, `test_template_config_sends_private_token` |
| AC-5.14 | `templates/config/` | `test_the_old_templates_are_gone`, `test_every_framework_path_named_in_a_live_file_exists` |
| AC-6.1 | `gitlab_token` | `test_the_token_file_wins_when_it_holds_a_token` |
| AC-6.2 | `gitlab_token` | `test_a_tracked_gitlab_json_never_yields_its_token`, `test_no_token_names_the_token_file` |
| AC-6.3 | `gitlab_wrapper`, `read_token` | `test_the_token_comes_from_the_token_file`, `test_load_config_refusals`, `test_a_token_is_never_read_from_a_tracked_file` |
| AC-7.1 | `hooklib.delivery_settings` | `test_delivery_settings_reads_through_the_accessor` |
| AC-7.2 | both `steward_delegate` | `test_a_settings_error_refuses_the_delivery_verb_cleanly`, `test_a_delivery_verb_delegates_to_the_steward` |
| AC-7.3 | `gitlab_wrapper._load_config` | `test_load_config_refusals`, `test_the_machine_file_sets_the_token_type`, `test_a_settings_error_exits_1`, `test_delivery_verb_through_main` |
| AC-7.4 | `merge_steward.load_settings` | `test_the_steward_defaults_are_the_schemas`, `test_the_configuration_is_validated` |
| AC-7.5 | readers | `test_no_reader_opens_an_old_file` |
| AC-7.6 | CI templates | `test_no_live_text_names_an_old_settings_file`, tasks T11 diff |
| AC-8.1 | client texts | `test_agents_are_told_to_run_the_accessor`, `test_mode_conditional_texts_name_the_key` |
| AC-8.2 | `delivery.md` | `test_delivery_md_names_the_keys` |
| AC-8.3 | `clients/`, `prompts/`, `templates/` | `test_no_live_text_names_an_old_settings_file` |
| AC-9.1 | CLI | `test_the_cli_drives_a_repository_with_a_bare_remote` |
| AC-9.2 | `merge_steward.py deploy-guard` | `test_deploy_guard_reads_trunk_and_remote_from_framework_json` |
| UB-1 | hooks, steward, wrappers | `test_a_project_without_the_steward_is_not_judged`, `test_an_absent_configuration_is_todays_behaviour`, `test_an_unset_host_is_github` |
| UB-2 | `SCHEMA`, `hooklib` | `test_every_default_is_todays`, `test_the_built_in_defaults_equal_the_schema`, `test_without_a_host_the_old_order_stands`, `test_the_queue_hosts_wrapper_answers` |
| UB-3 | `hooklib` | `test_the_hooks_fail_open_without_a_working_accessor`, `test_a_broken_delivery_config_fails_open` |
| UB-4 | `merge_steward.main` | `test_a_settings_error_exits_2`, `test_the_configuration_is_validated` |
| UB-5 | both wrappers | `test_a_host_that_is_not_the_queues_refuses`, `test_a_delivery_verb_runs_the_steward_with_the_token_on_stdin`, `test_script_usage_error_exits_2`, `test_the_other_verbs_read_no_setting`, every `write_config` module |

## Residuals

- Removing the fallback (B7) and moving `test/forge_gitlab/ephemeral.py`'s clone to the new files; other machines keep
  `config/gitlab.json` until `migrate` runs in their main checkout (#92).
- Merging `gitlab.in_progress_label` with `delivery.steward.in_progress_label` (B4), and `delivery.steward.gitlab_url`
  and `gitlab_project` with `gitlab.hostname` and `project_id`.
- `check` passes values the steward's value-shape checks refuse, and a repeated member (`json.loads` keeps the last).
- The hooks: a settings error in either new file opens the merge-steward gate with no record (a `decision_log` line
  would be a mechanism), and a legacy `config/delivery.json` with one non-UTF-8 byte now yields the defaults.
- `migrate` does not check that git ignores `credentials/gitlab-pat.txt`; a setup prompt run on a project that holds
  the old files does not migrate them. `set` opens no PR (#95); no setup prompt asks the batched question (report §3).
- The next promotion's manifest installs `test_framework_settings*.py` or lists them under `not_installed`.
