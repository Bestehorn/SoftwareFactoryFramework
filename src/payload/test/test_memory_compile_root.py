"""Tests for issue #182's framework root in ``memory_compile.py``: its AC-2.1, AC-2.2, AC-3.1, AC-4.2 and UB-1, its
design D3, D7 (the ``memory_compile.py`` row and bullet) and D8, and § Testing strategy's
``test_memory_compile_root.py`` row and closing paragraph.

Layout: every row builds, under ``tmp_path``, a checkout ``A`` (``git -C A init`` with the identity options of
``test_framework_update_check_e2e.UpdateProject.identity``) into whose ``scripts/`` directory
``src/payload/scripts/memory_compile.py`` and ``src/payload/scripts/framework_settings.py`` are copied, and a framework
root ``B``. A configured row writes the root record of design D1 into ``A/.git`` in the ``json.dumps`` form design D2
has the tests write, naming ``B``; the unusable row's record names a directory that does not exist. The rules row puts
an unscoped and a ``paths:``-scoped rule of different sizes under both ``A/.claude/rules`` and ``B/.claude/rules``. The
archive rows seed ``B``'s ledger and lessons with an entry dated ``OLD_DATE``, which the age pass of ``ledger add`` and
``lesson add`` rolls into the archive; a dated section into a rule of the same name in ``A`` and in ``B``; or an
archived ledger file into both ``A/docs/archive`` and ``B/docs/archive``, each holding a term of its own for ``search``.

Runs: the copied script runs as a ``sys.executable`` child, ``python -B A/scripts/memory_compile.py`` with ``A`` as its
working directory, bounded by ``CHILD_TIMEOUT_SECONDS`` (``-B``: no bytecode is written into ``A``). The counting row
runs ``main`` in-process: ``A/scripts/framework_settings.py`` is loaded by path and registered in ``sys.modules`` as
``framework_settings`` until the test ends, so the copied ``memory_compile.py`` imports that copy; its
``framework_roots`` is wrapped in a counting stand-in only after an ``assert hasattr`` naming it; then
``A/scripts/memory_compile.py`` is loaded by path under a name of its own, registered in ``sys.modules`` until the test
ends (``dataclasses`` reads a class's module from there), as ``test_framework_update_check.load_hooklib`` loads hooklib.

Red before design D7's ``memory_compile.py`` row: the ledger row and the lesson land in ``A/docs``, ``report`` measures
``A``'s map, a record naming a missing directory is ignored (exit 0), and ``main`` never calls ``framework_roots``.
The not-configured row (UB-1) holds today.

Run: ``python scripts/run_tests.py src/payload/test/test_memory_compile_root.py`` (needs git on PATH; no network).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Callable, Dict, List, Sequence, Set

import pytest

PAYLOAD = Path(__file__).resolve().parents[1]
SCRIPTS_SOURCE = PAYLOAD / "scripts"
COMPILER_FILE_NAME = "memory_compile.py"
ACCESSOR_FILE_NAME = "framework_settings.py"
SCRIPT_SOURCES = (SCRIPTS_SOURCE / COMPILER_FILE_NAME, SCRIPTS_SOURCE / ACCESSOR_FILE_NAME)
MISSING_SOURCE = "{path} does not exist"
#: The name `memory_compile.py` imports the accessor by (design D3: the idiom of `framework_update_check.py`).
ACCESSOR_MODULE_NAME = "framework_settings"
COMPILER_MODULE_PREFIX = "memory_compile_root_under_test_"
_LOAD_COUNT = itertools.count()
ATTRIBUTE_FRAMEWORK_ROOTS = "framework_roots"
MISSING_FRAMEWORK_ROOTS = "the accessor has no framework_roots (issue #182, design D3)"
ATTRIBUTE_ARGV = "argv"
ATTRIBUTE_PATH = "path"
ATTRIBUTE_DONT_WRITE_BYTECODE = "dont_write_bytecode"

#: The bound on every child process and every git call of the fixtures.
CHILD_TIMEOUT_SECONDS = 60
GIT_TIMEOUT_SECONDS = 60
TEXT_ENCODING = "utf-8"
DECODE_ERRORS = "replace"
NO_BYTECODE_FLAG = "-B"
WINDOWS_OS_NAME = "nt"

# --- The layout -----------------------------------------------------------------------------------------------------
CHECKOUT_NAME = "A"
FRAMEWORK_ROOT_NAME = "B"
MISSING_ROOT_NAME = "missing-root"
NO_HOOKS_NAME = "no-hooks"
SCRIPTS_DIR_NAME = "scripts"
GIT_DIR_NAME = ".git"
#: The root record of issue #182's design D1, in the git common directory, and its one member.
ROOT_RECORD_FILE_NAME = "framework-root.json"
ROOT_MEMBER = "root"
CLAUDE_FILE = "CLAUDE.md"
DOCS_DIR = "docs"
LEDGER_FILE = "docs/findings-ledger.md"
LESSONS_FILE = "docs/lessons-learned.md"
MAP_FILE = "docs/forLLMConsumption.md"
ARCHIVE_DIR = "docs/archive"
UNSCOPED_RULE_FILE = ".claude/rules/unscoped-rule.md"
SCOPED_RULE_FILE = ".claude/rules/scoped-rule.md"
DATED_RULE_FILE = ".claude/rules/dated-rule.md"
#: The front matter that makes a rule `paths:`-scoped, as `memory_compile._scoped_rules` reads it.
SCOPED_FRONT_MATTER = '---\npaths:\n  - "src/**"\n---\n'
FILLER = "x"
LINE_FEED = "\n"

# --- Git ------------------------------------------------------------------------------------------------------------
GIT_PROGRAM = "git"
GIT_MISSING = "git is not on PATH: these rows build real repositories"
DIRECTORY_FLAG = "-C"
CONFIG_FLAG = "-c"
TRUNK = "main"
INIT = ("init", "-q", "-b", TRUNK)
#: The variables with which a parent git process points its children at its own repository, as
#: `test_framework_settings.GIT_LOCAL_ENV` lists them.
GIT_LOCAL_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NAMESPACE",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)
GIT_CONFIG_PREFIXES = ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")

# --- The commands and what they write -------------------------------------------------------------------------------
SUBJECT = "framework root"
FINDING = "a row written from the target checkout"
EVIDENCE = "src/payload/test/test_memory_compile_root.py"
WHY = "a fixture row"
STATUS_OPEN = "open"
LEDGER_ADD = ("ledger", "add", "--subject", SUBJECT, "--finding", FINDING, "--evidence", EVIDENCE, "--why", WHY)
#: The ledger row `ledger add` writes for `LEDGER_ADD`, after its date cell.
ROW_TAIL = f" | {SUBJECT} | {FINDING} | {EVIDENCE} | {WHY} | {STATUS_OPEN} |"
LESSON = "A lesson written from the target checkout lands in the framework root"
ENFORCED_BY = "src/payload/test/test_memory_compile_root.py"
SCOPE = "memory_compile"
LESSON_ADD = ("lesson", "add", "--lesson", LESSON, "--enforced-by", ENFORCED_BY, "--scope", SCOPE)
LESSON_LINE = f"- Lesson: {LESSON}"
REPORT = ("report",)
#: How today's `Reconciled.summary` opens for each file: the path relative to the root that holds it (design D7, D8).
LEDGER_SUMMARY_PREFIX = f"{LEDGER_FILE}: before "
LESSONS_SUMMARY_PREFIX = f"{LESSONS_FILE}: before "
EXIT_OK = 0
#: `search` with no line holding every term.
EXIT_NO_HITS = 1
#: Design D7's refusal of `memory_compile.py`: a message on standard error, exit 2.
EXIT_REFUSED = 2

# --- The archive ----------------------------------------------------------------------------------------------------
#: A date far older than the age pass of `ledger add` and `lesson add` keeps, and the archive month it rolls into.
OLD_DATE = "2020-01-15"
OLD_MONTH = "2020-01"
LEDGER_ARCHIVE_FILE = f"{ARCHIVE_DIR}/findings-ledger-{OLD_MONTH}.md"
LESSONS_ARCHIVE_FILE = f"{ARCHIVE_DIR}/lessons-learned-{OLD_MONTH}.md"
RULE_INCIDENTS_FILE = f"{ARCHIVE_DIR}/rule-incidents/dated-rule.md"
LEDGER_TABLE_HEAD = "| Date | Subject | Finding | Evidence | Why not filed | Status |\n|---|---|---|---|---|---|\n"
AGED_ROW = f"| {OLD_DATE} | an aged subject | an aged finding | an aged pointer | an aged reason | {STATUS_OPEN} |"
AGED_LEDGER = f"# Findings Ledger\n\n{LEDGER_TABLE_HEAD}{AGED_ROW}\n"
AGED_LESSON_HEADING = f"## {OLD_DATE} - an aged lesson"
AGED_LESSONS = LINE_FEED.join(
    (
        "# Lessons Learned",
        "",
        AGED_LESSON_HEADING,
        f"- Date: {OLD_DATE}",
        "- Lesson: An aged lesson without a mechanism",
        "- Enforced-by: none",
        f"- Scope: {SCOPE}",
        "",
    )
)
#: A dated section in the target's rule, which `extract-rule-incidents` moves into the archive, and one in the root's
#: rule of the same name, which it must leave alone.
TARGET_INCIDENT_HEADING = f"## {OLD_DATE} an incident in the target's rule"
ROOT_INCIDENT_HEADING = "## 2020-02-20 an incident in the root's rule"
EXTRACT_RULE_INCIDENTS = ("extract-rule-incidents", "--apply")
#: The term only the root's archive holds, and the term only the target's archive holds (`search` folds case).
ROOT_ARCHIVE_TERM = "rootarchivemarker"
TARGET_ARCHIVE_TERM = "targetarchivemarker"
ARCHIVED_ROW_TAIL = f" | a pointer | a reason | {STATUS_OPEN} |"
ROOT_ARCHIVED_ROW = f"| {OLD_DATE} | {ROOT_ARCHIVE_TERM} | a row archived in the root{ARCHIVED_ROW_TAIL}"
TARGET_ARCHIVED_ROW = f"| {OLD_DATE} | {TARGET_ARCHIVE_TERM} | a row archived in the target{ARCHIVED_ROW_TAIL}"
SEARCH = "search"
#: How `search` prints a hit: the file relative to the root that holds it (design D8), then the line.
SEARCH_HIT_PREFIX = f"{LEDGER_ARCHIVE_FILE}: "

# --- The report -----------------------------------------------------------------------------------------------------
CORPUS_ROW = "CLAUDE.md + unscoped rules"
SCOPED_ROW = "paths:-scoped rules"
MAP_ROW = "docs/forLLMConsumption.md"
FIGURE_SEPARATOR = ","
#: Sizes unlike one another, so each figure `report` prints names the one file it measured. The rule sizes keep every
#: sum of one `CLAUDE.md` and one unscoped rule apart, so the corpus figure names both files it measured.
CHECKOUT_CLAUDE_BYTES = 1_234
ROOT_CLAUDE_BYTES = 2_345
CHECKOUT_MAP_BYTES = 3_456
ROOT_MAP_BYTES = 4_567
CHECKOUT_UNSCOPED_RULE_BYTES = 5_000
ROOT_UNSCOPED_RULE_BYTES = 7_000
CHECKOUT_SCOPED_RULE_BYTES = 3_000
ROOT_SCOPED_RULE_BYTES = 9_000


# --- Fixtures -------------------------------------------------------------------------------------------------------


def git_env() -> Dict[str, str]:
    """This process's environment without the variables that point git at another repository."""
    return {
        name: value
        for name, value in os.environ.items()
        if name not in GIT_LOCAL_ENV and not name.startswith(GIT_CONFIG_PREFIXES)
    }


