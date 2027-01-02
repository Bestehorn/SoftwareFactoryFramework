"""End-to-end check of the Kiro setup's no-commit install, at the file-system level (issue #194, ``tasks.md`` task
2.2; AC-1.2, AC-2.1, AC-2.2, AC-2.7, AC-3.1, AC-4.1, AC-4.2, AC-5.1, AC-6.2; design § Testing Strategy "The
end-to-end check" and § Correctness Properties).

``test/e2e_installer/pytest.ini`` collects this module beside ``e2e_install_mode.py``, which it follows:
``src/payload/test/test_framework_update_check_e2e.py`` is loaded by path at import, under a ``sys.modules`` key of
this module's own, and gives every git call its options (``UpdateProject.identity``) and every child its runner
(``run_bounded``: bounded, no inherited ``GIT_`` variable). Every git call names its directory with ``-C``, reads an
empty ``core.excludesFile`` (``FixtureGit``), and nothing is written before ``FixtureGit.assert_own_repository``
proves the target its own repository. The script under test is never imported: each command runs as a
``sys.executable`` child whose working directory is the target, the checkout's ``src/payload/scripts/install_mode.py``
standing in for ``<staging>``'s copy. No Kiro session runs and no human step exists: the check stops at the file system
(design DL-003). No network, no forge, no token, no environment variable.

``test/test_kiro_no_commit_texts.py`` is loaded by path at import too, under a ``sys.modules`` key of this module's
own, for the steering texts the sequence installs (``part_8_37_block``, ``part_9_4_block``, ``step_a_paragraph``,
``rule_8_search_bullet``, ``rule_8_step_a_remedy``); this module reads 9.5's hook fields from
``prompts/setup-kiro.txt`` itself, with ``Path.read_text(encoding="utf-8")``, whose universal newlines give a CRLF
checkout the same texts.

The world (``World``), built once per module by the first test that asks for it (``LazyWorld``): a repository T with a
tracked ``.gitignore`` (``__pycache__/``), ``pyproject.toml`` and ``README.md``, one commit, its exclude file seeded
with ``/operator-notes.txt``. The sequence (``NoCommitSequence``), each part guarded so that a failed fixture step is
recorded as a problem and the later parts still run; every child's exit status is recorded and a row asserts it:

1. ``get`` prints ``not-installed``;
2. ``set --mode no-commit``, then ``set --mode no-commit --disclosure required``;
3. ``exclude`` of ``SETUP_ENTRIES``, then ``exclude`` of ``SCRIPT_ENTRIES``;
4. ``PLACED_SCRIPTS`` copied from ``src/payload/scripts/`` into ``T/scripts/`` (Part 6.2, Part 2.2 item 3);
5. PART 8A's copies into ``T/.kiro/`` (the agents, the prompts, 8A.2's ``.kiro/hooks-bin/`` list and its
   ``tests/``, the phases and the three docs with the ``kiro`` rewrites of ``framework_installer/layout.json``); the
   two steering files (8.37's block with Rule 8's search bullet right after its search bullet, 9.4's block with Step
   A's paragraph replaced by Rule 8's remedy); and the files the fixture writes itself: ``.kiro/hooks/``'s
   ``git-commit.kiro.hook`` (9.5's fields as JSON), ``.kiro/settings/mcp.json`` and ``.kiro/settings.json``;
6. ``marker --client kiro --line MARKER_LINE``, its sha one repeated digit so the secret scan passes it;
7. ``get`` and ``get --disclosure`` from ``T/scripts/install_mode.py``.

Before step 1 and after step 7: T's ``git status --porcelain --untracked-files=all``, ``HEAD``, ``git ls-files -z``,
every tracked file's bytes and the exclude file's bytes; after step 7, one ``git check-ignore -v -z --non-matching
--stdin`` call over every path the sequence wrote (``written_paths``) and ``git ls-files -- .kiro/FRAMEWORK_COMMIT``.
The oracles are this module's literals and its reading of design D2, D4 and D5, never script code.

Rows:

* ``test_the_kiro_no_commit_install_leaves_the_tree_as_it_was`` (E2E-1, AC-2.1): the sequence ran to its end; the
  status printed nothing before and prints nothing after; ``HEAD``, the tracked list and every tracked file's bytes
  are as before.
* ``test_every_written_path_is_excluded_by_the_clone_exclude_file`` (E2E-2, AC-2.2): each ``exclude`` exits 0 printing
  ``excluded <entry>`` for each entry; the exclude file holds its prior bytes, the seeded line among them, then each
  entry of ``APPENDED_ENTRIES`` once, ``/.kiro/FRAMEWORK_COMMIT`` last; every written path exists and its
  ``check-ignore`` source is the clone's exclude file.
* ``test_the_kiro_marker_is_written_untracked_and_excluded`` (E2E-3, AC-3.1): ``marker --client kiro`` exits 0
  printing ``wrote .kiro/FRAMEWORK_COMMIT``; the file holds the line and a line feed, ``git ls-files`` lists nothing,
  the exclude file hides it, and no ``.claude/FRAMEWORK_COMMIT`` exists.
* ``test_the_leak_guard_names_kiro_and_every_anchored_path`` (E2E-4, AC-5.1): the exclude file holds the whole line
  ``/.kiro``, and ``framework_paths`` of ``templates/githooks/pre-push`` names every path of ``FRAMEWORK_PATHS``.
* ``test_the_kiro_layout_is_in_place`` (E2E-5, AC-4.1, AC-4.2): each agent config parses, its ``name`` is its stem and
  its ``file://`` prompt lies beside it; the prompts, ``kiro_hooks.py``, ``hooklib.py``, every ``gate_*.py``, the
  phases and the docs are in place; both steering files open with front matter, 8.37's ``inclusion: always`` and
  holding ``git grep --untracked --no-exclude-standard``, 9.4's holding the remedy's command in its file form,
  ``python scripts/install_mode.py exclude --entries-file <file>``, and naming ``tmp/`` (issue #231 AC-4).
* ``test_the_record_holds_no_commit_and_the_disclosure`` (E2E-6, AC-1.2, AC-2.7, AC-6.2): ``get`` prints
  ``not-installed`` before ``set``; both ``set`` calls print their lines; the record in the git common directory holds
  ``no-commit`` and ``required``; ``get`` and ``get --disclosure`` from the copied script print them.

Run: ``python scripts/run_tests.py --workers 1 test/e2e_installer -o addopts=`` (CI's ``installer-e2e`` job, on
Ubuntu and Windows). Needs git on PATH; no network.
"""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import pytest

# --- The modules loaded by path -------------------------------------------------------------------------------------
CHECKOUT = Path(__file__).resolve().parents[2]
PAYLOAD = CHECKOUT / "src" / "payload"
SCRIPTS_SOURCE = PAYLOAD / "scripts"
UPDATE_E2E_PATH = PAYLOAD / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` key of the update check's end-to-end module, distinct from the keys the other modules use.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_kiro_no_commit_e2e"
TEXTS_PATH = CHECKOUT / "test" / "test_kiro_no_commit_texts.py"
#: The `sys.modules` key of the Kiro text pins, distinct from the name a collection would give them.
TEXTS_MODULE = "kiro_no_commit_texts_for_the_kiro_no_commit_e2e"


def _load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path` as the module `name`, once per process; it is registered in `sys.modules` before it runs, so
    its dataclasses resolve their module."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, "__file__", ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


update_e2e = _load_by_path(path=UPDATE_E2E_PATH, name=UPDATE_E2E_MODULE)
kiro_texts = _load_by_path(path=TEXTS_PATH, name=TEXTS_MODULE)

