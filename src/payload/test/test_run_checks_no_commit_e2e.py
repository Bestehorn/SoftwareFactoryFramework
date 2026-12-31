"""End-to-end check of the no-commit mode of ``run_checks.py`` and ``run_tests.py`` (issue #180; design § Test plan,
End-to-end).

1. The target: a git repository that commits, once, a ``pyproject.toml`` whose ``[tool.ruff]`` sets a line length of 80,
   below the framework's 120, and turns fixes on, whose ``[tool.ruff.lint]`` selects ``E501`` and ``F401`` only and
   whose ``[tool.pytest.ini_options]`` sets ``testpaths = ["test"]``; ``src/app/mod.py``, holding a comment line longer
   than the target's line length and shorter than the framework's, an unused import and two imports out of isort order;
   ``test/test_app.py``, a passing test; ``config/app.ini``, holding one keyword line, a secret only ``KeywordDetector``
   finds, whose ``verify`` is ``BasePlugin.verify`` and sends no request; and a ``.secrets.baseline`` in today's shape
   recording that secret as audited and naming the detect-secrets version 1.1.0, from which on no module of
   ``detect_secrets/core/upgrades/`` rewrites it, below the installed version, so the hook rewrites the copy it is given
   and exits 3. The entry's ``hashed_secret`` is computed here with ``hashlib.sha1``, as ``PotentialSecret.hash_secret``
   computes it.
2. The hidden install: copies of ``run_checks.py``, ``run_tests.py``, ``install_mode.py``, ``framework_settings.py``,
   ``framework_update_check.py`` and ``suite_semaphore.py`` from ``src/payload/scripts/`` in ``scripts/``;
   ``scripts/seeded_framework.py``, whose one line longer than the framework's line length is its one finding; and
   ``test/test_hidden_framework.py``, a framework test that fails when it runs. ``install_mode.py exclude`` writes an
   anchored entry for each, ``/reports/``, ``__pycache__/``, ``.ruff_cache/``, ``.mypy_cache/`` and ``.pytest_cache/``;
   ``install_mode.py set --mode no-commit`` writes the record; ``git status --porcelain --untracked-files=all`` then
   prints nothing.
3. The runs, from the target's root: ``run_checks.py --group lint --group types --group security --group tests``, its
   standard error merged into its standard output, then ``run_tests.py --coverage --print-command``.
4. The assertions, in the design's order. Every path assertion reads only the tools' own lines of one check, the lines
   between its ``--- RUN`` line and its verdict line, never a ``--- RUN`` line or the ``=== FAILED CHECKS`` block,
   after each ``\\`` is replaced by ``/`` and a leading ``./`` is removed from a path.

The children: every git call carries the identity options of ``test_merge_steward.py``, ``core.autocrlf=false`` and an
empty ``core.excludesFile``. Every child runs with ``child_environment()`` of ``test_framework_update_check_e2e.py``,
loaded by path as ``test/e2e_installer/e2e_installer.py`` loads it, with ``HOME`` and ``USERPROFILE`` added naming a
directory under ``tmp_path`` outside the target, its standard input ``subprocess.DEVNULL`` and a bound:
``framework_settings.GIT_TIMEOUT_SECONDS`` for git, ``CHILD_TIMEOUT_SECONDS`` for a script; ``os.environ`` is never
changed. The child suite so takes its host-wide slot in that home's lock directory, and no user-level ruff, mypy or git
configuration reaches a child. A child that overruns its bound fails on an assertion. Git is asserted on PATH, never
skipped.

Criteria: AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.1, AC-4.2, AC-5.1, UB-2. The expected lines are this
module's literals (design D3, D5, D6).

Run: ``python scripts/run_tests.py src/payload/test/test_run_checks_no_commit_e2e.py`` (git on PATH; ruff, bandit,
detect-secrets, pytest and pytest-xdist in this interpreter's environment; no network). The default collection holds it
(``testpaths``), so CI runs it in the ``tests`` leg of the ``verify`` job (``.github/workflows/ci.yml``).
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Dict, List, Optional, Sequence, Set, Tuple

# --- The modules this one reuses, loaded by path --------------------------------------------------------------------
PAYLOAD_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_SOURCE = PAYLOAD_ROOT / "scripts"
UPDATE_E2E_PATH = PAYLOAD_ROOT / "test" / "test_framework_update_check_e2e.py"
#: The `sys.modules` keys of the loaded modules, distinct from the names a collection or another test gives them.
UPDATE_E2E_MODULE = "framework_update_check_e2e_for_the_no_commit_e2e"
SETTINGS_PATH = SCRIPTS_SOURCE / "framework_settings.py"
SETTINGS_MODULE = "framework_settings_for_the_no_commit_e2e"


def load_by_path(*, path: Path, name: str) -> ModuleType:
    """The file `path` as the module `name`, once per process; it is registered in `sys.modules` before it runs, as
    `test/e2e_installer/e2e_installer.py` `_load_by_path` registers it."""
    loaded = sys.modules.get(name)
    if loaded is not None and Path(str(getattr(loaded, "__file__", ""))).resolve() == path:
        return loaded
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    module = importlib.util.module_from_spec(spec=spec)
    sys.modules[name] = module
    spec.loader.exec_module(module=module)
    return module


update_e2e = load_by_path(path=UPDATE_E2E_PATH, name=UPDATE_E2E_MODULE)
framework_settings = load_by_path(path=SETTINGS_PATH, name=SETTINGS_MODULE)

# --- The children ---------------------------------------------------------------------------------------------------
GIT_TIMEOUT_SECONDS: float = framework_settings.GIT_TIMEOUT_SECONDS
#: The bound of a script child, set for a run of four check groups and a suite.
CHILD_TIMEOUT_SECONDS = 600
HOME_VARIABLE = "HOME"
PROFILE_VARIABLE = "USERPROFILE"
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
NO_OUTPUT = ""
LINE_FEED = "\n"
EXIT_OK = 0
EXIT_FAILED = 1

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: the target, the hidden install and the scripts need it"
COMMAND_FLAG = "-c"
TRUNK = "main"
INIT = ("init", "--quiet", "-b", TRUNK)
ADD_ALL = ("add", "--all")
COMMIT = ("commit", "--quiet", "-m")
STATUS = ("status", "--porcelain", "--untracked-files=all")
TARGET_COMMIT = "Commit the target's own files"

# --- The fixture's directories --------------------------------------------------------------------------------------
E2E_DIR_NAME = "e2e"
TARGET_DIR_NAME = "target"
HOME_DIR_NAME = "home"
NO_HOOKS_DIR_NAME = "no-hooks"
NO_EXCLUDES_NAME = "no-excludes"

# --- Step 1: the target's committed files ---------------------------------------------------------------------------
TARGET_LINE_LENGTH = 80
#: The line length of the framework's profile, `src/hooks/ruff.toml`.
FRAMEWORK_LINE_LENGTH = 120
#: A comment line longer than the target's line length and shorter than the framework's: E501 by the target's
#: profile only.
MIDDLE_COMMENT = "# The target's line length is eighty columns; this comment runs on past it to one hundred columns."
#: A comment line longer than the framework's line length: E501 by the framework's profile.
LONG_COMMENT = (
    "# The framework's line length is one hundred and twenty columns;"
    " this comment runs on past it, to well over one hundred and thirty columns."
)
PYPROJECT = "pyproject.toml"
APP_MODULE = "src/app/mod.py"
TARGET_TEST = "test/test_app.py"
APP_INI = "config/app.ini"
BASELINE_FILE = ".secrets.baseline"
PYPROJECT_TEXT = (
    "[tool.ruff]\n"
    f"line-length = {TARGET_LINE_LENGTH}\n"
    "fix = true\n"
    "\n"
    "[tool.ruff.lint]\n"
    'select = ["E501", "F401"]\n'
    "\n"
    "[tool.pytest.ini_options]\n"
    'testpaths = ["test"]\n'
)
#: `sys` is imported and never used (F401), and `import sys` before `import os` is out of isort order (I001, which the
#: target's profile does not select).
APP_MODULE_TEXT = (
    '"""The target\'s own module."""\n'
    "\n"
    "import sys\n"
    "import os\n"
    "\n"
    f"{MIDDLE_COMMENT}\n"
    "\n"
    "\n"
    "def separator() -> str:\n"
    '    """The path separator of this platform."""\n'
    "    return os.sep\n"
)
TARGET_TEST_TEXT = '"""The target\'s own test."""\n\n\ndef test_app_adds() -> None:\n    assert 1 + 1 == 2\n'
#: The keyword line of `config/app.ini`, its second line: a keyword the plugin knows, then a value no filter drops.
CREDENTIAL_NAME = "password"
CREDENTIAL_VALUE = "NoCommitE2eValue7"
CREDENTIAL_LINE_NUMBER = 2
APP_INI_TEXT = f"[app]\n{CREDENTIAL_NAME} = {CREDENTIAL_VALUE}\n"

