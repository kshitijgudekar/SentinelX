"""Normalize one Suricata eve.json alert/flow record to SentinelX event metadata."""
from ipaddress import ip_address
from app.schemas.events import EventIn

PROTO={"tcp":"TCP","udp":"UDP","icmp":"ICMP","icmpv6":"ICMP","icmp6":"ICMP"}


def normalize_suricata_event(record:dict)->EventIn:
    alert=record.get("alert") or {}
    flow=record.get("flow") or {}
    required=("src_ip","dest_ip","dest_port","proto")
    missing=[key for key in required if key not in record]
    if missing:raise ValueError("Missing Suricata fields: "+", ".join(missing))
    try:
        source=str(ip_address(str(record["src_ip"])))
        destination=str(ip_address(str(record["dest_ip"])))
        port=int(record["dest_port"])
        packets=int(flow.get("pkts_toserver",0) or 0)+int(flow.get("pkts_toclient",0) or 0)
        byte_count=int(flow.get("bytes_toserver",0) or 0)+int(flow.get("bytes_toclient",0) or 0)
        duration=max(0.0,float(flow.get("age",0) or 0))
    except (ValueError,TypeError) as exc:raise ValueError("Invalid Suricata IP or numeric fields") from exc
    if not 1<=port<=65535:raise ValueError("Suricata destination port must be between 1 and 65535")
    proto=PROTO.get(str(record["proto"]).lower(),"OTHER")
    signature=str(alert.get("signature") or record.get("event_type") or "Suricata event")
    is_alert=str(record.get("event_type","")).lower()=="alert" and bool(alert.get("signature"))
    # A signature match is contextual evidence, not proof of compromise or a failed handshake.
    return EventIn(source_ip=source,destination_ip=destination,destination_port=port,
      connection_count=1,failed_connections=0,bytes_transferred=max(0,byte_count),
      duration_seconds=duration,protocol=proto,
      description=(("Suricata alert: " if is_alert else "Suricata event: ")+signature)[:300])
