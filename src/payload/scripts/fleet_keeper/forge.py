"""The forge client interface and its choice per project (issue #107, AC-4.4, AC-5.5, design D11 and D2).

``ForgeClient`` is the base of every forge client: ``FORGE``, the forge's name, is a class attribute; a client is
built ``Client(wrapper=...)`` with the project's own wrapper script, and ``open_issues(project=..., timeout=...)``
runs that wrapper in the project directory, bounded by ``timeout`` seconds, and answers the open issues as a tuple of
``IssueRecord``. An ``IssueRecord`` is frozen and holds what the issue cache keeps of an issue (AC-4.3): its
``number``, its label names, its assignee logins and its ``updated_at`` as answered; no title, body or comment.

The clients are the modules of ``fleet_keeper.forges``, discovered at start (design D2). ``check_forge_module`` is that
package's module contract: ``FORGE``, a non-empty string; ``WRAPPER``, a non-empty string, the file name of the wrapper
the client runs; ``FORGE_CLIENT``, a subclass of ``ForgeClient`` that can be built, leaving no method abstract. A
module missing any of them, or holding a wrong one, raises a ``KeeperError`` naming the module and the member, through
the member checks of ``adapter`` that every D2 check shares, and discovery skips it; an accepted module claims the keys
``FORGE`` and ``WRAPPER``, so a second module naming the same forge or the same wrapper is a ``duplicate``.

``select_forge(discovered=..., project=...)`` takes the project's wrapper as the gates choose it,
``hooklib.project_wrapper(project_dir=project.framework_root)`` (``delivery.host``, else the first of
``gitlab_wrapper.py`` and ``github_wrapper.py`` that exists in the framework root's ``scripts``), and answers the
``FORGE_CLIENT(wrapper=...)`` of the discovered module whose ``WRAPPER`` is that file's name. No wrapper, or no module
for it, answers None: the project is unsupported (AC-4.4), as a GitLab project is until a forges module for GitLab
ships (GL #129).

``hooklib`` is imported by name: the keeper's entry script places the hooks directory of its own copy on ``sys.path``
before it imports this package (design D3). Standard library only.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import ClassVar, Optional, Tuple

import hooklib
from fleet_keeper.adapter import class_member, owner_name, required_member, text_member
from fleet_keeper.discovery import Discovered
from fleet_keeper.registry import Project

# --- The module contract of ``fleet_keeper.forges`` (design D2) -----------------------------------------------------
MEMBER_FORGE = "FORGE"
MEMBER_WRAPPER = "WRAPPER"
MEMBER_FORGE_CLIENT = "FORGE_CLIENT"


@dataclass(frozen=True)
class IssueRecord:
    """What the keeper keeps of one open issue (AC-4.3): its number, label names, assignee logins and update time."""

    number: int
    labels: Tuple[str, ...]
    assignees: Tuple[str, ...]
    updated_at: str


class ForgeClient(abc.ABC):
    """A forge's client, run through the project's own wrapper script (design D11)."""

    #: The forge's name, as its module's ``FORGE``.
    FORGE: ClassVar[str]

    def __init__(self, *, wrapper: Path) -> None:
        self.wrapper = wrapper

    @abc.abstractmethod
    def open_issues(self, *, project: Path, timeout: float) -> Tuple[IssueRecord, ...]:
        """The open issues of the project whose directory is `project`, read by running the wrapper there within
        `timeout` seconds. Raises ``ForgeCallError`` when the wrapper fails and ``ForgeAnswerError`` when its answer
        is not the list it reads."""


def check_forge_module(*, module: ModuleType) -> Tuple[str, ...]:
    """The keys `module` claims, its ``FORGE`` and its ``WRAPPER``, when it meets the forges contract of design D2:
    each a non-empty string, and ``FORGE_CLIENT`` a ``ForgeClient`` that can be built; otherwise ``KeeperError``
    naming the module and the member."""
    owner = owner_name(module=module)
    forge = text_member(owner=owner, member=MEMBER_FORGE, value=required_member(module=module, member=MEMBER_FORGE))
    wrapper = text_member(
        owner=owner, member=MEMBER_WRAPPER, value=required_member(module=module, member=MEMBER_WRAPPER)
    )
    class_member(module=module, member=MEMBER_FORGE_CLIENT, base=ForgeClient)
    return (forge, wrapper)


def select_forge(*, discovered: Discovered, project: Project) -> Optional[ForgeClient]:
    """The client of the discovered forges module whose ``WRAPPER`` is the name of the project's wrapper, as
    ``hooklib.project_wrapper`` of its framework root chooses it, built with that wrapper; None when the framework
    root has no wrapper or no module serves it (design D11, AC-4.4)."""
    wrapper: Optional[Path] = hooklib.project_wrapper(project_dir=project.framework_root)
    if wrapper is None:
        return None
    for module in discovered.modules:
        if getattr(module, MEMBER_WRAPPER, None) == wrapper.name:
            client: ForgeClient = getattr(module, MEMBER_FORGE_CLIENT)(wrapper=wrapper)
            return client
    return None
