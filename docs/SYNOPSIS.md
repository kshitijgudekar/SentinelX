# Project Synopsis: SentinelX

## Title

**SentinelX — Explainable AI-Based Adaptive Cyber Threat Detection and Incident Response Platform**

## Abstract

Modern networks generate large volumes of connection and security telemetry, making manual identification and prioritization of suspicious activity difficult. SentinelX is a defensive web-based research prototype that combines supervised classification, unsupervised anomaly detection and transparent contextual rules to support cyber-event triage. The platform accepts prepared labelled network-flow CSV files and normalized telemetry from authorized Zeek and Suricata sources. A Random Forest classifier estimates malicious-class confidence, while Isolation Forest produces an anomaly measure. A hybrid risk score combines supervised confidence, normalized anomaly score and contextual rule score. Optional SHAP explanations provide feature-level evidence for compatible supervised models. FastAPI provides event, alert, dataset, incident, authentication, audit and reporting APIs. A React dashboard enables analysts to review alerts, manage incidents and export a security summary. SQLite is used for the initial implementation. Evaluation uses public labelled datasets such as CICIDS2017, with dataset provenance, feature mapping and split methodology documented. SentinelX is an academic decision-support prototype and does not autonomously block traffic or replace a production IDS/SIEM.

## Problem statement

Security analysts must triage high-volume telemetry while distinguishing known malicious patterns from unusual behavior. A system that combines classification, anomaly scoring, contextual risk and interpretable evidence can help prioritize events and make the reasoning behind an alert more transparent.

## Objectives

1. Build a web application for defensive network event analysis.
2. Validate and preprocess labelled flow data.
3. Train and evaluate supervised and anomaly detection models.
4. Combine model outputs and contextual rules into a documented risk score.
5. Provide explainable evidence for model predictions where supported.
6. Support alert investigation, incident tracking and analyst notes.
7. Maintain user roles and audit records.
8. Generate a summary report for review.

## Scope

The first implementation focuses on CSV-based network-flow analysis and record-based Zeek/Suricata ingestion. It uses public datasets and authorized lab data. It does not scan external hosts, exploit vulnerabilities, block traffic or perform automated containment.

## Methodology

1. Collect a labelled public network-flow dataset.
2. Map source columns into the documented SentinelX feature schema.
3. Clean invalid values and inspect class distribution.
4. Split data into training and held-out evaluation partitions.
5. Train Random Forest and Isolation Forest; optionally train XGBoost.
6. Evaluate precision, recall, F1, confusion matrix and ROC-AUC.
7. Normalize the anomaly score using training-score quantiles.
8. Calculate risk R=0.5C+0.3A+0.2T.
9. Generate optional SHAP evidence for the supervised classifier.
10. Persist alerts and support incident workflows through the web application.

## Technology stack

React, Vite, JavaScript, Python, FastAPI, Pydantic, SQLite, Pandas, NumPy, scikit-learn, optional XGBoost, optional SHAP, Zeek, Suricata, Git and GitHub Actions.

## Team allocation

- Member 1 — AI/ML: datasets, preprocessing, model training, explainability and evaluation.
- Member 2 — Backend: FastAPI, persistence, authentication, ingestion, risk scoring and reports.
- Member 3 — Frontend/integration: React dashboard, analyst workflows, API integration, testing and deployment.

## Expected outcome

A working academic prototype that demonstrates labelled CSV preparation, model training, hybrid event scoring, record-based telemetry ingestion, authenticated analyst workflows, incident tracking, audit history and PDF summary reporting. Actual model performance will be reported only after experiments are run on a documented dataset.
