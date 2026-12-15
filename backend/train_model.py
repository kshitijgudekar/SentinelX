"""Train SentinelX models from a prepared, labelled CSV.

Required columns:
connection_count, failed_connections, bytes_transferred,
destination_port, protocol_code, duration_seconds, label

label must be 0/1 or benign/normal vs malicious/attack. Use a public dataset
such as CICIDS2017 only after mapping its fields to this documented schema.
"""
import argparse
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["connection_count", "failed_connections", "bytes_transferred",
            "destination_port", "protocol_code", "duration_seconds"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", help="Path to prepared labelled CSV")
    parser.add_argument("--output", default="app/models/sentinelx_model.joblib")
    args = parser.parse_args()
    frame = pd.read_csv(args.csv)
    missing = set(FEATURES + ["label"]) - set(frame.columns)
    if missing:
        raise SystemExit(f"Missing required columns: {', '.join(sorted(missing))}")
    x = frame[FEATURES].apply(pd.to_numeric, errors="coerce").replace([float("inf"), float("-inf")], pd.NA)
    raw_y = frame["label"]
    if raw_y.dtype == object:
        y = raw_y.astype(str).str.strip().str.lower().map(
            lambda v: 0 if v in {"0", "benign", "normal", "false"} else
            1 if v in {"1", "malicious", "attack", "true"} else None)
    else:
        y = pd.to_numeric(raw_y, errors="coerce")
    if y.isna().any() or not y.isin([0, 1]).all():
        raise SystemExit("The label column must contain only binary benign=0 and malicious=1 values.")
    valid = y.notna()
    x, y = x.loc[valid], y.loc[valid].astype(int)
    if y.nunique() != 2:
        raise SystemExit("The label column must contain both benign (0) and malicious (1) rows.")
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y)
    classifier = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("model", RandomForestClassifier(n_estimators=250, class_weight="balanced",
                                         random_state=42, n_jobs=-1, min_samples_leaf=2)),
    ])
    classifier.fit(x_train, y_train)
    predictions = classifier.predict(x_test)
    probabilities = classifier.predict_proba(x_test)[:, 1]
    anomaly = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("model", IsolationForest(n_estimators=200, contamination="auto", random_state=42)),
    ])
    anomaly.fit(x_train)
    train_anomaly_scores = anomaly.decision_function(x_train)
    anomaly_bounds = (float(pd.Series(train_anomaly_scores).quantile(0.01)),
                      float(pd.Series(train_anomaly_scores).quantile(0.99)))
    optional_xgb = None
    try:
        from xgboost import XGBClassifier
        optional_xgb = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", XGBClassifier(n_estimators=250, max_depth=6, learning_rate=0.08,
                                    subsample=0.85, colsample_bytree=0.85,
                                    eval_metric="logloss", random_state=42, n_jobs=-1)),
        ])
        optional_xgb.fit(x_train, y_train)
    except ImportError:
        print("XGBoost not installed; Random Forest remains the supervised model.")
    if optional_xgb is not None:
        xgb_predictions = optional_xgb.predict(x_test)
        print("Optional XGBoost evaluation:")
        print(classification_report(y_test, xgb_predictions, target_names=["benign", "malicious"]))
        print(f"XGBoost accuracy: {accuracy_score(y_test, xgb_predictions):.4f}")
        print(f"XGBoost F1: {f1_score(y_test, xgb_predictions, zero_division=0):.4f}")
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"classifier": classifier, "anomaly": anomaly,
                 "features": FEATURES, "training_rows": len(x_train),
                 "test_rows": len(x_test), "anomaly_bounds": anomaly_bounds, "xgboost_classifier": optional_xgb}, output)
    print("Held-out evaluation (not a guarantee of real-world performance):")
    print(classification_report(y_test, predictions, target_names=["benign", "malicious"]))
    print(f"Accuracy: {accuracy_score(y_test, predictions):.4f}")
    print(f"Precision: {precision_score(y_test, predictions, zero_division=0):.4f}")
    print(f"Recall: {recall_score(y_test, predictions, zero_division=0):.4f}")
    print(f"F1: {f1_score(y_test, predictions, zero_division=0):.4f}")
    matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
    print("Confusion matrix [benign, malicious]:")
    print(matrix)
    tn, fp, fn, tp = matrix.ravel()
    false_positive_rate = fp / (fp + tn) if (fp + tn) else 0.0
    print(f"False-positive rate: {false_positive_rate:.4f}")
    try:
        print(f"ROC-AUC: {roc_auc_score(y_test, probabilities):.4f}")
    except ValueError:
        print("ROC-AUC unavailable for this test split.")
    print(f"Saved model: {output}")


if __name__ == "__main__":
    main()