# --- The sources the sequence copies --------------------------------------------------------------------------------
SETUP_KIRO = CHECKOUT / "prompts" / "setup-kiro.txt"
CLIENTS = CHECKOUT / "clients"
KIRO_AGENTS_SOURCE = CLIENTS / "kiro" / "agents"
KIRO_PROMPTS_SOURCE = CLIENTS / "kiro" / "prompts"
PHASES_SOURCE = CLIENTS / "common" / "phases"
DOCS_SOURCE = CLIENTS / "common" / "docs"
HOOKS_SOURCE = CHECKOUT / "src" / "hooks"
HOOK_TESTS_SOURCE = HOOKS_SOURCE / "tests"
LAYOUT_PATH = SCRIPTS_SOURCE / "framework_installer" / "layout.json"
PRE_PUSH_PATH = CHECKOUT / "templates" / "githooks" / "pre-push"
MARKDOWN_PATTERN = "*.md"
PYTHON_PATTERN = "*.py"
GATE_PATTERN = "gate_*.py"
HOOK_TESTS_INI = "pytest.ini"
#: PART 8A.2's copy list into `.kiro/hooks-bin/`, beside every `gate_*.py`.
HOOKS_BIN_NAMES: Tuple[str, ...] = (
    "hooklib.py",
    "hooks.py",
    "red_for_right_reason.py",
    "wait_for.py",
    "supervisor.py",
    "kiro_hooks.py",
    "CONTRACT_VERSION",
    "REVISION_NOTICE.md",
)
#: PART 8A.1's docs copied into `.kiro/docs/`.
DOC_NAMES: Tuple[str, ...] = ("review-contract.md", "delivery.md", "wrapper-text.md")
FIELD_REWRITES = "rewrites"
REWRITE_KIRO = "kiro"

# --- The mode script's command line (design D1, D2) -----------------------------------------------------------------
SCRIPT_NAME = "install_mode.py"
#: The checkout's script, which stands in for `<staging>`'s copy every setup call runs.
SCRIPT = SCRIPTS_SOURCE / SCRIPT_NAME
MISSING_SCRIPT = f"{SCRIPT} is not a file: the mode script of issue #177 is missing"
SCRIPTS_DIR_NAME = "scripts"
#: What the sequence places in T's `scripts/`: Part 6.2's copies, then Part 2.2 item 3's check scripts.
PLACED_SCRIPTS: Tuple[str, ...] = (
    SCRIPT_NAME,
    "framework_settings.py",
    "framework_update_check.py",
    "suite_semaphore.py",
    "run_tests.py",
    "run_checks.py",
    "ci_outage_mode.py",
    "setup_hooks.py",
)
#: T's own copy, run from T's root.
INSTALLED_SCRIPT = f"{SCRIPTS_DIR_NAME}/{SCRIPT_NAME}"
VERB_GET = "get"
VERB_SET = "set"
VERB_EXCLUDE = "exclude"
VERB_MARKER = "marker"
OPTION_MODE = "--mode"
OPTION_DISCLOSURE = "--disclosure"
OPTION_CLIENT = "--client"
OPTION_LINE = "--line"
CLIENT_KIRO = "kiro"
MODE_NO_COMMIT = "no-commit"
NOT_INSTALLED = "not-installed"
DISCLOSURE_REQUIRED = "required"
LINE_RECORDED = "recorded {mode}"
LINE_RECORDED_DISCLOSURE = "recorded disclosure {answer}"
LINE_EXCLUDED = "excluded {entry}"
LINE_WROTE = "wrote {path}"
EXIT_SUCCESS = 0

# --- The mode record (issue #177 design D2, issue #172 design C2) --------------------------------------------------
RECORD_NAME = "framework-install-mode.json"
FIELD_MODE = "mode"
FIELD_DISCLOSURE = "disclosure"

# --- The exclude entries and the framework paths (design D2, D5) ----------------------------------------------------
ANCHOR = "/"
KIRO_DIR_NAME = ".kiro"
#: The Kiro marker `marker --client kiro` writes (design D2), and the Claude one it must not write.
MARKER_PATH = f"{KIRO_DIR_NAME}/FRAMEWORK_COMMIT"
CLAUDE_MARKER_PATH = ".claude/FRAMEWORK_COMMIT"
KIRO_ENTRY = "/.kiro"
#: Step 3's first `exclude`: `/.kiro`, the three one-entry directories and the PART 3 lines the entry rule keeps.
SETUP_ENTRIES: Tuple[str, ...] = (
    KIRO_ENTRY,
    "/venv",
    "/tmp",
    "/credentials",
    "__pycache__/",
    "*.py[cod]",
    ".pytest_cache/",
    "/reports/",
)
#: Step 3's second `exclude`: each placed script on its own, so T's `scripts/` is never hidden whole.
SCRIPT_ENTRIES: Tuple[str, ...] = tuple(f"{ANCHOR}{SCRIPTS_DIR_NAME}/{name}" for name in PLACED_SCRIPTS)
#: What `marker --client kiro` excludes before it writes (design D2).
MARKER_ENTRY = "/.kiro/FRAMEWORK_COMMIT"
#: Every entry the sequence appends to T's exclude file, in the order the commands append them.
APPENDED_ENTRIES: Tuple[str, ...] = (*SETUP_ENTRIES, *SCRIPT_ENTRIES, MARKER_ENTRY)
#: What the pre-push template's `framework_paths` must name (AC-5.1): the path of every anchored, wildcard-free entry
#: the sequence wrote, its leading `/` and one trailing `/` dropped.
FRAMEWORK_PATHS: Tuple[str, ...] = (
    KIRO_DIR_NAME,
    "venv",
    "tmp",
    "credentials",
    "reports",
    *(f"{SCRIPTS_DIR_NAME}/{name}" for name in PLACED_SCRIPTS),
    ".kiro/FRAMEWORK_COMMIT",
)
PRE_PUSH_MODULE = "kiro_no_commit_e2e_pre_push"
NAME_FRAMEWORK_PATHS = "framework_paths"
NAME_LEAK_GUARD_ERROR = "LeakGuardError"
DONT_WRITE_BYTECODE = "dont_write_bytecode"

# --- The Kiro layout (PART 8A, PART 8, PART 9, Part 0.1, PART 11) ---------------------------------------------------
KIRO_AGENTS = f"{KIRO_DIR_NAME}/agents"
KIRO_PROMPTS = f"{KIRO_DIR_NAME}/prompts"
HOOKS_BIN = f"{KIRO_DIR_NAME}/hooks-bin"
HOOKS_BIN_TESTS = f"{HOOKS_BIN}/tests"
PHASES_TARGET = f"{KIRO_DIR_NAME}/specs/_workflow/phases"
DOCS_TARGET = f"{KIRO_DIR_NAME}/docs"
NATIVE_TOOLS_STEERING = f"{KIRO_DIR_NAME}/steering/native-tools-over-shell.md"
GIT_WORKFLOW_STEERING = f"{KIRO_DIR_NAME}/steering/git-workflow-shared.md"
COMMIT_HOOK = f"{KIRO_DIR_NAME}/hooks/git-commit.kiro.hook"
MCP_SETTINGS = f"{KIRO_DIR_NAME}/settings/mcp.json"
KIRO_SETTINGS = f"{KIRO_DIR_NAME}/settings.json"
#: The hook scripts E2E-5 names beside every `gate_*.py`.
REQUIRED_HOOKS_BIN: Tuple[str, ...] = ("kiro_hooks.py", "hooklib.py")
AGENT_SUFFIX = ".json"
FIELD_NAME = "name"
FIELD_PROMPT = "prompt"
FILE_PROMPT_PREFIX = "file://"
FRONT_MATTER_FENCE = "---"
INCLUSION_ALWAYS = "inclusion: always"
#: The opening of 8.37's search bullet, after which the no-commit mode writes Rule 8's bullet (design D5).
SEARCH_BULLET_OPENING = "- Search with the search tools"
CONTINUATION_INDENT = "  "
GIT_GREP = "git grep --untracked --no-exclude-standard"
#: Step A's remedy names `exclude`'s file form, its file under `tmp/` (issue #231 AC-4): an anchored entry given as an
#: argument is rewritten by Git Bash, which can be Kiro's terminal.
REMEDY_COMMAND = "python scripts/install_mode.py exclude --entries-file <file>"
REMEDY_FILE_PLACE = "tmp/"

