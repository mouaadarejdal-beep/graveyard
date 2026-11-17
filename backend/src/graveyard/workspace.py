"""Owned temporary directories with symlink-resistant cleanup on supported Linux."""

import os
import secrets
import shutil
import stat
from contextlib import closing
from pathlib import Path

from graveyard.git_process import AcquisitionError, RunBudget


class OwnedWorkspace:
    """The caller supplies an application-owned, private parent directory."""

    def __init__(self, parent: Path):
        self.parent = parent.absolute()
        self.path: Path | None = None
        self._parent_fd: int | None = None
        self._identity: tuple[int, int] | None = None
        self._name = "run-" + secrets.token_hex(16)

    def __enter__(self):
        if not shutil.rmtree.avoids_symlink_attacks:
            raise AcquisitionError("workspace_failed")
        created = False
        try:
            self._parent_fd = os.open(self.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            info = os.fstat(self._parent_fd)
            if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
                raise OSError("Workspace parent must be private.")
            os.mkdir(self._name, mode=0o700, dir_fd=self._parent_fd)
            created = True
            info = os.stat(self._name, dir_fd=self._parent_fd, follow_symlinks=False)
            self._identity = (info.st_dev, info.st_ino)
            self.path = self.parent / self._name
            return self
        except OSError:
            self._close_parent()
            error = AcquisitionError("workspace_failed")
            # If creation succeeded but identity capture failed, don't guess which
            # directory is safe to delete. Disclose the possible residual run.
            error.cleanup_failed = created
            raise error from None

    def check_size(self, budget: RunBudget) -> None:
        """Checkpoint observation only: not a hard quota or transfer-byte limit."""
        size = 0
        root_fd = None

        def fail(error):
            raise error

        try:
            if self._parent_fd is None:
                raise OSError("Workspace is closed.")
            root_fd = os.open(
                self._name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=self._parent_fd
            )
            info = os.fstat(root_fd)
            if (info.st_dev, info.st_ino) != self._identity:
                raise OSError("Run directory identity changed.")
            with closing(
                os.fwalk(".", dir_fd=root_fd, follow_symlinks=False, onerror=fail)
            ) as entries:
                for _, directories, files, directory_fd in entries:
                    budget.check()
                    for name in directories + files:
                        budget.check()
                        info = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                        size += info.st_size
                        if size > budget.limits.max_workspace_bytes:
                            raise AcquisitionError("workspace_limit")
        except OSError:
            raise AcquisitionError("workspace_failed") from None
        finally:
            if root_fd is not None:
                os.close(root_fd)

    def cleanup(self) -> None:
        if self._parent_fd is None:
            return
        try:
            info = os.stat(self._name, dir_fd=self._parent_fd, follow_symlinks=False)
            if not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino) != self._identity:
                raise OSError("Run directory identity changed.")
            shutil.rmtree(self._name, dir_fd=self._parent_fd)
        except OSError:
            raise AcquisitionError("cleanup_failed") from None
        finally:
            self._close_parent()

    def _close_parent(self) -> None:
        if self._parent_fd is not None:
            os.close(self._parent_fd)
            self._parent_fd = None

    def __exit__(self, error_type, error, traceback):
        try:
            self.cleanup()
        except AcquisitionError:
            if isinstance(error, AcquisitionError):
                error.cleanup_failed = True
            else:
                raise
