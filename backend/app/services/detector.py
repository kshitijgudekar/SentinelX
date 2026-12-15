"""Hybrid detector: trained model when present, transparent rules otherwise."""
from functools import lru_cache
from pathlib import Path
import joblib
import numpy as np
from app.schemas.events import EventIn, AlertOut

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "sentinelx_model.joblib"
FEATURES = ["connection_count", "failed_connections", "bytes_transferred",
            "destination_port", "protocol_code", "duration_seconds"]
PROTOCOL_CODE = {"TCP": 0, "UDP": 1, "ICMP": 2, "OTHER": 3}


@lru_cache(maxsize=1)
def _load_model():
    if MODEL_PATH.exists():
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            return None
    return None


def _rule_score(event: EventIn):
    score, reasons = 5, []
    if event.failed_connections >= 20:
        score += 45; reasons.append("High number of failed connections")
    elif event.failed_connections >= 5:
        score += 20; reasons.append("Elevated failed connection count")
    if event.connection_count >= 500:
        score += 30; reasons.append("Unusually high connection volume")
    elif event.connection_count >= 100:
        score += 15; reasons.append("Elevated connection volume")
    if event.destination_port in {21, 22, 23, 3389, 445}:
        score += 15; reasons.append("Connection targets a commonly sensitive service port")
    if event.bytes_transferred >= 50_000_000:
        score += 10; reasons.append("Large data transfer volume")
    if event.description.startswith("Suricata alert:"):
        score += 25; reasons.append("Suricata source supplied a signature alert; validate signature context")
    return min(score, 100), reasons or ["No configured demo rule was triggered"]


def analyze_event(event: EventIn) -> AlertOut:
    rule_score, reasons = _rule_score(event)
    detector_name = "transparent-rules-v1"
    score = rule_score
    model = _load_model()
    if model:
        vector = np.array([[event.connection_count, event.failed_connections,
                            event.bytes_transferred, event.destination_port,
                            PROTOCOL_CODE[event.protocol], event.duration_seconds]], dtype=float)
        try:
            classifier = model["classifier"]
            rf_probability = float(classifier.predict_proba(vector)[0][1])
            probability = rf_probability
            xgb_probability = None
            if model.get("xgboost_classifier") is not None:
                try:
                    xgb_probability = float(model["xgboost_classifier"].predict_proba(vector)[0][1])
                    probability = 0.5 * rf_probability + 0.5 * xgb_probability
                except Exception:
                    xgb_probability = None
            anomaly = 0.0
            if "anomaly" in model:
                raw = float(model["anomaly"].decision_function(vector)[0])
                low, high = model.get("anomaly_bounds", (-0.2, 0.2))
                anomaly = float(np.clip((high - raw) / max(high - low, 1e-9) * 100, 0, 100))
            # R = 0.5C + 0.3A + 0.2T, where T is the contextual rule score.
            score = int(round(np.clip(0.50 * probability * 100 + 0.30 * anomaly + 0.20 * rule_score, 0, 100)))
            detector_name = "random-forest+isolation-forest"
            if xgb_probability is not None:
                detector_name = "random-forest+xgboost+isolation-forest"
            model_reasons = [f"Random Forest malicious-class confidence: {rf_probability*100:.1f}%"]
            if xgb_probability is not None:
                model_reasons.append(f"XGBoost malicious-class confidence: {xgb_probability*100:.1f}%")
            model_reasons += [f"Ensemble malicious-class confidence: {probability*100:.1f}%",
                              f"Isolation Forest normalized anomaly score: {anomaly:.1f}/100",
                              f"Contextual rule score: {rule_score}/100"]
            reasons = model_reasons + reasons
            try:
                import shap
                transformed = classifier[:-1].transform(vector)
                explainer = shap.TreeExplainer(classifier.named_steps["model"])
                shap_values = explainer.shap_values(transformed)
                if isinstance(shap_values, list):
                    values = np.asarray(shap_values[1])
                    row_values = values.reshape(-1, len(FEATURES))[0]
                else:
                    values = np.asarray(shap_values)
                    if values.ndim == 3:
                        row_values = values[0, :, 1] if values.shape[-1] > 1 else values[0, :, 0]
                    else:
                        row_values = values.reshape(-1, len(FEATURES))[0]
                top = sorted(zip(FEATURES, row_values), key=lambda item: abs(float(item[1])), reverse=True)[:3]
                reasons += [f"SHAP contribution — {name}: {float(value):+.4f}" for name, value in top]
            except Exception:
                reasons.append("SHAP explanation unavailable; confidence and detector evidence shown instead")
        except Exception:
            # A malformed/stale artifact must not make ingestion unavailable.
            score, detector_name = rule_score, "transparent-rules-v1 (model fallback)"

    severity = ("critical" if score >= 80 else "high" if score >= 60
                else "medium" if score >= 30 else "low")
    return AlertOut(source_ip=event.source_ip, destination_ip=event.destination_ip,
                    destination_port=event.destination_port, protocol=event.protocol,
                    connection_count=event.connection_count, failed_connections=event.failed_connections,
                    bytes_transferred=event.bytes_transferred, duration_seconds=event.duration_seconds,
                    risk_score=score, severity=severity,
                    verdict="suspicious" if score >= 30 else "normal",
                    reasons=reasons, detector=detector_name, description=event.description)
