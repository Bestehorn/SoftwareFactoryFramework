# Security review — VERIFY 02 (delta 268a4dc..0cec7e9, src/ only)

## verify-01 B1: closed

I re-ran verify-01's probe against `CacheGit.ensure(source=...)` and `ensure_release` in 0cec7e9. It used two
directory sources that put `v2000.01.02` on different `main` commits (A `d66fd0b1…`, B `1a70cd24…`) and was deleted
afterwards. Output:
- `cache dirs: A=ee5a512aad54a365.git B=6627362d52d2c1eb.git distinct: True`
- `cache answers for source B with: 1a70cd24…; is B's own: True`, `file.txt read for source B: [b'from B']`
- a tag only A holds, asked of B: `RefusedError 'v2000.01.03 is not a release: the framework source holds no such tag'`
  (AC-4.2 / AC-3.3 path is now per source: B's own `refs/remotes/framework/main` decides)
- A's bound cache asked for B: `InstallerError "the release cache …\framework-cache\ee5a512aad54a365.git holds
  another framework source's releases"`. The message names the cache path and never the source.
- a stale pre-DL-013 `<common>/framework-cache.git` filled from A is never read: B gets `framework-cache\6627…git`
- four spellings of one directory (plain, trailing `/`, POSIX, `..`) map to 1 key. `FrameworkSource.of` resolves
  before hashing, so an alias cannot split or merge caches.

`ReleaseCommand.release_cache` is the only production caller. It passes the same `source` to `ensure` and
`ensure_release`, so `install`, `plan`, `apply` and online `verify` each read only the named source's cache. The fetch
uses the `passed` that the cache key was computed from (`ensure_release` refuses a mismatch first), so the content
fetched into a cache always comes from the source that keys it. A directory swapped between the two
`FrameworkSource.of` calls fails closed with the `InstallerError` above.
`python scripts/run_tests.py src/payload/test/test_framework_installer_cache.py`: `5 passed`.

## Delta: no new defect

- `cache_key`: the cache name is a hex digest, so it cannot hold a path separator or a traversal. A 64-bit truncation
  needs a second preimage to collide with a given source's cache, which is not a realistic attack. User information
  is still refused by `url_refusals` before the key is computed.
- `ensure`'s `framework-cache/` `mkdir(exist_ok=True)`: a non-directory there raises `OSError`, which is turned into
  `InstallerError`. No new write location outside the git common directory.
- `layout._components` `split(sep=...)` and the `framework_install.py` usage text: no change in behaviour.
- Fixtures `is_link` platform guard, `sha256sum_results` and `cache_dir_for`: test-only. The guard still finds
  symlinks with `is_symlink` on every platform. The parser fails on any line that is not `<name>: <result>`, and the
  test compares it exactly against the expected `(path, OK)` list, so no security assertion is weakened.

Verdict: CLEAN
