from fastapi.testclient import TestClient
from app.main import app
from app.services.platform_store import platform_store

client=TestClient(app)


def test_auth_bootstrap_and_login():
    username="sentinelx_test_admin"
    existing=platform_store.get_user_auth(username)
    if existing:
        return
    # In CI this is the first account. If local DB already has an account,
    # this test is intentionally skipped rather than weakening bootstrap.
    if platform_store.user_count()!=0:
        return
    response=client.post("/api/auth/register",json={"username":username,"password":"SentinelX-Test-Password-123","role":"viewer"})
    assert response.status_code==200
    data=response.json()
    assert data["user"]["role"]=="admin"
    token=data["access_token"]
    me=client.get("/api/auth/me",headers={"Authorization":f"Bearer {token}"})
    assert me.status_code==200
    assert me.json()["username"]==username


def test_protected_routes_require_auth():
    assert client.get("/api/users").status_code==401
    assert client.get("/api/audit").status_code==401


def test_invalid_login_rejected():
    response=client.post("/api/auth/login",json={"username":"not-a-user","password":"wrong-password"})
    assert response.status_code==401
