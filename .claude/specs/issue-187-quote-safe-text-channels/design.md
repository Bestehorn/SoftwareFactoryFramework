# Design — issue #187: free text holding quotes reaches both forge wrappers intact from any shell

Requirements: `requirements.md` (AC-1.1 to AC-5.3, UB-1 to UB-3). Binding: DL-001 to DL-004. The recommendations of
`## Decisions needed` are written into the design below; each is the conductor's to record.

## Overview

Four parts, each following a pattern the wrappers already use:

1. **A text reader shipped as one text in both packages** (D1): `github_api/text_file.py` and `gitlab_api/text_file.py`,
   byte-identical as `comment_marker.py` and `commands/_search_contract.py` are, holding the `type` every file option
   uses (`read_text_file`) and the helper that registers an inline option and its file option as one mutually
   exclusive pair (`add_text_pair`). The merge steward keeps its own copy of the reader, as it keeps its own
   `COMMENT_MARKER`.
2. **A file option beside every inline free-text option** of Requirement 2's table (D2 to D5). The file option stores
   under the inline option's destination, so no handler changes: argparse reads and decodes the file while parsing,
   before any credential is read or request sent.
3. **The search contract** (D6, D7): `QUERY` becomes optional beside `--query-file PATH` and a repeatable `--phrase
   TEXT`; the contract composes the search text (the free query, then each phrase in `"`), which both adapters already
   send as `request.query`; the driver prints it as the document's `query`.
4. **One shared quoting text** (D8): `clients/common/docs/wrapper-text.md`, installed into both clients' docs, cited
   by every client text that passes free text, and every inline-body example replaced by its file option.

Data flow of a file option: argv `--title-file PATH` → argparse runs `read_text_file` on `PATH` → the text is stored as
`args.title` → the unchanged handler sends `args.title`. Data flow of a phrase: argv `--phrase TEXT` →
`searchable_phrase` → `SearchRequest.from_args` → `search_text` → `request.query` → the adapters' unchanged requests
and `search_document`'s `query`.

Deviation, flagged: the new pairs refuse "both given" with argparse's exit 2, while the existing GitHub `--body` /
`--body-file` pair refuses it with exit 1 in `_common.resolve_body`; UB-2 keeps the existing pair as it is.

## Files changed

| Path | Change |
|---|---|
| `src/payload/scripts/github_api/text_file.py`, `src/payload/scripts/gitlab_api/text_file.py` | new, one text (D1) |
| `src/payload/scripts/github_api/commands/issues.py` | `--title-file` (`create-issue`, `update-issue`); `--tick-file`, `--untick-file` (`checklist`) (D2) |
| `src/payload/scripts/github_api/commands/pulls.py` | `--title-file` (`create-pr`), `--body-file` (`approve-pr`), `--commit-message-file` (`merge-pr`) (D2) |
| `src/payload/scripts/github_api/commands/label.py`, `src/payload/scripts/gitlab_api/commands/label.py` | `--name-file`, `--description-file` (D2, D3) |
| `src/payload/scripts/gitlab_api/commands/issue.py` | `--title-file`, `--description-file` (`issue create`); `--body-file` (`issue comment`) (D3) |
| `src/payload/scripts/gitlab_api/commands/mr.py` | `--title-file` (`mr create`) (D3) |
| `src/payload/scripts/github_api/commands/call.py`, `src/payload/scripts/gitlab_api/commands/call.py` | `--raw-field-file`, `--field-file` (D4) |
| `src/payload/scripts/merge_steward.py` | `dequeue --reason-file`, `read_reason_file` (D5) |
| `src/payload/scripts/github_wrapper.py` | `dequeue-pr --reason-file`, `_steward_arguments`; usage docstring (D5, D9) |
| `src/payload/scripts/gitlab_wrapper.py` | usage docstring only (D5, D9) |
| `src/payload/scripts/{github_api,gitlab_api}/commands/_search_contract.py` | `--query-file`, `--phrase`, optional `QUERY`, `search_text`, `KEY_QUERY` (D6) |
| `src/payload/scripts/{github_api,gitlab_api}/commands/_issue_search.py` | inject the reader; build the request inside the refusal `try` (D7) |
| `clients/common/docs/wrapper-text.md` | new: the shared quoting text (D8) |
| client texts and setup prompts listed in D8, `docs/ci-capacity-ladder.md` | file options, `--phrase`, the citation (D8) |
| tests listed in Testing Strategy | new and changed rows |

`framework_installer/layout.json` needs no change: its `clients/common/docs/` rows install every file of that
directory into `.claude/docs/` and, rewritten, `.kiro/docs/`.

## Design

### D1 — The text reader, one text in both packages

`github_api/text_file.py` and `gitlab_api/text_file.py` are one text. A project installs only its host's package
(`_search_contract.py` module docstring), so each package carries the module; it imports the standard library only,
nothing of either package and nothing relative. It is a package-root module like `comment_marker.py`, so no entry
script's command discovery sees it.

```python
TEXT_FILE_ENCODING = "utf-8-sig"
FILE_OPTION_SUFFIX = "-file"
METAVAR_PATH = "PATH"
LINE_ENDS = ("\r\n", "\n")

def read_text_file(text: str) -> str: ...
def without_final_line_end(*, text: str) -> str: ...
def add_text_pair(*, group: argparse._MutuallyExclusiveGroup, option: str, dest: str, help_text: str) -> None: ...
```

