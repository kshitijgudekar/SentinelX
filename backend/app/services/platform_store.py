"""SQLAlchemy persistence for SentinelX identity, incidents, datasets and audit records."""
import json
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import select, insert, update, func
from app.database import engine, users, incidents, incident_notes, datasets, audit_logs


def now():
    return datetime.now(timezone.utc).isoformat()


class PlatformStore:
    def user_count(self):
        with engine.connect() as c:
            return c.execute(select(func.count()).select_from(users)).scalar_one()

    def admin_count(self):
        with engine.connect() as c:
            return c.execute(select(func.count()).select_from(users).where(users.c.role == "admin")).scalar_one()

    def create_user(self, username, password_hash, role="analyst"):
        uid=str(uuid4())
        with engine.begin() as c:
            if role == "admin":
                count = c.execute(select(func.count()).select_from(users).where(users.c.role == "admin")).scalar_one()
                if count >= 2:
                    raise ValueError("The maximum of two administrator accounts has been reached.")
            c.execute(insert(users).values(id=uid,username=username,password_hash=password_hash,
                role=role,is_active=1,created_at=now()))
        return self.get_user(uid)

    def get_user(self, uid):
        with engine.connect() as c:
            r=c.execute(select(users.c.id,users.c.username,users.c.role,users.c.is_active,users.c.created_at).where(users.c.id==uid)).mappings().first()
        return dict(r) if r else None

    def get_user_auth(self, username):
        with engine.connect() as c:
            r=c.execute(select(users).where(users.c.username==username)).mappings().first()
        return dict(r) if r else None

    def list_users(self):
        with engine.connect() as c:
            rows=c.execute(select(users.c.id,users.c.username,users.c.role,users.c.is_active,users.c.created_at).order_by(users.c.created_at)).mappings().all()
        return [dict(r) for r in rows]

    def update_user(self, uid, role=None, active=None):
        changes={}
        if role is not None:changes["role"]=role
        if active is not None:changes["is_active"]=int(active)
        if changes:
            with engine.begin() as c:
                current = c.execute(select(users.c.role).where(users.c.id==uid)).scalar_one_or_none()
                if current is None:
                    return None
                if role == "admin" and current != "admin":
                    count = c.execute(select(func.count()).select_from(users).where(users.c.role == "admin")).scalar_one()
                    if count >= 2:
                        raise ValueError("The maximum of two administrator accounts has been reached.")
                c.execute(update(users).where(users.c.id==uid).values(**changes))
        return self.get_user(uid)

    def audit(self, user_id, action, resource_type, resource_id=None, details=None):
        with engine.begin() as c:
            c.execute(insert(audit_logs).values(id=str(uuid4()),user_id=user_id,action=action,
                resource_type=resource_type,resource_id=resource_id,details=json.dumps(details or {}),created_at=now()))

    def list_audit(self, limit=200):
        stmt=select(audit_logs,users.c.username).select_from(
            audit_logs.outerjoin(users,audit_logs.c.user_id==users.c.id)
        ).order_by(audit_logs.c.created_at.desc()).limit(limit)
        with engine.connect() as c:rows=c.execute(stmt).mappings().all()
        result=[]
        for row in rows:
            d=dict(row);d["details"]=json.loads(d["details"]);result.append(d)
        return result

    def create_incident(self, data):
        iid=str(uuid4());stamp=now()
        with engine.begin() as c:
            c.execute(insert(incidents).values(id=iid,title=data["title"],description=data.get("description",""),
                status=data.get("status","open"),severity=data.get("severity","medium"),
                assigned_to=data.get("assigned_to"),alert_ids=json.dumps(data.get("alert_ids",[])),
                created_by=data["created_by"],created_at=stamp,updated_at=stamp))
        return self.get_incident(iid)

    def get_incident(self, iid):
        with engine.connect() as c:r=c.execute(select(incidents).where(incidents.c.id==iid)).mappings().first()
        if not r:return None
        d=dict(r);d["alert_ids"]=json.loads(d["alert_ids"]);return d

    def list_incidents(self):
        with engine.connect() as c:rows=c.execute(select(incidents).order_by(incidents.c.updated_at.desc())).mappings().all()
        result=[]
        for row in rows:
            d=dict(row);d["alert_ids"]=json.loads(d["alert_ids"]);result.append(d)
        return result

    def update_incident(self, iid, changes):
        allowed={"title","description","status","severity","assigned_to"}
        changes={k:v for k,v in changes.items() if k in allowed}
        if not changes:return self.get_incident(iid)
        changes["updated_at"]=now()
        with engine.begin() as c:c.execute(update(incidents).where(incidents.c.id==iid).values(**changes))
        return self.get_incident(iid)

    def add_incident_note(self,incident_id,user_id,note):
        nid=str(uuid4());stamp=now()
        with engine.begin() as c:c.execute(insert(incident_notes).values(id=nid,incident_id=incident_id,user_id=user_id,note=note,created_at=stamp))
        return {"id":nid,"incident_id":incident_id,"user_id":user_id,"note":note,"created_at":stamp}

    def list_incident_notes(self,incident_id):
        stmt=select(incident_notes,users.c.username).select_from(
            incident_notes.join(users,incident_notes.c.user_id==users.c.id)
        ).where(incident_notes.c.incident_id==incident_id).order_by(incident_notes.c.created_at)
        with engine.connect() as c:rows=c.execute(stmt).mappings().all()
        return [dict(r) for r in rows]

    def add_dataset(self, data):
        did=str(uuid4())
        with engine.begin() as c:
            c.execute(insert(datasets).values(id=did,filename=data["filename"],rows_total=data["rows_total"],
                rows_valid=data["rows_valid"],status=data["status"],label_counts=json.dumps(data["label_counts"]),
                uploaded_by=data["uploaded_by"],created_at=now(),stored_name=data.get("stored_name")))
        return self.get_dataset(did)

    def get_dataset(self,did):
        with engine.connect() as c:r=c.execute(select(datasets).where(datasets.c.id==did)).mappings().first()
        if not r:return None
        d=dict(r);d["label_counts"]=json.loads(d["label_counts"]);return d

    def list_datasets(self):
        with engine.connect() as c:rows=c.execute(select(datasets).order_by(datasets.c.created_at.desc())).mappings().all()
        result=[]
        for row in rows:
            d=dict(row);d["label_counts"]=json.loads(d["label_counts"]);result.append(d)
        return result

    def update_dataset_status(self,did,status):
        with engine.begin() as c:c.execute(update(datasets).where(datasets.c.id==did).values(status=status))
        return self.get_dataset(did)


platform_store=PlatformStore()