# --- 9.5's hook, read from the prompt (PART 9's schema) -------------------------------------------------------------
HOOK_HEADING = "#### 9.5 `git-commit.kiro.hook`"
HEADING_RE = re.compile(pattern=r"^#{1,4} ", flags=re.MULTILINE)
#: One `- key: value` bullet of a hook's fields; its value runs over its indented continuation lines.
FIELD_BULLET_RE = re.compile(pattern=r"^- (?P<key>[a-z]+): (?P<value>.*?)(?=^- |\Z)", flags=re.MULTILINE | re.DOTALL)
VALUE_QUOTES = '"`'
BULLET_NAME = "name"
BULLET_TRIGGER = "trigger"
BULLET_ACTION = "action"
BULLET_PROMPT = "prompt"
HOOK_BULLETS: Tuple[str, ...] = (BULLET_NAME, BULLET_TRIGGER, BULLET_ACTION, BULLET_PROMPT)
HOOK_ENABLED = "enabled"
HOOK_NAME = "name"
HOOK_VERSION = "version"
HOOK_WHEN = "when"
HOOK_THEN = "then"
HOOK_TYPE = "type"
HOOK_PROMPT = "prompt"
HOOK_SCHEMA_VERSION = "1"
JSON_INDENT = 2

# --- The fixture's contents -----------------------------------------------------------------------------------------
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
LINE_FEED = "\n"
CARRIAGE_RETURN = "\r"
LF = b"\n"
NUL = "\0"
GITIGNORE = ".gitignore"
PYPROJECT = "pyproject.toml"
README = "README.md"
#: The files T tracks (design § Testing Strategy "The end-to-end check").
TARGET_FILES: Mapping[str, bytes] = MappingProxyType(
    {
        GITIGNORE: b"__pycache__/\n",
        PYPROJECT: b'[project]\nname = "kiro-no-commit-target"\nversion = "0.1.0"\n',
        README: b"# Target\n\nThe target's own readme.\n",
    }
)
#: The line the clone's exclude file holds before setup (AC-2.2: kept).
SEEDED_LINE = "/operator-notes.txt"
#: Part 0.1's `.kiro/settings/mcp.json`, no server configured.
MCP_SETTINGS_BYTES = b'{\n  "mcpServers": {}\n}\n'
#: PART 11's `.kiro/settings.json`: the `python.*` and `terminal.integrated.env.*` keys of its `.vscode/settings.json`.
KIRO_SETTINGS_BYTES = (
    b"{\n"
    b'  "python.defaultInterpreterPath": "${workspaceFolder}/venv/Scripts/python.exe",\n'
    b'  "python.terminal.activateEnvironment": true,\n'
    b'  "terminal.integrated.env.windows": {"PATH": "${workspaceFolder}/venv/Scripts;${env:PATH}"},\n'
    b'  "terminal.integrated.env.linux": {"PATH": "${workspaceFolder}/venv/bin:${env:PATH}"},\n'
    b'  "terminal.integrated.env.osx": {"PATH": "${workspaceFolder}/venv/bin:${env:PATH}"}\n'
    b"}\n"
)
#: The marker's one line, `<sha> <YYYY-MM-DD> <release tag>`: its sha is one repeated digit, so the secret scan
#: passes it.
MARKER_SHA = "5" * 40
MARKER_DATE = "2027-01-01"
MARKER_TAG = "v2027.01.01"
MARKER_LINE = f"{MARKER_SHA} {MARKER_DATE} {MARKER_TAG}"
MARKER_BYTES = f"{MARKER_LINE}{LINE_FEED}".encode(encoding=TEXT_ENCODING)

# --- The fixture's directories and git calls ------------------------------------------------------------------------
WORLD_DIR_NAME = "kiro-no-commit-e2e"
TARGET_NAME = "kiro-target"
NO_EXCLUDES_NAME = "no-excludes"
GIT_PROGRAM = "git"
GIT_SUCCESS = 0
COMMAND_FLAG = "-c"
#: Every git call names its directory, absolute and inside the world (`FixtureGit.attempt`).
DIRECTORY_FLAG = "-C"
GIT_DIR_NAME = ".git"
EXCLUDES_SETTING = "core.excludesFile={path}"
TRUNK = "main"
INIT: Tuple[str, ...] = ("init", "--quiet", "-b", TRUNK)
ADD_ALL: Tuple[str, ...] = ("add", "--all")
COMMIT: Tuple[str, ...] = ("commit", "--quiet", "-m")
TARGET_COMMIT = "Start the target"
COMMON_DIR: Tuple[str, ...] = ("rev-parse", "--git-common-dir")
SHOW_TOPLEVEL: Tuple[str, ...] = ("rev-parse", "--show-toplevel")
REV_PARSE_HEAD: Tuple[str, ...] = ("rev-parse", "HEAD")
LS_FILES: Tuple[str, ...] = ("ls-files", "-z", "--")
#: One line per untracked file, whatever the host's `status.showUntrackedFiles` (git-scm.com/docs/git-status).
STATUS_ALL: Tuple[str, ...] = ("status", "--porcelain", "--untracked-files=all")
#: `<source> NUL <linenum> NUL <pattern> NUL <pathname> NUL` per path read from standard input, NUL-terminated; with
#: `--non-matching` a path no pattern matches comes back with its first three fields empty
#: (git-scm.com/docs/git-check-ignore).
CHECK_IGNORE: Tuple[str, ...] = ("check-ignore", "-v", "-z", "--non-matching", "--stdin")
CHECK_IGNORE_FIELDS = 4
INFO_DIR_NAME = "info"
EXCLUDE_NAME = "exclude"

# --- The steps the sequence records ---------------------------------------------------------------------------------
STEP_GET_BEFORE = "get before set"
STEP_SET = "set --mode no-commit"
STEP_SET_DISCLOSURE = "set --mode no-commit --disclosure required"
STEP_EXCLUDE = "exclude of the setup entries"
STEP_EXCLUDE_SCRIPTS = "exclude of the placed scripts"
STEP_MARKER = "marker --client kiro --line"
STEP_GET_AFTER = "get from T's scripts/install_mode.py"
STEP_GET_DISCLOSURE = "get --disclosure from T's scripts/install_mode.py"


# --- Children and files ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    """One child process: its argv, its directory, its exit status and both streams."""

    argv: Tuple[str, ...]
    cwd: Path
    status: int
    output: str
    log: str

    def lines(self) -> List[str]:
        return self.output.splitlines()

    def described(self) -> str:
        return f"{list(self.argv)} in {self.cwd}: exit {self.status}\n--- stdout\n{self.output}\n--- stderr\n{self.log}"


def run_step(
    *,
    argv: Sequence[str],
    cwd: Path,
    stdin_text: str = update_e2e.NO_INPUT,
    timeout_seconds: float = update_e2e.CHILD_TIMEOUT_SECONDS,
) -> Step:
    """`argv` from `cwd`, `stdin_text` on its standard input, through `run_bounded` of the update check's end-to-end
    module."""
    completed = update_e2e.run_bounded(argv=list(argv), cwd=cwd, stdin_text=stdin_text, timeout_seconds=timeout_seconds)
    return Step(argv=tuple(argv), cwd=cwd, status=completed.returncode, output=completed.stdout, log=completed.stderr)


