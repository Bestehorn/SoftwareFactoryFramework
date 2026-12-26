"""The issue-filing gate (gate_filing): 0 = allow the command, 2 = block it.

A corpus-style suite in both directions over REAL body files written under `tmp_path`. The gate must read the
body-file argument as the shell passes it to the wrapper: a quoted path (every absolute path in a checkout whose
directory name holds a space needs quotes — measured as a block of a provenance-complete create call), a path
with a space, an `=`-joined value, the `-F` / `--description-file` spellings, a flag that the title merely
MENTIONS (measured as a fail-open of a provenance-free body), the LAST occurrence of a repeated flag (argparse
and pflag keep it), and only the first create call's own words when a later chained command — after `&&`, `;`,
`|` or an unquoted newline — passes a flag of its own. A create word counts only where it stands on its own: a
double-quoted `"create-issue"` is still the create call, while `call issues/create-issue-artifact` creates no issue.
`Origin: framework-release`, the update issue's own value (#93 design D1), is allowed in the body the update steps
render, written here as text because this suite is installed where `src/payload/` does not exist; every other
provenance decision stays as it was. The hold issue's body (#95 design D7) is allowed the same way, also as text.
Standard library + pytest only; Python 3.9 compatible.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import List, Sequence, Tuple

import pytest

import gate_filing
import hooklib

HOOKS_DIR = Path(__file__).resolve().parent.parent
ALLOW = 0
BLOCK = 2

GOOD = "good.md"
BAD = "bad.md"
SPAWNED = "spawned.md"
MISSING = "missing.md"
#: Provenance-free body files whose names hold a character `shlex` treats specially by default: `#` starts a
#: comment and `+` is no word character. Bash passes each name whole, and so does the wrapper's parser.
HASH_NAMED = "notes#1.md"
PLUS_NAMED = "bad+1.md"
#: A directory whose name carries a space, as a real checkout path does; its files are named absolute and quoted.
SPACED_DIR = "Code Workspace"

PROVENANCE_COMPLETE = (
    "A body that carries every required provenance line.\n"
    "Origin: human-request\n"
    "Subject: process\n"
    "Filing-rationale: HUMAN-REQUEST — test\n"
)
PROVENANCE_FREE = "A plain issue body with no provenance lines at all.\n"
SPAWNED_WITHOUT_FROM = "Origin: spawned-discovery\nSubject: process\nFiling-rationale: OUT-OF-SCOPE — test\n"

BLOCK_MARKER = "BLOCKED by issue-filing-gate"
NOT_READABLE_MARKER = "is not readable from here"
INDIRECT_MARKER = "assembled from a source this hook cannot read"
NOT_READABLE_VALUE_RE = re.compile(r"--body-file '(?P<value>[^']*)' is not readable from here")

CREATE = 'python scripts/github_wrapper.py create-issue --title "t"'
TITLE_MENTION = 'python scripts/github_wrapper.py create-issue --title "fix --body-file parsing"'
COMMENT = "python scripts/github_wrapper.py comment-issue 5"
#: A `call` whose operation id holds `create-issue` inside a longer word: it creates an artifact, never an issue.
CALL_CREATE_ISSUE_ARTIFACT = "python scripts/github_wrapper.py call issues/create-issue-artifact --path issue_number=5"
INLINE_PROVENANCE = '--body "Origin: human-request\nSubject: process\nFiling-rationale: HUMAN-REQUEST — test"'
#: The trailing comment's apostrophe is an unclosed single quote, so `shlex` raises on the whole command.
APOSTROPHE_COMMENT = "  # don't"


def decide(command: str, tmp_path: Path) -> hooklib.Decision:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    ctx = hooklib.Context(
        hooklib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=Path(HOOKS_DIR), cwd=Path(tmp_path)
    )
    return gate_filing.run(ctx)


def _write(path: Path, text: str) -> None:
    """UTF-8 with LF line ends, written as bytes so the platform cannot rewrite them."""
    path.write_bytes(text.encode("utf-8"))


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """The project directory (`tmp_path`, the gate's process cwd) holding every readable body file, relative
    names at its top and quoted absolute names inside a subdirectory whose name carries a space. `missing.md`
    is deliberately never written."""
    spaced = tmp_path / SPACED_DIR
    spaced.mkdir()
    for directory in (tmp_path, spaced):
        _write(directory / GOOD, PROVENANCE_COMPLETE)
        _write(directory / BAD, PROVENANCE_FREE)
    _write(tmp_path / SPAWNED, SPAWNED_WITHOUT_FROM)
    _write(tmp_path / HASH_NAMED, PROVENANCE_FREE)
    _write(tmp_path / PLUS_NAMED, PROVENANCE_FREE)
    return tmp_path


def render(template: str, project: Path) -> str:
    """Fill `{good}`, `{bad}` and `{missing}` with the POSIX absolute paths inside the spaced subdirectory."""
    spaced = project / SPACED_DIR
    return template.format(
        good=(spaced / GOOD).as_posix(), bad=(spaced / BAD).as_posix(), missing=(spaced / MISSING).as_posix()
    )


def assert_verified_allow(decision: hooklib.Decision, command: str) -> None:
    """An allow that VERIFIED the provenance: exit 0 and neither fail-open note."""
    assert decision.exit_code == ALLOW, f"wrongly refused: {command!r}\n{decision.stderr}"
    assert NOT_READABLE_MARKER not in decision.stderr, decision.stderr
    assert INDIRECT_MARKER not in decision.stderr, decision.stderr


def assert_block(decision: hooklib.Decision, command: str) -> None:
    assert decision.exit_code == BLOCK, f"not blocked: {command!r}\n{decision.stderr}"
    assert BLOCK_MARKER in decision.stderr, decision.stderr


# ---------------------------------------------------------------------------------------------------------
# the ALLOW direction: a provenance-complete body file in every spelling the shell accepts
# ---------------------------------------------------------------------------------------------------------

ALLOW_TEMPLATES = (
    ("double-quoted-absolute-path-with-space", CREATE + ' --body-file "{good}"'),
    ("single-quoted-absolute-path-with-space", CREATE + " --body-file '{good}'"),
    ("equals-joined-double-quoted", CREATE + ' --body-file="{good}"'),
    ("equals-joined-unquoted-relative", CREATE + " --body-file=" + GOOD),
    ("unquoted-relative", CREATE + " --body-file " + GOOD),
    ("gh-dash-F-double-quoted", 'gh issue create --title "t" -F "{good}"'),
    ("gh-dash-F-unquoted-relative", "gh issue create -t t -F " + GOOD),
    ("glab-description-file-double-quoted", 'glab issue create --title "t" --description-file "{good}"'),
    # a REAL backslash then a REAL newline: bash's unquoted line continuation, removed before the words are split
    (
        "backslash-newline-continuation",
        "python scripts/github_wrapper.py create-issue --title t \\\n--body-file " + GOOD,
    ),
    ("backslash-crlf-continuation", CREATE + " --body-file \\\r\n" + GOOD),
    ("issue-create-split-by-continuation", "gh issue \\\ncreate --title t -F " + GOOD),
    ("repeated-flag-last-provenance-complete", CREATE + ' --body-file "{bad}" --body-file "{good}"'),
    (
        "then-and-chained-comment-call-provenance-free",
        CREATE + " --body-file " + GOOD + " && " + COMMENT + " --body-file " + BAD,
    ),
    (
        "then-semicolon-chained-git-commit-dash-F-provenance-free",
        CREATE + " --body-file " + GOOD + "; git commit -F " + BAD,
    ),
    (
        "then-or-chained-comment-provenance-free",
        CREATE + " --body-file " + GOOD + " || " + COMMENT + " --body-file " + BAD,
    ),
    ("then-piped-to-tee-dash-F-provenance-free", CREATE + " --body-file " + GOOD + " | tee -F " + BAD),
    # a REAL newline with no backslash before it: a command separator, not a continuation
    (
        "then-newline-separated-comment-provenance-free",
        CREATE + " --body-file " + GOOD + "\n" + COMMENT + " --body-file " + BAD,
    ),
    ("redirect-2-to-1-then-flag", CREATE + " 2>&1 --body-file " + GOOD),
    (
        "gh-chained-gh-comment-provenance-free",
        'gh issue create --title "t" -F ' + GOOD + " && gh issue comment 5 -F " + BAD,
    ),
    ("create-issue-inside-a-longer-word-reads-all-words", "python my-create-issue-tool.py --body-file " + GOOD),
    (
        "create-after-a-pipe",
        "python render.py | python scripts/github_wrapper.py create-issue -t t --body-file " + GOOD,
    ),
    ("inline-provenance-in-body", CREATE + " " + INLINE_PROVENANCE),
    ("inline-provenance-and-a-provenance-free-file", CREATE + " " + INLINE_PROVENANCE + " --body-file " + BAD),
)


@pytest.mark.parametrize("template", [t for _, t in ALLOW_TEMPLATES], ids=[i for i, _ in ALLOW_TEMPLATES])
def test_a_provenance_complete_body_is_allowed_in_every_spelling(project: Path, template: str) -> None:
    command = render(template, project)
    assert_verified_allow(decide(command, project), command)


@pytest.mark.parametrize(
    "command",
    [
        "python scripts/github_wrapper.py get-issue 569",
        "python scripts/github_wrapper.py comment-issue 5 --body-file " + BAD,
        'grep -n "create-issue --body-file" scripts/github_wrapper.py',
        'echo "gh issue create -F body.md"',
        "git grep -n 'issue create' -- .claude",
        "",
        CALL_CREATE_ISSUE_ARTIFACT + " -f name=plan -f body=text",
    ],
    ids=[
        "non-create-wrapper-call",
        "comment-call-with-provenance-free-file",
        "grep",
        "echo",
        "git-grep",
        "empty",
        "call-create-issue-artifact",
    ],
)
def test_a_command_that_creates_nothing_is_allowed_without_a_note(project: Path, command: str) -> None:
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert decision.stderr == ""


def test_a_non_string_command_reads_as_empty_and_is_allowed(project: Path) -> None:
    payload = {"tool_name": "Bash", "tool_input": {"command": ["gh", "issue", "create"]}}
    ctx = hooklib.Context(hooklib.Payload.parse(json.dumps(payload)), environ={}, hooks_dir=HOOKS_DIR, cwd=project)
    assert gate_filing.run(ctx).exit_code == ALLOW


# ---------------------------------------------------------------------------------------------------------
# the ALLOW direction, fail-open: a body this gate cannot read is allowed WITH the note that says so
# ---------------------------------------------------------------------------------------------------------


def test_a_quoted_missing_file_fails_open_and_names_the_value_without_its_quotes(project: Path) -> None:
    command = render(CREATE + ' --body-file "{missing}"', project)
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    named = NOT_READABLE_VALUE_RE.search(decision.stderr)
    assert named is not None, decision.stderr
    assert named.group("value") == (project / SPACED_DIR / MISSING).as_posix()
    assert '"' not in named.group("value")


def test_an_unquoted_missing_file_fails_open(project: Path) -> None:
    decision = decide(CREATE + " --body-file " + MISSING, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert f"--body-file '{MISSING}' {NOT_READABLE_MARKER}" in decision.stderr


@pytest.mark.parametrize(
    "command",
    [
        CREATE + ' --body "$(cat notes.md)"',
        CREATE + ' --body "$BODY"',
        CREATE + " --body \"$(cat <<'EOF'\nplain\nEOF\n)\"",
    ],
    ids=["command-substitution", "variable", "heredoc"],
)
def test_an_indirectly_assembled_body_fails_open_with_the_indirect_note(project: Path, command: str) -> None:
    decision = decide(command, project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert INDIRECT_MARKER in decision.stderr


@pytest.mark.parametrize(
    "template",
    [
        CREATE + ' --body-file "{good}',
        'python scripts/github_wrapper.py create-issue --title "unterminated --body-file',
        CREATE + " --body-file <(python render.py)",
    ],
    ids=[
        "unclosed-double-quote-around-the-value",
        "standalone-flag-at-the-end-of-an-unclosed-quote",
        "process-substitution-is-read-as-a-file-name",
    ],
)
def test_a_body_file_value_this_gate_cannot_resolve_fails_open(project: Path, template: str) -> None:
    """an unsplittable command's quoted or absent value, or a value that names no file, is the not-readable note"""
    decision = decide(render(template, project), project)
    assert decision.exit_code == ALLOW, decision.stderr
    assert NOT_READABLE_MARKER in decision.stderr


# ---------------------------------------------------------------------------------------------------------
# the BLOCK direction: a provenance-free body the gate CAN read, however the flag is spelled or placed
# ---------------------------------------------------------------------------------------------------------

BLOCK_TEMPLATES = (
    ("double-quoted-absolute-path-with-space", CREATE + ' --body-file "{bad}"'),
    ("single-quoted-absolute-path-with-space", CREATE + " --body-file '{bad}'"),
    ("equals-joined-double-quoted", CREATE + ' --body-file="{bad}"'),
    ("equals-joined-unquoted-relative", CREATE + " --body-file=" + BAD),
    ("unquoted-relative", CREATE + " --body-file " + BAD),
    ("gh-dash-F-unquoted", "gh issue create --title t -F " + BAD),
    ("glab-description-file-quoted", 'glab issue create --title "t" --description-file "{bad}"'),
    ("issue-create-split-by-continuation", "gh issue \\\ncreate --title t -F " + BAD),
    ("repeated-flag-last-provenance-free", CREATE + ' --body-file "{good}" --body-file "{bad}"'),
    (
        "then-and-chained-comment-provenance-complete",
        CREATE + ' --body-file "{bad}" && ' + COMMENT + ' --body-file "{good}"',
    ),
    (
        "then-and-chained-second-create-provenance-complete",
        CREATE + ' --body-file "{bad}" && ' + CREATE + ' --body-file "{good}"',
    ),
    (
        "then-newline-separated-comment-provenance-complete",
        CREATE + " --body-file " + BAD + "\n" + COMMENT + ' --body-file "{good}"',
    ),
    (
        "then-piped-comment-provenance-complete",
        CREATE + " --body-file " + BAD + " | " + COMMENT + " --body-file " + GOOD,
    ),
    ("good-then-redirect-2-to-1-then-last-flag-bad", CREATE + ' --body-file "{good}" 2>&1 --body-file ' + BAD),
    ("name-with-hash", CREATE + " --body-file " + HASH_NAMED),
    ("name-with-plus", CREATE + " --body-file " + PLUS_NAMED),
    ("title-mentions-the-flag-real-body-provenance-free", TITLE_MENTION + " --body-file " + BAD),
    ("title-mentions-the-flag-no-body-file", TITLE_MENTION + ' --body "plain text"'),
    ("inline-body-without-provenance", CREATE + ' --body "plain text"'),
    # a quote is no word character: the double-quoted create word is the create call the shell passes
    ("quoted-create-word", 'python scripts/github_wrapper.py "create-issue" --title "t" --body "plain text"'),
    ("no-body-at-all", "gh issue create --title t"),
    ("flag-as-the-last-word", CREATE + " --body-file"),
    (
        "repeated-flag-last-as-last-word-after-provenance-complete-file",
        CREATE + " --body-file " + GOOD + " --body-file",
    ),
    ("create-after-a-pipe", "python render.py | python scripts/github_wrapper.py create-issue -t t --body-file " + BAD),
    ("second-line-starts-with-a-text-tool", CREATE + " --body-file " + BAD + "\ngrep -n x y"),
    # the fallback for a command shlex cannot split: the last unquoted value, a flag only as a standalone token
    ("unsplittable-provenance-free-file", CREATE + " --body-file " + BAD + APOSTROPHE_COMMENT),
    (
        "unsplittable-repeated-flag-last-provenance-free",
        CREATE + " --body-file " + GOOD + " --body-file " + BAD + APOSTROPHE_COMMENT,
    ),
    ("unsplittable-dash-F-inside-a-label-is-no-flag", CREATE + " --label wip-F " + GOOD + APOSTROPHE_COMMENT),
    (
        "unsplittable-body-file-inside-a-label-is-no-flag",
        CREATE + " --label wip--body-file --body plain" + APOSTROPHE_COMMENT,
    ),
)


@pytest.mark.parametrize("template", [t for _, t in BLOCK_TEMPLATES], ids=[i for i, _ in BLOCK_TEMPLATES])
def test_a_readable_provenance_free_body_is_blocked(project: Path, template: str) -> None:
    command = render(template, project)
    assert_block(decide(command, project), command)


def test_a_spawned_origin_without_spawned_from_is_blocked_naming_the_line(project: Path) -> None:
    decision = decide(CREATE + " --body-file " + SPAWNED, project)
    assert_block(decision, SPAWNED)
    assert "missing required provenance line(s): Spawned-from:" in decision.stderr


def test_the_refusal_names_every_missing_line_and_the_rule(project: Path) -> None:
    decision = decide(CREATE + ' --body "plain text"', project)
    assert_block(decision, "plain")
    assert "Origin: Subject: Filing-rationale:" in decision.stderr
    assert "issue-filing-discipline.md" in decision.stderr
    assert "issue-intake agent" in decision.stderr, "the refusal names the delegate that emits the lines"


def test_a_crlf_payload_is_read_like_an_lf_one(project: Path) -> None:
    assert_block(decide(CREATE + " --body-file " + BAD + "\r\necho done\r\n", project), BAD)
    good = CREATE + " --body-file " + GOOD + "\r\n" + COMMENT + " --body-file " + BAD + "\r\n"
    assert_verified_allow(decide(good, project), good)


# ---------------------------------------------------------------------------------------------------------
# the body-file reader on its own: which words decide
# ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "command, expected",
    [
        (CREATE + ' --body-file "a b/c.md"', (True, "a b/c.md")),
        (CREATE + " --body-file=a.md", (True, "a.md")),
        (CREATE + " -F a.md -F b.md", (True, "b.md")),
        (CREATE + " -F a.md && x -F b.md", (True, "a.md")),
        (CREATE + " -F a.md\nx -F b.md", (True, "a.md")),
        (CREATE + " 2>&1 -F a.md", (True, "a.md")),
        (CREATE + " &>log -F a.md", (True, "a.md")),
        (CREATE + " --body-file", (False, "")),
        (CREATE + " --body x", (False, "")),
        ("x -F a.md", (True, "a.md")),
        (TITLE_MENTION + " --body x", (False, "")),
        (CREATE + " -F a.md  # don't", (True, "a.md")),
        (CREATE + ' -F "a.md', (True, "")),
        ('python scripts/github_wrapper.py create-issue --title "unterminated --body-file', (True, "")),
        (CREATE + " --label wip-F a.md  # don't", (False, "")),
    ],
    ids=[
        "quoted-with-space",
        "equals-joined",
        "last-of-two",
        "chained-command-flag-ignored",
        "newline-separated-flag-ignored",
        "redirection-ampersand-separates-nothing",
        "ampersand-redirect-separates-nothing",
        "trailing-flag-has-no-value",
        "no-flag",
        "no-create-word-reads-all-words",
        "title-mention-is-no-flag",
        "fallback-last-unquoted-value",
        "fallback-quoted-value-is-present-but-unknown",
        "fallback-standalone-flag-without-value-is-present-but-unknown",
        "fallback-flag-inside-a-label-is-no-flag",
    ],
)
def test_bodyfile_argument_reads_the_words_the_shell_passes(command: str, expected: "tuple[bool, str]") -> None:
    assert gate_filing._bodyfile_argument(command) == expected


