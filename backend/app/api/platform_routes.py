"""Authenticated platform endpoints: users, datasets, incidents, audit and reports."""
import io
import subprocess
import sys
import re
from collections import Counter
from typing import Literal
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pathlib import Path
from uuid import uuid4
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from app.services.security import hash_password, verify_password, issue_token, current_user, require_roles
from app.services.platform_store import platform_store
from app.services.store import alert_store

router=APIRouter()
optional_bearer=HTTPBearer(auto_error=False)


def public_dataset(record):
    return {key:value for key,value in record.items() if key!="stored_name"}


class RegisterIn(BaseModel):
    username:str=Field(min_length=3,max_length=40,pattern=r"^[a-zA-Z0-9_.-]+$")
    password:str=Field(min_length=12,max_length=128)
    role:Literal["admin","analyst","viewer"]="analyst"


class LoginIn(BaseModel):
    username:str
    password:str


class UserRoleUpdate(BaseModel):
    role:Literal["admin","analyst","viewer"]|None=None
    is_active:bool|None=None


class IncidentIn(BaseModel):
    title:str=Field(min_length=3,max_length=160)
    description:str=Field(default="",max_length=3000)
    severity:Literal["low","medium","high","critical"]="medium"
    assigned_to:str|None=None
    alert_ids:list[str]=Field(default_factory=list,max_length=100)


class IncidentNoteIn(BaseModel):
    note:str=Field(min_length=1,max_length=5000)


class IncidentUpdate(BaseModel):
    title:str|None=Field(default=None,min_length=3,max_length=160)
    description:str|None=Field(default=None,max_length=3000)
    status:Literal["open","investigating","contained","resolved","closed"]|None=None
    severity:Literal["low","medium","high","critical"]|None=None
    assigned_to:str|None=None


@router.get("/auth/setup-status",tags=["authentication"])
def setup_status():
    return {"setup_required": platform_store.user_count() == 0}


@router.post("/auth/register",tags=["authentication"])
def register(body:RegisterIn, credentials:HTTPAuthorizationCredentials|None=Depends(optional_bearer)):
    # First account bootstrap: first user is always admin. Later accounts require an admin token.
    if platform_store.user_count()==0:
        role="admin"
        try:user=platform_store.create_user(body.username,hash_password(body.password),role)
        except Exception:raise HTTPException(409,"Username already exists")
        platform_store.audit(user["id"],"user.bootstrap","user",user["id"])
        return {"user":user,"access_token":issue_token(user),"token_type":"bearer"}
    actor=current_user(credentials)
    if actor["role"]!="admin":raise HTTPException(403,"Only admins can create accounts")
    if body.role == "admin" and platform_store.admin_count() >= 2:
        raise HTTPException(409,"The maximum of two administrator accounts has been reached.")
    try:user=platform_store.create_user(body.username,hash_password(body.password),body.role)
    except ValueError as exc:raise HTTPException(409,str(exc))
    except Exception:raise HTTPException(409,"Username already exists")
    platform_store.audit(actor["id"],"user.created","user",user["id"],{"role":body.role})
    return {"user":user,"access_token":issue_token(user),"token_type":"bearer"}


@router.post("/auth/login",tags=["authentication"])
def login(body:LoginIn):
    record=platform_store.get_user_auth(body.username)
    if not record or not record["is_active"] or not verify_password(body.password,record["password_hash"]):
        raise HTTPException(401,"Incorrect username or password")
    user=platform_store.get_user(record["id"])
    platform_store.audit(user["id"],"auth.login","session")
    return {"user":user,"access_token":issue_token(user),"token_type":"bearer"}


@router.get("/auth/me",tags=["authentication"])
def me(user=Depends(current_user)):return user


@router.get("/users",tags=["users"])
def users(user=Depends(require_roles("admin"))):return platform_store.list_users()


