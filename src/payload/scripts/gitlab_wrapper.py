"""GitLab API wrapper for CI/CD, issue, merge-request and delivery operations.

Usage:
    python scripts/gitlab_wrapper.py pipeline status [--count N]   # the latest N pipelines (default 1)
    python scripts/gitlab_wrapper.py pipeline log                  # the traces of the latest pipeline's failed jobs
    python scripts/gitlab_wrapper.py pipeline wait <pipeline_id> --timeout-seconds 540   # foreground; re-issue on 11
        # BLOCKS until the pipeline is terminal, polling internally; exit 0 on success,
        # 10 when it ended without success (failed/canceled/skipped/manual), 11 on timeout —
        # distinct from the wrapper's own 1 (API error), 2 (usage), 3 (claim-check unclaimed).
        # Agents run it AFTER the unblocked work, in the FOREGROUND, bounded
        # (parallel-by-default.md) — never `sleep` in a tool call.
    python scripts/gitlab_wrapper.py ci runs --sha <sha> --branch main --limit 5   # the pipelines, newest first
        # Run filters, each optional, the same on both wrappers: --workflow W (a pipeline name; one no pipeline
        # carries lists nothing), --branch B (the ref), --sha SHA (the head commit in full; a short SHA exits 2),
        # --event NAME (the pipeline source) and
        # --status NAME (vocabulary names, --help lists them), --actor LOGIN (the username), --created-from TIME and
        # --created-to TIME (ISO 8601; a trailing Z or no offset is UTC, a date its midnight). --limit N: the most
        # pipelines printed (default 10). Prints {"runs": [{"id", "workflow", "branch", "head_sha", "event",
        # "status", "created_at", "url"}], "cut": null | "--limit"}, the cut "--limit" when more pipelines match.
        # Exit 0, also when no pipeline matches ({"runs": [], "cut": null}); 1 an API error, nothing printed; 2 a
        # usage error, nothing sent; 5 an --event or --status name GitLab has no value for, nothing sent.
    python scripts/gitlab_wrapper.py ci grep PATTERN [RUN_ID ...] --failed-only --context 2   # search the job logs
        # PATTERN: a Python regular expression searched in each log line, its timestamp header, section markers and
        # colour codes removed. RUN_ID ...: the pipelines searched, in the order given, never with a run filter;
        # none given, the pipelines the run filters of ci runs select (--workflow, --branch, --sha, --event,
        # --status, --actor, --created-from, --created-to), and with none of those, the newest pipeline. Scopes:
        # --job REGEX (the jobs whose name it searches), --step REGEX (the lines of the sections whose name it
        # searches), --failed-only (the failed jobs). --context N: the lines printed before and after each hit
        # (default 0). Bounds, integers from 1: --max-runs N (pipelines searched, default 1), --max-jobs N (job logs
        # requested, default 50), --max-hits N (hits printed, default 100), --max-bytes N (log bytes read, default
        # 50000000). Prints {"hits": [{"run_id", "job_id", "job", "step", "line", "text", "before", "after"}],
        # "unretrievable": [{"run_id", "job_id", "job", "http_status", "message"}], "cut": [the bounds that stopped
        # the search]}. Exit 1 when a job log could not be read (it is listed in unretrievable and the search goes
        # on) or another request failed; else 0 when a hit is printed, 10 when none is; 2 a usage error, nothing
        # sent; 5 as ci runs. A cut never changes the exit code.
    python scripts/gitlab_wrapper.py issue list
    python scripts/gitlab_wrapper.py issue list --state opened --assignee "*" --labels in-progress
        # --state opened|closed|all; --assignee <username>, "*" (any assignee) or none (no assignee)
    python scripts/gitlab_wrapper.py issue search [QUERY] [--query-file PATH] [--phrase TEXT ...]
        # [--kind issue|pr|commit] [--label NAME] [--author LOGIN] [--created-from TIME] [--created-to TIME]
        # [--limit N]; exit codes: 0 hits printed, 1 host failure, 2 usage, 10 no hit. The search text is the free
        # query, QUERY or the text of the UTF-8 file --query-file names (not both), then each --phrase TEXT as "TEXT",
        # in the order given, so a phrase reaches the forge as one quoted term from an argument that holds no ";
        # one of QUERY, --query-file and --phrase is required, and a phrase holding " is refused (exit 2). Matches
        # the titles, bodies and comments of open and closed issues and merge requests (--kind commit: the default
        # branch's commit messages) and prints {"query": "<the search text>", "hits": [...], "cut": [...]}; a
        # non-empty cut means narrow the terms or raise --limit. Each forge matches by its own rules: GitHub's query
        # syntax applies, so a qualifier in the query text applies; GitLab looks up the iid that a query ending in
        # `#<digits>` names; GitLab ignores a query of only a stop word; GitLab's commit search also answers the
        # commit that a SHA in the query names.
    python scripts/gitlab_wrapper.py issue show <iid>
    python scripts/gitlab_wrapper.py issue create (--title "..." | --title-file PATH) [--labels "bug"]
        # [--description "..." | --description-file PATH]
    python scripts/gitlab_wrapper.py issue comment <iid> (--body "..." | --body-file PATH)
    python scripts/gitlab_wrapper.py issue start <iid>        # claim in-progress (idempotent, verified)
    python scripts/gitlab_wrapper.py issue claim-check <iid>  # read-only; exit 3 if open+unclaimed
    python scripts/gitlab_wrapper.py issue release <iid>      # drop the claim
    python scripts/gitlab_wrapper.py issue claims             # read-only: every claim label sff-claim-<iid>, its holder
        # [{"iid", "host", "run"} | {"iid", "description"}], sorted by iid: of the claims project in a team (below),
        # else of this project
    python scripts/gitlab_wrapper.py issue label-add <iid> --labels in-progress      # additive: other labels stay
    python scripts/gitlab_wrapper.py issue label-remove <iid> --labels in-progress
    python scripts/gitlab_wrapper.py issue assign <iid> --me | --user <username> | --unassign
    python scripts/gitlab_wrapper.py issue close <iid>
    python scripts/gitlab_wrapper.py issue reopen <iid>       # undo a premature close; exit 0 if already open
    python scripts/gitlab_wrapper.py label list
    python scripts/gitlab_wrapper.py label create (--name <name> | --name-file PATH) --color <color>
        # [--description "..." | --description-file PATH]; a create GitLab answers with an error is followed by one
        # read of the label by its name: a label of that name (of the project or of an ancestor group) is printed,
        # exit 0; none, the create's error, exit 1
    python scripts/gitlab_wrapper.py mr create --source <branch> --target main (--title "..." | --title-file PATH)
    python scripts/gitlab_wrapper.py mr get <mr_iid>
    python scripts/gitlab_wrapper.py mr list --source-branch <branch> [--state opened|closed|locked|merged|all]
        # the merge requests of that source branch, every page, as one JSON list; --state defaults to opened
    python scripts/gitlab_wrapper.py mr checks <mr_iid>
    python scripts/gitlab_wrapper.py mr approve <mr_iid>
    python scripts/gitlab_wrapper.py mr merge <mr_iid>            # delivery.merge direct only
    python scripts/gitlab_wrapper.py delete-branch <branch>
    python scripts/gitlab_wrapper.py enqueue-pr <mr_iid>          # delivery.merge steward: hand the MR to the queue
    python scripts/gitlab_wrapper.py dequeue-pr <n> (--reason TEXT | --reason-file PATH)
        # handed to the merge steward unparsed: it reads the UTF-8 file --reason-file names, refuses both options
        # together (exit 2), and with neither posts its default reason
    python scripts/gitlab_wrapper.py queue-status [--json]
    python scripts/gitlab_wrapper.py wait-landed <mr_iid> --timeout-seconds 540     # 0 landed, 10 returned, 11 re-issue
    python scripts/gitlab_wrapper.py check-handoff <iid>                            # 0 ready, 4 not (reasons printed)
    python scripts/gitlab_wrapper.py check-landed <mr_iid> [<mr_iid> ...]           # 0 all landed, 4 not
    python scripts/gitlab_wrapper.py call plan#retrieve-a-project-issue --path issue_iid=5   # any record, by its id
        # --path NAME=VALUE (id defaults to project_id on a /projects/:id path); --query NAME=VALUE (a query
        # attribute as text; repeat it for each item of an array); -f/--raw-field NAME=TEXT (an attribute, a string);
        # -F/--field NAME=JSON (an attribute: a number, boolean, array, object or quoted string); --raw-field-file
        # NAME=PATH and --field-file NAME=PATH (the same, the TEXT or JSON read from a UTF-8 file; all four kept in
        # command-line order; a field file that is not JSON exits 2, naming the name and the path); --file NAME=PATH
        # (a file attribute, sent multipart); --input FILE (a raw-body record's body: the bytes of FILE, or of standard
        # input for -, sent unchanged; the record's attributes go in --query; refused beside -f, -F, --raw-field-file
        # or --field-file, and for a record that takes no raw body); --route-prefix PREFIX (a protocol route's
        # <route-prefix>, for a record whose path starts with /<route-prefix>/: one of the values its page lists,
        # verbatim, e.g. /groups/:id/-/packages/npm, each :name of it a path parameter given with --path). A GraphQL
        # record takes its variables with -f and -F.
        # The request forms of a REST record, one example each, the last a two-level member, by its full name:
        #   call plan#add-an-emoji-reaction-to-a-resource --path merge_request_iid=5 -f name=thumbsup
        #       --endpoint 'POST /projects/:id/merge_requests/:merge_request_iid/award_emoji'
        #   call create#delete-a-group-ssh-certificate --path id=7 --path id=12345
        #   call create#retrieve-file-archive-from-a-repository --path format=zip
        #   call software-supply-chain-security#set-status-of-an-external-control --path external_control_id=3
        #       -f status=pass --header X-Gitlab-Timestamp=1700000000 --header X-Gitlab-Nonce=n1
        #       --header X-Gitlab-Hmac-Sha256=ab12
        #   -f 'override_params[container_expiration_policy_attributes][cadence]=7d'
        # --endpoint 'METHOD path' (the endpoint of a Reference several records declare: its method, one space and its
        # path as the index writes them; without it, the Reference's first declared endpoint is sent); --path once per
        # place for a name the path holds at more than one place (its values fill the places in command-line order; no
        # default); --path format=VALUE (a [.format] suffix: one of the values its page lists; without it, no suffix
        # is sent); --header NAME=VALUE (a request header the record declares). A member of a form body below its first
        # bracket level is named in full. A container-registry record (package#delete-image-tags-by-reference) obtains
        # its registry token from the configured instance before the registry is sent anything, and the registry
        # request carries that token alone.
        # A list prints as one JSON array of every page's items, a JSON response as indented JSON, an empty body as
        # nothing, any other body as its bytes unchanged. An unknown operation, an undocumented parameter, a missing
        # path parameter, a value of the wrong shape, a route prefix that none of the record's values equals, none for
        # a record whose path starts with /<route-prefix>/ or one for any other record, an --endpoint none of the ID's
        # records is on, a --path format value its page does not list, a header the record does not declare, a
        # record that writes a branch or a merge request's source branch, merges, writes into an existing project, or
        # creates an issue or another work item (no subcommand sends one but ai-coding#merge-a-merge-request and
        # plan#create-an-issue: use mr merge and issue create), and a record of commands/call.py
        # DESTRUCTIVE_OPERATIONS, one that deletes, moves or changes the visibility of the project
        # (tenant-scale#delete-a-project), deletes a branch, tag, release or project webhook, moves an issue, or
        # replaces its label set (plan#update-an-issue given labels; no subcommand sends one but
        # create#delete-repository-branch: use delete-branch) are refused before any request: exit 2. Under the test
        # marker (-X sff_test_marker, Exit codes below), a DESTRUCTIVE_OPERATIONS call of a /projects/:id path whose
        # id, given with --path or the configured project_id, is a <namespace>/sff-test-* path is sent.
    python scripts/gitlab_wrapper.py call graphql#Project.workItems -f fullPath=group/project   # a GraphQL record
        # -f NAME=TEXT and -F NAME=JSON give the document's variables; a mutation takes its input object as one,
        # input, but graphql#designManagementUpload, graphql#pipelineCreate and graphql#workItemsCsvImport take each
        # field; --file NAME=PATH gives an Upload variable's file, once per item of a list, in one multipart request.
        # A global ID is an id another GraphQL record printed. A connection prints as one JSON array of every page's
        # nodes, any other result as its data. The "Only in GraphQL" capabilities and their records:
        #   Work items: graphql#workItem graphql#workItemsByReference graphql#Project.workItems graphql#Group.workItems
        #     graphql#Namespace.workItems graphql#workItemCreate graphql#workItemUpdate graphql#workItemDelete
        #     graphql#workItemExport
        #   Epics with new features (assignees, health status, links to other item types): graphql#WorkItem.widgets
        #   Branch rules: graphql#Project.branchRules graphql#branchRuleCreate graphql#branchRuleUpdate
        #     graphql#branchRuleDelete
        #   Group-wide and instance-wide vulnerability lists: graphql#Group.vulnerabilities
        #     graphql#Query.vulnerabilities graphql#Query.vulnerability
        #   Design uploads: graphql#designManagementUpload
        #   Asynchronous pipeline creation: graphql#pipelineCreate graphql#Project.ciPipelineCreationRequest
        #   Work item CSV import: graphql#workItemsCsvImport
        #   Query cost introspection: graphql#queryComplexity
        # graphql#workItemCreate and graphql#workItemsCsvImport are refused before any request: exit 2.

Free text: a file option (--title-file, --description-file, --body-file, --name-file, --query-file, dequeue-pr's
--reason-file, call's --raw-field-file and --field-file) takes the text from a UTF-8 file, its byte-order mark and one
final line end dropped and every other character kept, so text holding quotes, a backtick, `$` or a line end reaches
GitLab as written from any shell. The path is read as given, relative to the working directory or absolute; `-` is the
file named `-`. A file option given with its inline option, neither of a required pair, and a file that cannot be read
or is not UTF-8 each exit 2 before any request, naming the option and the path; call's file members mix freely with -f
and -F.

Exit codes: 0 done; 1 a GitLab API error, a refused claim, or a refused setting or token (the reason on standard
error); 2 a usage error, a refused `call`, a verb the no-commit install refuses, a claims place a team's claim verb
refuses or a companion the companion route refuses (below), or a project the test marker refuses: while the interpreter
runs with `-X sff_test_marker` (the GitLab forge suite starts every wrapper it runs with it), a gitlab.project_id that
is not a <namespace>/sff-test-* path is refused before any request or steward, the reason on standard error; 3
`issue claim-check` on an open, unclaimed issue; 10 and 11 `pipeline wait` (above). The delivery verbs (`enqueue-pr`
to `check-landed`) run the merge steward, scripts/merge_steward.py, and return its exit code (0 accepted, 4 refused
with the reason printed); on a host that is not the queue's (the setting delivery.host, unset github) they refuse with
2, and a refused delivery setting exits 1. Results go to standard output (JSON, or the job traces of `pipeline log`);
diagnostics go to standard error.
The `ci` verbs (above) add 5 (`ci runs` and `ci grep`: a value GitLab cannot express) and 10 (`ci grep`: no match).
Exit code 10 is also `issue search` with no hit (above).

The no-commit install (issue #172): in a clone whose mode record, framework-install-mode.json in its git common
directory (scripts/install_mode.py), holds "no-commit", a session writes nothing to the target's tracker and lands no
merge request. Each verb that would exits 2 before any request and before the steward, right after the test marker's
refusal, with one line on standard error naming the verb, the no-commit mode and the record: issue create, comment,
label-add, label-remove, assign, close and reopen; issue start and release where the record names no claims place
(below); label create; mr approve and mr merge; enqueue-pr and dequeue-pr; and `call` of a record that is no read
record (a REST GET, a GraphQL query), whatever project it names, but for the companion creation
tenant-scale#create-a-project and for ai-coding#update-a-merge-request given description as its only attribute and no
--input. `mr create` is sent only where the record's disclosure answer is not-required: the answer required, and
unasked (the record holds none), exit 2 naming the answer, unasked also the command the operator records it with
(install_mode.py set --mode no-commit --disclosure <required|not-required>). A mode record install_mode cannot read
refuses each of these verbs, naming the record and its problem. Every other subcommand runs as before, and so does
every subcommand with no record, with a committed one, outside a git clone, or with no scripts/install_mode.py. With a
companion bound the tracker verbs among them take the companion route (below) in place of these refusals.

A team's claims (issue #191): a no-commit record whose claims member names a claims place, a GitLab project path or
numeric id that is not the target (install_mode.py set --mode no-commit --claims <place>), puts the clone in team mode.
There issue start, issue release and issue claim-check take, retire and check the claim label sff-claim-<iid> on that
claims project and read the target issue only: no in-progress label, assignee, note or label reaches the target. issue
start has no --force or --strict: another claimer's label or one naming none is refused, this claimer's is a re-claim,
and a create answered 409 whose re-read shows no label is refused naming the label. issue release retires the claim
label on the claims project, --claim-host H host H's. issue claim-check counts that label alone, exit 3 when the issue
is open and the claims project holds none. issue claims lists the claims project's claim labels. The claim check and
the list verb read the record in every install: with none, a committed one, a no-commit one without a claims place,
one install_mode cannot read, a claims member that is no claims place, or an import of install_mode that raises, they
read this project as before, while such a member, record or import refuses start and release (exit 2, naming the
record). Each of the four verbs exits 2 before any request where, under the test marker, the claims place is no
<namespace>/sff-test-* path (a numeric id included), and where its text is the target's (both paths, equal case folded;
both numeric ids, equal as numbers); where exactly one of the two is numeric, its first request reads the claims
project (tenant-scale#retrieve-a-project), and an answer whose id or path_with_namespace is the target's, or that holds
no integer id or string path_with_namespace, exits 2 before any write.

The companion route (issue #186): a no-commit clone whose root record (framework-root.json, below) names a companion
checkout is in companion mode (install_mode.py bound_companion). There every tracker verb, issue list, show, search,
create, comment, start, release, claim-check, claims, label-add, label-remove, assign, close and reopen, label list and
label create, and `call` of a record under /projects/:id/issues or /projects/:id/labels, runs as a committed install
runs it on the companion, writes included, the claim verbs on their committed bodies whatever claims place the record
holds: the companion is the project path, of two or more parts, that the checkout's origin names on gitlab.hostname's
host or on the host of the working directory's own origin, sent to gitlab.hostname. Every other subcommand addresses
gitlab.project_id, the target, as above. Before any request a tracker verb exits 2, one line on standard error naming
the checkout or the companion, where the checkout is not the top of a git checkout, has no origin or its origin names
no project on those hosts; where, under the test marker, the companion is no <namespace>/sff-test-* path; where a
tracker-write `call` names a project other than the companion (a numeric id included); and where gitlab.project_id is
the companion's path, case folded. Then it reads the companion and the target (tenant-scale#retrieve-a-project) and
exits 2 before any write where their ids are equal, a read fails or answers no integer id, or the companion answers a
path_with_namespace other than its origin's, case folded; nothing is read after a read that fails. A `call` of a read
record reads the project its path values name. An import of install_mode that fails, or a mode record it cannot read,
refuses a tracker write as above, and a tracker read then reads the target.

Credentials and settings: read through the settings accessor beside this script, scripts/framework_settings.py, and
nothing else: no environment variable is read. `python scripts/framework_settings.py schema` lists every key, and
`python scripts/framework_settings.py set KEY VALUE` writes one into its file. The keys this wrapper reads:
    gitlab.hostname           the GitLab host: gitlab.com or a self-hosted instance; unset, every subcommand refuses
    gitlab.project_id         the project: its numeric ID (Settings > General) or its <namespace>/<path> path; only the
                              path, an sff-test-* one, while the test marker is set (Exit codes, above); unset, every
                              subcommand refuses
    gitlab.in_progress_label  optional: the label `issue start` adds and verifies (default "in-progress")
    gitlab.token_type         optional and machine-scoped, so it lives in config/framework.local.json (gitignored): how
                              the token is sent: "private" (the default; a personal, project or group access token, as
                              PRIVATE-TOKEN), "bearer" (an OAuth 2.0 access token, as Authorization: Bearer) or "job" (a
                              CI/CD job token, as JOB-TOKEN; GitLab accepts it on a few endpoints only). The merge
                              steward the delivery verbs run sends every token as PRIVATE-TOKEN.
The project-scoped keys live in config/framework.json, the committed project file. The token is no key: it is the one
line of credentials/gitlab-pat.txt (gitignored), with at least the 'api' scope, its outer white space stripped;
printable ASCII without the space ('!' to '~'), so a space, a second line or an invisible character pasted into it is
refused, naming the file, never echoed. For one release an old config/gitlab.json still serves: while
config/framework.json does not exist it answers the project-scoped gitlab.* keys, and while credentials/gitlab-pat.txt
holds no token its token_type answers below the machine file's and its `token`, taken as held, is the token, but only
while git ignores config/gitlab.json. `python scripts/framework_settings.py migrate` moves it to the new files.
The framework root (issue #182): when the working directory's clone holds a root record (framework-root.json in its git
common directory, read by the accessor's `framework_roots`), these files and scripts/merge_steward.py are the framework
root's, named in full; the steward still runs in the working directory. A record that names no usable root exits 1,
naming the record.

This wrapper is the project's mandated entry point for all GitLab API operations (the use-git-wrapper-scripts rule,
in .claude/rules/ or .kiro/steering/). Direct use of `glab`, `gh`, raw curl, or requests against the GitLab API is
forbidden. The requests are built by the package beside this file, scripts/gitlab_api/: one record per endpoint, one
request path (gitlab_api/transport.py), and the subcommands in gitlab_api/commands/ (`commands/call.py` calls any
record by its id), whose modules this script discovers. If a host requires corporate-SSO cookie auth (e.g.
Midway-protected GitLab), add that handling in gitlab_api/transport.py, the one request path, as a clearly-commented
extension point.
"""

