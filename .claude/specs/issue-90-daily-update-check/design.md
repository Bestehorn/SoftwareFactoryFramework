# Design — issue #90: daily framework update check per machine

Tier: M. Requirements: `requirements.md`. Decisions: `decisions/decision-log.md` (DL-001 onward).

## User Prompts

Copied from `prompts.md`; no question was put to the operator (`qa_log.md`).

> ## User
>
> /auto-work — work the whole open backlog autonomously, end to end, under five non-negotiables: never ask which
> issue to do next; never stop until done; claim every issue immediately; always work on the latest code; one
> worktree per issue and leave git clean.
>
> ## The issue's own prompt (from its body)
>
> > Use the issue intake agent to file the issues for the update mechanism
>
> ## Assistant
>
> Selected #90 after #92 closed: it opens the remaining update batch (#93 and #95 depend on it). Claimed
> 2026-12-23T23:05:44Z; tier M as filed. No question was put to the user: the issue's three open questions are
> settled from the design report and the code and recorded in the decision log.

## Overview

The settings accessor gains the namespace `update` and its four keys (D1). A new payload script,
`framework_update_check.py`, keeps a stamp, a result record and a lock file in the clone's shared git directory (D3),
throttles by the stamp and a per-host offset (D4), and otherwise lists the framework's release tags with one
credential-free `git ls-remote` (D5). It decides one of four states and exits with a status a caller or a later
keeper tick can act on (D6). `gate_reinject` reads the record and prints one line, starting no process (D7). Three
callers run the check, and the setup and update prompts record the URL with its `record-source` form (D2, D8). The
call contract is in the script's docstring and `docs/framework-update-check.md` (D9). Claude and Kiro alike (D10).

## Design

### D1 — The settings keys (AC-1.1, AC-1.2, UB-3)

In `src/payload/scripts/framework_settings.py`, on the pattern of `KEY_DELIVERY_MERGE`:

```python
NAMESPACE_UPDATE = "update"
NAMESPACES: Tuple[str, ...] = (NAMESPACE_DELIVERY, NAMESPACE_GITLAB, NAMESPACE_UPDATE)
PREFIX_UPDATE = "update."
KEY_UPDATE_MODE = "update.mode"
KEY_UPDATE_CHECK_INTERVAL_HOURS = "update.check_interval_hours"
KEY_UPDATE_MINIMUM_RELEASE_AGE_DAYS = "update.minimum_release_age_days"
KEY_UPDATE_SOURCE_URL = "update.source_url"
UPDATE_MODE_AUTO = "auto"
UPDATE_MODE_ASK = "ask"
UPDATE_MODE_OFF = "off"
UPDATE_MODES: Tuple[str, ...] = (UPDATE_MODE_AUTO, UPDATE_MODE_ASK, UPDATE_MODE_OFF)
```

Four `Key` entries follow `gitlab.token_type` at the end of `SCHEMA`, every one `scope=SCOPE_PROJECT`
(coordination report §3: "An update key is never machine-scoped"):

| Key | Kind | Default | Allowed | Meaning (the `meaning` text, in brief) |
|---|---|---|---|---|
| `update.mode` | string | `ask` | `UPDATE_MODES` | `auto` checks, files and applies; `ask` checks and files for approval; `off` does not check |
| `update.check_interval_hours` | integer | 24 | none | the hours between two listings of the framework's tags on one clone, before the per-host offset |
| `update.minimum_release_age_days` | integer | 2 | none | the days after the date in a release's tag before the check reports it available |
| `update.source_url` | string | `""` | none | the framework's git URL; empty: the check is not configured |

What follows from the existing code, unchanged:

- `_wanted` accepts `update`, and `read_settings`'s default `namespaces` reads all three namespaces.
- `_object_paths` derives `update` as an object member, so `{"update": {"mode": "auto"}}` validates.
- `_value_problems` refuses an `update.*` key in the machine file ("is project-scoped") (AC-1.2).
- Without `config/framework.json`, a read of `update` opens no old file (`_project_reading`), so every key reads its
  default. `set_value` refuses `update.source_url` while an old file is present (`_refuse_beside_old_files`), so
  `prompts/update.txt` records it at step 7, after its `migrate` (D8).
- `migrate`'s before/after comparison covers the new keys, which resolve to their defaults on both sides.

A project updated with `prompts/update.txt` meets the question of Rule 7 too (update step 1) unless
`config/framework.json` sets `update.mode`; unanswered, the default `ask` stands and the check runs once its URL is
recorded.

**Tests restated** (`src/payload/test/test_framework_settings.py`): `TODAYS_DEFAULTS` gains the four keys at its end,
in schema order; `EXPECTED_ALLOWED` gains `update.mode`; and
`test_the_schema_holds_exactly_the_delivery_and_gitlab_keys` becomes
`test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`, its expected set adding `UPDATE_KEYS`. The
tests parametrized over `TODAYS_DEFAULTS` then cover the new keys, including the machine-file refusal of
`test_a_later_layer_wins_for_every_key`. `test_the_built_in_defaults_equal_the_schema`
(`src/hooks/tests/test_delivery_gates.py`) reads only the `delivery.` keys and stays as it is (UB-3).

### D2 — The script (AC-1.3 to AC-1.5, AC-7.2)

`src/payload/scripts/framework_update_check.py`: standard library only, Python 3.9, logging (never `print`),
keyword-only parameters, every literal a module constant. It imports its siblings flat, as `github_wrapper.py`
does: when its own directory is not on `sys.path`, it inserts `str(Path(__file__).resolve().parent)`, then
`import framework_settings` and `import suite_semaphore`. Both are always installed (setup Part 2.2 and Part 5.3;
Kiro PART 2.2 and Part 6.2). Like `framework_settings.py` it defines no dataclass and no `NamedTuple`, because tests
load it by path without registering it in `sys.modules`; its records are plain dictionaries keyed by constants.

It cannot import `hooklib`, which installs under `.claude/hooks/`, so it carries its own release-tag parser: the
same `RELEASE_TAG_RE` pattern, used with `fullmatch`, and a `release_tag_key` that also requires a calendar date.
A test holds the two parsers to the same order (Correctness Properties, AC-3.3).

```python
PROGRAM = "framework_update_check.py"
EXIT_CURRENT = 0
EXIT_ERROR = 1
EXIT_USAGE = 2               # argparse's own exit
EXIT_AVAILABLE = 10
EXIT_HELD = 11               # held or in-progress: nothing for the caller to start
EXIT_BUSY = 12
EXIT_OFF = 13
EXIT_NOT_CONFIGURED = 14
EXIT_RECORDED = 0            # record-source
CMD_RECORD_SOURCE = "record-source"
OPTION_FRAMEWORK = "--framework"
SOURCE_RECORDED_LINE = "update.source_url recorded"
STAMP_FILENAME = "framework-update-stamp"
RESULT_FILENAME = "framework-update.json"
LOCK_FILENAME = "framework-update.lock"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"        # UTC, the format of suite_semaphore.UTC_STAMP_FORMAT
SECONDS_PER_HOUR = 60 * 60
OFFSET_SPAN_SECONDS = SECONDS_PER_HOUR     # the offset lies in [0, OFFSET_SPAN_SECONDS)
OFFSET_DIGEST_BYTES = 8
OFFSET_BYTE_ORDER = "big"
TEXT_ENCODING = "utf-8"
LOCK_FILE_MODE = 0o600
MARKER_FILENAME = "FRAMEWORK_COMMIT"
MARKER_PATHS = (Path(".claude") / MARKER_FILENAME, Path(".kiro") / MARKER_FILENAME)
MARKER_TAG_FIELD = 2
RELEASE_TAG_RE = re.compile(r"v([0-9]{4})\.([0-9]{2})\.([0-9]{2})(?:\.([0-9]+))?", re.ASCII)

class UpdateCheckError(Exception):
    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None

def release_tag_key(*, tag: str) -> Optional[Tuple[int, int, int, int]]
def tag_date(*, tag: str) -> date
def installed_tag(*, root: Path) -> str
def newest_tag(*, listing: bytes) -> str
def machine_offset_seconds(*, host_name: str) -> int
def common_git_dir(*, root: Path) -> Path
def stamp_is_fresh(*, stamp: str, now: datetime, threshold_seconds: int) -> bool
def read_record(*, path: Path) -> Optional[Dict[str, object]]
def decide(*, newest: str, installed: str, record: Optional[Dict[str, object]], minimum_age_days: int,
           today: date) -> Optional[Dict[str, object]]    # None: keep the record (AC-4.3)
def exit_status(*, record: Dict[str, object]) -> int
def run_check(*, root: Path, now: datetime, host_name: str) -> int
def strip_user_information(*, url: str) -> str
def record_source(*, root: Path, framework: Path) -> int
def main(argv: Optional[Sequence[str]] = None) -> int
```

