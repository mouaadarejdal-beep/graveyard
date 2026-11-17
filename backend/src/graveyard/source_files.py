"""Bounded object reads; repository paths are data, never filesystem destinations."""

import base64
import os
from dataclasses import dataclass
from pathlib import PurePosixPath

from graveyard.git_process import AcquisitionError

LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".ts": "TypeScript",
    ".mts": "TypeScript",
    ".jsx": "JSX",
    ".tsx": "TSX",
    ".java": "Java",
    ".html": "HTML",
    ".css": "CSS",
    ".c": "C",
    ".h": "C/C++",
    ".cpp": "C++",
    ".cc": "C++",
    ".hpp": "C++",
    ".md": "Markdown",
    ".txt": "Text",
    ".json": "JSON",
    ".rs": "Rust",
    ".go": "Go",
    ".rb": "Ruby",
    ".sh": "Shell",
}
EXCLUDED = {"vendor", "node_modules", "dist", "build", ".venv", "generated", ".git"}


@dataclass(frozen=True)
class SourceFile:
    path: str
    path_bytes_base64: str
    language: str
    text: str | None
    reason: str | None


def language_for_path(path: str) -> str:
    return LANGUAGES.get(PurePosixPath(path).suffix.lower(), "Other")


def read_sources(acquired, max_file_bytes=2 * 1024 * 1024, max_total_bytes=25 * 1024 * 1024):
    for value in (max_file_bytes, max_total_bytes):
        if type(value) is not int or value <= 0:
            raise ValueError("Source byte limits must be positive integers.")
    if acquired.metadata.commit_id is None:
        return ()
    git = acquired._git
    raw = git.sized_tree(acquired.path, acquired.metadata.commit_id)
    if raw and not raw.endswith(b"\0"):
        raise AcquisitionError("invalid_repository")
    files = []
    used = 0
    for record in raw.split(b"\0")[:-1]:
        git.budget.check()
        header, _, path = record.partition(b"\t")
        mode, kind, oid, size = header.split()
        display = path.decode("utf-8", "backslashreplace")
        parts = PurePosixPath(display)
        language = language_for_path(display)
        reason = None
        content = None
        if mode not in (b"100644", b"100755") or kind != b"blob":
            reason = "non_regular_file"
        elif any(part.lower() in EXCLUDED for part in parts.parts) or ".min." in parts.name:
            reason = "generated_or_vendor"
        elif int(size) > max_file_bytes:
            reason = "file_size_limit"
        elif used + int(size) > max_total_bytes:
            reason = "source_byte_limit"
        else:
            used += int(size)
            blob = git.blob(acquired.path, oid.decode("ascii"))
            if len(blob) != int(size):
                raise AcquisitionError("invalid_repository")
            if b"\0" in blob:
                reason = "binary"
            elif blob.startswith(b"version https://git-lfs.github.com/spec/v1"):
                reason = "lfs_pointer"
            else:
                try:
                    content = blob.decode("utf-8")
                except UnicodeDecodeError:
                    reason = "unsupported_encoding"
        files.append(
            SourceFile(display, base64.b64encode(path).decode(), language, content, reason)
        )
    return tuple(files)


def raw_path(source: SourceFile) -> str:
    return os.fsdecode(base64.b64decode(source.path_bytes_base64))
