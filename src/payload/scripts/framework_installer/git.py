"""The installer engine's git runner (issue #168, design D9 and § Git calls): every git process the engine starts.

``IsolatedGit`` runs one isolated git call: § Git calls' prefix (``-c credential.helper= -c
credential.interactive=false -c core.askPass=``) right after the program, an argv list and no shell, the root as its
directory and ``framework_update_check.listing_env()`` as its environment. Its standard input is ``DEVNULL``, or a file
holding the batch names for ``cat-file --batch``; its standard output and standard error each go to a
``tempfile.TemporaryFile`` read from its start, never to a pipe, as ``framework_update_issue.GitRunner`` runs git. Each
call is bounded by ``framework_settings.GIT_TIMEOUT_SECONDS``. A git that cannot start, does not finish, or exits with
a status its step does not expect raises ``GitCallError``, naming the step, git's exit status and git's standard error
folded to one line.

``ProjectGit`` asks the project for its top level, its git common directory (a relative answer read against the root,
the rule of ``framework_update_check.common_git_dir``), its branch (None on a detached HEAD) and its
``status --porcelain`` with the file-system monitor and the optional locks off. ``CacheGit`` reads the bare cache
through ``--git-dir=<cache>``: ``read_blobs`` feeds the ``refs/tags/<tag>:<path>`` names to ``cat-file --batch`` on its
standard input, never as arguments (AC-3.1), and ``parse_batch`` reads the answers by position (D9).

Standard library only. The sibling scripts ``framework_settings`` and ``framework_update_check`` are imported by name
from the directory the package sits in (design D9).
"""

from __future__ import annotations

import os
import re
import subprocess  # nosec B404  # git with a fixed argv, the object names on stdin, never a shell
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import IO, FrozenSet, List, Optional, Sequence, Tuple, Union

import framework_settings
import framework_update_check

from framework_installer.errors import GitCallError

# --- The calls (design § Git calls) ---------------------------------------------------------------------------------
GIT_PROGRAM = "git"
COMMAND_FLAG = "-c"
#: § Git calls "Prefix": the options every git call of the engine starts with, right after the program.
ISOLATION_PREFIX: Tuple[str, ...] = (
    COMMAND_FLAG,
    "credential.helper=",
    COMMAND_FLAG,
    "credential.interactive=false",
    COMMAND_FLAG,
    "core.askPass=",
)
GIT_DIR_OPTION = "--git-dir={path}"
#: The project `status` call's additions to the prefix: no file-system monitor program, no optional locks.
STATUS_OPTIONS: Tuple[str, ...] = (COMMAND_FLAG, "core.fsmonitor=false", "--no-optional-locks")
REV_PARSE_TOP_LEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
SYMBOLIC_REF_HEAD: Tuple[str, ...] = ("symbolic-ref", "--quiet", "--short", "HEAD")
STATUS_PORCELAIN: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=normal")
CAT_FILE_BATCH: Tuple[str, ...] = ("cat-file", "--batch")
GIT_TIMEOUT_SECONDS = framework_settings.GIT_TIMEOUT_SECONDS
GIT_SUCCESS = 0
#: `symbolic-ref --quiet`'s exit status for a HEAD that is not a symbolic ref, a detached HEAD (git-scm.com
#: git-symbolic-ref, `--quiet`).
SYMBOLIC_REF_DETACHED = 1


def step_name(*, arguments: Sequence[str]) -> str:
    """The step a call is named by in a `GitCallError`: `git` and the subcommand with its arguments."""
    return " ".join((GIT_PROGRAM, *arguments))


STEP_TOP_LEVEL = step_name(arguments=REV_PARSE_TOP_LEVEL)
STEP_COMMON_DIR = step_name(arguments=REV_PARSE_COMMON_DIR)
STEP_BRANCH = step_name(arguments=SYMBOLIC_REF_HEAD)
STEP_STATUS = step_name(arguments=STATUS_PORCELAIN)
STEP_CAT_FILE = step_name(arguments=CAT_FILE_BATCH)

