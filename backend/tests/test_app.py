from fastapi.testclient import TestClient
from graveyard.app import create_app


def test_health_discloses_setup_stage():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ok",
            "stage": "fixture_integration",
            "scanning_enabled": False,
        }
        token = client.get("/api/session").json()["token"]
        assert (
            client.post(
                "/api/scans",
                json={"url": "https://github.com/a/b"},
                headers={"X-Graveyard-Token": token},
            ).status_code
            == 503
        )


def test_unexpected_host_is_rejected():
    with TestClient(create_app(), base_url="http://unexpected.example") as client:
        assert client.get("/api/health").status_code == 400


def test_built_dashboard_preserves_api_routes(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Graveyard</h1>")
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1") as client:
        assert "Graveyard" in client.get("/").text
        assert client.get("/api/health").json()["status"] == "ok"
        assert client.get("/api/missing").status_code == 404


def test_invalid_scan_body_gets_safe_feedback():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        token = client.get("/api/session").json()["token"]
        response = client.post(
            "/api/scans", headers={"X-Graveyard-Token": token}, json={"fixture": "private-input"}
        )
        assert response.status_code == 422
        assert "private-input" not in response.text


def test_request_rejections_receive_api_response_headers():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.post("/api/scans", json={})
        assert response.status_code == 403
        assert response.headers.get("cache-control") == "no-store"
        assert response.headers.get("x-content-type-options") == "nosniff"


def test_opt_in_with_failed_probe_leaves_public_route_disabled(monkeypatch):
    monkeypatch.setenv("GRAVEYARD_PUBLIC_SCAN", "1")
    monkeypatch.setattr("graveyard.app.verify_worker", lambda: False)
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        session = client.get("/api/session").json()
        assert not session["public_scanning"]
        assert not client.get("/api/health").json()["scanning_enabled"]
        response = client.post(
            "/api/scans",
            headers={"X-Graveyard-Token": session["token"]},
            json={"url": "https://github.com/octocat/Hello-World"},
        )
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "isolation_unavailable"