- `release_tag_key` returns `(year, month, day, N)`, N = 0 when absent, or `None` when the name does not fully
  match or `datetime.date(year, month, day)` raises `ValueError`. `tag_date` is that date.
- `installed_tag` reads the first line of each `MARKER_PATHS` file under `root` that exists, takes its
  `MARKER_TAG_FIELD` field when `release_tag_key` accepts it, and returns the greater, or `""`.
- `main` builds an `argparse` parser that takes either no argument (the check) or `record-source --framework <path>`;
  any other argument exits `EXIT_USAGE`. The check returns
  `run_check(root=Path.cwd(), now=datetime.now(tz=timezone.utc), host_name=socket.gethostname())`, `record-source`
  `record_source(root=Path.cwd(), framework=Path(<path>))`. A `framework_settings.SettingsError` or an
  `UpdateCheckError` is logged one detail per line on standard error, and the exit is `EXIT_ERROR`, with no traceback.
  `if __name__ == "__main__"` configures logging as `framework_settings.py` does.
- `strip_user_information` returns `url` without its user information when its scheme, matched without regard to
  case, is `http`, `https`, `ftp` or `ftps`: the text after `://` up to and including the last `@` before the next
  `/`, `?` or `#`, or the end of the text (RFC 3986 §3.2; git `credential.c` `credential_from_url_1`). It returns any
  other text as it is.
- `record_source` runs `git -C <framework> remote get-url origin` as D3 runs `rev-parse`, its output captured and
  never printed or logged; stores `strip_user_information` of the output's first line with
  `framework_settings.set_value(root=root, key=framework_settings.KEY_UPDATE_SOURCE_URL, text=...)`; writes
  `SOURCE_RECORDED_LINE` as D6 writes its line; and returns `EXIT_RECORDED`. A failed `get-url` raises
  `UpdateCheckError`, before anything is written, naming that step and git's exit status where git exited, never
  git's output; no message holds the URL.

`run_check` runs these steps, and the first that ends the call decides its exit:

1. `framework_settings.read_settings(root=root, namespaces=(framework_settings.NAMESPACE_UPDATE,))`.
2. Mode `off`: print the off line, exit `EXIT_OFF` (AC-1.3). Nothing below runs.
3. Empty `update.source_url`: print the not-configured line, exit `EXIT_NOT_CONFIGURED` (AC-1.4).
4. Refuse a negative `update.check_interval_hours` or `update.minimum_release_age_days`, and a URL that D5 refuses,
   naming the key, never the value (AC-1.5).
5. `common_git_dir(root=root)` (D3).
6. The throttle (D4): fresh, so print the line of the state D4 decides and exit by it.
7. The lock (D3): held elsewhere, so print the busy line and exit `EXIT_BUSY`.
8. Under the lock, step 6 again (AC-2.5).
9. The listing (D5), then the decision and the writes (D6), then the lock is released and the decided line printed.

Steps 1 to 8 make no network call; only step 9 does.

### D3 — The files in the shared git directory (AC-2.4, AC-3.5, AC-4.1)

**Where.** `common_git_dir` runs `git rev-parse --git-common-dir` with `cwd=root`, standard input the null device, the
environment `framework_settings.isolated_git_env()`, no shell, and `framework_settings.GIT_TIMEOUT_SECONDS`. A
relative answer is relative to the directory git ran in (`ci_outage_mode.git_common_dir` docstring), so it is joined
to `root` and resolved. A failure raises `UpdateCheckError`; `ci_outage_mode.git_common_dir` is not reused because
it calls `sys.exit`. The three files sit beside `ci-outage-mode`, inside the git directory, so they are never
committed and every worktree of the clone shares them.

**The stamp**, `STAMP_FILENAME`: one line, the UTC time of the last successful listing in `STAMP_FORMAT`.

**The result file**, `RESULT_FILENAME`: one JSON object, written with `json.dumps(..., indent=2)` and an LF. Every
member name and value below is a module constant.