- `read_text_file` is the `type` of every file option; argparse passes the path positionally. It reads
  `Path(text).read_bytes()`, decodes with `TEXT_FILE_ENCODING` (strict) and returns `without_final_line_end` of the
  result. `utf-8-sig`: "On decoding, an optional UTF-8 encoded BOM at the start of the data will be skipped"
  (docs.python.org/3.9/library/codecs.html). An `OSError` (no such file, a directory, no permission) raises
  `argparse.ArgumentTypeError(f"{json.dumps(obj=text)} cannot be read as a file")`; a `UnicodeDecodeError` raises
  `argparse.ArgumentTypeError(f"{json.dumps(obj=text)} is not UTF-8")`; both `from None`, because the decode error's
  own text names bytes of the content. argparse catches only `ArgumentTypeError`, `TypeError` and `ValueError` from a
  `type` (docs.python.org/3.9/library/argparse.html, "type"), which is why `OSError` is converted, as
  `call.read_input` converts it in both packages. argparse prefixes the message with `argument <option>:` and exits 2
  (argparse `error`), so the message names the option and the path and no content (AC-3.1, AC-3.2, AC-3.4).
- `without_final_line_end` removes one trailing CR LF, else one trailing LF, else nothing. Every other character is
  kept (AC-2.2).
- `add_text_pair` adds `option` (stored under `dest`, help `help_text`) and `option + FILE_OPTION_SUFFIX` (stored under
  the same `dest`, `type=read_text_file`, metavar `PATH`, help naming the inline option and UTF-8) to `group`, a
  mutually exclusive group the caller creates with `required=` the inline option's `required` of today. Both given is
  argparse's "argument X: not allowed with argument Y", exit 2; neither of a required group is "one of the arguments X
  Y is required", exit 2 (argparse docs, "Mutual exclusion") (AC-2.4, AC-2.5).
- The path is read as given: relative to the working directory or absolute, no `~` or variable expansion, and `-` is a
  file named `-` (DL-004, AC-2.6).

### D2 — The GitHub verbs

Each pair replaces one `parser.add_argument` of today; each handler keeps reading the attribute it reads today.

- `issues.py`: `create-issue` adds a required group holding `add_text_pair(option=OPTION_TITLE, ...)`; `update-issue`
  the same group, not required; `add_body_arguments` stays as it is on both (UB-2). `checklist`'s existing `action`
  group (`--tick`, `--untick`) receives `add_text_pair` for each, so its four members exclude each other.
- `pulls.py`: `create-pr` adds a title group, not required, beside `add_body_arguments`; `approve-pr` adds a body group
  (`OPTION_BODY` and `--body-file`), not required; `merge-pr` adds a commit-message group, not required. `approve-pr`'s
  `--body-file` is a new channel read by `read_text_file`, not by `_common.resolve_body`.
- `label.py`: `label create` adds a required `--name` group and a `--description` group, not required.

### D3 — The GitLab verbs

- `issue.py`: `issue create` adds a required `--title` group and a `--description` group, not required; `issue comment`
  a required `--body` group. `create_issue` and `comment_issue` read `args.title`, `args.description` and `args.body`
  as today.
- `mr.py`: `mr create` adds a required `--title` group.
- `label.py`: as GitHub's `label.py` in D2.

The filing gate (`src/hooks/gate_filing.py`, unchanged) lists `--description-file` in `BODYFILE_FLAGS` for `glab`, so
it reads the file of a wrapper `issue create --description-file` for the provenance lines, as it reads a GitHub
`--body-file`.

### D4 — `call`'s file members, both packages

Each `call.py` gains `OPTION_RAW_FIELD_FILE = "--raw-field-file"`, `OPTION_FIELD_FILE = "--field-file"`, on GitHub
`METAVAR_PATH = "NAME=PATH"`, the constant GitLab's `call.py` already holds for `--file` and reuses here, and two `type`
functions:

- `raw_file_member(text) -> Assignment`: `_split(text=text)` into the name and the path, then
  `Assignment(name=name, value=read_text_file(text=path))`.
- `json_file_member(text) -> Assignment`: the same, then `json.loads` of the text with `_refuse_constant` as
  `parse_constant`; a `ValueError` raises `ArgumentTypeError` naming the name and the path, never the value, as
  `json_member` names the name only (AC-3.3, AC-3.4).

