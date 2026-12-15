"""SQLAlchemy-backed persistent alert repository."""
import json
from sqlalchemy import select, insert, update
from app.database import engine, alerts
from app.schemas.events import AlertOut


class SQLAlchemyAlertStore:
    def insert(self, alert: AlertOut) -> None:
        payload = alert.model_dump(mode="json")
        with engine.begin() as conn:
            conn.execute(insert(alerts).values(
                id=alert.id, created_at=alert.created_at.isoformat(),
                payload=json.dumps(payload)
            ))

    def list(self) -> list[AlertOut]:
        with engine.connect() as conn:
            rows = conn.execute(select(alerts.c.payload).order_by(alerts.c.created_at.desc()).limit(500)).all()
        return [AlertOut.model_validate(json.loads(row[0])) for row in rows]

    def get(self, alert_id: str) -> AlertOut | None:
        with engine.connect() as conn:
            payload = conn.execute(select(alerts.c.payload).where(alerts.c.id == alert_id)).scalar_one_or_none()
        return AlertOut.model_validate(json.loads(payload)) if payload else None

    def update_status(self, alert_id: str, status: str) -> AlertOut | None:
        with engine.begin() as conn:
            payload = conn.execute(select(alerts.c.payload).where(alerts.c.id == alert_id)).scalar_one_or_none()
            if payload is None:
                return None
            data = json.loads(payload)
            data["status"] = status
            conn.execute(update(alerts).where(alerts.c.id == alert_id).values(payload=json.dumps(data)))
        return AlertOut.model_validate(data)


alert_store = SQLAlchemyAlertStore()