# ---------------------------------------------------------------------------------------------------------
# #93 design D1: `Origin: framework-release`, the update issue's own value; every other decision unchanged
# ---------------------------------------------------------------------------------------------------------

ORIGIN_HUMAN_REQUEST = "human-request"
ORIGIN_SPAWNED_DISCOVERY = "spawned-discovery"
ORIGIN_SPAWNED_RESIDUAL = "spawned-residual"
ORIGIN_AGENT_SWEEP = "agent-sweep"
ORIGIN_FRAMEWORK_RELEASE = "framework-release"
#: The four Origin values the gate accepted before #93; the spawned ones need a `Spawned-from:` line.
EARLIER_ORIGINS = (ORIGIN_HUMAN_REQUEST, ORIGIN_SPAWNED_DISCOVERY, ORIGIN_SPAWNED_RESIDUAL, ORIGIN_AGENT_SWEEP)
SPAWNED_ORIGINS = (ORIGIN_SPAWNED_DISCOVERY, ORIGIN_SPAWNED_RESIDUAL)
RATIONALE_RESEARCH = "RESEARCH"
RATIONALE_DESIGN_OPTIONS = "DESIGN-OPTIONS"
RATIONALE_OUT_OF_SCOPE = "OUT-OF-SCOPE"
RATIONALE_HUMAN_REQUEST = "HUMAN-REQUEST"
#: The only four Filing-rationale values the gate accepts (UB-2).
RATIONALES = (RATIONALE_RESEARCH, RATIONALE_DESIGN_OPTIONS, RATIONALE_OUT_OF_SCOPE, RATIONALE_HUMAN_REQUEST)
#: Rationale words the gate refuses: the new Origin value is no rationale (#93 DL-007).
REFUSED_RATIONALES = ("FRAMEWORK-RELEASE", "framework-release", "DUPLICATE", "NONE")
#: The Origin values the refused rationales are tried with: an earlier one, and the new one (#93 DL-007).
REFUSED_RATIONALE_ORIGINS = (ORIGIN_HUMAN_REQUEST, ORIGIN_FRAMEWORK_RELEASE)
LINE_ORIGIN = "Origin:"
LINE_SUBJECT = "Subject:"
LINE_SPAWNED_FROM = "Spawned-from:"
LINE_RATIONALE = "Filing-rationale:"
SUBJECT_PROCESS = "process"
SPAWNED_FROM_ISSUE = "#93"
RATIONALE_REASON = "— test"
UNCHANGED_BODY_LEAD = "A body for the cases the update issue's Origin value leaves unchanged.\n"
MISSING_LINES_PREFIX = "missing required provenance line(s): "
LINE_END = "\n"

