# Best-practice review — verify iteration 01 (issue #169, implemented diff)

Scope: `git diff origin/main...HEAD`, the production files `framework_installer/adoption.py`, `git.py`, `lock.py`,
`release.py`, `commands.py`, `cli.py`, `framework_install.py`, `framework_settings.py`, and the git commands the
operator document `templates/docs/framework-adoption.md` names. No documentation server covers git or the Python
standard library; sources are the official pages, fetched 2026-12-31: git-scm.com `git-for-each-ref`, `git-tag`,
`git-ls-tree`, `git-cat-file`; docs.python.org 3.9 `difflib`. Read-only checks ran on this clone with git
2.53.0.windows.2 (object format `sha1`).

No A or B finding. Each choice of the diff matches its documentation:

- `git.CacheGit.release_tags`: `for-each-ref --merged=refs/tags/<tag>^{commit} --format=%(objectname)%09%(refname)
  refs/tags/v*`. The `--merged` option lists only "refs whose tips are reachable from the specified commit", and
  "`%09` [interpolates] to \t (TAB)" (git-for-each-ref, OPTIONS and FIELD NAMES). git-for-each-ref does not say
  whether an annotated tag is peeled; git-tag, which uses the same `--format`, says `--merged` lists "tags whose
  commits are reachable". On this clone the call returned the six annotated tags (`objecttype` `tag`) up to and
  including `v2026.12.05`. The target itself is removed by the `name_key < key` filter, and the order comes from
  `release_tag_key`, not from for-each-ref's default `refname` sort. The pattern is plumbing, so neither `tag.sort`
  nor `column.ui` changes the output, which they can do for `git tag --list`. `tag` is checked by `release_tag_key`
  before it becomes an argument, so no option reaches git.
- `git.TREE_RECORD_RE` / `_tree_entry` / `TreeEntry.object_id`: the default format is
  `%(objectmode) %(objecttype) %(objectname)%x09%(path)`. With `-z` "the filename is output verbatim and the line is
  terminated by a NUL byte", and object names are full unless `--abbrev` is given (git-ls-tree, OUTPUT FORMAT). On
  this clone a record was `100644 blob <40 hex>\tREADME.md\0`. The capture group added for the object id keeps the
  optional 24 extra hex digits of SHA-256 and uses `fullmatch`.
- `CacheGit.list_revision` of `refs/tags/<tag>^{commit}` or of a full commit id: ls-tree takes any tree-ish. A
  marker commit reaches git only as `<hex>^{commit}` through `rev-parse --verify --quiet`. Peeling makes a full hex
  string that is not in the object database fail rather than echo back. `merge-base --is-ancestor` then confirms
  that the commit is contained.
- `CandidateIndex.read` and `with_bases`: `cat-file --batch` names are full object ids or `<rev>:<path>`, one per
  line. git-cat-file: "the whole line is considered as an object, as if it were fed to git-rev-parse", so a path
  with spaces is safe. A missing name answers `<object> SP missing LF`, which `parse_batch` maps to None. Full names
  cannot produce `ambiguous`.
- `adoption.line_ratio` / `line_pairs`: `SequenceMatcher(isjunk=None, a, b, autojunk)` takes keywords, and
  `autojunk=False` turns off the "popular" heuristic. `get_opcodes()` returns `(tag, i1, i2, j1, j2)` tuples with
  `'replace'` meaning `a[i1:i2]` replaced by `b[j1:j2]` (difflib, SequenceMatcher Objects). The diff reads the tuple
  in that order.
- `adoption.overlay_json`: `json.dumps(sort_keys=True, separators=(",", ":"))` with the default `ensure_ascii=True`.
  It escapes control characters and non-ASCII text, so a TAB in a proposal's text cannot split a TAB-separated
  line. `lock.render_lock` adds `bases` as a nested object, and `sort_keys` orders it the same way.
- `Candidate` and `lock.Base` are `dataclass(frozen=True)` and are used as dict keys. With `eq` and `frozen` both
  true, dataclasses generates `__hash__`.
- `AdoptCommand.record_source`: `Path(source).is_dir()` is the same test `git.FrameworkSource.of` already applies
  to the same `source` before `adopt` reaches it, so `record_source` adds no new behaviour for a URL on Windows.
  `config/framework.json` is written through `framework_settings.set_value`. That function's existing
  `mkstemp`-beside-target plus `os.replace` path, with its `PermissionError` retry, is unchanged by this diff.
- Operator document § 6 "Undo": `git revert -m 1 <merge>` is the documented way to revert a merge relative to its
  first parent. A modify/delete conflict on `config/framework-lock.json` is resolved with `git rm`, then the revert
  is continued. Both are standard git usage.

## Residuals

None.

CLEAN
Verdict: READY
