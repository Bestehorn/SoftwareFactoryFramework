# Prompts — issue #177

## 2026-12-27 — the operator (the ask of parent #166)

File the companion repository, hidden-in-tree first; When applied to a repo where this is not installed, the user gets
a question. Use the issue intake agent.

## 2026-12-27 — the operator (the split that filed #177)

Split 166 into child issues using the issue intake agent

## 2026-12-27 — the Ask of issue #177, as intake wrote it

`prompts/setup-claude.txt` installs only by committing. It gains the install-mode question, asked when the framework
is not installed in the target, and a no-commit path (stage 1 of #166): the same files in the tree, no tracked file
edited, every installed path in `.git/info/exclude`, `CLAUDE.local.md` as the root instructions, the target's
`AGENTS.md` still loaded, the marker local, and a record of the chosen mode. That record is the interface the siblings
read; where it lives is for the spec, as is the question's wording. Claude Code only: Kiro is undecided on #166.

## 2026-12-27 — the operator (starting this run)

/auto-work

## 2026-12-28 — the operator's answers on #166, quoted in the comment on #177

"All of these repo types are in scope"

"No, the operator discloses by hand"

"Team from stage 1"

## 2026-12-29 — the orchestrator

Claimed issue #177 (child N1 of #166) on branch `issue-177-no-commit-install-question`, kept tier M as filed (DL-001),
and had the requirements derived from the issue body: the draft AC-3 restated as a `CLAUDE.local.md` that imports
`AGENTS.md` (DL-002), the mode record placed in the git common directory and read by a mode script (DL-003), and the
end-to-end check run through that script with no session (DL-004).

## 2026-12-29 — the spec author (design)

Wrote `design.md`: the mode script `src/payload/scripts/install_mode.py` (`get`, `set --mode`, `exclude`, `marker`,
`instructions`), run from Rule 7's export and copied only in the no-commit mode (DL-005); the record
`framework-install-mode.json` in the git common directory (DL-006); settings and hooks in the local settings file
(DL-007); the exclude-entry rule (DL-008); one Rule 8 table for every diverging step (DL-009); the end-to-end module
in `test/e2e_installer/`, run by the `installer-e2e` job (DL-010); a non-git target installs committed, unasked
(DL-011); `CLAUDE.local.md` written from composed root instructions (DL-012).

## 2026-12-29 — the coordinator (decision on UB-1 versus the siblings)

Ship `install_mode.py` in every install, like `framework_settings.py`: restate UB-1 to name it, add its row to
`framework_installer/layout.json` and `D6_SHARED`, drop the residual. The spec author applied it (DL-013): Part 5.3
copies the script in every install, because the setup prompt copies its files itself and never runs the installer
engine; the layout row serves `framework_install.py` installs and updates.
