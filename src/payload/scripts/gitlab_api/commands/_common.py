"""What the command modules of ``gitlab_api.commands`` share (issue #13, design.md D6): not a command module itself.

Its name starts with ``_``, so the entry script's discovery (``gitlab_wrapper.command_modules``) skips it. It holds:

- the two output forms of a subcommand's result on standard output (the diagnostics go to standard error through
  ``logging``): ``print_json``, ``json.dumps(..., indent=2)`` and a line end, and ``print_bytes``, a body that is not
  JSON by its ``Content-Type`` written as its bytes unchanged, with no line end added (issue #41, design.md D3):
  ``sys.stdout`` is flushed first, so the text already written comes before the bytes, which go to
  ``sys.stdout.buffer``;
- ``EXIT_REFUSED``, the exit code of a ``call`` refused before any request is sent: 2, the code of argparse's usage
  error (issue #41, design.md D4);
- the argument helpers every module builds its argv group with: ``add_group`` (a group such as ``issue``, whose
  subcommands are required), ``add_command`` (one subcommand and its handler, ``set_defaults(handler=...)`` as the
  entry script reads it) and ``add_iid`` (the ``<iid>`` positional);
- the ``FIELD_*`` keys more than one command module reads or sends, and ``PATH_PROJECT``, the ``:id`` path value of
  every project record (D6: ``:id`` is always the configured ``project``). A key only one module reads is defined in
  that module;
- the test marker and the target predicate (issue #79, design.md D3), which the entry script's project guard and
  ``call``'s class refusal both read: ``TEST_MARKER_OPTION``, the interpreter option ``-X sff_test_marker`` the GitLab
  forge suite starts every wrapper with; ``marker_set()``, whether ``sys._xoptions`` holds it when it is called;
  ``EPHEMERAL_PROJECT_PREFIX`` and ``PROJECT_PATH_SEPARATOR``; and ``is_ephemeral_project(*, project_id)``, whether a
  project ID is a ``<namespace>/sff-test-*`` path. ``gitlab_wrapper.py`` imports all of them but
  ``PROJECT_PATH_SEPARATOR`` and binds its ``_test_marker_set`` and ``_is_ephemeral_project`` to the two functions;
  nothing here imports the entry script;
- the team's claims place (issue #191, design C4): ``DEST_CLAIMS_PROJECT``, the ``args`` attribute on which the entry
  script's ``_run`` sets the claims project its ``_refuse_no_commit`` returns (None outside team mode), which the claim
  handlers and the list verb of ``commands/issue.py`` read; and ``project_number(*, project_id)``, the number a project
  ID names where it is numeric (an ``int`` or a text of ASCII digits), else None, which both the entry script's text
  check of the claims place and the handlers' read of a mixed form (DL-009) read.

The handler contract (the comment above ``gitlab_wrapper.COMMAND_DEST``): ``handler(transport=, project=,
in_progress_label=, args=)`` returns ``None`` (exit 0) or the exit code; a ``GitLabAPIError`` propagates to ``main``,
which logs it and exits 1.

Standard library only; Python 3.9.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import TYPE_CHECKING, Any, Callable, Optional

# The `:id` path parameter of every `/projects/:id/...` record; its value is the configured project.
PATH_PROJECT = "id"

# Keys more than one command module reads or sends: a user's, pipeline's or job's `id` (`issue`, `pipeline`), and the
# `title` and `description` an `issue create`, `label create` or `mr create` sends (rest/plan.md, rest/ai-coding.md).
FIELD_ID = "id"
FIELD_TITLE = "title"
FIELD_DESCRIPTION = "description"

# The `dest` of a group's subcommand choice. The entry script's top-level choice is `subcommand`
# (`gitlab_wrapper.COMMAND_DEST`), so a group uses another name.
ACTION_DEST = "action"
IID_ARGUMENT = "iid"
JSON_INDENT = 2
LINE_END = "\n"
# A refusal decided before any request is sent; argparse's usage error exits with the same code.
EXIT_REFUSED = 2

# The test marker (issue #10 design.md D2; issue #79 design.md D3): the interpreter option `-X sff_test_marker`, which
# CPython maps to `True` in `sys._xoptions`. While it is set, the entry script serves only a configured `project_id`
# that is a `<namespace>/sff-test-*` path, and `call` sends a record of `DESTRUCTIVE_OPERATIONS` only to such a
# project. The values are `github_api/commands/_common.py`'s `TEST_MARKER_OPTION` and `EPHEMERAL_REPOSITORY_PREFIX`;
# nothing is imported from that package.
TEST_MARKER_OPTION = "sff_test_marker"
EPHEMERAL_PROJECT_PREFIX = "sff-test-"
PROJECT_PATH_SEPARATOR = "/"

# Issue #191 design C4: the `args` attribute that carries the team's claims project into the handlers (None outside
# team mode), and a numeric project ID, applied with `re.fullmatch`: ASCII digits, as `install_mode.CLAIMS_PLACE_RE`'s
# numeric form; `[0-9]`, not `\d`, so no non-ASCII digit matches.
DEST_CLAIMS_PROJECT = "claims_project"
PROJECT_NUMBER_RE = re.compile(pattern=r"[0-9]+")

# A handler as the entry script calls it (design.md D6).
Handler = Callable[..., Optional[int]]

if TYPE_CHECKING:
    SubParsers = argparse._SubParsersAction[argparse.ArgumentParser]


def marker_set() -> bool:
    """Whether this interpreter was started with `-X sff_test_marker`, read from ``sys._xoptions`` when it is called;
    an interpreter without ``sys._xoptions`` has no marker."""
    return TEST_MARKER_OPTION in getattr(sys, "_xoptions", {})


def is_ephemeral_project(*, project_id: Any) -> bool:
    """Whether ``project_id`` is an ``sff-test-*`` project path: a ``str`` holding ``/`` whose part before its last
    ``/`` is not empty and whose part after it starts with ``EPHEMERAL_PROJECT_PREFIX``. A number, or a text without
    ``/``, is not one."""
    if not isinstance(project_id, str):
        return False
    namespace, separator, name = project_id.rpartition(PROJECT_PATH_SEPARATOR)
    return bool(separator) and bool(namespace) and name.startswith(EPHEMERAL_PROJECT_PREFIX)


def project_number(*, project_id: Any) -> Optional[int]:
    """The number ``project_id`` names where it is a numeric project ID: an ``int`` (a ``bool`` is none), or a ``str``
    that is the whole of ``PROJECT_NUMBER_RE``, read as a number, so a leading zero names the same project; None for a
    path or any other value (issue #191 design C4, DL-009)."""
    if isinstance(project_id, bool):
        return None
    if isinstance(project_id, int):
        return project_id
    if isinstance(project_id, str) and PROJECT_NUMBER_RE.fullmatch(string=project_id) is not None:
        return int(project_id)
    return None


def print_json(*, value: Any) -> None:
    """Write ``value`` as indented JSON on standard output, the result of a subcommand."""
    sys.stdout.write(json.dumps(obj=value, indent=JSON_INDENT) + LINE_END)


def print_bytes(*, data: bytes) -> None:
    """Write ``data`` on standard output unchanged, with no line end added: ``sys.stdout`` is flushed first, then the
    bytes go to ``sys.stdout.buffer`` (Python docs, ``sys.stdout``: "to write bytes to stdout, use
    ``sys.stdout.buffer.write``")."""
    sys.stdout.flush()
    sys.stdout.buffer.write(data)  # positional: a binary stream's write takes its bytes positional-only


def add_group(*, subparsers: SubParsers, name: str, help_text: str) -> SubParsers:
    """Add the argv group ``name`` (``issue``, ``pipeline``) and return the action its subcommands are added to; a
    group without one of its subcommands is a usage error (exit 2)."""
    group = subparsers.add_parser(name=name, help=help_text, description=help_text)
    return group.add_subparsers(dest=ACTION_DEST, metavar=ACTION_DEST, required=True)


def add_command(*, subparsers: SubParsers, name: str, handler: Handler, help_text: str) -> argparse.ArgumentParser:
    """Add the subcommand ``name`` served by ``handler`` and return its parser, for the subcommand's own arguments."""
    parser = subparsers.add_parser(name=name, help=help_text, description=help_text)
    parser.set_defaults(handler=handler)
    return parser


def add_iid(*, parser: argparse.ArgumentParser, help_text: str) -> None:
    """Add the ``<iid>`` positional: an integer, so a value that is not one is a usage error (exit 2)."""
    parser.add_argument(IID_ARGUMENT, type=int, help=help_text)
