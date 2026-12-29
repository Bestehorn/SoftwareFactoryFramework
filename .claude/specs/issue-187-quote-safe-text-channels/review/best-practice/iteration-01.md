# Best-practice review — design iteration 01

Spec `issue-187-quote-safe-text-channels`, `design.md` at 65c1f93. No documentation MCP server covering these topics
was reachable in this session; official web documentation was used, fetched 2026-12-29.

## Findings

### A1 — The Python spelling of REGEX_QUOTED_TERM does not compile
Severity: A
Location: design.md § Correctness Properties, AC-1.1
Defect: `(?<=\A| )"[^"]+"(?= |\Z)` is a variable-width lookbehind (zero-width `\A` or one space), which Python `re` rejects ("The contained pattern must only match strings of some fixed length, meaning that abc or a|b are allowed, but a* and a{3,4} are not", docs.python.org/3.9/library/re.html, `(?<=...)`); the venv's Python raises `re.error: look-behind requires fixed-width pattern` on it.
Material-because: AC-1.1 — the property the design names for it cannot run, so AC-1.1 is untested as designed.
Proposed-edit: replace `` `(?<=\A| )"[^"]+"(?= |\Z)` `` with `` `(?:\A|(?<= ))"[^"]+"(?= |\Z)` `` (it compiles and yields `"a b"` and `"c d"` on `free "a b" "c d"`, measured).

### A2 — The AC-2.2 property uses a deprecated Hypothesis argument
Severity: A
Location: design.md § Correctness Properties, AC-2.2
Defect: `st.characters(blacklist_categories=...)` is one of the arguments Hypothesis marks "deprecated aliases for backwards compatibility" and hides "from documentation and casual inspection" (`hypothesis/strategies/_internal/core.py`, `characters`, the installed release); the documented argument is `exclude_categories` (hypothesis.readthedocs.io, strategies reference, `characters`), which `test/test_gitlab_api_properties.py` already uses.
Material-because: regression — the alias emits no warning (measured), so its removal breaks the AC-2.2 property with no prior notice.
Proposed-edit: replace `blacklist_categories=("Cs",)` with `exclude_categories=("Cs",)`.

### B1 — The shared text's single-quoted forms split in cmd, which item 4 says passes text intact
Severity: B
Location: design.md § D8, items 2, 3 and 4 (AC-1.5, AC-5.1)
Defect: The Microsoft C runtime that splits a cmd-launched program's command line groups words only inside `"`, reads `\"` as a literal `"` and gives `'` no meaning (learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments), so `--phrase 'two words'` reaches Python as `["--phrase", "'two", "words'"]` (measured through `cmd.exe /d /s /c`): the phrase becomes `'two`, `words'` lands in `QUERY`, and the search runs on the wrong text with no error; item 4 nonetheless says "Git Bash and cmd pass them intact", and Command Prompt is one of the Kiro profiles item 4 names.
Material-because: AC-1.5 names cmd among the shells that pass the same phrase, and AC-5.1's shell statement is contradicted (wrong-behaviour).
Proposed-edit: item 4 — replace "Git Bash and cmd pass them intact." with "Git Bash passes them intact; cmd groups words only inside `"`, passes a `"` only written as `\"`, and treats `'` as a plain character, so items 2 and 3 use `"` in place of `'` there."

### C1 — The steward's shared `reason` dest keeps its default only by registration order
Severity: C
Location: design.md § D5, first bullet
Defect: argparse gives a dest the default of the first action registered for it (measured: `--reason-file` added first gives `reason=None`, `--reason` added first gives `'taken out of the queue by its author'`), D5 fixes no order, and no test pins the default text, while a GitLab `dequeue` with neither option still relies on it.
Material-because: regression — D5's "its default unchanged" for `dequeue` without `--reason`.
Proposed-edit: replace "(dest `reason`, `type=read_reason_file`, metavar `PATH`)" with "(dest `reason`, `type=read_reason_file`, metavar `PATH`, `default=argparse.SUPPRESS`, so `--reason`'s default stays the namespace's; docs.python.org/3.9/library/argparse.html, `default`)".

### C2 — "where enabled" understates when Claude Code's PowerShell tool runs
Severity: C
Location: design.md § D8, item 4 (AC-5.1)
Defect: Claude Code's documentation says that on Windows the PowerShell tool is enabled automatically without Git Bash, is "on by default for claude.ai and Console accounts" with Git Bash, is opt-in in Amazon Bedrock, Google Cloud's Agent Platform and Microsoft Foundry sessions, and "When the tool is enabled, Claude treats PowerShell as the primary shell" (code.claude.com/docs/en/tools-reference, "PowerShell tool"); "where enabled" reads as an opt-in exception.
Material-because: AC-5.1 — the shared text must state which shell runs a command; the reader concludes Git Bash is the norm where PowerShell, 5.1 when `pwsh.exe` is absent, is the primary shell.
Proposed-edit: replace "and its PowerShell tool, where enabled, in" with "and its PowerShell tool (on by default for claude.ai and Console accounts, opt-in on Amazon Bedrock, and the primary shell once enabled) in".

## Checked, no finding

argparse mutually exclusive groups (messages, exit 2), `type` callables (only `ArgumentTypeError`, `TypeError`,
`ValueError` handled; `UnicodeDecodeError` is a `ValueError`), `nargs="?"` default, `allow_abbrev` (an exact option
match wins; no shipped caller spells a prefix the new `-file` options make ambiguous), `utf-8-sig` (an optional BOM
skipped) with strict errors; GitLab `split_query_to_search_terms` on both basic-search paths (`fuzzy_arel_match` and
the full-text path); GitHub's quoted-phrase syntax; the REST fields the options feed (unchanged); the Kiro
terminal-profile statement; `about_Parsing` on Windows PowerShell 5.1 versus 7.3+.

## Residuals

- C — `clients/kiro/agents/issue-intake-agent.json` pre-approves `fs_write` only under
  `.kiro/agent-state/issue-intake-agent/**`, and Kiro CLI 2.x `allowedPaths` are the paths written "without
  prompting" (kiro.dev/docs/reference/built-in-tools/), so D8 item 1's `tmp/` file prompts for approval in that agent;
  changing the agent's permissions is outside this text change.

## Sources (fetched 2026-12-29)

- https://docs.python.org/3.9/library/re.html — `(?<=...)`
- https://docs.python.org/3.9/library/argparse.html — `add_mutually_exclusive_group`, `type`, `nargs`, `allow_abbrev`, `default`
- https://docs.python.org/3.9/library/codecs.html — `utf-8-sig`
- https://hypothesis.readthedocs.io/en/latest/reference/strategies.html — `characters`
- https://learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments
- https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_parsing
- https://code.claude.com/docs/en/tools-reference — "PowerShell tool"
- https://kiro.dev/docs/ide/chat/terminal/ and https://kiro.dev/docs/reference/built-in-tools/
- https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/gitlab/sql/pattern.rb — `REGEX_QUOTED_TERM`, `fuzzy_arel_match`
- https://docs.gitlab.com/api/search/ — project search, `search_type=basic`
- https://docs.github.com/en/search-github/getting-started-with-searching-on-github/understanding-the-search-syntax

NOT-CLEAN (2 A, 1 B)