from __future__ import annotations

import argparse
import importlib
import io
import json
import logging
import pkgutil
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, FrozenSet, List, Mapping, NamedTuple, Optional, Sequence, Tuple

# The import bootstrap (design.md D3): `python scripts/gitlab_wrapper.py` puts this directory first on sys.path, a test
# loading the file with importlib.util.spec_from_file_location does not; either way gitlab_api imports absolutely, and
# so does the settings accessor beside it, scripts/framework_settings.py (issue #91 design D1, D9): every verb reads it
# through `framework_roots`, once per run (issue #182 design D3, D7), then reads its settings and token.
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import framework_settings  # noqa: E402
import gitlab_api.commands  # noqa: E402
from gitlab_api import registry  # noqa: E402
from gitlab_api.commands._common import (  # noqa: E402
    ACTION_DEST,
    DEST_CLAIMS_PROJECT,
    EPHEMERAL_PROJECT_PREFIX,
    FIELD_DESCRIPTION,
    FIELD_ID,
    PATH_PROJECT,
    TEST_MARKER_OPTION,
    is_ephemeral_project,
    marker_set,
    project_number,
)
from gitlab_api.errors import GitLabAPIError, GitLabNoCommitRefusedError, GitLabProjectRefusedError  # noqa: E402
from gitlab_api.registry import GraphQLOperation, Operation, RestOperation  # noqa: E402
from gitlab_api.transport import (  # noqa: E402
    FIELD_HOSTNAME,
    FIELD_IN_PROGRESS_LABEL,
    FIELD_PROJECT_ID,
    FIELD_TOKEN,
    FIELD_TOKEN_TYPE,
    TokenType,
    Transport,
    token_type_of,
)

