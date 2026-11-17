import json
import sys
import threading
from dataclasses import FrozenInstanceError
from datetime import UTC

import pytest
from graveyard.git_process import AcquisitionError, AcquisitionLimits
from graveyard.repository_acquisition import AcquisitionController, RepositoryIdentity
from repository_fixtures import acquire_fixture, clone_fixture, make_repository


@pytest.fixture
def controller(tmp_path):
    parent = tmp_path / "runs"
    parent.mkdir(mode=0o700)
    return AcquisitionController(parent)


def test_identity_preserves_one_normalization_and_is_immutable():
    identity = RepositoryIdentity.from_url("HTTPS://GitHub.COM/Owner/repo.git.git/")
    assert identity.normalized_url == "https://github.com/Owner/repo.git"
    assert identity.repository == "repo.git"
    assert identity.transport_url == "https://github.com/Owner/repo.git.git"
    assert (
        RepositoryIdentity(identity.normalized_url, identity.owner, identity.repository) == identity
    )
    with pytest.raises(FrozenInstanceError):
        identity.repository = "different"


@pytest.mark.parametrize(
    ("url", "owner", "repository"),
    [
        ("https://github.com/a/b", "a", "../b"),
        ("https://other.example/a/b", "a", "b"),
        ("https://github.com/a/b", "a", "b.git"),
        ("https://github.com/a/b", None, "b"),
    ],
)
def test_serialized_identity_requires_consistent_validated_fields(url, owner, repository):
    with pytest.raises(ValueError, match="Invalid repository identity"):
        RepositoryIdentity(url, owner, repository)


