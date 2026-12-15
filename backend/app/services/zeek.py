"""Normalize a Zeek conn.log JSON record into SentinelX event metadata."""
from datetime import datetime, timezone
from ipaddress import ip_address
from app.schemas.events import EventIn

PROTO = {"tcp": "TCP", "udp": "UDP", "icmp": "ICMP", "icmp6": "ICMP", "icmpv6": "ICMP"}
FAILED_STATES = {"S0", "S1", "REJ", "RSTO", "RSTR", "SH", "SHR"}


def _valid_ip(value, field):
    try:
        return str(ip_address(str(value)))
    except ValueError as exc:
        raise ValueError(f"Invalid Zeek {field} address") from exc


def normalize_zeek_conn(record: dict) -> EventIn:
    required = ("id.orig_h", "id.resp_h", "id.resp_p", "proto")
    missing = [key for key in required if key not in record]
    if missing:
        raise ValueError("Missing Zeek fields: " + ", ".join(missing))

    try:
        port = int(record["id.resp_p"])
        duration = max(0.0, float(record.get("duration") or 0.0))
        orig_bytes = max(0, int(record.get("orig_bytes") or 0))
        resp_bytes = max(0, int(record.get("resp_bytes") or 0))
        ts = float(record.get("ts") or 0)
    except (TypeError, ValueError) as exc:
        raise ValueError("Zeek numeric fields contain invalid values") from exc
    if not 1 <= port <= 65535:
        raise ValueError("Zeek destination port must be between 1 and 65535")

    protocol = PROTO.get(str(record["proto"]).lower(), "OTHER")
    state = str(record.get("conn_state") or "").upper()
    timestamp_note = ""
    if ts > 0:
        timestamp_note = " Zeek timestamp: " + datetime.fromtimestamp(ts, timezone.utc).isoformat()

    return EventIn(
        source_ip=_valid_ip(record["id.orig_h"], "origin"),
        destination_ip=_valid_ip(record["id.resp_h"], "responder"),
        destination_port=port,
        connection_count=1,
        failed_connections=1 if state in FAILED_STATES else 0,
        bytes_transferred=orig_bytes + resp_bytes,
        duration_seconds=duration,
        protocol=protocol,
        description=("Zeek conn.log record; state=" + (state or "unknown") + timestamp_note)[:300],
    )
