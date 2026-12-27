# Review: quotes in string parameters of the forge wrappers (2026-12-27)

## The question

> Review the entire design for this issue: We need to have the ability to pass str parameters to our wrapper scripts
> and it is a common weakness that quotes in these str items are improperly handled.

"This issue" is #159 (*Name the comment when a quoted issue search matches only a comment*), filed 2026-12-26 and
closed the same day by PR #163 (`61eaf5f`, spec `.claude/specs/issue-159-quoted-search-comment-hit/`). The review
covers #159's design as merged and, beyond it, every layer a string with a quote passes through on its way from an
agent or an operator to the forge:

1. the caller's shell, which turns a command line into the process's argv;
2. `argparse`, which turns argv into values;
3. the wrapper, which encodes each value into a URL path, a query string, a JSON body or a forge query;
4. the forge, which reads its query language;
5. the hooks, which parse the command text of a wrapper call before it runs;
6. the instruction texts, which tell agents how to write the call.

Read-only throughout: no code changed, no issue filed. Every probe ran under `tmp/` and is deleted.

## Verdict

#159 is correct for the shells that deliver quotes intact. Claude Code's Bash tool (Git Bash) and cmd do. The weakness
the question names is real, but it is not in #159's code, and not in the wrappers' URL and JSON encoding, which is
sound. It sits in three places the design does not reach:

- **Windows PowerShell 5.1 corrupts every argument holding a `"`.** It drops the quotes, splits one argument in two,
  merges two into one, or drops an empty argument. A phrase search silently becomes a word search there.
- **Much free text can only travel through argv.** The GitLab wrapper reads no text from a file at all, and several
  GitHub verbs take a title, message or text inline only. Each such value meets the first bullet.
- **`QUERY` is forge syntax, not text.** A qualifier inside it changes the search; a `repo:` qualifier prints another
  repository's issues as hits, or fails the verb.

The design fix is to keep quote-bearing text off the command line:

- a phrase option, so no caller types forge quotes (R1);
- a file channel for every free text (R2).

That removes the shell layer from the problem instead of documenting it per shell.

Ranked by consequence. "Measured" means run on this host; "read" means established from the code only.

| # | Finding | Consequence | Layer | Evidence |
|---|---|---|---|---|
| F1 | Windows PowerShell 5.1 drops, splits and merges arguments holding `"`, and drops empty ones | silent: a phrase search runs as a word search; a quoted title or body loses its quotes | shell | measured (Layer 1); Microsoft `about_Parsing` |
| F2 | Much free text has no file channel: on GitLab none at all; on GitHub titles, `approve-pr --body`, `merge-pr --commit-message`, label descriptions, checklist text, `dequeue-pr --reason`, the search `QUERY` | every such value is exposed to F1 and to shell expansion (`$`, backticks, newlines) | wrapper | read: `gitlab_api/` has no file option; GitHub's `_common.add_body_arguments` serves four verbs |
| F3 | A `repo:` (any qualifier) in `QUERY` widens a GitHub search; a foreign comment match makes the verb exit 1 | another repository's issues printed as this backlog's hits, or no answer | wrapper, forge | measured (Layer 4) |
| F4 | `update-issue --labels ""` sends `labels: []` | silent destructive write: every label of the issue removed | wrapper | read: `issues.py` `args.labels is not None` |
| F5 | The search document does not echo the query it sent | a caller cannot see that its quotes were lost | contract | `_search_contract.py` `search_document` (D8): `hits`, `cut` only |
| F6 | #159's forge case may pass without exercising the fix | the end-to-end check is not proof of #159 | tests | `verify/verify-01.md` "Forge case"; DL-004 |
| F7 | No test passes a quote through a shell; the forge suite calls the wrapper by argv list | F1 and F2 cannot be caught by the suite | tests | `test/forge/ephemeral.py` `subprocess.run(args=[...])` |
| F8 | `dequeue-pr --reason=-x` parses, then `_steward_arguments` re-splits it as `--reason -x`, and the steward refuses it | a valid reason refused (exit 2) | wrapper | measured by the inventory; `github_wrapper.py` `_steward_arguments` |
| F9 | A dash-led value with no space is read as an option, on both wrappers; `--` and `--opt=value` work but are documented nowhere | loud (exit 2), with a misleading "required: QUERY" | argparse | measured (Layer 2) |
| F10 | `--body-file`: a missing file or bad UTF-8 is a traceback (only `GitHubAPIError` is caught); a BOM is posted as U+FEFF | loud, but not a clean refusal | wrapper | read: `_common.resolve_body`, `github_wrapper._run_command` |
| F11 | #159 reads every comment of every unattributed item on a page before `--limit` stops the read | up to 100 extra REST reads per page | wrapper | read: `GitHubSearchForge._page_hits`, `_item_hits` |
| F12 | `label:"NAME"` has no spelling for a NAME holding `"`; a comma splits a label name in `--labels` | a silent no-hit (exit 10), never a false hit; a comma-named label becomes two (whether GitHub allows a comma in a label name is not verified here) | wrapper, forge | measured by the inventory; `_item_query`, `claim._split_label_names` |
| F13 | `list-issues` prints a raw title in a fixed-column line | a title holding a newline forges a line for a line-parsing caller | wrapper | measured by the inventory; `issues._issue_line` |