PLACEHOLDER_MARKER = "PASTE_"
# The directory the framework's files are read under (issue #182, design D7, D8): `Path()`, the working directory,
# until `_run` binds the framework root `framework_settings.framework_roots` resolves (`_bind_framework_root`), so with
# no root record every path and every message is as before. The settings, the token and `STEWARD_SCRIPT` lie under it.
FRAMEWORK_ROOT = Path()
# The settings `_load_config` refuses when unset, empty or a `PASTE_` placeholder, in the order it checks them; the
# token, which is no setting, is checked after them (issue #91 design D9).
REQUIRED_SETTINGS = (framework_settings.KEY_GITLAB_HOSTNAME, framework_settings.KEY_GITLAB_PROJECT_ID)
# How a refusal of an unset setting tells the operator to set it: `<SET_COMMAND> <key> <value>`.
SET_COMMAND = f"python scripts/{framework_settings.PROGRAM} {framework_settings.CMD_SET}"
DEFAULT_IN_PROGRESS_LABEL = "in-progress"
# The characters a token may hold: printable ASCII without the space. A pasted line break, space or zero-width space
# is refused at load, named by the file the token came from and never echoed.
PRINTABLE_FIRST = "!"
PRINTABLE_LAST = "~"
# The test marker, `TEST_MARKER_OPTION` and `EPHEMERAL_PROJECT_PREFIX`, imported above from
# `gitlab_api/commands/_common.py`, which `call` reads too (issue #79 design.md D3): the interpreter option
# `-X sff_test_marker`, which the GitLab forge suite starts every wrapper it runs with. While it is set, only a
# configured `project_id` that is a `<namespace>/sff-test-*` path is served (`_refuse_unless_ephemeral`).

# This wrapper's host as the setting `delivery.host` names it (`steward_delegate`'s `host`).
DELIVERY_HOST = "gitlab"
TEXT_ENCODING = "utf-8"
STREAM_ERRORS = "replace"
EXIT_OK = 0
EXIT_API_ERROR = 1

# The command-module contract (design.md D6). Every module of gitlab_api.commands whose name does not start with `_`
# (`_common` is a helper) defines `register(subparsers)`: it adds its argv group to `subparsers`, the top-level
# parser's `add_subparsers` action, and gives each subcommand's parser `set_defaults(handler=<function>)`. `main` calls
# `handler(transport=…, project=…, in_progress_label=…, args=…)`; it returns None (exit 0) or the exit code.
# A verb of an existing group is added by that group's module, as `commands/issue.py` adds `issue search` from
# `commands/_issue_search.py`.
COMMAND_DEST = "subcommand"
HANDLER = "handler"
PRIVATE_MODULE_PREFIX = "_"

logger = logging.getLogger("gitlab_wrapper")


# --- The settings and the token -------------------------------------------------------------------------------------


def _bind_framework_root() -> None:
    """Resolve the working directory's framework root once (issue #182, design D3, D7) and read the framework's files
    under it from then on: `FRAMEWORK_ROOT` and `STEWARD_SCRIPT` are rebound, as `merge_steward.configure_references`
    rebinds its pattern, and the settings, the token and the delivery settings follow `FRAMEWORK_ROOT`
    (`_settings_root`). The steward's working directory stays the working directory. Not configured, the root is
    `Path()` and every path is as before (design D8). A root record that names no usable root raises `GitLabAPIError`
    with the accessor's message, which names the record and the path it holds."""
    global FRAMEWORK_ROOT, STEWARD_SCRIPT
    try:
        roots = framework_settings.framework_roots(start=Path.cwd(), default=Path())
    except framework_settings.SettingsError as error:
        raise GitLabAPIError(message=str(error)) from None
    FRAMEWORK_ROOT = roots.framework
    STEWARD_SCRIPT = FRAMEWORK_ROOT / STEWARD_RELATIVE


