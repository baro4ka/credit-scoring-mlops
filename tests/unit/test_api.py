"""Unit-тесты API кредитного скоринга (NN на UCI, 23 сырых признака)."""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# setdefault: в Airflow MODEL_PATH задаётся окружением (candidate-модель)
os.environ.setdefault("MODEL_PATH", os.path.join(ROOT, "model", "credit_model.onnx"))
if "MODEL_DIR" not in os.environ:
    os.environ["MODEL_DIR"] = os.path.dirname(os.environ["MODEL_PATH"])
sys.path.insert(0, os.path.join(ROOT, "docker", "backend"))

# Реалистичная заявка (23 сырых признака UCI)
SAMPLE = {
    "LIMIT_BAL": 200000, "AGE": 35, "SEX": 1, "EDUCATION": 2, "MARRIAGE": 1,
    "PAY_0": 0, "PAY_2": -1, "PAY_3": -2, "PAY_4": -2, "PAY_5": -2, "PAY_6": -2,
    "BILL_AMT1": 50000, "BILL_AMT2": 40000, "BILL_AMT3": 30000,
    "BILL_AMT4": 20000, "BILL_AMT5": 10000, "BILL_AMT6": 5000,
    "PAY_AMT1": 10000, "PAY_AMT2": 10000, "PAY_AMT3": 10000,
    "PAY_AMT4": 10000, "PAY_AMT5": 10000, "PAY_AMT6": 10000,
}


def test_health():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["n_features"] == 23


def test_predict_returns_valid_response():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post("/predict", json=SAMPLE)
    assert response.status_code == 200
    data = response.json()
    assert "default_probability" in data
    assert "class" in data
    assert data["class"] in [0, 1]
    assert 0.0 <= data["default_probability"] <= 1.0


def test_predict_batch():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post("/predict", json=[SAMPLE, SAMPLE])
    assert response.status_code == 200
    data = response.json()
    assert "predictions" in data
    assert len(data["predictions"]) == 2


def test_predict_invalid_input():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post("/predict", json={"income": -1})
    assert response.status_code == 422


def test_metrics_endpoint():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
