# SentinelX

**Explainable AI-Based Adaptive Cyber Threat Detection and Incident Response Platform** — a defensive academic major project designed for a 3-member beginner team using Windows and VS Code.

## Implemented modules

- React + Vite dark analyst workspace: Overview, Threat Alerts, Network Events, AI Detection, Data Sources, Datasets, Incidents, Reports, Audit Log and admin User Management.
- One-time first-admin bootstrap, persistent browser session restoration, eight-hour signed bearer tokens, PBKDF2 password hashing and admin/analyst/viewer role checks. A maximum of two administrator accounts is enforced by the API.
- FastAPI normalized event submission, alert detail/filtering, status lifecycle and dashboard metrics.
- SQLAlchemy persistence for alerts, users, incidents, analyst notes, datasets and audit records; SQLite is the default and PostgreSQL is supported through DATABASE_URL.
- Random Forest + Isolation Forest inference when a trained local artifact exists; transparent rules baseline otherwise.
- Optional XGBoost training and optional SHAP TreeExplainer feature contributions.
- Documented hybrid risk score: R=0.5C+0.3A+0.2T. Isolation Forest output is normalized anomaly evidence, not an attack probability.
- CICIDS2017 preparation adapter, CSV validation/upload, admin-triggered training and held-out evaluation output.
- Record-based Zeek conn.log and Suricata eve.json ingestion endpoints.
- PDF security summary export.
- Pytest checks, GitHub Actions backend/frontend CI, Dockerfiles and Docker Compose.
- Academic synopsis, architecture, API reference, dataset pipelines, test plan and beginner-friendly Windows user guide in docs/.

## Project documentation

- `docs/SYNOPSIS.md` — project synopsis and methodology
- `docs/USER_GUIDE.md` — Windows setup, workflows and demonstration checklist
- `docs/ARCHITECTURE.md` and `docs/uml/` — design and diagrams
- `docs/DATASET_PIPELINE.md` and `docs/UNSW_NB15_PIPELINE.md` — dataset preparation
- `docs/TEST_PLAN.md` — verification and research evaluation

## Final project handover documents

- `docs/PROJECT_REPORT.md` — complete academic report with architecture, methodology, local demonstration results and limitations
- `docs/VIVA_PREPARATION.md` — viva explanation and common questions
- `docs/DEMO_SCRIPT.md` — suggested 7–10 minute live demonstration
- `docs/FINAL_HANDOVER.md` — verification record, remaining checks and release checklist

## Important status and limitations

This is a substantial academic MVP, not a production SIEM/IDS. SQLite is the default database; PostgreSQL can be configured through DATABASE_URL with the optional psycopg driver, but production migrations and deployment hardening remain future work. Zeek and Suricata endpoints accept individual records but do not install sensors or provide streaming transport. SHAP and XGBoost are optional and require installation of the advanced ML requirements. A trained model and raw public dataset are not committed. Do not claim model performance until your team trains and evaluates it on a documented dataset. Synthetic demo events are not evidence of real network attacks.

The CICIDS adapter sets connection_count=1 and failed_connections=0 because the standard flow export does not provide reliable per-flow failed-handshake counts. Those fields are placeholders, not observed telemetry. See docs/DATASET_PIPELINE.md and docs/UNSW_NB15_PIPELINE.md.

## Optional advanced ML dependencies

For XGBoost training and SHAP feature explanations, activate the backend virtual environment and run:

    pip install -r requirements-ml.txt

If these packages are not installed, Random Forest + Isolation Forest and transparent evidence remain available; the detector reports when SHAP evidence is unavailable.

## Dataset preparation references

- CICIDS2017: docs/DATASET_PIPELINE.md and backend/prepare_cicids.py
- UNSW-NB15: docs/UNSW_NB15_PIPELINE.md and backend/prepare_unsw.py

Both adapters document their feature mappings and placeholder limitations. Preserve official train/test partitions for research evaluation where possible.

## Windows setup

### 1. Backend

Open PowerShell at the repository root:

    cd backend
    py -3.14 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    Copy-Item .env.example .env

Edit backend/.env and replace SENTINELX_SECRET_KEY with a random secret of at least 32 characters. Keep this file private and do not commit it.

Start the API:

    python -m uvicorn app.main:app --reload

Swagger: http://127.0.0.1:8000/docs

If your virtual environment already exists, activate it instead of creating it again.