Side finding, not about quotes: the GitHub wrapper refuses every repository whose name holds a `.`
(`GITHUB_REPOSITORY_PATTERN` takes the name as `[^/.]+`), so `github.com/o/my.repo` exits 2 on every verb.

The hooks and the instruction texts (Layers 5 and 6), same ranking:

| # | Finding | Consequence | Layer | Evidence |
|---|---|---|---|---|
| F14 | The texts put free text inline in double quotes or with no quoting rule (`glab issue create ... --description "<body>"`; `call ... -f description=<body>`) | silent: in Git Bash a Markdown body's backticks run as commands and `$NAME` expands; `\n` stays literal | texts | measured by the gate/text review; `issue-intake-agent.md` GLAB_CLI, `issue-work-orchestrator.md`, `work-issue.md`, `close-session.md` |
| F15 | The filing gate fires on quoted text: `CREATE_RE` runs on the raw command | false block (exit 2): `issue search "issue create"`, a comment saying "the create-issue call failed", a commit message naming the verb | hooks | measured by the gate/text review; `gate_filing.py` `CREATE_RE`, `run` |
| F16 | The filing gate fails open on any backtick or `$` anywhere in the command, exempts a command that starts with `echo`/`printf`/`grep`, takes the provenance lines from anywhere in the command, and resolves a relative `--body-file` ignoring a `cd` | the provenance check is inert for an inline Markdown body, and can be passed by a title or a chained command | hooks | measured by the gate/text review; `gate_filing.py` `INDIRECT_RE`, `TEXT_TOOL_RE`, `haystack` |
| F17 | Kiro agents hold `executePwsh`, but their `preToolUse` matcher is `execute_bash` only | a PowerShell wrapper call reaches no gate at all, in the one shell that corrupts quotes (F1) | hooks | read: `clients/kiro/agents/issue-intake-agent.json` `tools`, `hooks`; a declared residual in `prompts/setup-kiro.txt` |
| F18 | No text says how to search an exact phrase, how to quote for PowerShell, or which shell Kiro's `execute_bash` is on Windows; "the same spelling on both wrappers" (product-management, intake) reads as the same matching | phrase searches silently run as word searches; one `QUERY` means two things | texts | grep of `clients/`: every example is `issue search "<terms>"` |
| F19 | The quote masks (`mask_quotes`, `hooklib.strip_quoted`) do not know `\"`; claim-before-worktree reads `git worktree add` and `issue-N` from the raw text; spec-tdd-gate's fallback reads a PowerShell `` `" `` as an unbalanced quote | false blocks for bodies that quote commands; the merge-steward gate is bypassable by a contrived `\"` shape (steward mode only) | hooks | measured by the gate/text review (regex level for claim-before-worktree) |
| F20 | A GitLab note holding an apostrophe has no documented path: the texts say `--body '<note>'`, "holding no `'`", and GitLab has no file option (F2) | the agent must improvise the quoting | texts | `issue-work-orchestrator.md`, `work-issue.md` (sibling-merge note) |

F15 to F17 and F19 are process machinery. `issue-filing-discipline.md` admits a gate gap as an issue only with measured
damage. F15 has it: the gate/text review measured the false blocks (exit 2), and a ledger row for the commit-message
case has been open since 2026-11. F16, F17 and F19 have no incident and belong in the findings ledger unless one
occurs.

