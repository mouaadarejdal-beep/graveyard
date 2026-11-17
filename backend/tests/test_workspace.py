import threading

import pytest
from graveyard.git_process import AcquisitionError, AcquisitionLimits, RunBudget
from graveyard.workspace import OwnedWorkspace


@pytest.fixture
def parent(tmp_path):
    path = tmp_path / "runs"
    path.mkdir(mode=0o700)
    return path


def test_private_unique_workspaces_and_idempotent_cleanup(parent):
    with OwnedWorkspace(parent) as first, OwnedWorkspace(parent) as second:
        assert first.path != second.path
        assert first.path.stat().st_mode & 0o777 == 0o700
        path = first.path
    first.cleanup()
    assert not path.exists()
    assert list(parent.iterdir()) == []


def test_cleanup_does_not_follow_symlinks(parent, tmp_path):
    sentinel = tmp_path / "outside"
    sentinel.mkdir()
    (sentinel / "keep").write_text("Keep me.")
    with OwnedWorkspace(parent) as workspace:
        (workspace.path / "escape").symlink_to(sentinel, target_is_directory=True)
        (workspace.path / "file").write_text("Owned data")
        workspace.check_size(RunBudget(AcquisitionLimits(), threading.Event()))
    assert (sentinel / "keep").read_text() == "Keep me."


@pytest.mark.parametrize("replacement", ["symlink", "directory"])
def test_replaced_run_directory_is_not_deleted(parent, tmp_path, replacement):
    sentinel = tmp_path / "outside"
    sentinel.mkdir()
    (sentinel / "keep").write_text("Keep me.")
    workspace = OwnedWorkspace(parent).__enter__()
    original = workspace.path
    moved = original.with_name("moved-owned-run")
    original.rename(moved)
    if replacement == "symlink":
        original.symlink_to(sentinel, target_is_directory=True)
    else:
        original.mkdir()
        (original / "keep").write_text("Unrelated replacement")
    with pytest.raises(AcquisitionError) as inspection:
        workspace.check_size(RunBudget(AcquisitionLimits(), threading.Event()))
    assert inspection.value.code == "workspace_failed"
    with pytest.raises(AcquisitionError) as error:
        workspace.cleanup()
    assert error.value.code == "cleanup_failed"
    assert (sentinel / "keep").exists()
    assert moved.exists()
    if replacement == "symlink":
        assert original.is_symlink()
    else:
        assert (original / "keep").read_text() == "Unrelated replacement"


def test_cleanup_is_anchored_to_parent_directory_descriptor(parent):
    workspace = OwnedWorkspace(parent).__enter__()
    name = workspace.path.name
    renamed = parent.with_name("renamed-parent")
    parent.rename(renamed)
    parent.mkdir(mode=0o700)
    replacement = parent / name
    replacement.mkdir()
    (replacement / "keep").write_text("Unrelated replacement")
    # Inspection, like cleanup, still refers to the original parent descriptor.
    workspace.check_size(RunBudget(AcquisitionLimits(), threading.Event()))
    workspace.cleanup()
    assert not (renamed / name).exists()
    assert (replacement / "keep").exists()


@pytest.mark.parametrize("kind", ["shared", "symlink"])
def test_untrusted_parent_is_rejected(parent, tmp_path, kind):
    if kind == "shared":
        parent.chmod(0o755)
        candidate = parent
    else:
        candidate = tmp_path / "linked-runs"
        candidate.symlink_to(parent, target_is_directory=True)
    with pytest.raises(AcquisitionError) as error:
        with OwnedWorkspace(candidate):
            pytest.fail("Untrusted parent was accepted.")
    assert error.value.code == "workspace_failed"


def test_cleanup_failure_preserves_primary_diagnostic(parent, monkeypatch):
    def fail(*args, **kwargs):
        raise PermissionError("private-host-path")

    primary = AcquisitionError("timeout")
    with pytest.raises(AcquisitionError) as error:
        with OwnedWorkspace(parent):
            monkeypatch.setattr("graveyard.workspace.shutil.rmtree", fail)
            raise primary
    assert error.value is primary
    assert error.value.cleanup_failed
    assert error.value.as_dict()["cleanup_failed"] is True
    assert "private-host-path" not in str(error.value)


def test_cleanup_failure_after_success_is_visible(parent, monkeypatch):
    def fail(*args, **kwargs):
        raise PermissionError("private-host-path")

    with pytest.raises(AcquisitionError) as error:
        with OwnedWorkspace(parent):
            monkeypatch.setattr("graveyard.workspace.shutil.rmtree", fail)
    assert error.value.code == "cleanup_failed"
    assert "private-host-path" not in str(error.value)
