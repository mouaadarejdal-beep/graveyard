import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from graveyard.git_process import AcquisitionError, AcquisitionLimits, GitProcess, RunBudget


def runner(tmp_path, **limits):
    return GitProcess(tmp_path, RunBudget(AcquisitionLimits(**limits), threading.Event()))


@pytest.mark.parametrize(
    "values",
    [
        {"wall_seconds": float("inf")},
        {"wall_seconds": float("nan")},
        {"wall_seconds": 0},
        {"termination_grace_seconds": 120},
        {"max_output_bytes": 0},
        {"max_workspace_bytes": -1},
        {"max_tracked_files": True},
    ],
)
def test_limits_cannot_be_disabled(values):
    with pytest.raises(ValueError):
        AcquisitionLimits(**values)


def test_environment_is_allowlisted_and_git_configuration_is_controlled(tmp_path, monkeypatch):
    for key in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_CONFIG_COUNT",
        "GIT_EXEC_PATH",
        "GIT_TEMPLATE_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_SSH_COMMAND",
        "SSH_AUTH_SOCK",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "LD_PRELOAD",
        "PYTHONPATH",
        "GITHUB_TOKEN",
    ):
        monkeypatch.setenv(key, "private-token")
    git = runner(tmp_path)
    assert all("private-token" not in value for value in git.environment.values())
    assert git.environment["GIT_CONFIG_GLOBAL"] == os.devnull
    assert git.environment["GIT_TERMINAL_PROMPT"] == "0"
    assert git.environment["GIT_LFS_SKIP_SMUDGE"] == "1"
    assert Path(git.executable).is_absolute()
    for key, expected in (
        ("protocol.allow", b"never\n"),
        ("http.followRedirects", b"false\n"),
        ("http.sslVerify", b"true\n"),
        ("submodule.recurse", b"false\n"),
        ("core.hooksPath", str(git.hooks).encode() + b"\n"),
    ):
        assert git._git(("config", "--get", key), tmp_path).stdout == expected


def test_combined_output_budget_applies_across_commands(tmp_path):
    git = runner(tmp_path, max_output_bytes=10)
    first = git._execute([sys.executable, "-c", "import os; os.write(1,b'12345')"], tmp_path)
    assert first.stdout == b"12345"
    second = git._execute([sys.executable, "-c", "import os; os.write(2,b'67890')"], tmp_path)
    assert second.stdout == b""
    assert git.budget.output_bytes == 10
    with pytest.raises(AcquisitionError) as error:
        git._execute([sys.executable, "-c", "print('x')"], tmp_path)
    assert error.value.code == "output_limit"


def test_both_pipes_are_drained_without_deadlock(tmp_path):
    git = runner(tmp_path, max_output_bytes=300_000)
    result = git._execute(
        [sys.executable, "-c", "import os; os.write(2,b'x'*100000); os.write(1,b'y'*100000)"],
        tmp_path,
    )
    assert result.stdout == b"y" * 100_000
    assert git.budget.output_bytes == 200_000


def test_timeout_stops_same_group_descendant_even_after_parent_exits(tmp_path):
    git = runner(tmp_path, wall_seconds=0.8, termination_grace_seconds=0.1)
    pid_file = tmp_path / "child-pid"
    helper = (
        "import os, signal, sys, time\n"
        "pid = os.fork()\n"
        "if pid:\n"
        "    os._exit(0)\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "with open(sys.argv[1], 'w') as f: f.write(str(os.getpid()))\n"
        "time.sleep(30)\n"
    )
    with pytest.raises(AcquisitionError) as error:
        git._execute([sys.executable, "-c", helper, str(pid_file)], tmp_path)
    assert error.value.code == "timeout"
    pid = int(pid_file.read_text())
    # Orphaned grandchildren may await OS reaping, but must no longer execute.
    deadline = time.monotonic() + 1
    while True:
        try:
            state = Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1].split()[0]
        except FileNotFoundError:
            break
        if state == "Z":
            break
        assert time.monotonic() < deadline, "Descendant survived process-group termination."
        time.sleep(0.01)