#: Design D5's body as `scripts/framework_update_issue.py` renders it in `ask` mode for two releases crossed, the
#: second's message holding a backtick fence and a `/close` line, so its fence is four backticks long.
FRAMEWORK_RELEASE_ORIGIN_LINE = "Origin: framework-release"
FRAMEWORK_RELEASE_SUBJECT_LINE = "Subject: process"
FRAMEWORK_RELEASE_RATIONALE_LINE = (
    "Filing-rationale: HUMAN-REQUEST — update.mode ask files one issue per framework release"
)
FRAMEWORK_RELEASE_BODY = (
    f"{FRAMEWORK_RELEASE_ORIGIN_LINE}\n"
    f"{FRAMEWORK_RELEASE_SUBJECT_LINE}\n"
    f"{FRAMEWORK_RELEASE_RATIONALE_LINE}\n"
    "\n"
    "## Ask\n"
    "\n"
    "Apply framework release v2026.12.24 to this project, on the branch framework-update-v2026.12.24. The trunk has "
    "v2026.12.20.\n"
    "\n"
    "## Releases crossed\n"
    "\n"
    "### v2026.12.21\n"
    "\n"
    "```\n"
    "Name ci runs --sha and issue search in the remaining callers\n"
    "```\n"
    "\n"
    "### v2026.12.24\n"
    "\n"
    "````\n"
    "One framework-update issue per release across machines\n"
    "```\n"
    "python scripts/framework_update_issue.py file\n"
    "```\n"
    "/close\n"
    "````\n"
)
#: Each provenance line of the framework-release body: (the name a refusal gives it, the line).
FRAMEWORK_RELEASE_LINES = (
    (LINE_ORIGIN, FRAMEWORK_RELEASE_ORIGIN_LINE),
    (LINE_SUBJECT, FRAMEWORK_RELEASE_SUBJECT_LINE),
    (LINE_RATIONALE, FRAMEWORK_RELEASE_RATIONALE_LINE),
)
FRAMEWORK_RELEASE_FILE = "framework-release.md"
FRAMEWORK_RELEASE_CREATE = 'python scripts/github_wrapper.py create-issue --title "Framework update to v2026.12.24"'
LABEL_FRAMEWORK_UPDATE = "framework-update"