def write_bytes(*, path: Path, data: bytes) -> None:
    """Write `data` byte for byte, creating the parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=data)


def read_optional(*, path: Path) -> Optional[bytes]:
    """The bytes of the file `path`, None when it is not a file."""
    return path.read_bytes() if path.is_file() else None


def text_lines(*, data: Optional[bytes]) -> List[str]:
    """`data` split at each line feed, nothing else dropped."""
    return (data or b"").decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).split(sep=LINE_FEED)


def exclude_lines(*, data: Optional[bytes]) -> List[str]:
    """`data`'s lines as git reads an exclude file: one carriage return at a line's end dropped."""
    return [line[: -len(CARRIAGE_RETURN)] if line.endswith(CARRIAGE_RETURN) else line for line in text_lines(data=data)]


def same_file(*, path: Path, other: Path) -> bool:
    return path.is_file() and other.is_file() and path.samefile(other_path=other)


class FixtureGit:
    """Every git call of the fixture and of the oracles: named by `-C` and run from an absolute directory inside the
    world's base, with `UpdateProject.identity`'s options and an empty `core.excludesFile`, through `run_bounded`."""

    def __init__(self, *, base: Path) -> None:
        assert base.is_absolute(), f"the world's base {base} is not an absolute path"
        self.base = base
        self.options = update_e2e.UpdateProject(root=base, client=update_e2e.KIRO_CLIENT)
        self.options.no_hooks.mkdir(parents=True, exist_ok=True)
        self.no_excludes = base / NO_EXCLUDES_NAME
        write_bytes(path=self.no_excludes, data=b"")

    def inside(self, *, path: Path) -> bool:
        """`path` is absolute and is the world's base or lies under it."""
        return path.is_absolute() and (path == self.base or self.base in path.parents)

    def attempt(self, *, cwd: Path, args: Sequence[str], stdin_text: str = update_e2e.NO_INPUT) -> Step:
        """One git command, `stdin_text` on its standard input, whose failure the caller judges."""
        assert self.inside(path=cwd), f"git {' '.join(args)} would run in {cwd}, outside the world {self.base}"
        excludes = EXCLUDES_SETTING.format(path=self.no_excludes.as_posix())
        argv = [GIT_PROGRAM, DIRECTORY_FLAG, str(cwd), *self.options.identity(), COMMAND_FLAG, excludes, *args]
        return run_step(argv=argv, cwd=cwd, stdin_text=stdin_text, timeout_seconds=update_e2e.GIT_TIMEOUT_SECONDS)

    def assert_own_repository(self, *, checkout: Path) -> None:
        """`checkout` lies under the world's base, holds its own `.git` and is the top level git names there, so no
        command run in it can fall back to a repository that encloses it, such as this checkout."""
        assert self.base in checkout.parents, f"{checkout} is not under the world {self.base}"
        assert (checkout / GIT_DIR_NAME).exists(), f"{checkout} holds no {GIT_DIR_NAME} of its own"
        top = Path(self.git(cwd=checkout, args=SHOW_TOPLEVEL).strip())
        assert top.samefile(other_path=checkout), f"{checkout} is not its own repository's top level; git names {top}"

    def git(self, *, cwd: Path, args: Sequence[str]) -> str:
        """One git command; a failure is an assertion that names it."""
        step = self.attempt(cwd=cwd, args=args)
        assert step.status == GIT_SUCCESS, f"git {' '.join(args)} failed; {step.described()}"
        return step.output

    def common_dir(self, *, cwd: Path) -> Path:
        """What `git rev-parse --git-common-dir` names for `cwd`, resolved; a relative answer is relative to `cwd`."""
        return (cwd / self.git(cwd=cwd, args=COMMON_DIR).strip()).resolve()


# --- The target -----------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Repository:
    """The target T: its checkout and its git common directory."""

    root: Path
    common: Path

    @property
    def exclude_file(self) -> Path:
        """The clone's exclude file, which git reads for every worktree of the clone."""
        return self.common / INFO_DIR_NAME / EXCLUDE_NAME

    @property
    def record_file(self) -> Path:
        return self.common / RECORD_NAME


def seed_exclude(*, path: Path) -> None:
    """`SEEDED_LINE` appended to the exclude file `path` (created where absent), the file ending in a line feed."""
    prior = read_optional(path=path) or b""
    if prior and not prior.endswith(LF):
        prior += LF
    write_bytes(path=path, data=prior + SEEDED_LINE.encode(encoding=TEXT_ENCODING) + LF)


def build_repository(*, git: FixtureGit, root: Path) -> Repository:
    """`TARGET_FILES` committed once in a new repository under `root`, its exclude file seeded. No file is written and
    no add or commit runs before the new repository is proved its own (`FixtureGit.assert_own_repository`)."""
    checkout = root / TARGET_NAME
    git.git(cwd=root, args=[*INIT, checkout.as_posix()])
    git.assert_own_repository(checkout=checkout)
    for relative, data in TARGET_FILES.items():
        write_bytes(path=checkout / relative, data=data)
    git.git(cwd=checkout, args=ADD_ALL)
    git.git(cwd=checkout, args=[*COMMIT, TARGET_COMMIT])
    common = git.common_dir(cwd=checkout)
    assert git.inside(path=common), f"{checkout} names the git common directory {common}, outside the world"
    seed_exclude(path=common / INFO_DIR_NAME / EXCLUDE_NAME)
    return Repository(root=checkout, common=common)


@dataclass(frozen=True)
class TargetState:
    """What T holds at one moment: HEAD, the tracked list, every tracked file's bytes, the full status and the exclude
    file's bytes."""

    head: str
    listing: Tuple[str, ...]
    tracked: Dict[str, Optional[bytes]]
    status: str
    exclude: Optional[bytes]


def state_of(*, git: FixtureGit, repository: Repository) -> TargetState:
    root = repository.root
    listing = tuple(name for name in git.git(cwd=root, args=LS_FILES).split(sep=NUL) if name)
    return TargetState(
        head=git.git(cwd=root, args=REV_PARSE_HEAD).strip(),
        listing=listing,
        tracked={name: read_optional(path=root / name) for name in listing},
        status=git.git(cwd=root, args=STATUS_ALL),
        exclude=read_optional(path=repository.exclude_file),
    )


# --- The texts the sequence installs --------------------------------------------------------------------------------


def agent_sources() -> List[Path]:
    """PART 8A.1's agent configs and their prompt bodies."""
    return sorted(path for path in KIRO_AGENTS_SOURCE.iterdir() if path.is_file())


def prompt_sources() -> List[Path]:
    return sorted(KIRO_PROMPTS_SOURCE.glob(MARKDOWN_PATTERN))


def gate_sources() -> List[Path]:
    return sorted(HOOKS_SOURCE.glob(GATE_PATTERN))


def hooks_bin_sources() -> List[Path]:
    """PART 8A.2's copy list into `.kiro/hooks-bin/`."""
    return [*(HOOKS_SOURCE / name for name in HOOKS_BIN_NAMES), *gate_sources()]


def hook_test_sources() -> List[Path]:
    """PART 8A.2's copies into `.kiro/hooks-bin/tests/`."""
    return [*sorted(HOOK_TESTS_SOURCE.glob(PYTHON_PATTERN)), HOOK_TESTS_SOURCE / HOOK_TESTS_INI]


def phase_sources() -> List[Path]:
    return sorted(PHASES_SOURCE.glob(MARKDOWN_PATTERN))


def doc_sources() -> List[Path]:
    return [DOCS_SOURCE / name for name in DOC_NAMES]


def kiro_rewrites() -> Tuple[Tuple[str, str], ...]:
    """The `kiro` rewrites of `framework_installer/layout.json`, each `(old, new)` pair in its order."""
    document = json.loads(s=LAYOUT_PATH.read_text(encoding=TEXT_ENCODING))
    return tuple((str(old), str(new)) for old, new in document[FIELD_REWRITES][REWRITE_KIRO])


