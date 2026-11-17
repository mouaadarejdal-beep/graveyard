"""Language-independent, current-path Git evidence for trusted fixture leases.

No source blobs, worktree files, rename inference, or repository code are read/run.
The caller must keep the acquisition context open throughout this operation.
"""

import base64
import math
import re
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from graveyard.contributors import CommitTouch, identify_author
from graveyard.git_process import AcquisitionError, GitProcess
from graveyard.repository_acquisition import AcquisitionMetadata

_OID = re.compile(rb"(?:[0-9a-f]{40}|[0-9a-f]{64})")
_COMMITTER = re.compile(rb"committer [^\n]*> (-?[0-9]+) [+-][0-9]{4}")
METHOD = "git-current-path-nonmerge-v1"
LIMITATIONS = (
    "historical_activity_not_file_quality",
    "current_path_only_no_rename_or_copy_following",
    "merge_only_changes_not_counted",
    "committer_dates_are_unverified_metadata",
)


@dataclass(frozen=True)
class HistorySettings:
    reference_time: datetime
    threshold_days: float = 365.0
    max_commits: int = 1_000
    max_path_visits: int = 100_000

    def __post_init__(self):
        if not isinstance(self.reference_time, datetime) or self.reference_time.utcoffset() is None:
            raise ValueError("Reference time must be timezone-aware.")
        object.__setattr__(self, "reference_time", self.reference_time.astimezone(UTC))
        if (
            type(self.threshold_days) not in (int, float)
            or not math.isfinite(self.threshold_days)
            or self.threshold_days <= 0
        ):
            raise ValueError("Inactivity threshold must be finite and positive.")
        for limit in (self.max_commits, self.max_path_visits):
            if type(limit) is not int or limit <= 0:
                raise ValueError("History work limits must be positive integers.")


@dataclass(frozen=True)
class FileHistory:
    path: str
    path_bytes_base64: str
    mode: str
    eligible: bool
    status: str
    evidence_basis: str
    last_observed_commit: str | None
    last_observed_at: str | None
    inactivity_days: float | None
    tombstone: bool | None
    warnings: tuple[str, ...]
    touches: tuple[CommitTouch, ...] = ()
    traversal_complete: bool = True


@dataclass(frozen=True)
class HistoryResult:
    repository_url: str
    commit_id: str | None
    resolved_ref: str | None
    history_scope: str
    history: str
    status: str
    reference_time: str
    threshold_days: float
    max_commits: int
    max_path_visits: int
    commits_examined: int
    path_visits: int
    boundary_commits: tuple[str, ...]
    files: tuple[FileHistory, ...]
    warnings: tuple[str, ...]
    method: str = METHOD
    limitations: tuple[str, ...] = LIMITATIONS

    def as_dict(self) -> dict:
        """JSON-ready component evidence, not the future whole-report schema."""
        result = asdict(self)
        eligible = [entry for entry in self.files if entry.eligible]
        result["counts"] = {
            "tracked": len(self.files),
            "eligible": len(eligible),
            "evaluable": sum(entry.inactivity_days is not None for entry in eligible),
            "unknown": sum(entry.inactivity_days is None for entry in eligible),
            "tombstones": sum(entry.tombstone is True for entry in eligible),
            "skipped": len(self.files) - len(eligible),
        }
        return result


@dataclass(frozen=True)
class _Commit:
    parents: tuple[str, ...]
    timestamp: datetime | None
    changes: dict[bytes, bytes]
    boundary: bool
    touch: CommitTouch


def _object_id(raw: bytes) -> str:
    if _OID.fullmatch(raw) is None:
        raise AcquisitionError("invalid_repository")
    return raw.decode("ascii")


def _tree(git: GitProcess, repository: Path, commit: str) -> dict[bytes, str]:
    raw = git.tree(repository, commit)
    if raw and not raw.endswith(b"\0"):
        raise AcquisitionError("invalid_repository")
    entries = {}
    for record in raw.split(b"\0")[:-1]:
        git.budget.check()
        metadata, separator, path = record.partition(b"\t")
        parts = metadata.split(b" ")
        if not separator or len(parts) != 3 or not path or path in entries:
            raise AcquisitionError("invalid_repository")
        mode, kind, oid = parts
        _object_id(oid)
        if (mode, kind) not in {
            (b"100644", b"blob"),
            (b"100755", b"blob"),
            (b"120000", b"blob"),
            (b"160000", b"commit"),
        }:
            raise AcquisitionError("invalid_repository")
        entries[path] = mode.decode("ascii")
        if len(entries) > git.budget.limits.max_tracked_files:
            raise AcquisitionError("file_limit")
    return entries


def _commit(git: GitProcess, repository: Path, oid: str, visible: set[str]) -> _Commit:
    header = git.commit_data(repository, oid).split(b"\n\n", 1)[0].split(b"\n")
    parents = tuple(_object_id(line[7:]) for line in header if line.startswith(b"parent "))
    dates = [line for line in header if line.startswith(b"committer ")]
    match = _COMMITTER.fullmatch(dates[0]) if len(dates) == 1 else None
    timestamp = None
    if match:
        try:
            timestamp = datetime.fromtimestamp(int(match[1]), UTC)
        except (ValueError, OverflowError, OSError):
            pass
    # A shallow root still contains real parents in the raw commit object.
    # Do not manufacture an add by diffing such a boundary against an empty tree.
    boundary = any(parent not in visible for parent in parents)
    changes = {}
    if not boundary and len(parents) <= 1:
        raw = git.changed_paths(repository, oid)
        fields = raw.split(b"\0")[:-1]
        if (raw and not raw.endswith(b"\0")) or len(fields) % 2:
            raise AcquisitionError("invalid_repository")
        for status, path in zip(fields[::2], fields[1::2], strict=True):
            git.budget.check()
            if status not in (b"A", b"M", b"D", b"T") or not path or path in changes:
                raise AcquisitionError("invalid_repository")
            changes[path] = status
    return _Commit(parents, timestamp, changes, boundary, identify_author(oid, header))