def _settings_root() -> Path:
    """The root the settings accessor reads the settings and the token under: `FRAMEWORK_ROOT` anchored at the working
    directory, so the working directory itself until `_run` binds a framework root, which is absolute."""
    return Path.cwd() / FRAMEWORK_ROOT


def _read_settings() -> framework_settings.Settings:
    """The `gitlab.*` settings of the project, read through the settings accessor (issue #91 design D3, D7) under the
    framework root (`_settings_root`): the working directory unless a root record names another. The accessor's
    `SettingsError`, which names the file and the key and never the token, is raised as a `GitLabAPIError` with its
    message."""
    try:
        return framework_settings.read_settings(
            root=_settings_root(), namespaces=(framework_settings.NAMESPACE_GITLAB,)
        )
    except framework_settings.SettingsError as error:
        raise GitLabAPIError(message=str(error)) from None


def _refuse_incomplete(*, settings: framework_settings.Settings) -> None:
    """An empty or `PASTE_` value of `gitlab.hostname` or `gitlab.project_id` (unset, each is empty) raises, naming
    the key, where its value came from (`default` or a file) and the command that sets it."""
    for key in REQUIRED_SETTINGS:
        value = settings.value(key=key)
        if not value or str(value).startswith(PLACEHOLDER_MARKER):
            raise GitLabAPIError(
                message=f"{key} is not set ({settings.origin(key=key)}): run {SET_COMMAND} {key} <value>"
            )


def _shown_path(*, path: Path) -> str:
    """`path` as a refusal names it: relative to the working directory and POSIX-style when it lies under it, else as
    given, POSIX-style."""
    try:
        return path.relative_to(Path.cwd()).as_posix()
    except ValueError:
        return path.as_posix()


def _load_token() -> Tuple[str, Path]:
    """The GitLab token and the file it came from, `framework_settings.gitlab_token` (issue #91 design D7): the token
    file, credentials/gitlab-pat.txt, when it holds a token, else for one release the `token` of a config/gitlab.json
    that git ignores, both under the framework root (`_settings_root`). A refusal is a `GitLabAPIError` that names the
    file, never the token."""
    try:
        return framework_settings.gitlab_token(root=_settings_root())
    except framework_settings.SettingsError as error:
        raise GitLabAPIError(message=str(error)) from None


def _refuse_token_characters(*, token: str, source: Path = framework_settings.TOKEN_FILE) -> None:
    """A token holding a character outside `!` to `~` raises, naming `source`, the file the token came from (the
    token file unless given), and the character's code point, never the token's value (issue #13 design.md D7, issue
    #91 design D9)."""
    refused = next((character for character in token if not PRINTABLE_FIRST <= character <= PRINTABLE_LAST), None)
    if refused is not None:
        raise GitLabAPIError(
            message=f"{_shown_path(path=source)}: the token holds the character U+{ord(refused):04X}, and a token "
            f"holds printable ASCII without the space only ('{PRINTABLE_FIRST}' to '{PRINTABLE_LAST}'): paste it "
            "again without spaces, line breaks or invisible characters."
        )


def _token_type(*, settings: framework_settings.Settings) -> TokenType:
    """The setting `gitlab.token_type`: `None` or empty is `private` (as `Transport.from_config` reads it); a value
    other than `private`, `bearer` and `job` raises, naming the key and where the value came from. The accessor has
    already refused such a value in its own files; this check is the one a legacy config/gitlab.json still gets."""
    key = framework_settings.KEY_GITLAB_TOKEN_TYPE
    configured = settings.value(key=key)
    if configured is None or configured == "":
        return TokenType.PRIVATE
    try:
        return token_type_of(value=str(configured))
    except GitLabAPIError as refusal:
        raise GitLabAPIError(message=f"{settings.origin(key=key)}: {key}: {refusal}") from None


def _load_config() -> Dict[str, Any]:
    """The mapping `Transport.from_config` and the handlers read, built from the `gitlab.*` settings and the token
    (issue #91 design D9): `FIELD_HOSTNAME`, `FIELD_PROJECT_ID`, `FIELD_TOKEN`, `FIELD_TOKEN_TYPE` and
    `FIELD_IN_PROGRESS_LABEL`, the last two filled in when unset.

    The checks run in the order hostname, project_id, then the token. Nothing reads an environment variable. Every
    refusal is a `GitLabAPIError` that names the key and its origin, or the token's file, and never the token."""
    settings = _read_settings()
    _refuse_incomplete(settings=settings)
    token, source = _load_token()
    _refuse_token_characters(token=token, source=source)
    label = settings.value(key=framework_settings.KEY_GITLAB_IN_PROGRESS_LABEL)
    return {
        FIELD_HOSTNAME: settings.value(key=framework_settings.KEY_GITLAB_HOSTNAME),
        FIELD_PROJECT_ID: settings.value(key=framework_settings.KEY_GITLAB_PROJECT_ID),
        FIELD_TOKEN: token,
        FIELD_TOKEN_TYPE: _token_type(settings=settings).value,
        FIELD_IN_PROGRESS_LABEL: str(label or DEFAULT_IN_PROGRESS_LABEL),
    }


# --- The test marker and the project guard ------------------------------------------------------------------------


# Whether the interpreter was started with the marker, and whether a project ID is an `sff-test-*` project path: the
# package's one definition of each (issue #79 design.md D3), bound to the names the guard and its readers use.
_test_marker_set = marker_set
_is_ephemeral_project = is_ephemeral_project


def _refuse_unless_ephemeral(*, project_id: Any) -> None:
    """Raise `GitLabProjectRefusedError` when the test marker is set and `project_id`, the configured one, is not an
    `sff-test-*` project path (`_is_ephemeral_project`); return at once without the marker. It reads no other setting
    and not the token, so no credential reaches the message."""
    if not _test_marker_set() or _is_ephemeral_project(project_id=project_id):
        return
    raise GitLabProjectRefusedError(
        message=(
            f"The test marker (-X {TEST_MARKER_OPTION}) is set and {framework_settings.KEY_GITLAB_PROJECT_ID} names "
            f"the project {json.dumps(obj=project_id)}, which is not a <namespace>/{EPHEMERAL_PROJECT_PREFIX}* path; "
            "nothing was sent"
        )
    )


# Issue metadata and checklist: no subcommand serves them; `call` sends their records (the issue-tracking rule,
# .claude/rules/issue-tracking.md). A project that needs a subcommand adds a module to scripts/gitlab_api/commands/
# defining register(subparsers). All paths are under /projects/{project_id} (URL-encode the id if it is a
# namespace/path rather than a numeric id); GitLab supports most of these natively:
#   - set_due_date / start: PUT /issues/{iid} {"due_date": "<YYYY-MM-DD>"}
#     for a target/end date; GitLab has no first-class "start date" on plain
#     issues (it exists on epics), so record the start as a dated note unless
#     the project uses epics.
#   - time tracking: POST /issues/{iid}/add_spent_time {"duration":"3h"}
#     (equivalent to the /spend quick action) to record time-spent; optional
#     POST /issues/{iid}/time_estimate.
#   - set_parent(iid, parent): for an epic parent use the Epic-Issues API
#     (PUT /groups/{g}/epics/{epic_iid}/issues/{issue_id}); for a parent/child
#     issue link use POST /issues/{iid}/links. If neither applies, record the
#     link as a note and report the limitation.
#   - checklist items live in the issue DESCRIPTION as "- [ ]" / "- [x]"
#     lines: tick one by reading the description (`issue show`), flipping the
#     matching line, and writing it back (`call plan#update-an-issue`). (GitLab
#     renders these as "N of M checklist items completed".) NOT best-effort:
#     this is how a task item is marked done, and the task-item gate in
#     @close-session is satisfied by the resulting description.
# For every field the host or this issue does not support, return a clear
# "unsupported" result so the caller can fall back to a note and continue.


# The delivery verbs (`enqueue-pr`, `dequeue-pr`, `queue-status`) — a REFERENCE IMPLEMENTATION, wired as-is in
# main(); test/test_wrapper_delivery.py (src/payload/test/test_wrapper_delivery.py) pins it.
STEWARD_RELATIVE = Path("scripts") / "merge_steward.py"
STEWARD_SCRIPT = FRAMEWORK_ROOT / STEWARD_RELATIVE
HOST_GITHUB = "github"  # the queue's host while `delivery.host` is unset
DELIVERY_VERBS = {
    "enqueue-pr": "enqueue",
    "dequeue-pr": "dequeue",
    "queue-status": "status",
    "wait-landed": "wait-landed",  # the session's bounded wait for its PR to land (0 landed, 10 returned, 11 re-issue)
    "check-handoff": "check-handoff",  # may the issue be handed off? (0 yes, 4 no — the reasons are printed)
    "check-landed": "check-landed",  # have all these PRs landed? (0 yes, 4 no — one line per PR that has not)
}
EXIT_DELIVERY_ELSEWHERE = 2
EXIT_PROJECT_REFUSED = 2  # a project the test marker refuses (`_refuse_unless_ephemeral`); `main` maps it