def provenance_lines(*, origin: str, rationale: str) -> List[Tuple[str, str]]:
    """The provenance lines of a body for `origin`, each as (the name a refusal gives it, the line): `Spawned-from:`
    after a spawned origin."""
    lines = [(LINE_ORIGIN, f"{LINE_ORIGIN} {origin}")]
    if origin in SPAWNED_ORIGINS:
        lines.append((LINE_SPAWNED_FROM, f"{LINE_SPAWNED_FROM} {SPAWNED_FROM_ISSUE}"))
    lines.append((LINE_SUBJECT, f"{LINE_SUBJECT} {SUBJECT_PROCESS}"))
    lines.append((LINE_RATIONALE, f"{LINE_RATIONALE} {rationale} {RATIONALE_REASON}"))
    return lines


def body_of(*, lines: Sequence[Tuple[str, str]]) -> str:
    return UNCHANGED_BODY_LEAD + "".join(f"{line}{LINE_END}" for _, line in lines)


def decide_body(*, project: Path, name: str, body: str) -> Tuple[str, hooklib.Decision]:
    """The create call whose body file `name` in the project holds `body`, and the gate's decision on it."""
    _write(path=project / name, text=body)
    command = CREATE + " --body-file " + name
    return command, decide(command=command, tmp_path=project)


