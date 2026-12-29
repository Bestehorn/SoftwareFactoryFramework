# Requirements — issue #187: free text holding quotes reaches both forge wrappers intact from any shell

Tier M (DL-001). Source: issue #187 (AC-1 to AC-5, UB-1 to UB-3); `docs/reports/string-parameter-quoting-review-2026-12-27.md`
F1, F2, F5, F18 and R1, R2, R4, R9. Binding answers: DL-002 (a phrase option beside a free `QUERY`), DL-003 (every
free-text input of both wrappers), DL-004 (the way in is a file; no standard-input channel).

## Overview

Most free text reaches `scripts/github_wrapper.py` and `scripts/gitlab_wrapper.py` only as an argv element, and the
caller's shell builds argv. Windows PowerShell 5.1 drops or splits `"` inside an argument, so a phrase search becomes a
word search and a title or body loses its quotes, with nothing in the output showing it. This change gives every
free-text input a file option, gives `issue search` a phrase option whose argv holds no `"`, makes the search output
show the query, and writes the quoting rule once for both clients.

## Glossary

- **Free-text input**: a value a caller writes in its own words that a wrapper sends to the forge or matches against
  forge text: the inputs the table of Requirement 2 lists. Not free text: a label name given to look a label up
  (`--labels`, `--label`), a branch, a login, a number, a vocabulary value, a time, a run id, a `call --path` or
  `--query` value, a `ci grep` pattern.
- **Inline option**: the option that carries a free-text input as an argv element (`--title`, `-f NAME=TEXT`, `QUERY`).
- **File option**: the option beside an inline option that names a file holding the text (`--title-file PATH`).
- **Text of a file**: the file's bytes decoded as UTF-8, with a leading byte-order mark removed and one final line end
  (CR LF or LF) removed.
- **Phrase**: the value of one `--phrase`, outer white space removed.
- **Free query**: `QUERY`, or the text of the `--query-file` file, outer white space removed.
- **Search text**: what `issue search` sends as its query: the free query, then each phrase enclosed in `"`, joined by
  one space.
- **Searchable**: the existing rule `_search_contract.searchable_query` applies to `QUERY`.
- **Shared quoting text**: `clients/common/docs/wrapper-text.md`.

## Requirement 1 — A phrase search needs no `"` in argv

**User story:** As an agent in any shell, I want to search a quoted phrase without typing a forge quote, so that the
forge receives the phrase as one quoted term however my shell treats `"`.

- AC-1.1 WHEN `issue search` is given `--phrase TEXT`, both wrappers SHALL send the phrase enclosed in one pair of `"`
  as one term of the search text: on GitHub inside `q`, on GitLab inside `search`, the term preceded by the start or a
  space and followed by a space or the end.
- AC-1.2 WHEN `--phrase` is given more than once, both wrappers SHALL send every phrase as its own quoted term, in the
  order given.
- AC-1.3 WHEN `--phrase` is given without a free query, both wrappers SHALL search the phrases alone; WHEN it is given
  with one, the search text SHALL be the free query followed by the phrases.
- AC-1.4 IF a phrase holds `"` or is not searchable, THEN both wrappers SHALL exit 2 naming `--phrase`, before any
  request.
- AC-1.5 A phrase search SHALL need no argv element holding `"`, so that Git Bash, cmd and Windows PowerShell 5.1 pass
  the same phrase.

## Requirement 2 — Every free-text input has a way in that does not cross argv

**User story:** As an agent, I want to hand any free text to a wrapper in a file, so that quotes, apostrophes,
backticks, `$`, backslashes and line ends arrive as I wrote them.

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

The GitHub bodies of `create-issue`, `update-issue`, `comment-issue` and `create-pr` keep their existing `--body-file`
(UB-2).

- AC-2.1 For every row of the table, each wrapper the row names SHALL accept the file option and SHALL send the text
  of the file wherever the inline option's value would be sent.
- AC-2.2 The text of a file SHALL keep every character other than a leading byte-order mark and one final line end,
  every `"`, `'`, backtick, `$`, backslash and inner line end included.
- AC-2.3 `--raw-field-file NAME=PATH` SHALL add the member `NAME` holding the text of the file as a string, and
  `--field-file NAME=PATH` the member `NAME` holding that text parsed as JSON, each in command-line order among the
  `-f` and `-F` members.
