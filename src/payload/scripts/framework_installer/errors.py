"""The installer engine's exceptions (issue #168, design § Components): ``InstallerError`` and the kinds it raises.

Every failure the engine reports is an ``InstallerError``, so ``cli.main`` has one handler, which maps each kind to its
exit status (design D10). The message names the tag, the path or the git step at fault, never the framework source
(design § Operability, "Logs"). ``details`` holds one line per problem, the message itself when there is one, as
``framework_update_check.UpdateCheckError`` and ``framework_settings.SettingsError`` hold them; a ``WriteError``'s
``details`` lists the paths written before it failed.
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple


class InstallerError(Exception):
    """A refusal or a failure of the engine: the base of every error it raises."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class RefusedError(InstallerError):
    """A call the engine refuses before it writes anything: a tag, a project state or a branch the verb does not
    accept (design D8 "Order", D2)."""


class NoLockError(InstallerError):
    """The project holds no lock (``config/framework-lock.json``) where the verb needs one (design D10)."""


class ReleaseError(InstallerError):
    """A release whose files the engine refuses to read, such as a link or a gitlink under a layout row (design
    § Security Considerations, "Links in a release")."""


class EntriesError(InstallerError):
    """A structured file's project copy that its entry format cannot parse: text that is not UTF-8, a
    ``.claude/settings.json`` that is not a JSON object, or an entry the union cannot place (issue #170 design D4).
    ``plan`` names such a path ``changed since install``."""


class GitCallError(InstallerError):
    """A git process that could not start, did not finish within its bound, exited with a status its step does not
    expect, or printed an answer the engine cannot read: the message names the step, git's exit status and git's
    standard error folded to one line (design § Git calls, "Process")."""


class WriteError(InstallerError):
    """A failure after the first write (design § Data flow, ``apply`` step 4): ``details`` lists every path written
    before it, and nothing else (AC-5.5)."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message=message, details=details)
        self.details = tuple(details) if details is not None else ()
