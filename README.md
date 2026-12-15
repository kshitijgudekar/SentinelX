# SentinelX

**Explainable, AI-assisted cyber event triage and incident investigation platform** — a defensive academic project.

## Current implementation status

This repository contains a runnable local MVP:
- React + Vite security dashboard.
- FastAPI event-ingestion, alert-list/detail, metrics and alert-status APIs.
- SQLite persistence (alerts survive API restarts).
- Transparent rules-based fallback detector.
- Optional trained Random Forest + Isolation Forest inference when a model artifact is present.
- Training script for a prepared, labelled flow CSV.
- Pytest API checks.

**Not yet implemented:** a validated CICIDS2017 preprocessing pipeline, SHAP explanations, live Zeek/Suricata ingestion, authentication/RBAC, PostgreSQL, production deployment hardening, and full incident case management. No trained model is committed. Until a model is trained and validated on a documented dataset, the default detector is a rules-based baseline. Do not present synthetic/demo events as real network detections.

## Architecture

Browser (React) → FastAPI → validation → hybrid detector → SQLite alert store → dashboard and analyst status workflow.

## Run on Windows

### Backend
Open PowerShell:
```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
If you already created and activated `.venv`, skip the first two commands. API docs: http://127.0.0.1:8000/docs

### Frontend (second terminal)
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

## Test backend
From the `backend` folder with its virtual environment active:
```powershell
python -m pytest -q
```

## Train the optional ML model

Prepare a labelled CSV with these feature columns:
- `connection_count`: number of flows/connections in the aggregation window
- `failed_connections`: failed connection count
- `bytes_transferred`: bytes in the flow/window
- `destination_port`: integer destination port
- `protocol_code`: TCP=0, UDP=1, ICMP=2, OTHER=3
- `duration_seconds`: flow/window duration
- `label`: benign=0 or malicious=1

Map and document original dataset columns before training. Do not blindly rename unrelated CICIDS columns: define and validate aggregation semantics first.
```powershell
cd backend
python train_model.py path\to\prepared_flows.csv
```
The model is written to `backend/app/models/sentinelx_model.joblib`. Restart the API after training. Review held-out precision, recall, F1, confusion matrix, ROC-AUC and false-positive rate. A random split alone can overstate generalization; prefer time/host-aware splits when possible.

## API quick reference

- `GET /api/health`
- `POST /api/events`
- `GET /api/alerts`
- `GET /api/alerts/{alert_id}`
- `PATCH /api/alerts/{alert_id}/status` with `{"status":"investigating"}`
- `GET /api/metrics`

Example event body:
```json
{
  "source_ip": "192.0.2.45",
  "destination_ip": "198.51.100.12",
  "destination_port": 22,
  "connection_count": 180,
  "failed_connections": 24,
  "bytes_transferred": 4096,
  "protocol": "TCP",
  "description": "Synthetic lab event"
}
```

## Safety and limitations

Use public datasets, synthetic examples and systems for which you have explicit authorization. This MVP analyzes submitted metadata; it does not scan, exploit, block, or automatically respond to hosts. It is not a certified IDS/SIEM and should not be used as the sole basis for security decisions.

## Suggested next milestones

1. Reproducible CICIDS2017 ingestion and feature mapping with data provenance.
2. SHAP explanations with per-alert feature attribution and model version tracking.
3. Zeek JSON log adapter and replay mode for authorized lab captures.
4. PostgreSQL migrations, authentication, RBAC and audit log.
5. Incident case management, evidence timeline and PDF export.
6. Docker Compose, CI tests, security review and deployment documentation.
