"""FastAPI-бэкенд кредитного скоринга (production-модель: NN на UCI, ONNX).

Эндпоинты:
    GET  /health   -> статус сервиса, n_features
    POST /predict  -> сырые признаки UCI (23) -> default_probability + class

Сервис сам считает инженерные признаки + one-hot + масштабирование (feature_prep,
reuse из 3 сем pd-pipeline) и запускает ONNX-инференс. Выход — вероятность дефолта.
"""
import json
import logging
import os
import sys
import time

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException

from .feature_prep import RAW_INPUT_COLS, prepare
from .metrics import MODEL_INFERENCE_LATENCY, PREDICTION_DISTRIBUTION, setup_metrics

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

app = FastAPI(title="Credit Scoring API")
setup_metrics(app)

MODEL_PATH = os.getenv("MODEL_PATH", "model/credit_model.onnx")

_session = None
_input_name = None


def get_session():
    global _session, _input_name
    if _session is None:
        _session = ort.InferenceSession(MODEL_PATH, providers=["CPUExecutionProvider"])
        _input_name = _session.get_inputs()[0].name
    return _session, _input_name


def _predict_matrix(X):
    session, input_name = get_session()
    start = time.time()
    result = session.run(None, {input_name: X})[0]
    latency = time.time() - start
    MODEL_INFERENCE_LATENCY.observe(latency)
    return result, latency


@app.post("/predict")
async def predict(payload: dict | list[dict]):
    items = payload if isinstance(payload, list) else [payload]
    if not items:
        raise HTTPException(status_code=422, detail="Пустой payload")

    try:
        X = prepare(items)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    try:
        result, latency = _predict_matrix(X)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ошибка инференса: {exc}") from exc

    records = []
    for i in range(len(items)):
        probabilities = result[i]
        predicted_class = int(np.argmax(probabilities))
        PREDICTION_DISTRIBUTION.labels(predicted_class=str(predicted_class)).inc()
        records.append({
            "default_probability": float(probabilities[1]),
            "class": predicted_class,
            "latency_ms": round(latency * 1000, 2),
        })

    logger.info(json.dumps({
        "event": "prediction",
        "n": len(items),
        "predicted_classes": [r["class"] for r in records],
        "latency_ms": round(latency * 1000, 2),
    }))

    if isinstance(payload, list):
        return {"predictions": records}
    return records[0]


@app.get("/health")
async def health():
    get_session()  # сразу падаем, если модели нет
    return {"status": "ok", "model": os.path.basename(MODEL_PATH), "n_features": len(RAW_INPUT_COLS)}
