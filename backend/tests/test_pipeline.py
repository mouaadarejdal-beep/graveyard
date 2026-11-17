import json
import threading
import time
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from graveyard.app import create_app
from graveyard.pipeline import scan_fixture
from graveyard.report import Check, Report, Score
from pydantic import ValidationError


def test_fixture_pipeline_is_repeatable_and_json_valid():
    started = datetime(2026, 11, 17, tzinfo=UTC)
    first = scan_fixture("mixed", "one", started, threading.Event(), lambda phase: None)
    second = scan_fixture("mixed", "two", started, threading.Event(), lambda phase: None)
    assert first.repository.commit_id == second.repository.commit_id
    assert first.findings == second.findings
    assert first.coverage == second.coverage
    assert first.file_evidence == second.file_evidence
    assert Report.model_validate_json(first.model_dump_json()).model_dump(mode="json") == (
        first.model_dump(mode="json")
    )
    assert first.score.value is None
    assert first.score.reason
    app = next(file for file in first.file_evidence if file["path"] == "src/app.py")
    assert app["contributions"]["total_commits"] == 10
    assert app["contributions"]["top_share"] == 0.8


def test_limited_fixture_preserves_unknown_evidence():
    report = scan_fixture(
        "limited", "test", datetime.now(UTC), threading.Event(), lambda phase: None
    )
    assert report.repository.history == "limited"
    assert report.status == "partial"
    old = next(file for file in report.file_evidence if file["path"] == "archive/old.py")
    assert old["tombstone"] is None


def test_api_real_fixture_job_and_download():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        token = client.get("/api/session").json()["token"]
        response = client.post(
            "/api/scans",
            headers={"X-Graveyard-Token": token},
            json={
                "url": "https://github.com/graveyard-fixtures/mixed",
                "fixture": "mixed",
            },
        )
        assert response.status_code == 202
        job_id = response.json()["id"]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            job = client.get(f"/api/scans/{job_id}").json()
            if job["status"] not in {"queued", "running"}:
                break
            time.sleep(0.02)
        assert job["status"] == "partial"
        exported = client.get(f"/api/scans/{job_id}/report")
        assert exported.status_code == 200
        assert "attachment" in exported.headers["content-disposition"]
        assert Report.model_validate(exported.json()).repository.fixture
        assert (
            client.get("/api/report-schema").json()["properties"]["schema_version"]["const"]
            == "1.0"
        )
        assert client.get("/api/scans/missing").status_code == 404


def test_request_security_and_public_scanning_fail_closed():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        token = client.get("/api/session").json()["token"]
        headers = {"X-Graveyard-Token": token}
        request = {"url": "https://github.com/a/b"}
        assert client.post("/api/scans", json=request).status_code == 403
        assert (
            client.post(
                "/api/scans",
                json=request,
                headers={
                    **headers,
                    "Origin": "https://evil.invalid",
                },
            ).status_code
            == 403
        )
        assert client.post("/api/scans", json=request, headers=headers).status_code == 503
        assert (
            client.post(
                "/api/scans", json={"url": "file:///etc/passwd"}, headers=headers
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/scans", json={**request, "fixture": "mixed"}, headers=headers
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/scans",
                content="x" * 5000,
                headers={
                    **headers,
                    "Content-Type": "application/json",
                },
            ).status_code
            == 413
        )
        assert client.post("/api/scans", content="{}", headers=headers).status_code == 415


def test_busy_and_failed_jobs_do_not_publish_reports():
    release = threading.Event()

    def fail(fixture, job_id, started, cancellation, progress):
        progress("Testing")
        release.wait(2)
        raise RuntimeError("SECRET host path")

    with TestClient(create_app(runner=fail), base_url="http://127.0.0.1") as client:
        headers = {"X-Graveyard-Token": client.get("/api/session").json()["token"]}
        request = {"url": "https://github.com/graveyard-fixtures/mixed", "fixture": "mixed"}
        job_id = client.post("/api/scans", json=request, headers=headers).json()["id"]
        assert client.post("/api/scans", json=request, headers=headers).status_code == 409
        assert client.get(f"/api/scans/{job_id}/report").status_code == 409
        release.set()
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            result = client.get(f"/api/scans/{job_id}").json()
            if result["status"] == "failed":
                break
            time.sleep(0.01)
        assert result["status"] == "failed"
        assert "SECRET" not in json.dumps(result)
        assert client.get(f"/api/scans/{job_id}/report").status_code == 409


def test_report_rejects_impossible_coverage_and_unexplained_score():
    with pytest.raises(ValidationError):
        Check(
            category="ghosts",
            path="x",
            language="Python",
            capability="partial",
            status="completed",
            eligible=1,
            assessed=0,
            flagged=1,
        )
    with pytest.raises(ValidationError):
        Score(
            value=None,
            formula_version="1",
            provisional=False,
            comparability="limited",
            components=[],
        )


def test_skipped_source_detectors_do_not_read_blob_contents(monkeypatch):
    from graveyard.git_process import GitProcess

    def unexpected_read(*args):
        pytest.fail("Skipped detectors should not spend the shared budget reading source blobs.")

    monkeypatch.setattr(GitProcess, "blob", unexpected_read)
    report = scan_fixture("mixed", "test", datetime.now(UTC), threading.Event(), lambda phase: None)
    assert report.findings
    java = next(c for c in report.coverage if c.language == "Java" and c.category == "ghosts")
    assert (java.reason, java.eligible, java.assessed) == ("unsupported", 0, 0)
