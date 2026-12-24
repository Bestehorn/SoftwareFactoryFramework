# Lessons Learned

Each lesson is at most five lines. A lesson older than six weeks with `Enforced-by: none`
is enforced by a test, hook or rule line, or archived to docs/archive/ by /compile-memory.
Incident narratives belong in docs/archive/incidents/<date>-<slug>.md, never here.

## 2026-11-12 — A delegate probing git credentials must pass -c credential.h
- Date: 2026-11-12
- Lesson: A delegate probing git credentials must pass -c credential.helper= first; without it git credential fill printed the system Git Credential Manager's real github.com token into the session
- Enforced-by: none
- Scope: forge suite, git credential helper
