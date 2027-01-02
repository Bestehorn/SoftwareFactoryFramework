"""GitHub API wrapper for CI/CD, issue, and PR operations.

Usage:
    python scripts/github_wrapper.py list-workflows
    python scripts/github_wrapper.py list-runs --limit 5
    python scripts/github_wrapper.py wait-run <run_id> --timeout-seconds 540   # foreground; re-issue on exit 11
        # BLOCKS until the workflow run completes, polling internally; exit 0 on success,
        # 10 when it completed with any non-success conclusion (failure/cancelled/skipped/
        # timed_out/...), 11 on timeout — distinct from the wrapper's own 1 (API error),
        # 2 (usage), 3 (claim-check unclaimed). Agents run it AFTER the unblocked work, in the
        # FOREGROUND, bounded (parallel-by-default.md) — never `sleep` in a tool call.
    python scripts/github_wrapper.py get-jobs <run_id> --failed-only
    python scripts/github_wrapper.py get-jobs <run_id> --show-steps
    python scripts/github_wrapper.py get-jobs <run_id> --step-status   # each step's live status, under its job
    python scripts/github_wrapper.py get-jobs <run_id> --timing
    python scripts/github_wrapper.py get-jobs <run_id> --all-attempts   # include re-run history
    python scripts/github_wrapper.py get-logs <run_id> --failed-only
    python scripts/github_wrapper.py rerun <run_id> --failed-only
    python scripts/github_wrapper.py cancel <run_id>
    python scripts/github_wrapper.py ci runs --sha <sha> --branch main --limit 5   # the runs the run filters select
        # Run filters, each optional, the same on both wrappers: --workflow W (a workflow's id or file name; one no
        # workflow has lists nothing), --branch B, --sha SHA (the head commit in full; a short SHA exits 2), --event
        # NAME and --status NAME
        # (vocabulary names, --help lists them), --actor LOGIN, --created-from TIME and --created-to TIME (ISO 8601;
        # a trailing Z or no offset is UTC, a date its midnight). --limit N: the most runs printed (default 10).
        # Prints {"runs": [{"id", "workflow", "branch", "head_sha", "event", "status", "created_at", "url"}],
        # "cut": null | "--limit"}, the cut "--limit" when more runs match. Exit 0, also when no run matches
        # ({"runs": [], "cut": null}); 1 an API error, nothing printed; 2 a usage error, nothing sent; 5 an --event
        # or --status name GitHub has no value for, nothing sent.
    python scripts/github_wrapper.py ci grep PATTERN [RUN_ID ...] --failed-only --context 2   # search the job logs
        # PATTERN: a Python regular expression searched in each log line, its timestamp and colour codes removed.
        # RUN_ID ...: the runs searched, in the order given, never with a run filter; none given, the runs the run
        # filters of ci runs select (--workflow, --branch, --sha, --event, --status, --actor, --created-from,
        # --created-to), and with none of those, the newest run. Scopes: --job REGEX (the jobs whose name it
        # searches), --step REGEX (the lines of the steps whose name it searches), --failed-only (the failed jobs).
        # --context N: the lines printed before and after each hit (default 0). Bounds, integers from 1:
        # --max-runs N (runs searched, default 1), --max-jobs N (job logs requested, default 50), --max-hits N
        # (hits printed, default 100), --max-bytes N (log bytes read, default 50000000). Prints {"hits":
        # [{"run_id", "job_id", "job", "step", "line", "text", "before", "after"}], "unretrievable": [{"run_id",
        # "job_id", "job", "http_status", "message"}], "cut": [the bounds that stopped the search]}. Exit 1 when a
        # job log could not be read (it is listed in unretrievable and the search goes on) or another request
        # failed; else 0 when a hit is printed, 10 when none is; 2 a usage error, nothing sent; 5 as ci runs. A cut
        # never changes the exit code.
    python scripts/github_wrapper.py list-issues
    python scripts/github_wrapper.py list-issues --state open --assignee "*" --label in-progress
    python scripts/github_wrapper.py issue search [QUERY] [--query-file PATH] [--phrase TEXT ...]
        # [--kind issue|pr|commit] [--label NAME] [--author LOGIN] [--created-from TIME] [--created-to TIME]
        # [--limit N]; exit codes: 0 hits printed, 1 host failure, 2 usage, 10 no hit. The search text is the free
        # query, QUERY or the text of the UTF-8 file --query-file names (not both), then each --phrase TEXT as "TEXT",
        # in the order given, so a phrase reaches the forge as one quoted term from an argument that holds no ";
        # one of QUERY, --query-file and --phrase is required, and a phrase holding " is refused (exit 2). Matches
        # the titles, bodies and comments of open and closed issues and PRs (--kind commit: the default branch's
        # commit messages) and prints {"query": "<the search text>", "hits": [...], "cut": [...]}; a non-empty cut
        # means narrow the terms or raise --limit. Each forge matches by its own rules: GitHub's query syntax
        # applies, so a qualifier in the query text applies; GitLab looks up the iid that a query ending in
        # `#<digits>` names; GitLab ignores a query of only a stop word; GitLab's commit search also answers the
        # commit that a SHA in the query names.
    python scripts/github_wrapper.py issue list --state open|closed|all --labels framework-update   # one JSON list
        # --state (default open); --labels comma-separated label names, sent as issues/list-for-repo's labels. Every
        # page is read, pull requests left out; the issues print as answered, as one indented JSON list ([] when
        # none). Exit 0; 1 an API error, nothing printed.
    python scripts/github_wrapper.py label create (--name <name> | --name-file PATH) --color 0e8a16
        # [--description "..." | --description-file PATH]; --color six hexadecimal digits without a leading '#';
        # --description optional. Exit 0 printing the label, created or, when that name exists already, read back;
        # 1 when the create failed and no such label exists.
    python scripts/github_wrapper.py create-issue (--title "..." | --title-file PATH) [--body "..." | --body-file PATH]
    python scripts/github_wrapper.py update-issue <number> [--title "..." | --title-file PATH]
        # [--body "..." | --body-file PATH] [--state open|closed] [--labels a,b]; --labels replaces the label set
    python scripts/github_wrapper.py checklist <number> [--tick TEXT | --tick-file PATH]   # no option: the counts
        # or [--untick TEXT | --untick-file PATH], the four exclusive; ticks or unticks the ONE item holding TEXT and
        # verifies it by a re-read
    python scripts/github_wrapper.py start-issue <number>    # claim in-progress (idempotent, verified)
    python scripts/github_wrapper.py claim-check <number>    # read-only; exit 3 if open+unclaimed
    python scripts/github_wrapper.py release-issue <number>  # drop the claim
        # In team mode (below) the three take, check and retire the claim label on the claims place.
    python scripts/github_wrapper.py list-claims             # read-only; `issue claims` is its twin
        # Prints every claim label sff-claim-<N> of the repository, in team mode of the claims place, as one JSON list
        # sorted by N: {"number", "host", "run"}, or {"number", "description"} for a label naming no claimer. Exit 0,
        # also when none is listed; 1 an API error.
    python scripts/github_wrapper.py reopen-issue <number>   # undo a premature close
    python scripts/github_wrapper.py create-pr --head <branch> --base main --title-file PATH --body-file <path>
        # --title "..." may stand in place of --title-file, and --body "..." in place of --body-file
    python scripts/github_wrapper.py get-pr <pr_number>
    python scripts/github_wrapper.py list-prs --head <branch> --state open|closed|all   # one JSON list
        # --head the branch, sent as <owner>:<branch> with the origin's owner; --state (default open). Every page is
        # read; the pull requests print as answered, as one indented JSON list ([] when none). Exit 0; 1 an API error.
    python scripts/github_wrapper.py get-pr-checks <pr_number>
    python scripts/github_wrapper.py approve-pr <pr_number> [--body "..." | --body-file PATH]   # the review comment
    python scripts/github_wrapper.py merge-pr <pr_number> --method squash   # delivery.merge direct only
        # [--commit-message "..." | --commit-message-file PATH]: the merge commit's message
    python scripts/github_wrapper.py delete-remote-branch <branch>
    python scripts/github_wrapper.py enqueue-pr <pr_number>     # delivery.merge steward: hand the PR to the queue
    python scripts/github_wrapper.py dequeue-pr <n> (--reason TEXT | --reason-file PATH)
        # exactly one of the two; --reason-file's PATH is handed to the merge steward, which reads the UTF-8 file
    python scripts/github_wrapper.py queue-status [--json]
    python scripts/github_wrapper.py wait-landed <pr_number> --timeout-seconds 540  # 0 landed, 10 returned, 11 re-issue
    python scripts/github_wrapper.py check-handoff <issue_number>                   # 0 ready, 4 not (reasons printed)
    python scripts/github_wrapper.py check-landed <pr_number> [<pr_number> ...]     # 0 all landed, 4 not
    python scripts/github_wrapper.py call issues/get --path issue_number=5   # any record, by its operation ID
        # --path NAME=VALUE (owner and repo default to the origin in .git/config); --query NAME=VALUE (a name
        # repeated sends each value; an array parameter is NAME[]; a comma-list filter is one value, labels=bug,ui);
        # -f/--raw-field NAME=TEXT (a string body member); -F/--field NAME=JSON (a number, boolean, array, object,
        # null or quoted string); --raw-field-file NAME=PATH and --field-file NAME=PATH (the same, the TEXT or JSON
        # read from a UTF-8 file), all four kept in command-line order, a name given twice holding its last value; a
        # field file that is not JSON exits 2, naming the name and the path. A list prints as one JSON array of every
        # page's items, a JSON body as indented JSON, an empty body as nothing, any other body as its bytes unchanged.
        # An unknown operation, an undocumented parameter, a missing path parameter, and pulls/merge and issues/create
        # (use merge-pr and create-issue) are refused before any request: exit 2. So is a record of commands/call.py
        # DESTRUCTIVE_OPERATIONS, one that deletes, moves, archives or changes the visibility of the repository
        # (repos/delete, repos/transfer, repos/update with visibility, private or archived), deletes a branch, tag,
        # release, webhook, issue comment or workflow run (git/delete-ref: use delete-remote-branch), writes a
        # repository secret, or replaces an issue's label set (issues/update with labels: use update-issue); under
        # the test marker, one whose repo (given, or the origin's) starts with sff-test- is sent.
    python scripts/github_wrapper.py call markdown/render-raw --input README.md   # a body that is not JSON
        # --input FILE (- reads standard input): the request body, its bytes sent unchanged with the record's media
        # type, for repos/upload-release-asset (sent to uploads.github.com) and markdown/render-raw; --input for any
        # other operation, or together with -f/-F, --raw-field-file or --field-file, is refused before any request:
        # exit 2.
    python scripts/github_wrapper.py call graphql/pinIssue -F 'input={"issueId": "<node id>"}'   # a GraphQL record
        # -f NAME=TEXT and -F NAME=JSON give the document's variables; a mutation takes one, input, its input object,
        # whose IDs are a REST response's node_id or an id a GraphQL record printed. A connection prints as one
        # JSON array of every page's nodes, any other result as its data, both as indented JSON. --path, --query and a
        # variable the document does not declare (after, on a connection) are refused: exit 2.
        # The "Only in GraphQL" capabilities and their records:
        #   Repository discussions: graphql/Repository.discussions graphql/Repository.discussionCategories
        #     graphql/createDiscussion graphql/addDiscussionComment graphql/markDiscussionCommentAsAnswer
        #   Create, update, delete, copy or link a Projects v2 project: graphql/createProjectV2 graphql/copyProjectV2
        #     graphql/updateProjectV2 graphql/deleteProjectV2 graphql/linkProjectV2ToRepository
        #   Auto-merge on or off: graphql/enablePullRequestAutoMerge graphql/disablePullRequestAutoMerge
        #   Draft to ready and back: graphql/markPullRequestReadyForReview graphql/convertPullRequestToDraft
        #   Resolve review threads: graphql/PullRequest.reviewThreads graphql/resolveReviewThread
        #     graphql/unresolveReviewThread
        #   Hide comments: graphql/minimizeComment graphql/unminimizeComment
        #   Move an issue to another repo: graphql/transferIssue
        #   Pin an issue: graphql/pinIssue graphql/unpinIssue
        #   Revert a PR: graphql/revertPullRequest
        #   Read a merge queue, remove an entry: graphql/Repository.mergeQueue graphql/dequeuePullRequest
        #   Sponsors: graphql/createSponsorship graphql/createSponsorsTier
        #   Multi-file commit in one call: graphql/createCommitOnBranch
        #   Branch protection with wildcard patterns: graphql/createBranchProtectionRule
        # graphql/enablePullRequestAutoMerge (use merge-pr), graphql/createCommitOnBranch, graphql/revertPullRequest
        # and graphql/transferIssue are refused before any request: exit 2.

Free text: a file option (--title-file, --name-file, --description-file, approve-pr's --body-file,
--commit-message-file, --tick-file, --untick-file, --query-file, --reason-file, call's --raw-field-file and
--field-file) takes the text from a UTF-8 file, its byte-order mark and one final line end dropped and every other
character kept, so text holding quotes, a backtick, `$` or a line end reaches GitHub as written from any shell. The
path is read as given, relative to the working directory or absolute; `-` is the file named `-`. A file option given
with its inline option, neither of a required pair, and a file that cannot be read or is not UTF-8 each exit 2 before
any request, naming the option and the path; call's file members mix freely with -f and -F. The --body-file of
create-issue, update-issue, comment-issue and create-pr keeps its own reading: every byte of the file, and exit 1
beside --body.

Credentials: credentials/github-pat.txt (one-line PAT, gitignored).
The owner/repo are auto-detected from .git/config — do NOT hardcode them.
The framework root (issue #182): when the working directory's clone holds a root record (framework-root.json in its git
common directory, read by scripts/framework_settings.py `framework_roots`), the credentials file, the delivery
settings and scripts/merge_steward.py are the framework root's, named in full; .git/config and the steward's working
directory stay the working directory's. A record that names no usable root exits 2, naming the record.
The no-commit install (issue #172 design C3): where the working directory's clone records the mode no-commit
(framework-install-mode.json in its git common directory, read through scripts/install_mode.py beside this script), a
verb that writes the target's tracker or lands a pull request is refused after the test marker's refusal and before the
steward or any handler runs: label-add, label-remove, assign and their `issue` twins, comment-issue, update-issue,
create-issue, reopen-issue, checklist given --tick or --untick (or their file options), label create, approve-pr,
merge-pr, enqueue-pr, dequeue-pr, call of a record that is not a read record (a REST method GET, a GraphQL query) but
repos/create-for-authenticated-user and repos/create-in-org, whatever repository it names, and start-issue and
release-issue and their `issue` twins where the record names no claims place. It exits 2, nothing sent, with one line
naming the verb as typed, the no-commit mode and the record. create-pr is sent only where the record's disclosure
answer is not-required: required, and unasked (no answer recorded), refuse the same way, naming the answer and, for
unasked, the operator's install_mode.py set command. A record install_mode cannot read, or whose claims member is no
claims place, refuses these verbs, naming the record and its problem, and so does a failing import of install_mode.
Team mode (issue #191 design C3): where the no-commit record also names a claims place (its claims member, recorded by
install_mode.py set --claims) and no companion is bound (companion mode, below), start-issue, release-issue and
claim-check take, retire and read the claim label sff-claim-<N> on that repository and only read the target's issue,
and list-claims lists the place's claim labels. Before any of them runs, with nothing written: under the test marker a
place whose name does not start with sff-test- is refused, nothing sent; a place that is not <owner>/<name> is refused,
nothing sent; and the place and then the target are read with repos/get, a place whose id is the target's, or either
read failing or answering no integer id, refused. Each exits 2 with one line naming the verb and the place. The claim
check and the list verb read the record too (one git rev-parse process per read; a verb the no-commit refusal also
judges reads it twice): no record, a committed record, no claims place, an unreadable record or claims member and a
failing import leave them reading the target. Every other subcommand but a tracker verb (below) is classified from its
parsed arguments alone, reading no record and starting no process; no install_mode.py beside this script, a directory
git names no clone for, no record and a committed record change nothing.
Companion mode (issue #186 design C3): where the no-commit clone's root record also names a companion checkout
(written by install_mode.py companion bind, read by install_mode's bound_companion), every tracker verb runs its
committed body on the companion, the <owner>/<name> on github.com that the checkout's origin names, writes included
and no claims place read; every other subcommand, a pull-request verb, runs on the target as the two paragraphs above
leave it. The tracker verbs are the claim verbs, list-claims, label-add, label-remove, assign and their `issue` twins,
list-issues, get-issue, get-issue-comments, issue list, issue search, comment-issue, create-issue, update-issue,
reopen-issue, checklist, label create, and call of a tracker record, a REST record whose path is
/repos/{owner}/{repo}/issues or /repos/{owner}/{repo}/labels or lies under one of them; call of a tracker record names
the companion by default, and a read record is sent where its path values name. Before a tracker verb sends anything,
with nothing written: a checkout that is not the top of a git checkout, has no origin, or whose origin names no such
repository is refused, nothing sent; under the test marker a companion whose name does not start with sff-test- is
refused, nothing sent; a write call whose path values name another repository than the companion is refused, nothing
sent; a companion that is the target by name is refused, nothing sent; then the companion and the target are read with
repos/get, and equal ids, either read failing or answering no integer id, and a companion answering a full_name its
origin does not hold are refused. Each exits 2 with one line naming the verb and the companion, never the origin URL.
A tracker verb reads the mode record (one git rev-parse process per read; a verb the no-commit refusal also judges
reads it twice) in every install, and in companion mode the checkout's top and origin (two more): no install_mode.py,
a directory git names no clone for, no record, a committed record and no root record leave it on the target; a failing
import and an unreadable record refuse a tracker write as above and leave a tracker read on the target.

This wrapper is the project's mandated entry point for all GitHub API
operations (see .kiro/steering/use-git-wrapper-scripts.md). Direct use
of `gh`, `glab`, raw curl, or requests against api.github.com is
forbidden.

Layout: this script is the entry point beside its standard-library package `github_api/` (the two are copied together):
`github_api/transport.py` sends every request, `github_api/registry.py` and `github_api/families/` hold the operation
records, and `github_api/commands/` holds the subcommands, `commands/call.py` (the operation call) among them. A
subcommand is added as a module of `github_api/commands/` that defines `register(subparsers)`: it adds its parsers and
sets each one's `handler` default to a function called as `handler(transport=..., owner=..., repo=..., args=...)`, which
returns None (exit 0) or an exit code. Every module there whose name does not start with `_` is discovered, so no list
names them. The delivery verbs stay in this script and delegate to scripts/merge_steward.py; only they read a setting,
`delivery.host`, through the settings accessor scripts/framework_settings.py beside this script. A `GitHubAPIError`
exits 1; a usage error, a credential refusal, a repository refusal, a refused delivery setting, a refused `call`, a
no-commit refusal, a claims-place refusal or a companion refusal exits 2. While the test marker, the
interpreter option `-X sff_test_marker`, is set, an origin whose repository name does not start with `sff-test-` is
refused before any subcommand runs, the delivery verbs and `call` included: nothing is sent, exit 2. `call` refuses a
record of `commands/call.py` `DESTRUCTIVE_OPERATIONS` (for `repos/update` and `issues/update`, a call that gives a
member its entry names) unless the marker is set and the call's `repo`, given or the origin's, starts with
`sff-test-`. The marker and the prefix are defined in `github_api/commands/_common.py`.
A verb of an existing group is added by that group's module, as `commands/claim.py` adds `issue search` from
`commands/_issue_search.py` and `issue list` from `commands/_issue_list.py`.
"""

