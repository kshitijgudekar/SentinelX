from app.schemas.events import EventIn, AlertOut


def analyze_event(event: EventIn) -> AlertOut:
    """Transparent development-only heuristic, not a trained ML detector."""
    score = 5
    reasons: list[str] = []

    if event.failed_connections >= 20:
        score += 45
        reasons.append("High number of failed connections")
    elif event.failed_connections >= 5:
        score += 20
        reasons.append("Elevated failed connection count")

    if event.connection_count >= 500:
        score += 30
        reasons.append("Unusually high connection volume")
    elif event.connection_count >= 100:
        score += 15
        reasons.append("Elevated connection volume")

    if event.destination_port in {21, 22, 23, 3389, 445}:
        score += 15
        reasons.append("Connection targets a commonly sensitive service port")

    if event.bytes_transferred >= 50000000:
        score += 10
        reasons.append("Large data transfer volume")

    score = min(score, 100)
    if not reasons:
        reasons.append("No configured demo rule was triggered")

    severity = (
        "critical" if score >= 80 else
        "high" if score >= 60 else
        "medium" if score >= 30 else "low"
    )
    return AlertOut(
        source_ip=event.source_ip,
        destination_ip=event.destination_ip,
        destination_port=event.destination_port,
        protocol=event.protocol,
        risk_score=score,
        severity=severity,
        verdict="suspicious" if score >= 30 else "normal",
        reasons=reasons,
        description=event.description,
    )
