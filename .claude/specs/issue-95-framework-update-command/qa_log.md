# Q&A log — issue #95

## Q-001 — 2026-12-24T09:05Z — the shipped paths gate (posted on issue #95 and in the session)

The work item "ship a paths gate in `src/hooks/`" needs a list of an installed project's framework files, and no
installed project has one. The November report pairs the gate with the installer engine, which the issue puts out of
scope.

- Defer it to the installer-engine work (Recommended): the issue ships without it. An overlap between issue work and
  an update stays an ordinary merge conflict, as the design says today.
- Ship a list-based gate now: setup and update write a framework-file list into every project. Edits of a listed file
  outside an update branch are refused, including the local corrections projects make today.
- Ship it as a warning only: the edit goes through, with a notice naming the update route.

Answer: pending.
