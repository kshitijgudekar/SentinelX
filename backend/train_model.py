"""Train SentinelX Random Forest + Isolation Forest from one or more labelled CSV files.

Pass a CSV file or a directory. A directory is read as a collection of CSV files.
Required columns: connection_count, failed_connections, bytes_transferred,
destination_port, protocol_code, duration_seconds, label.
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


def load_datasets(source: Path):
    files = sorted(source.glob("*.csv")) if source.is_dir() else [source]
    files = [p for p in files if p.is_file() and p.suffix.lower() == ".csv"]
    if not files:
        raise SystemExit(f"No CSV files found in: {source}")
    frames = []
    for path in files:
        try:
            frame = pd.read_csv(path, low_memory=False)
        except Exception as exc:
            raise SystemExit(f"Could not read {path.name}: {exc}")
        missing = set(FEATURES + ["label"]) - set(frame.columns)
        if missing:
            raise SystemExit(f"{path.name} is missing required columns: {', '.join(sorted(missing))}")
        frame = frame[FEATURES + ["label"]].copy()
        frames.append(frame)
        print(f"Loaded {len(frame):,} rows from {path.name}")
    combined = pd.concat(frames, ignore_index=True)
    return combined, [p.name for p in files]


def main():
    parser = argparse.ArgumentParser(description="Train SentinelX from a CSV file or a directory of CSV files.")
    parser.add_argument("source", nargs="?", default=str(Path(__file__).resolve().parents[1] / "datasets"),
                        help="CSV file or folder containing CSV files (default: repository datasets/)")
    parser.add_argument("--output", default="app/models/sentinelx_model.joblib")
    args = parser.parse_args()

    frame, source_files = load_datasets(Path(args.source))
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
    x, y = x, y.astype(int)
    finite = x.notna().all(axis=1)
    x, y = x.loc[finite], y.loc[finite]
    if y.nunique() != 2:
        raise SystemExit("The combined data must contain both benign (0) and malicious (1) rows.")
    if len(y) < 20 or y.value_counts().min() < 2:
        raise SystemExit("At least 20 valid rows and at least 2 rows in each class are required.")

    clean = x.copy()
    clean["label"] = y
    before = len(clean)
    clean = clean.drop_duplicates()
    removed = before - len(clean)
    y = clean.pop("label").astype(int)
    x = clean
    if y.value_counts().min() < 2:
        raise SystemExit("Not enough examples remain in each class after duplicate removal.")

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y)
    classifier = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("model", RandomForestClassifier(n_estimators=300, class_weight="balanced",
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
    scores = anomaly.decision_function(x_train)
    anomaly_bounds = (float(pd.Series(scores).quantile(0.01)), float(pd.Series(scores).quantile(0.99)))

    matrix = confusion_matrix(y_test, predictions, labels=[0, 1])
    tn, fp, fn, tp = (int(value) for value in matrix.ravel())
    false_positive_rate = float(fp / (fp + tn)) if (fp + tn) else 0.0
    metrics = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "false_positive_rate": false_positive_rate,
        "confusion_matrix": matrix.tolist(),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({
        "classifier": classifier, "anomaly": anomaly, "features": FEATURES,
        "training_rows": int(len(x_train)), "test_rows": int(len(x_test)),
        "anomaly_bounds": anomaly_bounds, "xgboost_classifier": None,
        "source_files": source_files, "total_rows": int(len(x)),
        "duplicates_removed": int(removed), "evaluation": metrics,
        "synthetic_data_warning": any("synthetic" in name.lower() for name in source_files),
    }, output)

    print("\nCombined training summary")
    print(f"Source files: {', '.join(source_files)}")
    print(f"Rows used: {len(x):,} | duplicates removed: {removed:,}")
    print(f"Training rows: {len(x_train):,} | held-out rows: {len(x_test):,}")
    print("\nHeld-out evaluation (random split; not a guarantee of real-world performance):")
    print(classification_report(y_test, predictions, target_names=["benign", "malicious"]))
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print(f"Precision: {metrics['precision']:.4f}")
    print(f"Recall: {metrics['recall']:.4f}")
    print(f"F1: {metrics['f1']:.4f}")
    print(f"ROC-AUC: {metrics['roc_auc']:.4f}")
    print(f"False-positive rate: {metrics['false_positive_rate']:.4f}")
    print("Confusion matrix [benign, malicious]:")
    print(metrics["confusion_matrix"])
    print(f"Saved model: {output}")


if __name__ == "__main__":
    main()
