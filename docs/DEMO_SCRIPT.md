# SentinelX — Live Demonstration Script

## Preparation
1. Start the backend from the backend folder using: .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
2. Start the frontend from the frontend folder using: npm run dev
3. Open http://localhost:5173 and sign in with the administrator account.
4. Keep Swagger available at http://127.0.0.1:8000/docs if API evidence is needed.
5. Do not show or disclose the contents of backend/.env, passwords or access tokens.

## Demonstration sequence (about 7–10 minutes)
1. **Overview:** explain the platform and show the dashboard metrics.
2. **AI Detection:** explain Random Forest confidence, Isolation Forest anomaly evidence and transparent rules. Mention that the trained model artifact is local and optional SHAP/XGBoost may not be installed.
3. **Datasets:** show the combined training output. State clearly that the current files are synthetic demonstration data and the 100% held-out score is not real-world performance.
4. **Threat Alerts:** click Generate demo event, refresh the alert queue and open the newest event. Point out detector identity, risk score, severity and evidence. A previously verified event returned detector identity random-forest+isolation-forest and risk 71/100.
5. **Alert investigation:** change the alert status to investigating and explain why status tracking matters.
6. **Incidents:** create an incident, associate an alert if the interface supports it, update status and add an analyst note.
7. **Audit Log:** show that actions are recorded.
8. **Reports:** export the PDF security summary.
9. **User Management:** show the admin/analyst/viewer roles and the two-admin cap. Do not delete or deactivate the only active administrator during the demonstration.
10. **Close:** summarize scope and limitations.

## Closing statement
SentinelX is an academic defensive decision-support prototype. It demonstrates a model-assisted event scoring pipeline and analyst investigation workflow. It does not replace production network sensors or a certified SIEM/IDS, and the current synthetic dataset results are not a claim of real-world detection performance.