from __future__ import annotations

import argparse
import configparser
import http.client
import importlib
import json
import logging
import pkgutil
import re
import socket
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

if str(Path(__file__).resolve().parent) not in sys.path:
    # Run as `python scripts/github_wrapper.py`, the interpreter already put this directory first; loaded by path
    # (`importlib.util.spec_from_file_location`), it did not. Either way the package beside the script imports, and so
    # does the settings accessor, scripts/framework_settings.py: every verb reads it through `framework_roots`, once
    # in `main` (issue #182 design D3, D7), and only the delivery verbs read a setting (issue #91 D9).
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import framework_settings
from github_api import registry

# The test marker (`-X sff_test_marker`, which CPython maps to `True` in `sys._xoptions`) and the prefix of the forge
# suites' throwaway repositories are defined once, in `github_api/commands/_common.py`, which `call` reads too (issue
# #79 design D3). While the marker is set, only an origin whose repository name starts with
# `EPHEMERAL_REPOSITORY_PREFIX` is served.
from github_api.commands._common import EPHEMERAL_REPOSITORY_PREFIX, TEST_MARKER_OPTION, marker_set

# The handlers the no-commit refusal finds a verb by (issue #172 design C3 step 1), and the destinations it reads:
# the modules are the ones `_discover_command_modules` imports, so each handler is the one the parser carries. The
# claims place it answers in team mode (issue #191 design C3) is claim.py's `ClaimsRepository`, stored on the parsed
# arguments as `DEST_CLAIMS_PLACE`. The tracker class of issue #186 design C3 finds its verbs by handler the same way,
# the `issue list` and `issue search` handlers among them, and reads a `call`'s path values as `cmd_call` reads them.
from github_api.commands._issue_list import cmd_issue_list
from github_api.commands._issue_search import cmd_issue_search
from github_api.commands.call import ARG_OPERATION_ID, ARG_PATH, cmd_call, path_values
from github_api.commands.claim import (
    CMD_ISSUE_GROUP,
    DEST_CLAIMS_PLACE,
    DEST_ISSUE_SUBCOMMAND,
    PLACE_SEPARATOR,
    ClaimsRepository,
    cmd_assign,
    cmd_claim_check,
    cmd_issue_claims,
    cmd_label_add,
    cmd_label_remove,
    cmd_release_issue,
    cmd_start_issue,
)
from github_api.commands.issues import (
    DEST_TICK,
    DEST_UNTICK,
    cmd_checklist,
    cmd_comment_issue,
    cmd_create_issue,
    cmd_get_issue,
    cmd_get_issue_comments,
    cmd_list_issues,
    cmd_reopen_issue,
    cmd_update_issue,
)
from github_api.commands.label import DEST_LABEL_SUBCOMMAND, GROUP_LABEL, cmd_label_create
from github_api.commands.pulls import cmd_approve_pr, cmd_create_pr, cmd_merge_pr
from github_api.errors import GitHubAPIError
from github_api.transport import METHOD_GET, Transport

