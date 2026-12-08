"""Мониторинг дрифта: data drift, concept drift, performance decay.

Data drift — Evidently (DatasetDriftMetric + ColumnDriftMetric), fallback на PSI.
Performance decay — сравнение качества модели (F1) baseline vs current (sklearn).
Concept drift — сдвиг распределения целевой переменной (PSI) + деградация качества.

Вывод: drift_flag.json (для Airflow-триггера), drift_metrics.json (для дашборда),
HTML-отчёт Evidently (если доступен).
"""
import os
import json
from datetime import datetime

import numpy as np
import pandas as pd

# UCI Credit Card (база из 3 сем, pd-pipeline): target + 20 числовых признаков
TARGET = "default.payment.next.month"
PREDICTION = "prediction"
FEATURES = (
    ["LIMIT_BAL", "AGE"]
    + ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
    + [f"BILL_AMT{i}" for i in range(1, 7)]
    + [f"PAY_AMT{i}" for i in range(1, 7)]
)
PSI_THRESHOLD = 0.2

DEFAULTS = {
    "REFERENCE_DATA_PATH": "s3://credit-data/reference/train.parquet",
    "CURRENT_DATA_PATH": "s3://credit-data/production/latest.parquet",
    "OUTPUT_DIR": "/reports",
}


def get_config():
    return {
        "reference_path": os.getenv("REFERENCE_DATA_PATH", DEFAULTS["REFERENCE_DATA_PATH"]),
        "current_path": os.getenv("CURRENT_DATA_PATH", DEFAULTS["CURRENT_DATA_PATH"]),
        "output_dir": os.getenv("OUTPUT_DIR", DEFAULTS["OUTPUT_DIR"]),
        "drift_threshold": float(os.getenv("DRIFT_THRESHOLD", "0.15")),
        "decay_threshold": float(os.getenv("DECAY_THRESHOLD", "0.05")),
        "target_psi_threshold": float(os.getenv("TARGET_PSI_THRESHOLD", "0.2")),
    }


def load_data(path: str) -> pd.DataFrame:
    if path.startswith("s3://"):
        import boto3
        from io import BytesIO
        parts = path.split("/")
        bucket, key = parts[2], "/".join(parts[3:])
        s3 = boto3.client(
            "s3",
            endpoint_url="https://storage.yandexcloud.net",
            aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
            aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
        )
        obj = s3.get_object(Bucket=bucket, Key=key)
        return pd.read_parquet(BytesIO(obj["Body"].read()))
    return pd.read_parquet(path)


def psi(expected: pd.Series, actual: pd.Series, bins: int = 10) -> float:
    """Population Stability Index."""
    lo = min(float(expected.min()), float(actual.min()))
    hi = max(float(expected.max()), float(actual.max()))
    edges = np.linspace(lo, hi, bins + 1)
    exp_pct = np.histogram(expected, edges)[0] / len(expected)
    act_pct = np.histogram(actual, edges)[0] / len(actual)
    exp_pct = np.clip(exp_pct, 1e-4, None)
    act_pct = np.clip(act_pct, 1e-4, None)
    return float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))


def model_quality(df: pd.DataFrame) -> dict:
    from sklearn.metrics import f1_score, accuracy_score, roc_auc_score
    y, pred = df[TARGET], df[PREDICTION]
    q = {"f1": float(f1_score(y, pred)), "accuracy": float(accuracy_score(y, pred))}
    try:
        q["roc_auc"] = float(roc_auc_score(y, pred))
    except ValueError:
        q["roc_auc"] = None
    return q


def detect_data_drift(reference: pd.DataFrame, current: pd.DataFrame, drift_threshold: float) -> dict:
    """Data drift via Evidently, fallback на PSI по каждому признаку."""
    try:
        from evidently import ColumnMapping
        from evidently.report import Report
        from evidently.metrics import DatasetDriftMetric, ColumnDriftMetric
        cm = ColumnMapping(target=TARGET, prediction=PREDICTION)
        metrics = [DatasetDriftMetric()] + [ColumnDriftMetric(column_name=c) for c in FEATURES]
        report = Report(metrics=metrics)
        report.run(reference_data=reference, current_data=current, column_mapping=cm)
        ds = report.as_dict()["metrics"][0]["result"]
        return {
            "detected": bool(ds["dataset_drift"]),
            "share_of_drifted_columns": float(ds["share_of_drifted_columns"]),
            "drifted_columns": list(ds.get("drifted_columns", [])),
            "engine": "evidently",
        }
    except Exception as e:
        print(f"Evidently недоступен ({e}), fallback на PSI")
        drifted = [
            c for c in FEATURES
            if c in reference.columns and c in current.columns and psi(reference[c], current[c]) > PSI_THRESHOLD
        ]
        share = len(drifted) / len(FEATURES)
        return {
            "detected": share > drift_threshold,
            "share_of_drifted_columns": share,
            "drifted_columns": drifted,
            "engine": "psi-fallback",
        }


