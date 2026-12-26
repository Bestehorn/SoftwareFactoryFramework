# Best-practice review — design iteration 01, issue #100

No MCP documentation server covers git, the Python standard library or GitHub Actions. The sources are official web
documentation, plus the git and CPython sources, fetched 2026-12-24.

## The dispatch's questions, answered

- **D1, fnmatch versus pathlib.** The design reads both correctly. fnmatch: "the filename separator ('/' on Unix) is not
  special to this module". `fnmatchcase` "is case-sensitive and does not apply os.path.normcase()"
  (https://docs.python.org/3.9/library/fnmatch.html). `PurePath.match` matches a relative pattern "from the right"
  (https://docs.python.org/3.9/library/pathlib.html), so `docs/archive/*.md` would match `vendor/docs/archive/a.md`.
  The documentation calls the parameters `filename` and `pattern`, but the keyword call `fnmatchcase(name=…, pat=…)`
  matches the real 3.9 signature `def fnmatchcase(name, pat):`
  (https://raw.githubusercontent.com/python/cpython/3.9/Lib/fnmatch.py).
- **The union driver in `Steward.build`.** The design is right here too. Git consults ".gitattributes … up to the
  toplevel of the work tree" and falls back to the index only "When the .gitattributes file is missing from the work
  tree" (https://git-scm.com/docs/gitattributes). The detached worktree is checked out at the trunk commit, with the
  earlier trains merged on top, so the trunk's `merge=union` lines apply. Two PRs from one base that each append a row
  at the end of the file produce one conflicting hunk. The union driver resolves it: it will "take lines from both
  versions, instead of leaving conflict markers", so train 2 holds both rows (AC-4.3). The built-in driver needs no
  `merge.<driver>` configuration.
- **Trailers.** `Steward-Solo` fits `TRAILER_RE` (`Steward-[A-Za-z]+`), which `Git.trailers` applies to
  `git log -1 --format=%B`. The steward uses neither `git interpret-trailers` nor `%(trailers)`. The train message
  keeps every `Steward-*` line in its last paragraph, so it is a well-formed trailer block either way. No finding.
- **D12, GitHub.** Each claim checks out against the documentation:
  - The workflow_dispatch event "will only trigger a workflow run if the workflow file exists on the default branch".
    GITHUB_SHA is the "Last commit on the GITHUB_REF branch or tag"
    (https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).
  - A dispatch needs Actions write, and listing runs or workflows needs Actions read. The fine-grained token page has
    a Workflows section and no Checks section, which agrees with turning `require_pr_ci` off
    (https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens).
  - The landing is today's non-force `git push` of a descendant of the trunk (`Steward.land`), and this change does
    not alter it. `create_ephemeral` adds no protection rule to the repository it creates.

## Findings

### BP-C1 — D1 calls the part-by-part fnmatch set "gitattributes' own set", but `[^...]` and `[[:class:]]` differ
Severity: C
Location: design.md § D1 (Matching; the Default's meaning text)
Defect: git's wildmatch negates a set with `^` as well as `!` and knows POSIX classes. Python 3.9 fnmatch escapes a
  leading `^` to a literal and has no classes. So an entry copied from `.gitattributes` with `[^...]` exempts different
  paths from the ones git union-merges.
Evidence: git `wildmatch.c`: `#define NEGATE_CLASS2 '^'` (https://raw.githubusercontent.com/git/git/master/wildmatch.c).
  CPython 3.9 `fnmatch.translate`: `elif stuff[0] in ('^', '['): stuff = '\\' + stuff`. The fnmatch documentation lists
  only `[!seq]` as negation.
Material-because: no acceptance criterion is broken. The default holds no character set, so this is a clarification.
Proposed-edit: In D1 Matching, replace "For an entry with a `/`, this is gitattributes' own set:" with "For an entry
  with a `/` written with `*`, `?`, `[...]` and `[!...]`, this is gitattributes' own set (git's `[^...]` negation and
  `[:alpha:]` classes are literal to fnmatch):". In the Default's meaning text, replace "with the wildcards *, ? and
  [...]" with "with the wildcards *, ? and [...] ([!...] negates)".

### BP-C2 — the forge test's workflow pins `actions/checkout@v4`, a node20 action that GitHub tells authors to replace
Severity: C
Location: design.md § D12 (The CI the trains run)
Defect: `actions/checkout@v4` declares the node20 runtime. GitHub removed Node 20 from its runners on 2026-09-23 and
  tells workflow authors to move to versions that support Node 24. The action still runs, because runners now use
  Node 24 for JavaScript actions.
Evidence: "If you use JavaScript actions in your workflows, update to the latest versions"
  (https://blog.github.com/changelog/2026-09-23-node-20-is-no-longer-available-in-github-actions/). Checkout v5 is
  "Updated to the node24 runtime" (https://github.com/actions/checkout).
Material-because: no acceptance criterion is broken and the run still works. This is a better-supported alternative.
Proposed-edit: In D12, replace "(`actions/checkout@v4`, `persist-credentials: false`)" with "(`actions/checkout@v5`,
  the first node24 major, `persist-credentials: false`)".

## Residuals

- The repository's `.github/workflows/ci.yml` and the `templates/ci/` workflows also pin `actions/checkout@v4`. They
  are not part of this change; route the pin per `issue-filing-discipline.md`.

A: 0, B: 0, C: 2, D: 0
Verdict: READY