def missing_lines(*, stderr: str) -> List[str]:
    """The line names a refusal's first line gives as missing."""
    first = stderr.splitlines()[0] if stderr else ""
    return first.partition(MISSING_LINES_PREFIX)[2].split()


def refusal_origin_line(*, stderr: str) -> str:
    """The `Origin:` line of the provenance lines a refusal tells the filer to add."""
    found = [line.strip() for line in stderr.splitlines() if line.strip().startswith(f"{LINE_ORIGIN} ")]
    assert len(found) == 1, stderr
    return found[0]


def assert_each_line_is_required(*, project: Path, stem: str, body: str, lines: Sequence[Tuple[str, str]]) -> None:
    """UB-1: `body` without any one of its provenance `lines` is refused, the refusal naming that line."""
    for index, (name, line) in enumerate(lines):
        without = body.replace(f"{line}{LINE_END}", "", 1)
        assert without != body, f"{line!r} is no line of the body"
        command, decision = decide_body(project=project, name=f"{stem}-without-{index}.md", body=without)
        assert_block(decision=decision, command=command)
        assert name in missing_lines(stderr=decision.stderr), decision.stderr


def assert_rationale_refused(*, project: Path, name: str, origin: str, rationale: str) -> None:
    """UB-2: a body whose Filing-rationale is not one of the four is refused naming that line."""
    body = body_of(lines=provenance_lines(origin=origin, rationale=rationale))
    command, decision = decide_body(project=project, name=name, body=body)
    assert_block(decision=decision, command=command)
    assert LINE_RATIONALE in missing_lines(stderr=decision.stderr), decision.stderr


