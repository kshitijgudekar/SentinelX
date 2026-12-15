# SentinelX architecture

## Project identity

**SentinelX — Explainable AI-Based Adaptive Cyber Threat Detection and Incident Response Platform.** The design follows the approved 3-member, beginner-friendly Windows/VS Code plan and the 16-week staged schedule.

## Layered architecture

1. **Collection:** labelled CSV uploads, normalized event API, Zeek conn.log JSON and Suricata eve.json records.
2. **Preprocessing:** CSV schema validation, numeric coercion, missing-value handling and CICIDS2017 field mapping.
3. **Detection:** Random Forest supervised classifier; optional XGBoost training; Isolation Forest anomaly detector; transparent rule baseline if no artifact exists.
4. **Risk and explanation:** R=0.5C+0.3A+0.2T, where C is supervised malicious-class confidence, A is normalized anomaly score using training-score quantiles, and T is contextual rule score. Optional SHAP TreeExplainer evidence is attached when SHAP is installed and compatible.
5. **Backend and storage:** FastAPI, Pydantic, SQLAlchemy persistence (SQLite default; PostgreSQL via DATABASE_URL), PBKDF2 password hashing, HMAC-signed eight-hour bearer tokens, role checks, incidents, datasets and audit events.
6. **Presentation:** React + Vite analyst workspace, metrics, alerts, dataset management, incident list, user administration, audit view and PDF summary.

## Database entities

- users: username, password hash, role, active state and creation timestamp.
- alerts: persisted JSON event/analysis payload in the alert store.
- incidents: title, description, status, severity, assignee and related alert IDs.
- incident_notes: analyst notes linked to incident and user.
- datasets: original filename, row counts, validation status, label distribution and generated storage name.
- audit_logs: actor, action, resource, details and timestamp.

## Roles

- **admin:** bootstrap initial account; create accounts, manage roles, train uploaded datasets, manage users and access all admin endpoints.
- **analyst:** upload/validate data, create/update incidents, add notes, view alerts, audit and export reports.
- **viewer:** read-only authenticated access to datasets, incidents, dashboard summary and reports summary.

## Risk model interpretation

Isolation Forest output is not a probability. Its decision function is normalized against the 1st and 99th percentiles of training-set scores. The supervised model's positive-class probability is confidence, not a guarantee. The contextual term is the transparent rule score. Weights are a project starting point and must be evaluated on held-out data before research claims.

## Current implementation boundaries

- SQLAlchemy supports SQLite by default and PostgreSQL through DATABASE_URL plus the optional psycopg driver. Production schema versioning/migrations and managed database operations remain deployment work.
- CSV uploads are capped at 20 MB and 250,000 parsed rows.
- The Zeek and Suricata endpoints accept individual JSON records; they do not install or manage sensors.
- The model artifact is local and ignored by Git.
- SHAP and XGBoost are optional dependencies in requirements-ml.txt.
- No automated blocking or active response is performed.