def steward_delegate(verb: str, args: list[str], token: str, host: str) -> int:
    """Run the project's merge steward for one delivery verb and return its exit code (0 accepted, 4 refused
    with the reason printed, 1 host error, 2 usage). This wrapper's own token goes to the steward on STDIN —
    never in argv, a URL, an environment variable or a second credential file. The queue lives on ONE host, the
    setting `delivery.host` (unset: github), read through scripts/framework_settings.py: on any other — a host kept
    as a read-only archive or mirror — every delivery verb refuses, because no PR lands there. A settings error is
    logged, naming the verb, and returns `EXIT_API_ERROR`; the steward is not run. The settings and `STEWARD_SCRIPT`
    are the framework root's (`_bind_framework_root`); the steward runs in the working directory, the target."""
    try:
        settings = framework_settings.read_settings(
            root=_settings_root(), namespaces=(framework_settings.NAMESPACE_DELIVERY,)
        )
    except framework_settings.SettingsError as exc:
        logger.error("%s: %s", verb, exc)
        return EXIT_API_ERROR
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


# --- The no-commit install (issue #172 design C3) -----------------------------------------------------------------


# What `_no_commit_kind` returns besides None: a verb the no-commit install refuses, and the verb that opens a merge
# request, which only the disclosure answer `not-required` lets through. Issue #191 design C4 adds the claim verbs: the
# two that write a claim label (`issue start`, `issue release`), refused in a no-commit install unless its record names
# a claims place, and the two that read one (`issue claim-check`, the list verb `issue claims`), which read the claims
# project in team mode and the configured project otherwise.
REFUSED = "refused"
OPENS_PULL = "opens-pull"
CLAIMS_WRITE = "claims-write"
CLAIMS_READ = "claims-read"
# The delivery verbs of `DELIVERY_VERBS` that land a merge request through the queue; found by name, as they are handed
# to the steward unparsed and carry no handler.
REFUSED_DELIVERY_VERBS: FrozenSet[str] = frozenset({"enqueue-pr", "dequeue-pr"})
# The mode script beside this one (issue #177), imported when a refused verb or `mr create` runs: an install older
# than #177 has none, and then nothing is refused.
INSTALL_MODE_MODULE = "install_mode"
# A `call` record that reads (the Glossary's "Read record"): a REST record of this method, or a GraphQL record whose
# document, its leading blanks stripped, starts with this keyword.
READ_METHOD = "GET"
QUERY_KEYWORD = "query"
# The writes `call` still sends: Rule 9's companion creation, and the merge-request update given `description` as its
# only attribute and no `--input`.
OP_CREATE_A_PROJECT = "tenant-scale#create-a-project"
OP_UPDATE_A_MERGE_REQUEST = "ai-coding#update-a-merge-request"
MR_UPDATE_ATTRIBUTES: FrozenSet[str] = frozenset({FIELD_DESCRIPTION})
WORD_SEPARATOR = " "
# The refusals, one line each on standard error (design C3 steps 2 to 4); none names a token or a body.
NO_COMMIT_LINE = (
    "{verb}: this clone is a no-commit install ({record}): a work session writes nothing to the target's tracker and "
    "lands no pull request; nothing was sent"
)
REQUIRED_LINE = (
    "{verb}: this clone records the disclosure answer {answer} ({record}): the operator discloses and opens this pull "
    "request by hand; nothing was sent"
)
UNASKED_LINE = (
    "{verb}: this clone records the disclosure answer {answer} ({record}): the operator records it with python "
    "scripts/install_mode.py set --mode no-commit --disclosure <required|not-required>; nothing was sent"
)
UNREADABLE_LINE = "{verb}: the mode record of this clone cannot be read: {problem}; nothing was sent"
IMPORT_FAILED_LINE = (
    "{verb}: the install mode cannot be read: importing " + INSTALL_MODE_MODULE + " raised {kind}: {error}; nothing "
    "was sent"
)
# The refusals of a team's claims place (issue #191 design C4, AC-5.1, AC-2.5): one the test marker refuses, and one
# whose text names the target (both paths, equal case folded; both numeric IDs, equal as numbers, DL-009).
CLAIMS_MARKER_LINE = (
    "{verb}: the test marker (-X " + TEST_MARKER_OPTION + ") is set and the claims place {place} is not a "
    "<namespace>/" + EPHEMERAL_PROJECT_PREFIX + "* project path; nothing was sent"
)
CLAIMS_TARGET_LINE = "{verb}: the claims place {place} ({record}) is the target project; nothing was sent"


def _handler_kinds() -> Dict[Callable[..., Any], str]:
    """The handler of each refused verb of the requirements' Glossary, `REFUSED`, `mr create`'s, `OPENS_PULL`, and the
    claim verbs' (issue #191 design C4): `issue start` and `issue release`, `CLAIMS_WRITE`; `issue claim-check` and
    `issue claims`, `CLAIMS_READ`. A parsed subcommand is found by the handler its parser carries."""
    from gitlab_api.commands import issue, label, mr  # loaded already: the parser imported every command module

    refused = (
        issue.create_issue,
        issue.comment_issue,
        issue.label_add_issue,
        issue.label_remove_issue,
        issue.assign_issue,
        issue.close_issue,
        issue.reopen_issue,
        label.create_label,
        mr.approve_mr,
        mr.merge_mr,
    )
    kinds: Dict[Callable[..., Any], str] = {handler: REFUSED for handler in refused}
    kinds[mr.create_mr] = OPENS_PULL
    kinds.update({handler: CLAIMS_WRITE for handler in (issue.start_issue, issue.release_issue)})
    kinds.update({handler: CLAIMS_READ for handler in (issue.claim_check_issue, issue.claims_issue)})
    return kinds


def _reads(*, operation: Operation) -> bool:
    """Whether `operation` is a read record: a REST record whose method is `GET`, or a GraphQL record whose document,
    its leading blanks stripped, starts with `query`."""
    if isinstance(operation, GraphQLOperation):
        return operation.document.lstrip().startswith(QUERY_KEYWORD)
    return operation.method == READ_METHOD


def _describes_only(*, args: argparse.Namespace) -> bool:
    """Whether a `call` gives no `--input` and `description` as the only attribute the names of
    `call.MEMBER_DESTINATIONS` give (`--query`, `-f`, `-F`, `--raw-field-file`, `--field-file`, `--file`), each read by
    `registry.attribute_name`."""
    from gitlab_api.commands import call  # loaded already: the parser imported it

    if getattr(args, call.ARG_RAW_BODY, None) is not None:
        return False
    given = {
        registry.attribute_name(name=each.name)
        for dest in call.MEMBER_DESTINATIONS
        for each in getattr(args, dest, None) or ()
    }
    return given == MR_UPDATE_ATTRIBUTES


def _call_kind(*, args: argparse.Namespace) -> Optional[str]:
    """Design C3 step 1 for `call`: the record is looked up as `call.prepare_call` looks it up, `registry.lookup` on the
    call's `--endpoint`. None for a read record (`_reads`), for the companion creation, for the merge-request update
    given `description` alone (`_describes_only`), and for an ID no record declares on that endpoint, which
    `call_operation` refuses before any request; `REFUSED` for every other record."""
    from gitlab_api.commands import call  # loaded already: the parser imported it

    operation_id = str(getattr(args, call.ARG_OPERATION_ID))
    try:
        operation = registry.lookup(operation_id=operation_id, endpoint=getattr(args, call.ARG_ENDPOINT, None))
    except ValueError:
        return None
    if _reads(operation=operation) or operation_id == OP_CREATE_A_PROJECT:
        return None
    if operation_id == OP_UPDATE_A_MERGE_REQUEST and _describes_only(args=args):
        return None
    return REFUSED


def _no_commit_kind(*, argv: Sequence[str], args: Optional[argparse.Namespace]) -> Optional[str]:
    """Design C3 step 1: `REFUSED` for a verb the no-commit install refuses, `OPENS_PULL` for `mr create`,
    `CLAIMS_WRITE` and `CLAIMS_READ` for the claim verbs (issue #191 design C4), None for every other subcommand. A
    delivery verb, handed to the steward unparsed (`args` None), is found by its name,
    `argv[0]`; a parsed subcommand by the handler its parser carries, and `call` by its record (`_call_kind`). It reads
    nothing of the clone and starts no process; the command modules it reads are the ones the parser imported."""
    if args is None:
        return REFUSED if argv and argv[0] in REFUSED_DELIVERY_VERBS else None
    from gitlab_api.commands import call  # loaded already: the parser imported it

    handler: Any = getattr(args, HANDLER, None)
    if handler is call.call_operation:
        return _call_kind(args=args)
    return _handler_kinds().get(handler)