def describe(*, done: subprocess.CompletedProcess[str]) -> str:
    return f"exit {done.returncode}\n--- stdout\n{done.stdout}\n--- stderr\n{done.stderr}"


def write_text(*, path: Path, text: str) -> None:
    """`text` as UTF-8 bytes at `path`, its line ends as given, the parent directories made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data=text.encode(encoding=TEXT_ENCODING))


def sized_text(*, size: int) -> str:
    """A text of exactly `size` bytes in UTF-8, one line."""
    return FILLER * (size - len(LINE_FEED)) + LINE_FEED


def scoped_text(*, size: int) -> str:
    """A `paths:`-scoped rule of exactly `size` bytes in UTF-8: `SCOPED_FRONT_MATTER`, then one line of filler."""
    return SCOPED_FRONT_MATTER + sized_text(size=size - len(SCOPED_FRONT_MATTER.encode(encoding=TEXT_ENCODING)))


def dated_rule(*, heading: str) -> str:
    """A rule whose one dated section opens with `heading`, after the rule's own text."""
    return LINE_FEED.join(("# A rule", "", "The rule itself.", "", heading, "", "What happened.", ""))


def snapshot(*, root: Path) -> Dict[str, bytes]:
    """Every file under `root` outside its `.git` directory: its path relative to `root` and its bytes."""
    files: Dict[str, bytes] = {}
    for path in sorted(root.rglob(pattern="*")):
        relative = path.relative_to(root)
        if path.is_file() and GIT_DIR_NAME not in relative.parts:
            files[relative.as_posix()] = path.read_bytes()
    return files


