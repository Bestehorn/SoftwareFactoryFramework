# Best-practice review — design iteration 04 (delta db75907..7ce3178)

No documentation MCP server covering these topics is installed in this session. Sources were official web
documentation, the installed code, and read-only probes run through the venv's Python in Claude Code's Bash tool
(Git Bash), 2026-12-29.

## Iteration-03 findings

- B3 resolved. D8 item 4 now sends a phrase holding `/` through `--query-file`, enclosed in `"`. The `//` spelling
  is gone: no `//` remains in design.md, and the spec directory outside `review/` has no `//` spelling and no
  doubled-slash rule. The msys2.org citation now backs only the path-rewrite statement, which that page documents
  ("all the arguments that look like Unix paths"). The rule sits inside the Git Bash clause, so PowerShell and cmd
  keep `--phrase`. The `\x2F` spelling and the `test_wrapper_verb_instructions.py` present tokens (`\x2F`,
  `Git Bash`, `-file`) are unchanged.

## New defects in the changed text: none

- The file text holding `"a/b c"` reaches each forge as one quoted term. A file holding a BOM, `"a/b c"` and a CR LF
  was read the way D1 reads it (`utf-8-sig`, then one CR LF or LF removed), then put through `searchable_query`'s
  `str.strip`. The result was `"a/b c"`, the same string `search_text(free=None, phrases=["a/b c"])` builds. So the
  document's `query` is the same from every shell, which is what AC-1.5 asks for.
  - GitLab: `search` = `"a/b c"`, and `REGEX_QUOTED_TERM` (run as `(?:\A|(?<= ))"[^"]+"(?= |\Z)`) matches it whole.
    `build_tsquery` in `pg_full_text_searchable.rb` turns a term holding white space into `<->`-joined words and does
    nothing special with `/`. That matches D6's reading.
  - GitHub: `_item_query` builds `q` = `"a/b c" repo:o/r is:issue`. The quoted term is followed by one space, so it
    is a `"`-enclosed term of `q`, as D6 states.
  - `searchable_query` only strips and checks the length, so the `"` and the `/` survive. `searchable_phrase`'s
    refusal of `"` does not apply to the file channel.
- Git Bash keeps every form of a path argument to `--query-file` pointing at the same file. Measured argv:
  - `tmp/q.txt` and `--query-file=tmp/q.txt` arrived unchanged.
  - `'D:\Code Workspace\…\tmp\q.txt'` and `'D:/Code Workspace/…/tmp/q.txt'` arrived unchanged.
  - `'/d/Code Workspace/…/tmp/q.txt'` arrived as `D:/Code Workspace/…/tmp/q.txt`, and `--query-file=/d/x/tmp/q.txt`
    as `--query-file=D:/x/tmp/q.txt`. Those are Windows spellings of the same file, which `Path(text).read_bytes()`
    opens.

  So the only conversion Git Bash applies to the path changes the spelling and keeps the file. A path under the
  worktree's `tmp/` (item 1) never starts with `/` when written relative.

## Findings

None.

## Sources (fetched 2026-12-29)

- https://gitlab.com/gitlab-org/gitlab/-/raw/master/app/models/concerns/pg_full_text_searchable.rb — `build_tsquery`:
  a term matching `/\s/` becomes `search_term.split.map { … }.join(' <-> ')`, and `quote_tsquery_term` escapes only `\`
- https://www.msys2.org/docs/filesystem-paths/ — automatic conversion of arguments that look like Unix paths
- https://docs.python.org/3.9/library/codecs.html — `utf-8-sig` skips an optional BOM on decoding

CLEAN