### 2. Frontend (second PowerShell terminal)

Open a second terminal at the repository root:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. If your terminal is already inside frontend, do not run cd frontend again.

### 3. First login

The first time you open the web app, choose “First time? Create the initial admin account”. Use a unique username and a password of at least 12 characters. The first account is always an admin. Later accounts can be created by an admin using the authenticated registration API.

## Prepare UNSW-NB15

From the backend folder:

    python prepare_unsw.py "C:\\data\\UNSW_NB15_training-set.csv" "data\\unsw_train_prepared.csv"

Upload the prepared file through Datasets or pass it to train_model.py. The adapter uses the official binary label and preserves explicit placeholder caveats for connection_count and failed_connections.

## Train from the repository datasets folder

The repository-root `datasets/` folder can contain multiple SentinelX-schema CSV files. From the `backend` folder, activate the virtual environment and run:

    python train_model.py ..\datasets

The trainer reads every CSV in that folder, validates the required feature/label columns, combines the records, removes exact duplicate feature/label rows, makes a stratified held-out split and saves `app/models/sentinelx_model.joblib`. The admin Datasets page also provides **Train combined model from repository datasets**, which invokes the same pipeline against the repository-root folder. The running API reloads its cached detector after successful training.

Do not commit the generated model artifact. Synthetic datasets are useful for pipeline demonstrations only; their held-out scores do not establish real-world detection performance.

## Train a model with CICIDS2017

1. Obtain the CICIDS2017 MachineLearningCSV flow export from the Canadian Institute for Cybersecurity official dataset page. Keep raw data outside Git.
2. From the backend folder, prepare a sample:

    python prepare_cicids.py "C:\data\Monday-WorkingHours.pcap_ISCX.csv" "data\cicids_sample.csv" --limit 50000

3. Upload the prepared CSV through the Datasets page. It must have the SentinelX columns: connection_count, failed_connections, bytes_transferred, destination_port, protocol_code, duration_seconds, label.
4. An admin can select Train model. The backend runs training with a 10-minute timeout and writes the local artifact to app/models/sentinelx_model.joblib.
5. Restart the API after training so the detector loads the artifact.

The training script reports per-class classification results, accuracy, precision, recall, F1, confusion matrix and ROC-AUC where available. Use day/time-separated evaluation for stronger research claims; a random split can overstate generalization.

For optional XGBoost and SHAP support:

    pip install -r requirements-ml.txt

## PostgreSQL option

Install the optional driver from the backend folder:

    pip install -r requirements-postgres.txt

Set DATABASE_URL in backend/.env, for example:

    DATABASE_URL=postgresql+psycopg://sentinelx:your-password@localhost:5432/sentinelx

The application creates its tables on startup. Use a managed migration process before production upgrades.

## Docker

Create backend/.env as described above, then from the repository root:

    docker compose up --build

This uses SQLite in a named volume. For the optional PostgreSQL container:

    docker compose -f docker-compose.yml -f docker-compose.postgres.yml up --build

The Compose override uses a local demonstration password; replace it before any shared environment. Open http://localhost:5173 and API docs at http://localhost:8000/docs.

## Tests

Backend:

    cd backend
    .\.venv\Scripts\Activate.ps1
    python -m pytest -q

Frontend:

    cd frontend
    npm install
    npm run build

GitHub Actions runs both checks on pushes and pull requests to main.

## API overview

- GET /api/health
- POST /api/events
- POST /api/ingest/zeek
- POST /api/ingest/suricata
- GET /api/alerts and GET /api/alerts/{id}
- PATCH /api/alerts/{id}/status
- POST /api/auth/register and POST /api/auth/login
- POST /api/datasets/upload and POST /api/datasets/{id}/train
- GET/POST /api/incidents, PATCH /api/incidents/{id}, GET/POST /api/incidents/{id}/notes
- GET /api/audit
- GET /api/reports/summary and GET /api/reports/summary.pdf

See docs/API_REFERENCE.md for authentication and request details.

## Safety

Use public datasets, synthetic examples and systems for which the team has explicit authorization. SentinelX analyzes submitted connection metadata; it does not scan, exploit, block or automatically respond to hosts. It is an academic decision-support prototype, not a certified security product or the sole basis for incident response. Never commit credentials, private datasets, raw packet captures, personal data or trained model artifacts.
