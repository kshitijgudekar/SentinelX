# SentinelX

**Explainable AI-Based Adaptive Cyber Threat Detection and Incident Response Platform**

SentinelX is a defensive cybersecurity web application designed to ingest network/security events, identify suspicious activity, explain model predictions, prioritize alerts, and support incident investigation.

## Project status

Stage 1: Foundation scaffold. This repository contains the application skeleton and a deterministic demo event-scoring pipeline. Trained ML models, SHAP explanations, PostgreSQL persistence, and Zeek/Suricata ingestion are planned stages—not completed capabilities yet.

## Stack

- Frontend: React + Vite
- Backend: Python + FastAPI
- Initial event store: in-memory (development only)
- Planned database: PostgreSQL
- Planned ML: scikit-learn, XGBoost, Isolation Forest
- Planned explainability: SHAP
- Planned telemetry: Zeek or Suricata JSON logs

## Run on Windows

Requirements: Python 3.11+, Node.js 20+, Git. VS Code is recommended.

### Backend

Open PowerShell in the repository:

    cd backend
    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    uvicorn app.main:app --reload

If PowerShell blocks activation, run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass in that terminal, then activate again.

API: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs

### Frontend

Open a second PowerShell terminal:

    cd frontend
    npm install
    npm run dev

Open the Vite URL printed in the terminal (normally http://localhost:5173).

## Demo workflow

1. Start both services.
2. Open the dashboard.
3. Select Generate demo event to submit a synthetic event.
4. Review the risk score and reasons.
5. Explore the API at /docs.

Demo events are synthetic. The initial scorer is a transparent rule-based placeholder, not a trained AI model or production IDS.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Service health |
| GET | /api/alerts | List recent alerts |
| POST | /api/events | Analyze an event |
| GET | /api/metrics | Dashboard summary |

## Team

- Member 1 — AI/ML: datasets, preprocessing, model training, evaluation, SHAP.
- Member 2 — Backend: FastAPI, database, authentication, ingestion, API tests.
- Member 3 — Frontend/integration: React dashboard, visualizations, incident workflow.

See docs/IMPLEMENTATION_PLAN.md for the staged roadmap.
