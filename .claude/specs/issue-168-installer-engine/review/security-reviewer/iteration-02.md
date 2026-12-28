# Security review — issue #168 installer engine — iteration 02 (delta, a2c6c0d against fecdaf5)

Iteration-01 A/B ids: none (iteration 01 was CLEAN).

Iteration-01 C applications:
- C1 applied. § Security Considerations, "Paths from tree listings and the lock" now refuses "a component that is `.git`
  or `git~1` in any case (git `path.c` `is_ntfs_dotgit`), or that ends in a space or a period". That covers `.git.`
  and `.git ` through the trailing-character clause. The `::$INDEX_ALLOCATION` stream form was already refused through
  `:`.
- C2 applied. `read_lock` now refuses "`checked_path` refuses a `files` key, its source path or a `left_to_merge`
  path". "It checks each source path and each install path, from the release and from the lock" and "so no write,
  delete or read of a framework file leaves the root" stand as proposed.

Changed regions I checked that need no finding:
- Process: git's standard error is folded into the `GitCallError` reason line.
  - The source carries no user information, because `url_refusals` refuses it before any git call.
  - A credential that a user's global `url.<base>.insteadOf` adds is stripped by git itself. The http transport
    prints the URL only through `transport_anonymize_url`, in the "repository '%s' not found", "Authentication failed
    for '%s'" and "unable to access '%s'" messages and in the "redirecting to" warning (git `remote-curl.c`
    `discover_refs`).
  - The `<source>` replacement is stricter than its precedent, `framework_update_check._listing`, which folds git's
    standard error with the URL left in it.
- `tempfile.TemporaryFile` streams: these hold release bytes, never a secret. The same streams are used by
  `_listing` and by `GitRunner`.
- `status --porcelain --untracked-files=normal`: this makes the clean check independent of the user's
  `status.showUntrackedFiles`, so it closes a bypass of AC-5.3.
- `apply` order (project checks before the cache): every check still runs before any write.
- AC-1.4 `snapshot` extended to `.git/`: the cache is excluded.
- AC-1.7 `env` equality with `listing_env()`: this tightens the credential-free seam.
- AC-4.1 `--release=<string>`: an option-like value cannot be parsed as a flag.
- The shared-row check against `toolchain_manifest.install_path`: this pins every shipped `shared` target to a known
  path, which further narrows the iteration-01 C1 vector.
- Recovery runs the engine from `<framework>`. Under the release trust model, that is the same code `install` already
  runs.
- AC-11.5 restated, Rollback, Customized checks, D14 sentences, D11 and Links edits: none of these touches a trust
  boundary.

### C1 — Operability says a re-run after a tag-rewrite rejection does not proceed; D8 lets it proceed
Severity: C
Location: design.md § Operability, "The cache"; § Security Considerations, "The cache"; § D8 "Fetch"
Defect: Both sentences are new in this revision, and they disagree.
- Operability now reads "Running again does not cure a fetch that git rejects because a tag differs from the cached
  one: check the source, then delete the cache."
- D8 fetches "only when `rev-parse --verify --quiet refs/tags/<tag>^{commit}` fails in the cache". The rejected fetch
  "still updates the other refs" (Security Considerations, and the best-practice iteration-01 BP1-3 probe:
  "`for-each-ref` showed the old commit for the re-pointed tag, plus the new tag and the new `main`").
- So a re-run for the requested tag finds it cached, skips the fetch and proceeds ("a re-run finds the tag cached").
- The one sign that the source rewrote a published release is therefore a single failure with no git message. An
  operator taught by the same bullet to run again after a ref-lock failure goes past that sign.

The security claim itself holds, because the re-pointed tag keeps its cached commit. A project with an empty cache
gets no such sign at all, and signature checks are out of scope by decision. That is why this is C and not B.
Proposed-edit: in § Operability, "The cache", replace "Running again does not cure a fetch that git rejects because a
tag differs from the cached one: check the source, then delete the cache." with "A fetch that git rejects because a
tag differs from the cached one fails with no message from git, yet stores the other tags, so running again proceeds
without a fetch and keeps the cached commit of that tag: after a fetch failure whose reason line carries no git
message, check the source before running again."

CLEAN