@router.patch("/users/{user_id}",tags=["users"])
def update_user(user_id:str,body:UserRoleUpdate,user=Depends(require_roles("admin"))):
    if user_id==user["id"] and body.is_active is False:raise HTTPException(400,"You cannot deactivate your own account")
    if user_id==user["id"] and body.role not in (None,"admin"):raise HTTPException(400,"You cannot remove your own administrator role")
    target=platform_store.get_user(user_id)
    if not target:raise HTTPException(404,"User not found")
    if body.role == "admin" and target["role"] != "admin" and platform_store.admin_count() >= 2:
        raise HTTPException(409,"The maximum of two administrator accounts has been reached.")
    if target["role"] == "admin" and (body.role not in (None,"admin") or body.is_active is False):
        active_admins=sum(1 for item in platform_store.list_users() if item["role"]=="admin" and item["is_active"])
        if target["is_active"] and active_admins <= 1:
            raise HTTPException(409,"At least one active administrator must remain.")
    updated=platform_store.update_user(user_id,body.role,body.is_active)
    platform_store.audit(user["id"],"user.updated","user",user_id,body.model_dump(exclude_none=True))
    return updated


@router.post("/datasets/upload",tags=["datasets"])
async def upload_dataset(file:UploadFile=File(...),user=Depends(require_roles("admin","analyst"))):
    if not file.filename or not file.filename.lower().endswith(".csv"):raise HTTPException(415,"Only CSV files are accepted")
    raw=await file.read(20*1024*1024+1)
    if len(raw)>20*1024*1024:raise HTTPException(413,"CSV exceeds 20 MB upload limit")
    try:
        frame=pd.read_csv(io.BytesIO(raw),nrows=250000,low_memory=False)
    except Exception as exc:raise HTTPException(400,f"CSV could not be parsed: {str(exc)[:180]}")
    rows_total=len(frame)
    normalized={re.sub(r"[^a-z0-9]","",str(c).strip().lower()):c for c in frame.columns}
    required={"connectioncount","failedconnections","bytestransferred","destinationport","protocolcode","durationseconds","label"}
    if not required.issubset(normalized):
        raise HTTPException(422,{"message":"CSV does not match SentinelX training schema","required_columns":sorted(required),"received_columns":list(frame.columns)})
    cols=[normalized[x] for x in required]
    clean=frame[cols].copy()
    for col in cols:clean[col]=pd.to_numeric(clean[col],errors="coerce")
    clean=clean.replace([float("inf"),float("-inf")],pd.NA).dropna()
    if clean.empty:raise HTTPException(422,"No valid numeric records found")
    port_col=normalized["destinationport"]
    proto_col=normalized["protocolcode"]
    feature_cols=[normalized[k] for k in ["connectioncount","failedconnections","bytestransferred","durationseconds"]]
    valid_mask=clean[port_col].between(1,65535) & clean[proto_col].between(0,3)
    for feature_col in feature_cols:valid_mask &= clean[feature_col]>=0
    clean=clean[valid_mask]
    if clean.empty:raise HTTPException(422,"No rows remain after validating feature ranges")
    raw_labels=clean[normalized["label"]]
    if not raw_labels.isin([0,1]).all():raise HTTPException(422,"Label must contain binary values 0 and 1")
    labels=raw_labels.astype(int)
    valid=int(len(clean))
    counts=Counter("malicious" if int(x)==1 else "benign" for x in labels)
    # Persist uploaded CSV outside the public web root using a generated filename.
    dataset_dir=Path(__file__).resolve().parents[2] / "data" / "datasets"
    dataset_dir.mkdir(parents=True,exist_ok=True)
    stored_name=f"{uuid4().hex}.csv"
    (dataset_dir/stored_name).write_bytes(raw)
    rec=platform_store.add_dataset({"filename":file.filename[:255],"rows_total":rows_total,"rows_valid":valid,"status":"validated","label_counts":dict(counts),"uploaded_by":user["id"],"stored_name":stored_name})
    platform_store.audit(user["id"],"dataset.uploaded","dataset",rec["id"],{"filename":rec["filename"],"rows_valid":valid})
    return public_dataset(rec)


@router.get("/datasets",tags=["datasets"])
def datasets(user=Depends(require_roles("admin","analyst","viewer"))):return [public_dataset(record) for record in platform_store.list_datasets()]