# --- The batch (git-scm.com git-cat-file, OUTPUT; design D9) --------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_END = "\n"
LINE_END_BYTES = b"\n"
TAGS_PREFIX = framework_update_check.TAGS_PREFIX
OBJECT_SEPARATOR = ":"
#: What follows a name `cat-file --batch` cannot find: `<name> SP missing LF`.
BATCH_MISSING = b" missing" + LINE_END_BYTES
#: D9's header of an object's answer, `<oid> SP <type> SP <size>`, its object id SHA-1 or SHA-256; group 1 is the size.
BATCH_HEADER_RE = re.compile(pattern=rb"[0-9a-f]{40}(?:[0-9a-f]{24})? (?:blob|tree|commit|tag) ([0-9]+)")
BATCH_SIZE_GROUP = 1
#: The characters that cannot stand in one line of `cat-file --batch`'s input.
BATCH_UNSAFE_CHARACTERS: FrozenSet[str] = frozenset({"\n", "\r", "\x00"})


# --- Text helpers ---------------------------------------------------------------------------------------------------


def _reason(*, error: OSError) -> str:
    """The short text of an OS failure: its strerror when it has one, else its message."""
    return error.strerror or str(error) or type(error).__name__


def _folded(*, data: bytes) -> str:
    """`data` as text, its whitespace folded to single spaces (as `framework_update_check` folds git's errors)."""
    return " ".join(data.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split())


def _answer_line(*, step: str, output: bytes) -> str:
    """The one line `step` printed, without its line end; an empty answer raises naming `step`."""
    text = os.fsdecode(filename=output)
    if text.endswith(LINE_END):
        text = text[: -len(LINE_END)]
    if not text:
        raise GitCallError(message=f"{step} printed nothing")
    return text


# --- One isolated call (design § Git calls, "Prefix" and "Process") -------------------------------------------------


@dataclass(frozen=True)
class GitResult:
    """One git call's exit status, its standard output and its standard error, folded to one line."""

    returncode: int
    output: bytes
    errors: str


def failure_message(*, step: str, result: GitResult) -> str:
    """`step`, git's exit status and git's standard error when it printed one."""
    said = f": {result.errors}" if result.errors else ""
    return f"{step} exited {result.returncode}{said}"


