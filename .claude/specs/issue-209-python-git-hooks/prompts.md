# Prompts — issue #209

## 2026-12-30 — the run that picked the issue

User message (the command that started the autonomous run):

> /auto-work

The command text: "Work this project's open-issue backlog AUTONOMOUSLY, end to end, following
`.claude/agents/issue-work-orchestrator.md` exactly."

Later in the same run, the operator answered the merge question of issues 177, 182 and 188:

> Merge all three

Once those three issues were closed, the run selected #209 from a fresh snapshot. The issue has no open blocker and no sub-issue, and it was filed the same day as a human request.

## The issue's ask, verbatim (body of #209)

> This project and also the projects that use the framework sometimes encounter issues with committing or pushing
> to the repo as well as other issues that occur because the hooks have not been properly installed. There is a
> script for this installation. We need to automate this, because it is very annoying to find out that the workers
> have been working for quite some time and then have issues bringing their work to the repo because of the lack of
> hooks.
>
> Another issue with the hooks is that they are bash scripts (I think). As a general method, we should avoid such
> scripts and instead have something platform agnostic (like Python scripts) so that they can be executed
> everywhere. Also we do not want to maintain different hook setup scripts for different platforms. Once this is
> done and proven to work, we need to deprecate the bash (and other platform dependent) scripts.