- AC-2.4 IF an inline option and its file option of a row other than `call` are both given, THEN the wrapper SHALL
  exit 2 naming both, before any request.
- AC-2.5 WHERE an inline option is required today, the wrapper SHALL require exactly one of it and its file option;
  WHERE `QUERY` is not given, `issue search` SHALL require `--query-file` or `--phrase`.
- AC-2.6 A file option SHALL read the path as given, relative to the working directory or absolute; `-` SHALL name a
  file called `-`.

## Requirement 3 — An unreadable file is refused before any request

**User story:** As an agent, I want a wrong path or a wrongly encoded file to stop the call with a clear message, so
that nothing half-read reaches the forge.

- AC-3.1 IF a file option names a path that cannot be read as a file, THEN the wrapper SHALL exit 2 with a message
  naming the option and the path, before any request.
- AC-3.2 IF a file's bytes are not UTF-8, THEN the wrapper SHALL exit 2 with a message naming the option and the
  path, before any request.
- AC-3.3 IF the text of a `--field-file` file is not JSON, THEN the wrapper SHALL exit 2 with a message naming the
  option, `NAME` and the path, before any request.
- AC-3.4 No refusal of AC-3.1 to AC-3.3 SHALL print any part of the file's content.

## Requirement 4 — The search output shows the query received

**User story:** As an agent, I want `issue search` to print the query it searched, so that I see when my shell changed
it.

- AC-4.1 WHEN `issue search` prints its document, the document SHALL hold the key `query` with the search text the
  wrapper built from the arguments it received.
- AC-4.2 The same arguments SHALL print the same `query` on both wrappers.
- AC-4.3 AC-4.1 SHALL hold for a search that exits 0 and for one that exits 10.

## Requirement 5 — One shared quoting text

**User story:** As an agent of either client, I want one place that tells me how to pass text holding quotes and how
to search a phrase, so that no text improvises a quoting rule.

- AC-5.1 The shared quoting text SHALL state that text holding `"`, `'`, a backtick, `$` or a line end is written to a
  file with the file-writing tool and passed with the file option; that a phrase is passed with `--phrase`; that a
  regular expression is passed in single quotes; and which shell runs a command in Claude Code and in Kiro, naming
  that Windows PowerShell 5.1 loses `"` inside an argument.
- AC-5.2 Every client text that shows a wrapper call carrying a title, body, description, note, reason or search
  phrase SHALL show the file option or `--phrase` and SHALL cite the shared quoting text by its installed path; none
  SHALL show an inline body (`-f description=<body>`, `--description "<body>"`, `--body '<note>'`).
- AC-5.3 Both setup prompts SHALL install the shared quoting text beside the other documents of `clients/common/docs/`.

## Unchanged behaviour

- UB-1 Every inline option of the table, and `QUERY`, SHALL CONTINUE TO send the value given as today, with today's
  exit codes; `call --input` and GitLab `call --file` SHALL CONTINUE TO work as today.
- UB-2 GitHub `--body-file` on `create-issue`, `update-issue`, `comment-issue` and `create-pr` SHALL CONTINUE TO read
  and send the file as `_common.resolve_body` does today, and `--body` given with it SHALL CONTINUE TO exit 1.
- UB-3 `issue search` SHALL CONTINUE TO print `hits` and `cut` as today and to exit 0 with a hit, 10 without one, 1 on
  a host failure and 2 on a usage error; a search given `QUERY` alone SHALL CONTINUE TO send today's request.

## Residuals

- Label names given to look a label up (`--labels`, `--label`) stay argv-only (report F12); see design Decisions needed.
- The existing GitHub `--body-file` keeps its BOM and traceback behaviour (F10, out of scope per the issue).
- A dash-led reason re-split by `github_wrapper._steward_arguments` stays as it is (F8, out of scope per the issue).
- `gh` and `glab` themselves take `--title` inline; only their body examples move to a file.
- `scripts/framework_update_issue.py fail --reason` is not a wrapper input and is not changed.

## User Prompts

> We need to have the ability to pass str parameters to our wrapper scripts and it is a common weakness that quotes in these str items are improperly handled.

> File the issues only

> /auto-work
