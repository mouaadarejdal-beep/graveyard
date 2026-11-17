"""Runs inside the offline namespace. Its only host IPC endpoint is the per-scan broker."""

import errno
import json
import os
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

# Isolated interpreter, no site initialization, user packages or repository imports.
sys.path[:0] = ["/app", "/deps"]

from graveyard.git_process import AcquisitionError, AcquisitionLimits, RunBudget  # noqa: E402
from graveyard.pipeline import build_report  # noqa: E402
from graveyard.repository_acquisition import AcquisitionController, RepositoryIdentity  # noqa: E402
from graveyard.worker_launcher import TASKS, WORK_BYTES  # noqa: E402


def check_namespace():
    # Bubblewrap sets PWD when entering its working directory.
    if dict(os.environ) != {"PATH": "/usr/bin", "HOME": "/work", "LC_ALL": "C", "PWD": "/work"}:
        raise AcquisitionError("isolation_unavailable")
    work = os.statvfs("/work")
    if (
        os.getuid() != 65534
        or work.f_blocks * work.f_frsize != WORK_BYTES
        or not os.statvfs("/").f_flag & os.ST_RDONLY
        or any(Path(path).exists() for path in ("/home", "/root", "/run", "/etc", "/proc", "/sys"))
    ):
        raise AcquisitionError("isolation_unavailable")
    # A datagram connect checks the route without sending a packet.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        if sock.connect_ex(("192.0.2.1", 443)) != errno.ENETUNREACH:
            raise AcquisitionError("isolation_unavailable")


def scan(owner, name, job, started, expires):
    cancel = threading.Event()
    budget = RunBudget(AcquisitionLimits(), cancel)
    budget.deadline = float(expires)
    identity = RepositoryIdentity(f"https://github.com/{owner}/{name}", owner, name)
    started = datetime.fromisoformat(started)
    work = Path("/work/runs")
    work.mkdir(mode=0o700)
    controller = AcquisitionController(work)

    def clone(git, destination):
        # Only this clone may use HTTP, on the private loopback inside this netns.
        # The broker reconstructs the upstream request from its own fixed identity.
        with subprocess.Popen(
            [
                "/usr/bin/socat",
                "TCP4-LISTEN:18765,bind=127.0.0.1,reuseaddr,fork",
                "UNIX-CONNECT:/broker.sock",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as relay:
            try:
                while True:
                    budget.check()
                    if relay.poll() is not None:
                        raise AcquisitionError("worker_failed")
                    with socket.socket() as probe:
                        if probe.connect_ex(("127.0.0.1", 18765)) == 0:
                            break
                    time.sleep(0.01)
                git._clone(
                    "http://127.0.0.1:18765/repo.git",
                    destination,
                    fixture_configuration=("protocol.http.allow=always",),
                )
            finally:
                relay.terminate()

    with controller._acquire(identity, clone, cancel, _budget=budget) as acquired:
        report = build_report(acquired, job, started, started, lambda phase: None, fixture=False)
    budget.check()
    payload = report.model_dump_json()
    budget.account_output(len(payload.encode("utf-8")) + 1)
    return payload


def main():
    check_namespace()
    mode, *args = sys.argv[1:]
    if mode == "probe":
        # Exercise quota without allocating hundreds of MiB of physical memory.
        with open("/work/limit", "wb") as stream:
            try:
                os.posix_fallocate(stream.fileno(), 0, WORK_BYTES + 4096)
            except OSError as error:
                if error.errno != errno.ENOSPC:
                    raise
            else:
                raise AcquisitionError("isolation_unavailable")
        # A bounded set of sleeping children tests the process ceiling without sustained load.
        children = []
        read_end, write_end = os.pipe()
        try:
            for _ in range(TASKS):
                try:
                    pid = os.fork()
                except BlockingIOError:
                    break
                if not pid:
                    os.close(write_end)
                    os.read(read_end, 1)
                    os._exit(0)
                children.append(pid)
            else:
                raise AcquisitionError("isolation_unavailable")
            if not children:
                raise AcquisitionError("isolation_unavailable")
        finally:
            os.close(write_end)
            os.close(read_end)
            for pid in children:
                os.waitpid(pid, 0)
        print("isolated")
    elif mode == "scan":
        try:
            print(scan(*args))
        except AcquisitionError as error:
            print(json.dumps(error.as_dict()))
            return 1
    else:
        raise ValueError("Unknown worker mode")
    return 0


if __name__ == "__main__":
    sys.exit(main())
