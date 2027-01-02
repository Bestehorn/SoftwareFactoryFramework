"""The exceptions of the GitLab wrapper package: one hierarchy under ``GitLabAPIError``.

``GitLabAPIError(message, status_code=0, details=None)`` keeps the signature of the skeleton wrapper's exception, so
``gitlab_wrapper.py`` still maps each of them to exit code 1, except ``GitLabProjectRefusedError`` and its subclass
``GitLabNoCommitRefusedError`` (issue #172 design C3, issue #191 design C4, issue #186 design C4), which it maps to 2,
the latter also when a claim handler raises it after its read of the claims project. ``status_code`` is the HTTP status
of the response that caused the error, 0 when no response did (a refused value, a connection failure); ``details``
carries the raw response body, never the request or its credential.
"""

from __future__ import annotations

from typing import Any


class GitLabAPIError(RuntimeError):
    """A GitLab request the wrapper refuses to send, or a response it reports as a failure."""

    def __init__(self, message: str, status_code: int = 0, details: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.details = details


class GitLabRateLimitError(GitLabAPIError):
    """``429`` on every attempt, after the transport's retries are spent."""


class GitLabGraphQLResponseError(GitLabAPIError):
    """A GraphQL response carrying top-level ``errors``, or a mutation payload whose ``errors`` list is non-empty."""


class GitLabClaimError(GitLabAPIError):
    """An ``issue start`` claim that is refused, or that the re-read does not confirm."""


class GitLabProjectRefusedError(GitLabAPIError):
    """A configured ``project_id`` the test marker refuses: while the interpreter runs with ``-X sff_test_marker``,
    one that is not a ``<namespace>/sff-test-*`` path. It is raised before any request is sent."""


class GitLabNoCommitRefusedError(GitLabProjectRefusedError):
    """A verb the no-commit install refuses (issue #172 design C3): in a clone whose mode record holds ``no-commit``, a
    write to the target's tracker, an approval, a merge or an enqueue; a merge request whose disclosure answer is not
    ``not-required``; or a mode record ``install_mode`` cannot read. It is raised before any request is sent and before
    the merge steward starts.

    It is also the refusal of a team's claims place (issue #191 design C4): a claim verb or the list verb whose claims
    place the test marker refuses (no ``<namespace>/sff-test-*`` path) or whose text names the target, raised by the
    entry script before any request; and, where exactly one of the claims place and the target is a numeric ID, one
    whose read of the claims project (``tenant-scale#retrieve-a-project``) answers the target, or no integer ``id`` or
    string ``path_with_namespace`` to compare, raised by the claim handler after that one read and before any write.

    It is also each refusal of the companion route (issue #186 design C4, § Error handling), raised by the entry
    script for a tracker verb in companion mode: before any request, a companion checkout that cannot be named (not
    the top of a git checkout, no ``origin``, or an ``origin`` naming no project on ``gitlab.hostname``'s host or the
    target ``origin``'s), a companion the test marker refuses (no ``<namespace>/sff-test-*`` path), a tracker-write
    ``call`` naming another project than the companion, and a configured ``project_id`` that is the companion's path;
    after the two identity reads and before any write, a companion whose ``id`` is the target's, and one whose reads
    fail, answer no integer ``id``, or answer a ``path_with_namespace`` its ``origin`` does not hold."""
