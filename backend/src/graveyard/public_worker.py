"""Host supervisor for a rootless Fedora systemd service and its single-repository broker."""

import json
import math
import os
import secrets
import socket
import ssl
import subprocess
import sys
import sysconfig
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from graveyard.git_process import AcquisitionError, AcquisitionLimits, RunBudget, run_bounded
from graveyard.github_broker import CA_BUNDLE, ERROR_CODES
from graveyard.report import Report
from graveyard.repository_acquisition import RepositoryIdentity
from graveyard.worker_launcher import MEMORY_BYTES, TASKS

HERE = Path(__file__).resolve().parent


def manager_env():
    return {"PATH": "/usr/bin", "LC_ALL": "C", "XDG_RUNTIME_DIR": f"/run/user/{os.getuid()}"}


def service(broker, mode, arguments, budget):
    budget.check()
    unit = f"graveyard-{secrets.token_hex(12)}.service"
    lifetime = max(1, math.ceil(budget.deadline - time.monotonic() - 1))
    command = [
        "/usr/bin/systemd-run",
        "--user",
        "--pipe",
        "--quiet",
        "--wait",
        "--collect",
        "--unit",
        unit,
        "--service-type=exec",
        "-p",
        "NoNewPrivileges=yes",
        "-p",
        "UMask=0077",
        "-p",
        "KillMode=control-group",
        "-p",
        "TimeoutStopSec=1",
        "-p",
        f"RuntimeMaxSec={lifetime}",
        "-p",
        f"MemoryMax={MEMORY_BYTES}",
        "-p",
        "MemorySwapMax=0",
        "-p",
        f"TasksMax={TASKS}",
        "-p",
        "CPUQuota=100%",
        "-p",
        "LimitCORE=0",
        "-p",
        "SystemCallFilter=~@keyring @debug bpf io_uring_setup",
        "-p",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_NETLINK",
        "/usr/bin/env",
        "-i",
        sys.executable,
        "-I",
        "-S",
        str(HERE / "worker_launcher.py"),
        str(broker),
        sysconfig.get_path("purelib"),
        mode,
        *arguments,
    ]
    try:
        result = run_bounded(command, "/", manager_env(), budget)
    except BaseException:
        # Killing systemd-run alone would leave its service alive. Wait for the stop job.
        try:
            stopped = subprocess.run(
                ["/usr/bin/systemctl", "--user", "stop", unit],
                env=manager_env(),
                capture_output=True,
                timeout=4,
                check=False,
            )
            if stopped.returncode and b"not loaded" not in stopped.stderr:
                raise AcquisitionError("termination_failed")
        except (OSError, subprocess.TimeoutExpired):
            raise AcquisitionError("termination_failed") from None
        raise
    if result.returncode:
        try:
            code = json.loads(result.stdout)["code"]
            raise AcquisitionError(code)
        except (ValueError, KeyError, TypeError):
            raise AcquisitionError("worker_failed") from None
    return result.stdout


@contextmanager
def broker_socket():
    with tempfile.TemporaryDirectory(prefix="graveyard-broker-") as tmp:
        path = Path(tmp, "git.sock")
        with socket.socket(socket.AF_UNIX) as listener:
            listener.bind(str(path))
            listener.listen(4)
            yield path, listener


def verify_worker():
    try:
        ssl.create_default_context(cafile=CA_BUNDLE)
        with broker_socket() as (path, _):
            budget = RunBudget(AcquisitionLimits(wall_seconds=12), threading.Event())
            return service(path, "probe", [], budget).strip() == b"isolated"
    except (AcquisitionError, OSError, ValueError):
        return False


def scan_public(identity: RepositoryIdentity, job, started, cancellation, progress):
    budget = RunBudget(AcquisitionLimits(), cancellation)
    progress("Acquiring and analyzing the pinned GitHub history in the restricted worker")
    with broker_socket() as (path, listener):
        fd = listener.fileno()
        with subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-m",
                "graveyard.github_broker",
                str(fd),
                identity.owner,
                identity.repository,
            ],
            env={"PATH": "/usr/bin", "LC_ALL": "C"},
            cwd="/",
            pass_fds=(fd,),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as broker:
            listener.close()
            try:
                arguments = [
                    identity.owner,
                    identity.repository,
                    job,
                    started.isoformat(),
                    str(budget.deadline),
                ]
                raw = service(path, "scan", arguments, budget)
                if broker.poll() is not None:
                    raise AcquisitionError(ERROR_CODES.get(broker.returncode, "network_failed"))
            except AcquisitionError as error:
                code = ERROR_CODES.get(broker.poll())
                if code and error.code in {"git_acquisition_failed", "worker_failed"}:
                    raise AcquisitionError(code) from None
                raise
            finally:
                broker.kill()
                broker.wait(timeout=2)
    report = Report.model_validate_json(raw)
    if (
        report.repository.fixture
        or report.repository.url != identity.normalized_url
        or report.run_id != job
    ):
        raise AcquisitionError("worker_failed")
    budget.check()
    return report
