# Network monitoring integration

SentinelX accepts normalized individual records from authorized Zeek or Suricata sources. It does not install sensors, configure packet capture, or monitor networks autonomously.

## Zeek

Send a Zeek conn.log JSON object to POST /api/ingest/zeek. Example record: sample_logs/zeek_conn.json.

## Suricata

Send a Suricata eve.json alert/flow record to POST /api/ingest/suricata. Example record: sample_logs/suricata_eve.json.

Both endpoints require an admin or analyst bearer token. Use the RFC 5737 documentation addresses in these examples. Validate the field mapping against your sensor version before experiments. Suricata signature alerts are treated as contextual evidence and are not represented as failed TCP handshakes.