| `state` | Members | Written by |
|---|---|---|
| `current` | `tag` (the newest tag), `installed` | the check |
| `available` | `tag`, `installed` | the check |
| `held` | `tag`, `installed`, `reason`: `cooldown` and `until` (`YYYY-MM-DD`) | the check |
| `held` | `tag`, `reason`: `skipped` (the update issue was closed as "won't do") or `hold` (a hold label) | the update steps (#93) |
| `in-progress` | `tag`, `issue` (a positive integer), `waiting_for_approval` (a boolean) | the update steps (#93, #95) |

`installed` is `""` when no marker holds a release tag. A record is **valid** when it is a JSON object whose `state`
is one of the four, whose `tag` is a release tag, and whose other members are those of its D3 row: `issue` a positive
integer that is no boolean, `waiting_for_approval` a boolean, `reason` one of its row's and `until` a `YYYY-MM-DD`
date. `read_record` returns `None` for a missing file, for a `ValueError` (a decode error included) or
`RecursionError` while it decodes and parses the file, and for an invalid record.

**The lock file**, `LOCK_FILENAME`, holds nothing. The check opens it with
`os.open(path=..., flags=os.O_RDWR | os.O_CREAT, mode=LOCK_FILE_MODE)` and calls `suite_semaphore.try_lock(fd=fd)`,
a single non-blocking attempt (`msvcrt.LK_NBLCK` on Windows, `fcntl.LOCK_EX | fcntl.LOCK_NB` elsewhere); `False` is
`EXIT_BUSY`. A `finally` calls `suite_semaphore.unlock(fd=fd)` and closes the descriptor. It locks this dedicated
file only, never the result file the hook reads (`try_lock` docstring: "On Windows the lock is mandatory for other
handles").

**Writes.** Each file is written with `framework_settings.write_atomically(path=..., data=..., name=...)`, the
accessor's `_write_atomically` made public (its callers in the accessor renamed with it), `name` being the file's name
in the shared git directory: a `tempfile.mkstemp` file beside the target, `os.fsync`, and `os.replace` retried after
`PermissionError` (CPython issue 90161: Windows refuses the replace while another process holds the target open, as
the hook may). Its `SettingsError` ends the call with `EXIT_ERROR`, as D2's `main` maps it. The result file is
written before the stamp, so a failure between them leaves a stale stamp and the next call lists again.

### D4 — The throttle (AC-2.1 to AC-2.3, AC-2.5)

- **Offset** (DL-005). `machine_offset_seconds` is `int.from_bytes(bytes=hashlib.sha256(host_name.encode(
  encoding=TEXT_ENCODING)).digest()[:OFFSET_DIGEST_BYTES], byteorder=OFFSET_BYTE_ORDER) % OFFSET_SPAN_SECONDS`.
  Python's `hash()` is not used: "the `__hash__()` values of str and bytes objects are 'salted' with an unpredictable
  random value ... not predictable between repeated invocations of Python" (docs.python.org, Data model,
  `object.__hash__`).
- **Threshold.** `update.check_interval_hours * SECONDS_PER_HOUR + machine_offset_seconds(host_name=host_name)`. An
  interval of 0 leaves the offset alone.
- **Fresh.** `stamp_is_fresh` parses the stamp's first line with `STAMP_FORMAT` as UTC; it is fresh when
  `0 <= (now - stamp).total_seconds() < threshold_seconds`. A stamp that does not parse, or lies after `now`, is
  stale (AC-2.3). The throttle also needs `read_record` to return a record; without one the call goes on to the lock.
- **Fresh at step 6 or 8** computes `decide(newest=<the record's tag>, installed=installed_tag(root=root),
  record=<the record>, minimum_age_days=<the key>, today=<now's UTC date>)`, the record itself where that gives
  `None`, prints that state's line marked `recorded` with the stamp's time and exits by `exit_status`, writing nothing
  (AC-2.2).

### D5 — The listing (AC-3.1 to AC-3.4)

The argv, with a fixed list, no shell, `cwd=root`, `stdin=subprocess.DEVNULL`, standard output and standard error
each to a `tempfile.TemporaryFile(dir=<shared git directory>)` read from its start (`seek(0)`) after the call
returns, since git's inherited handle shares the file position (Win32 `DuplicateHandle`, Remarks), never to pipes,
`check=False`, `timeout=framework_settings.GIT_TIMEOUT_SECONDS`:

    git -c credential.helper= -c core.askPass= ls-remote --tags --refs <update.source_url> refs/tags/v*

- **No pipes.** At the timeout `subprocess.run` kills git and, on Windows, then waits with no timeout for every holder
  of the pipes to close them (CPython `Lib/subprocess.py` `run`, `except TimeoutExpired`; bpo-43346), and the remote
  helper git starts inherits git's standard error (git `transport-helper.c` `get_helper`) and outlives the kill. With
  files, that wait ends when git ends.
- `-c credential.helper=`: "If credential.helper is configured to the empty string, this resets the helper list to
  empty" (git-scm.com `gitcredentials`), and `-c` values "override values from configuration files" (git-scm.com
  `git`, OPTIONS). No stored credential is offered.
- **No askpass.** With no helper, git asks `GIT_ASKPASS`, else `core.askPass`, else `SSH_ASKPASS`, and only then the
  terminal (git-scm.com `gitcredentials`, REQUESTING CREDENTIALS). `git_prompt` (git `prompt.c`) takes the first of
  them it finds and runs it only when it is non-empty (`if (askpass && *askpass)`): with both variables absent and
  `-c core.askPass=` empty, none runs. Then `GIT_TERMINAL_PROMPT` `"0"` decides: "If this Boolean environment variable
  is set to false, git will not prompt on the terminal (e.g., when asking for HTTP authentication)" (git-scm.com
  `git`, ENVIRONMENT VARIABLES). The child's environment is `framework_settings.isolated_git_env()` without
  `GIT_ASKPASS` and `SSH_ASKPASS` and with `GIT_TERMINAL_PROMPT` set, a dictionary passed to this one child; no shell
  variable is set (`no-environment-vars.md`). A remote that wants a credential fails the call within its bound.
- `--refs`: "Do not show HEAD or peeled tags in the output", so no `^{}` line appears. The pattern is "matched
  against the 'tail' of a ref", and the output is `<oid> TAB <ref> LF` (git-scm.com `git-ls-remote`).
- **The URL.** It is refused before any git call when it starts with `-`, where git would read it as an option, or
  holds `::`: "A URL of the form <transport>::<address> explicitly instructs Git to invoke git remote-<transport>"
  (git-scm.com `gitremote-helpers`), and `ext::<command>` runs a command (git-scm.com `git-remote-ext`). An `https://`
  URL, an `ssh://` or `user@host:path` URL, a `file://` URL and a local path, a Windows drive path included, hold
  no `::`. A URL that `strip_user_information` changes, one of D2's four schemes holding user information, is
  refused too, the scheme matched without regard to case (git hands `HTTPS://` to its https helper): git would send
  it as the credential (git-scm.com `git-config`, `transfer.credentialsInUrl`). A refusal names `update.source_url`,
  never its value.
- **Parse.** `newest_tag` decodes the output as UTF-8 with `errors="replace"`, splits each line at its first TAB,
  keeps the refs that start with `refs/tags/`, and of their names those `release_tag_key` accepts; the greatest by
  key is the newest. No release tag raises `UpdateCheckError` ("lists no release tag").
- **Failure.** `OSError`, `subprocess.TimeoutExpired` and a non-zero exit raise `UpdateCheckError` with git's
  standard error, read from its file, its whitespace folded to single spaces by the check itself, as
  `framework_settings._stderr_text` folds it; the check calls no private name of the accessor. Nothing has been
  written then (AC-3.4).

This is the one network call of the check; it fetches no object, writes no ref and leaves the working tree as it is
(AC-3.2).

### D6 — The decision, the output and the exit status (AC-4.2 to AC-4.5)

`decide` takes the newest tag, the installed tag, the record `read_record` returns, the minimum age and today's UTC
date, and decides in this order:

1. `release_tag_key(tag=newest) <= release_tag_key(tag=installed)`, an absent installed tag being older than any
   tag: `{FIELD_STATE: STATE_CURRENT, FIELD_TAG: newest, FIELD_INSTALLED: installed}` (AC-4.2).
2. The record names `newest` and its `state` is `in-progress`, or `held` with `reason` `skipped` or `hold`: `None`,
   and the result file is left as it is (AC-4.3, DL-003). A record of the update steps for an older tag is replaced.
3. `today < tag_date(tag=newest) + timedelta(days=minimum_age_days)`: `held` with `reason` `cooldown` and `until`
   that date (AC-4.4, DL-004). An `OverflowError` of that sum raises `UpdateCheckError` naming the tag and
   `update.minimum_release_age_days`.
4. Otherwise `available`.

Steps 3 and 4 build their records from the `FIELD_*` and `STATE_*` constants as step 1 does. After a successful
listing the check writes the decided record (none in case 2) and then the stamp (D3). `exit_status` maps each state as
AC-4.5 does, after a listing and from the throttle alike.

The check prints exactly one line on standard output, written with `sys.stdout.write` as `framework_settings._emit`
writes, never with `print` and never through the logger; each form is a module constant:

| Outcome | Line |
|---|---|
| `current` | `current <tag> (<source>)` |
| `available` | `available <tag>; installed <installed, or "no release tag"> (<source>)` |
| `held` | `held <tag>: <reason>`, plus ` until <until>` for `cooldown`, then ` (<source>)` |
| `in-progress` | `in-progress <tag>: issue #<issue> (<source>)` |
| `EXIT_BUSY` | `busy: another check of this clone is running` |
| `EXIT_OFF` | `off: update.mode is off; nothing checked` |
| `EXIT_NOT_CONFIGURED` | `not configured: update.source_url is empty` |

