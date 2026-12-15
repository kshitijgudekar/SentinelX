# SentinelX test plan

## Automated backend checks

Run from backend with the project virtual environment active:

    python -m pytest -q

Coverage includes API health, event validation and authentication, alert lifecycle, CICIDS and UNSW-NB15 preparation, Zeek and Suricata normalization, model-training smoke tests, auth bootstrap/login, incident notes, dataset upload/training, PDF reports and frontend build.

## Frontend build

Run from frontend:

    npm install
    npm run build

GitHub Actions executes backend pytest and the frontend production build on pushes and pull requests to main.

## Manual end-to-end acceptance

1. Copy backend/.env.example to backend/.env and replace the secret with a unique random 32+ character value.
2. Start FastAPI and Vite in separate PowerShell terminals.
3. Open the frontend; create the first administrator account.
4. Sign out and sign in again; verify invalid credentials are rejected.
5. Generate a synthetic event; confirm it appears in Overview and Threat Alerts.
6. Open alert details; confirm detector evidence and status updates.
7. Create an incident and verify it appears in the incident list.
8. Upload a prepared labelled CSV; verify row counts and label distribution.
9. As admin, train the model; verify metrics output and model artifact creation under backend/app/models/.
10. Restart the API and submit another event; verify the trained model is loaded.
11. Submit a test Zeek record and a test Suricata record using Swagger.
12. Verify the audit log records sign-in, dataset and incident actions.
13. Export the PDF summary.
14. Sign in as viewer and confirm admin-only pages/endpoints are denied.
15. Run Docker Compose only after supplying the backend environment file.

## Research evaluation protocol

Do not use synthetic demo alerts as ML test data. Record dataset source, version, sample size, label mapping, train/test split, duplicate handling and feature limitations. Report per-class precision, recall, F1, macro/weighted F1, confusion matrix, ROC-AUC where applicable, false-positive rate and inference latency. Prefer day/time-separated evaluation for CICIDS2017. Keep a final holdout untouched until model selection is complete.

## Known limitations to test and disclose

- SQLite is the default. PostgreSQL support is available through SQLAlchemy and DATABASE_URL; validate the PostgreSQL deployment configuration separately before production use.
- CSV upload validates and registers a prepared file; it does not convert arbitrary CICIDS/UNSW raw CSV schemas automatically. Use the documented CICIDS adapter first.
- connection_count=1 and failed_connections=0 in the CICIDS adapter are placeholders, not observed per-flow counts.
- Zeek/Suricata endpoints accept records; sensor installation, secure transport, batching and streaming are outside this MVP.
- Optional SHAP explanation may be unavailable for incompatible model/dependency versions; the API falls back to non-SHAP evidence.
- Security hardening, HTTPS termination, refresh/revocation tokens, rate limiting, CSRF protections and PostgreSQL migrations are not production-ready.