#: The directory the framework's files are read under (issue #182, design D7, D8): `Path()`, the working directory,
#: until `main` binds the framework root `framework_settings.framework_roots` resolves (`_bind_framework_root`), so with
#: no root record every path and every message is as before. `CREDENTIALS_FILE` and `STEWARD_SCRIPT` lie under it.
FRAMEWORK_ROOT = Path()
CREDENTIALS_RELATIVE = Path("credentials") / "github-pat.txt"
CREDENTIALS_FILE = FRAMEWORK_ROOT / CREDENTIALS_RELATIVE
PLACEHOLDER = "PASTE_YOUR_GITHUB_PAT_HERE"

#: The target clone's own state: always the working directory's (issue #182, AC-2.2).
GIT_CONFIG_FILE = Path(".git") / "config"
ORIGIN_SECTION = 'remote "origin"'
ORIGIN_URL_KEY = "url"
GITHUB_REPOSITORY_PATTERN = re.compile(r"github\.com[:/]([^/]+)/([^/.]+)(?:\.git)?/?$")
#: A remote URL's optional scheme, then its authority (RFC 3986: up to the first `/`, `?` or `#`); an scp-like remote
#: (`git@github.com:o/r.git`) has no scheme and its authority runs to the first `/`.
URL_AUTHORITY_PATTERN = re.compile(r"^(?:[A-Za-z][A-Za-z0-9+.-]*://)?([^/?#]*)")
USERINFO_SEPARATOR = "@"

COMMANDS_PACKAGE = "github_api.commands"
MODULE_SEPARATOR = "."
PRIVATE_MODULE_PREFIX = "_"
DEST_COMMAND = "command"
HOST_GITHUB = "github"

STREAM_ENCODING = "utf-8"
STREAM_ERRORS = "replace"
LOG_FORMAT = "%(levelname)s: %(message)s"
JSON_INDENT = 2

EXIT_OK = 0
EXIT_API_ERROR = 1
#: What a sent request raises when no answer arrives: `http.client.RemoteDisconnected` and a reset are
#: `ConnectionError`s, a cut-short or malformed answer is an `http.client.HTTPException`, a read timeout is
#: `socket.timeout` (`TimeoutError` from Python 3.10). A handler's own file errors are other `OSError`s and stay out.
UNANSWERED_REQUEST_ERRORS = (http.client.HTTPException, ConnectionError, socket.timeout)
EXIT_REFUSED = 2  # a usage error (argparse's), a framework-root, credential, repository or delivery-setting refusal

logger = logging.getLogger("github_wrapper")


# The delivery verbs (`enqueue-pr`, `dequeue-pr`, `queue-status`) — a REFERENCE IMPLEMENTATION, wired as-is in
# main(); test/test_wrapper_delivery.py (src/payload/test/test_wrapper_delivery.py) pins it.
STEWARD_RELATIVE = Path("scripts") / "merge_steward.py"
STEWARD_SCRIPT = FRAMEWORK_ROOT / STEWARD_RELATIVE
DELIVERY_VERBS = {
    "enqueue-pr": "enqueue",
    "dequeue-pr": "dequeue",
    "queue-status": "status",
    "wait-landed": "wait-landed",  # the session's bounded wait for its PR to land (0 landed, 10 returned, 11 re-issue)
    "check-handoff": "check-handoff",  # may the issue be handed off? (0 yes, 4 no — the reasons are printed)
    "check-landed": "check-landed",  # have all these PRs landed? (0 yes, 4 no — one line per PR that has not)
}
EXIT_DELIVERY_ELSEWHERE = 2

CMD_ENQUEUE_PR = "enqueue-pr"
CMD_DEQUEUE_PR = "dequeue-pr"
CMD_QUEUE_STATUS = "queue-status"
#: The delivery verbs whose argv after the subcommand is handed to the steward unparsed, so the steward's parser is
#: their only argument definition (DL-001).
UNPARSED_DELIVERY_VERBS = frozenset({"wait-landed", "check-handoff", "check-landed"})
STEWARD_REASON = "--reason"
#: `dequeue-pr`'s file option beside `--reason` (issue #187 design D5): the wrapper keeps the PATH, never reads the
#: file, and hands the steward `--reason-file <path>`, so the reason's text crosses no argv; the steward reads it.
STEWARD_REASON_FILE = "--reason-file"
DEST_REASON_FILE = "reason_file"
METAVAR_PATH = "PATH"
STEWARD_JSON = "--json"