def _verb_words(*, argv: Sequence[str], args: Optional[argparse.Namespace]) -> str:
    """The verb a refusal names: a delivery verb by its name, a group's subcommand by both words (`issue comment`), any
    other subcommand by its name (`call`)."""
    if args is None:
        return argv[0]
    words = (getattr(args, COMMAND_DEST, None), getattr(args, ACTION_DEST, None))
    return WORD_SEPARATOR.join(str(word) for word in words if word)


def _install_mode_module(*, verb: str) -> Optional[ModuleType]:
    """Design C3 step 2: the `install_mode` beside this script, imported now, as `run_tests.py` `install_mode_module`
    imports it: None where there is none (an install older than #177); any other failure of the import raises
    `GitLabNoCommitRefusedError` naming `verb` and the import error."""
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
    raise GitLabNoCommitRefusedError(
        message=IMPORT_FAILED_LINE.format(verb=verb, kind=type(failure).__name__, error=failure)
    )


def _refuse_undisclosed(*, install_mode: ModuleType, clone: Any, verb: str, record: str) -> None:
    """Design C3 step 4: `mr create` in a no-commit install is sent only where the record's disclosure answer
    (`install_mode.read_disclosure`) is `not-required`; `required` and `unasked` raise `GitLabNoCommitRefusedError`
    naming the answer and the record, `unasked` also the command the operator records it with. A disclosure member
    `install_mode` refuses raises its `ModeRecordError`."""
    answer = install_mode.read_disclosure(clone=clone)
    if answer == install_mode.DISCLOSURE_NOT_REQUIRED:
        return
    template = REQUIRED_LINE if answer == install_mode.DISCLOSURE_REQUIRED else UNASKED_LINE
    raise GitLabNoCommitRefusedError(message=template.format(verb=verb, answer=answer, record=record))


def _refuse_claims_place(*, place: str, project_id: Any, verb: str, record: str) -> None:
    """Issue #191 design C4, after steps 1 to 3: raise `GitLabNoCommitRefusedError` for a claims place the test marker
    refuses, one that is no `<namespace>/sff-test-*` path (`_is_ephemeral_project`), a numeric ID included (AC-5.1);
    and for a claims place whose text names the configured `project_id`: both paths, equal case folded, or both
    numeric IDs (`project_number`), equal as numbers (DL-009, AC-2.5). Where exactly one of the two is numeric it
    returns: the handler's first request, `issue._refuse_the_target_as_claims`, decides. It sends nothing."""
    if _test_marker_set() and not _is_ephemeral_project(project_id=place):
        raise GitLabNoCommitRefusedError(message=CLAIMS_MARKER_LINE.format(verb=verb, place=place))
    place_number = project_number(project_id=place)
    target_number = project_number(project_id=project_id)
    if place_number is not None and target_number is not None:
        same = place_number == target_number
    elif place_number is None and target_number is None:
        same = place.casefold() == str(project_id).casefold()
    else:
        return
    if same:
        raise GitLabNoCommitRefusedError(message=CLAIMS_TARGET_LINE.format(verb=verb, place=place, record=record))


def _judge_no_commit(*, install_mode: ModuleType, clone: Any, kind: str, verb: str, project_id: Any) -> Optional[str]:
    """Design C3 steps 2 to 4 and issue #191 design C4 for a verb of `kind` in the clone `clone`: None where the mode
    (`install_mode.read_mode`) is not `no-commit` (UB-1); in a no-commit clone a `REFUSED` verb raises (step 3) and
    `mr create` is judged by the disclosure answer (`_refuse_undisclosed`, step 4). A claim verb reads the claims place
    (`install_mode.read_claims`): none refuses a `CLAIMS_WRITE` verb as #172 refuses it (UB-2) and returns None for a
    `CLAIMS_READ` one; a place is judged (`_refuse_claims_place`) and returned. A record or claims member
    `install_mode` cannot read raises its `ModeRecordError`."""
    if install_mode.read_mode(clone=clone) != install_mode.MODE_NO_COMMIT:
        return None
    record = clone.record_path.as_posix()
    if kind == REFUSED:
        raise GitLabNoCommitRefusedError(message=NO_COMMIT_LINE.format(verb=verb, record=record))
    if kind == OPENS_PULL:
        _refuse_undisclosed(install_mode=install_mode, clone=clone, verb=verb, record=record)
        return None
    place: Optional[str] = install_mode.read_claims(clone=clone)
    if place is None:
        if kind == CLAIMS_WRITE:
            raise GitLabNoCommitRefusedError(message=NO_COMMIT_LINE.format(verb=verb, record=record))
        return None
    _refuse_claims_place(place=place, project_id=project_id, verb=verb, record=record)
    return place


def _refuse_no_commit(*, argv: Sequence[str], args: Optional[argparse.Namespace], project_id: Any) -> Optional[str]:
    """Design C3: raise `GitLabNoCommitRefusedError`, which `main` logs and maps to `EXIT_PROJECT_REFUSED`, for a verb
    `_no_commit_kind` classifies `REFUSED` or `OPENS_PULL` in a clone whose mode record holds `no-commit`; return None
    for any other. `_run` calls it right after `_refuse_unless_ephemeral` (UB-5; issue #191 UB-6) before the steward,
    and `_route` for the target's route (issue #186 design C4 steps 1 and 2) before a handler, so nothing is sent.

    Every other subcommand returns at once (UB-3). The mode is read from the working directory's clone
    (`install_mode.Clone.at`, `_judge_no_commit`): no `install_mode` beside this script, a directory outside git and a
    mode other than `no-commit` return None (UB-1); a record `install_mode` cannot read raises, naming the record and
    its problem (AC-1.2).

    Issue #191 design C4: a claim verb in a no-commit clone whose record names a claims place returns that place, the
    team's claims project, which `_run` sets on `args` (`DEST_CLAIMS_PROJECT`) after `_refuse_claims_place` judged it
    against the configured `project_id`. A `CLAIMS_WRITE` verb is refused as a `REFUSED` one is where the record names
    none or the import, the record or its claims member fails; a `CLAIMS_READ` verb returns None in each of those
    cases, so it reads the configured project as with no record (AC-2.5, DL-013)."""
    kind = _no_commit_kind(argv=argv, args=args)
    if kind is None:
        return None
    verb = _verb_words(argv=argv, args=args)
    try:
        install_mode = _install_mode_module(verb=verb)
    except GitLabNoCommitRefusedError:
        if kind == CLAIMS_READ:
            return None
        raise
    if install_mode is None:
        return None
    try:
        clone = install_mode.Clone.at(root=Path.cwd())
    except install_mode.NotAGitRepositoryError:
        return None
    try:
        return _judge_no_commit(install_mode=install_mode, clone=clone, kind=kind, verb=verb, project_id=project_id)
    except install_mode.ModeRecordError as error:
        if kind == CLAIMS_READ:
            return None
        raise GitLabNoCommitRefusedError(message=UNREADABLE_LINE.format(verb=verb, problem=error.message)) from None


# --- The companion route (issue #186 design C4) -------------------------------------------------------------------


# The tracker records of `call` (design § The verb routing table): a REST record whose path is one of these roots, or
# starts with one of them and `/`; a GraphQL record is never one.
PROJECT_PATH_ROOT = f"/projects/:{PATH_PROJECT}"
TRACKER_PATH_ROOTS: Tuple[str, ...] = (f"{PROJECT_PATH_ROOT}/issues", f"{PROJECT_PATH_ROOT}/labels")
TRACKER_PATH_PREFIXES: Tuple[str, ...] = tuple(f"{root}/" for root in TRACKER_PATH_ROOTS)
PORT_SEPARATOR = ":"
# Design § Error handling's companion refusals, one line each on standard error: `{checkout}` the companion checkout
# with `/`, `{companion}` its project path. None names a token, a body or the `origin` URL, whose authority can hold
# user information.
COMPANION_UNNAMED_LINE = "{verb}: the companion {checkout} cannot be named: {problem}; nothing was sent"
NO_PROJECT_ON_HOST = "its origin names no project on {hostname}"
COMPANION_MARKER_LINE = (
    "{verb}: the test marker (-X " + TEST_MARKER_OPTION + ") is set and the companion {companion} is not a "
    "<namespace>/" + EPHEMERAL_PROJECT_PREFIX + "* project path; nothing was sent"
)
COMPANION_DESTINATION_LINE = (
    "{verb}: a tracker write in companion mode goes to the companion {companion} only, and this one names {named}; "
    "nothing was sent"
)
COMPANION_TARGET_LINE = "{verb}: the companion {checkout} ({companion}) is the target; nothing was written"
COMPANION_UNCOMPARED_LINE = (
    "{verb}: the companion {checkout} ({companion}) could not be compared with the target: {problem}; nothing was "
    "written"
)
# The problems of `COMPANION_UNCOMPARED_LINE` beside a read's own `GitLabAPIError` (C4 step 6).
NO_INTEGER_ID = "the read of {which} answered no integer {field}"
NAME_NOT_HELD = "it answers as {name}, a name its origin does not hold"
NO_STRING_NAME = "the read of the companion answered no string {field}"
WHICH_COMPANION = "the companion"
WHICH_TARGET = "the target"