def test_invalid_url_and_public_acquisition_never_spawn(controller, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("No subprocess should start.")

    monkeypatch.setattr("graveyard.git_process.subprocess.Popen", forbidden)
    with pytest.raises(ValueError):
        RepositoryIdentity.from_url("file:///private-token")
    identity = RepositoryIdentity.from_url("https://github.com/owner/repository")
    with pytest.raises(AcquisitionError) as error:
        controller.acquire(identity)
    assert error.value.code == "isolation_unavailable"
    assert list(controller.workspace_parent.iterdir()) == []


def test_full_history_pins_commit_without_checkout_and_cleans_up(controller, tmp_path):
    fixture = make_repository(tmp_path)
    with acquire_fixture(controller, fixture) as acquired:
        path = acquired.path
        metadata = acquired.metadata
        assert metadata.commit_id == fixture.head
        assert metadata.resolved_ref == "refs/heads/trunk"
        assert metadata.history == "full"
        assert metadata.tracked_entries == 1
        assert metadata.acquired_at.tzinfo is UTC
        assert list(path.iterdir()) == [path / ".git"]
        # Moving the source after acquisition cannot change the pinned identity.
        fixture.git._git(("reset", "--soft", "HEAD~1"), fixture.path)
        assert fixture.git.resolve_head(fixture.path).stdout.strip().decode() != metadata.commit_id
        assert fixture.git.resolve_head(path).stdout.strip().decode() == metadata.commit_id
    assert not path.exists()
    assert list(controller.workspace_parent.iterdir()) == []


def test_shallow_history_is_limited(controller, tmp_path):
    fixture = make_repository(tmp_path)
    with acquire_fixture(controller, fixture, depth=1) as acquired:
        assert acquired.metadata.commit_id == fixture.head
        assert acquired.metadata.history == "limited"
        assert acquired.metadata.warnings == ("shallow_history",)


def test_empty_repository_has_no_fabricated_commit(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    with acquire_fixture(controller, fixture) as acquired:
        assert acquired.metadata.commit_id is None
        assert acquired.metadata.tracked_entries == 0
        assert acquired.metadata.history == "limited"
        assert acquired.metadata.history_scope == "empty"
        assert acquired.metadata.warnings == ("empty_history",)


@pytest.mark.parametrize("damage", ["head", "object"])
def test_broken_repository_is_not_mislabeled_empty(controller, tmp_path, damage):
    fixture = make_repository(tmp_path)

    def damaged_transport(git, destination):
        clone_fixture(git, destination, fixture)
        if damage == "head":
            (destination / ".git" / "HEAD").write_text("ref: refs/heads/missing\n")
        else:
            for pack in (destination / ".git" / "objects" / "pack").glob("*.pack"):
                pack.unlink()

    with pytest.raises(AcquisitionError):
        with controller._acquire(
            RepositoryIdentity.from_url("https://github.com/a/b"), damaged_transport
        ):
            pytest.fail("A damaged repository must not be returned.")
    assert list(controller.workspace_parent.iterdir()) == []


def test_hostile_contents_remain_inert(controller, tmp_path, monkeypatch):
    fixture = make_repository(tmp_path, hostile=True)
    fake_home = tmp_path / "host-home"
    fake_home.mkdir()
    (fake_home / ".gitconfig").write_text(
        '[url "https://example.invalid/"]\ninsteadOf = /\n'
        f"[core]\nhooksPath = {fixture.path / '.git' / 'hooks'}\n"
        '[filter "trap"]\nsmudge = touch should-never-exist\n'
    )
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(fake_home / ".gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "protocol.file.allow")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "never")
    with acquire_fixture(controller, fixture) as acquired:
        assert acquired.metadata.tracked_entries == 10
        assert list(acquired.path.iterdir()) == [acquired.path / ".git"]
        assert not (acquired.path / ".git" / "modules").exists()
        assert not (acquired.path / ".git" / "lfs").exists()
        assert not (acquired.path / ".git" / "hooks").exists()
    assert not fixture.marker.exists()


def test_file_count_at_limit_and_over_limit(controller, tmp_path):
    fixture = make_repository(tmp_path, hostile=True)
    controller.limits = AcquisitionLimits(max_tracked_files=10)
    with acquire_fixture(controller, fixture) as acquired:
        assert acquired.metadata.tracked_entries == 10
    controller.limits = AcquisitionLimits(max_tracked_files=9)
    with pytest.raises(AcquisitionError) as error:
        with acquire_fixture(controller, fixture):
            pytest.fail("Too many entries.")
    assert error.value.code == "file_limit"
    assert list(controller.workspace_parent.iterdir()) == []


@pytest.mark.parametrize("consumer_error", [RuntimeError, OSError])
def test_busy_and_lock_release_after_failure(controller, tmp_path, consumer_error):
    fixture = make_repository(tmp_path)
    with acquire_fixture(controller, fixture):
        with pytest.raises(AcquisitionError) as error:
            with acquire_fixture(controller, fixture):
                pytest.fail("Second run should be refused.")
        assert error.value.code == "busy"
    with pytest.raises(consumer_error):
        with acquire_fixture(controller, fixture):
            raise consumer_error("Consumer failure")
    with acquire_fixture(controller, fixture) as acquired:
        assert acquired.metadata.commit_id == fixture.head
    assert list(controller.workspace_parent.iterdir()) == []


def test_failed_clone_is_safe_and_cleans_partial_workspace(controller, tmp_path):
    fixture = make_repository(tmp_path)
    fixture.path = tmp_path / "private-token-missing"
    with pytest.raises(AcquisitionError) as error:
        with acquire_fixture(controller, fixture):
            pytest.fail("Missing fixture cannot be acquired.")
    assert error.value.code == "git_acquisition_failed"
    assert "private-token" not in str(error.value)
    assert str(tmp_path) not in str(error.value)
    assert list(controller.workspace_parent.iterdir()) == []


def test_workspace_size_is_an_explicit_best_effort_check(controller, tmp_path):
    fixture = make_repository(tmp_path)
    controller.limits = AcquisitionLimits(max_workspace_bytes=1)
    with pytest.raises(AcquisitionError) as error:
        with acquire_fixture(controller, fixture):
            pytest.fail("Observed workspace must exceed one byte.")
    assert error.value.code == "workspace_limit"
    assert list(controller.workspace_parent.iterdir()) == []


@pytest.mark.parametrize("failure", ["timeout", "cancelled", "output_limit"])
def test_process_failure_cleans_partial_acquisition(controller, failure):
    controller.limits = AcquisitionLimits(
        wall_seconds=0.5, termination_grace_seconds=0.1, max_output_bytes=100
    )
    cancellation = threading.Event()

    def interrupted_transport(git, destination):
        destination.mkdir()
        (destination / "partial-data").write_text("Unfinished acquisition")
        script = "print('x' * 101)" if failure == "output_limit" else "import time; time.sleep(30)"
        timer = threading.Timer(0.1, cancellation.set) if failure == "cancelled" else None
        if timer:
            timer.start()
        try:
            git._execute([sys.executable, "-c", script], git.workspace)
        finally:
            if timer:
                timer.cancel()
                timer.join()

    with pytest.raises(AcquisitionError) as error:
        with controller._acquire(
            RepositoryIdentity.from_url("https://github.com/a/b"),
            interrupted_transport,
            cancellation,
        ):
            pytest.fail("An interrupted acquisition must not succeed.")
    assert error.value.code == failure
    diagnostic = error.value.as_dict()
    assert diagnostic["status"] == ("cancelled" if failure == "cancelled" else "failed")
    assert diagnostic["code"] == failure
    assert str(controller.workspace_parent) not in json.dumps(diagnostic)
    assert list(controller.workspace_parent.iterdir()) == []


def test_local_protocol_requires_test_owned_override(controller, tmp_path):
    fixture = make_repository(tmp_path)

    def denied_transport(git, destination):
        git._clone(str(fixture.path), destination)

    with pytest.raises(AcquisitionError) as error:
        with controller._acquire(
            RepositoryIdentity.from_url("https://github.com/a/b"), denied_transport
        ):
            pytest.fail("The production Git policy must deny local cloning.")
    assert error.value.code == "git_acquisition_failed"
    assert list(controller.workspace_parent.iterdir()) == []


@pytest.mark.parametrize("failure", ["git_unavailable", "git_acquisition_failed"])
def test_git_startup_failure_cleans_workspace_and_releases_lock(controller, monkeypatch, failure):
    def unavailable(*args, **kwargs):
        raise OSError("private-host-path")

    def transport(git, destination):
        git._git(("--version",), git.workspace)

    with monkeypatch.context() as patch:
        if failure == "git_unavailable":
            patch.setattr("graveyard.git_process.shutil.which", lambda *args, **kwargs: None)
        else:
            patch.setattr("graveyard.git_process.subprocess.Popen", unavailable)
        with pytest.raises(AcquisitionError) as error:
            with controller._acquire(
                RepositoryIdentity.from_url("https://github.com/a/b"), transport
            ):
                pytest.fail("Git is unavailable.")
        assert error.value.code == failure
        assert "private-host-path" not in json.dumps(error.value.as_dict())
    assert list(controller.workspace_parent.iterdir()) == []
    fixture = make_repository(controller.workspace_parent.parent)
    with acquire_fixture(controller, fixture) as acquired:
        assert acquired.metadata.commit_id == fixture.head
