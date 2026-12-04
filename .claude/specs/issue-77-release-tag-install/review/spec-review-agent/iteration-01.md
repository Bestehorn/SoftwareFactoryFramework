# Spec review — issue 77 — spec-review-agent — iteration 01 (tier S, combined lenses)

### B1 — AC-5 leaves the `### 8A.5` copy of the false Kiro claims, and the appendix's `NOT /name`, unchecked
Severity: B
Location: change.md § AC-5; § Tests (AC-5 row)
Defect: `prompts/setup-kiro.txt` `### 8A.5 Reusable prompts` opens with "Kiro has NO user-defined `/name` slash commands",
"`@auto-work`, not `/auto-work`" and "File-based prompts do NOT accept arguments (only MCP prompts do)", and the appendix
entry reads "(NOT `/name` — Kiro has no user-defined slash commands)"; AC-5 names neither `### 8A.5` nor carries a row for
either text, so every AC-5 row turns green with those claims still shipped (kiro.dev/docs/skills: "Type `/` followed by
the skill name"; kiro.dev/docs/cli/chat/manage-prompts: "V3 file prompts can interpolate … `$ARGUMENTS`").
Material-because: AC-5 ("No site SHALL claim that Kiro has no user-defined `/name` command, that its file-based prompts
take no arguments") is not met and not tested; DL-003 rejects leaving a copy of the sentence.
Proposed-edit: AC-5: replace "`prompts/setup-kiro.txt` `### 8A.2` and its appendix" with "`prompts/setup-kiro.txt`
`### 8A.2`, `### 8A.5` and its appendix". Tests, AC-5 absent list: replace "the appendix `no user-defined slash
commands`, `take no arguments`;" with "the appendix ``NOT `/name` ``, `no user-defined slash commands`, `take no
arguments`; `### 8A.5` ``NO user-defined `/name` slash commands``, ``not `/auto-work` ``, `do NOT accept arguments`;".
(T3 already owns the file; no task changes.)

### B2 — AC-1's tag fetch omits `--no-auto-gc`
Severity: B
Location: change.md § AC-1
Defect: AC-1 prescribes `git -C <framework> fetch origin tag <tag>`; `keep-git-clean.md` (this repository's rule and a
fleet rule both setup prompts install) says "Pass `--no-auto-gc` on every fetch", because auto-gc started by a fetch is
the corruption hazard for worktrees sharing one object store — and a framework clone can carry worktrees: this
repository's clone, the subject of UB-1's promotion, has `.claude/worktrees/issue-77` on its store.
Material-because: unmaintainable-by-rule `keep-git-clean.md` — the spec prescribes, verbatim, a fetch the rule forbids.
Proposed-edit: in AC-1 replace "(`git -C <framework> fetch origin tag <tag>`)" with
"(`git -C <framework> fetch origin tag <tag> --no-auto-gc`)". The Tests phrase `fetch origin tag` still matches;
`git fetch --dry-run origin tag v2026.11.26.1 --no-auto-gc` exits 0 in this clone (git 2.53).

### C1 — the no-`origin` half of AC-1's stop has no row
Severity: C
Location: change.md § Tests (AC-1 row)
Defect: `test_a_site_names_the_release` checks ``no `v*` tag`` but not the "no `origin`" condition AC-1 also stops on.
Proposed-edit: append ``no `origin` `` to the `test_a_site_names_the_release` phrases.

### C2 — under an update, the setup prompt's new pin rule pins a second time
Severity: C
Location: change.md § AC-3
Defect: `prompts/update.txt` step 1 says the setup prompt's "global execution rules … govern this task", so a
`## GLOBAL EXECUTION RULES` line "pin the newest release" re-runs the pin inside an update, against step 1's "never
chased mid-run".
Proposed-edit: after "SHALL pin the newest release as `prompts/update.txt` step 1 does" insert
" (in an update, the release step 1 pinned)".

### C3 — `<tag>^{commit}` unquoted fails in PowerShell
Severity: C
Location: change.md § AC-1; § Tests (AC-1 row)
Defect: PowerShell consumes an unquoted `{…}` inside an argument (the documented `git stash apply stash@{1}` failure,
fixed by quoting `"stash@{1}"`), and the Kiro steering addresses PowerShell sessions (`prompts/setup-kiro.txt` 8.15
forbids `Select-Object -Last`); the double-quoted form works in Git Bash, PowerShell and cmd alike.
Proposed-edit: in AC-1 and the AC-1 Tests phrase, write `rev-parse "<tag>^{commit}"`.

### C4 — two neighbouring texts are outside the ask
Severity: C
Location: change.md § Residuals
Defect: the `@name` invocation lines outside AC-5's claims (`clients/kiro/README.md` `## Contents` table,
`prompts/setup-kiro.txt` PART 1 tree and mapping row) are the non-V3 form (manage-prompts: "In V3 … `/prompt-name
[arguments]`"; "Other CLI engines continue to support the `@prompt-name` form"); and `src/hooks/kiro_hooks.py` `EVENTS`
registers no `PostCompact`, so the corrected docstring and `### 8A.2` must not imply the framework uses that hook.
Proposed-edit: append to `## Residuals`: "- `@name` invocation lines outside AC-5 (V3 uses `/prompt-name`) and a
`PostCompact` registration: not asked; the corrected texts keep the re-inject at `agentSpawn`."

### D1 — AC-5's hooks citation does not carry the PostCompact statement
Severity: D
Location: change.md § AC-5
Defect: `kiro.dev/docs/cli/hooks` redirects to `kiro.dev/docs/hooks/`, which names no compaction trigger;
`kiro.dev/docs/hooks/types` does ("In Kiro CLI 3.1.0 or later, the `PostCompact` trigger fires after a CLI V3 session
compacts its conversation").
Proposed-edit: replace `kiro.dev/docs/cli/hooks` with `kiro.dev/docs/hooks/types`.

## Coverage (test-architect lens)

| Criterion | Test | Red before the prose change | Passes on still-wrong prose? |
|---|---|---|---|
| AC-1 | `test_a_site_drops_the_stale_phrase`, `test_a_site_names_the_release` | yes: step 1 holds `rev-parse HEAD`, `later HEAD`; `## Deliverable` holds `newer HEAD`; no present phrase exists | no; no-`origin` half unchecked (C1) |
| AC-2 | step 7 absent row; steps 2, 7 present rows | yes: step 7 is the two-field form; neither step names `<release tag>`; step 2 lacks `first field` | no |
| AC-3 | both `## GLOBAL EXECUTION RULES`; both final parts up to `### Verification checklist` | yes: neither prompt names `prompts/update.txt` or `FRAMEWORK_COMMIT` there | no |
| AC-4 | `README.md` `## For agents` rows | yes: the section does not exist | no |
| AC-5 | listed sites' absent rows; README and docstring present rows | yes for every listed site | yes for `### 8A.5` and the appendix's `NOT /name` (B1) |
| UB-1, UB-2 | `test/test_toolchain_integrity.py`, `test/test_toolchain_manifest.py`, unedited | green now; `pinned_commit` reads `split()[0]`, so a third field is compatible; `test_update_step_7_names_the_toolchain_manifest_step` keeps step 7's manifest sentence pinned | n/a |

NOT-CLEAN (0 A, 2 B)
