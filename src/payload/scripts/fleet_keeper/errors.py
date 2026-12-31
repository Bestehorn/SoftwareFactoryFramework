"""The keeper's exceptions (issue #107, design § Components): ``KeeperError`` and the kinds it raises.

Every failure a keeper module reports is a ``KeeperError``, so a verb has one handler and maps each kind to its exit
code (design D14). ``details`` holds one line per problem, the message itself when none is given, as
``framework_installer.errors.InstallerError`` holds them. A message names the file, the directory, the member or the
project at fault, never a value of a forge answer (design D11, § Security Considerations).
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple


class KeeperError(Exception):
    """A refusal or a failure of the keeper: the base of every error it raises."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class HooksImportError(KeeperError):
    """No hooks directory of the copy holds both ``hooklib.py`` and ``supervisor.py``, or the one that does holds
    hooks that are not this framework's: the message names the directory, or every candidate (design D3)."""


class ConfigError(KeeperError):
    """The host config is not the shape the keeper reads: the message names the file and the member (design D4)."""


class HostLockBusyError(KeeperError):
    """Another keeper holds the host lock (design D5)."""


class StageError(KeeperError):
    """A stage failed its tick: the message names each project that failed (design D10)."""


class ForgeCallError(KeeperError):
    """The project's wrapper timed out or exited non-zero: ``details`` carries its exit code and standard error
    (design D11)."""


class ForgeAnswerError(KeeperError):
    """The wrapper's answer is not the list of issues the keeper reads: the message names the entry's index and the
    field, never a value of the answer (design D11)."""


class CacheMissingError(KeeperError):
    """A project's issue cache does not exist (design D10 step 3)."""


class CacheUnreadableError(KeeperError):
    """A project's issue cache exists but is not the shape the keeper writes (design D10 step 3)."""


class StateWriteError(KeeperError):
    """A project's fleet state could not be written (design D10 step 5)."""


class NoAdapterError(KeeperError):
    """No OS adapter serves this platform, so no leg can start (design D12)."""