# The no-commit refusal (issue #172 design C3): what `_no_commit_kind` answers for a parsed subcommand. Issue #191
# design C3 adds the claims kinds: `CLAIMS_WRITE`, the start and release verbs, which a no-commit install refuses unless
# its record names a claims place, and `CLAIMS_READ`, the claim check and the list verb, which read the place there.
REFUSED = "refused"
OPENS_PULL = "opens-pull"
CLAIMS_WRITE = "claims-write"
CLAIMS_READ = "claims-read"
#: The refused verbs of the requirements' Glossary, found by the handler their parser carries, so a flat verb and its
#: nested twin (`label-add`, `issue label-add`) are one entry; the delivery verbs that hand a pull request to the queue
#: or take it out have no handler and are found by name. `checklist` and `call` are judged by their arguments.
REFUSED_HANDLERS: FrozenSet[object] = frozenset(
    {
        cmd_label_add,
        cmd_label_remove,
        cmd_assign,
        cmd_comment_issue,
        cmd_update_issue,
        cmd_create_issue,
        cmd_reopen_issue,
        cmd_label_create,
        cmd_approve_pr,
        cmd_merge_pr,
    }
)
REFUSED_DELIVERY_VERBS = frozenset({CMD_ENQUEUE_PR, CMD_DEQUEUE_PR})
OPENS_PULL_HANDLERS: FrozenSet[object] = frozenset({cmd_create_pr})
#: Issue #191 design C3 § Classification, by handler as `REFUSED_HANDLERS` is, so both spellings of a verb are one.
CLAIMS_WRITE_HANDLERS: FrozenSet[object] = frozenset({cmd_start_issue, cmd_release_issue})
CLAIMS_READ_HANDLERS: FrozenSet[object] = frozenset({cmd_claim_check, cmd_issue_claims})
ATTRIBUTE_HANDLER = "handler"
#: The `checklist` options that write the issue, each shared with its file option (`--tick-file`, `--untick-file`).
CHECKLIST_WRITE_DESTS: Tuple[str, ...] = (DEST_TICK, DEST_UNTICK)
#: Rule 9's companion creations, the `call` records a no-commit install sends though they are no read record.
NO_COMMIT_EXEMPT_OPERATIONS = frozenset({"repos/create-for-authenticated-user", "repos/create-in-org"})
#: How a GraphQL read record's document starts, its leading blanks stripped.
GRAPHQL_QUERY_KEYWORD = "query"
#: The groups whose chosen verb a refusal names after the group's own word, as typed (`issue start`, `label create`).
NESTED_VERB_DESTS: Mapping[str, str] = {CMD_ISSUE_GROUP: DEST_ISSUE_SUBCOMMAND, GROUP_LABEL: DEST_LABEL_SUBCOMMAND}
VERB_SEPARATOR = " "
#: The mode script beside this one (`src/payload/scripts/install_mode.py`), imported where a verb needs the mode.
INSTALL_MODE_MODULE = "install_mode"
NO_COMMIT_REFUSAL = (
    "{verb}: this clone is a no-commit install ({record}): a work session writes nothing to the target's tracker and "
    "lands no pull request; nothing was sent"
)
DISCLOSURE_REQUIRED_REFUSAL = (
    "{verb}: this clone records the disclosure answer required ({record}): the operator discloses and opens this pull "
    "request by hand; nothing was sent"
)
DISCLOSURE_UNASKED_REFUSAL = (
    "{verb}: this clone records the disclosure answer unasked ({record}): the operator records it with python "
    "scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent"
)
#: A mode record `install_mode` cannot read (AC-1.2): `{problem}` is its `ModeRecordError`, which names the record.
UNREADABLE_RECORD_REFUSAL = "{verb}: {problem}; nothing was sent"
IMPORT_FAILED_REFUSAL = (
    "{verb}: the install mode cannot be read: importing {module} raised {kind}: {error}; nothing was sent"
)
# The claims place's refusals (issue #191 design C3 steps 4 to 6), each raised before any write; `{place}` is the
# recorded place, `{record}` the mode record.
CLAIMS_MARKER_REFUSAL = (
    "{verb}: the test marker (-X {option}) is set and the claims place {place} is not an {prefix}* repository; "
    "nothing was sent"
)
CLAIMS_FORM_REFUSAL = "{verb}: the claims place {place} ({record}) is not a repository <owner>/<name>; nothing was sent"
CLAIMS_TARGET_REFUSAL = (
    "{verb}: the claims place {place} ({record}) is the target; a team's claims live in a repository that is not the "
    "target; nothing was written"
)
CLAIMS_UNCOMPARED_REFUSAL = (
    "{verb}: the claims place {place} ({record}) could not be compared with the target: {problem}; nothing was written"
)
#: What the comparison says of a `repos/get` answer that holds no integer `id`, and of a read that got no answer.
NO_INTEGER_ID = "the read of {which} answered no integer {field}"
NO_ANSWER = "the read of {which} got no answer: {kind}: {error}"
WHICH_PLACE = "the claims place"
WHICH_TARGET = "the target"
#: A claims place GitHub can name: exactly two parts, neither `.` nor `..` (`registry._encode_path_value` refuses
#: those as a path segment).
PLACE_PARTS = 2
DOT_PARTS = frozenset({".", ".."})
#: The target check of design C3 step 6 (DL-015): `repos/get` of each repository, compared by `id`
#: (docs/api-reference/github/rest/repos.md "Get a repository").
OP_REPOS_GET = "repos/get"
PATH_OWNER = "owner"
PATH_REPO = "repo"
FIELD_ID = "id"

# The companion route (issue #186 design C3 and § The verb routing table).
#: The tracker verbs' handlers, found by the handler their parser carries as `REFUSED_HANDLERS` finds a verb, so a flat
#: verb and its `issue` twin are one entry; `call` is a tracker verb for a tracker record only (`_is_tracker_record`).
TRACKER_HANDLERS: FrozenSet[object] = frozenset(
    {
        cmd_start_issue,
        cmd_release_issue,
        cmd_claim_check,
        cmd_issue_claims,
        cmd_label_add,
        cmd_label_remove,
        cmd_assign,
        cmd_list_issues,
        cmd_get_issue,
        cmd_get_issue_comments,
        cmd_issue_list,
        cmd_issue_search,
        cmd_comment_issue,
        cmd_create_issue,
        cmd_update_issue,
        cmd_reopen_issue,
        cmd_checklist,
        cmd_label_create,
    }
)
#: A tracker record's path is one of these, or starts with one of them followed by `RECORD_PATH_SEPARATOR`.
TRACKER_PATH_ROOTS: Tuple[str, ...] = ("/repos/{owner}/{repo}/issues", "/repos/{owner}/{repo}/labels")
RECORD_PATH_SEPARATOR = "/"
#: The kinds of `_no_commit_kind` that make a tracker verb a tracker write; every other tracker verb is a tracker read.
TRACKER_WRITE_KINDS = frozenset({REFUSED, CLAIMS_WRITE})
#: The one host a GitHub companion's `origin` may name (design § Data).
GITHUB_HOST = "github.com"
# The companion refusals of design § Error handling: `{checkout}` the companion checkout, POSIX-style, `{companion}`
# the `<owner>/<repo>` its `origin` names, `{named}` what a `call`'s path values name.
COMPANION_UNNAMED_REFUSAL = "{verb}: the companion {checkout} cannot be named: {problem}; nothing was sent"
NO_REPOSITORY_ON_THE_HOST = "its origin names no repository on {host}"
COMPANION_MARKER_REFUSAL = (
    "{verb}: the test marker (-X {option}) is set and the companion {companion} is not an {prefix}* repository; "
    "nothing was sent"
)
COMPANION_DESTINATION_REFUSAL = (
    "{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; "
    "nothing was sent"
)
COMPANION_TARGET_REFUSAL = "{verb}: the companion {checkout} ({companion}) is the target; nothing was written"
COMPANION_UNCOMPARED_REFUSAL = (
    "{verb}: the companion {checkout} ({companion}) could not be compared with the target: {problem}; nothing was "
    "written"
)
#: C3 step 6's problems of the companion's own answer (DL-012): a name its `origin` does not hold, or none as a string.
NAME_NOT_HELD = "it answers as {name}, a name its origin does not hold"
NO_STRING_NAME = "the read of {which} answered no string {field}"
WHICH_COMPANION = "the companion"
#: The `<owner>/<name>` a `repos/get` answer gives, a member of its `full-repository` body
#: (docs/api-reference/github/rest/repos.md "Get a repository"; docs.github.com names it a required string).
FIELD_FULL_NAME = "full_name"


# The entry script's own value classes are `NamedTuple`s, immutable as a frozen dataclass is: loaded by path with no
# `sys.modules` entry (`importlib.util.spec_from_file_location`, as the delivery tests load it), a dataclass of this
# module fails on Python 3.14, whose `dataclasses._is_type` reads `sys.modules[cls.__module__]` for a string annotation.


class Route(NamedTuple):
    """Issue #186 design C3: where a subcommand's handler runs. `owner` and `repo` are the repository `_run_command`
    hands it, the target's or the companion's; `claims_place` is what `main` stores on the parsed arguments as
    `DEST_CLAIMS_PLACE`, the team's place on the target's route in team mode and None on every other route."""

    owner: str
    repo: str
    claims_place: Optional[ClaimsRepository]

    @property
    def full_name(self) -> str:
        """How a refusal names the repository: `<owner>/<repo>`."""
        return f"{self.owner}{PLACE_SEPARATOR}{self.repo}"


class Comparison(NamedTuple):
    """What `_compare_with_target` read (issue #191 design C3 step 6, issue #186 design C3 step 6): whether the
    repository it read first is the target, their `id`s being equal, and that repository's `repos/get` answer, from
    which the companion's caller reads the name it answers, so no third read is sent."""

    same: bool
    answer: Mapping[str, Any]


def _bind_framework_root() -> None:
    """Resolve the working directory's framework root once (issue #182, design D3, D7) and read the framework's files
    under it from then on: `FRAMEWORK_ROOT`, `CREDENTIALS_FILE` and `STEWARD_SCRIPT` are rebound, as
    `merge_steward.configure_references` rebinds its pattern, and the delivery settings follow `FRAMEWORK_ROOT`
    (`_settings_root`). `GIT_CONFIG_FILE` and the steward's working directory stay the working directory's. Not
    configured, the root is `Path()` and every path is as before (design D8). A root record that names no usable root
    raises `GitHubAPIError` with the accessor's message, which names the record and the path it holds."""
    global FRAMEWORK_ROOT, CREDENTIALS_FILE, STEWARD_SCRIPT
    try:
        roots = framework_settings.framework_roots(start=Path.cwd(), default=Path())
    except framework_settings.SettingsError as exc:
        raise GitHubAPIError(message=str(exc)) from None
    FRAMEWORK_ROOT = roots.framework
    CREDENTIALS_FILE = FRAMEWORK_ROOT / CREDENTIALS_RELATIVE
    STEWARD_SCRIPT = FRAMEWORK_ROOT / STEWARD_RELATIVE


