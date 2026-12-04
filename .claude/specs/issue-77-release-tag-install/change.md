# Change: issue #77, install and update projects from the newest release tag

Tier: S. Kind: FEATURE. E2E: not applicable (prompt, README and docstring text, no runtime code); the phrase tests run
in CI's `verify (tests)` leg.

## User Prompts

> "File the three." — operator, 2026-11-30, on phase 0 of `docs/reports/framework-self-update-2026-11-29.md` §8

## Ask

Phase 0 of the release-based install and update plan. `prompts/update.txt` pins the newest `vYYYY.MM.DD[.N]` tag, not
the framework's HEAD, and stops when the project already runs it; a fresh setup writes the marker; the root
`README.md` tells an agent how to install; the Kiro texts that contradict kiro.dev are corrected. Out of scope (phases
1-7): the `sff.py` engine, the lock file, signing, the update check, rollout stages, plugins.

## Acceptance criteria

"The newest release": the highest `vYYYY.MM.DD[.N]` that `git -C <framework> ls-remote --tags origin "refs/tags/v*"`
lists, `^{}` lines skipped, in version order (a bare date before its `.N`, `.N` numeric) (DL-001). "The marker":
`.claude/FRAMEWORK_COMMIT` (Kiro: `.kiro/FRAMEWORK_COMMIT`), one line `<pinned framework sha> <YYYY-MM-DD> <release tag>`.

- AC-1: WHEN an update runs, `prompts/update.txt` `## Task` step 1 SHALL fetch the newest release
  (`git -C <framework> fetch origin tag <tag> --no-auto-gc`), record `git -C <framework> rev-parse "<tag>^{commit}"`
  as the framework commit and `<tag>` as its release, and export it with `git -C <framework> archive <tag>`; neither a
  step nor `## Deliverable` SHALL name the framework's HEAD as the pin or the next target (a release tagged after the
  pin is the next update's target). IF the framework clone has no `origin`, or `origin` lists no `v*` tag, THEN step 1 SHALL stop
  the update and report that, installing nothing.
- AC-2: IF the marker's first field names the newest release's commit and step 4 finds no delta, THEN step 2 SHALL
  stop the update with no branch and no PR. Steps 2 and 7 SHALL give the marker's three-field form; step 2 SHALL read
  the first field, so a marker without a tag still reads.
- AC-3: Each setup prompt's `## GLOBAL EXECUTION RULES` SHALL pin the newest release as `prompts/update.txt` step 1
  does (in an update, the release step 1 pinned) and read this prompt and every framework file from that export. WHEN a setup completes a fresh install, its
  final part (`prompts/setup-claude.txt` `## PART 11 — FINAL VERIFICATION AND REPORT`, `prompts/setup-kiro.txt`
  `## PART 13 — FINAL VERIFICATION AND MIGRATION REPORT`) SHALL, before its `### Verification checklist`, write the
  marker (`.claude/`, `.kiro/` respectively) as step 7 does, naming the installed release.
- AC-4: `README.md` SHALL carry a `## For agents` section: install and update from the newest release tag, never main;
  how to find it (the `ls-remote` above); this repository's `CLAUDE.md` and `.claude/` serve framework development,
  not the target project; which prompt to follow (`prompts/setup-claude.txt`, `prompts/setup-kiro.txt`,
  `prompts/update.txt`).
- AC-5: `clients/kiro/README.md` SHALL state that a skill (`.kiro/skills/<name>/SKILL.md`) runs as `/name` and takes
  `$ARGUMENTS` in the CLI (kiro.dev/docs/skills, DL-002). No site SHALL claim that Kiro has no user-defined `/name`
  command, that its file-based prompts take no arguments (kiro.dev/docs/cli/chat/manage-prompts: V3 file prompts
  take `/prompt-name [arguments]`), or that it has no compaction hook: that README's first
  section; the `src/hooks/kiro_hooks.py` docstring, which SHALL name `PostCompact` (kiro.dev/docs/hooks/types, DL-005)
  as a hook its `EVENTS` does not register, the re-inject staying at every `agentSpawn`; `prompts/setup-kiro.txt`
  `### 8A.2`, `### 8A.5` and its appendix `### Reusable prompts (PART 8A.5)`; the opening paragraphs
  of `clients/kiro/prompts/auto-work.md` and `clients/kiro/prompts/close-session.md`.

## Unchanged behaviour

