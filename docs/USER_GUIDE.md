# SentinelX User and Demonstration Guide

This guide is written for the three-member academic team. Use only public datasets, synthetic examples and telemetry from networks you are authorized to monitor.

## 1. Start the application on Windows

Open PowerShell in the cloned repository.

Backend terminal:

    cd backend
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    Copy-Item .env.example .env
    python -c "import secrets; print(secrets.token_urlsafe(48))"

Copy the generated value into SENTINELX_SECRET_KEY in backend/.env. Keep the file private.

Start the API:

    python -m uvicorn app.main:app --reload

Frontend terminal (from the repository root):

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173. API documentation is at http://127.0.0.1:8000/docs.

## 2. First-time administrator

On the login screen, choose the initial administrator setup. The first registered account is always assigned the admin role, regardless of the requested role. Later account creation is restricted to administrators. Use a password of at least 12 characters.

Roles:
- Admin: manage users, upload/train datasets, create/update incidents, investigate alerts, review audit records and export PDF.
- Analyst: create events, upload datasets, investigate alerts, manage incidents, review audit records and export PDF. Model training and user management are admin-only.
- Viewer: read dashboard, alerts, incidents, datasets and report summary. Write operations and PDF export are restricted.

## 3. Demonstrate event detection

1. Select Overview and generate a synthetic demo event.
2. Open Threat Alerts and select the event.
3. Review source/destination IP, destination port, protocol, flow statistics, risk score, severity and detector evidence.
4. Change status to investigating, resolved or false positive.
5. Confirm the dashboard metrics and audit log reflect the actions.

The rules-only detector works before model training. After a compatible artifact is saved at backend/app/models/sentinelx_model.joblib, restart the API to load it. The model loader caches the artifact for the process lifetime.

## 4. Prepare a public dataset

CICIDS2017:

    cd backend
    python prepare_cicids.py "C:\data\MachineLearningCSV\Monday-WorkingHours.pcap_ISCX.csv" "data\cicids_prepared.csv"

UNSW-NB15:

    python prepare_unsw.py "C:\data\UNSW_NB15_training-set.csv" "data\unsw_prepared.csv"

Use the resulting prepared CSV with the Datasets page. Keep a copy of the original source, dataset version, preprocessing output and class distribution for the report. Preserve official train/test partitions for final research evaluation. The web uploader accepts the normalized SentinelX schema, not arbitrary raw source schemas.

Important feature limitation: the CICIDS2017 and UNSW-NB15 adapters use connection_count=1 and failed_connections=0 as placeholders when the selected public flow exports do not provide reliable per-row values. These are not observed connection counts or failed handshakes. Discuss this limitation in the evaluation and future work.

## 5. Train and evaluate the model

1. Sign in as admin.
2. Open Datasets and upload the prepared CSV.
3. Check total rows, valid rows and benign/malicious label counts.
4. Select Train model.
5. Save the training output, including accuracy, precision, recall, F1, confusion matrix, false-positive rate and ROC-AUC where available.
6. Verify the model artifact exists under backend/app/models/.
7. Restart the backend and submit new test events.

For optional XGBoost and SHAP:

    cd backend
    pip install -r requirements-ml.txt

The supervised classifier output is a malicious-class confidence. Isolation Forest is an anomaly score, not a probability. The hybrid score is R=0.5C+0.3A+0.2T, where C is supervised confidence on a 0–100 scale, A is normalized anomaly evidence on a 0–100 scale, and T is contextual rule score on a 0–100 scale. SHAP feature contributions explain the Random Forest component when compatible dependencies are available.

Do not use synthetic demo events to claim model accuracy. Prefer time-separated evaluation and document duplicate handling, class imbalance and data leakage controls.

## 6. Ingest Zeek and Suricata records

The API accepts one JSON record per request:
- POST /api/ingest/zeek
- POST /api/ingest/suricata

Use Swagger at /docs or a client with a valid admin/analyst bearer token. Example JSON records are in network_monitoring/sample_logs/. The sample IPs are documentation-only ranges. Endpoints normalize records; they do not install sensors, configure packet capture, or establish a streaming transport.

## 7. Incidents, audit and reports

- Create an incident from the Incidents workspace.
- Optionally associate selected alert IDs.
- Change incident status and severity.
- Add timestamped analyst notes.
- Review authentication, event, incident, dataset and report actions in Audit Log.
- Export the PDF security summary from Reports.

## 8. Automated checks

Backend:

    cd backend
    .\.venv\Scripts\Activate.ps1
    python -m pytest -q

Frontend (new terminal):

    cd frontend
    npm install
    npm run build

GitHub Actions runs backend tests and frontend build. Passing CI verifies automated checks and compilation, not a complete manual acceptance test on your team's machines.

## 9. Final demonstration checklist

- [ ] First admin setup and login
- [ ] Analyst and viewer accounts
- [ ] Synthetic event and alert investigation
- [ ] Alert status lifecycle
- [ ] CICIDS2017 or UNSW-NB15 prepared dataset upload
- [ ] Model training and recorded evaluation metrics
- [ ] Model-backed inference after API restart
- [ ] SHAP explanation when optional dependency is installed
- [ ] Zeek sample ingestion
- [ ] Suricata sample ingestion
- [ ] Incident creation, assignment if used, status and notes
- [ ] Audit log
- [ ] PDF report
- [ ] Backend tests and frontend build
- [ ] Limitations and ethical/authorized-use statement in presentation
