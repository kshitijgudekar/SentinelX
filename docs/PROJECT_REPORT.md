# SentinelX — Final Academic Project Report

## Title
**SentinelX: Explainable AI-Based Adaptive Cyber Threat Detection and Incident Response Platform**

## Abstract
SentinelX is a defensive cybersecurity research prototype that accepts normalized network-flow events, evaluates them with a hybrid detection pipeline, and provides an analyst workspace for alert triage and incident documentation. The backend uses Python and FastAPI, the interface uses React and Vite, and SQLAlchemy provides persistence with SQLite as the default database. The machine-learning pipeline combines a Random Forest classifier, which estimates malicious-class confidence, an Isolation Forest anomaly score, and transparent contextual rules. The platform supports authenticated user roles, dataset registration and model training, alert investigation, incident notes, audit records, record-based Zeek and Suricata ingestion, and PDF summary export.

The local demonstration used three CSV files containing repeated synthetic records. The trainer loaded 3,900 raw rows, removed 1,200 duplicate feature/label rows, and used 2,700 rows for a stratified random split: 2,160 training rows and 540 held-out rows. The reported scores on that synthetic holdout were 1.00 for accuracy, precision, recall, F1 and ROC-AUC. These results demonstrate that the pipeline runs; they do not establish real-world detection performance. Evaluation on a documented public network-flow dataset with a leakage-aware split is required for research claims.

## 1. Introduction
Enterprise and campus networks produce large volumes of telemetry. Analysts need to prioritize suspicious events, understand why an event was flagged, and record investigation actions. SentinelX demonstrates a defensive workflow connecting model-assisted event scoring with an authenticated alert and incident management interface.

## 2. Problem Statement
A basic rule-only monitor can miss patterns that do not match predefined thresholds, while a classifier alone may provide limited context. SentinelX explores combining supervised classification, unsupervised anomaly scoring and transparent rules so alerts contain multiple forms of evidence and can be tracked through an investigation workflow.

## 3. Objectives
1. Build a web-based defensive network-event analysis application.
2. Accept labelled CSV files that follow a documented feature schema.
3. Train a Random Forest classifier and an Isolation Forest anomaly detector.
4. Combine model outputs with contextual rule evidence in a documented risk score.
5. Store alerts and support an investigation status lifecycle.
6. Provide user authentication, role-based permissions and audit records.
7. Support incident creation, status updates and analyst notes.
8. Normalize individual Zeek and Suricata records.
9. Export a PDF security summary.

## 4. Scope
### Included
- React/Vite analyst workspace.
- FastAPI REST API and Swagger documentation.
- SQLAlchemy persistence with SQLite by default.
- Admin, analyst and viewer roles; maximum of two administrator accounts.
- Random Forest + Isolation Forest inference, with a transparent rules fallback.
- Dataset validation, registration and administrator-triggered training.
- Alert queue, alert status changes, incidents and notes.
- Audit log and PDF summary.
- Record-based Zeek conn.log and Suricata eve.json ingestion.

### Excluded
- Autonomous blocking, host isolation or remediation.
- Port scanning, exploitation or offensive security functions.
- Installing or managing network sensors.
- Continuous packet capture or streaming telemetry transport.
- Production SIEM/IDS certification or high-availability deployment.

## 5. System Architecture
The React application sends authenticated HTTP requests to FastAPI. The API validates input, applies role checks, invokes the detector and persists records through SQLAlchemy. The detector calculates transparent contextual rules. When a compatible model artifact is available, it also obtains Random Forest probabilities and Isolation Forest anomaly evidence. The resulting alert is stored and returned to the frontend for triage.

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript, Vite |
| Backend | Python, FastAPI, Pydantic |
| Persistence | SQLAlchemy, SQLite by default |
| Data processing | Pandas, NumPy |
| Machine learning | scikit-learn Random Forest and Isolation Forest |
| Optional explainability | SHAP |
| Optional classifier | XGBoost |
| Reporting | ReportLab PDF |
| Telemetry formats | Zeek conn.log, Suricata eve.json |
| Version control / automation | Git, GitHub Actions |

## 6. Machine-Learning Methodology
### Input schema
The trainer expects these columns: connection_count, failed_connections, bytes_transferred, destination_port, protocol_code, duration_seconds and label. Labels are binary: benign = 0 and malicious = 1. Protocol codes are TCP = 0, UDP = 1, ICMP = 2 and OTHER = 3.

### Preprocessing and training
The training script reads one CSV file or all CSV files in a directory, converts feature columns to numeric values, rejects invalid labels, removes rows with non-finite features, removes exact feature/label duplicates, and uses a stratified 80/20 random split. The supervised pipeline uses median imputation and a 300-tree Random Forest with class weighting. The anomaly pipeline uses median imputation, standard scaling and a 200-estimator Isolation Forest.

