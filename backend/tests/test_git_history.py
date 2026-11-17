import base64
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone

import pytest
from graveyard.git_history import HistorySettings
from graveyard.git_process import AcquisitionError, GitProcess
from graveyard.repository_acquisition import AcquisitionController
from repository_fixtures import acquire_fixture, make_repository

REFERENCE = datetime(2026, 11, 17, tzinfo=UTC)
SETTINGS = HistorySettings(REFERENCE)


@pytest.fixture
def controller(tmp_path):
    parent = tmp_path / "runs"
    parent.mkdir(mode=0o700)
    return AcquisitionController(parent)


def commit(fixture, when, changes):
    for name, content in changes.items():
        path = fixture.path / name
        if content is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    fixture.git._git(("add", "--", "."), fixture.path)
    fixture.git.environment["GIT_COMMITTER_DATE"] = when.isoformat()
    # Different author time proves the analyzer uses committer time.
    fixture.git.environment["GIT_AUTHOR_DATE"] = "2010-01-01T00:00:00Z"
    fixture.git._git(
        ("commit", "--quiet", "--allow-empty", "-m", "Synthetic history"),
        fixture.path,
        fixture_configuration=("user.name=Fixture", "user.email=fixture@example.invalid"),
    )
    fixture.head = fixture.git.resolve_head(fixture.path).stdout.strip().decode("ascii")
    return fixture.head


def scan(controller, fixture, settings=SETTINGS, depth=None):
    with acquire_fixture(controller, fixture, depth=depth) as acquired:
        result = acquired.analyze_history(settings)
    assert list(controller.workspace_parent.iterdir()) == []
    return result


def by_path(result):
    return {entry.path: entry for entry in result.files}