def _settings_root() -> Path:
    """The root the settings accessor reads the delivery settings under: `FRAMEWORK_ROOT` anchored at the working
    directory, so the working directory itself until `main` binds a framework root, which is absolute."""
    return Path.cwd() / FRAMEWORK_ROOT


def steward_delegate(verb: str, args: list[str], token: str, host: str) -> int:
    """Run the project's merge steward for one delivery verb and return its exit code (0 accepted, 4 refused
    with the reason printed, 1 host error, 2 usage). This wrapper's own token goes to the steward on STDIN —
    never in argv, a URL, an environment variable or a second credential file. The queue lives on ONE host, the
    setting `delivery.host` (unset: github), read through scripts/framework_settings.py: on any other — a host kept
    as a read-only archive or mirror — every delivery verb refuses, because no PR lands there. A settings error is
    logged, naming the verb, and returns `EXIT_REFUSED`; the steward is not run. The settings and `STEWARD_SCRIPT`
    are the framework root's (`_bind_framework_root`); the steward runs in the working directory, the target."""
    try:
        settings = framework_settings.read_settings(
            root=_settings_root(), namespaces=(framework_settings.NAMESPACE_DELIVERY,)
        )
    except framework_settings.SettingsError as exc:
        logger.error("%s: %s", verb, exc)
        return EXIT_REFUSED
    primary = str(settings.value(key=framework_settings.KEY_DELIVERY_HOST) or HOST_GITHUB)
    if primary != host:
        logger.error(
            "%s: the merge queue lives on %s (%s, %s), not on this %s host; enqueue the PR there",
            verb,
            primary,
            framework_settings.KEY_DELIVERY_HOST,
            settings.origin(key=framework_settings.KEY_DELIVERY_HOST),
            host,
        )
        return EXIT_DELIVERY_ELSEWHERE
    import subprocess  # nosec B404  # the project's own steward script, a fixed argv, never a shell

    command = [sys.executable, str(STEWARD_SCRIPT), "--token-stdin", DELIVERY_VERBS[verb], *args]
    return subprocess.run(command, input=token + "\n", text=True, check=False).returncode  # nosec B603  # fixed argv


def _one_token(*, data: bytes, refusal: str) -> str:
    """The token `data` holds, its outer whitespace stripped (the fork's `_one_token`).

    `data` holds one token when it decodes as UTF-8 and, its outer whitespace stripped, holds no whitespace, no
    non-printable and no non-ASCII character, so that a second pasted line or a pair of smart quotes never reaches a
    request's `Authorization` header. Anything else raises `GitHubAPIError(refusal)`, a message that names the source
    and none of `data`; the decode error is raised again `from None`, because its own message names a byte and its
    position. An empty `data` gives the empty string, which the caller refuses in its own words.
    """
    try:
        token = data.decode(encoding="utf-8").strip()
    except UnicodeDecodeError:
        raise GitHubAPIError(message=refusal) from None
    if any(ch.isspace() or not ch.isprintable() or not ch.isascii() for ch in token):
        raise GitHubAPIError(message=refusal)
    return token


def _load_token() -> str:
    """The token in `CREDENTIALS_FILE`, the wrapper's only credential source, refusing a file that is missing, holds
    the placeholder or is not one token (`_one_token`). Each refusal names the file and none of its contents."""
    if not CREDENTIALS_FILE.exists():
        raise GitHubAPIError(
            message=f"Missing credentials file: {CREDENTIALS_FILE}. Create it and paste your GitHub PAT (one line)."
        )
    not_one_token_message = (
        f"{CREDENTIALS_FILE} does not hold a single token. Paste only your GitHub PAT, on one line, into this file."
    )
    token = _one_token(data=CREDENTIALS_FILE.read_bytes(), refusal=not_one_token_message)
    if not token or token == PLACEHOLDER:
        raise GitHubAPIError(
            message=f"{CREDENTIALS_FILE} still contains the placeholder. Paste a real GitHub PAT into this file."
        )
    return token


def _without_userinfo(*, url: str) -> str:
    """`url` with its userinfo removed — the authority's text up to and including its last `@`, a bare token
    included — so a refusal can name a remote URL without the credential it may carry."""
    match = URL_AUTHORITY_PATTERN.match(string=url)
    if match is None or USERINFO_SEPARATOR not in match.group(1):
        return url
    host = match.group(1).rpartition(USERINFO_SEPARATOR)[2]
    return f"{url[: match.start(1)]}{host}{url[match.end(1) :]}"


def _detect_repo() -> Tuple[str, str]:
    """(owner, repo) of the `origin` remote in .git/config, parsed as the fork parses it.

    A missing .git/config, a missing `origin` and an origin URL that names no GitHub repository each raise
    `GitHubAPIError`; the last names .git/config and the URL without its userinfo, never the URL as written. The file
    is read without interpolation: git gives `%` no meaning, and an interpolation error would quote the URL's text.
    """
    if not GIT_CONFIG_FILE.exists():
        raise GitHubAPIError(message="Not a git repository (no .git/config found).")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(filenames=GIT_CONFIG_FILE)
    if ORIGIN_SECTION not in parser:
        raise GitHubAPIError(message="No 'origin' remote configured in .git/config.")
    url = parser[ORIGIN_SECTION][ORIGIN_URL_KEY]
    match = GITHUB_REPOSITORY_PATTERN.search(string=url)
    if not match:
        shown = _without_userinfo(url=url)
        raise GitHubAPIError(message=f"Could not parse GitHub owner/repo from the origin URL in .git/config: {shown}")
    return match.group(1), match.group(2)


#: Whether this interpreter was started with `-X sff_test_marker`: the package's `marker_set` (issue #79 design D3).
_test_marker_set = marker_set


def _refuse_unless_ephemeral(*, owner: str, repo: str) -> None:
    """Raise `GitHubAPIError` when the test marker is set and `repo` does not start with `EPHEMERAL_REPOSITORY_PREFIX`;
    return at once without the marker. `owner` and `repo` are `_detect_repo`'s groups; the refusal names the owner
    after its last `@` (the idiom of `_without_userinfo`), because the owner group of an origin whose userinfo ends in
    `github.com:` holds the rest of that userinfo."""
    if not _test_marker_set() or repo.startswith(EPHEMERAL_REPOSITORY_PREFIX):
        return
    shown = owner.rpartition(USERINFO_SEPARATOR)[2]
    raise GitHubAPIError(
        message=(
            f"The test marker (-X {TEST_MARKER_OPTION}) is set and the origin names {shown}/{repo}, which is not an "
            f"{EPHEMERAL_REPOSITORY_PREFIX}* repository; nothing was sent"
        )
    )


def _call_kind(*, args: argparse.Namespace) -> Optional[str]:
    """Issue #172 design C3 step 1 for `call`: `REFUSED` unless the record is a read record or one of
    `NO_COMMIT_EXEMPT_OPERATIONS`. The record is looked up as `cmd_call` looks it up (`registry.graphql_lookup` for a
    `graphql/` ID, else `registry.lookup`); a REST record reads when its method is `GET`, a GraphQL record when its
    document, leading blanks stripped, starts with `query`. An ID no record declares gives None: `cmd_call` refuses it
    with exit 2 before any request."""
    operation_id = str(getattr(args, ARG_OPERATION_ID, ""))
    if operation_id in NO_COMMIT_EXEMPT_OPERATIONS:
        return None
    try:
        if operation_id.startswith(registry.GRAPHQL_ID_PREFIX):
            document = registry.graphql_lookup(operation_id=operation_id).document
            reads = document.lstrip().startswith(GRAPHQL_QUERY_KEYWORD)
        else:
            reads = registry.lookup(operation_id=operation_id).method == METHOD_GET
    except ValueError:
        return None
    return None if reads else REFUSED


def _no_commit_kind(*, args: argparse.Namespace) -> Optional[str]:
    """Issue #172 design C3 step 1: `REFUSED` for a refused verb of the requirements' Glossary, `OPENS_PULL` for
    `create-pr`, `CLAIMS_WRITE` for the start and release verbs and `CLAIMS_READ` for the claim check and the list verb
    (issue #191 design C3 § Classification), None for every other subcommand, the unparsed delivery verbs
    (`Namespace(command=verb)`) included. A verb is found by its parser's `handler` (`REFUSED_HANDLERS`,
    `CLAIMS_WRITE_HANDLERS`, `CLAIMS_READ_HANDLERS`), `enqueue-pr` and `dequeue-pr` by name; `checklist` is `REFUSED`
    given a tick or an untick, in either form, and `call` is judged by its record (`_call_kind`). It reads no record
    and starts no process."""
    if args.command in REFUSED_DELIVERY_VERBS:
        return REFUSED
    handler = getattr(args, ATTRIBUTE_HANDLER, None)
    if handler in REFUSED_HANDLERS:
        return REFUSED
    if handler in OPENS_PULL_HANDLERS:
        return OPENS_PULL
    if handler in CLAIMS_WRITE_HANDLERS:
        return CLAIMS_WRITE
    if handler in CLAIMS_READ_HANDLERS:
        return CLAIMS_READ
    if handler is cmd_checklist:
        writes = any(getattr(args, dest, None) is not None for dest in CHECKLIST_WRITE_DESTS)
        return REFUSED if writes else None
    if handler is cmd_call:
        return _call_kind(args=args)
    return None


