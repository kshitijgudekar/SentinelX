# SentinelX API reference

Base URL: http://127.0.0.1:8000. Interactive Swagger documentation is at /docs.

## Event and alert access

Event submission, Zeek/Suricata ingestion and alert status changes require an authenticated admin or analyst token. Alert listing, detail and metrics require any authenticated user.

## Public endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | API health |
| POST | /api/events | Submit normalized event |
| POST | /api/ingest/zeek | Ingest one authorized Zeek conn.log JSON record |
| POST | /api/ingest/suricata | Ingest one authorized Suricata eve.json record |
| GET | /api/alerts | List alerts; optional severity, status and limit filters |
| GET | /api/alerts/{id} | Alert detail |
| PATCH | /api/alerts/{id}/status | Update alert workflow status |
| GET | /api/metrics | Severity and workflow metrics |

## Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/auth/register | Bootstrap first admin; afterwards admin token required |
| POST | /api/auth/login | Public |
| GET | /api/auth/me | Any authenticated user |
| GET | /api/users | Admin |
| PATCH | /api/users/{id} | Admin |

Send Authorization: Bearer <access_token> for protected endpoints. Tokens expire after eight hours. Passwords use PBKDF2-HMAC-SHA256 with a random salt. Set SENTINELX_SECRET_KEY to a random secret of at least 32 characters before running.

## Datasets

- POST /api/datasets/upload — multipart CSV; requires admin or analyst.
- GET /api/datasets — authenticated dataset registry.
- POST /api/datasets/{id}/train — admin-only training using a validated, prepared SentinelX-schema CSV. The training subprocess has a 10-minute timeout.

Required columns: connection_count, failed_connections, bytes_transferred, destination_port, protocol_code, duration_seconds, label. Labels must be numeric 0/1.

## Incidents and audit

- GET/POST /api/incidents
- PATCH /api/incidents/{id}
- GET/POST /api/incidents/{id}/notes
- GET /api/audit — admin or analyst.

Incident statuses: open, investigating, contained, resolved, closed.

## Reports

- GET /api/dashboard/summary
- GET /api/reports/summary
- GET /api/reports/summary.pdf — admin or analyst; PDF download.

## Example normalized event

    {
      "source_ip": "192.0.2.10",
      "destination_ip": "198.51.100.20",
      "destination_port": 22,
      "connection_count": 120,
      "failed_connections": 8,
      "bytes_transferred": 4096,
      "duration_seconds": 4.2,
      "protocol": "TCP",
      "description": "Authorized lab replay"
    }

Use RFC 5737 documentation IP addresses in demos. These examples are not real incident indicators.
