"""Trusted synthetic repositories and local transport, never exposed by the app."""

import json
import shlex
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path

from graveyard.git_process import AcquisitionLimits, GitProcess, RunBudget
from graveyard.repository_acquisition import AcquisitionController, RepositoryIdentity


@dataclass
class RepositoryFixture:
    path: Path
    head: str | None
    marker: Path
    git: GitProcess


def make_repository(parent: Path, *, commits: int = 2, hostile: bool = False) -> RepositoryFixture:
    root = Path(tempfile.mkdtemp(prefix="fixture-", dir=parent))
    runtime = root / "runtime"
    runtime.mkdir(mode=0o700)
    git = GitProcess(runtime, RunBudget(AcquisitionLimits(), threading.Event()))
    source = root / "source"
    git._git(("init", "--initial-branch=trunk", str(source)), root)
    marker = root / "executed"
    script = f"#!/bin/sh\nprintf executed > {shlex.quote(str(marker))}\n"
    for index in range(commits):
        (source / "sample.txt").write_text(f"Synthetic version {index}\n")
        if hostile:
            (source / "run-me.sh").write_text(script)
            (source / "run-me.sh").chmod(0o755)
            (source / "package.json").write_text(json.dumps({"scripts": {"install": script}}))
            (source / ".gitattributes").write_text("*.txt filter=trap\n*.lfs filter=lfs\n")
            (source / "pointer.lfs").write_text(
                "version https://git-lfs.github.com/spec/v1\n"
                + "oid sha256:"
                + "1" * 64
                + "\nsize 999999999\n"
            )
            (source / ".gitmodules").write_text(
                '[submodule "nested"]\npath = nested\n'
                "url = https://example.invalid/never-fetch.git\n"
            )
            (source / "--odd\tname\n.txt").write_text("Filename is data.\n")
            (source / "undecodable-\udcff.txt").write_text("Filename bytes are preserved.\n")
            link = source / "outside-link"
            if not link.is_symlink():
                link.symlink_to(root / "outside-sentinel")
            (root / "outside-sentinel").write_text("Do not read through the symlink.\n")
        git._git(("add", "--", "."), source)
        if hostile:
            git._git(
                ("update-index", "--add", "--cacheinfo", "160000," + "1" * 40 + ",nested"), source
            )
        git.environment["GIT_AUTHOR_DATE"] = f"2020-01-{index + 1:02d}T00:00:00Z"
        git.environment["GIT_COMMITTER_DATE"] = git.environment["GIT_AUTHOR_DATE"]
        git._git(
            ("commit", "--quiet", "-m", f"Synthetic commit {index}"),
            source,
            fixture_configuration=("user.name=Fixture", "user.email=fixture@example.invalid"),
        )
    if hostile:
        hooks = source / ".git" / "hooks"
        hooks.mkdir(exist_ok=True)
        for name in ("post-checkout", "post-merge", "pre-auto-gc"):
            (hooks / name).write_text(script)
            (hooks / name).chmod(0o755)
    head = git.resolve_head(source).stdout.strip().decode("ascii") if commits else None
    return RepositoryFixture(source, head, marker, git)


def clone_fixture(git: GitProcess, destination: Path, fixture: RepositoryFixture, depth=None):
    git._clone(
        str(fixture.path),
        destination,
        depth=depth,
        fixture_configuration=("protocol.file.allow=always",),
    )


def acquire_fixture(controller: AcquisitionController, fixture: RepositoryFixture, *, depth=None):
    return controller._acquire(
        RepositoryIdentity.from_url("https://github.com/fixture/example"),
        lambda git, destination: clone_fixture(git, destination, fixture, depth),
    )