# --- Step 1: the target's `.secrets.baseline`, in today's shape -----------------------------------------------------
SCANNER_DISTRIBUTION = "detect-secrets"
#: From this version on no module of `detect_secrets/core/upgrades/` rewrites a baseline
#: (`core/baseline.py` `_is_relevant_upgrade_module`).
BASELINE_VERSION = "1.1.0"
VERSION_RE = re.compile(pattern=r"(?P<major>[0-9]+)\.(?P<minor>[0-9]+)\.(?P<patch>[0-9]+)")
FIELD_VERSION = "version"
FIELD_PLUGINS = "plugins_used"
FIELD_FILTERS = "filters_used"
FIELD_RESULTS = "results"
FIELD_GENERATED_AT = "generated_at"
FIELD_NAME = "name"
FIELD_KEYWORD_EXCLUDE = "keyword_exclude"
FIELD_PATH = "path"
FIELD_FILENAME = "filename"
FIELD_MIN_LEVEL = "min_level"
FIELD_TYPE = "type"
FIELD_HASH = "hashed_secret"
FIELD_VERIFIED = "is_verified"
FIELD_LINE_NUMBER = "line_number"
FIELD_AUDITED = "is_secret"
KEYWORD_DETECTOR = "KeywordDetector"
FINDING_TYPE = "Secret Keyword"
NO_EXCLUDE = ""
GENERATED_AT = "2026-01-05T00:00:00Z"
BASELINE_FILTER = "detect_secrets.filters.common.is_baseline_file"
VERIFICATION_FILTER = "detect_secrets.filters.common.is_ignored_due_to_verification_policies"
UNVERIFIED_LEVEL = 2
PLAIN_FILTERS = (
    "detect_secrets.filters.allowlist.is_line_allowlisted",
    "detect_secrets.filters.heuristic.is_indirect_reference",
    "detect_secrets.filters.heuristic.is_likely_id_string",
    "detect_secrets.filters.heuristic.is_lock_file",
    "detect_secrets.filters.heuristic.is_not_alphanumeric_string",
    "detect_secrets.filters.heuristic.is_potential_uuid",
    "detect_secrets.filters.heuristic.is_prefixed_with_dollar_sign",
    "detect_secrets.filters.heuristic.is_sequential_string",
    "detect_secrets.filters.heuristic.is_swagger_file",
    "detect_secrets.filters.heuristic.is_templated_secret",
)
JSON_INDENT = 2