@router.get("/incidents",tags=["incidents"])
def incidents(user=Depends(current_user)):return platform_store.list_incidents()


@router.post("/incidents",tags=["incidents"])
def create_incident(body:IncidentIn,user=Depends(require_roles("admin","analyst"))):
    for aid in body.alert_ids:
        if not alert_store.get(aid):raise HTTPException(404,f"Alert not found: {aid}")
    if body.assigned_to and not platform_store.get_user(body.assigned_to):raise HTTPException(404,"Assigned user not found")
    data=body.model_dump();data["created_by"]=user["id"]
    incident=platform_store.create_incident(data)
    platform_store.audit(user["id"],"incident.created","incident",incident["id"],{"alert_ids":body.alert_ids})
    return incident


@router.patch("/incidents/{incident_id}",tags=["incidents"])
def update_incident(incident_id:str,body:IncidentUpdate,user=Depends(require_roles("admin","analyst"))):
    current=platform_store.get_incident(incident_id)
    if not current:raise HTTPException(404,"Incident not found")
    changes=body.model_dump(exclude_none=True)
    if "assigned_to" in changes and changes["assigned_to"] and not platform_store.get_user(changes["assigned_to"]):
        raise HTTPException(404,"Assigned user not found")
    updated=platform_store.update_incident(incident_id,changes)
    platform_store.audit(user["id"],"incident.updated","incident",incident_id,changes)
    return updated


@router.get("/incidents/{incident_id}/notes",tags=["incidents"])
def incident_notes(incident_id:str,user=Depends(current_user)):
    if not platform_store.get_incident(incident_id):raise HTTPException(404,"Incident not found")
    return platform_store.list_incident_notes(incident_id)


@router.post("/incidents/{incident_id}/notes",tags=["incidents"])
def add_incident_note(incident_id:str,body:IncidentNoteIn,user=Depends(require_roles("admin","analyst"))):
    if not platform_store.get_incident(incident_id):raise HTTPException(404,"Incident not found")
    note=platform_store.add_incident_note(incident_id,user["id"],body.note)
    platform_store.audit(user["id"],"incident.note_added","incident",incident_id)
    return note


@router.get("/audit",tags=["audit"])
def audit(limit:int=100,user=Depends(require_roles("admin","analyst"))):
    return platform_store.list_audit(max(1,min(limit,500)))


@router.get("/dashboard/summary",tags=["dashboard"])
def dashboard_summary(user=Depends(current_user)):
    alerts=alert_store.list()
    incidents=platform_store.list_incidents()
    return {"total_alerts":len(alerts),"critical_alerts":sum(a.severity=="critical" for a in alerts),
      "open_incidents":sum(i["status"] not in ["resolved","closed"] for i in incidents),
      "by_severity":{s:sum(a.severity==s for a in alerts) for s in ["low","medium","high","critical"]}}


@router.get("/reports/summary",tags=["reports"])
def report_summary(user=Depends(current_user)):
    alerts=alert_store.list();incidents=platform_store.list_incidents()
    return {"generated_at":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
      "alerts_total":len(alerts),"alerts_by_severity":{s:sum(a.severity==s for a in alerts) for s in ["low","medium","high","critical"]},
      "alerts_by_status":{s:sum(a.status==s for a in alerts) for s in ["new","investigating","resolved","false_positive"]},
      "incidents_total":len(incidents),"incidents_open":sum(i["status"] not in ["resolved","closed"] for i in incidents),
      "datasets_total":len(platform_store.list_datasets())}


