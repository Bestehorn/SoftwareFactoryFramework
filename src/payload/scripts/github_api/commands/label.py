"""The ``label`` subcommands of the GitHub wrapper (issue #93, design.md D9, AC-7.3), the group GitLab already has::

    label create (--name N | --name-file PATH) --color C [--description D | --description-file PATH]

``register`` adds the ``label`` group and its ``create`` verb; the verb's parser carries ``cmd_label_create`` as
``handler``, which the entry script calls as ``handler(transport=..., owner=..., repo=..., args=...)``. The handler
sends ``issues/create-label`` with ``name``, ``color`` (hexadecimal, without a leading ``#``: rest/issues.md "Create a
label") and ``description``, the last only when ``--description`` is given, and prints the created label with
``_common.print_json``. On an error answer it reads the label (``issues/get-label``): present, whoever created it (a
taken name answers GitHub's ``422`` "Validation Failed", the answer ``claim._names_taken`` reads), it prints the label
as read, exit 0; absent (the read answers ``404``) it raises the create's own error, which the entry script logs with
its details, nothing on standard output, exit 1. A read failing otherwise raises that read's error, exit 1.

The file options (issue #187, design.md D2): ``--name-file`` and ``--description-file`` are registered beside ``--name``
and ``--description`` by ``text_file.add_text_pair``, each pair one mutually exclusive group stored under the inline
option's destination, so the handler reads ``args.name`` and ``args.description`` as before. The ``--name`` group is
required, as ``--name`` was; the ``--description`` group is not. Both of a pair given, or neither of the ``--name``
pair, is argparse's usage error, exit 2, before any request.

Every record id, path parameter and body field this module reads beside ``_common.py``'s is its own constant; it
imports no other command module. Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
from typing import Any, Dict, Optional

from github_api import registry
from github_api.commands._common import FIELD_NAME, print_json
from github_api.errors import GitHubAPIError
from github_api.text_file import add_text_pair
from github_api.transport import Transport

# The records the verb sends (docs/api-reference/github/rest/issues.md "Create a label", "Get a label").
OP_CREATE_LABEL = "issues/create-label"
OP_GET_LABEL = "issues/get-label"

PATH_OWNER = "owner"
PATH_REPO = "repo"
PATH_LABEL_NAME = "name"

# The create's body fields beside ``_common.FIELD_NAME``.
FIELD_COLOR = "color"
FIELD_DESCRIPTION = "description"

#: The status of a read that found no label.
STATUS_NOT_FOUND = 404

GROUP_LABEL = "label"
CMD_CREATE = "create"
#: The ``argparse`` ``dest`` of the verb chosen inside the group.
DEST_LABEL_SUBCOMMAND = "label_subcommand"
OPTION_NAME = "--name"
OPTION_COLOR = "--color"
OPTION_DESCRIPTION = "--description"
#: The ``argparse`` destinations of ``--name`` and ``--description``, each shared with its file option.
DEST_NAME = "name"
DEST_DESCRIPTION = "description"
GROUP_HELP = "Repository labels: 'label create'"
CREATE_HELP = (
    "Create a repository label; one of that name that exists already is read and printed instead: exit 0 the label "
    "printed, 1 the create failed and no such label exists"
)
NAME_HELP = "The label's name"
COLOR_HELP = "The label's colour: six hexadecimal digits without a leading '#', such as 0e8a16"
DESCRIPTION_HELP = "The label's description (not sent when absent)"


def _repository_params(*, owner: str, repo: str) -> Dict[str, Any]:
    """The path parameters of a repository-level record."""
    return {PATH_OWNER: owner, PATH_REPO: repo}


def _read_label(*, transport: Transport, owner: str, repo: str, name: str) -> Optional[Any]:
    """The label ``name`` as ``issues/get-label`` answers it; ``None`` when it answers ``404`` (no such label). Any
    other error is raised."""
    try:
        return registry.call(
            transport=transport,
            operation_id=OP_GET_LABEL,
            path_params={**_repository_params(owner=owner, repo=repo), PATH_LABEL_NAME: name},
        )
    except GitHubAPIError as error:
        if error.status_code == STATUS_NOT_FOUND:
            return None
        raise


def cmd_label_create(*, transport: Transport, owner: str, repo: str, args: argparse.Namespace) -> None:
    """``label create``: create the label and print it; on an error answer read it, printing the label when it
    exists and raising the create's error when it does not."""
    body: Dict[str, Any] = {FIELD_NAME: args.name, FIELD_COLOR: args.color}
    if args.description is not None:
        body[FIELD_DESCRIPTION] = args.description
    try:
        label = registry.call(
            transport=transport,
            operation_id=OP_CREATE_LABEL,
            path_params=_repository_params(owner=owner, repo=repo),
            body=body,
        )
    except GitHubAPIError as create_error:
        label = _read_label(transport=transport, owner=owner, repo=repo, name=args.name)
        if label is None:
            raise create_error
    print_json(value=label)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Add the ``label`` group and its ``create`` verb to the entry script's ``subparsers``, the verb carrying
    ``cmd_label_create`` as its ``handler``."""
    group = subparsers.add_parser(name=GROUP_LABEL, help=GROUP_HELP)
    nested = group.add_subparsers(dest=DEST_LABEL_SUBCOMMAND, required=True)
    parser = nested.add_parser(name=CMD_CREATE, help=CREATE_HELP)
    name = parser.add_mutually_exclusive_group(required=True)
    add_text_pair(group=name, option=OPTION_NAME, dest=DEST_NAME, help_text=NAME_HELP)
    parser.add_argument(OPTION_COLOR, required=True, help=COLOR_HELP)
    description = parser.add_mutually_exclusive_group()
    add_text_pair(group=description, option=OPTION_DESCRIPTION, dest=DEST_DESCRIPTION, help_text=DESCRIPTION_HELP)
    parser.set_defaults(handler=cmd_label_create)
