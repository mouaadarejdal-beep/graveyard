"""Shared acquisition and pinned identity inside an owned workspace."""

import re
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Self

from graveyard.git_process import AcquisitionError, AcquisitionLimits, GitProcess, RunBudget
from graveyard.repository_url import validate_repository_url
from graveyard.workspace import OwnedWorkspace

if TYPE_CHECKING:
    from graveyard.git_history import HistoryResult, HistorySettings

_OBJECT_ID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")


@dataclass(frozen=True)
class RepositoryIdentity:
    normalized_url: str
    owner: str
    repository: str

    def __post_init__(self):
        # Validate the serialized identity without stripping another .git suffix.
        if (
            not isinstance(self.owner, str)
            or not isinstance(self.repository, str)
            or re.fullmatch(r"[A-Za-z0-9-]+", self.owner) is None
            or re.fullmatch(r"[A-Za-z0-9_.-]+", self.repository) is None
            or self.repository in {".", ".."}
            or self.normalized_url != f"https://github.com/{self.owner}/{self.repository}"
        ):
            raise ValueError("Invalid repository identity.")

    @classmethod
    def from_url(cls, value: str) -> Self:
        normalized = validate_repository_url(value)
        owner, repository = normalized.removeprefix("https://github.com/").split("/")
        return cls(normalized, owner, repository)

    @property
    def transport_url(self) -> str:
        return self.normalized_url + ".git"


@dataclass(frozen=True)
class AcquisitionMetadata:
    identity: RepositoryIdentity
    commit_id: str | None
    resolved_ref: str | None
    acquired_at: datetime
    history: Literal["full", "limited", "unknown"]
    history_scope: str
    tracked_entries: int
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class _AcquiredRepository:
    """Internal lease: repository is usable only inside the acquisition context."""

    path: Path
    metadata: AcquisitionMetadata
    _git: GitProcess | None = field(default=None, repr=False, compare=False, kw_only=True)

    def analyze_history(self, settings: "HistorySettings") -> "HistoryResult":
        """Inspect this live lease using the acquisition's existing budget."""
        from graveyard.git_history import analyze_history

        if self._git is None or not self.path.is_dir():
            raise ValueError("History analysis requires a live acquired repository lease.")
        return analyze_history(self._git, self.path, self.metadata, settings)


class AcquisitionController:
    def __init__(self, workspace_parent: Path, limits: AcquisitionLimits | None = None):
        self.workspace_parent = workspace_parent
        self.limits = limits or AcquisitionLimits()
        self._active = threading.Lock()

    def acquire(self, identity: RepositoryIdentity) -> None:
        """Direct host acquisition is forbidden. Public jobs must enter the Fedora worker."""
        raise AcquisitionError("isolation_unavailable")

    @contextmanager
    def _acquire(
        self,
        identity: RepositoryIdentity,
        transport: Callable[[GitProcess, Path], None],
        cancellation: threading.Event | None = None,
        *,
        _budget: RunBudget | None = None,
    ) -> Iterator[_AcquiredRepository]:
        """Transport is supplied by application code inside the worker or by a trusted fixture."""
        if not isinstance(identity, RepositoryIdentity):
            raise ValueError("A validated repository identity is required.")
        if not self._active.acquire(blocking=False):
            raise AcquisitionError("busy")
        try:
            if _budget is not None and (
                _budget.limits != self.limits or _budget.cancellation is not cancellation
            ):
                raise ValueError("A shared budget must use the controller limits and cancellation.")
            budget = _budget or RunBudget(self.limits, cancellation or threading.Event())
            budget.check()
            with OwnedWorkspace(self.workspace_parent) as workspace:
                try:
                    git = GitProcess(workspace.path, budget)
                    repository = workspace.path / "repository"
                    transport(git, repository)
                    workspace.check_size(budget)
                    metadata = _identify(git, repository, identity)
                    workspace.check_size(budget)
                    budget.check()
                except OSError:
                    raise AcquisitionError("git_acquisition_failed") from None
                # Consumer errors are independent of acquisition and retain their type.
                yield _AcquiredRepository(repository, metadata, _git=git)
        finally:
            self._active.release()


def _identify(
    git: GitProcess, repository: Path, identity: RepositoryIdentity
) -> AcquisitionMetadata:
    ref_result = git.head_ref(repository)
    if ref_result.returncode not in (0, 1):
        raise AcquisitionError("invalid_repository")
    ref = ref_result.stdout.rstrip(b"\n") if ref_result.returncode == 0 else None
    if ref is not None and not ref.startswith(b"refs/heads/"):
        raise AcquisitionError("invalid_repository")
    # Escapes preserve unusual bytes for display without treating refs as paths.
    resolved_ref = ref.decode("utf-8", errors="backslashreplace") if ref else None
    head = git.resolve_head(repository)
    if head.returncode:
        if ref is None or git.refs(repository) or git.object_types(repository):
            raise AcquisitionError("invalid_repository")
        return AcquisitionMetadata(
            identity,
            None,
            resolved_ref,
            datetime.now(UTC),
            "limited",
            "empty",
            0,
            ("empty_history",),
        )
    object_id = head.stdout.strip()
    if _OBJECT_ID.fullmatch(object_id) is None:
        raise AcquisitionError("invalid_repository")
    commit = object_id.decode("ascii")
    shallow = git.shallow_state(repository)
    if shallow not in (b"true", b"false"):
        raise AcquisitionError("invalid_repository")
    git.verify_connectivity(repository)
    count = 0
    tree = git.tree(repository, commit)
    if tree and not tree.endswith(b"\0"):
        raise AcquisitionError("invalid_repository")
    for entry in tree.split(b"\0")[:-1]:
        git.budget.check()
        metadata, separator, path = entry.partition(b"\t")
        parts = metadata.split(b" ")
        if not separator or not path or len(parts) != 3 or not _OBJECT_ID.fullmatch(parts[2]):
            raise AcquisitionError("invalid_repository")
        if (parts[0], parts[1]) not in {
            (b"100644", b"blob"),
            (b"100755", b"blob"),
            (b"120000", b"blob"),
            (b"160000", b"commit"),
        }:
            raise AcquisitionError("invalid_repository")
        count += 1
        if count > git.budget.limits.max_tracked_files:
            raise AcquisitionError("file_limit")
    return AcquisitionMetadata(
        identity,
        commit,
        resolved_ref,
        datetime.now(UTC),
        "limited" if shallow == b"true" else "full",
        "ancestors_of_pinned_default_branch_commit",
        count,
        ("shallow_history",) if shallow == b"true" else (),
    )
