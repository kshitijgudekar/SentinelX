"""Small SQLite-backed alert repository for local development and demos."""
import json
import os
import sqlite3
from pathlib import Path
from threading import RLock
from app.schemas.events import AlertOut

DB_PATH = Path(os.getenv("SENTINELX_DB", str(Path(__file__).resolve().parents[2] / "sentinelx.db")))


class SQLiteAlertStore:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self._lock = RLock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL
            )""")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_alerts_created ON alerts(created_at DESC)")

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def insert(self, alert: AlertOut) -> None:
        payload = alert.model_dump(mode="json")
        with self._lock, self._connect() as conn:
            conn.execute("INSERT OR REPLACE INTO alerts(id, created_at, payload) VALUES (?, ?, ?)",
                         (alert.id, alert.created_at.isoformat(), json.dumps(payload)))

    def list(self) -> list[AlertOut]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT payload FROM alerts ORDER BY created_at DESC LIMIT 500").fetchall()
        return [AlertOut.model_validate(json.loads(row["payload"])) for row in rows]

    def get(self, alert_id: str) -> AlertOut | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT payload FROM alerts WHERE id = ?", (alert_id,)).fetchone()
        return AlertOut.model_validate(json.loads(row["payload"])) if row else None

    def update_status(self, alert_id: str, status: str) -> AlertOut | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT payload FROM alerts WHERE id = ?", (alert_id,)).fetchone()
            if row is None:
                return None
            payload = json.loads(row["payload"])
            payload["status"] = status
            conn.execute("UPDATE alerts SET payload = ? WHERE id = ?", (json.dumps(payload), alert_id))
        return AlertOut.model_validate(payload)


alert_store = SQLiteAlertStore()
