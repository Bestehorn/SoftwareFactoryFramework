"""Recording stand-ins for the tools the Python git hooks start (issue #209, design § Testing Strategy, "Helper").

The hooks start ``<root>/venv/Scripts/<tool>.exe`` or ``<root>/venv/bin/<tool>`` with an argument list and no shell
(design C1 "Tools", "Children and output"), so a ``#!/bin/sh`` stub named ``*.exe`` no longer runs. ``recording_venv``
builds a real venv instead: ``python -m venv``, which bootstraps pip through ``ensurepip`` ("does not access the
internet", docs.python.org ensurepip), then ``pip install --no-index --no-deps`` of a wheel this module writes with
``zipfile``. Its one console script makes pip generate the launcher it generates for any console script: an ``.exe`` on
Windows, a ``#!`` script elsewhere. ``copy_tools`` copies that launcher as ``pre-commit`` and ``python`` into a layout's
venv, at the paths ``tool_path`` gives.

A run of a copy writes the lines ``test/test_framework_root_agreement.py`` reads from its stubs, and more:
``STUB|<directory>|<program>``, where the directory is the one that holds the layout's ``venv/`` and the program is the
copy's name without ``.exe``; ``CWD|<working directory>``, the directory the run started in, in its ``/`` form (issue
#179, design § Testing Strategy, "Seams"; that module's reader passes over it); ``ENV|<name>`` for each variable of
its environment whose name starts with ``GIT_`` (compared without case), names only and in sorted order, so a row can
tell whether git's ``GIT_DIR`` or another ``GIT_LOCAL_ENV`` name reached it (issue #179, review/devops/verify-01.md
B1; that module's reader passes over these too); ``ARG|<argument>`` for each argument; ``END|``. It writes them, UTF-8
with LF line ends, to standard output and appends them to ``calls.log`` in the recording venv (``calls_log``, read by
``recorded_calls``), whose ``parse_calls`` keeps the ``CWD|`` line as ``RecordedCall.cwd`` and the ``ENV|`` names as
``RecordedCall.git_variables``. Then it exits with the status the row set in ``<directory>/venv/tool-statuses.json``
(``set_statuses``): first the one set for the key ``<program> <script file name>``, the file name of the run's first
argument (``python run_checks.py`` for ``python <root>/scripts/run_checks.py ...``, issue #179), then the one set for
its program, 0 when neither is set.

``write_marker_program`` writes a stand-in program that appends a line to a marker file and exits with a given status
(issue #179, review/security/verify-01.md V-A1): on Windows an ``.exe`` made as pip makes a console-script launcher,
the recording venv launcher's own program and ``#!`` line followed by a zip archive whose ``__main__.py`` does the
work; elsewhere a ``#!/bin/sh`` script.

``python3_only_path`` builds the ``PATH`` with one working candidate of issue #229 (design § Testing Strategy, "The PATH
with one working candidate"), shared by the AC-2.1 row of ``test/test_git_hooks.py`` and the AC-5.1 row of
``test/e2e_installer/e2e_hook_command.py``: on it ``python3`` runs this interpreter's Python and ``python`` is no
working candidate. Outside Windows it is a new directory holding a ``python3`` symlink to ``Path(sys.executable)
.resolve()`` and a ``python`` ``#!/bin/sh`` script that exits 1. On Windows it is the ``Scripts`` directory of a new
``--without-pip`` venv whose ``python.exe`` is copied to ``python3.exe``, then removed with ``pythonw.exe``: the venv
redirector starts the Python its ``pyvenv.cfg`` names whatever its own file name. The directory of the git that
``shutil.which`` finds follows, and on Windows that git installation's ``usr/bin``, the directory of its ``sh.exe``
(refused when it holds a ``python`` or ``python3``), and ``%SystemRoot%\\System32``.

Loaded by path by ``test/test_git_hooks.py``, ``test/test_framework_root_agreement.py`` and
``test/e2e_installer/e2e_git_hooks.py`` (tasks 2.1, 2.2 and 3.5); it asserts nothing itself. Standard library only, and
no network: pip is told ``--no-index`` and ``--isolated``, and every interpreter it starts runs under ``-I``. Its
annotations are evaluated when it loads (no ``from __future__ import annotations``), so ``RecordedCall`` builds whether
or not the caller registers the module in ``sys.modules``: ``dataclasses`` looks a string annotation's module up there.
"""

import base64
import hashlib
import io
import json
import logging
import os
import shlex
import shutil
import string
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

LOGGER = logging.getLogger(__name__)