### Hybrid risk score
**R = 0.50C + 0.30A + 0.20T**

- C is Random Forest malicious-class confidence on a 0–100 scale.
- A is normalized Isolation Forest anomaly evidence on a 0–100 scale.
- T is contextual rule score on a 0–100 scale.

The anomaly score is not a probability of attack. SHAP explanations are optional and depend on a compatible installation.

## 7. Demonstration Dataset and Results
The local training output supplied during project verification reported:

| Measure | Demonstration result |
|---|---:|
| Raw rows loaded | 3,900 |
| Exact duplicates removed | 1,200 |
| Rows retained | 2,700 |
| Training rows | 2,160 |
| Held-out rows | 540 |
| Accuracy | 1.0000 |
| Precision | 1.0000 |
| Recall | 1.0000 |
| F1 | 1.0000 |
| ROC-AUC | 1.0000 |
| Confusion matrix | [[300, 0], [0, 240]] |

**Interpretation:** the source files used in this demonstration were synthetic and included duplicated records. A random split of synthetic records can produce overly optimistic metrics. These values are a pipeline demonstration only, not evidence of generalization to real network traffic. Before making performance claims, evaluate on a genuine, documented public dataset, preserve official partitions where possible, and use time-separated or otherwise leakage-aware validation.

## 8. Security and Access Control
The application includes password hashing, signed bearer tokens, an initial-admin setup flow, role-based API authorization and an administrator cap. Admins manage users and model training; analysts investigate events and manage incidents; viewers have read-oriented access. The backend enforces the two-admin cap.

This academic implementation still requires a production security review, hardened secrets management, HTTPS termination, token revocation/refresh, rate limiting, CSRF review and database migration planning before exposure to untrusted networks.

## 9. Functional Modules
1. Overview dashboard and summary metrics.
2. Threat alert queue and alert detail/status workflow.
3. Network event records.
4. AI detection evidence and detector identity.
5. Data-source information and normalized record ingestion.
6. Dataset upload, validation and combined model training.
7. Incident tracking and analyst notes.
8. PDF security summary.
9. Audit history.
10. User management and role restrictions.

## 10. Verification Record
The following checks were reported as completed on the local Windows development environment:
- FastAPI started and Swagger opened at http://127.0.0.1:8000/docs.
- Vite production build completed successfully; Vite emitted a bundle-size advisory warning.
- The trained artifact existed at backend/app/models/sentinelx_model.joblib.
- Artifact inspection confirmed dictionary keys for classifier and anomaly pipelines.
- Direct backend import confirmed both pipelines load.
- A newly generated alert used detector identity random-forest+isolation-forest and returned a risk score of 71/100.
- The user interface showed two administrator accounts.

Automated CI was inspected during final handover. The run had 21 passing tests and two failures. A fix branch was created to isolate the Suricata rule test from optional model state and add the missing false-positive-rate metric. Do not describe CI as green until a new run reports success. A successful frontend build does not replace full end-to-end testing.

## 11. Limitations
- Current model demonstration data is synthetic; real-world effectiveness is unknown.
- Random train/test splitting may overestimate performance when records are duplicated or correlated.
- The detector depends on the quality and representativeness of input features.
- Zeek and Suricata endpoints accept individual records; sensor installation and streaming are not included.
- SHAP and XGBoost are optional.
- SQLite is the default; production PostgreSQL migration and operational hardening need separate validation.
- The application is not a certified production IDS/SIEM and should not be the sole basis for incident response.

## 12. Future Enhancements
1. Evaluate on a genuine public dataset such as CICIDS2017 or UNSW-NB15 with documented provenance and careful split methodology.
2. Add feature provenance and stronger data validation for each dataset adapter.
3. Add time-separated evaluation, false-positive analysis and inference-latency measurement.
4. Add secure sensor transport and batched ingestion.
5. Add database migrations, deployment secrets management and production observability.
6. Add token revocation/refresh, rate limiting and a security review.
7. Optimize frontend code splitting to reduce the initial JavaScript bundle.

## 13. Conclusion
SentinelX demonstrates an integrated defensive workflow connecting model-assisted network-event triage to alerts, incidents, audit history and reporting. Local verification confirmed that the trained Random Forest and Isolation Forest artifact can be loaded and used for new synthetic events. The system is suitable as an academic MVP demonstration. Its synthetic-data metrics must not be interpreted as real-world accuracy, and production deployment requires additional security and operational work.

## References and Project Resources
- CICIDS2017 dataset: Canadian Institute for Cybersecurity, University of New Brunswick.
- UNSW-NB15 dataset: Australian Centre for Cyber Security, UNSW Canberra.
- scikit-learn documentation: https://scikit-learn.org/
- FastAPI documentation: https://fastapi.tiangolo.com/
- Zeek documentation: https://docs.zeek.org/
- Suricata documentation: https://docs.suricata.io/