# --- Step 2: the hidden install -------------------------------------------------------------------------------------
SCRIPTS_DIR_NAME = "scripts"
COPIED_SCRIPTS = (
    "run_checks.py",
    "run_tests.py",
    "install_mode.py",
    "framework_settings.py",
    "framework_update_check.py",
    "suite_semaphore.py",
)
MISSING_SOURCE = "{path} is not a file: the hidden install copies it into the target's scripts/ (design § Test plan)"
SEEDED_FRAMEWORK = "scripts/seeded_framework.py"
HIDDEN_TEST = "test/test_hidden_framework.py"
SEEDED_FRAMEWORK_TEXT = (
    f'"""A framework file of the hidden install: its one finding is its one long line."""\n\n{LONG_COMMENT}\n'
)
HIDDEN_TEST_TEXT = (
    '"""A framework test of the hidden install: it fails whenever pytest collects it."""\n'
    "\n"
    f"{MIDDLE_COMMENT}\n"
    "\n"
    "\n"
    "def test_hidden_framework_is_never_collected() -> None:\n"
    '    raise AssertionError("pytest collected the hidden install\'s framework test")\n'
)
FRAMEWORK_FILES = (*(f"{SCRIPTS_DIR_NAME}/{name}" for name in COPIED_SCRIPTS), SEEDED_FRAMEWORK, HIDDEN_TEST)
ANCHOR = "/"
DIRECTORY_SUFFIX = "/"
REPORTS_DIR_NAME = "reports"
EXCLUDE_ENTRIES = (
    *(f"{ANCHOR}{path}" for path in FRAMEWORK_FILES),
    f"{ANCHOR}{REPORTS_DIR_NAME}{DIRECTORY_SUFFIX}",
    "__pycache__/",
    ".ruff_cache/",
    ".mypy_cache/",
    ".pytest_cache/",
)
INSTALL_MODE = "install_mode.py"
EXCLUDE_ARGS = ("exclude", *EXCLUDE_ENTRIES)
SET_NO_COMMIT_ARGS = ("set", "--mode", "no-commit")

# --- Step 3: the runs -----------------------------------------------------------------------------------------------
RUN_CHECKS = "run_checks.py"
RUN_TESTS = "run_tests.py"
CHECK_GROUP_ARGS = ("--group", "lint", "--group", "types", "--group", "security", "--group", "tests")
PRINT_COMMAND_ARGS = ("--coverage", "--print-command")

