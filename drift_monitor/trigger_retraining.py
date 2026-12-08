"""Триггер переобучения в Airflow по дрифту.

Читает drift_flag.json; если drift_detected — POST в Airflow REST API
для запуска DAG credit_model_retrain.
"""
import os
import json

import requests

AIRFLOW_URL = os.getenv("AIRFLOW_URL", "http://airflow.default.svc.cluster.local:8080")
AIRFLOW_USER = os.getenv("AIRFLOW_USER", "admin")
AIRFLOW_PASSWORD = os.getenv("AIRFLOW_PASSWORD", "admin")
DAG_ID = os.getenv("DAG_ID", "credit_model_retrain")
DRIFT_FLAG_PATH = os.getenv("DRIFT_FLAG_PATH", "/reports/drift_flag.json")
DRIFT_METRICS_PATH = os.getenv("DRIFT_METRICS_PATH", "/reports/drift_metrics.json")


def main():
    with open(DRIFT_FLAG_PATH) as f:
        flag = json.load(f)

    if not flag.get("drift_detected"):
        print("Дрифт не обнаружен — триггер переобучения не нужен")
        return

    conf = {"trigger": "drift", "drift_flag": flag}
    try:
        with open(DRIFT_METRICS_PATH) as f:
            conf["drift_metrics"] = json.load(f)
    except OSError:
        pass

    url = f"{AIRFLOW_URL}/api/v1/dags/{DAG_ID}/dagRuns"
    resp = requests.post(
        url,
        auth=(AIRFLOW_USER, AIRFLOW_PASSWORD),
        json={"conf": conf},
        timeout=30,
    )
    print(f"Airflow trigger: {resp.status_code} {resp.text[:200]}")
    if resp.status_code not in (200, 201):
        raise RuntimeError(f"Не удалось запустить переобучение: {resp.status_code}")
    print(f"DAG {DAG_ID} запущен по дрифту")


if __name__ == "__main__":
    main()
