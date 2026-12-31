"""The installer engine's git runner (issue #168, design D9 and § Git calls): every git process the engine starts.

``IsolatedGit`` runs one isolated git call: § Git calls' prefix (``-c credential.helper= -c
credential.interactive=false -c core.askPass=``) right after the program, an argv list and no shell, the root as its
directory and ``framework_update_check.listing_env()`` as its environment. Its standard input is ``DEVNULL``, or a file
holding the batch names for ``cat-file --batch``; its standard output and standard error each go to a
``tempfile.TemporaryFile`` read from its start, never to a pipe, as ``framework_update_issue.GitRunner`` runs git. Each
call is bounded by ``framework_settings.GIT_TIMEOUT_SECONDS``. A git that cannot start, does not finish, or exits with
a status its step does not expect raises ``GitCallError``, naming the step, git's exit status and git's standard error
folded to one line.

``IsolatedGit`` also holds the three reads that ``ProjectGit`` and ``CacheGit`` share (issue #171, design D4 steps 4
and 5). ``read_objects`` feeds object names to one ``cat-file --batch`` on its standard input, never as arguments, and
``parse_batch`` reads the answers by position (D9), None for a name git does not find. ``resolve_commit`` is the full
commit id ``rev-parse --verify --quiet <revision>`` prints, None when it exits ``REV_PARSE_NO_COMMIT``; any other
status but 0 raises ``GitCallError``, and so does an answer ``COMMIT_ID_RE`` does not fully match
(``MESSAGE_NOT_COMMIT``). ``is_ancestor`` is ``merge-base --is-ancestor``: True on ``ANCESTOR_YES``, False on
``ANCESTOR_NO``, and a ``GitCallError`` on any other status.

``ProjectGit`` asks the project for its top level, its git common directory (a relative answer read against the root,
the rule of ``framework_update_check.common_git_dir``), its branch (None on a detached HEAD) and its
``status --porcelain`` with the file-system monitor and the optional locks off; its ``merge_file`` runs
``merge-file -p -q`` over three files in a fresh temporary directory, never in the project (issue #170, design D6
"The call"). For the rollback verb (issue #171,
design D4 steps 7 to 9) it also writes: ``revert_merge`` is ``revert --no-commit --no-rerere-autoupdate -m 1 <merge>``,
exits 0 and 1 accepted (``REVERT_ACCEPTED``); ``unmerged_paths`` the paths ``diff --name-only --diff-filter=U -z``
lists, decoded with ``surrogateescape``; ``add`` is one ``add -- <paths>``; ``commit`` is ``commit --quiet -m
<subject> -m <body>``, which runs the project's hooks, never ``--no-verify``, bounded by ``COMMIT_TIMEOUT_SECONDS``
(``framework_update_issue.HOOKED_GIT_TIMEOUT_SECONDS``'s value, defined here because the engine does not import that
script); ``restore_head`` is ``reset --hard --quiet <head> --``. None of them pushes, fetches or names a remote, and
each carries the prefix. ``CacheGit`` reads the bare cache
through ``-c core.hooksPath=<cache>/hooks-off --git-dir=<cache>``: ``read_blobs`` passes the
``refs/tags/<tag>:<path>`` names to ``read_objects``, so they reach git on its standard input (AC-3.1).

``CacheGit.ensure`` makes the cache of one framework source, ``<git common dir>/framework-cache/<key>.git`` (``<key>``
the first ``CACHE_KEY_DIGITS`` hexadecimal digits of the SHA-256 of the source as git is given it, so a cache answers
for the one source it was filled from; DL-013), with ``init --quiet --bare`` and an empty ``hooks-off/`` when it is
missing, and keeps it when it is there (D8 "Cache"; AC-3.2). ``ensure_release`` fetches from
the source only when ``rev-parse --verify --quiet refs/tags/<tag>^{commit}`` fails, with R2 §1's refspecs and no ``+``,
bounded by ``FETCH_TIMEOUT_SECONDS`` (D8 "Fetch"; AC-3.3), then refuses a tag the cache still lacks and a tag whose
commit ``refs/remotes/framework/main`` does not contain, which ``on_main`` asks ``is_ancestor`` (D8 "Release check";
AC-4.2). ``FrameworkSource`` is the source as git is given it (D8 "Source refusals"): a URL as given, an existing
directory as its ``file:`` URL; a fetch's ``GitCallError`` carries none of its forms. ``list_revision`` reads
``ls-tree -r -z --full-tree <revision>`` of any revision, a commit no tag names among them, and ``list_tree`` is
``list_revision`` of ``refs/tags/<tag>`` (§ Git calls "Calls"); each ``TreeEntry`` keeps the object id of its record
(issue #169, design D3 "Reading"). ``release_tags`` answers the release tags whose commits a release's commit contains
and that order before it by ``framework_update_check.release_tag_key``, oldest first: one ``for-each-ref
--merged=refs/tags/<tag>^{commit} --format=%(objectname)%09%(refname) refs/tags/v*`` read by
``framework_update_check.release_tags`` (issue #169, design D3 "The candidates").

Standard library only. The sibling scripts ``framework_settings`` and ``framework_update_check`` are imported by name
from the directory the package sits in (design D9).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess  # nosec B404  # git with a fixed argv, the object names on stdin, never a shell
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import IO, FrozenSet, List, Optional, Sequence, Tuple, Union

import framework_settings
import framework_update_check

from framework_installer.errors import GitCallError, InstallerError, RefusedError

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
#: § Git calls "Prefix": a cache call's hooks directory, an empty one, so a ref update runs no hook (githooks).
HOOKS_PATH_SETTING = "core.hooksPath={path}"
#: The project `status` call's additions to the prefix: no file-system monitor program, no optional locks.
STATUS_OPTIONS: Tuple[str, ...] = (COMMAND_FLAG, "core.fsmonitor=false", "--no-optional-locks")
REV_PARSE_TOP_LEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
SYMBOLIC_REF_HEAD: Tuple[str, ...] = ("symbolic-ref", "--quiet", "--short", "HEAD")
STATUS_PORCELAIN: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=normal")
CAT_FILE_BATCH: Tuple[str, ...] = ("cat-file", "--batch")
#: Design D6 "The call": `-p` sends the merged result to standard output and `-q` prints no conflict warning
#: (git-scm.com git-merge-file, OPTIONS); the three file operands follow, with no `-L` label and no `--object-id`
#: (D6 "No labels").
MERGE_FILE_ARGUMENTS: Tuple[str, ...] = ("merge-file", "-p", "-q")
#: The operand files in the call's own temporary directory, in the order git takes them: current, base, other.
MERGE_OPERAND_NAMES: Tuple[str, ...] = ("current", "base", "other")
#: git-merge-file EXIT STATUS: "negative on error, and the number of conflicts otherwise (truncated to 127 ...). If
#: the merge was clean, the exit value is 0" (design D6 "The call").
MERGE_CONFLICT_STATUSES = range(1, 128)  # range takes its bounds positionally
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
STEP_MERGE_FILE = step_name(arguments=MERGE_FILE_ARGUMENTS)

# --- The shared reads (issue #171, design D4 steps 4 and 5) ---------------------------------------------------------
REV_PARSE_VERIFY: Tuple[str, ...] = ("rev-parse", "--verify", "--quiet")
#: `rev-parse --verify --quiet`'s exit status for a revision that names no object: it exits non-zero without a message
#: (git-scm.com git-rev-parse, `--quiet`), and that status is 1 (design D4 step 4).
REV_PARSE_NO_COMMIT = 1
#: A commit id as `rev-parse` prints it, SHA-1 or SHA-256.
COMMIT_ID_RE = re.compile(pattern=r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
MESSAGE_NOT_COMMIT = "{step} printed {answer!r}, not a commit id"
MERGE_BASE_IS_ANCESTOR: Tuple[str, ...] = ("merge-base", "--is-ancestor")
#: `merge-base --is-ancestor`: 0 an ancestor, 1 not, any other status an error (git-scm.com git-merge-base), the
#: values of `framework_update_issue.ANCESTOR_YES` and `ANCESTOR_NO` (design D8 "Release check").
ANCESTOR_YES = 0
ANCESTOR_NO = 1

# --- The rollback's project calls (issue #171, design D4 steps 4 and 7 to 10) ---------------------------------------
HEAD_REVISION = "HEAD"
#: A commit's first and second parent (git-scm.com gitrevisions, `<rev>^<n>`).
FIRST_PARENT = "^1"
SECOND_PARENT = "^2"
END_OF_OPTIONS = "--"
#: `git revert` of a merge against its first parent, its changes left in the index and the working tree and no commit
#: made (git-scm.com git-revert, `--no-commit`), no rerere resolution staged.
REVERT_MERGE: Tuple[str, ...] = ("revert", "--no-commit", "--no-rerere-autoupdate", "-m", "1")
#: The exits of `git revert` the verb reads on (design D4 step 7): 0 a clean revert, 1 one that left conflicts.
REVERT_ACCEPTED: FrozenSet[int] = frozenset({0, 1})
UNMERGED_PATHS: Tuple[str, ...] = ("diff", "--name-only", "--diff-filter=U", "-z")
#: The restore of D4: `HEAD`, the index and the working tree reset to the commit given after it, then `--`.
RESET_HARD: Tuple[str, ...] = ("reset", "--hard", "--quiet")
ADD_COMMAND = "add"
COMMIT_QUIET: Tuple[str, ...] = ("commit", "--quiet")
MESSAGE_OPTION = "-m"
#: The bound on the rollback's one commit, which runs the project's hooks (never `--no-verify`): ten minutes, the
#: value of `framework_update_issue.HOOKED_GIT_TIMEOUT_SECONDS`, which the engine does not import (design D4 step 9).
COMMIT_TIMEOUT_SECONDS = 600
STEP_UNMERGED = step_name(arguments=UNMERGED_PATHS)
STEP_COMMIT = step_name(arguments=COMMIT_QUIET)


def restore_arguments(*, head: str) -> Tuple[str, ...]:
    """The rollback's restore after its revert began, the commit `head` in full: `reset --hard --quiet <head> --`
    (issue #171, design D4)."""
    return (*RESET_HARD, head, END_OF_OPTIONS)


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

# --- The cache (design D8 "Cache", "Fetch" and "Release check"; R2 §1, §3) ------------------------------------------
#: The directory in the git common directory that holds one bare cache per framework source (DL-013).
CACHE_DIR_NAME = "framework-cache"
CACHE_SUFFIX = ".git"
#: How many hexadecimal digits of the source's SHA-256 name its cache.
CACHE_KEY_DIGITS = 16
HOOKS_OFF_DIR_NAME = "hooks-off"
INIT_BARE: Tuple[str, ...] = ("init", "--quiet", "--bare")
FETCH_COMMAND = "fetch"
FETCH_OPTIONS: Tuple[str, ...] = ("--no-auto-gc", "--no-tags", "--quiet")
FRAMEWORK_MAIN = "refs/remotes/framework/main"
#: R2 §1's refspecs, neither forced (no `+`): a re-pointed tag keeps its cached commit (git-scm.com git-fetch).
FETCH_REFSPECS: Tuple[str, ...] = ("refs/tags/v*:refs/tags/v*", f"refs/heads/main:{FRAMEWORK_MAIN}")
#: The bound on the one fetch from the source, which may cross a network (§ Git calls "Process"): five minutes, the
#: bound `framework_update_issue.WRAPPER_TIMEOUT_SECONDS` gives one network-bound wrapper call.
FETCH_TIMEOUT_SECONDS = 300
PEEL_TO_COMMIT = "^{commit}"
#: What a `GitCallError` of the fetch holds where git's message named the source (§ Git calls "Process").
SOURCE_PLACEHOLDER = "<source>"
REFUSAL_SEPARATOR = "; "
STEP_INIT = step_name(arguments=INIT_BARE)
STEP_FETCH = step_name(arguments=(FETCH_COMMAND, *FETCH_OPTIONS, SOURCE_PLACEHOLDER, *FETCH_REFSPECS))
#: The refusals name the tag, never the source (design § Operability, "Logs").
MESSAGE_NO_SOURCE = "no framework source"
MESSAGE_NOT_RELEASE_TAG = "{tag} is not a release tag"
MESSAGE_TAG_ABSENT = "{tag} is not a release: the framework source holds no such tag"
MESSAGE_NOT_ON_MAIN = "{tag} is not a release: the framework source's main does not contain its commit"
MESSAGE_OTHER_SOURCE = "the release cache {cache} holds another framework source's releases"

# --- The tree listing (git-scm.com git-ls-tree, OUTPUT FORMAT) ------------------------------------------------------
LS_TREE: Tuple[str, ...] = ("ls-tree", "-r", "-z", "--full-tree")
STEP_LS_TREE = step_name(arguments=LS_TREE)
#: With `-z` each record ends in NUL and its path is not quoted.
RECORD_END = b"\x00"
#: `<mode> SP <type> SP <object> TAB <path>`, the object id SHA-1 or SHA-256: groups 1 to 4 are mode, type, object id
#: and path (issue #169, design D3 "Reading").
TREE_RECORD_RE = re.compile(
    pattern=rb"([0-7]{6}) (blob|tree|commit) ([0-9a-f]{40}(?:[0-9a-f]{24})?)\t(.+)", flags=re.DOTALL
)
TREE_MODE_GROUP = 1
TREE_KIND_GROUP = 2
TREE_OBJECT_GROUP = 3
TREE_PATH_GROUP = 4
ASCII_ENCODING = "ascii"
#: A path that is not UTF-8 keeps its bytes as lone surrogates, so `paths.checked_path` can refuse it (design
#: § Security Considerations, "Paths from tree listings and the lock").
PATH_DECODE_ERRORS = "surrogateescape"

# --- The release tags a release contains (issue #169, design D3 "The candidates"; git-scm.com git-for-each-ref) -----
FOR_EACH_REF = "for-each-ref"
#: Only the refs whose tips the commit given here contains (git-for-each-ref, `--merged`).
MERGED_OPTION = "--merged={commit}"
#: Each ref as `<oid> TAB <ref>` (`%09` is TAB in a for-each-ref format), the lines
#: `framework_update_check.release_tags` reads.
TAG_LISTING_FORMAT = "--format=%(objectname)%09%(refname)"
#: The release tags' refs, `refs/tags/v*`, the pattern the update check lists.
RELEASE_TAGS_PATTERN = framework_update_check.LISTING_PATTERN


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

    def read_objects(self, *, names: Sequence[str]) -> List[Optional[bytes]]:
        """The contents of each object `names` names, by position, None for a name git does not find: one
        `cat-file --batch` that reads the names from its standard input, never as arguments, its answers read by
        `parse_batch` (issue #171, design D4 step 5; D9). No names start no process."""
        if not names:
            return []
        output = self.check(step=STEP_CAT_FILE, arguments=CAT_FILE_BATCH, names=names)
        return parse_batch(names=names, output=output)

    def resolve_commit(self, *, revision: str) -> Optional[str]:
        """The full commit id `rev-parse --verify --quiet <revision>` prints, None when it exits `REV_PARSE_NO_COMMIT`;
        any other status but 0 raises `GitCallError`, and so does an answer `COMMIT_ID_RE` does not fully match
        (`MESSAGE_NOT_COMMIT`) (issue #171, design D4 step 4)."""
        arguments = (*REV_PARSE_VERIFY, revision)
        step = step_name(arguments=arguments)
        result = self.run(step=step, arguments=arguments)
        if result.returncode == REV_PARSE_NO_COMMIT:
            return None
        if result.returncode != GIT_SUCCESS:
            raise GitCallError(message=failure_message(step=step, result=result))
        answer = result.output.decode(encoding=ASCII_ENCODING, errors=DECODE_ERRORS).strip()
        if COMMIT_ID_RE.fullmatch(string=answer) is None:
            raise GitCallError(message=MESSAGE_NOT_COMMIT.format(step=step, answer=answer))
        return answer

    def is_ancestor(self, *, ancestor: str, descendant: str) -> bool:
        """`merge-base --is-ancestor <ancestor> <descendant>`: `ANCESTOR_YES` is True, `ANCESTOR_NO` False, and any
        other status raises `GitCallError` (issue #171, design D4 step 4)."""
        arguments = (*MERGE_BASE_IS_ANCESTOR, ancestor, descendant)
        step = step_name(arguments=arguments)
        result = self.run(step=step, arguments=arguments)
        if result.returncode == ANCESTOR_YES:
            return True
        if result.returncode == ANCESTOR_NO:
            return False
        raise GitCallError(message=failure_message(step=step, result=result))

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

    def merge_file(self, *, current: bytes, base: bytes, other: bytes) -> Optional[bytes]:
        """`current` with every change that leads from `base` to `other` (design D6 "The call"): one isolated
        `merge-file -p -q <current> <base> <other>` over the three contents written to files in a fresh temporary
        directory. Exit status 0 gives its standard output; 1 to 127, a conflict, gives None; any other status, or
        operand files that cannot be written, raises `GitCallError` naming the step."""
        try:
            with tempfile.TemporaryDirectory() as directory:
                operands = [Path(directory) / name for name in MERGE_OPERAND_NAMES]
                for operand, content in zip(operands, (current, base, other)):  # zip takes its iterables positionally
                    operand.write_bytes(data=content)
                arguments = (*MERGE_FILE_ARGUMENTS, *(str(operand) for operand in operands))
                result = self.run(step=STEP_MERGE_FILE, arguments=arguments)
        except OSError as error:
            raise GitCallError(message=f"{STEP_MERGE_FILE} could not run: {_reason(error=error)}") from None
        if result.returncode == GIT_SUCCESS:
            return result.output
        if result.returncode in MERGE_CONFLICT_STATUSES:
            return None
        raise GitCallError(message=failure_message(step=STEP_MERGE_FILE, result=result))

    def revert_merge(self, *, merge: str) -> None:
        """`revert --no-commit --no-rerere-autoupdate -m 1 <merge>`, the commit `merge` given in full: a clean revert
        (0) and one that left conflicts (1) return, and any other exit raises `GitCallError` (#171 design D4 step 7)."""
        arguments = (*REVERT_MERGE, merge)
        step = step_name(arguments=arguments)
        result = self.run(step=step, arguments=arguments)
        if result.returncode not in REVERT_ACCEPTED:
            raise GitCallError(message=failure_message(step=step, result=result))

    def unmerged_paths(self) -> List[str]:
        """The paths `diff --name-only --diff-filter=U -z` lists, each once and sorted, each decoded from UTF-8 with
        `surrogateescape`, so a name that is not UTF-8 keeps its bytes (#171 design D4 step 7)."""
        output = self.check(step=STEP_UNMERGED, arguments=UNMERGED_PATHS)
        names = {
            record.decode(encoding=TEXT_ENCODING, errors=PATH_DECODE_ERRORS)
            for record in output.split(sep=RECORD_END)
            if record
        }
        return sorted(names)

    def restore_head(self, *, head: str) -> None:
        """`reset --hard --quiet <head> --` (`restore_arguments`): `HEAD`, the index and the working tree as the
        commit `head` holds them, and `REVERT_HEAD` deleted (#171 design D4, the restore)."""
        arguments = restore_arguments(head=head)
        self.check(step=step_name(arguments=arguments), arguments=arguments)

    def add(self, *, paths: Sequence[str]) -> None:
        """`add -- <paths>`, one call for every path (#171 design D4 step 8)."""
        arguments = (ADD_COMMAND, END_OF_OPTIONS, *paths)
        self.check(step=step_name(arguments=arguments), arguments=arguments)

    def commit(self, *, subject: str, body: str) -> None:
        """`commit --quiet -m <subject> -m <body>`, the project's hooks run (never `--no-verify`), bounded by
        `COMMIT_TIMEOUT_SECONDS` (#171 design D4 step 9). A refused hook raises `GitCallError` with its message."""
        self.check(
            step=STEP_COMMIT,
            arguments=(*COMMIT_QUIET, MESSAGE_OPTION, subject, MESSAGE_OPTION, body),
            timeout=COMMIT_TIMEOUT_SECONDS,
        )

    def _one_line(self, *, step: str, arguments: Sequence[str]) -> str:
        return _answer_line(step=step, output=self.check(step=step, arguments=arguments))


# --- The cache (design D8, D9) --------------------------------------------------------------------------------------


def object_name(*, tag: str, path: str) -> str:
    """The object name of `path` at the tag `tag`: `refs/tags/<tag>:<path>` (AC-3.1)."""
    return f"{TAGS_PREFIX}{tag}{OBJECT_SEPARATOR}{path}"


def tag_commit(*, tag: str) -> str:
    """The commit the tag `tag` names, peeled: `refs/tags/<tag>^{commit}` (design D8 "Fetch")."""
    return f"{TAGS_PREFIX}{tag}{PEEL_TO_COMMIT}"


@dataclass(frozen=True)
class FrameworkSource:
    """The framework source of a fetch (design D8 "Source refusals"): `passed`, what git is given, and `forms`, each
    form of it a git message can carry, longest first (§ Git calls "Process")."""

    passed: str
    forms: Tuple[str, ...]

    @classmethod
    def of(cls, *, source: str) -> FrameworkSource:
        """`source` as git is given it: a URL as given, an existing directory as `Path.resolve().as_uri()`. An empty
        source and one that `framework_update_check.url_refusals` refuses raise `RefusedError`, never naming it."""
        if not source:
            raise RefusedError(message=MESSAGE_NO_SOURCE)
        problems = framework_update_check.url_refusals(url=source)
        if problems:
            raise RefusedError(message=REFUSAL_SEPARATOR.join(problems), details=problems)
        directory = Path(source)
        if not directory.is_dir():
            return cls(passed=source, forms=(source,))
        resolved = directory.resolve()
        passed = resolved.as_uri()
        forms = sorted({source, passed, resolved.as_posix()}, key=len, reverse=True)
        return cls(passed=passed, forms=tuple(forms))

    def scrubbed(self, *, text: str) -> str:
        """`text` with each occurrence of each form of the source replaced by `SOURCE_PLACEHOLDER`, longest first."""
        for form in self.forms:
            text = text.replace(form, SOURCE_PLACEHOLDER)  # str.replace takes its values positionally
        return text


@dataclass(frozen=True)
class TreeEntry:
    """One record of `ls-tree -r -z --full-tree`: its mode as git prints it (`100644`, `100755`, `120000`,
    `160000`), its object type, its path from the root of the tree and its object id as git prints it, "" for an
    entry built without one (issue #169, design D3 "Reading")."""

    mode: str
    kind: str
    path: str
    object_id: str = ""


def cache_key(*, source: FrameworkSource) -> str:
    """The name of `source`'s cache without its suffix: the first `CACHE_KEY_DIGITS` hexadecimal digits of the SHA-256
    of the source as git is given it (design D8 "Cache", DL-013)."""
    digest = hashlib.sha256(source.passed.encode(encoding=TEXT_ENCODING)).hexdigest()
    return digest[:CACHE_KEY_DIGITS]


class CacheGit(IsolatedGit):
    """The bare cache `cache`, read from the project root `root` through `-c core.hooksPath=<cache>/hooks-off
    --git-dir=<cache>`. A cache `ensure` made is bound to its framework source, `source`; one built directly has
    none."""

    def __init__(self, *, root: Path, cache: Path, source: Optional[FrameworkSource] = None) -> None:
        super().__init__(root=root)
        self.cache = cache
        self.source = source

    @classmethod
    def ensure(cls, *, root: Path, common_dir: Path, source: str) -> CacheGit:
        """The cache of the framework source `source`, `<common_dir>/framework-cache/<key>.git` (`cache_key`), run from
        `root`: made with `init --quiet --bare` when it is missing and kept when it is there, with an empty
        `hooks-off/` inside it (design D8 "Cache"; AC-3.2, AC-3.3). A source `FrameworkSource.of` refuses is refused
        before anything is made."""
        framework = FrameworkSource.of(source=source)
        directory = common_dir / CACHE_DIR_NAME / f"{cache_key(source=framework)}{CACHE_SUFFIX}"
        cache = cls(root=root, cache=directory, source=framework)
        if not cache.cache.is_dir():
            try:
                cache.cache.parent.mkdir(exist_ok=True)
            except OSError as error:
                raise InstallerError(
                    message=f"{cache.cache.parent} could not be made: {_reason(error=error)}"
                ) from None
            cache.check(step=STEP_INIT, arguments=INIT_BARE)
        try:
            cache.hooks_off().mkdir(exist_ok=True)
        except OSError as error:
            raise InstallerError(message=f"{cache.hooks_off()} could not be made: {_reason(error=error)}") from None
        return cache

    def hooks_off(self) -> Path:
        """The cache's empty hooks directory, which every cache call names as `core.hooksPath`."""
        return self.cache / HOOKS_OFF_DIR_NAME

    def global_options(self) -> List[str]:
        """`-c core.hooksPath=<cache>/hooks-off` and `--git-dir=<cache>`, explicit on every cache call (design
        § Security Considerations, "The cache")."""
        hooks_path = HOOKS_PATH_SETTING.format(path=self.hooks_off().as_posix())
        return [COMMAND_FLAG, hooks_path, GIT_DIR_OPTION.format(path=self.cache)]

    def ensure_release(self, *, tag: str, source: str) -> None:
        """The release `tag` in the cache: one fetch from `source` when the cache lacks the tag (AC-3.3), then a
        refusal of a tag the cache still lacks or whose commit the source's `main` does not contain (AC-4.2). Each
        refusal is a `RefusedError` naming the tag, never the source (design D8 "Release check"). A cache bound to
        another source raises `InstallerError` before any git call (DL-013)."""
        if framework_update_check.release_tag_key(tag=tag) is None:
            raise RefusedError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
        framework = FrameworkSource.of(source=source)
        if self.source is not None and self.source.passed != framework.passed:
            raise InstallerError(message=MESSAGE_OTHER_SOURCE.format(cache=self.cache))
        if not self.holds_tag(tag=tag):
            self.fetch(source=framework)
            if not self.holds_tag(tag=tag):
                raise RefusedError(message=MESSAGE_TAG_ABSENT.format(tag=tag))
        if not self.on_main(tag=tag):
            raise RefusedError(message=MESSAGE_NOT_ON_MAIN.format(tag=tag))

    def holds_tag(self, *, tag: str) -> bool:
        """`rev-parse --verify --quiet refs/tags/<tag>^{commit}` succeeds in the cache."""
        arguments = (*REV_PARSE_VERIFY, tag_commit(tag=tag))
        return self.run(step=step_name(arguments=arguments), arguments=arguments).returncode == GIT_SUCCESS

    def fetch(self, *, source: FrameworkSource) -> None:
        """One fetch of R2 §1's refspecs from `source`, bounded by `FETCH_TIMEOUT_SECONDS`; its `GitCallError` holds
        `SOURCE_PLACEHOLDER` where any form of the source stood (§ Git calls "Process")."""
        arguments = (FETCH_COMMAND, *FETCH_OPTIONS, source.passed, *FETCH_REFSPECS)
        try:
            self.check(step=STEP_FETCH, arguments=arguments, timeout=FETCH_TIMEOUT_SECONDS)
        except GitCallError as error:
            raise GitCallError(message=source.scrubbed(text=error.message)) from None

    def on_main(self, *, tag: str) -> bool:
        """`is_ancestor` of `refs/tags/<tag>^{commit}` and `refs/remotes/framework/main`: `merge-base --is-ancestor`'s
        `ANCESTOR_YES` is True, `ANCESTOR_NO` False, and any other status raises `GitCallError`."""
        return self.is_ancestor(ancestor=tag_commit(tag=tag), descendant=FRAMEWORK_MAIN)

    def list_revision(self, *, revision: str) -> List[TreeEntry]:
        """The entries of `ls-tree -r -z --full-tree <revision>`, in git's order, for any revision of the cache, a
        commit no tag names among them (issue #169, design D3 "Reading")."""
        arguments = (*LS_TREE, revision)
        return parse_tree(output=self.check(step=step_name(arguments=arguments), arguments=arguments))

    def list_tree(self, *, tag: str) -> List[TreeEntry]:
        """The entries of `ls-tree -r -z --full-tree refs/tags/<tag>`, in git's order (§ Git calls "Calls"):
        `list_revision` of `refs/tags/<tag>`."""
        return self.list_revision(revision=f"{TAGS_PREFIX}{tag}")

    def release_tags(self, *, tag: str) -> List[str]:
        """The release tags of the cache that order before the release `tag` by `release_tag_key` and whose commits
        its commit contains, oldest first (issue #169, design D3 "The candidates"): one `for-each-ref
        --merged=refs/tags/<tag>^{commit}` of `refs/tags/v*` in `<oid> TAB <ref>` lines, read by
        `framework_update_check.release_tags`. Neither `tag` itself, nor a tag on a side branch, nor a later release
        is one. A `tag` that is no release tag raises `RefusedError` naming it before any git call."""
        key = framework_update_check.release_tag_key(tag=tag)
        if key is None:
            raise RefusedError(message=MESSAGE_NOT_RELEASE_TAG.format(tag=tag))
        arguments = (
            FOR_EACH_REF,
            MERGED_OPTION.format(commit=tag_commit(tag=tag)),
            TAG_LISTING_FORMAT,
            RELEASE_TAGS_PATTERN,
        )
        listing = self.check(step=step_name(arguments=arguments), arguments=arguments)
        before: List[Tuple[Tuple[int, int, int, int], str]] = []
        for name in framework_update_check.release_tags(listing=listing):
            name_key = framework_update_check.release_tag_key(tag=name)
            if name_key is not None and name_key < key:
                before.append((name_key, name))
        return [name for _, name in sorted(before)]

    def read_blobs(self, *, tag: str, paths: Sequence[str]) -> List[Optional[bytes]]:
        """The contents of `refs/tags/<tag>:<path>` for each of `paths`, by position, None for a path the tag does not
        hold: `read_objects` of those names, one `cat-file --batch` that reads them from its standard input (AC-3.1)."""
        return self.read_objects(names=[object_name(tag=tag, path=path) for path in paths])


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


# --- The tree listing's output (git-scm.com git-ls-tree, OUTPUT FORMAT) ---------------------------------------------


def _tree_entry(*, record: bytes) -> TreeEntry:
    """One `<mode> SP <type> SP <object> TAB <path>` record; any other record raises `GitCallError`."""
    match = TREE_RECORD_RE.fullmatch(string=record)
    if match is None:
        raise GitCallError(message=f"{STEP_LS_TREE}: its record {record!r} is not <mode> <type> <object> TAB <path>")
    return TreeEntry(
        mode=match.group(TREE_MODE_GROUP).decode(encoding=ASCII_ENCODING),
        kind=match.group(TREE_KIND_GROUP).decode(encoding=ASCII_ENCODING),
        path=match.group(TREE_PATH_GROUP).decode(encoding=TEXT_ENCODING, errors=PATH_DECODE_ERRORS),
        object_id=match.group(TREE_OBJECT_GROUP).decode(encoding=ASCII_ENCODING),
    )


def parse_tree(*, output: bytes) -> List[TreeEntry]:
    """The entries of one `ls-tree -z` `output`, each record ending in NUL; an output that does not end in NUL, or a
    record that is not git's, raises `GitCallError`."""
    if not output:
        return []
    if not output.endswith(RECORD_END):
        raise GitCallError(message=f"{STEP_LS_TREE}: its output does not end in NUL")
    return [_tree_entry(record=record) for record in output[: -len(RECORD_END)].split(sep=RECORD_END)]