# --- Step 4: what the runs print (design D5, D6; `run_checks.run_check`, `run_checks.emit_summary`) ------------------
RUFF_CHECK = "lint/ruff-check"
RUFF_CHECK_FRAMEWORK = "lint/ruff-check-framework"
MYPY_CHECK = "types/mypy"
BANDIT_CHECK = "security/bandit"
SCAN_CHECK = "security/detect-secrets"
PYTEST_CHECK = "tests/pytest"
EXPECTED_FAILED = (RUFF_CHECK, RUFF_CHECK_FRAMEWORK)
RUN_LINE = "--- RUN  {check}:"
VERDICT_LINE = "--- {verdict} {check} ("
PASS = "PASS"
FAIL = "FAIL"
VERDICTS = (PASS, FAIL)
SUMMARY_HEAD = "CHECK SUMMARY"
FAILED_HEADING_RE = re.compile(pattern=r"^=== FAILED CHECKS \([0-9]+\) ===$")
FAILED_ENTRY_RE = re.compile(pattern=r"^  (?P<check>[^\s:]+/[^\s:]+): exit -?[0-9]+$")
#: A ruff diagnostic, as its `full` format prints it (a line `<code> <message>`, then ` --> <path>:<row>:<column>`)
#: and as its `concise` format prints it (`<path>:<row>:<column>: <code> <message>`).
RUFF_HEADER_RE = re.compile(pattern=r"^(?P<code>[A-Z]+[0-9]+)\b")
RUFF_LOCATION_RE = re.compile(pattern=r"^\s*-->\s*(?P<path>.+?):[0-9]+:[0-9]+\s*$")
RUFF_CONCISE_RE = re.compile(pattern=r"^(?P<path>.+?):[0-9]+:[0-9]+: (?P<code>[A-Z]+[0-9]+)\b")
ANSI_ESCAPE_RE = re.compile(pattern=r"\x1b\[[0-9;]*[A-Za-z]")
BACKSLASH = "\\"
SLASH = "/"
CURRENT_DIR_PREFIX = "./"
LINE_TOO_LONG = "E501"
UNUSED_IMPORT = "F401"
UNSORTED_IMPORTS = "I001"
TARGET_FINDINGS = ((APP_MODULE, LINE_TOO_LONG), (APP_MODULE, UNUSED_IMPORT))
FRAMEWORK_DIR_PREFIX = f"{SCRIPTS_DIR_NAME}/"
#: The note of a tool the target does not configure (design D5 `NOT_CONFIGURED_TEMPLATE`), and the files D3 looks for.
NOTE_PHRASE = "the target configures no {tool}"
LOOKED_FOR = "looked for"
NOTED_CHECKS: Tuple[Tuple[str, str, Tuple[str, ...]], ...] = (
    (MYPY_CHECK, "mypy", ("mypy.ini", ".mypy.ini", PYPROJECT, "setup.cfg")),
    (BANDIT_CHECK, "bandit", (PYPROJECT, ".bandit")),
)
BASELINE_UPDATED = "The baseline file was updated"
BASELINE_COPY = f"{REPORTS_DIR_NAME}/secrets.baseline"
JUNIT_REPORT = "junit.xml"
TARGET_TEST_NAME = "test_app"
HIDDEN_TEST_NAME = "test_hidden_framework"
UNCHANGED_FILES = (PYPROJECT, BASELINE_FILE, APP_MODULE)
EXPECTED_REPORTS = (
    "checks-lint.json",
    "checks-types.json",
    "checks-security.json",
    "checks-tests.json",
    JUNIT_REPORT,
    "bandit-framework.txt",
    "secrets.baseline",
)
COVERAGE_OPTION_PREFIX = "--cov"
IGNORE_OPTION_PREFIX = "--ignore="


# --- Values ---------------------------------------------------------------------------------------------------------


def version_numbers(*, text: str) -> Tuple[int, int, int]:
    """The major, minor and patch numbers a version text starts with."""
    matched = VERSION_RE.match(string=text)
    assert matched is not None, f"{text!r} is no version"
    return int(matched["major"]), int(matched["minor"]), int(matched["patch"])


