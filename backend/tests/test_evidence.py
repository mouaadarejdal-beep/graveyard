from dataclasses import replace

import pytest
from graveyard.contributors import CommitTouch, contribution_evidence, identify_author
from graveyard.repository_acquisition import AcquisitionController
from graveyard.source_files import read_sources
from repository_fixtures import acquire_fixture, make_repository
from test_git_history import REFERENCE, SETTINGS, commit


def test_exact_authors_and_distinct_commit_counts():
    a = identify_author("a", [b"author Ada <ada@example.invalid> 1 +0000"])
    b = identify_author("b", [b"author Ada <other@example.invalid> 1 +0000"])
    assert a.author_id != b.author_id
    assert (
        identify_author("x", [b"author  Ada  <ada@example.invalid> 1 +0000"]).author_id
        == a.author_id
    )
    result = contribution_evidence((a, a, replace(a, commit_id="c"), b))
    assert result["total_commits"] == 3
    assert result["distinct_contributors"] == 2
    assert result["top_share"] == 2 / 3
    assert result["authors"][0]["commits"] == 2


@pytest.mark.parametrize(
    "header",
    [
        [],
        [b"author <> 1 +0000"],
        [b"author \xff <a@b> 1 +0000"],
        [b"author A <a@b> 1 +0000", b"author B <b@b> 1 +0000"],
    ],
)
def test_unknown_identity_is_not_a_shared_author(header):
    unknown = identify_author("one", header)
    assert unknown.author_id is None
    result = contribution_evidence((unknown, CommitTouch("two", None, None)))
    assert result["total_commits"] == 2
    assert result["distinct_contributors"] == 0
    assert result["unknown_author_commits"] == 2
    assert result["top_share"] is None


def test_equal_counts_are_stably_sorted():
    touches = (CommitTouch("a", "z", "Zed"), CommitTouch("b", "a", "Ada"))
    assert contribution_evidence(touches) == contribution_evidence(tuple(reversed(touches)))
    assert contribution_evidence(touches)["top_author_ids"] == ["a", "z"]


def test_source_reads_skip_links_lfs_and_enforce_limits(tmp_path):
    fixture = make_repository(tmp_path, hostile=True)
    parent = tmp_path / "runs"
    parent.mkdir(mode=0o700)
    with acquire_fixture(AcquisitionController(parent), fixture) as acquired:
        sources = {source.path: source for source in read_sources(acquired)}
        assert sources["sample.txt"].text == "Synthetic version 1\n"
        assert sources["pointer.lfs"].reason == "lfs_pointer"
        assert sources["outside-link"].reason == "non_regular_file"
        assert sources["nested"].reason == "non_regular_file"
        assert all(source.text is None for source in read_sources(acquired, max_file_bytes=1))
        assert any(
            source.reason == "source_byte_limit"
            for source in read_sources(acquired, max_total_bytes=1)
        )
    assert not fixture.marker.exists()
    assert list(parent.iterdir()) == []


@pytest.mark.parametrize(
    "identities,expected",
    [
        (["Ada"] * 9 + ["Lin"], 0.9),
        (["Ada"] * 4 + ["Lin"], 0.8),
        (["Ada"] * 3 + ["Lin"] * 2, 0.6),
        (["Ada"] * 4, 1),
        (["Ada"] * 3 + ["Lin"] * 3, 0.5),
    ],
)
def test_polyglot_contribution_shares_from_real_history(tmp_path, identities, expected):
    fixture = make_repository(tmp_path, commits=0)
    for index, author in enumerate(identities):
        fixture.git.environment["GIT_AUTHOR_NAME"] = author
        fixture.git.environment["GIT_AUTHOR_EMAIL"] = author.lower() + "@example.invalid"
        commit(
            fixture,
            REFERENCE,
            {
                name: str(index)
                for name in (
                    "main.py",
                    "Main.java",
                    "index.html",
                    "app.js",
                    "tool.ts",
                    "main.cpp",
                    "--odd\nname",
                )
            },
        )
    parent = tmp_path / "runs"
    parent.mkdir(mode=0o700)
    with acquire_fixture(AcquisitionController(parent), fixture) as acquired:
        first = acquired.analyze_history(SETTINGS)
        second = acquired.analyze_history(SETTINGS)
        assert first == second
        for file in first.files:
            counts = contribution_evidence(file.touches)
            assert counts["total_commits"] == len(identities)
            assert counts["distinct_contributors"] == len(set(identities))
            assert counts["top_share"] == expected


def test_merge_shared_ancestor_is_not_counted_twice(tmp_path):
    fixture = make_repository(tmp_path, commits=0)
    root = commit(fixture, REFERENCE, {"common.py": "shared"})
    fixture.git._git(("checkout", "-b", "side"), fixture.path)
    commit(fixture, REFERENCE, {"side": "side"})
    fixture.git._git(("checkout", "trunk"), fixture.path)
    commit(fixture, REFERENCE, {"trunk": "trunk"})
    fixture.git._git(
        ("merge", "--no-ff", "--no-commit", "side"),
        fixture.path,
        fixture_configuration=("user.name=Fixture", "user.email=fixture@example.invalid"),
    )
    commit(fixture, REFERENCE, {})
    parent = tmp_path / "runs"
    parent.mkdir(mode=0o700)
    with acquire_fixture(AcquisitionController(parent), fixture) as acquired:
        common = next(
            file for file in acquired.analyze_history(SETTINGS).files if file.path == "common.py"
        )
        assert contribution_evidence(common.touches)["commit_ids"] == [root]