- UB-1: This repository's promotion SHALL CONTINUE TO run `prompts/update.txt` on a `framework-update-*` branch and
  regenerate `config/toolchain.json` with `scripts/toolchain_manifest.py --release <tag>` in the marker's commit.
- UB-2: `test/test_toolchain_integrity.py` and `test/test_toolchain_manifest.py` SHALL CONTINUE TO pass unedited; the
  marker's first field SHALL CONTINUE TO be the full sha; no installed file (`config/toolchain.json` `files`) SHALL
  change.

## Files

The Tasks' `Files:`.

## Tests

`test/test_release_install_instructions.py`, in the shape of `test/test_wrapper_verb_instructions.py`: rows of file,
section and phrase, whitespace runs folded, a phrase with a word character at an end matched as a whole token; every row red before the prose change, but an absent row guarding a still-wrong edit the base never had (it is falsified by that edit, evidence/verify/refutation-report.md). `prompts/update.txt` steps are numbered items of `## Task`, found by opening words
the change keeps: `1. Pin the framework`, `2. Already current?`, `7. Write the marker`.

- AC-1: `test_a_site_drops_the_stale_phrase`: step 1 `rev-parse HEAD`, `later HEAD`; `## Deliverable` `newer HEAD`.
  `test_a_site_names_the_release`: step 1 `ls-remote --tags origin`, `fetch origin tag`, `rev-parse "<tag>^{commit}"`,
  `archive <tag>`, ``no `origin` ``, ``no `v*` tag``.
- AC-2: absent: step 7 `` `<pinned framework sha> <YYYY-MM-DD>` ``. Present: steps 2 and 7 `<release tag>`; step 2
  `first field`.
- AC-3: present, both setup prompts: `## GLOBAL EXECUTION RULES` ``` `prompts/update.txt` step 1 ```; the final
  part up to `### Verification checklist`: `FRAMEWORK_COMMIT`, ``` `prompts/update.txt` step 7 ```.
- AC-4: present, `README.md` `## For agents`: `ls-remote --tags`, `never main`, `CLAUDE.md`, `.claude/`,
  `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`, `prompts/update.txt`.
- AC-5: absent: `clients/kiro/README.md` ``no user-defined `/name` slash commands``, `File-based prompts take no
  arguments`, `no direct Kiro prompt equivalent`; the `kiro_hooks.py` docstring and `### 8A.2` `no compaction hook`;
  `### 8A.5` ``NO user-defined `/name` slash commands``, `` `@auto-work`, not `/auto-work` ``, `do NOT accept
  arguments`; the appendix ``(NOT `/name` ``, `no user-defined slash commands`, `take no arguments`; `auto-work.md`,
  `close-session.md`
  ``not `/name` ``, `take no arguments`. Present: `clients/kiro/README.md` `.kiro/skills/`, `kiro.dev/docs/skills`;
  the docstring `PostCompact`.
- UB-1, UB-2: `test_the_pin_is_the_commit_of_the_release_tag`,
  `test_an_installed_file_equals_its_source_at_the_release` (`test/test_toolchain_integrity.py`) and
  `test/test_toolchain_manifest.py`, unedited.

## Tasks

Wave 1 (red: T1, then green: T2-T4; one commit).

- [x] T1 TEST: the phrase tests. Files: `test/test_release_install_instructions.py`. Validates: AC-1 to AC-5.
- [x] T2 IMPL: the update prompt. Files: `prompts/update.txt`. Validates: AC-1, AC-2, UB-1, UB-2.
- [x] T3 IMPL: the setup prompts. Files: `prompts/setup-claude.txt`, `prompts/setup-kiro.txt`. Validates: AC-3, AC-5.
- [x] T4 IMPL: the README and the Kiro texts. Files: `README.md`, `clients/kiro/README.md`,
  `clients/kiro/prompts/auto-work.md`, `clients/kiro/prompts/close-session.md`, `src/hooks/kiro_hooks.py`.
  Validates: AC-4, AC-5, UB-2.

Post-merge (the conductor, not a task): tag the merge commit `vYYYY.MM.DD[.N]` and push the tag.

## Residuals

- The setup reports (`# Claude Code Setup Report`, `# Migration Report`) gain no release line: not asked.
- `docs/reports/framework-self-update-2026-11-29.md` still calls the marker `<sha> <date>`: a dated report, history.
- The `@name` invocation lines outside AC-5 (`clients/kiro/README.md` `## Contents`, `prompts/setup-kiro.txt` PART 1)
  are the pre-V3 form (V3 uses `/prompt-name`): not asked.
