# SentinelX ML workspace

The runnable training pipeline currently lives in backend/train_model.py so the FastAPI admin training endpoint and CLI use the same code. CICIDS2017 field mapping is in backend/prepare_cicids.py.

## Workflow

1. Obtain CICIDS2017 MachineLearningCSV from the official Canadian Institute for Cybersecurity source.
2. Run the adapter described in docs/DATASET_PIPELINE.md.
3. Inspect class counts, missing values and the placeholder feature caveats.
4. Train with the CLI or upload the prepared CSV and use the admin-only Train model action.
5. Save the evaluation output, dataset provenance and split method in your experiment report.

Optional XGBoost and SHAP dependencies: from backend run pip install -r requirements-ml.txt.

Do not commit raw datasets, trained joblib artifacts or private telemetry. The current training script uses a stratified random split as a baseline; use a day/time-separated holdout for final research evaluation.
