from fastapi.testclient import TestClient
from app.main import app
from app.services.platform_store import platform_store
from app.services.security import issue_token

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


def _admin_headers():
    record=platform_store.get_user_auth("sentinelx_api_test_admin")
    if not record:
        raise AssertionError("Test admin fixture was not initialized")
    return {"Authorization":"Bearer "+issue_token({"id":record["id"],"role":record["role"]})}


def test_valid_login_and_role_protected_api():
    response=client.post("/api/auth/login",json={
      "username":"sentinelx_api_test_admin",
      "password":"SentinelX-Test-Password-123"
    })
    assert response.status_code==200
    token=response.json()["access_token"]
    assert client.get("/api/users",headers={"Authorization":f"Bearer {token}"}).status_code==200


def test_incident_notes_and_summary_report():
    headers=_admin_headers()
    created=client.post("/api/incidents",headers=headers,json={
      "title":"Test investigation","description":"Automated test incident","severity":"high","alert_ids":[]
    })
    assert created.status_code==200
    incident_id=created.json()["id"]
    note=client.post(f"/api/incidents/{incident_id}/notes",headers=headers,json={"note":"Reviewed test evidence"})
    assert note.status_code==200
    assert len(client.get(f"/api/incidents/{incident_id}/notes",headers=headers).json())==1
    assert client.get("/api/reports/summary",headers=headers).status_code==200
    pdf=client.get("/api/reports/summary.pdf",headers=headers)
    assert pdf.status_code==200
    assert pdf.headers["content-type"]=="application/pdf"


def test_dataset_upload_validation():
    headers=_admin_headers()
    csv=("connection_count,failed_connections,bytes_transferred,destination_port,protocol_code,duration_seconds,label\n"
         "1,0,200,443,0,1.5,0\n1,1,300,22,0,2.5,1\n")
    response=client.post("/api/datasets/upload",headers=headers,
      files={"file":("sample.csv",csv,"text/csv")})
    assert response.status_code==200
    assert response.json()["rows_valid"]==2


def test_event_ingestion_requires_authentication():
    response=client.post("/api/events",json={"description":"unauthenticated"})
    assert response.status_code==401


def test_dataset_training_endpoint(tmp_path):
    headers=_admin_headers()
    rows=["connection_count,failed_connections,bytes_transferred,destination_port,protocol_code,duration_seconds,label"]
    for index in range(80):
        label=index%2
        rows.append(f"{1 if not label else 100+index},{0 if not label else 10+index},{500+index if not label else 8000+index},"
                    f"{443 if not label else 22},0,{1+index/100},{label}")
    uploaded=client.post("/api/datasets/upload",headers=headers,
      files={"file":("train.csv","\n".join(rows),"text/csv")})
    assert uploaded.status_code==200, uploaded.text
    dataset_id=uploaded.json()["id"]
    trained=client.post(f"/api/datasets/{dataset_id}/train",headers=headers)
    assert trained.status_code==200, trained.text
    assert trained.json()["status"]=="trained"