def rewritten(*, data: bytes, rewrites: Sequence[Tuple[str, str]]) -> bytes:
    """`data` with each rewrite applied in turn to every occurrence, as PART 8A.1's `sed` applies its commands."""
    text = data.decode(encoding=TEXT_ENCODING)
    for old, new in rewrites:
        text = text.replace(old, new)
    return text.encode(encoding=TEXT_ENCODING)


def with_search_bullet(*, block: str, bullet: str) -> str:
    """8.37's `block` with Rule 8's `bullet` right after its one search bullet and that bullet's indented lines."""
    lines = block.splitlines(keepends=True)
    found = [index for index, line in enumerate(lines) if line.startswith(SEARCH_BULLET_OPENING)]
    assert len(found) == 1, f"8.37's block holds {len(found)} lines opening with {SEARCH_BULLET_OPENING!r}, not one"
    end = found[0] + 1
    while end < len(lines) and lines[end].startswith(CONTINUATION_INDENT):
        end += 1
    ended = bullet if bullet.endswith(LINE_FEED) else f"{bullet}{LINE_FEED}"
    return "".join([*lines[:end], ended, *lines[end:]])


def with_step_a_remedy(*, block: str, paragraph: str, remedy: str) -> str:
    """9.4's `block` with Step A's `paragraph` replaced by Rule 8's `remedy`, its trailing line feed dropped."""
    assert block.count(paragraph) == 1, f"9.4's block holds Step A's paragraph {block.count(paragraph)} times, not once"
    return block.replace(paragraph, remedy.rstrip(LINE_FEED))


def hook_fields(*, prompt: str) -> Dict[str, str]:
    """The `- key: value` bullets of 9.5 in the prompt text `prompt`, each value folded, its quotes dropped."""
    assert prompt.count(HOOK_HEADING) == 1, f"{SETUP_KIRO} holds {HOOK_HEADING!r} {prompt.count(HOOK_HEADING)} times"
    body = prompt[prompt.index(HOOK_HEADING) + len(HOOK_HEADING) :]
    end = HEADING_RE.search(string=body)
    section = body[: end.start()] if end is not None else body
    return {
        match.group("key"): " ".join(match.group("value").split()).strip(VALUE_QUOTES)
        for match in FIELD_BULLET_RE.finditer(string=section)
    }


def commit_hook_bytes() -> bytes:
    """9.5's `git-commit.kiro.hook` as PART 9's schema writes it: enabled, its name, version 1, its trigger and its
    action with its prompt."""
    fields = hook_fields(prompt=SETUP_KIRO.read_text(encoding=TEXT_ENCODING))
    missing = [key for key in HOOK_BULLETS if key not in fields]
    assert not missing, f"9.5 of {SETUP_KIRO} gives no {missing}: {fields}"
    document = {
        HOOK_ENABLED: True,
        HOOK_NAME: fields[BULLET_NAME],
        HOOK_VERSION: HOOK_SCHEMA_VERSION,
        HOOK_WHEN: {HOOK_TYPE: fields[BULLET_TRIGGER]},
        HOOK_THEN: {HOOK_TYPE: fields[BULLET_ACTION], HOOK_PROMPT: fields[BULLET_PROMPT]},
    }
    return (json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED).encode(encoding=TEXT_ENCODING)


# --- The world and the sequence -------------------------------------------------------------------------------------


@dataclass
class World:
    """The built world: its root, T, each step's outcome, T's state before and after the sequence, the paths the
    fixture wrote in T, the `check-ignore` call, the marker's `ls-files` output, and the assertions that stopped a part
    of the sequence."""

    root: Path
    target: Repository
    steps: Dict[str, Step] = field(default_factory=dict)
    before: Optional[TargetState] = None
    after: Optional[TargetState] = None
    written: List[str] = field(default_factory=list)
    ignored: Optional[Step] = None
    marker_listing: Optional[str] = None
    problems: List[str] = field(default_factory=list)


def written_paths(*, world: World) -> Tuple[str, ...]:
    """Every path the sequence wrote in T: the fixture's, then the marker, each once."""
    return tuple(dict.fromkeys([*world.written, MARKER_PATH]))


class NoCommitSequence:
    """The design's sequence on T, recorded in the `World`. A failed fixture step stops its part, is recorded as a
    problem, and the later parts still run; a child's exit status is recorded, never raised."""

    def __init__(self, *, world: World, git: FixtureGit) -> None:
        self.world = world
        self.git = git

    def run_all(self) -> None:
        parts = (
            self.read_before,
            self.set_the_mode,
            self.exclude,
            self.place_scripts,
            self.place_kiro_trees,
            self.place_steering,
            self.place_own_files,
            self.write_marker,
            self.read_the_mode,
            self.read_after,
        )
        for part in parts:
            try:
                part()
            except AssertionError as error:
                self.world.problems.append(f"{part.__name__}: {error}")

    def mode_script(self, *, key: str, arguments: Sequence[str], script: Optional[str] = None) -> None:
        """`python <script> <arguments>` from T's root, recorded under `key`; `script`, the checkout's by default, must
        be a file there."""
        cwd = self.world.target.root
        path = script or str(SCRIPT)
        assert (cwd / path).is_file(), f"{cwd / path} is not a file, so {key} cannot run"
        self.world.steps[key] = run_step(argv=(sys.executable, path, *arguments), cwd=cwd)

    def place(self, *, relative: str, data: bytes) -> None:
        """`data` written at `relative` under T's root, and `relative` recorded as written."""
        path = self.world.target.root / relative
        assert self.world.target.root in path.parents, f"{path} is not under T {self.world.target.root}"
        write_bytes(path=path, data=data)
        self.world.written.append(relative)

    def copy_each(
        self, *, sources: Sequence[Path], target: str, rewrites: Optional[Sequence[Tuple[str, str]]] = None
    ) -> None:
        """Each file of `sources` copied into T's `target` under its own name, rewritten where `rewrites` is given."""
        assert sources, f"nothing to copy into {target}"
        for source in sources:
            assert source.is_file(), f"{source} is not a file, so it cannot be copied into {target}"
            data = source.read_bytes()
            if rewrites is not None:
                data = rewritten(data=data, rewrites=rewrites)
            self.place(relative=f"{target}/{source.name}", data=data)

    def read_before(self) -> None:
        self.world.before = state_of(git=self.git, repository=self.world.target)

    def set_the_mode(self) -> None:
        self.mode_script(key=STEP_GET_BEFORE, arguments=(VERB_GET,))
        self.mode_script(key=STEP_SET, arguments=(VERB_SET, OPTION_MODE, MODE_NO_COMMIT))
        disclosure = (VERB_SET, OPTION_MODE, MODE_NO_COMMIT, OPTION_DISCLOSURE, DISCLOSURE_REQUIRED)
        self.mode_script(key=STEP_SET_DISCLOSURE, arguments=disclosure)

    def exclude(self) -> None:
        self.mode_script(key=STEP_EXCLUDE, arguments=(VERB_EXCLUDE, *SETUP_ENTRIES))
        self.mode_script(key=STEP_EXCLUDE_SCRIPTS, arguments=(VERB_EXCLUDE, *SCRIPT_ENTRIES))

    def place_scripts(self) -> None:
        self.copy_each(sources=[SCRIPTS_SOURCE / name for name in PLACED_SCRIPTS], target=SCRIPTS_DIR_NAME)

    def place_kiro_trees(self) -> None:
        """PART 8A's copies: the agents, the prompts, the hook scripts and their tests, the phases and the docs."""
        self.copy_each(sources=agent_sources(), target=KIRO_AGENTS)
        self.copy_each(sources=prompt_sources(), target=KIRO_PROMPTS)
        self.copy_each(sources=hooks_bin_sources(), target=HOOKS_BIN)
        self.copy_each(sources=hook_test_sources(), target=HOOKS_BIN_TESTS)
        rewrites = kiro_rewrites()
        self.copy_each(sources=phase_sources(), target=PHASES_TARGET, rewrites=rewrites)
        self.copy_each(sources=doc_sources(), target=DOCS_TARGET, rewrites=rewrites)

    def place_steering(self) -> None:
        """8.37's and 9.4's files as the no-commit mode writes them (design D5, R18 and R20)."""
        native = with_search_bullet(block=kiro_texts.part_8_37_block(), bullet=kiro_texts.rule_8_search_bullet())
        self.place(relative=NATIVE_TOOLS_STEERING, data=native.encode(encoding=TEXT_ENCODING))
        block = kiro_texts.part_9_4_block()
        shared = with_step_a_remedy(
            block=block, paragraph=kiro_texts.step_a_paragraph(block=block), remedy=kiro_texts.rule_8_step_a_remedy()
        )
        self.place(relative=GIT_WORKFLOW_STEERING, data=shared.encode(encoding=TEXT_ENCODING))

    def place_own_files(self) -> None:
        self.place(relative=COMMIT_HOOK, data=commit_hook_bytes())
        self.place(relative=MCP_SETTINGS, data=MCP_SETTINGS_BYTES)
        self.place(relative=KIRO_SETTINGS, data=KIRO_SETTINGS_BYTES)

    def write_marker(self) -> None:
        arguments = (VERB_MARKER, OPTION_CLIENT, CLIENT_KIRO, OPTION_LINE, MARKER_LINE)
        self.mode_script(key=STEP_MARKER, arguments=arguments)

    def read_the_mode(self) -> None:
        self.mode_script(key=STEP_GET_AFTER, arguments=(VERB_GET,), script=INSTALLED_SCRIPT)
        self.mode_script(key=STEP_GET_DISCLOSURE, arguments=(VERB_GET, OPTION_DISCLOSURE), script=INSTALLED_SCRIPT)

    def read_after(self) -> None:
        world = self.world
        root = world.target.root
        world.after = state_of(git=self.git, repository=world.target)
        stdin_text = "".join(f"{path}{NUL}" for path in written_paths(world=world))
        world.ignored = self.git.attempt(cwd=root, args=CHECK_IGNORE, stdin_text=stdin_text)
        world.marker_listing = self.git.git(cwd=root, args=[*LS_FILES, MARKER_PATH])