def _typed_verb(*, args: argparse.Namespace) -> str:
    """The subcommand's words as typed, joined by a space: the verb, and for a group of `NESTED_VERB_DESTS` the verb
    chosen in it (`issue start`)."""
    words = [str(args.command)]
    nested = NESTED_VERB_DESTS.get(words[0])
    if nested is not None and getattr(args, nested, None) is not None:
        words.append(str(getattr(args, nested)))
    return VERB_SEPARATOR.join(words)


def _install_mode_module(*, verb: str) -> Optional[ModuleType]:
    """Issue #172 design C3 step 2: the `install_mode` beside this script, imported at the point of use with a plain
    import statement, so the wrapper's import scan (`test/test_github_wrapper_coverage.py`) sees it; None where there is
    none (an install older than #177). Any other failure of the import raises `GitHubAPIError` naming `verb` and the
    import error."""
    try:
        import install_mode
    except ModuleNotFoundError as error:
        if error.name == INSTALL_MODE_MODULE:
            return None
        failure: Exception = error
    except Exception as error:  # the import ran install_mode's own code: whatever it raised refuses the verb
        failure = error
    else:
        return install_mode
    raise GitHubAPIError(
        message=IMPORT_FAILED_REFUSAL.format(
            verb=verb, module=INSTALL_MODE_MODULE, kind=type(failure).__name__, error=failure
        )
    )


def _refuse_undisclosed(*, verb: str, record: str, disclosure: str, install_mode: ModuleType) -> None:
    """Issue #172 design C3 step 4 (AC-6.4): return for the disclosure answer `not-required`; raise `GitHubAPIError`
    naming the answer for `required`, and naming it and the operator's `set` command for `unasked`."""
    if disclosure == install_mode.DISCLOSURE_NOT_REQUIRED:
        return
    required = disclosure == install_mode.DISCLOSURE_REQUIRED
    template = DISCLOSURE_REQUIRED_REFUSAL if required else DISCLOSURE_UNASKED_REFUSAL
    raise GitHubAPIError(message=template.format(verb=verb, record=record))


def _install_mode_for(*, kind: str, verb: str) -> Optional[ModuleType]:
    """`_install_mode_module` for a verb of `kind`; an import that fails refuses every kind but `CLAIMS_READ`, for which
    it gives None, so the claim check and the list verb read the target (issue #191 design C3 step 1)."""
    try:
        return _install_mode_module(verb=verb)
    except GitHubAPIError:
        if kind == CLAIMS_READ:
            return None
        raise


def _repository_answer(*, transport: Transport, owner: str, repo: str, which: str) -> Mapping[str, Any]:
    """The answer `repos/get` gives for `owner`/`repo`, a JSON object holding an integer `id`. A failed read raises the
    transport's `GitHubAPIError`; a read that got no answer (`UNANSWERED_REQUEST_ERRORS`), and an answer holding no
    integer `id`, raise `GitHubAPIError` naming `which` repository was read."""
    try:
        answer = registry.call(
            transport=transport, operation_id=OP_REPOS_GET, path_params={PATH_OWNER: owner, PATH_REPO: repo}
        )
    except UNANSWERED_REQUEST_ERRORS as error:
        raise GitHubAPIError(message=NO_ANSWER.format(which=which, kind=type(error).__name__, error=error)) from None
    identifier = answer.get(FIELD_ID) if isinstance(answer, dict) else None
    if not isinstance(identifier, int) or isinstance(identifier, bool):
        raise GitHubAPIError(message=NO_INTEGER_ID.format(which=which, field=FIELD_ID))
    checked: Mapping[str, Any] = answer
    return checked


def _compare_with_target(
    *, token: str, owner: str, repo: str, which: str, target_owner: str, target_repo: str
) -> Comparison:
    """The target check both callers use (issue #191 design C3 step 6, DL-015; issue #186 design C3 step 6): read
    `owner`/`repo`, the repository `which` names, and then the target `target_owner`/`target_repo` with `repos/get`,
    through a `Transport` holding `token`, and compare their `id`s. A read that fails, gets no answer or answers no
    integer `id` raises `GitHubAPIError` naming the problem (`_repository_answer`), and nothing is read after it. The
    transport follows a renamed repository's redirect, so a former name of the target reads the target."""
    transport = Transport(token=token)
    first = _repository_answer(transport=transport, owner=owner, repo=repo, which=which)
    target = _repository_answer(transport=transport, owner=target_owner, repo=target_repo, which=WHICH_TARGET)
    return Comparison(same=first[FIELD_ID] == target[FIELD_ID], answer=first)


def _refuse_the_target_as_claims(
    *, verb: str, record: str, place: ClaimsRepository, owner: str, repo: str, token: str
) -> None:
    """Issue #191 design C3 step 6 (DL-015): `_compare_with_target` of the claims place, and raise `GitHubAPIError`
    where it is the target, or where a read fails, gets no answer or answers no integer `id`. The name the place
    answers is not judged: that check is the companion's (issue #186 DL-012)."""
    try:
        comparison = _compare_with_target(
            token=token, owner=place.owner, repo=place.repo, which=WHICH_PLACE, target_owner=owner, target_repo=repo
        )
    except GitHubAPIError as error:
        problem = str(error)
    else:
        if not comparison.same:
            return
        raise GitHubAPIError(message=CLAIMS_TARGET_REFUSAL.format(verb=verb, place=place.full_name, record=record))
    raise GitHubAPIError(
        message=CLAIMS_UNCOMPARED_REFUSAL.format(verb=verb, place=place.full_name, record=record, problem=problem)
    )


def _claims_repository(*, verb: str, record: str, place: str, owner: str, repo: str, token: str) -> ClaimsRepository:
    """Issue #191 design C3 steps 4 to 7: the recorded claims `place` as a `ClaimsRepository`, or `GitHubAPIError`.
    With the test marker set, a place whose last `/`-separated part does not start with `EPHEMERAL_REPOSITORY_PREFIX`
    is refused before anything is sent (AC-5.1); so is a place that is not exactly two parts, or has a `.` or `..`
    part (AC-2.5); then `_refuse_the_target_as_claims` reads both repositories."""
    parts = place.split(PLACE_SEPARATOR)
    if _test_marker_set() and not parts[-1].startswith(EPHEMERAL_REPOSITORY_PREFIX):
        raise GitHubAPIError(
            message=CLAIMS_MARKER_REFUSAL.format(
                verb=verb, option=TEST_MARKER_OPTION, place=place, prefix=EPHEMERAL_REPOSITORY_PREFIX
            )
        )
    if len(parts) != PLACE_PARTS or any(part in DOT_PARTS for part in parts):
        raise GitHubAPIError(message=CLAIMS_FORM_REFUSAL.format(verb=verb, place=place, record=record))
    claims = ClaimsRepository(owner=parts[0], repo=parts[1])
    _refuse_the_target_as_claims(verb=verb, record=record, place=claims, owner=owner, repo=repo, token=token)
    return claims


def _recorded_place(*, kind: str, verb: str, record: str, clone: object, install_mode: ModuleType) -> Optional[str]:
    """Issue #172 design C3 steps 2 to 4 and issue #191 design C3 steps 2 and 3, for a verb of `kind` in `clone`: the
    claims place a claims verb goes on to check, or None where nothing more is checked; every refusal raises
    `GitHubAPIError`. A mode other than `no-commit` gives None (UB-1); a record `install_mode` cannot read refuses,
    naming the record and its problem (AC-1.2), and gives None for `CLAIMS_READ` (AC-2.5, DL-013). A `REFUSED` verb is
    refused (AC-1.1); `OPENS_PULL` reads the disclosure answer (`_refuse_undisclosed`, AC-6.4) and gives None. A claims
    verb reads the place (`read_claims`), its `ModeRecordError` treated as the mode's; with none recorded,
    `CLAIMS_WRITE` is refused as a refused verb is (UB-2) and `CLAIMS_READ` gets None."""
    try:
        if install_mode.read_mode(clone=clone) != install_mode.MODE_NO_COMMIT:
            return None
        if kind == REFUSED:
            raise GitHubAPIError(message=NO_COMMIT_REFUSAL.format(verb=verb, record=record))
        if kind == OPENS_PULL:
            disclosure = str(install_mode.read_disclosure(clone=clone))
            _refuse_undisclosed(verb=verb, record=record, disclosure=disclosure, install_mode=install_mode)
            return None
        place: Optional[str] = install_mode.read_claims(clone=clone)
    except install_mode.ModeRecordError as error:
        if kind == CLAIMS_READ:
            return None
        raise GitHubAPIError(message=UNREADABLE_RECORD_REFUSAL.format(verb=verb, problem=error.message)) from None
    if place is None and kind == CLAIMS_WRITE:
        raise GitHubAPIError(message=NO_COMMIT_REFUSAL.format(verb=verb, record=record))
    return place