def baseline_text() -> str:
    """The target's `.secrets.baseline`, in the shape detect-secrets writes it: the version, the keyword plugin, the
    filters, the one audited entry of `config/app.ini` and the date it was generated."""
    hasher = hashlib.sha1(usedforsecurity=False)
    hasher.update(CREDENTIAL_VALUE.encode(encoding=TEXT_ENCODING))
    entry: Dict[str, object] = {
        FIELD_TYPE: FINDING_TYPE,
        FIELD_FILENAME: APP_INI,
        FIELD_HASH: hasher.hexdigest(),
        FIELD_VERIFIED: False,
        FIELD_LINE_NUMBER: CREDENTIAL_LINE_NUMBER,
        FIELD_AUDITED: False,
    }
    filters: List[Dict[str, object]] = [{FIELD_PATH: path} for path in PLAIN_FILTERS]
    filters.append({FIELD_PATH: BASELINE_FILTER, FIELD_FILENAME: BASELINE_FILE})
    filters.append({FIELD_PATH: VERIFICATION_FILTER, FIELD_MIN_LEVEL: UNVERIFIED_LEVEL})
    document: Dict[str, object] = {
        FIELD_VERSION: BASELINE_VERSION,
        FIELD_PLUGINS: [{FIELD_NAME: KEYWORD_DETECTOR, FIELD_KEYWORD_EXCLUDE: NO_EXCLUDE}],
        FIELD_FILTERS: sorted(filters, key=lambda item: str(item[FIELD_PATH])),
        FIELD_RESULTS: {APP_INI: [entry]},
        FIELD_GENERATED_AT: GENERATED_AT,
    }
    return json.dumps(obj=document, indent=JSON_INDENT) + LINE_FEED


def hidden_paths(*, target: Path) -> List[str]:
    """D2's rule applied to the entries this module excludes: each anchored entry, its leading `/` and one trailing
    `/` dropped, that names an existing file or directory under `target`, in the entries' order, each once."""
    kept: List[str] = []
    for entry in EXCLUDE_ENTRIES:
        if not entry.startswith(ANCHOR):
            continue
        path = entry[len(ANCHOR) :]
        if path.endswith(DIRECTORY_SUFFIX):
            path = path[: -len(DIRECTORY_SUFFIX)]
        if path and path not in kept and (target / path).exists():
            kept.append(path)
    return kept


# --- Reading a run's output -----------------------------------------------------------------------------------------


def tool_line(*, line: str) -> str:
    """One line a tool printed, read for a path: its terminal escapes dropped, each `\\` replaced by `/`."""
    return ANSI_ESCAPE_RE.sub(repl=NO_OUTPUT, string=line).replace(BACKSLASH, SLASH)


def as_path(*, text: str) -> str:
    """A path a tool printed, a leading `./` removed."""
    return text[len(CURRENT_DIR_PREFIX) :] if text.startswith(CURRENT_DIR_PREFIX) else text


def ruff_findings(*, lines: Sequence[str]) -> Set[Tuple[str, str]]:
    """Each (path, code) pair a ruff diagnostic among `lines` names, in the `full` or the `concise` format."""
    findings: Set[Tuple[str, str]] = set()
    code: Optional[str] = None
    for line in lines:
        concise = RUFF_CONCISE_RE.match(string=line)
        if concise is not None:
            findings.add((as_path(text=concise["path"]), concise["code"]))
            continue
        header = RUFF_HEADER_RE.match(string=line)
        if header is not None:
            code = header["code"]
            continue
        location = RUFF_LOCATION_RE.match(string=line)
        if location is not None and code is not None:
            findings.add((as_path(text=location["path"]), code))
            code = None
    return findings


def outcome(*, completed: subprocess.CompletedProcess[str]) -> str:
    return (
        f"{completed.args}: exit {completed.returncode}\n--- stdout\n{completed.stdout}\n"
        f"--- stderr\n{completed.stderr or NO_OUTPUT}"
    )


