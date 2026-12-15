# SentinelX — Viva and Presentation Preparation

## 60-second project explanation
SentinelX is an AI-assisted defensive cyber threat detection and incident investigation platform. It accepts normalized network-flow events and labelled CSV datasets. Its backend uses a Random Forest classifier for malicious-class confidence, an Isolation Forest for anomaly evidence, and transparent rules for contextual risk. These signals are combined into a risk score and displayed in a React analyst dashboard. Analysts can review alerts, update investigation status, create incidents, add notes, inspect audit records and export a PDF summary. It is an academic prototype, not a production IDS, and the current demonstration metrics come from synthetic data.

## Key technical points
- Frontend: React + Vite.
- Backend: Python + FastAPI.
- Database: SQLAlchemy with SQLite by default.
- Supervised model: Random Forest.
- Unsupervised model: Isolation Forest.
- Optional components: XGBoost and SHAP.
- Score: R = 0.50C + 0.30A + 0.20T.
- Labels: benign = 0, malicious = 1.
- Protocol codes: TCP = 0, UDP = 1, ICMP = 2, OTHER = 3.
- Roles: admin, analyst, viewer.
- Maximum administrator accounts: two.
- Zeek and Suricata support: normalized record endpoints, not live sensor deployment.

## Common viva questions and answers

### 1. What is SentinelX?
A defensive web application that combines machine-learning signals and contextual rules to prioritize network events and support incident investigation.

### 2. Why use a hybrid detection approach?
A supervised model can learn labelled patterns, an anomaly detector can identify unusual feature combinations, and contextual rules provide transparent operational evidence. Combining them provides more context than any single signal.

### 3. What does Random Forest do?
It combines predictions from multiple decision trees and returns a class prediction or class probability. SentinelX uses the malicious-class probability as its supervised confidence signal.

### 4. What does Isolation Forest do?
It isolates observations through randomized partitions. Unusual observations tend to be isolated with fewer splits. SentinelX normalizes its decision score into anomaly evidence; it is not an attack probability.

### 5. What is the hybrid risk formula?
R = 0.50C + 0.30A + 0.20T. C is classifier confidence, A is normalized anomaly evidence and T is contextual rule score, each represented on a 0–100 scale.

### 6. Why use rules if machine learning is available?
Rules provide understandable fallback behavior when a model is absent or incompatible, and add contextual signals such as repeated failed connections, high connection volume, sensitive ports or a Suricata signature alert.

### 7. What is SHAP?
SHAP is a model explanation method that estimates feature contributions to a prediction. In this project it is optional and is used for compatible Random Forest models.

### 8. What is the difference between classification and anomaly detection?
Classification learns from labelled examples to predict a known class. Anomaly detection identifies observations that differ from the learned distribution, without requiring attack labels for every observation.

### 9. Why remove duplicate rows?
Repeated feature/label rows can inflate the apparent amount of independent evidence and can make random-split evaluation overly optimistic.

### 10. What does the 100% accuracy mean in the current demonstration?
It means the model classified the held-out synthetic records correctly in that particular random split. It does not prove 100% accuracy on real traffic. A genuine dataset and leakage-aware evaluation are necessary.

### 11. What is a false positive?
A benign event incorrectly classified as malicious. The false-positive rate is FP / (FP + TN).

### 12. What is a false negative?
A malicious event incorrectly classified as benign. False negatives can allow suspicious activity to go unnoticed.

### 13. What is Zeek?
Zeek is a network security monitoring platform that produces structured logs. SentinelX accepts normalized Zeek connection records through an API endpoint.

### 14. What is Suricata?
Suricata is a network threat detection engine that can emit structured EVE JSON events. SentinelX accepts individual normalized Suricata records.

### 15. Does SentinelX block malicious traffic?
No. It analyzes submitted metadata, prioritizes alerts and supports human investigation. It does not scan, exploit, block or autonomously contain hosts.

### 16. Why FastAPI?
FastAPI provides typed request validation, API routing, dependency-based authentication and automatically generated OpenAPI/Swagger documentation.

### 17. Why React?
React supports a component-based interactive dashboard and separates the analyst interface from the backend API.

### 18. How is access controlled?
Users authenticate with credentials and receive a signed bearer token. Backend dependencies enforce roles for protected endpoints. The API also limits the platform to two administrator accounts.

### 19. What is an audit log?
A chronological record of important user and system actions, useful for traceability during security investigations.

### 20. What are the main limitations?
The current ML demonstration uses synthetic data; public-dataset performance has not yet been established. The ingestion endpoints are record-based rather than continuous sensor integrations. Production hardening and migrations are also outside the MVP.

## Honest claims for the viva
- Say “the model pipeline was trained and exercised on synthetic demonstration data.”
- Say “Random Forest and Isolation Forest were confirmed to load and score newly generated demo events.”
- Do not say “100% real-world accuracy.”
- Do not say “live network monitoring” or “automatic blocking.”
- Describe Zeek and Suricata support as record-based API ingestion.
- Describe SHAP and XGBoost as optional, not guaranteed active.