def save_html_report(reference: pd.DataFrame, current: pd.DataFrame, path: str) -> bool:
    try:
        from evidently import ColumnMapping
        from evidently.report import Report
        from evidently.metrics import (
            DatasetDriftMetric,
            ColumnDriftMetric,
            ClassificationQualityMetric,
        )
        cm = ColumnMapping(target=TARGET, prediction=PREDICTION)
        report = Report(metrics=[
            DatasetDriftMetric(),
            *[ColumnDriftMetric(column_name=c) for c in FEATURES],
            ClassificationQualityMetric(),
        ])
        report.run(reference_data=reference, current_data=current, column_mapping=cm)
        report.save_html(path)
        return True
    except Exception as e:
        print(f"HTML-отчёт пропущен: {e}")
        return False


def main():
    cfg = get_config()
    reference = load_data(cfg["reference_path"])
    current = load_data(cfg["current_path"])

    data_drift = detect_data_drift(reference, current, cfg["drift_threshold"])

    baseline_q = model_quality(reference)
    current_q = model_quality(current)
    f1_drop = baseline_q["f1"] - current_q["f1"]
    performance_decay = f1_drop > cfg["decay_threshold"]

    target_psi = psi(reference[TARGET], current[TARGET])
    concept_drift = (target_psi > cfg["target_psi_threshold"]) or performance_decay

    drift_detected = data_drift["detected"] or performance_decay or concept_drift

    output_dir = cfg["output_dir"]
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_html_report(reference, current, f"{output_dir}/drift_{timestamp}.html")

    metrics = {
        "timestamp": timestamp,
        "data_drift": data_drift,
        "model_quality": {"baseline": baseline_q, "current": current_q, "f1_drop": f1_drop},
        "performance_decay": {
            "detected": bool(performance_decay),
            "f1_drop": f1_drop,
            "threshold": cfg["decay_threshold"],
        },
        "concept_drift": {
            "detected": bool(concept_drift),
            "target_psi": target_psi,
            "threshold": cfg["target_psi_threshold"],
        },
        "drift_detected": bool(drift_detected),
    }
    with open(f"{output_dir}/drift_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    with open(f"{output_dir}/drift_flag.json", "w") as f:
        json.dump({"drift_detected": bool(drift_detected), "timestamp": timestamp}, f)

    # Prometheus textfile (для дашборда через textfile collector / pushgateway)
    prom = [
        "# HELP drift_detected Whether drift was detected (1/0)",
        "# TYPE drift_detected gauge",
        f"drift_detected {int(drift_detected)}",
        "# HELP drift_share_of_columns Share of drifted feature columns",
        "# TYPE drift_share_of_columns gauge",
        f"drift_share_of_columns {data_drift['share_of_drifted_columns']:.4f}",
        "# HELP model_f1_score Model F1 score",
        "# TYPE model_f1_score gauge",
        f'model_f1_score{{period="baseline"}} {baseline_q["f1"]:.4f}',
        f'model_f1_score{{period="current"}} {current_q["f1"]:.4f}',
        "# HELP model_accuracy Model accuracy",
        "# TYPE model_accuracy gauge",
        f'model_accuracy{{period="baseline"}} {baseline_q["accuracy"]:.4f}',
        f'model_accuracy{{period="current"}} {current_q["accuracy"]:.4f}',
        "# HELP drift_target_psi PSI of target distribution (concept drift proxy)",
        "# TYPE drift_target_psi gauge",
        f"drift_target_psi {target_psi:.4f}",
    ]
    with open(f"{output_dir}/drift_metrics.prom", "w") as f:
        f.write("\n".join(prom) + "\n")

    print(json.dumps(metrics, indent=2))
    if drift_detected:
        print("ALERT: дрифт обнаружен — запуск переобучения")


if __name__ == "__main__":
    main()
