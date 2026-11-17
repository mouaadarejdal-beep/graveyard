"""Trusted systemd service entry. Verify effective kernel limits before entering Bubblewrap."""

import os
import sys
import sysconfig
from pathlib import Path

MIB = 1024 * 1024
WORK_BYTES = 512 * MIB
MEMORY_BYTES = 768 * MIB
TASKS = 32


def verify_cgroup():
    line = Path("/proc/self/cgroup").read_text().strip()
    if not line.startswith("0::/"):
        raise RuntimeError("cgroup v2 required")
    group = Path("/sys/fs/cgroup") / line[4:]
    for name, maximum in (
        ("memory.max", MEMORY_BYTES),
        ("memory.swap.max", 0),
        ("pids.max", TASKS),
    ):
        if int((group / name).read_text()) > maximum:
            raise RuntimeError("missing cgroup limit")
    quota, period = map(int, (group / "cpu.max").read_text().split())
    if not 0 < quota <= period:
        raise RuntimeError("missing CPU limit")


def enter(broker, packages, mode, *arguments):
    verify_cgroup()
    if os.getuid() == 0:
        raise RuntimeError("rootless worker required")
    args = [
        "/usr/bin/bwrap",
        "--unshare-all",
        "--unshare-user",
        "--unshare-cgroup",
        "--disable-userns",
        "--assert-userns-disabled",
        "--uid",
        "65534",
        "--gid",
        "65534",
        "--cap-drop",
        "ALL",
        "--die-with-parent",
        "--new-session",
        "--clearenv",
        "--setenv",
        "PATH",
        "/usr/bin",
        "--setenv",
        "HOME",
        "/work",
        "--setenv",
        "LC_ALL",
        "C",
        "--ro-bind",
        "/usr/lib64",
        "/usr/lib64",
        "--symlink",
        "usr/lib64",
        "/lib64",
        "--symlink",
        "usr/bin",
        "/bin",
        "--dev-bind",
        "/dev/null",
        "/dev/null",
    ]
    for src, dest in (
        ("/usr/bin/git", "/usr/bin/git"),
        ("/usr/bin/socat", "/usr/bin/socat"),
        ("/usr/libexec/git-core/git-remote-http", "/usr/libexec/git-core/git-remote-http"),
        (Path(sys.executable).resolve(), "/runtime/bin/python3.13"),
        (sysconfig.get_path("stdlib"), "/runtime/lib/python3.13"),
        (Path(__file__).resolve().parent, "/app/graveyard"),
        (broker, "/broker.sock"),
    ):
        args.extend(("--ro-bind", str(src), dest))
    for dependency in (
        "pydantic",
        "pydantic_core",
        "annotated_types",
        "typing_extensions.py",
        "typing_inspection",
    ):
        args.extend(("--ro-bind", str(Path(packages) / dependency), "/deps/" + dependency))
    library = Path(sys.base_prefix, "lib", "libpython3.13.so.1.0")
    if library.is_file():
        args.extend(("--ro-bind", str(library), "/runtime/lib/libpython3.13.so.1.0"))
    args.extend(
        (
            "--size",
            str(WORK_BYTES),
            "--tmpfs",
            "/work",
            "--remount-ro",
            "/",
            "--chdir",
            "/work",
            "--",
            "/runtime/bin/python3.13",
            "-I",
            "-S",
            "-B",
            "/app/graveyard/worker_entry.py",
            mode,
            *arguments,
        )
    )
    os.execve(args[0], args, {})


if __name__ == "__main__":
    enter(*sys.argv[1:])