def test_cancellation_before_start_and_during_process(tmp_path):
    git = runner(tmp_path, wall_seconds=5, termination_grace_seconds=0.1)
    git.budget.cancellation.set()
    with pytest.raises(AcquisitionError) as before:
        git._execute(["/does/not/exist"], tmp_path)
    assert before.value.code == "cancelled"
    git.budget.cancellation.clear()
    timer = threading.Timer(0.1, git.budget.cancellation.set)
    timer.start()
    try:
        with pytest.raises(AcquisitionError) as during:
            git._execute([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path)
        assert during.value.code == "cancelled"
    finally:
        timer.cancel()
        timer.join()


def test_deadline_is_shared_across_commands(tmp_path):
    git = runner(tmp_path, wall_seconds=0.8, termination_grace_seconds=0.1)
    git._execute([sys.executable, "-c", "import time; time.sleep(0.4)"], tmp_path)
    with pytest.raises(AcquisitionError) as error:
        git._execute([sys.executable, "-c", "import time; time.sleep(0.4)"], tmp_path)
    assert error.value.code == "timeout"


def test_nonzero_git_error_does_not_disclose_stderr(tmp_path):
    git = runner(tmp_path)
    with pytest.raises(AcquisitionError) as error:
        git._git(("private-token-invalid-command",), tmp_path)
    assert error.value.code == "git_acquisition_failed"
    assert "private-token" not in str(error.value)


def test_subprocess_uses_explicit_argv_environment_and_process_group(tmp_path, monkeypatch):
    real_popen = subprocess.Popen
    observed = []

    def recording_popen(argv, **kwargs):
        observed.append((argv, kwargs))
        return real_popen(argv, **kwargs)

    git = runner(tmp_path)
    monkeypatch.setattr("graveyard.git_process.subprocess.Popen", recording_popen)
    git._git(("--version",), tmp_path)
    argv, options = observed[0]
    assert isinstance(argv, list)
    assert argv[0] == git.executable
    assert options["shell"] is False
    assert options["start_new_session"] is True
    assert options["close_fds"] is True
    assert options["stdin"] == subprocess.DEVNULL
    assert options["env"] == git.environment


def test_timeout_kills_and_reaps_child_ignoring_term(tmp_path, monkeypatch):
    git = runner(tmp_path, wall_seconds=0.8, termination_grace_seconds=0.2)
    real_popen = subprocess.Popen
    children = []

    def recording_popen(*args, **kwargs):
        child = real_popen(*args, **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr("graveyard.git_process.subprocess.Popen", recording_popen)
    with pytest.raises(AcquisitionError) as error:
        git._execute(
            [
                sys.executable,
                "-c",
                "import signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); time.sleep(30)",
            ],
            tmp_path,
        )
    assert error.value.as_dict() == {
        "status": "failed",
        "code": "timeout",
        "message": "Repository acquisition exceeded its time budget.",
        "cleanup_failed": False,
        "termination_failed": False,
    }
    assert children[0].returncode == -signal.SIGKILL
    assert children[0].stdout.closed and children[0].stderr.closed


@pytest.mark.parametrize("primary_failure", ["output_limit", "timeout", None])
def test_termination_failure_is_visible_without_hiding_primary_error(
    tmp_path, monkeypatch, primary_failure
):
    git = runner(tmp_path, max_output_bytes=10, wall_seconds=0.5, termination_grace_seconds=0.1)
    real_stop = git._stop
    children = []

    def stop_then_report_failure(process):
        # Reap the real helper before simulating an OS termination failure.
        real_stop(process)
        children.append(process)
        raise AcquisitionError("termination_failed")

    monkeypatch.setattr(git, "_stop", stop_then_report_failure)
    script = {
        "output_limit": "print('x' * 11)",
        "timeout": "import time; time.sleep(30)",
        None: "pass",
    }[primary_failure]
    with pytest.raises(AcquisitionError) as error:
        git._execute([sys.executable, "-c", script], tmp_path)
    assert error.value.code == (primary_failure or "termination_failed")
    assert error.value.as_dict()["termination_failed"] is True
    assert children[0].poll() is not None
    assert children[0].stdout.closed and children[0].stderr.closed


@pytest.mark.parametrize("depth", [0, -1, True, "1"])
def test_invalid_depth_never_starts_git(tmp_path, monkeypatch, depth):
    git = runner(tmp_path)

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid depth must be rejected before spawning Git.")

    monkeypatch.setattr("graveyard.git_process.subprocess.Popen", forbidden)
    with pytest.raises(ValueError, match="positive integer"):
        git._clone("unused", tmp_path / "destination", depth=depth)
