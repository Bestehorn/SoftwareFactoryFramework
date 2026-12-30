# Wrapper text — how free text reaches a wrapper intact

Installed at `.claude/docs/wrapper-text.md`. On demand, not always loaded: read it before a call of
`scripts/github_wrapper.py` or `scripts/gitlab_wrapper.py` that carries a title, a body, a description, a note, a reason
or a search phrase. Every agent and command text that shows such a call cites it. Why it has this shape:
`docs/reports/string-parameter-quoting-review-2026-12-27.md` in the framework repository.

The caller's shell builds the wrapper's arguments, and the shells differ in what they do to `"`, `'` and `/` inside an
argument (section 4). A file, and a phrase option, keep the text out of the shell's hands.

## 1. Text holding a quote goes in a file

Text holding `"`, `'`, a backtick, `$` or a line end is written with the file-writing tool (Claude Code `Write`, a Kiro
agent's `write`) to a file under the worktree's `tmp/`, never with `echo`, `printf` or a heredoc, and passed with the
file option beside the inline option. The file is read as UTF-8; a byte-order mark and one final line end are dropped,
and every other character is kept. The path is read as given, relative to the working directory or absolute. A file
that cannot be read or is not UTF-8 exits 2 naming the option and the path, and an inline option given with its file
option is refused; nothing is sent either way. Remove the file with the rest of `tmp/` when the task ends.

| Wrapper | Verb | Inline option | File option |
|---|---|---|---|
| GitHub | `create-issue`, `update-issue`, `create-pr` | `--title` | `--title-file` |
| GitHub | `approve-pr` | `--body` | `--body-file` |
| GitHub | `merge-pr` | `--commit-message` | `--commit-message-file` |
| GitHub | `checklist` | `--tick`, `--untick` | `--tick-file`, `--untick-file` |
| both | `label create` | `--name`, `--description` | `--name-file`, `--description-file` |
| both | `dequeue-pr` | `--reason` | `--reason-file` |
| both | `call` | `-f NAME=TEXT`, `-F NAME=JSON` | `--raw-field-file NAME=PATH`, `--field-file NAME=PATH` |
| both | `issue search` | `QUERY` | `--query-file` |
| GitLab | `issue create` | `--title`, `--description` | `--title-file`, `--description-file` |
| GitLab | `issue comment` | `--body` | `--body-file` |
| GitLab | `mr create` | `--title` | `--title-file` |

The GitHub bodies of `create-issue`, `update-issue`, `comment-issue` and `create-pr` take `--body-file` as before.
`--raw-field-file NAME=PATH` adds the member `NAME` holding the file's text as a string, `--field-file NAME=PATH` that
text parsed as JSON, each in command-line order among the `-f` and `-F` members: a GitLab description is written back
with `call plan#update-an-issue --path issue_iid=<iid> --raw-field-file description=<path>`.

## 2. A phrase goes in `--phrase`

`issue search` takes a phrase with `--phrase '<words>'`, repeatable, beside or instead of `QUERY`. The wrapper encloses
each phrase in `"` itself and sends the free query first, then each phrase in the order given, so no argument holds a
`"`: never write one in an argument to search a phrase. A phrase holding `"` exits 2. The search document's `query` is
the text that was searched; read it to see what the shell passed. `QUERY` keeps each forge's own search syntax.

## 3. A regular expression goes in single quotes

`ci grep` takes its pattern in single quotes: `ci grep '<pattern>' <run id>`. A `"` in the pattern is spelled `\x22`,
so the argument holds none.

## 4. Which shell runs the command

- Claude Code on Windows runs its Bash tool in Git Bash, and its PowerShell tool (on by default for claude.ai and
  Console accounts, opt-in on Amazon Bedrock, and the primary shell once enabled) in `pwsh.exe` or else
  `powershell.exe` 5.1 (code.claude.com/docs/en/tools-reference, "PowerShell tool").
- Kiro on Windows runs agent commands "in the shell configured as your default terminal profile": PowerShell, Command
  Prompt, Git Bash or WSL (kiro.dev/docs/ide/chat/terminal/). This framework's Kiro setup writes PowerShell syntax.
- Windows PowerShell 5.1 drops or splits a `"` inside an argument and drops an empty argument (Microsoft
  `about_Parsing`). Sections 1 and 2 are the way around it.
- Git Bash passes both intact, except that it rewrites an argument that looks like a Unix path into a Windows path:
  `'/close-session note'` arrives as `C:/Program Files/Git/close-session note` (msys2.org/docs/filesystem-paths/). A
  phrase holding `/` is therefore written, enclosed in `"`, to a file passed with `--query-file` (section 1), and a `/`
  in a `ci grep` pattern is spelled `\x2F`.
- cmd groups words only inside `"`, passes a `"` written as `\"`, and treats `'` as a plain character, so sections 2
  and 3 use `"` in place of `'` there: `--phrase "<words>"`, `ci grep "<pattern>" <run id>`
  (learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments).
