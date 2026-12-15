from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_event_generates_alert():
    response = client.post(
        "/api/events",
        json={
            "source_ip": "192.0.2.5",
            "destination_ip": "198.51.100.8",
            "destination_port": 22,
            "connection_count": 600,
            "failed_connections": 30,
            "bytes_transferred": 2048,
            "protocol": "TCP",
            "description": "Synthetic test event",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["severity"] == "critical"
    assert body["verdict"] == "suspicious"


def test_metrics_shape():
    response = client.get("/api/metrics")
    assert response.status_code == 200
    assert "by_severity" in response.json()
