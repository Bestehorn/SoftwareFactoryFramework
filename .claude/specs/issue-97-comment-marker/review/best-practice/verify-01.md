# Best-practice review — issue #97, VERIFY 01 (implemented diff a90e595..6f9d55d, src test docs)

No documentation MCP server covers GitHub, GitLab, Hypothesis or the Python standard library. The sources below are the
official web documentation, fetched 2026-12-22, the worktree's `docs/api-reference/`, and the installed Hypothesis
6.170.15 (`venv`, the version in `evidence/green/wave-1.txt`).

I found no A, B or C findings. I checked each implemented choice against its source:

- Hidden rendering. GitHub: "You can tell GitHub to hide content from the rendered Markdown by placing the content in
  an HTML comment" ("Basic writing and formatting syntax", § Hiding content with comments). The marker is the text's
  last line, after `SEPARATOR`, so it opens a GFM HTML block of type 2 (`<!--`). The unclosed-fence case is the residual
  iteration 01 recorded; nothing in the code contradicts it.
- Render oracles. GitHub `markdown/render` takes `text`, `mode` (`markdown` | `gfm`) and `context` ("the repository
  context to use when creating references in `gfm` mode") and answers 200 with a text/html string
  (https://docs.github.com/rest/markdown/markdown; `docs/api-reference/github/rest/markdown.md`). `mode=gfm` and
  `context=<owner>/<name>` match. GitLab `POST /markdown` takes `text` (string, required), `gfm` (boolean, "Default is
  `false`") and `project` (string), needs an `api` or `read_api` token, and answers `{"html": …}`
  (https://docs.gitlab.com/api/markdown/). `-F gfm=true` sends the boolean, and `-f project=<full path>` sends the
  string. Both match `families/plan.py` `plan#render-markdown-content`.
- `html.parser`. `HTMLParser(*, convert_charrefs=True)` decodes character references. The tests call `feed(data)`, then
  `close()`, which processes "all buffered data as if it were followed by an end-of-file mark". The base
  `handle_comment` does nothing, so a comment kept in the rendering gives no data. If a forge escaped the marker as
  text, the decoded data would show `software-factory-framework` and the assertion would fail, which is the intended
  detection (https://docs.python.org/3.9/library/html.parser.html). `handle_data` may deliver one text node in several
  calls, and joining `parts` handles that.
- Quick actions. A quick action "starts with a forward slash (`/`)" on its own line
  (https://docs.gitlab.com/user/project/quick_actions/). The marker line starts with `<!--`. The code composes no quick
  action, so the residual from iterations 02 to 04 still holds as written.
- Comment-write records. GitHub `call --input` is refused for a JSON record (`commands/call.py` `refuse_raw_body`), so
  every comment write reaches `registry.send` as members, which it marks. GitLab
  `create#update-a-merge-request-thread-note` takes `body` or `resolved`. `marked_members` adds no `body` when none was
  given, so a `resolved`-only call stays valid.
- Hypothesis. The signatures used match the strategies reference
  (https://hypothesis.readthedocs.io/en/latest/reference/strategies.html): `characters(*, …, exclude_characters=…)`
  (the current name, not the old `blacklist_characters`), `sampled_from(elements)`, `just(value)`,
  `lists(elements, *, max_size)`, `text(alphabet, *, max_size)`, `tuples(*args)` (positional, as the module comments
  say), `builds(target, /, **kwargs)`, `datetimes(min_value, max_value, *, timezones)` with naive bounds, and
  `SearchStrategy.map(pack)`. `@example` sits under `@given`, and `@settings(deadline=None)` carries its stated reason.
  The test body uses `contextlib.redirect_stdout(new_target)` instead of `capsys`, because of
  `HealthCheck.function_scoped_fixture`: "Function-scoped fixtures run once for the whole function, not once per test
  case" (https://hypothesis.readthedocs.io/en/latest/reference/api.html). Its global `sys.stdout` swap is safe here
  because each xdist worker is a separate single-threaded process.

CLEAN
