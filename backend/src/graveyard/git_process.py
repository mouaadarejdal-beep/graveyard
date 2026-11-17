"""Bounded Git operations shared by offline fixtures and the isolated scan process."""

import math
import os
import selectors
import shutil
import signal
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

CLONE_OPTIONS = (
    "clone",
    "--no-checkout",
    "--single-branch",
    "--no-tags",
    "--no-recurse-submodules",
)

_MESSAGES = {
    "isolation_unavailable": "Public acquisition is disabled until worker isolation is verified.",
    "public_unavailable": "The repository is unavailable or requires authentication.",
    "network_failed": "The HTTPS connection to GitHub failed.",
    "redirect_refused": "GitHub redirected the request. Enter the canonical repository URL.",
    "transfer_limit": "The repository exceeded the Git transfer budget.",
    "worker_failed": "The restricted worker stopped before producing a valid report.",
    "busy": "Another acquisition is active; retry after it finishes.",
    "cancelled": "Repository acquisition was cancelled.",
    "timeout": "Repository acquisition exceeded its time budget.",
    "output_limit": "Repository acquisition exceeded its subprocess output budget.",
    "workspace_limit": "Repository acquisition exceeded its observed workspace budget.",
    "file_limit": "Repository acquisition exceeded its tracked-file budget.",
    "git_unavailable": "The trusted Git executable is unavailable.",
    "git_acquisition_failed": "Git could not acquire or inspect the repository.",
    "invalid_repository": "The acquired repository has invalid or incomplete Git metadata.",
    "workspace_failed": "A private acquisition workspace could not be created or inspected.",
    "cleanup_failed": "The owned acquisition workspace could not be safely removed.",
    "termination_failed": "The acquisition process could not be reaped within the grace period.",
}


class AcquisitionError(Exception):
    """Stable, input-independent diagnostics; never retain raw Git stderr."""

    def __init__(self, code: str):
        super().__init__(_MESSAGES[code])
        self.code = code
        self.cleanup_failed = code == "cleanup_failed"
        self.termination_failed = code == "termination_failed"

    def as_dict(self) -> dict[str, str | bool]:
        """Safe structured failure; a timeout is a failed run with code 'timeout'."""
        return {
            "status": "cancelled" if self.code == "cancelled" else "failed",
            "code": self.code,
            "message": str(self),
            "cleanup_failed": self.cleanup_failed,
            "termination_failed": self.termination_failed,
        }


@dataclass(frozen=True)
class AcquisitionLimits:
    wall_seconds: float = 120.0
    termination_grace_seconds: float = 1.0
    max_output_bytes: int = 5 * 1024 * 1024
    max_workspace_bytes: int = 512 * 1024 * 1024
    max_tracked_files: int = 10_000

    def __post_init__(self):
        for value in (self.wall_seconds, self.termination_grace_seconds):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError("Time budgets must be finite and positive.")
        if self.termination_grace_seconds >= self.wall_seconds:
            raise ValueError("The termination reserve must be smaller than the wall budget.")
        for value in (self.max_output_bytes, self.max_workspace_bytes, self.max_tracked_files):
            if type(value) is not int or value <= 0:
                raise ValueError("Size and count budgets must be positive integers.")


class RunBudget:
    """One deadline and combined stdout/stderr byte counter for the whole run."""

    def __init__(self, limits: AcquisitionLimits, cancellation: threading.Event):
        self.limits = limits
        self.cancellation = cancellation
        self.deadline = time.monotonic() + limits.wall_seconds
        self.output_bytes = 0

    def check(self) -> None:
        if self.cancellation.is_set():
            raise AcquisitionError("cancelled")
        if time.monotonic() >= self.deadline - self.limits.termination_grace_seconds:
            raise AcquisitionError("timeout")

    def account_output(self, size: int) -> None:
        self.output_bytes += size
        if self.output_bytes > self.limits.max_output_bytes:
            raise AcquisitionError("output_limit")


@dataclass(frozen=True)
class GitResult:
    returncode: int
    stdout: bytes


