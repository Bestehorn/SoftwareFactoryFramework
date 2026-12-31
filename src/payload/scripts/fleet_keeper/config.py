"""The keeper's host config (issue #107, design D4 "Config"; AC-3.4): the two safe-mode thresholds, read at start.

``load_config(path=...)`` reads the host config file, ``fleet/host/config.json`` under the host root
(``paths.HostPaths.config``), and answers a ``KeeperConfig``. The file is optional, and its shape is::

    {"safe_mode": {"enter_after_failing_ticks": n, "leave_after_healthy_ticks": n}}

A file that does not exist, a file without ``safe_mode`` and a ``safe_mode`` that sets neither member all give the
defaults; a member the file does not set takes its own default: ``DEFAULT_ENTER_AFTER_FAILING_TICKS``, three, the
report's §2 "three failing ticks", and ``DEFAULT_LEAVE_AFTER_HEALTHY_TICKS``, three, an assumption X3 #119 calibrates.
Members the keeper does not read, at the top level or in ``safe_mode``, are left to their owners (K9 #114).

Each refusal is one ``ConfigError`` whose message names the file and, below the top level, the member; its
``details`` hold one line per problem, each naming the file:

* a file that exists but cannot be read, that is not UTF-8 text, that holds no JSON, or whose JSON is not an object;
* a ``safe_mode`` that is not an object;
* a member that is not a positive integer: a ``bool`` (JSON ``true`` is an ``int`` to Python), any other type that is
  not an ``int`` (``3.0`` and ``"3"`` included), zero, or below zero.

Both members are checked before the refusal is raised, so one start names every bad member. The keeper's start-up
calls ``load_config`` before it takes the host lock, so a bad config fails the start without holding the lock (design
D14 step 2). Reading the file is the only effect. Standard library only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping

from fleet_keeper.errors import ConfigError

#: Design D4: three consecutive failing ticks enter safe mode (the report's §2); three healthy ones leave it.
DEFAULT_ENTER_AFTER_FAILING_TICKS = 3
DEFAULT_LEAVE_AFTER_HEALTHY_TICKS = 3
#: The smallest threshold the config may set: a positive integer (AC-3.4).
MINIMUM_THRESHOLD = 1
#: The encoding of the config file's text.
TEXT_ENCODING = "utf-8"

# --- The file's members (design D4) ---------------------------------------------------------------------------------
MEMBER_SAFE_MODE = "safe_mode"
MEMBER_ENTER_AFTER_FAILING_TICKS = "enter_after_failing_ticks"
MEMBER_LEAVE_AFTER_HEALTHY_TICKS = "leave_after_healthy_ticks"
#: Each member of ``safe_mode`` the keeper reads, with the default it takes when the file does not set it.
THRESHOLD_DEFAULTS: Mapping[str, int] = {
    MEMBER_ENTER_AFTER_FAILING_TICKS: DEFAULT_ENTER_AFTER_FAILING_TICKS,
    MEMBER_LEAVE_AFTER_HEALTHY_TICKS: DEFAULT_LEAVE_AFTER_HEALTHY_TICKS,
}


@dataclass(frozen=True)
class KeeperConfig:
    """The host config the keeper runs with: the consecutive failing ticks that enter safe mode and the consecutive
    healthy ticks that leave it (design D4, D9). Each field is named as its member of ``safe_mode``."""

    enter_after_failing_ticks: int = DEFAULT_ENTER_AFTER_FAILING_TICKS
    leave_after_healthy_ticks: int = DEFAULT_LEAVE_AFTER_HEALTHY_TICKS


def load_config(*, path: Path) -> KeeperConfig:
    """The ``KeeperConfig`` the host config file `path` sets, the defaults where it sets nothing and when it does not
    exist. Raises ``ConfigError`` naming `path`, and the member, for each shape design D4 refuses."""
    try:
        content = path.read_bytes()
    except FileNotFoundError:
        return KeeperConfig()
    except OSError as error:
        raise ConfigError(message=f"{path}: cannot be read: {type(error).__name__}: {error}") from error
    document = parsed_document(path=path, content=content)
    if MEMBER_SAFE_MODE not in document:
        return KeeperConfig()
    safe_mode = document[MEMBER_SAFE_MODE]
    if not isinstance(safe_mode, dict):
        raise ConfigError(message=f"{path}: {MEMBER_SAFE_MODE} is {type(safe_mode).__name__}, not a JSON object")
    thresholds = checked_thresholds(path=path, safe_mode=safe_mode)
    return KeeperConfig(
        enter_after_failing_ticks=thresholds[MEMBER_ENTER_AFTER_FAILING_TICKS],
        leave_after_healthy_ticks=thresholds[MEMBER_LEAVE_AFTER_HEALTHY_TICKS],
    )


def parsed_document(*, path: Path, content: bytes) -> Dict[str, Any]:
    """The JSON object the bytes `content` of `path` hold; bytes that are not one raise ``ConfigError`` naming `path`
    (precedent ``framework_installer.layout._document``)."""
    try:
        document: object = json.loads(s=content.decode(encoding=TEXT_ENCODING))
    except UnicodeDecodeError:
        problem = f"not {TEXT_ENCODING} text"
    except json.JSONDecodeError as error:
        problem = f"not valid JSON: {error.msg} at line {error.lineno}, column {error.colno}"
    except (ValueError, RecursionError) as error:
        # An integer over the interpreter's digit limit, or nesting deeper than the recursion limit.
        problem = f"not valid JSON: {type(error).__name__}"
    else:
        if isinstance(document, dict):
            return document
        problem = f"{type(document).__name__}, not a JSON object"
    raise ConfigError(message=f"{path}: {problem}")


def checked_thresholds(*, path: Path, safe_mode: Mapping[str, Any]) -> Dict[str, int]:
    """Each member of ``THRESHOLD_DEFAULTS``: the value `safe_mode` sets, else its default. Every member set to
    anything but a positive integer is one line of the one ``ConfigError`` raised, naming `path` and the member."""
    thresholds: Dict[str, int] = {}
    problems: List[str] = []
    for member, default in THRESHOLD_DEFAULTS.items():
        if member not in safe_mode:
            thresholds[member] = default
            continue
        value = safe_mode[member]
        if is_threshold(value=value):
            thresholds[member] = value
        else:
            problems.append(
                f"{path}: {MEMBER_SAFE_MODE}.{member} is {type(value).__name__} {value!r}, not a positive integer"
            )
    if problems:
        raise ConfigError(message="; ".join(problems), details=problems)
    return thresholds


def is_threshold(*, value: object) -> bool:
    """`value` is a positive integer and not a ``bool`` (``bool`` is a subclass of ``int``)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= MINIMUM_THRESHOLD