def _skip_reason(path: bytes, mode: str) -> str | None:
    if any(part.lower() == b".git" for part in path.split(b"/")):
        return "git_metadata"
    if mode == "120000":
        return "symlink"
    if mode == "160000":
        return "submodule"
    return None


def analyze_history(
    git: GitProcess,
    repository: Path,
    metadata: AcquisitionMetadata,
    settings: HistorySettings,
) -> HistoryResult:
    """Use only the pinned commit; Git failures retain safe structured diagnostics.

    Regular tracked blobs (including binary/vendor/generated/LFS-pointer blobs)
    receive metadata-only Git analysis. Source eligibility is a separate concern.
    """
    git.budget.check()
    warnings = set(metadata.warnings)
    history = metadata.history
    entries = {}
    graph = {}
    if metadata.commit_id is not None:
        commit = _object_id(metadata.commit_id.encode("ascii"))
        entries = _tree(git, repository, commit)
        shallow = git.shallow_state(repository)
        if shallow not in (b"true", b"false"):
            raise AcquisitionError("invalid_repository")
        if shallow == b"true":
            warnings.add("shallow_history")
            history = "limited"
        ids = [
            _object_id(line)
            for line in git.history_commits(
                repository, commit, settings.max_commits + 1
            ).splitlines()
        ]
        if not ids or ids[0] != commit or len(ids) != len(set(ids)):
            raise AcquisitionError("invalid_repository")
        if len(ids) > settings.max_commits:
            warnings.add("commit_limit")
            history = "limited"
        ids = ids[: settings.max_commits]
        visible = set(ids)
        for oid in ids:
            git.budget.check()
            graph[oid] = _commit(git, repository, oid, visible)
        if len(ids) == 1:
            warnings.add("single_commit_history")
    else:
        history = "limited"
        warnings.add("empty_history")
    boundaries = tuple(sorted(oid for oid, item in graph.items() if item.boundary))
    if boundaries:
        warnings.add("incomplete_history")
        history = "limited"

    files = []
    visits = 0
    for path, mode in sorted(entries.items()):
        git.budget.check()
        skipped = _skip_reason(path, mode)
        notes = set()
        best = None
        invalid_time = False
        work_limited = False
        touches = []
        if not skipped:
            if history != "full":
                notes.add("incomplete_history")
            pending = [metadata.commit_id]
            seen = set()
            while pending:
                git.budget.check()
                oid = pending.pop()
                if oid in seen or oid not in graph:
                    continue
                if visits >= settings.max_path_visits:
                    work_limited = True
                    notes.add("path_visit_limit")
                    warnings.add("path_visit_limit")
                    break
                visits += 1
                seen.add(oid)
                item = graph[oid]
                if item.boundary:
                    notes.add("history_boundary")
                change = item.changes.get(path)
                # D terminates a path absent on this parent branch. A stops at
                # its current incarnation, excluding unrelated earlier reuse.
                if change in (b"A", b"M", b"T"):
                    touches.append(item.touch)
                    if item.timestamp is None or item.timestamp > settings.reference_time:
                        invalid_time = True
                        notes.add("unusable_committer_time")
                    else:
                        candidate = (item.timestamp, oid)
                        if best is None or candidate > best:
                            best = candidate
                if change not in (b"A", b"D"):
                    pending.extend(reversed(item.parents))
        evaluable = best is not None and not invalid_time and not work_limited
        elapsed = (settings.reference_time - best[0]).total_seconds() if evaluable else None
        if skipped:
            notes.add(skipped)
        elif best is None:
            notes.add("no_usable_history")
        files.append(
            FileHistory(
                path=path.decode("utf-8", errors="backslashreplace"),
                path_bytes_base64=base64.b64encode(path).decode("ascii"),
                mode=mode,
                eligible=not skipped,
                status="skipped" if skipped else "incomplete" if notes else "completed",
                evidence_basis="observed_in_history" if best else "unknown",
                last_observed_commit=best[1] if best else None,
                last_observed_at=best[0].isoformat() if best else None,
                inactivity_days=elapsed / 86400 if elapsed is not None else None,
                tombstone=elapsed > settings.threshold_days * 86400
                if elapsed is not None
                else None,
                warnings=tuple(sorted(notes)),
                touches=tuple(sorted(touches, key=lambda touch: touch.commit_id)),
                traversal_complete=not work_limited,
            )
        )
    git.budget.check()
    return HistoryResult(
        repository_url=metadata.identity.normalized_url,
        commit_id=metadata.commit_id,
        resolved_ref=metadata.resolved_ref,
        history_scope=metadata.history_scope,
        history=history,
        status="partial"
        if history != "full" or any(entry.status == "incomplete" for entry in files)
        else "completed",
        reference_time=settings.reference_time.isoformat(),
        threshold_days=settings.threshold_days,
        max_commits=settings.max_commits,
        max_path_visits=settings.max_path_visits,
        commits_examined=len(graph),
        path_visits=visits,
        boundary_commits=boundaries,
        files=tuple(files),
        warnings=tuple(sorted(warnings)),
    )