def changed(*, before: Dict[str, bytes], after: Dict[str, bytes]) -> List[str]:
    """The relative paths added, removed or rewritten between two snapshots."""
    return sorted(name for name in set(before) | set(after) if before.get(name) != after.get(name))


def path_texts(*, path: Path) -> Set[str]:
    """The texts by which a message may name `path`: as given and resolved, each in the platform's and the `/` form."""
    return {text for form in (path, path.resolve()) for text in (str(form), form.as_posix())}


def folded(*, text: str) -> str:
    """`text` case-folded on Windows, whose paths ignore case; as given elsewhere."""
    return text.casefold() if os.name == WINDOWS_OS_NAME else text


def names_path(*, text: str, path: Path) -> bool:
    """Whether `text` names `path` in one of its `path_texts`, compared `folded`."""
    return any(folded(text=form) in folded(text=text) for form in path_texts(path=path))


def lines_of(*, path: Path) -> List[str]:
    """The lines of the file at `path`; an absent file has none."""
    return path.read_text(encoding=TEXT_ENCODING, errors=DECODE_ERRORS).splitlines() if path.is_file() else []


def report_figure(*, output: str, row: str) -> int:
    """The byte figure `report` prints on the line of its budget table that opens with `row`."""
    lines = [line for line in output.splitlines() if line.startswith(row)]
    assert lines, f"report printed no {row!r} row:\n{output}"
    return int(lines[0][len(row) :].split()[0].replace(FIGURE_SEPARATOR, ""))