class Route(NamedTuple):
    """Design C4 § Data: where `_run` sends a parsed subcommand, the project its handler is given and the claims
    project set on `args` (`DEST_CLAIMS_PROJECT`). The target's route is today's; the companion's carries no claims
    project. A named tuple: a test loads this script by path with no `sys.modules` entry, where `dataclasses` cannot
    read the string annotations of a class of it."""

    project: str
    claims: Optional[str]


class CompanionCheckout(NamedTuple):
    """Design C4 step 2's answer: the `install_mode` module that read the clone, and the companion checkout it names,
    resolved."""

    install_mode: ModuleType
    checkout: Path


def _tracker_handlers() -> FrozenSet[Callable[..., Any]]:
    """Design C4 (§ The verb routing table): the handlers of the GitLab tracker verbs of the requirements' Glossary,
    `issue list`, `show`, `search`, `create`, `comment`, `start`, `release`, `claim-check`, `claims`, `label-add`,
    `label-remove`, `assign`, `close` and `reopen`, `label list` and `label create`, imported as `_handler_kinds`
    imports them. A parsed subcommand is found by the handler its parser carries."""
    from gitlab_api.commands import _issue_search, issue, label  # loaded already: the parser imported them

    return frozenset(
        {
            issue.list_issues,
            issue.show_issue,
            _issue_search.search_issues,
            issue.create_issue,
            issue.comment_issue,
            issue.start_issue,
            issue.release_issue,
            issue.claim_check_issue,
            issue.claims_issue,
            issue.label_add_issue,
            issue.label_remove_issue,
            issue.assign_issue,
            issue.close_issue,
            issue.reopen_issue,
            label.list_labels,
            label.create_label,
        }
    )


def _tracker_record(*, args: argparse.Namespace) -> Optional[RestOperation]:
    """The record of a `call` that is a tracker record, looked up as `_call_kind` looks it up: a REST record whose path
    is one of `TRACKER_PATH_ROOTS` or lies under one. None for any other subcommand, a GraphQL record, and an ID no
    record declares on the call's `--endpoint`."""
    from gitlab_api.commands import call  # loaded already: the parser imported it

    if getattr(args, HANDLER, None) is not call.call_operation:
        return None
    operation_id = str(getattr(args, call.ARG_OPERATION_ID))
    try:
        operation = registry.lookup(operation_id=operation_id, endpoint=getattr(args, call.ARG_ENDPOINT, None))
    except ValueError:
        return None
    if isinstance(operation, GraphQLOperation):
        return None
    if operation.path in TRACKER_PATH_ROOTS or operation.path.startswith(TRACKER_PATH_PREFIXES):
        return operation
    return None


def _is_tracker(*, args: argparse.Namespace) -> bool:
    """Design C4, C3's test: whether the parsed subcommand is a tracker verb, a handler `_tracker_handlers` holds or
    `call` of a tracker record (`_tracker_record`). Every other subcommand is a pull-request verb."""
    return getattr(args, HANDLER, None) in _tracker_handlers() or _tracker_record(args=args) is not None


def _target_route(*, argv: Sequence[str], args: argparse.Namespace, project_id: Any) -> Route:
    """Design C4 step 1, today's route: the configured `project_id`, the target, and the claims project
    `_refuse_no_commit` returns after its refusals (AC-2.1, UB-1, UB-2, UB-4)."""
    return Route(project=str(project_id), claims=_refuse_no_commit(argv=argv, args=args, project_id=project_id))


def _companion_checkout(*, verb: str) -> Optional[CompanionCheckout]:
    """Design C4 step 2: the companion checkout of the working directory's clone in companion mode
    (`install_mode.bound_companion`). None, step 1's route, where there is no `install_mode` or its import fails, the
    working directory is outside git, the mode record cannot be read, or no companion is bound: step 1's
    `_refuse_no_commit` then refuses a tracker write with today's line and lets a tracker read read the target. Any
    other `install_mode` error, a root record naming no usable root among them, raises `GitLabAPIError` with its
    message, as `_bind_framework_root` raises it."""
    try:
        install_mode = _install_mode_module(verb=verb)
    except GitLabNoCommitRefusedError:
        return None
    if install_mode is None:
        return None
    try:
        checkout = install_mode.bound_companion(clone=install_mode.Clone.at(root=Path.cwd()))
    except (install_mode.NotAGitRepositoryError, install_mode.ModeRecordError):
        return None
    except install_mode.InstallModeError as error:
        raise GitLabAPIError(message=str(error)) from None
    return None if checkout is None else CompanionCheckout(install_mode=install_mode, checkout=checkout)


def _bare_host(*, host: str) -> str:
    """`host` without a `:<port>` suffix, case folded (C4 step 3)."""
    return host.partition(PORT_SEPARATOR)[0].casefold()


def _origin_host(*, install_mode: ModuleType) -> Optional[str]:
    """C4 step 3's second host: that of the working directory's own `origin`, read as `companion_location` reads the
    checkout's (`run_git`, then `remote_location` of its first line); None where the read fails or the grammar refuses
    the URL, which is never logged."""
    asked = install_mode.run_git(directory=Path.cwd(), args=install_mode.GET_ORIGIN_URL)
    location = install_mode.remote_location(url=asked.first_line()) if asked.succeeded else None
    return None if location is None else str(location.host)


def _companion_path(*, bound: CompanionCheckout, verb: str, hostname: str) -> str:
    """Design C4 step 3 (AC-3.2): the companion, the project path of two or more parts its checkout's `origin` names
    (`install_mode.companion_location`) on a host that, with no port and case folded, is `gitlab.hostname`'s or that of
    the working directory's own `origin` (`_origin_host`, read only where the first differs); API requests still go to
    `gitlab.hostname` alone. A checkout that is not the top of a git checkout or has no `origin`, an `origin` the
    grammar refuses and one on another host raise `GitLabNoCommitRefusedError`, `COMPANION_UNNAMED_LINE` with the
    problem, the last two `NO_PROJECT_ON_HOST`. Nothing is sent."""
    install_mode = bound.install_mode
    shown = bound.checkout.as_posix()
    no_project = NO_PROJECT_ON_HOST.format(hostname=hostname)
    try:
        location = install_mode.companion_location(checkout=bound.checkout)
    except install_mode.CompanionOriginError as error:
        problem = no_project if error.problem == install_mode.ORIGIN_PROBLEM_NO_REPOSITORY else error.problem
        raise GitLabNoCommitRefusedError(
            message=COMPANION_UNNAMED_LINE.format(verb=verb, checkout=shown, problem=problem)
        ) from None
    if location.host != _bare_host(host=hostname) and location.host != _origin_host(install_mode=install_mode):
        raise GitLabNoCommitRefusedError(
            message=COMPANION_UNNAMED_LINE.format(verb=verb, checkout=shown, problem=no_project)
        )
    return str(location.path)


def _refuse_foreign_write(*, args: argparse.Namespace, companion: str, verb: str) -> None:
    """Design C4 step 5 (AC-3.1): a tracker-write `call`, a tracker record `_call_kind` answers `REFUSED` for, goes to
    the companion only. The `id` `call.path_values` yields with the companion path as `project` must be a path equal to
    the companion's, case folded, which a numeric `id` never is: the companion is named by path and nothing is sent to
    resolve a number. Any other raises `GitLabNoCommitRefusedError` naming the verb, the companion and what the call
    names, before any request."""
    record = _tracker_record(args=args)
    if record is None or _call_kind(args=args) != REFUSED:
        return
    from gitlab_api.commands import call  # loaded already: the parser imported it

    named = call.path_values(operation=record, project=companion, args=args).get(PATH_PROJECT, companion)
    if str(named).casefold() == companion.casefold():
        return
    raise GitLabNoCommitRefusedError(
        message=COMPANION_DESTINATION_LINE.format(verb=verb, companion=companion, named=named)
    )


def _project_id(*, transport: Transport, project: str, which: str) -> Tuple[int, Dict[str, Any]]:
    """One identity read (C4 step 6): `tenant-scale#retrieve-a-project` (`issue.OP_RETRIEVE_PROJECT`) of `project`, and
    the integer `id` and the body it answers (`docs/api-reference/gitlab/rest/tenant-scale.md` "Retrieve a project").
    A failed or unanswered read raises the transport's `GitLabAPIError`; an answer with no integer `id` raises one
    naming `which` project was read."""
    from gitlab_api.commands import issue  # loaded already: the parser imported it

    answer = registry.call(transport=transport, operation_id=issue.OP_RETRIEVE_PROJECT, values={PATH_PROJECT: project})
    body: Dict[str, Any] = answer if isinstance(answer, dict) else {}
    identifier = body.get(FIELD_ID)
    if not isinstance(identifier, int) or isinstance(identifier, bool):
        raise GitLabAPIError(message=NO_INTEGER_ID.format(which=which, field=FIELD_ID))
    return identifier, body