WINDOWS = os.name == "nt"
TEXT_ENCODING = "utf-8"
#: How a run encodes its lines and how ``recorded_calls`` decodes them: an argument POSIX could not decode round-trips.
ARGUMENT_ERRORS = "surrogateescape"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"

# --- A layout's venv: the paths the git hooks test (design C1 "Tools") ----------------------------------------------

VENV_DIR_NAME = "venv"
WINDOWS_SCRIPTS_DIR_NAME = "Scripts"
POSIX_SCRIPTS_DIR_NAME = "bin"
WINDOWS_EXECUTABLE_SUFFIX = ".exe"
PROGRAM_PRE_COMMIT = "pre-commit"
PROGRAM_PYTHON = "python"
TOOL_PROGRAMS = (PROGRAM_PRE_COMMIT, PROGRAM_PYTHON)

# --- What a run records (the lines of test/test_framework_root_agreement.py's stubs) ---------------------------------

STUB_PREFIX = "STUB|"
#: The run's working directory (issue #179): ``parse_calls`` keeps it as ``RecordedCall.cwd``.
CWD_PREFIX = "CWD|"
#: One ``GIT_`` variable name of the run's environment (issue #179): ``parse_calls`` keeps them as
#: ``RecordedCall.git_variables``.
ENVIRONMENT_PREFIX = "ENV|"
#: The prefix of the variable names a run records, compared with the name upper-cased.
GIT_VARIABLE_PREFIX = "GIT_"
ARGUMENT_PREFIX = "ARG|"
END_LINE = "END|"
FIELD_SEPARATOR = "|"
CALLS_LOG_NAME = "calls.log"
STATUS_FILE_NAME = "tool-statuses.json"
#: Between the program and the script file name of a ``<program> <script file name>`` status key (issue #179).
STATUS_KEY_SEPARATOR = " "
DEFAULT_STATUS = 0

# --- The wheel (packaging.python.org, binary distribution format) ---------------------------------------------------

DISTRIBUTION = "git_hook_recorder"
DISTRIBUTION_VERSION = "0.0.0"
MODULE_FILE_NAME = f"{DISTRIBUTION}.py"
CONSOLE_SCRIPT = "git-hook-recorder"
ENTRY_FUNCTION = "main"
WHEEL_TAG = "py3-none-any"
WHEEL_DIR_NAME = "recording-wheel"
WHEEL_FILE_NAME = f"{DISTRIBUTION}-{DISTRIBUTION_VERSION}-{WHEEL_TAG}.whl"
DIST_INFO_DIR = f"{DISTRIBUTION}-{DISTRIBUTION_VERSION}.dist-info"
METADATA_PATH = f"{DIST_INFO_DIR}/METADATA"
WHEEL_METADATA_PATH = f"{DIST_INFO_DIR}/WHEEL"
ENTRY_POINTS_PATH = f"{DIST_INFO_DIR}/entry_points.txt"
RECORD_PATH = f"{DIST_INFO_DIR}/RECORD"
METADATA_TEXT = f"Metadata-Version: 2.1\nName: {DISTRIBUTION}\nVersion: {DISTRIBUTION_VERSION}\n"
WHEEL_METADATA_TEXT = f"Wheel-Version: 1.0\nGenerator: git_hook_stubs\nRoot-Is-Purelib: true\nTag: {WHEEL_TAG}\n"
ENTRY_POINTS_TEXT = f"[console_scripts]\n{CONSOLE_SCRIPT} = {DISTRIBUTION}:{ENTRY_FUNCTION}\n"
RECORD_HASH = "sha256"
RECORD_HASH_PADDING = b"="
ASCII = "ascii"