def test_framework_release_body_is_allowed(project: Path) -> None:
    """AC-1.6 (#93 design D1, D5): the create call the update steps make, its body file holding the body design D5
    renders, is allowed after the gate has read its provenance, from a quoted absolute path with a space and from a
    relative one. The body is this test's own text: the installed hooks suite has no `src/payload/` to import from."""
    spaced = project / SPACED_DIR / FRAMEWORK_RELEASE_FILE
    _write(path=spaced, text=FRAMEWORK_RELEASE_BODY)
    _write(path=project / FRAMEWORK_RELEASE_FILE, text=FRAMEWORK_RELEASE_BODY)
    for body_file in (f'"{spaced.as_posix()}"', FRAMEWORK_RELEASE_FILE):
        command = f"{FRAMEWORK_RELEASE_CREATE} --body-file {body_file} --labels {LABEL_FRAMEWORK_UPDATE}"
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)


def test_other_origins_and_rationales_unchanged(project: Path) -> None:
    """UB-1, UB-2 (#93 design D1): the four earlier Origin values still pass with each of the four rationale values, a
    spawned one with its Spawned-from line; a body without any one of its provenance lines, the framework-release
    body included, is still refused naming that line; a rationale outside the four is refused for the new Origin
    value too; and the refusal's Origin line lists framework-release beside the four earlier values."""
    for origin in EARLIER_ORIGINS:
        for rationale in RATIONALES:
            body = body_of(lines=provenance_lines(origin=origin, rationale=rationale))
            command, decision = decide_body(project=project, name=f"{origin}-{rationale}.md", body=body)
            assert_verified_allow(decision=decision, command=command)
        lines = provenance_lines(origin=origin, rationale=RATIONALE_HUMAN_REQUEST)
        assert_each_line_is_required(project=project, stem=origin, body=body_of(lines=lines), lines=lines)
    assert_each_line_is_required(
        project=project, stem=ORIGIN_FRAMEWORK_RELEASE, body=FRAMEWORK_RELEASE_BODY, lines=FRAMEWORK_RELEASE_LINES
    )
    for origin in REFUSED_RATIONALE_ORIGINS:
        for index, rationale in enumerate(REFUSED_RATIONALES):
            name = f"refused-{origin}-{index}.md"
            assert_rationale_refused(project=project, name=name, origin=origin, rationale=rationale)
    command = CREATE + " --body-file " + BAD
    decision = decide(command=command, tmp_path=project)
    assert_block(decision=decision, command=command)
    origin_line = refusal_origin_line(stderr=decision.stderr)
    for origin in (*EARLIER_ORIGINS, ORIGIN_FRAMEWORK_RELEASE):
        assert origin in origin_line, f"the refusal's Origin line {origin_line!r} does not list {origin}"


