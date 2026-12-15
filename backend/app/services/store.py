from app.schemas.events import AlertOut


class InMemoryAlertStore:
    """Temporary development store; records reset when the API restarts."""

    def __init__(self) -> None:
        self._alerts: list[AlertOut] = []

    def insert(self, alert: AlertOut) -> None:
        self._alerts.insert(0, alert)
        self._alerts = self._alerts[:500]

    def list(self) -> list[AlertOut]:
        return list(self._alerts)

    def get(self, alert_id: str) -> AlertOut | None:
        return next((item for item in self._alerts if item.id == alert_id), None)


alert_store = InMemoryAlertStore()