def build_world(*, root: Path) -> World:
    """T under `root` (resolved, so every git argument is absolute), then the sequence."""
    assert shutil.which(cmd=GIT_PROGRAM) is not None, update_e2e.GIT_MISSING
    root = root.resolve()
    git = FixtureGit(base=root)
    world = World(root=root, target=build_repository(git=git, root=root))
    NoCommitSequence(world=world, git=git).run_all()
    return world


class LazyWorld:
    """The module's one `World`, built by the first test that asks for it, so a failure of the build fails that test
    on its own assertion; a later test gets the same failure without building again."""

    def __init__(self, *, factory: pytest.TempPathFactory) -> None:
        self.factory = factory
        self.built: Optional[World] = None
        self.failure: Optional[str] = None

    def result(self) -> World:
        if self.failure is not None:
            raise AssertionError(f"the end-to-end world could not be built: {self.failure}")
        if self.built is None:
            try:
                self.built = build_world(root=self.factory.mktemp(basename=WORLD_DIR_NAME))
            except Exception as error:
                self.failure = f"{type(error).__name__}: {error}"
                raise
        return self.built


@pytest.fixture(scope="module")
def world(tmp_path_factory: pytest.TempPathFactory) -> LazyWorld:
    """The module's world, built on first use inside a test body."""
    return LazyWorld(factory=tmp_path_factory)


def assert_script_present() -> None:
    assert SCRIPT.is_file(), MISSING_SCRIPT


# --- Reading the record ---------------------------------------------------------------------------------------------


def report(*, failures: Sequence[str]) -> str:
    return LINE_FEED.join(failures)


def stopped(*, world: World) -> str:
    return f"; the sequence stopped: {'; '.join(world.problems)}" if world.problems else ""


def exit_failures(*, world: World, key: str) -> List[str]:
    step = world.steps.get(key)
    if step is None:
        return [f"{key} is not recorded{stopped(world=world)}"]
    return [] if step.status == EXIT_SUCCESS else [f"{key} exits {step.status}, not {EXIT_SUCCESS}: {step.described()}"]


def lines_failures(*, world: World, key: str, lines: Sequence[str]) -> List[str]:
    """`key` exited 0 and printed exactly `lines` on standard output."""
    failures = exit_failures(world=world, key=key)
    step = world.steps.get(key)
    if step is not None and step.lines() != list(lines):
        failures.append(f"{key} prints {step.lines()}, not {list(lines)}: {step.described()}")
    return failures


def confirmation_failures(*, world: World, key: str, line: str) -> List[str]:
    """`key` exited 0 and printed its confirmation `line` among its lines."""
    failures = exit_failures(world=world, key=key)
    step = world.steps.get(key)
    if step is not None and line not in step.lines():
        failures.append(f"{key} does not print {line!r}: {step.described()}")
    return failures


def states_of(*, world: World) -> Tuple[Optional[Tuple[TargetState, TargetState]], List[str]]:
    """T's states before and after the sequence and no failure, or None and the failure that they are missing."""
    if world.before is None or world.after is None:
        return None, [f"T's state before and after the sequence is not recorded{stopped(world=world)}"]
    return (world.before, world.after), []


def ignore_sources(*, world: World) -> Tuple[Dict[str, str], List[str]]:
    """Each path of the `check-ignore` call and the source of the pattern that matched it (empty where none did), or
    the failure that the call did not answer."""
    step = world.ignored
    if step is None:
        return {}, [f"git check-ignore is not recorded{stopped(world=world)}"]
    if step.status != GIT_SUCCESS:
        return {}, [f"git check-ignore exits {step.status}, not {GIT_SUCCESS}: {step.described()}"]
    fields = step.output.split(sep=NUL)
    if fields and not fields[-1]:
        fields.pop()
    if len(fields) % CHECK_IGNORE_FIELDS:
        return {}, [f"git check-ignore printed {len(fields)} fields, not records of {CHECK_IGNORE_FIELDS}: {fields}"]
    records = [fields[start : start + CHECK_IGNORE_FIELDS] for start in range(0, len(fields), CHECK_IGNORE_FIELDS)]
    return {record[-1]: record[0] for record in records}, []


def ignore_source_failures(*, world: World, paths: Sequence[str]) -> List[str]:
    """For each of `paths`, the `check-ignore` source, resolved against T's root, is the clone's exclude file
    (git-scm.com/docs/git-check-ignore, `<source>`)."""
    sources, failures = ignore_sources(world=world)
    if failures:
        return failures
    exclude = world.target.exclude_file
    for path in paths:
        source = sources.get(path)
        if not source:
            failures.append(f"{path} is not ignored: no pattern of the clone's exclude file {exclude} matches it")
        elif not same_file(path=world.target.root / source, other=exclude):
            failures.append(f"{path} is ignored by {source}, not by the clone's exclude file {exclude}")
    return failures


# --- E2E-1, AC-2.1: no tracked file changed, no commit, the status empty -------------------------------------------


