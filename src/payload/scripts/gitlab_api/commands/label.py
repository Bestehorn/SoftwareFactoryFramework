"""The ``label`` subcommands of the GitLab wrapper (issue #13, design.md D6; UB-1)::

    label list                                                        every page
    label create (--name N | --name-file PATH) --color C [--description D | --description-file PATH]

Each handler composes the ``plan`` family's project label records by id through ``gitlab_api.registry``
(``rest/plan.md`` "Project labels API"): ``name`` and ``color`` are required by "Create a project label", and
``description`` is sent only when the flag is given. A body goes as JSON. Every result is printed as JSON on standard
output; a failure raises ``GitLabAPIError``, which the entry script logs on standard error and exits 1 with.

``label create`` of a name that exists (issue #93, design.md D9; AC-7.3, UB-5): the docs state no status for a taken
name (docs.gitlab.com/api/labels), so a create answering any error is followed by one read of the label by its name,
``plan#retrieve-a-project-label``, as the claim label's acquire in ``commands/issue.py`` reads its label back. The read
sends no query, so the record's default ``include_ancestor_groups`` ``true`` (``rest/plan.md`` "Retrieve a project
label") answers a group label of that name as well. A read answering the label prints it, exit 0; a read answering
``404`` raises the create's error, exit 1; any other read error propagates. An absent label is created as before: one
create, no read.

The file options (issue #187, design.md D3): ``--name-file`` and ``--description-file`` are registered beside ``--name``
and ``--description`` by ``text_file.add_text_pair``, each pair one mutually exclusive group stored under the inline
option's destination, so ``create_label`` reads ``args.name`` and ``args.description`` as before. The ``--name`` group
is required, as ``--name`` was; the ``--description`` group is not. Both of a pair given, or neither of the ``--name``
pair, is argparse's usage error, exit 2, before any request.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Optional

from gitlab_api import registry
from gitlab_api.commands._common import FIELD_DESCRIPTION, PATH_PROJECT, add_command, add_group, print_json
from gitlab_api.errors import GitLabAPIError
from gitlab_api.text_file import add_text_pair

if TYPE_CHECKING:
    from gitlab_api.commands._common import SubParsers
    from gitlab_api.transport import Transport

GROUP = "label"

# The records the handlers compose (design.md D6; issue #93 design.md D9).
OP_LIST_LABELS = "plan#list-all-project-labels"
OP_CREATE_LABEL = "plan#create-a-project-label"
OP_READ_LABEL = "plan#retrieve-a-project-label"

# The `:label_id` path parameter of `plan#retrieve-a-project-label`: the label's id or its name.
PATH_LABEL_ID = "label_id"

# Body keys only this module sends (rest/plan.md "Project labels API: Create a project label").
FIELD_NAME = "name"
FIELD_COLOR = "color"

# `label create`'s text options, each sharing its argparse destination with its file option (issue #187, design.md D3).
OPTION_NAME = "--name"
OPTION_DESCRIPTION = "--description"
DEST_NAME = "name"
DEST_DESCRIPTION = "description"


def _read_label(*, transport: Transport, project: str, name: str) -> Optional[Any]:
    """The label ``name`` as ``plan#retrieve-a-project-label`` answers it, read with no query; ``None`` when the read
    answers ``404``. Any other error propagates."""
    values = {PATH_PROJECT: project, PATH_LABEL_ID: name}
    try:
        return registry.call(transport=transport, operation_id=OP_READ_LABEL, values=values)
    except GitLabAPIError as error:
        if error.status_code == HTTPStatus.NOT_FOUND:
            return None
        raise


# --- The handlers (design.md D6) ----------------------------------------------------------------------------------


def list_labels(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``label list``: the project's labels, every page."""
    values = {PATH_PROJECT: project}
    print_json(value=list(registry.pages(transport=transport, operation_id=OP_LIST_LABELS, values=values)))


def create_label(*, transport: Transport, project: str, in_progress_label: str, args: argparse.Namespace) -> None:
    """``label create --name N --color C [--description D]``: the created label; ``description`` is not sent when the
    flag is absent. A create answering an error prints the label of that name a read-back finds, and raises the
    create's error when the read answers ``404`` (issue #93, design.md D9)."""
    values = {
        PATH_PROJECT: project,
        FIELD_NAME: args.name,
        FIELD_COLOR: args.color,
        FIELD_DESCRIPTION: args.description,
    }
    try:
        created = registry.call(transport=transport, operation_id=OP_CREATE_LABEL, values=values)
    except GitLabAPIError:
        existing = _read_label(transport=transport, project=project, name=args.name)
        if existing is None:
            raise
        print_json(value=existing)
        return
    print_json(value=created)


# --- The argv group -----------------------------------------------------------------------------------------------


def register(subparsers: SubParsers) -> None:
    """Add the ``label`` group and its subcommands to the entry script's top-level ``subparsers``."""
    group = add_group(subparsers=subparsers, name=GROUP, help_text="GitLab project labels: list and create them")
    add_command(subparsers=group, name="list", handler=list_labels, help_text="list the project's labels, every page")
    create = add_command(
        subparsers=group,
        name="create",
        handler=create_label,
        help_text="create a project label; one of that name that exists already is printed instead",
    )
    name = create.add_mutually_exclusive_group(required=True)
    add_text_pair(group=name, option=OPTION_NAME, dest=DEST_NAME, help_text="the label's name")
    create.add_argument("--color", required=True, help="the label's color, such as #d9534f")
    description = create.add_mutually_exclusive_group()
    add_text_pair(
        group=description, option=OPTION_DESCRIPTION, dest=DEST_DESCRIPTION, help_text="the label's description"
    )