def _refuse_no_commit(*, args: argparse.Namespace, owner: str, repo: str, token: str) -> Optional[ClaimsRepository]:
    """Issue #172 design C3, issue #191 design C3: raise `GitHubAPIError` when the working directory's clone is a
    no-commit install and the subcommand is a refused verb, opens a pull request the disclosure answer does not allow,
    or is a claims verb the record or its claims place refuses; return the claims place in team mode, else None.

    A subcommand `_no_commit_kind` answers None for returns at once. Otherwise the mode is read through `install_mode`
    (`Clone.at`, then `_recorded_place`): no such module and a directory git names no clone for return None (UB-1); a
    failing import refuses, naming it, but gives None for `CLAIMS_READ`, which then reads the target. A recorded
    claims place is checked and returned by `_claims_repository`; `owner`, `repo` and `token` are the target's and the
    wrapper's, for its reads."""
    kind = _no_commit_kind(args=args)
    if kind is None:
        return None
    verb = _typed_verb(args=args)
    install_mode = _install_mode_for(kind=kind, verb=verb)
    if install_mode is None:
        return None
    try:
        clone = install_mode.Clone.at(root=Path.cwd())
    except install_mode.NotAGitRepositoryError:
        return None
    record = str(clone.record_path)
    place = _recorded_place(kind=kind, verb=verb, record=record, clone=clone, install_mode=install_mode)
    if place is None:
        return None
    return _claims_repository(verb=verb, record=record, place=place, owner=owner, repo=repo, token=token)


def _is_tracker_record(*, operation_id: str) -> bool:
    """Issue #186 § The verb routing table: whether `operation_id` names a tracker record, a REST record whose path is
    one of `TRACKER_PATH_ROOTS` or starts with one of them followed by `/`. A `graphql/` ID, and an ID no record
    declares, name none; the record is looked up as `_call_kind` looks it up."""
    if operation_id.startswith(registry.GRAPHQL_ID_PREFIX):
        return False
    try:
        path = registry.lookup(operation_id=operation_id).path
    except ValueError:
        return False
    return any(path == root or path.startswith(f"{root}{RECORD_PATH_SEPARATOR}") for root in TRACKER_PATH_ROOTS)


def _is_tracker(*, args: argparse.Namespace) -> bool:
    """Issue #186 design C3: whether the parsed subcommand is a tracker verb, its parser's handler one of
    `TRACKER_HANDLERS` or `cmd_call` of a tracker record (`_is_tracker_record`); every other subcommand, the unparsed
    delivery verbs included, is a pull-request verb. It reads no record and starts no process."""
    handler = getattr(args, ATTRIBUTE_HANDLER, None)
    if handler is cmd_call:
        return _is_tracker_record(operation_id=str(getattr(args, ARG_OPERATION_ID, "")))
    return handler in TRACKER_HANDLERS


def _target_route(*, args: argparse.Namespace, owner: str, repo: str, token: str) -> Route:
    """Issue #186 design C3 step 1: the target's route, today's path, its claims place `_refuse_no_commit`'s
    answer."""
    return Route(owner=owner, repo=repo, claims_place=_refuse_no_commit(args=args, owner=owner, repo=repo, token=token))


def _companion_checkout(*, args: argparse.Namespace, verb: str) -> Optional[Tuple[ModuleType, Path]]:
    """Issue #186 design C3 step 2: `install_mode`, imported as `_install_mode_for` imports it, and the companion
    checkout it binds to the working directory's clone (`Clone.at`, `bound_companion`); None where there is no such
    module, no clone, or no companion (UB-1, UB-2). A failing import or an unreadable mode record refuses a tracker
    write with today's line and gives a tracker read None, so it reads the target as today; a root record naming no
    usable root raises `GitHubAPIError` with its message, as `_bind_framework_root` raises it."""
    writes = _no_commit_kind(args=args) in TRACKER_WRITE_KINDS
    try:
        install_mode = _install_mode_module(verb=verb)
    except GitHubAPIError:
        if writes:
            raise
        return None
    if install_mode is None:
        return None
    try:
        checkout: Optional[Path] = install_mode.bound_companion(clone=install_mode.Clone.at(root=Path.cwd()))
    except install_mode.NotAGitRepositoryError:
        return None
    except install_mode.ModeRecordError as error:
        if writes:
            raise GitHubAPIError(message=UNREADABLE_RECORD_REFUSAL.format(verb=verb, problem=error.message)) from None
        return None
    except install_mode.CompanionRecordError as error:
        raise GitHubAPIError(message=error.message) from None
    return None if checkout is None else (install_mode, checkout)


def _companion_named(*, verb: str, checkout: Path, install_mode: ModuleType) -> Route:
    """Issue #186 design C3 step 3 (AC-3.2): the companion's route, the `<owner>/<repo>` the checkout's `origin` names
    (`install_mode.companion_location`) on `GITHUB_HOST`, in exactly two parts. A checkout that is not the top of a
    git checkout or has no `origin`, and an `origin` naming no such repository, raise `GitHubAPIError`
    (`COMPANION_UNNAMED_REFUSAL`), which never holds the `origin` URL; nothing has been sent."""
    problem = NO_REPOSITORY_ON_THE_HOST.format(host=GITHUB_HOST)
    try:
        location = install_mode.companion_location(checkout=checkout)
    except install_mode.CompanionOriginError as error:
        location = None
        if error.problem != install_mode.ORIGIN_PROBLEM_NO_REPOSITORY:
            problem = error.problem
    if location is not None and location.host == GITHUB_HOST and len(location.parts) == PLACE_PARTS:
        return Route(owner=location.parts[0], repo=location.parts[1], claims_place=None)
    raise GitHubAPIError(
        message=COMPANION_UNNAMED_REFUSAL.format(verb=verb, checkout=checkout.as_posix(), problem=problem)
    )


def _refuse_an_untested_companion(*, verb: str, companion: Route) -> None:
    """Issue #186 design C3 step 4 (AC-8.1): with the test marker set, raise `GitHubAPIError`
    (`COMPANION_MARKER_REFUSAL`) where the companion's repository does not start with `EPHEMERAL_REPOSITORY_PREFIX`;
    nothing has been sent."""
    if not _test_marker_set() or companion.repo.startswith(EPHEMERAL_REPOSITORY_PREFIX):
        return
    raise GitHubAPIError(
        message=COMPANION_MARKER_REFUSAL.format(
            verb=verb, option=TEST_MARKER_OPTION, companion=companion.full_name, prefix=EPHEMERAL_REPOSITORY_PREFIX
        )
    )


def _refuse_another_destination(*, args: argparse.Namespace, verb: str, companion: Route) -> None:
    """Issue #186 design C3 step 5 (AC-3.1): for a `call` whose `_call_kind` is `REFUSED`, a tracker write, the `owner`
    and `repo` that `call.path_values` yields for its record and its `--path` values, the companion the default, must
    equal the companion's, case folded; otherwise raise `GitHubAPIError` (`COMPANION_DESTINATION_REFUSAL`) naming them
    as given. Nothing has been sent."""
    if getattr(args, ATTRIBUTE_HANDLER, None) is not cmd_call or _call_kind(args=args) != REFUSED:
        return
    operation = registry.lookup(operation_id=str(getattr(args, ARG_OPERATION_ID)))
    given = getattr(args, ARG_PATH, None) or ()
    values = path_values(operation=operation, given=given, owner=companion.owner, repo=companion.repo)
    named = f"{values.get(PATH_OWNER, companion.owner)}{PLACE_SEPARATOR}{values.get(PATH_REPO, companion.repo)}"
    if named.casefold() == companion.full_name.casefold():
        return
    raise GitHubAPIError(
        message=COMPANION_DESTINATION_REFUSAL.format(verb=verb, companion=companion.full_name, named=named)
    )


def _companion_name_problem(*, answer: Mapping[str, Any], companion: Route) -> Optional[str]:
    """Issue #186 design C3 step 6 (DL-012): why the companion's `repos/get` answer does not hold the name its `origin`
    names: no string `full_name`, or one that differs from the companion's, case folded; None where it holds it."""
    name = answer.get(FIELD_FULL_NAME)
    if not isinstance(name, str):
        return NO_STRING_NAME.format(which=WHICH_COMPANION, field=FIELD_FULL_NAME)
    if name.casefold() != companion.full_name.casefold():
        return NAME_NOT_HELD.format(name=name)
    return None


def _refuse_the_target_as_companion(
    *, verb: str, checkout: Path, companion: Route, owner: str, repo: str, token: str
) -> None:
    """Issue #186 design C3 step 6 (AC-3.2, DL-003): raise `GitHubAPIError` (`COMPANION_TARGET_REFUSAL`) for a companion
    whose name is the target's `owner`/`repo`, case folded, before any request; otherwise `_compare_with_target` of
    the companion, and raise it for equal `id`s, judged after both reads and before the name, and
    `COMPANION_UNCOMPARED_REFUSAL` for a read that fails, gets no answer or answers no integer `id`, and for a
    companion answer that does not hold its `origin`'s name (`_companion_name_problem`). Nothing is written."""
    shown = checkout.as_posix()
    target_refusal = COMPANION_TARGET_REFUSAL.format(verb=verb, checkout=shown, companion=companion.full_name)
    if companion.full_name.casefold() == f"{owner}{PLACE_SEPARATOR}{repo}".casefold():
        raise GitHubAPIError(message=target_refusal)
    problem: Optional[str] = None
    try:
        comparison = _compare_with_target(
            token=token,
            owner=companion.owner,
            repo=companion.repo,
            which=WHICH_COMPANION,
            target_owner=owner,
            target_repo=repo,
        )
    except GitHubAPIError as error:
        problem = str(error)
    else:
        if comparison.same:
            raise GitHubAPIError(message=target_refusal)
        problem = _companion_name_problem(answer=comparison.answer, companion=companion)
    if problem is None:
        return
    raise GitHubAPIError(
        message=COMPANION_UNCOMPARED_REFUSAL.format(
            verb=verb, checkout=shown, companion=companion.full_name, problem=problem
        )
    )


