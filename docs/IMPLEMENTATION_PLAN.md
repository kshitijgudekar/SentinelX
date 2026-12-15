# SentinelX implementation plan

## Team of three

| Member | Primary ownership | Shared responsibilities |
|---|---|---|
| 1 — AI/ML | Dataset exploration, preprocessing, supervised and anomaly models, SHAP, evaluation | Review API contract; document experiments |
| 2 — Backend | FastAPI, database, authentication, ingestion, API tests | Integrate model service; security review |
| 3 — Frontend/integration | React dashboard, charts, alert workflow, usability | End-to-end tests; deployment and demo |

## Staged milestones

1. Foundation: repository scaffold, API health, event submission, dashboard, Windows setup.
2. Data engineering: dataset schema mapping, preprocessing, leakage-safe splits.
3. ML baseline: Random Forest and Isolation Forest; compare per-class precision/recall/F1 and false-positive rate.
4. Explainability: SHAP explanations for supported models; persist explanation summaries.
5. Persistence and identity: PostgreSQL, migrations, authentication, role-based access.
6. Network telemetry: parse Zeek or Suricata JSON logs from an authorized lab.
7. Correlation and incidents: group related alerts, incident lifecycle, analyst notes.
8. Hardening and evaluation: validation, tests, latency measurements, Docker, documentation.

## Initial API contract

- GET /api/health — service health.
- POST /api/events — submit a normalized event.
- GET /api/alerts — list recent alerts.
- GET /api/alerts/{alert_id} — retrieve one alert.
- GET /api/metrics — severity summary.

## Initial event fields

source_ip, destination_ip, destination_port, connection_count, failed_connections, bytes_transferred, protocol, description.

The initial API uses an in-memory store and transparent demo rules. Replace these with PostgreSQL and validated ML inference in later milestones.

## Model evaluation protocol

- Keep train, validation, and test partitions separate.
- Fit encoders/scalers only on training data.
- Avoid duplicate or near-duplicate leakage across partitions where possible.
- Report confusion matrix, per-class precision/recall/F1, macro-F1, weighted-F1, false-positive rate, and inference latency.
- Preserve a final holdout test set until model selection is complete.
- Do not advertise target metrics as achieved results.

## Safety and privacy

Use public datasets or traffic generated in a lab where the team has explicit authorization. Do not scan third-party systems. Do not commit credentials, personal data, raw packet captures, large datasets, or trained model artifacts to Git.


## 16-week delivery schedule

| Weeks | Activity | Milestone |
|---|---|---|
| 1–2 | Environment, research, requirements and repository | Foundation |
| 3–4 | Dataset acquisition, cleaning and preprocessing | Prepared dataset |
| 5–7 | Random Forest, XGBoost, Isolation Forest and evaluation | Detection engine |
| 8–9 | FastAPI, SQLAlchemy, authentication and storage | Backend |
| 10–11 | React dashboard and analyst workflows | Frontend |
| 12–13 | Zeek/Suricata record ingestion and correlation | Integrated system |
| 14 | Automated, manual and model evaluation | Test report |
| 15–16 | Deployment, synopsis, diagrams and viva preparation | Submission package |

## Team branches and review

Use main for stable integration, backend for API/database work, frontend for React/UI work and ml for model/dataset work. Merge through pull requests after tests. Avoid committing raw datasets, trained artifacts, credentials or private telemetry.

## Target repository organization

- backend/: FastAPI, SQLAlchemy persistence, auth, model service, API tests and dataset adapters.
- frontend/: React pages, reusable workspace components and API integration.
- ml/: model/dataset experiment notes and reproducibility instructions.
- network_monitoring/: Zeek/Suricata sample records and authorized-lab integration notes.
- docs/: synopsis, architecture, API, UML and test plan.
