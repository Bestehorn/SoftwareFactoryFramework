"""The comment marker (issue #97, design.md D1): one text, shipped byte for byte as ``github_api/comment_marker.py``
and ``gitlab_api/comment_marker.py``.

Every issue, pull-request and merge-request comment the framework posts or edits ends with one hidden line, the comment
marker ``MARKER``, an HTML comment the forges keep in the stored body and do not show. It lets a later fleet component
tell a comment the framework wrote from a person's, even when both are posted with one login: ``carries_marker`` is
that reader. The marker is the text's last line, after a blank line (``SEPARATOR``), so no ``^``-anchored reader of a
record line and no inline Markdown sees it. ``marked_text`` adds it, once, to a text that holds a character other than
white space and does not carry it yet; ``marked_members`` does that to the ``body`` member of a comment write's body.
The comment marker is not the forge test marker (``sff_test_marker``), and it is no proof of authorship.

A project installs only its host's package, so neither package can import the other: this module imports the standard
library only, nothing of either package and nothing relative, and ``test_github_api_comment_marker.py`` asserts that
the two files are one text. The merge steward, a standalone script, carries its own copy of the constants and of
``marked_text`` (D3), which that test pins to this ``MARKER``.

Standard library only; Python 3.9.
"""

from __future__ import annotations

from typing import Any, Dict, Mapping

#: The comment marker: one HTML comment on one line that names the framework (AC-1.2).
MARKER = "<!-- software-factory-framework -->"
#: What stands between a text and the comment marker appended to it: a blank line.
SEPARATOR = "\n\n"
#: The body member of every comment write on both forges, the one ``marked_members`` marks.
FIELD_BODY = "body"


def carries_marker(*, body: str) -> bool:
    """Whether the comment body ``body`` carries the comment marker, that is, ``MARKER`` occurs in it anywhere.

    The comment marker is no proof of authorship: anyone can type it, so no consumer may treat a body that carries it
    as written by the framework. The author login stays the only identity.
    """
    return MARKER in body


def marked_text(*, text: str) -> str:
    """The marked text of ``text``: ``text`` itself when it carries the comment marker or holds only white space,
    else ``text``, ``SEPARATOR`` and ``MARKER``, the marker occurring in it once and ``text`` otherwise unchanged."""
    if carries_marker(body=text) or not text.strip():
        return text
    return text + SEPARATOR + MARKER


def marked_members(*, members: Mapping[str, Any]) -> Dict[str, Any]:
    """A new ``dict`` of the members of a comment write's body: the ``FIELD_BODY`` member, when it is a ``str``, is its
    marked text (``marked_text``); an absent or non-``str`` ``FIELD_BODY`` and every other member are copied as given.
    ``members`` itself is left as it was."""
    marked = dict(members)
    body = marked.get(FIELD_BODY)
    if isinstance(body, str):
        marked[FIELD_BODY] = marked_text(text=body)
    return marked
