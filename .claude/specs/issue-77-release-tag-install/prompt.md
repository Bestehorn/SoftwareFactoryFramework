# Prompt — issue #77: install and update projects from the newest release tag, not main

Tier: S — prompt, README and docstring text plus a release tag after the merge; no new interface, no runtime code.

Kind: FEATURE (phase 0 of the release-based install and update plan, `docs/reports/framework-self-update-2026-11-29.md`
§8).

## Goal

`prompts/update.txt` pins the framework's HEAD, so an update ships commits no release contains; it should pin the
newest `vYYYY.MM.DD[.N]` release tag and stop when the project already runs it. A fresh setup writes no
`FRAMEWORK_COMMIT` marker, so the next update has no merge base. The root `README.md` tells an agent nothing about
releases. Two Kiro texts contradict kiro.dev. A release is tagged after the merge.

> "File the three." — operator, 2026-11-30 (this issue is phase 0)

## Scope

The issue's acceptance criteria AC-1 to AC-5 and its work items: `prompts/update.txt` steps 1, 2 and 7; both setup
prompts write the marker; a "For agents" section in `README.md`; the Kiro texts in `clients/kiro/README.md` and
`src/hooks/kiro_hooks.py`; phrase tests; the release tag after the merge.

## Decisions (no operator answer needed; reversible)

- The tag is the marker's THIRD field, `<sha> <YYYY-MM-DD> <tag>`: target projects have no `config/toolchain.json`, so
  the marker is the only record of the release they run; `pinned_commit` in `test/test_toolchain_integrity.py` reads the
  first field only, so the third is compatible (DL-001).
- The newest release is named by the framework's remote, `git ls-remote --tags origin "refs/tags/v*"`, ordered by
  version; local tags can be stale or unpushed (DL-001; the self-update report §5.1 step 2).

## Constraints

- UB: this repository's promotion still runs `prompts/update.txt` on a `framework-update-*` branch and regenerates
  `config/toolchain.json` with `scripts/toolchain_manifest.py --release <tag>`; `test/test_toolchain_integrity.py` and
  `test/test_toolchain_manifest.py` still pass; the marker's first field stays the full sha.
- No toolchain file edited (`config/toolchain.json`).

## Out of scope

Phases 1-7 of the plan: the `sff.py` engine, the lock file, signing, the update check, rollout stages, plugins.

E2E: not applicable (`always-test-e2e.md`: text only, no runtime code); phrase tests under `test/`, run in CI.
