# Q&A log

There was no interview. The issue-work orchestrator derived the prompt from issue #170 (its body and comments) on
2026-12-29. Of the issue's two open questions, one is a product decision and is asked here. The other is settled as a
recorded design choice in `prompt.md`.

## Q-001 — 2026-12-29T16:50Z — refuse or warn

Asked on issue #170 and in the session:

> When issue work edits a framework file outside an update branch, should the new paths gate refuse the edit or only warn?
> 1. Refuse, naming the two sanctioned routes (Recommended): an overlay, or `own <path> --reason`, which moves the file to the project's class. A project's local correction then goes through `own` first.
> 2. Warn only: the edit goes through with a notice naming the update route and `own`. Nothing is blocked, and a drifted file still surfaces at the next update as a conflict.
> 3. Refuse by default, with a project setting that switches the gate to warning.

Answer: pending. The spec is written for option 1 until the answer arrives.