def _route(*, args: argparse.Namespace, owner: str, repo: str, token: str) -> Route:
    """Issue #186 design C3: where the parsed subcommand runs, `owner`/`repo` being the target (`_detect_repo`) and
    `token` the wrapper's. A pull-request verb gets the target's route (step 1, `_target_route`: AC-2.1, UB-4), and so
    does a tracker verb with no companion bound (step 2, `_companion_checkout`: UB-1, UB-2). In companion mode a
    tracker verb's companion is named (step 3, `_companion_named`), refused under the test marker when it is no test
    one (step 4), refused for a tracker-write `call` naming another repository (step 5), and told from the target
    (step 6, two `repos/get` reads, DL-003); then it gets the companion's route with no claims place (step 7), so its
    handler runs its committed body on the companion whatever claims place the record names (AC-1.1 to AC-1.3). Each
    refusal raises `GitHubAPIError` before any write."""
    if not _is_tracker(args=args):
        return _target_route(args=args, owner=owner, repo=repo, token=token)
    verb = _typed_verb(args=args)
    found = _companion_checkout(args=args, verb=verb)
    if found is None:
        return _target_route(args=args, owner=owner, repo=repo, token=token)
    install_mode, checkout = found
    companion = _companion_named(verb=verb, checkout=checkout, install_mode=install_mode)
    _refuse_an_untested_companion(verb=verb, companion=companion)
    _refuse_another_destination(args=args, verb=verb, companion=companion)
    _refuse_the_target_as_companion(
        verb=verb, checkout=checkout, companion=companion, owner=owner, repo=repo, token=token
    )
    return companion


def _force_utf8_output() -> None:
    """Reconfigure stdout and stderr to UTF-8, replacing what cannot be encoded, so a character outside the console's
    code page (an issue title's) never aborts a command (the fork's `_force_utf8_output`). A stream without
    `reconfigure` (a test double) is left as it is."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding=STREAM_ENCODING, errors=STREAM_ERRORS)


def _register_delivery_subcommands(*, subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """The parsed delivery verbs with the fork's `_register_delivery_subcommands` arguments; each delegates to
    scripts/merge_steward.py through `steward_delegate`. `dequeue-pr` requires exactly one of `--reason` and
    `--reason-file` (issue #187 design D5): one mutually exclusive group, required as `--reason` was alone."""
    parser = subparsers.add_parser(
        name=CMD_ENQUEUE_PR, help="Hand a PR whose own CI is green to the merge queue (exit 4: refused)"
    )
    parser.add_argument("pr_number", type=int)
    parser = subparsers.add_parser(name=CMD_DEQUEUE_PR, help="Take a PR out of the merge queue")
    parser.add_argument("pr_number", type=int)
    reason = parser.add_mutually_exclusive_group(required=True)
    reason.add_argument(STEWARD_REASON, help="Why it leaves the queue; posted on the PR")
    reason.add_argument(
        STEWARD_REASON_FILE,
        dest=DEST_REASON_FILE,
        metavar=METAVAR_PATH,
        help=f"A UTF-8 file holding the reason, which the steward reads; not with {STEWARD_REASON}",
    )
    parser = subparsers.add_parser(name=CMD_QUEUE_STATUS, help="Print the merge queue")
    parser.add_argument(STEWARD_JSON, action="store_true", help="The machine-readable form")


def _discover_command_modules() -> List[ModuleType]:
    """Every module of `github_api.commands` whose name does not start with `_`, imported by its absolute name, in
    sorted name order (as `github_api.registry.discover_families` finds the families): a subcommand module is found
    by being in the directory."""
    package = importlib.import_module(name=COMMANDS_PACKAGE)
    names = sorted(
        module.name
        for module in pkgutil.iter_modules(path=package.__path__)
        if not module.name.startswith(PRIVATE_MODULE_PREFIX)
    )
    return [importlib.import_module(name=f"{COMMANDS_PACKAGE}{MODULE_SEPARATOR}{name}") for name in names]


def _build_parser() -> argparse.ArgumentParser:
    """The wrapper's parser: the parsed delivery verbs and every discovered command module's subcommands."""
    parser = argparse.ArgumentParser(description="GitHub API wrapper")
    subparsers = parser.add_subparsers(dest=DEST_COMMAND, required=True)
    _register_delivery_subcommands(subparsers=subparsers)
    for module in _discover_command_modules():
        module.register(subparsers=subparsers)
    return parser


def _steward_arguments(*, args: argparse.Namespace) -> List[str]:
    """What follows the steward verb for a parsed delivery verb, as the fork's handlers pass it (`steward_delegate`
    prepends the steward verb itself); nothing for any other subcommand. A `dequeue-pr` given `--reason-file` hands
    the steward that option and the path as given, never the file's text (issue #187 design D5)."""
    if args.command == CMD_ENQUEUE_PR:
        return [str(args.pr_number)]
    if args.command == CMD_DEQUEUE_PR:
        if args.reason_file is not None:
            return [str(args.pr_number), STEWARD_REASON_FILE, args.reason_file]
        return [str(args.pr_number), STEWARD_REASON, args.reason]
    if args.command == CMD_QUEUE_STATUS:
        return [STEWARD_JSON] if args.json else []
    return []


def _parse(*, arguments: List[str]) -> Tuple[argparse.Namespace, List[str]]:
    """The parsed `arguments` and what a delivery verb hands the steward after its verb. The argv after
    `wait-landed`, `check-handoff` or `check-landed` is not parsed, so the steward's parser is their only argument
    definition (DL-001); everything else is parsed by `_build_parser()`, whose usage error exits 2."""
    if arguments and arguments[0] in UNPARSED_DELIVERY_VERBS:
        return argparse.Namespace(command=arguments[0]), arguments[1:]
    args = _build_parser().parse_args(args=arguments)
    return args, _steward_arguments(args=args)


def _run_command(*, args: argparse.Namespace, token: str, owner: str, repo: str) -> int:
    """Call the parsed subcommand's handler with a `Transport` holding `token`: a `GitHubAPIError` is logged with its
    details and exits 1, and so does a sent request whose answer never arrived (`UNANSWERED_REQUEST_ERRORS`, logged
    without a traceback); otherwise the handler's `None` is 0 and an integer is the exit code (the fork's
    `_exit_code_of`)."""
    transport = Transport(token=token)
    try:
        result = args.handler(transport=transport, owner=owner, repo=repo, args=args)
    except GitHubAPIError as exc:
        logger.error("%s", exc)
        if exc.details is not None:
            logger.error("Details: %s", json.dumps(obj=exc.details, indent=JSON_INDENT))
        return EXIT_API_ERROR
    except UNANSWERED_REQUEST_ERRORS as exc:
        # Raised after a request was sent, outside urllib's URLError wrapping, so the transport does not turn it into
        # a GitHubAPIError: the host closed the connection before the status line, reset it, or a read timed out.
        logger.error("GitHub API request got no answer: %s: %s", type(exc).__name__, exc)
        return EXIT_API_ERROR
    return EXIT_OK if result is None else int(result)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one subcommand and return its exit code; `argv` `None` reads `sys.argv[1:]`.

    The output streams become UTF-8 before anything is parsed (`_parse`). The framework root is then resolved once
    (`_bind_framework_root`, issue #182), and the token (`_load_token`) and the repository (`_detect_repo`) are read,
    a refusal of any of them logged and exiting 2. While the test marker (`-X sff_test_marker`) is set, an origin that
    names no `sff-test-*` repository is refused the same way (`_refuse_unless_ephemeral`), before the steward or any
    handler runs, so nothing is sent. After it the subcommand's route is decided (`_route`, issue #186 design C3): a
    pull-request verb, and a tracker verb with no companion bound, get the target's, where in a no-commit install a
    refused verb, and a `create-pr` the disclosure answer does not allow, are refused the same way
    (`_refuse_no_commit`, issue #172 design C3), and so is a claims verb the record or its claims place refuses (issue
    #191 design C3); in companion mode a tracker verb gets the companion's, after the companion refusals, each exiting
    2 the same way. The route's claims place, None outside team mode, is stored on the parsed arguments as
    `DEST_CLAIMS_PLACE`. A delivery verb returns `steward_delegate`'s code; any other subcommand runs its handler
    (`_run_command`) on the route's repository, the companion's in companion mode for a tracker verb, else the
    target's.
    """
    _force_utf8_output()
    args, steward_args = _parse(arguments=list(sys.argv[1:] if argv is None else argv))
    try:
        _bind_framework_root()
        token = _load_token()
        owner, repo = _detect_repo()
        _refuse_unless_ephemeral(owner=owner, repo=repo)
        route = _route(args=args, owner=owner, repo=repo, token=token)
        # positional: setattr takes its arguments positional-only
        setattr(args, DEST_CLAIMS_PLACE, route.claims_place)
    except GitHubAPIError as exc:
        logger.error("%s", exc)
        return EXIT_REFUSED
    if args.command in DELIVERY_VERBS:
        return steward_delegate(verb=args.command, args=steward_args, token=token, host=HOST_GITHUB)
    return _run_command(args=args, token=token, owner=route.owner, repo=route.repo)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
    sys.exit(main())
