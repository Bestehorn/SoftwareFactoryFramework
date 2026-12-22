# DevOps / IaC review — issue #97, design iteration 03 (delta e9b61d1..78dba56)

DO-D1 is applied: design.md § Operability now limits the appended line to texts that hold a character other than white
space and do not carry the comment marker, sends a marked text as it is, and keeps "nothing new is logged or
configured"; it agrees with requirements.md § Overview and the Glossary's "Marked text of T".

The delta's operational facts hold. The new `--body " "` cases reach `send`: `cmd_comment_issue` refuses only a
`None` body from `resolve_body` (`github_api/commands/_common.py`), and `gitlab_api/commands/issue.py`
`comment_issue` passes `args.body` as given. The quick-action residual quotes the GitLab Notes API "Note body
normalization" section correctly ("Runs and then removes any quick actions", "Removes trailing whitespace, including
trailing newlines", https://docs.gitlab.com/api/notes/), and that page does not say what is saved or returned for a
note left with no visible content, so "undocumented" is accurate. Either answer is a 2xx, which
`gitlab_api/transport.py` `_succeeded` accepts, so the wrapper's exit status for such a note does not change. The
quick action runs before it is removed, so `/spend` still records the time. The rest of the delta reflows text or
changes test-plan text with no deploy, CI or runtime effect.

No findings.

CLEAN