Both are `action="append"` into the destination `-f` and `-F` share (GitHub `ARG_MEMBERS`, GitLab `ARG_FIELDS`), so
members keep command-line order and `body_of`'s "a name given twice holds its last value" is unchanged (AC-2.3). The
checks that judge members — `refuse_both_bodies`, `refuse_gated`, `refuse_destructive`, `check_call`,
`check_graphql_call` — read that destination, so a file member is judged exactly as a `-f`/`-F` member.
`refuse_both_bodies`' message keeps today's text, which `test_github_api_graphql_only.py` and `test_gitlab_api_call.py`
pin, and appends a sentence naming `--raw-field-file` and `--field-file`. GitLab's `--file
NAME=PATH` (multipart, `file_member`) and both `--input` options are unchanged (UB-1).

### D5 — `dequeue-pr` and the steward

- `merge_steward.py` `parse_args`: `dequeue`'s `--reason` (its default unchanged) and a new `--reason-file` (dest
  `reason`, `type=read_reason_file`, metavar `PATH`, `default=argparse.SUPPRESS`, so `--reason`'s default stays the
  namespace's; docs.python.org/3.9/library/argparse.html, `default`) form one mutually exclusive group.
  `read_reason_file(text: str) -> str` is the steward's own copy of `read_text_file`'s rule and messages; the steward
  imports neither wrapper package, as it keeps its own `COMMENT_MARKER`. `main` calls `parse_args` before it loads
  settings or sends anything, so a bad file exits 2 before any request.
- `github_wrapper.py`: `dequeue-pr` holds a required group of `--reason` (today's help) and `--reason-file` (dest
  `reason_file`, metavar `PATH`, no `type`: the steward reads it). `_steward_arguments` returns
  `[str(args.pr_number), STEWARD_REASON_FILE, args.reason_file]` when `reason_file` is set, else today's list
  (`STEWARD_REASON_FILE = "--reason-file"` beside `STEWARD_REASON`; the group registers the same constant). The wrapper
  never writes file text into the steward's argv; `steward_delegate` passes the steward's exit code through.
- `gitlab_wrapper.py`: `_run` hands every delivery verb's argv to the steward unparsed, so `--reason-file` reaches the
  steward's parser with no code change.

### D6 — The search contract (`_search_contract.py`, both copies, one text)

- Constants: `OPTION_QUERY_FILE = "--query-file"`, `ARG_QUERY_FILE = "query_file"`, `OPTION_PHRASE = "--phrase"`,
  `ARG_PHRASES = "phrases"`, `METAVAR_PATH = "PATH"`, `METAVAR_PHRASE = "TEXT"`, `PHRASE_QUOTE = '"'`,
  `TERM_SEPARATOR = " "`, `KEY_QUERY = "query"`, `HELP_QUERY_FILE`, `HELP_PHRASE`; `HELP_QUERY` names both.
- `searchable_phrase(text: str) -> str`: `searchable_query(text=text)`, then an `ArgumentTypeError` when the result
  holds `PHRASE_QUOTE`, saying that neither forge documents an escape for it (report R1) (AC-1.4).
- `add_search_arguments(*, parser, read_text: TextReader)`, `TextReader` being a `typing.Protocol` of the contract
  whose `__call__(self, text: str) -> str` `read_text_file` satisfies: `QUERY` with `nargs="?"` and default `None`;
  `--query-file` whose `type` is a named function the contract builds from `read_text`, returning
  `searchable_query(text=read_text(text=path))` and, when that refuses, raising an `ArgumentTypeError` that names the
  path and not the text; `--phrase` with `action="append"`, `type=searchable_phrase`, default `None`. The reader is
  injected, so the contract still imports nothing of either package.
- `search_text(*, free: Optional[str], phrases: Sequence[str]) -> str`: the free query when given, then each phrase as
  `PHRASE_QUOTE + phrase + PHRASE_QUOTE`, in the order given, joined by `TERM_SEPARATOR` (AC-1.2, AC-1.3).
- `SearchRequest.query` keeps its name and now holds the search text. `from_args` takes the free query from
  `args.query` or `args.query_file` and raises `ValueError` when both are given (naming `QUERY` and `--query-file`) or
  when none of `QUERY`, `--query-file` and `--phrase` is given; each message ends as `refuse_usage`'s does, "nothing
  was sent" (AC-2.4, AC-2.5). A request given `QUERY` alone holds `QUERY`, so its forge request is today's (UB-3).
- `search_document` returns `{KEY_QUERY: request.query, KEY_HITS: [...], KEY_CUT: cut}`, `query` first. The driver
  writes it from the request, so both forges print the same value for the same arguments, on exit 0 and exit 10 alike
  (AC-4.1 to AC-4.3); `hits`, `cut` and the exit codes are unchanged (UB-3).

How each forge reads the quoted term: GitLab reads a term matched by `REGEX_QUOTED_TERM = /(?<=\A| )"[^"]+"(?= |\z)/`
as one, and its full-text search requires the words adjacent (`lib/gitlab/sql/pattern.rb`,
`app/models/concerns/pg_full_text_searchable.rb`, gitlab.com/gitlab-org/gitlab). GitHub's issue search treats a
`"`-enclosed term as one term of `q` (issue #159's forge case `test_a_quoted_comment_only_phrase_prints_its_comment_hit`)
but does not require its words adjacent or in order: `"forge intact"` and `"intact forge"` both return issue #187,
whose title and body hold neither pair (measured, design review iteration 02). The wrapper's part is the same on both:
`search_text` puts each phrase after the start or one space and before one space or the end, and a phrase holds no
`"`, so every phrase is such a term (AC-1.1); how the forge matches it is the forge's.

### D7 — The adapters

- GitHub `_issue_search.py`: `add_search_verb` passes `read_text=read_text_file` from `github_api.text_file`;
  `cmd_issue_search` calls `SearchRequest.from_args` inside the `try` that already logs `refuse_usage`'s `ValueError`
  and returns `EXIT_USAGE`. `_item_query` and the commit search already send `request.query`.
- GitLab `_issue_search.py`: the same with `gitlab_api.text_file`; `GitLabSearchForge._search` already sends
  `request.query` as `search`.

### D8 — The shared quoting text and the text sites

`clients/common/docs/wrapper-text.md` states (AC-5.1):

1. Text holding `"`, `'`, a backtick, `$` or a line end is written with the file-writing tool (Claude Code `Write`,
   a Kiro agent's `write`) to a file under the worktree's `tmp/` and passed with the file option; it lists
   Requirement 2's table. The file is read as UTF-8; a BOM and one final line end are dropped.
2. A phrase is passed with `--phrase '<words>'`, repeatable, beside or instead of `QUERY`, never with a `"` in an
   argument; the document's `query` shows what was searched. `QUERY` keeps each forge's own syntax.
3. A regular expression (`ci grep`) goes in single quotes; a `"` in it is spelled `\x22`.
4. The shells. Claude Code on Windows runs its Bash tool in Git Bash, and its PowerShell tool (on by default for
   claude.ai and Console accounts, opt-in on Amazon Bedrock, and the primary shell once enabled) in `pwsh.exe` or else
   `powershell.exe` 5.1 (code.claude.com/docs/en/tools-reference, "PowerShell tool"). Kiro on Windows runs agent
   commands "in the shell configured as your default terminal profile", PowerShell, Command Prompt, Git Bash or WSL
   (kiro.dev/docs/ide/chat/terminal/), and this framework's Kiro setup writes PowerShell syntax. Windows PowerShell 5.1
   drops or splits a `"` inside an argument and drops an empty argument (Microsoft `about_Parsing`; report Layer 1).
   Git Bash passes them intact, except that it rewrites an argument that looks like a Unix path into a Windows path
   (`'/close-session note'` arrives as `C:/Program Files/Git/close-session note`; msys2.org/docs/filesystem-paths/):
   a phrase holding `/` is written, enclosed in `"`, to a file passed with `--query-file` (item 1), and a `/` in a
   `ci grep` pattern is spelled `\x2F`. cmd groups words only inside `"`, passes a `"` written as `\"`, and treats `'`
   as a plain character, so items 2 and 3 use `"` in place of `'` there
   (learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments).

The setup prompts install it beside the other shared docs (AC-5.3): `prompts/setup-claude.txt` Part 12.1 gains
`cp clients/common/docs/wrapper-text.md .claude/docs/`; `prompts/setup-kiro.txt`'s loop becomes
`for d in review-contract delivery wrapper-text`, whose `sed` writes `.kiro/` paths. Claude texts cite
`.claude/docs/wrapper-text.md`, Kiro texts `.kiro/docs/wrapper-text.md` (AC-5.2):

| Text (Claude twin; Kiro twin) | Section | Change |
|---|---|---|
| `clients/claude/agents/issue-intake-agent.md`; `clients/kiro/agents/issue-intake-agent.json` | G.4 | keep `issue search "<terms>" --kind issue` and "the same spelling on"; add `--phrase '<words>'` for a phrase; cite |
| the same | F.2 | WRAPPER_SCRIPT: title and body as files (`create-issue --title-file <path> --body-file <path>`; GitLab `issue create --title-file <path> --description-file <path>`); GLAB_CLI `glab issue create --title "<title>" --description-file <path>` (glab "`--description-file` Read description from a file", docs.gitlab.com/cli/issue/create/); cite |
| `clients/claude/agents/product-management-agent.md`; `clients/kiro/agents/product-management-agent.json` | duplicate check (filing gate 5) | as G.4 |
| `clients/claude/agents/issue-work-orchestrator.md`; `clients/kiro/agents/issue-work-orchestrator.md` | discipline B (Remote Sync), 3b e | GitLab `issue comment <iid> --body-file <path>`, written with the file-writing tool as GitHub's; the single-quote rule removed |
| the same | PR step 4 | `--raw-field-file description=<path>`; Kiro `mr create ... --title-file <path>` |
| the same | "Subcommands you rely on" | cite |
| `clients/claude/commands/work-issue.md` | Step 6, Step 7 | as 3b e and PR step 4 |
| `clients/claude/commands/close-session.md`; `clients/kiro/prompts/close-session.md` | Step 2 | `call plan#update-an-issue --path issue_iid=<iid> --raw-field-file description=<path>` |
| `clients/claude/commands/framework-update.md`; `clients/kiro/prompts/framework-update.md` | Known limits | `dequeue-pr <P> --reason-file <path>` |
| `prompts/setup-claude.txt` Part 5.3; `prompts/setup-kiro.txt` Part 6.2 | wrapper minimum sets | name the file options and `--phrase`; `dequeue-pr <n> --reason-file <path>`; cite; existing listings kept |
| `prompts/setup-kiro.txt` Part 8; `docs/ci-capacity-ladder.md` | Rung 2 | as G.4 |

### D9 — Usage entries

The module docstrings of `github_wrapper.py`, `gitlab_wrapper.py` and `merge_steward.py` name each new option beside
its inline option, `issue search [QUERY] [--query-file PATH] [--phrase TEXT ...]` with the document's `query`, and
`dequeue-pr <n> (--reason TEXT | --reason-file PATH)`.

## Testing Strategy

Layers: unit and wrapper examples under `src/payload/test/` (pytest only); Hypothesis properties under `test/`, beside
`test/test_github_api_comment_marker_properties.py` and `test/test_github_api_issue_search_properties.py`; text rows
under `test/`; the end-to-end check under `test/forge/` and `test/forge_gitlab/`. Test-first: every row below is
written and run red before its IMPL task, red because the option, function or text it names does not exist yet. A
module that loads a not-yet-written copy loads it by path inside each test body, as `test_github_api_comment_marker.py`
does, so a missing copy fails its tests and not the collection.

| Test file | Rows | Criteria |
|---|---|---|
| `src/payload/test/test_github_api_text_file.py` (new) | the two `text_file.py` copies are one text and import the standard library only; `read_text_file`: BOM and CR LF end dropped, LF end dropped, a file with no final line end, a file ending in two LFs keeps one, inner CR LF kept, `"` `'` backtick `$` backslash kept, an empty file is an empty text, `-` reads the file named `-`; a missing path and a directory raise `ArgumentTypeError` naming the path; a non-UTF-8 file raises "is not UTF-8", its message holding none of the file's bytes; through a parser that `add_text_pair` builds, a missing file and a non-UTF-8 file exit 2, standard error holding `argument <file option>:` and the path; `add_text_pair`: one destination, both given exit 2 "not allowed with", a required group given neither exit 2 naming both; the steward's `read_reason_file` on the same examples | AC-2.2, AC-2.4 to AC-2.6, AC-3.1, AC-3.2, AC-3.4 |
| `test/test_github_api_text_file_properties.py` (new) | the read-back property (Correctness Properties, AC-2.2) over both copies and the steward's reader | AC-2.2 |
| `src/payload/test/github_wrapper_fixtures.py` `CASES`, run by `test_github_wrapper_compat.py` | `c_only` rows for `create-issue`, `update-issue`, `create-pr` (`--title-file`), `approve-pr` (`--body-file`), `merge-pr` (`--commit-message-file`), `checklist` (`--tick-file`, `--untick-file`): an exit-0 row whose writes equal its inline twin's, its file holding a BOM, `"`, `'`, a backtick and `$`; an exit-2 row giving both, no writes; an exit-2 row giving a missing file, no writes. Every existing row unchanged | AC-2.1, AC-2.4, AC-2.5, AC-3.1, UB-1, UB-2 |
| `test/test_github_wrapper_fork_parity.py` | a `ParserAddition` per new file option of a fork verb; a `ParserDeviation` (`exclusive_group`) for each inline option whose group is new or changed, and (`required`, `False`) for `create-issue --title` and `dequeue-pr --reason` | UB-1 |
| `src/payload/test/test_github_api_label.py`, `test_gitlab_api_label.py` | `label create --name-file`, `--description-file` send the file text; both given exit 2, nothing sent; neither of the required `--name` pair exits 2 naming both, no request; the usage block names them | AC-2.1, AC-2.4, AC-2.5 |
| `src/payload/test/test_gitlab_wrapper_compat.py`, `test_gitlab_api_mr.py` | `issue create --title-file --description-file`, `issue comment --body-file`, `mr create --title-file` send the file text; both given, and a missing or non-UTF-8 file, exit 2 with no request, a file refusal's standard error holding `argument <file option>:` and the path (as `test_a_bad_claimer_value_is_a_usage_error` checks); neither of the required pair exits 2 naming both, no request; the inline rows unchanged | AC-2.1, AC-2.4, AC-2.5, AC-3.1, AC-3.2, UB-1 |
| `src/payload/test/test_github_api_call.py`, `test_gitlab_api_call.py`, `test_github_api_call_destructive.py`, `test_gitlab_api_call_destructive.py` | `--raw-field-file` and `--field-file` add members in command-line order among `-f`/`-F`; a non-JSON field file exits 2 naming the name and the path, no content; `--input` with a file member is refused; a destructive or gated record is refused with a file member as with `-f` | AC-2.3, AC-3.3, AC-3.4, UB-1 |
| `src/payload/test/test_merge_steward.py` | `dequeue --reason-file` posts the file text as the reason; both given, and a missing file, exit 2 and nothing is sent, the missing file's standard error holding `argument --reason-file:` and the path; `parse_args` of `dequeue 77`, with neither option, sets `reason` to `--reason`'s default | AC-2.1, AC-2.4, AC-3.1, UB-1 |
| `src/payload/test/test_wrapper_delivery.py` | GitHub `dequeue-pr 77 --reason-file <path>` parses and hands the steward `dequeue 77 --reason-file <path>`; GitLab hands its argv unchanged; GitHub with neither option exits 2; each case is parametrized over the module's `WRAPPERS` and selected by host, as its existing rows are: the module ships with the `steward` group into projects that hold one wrapper | AC-2.1, AC-2.5 |
| `src/payload/test/test_github_api_search_contract.py` | `SEARCH_OPTIONS` and `DEFAULT_READING` gain `--query-file` and `--phrase`; `QUERY` is optional; `search_text` examples (free only, phrases only, free then phrases, order kept); `from_args` refuses both free sources and no source with `ValueError`, and the `no-query` row leaves `REFUSALS`; `searchable_phrase` refuses `"`; the parity test of equivalent fakes also asserts one `query`; the copies stay one text | AC-1.2 to AC-1.4, AC-2.4, AC-2.5, AC-4.1, AC-4.2 |
| `src/payload/test/test_github_api_issue_search.py`, `test_gitlab_api_issue_search.py` | `--phrase` sends `"TEXT"` inside `q` / `search`, its argv holding no `"`; `--query-file` sends the file text; every expected document gains `query`, first, on exit 0 and exit 10; the usage-entry tests name the new options; a `QUERY`-only request is unchanged; `USAGE_REFUSALS` and `REFUSED_ARGVS` gain a no-source argv and `QUERY` with `--query-file <file>`, naming an existing file that holds a searchable query: each exits 2, sends no request, prints nothing on standard output | AC-1.1, AC-1.3, AC-1.5, AC-2.1, AC-2.4, AC-2.5, AC-4.1, AC-4.3, UB-3 |
| `test/test_github_api_issue_search_properties.py` | the phrase properties (Correctness Properties, AC-1.1, AC-1.2, AC-1.4); the driver property's expected document gains `query`, the request's query, first | AC-1.1, AC-1.2, AC-1.4, AC-4.1, UB-3 |
| `test/test_wrapper_verb_instructions.py` | present rows: `wrapper-text.md` holds `--phrase`, `-file`, `file-writing tool`, `Git Bash`, `PowerShell 5.1`, `default terminal profile`, `single quotes`, `\x2F`; each D8 section names its file option or `--phrase` and the citation; both setup prompts install `wrapper-text`; absent rows: `-f description=`, `--description "<body>"`, `--body '<note>'` in every file under `clients/` (a Kiro agent descriptor's `prompt` read from its JSON, as `KiroAgentPromptSection` reads it) and in both setup prompts; the "the same spelling on" rows unchanged | AC-5.1 to AC-5.3, AC-1.5 |
| `test/test_remote_sync_texts.py` | `GITLAB_COMMENT` becomes `issue comment <iid> --body-file` | AC-5.2 |
| `test/forge/forge_issue_search.py`, `test/forge_gitlab/forge_issue_search.py` | the end-to-end case below; `DOCUMENT_KEYS` and the no-hit documents gain `query` | AC-1.1, AC-1.5, AC-2.1, AC-2.2, AC-4.1, AC-4.3 |

The existing guards run on the changed texts unchanged: `test/test_instruction_corpus_budget.py` (and its product copy)
for the text sizes, and `test/test_framework_install_layout.py` `test_layout_matches_setup_prompts`, whose tracked-file
check finds no second source for `.claude/docs/wrapper-text.md` (no `clients/claude/docs/` file carries that name).

## End-to-end check

Scripts: `test/forge/forge_issue_search.py` and `test/forge_gitlab/forge_issue_search.py`. Jobs: `forge`
(`python scripts/run_tests.py --workers 1 test/forge`) and `forge-gitlab` (`python scripts/run_tests.py --workers 1
test/forge_gitlab`) of `.github/workflows/ci.yml`, against the run's ephemeral `sff-test-*` repository and project that
the suites create and delete. No human step.

A new case in each module, `test_quote_bearing_text_and_a_phrase_cross_no_argv`, through the product wrapper as every
case runs it (`ephemeral_repository.wrapper` / `ephemeral_project.wrapper`, an argv list):

1. With `Path.write_bytes`, in the test's temporary directory: a title file holding a BOM, then a title holding `"`,
   `'`, a backtick, `$`, a backslash and `<first> <second> <third>`, three fixed letter-only role words that no other
   role's text holds (each module's role-word rule), in that order, one space apart, then CR LF. GitHub: a body file
   holding a body with the same characters, no BOM and no final line end, because `create-issue --body-file` keeps
   today's reading (UB-2). GitLab: a description file holding a BOM, the body and LF.
2. Create: GitHub `create-issue --title-file <title file> --body-file <body file>`; GitLab `issue create --title-file
   <title file> --description-file <description file>`.
3. Read back: GitHub `get-issue <number>`, GitLab `issue show <iid>`; the `title` equals the title and the `body` /
   `description` the body, character for character (AC-2.1, AC-2.2).
4. Search: `issue search --phrase '<first> <second>'` (the argv element holds the two words and no `"`), through each
   module's bounded wait (`_await_hit` / `_assert_hit`), awaiting the new issue's item hit, `matched` `title_or_body`;
   the document's `query` is the two words enclosed in `"` (AC-1.1, AC-1.5, AC-4.1). Then, in the GitLab module only
   (GitHub does not require a quoted term's words adjacent, D6), with no wait, `issue search --phrase '<first> <third>'`,
   a pair adjacent nowhere in the run, exits 10 printing `{"query": <the pair in quotes>, "hits": [], "cut": []}`,
   where a word search would print the issue (AC-1.1, AC-4.3).
5. The existing exact-document assertions take the new key: `DOCUMENT_KEYS` is `query`, `hits`, `cut`, and the no-hit
   case expects `{"query": <absent word>, "hits": [], "cut": []}` with exit 10 (AC-4.3, UB-3).

## Correctness Properties

- **AC-1.1** Property (Hypothesis, `test/test_github_api_issue_search_properties.py`): for every list of phrases that
  `searchable_phrase` accepts and every optional free query, GitHub's `_item_query` `q` holds each `"P"` and GitLab's
  `search` value holds each `"P"` as a match of the Python spelling of `REGEX_QUOTED_TERM`,
  `(?:\A|(?<= ))"[^"]+"(?= |\Z)`. Examples in both adapter suites.
- **AC-1.2** Same property: the quoted terms appear in the order the phrases were given, one per phrase.
- **AC-1.3** Examples of `search_text`: phrases alone; a free query then phrases.
- **AC-1.4** Property: every text holding `"` is refused by `searchable_phrase`; examples of exit 2 naming `--phrase`
  through both entry scripts, no request sent.
- **AC-1.5** No accepted phrase holds `"`, so no phrase argv element needs one; a Windows PowerShell 5.1
  trailing-backslash merge leaves a `"` in the merged value (report Layer 1, the `'C:\my dir\' 'next'` case), which
  AC-1.4 refuses. Examples: the adapter `--phrase` examples and forge step 4 run argv holding no `"`; the shared text's
  phrase example holds no `"` in its argument (text row).
- **AC-2.1** Examples per row of Requirement 2's table: the request a file option sends equals the request its inline
  twin sends with the same text (golden rows, the GitLab compat rows, `call`, label, steward).
- **AC-2.2** Property (Hypothesis, `test/test_github_api_text_file_properties.py`), on each of the three readers:

  ```python
  @given(text=st.text(alphabet=st.characters(exclude_categories=("Cs",))).filter(
             condition=lambda t: not t.startswith("\ufeff") and not t.endswith("\r")),
         bom=st.sampled_from(elements=["", "\ufeff"]), end=st.sampled_from(elements=["\n", "\r\n"]))
  def test_a_file_reads_back_as_its_text(reader, tmp_path_factory, text, bom, end):
      path = tmp_path_factory.mktemp(basename="text") / "text"  # no function-scoped fixture under @given
      path.write_bytes(data=(bom + text + end).encode(encoding="utf-8"))
      assert reader(text=str(path)) == text
  ```

  A text starting with U+FEFF is read as a BOM and one ending in CR merges with an LF end, so both lie outside the
  domain; examples cover a file with no final line end.
- **AC-2.3** Examples: members in command-line order; a JSON file member's parsed value.
- **AC-2.4, AC-2.5** Examples: both given exit 2 "not allowed with", no request; neither of a required pair exit 2;
  `issue search` with no source, and with `QUERY` and `--query-file`, exit 2.
- **AC-2.6** Examples: a relative path from the working directory; `-` as a file name.
- **AC-3.1 to AC-3.3** Examples: missing path, directory, non-UTF-8 bytes, non-JSON field file, each exit 2 with the
  option and the path on standard error and no request.
- **AC-3.4** Example: each refusal's standard error holds no content sentinel written into the file.
- **AC-4.1 to AC-4.3** Examples on both adapters (exit 0, exit 10); the contract's equivalent-fakes test asserts one
  `query` on both forges.
- **AC-5.1 to AC-5.3** Text rows (`test/test_wrapper_verb_instructions.py`, `test/test_remote_sync_texts.py`).
- **UB-1** The existing golden, compat, `call` and fork-parity rows stay green unchanged; the fork-parity additions and
  deviations name only the new options and the new or changed groups.
- **UB-2** The existing golden rows `body-file`, `body-file-crlf` and `exit-1/body-and-body-file` stay green unchanged.
- **UB-3** The existing search rows stay green with `query` added to their expected documents; a `QUERY`-only request
  is the request of today's rows.

## Security Considerations

External input: a caller-named path and the file's bytes.

- A file option reads a path the caller names, with the caller's own rights: the capability `--body-file` and
  `call --input` already give. No path is expanded (`~`, variables, globs) and symlinks are followed as `Path.read_bytes`
  follows them, as the existing readers do. No size bound is added; `--input` and `--body-file` have none.
- A refusal names the option and the path rendered by `json.dumps`, never content; decode errors are raised `from
  None`. Nothing logs file content.
- Decoding is strict UTF-8; only a leading BOM and one final line end are removed.
- `call`'s file members land in the member list the gates read, so `refuse_gated`, `refuse_destructive` and
  `check_call` judge them as `-f`/`-F` members: a file is no way around the destructive-class gate (issue #79).
- A phrase cannot hold `"`, so it cannot close its own quote. A free query keeps its forge syntax, an unpaired `"` and
  a qualifier included (report F3), and comes from the same caller as the phrase.
- The token path is unchanged: the steward still receives it on standard input; a `--reason-file` path in the
  steward's argv carries no secret.

## Operability

No deployment: the change ships with the next release and its promotion (`prompts/update.txt`). Logging: argparse
errors on standard error; `issue search`'s new refusals are logged by its handler as `refuse_usage`'s are. Rollback:
revert the change; no state or data migrates, and inline callers are unaffected (UB-1). A consumer that reads the search
document by key is unaffected by the added `query`. A text that names a new option and runs against a wrapper or
steward of an earlier release exits 2 before any request: argparse reports `unrecognized arguments`, or first `the
following arguments are required` where the inline option is required there (`create-issue --title`, `dequeue-pr
--reason`, GitLab `issue create --title`). No new option name is an abbreviation that the earlier parser accepts.

## Acceptance Criteria Mapping

| Criterion | Component | Test |
|---|---|---|
| AC-1.1, AC-1.2 | `_search_contract.search_text`, both adapters | `test_github_api_issue_search_properties.py`; both adapter suites; forge case |
| AC-1.3 | `search_text`, `SearchRequest.from_args` | `test_github_api_search_contract.py` |
| AC-1.4 | `searchable_phrase` | `test_github_api_search_contract.py`; properties |
| AC-1.5 | `searchable_phrase`; `wrapper-text.md` | properties; both adapter suites; forge case; `test_wrapper_verb_instructions.py` |
| AC-2.1 | D2 to D5 pairs and members | golden `CASES`; `test_gitlab_wrapper_compat.py`; `test_gitlab_api_mr.py`; label, `call`, steward, delivery suites; forge case |
| AC-2.2 | `read_text_file`, `read_reason_file` | `test_github_api_text_file.py`; `test_github_api_text_file_properties.py`; forge case |
| AC-2.3 | `raw_file_member`, `json_file_member` | both `call` suites |
| AC-2.4, AC-2.5 | `add_text_pair`; `from_args`; `dequeue-pr` group | `test_github_api_text_file.py`; golden; compat; label; contract; delivery |
| AC-2.6 | `read_text_file` | `test_github_api_text_file.py` |
| AC-3.1 to AC-3.4 | `read_text_file`, `json_file_member`, `read_reason_file` | `test_github_api_text_file.py`; golden; compat; `call`; steward |
| AC-4.1 to AC-4.3 | `search_document` | contract and adapter suites; forge case |
| AC-5.1 to AC-5.3 | `wrapper-text.md`; D8 sites; setup prompts | `test_wrapper_verb_instructions.py`; `test_remote_sync_texts.py` |
| UB-1 | every inline option | golden; compat; fork parity; `call` suites |
| UB-2 | `_common.add_body_arguments`, `resolve_body` | golden `body-file` rows |
| UB-3 | `search_document`, adapters | search suites; forge suites |

## Residuals

- Argv-only: label names given to look a label up (report F12; Decision 7); `call --path` and `--query` values, GitLab
  `call --header`, `ci grep` patterns (not free text); `gh` and `glab` `--title` in the intake's external-CLI examples.
- GitHub `--body-file` on its four verbs keeps BOM and traceback behaviour (F10, out of scope); `approve-pr`'s new
  `--body-file` reads by D1, so the two readings differ until F10's fix (report R5).
- `_steward_arguments` still re-splits a dash-led `--reason` value or `--reason-file` path (F8, out of scope).
- No CI job runs Windows PowerShell 5.1: a Windows-only test needs a platform skip, which `tests-must-not-fail.md` bars.
- The filing hook is unchanged (out of scope): it reads only the exact `--description-file` spelling, so an abbreviated
  later spelling decides for argparse and not for the gate, as GitHub `--body-fil` does today.
- Kiro is unchanged (out of scope): `executePwsh` gating (F17); the intake agent's `fs_write` pre-approval covers only
  `.kiro/agent-state/issue-intake-agent/**` (kiro.dev/docs/reference/built-in-tools/), so its D8 `tmp/` write prompts.

## Decisions needed

None open: items 1 to 9 below are settled as recommended (DL-005 to DL-013).

1. **File-option names.** Recommended: `--<name>-file PATH` beside each inline `--<name>` on both wrappers
   (`--title-file`, `--body-file`, `--description-file`, `--commit-message-file`, `--tick-file`, `--untick-file`,
   `--name-file`, `--reason-file`, `--query-file`). It is R2's shape and the spelling GitHub's `--body-file` and `glab`'s
   `--description-file` already use, which the filing gate already reads. Alternative: one generic `--text-file
   NAME=PATH`, which no handler reads today.
2. **Both inline and file given.** Recommended: exit 2 for every new pair, through one argparse mutually exclusive
   group per pair (D1); the existing GitHub `--body` / `--body-file` pair keeps exit 1 (UB-2), and `approve-pr`'s new
   `--body-file` reads by D1. Alternative: a handler refusal with exit 1 everywhere, matching `resolve_body`, which
   reads credentials first.
3. **`call`'s file twin.** Recommended: `--raw-field-file NAME=PATH` (text) and `--field-file NAME=PATH` (JSON),
   appending to the destination `-f` and `-F` share, so every gate judges them; GitLab's multipart `--file NAME=PATH`
   stays a separate option. Alternative: `-f` only, leaving `-F` JSON strings, which always hold `"`, argv-only.
4. **`QUERY` with `--phrase`.** Recommended: `QUERY` optional (`nargs="?"`); at least one of `QUERY`, `--query-file`,
   `--phrase`; `QUERY` with `--query-file` exits 2; both checks in `SearchRequest.from_args`, refused by the handler's
   existing `try`. Alternative: `QUERY` required, which makes a phrase-only search impossible.
5. **The echo.** Recommended: the key `query`, first in the document, holding the search text the contract composed
   (free query, then the quoted phrases); written by `search_document`, so both forges print one value by construction
   and the equivalent-fakes test asserts it. Alternative: the forge's full request (`q` with `repo:`), which differs
   per forge.
6. **Where the paragraph lives.** Recommended: `clients/common/docs/wrapper-text.md`, installed by the existing
   `clients/common/docs/` layout rows and added to both setup prompts' copy lists, cited as `.claude/docs/` and
   `.kiro/docs/wrapper-text.md`. Alternative: a rule file, which would load into every session.
7. **Label references.** Recommended: label names given to look a label up (`--labels`, `--label`, search `--label`)
   are not free text and get no file option; `label create --name` does. A `"` in a label name has no GitHub search
   spelling (F12), and a `--labels-file` would make ambiguous the `list-issues --label` abbreviation that
   `clients/kiro/agents/issue-intake-agent.json` uses and a golden `CASES` row pins. Alternative: file options for
   them too, at that cost.
8. **Final line end.** Recommended: the reader drops one final CR LF or LF, so a title, a needle or a reason written
   with a trailing line end matches what an inline value would send. Alternative: keep every byte, as the existing
   `--body-file` does.
9. **Where the reader lives.** Recommended: a byte-identical `text_file.py` in each package, pinned by an identity
   test, and the steward's own `read_reason_file`, as `comment_marker.py` and `COMMENT_MARKER` are shared. Alternative:
   one top-level `scripts/text_file.py` with its own layout row, which both packages and the steward import.

## User Prompts

> We need to have the ability to pass str parameters to our wrapper scripts and it is a common weakness that quotes in these str items are improperly handled.

> File the issues only

> /auto-work