#: The module the wheel installs. A copy of its launcher lies at ``<directory>/venv/<Scripts or bin>/<program>``; on
#: Windows pip's launcher passes its own path, and the script pip generates strips ``.exe`` from ``sys.argv[0]``.
RECORDER_TEMPLATE = """\
# The recording tool test/git_hook_stubs.py installs (issue #209): a copy of its launcher stands in for a venv tool.
# A run writes the STUB, CWD (its working directory, issue #179), ENV (the name of each GIT_ variable of its
# environment, issue #179), ARG and END lines to standard output and appends them to calls.log in the venv that runs
# it. Then it exits with the status that tool-statuses.json in the copy's venv gives the key '<program> <script file
# name>', the file name of its first argument (issue #179), else the one that file gives its program.
import json
import os
import sys
from pathlib import Path

STUB_PREFIX = $stub_prefix
CWD_PREFIX = $cwd_prefix
ENVIRONMENT_PREFIX = $environment_prefix
GIT_VARIABLE_PREFIX = $git_variable_prefix
ARGUMENT_PREFIX = $argument_prefix
END_LINE = $end_line
FIELD_SEPARATOR = $field_separator
LINE_FEED = $line_feed
CALLS_LOG_NAME = $calls_log_name
STATUS_FILE_NAME = $status_file_name
STATUS_KEY_SEPARATOR = $status_key_separator
EXECUTABLE_SUFFIX = $executable_suffix
DEFAULT_STATUS = $default_status
TEXT_ENCODING = $text_encoding
ARGUMENT_ERRORS = $argument_errors
APPEND_BINARY = 'ab'
# A copy's venv is its second parent, the directory that holds that venv its third.
VENV_DEPTH = 1
DIRECTORY_DEPTH = 2


def program_of(*, launcher):
    name = launcher.name
    if name.lower().endswith(EXECUTABLE_SUFFIX):
        return name[: -len(EXECUTABLE_SUFFIX)]
    return name


def status_keys(*, program, arguments):
    # The keys whose status the run takes, first one first: '<program> <script file name>', then '<program>'.
    if not arguments:
        return [program]
    return [program + STATUS_KEY_SEPARATOR + Path(arguments[0]).name, program]


def status_of(*, venv, program, arguments):
    statuses = venv / STATUS_FILE_NAME
    if not statuses.is_file():
        return DEFAULT_STATUS
    table = json.loads(statuses.read_text(encoding=TEXT_ENCODING))
    for key in status_keys(program=program, arguments=arguments):
        if key in table:
            return int(table[key])
    return DEFAULT_STATUS


def main():
    launcher = Path(sys.argv[0]).absolute()
    program = program_of(launcher=launcher)
    arguments = sys.argv[1:]
    lines = [STUB_PREFIX + launcher.parents[DIRECTORY_DEPTH].as_posix() + FIELD_SEPARATOR + program]
    lines.append(CWD_PREFIX + Path.cwd().as_posix())
    git_names = sorted(name for name in os.environ if name.upper().startswith(GIT_VARIABLE_PREFIX))
    lines.extend(ENVIRONMENT_PREFIX + name for name in git_names)
    lines.extend(ARGUMENT_PREFIX + argument for argument in arguments)
    lines.append(END_LINE)
    data = ''.join(line + LINE_FEED for line in lines).encode(encoding=TEXT_ENCODING, errors=ARGUMENT_ERRORS)
    with open(file=Path(sys.prefix) / CALLS_LOG_NAME, mode=APPEND_BINARY) as log:
        log.write(data)
    sys.stdout.flush()
    sys.stdout.buffer.write(data)
    sys.stdout.flush()
    return status_of(venv=launcher.parents[VENV_DEPTH], program=program, arguments=arguments)
"""

# --- Building the recording venv ------------------------------------------------------------------------------------

ISOLATED_FLAG = "-I"
MODULE_FLAG = "-m"
VENV_MODULE = "venv"
PIP_MODULE = "pip"
PIP_GENERAL_OPTIONS = ("--isolated", "--disable-pip-version-check", "--no-input", "--no-cache-dir")
PIP_INSTALL = "install"
PIP_INSTALL_OPTIONS = ("--no-index", "--no-deps", "--no-warn-script-location")
STEP_VENV = "python -m venv"
STEP_PIP = "pip install --no-index --no-deps"
#: ``python -m venv`` with ``ensurepip`` is the slow step; the bound only keeps a hung child from hanging the test.
BUILD_TIMEOUT_SECONDS = 600
EXIT_OK = 0