class IsolatedGit:
    """git from `root`, one isolated call per `run`: the prefix, the child mapping of `listing_env()`, no shell, the
    standard input closed or the batch names, both output streams to files."""

    def __init__(self, *, root: Path) -> None:
        self.root = root

    def global_options(self) -> List[str]:
        """The options every call of this runner carries after the prefix and before the subcommand: none here."""
        return []

    def argv(self, *, arguments: Sequence[str], options: Sequence[str] = ()) -> List[str]:
        """The program, the prefix, this runner's options, the call's own `options`, then the subcommand `arguments`."""
        return [GIT_PROGRAM, *ISOLATION_PREFIX, *self.global_options(), *options, *arguments]

    def run(
        self,
        *,
        step: str,
        arguments: Sequence[str],
        options: Sequence[str] = (),
        names: Optional[Sequence[str]] = None,
        timeout: int = GIT_TIMEOUT_SECONDS,
    ) -> GitResult:
        """One call of `arguments`, `names` (when given) one per line on its standard input, bounded by `timeout`
        seconds; a git that cannot start or does not finish raises `GitCallError` naming `step`."""
        argv = self.argv(arguments=arguments, options=options)
        try:
            with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
                returncode = self._started(argv=argv, names=names, output=output, errors=errors, timeout=timeout)
                output.seek(0)  # git's inherited handle moved the shared file position; seek takes it positionally
                errors.seek(0)
                return GitResult(returncode=returncode, output=output.read(), errors=_folded(data=errors.read()))
        except subprocess.TimeoutExpired:
            message = f"{step} did not finish within {timeout} seconds"
        except OSError as error:
            message = f"{step} could not run: {_reason(error=error)}"
        raise GitCallError(message=message)

    def check(
        self,
        *,
        step: str,
        arguments: Sequence[str],
        options: Sequence[str] = (),
        names: Optional[Sequence[str]] = None,
        timeout: int = GIT_TIMEOUT_SECONDS,
    ) -> bytes:
        """`run`'s standard output; any exit status but 0 raises `GitCallError` naming `step` and git's error."""
        result = self.run(step=step, arguments=arguments, options=options, names=names, timeout=timeout)
        if result.returncode != GIT_SUCCESS:
            raise GitCallError(message=failure_message(step=step, result=result))
        return result.output

    def _started(
        self, *, argv: List[str], names: Optional[Sequence[str]], output: IO[bytes], errors: IO[bytes], timeout: int
    ) -> int:
        """The call's exit status: standard input `DEVNULL`, or a file that holds `names` read from its start."""
        if names is None:
            return self._spawned(argv=argv, stdin=subprocess.DEVNULL, output=output, errors=errors, timeout=timeout)
        with tempfile.TemporaryFile() as given:
            given.write(batch_input(names=names))  # a file object's write and seek take their values positionally
            given.seek(0)
            return self._spawned(argv=argv, stdin=given, output=output, errors=errors, timeout=timeout)

    def _spawned(
        self, *, argv: List[str], stdin: Union[int, IO[bytes]], output: IO[bytes], errors: IO[bytes], timeout: int
    ) -> int:
        completed = subprocess.run(  # nosec B603  # git with a fixed argv, the object names on stdin, no shell
            args=argv,
            cwd=str(self.root),
            env=framework_update_check.listing_env(),
            stdin=stdin,
            stdout=output,
            stderr=errors,
            check=False,
            timeout=timeout,
        )
        return completed.returncode


# --- The project (design § Git calls, "Calls") ----------------------------------------------------------------------


class ProjectGit(IsolatedGit):
    """The project's own git, asked from its root."""

    def top_level(self) -> Path:
        """The directory `rev-parse --show-toplevel` names."""
        return Path(self._one_line(step=STEP_TOP_LEVEL, arguments=REV_PARSE_TOP_LEVEL))

    def common_dir(self) -> Path:
        """The directory `rev-parse --git-common-dir` names, resolved: a relative answer is relative to the root, the
        directory git ran in (`framework_update_check.common_git_dir`)."""
        common = Path(self._one_line(step=STEP_COMMON_DIR, arguments=REV_PARSE_COMMON_DIR))
        return (common if common.is_absolute() else self.root / common).resolve()

    def branch(self) -> Optional[str]:
        """The branch `symbolic-ref --quiet --short HEAD` names, None on a detached HEAD (design D2)."""
        result = self.run(step=STEP_BRANCH, arguments=SYMBOLIC_REF_HEAD)
        if result.returncode == SYMBOLIC_REF_DETACHED:
            return None
        if result.returncode != GIT_SUCCESS:
            raise GitCallError(message=failure_message(step=STEP_BRANCH, result=result))
        return _answer_line(step=STEP_BRANCH, output=result.output)

    def status(self) -> str:
        """What `status --porcelain --untracked-files=normal` printed, "" for a clean tree; the file-system monitor
        and the optional locks are off (design § Security Considerations, "Project-side calls")."""
        output = self.check(step=STEP_STATUS, arguments=STATUS_PORCELAIN, options=STATUS_OPTIONS)
        return output.decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)

    def _one_line(self, *, step: str, arguments: Sequence[str]) -> str:
        return _answer_line(step=step, output=self.check(step=step, arguments=arguments))


# --- The cache (design D8, D9) --------------------------------------------------------------------------------------


def object_name(*, tag: str, path: str) -> str:
    """The object name of `path` at the tag `tag`: `refs/tags/<tag>:<path>` (AC-3.1)."""
    return f"{TAGS_PREFIX}{tag}{OBJECT_SEPARATOR}{path}"