def clean_tree_failures(*, world: World) -> List[str]:
    """T's status printed nothing before the sequence and prints nothing after it; the tracked list and every tracked
    file's bytes are as before; HEAD did not move."""
    states, failures = states_of(world=world)
    if states is None:
        return failures
    before, after = states
    if before.status:
        failures.append(f"T's status prints {before.status!r} before the sequence: the fixture is not clean")
    if after.status:
        failures.append(f"git status --porcelain --untracked-files=all prints {after.status!r} after the sequence")
    if after.listing != before.listing:
        failures.append(f"git ls-files lists {list(after.listing)} after the sequence, {list(before.listing)} before")
    changed = sorted(path for path in before.tracked if before.tracked[path] != after.tracked.get(path))
    if changed:
        failures.append(f"the tracked files {changed} changed")
    if after.head != before.head:
        failures.append(f"HEAD moved from {before.head} to {after.head}: the sequence created a commit")
    return failures


def test_the_kiro_no_commit_install_leaves_the_tree_as_it_was(world: LazyWorld) -> None:
    """E2E-1, AC-2.1: the sequence ran to its end; T's `git status --porcelain --untracked-files=all` printed nothing
    before it and prints nothing after it; `HEAD`, `git ls-files` and every tracked file's bytes are as before."""
    assert_script_present()
    built = world.result()
    failures = [f"the sequence stopped: {problem}" for problem in built.problems]
    failures.extend(clean_tree_failures(world=built))
    assert failures == [], report(failures=failures)


# --- E2E-2, AC-2.2: every written path excluded by the clone's exclude file ----------------------------------------


def appended_entries(*, before: Optional[bytes]) -> List[str]:
    """The entries of `APPENDED_ENTRIES` the exclude file `before` does not hold as a whole line."""
    held = exclude_lines(data=before)
    return [entry for entry in APPENDED_ENTRIES if entry not in held]


def exclude_file_failures(*, world: World) -> List[str]:
    """The seeded line is still a line of T's exclude file, which holds its prior bytes and then each appended entry
    once, in the order given, each ending in a line feed (the prior bytes end in one)."""
    states, failures = states_of(world=world)
    if states is None:
        return failures
    before, after = states
    path = world.target.exclude_file
    if SEEDED_LINE not in exclude_lines(data=after.exclude):
        failures.append(f"the seeded line {SEEDED_LINE!r} is gone from {path}: {after.exclude!r}")
    added = appended_entries(before=before.exclude)
    expected = (before.exclude or b"") + b"".join(
        f"{entry}{LINE_FEED}".encode(encoding=TEXT_ENCODING) for entry in added
    )
    if after.exclude != expected:
        failures.append(f"{path} holds {after.exclude!r}, not its prior bytes then each entry once: {expected!r}")
    return failures


def excluded_lines(*, entries: Sequence[str], added: Sequence[str]) -> List[str]:
    """What `exclude` of `entries` prints: `excluded <entry>` for each entry it appends, in order."""
    return [LINE_EXCLUDED.format(entry=entry) for entry in entries if entry in added]


def test_every_written_path_is_excluded_by_the_clone_exclude_file(world: LazyWorld) -> None:
    """E2E-2, AC-2.2: each `exclude` exits 0 printing `excluded <entry>` for each of its entries, in order; T's exclude
    file keeps the seeded line and every byte it held, then holds each entry of `APPENDED_ENTRIES` once,
    `/.kiro/FRAMEWORK_COMMIT` (which `marker --client kiro` appends) last; every path the sequence wrote exists; and the
    one `git check-ignore -v -z --non-matching --stdin` call names the clone's exclude file as the source of each."""
    assert_script_present()
    built = world.result()
    added = appended_entries(before=built.before.exclude if built.before is not None else None)
    failures = lines_failures(world=built, key=STEP_EXCLUDE, lines=excluded_lines(entries=SETUP_ENTRIES, added=added))
    scripts = excluded_lines(entries=SCRIPT_ENTRIES, added=added)
    failures.extend(lines_failures(world=built, key=STEP_EXCLUDE_SCRIPTS, lines=scripts))
    failures.extend(exclude_file_failures(world=built))
    paths = written_paths(world=built)
    absent = [path for path in paths if not (built.target.root / path).is_file()]
    if absent:
        failures.append(f"the sequence did not write {absent} in {built.target.root}{stopped(world=built)}")
    failures.extend(ignore_source_failures(world=built, paths=paths))
    assert failures == [], report(failures=failures)


# --- E2E-3, AC-3.1: the Kiro marker untracked and excluded ----------------------------------------------------------


def test_the_kiro_marker_is_written_untracked_and_excluded(world: LazyWorld) -> None:
    """E2E-3, AC-3.1: `marker --client kiro --line` exits 0 printing `wrote .kiro/FRAMEWORK_COMMIT`; T's
    `.kiro/FRAMEWORK_COMMIT` holds the line and a line feed; `git ls-files` does not list it; its `check-ignore` source
    is the clone's exclude file; and no `.claude/FRAMEWORK_COMMIT` exists."""
    assert_script_present()
    built = world.result()
    failures = confirmation_failures(world=built, key=STEP_MARKER, line=LINE_WROTE.format(path=MARKER_PATH))
    marker = built.target.root / MARKER_PATH
    data = read_optional(path=marker)
    if data != MARKER_BYTES:
        failures.append(f"{marker} holds {data!r}, not {MARKER_BYTES!r}")
    if built.marker_listing is None:
        failures.append(f"git ls-files -- {MARKER_PATH} is not recorded{stopped(world=built)}")
    elif built.marker_listing:
        failures.append(f"git ls-files lists the marker: {built.marker_listing!r}")
    failures.extend(ignore_source_failures(world=built, paths=(MARKER_PATH,)))
    claude_marker = built.target.root / CLAUDE_MARKER_PATH
    if claude_marker.exists():
        failures.append(f"{claude_marker} exists: the Kiro marker step wrote the Claude marker")
    assert failures == [], report(failures=failures)


# --- E2E-4, AC-5.1: the leak guard names every anchored path --------------------------------------------------------