`<source>` is `listed` after a listing and `recorded <stamp time>` from the throttle. An error prints nothing on
standard output; its details go to standard error.

### D7 — The session-start line (AC-5.1 to AC-5.4, UB-1)

`src/hooks/hooklib.py` gains the result file's names beside the marker constants; a payload test holds them equal to
the check's (Correctness Properties, AC-4.1):

```python
UPDATE_RESULT_FILENAME = "framework-update.json"   # framework_update_check.RESULT_FILENAME
UPDATE_FIELD_STATE = "state"
UPDATE_FIELD_TAG = "tag"
UPDATE_FIELD_ISSUE = "issue"
UPDATE_FIELD_WAITING = "waiting_for_approval"
UPDATE_STATE_AVAILABLE = "available"
UPDATE_STATE_IN_PROGRESS = "in-progress"
```

`src/hooks/gate_reinject.py` gains:

```python
UPDATE_AVAILABLE_LINE = "FRAMEWORK UPDATE: release {tag} is available; this checkout runs {local}."
UPDATE_WAITING_LINE = "FRAMEWORK UPDATE: the update to {tag} waits for approval on issue #{issue}."
UPDATE_IN_PROGRESS_LINE = "FRAMEWORK UPDATE: the update to {tag} is in progress, issue #{issue}."
UPDATE_INFORMATION = " Information only: nothing to do in this session."

def update_report(ctx: lib.Context) -> str
```

`update_report` returns the line plus `UPDATE_INFORMATION` and an LF, or `""`, in these steps:

1. `lib._git_common_dir_noexec(project_dir=ctx.project_dir)`, with the `noqa: SLF001` note the gate already carries
   for `lib._git`. It reads `.git`, its `gitdir:` line and `commondir` as files and starts no process. `None` gives
   `""`.
2. `lib.read_text(path=<common>/UPDATE_RESULT_FILENAME)`, which reads a byte that is not UTF-8 as U+FFFD, then
   `json.loads`. A missing file reads as `""`, which does not parse; a `ValueError` or `RecursionError` gives `""`, and
   so does a value that is not an object.
3. `tag` must be a string that `lib.release_tag_key` accepts and whose date is a calendar date. `local` is
   `lib.marker_tag(line=lib.local_marker(project_dir=ctx.project_dir, host=ctx.host))`. When `local` has a key and
   the tag's key is not greater, the record is not news for this checkout: `""`.
4. `available`: `UPDATE_AVAILABLE_LINE`, with `local`, or `NO_RELEASE_TAG` when it is `""` (AC-5.1).
5. `in-progress`: `issue` must be an `int`, not a `bool`, greater than 0, and `waiting_for_approval` must be a
   `bool`; then `UPDATE_WAITING_LINE` when it is true, else `UPDATE_IN_PROGRESS_LINE` (AC-5.2). Any other state, or a
   member of the wrong type, gives `""`.

In `run`, after `framework = framework_report(ctx=ctx)` and its append, the gate appends `update_report(ctx=ctx)`
when it is not empty, before `## Your recorded place in the work` (AC-5.3). The gate's decision-log line is
unchanged.

The function starts no process, calls neither `lib._settings_module` nor `lib.delivery_settings`, reads two files
and catches its own failures, so the gate still always exits 0 (AC-5.4). The hook never runs the check.