class Layout:
    """The checkout `A` with both scripts copied into `A/scripts`, the framework root `B`, the directory a record of
    the unusable row names (never made), and an empty hooks directory, all under one base directory."""

    def __init__(self, *, base: Path) -> None:
        self.checkout = base / CHECKOUT_NAME
        self.framework = base / FRAMEWORK_ROOT_NAME
        self.missing = base / MISSING_ROOT_NAME
        self.no_hooks = base / NO_HOOKS_NAME
        self.scripts = self.checkout / SCRIPTS_DIR_NAME
        self.compiler = self.scripts / COMPILER_FILE_NAME
        self.accessor = self.scripts / ACCESSOR_FILE_NAME
        self.record = self.checkout / GIT_DIR_NAME / ROOT_RECORD_FILE_NAME

    def identity(self) -> List[str]:
        """`UpdateProject.identity`'s options: hooks off, a fixed user, no signing, no newline conversion, `main`."""
        options = (
            f"core.hooksPath={self.no_hooks.as_posix()}",
            "user.name=test",
            "user.email=test@example.invalid",
            "commit.gpgsign=false",
            "tag.gpgsign=false",
            "tag.forceSignAnnotated=false",
            "core.autocrlf=false",
            f"init.defaultBranch={TRUNK}",
        )
        return [part for option in options for part in (CONFIG_FLAG, option)]

    def git(self, *, args: Sequence[str]) -> None:
        """One git command in the checkout (`-C A`); a failure is an assertion that names it."""
        done = subprocess.run(
            args=[GIT_PROGRAM, DIRECTORY_FLAG, str(self.checkout), *self.identity(), *args],
            env=git_env(),
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            stdin=subprocess.DEVNULL,
            timeout=GIT_TIMEOUT_SECONDS,
            check=False,
        )
        assert done.returncode == 0, f"git {' '.join(args)} failed in {self.checkout}: {describe(done=done)}"

    def build(self) -> Layout:
        assert shutil.which(cmd=GIT_PROGRAM) is not None, GIT_MISSING
        for source in SCRIPT_SOURCES:
            assert source.is_file(), MISSING_SOURCE.format(path=source)
        self.scripts.mkdir(parents=True)
        self.framework.mkdir()
        self.no_hooks.mkdir()
        self.git(args=INIT)
        for source in SCRIPT_SOURCES:
            shutil.copyfile(src=str(source), dst=str(self.scripts / source.name))
        return self

    def write_record(self, *, value: str) -> Path:
        """The root record in `A`'s git directory, which `git init` made its common directory, holding `value` in the
        `json.dumps` form of design D1: the record's path."""
        self.record.write_bytes(data=json.dumps(obj={ROOT_MEMBER: value}).encode(encoding=TEXT_ENCODING))
        return self.record

    def configure(self) -> Path:
        """A record naming `B`, a usable framework root."""
        return self.write_record(value=self.framework.as_posix())

    def seed_report_files(self) -> None:
        """A `CLAUDE.md` and a map in both `A` and `B`, all four of different sizes."""
        write_text(path=self.checkout / CLAUDE_FILE, text=sized_text(size=CHECKOUT_CLAUDE_BYTES))
        write_text(path=self.framework / CLAUDE_FILE, text=sized_text(size=ROOT_CLAUDE_BYTES))
        write_text(path=self.checkout / MAP_FILE, text=sized_text(size=CHECKOUT_MAP_BYTES))
        write_text(path=self.framework / MAP_FILE, text=sized_text(size=ROOT_MAP_BYTES))

    def seed_rules(self) -> None:
        """An unscoped and a `paths:`-scoped rule in both `A/.claude/rules` and `B/.claude/rules`, all four of
        different sizes."""
        write_text(path=self.checkout / UNSCOPED_RULE_FILE, text=sized_text(size=CHECKOUT_UNSCOPED_RULE_BYTES))
        write_text(path=self.framework / UNSCOPED_RULE_FILE, text=sized_text(size=ROOT_UNSCOPED_RULE_BYTES))
        write_text(path=self.checkout / SCOPED_RULE_FILE, text=scoped_text(size=CHECKOUT_SCOPED_RULE_BYTES))
        write_text(path=self.framework / SCOPED_RULE_FILE, text=scoped_text(size=ROOT_SCOPED_RULE_BYTES))

    def run(self, *, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        """`python -B A/scripts/memory_compile.py <args>` with `A` as the working directory, bounded, captured."""
        return subprocess.run(
            args=[sys.executable, NO_BYTECODE_FLAG, str(self.compiler), *args],
            cwd=str(self.checkout),
            capture_output=True,
            text=True,
            encoding=TEXT_ENCODING,
            errors=DECODE_ERRORS,
            stdin=subprocess.DEVNULL,
            timeout=CHILD_TIMEOUT_SECONDS,
            check=False,
        )


def load_by_path(*, name: str, path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The script at `path` loaded afresh, in `sys.modules` under `name` until the test ends."""
    spec = importlib.util.spec_from_file_location(name=name, location=path)
    assert spec is not None and spec.loader is not None, f"{path} cannot be loaded"
    module = importlib.util.module_from_spec(spec=spec)
    monkeypatch.setitem(dic=sys.modules, name=name, value=module)
    spec.loader.exec_module(module=module)
    return module


def count_framework_roots(
    *, accessor: ModuleType, monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]
) -> None:
    """Wrap `accessor.framework_roots` for the rest of the test in a counting stand-in that appends each call's keyword
    arguments to `calls` and delegates to the real function (AC-4.2). The accessor is asserted to have it first, so an
    accessor without the resolver fails on that assertion and is never patched."""
    assert hasattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS), MISSING_FRAMEWORK_ROOTS
    original: Callable[..., Any] = getattr(accessor, ATTRIBUTE_FRAMEWORK_ROOTS)

    def counting_framework_roots(*args: Any, **kwargs: Any) -> Any:
        calls.append(dict(kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(target=accessor, name=ATTRIBUTE_FRAMEWORK_ROOTS, value=counting_framework_roots)


def run_main_in_process(
    *, layout: Layout, args: Sequence[str], monkeypatch: pytest.MonkeyPatch, calls: List[Dict[str, Any]]
) -> object:
    """The copied `main` in-process with `A` as the working directory and `args` as its arguments, after the copied
    accessor is registered as `framework_settings` and its `framework_roots` wrapped by `count_framework_roots`: its
    return value, or its exit code. `sys.path` and `sys.argv` are restored when the test ends; no bytecode is
    written."""
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_PATH, value=list(sys.path))
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_DONT_WRITE_BYTECODE, value=True)
    accessor = load_by_path(name=ACCESSOR_MODULE_NAME, path=layout.accessor, monkeypatch=monkeypatch)
    count_framework_roots(accessor=accessor, monkeypatch=monkeypatch, calls=calls)
    compiler = load_by_path(
        name=f"{COMPILER_MODULE_PREFIX}{next(_LOAD_COUNT)}", path=layout.compiler, monkeypatch=monkeypatch
    )
    monkeypatch.chdir(path=layout.checkout)
    monkeypatch.setattr(target=sys, name=ATTRIBUTE_ARGV, value=[str(layout.compiler), *args])
    try:
        return compiler.main()
    except SystemExit as exit_request:
        return exit_request.code


# --- AC-2.1, AC-2.2: a configured checkout --------------------------------------------------------------------------


def test_ledger_add_from_a_configured_checkout_writes_the_framework_roots_ledger(tmp_path: Path) -> None:
    """AC-2.1 (design D7): `ledger add` started in `A`, whose record names `B`, appends its row to
    `B/docs/findings-ledger.md` and writes nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    layout.configure()
    before = snapshot(root=layout.checkout)
    done = layout.run(args=LEDGER_ADD)
    assert done.returncode == EXIT_OK, describe(done=done)
    written = changed(before=before, after=snapshot(root=layout.checkout))
    assert written == [], (
        f"ledger add from A wrote {written} in A; the row belongs in {layout.framework / LEDGER_FILE}\n"
        f"{describe(done=done)}"
    )
    ledger = lines_of(path=layout.framework / LEDGER_FILE)
    assert any(line.endswith(ROW_TAIL) for line in ledger), f"B's ledger holds no row ending {ROW_TAIL!r}: {ledger}"


def test_lesson_add_from_a_configured_checkout_writes_the_framework_roots_lessons(tmp_path: Path) -> None:
    """AC-2.1 (design D7): `lesson add` started in `A`, whose record names `B`, appends its entry to
    `B/docs/lessons-learned.md` and writes nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    layout.configure()
    before = snapshot(root=layout.checkout)
    done = layout.run(args=LESSON_ADD)
    assert done.returncode == EXIT_OK, describe(done=done)
    written = changed(before=before, after=snapshot(root=layout.checkout))
    assert written == [], (
        f"lesson add from A wrote {written} in A; the entry belongs in {layout.framework / LESSONS_FILE}\n"
        f"{describe(done=done)}"
    )
    lessons = lines_of(path=layout.framework / LESSONS_FILE)
    assert LESSON_LINE in lessons, f"B's lessons hold no {LESSON_LINE!r}: {lessons}"


def test_report_from_a_configured_checkout_measures_the_checkouts_claude_md_and_the_roots_map(
    tmp_path: Path,
) -> None:
    """AC-2.1, AC-2.2 (design D7): `report` started in `A`, whose record names `B`, measures `A`'s `CLAUDE.md`, the
    target's own state, and `B`'s `docs/forLLMConsumption.md`, the framework's map; it writes nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    layout.seed_report_files()
    layout.configure()
    before = snapshot(root=layout.checkout)
    done = layout.run(args=REPORT)
    assert done.returncode == EXIT_OK, describe(done=done)
    corpus = report_figure(output=done.stdout, row=CORPUS_ROW)
    assert corpus == CHECKOUT_CLAUDE_BYTES, (
        f"report measured {corpus} B of CLAUDE.md, not A's {CHECKOUT_CLAUDE_BYTES} B (B's is {ROOT_CLAUDE_BYTES} B)\n"
        f"{done.stdout}"
    )
    figure = report_figure(output=done.stdout, row=MAP_ROW)
    assert figure == ROOT_MAP_BYTES, (
        f"report measured {figure} B of the map, not B's {ROOT_MAP_BYTES} B (A's is {CHECKOUT_MAP_BYTES} B)\n"
        f"{done.stdout}"
    )
    assert changed(before=before, after=snapshot(root=layout.checkout)) == []


def test_report_from_a_configured_checkout_measures_the_checkouts_rules_not_the_roots(tmp_path: Path) -> None:
    """AC-2.2 (design D7): `report` started in `A`, whose record names `B`, counts the rules under `A/.claude/rules`,
    the unscoped one into the always-loaded corpus beside `A`'s `CLAUDE.md` and the `paths:`-scoped one into the
    scoped row, and none under `B/.claude/rules`; it writes nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    layout.seed_report_files()
    layout.seed_rules()
    layout.configure()
    before = snapshot(root=layout.checkout)
    done = layout.run(args=REPORT)
    assert done.returncode == EXIT_OK, describe(done=done)
    corpus = report_figure(output=done.stdout, row=CORPUS_ROW)
    expected_corpus = CHECKOUT_CLAUDE_BYTES + CHECKOUT_UNSCOPED_RULE_BYTES
    assert corpus == expected_corpus, (
        f"report measured {corpus} B of CLAUDE.md and the unscoped rules, not A's {CHECKOUT_CLAUDE_BYTES} B and "
        f"{CHECKOUT_UNSCOPED_RULE_BYTES} B ({expected_corpus} B); B's rule is {ROOT_UNSCOPED_RULE_BYTES} B\n"
        f"{done.stdout}"
    )
    scoped = report_figure(output=done.stdout, row=SCOPED_ROW)
    assert scoped == CHECKOUT_SCOPED_RULE_BYTES, (
        f"report measured {scoped} B of paths:-scoped rules, not A's {CHECKOUT_SCOPED_RULE_BYTES} B (B's is "
        f"{ROOT_SCOPED_RULE_BYTES} B)\n{done.stdout}"
    )
    assert changed(before=before, after=snapshot(root=layout.checkout)) == []


def test_the_age_pass_from_a_configured_checkout_rolls_into_the_framework_roots_archive(tmp_path: Path) -> None:
    """AC-2.1 (design D7): `ledger add` and `lesson add` started in `A`, whose record names `B`, roll `B`'s aged
    ledger row and aged lesson into `B/docs/archive/findings-ledger-<month>.md` and `lessons-learned-<month>.md`, out
    of `B`'s active files, and write nothing in `A`, no `A/docs/archive` included."""
    layout = Layout(base=tmp_path).build()
    write_text(path=layout.framework / LEDGER_FILE, text=AGED_LEDGER)
    write_text(path=layout.framework / LESSONS_FILE, text=AGED_LESSONS)
    layout.configure()
    before = snapshot(root=layout.checkout)
    for args in (LEDGER_ADD, LESSON_ADD):
        done = layout.run(args=args)
        assert done.returncode == EXIT_OK, describe(done=done)
    written = changed(before=before, after=snapshot(root=layout.checkout))
    assert written == [], f"the age pass from A wrote {written} in A; the archive is {layout.framework / ARCHIVE_DIR}"
    assert not (layout.checkout / ARCHIVE_DIR).exists(), f"{layout.checkout / ARCHIVE_DIR} was made"
    ledger_archive = lines_of(path=layout.framework / LEDGER_ARCHIVE_FILE)
    assert AGED_ROW in ledger_archive, f"B's {LEDGER_ARCHIVE_FILE} holds no {AGED_ROW!r}: {ledger_archive}"
    assert AGED_ROW not in lines_of(path=layout.framework / LEDGER_FILE)
    lessons_archive = lines_of(path=layout.framework / LESSONS_ARCHIVE_FILE)
    assert AGED_LESSON_HEADING in lessons_archive, (
        f"B's {LESSONS_ARCHIVE_FILE} holds no {AGED_LESSON_HEADING!r}: {lessons_archive}"
    )
    assert AGED_LESSON_HEADING not in lines_of(path=layout.framework / LESSONS_FILE)


def test_rule_incidents_from_a_configured_checkout_move_the_checkouts_rule_into_the_roots_archive(
    tmp_path: Path,
) -> None:
    """AC-2.1, AC-2.2 (design D7): `extract-rule-incidents --apply` started in `A`, whose record names `B`, moves the
    dated section of `A`'s rule into `B/docs/archive/rule-incidents/`, rewrites that rule alone in `A`, makes no
    `A/docs/archive`, and leaves `B`'s rule of the same name as it was."""
    layout = Layout(base=tmp_path).build()
    write_text(path=layout.checkout / DATED_RULE_FILE, text=dated_rule(heading=TARGET_INCIDENT_HEADING))
    root_rule = dated_rule(heading=ROOT_INCIDENT_HEADING)
    write_text(path=layout.framework / DATED_RULE_FILE, text=root_rule)
    layout.configure()
    before = snapshot(root=layout.checkout)
    done = layout.run(args=EXTRACT_RULE_INCIDENTS)
    assert done.returncode == EXIT_OK, describe(done=done)
    written = changed(before=before, after=snapshot(root=layout.checkout))
    assert written == [DATED_RULE_FILE], f"extract-rule-incidents wrote {written} in A\n{describe(done=done)}"
    assert not (layout.checkout / ARCHIVE_DIR).exists(), f"{layout.checkout / ARCHIVE_DIR} was made"
    assert TARGET_INCIDENT_HEADING not in lines_of(path=layout.checkout / DATED_RULE_FILE), describe(done=done)
    incidents = lines_of(path=layout.framework / RULE_INCIDENTS_FILE)
    assert TARGET_INCIDENT_HEADING in incidents, (
        f"B's {RULE_INCIDENTS_FILE} holds no {TARGET_INCIDENT_HEADING!r}: {incidents}\n{describe(done=done)}"
    )
    assert ROOT_INCIDENT_HEADING not in incidents, f"B's own rule was extracted: {incidents}"
    assert (layout.framework / DATED_RULE_FILE).read_bytes() == root_rule.encode(encoding=TEXT_ENCODING)


def test_search_from_a_configured_checkout_reads_the_framework_roots_archive(tmp_path: Path) -> None:
    """AC-2.1 (design D7, D8): `search` started in `A`, whose record names `B`, finds a line of
    `B/docs/archive/findings-ledger-<month>.md` and names that file relative to `B`, finds nothing that only
    `A/docs/archive` holds, and writes nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    write_text(path=layout.framework / LEDGER_ARCHIVE_FILE, text=f"{LEDGER_TABLE_HEAD}{ROOT_ARCHIVED_ROW}\n")
    write_text(path=layout.checkout / LEDGER_ARCHIVE_FILE, text=f"{LEDGER_TABLE_HEAD}{TARGET_ARCHIVED_ROW}\n")
    layout.configure()
    before = snapshot(root=layout.checkout)
    found = layout.run(args=(SEARCH, ROOT_ARCHIVE_TERM))
    assert found.returncode == EXIT_OK, f"search did not find B's archived row: {describe(done=found)}"
    hit = f"{SEARCH_HIT_PREFIX}{ROOT_ARCHIVED_ROW}"
    assert hit in found.stdout.splitlines(), f"search printed no {hit!r}: {describe(done=found)}"
    missed = layout.run(args=(SEARCH, TARGET_ARCHIVE_TERM))
    assert missed.returncode == EXIT_NO_HITS, f"search read A's archive: {describe(done=missed)}"
    hits = [line for line in missed.stdout.splitlines() if line.startswith(SEARCH_HIT_PREFIX)]
    assert hits == [], f"search printed A's archived row: {hits}"
    assert changed(before=before, after=snapshot(root=layout.checkout)) == []


# --- UB-1: a checkout without a root record -------------------------------------------------------------------------


def test_a_checkout_without_a_root_record_writes_and_measures_its_own_docs_as_today(tmp_path: Path) -> None:
    """UB-1 (design D3, D8): in `A`, whose git directory holds no root record, `ledger add` and `lesson add` write
    `A/docs` and name each file relative to `A` as today, `report` measures `A`'s map, and nothing is written in `B`."""
    layout = Layout(base=tmp_path).build()
    layout.seed_report_files()
    assert not layout.record.exists()
    framework_before = snapshot(root=layout.framework)
    ledger_run = layout.run(args=LEDGER_ADD)
    assert ledger_run.returncode == EXIT_OK, describe(done=ledger_run)
    ledger = lines_of(path=layout.checkout / LEDGER_FILE)
    assert any(line.endswith(ROW_TAIL) for line in ledger), f"A's ledger holds no row ending {ROW_TAIL!r}: {ledger}"
    printed = ledger_run.stdout.splitlines()
    assert any(line.startswith(LEDGER_SUMMARY_PREFIX) for line in printed), describe(done=ledger_run)
    lesson_run = layout.run(args=LESSON_ADD)
    assert lesson_run.returncode == EXIT_OK, describe(done=lesson_run)
    assert LESSON_LINE in lines_of(path=layout.checkout / LESSONS_FILE), describe(done=lesson_run)
    printed = lesson_run.stdout.splitlines()
    assert any(line.startswith(LESSONS_SUMMARY_PREFIX) for line in printed), describe(done=lesson_run)
    report_run = layout.run(args=REPORT)
    assert report_run.returncode == EXIT_OK, describe(done=report_run)
    assert report_figure(output=report_run.stdout, row=MAP_ROW) == CHECKOUT_MAP_BYTES, report_run.stdout
    assert report_figure(output=report_run.stdout, row=CORPUS_ROW) == CHECKOUT_CLAUDE_BYTES, report_run.stdout
    assert changed(before=framework_before, after=snapshot(root=layout.framework)) == []


# --- AC-3.1: a record naming no usable root -------------------------------------------------------------------------


def test_ledger_add_from_a_checkout_whose_root_is_missing_exits_2_naming_the_record_and_the_directory(
    tmp_path: Path,
) -> None:
    """AC-3.1 (design D3, D7): a record naming a missing directory makes `ledger add` exit 2 before it writes a
    framework file, with a message on standard error that names the record and that directory."""
    layout = Layout(base=tmp_path).build()
    record = layout.write_record(value=layout.missing.as_posix())
    checkout_before = snapshot(root=layout.checkout)
    framework_before = snapshot(root=layout.framework)
    done = layout.run(args=LEDGER_ADD)
    assert done.returncode == EXIT_REFUSED, f"a record naming a missing root: {describe(done=done)}"
    assert names_path(text=done.stderr, path=record), f"the record {record} is not named: {describe(done=done)}"
    assert names_path(text=done.stderr, path=layout.missing), (
        f"the directory {layout.missing} is not named: {describe(done=done)}"
    )
    assert changed(before=checkout_before, after=snapshot(root=layout.checkout)) == []
    assert changed(before=framework_before, after=snapshot(root=layout.framework)) == []
    assert not layout.missing.exists()


# --- AC-4.2: one resolution per run ---------------------------------------------------------------------------------


def test_main_resolves_the_framework_root_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-4.2 (design D3, D7): `main` of the copied `memory_compile.py`, run in `A` whose record names `B`, calls
    `framework_settings.framework_roots` once, and the row it writes lands in `B`, nothing in `A`."""
    layout = Layout(base=tmp_path).build()
    layout.configure()
    before = snapshot(root=layout.checkout)
    calls: List[Dict[str, Any]] = []
    code = run_main_in_process(layout=layout, args=LEDGER_ADD, monkeypatch=monkeypatch, calls=calls)
    streams = capsys.readouterr()
    assert len(calls) == 1, (
        f"main called framework_roots {len(calls)} times: {calls}\n--- stdout\n{streams.out}\n--- stderr\n{streams.err}"
    )
    assert code == EXIT_OK, f"exit {code}\n--- stdout\n{streams.out}\n--- stderr\n{streams.err}"
    ledger = lines_of(path=layout.framework / LEDGER_FILE)
    assert any(line.endswith(ROW_TAIL) for line in ledger), f"B's ledger holds no row ending {ROW_TAIL!r}: {ledger}"
    assert changed(before=before, after=snapshot(root=layout.checkout)) == []
