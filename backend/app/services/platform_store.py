"""SQLite persistence for SentinelX users, incidents, datasets and audit records."""
import json
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4
from app.services.store import DB_PATH


def now():
    return datetime.now(timezone.utc).isoformat()


class PlatformStore:
    def _connect(self):
        conn=sqlite3.connect(DB_PATH, timeout=15)
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def initialize(self):
        with self._connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS users(
              id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
              password_hash TEXT NOT NULL, role TEXT NOT NULL,
              is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS incidents(
              id TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
              status TEXT NOT NULL, severity TEXT NOT NULL, assigned_to TEXT,
              alert_ids TEXT NOT NULL, created_by TEXT NOT NULL, created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL,
              FOREIGN KEY(created_by) REFERENCES users(id),
              FOREIGN KEY(assigned_to) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS datasets(
              id TEXT PRIMARY KEY, filename TEXT NOT NULL, rows_total INTEGER NOT NULL,
              rows_valid INTEGER NOT NULL, status TEXT NOT NULL, label_counts TEXT NOT NULL,
              uploaded_by TEXT NOT NULL, created_at TEXT NOT NULL, stored_name TEXT,
              FOREIGN KEY(uploaded_by) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS incident_notes(
              id TEXT PRIMARY KEY, incident_id TEXT NOT NULL, user_id TEXT NOT NULL,
              note TEXT NOT NULL, created_at TEXT NOT NULL,
              FOREIGN KEY(incident_id) REFERENCES incidents(id) ON DELETE CASCADE,
              FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS audit_logs(
              id TEXT PRIMARY KEY, user_id TEXT, action TEXT NOT NULL,
              resource_type TEXT NOT NULL, resource_id TEXT, details TEXT NOT NULL,
              created_at TEXT NOT NULL,
              FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE INDEX IF NOT EXISTS idx_incidents_created ON incidents(created_at DESC);
            CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at DESC);
            """)
            columns=[row["name"] for row in c.execute("PRAGMA table_info(datasets)").fetchall()]
            if "stored_name" not in columns:
                c.execute("ALTER TABLE datasets ADD COLUMN stored_name TEXT")

    def user_count(self):
        with self._connect() as c: return c.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def create_user(self, username, password_hash, role="analyst"):
        uid=str(uuid4())
        with self._connect() as c:
            c.execute("INSERT INTO users VALUES(?,?,?,?,1,?)",(uid,username,password_hash,role,now()))
        return self.get_user(uid)

    def get_user(self, uid):
        with self._connect() as c:
            r=c.execute("SELECT id,username,role,is_active,created_at FROM users WHERE id=?",(uid,)).fetchone()
        return dict(r) if r else None

    def get_user_auth(self, username):
        with self._connect() as c:
            r=c.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
        return dict(r) if r else None

    def list_users(self):
        with self._connect() as c:
            return [dict(r) for r in c.execute("SELECT id,username,role,is_active,created_at FROM users ORDER BY created_at")]

    def update_user(self, uid, role=None, active=None):
        with self._connect() as c:
            if role is not None: c.execute("UPDATE users SET role=? WHERE id=?",(role,uid))
            if active is not None: c.execute("UPDATE users SET is_active=? WHERE id=?",(int(active),uid))
        return self.get_user(uid)

    def audit(self, user_id, action, resource_type, resource_id=None, details=None):
        with self._connect() as c:
            c.execute("INSERT INTO audit_logs VALUES(?,?,?,?,?,?,?)",
              (str(uuid4()),user_id,action,resource_type,resource_id,json.dumps(details or {}),now()))

    def list_audit(self, limit=200):
        with self._connect() as c:
            rows=c.execute("SELECT a.*,u.username FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.created_at DESC LIMIT ?",(limit,)).fetchall()
        return [{**dict(r),"details":json.loads(r["details"])} for r in rows]

    def create_incident(self, data):
        iid=str(uuid4()); stamp=now()
        with self._connect() as c:
            c.execute("INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?,?)",
              (iid,data["title"],data.get("description",""),data.get("status","open"),
               data.get("severity","medium"),data.get("assigned_to"),
               json.dumps(data.get("alert_ids",[])),data["created_by"],stamp,stamp))
        return self.get_incident(iid)

    def get_incident(self, iid):
        with self._connect() as c: r=c.execute("SELECT * FROM incidents WHERE id=?",(iid,)).fetchone()
        if not r:return None
        d=dict(r);d["alert_ids"]=json.loads(d["alert_ids"]);return d

    def list_incidents(self):
        with self._connect() as c: rows=c.execute("SELECT * FROM incidents ORDER BY updated_at DESC").fetchall()
        out=[]
        for r in rows:
            d=dict(r);d["alert_ids"]=json.loads(d["alert_ids"]);out.append(d)
        return out

    def update_incident(self, iid, changes):
        allowed={"title","description","status","severity","assigned_to"}
        changes={k:v for k,v in changes.items() if k in allowed}
        if not changes:return self.get_incident(iid)
        changes["updated_at"]=now()
        with self._connect() as c:
            c.execute("UPDATE incidents SET "+",".join(f"{k}=?" for k in changes)+" WHERE id=?",(*changes.values(),iid))
        return self.get_incident(iid)

    def add_incident_note(self,incident_id,user_id,note):
        nid=str(uuid4())
        with self._connect() as c:c.execute("INSERT INTO incident_notes VALUES(?,?,?,?,?)",(nid,incident_id,user_id,note,now()))
        return {"id":nid,"incident_id":incident_id,"user_id":user_id,"note":note,"created_at":now()}

    def list_incident_notes(self,incident_id):
        with self._connect() as c:
            rows=c.execute("SELECT n.*,u.username FROM incident_notes n JOIN users u ON u.id=n.user_id WHERE incident_id=? ORDER BY created_at",(incident_id,)).fetchall()
        return [dict(r) for r in rows]

    def add_dataset(self, data):
        did=str(uuid4())
        with self._connect() as c:
            c.execute("INSERT INTO datasets(id,filename,rows_total,rows_valid,status,label_counts,uploaded_by,created_at,stored_name) VALUES(?,?,?,?,?,?,?,?,?)",
              (did,data["filename"],data["rows_total"],data["rows_valid"],data["status"],
               json.dumps(data["label_counts"]),data["uploaded_by"],now(),data.get("stored_name")))
        return self.get_dataset(did)

    def get_dataset(self,did):
        with self._connect() as c:r=c.execute("SELECT * FROM datasets WHERE id=?",(did,)).fetchone()
        if not r:return None
        d=dict(r);d["label_counts"]=json.loads(d["label_counts"]);return d

    def list_datasets(self):
        with self._connect() as c:rows=c.execute("SELECT * FROM datasets ORDER BY created_at DESC").fetchall()
        out=[]
        for r in rows:
            d=dict(r);d["label_counts"]=json.loads(d["label_counts"]);out.append(d)
        return out

    def update_dataset_status(self,did,status):
        with self._connect() as c:c.execute("UPDATE datasets SET status=? WHERE id=?",(status,did))
        return self.get_dataset(did)


platform_store=PlatformStore()
platform_store.initialize()
