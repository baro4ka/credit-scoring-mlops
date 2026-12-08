import os
import subprocess
from datetime import datetime, timedelta

from airflow import DAG
from airflow.exceptions import AirflowSkipException
from airflow.operators.python import PythonOperator
from airflow.providers.cncf.kubernetes.operators.pod import KubernetesPodOperator

# Существующий реестр (вариант А, переиспользуем из проекта 3 сем)
REGISTRY = "cr.yandex/crpk4u2d1dcukcnbk0jv"


def check_new_data(**context):
    """Data trigger: пропуск, если новой порции данных нет.

    Сравнивает timestamp последней порции в S3 с меткой последнего обучения.
    Если новых данных нет — AirflowSkipException (остальные задачи не запускаются).
    """
    import boto3
    from io import BytesIO
    import pandas as pd

    s3 = boto3.client(
        "s3",
        endpoint_url="https://storage.yandexcloud.net",
        aws_access_key_id=os.environ.get("S3_ACCESS_KEY"),
        aws_secret_access_key=os.environ.get("S3_SECRET_KEY"),
    )
    bucket = "credit-data"
    key = "production/latest.parquet"
    obj = s3.get_object(Bucket=bucket, Key=key)
    df = pd.read_parquet(BytesIO(obj["Body"].read()))

    last_trained = os.environ.get("LAST_TRAINED_TS", "2000-01-01")
    if "timestamp" in df.columns:
        newest = df["timestamp"].max()
        if str(newest) <= last_trained:
            raise AirflowSkipException(f"Нет новых данных после {last_trained} (последний: {newest})")
    context["ti"].xcom_push(key="rows", value=len(df))
    print(f"Новых строк: {len(df)}")


def validate_metrics(**context):
    import json
    with open("/models/candidate_metrics.json") as f:
        candidate = json.load(f)
    with open("/models/production_metrics.json") as f:
        production = json.load(f)
    if candidate["f1"] < production["f1"] - 0.01:
        raise ValueError(
            f"Candidate F1 {candidate['f1']} хуже production {production['f1']}. Rollback."
        )
    return "validation_passed"


def run_model_tests(**context):
    """Авто-тестирование candidate-модели перед деплоем (unit-тесты API)."""
    result = subprocess.run(
        ["pytest", "/tests/unit/", "-v"],
        capture_output=True, text=True,
        env={**os.environ, "MODEL_PATH": "/models/candidate.onnx"},
    )
    print(result.stdout[-2000:])
    if result.returncode != 0:
        print(result.stderr[-2000:])
        raise RuntimeError("Unit-тесты candidate-модели не прошли")
    return "tests_passed"


def deploy_new_model(**context):
    image_tag = os.environ.get("IMAGE_TAG", "latest")
    subprocess.run([
        "kubectl", "set", "image",
        "deployment/credit-backend",
        f"backend={REGISTRY}/credit-backend:{image_tag}",
    ], check=True)
    subprocess.run([
        "kubectl", "rollout", "status", "deployment/credit-backend",
    ], check=True)


with DAG(
    dag_id="credit_model_retrain",
    default_args={
        "owner": "mlops",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    schedule_interval="0 2 * * 1",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["credit", "mlops"],
    params={"trigger": "schedule"},
) as dag:

    check_data = PythonOperator(task_id="check_new_data", python_callable=check_new_data)

    download_data = KubernetesPodOperator(
        task_id="download_data",
        name="download-data",
        namespace="airflow",
        image=f"{REGISTRY}/credit-data-downloader:latest",
        env_vars={
            "S3_ENDPOINT": "https://storage.yandexcloud.net",
            "BUCKET": "credit-data",
            "OUTPUT_PATH": "/data/new_batch.parquet",
        },
    )

    retrain = KubernetesPodOperator(
        task_id="retrain_model",
        name="retrain-model",
        namespace="airflow",
        image=f"{REGISTRY}/credit-trainer:latest",
        env_vars={
            "DATA_PATH": "/data/new_batch.parquet",
            "OUTPUT_MODEL": "/models/candidate.pt",
        },
        container_resources={
            "requests": {"nvidia.com/gpu": "1"},
            "limits": {"nvidia.com/gpu": "1"},
        },
    )

    convert_onnx = KubernetesPodOperator(
        task_id="convert_onnx",
        name="convert-onnx",
        namespace="airflow",
        image=f"{REGISTRY}/credit-converter:latest",
        env_vars={
            "INPUT_MODEL": "/models/candidate.pt",
            "OUTPUT_ONNX": "/models/candidate.onnx",
        },
    )

    validate = PythonOperator(task_id="validate_metrics", python_callable=validate_metrics)

    run_tests = PythonOperator(task_id="run_model_tests", python_callable=run_model_tests)

    deploy = PythonOperator(task_id="deploy_model", python_callable=deploy_new_model)

    check_data >> download_data >> retrain >> convert_onnx >> validate >> run_tests >> deploy