class ChecksRun:
    """One `run_checks.py` run, its standard error merged into its standard output, read as design § Test plan reads
    it: the `=== FAILED CHECKS` block, and each check's own lines between its `--- RUN` line and its verdict line."""

    def __init__(self, *, completed: subprocess.CompletedProcess[str]) -> None:
        self.completed = completed
        self.lines = completed.stdout.splitlines()

    def summary(self) -> str:
        """The output from the `CHECK SUMMARY` line on, or all of it where that line is missing."""
        starts = [index for index, line in enumerate(self.lines) if line.startswith(SUMMARY_HEAD)]
        tail = self.lines[starts[0] :] if starts else self.lines
        return f"exit {self.completed.returncode}\n" + LINE_FEED.join(tail)

    def failed_checks(self) -> List[str]:
        """The `<group>/<name>` of each entry of the `=== FAILED CHECKS` block, in its order; none without one."""
        names: List[str] = []
        inside = False
        for line in self.lines:
            if FAILED_HEADING_RE.match(string=line) is not None:
                inside = True
                continue
            if inside and not line.strip():
                break
            entry = FAILED_ENTRY_RE.match(string=line) if inside else None
            if entry is not None:
                names.append(entry["check"])
        return names

    def section(self, *, check: str) -> Tuple[str, List[str]]:
        """The verdict of `check` and the tool lines it printed (`tool_line`), between its `--- RUN` line and its
        `--- PASS` or `--- FAIL` line."""
        run_line = RUN_LINE.format(check=check)
        starts = [index for index, line in enumerate(self.lines) if line.startswith(run_line)]
        assert len(starts) == 1, f"{check} runs once, with one {run_line!r} line:\n{self.summary()}"
        for index in range(starts[0] + 1, len(self.lines)):
            for verdict in VERDICTS:
                if self.lines[index].startswith(VERDICT_LINE.format(verdict=verdict, check=check)):
                    return verdict, [tool_line(line=line) for line in self.lines[starts[0] + 1 : index]]
        raise AssertionError(f"{check} printed no verdict line after its {run_line!r} line:\n{self.summary()}")


# --- The fixture ----------------------------------------------------------------------------------------------------


