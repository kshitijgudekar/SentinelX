from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.services.store import alert_store
from app.services.platform_store import platform_store
from app.services.security import hash_password, issue_token

_test_user = platform_store.get_user_auth("sentinelx_api_test_admin")
if not _test_user:
    try:
        platform_store.create_user("sentinelx_api_test_admin", hash_password("SentinelX-Test-Password-123"), "admin")
    except Exception:
        pass
_test_user = platform_store.get_user_auth("sentinelx_api_test_admin")
HEADERS = {"Authorization": "Bearer " + issue_token({"id": _test_user["id"], "role": _test_user["role"]})}

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_event_generates_alert():
    response = client.post("/api/events", headers=HEADERS, json={
        "source_ip": "192.0.2.5", "destination_ip": "198.51.100.8",
        "destination_port": 22, "connection_count": 600,
        "failed_connections": 30, "bytes_transferred": 2048,
        "protocol": "TCP", "description": "Synthetic test event",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["severity"] == "critical"
    assert body["verdict"] == "suspicious"


def test_metrics_shape():
    response = client.get("/api/metrics", headers=HEADERS)
    assert response.status_code == 200
    assert "by_severity" in response.json()


def test_alert_status_lifecycle():
    created = client.post("/api/events", headers=HEADERS, json={"description": "Status workflow test"}).json()
    changed = client.patch(f"/api/alerts/{created['id']}/status", headers=HEADERS, json={"status": "investigating"})
    assert changed.status_code == 200
    assert changed.json()["status"] == "investigating"


def test_unknown_alert_returns_404():
    assert client.get("/api/alerts/not-a-real-alert", headers=HEADERS).status_code == 404


def test_event_rejects_invalid_ip_address():
    response = client.post("/api/events", headers=HEADERS, json={"source_ip":"not-an-ip"})
    assert response.status_code == 422


def test_cors_allows_bearer_authorization_header():
    response = client.options("/api/alerts", headers={
        "Origin":"http://localhost:5173",
        "Access-Control-Request-Method":"GET",
        "Access-Control-Request-Headers":"authorization"
    })
    assert response.status_code == 200
    assert "authorization" in response.headers.get("access-control-allow-headers","").lower()