def load_pre_push(*, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """`templates/githooks/pre-push`, loaded in process with `SourceFileLoader` (it has no `.py` suffix) under a module
    name of its own that `sys.modules` holds until `monkeypatch` is undone, `sys.dont_write_bytecode` set, as
    `test/test_git_hooks.py` `load_program` loads the hook program."""
    assert PRE_PUSH_PATH.is_file(), f"{PRE_PUSH_PATH} is not a file: the pre-push hook of issue #176"
    loader = importlib.machinery.SourceFileLoader(fullname=PRE_PUSH_MODULE, path=str(PRE_PUSH_PATH))
    spec = importlib.util.spec_from_loader(name=PRE_PUSH_MODULE, loader=loader)
    assert spec is not None, f"{PRE_PUSH_PATH} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setattr(target=sys, name=DONT_WRITE_BYTECODE, value=True)
    monkeypatch.setitem(dic=sys.modules, name=PRE_PUSH_MODULE, value=module)
    loader.exec_module(module=module)
    missing = [name for name in (NAME_FRAMEWORK_PATHS, NAME_LEAK_GUARD_ERROR) if not hasattr(module, name)]
    assert not missing, f"{PRE_PUSH_PATH} defines no {missing} (issue #176, the leak guard)"
    return module


def leak_guard_failures(*, monkeypatch: pytest.MonkeyPatch, exclude: Path) -> List[str]:
    """`framework_paths(exclude=exclude)` of the pre-push template answers and names every path of
    `FRAMEWORK_PATHS`."""
    module = load_pre_push(monkeypatch=monkeypatch)
    refusal = getattr(module, NAME_LEAK_GUARD_ERROR)
    try:
        named = tuple(getattr(module, NAME_FRAMEWORK_PATHS)(exclude=exclude))
    except refusal as error:
        return [f"framework_paths refuses {exclude}: {error}"]
    missing = [path for path in FRAMEWORK_PATHS if path not in named]
    return [f"framework_paths names {list(named)}, which lacks {missing}"] if missing else []


def test_the_leak_guard_names_kiro_and_every_anchored_path(world: LazyWorld, monkeypatch: pytest.MonkeyPatch) -> None:
    """E2E-4, AC-5.1: T's exclude file holds the whole line `/.kiro`, and `framework_paths` of
    `templates/githooks/pre-push` names `.kiro` and the path of every anchored, wildcard-free entry the sequence wrote,
    `.kiro/FRAMEWORK_COMMIT` among them."""
    assert_script_present()
    built = world.result()
    exclude = built.target.exclude_file
    failures = []
    if KIRO_ENTRY not in exclude_lines(data=read_optional(path=exclude)):
        failures.append(f"{exclude} holds no whole line {KIRO_ENTRY!r}{stopped(world=built)}")
    failures.extend(leak_guard_failures(monkeypatch=monkeypatch, exclude=exclude))
    assert failures == [], report(failures=failures)


# --- E2E-5, AC-4.1, AC-4.2: the Kiro layout in place ----------------------------------------------------------------


def agent_config_failures(*, path: Path) -> List[str]:
    """The agent config `path` parses as a JSON object, its `name` is its stem, and a `file://<x>.md` prompt names a
    file beside it (PART 8A.1)."""
    try:
        document = json.loads(s=path.read_text(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{path} is not UTF-8 JSON: {error}"]
    if not isinstance(document, dict):
        return [f"{path} holds {type(document).__name__}, not a JSON object"]
    failures = []
    if document.get(FIELD_NAME) != path.stem:
        failures.append(f"{path} names the agent {document.get(FIELD_NAME)!r}, not its stem {path.stem!r}")
    prompt = document.get(FIELD_PROMPT)
    if isinstance(prompt, str) and prompt.startswith(FILE_PROMPT_PREFIX):
        body = path.parent / prompt[len(FILE_PROMPT_PREFIX) :]
        if not body.is_file():
            failures.append(f"{path} names the prompt {prompt!r}, and {body} is not beside it")
    return failures


def agents_failures(*, root: Path) -> List[str]:
    """Every file of `clients/kiro/agents/` is under T's `.kiro/agents/`, each config valid."""
    failures = []
    for source in agent_sources():
        installed = root / KIRO_AGENTS / source.name
        if not installed.is_file():
            failures.append(f"{installed} is not installed")
        elif source.suffix == AGENT_SUFFIX:
            failures.extend(agent_config_failures(path=installed))
    return failures


def layout_paths() -> List[str]:
    """The prompts, the hook scripts E2E-5 names, every gate, the phases and the docs, each under T's `.kiro/`."""
    return [
        *(f"{KIRO_PROMPTS}/{source.name}" for source in prompt_sources()),
        *(f"{HOOKS_BIN}/{name}" for name in REQUIRED_HOOKS_BIN),
        *(f"{HOOKS_BIN}/{source.name}" for source in gate_sources()),
        *(f"{PHASES_TARGET}/{source.name}" for source in phase_sources()),
        *(f"{DOCS_TARGET}/{source.name}" for source in doc_sources()),
    ]


def front_matter(*, text: str) -> Optional[List[str]]:
    """The lines of the front matter `text` opens with, or None where it opens with none."""
    lines = text.split(sep=LINE_FEED)
    if not lines or lines[0] != FRONT_MATTER_FENCE or FRONT_MATTER_FENCE not in lines[1:]:
        return None
    return lines[1 : lines.index(FRONT_MATTER_FENCE, 1)]


def steering_failures(*, root: Path) -> List[str]:
    """Both steering files open with front matter; 8.37's is `inclusion: always` and holds Rule 8's `git grep`; 9.4's
    holds the remedy's command in its file form and names `tmp/`, where its file goes (issue #231 AC-4)."""
    failures = []
    holding = ((NATIVE_TOOLS_STEERING, (GIT_GREP,)), (GIT_WORKFLOW_STEERING, (REMEDY_COMMAND, REMEDY_FILE_PLACE)))
    for relative, phrases in holding:
        data = read_optional(path=root / relative)
        text = (data or b"").decode(encoding=TEXT_ENCODING, errors=DECODE_ERRORS)
        matter = front_matter(text=text)
        missing = [phrase for phrase in phrases if phrase not in text]
        if data is None or matter is None:
            failures.append(f"{root / relative} is not written or opens with no front matter: {data!r}")
        elif missing:
            failures.append(f"{root / relative} does not hold {missing}")
        if relative == NATIVE_TOOLS_STEERING and INCLUSION_ALWAYS not in (matter or []):
            failures.append(f"{root / relative}'s front matter {matter} is not {INCLUSION_ALWAYS!r}")
    return failures


def test_the_kiro_layout_is_in_place(world: LazyWorld) -> None:
    """E2E-5, AC-4.1, AC-4.2: each agent config of `clients/kiro/agents/` under `.kiro/agents/` parses, its `name` is
    its stem and each `file://` prompt lies beside it; each prompt of `clients/kiro/prompts/`, `kiro_hooks.py`,
    `hooklib.py`, every `gate_*.py` of `src/hooks/`, each phase file and each doc are in place; both steering files
    open with front matter, 8.37's `inclusion: always` and holding `git grep --untracked --no-exclude-standard`, 9.4's
    holding Step A's remedy in its file form, its file under `tmp/` (issue #231 AC-4)."""
    assert_script_present()
    built = world.result()
    root = built.target.root
    failures = agents_failures(root=root)
    absent = [relative for relative in layout_paths() if not (root / relative).is_file()]
    if absent:
        failures.append(f"the sequence did not place {absent} in {root}{stopped(world=built)}")
    failures.extend(steering_failures(root=root))
    assert failures == [], report(failures=failures)


# --- E2E-6, AC-1.2, AC-2.7, AC-6.2: the record and `get` ------------------------------------------------------------


def record_failures(*, repository: Repository) -> List[str]:
    """The record lies in T's git common directory and is one JSON object whose `mode` is `no-commit` and whose
    `disclosure` is `required`."""
    path = repository.record_file
    data = read_optional(path=path)
    if data is None:
        return [f"{path} is not written: set recorded no mode in the git common directory"]
    try:
        document = json.loads(s=data.decode(encoding=TEXT_ENCODING))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"{path} is not UTF-8 JSON: {error}"]
    expected = {FIELD_MODE: MODE_NO_COMMIT, FIELD_DISCLOSURE: DISCLOSURE_REQUIRED}
    if not isinstance(document, dict) or any(document.get(name) != value for name, value in expected.items()):
        return [f"{path} holds {document!r}, not an object holding {expected}"]
    return []


def test_the_record_holds_no_commit_and_the_disclosure(world: LazyWorld) -> None:
    """E2E-6, AC-1.2, AC-2.7, AC-6.2: `get` prints `not-installed` before `set`; `set --mode no-commit` prints
    `recorded no-commit` and `set --mode no-commit --disclosure required` adds `recorded disclosure required`; the
    record in T's git common directory holds both; `get` and `get --disclosure` from the copied
    `scripts/install_mode.py` print `no-commit` and `required`."""
    assert_script_present()
    built = world.result()
    recorded = LINE_RECORDED.format(mode=MODE_NO_COMMIT)
    expected = (
        (STEP_GET_BEFORE, (NOT_INSTALLED,)),
        (STEP_SET, (recorded,)),
        (STEP_SET_DISCLOSURE, (recorded, LINE_RECORDED_DISCLOSURE.format(answer=DISCLOSURE_REQUIRED))),
        (STEP_GET_AFTER, (MODE_NO_COMMIT,)),
        (STEP_GET_DISCLOSURE, (DISCLOSURE_REQUIRED,)),
    )
    failures = [problem for key, lines in expected for problem in lines_failures(world=built, key=key, lines=lines)]
    failures.extend(record_failures(repository=built.target))
    assert failures == [], report(failures=failures)
