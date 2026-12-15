from typing import Literal
from fastapi import APIRouter, HTTPException, Body, Depends
from pydantic import BaseModel
from app.schemas.events import EventIn, AlertOut
from app.services.detector import analyze_event
from app.services.store import alert_store
from app.services.zeek import normalize_zeek_conn
from app.services.suricata import normalize_suricata_event
from app.services.security import current_user, require_roles
from app.services.platform_store import platform_store
from app.database import engine

router = APIRouter()


class StatusUpdate(BaseModel):
    status: Literal["new", "investigating", "resolved", "false_positive"]


@router.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "sentinelx-api", "stage": "academic-mvp", "storage": engine.dialect.name}


def _save_event(event: EventIn, user):
    alert = analyze_event(event)
    alert_store.insert(alert)
    platform_store.audit(user["id"],"alert.created","alert",alert.id,{"severity":alert.severity,"risk_score":alert.risk_score})
    return alert


@router.post("/events", response_model=AlertOut, tags=["detection"])
def create_event(event: EventIn, user=Depends(require_roles("admin","analyst"))):
    return _save_event(event,user)


@router.post("/ingest/zeek", response_model=AlertOut, tags=["ingestion"])
def ingest_zeek(record: dict = Body(...), user=Depends(require_roles("admin","analyst"))):
    """Ingest one Zeek conn.log JSON record from an authorized sensor/replay."""
    try:
        event = normalize_zeek_conn(record)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _save_event(event,user)


@router.post("/ingest/suricata", response_model=AlertOut, tags=["ingestion"])
def ingest_suricata(record: dict = Body(...), user=Depends(require_roles("admin","analyst"))):
    """Ingest one Suricata eve.json record from an authorized sensor/replay."""
    try:
        event = normalize_suricata_event(record)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _save_event(event,user)


@router.get("/alerts", response_model=list[AlertOut], tags=["alerts"])
def list_alerts(severity: str | None = None, status: str | None = None, limit: int = 200, user=Depends(current_user)):
    alerts = alert_store.list()
    if severity in {"low","medium","high","critical"}: alerts = [a for a in alerts if a.severity == severity]
    if status in {"new","investigating","resolved","false_positive"}: alerts = [a for a in alerts if a.status == status]
    return alerts[:max(1,min(limit,500))]


@router.get("/alerts/{alert_id}", response_model=AlertOut, tags=["alerts"])
def get_alert(alert_id: str, user=Depends(current_user)):
    alert = alert_store.get(alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/alerts/{alert_id}/status", response_model=AlertOut, tags=["alerts"])
def update_alert_status(alert_id: str, update: StatusUpdate, user=Depends(require_roles("admin","analyst"))):
    alert = alert_store.update_status(alert_id, update.status)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    platform_store.audit(user["id"],"alert.status_updated","alert",alert_id,{"status":update.status})
    return alert


@router.get("/metrics", tags=["dashboard"])
def metrics(user=Depends(current_user)):
    alerts = alert_store.list()
    counts = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    for alert in alerts:
        counts[alert.severity] += 1
    return {"total_alerts": len(alerts), "by_severity": counts,
            "suspicious": sum(a.verdict == "suspicious" for a in alerts),
            "open_investigations": sum(a.status == "investigating" for a in alerts)}