class HiddenInstallTarget:
    """The target repository of step 1 and its hidden install of step 2 under `root`, beside the home directory, the
    empty hooks directory and the empty excludes file every child reads; `committed` holds each committed file's
    bytes."""

    def __init__(self, *, root: Path) -> None:
        self.root = root
        self.target = root / TARGET_DIR_NAME
        self.home = root / HOME_DIR_NAME
        self.no_hooks = root / NO_HOOKS_DIR_NAME
        self.no_excludes = root / NO_EXCLUDES_NAME
        self.committed: Dict[str, bytes] = {}

    def environment(self) -> Dict[str, str]:
        """`child_environment()` of the update check's end-to-end module, `HOME` and `USERPROFILE` naming the home
        directory."""
        environment: Dict[str, str] = dict(update_e2e.child_environment())
        environment[HOME_VARIABLE] = str(self.home)
        environment[PROFILE_VARIABLE] = str(self.home)
        return environment

    def run(
        self, *, argv: Sequence[str], cwd: Path, timeout_seconds: float, merged: bool
    ) -> subprocess.CompletedProcess[str]:
        """`argv` from `cwd`, standard input closed, standard output captured as text and standard error with it
        (`merged`) or apart, bounded; a child that overruns its bound fails on an assertion."""
        try:
            return subprocess.run(
                args=list(argv),
                cwd=str(cwd),
                env=self.environment(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT if merged else subprocess.PIPE,
                encoding=TEXT_ENCODING,
                errors=DECODE_ERRORS,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as expired:
            raise AssertionError(f"{list(argv)} in {cwd} did not end within {timeout_seconds} s") from expired

    def git_options(self) -> List[str]:
        """The identity options of `test_merge_steward.py`, no newline conversion and an empty `core.excludesFile`."""
        options = (
            f"core.hooksPath={self.no_hooks.as_posix()}",
            "user.name=test",
            "user.email=test@example.invalid",
            "commit.gpgsign=false",
            f"init.defaultBranch={TRUNK}",
            "core.autocrlf=false",
            f"core.excludesFile={self.no_excludes.as_posix()}",
        )
        return [part for option in options for part in (COMMAND_FLAG, option)]

    def git(self, *, args: Sequence[str], cwd: Optional[Path] = None) -> str:
        """One git command in the target (or `cwd`); a failure is an assertion that names it."""
        completed = self.run(
            argv=[GIT_PROGRAM, *self.git_options(), *args],
            cwd=cwd or self.target,
            timeout_seconds=GIT_TIMEOUT_SECONDS,
            merged=False,
        )
        assert completed.returncode == EXIT_OK, f"git {' '.join(args)} failed; {outcome(completed=completed)}"
        return completed.stdout

    def write(self, *, relative: str, text: str) -> bytes:
        """`text` written to `relative` under the target byte for byte, LF line endings, the parents created."""
        path = self.target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode(encoding=TEXT_ENCODING)
        path.write_bytes(data=data)
        return data

    def status(self) -> str:
        return self.git(args=STATUS)

    def script(self, *, name: str, args: Sequence[str], merged: bool) -> subprocess.CompletedProcess[str]:
        """`sys.executable scripts/<name> <args>` from the target's root, as an operator runs it."""
        relative = Path(SCRIPTS_DIR_NAME) / name
        assert (self.target / relative).is_file(), MISSING_SOURCE.format(path=self.target / relative)
        return self.run(
            argv=[sys.executable, relative.as_posix(), *args],
            cwd=self.target,
            timeout_seconds=CHILD_TIMEOUT_SECONDS,
            merged=merged,
        )

    def commit_target(self) -> None:
        """Step 1: the target's files, committed once."""
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        installed = importlib.metadata.version(distribution_name=SCANNER_DISTRIBUTION)
        assert version_numbers(text=installed) > version_numbers(text=BASELINE_VERSION), (
            f"the baseline names detect-secrets {BASELINE_VERSION}, below the installed {installed}, so the hook "
            "rewrites the copy and exits 3"
        )
        assert TARGET_LINE_LENGTH < len(MIDDLE_COMMENT) < FRAMEWORK_LINE_LENGTH, f"{MIDDLE_COMMENT!r} lies between"
        assert len(LONG_COMMENT) > FRAMEWORK_LINE_LENGTH, f"{LONG_COMMENT!r} is longer than {FRAMEWORK_LINE_LENGTH}"
        self.root.mkdir(parents=True)
        self.home.mkdir()
        self.no_hooks.mkdir()
        self.no_excludes.write_bytes(data=b"")
        self.git(args=[*INIT, self.target.as_posix()], cwd=self.root)
        files = {
            PYPROJECT: PYPROJECT_TEXT,
            APP_MODULE: APP_MODULE_TEXT,
            TARGET_TEST: TARGET_TEST_TEXT,
            APP_INI: APP_INI_TEXT,
            BASELINE_FILE: baseline_text(),
        }
        self.committed = {relative: self.write(relative=relative, text=text) for relative, text in files.items()}
        self.git(args=ADD_ALL)
        self.git(args=[*COMMIT, TARGET_COMMIT])

    def install_hidden(self) -> None:
        """Step 2: the copies, the seeded framework file and the framework test, excluded, and the mode recorded; then
        `git status` prints nothing."""
        scripts = self.target / SCRIPTS_DIR_NAME
        scripts.mkdir()
        for name in COPIED_SCRIPTS:
            source = SCRIPTS_SOURCE / name
            assert source.is_file(), MISSING_SOURCE.format(path=source)
            shutil.copyfile(src=str(source), dst=str(scripts / name))
        self.write(relative=SEEDED_FRAMEWORK, text=SEEDED_FRAMEWORK_TEXT)
        self.write(relative=HIDDEN_TEST, text=HIDDEN_TEST_TEXT)
        for args in (EXCLUDE_ARGS, SET_NO_COMMIT_ARGS):
            completed = self.script(name=INSTALL_MODE, args=args, merged=False)
            assert completed.returncode == EXIT_OK, f"install_mode.py {args[0]} exits 0; {outcome(completed=completed)}"
        status = self.status()
        assert status == NO_OUTPUT, f"before any run, git status prints nothing, not:\n{status}"


# --- The scenario ---------------------------------------------------------------------------------------------------


def test_a_hidden_install_judges_the_target_and_the_framework_apart(tmp_path: Path) -> None:
    """Steps 1 to 4 of design § Test plan, End-to-end (AC-1.1, AC-1.2, AC-2.1, AC-2.2, AC-2.3, AC-3.1, AC-4.1,
    AC-4.2, AC-5.1, UB-2)."""
    project = HiddenInstallTarget(root=tmp_path / E2E_DIR_NAME)
    project.commit_target()
    project.install_hidden()

    checks = ChecksRun(completed=project.script(name=RUN_CHECKS, args=CHECK_GROUP_ARGS, merged=True))
    hidden = hidden_paths(target=project.target)
    printed = project.script(name=RUN_TESTS, args=PRINT_COMMAND_ARGS, merged=False)

    # UB-2: every check of every requested group ran; exactly the two seeded failures fail.
    assert checks.completed.returncode == EXIT_FAILED, f"run_checks.py exits {EXIT_FAILED}:\n{checks.summary()}"
    failed = checks.failed_checks()
    assert sorted(failed) == sorted(EXPECTED_FAILED), (
        f"the === FAILED CHECKS block lists {list(EXPECTED_FAILED)} and nothing else (UB-2), not {failed}:\n"
        f"{checks.summary()}"
    )

    # AC-2.1, AC-2.3: the target's profile judges the target's source, and no framework file.
    _, lines = checks.section(check=RUFF_CHECK)
    shown = LINE_FEED.join(lines)
    findings = ruff_findings(lines=lines)
    missing = [pair for pair in TARGET_FINDINGS if pair not in findings]
    assert not missing, f"{RUFF_CHECK} names {missing} (AC-2.1); it found {sorted(findings)}:\n{shown}"
    assert UNSORTED_IMPORTS not in shown, (
        f"{RUFF_CHECK} reports no {UNSORTED_IMPORTS}: the target selects none:\n{shown}"
    )
    framework = [line for line in lines if FRAMEWORK_DIR_PREFIX in line or HIDDEN_TEST in line]
    assert not framework, f"{RUFF_CHECK} names no framework file (AC-2.3): {framework}"

    # AC-3.1: the framework's profile judges the framework files, and reads them although they are hidden.
    _, lines = checks.section(check=RUFF_CHECK_FRAMEWORK)
    findings = ruff_findings(lines=lines)
    assert (SEEDED_FRAMEWORK, LINE_TOO_LONG) in findings, (
        f"{RUFF_CHECK_FRAMEWORK} names {SEEDED_FRAMEWORK} with {LINE_TOO_LONG} (AC-3.1):\n{LINE_FEED.join(lines)}"
    )
    named = sorted({path for path, _ in findings})
    assert named == [SEEDED_FRAMEWORK], f"{RUFF_CHECK_FRAMEWORK} names no other framework file (AC-3.1): {named}"

    # AC-2.2: a tool the target does not configure passes with a note naming what was looked for.
    for check, tool, files in NOTED_CHECKS:
        verdict, lines = checks.section(check=check)
        shown = LINE_FEED.join(lines)
        assert verdict == PASS, f"{check} passes with its note (AC-2.2):\n{shown}"
        phrases = (NOTE_PHRASE.format(tool=tool), LOOKED_FOR, *files)
        absent = [phrase for phrase in phrases if phrase not in shown]
        assert not absent, f"{check}'s note names {absent} (AC-2.2):\n{shown}"

    # AC-1.2, AC-2.1: the secret scan reads the target's baseline through a copy under reports/.
    verdict, lines = checks.section(check=SCAN_CHECK)
    shown = LINE_FEED.join(lines)
    assert verdict == PASS, f"{SCAN_CHECK} passes on the hook's exit 3 (AC-1.2):\n{shown}"
    assert BASELINE_UPDATED in shown, f"{SCAN_CHECK}'s hook prints {BASELINE_UPDATED!r}:\n{shown}"
    assert any(BASELINE_COPY in line for line in lines), f"{SCAN_CHECK}'s hook names {BASELINE_COPY}:\n{shown}"

    # AC-4.1: the target's tests run, the hidden framework test is not collected.
    verdict, lines = checks.section(check=PYTEST_CHECK)
    assert verdict == PASS, f"{PYTEST_CHECK} passes (AC-4.1):\n{LINE_FEED.join(lines)}"
    junit = (project.target / REPORTS_DIR_NAME / JUNIT_REPORT).read_text(encoding=TEXT_ENCODING)
    assert TARGET_TEST_NAME in junit, f"{JUNIT_REPORT} names {TARGET_TEST_NAME} (AC-4.1):\n{junit}"
    assert HIDDEN_TEST_NAME not in junit, f"{JUNIT_REPORT} does not name {HIDDEN_TEST_NAME} (AC-4.1):\n{junit}"

    # AC-1.1, AC-1.2: no tracked file is written.
    changed = [name for name in UNCHANGED_FILES if (project.target / name).read_bytes() != project.committed[name]]
    assert not changed, f"{changed} are byte-identical to their committed bytes (AC-1.1, AC-1.2)"

    # AC-5.1: every report lies under the hidden reports/, and git status shows nothing.
    reports = project.target / REPORTS_DIR_NAME
    absent = [name for name in EXPECTED_REPORTS if not (reports / name).is_file()]
    assert not absent, f"{reports} holds {absent} (AC-5.1); it holds {sorted(path.name for path in reports.iterdir())}"
    status = project.status()
    assert status == NO_OUTPUT, f"after the runs, git status prints nothing (AC-5.1), not:\n{status}"

    # AC-4.1, AC-4.2: the printed pytest command adds no coverage option and ignores every hidden path.
    assert printed.returncode == EXIT_OK, f"--print-command exits {EXIT_OK}; {outcome(completed=printed)}"
    tokens = printed.stdout.split()
    coverage = [token for token in tokens if token.startswith(COVERAGE_OPTION_PREFIX)]
    assert not coverage, f"--print-command prints no coverage option (AC-4.2): {coverage}; {outcome(completed=printed)}"
    unignored = [path for path in hidden if f"{IGNORE_OPTION_PREFIX}{path}" not in tokens]
    assert not unignored, f"--print-command ignores {unignored} (AC-4.1); {outcome(completed=printed)}"