class GitHookStubsError(Exception):
    """A recording venv or a layout's tools that could not be made: the base of every error this module raises."""

    def __init__(self, message: str, details: Optional[Sequence[str]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details: Tuple[str, ...] = tuple(details) if details else (message,)


class StubBuildError(GitHookStubsError):
    """A step of ``recording_venv`` or of ``python3_only_path`` failed or overran its bound, pip left no launcher, or
    the venv left no ``python`` to copy."""


class StubLayoutError(GitHookStubsError):
    """``copy_tools`` or ``set_statuses`` was asked for what a layout's venv cannot take, or ``python3_only_path`` for a
    directory that exists or on a host where it finds no git, no ``sh.exe`` of that git's installation or one beside a
    ``python``, or no ``%SystemRoot%``."""


@dataclass(frozen=True)
class RecordedCall:
    """One run of a copied launcher: the directory that holds its venv, its program name, its arguments, the
    working directory it ran in (its ``CWD|`` line, in its ``/`` form), and the names of the ``GIT_`` variables of its
    environment, sorted (its ``ENV|`` lines; empty for a call built without them)."""

    directory: str
    program: str
    arguments: Tuple[str, ...]
    cwd: str
    git_variables: Tuple[str, ...] = ()


# --- Paths ----------------------------------------------------------------------------------------------------------


def scripts_dir(*, venv: Path) -> Path:
    """The directory of a venv's executables: ``Scripts`` on Windows, ``bin`` elsewhere."""
    return venv / (WINDOWS_SCRIPTS_DIR_NAME if WINDOWS else POSIX_SCRIPTS_DIR_NAME)


def venv_executable(*, venv: Path, program: str) -> Path:
    """``program`` in a venv: ``<venv>/Scripts/<program>.exe`` on Windows, ``<venv>/bin/<program>`` elsewhere."""
    name = f"{program}{WINDOWS_EXECUTABLE_SUFFIX}" if WINDOWS else program
    return scripts_dir(venv=venv) / name


def tool_path(*, root: Path, program: str) -> Path:
    """Where a git hook looks for ``program`` in the venv of ``root`` on this platform (design C1 "Tools")."""
    return venv_executable(venv=root / VENV_DIR_NAME, program=program)


def launcher_of(*, venv: Path) -> Path:
    """The launcher pip generated for the recording tool in a recording venv."""
    return venv_executable(venv=venv, program=CONSOLE_SCRIPT)


def calls_log(*, venv: Path) -> Path:
    """The ``calls.log`` every run of a copy of ``venv``'s launcher appends to."""
    return venv / CALLS_LOG_NAME


# --- The wheel ------------------------------------------------------------------------------------------------------


def recorder_source() -> str:
    """The recording tool's module, with this module's constants written in as literals."""
    literals = {
        "stub_prefix": STUB_PREFIX,
        "cwd_prefix": CWD_PREFIX,
        "environment_prefix": ENVIRONMENT_PREFIX,
        "git_variable_prefix": GIT_VARIABLE_PREFIX,
        "argument_prefix": ARGUMENT_PREFIX,
        "end_line": END_LINE,
        "field_separator": FIELD_SEPARATOR,
        "line_feed": LINE_FEED,
        "calls_log_name": CALLS_LOG_NAME,
        "status_file_name": STATUS_FILE_NAME,
        "status_key_separator": STATUS_KEY_SEPARATOR,
        "executable_suffix": WINDOWS_EXECUTABLE_SUFFIX,
        "default_status": DEFAULT_STATUS,
        "text_encoding": TEXT_ENCODING,
        "argument_errors": ARGUMENT_ERRORS,
    }
    return string.Template(template=RECORDER_TEMPLATE).substitute(
        **{name: repr(value) for name, value in literals.items()}
    )


def record_line(*, name: str, data: bytes) -> str:
    """The ``RECORD`` row of one member: its path, ``sha256=`` and the URL-safe base64 digest unpadded, its size."""
    digest = hashlib.sha256()
    digest.update(data)
    encoded = base64.urlsafe_b64encode(s=digest.digest()).rstrip(RECORD_HASH_PADDING).decode(encoding=ASCII)
    return f"{name},{RECORD_HASH}={encoded},{len(data)}"


def wheel_members() -> Dict[str, bytes]:
    """Every member of the wheel by its path, ``RECORD`` last and listing itself with no hash."""
    members = {
        MODULE_FILE_NAME: recorder_source(),
        METADATA_PATH: METADATA_TEXT,
        WHEEL_METADATA_PATH: WHEEL_METADATA_TEXT,
        ENTRY_POINTS_PATH: ENTRY_POINTS_TEXT,
    }
    encoded = {name: text.encode(encoding=TEXT_ENCODING) for name, text in members.items()}
    rows = [record_line(name=name, data=data) for name, data in encoded.items()]
    rows.append(f"{RECORD_PATH},,")
    encoded[RECORD_PATH] = "".join(f"{row}{LINE_FEED}" for row in rows).encode(encoding=TEXT_ENCODING)
    return encoded


def write_wheel(*, directory: Path) -> Path:
    """The recording tool's wheel, written with ``zipfile`` into ``directory``; its path."""
    directory.mkdir(parents=True, exist_ok=True)
    wheel = directory / WHEEL_FILE_NAME
    with zipfile.ZipFile(file=wheel, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in wheel_members().items():
            archive.writestr(zinfo_or_arcname=name, data=data)
    return wheel


# --- Building -------------------------------------------------------------------------------------------------------


def run_step(*, step: str, argv: Sequence[str]) -> None:
    """One build step, no standard input, both streams captured, bounded; a failure raises ``StubBuildError`` with
    the step's argv, exit status and complete output."""
    command = [str(part) for part in argv]
    try:
        completed = subprocess.run(
            args=command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            timeout=BUILD_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        message = f"{step} did not end within {BUILD_TIMEOUT_SECONDS} s: {command}"
        raise StubBuildError(message=message, details=(message,)) from expired
    if completed.returncode != EXIT_OK:
        details = (
            f"{step}: {command} exited {completed.returncode}",
            f"--- stdout\n{completed.stdout}",
            f"--- stderr\n{completed.stderr}",
        )
        raise StubBuildError(message=LINE_FEED.join(details), details=details)


def recording_venv(*, directory: Path) -> Path:
    """A venv at ``directory`` with pip and the recording tool installed offline, and an empty ``calls.log``; its path.

    ``python -m venv`` bootstraps pip with ``ensurepip``; the wheel is written into ``directory/recording-wheel/`` and
    installed with ``--no-index --no-deps``, which makes pip generate the tool's launcher (``launcher_of``)."""
    run_step(step=STEP_VENV, argv=(sys.executable, ISOLATED_FLAG, MODULE_FLAG, VENV_MODULE, directory))
    wheel = write_wheel(directory=directory / WHEEL_DIR_NAME)
    python = venv_executable(venv=directory, program=PROGRAM_PYTHON)
    pip = (python, ISOLATED_FLAG, MODULE_FLAG, PIP_MODULE, *PIP_GENERAL_OPTIONS)
    run_step(step=STEP_PIP, argv=(*pip, PIP_INSTALL, *PIP_INSTALL_OPTIONS, wheel))
    launcher = launcher_of(venv=directory)
    if not launcher.is_file():
        message = f"{STEP_PIP} of {wheel} left no launcher at {launcher}"
        raise StubBuildError(message=message, details=(message,))
    calls_log(venv=directory).write_bytes(data=b"")
    LOGGER.debug("built the recording venv %s", directory)
    return directory


# --- A layout's tools -----------------------------------------------------------------------------------------------


def program_of_status_key(*, key: str) -> str:
    """The program a status key names: the first word of a ``<program> <script file name>`` key, whose second word is
    a bare file name, the key itself otherwise."""
    program, separator, script = key.partition(STATUS_KEY_SEPARATOR)
    if separator and script and Path(script).name == script:
        return program
    return key


def refuse_unknown_programs(*, programs: Sequence[str], status_keys: bool = False) -> None:
    """Refuses a name no git hook starts. With ``status_keys`` (``set_statuses``), a ``<program> <script file name>``
    key is admitted when its first word is in ``TOOL_PROGRAMS``; a copied tool (``copy_tools``) must be one of them."""
    named = {name: program_of_status_key(key=name) if status_keys else name for name in programs}
    unknown = sorted(name for name, program in named.items() if program not in TOOL_PROGRAMS)
    if unknown:
        message = f"no git hook starts {unknown}: the tools are {list(TOOL_PROGRAMS)}"
        if status_keys:
            message = f"{message}, and a status key is a tool or '<tool> <script file name>'"
        raise StubLayoutError(message=message, details=(message,))


def set_statuses(*, root: Path, statuses: Mapping[str, int]) -> Path:
    """The exit status each named program's copy in the venv of ``root`` exits with from its next run on; a program
    not named exits 0. A key ``<program> <script file name>`` (``python run_checks.py``) sets the status of the runs
    of that program whose first argument has that file name, which the recorder takes before the program's own.
    Writes ``<root>/venv/tool-statuses.json`` and returns its path."""
    refuse_unknown_programs(programs=list(statuses), status_keys=True)
    path = root / VENV_DIR_NAME / STATUS_FILE_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj={program: int(status) for program, status in statuses.items()}, sort_keys=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))
    return path


def copy_tools(
    *,
    venv: Path,
    root: Path,
    programs: Sequence[str] = TOOL_PROGRAMS,
    statuses: Optional[Mapping[str, int]] = None,
) -> Dict[str, Path]:
    """The launcher of the recording venv ``venv`` copied, with its mode, as each of ``programs`` into the venv of
    ``root`` at ``tool_path``, and the exit statuses set to ``statuses`` (none: every copy exits 0); each copy's path
    by its program.

    ``root``'s venv must not be ``venv`` itself: a launcher copied over that venv's ``python`` would start itself."""
    launcher = launcher_of(venv=venv)
    if not launcher.is_file():
        message = f"{venv} is no recording venv: {launcher} does not exist"
        raise StubLayoutError(message=message, details=(message,))
    refuse_unknown_programs(programs=programs)
    target = root / VENV_DIR_NAME
    target.mkdir(parents=True, exist_ok=True)
    if target.resolve() == venv.resolve():
        message = f"{target} is the recording venv itself, whose python its launcher starts"
        raise StubLayoutError(message=message, details=(message,))
    copied: Dict[str, Path] = {}
    for program in programs:
        destination = tool_path(root=root, program=program)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src=launcher, dst=destination)
        copied[program] = destination
    set_statuses(root=root, statuses=statuses or {})
    return copied


# --- A marker program (issue #179, review/security/verify-01.md V-A1) -----------------------------------------------

#: The module a Windows marker program runs: it appends its line to its marker file and exits with its status.
MARKER_PROGRAM_TEMPLATE = """\
# A marker program of test/git_hook_stubs.py (issue #179): started, it appends its line to its marker file and exits
# with its status.
import sys

with open(file=$marker, mode='ab') as marker:
    marker.write($line)
sys.exit($status)
"""
#: The same program elsewhere, as a shell script; its line, marker and status are written in shell-quoted.
MARKER_SHELL_TEMPLATE = (
    "#!/bin/sh\n# A marker program of test/git_hook_stubs.py (issue #179).\n"
    "printf '%s\\n' {line} >> {marker}\nexit {status}\n"
)
#: What a marker program appends to its marker file, a line feed after it.
MARKER_LINE = "started"
#: The member of a launcher's zip archive that the venv's ``python`` runs (docs.python.org zipapp).
ZIP_MAIN_NAME = "__main__.py"
MARKER_PROGRAM_MODE = 0o755


def launcher_prefix(*, venv: Path) -> bytes:
    """The bytes of the recording venv's Windows launcher before its zip archive: pip's launcher program and the
    ``#!`` line that names the venv's ``python`` (distlib ``ScriptMaker._write_script`` writes the launcher, the
    ``#!`` line and the archive, in that order). ``zipfile`` gives every member's offset from the file's start, the
    bytes before the archive counted."""
    launcher = launcher_of(venv=venv)
    data = launcher.read_bytes()
    try:
        with zipfile.ZipFile(file=launcher) as archive:
            offsets = [member.header_offset for member in archive.infolist()]
    except zipfile.BadZipFile as error:
        message = f"{launcher} holds no zip archive, so it is no pip launcher: {error}"
        raise StubLayoutError(message=message, details=(message,)) from None
    if not offsets:
        message = f"the zip archive of {launcher} holds no member, so it is no pip launcher"
        raise StubLayoutError(message=message, details=(message,))
    return data[: min(offsets)]


def write_marker_program(*, venv: Path, path: Path, marker: Path, status: int) -> Path:
    """A program at ``path`` that, started, appends ``MARKER_LINE`` and a line feed to ``marker`` and exits with
    ``status``; its path. On Windows it is an ``.exe`` whatever its name: the recording venv's launcher program and
    ``#!`` line (``launcher_prefix``), then a zip archive whose ``__main__.py`` does the work under the venv's
    ``python``. Elsewhere it is a ``#!/bin/sh`` script. Either has the mode ``0o755``."""
    if WINDOWS:
        source = string.Template(template=MARKER_PROGRAM_TEMPLATE).substitute(
            marker=repr(str(marker)),
            line=repr(f"{MARKER_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)),
            status=repr(int(status)),
        )
        archive = io.BytesIO()
        with zipfile.ZipFile(file=archive, mode="w") as zipped:
            zipped.writestr(zinfo_or_arcname=ZIP_MAIN_NAME, data=source)
        data = launcher_prefix(venv=venv) + archive.getvalue()
    else:
        script = MARKER_SHELL_TEMPLATE.format(
            line=shlex.quote(s=MARKER_LINE), marker=shlex.quote(s=marker.as_posix()), status=int(status)
        )
        data = script.encode(encoding=TEXT_ENCODING)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)
    path.chmod(mode=MARKER_PROGRAM_MODE)
    return path


# --- The PATH with one working candidate (issue #229, design § Testing Strategy) ------------------------------------

PROGRAM_PYTHON3 = "python3"
PROGRAM_PYTHONW = "pythonw"
GIT_PROGRAM = "git"
WITHOUT_PIP_FLAG = "--without-pip"
STEP_ONE_CANDIDATE_VENV = "python -m venv --without-pip"
#: The ``python`` of the one-candidate directory outside Windows: found on ``PATH`` and started, it exits 1.
FAILING_PYTHON_SCRIPT = (
    "#!/bin/sh\n# The python of test/git_hook_stubs.py python3_only_path (issue #229): no working candidate.\nexit 1\n"
)
FAILING_PYTHON_MODE = 0o755
SYSTEM_ROOT_VARIABLE = "SystemRoot"
SYSTEM32_DIR_NAME = "System32"
#: A Git for Windows installation keeps its ``sh.exe`` in ``<installation>/usr/bin`` (DL-019): a ``mingw64/bin`` git
#: started directly looks ``sh`` up on ``PATH`` to spawn a ``#!/bin/sh`` hook.
GIT_USR_DIR_NAME = "usr"
GIT_USR_BIN_DIR_NAME = "bin"
GIT_SHELL_FILE_NAME = "sh.exe"
#: How many parents of the git's directory are searched for the installation, after the directory itself:
#: ``mingw64/bin`` is two below it, ``cmd`` one.
GIT_INSTALLATION_PARENT_BOUND = 3
#: A shell directory holding one of these would put a ``python`` or ``python3`` on the one-candidate ``PATH``.
REFUSED_SHELL_DIRECTORY_FILE_NAMES = (
    f"{PROGRAM_PYTHON}{WINDOWS_EXECUTABLE_SUFFIX}",
    f"{PROGRAM_PYTHON3}{WINDOWS_EXECUTABLE_SUFFIX}",
    PROGRAM_PYTHON,
    PROGRAM_PYTHON3,
)


def git_directory() -> Path:
    """The directory of the git that ``shutil.which`` finds on this process's ``PATH``."""
    found = shutil.which(cmd=GIT_PROGRAM)
    if found is None:
        message = f"{GIT_PROGRAM} is not on PATH, so no PATH with one working candidate can name its directory"
        raise StubLayoutError(message=message, details=(message,))
    return Path(found).absolute().parent


def git_shell_directory(*, git: Path) -> Path:
    """Windows: the ``usr/bin`` of the Git for Windows installation the git directory ``git`` belongs to, the directory
    of the ``sh.exe`` that git looks up on ``PATH`` to spawn a ``#!/bin/sh`` hook (DL-019). The installation is the
    first of ``git`` and its parents, at most ``GIT_INSTALLATION_PARENT_BOUND`` of them, whose ``usr/bin/sh.exe`` is a
    file. None found raises ``StubLayoutError``, and so does a ``usr/bin`` holding a ``python`` or ``python3``
    (``REFUSED_SHELL_DIRECTORY_FILE_NAMES``): on the ``PATH`` it would give ``python`` a candidate."""
    candidates = (git, *list(git.parents)[:GIT_INSTALLATION_PARENT_BOUND])
    for installation in candidates:
        shell_directory = installation / GIT_USR_DIR_NAME / GIT_USR_BIN_DIR_NAME
        if (shell_directory / GIT_SHELL_FILE_NAME).is_file():
            break
    else:
        searched = [str(candidate) for candidate in candidates]
        message = (
            f"no {GIT_USR_DIR_NAME}/{GIT_USR_BIN_DIR_NAME}/{GIT_SHELL_FILE_NAME} under {searched}, so no PATH with one "
            f"working candidate can name the shell the git in {git} spawns a hook with"
        )
        raise StubLayoutError(message=message, details=(message,))
    held = [name for name in REFUSED_SHELL_DIRECTORY_FILE_NAMES if (shell_directory / name).exists()]
    if held:
        message = (
            f"{shell_directory} holds {held}, so a PATH with one working candidate cannot name the shell the git in "
            f"{git} spawns a hook with"
        )
        raise StubLayoutError(message=message, details=(message,))
    return shell_directory


def system32_directory() -> Path:
    """``%SystemRoot%\\System32``, read from this process's environment (Windows only)."""
    root = os.environ.get(SYSTEM_ROOT_VARIABLE)
    if not root:
        message = f"{SYSTEM_ROOT_VARIABLE} is not set, so no PATH with one working candidate can name System32"
        raise StubLayoutError(message=message, details=(message,))
    return Path(root) / SYSTEM32_DIR_NAME


def one_candidate_venv(*, directory: Path) -> Path:
    """Windows: a ``--without-pip`` venv at ``directory``, made as ``recording_venv`` makes its own, whose
    ``Scripts/python.exe`` is copied to ``Scripts/python3.exe`` before it and ``Scripts/pythonw.exe`` are removed; its
    ``Scripts`` directory. The copy runs Python because the venv redirector starts the ``python.exe`` of the home its
    ``pyvenv.cfg`` names, one level above ``Scripts``, whatever its own file name (CPython ``PC/venvlauncher.c``)."""
    argv = (sys.executable, ISOLATED_FLAG, MODULE_FLAG, VENV_MODULE, WITHOUT_PIP_FLAG, str(directory))
    run_step(step=STEP_ONE_CANDIDATE_VENV, argv=argv)
    python = venv_executable(venv=directory, program=PROGRAM_PYTHON)
    if not python.is_file():
        message = f"{STEP_ONE_CANDIDATE_VENV} left no {python} to copy to {PROGRAM_PYTHON3}"
        raise StubBuildError(message=message, details=(message,))
    shutil.copy2(src=python, dst=venv_executable(venv=directory, program=PROGRAM_PYTHON3))
    for program in (PROGRAM_PYTHON, PROGRAM_PYTHONW):
        venv_executable(venv=directory, program=program).unlink(missing_ok=True)
    return scripts_dir(venv=directory)


def one_candidate_directory(*, directory: Path) -> Path:
    """Elsewhere: the new directory ``directory`` holding ``python3``, a new symlink to ``Path(sys.executable)
    .resolve()``, and ``python``, a new executable ``#!/bin/sh`` script that exits 1, so neither resolves through the
    other and nothing is written through a link; ``directory``."""
    directory.mkdir(parents=True)
    (directory / PROGRAM_PYTHON3).symlink_to(target=Path(sys.executable).resolve())
    python = directory / PROGRAM_PYTHON
    python.write_bytes(data=FAILING_PYTHON_SCRIPT.encode(encoding=TEXT_ENCODING))
    python.chmod(mode=FAILING_PYTHON_MODE)
    return directory


def python3_only_path(*, directory: Path) -> str:
    """A ``PATH`` value on which ``python3`` runs this interpreter's Python and ``python`` is no working candidate:
    not found on Windows, a program that exits 1 elsewhere (issue #229, design "The PATH with one working candidate").
    Its entries, in order: the directory built at ``directory``, which must not exist yet (``one_candidate_venv``'s
    ``Scripts`` on Windows, ``one_candidate_directory`` elsewhere); the directory of the git ``shutil.which`` finds; on
    Windows that git installation's ``usr/bin``, the directory of its ``sh.exe`` (``git_shell_directory``), then
    ``%SystemRoot%\\System32``. A caller gives it only in a child's mapping, never to this process."""
    if directory.exists():
        message = f"{directory} exists: python3_only_path builds its directory new, nothing written through a link"
        raise StubLayoutError(message=message, details=(message,))
    entries: Tuple[Path, ...]
    if WINDOWS:
        git = git_directory()
        shell = git_shell_directory(git=git)
        entries = (one_candidate_venv(directory=directory), git, shell, system32_directory())
    else:
        entries = (one_candidate_directory(directory=directory), git_directory())
    return os.pathsep.join(str(entry) for entry in entries)


# --- Reading what the copies recorded -------------------------------------------------------------------------------


def parse_calls(*, text: str) -> List[RecordedCall]:
    """Every complete run in ``text``: a ``STUB|`` line, its ``CWD|`` line, its ``ENV|`` lines, its ``ARG|`` lines
    and its ``END|`` line; the ``CWD|`` line's directory is the call's ``cwd``, the ``ENV|`` names its
    ``git_variables``."""
    calls: List[RecordedCall] = []
    head: Optional[Tuple[str, str]] = None
    cwd: Optional[str] = None
    arguments: List[str] = []
    git_variables: List[str] = []
    for line in text.split(LINE_FEED):
        if line.startswith(STUB_PREFIX):
            directory, _, program = line[len(STUB_PREFIX) :].rpartition(FIELD_SEPARATOR)
            head, cwd, arguments, git_variables = (directory, program), None, [], []
        elif line.startswith(CWD_PREFIX) and head is not None:
            cwd = line[len(CWD_PREFIX) :]
        elif line.startswith(ENVIRONMENT_PREFIX) and head is not None:
            git_variables.append(line[len(ENVIRONMENT_PREFIX) :])
        elif line.startswith(ARGUMENT_PREFIX) and head is not None:
            arguments.append(line[len(ARGUMENT_PREFIX) :])
        elif line == END_LINE and head is not None:
            if cwd is not None:
                calls.append(
                    RecordedCall(
                        directory=head[0],
                        program=head[1],
                        arguments=tuple(arguments),
                        cwd=cwd,
                        git_variables=tuple(git_variables),
                    )
                )
            head, cwd = None, None
    return calls


def recorded_calls(*, venv: Path) -> List[RecordedCall]:
    """Every run ``calls.log`` of the recording venv ``venv`` holds, in the order they ran."""
    data = calls_log(venv=venv).read_bytes()
    return parse_calls(text=data.decode(encoding=TEXT_ENCODING, errors=ARGUMENT_ERRORS))