# ---------------------------------------------------------------------------------------------------------
# #95 design D7: the hold issue `/framework-update hold` creates when no update issue is open
# ---------------------------------------------------------------------------------------------------------

#: Design D7's `HOLD_BODY`, the body of the issue titled `Framework updates held`, as text: the installed hooks
#: suite has no `src/payload/` to import it from.
HOLD_ORIGIN_LINE = "Origin: human-request"
HOLD_SUBJECT_LINE = "Subject: process"
HOLD_RATIONALE_LINE = (
    "Filing-rationale: HUMAN-REQUEST — /framework-update hold holds every framework update until "
    "/framework-update release"
)
HOLD_BODY = (
    f"{HOLD_ORIGIN_LINE}\n"
    f"{HOLD_SUBJECT_LINE}\n"
    f"{HOLD_RATIONALE_LINE}\n"
    "\n"
    "## Hold\n"
    "\n"
    "While this issue is open with the label framework-update-hold, no machine takes or merges a framework update.\n"
    "`/framework-update release` closes it.\n"
)
HOLD_FILE = "framework-updates-held.md"
HOLD_CREATE = 'python scripts/github_wrapper.py create-issue --title "Framework updates held"'
LABEL_FRAMEWORK_UPDATE_HOLD = "framework-update-hold"


def test_hold_issue_body_is_allowed(project: Path) -> None:
    """AC-3.4 (#95 design D7): the create call `/framework-update hold` makes when no update issue is open, labelled
    `framework-update-hold` alone and its body file holding `HOLD_BODY`, is allowed after the gate has read its
    provenance, from a quoted absolute path with a space and from a relative one."""
    spaced = project / SPACED_DIR / HOLD_FILE
    _write(path=spaced, text=HOLD_BODY)
    _write(path=project / HOLD_FILE, text=HOLD_BODY)
    for body_file in (f'"{spaced.as_posix()}"', HOLD_FILE):
        command = f"{HOLD_CREATE} --body-file {body_file} --labels {LABEL_FRAMEWORK_UPDATE_HOLD}"
        assert_verified_allow(decision=decide(command=command, tmp_path=project), command=command)