def test_frozen_boundary_and_polyglot_evidence(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    old = commit(
        fixture,
        REFERENCE - timedelta(days=365, seconds=1),
        {
            "old.py": "print('inert')",
            "Main.java": "class Main {}",
            "index.html": "<p>Hi</p>",
            "main.cpp": "int main() {}",
            "app.js": "function f() {}",
            "unknown.xyz": "data",
        },
    )
    boundary = commit(fixture, REFERENCE - timedelta(days=365), {"boundary.ts": "const x=1"})
    recent = commit(
        fixture,
        REFERENCE - timedelta(days=365) + timedelta(seconds=1),
        {
            "recent.css": "body {}",
        },
    )
    result = scan(controller, fixture)
    paths = by_path(result)
    assert result.commit_id == recent
    assert result.history == "full"
    assert result.status == "completed"
    for name in ("old.py", "Main.java", "index.html", "main.cpp", "app.js", "unknown.xyz"):
        assert paths[name].tombstone is True
        assert paths[name].last_observed_commit == old
        assert paths[name].inactivity_days == pytest.approx(365 + 1 / 86400)
    assert paths["boundary.ts"].last_observed_commit == boundary
    assert paths["boundary.ts"].inactivity_days == 365
    assert paths["boundary.ts"].tombstone is False
    assert paths["recent.css"].tombstone is False
    assert result.as_dict()["counts"] == {
        "tracked": 8,
        "eligible": 8,
        "evaluable": 8,
        "unknown": 0,
        "tombstones": 6,
        "skipped": 0,
    }
    assert json.loads(json.dumps(result.as_dict()))["files"][0]["eligible"] is True
    assert scan(controller, fixture).as_dict() == result.as_dict()
    assert all(
        entry.tombstone
        for entry in scan(controller, fixture, HistorySettings(REFERENCE, threshold_days=300)).files
    )


def test_newest_timestamp_not_topological_order_and_sha_tie(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    commit(fixture, REFERENCE - timedelta(days=800), {"file.py": "one"})
    newer = commit(fixture, REFERENCE - timedelta(days=10), {"file.py": "two"})
    tied = commit(fixture, REFERENCE - timedelta(days=10), {"file.py": "three"})
    commit(fixture, REFERENCE - timedelta(days=400), {"file.py": "four"})
    evidence = scan(controller, fixture).files[0]
    assert evidence.last_observed_commit == max(newer, tied)
    assert evidence.inactivity_days == 10
    assert evidence.tombstone is False


def test_rename_and_path_readdition_reset_history(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    # An implausibly recent earlier incarnation must not override the re-add.
    commit(fixture, REFERENCE - timedelta(days=1), {"old.py": "one", "reuse.py": "old"})
    commit(fixture, REFERENCE - timedelta(days=700), {"reuse.py": None})
    renamed = commit(
        fixture,
        REFERENCE - timedelta(days=400),
        {
            "old.py": None,
            "new.py": "one",
            "reuse.py": "new",
        },
    )
    evidence = by_path(scan(controller, fixture))
    assert set(evidence) == {"new.py", "reuse.py"}
    assert all(item.last_observed_commit == renamed for item in evidence.values())
    assert all(item.inactivity_days == 400 and item.tombstone for item in evidence.values())


def test_shallow_boundary_is_unknown_but_visible_touch_is_usable(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    root = commit(fixture, REFERENCE - timedelta(days=800), {"old.py": "one", "recent.py": "one"})
    commit(fixture, REFERENCE - timedelta(days=600), {"unrelated": "two"})
    latest = commit(fixture, REFERENCE - timedelta(days=400), {"recent.py": "two"})
    one = scan(controller, fixture, depth=1)
    assert one.history == "limited" and one.status == "partial"
    assert one.boundary_commits == (latest,)
    assert all(item.inactivity_days is None and item.tombstone is None for item in one.files)
    two = scan(controller, fixture, depth=2)
    evidence = by_path(two)
    assert evidence["old.py"].last_observed_commit is None
    assert evidence["recent.py"].last_observed_commit == latest
    assert evidence["recent.py"].tombstone is True
    assert evidence["recent.py"].evidence_basis == "observed_in_history"
    assert evidence["recent.py"].status == "incomplete"
    assert "incomplete_history" in evidence["recent.py"].warnings
    assert by_path(scan(controller, fixture))["old.py"].last_observed_commit == root


def test_empty_and_true_root_history(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    empty = scan(controller, fixture)
    assert empty.commit_id is None and empty.files == ()
    assert empty.history == "limited" and empty.status == "partial"
    assert "empty_history" in empty.warnings
    root = commit(fixture, REFERENCE - timedelta(days=400), {"root": "one"})
    single = scan(controller, fixture)
    assert single.files[0].last_observed_commit == root
    assert single.files[0].tombstone is True
    assert "single_commit_history" in single.warnings
    assert single.boundary_commits == ()


def test_merges_traverse_both_parents_and_skip_merge_only_edits(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    root = commit(fixture, REFERENCE - timedelta(days=800), {"merge-only": "base"})
    fixture.git._git(("checkout", "-b", "side"), fixture.path)
    side = commit(fixture, REFERENCE - timedelta(days=400), {"side.java": "side"})
    fixture.git._git(("checkout", "trunk"), fixture.path)
    trunk = commit(fixture, REFERENCE - timedelta(days=10), {"trunk.py": "trunk"})
    fixture.git._git(
        ("merge", "--no-ff", "--no-commit", "side"),
        fixture.path,
        fixture_configuration=("user.name=Fixture", "user.email=fixture@example.invalid"),
    )
    merge = commit(
        fixture,
        REFERENCE - timedelta(days=1),
        {
            "merge-only": "resolution",
            "merge-created": "only exists in merge",
        },
    )
    result = scan(controller, fixture)
    evidence = by_path(result)
    assert result.commit_id == merge
    assert evidence["side.java"].last_observed_commit == side
    assert evidence["trunk.py"].last_observed_commit == trunk
    assert evidence["merge-only"].last_observed_commit == root
    assert evidence["merge-only"].tombstone is True
    assert evidence["merge-created"].tombstone is None
    assert "merge_only_changes_not_counted" in result.limitations


@pytest.mark.parametrize("bad_date", [b"", b"nonsense", b"99999999999999999999999999999999"])
def test_missing_or_invalid_timestamp_never_becomes_zero_age(
    controller, tmp_path, monkeypatch, bad_date
):
    fixture = make_repository(tmp_path)
    original = GitProcess.commit_data

    def damaged_date(self, repository, oid):
        raw = original(self, repository, oid)
        lines = raw.split(b"\n")
        return b"\n".join(
            b"committer Fixture <fixture@example.invalid> " + bad_date + b" +0000"
            if line.startswith(b"committer ")
            else line
            for line in lines
        )

    # Acquisition correctly rejects corrupt objects; inject unusable metadata at
    # the adapter boundary to exercise the analyzer's missing-evidence response.
    monkeypatch.setattr(GitProcess, "commit_data", damaged_date)
    evidence = scan(controller, fixture).files[0]
    assert evidence.last_observed_at is None
    assert evidence.inactivity_days is None and evidence.tombstone is None
    assert "unusable_committer_time" in evidence.warnings


def test_future_timestamp_preserves_observation_but_withholds_classification(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    previous = commit(fixture, REFERENCE - timedelta(days=800), {"file": "one"})
    commit(fixture, REFERENCE + timedelta(days=1), {"file": "two"})
    evidence = scan(controller, fixture).files[0]
    assert evidence.last_observed_commit == previous
    assert evidence.inactivity_days is None and evidence.tombstone is None
    assert evidence.status == "incomplete"


def test_bounded_history_and_path_work_are_explicit(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    commit(fixture, REFERENCE - timedelta(days=800), {"a": "one", "b": "one"})
    commit(fixture, REFERENCE - timedelta(days=700), {"a": "two"})
    commit(fixture, REFERENCE - timedelta(days=400), {"a": "three"})
    result = scan(controller, fixture, replace(SETTINGS, max_commits=2))
    assert "commit_limit" in result.warnings
    assert result.commits_examined == 2 and result.history == "limited"
    assert by_path(result)["a"].tombstone is True
    assert by_path(result)["b"].tombstone is None
    result = scan(controller, fixture, replace(SETTINGS, max_path_visits=1))
    assert result.path_visits == 1 and result.status == "partial"
    assert "path_visit_limit" in result.warnings
    assert all(item.tombstone is None for item in result.files)


def test_pinned_commit_survives_moving_head(controller, tmp_path):
    fixture = make_repository(tmp_path)
    with acquire_fixture(controller, fixture) as acquired:
        fixture.git._git(("update-ref", "HEAD", "HEAD~1"), acquired.path)
        result = acquired.analyze_history(SETTINGS)
        assert result.commit_id == fixture.head
        assert result.files[0].last_observed_commit == fixture.head
    with pytest.raises(ValueError, match="live acquired"):
        acquired.analyze_history(SETTINGS)


def test_inert_content_and_byte_safe_paths(controller, tmp_path):
    fixture = make_repository(tmp_path, hostile=True)
    result = scan(controller, fixture)
    entries = by_path(result)
    assert entries["outside-link"].status == "skipped"
    assert entries["outside-link"].warnings == ("symlink",)
    assert entries["nested"].warnings == ("submodule",)
    assert entries["pointer.lfs"].eligible
    raw_paths = {base64.b64decode(entry.path_bytes_base64) for entry in result.files}
    assert b"--odd\tname\n.txt" in raw_paths
    assert b"undecodable-\xff.txt" in raw_paths
    assert not fixture.marker.exists()
    json.dumps(result.as_dict(), ensure_ascii=False).encode("utf-8")


def test_all_regular_blob_types_are_eligible_without_reading_contents(controller, tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    (fixture.path / "binary.bin").write_bytes(b"\0\xff")
    commit(
        fixture,
        REFERENCE - timedelta(days=400),
        {
            "vendor/generated.min.js": "data",
            "big.txt": "x" * (2 * 1024 * 1024 + 1),
        },
    )
    result = scan(controller, fixture)
    assert len(result.files) == 3
    assert all(item.eligible and item.tombstone for item in result.files)


@pytest.mark.parametrize("failure", ["timeout", "cancelled", "output_limit"])
def test_analysis_shares_acquisition_budget_and_cleanup(controller, tmp_path, failure):
    fixture = make_repository(tmp_path)
    with pytest.raises(AcquisitionError) as error:
        with acquire_fixture(controller, fixture) as acquired:
            budget = acquired._git.budget
            if failure == "timeout":
                budget.deadline = 0
            elif failure == "cancelled":
                budget.cancellation.set()
            else:
                budget.output_bytes = budget.limits.max_output_bytes
            acquired.analyze_history(SETTINGS)
    assert error.value.code == failure
    assert list(controller.workspace_parent.iterdir()) == []


def test_unknown_acquisition_scope_is_not_promoted_to_full(controller, tmp_path):
    fixture = make_repository(tmp_path)
    with acquire_fixture(controller, fixture) as acquired:
        acquired = replace(acquired, metadata=replace(acquired.metadata, history="unknown"))
        result = acquired.analyze_history(SETTINGS)
    assert result.history == "unknown" and result.status == "partial"
    assert result.files[0].evidence_basis == "observed_in_history"


def test_unavailable_history_returns_safe_failure_and_cleans_up(controller, tmp_path, monkeypatch):
    fixture = make_repository(tmp_path)

    def unavailable(self, repository, commit, limit):
        raise AcquisitionError("git_acquisition_failed")

    monkeypatch.setattr(GitProcess, "history_commits", unavailable)
    with pytest.raises(AcquisitionError) as error:
        scan(controller, fixture)
    diagnostic = error.value.as_dict()
    assert diagnostic["status"] == "failed"
    assert str(tmp_path) not in json.dumps(diagnostic)
    assert list(controller.workspace_parent.iterdir()) == []


def test_missing_objects_after_acquisition_fail_without_fabricated_evidence(controller, tmp_path):
    fixture = make_repository(tmp_path)
    with pytest.raises(AcquisitionError) as error:
        with acquire_fixture(controller, fixture) as acquired:
            # Damage only this disposable, owned fixture copy.
            for pack in (acquired.path / ".git" / "objects" / "pack").glob("*.pack"):
                pack.unlink()
            acquired.analyze_history(SETTINGS)
    assert error.value.code == "git_acquisition_failed"
    assert list(controller.workspace_parent.iterdir()) == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"reference_time": datetime(2026, 1, 1)},
        {"threshold_days": 0},
        {"threshold_days": float("nan")},
        {"threshold_days": float("inf")},
        {"threshold_days": True},
        {"max_commits": 0},
        {"max_path_visits": -1},
    ],
)
def test_invalid_settings(overrides):
    with pytest.raises(ValueError):
        HistorySettings(**({"reference_time": REFERENCE} | overrides))


def test_reference_time_is_normalized_to_utc():
    settings = HistorySettings(REFERENCE.astimezone(timezone(timedelta(hours=5))))
    assert settings.reference_time == REFERENCE
    assert settings.reference_time.tzinfo is UTC