class CacheGit(IsolatedGit):
    """The bare cache `cache`, read from the project root `root` through `--git-dir=<cache>`."""

    def __init__(self, *, root: Path, cache: Path) -> None:
        super().__init__(root=root)
        self.cache = cache

    def global_options(self) -> List[str]:
        """`--git-dir=<cache>`, explicit on every cache call (design § Security Considerations, "The cache")."""
        return [GIT_DIR_OPTION.format(path=self.cache)]

    def read_blobs(self, *, tag: str, paths: Sequence[str]) -> List[Optional[bytes]]:
        """The contents of `refs/tags/<tag>:<path>` for each of `paths`, by position, None for a path the tag does not
        hold: one `cat-file --batch` that reads the names from its standard input (AC-3.1)."""
        names = [object_name(tag=tag, path=path) for path in paths]
        if not names:
            return []
        output = self.check(step=STEP_CAT_FILE, arguments=CAT_FILE_BATCH, names=names)
        return parse_batch(names=names, output=output)


# --- The batch's input and output (design D9) -----------------------------------------------------------------------


def _name_bytes(*, name: str) -> bytes:
    """`name` as one line of `cat-file --batch`'s input, without its line end; a name that cannot be one raises."""
    if not name or not BATCH_UNSAFE_CHARACTERS.isdisjoint(name):
        raise GitCallError(message=f"{STEP_CAT_FILE}: the object name {name!r} cannot be one line of its input")
    try:
        return name.encode(encoding=TEXT_ENCODING)
    except UnicodeEncodeError:
        raise GitCallError(message=f"{STEP_CAT_FILE}: the object name {name!r} is not {TEXT_ENCODING}") from None


def batch_input(*, names: Sequence[str]) -> bytes:
    """`names` one per line, each line ending in a line feed: the standard input of `cat-file --batch`."""
    return b"".join(_name_bytes(name=name) + LINE_END_BYTES for name in names)


def _next_answer(*, name: str, output: bytes, position: int) -> Tuple[Optional[bytes], int]:
    """The answer to `name` at `position` of `output` (None for `<name> SP missing LF`) and the position after it. An
    object's answer is `<oid> SP <type> SP <size> LF <contents> LF`, its header matched against D9's pattern and its
    `size` bytes sliced; any other answer raises."""
    missing = _name_bytes(name=name) + BATCH_MISSING
    if output[position : position + len(missing)] == missing:
        return None, position + len(missing)
    end = output.find(LINE_END_BYTES, position)
    if end < 0:
        raise GitCallError(message=f"{STEP_CAT_FILE}: its output ended before the answer for {name!r}")
    header = BATCH_HEADER_RE.fullmatch(string=output[position:end])
    if header is None:
        raise GitCallError(message=f"{STEP_CAT_FILE}: its answer for {name!r} is neither an object nor missing")
    start = end + len(LINE_END_BYTES)
    stop = start + int(header.group(BATCH_SIZE_GROUP))
    after = stop + len(LINE_END_BYTES)
    if output[stop:after] != LINE_END_BYTES:
        raise GitCallError(message=f"{STEP_CAT_FILE}: its object for {name!r} does not end in a line feed at its size")
    return output[start:stop], after


def parse_batch(*, names: Sequence[str], output: bytes) -> List[Optional[bytes]]:
    """The answers of one `cat-file --batch` `output` to the `names` it was fed, by position: each object's contents,
    or None for a name it does not find. An output that does not answer every name in D9's shapes, or that holds more
    than those answers, raises `GitCallError`."""
    answers: List[Optional[bytes]] = []
    position = 0
    for name in names:
        answer, position = _next_answer(name=name, output=output, position=position)
        answers.append(answer)
    if position != len(output):
        raise GitCallError(message=f"{STEP_CAT_FILE}: its output holds more than the answers to its {len(names)} names")
    return answers