@router.get("/reports/summary.pdf",tags=["reports"])
def report_pdf(user=Depends(require_roles("admin","analyst"))):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:raise HTTPException(501,"Install reportlab to enable PDF reports")
    summary=report_summary(user)
    buf=io.BytesIO();pdf=canvas.Canvas(buf,pagesize=A4)
    pdf.setTitle("SentinelX Security Summary")
    y=800;pdf.setFont("Helvetica-Bold",18);pdf.drawString(50,y,"SentinelX Security Summary");y-=35
    pdf.setFont("Helvetica",10);pdf.drawString(50,y,"Generated: "+summary["generated_at"]);y-=30
    for line in [f"Total alerts: {summary['alerts_total']}",f"Incidents: {summary['incidents_total']} (open: {summary['incidents_open']})",f"Datasets registered: {summary['datasets_total']}"]:
        pdf.drawString(50,y,line);y-=20
    y-=10;pdf.setFont("Helvetica-Bold",12);pdf.drawString(50,y,"Alert severity");y-=22;pdf.setFont("Helvetica",10)
    for key,value in summary["alerts_by_severity"].items():pdf.drawString(60,y,f"{key.title()}: {value}");y-=17
    y-=10;pdf.setFont("Helvetica-Bold",12);pdf.drawString(50,y,"Recent alerts");y-=22;pdf.setFont("Helvetica",8)
    for alert in alerts_for_report():
        text=f"{alert.id[:8]} | {alert.severity.upper()} | {alert.risk_score}/100 | {alert.source_ip} -> {alert.destination_ip}:{alert.destination_port}"
        pdf.drawString(50,y,text[:115]);y-=14
        if y<60:pdf.showPage();y=800;pdf.setFont("Helvetica",8)
    pdf.save();buf.seek(0)
    platform_store.audit(user["id"],"report.exported","report",details={"format":"pdf"})
    return StreamingResponse(buf,media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=sentinelx-summary.pdf"})


def alerts_for_report():return alert_store.list()[:30]


@router.post("/datasets/train-repository",tags=["datasets"])
def train_repository_datasets(user=Depends(require_roles("admin"))):
    """Train one combined model from every CSV in the repository-root datasets folder."""
    repository_root = Path(__file__).resolve().parents[3]
    dataset_dir = repository_root / "datasets"
    csv_files = sorted(dataset_dir.glob("*.csv")) if dataset_dir.exists() else []
    if not csv_files:
        raise HTTPException(404,"No CSV files found in the repository-root datasets folder.")
    script = Path(__file__).resolve().parents[2] / "train_model.py"
    try:
        result = subprocess.run([sys.executable,str(script),str(dataset_dir)],
            cwd=str(script.parent),capture_output=True,text=True,timeout=600)
    except subprocess.TimeoutExpired:
        raise HTTPException(504,"Combined model training exceeded the 10-minute limit")
    if result.returncode != 0:
        raise HTTPException(422,{"message":"Combined model training failed","output":(result.stderr or result.stdout)[-3000:]})
    from app.services.detector import _load_model
    _load_model.cache_clear()
    platform_store.audit(user["id"],"dataset.repository_model_trained","model",details={"files":[p.name for p in csv_files]})
    return {"status":"trained","files":[p.name for p in csv_files],"output":result.stdout[-5000:]}


@router.post("/datasets/{dataset_id}/train",tags=["datasets"])
def train_dataset(dataset_id:str,user=Depends(require_roles("admin"))):
    dataset=platform_store.get_dataset(dataset_id)
    if not dataset:raise HTTPException(404,"Dataset not found")
    if not dataset.get("stored_name"):raise HTTPException(409,"Dataset file is not available for training")
    data_path=Path(__file__).resolve().parents[2] / "data" / "datasets" / dataset["stored_name"]
    if not data_path.exists():raise HTTPException(404,"Stored dataset file is missing")
    script=Path(__file__).resolve().parents[2] / "train_model.py"
    try:
        result=subprocess.run([sys.executable,str(script),str(data_path)],
          cwd=str(script.parent),capture_output=True,text=True,timeout=600)
    except subprocess.TimeoutExpired:raise HTTPException(504,"Model training exceeded the 10-minute limit")
    if result.returncode!=0:
        platform_store.update_dataset_status(dataset_id,"training_failed")
        raise HTTPException(422,{"message":"Model training failed","output":(result.stderr or result.stdout)[-3000:]})
    platform_store.update_dataset_status(dataset_id,"trained")
    from app.services.detector import _load_model
    _load_model.cache_clear()
    platform_store.audit(user["id"],"dataset.model_trained","dataset",dataset_id)
    return {"status":"trained","dataset_id":dataset_id,"output":result.stdout[-5000:]}