**No `CONTRACT_VERSION` bump.** `src/hooks/MIGRATION.md` §3: "A release that changes the contract (state fields,
gate vocabulary) bumps `CONTRACT_VERSION`". This change adds an information line and changes no state field, no
gate verdict and no acknowledgement key. The release that carries it reaches each machine by its release tag
(#92, `hooklib.framework_stale`), not by a contract change, and so does not wait for a HOLD.

### D8 — The texts (AC-6.1, AC-7.1 to AC-7.5)

The caller text, in the same words in all six places (**C1**): run `python scripts/framework_update_check.py` once
from the project root; it lists the framework's release tags at most about once a day for this clone, records the
answer for every session's start, and asks nothing of the agent; the step continues whatever it exits. It runs once
and is never re-issued: its 11 is a held release, not a wait's timeout.

| File | Section | Substance |
|---|---|---|
| `clients/claude/agents/issue-work-orchestrator.md` | "Two standing disciplines" B, the Remote Sync block | a new step `1c.` after `1b.`: C1 |
| `clients/kiro/agents/issue-work-orchestrator.md` | the same | the same |
| `clients/claude/commands/continue-work.md` | "Then re-establish your place from disk", step 2 | after `git fetch origin --prune --no-auto-gc`, C1 |
| `clients/kiro/prompts/continue-work.md` | "Re-establish your place from disk", step 2 | after the wrapper reads, C1 |
| `clients/claude/commands/close-session.md` | Step 3 | one bullet: C1, and its exit status is no row of the table |
| `clients/kiro/prompts/close-session.md` | Step 3 | the same |
| `prompts/setup-claude.txt` | Rule 7 | the question below, asked once at the start while the setup goes on; not asked when `config/framework.json` already sets `update.mode`; unanswered by Part 5.3, the default `ask` stands and the report says so |
| `prompts/setup-kiro.txt` | Rule 6 | the same |
| `prompts/setup-claude.txt` | Part 5.3 | copy `src/payload/scripts/framework_update_check.py` to `scripts/framework_update_check.py` (it imports `framework_settings.py` and `suite_semaphore.py` from its directory); `python scripts/framework_settings.py set update.mode <answer>` when the question was asked and answered; `python scripts/framework_update_check.py record-source --framework <framework>`, which records `update.source_url` from `git -C <framework> remote get-url origin`, its user information removed (D2), and prints no URL; `remote get-url origin` is never run on its own |
| `prompts/setup-kiro.txt` | Part 6.2 | the same, as a bullet of its list |
| `prompts/setup-claude.txt` | Part 11, "Verification checklist" | one item: `get update.mode` prints the answer (or the default `ask`, as the report says) and `get update.source_url` prints a URL holding no user information; `python scripts/framework_update_check.py` exits 0, 10, 11 or 12, or 13 when the answer was `off` |
| `prompts/setup-kiro.txt` | PART 13, "Verification checklist" | the same |
| `prompts/setup-claude.txt` | "### Shipped Python (shared with the Kiro prompt, …)" | `scripts/framework_update_check.py` (the daily update check, Part 5.3) |
| `prompts/setup-kiro.txt` | "### Shipped Python referenced by this prompt" | `scripts/framework_update_check.py` (the daily update check, PART 6.2) |
| `prompts/update.txt` | step 7 | after the marker: Part 5.3's `python scripts/framework_update_check.py record-source --framework <framework>`, which records `update.source_url`, its user information removed; `remote get-url origin` is never run on its own; the step keeps its opening words "7. Write the marker" |
| `docs/forLLMConsumption.md` | "Layout" | one bullet: `src/payload/scripts/framework_update_check.py`, the daily check, its files in the shared git directory, the session-start line, and the pointer to `docs/framework-update-check.md` |
| `docs/framework-update-check.md` | new | D9 |

The question, in the five-line shape of `continuous-work.md`:

    How should this project take framework updates?
    - ask (Recommended): a daily check; each new release waits for your approval on its update issue.
    - auto: a daily check; the next free worker installs each new release through a reviewed PR.
    - off: no check; you run prompts/update.txt by hand when you want an update.

No caller section gains a network call: Remote Sync step 1 fetches, `/continue-work` step 2 fetches (Claude) or
reads the forge through the wrapper (Kiro), and `/close-session` Step 3 reads the run through the wrapper (UB-1).

### D9 — The call contract (AC-6.2)

The script's module docstring states the contract, and is the copy every project installs;
`docs/framework-update-check.md` states the same for this repository, with the fleet keeper's tick as its reader:

- **Command.** `python scripts/framework_update_check.py` (`python3` on a host without `python`), with the project
  root as the working directory and no argument.
- **Exit status.**

  | Exit | Meaning | Network |
  |---|---|---|
  | 0 | current | at most one listing |
  | 10 | available `<tag>`: the update steps (#93) may run | at most one listing |
  | 11 | held, or an update in progress: nothing to start | at most one listing |
  | 12 | another check of this clone is running: nothing decided | none |
  | 13 | `update.mode` is `off`: nothing checked, nothing written | none |
  | 14 | `update.source_url` is empty: not configured | none |
  | 1 | error: settings refused, git failed or timed out, a file not written; no stamp written | at most one listing |
  | 2 | usage; also Python's own exit when `scripts/framework_update_check.py` is not installed | none |

  0, 10 and 11 come from a listing or, while the stamp is fresh, from the record judged against this working tree's
  installed tag (D4).
- **Output.** One line on standard output (D6); errors on standard error.
- **Files.** The stamp, the result file and the lock file in `git rev-parse --git-common-dir` (D3), and the result
  file's format (D3 table).
- **Writers.** The check writes `current`, `available` and `held` `cooldown`; the update steps write `in-progress`
  and `held` `skipped` or `hold`. Every writer replaces the file atomically while it holds the lock file. The check
  keeps a record of the update steps while the newest tag is the tag it names and is newer than the calling working
  tree's installed tag. From a working tree whose installed tag is not older than the record's tag, a throttled call,
  and a listing whose newest tag is the record's own, answer `current`, and such a listing replaces the record with
  `current` (D6 step 1); #93 owns keeping its record until the update lands.
- **Cadence.** A caller may run it as often as it likes: a fresh stamp answers from the record. The keeper's tick
  calls it on every tick and runs the update steps on exit 10.

### D10 — Kiro parity (AC-5.1 to AC-5.4, AC-6.1, AC-7.1, AC-7.2)

- The check reads both markers, `.claude/FRAMEWORK_COMMIT` and `.kiro/FRAMEWORK_COMMIT` (D2), and its files belong to
  the clone, not to a host.
- `kiro_hooks.EVENTS` maps `agentSpawn` to `session-start` under `host=hooks.lib.KIRO`, so `gate_reinject` runs there
  (#92 design D9) and `update_report` compares `.kiro/FRAMEWORK_COMMIT` through `ctx.host`. The new code holds no
  `.claude` literal outside `MARKER_PATHS`.
- Each Kiro text of D8 carries the words of its Claude twin.

## Testing Strategy

The `pyproject.toml` `testpaths` collect every new module, and CI's `verify` job runs them in its `tests` leg. Each
module holds its expected strings in module constants and is mypy-clean. Git is asserted on PATH, never skipped.

- **`src/payload/test/test_framework_update_check.py`** (new): the script loaded by path with
  `importlib.util.spec_from_file_location`, as `test_framework_settings.py` loads the accessor. Its git fixtures run
  `git init -b main` with the identity options of `test_framework_settings_e2e.py`. A recorder of `subprocess.run`
  in the script sees every process; `now`, `host_name` and `today` are passed in. `main` is also run as a child
  process for its exit statuses. `src/hooks` is put on `sys.path` to import `hooklib` for the agreement tests; this
  module is not shipped.
- **`src/payload/test/test_framework_update_check_e2e.py`** (new), § End-to-end check.
- **`src/hooks/tests/test_framework_update_line.py`** (new): `gate_reinject.update_report` and `gate_reinject.run`
  in-process on a `git init` checkout with one commit whose `.git/` holds a written result file, and on a
  `git worktree add` checkout of it, with a recorder of `subprocess.run`.
- **`test/test_framework_update_check_texts.py`** (new): phrase tests over the D8 sections, each found by its heading
  or opening words as `test/test_framework_settings_texts.py` finds them, phrases matched on whitespace-folded text.
- **Restated:** `src/payload/test/test_framework_settings.py` (D1).
- **Unchanged:** `src/hooks/tests/test_delivery_gates.py` (UB-3); `test/test_release_install_instructions.py`, which
  pins update step 1 (UB-2); `src/hooks/tests/test_reinject.py`, whose case 6c bounds the session-start output.
- **Property-based tests** (Hypothesis, a dev dependency in `pyproject.toml`) for AC-2.1 and AC-3.3 only, the two
  criteria that quantify over a domain; every other criterion has example tests.

## End-to-end check

E2E: `src/payload/test/test_framework_update_check_e2e.py`, run by CI's `verify` job in its `tests` leg
(`.github/workflows/ci.yml`, `run_checks.py --group tests`). It needs git and no network.

**The fixture.**

- A bare `framework.git` (`git init --bare -b main`) and a `publisher` clone that commits once and pushes the
  annotated tags `v2026.01.05` and `v2026.01.06` and the lightweight tag `latest`.
- A `project` repository (`git init -b main`) that commits its fixture once, holding:
  - `.claude/FRAMEWORK_COMMIT` naming `v2026.01.05`;
  - `config/framework.json` with `update.source_url` the bare repository's path;
  - `scripts/` with `framework_update_check.py`, `framework_settings.py` and `suite_semaphore.py` copied from
    `src/payload/scripts/`;
  - `.claude/hooks/`, a copy of `src/hooks` made as `test_reinject.copy_hooks` makes it, with `.gitignore` naming
    `.claude/agent-state/`.
- The check runs as `sys.executable scripts/framework_update_check.py`, and the dispatcher as
  `sys.executable .claude/hooks/hooks.py session-start` with a session-start payload on standard input, `cwd` the
  checkout. Every `GIT_` variable, `CLAUDE_PROJECT_DIR` and `KIRO_PROJECT_DIR` are removed from the child's
  environment, and every call has a bounded timeout.
- `<common>` is what `git -C project rev-parse --git-common-dir` prints, resolved.

**The scenarios.**

1. **`test_available_then_recorded_then_current`** (AC-3.1, AC-3.3, AC-3.5, AC-4.4, AC-4.5, AC-5.1, AC-5.3).
   - The check exits 10 and prints `available v2026.01.06; installed v2026.01.05 (listed)`; `<common>` holds the
     stamp and a result file of state `available`.
   - Session start prints `FRAMEWORK UPDATE: release v2026.01.06 is available` and `Information only` before
     `## Your recorded place in the work`.
   - `framework.git` is renamed away; the check exits 10 with `(recorded `, and the stamp and the result file are
     byte-identical (AC-2.2).
   - The marker is edited to `v2026.01.06`: the check exits 0 with `current v2026.01.06 (recorded `, and session start
     prints no `FRAMEWORK UPDATE`.
   - `framework.git` is restored and the stamp rewritten to a time past the threshold: the check exits 0 with
     `current v2026.01.06 (listed)`.
2. **`test_a_release_dated_today_is_held_for_its_cooldown`** (AC-4.4). The publisher pushes a tag named for today's
   UTC date; the check exits 11 with `held <tag>: cooldown until <date>`, `<date>` being today plus the default
   `update.minimum_release_age_days`, and session start prints no `FRAMEWORK UPDATE`.
3. **`test_a_record_of_the_update_steps_is_kept`** (AC-4.3, AC-5.2). The test writes an `in-progress` record for
   `v2026.01.06` with `issue` 7 and `waiting_for_approval` true, and no stamp. The check exits 11; the result file is
   byte-identical and the stamp now exists. Session start prints `waits for approval on issue #7`.
4. **`test_off_and_not_configured_write_nothing`** (AC-1.3, AC-1.4). With `update.source_url` naming a path that does
   not exist: `update.mode` `off` exits 13, and an empty `update.source_url` exits 14; `<common>` gains none of the
   three files.
5. **`test_a_held_lock_skips_without_waiting`** (AC-2.4). The test opens `<common>/framework-update.lock` and holds it
   with `suite_semaphore.try_lock`; the check exits 12 within its timeout and writes neither file.
6. **`test_a_failed_listing_writes_nothing`** (AC-3.4, AC-1.5). `update.source_url` names a directory that is no
   repository: exit 1, no stamp, the result file unchanged. A URL `ext::sh -c true` exits 1, its standard error holds
   D5's refusal naming `update.source_url` and no `not allowed`, and `<common>` gains no file.
7. **`test_a_linked_worktree_shares_the_record`** (Glossary "Shared git directory", AC-2.2). After scenario 1's first
   call, a `git worktree add` checkout runs the check (exit 10, `recorded`) and session start, which prints the
   `FRAMEWORK UPDATE` line. With the linked worktree's marker then edited to `v2026.01.06`, its check exits 0 with
   `current v2026.01.06 (recorded `, the main checkout's check still exits 10 with `(recorded `, and the result file
   is byte-identical.
8. **`test_kiro_host_prints_the_line`** (AC-4.2, AC-5.1, D10). The project with `.kiro/FRAMEWORK_COMMIT` naming
   `v2026.01.05` in place of `.claude/FRAMEWORK_COMMIT`, and `.kiro/hooks-bin`: the check exits 10 and
   `kiro_hooks.py agentSpawn` prints the `FRAMEWORK UPDATE` line. With the `.kiro` marker edited to `v2026.01.06`, the
   check exits 0 with `current v2026.01.06`.

## Correctness Properties

All are tests in `src/payload/test/test_framework_update_check.py` unless another module is named.

- **AC-1.1, AC-1.2** (`test_framework_settings.py`): D1's restated schema test; the parametrized layer test refuses
  each `update.*` key in the machine file.
- **AC-1.3, AC-1.4:** with the recorder, mode `off` and an empty URL start no process, write no file and return 13
  and 14; mode `off` wins over an empty URL; `off` with an interval of -1, and `off` with the URL `ext::sh -c true`,
  return 13, and an empty URL with an interval of -1 returns 14.
- **AC-1.5:** a broken `config/framework.json`, an interval of -1, a minimum age of -1, and the URLs `-uupload`,
  `ext::sh -c true`, `https://user:token@example.invalid/r.git`, `HTTPS://user:token@example.invalid/r.git`, <!-- pragma: allowlist secret -->
  `ftp://user:token@example.invalid/r.git`, `ftps://user:token@example.invalid/r.git` and <!-- pragma: allowlist secret -->
  `http://user@example.invalid/r.git` each return 1, name the file or key on standard error, and start no process;
  standard error never holds `token`. With a stale stamp, `https://example.invalid/r.git`,
  `ssh://git@example.invalid/r.git` and `git@example.invalid:r.git` are not refused: the recorder sees exactly one
  `ls-remote` naming each.
- **AC-2.1** (Hypothesis, text host names): the offset lies in `[0, OFFSET_SPAN_SECONDS)`, two calls give the same
  value, and it equals the formula of D4. Computed for one host name in two child interpreters started with
  different `PYTHONHASHSEED` values, it is the same. `main([])` in-process, with `socket.gethostname` stubbed and a
  recorder on `run_check`, passes the stub's name as `host_name`.
- **AC-2.2, AC-2.3:** with `now` passed in and the threshold derived for a fixed host name: a stamp just inside the
  threshold beside a valid record starts no process but D3's `git rev-parse --git-common-dir`, runs no `ls-remote`,
  writes nothing and returns the status D4 decides; a fresh `available` record for the installed tag returns 0
  without listing; a fresh `held` `cooldown` record whose `until` has passed returns 10 without listing and writes
  nothing; just past the threshold, the listing runs. A missing stamp, `garbage`, a stamp after `now`, a missing
  result file, a result file that is not JSON, one holding a byte that is not UTF-8, a deeply nested array (whose
  `json.loads` the test first asserts raises `RecursionError`), and a record whose `tag` is `latest`, whose `state` is
  `bogus` beside a release tag, or that is `in-progress` without `issue`, each make the listing run.
- **AC-2.4:** with the lock held by the test, the call returns 12 at once, starts no listing and writes nothing.
- **AC-2.5:** a stale stamp is replaced by a fresh one between the first judgement and the lock (a recorder hook on
  `suite_semaphore.try_lock`); the call returns the status D4 decides without listing. The lock is free afterwards,
  and after a listing and after each AC-3.4 failure.
- **AC-3.1:** the recorder sees exactly one `ls-remote` per stale call, with the argv of D5, `stdin` `DEVNULL`,
  `stdout` and `stderr` files, not `subprocess.PIPE`, and `timeout` `framework_settings.GIT_TIMEOUT_SECONDS`; the
  recorder writes its listing into the `stdout` file it is handed and returns no `stdout`; with
  `framework_settings.isolated_git_env` stubbed to a sentinel mapping holding `GIT_ASKPASS` and `SSH_ASKPASS`, `env`
  is that mapping without either, plus `GIT_TERMINAL_PROMPT` `"0"`.
- **AC-3.2:** across every call of this module the recorder sees no `fetch`, `pull`, `push` or `update-ref`; a call
  in a root holding `config/gitlab.json` with `token_type` and `credentials/gitlab-pat.txt` opens no path under
  `credentials/` (an `open` recorder); and the only files created lie in `<common>`.
- **AC-3.3** (Hypothesis, tag components): `release_tag_key` orders tags as integer tuples; it agrees with
  `hooklib.release_tag_key` on every name with a calendar date, and refuses `v2026.02.30`. `newest_tag` of a listing
  holding `latest`, `v2026.1.5`, `v2026.12.21.2`, `v2026.12.21.10` and a `refs/heads/` line is `v2026.12.21.10`.
- **AC-3.4:** a recorder answer of exit 128, a `TimeoutExpired`, an `OSError` and a listing with no release tag each
  return 1 and leave the stamp and the result file as they were.
- **AC-3.5:** after a listing the result file and the stamp exist, the result written before the stamp (a recorder on
  `os.replace`), the stamp's line is the `now` passed in, in `STAMP_FORMAT`, and no `.framework-settings-*.tmp` file
  remains; a `PermissionError` on the first `os.replace` is retried, and every `os.replace` of the result file
  raising `PermissionError` returns 1 and leaves the stamp as it was.
- **AC-4.1:** each record written is one JSON object whose members are exactly those of its D3 row;
  `hooklib.UPDATE_RESULT_FILENAME` equals `RESULT_FILENAME`, and the hooklib state and field names equal the check's.
- **AC-4.2** (`installed_tag`): `.claude` only, `.kiro` only, both differing (the greater), no release tag in the
  third field, and neither (`""`).
- **AC-4.2 to AC-4.4** (`decide`, parametrized): newest equal to installed, and older, give `current`, equal also
  beside an `in-progress`, a `held` `skipped` and a `held` `hold` record for that tag; no installed tag gives
  `available`; for a newest tag newer than the installed one, those three records for it give `None`, and for an
  older tag a new record; a `held` `cooldown` record for the newest tag is recomputed; a tag dated
  today with a minimum age of 2 gives `held` `cooldown` with `until` two days on, with 0 gives `available`, and the day
  the age is reached gives `available`.
- **AC-4.5:** each state's line and exit status, after a listing and from the record.
- **AC-5.1 to AC-5.4** (`src/hooks/tests/test_framework_update_line.py`):
  - `available` for a tag newer than the marker prints `UPDATE_AVAILABLE_LINE` with the marker's tag, and with
    `no release tag` when the marker is missing; for a tag equal to or older than the marker, nothing;
  - `in-progress` prints `UPDATE_WAITING_LINE` or `UPDATE_IN_PROGRESS_LINE` by `waiting_for_approval`;
  - `current`, `held`, an unknown state, a tag `latest`, a `tag` of `7`, no `tag`, `in-progress` for the marker's own
    tag, an `issue` of `"7"`, `True` or `0`, a non-boolean `waiting_for_approval`, a file that is not JSON, a record
    whose `tag` holds a byte that is not UTF-8, a deeply nested array (with the same `RecursionError` assertion
    first), an array, and no file at all print nothing, and `run` still returns its block;
  - with a fetched `refs/remotes/origin/main` carrying a newer marker, `run` prints `FRAMEWORK STALE`, the line, then
    `## Your recorded place in the work`, the line ending with `UPDATE_INFORMATION`;
  - in a `git worktree add` checkout the line reads the main checkout's record;
  - the recorder sees no process from `update_report`, and monkeypatched `lib._settings_module` and
    `lib.delivery_settings` are not called;
  - under `lib.KIRO` the marker read is `.kiro/FRAMEWORK_COMMIT`.
- **AC-6.1, AC-7.1 to AC-7.5** (`test/test_framework_update_check_texts.py`):
  - each caller section of D8 holds `python scripts/framework_update_check.py` once, after its network step's phrase
    (`fetch origin` or the wrapper), and C1's phrases that it continues whatever it exits and is never re-issued;
  - each Rule holds `update.mode`, `ask (Recommended)`, `auto` and `off` in that order, and the condition that skips
    the question;
  - each copy step holds `scripts/framework_update_check.py`, `set update.mode`, `record-source --framework`,
    `remote get-url origin`, `never run on its own` and `user information`, and no `set update.source_url`;
  - each checklist holds `get update.mode`, `get update.source_url` and `no user information`;
  - each "Shipped Python" list names `scripts/framework_update_check.py`;
  - update step 7 holds `record-source --framework`, `remote get-url origin`, `never run on its own` and
    `user information`, and no `set update.source_url`, and opens with "7. Write the marker";
  - the map names the script and `docs/framework-update-check.md`.
- **AC-6.2** (`test/test_framework_update_check_texts.py`): the topic doc and the script's docstring each name every
  exit status of D9 with its constant's value, `no argument`, `project root`, the three file names, the four states
  and both writers.
- **AC-7.2, AC-7.3** (`record_source`, on a `git init` framework clone whose `origin` is set by `git remote add`):
  `https://user:token@example.invalid/r.git` is stored as `https://example.invalid/r.git`, and neither standard <!-- pragma: allowlist secret -->
  output nor standard error holds `token`; `HTTPS://user:token@example.invalid/r.git` is stripped too, <!-- pragma: allowlist secret -->
  `ftps://user:token@example.invalid/r.git` is stored as `ftps://example.invalid/r.git`, and <!-- pragma: allowlist secret -->
  `https://user:p@ss@example.invalid/a@b/r.git` is stored as `https://example.invalid/a@b/r.git`;
  `ssh://git@example.invalid/r.git`, `git@example.invalid:r.git`, `https://example.invalid/r.git`,
  `https://example.invalid?a@b`, `https://example.invalid#a@b` and a local path are stored unchanged; standard
  output is `SOURCE_RECORDED_LINE` alone and the return is 0. A recorder answer of exit 2 for `get-url`, its standard
  output and its standard error each holding `https://user:token@example.invalid/r.git`, returns 1 and writes no <!-- pragma: allowlist secret -->
  file; standard error holds `get-url`, and neither output holds `token`; `record-source` without `--framework`
  exits 2. As a child process, `record-source --framework <clone>`, the clone's `origin` being
  `https://user:token@example.invalid/r.git` and `cwd` a `git init` project whose own `origin` is <!-- pragma: allowlist secret -->
  `https://example.invalid/project.git`, exits 0, its standard output is `SOURCE_RECORDED_LINE` alone, neither output
  holds `token`, and the project's `config/framework.json` holds `update.source_url` `https://example.invalid/r.git`.
- **AC-8.1:** § End-to-end check.
- **UB-1:** the AC-5.4 recorder case; the text test that each caller section names its network step.
- **UB-2:** `test/test_release_install_instructions.py` unchanged.
- **UB-3:** `test_the_built_in_defaults_equal_the_schema` unchanged; `TODAYS_DEFAULTS` keeps every delivery and GitLab
  default; in `src/hooks/tests/test_framework_update_line.py`, with a legacy `config/delivery.json` naming `steward`
  beside a broken `config/gitlab.json`, `lib.delivery_settings` answers `steward`.

## Security Considerations

- **The URL** comes from the committed `config/framework.json`, changed by a reviewed PR like the scripts that read
  it. A leading `-`, the `<transport>::` form and a URL whose user information D2 strips are refused before git
  runs (D5), so the value can neither become an option, nor name a `<transport>::` helper such as `ext::`, nor carry
  a credential. A `<transport>://` URL git does not handle natively still starts `git remote-<transport>`, under
  git's `protocol.<name>.allow` policy (git-scm.com `gitremote-helpers`, `git-config`), so the URL is trusted as far
  as the committed scripts that read it. `record-source` stores the `origin` URL with its user information removed
  and never prints it, so the setup and update steps never bring a credential into the session (D2).
- **No credential.** No credential helper and no askpass program runs, git never prompts on the terminal, standard
  input is the null device, nothing under `credentials/` is read and no forge API is called. An `ssh` URL
  authenticates with the machine's own ssh setup, as any fetch of that clone does; the timeout bounds a passphrase
  prompt. Git's own URL rewriting (`url.<base>.insteadOf`) and `http.<url>.extraHeader` from the user's and the
  project's config still apply, as to any fetch of that URL, so what the operator configured git to send to the
  framework's host is sent to it.
- **Untrusted listing.** Only names that `RELEASE_TAG_RE` fully matches and that hold a calendar date reach the record
  or the output. The hook checks the tag the same way, and the issue as a positive integer, before it prints anything
  into the agent's context, so a record written by any local process can add at most one fixed-form line.
- **No shell.** Every git call has a fixed argv; the URL is one element of it.
- **Files.** The three files lie inside the git directory, are never committed, and are created owner-only where the
  OS honours a mode (`os.open` with `LOCK_FILE_MODE`, `tempfile.mkstemp`).

## Operability

- **Diagnostics.** The check's one line says the state, the tag and whether it listed or read the record; errors go to
  standard error. The stamp and the result file are plain text beside `ci-outage-mode`. A listing that keeps failing
  writes no file and prints no session-start line: it shows only as exit 1 with git's error in each caller's output,
  and fails the Part 11 checklist at the next update. A throttled call decides afresh and writes nothing, while the
  session-start line follows the record as written, so exit 10 can come with no session-start line until a listing
  records `available`.
- **Cost.** At most one successful `ls-remote` per clone per threshold; while the listing fails, every call lists
  again (AC-3.4), each bounded by `GIT_TIMEOUT_SECONDS`. Every other call reads two small files.
- **Off.** `python scripts/framework_settings.py set update.mode off`, committed like every `config/framework.json`
  change (the key is project-scoped), stops every listing and write in each working tree that carries the commit; a
  result file written before keeps its session-start line until it is deleted (Reset) or its release is installed.
- **Reset.** Deleting the stamp makes the next call list again; deleting the result file does the same and removes the
  session-start line. A call killed inside a write can leave one `.framework-settings-*.tmp` file in the shared git
  directory; nothing reads it, and deleting it is safe.
- **Rollback.** A newer release promoted with `prompts/update.txt`. A release without the check has no reader of the
  three files, which stay inert; the `update.*` keys in `config/framework.json` would then be unknown keys to an older
  accessor, so a rollback past this release also removes the `update` object.
- **This repository** has no `config/framework.json` (DL-004), so its check exits 14 and lists nothing. The script
  reaches `scripts/` through `toolchain_manifest.LAYOUT` when a release is promoted.

## Files

| File | Change |
|---|---|
| `src/payload/scripts/framework_settings.py` | D1: `NAMESPACE_UPDATE`, the key and mode constants, four `Key` entries; D3: `_write_atomically` made public as `write_atomically`, its callers renamed |
| `src/payload/scripts/framework_update_check.py` | new: D2 to D6 (the check and its `record-source` form), D9 (docstring) |
| `src/hooks/hooklib.py` | D7: the `UPDATE_*` names of the result file |
| `src/hooks/gate_reinject.py` | D7: the line constants, `update_report`, its append in `run` |
| `clients/claude/agents/issue-work-orchestrator.md`, `clients/kiro/agents/issue-work-orchestrator.md` | D8: Remote Sync `1c.` |
| `clients/claude/commands/continue-work.md`, `clients/kiro/prompts/continue-work.md` | D8: step 2 |
| `clients/claude/commands/close-session.md`, `clients/kiro/prompts/close-session.md` | D8: Step 3 |
| `prompts/setup-claude.txt` | D8: Rule 7, Part 5.3, Part 11, "Shipped Python" |
| `prompts/setup-kiro.txt` | D8: Rule 6, Part 6.2, PART 13, "Shipped Python" |
| `prompts/update.txt` | D8: step 7 |
| `docs/forLLMConsumption.md` | D8: one "Layout" bullet |
| `docs/framework-update-check.md` | new: D9 |
| `src/payload/test/test_framework_settings.py` | D1: restated |
| `src/payload/test/test_framework_update_check.py` | new |
| `src/payload/test/test_framework_update_check_e2e.py` | new |
| `src/hooks/tests/test_framework_update_line.py` | new |
| `test/test_framework_update_check_texts.py` | new |

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1 | `framework_settings.SCHEMA` | `test_the_schema_holds_exactly_the_delivery_gitlab_and_update_keys`, `test_every_default_is_todays` |
| AC-1.2 | `_value_problems` | `test_a_later_layer_wins_for_every_key` |
| AC-1.3, AC-1.4 | `run_check` steps 2, 3 | `test_off_and_an_empty_url_start_nothing_and_write_nothing`, E2E scenario 4 |
| AC-1.5 | `run_check` step 4, D5 | `test_refused_settings_and_urls_exit_1_before_any_git_call`, `test_urls_without_http_user_information_are_listed`, E2E scenario 6 |
| AC-2.1 | `machine_offset_seconds`, `main` | `test_the_offset_is_stable_and_within_the_hour`, `test_main_passes_this_hosts_name` |
| AC-2.2, AC-2.3 | `stamp_is_fresh`, `read_record` | `test_a_fresh_stamp_and_a_valid_record_answer_without_listing`, `test_what_makes_the_stamp_stale`, E2E scenario 1 |
| AC-2.4 | D3 lock | `test_a_held_lock_returns_busy_at_once`, E2E scenario 5 |
| AC-2.5 | `run_check` step 8 | `test_the_stamp_is_judged_again_under_the_lock` |
| AC-3.1 | D5 | `test_one_credential_free_listing` |
| AC-3.2 | D5, D3 | `test_the_check_fetches_nothing_and_reads_no_credential` |
| AC-3.3 | `release_tag_key`, `newest_tag` | `test_release_tags_order_as_integer_tuples_like_hooklib`, `test_the_newest_listed_release_tag` |
| AC-3.4 | D5 failure | `test_a_failed_listing_writes_nothing`, E2E scenario 6 |
| AC-3.5 | `framework_settings.write_atomically` | `test_the_result_then_the_stamp_are_replaced_atomically` |
| AC-4.1 | D3 format, D7 names | `test_each_record_holds_exactly_its_members`, `test_the_hook_and_the_check_name_one_result_file` |
| AC-4.2 to AC-4.4 | `decide`, `installed_tag` | `test_the_decision`, `test_the_installed_tag_is_the_greater_marker_tag`, E2E scenarios 1 to 3, 8 |
| AC-4.5 | `exit_status`, D6 lines | `test_each_state_has_its_line_and_exit_status` |
| AC-5.1, AC-5.2 | `gate_reinject.update_report` | `test_the_line_for_each_record`, E2E scenarios 1, 3, 8 |
| AC-5.3 | `gate_reinject.run` | `test_the_line_sits_after_the_framework_report`, `test_no_line_for_anything_else` |
| AC-5.4 | `update_report` | `test_the_line_starts_no_process_and_reads_no_settings` |
| AC-6.1 | D8 caller texts | `test_every_caller_runs_the_check_after_its_network_step` |
| AC-6.2 | D9 | `test_the_call_contract_is_stated` |
| AC-7.2, AC-7.3 | `record_source`, `strip_user_information`, `main` | `test_record_source_stores_the_url_without_user_information`, `test_a_failed_get_url_records_nothing`, `test_the_record_source_command_reads_the_named_clone` |
| AC-7.1 to AC-7.5 | D8 install and update texts | `test_the_setup_prompts_ask_the_mode_once`, `test_the_copy_steps_record_the_mode_and_the_url`, `test_the_checklists_verify_the_keys`, `test_the_shipped_python_lists_name_the_check`, `test_update_step_7_records_the_url`, `test_the_map_names_the_check` |
| AC-8.1 | E2E | `test_framework_update_check_e2e.py` |
| UB-1 | D7, D8 | `test_the_line_starts_no_process_and_reads_no_settings`, `test_every_caller_runs_the_check_after_its_network_step` |
| UB-2 | `prompts/update.txt` step 1 | `test/test_release_install_instructions.py` |
| UB-3 | `SCHEMA`, `delivery_settings` | `test_the_built_in_defaults_equal_the_schema`, `test_every_default_is_todays`, `test_delivery_settings_read_the_delivery_namespace_alone` |

## Residuals

- A record written before mode `off` keeps its line (Operability, "Off"); removing it belongs to #95's `mode` command.
- #93 and #95 write their records under D9 "Writers", where #93 owns keeping its record until the update lands.
- The fleet keeper's tick that calls the check, and acts on exit 10, is out of scope.
- A checkout that has not followed a landed release (#92) reports it `available`; #93 tells that from a new release.
- A host that changes its name gets another offset.
- A dual project whose two markers disagree: the check takes the greater tag; each host's line compares its own marker.
- An `origin` that is a path, or that this user's `url.<base>.insteadOf` rewrites (`get-url` expands it,
  git-scm.com `git-remote`), is recorded as this machine resolves it; on another machine the listing then exits 1.
- A URL holding `::` for another reason (an IPv6 literal host) is refused with the `<transport>::` form.
- Ledger: pinning `protocol.allow` in the argv (`never`; `always` for `https`, `ssh`, `file`) closes the `://` route.
