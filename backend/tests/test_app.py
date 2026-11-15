from fastapi.testclient import TestClient
from graveyard.app import create_app


def test_health_discloses_setup_stage():
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {
            "status": "ok",
            "stage": "environment",
            "scanning_enabled": False,
        }
        assert client.post("/api/scans", json={"url": "https://github.com/a/b"}).status_code == 404


def test_unexpected_host_is_rejected():
    with TestClient(create_app(), base_url="http://unexpected.example") as client:
        assert client.get("/api/health").status_code == 400


def test_built_dashboard_preserves_api_routes(tmp_path):
    (tmp_path / "index.html").write_text("<h1>Graveyard</h1>")
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1") as client:
        assert "Graveyard" in client.get("/").text
        assert client.get("/api/health").json()["status"] == "ok"
        assert client.get("/api/missing").status_code == 404
