# SentinelX

**Explainable, AI-assisted cyber event triage and incident investigation platform** — a defensive academic major project.

## Implemented

- React + Vite dark security dashboard with Overview, Threat Alerts, Network Events, AI Detection and Data Sources views.
- FastAPI event ingestion, alert listing/detail, metrics and analyst status lifecycle APIs.
- SQLite persistence for alerts.
- Transparent rules-based baseline detector.
- Optional Random Forest + Isolation Forest inference when a locally trained model artifact is available.
- CICIDS2017 flow CSV preparation adapter with explicit feature provenance caveats.
- Training script for prepared labelled flow data.
- API and dataset-adapter pytest tests.
- GitHub Actions workflow for backend tests and frontend production build.
- Dockerfiles and Docker Compose local stack.

**Not yet complete or independently verified:** SHAP per-event explanations, Zeek/Suricata live ingestion, authentication/RBAC, PostgreSQL, full incident case management, PDF evidence export and production deployment hardening. No trained model or raw dataset is committed. Until you train and validate a model on a documented dataset, the active detector may be the transparent rules baseline. Synthetic events are demonstrations, not real network detections.

## Architecture

Browser (React) → FastAPI → Pydantic validation → hybrid detector → SQLite alert store → dashboard and analyst status workflow.

## Run on Windows

### Backend
Open PowerShell at the repository root:

    cd backend
    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    python -m pip install -r requirements.txt
    python -m uvicorn app.main:app --reload

If the virtual environment already exists, activate it instead of creating it again. API docs: http://127.0.0.1:8000/docs

### Frontend (second terminal)
Open a second PowerShell at the repository root:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. If the terminal is already inside the frontend folder, do not run cd frontend again.

## Run with Docker

From the repository root, with Docker Desktop running:

    docker compose up --build

Open http://localhost:5173. The API is available at http://localhost:8000/docs. SQLite data is stored in a named Docker volume.

## Tests

Backend, from the backend folder with its virtual environment active:

    python -m pytest -q

Frontend production build, from the frontend folder:

    npm install
    npm run build

GitHub Actions runs both checks on pushes and pull requests to main.

## Prepare CICIDS2017 data

See docs/DATASET_PIPELINE.md for the dataset source, mapping, sample preparation and limitations.

Example PowerShell command from the backend folder:

    python prepare_cicids.py "C:\data\Monday-WorkingHours.pcap_ISCX.csv" "data\cicids_sample.csv" --limit 50000

Then train:

    python train_model.py "data\cicids_sample.csv"

The model is written to app/models/sentinelx_model.joblib. Restart the API after training. Review the held-out classification report and confusion matrix. Prefer day/time-aware evaluation; random splits can overstate generalization.

### CICIDS feature caveat

A CICIDS flow row is represented as connection_count=1 and failed_connections=0 because the standard flow export does not provide reliable failed-handshake counts. These are placeholders, not observed measurements. The model still receives byte volume, destination port, protocol and duration. Zeek aggregation is the planned source for genuine connection statistics.

## API quick reference

- GET /api/health
- POST /api/events
- POST /api/ingest/zeek — normalize and analyze one Zeek conn.log JSON record
- GET /api/alerts
- GET /api/alerts/{alert_id}
- PATCH /api/alerts/{alert_id}/status with {"status":"investigating"}
- GET /api/metrics

Example event:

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

## Safety and limitations

Use public datasets, synthetic examples and systems for which the team has explicit authorization. SentinelX analyzes submitted connection metadata; it does not scan, exploit, block or automatically respond to hosts. It is an academic MVP, not a certified IDS/SIEM or the sole basis for security decisions. Never commit credentials, raw packet captures, personal data, large datasets or trained model artifacts to Git.


## Zeek connection-log ingestion

The API accepts one JSON record matching Zeek conn.log field names:

    POST /api/ingest/zeek

Example request body:

    {
      "ts": 1700000000.0,
      "id.orig_h": "192.0.2.10",
      "id.resp_h": "198.51.100.20",
      "id.resp_p": 22,
      "proto": "tcp",
      "duration": 2.5,
      "orig_bytes": 120,
      "resp_bytes": 80,
      "conn_state": "REJ"
    }

This endpoint only parses a record supplied by the caller; it does not install
or operate a Zeek sensor. Feed it logs from an authorized lab or replay. Zeek
connection states commonly associated with failed/incomplete attempts are
mapped to one failed connection for that flow. Validate this mapping against
your Zeek version and collection policy before using it in an experiment.