def _compare_with_target(*, transport: Transport, companion: str, target: Any, checkout: Path, verb: str) -> None:
    """Design C4 step 6 (AC-3.2, DL-003's guard), each refusal a `GitLabNoCommitRefusedError` before any write. A
    configured `project_id` that is a path equal to the companion's, case folded, is `COMPANION_TARGET_LINE` before any
    request. Otherwise the companion is read and then the target (`_project_id`), nothing after a read that fails, and
    a failed read or one with no integer `id` is `COMPANION_UNCOMPARED_LINE`. Equal `id`s are `COMPANION_TARGET_LINE`,
    judged after both reads and before the name, so a former name of the target is the target; then a companion
    answer whose `path_with_namespace` (`issue.FIELD_PATH_WITH_NAMESPACE`) differs from the companion path, each case
    folded, or holds no string, is `COMPANION_UNCOMPARED_LINE` (`NAME_NOT_HELD`, `NO_STRING_NAME`)."""
    from gitlab_api.commands import issue  # loaded already: the parser imported it

    shown = checkout.as_posix()
    same = COMPANION_TARGET_LINE.format(verb=verb, checkout=shown, companion=companion)
    if project_number(project_id=target) is None and companion.casefold() == str(target).casefold():
        raise GitLabNoCommitRefusedError(message=same)
    try:
        companion_id, answer = _project_id(transport=transport, project=companion, which=WHICH_COMPANION)
        target_id, _ = _project_id(transport=transport, project=str(target), which=WHICH_TARGET)
    except GitLabAPIError as error:
        problem = str(error)
    else:
        if companion_id == target_id:
            raise GitLabNoCommitRefusedError(message=same)
        name = answer.get(issue.FIELD_PATH_WITH_NAMESPACE)
        if isinstance(name, str) and name.casefold() == companion.casefold():
            return
        field = issue.FIELD_PATH_WITH_NAMESPACE
        problem = NAME_NOT_HELD.format(name=name) if isinstance(name, str) else NO_STRING_NAME.format(field=field)
    raise GitLabNoCommitRefusedError(
        message=COMPANION_UNCOMPARED_LINE.format(verb=verb, checkout=shown, companion=companion, problem=problem)
    )


def _route(*, argv: Sequence[str], args: argparse.Namespace, config: Mapping[str, Any], transport: Transport) -> Route:
    """Design C4: where `_run` sends a parsed subcommand, decided right after `_refuse_unless_ephemeral` (UB-5) and
    before any handler. Step 1: a pull-request verb (`_is_tracker` False) gets the target's route (`_target_route`), as
    #172 and #191 leave it. Step 2: so does a tracker verb of a clone not in companion mode (`_companion_checkout`
    None; UB-1, UB-2). In companion mode, in order, each refusal a `GitLabNoCommitRefusedError`: step 3, the companion
    named (`_companion_path`); step 4, under the test marker a companion that is no `<namespace>/sff-test-*` path is
    `COMPANION_MARKER_LINE` (AC-8.1); step 5, a tracker-write `call`'s destination (`_refuse_foreign_write`); these
    three before any request; step 6, the comparison with the target (`_compare_with_target`), whose two identity reads
    come before the verb's own requests. Step 7: the companion's route, with no claims project, so the handler runs its
    committed body on the companion (AC-1.1 to AC-1.3)."""
    project_id = config[FIELD_PROJECT_ID]
    if not _is_tracker(args=args):
        return _target_route(argv=argv, args=args, project_id=project_id)
    verb = _verb_words(argv=argv, args=args)
    bound = _companion_checkout(verb=verb)
    if bound is None:
        return _target_route(argv=argv, args=args, project_id=project_id)
    companion = _companion_path(bound=bound, verb=verb, hostname=str(config[FIELD_HOSTNAME]))
    if _test_marker_set() and not _is_ephemeral_project(project_id=companion):
        raise GitLabNoCommitRefusedError(message=COMPANION_MARKER_LINE.format(verb=verb, companion=companion))
    _refuse_foreign_write(args=args, companion=companion, verb=verb)
    _compare_with_target(
        transport=transport, companion=companion, target=project_id, checkout=bound.checkout, verb=verb
    )
    return Route(project=companion, claims=None)


# --- The command line ---------------------------------------------------------------------------------------------


def command_modules(*, package: ModuleType) -> List[ModuleType]:
    """Every command module of ``package``, sorted by name, found by scanning it with ``pkgutil.iter_modules`` (the
    pattern of ``registry.discover_families``); a module whose name starts with ``_`` is a helper and is skipped."""
    names = sorted(
        info.name
        for info in pkgutil.iter_modules(path=package.__path__)
        if not info.name.startswith(PRIVATE_MODULE_PREFIX)
    )
    return [importlib.import_module(name=f"{package.__name__}.{name}") for name in names]


def build_parser() -> argparse.ArgumentParser:
    """The parser of every discovered command module; no file lists the modules."""
    parser = argparse.ArgumentParser(
        prog=Path(__file__).name, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest=COMMAND_DEST, metavar=COMMAND_DEST, required=True)
    for module in command_modules(package=gitlab_api.commands):
        module.register(subparsers=subparsers)
    return parser


def _utf8_streams() -> None:
    """Standard output and standard error write UTF-8: on Windows a pipe otherwise uses the ANSI code page, which
    cannot print every character of a job trace or an issue."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding=TEXT_ENCODING, errors=STREAM_ERRORS)


def _report(*, error: GitLabAPIError) -> int:
    """Log a refusal or an API error, its message and then its details, and return the API-error exit code."""
    logger.error("%s", error)
    if error.details:
        logger.error("%s", error.details)
    return EXIT_API_ERROR


def _run(*, argv: List[str]) -> int:
    """A delivery verb goes to the merge steward with the rest of argv unparsed; anything else is parsed before the
    config is read, so a usage error exits 2 whatever the config, then served by its command module's handler.

    Each path resolves the framework root once (`_bind_framework_root`, issue #182) right before the config is read,
    so the settings and the token are the framework root's, and a root record that names no usable root raises first.
    Right after the config is read, `_refuse_unless_ephemeral` judges its `project_id`: before `steward_delegate` and
    before `Transport.from_config`, so a project the test marker refuses is sent nothing and reaches no steward. A
    config `_load_config` refuses raises before it. Right after it, in the delivery path, `_refuse_no_commit` refuses a
    verb of a no-commit install (issue #172 design C3), so the marker's refusal comes first (UB-5) and a refused verb
    reaches no steward.

    In the handler path the transport is built (it sends nothing) and `_route` (issue #186 design C4) decides where the
    handler goes, in place of that refusal: a pull-request verb, and a tracker verb outside companion mode, get the
    target's route, `_refuse_no_commit`'s refusals and its answer, the team's claims project or None (issue #191 design
    C4); in companion mode a tracker verb gets the companion's route after its checks and the two identity reads, or
    their refusal. The route's claims project is set on `args` as `DEST_CLAIMS_PROJECT`, which the claim handlers read,
    and the handler gets the transport and the route's project."""
    if argv and argv[0] in DELIVERY_VERBS:
        _bind_framework_root()
        config = _load_config()
        _refuse_unless_ephemeral(project_id=config[FIELD_PROJECT_ID])
        _refuse_no_commit(argv=argv, args=None, project_id=config[FIELD_PROJECT_ID])
        return steward_delegate(verb=argv[0], args=argv[1:], token=str(config[FIELD_TOKEN]), host=DELIVERY_HOST)
    parser = build_parser()
    args = parser.parse_args(args=argv)
    handler = getattr(args, HANDLER, None)
    if not callable(handler):
        parser.error(message=f"'{getattr(args, COMMAND_DEST)}' needs one of its subcommands (see --help)")
    _bind_framework_root()
    config = _load_config()
    _refuse_unless_ephemeral(project_id=config[FIELD_PROJECT_ID])
    transport = Transport.from_config(config=config)
    route = _route(argv=argv, args=args, config=config, transport=transport)
    setattr(args, DEST_CLAIMS_PROJECT, route.claims)  # positional: the built-in setattr takes no keyword arguments
    result = handler(
        transport=transport,
        project=route.project,
        in_progress_label=str(config[FIELD_IN_PROGRESS_LABEL]),
        args=args,
    )
    return EXIT_OK if result is None else int(result)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run one subcommand (``None``: ``sys.argv[1:]``) and return its exit code. A ``GitLabProjectRefusedError``, a
    project the test marker refuses (``_refuse_unless_ephemeral``) or, as its subclass ``GitLabNoCommitRefusedError``,
    a verb the no-commit install refuses (``_refuse_no_commit``), a claims place a claim handler refuses after its
    read of the claims project (issue #191 design C4), or a companion the companion route refuses (``_route``, issue
    #186 design C4), is logged and returns ``EXIT_PROJECT_REFUSED``, 2; a ``GitLabAPIError`` of any other kind is
    logged and returns 1 (design.md D7)."""
    _utf8_streams()
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        return _run(argv=arguments)
    except GitLabProjectRefusedError as error:
        logger.error("%s", error)
        return EXIT_PROJECT_REFUSED
    except GitLabAPIError as error:
        return _report(error=error)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