## Layer 1 — the shell

Probe: `tmp/argv_echo.py` printed `json.dumps(sys.argv[1:])`, called from each shell on this host (Windows 11,
`venv\Scripts\python.exe`). `pwsh` (PowerShell 7) is not installed here, so its row is from Microsoft's documentation,
not measured.

| Typed in the shell | Git Bash (Claude Code's Bash tool) | cmd (`.cmd` file, `\"` escapes) | Windows PowerShell 5.1.22621 |
|---|---|---|---|
| `'"a b"'` (a phrase) | `"a b"` | `"a b"` | **`a b`**: quotes dropped |
| `'say "hi" now'` | `say "hi" now` | `say "hi" now` | **`say hi now`** |
| `-f 'title=say "hi"'` | — | — | **`title=say hi`** |
| `'a "b c" d'` (one argument) | — | — | **two arguments: `a b`, `c d`** |
| `'C:\my dir\' 'next'` (two arguments) | — | — | **one argument: `C:\my dir" next`** |
| `'\"a b\"'` (the usual 5.1 workaround) | — | — | **two arguments: `"a`, `b"`** |
| `'{"k": "v w"}'` (a `-F` JSON value) | — | — | **two arguments: `{k: v`, `w}`** (gate/text review) |
| `''` (empty) | `""` kept | — | **argument dropped** |
| `'a\"b'` | `a\"b` | — | `a"b`: backslash consumed |
| `--% "a b" "c"` (stop-parsing) | — | — | `a b`, `c` |

What this means:

- **Git Bash and cmd deliver what was typed.** #159's reproduction (`issue search '"Deferral recorded at design
  time"'`) reached GitHub with its quotes: quoted, it found 1 item; unquoted, 3 (2026-12-21 probe).
- **Windows PowerShell 5.1 does not.** Microsoft documents this (`about_Parsing`, "Passing arguments that contain quote
  characters"): PowerShell 7.3 changed how the command line is built for native commands, and the change "is a
  breaking change from the Windows PowerShell 5.1 behavior". On 7.3+ `$PSNativeCommandArgumentPassing` defaults to
  `Windows`, which preserves embedded quotes and empty strings for `python.exe`, but still uses the legacy passing for
  `cmd.exe` and for `.bat`/`.cmd` files.
- **Who runs Windows PowerShell 5.1 here:**
  - Kiro agents on Windows: `prompts/setup-kiro.txt` writes the agents' commands in PowerShell syntax
    (`& venv\Scripts\Activate.ps1 ; python ...`), and 5.1 is the only PowerShell on this host.
  - Operators: the desktop app's Run button types into PowerShell.

  Claude Code agents are not exposed: their Bash tool is Git Bash.
- **The worst cases are silent.** A dropped phrase quote gives exit 0 with hits for the words. A split argument is loud
  only when argparse has no slot for the extra argument. `ci grep PATTERN [RUN_ID ...]` has one: the split-off half
  becomes a run id, and only its type check refuses it.

## Layer 2 — argparse

Measured with the installed wrapper (v2026.12.26):

- `issue search "-crash"`: `error: the following arguments are required: QUERY`, exit 2. The leading `-` makes
  argparse read it as an option.
- `issue search "crash" --label "-wip"`: `argument --label: expected one argument`, exit 2.
- `issue search "-label:bug crash"`: accepted, because argparse reads a dash-led value holding a space as positional.
  GitHub then applied `-label:bug` as an exclusion.
- `issue search --kind commit -- "-crash"`: accepted (`--`), sent, exit 10. GitHub reads a leading `-` as negation, so
  a literal leading hyphen cannot be searched for on GitHub at all.

Every argparse failure here is loud, so F9 is low. The one silent effect is forge-side (Layer 4).

## Layer 3 — the wrapper's encoding

Both transports encode correctly for the URL:

- GitHub `transport.py` builds the query with `urlencode`; GitLab `transport.py` with `urlencode(..., quote_via=quote)`.
- Path parameters go through `registry.expand`, which calls `quote(..., safe=...)` per segment on GitHub and with
  `safe=""` on GitLab (the GitLab registry docstring explains why the default `safe="/"` is wrong).

A `"` in a value therefore reaches the forge as `%22`, unchanged. The inventory measured each encoder: path
`a/b"#?% x` gives `a%2Fb%22%23%3F%25%20x`; query values give `%22`, `%2B`, `%26`, `%3D`, `%23`; JSON bodies use
`json.dumps`; GitLab multipart names escape `"`, CR and LF; `--header` refuses CR, LF and NUL.

`-f NAME=TEXT` / `-F NAME=JSON` split at the first `=`. `-f` always sends a string, and `-F` is strict `json.loads`,
with no `@file` and none of `gh`'s type guessing. So `-f q=a=b` sends `a=b`, `-f x=true` sends the string `"true"`,
and `-F x=hello` exits 2. That is sound.

Every value that goes wrong is built or reshaped by hand before it is sent:

- **The GitHub search `q`**, built by string concatenation (`_item_query`):
  - `QUERY` is inserted as written (F3).
  - `label:"<NAME>"` wraps NAME in quotes with no escaping (F12).
  - `author:<LOGIN>` and `created:` are appended.

  The local re-check (`Filters.admits`: label casefolded, author, date) means an injected label or author can never
  admit a wrong item; it can only lose right ones. `QUERY` gets no such re-check. GitLab sends the stripped `QUERY` as
  `search` to `projects/:id/search`. That endpoint is scoped to the project, so no qualifier can widen it.
- **Label lists:** `--labels` is split at `,` (F12), and an empty value is an empty list (F4).
- **The steward hand-off:** `_steward_arguments` rebuilds an argv from parsed values (F8). The fix is one line: send
  `f"--reason={args.reason}"`.
- **Text output:** `list-issues` interpolates the title into a fixed-column line (F13). `issue list` prints JSON, the
  safe form.

The free-text inputs with no file channel (F2):

- **GitHub:**
  - `--title` of `create-issue`, `update-issue` and `create-pr`
  - `approve-pr --body`
  - `merge-pr --commit-message`
  - `label create --name/--description`
  - `checklist --tick/--untick`
  - `dequeue-pr --reason`
  - `issue search` `QUERY`
  - `call -f/-F`; `--input` takes only a non-JSON body

  `--body-file` exists for `comment-issue`, `create-issue`, `update-issue` and `create-pr` only.
- **GitLab:** no verb reads text from a file. `issue create --description`, `issue comment --body`,
  `label create --description` and `mr create --title` are inline only, and `mr create` has no description option.

## Layer 4 — the forges' query languages

- **GitHub.** "If your search query contains whitespace, you will need to surround it with quotation marks"; a leading
  hyphen excludes; `NOT` works on string keywords; at most 256 characters "not including operators or qualifiers" and
  at most five `AND`/`OR`/`NOT` (docs.github.com, "Understanding the search syntax"; REST "Search"). No page documents
  an escape for a literal `"` inside a quoted value. The REST search endpoint also takes `advanced_search` and
  `search_type` (`semantic`, `hybrid`). The wrapper sends neither, and its record allows both
  (`github_api/families/search.py`). GraphQL's `LexicalFallbackReason` has a `QUOTED_TEXT` value
  (`docs/api-reference/github/graphql/enums.md`): GitHub falls back to lexical search for quoted text.
- **GitLab.** The user docs do not say whether basic search honours quotes. GitLab's source answers it:
  - `lib/gitlab/sql/pattern.rb`: `REGEX_QUOTED_TERM = /(?<=\A| )"[^"]+"(?= |\z)/` takes a quoted run bounded by
    spaces or the ends as one term. The other words split on white space. Terms shorter than
    `MIN_CHARS_FOR_PARTIAL_MATCHING = 3` are dropped unless quoted, and the terms are matched as `%term%` substrings,
    all of them required.
  - `app/models/concerns/pg_full_text_searchable.rb`: the full-text path builds a `to_tsquery` from the same
    `split_query_to_search_terms`. Words are joined with `&` and prefix-matched (`:*`); a term holding white space is
    joined with `<->`, a phrase.

  So `"a b"` is a phrase on both forges, but only when the quote sits at a word boundary. Which path each scope of
  `projects/:id/search` takes is not established here.
- **Consequence for the contract.** One `QUERY` is two languages. A GitHub qualifier (`repo:`, `is:`, `label:`) is
  live on GitHub and plain words on GitLab; a two-letter word is searched on GitHub and dropped by GitLab's fuzzy path.

### F3 measured

- `issue search "asyncio timeout in:title repo:python/cpython" --kind issue --limit 2`: exit 0. It printed cpython
  issues 134471 and 164074 as hits, `matched` `title_or_body`; only their `url` shows the repository.
- `issue search "asyncio timeout repo:python/cpython" --kind issue --limit 3`: exit 1, nothing printed. The error was
  `GET .../repos/Bestehorn/SoftwareFactoryFramework/issues/comments/5512890819 failed: HTTP 404`: `complete` read a
  cpython comment's id from this repository.

The #84 design names this as a residual ("a qualifier in QUERY ... can widen the search"). The crash path was not
foreseen. A dedupe that copies text holding `repo:`, `org:` or `user:` into a search would hit it. Nothing checks an
answered item's `repository_url`.

## #159 as merged

#159 took option (a): it reads the item's comments when a text match's `object_type` is null and keys the phrase on
its letters and digits. It holds up:

- **The diagnosis is right.** The quotes reached GitHub, and GitHub's text match for a comment-only phrase names no
  object (the probe in the issue's comment; DL-002).
- **It degrades safely.** No holder keeps the item hit (UB-3); a changed answer shape falls back to #84's behaviour; a
  failed comment read exits 1 with nothing printed (UB-2).
- **It kept the shared contract unchanged** (AC-3), so GitLab needed nothing (DL-003).

What it leaves open:

- **It keys on an undocumented shape.** GitHub's schema allows a null `object_type` but gives it no meaning (its own
  Residuals). No test can pin GitHub to it. The forge case is the only tripwire, and it is not one (next bullet).
- **The forge case may not exercise the fix (F6).** The spec author found the null shape only for phrases of five to
  eight words (DL-004); the forge phrase has two. If GitHub answers that phrase with an `IssueComment` match, the code
  from before the fix passes the case too (`verify-01.md`, "Forge case": "the base code passes too"). The unit rows
  carry the red; the end-to-end check proves only that nothing broke.
- **It costs reads before the limit (F11).** `_page_hits` builds the hits of every admitted item on a page, up to 100.
  Each item with an unattributed match reads all its comment pages, even when `--limit 30` stops after the first 30
  hits. Its Residuals name the cost "printed or not"; they do not name the per-page amplification.
- **Its key admits false holders.** Text reduced to letters and digits matches across punctuation and word boundaries
  (`a-b c` holds `abc`). This is a stated residual; it costs only a spurious comment hit.
- **It cannot see the shell layer.** On Windows PowerShell 5.1 the quotes never arrive, GitHub answers a word search,
  and the #159 path is never taken. #159 is not wrong about this; it is the case its design does not reach.

## Layer 5 — the hooks

The gates read a wrapper call as the text of the command, before any shell has parsed it. Two techniques are in use,
and each has its own quote blind spot.

- **Regexes on the raw text.** They see inside quotes, so a body that *mentions* a command is judged as if it ran it.
  - The filing gate's `CREATE_RE` (F15) does this deliberately (its test `quoted-create-word`), so that
    `bash -c "... create-issue ..."` is still caught. The price is that searching the words "issue create" with
    `issue search` is refused. No file route exists for `QUERY` to sidestep it.
  - claim-before-worktree reads the first `issue-N` anywhere (F19).
- **`shlex` tokens or quote masks.** They are POSIX-only.
  - `shlex` raises on a PowerShell `` `" `` escape. spec-tdd-gate's fallback then misreads the command, and the filing
    gate fails closed for an inline body and open for a quoted `--body-file` (documented and tested, so intended).
  - `mask_quotes` and `strip_quoted` do not know `\"`, so an escaped quote inside a double-quoted body ends the mask
    early (F19).

The filing gate's open failures (F16) all share one cause: the provenance check reads the command, not the body.

- `INDIRECT_RE` is matched against the whole command after the body file was already read, so a backtick in the title
  waives the check.
- The haystack is the whole command plus the file, so provenance lines in a title or a chained command count.
- The body-file path is resolved against the hook's directory and the project, so a preceding `cd` is ignored.

**Kiro's PowerShell route is ungated (F17).** Every command gate is registered for `execute_bash` only, while the Kiro
agents also hold `executePwsh`.

Gates that judge no command (`gate_toolchain_paths.py`, Write/Edit only) are unaffected. no-env-vars blocks a body
that quotes `export NAME=` by design, and names the Write tool plus a body file as the way out. That way out does not
exist on GitLab (F2).

## Layer 6 — the instruction texts

- **Inline bodies in double quotes (F14).** The intake agent's GLAB_CLI fallback writes
  `--description "<body>"`, and the orchestrator, `work-issue.md` and `close-session.md` write
  `-f description=<body>` with no quoting rule. In Git Bash a double-quoted Markdown body runs its backtick spans as
  commands and expands `$NAME`, silently. The gate/text review measured `` `echo INJECTED` `` arriving as `INJECTED`.
  `"a\nb"` stays one line holding a literal `\n`, and the filing gate accepts it.
- **The one explicit quoting rule is GitLab-only and incomplete (F20):** single quotes, "the note holding no `'`".
- **Phrases, PowerShell and Kiro's shell are not mentioned anywhere (F18).** Every search example is
  `issue search "<terms>"`; the shell removes those quotes, so a phrase needs `'"two words"'`, which no text says.
  - "The same spelling on the GitHub and the GitLab wrapper" (product-management, intake) is true of the verb and
    misleading about the matching (Layer 4). That sentence was added on 2026-12-21 by this review's author.
  - The Kiro texts say single quotes make "the `execute_bash` shell expand nothing", without naming that shell. The
    same agents hold `executePwsh`.
- **`ci grep <pattern>`** is a Python regex positional that the texts never say to single-quote: `|`, `*` and `$` are
  shell syntax.
- **The Claude and Kiro twins agree** apart from quoting style, for example Kiro double-quotes `mr create --title
  "..."`.

## Recommendations

Ranked by what they remove. R1 and R2 are the design answer to the question, and R3 is the one correctness fix it
turned up; R4 to R10 follow from them or are local.

- **R1 — Make the phrase a wrapper concept, so no caller types a forge quote.**
  - Shape: `issue search` takes `--phrase TEXT`, repeatable, beside (or instead of) a free `QUERY`. The adapter writes
    the quotes itself: GitHub `"TEXT"`; GitLab `"TEXT"` as a space-bounded term, which `REGEX_QUOTED_TERM` reads as one.
  - Refusals: a `--phrase` holding `"` exits 2, because no forge documents an escape.
  - Why this and not shell guidance: the quote no longer crosses argv, so Windows PowerShell 5.1, cmd, Git Bash and
    Kiro all deliver the same value. Per-shell escaping rules would have to be right in every text, every time.
  - Cost: a contract change (`_search_contract.py` in both packages), so tier M.
- **R2 — Every free-text input gets a file channel, and the texts name it as the way to pass text holding a quote
  (F2).**
  - Shape: one shared shape on both wrappers, `--<name>-file PATH` beside `--<name>`, read as UTF-8 with the BOM
    stripped (`utf-8-sig`). The two are mutually exclusive. A missing or undecodable file exits 2 with a message, not a
    traceback (F10).
  - Scope: the GitLab bodies first, which have none today; then the GitHub titles and messages F2 lists.
  - Why: a file is immune to every shell.
- **R3 — Check the repository of every answered item (F3).**
  - Drop, or refuse with exit 2, an item whose `repository_url` is not `repos/<owner>/<repo>`. Alternatively, refuse a
    `QUERY` holding `repo:`, `org:` or `user:`.
  - This removes both the foreign hits and the 404 crash.
  - It is localized to `_issue_search.py` plus one test row: small and clear (`issue-filing-discipline.md` branch 2).
- **R4 — Echo the query sent (F5).** Add the `q` sent to the document, or a `query` field holding `QUERY` as received.
  An agent in Windows PowerShell 5.1 then sees `a b` where it typed `"a b"`. This is a contract change, so it bundles
  with R1.
- **R5 — Close the small, clear defects directly** (`issue-filing-discipline.md` branch 2): each is a few lines in one
  function, with one test row.
  - F4: refuse an empty `--labels` on `update-issue`; `label-remove` is the way to remove labels.
  - F8: send `--reason=<text>` as one token.
  - F10: `utf-8-sig`, and a clean exit 2 for a missing or undecodable file.
  - F13: name `issue list` as the parseable form, or escape control characters in the line.
- **R6 — Bound #159's reads by the limit (F11).** Build an item's hits lazily, so no `issues/list-comments` read is
  sent for an item past `--limit`. This is local to `GitHubSearchForge`.
- **R7 — Make the forge case falsifiable (F6).** Seed a comment phrase of five to eight words that A's title and body
  do not hold, and assert that the answer's text match was unattributed, so the case fails if GitHub stops answering
  that shape.
- **R8 — Refuse what has no spelling (F9, F12).**
  - Exit 2 for a `--label` holding `"`.
  - Name `--opt=-value` and `--` in `--help` for dash-led values.
  - Treat a comma in a label name as a known limit of `--labels`, or take repeated `--label` options.
- **R9 — One quoting paragraph in the texts, written once in `clients/common/` and cited (F14, F18, F20):**
  - text holding a quote, a backtick, `$` or a newline goes to a file (Write tool, then the file option);
  - a phrase goes through `--phrase` (R1; until then `'"two words"'` in Git Bash, and no phrase search from Windows
    PowerShell 5.1);
  - a regex goes in single quotes;
  - Kiro's shell is named.

  Replace the GLAB_CLI and `-f description=<body>` examples with file-based ones once R2 gives GitLab a file option.
- **R10 — Judge the wrapper call, not the command text (F15, F16).** The filing gate should read:
  - the create verb only as an argv word of a wrapper or `gh`/`glab` call;
  - the provenance only from the body argument or the body file, resolved after a leading `cd`;
  - the indirection test only on that body.

  This fixes the false block (F15, which has measured damage) and the open failures (F16) together. Register the Kiro
  command gates for `executePwsh` too (F17).

## Routing

Per `issue-filing-discipline.md`. On 2026-12-27 the operator chose to file the issues only ("File the issues only"). The
two issue rows are filed; the direct fixes and the ledger rows are not done.

- #187, *Let free text holding quotes reach both forge wrappers intact from any shell*: the DESIGN-OPTIONS row.
- #188, *Make the filing gate judge the create call's body, not the command text*: the false-block row. Its intake run
  hit the false block itself, when the gate refused `memory_compile.py search create-issue`.

| Route | Findings | Why |
|---|---|---|
| fix directly (branch 2) | F3 via R3; F4, F8, F10, F13 via R5 | localized, a few lines each, no design choice, one test row each |
| one issue, DESIGN-OPTIONS | F1, F2, F5, F18 via R1, R2, R4, R9 | one root cause (quote-bearing text crosses argv), a contract change on both wrappers, tier M |
| one issue, measured false block | F15 and F16 via R10 | a false block measured; the open failures share its cause, so they ride along |
| findings ledger | F6, F7, F11, F12, F17, F19, F20, the `.`-in-name side finding | no incident, or a stated residual; F11 and F6 are #159 follow-ups worth noting |

## Method and evidence

- Shell probes: Git Bash direct; `powershell.exe -NoProfile -File` (5.1.22621.7649); `cmd.exe /c` on a `.cmd` file.
  `pwsh` is absent (`command -v pwsh` found nothing).
- Two read-only inventories ran in parallel, both with no network, no credentials, and scratch files under `tmp/`
  that are now deleted:
  - **The wrapper-input inventory.** It covered every free-text argparse input of both product wrappers, traced to
    its destination, with the encoders and parsers run on crafted values (Python 3.14.2; no 3.9 on this host).
  - **The gate/text review.** It ran each command gate's parsing on crafted command strings and read every
    instruction text in `clients/`, `prompts/` and `docs/`.

  Each finding taken from them was checked against the code before it went in.
- Live read-only wrapper runs against this repository and public `python/cpython`, quoted above; installed release
  v2026.12.26 (`.claude/FRAMEWORK_COMMIT`).
- Code read:
  - `src/payload/scripts/github_api/commands/_issue_search.py` (in full);
  - `gitlab_api/commands/_issue_search.py` (`_search`, the scopes);
  - both `transport.py` and `registry.py` (encoding).
- #159's spec, decision log and verify reports.
- Documentation:
  - docs.github.com "Understanding the search syntax", "Searching issues and pull requests", REST "Search";
  - docs.gitlab.com "Searching in GitLab", "Advanced search";
  - gitlab-org/gitlab `lib/gitlab/sql/pattern.rb`, `app/models/concerns/pg_full_text_searchable.rb` (master,
    2026-12-27);
  - learn.microsoft.com `about_Parsing` (7.6).