class GitProcess:
    """Application-owned command adapter. All protocols are denied by default."""

    def __init__(self, workspace: Path, budget: RunBudget):
        executable = shutil.which("git", path=os.defpath)
        if executable is None:
            raise AcquisitionError("git_unavailable")
        self.executable = str(Path(executable).resolve())
        self.workspace = workspace
        self.budget = budget
        self.home = workspace / "home"
        self.template = workspace / "empty-template"
        self.hooks = workspace / "empty-hooks"
        for directory in (self.home, self.template, self.hooks):
            directory.mkdir(mode=0o700)
        self.environment = {
            "PATH": os.defpath,
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home),
            "TMPDIR": str(workspace),
            "LANG": "C",
            "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_SYSTEM": os.devnull,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ATTR_NOSYSTEM": "1",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "/bin/false",
            "SSH_ASKPASS": "/bin/false",
            "GIT_LFS_SKIP_SMUDGE": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_PAGER": "cat",
        }
        self.configuration = (
            "protocol.allow=never",
            "credential.helper=",
            "http.followRedirects=false",
            "http.sslVerify=true",
            "http.proxy=",
            "submodule.recurse=false",
            "fetch.recurseSubmodules=false",
            "fetch.fsckObjects=true",
            "transfer.fsckObjects=true",
            "gc.auto=0",
            "maintenance.auto=false",
            "core.fsmonitor=false",
            f"core.hooksPath={self.hooks}",
            f"core.attributesFile={os.devnull}",
            f"init.templateDir={self.template}",
        )

    def _clone(
        self,
        source: str,
        destination: Path,
        *,
        depth: int | None = None,
        fixture_configuration: tuple[str, ...] = (),
    ) -> None:
        """Clone with fixed safe options; transport remains denied by default.

        The isolated worker supplies its fixed loopback broker. Trusted fixtures use file.
        This is not a user-facing local-path or remote-acquisition entry point.
        """
        if depth is not None and (type(depth) is not int or depth <= 0):
            raise ValueError("Clone depth must be a positive integer.")
        depth_arguments = (f"--depth={depth}",) if depth is not None else ()
        self._git(
            (
                *CLONE_OPTIONS,
                "--no-local",
                f"--template={self.template}",
                *depth_arguments,
                "--",
                source,
                str(destination),
            ),
            self.workspace,
            fixture_configuration=fixture_configuration,
        )

    def _git(
        self,
        arguments: tuple[str, ...],
        cwd: Path,
        *,
        check: bool = True,
        fixture_configuration: tuple[str, ...] = (),
    ) -> GitResult:
        # Only application code supplies command-specific overrides.
        argv = [self.executable, "--no-pager"]
        for setting in self.configuration + fixture_configuration:
            argv.extend(("-c", setting))
        result = self._execute([*argv, *arguments], cwd)
        if check and result.returncode:
            raise AcquisitionError("git_acquisition_failed")
        return result

    def _execute(self, argv: list[str], cwd: Path) -> GitResult:
        """Run trusted application arguments, counting both streams incrementally."""
        return run_bounded(argv, cwd, self.environment, self.budget, self._stop)

    def _stop(self, process: subprocess.Popen) -> None:
        stop_group(process, self.budget.limits.termination_grace_seconds)

    def resolve_head(self, repository: Path) -> GitResult:
        return self._git(
            ("rev-parse", "--verify", "--end-of-options", "HEAD^{commit}"),
            repository,
            check=False,
        )

    def head_ref(self, repository: Path) -> GitResult:
        return self._git(("symbolic-ref", "--quiet", "HEAD"), repository, check=False)

    def refs(self, repository: Path) -> bytes:
        return self._git(("for-each-ref", "--format=%(objectname)"), repository).stdout

    def object_types(self, repository: Path) -> bytes:
        return self._git(
            ("cat-file", "--batch-all-objects", "--batch-check=%(objecttype)"), repository
        ).stdout

    def shallow_state(self, repository: Path) -> bytes:
        return self._git(("rev-parse", "--is-shallow-repository"), repository).stdout.strip()

    def verify_connectivity(self, repository: Path) -> None:
        self._git(("fsck", "--connectivity-only", "--no-dangling"), repository)

    def tree(self, repository: Path, commit: str) -> bytes:
        return self._git(("ls-tree", "-r", "-z", "--full-tree", commit), repository).stdout

    def history_commits(self, repository: Path, commit: str, limit: int) -> bytes:
        return self._git(
            ("rev-list", "--topo-order", f"--max-count={limit}", commit, "--"), repository
        ).stdout

    def commit_data(self, repository: Path, commit: str) -> bytes:
        return self._git(("cat-file", "commit", commit), repository).stdout

    def changed_paths(self, repository: Path, commit: str) -> bytes:
        return self._git(
            (
                "diff-tree",
                "--root",
                "--no-commit-id",
                "--name-status",
                "-r",
                "-z",
                "--no-renames",
                "--no-ext-diff",
                "--no-textconv",
                commit,
                "--",
            ),
            repository,
        ).stdout

    def sized_tree(self, repository: Path, commit: str) -> bytes:
        return self._git(("ls-tree", "-r", "-l", "-z", "--full-tree", commit), repository).stdout

    def blob(self, repository: Path, oid: str) -> bytes:
        return self._git(("cat-file", "blob", oid), repository).stdout

    def blame(self, repository: Path, commit: str, path: str) -> bytes:
        return self._git(
            (
                "--literal-pathspecs",
                "blame",
                "--line-porcelain",
                "--root",
                "--no-textconv",
                commit,
                "--",
                path,
            ),
            repository,
        ).stdout


def run_bounded(argv, cwd, environment, budget, stop=None):
    if stop is None:

        def stop(process):
            stop_group(process, budget.limits.termination_grace_seconds)

    budget.check()
    try:
        process = subprocess.Popen(
            argv,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            close_fds=True,
            start_new_session=True,
        )
    except OSError:
        raise AcquisitionError("git_acquisition_failed") from None
    output = bytearray()
    failure = None
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ, True)
            selector.register(process.stderr, selectors.EVENT_READ, False)
            while selector.get_map() or process.poll() is None:
                budget.check()
                for key, _ in selector.select(timeout=0.02):
                    chunk = os.read(key.fd, 64 * 1024)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    budget.account_output(len(chunk))
                    if key.data:
                        output.extend(chunk)
        return GitResult(process.returncode, bytes(output))
    except BaseException as error:
        failure = error
        raise
    finally:
        # Also stop same-group descendants when their parent exited first.
        try:
            stop(process)
        except AcquisitionError:
            if isinstance(failure, AcquisitionError):
                failure.termination_failed = True
            else:
                raise
        finally:
            process.stdout.close()
            process.stderr.close()


def stop_group(process, grace):
    # TERM and KILL share one reserve, rather than each spending a full one.
    deadline = time.monotonic() + grace
    try:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=grace / 2)
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait(timeout=max(0, deadline - time.monotonic()))
    except (OSError, subprocess.TimeoutExpired):
        raise AcquisitionError("termination_failed") from None
